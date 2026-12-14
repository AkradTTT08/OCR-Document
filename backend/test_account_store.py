"""
Test-site login per project (QA Test Automation).

The account the generated scripts, the live run, the data probe and the web play log in with
is saved per project and per site (host), so testers do not type it again. The password is
encrypted (Fernet) with a key of its own and is never returned to the browser:
the API only says whether one is saved. When nothing is saved the backend .env values
SPECTRA_TEST_BASE_URL / SPECTRA_TEST_USERNAME / SPECTRA_TEST_PASSWORD are used as before.
Use a test account only.
"""
from __future__ import annotations

import base64
import hashlib
import logging
import os
import re
import uuid
from typing import Optional
from urllib.parse import urlparse

from db_ingestion import get_db_connection

logger = logging.getLogger(__name__)

_KEY_CONTEXT = b"spectra-qa/test-account/v1"
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _key_material() -> bytes:
    """SPECTRA_TEST_ACCOUNT_KEY when set, else a random key kept (0600) in <repo>/uploads/.test_account_key
    and created on first use. Its own key, so rotating JWT_SECRET does not lose saved passwords."""
    env_key = (os.environ.get("SPECTRA_TEST_ACCOUNT_KEY") or "").strip()
    if env_key:
        if len(env_key) < 24:
            raise RuntimeError("SPECTRA_TEST_ACCOUNT_KEY สั้นเกินไป (อย่างน้อย 24 ตัวอักษร)")
        return env_key.encode()
    path = os.environ.get("SPECTRA_TEST_ACCOUNT_KEY_FILE") or os.path.join(_ROOT, "uploads", ".test_account_key")
    try:
        with open(path, encoding="utf-8") as fh:
            stored = fh.read().strip()
        if len(stored) >= 32:
            return stored.encode()
    except FileNotFoundError:
        pass
    import secrets
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(secrets.token_urlsafe(48))
        logger.info("Created the key for saved test-account passwords")
    except FileExistsError:
        pass   # another worker made it first
    with open(path, encoding="utf-8") as fh:
        return fh.read().strip().encode()


def _fernet():
    from cryptography.fernet import Fernet
    key = hashlib.sha256(_KEY_CONTEXT + b"|" + _key_material()).digest()
    return Fernet(base64.urlsafe_b64encode(key))


def encrypt_password(password: str) -> str:
    return _fernet().encrypt(password.encode("utf-8")).decode("ascii")


def decrypt_password(token: str) -> str:
    """'' when the token cannot be read (e.g. the key was changed)."""
    if not token:
        return ""
    try:
        return _fernet().decrypt(token.encode("ascii")).decode("utf-8")
    except Exception:
        logger.warning("Saved test account password could not be decrypted (key changed?)")
        return ""


def site_key(url: str) -> str:
    """Accounts are kept per host: https://ezysuite-test.tiffaedi.com/x -> ezysuite-test.tiffaedi.com"""
    raw = str(url or "").strip()
    if not raw:
        return ""
    if "://" not in raw:
        raw = "https://" + raw
    host = (urlparse(raw).hostname or "").lower()
    port = urlparse(raw).port
    return f"{host}:{port}" if host and port else host


def _pid(project_id: str) -> str:
    return str(uuid.UUID(str(project_id).strip()))


