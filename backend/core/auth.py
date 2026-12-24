"""Authentication (JWT, API tokens, RBAC decorators), login rate limiting, and audit logging."""
import base64
import hashlib
import hmac
import json
import logging
import os
import re
import secrets
import threading
import time
import uuid
from functools import wraps
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import jwt as pyjwt
from flask import g, has_request_context, jsonify, request

logger = logging.getLogger(__name__)

_PLACEHOLDER_SECRET_MARKERS = (
    'change_me',
    'changeme',
    'replace_me',
    'replaceme',
    'placeholder',
    'your_secret',
    'example_secret',
    'default_secret',
    'spectra_production_secret_key',
    'secret_key_here',
)

ADMIN_FORBIDDEN_MENUS = frozenset({'master_agent'})


def _is_placeholder_jwt_secret(value: str) -> bool:
    """Return True if a secret value is empty, too short, or matches a known public placeholder."""
    val = (value or '').strip()
    if len(val) < 24:
        return True
    low = val.lower()
    return any(marker in low for marker in _PLACEHOLDER_SECRET_MARKERS)


def _resolve_persistent_jwt_secret() -> str:
    """
    Resolve a strong JWT_SECRET shared across ALL Gunicorn workers and restarts.
    Priority:
      1. JWT_SECRET env var (>= 24 chars, non-placeholder)
      2. SECRET_KEY env var (>= 24 chars, non-placeholder)
      3. Persistent random secret stored with 0o600 in <repo>/uploads/.jwt_secret
         (mounted at /app/uploads in Docker so all workers share one strong key).
    Never accepts known placeholder strings or derives keys from DB credentials.
    Set SPECTRA_STRICT_JWT_SECRET=true to fail fast when no valid env secret is configured.
    """
    strict_mode = os.environ.get('SPECTRA_STRICT_JWT_SECRET', 'false').strip().lower() in (
        '1', 'true', 'yes', 'on'
    )

    env_jwt = os.environ.get('JWT_SECRET', '').strip()
    if env_jwt:
        if _is_placeholder_jwt_secret(env_jwt):
            logger.critical(
                "Rejected weak or placeholder JWT_SECRET value! "
                "Configure a unique random 32+ character JWT_SECRET in .env."
            )
            if strict_mode:
                raise RuntimeError("Refusing to start with placeholder or weak JWT_SECRET")
        else:
            return env_jwt

    env_secret = os.environ.get('SECRET_KEY', '').strip()
    if env_secret:
        if _is_placeholder_jwt_secret(env_secret):
            logger.critical(
                "Rejected weak or placeholder SECRET_KEY value! "
                "Configure a unique random 32+ character SECRET_KEY/JWT_SECRET in .env."
            )
            if strict_mode:
                raise RuntimeError("Refusing to start with placeholder or weak SECRET_KEY")
        else:
            logger.info("JWT_SECRET not set in .env; deriving shared JWT signing key from SECRET_KEY.")
            return hashlib.sha256(f"spectra-qa-jwt-v1:{env_secret}".encode('utf-8')).hexdigest()

    if strict_mode:
        raise RuntimeError(
            "SPECTRA_STRICT_JWT_SECRET is enabled, but neither JWT_SECRET nor SECRET_KEY is configured."
        )

    # Persistent shared key file inside mounted uploads volume (/app/uploads/.jwt_secret)
    try:
        override_path = os.environ.get('SPECTRA_JWT_SECRET_FILE', '').strip()
        if override_path:
            secret_file = Path(override_path)
        else:
            secret_file = Path(__file__).resolve().parent.parent.parent / 'uploads' / '.jwt_secret'
        secret_file.parent.mkdir(parents=True, exist_ok=True)
        if secret_file.exists():
            stored = secret_file.read_text(encoding='utf-8').strip()
            if len(stored) >= 32 and not _is_placeholder_jwt_secret(stored):
                return stored
        generated = secrets.token_urlsafe(48)
        try:
            fd = os.open(str(secret_file), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                f.write(generated)
            logger.warning(
                "JWT_SECRET is unset or placeholder; generated persistent random signing key at %s. "
                "Set JWT_SECRET in .env for dedicated secret management.",
                secret_file,
            )
            return generated
        except FileExistsError:
            stored = secret_file.read_text(encoding='utf-8').strip()
            if len(stored) >= 32 and not _is_placeholder_jwt_secret(stored):
                return stored
    except Exception as e:
        logger.warning(f"Could not persist auto-generated JWT secret file: {e}")

    return secrets.token_urlsafe(48)


JWT_SECRET = _resolve_persistent_jwt_secret()

_AUTH_LOCK = threading.Lock()
_REVOKED_JTIS: Dict[str, float] = {}
_USER_REVOKED_BEFORE: Dict[str, float] = {}

_LOGIN_WINDOW_SEC = 300
_MAX_FAILS_PER_ACCOUNT = 5
_MAX_FAILS_PER_IP = 15
_LOGIN_FAILS_IP: Dict[str, List[float]] = {}
_LOGIN_FAILS_ACCT: Dict[str, List[float]] = {}

_USER_SECURITY_SCHEMA_READY = False
_USER_SECURITY_SCHEMA_LOCK = threading.Lock()

DEFAULT_USER_MENUS = [
    "qa_consult", "qa_doc_creation", "qa_analysis_diagram", "qa_board",
    "qa_automate", "qa_performance", "qa_security", "qa_research",
    "master_agent", "workflow_builder"
]

DEFAULT_ADMIN_MENUS = [
    "ocr", "project_management", "kb", "skills", "qa_member",
    "exit_criteria", "api_collection", "api_usage"
]


def _get_client_ip() -> str:
    """
    Return client IP from request.remote_addr.
    Do NOT blindly trust spoofable leftmost X-Forwarded-For headers; behind Nginx,
    configure ProxyFix via SPECTRA_TRUST_PROXY_COUNT so Werkzeug resolves remote_addr safely.
    """
    return (request.remote_addr or 'unknown').strip()


def _prune_attempts(bucket: Dict[str, List[float]], key: str, now: float) -> List[float]:
    cutoff = now - _LOGIN_WINDOW_SEC
    recent = [ts for ts in bucket.get(key, []) if ts > cutoff]
    if recent:
        bucket[key] = recent
    else:
        bucket.pop(key, None)
    return recent


def _check_login_rate_limit(client_ip: str, acct_key: str):
    """Returns retry_after seconds (>0) if rate-limited, else 0."""
    now = time.time()
    with _AUTH_LOCK:
        ip_fails = _prune_attempts(_LOGIN_FAILS_IP, client_ip, now)
        acct_fails = _prune_attempts(_LOGIN_FAILS_ACCT, acct_key, now) if acct_key else []
        retry_after = 0
        if len(ip_fails) >= _MAX_FAILS_PER_IP:
            retry_after = max(retry_after, int(_LOGIN_WINDOW_SEC - (now - ip_fails[0])) + 1)
        if acct_key and len(acct_fails) >= _MAX_FAILS_PER_ACCOUNT:
            retry_after = max(retry_after, int(_LOGIN_WINDOW_SEC - (now - acct_fails[0])) + 1)
        return max(0, retry_after)


def _record_login_failure(client_ip: str, acct_key: str):
    now = time.time()
    with _AUTH_LOCK:
        _prune_attempts(_LOGIN_FAILS_IP, client_ip, now)
        _LOGIN_FAILS_IP.setdefault(client_ip, []).append(now)
        if acct_key:
            _prune_attempts(_LOGIN_FAILS_ACCT, acct_key, now)
            _LOGIN_FAILS_ACCT.setdefault(acct_key, []).append(now)


def _clear_login_failures(acct_key: str):
    if not acct_key:
        return
    with _AUTH_LOCK:
        _LOGIN_FAILS_ACCT.pop(acct_key, None)


def revoke_token_jti(jti: str, exp_ts: float):
    """Revoke a JWT JTI in memory AND persist it to Auth DB so all Gunicorn workers enforce logout."""
    if not jti:
        return
    now = time.time()
    exp_val = float(exp_ts or (now + 43200))
    with _AUTH_LOCK:
        expired = [k for k, v in _REVOKED_JTIS.items() if v < now]
        for k in expired:
            _REVOKED_JTIS.pop(k, None)
        _REVOKED_JTIS[jti] = exp_val

    conn = None
    cur = None
    try:
        from db_ingestion import get_auth_db_connection
        conn = get_auth_db_connection()
        ensure_user_security_schema(conn)
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO revoked_jwt_tokens (jti, expires_at)
            VALUES (%s, %s)
            ON CONFLICT (jti) DO UPDATE SET expires_at = GREATEST(revoked_jwt_tokens.expires_at, EXCLUDED.expires_at);
            """,
            (str(jti), exp_val),
        )
        cur.execute("DELETE FROM revoked_jwt_tokens WHERE expires_at < %s;", (now,))
        conn.commit()
    except Exception as e:
        logger.warning(f"Could not persist revoked JTI across workers: {e}")
        if conn:
            try:
                conn.rollback()
            except Exception:
                pass
    finally:
        if cur:
            try:
                cur.close()
            except Exception:
                pass
        if conn:
            try:
                conn.close()
            except Exception:
                pass


def ensure_user_security_schema(conn=None):
    """Idempotently ensure security columns, revocation tables & user_api_tokens exist, and hydrate revocations."""
    global _USER_SECURITY_SCHEMA_READY
    if _USER_SECURITY_SCHEMA_READY:
        return
    with _USER_SECURITY_SCHEMA_LOCK:
        if _USER_SECURITY_SCHEMA_READY:
            return
        own_conn = False
        cur = None
        try:
            if conn is None:
                from db_ingestion import get_auth_db_connection
                conn = get_auth_db_connection()
                own_conn = True
            cur = conn.cursor()
            cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS must_change_password BOOLEAN DEFAULT FALSE;")
            cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS token_revoked_after DOUBLE PRECISION DEFAULT 0;")
            cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS monthly_token_quota BIGINT DEFAULT 0;")
            cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS trello_username TEXT DEFAULT '';")
            cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS github_username TEXT DEFAULT '';")
            cur.execute("""
                CREATE TABLE IF NOT EXISTS user_api_tokens (
                    token_id SERIAL PRIMARY KEY,
                    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                    name TEXT NOT NULL,
                    token_prefix TEXT NOT NULL,
                    token_hash TEXT NOT NULL UNIQUE,
                    scopes TEXT DEFAULT 'extension,mcp',
                    created_by TEXT DEFAULT '',
                    last_used_at TIMESTAMP,
                    revoked_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT NOW()
                );
            """)
            cur.execute("CREATE INDEX IF NOT EXISTS idx_user_api_tokens_user_id ON user_api_tokens(user_id);")
            cur.execute("""
                CREATE TABLE IF NOT EXISTS revoked_jwt_tokens (
                    jti TEXT PRIMARY KEY,
                    expires_at DOUBLE PRECISION NOT NULL,
                    created_at TIMESTAMP DEFAULT NOW()
                );
            """)
            cur.execute("CREATE INDEX IF NOT EXISTS idx_revoked_jwt_tokens_exp ON revoked_jwt_tokens(expires_at);")
            cur.execute("""
                CREATE TABLE IF NOT EXISTS user_audit_logs (
                    audit_id SERIAL PRIMARY KEY,
                    target_user_id INTEGER,
                    target_username TEXT DEFAULT '',
                    actor_username TEXT DEFAULT '',
                    action TEXT NOT NULL,
                    details TEXT DEFAULT '',
                    ip_address TEXT DEFAULT '',
                    user_agent TEXT DEFAULT '',
                    created_at TIMESTAMP DEFAULT NOW()
                );
            """)
            cur.execute("CREATE INDEX IF NOT EXISTS idx_user_audit_logs_target ON user_audit_logs(target_user_id, created_at DESC);")
            cur.execute("""
                CREATE TABLE IF NOT EXISTS permission_templates (
                    template_id SERIAL PRIMARY KEY,
                    name TEXT NOT NULL UNIQUE,
                    description TEXT DEFAULT '',
                    target_role TEXT DEFAULT 'user',
                    allowed_menus TEXT NOT NULL DEFAULT '[]',
                    allowed_projects TEXT NOT NULL DEFAULT '["all"]',
                    created_by TEXT DEFAULT '',
                    created_at TIMESTAMP DEFAULT NOW()
                );
            """)
            cur.execute("SELECT user_id, token_revoked_after FROM users WHERE COALESCE(token_revoked_after, 0) > 0;")
            rows = cur.fetchall()
            now_ts = time.time()
            cur.execute("SELECT jti, expires_at FROM revoked_jwt_tokens WHERE expires_at > %s;", (now_ts,))
            revoked_rows = cur.fetchall()
            with _AUTH_LOCK:
                for uid, ts in rows:
                    if ts:
                        prev = _USER_REVOKED_BEFORE.get(str(uid), 0)
                        _USER_REVOKED_BEFORE[str(uid)] = max(prev, float(ts))
                for jti_val, exp_val in revoked_rows:
                    if jti_val:
                        _REVOKED_JTIS[str(jti_val)] = float(exp_val or (now_ts + 43200))
            conn.commit()
            _USER_SECURITY_SCHEMA_READY = True
        except Exception as e:
            logger.warning(f"Could not ensure user security schema: {e}")
            try:
                if conn:
                    conn.rollback()
            except Exception:
                pass
        finally:
            if cur:
                try:
                    cur.close()
                except Exception:
                    pass
            if own_conn and conn:
                try:
                    conn.close()
                except Exception:
                    pass


def record_user_audit(target_user_id, target_username, action, details='', actor_username=None):
    """Best-effort audit trail recorder for QA Member governance & login visibility."""
    conn = None
    cur = None
    try:
        from db_ingestion import get_auth_db_connection
        ip_addr = ''
        ua = ''
        try:
            ip_addr = _get_client_ip()
            ua = (request.headers.get('User-Agent') or '')[:240]
            if actor_username is None:
                actor_username = get_request_user() or ''
        except Exception:
            pass
        conn = get_auth_db_connection()
        ensure_user_security_schema(conn)
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO user_audit_logs (target_user_id, target_username, actor_username, action, details, ip_address, user_agent)
            VALUES (%s, %s, %s, %s, %s, %s, %s);
        """, (
            int(target_user_id) if target_user_id is not None else None,
            str(target_username or '')[:120],
            str(actor_username or 'system')[:120],
            str(action or 'EVENT')[:64],
            str(details or '')[:500],
            ip_addr[:64],
            ua
        ))
        conn.commit()
    except Exception as e:
        logger.warning(f"Audit log write skipped ({action}): {e}")
        if conn:
            try:
                conn.rollback()
            except Exception:
                pass
    finally:
        if cur:
            try:
                cur.close()
            except Exception:
                pass
        if conn:
            try:
                conn.close()
            except Exception:
                pass


