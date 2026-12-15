"""
Test Data readiness for QA Test Automation.

1. Readiness per Test Case (no AI): ready / needs_data / needs_file / needs_account, worked out
   from the Test Data text, the case type and the preconditions. A person can confirm or change
   it; the choice is kept in qa_automation_tc_readiness (keyed by tc_id, so it survives a
   rebuild of the Test Case list) and holds only while the Test Data text is unchanged.
2. test-data.json next to the specs: every case's Test Data as key/value pairs. Generated specs
   read values with td('<TC>', '<key>') from spectra_auth.ts, so data changes need no new script.
   It also lists the cases that are not ready; with SPECTRA_ONLY_READY=1 those tests skip themselves.
3. Data probe: logs in with the test account (SPECTRA_TEST_* in the backend .env), opens each
   menu by the path written in the steps, presses Search and reads the first rows of the result
   table. Values from one real row are suggested for the cases of that menu that need real data;
   a person applies them.
"""
from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
import uuid
from collections import Counter
from datetime import datetime
from typing import Optional

from db_ingestion import get_db_connection

logger = logging.getLogger(__name__)

TEST_DATA_FILE = "test-data.json"
TEST_FILES_DIR = "test-files"
NOT_READY_PREFIX = "[ยังไม่พร้อมรัน]"

READINESS = {
    "ready": {"label": "พร้อมรัน", "icon": "🟢"},
    "needs_data": {"label": "ต้องหาข้อมูลจริง", "icon": "🟡"},
    "needs_file": {"label": "ต้องเตรียมไฟล์", "icon": "🟠"},
    "needs_account": {"label": "ต้องมีบัญชี/สิทธิ์อื่น", "icon": "🔴"},
}

MAX_TEST_FILE_BYTES = 10 * 1024 * 1024
MAX_TEST_FILES = 200
TEST_FILE_EXTS = {".xlsx", ".xls", ".csv", ".txt", ".pdf", ".xml", ".edi", ".json", ".zip", ".doc", ".docx",
                  ".png", ".jpg", ".jpeg"}

# ------------------------------------------------------------------------------------------
# Parsing Test Data text
# ------------------------------------------------------------------------------------------

_KEY_SEP_RE = re.compile(r"^\s*([^:=]{1,40}?)\s*[:=]\s*(.*)$", re.S)


def _split_outside_quotes(text: str) -> list:
    parts, buf, quote = [], [], ""
    for ch in text:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = ""
        elif ch in "'\"":
            quote = ch
            buf.append(ch)
        elif ch in ",;\n":
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    parts.append("".join(buf))
    return [p.strip() for p in parts if p.strip()]


def _unquote(v: str) -> str:
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
        return v[1:-1].strip()
    return v


def parse_test_data(text) -> dict:
    """'Vessel: MV-TEST, Voyage: 001' -> {'Vessel': 'MV-TEST', 'Voyage': '001'}.
    A JSON object is read as it is. A piece without 'key:' joins the previous value
    ('Ports: THBKK, SGSIN' -> {'Ports': 'THBKK, SGSIN'}). 'N/A' and '-' give {}."""
    raw = str(text or "").strip()
    if not raw or raw.upper() in ("N/A", "NA", "-", "NONE", "ไม่มี"):
        return {}
    if raw.startswith("{") and raw.endswith("}"):
        try:
            obj = json.loads(raw)
            if isinstance(obj, dict):
                return {str(k).strip(): str(v) for k, v in obj.items() if str(k).strip() and v is not None}
        except ValueError:
            pass
    out, last = {}, None
    for part in _split_outside_quotes(raw):
        m = _KEY_SEP_RE.match(part)
        key = m.group(1).strip() if m else ""
        if m and key and not key.lower().startswith(("http", "www")) and not re.fullmatch(r"\d+", key):
            out[key] = _unquote(m.group(2))
            last = key
        elif last is not None:
            out[last] = f"{out[last]}, {_unquote(part)}"
    return out


def format_test_data(data: dict) -> str:
    def q(v):
        v = str(v)
        return f"'{v}'" if ("," in v or ";" in v) and "'" not in v else v
    return ", ".join(f"{k}: {q(v)}" for k, v in data.items())


# ------------------------------------------------------------------------------------------
# Readiness
# ------------------------------------------------------------------------------------------

_FILE_RE = re.compile(r"([\w\-.()ก-๙]{1,80}\.(?:xlsx|xls|csv|txt|pdf|xml|edi|json|zip|docx?|png|jpe?g))\b", re.I)
_FILE_WORD_RE = re.compile(r"(ไฟล์|\bfile\b|upload|อัปโหลด|แนบ)", re.I)
_ACCOUNT_RE = re.compile(r"(company_\w+|\buser_[a-z0-9]+\b|\w+_user\b|\btoken\b|\brole\s*[:=]|สิทธิ์\s*[:=]|"
                         r"ผู้ใช้\s*[:=]|\btenant\b|ต่างบริษัท|บริษัทอื่น)", re.I)
_IDENT_RE = re.compile(r"(\brcn\b|\bref(?:erence)?\b|\bvoyage\b|\bvoy\b|\bvessel\b|booking|\bb/?l\b|container\s*(?:no|number)|"
                       r"เลขที่|เลขตู้|manifest\s*(?:no|id)|invoice|declaration|ใบขน|job\s*no|\bid\s*[:=]|"
                       r"ชื่อเรือ|เที่ยวเรือ|call\s*sign|\bimo\b)", re.I)
_EXISTING_RE = re.compile(r"(มีอยู่(?:แล้ว)?ในระบบ|ที่มีอยู่|มีข้อมูล.{0,30}ในระบบ|existing|already exist|in the system|ที่บันทึกไว้)", re.I)
_PLACEHOLDER_RE = re.compile(r"(valid[-_ ]|\btest[-_]|xxx|dummy|sample|ตัวอย่าง|\bmock)", re.I)


_OPTION_KEY_RE = re.compile(r"(type|ประเภท|status|สถานะ|format|size|mode|โหมด|unit|หน่วย|role|option)", re.I)


def _is_ident_key(key: str, value) -> bool:
    """A key whose value must exist in the system: an identifier (Vessel, RCN, Container No),
    not an option such as 'RCN Type' or 'Status', or a value that reads like a placeholder."""
    if _PLACEHOLDER_RE.search(str(value)):
        return True
    return bool(_IDENT_RE.search(key)) and not _OPTION_KEY_RE.search(key)


def is_negative(tc: dict) -> bool:
    return "neg" in str(tc.get("type") or "").lower()


def referenced_files(tc: dict) -> list:
    text = str(tc.get("test_data") or "")
    names = []
    for m in _FILE_RE.finditer(text):
        name = os.path.basename(m.group(1).strip().strip("'\""))
        if name and name not in names:
            names.append(name)
    return names


def classify_readiness(tc: dict, files_present: Optional[set] = None) -> dict:
    """Automatic readiness from the Test Data text (no AI): {status, reason}."""
    data_text = str(tc.get("test_data") or "").strip()
    data = parse_test_data(data_text)
    pre = str(tc.get("preconditions") or "")
    files = referenced_files(tc)
    if files or (_FILE_WORD_RE.search(data_text) and not is_negative(tc) and data):
        if files:
            missing = [f for f in files if f not in (files_present or set())]
            if not missing:
                return {"status": "ready", "reason": "มีไฟล์ทดสอบครบแล้ว"}
            return {"status": "needs_file", "reason": "ต้องอัปโหลดไฟล์: " + ", ".join(missing)}
        return {"status": "needs_file", "reason": "ต้องเตรียมไฟล์ทดสอบ (ไม่ได้ระบุชื่อไฟล์)"}
    if _ACCOUNT_RE.search(data_text):
        return {"status": "needs_account", "reason": "ต้องใช้บัญชีหรือสิทธิ์อื่นนอกจากบัญชีทดสอบหลัก"}
    if not data and not _EXISTING_RE.search(pre + " " + data_text):
        return {"status": "ready", "reason": "ไม่ต้องกรอกข้อมูล — ใช้บัญชีทดสอบ เมนู และค่าที่ตรวจตามสคริปต์ (ดูด้านล่าง)"}
    if is_negative(tc):
        return {"status": "ready", "reason": "ข้อมูลผิดรูปแบบตามเอกสาร ใช้ค่าเดิมได้"}
    ident_keys = [k for k in data if _is_ident_key(k, data[k])]
    if ident_keys or _EXISTING_RE.search(pre + " " + data_text) or (not data and _IDENT_RE.search(data_text)):
        keys = ", ".join(ident_keys) if ident_keys else "ข้อมูลที่มีอยู่ในระบบ"
        return {"status": "needs_data", "reason": f"ค่าในเอกสารเป็นค่าตัวอย่าง ต้องใช้ค่าที่มีจริงในระบบ: {keys}"}
    return {"status": "ready", "reason": "ค่าตัวเลือก/ค่าคงที่ ใช้ค่าในเอกสารได้"}