def init_tables():
    conn = cur = None
    try:
        conn = get_db_connection()
        if not conn:
            return
        conn.autocommit = True
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS qa_automation_test_accounts (
                project_id UUID NOT NULL,
                site VARCHAR(255) NOT NULL,
                site_url TEXT,
                username VARCHAR(255) NOT NULL,
                password_enc TEXT,
                updated_by VARCHAR(255),
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (project_id, site)
            );
        """)
    except Exception as e:
        logger.warning(f"Could not create qa_automation_test_accounts: {e}")
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


try:
    init_tables()
except Exception:
    pass


def _rows(project_id: str) -> list:
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("""SELECT site, site_url, username, password_enc, updated_by, updated_at
                       FROM qa_automation_test_accounts WHERE project_id = %s::uuid ORDER BY updated_at DESC""",
                    (_pid(project_id),))
        return [{"site": r[0], "site_url": r[1] or "", "username": r[2], "password_enc": r[3] or "",
                 "updated_by": r[4] or "", "updated_at": r[5].isoformat() if r[5] else ""} for r in cur.fetchall()]
    finally:
        conn.close()


def _public(row: Optional[dict]) -> Optional[dict]:
    if not row:
        return None
    return {"site": row["site"], "site_url": row["site_url"], "username": row["username"],
            "password_set": bool(row["password_enc"]), "updated_by": row["updated_by"], "updated_at": row["updated_at"]}


def get_account(project_id: str, url: str = "") -> Optional[dict]:
    """Saved account for the site of url (no password), or None."""
    key = site_key(url)
    return _public(next((r for r in _rows(project_id) if r["site"] == key), None)) if key else None


def list_accounts(project_id: str) -> list:
    return [_public(r) for r in _rows(project_id)]


def save_account(project_id: str, url: str, username: str, password: str = "", updated_by: str = "") -> dict:
    """Save the account for the site of url. An empty password keeps the saved one."""
    key = site_key(url)
    username = str(username or "").strip()
    if not key:
        raise ValueError("ระบุ URL ของเว็บที่จะทดสอบก่อนบันทึกบัญชี")
    if not username or len(username) > 255:
        raise ValueError("ระบุ Username ของบัญชีทดสอบ")
    if len(password or "") > 512:
        raise ValueError("รหัสผ่านยาวเกินไป")
    enc = encrypt_password(password) if password else None
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO qa_automation_test_accounts (project_id, site, site_url, username, password_enc, updated_by, updated_at)
            VALUES (%s::uuid, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
            ON CONFLICT (project_id, site) DO UPDATE SET site_url = EXCLUDED.site_url, username = EXCLUDED.username,
                password_enc = COALESCE(EXCLUDED.password_enc, qa_automation_test_accounts.password_enc),
                updated_by = EXCLUDED.updated_by, updated_at = CURRENT_TIMESTAMP
        """, (_pid(project_id), key, str(url).strip()[:1000], username, enc, str(updated_by or "")[:255]))
        conn.commit()
    finally:
        conn.close()
    return get_account(project_id, url)


def delete_account(project_id: str, url: str) -> bool:
    key = site_key(url)
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM qa_automation_test_accounts WHERE project_id = %s::uuid AND site = %s", (_pid(project_id), key))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def fill_password(project_id: str, url: str, username: str, password: str) -> tuple:
    """For requests that carry a login: an empty password (or username) is filled from the saved
    account of that site, when the username matches. Returns (username, password)."""
    if password:
        return username, password
    try:
        row = next((r for r in _rows(project_id) if r["site"] == site_key(url)), None)
    except Exception:
        return username, password
    if not row or (username and username.strip() != row["username"]):
        return username, password
    return row["username"], decrypt_password(row["password_enc"])


def resolve(project_id: str, url: str = "") -> dict:
    """The account a run logs in with: the saved one for the site of url (else the project's
    only/latest saved one), then the backend .env. {base_url, username, password, source}."""
    env_base = (os.environ.get("SPECTRA_TEST_BASE_URL") or "").strip()
    target = url or env_base
    try:
        rows = _rows(project_id)
    except Exception:
        rows = []
    row = None
    if rows:
        key = site_key(target)
        row = next((r for r in rows if r["site"] == key), None)
        if row is None and not target:
            row = rows[0]
    if row and row["password_enc"]:
        password = decrypt_password(row["password_enc"])
        if password:
            return {"base_url": target or row["site_url"], "username": row["username"], "password": password,
                    "source": "project", "site": row["site"]}
    return {"base_url": target, "username": (os.environ.get("SPECTRA_TEST_USERNAME") or "").strip(),
            "password": os.environ.get("SPECTRA_TEST_PASSWORD") or "", "source": "env", "site": site_key(target)}


_HELPER_URL_RE = re.compile(r"SPECTRA_TEST_BASE_URL \|\| '([^']*)'")


def helper_base_url(project_tests_dir: str) -> str:
    """Default URL written in the project's spectra_auth.ts (where the scripts log in)."""
    try:
        with open(os.path.join(project_tests_dir, "spectra_auth.ts"), encoding="utf-8") as fh:
            m = _HELPER_URL_RE.search(fh.read())
        return m.group(1) if m else ""
    except OSError:
        return ""


def apply_to_env(env: dict, project_id: str, project_tests_dir: str) -> dict:
    """Put the resolved account into a Playwright run's environment (not the backend's own)."""
    url = (os.environ.get("SPECTRA_TEST_BASE_URL") or "").strip() or helper_base_url(project_tests_dir)
    acc = resolve(project_id, url)
    if acc["username"] and acc["password"]:
        env["SPECTRA_TEST_USERNAME"] = acc["username"]
        env["SPECTRA_TEST_PASSWORD"] = acc["password"]
    return acc
