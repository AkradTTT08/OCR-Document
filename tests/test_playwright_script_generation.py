import os
import re
import sys
import tempfile
import threading
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import agent_playwright_automation as pa  # noqa: E402
import agent_5_test_runner as runner  # noqa: E402

PID = "dc511db0-2b84-4cae-90f2-6f3ffebc9403"


def make_cases(menu, prefix, n, start=1):
    return [{"tc_id": f"{prefix}-{i:03d}", "req_code": "FR-CL-01", "module": menu, "title": f"case {i}",
             "type": "Positive", "test_steps": ["เข้าเมนู", "กดค้นหา"], "test_data": "rcn=123",
             "expected_result": "แสดงตาราง"} for i in range(start, start + n)]


def fake_model(skip=(), fail_menus=()):
    """Writes a test for every case ID in the prompt except those in `skip` (first time only)."""
    calls, lock, skipped = [], threading.Lock(), set()

    def call(prompt, **kw):
        with lock:
            calls.append(prompt)
        menu = re.search(r'for the menu "([^"]+)"', prompt).group(1)
        if menu in fail_menus:
            raise RuntimeError("quota")
        ids = re.search(r"# Test cases to automate \(\d+\): (.+)", prompt).group(1).split(", ")
        blocks = []
        for i in ids:
            with lock:
                if i in skip and i not in skipped:
                    skipped.add(i)
                    continue
            blocks.append(f"  test('{i}: x', async ({{ page }}) => {{ await expect(page).toHaveURL(/./); }});")
        code = ("import { test, expect } from '@playwright/test';\nimport { login } from './spectra_auth';\n"
                f"test.describe('{menu}', () => {{\n" + "\n".join(blocks) + "\n});")
        return f"```typescript\n{code}\n```", None
    return call, calls


class TestHelpers(unittest.TestCase):
    def test_grouping_keeps_menu_order_and_batch_size(self):
        cases = make_cases("Container List", "69E-CLIS", 10) + make_cases("", "69E-VSED", 3)
        jobs = pa.group_cases_for_scripts(cases, 4)
        self.assertEqual([(m, len(b)) for m, b in jobs],
                         [("Container List", 4), ("Container List", 4), ("Container List", 2), ("69E-VSED", 3)])

    def test_tests_written_matches_exact_ids_only(self):
        code = "test('69E-CLIS-001: a', ...)\ntest.fixme(\"69E-CLIS-0010: b\")"
        self.assertEqual(pa.tests_written(code, ["69E-CLIS-001", "69E-CLIS-010", "69E-CLIS-0010"]),
                         {"69E-CLIS-001", "69E-CLIS-0010"})

    def test_file_name_is_stable_per_case_range(self):
        self.assertEqual(pa.script_file_name("Container List", ["69E-CLIS-001", "69E-CLIS-008"]),
                         "container_list_001_008.spec.ts")
        self.assertEqual(pa.script_file_name("ตู้สินค้า", ["69E-CLIS-009"]), "suite_009.spec.ts")

    def test_auth_helper_reads_account_from_env_only(self):
        ts = pa.build_auth_helper("https://staging.example.com")
        self.assertIn("process.env.SPECTRA_TEST_PASSWORD", ts)
        self.assertIn("'https://staging.example.com'", ts)
        for key in ("SPECTRA_TEST_BASE_URL", "SPECTRA_TEST_USERNAME", "SPECTRA_TEST_PASSWORD"):
            self.assertIn(key, runner._SAFE_SUBPROCESS_ENV_KEYS)

    def test_extract_code_rejects_answers_without_playwright(self):
        with self.assertRaises(ValueError):
            pa.extract_typescript_code("sorry, cannot help")


