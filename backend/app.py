"""Spectra QA Backend — Modular Flask Application Entrypoint."""
import logging
import os
import re as _re
import sys
from pathlib import Path

# Ensure backend and project root are on sys.path before local imports
_backend_dir = os.path.dirname(os.path.abspath(__file__))
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)
_parent_dir = str(Path(__file__).resolve().parent.parent)
if _parent_dir not in sys.path:
    sys.path.append(_parent_dir)

# Load environment variables & configure logging first
from core.config import (  # noqa: E402
    AVATARS_FOLDER,
    BASE_DIR,
    CACHE_FOLDER,
    FRONTEND_FOLDER,
    KB_IMAGES_FOLDER,
    MAX_CONTENT_LENGTH,
    SVELTE_DIST,
    UPLOAD_FOLDER,
    WIREFRAMES_FOLDER,
    _auto_init_tables,
)
import gemini_utils  # noqa: E402,F401  installs the cheap-model guard on the Gemini SDK

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
)
logger = logging.getLogger(__name__)

from flask import Flask, request  # noqa: E402
from flask_cors import CORS  # noqa: E402
from werkzeug.middleware.proxy_fix import ProxyFix  # noqa: E402

from core.auth import _attach_request_username, enforce_global_api_auth  # noqa: E402
from dictionary_manager import get_dictionary_stats  # noqa: E402
from ocr_engine import VERSION  # noqa: E402
from routes import register_blueprints  # noqa: E402

# Re-export symbols imported externally (e.g. mcp_server.py)
from routes.exit_criteria import evaluate_document_exit_criteria  # noqa: E402, F401


# JSON string values that are a bare ISO timestamp (no zone) -> treated as UTC, sent as Thai time.
_NAIVE_ISO_TS_RE = _re.compile(rb'"(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})(\.\d{1,6})?"')


