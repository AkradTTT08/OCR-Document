"""
Phase 5 result export: the project's Test Case document, in its own Excel template, with the
result of a live run filled in.

The Test Case document the team uploaded is kept as Markdown (documents.full_markdown_content)
that still holds the template: project details, the "Execute Test" summary table and one
"## Sheet: Test Case <module>" table per module. This module rebuilds that workbook with the
same sheets, rows and columns, adds "Actual Result" and "Status" to every Test Case row from
the run (Pass / Fail / Blocked / Not Run, and in Thai how it passed or why it failed), fills the
Execute Test summary with the counts, and lets testcase_excel_styler give it the company layout.
"""

from __future__ import annotations

import logging
import os
import re
import tempfile
from collections import Counter
from datetime import datetime
from typing import Optional

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

from db_ingestion import get_db_connection

logger = logging.getLogger(__name__)

STATUS_PASS, STATUS_FAIL, STATUS_BLOCKED, STATUS_NOT_RUN = "Pass", "Fail", "Blocked", "Not Run"
STATUS_FILL = {
    STATUS_PASS: "C6EFCE", STATUS_FAIL: "FFC7CE", STATUS_BLOCKED: "FFEB9C", STATUS_NOT_RUN: "E7E6E6",
}
STATUS_COLOR = {
    STATUS_PASS: "006100", STATUS_FAIL: "9C0006", STATUS_BLOCKED: "9C5700", STATUS_NOT_RUN: "595959",
}
TC_HEADERS = ["Test Case ID", "Test Case Objective", "Test Step", "Test Data", "Test Type", "Expected Result",
              "Actual Result", "Status", "Remark", "Automate", "Req No.", "Platforms", "Updated By"]
_ANSI = re.compile(r"\x1b\[[0-9;]*m")


class ExportError(Exception):
    """Raised with a user-facing (Thai) message."""


# ---------------------------------------------------------------------------------------------
# Source document
# ---------------------------------------------------------------------------------------------