def _same_text(a, b) -> bool:
    return re.sub(r"\s+", " ", str(a or "")).strip() == re.sub(r"\s+", " ", str(b or "")).strip()


def effective_readiness(tc: dict, override: Optional[dict], files_present: Optional[set] = None) -> dict:
    """The automatic status, unless a person set one for the current Test Data text."""
    auto = classify_readiness(tc, files_present)
    out = {"status": auto["status"], "reason": auto["reason"], "auto_status": auto["status"],
           "source": "auto", "note": "", "updated_by": "", "updated_at": ""}
    if override and override.get("status") in READINESS and _same_text(override.get("data_snapshot"), tc.get("test_data")):
        out.update({"status": override["status"], "source": override.get("source") or "manual",
                    "note": override.get("note") or "", "updated_by": override.get("updated_by") or "",
                    "updated_at": override.get("updated_at") or ""})
        if override["status"] == "ready":
            out["reason"] = "ยืนยันแล้วว่าใช้ข้อมูลนี้รันได้" + (f" ({out['note']})" if out["note"] else "")
        elif override["status"] != auto["status"]:
            out["reason"] = f"กำหนดเอง: {READINESS[override['status']]['label']}" + (f" ({out['note']})" if out["note"] else "")
    return out


# ------------------------------------------------------------------------------------------
# Storage
# ------------------------------------------------------------------------------------------

