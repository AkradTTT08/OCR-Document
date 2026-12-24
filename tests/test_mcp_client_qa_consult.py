"""QA Consult over MCP where the client's model writes the audit: Spectra must make no AI call."""
import asyncio
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

import mcp_server  # noqa: E402
from orchestrator.state import QAState  # noqa: E402
from routes import exit_criteria  # noqa: E402

DOC = "--- [หน้า 1 | หน้าปก] ---\nSRS ระบบตัวอย่าง\n--- [หน้า 3 | เนื้อหาหลัก] ---\nREQ-001 ผู้ใช้ค้นหาตู้ได้"
ITEMS = [
    {"item_code": "1.1", "category": "Defect & Comment Resolution", "question_text": "ไม่มี Defect Critical/High คงค้าง",
     "target_metric": "0", "severity": "Critical", "is_mandatory": True},
    {"item_code": "3.1", "category": "Format & Consistency", "question_text": "คำผิดไม่เกินเกณฑ์",
     "target_metric": "< 1%", "severity": "Minor", "is_mandatory": False},
]


def run(coro):
    return asyncio.run(coro)


def fake_ctx(*_a, **_k):
    state = QAState(project_id="11111111-1111-1111-1111-111111111111", project_name="Demo", doc_type="SRS",
                    skill_instructions="", kb_context="REQ-001 ค้นหาตู้", prev_report_context="",
                    original_text=DOC, instruction="ตรวจ")
    return {"state": state, "pages_list": [], "enriched_doc_content": DOC,
            "resolved_pid": state.project_id, "project_name": "Demo", "project_code": "DEMO", "is_explicit": True}


def no_ai(*_a, **_k):
    raise AssertionError("Spectra called an AI model in the client-side flow")


class ClientSideQAConsultTests(unittest.TestCase):
    def setUp(self):
        mcp_server._CLIENT_QA.clear()
        patches = [
            # the caller and project check has its own tests: test_mcp_qa_consult_access.py
            mock.patch.object(mcp_server, "_authenticate", return_value=({"id": "7", "projects": None}, None)),
            mock.patch.object(mcp_server, "_resolve_project",
                              return_value=("11111111-1111-1111-1111-111111111111", "Demo", "DEMO")),
            mock.patch.object(mcp_server, "_qa_consult_context", side_effect=fake_ctx),
            mock.patch("orchestrator.agents.generate_content_with_rotation", side_effect=no_ai),
            mock.patch("ocr_engine._get_gemini_client", side_effect=no_ai),
            mock.patch("excel_report.parse_qa_report_with_ai", side_effect=no_ai),
            mock.patch.object(exit_criteria, "_get_gemini_client", side_effect=no_ai, create=True),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def _evaluator(self, doc_text, doc_type="ALL", project_id=None, qa_findings=None, custom_items_override=None,
                   dry_run=False, prompt_only=False, ai_items=None, filename=None):
        # the real evaluator, with fixed items and no database
        return exit_criteria.evaluate_document_exit_criteria(doc_text, doc_type, None, qa_findings, ITEMS, True,
                                                             prompt_only, ai_items)

    def test_full_flow_without_spectra_ai(self):
        prep = json.loads(run(mcp_server.prepare_qa_consult("DEMO", DOC, filename="srs.md", email="")))
        self.assertEqual(prep["status"], "READY")
        self.assertIn("REQ-001", prep["audit"]["user_prompt"])
        self.assertIn("System QA", prep["audit"]["system_instruction"])
        pid = prep["prepare_id"]

        findings = [{"issue": "ไม่มี Acceptance Criteria", "severity": "high", "page_number": "3"},
                    {"issue": "", "severity": "Low"}]
        with mock.patch.object(mcp_server, "_import_exit_evaluator", return_value=self._evaluator):
            step2 = json.loads(run(mcp_server.submit_qa_consult_report(pid, "# รายงาน\nพบ 1 ประเด็น", findings)))
        self.assertEqual(step2["status"], "NEEDS_EXIT_CRITERIA")
        self.assertEqual(step2["findings_kept"], 1)
        self.assertEqual([i["item_code"] for i in step2["exit_criteria"]["items"]], ["1.1", "3.1"])
        self.assertNotIn("ผู้ใช้ค้นหาตู้ได้", step2["exit_criteria"]["prompt"])   # the document is not sent back
        self.assertIn(exit_criteria.EXIT_CRITERIA_DOC_PLACEHOLDER, step2["exit_criteria"]["prompt"])

        saved = {}
        with mock.patch.object(mcp_server, "_import_exit_evaluator", return_value=self._evaluator), \
                mock.patch("db_ingestion.save_qa_transaction", side_effect=lambda **kw: saved.update(kw) or "tx-1"):
            final = json.loads(run(mcp_server.submit_exit_criteria_result(
                pid, json.dumps([{"item_code": "1.1", "status": "PASS"}, {"item_code": "3.1", "status": "PASS"}]))))
        self.assertEqual((final["status"], final["transaction_id"], final["evaluated_by"]), ("SUCCESS", "tx-1", "mcp_client"))
        ec = final["exit_criteria"]
        # Spectra's own cross-check overrides the client: a High finding fails item 1.1
        self.assertEqual({i["item_code"]: i["status"] for i in ec["items"]}["1.1"], "FAIL")
        self.assertFalse(ec["verified"])
        self.assertTrue(saved["qa_report"].startswith(mcp_server.CLIENT_EVALUATED_NOTE))
        self.assertEqual(saved["qa_findings"][0]["severity"], "High")
        self.assertNotIn(pid, mcp_server._CLIENT_QA)

    def test_steps_out_of_order_and_unknown_id(self):
        self.assertIn("not found", run(mcp_server.submit_qa_consult_report("nope", "r", [])))
        pid = json.loads(run(mcp_server.prepare_qa_consult("DEMO", DOC)))["prepare_id"]
        self.assertIn("submit_qa_consult_report", run(mcp_server.submit_exit_criteria_result(pid, [])))
        self.assertIn("must be a JSON array", run(mcp_server.submit_qa_consult_report(pid, "r", "not json")))
        self.assertIn("empty", run(mcp_server.submit_qa_consult_report(pid, "  ", [])))

    def test_client_pass_is_never_a_spectra_pass(self):
        ec = mcp_server.mark_client_evaluated({"status": "PASSED", "summary_remarks": "ok"})
        self.assertEqual((ec["status"], ec["client_status"], ec["evaluated_by"]), ("UNVERIFIED_PASSED", "PASSED", "mcp_client"))
        self.assertEqual(mcp_server.mark_client_evaluated({"status": "REJECTED"})["status"], "REJECTED")


if __name__ == "__main__":
    unittest.main()
