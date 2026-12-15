import json
import os
import sys
import tempfile
import unittest
from unittest import mock

BACKEND = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend")
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import agent_live_run as live  # noqa: E402
import agent_playwright_automation as pa  # noqa: E402

PID = "dc511db0-2b84-4cae-90f2-6f3ffebc9403"


def fake_state():
    return {
        "status": "done", "total": 3, "current": None,
        "tests": [
            {"idx": 0, "title": "69E-CLIS-001: แสดงคอลัมน์", "tc_id": "69E-CLIS-001", "file": f"{PID}/a.spec.ts",
             "line": 10, "status": "passed", "duration_ms": 1200, "reason": "", "error": None,
             "screenshot": "t0_final.png",
             "steps": [{"n": 1, "title": "Navigate", "hook": "beforeEach hook", "status": "passed",
                        "duration_ms": 300, "location": {"file": f"{PID}/spectra_auth.ts", "line": 30},
                        "error": "", "image": "t0_s1.jpg"}]},
            {"idx": 1, "title": "69E-CLIS-002: กรอง <b>", "tc_id": "69E-CLIS-002", "file": f"{PID}/a.spec.ts",
             "line": 20, "status": "failed", "duration_ms": 3400, "reason": "Error: expect failed",
             "screenshot": "t1_final.png",
             "error": {"message": "Error: expect(locator).toBeVisible() failed <script>",
                       "location": {"file": f"{PID}/a.spec.ts", "line": 24, "column": 5},
                       "snippet": "> 24 | await expect(x).toBeVisible();", "step": 2},
             "steps": [{"n": 1, "title": "Navigate", "hook": "", "status": "passed", "duration_ms": 1,
                        "location": None, "error": "", "image": None},
                       {"n": 2, "title": "Expect \"toBeVisible\"", "hook": "", "status": "failed",
                        "duration_ms": 3000, "location": {"file": f"{PID}/a.spec.ts", "line": 24},
                        "error": "element(s) not found", "image": None}]},
            {"idx": 2, "title": "69E-CLIS-003: รอข้อมูล", "tc_id": "69E-CLIS-003", "file": f"{PID}/a.spec.ts",
             "line": 30, "status": "fixme", "duration_ms": 0, "reason": "ต้องเตรียมข้อมูล", "error": None,
             "screenshot": None, "steps": []},
        ],
    }


class LiveRunTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.run_dir = os.path.join(self.tmp.name, "run")
        os.makedirs(os.path.join(self.run_dir, "img"))
        with open(os.path.join(self.run_dir, "state.json"), "w", encoding="utf-8") as fh:
            json.dump(fake_state(), fh)
        for name in ("t0_final.png", "t1_final.png", "t0_s1.jpg"):
            with open(os.path.join(self.run_dir, "img", name), "wb") as fh:
                fh.write(b"\x89PNG fake")
        with open(os.path.join(self.tmp.name, "secret.txt"), "w") as fh:
            fh.write("x")
        self.job = {"job_id": "a" * 32, "project_id": PID, "files": [f"{PID}/a.spec.ts"], "status": "done",
                    "run_dir": self.run_dir, "started_at": "2026-12-14T10:00:00",
                    "test_cases": {"69E-CLIS-001": {"tc_id": "69E-CLIS-001", "title": "ตรวจคอลัมน์",
                                                    "req_code": "FR-CL-01", "expected_result": "ครบ"}}}

    def test_results_and_counts_from_state(self):
        rows = live.results_from_state(fake_state())
        self.assertEqual([r["status"] for r in rows], ["passed", "failed", "fixme"])
        self.assertEqual(rows[1]["tc_id"], "69E-CLIS-002")
        counts = live.summarize_run_results(rows)
        self.assertEqual((counts["passed"], counts["failed"], counts["fixme"], counts["executed"]), (1, 1, 1, 2))
        self.assertEqual(live.run_verdict(counts, False), "failed")

    def test_status_attaches_test_case(self):
        st = live.job_status(self.job)
        tests = st["state"]["tests"]
        self.assertEqual(tests[0]["test_case"]["req_code"], "FR-CL-01")
        self.assertIsNone(tests[1]["test_case"])
        self.assertIn("output", st)

    def test_image_path_is_confined(self):
        self.assertTrue(live.image_path(self.job, "t0_s1.jpg"))
        self.assertIsNone(live.image_path(self.job, "../secret.txt"))
        self.assertIsNone(live.image_path(self.job, "..\\secret.txt"))
        self.assertIsNone(live.image_path(self.job, "missing.jpg"))
        self.assertIsNone(live.image_path(self.job, "frame"))   # no live frame yet

    def test_get_job_checks_project_and_id(self):
        with mock.patch.dict(live._JOBS, {self.job["job_id"]: self.job}):
            self.assertIs(live.get_job("a" * 32, PID), self.job)
            self.assertIsNone(live.get_job("a" * 32, "11111111-1111-4111-8111-111111111111"))
            self.assertIsNone(live.get_job("../x", PID))
            self.assertIsNone(live.get_job("a" * 32, "not-a-uuid"))

    def test_report_shows_error_location_and_escapes(self):
        html = live.build_report_html(self.job, "69E")
        self.assertIn("69E-CLIS-002", html)
        self.assertIn(f"{PID}/a.spec.ts:24", html)              # where the error happened
        self.assertIn("ขั้นตอนที่ 2", html)                      # which step failed
        self.assertIn("FR-CL-01", html)                          # Test Case behind the test
        self.assertNotIn("<script>", html)                       # error text is escaped
        self.assertIn("&lt;b&gt;", html)
        self.assertIn("data:image/png;base64,", html)            # failure screenshot embedded

    def test_start_rejects_files_outside_project(self):
        with self.assertRaises(ValueError):
            live.start_live_run(PID, ["11111111-1111-4111-8111-111111111111/a.spec.ts"])
        with self.assertRaises(ValueError):
            live.start_live_run(PID, [])
        with self.assertRaises(ValueError):
            live.start_live_run(PID, ["../package.json"])


