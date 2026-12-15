import os
import sys
import unittest
from unittest import mock

BACKEND = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend")
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import agent_failure_cause as fc  # noqa: E402
import agent_testcase_overrides as ov  # noqa: E402

PID = "00000000-0000-4000-8000-000000000001"


class ObservedTests(unittest.TestCase):
    """What the system really did, for a case awaiting the BA."""

    def spec_test(self, notes=(), message=""):
        return {"status": "failed", "error": {"message": message},
                "notes": [{"type": "fail", "text": "NEEDS CONFIRMATION: Expected Result ให้แจ้ง 'Invalid Date Format'"},
                          *notes]}

    def test_evidence_note_first(self):
        t = self.spec_test([{"type": "evidence", "text": 'Arrival Date "abc-def" · ข้อความ: -'}],
                           'Error: x\nReceived string:  ""')
        c = fc.classify(t)
        self.assertEqual(c["who"], fc.SPEC)
        self.assertEqual(c["actual"], 'Arrival Date "abc-def" · ข้อความ: -')

    def test_received_value_when_no_evidence(self):
        self.assertEqual(fc.classify(self.spec_test(message='Error: x\nReceived string:  ""'))["actual"],
                         "ระบบไม่แสดงข้อความ (ค่าว่าง)")
        self.assertEqual(fc.classify(self.spec_test(message='Error: x\nReceived string: "ไม่พบข้อมูล"'))["actual"],
                         'ค่าที่ได้จริง: "ไม่พบข้อมูล"')

    def test_no_actual_for_script_problems(self):
        t = {"status": "failed", "error": {"message": "TypeError: x is not a function\nReceived: 1"}}
        self.assertNotIn("actual", fc.classify(t))


class OverrideTests(unittest.TestCase):
    def test_apply_overrides_replaces_expected_and_marks_it(self):
        tcs = [{"tc_id": "A-1", "expected_result": "แจ้ง 'Invalid Date Format'"}, {"tc_id": "A-2", "expected_result": "x"}]
        rows = {"A-1": {"expected_result": "ระบบไม่รับค่าวันที่ผิดรูปแบบ และไม่นำไปค้นหา", "previous_expected": "แจ้ง 'Invalid Date Format'",
                        "observed": "ข้อความ: -", "updated_by": "qa", "updated_at": "2026-12-16T01:00:00"}}
        self.assertEqual(ov.apply_overrides(PID, tcs, rows), ["A-1"])
        self.assertEqual(tcs[0]["expected_result"], "ระบบไม่รับค่าวันที่ผิดรูปแบบ และไม่นำไปค้นหา")
        self.assertEqual(tcs[0]["expected_adjusted"]["previous_expected"], "แจ้ง 'Invalid Date Format'")
        self.assertNotIn("expected_adjusted", tcs[1])
        self.assertEqual(ov.apply_overrides(PID, tcs, rows), [])   # already applied

    def test_save_rejects_bad_input_before_the_database(self):
        with mock.patch.object(ov, "get_db_connection") as db:
            with self.assertRaises(ValueError):
                ov.save_override(PID, "../x", "text")
            with self.assertRaises(ValueError):
                ov.save_override(PID, "A-1", "   ")
            with mock.patch.object(ov, "_current_test_case", return_value=None), self.assertRaises(ValueError):
                ov.save_override(PID, "A-1", "text")
        db.assert_not_called()

    def test_suggest_uses_ai_text_and_falls_back(self):
        tc = {"tc_id": "A-1", "title": "วันที่ผิดรูปแบบ", "expected_result": "แจ้ง 'Invalid Date Format'", "test_steps": ["1. กรอก abc"]}
        with mock.patch.object(ov, "_current_test_case", return_value=tc), \
             mock.patch("gemini_utils.call_gemini", return_value=("Expected Result ใหม่: ระบบไม่รับค่าและไม่ค้นหาตามวันที่", {})):
            s = ov.suggest_expected(PID, "A-1", "ข้อความ: -")
        self.assertEqual((s["suggestion"], s["ai"], s["current_expected"]),
                         ("ระบบไม่รับค่าและไม่ค้นหาตามวันที่", True, "แจ้ง 'Invalid Date Format'"))
        with mock.patch.object(ov, "_current_test_case", return_value=tc), \
             mock.patch("gemini_utils.call_gemini", side_effect=RuntimeError("quota")):
            s = ov.suggest_expected(PID, "A-1", "ข้อความ: -")
        self.assertFalse(s["ai"])
        self.assertIn("ระบบจริง: ข้อความ: -", s["suggestion"])


MD = """# Test Case

| Test Case ID | Objective | Expected Result | Remark | Updated By |
| :--- | :--- | :--- | :--- | :--- |
| A-1 | a | x | - | QA Team |
| A-2 | b \\| c | ระบบแสดง 'Invalid Date Format' | Priority: Medium | QA Team |

| Other | Table |
| --- | --- |
| A-2 | not a test case row |
"""


