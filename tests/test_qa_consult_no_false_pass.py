"""QA Consult must never report a pass for something it did not check. No AI, no DB.
Run: python -X utf8 tests/test_qa_consult_no_false_pass.py"""
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))

import excel_report  # noqa: E402
from flask import Flask  # noqa: E402
from orchestrator import agents  # noqa: E402
from orchestrator.state import QAState  # noqa: E402
from routes import exit_criteria as ec, qa_consult as qc  # noqa: E402

ITEMS = [{"item_code": c, "category": cat, "question_text": q, "severity": sev, "is_mandatory": m} for c, cat, q, sev, m in [
    ("1.1", "Defect", "ต้องไม่มี Defect ระดับ Critical / High", "Critical", True),
    ("2.1", "Content", "เนื้อหาครบตาม Scope", "Critical", True),
    ("3.2", "Format", "รูปแบบสม่ำเสมอ", "Minor", False)]]
DOC = "--- [หน้า 1 | เนื้อหาหลัก] ---\nREQ-001 ระบบต้องเข้าสู่ระบบได้"


def answer(*pairs):
    return json.dumps([{"item_code": c, "status": s, "remarks": "r"} for c, s in pairs])


class Resp:
    def __init__(self, text, finish="STOP"):
        self.text = text
        self.candidates = [mock.Mock(finish_reason=finish)]


def evaluate(replies, findings=(), **kw):
    """replies: AI answers in order; an Exception is raised."""
    effects = [r if isinstance(r, Exception) else (Resp(r), "m") for r in replies]
    # The project has requirements to compare with; without any an SRS cannot pass: test_requirement_check.py
    with mock.patch("gemini_utils.generate_content_with_rotation", side_effect=effects) as ai, \
            mock.patch("requirement_check.has_reference", return_value=True):
        res = ec.evaluate_document_exit_criteria(
            kw.pop("doc", DOC), "SRS", qa_findings=None if findings is None else list(findings),
            custom_items_override=ITEMS, dry_run=True, **kw)
    res["calls"] = ai.call_count
    return res


ALL_PASS = answer(("1.1", "PASS"), ("2.1", "PASS"), ("3.2", "PASS"))


class ExitCriteriaTest(unittest.TestCase):
    def test_full_pass_still_passes(self):
        r = evaluate([ALL_PASS])
        self.assertEqual((r["status"], r["score_percentage"], r["coverage_gaps"], r["calls"]), ("PASSED", 100.0, [], 1))

    def test_ai_down_is_incomplete(self):
        r = evaluate([RuntimeError("429"), RuntimeError("429")])
        self.assertEqual((r["status"], r["passed_items"], r["unknown_items"], r["score_percentage"]), ("INCOMPLETE", 0, 3, 0))

    def test_garbage_answer_is_incomplete(self):
        self.assertEqual(evaluate(["ขออภัย", '[{"item_code": "1.1", "sta'])["status"], "INCOMPLETE")

    def test_unanswered_item_is_asked_again(self):
        r = evaluate([answer(("1.1", "PASS")), answer(("2.1", "PASS"), ("3.2", "N/A"))])
        self.assertEqual((r["status"], r["calls"], r["na_items"]), ("PASSED", 2, 1))

    def test_item_never_answered_is_incomplete(self):
        r = evaluate([answer(("1.1", "PASS"), ("2.1", "PASS"))] * 2)
        self.assertEqual((r["status"], r["unknown_items"]), ("INCOMPLETE", 1))
        self.assertEqual(r["items"][2]["status"], "UNKNOWN")

    def test_duplicate_code_is_not_used_for_another_item(self):
        r = evaluate([answer(("1.1", "PASS"), ("2.1", "PASS"), ("2.1", "PASS"))] * 2)
        self.assertEqual(r["items"][2]["status"], "UNKNOWN")

    def test_all_na_is_not_a_pass(self):
        self.assertEqual(evaluate([answer(("1.1", "NA"), ("2.1", "NA"), ("3.2", "NA"))])["status"], "INCOMPLETE")

    def test_failure_stays_rejected_when_incomplete(self):
        r = evaluate([answer(("2.1", "FAIL"))] * 2)
        self.assertEqual(r["status"], "REJECTED")
        self.assertIn("ยังตรวจไม่ครบ", r["summary_remarks"])

    def test_gap_blocks_pass_and_conditional_pass(self):
        self.assertEqual(evaluate([ALL_PASS], coverage_gaps=["อ่านไม่ได้ 1 หน้า"])["status"], "INCOMPLETE")
        cond = answer(("1.1", "PASS"), ("2.1", "PASS"), ("3.2", "FAIL"))
        self.assertEqual(evaluate([cond])["status"], "CONDITIONAL_PASSED")
        self.assertEqual(evaluate([cond], coverage_gaps=["x"])["status"], "INCOMPLETE")

    def test_document_over_the_limit(self):
        self.assertEqual(evaluate([ALL_PASS], doc=DOC + "ก" * ec.MAX_CONSULT_DOC_CHARS)["status"], "INCOMPLETE")

    def test_defect_item_failure_kept_without_an_audit(self):
        fail = answer(("1.1", "FAIL"), ("2.1", "PASS"), ("3.2", "PASS"))
        self.assertEqual(evaluate([fail], findings=None)["status"], "REJECTED")
        self.assertEqual(evaluate([fail], findings=[])["status"], "PASSED")

    def test_client_answers_get_no_ai_call(self):
        r = evaluate([], ai_items=[{"item_code": "1.1", "status": "PASS"}])
        self.assertEqual((r["status"], r["calls"]), ("INCOMPLETE", 0))

    def test_reevaluation_keeps_scan_gaps(self):
        self.assertEqual(ec._stored_coverage_gaps({"coverage_gaps": ["หน้า 3"]}, "x"), ["หน้า 3"])
        self.assertEqual(ec._stored_coverage_gaps({"coverage_gaps": []}, "x" * 200000), [])
        self.assertEqual(len(ec._stored_coverage_gaps({"status": "PASSED"}, "x" * 200000)), 1)
        self.assertEqual(ec._stored_coverage_gaps(None, "x"), [])


