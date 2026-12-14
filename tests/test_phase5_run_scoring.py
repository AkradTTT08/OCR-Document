"""Phase 5: per-test results from Playwright, and an accuracy report built from them.

A skipped test must never count as passed, and scores must not exist when nothing ran.
"""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import agent_5_test_runner as runner  # noqa: E402
import agent_playwright_automation as pa  # noqa: E402

PID = "dc511db0-2b84-4cae-90f2-6f3ffebc9403"

SPEC = """import { test, expect } from '@playwright/test';
import { login } from './spectra_auth';
test.describe('Container List', () => {
  test.beforeEach(async ({ page }) => { await login(page); });
  test('69E-CLIS-001: columns', async ({ page }) => {
    await expect(page.getByRole('columnheader', { name: 'RCN No.' })).toBeVisible();
  });
  test('69E-CLIS-002: filter', async ({ page }) => {
    await page.getByLabel('Size').fill('20');
    await page.locator('#search').click();
    await expect(page.getByText('TCNU1234567')).toBeVisible();
  });
  test.fixme('69E-CLIS-003: needs Ezybus reply', async ({ page }) => {});
});
"""

CASES = [
    {"tc_id": "69E-CLIS-001", "req_code": "FR-CL-01", "title": "columns", "expected_result": "แสดงคอลัมน์ครบ"},
    {"tc_id": "69E-CLIS-002", "req_code": "FR-CL-01", "title": "filter", "expected_result": "แสดงเฉพาะตู้ที่ตรงเงื่อนไข"},
    {"tc_id": "69E-CLIS-003", "req_code": "FR-CL-11", "title": "ezybus", "expected_result": "สถานะ Accept"},
]


def pw_report(statuses):
    """Minimal Playwright JSON report: statuses = {tc_id: (test.status, result.status, annotations, error)}."""
    specs = []
    for tc_id, (status, rstatus, ann, err) in statuses.items():
        result = {"status": rstatus, "duration": 120}
        if err:
            result["error"] = {"message": err}
        specs.append({"title": f"{tc_id}: x", "tests": [{"status": status, "annotations": ann, "results": [result]}]})
    return {"suites": [{"title": "file.spec.ts", "specs": [], "suites": [{"title": "Container List", "specs": specs}]}]}


SKIP_ALL = pw_report({
    "69E-CLIS-001": ("skipped", "skipped", [{"type": "skip", "description": "ตั้งค่า SPECTRA_TEST_USERNAME ก่อนรัน"}], None),
    "69E-CLIS-002": ("skipped", "skipped", [{"type": "skip", "description": "ตั้งค่า SPECTRA_TEST_USERNAME ก่อนรัน"}], None),
    "69E-CLIS-003": ("skipped", "skipped", [{"type": "fixme"}], None),
})
MIXED = pw_report({
    "69E-CLIS-001": ("expected", "passed", [], None),
    "69E-CLIS-002": ("unexpected", "failed", [], "\x1b[31mError: locator.click: Timeout 5000ms\x1b[39m\n  at line 9"),
    "69E-CLIS-003": ("skipped", "skipped", [{"type": "fixme"}], None),
})


class ParseResultsTests(unittest.TestCase):
    def test_skipped_and_fixme_are_not_passed(self):
        rows = runner.parse_playwright_json_report(SKIP_ALL)
        self.assertEqual([r["status"] for r in rows], ["skipped", "skipped", "fixme"])
        self.assertEqual(rows[0]["tc_id"], "69E-CLIS-001")
        self.assertIn("SPECTRA_TEST_USERNAME", rows[0]["reason"])
        counts = runner.summarize_run_results(rows)
        self.assertEqual((counts["passed"], counts["executed"], counts["total"]), (0, 0, 3))
        self.assertEqual(runner.run_verdict(counts, True), "not_run")

    def test_failure_reason_is_first_line_without_colours(self):
        rows = runner.parse_playwright_json_report(MIXED)
        self.assertEqual([r["status"] for r in rows], ["passed", "failed", "fixme"])
        self.assertEqual(rows[1]["reason"], "Error: locator.click: Timeout 5000ms")
        counts = runner.summarize_run_results(rows)
        self.assertEqual(runner.run_verdict(counts, False), "failed")

    def test_verdicts(self):
        c = lambda **k: {**{"total": 0, "passed": 0, "failed": 0, "skipped": 0, "fixme": 0, "flaky": 0}, **k,
                         "executed": k.get("passed", 0) + k.get("failed", 0) + k.get("flaky", 0)}
        self.assertEqual(runner.run_verdict(c(total=2, passed=2), True), "passed")
        self.assertEqual(runner.run_verdict(c(total=3, passed=2, skipped=1), True), "partial")
        self.assertEqual(runner.run_verdict(c(), False), "error")

    def test_summary_lines_used_when_no_json(self):
        counts = runner.summarize_run_results([], "Running 8 tests using 1 worker\n\n  8 skipped\n")
        self.assertEqual((counts["total"], counts["skipped"], counts["executed"]), (8, 8, 0))


