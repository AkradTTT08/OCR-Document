"""QA Performance: AI test plan, API-to-menu map, test data, k6 runs with live numbers, and history."""
import logging
import uuid
from functools import wraps
from urllib.parse import urlsplit

from flask import Blueprint, jsonify, request

import perf_data
import perf_explorer as explorer
import perf_planner as planner
import perf_runner as runner
import perf_store as store
from core.auth import get_request_user, menu_required
from core.project_access import authorize_project
from perf_script import (WRITE_METHODS, ConfigError, build_script, clean_config, clean_dataset, limits, missing_data, normalize_base_url)

logger = logging.getLogger(__name__)
bp = Blueprint('qa_performance', __name__, url_prefix='/api/projects/<project_id>/performance')


def _fail(message, status=400, **more):
    return jsonify({'success': False, 'error': message, **more}), status


def guarded(f):
    """QA Performance menu + access to the project; `project_id` reaches the route as a UUID."""
    @wraps(f)
    def inner(project_id, **ids):
        pid, err = authorize_project(project_id)
        if err:
            return err
        try:
            pid = str(uuid.UUID(str(pid)))
            ids = {k: str(uuid.UUID(v)) for k, v in ids.items()}
        except ValueError:
            return _fail('ไม่พบข้อมูลที่ต้องการ', 404)
        try:
            return f(pid, **ids)
        except (ConfigError, runner.RunError, explorer.ExploreError) as e:
            return _fail(str(e))
        except Exception as e:
            logger.error('QA Performance %s failed: %s', request.path, e, exc_info=True)
            return _fail('ระบบทำรายการนี้ไม่สำเร็จ กรุณาลองใหม่', 500)
    return menu_required('qa_performance')(inner)


def _body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def _origin(url):
    u = urlsplit(url)
    return u.scheme, u.hostname, u.port or {'http': 80, 'https': 443}.get(u.scheme)


def project_sites(project_id):
    """The websites set in the project's settings: the only ones that may be load tested."""
    from card_target import load_project_environments
    from zap_scanner_engine import detect_production_target
    sites = []
    for e in load_project_environments(project_id):
        url = normalize_base_url(e['url']) if e['configured'] else ''
        if url:
            sites.append({'name': e['name'], 'url': url, 'is_default': e['is_default'],
                          'production': e['name'] in ('PRD', 'PROD', 'PRODUCTION') or bool(detect_production_target(url).get('is_likely_production'))})
    return sites


def _site_of(url, sites):
    return next((s for s in sites if _origin(s['url']) == _origin(url)), None) if url else None


def _problems(test, sites):
    """Why the test cannot run yet, in words the user can act on."""
    cfg, out = test['config'], []
    if not sites:
        out.append('โครงการยังไม่ได้ตั้งค่า URL ของเว็บที่จะทดสอบ')
    elif not _site_of(cfg.get('base_url'), sites):
        out.append('ยังไม่ได้เลือกเว็บเป้าหมายที่ตั้งไว้ในโครงการ')
    if not cfg.get('steps'):
        out.append('ยังไม่มี API: เลือก API ที่ใช้กับเมนูนี้')
    missing = missing_data(cfg, test.get('dataset') or {})
    if missing:
        out.append(f"ยังไม่มีข้อมูลทดสอบของ {', '.join(missing)}")
    return out


def _with_state(test, sites):
    cfg = test['config']
    site = _site_of(cfg.get('base_url'), sites)
    return {**test, 'problems': _problems(test, sites), 'writes': sorted({s['method'] for s in cfg['steps'] if s['method'] in WRITE_METHODS}),
            'production': bool(site and site['production'])}


def _default_site(sites):
    return next((s['url'] for s in sites if s['is_default']), sites[0]['url'] if sites else '')


@bp.route('', methods=['GET'])
@guarded
def overview(project_id):
    store.close_interrupted(runner.active_ids())
    sites = project_sites(project_id)
    last = store.latest_by(project_id, 'test_id')
    tests = [{**_with_state(t, sites), 'last_run': last.get(t['test_id'])} for t in store.list_tests(project_id)]
    apis = planner.menu_map(project_id)
    history = store.latest_by(project_id, 'menu')
    menus = {}
    for name in [m for a in apis for m in a['menus']] + [t['menu'] for t in tests] + list(history):
        menus.setdefault(name, {'menu': name, 'apis': 0, 'tests': 0, 'runs': 0, 'status': None, 'verdict': None, 'last_run_at': None})
    for a in apis:
        for m in a['menus']:
            menus[m]['apis'] += 1
    for t in tests:
        menus[t['menu']]['tests'] += 1
    for name, h in history.items():
        menus[name].update(h)
    job, active, exploring = planner.analysis_job(project_id), runner.active(), explorer.active(project_id)
    saved = store.get_map(project_id)
    return jsonify({'success': True, 'tests': tests, 'apis': apis, 'menus': sorted(menus.values(), key=lambda m: m['menu']),
                    'sites': sites, 'limits': limits(), 'k6_ready': bool(runner.k6_path()), 'field_kinds': perf_data.KINDS,
                    'analysis': saved['analysis'], 'explored': saved.get('explored') or {}, 'explore_job': exploring['job_id'] if exploring else None,
                    'can_show_window': explorer.can_show_window(),
                    'analysis_job': job['job_id'] if job else None,
                    'active_run': active.run['run_id'] if active and active.run['project_id'] == project_id else None,
                    'busy': bool(active)})


