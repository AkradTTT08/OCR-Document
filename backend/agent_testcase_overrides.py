"""
Expected Results adjusted to what the system really does (Phase 5 run history: "awaiting BA
confirmation" cases, where the Test Case expects a message or behaviour that the SRS does not ask for).

Two steps:
1. pending   - a tester adjusts the Expected Result in QA Automation. It is kept in its own table and
               laid over the Test Cases every time they are loaded (syncing them again from the Test
               Case document does not undo it). The Knowledge Management document is not changed.
2. confirmed - the BA confirms: the new Expected Result is written into the Test Case row of the
               project's Test Case document in Knowledge Management (re-chunked for search), so the
               document, a new analysis of it and QA Automation all say the same.
   Not confirmed (reject): the adjustment is dropped and the Test Case gets its old Expected Result back.
The previous Expected Result, the observed behaviour, the run it came from and who did what are kept.
"""

from __future__ import annotations

import threading
import logging
import os
import re
from typing import Optional

from db_ingestion import get_db_connection

logger = logging.getLogger(__name__)

_TC_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")
MAX_TEXT = 2000
_READY = False


def ensure_table() -> None:
    global _READY
    if _READY:
        return
    conn = get_db_connection()
    try:
        with conn:
            conn.cursor().execute("""
                CREATE TABLE IF NOT EXISTS qa_testcase_overrides (
                    project_id UUID NOT NULL,
                    tc_id TEXT NOT NULL,
                    expected_result TEXT NOT NULL,
                    previous_expected TEXT,
                    observed TEXT,
                    job_id TEXT,
                    updated_by TEXT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (project_id, tc_id)
                )
            """)
            cur = conn.cursor()
            for col in ("status TEXT DEFAULT 'pending'", "confirmed_by TEXT", "confirmed_at TIMESTAMP",
                        "doc_id UUID", "doc_name TEXT"):
                cur.execute(f"ALTER TABLE qa_testcase_overrides ADD COLUMN IF NOT EXISTS {col}")
        _READY = True
    finally:
        conn.close()


def get_overrides(project_id: str) -> dict:
    """{tc_id: row} of the project; {} when there are none or the table cannot be read."""
    try:
        ensure_table()
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            cur.execute("SELECT tc_id, expected_result, previous_expected, observed, job_id, updated_by, updated_at, "
                        "COALESCE(status, 'pending'), confirmed_by, confirmed_at, doc_name "
                        "FROM qa_testcase_overrides WHERE project_id = %s::uuid", (project_id,))
            iso = lambda v: v.isoformat(timespec="seconds") if v else None
            return {r[0]: {"expected_result": r[1], "previous_expected": r[2], "observed": r[3], "job_id": r[4],
                           "updated_by": r[5], "updated_at": iso(r[6]), "status": r[7], "confirmed_by": r[8],
                           "confirmed_at": iso(r[9]), "doc_name": r[10]}
                    for r in cur.fetchall()}
        finally:
            conn.close()
    except Exception as e:
        logger.warning("Test Case overrides not read: %s", e)
        return {}


def apply_overrides(project_id: str, test_cases: list, overrides: Optional[dict] = None) -> list:
    """Put the adjusted Expected Results into the loaded Test Cases (in place). Returns the tc_ids changed."""
    overrides = get_overrides(project_id) if overrides is None else overrides
    changed = []
    for tc in test_cases or []:
        ov = overrides.get(tc.get("tc_id") or "")
        if ov and tc.get("expected_result") != ov["expected_result"]:
            tc["expected_result"] = ov["expected_result"]
            changed.append(tc["tc_id"])
        if ov:
            tc["expected_adjusted"] = {k: ov.get(k) for k in ("previous_expected", "observed", "updated_by", "updated_at",
                                                              "status", "confirmed_by", "confirmed_at", "doc_name")}
    return changed


def follow_manual_edit(project_id: str, tc_id: str, expected_result: str) -> None:
    """The Expected Result of an adjusted Test Case was edited by hand (Phase 3): the adjustment takes
    the new text, so it does not put the old one back on the next load. Never raises."""
    try:
        if not expected_result or tc_id not in get_overrides(project_id):
            return
        conn = get_db_connection()
        try:
            with conn:
                conn.cursor().execute("UPDATE qa_testcase_overrides SET expected_result = %s, updated_at = CURRENT_TIMESTAMP "
                                      "WHERE project_id = %s::uuid AND tc_id = %s",
                                      (str(expected_result)[:MAX_TEXT], project_id, tc_id))
        finally:
            conn.close()
    except Exception as e:
        logger.warning("Adjusted Expected Result of %s not updated: %s", tc_id, e)


