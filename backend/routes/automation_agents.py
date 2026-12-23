"""Multi-agent automation endpoints: ecosystem status, Playwright/MCP web exploration, test generation/execution, master agent, and workflows."""
import base64
import hashlib
import inspect
import io
import json
import logging
import os
import re
import threading
import time
import uuid
import wave
import zipfile
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from flask import Blueprint, Response, jsonify, request, send_file

from core.auth import (
    check_project_access,
    get_authorized_project_ids,
    get_request_user_payload,
    is_valid_uuid,
    menu_required,
    project_access_required,
)
from core.config import BASE_DIR

logger = logging.getLogger(__name__)
bp = Blueprint('automation_agents', __name__)

_MAX_CHAT_MESSAGES = 30
_MAX_CHAT_MESSAGE_CHARS = 16_000
_MAX_WORKFLOW_NODES = 25
_MAX_WORKFLOW_EDGES = 100
_MIN_WORKFLOW_LOOPS = 1
_MAX_WORKFLOW_LOOPS = 5


def _get_json_dict() -> Tuple[Optional[Dict[str, Any]], Optional[Tuple[Any, int]]]:
    """Safely parse request JSON and guarantee it is a dict (HTTP 400 on malformed/non-object)."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, (jsonify({'error': 'Request body must be a valid JSON object'}), 400)
    return data, None


def _validate_chat_messages(
    raw_messages: Any,
    *,
    max_messages: int = _MAX_CHAT_MESSAGES,
    max_chars: int = _MAX_CHAT_MESSAGE_CHARS,
) -> Tuple[Optional[List[Dict[str, str]]], Optional[str]]:
    """Validate and normalize chat messages list for Master Agent / Companion Chat."""
    if not isinstance(raw_messages, list) or len(raw_messages) == 0:
        return None, 'messages must be a non-empty list'
    if len(raw_messages) > max_messages:
        raw_messages = raw_messages[-max_messages:]

    cleaned: List[Dict[str, str]] = []
    has_user_text = False
    for idx, item in enumerate(raw_messages):
        if not isinstance(item, dict):
            return None, f'messages[{idx}] must be an object'
        role = str(item.get('role') or '').strip().lower()
        if role not in ('user', 'assistant', 'model', 'system'):
            return None, f'messages[{idx}].role is invalid'
        content = item.get('content')
        if not isinstance(content, str):
            return None, f'messages[{idx}].content must be a string'
        trimmed = content.strip()
        if len(trimmed) > max_chars:
            trimmed = trimmed[:max_chars]
        if role == 'user' and trimmed:
            has_user_text = True
        cleaned.append({'role': 'assistant' if role == 'model' else role, 'content': trimmed})

    if not has_user_text:
        return None, 'At least one non-empty user message is required'
    return cleaned, None


def _build_user_context(payload: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Build normalized user authorization context passed to MasterAgent.run()."""
    p = payload or {}
    return {
        'user_id': p.get('user_id'),
        'username': p.get('user'),
        'role': p.get('role'),
        'allowed_projects': list(p.get('allowed_projects') or []) if isinstance(p.get('allowed_projects'), list) else [],
        'allowed_menus': list(p.get('allowed_menus') or []) if isinstance(p.get('allowed_menus'), list) else [],
    }


def _extract_project_id_from_test_filename(filename: str) -> Optional[str]:
    """Extract leading project UUID folder from '<project_uuid>/<file>.spec.ts' if present."""
    if not isinstance(filename, str):
        return None
    parts = filename.replace('\\', '/').strip('/').split('/')
    if len(parts) >= 2 and is_valid_uuid(parts[0]):
        return parts[0]
    return None


def _read_spec_code(filename: str) -> str:
    """Code of a saved spec file ('' when it cannot be read)."""
    try:
        from agent_5_test_runner import _resolve_test_file
        _tests_dir, target_file, _rel = _resolve_test_file(filename)
        with open(target_file, 'r', encoding='utf-8', errors='replace') as fh:
            return fh.read()
    except (ValueError, OSError):
        return ''


def _enforce_test_file_project_scope(
    filename: str,
    body_project_id: Any,
    payload: Optional[Dict[str, Any]] = None,
):
    """
    Enforce project authorization on Playwright test file routes (save-test-code, run-test, heal-test).
    - Rejects mismatches when both file_name project prefix and body project_id are provided.
    - Enforces check_project_access on the effective project_id.
    - Blocks project-scoped users (including allowed_projects: []) from operating on unscoped
      top-level test filenames without an authorized project.
    """
    if payload is None:
        payload = get_request_user_payload() or {}
    inferred_pid = _extract_project_id_from_test_filename(filename)
    body_pid = str(body_project_id).strip() if body_project_id is not None else ''

    if inferred_pid and body_pid and inferred_pid.lower() != body_pid.lower():
        return jsonify({'error': 'file_name project prefix does not match project_id'}), 400

    effective_pid = inferred_pid or body_pid
    if effective_pid:
        return check_project_access(effective_pid, validate_uuid=True, payload=payload)

    auth_projects = get_authorized_project_ids(payload)
    if auth_projects is not None:
        return jsonify({'error': 'Forbidden: Project-scoped users must specify an authorized project_id or <project_id>/<file>.spec.ts'}), 403
    return None


def _validate_workflow_graph_limits(nodes: Any, edges: Any) -> Optional[str]:
    """Validate workflow DAG structure, node/edge caps, and bounded debate max_loops (1..5)."""
    if not isinstance(nodes, list) or not isinstance(edges, list):
        return 'Workflow nodes and edges must be lists'
    if len(nodes) > _MAX_WORKFLOW_NODES:
        return f'Workflow exceeds maximum allowed node count ({_MAX_WORKFLOW_NODES})'
    if len(edges) > _MAX_WORKFLOW_EDGES:
        return f'Workflow exceeds maximum allowed edge count ({_MAX_WORKFLOW_EDGES})'

    for idx, node in enumerate(nodes):
        if not isinstance(node, dict):
            return f'nodes[{idx}] must be an object'
        node_id = node.get('id')
        if not isinstance(node_id, str) or not node_id.strip():
            return f'nodes[{idx}].id must be a non-empty string'
        node_data = node.get('data')
        if node_data is not None and not isinstance(node_data, dict):
            return f'nodes[{idx}].data must be an object'
        if isinstance(node_data, dict) and 'max_loops' in node_data and node_data['max_loops'] is not None:
            try:
                ml = int(node_data['max_loops'])
            except (TypeError, ValueError):
                return f'nodes[{idx}].data.max_loops must be an integer'
            if ml < _MIN_WORKFLOW_LOOPS or ml > _MAX_WORKFLOW_LOOPS:
                return f'nodes[{idx}].data.max_loops must be between {_MIN_WORKFLOW_LOOPS} and {_MAX_WORKFLOW_LOOPS}'

    for idx, edge in enumerate(edges):
        if not isinstance(edge, dict):
            return f'edges[{idx}] must be an object'
        if not isinstance(edge.get('source'), str) or not isinstance(edge.get('target'), str):
            return f'edges[{idx}] must include string source and target'
    return None


def _extract_workflow_project_ids(nodes: List[Dict[str, Any]], top_project_id: Any = None) -> List[str]:
    """Collect all distinct non-empty project_id references across workflow payload and nodes."""
    pids: List[str] = []
    seen = set()
    candidates = [top_project_id]
    for node in nodes:
        if isinstance(node, dict):
            ndata = node.get('data')
            if isinstance(ndata, dict):
                candidates.append(ndata.get('project_id'))
    for c in candidates:
        if c is None:
            continue
        s = str(c).strip()
        if s and s.lower() not in seen:
            seen.add(s.lower())
            pids.append(s)
    return pids