def _fetch_monthly_token_usage_map():
    """Returns dict {lower_username: {'tokens': int, 'cost_usd': float, 'requests': int}} for current month."""
    usage_map = {}
    conn = None
    cur = None
    try:
        from db_ingestion import get_ocr_db_connection
        conn = get_ocr_db_connection()
        cur = conn.cursor()
        cur.execute("ALTER TABLE api_usage_logs ADD COLUMN IF NOT EXISTS username VARCHAR(120);")
        conn.commit()
        cur.execute("""
            SELECT LOWER(TRIM(username)) AS uname,
                   COALESCE(SUM(total_tokens), 0) AS total_tok,
                   COALESCE(SUM(estimated_cost_usd), 0) AS total_cost,
                   COUNT(*) AS req_count
            FROM api_usage_logs
            WHERE username IS NOT NULL AND TRIM(username) <> ''
              AND created_at >= date_trunc('month', CURRENT_TIMESTAMP)
            GROUP BY LOWER(TRIM(username));
        """)
        for row in cur.fetchall():
            if row[0]:
                usage_map[row[0]] = {
                    'tokens': int(row[1] or 0),
                    'cost_usd': float(row[2] or 0.0),
                    'requests': int(row[3] or 0)
                }
    except Exception as e:
        logger.warning(f"Could not aggregate monthly token usage by user: {e}")
        if conn:
            try:
                conn.rollback()
            except Exception:
                pass
    finally:
        if cur:
            try:
                cur.close()
            except Exception:
                pass
        if conn:
            try:
                conn.close()
            except Exception:
                pass
    return usage_map


