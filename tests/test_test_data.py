import json
import os
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

BACKEND = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend")
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import agent_test_data as td  # noqa: E402
import agent_playwright_automation as pa  # noqa: E402
import agent_5_test_runner as runner  # noqa: E402

PID = "00000000-0000-4000-8000-0000000000aa"


def tc(tc_id, data, type_="Positive", pre="", module="Container List", steps=None):
    return {"tc_id": tc_id, "test_data": data, "type": type_, "preconditions": pre, "module": module,
            "test_steps": steps or [], "selected": True}


class ParseTests(unittest.TestCase):
    def test_key_values(self):
        self.assertEqual(td.parse_test_data("Vessel: MV-TEST, Voyage: 001"), {"Vessel": "MV-TEST", "Voyage": "001"})
        self.assertEqual(td.parse_test_data("Arrival Date: 'ABC-DEF'"), {"Arrival Date": "ABC-DEF"})
        self.assertEqual(td.parse_test_data("username=qa, amount=1500"), {"username": "qa", "amount": "1500"})

    def test_continuation_quotes_json_and_empty(self):
        self.assertEqual(td.parse_test_data("Ports: THBKK, SGSIN; Note='a, b'"), {"Ports": "THBKK, SGSIN", "Note": "a, b"})
        self.assertEqual(td.parse_test_data('{"a": 1}'), {"a": "1"})
        for empty in ("N/A", "-", "", None):
            self.assertEqual(td.parse_test_data(empty), {})
        self.assertEqual(td.parse_test_data("URL: https://x.example.com/a"), {"URL": "https://x.example.com/a"})

    def test_format_round_trip(self):
        d = {"Vessel": "EVER GIVEN", "Ports": "THBKK, SGSIN"}
        self.assertEqual(td.parse_test_data(td.format_test_data(d)), d)


class ReadinessTests(unittest.TestCase):
    def status(self, case, files=None):
        return td.classify_readiness(case, files)["status"]

    def test_classification(self):
        self.assertEqual(self.status(tc("A-1", "N/A")), "ready")
        self.assertEqual(self.status(tc("A-2", "Size: 20, Type: GP")), "ready")
        self.assertEqual(self.status(tc("A-3", "Arrival Date: 'ABC-DEF'", "Negative")), "ready")
        self.assertEqual(self.status(tc("A-4", "Vessel: MV-TEST, Voyage: 001")), "needs_data")
        self.assertEqual(self.status(tc("A-5", "RCN: Valid-RCN-001")), "needs_data")
        self.assertEqual(self.status(tc("A-6", "RCN Type: Manual")), "ready")              # an option, not an id
        self.assertEqual(self.status(tc("A-7", "N/A", pre="มีข้อมูลตู้ในระบบแล้ว")), "needs_data")
        self.assertEqual(self.status(tc("A-8", "File: tpl.xlsx")), "needs_file")
        self.assertEqual(self.status(tc("A-8", "File: tpl.xlsx"), {"tpl.xlsx"}), "ready")
        self.assertEqual(td.referenced_files(tc("A-8", "ไฟล์ TIFFA-MMAN-Export-Template.xlsx, ไฟล์: a_b.csv")),
                         ["TIFFA-MMAN-Export-Template.xlsx", "a_b.csv"])
        self.assertEqual(self.status(tc("A-9", "User: company_a_user, Token: t")), "needs_account")
        self.assertEqual(self.status(tc("A-10", "User Role: Viewer")), "needs_account")

    def test_override_holds_only_for_same_data(self):
        case = tc("A-4", "Vessel: EVER GIVEN, Voyage: 0123W")
        ov = {"status": "ready", "data_snapshot": "Vessel: EVER GIVEN,  Voyage: 0123W", "source": "manual", "note": ""}
        self.assertEqual(td.effective_readiness(case, ov)["status"], "ready")
        case["test_data"] = "Vessel: OTHER, Voyage: 0123W"
        r = td.effective_readiness(case, ov)
        self.assertEqual((r["status"], r["source"]), ("needs_data", "auto"))

    def test_bad_status_rejected(self):
        with self.assertRaises(ValueError):
            td.set_readiness(PID, ["A-1"], "bogus", cases=[tc("A-1", "")])


