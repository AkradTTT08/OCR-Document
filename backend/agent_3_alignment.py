import json
import logging
import os
import re
from db_ingestion import get_db_connection
from gemini_utils import call_gemini, get_actual_model_for_usage
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)


def _extract_json_object(raw_text: str) -> dict:
    s = (raw_text or "").strip()
    fence = re.search(r"```(?:json)?\s*(\{[\s\S]*\})\s*```", s)
    if fence:
        s = fence.group(1).strip()
    else:
        first = s.find("{")
        last = s.rfind("}")
        if first != -1 and last != -1 and last > first:
            s = s[first:last + 1]
    return json.loads(s, strict=False)


ALIGN_BATCH_SIZE = 25       # requirements per model call
ALIGN_MAX_WORKERS = 4
TC_TITLES_PER_REQ = 40      # every test case of a requirement, so the reviewer does not flag cases that exist
TC_EXPECTED_CHARS = 110
_NFR_RE = re.compile(r"^NFR", re.I)
_CODE_RE = re.compile(r"\b(?:FR|NFR|IF|REQ|UR|SR)(?:[-_]?[A-Z]{1,8})?[-_]?\d{1,4}\b")
_NAME_STOP = {"test", "case", "cases", "srs", "pdf", "md", "xlsx", "docx", "internal", "signed", "manifest",
              "e-manifest", "kb", "qa", "doc", "creation", "the", "and", "sprint"}


def _name_tokens(name: str) -> set:
    words = re.findall(r"[a-z]{3,}", str(name or "").lower().replace("e-manifest", " "))
    return {w for w in words if w not in _NAME_STOP}


def _load_requirements(project_id: str) -> list:
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT r.req_code, r.title, r.description, r.steps, r.expected_results, r.ui_elements,
                   COALESCE(d.original_filename, 'Project Document')
            FROM structured_requirements r
            LEFT JOIN documents d ON d.doc_id = r.doc_id
            WHERE r.project_id = %s::uuid
            ORDER BY d.original_filename, r.req_code
        """, (project_id,))
        rows = cur.fetchall()
    finally:
        conn.close()
    return [{"req_code": r[0] or "", "title": r[1] or "", "description": (r[2] or "")[:400], "steps": r[3],
             "expected_results": r[4], "ui_elements": r[5], "source_doc": r[6]} for r in rows]


def _load_test_cases(project_id: str) -> list:
    """Test cases loaded in QA Automation; if none yet, read them from the project's Test Case documents."""
    from agent_playwright_automation import parse_test_case_tables
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        try:
            cur.execute("""SELECT tc_id, req_code, module, title, tc_type, source_doc, expected_result FROM qa_automation_testcases
                           WHERE project_id = %s::uuid ORDER BY tc_id""", (project_id,))
            rows = cur.fetchall()
        except Exception:
            conn.rollback()
            rows = []
        if rows:
            # Same list QA Automation shows; rebuilt there if its Test Case documents were replaced or removed
            from agent_playwright_automation import get_or_extract_project_test_cases
            ok, res = get_or_extract_project_test_cases(project_id, force_refresh=False)
            if ok and isinstance(res, dict):
                return [{"tc_id": t.get("tc_id"), "req_code": t.get("req_code") or "", "module": t.get("module") or "",
                         "title": t.get("title") or "", "type": t.get("type") or "", "source_doc": t.get("source_doc") or "",
                         "expected": t.get("expected_result") or ""}
                        for t in res.get("test_cases", [])]
            return [{"tc_id": r[0], "req_code": r[1] or "", "module": r[2] or "", "title": r[3] or "",
                     "type": r[4] or "", "source_doc": r[5] or "", "expected": r[6] or ""} for r in rows]
        cur.execute("""SELECT original_filename, full_markdown_content FROM documents
                       WHERE project_id = %s::uuid AND (status = 'Active' OR status IS NULL)
                         AND (doc_category ILIKE '%%test%%' OR original_filename ILIKE '%%test%%case%%')""", (project_id,))
        cases = []
        for fname, md in cur.fetchall():
            cases += parse_test_case_tables(md or "", fname)
        for c in cases:
            c.setdefault("expected", c.get("expected_result") or "")
        return cases
    finally:
        conn.close()


