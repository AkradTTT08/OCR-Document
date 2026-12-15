"""Test files made from an import template, and row rules for probed Test Data."""
import io
import os
import sys
import tempfile
import unittest
from datetime import datetime
from unittest import mock

BACKEND = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend")
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import openpyxl  # noqa: E402

import agent_test_data as td  # noqa: E402
import agent_test_files as tf  # noqa: E402

PID = "00000000-0000-4000-8000-0000000000bb"


def template_bytes() -> bytes:
    """A small template laid out like real import templates: title rows, header row 4,
    hint row 5, sample row 6; a main sheet, a child sheet keyed by its first column, a code list."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "อ่านก่อนใช้งาน"
    ws["A1"] = "Import Template"
    bl = wb.create_sheet("2_BillOfLading")
    bl["A1"] = "B/L sheet — one row per B/L"
    bl.append([])
    bl.append([])
    bl.append(["Master Bill of Lading", "Port of Loading", "Shipper Name", "Total Gross Weight", "Package Unit"])
    bl.append(["เลขที่ใบตราส่ง ห้ามซ้ำในไฟล์ · an..35", "ท่าต้นทาง · UN/LOCODE", "ชื่อผู้ส่ง · an..70",
               "น้ำหนักรวม · n..11,3", "PK = Package · CT = Carton"])
    bl.append(["EGLV1426", "CNSHA — Shanghai", "GUANGZHOU TRADING", 980.5, "CT — Carton"])
    ct = wb.create_sheet("3_BL_Container")
    ct["A1"] = "Containers"
    ct.append([])
    ct.append([])
    ct.append(["Master Bill of Lading", "Container Number", "Status"])
    ct.append(["ต้องตรงกับ Master B/L · an..35", "ISO 6346", "8 = FCL · 7 = LCL"])
    ct.append(["EGLV1426", "EGHU9312047", "8 — FCL"])
    cl = wb.create_sheet("CodeList")
    cl.append(["Port", "Unit", "Country"])
    cl.append(["THLCH", "KGM", "TH"])
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def sheet_rows(data: bytes, sheet: str, start=6, n=4):
    ws = openpyxl.load_workbook(io.BytesIO(data))[sheet]
    return [[c.value for c in r] for r in ws.iter_rows(min_row=start, max_row=start + n - 1)]


class AnalyzeTests(unittest.TestCase):
    def test_layout(self):
        lay = tf.analyze_template(template_bytes())
        self.assertEqual(lay["main"], "2_BillOfLading")
        self.assertEqual(lay["key"], "Master Bill of Lading")
        self.assertEqual(lay["children"], ["3_BL_Container"])
        main = next(s for s in lay["sheets"] if s["name"] == lay["main"])
        self.assertEqual((main["header_row"], main["hint_row"], main["sample_row"]), (4, 5, 6))
        self.assertTrue(next(c for c in main["columns"] if c["name"] == "Total Gross Weight")["numeric"])
        self.assertNotIn("CodeList", [s["name"] for s in lay["sheets"]])

    def test_default_columns(self):
        lay = tf.analyze_template(template_bytes())
        self.assertEqual(tf.default_column(lay, "missing"), "Shipper Name")
        self.assertEqual(tf.default_column(lay, "invalid"), "Total Gross Weight")

    def test_not_a_template(self):
        wb = openpyxl.Workbook()
        wb.active["A1"] = "hello"
        out = io.BytesIO()
        wb.save(out)
        with self.assertRaises(ValueError):
            tf.analyze_template(out.getvalue())


class GenerateTests(unittest.TestCase):
    def test_valid_rows_get_new_unique_keys(self):
        data, keys, _ = tf.generate(template_bytes(), "valid", rows=3, prefix="QA")
        self.assertEqual(len(set(keys)), 3)
        self.assertTrue(all(k.startswith("QA") for k in keys))
        rows = sheet_rows(data, "2_BillOfLading")
        self.assertEqual([r[0] for r in rows[:3]], keys)
        self.assertIsNone(rows[3][0])
        self.assertEqual(rows[0][1], "CNSHA — Shanghai")          # sample values kept
        self.assertEqual(sheet_rows(data, "3_BL_Container")[0][0], None)   # sample children dropped
        _, again, _ = tf.generate(template_bytes(), "valid", rows=3, prefix="QA")
        self.assertTrue(set(keys).isdisjoint(again), "each file gets new keys")

    def test_overrides_and_blank(self):
        data, _, _ = tf.generate(template_bytes(), "valid", rows=1,
                                 overrides={"Port of Loading": "THLCH — แหลมฉบัง", "Package Unit": "", "Nope": "x"})
        row = sheet_rows(data, "2_BillOfLading")[0]
        self.assertEqual(row[1], "THLCH — แหลมฉบัง")
        self.assertIsNone(row[4])

    def test_clear_hint_empties_the_description_row(self):
        kept, _, _ = tf.generate(template_bytes(), "valid", rows=1)
        cleared, _, _ = tf.generate(template_bytes(), "valid", rows=1, clear_hint=True)
        self.assertTrue(any(sheet_rows(kept, "2_BillOfLading", start=5, n=1)[0]))
        self.assertFalse(any(sheet_rows(cleared, "2_BillOfLading", start=5, n=1)[0]))
        self.assertEqual(sheet_rows(kept, "2_BillOfLading")[0][1:], sheet_rows(cleared, "2_BillOfLading")[0][1:])  # keys are always new
        self.assertTrue(tf.clean_recipe({"name": "a.xlsx", "template": "t.xlsx", "clear_hint": 1})["clear_hint"])

    def test_missing_and_invalid(self):
        data, _, col = tf.generate(template_bytes(), "missing", rows=2)
        self.assertEqual(col, "Shipper Name")
        rows = sheet_rows(data, "2_BillOfLading")
        self.assertIsNone(rows[0][2])
        self.assertEqual(rows[1][2], "GUANGZHOU TRADING")
        data, _, col = tf.generate(template_bytes(), "invalid", rows=1)
        self.assertEqual(col, "Total Gross Weight")
        self.assertEqual(sheet_rows(data, "2_BillOfLading")[0][3], "ABC")
        with self.assertRaises(ValueError):
            tf.generate(template_bytes(), "missing", column="No Such Column")

    def test_duplicates(self):
        data, keys, _ = tf.generate(template_bytes(), "duplicate_key", rows=2)
        rows = sheet_rows(data, "2_BillOfLading")
        self.assertEqual(rows[0][0], rows[1][0])
        self.assertEqual(keys, [rows[0][0]])
        data, keys, _ = tf.generate(template_bytes(), "duplicate_child", rows=1, overrides={"Container Number": "MIEU4768270"})
        kids = sheet_rows(data, "3_BL_Container")
        self.assertEqual(kids[0], kids[1])
        self.assertEqual(kids[0][:2], [keys[0], "MIEU4768270"])
        self.assertIsNone(kids[2][0])


class RecipeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.patch = mock.patch.object(td, "project_tests_dir", lambda pid: self.tmp.name)
        self.patch.start()
        for name, value in (("_db_put_file", None), ("_db_delete_file", None), ("sync_test_files", {})):
            p = mock.patch.object(td, name, return_value=value)   # unit tests never write to the shared database
            p.start()
            self.addCleanup(p.stop)
        td.save_test_file(PID, "template-X.xlsx", template_bytes())

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def test_container_keys_are_iso_6346(self):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "2_Container"
        ws.append(["Container sheet"]); ws.append([]); ws.append([])
        ws.append(["Container Number", "Container Size", "Total Gross Weight"])
        ws.append(["เลขตู้ · ISO 6346", "ขนาด", "n..11,3"])
        ws.append(["EGHU9312047", "22G1", 18420])
        buf = io.BytesIO(); wb.save(buf)
        _, keys, _ = tf.generate(buf.getvalue(), "valid", rows=3, prefix="SQC")
        self.assertEqual(len(set(keys)), 3)
        for k in keys:
            self.assertRegex(k, r"^SQCU\d{7}$")
            self.assertEqual(k[-1], tf._iso_check_digit(k[:10]))
        self.assertEqual(tf._iso_check_digit("CSQU305438"), "3")   # the ISO 6346 example CSQU3054383

    def test_save_refresh_delete(self):
        made = tf.save_recipe(PID, {"name": "X-valid.xlsx", "template": "template-X.xlsx", "variant": "valid", "rows": 2})
        self.assertEqual(len(made["last_keys"]), 2)
        self.assertIn("X-valid.xlsx", {f["name"] for f in td.list_test_files(PID)})
        first = made["last_keys"]
        with mock.patch.object(tf.time, "time", return_value=1_900_000_000.0):
            self.assertEqual(tf.refresh_generated_files(PID), ["X-valid.xlsx"])
        self.assertNotEqual(tf.list_recipes(PID)[0]["last_keys"], first)
        self.assertTrue(tf.delete_recipe(PID, "X-valid.xlsx"))
        self.assertEqual(tf.list_recipes(PID), [])
        self.assertNotIn("X-valid.xlsx", {f["name"] for f in td.list_test_files(PID)})

    def test_bad_recipes(self):
        for bad in [{"name": "template-X.xlsx", "template": "template-X.xlsx"},
                    {"name": "a.csv", "template": "template-X.xlsx"},
                    {"name": "a.xlsx", "template": "missing.xlsx"},
                    {"name": "a.xlsx", "template": "template-X.xlsx", "variant": "explode"},
                    {"name": "../a.xlsx/..", "template": "template-X.xlsx"}]:
            with self.assertRaises(ValueError, msg=str(bad)):
                tf.save_recipe(PID, bad)

    def test_refresh_survives_a_broken_template(self):
        tf.save_recipe(PID, {"name": "X-valid.xlsx", "template": "template-X.xlsx"})
        td.save_test_file(PID, "template-X.xlsx", b"not an excel file")
        self.assertEqual(tf.refresh_generated_files(PID), [])
        self.assertEqual(len(tf.list_recipes(PID)), 1)


class RowRuleTests(unittest.TestCase):
    NOW = datetime(2026, 12, 14, 12, 0)

    def test_parse_date_in(self):
        self.assertEqual(td.parse_date_in("ETD 19/12/2026 17:00:00"), datetime(2026, 12, 19, 17, 0))
        self.assertEqual(td.parse_date_in("2026-12-01"), datetime(2026, 12, 1))
        self.assertEqual(td.parse_date_in("01-12-2569 01:01"), datetime(2026, 12, 1, 1, 1))   # Buddhist year
        self.assertIsNone(td.parse_date_in("no date"))
        self.assertIsNone(td.parse_date_in("31/02/2026"))

    def test_clean_rules(self):
        rules = td.clean_rules([
            {"column": "ETA", "op": "not_older_than_hours", "value": "48"},
            {"column": "ETA", "op": "future", "value": "ignored"},
            {"column": "Status", "op": "equals", "value": ""},          # no value
            {"column": "", "op": "equals", "value": "x"},                 # no column
            {"column": "Status", "op": "drop table", "value": "x"},       # unknown op
            {"column": "ETA", "op": "not_older_than_hours", "value": "abc"},
            "junk",
        ])
        self.assertEqual(rules, [{"column": "ETA", "op": "not_older_than_hours", "value": "48"},
                                 {"column": "ETA", "op": "future", "value": ""}])
        self.assertEqual(len(td.clean_rules([{"column": "A", "op": "contains", "value": "x"}] * 20)), td.MAX_RULES)

    def test_row_passes(self):
        row = {"ETA/ATA": "ETD 19/12/2026 17:00:00", "Status": "Draft 8/10", "POD": "THBKK"}
        old = {"ETA/ATA": "ATD 01/12/2026 01:01:00", "Status": "Accept", "POD": "THLCH"}
        within = [{"column": "ETA/ATA", "op": "not_older_than_hours", "value": "48"}]
        self.assertTrue(td.row_passes(row, within, self.NOW))
        self.assertFalse(td.row_passes(old, within, self.NOW))
        self.assertTrue(td.row_passes({"ETA/ATA": "13/12/2026 13:00"}, within, self.NOW))   # 23 h ago
        self.assertFalse(td.row_passes({"ETA/ATA": "-"}, within, self.NOW))                 # no date: fail
        self.assertTrue(td.row_passes(row, [{"column": "ETA/ATA", "op": "future", "value": ""}], self.NOW))
        self.assertTrue(td.row_passes(row, [{"column": "Status", "op": "contains", "value": "draft"}], self.NOW))
        self.assertFalse(td.row_passes(old, [{"column": "Status", "op": "contains", "value": "Draft"}], self.NOW))
        self.assertTrue(td.row_passes(old, [{"column": "POD", "op": "not_equals", "value": "THBKK"}], self.NOW))
        self.assertFalse(td.row_passes(row, [{"column": "POD", "op": "not_equals", "value": "thbkk"}], self.NOW))
        self.assertFalse(td.row_passes(row, [{"column": "Missing", "op": "equals", "value": "x"}], self.NOW))
        self.assertTrue(td.row_passes(row, [], self.NOW))

    def test_suggestions_use_only_rows_that_pass(self):
        cases = [{"tc_id": "TC-1", "test_data": "RCN: 1234567890", "type": "Positive", "selected": True,
                  "module": "MMAN", "preconditions": "ใช้ RCN ที่มีอยู่ในระบบ", "test_steps": []}]
        pool = {"menu": "MMAN", "columns": ["RCN", "ETA/ATA"], "rows": [
            {"RCN": "22691203100000022", "ETA/ATA": "ATD 01/12/2020 01:01:00"},
            {"RCN": "22691203100000011", "ETA/ATA": "ETD 19/12/2099 17:00:00"}],
            "rules": [{"column": "ETA/ATA", "op": "not_older_than_hours", "value": "48"}]}
        with mock.patch.object(td, "readiness_for_project", return_value={"cases": {"TC-1": {"status": "needs_data"}}}), \
                mock.patch.object(td, "load_probe_pools", return_value={"MMAN": pool}), \
                mock.patch("agent_playwright_automation._case_menu", return_value="MMAN"):
            s = td.suggestions_for_project(PID, cases)
            self.assertEqual(s["TC-1"]["values"], {"RCN": "22691203100000011"})
            self.assertEqual(s["TC-1"]["row"], 2)
            self.assertEqual(s["TC-1"]["rules"], "ETA/ATA ไม่เก่ากว่า 48 ชั่วโมง")
            pool["rules"] = [{"column": "ETA/ATA", "op": "contains", "value": "nothing like this"}]
            self.assertNotIn("TC-1", td.suggestions_for_project(PID, cases))


if __name__ == "__main__":
    unittest.main()