class MenuAndSuggestionTests(unittest.TestCase):
    def test_menu_path_prefers_full_path_for_main_screen(self):
        cases = [tc("C-1", "", steps=["1. เข้าสู่ระบบ", "2. ไปที่เมนู E-manifest > Sea Manifest > Inbound > Container List"]),
                 tc("C-2", "", steps=["2. ไปที่เมนู Container List"]),
                 tc("C-3", "", steps=["2. ไปที่เมนู Container List แล้วกดค้นหา"])]
        self.assertEqual(td.menu_path_for(cases), ["E-manifest", "Sea Manifest", "Inbound", "Container List"])

    def test_short_menu_paths_take_the_full_path(self):
        cases = [tc("N-1", "", steps=["1. เปิดหน้าจอ Container List (CLIS)"])]
        full = ["E-manifest", "Sea Manifest", "Inbound", "Container List"]
        saop = ["E-manifest", "Sea Manifest", "Inbound", "Ship Agent Operator"]
        got = td.complete_menu_paths({"Container List": full, "Ship Agent Operator": saop, "Common": ["CLIS"],
                                      "E2E": saop[1:], "NFR": ["Container List (CLIS)"], "Other": ["Dashboard"], "None": []}, cases)
        self.assertEqual(got["Common"], full)
        self.assertEqual(got["E2E"], saop)
        self.assertEqual(got["NFR"], full)
        self.assertEqual(got["Other"], ["Dashboard"])
        self.assertEqual(got["None"], [])

    def test_pick_table_and_match(self):
        tables = [{"headers": ["x"], "rows": []},
                  {"headers": ["Container No", "Vessel Name", "Voyage"],
                   "rows": [["", "MSKU1", "EVER GIVEN", "0123W"], ["", "", "", ""]]}]
        t = td.pick_table(tables)
        self.assertEqual(t["rows"], [{"Container No": "MSKU1", "Vessel Name": "EVER GIVEN", "Voyage": "0123W"}])
        self.assertEqual(td.match_column("Vessel", t["columns"]), "Vessel Name")
        self.assertEqual(td.match_column("Container No", t["columns"]), "Container No")
        self.assertIsNone(td.match_column("Amount", t["columns"]))

    def test_suggestions_use_one_real_row_and_other_menus(self):
        pools = {"Container List": {"menu": "Container List", "columns": ["Vessel Name", "Voyage"],
                                    "rows": [{"Vessel Name": "", "Voyage": "1"}, {"Vessel Name": "EVER GIVEN", "Voyage": "0123W"}]}}
        cases = [tc("C-16", "Vessel: MV-TEST, Voyage: 001"),
                 tc("E-1", "Vessel: TEST-SHIP", module="End-to-End"),
                 tc("C-2", "Size: 20")]
        with mock.patch.object(td, "load_overrides", return_value={}), \
                mock.patch.object(td, "list_test_files", return_value=[]), \
                mock.patch.object(td, "load_probe_pools", return_value=pools):
            s = td.suggestions_for_project(PID, cases)
        self.assertEqual(s["C-16"]["values"], {"Vessel": "EVER GIVEN", "Voyage": "0123W"})
        self.assertEqual(s["C-16"]["row"], 2)
        self.assertEqual(s["E-1"]["values"], {"Vessel": "EVER GIVEN"})
        self.assertNotIn("C-2", s)


class FilesAndDataFileTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.pdir = os.path.join(self.tmp.name, PID)
        os.makedirs(self.pdir)
        patcher = mock.patch.object(td, "project_tests_dir", return_value=self.pdir)
        patcher.start()
        self.addCleanup(patcher.stop)
        for name, value in (("_db_put_file", None), ("_db_delete_file", None), ("sync_test_files", {})):
            p = mock.patch.object(td, name, return_value=value)   # unit tests never write to the shared database
            p.start()
            self.addCleanup(p.stop)

    def test_safe_file_names(self):
        self.assertEqual(td.safe_test_file_name("../../x/tpl v1.xlsx"), "tpl v1.xlsx")
        for bad in ("evil.exe", "a.ts", "", "..", "x" * 130 + ".csv"):
            with self.assertRaises(ValueError):
                td.safe_test_file_name(bad)
        name = td.save_test_file(PID, "C:\\temp\\tpl.xlsx", b"PK")
        self.assertEqual(name, "tpl.xlsx")
        self.assertEqual([f["name"] for f in td.list_test_files(PID)], ["tpl.xlsx"])
        with self.assertRaises(ValueError):
            td.save_test_file(PID, "big.csv", b"x" * (td.MAX_TEST_FILE_BYTES + 1))
        self.assertTrue(td.delete_test_file(PID, "tpl.xlsx"))

    def test_data_file_lists_values_and_not_ready(self):
        cases = [tc("C-16", "Vessel: MV-TEST, Voyage: 001"), tc("C-2", "Size: 20")]
        with mock.patch.object(td, "load_overrides", return_value={}):
            path = td.write_test_data_file(PID, cases)
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            self.assertEqual(data["cases"]["C-16"], {"Vessel": "MV-TEST", "Voyage": "001"})
            self.assertIn("C-16", data["not_ready"])
            self.assertNotIn("C-2", data["not_ready"])
            mtime = os.path.getmtime(path)
            td.write_test_data_file(PID, cases)          # unchanged: file left alone
            self.assertEqual(mtime, os.path.getmtime(path))
        with open(os.path.join(self.pdir, "spectra_auth.ts"), encoding="utf-8") as fh:
            self.assertIn(pa.AUTH_HELPER_VERSION, fh.read())