def find_source_document(project_id: str) -> tuple:
    """(file name, markdown) of the Test Case document the project's test cases came from."""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT source_doc, COUNT(*) FROM qa_automation_testcases
            WHERE project_id = %s::uuid AND source_doc IS NOT NULL
            GROUP BY source_doc ORDER BY COUNT(*) DESC
        """, (project_id,))
        for source, _ in cur.fetchall():
            m = re.match(r"^\[KB\]\s*(.+)$", source or "")
            if m:
                cur.execute("""
                    SELECT original_filename, full_markdown_content FROM documents
                    WHERE project_id = %s::uuid AND original_filename = %s AND (status = 'Active' OR status IS NULL)
                    ORDER BY created_at DESC LIMIT 1
                """, (project_id, m.group(1).strip()))
                row = cur.fetchone()
                if row and row[1]:
                    return row[0], row[1]
            m = re.match(r"^\[QA Doc Creation\]\s*(.+)$", source or "")
            if m:
                cur.execute("""
                    SELECT doc_name, markdown_content FROM qa_generated_documents
                    WHERE project_id = %s::uuid AND doc_name = %s ORDER BY created_at DESC LIMIT 1
                """, (project_id, m.group(1).strip()))
                row = cur.fetchone()
                if row and row[1]:
                    return row[0], row[1]
        cur.execute("""
            SELECT original_filename, full_markdown_content FROM documents
            WHERE project_id = %s::uuid AND (status = 'Active' OR status IS NULL)
              AND (doc_category ILIKE '%%test%%' OR original_filename ILIKE '%%test%%case%%')
            ORDER BY created_at DESC LIMIT 1
        """, (project_id,))
        row = cur.fetchone()
        if row and row[1]:
            return row[0], row[1]
    finally:
        conn.close()
    raise ExportError("ไม่พบเอกสาร Test Case ของโปรเจกต์นี้ (อัปโหลดเอกสาร Test Case ก่อน)")


# ---------------------------------------------------------------------------------------------
# Markdown -> template parts
# ---------------------------------------------------------------------------------------------

def _cells(line: str) -> list:
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    return [_clean_cell(c) for c in body.split("|")]


def _clean_cell(text: str) -> str:
    t = re.sub(r"<br\s*/?>", "\n", str(text or ""), flags=re.I)
    t = t.replace("**", "").replace("\\|", "|")
    return "\n".join(x.strip() for x in t.split("\n")).strip()


def _is_separator(line: str) -> bool:
    return bool(re.fullmatch(r"\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?", line.strip()))


def _tables(lines: list) -> list:
    """[(start_index, header, rows)] for every Markdown table in lines."""
    out, i = [], 0
    while i < len(lines):
        if lines[i].lstrip().startswith("|") and i + 1 < len(lines) and _is_separator(lines[i + 1]):
            header = _cells(lines[i])
            rows, j = [], i + 2
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                if not _is_separator(lines[j]):
                    rows.append(_cells(lines[j]))
                j += 1
            out.append((i, header, rows))
            i = j
        else:
            i += 1
    return out


def _meta(lines: list) -> dict:
    """**ชื่อ (English):** value lines -> {english or thai label: value}."""
    meta = {}
    for line in lines:
        m = re.match(r"^\s*\*\*(.+?)\*\*\s*(.*)$", line)
        if not m:
            continue
        label, value = m.group(1).rstrip(":").strip(), m.group(2).strip().lstrip(":").strip()
        if not value:
            continue
        eng = re.search(r"\(([^)]+)\)", label)
        meta[(eng.group(1) if eng else label).strip().lower()] = value
    return meta


def parse_test_case_markdown(md: str) -> dict:
    lines = md.splitlines()
    title = next((l[2:].strip() for l in lines if l.startswith("# ")), "Test Case")
    desc = next((l.lstrip("> ").strip() for l in lines if l.startswith(">")), "")
    meta = _meta(lines[:40])

    summary = []
    sheets = []
    heads = [(i, l) for i, l in enumerate(lines) if re.match(r"^#{2,3}\s", l)]
    bounds = [(i, l, heads[k + 1][0] if k + 1 < len(heads) else len(lines)) for k, (i, l) in enumerate(heads)]
    for start, head, end in bounds:
        part = lines[start + 1:end]
        name = re.sub(r"^#{2,3}\s*", "", head).strip()
        for _, header, rows in _tables(part):
            low = [h.lower() for h in header]
            if "ref #" in low and "module" in low:
                summary = [dict(zip(low, r)) for r in rows]
            elif "test case id" in low:
                sheet_name = re.sub(r"^sheet:\s*", "", name, flags=re.I).strip() or "Test Case"
                if not sheet_name.lower().startswith("test case"):
                    sheet_name = f"Test Case {sheet_name}"
                sheets.append({"name": sheet_name, "meta": _meta(part), "header": header,
                               "rows": [dict(zip(header, r)) for r in rows if any(r)]})
    if not sheets:
        raise ExportError("เอกสาร Test Case ไม่มีตารางที่มีคอลัมน์ Test Case ID")
    return {"title": title, "description": desc, "meta": meta, "summary": summary, "sheets": sheets}


# ---------------------------------------------------------------------------------------------
# Run result -> Status / Actual Result
# ---------------------------------------------------------------------------------------------

def _uniq(items: list, limit: int) -> list:
    seen, out = set(), []
    for x in items:
        x = re.sub(r"\s+", " ", str(x or "")).strip()
        if x and x not in seen:
            seen.add(x)
            out.append(x)
    return out[:limit]


def _error_lines(message: str) -> list:
    """The readable part of a Playwright error: the message and Expected / Received lines."""
    text = _ANSI.sub("", message or "")
    text = text.split("Call log:")[0]
    keep = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("at ") or line.startswith("- "):
            continue
        if re.match(r"^(Error:|Expected|Received|Timeout|Locator|expect\()", line) or not keep:
            keep.append(re.sub(r"^Error:\s*", "", line))
    return _uniq(keep, 5)


def scripted_test_case_ids(project_id: str) -> set:
    """Test Case IDs that have a Playwright script in the project's spec files."""
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "playwright_tests", project_id)
    ids = set()
    for base, _, files in os.walk(root):
        if "node_modules" in base or ".spectra_live" in base:
            continue
        for f in files:
            if f.endswith(".spec.ts"):
                try:
                    with open(os.path.join(base, f), encoding="utf-8") as fh:
                        ids.update(re.findall(r"""test(?:\.\w+)?\(\s*['"`]([A-Z0-9]+-[A-Z0-9]+-\d+)""", fh.read()))
                except OSError:
                    pass
    return ids