def compute_test_coverage(reqs: list, test_cases: list) -> dict:
    """
    Link every test case to the requirements it names (Req No.). When a code exists in several
    SRS documents, the test case goes to the document whose filename matches its own source best.
    No model call: the result is exact counting.
    """
    by_code = {}
    for i, r in enumerate(reqs):
        by_code.setdefault(r["req_code"], []).append(i)
    stats = [{"tc_ids": [], "titles": [], "positive": 0, "negative": 0, "e2e": 0, "sources": set()} for _ in reqs]
    orphans = []
    for tc in test_cases:
        codes = list(dict.fromkeys(_CODE_RE.findall(str(tc.get("req_code") or ""))))
        tc_tokens = _name_tokens(tc.get("source_doc"))
        linked = False
        for code in codes:
            idxs = by_code.get(code, [])
            if len(idxs) > 1 and tc_tokens:
                scored = [(len(tc_tokens & _name_tokens(reqs[i]["source_doc"])), i) for i in idxs]
                best = max(sc for sc, _ in scored)
                if best > 0:
                    idxs = [i for sc, i in scored if sc == best]
            for i in idxs:
                st = stats[i]
                st["tc_ids"].append(tc.get("tc_id"))
                if tc.get("source_doc"):
                    st["sources"].add(str(tc["source_doc"]))
                if len(st["titles"]) < TC_TITLES_PER_REQ:
                    exp = re.sub(r"\s+", " ", str(tc.get("expected") or "")).strip()[:TC_EXPECTED_CHARS]
                    st["titles"].append(f"{tc.get('tc_id')} [{tc.get('type') or '-'}] {str(tc.get('title') or '')[:90]}"
                                        + (f" => {exp}" if exp else ""))
                t = str(tc.get("type") or "").lower()
                st["negative" if ("neg" in t or "boundary" in t or "valid" in t) else "positive"] += 1
                if "e2e" in str(tc.get("tc_id") or "").lower() or "end-to-end" in str(tc.get("module") or "").lower():
                    st["e2e"] += 1
                linked = True
        if codes and not linked:
            orphans.append({"tc_id": tc.get("tc_id"), "req_code": ", ".join(codes)})

    per_doc, gaps = {}, []
    for r, st in zip(reqs, stats):
        d = per_doc.setdefault(r["source_doc"], {"source_doc": r["source_doc"], "requirements": 0, "covered": 0,
                                                 "test_cases": set(), "no_negative": 0, "tc_sources": set()})
        d["requirements"] += 1
        d["test_cases"].update(st["tc_ids"])
        d["tc_sources"].update(st["sources"])
        n = len(st["tc_ids"])
        is_nfr = bool(_NFR_RE.match(r["req_code"]))
        if n:
            d["covered"] += 1
        if n == 0:
            gaps.append({"req_code": r["req_code"], "source_doc": r["source_doc"], "category": "coverage",
                         "severity": "Medium" if is_nfr else "High",
                         "issue": f"ยังไม่มี Test Case อ้างถึงข้อกำหนดนี้ ({r['title'][:80]}) — ต้องออกแบบ Test Case ก่อนทำ Automate"})
        elif not is_nfr and st["negative"] == 0:
            d["no_negative"] += 1
            gaps.append({"req_code": r["req_code"], "source_doc": r["source_doc"], "category": "coverage", "severity": "Medium",
                         "issue": f"มี Test Case {n} ข้อ แต่เป็น Positive ทั้งหมด ยังไม่มี Negative / Validation"})
    for o in orphans:
        gaps.append({"req_code": o["req_code"], "source_doc": "", "category": "coverage", "severity": "Low",
                     "issue": f"Test Case {o['tc_id']} อ้างถึงรหัสข้อกำหนดที่ไม่พบใน SRS ที่สกัดไว้"})
    docs = []
    for d in per_doc.values():
        d["test_cases"] = len(d["test_cases"])
        d["tc_sources"] = sorted(d["tc_sources"])   # Test Case documents that cover this SRS
        d["coverage_percent"] = round(d["covered"] / d["requirements"] * 100) if d["requirements"] else 0
        docs.append(d)
    covered = sum(1 for st in stats if st["tc_ids"])
    return {
        "per_requirement": [{"req_code": r["req_code"], "source_doc": r["source_doc"], "title": r["title"],
                             "test_cases": len(st["tc_ids"]), "positive": st["positive"], "negative": st["negative"],
                             "e2e": st["e2e"]} for r, st in zip(reqs, stats)],
        "per_doc": docs,
        "totals": {"requirements": len(reqs), "covered": covered, "uncovered": len(reqs) - covered,
                   "test_cases": len(test_cases), "orphan_test_cases": len(orphans),
                   "coverage_percent": round(covered / len(reqs) * 100) if reqs else 0},
        "gaps": gaps,
        "_titles": [st["titles"] for st in stats],
    }


