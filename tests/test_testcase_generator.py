import json
import os
import re
import sys
import threading
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import testcase_generator as tg  # noqa: E402

SRS = """
สารบัญ
FR-VS-01 หน้าตารางข้อมูล 12
FR-VS-02 ค้นหา 12
FR-SA-01 หน้าตาราง SAOPER 17
1. บทนำ ขอบเขตระบบ e-Manifest
FR-VS-01 หน้าตารางข้อมูล
คำอธิบาย ระบบต้องแสดงตาราง Vessel Schedule พร้อมคอลัมน์ Vessel, Voyage, ETA และรองรับ Inbound / Outbound
ตรวจตาม BR-05
FR-VS-02 ค้นหา
คำอธิบาย ค้นหาด้วย Universal Search และช่วงวันที่ ETA ไม่เกิน 31 วัน
FR-SA-01 หน้าตาราง SAOPER
คำอธิบาย แสดงรายการ Ship Agent Operator แบบ Lazy Load
BR-05 กฎการตรวจ RCN ต้องอ้างอิง VSED ที่ Accept แล้ว
NFR-01 เวลาตอบสนองไม่เกิน 3 วินาที
"""


class TestExtraction(unittest.TestCase):
    def test_ids_split_by_kind_in_order(self):
        ids = tg.extract_requirement_ids([SRS])
        self.assertEqual(ids["functional"], ["FR-VS-01", "FR-VS-02", "FR-SA-01"])
        self.assertEqual(ids["nfr"], ["NFR-01"])
        self.assertEqual(ids["br"], ["BR-05"])

    def test_structured_req_codes_are_included(self):
        ids = tg.extract_requirement_ids(["no ids here"], ["REQ0001", "REQ0002", "bogus"])
        self.assertEqual(ids["functional"], ["REQ0001", "REQ0002"])

    def test_definition_block_beats_table_of_contents(self):
        blocks = tg.requirement_blocks(SRS)
        self.assertIn("Universal Search", blocks["FR-VS-02"])
        self.assertIn("Inbound / Outbound", blocks["FR-VS-01"])
        self.assertEqual(tg.referenced_rules(blocks, ["FR-VS-01"]), ["BR-05"])


class TestModules(unittest.TestCase):
    def test_every_id_lands_in_exactly_one_module(self):
        model = [
            {"sheet_name": "Test Case VSED", "short_code": "VSED", "module_name": "Sea", "function_name": "Vessel Schedule (VSED)",
             "req_ids": ["FR-VS-01", "FR-XX-99"]},   # FR-VS-02 forgotten, FR-XX-99 invented
        ]
        mods = tg.reconcile_modules(model, ["FR-VS-01", "FR-VS-02", "FR-SA-01"], ["NFR-01"])
        all_ids = [r for m in mods for r in m["req_ids"]]
        self.assertEqual(sorted(all_ids), sorted(["FR-VS-01", "FR-VS-02", "FR-SA-01", "NFR-01"]))
        self.assertEqual(len(all_ids), len(set(all_ids)))
        self.assertEqual(mods[0]["req_ids"], ["FR-VS-01", "FR-VS-02"])   # sibling joined by prefix
        self.assertEqual(mods[-1]["short_code"], "NFR")
        self.assertTrue(all(len(m["sheet_name"]) <= 31 for m in mods))

    def test_no_model_plan_groups_by_prefix(self):
        mods = tg.reconcile_modules(None, ["FR-VS-01", "FR-SA-01", "FR-VS-02"], [])
        self.assertEqual([m["req_ids"] for m in mods], [["FR-VS-01", "FR-VS-02"], ["FR-SA-01"]])