class HelperAndRunnerTests(unittest.TestCase):
    def test_helper_has_td_and_readiness_skip(self):
        ts = pa.build_auth_helper("https://staging.example.com")
        self.assertIn("export function td(", ts)
        self.assertIn("export function tdFile(", ts)
        self.assertIn("process.env.SPECTRA_ONLY_READY !== '1'", ts)
        self.assertIn(td.NOT_READY_PREFIX, ts)
        self.assertEqual(pa.NOT_READY_MARK, td.NOT_READY_PREFIX)
        self.assertIn(r"[^a-z0-9\u0e00-\u0e7f]", ts)     # TS escape text, not raw Thai characters
        self.assertEqual(ts.count("skipIfNotReady();"), 2)

    def test_previous_helper_version_is_upgraded(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "spectra_auth.ts")
            with open(p, "w", encoding="utf-8") as fh:
                fh.write("// startLiveView\nexport const BASE_URL = process.env.SPECTRA_TEST_BASE_URL || 'https://old.example.com/';")
            pa.ensure_live_auth_helper(d)
            with open(p, encoding="utf-8") as fh:
                text = fh.read()
            self.assertIn("export function td(", text)
            self.assertIn("'https://old.example.com/'", text)

    def test_prompt_asks_for_td(self):
        prompt = pa.build_script_batch_prompt("Container List", [tc("C-16", "Vessel: MV-TEST")], "https://x.example.com")
        self.assertIn('"test_data_keys"', prompt)
        self.assertIn("td('<Test Case ID>', '<key>')", prompt)
        self.assertIn("import { login, openApp, BASE_URL, td, tdFile, ownRecord } from './spectra_auth';", prompt)
        # good automation is re-runnable, and a failure says whether the system or the script is wrong
        self.assertIn("Re-runnable, always", prompt)
        self.assertIn("${td('<Test Case ID>', '<key>')}-${Date.now()}", prompt)
        self.assertIn("never page.waitForTimeout", prompt)
        self.assertIn("Never loosen an assertion", prompt)

    def test_not_ready_counts_and_json_report(self):
        report = {"suites": [{"specs": [{"title": "C-16: x", "tests": [{"status": "skipped", "annotations": [
            {"type": "skip", "description": td.NOT_READY_PREFIX + " ต้องหาข้อมูลจริง — Vessel"}], "results": [{"status": "skipped"}]}]}]}]}
        rows = runner.parse_playwright_json_report(report)
        self.assertEqual((rows[0]["status"], rows[0]["reason"]), ("not_ready", "ต้องหาข้อมูลจริง — Vessel"))
        counts = runner.summarize_run_results(rows + [{"status": "passed"}])
        self.assertEqual((counts["not_ready"], counts["executed"]), (1, 1))
        self.assertEqual(runner.run_verdict(counts, True), "partial")


SPEC = """import { test, expect } from '@playwright/test';\r
import { login, td } from './spectra_auth';\r\r
test.describe('Container List', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('menuitem', { name: 'E-manifest' }).click();
    await page.getByRole('link', { name: 'Container List' }).click();
  });

  // @tc_id C-1
  test('C-1: columns', async ({ page }) => {
    const columns = ['Vessel Name', 'Voyage No.'];
    for (const col of columns) {
      await expect(page.getByRole('columnheader', { name: col })).toBeVisible();
    }
  });

  test('C-16: save', async ({ page }) => {
    await page.getByLabel('Vessel').fill(td('C-16', 'Vessel'));
    await page.getByLabel('Voyage').fill('999');
    await page.getByLabel('Note').fill(td('C-16', 'Missing'));
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('บันทึกสำเร็จ')).toBeVisible();
  });

  test.fixme('C-20: no checks', async ({ page }) => {
    await page.getByRole('button', { name: 'ลบ' }).click();
  });
});
"""


