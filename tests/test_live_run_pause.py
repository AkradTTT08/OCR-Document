"""Skip the current test, pause after it and resume later (Phase 5 live run)."""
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
from agent_failure_cause import classify  # noqa: E402

PID = "dc511db0-2b84-4cae-90f2-6f3ffebc9403"


def row(idx, tc, status, **kw):
    return {"idx": idx, "id": f"id{idx}", "title": f"{tc}: test {idx}", "tc_id": tc, "file": f"{PID}/a.spec.ts",
            "status": status, "steps": [], "duration_ms": 10, "reason": "", "error": None, **kw}


class PauseResume(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.job = {"job_id": "a" * 32, "project_id": PID, "run_dir": self.tmp, "status": "running",
                    "files": [f"{PID}/a.spec.ts"], "started_at": "2026-12-15T10:00:00", "part": 1}

    def write_state(self, tests, current=None):
        with open(os.path.join(self.tmp, "state.json"), "w", encoding="utf-8") as fh:
            json.dump({"status": "running", "total": len(tests), "current": current, "tests": tests}, fh)

    def test_pause_waits_for_the_running_test(self):
        self.write_state([row(0, "T-001", "passed"), row(1, "T-002", "running"), row(2, "T-003", "pending")], 1)
        live.pause_job(self.job)
        self.assertEqual(self.job["pause_after"], "id1")
        self.assertFalse(live._pause_point_reached(self.job))
        self.write_state([row(0, "T-001", "passed"), row(1, "T-002", "failed"), row(2, "T-003", "running")], 2)
        self.assertTrue(live._pause_point_reached(self.job))

    def test_finish_pause_keeps_done_and_lists_the_rest(self):
        self.write_state([row(0, "T-001", "passed"), row(1, "T-002", "failed"), row(2, "T-003", "running"),
                          row(3, "T-004", "pending")], 2)
        with mock.patch.object(live, "summarize_run_results", return_value={}):
            self.assertTrue(live._finish_pause(self.job))
        self.assertEqual(self.job["status"], "paused")
        self.assertEqual([t["tc_id"] for t in self.job["prev_tests"]], ["T-001", "T-002"])
        self.assertEqual([r["tc_id"] for r in self.job["remaining"]], ["T-003", "T-004"])
        self.assertTrue(os.path.isfile(os.path.join(self.tmp, "paused.json")))
        self.assertTrue(os.path.isfile(os.path.join(self.tmp, "state_part1.json")))
        # while paused: done tests, then the rest as pending
        st = live.read_state(self.job)
        self.assertEqual([t["status"] for t in st["tests"]], ["passed", "failed", "pending", "pending"])
        self.assertEqual(st["status"], "paused")
        # the next part's reporter numbers its tests from 0: they follow the earlier ones
        self.job["status"] = "running"
        self.write_state([row(0, "T-003", "passed"), row(1, "T-004", "running")], 1)
        st = live.read_state(self.job)
        self.assertEqual([t["tc_id"] for t in st["tests"]], ["T-001", "T-002", "T-003", "T-004"])
        self.assertEqual([t["idx"] for t in st["tests"]], [0, 1, 2, 3])
        self.assertEqual(st["current"], 3)
        self.assertEqual(st["total"], 4)

    def test_nothing_left_is_just_done(self):
        self.write_state([row(0, "T-001", "passed")])
        self.assertFalse(live._finish_pause(self.job))

    def test_grep_for_ids_and_titles(self):
        g = live._grep_for(["69E-MMAN-027", "69E-E2E-006"], ["no id (x)"])
        self.assertIn("69E-MMAN-027|69E-E2E-006", g)
        self.assertIn("no\\ id\\ \\(x\\)", g)
        self.assertIsNone(live._grep_for([], []))

    def test_skip_needs_a_running_test(self):
        self.write_state([row(0, "T-001", "passed")])
        self.job["_proc"] = object()
        with self.assertRaises(ValueError):
            live.skip_current(self.job)


class StuckCause(unittest.TestCase):
    def test_user_skipped_names_the_stuck_step(self):
        c = classify({"status": "skipped", "user_skipped": True, "reason": "ข้ามโดยผู้ใช้",
                      "stuck": {"n": 7, "title": "Click getByRole('button')", "seconds": 240}})
        self.assertEqual(c["who"], "unknown")
        self.assertIn("ค้างที่ขั้น 7", c["explain"])
        self.assertIn("ภาพหน้าจอ", c["advice"])

    def test_timeout_names_the_stuck_step(self):
        c = classify({"status": "failed", "stuck": {"n": 3, "title": "Expect toContainText", "seconds": 290},
                      "error": {"message": "Test timeout of 300000ms exceeded.", "timed_out": True}})
        self.assertIn("หมดเวลา — ค้างที่ขั้น 3", c["explain"])

    def test_plain_timeout_unchanged(self):
        c = classify({"status": "failed", "error": {"message": "Test timeout of 45000ms exceeded.", "timed_out": True}})
        self.assertEqual(c["who"], "environment")



class CrashBeforeCheck(unittest.TestCase):
    """A BA / known-defect note does not apply when the test crashed before its check (MMAN-060)."""
    NOTE = [{"type": "fail", "text": "NEEDS CONFIRMATION: Expected Result ให้แจ้ง 'Payload size exceeds limit'"}]

    def test_missing_test_file_is_data_not_ba(self):
        c = classify({"status": "failed", "notes": self.NOTE, "error": {"message":
            "Error: ENOENT: no such file or directory, open '/app/backend/playwright_tests/x/test-files/TIFFA-MMAN-Import-Template.xlsx'"}})
        self.assertEqual(c["who"], "data")
        self.assertIn("TIFFA-MMAN-Import-Template.xlsx", c["explain"])
        self.assertIn("Phase 3", c["advice"])

    def test_real_check_failure_still_goes_to_the_ba(self):
        c = classify({"status": "failed", "notes": self.NOTE, "error": {"message":
            "Error: ต้องแสดง \"Payload size exceeds limit\"\n\nExpected: visible\nReceived: <element(s) not found>"}})
        self.assertEqual(c["who"], "spec")


if __name__ == "__main__":
    unittest.main()
