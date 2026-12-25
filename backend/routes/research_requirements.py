"""Admin API usage/billing, QA Research chat & overview, Requirement extraction/sync, and QA Security scan."""
import json
import logging
import os
import re
import tempfile
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import requests
from flask import Blueprint, Response, jsonify, request, send_file, send_from_directory
from flask_cors import cross_origin
from werkzeug.utils import secure_filename

logger = logging.getLogger(__name__)
bp = Blueprint('research_requirements', __name__)

from core.auth import (
    _auth_401_response,
    admin_required,
    get_request_user,
    has_menu_access,
    project_access_required,
    resolve_request_auth,
)
from core.project_access import allowed_project_keys, authorize_project, can_access, forbidden

_SECURITY_PREFIX = '/api/qa/security/'
_CI_GATE_PATH = _SECURITY_PREFIX + 'ci/gate'


def _body():
    """The JSON object sent, or {}."""
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def _security_access_error():
    payload = resolve_request_auth()
    if not payload:
        return _auth_401_response()
    ok, message, code = has_menu_access(payload, 'qa_security')
    # Approving an Active Scan is also an admin's job, though admins have no QA Security menu
    admin_approval = code == 'MENU_FORBIDDEN' and payload.get('role') == 'admin' \
        and request.path.startswith(_SECURITY_PREFIX + 'zap/approvals')
    if not ok and not admin_approval:
        return jsonify({'error': message, 'code': code}), 403
    for project_id in (request.args.get('project_id'), _body().get('project_id')):
        if str(project_id or '').strip():
            _, err = authorize_project(project_id)
            if err:
                return err
    return None


@bp.before_request
def _guard_security_routes():
    """Every QA Security API needs the QA Security menu, and access to the project it names."""
    if request.method == 'OPTIONS' or not request.path.startswith(_SECURITY_PREFIX):
        return None
    err = _security_access_error()
    if err and request.path == _CI_GATE_PATH:
        # Pipelines made from the older template read only exit_code, and take a missing one as a pass
        response, status = err
        return jsonify({**response.get_json(), 'exit_code': 1}), status
    return err


def _scan_source():
    """'mcp' for API keys: a program, so Active Scans need a person's approval and the strict allowlist."""
    return 'mcp' if (resolve_request_auth() or {}).get('auth_type') == 'api_token' else 'ui'


def _server_path_error():
    """A path is read on the server, which holds every project's files."""
    if allowed_project_keys() is None:
        return None
    return jsonify({'error': 'การสแกนไฟล์บนเซิร์ฟเวอร์ใช้ได้เฉพาะผู้ที่มีสิทธิ์ทุกโปรเจกต์', 'code': 'FULL_ACCESS_REQUIRED'}), 403


def _zap_job_error(job):
    """A job without a project is for full-access users only."""
    if allowed_project_keys() is None:
        return None
    return authorize_project(job['project_id'])[1] if job.get('project_id') else forbidden()