class ColumnMatchTests(unittest.TestCase):
    COLS = ["ลำดับ", "Vessel Name", "Voyage No.", "RCN No.", "Reference No.", "B/L", "Cont."]

    def test_rcn_is_not_reference_no(self):
        self.assertEqual(td.match_column("RCN", self.COLS), "RCN No.")
        self.assertEqual(td.match_column("Ref No", self.COLS), "Reference No.")
        self.assertEqual(td.match_column("Voyage", self.COLS), "Voyage No.")

    def test_counts_are_not_identifiers(self):
        self.assertEqual([td.looks_like_identifier(v) for v in ["0", "10", "-", "1,466", "", "KJ005M", "23691203100000015"]],
                         [False, False, False, False, False, True, True])


class RunDataTests(unittest.TestCase):
    def test_reads_login_clicks_inputs_and_checks(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "a.spec.ts"), "w", encoding="utf-8", newline="") as fh:
                fh.write(SPEC)
            cases = [tc("C-1", "N/A"), tc("C-16", "Vessel: EVER GIVEN, Voyage: 0123W"), tc("C-20", "")]
            with mock.patch.object(td, "project_tests_dir", return_value=d):
                r = td.run_data_from_specs(PID, cases)
        c1 = r["C-1"]
        self.assertEqual((c1["file"], c1["line"], c1["start"]), ("a.spec.ts", 11, "login"))
        self.assertEqual(c1["navigation"], ["E-manifest", "Container List"])
        self.assertEqual(c1["inputs"], [])
        self.assertEqual(c1["checks"], [{"kind": "หัวคอลัมน์", "text": "Vessel Name"}, {"kind": "หัวคอลัมน์", "text": "Voyage No."}])
        ins = r["C-16"]["inputs"]
        self.assertEqual((ins[0]["field"], ins[0]["value"], ins[0]["source"]), ("Vessel", "EVER GIVEN", "td"))
        self.assertEqual((ins[1]["value"], ins[1]["differs_from"]), ("999", "0123W"))   # literal differs from Test Data
        self.assertTrue(ins[2]["missing"])
        self.assertIn("บันทึก", r["C-16"]["navigation"])
        self.assertEqual(r["C-16"]["checks"], [{"kind": "ข้อความ", "text": "บันทึกสำเร็จ"}])
        self.assertTrue(r["C-20"]["fixme"])
        self.assertEqual((r["C-20"]["checks"], r["C-20"]["expect_count"]), ([], 0))


class BundleTests(unittest.TestCase):
    def test_bundle_includes_test_data_and_files(self):
        import agent_portable_bundle as pb
        with tempfile.TemporaryDirectory() as d:
            proj = os.path.join(d, PID)
            os.makedirs(os.path.join(proj, "test-files"))
            for name, body in (("a.spec.ts", "test('x', async () => {});"), ("spectra_auth.ts", "//"),
                               ("test-data.json", "{}"), ("notes.txt", "skip me")):
                with open(os.path.join(proj, name), "w", encoding="utf-8") as fh:
                    fh.write(body)
            with open(os.path.join(proj, "test-files", "tpl.xlsx"), "wb") as fh:
                fh.write(b"PK\x03\x04")
            arcs = [a for a, _ in pb.list_project_specs(proj)]
            self.assertEqual(sorted(arcs), ["a.spec.ts", "spectra_auth.ts", "test-data.json", "test-files/tpl.xlsx"])
            with mock.patch.object(pb, "BUNDLE_CACHE_DIR", os.path.join(d, "cache")), \
                    mock.patch.object(pb, "playwright_version", return_value="1.0"), \
                    mock.patch.object(pb, "_headless_shell_revision", return_value="1"):
                zip_path, _ = pb.build_bundle(proj, PID, flavour="lite", name="demo")
            with zipfile.ZipFile(zip_path) as zf:
                names = zf.namelist()
                self.assertIn("spectra-tests-demo/tests/test-files/tpl.xlsx", names)
                self.assertEqual(zf.read("spectra-tests-demo/tests/test-files/tpl.xlsx"), b"PK\x03\x04")
                self.assertIn("spectra-tests-demo/tests/test-data.json", names)
                self.assertIn("SPECTRA_ONLY_READY", zf.read("spectra-tests-demo/.env").decode())


if __name__ == "__main__":
    unittest.main()
