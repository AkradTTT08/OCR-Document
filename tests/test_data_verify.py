import os
import sys
import tempfile
import unittest
from unittest import mock

BACKEND = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend")
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import agent_test_data as td  # noqa: E402
import agent_data_verify as dv  # noqa: E402

PID = "11111111-2222-3333-4444-555555555555"
SPEC = """
  test('X-001: finds its own Draft', async ({ page }) => {
    const ref = await firstDraft(page);
  });
  test('X-002: uses the document value', async ({ page }) => {
    const w = td('X-002', 'Weight');
  });
  test('X-003: needs a real reference', async ({ page }) => {
    const ref = td('X-003', 'Reference No'); const pod = td('X-003', 'Port of Discharge');
  });
"""


class DataVerifyTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        with open(os.path.join(self.dir, "a.spec.ts"), "w", encoding="utf-8") as f:
            f.write(SPEC)
        td._SCRIPT_USE_CACHE.clear()
        self.p = [mock.patch.object(td, "project_tests_dir", return_value=self.dir),
                  mock.patch.object(td, "_canonical", side_effect=lambda p: p),
                  mock.patch.object(td, "load_overrides", return_value={}),
                  mock.patch.object(td, "list_test_files", return_value=[])]
        for x in self.p:
            x.start()

    def tearDown(self):
        for x in self.p:
            x.stop()

    def test_script_reads_only_its_own_keys(self):
        use = td.script_data_use(PID)
        self.assertEqual(use["X-001"]["td_keys"], [])
        self.assertEqual(use["X-003"]["td_keys"], ["Port of Discharge", "Reference No"])

    def test_readiness_follows_what_the_script_reads(self):
        cases = [{"tc_id": "X-001", "test_data": "Ref No: DF-TEST-001"},
                 {"tc_id": "X-002", "test_data": "B/L No: BL-TEST-001, Weight: 1000"},
                 {"tc_id": "X-003", "test_data": "Manifest ID: MMAN-2023-001, ค่า Port of Discharge: THBKK"}]
        r = td.readiness_for_project(PID, cases)["cases"]
        self.assertEqual((r["X-001"]["status"], r["X-001"]["source"]), ("ready", "script"))
        self.assertEqual(r["X-002"]["status"], "ready")
        self.assertEqual(r["X-003"]["status"], "needs_data")
        self.assertIn("Reference No", r["X-003"]["reason"])
        tries = dv.plan_case(cases[2], r["X-003"], {"menu": "M", "candidates": [{"row": 2, "values": {"Reference No": "DF-1"}}]})
        self.assertEqual(tries[0]["values"], {"Port of Discharge": "THBKK"})
        self.assertEqual(tries[1]["values"], {"Port of Discharge": "THBKK", "Reference No": "DF-1"})


if __name__ == "__main__":
    unittest.main()