def long_doc(pages=40, size=9000):
    return "=== MAP ===\n\n" + "\n\n".join(f"--- [หน้า {n} | เนื้อหาหลัก] ---\nMARK{n}E " + "ก" * size for n in range(1, pages + 1))


class LongDocumentTest(unittest.TestCase):
    def test_split_keeps_everything(self):
        doc = long_doc()
        parts = agents.split_document_for_consult(doc)
        self.assertEqual("".join(p["text"] for p in parts), doc)
        self.assertTrue(all(len(p["text"]) <= agents.CONSULT_PART_CHARS for p in parts))
        self.assertTrue(parts[0]["pages"].startswith("หน้า 1-"))
        self.assertTrue(parts[-1]["pages"].endswith("40"))

    def test_split_one_huge_page(self):
        doc = "--- [หน้า 1] ---\n" + "\n".join(f"row{i}|" + "x" * 50 for i in range(6000))
        joined = "".join(p["text"] for p in agents.split_document_for_consult(doc))
        self.assertTrue(all(f"row{i}|" in joined for i in range(6000)))
        self.assertEqual("".join(p["text"] for p in agents.split_document_for_consult("ก" * 250001)), "ก" * 250001)

    def run_agent(self, reply, doc):
        prompts = []

        def fake(contents, **kw):
            prompts.append(contents)
            return reply(contents), "m"
        with mock.patch.object(agents, "generate_content_with_rotation", side_effect=fake), \
                mock.patch("ocr_engine.get_all_api_keys", return_value=["k"]):
            return agents.QAConsultAgent.run(QAState(project_id="p", original_text=doc)), prompts

    def test_every_page_reaches_the_ai(self):
        st, prompts = self.run_agent(lambda c: Resp("รายงาน"), long_doc())
        self.assertTrue(all(any(f"MARK{n}E" in p for p in prompts) for n in range(1, 41)))
        self.assertTrue(all("=== MAP ===" in p and "ถูกตัดทอนเนื่องจาก" not in p for p in prompts))
        self.assertEqual((st.status, st.coverage_gaps, len(st.report_parts)), ("completed", [], len(prompts)))

    def test_short_document_is_one_plain_call(self):
        st, prompts = self.run_agent(lambda c: Resp("รายงาน"), DOC)
        self.assertEqual((len(prompts), st.report, st.coverage_gaps), (1, "รายงาน", []))
        self.assertNotIn("แบ่งตรวจ", prompts[0])

    def test_failed_part_is_reported(self):
        def reply(c):
            if "MARK40E" in c:
                raise RuntimeError("503")
            return Resp("รายงาน")
        st, _ = self.run_agent(reply, long_doc())
        self.assertEqual((st.status, len(st.coverage_gaps)), ("completed", 1))
        self.assertIn("ตรวจไม่ครบ", st.report)

    def test_all_parts_failed(self):
        def reply(c):
            raise RuntimeError("429 quota")
        st, _ = self.run_agent(reply, long_doc())
        self.assertEqual(st.status, "failed")
        self.assertIn("429", st.error)

    def test_cut_off_report_is_a_gap(self):
        st, _ = self.run_agent(lambda c: Resp("รายงาน", "FinishReason.MAX_TOKENS"), DOC)
        self.assertEqual(len(st.coverage_gaps), 1)