class TestGeneration(unittest.TestCase):
    def run_gen(self, cases, call):
        tmp = tempfile.mkdtemp()
        with mock.patch.object(pa, "call_gemini", call), \
                mock.patch.object(pa, "get_db_connection", mock.MagicMock()), \
                mock.patch.object(runner, "PLAYWRIGHT_TESTS_DIR", tmp):
            ok, res = pa.generate_accurate_playwright_scripts(
                project_id=PID, mode="testcase", selected_test_cases=cases, target_url="https://staging.example.com")
        return ok, res, os.path.join(tmp, PID)

    def test_every_selected_case_gets_a_test(self):
        cases = make_cases("Container List", "69E-CLIS", 20) + make_cases("Vessel", "69E-VSED", 5)
        call, calls = fake_model()
        ok, res, out = self.run_gen(cases, call)
        self.assertTrue(ok)
        self.assertEqual(len(calls), 4)                       # 8 + 8 + 4 + 5
        self.assertEqual((res["total_generated"], res["total_selected"]), (25, 25))
        self.assertEqual(res["not_generated"], [])
        self.assertTrue(os.path.isfile(os.path.join(out, "spectra_auth.ts")))
        self.assertIn("container_list_001_008.spec.ts", os.listdir(out))
        self.assertNotIn("flow_alignment_score", res["suites"][0])
        prompt = calls[0]
        self.assertIn("เข้าเมนู", prompt)                     # full steps reach the model
        self.assertIn("import { login, openApp, BASE_URL, td, tdFile, ownRecord } from './spectra_auth';", prompt)

    def test_strategy_codes_do_not_drop_picked_cases(self):
        cases = make_cases("Container List", "69E-CLIS", 2)
        cases[1]["req_code"] = "FR-CL-01, BR-05"
        call, _ = fake_model()
        tmp = tempfile.mkdtemp()
        with mock.patch.object(pa, "call_gemini", call), \
                mock.patch.object(pa, "get_db_connection", mock.MagicMock()), \
                mock.patch.object(runner, "PLAYWRIGHT_TESTS_DIR", tmp):
            ok, res = pa.generate_accurate_playwright_scripts(
                project_id=PID, selected_test_cases=cases, selected_req_codes=["FR-XX-99"],
                target_url="https://staging.example.com")
        self.assertEqual(res["total_generated"], 2)

    def test_skipped_case_is_retried_then_reported(self):
        cases = make_cases("Container List", "69E-CLIS", 3)
        call, calls = fake_model(skip={"69E-CLIS-002"})
        ok, res, _ = self.run_gen(cases, call)
        self.assertEqual(res["total_generated"], 3)           # retry wrote it
        self.assertEqual(len(calls), 2)

        call, calls = fake_model(fail_menus={"Vessel"})
        ok, res, _ = self.run_gen(cases + make_cases("Vessel", "69E-VSED", 2), call)
        self.assertTrue(ok)
        self.assertEqual(res["total_generated"], 3)
        self.assertEqual(sorted(m["tc_id"] for m in res["not_generated"]), ["69E-VSED-001", "69E-VSED-002"])
        self.assertIn("quota", res["not_generated"][0]["reason"])