def describe_result(test: Optional[dict], has_script: Optional[bool] = None) -> tuple:
    """(status, Actual Result text in Thai) for one test of a run, None = not in the run."""
    if not test:
        if has_script:
            return STATUS_NOT_RUN, ("ไม่ได้อยู่ในรอบที่รันนี้ — มีสคริปต์ Automate แล้ว แต่ไม่ได้เลือกไฟล์นี้รันใน Phase 5 "
                                    "(เลือกไฟล์ที่มี Test Case นี้แล้วรันใหม่เพื่อเก็บผล)")
        if has_script is False:
            return STATUS_NOT_RUN, ("ยังไม่มีสคริปต์ Automate ของ Test Case นี้ — ต้องทดสอบด้วยมือ "
                                    "หรือสร้างสคริปต์ใน Phase 4 ก่อน")
        return STATUS_NOT_RUN, "ไม่ได้อยู่ในรอบที่รันนี้"
    status = test.get("status") or "skipped"
    notes = test.get("notes") or []
    steps = test.get("steps") or []
    checks = _uniq([s.get("title") for s in steps if s.get("category") == "expect" and s.get("status") == "passed"
                    and not str(s.get("title") or "").startswith('Expect "')], 8)
    evidence = _uniq([n.get("text") for n in notes if str(n.get("type", "")).lower() not in ("fail", "skip", "fixme")], 3)
    defect = _uniq([re.sub(r"^(KNOWN DEFECT|NEEDS CONFIRMATION):\s*", "", str(n.get("text") or ""))
                    for n in notes if str(n.get("type", "")).lower() == "fail"], 2)

    if status in ("passed", "flaky"):
        lines = ["ผ่าน — ระบบทำงานตาม Expected Result"]
        if checks:
            lines.append("สิ่งที่ตรวจแล้วผ่าน:")
            lines += [f"✓ {c}" for c in checks]
        else:
            n = sum(1 for x in steps if x.get("category") == "expect" and x.get("status") == "passed")
            if n:
                lines.append(f"ตรวจผ่านครบ {n} จุดตามขั้นตอนใน Test Step")
        if evidence:
            lines.append("หลักฐาน: " + " / ".join(evidence))
        if test.get("expected_fail") and defect:
            lines.append(f"หมายเหตุ: ข้อบกพร่องที่บันทึกไว้ ({defect[0]}) ไม่เกิดแล้ว")
        if status == "flaky":
            lines.append("หมายเหตุ: ผ่านเมื่อรันซ้ำ")
        return STATUS_PASS, "\n".join(lines)

    from agent_failure_cause import classify
    cause = test.get("cause") or classify(test)
    cause_line = (f"สาเหตุ: {cause['icon']} {cause['label']}{'' if cause.get('sure') else ' (น่าจะเป็น)'}"
                  f" — ควรทำ: {cause['advice']}") if cause else ""

    if status == "failed":
        err = test.get("error") or {}
        head = "ไม่ตรง Test Case (รอ BA ยืนยัน Expected Result) — " if (cause or {}).get("who") == "spec" else "ไม่ผ่าน — "
        lines = [head + (defect[0] if defect else (_error_lines(err.get("message", "")) or [test.get("reason") or "ระบบทำงานไม่ตรง Expected Result"])[0])]
        detail = _error_lines(err.get("message", ""))
        if defect and detail:
            lines.append("ที่พบ: " + detail[0])
        lines += [d for d in detail[1:] if d.startswith(("Expected", "Received"))]
        failed_step = next((s for s in reversed(steps) if s.get("status") == "failed"), None)
        if failed_step and failed_step.get("title"):
            lines.append(f"ขั้นตอนที่ไม่ผ่าน: {failed_step['title']}")
        if err.get("timed_out"):
            lines.append("หมดเวลาระหว่างรอระบบตอบ")
        if checks:
            lines.append("ส่วนที่ผ่านก่อนหน้า: " + "; ".join(checks[:4]))
        if evidence:
            lines.append("หลักฐาน: " + " / ".join(evidence))
        if cause_line:
            lines.append(cause_line)
        return STATUS_FAIL, "\n".join(lines)

    reason = test.get("reason") or "ถูกข้าม"
    reason = re.sub(r"^BLOCKED:\s*", "", reason)
    return STATUS_BLOCKED, f"ไม่ได้ทดสอบ — {reason}" + (f"\n{cause_line}" if cause_line else "")