class ScanRouteTest(unittest.TestCase):
    """The real route with extraction, AI and storage replaced."""

    def scan(self, pages, parse=None, evaluator=None):
        saved = {}
        state = {"n": 0}

        def fake_consult(st):
            st.report, st.report_parts, st.status = "รายงาน", ["รายงาน"], "completed"
            return st
        app = Flask("t")
        app.register_blueprint(qc.bp)
        real = ec.evaluate_document_exit_criteria
        compared = {"status": "COMPARED", "counts": {"MATCH": 1}, "sources": [{"name": "a"}], "total": 1, "items": [],
                    "unsourced": [], "questions": [], "older_srs": [], "gaps": []}

        def passing(text, **kw):
            with mock.patch("gemini_utils.generate_content_with_rotation", return_value=(Resp(ALL_PASS), "m")):
                return real(text, custom_items_override=ITEMS, dry_run=True, **kw)
        with tempfile.TemporaryDirectory() as tmp:
            from PIL import Image

            def ocr(data, save_images_dir=None, **kw):
                os.makedirs(save_images_dir, exist_ok=True)
                for p in pages:
                    im = Image.new("RGB", (200, 200), "white")
                    if not p.get("blank"):
                        im.paste("black", (20, 20, 180, 60))
                    im.save(os.path.join(save_images_dir, f"page_{p['page_number']}.jpg"))
                return [dict({"has_image": True}, **p) for p in pages]
            with mock.patch("ocr_engine.ocr_pdf_bytes", side_effect=ocr), \
                    mock.patch.object(qc, "_QA_CONSULT_PAGES_DIR", tmp), \
                    mock.patch.object(qc, "get_request_user", return_value=None), \
                    mock.patch("core.project_access.resolve_request_auth", return_value={"user": "t", "role": "admin"}), \
                    mock.patch.object(qc, "resolve_request_auth", return_value={"user": "t", "role": "admin"}), \
                    mock.patch("requirement_check.check_requirements", return_value=compared), \
                    mock.patch("db_ingestion.search_knowledge_base", return_value=[]), \
                    mock.patch("db_ingestion.save_qa_transaction", side_effect=lambda **k: saved.update(k)), \
                    mock.patch("orchestrator.pipeline.run_qa_consult", side_effect=fake_consult), \
                    mock.patch("excel_report.parse_qa_report_with_ai", side_effect=parse or (lambda *a: [])), \
                    mock.patch("excel_report.generate_qa_excel", return_value="x.xlsx"), \
                    mock.patch.object(qc, "evaluate_document_exit_criteria", side_effect=evaluator or passing):
                r = app.test_client().post("/api/qa_consult", data={
                    "file": (io.BytesIO(b"%PDF"), "a.pdf"), "doc_type": "[]", "skill_id": "[]", "email": "x@example.invalid",
                    "group_name": "G", "group_type": "SRS"}, content_type="multipart/form-data")
                events = [json.loads(x[6:]) for x in r.get_data(as_text=True).split("\n\n") if x.startswith("data: ")]
        self.assertEqual(events[-1]["type"], "complete", events[-1])
        result = events[-1]["result"]["exit_criteria_eval"]
        self.assertEqual(saved["exit_criteria_eval"], result)
        return result

    OK = {"page_number": 1, "text": "REQ-001 เข้าสู่ระบบ"}

    def test_all_pages_read(self):
        self.assertEqual(self.scan([self.OK])["status"], "PASSED")

    def test_one_failed_page(self):
        r = self.scan([self.OK, {"page_number": 2, "text": "", "error": "503"}])
        self.assertEqual(r["status"], "INCOMPLETE")
        self.assertIn("1 จาก 2 หน้า (หน้า 2)", r["coverage_gaps"][0])

    def test_silently_empty_page(self):
        self.assertEqual(self.scan([self.OK, {"page_number": 2, "text": ""}])["status"], "INCOMPLETE")

    def test_blank_page_is_fine(self):
        self.assertEqual(self.scan([self.OK, {"page_number": 2, "text": "", "blank": True}])["status"], "PASSED")

    def test_unusable_native_text_after_failed_ocr(self):
        page = {"page_number": 2, "text": "a", "extraction_mode": "native_pdf_fallback"}
        self.assertEqual(self.scan([self.OK, page])["status"], "INCOMPLETE")

    def test_findings_parser_fell_back(self):
        def regex(text, name, info):
            info["source"] = "regex"
            return []
        self.assertEqual(self.scan([self.OK], parse=regex)["status"], "INCOMPLETE")

    def test_evaluation_crashed(self):
        def boom(*a, **k):
            raise RuntimeError("x")
        self.assertEqual(self.scan([self.OK], evaluator=boom)["status"], "INCOMPLETE")