class DetailedRunTests(unittest.TestCase):
    def test_reads_json_report_and_removes_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            pdir = os.path.join(tmp, PID)
            os.makedirs(pdir)
            with open(os.path.join(pdir, "a.spec.ts"), "w", encoding="utf-8") as fh:
                fh.write(SPEC)
            cli = os.path.join(tmp, "node_modules", "@playwright", "test", "cli.js")
            os.makedirs(os.path.dirname(cli))
            open(cli, "w").close()
            seen = {}

            def fake_run(args, **kw):
                path = kw["env"]["PLAYWRIGHT_JSON_OUTPUT_FILE"]
                seen["path"], seen["args"] = path, args
                with open(path, "w", encoding="utf-8") as fh:
                    json.dump(SKIP_ALL, fh)
                return mock.MagicMock(returncode=0, stdout="  3 skipped", stderr="")

            with mock.patch.object(runner, "PLAYWRIGHT_TESTS_DIR", tmp), \
                    mock.patch.object(runner, "initialize_playwright_env"), \
                    mock.patch("agent_5_test_runner.shutil.which", return_value="node"), \
                    mock.patch("agent_5_test_runner.subprocess.run", side_effect=fake_run):
                run = runner.run_playwright_test_detailed(f"{PID}/a.spec.ts")
            self.assertTrue(run["success"])           # exit code 0 ...
            self.assertEqual(run["verdict"], "not_run")  # ... but nothing actually ran
            self.assertEqual(run["counts"]["skipped"], 2)
            self.assertIn("--reporter=list,json", seen["args"])
            self.assertFalse(os.path.exists(seen["path"]))


class AccuracyReportTests(unittest.TestCase):
    def setUp(self):
        self.prompts = []
        db = mock.MagicMock()
        self.patches = [
            mock.patch.object(pa, "get_db_connection", return_value=db),
            mock.patch.object(pa, "get_or_extract_project_test_cases", return_value=(True, {"test_cases": CASES})),
        ]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def _model(self, answer):
        def call(prompt, **kw):
            self.prompts.append(prompt)
            if isinstance(answer, Exception):
                raise answer
            return json.dumps(answer), None
        return mock.patch.object(pa, "call_gemini", side_effect=call)

    def test_all_skipped_has_no_pass_score_and_no_ai_call(self):
        rows = runner.parse_playwright_json_report(SKIP_ALL)
        with self._model({"tests": []}):
            ok, rep = pa.evaluate_automation_business_and_flow_accuracy(
                PID, "a.spec.ts", SPEC, run_results=rows, review_with_ai=False)
        self.assertTrue(ok)
        self.assertIsNone(rep["overall_accuracy_score"])
        self.assertEqual(rep["coverage_score"], 0)
        self.assertIsNone(rep["business_compliance_score"])
        self.assertEqual(rep["verdict_status"], "NOT_RUN")
        self.assertEqual(self.prompts, [])
        self.assertEqual([m["execution_status"] for m in rep["traceability_matrix"]], ["skipped", "skipped", "fixme"])
        self.assertTrue(any("SPECTRA_TEST_USERNAME" in r and "Phase 3" in r for r in rep["improvement_recommendations"]))

    def test_mixed_run_scores_come_from_results(self):
        rows = runner.parse_playwright_json_report(MIXED)
        ai = {"tests": [{"tc_id": "69E-CLIS-001", "assertion": "toBeVisible", "matches_expected": True},
                        {"tc_id": "69E-CLIS-002", "assertion": "getByText", "matches_expected": True},
                        {"tc_id": "69E-CLIS-003", "assertion": "", "matches_expected": False}]}
        with self._model(ai):
            ok, rep = pa.evaluate_automation_business_and_flow_accuracy(PID, "a.spec.ts", SPEC, run_results=rows)
        self.assertEqual(rep["overall_accuracy_score"], 33)   # 1 passed of 3 tests
        self.assertEqual(rep["coverage_score"], 67)           # 2 of 3 ran
        self.assertEqual(rep["business_compliance_score"], 67)
        self.assertEqual(rep["verdict_status"], "FAILED")
        self.assertEqual(rep["locator_resilience_score"], 75)  # 3 getBy* + 1 locator()
        row2 = rep["traceability_matrix"][1]
        self.assertEqual((row2["execution_status"], row2["accuracy_percent"]), ("failed", 0))
        self.assertIn("Timeout", row2["execution_reason"])

    def test_not_run_yet(self):
        with self._model({"tests": []}):
            ok, rep = pa.evaluate_automation_business_and_flow_accuracy(PID, "a.spec.ts", SPEC, run_results=None)
        self.assertIsNone(rep["overall_accuracy_score"])
        self.assertEqual(rep["verdict_label"], "ยังไม่ได้รันสคริปต์นี้")
        self.assertEqual(rep["traceability_matrix"][0]["execution_status"], "not_run")

    def test_ai_failure_gives_no_invented_numbers(self):
        rows = runner.parse_playwright_json_report(MIXED)
        with self._model(RuntimeError("quota")):
            ok, rep = pa.evaluate_automation_business_and_flow_accuracy(PID, "a.spec.ts", SPEC, run_results=rows)
        self.assertTrue(ok)
        self.assertIsNone(rep["business_compliance_score"])
        self.assertTrue(all(m["business_matched"] is None for m in rep["traceability_matrix"]))

    def test_only_this_files_cases_go_to_the_model(self):
        others = [{"tc_id": f"69E-VSED-{i:03d}", "expected_result": "x"} for i in range(1, 30)]
        rows = runner.parse_playwright_json_report(MIXED)
        with self._model({"tests": []}):
            pa.evaluate_automation_business_and_flow_accuracy(
                PID, "a.spec.ts", SPEC, run_results=rows, selected_test_cases=others + CASES)
        self.assertEqual(len(self.prompts), 1)
        self.assertNotIn("69E-VSED-001", self.prompts[0])
        self.assertIn("69E-CLIS-002", self.prompts[0])
        self.assertNotIn("94", self.prompts[0].split("ตอบเป็น JSON")[1])  # no high example scores


if __name__ == "__main__":
    unittest.main()