# --- AI plan and menus --------------------------------------------------------------------------

@bp.route('/analyze', methods=['POST'])
@guarded
def analyze(project_id):
    ids = _body().get('doc_ids')
    doc_ids = [str(i) for i in ids][:100] if isinstance(ids, list) and ids else None
    job = planner.start_analysis(project_id, doc_ids, _default_site(project_sites(project_id)), get_request_user())
    return jsonify({'success': True, 'job_id': job['job_id']}), 202


@bp.route('/analyze/<job_id>', methods=['GET'])
@guarded
def analyze_status(project_id, job_id):
    job = planner.analysis_job(project_id, job_id)
    if not job:
        return _fail('ไม่พบงานวิเคราะห์นี้ ระบบอาจถูกรีสตาร์ท กรุณากดวิเคราะห์ใหม่', 404)
    return jsonify({'success': True, **{k: job.get(k) for k in ('status', 'step', 'error', 'result')}})


@bp.route('/menus', methods=['PUT'])
@guarded
def save_menus(project_id):
    changes = [c for c in _body().get('changes') or [] if isinstance(c, dict)]
    return jsonify({'success': True, 'apis': planner.set_menus(project_id, changes)})


# --- the agent that opens the menus --------------------------------------------------------------

@bp.route('/explore', methods=['POST'])
@guarded
def explore(project_id):
    data, sites = _body(), project_sites(project_id)
    site = _site_of(normalize_base_url(data.get('site')) or _default_site(sites), sites)
    if not site:
        return _fail('กรุณาเลือกเว็บที่ตั้งไว้ในการตั้งค่าโครงการ')
    need = [k for k, wanted in (('allowed', True), ('production', site['production'])) if wanted and data.get(f'confirm_{k}') is not True]
    if need:
        return _fail('กรุณายืนยันว่าได้รับอนุญาตให้ Agent เปิดเว็บนี้', 409, code='CONFIRM_REQUIRED', need=need)
    if runner.active():
        return _fail('กำลังมีการยิงโหลดอยู่ กรุณารอให้จบก่อน เพื่อไม่ให้ตัวเลขปนกัน')
    job = explorer.start(project_id, site['url'], [s['url'] for s in sites], data, get_request_user())
    return jsonify({'success': True, 'job_id': job['job_id']}), 202


@bp.route('/explore/account', methods=['GET'])
@guarded
def explore_account(project_id):
    """Whether a test account is saved for the site; never the account itself."""
    site = _site_of(normalize_base_url(request.args.get('site')), project_sites(project_id))
    return jsonify({'success': True, 'saved': bool(site and explorer.saved_account(project_id, site['url'])['username'])})


@bp.route('/explore/<job_id>', methods=['GET'])
@guarded
def explore_status(project_id, job_id):
    job = explorer.get(project_id, job_id)
    if not job:
        return _fail('ไม่พบงานสำรวจนี้ ระบบอาจถูกรีสตาร์ท กรุณาเริ่มใหม่', 404)
    return jsonify({'success': True, **explorer.view(job, request.args.get('shot', 0, type=int))})


def _tell_explorer(project_id, job_id, signal):
    job = explorer.get(project_id, job_id)
    if not job:
        return _fail('ไม่พบงานสำรวจนี้ หรือจบไปแล้ว', 404)
    job[signal] = True
    return jsonify({'success': True})


@bp.route('/explore/<job_id>/stop', methods=['POST'])
@guarded
def explore_stop(project_id, job_id):
    return _tell_explorer(project_id, job_id, 'stop')


@bp.route('/explore/<job_id>/logged-in', methods=['POST'])
@guarded
def explore_logged_in(project_id, job_id):
    return _tell_explorer(project_id, job_id, 'logged_in')


# --- tests --------------------------------------------------------------------------------------

def _test_from_body():
    data = _body()
    name, menu = planner._clean_name(data.get('name'), 200), planner._clean_name(data.get('menu')) or store.UNKNOWN_MENU
    if not name:
        raise ConfigError('กรุณาระบุชื่อการทดสอบ')
    return {'name': name, 'menu': menu, 'config': clean_config(data.get('config'), draft=True), 'dataset': clean_dataset(data.get('dataset'))}


