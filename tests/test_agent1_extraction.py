import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import agent_1_ingestion as a1  # noqa: E402

SRS = "\n".join(
    [f"FR-VS-{n:02d} หัวข้อที่ {n}\n| **กระบวนการ** | ทำงานข้อ {n} ตาม BR-01 |\n| **เกณฑ์การยอมรับ** | • AC1. ผ่านข้อ {n} |\n"
     for n in range(1, 15)]
    + ["NFR-01 ประสิทธิภาพ\nหน้าจอโหลดภายใน 3 วินาที\n",
       "BR-01 | เลข Draft | DF-VSYYMMDDXXXXXX |\n",
       "### ประเด็นเปิด\nOI-01 ประเด็นเปิด (ไม่ใช่ Requirement)\n"])


class TestIdDrivenExtraction(unittest.TestCase):
    def test_every_id_becomes_one_row_in_order(self):
        prompts = []

        def fake_call(prompt, model_name=None, **kw):
            prompts.append(prompt)
            ids = prompt.split("ห้ามเพิ่มรหัสอื่น): ", 1)[1].split("\n", 1)[0].split(", ")
            items = [{"req_code": rid, "title": f"T {rid}", "steps": ["1"], "expected_results": ["ok"]}
                     for rid in ids if rid != "FR-VS-03"]          # model skips one ID
            items.append({"req_code": "VS-01-07", "title": "merged range"})   # and invents a range
            return json.dumps(items, ensure_ascii=False), None

        with mock.patch.object(a1, "call_gemini", side_effect=fake_call):
            rows = a1._extract_by_ids(SRS, [f"FR-VS-{n:02d}" for n in range(1, 15)] + ["NFR-01"], "m")

        codes = [r["req_code"] for r in rows]
        self.assertEqual(codes, [f"FR-VS-{n:02d}" for n in range(1, 15)] + ["NFR-01"])
        self.assertEqual(len(prompts), 3)                         # 15 IDs / 6 per call
        fallback = rows[2]
        self.assertEqual(fallback["title"], "หัวข้อที่ 3")
        self.assertIn("AC1. ผ่านข้อ 3", fallback["expected_results"][0])
        self.assertIn("BR-01", prompts[0])                         # related rule passed along
        self.assertNotIn("OI-01", "".join(prompts))

    def test_interface_requirements_are_ids(self):
        from testcase_generator import extract_requirement_ids
        found = extract_requirement_ids(["| IF-A01 | e-Manifest -> Ezybus | XML VSED |\n| IF-A05 | Frontend -> Filter API |"])
        self.assertEqual(found["functional"], ["IF-A01", "IF-A05"])

    def test_ids_found_exclude_open_issues(self):
        from testcase_generator import extract_requirement_ids
        found = extract_requirement_ids([SRS])
        self.assertEqual(len(found["functional"]), 14)
        self.assertEqual(found["nfr"], ["NFR-01"])


if __name__ == "__main__":
    unittest.main()