class AuthHelperLiveViewTests(unittest.TestCase):
    def test_helper_streams_only_when_enabled(self):
        ts = pa.build_auth_helper("https://staging.example.com")
        self.assertIn("process.env.SPECTRA_LIVE_DIR", ts)
        self.assertIn("await startLiveView(page);", ts)
        self.assertIn("Page.startScreencast", ts)

    def test_old_helper_is_upgraded_keeping_url(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "spectra_auth.ts")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("export const BASE_URL = process.env.SPECTRA_TEST_BASE_URL || 'https://old.example.com/';\n")
            pa.ensure_live_auth_helper(d)
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            self.assertIn("startLiveView", text)
            self.assertIn("'https://old.example.com/'", text)
            mtime = os.path.getmtime(path)
            pa.ensure_live_auth_helper(d)                    # already upgraded: untouched
            self.assertEqual(mtime, os.path.getmtime(path))


if __name__ == "__main__":
    unittest.main()


class LightStatusTests(unittest.TestCase):
    """The run window polls a light state: finished tests without their steps."""

    def test_light_keeps_steps_of_running_and_detail_tests_only(self):
        big = [{"n": i, "title": "Click " + "x" * 200, "status": "passed"} for i in range(40)]
        tests = [{"idx": i, "tc_id": f"T-{i}", "title": f"T-{i}: t", "status": "passed", "steps": list(big)} for i in range(50)]
        tests[10]["status"] = "running"
        state = {"tests": tests, "total": 50, "current": 10}
        job = {"job_id": "a" * 32, "project_id": "p", "status": "running", "run_dir": tempfile.gettempdir(),
               "test_cases": {"T-3": {"title": "Case 3", "steps": ["s"] * 20}}}
        with mock.patch.object(live, "read_state", side_effect=lambda j: json.loads(json.dumps(state))):
            full = live.job_status(job)
            light = live.job_status(job, light=True, detail={3})
        lt = light["state"]["tests"]
        self.assertEqual(len(lt[10]["steps"]), 40)            # running
        self.assertEqual(len(lt[3]["steps"]), 40)             # on screen
        self.assertEqual(lt[3]["test_case"]["steps"], ["s"] * 20)
        self.assertEqual((lt[0]["steps"], lt[0]["steps_n"]), ([], 40))
        self.assertIsNone(lt[0]["test_case"])
        self.assertIn("cause", lt[0])
        self.assertLess(len(json.dumps(light)), len(json.dumps(full)) / 10)