class DocumentTests(unittest.TestCase):
    """BA confirmation writes the Expected Result into the Knowledge Management document."""

    def test_replace_only_that_cell_and_updated_by(self):
        new, old = ov.replace_expected_in_markdown(MD, "A-2", "ระบบไม่ค้นหา | ไม่แจ้ง\nบรรทัดสอง", "ba.user")
        self.assertEqual(old, "ระบบแสดง 'Invalid Date Format'")
        self.assertIn("| A-2 | b \\| c | ระบบไม่ค้นหา \\| ไม่แจ้ง<br>บรรทัดสอง | Priority: Medium | ba.user |", new)
        self.assertEqual([l for l in MD.split("\n") if not l.startswith("| A-2 | b")],
                         [l for l in new.split("\n") if not l.startswith("| A-2 | b")])

    def test_parser_reads_the_new_value(self):
        from agent_playwright_automation import parse_test_case_tables
        new, _ = ov.replace_expected_in_markdown(MD, "A-2", "ระบบไม่ค้นหา", "ba.user")
        self.assertEqual({t["tc_id"]: t["expected_result"] for t in parse_test_case_tables(new, "tc.md")}["A-2"], "ระบบไม่ค้นหา")

    def test_missing_row_or_column(self):
        with self.assertRaises(ValueError):
            ov.replace_expected_in_markdown(MD, "A-9", "x")
        with self.assertRaises(ValueError):
            ov.replace_expected_in_markdown("| Test Case ID | Objective |\n| --- | --- |\n| A-1 | a |\n", "A-1", "x")

    def pending(self, status="pending"):
        return {"A-2": {"expected_result": "ระบบไม่ค้นหา", "previous_expected": "ระบบแสดง 'Invalid Date Format'",
                        "status": status, "doc_name": "tc.md"}}

    def test_confirm_writes_the_document_and_marks_confirmed(self):
        with mock.patch.object(ov, "get_overrides", return_value=self.pending()), \
             mock.patch.object(ov, "_find_test_case_doc", return_value=("d1", "tc.md", MD)), \
             mock.patch("db_ingestion.update_markdown_document", return_value=(True, "ok")) as upd, \
             mock.patch.object(ov, "_set_status") as st:
            out = ov.confirm_override(PID, "A-2", "ba.user")
        self.assertEqual((out["status"], out["doc_name"]), ("confirmed", "tc.md"))
        self.assertIn("| A-2 | b \\| c | ระบบไม่ค้นหา |", upd.call_args.kwargs["new_markdown_text"])
        self.assertIn("status = 'confirmed'", st.call_args.args[2])

    def test_confirm_without_a_document_is_refused(self):
        with mock.patch.object(ov, "get_overrides", return_value=self.pending()), \
             mock.patch.object(ov, "_find_test_case_doc", return_value=None), \
             mock.patch("db_ingestion.update_markdown_document") as upd, self.assertRaises(ValueError):
            ov.confirm_override(PID, "A-2", "ba.user")
        upd.assert_not_called()

    def test_reject_of_confirmed_restores_document_and_test_case(self):
        conn = mock.MagicMock()
        with mock.patch.object(ov, "get_overrides", return_value=self.pending("confirmed")), \
             mock.patch.object(ov, "_find_test_case_doc", return_value=("d1", "tc.md", MD.replace("ระบบแสดง 'Invalid Date Format'", "ระบบไม่ค้นหา"))), \
             mock.patch("db_ingestion.update_markdown_document", return_value=(True, "ok")) as upd, \
             mock.patch.object(ov, "get_db_connection", return_value=conn), \
             mock.patch("agent_playwright_automation.update_project_test_case") as tcu:
            out = ov.reject_override(PID, "A-2", "ba.user")
        self.assertEqual(out["expected_result"], "ระบบแสดง 'Invalid Date Format'")
        self.assertIn("ระบบแสดง 'Invalid Date Format'", upd.call_args.kwargs["new_markdown_text"])
        self.assertIn("DELETE FROM qa_testcase_overrides", conn.cursor.return_value.execute.call_args.args[0])
        tcu.assert_called_once_with(PID, "A-2", {"expected_result": "ระบบแสดง 'Invalid Date Format'"})

    def test_reject_of_pending_leaves_the_document(self):
        with mock.patch.object(ov, "get_overrides", return_value=self.pending()), \
             mock.patch.object(ov, "_find_test_case_doc") as find, \
             mock.patch.object(ov, "get_db_connection"), \
             mock.patch("agent_playwright_automation.update_project_test_case"):
            ov.reject_override(PID, "A-2", "ba.user")
        find.assert_not_called()


if __name__ == "__main__":
    unittest.main()