class OutputTest(unittest.TestCase):
    def test_email_and_excel_do_not_say_passed(self):
        import email_service
        import openpyxl
        res = ec.incomplete_evaluation("อ่านไม่ได้ 1 หน้า")
        sent = []
        server = mock.MagicMock()
        server.__enter__.return_value = server
        for name in ("sendmail", "send_message"):
            getattr(server, name).side_effect = lambda *a, **k: sent.append(a)
        built = []
        real = email_service.MIMEText

        def text(body, *a, **k):
            built.append(body)
            return real(body, *a, **k)
        with mock.patch("smtplib.SMTP_SSL", return_value=server), mock.patch("smtplib.SMTP", return_value=server), \
                mock.patch.object(email_service, "MIMEText", side_effect=text), \
                mock.patch.dict(os.environ, {"GMAIL_USER": "t@example.invalid", "GMAIL_APP_PASSWORD": "x"}):
            email_service.send_qa_report("a@example.invalid", "SRS", "a.pdf", "r", exit_criteria_eval=res)
        html = "\n".join(built)
        self.assertIn("INCOMPLETE", html)
        self.assertNotIn("PASSED (", html)
        self.assertNotIn("ผ่านเกณฑ์มาตรฐานครบ", html)
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(excel_report, "REPORTS_DIR", __import__("pathlib").Path(tmp)):
            path = excel_report.generate_qa_excel("r", "a.pdf", exit_criteria_eval=res, qa_findings=[])
            wb = openpyxl.load_workbook(path)
            head = wb["Exit Criteria Checklist"]["A2"].value
            wb.close()
        self.assertIn("INCOMPLETE", head)
        self.assertIn("อ่านไม่ได้ 1 หน้า", head)



class FindingsAgainstTheDocument(unittest.TestCase):
    PAGES = [{'page_number': 1, 'text': 'SCR-A06 Modal ยกเลิก\nรูปที่ (Mockup) 1 Modal ยกเลิก\nSCR-A07 หน้ารายการ\nคำอธิบาย ยังไม่มภ\nี าพใน Mockup'},
             {'page_number': 2, 'text': 'SCR-A19 Card\nหน้าจอนี้ยังไม่มีภาพใน Mockup\nBR-AM-10 เที่ยวบินซ้ำ'}]

    def check(self, **finding):
        from core.qa_helpers import _check_findings_against_document
        return _check_findings_against_document([{'found_incorrect': '-', 'page_number': 2, 'recommendation': 'แก้', **finding}], self.PAGES)

    def test_a_picture_that_is_there_is_not_missing(self):
        self.assertEqual(self.check(issue='ขาดภาพหน้าต่างยกเลิก', location='หัวข้อ SCR-A06'), [])
        self.assertEqual(len(self.check(issue='ขาดภาพ Mockup', location='SCR-A07')), 1)
        self.assertEqual(len(self.check(issue='ขาดภาพ Mockup')), 1)  # no screen named, nothing to look up

    def test_page_of_the_code_it_is_located_at(self):
        f = self.check(issue='ขาดภาพ Mockup', location='SCR-A07', document_page='x.pdf — หน้า 2 SCR-A07', found_incorrect='ยังไม่มีภาพใน Mockup')[0]
        self.assertEqual((f['page_number'], f['document_page']), (1, 'x.pdf — หน้า 1 SCR-A07'))
        # The quote is only on the page the AI named: that page stays
        self.assertEqual(self.check(issue='ซ้ำ', location='SCR-A07', found_incorrect='เที่ยวบินซ้ำ')[0]['page_number'], 2)

    def test_a_code_from_another_document_is_said(self):
        f = self.check(issue='ไม่ระบุเงื่อนไข', correct_value='ตามกฎ BR-CMAN-11 และ BR-AM-10')[0]
        self.assertTrue(f['needs_review'])
        self.assertIn('(รหัส BR-CMAN-11 ไม่มีในเอกสารนี้', f['recommendation'])
        self.assertNotIn('needs_review', self.check(issue='ไม่ระบุเงื่อนไข', correct_value='ตาม BR-AM-10')[0])


if __name__ == "__main__":
    unittest.main()