class TestGeneration(unittest.TestCase):
    def _fake_model(self, skip_first=None, plan_size=5, first_pass_cases=5):
        calls = []
        lock = threading.Lock()

        def call(prompt, max_tokens):
            with lock:
                calls.append(prompt)
            if '"modules"' in prompt:
                return json.dumps({"workbook_info": {"author": "QA Team"}, "glossary": [{"term": "RCN", "definition": "x"}],
                                   "modules": [{"sheet_name": "Test Case VSED", "short_code": "VSED", "module_name": "Sea Manifest",
                                                "function_name": "Vessel Schedule", "req_ids": ["FR-VS-01", "FR-VS-02"]},
                                               {"sheet_name": "Test Case SAOPER", "short_code": "SAOPER", "module_name": "Sea Manifest",
                                                "function_name": "Ship Agent Operator", "req_ids": ["FR-SA-01"]}]})
            line = next(l for l in prompt.splitlines() if l.startswith("Write test cases ONLY for these requirements:"))
            ids = [x.strip() for x in line.split(":", 1)[1].strip().rstrip(".").split(",")]
            if "# END-TO-END FLOW PASS" in prompt:
                flows = [{"Test Case ID": "X", "Test Case Objective": f"flow {k} {ids[0]}", "Test Type": "Positive",
                          "Req No.": ", ".join(ids)} for k in range(2)]
                return json.dumps({"coverage_plan": [], "test_cases": flows})
            topup = "# TOP-UP PASS" in prompt
            cases, plan = [], []
            for rid in ids:
                plan.append({"req": rid, "conditions": [f"cond {k} {rid}" for k in range(plan_size)]})
                if rid == skip_first and not topup:
                    continue
                if topup:
                    need = int(re.search(rf"## {re.escape(rid)}: has \d+ case\(s\); write at least (\d+)", prompt).group(1))
                    cases += [{"Test Case ID": "X", "Test Case Objective": f"extra {k} {rid}", "Test Type": "Positive",
                               "Req No.": rid} for k in range(need)]
                    continue
                cases.append({"Test Case ID": "X", "Test Case Objective": f"pos {rid}", "Test Type": "Positive", "Req No.": rid})
                cases.append({"Test Case ID": "X", "Test Case Objective": f"neg {rid}", "Test Type": "Negative", "Req No.": f"{rid}, BR-05"})
                cases += [{"Test Case ID": "X", "Test Case Objective": f"more {k} {rid}", "Test Type": "Positive",
                           "Req No.": rid} for k in range(first_pass_cases - 2)]
            return "```json\n" + json.dumps({"coverage_plan": plan, "test_cases": cases}, ensure_ascii=False) + "\n```"
        return call, calls

    def test_full_coverage_ids_and_counts(self):
        call, calls = self._fake_model()
        data = tg.generate_test_case_workbook(call_model=call, srs_texts=[SRS], project_name="TIFFA",
                                              project_code="69E", doc_name="TC", today_str="11/12/2026")
        sheets = {s["sheet_name"]: s for s in data["test_case_sheets"]}
        self.assertEqual(set(sheets), {"Test Case VSED", "Test Case SAOPER", "Test Case NFR", tg.FLOW_SHEET})
        vs = sheets["Test Case VSED"]["test_cases"]
        self.assertEqual([tc["Test Case ID"] for tc in vs], [f"69E-VSED-{n:03d}" for n in range(1, 11)])
        self.assertEqual(vs[0]["Req No."], "FR-VS-01")
        self.assertEqual(data["coverage"]["requirements_uncovered"], [])
        summary = {s["function"]: s for s in data["execute_test_summary"]}
        self.assertEqual(summary["Vessel Schedule"]["tc_count"], 10)
        self.assertEqual(summary["Vessel Schedule"]["est_hours"], 2.5)
        flows = sheets[tg.FLOW_SHEET]["test_cases"]
        self.assertEqual(len(flows), 4)                                 # 2 per functional menu, none for NFR
        self.assertEqual(flows[0]["Test Case ID"], "69E-E2E-001")
        self.assertTrue(all(tc["Test Case Objective"].startswith("[E2E] ") for tc in flows))
        self.assertEqual(flows[0]["Req No."], "FR-VS-01, FR-VS-02")
        self.assertFalse(any("# TOP-UP PASS" in p for p in calls))     # plan met on the first pass
        self.assertEqual(vs[0]["Actual Result"], "")

    def test_gap_fill_recovers_missing_requirement(self):
        call, calls = self._fake_model(skip_first="FR-VS-02")
        data = tg.generate_test_case_workbook(call_model=call, srs_texts=[SRS], project_name="TIFFA",
                                              project_code="69E", doc_name="TC", today_str="11/12/2026")
        self.assertTrue(any("previous pass produced NO test case for: FR-VS-02" in p for p in calls))
        self.assertEqual(data["coverage"]["requirements_uncovered"], [])
        vs_ids = [tc["Req No."] for tc in data["test_case_sheets"][0]["test_cases"]]
        self.assertEqual(vs_ids[:2], ["FR-VS-01", "FR-VS-01, BR-05"])   # SRS order kept after gap fill
        self.assertEqual(vs_ids.count("FR-VS-02"), 5)

    def test_required_conditions_reach_only_their_batch_and_are_topped_up(self):
        call, calls = self._fake_model()
        cond = "ส่ง Ezybus ไม่สำเร็จ Mailbox ต้องไม่เปลี่ยน"
        tg.generate_test_case_workbook(call_model=call, srs_texts=[SRS], project_name="TIFFA",
                                       project_code="69E", doc_name="TC", today_str="11/12/2026",
                                       required_conditions={"FR-VS-01": [cond], "FR-XX-99": ["ignored"]})
        first = [p for p in calls if "# ===== THIS BATCH =====" in p and "# TOP-UP PASS" not in p
                 and "# END-TO-END FLOW PASS" not in p]
        vs_batch = next(p for p in first if "ONLY for these requirements: FR-VS-01" in p)
        sa_batch = next(p for p in first if "ONLY for these requirements: FR-SA-01" in p)
        self.assertIn("# CONDITIONS A QA REVIEWER FOUND MISSING", vs_batch)
        self.assertIn(f"## FR-VS-01\n- {cond}", vs_batch)
        self.assertNotIn(cond, sa_batch)
        self.assertNotIn("ignored", "".join(calls))
        # The fake model never writes the reviewer's condition, so the top-up pass must ask for it
        topups = [p for p in calls if "# TOP-UP PASS" in p and "FR-VS-01: has" in p]
        self.assertTrue(topups)
        self.assertIn(f"- {cond}", topups[0])

    def test_thin_requirements_are_topped_up_to_their_plan(self):
        call, calls = self._fake_model(plan_size=6, first_pass_cases=2)
        data = tg.generate_test_case_workbook(call_model=call, srs_texts=[SRS], project_name="TIFFA",
                                              project_code="69E", doc_name="TC", today_str="11/12/2026")
        topups = [p for p in calls if "# TOP-UP PASS" in p]
        self.assertTrue(topups)
        self.assertIn("Already written (do NOT repeat these):\n- pos FR-VS-01", topups[0])
        self.assertIn("- cond 5 FR-VS-01", topups[0])
        vs = data["test_case_sheets"][0]["test_cases"]
        per_req = {r: sum(1 for tc in vs if tg.primary_id(tc) == r) for r in ("FR-VS-01", "FR-VS-02")}
        self.assertEqual(per_req, {"FR-VS-01": 6, "FR-VS-02": 6})

    def test_topup_drops_repeated_conditions_and_objectives(self):
        tg_plan = {"FR-VS-01": ["a", "b"]}
        topups = []

        def call(prompt, max_tokens):
            if '"modules"' in prompt:
                return json.dumps({"modules": [{"sheet_name": "Test Case VSED", "short_code": "VSED", "module_name": "M",
                                                "function_name": "F", "req_ids": ["FR-VS-01", "FR-VS-02"]}]})
            if "# END-TO-END FLOW PASS" in prompt:
                return json.dumps({"test_cases": []})
            line = next(l for l in prompt.splitlines() if l.startswith("Write test cases ONLY for these requirements:"))
            ids = [x.strip() for x in line.split(":", 1)[1].strip().rstrip(".").split(",")]
            if "# TOP-UP PASS" in prompt:
                topups.append(prompt)
                cases = []
                for rid in ids:
                    cases += [{"Test Case Objective": "check a again", "Req No.": rid, "Condition": "a"},   # repeat condition
                              {"Test Case Objective": f"first {rid}", "Req No.": rid},                   # repeat objective
                              {"Test Case Objective": f"new {len(topups)} {rid}", "Req No.": rid, "Condition": "c"}]
                return json.dumps({"coverage_plan": [{"req": r, "conditions": ["c"]} for r in ids], "test_cases": cases})
            return json.dumps({"coverage_plan": [{"req": r, "conditions": tg_plan.get(r, ["a", "b"])} for r in ids],
                               "test_cases": [{"Test Case Objective": f"first {r}", "Req No.": r, "Condition": "a"} for r in ids]})
        data = tg.generate_test_case_workbook(call_model=call, srs_texts=[SRS], project_name="P", project_code="P",
                                              doc_name="D", today_str="x")
        self.assertIn("Conditions NOT yet tested (write one case for each):\n- b", topups[0])
        self.assertNotIn("- a\n", topups[0].split("Conditions NOT yet tested")[1])
        objs = [tc["Test Case Objective"] for tc in data["test_case_sheets"][0]["test_cases"] if tg.primary_id(tc) == "FR-VS-01"]
        self.assertEqual(objs.count("first FR-VS-01"), 1)
        self.assertNotIn("check a again", objs)

    def test_norm_text_keeps_thai_marks(self):
        self.assertNotEqual(tg._norm_text("ปิด"), tg._norm_text("ปด"))
        self.assertEqual(tg._norm_text("Check (Negative) x"), tg._norm_text("check x"))

    def test_depth_target_floor_and_cap(self):
        self.assertEqual(tg.depth_target("FR-VS-01", []), tg.MIN_CASES_FR)
        self.assertEqual(tg.depth_target("NFR-01", []), tg.MIN_CASES_NFR)
        self.assertEqual(tg.depth_target("FR-VS-01", ["c"] * 7), 7)
        self.assertEqual(tg.depth_target("FR-VS-01", ["c"] * 40), tg.MAX_CASES_TARGET)
        self.assertEqual(tg.primary_id({"Req No.": "BR-05, FR-VS-07"}), "FR-VS-07")

    def _batch_prompts(self, calls):
        return [p for p in calls if "Write test cases ONLY for these requirements:" in p]

    def test_batches_share_an_identical_cacheable_prefix(self):
        call, calls = self._fake_model()
        tg.generate_test_case_workbook(call_model=call, srs_texts=[SRS], project_name="TIFFA",
                                       project_code="69E", doc_name="TC", today_str="11/12/2026",
                                       framework_header="SKILL TEXT", exit_criteria_section="EXIT CRITERIA")
        batches = self._batch_prompts(calls)
        self.assertGreaterEqual(len(batches), 3)
        prefixes = {p.split("# ===== THIS BATCH =====")[0] for p in batches}
        self.assertEqual(len(prefixes), 1)
        self.assertIn("SKILL TEXT", prefixes.pop())

    def test_fallback_context_is_searched_not_dumped(self):
        call, calls = self._fake_model()
        kb = "UNRELATED KB TEXT " * 2000 + "\nREQ0009 ระบบต้องส่งออกไฟล์ XML\n" + "MORE KB " * 2000
        tg.generate_test_case_workbook(call_model=call, srs_texts=[SRS], project_name="P", project_code="P",
                                       doc_name="D", today_str="x", structured_reqs=[{"req_code": "REQ0009"}],
                                       fallback_context=kb)
        joined = "\n".join(self._batch_prompts(calls))
        self.assertIn("ระบบต้องส่งออกไฟล์ XML", joined)
        self.assertNotIn("UNRELATED KB TEXT UNRELATED", joined)

    def test_budget_stops_remaining_batches(self):
        call, calls = self._fake_model()
        state = {"n": 0}

        def budget_ok():
            state["n"] += 1
            return state["n"] <= 1          # allow only the first batch
        data = tg.generate_test_case_workbook(call_model=call, srs_texts=[SRS], project_name="P", project_code="P",
                                              doc_name="D", today_str="x", budget_ok=budget_ok)
        self.assertTrue(data["coverage"]["stopped_by_budget"])
        self.assertTrue(data["coverage"]["requirements_uncovered"])
        self.assertEqual(len(self._batch_prompts(calls)), 1)

    def test_returns_none_without_requirement_ids(self):
        call, calls = self._fake_model()
        self.assertIsNone(tg.generate_test_case_workbook(call_model=call, srs_texts=["plain text"], project_name="P",
                                                         project_code="P", doc_name="D", today_str="x"))
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