def _to_bangkok_iso(match):
    from datetime import datetime, timedelta
    try:
        utc = datetime.strptime((match.group(1) + b"T" + match.group(2)).decode(), "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return match.group(0)
    local = utc + timedelta(hours=7)
    frac = (match.group(3) or b"").decode()
    return f'"{local.strftime("%Y-%m-%dT%H:%M:%S")}{frac}+07:00"'.encode()


def create_app() -> Flask:
    """Application factory configuring CORS, security headers, hooks, and all domain blueprints."""
    flask_app = Flask(__name__)

    _env_origins = [o.strip() for o in os.environ.get('ALLOWED_ORIGINS', '').split(',') if o.strip()]
    _allowed_origins = _env_origins + [
        'http://localhost:5173',
        'http://127.0.0.1:5173',
        'http://localhost:5000',
        'http://127.0.0.1:5000',
        _re.compile(r'^chrome-extension://[a-z]{32}$'),
    ]
    CORS(
        flask_app,
        origins=_allowed_origins,
        supports_credentials=False,
        expose_headers=['X-TTS-Engine', 'X-TTS-Voice', 'X-TTS-Cache'],
    )

    try:
        _trust_proxy_count = max(0, int(os.environ.get('SPECTRA_TRUST_PROXY_COUNT', '0') or '0'))
    except ValueError:
        _trust_proxy_count = 0
    if _trust_proxy_count > 0:
        flask_app.wsgi_app = ProxyFix(
            flask_app.wsgi_app,
            x_for=_trust_proxy_count,
            x_proto=_trust_proxy_count,
            x_host=_trust_proxy_count,
        )

    flask_app.config['UPLOAD_FOLDER'] = str(UPLOAD_FOLDER)
    flask_app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

    @flask_app.before_request
    def _before_request_attach_user():
        auth_block = enforce_global_api_auth()
        if auth_block is not None:
            return auth_block
        return _attach_request_username()

    @flask_app.after_request
    def localize_json_timestamps(response):
        # DB timestamps are stored in UTC without a zone, so "2026-12-10T18:29:28" reached the
        # browser as local time and every menu showed times 7 hours behind. Mark them as UTC
        # and present them in Thai time (+07:00); Date() then converts correctly everywhere.
        try:
            if response.mimetype == 'application/json' and not response.direct_passthrough:
                body = response.get_data()
                new_body = _NAIVE_ISO_TS_RE.sub(_to_bangkok_iso, body)
                if new_body != body:
                    response.set_data(new_body)
        except Exception as ts_err:
            logging.getLogger(__name__).debug(f"Timestamp localization skipped: {ts_err}")
        return response

    @flask_app.after_request
    def apply_security_headers(response):
        response.headers.setdefault('X-Content-Type-Options', 'nosniff')
        response.headers.setdefault('X-Frame-Options', 'DENY')
        response.headers.setdefault('Referrer-Policy', 'strict-origin-when-cross-origin')
        response.headers.setdefault('Permissions-Policy', 'camera=(), geolocation=(), payment=()')
        if request.path.startswith(('/api/login', '/api/logout', '/api/users')):
            response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
            response.headers['Pragma'] = 'no-cache'
        return response

    register_blueprints(flask_app)
    return flask_app


# Auto-initialize essential DB tables asynchronously so app startup completes in <2s
# Set SPECTRA_SYNC_STARTUP_DDL=true to block on DDL at import time.
if os.environ.get('SPECTRA_SYNC_STARTUP_DDL', 'false').strip().lower() in ('1', 'true', 'yes'):
    _auto_init_tables()
elif os.environ.get('SPECTRA_SKIP_STARTUP_DDL', 'false').strip().lower() not in ('1', 'true', 'yes'):
    import threading as _startup_threading
    _startup_threading.Thread(target=_auto_init_tables, name='spectra-ddl-init', daemon=True).start()

app = create_app()


def _preload_embedding_model():
    """Load the search model now, not on the first QA Research question (40-100 s cold, past the page's wait)."""
    try:
        import db_ingestion
        db_ingestion.get_model()
        logger.info("Embedding model preloaded for QA Research / knowledge search")
    except Exception as e:
        logger.warning("Embedding model preload failed (it loads on first use instead): %s", e)


def _serving():
    """True when this process serves requests (python app.py or gunicorn), not when tests import the app."""
    import sys
    argv0 = os.path.basename(sys.argv[0] or "").lower()
    return __name__ == '__main__' or 'gunicorn' in argv0 or 'gunicorn' in os.environ.get('SERVER_SOFTWARE', '').lower()


if _serving() and os.environ.get('SPECTRA_PRELOAD_EMBEDDINGS', 'true').strip().lower() in ('1', 'true', 'yes'):
    import threading as _preload_threading
    _preload_threading.Thread(target=_preload_embedding_model, name='spectra-embed-preload', daemon=True).start()


def _run_main_db_inits():
    """Initialize required DB tables without blocking Flask socket binding."""
    logger.info("กำลังเริ่มต้นตาราง DB ที่จำเป็น...")
    try:
        from db_ingestion import (
            init_api_usage_logs,
            init_billing_credit,
            init_ocr_history,
            init_qa_transactions,
        )
        init_qa_transactions()
        init_api_usage_logs()
        init_billing_credit()
        init_ocr_history()

        try:
            from agent_1_ingestion import init_requirements_table
            init_requirements_table()
        except Exception as err:
            logger.error(f"Failed to initialize requirements table: {err}")

        try:
            try:
                from scripts.add_agent_sessions_table import create_agent_sessions_table
            except ImportError:
                from add_agent_sessions_table import create_agent_sessions_table
            create_agent_sessions_table()
        except Exception as err:
            logger.error(f"Failed to initialize agent sessions table: {err}")
    except Exception as e:
        logger.error(f"Failed to initialize DB tables: {e}")

    logger.info("กำลังตรวจสอบและสร้างตาราง Exit Criteria...")
    try:
        try:
            from scripts.add_exit_criteria_tables import add_exit_criteria_tables
        except ImportError:
            from add_exit_criteria_tables import add_exit_criteria_tables
        add_exit_criteria_tables()
        logger.info("Exit Criteria tables ready.")
    except Exception as e:
        logger.error(f"Failed to initialize Exit Criteria tables: {e}")

    try:
        from agent_7_flow_analyzer import init_flow_diagrams_table
        init_flow_diagrams_table()
    except Exception as e:
        logger.error(f"Failed to initialize QA Analysis Diagrams table: {e}")


if __name__ == '__main__':
    logger.info("=" * 50)
    logger.info(f"Thai OCR Spell Check System (v{VERSION})")
    logger.info("=" * 50)

    logger.info("กำลังโหลด dictionary...")
    stats = get_dictionary_stats()
    logger.info(f"Dictionary พร้อมใช้งาน: {stats['total_words']:,} คำ")

    if os.environ.get('SPECTRA_SYNC_STARTUP_DDL', 'false').strip().lower() in ('1', 'true', 'yes'):
        _run_main_db_inits()
    elif os.environ.get('SPECTRA_SKIP_STARTUP_DDL', 'false').strip().lower() not in ('1', 'true', 'yes'):
        import threading as _main_init_threading
        _main_init_threading.Thread(
            target=_run_main_db_inits,
            name='spectra-main-db-init',
            daemon=True,
        ).start()

    app.run(
        host='0.0.0.0',
        port=int(os.environ.get('PORT', 5000)),
        debug=False,
        threaded=True,
    )