# ---------------------------------------------------------------------------------------------
# Workbook
# ---------------------------------------------------------------------------------------------

def _sheet_title(name: str, used: set) -> str:
    base = re.sub(r"[\[\]\*\?/\\:]", " ", name).strip()[:31] or "Test Case"
    title, n = base, 2
    while title.lower() in used:
        suffix = f" ({n})"
        title, n = base[:31 - len(suffix)] + suffix, n + 1
    used.add(title.lower())
    return title


def _fmt_date(iso: str) -> str:
    try:
        return datetime.fromisoformat(str(iso).replace("Z", "+00:00")).astimezone().strftime("%d/%m/%Y")
    except (ValueError, TypeError):
        return datetime.now().strftime("%d/%m/%Y")


def _req_range(rows: list) -> str:
    reqs = []
    for r in rows:
        for x in re.split(r"[,\s]+", str(r.get("Req No.") or "")):
            if x and x not in reqs and x != "-":
                reqs.append(x)
    if not reqs:
        return "-"
    return reqs[0] if len(reqs) == 1 else f"{reqs[0]} - {reqs[-1]}"


def build_result_workbook(project_id: str, state: dict, out_path: str, project_name: str = "") -> dict:
    """Write the Test Case workbook with this run's results to out_path. Returns counts."""
    doc_name, md = find_source_document(project_id)
    doc = parse_test_case_markdown(md)
    tests = {}
    for t in state.get("tests") or []:
        if t.get("tc_id"):
            tests[t["tc_id"]] = t   # the last attempt of a test case wins
    started, finished = _fmt_date(state.get("started_at")), _fmt_date(state.get("finished_at") or state.get("started_at"))
    meta = doc["meta"]
    proj_name = meta.get("project name") or project_name or "-"
    proj_code = meta.get("project code") or "-"
    tester = meta.get("author / tester") or meta.get("author") or "QA Team"
    version = meta.get("version") or "-"

    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    # Execute Test: the summary table of the document, with the run's counts per module
    scripted = scripted_test_case_ids(project_id)
    sheet_counts = []
    used = {"execute test"}
    tc_sheets = []
    for sh in doc["sheets"]:
        counts = Counter()
        rows = []
        for r in sh["rows"]:
            tc_id = (r.get("Test Case ID") or "").strip()
            status, actual = describe_result(tests.get(tc_id), (tc_id in scripted) if scripted else None)
            counts[status] += 1
            rows.append((r, status, actual))
        sheet_counts.append(counts)
        tc_sheets.append((sh, rows))

    ws = wb.create_sheet("Execute Test")
    ws["B1"] = "Execute Test"
    ws["D6"], ws["D8"], ws["D10"] = proj_name, proj_code, version
    summary = doc["summary"] or [{"ref #": str(i + 1), "module": sh["name"].replace("Test Case", "").strip(),
                                  "function": "-", "remark": "-", "จำนวน tc": str(len(sh["rows"])),
                                  "เวลาประมาณ (ชม.)": "0"} for i, (sh, _) in enumerate(tc_sheets)]
    summary = [s for s in summary if (s.get("ref #") or "").strip()
               and not re.match(r"^(รวม|total)", (s.get("module") or s.get("ref #") or "").strip(), re.I)]
    same_order = len(summary) == len(tc_sheets)
    for i, s in enumerate(summary):
        r = 15 + i
        ws[f"B{r}"] = s.get("ref #") or str(i + 1)
        ws[f"C{r}"] = s.get("module") or "-"
        ws[f"D{r}"] = s.get("function") or "-"
        if same_order:
            c = sheet_counts[i]
            total = sum(c.values()) or 1
            ran = c[STATUS_PASS] + c[STATUS_FAIL]
            ws[f"E{r}"] = (f"ผ่าน {c[STATUS_PASS]}/{ran} ข้อที่ทดสอบได้ ({round(100 * c[STATUS_PASS] / ran)}%)"
                           if ran else "ยังไม่มีผลทดสอบในรอบนี้")
        else:
            ws[f"E{r}"] = s.get("pass criteria") or "-"
        ws[f"F{r}"] = s.get("pass criteria") if same_order else (s.get("remark") or "-")
        ws[f"H{r}"] = int(re.sub(r"\D", "", s.get("จำนวน tc") or "") or 0)
        try:
            ws[f"I{r}"] = float(re.sub(r"[^\d.]", "", s.get("เวลาประมาณ (ชม.)") or "") or 0)
        except ValueError:
            ws[f"I{r}"] = 0.0

    # Test Case sheets: the document's rows with Actual Result and Status
    for sh, rows in tc_sheets:
        ws = wb.create_sheet(_sheet_title(sh["name"], used))
        ws["B1"] = "Test Case"
        module = sh["meta"].get("module / function") or sh["meta"].get("module") or sh["name"].replace("Test Case", "").strip()
        ws["D6"], ws["D8"], ws["D10"], ws["D12"] = proj_name, proj_code, tester, version
        ws["I6"], ws["I8"], ws["I10"], ws["I12"] = meta.get("date") or started, started, finished, module
        ws["E15"] = sh["meta"].get("requirements no.") or sh["meta"].get("functional requirements") or _req_range(sh["rows"])
        for col, name in enumerate(TC_HEADERS, start=2):
            ws.cell(17, col, name)
        for k, (r, status, actual) in enumerate(rows):
            row = 18 + k
            values = [r.get("Test Case ID"), r.get("Test Case Objective"), r.get("Test Step"), r.get("Test Data") or "-",
                      r.get("Test Type") or "-", r.get("Expected Result"), actual, status, r.get("Remark") or "",
                      r.get("Automate") or "", r.get("Req No.") or "-", r.get("Platforms") or "-", r.get("Updated By") or tester]
            for col, v in enumerate(values, start=2):
                ws.cell(row, col, v)

    wb.save(out_path)
    try:   # the company Test Case layout (same as QA Document Creation downloads)
        from testcase_excel_styler import beautify_workbook_file
        beautify_workbook_file(out_path)
    except Exception as e:
        logger.warning(f"Test Case styler skipped: {e}")

    # colour the Status cells and keep Actual Result readable
    wb = openpyxl.load_workbook(out_path)
    for ws in wb.worksheets:
        if not ws.title.lower().startswith("test case"):
            continue
        r = 18
        while ws.cell(r, 2).value or ws.cell(r, 3).value:
            st = str(ws.cell(r, 9).value or "")
            if st in STATUS_FILL:
                cell = ws.cell(r, 9)
                cell.fill = PatternFill(start_color=STATUS_FILL[st], end_color=STATUS_FILL[st], fill_type="solid")
                cell.font = Font(name=cell.font.name or "Browallia New", size=cell.font.size or 14, bold=True,
                                 color=STATUS_COLOR[st])
                cell.alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)
            ws.cell(r, 8).alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
            actual_lines = str(ws.cell(r, 8).value or "").count("\n") + 1
            cur = ws.row_dimensions[r].height or 20
            ws.row_dimensions[r].height = max(cur, min(409, 20 * actual_lines + 8))
            r += 1
        ws.column_dimensions["H"].width = max(ws.column_dimensions["H"].width or 0, 46)
    total = Counter()
    for c in sheet_counts:
        total.update(c)
    if same_order:
        _add_result_columns(wb["Execute Test"], sheet_counts, total)
    wb.save(out_path)

    return {"source": doc_name, "counts": dict(total), "sheets": len(tc_sheets),
            "test_cases": sum(len(sh["rows"]) for sh in doc["sheets"])}


