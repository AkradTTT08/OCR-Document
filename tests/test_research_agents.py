"""QA Research reads the work of the other agents of the selected project."""
import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import db_ingestion as d  # noqa: E402
import research_agents as ra  # noqa: E402


def _t(tc, status, **kw):
    return dict({"tc_id": tc, "status": status, "title": f"{tc}: ชื่อ {tc}"}, **kw)


SCRIPT = {"who": "script", "label": "สคริปต์ทดสอบต้องแก้", "explain": "selector ผิด", "sure": True}


class LatestResults(unittest.TestCase):
    def test_a_real_result_wins_over_a_newer_skip(self):
        runs = [("2026-12-16", [_t("TC-001", "skipped"), _t("TC-002", "skipped")]),
                ("2026-12-15", [_t("TC-001", "passed")]), ("2026-12-14", [_t("TC-001", "failed")])]
        r = ra.latest_results(runs)
        self.assertEqual((r["TC-001"]["status"], r["TC-002"]["status"]), ("passed", "skipped"))

    def test_any_failure_in_the_latest_run_counts_and_pending_is_ignored(self):
        r = ra.latest_results([("2026-12-16", [_t("TC-001", "passed"), _t("TC-001", "failed"), _t("TC-002", "pending")])])
        self.assertEqual(r["TC-001"]["status"], "failed")
        self.assertNotIn("TC-002", r)


class Sections(unittest.TestCase):
    def setUp(self):
        self.runs = [("2026-12-16 10:00:00", [_t("TC-001", "passed")] + [_t(f"TC-{i:03d}", "failed", cause=SCRIPT) for i in range(2, 90)])]
        self.results = ra.latest_results(self.runs)

    def test_run_totals_are_complete_even_when_the_list_is_cut(self):
        s = ra.runs_section(self.runs, self.results, {}, 100, "x", 3000)
        self.assertLessEqual(len(s), 3000)
        self.assertIn("ผ่าน 1 · ไม่ผ่าน 88", s)
        self.assertIn("ยังไม่เคยรัน 11 จากทั้งหมด 100", s)
        self.assertIn("สคริปต์ทดสอบต้องแก้ 88 ข้อ", s)
        self.assertIn("ที่ไม่ได้แสดง", s)

    def test_unconfirmed_defects_are_counted_apart(self):
        bug = lambda sure: {"who": "system", "label": "ระบบที่ทดสอบทำงานผิด", "sure": sure}
        runs = [("2026-12-16", [_t(f"TC-{i:03d}", "failed") for i in range(1, 6)])]
        with patch("research_agents._cause", side_effect=lambda t: bug(t["tc_id"] == "TC-001")):
            s = ra.runs_section(runs, ra.latest_results(runs), {}, 5, "", 3000)
        self.assertIn("ยืนยันแล้วว่าเป็นบัก 1 ข้อ", s)
        self.assertIn("ยืนยัน 4 ข้อ", s)

    def test_named_case_comes_first_even_when_it_passed(self):
        s = ra.runs_section(self.runs, self.results, {}, 100, "TC-001 กับ TC-077 เป็นไง", 3000)
        self.assertIn("TC-001 PASSED", s)
        self.assertLess(s.index("TC-077"), s.index("TC-002"))

    def test_test_cases_show_latest_result_and_adjusted_expected(self):
        tcs = [{"tc_id": f"TC-{i:03d}", "title": "t", "module": "M", "type": "Positive", "expected": "เดิม"} for i in range(1, 200)]
        s = ra.testcases_section(tcs, self.results, {"TC-150": {"expected_result": "ค่าใหม่"}}, "TC-150", 4000)
        self.assertIn("(199 ข้อ)", s)
        self.assertLess(s.index("TC-150"), s.index("TC-001"))
        self.assertIn("ค่าใหม่", s)
        self.assertLessEqual(len(s), 4000)

    def test_security_keeps_latest_scan_per_target_worst_first(self):
        scan = lambda score: {"mode": "web_url", "target": "https://x/", "score": score, "grade": "A", "severity": {}, "created_at": "",
                              "findings": [{"severity": "Low", "title": "ต่ำ"}, {"severity": "High", "title": "สูง"}]}
        s = ra.security_section([scan(90), scan(10)], 3000)
        self.assertNotIn("คะแนน 10", s)
        self.assertLess(s.index("สูง"), s.index("ต่ำ"))

    def test_k6_scripts_of_another_project_are_dropped_and_never_called_results(self):
        raw = [{"project_id": "p2", "name": "other"}, {"project_id": "p1", "name": "mine", "code": "import http"}, "junk"]
        reports = ra.normalize_perf_reports(raw, "p1")
        self.assertEqual([r["name"] for r in reports], ["mine"])
        self.assertIn("ไม่มีผลการรันจริง", ra.performance_section(reports, 2000))

    def test_k6_runs_carry_their_verdict_and_unfinished_ones_never_pass(self):
        run = lambda v: {"menu": "ค้นหา", "name": "load", "verdict": v, "config": {"vus": 5}, "summary": {"p95": 321}, "started_at": ""}
        s = ra.performance_runs_section([run("failed"), run(None)], 2000)
        self.assertIn("ไม่ผ่านเกณฑ์", s)
        self.assertIn("p95 321", s)
        self.assertIn("ห้ามสรุปว่าผ่าน", s.splitlines()[-1])
        self.assertEqual(ra.performance_runs_section([], 900), "")

    def test_nothing_saved_gives_no_section(self):
        self.assertEqual([ra.runs_section([], {}, {}, 0, "", 900), ra.testcases_section([], {}, {}, "", 900),
                          ra.strategy_section(None, {}, 900), ra.security_section([], 900), ra.performance_section([], 900)], [""] * 5)


class FocusAndBudget(unittest.TestCase):
    def test_agent_named_in_the_question(self):
        self.assertEqual(ra.focused_agents("ดร.ภูผา เจออะไรบ้าง"), ["security"])
        self.assertEqual(ra.focused_agents("ลูกค้าแจ้งว่าบันทึกไม่ได้"), [])

    def test_roster_says_who_has_no_work(self):
        s = ra._roster({"security": "ผลสแกน 2 ครั้ง"})
        self.assertIn("QA Security): ผลสแกน 2 ครั้ง", s)
        self.assertEqual(s.count("ยังไม่มีผลงานในโครงการนี้"), len(ra.AGENTS) - 1)

    def test_focused_section_comes_before_documents_and_small_projects_keep_agent_work(self):
        parts = {"meta": "META", "agents": "AGENTS", "excerpts": "EXCERPTS", "fulldocs": "FULLDOCS" + "x" * 79000,
                 "runs": "RUNS", "security": "SECURITY"}
        text = d._fit_context(parts, [], "q", [], 50000, focus=["security"])
        self.assertLess(text.index("SECURITY"), text.index("EXCERPTS"))
        self.assertIn("RUNS", text)
        self.assertLessEqual(len(text), 50000)

    def test_bad_project_id_reads_nothing(self):
        self.assertEqual(ra.build_agent_work("not-a-uuid", "q")["sections"], {})


if __name__ == "__main__":
    unittest.main()
