"""Multi-agent automation endpoints: ecosystem status, Playwright/MCP web exploration, test generation/execution, master agent, and workflows."""
import hashlib
import io
import json
import logging
import os
import re
import tempfile
import threading
import time
import uuid
import wave
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from pathlib import Path
from typing import Any, Dict, List, Tuple

import requests
from flask import Blueprint, Response, jsonify, request, send_file, send_from_directory
from flask_cors import cross_origin
from werkzeug.utils import secure_filename

logger = logging.getLogger(__name__)
bp = Blueprint('automation_agents', __name__)

from core.config import BASE_DIR, UPLOAD_FOLDER

@bp.route('/api/agent/ecosystem-status', methods=['GET'])
def get_agent_ecosystem_status():
    project_id = request.args.get('project_id')
    if not project_id:
        return jsonify({'error': 'Missing project_id'}), 400
    try:
        from agent_playwright_automation import get_cross_agent_ecosystem_status
        status = get_cross_agent_ecosystem_status(project_id)
        return jsonify({'success': True, 'ecosystem': status})
    except Exception as e:
        logger.error(f"Error getting ecosystem status: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/agent/automation-strategy', methods=['GET', 'POST'])
def handle_automation_strategy():
    try:
        from agent_playwright_automation import get_saved_automation_strategy, analyze_requirement_automation_strategy
        if request.method == 'GET':
            project_id = request.args.get('project_id')
            if not project_id:
                return jsonify({'error': 'Missing project_id'}), 400
            saved = get_saved_automation_strategy(project_id)
            return jsonify({'success': True, 'strategy': saved})

        data = request.get_json() or {}
        project_id = data.get('project_id')
        custom_focus = data.get('custom_focus', '')
        if not project_id:
            return jsonify({'error': 'Missing project_id'}), 400

        ok, result = analyze_requirement_automation_strategy(project_id, custom_focus=custom_focus)
        if ok:
            return jsonify({'success': True, 'strategy': result})
        return jsonify({'error': result}), 500
    except Exception as e:
        logger.error(f"Error in automation strategy endpoint: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/agent/project-testcases', methods=['GET', 'POST'])
def handle_project_testcases():
    try:
        from agent_playwright_automation import get_or_extract_project_test_cases
        if request.method == 'GET':
            project_id = request.args.get('project_id')
            force = request.args.get('force_refresh', 'false').lower() == 'true'
        else:
            data = request.get_json() or {}
            project_id = data.get('project_id')
            force = bool(data.get('force_refresh', True))

        if not project_id:
            return jsonify({'error': 'Missing project_id'}), 400

        ok, result = get_or_extract_project_test_cases(project_id, force_refresh=force)
        if ok:
            return jsonify({'success': True, **result})
        return jsonify({'error': result}), 500
    except Exception as e:
        logger.error(f"Error in project testcases endpoint: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/agent/project-testcases/<tc_id>', methods=['PUT', 'DELETE'])
def handle_single_project_testcase(tc_id):
    try:
        from agent_playwright_automation import update_project_test_case, delete_project_test_case
        if request.method == 'DELETE':
            project_id = request.args.get('project_id') or (request.get_json(silent=True) or {}).get('project_id')
            if not project_id:
                return jsonify({'error': 'Missing project_id'}), 400
            ok, res = delete_project_test_case(project_id, tc_id)
            if ok:
                return jsonify({'success': True, **res})
            return jsonify({'error': res}), 400

        data = request.get_json(silent=True) or {}
        project_id = data.get('project_id')
        if not project_id:
            return jsonify({'error': 'Missing project_id'}), 400
        ok, res = update_project_test_case(project_id, tc_id, data)
        if ok:
            return jsonify({'success': True, **res})
        return jsonify({'error': res}), 400
    except Exception as e:
        logger.error(f"Error updating/deleting testcase {tc_id}: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/agent/project-testcases/synthesize-data', methods=['POST'])
def handle_synthesize_smart_test_data():
    try:
        from agent_playwright_automation import synthesize_smart_test_data
        data = request.get_json(silent=True) or {}
        project_id = data.get('project_id')
        if not project_id:
            return jsonify({'error': 'Missing project_id'}), 400

        ok, res = synthesize_smart_test_data(
            project_id=project_id,
            web_elements=data.get('web_elements') or [],
            target_url=data.get('target_url') or '',
            custom_context=data.get('custom_context') or ''
        )
        if ok:
            return jsonify({'success': True, **res})
        return jsonify({'error': res}), 400
    except Exception as e:
        logger.error(f"Error synthesizing smart test data: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/agent/project-testcases/import', methods=['POST'])
def handle_import_testcases_dataset():
    try:
        from agent_playwright_automation import import_test_cases_dataset
        data = request.get_json(silent=True) or {}
        project_id = data.get('project_id')
        rows = data.get('rows') or []
        replace_existing = bool(data.get('replace_existing', False))
        if not project_id:
            return jsonify({'error': 'Missing project_id'}), 400

        ok, res = import_test_cases_dataset(project_id, rows, replace_existing=replace_existing)
        if ok:
            return jsonify({'success': True, **res})
        return jsonify({'error': res}), 400
    except Exception as e:
        logger.error(f"Error importing testcases dataset: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/agent/autonomous-pipeline', methods=['POST'])
def handle_autonomous_qa_pipeline():
    """
    One-Click Autonomous Flow & Script Pipeline:
    1. Explores live website via Playwright MCP (if url provided) & extracts DOM fields + locators
    2. Extracts/Refreshes System Test Cases & synthesizes realistic field-aware Test Data
    3. Runs Flow & Gap Alignment Analysis
    4. Generates Data-Driven Playwright TypeScript (.spec.ts) POM Suite
    """
    try:
        from agent_playwright_automation import (
            get_or_extract_project_test_cases,
            synthesize_smart_test_data,
            playwright_mcp_interactive_play,
            generate_accurate_playwright_scripts,
        )
        from agent_3_alignment import run_alignment_analysis

        data = request.get_json(silent=True) or {}
        project_id = data.get('project_id')
        url = (data.get('url') or '').strip()
        username = data.get('username', '')
        password = data.get('password', '')
        play_instructions = data.get('play_instructions', '')
        browser_type = data.get('browser_type', 'chromium')

        if not project_id:
            return jsonify({'error': 'กรุณาเลือกโครงการก่อนเริ่มทำงานอัตโนมัติ'}), 400

        # Step 1: Ensure Test Cases exist & synthesize initial Test Data
        ok_tc, tc_bundle = get_or_extract_project_test_cases(project_id, force_refresh=False)
        test_cases = tc_bundle.get('test_cases', []) if (ok_tc and isinstance(tc_bundle, dict)) else []

        # Step 2: Live Web Exploration with Playwright MCP (if URL provided)
        web_state = None
        web_state_file = None
        if url:
            ok_play, play_res = playwright_mcp_interactive_play(
                project_id=project_id,
                url=url,
                username=username,
                password=password,
                play_instructions=play_instructions,
                selected_test_cases=test_cases[:10],
                browser_type=browser_type,
            )
            if ok_play and isinstance(play_res, dict):
                web_state = play_res.get('web_state')
                web_state_file = play_res.get('file_saved')

        # Step 3: Synthesize Smart Test Data matched to discovered DOM input elements
        dom_elements = (web_state or {}).get('interactive_elements') or []
        ok_syn, syn_res = synthesize_smart_test_data(
            project_id=project_id,
            web_elements=dom_elements,
            target_url=url,
            custom_context=play_instructions,
        )
        if ok_syn and isinstance(syn_res, dict) and syn_res.get('test_cases'):
            test_cases = syn_res['test_cases']

        # Step 4: Alignment & Gap Analysis
        alignment_report = None
        try:
            ok_align, align_res = run_alignment_analysis(project_id, web_state_file)
            if ok_align:
                alignment_report = align_res
        except Exception as align_err:
            logger.warning(f"Autonomous alignment step note: {align_err}")

        # Step 5: Generate Playwright TypeScript POM Suites
        gen_mode = 'hybrid' if web_state else 'testcase'
        ok_gen, script_res = generate_accurate_playwright_scripts(
            project_id=project_id,
            mode=gen_mode,
            selected_test_cases=[t for t in test_cases if t.get('selected', True)],
            web_state_file=web_state_file,
            recorded_actions=(web_state or {}).get('recorded_actions') or [],
            gap_analysis_data=alignment_report or {},
            target_url=url or 'http://localhost:5173',
        )
        if not ok_gen:
            return jsonify({'error': script_res}), 500

        return jsonify({
            'success': True,
            'test_cases': test_cases,
            'web_state': web_state,
            'file_saved': web_state_file,
            'alignment_report': alignment_report,
            'test_script': script_res,
        })
    except Exception as e:
        logger.error(f"Error in autonomous pipeline: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/agent/mcp-play-web', methods=['POST'])
def mcp_play_web():
    data = request.get_json() or {}
    url = data.get('url')
    project_id = data.get('project_id')
    username = data.get('username', '')
    password = data.get('password', '')
    play_instructions = data.get('play_instructions', '')
    selected_test_cases = data.get('selected_test_cases', [])
    browser_type = data.get('browser_type', 'chromium')

    if not url:
        return jsonify({'error': 'กรุณาระบุ Target URL'}), 400

    try:
        from agent_playwright_automation import playwright_mcp_interactive_play
        success, result = playwright_mcp_interactive_play(
            project_id=project_id,
            url=url,
            username=username,
            password=password,
            play_instructions=play_instructions,
            selected_test_cases=selected_test_cases,
            browser_type=browser_type
        )
        if success:
            return jsonify({
                'success': True,
                'web_state': result['web_state'],
                'file_saved': result['file_saved']
            })
        else:
            return jsonify({'error': result}), 500
    except Exception as e:
        logger.error(f"Error in Playwright MCP web play: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/agent/explore', methods=['POST'])
def explore_web():
    data = request.json or {}
    url = data.get('url')
    project_id = data.get('project_id')
    username = data.get('username', '')
    password = data.get('password', '')
    play_instructions = data.get('play_instructions', '')
    selected_test_cases = data.get('selected_test_cases', [])
    browser_type = data.get('browser_type', 'chromium')
    
    if not url:
        return jsonify({'error': 'Missing URL'}), 400
        
    try:
        from agent_playwright_automation import playwright_mcp_interactive_play
        success, result = playwright_mcp_interactive_play(
            project_id=project_id,
            url=url,
            username=username,
            password=password,
            play_instructions=play_instructions,
            selected_test_cases=selected_test_cases,
            browser_type=browser_type
        )
        if success:
            return jsonify({'success': True, 'web_state': result['web_state'], 'file_saved': result['file_saved']})
        else:
            return jsonify({'error': result}), 500
            
    except Exception as e:
        logger.error(f"Error in web exploration: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/agent/align', methods=['POST'])
def align_requirements_and_web():
    data = request.json or {}
    project_id = data.get('project_id')
    web_state_file = data.get('web_state_file')
    
    if not project_id:
        return jsonify({'error': 'Missing project_id'}), 400
        
    try:
        from agent_3_alignment import run_alignment_analysis
        success, result = run_alignment_analysis(project_id, web_state_file)
        
        if success:
            return jsonify({'success': True, 'alignment_report': result})
        else:
            return jsonify({'error': result}), 500
            
    except Exception as e:
        logger.error(f"Error in alignment analysis: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/agent/generate-test', methods=['POST'])
def generate_test_script():
    data = request.json or {}
    project_id = data.get('project_id')
    mode = data.get('mode', 'hybrid')
    selected_test_cases = data.get('selected_test_cases', [])
    selected_req_codes = data.get('selected_req_codes', [])
    web_state_file = data.get('web_state_file')
    recorded_actions = data.get('recorded_actions', [])
    gap_analysis_data = data.get('gap_analysis', {})
    target_url = data.get('target_url', '')
    
    if not project_id:
        return jsonify({'error': 'Missing project_id'}), 400
        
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
            target_url=target_url
        )
        
        if success:
            return jsonify({'success': True, 'test_script': result})
        else:
            return jsonify({'error': result}), 500
            
    except Exception as e:
        logger.error(f"Error in test generation: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/agent/save-test-code', methods=['POST'])
def save_test_code():
    data = request.get_json() or {}
    filename = data.get('file_name')
    code = data.get('code', '')
    if not filename:
        return jsonify({'error': 'Missing file_name'}), 400
    try:
        from agent_5_test_runner import save_playwright_test_code
        ok, msg = save_playwright_test_code(filename, code)
        if ok:
            return jsonify({'success': True, 'message': msg})
        return jsonify({'error': msg}), 500
    except Exception as e:
        logger.error(f"Error saving test code: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/agent/run-test', methods=['POST'])
def run_test():
    data = request.json or {}
    filename = data.get('file_name')
    project_id = data.get('project_id')
    code = data.get('code', '')
    selected_test_cases = data.get('selected_test_cases', [])
    recorded_actions = data.get('recorded_actions', [])
    evaluate_accuracy = bool(data.get('evaluate_accuracy', True))
    
    if not filename:
        return jsonify({'error': 'Missing file_name'}), 400
        
    try:
        from agent_5_test_runner import run_playwright_test, save_playwright_test_code
        if code and code.strip():
            save_playwright_test_code(filename, code)

        success, output = run_playwright_test(filename)

        accuracy_report = None
        if evaluate_accuracy and project_id:
            try:
                from agent_playwright_automation import evaluate_automation_business_and_flow_accuracy
                ok_acc, acc_res = evaluate_automation_business_and_flow_accuracy(
                    project_id=project_id,
                    file_name=filename,
                    code=code,
                    test_output=output,
                    run_passed=success,
                    selected_test_cases=selected_test_cases,
                    recorded_actions=recorded_actions
                )
                if ok_acc:
                    accuracy_report = acc_res
            except Exception as acc_err:
                logger.warning(f"Accuracy evaluation note: {acc_err}")
        
        return jsonify({
            'success': success,
            'output': output,
            'accuracy_report': accuracy_report
        })
            
    except Exception as e:
        logger.error(f"Error executing test: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/agent/evaluate-automation-accuracy', methods=['POST'])
def evaluate_automation_accuracy():
    data = request.get_json() or {}
    project_id = data.get('project_id')
    filename = data.get('file_name', 'suite.spec.ts')
    code = data.get('code', '')
    test_output = data.get('test_output', '')
    run_passed = data.get('run_passed')
    selected_test_cases = data.get('selected_test_cases', [])
    recorded_actions = data.get('recorded_actions', [])

    if not project_id:
        return jsonify({'error': 'Missing project_id'}), 400

    try:
        from agent_playwright_automation import evaluate_automation_business_and_flow_accuracy
        ok, report = evaluate_automation_business_and_flow_accuracy(
            project_id=project_id,
            file_name=filename,
            code=code,
            test_output=test_output,
            run_passed=run_passed,
            selected_test_cases=selected_test_cases,
            recorded_actions=recorded_actions
        )
        if ok:
            return jsonify({'success': True, 'accuracy_report': report})
        return jsonify({'error': report}), 500
    except Exception as e:
        logger.error(f"Error evaluating automation accuracy: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/agent/map_test_card', methods=['POST'])
def map_test_card():
    """
    Auto-maps a Trello card or sitemap screen to Target URL, matched Test Cases, and suggested Test Steps.
    """
    data = request.json or {}
    project_id = data.get('project_id')
    card_data = data.get('card_data') or {}
    
    if not project_id:
        return jsonify({'error': 'project_id is required'}), 400
        
    try:
        from agent_card_tester import resolve_card_test_mapping
        result = resolve_card_test_mapping(project_id, card_data)
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error mapping test card: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/agent/execute_test_card', methods=['POST'])
def execute_test_card():
    """
    Executes customized Playwright browser test run and AI Gap analysis with verified test cases.
    """
    data = request.json or {}
    project_id = data.get('project_id')
    
    if not project_id:
        return jsonify({'error': 'project_id is required'}), 400
        
    try:
        from agent_card_tester import execute_customized_test_run
        result = execute_customized_test_run(project_id, data)
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error executing test card: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/agent/test_runs', methods=['GET'])
def get_test_runs():
    """
    Returns historical test runs for a project.
    """
    project_id = request.args.get('project_id')
    limit = int(request.args.get('limit', 50))
    
    if not project_id:
        return jsonify({'error': 'project_id is required'}), 400
        
    try:
        from agent_card_tester import get_project_test_runs
        runs = get_project_test_runs(project_id, limit)
        return jsonify({'success': True, 'test_runs': runs})
    except Exception as e:
        logger.error(f"Error getting test runs: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/agent/heal-test', methods=['POST'])
def heal_test():
    data = request.json
    filename = data.get('file_name')
    test_output = data.get('test_output')
    original_code = data.get('original_code')
    
    if not filename or not test_output or not original_code:
        return jsonify({'error': 'Missing required fields for self-healing'}), 400
        
    try:
        from agent_5_test_runner import run_self_healing
        success, result = run_self_healing(filename, test_output, original_code)
        
        if success:
            return jsonify({'success': True, 'healing_result': result})
        else:
            return jsonify({'error': result}), 500
            
    except Exception as e:
        logger.error(f"Error in self-healing: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/agent/download-tests/<project_id>', methods=['GET'])
def download_test_scripts(project_id):
    """
    Downloads all generated test scripts for a project as a ZIP file.
    """
    import zipfile
    import io
    
    try:
        project_tests_dir = os.path.join(os.getcwd(), "tests", project_id)
        if not os.path.exists(project_tests_dir):
            return jsonify({'error': 'No test scripts found for this project.'}), 404
            
        memory_file = io.BytesIO()
        with zipfile.ZipFile(memory_file, 'w', zipfile.ZIP_DEFLATED) as zf:
            for root, dirs, files in os.walk(project_tests_dir):
                for file in files:
                    if file.endswith('.ts'):
                        file_path = os.path.join(root, file)
                        # Archive path relative to project dir
                        archive_path = os.path.relpath(file_path, project_tests_dir)
                        zf.write(file_path, archive_path)
        
        memory_file.seek(0)
        return send_file(
            memory_file,
            download_name=f"test_automation_{project_id}.zip",
            as_attachment=True,
            mimetype='application/zip'
        )
    except Exception as e:
        logger.error(f"Error downloading tests: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


_BOT_TTS_CACHE: Dict[str, Tuple[bytes, str, str, str]] = {}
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
    # Remove code fences, URLs, and markdown wrappers cleanly
    txt = re.sub(r"```[\s\S]*?```", " ", txt)
    txt = re.sub(r"`([^`]+)`", r" \1 ", txt)
    txt = re.sub(r"\*\*([^*]+)\*\*", r"\1", txt)
    txt = re.sub(r"\[([^\]]+)\]", r" \1 ", txt)
    txt = re.sub(r"https?://\S+", " ", txt)

    # Convert line breaks & numbered/bullet lists into smooth spoken breathing pauses
    txt = re.sub(r"(?m)^\s*[-*•▪►▸●]\s*", ", ", txt)
    txt = re.sub(r"(?m)^\s*\d+[\.\)]\s+", ", ", txt)
    txt = re.sub(r"\n+", ", ", txt)

    # Natural spoken Thai formats for titles, clock times, connectors & percentages
    txt = re.sub(r"ดร\.\s*", "ดอกเตอร์ ", txt)
    txt = re.sub(r"\b(\d{1,2})[:\.](\d{2})\s*น\.?", _format_thai_time_match, txt)
    txt = re.sub(r"\b(\d{1,2}):(\d{2})\b", _format_thai_time_match, txt)
    txt = re.sub(r"พ\.ศ\.\s*", "พุทธศักราช ", txt)
    txt = re.sub(r"\s*&\s*", " และ ", txt)
    txt = re.sub(r"(\d+)\s*%", r"\1 เปอร์เซ็นต์", txt)
    txt = re.sub(r"\s*[—–|:]\s*", ", ", txt)
    txt = re.sub(r"\.\.\.+|…", ", ", txt)

    # Apply natural Thai phonetic pronunciation map so mixed Thai-English flows effortlessly
    for pattern, repl in _TTS_PHONETIC_MAP:
        txt = re.sub(pattern, repl, txt, flags=re.IGNORECASE)

    # Replace remaining word slashes cleanly
    txt = re.sub(r"(?<=[\u0E00-\u0E7Fa-zA-Z])\s*/\s*(?=[\u0E00-\u0E7Fa-zA-Z])", " หรือ ", txt)

    # Smooth sentence pauses after ! / ? when followed by another clause
    txt = re.sub(r"[!！?？]+\s+(?=[^\s])", ", ", txt)

    # Strip emojis & noisy punctuation while keeping commas for smooth breathing pauses
    txt = re.sub(r"[^\u0E00-\u0E7Fa-zA-Z0-9\s,!?]", " ", txt)

    # Ensure crisp spacing between any remaining Thai <-> English transitions
    txt = re.sub(r"(?<=[\u0E00-\u0E7F])(?=[A-Za-z])", " ", txt)
    txt = re.sub(r"(?<=[A-Za-z])(?=[\u0E00-\u0E7F])", " ", txt)

    # Insert gentle natural breath pause after polite Thai sentence endings followed by a new clause
    txt = re.sub(r"(นะครับ|นะคะ|ครับผม|ครับ|ค่ะ)\s+(?=[^\s,!?\.\d])", r"\1, ", txt)

    # Collapse redundant commas & whitespace
    txt = re.sub(r"\s*,\s*(?:,\s*)+", ", ", txt)
    txt = re.sub(r"\s*,\s*", ", ", txt)
    txt = re.sub(r"^\s*[,!?]+\s*", "", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt[:720]


@bp.route('/api/qa/companion-chat', methods=['POST'])
def api_qa_companion_chat():
    """Natural conversational chat for 3D Spectra Bot & the 8 Dr. Scientists (everyday chat + QA help + live clock)."""
    try:
        data = request.get_json(silent=True) or {}
        messages = data.get('messages') or []
        persona = data.get('persona') or {}
        if not messages:
            return jsonify({'error': 'messages field is required'}), 400

        from orchestrator.master_agent import MasterAgent
        response_text = MasterAgent.run_companion(messages, persona)
        return jsonify({'success': True, 'response': response_text})
    except Exception as e:
        logger.error(f"Error in api_qa_companion_chat: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


def _clean_gemini_tts_text(raw: str) -> str:
    """Clean text for bilingual Gemini 2.5 Flash TTS: keeps fluent English tech terms while smoothing Thai phrasing & clock times."""
    txt = str(raw or "")
    txt = re.sub(r"```[\s\S]*?```", " ", txt)
    txt = re.sub(r"`([^`]+)`", r" \1 ", txt)
    txt = re.sub(r"\*\*([^*]+)\*\*", r"\1", txt)
    txt = re.sub(r"\[([^\]]+)\]", r" \1 ", txt)
    txt = re.sub(r"https?://\S+", " ", txt)

    # Convert lists and newlines into clean pauses
    txt = re.sub(r"(?m)^\s*[-*•▪►▸●]\s*", ", ", txt)
    txt = re.sub(r"(?m)^\s*\d+[\.\)]\s+", ", ", txt)
    txt = re.sub(r"\n+", ", ", txt)

    # Natural spoken Thai formats for titles, clock times, years & symbols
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

    # Strip emojis & noisy punctuation while keeping commas, periods, ? and !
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
    try:
        _TTS_DISK_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        path = _tts_disk_cache_path(key_str)
        path.write_bytes(wav_bytes)
        # Keep persistent cache bounded to 200 most recent clips
        files = list(_TTS_DISK_CACHE_DIR.glob("*.wav"))
        if len(files) > 200:
            files.sort(key=lambda p: p.stat().st_mtime)
            for stale in files[:-180]:
                try:
                    stale.unlink()
                except Exception:
                    pass
    except Exception as cache_err:
        logger.debug(f"TTS disk cache write skipped: {cache_err}")


def _synthesize_gemini_tts(text: str, voice_name: str, style_hint: str) -> Tuple[bytes, str]:
    """Synthesize multi-speaker Thai/English voice using Gemini 2.5 Flash Preview TTS."""
    global _GEMINI_TTS_COOLDOWN_UNTIL
    now = time.time()
    if now < _GEMINI_TTS_COOLDOWN_UNTIL:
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
    for key_idx in range(len(keys)):
        try:
            client = _get_gemini_client(key_idx)

            def _call_api():
                return client.models.generate_content(
                    model=tts_model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_modalities=["AUDIO"],
                        speech_config=types.SpeechConfig(
                            voice_config=types.VoiceConfig(
                                prebuilt_voice_config=types.PrebuiltVoiceConfig(
                                    voice_name=voice_name
                                )
                            )
                        ),
                    ),
                )

            future = _TTS_EXECUTOR.submit(_call_api)
            response = future.result(timeout=15.0)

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
                import base64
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
        _GEMINI_TTS_COOLDOWN_UNTIL = time.time() + 20.0
    raise RuntimeError(f"Gemini TTS failed: {last_err}")


@bp.route('/api/qa/bot-tts', methods=['POST'])
def api_qa_bot_tts():
    """Synthesize distinct multi-character Thai/English voices via Gemini 2.5 Flash TTS with RAM+Disk cache and Edge/gTTS fallback."""
    try:
        data = request.get_json(silent=True) or {}
        raw_text = str(data.get('text', '') or '')
        gemini_text = _clean_gemini_tts_text(raw_text)
        fallback_cleaned = _clean_bot_tts_text(raw_text)
        if not gemini_text and not fallback_cleaned:
            return jsonify({'error': 'text field is required'}), 400

        target_id = str(data.get('targetId') or 'bot').strip().lower()
        base_target = target_id.replace('profile:', '', 1)
        default_gem_voice, default_style = _GEMINI_VOICE_DEFAULTS.get(
            base_target, _GEMINI_VOICE_DEFAULTS['bot']
        )

        requested_gem_voice = str(data.get('geminiVoice') or '').strip()
        gemini_voice = (
            requested_gem_voice
            if requested_gem_voice in _GEMINI_TTS_ALLOWED_VOICES
            else default_gem_voice
        )
        voice_style = str(data.get('voiceStyle') or default_style).strip()[:240]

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

        gemini_cache_key = f"G25|{gemini_voice}|{voice_style}|{gemini_text}"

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
            with _BOT_TTS_LOCK:
                if len(_BOT_TTS_CACHE) >= 120:
                    _BOT_TTS_CACHE.pop(next(iter(_BOT_TTS_CACHE)), None)
                _BOT_TTS_CACHE[gemini_cache_key] = (disk_hit, 'audio/wav', 'gemini-2.5-flash-preview-tts', gemini_voice)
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
                with _BOT_TTS_LOCK:
                    if len(_BOT_TTS_CACHE) >= 120:
                        _BOT_TTS_CACHE.pop(next(iter(_BOT_TTS_CACHE)), None)
                    _BOT_TTS_CACHE[gemini_cache_key] = (
                        audio_bytes,
                        audio_mime,
                        'gemini-2.5-flash-preview-tts',
                        gemini_voice,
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
            gTTS(fallback_cleaned, lang='th').write_to_fp(buf)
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

        with _BOT_TTS_LOCK:
            if len(_BOT_TTS_CACHE) >= 120:
                _BOT_TTS_CACHE.pop(next(iter(_BOT_TTS_CACHE)), None)
            _BOT_TTS_CACHE[fallback_key] = (audio_bytes, 'audio/mpeg', engine_used, voice_used)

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
        return jsonify({'error': str(e)}), 500


@bp.route('/api/qa/master', methods=['POST'])
def api_qa_master():
    try:
        data = request.get_json()
        if not data or 'messages' not in data:
            return jsonify({'error': 'messages field is required'}), 400
        
        messages = data['messages']
        from orchestrator.master_agent import MasterAgent
        response_text = MasterAgent.run(messages)
        
        return jsonify({'success': True, 'response': response_text})
    except Exception as e:
        logger.error(f"Error in api_qa_master: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/workflow/execute', methods=['POST'])
def api_workflow_execute():
    try:
        data = request.get_json()
        if not data or 'nodes' not in data or 'edges' not in data:
            return jsonify({'error': 'Invalid workflow graph'}), 400
        
        from orchestrator.workflow_engine import run_workflow
        result = run_workflow(data['nodes'], data['edges'])
        
        return jsonify({'success': True, 'result': result})
    except Exception as e:
        logger.error(f"Error in workflow execute: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


_WORKFLOWS_TABLE_ENSURED = False


def _ensure_workflows_table(cursor, conn):
    global _WORKFLOWS_TABLE_ENSURED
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
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        ALTER TABLE workflows ADD COLUMN IF NOT EXISTS project_id VARCHAR(255);
    """)
    conn.commit()
    _WORKFLOWS_TABLE_ENSURED = True


@bp.route('/api/workflows', methods=['GET', 'POST'])
def api_workflows():
    from db_ingestion import get_db_connection
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    try:
        cursor = conn.cursor()
        _ensure_workflows_table(cursor, conn)
        if request.method == 'GET':
            project_id = request.args.get('project_id')
            if project_id:
                cursor.execute("SELECT id, name, description, nodes, edges, updated_at FROM workflows WHERE project_id = %s ORDER BY updated_at DESC", (project_id,))
            else:
                cursor.execute("SELECT id, name, description, nodes, edges, updated_at FROM workflows ORDER BY updated_at DESC")
            workflows = [{"id": str(r[0]), "name": r[1], "description": r[2], "nodes": r[3], "edges": r[4], "updated_at": r[5].isoformat() if r[5] else None} for r in cursor.fetchall()]
            return jsonify({'success': True, 'workflows': workflows})
        elif request.method == 'POST':
            d = request.get_json()
            cursor.execute(
                "INSERT INTO workflows (name, description, nodes, edges, project_id) VALUES (%s, %s, %s, %s, %s) RETURNING id",
                (d.get('name', 'Untitled'), d.get('description', ''), json.dumps(d.get('nodes', [])), json.dumps(d.get('edges', [])), d.get('project_id'))
            )
            wf_id = cursor.fetchone()[0]
            conn.commit()
            return jsonify({'success': True, 'id': str(wf_id)})
    except Exception as e:
        logger.error(f"Error in api_workflows: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500
    finally:
        try:
            cursor.close()
            conn.close()
        except: pass


@bp.route('/api/workflows/<wf_id>', methods=['PUT', 'DELETE'])
def api_workflows_detail(wf_id):
    from db_ingestion import get_db_connection
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    try:
        cursor = conn.cursor()
        _ensure_workflows_table(cursor, conn)
        if request.method == 'PUT':
            d = request.get_json()
            cursor.execute(
                "UPDATE workflows SET name = %s, description = %s, nodes = %s, edges = %s, updated_at = CURRENT_TIMESTAMP WHERE id = %s RETURNING id",
                (d.get('name', 'Untitled'), d.get('description', ''), json.dumps(d.get('nodes', [])), json.dumps(d.get('edges', [])), wf_id)
            )
            if cursor.rowcount == 0:
                return jsonify({'error': 'Workflow not found'}), 404
            conn.commit()
            return jsonify({'success': True, 'id': wf_id})
        elif request.method == 'DELETE':
            cursor.execute("DELETE FROM workflows WHERE id = %s", (wf_id,))
            if cursor.rowcount == 0:
                return jsonify({'error': 'Workflow not found'}), 404
            conn.commit()
            return jsonify({'success': True})
    except Exception as e:
        logger.error(f"Error in api_workflows_detail: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500
    finally:
        try:
            cursor.close()
            conn.close()
        except: pass