@bp.route('/api/agent/ecosystem-status', methods=['GET'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def get_agent_ecosystem_status():
    project_id = request.args.get('project_id')
    try:
        from agent_playwright_automation import get_cross_agent_ecosystem_status
        status = get_cross_agent_ecosystem_status(project_id)
        return jsonify({'success': True, 'ecosystem': status})
    except Exception as e:
        logger.error(f"Error getting ecosystem status: {e}", exc_info=True)
        return jsonify({'error': 'Failed to load automation ecosystem status'}), 500


@bp.route('/api/agent/automation-strategy', methods=['GET', 'POST'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def handle_automation_strategy():
    try:
        from agent_playwright_automation import get_saved_automation_strategy, analyze_requirement_automation_strategy
        if request.method == 'GET':
            project_id = request.args.get('project_id')
            saved = get_saved_automation_strategy(project_id)
            return jsonify({'success': True, 'strategy': saved})

        data, err = _get_json_dict()
        if err:
            return err
        project_id = data.get('project_id')
        custom_focus = str(data.get('custom_focus') or '')[:4000]

        ok, result = analyze_requirement_automation_strategy(project_id, custom_focus=custom_focus)
        if ok:
            return jsonify({'success': True, 'strategy': result})
        return jsonify({'error': 'Failed to analyze automation strategy'}), 500
    except Exception as e:
        logger.error(f"Error in automation strategy endpoint: {e}", exc_info=True)
        return jsonify({'error': 'Failed to process automation strategy'}), 500


@bp.route('/api/agent/project-testcases', methods=['GET', 'POST'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def handle_project_testcases():
    try:
        from agent_playwright_automation import get_or_extract_project_test_cases
        if request.method == 'GET':
            project_id = request.args.get('project_id')
            force = request.args.get('force_refresh', 'false').lower() == 'true'
        else:
            data, err = _get_json_dict()
            if err:
                return err
            project_id = data.get('project_id')
            force = bool(data.get('force_refresh', True))

        ok, result = get_or_extract_project_test_cases(project_id, force_refresh=force)
        if ok:
            return jsonify({'success': True, **result})
        return jsonify({'error': 'Failed to load project test cases'}), 500
    except Exception as e:
        logger.error(f"Error in project testcases endpoint: {e}", exc_info=True)
        return jsonify({'error': 'Failed to process project test cases'}), 500


@bp.route('/api/agent/project-testcases/<tc_id>', methods=['PUT', 'DELETE'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def handle_single_project_testcase(tc_id):
    try:
        from agent_playwright_automation import update_project_test_case, delete_project_test_case
        if request.method == 'DELETE':
            body = request.get_json(silent=True)
            project_id = request.args.get('project_id') or (body.get('project_id') if isinstance(body, dict) else None)
            ok, res = delete_project_test_case(project_id, tc_id)
            if ok:
                if isinstance(res, dict) and res.get('deleted') is False:
                    return jsonify({'success': False, 'error': 'Test case not found', **res}), 404
                return jsonify({'success': True, **res})
            return jsonify({'error': 'Failed to delete test case'}), 400

        data, err = _get_json_dict()
        if err:
            return err
        project_id = data.get('project_id')
        ok, res = update_project_test_case(project_id, tc_id, data)
        if ok:
            if data.get('expected_result') and data.get('tc_id'):
                from agent_testcase_overrides import follow_manual_edit
                follow_manual_edit(str(project_id), str(data['tc_id']), str(data['expected_result']))
            return jsonify({'success': True, **res})
        return jsonify({'error': 'Failed to update test case'}), 400
    except Exception as e:
        logger.error(f"Error updating/deleting testcase {tc_id}: {e}", exc_info=True)
        return jsonify({'error': 'Failed to update or delete test case'}), 500


@bp.route('/api/agent/project-testcases/synthesize-data', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def handle_synthesize_smart_test_data():
    try:
        from agent_playwright_automation import synthesize_smart_test_data
        data, err = _get_json_dict()
        if err:
            return err
        project_id = data.get('project_id')

        ok, res = synthesize_smart_test_data(
            project_id=project_id,
            web_elements=data.get('web_elements') if isinstance(data.get('web_elements'), list) else [],
            target_url=str(data.get('target_url') or '')[:2048],
            custom_context=str(data.get('custom_context') or '')[:4000],
        )
        if ok:
            return jsonify({'success': True, **res})
        return jsonify({'error': 'Failed to synthesize test data'}), 400
    except Exception as e:
        logger.error(f"Error synthesizing smart test data: {e}", exc_info=True)
        return jsonify({'error': 'Failed to synthesize smart test data'}), 500


@bp.route('/api/agent/project-testcases/import', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def handle_import_testcases_dataset():
    try:
        from agent_playwright_automation import import_test_cases_dataset
        data, err = _get_json_dict()
        if err:
            return err
        project_id = data.get('project_id')
        rows = data.get('rows')
        if not isinstance(rows, list):
            return jsonify({'error': 'rows must be a list'}), 400
        replace_existing = bool(data.get('replace_existing', False))

        ok, res = import_test_cases_dataset(project_id, rows, replace_existing=replace_existing)
        if ok:
            return jsonify({'success': True, **res})
        return jsonify({'error': 'Failed to import test cases dataset'}), 400
    except Exception as e:
        logger.error(f"Error importing testcases dataset: {e}", exc_info=True)
        return jsonify({'error': 'Failed to import test cases dataset'}), 500


# ------------------------------------------------------------------------------
# One-Click pipeline: runs in a background thread; the page polls its step status
# ------------------------------------------------------------------------------
PIPELINE_STEPS = (
    ('web_play', 'เล่นเว็บจริงและเก็บ Locator'),
    ('test_data', 'เติม Test Data ให้ข้อที่ยังว่าง'),
    ('alignment', 'ตรวจความครอบคลุม (Phase 2)'),
    ('scripts', 'สร้าง Playwright Script'),
)
_PIPELINE_JOBS: Dict[str, Dict[str, Any]] = {}
_PIPELINE_LOCK = threading.Lock()
_PIPELINE_KEEP_SECONDS = 6 * 3600


def _pipeline_new_job(project_id: str, username: Optional[str]) -> Dict[str, Any]:
    now = time.time()
    with _PIPELINE_LOCK:
        for jid in [k for k, j in _PIPELINE_JOBS.items() if now - j['created_at'] > _PIPELINE_KEEP_SECONDS]:
            _PIPELINE_JOBS.pop(jid, None)
        job = {
            'job_id': uuid.uuid4().hex,
            'project_id': str(project_id),
            'username': username,
            'status': 'running',
            'created_at': now,
            'finished_at': None,
            'steps': [{'key': k, 'label': lbl, 'status': 'pending', 'detail': ''} for k, lbl in PIPELINE_STEPS],
            'progress': None,
            'error': None,
            'result': None,
        }
        _PIPELINE_JOBS[job['job_id']] = job
        return job


def _pipeline_step(job: Dict[str, Any], key: str, status: str, detail: str = '') -> None:
    with _PIPELINE_LOCK:
        for st in job['steps']:
            if st['key'] == key:
                st['status'] = status
                if detail:
                    st['detail'] = detail
        if status == 'running' and key != 'scripts':
            job['progress'] = None


def _pipeline_public(job: Dict[str, Any]) -> Dict[str, Any]:
    with _PIPELINE_LOCK:
        out = {k: job[k] for k in ('job_id', 'project_id', 'status', 'created_at', 'finished_at', 'progress', 'error')}
        out['steps'] = [dict(s) for s in job['steps']]
        if job['status'] == 'done':
            out['result'] = job['result']
        return out


def _web_play_detail(ws: dict, logged_in_attempted: bool) -> str:
    actions = len(ws.get('recorded_actions') or [])
    elements = ws.get('total_interactive_elements_across_pages') or len(ws.get('interactive_elements') or [])
    detail = f"{ws.get('title') or ws.get('url') or 'หน้าเว็บ'} — {ws.get('total_crawled_pages') or 1} หน้า, {actions} ขั้นตอน, {elements} Locator"
    still_login = any(str(el.get('type') or '').lower() == 'password' for el in (ws.get('interactive_elements') or []))
    if still_login:
        detail += (" — ยังอยู่หน้า Login: Username / Password ไม่ผ่าน" if logged_in_attempted
                   else " — ได้แค่หน้า Login (ไม่ได้กรอก Username / Password)")
    return detail


def _run_pipeline_job(job: Dict[str, Any], params: Dict[str, Any]) -> None:
    from agent_playwright_automation import (
        get_or_extract_project_test_cases,
        synthesize_smart_test_data,
        playwright_mcp_interactive_play,
        generate_accurate_playwright_scripts,
    )
    from agent_3_alignment import run_alignment_analysis, get_saved_alignment_report

    project_id, url = params['project_id'], params['url']
    try:
        ok_tc, tc_bundle = get_or_extract_project_test_cases(project_id, force_refresh=False)
        test_cases = tc_bundle.get('test_cases', []) if (ok_tc and isinstance(tc_bundle, dict)) else []

        # 1) live web play
        web_state, web_state_file = None, None
        if not url:
            _pipeline_step(job, 'web_play', 'skipped', 'ไม่ได้ระบุ URL — Locator จะมาจากข้อความใน Test Case')
        else:
            _pipeline_step(job, 'web_play', 'running', url)
            ok_play, play_res = playwright_mcp_interactive_play(
                project_id=project_id, url=url, username=params['username'], password=params['password'],
                play_instructions=params['play_instructions'], selected_test_cases=test_cases[:10],
                browser_type=params['browser_type'])
            if ok_play and isinstance(play_res, dict):
                web_state, web_state_file = play_res.get('web_state'), play_res.get('file_saved')
                _pipeline_step(job, 'web_play', 'done',
                               _web_play_detail(web_state or {}, bool(params['username'] and params['password'])))
            else:
                _pipeline_step(job, 'web_play', 'failed', str(play_res)[:200])

        # 2) test data, only where empty
        _pipeline_step(job, 'test_data', 'running')
        ok_syn, syn_res = synthesize_smart_test_data(
            project_id=project_id, web_elements=(web_state or {}).get('interactive_elements') or [],
            target_url=url, custom_context=params['play_instructions'])
        if ok_syn and isinstance(syn_res, dict):
            if syn_res.get('test_cases'):
                test_cases = syn_res['test_cases']
            filled, kept = syn_res.get('filled', 0), syn_res.get('kept', 0)
            _pipeline_step(job, 'test_data', 'done',
                           f"เติม {filled} ข้อ, คงข้อมูลเดิม {kept} ข้อ" if filled else f"ทุกข้อมีข้อมูลแล้ว ({kept} ข้อ) ไม่ได้เปลี่ยน")
        else:
            _pipeline_step(job, 'test_data', 'failed', str(syn_res)[:200])

        # 3) coverage: reuse the saved Phase 2 report unless asked to rerun
        alignment_report = None
        saved = None if params['rerun_alignment'] else get_saved_alignment_report(project_id)
        if saved:
            alignment_report = saved
            when = str(saved.get('updated_at') or '')[:16].replace('T', ' ')
            _pipeline_step(job, 'alignment', 'skipped', f"ใช้รายงาน Phase 2 ที่บันทึกไว้ ({when} UTC) — ติ๊ก \"ตรวจ Phase 2 ใหม่\" ถ้าต้องการรันใหม่")
        else:
            _pipeline_step(job, 'alignment', 'running')
            try:
                ok_align, align_res = run_alignment_analysis(project_id, web_state_file)
                if ok_align:
                    alignment_report = align_res
                    tot = (align_res.get('coverage') or {}).get('totals') or {}
                    _pipeline_step(job, 'alignment', 'done',
                                   f"ครอบคลุม {tot.get('covered', '-')}/{tot.get('requirements', '-')} ข้อกำหนด" if tot else 'ตรวจแล้ว')
                else:
                    _pipeline_step(job, 'alignment', 'failed', str(align_res)[:200])
            except Exception as align_err:
                _pipeline_step(job, 'alignment', 'failed', str(align_err)[:200])

        # 4) scripts
        selected = [t for t in test_cases if isinstance(t, dict) and t.get('selected', True)]
        _pipeline_step(job, 'scripts', 'running', f"{len(selected)} Test Case ที่เลือก")

        def on_progress(done, total, menu):
            with _PIPELINE_LOCK:
                job['progress'] = {'done': done, 'total': total, 'label': f"เมนู {menu}"}

        ok_gen, script_res = generate_accurate_playwright_scripts(
            project_id=project_id, mode='hybrid' if web_state else 'testcase', selected_test_cases=selected,
            web_state_file=web_state_file, recorded_actions=(web_state or {}).get('recorded_actions') or [],
            target_url=url, on_progress=on_progress)
        if not ok_gen:
            _pipeline_step(job, 'scripts', 'failed', str(script_res)[:300])
            raise RuntimeError(str(script_res)[:300])
        _pipeline_step(job, 'scripts', 'done', script_res.get('message') or '')

        with _PIPELINE_LOCK:
            job['result'] = {'test_cases': test_cases, 'web_state': web_state, 'file_saved': web_state_file,
                             'alignment_report': alignment_report, 'test_script': script_res}
            job['status'] = 'done'
    except Exception as e:
        logger.error(f"Autonomous pipeline job {job['job_id']} failed: {e}", exc_info=True)
        with _PIPELINE_LOCK:
            job['status'] = 'failed'
            job['error'] = str(e)[:300] or 'Autonomous QA pipeline execution failed'
            for st in job['steps']:
                if st['status'] in ('pending', 'running'):
                    st['status'] = 'failed' if st['status'] == 'running' else 'skipped'
    finally:
        with _PIPELINE_LOCK:
            job['finished_at'] = time.time()
            job['progress'] = None


@bp.route('/api/agent/autonomous-pipeline', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def handle_autonomous_qa_pipeline():
    """
    Starts the One-Click pipeline in the background and returns its job_id at once:
    1. Live web play (if a URL is given), 2. Test Data for empty cases only,
    3. Phase 2 coverage (saved report reused unless rerun_alignment), 4. Playwright scripts.
    Poll GET /api/agent/autonomous-pipeline/<job_id>?project_id=... for step status.
    """
    try:
        from agent_playwright_automation import validate_navigation_url
        data, err = _get_json_dict()
        if err:
            return err
        project_id = str(data.get('project_id'))
        url = str(data.get('url') or '').strip()
        browser_type = str(data.get('browser_type') or 'chromium').strip().lower()
        if browser_type not in ('chromium', 'firefox', 'webkit'):
            browser_type = 'chromium'
        if url:
            try:
                url = validate_navigation_url(url)
            except ValueError as url_err:
                return jsonify({'error': str(url_err)}), 400

        with _PIPELINE_LOCK:
            running = next((j for j in _PIPELINE_JOBS.values()
                            if j['project_id'] == project_id and j['status'] == 'running'), None)
        if running:
            return jsonify({'success': True, 'job_id': running['job_id'], 'already_running': True}), 202

        payload = get_request_user_payload() or {}
        job = _pipeline_new_job(project_id, payload.get('username') or payload.get('sub'))
        import test_account_store
        p_user, p_pass = test_account_store.fill_password(project_id, url, str(data.get('username') or ''),
                                                          str(data.get('password') or ''))
        params = {
            'project_id': project_id,
            'url': url,
            'username': p_user,
            'password': p_pass,
            'play_instructions': str(data.get('play_instructions') or '')[:4000],
            'browser_type': browser_type,
            'rerun_alignment': bool(data.get('rerun_alignment', False)),
        }
        threading.Thread(target=_run_pipeline_job, args=(job, params), daemon=True).start()
        return jsonify({'success': True, 'job_id': job['job_id']}), 202
    except Exception as e:
        logger.error(f"Error starting autonomous pipeline: {e}", exc_info=True)
        return jsonify({'error': 'Autonomous QA pipeline execution failed'}), 500


@bp.route('/api/agent/test-account-status', methods=['GET'])
@menu_required('qa_automate')
def get_test_account_status():
    """Whether the account the generated scripts log in with is set: the one saved for the
    project's site (?project_id=&url=), else SPECTRA_TEST_* in backend/.env. Never returns the password."""
    base_url = (os.environ.get('SPECTRA_TEST_BASE_URL') or '').strip()
    out = {
        'success': True,
        'base_url_set': bool(base_url),
        'base_url': base_url,
        'username_set': bool((os.environ.get('SPECTRA_TEST_USERNAME') or '').strip()),
        'password_set': bool(os.environ.get('SPECTRA_TEST_PASSWORD') or ''),
        'source': 'env',
    }
    pid = request.args.get('project_id', '')
    if pid and is_valid_uuid(pid) and check_project_access(pid, payload=get_request_user_payload()) is None:
        import test_account_store
        try:
            saved = test_account_store.get_account(pid, request.args.get('url', ''))
        except Exception:
            saved = None
        if saved and saved['password_set']:
            out.update({'username_set': True, 'password_set': True, 'source': 'project', 'saved_site': saved['site']})
    return jsonify(out)


@bp.route('/api/agent/test-account', methods=['GET'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def get_saved_test_account():
    """Saved login for the site of ?url= (username only; whether a password is saved)."""
    import test_account_store
    pid = _td_project_id()
    return jsonify({'success': True, 'account': test_account_store.get_account(pid, request.args.get('url', '')),
                    'accounts': test_account_store.list_accounts(pid)})


@bp.route('/api/agent/test-account', methods=['PUT'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def save_test_account():
    """{project_id, url, username, password?} save the test-site login (password encrypted;
    empty keeps the saved one)."""
    import test_account_store
    data, err = _get_json_dict()
    if err:
        return err
    try:
        acc = test_account_store.save_account(_td_project_id(), str(data.get('url') or ''), str(data.get('username') or ''),
                                              str(data.get('password') or ''), updated_by=_request_username())
    except (ValueError, RuntimeError) as ve:
        return jsonify({'error': str(ve)}), 400
    return jsonify({'success': True, 'account': acc})


@bp.route('/api/agent/test-account', methods=['DELETE'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def delete_test_account():
    import test_account_store
    removed = test_account_store.delete_account(_td_project_id(), request.args.get('url', ''))
    return jsonify({'success': True, 'removed': removed})


@bp.route('/api/agent/autonomous-pipeline/<job_id>', methods=['GET'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def get_autonomous_pipeline_job(job_id):
    """Step status of a pipeline job; job_id 'latest' gives the newest job of the project."""
    project_id = str(request.args.get('project_id'))
    with _PIPELINE_LOCK:
        if job_id == 'latest':
            jobs = [j for j in _PIPELINE_JOBS.values() if j['project_id'] == project_id]
            job = max(jobs, key=lambda j: j['created_at']) if jobs else None
        else:
            job = _PIPELINE_JOBS.get(job_id)
    if not job or job['project_id'] != project_id:
        return jsonify({'error': 'Pipeline job not found'}), 404
    return jsonify({'success': True, 'job': _pipeline_public(job)})


def _handle_mcp_play_web_impl(*, deprecated: bool = False):
    data, err = _get_json_dict()
    if err:
        return err
    raw_url = data.get('url')
    project_id = data.get('project_id')
    username = str(data.get('username') or '')
    password = str(data.get('password') or '')
    if project_id and isinstance(raw_url, str):   # project access was checked by the decorator
        import test_account_store
        username, password = test_account_store.fill_password(str(project_id), raw_url, username, password)
    play_instructions = str(data.get('play_instructions') or '')[:4000]
    selected_test_cases = data.get('selected_test_cases') if isinstance(data.get('selected_test_cases'), list) else []
    browser_type = str(data.get('browser_type') or 'chromium').strip().lower()
    if browser_type not in ('chromium', 'firefox', 'webkit'):
        browser_type = 'chromium'

    if not raw_url or not isinstance(raw_url, str) or not raw_url.strip():
        return jsonify({'error': 'กรุณาระบุ Target URL'}), 400

    try:
        from agent_playwright_automation import playwright_mcp_interactive_play, validate_navigation_url
        try:
            safe_url = validate_navigation_url(raw_url)
        except ValueError as url_err:
            return jsonify({'error': str(url_err)}), 400

        success, result = playwright_mcp_interactive_play(
            project_id=project_id,
            url=safe_url,
            username=username,
            password=password,
            play_instructions=play_instructions,
            selected_test_cases=selected_test_cases,
            browser_type=browser_type,
        )
        if success and isinstance(result, dict):
            resp = jsonify({
                'success': True,
                'web_state': result['web_state'],
                'file_saved': result['file_saved'],
            })
            if deprecated:
                resp.headers['Deprecation'] = 'true'
                resp.headers['Link'] = '</api/agent/mcp-play-web>; rel="successor-version"'
            return resp
        return jsonify({'error': 'Web exploration failed'}), 500
    except Exception as e:
        logger.error(f"Error in Playwright MCP web play: {e}", exc_info=True)
        return jsonify({'error': 'Playwright web exploration failed'}), 500


@bp.route('/api/agent/mcp-play-web', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=False, validate_uuid=True)
def mcp_play_web():
    return _handle_mcp_play_web_impl(deprecated=False)


@bp.route('/api/agent/explore', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=False, validate_uuid=True)
def explore_web():
    """Deprecated alias for /api/agent/mcp-play-web."""
    return _handle_mcp_play_web_impl(deprecated=True)


@bp.route('/api/agent/align', methods=['GET', 'POST'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def align_requirements_and_web():
    if request.method == 'GET':
        try:
            from agent_3_alignment import get_saved_alignment_report
            return jsonify({'success': True, 'alignment_report': get_saved_alignment_report(request.args.get('project_id'))})
        except Exception as e:
            logger.error(f"Error loading alignment report: {e}", exc_info=True)
            return jsonify({'error': 'Failed to load alignment report'}), 500
    data, err = _get_json_dict()
    if err:
        return err
    project_id = data.get('project_id')
    web_state_file = data.get('web_state_file')

    if web_state_file is not None and web_state_file != '':
        from agent_playwright_automation import resolve_web_state_file
        try:
            resolve_web_state_file(web_state_file, must_exist=False)
        except ValueError as ws_err:
            return jsonify({'error': str(ws_err)}), 400

    try:
        from agent_3_alignment import run_alignment_analysis
        success, result = run_alignment_analysis(project_id, web_state_file)
        if success:
            return jsonify({'success': True, 'alignment_report': result})
        return jsonify({'error': result if isinstance(result, str) else 'Alignment analysis failed'}), 400
    except Exception as e:
        logger.error(f"Error in alignment analysis: {e}", exc_info=True)
        return jsonify({'error': 'Alignment analysis failed'}), 500


@bp.route('/api/agent/generate-test', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def generate_test_script():
    data, err = _get_json_dict()
    if err:
        return err
    project_id = data.get('project_id')
    mode = str(data.get('mode') or 'hybrid').strip().lower()
    if mode not in ('testcase', 'web_play', 'hybrid'):
        mode = 'hybrid'
    selected_test_cases = data.get('selected_test_cases') if isinstance(data.get('selected_test_cases'), list) else []
    selected_req_codes = data.get('selected_req_codes') if isinstance(data.get('selected_req_codes'), list) else []
    web_state_file = data.get('web_state_file')
    recorded_actions = data.get('recorded_actions') if isinstance(data.get('recorded_actions'), list) else []
    gap_analysis_data = data.get('gap_analysis') if isinstance(data.get('gap_analysis'), dict) else {}
    target_url = str(data.get('target_url') or '').strip()[:2048]
    # A normal Generate replaces the project's previous scripts; "generate only the missing
    # cases" sends replace_existing=false to add to them instead.
    replace_existing = data.get('replace_existing', True) is not False

    if web_state_file is not None and web_state_file != '':
        from agent_playwright_automation import resolve_web_state_file
        try:
            resolve_web_state_file(web_state_file, must_exist=False)
        except ValueError as ws_err:
            return jsonify({'error': str(ws_err)}), 400

    try:
        from agent_playwright_automation import generate_accurate_playwright_scripts
        success, result = generate_accurate_playwright_scripts(
            project_id=project_id,
            mode=mode,
            selected_test_cases=selected_test_cases,
            selected_req_codes=selected_req_codes,
            web_state_file=web_state_file,
            recorded_actions=recorded_actions,
            gap_analysis_data=gap_analysis_data,
            target_url=target_url,
            replace_existing=replace_existing,
        )
        if success:
            return jsonify({'success': True, 'test_script': result})
        return jsonify({'error': 'Test script generation failed'}), 500
    except Exception as e:
        logger.error(f"Error in test generation: {e}", exc_info=True)
        return jsonify({'error': 'Test script generation failed'}), 500


@bp.route('/api/agent/live-run', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def start_live_run_route():
    """Phase 5 run modal: run spec files one test at a time and stream progress + screen."""
    data, err = _get_json_dict()
    if err:
        return err
    project_id = str(data.get('project_id') or '').strip()
    files = data.get('files') if isinstance(data.get('files'), list) else []
    if data.get('all_files'):
        from agent_playwright_automation import list_current_suites
        files = [s['saved_path'] for s in list_current_suites(project_id)]
    files = [str(f) for f in files][:300]
    try:
        from agent_playwright_automation import get_or_extract_project_test_cases
        ok_tc, tc_res = get_or_extract_project_test_cases(project_id, force_refresh=False)
        test_cases = tc_res.get('test_cases', []) if ok_tc and isinstance(tc_res, dict) else []
    except Exception:
        test_cases = []
    from agent_live_run import job_status, start_live_run
    try:
        tc_ids = [str(t) for t in data.get('tc_ids')][:2000] if isinstance(data.get('tc_ids'), list) else None
        job = start_live_run(project_id, files, test_cases, started_by=_request_username(),
                             only_ready=bool(data.get('only_ready')), tc_ids=tc_ids)
    except RuntimeError as busy:
        return jsonify({'error': 'มีการรันอื่นกำลังทำงานอยู่ รอให้เสร็จหรือกดหยุดก่อน',
                        'running_job_id': str(busy)}), 409
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400
    return jsonify(job_status(job)), 202


def _live_job_or_404(job_id):
    from agent_live_run import get_job
    job = get_job(job_id, request.args.get('project_id', ''))
    if not job:
        return None, (jsonify({'error': 'ไม่พบการรันนี้ (อาจถูกล้างไปแล้ว)'}), 404)
    return job, None


@bp.route('/api/agent/live-run/<job_id>', methods=['GET'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def live_run_status(job_id):
    job, err = _live_job_or_404(job_id)
    if err:
        return err
    from agent_live_run import job_status
    light = request.args.get('light') == '1'
    detail = {int(x) for x in str(request.args.get('detail') or '').split(',')[:20] if x.strip().isdigit()}
    return jsonify(job_status(job, light=light, detail=detail))


@bp.route('/api/agent/live-run/<job_id>/stop', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def live_run_stop(job_id):
    job, err = _live_job_or_404(job_id)
    if err:
        return err
    from agent_live_run import stop_job
    stop_job(job)
    return jsonify({'success': True})


@bp.route('/api/agent/live-run/<job_id>/skip', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def live_run_skip(job_id):
    """Give up on the test that is running now (stuck): the run goes on with the next test."""
    job, err = _live_job_or_404(job_id)
    if err:
        return err
    from agent_live_run import skip_current
    try:
        return jsonify({'success': True, 'skipped': skip_current(job)})
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 409


@bp.route('/api/agent/live-run/<job_id>/pause', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def live_run_pause(job_id):
    """{cancel: true} undoes a pause that has not happened yet. Otherwise the run pauses after the test
    that is running now; the rest can be resumed later."""
    job, err = _live_job_or_404(job_id)
    if err:
        return err
    from agent_live_run import cancel_pause, pause_job
    data, _ = _get_json_dict()
    try:
        if (data or {}).get('cancel'):
            cancel_pause(job)
        else:
            pause_job(job)
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 409
    return jsonify({'success': True})


@bp.route('/api/agent/live-run/<job_id>/resume', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def live_run_resume(job_id):
    """Run the tests a paused run has left, as the next part of the same run."""
    job, err = _live_job_or_404(job_id)
    if err:
        return err
    from agent_live_run import job_status, resume_job
    try:
        resume_job(job)
    except RuntimeError as busy:
        return jsonify({'error': 'มีการรันอื่นกำลังทำงานอยู่ รอให้เสร็จหรือกดหยุดก่อน',
                        'running_job_id': str(busy)}), 409
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400
    return jsonify(job_status(job)), 202


@bp.route('/api/agent/live-run/paused', methods=['GET'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def live_run_paused():
    """The project's newest paused run, if any ({paused: null} otherwise)."""
    from agent_live_run import latest_paused
    import uuid as _uuid
    job = latest_paused(str(_uuid.UUID(request.args.get('project_id', '').strip())))
    if not job:
        return jsonify({'paused': None})
    return jsonify({'paused': {k: job.get(k) for k in ('job_id', 'files', 'paused_at', 'note', 'counts', 'part')}
                    | {'remaining': len(job.get('remaining') or []), 'done': len(job.get('prev_tests') or [])}})


@bp.route('/api/agent/live-run/<job_id>/image/<name>', methods=['GET'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def live_run_image(job_id, name):
    job, err = _live_job_or_404(job_id)
    if err:
        return err
    from agent_live_run import image_path
    path = image_path(job, name)
    if not path:
        return jsonify({'error': 'ไม่พบภาพ'}), 404
    resp = send_file(path, mimetype='image/png' if path.lower().endswith('.png') else 'image/jpeg', max_age=0)
    resp.headers['Cache-Control'] = 'no-store'
    return resp


@bp.route('/api/agent/live-run/<job_id>/stream', methods=['GET'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def live_run_stream(job_id):
    """The live screen, frame by frame as it changes (see agent_live_run.frame_stream)."""
    job, err = _live_job_or_404(job_id)
    if err:
        return err
    from agent_live_run import frame_stream
    resp = Response(frame_stream(job), mimetype='application/octet-stream', direct_passthrough=True)
    resp.headers['Cache-Control'] = 'no-store'
    resp.headers['X-Accel-Buffering'] = 'no'
    return resp


@bp.route('/api/agent/live-run/<job_id>/report', methods=['GET'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def live_run_report(job_id):
    job, err = _live_job_or_404(job_id)
    if err:
        return err
    from agent_live_run import build_report_html
    name = re.sub(r'[^\w\- ]', '', str(request.args.get('name') or ''))[:60]
    body = build_report_html(job, name)
    stamp = (job.get('started_at') or '').replace(':', '').replace('-', '')[:13]
    resp = Response(body, mimetype='text/html; charset=utf-8')
    resp.headers['Content-Disposition'] = f'attachment; filename="playwright-report-{stamp or job["job_id"][:8]}.html"'
    return resp


@bp.route('/api/agent/live-run/history', methods=['GET'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def live_run_history():
    """Earlier Phase 5 runs of the project, newest first (no per-test detail)."""
    from agent_run_history import list_runs
    try:
        return jsonify({'runs': list_runs(request.args.get('project_id', ''))})
    except Exception as e:
        logger.error(f"Run history failed: {e}", exc_info=True)
        return jsonify({'error': 'โหลดประวัติการรันไม่สำเร็จ'}), 500


@bp.route('/api/agent/live-run/history/<job_id>', methods=['GET'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def live_run_history_detail(job_id):
    from agent_run_history import get_run
    run = get_run(request.args.get('project_id', ''), job_id)
    if not run:
        return jsonify({'error': 'ไม่พบประวัติการรันนี้'}), 404
    return jsonify(run)


@bp.route('/api/agent/testcase-expected/suggest', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def testcase_expected_suggest():
    """{project_id, tc_id, observed, note}: the Expected Result now and one matching the system's behaviour."""
    data, err = _get_json_dict()
    if err:
        return err
    from agent_testcase_overrides import suggest_expected
    try:
        return jsonify(suggest_expected(str(data.get('project_id') or ''), str(data.get('tc_id') or ''),
                                        str(data.get('observed') or '')[:2000], str(data.get('note') or '')[:1000]))
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400
    except Exception as e:
        logger.error(f"Expected Result suggestion failed: {e}", exc_info=True)
        return jsonify({'error': 'สร้างข้อเสนอ Expected Result ไม่สำเร็จ'}), 500


@bp.route('/api/agent/testcase-expected', methods=['PUT'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def testcase_expected_save():
    """{project_id, tc_id, expected_result, observed, job_id}: adjust the Test Case to the system's behaviour."""
    data, err = _get_json_dict()
    if err:
        return err
    from agent_testcase_overrides import save_override
    try:
        return jsonify(save_override(str(data.get('project_id') or ''), str(data.get('tc_id') or ''),
                                     str(data.get('expected_result') or ''), str(data.get('observed') or ''),
                                     str(data.get('job_id') or ''), _request_username()))
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400
    except Exception as e:
        logger.error(f"Expected Result save failed: {e}", exc_info=True)
        return jsonify({'error': 'บันทึก Expected Result ไม่สำเร็จ'}), 500


@bp.route('/api/agent/testcase-expected', methods=['GET'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def testcase_expected_list():
    """Adjusted Expected Results of the project: {tc_id: {status: pending|confirmed, ...}}."""
    from agent_testcase_overrides import get_overrides
    return jsonify({'overrides': get_overrides(request.args.get('project_id', ''))})


@bp.route('/api/agent/testcase-expected/<action>', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def testcase_expected_decide(action):
    """{project_id, tc_id}: confirm (write into the Knowledge Management Test Case document) or reject
    (give the Test Case its previous Expected Result back)."""
    if action not in ('confirm', 'reject'):
        return jsonify({'error': 'ไม่รู้จักคำสั่งนี้'}), 404
    data, err = _get_json_dict()
    if err:
        return err
    from agent_testcase_overrides import confirm_override, reject_override
    fn = confirm_override if action == 'confirm' else reject_override
    try:
        return jsonify(fn(str(data.get('project_id') or ''), str(data.get('tc_id') or ''), _request_username()))
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400
    except Exception as e:
        logger.error(f"Expected Result {action} failed: {e}", exc_info=True)
        return jsonify({'error': 'ยืนยันไม่สำเร็จ' if action == 'confirm' else 'คืนค่าเดิมไม่สำเร็จ'}), 500


@bp.route('/api/agent/live-run/history/<job_id>/media/<name>', methods=['GET'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def live_run_history_media(job_id, name):
    """Screenshot or video of a failed test, kept with the run history."""
    from agent_run_history import get_media
    try:
        media = get_media(request.args.get('project_id', ''), job_id, name)
    except Exception as e:
        logger.error(f"Run evidence failed: {e}", exc_info=True)
        return jsonify({'error': 'โหลดหลักฐานไม่สำเร็จ'}), 500
    if not media:
        return jsonify({'error': 'ไม่พบไฟล์หลักฐานนี้'}), 404
    resp = Response(media[1], mimetype=media[0])
    resp.headers['Cache-Control'] = 'private, max-age=86400'
    resp.headers['Content-Disposition'] = f'inline; filename="{name}"'
    return resp


@bp.route('/api/agent/live-run/<job_id>/testcase-excel', methods=['GET'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def live_run_testcase_excel(job_id):
    """The project's Test Case document, in its Excel template, with this run's Status and Actual Result.
    A run no longer in memory (backend restarted, older run) is taken from the run history."""
    from agent_live_run import get_job, read_state
    from agent_run_history import get_run, state_of
    from agent_testcase_result_export import ExportError, export_run_to_excel
    project_id = request.args.get('project_id', '')
    job = get_job(job_id, project_id)
    if job and job.get('status') == 'running':
        return jsonify({'error': 'รอให้การรันจบก่อน แล้วค่อยออกไฟล์ผลการทดสอบ'}), 409
    if job:
        pid, state = job['project_id'], read_state(job)
    else:
        run = get_run(project_id, job_id)
        if not run:
            return jsonify({'error': 'ไม่พบการรันนี้'}), 404
        pid, state = run['project_id'], state_of(run)
    name = re.sub(r'[^\w\- ]', '', str(request.args.get('name') or ''))[:60]
    try:
        path, download_name, _ = export_run_to_excel(pid, state, name)
    except ExportError as ee:
        return jsonify({'error': str(ee)}), 404
    except Exception as e:
        logger.error(f"Test Case result export failed: {e}", exc_info=True)
        return jsonify({'error': 'ออกไฟล์ผลการทดสอบไม่สำเร็จ'}), 500
    with open(path, 'rb') as fh:
        data = fh.read()
    try:
        os.remove(path)
    except OSError:
        pass
    return send_file(io.BytesIO(data), as_attachment=True, download_name=download_name,
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')


# ------------------------------------------------------------------------------------------
# Test Data readiness (Phase 3): status per case, files to upload, data probe, suggestions
# ------------------------------------------------------------------------------------------

def _request_username():
    payload = get_request_user_payload() or {}
    return str(payload.get('user') or payload.get('username') or payload.get('sub') or '')


def _td_project_id():
    data = request.get_json(silent=True) if request.is_json else None
    pid = request.args.get('project_id') or (data.get('project_id') if isinstance(data, dict) else '') or ''
    return str(uuid.UUID(str(pid).strip()))


@bp.route('/api/agent/test-data/readiness', methods=['GET'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def test_data_readiness():
    """Readiness of every Test Case, files on hand, menus to probe and probe suggestions."""
    import agent_test_data as td
    import agent_test_files as tf
    pid = _td_project_id()
    try:
        cases = td.load_test_cases(pid)
        result = td.readiness_for_project(pid, cases)
        return jsonify({
            'success': True,
            **result,
            'labels': td.READINESS,
            'files': td.list_test_files(pid),
            'menus': td.probe_menus(pid, cases),
            'suggestions': td.suggestions_for_project(pid, cases),
            'probe': td.probe_credentials_status(pid),
            'run_data': td.run_data_from_specs(pid, cases),
            'rule_ops': td.RULE_OPS,
            'file_recipes': tf.list_recipes(pid),
        })
    except Exception as e:
        logger.error(f"Test data readiness failed: {e}", exc_info=True)
        return jsonify({'error': 'อ่านสถานะ Test Data ไม่สำเร็จ'}), 500


@bp.route('/api/agent/test-data/readiness', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def set_test_data_readiness():
    """{project_id, tc_ids: [...], status: ready|needs_data|needs_file|needs_account|auto, note}"""
    import agent_test_data as td
    data, err = _get_json_dict()
    if err:
        return err
    tc_ids = data.get('tc_ids') if isinstance(data.get('tc_ids'), list) else []
    try:
        n = td.set_readiness(_td_project_id(), [str(t) for t in tc_ids][:1000], str(data.get('status') or ''),
                             note=str(data.get('note') or ''), updated_by=_request_username())
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400
    return jsonify({'success': True, 'updated': n})


@bp.route('/api/agent/test-data/files', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def upload_test_data_file():
    """multipart: file (?project_id=). Saved to <project>/test-files/ for tdFile() in the specs."""
    import agent_test_data as td
    f = request.files.get('file')
    if not f or not f.filename:
        return jsonify({'error': 'ไม่พบไฟล์'}), 400
    data = f.read(td.MAX_TEST_FILE_BYTES + 1)
    try:
        name = td.save_test_file(_td_project_id(), f.filename, data)
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400
    return jsonify({'success': True, 'name': name})


@bp.route('/api/agent/test-data/files/<path:name>', methods=['DELETE'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def delete_test_data_file(name):
    import agent_test_data as td
    try:
        removed = td.delete_test_file(_td_project_id(), name)
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400
    return jsonify({'success': True, 'removed': removed})


@bp.route('/api/agent/test-data/probe', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def start_test_data_probe():
    """{project_id, menus: [...]} log in with the test account and read real rows per menu."""
    import agent_test_data as td
    data, err = _get_json_dict()
    if err:
        return err
    menus = [str(m) for m in (data.get('menus') if isinstance(data.get('menus'), list) else [])][:50]
    try:
        job = td.start_probe(_td_project_id(), menus, started_by=_request_username())
    except RuntimeError as busy:
        return jsonify({'error': 'มีการค้นหาข้อมูลอีกรอบกำลังทำงานอยู่', 'running_job_id': str(busy)}), 409
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400
    return jsonify(job), 202


@bp.route('/api/agent/test-data/probe/<job_id>', methods=['GET'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def test_data_probe_status(job_id):
    import agent_test_data as td
    job = td.get_probe(job_id, request.args.get('project_id', ''))
    if not job:
        return jsonify({'error': 'ไม่พบการค้นหาข้อมูลนี้'}), 404
    return jsonify(job)


@bp.route('/api/agent/test-data/probe-shot', methods=['GET'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def test_data_probe_shot():
    """Screenshot of a menu as the probe saw it (?project_id=&menu=)."""
    import agent_test_data as td
    path = td.probe_screenshot_path(_td_project_id(), request.args.get('menu', ''))
    if not path:
        return jsonify({'error': 'ไม่พบภาพหน้าจอ'}), 404
    resp = send_file(path, mimetype='image/png')
    resp.headers['Cache-Control'] = 'no-store'
    return resp


@bp.route('/api/agent/test-data/pools', methods=['GET'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def test_data_pools():
    """Rows the probe read, per menu."""
    import agent_test_data as td
    return jsonify({'success': True, 'pools': td.load_probe_pools(_td_project_id())})


@bp.route('/api/agent/test-data/template', methods=['GET'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def test_data_template_layout():
    """Layout of an uploaded import template (?project_id=&template=) for the file-recipe form."""
    import agent_test_files as tf
    try:
        return jsonify({'success': True, **tf.template_columns(_td_project_id(), request.args.get('template', ''))})
    except (ValueError, OSError) as ve:
        return jsonify({'error': str(ve) if isinstance(ve, ValueError) else 'ไม่พบไฟล์แม่แบบ'}), 400
    except Exception as e:
        logger.error(f"Read template failed: {e}", exc_info=True)
        return jsonify({'error': 'อ่านไฟล์แม่แบบไม่สำเร็จ (ต้องเป็น .xlsx)'}), 400


@bp.route('/api/agent/test-data/recipes', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def save_test_file_recipe():
    """{project_id, recipe: {name, template, variant, rows, prefix, column, overrides}} make a test
    file from an import template now and again before every run."""
    import agent_test_files as tf
    data, err = _get_json_dict()
    if err:
        return err
    try:
        made = tf.save_recipe(_td_project_id(), data.get('recipe') or {})
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400
    except Exception as e:
        logger.error(f"Make test file failed: {e}", exc_info=True)
        return jsonify({'error': 'สร้างไฟล์ทดสอบไม่สำเร็จ'}), 500
    return jsonify({'success': True, 'recipe': made})


@bp.route('/api/agent/test-data/recipes/<path:name>', methods=['DELETE'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def delete_test_file_recipe(name):
    import agent_test_files as tf
    return jsonify({'success': True, 'removed': tf.delete_recipe(_td_project_id(), name)})


@bp.route('/api/agent/test-data/rules', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def save_test_data_rules():
    """{project_id, menu, rules: [{column, op, value}]} which probed rows may be suggested."""
    import agent_test_data as td
    data, err = _get_json_dict()
    if err:
        return err
    menu = str(data.get('menu') or '').strip()
    if not menu:
        return jsonify({'error': 'ต้องระบุเมนู'}), 400
    try:
        rules = td.save_menu_rules(_td_project_id(), menu, data.get('rules'))
    except Exception as e:
        logger.error(f"Save test data rules failed: {e}", exc_info=True)
        return jsonify({'error': 'บันทึกกฎไม่สำเร็จ'}), 500
    return jsonify({'success': True, 'rules': rules, 'ops': td.RULE_OPS})


@bp.route('/api/agent/test-data/apply', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def apply_test_data_suggestions():
    """{project_id, tc_ids: [...]} put the suggested real values into Test Data and mark ready."""
    import agent_test_data as td
    data, err = _get_json_dict()
    if err:
        return err
    tc_ids = {str(t) for t in (data.get('tc_ids') if isinstance(data.get('tc_ids'), list) else [])}
    try:
        applied = td.apply_suggestions(_td_project_id(), tc_ids, updated_by=_request_username())
    except Exception as e:
        logger.error(f"Apply test data suggestions failed: {e}", exc_info=True)
        return jsonify({'error': 'ใช้ข้อมูลที่แนะนำไม่สำเร็จ'}), 500
    if not applied:
        sugg = td.suggestions_for_project(_td_project_id())
        missing = sorted({k for t in tc_ids for k in (sugg.get(t) or {}).get('missing') or []})
        if missing:
            return jsonify({'error': f"ไม่มีค่าใหม่ให้ใส่ และยังขาด {', '.join(missing)} — "
                                     "ไม่พบค่าจริงในข้อมูลที่สำรวจ ให้ใส่ค่าที่มีอยู่จริงในระบบเองใน Test Data"}), 400
    return jsonify({'success': True, 'applied': applied})


@bp.route('/api/agent/test-data/verify', methods=['GET'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def test_data_verify_plan():
    """What 'find real data and run until it passes' would try, per case."""
    import agent_data_verify as dv
    try:
        plan = dv.candidates_for_project(_td_project_id())
    except Exception as e:
        logger.error(f"Verify plan failed: {e}", exc_info=True)
        return jsonify({'error': 'อ่านรายการไม่สำเร็จ'}), 500
    return jsonify({'success': True, 'cases': [
        {'tc_id': p['tc']['tc_id'], 'need': p['readiness'].get('reason', ''),
         'file': p['readiness']['script']['file'], 'tries': p['tries']} for p in plan]})


@bp.route('/api/agent/test-data/verify', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def start_test_data_verify():
    """{project_id, tc_ids?: [...]} put real values in, run each case, try the next row until it passes."""
    import agent_data_verify as dv
    data, err = _get_json_dict()
    if err:
        return err
    tc_ids = [str(t) for t in (data.get('tc_ids') if isinstance(data.get('tc_ids'), list) else [])][:200]
    try:
        job = dv.start_verify(_td_project_id(), tc_ids or None, started_by=_request_username())
    except RuntimeError as busy:
        return jsonify({'error': 'มีการตรวจข้อมูลอีกรอบกำลังทำงานอยู่', 'running_job_id': str(busy)}), 409
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400
    return jsonify(job), 202


@bp.route('/api/agent/test-data/verify/<job_id>', methods=['GET'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def test_data_verify_status(job_id):
    import agent_data_verify as dv
    job = dv.get_verify(job_id, request.args.get('project_id', ''))
    if not job:
        return jsonify({'error': 'ไม่พบการตรวจข้อมูลนี้'}), 404
    return jsonify(job)


@bp.route('/api/agent/project-scripts/<project_id>', methods=['GET'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def list_project_scripts(project_id):
    """The spec files currently saved for the project (the latest generated set)."""
    if not is_valid_uuid(project_id):
        return jsonify({'error': 'Invalid project_id format (UUID required)'}), 400
    from agent_playwright_automation import list_current_suites
    suites = list_current_suites(project_id)
    return jsonify({
        'suites': suites,
        'total_generated': sum(x['test_count'] for x in suites),
        'files': len(suites),
    })


@bp.route('/api/agent/save-test-code', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=False, validate_uuid=True)
def save_test_code():
    data, err = _get_json_dict()
    if err:
        return err
    filename = data.get('file_name')
    code = data.get('code', '')
    if not filename or not isinstance(filename, str):
        return jsonify({'error': 'Missing file_name'}), 400
    if not isinstance(code, str):
        return jsonify({'error': 'code must be a string'}), 400

    # Enforce project-level authorization (including unscoped top-level files for project-scoped users)
    scope_err = _enforce_test_file_project_scope(filename, data.get('project_id'))
    if scope_err is not None:
        return scope_err

    try:
        from agent_5_test_runner import save_playwright_test_code
        ok, msg = save_playwright_test_code(filename, code)
        if ok:
            return jsonify({'success': True, 'message': msg})
        return jsonify({'success': False, 'error': msg}), 400
    except Exception as e:
        logger.error(f"Error saving test code: {e}", exc_info=True)
        return jsonify({'error': 'Failed to save test code'}), 500


@bp.route('/api/agent/run-test', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=False, validate_uuid=True)
def run_test():
    data, err = _get_json_dict()
    if err:
        return err
    filename = data.get('file_name')
    project_id = data.get('project_id')
    code = data.get('code', '')
    selected_test_cases = data.get('selected_test_cases') if isinstance(data.get('selected_test_cases'), list) else []
    recorded_actions = data.get('recorded_actions') if isinstance(data.get('recorded_actions'), list) else []
    evaluate_accuracy = bool(data.get('evaluate_accuracy', True))

    if not filename or not isinstance(filename, str):
        return jsonify({'error': 'Missing file_name'}), 400
    if not isinstance(code, str):
        return jsonify({'error': 'code must be a string'}), 400

    scope_err = _enforce_test_file_project_scope(filename, project_id)
    if scope_err is not None:
        return scope_err

    try:
        from agent_5_test_runner import _resolve_test_file, run_playwright_test, save_playwright_test_code
        try:
            _resolve_test_file(filename)
        except ValueError as path_err:
            return jsonify({'success': False, 'error': str(path_err)}), 400

        if code and code.strip():
            ok_save, save_msg = save_playwright_test_code(filename, code)
            if not ok_save:
                return jsonify({'success': False, 'error': save_msg}), 400

        from agent_5_test_runner import run_playwright_test_detailed
        run = run_playwright_test_detailed(filename)
        success, output = run['success'], run['output']

        accuracy_report = None
        if evaluate_accuracy and project_id:
            try:
                from agent_playwright_automation import evaluate_automation_business_and_flow_accuracy
                ok_acc, acc_res = evaluate_automation_business_and_flow_accuracy(
                    project_id=project_id,
                    file_name=filename,
                    code=code or _read_spec_code(filename),
                    test_output=output,
                    run_passed=success,
                    selected_test_cases=selected_test_cases,
                    recorded_actions=recorded_actions,
                    run_results=run['results'],
                    # Nothing ran: an AI review of the code would only add cost.
                    review_with_ai=run['verdict'] not in ('not_run', 'error'),
                )
                if ok_acc:
                    accuracy_report = acc_res
            except Exception as acc_err:
                logger.warning(f"Accuracy evaluation note: {acc_err}")

        return jsonify({
            # success: no test failed (Playwright exit code). verdict tells passed from skipped.
            'success': success,
            'output': output,
            'results': run['results'],
            'counts': run['counts'],
            'verdict': run['verdict'],
            'accuracy_report': accuracy_report,
        })
    except Exception as e:
        logger.error(f"Error executing test: {e}", exc_info=True)
        return jsonify({'error': 'Failed to execute Playwright test'}), 500


@bp.route('/api/agent/evaluate-automation-accuracy', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def evaluate_automation_accuracy():
    data, err = _get_json_dict()
    if err:
        return err
    project_id = data.get('project_id')
    filename = str(data.get('file_name') or 'suite.spec.ts')[:255]
    code = str(data.get('code') or '')[:200_000]
    test_output = str(data.get('test_output') or '')[:50_000]
    run_passed = data.get('run_passed')
    selected_test_cases = data.get('selected_test_cases') if isinstance(data.get('selected_test_cases'), list) else []
    recorded_actions = data.get('recorded_actions') if isinstance(data.get('recorded_actions'), list) else []
    # Per-test rows of the last run of this file, sent back by the page; None = not run yet.
    raw_results = data.get('run_results')
    run_results = None
    if isinstance(raw_results, list):
        run_results = [
            {
                'title': str(r.get('title') or '')[:300],
                'tc_id': str(r.get('tc_id') or '')[:80],
                'status': r.get('status') if r.get('status') in ('passed', 'failed', 'skipped', 'fixme', 'flaky') else 'unknown',
                'reason': str(r.get('reason') or '')[:300],
            }
            for r in raw_results[:500] if isinstance(r, dict)
        ]

    try:
        from agent_playwright_automation import evaluate_automation_business_and_flow_accuracy
        ok, report = evaluate_automation_business_and_flow_accuracy(
            project_id=project_id,
            file_name=filename,
            code=code,
            test_output=test_output,
            run_passed=run_passed,
            selected_test_cases=selected_test_cases,
            recorded_actions=recorded_actions,
            run_results=run_results,
        )
        if ok:
            return jsonify({'success': True, 'accuracy_report': report})
        return jsonify({'error': 'Failed to evaluate automation accuracy'}), 500
    except Exception as e:
        logger.error(f"Error evaluating automation accuracy: {e}", exc_info=True)
        return jsonify({'error': 'Failed to evaluate automation accuracy'}), 500


@bp.route('/api/agent/map_test_card', methods=['POST'])
@menu_required('qa_automate', 'qa_board', 'qa_analysis_diagram')
@project_access_required(required=True, validate_uuid=True)
def map_test_card():
    """
    Auto-maps a Trello card or sitemap screen to Target URL, matched Test Cases, suggested Test Steps,
    recommended dual execution mode ('playwright_automation' vs 'ai_inspection'), and TC automation coverage.
    """
    data, err = _get_json_dict()
    if err:
        return err
    project_id = data.get('project_id')
    card_data = data.get('card_data') if isinstance(data.get('card_data'), dict) else {}

    try:
        from agent_card_tester import resolve_card_test_mapping
        from card_automation_service import detect_card_execution_mode, get_project_automated_tc_map
        from routes.board_cards import _load_card_analysis_from_db

        result = resolve_card_test_mapping(project_id, card_data)
        if not isinstance(result, dict):
            result = {'success': True, 'test_cases': []}

        # Merge persisted analyzed_test_cases_json for this card (takes priority)
        card_id = card_data.get('id') or card_data.get('saved_id') or card_data.get('ext_card_id')
        analyzed_tcs = []
        if card_id:
            _meta, analysis = _load_card_analysis_from_db(project_id, str(card_id))
            if isinstance(analysis, dict) and isinstance(analysis.get('test_cases'), list):
                analyzed_tcs = analysis['test_cases']

        if analyzed_tcs:
            merged_tcs = []
            seen_ids = set()
            for tc in analyzed_tcs:
                if not isinstance(tc, dict):
                    continue
                tid = str(tc.get('tc_id') or tc.get('id') or '').strip()
                if tid:
                    seen_ids.add(tid.upper())
                merged_tcs.append({
                    'id': tid or 'TC-001',
                    'tc_id': tid or 'TC-001',
                    'title': tc.get('title') or '',
                    'priority': tc.get('priority') or 'Medium',
                    'category': tc.get('category') or 'Functional',
                    'type': tc.get('category') or 'Positive',
                    'preconditions': tc.get('preconditions') or '-',
                    'steps': tc.get('steps') or [],
                    'expected_result': tc.get('expected_result') or '-',
                    'status': tc.get('status') or 'new',
                    'source': 'kb_analysis',
                })
            for existing_tc in (result.get('test_cases') or []):
                if not isinstance(existing_tc, dict):
                    continue
                etid = str(existing_tc.get('tc_id') or existing_tc.get('id') or '').strip()
                if etid and etid.upper() in seen_ids:
                    continue
                merged_tcs.append(existing_tc)
            result['test_cases'] = merged_tcs

        recommended_mode, mode_reason = detect_card_execution_mode(
            execution_mode='auto',
            test_cases=analyzed_tcs if analyzed_tcs else (result.get('test_cases') or []),
            card_title=card_data.get('title') or '',
            card_description=card_data.get('description') or '',
            card_type=card_data.get('type') or card_data.get('card_type') or '',
            card_labels=card_data.get('labels'),
        )
        result['recommended_mode'] = recommended_mode
        result['mode_reason'] = mode_reason
        result['analyzed_test_cases'] = analyzed_tcs
        result['automated_tc_map'] = get_project_automated_tc_map(project_id)
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error mapping test card: {e}", exc_info=True)
        return jsonify({'error': 'Failed to map test card'}), 500


@bp.route('/api/agent/execute_test_card', methods=['POST'])
@menu_required('qa_automate', 'qa_board', 'qa_analysis_diagram')
@project_access_required(required=True, validate_uuid=True)
def execute_test_card():
    """
    Dual-mode Card Test Execution:
      - 'playwright_automation': Generates & executes Playwright .spec.ts covering Card Test Cases
        and persists it into QA Test Automation storage with TC coverage tracking.
      - 'ai_inspection': Runs AI Agent inspection & structured verdict for non-Test-Case cards.
      - 'auto': Smartly selects mode based on whether Card has Test Cases vs is non-TC.
    """
    data, err = _get_json_dict()
    if err:
        return err
    project_id = data.get('project_id')
    raw_target_url = data.get('target_url')
    if data.get('execution_mode') != 'ai_inspection':   # this mode never opens the website
        from agent_live_run import is_running
        from card_target import is_placeholder_site
        if is_placeholder_site(raw_target_url):
            return jsonify({'error': 'ยังไม่ได้ตั้งเว็บของโปรเจกต์นี้ — ใส่ Site URL ในหน้าจัดการโปรเจกต์ หรือกรอก Base URL ก่อนรัน'}), 400
        if is_running():
            return jsonify({'error': 'QA Test Automation กำลังรันอยู่และใช้บัญชีทดสอบเดียวกัน รอให้รันจบหรือกดหยุดก่อน'}), 409
    if raw_target_url:
        from agent_playwright_automation import validate_navigation_url
        try:
            validate_navigation_url(raw_target_url)
        except ValueError as url_err:
            return jsonify({'error': str(url_err)}), 400

    try:
        from card_automation_service import execute_smart_card_test
        result = execute_smart_card_test(project_id, data)
        if isinstance(result, dict) and result.get('success') is False:
            return jsonify(result), 400
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error executing test card: {e}", exc_info=True)
        return jsonify({'error': 'Failed to execute test card'}), 500


@bp.route('/api/agent/test_runs', methods=['GET'])
@menu_required('qa_automate', 'qa_board', 'qa_analysis_diagram')
@project_access_required(required=True, validate_uuid=True)
def get_test_runs():
    """
    Returns historical test runs for a project.
    """
    project_id = request.args.get('project_id')
    raw_limit = request.args.get('limit', '50')
    try:
        limit = int(raw_limit)
    except (TypeError, ValueError):
        return jsonify({'error': 'limit must be an integer'}), 400
    if limit < 1:
        return jsonify({'error': 'limit must be >= 1'}), 400
    limit = min(limit, 200)

    try:
        from agent_card_tester import get_project_test_runs
        runs = get_project_test_runs(project_id, limit)
        return jsonify({'success': True, 'test_runs': runs})
    except Exception as e:
        logger.error(f"Error getting test runs: {e}", exc_info=True)
        return jsonify({'error': 'Failed to load test runs'}), 500


@bp.route('/api/agent/heal-test', methods=['POST'])
@menu_required('qa_automate')
@project_access_required(required=False, validate_uuid=True)
def heal_test():
    data, err = _get_json_dict()
    if err:
        return err
    filename = data.get('file_name')
    test_output = data.get('test_output')
    original_code = data.get('original_code')

    if not isinstance(filename, str) or not filename.strip() or not isinstance(test_output, str) or not test_output.strip() or not isinstance(original_code, str) or not original_code.strip():
        return jsonify({'error': 'Missing required fields for self-healing'}), 400

    scope_err = _enforce_test_file_project_scope(filename, data.get('project_id'))
    if scope_err is not None:
        return scope_err

    try:
        from agent_5_test_runner import _resolve_test_file, run_self_healing
        try:
            _resolve_test_file(filename)
        except ValueError as path_err:
            return jsonify({'error': str(path_err)}), 400

        success, result = run_self_healing(filename, test_output, original_code)
        if success:
            return jsonify({'success': True, 'healing_result': result})
        return jsonify({'error': 'Self-healing analysis failed'}), 500
    except Exception as e:
        logger.error(f"Error in self-healing: {e}", exc_info=True)
        return jsonify({'error': 'Self-healing analysis failed'}), 500


@bp.route('/api/agent/portable-bundle-status', methods=['GET'])
@menu_required('qa_automate')
def portable_bundle_status():
    """Whether this server can build the no-install (Windows) Playwright package."""
    from agent_portable_bundle import full_bundle_status, playwright_version
    status = full_bundle_status()
    status['playwright_version'] = playwright_version()
    return jsonify(status)


@bp.route('/api/agent/download-tests/<project_id>', methods=['GET'])
@menu_required('qa_automate')
@project_access_required(required=True, validate_uuid=True)
def download_test_scripts(project_id):
    """
    Downloads all generated test scripts for a project as a ZIP file.
    Strictly validates project_id as UUID and confines lookups inside PLAYWRIGHT_TESTS_DIR.
    """
    if not is_valid_uuid(project_id):
        return jsonify({'error': 'Invalid project_id format (UUID required)'}), 400
    canonical_pid = str(uuid.UUID(project_id.strip()))

    try:
        from agent_5_test_runner import PLAYWRIGHT_TESTS_DIR
        base_real = os.path.realpath(PLAYWRIGHT_TESTS_DIR)
        project_tests_dir = os.path.realpath(os.path.join(base_real, canonical_pid))
        if os.path.commonpath([base_real, project_tests_dir]) != base_real or project_tests_dir == base_real:
            return jsonify({'error': 'Invalid project test directory'}), 400
        if not os.path.isdir(project_tests_dir):
            return jsonify({'error': 'No test scripts found for this project.'}), 404

        package = (request.args.get('package') or '').strip().lower()
        try:   # include the current Test Data (test-data.json) in the download
            from agent_test_data import write_test_data_file
            write_test_data_file(canonical_pid)
        except Exception as td_err:
            logger.info(f"test-data.json not written: {td_err}")
        if package in ('full', 'lite'):
            from agent_portable_bundle import BundleError, build_bundle
            try:
                zip_path, download_name = build_bundle(
                    project_tests_dir,
                    canonical_pid,
                    flavour=package,
                    name=request.args.get('name', ''),
                    base_url=request.args.get('base_url', ''),
                )
            except BundleError as be:
                return jsonify({'error': str(be)}), 409
            return send_file(
                zip_path,
                download_name=download_name,
                as_attachment=True,
                mimetype='application/zip',
                conditional=True,
            )

        memory_file = io.BytesIO()
        added_count = 0
        with zipfile.ZipFile(memory_file, 'w', zipfile.ZIP_DEFLATED) as zf:
            for root, _, files in os.walk(project_tests_dir):
                for file in files:
                    if file.endswith('.ts'):
                        file_path = os.path.join(root, file)
                        if os.path.islink(file_path):
                            continue
                        real_file = os.path.realpath(file_path)
                        if os.path.commonpath([project_tests_dir, real_file]) != project_tests_dir:
                            continue
                        archive_path = os.path.relpath(real_file, project_tests_dir)
                        zf.write(real_file, archive_path)
                        added_count += 1

        if added_count == 0:
            return jsonify({'error': 'No test scripts found for this project.'}), 404

        memory_file.seek(0)
        return send_file(
            memory_file,
            download_name=f"test_automation_{canonical_pid}.zip",
            as_attachment=True,
            mimetype='application/zip',
        )
    except Exception as e:
        logger.error(f"Error downloading tests: {e}", exc_info=True)
        return jsonify({'error': 'Failed to package test scripts'}), 500


_BOT_TTS_CACHE: Dict[str, Tuple[bytes, str, str, str]] = {}
_BOT_TTS_CACHE_BYTES = 0
_BOT_TTS_CACHE_MAX_ITEMS = 120
_BOT_TTS_CACHE_MAX_BYTES = 32 * 1024 * 1024  # 32 MB RAM cap per worker
_BOT_TTS_LOCK = threading.Lock()
_GEMINI_TTS_COOLDOWN_UNTIL = 0.0
_TTS_DISK_CACHE_DIR = Path(BASE_DIR) / "cache" / "tts_cache"
_TTS_EXECUTOR = ThreadPoolExecutor(max_workers=4)

_GEMINI_TTS_ALLOWED_VOICES = {
    "Zephyr", "Puck", "Charon", "Kore", "Fenrir", "Leda", "Orus", "Aoede",
    "Callirrhoe", "Autonoe", "Enceladus", "Iapetus", "Umbriel", "Algieba",
    "Despina", "Erinome", "Algenib", "Rasalgethi", "Laomedeia", "Achernar",
    "Alnilam", "Schedar", "Gacrux", "Pulcherrima", "Achird", "Zubenelgenubi",
    "Vindemiatrix", "Sadachbia", "Sadaltager", "Sulafat",
}

_GEMINI_VOICE_DEFAULTS = {
    "bot": ("Achird", "น้ำเสียงผู้ชายนุ่มนวล ฉลาด อารมณ์ดี เป็นกันเอง พูดภาษาไทยและอังกฤษชัดเจนจังหวะลื่นไหล"),
    "diagram": ("Orus", "น้ำเสียงชายวัยกลางคนอายุ 48 ปี สุขุม นุ่มลึก ใจเย็น จังหวะชัดเจนแบบสถาปนิกระบบผู้เชี่ยวชาญ"),
    "doc_creation": ("Sulafat", "น้ำเสียงผู้หญิงวัย 42 ปี อบอุ่น อ่อนโยน เป็นมิตร ออกเสียงชัดถ้อยชัดคำและละเอียดรอบคอบ"),
    "consult": ("Charon", "น้ำเสียงชายอาวุโสวัย 58 ปี ทุ้มนุ่ม มีภูมิฐาน น่าเชื่อถือ พูดเนิบช้ามั่นคงแบบที่ปรึกษาอาวุโส"),
    "performance": ("Fenrir", "น้ำเสียงชายวัยทำงานอายุ 35 ปี กระฉับกระเฉง มุ่งมั่น จริงจัง และมีพลังแบบวิศวกรสายเพอร์ฟอร์แมนซ์"),
    "automation": ("Puck", "น้ำเสียงชายหนุ่มอายุ 29 ปี สดใส ทันสมัย คล่องแคล่ว พูดจังหวะกระชับตื่นตัว"),
    "research": ("Aoede", "น้ำเสียงผู้หญิงวัย 38 ปี ฉลาด คล่องแคล่ว มั่นใจ สดใสแบบนักวิจัยสมัยใหม่"),
    "security": ("Alnilam", "น้ำเสียงชายวัย 45 ปี ทุ้มหนักแน่น เด็ดขาด เข้มแข็ง น่าเชื่อถือแบบผู้พิทักษ์ความปลอดภัยระบบ"),
    "board_card": ("Kore", "น้ำเสียงผู้หญิงวัย 46 ปี สุขุม ฉะฉาน เป็นระเบียบ มั่นคง น่าเชื่อถือแบบผู้บริหารควบคุมภารกิจ"),
}

# Server-side allowlist for TTS voice styles (blocks prompt injection & cache-busting via freeform voiceStyle)
_GEMINI_TTS_STYLE_PRESETS: Dict[str, str] = {
    "default": _GEMINI_VOICE_DEFAULTS["bot"][1],
    "friendly": "น้ำเสียงสุภาพ เป็นกันเอง อบอุ่น ชัดถ้อยชัดคำ จังหวะเป็นธรรมชาติ",
    "professional": "น้ำเสียงมืออาชีพ สุขุม มั่นคง น่าเชื่อถือ พูดชัดเจน",
    "calm": "น้ำเสียงนุ่มนวล ใจเย็น ฟังสบาย จังหวะเนิบช้าชัดเจน",
    "energetic": "น้ำเสียงกระฉับกระเฉง สดใส ตื่นตัว และมีพลัง",
    "authoritative": "น้ำเสียงทุ้มหนักแน่น เด็ดขาด มั่นใจ น่าเชื่อถือ",
    **{k: v[1] for k, v in _GEMINI_VOICE_DEFAULTS.items()},
}

_GEMINI_TTS_ALLOWED_STYLE_TEXTS = {
    v.strip(): k for k, v in _GEMINI_TTS_STYLE_PRESETS.items()
}


def _resolve_tts_voice_style(requested_style: Any, base_target: str) -> Tuple[str, str]:
    """
    Map client voiceStyle strictly onto server-side preset allowlist.
    Returns (preset_id, safe_style_prompt_text). Never returns raw client text!
    """
    fallback_preset = base_target if base_target in _GEMINI_VOICE_DEFAULTS else "bot"
    fallback_text = _GEMINI_VOICE_DEFAULTS[fallback_preset][1]

    if not isinstance(requested_style, str):
        return fallback_preset, fallback_text

    cleaned = requested_style.strip()
    if not cleaned:
        return fallback_preset, fallback_text

    low = cleaned.lower()
    if low in _GEMINI_TTS_STYLE_PRESETS:
        return low, _GEMINI_TTS_STYLE_PRESETS[low]

    matched_preset = _GEMINI_TTS_ALLOWED_STYLE_TEXTS.get(cleaned)
    if matched_preset:
        return matched_preset, _GEMINI_TTS_STYLE_PRESETS[matched_preset]

    return fallback_preset, fallback_text


def _put_tts_mem_cache(key: str, entry: Tuple[bytes, str, str, str]) -> None:
    """Insert an audio clip into _BOT_TTS_CACHE while enforcing item and byte caps."""
    global _BOT_TTS_CACHE_BYTES
    audio_len = len(entry[0] or b"")
    if audio_len > _BOT_TTS_CACHE_MAX_BYTES:
        return
    with _BOT_TTS_LOCK:
        old = _BOT_TTS_CACHE.pop(key, None)
        if old is not None:
            _BOT_TTS_CACHE_BYTES = max(0, _BOT_TTS_CACHE_BYTES - len(old[0] or b""))
        while _BOT_TTS_CACHE and (
            len(_BOT_TTS_CACHE) >= _BOT_TTS_CACHE_MAX_ITEMS
            or (_BOT_TTS_CACHE_BYTES + audio_len) > _BOT_TTS_CACHE_MAX_BYTES
        ):
            oldest_key = next(iter(_BOT_TTS_CACHE))
            removed = _BOT_TTS_CACHE.pop(oldest_key, None)
            if removed is not None:
                _BOT_TTS_CACHE_BYTES = max(0, _BOT_TTS_CACHE_BYTES - len(removed[0] or b""))
        _BOT_TTS_CACHE[key] = entry
        _BOT_TTS_CACHE_BYTES += audio_len


_TTS_PHONETIC_MAP = [
    (r"Spectra\s*Bot", "สเปกตร้าบอท"),
    (r"Spectra\s*QA", "สเปกตร้า คิวเอ"),
    (r"Full\s*Spectrum", "ฟูลสเปกตรัม"),
    (r"\bSpectra\b", "สเปกตร้า"),
    (r"Master\s*Agent", "มาสเตอร์เอเจนต์"),
    (r"Robot\s*Framework", "โรบอตเฟรมเวิร์ก"),
    (r"Test\s*Automation", "เทสต์ออโตเมชัน"),
    (r"Test\s*Cases?", "เทสต์เคส"),
    (r"Test\s*Plan", "เทสต์แพลน"),
    (r"Load\s*Testing", "โหลดเทสติ้ง"),
    (r"Load\s*Test", "โหลดเทสต์"),
    (r"Stress\s*Test", "สเตรสเทสต์"),
    (r"Spike\s*Test", "สไปก์เทสต์"),
    (r"Smoke\s*Test", "สโมกเทสต์"),
    (r"Unit\s*Test", "ยูนิตเทสต์"),
    (r"End[-\s]?to[-\s]?End", "เอนด์ทูเอนด์"),
    (r"Analysis\s*Diagram", "อะแนลิซิส ไดอะแกรม"),
    (r"Document\s*Creation|Doc\s*Creation", "ด็อกคิวเมนต์ ครีเอชัน"),
    (r"Board\s*Card", "บอร์ดการ์ด"),
    (r"Exit\s*Criteria", "เอ็กซิต ไครทีเรีย"),
    (r"Knowledge\s*Base", "โนว์เลดจ์เบส"),
    (r"Gap\s*Analysis", "แก๊ป อะแนลิซิส"),
    (r"Sequence\s*Diagram", "ซีเควนซ์ ไดอะแกรม"),
    (r"User\s*Flow", "ยูสเซอร์โฟลว์"),
    (r"System\s*Flow", "ซิสเต็มโฟลว์"),
    (r"CI\s*/\s*CD", "ซีไอซีดี"),
    (r"k6\s*/\s*JMeter", "เคซิกซ์ หรือ เจมิเตอร์"),
    (r"\bOWASP\s*Top\s*10\b", "โอวาสป์ ท็อปเท็น"),
    (r"\bOWASP\b", "โอวาสป์"),
    (r"\bPlaywright\b", "เพลย์ไรต์"),
    (r"\bSelenium\b", "เซเลเนียม"),
    (r"\bCypress\b", "ไซเพรส"),
    (r"\bPostman\b", "โพสต์แมน"),
    (r"\bSwagger\b", "สแวกเกอร์"),
    (r"\bJMeter\b", "เจมิเตอร์"),
    (r"\bk6\b", "เคซิกซ์"),
    (r"\bGitHub\b", "กิตฮับ"),
    (r"\bDocker\b", "ด็อกเกอร์"),
    (r"\bJira\b", "จิร่า"),
    (r"\bTrello\b", "เทรลโล"),
    (r"\b3D\b", "สามมิติ"),
    (r"\bE2E\b", "อีทูอี"),
    (r"\bQA\b", "คิวเอ"),
    (r"\bAI\b", "เอไอ"),
    (r"\bUI\b", "ยูไอ"),
    (r"\bUX\b", "ยูเอ็กซ์"),
    (r"\bAPI\b", "เอพีไอ"),
    (r"\bSRS\b", "เอสอาร์เอส"),
    (r"\bUAT\b", "ยูเอที"),
    (r"\bSLA\b", "เอสแอลเอ"),
    (r"\bOCR\b", "โอซีอาร์"),
    (r"\bPDF\b", "พีดีเอฟ"),
    (r"\bJWT\b", "เจดับเบิลยูที"),
    (r"\bXSS\b", "เอ็กซ์เอสเอส"),
    (r"\bSQLi\b", "เอสคิวแอลอินเจกชัน"),
    (r"\bSQL\b", "เอสคิวแอล"),
    (r"\bREST\b", "เรสต์"),
    (r"\bGraphQL\b", "กราฟคิวแอล"),
    (r"\b2FA\b", "ทูเอฟเอ"),
    (r"\bMCP\b", "เอ็มซีพี"),
    (r"\bP95\b", "พีเก้าสิบห้า"),
    (r"\bP99\b", "พีเก้าสิบเก้า"),
    (r"\bVUs?\b", "วียู"),
    (r"\bPerformance\b", "เพอร์ฟอร์แมนซ์"),
    (r"\bSecurity\b", "ซีเคียวริตี้"),
    (r"\bAutomation\b", "ออโตเมชัน"),
    (r"\bConsult\b", "คอนซัลต์"),
    (r"\bResearch\b", "รีเสิร์ช"),
    (r"\bDiagrams?\b", "ไดอะแกรม"),
    (r"\bKanban\b", "คัมบัง"),
    (r"\bSprint\b", "สปรินต์"),
    (r"\bRelease\b", "รีลีส"),
    (r"\bProduction\b", "โปรดักชัน"),
    (r"\bRequirements?\b", "รีไควร์เมนต์"),
    (r"\bRegression\b", "รีเกรสชัน"),
    (r"\bDashboard\b", "แดชบอร์ด"),
    (r"\bFrontend\b", "ฟรอนต์เอนด์"),
    (r"\bBackend\b", "แบ็กเอนด์"),
    (r"\bDatabase\b", "ดาต้าเบส"),
    (r"\bServer\b", "เซิร์ฟเวอร์"),
    (r"\bCloud\b", "คลาวด์"),
    (r"\bDeploy\b", "ดีพลอย"),
    (r"\bLatency\b", "ลาเทนซี"),
    (r"\bThroughput\b", "ทรูพุต"),
    (r"\bTimeout\b", "ไทม์เอาต์"),
    (r"\bError\b", "เออร์เรอร์"),
    (r"\bToken\b", "โทเคน"),
    (r"\bCache\b", "แคช"),
    (r"\bActive\b", "แอ็กทีฟ"),
    (r"\bIdle\b", "ไอเดิล"),
    (r"\bOnline\b", "ออนไลน์"),
    (r"\bOffline\b", "ออฟไลน์"),
    (r"\bStandby\b", "สแตนด์บาย"),
    (r"\bStatus\b", "สเตตัส"),
    (r"\bChecklist\b", "เช็กลิสต์"),
    (r"\bWorkflow\b", "เวิร์กโฟลว์"),
    (r"\bPipeline\b", "ไปป์ไลน์"),
    (r"\bProfile\b", "โปรไฟล์"),
    (r"\bReport\b", "รีพอร์ต"),
    (r"\bSystem\b", "ซิสเต็ม"),
    (r"\bAgents?\b", "เอเจนต์"),
    (r"\bPrompts?\b", "พรอมต์"),
    (r"\bScripts?\b", "สคริปต์"),
    (r"\bLogin\b", "ล็อกอิน"),
    (r"\bDefects?\b", "ดีเฟกต์"),
    (r"\bBugs?\b", "บั๊ก"),
    (r"\bFlows?\b", "โฟลว์"),
    (r"\bCode\b", "โค้ด"),
    (r"\bVoice\b", "วอยซ์"),
    (r"\bChat\b", "แชต"),
    (r"\bTeam\b", "ทีม"),
    (r"\bLab\b", "แล็บ"),
    (r"\bOkay?\b|\bOK\b", "โอเค"),
    (r"\bBots?\b", "บอท"),
    (r"\bTests?\b", "เทสต์"),
]


def _format_thai_time_match(match: re.Match) -> str:
    h = int(match.group(1))
    m = int(match.group(2))
    if m == 0:
        return f" {h} นาฬิกาตรง "
    return f" {h} นาฬิกา {m} นาที "


def _clean_bot_tts_text(raw: str) -> str:
    txt = str(raw or "")
    txt = re.sub(r"```[\s\S]*?```", " ", txt)
    txt = re.sub(r"`([^`]+)`", r" \1 ", txt)
    txt = re.sub(r"\*\*([^*]+)\*\*", r"\1", txt)
    txt = re.sub(r"\[([^\]]+)\]", r" \1 ", txt)
    txt = re.sub(r"https?://\S+", " ", txt)

    txt = re.sub(r"(?m)^\s*[-*•▪►▸●]\s*", ", ", txt)
    txt = re.sub(r"(?m)^\s*\d+[\.\)]\s+", ", ", txt)
    txt = re.sub(r"\n+", ", ", txt)

    txt = re.sub(r"ดร\.\s*", "ดอกเตอร์ ", txt)
    txt = re.sub(r"\b(\d{1,2})[:\.](\d{2})\s*น\.?", _format_thai_time_match, txt)
    txt = re.sub(r"\b(\d{1,2}):(\d{2})\b", _format_thai_time_match, txt)
    txt = re.sub(r"พ\.ศ\.\s*", "พุทธศักราช ", txt)
    txt = re.sub(r"\s*&\s*", " และ ", txt)
    txt = re.sub(r"(\d+)\s*%", r"\1 เปอร์เซ็นต์", txt)
    txt = re.sub(r"\s*[—–|:]\s*", ", ", txt)
    txt = re.sub(r"\.\.\.+|…", ", ", txt)

    for pattern, repl in _TTS_PHONETIC_MAP:
        txt = re.sub(pattern, repl, txt, flags=re.IGNORECASE)

    txt = re.sub(r"(?<=[\u0E00-\u0E7Fa-zA-Z])\s*/\s*(?=[\u0E00-\u0E7Fa-zA-Z])", " หรือ ", txt)
    txt = re.sub(r"[!！?？]+\s+(?=[^\s])", ", ", txt)
    txt = re.sub(r"[^\u0E00-\u0E7Fa-zA-Z0-9\s,!?]", " ", txt)
    txt = re.sub(r"(?<=[\u0E00-\u0E7F])(?=[A-Za-z])", " ", txt)
    txt = re.sub(r"(?<=[A-Za-z])(?=[\u0E00-\u0E7F])", " ", txt)
    txt = re.sub(r"(นะครับ|นะคะ|ครับผม|ครับ|ค่ะ)\s+(?=[^\s,!?\.\d])", r"\1, ", txt)
    txt = re.sub(r"\s*,\s*(?:,\s*)+", ", ", txt)
    txt = re.sub(r"\s*,\s*", ", ", txt)
    txt = re.sub(r"^\s*[,!?]+\s*", "", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt[:720]


@bp.route('/api/qa/companion-chat', methods=['POST'])
@menu_required('master_agent')
def api_qa_companion_chat():
    """Natural conversational chat for 3D Spectra Bot & the 8 Dr. Scientists (strictly excluded from Admin role)."""
    data, err = _get_json_dict()
    if err:
        return err

    messages, msg_err = _validate_chat_messages(data.get('messages'))
    if msg_err:
        return jsonify({'error': msg_err}), 400

    persona_raw = data.get('persona')
    if persona_raw is not None and not isinstance(persona_raw, dict):
        return jsonify({'error': 'persona must be an object'}), 400
    persona = persona_raw if isinstance(persona_raw, dict) else {}

    raw_persona_id = data.get('persona_id')
    if not raw_persona_id:
        raw_persona_id = persona.get('id') or persona.get('targetId') or persona.get('persona_id') or persona.get('name')
    persona_id = str(raw_persona_id).strip()[:80] if raw_persona_id is not None and str(raw_persona_id).strip() else None

    active_agents = data.get('active_agents')
    if active_agents is None:
        active_agents = persona.get('active_agents')
    if isinstance(active_agents, list):
        active_agents = [str(a).strip()[:64] for a in active_agents[:16] if str(a).strip()]
    elif isinstance(active_agents, str):
        active_agents = active_agents.strip()[:300]
    else:
        active_agents = None

    try:
        from orchestrator.master_agent import MasterAgent
        run_fn = MasterAgent.run_companion
        sig = inspect.signature(run_fn)
        params = sig.parameters
        if 'persona_id' in params or any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()):
            result = run_fn(
                messages,
                persona=persona,
                persona_id=persona_id,
                active_agents=active_agents,
            )
        else:
            result = run_fn(messages, persona)

        if isinstance(result, dict):
            ok = bool(result.get('success', True))
            resp_body: Dict[str, Any] = {
                'success': ok,
                'response': str(result.get('response') or ''),
                'persona_id': result.get('persona_id') or persona_id,
                'fallback': bool(result.get('fallback', not ok)),
            }
            if not ok:
                resp_body['fallback'] = True
                resp_body['error'] = str(result.get('error') or 'Companion chat service temporarily unavailable')
                return jsonify(resp_body), 503
            return jsonify(resp_body), 200

        return jsonify({
            'success': True,
            'response': str(result or ''),
            'persona_id': persona_id,
            'fallback': False,
        }), 200
    except Exception as e:
        logger.error(f"Error in api_qa_companion_chat: {e}", exc_info=True)
        return jsonify({'success': False, 'error': 'Companion chat request failed', 'fallback': True}), 500


def _clean_gemini_tts_text(raw: str) -> str:
    """Clean text for bilingual Gemini 2.5 Flash TTS: keeps fluent English tech terms while smoothing Thai phrasing & clock times."""
    txt = str(raw or "")
    txt = re.sub(r"```[\s\S]*?```", " ", txt)
    txt = re.sub(r"`([^`]+)`", r" \1 ", txt)
    txt = re.sub(r"\*\*([^*]+)\*\*", r"\1", txt)
    txt = re.sub(r"\[([^\]]+)\]", r" \1 ", txt)
    txt = re.sub(r"https?://\S+", " ", txt)

    txt = re.sub(r"(?m)^\s*[-*•▪►▸●]\s*", ", ", txt)
    txt = re.sub(r"(?m)^\s*\d+[\.\)]\s+", ", ", txt)
    txt = re.sub(r"\n+", ", ", txt)

    txt = re.sub(r"ดร\.\s*", "ดอกเตอร์ ", txt)
    txt = re.sub(r"\b(\d{1,2})[:\.](\d{2})\s*น\.?", _format_thai_time_match, txt)
    txt = re.sub(r"\b(\d{1,2}):(\d{2})\b", _format_thai_time_match, txt)
    txt = re.sub(r"พ\.ศ\.\s*", "พุทธศักราช ", txt)
    txt = re.sub(r"\s*&\s*", " และ ", txt)
    txt = re.sub(r"(\d+)\s*%", r"\1 เปอร์เซ็นต์", txt)
    txt = re.sub(r"Spectra\s*Bot", "สเปกตร้าบอท", txt, flags=re.IGNORECASE)
    txt = re.sub(r"Spectra\s*QA", "สเปกตร้า คิวเอ", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\b3D\b", "สามมิติ", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\s*[—–|:]\s*", ", ", txt)
    txt = re.sub(r"\.\.\.+|…", ", ", txt)

    txt = re.sub(r"[^\u0E00-\u0E7Fa-zA-Z0-9\s,\.!\?-]", " ", txt)
    txt = re.sub(r"(นะครับ|นะคะ|ครับผม|ครับ|ค่ะ)\s+(?=[^\s,!?\.\d])", r"\1, ", txt)
    txt = re.sub(r"\s*,\s*(?:,\s*)+", ", ", txt)
    txt = re.sub(r"\s*,\s*", ", ", txt)
    txt = re.sub(r"^\s*[,!?\.]+\s*", "", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt[:800]


def _pcm_to_wav_bytes(pcm_bytes: bytes, sample_rate: int = 24000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)  # 16-bit signed PCM (L16)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    return buf.getvalue()


def _tts_disk_cache_path(key_str: str) -> Path:
    digest = hashlib.sha256(key_str.encode('utf-8')).hexdigest()
    return _TTS_DISK_CACHE_DIR / f"{digest}.wav"


def _read_tts_disk_cache(key_str: str) -> bytes:
    try:
        path = _tts_disk_cache_path(key_str)
        if path.is_file() and path.stat().st_size > 128:
            return path.read_bytes()
    except Exception:
        pass
    return b""


def _write_tts_disk_cache(key_str: str, wav_bytes: bytes) -> None:
    """Atomically write WAV bytes to disk cache via temp file + os.replace, with TOCTOU-safe eviction."""
    tmp_path: Optional[Path] = None
    try:
        _TTS_DISK_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        path = _tts_disk_cache_path(key_str)
        tmp_path = _TTS_DISK_CACHE_DIR / f".{path.stem}.{uuid.uuid4().hex[:8]}.tmp"
        tmp_path.write_bytes(wav_bytes)
        os.replace(str(tmp_path), str(path))
        tmp_path = None

        # Keep persistent cache bounded to 200 most recent clips (TOCTOU-safe stat)
        stamped: List[Tuple[float, Path]] = []
        for p in _TTS_DISK_CACHE_DIR.glob("*.wav"):
            try:
                stamped.append((p.stat().st_mtime, p))
            except OSError:
                continue
        if len(stamped) > 200:
            stamped.sort(key=lambda item: item[0])
            for _, stale in stamped[:-180]:
                try:
                    stale.unlink(missing_ok=True)
                except OSError:
                    pass
    except Exception as cache_err:
        logger.debug(f"TTS disk cache write skipped: {cache_err}")
    finally:
        if tmp_path is not None:
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass


def _synthesize_gemini_tts(text: str, voice_name: str, style_hint: str) -> Tuple[bytes, str]:
    """Synthesize multi-speaker Thai/English voice using Gemini 2.5 Flash Preview TTS."""
    global _GEMINI_TTS_COOLDOWN_UNTIL
    now = time.time()
    with _BOT_TTS_LOCK:
        cooldown_until = _GEMINI_TTS_COOLDOWN_UNTIL
    if now < cooldown_until:
        raise RuntimeError("Gemini TTS in brief rate-limit cooldown")

    from ocr_engine import get_all_api_keys, _get_gemini_client
    from google.genai import types

    keys = get_all_api_keys()
    if not keys:
        raise RuntimeError("No Gemini API keys configured")

    tts_model = os.environ.get('GEMINI_TTS_MODEL', 'gemini-2.5-flash-preview-tts')
    prompt = (
        f"อ่านออกเสียงข้อความต่อไปนี้เป็นภาษาไทยและคำทับศัพท์ภาษาอังกฤษให้ครบถ้วนทุกคำ "
        f"ห้ามแต่งเติมหรือตัดทอนข้อความ ใช้{style_hint} จังหวะการเว้นวรรคเป็นธรรมชาติลื่นไหล:\n\n"
        f"{text}"
    )

    last_err = None
    all_rate_limited = True
    deadline = time.time() + 14.0  # Stay within frontend's 18s AbortController timeout
    max_attempts = min(len(keys), 2)

    for key_idx in range(max_attempts):
        remaining = deadline - time.time()
        if remaining <= 1.0:
            break
        per_call_sec = min(12.0, remaining)
        try:
            client = _get_gemini_client(key_idx)

            def _call_api(timeout_ms: int = int(per_call_sec * 1000)):
                cfg_kwargs: Dict[str, Any] = {
                    'response_modalities': ["AUDIO"],
                    'speech_config': types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(
                                voice_name=voice_name
                            )
                        )
                    ),
                }
                if hasattr(types, 'HttpOptions'):
                    cfg_kwargs['http_options'] = types.HttpOptions(timeout=timeout_ms)
                return client.models.generate_content(
                    model=tts_model,
                    contents=prompt,
                    config=types.GenerateContentConfig(**cfg_kwargs),
                )

            future = _TTS_EXECUTOR.submit(_call_api)
            response = future.result(timeout=per_call_sec + 1.0)

            candidates = getattr(response, 'candidates', None) or []
            audio_part = None
            for cand in candidates:
                parts = getattr(getattr(cand, 'content', None), 'parts', None) or []
                for p in parts:
                    inline = getattr(p, 'inline_data', None)
                    if inline and getattr(inline, 'data', None):
                        audio_part = inline
                        break
                if audio_part:
                    break

            if not audio_part:
                raise RuntimeError("Gemini TTS response contained no audio inline_data")

            if hasattr(response, 'usage_metadata') and response.usage_metadata:
                try:
                    from db_ingestion import log_api_usage
                    log_api_usage("Bot_TTS", tts_model, response.usage_metadata)
                except Exception as log_err:
                    logger.debug(f"Bot_TTS usage log skipped: {log_err}")

            raw_audio = audio_part.data
            if isinstance(raw_audio, str):
                raw_audio = base64.b64decode(raw_audio)
            mime_raw = str(getattr(audio_part, 'mime_type', '') or '').lower()

            if 'l16' in mime_raw or 'pcm' in mime_raw:
                rate_match = re.search(r'rate=(\d+)', mime_raw)
                sr = int(rate_match.group(1)) if rate_match else 24000
                return _pcm_to_wav_bytes(raw_audio, sample_rate=sr), 'audio/wav'
            if 'wav' in mime_raw:
                return raw_audio, 'audio/wav'
            if 'mpeg' in mime_raw or 'mp3' in mime_raw:
                return raw_audio, 'audio/mpeg'
            return _pcm_to_wav_bytes(raw_audio, sample_rate=24000), 'audio/wav'
        except FuturesTimeoutError as te:
            all_rate_limited = False
            last_err = te
            logger.warning(f"Gemini TTS timeout on key #{key_idx} ({voice_name})")
        except Exception as err:
            last_err = err
            err_str = str(err).lower()
            is_quota = ('429' in err_str or 'resource_exhausted' in err_str or 'quota' in err_str)
            if not is_quota:
                all_rate_limited = False
            logger.warning(f"Gemini TTS error on key #{key_idx} ({voice_name}): {err}")

    if all_rate_limited and last_err is not None:
        with _BOT_TTS_LOCK:
            _GEMINI_TTS_COOLDOWN_UNTIL = time.time() + 20.0
    raise RuntimeError(f"Gemini TTS failed: {last_err}")


@bp.route('/api/qa/bot-tts', methods=['POST'])
@menu_required('master_agent')
def api_qa_bot_tts():
    """Synthesize distinct multi-character Thai/English voices via Gemini 2.5 Flash TTS with RAM+Disk cache and Edge/gTTS fallback."""
    data, err = _get_json_dict()
    if err:
        return err

    try:
        raw_text = str(data.get('text', '') or '')
        gemini_text = _clean_gemini_tts_text(raw_text)
        fallback_cleaned = _clean_bot_tts_text(raw_text)
        if not gemini_text and not fallback_cleaned:
            return jsonify({'error': 'text field is required'}), 400

        target_id = str(data.get('targetId') or 'bot').strip().lower()
        base_target = target_id.replace('profile:', '', 1)
        default_gem_voice, _ = _GEMINI_VOICE_DEFAULTS.get(
            base_target, _GEMINI_VOICE_DEFAULTS['bot']
        )

        requested_gem_voice = str(data.get('geminiVoice') or '').strip()
        gemini_voice = (
            requested_gem_voice
            if requested_gem_voice in _GEMINI_TTS_ALLOWED_VOICES
            else default_gem_voice
        )
        # Strict server-side preset allowlist (never inject arbitrary client voiceStyle text!)
        style_preset_id, voice_style = _resolve_tts_voice_style(data.get('voiceStyle'), base_target)

        gender = str(data.get('gender') or '').strip().lower()
        voice = str(data.get('voice') or 'th-TH-NiwatNeural').strip()
        if not re.match(r'^[a-z]{2}-[A-Z]{2}-[A-Za-z]+Neural$', voice):
            voice = 'th-TH-NiwatNeural'
        is_female = gender == 'female' or 'premwadee' in voice.lower() or gemini_voice in {'Sulafat', 'Aoede', 'Kore', 'Leda', 'Zephyr'}

        rate = str(data.get('rate') or '+0%').strip()
        if not re.match(r'^[+-]?\d{1,2}%$', rate):
            rate = '+0%'
        pitch = str(data.get('pitch') or '-6Hz').strip()
        if not re.match(r'^[+-]?\d{1,3}Hz$', pitch):
            pitch = '-6Hz'

        gemini_cache_key = f"G25|{gemini_voice}|{style_preset_id}|{gemini_text}"

        # 1. Check In-Memory Cache (Instant < 2ms)
        with _BOT_TTS_LOCK:
            mem_hit = _BOT_TTS_CACHE.get(gemini_cache_key)
        if mem_hit:
            aud, mime, eng, v_used = mem_hit
            return Response(
                aud,
                mimetype=mime,
                headers={
                    'Cache-Control': 'no-cache',
                    'X-TTS-Engine': eng,
                    'X-TTS-Voice': v_used,
                    'X-TTS-Cache': 'HIT-MEM',
                },
            )

        # 2. Check Persistent Disk Cache for Gemini Studio WAV (< 5ms across restarts)
        disk_hit = _read_tts_disk_cache(gemini_cache_key)
        if disk_hit:
            _put_tts_mem_cache(gemini_cache_key, (disk_hit, 'audio/wav', 'gemini-2.5-flash-preview-tts', gemini_voice))
            return Response(
                disk_hit,
                mimetype='audio/wav',
                headers={
                    'Cache-Control': 'no-cache',
                    'X-TTS-Engine': 'gemini-2.5-flash-preview-tts',
                    'X-TTS-Voice': gemini_voice,
                    'X-TTS-Cache': 'HIT-DISK',
                },
            )

        # 3. Primary Engine: Gemini 2.5 Flash Preview TTS (9 distinct native Thai/English voices)
        try:
            audio_bytes, audio_mime = _synthesize_gemini_tts(gemini_text, gemini_voice, voice_style)
            if audio_bytes:
                _put_tts_mem_cache(
                    gemini_cache_key,
                    (audio_bytes, audio_mime, 'gemini-2.5-flash-preview-tts', gemini_voice),
                )
                if audio_mime == 'audio/wav':
                    _write_tts_disk_cache(gemini_cache_key, audio_bytes)
                return Response(
                    audio_bytes,
                    mimetype=audio_mime,
                    headers={
                        'Cache-Control': 'no-cache',
                        'X-TTS-Engine': 'gemini-2.5-flash-preview-tts',
                        'X-TTS-Voice': gemini_voice,
                        'X-TTS-Cache': 'MISS',
                    },
                )
        except Exception as gem_err:
            logger.warning(f"Gemini TTS unavailable ({gemini_voice}), falling back to Edge/gTTS: {gem_err}")

        # 4. Automatic Fallback Engine: Edge-TTS (Male) / gTTS (Female) with full Thai phonetic smoothing
        fallback_key = f"FB|{'F' if is_female else 'M'}|{voice}|{rate}|{pitch}|{fallback_cleaned}"
        with _BOT_TTS_LOCK:
            fb_hit = _BOT_TTS_CACHE.get(fallback_key)
        if fb_hit:
            aud, mime, eng, v_used = fb_hit
            return Response(
                aud,
                mimetype=mime,
                headers={
                    'Cache-Control': 'no-cache',
                    'X-TTS-Engine': eng,
                    'X-TTS-Voice': v_used,
                    'X-TTS-Cache': 'HIT-MEM-FB',
                },
            )

        audio_bytes = b""
        engine_used = "gtts"
        voice_used = "gtts-th"

        def _synth_gtts() -> bytes:
            from gtts import gTTS
            buf = io.BytesIO()
            gTTS(fallback_cleaned, lang='th', timeout=8).write_to_fp(buf)
            return buf.getvalue()

        def _synth_edge(target_voice: str) -> bytes:
            import asyncio
            import edge_tts

            async def _run() -> bytes:
                comm = edge_tts.Communicate(fallback_cleaned, target_voice, rate=rate, pitch=pitch)
                out = bytearray()
                async for chunk in comm.stream():
                    if chunk.get('type') == 'audio' and chunk.get('data'):
                        out.extend(chunk['data'])
                return bytes(out)

            return asyncio.run(asyncio.wait_for(_run(), timeout=8.0))

        if is_female:
            try:
                audio_bytes = _synth_gtts()
                engine_used = "gtts-fallback"
                voice_used = "gtts-th-female"
            except Exception as fem_err:
                logger.warning(f"gTTS female fallback triggered: {fem_err}")
                audio_bytes = _synth_edge('th-TH-PremwadeeNeural')
                engine_used = "edge-tts-fallback"
                voice_used = "th-TH-PremwadeeNeural"
        else:
            try:
                audio_bytes = _synth_edge(voice)
                engine_used = "edge-tts-fallback"
                voice_used = voice
            except Exception as male_err:
                logger.warning(f"edge-tts male fallback triggered: {male_err}")
                audio_bytes = _synth_gtts()
                engine_used = "gtts-fallback"
                voice_used = "gtts-th"

        if not audio_bytes:
            return jsonify({'error': 'TTS synthesis returned empty audio'}), 502

        _put_tts_mem_cache(fallback_key, (audio_bytes, 'audio/mpeg', engine_used, voice_used))

        return Response(
            audio_bytes,
            mimetype='audio/mpeg',
            headers={
                'Cache-Control': 'no-cache',
                'X-TTS-Engine': engine_used,
                'X-TTS-Voice': voice_used,
                'X-TTS-Cache': 'MISS-FB',
            },
        )
    except Exception as e:
        logger.error(f"Error in api_qa_bot_tts: {e}", exc_info=True)
        return jsonify({'error': 'TTS synthesis failed'}), 500


@bp.route('/api/qa/master', methods=['POST'])
@menu_required('master_agent')
def api_qa_master():
    """
    Master Agent orchestration endpoint (strictly excluded from Admin role).
    Accepts { messages, project_id?, target_agents?, dispatch_mode?, input_source? }
    and returns structured Tool/KB/Sub-Agent dispatch metadata.
    """
    data, err = _get_json_dict()
    if err:
        return err

    messages, msg_err = _validate_chat_messages(data.get('messages'))
    if msg_err:
        return jsonify({'error': msg_err}), 400

    payload = get_request_user_payload() or {}
    project_id = data.get('project_id')
    if project_id is not None:
        project_id = str(project_id).strip() or None
    if project_id:
        pid_err = check_project_access(project_id, validate_uuid=True, payload=payload)
        if pid_err is not None:
            return pid_err

    raw_target_agents = data.get('target_agents')
    target_agents: Optional[List[str]] = None
    if raw_target_agents is not None:
        if not isinstance(raw_target_agents, list):
            return jsonify({'error': 'target_agents must be a list of agent identifiers'}), 400
        target_agents = [str(a).strip()[:64] for a in raw_target_agents[:12] if str(a).strip()]

    dispatch_mode = str(data.get('dispatch_mode') or 'auto').strip().lower()
    if dispatch_mode not in ('auto', 'manual'):
        return jsonify({'error': "dispatch_mode must be 'auto' or 'manual'"}), 400

    input_source = str(data.get('input_source') or 'chat').strip()[:64] or 'chat'
    user_context = _build_user_context(payload)

    try:
        from orchestrator.master_agent import MasterAgent
        run_fn = MasterAgent.run
        sig = inspect.signature(run_fn)
        params = sig.parameters
        if 'project_id' in params or any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()):
            result = run_fn(
                messages,
                project_id=project_id,
                target_agents=target_agents,
                dispatch_mode=dispatch_mode,
                input_source=input_source,
                user_context=user_context,
            )
        else:
            result = run_fn(messages)

        if isinstance(result, dict):
            ok = bool(result.get('success', True))
            dispatched = result.get('dispatched_agents') if isinstance(result.get('dispatched_agents'), list) else []
            tools_used = result.get('tools_used') if isinstance(result.get('tools_used'), list) else []
            kb_sources = result.get('kb_sources') if isinstance(result.get('kb_sources'), list) else []
            resp_body: Dict[str, Any] = {
                'success': ok,
                'response': str(result.get('response') or ''),
                'dispatched_agents': dispatched,
                'tools_used': tools_used,
                'kb_sources': kb_sources,
                'fallback': bool(result.get('fallback', not ok)),
            }
            if not ok:
                err_raw = str(result.get('error') or '').strip()
                err_key = (str(result.get('error_code') or '') or err_raw).strip().lower()
                if err_key in ('invalid_project_id', 'empty_user_message'):
                    resp_body['fallback'] = bool(result.get('fallback', False))
                    resp_body['error'] = err_raw or err_key
                    return jsonify(resp_body), 400
                if err_key == 'unauthorized_project':
                    resp_body['fallback'] = bool(result.get('fallback', False))
                    resp_body['error'] = err_raw or 'Forbidden: You do not have access to this project'
                    return jsonify(resp_body), 403
                resp_body['fallback'] = True
                resp_body['error'] = err_raw or 'Master Agent upstream service unavailable'
                return jsonify(resp_body), 503
            return jsonify(resp_body), 200

        return jsonify({
            'success': True,
            'response': str(result or ''),
            'dispatched_agents': [],
            'tools_used': [],
            'kb_sources': [],
            'fallback': False,
        }), 200
    except Exception as e:
        logger.error(f"Error in api_qa_master: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'response': '',
            'dispatched_agents': [],
            'tools_used': [],
            'kb_sources': [],
            'fallback': True,
            'error': 'Master Agent request failed',
        }), 500


@bp.route('/api/workflow/execute', methods=['POST'])
@menu_required('workflow_builder')
def api_workflow_execute():
    data, err = _get_json_dict()
    if err:
        return err
    if 'nodes' not in data or 'edges' not in data:
        return jsonify({'error': 'Invalid workflow graph'}), 400

    nodes = data['nodes']
    edges = data['edges']
    graph_err = _validate_workflow_graph_limits(nodes, edges)
    if graph_err:
        return jsonify({'error': graph_err}), 400

    payload = get_request_user_payload() or {}
    for pid in _extract_workflow_project_ids(nodes, data.get('project_id')):
        pid_err = check_project_access(pid, payload=payload)
        if pid_err is not None:
            return pid_err

    user_context = _build_user_context(payload)
    try:
        from orchestrator.workflow_engine import run_workflow
        wf_sig = inspect.signature(run_workflow)
        wf_params = wf_sig.parameters
        if 'user_context' in wf_params or any(p.kind == inspect.Parameter.VAR_KEYWORD for p in wf_params.values()):
            result = run_workflow(nodes, edges, user_context=user_context)
        else:
            result = run_workflow(nodes, edges)

        if isinstance(result, dict):
            wf_success = result.get('success')
            wf_status = str(result.get('status') or '').strip().lower()
            if wf_success is False or wf_status in ('failed', 'error', 'invalid'):
                wf_error = str(result.get('error') or 'Workflow execution failed')
                wf_error_code = str(result.get('error_code') or '').strip().lower()
                is_validation_err = (
                    wf_status == 'invalid'
                    or wf_error_code in ('cycle_detected', 'invalid_graph', 'node_limit_exceeded', 'edge_limit_exceeded')
                    or 'cycle' in wf_error.lower()
                    or 'invalid' in wf_error.lower()
                )
                status_code = 422 if is_validation_err else 500
                return jsonify({
                    'success': False,
                    'error': wf_error,
                    'result': result,
                }), status_code

        return jsonify({'success': True, 'result': result}), 200
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 422
    except Exception as e:
        logger.error(f"Error in workflow execute: {e}", exc_info=True)
        return jsonify({'success': False, 'error': 'Workflow execution failed'}), 500


_WORKFLOWS_TABLE_ENSURED = False
_WORKFLOWS_TABLE_LOCK = threading.Lock()


def _ensure_workflows_table(cursor, conn):
    global _WORKFLOWS_TABLE_ENSURED
    if _WORKFLOWS_TABLE_ENSURED:
        return
    with _WORKFLOWS_TABLE_LOCK:
        if _WORKFLOWS_TABLE_ENSURED:
            return
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS workflows (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                name VARCHAR(255) NOT NULL,
                description TEXT,
                nodes JSONB NOT NULL DEFAULT '[]'::jsonb,
                edges JSONB NOT NULL DEFAULT '[]'::jsonb,
                project_id VARCHAR(255),
                created_by VARCHAR(120),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            ALTER TABLE workflows ADD COLUMN IF NOT EXISTS project_id VARCHAR(255);
            ALTER TABLE workflows ADD COLUMN IF NOT EXISTS created_by VARCHAR(120);
        """)
        conn.commit()
        _WORKFLOWS_TABLE_ENSURED = True


@bp.route('/api/workflows', methods=['GET', 'POST'])
@menu_required('workflow_builder')
def api_workflows():
    payload = get_request_user_payload() or {}
    auth_projects = get_authorized_project_ids(payload)

    if request.method == 'GET':
        project_id = (request.args.get('project_id') or '').strip()
        if project_id:
            pid_err = check_project_access(project_id, payload=payload)
            if pid_err is not None:
                return pid_err
        elif auth_projects is not None and len(auth_projects) == 0:
            return jsonify({'success': True, 'workflows': []}), 200

    post_data: Optional[Dict[str, Any]] = None
    if request.method == 'POST':
        post_data, err = _get_json_dict()
        if err:
            return err
        nodes = post_data.get('nodes', [])
        edges = post_data.get('edges', [])
        graph_err = _validate_workflow_graph_limits(nodes, edges)
        if graph_err:
            return jsonify({'error': graph_err}), 400
        wf_project_id = str(post_data.get('project_id') or '').strip() or None
        if wf_project_id:
            pid_err = check_project_access(wf_project_id, payload=payload)
            if pid_err is not None:
                return pid_err
        elif auth_projects is not None:
            return jsonify({'error': 'project_id is required for project-scoped users'}), 400
        for ref_pid in _extract_workflow_project_ids(nodes, wf_project_id):
            pid_err = check_project_access(ref_pid, payload=payload)
            if pid_err is not None:
                return pid_err

    from db_ingestion import get_db_connection
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        cursor = conn.cursor()
        _ensure_workflows_table(cursor, conn)

        if request.method == 'GET':
            project_id = (request.args.get('project_id') or '').strip()
            if project_id:
                cursor.execute(
                    "SELECT id, name, description, nodes, edges, project_id, updated_at "
                    "FROM workflows WHERE project_id = %s ORDER BY updated_at DESC",
                    (project_id,),
                )
            elif auth_projects is None:
                cursor.execute(
                    "SELECT id, name, description, nodes, edges, project_id, updated_at "
                    "FROM workflows ORDER BY updated_at DESC"
                )
            else:
                cursor.execute(
                    "SELECT id, name, description, nodes, edges, project_id, updated_at "
                    "FROM workflows WHERE project_id = ANY(%s) ORDER BY updated_at DESC",
                    (auth_projects,),
                )
            workflows = [
                {
                    "id": str(r[0]),
                    "name": r[1],
                    "description": r[2],
                    "nodes": r[3],
                    "edges": r[4],
                    "project_id": r[5],
                    "updated_at": r[6].isoformat() if r[6] else None,
                }
                for r in cursor.fetchall()
            ]
            return jsonify({'success': True, 'workflows': workflows})

        # POST
        assert post_data is not None
        wf_name = str(post_data.get('name') or 'Untitled').strip()[:255] or 'Untitled'
        wf_desc = str(post_data.get('description') or '')
        wf_nodes = post_data.get('nodes', [])
        wf_edges = post_data.get('edges', [])
        wf_project_id = str(post_data.get('project_id') or '').strip() or None
        created_by = str(payload.get('user') or '')[:120]

        cursor.execute(
            "INSERT INTO workflows (name, description, nodes, edges, project_id, created_by) "
            "VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
            (wf_name, wf_desc, json.dumps(wf_nodes), json.dumps(wf_edges), wf_project_id, created_by),
        )
        wf_id = cursor.fetchone()[0]
        conn.commit()
        return jsonify({'success': True, 'id': str(wf_id)}), 201
    except Exception as e:
        logger.error(f"Error in api_workflows: {e}", exc_info=True)
        if conn:
            try:
                conn.rollback()
            except Exception:
                pass
        return jsonify({'error': 'Failed to process workflows request'}), 500
    finally:
        if cursor:
            try:
                cursor.close()
            except Exception:
                pass
        if conn:
            try:
                conn.close()
            except Exception:
                pass


@bp.route('/api/workflows/<wf_id>', methods=['PUT', 'DELETE'])
@menu_required('workflow_builder')
def api_workflows_detail(wf_id):
    if not is_valid_uuid(wf_id):
        return jsonify({'error': 'Invalid workflow ID format (UUID required)'}), 400

    payload = get_request_user_payload() or {}
    auth_projects = get_authorized_project_ids(payload)
    current_user = str(payload.get('user') or '').strip().lower()

    put_data: Optional[Dict[str, Any]] = None
    if request.method == 'PUT':
        put_data, err = _get_json_dict()
        if err:
            return err

    from db_ingestion import get_db_connection
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        cursor = conn.cursor()
        _ensure_workflows_table(cursor, conn)

        cursor.execute(
            "SELECT id, name, description, nodes, edges, project_id, COALESCE(created_by, '') "
            "FROM workflows WHERE id = %s",
            (wf_id,),
        )
        existing = cursor.fetchone()
        if not existing:
            return jsonify({'error': 'Workflow not found'}), 404

        _, ex_name, ex_desc, ex_nodes, ex_edges, ex_project_id, ex_created_by = existing

        # Enforce workflow project/owner authorization before allowing PUT or DELETE
        if ex_project_id:
            pid_err = check_project_access(ex_project_id, payload=payload)
            if pid_err is not None:
                return pid_err
        elif auth_projects is not None:
            if not current_user or str(ex_created_by or '').strip().lower() != current_user:
                return jsonify({'error': 'Forbidden: You do not have access to this workflow'}), 403

        if request.method == 'PUT':
            assert put_data is not None
            next_name = str(put_data['name']).strip()[:255] if 'name' in put_data and put_data['name'] is not None else ex_name
            next_desc = str(put_data['description']) if 'description' in put_data and put_data['description'] is not None else ex_desc
            next_nodes = put_data['nodes'] if 'nodes' in put_data else (ex_nodes if isinstance(ex_nodes, list) else [])
            next_edges = put_data['edges'] if 'edges' in put_data else (ex_edges if isinstance(ex_edges, list) else [])
            next_project_id = (
                (str(put_data['project_id']).strip() or None)
                if 'project_id' in put_data
                else ex_project_id
            )

            graph_err = _validate_workflow_graph_limits(next_nodes, next_edges)
            if graph_err:
                return jsonify({'error': graph_err}), 400

            if next_project_id and next_project_id != ex_project_id:
                pid_err = check_project_access(next_project_id, payload=payload)
                if pid_err is not None:
                    return pid_err
            for ref_pid in _extract_workflow_project_ids(next_nodes, next_project_id):
                pid_err = check_project_access(ref_pid, payload=payload)
                if pid_err is not None:
                    return pid_err

            cursor.execute(
                "UPDATE workflows SET name = %s, description = %s, nodes = %s, edges = %s, project_id = %s, "
                "updated_at = CURRENT_TIMESTAMP WHERE id = %s RETURNING id",
                (
                    next_name or 'Untitled',
                    next_desc or '',
                    json.dumps(next_nodes),
                    json.dumps(next_edges),
                    next_project_id,
                    wf_id,
                ),
            )
            if cursor.rowcount == 0:
                return jsonify({'error': 'Workflow not found'}), 404
            conn.commit()
            return jsonify({'success': True, 'id': wf_id})

        # DELETE
        cursor.execute("DELETE FROM workflows WHERE id = %s", (wf_id,))
        if cursor.rowcount == 0:
            return jsonify({'error': 'Workflow not found'}), 404
        conn.commit()
        return jsonify({'success': True})
    except Exception as e:
        logger.error(f"Error in api_workflows_detail: {e}", exc_info=True)
        if conn:
            try:
                conn.rollback()
            except Exception:
                pass
        return jsonify({'error': 'Failed to update or delete workflow'}), 500
    finally:
        if cursor:
            try:
                cursor.close()
            except Exception:
                pass
        if conn:
            try:
                conn.close()
            except Exception:
                pass