def _attach_request_username():
    """Populate flask.g.current_username using the request-cached auth payload."""
    try:
        g.current_username = None
        if request.headers.get('Authorization') or request.headers.get('X-API-Key'):
            g.current_username = get_request_user()
    except Exception:
        pass


def revoke_user_sessions(user_id: Any):
    now_ts = time.time()
    with _AUTH_LOCK:
        _USER_REVOKED_BEFORE[str(user_id)] = now_ts
    conn = None
    cur = None
    try:
        from db_ingestion import get_auth_db_connection
        conn = get_auth_db_connection()
        ensure_user_security_schema(conn)
        cur = conn.cursor()
        cur.execute("UPDATE users SET token_revoked_after = %s WHERE user_id = %s;", (now_ts, int(user_id)))
        conn.commit()
    except Exception as e:
        logger.warning(f"Could not persist session revocation for user {user_id}: {e}")
        if conn:
            try:
                conn.rollback()
            except Exception:
                pass
    finally:
        if cur:
            try:
                cur.close()
            except Exception:
                pass
        if conn:
            try:
                conn.close()
            except Exception:
                pass


def sanitize_allowed_menus_for_role(menus: Any, role: Optional[str]) -> List[str]:
    """Return a fresh list of allowed menu keys, enforcing strict Admin separation from master_agent."""
    if not isinstance(menus, list):
        return []
    cleaned = [str(m).strip() for m in menus if str(m).strip()]
    if str(role or '').strip().lower() == 'admin':
        cleaned = [m for m in cleaned if m.lower() not in ADMIN_FORBIDDEN_MENUS]
    return cleaned