class TestGenerateReplacesPreviousSet(unittest.TestCase):
    def setUp(self):
        self.tests_dir = tempfile.mkdtemp()
        self.archive_dir = tempfile.mkdtemp()
        self.patches = [
            mock.patch.object(pa, "get_db_connection", mock.MagicMock()),
            mock.patch.object(runner, "PLAYWRIGHT_TESTS_DIR", self.tests_dir),
            mock.patch.object(pa, "SCRIPT_ARCHIVE_DIR", self.archive_dir),
        ]
        for p in self.patches:
            p.start()
        self.addCleanup(lambda: [p.stop() for p in self.patches])
        self.out = os.path.join(self.tests_dir, PID)

    def gen(self, cases, **kw):
        call, _ = fake_model()
        with mock.patch.object(pa, "call_gemini", call):
            return pa.generate_accurate_playwright_scripts(
                project_id=PID, mode="testcase", selected_test_cases=cases,
                target_url="https://staging.example.com", **kw)

    def specs(self):
        return sorted(n for n in os.listdir(self.out) if n.endswith(".spec.ts"))

    def test_second_generate_replaces_first(self):
        ok, first = self.gen(make_cases("Container List", "69E-CLIS", 8))
        self.assertTrue(ok)
        self.assertEqual(self.specs(), ["container_list_001_008.spec.ts"])
        ok, second = self.gen(make_cases("Container List", "69E-CLIS", 8, start=11))
        self.assertTrue(ok)
        self.assertEqual(self.specs(), ["container_list_011_018.spec.ts"])
        self.assertEqual(second["replaced_files"], 1)
        archived = os.listdir(os.path.join(self.archive_dir, PID))
        self.assertEqual(len(archived), 1)
        self.assertEqual(os.listdir(os.path.join(self.archive_dir, PID, archived[0])),
                         ["container_list_001_008.spec.ts"])
        self.assertTrue(os.path.isfile(os.path.join(self.out, "spectra_auth.ts")))
        suites = pa.list_current_suites(PID)
        self.assertEqual([s["file_name"] for s in suites], ["container_list_011_018.spec.ts"])
        self.assertEqual(suites[0]["test_count"], 8)
        self.assertEqual(suites[0]["menu_name"], "Container List")

    def test_missing_only_run_keeps_existing_files(self):
        self.gen(make_cases("Container List", "69E-CLIS", 8))
        ok, res = self.gen(make_cases("Vessel", "69E-VSED", 2), replace_existing=False)
        self.assertTrue(ok)
        self.assertEqual(res["replaced_files"], 0)
        self.assertEqual(self.specs(), ["container_list_001_008.spec.ts", "vessel_001_002.spec.ts"])

    def test_failed_generation_keeps_old_files(self):
        self.gen(make_cases("Container List", "69E-CLIS", 8))
        call, _ = fake_model(fail_menus={"Vessel"})
        with mock.patch.object(pa, "call_gemini", call):
            ok, _ = pa.generate_accurate_playwright_scripts(
                project_id=PID, selected_test_cases=make_cases("Vessel", "69E-VSED", 2),
                target_url="https://staging.example.com")
        self.assertFalse(ok)
        self.assertEqual(self.specs(), ["container_list_001_008.spec.ts"])

    def test_only_three_archives_are_kept(self):
        for start in (1, 11, 21, 31, 41):
            with mock.patch.object(pa, "datetime") as dt:
                dt.now.return_value.strftime.return_value = f"2026-run-{start:02d}"
                self.gen(make_cases("Container List", "69E-CLIS", 2, start=start))
        self.assertEqual(sorted(os.listdir(os.path.join(self.archive_dir, PID))),
                         ["2026-run-21", "2026-run-31", "2026-run-41"])


class TestSynthesizeKeepsExistingData(unittest.TestCase):
    def test_only_empty_test_data_is_filled_and_saved(self):
        cases = [{"id": "a", "tc_id": "T-1", "title": "ค้นหา", "type": "Positive", "test_data": "rcn=1"},
                 {"id": "b", "tc_id": "T-2", "title": "ค้นหา", "type": "Negative", "test_data": ""}]
        conn = mock.MagicMock()
        with mock.patch.object(pa, "get_or_extract_project_test_cases", return_value=(True, {"test_cases": cases})), \
                mock.patch.object(pa, "call_gemini", side_effect=RuntimeError("off")), \
                mock.patch.object(pa, "get_db_connection", return_value=conn):
            ok, res = pa.synthesize_smart_test_data(PID)
        self.assertTrue(ok)
        self.assertEqual((res["filled"], res["kept"]), (1, 1))
        self.assertEqual(cases[0]["test_data"], "rcn=1")
        self.assertTrue(cases[1]["test_data"])
        updated = [c.args[1][1] for c in conn.cursor.return_value.execute.call_args_list]
        self.assertEqual(updated, ["b"])


if __name__ == "__main__":
    unittest.main()