RESULT_COLUMNS = [("J", "Pass", STATUS_PASS), ("K", "Fail", STATUS_FAIL), ("L", "Blocked", STATUS_BLOCKED),
                  ("M", "Not Run", STATUS_NOT_RUN), ("N", "% Pass\n(จากข้อที่ทดสอบได้)", None)]


def _add_result_columns(ws, sheet_counts: list, total: Counter) -> None:
    """Execute Test: Pass / Fail / Blocked / Not Run / % Pass per module, beside the template columns."""
    from copy import copy
    head = ws["H14"]
    rows = []
    r = 15
    while r <= ws.max_row and len(rows) < len(sheet_counts):
        if ws.cell(r, 2).value or ws.cell(r, 3).value:
            rows.append(r)
        r += 1
    total_row = next((x for x in range(15, ws.max_row + 1)
                      if "รวม" in str(ws.cell(x, 2).value or "") + str(ws.cell(x, 3).value or "")), None)

    def put(row, col, value, like, status=None, bold=False):
        cell = ws[f"{col}{row}"]
        cell.value = value
        for attr in ("font", "border", "alignment", "fill"):
            setattr(cell, attr, copy(getattr(like, attr)))
        if status and isinstance(value, int) and value:
            cell.fill = PatternFill(start_color=STATUS_FILL[status], end_color=STATUS_FILL[status], fill_type="solid")
            cell.font = Font(name=like.font.name, size=like.font.size, bold=True, color=STATUS_COLOR[status])
        elif bold:
            cell.font = Font(name=like.font.name, size=like.font.size, bold=True, color=like.font.color)

    def pct(c):
        ran = c[STATUS_PASS] + c[STATUS_FAIL]
        return f"{round(100 * c[STATUS_PASS] / ran)}%" if ran else "-"

    for col, title, _ in RESULT_COLUMNS:
        put(14, col, title, head)
        ws.column_dimensions[col].width = 18 if col == "N" else 11
    for row, c in zip(rows, sheet_counts):
        like = ws[f"H{row}"]
        for col, _, status in RESULT_COLUMNS:
            put(row, col, c[status] if status else pct(c), like, status, bold=not status)
    if total_row:
        like = ws[f"H{total_row}"]
        for col, _, status in RESULT_COLUMNS:
            put(total_row, col, total[status] if status else pct(total), like)
    ws["J13"] = "ผลการทดสอบรอบนี้"
    ws.merge_cells("J13:N13")
    for col in "JKLMN":
        ws[f"{col}13"].font, ws[f"{col}13"].fill = copy(ws["B13"].font), copy(ws["B13"].fill)
        ws[f"{col}13"].alignment, ws[f"{col}13"].border = copy(ws["B13"].alignment), copy(ws["B13"].border)
    ws["J13"].alignment = Alignment(horizontal="center", vertical="center")


def export_run_to_excel(project_id: str, state: dict, project_name: str = "") -> tuple:
    """(path of a temporary .xlsx, download file name, summary). The caller removes the file."""
    if not (state.get("tests") or []):
        raise ExportError("รอบรันนี้ยังไม่มีผล test")
    fd, path = tempfile.mkstemp(suffix=".xlsx", prefix="tc-result-")
    os.close(fd)
    try:
        summary = build_result_workbook(project_id, state, path, project_name)
    except Exception:
        os.remove(path)
        raise
    base = os.path.splitext(os.path.basename(summary["source"]))[0]
    base = re.sub(r"[^\w\-. ก-๙]", "_", base).strip() or "Test_Case"
    stamp = _fmt_date(state.get("finished_at") or state.get("started_at")).replace("/", "")
    return path, f"{base}_Result_{stamp}.xlsx", summary
