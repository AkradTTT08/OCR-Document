"""Per-project permission for QA Consult data (scans, groups, reports, page images, exit criteria).

Builds on core.auth: a user sees only the projects in `allowed_projects`. Admins (which includes the
MCP server's internal token, role=admin) and users allowed 'all' see everything. Data that belongs to
no project is for those full-access users only. Every helper fails closed when there is no login.
"""
import re

from flask import jsonify

from core.auth import _auth_401_response, get_authorized_project_ids, resolve_request_auth

_REPORT_TX_RE = re.compile(r'_(\d+)\.xlsx$', re.I)
# Saved without a transaction id: the name carries a random id that only its creator was given.
_REPORT_RANDOM_RE = re.compile(r'^QA_Report_.*_[0-9a-f]{8}\.xlsx$', re.I)


def project_keys_for(payload):
    """None = every project; otherwise the lower-cased project ids/codes this login may use."""
    if not payload:
        return []
    if str(payload.get('role') or '').strip().lower() == 'admin':
        return None
    ids = get_authorized_project_ids(payload)
    return None if ids is None else [i.lower() for i in ids]


def keys_allow(keys, project_id, project_code=None) -> bool:
    """Whether project_keys_for()'s answer covers this project. Data of no project needs keys=None."""
    if keys is None:
        return True
    return any(v and str(v).strip().lower() in keys for v in (project_id, project_code))


def allowed_project_keys():
    """project_keys_for() of the web request being served."""
    return project_keys_for(resolve_request_auth())


def can_access(project_id, project_code=None) -> bool:
    return keys_allow(allowed_project_keys(), project_id, project_code)


def forbidden():
    if not resolve_request_auth():
        return _auth_401_response()
    msg = 'คุณไม่มีสิทธิ์เข้าถึงโปรเจกต์นี้'
    return jsonify({'success': False, 'error': msg, 'message': msg, 'code': 'PROJECT_FORBIDDEN'}), 403


def authorize_project(raw_project_id):
    """Check a project named by the client (id or code). Returns (project_id, error_response).

    For a limited user the project must exist and be allowed, and its real UUID is returned, so later
    lookups cannot fall back to another project by name. Full-access users keep the value they sent.
    """
    if not resolve_request_auth():
        return None, _auth_401_response()
    if allowed_project_keys() is None:
        return raw_project_id, None
    raw = str(raw_project_id or '').strip()
    if not raw or raw.lower() in ('none', 'null', 'undefined'):
        msg = 'กรุณาเลือกโปรเจกต์'
        return None, (jsonify({'success': False, 'error': msg, 'message': msg, 'code': 'PROJECT_REQUIRED'}), 400)
    from db_ingestion import get_db_connection
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT project_id, project_code FROM projects
            WHERE LOWER(project_id::text) = LOWER(%s) OR LOWER(project_code) = LOWER(%s)
            ORDER BY (LOWER(project_id::text) = LOWER(%s)) DESC LIMIT 1
        """, (raw, raw, raw))
        row = cur.fetchone()
        cur.close()
    finally:
        conn.close()
    if not row or not can_access(row[0], row[1]):
        return None, forbidden()
    return str(row[0]), None


def api_collection_error(collection_id):
    """None when the caller may use this API collection, else an error response (404 when it is gone)."""
    if not resolve_request_auth():
        return _auth_401_response()
    if allowed_project_keys() is None:
        return None
    from db_ingestion import get_db_connection
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT c.project_id, p.project_code
            FROM project_api_collections c LEFT JOIN projects p ON c.project_id = p.project_id
            WHERE c.id::text = LOWER(%s) LIMIT 1
        """, (str(collection_id),))
        row = cur.fetchone()
        cur.close()
    finally:
        conn.close()
    if not row:
        return jsonify({'success': False, 'error': 'Collection not found'}), 404
    return None if can_access(row[0], row[1]) else forbidden()


def transaction_error(transaction_id):
    """None when the caller may use this saved scan, else an error response (404 when it is gone)."""
    if not resolve_request_auth():
        return _auth_401_response()
    from db_ingestion import get_db_connection
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT t.project_id, p.project_code
            FROM qa_transactions t LEFT JOIN projects p ON t.project_id = p.project_id
            WHERE t.id::text = %s LIMIT 1
        """, (str(transaction_id),))
        row = cur.fetchone()
        cur.close()
    finally:
        conn.close()
    if not row:
        return jsonify({'success': False, 'error': 'ไม่พบประวัติการตรวจนี้'}), 404
    return None if can_access(row[0], row[1]) else forbidden()


def report_transaction_id(name):
    """The scan id in QA_Report_<document>_<id>.xlsx, or None."""
    m = _REPORT_TX_RE.search(str(name or ''))
    return m.group(1) if m else None


def report_error(name):
    """None when the caller may download this Excel report, else an error response."""
    if not resolve_request_auth():
        return _auth_401_response()
    if allowed_project_keys() is None:
        return None
    tid = report_transaction_id(name)
    if tid:
        return transaction_error(tid)
    return None if _REPORT_RANDOM_RE.match(str(name or '')) else forbidden()
