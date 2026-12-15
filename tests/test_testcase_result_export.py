import os
import sys
import tempfile
import unittest
from unittest import mock

BACKEND = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend")
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import openpyxl  # noqa: E402

import agent_testcase_result_export as ex  # noqa: E402

MD = """# Test Case_Demo_V.1
**รหัสโครงการ (Project Code):** 69X
**ชื่อโครงการ (Project Name):** Demo
**ผู้จัดทำ (Author / Tester):** QA Team
**เวอร์ชัน (Version):** 1.0

## 1. ข้อมูลสรุปการทดสอบระบบ (Execute Test Summary)
| REF # | Module | Function | Pass Criteria | Remark | จำนวน TC | เวลาประมาณ (ชม.) |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: |
| 1 | Vessel | จัดการเรือ | ผ่านครบ | - | **3** | 0.75 |
| | | **รวม (Total)** | | | **3** | **0.75** |

## Sheet: Test Case VSED
| Test Case ID | Test Case Objective | Test Step | Test Data | Test Type | Expected Result | Remark | Automate | Req No. | Platforms | Updated By |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 69X-VS-001 | แสดงตาราง | 1. Login<br>2. เปิดเมนู | N/A | Positive | แสดงตารางครบ | - | TRUE | FR-01 | Web | QA |
| 69X-VS-002 | บันทึกเรือ | 1. กรอก<br>2. บันทึก | Name: A | Positive | บันทึกสำเร็จ | - | TRUE | FR-02 | Web | QA |
| 69X-VS-003 | ส่งข้อมูล | 1. ส่ง | - | Positive | ส่งสำเร็จ | - | TRUE | FR-03 | Web | QA |
"""

STATE = {
    "started_at": "2026-12-15T03:00:00Z", "finished_at": "2026-12-15T03:10:00Z",
    "tests": [
        {"tc_id": "69X-VS-001", "status": "passed", "steps": [
            {"category": "expect", "status": "passed", "title": 'Expect "toBeVisible"'},
            {"category": "expect", "status": "passed", "title": "ตารางต้องแสดงคอลัมน์ VESSEL INFORMATION"}],
         "notes": [{"type": "evidence", "text": "หัวตาราง: Vessel Name, ETA"}]},
        {"tc_id": "69X-VS-002", "status": "failed", "expected_fail": True,
         "error": {"message": "Error: บันทึกแล้วต้องไปหน้า Edit\n\nExpected pattern: /edit/\nReceived string:  \"/add\"\nCall log:\n  - waiting"},
         "steps": [{"category": "expect", "status": "failed", "title": "บันทึกแล้วต้องไปหน้า Edit"}],
         "notes": [{"type": "fail", "text": "KNOWN DEFECT: ระบบไม่บันทึกชื่อเรือที่มีอักขระพิเศษ"}]},
        {"tc_id": "69X-VS-003", "status": "skipped", "reason": "BLOCKED: Ezybus ไม่ตอบ (timeout)"},
    ],
}


class TestCaseResultExportTests(unittest.TestCase):
    def test_parse_keeps_template_parts(self):
        doc = ex.parse_test_case_markdown(MD)
        self.assertEqual(doc["meta"]["project code"], "69X")
        self.assertEqual([s["name"] for s in doc["sheets"]], ["Test Case VSED"])
        self.assertEqual(doc["sheets"][0]["rows"][0]["Test Step"], "1. Login\n2. เปิดเมนู")
        self.assertEqual(doc["summary"][0]["module"], "Vessel")

    def test_describe_pass_fail_blocked_not_run(self):
        st, text = ex.describe_result(STATE["tests"][0])
        self.assertEqual(st, "Pass")
        self.assertIn("✓ ตารางต้องแสดงคอลัมน์ VESSEL INFORMATION", text)
        self.assertNotIn("toBeVisible", text)          # generic Playwright titles are left out
        self.assertIn("หัวตาราง: Vessel Name, ETA", text)
        st, text = ex.describe_result(STATE["tests"][1])
        self.assertEqual(st, "Fail")
        self.assertTrue(text.startswith("ไม่ผ่าน — ระบบไม่บันทึกชื่อเรือที่มีอักขระพิเศษ"))
        self.assertIn('Received string: "/add"', text)
        self.assertNotIn("Call log", text)
        self.assertIn("สาเหตุ: 🐞 ระบบที่ทดสอบทำงานผิด", text)
        st, text = ex.describe_result(STATE["tests"][2])
        self.assertEqual(st, "Blocked")
        self.assertTrue(text.startswith("ไม่ได้ทดสอบ — Ezybus ไม่ตอบ (timeout)"))
        self.assertIn("สาเหตุ: 🌐 สภาพแวดล้อมการทดสอบ", text)
        self.assertEqual(ex.describe_result(None)[0], "Not Run")

    def test_workbook_has_template_rows_with_results(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "r.xlsx")
            with mock.patch.object(ex, "find_source_document", return_value=("Test Case_Demo_V.1.md", MD)):
                summary = ex.build_result_workbook("pid", STATE, out)
            self.assertEqual(summary["counts"], {"Pass": 1, "Fail": 1, "Blocked": 1})
            wb = openpyxl.load_workbook(out)
            self.assertEqual(wb.sheetnames, ["Execute Test", "Test Case VSED"])
            ws = wb["Test Case VSED"]
            self.assertEqual([ws.cell(17, c).value for c in (2, 7, 8, 9)],
                             ["Test Case ID", "Expected Result", "Actual Result", "Status"])
            self.assertEqual([ws.cell(r, 9).value for r in (18, 19, 20)], ["Pass", "Fail", "Blocked"])
            self.assertEqual(ws.cell(19, 7).value, "บันทึกสำเร็จ")   # Expected Result kept as written
            ex_ws = wb["Execute Test"]
            self.assertIn("ผ่าน 1/2", str(ex_ws["E15"].value))
            self.assertEqual([ex_ws.cell(14, c).value for c in range(10, 14)], ["Pass", "Fail", "Blocked", "Not Run"])
            self.assertEqual([ex_ws.cell(15, c).value for c in range(10, 15)], [1, 1, 1, 0, "50%"])
            self.assertEqual([ex_ws.cell(16, c).value for c in range(10, 14)], [1, 1, 1, 0])   # Total row

    def test_not_run_says_why(self):
        self.assertIn("ไม่ได้เลือกไฟล์นี้รัน", ex.describe_result(None, True)[1])
        self.assertIn("ยังไม่มีสคริปต์ Automate", ex.describe_result(None, False)[1])


if __name__ == "__main__":
    unittest.main()