def parse_permissions_json(val, default_val, *, role: Optional[str] = None) -> List[str]:
    """Parse JSON or list permission claim, always returning a fresh list copy (never mutating defaults)."""
    result: List[str]
    if val is None or val == "":
        result = list(default_val)
    elif isinstance(val, list):
        result = list(val)
    else:
        try:
            parsed = json.loads(val)
            result = list(parsed) if isinstance(parsed, list) else list(default_val)
        except Exception:
            result = list(default_val)

    if str(role or '').strip().lower() == 'admin':
        result = [m for m in result if str(m).strip().lower() not in ADMIN_FORBIDDEN_MENUS]
    return result


def decode_api_token(raw_token: str):
    """Verify a personal API key (sqa_...) against user_api_tokens table."""
    if not raw_token or not raw_token.startswith('sqa_'):
        return None
    token_hash = hashlib.sha256(raw_token.encode('utf-8')).hexdigest()
    conn = None
    cur = None
    try:
        from db_ingestion import get_auth_db_connection
        conn = get_auth_db_connection()
        ensure_user_security_schema(conn)
        cur = conn.cursor()
        cur.execute("""
            SELECT t.token_id, u.user_id, u.username, u.role, u.is_active,
                   u.allowed_menus, u.allowed_projects, t.scopes,
                   COALESCE(u.must_change_password, FALSE)
            FROM user_api_tokens t
            JOIN users u ON u.user_id = t.user_id
            WHERE t.token_hash = %s AND t.revoked_at IS NULL
            LIMIT 1;
        """, (token_hash,))
        row = cur.fetchone()
        if not row or not row[4]:
            return None
        token_id, uid, uname, urole, _, u_menus, u_projects, scopes, must_chg = row
        # Best-effort last_used_at update; lock contention must never cause false 401
        try:
            cur.execute("UPDATE user_api_tokens SET last_used_at = NOW() WHERE token_id = %s;", (token_id,))
            conn.commit()
        except Exception as upd_err:
            logger.debug(f"Skipping api_token last_used_at update due to DB contention: {upd_err}")
            try:
                conn.rollback()
            except Exception:
                pass
        role_val = urole or 'user'
        default_menus = DEFAULT_ADMIN_MENUS if role_val == 'admin' else DEFAULT_USER_MENUS
        return {
            'user_id': str(uid),
            'user': uname,
            'role': role_val,
            'allowed_menus': parse_permissions_json(u_menus, default_menus, role=role_val),
            'allowed_projects': parse_permissions_json(u_projects, ['all']),
            'must_change_password': bool(must_chg),
            'auth_type': 'api_token',
            'token_id': token_id,
            'scopes': scopes or 'extension,mcp'
        }
    except Exception as e:
        logger.warning(f"API token verification failed: {e}")
        if conn:
            try:
                conn.rollback()
            except Exception:
                pass
        return None
    finally:
        if cur:
            try:
                cur.close()
            except Exception:
                pass
        if conn:
            try:
                conn.close()
            except Exception:
                pass


