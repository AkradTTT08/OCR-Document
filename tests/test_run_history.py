import os
import sys
import unittest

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


if __name__ == "__main__":
    unittest.main()
