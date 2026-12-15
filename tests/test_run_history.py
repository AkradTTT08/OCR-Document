import os
import sys
import unittest
import unittest.mock

BACKEND = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend")
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import agent_run_history as h  # noqa: E402
import agent_testcase_result_export as ex  # noqa: E402


class RunHistoryTests(unittest.TestCase):
    def test_compact_keeps_what_the_export_needs(self):
        t = {"tc_id": "69E-X-001", "title": "69E-X-001: t", "file": "p/a.spec.ts", "status": "failed",
             "notes": [{"type": "fail", "text": "KNOWN DEFECT: ลบได้ทั้งที่มีตู้"}],
             "error": {"message": "Error: x\nExpected: 1\nReceived: 2"},
             "steps": [{"category": "pw:api", "status": "passed", "title": "Click", "image": "t0_s1.jpg"},
                       {"category": "expect", "status": "passed", "title": "ต้องแสดงตาราง"},
                       {"category": "expect", "status": "passed", "title": 'Expect "toBeVisible"'},
                       {"category": "expect", "status": "failed", "title": "ต้องเตือนว่ามีตู้"}]}
        c = h.compact_test(t)
        self.assertEqual([s["title"] for s in c["steps"]], ["ต้องแสดงตาราง", 'Expect "…"', "ต้องเตือนว่ามีตู้"])
        self.assertNotIn("image", str(c))
        status, text = ex.describe_result(c)
        self.assertEqual(status, "Fail")
        self.assertIn("ลบได้ทั้งที่มีตู้", text)
        self.assertIn("ขั้นตอนที่ไม่ผ่าน: ต้องเตือนว่ามีตู้", text)

    def test_tc_counts_by_test_case(self):
        tests = [{"tc_id": "A", "status": "passed"}, {"tc_id": "B", "status": "failed"},
                 {"tc_id": "C", "status": "skipped"}, {"tc_id": "D", "status": "not_ready"},
                 {"tc_id": "A", "status": "passed"}]
        self.assertEqual(h.tc_counts(tests), {"passed": 1, "failed": 1, "blocked": 1, "not_ready": 1, "total": 4})

    def test_get_run_rejects_bad_ids(self):
        self.assertIsNone(h.get_run("00000000-0000-0000-0000-000000000000", "../x"))


class RunEvidenceTests(unittest.TestCase):
    """Screenshot and video of failed tests kept with the history (no database used)."""

    def setUp(self):
        import tempfile
        self.tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.tmp, "img"))

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _file(self, name, size):
        with open(os.path.join(self.tmp, "img", name), "wb") as fh:
            fh.write(b"x" * size)

    def test_compact_keeps_evidence_of_failures_only(self):
        failed = h.compact_test({"tc_id": "A-1", "status": "failed", "screenshot": "t0_final.png", "video": "t0_video.webm"})
        passed = h.compact_test({"tc_id": "A-2", "status": "passed", "screenshot": "t1_final.png"})
        self.assertEqual((failed["screenshot"], failed["video"]), ("t0_final.png", "t0_video.webm"))
        self.assertNotIn("screenshot", passed)

    def test_media_files_screenshots_first_and_within_caps(self):
        self._file("t0_final.png", 10)
        self._file("t0_video.webm", 50)
        self._file("t1_final.png", 10)
        tests = [{"status": "failed", "screenshot": "t0_final.png", "video": "t0_video.webm"},
                 {"status": "failed", "screenshot": "t1_final.png", "video": "missing.webm"},
                 {"status": "passed", "screenshot": "t2_final.png"},
                 {"status": "failed", "screenshot": "../../etc/passwd"}]
        names = [n for n, _ in h._media_files(self.tmp, tests)]
        self.assertEqual(names, ["t0_final.png", "t1_final.png", "t0_video.webm"])
        with unittest.mock.patch.object(h, "MEDIA_MAX_RUN", 30):
            self.assertEqual([n for n, _ in h._media_files(self.tmp, tests)], ["t0_final.png", "t1_final.png"])
        with unittest.mock.patch.object(h, "MEDIA_MAX_FILE", 20):
            self.assertNotIn("t0_video.webm", [n for n, _ in h._media_files(self.tmp, tests)])

    def test_save_media_stores_and_keeps_newest_runs_only(self):
        self._file("t0_final.png", 10)
        conn = unittest.mock.MagicMock()
        cur = conn.cursor.return_value
        job = {"job_id": "a" * 32, "project_id": "00000000-0000-4000-8000-000000000001", "run_dir": self.tmp}
        with unittest.mock.patch.object(h, "ensure_media_table"), \
             unittest.mock.patch.object(h, "get_db_connection", return_value=conn):
            h.save_media(job, [{"status": "failed", "screenshot": "t0_final.png"}])
        sql = [c.args[0] for c in cur.execute.call_args_list]
        self.assertIn("INSERT INTO qa_live_run_media", sql[0])
        self.assertEqual(cur.execute.call_args_list[0].args[1][2:5], ("t0_final.png", "image/png", 10))
        self.assertIn("DELETE FROM qa_live_run_media", sql[1])
        self.assertEqual(cur.execute.call_args_list[1].args[1][2], h.MEDIA_KEEP_RUNS)

    def test_get_media_rejects_bad_names(self):
        pid = "00000000-0000-0000-0000-000000000000"
        self.assertIsNone(h.get_media(pid, "a" * 32, "../x.png"))
        self.assertIsNone(h.get_media(pid, "a" * 32, "t0.exe"))
        self.assertIsNone(h.get_media(pid, "nothex", "t0_final.png"))


if __name__ == "__main__":
    unittest.main()