def init_test_data_tables():
    conn = cursor = None
    try:
        conn = get_db_connection()
        if not conn:
            return
        conn.autocommit = True
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS qa_automation_tc_readiness (
                project_id UUID NOT NULL,
                tc_id VARCHAR(100) NOT NULL,
                status VARCHAR(20) NOT NULL,
                data_snapshot TEXT,
                note TEXT,
                source VARCHAR(20) DEFAULT 'manual',
                updated_by VARCHAR(255),
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (project_id, tc_id)
            );
            CREATE TABLE IF NOT EXISTS qa_automation_data_probes (
                project_id UUID NOT NULL,
                menu VARCHAR(255) NOT NULL,
                menu_path JSONB DEFAULT '[]',
                url TEXT,
                columns JSONB DEFAULT '[]',
                rows JSONB DEFAULT '[]',
                error TEXT,
                screenshot VARCHAR(255),
                probed_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (project_id, menu)
            );
            ALTER TABLE qa_automation_data_probes ADD COLUMN IF NOT EXISTS rules JSONB DEFAULT '[]';
        """)
    except Exception as e:
        logger.warning(f"Could not create test data tables: {e}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


try:
    init_test_data_tables()
except Exception:
    pass


def _canonical(project_id: str) -> str:
    return str(uuid.UUID(str(project_id).strip()))


def load_overrides(project_id: str) -> dict:
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("""SELECT tc_id, status, data_snapshot, note, source, updated_by, updated_at
                       FROM qa_automation_tc_readiness WHERE project_id = %s::uuid""", (_canonical(project_id),))
        return {r[0]: {"status": r[1], "data_snapshot": r[2], "note": r[3], "source": r[4], "updated_by": r[5],
                       "updated_at": r[6].isoformat() if r[6] else ""} for r in cur.fetchall()}
    finally:
        conn.close()


def set_readiness(project_id: str, tc_ids: list, status: str, note: str = "", updated_by: str = "",
                  source: str = "manual", cases: Optional[list] = None) -> int:
    """status 'auto' removes the person's choice. Otherwise it is saved with the current
    Test Data text, and holds until that text changes."""
    pid = _canonical(project_id)
    if status != "auto" and status not in READINESS:
        raise ValueError("สถานะไม่ถูกต้อง")
    if cases is None:
        cases = load_test_cases(pid)
    by_id = {str(tc.get("tc_id")): tc for tc in cases}
    ids = [str(t) for t in tc_ids if str(t) in by_id]
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        for tc_id in ids:
            if status == "auto":
                cur.execute("DELETE FROM qa_automation_tc_readiness WHERE project_id = %s::uuid AND tc_id = %s", (pid, tc_id))
            else:
                cur.execute("""
                    INSERT INTO qa_automation_tc_readiness (project_id, tc_id, status, data_snapshot, note, source, updated_by, updated_at)
                    VALUES (%s::uuid, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
                    ON CONFLICT (project_id, tc_id) DO UPDATE SET status = EXCLUDED.status,
                        data_snapshot = EXCLUDED.data_snapshot, note = EXCLUDED.note, source = EXCLUDED.source,
                        updated_by = EXCLUDED.updated_by, updated_at = CURRENT_TIMESTAMP
                """, (pid, tc_id, status, str(by_id[tc_id].get("test_data") or ""), str(note or "")[:500],
                      source, str(updated_by or "")[:255]))
        conn.commit()
    finally:
        conn.close()
    return len(ids)


def load_test_cases(project_id: str) -> list:
    from agent_playwright_automation import get_or_extract_project_test_cases
    ok, res = get_or_extract_project_test_cases(_canonical(project_id), force_refresh=False)
    return res.get("test_cases", []) if ok and isinstance(res, dict) else []


# ------------------------------------------------------------------------------------------
# Project folder: test-data.json and test-files/
# ------------------------------------------------------------------------------------------

def project_tests_dir(project_id: str) -> str:
    from agent_5_test_runner import PLAYWRIGHT_TESTS_DIR
    base = os.path.realpath(PLAYWRIGHT_TESTS_DIR)
    path = os.path.realpath(os.path.join(base, _canonical(project_id)))
    if os.path.commonpath([base, path]) != base or path == base:
        raise ValueError("Invalid project test directory")
    return path


def _files_dir(project_id: str) -> str:
    return os.path.join(project_tests_dir(project_id), TEST_FILES_DIR)


def safe_test_file_name(name: str) -> str:
    base = os.path.basename(str(name or "").replace("\\", "/")).strip()
    base = re.sub(r"[^\w\-.() ก-๙]", "_", base).strip(" .")
    if not base or len(base) > 120:
        raise ValueError("ชื่อไฟล์ไม่ถูกต้อง")
    if os.path.splitext(base)[1].lower() not in TEST_FILE_EXTS:
        raise ValueError("รองรับเฉพาะไฟล์ " + ", ".join(sorted(TEST_FILE_EXTS)))
    return base


# Test files live in the shared database too, so a file uploaded on one machine is there for the
# backend on every other machine (the test-files/ folder is not in git). The folder is a local copy:
# it is brought in step with the database before files are listed and before every run.
# A deleted file keeps a row (deleted = TRUE) so a machine that still has it does not upload it again.

_files_table_ready = False


def _ensure_files_table(cur) -> None:
    global _files_table_ready
    if _files_table_ready:
        return
    cur.execute("""
        CREATE TABLE IF NOT EXISTS qa_test_files (
            project_id UUID NOT NULL,
            name TEXT NOT NULL,
            data BYTEA,
            size INTEGER NOT NULL DEFAULT 0,
            sha256 TEXT NOT NULL DEFAULT '',
            deleted BOOLEAN NOT NULL DEFAULT FALSE,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            PRIMARY KEY (project_id, name)
        )""")
    _files_table_ready = True


def _sha(data: bytes) -> str:
    import hashlib
    return hashlib.sha256(data).hexdigest()


def _db_put_file(project_id: str, name: str, data: bytes) -> None:
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        _ensure_files_table(cur)
        cur.execute("""
            INSERT INTO qa_test_files (project_id, name, data, size, sha256, deleted, updated_at)
            VALUES (%s::uuid, %s, %s, %s, %s, FALSE, NOW())
            ON CONFLICT (project_id, name) DO UPDATE SET data = EXCLUDED.data, size = EXCLUDED.size,
                sha256 = EXCLUDED.sha256, deleted = FALSE, updated_at = NOW()
        """, (_canonical(project_id), name, data, len(data), _sha(data)))
        conn.commit()
    finally:
        conn.close()


def _db_delete_file(project_id: str, name: str) -> None:
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        _ensure_files_table(cur)
        cur.execute("""
            INSERT INTO qa_test_files (project_id, name, data, size, sha256, deleted, updated_at)
            VALUES (%s::uuid, %s, NULL, 0, '', TRUE, NOW())
            ON CONFLICT (project_id, name) DO UPDATE SET data = NULL, size = 0, sha256 = '', deleted = TRUE, updated_at = NOW()
        """, (_canonical(project_id), name))
        conn.commit()
    finally:
        conn.close()


def sync_test_files(project_id: str) -> dict:
    """Bring test-files/ in step with the database: files in the database are written here, files
    deleted there are removed here, and files only this machine has (uploaded before the database
    kept them) are uploaded. Never raises: without the database the folder is used as it is."""
    stats = {"downloaded": 0, "removed": 0, "uploaded": 0}
    try:
        d = _files_dir(project_id)
        pid = _canonical(project_id)
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            _ensure_files_table(cur)
            conn.commit()
            cur.execute("SELECT name, sha256, deleted FROM qa_test_files WHERE project_id = %s::uuid", (pid,))
            rows = {r[0]: (r[1], r[2]) for r in cur.fetchall()}
            local = {}
            if os.path.isdir(d):
                for name in os.listdir(d):
                    path = os.path.join(d, name)
                    if os.path.isfile(path) and not os.path.islink(path):
                        local[name] = path
            for name, (sha, deleted) in rows.items():
                path = os.path.join(d, name)
                if deleted:
                    if name in local:
                        os.remove(path)
                        stats["removed"] += 1
                    continue
                if name in local:
                    with open(path, "rb") as fh:
                        if _sha(fh.read()) == sha:
                            continue
                cur.execute("SELECT data FROM qa_test_files WHERE project_id = %s::uuid AND name = %s", (pid, name))
                row = cur.fetchone()
                if row and row[0] is not None:
                    os.makedirs(d, exist_ok=True)
                    tmp = path + ".tmp"
                    with open(tmp, "wb") as fh:
                        fh.write(bytes(row[0]))
                    os.replace(tmp, path)
                    stats["downloaded"] += 1
            for name, path in local.items():
                if name in rows or name.endswith(".tmp"):
                    continue
                try:
                    safe_test_file_name(name)
                except ValueError:
                    continue
                with open(path, "rb") as fh:
                    data = fh.read()
                if len(data) <= MAX_TEST_FILE_BYTES:
                    cur.execute("""
                        INSERT INTO qa_test_files (project_id, name, data, size, sha256, deleted, updated_at)
                        VALUES (%s::uuid, %s, %s, %s, %s, FALSE, NOW()) ON CONFLICT (project_id, name) DO NOTHING
                    """, (pid, name, data, len(data), _sha(data)))
                    stats["uploaded"] += 1
            conn.commit()
        finally:
            conn.close()
    except Exception as e:
        logger.warning(f"Test files not synced with the database for {project_id}: {e}")
    if any(stats.values()):
        logger.info(f"Test files synced for {project_id}: {stats}")
    return stats


def list_test_files(project_id: str) -> list:
    sync_test_files(project_id)
    d = _files_dir(project_id)
    if not os.path.isdir(d):
        return []
    out = []
    for name in sorted(os.listdir(d)):
        p = os.path.join(d, name)
        if os.path.isfile(p) and not os.path.islink(p) and not name.endswith(".tmp"):
            out.append({"name": name, "size": os.path.getsize(p)})
    return out


def save_test_file(project_id: str, name: str, data: bytes) -> str:
    fname = safe_test_file_name(name)
    if len(data) > MAX_TEST_FILE_BYTES:
        raise ValueError("ไฟล์ใหญ่เกิน 10 MB")
    d = _files_dir(project_id)
    os.makedirs(d, exist_ok=True)
    if len(os.listdir(d)) >= MAX_TEST_FILES and not os.path.exists(os.path.join(d, fname)):
        raise ValueError(f"มีไฟล์ทดสอบครบ {MAX_TEST_FILES} ไฟล์แล้ว")
    with open(os.path.join(d, fname), "wb") as fh:
        fh.write(data)
    try:
        _db_put_file(project_id, fname, data)
    except Exception as e:   # the run still has the local copy
        logger.warning(f"Test file {fname} saved on this machine only (database unavailable): {e}")
    return fname


def delete_test_file(project_id: str, name: str) -> bool:
    fname = safe_test_file_name(name)
    p = os.path.join(_files_dir(project_id), fname)
    removed = False
    if os.path.isfile(p):
        os.remove(p)
        removed = True
    try:
        _db_delete_file(project_id, fname)
        removed = True
    except Exception as e:
        logger.warning(f"Test file {fname} not removed from the database: {e}")
    return removed


_SPEC_TEST_RE = re.compile(r"""^\s*test(?:\.\w+)?\s*\(\s*(['"`])\s*([A-Za-z0-9][A-Za-z0-9._-]*?-\d+[A-Za-z]?)\s*:""", re.M)
_SCRIPT_USE_CACHE: dict = {}


def _norm_key(k) -> str:
    """Same key matching as td() in spectra_auth.ts: case, spaces, dots, dashes and slashes ignored."""
    return re.sub(r"[\s._/-]+", "", str(k)).lower()


def script_data_use(project_id: str) -> dict:
    """{tc_id: {file, uses_td}} from the project's spec files: whether a test reads its values from
    Test Data (td(...)) or finds real data on the system by itself while it runs."""
    pid = _canonical(project_id)
    try:
        folder = project_tests_dir(pid)
        names = sorted(n for n in os.listdir(folder) if n.endswith(".spec.ts"))
    except (OSError, ValueError):
        return {}
    sig = tuple((n, os.path.getmtime(os.path.join(folder, n))) for n in names)
    hit = _SCRIPT_USE_CACHE.get(pid)
    if hit and hit[0] == sig:
        return hit[1]
    out = {}
    for n in names:
        try:
            with open(os.path.join(folder, n), encoding="utf-8", errors="replace") as fh:
                code = fh.read()
        except OSError:
            continue
        starts = list(_SPEC_TEST_RE.finditer(code))
        for i, m in enumerate(starts):
            body = code[m.start(): starts[i + 1].start() if i + 1 < len(starts) else len(code)]
            tc_id = m.group(2)
            calls = re.findall(r"""\btd(?:File)?\s*\(\s*['"`]([^'"`]+)['"`]\s*,\s*['"`]([^'"`]+)['"`]""", body)
            keys = sorted({k for who, k in calls if who == tc_id})
            out[tc_id] = {"file": n, "uses_td": bool(keys), "td_keys": keys}
    _SCRIPT_USE_CACHE[pid] = (sig, out)
    return out


def readiness_for_project(project_id: str, cases: Optional[list] = None) -> dict:
    pid = _canonical(project_id)
    cases = cases if cases is not None else load_test_cases(pid)
    overrides = load_overrides(pid)
    files = {f["name"] for f in list_test_files(pid)}
    scripts = script_data_use(pid)
    out, counts = {}, Counter()
    for tc in cases:
        tc_id = str(tc.get("tc_id") or "")
        if not tc_id:
            continue
        r = effective_readiness(tc, overrides.get(tc_id), files)
        use = scripts.get(tc_id)
        r["script"] = use
        # The document's sample values do not matter when the script does not read them: it looks
        # up a real record on the system while it runs (e.g. the first Draft in the list).
        # a key the script reads that Test Data does not have fails the run for sure, whoever set the status
        if r["status"] in ("needs_data", "ready") and use and (r["source"] == "auto" or use.get("td_keys")):
            data = parse_test_data(tc.get("test_data"))
            have = {_norm_key(k) for k in data}
            missing = [k for k in use.get("td_keys") or [] if _norm_key(k) not in have]
            read = {_norm_key(k) for k in use.get("td_keys") or []}
            needed = [k for k in data if _is_ident_key(k, data[k]) and _norm_key(k) in read]
            if missing:
                r.update({"status": "needs_data", "need_keys": needed + missing,
                          "reason": f"สคริปต์ต้องใช้ค่า {', '.join(missing)} จาก Test Data แต่ยังไม่มี — ต้องเป็นค่าที่มีจริงในระบบ"})
            elif r["source"] != "auto":
                pass   # a person or a run confirmed this data: keep their status
            elif needed and r["status"] == "needs_data":
                r.update({"need_keys": needed,
                          "reason": f"สคริปต์ใช้ค่าจาก Test Data ต้องเป็นค่าที่มีจริงในระบบ: {', '.join(needed)}"})
            elif r["status"] == "needs_data":
                r.update({"status": "ready", "source": "script",
                          "reason": f"สคริปต์หาข้อมูลจริงในระบบเองตอนรัน ไม่ได้ใช้ค่าตัวอย่างในเอกสาร ({use['file']})"})
        r["files"] = referenced_files(tc)
        out[tc_id] = r
        if tc.get("selected", True):
            counts[r["status"]] += 1
    return {"cases": out, "counts": {k: counts.get(k, 0) for k in READINESS}}


def write_test_data_file(project_id: str, cases: Optional[list] = None) -> str:
    """Write <project>/test-data.json from the current Test Data, and make sure spectra_auth.ts
    has td()/tdFile() and the readiness check. Returns the file path."""
    pid = _canonical(project_id)
    cases = cases if cases is not None else load_test_cases(pid)
    d = project_tests_dir(pid)
    os.makedirs(d, exist_ok=True)
    from agent_playwright_automation import ensure_live_auth_helper
    ensure_live_auth_helper(d)
    sync_test_files(pid)   # files uploaded on another machine
    try:   # files made from import templates get new keys for every run
        from agent_test_files import refresh_generated_files
        refresh_generated_files(pid)
    except Exception as e:
        logger.warning(f"Generated test files not refreshed: {e}")
    ready = readiness_for_project(pid, cases)["cases"]
    payload = {
        "_comment": "Test Data ของแต่ละ Test Case สร้างจาก Spectra QA (Phase 3). สคริปต์อ่านค่าด้วย td('<TC>', '<key>')",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "cases": {str(tc["tc_id"]): parse_test_data(tc.get("test_data")) for tc in cases if tc.get("tc_id")},
        "not_ready": {tc_id: f"{READINESS[r['status']]['label']} — {r['reason']}"
                      for tc_id, r in ready.items() if r["status"] != "ready"},
    }
    path = os.path.join(d, TEST_DATA_FILE)
    try:   # unchanged data: keep the file (and its time) as it is
        with open(path, encoding="utf-8") as fh:
            old = json.load(fh)
        if old.get("cases") == payload["cases"] and old.get("not_ready") == payload["not_ready"]:
            return path
    except (OSError, ValueError):
        pass
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, path)
    return path


# ------------------------------------------------------------------------------------------
# Data probe: read real rows from each menu of the system under test
# ------------------------------------------------------------------------------------------

_MENU_IN_STEP_RE = re.compile(r"เมนู\s*[:：]?\s*(.+)$|(?:go to|navigate to|open)\s+(?:the\s+)?menu\s+(.+)$", re.I)
PROBE_ROWS = 25
PROBE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads", "cache", "data_probes")
_PROBE_JOBS: dict = {}
_PROBE_LOCK = threading.Lock()
_JOB_ID_RE = re.compile(r"^[0-9a-f]{32}$")


def menu_path_for(cases: list) -> list:
    """Most common menu path in the steps, e.g. ['E-manifest', 'Sea Manifest', 'Inbound', 'Container List']."""
    paths = Counter()
    for tc in cases:
        for step in tc.get("test_steps") or []:
            m = _MENU_IN_STEP_RE.search(re.sub(r"^\s*\d+[.)]\s*", "", str(step)))
            if not m:
                continue
            raw = (m.group(1) or m.group(2) or "").strip().strip("'\"“”")
            raw = re.split(r"\s+(?:แล้ว|และ|จากนั้น|เพื่อ|then|and)\s+", raw)[0]
            parts = [p.strip().strip("'\"“”") for p in re.split(r"\s*(?:>|→|»)\s*", raw) if p.strip()]
            if parts and all(len(p) <= 60 for p in parts):
                paths[tuple(parts)] += 1
            break
    if not paths:
        return []
    # The screen most steps end on, reached by the longest path written for it
    # ("Container List" and "E-manifest > Sea Manifest > Inbound > Container List" -> the latter)
    ends = Counter()
    for path, n in paths.items():
        ends[_menu_key(path[-1])] += n
    target = ends.most_common(1)[0][0]
    best = max((p for p in paths if _menu_key(p[-1]) == target), key=lambda p: (len(p), paths[p]))
    return list(best)


def _menu_key(label: str) -> str:
    return re.sub(r"\s*\(.*?\)\s*$", "", str(label)).strip().lower()


_ABBR_RE = re.compile(r"([A-Za-z][A-Za-z0-9 ./&-]{2,60}?)\s*\(\s*([A-Za-z][A-Za-z0-9-]{1,11})\s*\)")


def complete_menu_paths(paths: dict, cases: list) -> dict:
    """Give a short path the full one another menu already has.

    Groups such as "Common Requirements" write only "เมนู CLIS" or "Sea Manifest > Inbound > X" in their steps.
    A path is completed from the longest path whose last screen is the same, matching the screen by its name or
    by an abbreviation the steps define ("Container List (CLIS)" makes "CLIS" mean "Container List").
    """
    alias = {}
    for tc in cases:
        for step in tc.get("test_steps") or []:
            for name, abbr in _ABBR_RE.findall(str(step)):
                name = name.split(">")[-1].strip()
                for word in ("เมนู", "หน้า", "menu", "page"):
                    name = re.sub(rf"^.*\b{word}\s+", "", name, flags=re.I)
                alias.setdefault(abbr.lower(), _menu_key(name))
    full = {}
    for p in paths.values():
        if p:
            key = _menu_key(p[-1])
            if len(p) > len(full.get(key, [])):
                full[key] = p
    out = {}
    for name, p in paths.items():
        if not p:
            out[name] = p
            continue
        key = _menu_key(p[-1])
        if len(full.get(key, [])) <= len(p):
            key = alias.get(key, key)
        best = full.get(key) or []
        out[name] = list(best) if len(best) > len(p) else p
    return out


def probe_menus(project_id: str, cases: Optional[list] = None) -> list:
    """Menus that have cases needing real data, with their path and counts."""
    pid = _canonical(project_id)
    cases = cases if cases is not None else load_test_cases(pid)
    ready = readiness_for_project(pid, cases)["cases"]
    from agent_playwright_automation import _case_menu
    menus = {}
    for tc in cases:
        if not tc.get("selected", True):
            continue
        m = menus.setdefault(_case_menu(tc), {"cases": [], "needs_data": 0})
        m["cases"].append(tc)
        if ready.get(str(tc.get("tc_id")), {}).get("status") == "needs_data":
            m["needs_data"] += 1
    pools = load_probe_pools(pid)
    paths = complete_menu_paths({name: menu_path_for(m["cases"]) for name, m in menus.items()}, cases)
    out = []
    for name, m in menus.items():
        pool = pools.get(name) or {}
        rules = pool.get("rules") or []
        out.append({"menu": name, "path": paths[name], "cases": len(m["cases"]),
                    "needs_data": m["needs_data"], "probed_at": pool.get("probed_at", ""),
                    "rows_found": len(pool.get("rows") or []), "error": pool.get("error") or "",
                    "columns": pool.get("columns") or [], "rules": rules,
                    "rows_passing": sum(1 for r in pool.get("rows") or [] if row_passes(r, rules))})
    return out


def load_probe_pools(project_id: str) -> dict:
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("""SELECT menu, menu_path, url, columns, rows, error, screenshot, probed_at, rules
                       FROM qa_automation_data_probes WHERE project_id = %s::uuid""", (_canonical(project_id),))
        return {r[0]: {"menu": r[0], "path": r[1] or [], "url": r[2] or "", "columns": r[3] or [], "rows": r[4] or [],
                       "error": r[5] or "", "screenshot": r[6] or "",
                       "probed_at": r[7].isoformat() if r[7] else "", "rules": r[8] or []} for r in cur.fetchall()}
    finally:
        conn.close()


def _save_pool(project_id: str, menu: str, pool: dict) -> None:
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO qa_automation_data_probes (project_id, menu, menu_path, url, columns, rows, error, screenshot, probed_at)
            VALUES (%s::uuid, %s, %s::jsonb, %s, %s::jsonb, %s::jsonb, %s, %s, CURRENT_TIMESTAMP)
            ON CONFLICT (project_id, menu) DO UPDATE SET menu_path = EXCLUDED.menu_path, url = EXCLUDED.url,
                columns = EXCLUDED.columns, rows = EXCLUDED.rows, error = EXCLUDED.error,
                screenshot = EXCLUDED.screenshot, probed_at = CURRENT_TIMESTAMP
        """, (_canonical(project_id), menu[:255], json.dumps(pool.get("path") or [], ensure_ascii=False),
              pool.get("url") or "", json.dumps(pool.get("columns") or [], ensure_ascii=False),
              json.dumps(pool.get("rows") or [], ensure_ascii=False), pool.get("error") or "", pool.get("screenshot") or ""))
        conn.commit()
    finally:
        conn.close()


_READ_TABLES_JS = r"""() => {
  const vis = el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const txt = el => (el.innerText || el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 120);
  const lines = el => (el.innerText || el.textContent || '').split('\n').map(x => x.replace(/\s+/g, ' ').trim()).filter(Boolean);
  // Leaf column names of a header with grouped rows (rowspan / colspan)
  const leafHeaders = thead => {
    const grid = [];
    [...thead.querySelectorAll('tr')].forEach((tr, ri) => {
      grid[ri] = grid[ri] || [];
      let ci = 0;
      for (const c of tr.children) {
        while (grid[ri][ci] !== undefined) ci++;
        const rs = Math.max(1, +c.rowSpan || 1), cs = Math.max(1, +c.colSpan || 1);
        for (let r = 0; r < rs; r++) {
          grid[ri + r] = grid[ri + r] || [];
          for (let k = 0; k < cs; k++) grid[ri + r][ci + k] = txt(c);
        }
        ci += cs;
      }
    });
    return grid.length ? grid[grid.length - 1].map(h => h || '') : [];
  };
  const headerFor = t => {
    const own = t.querySelector('thead');
    if (own && own.querySelector('th, td')) return leafHeaders(own);
    // Ant Design / fixed-header grids put the header in a separate table next to the body
    const box = t.closest('.ant-table, .ant-table-container, .rc-table, [class*=table-container], [class*=TableContainer]');
    const sib = box && [...box.querySelectorAll('table')].find(x => x !== t && x.querySelector('thead th'));
    return sib ? leafHeaders(sib.querySelector('thead')) : [];
  };
  const out = [];
  for (const t of document.querySelectorAll('table')) {
    if (!vis(t)) continue;
    let headers = headerFor(t);
    let rows = [...t.querySelectorAll('tbody tr')].filter(vis)
      .filter(r => !/measure-row|placeholder/.test(r.className || ''))
      .map(r => [...r.querySelectorAll('td, th')].map(c => ({ t: txt(c), l: lines(c) })));
    if (!headers.length && rows.length) headers = rows.shift().map(c => c.t);
    // "Vessel Name / Voyage No. / RCN No." with one value per line -> three columns
    const first = rows[0] || [];
    const off = Math.max(0, first.length - headers.length);
    const plan = headers.map((h, i) => {
      const parts = h.split(/\s+\/\s+/).map(x => x.trim()).filter(Boolean);
      const cell = first[i + off];
      return parts.length > 1 && cell && cell.l.length === parts.length ? parts : null;
    });
    const outHeaders = [];
    headers.forEach((h, i) => plan[i] ? outHeaders.push(...plan[i]) : outHeaders.push(h));
    const outRows = rows.map(r => {
      const cells = r.slice(Math.max(0, r.length - headers.length));
      const o = [];
      headers.forEach((h, i) => {
        const c = cells[i] || { t: '', l: [] };
        // "Voy. KJ005M" under "Voyage No." -> "KJ005M" (a prefix that abbreviates the column's own name)
        const unprefix = (v, name) => { const m = /^([A-Za-z]{2,5})\.\s+(.+)$/.exec(v || '');
          return m && name.toLowerCase().startsWith(m[1].toLowerCase()) ? m[2] : v; };
        if (plan[i]) plan[i].forEach((name, k) => o.push(c.l.length === plan[i].length ? unprefix(c.l[k], name) : (k ? '' : c.t)));
        else o.push(c.t);
      });
      return o;
    });
    out.push({ headers: outHeaders, rows: outRows.slice(0, 40) });
  }
  for (const g of document.querySelectorAll('[role=grid], [role=treegrid], [role=table]')) {
    if (g.tagName === 'TABLE' || !vis(g)) continue;
    const headers = [...g.querySelectorAll('[role=columnheader]')].map(txt);
    const rows = [...g.querySelectorAll('[role=row]')]
      .map(r => [...r.querySelectorAll('[role=gridcell], [role=cell]')].map(txt)).filter(r => r.length);
    out.push({ headers, rows: rows.slice(0, 40) });
  }
  return out;
}"""


def pick_table(tables: list) -> dict:
    """The table with the most non-empty data rows, as {columns, rows: [{column: value}]}."""
    best, best_score = None, 0
    for t in tables or []:
        headers = [h or f"คอลัมน์ {i + 1}" for i, h in enumerate(t.get("headers") or [])][:40]
        rows = [r for r in (t.get("rows") or []) if any(str(c).strip() for c in r)]
        if not headers or not rows:
            continue
        score = len(rows) * 10 + len(headers)
        if score > best_score:
            best, best_score = (headers, rows), score
    if not best:
        return {"columns": [], "rows": []}
    headers, rows = best
    out = []
    for r in rows[:PROBE_ROWS]:
        # Grids often have a leading checkbox/action cell: align from the right when longer
        cells = r[-len(headers):] if len(r) > len(headers) else r
        out.append({headers[i]: str(cells[i]).strip() for i in range(min(len(headers), len(cells)))})
    # Checkbox and action-menu columns are empty in every row: they are no use as data
    headers = [h for h in headers if any(r.get(h) for r in out)]
    return {"columns": headers, "rows": [{h: r.get(h, "") for h in headers} for r in out]}


def _click_label(page, label: str) -> bool:
    import re as _re
    candidates = [
        page.get_by_role("link", name=label, exact=True),
        page.get_by_role("menuitem", name=label, exact=True),
        page.get_by_role("button", name=label, exact=True),
        page.get_by_role("tab", name=label, exact=True),
        page.get_by_role("treeitem", name=label, exact=True),
        page.get_by_text(label, exact=True),
        page.get_by_text(_re.compile(r"^\s*" + _re.escape(label) + r"\s*$", _re.I)),
    ]
    short = _re.sub(r"\s*\(.*?\)\s*$", "", label).strip()
    if short and short != label:
        candidates.append(page.get_by_text(short, exact=True))
    # Documents often name menus a little differently from the screen:
    # "Inbound" -> "Inbound (VSED)", "Master Sea Cargo Manifest" -> "Master Sea Cargo Manifest (Inbound)",
    # "E-manifest" -> "Manifest"
    candidates.append(page.get_by_text(_re.compile(r"^\s*" + _re.escape(label) + r"\s*\([^)]*\)\s*$", _re.I)))
    if "-" in label:
        tail = label.split("-", 1)[1].strip()
        if len(tail) >= 4:
            candidates.append(page.get_by_text(_re.compile(r"^\s*" + _re.escape(tail) + r"\s*$", _re.I)))
    for loc in candidates:
        try:
            for i in range(min(loc.count(), 6)):
                el = loc.nth(i)
                if el.is_visible():
                    el.click(timeout=5000)
                    page.wait_for_timeout(700)
                    return True
        except Exception:
            continue
    return False


class LoginError(RuntimeError):
    """The test account could not sign in: no menu can be probed."""


def _login(page, base_url: str, user: str, password: str) -> None:
    page.goto(base_url, wait_until="domcontentloaded", timeout=45000)
    pw = page.locator('input[type="password"]').first
    try:
        pw.wait_for(state="visible", timeout=8000)
    except Exception:
        return   # already signed in, or no login page
    page.locator('input[type="email"], input[type="text"], input[name*="user" i], input[id*="user" i]').first.fill(user)
    pw.fill(password)
    submit = page.locator('button[type="submit"], input[type="submit"]').first
    if submit.count():
        submit.click()
    else:
        pw.press("Enter")
    try:
        pw.wait_for(state="hidden", timeout=20000)
    except Exception:
        raise LoginError("ล็อกอินด้วยบัญชีทดสอบไม่สำเร็จ ตรวจ Username / Password ที่บันทึกใน Phase 3")
    try:
        page.wait_for_load_state("networkidle", timeout=8000)
    except Exception:
        pass


def probe_one_menu(page, base_url: str, path: list, user: str, password: str) -> dict:
    """Open a menu by its path from the start page (logging in again if the login form is
    back), press Search, and read the result table."""
    import re as _re
    _login(page, base_url, user, password)
    try:
        page.wait_for_load_state("networkidle", timeout=8000)
    except Exception:
        pass
    clicked = []
    for i, label in enumerate(path):
        if _click_label(page, label):
            clicked.append(label)
        elif i == len(path) - 1:
            raise RuntimeError(f"หาเมนู '{label}' ไม่เจอ (คลิกได้: {' > '.join(clicked) or 'ไม่มี'})")
    try:
        page.wait_for_load_state("networkidle", timeout=8000)
    except Exception:
        pass
    search = page.get_by_role("button", name=_re.compile(r"^\s*(ค้นหา|search|ค้นหาข้อมูล)\s*$", _re.I))
    try:
        if search.count() and search.first.is_visible():
            search.first.click(timeout=5000)
            page.wait_for_load_state("networkidle", timeout=10000)
    except Exception:
        pass
    try:
        page.wait_for_function("() => document.querySelectorAll('tbody tr td, [role=gridcell], [role=cell]').length > 0",
                               timeout=10000)
    except Exception:
        pass
    table = pick_table(page.evaluate(_READ_TABLES_JS))
    return {"url": page.url, "clicked": clicked, **table}


def _probe_creds(project_id: str):
    base = os.environ.get("SPECTRA_TEST_BASE_URL", "").strip()
    if not base:
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute("SELECT default_base_url FROM projects WHERE project_id = %s::uuid", (_canonical(project_id),))
            row = cur.fetchone()
            conn.close()
            base = (row[0] or "").strip() if row else ""
        except Exception:
            base = ""
    import test_account_store   # saved for the project's site in Phase 3, else backend .env
    acc = test_account_store.resolve(project_id, base)
    return base, acc["username"], acc["password"]


def probe_credentials_status(project_id: str) -> dict:
    base, user, password = _probe_creds(project_id)
    return {"base_url": base, "has_credentials": bool(user and password), "has_base_url": bool(base)}


def _slug(s: str) -> str:
    return (re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").lower() or "menu")[:50]


def _run_probe(job: dict, base_url: str, user: str, password: str, menus: list) -> None:
    from playwright.sync_api import sync_playwright
    from agent_playwright_automation import install_playwright_ssrf_guard
    shot_dir = os.path.join(PROBE_DIR, job["project_id"])
    os.makedirs(shot_dir, exist_ok=True)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                context = browser.new_context(viewport={"width": 1440, "height": 900}, ignore_https_errors=True)
                page = context.new_page()
                install_playwright_ssrf_guard(page)
                job["phase"] = "login"
                for m in job["menus"]:
                    if job.get("stop"):
                        m["status"] = "stopped"
                        continue
                    m["status"] = "running"
                    job["phase"] = m["menu"]
                    pool = {"path": m["path"], "url": "", "columns": [], "rows": [], "error": "", "screenshot": ""}
                    try:
                        if not m["path"]:
                            raise RuntimeError("ไม่พบเส้นทางเมนูในขั้นตอนของ Test Case (เช่น 'ไปที่เมนู A > B')")
                        res = probe_one_menu(page, base_url, m["path"], user, password)
                        pool.update({"url": res["url"], "columns": res["columns"], "rows": res["rows"]})
                        m["clicked"] = res["clicked"]
                        if not res["rows"]:
                            pool["error"] = "เปิดเมนูได้ แต่ไม่พบตารางผลลัพธ์ที่มีข้อมูล"
                    except LoginError:
                        raise
                    except Exception as e:
                        pool["error"] = str(e).split("\n")[0][:300]
                    try:
                        name = f"{_slug(m['menu'])}.png"
                        page.screenshot(path=os.path.join(shot_dir, name), full_page=False)
                        pool["screenshot"] = name
                    except Exception:
                        pass
                    _save_pool(job["project_id"], m["menu"], pool)
                    m.update({"status": "error" if pool["error"] and not pool["rows"] else "done",
                              "rows_found": len(pool["rows"]), "error": pool["error"], "screenshot": pool["screenshot"]})
            finally:
                browser.close()
        job["status"] = "stopped" if job.get("stop") else "done"
    except Exception as e:
        logger.warning(f"Data probe failed: {e}")
        job["status"] = "error"
        job["error"] = str(e).split("\n")[0][:300]
        for m in job["menus"]:
            if m["status"] in ("pending", "running"):
                m["status"] = "error"
                m["error"] = m.get("error") or job["error"]
    job["finished_at"] = datetime.now().isoformat(timespec="seconds")
    job["phase"] = ""


def start_probe(project_id: str, menu_names: list, started_by: str = "") -> dict:
    pid = _canonical(project_id)
    base, user, password = _probe_creds(pid)
    if not (user and password):
        raise ValueError("ยังไม่มีบัญชีทดสอบ: ใส่ Username / Password ของเว็บที่จะทดสอบใน Phase 3 (ระบบบันทึกให้) หรือตั้ง SPECTRA_TEST_USERNAME / PASSWORD ใน backend/.env")
    if not base:
        raise ValueError("ยังไม่มี URL ของระบบทดสอบ ตั้ง SPECTRA_TEST_BASE_URL หรือ Target Site ของโปรเจกต์ก่อน")
    from agent_playwright_automation import validate_navigation_url
    base = validate_navigation_url(base)
    known = {m["menu"]: m for m in probe_menus(pid)}
    chosen = [known[n] for n in menu_names if n in known] or [m for m in known.values() if m["needs_data"]]
    if not chosen:
        raise ValueError("ไม่มีเมนูที่ต้องหาข้อมูล")
    with _PROBE_LOCK:
        for j in _PROBE_JOBS.values():
            if j["status"] == "running":
                raise RuntimeError(j["job_id"])
        job = {"job_id": uuid.uuid4().hex, "project_id": pid, "status": "running", "phase": "start",
               "started_at": datetime.now().isoformat(timespec="seconds"), "finished_at": "", "error": "",
               "started_by": started_by,
               "menus": [{"menu": m["menu"], "path": m["path"], "status": "pending", "rows_found": 0, "error": "",
                          "clicked": [], "screenshot": ""} for m in chosen]}
        _PROBE_JOBS[job["job_id"]] = job
        for old in sorted(_PROBE_JOBS.values(), key=lambda j: j["started_at"])[:-10]:
            _PROBE_JOBS.pop(old["job_id"], None)
    threading.Thread(target=_run_probe, args=(job, base, user, password, chosen), daemon=True).start()
    return job


def get_probe(job_id: str, project_id: str) -> Optional[dict]:
    if not _JOB_ID_RE.match(str(job_id or "")):
        return None
    try:
        pid = _canonical(project_id)
    except Exception:
        return None
    job = _PROBE_JOBS.get(job_id)
    return job if job and job["project_id"] == pid else None


def probe_screenshot_path(project_id: str, menu: str) -> Optional[str]:
    pool = load_probe_pools(project_id).get(menu)
    if not pool or not pool.get("screenshot"):
        return None
    d = os.path.realpath(os.path.join(PROBE_DIR, _canonical(project_id)))
    p = os.path.realpath(os.path.join(d, os.path.basename(pool["screenshot"])))
    if os.path.commonpath([d, p]) != d or not os.path.isfile(p):
        return None
    return p


# ------------------------------------------------------------------------------------------
# Suggestions from probed rows
# ------------------------------------------------------------------------------------------

def _norm(s) -> str:
    return re.sub(r"[^a-z0-9ก-๙]", "", str(s).lower())


_SYNONYMS = [
    {"vessel", "vesselname", "ชื่อเรือ", "shipname", "เรือ"},
    {"voyage", "voyageno", "voy", "voyno", "เที่ยวเรือ"},
    {"container", "containerno", "containernumber", "เลขตู้", "ตู้"},
    {"rcn", "rcnno"},
    {"refno", "referenceno", "ref", "reference", "เลขที่อ้างอิง", "manifestid", "manifestno"},
    {"bl", "blno", "billoflading", "hbl", "mbl"},
    {"booking", "bookingno"},
    {"callsign", "callsignno"},
    {"port", "portcode", "ท่าเรือ"},
    {"eta", "estimatedarrival", "arrivaldate", "วันที่เรือเข้า"},
]


def _strip_no(n: str) -> str:
    """'rcnno' / 'rcnnumber' / 'rcnid' -> 'rcn' so "RCN" and "RCN No." are the same column."""
    return re.sub(r"(no|number|id)$", "", n) or n


_ID_LIKE_RE = re.compile(r"[A-Za-zก-๙]|\d{5,}")


def looks_like_identifier(value) -> bool:
    """A real reference / B/L / RCN value, not a count ('0', '10'), a dash or a blank."""
    v = str(value or "").strip()
    return bool(v) and v not in ("-", "—", "N/A") and bool(_ID_LIKE_RE.search(v))


def match_column(key: str, columns: list) -> Optional[str]:
    nk = _norm(key)
    if not nk:
        return None
    best, best_score = None, 0
    syn = next((g for g in _SYNONYMS if nk in g), set())
    for col in columns:
        nc = _norm(col)
        if not nc:
            continue
        if nc == nk or _strip_no(nc) == _strip_no(nk):
            score = 3
        elif nc in syn:
            score = 2
        elif len(nk) >= 3 and len(nc) >= 3 and (nk in nc or nc in nk):
            score = 1
        else:
            score = 0
        if score > best_score:
            best, best_score = col, score
    return best


# ------------------------------------------------------------------------------------------
# Row rules: which probed rows may be used as Test Data (business rules the table cannot tell,
# e.g. "ETA not older than 48 hours", "Status is Draft", "Port of Discharge is not THBKK")
# ------------------------------------------------------------------------------------------

RULE_OPS = {
    "not_older_than_hours": "วันที่ไม่เก่ากว่า (ชั่วโมง)",
    "future": "วันที่ยังไม่ถึง (อนาคต)",
    "equals": "เท่ากับ",
    "not_equals": "ไม่เท่ากับ",
    "contains": "มีคำว่า",
    "not_contains": "ไม่มีคำว่า",
}
MAX_RULES = 10
_DATE_RES = [
    (re.compile(r"(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T](\d{1,2}):(\d{2}))?"), "ymd"),
    (re.compile(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})(?:\s+(\d{1,2}):(\d{2}))?"), "dmy"),
]


def parse_date_in(text) -> Optional[datetime]:
    """The first date (and time) written in a cell, e.g. "ETD 19/12/2026 17:00:00" or "2026-12-19".
    Day-first for d/m/y. Buddhist years (> 2400) are converted."""
    t = str(text or "")
    found = []
    for rx, kind in _DATE_RES:
        m = rx.search(t)
        if m:
            found.append((m.start(), m, kind))
    if not found:
        return None
    _, m, kind = min(found, key=lambda x: x[0])
    g = m.groups()
    y, mo, d = (int(g[0]), int(g[1]), int(g[2])) if kind == "ymd" else (int(g[2]), int(g[1]), int(g[0]))
    if y > 2400:
        y -= 543
    try:
        return datetime(y, mo, d, int(g[3] or 0), int(g[4] or 0))
    except ValueError:
        return None


def clean_rules(rules) -> list:
    """Keep only well-formed rules: {column, op, value}."""
    out = []
    for r in rules if isinstance(rules, list) else []:
        if not isinstance(r, dict):
            continue
        col, op, val = str(r.get("column") or "").strip(), str(r.get("op") or ""), str(r.get("value") or "").strip()
        if not col or op not in RULE_OPS or len(col) > 120 or len(val) > 200:
            continue
        if op == "not_older_than_hours":
            try:
                val = f"{max(0, min(24 * 3650, float(val))):g}"
            except ValueError:
                continue
        elif op != "future" and not val:
            continue
        out.append({"column": col, "op": op, "value": "" if op == "future" else val})
    return out[:MAX_RULES]


def row_passes(row: dict, rules: list, now: Optional[datetime] = None) -> bool:
    """True when the probed row meets every rule. A rule on a missing column or an unreadable
    date fails, so a row is never suggested on a guess."""
    now = now or datetime.now()
    for r in rules or []:
        cell = row.get(r.get("column"))
        text, op, val = str(cell if cell is not None else ""), r.get("op"), str(r.get("value") or "")
        if op in ("not_older_than_hours", "future"):
            when = parse_date_in(text)
            if when is None:
                return False
            limit = now if op == "future" else now.timestamp() - float(val or 0) * 3600
            if (when < now) if op == "future" else (when.timestamp() < limit):
                return False
        elif op == "equals" and _norm(text) != _norm(val):
            return False
        elif op == "not_equals" and _norm(text) == _norm(val):
            return False
        elif op == "contains" and val.lower() not in text.lower():
            return False
        elif op == "not_contains" and val.lower() in text.lower():
            return False
    return True


def describe_rules(rules: list) -> str:
    parts = []
    for r in rules or []:
        if r.get("op") == "not_older_than_hours":
            parts.append(f"{r['column']} ไม่เก่ากว่า {r.get('value')} ชั่วโมง")
            continue
        label = RULE_OPS.get(r.get("op"), r.get("op"))
        parts.append(f"{r['column']} {label}" + (f" {r['value']}" if r.get("value") else ""))
    return " และ ".join(parts)


def save_menu_rules(project_id: str, menu: str, rules) -> list:
    """Store the row rules of a probed menu. Returns the rules kept."""
    rules = clean_rules(rules)
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO qa_automation_data_probes (project_id, menu, rules) VALUES (%s::uuid, %s, %s::jsonb)
            ON CONFLICT (project_id, menu) DO UPDATE SET rules = EXCLUDED.rules
        """, (_canonical(project_id), str(menu)[:255], json.dumps(rules, ensure_ascii=False)))
        conn.commit()
    finally:
        conn.close()
    return rules


_VARIANT_SUFFIX_RE = re.compile(r"[\s_-]*(ใหม่|เดิม|อื่น|ที่\s*\d+|new|old|other|\d+)$", re.I)


def suggestions_for_project(project_id: str, cases: Optional[list] = None) -> dict:
    """{tc_id: {menu, row, values: {key: real value}, old: {key: document value}}} for cases that
    need real data and have a probed menu with matching columns. Values come from one row."""
    pid = _canonical(project_id)
    cases = cases if cases is not None else load_test_cases(pid)
    ready = readiness_for_project(pid, cases)["cases"]
    pools = load_probe_pools(pid)
    from agent_playwright_automation import _case_menu
    out = {}
    for tc in cases:
        tc_id = str(tc.get("tc_id") or "")
        if ready.get(tc_id, {}).get("status") != "needs_data":
            continue
        data = parse_test_data(tc.get("test_data"))
        keys = ready.get(tc_id, {}).get("need_keys") or [k for k in data if _is_ident_key(k, data[k])]
        if not keys:
            continue
        # The case's own menu first; cross-menu cases (E2E, common) may find their data elsewhere
        own = _case_menu(tc)
        best = None
        for pool in sorted(pools.values(), key=lambda p: p["menu"] != own):
            if not pool.get("rows"):
                continue
            wanted = {k: match_column(k, pool["columns"]) for k in keys}
            # a column of counts ("B/L": 0, 10) is not where B/L numbers live
            wanted = {k: c for k, c in wanted.items()
                      if c and any(looks_like_identifier(r.get(c)) for r in pool["rows"])}
            if not wanted or (best and len(wanted) <= len(best[1])):
                continue
            rules = pool.get("rules") or []
            idxs = [i for i, r in enumerate(pool["rows"])
                    if row_passes(r, rules) and all(looks_like_identifier(r.get(c)) for c in wanted.values())]
            if idxs:
                best = (pool, wanted, idxs)
            if best and len(best[1]) == len(keys):
                break
        if not best:
            continue
        pool, wanted, idxs = best
        # "RCN ใหม่" / "RCN เดิม": the same column as "RCN", but it must be another real value
        variants = {}
        for k in keys:
            base = _VARIANT_SUFFIX_RE.sub("", k).strip()
            if k not in wanted and base and base != k:
                c = wanted.get(next((w for w in wanted if _norm_key(w) == _norm_key(base)), ""), "") \
                    or match_column(base, pool["columns"])
                if c:
                    variants[k] = c
        cands, seen = [], set()
        for i in idxs:   # other real rows to try when the first one does not work in a run
            vals = {k: str(pool["rows"][i][c]).strip() for k, c in wanted.items()}
            for k, c in variants.items():
                used = {v for w, v in vals.items() if wanted.get(w) == c or variants.get(w) == c}
                other = next((str(r.get(c)).strip() for j, r in enumerate(pool["rows"])
                              if j in idxs and looks_like_identifier(r.get(c))
                              and str(r.get(c)).strip() not in used), None)
                if other:
                    vals[k] = other
            key = tuple(sorted(vals.items()))
            if key not in seen:
                seen.add(key)
                cands.append({"row": i + 1, "values": vals})
            if len(cands) >= 3:
                break
        values = cands[0]["values"]
        missing = [k for k in keys if k not in values]
        note = ""
        if any(k in variants for k in missing):
            note = "ข้อมูลที่สำรวจจากเมนูนี้มีค่าเดียว ไม่มีค่าอื่นให้ใช้เป็น " + ", ".join(k for k in missing if k in variants)
        elif missing:
            note = f"ไม่พบคอลัมน์ของ {', '.join(missing)} ในข้อมูลที่สำรวจจากเมนู {pool['menu']}"
        changes = any(data.get(k, "") != v for k, v in values.items())
        out[tc_id] = {"menu": pool["menu"], "row": cands[0]["row"], "candidates": cands,
                      "values": values, "columns": {**wanted, **{k: c for k, c in variants.items() if k in values}},
                      "old": {k: data.get(k, "") for k in values},
                      "missing": missing, "missing_note": note,
                      "changes": changes,
                      # apply_suggestions only acts when there is a new value, or nothing is missing
                      "actionable": bool(changes or not missing),
                      "rules": describe_rules(pool.get("rules") or [])}
    return out


def apply_suggestions(project_id: str, tc_ids: list, updated_by: str = "") -> list:
    """Put the suggested real values into each case's Test Data and mark it ready."""
    from agent_playwright_automation import update_project_test_case
    pid = _canonical(project_id)
    cases = load_test_cases(pid)
    sugg = suggestions_for_project(pid, cases)
    applied = []
    for tc in cases:
        tc_id = str(tc.get("tc_id") or "")
        if tc_id not in tc_ids or tc_id not in sugg:
            continue
        s = sugg[tc_id]
        data = parse_test_data(tc.get("test_data"))
        if s.get("missing") and not s.get("changes"):
            continue   # nothing new to put in and a value is still missing: leave it as it is
        data.update(s["values"])
        new_text = format_test_data(data)
        ok, _ = update_project_test_case(pid, tc.get("id") or tc_id, {"test_data": new_text})
        if not ok:
            continue
        tc["test_data"] = new_text
        old = ", ".join(f"{k}={v}" for k, v in s["old"].items())
        if not s.get("missing"):   # ready only when every value the script reads is filled in
            set_readiness(pid, [tc_id], "ready", note=f"ข้อมูลจริงจากเมนู {s['menu']} แถว {s['row']} (เดิม {old})",
                          updated_by=updated_by, source="probe", cases=cases)
        applied.append({"tc_id": tc_id, "test_data": new_text, "missing": s.get("missing") or []})
    return applied


# ------------------------------------------------------------------------------------------
# What each test really uses when it runs, read from its spec
# ------------------------------------------------------------------------------------------

_TEST_START_RE = re.compile(r"""^\s*test(\.fixme|\.skip|\.only)?\s*\(\s*(['"`])\s*([A-Za-z0-9][A-Za-z0-9._-]*?-\d+[A-Za-z]?)\s*:""", re.M)
_HOOK_RE = re.compile(r"test\.beforeEach\s*\(")
_STR = r"""(?:'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)"|`([^`$]*)`)"""
_CLICK_RE = re.compile(r"getByRole\(\s*'(link|menuitem|button|tab|treeitem|menuitemcheckbox|option)'\s*,\s*\{\s*name:\s*" + _STR
                       + r"[^}]*\}\s*\)(?:\.first\(\)|\.nth\(\d+\))?\.click\(|getByText\(\s*" + _STR + r"[^)]*\)(?:\.first\(\))?\.click\(")
_FIELD_RE = re.compile(r"getBy(Label|Placeholder|TestId)\(\s*" + _STR + r"|getByRole\(\s*'(\w+)'\s*,\s*\{\s*name:\s*" + _STR
                       + r"|locator\(\s*" + _STR)
_ACTION_RE = re.compile(r"\.(fill|selectOption|setInputFiles|pressSequentially|type)\(\s*(.+?)\)\s*;?\s*$")
_TD_CALL_RE = re.compile(r"""td(File)?\(\s*['"]([^'"]+)['"]\s*,\s*['"]([^'"]+)['"]\s*\)""")
_ARRAY_RE = re.compile(r"(?:const|let)\s+(\w+)\s*=\s*\[([^\]]*)\]")
_CHECK_KINDS = {"columnheader": "หัวคอลัมน์", "button": "ปุ่ม", "link": "ลิงก์", "heading": "หัวข้อ", "cell": "ค่าในตาราง",
                "tab": "แท็บ", "textbox": "ช่องกรอก", "combobox": "ตัวเลือก", "dialog": "หน้าต่าง", "alert": "ข้อความแจ้งเตือน",
                "menuitem": "เมนู", "row": "แถว", "checkbox": "ช่องติ๊ก"}


def _s(m, start):
    """First non-empty string group of a _STR match starting at group index start."""
    for i in range(start, start + 3):
        if m.group(i) is not None:
            return m.group(i).replace("\\'", "'").replace('\\"', '"')
    return None


def _strings(text: str) -> list:
    return [_s(m, 1) for m in re.finditer(_STR, text)]


def _field_of(line: str) -> str:
    m = _FIELD_RE.search(line)
    if not m:
        return ""
    if m.group(1):
        return _s(m, 2) or ""
    if m.group(5):
        return _s(m, 6) or ""
    return _s(m, 9) or ""


def _segment_data(seg: str, data_cases: dict) -> dict:
    out = {"navigation": [], "inputs": [], "checks": []}
    arrays = {m.group(1): [x for x in _strings(m.group(2)) if x] for m in _ARRAY_RE.finditer(seg)}
    loops = {m.group(1): m.group(2) for m in re.finditer(r"for\s*\(\s*const\s+(\w+)\s+of\s+(\w+)\s*\)", seg)}
    seen_checks = set()

    def add_check(kind, text):
        key = (kind, text)
        if text and key not in seen_checks:
            seen_checks.add(key)
            out["checks"].append({"kind": kind, "text": text})

    for line in seg.split("\n"):
        line = line.replace("\r", "")
        code = line.split("//")[0] if "://" not in line else line
        if not code.strip():
            continue
        for m in _CLICK_RE.finditer(code):
            label = _s(m, 2) if m.group(1) else _s(m, 5)
            if label:
                out["navigation"].append(label)
        a = _ACTION_RE.search(code)
        if a:
            arg = a.group(2).strip()
            field = _field_of(code[:a.start()])
            tdm = _TD_CALL_RE.search(arg)
            if tdm:
                value = (data_cases.get(tdm.group(2)) or {}).get(tdm.group(3))
                if value is None:
                    row = data_cases.get(tdm.group(2)) or {}
                    value = next((v for k, v in row.items() if _norm(k) == _norm(tdm.group(3))), None)
                out["inputs"].append({"field": field, "value": value if value is not None else "",
                                      "source": "file" if tdm.group(1) else "td", "key": tdm.group(3),
                                      "missing": value is None})
            else:
                lits = _strings(arg)
                if lits and lits[0] is not None and re.match(r"^\s*['\"`\[]", arg):
                    out["inputs"].append({"field": field, "value": ", ".join(x for x in lits if x is not None),
                                          "source": "file" if a.group(1) == "setInputFiles" else "literal", "key": ""})
                else:
                    out["inputs"].append({"field": field, "value": arg[:60], "source": "variable", "key": ""})
        if "expect(" in code:
            before_n = len(out["checks"])
            _line_checks(code, add_check, arrays, loops)
            if len(out["checks"]) == before_n:   # nothing readable: show the expectation as written
                m = re.search(r"expect\((.+?)\)\s*(\.not)?\.(to\w+)\(([^;]*)\)", code)
                if m:
                    subject = re.sub(r"^page\.", "", m.group(1).strip())[:70]
                    add_check("ตรวจ", f"{subject} {'not ' if m.group(2) else ''}{m.group(3)}({m.group(4).strip()[:40]})")
    return out


def _line_checks(code, add_check, arrays, loops):
    """Readable checks on one expect(...) line: element names, texts, values."""
    role = re.search(r"getByRole\(\s*'(\w+)'\s*,\s*\{\s*name:\s*(\w+)\s*[,}]", code)
    if role and role.group(2) in loops:
        for t in arrays.get(loops[role.group(2)], []):
            add_check(_CHECK_KINDS.get(role.group(1), role.group(1)), t)
        return
    text_var = re.search(r"getByText\(\s*(\w+)\s*[,)]", code)
    if text_var and text_var.group(1) in loops:
        for t in arrays.get(loops[text_var.group(1)], []):
            add_check("ข้อความ", t)
        return
    for m in re.finditer(r"getByRole\(\s*'(\w+)'\s*,\s*\{\s*name:\s*" + _STR, code):
        add_check(_CHECK_KINDS.get(m.group(1), m.group(1)), _s(m, 2))
    for m in re.finditer(r"getBy(?:Text|Label|Placeholder)\(\s*" + _STR, code):
        add_check("ข้อความ" if "getByText" in m.group(0) else "ช่อง", _s(m, 1))
    for m in re.finditer(r"\.(toHaveText|toContainText|toHaveValue|toHaveURL|toHaveTitle)\(\s*" + _STR, code):
        add_check({"toHaveValue": "ค่าในช่อง", "toHaveURL": "URL", "toHaveTitle": "ชื่อหน้า"}.get(m.group(1), "ข้อความ"), _s(m, 2))
    for m in re.finditer(r"getBy(?:Text|Label)\(\s*(/[^/\n]+/[a-z]*)", code):
        add_check("ข้อความ (รูปแบบ)", m.group(1))
    for m in re.finditer(r"\.(toContain|toBe|toEqual|toMatch|toHaveAttribute)\(\s*" + _STR, code):
        add_check("ค่า", _s(m, 2))
    for m in re.finditer(r"expect\(\s*page\.locator\(\s*" + _STR, code):
        add_check("องค์ประกอบ (CSS)", _s(m, 1))
    for m in re.finditer(r"\.(toHaveValue|toHaveText|toHaveCount)\(\s*(/[^/]+/[a-z]*|\d+)", code):
        add_check({"toHaveCount": "จำนวน"}.get(m.group(1), "รูปแบบ"), m.group(2))


def run_data_from_specs(project_id: str, cases: Optional[list] = None) -> dict:
    """{tc_id: {file, line, fixme, start: login|openApp|'', navigation, inputs, checks}} from the
    current specs: what each test logs in with, clicks, types and checks when it runs."""
    pid = _canonical(project_id)
    d = project_tests_dir(pid)
    if not os.path.isdir(d):
        return {}
    cases = cases if cases is not None else load_test_cases(pid)
    data_cases = {str(tc["tc_id"]): parse_test_data(tc.get("test_data")) for tc in cases if tc.get("tc_id")}
    out = {}
    for name in sorted(os.listdir(d)):
        if not name.endswith(".spec.ts"):
            continue
        try:
            with open(os.path.join(d, name), encoding="utf-8", errors="replace", newline="") as fh:
                code = fh.read()   # keep line endings: line numbers count "\n" only, like editors do
        except OSError:
            continue
        starts = list(_TEST_START_RE.finditer(code))
        for i, m in enumerate(starts):
            tc_id = m.group(3)
            end = starts[i + 1].start() if i + 1 < len(starts) else len(code)
            body = code[m.start():end]
            # beforeEach hooks written above this test (same describe, or an outer one)
            before = code[:m.start()]
            hooks = []
            for h in _HOOK_RE.finditer(before):
                tail = before[h.start():]
                close = tail.find("\n  });")
                hooks.append(tail[: close if close > 0 else 600])
            # only the nearest describe's hook applies: the last one before the test
            hook = hooks[-1] if hooks else ""
            pre = _segment_data(hook, data_cases)
            own = _segment_data(body, data_cases)
            start = "login" if re.search(r"\blogin\(page\)", hook + body) else ("openApp" if re.search(r"\bopenApp\(page\)", hook + body) else "")
            out.setdefault(tc_id, {
                "file": name, "line": code.count("\n", 0, m.start()) + 1, "fixme": m.group(1) == ".fixme"
                or bool(re.search(r"test\.fixme\(\s*true", body)), "start": start,
                "navigation": pre["navigation"] + own["navigation"],
                "inputs": pre["inputs"] + own["inputs"], "checks": own["checks"] or pre["checks"],
                "expect_count": len(re.findall(r"\bexpect\s*\(", body)),
            })
            # literal values that differ from the Test Data of the same field (older scripts)
            row = data_cases.get(tc_id) or {}
            for inp in out[tc_id]["inputs"]:
                if inp["source"] == "literal" and inp["field"]:
                    k = next((k for k in row if _norm(k) == _norm(inp["field"])), None)
                    if k is None:
                        continue
                    a_val, b_val = str(row[k]).strip(), str(inp["value"]).strip()
                    if a_val not in b_val and b_val not in a_val:
                        inp["differs_from"] = row[k]
    return out