def _diagram_context(project_id: str) -> str:
    try:
        from agent_7_flow_analyzer import get_project_flow_analysis
        fa = get_project_flow_analysis(project_id)
        if not fa:
            return ""
        parts = []
        if fa.get("sitemap"):
            parts.append(f"- Sitemap:\n{json.dumps(fa['sitemap'], ensure_ascii=False)[:2500]}")
        fc = fa.get("system_flowchart") or fa.get("activity_diagram")
        if fc:
            parts.append(f"- System Flowchart (Mermaid):\n{str(fc)[:2500]}")
        return "\n### QA Analysis Diagram:\n" + "\n".join(parts) if parts else ""
    except Exception as e:
        logger.warning(f"Optional QA Analysis Diagram fetch skipped: {e}")
        return ""


def _ensure_table(cur):
    cur.execute("""CREATE TABLE IF NOT EXISTS qa_alignment_reports (
        project_id UUID PRIMARY KEY, report JSONB NOT NULL, updated_at TIMESTAMPTZ DEFAULT NOW())""")


def save_alignment_report(project_id: str, report: dict):
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        _ensure_table(cur)
        cur.execute("""INSERT INTO qa_alignment_reports (project_id, report, updated_at) VALUES (%s::uuid, %s::jsonb, NOW())
                       ON CONFLICT (project_id) DO UPDATE SET report = EXCLUDED.report, updated_at = NOW()""",
                    (project_id, json.dumps(report, ensure_ascii=False, default=str)))
        conn.commit()
    finally:
        conn.close()


def get_saved_alignment_report(project_id: str):
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        _ensure_table(cur)
        conn.commit()
        cur.execute("SELECT report, updated_at FROM qa_alignment_reports WHERE project_id = %s::uuid", (project_id,))
        row = cur.fetchone()
        if not row:
            return None
        rep = row[0] if isinstance(row[0], dict) else json.loads(row[0])
        rep["updated_at"] = row[1].isoformat() if row[1] else None
        return rep
    finally:
        conn.close()