def clear_request_auth_cache():
    """Clear the per-request cached auth payload on flask.g."""
    if has_request_context():
        for attr in ('_spectra_auth_cache',):
            if hasattr(g, attr):
                delattr(g, attr)


def resolve_request_auth():
    """
    Resolve authenticated user payload from Bearer JWT, Bearer sqa_ token, or X-API-Key header.
    Caches the verified payload on flask.g for the lifetime of the request (keyed by auth headers)
    to avoid redundant DB queries across before_request hooks, decorators, and handlers.
    """
    try:
        auth_header = request.headers.get('Authorization') or ''
        api_key = (request.headers.get('X-API-Key') or '').strip()
        auth_sig = (auth_header, api_key)

        if has_request_context():
            cached = getattr(g, '_spectra_auth_cache', None)
            if cached is not None and cached[0] == auth_sig:
                return cached[1]

        payload = None
        if api_key.startswith('sqa_'):
            payload = decode_api_token(api_key)
        elif auth_header.startswith('Bearer '):
            token = auth_header.split(' ', 1)[1].strip()
            if token.startswith('sqa_'):
                payload = decode_api_token(token)
            else:
                payload = decode_jwt(token)

        if has_request_context():
            g._spectra_auth_cache = (auth_sig, payload)
        return payload
    except Exception:
        return None


def _validate_password_policy(password: str):
    if not isinstance(password, str) or len(password) < 8:
        return 'รหัสผ่านต้องมีความยาวอย่างน้อย 8 ตัวอักษร (Password must be at least 8 characters)'
    if len(password.encode('utf-8')) > 72:
        return 'รหัสผ่านต้องมีความยาวไม่เกิน 72 ตัวอักษร (Password exceeds maximum length of 72 bytes)'
    return None


