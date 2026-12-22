"""QA Research context: the parts that answer the question must reach the model within its size limit."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import db_ingestion as d  # noqa: E402


def _reqs(n=170):
    out = []
    for i in range(n):
        out.append({"code": f"FR-XX-{i:03d}", "title": f"ฟังก์ชันทั่วไป {i}",
                    "description": "รายละเอียดยาว " * 40, "steps": "['1. เปิดหน้า']", "expected": "['สำเร็จ']"})
    if n <= 120:
        return out
    out[120] = {"code": "FR-MM-07", "title": "การนำเข้าข้อมูล B/L ผ่าน Excel",
                "description": "ตรวจเลขตู้ไม่ซ้ำ Container Number ต้องถูกต้อง", "steps": "", "expected": ""}
    return out


class RankRequirements(unittest.TestCase):
    def test_question_words_and_named_codes_come_first(self):
        reqs = _reqs()
        ranked = d.rank_requirements(reqs, 'บันทึก MMAN แล้วขึ้น "Invalid Container Number"')
        self.assertEqual(ranked[0]["code"], "FR-MM-07")

    def test_code_in_matching_excerpts_counts(self):
        reqs = _reqs()
        ranked = d.rank_requirements(reqs, "อะไรก็ได้", excerpts_text="ดู FR-XX-050 ประกอบ")
        self.assertEqual(ranked[0]["code"], "FR-XX-050")

    def test_ties_keep_document_order(self):
        reqs = _reqs(5)
        self.assertEqual([r["code"] for r in d.rank_requirements(reqs, "zzz")],
                         [r["code"] for r in reqs])


class RequirementsSection(unittest.TestCase):
    def test_every_requirement_listed_and_relevant_ones_in_full_within_limit(self):
        reqs = _reqs()
        text = d.requirements_section(reqs, "Container Number", 20000)
        self.assertLessEqual(len(text), 20000)
        for r in reqs:
            self.assertIn(f"[{r['code']}]", text)
        self.assertIn("ตรวจเลขตู้ไม่ซ้ำ", text)          # the relevant one carries its detail
        self.assertIn("ชื่อเท่านั้น", text)                # the rest are marked as titles only

    def test_small_list_all_in_full(self):
        reqs = _reqs(3)
        text = d.requirements_section(reqs, "x", 100000)
        self.assertEqual(text.count("Description:"), 3)
        self.assertNotIn("ชื่อเท่านั้น", text)


class FitContext(unittest.TestCase):
    def parts(self):
        return {
            "meta": "### [PROJECT METADATA]\n- Project",
            "reqs": "### [STRUCTURED REQUIREMENTS]\n" + "x" * 95000,
            "excerpts": "### [HIGHLY RELEVANT EXCERPTS]\nInvalid Container Number excerpt",
            "audits": "### [QA CONSULT AUDIT FINDINGS]\nfinding",
            "testcases": "### [EXTRACTED AUTOMATION TEST CASES]\nTC-1",
            "overviews": "### [KEY DOCUMENT EXCERPTS]\n" + "o" * 30000,
        }

    def test_relevant_sections_survive_the_budget(self):
        text = d._fit_context(self.parts(), _reqs(), "Container Number", [], 100000)
        self.assertLessEqual(len(text), 100000)
        for head in ("HIGHLY RELEVANT EXCERPTS", "QA CONSULT AUDIT FINDINGS", "EXTRACTED AUTOMATION TEST CASES"):
            self.assertIn(head, text)
        self.assertLess(text.index("HIGHLY RELEVANT EXCERPTS"), text.index("STRUCTURED REQUIREMENTS"))

    def test_tight_budget_cuts_the_least_useful_last(self):
        text = d._fit_context(self.parts(), _reqs(), "Container Number", [], 30000)
        self.assertLessEqual(len(text), 30000)
        self.assertIn("HIGHLY RELEVANT EXCERPTS", text)


class ResearchPrompt(unittest.TestCase):
    def test_persona_and_grounding_rules(self):
        from orchestrator.agents import QAResearchAgent
        from orchestrator.state import QAState
        system, _ = QAResearchAgent._build_prompt_and_system(
            QAState(project_id="p", project_name="69E", project_code="69E", doc_type="deep_research",
                    kb_context="ctx", instruction="q", original_text=""))
        self.assertIn("ดร.เมธาวี", system)
        self.assertNotIn("Rainbow", system)
        self.assertIn("ความรู้ทั่วไป — ไม่อยู่ในเอกสารโครงการ", system)
        self.assertIn("ห้ามปนข้อมูลข้ามโมดูล", system)


if __name__ == "__main__":
    unittest.main()