def run_alignment_analysis(project_id: str, web_state_file: str = None):
    """
    Agent 3: STLC Flow & Gap Analysis.
    1. Exact coverage: which requirements the project's Test Cases cover (no model call).
    2. Model review per SRS document, in batches: business flows, ambiguous rules, and edge cases
       the existing Test Cases miss. With a live web state (after MCP play) it also compares the real pages.
    The report is saved so the page and Phase 4 can use it later.
    """
    try:
        reqs = _load_requirements(project_id)
        if not reqs:
            return False, "ไม่พบ Structured Requirements ในโครงการนี้ กรุณาสกัด Requirement ใน Phase 1 ก่อน"
        test_cases = _load_test_cases(project_id)
        cov = compute_test_coverage(reqs, test_cases)
        titles = cov.pop("_titles")

        web_state = None
        if web_state_file:
            from agent_playwright_automation import resolve_web_state_file
            resolved_ws = resolve_web_state_file(web_state_file, must_exist=True)
            if resolved_ws is not None:
                with open(resolved_ws, "r", encoding="utf-8") as f:
                    web_state = json.load(f)
                ws_pid = str(web_state.get("project_id") or "").strip()
                if ws_pid and ws_pid.lower() != str(project_id).strip().lower():
                    return False, "web_state_file does not belong to the requested project"
        mode_label = "live_web_alignment" if web_state else "stlc_pre_test_analysis"
        web_section = (f"\n### Live Web State (หน้าเว็บจริงจาก Playwright MCP):\n{json.dumps(web_state, ensure_ascii=False)[:8000]}\n"
                       "ให้เทียบ Requirement กับหน้าเว็บจริงด้วย: ปุ่ม/ฟิลด์/เมนูที่ไม่มีบนเว็บ หรือทำงานไม่ตรงข้อกำหนด"
                       if web_state else "")
        diagram = _diagram_context(project_id)
        model_name = os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite")

        batches = []
        for doc in dict.fromkeys(r["source_doc"] for r in reqs):
            idxs = [i for i, r in enumerate(reqs) if r["source_doc"] == doc]
            for k in range(0, len(idxs), ALIGN_BATCH_SIZE):
                batches.append((doc, idxs[k:k + ALIGN_BATCH_SIZE]))

        def review(batch):
            doc, idxs = batch
            items = []
            for i in idxs:
                r, pr = reqs[i], cov["per_requirement"][i]
                items.append({"req_code": r["req_code"], "title": r["title"], "description": r["description"],
                              "steps": r["steps"], "expected_results": r["expected_results"],
                              "existing_test_cases": pr["test_cases"], "test_case_samples": titles[i]})
            prompt = f"""คุณคือ Senior QA Test Analyst ทำ STLC Test Analysis (Flow & Gap) ของเอกสาร "{doc}"
ข้อมูลแต่ละข้อมี existing_test_cases (จำนวน Test Case ที่มีอยู่จริงในเอกสาร Test Case ของโครงการ)
และ test_case_samples (Test Case ทุกข้อของ Requirement นั้น: รหัส [ประเภท] หัวข้อ => ผลที่คาดหวังโดยย่อ)
งาน:
1. flows: ระบุ Business Flow หลักที่ Requirement ชุดนี้ประกอบกัน เรียงลำดับรหัสข้อกำหนดตามลำดับการทำงานจริง
2. discrepancies: ระบุเฉพาะปัญหาที่เจาะจงและตรวจสอบได้จากเนื้อหา เช่น เงื่อนไข/ค่าขอบเขตที่คลุมเครือหรือขัดกัน,
   ขั้นตอนที่ขาดหาย, Edge Case หรือ Business Rule ที่ Test Case ที่มีอยู่ยังไม่ครอบคลุม (ดูจาก test_case_samples)
   ห้ามรายงานเรื่อง "ยังไม่มี Test Case" (ระบบตรวจแล้ว) ห้ามเขียนข้อความกว้างๆ ที่ใช้ได้กับทุกข้อ
   ก่อนรายงานเงื่อนไขที่ขาด ให้อ่าน test_case_samples ทุกข้อก่อน ถ้ามี Test Case ที่ทดสอบเงื่อนไขนั้นแล้ว (แม้ใช้คำต่างกัน) ห้ามรายงาน
   ห้ามคิดฟีเจอร์ที่ข้อกำหนดไม่ได้เขียนไว้ (เช่น การทำงานแบบหลายรายการพร้อมกัน ถ้า SRS ไม่ได้ระบุ)
   kind: "missing_test" = SRS เขียนชัดแต่ยังไม่มี Test Case ทดสอบ / "srs_unclear" = ข้อกำหนดคลุมเครือหรือขัดกัน ต้องถาม BA ก่อน
   missing_condition: เฉพาะ kind = missing_test ให้เขียนเงื่อนไขที่ต้องทดสอบเพิ่มเป็นประโยคเดียวที่นำไปเขียน Test Case ได้ทันที
ตอบภาษาไทย คงรหัส/ชื่อปุ่ม/ฟิลด์ตามจริง
{diagram}{web_section}

### Requirements ({len(items)} ข้อ):
{json.dumps(items, ensure_ascii=False, indent=1)}

ตอบกลับเป็น JSON เท่านั้น:
{{"flows": [{{"name": "ชื่อ Flow", "req_codes": ["FR-..."], "description": "ลำดับการทำงานโดยย่อ"}}],
  "discrepancies": [{{"req_code": "รหัสจากรายการด้านบน", "issue": "ปัญหาที่เจาะจง และ Test Case ที่ควรเพิ่ม", "severity": "High | Medium | Low",
                         "kind": "missing_test | srs_unclear", "missing_condition": "เงื่อนไขที่ต้องทดสอบเพิ่ม"}}]}}
"""
            try:
                text, usage = call_gemini(prompt, model_name=model_name)
                if usage:
                    try:
                        from db_ingestion import log_api_usage
                        log_api_usage("Agent_3_Alignment", get_actual_model_for_usage(model_name), usage)
                    except Exception:
                        pass
                data = _extract_json_object(text)
                return doc, idxs, data if isinstance(data, dict) else {}, None
            except Exception as e:
                logger.warning(f"Agent 3 batch for {doc} failed: {e}")
                return doc, idxs, {}, str(e)

        from concurrent.futures import ThreadPoolExecutor
        flows, ai_gaps, failed = [], [], 0
        with ThreadPoolExecutor(max_workers=ALIGN_MAX_WORKERS) as pool:
            for doc, idxs, data, err in pool.map(review, batches):
                if err:
                    failed += 1
                    continue
                valid = {reqs[i]["req_code"] for i in idxs}
                for f in data.get("flows") or []:
                    if isinstance(f, dict) and f.get("name"):
                        codes = [c for c in (f.get("req_codes") or []) if c in valid]
                        flows.append({"name": str(f["name"])[:150], "req_codes": codes,
                                      "description": str(f.get("description") or "")[:400], "source_doc": doc})
                for g in data.get("discrepancies") or []:
                    if not isinstance(g, dict) or not g.get("issue"):
                        continue
                    sev = str(g.get("severity") or "Medium").capitalize()
                    code = str(g.get("req_code") or "").strip()
                    ai_gaps.append({"req_code": code if code in valid else (code or "-"), "source_doc": doc,
                                    "category": "analysis", "severity": sev if sev in ("High", "Medium", "Low") else "Medium",
                                    "issue": str(g["issue"])[:600],
                                    "kind": "srs_unclear" if str(g.get("kind") or "").strip() == "srs_unclear" else "missing_test",
                                    "missing_condition": str(g.get("missing_condition") or "").strip()[:400]})

        t = cov["totals"]
        sev_rank = {"High": 0, "Medium": 1, "Low": 2}
        discrepancies = sorted(cov["gaps"] + ai_gaps, key=lambda g: (sev_rank.get(g["severity"], 1), g["source_doc"], g["req_code"]))
        doc_lines = "; ".join(f"{d['source_doc']}: ครอบคลุม {d['covered']}/{d['requirements']} ข้อ ({d['coverage_percent']}%)"
                              for d in cov["per_doc"])
        summary = (f"ข้อกำหนดทั้งหมด {t['requirements']} ข้อ มี Test Case อ้างถึงแล้ว {t['covered']} ข้อ ({t['coverage_percent']}%) "
                   f"จาก Test Case {t['test_cases']} ข้อ — {doc_lines}. พบ Business Flow {len(flows)} Flow "
                   f"และประเด็นจากการวิเคราะห์ {len(ai_gaps)} ข้อ")
        if failed:
            summary += f" (วิเคราะห์ไม่สำเร็จ {failed}/{len(batches)} ชุด ควรกดวิเคราะห์ใหม่)"
        uncovered_docs = [d["source_doc"] for d in cov["per_doc"] if d["covered"] == 0]
        rec = []
        if uncovered_docs:
            rec.append("ยังไม่มี Test Case ของเอกสาร " + ", ".join(uncovered_docs)
                       + " — สร้าง Test Case ใน QA Document Creation แล้วบันทึกเข้า Knowledge Base ก่อนเขียน Automate")
        if t["uncovered"]:
            rec.append(f"เพิ่ม Test Case ให้ข้อกำหนดที่ยังไม่ครอบคลุม {t['uncovered']} ข้อ (ระดับ High ก่อน)")
        rec.append("เขียน Automate ตามลำดับ Flow ด้านบน โดยเริ่มจาก Test Case ของ Flow หลัก แล้วจึงเพิ่ม Negative / Edge Case ตามประเด็นที่พบ")

        report = {
            "analysis_mode": mode_label,
            "analysis_summary": summary,
            "matched_elements": [f"{f['name']} ({' → '.join(f['req_codes'])})" if f["req_codes"] else f["name"] for f in flows],
            "flows": flows,
            "discrepancies": discrepancies,
            "coverage": cov,
            "recommendation": " / ".join(rec),
            "batches": len(batches), "failed_batches": failed,
        }
        try:
            save_alignment_report(project_id, report)
        except Exception as save_err:
            logger.warning(f"Could not save alignment report: {save_err}")
        return True, report

    except ValueError as ve:
        return False, str(ve)
    except Exception as e:
        logger.error(f"Error in Agent 3 Alignment: {e}", exc_info=True)
        return False, "เกิดข้อผิดพลาดระหว่างการวิเคราะห์ Alignment"