def _current_test_case(project_id: str, tc_id: str) -> Optional[dict]:
    from agent_playwright_automation import get_or_extract_project_test_cases
    ok, res = get_or_extract_project_test_cases(project_id, force_refresh=False)
    tcs = res.get("test_cases", []) if ok and isinstance(res, dict) else []
    return next((t for t in tcs if t.get("tc_id") == tc_id), None)


def save_override(project_id: str, tc_id: str, expected_result: str, observed: str = "",
                  job_id: str = "", updated_by: str = "") -> dict:
    """Keep the adjusted Expected Result and write it into the Test Case. Raises ValueError (Thai)."""
    expected_result = str(expected_result or "").strip()[:MAX_TEXT]
    if not _TC_ID_RE.match(str(tc_id or "")):
        raise ValueError("รหัส Test Case ไม่ถูกต้อง")
    if not expected_result:
        raise ValueError("ยังไม่ได้ใส่ Expected Result ใหม่")
    tc = _current_test_case(project_id, tc_id)
    if not tc:
        raise ValueError(f"ไม่พบ Test Case {tc_id} ในโปรเจกต์นี้")
    previous = (tc.get("expected_adjusted") or {}).get("previous_expected") or tc.get("expected_result") or ""
    ensure_table()
    conn = get_db_connection()
    try:
        with conn:
            conn.cursor().execute("""
                INSERT INTO qa_testcase_overrides (project_id, tc_id, expected_result, previous_expected, observed,
                    job_id, updated_by, updated_at)
                VALUES (%s::uuid, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
                ON CONFLICT (project_id, tc_id) DO UPDATE SET expected_result = EXCLUDED.expected_result,
                    observed = EXCLUDED.observed, job_id = EXCLUDED.job_id, updated_by = EXCLUDED.updated_by,
                    updated_at = CURRENT_TIMESTAMP, status = 'pending', confirmed_by = NULL, confirmed_at = NULL
            """, (project_id, tc_id, expected_result, previous, str(observed or "")[:MAX_TEXT],
                  str(job_id or "")[:40], str(updated_by or "")[:120]))
    finally:
        conn.close()
    from agent_playwright_automation import update_project_test_case
    update_project_test_case(project_id, tc_id, {"expected_result": expected_result})
    logger.info("Expected Result of %s adjusted to the system's behaviour by %s", tc_id, updated_by or "-")
    return {"tc_id": tc_id, "expected_result": expected_result, "previous_expected": previous}


def suggest_expected(project_id: str, tc_id: str, observed: str, note: str = "") -> dict:
    """The Test Case's Expected Result now, and one rewritten to match what the system did (Gemini)."""
    if not _TC_ID_RE.match(str(tc_id or "")):
        raise ValueError("รหัส Test Case ไม่ถูกต้อง")
    tc = _current_test_case(project_id, tc_id)
    if not tc:
        raise ValueError(f"ไม่พบ Test Case {tc_id} ในโปรเจกต์นี้")
    current = tc.get("expected_result") or ""
    out = {"tc_id": tc_id, "title": tc.get("title") or "", "current_expected": current,
           "previous_expected": (tc.get("expected_adjusted") or {}).get("previous_expected") or "",
           "observed": observed, "suggestion": "", "ai": False}
    if not observed:
        # nothing recorded of what the system did: the AI would only guess
        out["why_empty"] = ("รอบนี้ไม่มีบันทึกว่าระบบทำอะไรจริง (เช่น test หยุดก่อนถึงขั้นตรวจ) — AI จึงยังเขียน Expected Result ใหม่ไม่ได้ "
                            "· รันข้อนี้ใหม่ให้ถึงขั้นตรวจก่อน หรือพิมพ์ Expected Result เองจากหน้าจอจริง")
        return out
    steps = "\n".join(str(s) for s in (tc.get("test_steps") or [])[:12])
    prompt = f"""คุณเป็น QA ที่ปรับ Expected Result ของ Test Case ให้ตรงกับพฤติกรรมจริงของระบบ
ข้อนี้รอ BA ยืนยัน เพราะ Expected Result เดิมคาดข้อความหรือพฤติกรรมที่ SRS ไม่ได้กำหนดไว้

Test Case: {tc_id} — {tc.get('title') or ''}
ขั้นตอน:
{steps or '-'}
Test Data: {tc.get('test_data') or '-'}
Expected Result เดิม: {current or '-'}
เหตุที่ไม่ผ่าน: {note or '-'}
สิ่งที่ระบบทำจริง (บันทึกจากการรัน): {observed}

เขียน Expected Result ใหม่ 1–2 ประโยคภาษาไทย ในรูปแบบเดียวกับของเดิม บอกสิ่งที่ระบบทำจริงให้ตรวจได้
- ถ้าระบบแสดงข้อความ ให้ใส่ข้อความนั้นตรงตัวในเครื่องหมาย '...'
- ถ้าระบบไม่แสดงข้อความ ให้บอกพฤติกรรมที่เห็นแทน (เช่น ไม่รับค่า/ไม่นำค่าไปค้นหา/ปุ่มไม่ทำงาน)
- ไม่ใส่รายละเอียดทางเทคนิค เช่น JSON คำขอ ชื่อไฟล์ หรือรหัส locator
- คงส่วนของ Expected Result เดิมที่ไม่ขัดกับสิ่งที่ระบบทำจริง
ตอบเฉพาะข้อความ Expected Result ใหม่ ไม่ต้องมีคำอธิบาย"""
    try:
        from gemini_utils import call_gemini
        text, _ = call_gemini(prompt, model_name=os.environ.get("GEMINI_MODEL") or None,
                              temperature=0.2, max_output_tokens=600)
        text = re.sub(r"^\s*(Expected Result(?: ใหม่)?\s*[:：]\s*)", "", str(text or "").strip()).strip().strip('"')
        if text:
            out.update(suggestion=text[:MAX_TEXT], ai=True)
    except Exception as e:
        logger.warning("Expected Result suggestion failed for %s: %s", tc_id, e)
    if not out["suggestion"]:
        out["suggestion"] = f"{current} (ระบบจริง: {observed})".strip()
    return out