def encode_jwt(payload):
    now = time.time()
    claims = dict(payload)
    claims.setdefault('iat', now)
    claims.setdefault('jti', uuid.uuid4().hex)
    if str(claims.get('role') or '').strip().lower() == 'admin' and 'allowed_menus' in claims:
        claims['allowed_menus'] = sanitize_allowed_menus_for_role(claims.get('allowed_menus'), 'admin')
    return pyjwt.encode(claims, JWT_SECRET, algorithm='HS256')


def _verify_jwt_revocation_in_db(jti: Optional[str], uid: str, iat: float, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Cross-worker revocation & live account state check against Auth PostgreSQL DB.
    Ensures logouts (revoked_jwt_tokens), force-logouts (token_revoked_after),
    account deactivation (is_active=false), and menu/project revocations apply
    consistently across all Gunicorn workers.
    """
    if os.environ.get('SPECTRA_SKIP_DB_AUTH_CHECK', 'false').strip().lower() in ('1', 'true', 'yes', 'on'):
        return payload

    strict_db = os.environ.get('SPECTRA_STRICT_DB_REVOCATION', 'false').strip().lower() in (
        '1', 'true', 'yes', 'on'
    )
    conn = None
    cur = None
    try:
        from db_ingestion import get_auth_db_connection
        conn = get_auth_db_connection()
        ensure_user_security_schema(conn)
        cur = conn.cursor()

        if jti:
            cur.execute("SELECT expires_at FROM revoked_jwt_tokens WHERE jti = %s LIMIT 1;", (str(jti),))
            rev_row = cur.fetchone()
            if rev_row is not None:
                with _AUTH_LOCK:
                    _REVOKED_JTIS[str(jti)] = float(rev_row[0] or (time.time() + 43200))
                return None

        if uid and str(uid).isdigit():
            cur.execute(
                """
                SELECT is_active, role, allowed_menus, allowed_projects,
                       COALESCE(token_revoked_after, 0), COALESCE(must_change_password, FALSE)
                FROM users
                WHERE user_id = %s
                LIMIT 1;
                """,
                (int(uid),),
            )
            u_row = cur.fetchone()
            if not u_row:
                return None
            is_active, db_role, db_menus, db_projects, revoked_after, must_chg = u_row
            if not is_active:
                return None
            revoked_ts = float(revoked_after or 0)
            if revoked_ts > 0:
                with _AUTH_LOCK:
                    prev = _USER_REVOKED_BEFORE.get(str(uid), 0)
                    _USER_REVOKED_BEFORE[str(uid)] = max(prev, revoked_ts)
                if iat <= revoked_ts:
                    return None
            role_val = db_role or payload.get('role') or 'user'
            default_menus = DEFAULT_ADMIN_MENUS if role_val == 'admin' else DEFAULT_USER_MENUS
            refreshed = dict(payload)
            refreshed['role'] = role_val
            refreshed['allowed_menus'] = parse_permissions_json(db_menus, default_menus, role=role_val)
            refreshed['allowed_projects'] = parse_permissions_json(db_projects, ['all'])
            refreshed['must_change_password'] = bool(must_chg)
            return refreshed

        return payload
    except Exception as e:
        logger.debug(f"Cross-worker DB auth verification unavailable: {e}")
        if conn:
            try:
                conn.rollback()
            except Exception:
                pass
        if strict_db:
            return None
        return payload
    finally:
        if cur:
            try:
                cur.close()
            except Exception:
                pass
        if conn:
            try:
                conn.close()
            except Exception:
                pass


def decode_jwt(token):
    try:
        payload = pyjwt.decode(
            token,
            JWT_SECRET,
            algorithms=['HS256'],
            leeway=2,
            options={'require': ['exp']}
        )
        jti = payload.get('jti')
        uid = str(payload.get('user_id', '') or '')
        iat = float(payload.get('iat', 0) or 0)
        with _AUTH_LOCK:
            if jti and jti in _REVOKED_JTIS:
                return None
            revoked_before = _USER_REVOKED_BEFORE.get(uid)
            if revoked_before and iat <= revoked_before:
                return None

        verified = _verify_jwt_revocation_in_db(jti, uid, iat, payload)
        if verified is None:
            return None

        if str(verified.get('role') or '').strip().lower() == 'admin' and 'allowed_menus' in verified:
            verified = dict(verified)
            verified['allowed_menus'] = sanitize_allowed_menus_for_role(verified.get('allowed_menus'), 'admin')
        return verified
    except Exception:
        return None


def is_valid_uuid(value: Any) -> bool:
    """Return True if value is a strictly formatted UUID string."""
    if not isinstance(value, str):
        return False
    val = value.strip()
    if not val:
        return False
    try:
        parsed = uuid.UUID(val)
        return str(parsed) == val.lower()
    except Exception:
        return False


def _auth_401_response():
    auth_header = request.headers.get('Authorization')
    api_key = request.headers.get('X-API-Key')
    if not auth_header and not api_key:
        return jsonify({'error': 'Unauthorized, please login'}), 401
    return jsonify({'error': 'Invalid or expired token'}), 401


def has_menu_access(
    payload: Optional[Dict[str, Any]],
    *menu_keys: str,
    required_scopes: Optional[Iterable[str]] = None,
    allow_must_change_password: bool = False,
) -> Tuple[bool, str, Optional[str]]:
    """
    Evaluate menu RBAC, strict Admin separation from master_agent, API token scopes,
    and must_change_password enforcement.
    Returns (allowed: bool, error_message: str, error_code: Optional[str]).
    """
    if not payload or not isinstance(payload, dict):
        return False, 'Unauthorized, please login', 'UNAUTHORIZED'

    if not allow_must_change_password and bool(payload.get('must_change_password')):
        return (
            False,
            'Forbidden: Password change required before accessing this resource',
            'PASSWORD_CHANGE_REQUIRED',
        )

    req_menus = [str(m).strip() for m in menu_keys if str(m).strip()]
    role = str(payload.get('role') or '').strip().lower()

    # Strict Admin Separation: Admin role MUST NEVER access master_agent endpoints
    if role == 'admin' and req_menus and all(m.lower() in ADMIN_FORBIDDEN_MENUS for m in req_menus):
        return False, 'Forbidden: Admin role cannot access Master Agent', 'ADMIN_MASTER_AGENT_FORBIDDEN'

    # Enforce API token scopes for sqa_* personal API keys
    if payload.get('auth_type') == 'api_token':
        token_scopes = {
            s.strip().lower()
            for s in str(payload.get('scopes') or '').split(',')
            if s.strip()
        }
        wildcard_scopes = {'*', 'all', 'full'}
        if not (token_scopes & wildcard_scopes):
            if required_scopes is not None:
                allowed_scopes = {str(s).strip().lower() for s in required_scopes if str(s).strip()}
            else:
                allowed_scopes = {m.lower() for m in req_menus} | {'mcp', 'api'}
            if not (token_scopes & allowed_scopes):
                return (
                    False,
                    'Forbidden: API token scope does not permit access to this resource',
                    'INSUFFICIENT_TOKEN_SCOPE',
                )

    if not req_menus:
        return True, '', None

    raw_menus = payload.get('allowed_menus')
    if not isinstance(raw_menus, list):
        return False, 'Forbidden: Menu permission required', 'MENU_FORBIDDEN'

    effective_menus = sanitize_allowed_menus_for_role(raw_menus, role)
    if not effective_menus:
        return False, 'Forbidden: No menu permissions granted', 'MENU_FORBIDDEN'

    effective_lower = {m.lower() for m in effective_menus}
    if any(m.lower() in effective_lower for m in req_menus):
        return True, '', None

    return False, f"Forbidden: Missing required menu permission ({', '.join(req_menus)})", 'MENU_FORBIDDEN'


def get_authorized_project_ids(payload: Optional[Dict[str, Any]]) -> Optional[List[str]]:
    """
    Return None if payload grants access to all projects ('all'),
    or a list of authorized project IDs/codes (empty list = fail-closed, 0 projects).
    """
    if not payload or not isinstance(payload, dict):
        return []
    allowed_projects = payload.get('allowed_projects')
    if not isinstance(allowed_projects, list):
        return []
    cleaned = [str(p).strip() for p in allowed_projects if str(p).strip()]
    if any(p.lower() == 'all' for p in cleaned):
        return None
    return cleaned


def has_project_access(payload: Optional[Dict[str, Any]], project_id: Optional[str]) -> bool:
    """Fail-closed project access verification against payload['allowed_projects']."""
    if not payload or not isinstance(payload, dict):
        return False
    if not project_id or not str(project_id).strip():
        return False
    auth_projects = get_authorized_project_ids(payload)
    if auth_projects is None:
        return True
    if not auth_projects:
        return False
    target = str(project_id).strip().lower()
    return any(p.lower() == target for p in auth_projects)


def check_project_access(
    project_id: Optional[str],
    *,
    required: bool = False,
    validate_uuid: bool = False,
    payload: Optional[Dict[str, Any]] = None,
):
    """
    Imperative project authorization helper for routes.
    Returns None when authorized, or a Flask (response, status_code) tuple when blocked.
    """
    if payload is None:
        payload = resolve_request_auth()
    if not payload:
        return _auth_401_response()

    pid = str(project_id).strip() if project_id is not None else ''
    if not pid:
        if required:
            return jsonify({'error': 'Missing project_id'}), 400
        return None

    if validate_uuid and not is_valid_uuid(pid):
        return jsonify({'error': 'Invalid project_id format (UUID required)'}), 400

    if not has_project_access(payload, pid):
        return jsonify({'error': 'Forbidden: You do not have access to this project'}), 403

    return None


def menu_required(
    *menu_keys: str,
    required_scopes: Optional[Iterable[str]] = None,
    allow_must_change_password: bool = False,
):
    """
    Enforce authentication, menu RBAC, strict Admin separation on master_agent,
    API token scopes, and must_change_password on a Flask route.
    """
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if request.method == 'OPTIONS':
                return f(*args, **kwargs)
            payload = resolve_request_auth()
            if not payload:
                return _auth_401_response()
            allowed, err_msg, err_code = has_menu_access(
                payload,
                *menu_keys,
                required_scopes=required_scopes,
                allow_must_change_password=allow_must_change_password,
            )
            if not allowed:
                body = {'error': err_msg}
                if err_code:
                    body['code'] = err_code
                return jsonify(body), 403
            return f(*args, **kwargs)
        return decorated
    return decorator


def project_access_required(
    param_name: str = 'project_id',
    *,
    required: bool = False,
    validate_uuid: bool = False,
):
    """
    Enforce project_id access against payload['allowed_projects'].
    Extracts param_name from URL path kwargs, query args, or JSON body (if dict).
    """
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if request.method == 'OPTIONS':
                return f(*args, **kwargs)
            payload = resolve_request_auth()
            if not payload:
                return _auth_401_response()

            project_id = kwargs.get(param_name)
            if project_id is None:
                project_id = request.args.get(param_name)
            if project_id is None and request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
                body = request.get_json(silent=True)
                if isinstance(body, dict):
                    project_id = body.get(param_name)

            err_resp = check_project_access(
                project_id,
                required=required,
                validate_uuid=validate_uuid,
                payload=payload,
            )
            if err_resp is not None:
                return err_resp
            return f(*args, **kwargs)
        return decorated
    return decorator


def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if request.method == 'OPTIONS':
            return f(*args, **kwargs)
        payload = resolve_request_auth()
        if not payload:
            return _auth_401_response()
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if request.method == 'OPTIONS':
            return f(*args, **kwargs)
        payload = resolve_request_auth()
        if not payload:
            return _auth_401_response()
        if payload.get('role') != 'admin':
            return jsonify({'error': 'Forbidden: Admin privileges required'}), 403
        return f(*args, **kwargs)
    return decorated


def get_request_user():
    """Extract authenticated username strictly from verified Bearer JWT or API Token."""
    payload = resolve_request_auth()
    if payload and payload.get('user'):
        return payload.get('user')
    return None


def get_request_user_payload():
    """Extract full decoded JWT or API Token payload from request headers."""
    return resolve_request_auth()


_PUBLIC_API_EXACT_PATHS = {
    '/api/login',
    '/api/auth/login',
    '/api/register',
    '/api/auth/register',
    '/api/logout',
    '/api/auth/logout',
    '/api/health',
    '/api/version',
    '/api/status',
    '/api/auth/forgot-password',
    '/api/auth/reset-password',
    # Checks the API key itself, so that a refusal also carries exit_code=1 for the pipeline
    '/api/qa/security/ci/gate',
}

_PUBLIC_API_PREFIXES = (
    '/api/extension/',
    '/api/webhooks/',
)

# Read-only GET endpoints intentionally accessible to Chrome Extension / healthchecks
# (mutating POST/PUT/DELETE on these paths still require authentication)
_PUBLIC_API_GET_PATHS = {
    '/api/projects',
    '/api/dictionary/stats',
}


def enforce_global_api_auth():
    """
    Global /api/* authentication guard.
    Blocks unauthenticated mutating/private API requests with HTTP 401 while
    preserving explicit public auth, health, extension, webhook, and CI endpoints.
    Set SPECTRA_ENFORCE_API_AUTH=false in .env to disable for local debug scripts.
    """
    if request.method == 'OPTIONS':
        return None
    if os.environ.get('SPECTRA_ENFORCE_API_AUTH', 'true').strip().lower() in ('0', 'false', 'no', 'off'):
        return None

    path = request.path or ''
    if not path.startswith('/api/'):
        return None
    if path in _PUBLIC_API_EXACT_PATHS or any(path.startswith(p) for p in _PUBLIC_API_PREFIXES):
        return None
    if request.method == 'GET' and path in _PUBLIC_API_GET_PATHS:
        return None

    payload = resolve_request_auth()
    if not payload:
        return _auth_401_response()
    return None