@bp.route('/tests', methods=['POST'])
@guarded
def add_test(project_id):
    tid = store.add_test(project_id, _test_from_body(), get_request_user())
    return jsonify({'success': True, 'test': _with_state(store.get_test(project_id, tid), project_sites(project_id))}), 201


@bp.route('/tests/<test_id>', methods=['PUT'])
@guarded
def update_test(project_id, test_id):
    if not store.update_test(project_id, test_id, _test_from_body()):
        return _fail('ไม่พบการทดสอบนี้', 404)
    return jsonify({'success': True, 'test': _with_state(store.get_test(project_id, test_id), project_sites(project_id))})


@bp.route('/tests/<test_id>', methods=['DELETE'])
@guarded
def delete_test(project_id, test_id):
    return jsonify({'success': True}) if store.delete_test(project_id, test_id) else _fail('ไม่พบการทดสอบนี้', 404)


@bp.route('/script', methods=['POST'])
@guarded
def script(project_id):
    cfg, data = clean_config(_body().get('config')), clean_dataset(_body().get('dataset'))
    return jsonify({'success': True, 'script': build_script(cfg, data), 'missing': missing_data(cfg, data)})


# --- test data ----------------------------------------------------------------------------------

@bp.route('/data/fields', methods=['POST'])
@guarded
def data_fields(project_id):
    from perf_script import clean_steps
    fields, by_ai = planner.suggest_fields(project_id, clean_steps(_body().get('steps')), get_request_user())
    return jsonify({'success': True, 'fields': fields, 'by_ai': by_ai})


@bp.route('/data/generate', methods=['POST'])
@guarded
def data_generate(project_id):
    data = _body()
    return jsonify({'success': True, 'dataset': perf_data.generate(data.get('fields'), data.get('count'))})


# --- runs ---------------------------------------------------------------------------------------

@bp.route('/tests/<test_id>/run', methods=['POST'])
@guarded
def run_test(project_id, test_id):
    test = store.get_test(project_id, test_id)
    if not test:
        return _fail('ไม่พบการทดสอบนี้', 404)
    data, sites = _body(), project_sites(project_id)
    state = _with_state(test, sites)
    if state['problems']:
        return _fail(' / '.join(state['problems']))
    cfg, dataset = clean_config(test['config']), clean_dataset(test['dataset'])
    need = [k for k, wanted in (('allowed', True), ('writes', bool(state['writes'])), ('production', state['production']))
            if wanted and data.get(f'confirm_{k}') is not True]
    if need:
        return _fail('กรุณายืนยันสิทธิ์และผลกระทบก่อนรัน', 409, code='CONFIRM_REQUIRED', need=need)
    auth = str(data.get('auth') or '').strip()
    if len(auth) > 8000 or not auth.isprintable() or not auth.isascii():
        return _fail('Token สำหรับทดสอบไม่ถูกต้อง')
    if auth and ' ' not in auth:
        auth = f'Bearer {auth}'
    if explorer.active():
        return _fail('Agent กำลังสำรวจเมนูอยู่ กรุณารอให้จบก่อน เพื่อไม่ให้ตัวเลขปนกัน')
    job = runner.start(project_id, test, cfg, dataset, auth, get_request_user())
    return jsonify({'success': True, 'run_id': job.run['run_id']}), 202


@bp.route('/runs', methods=['GET'])
@guarded
def runs(project_id):
    store.close_interrupted(runner.active_ids())
    return jsonify({'success': True, 'runs': store.list_runs(project_id), 'limit': store.MAX_RUNS_LISTED})


@bp.route('/runs/<run_id>', methods=['GET'])
@guarded
def run_detail(project_id, run_id):
    job = runner.get(run_id)
    if job and job.run['project_id'] == project_id and job.done is None:
        return jsonify({'success': True, 'run': job.view()})
    run = store.get_run(project_id, run_id)
    if run and run['status'] == 'running' and job:  # finished, but the result could not be saved
        run = job.view()
    return jsonify({'success': True, 'run': run}) if run else _fail('ไม่พบผลการรันนี้', 404)


@bp.route('/runs/<run_id>/stop', methods=['POST'])
@guarded
def stop_run(project_id, run_id):
    job = runner.get(run_id)
    if not job or job.run['project_id'] != project_id:
        return _fail('ไม่พบการรันนี้ หรือจบไปแล้ว', 404)
    if job.done is None:
        job.stop(get_request_user())
    return jsonify({'success': True})


@bp.route('/runs/<run_id>', methods=['DELETE'])
@guarded
def delete_run(project_id, run_id):
    return jsonify({'success': True}) if store.delete_run(project_id, run_id) else _fail('ไม่พบผลการรันนี้ หรือยังรันอยู่', 404)