# ---------------------------------------------------------------------------
# BA confirmation: write into the Test Case document of Knowledge Management
# ---------------------------------------------------------------------------

_EXPECTED_HEADERS = ("expected result", "expected", "ผลที่คาดหวัง", "ผลลัพธ์ที่คาดหวัง")
_UPDATED_BY_HEADERS = ("updated by", "ผู้แก้ไข", "ผู้ปรับปรุง")


def _cells(line: str) -> list:
    """Cells of a markdown table row ('|' inside a cell is written '\\|')."""
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    return [c.strip() for c in re.split(r"(?<!\\)\|", body)]


def _cell_text(value: str) -> str:
    return str(value or "").strip().replace("|", "\\|").replace("\r\n", "\n").replace("\n", "<br>")


def replace_expected_in_markdown(markdown: str, tc_id: str, expected: str, updated_by: str = "") -> tuple:
    """(new markdown, old cell text) with the Expected Result of tc_id's table row replaced; raises ValueError."""
    lines = markdown.split("\n")
    for i, line in enumerate(lines):
        cells = _cells(line) if line.lstrip().startswith("|") else []
        if not cells or cells[0] != tc_id:
            continue
        header = None
        for j in range(i - 1, -1, -1):   # the table's header: the row above its |---| line
            if re.match(r"^\s*\|?\s*:?-{3,}", lines[j]) and j > 0:
                header = [h.lower() for h in _cells(lines[j - 1])]
                break
            if not lines[j].lstrip().startswith("|"):
                break
        if not header:
            raise ValueError("ไม่พบหัวตารางของแถว Test Case นี้ในเอกสาร")
        col = next((k for k, h in enumerate(header) if h in _EXPECTED_HEADERS), None)
        if col is None or col >= len(cells):
            raise ValueError("ไม่พบคอลัมน์ Expected Result ในตาราง Test Case ของเอกสาร")
        old = cells[col]
        cells[col] = _cell_text(expected)
        by = next((k for k, h in enumerate(header) if h in _UPDATED_BY_HEADERS), None)
        if by is not None and by < len(cells) and updated_by:
            cells[by] = _cell_text(updated_by)
        indent = line[: len(line) - len(line.lstrip())]
        lines[i] = indent + "| " + " | ".join(cells) + " |" + ("\r" if line.endswith("\r") else "")
        return "\n".join(lines), old
    raise ValueError(f"ไม่พบแถวของ {tc_id} ในตาราง Test Case ของเอกสาร")


def _find_test_case_doc(project_id: str, tc_id: str) -> Optional[tuple]:
    """(doc_id, filename, markdown) of the Knowledge Management Test Case document with tc_id's row."""
    from agent_1_ingestion import is_requirement_source
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("""SELECT doc_id, original_filename, doc_category, full_markdown_content FROM documents
                       WHERE project_id = %s::uuid AND COALESCE(status, 'Active') <> 'Deleted'
                         AND full_markdown_content LIKE %s ORDER BY created_at DESC""",
                    (project_id, f"%| {tc_id} |%"))
        for doc_id, name, category, text in cur.fetchall():
            if not is_requirement_source(category or ""):   # Test Case / UAT documents, not the SRS
                return str(doc_id), name, text or ""
        return None
    finally:
        conn.close()


