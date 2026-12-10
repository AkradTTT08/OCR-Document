import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import agent_1_ingestion as a1  # noqa: E402
import agent_playwright_automation as apa  # noqa: E402


class TestRequirementSource(unittest.TestCase):
    def test_test_documents_are_not_requirement_sources(self):
        for cat in ("TestCase", "Test Report", "UAT Result", "Defect Log"):
            self.assertFalse(a1.is_requirement_source(cat), cat)
        for cat in ("SRS", "Requirements", "TOR/SOW", "Reference", None):
            self.assertTrue(a1.is_requirement_source(cat), cat)

    def test_extraction_skips_test_case_document(self):
        with mock.patch.object(a1, "_doc_category", return_value="TestCase"), \
             mock.patch.object(a1, "call_gemini") as model:
            ok, msg = a1.extract_requirements_from_text("FR-VS-01 x", "p", "d")
        self.assertFalse(ok)
        self.assertIn("TestCase", msg)
        model.assert_not_called()


class TestStrategyHelpers(unittest.TestCase):
    def test_normalise_eval_clamps_and_labels(self):
        e = apa._normalise_eval({"req_code": "WRONG", "decision": "manual_only", "roi_score": "130",
                                 "priority": "p9", "why_or_why_not": "x"},
                                {"req_code": "FR-VS-01", "title": "T", "source_doc": "SRS"})
        self.assertEqual(e["req_code"], "FR-VS-01")
        self.assertEqual(e["decision"], "MANUAL_ONLY")
        self.assertEqual(e["roi_score"], 100)
        self.assertEqual(e["priority"], "P2")
        self.assertFalse(e["selected_for_script"])
        self.assertTrue(e["ai_evaluated"])

    def test_heuristic_eval_is_marked(self):
        e = apa._heuristic_eval({"req_code": "FR-X-01", "title": "ส่งออกรายงาน PDF"}, 0)
        self.assertFalse(e["ai_evaluated"])
        self.assertEqual(e["decision"], "SELECTIVE")
        self.assertTrue(e["why_or_why_not"].startswith("(ประเมินอัตโนมัติ"))

    def test_phases_cover_every_requirement(self):
        evals = [{"req_code": c, "decision": d, "priority": p} for c, d, p in
                 [("A", "MUST_AUTOMATE", "P0"), ("B", "MUST_AUTOMATE", "P1"), ("C", "SELECTIVE", "P2"),
                  ("D", "MANUAL_ONLY", "P3"), ("E", "MANUAL_ONLY", "P1")]]
        phases = apa._build_phases(evals)
        got = sorted(c for ph in phases for c in ph["target_reqs"])
        self.assertEqual(got, ["A", "B", "C", "D", "E"])


TC_DOC = """# Test Case Manifest

## Sheet: Test Case VSED
- **Module / Function:** Vessel Schedule / จัดการข้อมูลกำหนดการเรือ

| Test Case ID | Test Case Objective | Test Step | Test Data | Test Type | Expected Result | Remark | Automate | Req No. |
| :--- | :--- | :--- | :--- | :---: | :--- | :--- | :---: | :---: |
| 69E-VSED-001 | ดูตาราง | 1. ล็อกอิน<br>2. เปิดเมนู | N/A | Positive | แสดงตาราง | Priority: High | TRUE | FR-VS-01, BR-08 |
| 69E-VSED-002 | ตรวจสีปุ่ม | 1. เปิดเมนู | N/A | Negative | สีถูกต้อง | Priority: Low | FALSE | FR-VS-02 |

| Summary | Count |
| :--- | :--- |
| Total | 2 |
"""


class TestTestCaseTableParser(unittest.TestCase):
    def test_reads_every_row_as_written(self):
        cases = apa.parse_test_case_tables(TC_DOC, "TC.md")
        self.assertEqual([c["tc_id"] for c in cases], ["69E-VSED-001", "69E-VSED-002"])
        first, second = cases
        self.assertEqual(first["module"], "Vessel Schedule")
        self.assertEqual(first["test_steps"], ["1. ล็อกอิน", "2. เปิดเมนู"])
        self.assertEqual(first["req_code"], "FR-VS-01")
        self.assertEqual(first["business_rule"], "BR-08")
        self.assertEqual(first["priority"], "P0")
        self.assertTrue(first["automatable"])
        self.assertEqual(second["priority"], "P2")
        self.assertFalse(second["automatable"])


class TestAlignmentCoverage(unittest.TestCase):
    def test_links_test_cases_to_matching_srs_and_reports_gaps(self):
        import agent_3_alignment as a3
        reqs = [
            {"req_code": "FR-VS-01", "title": "Sea list", "source_doc": "SRS_Sea-Manifest.pdf"},
            {"req_code": "FR-VS-01", "title": "Air list", "source_doc": "SRS_AirManifest.pdf"},
            {"req_code": "FR-VS-02", "title": "Sea edit", "source_doc": "SRS_Sea-Manifest.pdf"},
            {"req_code": "NFR-01", "title": "Speed", "source_doc": "SRS_Sea-Manifest.pdf"},
        ]
        tcs = [
            {"tc_id": "T1", "req_code": "FR-VS-01, BR-08", "type": "Positive", "source_doc": "Test Case SEA.md"},
            {"tc_id": "T2", "req_code": "FR-VS-01", "type": "Negative", "source_doc": "Test Case SEA.md"},
            {"tc_id": "T3", "req_code": "FR-VS-02", "type": "Positive", "source_doc": "Test Case SEA.md"},
            {"tc_id": "T4", "req_code": "FR-ZZ-09", "type": "Positive", "source_doc": "Test Case SEA.md"},
        ]
        cov = a3.compute_test_coverage(reqs, tcs)
        counts = [r["test_cases"] for r in cov["per_requirement"]]
        self.assertEqual(counts, [2, 0, 1, 0])          # Sea FR-VS-01 only, not the Air one
        self.assertEqual(cov["totals"]["covered"], 2)
        self.assertEqual(cov["totals"]["orphan_test_cases"], 1)
        gaps = {(g["req_code"], g["source_doc"]): g for g in cov["gaps"]}
        self.assertEqual(gaps[("FR-VS-01", "SRS_AirManifest.pdf")]["severity"], "High")
        self.assertIn("Negative", gaps[("FR-VS-02", "SRS_Sea-Manifest.pdf")]["issue"])
        self.assertEqual(gaps[("NFR-01", "SRS_Sea-Manifest.pdf")]["severity"], "Medium")
        self.assertIn(("FR-ZZ-09", ""), gaps)


if __name__ == "__main__":
    unittest.main()