def _zap_traffic_error(target_url, project_id):
    """ZAP keeps the traffic of every project together. A limited user must name a project, and may not
    read a host that was only ever scanned for projects they cannot see."""
    if allowed_project_keys() is None:
        return None
    _, err = authorize_project(project_id)
    if err:
        return err
    from urllib.parse import urlparse
    from db_ingestion import get_db_connection
    from security_scanner_engine import init_security_scans_table
    from zap_scanner_engine import init_zap_jobs_table

    def host(url):
        try:
            return (urlparse(str(url or '').strip()).hostname or '').lower()
        except ValueError:
            return ''
    init_security_scans_table()
    init_zap_jobs_table()
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT s.project_id, p.project_code, s.target FROM (
                SELECT project_id, target_label AS target FROM qa_security_scans
                UNION SELECT project_id, target_url FROM qa_security_zap_jobs
            ) s LEFT JOIN projects p ON p.project_id::text = s.project_id
        """)
        owners = [(r[0], r[1]) for r in cur.fetchall() if host(r[2]) == host(target_url)]
        cur.close()
    finally:
        conn.close()
    if owners and not any(can_access(*o) for o in owners):
        return forbidden()
    return None

@bp.route('/api/admin/usage', methods=['GET'])
def admin_usage_stats():
    try:
        from db_ingestion import get_api_usage_stats
        time_filter = request.args.get('time_filter', 'all')
        stats = get_api_usage_stats(time_filter=time_filter)
        return jsonify({'success': True, 'stats': stats})
    except Exception as e:
        logger.error(f"Error fetching usage stats: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@bp.route('/api/admin/usage/recalculate', methods=['POST'])
@admin_required
def admin_recalculate_usage():
    try:
        from db_ingestion import recalculate_api_usage_costs
        result = recalculate_api_usage_costs()
        status = 200 if result.get('success') else 500
        return jsonify(result), status
    except Exception as e:
        logger.error(f"Error recalculating usage costs: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@bp.route('/api/admin/credit', methods=['GET', 'POST'])
def admin_billing_credit():
    try:
        from db_ingestion import get_billing_credit, update_billing_credit
        if request.method == 'GET':
            credit = get_billing_credit()
            return jsonify({'success': True, 'credit_thb': credit})
        elif request.method == 'POST':
            payload = resolve_request_auth()
            if not payload:
                return jsonify({'success': False, 'error': 'Unauthorized, please login'}), 401
            if payload.get('role') != 'admin':
                return jsonify({'success': False, 'error': 'Forbidden: Admin privileges required'}), 403
            data = request.json or {}
            new_amount = float(data.get('credit_thb', 0.0))
            if update_billing_credit(new_amount):
                return jsonify({'success': True, 'message': 'Credit updated successfully', 'credit_thb': new_amount})
            else:
                return jsonify({'success': False, 'error': 'Failed to update credit'}), 500
    except Exception as e:
        logger.error(f"Error handling billing credit: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@bp.route('/api/research/knowledge-overview', methods=['GET'])
def research_knowledge_overview():
    project_id = request.args.get('project_id')
    if not project_id:
        return jsonify({'error': 'Missing project_id'}), 400
    conn = None
    cursor = None
    try:
        from db_ingestion import get_db_connection
        conn = get_db_connection()
        cursor = conn.cursor()

        # 1. Active Documents
        cursor.execute("""
            SELECT doc_id, original_filename, doc_category, doc_type, LENGTH(COALESCE(full_markdown_content, ''))
            FROM documents
            WHERE project_id = %s::uuid AND (status = 'Active' OR status IS NULL)
            ORDER BY doc_id DESC;
        """, (project_id,))
        docs = [
            {
                "doc_id": str(r[0]),
                "filename": r[1] or "Document",
                "category": r[2] or "General",
                "doc_type": r[3] or "Document",
                "size_chars": int(r[4] or 0)
            }
            for r in cursor.fetchall()
        ]

        # 2. Counts across Agents
        def safe_count(sql):
            try:
                cursor.execute(sql, (project_id,))
                return int(cursor.fetchone()[0] or 0)
            except Exception:
                conn.rollback()
                return 0

        reqs_count = safe_count("SELECT COUNT(*) FROM structured_requirements WHERE project_id = %s::uuid;")
        gen_docs_count = safe_count("SELECT COUNT(*) FROM qa_generated_documents WHERE project_id = %s::uuid AND UPPER(COALESCE(status, '')) = 'COMPLETED';")
        audits_count = safe_count("SELECT COUNT(*) FROM qa_transactions WHERE project_id = %s::uuid;")
        diagrams_count = safe_count("SELECT COUNT(*) FROM qa_analysis_diagrams WHERE project_id = %s::uuid;")
        testcases_count = safe_count("SELECT COUNT(*) FROM qa_automation_testcases WHERE project_id = %s::uuid;")

        return jsonify({
            "success": True,
            "documents": docs,
            "stats": {
                "docs_count": len(docs),
                "reqs_count": reqs_count,
                "generated_docs_count": gen_docs_count,
                "audits_count": audits_count,
                "has_diagram": diagrams_count > 0,
                "testcases_count": testcases_count
            }
        })
    except Exception as e:
        logger.error(f"Error in research_knowledge_overview: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500
    finally:
        if cursor: cursor.close()
        if conn: conn.close()


@bp.route('/api/research/board-cards', methods=['GET'])
def research_board_cards():
    """List the project's QA Board cards for the QA Research card picker (read-only)."""
    project_id = request.args.get('project_id')
    try:
        project_id = str(uuid.UUID(str(project_id)))
    except (TypeError, ValueError):
        return jsonify({'error': 'Missing or invalid project_id'}), 400
    conn = None
    cursor = None
    try:
        from db_ingestion import get_db_connection
        import research_board_cards as rbc
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection error'}), 500
        cursor = conn.cursor()
        cards, live_error = rbc.load_research_cards(cursor, project_id)
        return jsonify({
            'success': True,
            'cards': [rbc.summarize_card(c) for c in cards],
            'live_error': live_error or None,
        })
    except Exception as e:
        logger.error(f"Error in research_board_cards: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500
    finally:
        if cursor: cursor.close()
        if conn: conn.close()


def _load_research_card_context(project_id, card_ids, include_all_cards, query=""):
    """Load selected (or all) board cards of the project as a research context block."""
    if not project_id or not (card_ids or include_all_cards):
        return None
    try:
        project_id = str(uuid.UUID(str(project_id)))
    except (TypeError, ValueError):
        return None
    conn = None
    cursor = None
    try:
        from db_ingestion import get_db_connection
        import research_board_cards as rbc
        conn = get_db_connection()
        if not conn:
            return None
        cursor = conn.cursor()
        cards, _live_error = rbc.load_research_cards(cursor, project_id, None if include_all_cards else card_ids)
        return rbc.build_cards_context(cards, all_cards=include_all_cards, query=query)
    except Exception as e:
        logger.warning(f"Could not build board card context for research: {e}")
        return None
    finally:
        if cursor: cursor.close()
        if conn: conn.close()


# Characters of project context the research prompt holds (orchestrator.agents.QAResearchAgent)
RESEARCH_CONTEXT_CHARS = 100000


@bp.route('/api/research/chat', methods=['POST'])
@project_access_required()
def research_chat():
    logger.info("Received request at /api/research/chat. Processing...")
    data = request.get_json()
    if not data or 'message' not in data:
        return jsonify({'error': 'No message provided'}), 400
        
    project_id = data.get('project_id')
    message = data.get('message')
    history = (data.get('history') or [])[-10:]
    doc_ids = data.get('doc_ids') or []
    research_mode = data.get('research_mode') or 'deep_research'
    from research_board_cards import normalize_card_ids
    card_ids = normalize_card_ids(data.get('card_ids'))
    include_all_cards = bool(data.get('include_all_cards'))

    try:
        # 1. Retrieve comprehensive multi-source grounded context from DB (optionally scoped by doc_ids)
        logger.info(f"Querying comprehensive knowledge base for project {project_id} (mode={research_mode}, scoped_docs={len(doc_ids)})...")
        import db_ingestion
        import base64
        # Cards first: the knowledge base gets what is left of the prompt, most relevant sections first
        card_ctx = _load_research_card_context(project_id, card_ids, include_all_cards, message) or {}
        kb_budget = max(30000, RESEARCH_CONTEXT_CHARS - len(card_ctx.get('context_str') or '') - 1000)
        # What the other agents produced in this project (test runs, scans, k6 scripts, ...)
        try:
            from research_agents import build_agent_work
            agent_work = build_agent_work(project_id, message, data.get('perf_reports'))
        except Exception as agent_err:
            logger.warning(f"Work of the other agents not loaded for research: {agent_err}")
            agent_work = {}
        ctx_data = db_ingestion.retrieve_comprehensive_qa_context(
            project_id, message, history=history, doc_ids=doc_ids if doc_ids else None, budget=kb_budget,
            agent_work=agent_work
        )
        
        context_str = ctx_data.get('context_str', '')
        project_name = ctx_data.get('project_name', '')
        project_code = ctx_data.get('project_code', '')

        if card_ctx.get('context_str'):
            context_str = f"{card_ctx['context_str']}\n\n{context_str}" if context_str else card_ctx['context_str']

        # Container numbers in the question: the computed check digit goes first, as a fact the AI cannot compute
        from container_check import context_section as _container_section
        container_ctx = _container_section(message)
        if container_ctx:
            context_str = f"{container_ctx}\n\n{context_str}" if context_str else container_ctx

        logger.info(
            f"Assembled comprehensive QA context ({len(context_str)} chars, {ctx_data.get('docs_count', 0)} docs, "
            f"{ctx_data.get('reqs_count', 0)} reqs, {ctx_data.get('chunks_matched', 0)} chunks) for project '{project_name}' ({project_code})."
        )
        
        # 2. Serialize recent history into text format
        history_text = ""
        for h in history:
            role = "User" if h.get("role") == "user" else "Assistant"
            history_text += f"{role}: {(h.get('content') or '')[:1200]}\n"
        
        try:
            from orchestrator.state import QAState
            from orchestrator.agents import QAResearchAgent
        except ImportError:
            from backend.orchestrator.state import QAState
            from backend.orchestrator.agents import QAResearchAgent
            
        qa_state = QAState(
            project_id=project_id,
            project_name=project_name,
            project_code=project_code,
            doc_type=research_mode,
            kb_context=context_str,
            instruction=message,
            original_text=history_text
        )

        # Everyday conversation is answered without the project's documents, so it lists no sources
        casual, reply = QAResearchAgent.reply_stream(qa_state)
        sources_payload = {"mode": research_mode, "casual": True, "sources": []} if casual else {
            "mode": research_mode,
            "docs_count": ctx_data.get("docs_count", 0),
            "reqs_count": ctx_data.get("reqs_count", 0),
            "generated_docs_count": ctx_data.get("generated_docs_count", 0),
            "audits_count": ctx_data.get("audits_count", 0),
            "has_diagram": ctx_data.get("has_diagram", False),
            "chunks_matched": ctx_data.get("chunks_matched", 0),
            "cards_count": card_ctx.get("cards_count", 0),
            "cards_truncated": card_ctx.get("truncated", 0),
            # Card sources are capped so the base64 header stays well under proxy header limits
            "sources": (card_ctx.get("sources") or [])[:30] + (ctx_data.get("sources_metadata") or [])
        }
        encoded_sources = base64.b64encode(
            json.dumps(sources_payload, ensure_ascii=False).encode("utf-8")
        ).decode("ascii")
        
        from flask import Response, stream_with_context
        def generate():
            yield ""
            for chunk in reply:
                yield chunk
                
        resp = Response(stream_with_context(generate()), mimetype='text/plain; charset=utf-8')
        resp.headers['X-Research-Sources'] = encoded_sources
        resp.headers['Access-Control-Expose-Headers'] = 'X-Research-Sources'
        return resp
            
    except Exception as e:
        logger.error(f"Research chat error: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500


@bp.route('/api/requirements/extract', methods=['POST'])
def extract_requirements():
    try:
        from agent_1_ingestion import extract_requirements_from_text
        data = request.json
        project_id = data.get('project_id')
        doc_id = data.get('doc_id')
        text = data.get('text')
        
        if not project_id or not doc_id or not text:
            return jsonify({'error': 'Missing project_id, doc_id, or text'}), 400
            
        success, msg = extract_requirements_from_text(text, project_id, doc_id)
        if success:
            return jsonify({'success': True, 'message': msg})
        return jsonify({'error': msg}), 500
    except Exception as e:
        logger.error(f"Error extracting requirements: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


GITHUB_MAX_CHARS = 20_000_000


def _fetch_github_code(repo_url: str) -> tuple:
    """The code of a repository, and why it is not all of it (empty = everything was read)."""
    import tempfile
    import subprocess
    import os
    if not repo_url.startswith("https://github.com/"):
        raise ValueError("ลิงก์ไม่ถูกต้อง ต้องขึ้นต้นด้วย https://github.com/")
        
    combined_code = []
    total_chars = 0
    unread = left_out = 0
    allowed_extensions = {'.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.go', '.php', '.c', '.cpp', '.cs', '.rb', '.html', '.css',
                          '.mjs', '.cjs', '.svelte', '.vue', '.yml', '.yaml', '.json', '.sh', '.properties'}
    # Generated files: long, and not the project's own code
    generated = ('.min.js', '.min.css', '-lock.json', '-lock.yaml')
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # Never wait for a password: nobody can type one here
        env = {**os.environ, 'GIT_TERMINAL_PROMPT': '0', 'GCM_INTERACTIVE': 'never'}
        try:
            result = subprocess.run(['git', 'clone', '--depth', '1', repo_url, tmpdir], capture_output=True, text=True,
                                    encoding='utf-8', errors='replace', stdin=subprocess.DEVNULL, env=env, timeout=120)
        except subprocess.TimeoutExpired:
            raise ValueError("ดาวน์โหลด Repository ไม่เสร็จใน 120 วินาที กรุณาลองใหม่")
        if result.returncode != 0:
            logger.warning(f"git clone failed: {result.stderr}")
            if 'not found' in result.stderr or 'could not read Username' in result.stderr or 'Authentication failed' in result.stderr:
                raise ValueError("ไม่พบ Repository นี้ หรือเป็นแบบ Private กรุณาตรวจลิงก์")
            raise ValueError("ดาวน์โหลด Repository ไม่สำเร็จ กรุณาตรวจลิงก์และการเชื่อมต่ออินเทอร์เน็ต")

        seen = set()
        found = []
        for root, dirs, files in os.walk(tmpdir):
            dirs[:] = [d for d in dirs if d not in ('.git', 'node_modules')]
                
            for file in files:
                ext = os.path.splitext(file)[1].lower()
                name = file.lower()
                is_env = name == '.env' or name.startswith('.env.')
                if (ext in allowed_extensions or is_env) and not name.endswith(generated):
                    filepath = os.path.join(root, file)
                    relpath = os.path.relpath(filepath, tmpdir)
                    # Code before data and pages, small before large, so that a limit leaves out the least
                    found.append((ext in ('.json', '.html', '.css'), os.path.getsize(filepath), relpath, filepath))

        for _, _, relpath, filepath in sorted(found):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
            except Exception:
                unread += 1
                continue
            if content in seen:
                continue  # the same file again, as in copied tool folders
            if total_chars + len(content) > GITHUB_MAX_CHARS:
                left_out += 1
                continue
            seen.add(content)
            combined_code.append(f"\n\n--- FILE: {relpath.replace(os.sep, '/')} ---\n{content}")
            total_chars += len(content)

    if not combined_code:
        raise ValueError("ไม่พบไฟล์ Source Code ที่ตรวจได้ใน Repository นี้")
        
    unchecked = []
    if left_out:
        unchecked.append(f"Repository ใหญ่เกินไป ยังไม่ได้ตรวจ {left_out} ไฟล์")
    if unread:
        unchecked.append(f"อ่านไม่ได้ {unread} ไฟล์")
    return "".join(combined_code), unchecked


@bp.route('/api/qa/security/scan', methods=['POST'])
def api_qa_security_scan():
    try:
        from security_scanner_engine import (
            finish_scan,
            normalize_security_standards,
            save_security_scan_record,
            scan_project_api_collection,
            scan_source_code_sast,
            scan_web_application,
        )

        data = request.get_json(silent=True) or {}
        if not data:
            return jsonify({'error': 'No JSON payload provided'}), 400

        scan_mode = (data.get('scan_mode') or '').strip().lower()
        project_id = (data.get('project_id') or '').strip()
        standards_list, standard = normalize_security_standards(
            data.get('standards'),
            fallback_standard=data.get('standard', 'OWASP Top 10 (2021)'),
        )
        language = data.get('language', 'auto')
        use_ai = bool(data.get('use_ai', False))

        # Infer scan_mode for backward compatibility
        if not scan_mode:
            if data.get('target_url'):
                scan_mode = 'web_url'
            elif data.get('collection_id'):
                scan_mode = 'api_collection'
            elif data.get('github_url'):
                scan_mode = 'github'
            else:
                scan_mode = 'paste'

        if scan_mode == 'web_url':
            target_url = (data.get('target_url') or '').strip()
            if not target_url:
                return jsonify({'error': 'กรุณาระบุ URL ของเว็บไซต์ที่ต้องการสแกน'}), 400
            scan_profile = (data.get('scan_profile') or 'full_web').strip()
            max_pages = max(1, min(500, int(data.get('max_pages') or 300)))
            auth_config = data.get('auth_config') if isinstance(data.get('auth_config'), dict) else None

            result = scan_web_application(
                target_url=target_url,
                standard=standard,
                scan_profile=scan_profile,
                max_pages=max_pages,
                auth_config=auth_config,
                use_ai=use_ai,
            )
            scan_id = save_security_scan_record(project_id, 'web_url', result.get('target', target_url), standard, result)
            result['scan_id'] = scan_id
            return jsonify(result)

        if scan_mode == 'api_collection':
            if not project_id:
                return jsonify({'error': 'กรุณาเลือกโครงการก่อนสแกน API Collection'}), 400
            collection_id = (data.get('collection_id') or 'ALL').strip()
            base_url_override = (data.get('base_url') or '').strip()
            auth_config = data.get('auth_config') if isinstance(data.get('auth_config'), dict) else None

            result = scan_project_api_collection(
                project_id=project_id,
                collection_id=collection_id,
                base_url_override=base_url_override,
                auth_config=auth_config,
                standard=standard,
                use_ai=use_ai,
                allow_write=data.get('allow_write') is True,
            )
            scan_id = save_security_scan_record(project_id, 'api_collection', result.get('target', 'Project APIs'), standard, result)
            result['scan_id'] = scan_id
            return jsonify(result)

        if scan_mode == 'github' or data.get('github_url'):
            github_url = (data.get('github_url') or '').strip()
            if not github_url:
                return jsonify({'error': 'กรุณาระบุลิงก์ GitHub Repository'}), 400
            try:
                source_code, unchecked = _fetch_github_code(github_url)
                language = 'auto (GitHub Repo)'
            except Exception as github_err:
                return jsonify({'error': str(github_err)}), 400

            result = scan_source_code_sast(
                source_code=source_code,
                language=language,
                standard=standard,
                target_label=github_url,
                use_ai=use_ai,
            )
            result['scan_mode'] = 'github'
            finish_scan(result, unchecked)
            scan_id = save_security_scan_record(project_id, 'github', github_url, standard, result)
            result['scan_id'] = scan_id
            return jsonify(result)

        # Default: source code / uploaded files SAST
        source_code = data.get('source_code') or ''
        target_label = (data.get('target_label') or 'Source Code Snippet').strip()
        if not source_code.strip():
            return jsonify({'error': 'กรุณาระบุ Source Code หรืออัปโหลดไฟล์ที่ต้องการตรวจสอบ'}), 400

        result = scan_source_code_sast(
            source_code=source_code,
            language=language,
            standard=standard,
            target_label=target_label,
            use_ai=use_ai,
        )
        scan_id = save_security_scan_record(project_id, scan_mode or 'paste', target_label, standard, result)
        result['scan_id'] = scan_id
        return jsonify(result)

    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400
    except Exception as e:
        logger.error(f"QA Security Scan error: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/qa/security/history', methods=['GET'])
def api_qa_security_history():
    try:
        from security_scanner_engine import get_security_scan_history
        project_id = (request.args.get('project_id') or '').strip() or None
        limit = max(1, min(50, int(request.args.get('limit') or 20)))
        items = get_security_scan_history(project_id=project_id, limit=limit, allowed=allowed_project_keys())
        return jsonify({'success': True, 'history': items})
    except Exception as e:
        logger.error(f"Error loading security scan history: {e}")
        return jsonify({'error': str(e), 'history': []}), 500


@bp.route('/api/qa/security/history/<scan_id>', methods=['DELETE'])
def api_qa_security_delete_history(scan_id):
    try:
        from security_scanner_engine import delete_security_scan_record, get_security_scan_project
        found, project_id, project_code = get_security_scan_project(scan_id)
        if found and not can_access(project_id, project_code):
            return forbidden()
        ok = found and delete_security_scan_record(scan_id)
        if ok:
            return jsonify({'success': True})
        return jsonify({'error': 'ไม่พบประวัติการสแกนที่ต้องการลบ'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@bp.route('/api/qa/security/export-excel', methods=['POST'])
def api_qa_security_export_excel():
    try:
        import io
        from flask import send_file
        from security_scanner_engine import generate_security_excel_bytes

        data = request.get_json(silent=True) or {}
        if not data:
            return jsonify({'error': 'ไม่พบข้อมูลรายงานสำหรับสร้างไฟล์ Excel'}), 400

        xlsx_bytes = generate_security_excel_bytes(data)
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"Spectra_QA_Security_Report_{stamp}.xlsx"
        return send_file(
            io.BytesIO(xlsx_bytes),
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename,
        )
    except Exception as e:
        logger.error(f"Error exporting security Excel report: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/qa/security/export-certificate', methods=['POST'])
def api_qa_security_export_certificate():
    try:
        import io
        import re
        from flask import send_file
        from security_scanner_engine import generate_security_certificate_pdf_bytes, incomplete_reasons

        data = request.get_json(silent=True) or {}
        if not data:
            return jsonify({'error': 'ไม่พบข้อมูลผลการสแกนสำหรับออกใบรับรอง'}), 400

        unchecked = incomplete_reasons(data)
        if unchecked:
            return jsonify({'error': f"ออกใบรับรองไม่ได้ เพราะสแกนไม่ครบ: {' / '.join(unchecked)}"}), 400

        vuln_count = int(data.get('vulnerabilities_found') or 0)
        findings = data.get('findings') if isinstance(data.get('findings'), list) else []
        non_info_findings = [
            f for f in findings
            if str((f or {}).get('severity') or 'Info').strip().lower() != 'info'
        ]
        if vuln_count > 0 or len(non_info_findings) > 0:
            return jsonify({
                'error': 'สามารถออกใบรับรองความปลอดภัย (Certificate) ได้เฉพาะผลการทดสอบที่ไม่พบช่องโหว่ (0 Vulnerabilities) เท่านั้น'
            }), 400

        pdf_bytes = generate_security_certificate_pdf_bytes(data)
        raw_target = str(data.get('target') or data.get('target_label') or 'verified').strip()
        safe_target = re.sub(r'[^a-zA-Z0-9_-]+', '_', re.sub(r'^https?://', '', raw_target, flags=re.I)).strip('_')[:32] or 'verified'
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"Spectra_QA_Security_Certificate_{safe_target}_{stamp}.pdf"
        return send_file(
            io.BytesIO(pdf_bytes),
            mimetype='application/pdf',
            as_attachment=True,
            download_name=filename,
        )
    except Exception as e:
        logger.error(f"Error exporting security certificate PDF: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/qa/security/zap/status', methods=['GET'])
def api_qa_security_zap_status():
    try:
        from zap_scanner_engine import get_zap_status
        return jsonify(get_zap_status())
    except Exception as e:
        return jsonify({'online': False, 'version': '', 'message': str(e)}), 200


@bp.route('/api/qa/security/zap/start', methods=['POST'])
def api_qa_security_zap_start():
    try:
        from zap_scanner_engine import (
            AllowlistViolationError,
            CircuitBreakerOpenError,
            ConcurrencyLimitError,
            HITLApprovalRequiredError,
            ProductionGuardrailError,
            start_zap_scan_job,
        )

        data = request.get_json(silent=True) or {}
        target_url = (data.get('target_url') or '').strip()
        if not target_url:
            return jsonify({'error': 'กรุณาระบุ URL ของเว็บไซต์ที่ต้องการสแกนด้วย OWASP ZAP'}), 400

        zap_mode = (data.get('scan_profile') or data.get('zap_mode') or 'zap_baseline').strip().lower()
        # The job is followed by its id, so a limited user's job must belong to one of their projects
        project_id, err = authorize_project((data.get('project_id') or '').strip())
        if err:
            return err
        max_pages = max(1, min(15, int(data.get('max_pages') or 5)))
        auth_config = data.get('auth_config') if isinstance(data.get('auth_config'), dict) else None
        confirm_production = bool(data.get('confirm_production', False))

        res = start_zap_scan_job(
            target_url=target_url,
            zap_mode=zap_mode,
            standards=data.get('standards'),
            fallback_standard=data.get('standard', 'OWASP Top 10 (2021)'),
            project_id=project_id,
            max_pages=max_pages,
            auth_config=auth_config,
            confirm_production=confirm_production,
            source=_scan_source(),
            approval_token=str(data.get('approval_token') or '').strip(),
        )
        return jsonify(res)
    except AllowlistViolationError as ave:
        return jsonify({'error': str(ave), 'code': 'ALLOWLIST_VIOLATION', 'details': ave.details}), 403
    except HITLApprovalRequiredError as hae:
        return jsonify({'error': str(hae), 'code': 'HUMAN_APPROVAL_REQUIRED'}), 403
    except ProductionGuardrailError as pge:
        return jsonify({
            'error': str(pge),
            'code': 'PRODUCTION_CONFIRMATION_REQUIRED',
            'production_assessment': pge.assessment,
        }), 409
    except ConcurrencyLimitError as cle:
        return jsonify({
            'error': str(cle),
            'code': 'CONCURRENCY_LIMIT_REACHED',
            'active_jobs': cle.active_jobs,
            'max_concurrent_jobs': cle.max_jobs,
        }), 429
    except CircuitBreakerOpenError as cbe:
        return jsonify({
            'error': str(cbe),
            'code': 'CIRCUIT_BREAKER_OPEN',
            'retry_after_sec': cbe.retry_after_sec,
        }), 503
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400
    except Exception as e:
        logger.error(f"Error starting OWASP ZAP scan: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 503


@bp.route('/api/qa/security/zap/approvals', methods=['GET'])
def api_qa_security_zap_approvals_list():
    try:
        from zap_scanner_engine import list_hitl_approvals
        return jsonify({'success': True, 'approvals': list_hitl_approvals(limit=25)})
    except Exception as e:
        return jsonify({'error': str(e), 'approvals': []}), 500


@bp.route('/api/qa/security/zap/approvals/<approval_id>/approve', methods=['POST'])
def api_qa_security_zap_approval_approve(approval_id):
    """Human-in-the-Loop (HITL) operator endpoint to approve a pending MCP Active Scan request.
    Only a person signed in to the web, other than the requester, can approve."""
    try:
        from zap_scanner_engine import SelfApprovalError, approve_hitl_request
        payload = resolve_request_auth() or {}
        user = str(payload.get('user') or '').strip()
        if payload.get('auth_type') == 'api_token' or not user:
            return jsonify({'error': 'ต้องอนุมัติด้วยการล็อกอินหน้าเว็บ ใช้ API Key อนุมัติไม่ได้', 'code': 'HUMAN_LOGIN_REQUIRED'}), 403
        try:
            res = approve_hitl_request(approval_id, approved_by=user)
        except SelfApprovalError as sae:
            return jsonify({'error': str(sae), 'code': 'SELF_APPROVAL_FORBIDDEN'}), 403
        return jsonify(res)
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400
    except Exception as e:
        logger.error(f"Error approving ZAP HITL request {approval_id}: {e}")
        return jsonify({'error': str(e)}), 500


@bp.route('/api/qa/security/stack/status', methods=['GET'])
def api_qa_security_stack_status():
    """Returns availability & guardrail posture for the 4-tool Free Starter Stack (Gitleaks, Trivy, Nuclei, OWASP ZAP)."""
    try:
        from devsecops_starter_stack import get_starter_stack_status
        return jsonify(get_starter_stack_status())
    except Exception as e:
        logger.error(f"Error checking starter security stack status: {e}")
        return jsonify({'error': str(e), 'tools': {}}), 500


@bp.route('/api/qa/security/stack/scan', methods=['POST'])
def api_qa_security_stack_scan():
    """Executes Gitleaks, Trivy, or Nuclei scan through unified guardrails and returns canonical Spectra QA report."""
    try:
        from devsecops_starter_stack import run_gitleaks_scan, run_nuclei_scan, run_trivy_scan
        from zap_scanner_engine import AllowlistViolationError, HITLApprovalRequiredError, ProductionGuardrailError

        data = request.get_json(silent=True) or {}
        tool = (data.get('tool') or '').strip().lower()
        project_id = (data.get('project_id') or '').strip()
        standards = data.get('standards') or data.get('standard')

        if (tool == 'gitleaks' and data.get('is_path')) or (
                tool == 'trivy' and str(data.get('scan_type') or 'fs').strip().lower() != 'image'):
            err = _server_path_error()
            if err:
                return err

        if tool == 'gitleaks':
            res = run_gitleaks_scan(
                target=data.get('target') or data.get('source_code') or '',
                is_path=bool(data.get('is_path', False)),
                standards=standards,
                project_id=project_id,
                target_label=(data.get('target_label') or '').strip(),
            )
            return jsonify(res)

        if tool == 'trivy':
            res = run_trivy_scan(
                target=data.get('target') or '',
                scan_type=(data.get('scan_type') or 'fs').strip().lower(),
                min_severity=(data.get('min_severity') or 'MEDIUM').strip().upper(),
                standards=standards,
                project_id=project_id,
            )
            return jsonify(res)

        if tool == 'nuclei':
            res = run_nuclei_scan(
                target_url=(data.get('target_url') or data.get('target') or '').strip(),
                profile=(data.get('profile') or 'safe_misconfig').strip().lower(),
                min_severity=(data.get('min_severity') or 'low').strip().lower(),
                standards=standards,
                project_id=project_id,
                source=_scan_source(),
                approval_token=str(data.get('approval_token') or '').strip(),
                confirm_production=bool(data.get('confirm_production', False)),
            )
            return jsonify(res)

        return jsonify({'error': "กรุณาระบุ tool เป็น 'gitleaks', 'trivy', หรือ 'nuclei'"}), 400
    except AllowlistViolationError as ave:
        return jsonify({'error': str(ave), 'code': 'ALLOWLIST_VIOLATION', 'details': ave.details}), 403
    except HITLApprovalRequiredError as hae:
        return jsonify({'error': str(hae), 'code': 'HUMAN_APPROVAL_REQUIRED'}), 403
    except ProductionGuardrailError as pge:
        return jsonify({'error': str(pge), 'code': 'PRODUCTION_CONFIRMATION_REQUIRED', 'production_assessment': pge.assessment}), 409
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400
    except Exception as e:
        logger.error(f"Starter stack scan error: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/qa/security/export-sarif', methods=['POST'])
def api_qa_security_export_sarif():
    """Exports any Spectra QA security scan result as standard SARIF 2.1.0 (.sarif.json)."""
    try:
        import io
        from flask import send_file
        from devsecops_starter_stack import convert_findings_to_sarif

        data = request.get_json(silent=True) or {}
        if not data:
            return jsonify({'error': 'ไม่พบข้อมูลผลการสแกนสำหรับส่งออก SARIF'}), 400

        sarif_doc = convert_findings_to_sarif(data)
        sarif_bytes = json.dumps(sarif_doc, indent=2, ensure_ascii=False).encode('utf-8')
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        return send_file(
            io.BytesIO(sarif_bytes),
            mimetype='application/sarif+json',
            as_attachment=True,
            download_name=f"Spectra_QA_Security_{stamp}.sarif.json",
        )
    except Exception as e:
        logger.error(f"Error exporting SARIF report: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/qa/security/translate-findings', methods=['POST'])
def api_qa_security_translate_findings():
    """Puts finding titles, descriptions and remediations into Thai: fixed text for common ZAP alerts, Gemini for the rest."""
    try:
        from security_thai import FIELDS, use_thai

        data = request.get_json(silent=True) or {}
        findings = data.get('findings')
        if not isinstance(findings, list) or len(findings) == 0:
            return jsonify({'error': 'ไม่พบรายการช่องโหว่สำหรับแปลเป็นภาษาไทย'}), 400

        findings = [{**f, 'id': str(f.get('id') or f'item_{i}')} for i, f in enumerate(findings) if isinstance(f, dict)]
        use_thai(findings)
        translations = {f['id']: {k: f.get(k) or '' for k in FIELDS} for f in findings}
        return jsonify({'success': True, 'translations': translations})
    except Exception as e:
        logger.error(f"Error translating security findings to Thai: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/qa/security/agent/rules', methods=['GET'])
def api_qa_security_agent_rules():
    """Returns Layer 1 QA Security 6-Category Rules, Guardrails & Exit Criteria."""
    try:
        from qa_security_agent import load_qa_security_rules
        return jsonify({'success': True, 'rules': load_qa_security_rules()})
    except Exception as e:
        logger.error(f"Error loading QA security agent rules: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/qa/security/agent/audit-spec', methods=['POST'])
def api_qa_security_agent_audit_spec():
    """Layer 2 Tool 1: Shift-Left SRS/OpenAPI Security Spec Audit."""
    try:
        from qa_security_agent import audit_spec_for_security, persist_agent_scan_if_scoped
        data = request.get_json(silent=True) or {}
        pid = str(data.get('project_id') or '')
        res = audit_spec_for_security(
            spec_text=data.get('spec_text') or '',
            project_id=pid,
            use_ai=bool(data.get('use_ai', True)),
        )
        res = persist_agent_scan_if_scoped(pid, res)
        return jsonify(res)
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400
    except Exception as e:
        logger.error(f"Error in audit-spec: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/qa/security/agent/auth-matrix', methods=['POST'])
def api_qa_security_agent_auth_matrix():
    """Layer 2 Tool 2: Semi-Auto Access Control Matrix Test (Staging/UAT Only)."""
    try:
        from qa_security_agent import persist_agent_scan_if_scoped, run_auth_matrix_test
        from zap_scanner_engine import AllowlistViolationError, ProductionGuardrailError

        data = request.get_json(silent=True) or {}
        pid = str(data.get('project_id') or '')
        res = run_auth_matrix_test(
            endpoints=data.get('endpoints') or [],
            tokens=data.get('tokens') or {},
            base_url=str(data.get('base_url') or ''),
            logout_check_token=str(data.get('logout_check_token') or ''),
            project_id=pid,
            source=_scan_source(),
        )
        res = persist_agent_scan_if_scoped(pid, res)
        return jsonify(res)
    except AllowlistViolationError as ave:
        return jsonify({'error': str(ave), 'code': 'ALLOWLIST_VIOLATION', 'details': ave.details}), 403
    except ProductionGuardrailError as pge:
        return jsonify({'error': str(pge), 'code': 'PRODUCTION_BLOCKED', 'production_assessment': pge.assessment}), 409
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400
    except Exception as e:
        logger.error(f"Error in auth-matrix: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/qa/security/agent/inspect-zap-traffic', methods=['POST'])
def api_qa_security_agent_inspect_zap():
    """Layer 2 Tool 3: Auto-Audit OWASP ZAP Passive Traffic & Cookie/JSON Exposure Inspector."""
    try:
        from qa_security_agent import inspect_zap_traffic, persist_agent_scan_if_scoped
        from zap_scanner_engine import AllowlistViolationError

        data = request.get_json(silent=True) or {}
        pid = str(data.get('project_id') or '')
        err = _zap_traffic_error(data.get('target_url'), pid)
        if err:
            return err
        res = inspect_zap_traffic(
            target_url=str(data.get('target_url') or ''),
            project_id=pid,
            source=_scan_source(),
        )
        res = persist_agent_scan_if_scoped(pid, res)
        return jsonify(res)
    except AllowlistViolationError as ave:
        return jsonify({'error': str(ave), 'code': 'ALLOWLIST_VIOLATION', 'details': ave.details}), 403
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400
    except Exception as e:
        logger.error(f"Error in inspect-zap-traffic: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/qa/security/agent/playwright-zap-audit', methods=['POST'])
def api_qa_security_agent_playwright_zap():
    """Phase 2: Runs Playwright Headless E2E routed through OWASP ZAP Passive Proxy and inspects captured traffic."""
    try:
        from qa_security_agent import run_playwright_zap_passive_audit
        from zap_scanner_engine import AllowlistViolationError

        data = request.get_json(silent=True) or {}
        err = _zap_traffic_error(data.get('target_url'), data.get('project_id'))
        if err:
            return err
        res = run_playwright_zap_passive_audit(
            target_url=str(data.get('target_url') or ''),
            project_id=str(data.get('project_id') or ''),
            source=_scan_source(),
        )
        return jsonify(res)
    except AllowlistViolationError as ave:
        return jsonify({'error': str(ave), 'code': 'ALLOWLIST_VIOLATION', 'details': ave.details}), 403
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400
    except Exception as e:
        logger.error(f"Error in playwright-zap-audit: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/qa/security/export-html', methods=['POST'])
def api_qa_security_export_html():
    """Phase 1: Exports any Spectra QA security scan result as a standalone printable HTML report."""
    try:
        import io
        from security_scanner_engine import generate_security_html_report

        data = request.get_json(silent=True) or {}
        if not data:
            return jsonify({'error': 'ไม่พบข้อมูลผลการสแกนสำหรับส่งออก HTML'}), 400

        html_str = generate_security_html_report(data)
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        return send_file(
            io.BytesIO(html_str.encode('utf-8')),
            mimetype='text/html; charset=utf-8',
            as_attachment=True,
            download_name=f"Spectra_QA_Security_Report_{stamp}.html",
        )
    except Exception as e:
        logger.error(f"Error exporting HTML security report: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/qa/security/diff', methods=['POST'])
def api_qa_security_diff():
    """Phase 2: Computes NEW / OPEN / FIXED regression diff & score trend against prior project scans."""
    try:
        from qa_security_agent import compute_security_scan_diff

        data = request.get_json(silent=True) or {}
        # Without a project the comparison would be with everyone's scans
        project_id, err = authorize_project(data.get('project_id'))
        if err:
            return err
        diff = compute_security_scan_diff(
            project_id=str(project_id or ''),
            target=str(data.get('target') or ''),
            current_findings=data.get('findings') or [],
            current_scan_id=str(data.get('scan_id') or ''),
        )
        return jsonify({'success': True, 'diff': diff})
    except Exception as e:
        logger.error(f"Error computing security diff: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/qa/security/ci/templates', methods=['GET'])
def api_qa_security_ci_templates():
    """Phase 2: Returns ready-to-copy GitHub Actions & GitLab CI Quality Gate YAML templates."""
    try:
        from qa_security_agent import build_cicd_templates

        templates = build_cicd_templates(
            api_base_url=request.args.get('api_base_url') or request.host_url.rstrip('/'),
            project_id=request.args.get('project_id') or '',
            target_url=request.args.get('target_url') or 'https://staging.example.com',
        )
        return jsonify({'success': True, 'templates': templates})
    except Exception as e:
        logger.error(f"Error generating CI/CD templates: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/qa/security/ci/gate', methods=['POST'])
def api_qa_security_ci_gate():
    """Phase 2: Single-call CI/CD Quality Gate endpoint returning exit_code (0/1), gate_status & SARIF 2.1.0."""
    try:
        from qa_security_agent import generate_security_report, inspect_zap_traffic
        from security_scanner_engine import incomplete_reasons
        from zap_scanner_engine import AllowlistViolationError

        data = request.get_json(silent=True) or {}
        target_url = str(data.get('target_url') or '').strip()
        project_id = str(data.get('project_id') or '').strip()
        fail_on_warning = bool(data.get('fail_on_warning', False))
        incoming_findings = data.get('findings')
        unchecked = []

        if isinstance(incoming_findings, list):
            findings = incoming_findings
        elif target_url:
            err = _zap_traffic_error(target_url, project_id)
            if err:
                return jsonify({**err[0].get_json(), 'exit_code': 1}), err[1]
            scan = inspect_zap_traffic(target_url=target_url, project_id=project_id, source='mcp')
            findings = scan.get('findings') or []
            unchecked = incomplete_reasons(scan)
        else:
            return jsonify({'error': 'กรุณาระบุ target_url หรือ findings สำหรับตรวจ CI Quality Gate', 'exit_code': 1}), 400

        rep = generate_security_report(
            findings=findings,
            target_label=target_url or 'CI/CD Security Quality Gate',
            include_manual_checklist=True,
            unchecked=unchecked,
        )
        gate_status = rep['exit_criteria']['gate_status']
        should_fail = gate_status in ('FAIL_BLOCKER', 'INCOMPLETE') or (fail_on_warning and gate_status == 'WARNING')
        return jsonify({
            'success': True,
            'exit_code': 1 if should_fail else 0,
            'gate_status': gate_status,
            'gate_label': rep['exit_criteria']['gate_label'],
            'incomplete_reasons': unchecked,
            'security_score': rep['security_score'],
            'grade': rep['grade'],
            'blocker_count': rep['exit_criteria']['blocker_count'],
            'warning_count': rep['exit_criteria']['warning_count'],
            'sarif': rep['sarif'],
        })
    except AllowlistViolationError as ave:
        return jsonify({'error': str(ave), 'code': 'ALLOWLIST_VIOLATION', 'exit_code': 1}), 403
    except Exception as e:
        logger.error(f"Error running CI quality gate: {e}", exc_info=True)
        return jsonify({'error': str(e), 'exit_code': 1}), 500


@bp.route('/api/qa/security/agent/report', methods=['POST'])
def api_qa_security_agent_report():
    """Layer 2 & 3 Tool 4: Deduplicated Quality Gate Report + Manual HITL Checklist."""
    try:
        from qa_security_agent import generate_security_report
        data = request.get_json(silent=True) or {}
        res = generate_security_report(
            findings=data.get('findings') or [],
            target_label=str(data.get('target_label') or 'Spectra QA Unified Security Audit'),
            include_manual_checklist=bool(data.get('include_manual_checklist', True)),
        )
        return jsonify(res)
    except Exception as e:
        logger.error(f"Error generating security agent report: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/qa/security/zap/jobs/<job_id>', methods=['GET'])
def api_qa_security_zap_job_status(job_id):
    try:
        from zap_scanner_engine import get_zap_job_status
        job = get_zap_job_status(job_id)
        if not job:
            return jsonify({'error': 'ไม่พบงานสแกน OWASP ZAP ที่ระบุ'}), 404
        err = _zap_job_error(job)
        if err:
            return err
        return jsonify(job)
    except Exception as e:
        logger.error(f"Error fetching ZAP job status {job_id}: {e}")
        return jsonify({'error': str(e)}), 500


@bp.route('/api/qa/security/zap/jobs/<job_id>/cancel', methods=['POST'])
def api_qa_security_zap_job_cancel(job_id):
    try:
        from zap_scanner_engine import cancel_zap_job, get_zap_job_status
        job = get_zap_job_status(job_id)
        err = _zap_job_error(job) if job else None
        if err:
            return err
        res = cancel_zap_job(job_id)
        return jsonify(res), (200 if res.get('success') else 404)
    except Exception as e:
        logger.error(f"Error cancelling ZAP job {job_id}: {e}")
        return jsonify({'error': str(e)}), 500


@bp.route('/api/requirements', methods=['GET'])
def get_requirements():
    project_id = request.args.get('project_id', type=str)
    try:
        from db_ingestion import get_db_connection
        conn = get_db_connection()
        cursor = conn.cursor()
        
        base_query = """
            SELECT 
                r.req_id, r.req_code, r.title, r.description, r.actors, 
                r.preconditions, r.steps, r.expected_results, r.ui_elements, 
                r.api_endpoints, r.status, r.created_at, r.doc_id,
                d.original_filename, d.doc_category, d.doc_type
            FROM structured_requirements r
            LEFT JOIN documents d ON r.doc_id = d.doc_id
        """
        if project_id:
            cursor.execute(base_query + " WHERE r.project_id = %s::uuid ORDER BY r.created_at DESC;", (project_id,))
        else:
            cursor.execute(base_query + " ORDER BY r.created_at DESC;")
            
        rows = cursor.fetchall()
        reqs = []
        for row in rows:
            reqs.append({
                'req_id': str(row[0]),
                'req_code': row[1],
                'title': row[2],
                'description': row[3],
                'actors': row[4],
                'preconditions': row[5],
                'steps': row[6],
                'expected_results': row[7],
                'ui_elements': row[8],
                'api_endpoints': row[9],
                'status': row[10],
                'created_at': row[11].isoformat() if row[11] else None,
                'doc_id': str(row[12]) if row[12] else None,
                'doc_name': row[13] or 'ไม่ระบุเอกสาร',
                'doc_category': row[14] or 'General',
                'doc_type': row[15] or 'General'
            })
            
        cursor.close()
        conn.close()
        return jsonify({'success': True, 'requirements': reqs})
    except Exception as e:
        logger.error(f"Error fetching requirements: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/requirements/sync-from-project', methods=['POST'])
def sync_requirements_from_project():
    """
    Extracts & synchronizes structured requirements directly from the active
    documents/resources stored in the system for this project.
    """
    data = request.get_json() or {}
    project_id = data.get('project_id')
    doc_ids = data.get('doc_ids', [])
    
    if not project_id:
        return jsonify({'error': 'Missing project_id'}), 400
        
    try:
        from db_ingestion import get_db_connection
        from agent_1_ingestion import extract_requirements_from_text, init_requirements_table
        
        init_requirements_table()
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        if doc_ids and len(doc_ids) > 0:
            cursor.execute("""
                SELECT doc_id, original_filename, doc_category, doc_type, full_markdown_content
                FROM documents
                WHERE project_id = %s::uuid AND doc_id = ANY(%s::uuid[]) AND (status = 'Active' OR status IS NULL)
                ORDER BY doc_id DESC;
            """, (project_id, doc_ids))
        else:
            cursor.execute("""
                SELECT doc_id, original_filename, doc_category, doc_type, full_markdown_content
                FROM documents
                WHERE project_id = %s::uuid AND (status = 'Active' OR status IS NULL)
                ORDER BY doc_id DESC;
            """, (project_id,))
            
        doc_rows = cursor.fetchall()
        cursor.close()
        conn.close()
        
        if not doc_rows:
            return jsonify({
                'success': False, 
                'error': 'ไม่พบเอกสารหรือ Resource ในโครงการนี้ กรุณาอัปโหลดเอกสารผ่านหน้า Knowledge Base หรือสแกนเอกสารในโครงการก่อน'
            }), 404
            
        doc_messages = []
        for d in doc_rows:
            did = d[0]
            fname = d[1] or "Document"
            markdown_text = d[4] or ""
            if not markdown_text.strip():
                continue
                
            success, msg = extract_requirements_from_text(markdown_text, str(project_id), did)
            if success:
                doc_messages.append(f"{fname}: สำเร็จ")
            else:
                doc_messages.append(f"{fname}: {msg}")
                
        # Query updated requirements with source doc details
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                r.req_id, r.req_code, r.title, r.description, r.actors, 
                r.preconditions, r.steps, r.expected_results, r.ui_elements, 
                r.api_endpoints, r.status, r.created_at, r.doc_id,
                d.original_filename, d.doc_category, d.doc_type
            FROM structured_requirements r
            LEFT JOIN documents d ON r.doc_id = d.doc_id
            WHERE r.project_id = %s::uuid
            ORDER BY r.created_at DESC;
        """, (project_id,))
        rows = cursor.fetchall()
        reqs = []
        for row in rows:
            reqs.append({
                'req_id': str(row[0]),
                'req_code': row[1],
                'title': row[2],
                'description': row[3],
                'actors': row[4],
                'preconditions': row[5],
                'steps': row[6],
                'expected_results': row[7],
                'ui_elements': row[8],
                'api_endpoints': row[9],
                'status': row[10],
                'created_at': row[11].isoformat() if row[11] else None,
                'doc_id': str(row[12]) if row[12] else None,
                'doc_name': row[13] or 'ไม่ระบุเอกสาร',
                'doc_category': row[14] or 'General',
                'doc_type': row[15] or 'General'
            })
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': f'สกัดและซิงค์ Requirement จากเอกสาร {len(doc_rows)} รายการเรียบร้อยแล้ว',
            'details': doc_messages,
            'requirements': reqs,
            'docs_processed': len(doc_rows)
        })
        
    except Exception as e:
        logger.error(f"Error syncing requirements from project: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500