def _set_status(project_id: str, tc_id: str, sql_set: str, params: tuple) -> None:
    conn = get_db_connection()
    try:
        with conn:
            conn.cursor().execute(f"UPDATE qa_testcase_overrides SET {sql_set} WHERE project_id = %s::uuid AND tc_id = %s",
                                  params + (project_id, tc_id))
    finally:
        conn.close()


# Confirm / reject read a whole Test Case document, change one row and save it back: two rows of the
# same document done at once would lose one change. The screen lets BA decide many rows without waiting,
# so the document edits queue here.
_DOC_LOCK = threading.Lock()


def confirm_override(project_id: str, tc_id: str, confirmed_by: str = "") -> dict:
    """BA confirmed: write the adjusted Expected Result into the Knowledge Management Test Case document."""
    with _DOC_LOCK:
        return _confirm_override(project_id, tc_id, confirmed_by)


def _confirm_override(project_id: str, tc_id: str, confirmed_by: str = "") -> dict:
    ov = get_overrides(project_id).get(tc_id)
    if not ov:
        raise ValueError(f"{tc_id} ไม่มี Expected Result ที่ปรับรอยืนยัน")
    if ov.get("status") == "confirmed":
        return {"tc_id": tc_id, "status": "confirmed", "doc_name": ov.get("doc_name")}
    found = _find_test_case_doc(project_id, tc_id)
    if not found:
        raise ValueError(f"ไม่พบเอกสาร Test Case ในคลังความรู้ที่มีแถวของ {tc_id} — ยืนยันได้เฉพาะ Test Case ที่มาจากเอกสารในคลังความรู้")
    doc_id, name, text = found
    new_text, old_cell = replace_expected_in_markdown(text, tc_id, ov["expected_result"], confirmed_by)
    from db_ingestion import update_markdown_document
    ok, msg = update_markdown_document(doc_id, new_markdown_text=new_text)
    if not ok:
        raise RuntimeError(f"แก้เอกสารไม่สำเร็จ: {msg}")
    _set_status(project_id, tc_id, "status = 'confirmed', confirmed_by = %s, confirmed_at = CURRENT_TIMESTAMP, "
                "doc_id = %s::uuid, doc_name = %s", (str(confirmed_by or "")[:120], doc_id, name))
    logger.info("BA confirmed the Expected Result of %s: written into %s by %s", tc_id, name, confirmed_by or "-")
    return {"tc_id": tc_id, "status": "confirmed", "doc_name": name, "doc_old_expected": old_cell.replace("<br>", "\n")}


def reject_override(project_id: str, tc_id: str, rejected_by: str = "") -> dict:
    """BA did not confirm: drop the adjustment and give the Test Case its previous Expected Result back
    (also in the document when the adjustment had already been written there)."""
    with _DOC_LOCK:
        return _reject_override(project_id, tc_id, rejected_by)


def _reject_override(project_id: str, tc_id: str, rejected_by: str = "") -> dict:
    ov = get_overrides(project_id).get(tc_id)
    if not ov:
        raise ValueError(f"{tc_id} ไม่มี Expected Result ที่ปรับไว้")
    previous = ov.get("previous_expected") or ""
    if ov.get("status") == "confirmed" and previous:
        found = _find_test_case_doc(project_id, tc_id)
        if found:
            new_text, _ = replace_expected_in_markdown(found[2], tc_id, previous, rejected_by)
            from db_ingestion import update_markdown_document
            ok, msg = update_markdown_document(found[0], new_markdown_text=new_text)
            if not ok:
                raise RuntimeError(f"คืนค่าในเอกสารไม่สำเร็จ: {msg}")
    conn = get_db_connection()
    try:
        with conn:
            conn.cursor().execute("DELETE FROM qa_testcase_overrides WHERE project_id = %s::uuid AND tc_id = %s",
                                  (project_id, tc_id))
    finally:
        conn.close()
    if previous:
        from agent_playwright_automation import update_project_test_case
        update_project_test_case(project_id, tc_id, {"expected_result": previous})
    logger.info("Adjusted Expected Result of %s not confirmed by %s: restored", tc_id, rejected_by or "-")
    return {"tc_id": tc_id, "status": "rejected", "expected_result": previous}
