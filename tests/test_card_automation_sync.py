"""Tests for Dual-Mode QA Board Card Test Execution (Playwright Automation -> QA Test Automation + AI Inspection)."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from flask import Flask

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import card_automation_service as auto_svc  # noqa: E402
from routes.board_cards import bp as board_cards_bp  # noqa: E402

PROJECT_ID = "11111111-1111-1111-1111-111111111111"
SCRIPT_ID = "44444444-4444-4444-4444-444444444444"


SAMPLE_TCS = [
    {
        "tc_id": "TC-001",
        "title": "Login with valid credentials",
        "priority": "High",
        "category": "Functional",
        "preconditions": "Registered user exists",
        "steps": ["Open /login", "Enter valid email and password", "Click Sign In"],
        "expected_result": "Redirected to /dashboard",
    },
    {
        "tc_id": "TC-002",
        "title": "Account lockout after 5 failed attempts",
        "priority": "High",
        "category": "Security",
        "preconditions": "4 failed attempts",
        "steps": ["Submit 5th invalid password"],
        "expected_result": "Account locked 15 minutes (AUTH_LOCKED_15M)",
    },
]


class TestCardAutomationSync(unittest.TestCase):
    def setUp(self):   # no files in playwright_tests, no database
        for target, value in (("card_target.write_card_helpers", None),
                              ("card_automation_service._project_environments", [])):
            p = patch(target, return_value=value)
            p.start()
            self.addCleanup(p.stop)

    def test_detect_mode_auto_selects_playwright_for_tc_card(self):
        mode, reason = auto_svc.detect_card_execution_mode(
            execution_mode="auto",
            test_cases=SAMPLE_TCS,
            card_title="Enforce login lockout",
            card_type="Feature",
            card_labels=["Auth", "Security"],
        )
        self.assertEqual(mode, "playwright_automation")
        self.assertIn("2", reason)

    def test_detect_mode_auto_selects_ai_inspection_for_non_tc_card(self):
        mode, reason = auto_svc.detect_card_execution_mode(
            execution_mode="auto",
            test_cases=[],
            card_title="Sprint 12 Planning & Documentation Update",
            card_type="Documentation",
            card_labels=["docs", "planning"],
        )
        self.assertEqual(mode, "ai_inspection")
        self.assertIn("เอกสาร", reason)

    def test_non_tc_keywords_match_whole_words_only(self):
        self.assertFalse(auto_svc._is_non_tc_card("จัดการ OCE (Container) => เช็ค plant และจำนวนตู้"))
        self.assertFalse(auto_svc._is_non_tc_card("Docker login page"))
        self.assertTrue(auto_svc._is_non_tc_card("Release plan Q1"))
        self.assertTrue(auto_svc._is_non_tc_card("Weekly meetings"))

    def test_detect_mode_honors_explicit_override(self):
        mode, _ = auto_svc.detect_card_execution_mode(
            execution_mode="ai_inspection",
            test_cases=SAMPLE_TCS,
            card_title="Login feature",
        )
        self.assertEqual(mode, "ai_inspection")

        mode2, _ = auto_svc.detect_card_execution_mode(
            execution_mode="playwright_automation",
            test_cases=[],
            card_title="Smoke check",
        )
        self.assertEqual(mode2, "playwright_automation")

    def test_playwright_automation_generates_runs_and_saves_coverage(self):
        generated_ts = """```ts
import { test, expect } from '@playwright/test';

test.describe('Enforce login lockout', () => {
  test('TC-001: Login with valid credentials', async ({ page }) => {
    await page.goto('https://uat.example.com/login');
    await expect(page.locator('body')).toBeVisible();
  });

  test('TC-002: Account lockout after 5 failed attempts', async ({ page }) => {
    await page.goto('https://uat.example.com/login');
    await expect(page.locator('body')).toBeVisible();
  });
});
```"""
        fake_saved_record = {
            "script_id": SCRIPT_ID,
            "project_id": PROJECT_ID,
            "card_id": "TRL-42",
            "card_title": "Enforce login lockout",
            "filename": "card_trl_42_enforce_login_lockout.spec.ts",
            "rel_path": f"{PROJECT_ID}/card_trl_42_enforce_login_lockout.spec.ts",
            "tc_ids": ["TC-001", "TC-002"],
            "test_cases": SAMPLE_TCS,
            "script_code": generated_ts,
            "target_url": "https://uat.example.com/login",
            "environment": "UAT",
            "last_run_status": "PASS",
            "last_run_output": "2 passed (1.8s)",
            "updated_at": "2026-12-16T10:00:00+00:00",
        }
        fake_pw_res = {
            "success": True,
            "output": "2 passed (1.8s)",
            "results": [],
            "counts": {"passed": 2, "failed": 0, "skipped": 0},
            "verdict": "passed",
        }

        with patch("gemini_utils.call_gemini", return_value=(generated_ts, None)), \
             patch("agent_5_test_runner.save_playwright_test_code", return_value=(True, "Saved")) as mock_save_disk, \
             patch("agent_5_test_runner.run_playwright_test_detailed", return_value=fake_pw_res), \
             patch.object(auto_svc, "upsert_automation_script_record", return_value=fake_saved_record) as mock_upsert, \
             patch.object(auto_svc, "_persist_card_execution_summary") as mock_persist_card, \
             patch.object(auto_svc, "get_project_automated_tc_map", return_value={
                 "TC-001": {"script_id": SCRIPT_ID, "filename": fake_saved_record["filename"], "rel_path": fake_saved_record["rel_path"], "status": "PASS", "updated_at": fake_saved_record["updated_at"]},
                 "TC-002": {"script_id": SCRIPT_ID, "filename": fake_saved_record["filename"], "rel_path": fake_saved_record["rel_path"], "status": "PASS", "updated_at": fake_saved_record["updated_at"]},
             }):
            res = auto_svc.execute_smart_card_test(
                PROJECT_ID,
                {
                    "card_id": "TRL-42",
                    "card_title": "Enforce login lockout",
                    "description": "Lockout after 5 failed attempts",
                    "target_url": "https://uat.example.com/login",
                    "environment": "UAT",
                    "execution_mode": "auto",
                    "test_cases": SAMPLE_TCS,
                },
            )

        self.assertTrue(res["success"])
        self.assertEqual(res["resolved_mode"], "playwright_automation")
        self.assertEqual(res["verdict"], "PASS")
        self.assertTrue(res["is_passed"])
        self.assertEqual(res["score_percent"], 100)
        self.assertIsNotNone(res["saved_script"])
        self.assertEqual(res["saved_script"]["script_id"], SCRIPT_ID)
        self.assertIn("TC-001", res["automated_tc_map"])
        self.assertIn("TC-002", res["automated_tc_map"])
        mock_save_disk.assert_called_once()
        mock_upsert.assert_called_once()
        mock_persist_card.assert_called_once()

    def test_playwright_automation_handles_offline_runner_gracefully(self):
        """If Playwright binary/target is unreachable, still save script & return clean NEEDS_REVIEW (no 500)."""
        with patch("gemini_utils.call_gemini", side_effect=RuntimeError("Offline no API key")), \
             patch("agent_5_test_runner.save_playwright_test_code", return_value=(True, "Saved")), \
             patch("agent_5_test_runner.run_playwright_test_detailed", side_effect=RuntimeError("Browser not installed")), \
             patch.object(auto_svc, "upsert_automation_script_record") as mock_upsert, \
             patch.object(auto_svc, "_persist_card_execution_summary"), \
             patch.object(auto_svc, "get_project_automated_tc_map", return_value={}):
            mock_upsert.return_value = {
                "script_id": SCRIPT_ID,
                "filename": "card_trl_50_offline.spec.ts",
                "rel_path": f"{PROJECT_ID}/card_trl_50_offline.spec.ts",
                "tc_ids": ["TC-001"],
                "last_run_status": "SAVED_OFFLINE",
                "updated_at": "2026-12-16T10:00:00+00:00",
            }
            res = auto_svc.execute_smart_card_test(
                PROJECT_ID,
                {
                    "card_id": "TRL-50",
                    "card_title": "Offline test",
                    "execution_mode": "playwright_automation",
                    "test_cases": [SAMPLE_TCS[0]],
                },
            )

        self.assertTrue(res["success"])
        self.assertEqual(res["resolved_mode"], "playwright_automation")
        self.assertEqual(res["verdict"], "NEEDS_REVIEW")
        self.assertFalse(res["playwright_run"]["executed"])
        self.assertIn("TC-001", res["automated_tc_map"])
        # Verify fallback Playwright code was valid TypeScript containing TC-001
        saved_code = mock_upsert.call_args.kwargs["script_code"]
        self.assertIn("@playwright/test", saved_code)
        self.assertIn("TC-001", saved_code)

    def test_ai_inspection_for_non_tc_card_does_not_create_playwright_script(self):
        llm_inspection = json.dumps({
            "verdict": "PASS",
            "score_percent": 92,
            "summary": "เอกสารแผนงาน Sprint 12 ครบถ้วนและสอดคล้องกับ SRS",
            "matched_criteria": ["ระบุเป้าหมายและกำหนดส่งชัดเจน"],
            "discrepancies": [],
            "findings": [
                {"severity": "info", "title": "Scope ชัดเจน", "detail": "ตรงตามเอกสาร TOR"}
            ],
            "recommendation": "สามารถนำเข้าประชุม Kickoff ได้ทันที",
        })

        with patch("db_ingestion.search_knowledge_base", return_value=[{"filename": "TOR.md", "chunk_text": "Sprint 12 scope"}]), \
             patch("gemini_utils.call_gemini", return_value=(llm_inspection, None)), \
             patch.object(auto_svc, "_persist_card_execution_summary") as mock_persist, \
             patch.object(auto_svc, "get_project_automated_tc_map", return_value={}):
            res = auto_svc.execute_smart_card_test(
                PROJECT_ID,
                {
                    "card_id": "TRL-88",
                    "card_title": "Sprint 12 Planning Documentation",
                    "card_type": "Documentation",
                    "card_labels": ["docs"],
                    "description": "Prepare sprint planning notes",
                    "execution_mode": "auto",
                    "test_cases": [],
                },
            )

        self.assertTrue(res["success"])
        self.assertEqual(res["resolved_mode"], "ai_inspection")
        self.assertEqual(res["verdict"], "PASS")
        self.assertTrue(res["is_passed"])
        self.assertEqual(res["score_percent"], 92)
        self.assertIsNone(res["saved_script"])
        self.assertIsNone(res["playwright_run"])
        self.assertEqual(len(res["findings"]), 1)
        mock_persist.assert_called_once()

    def test_flask_coverage_and_automation_scripts_routes(self):
        app = Flask(__name__)
        app.register_blueprint(board_cards_bp)
        client = app.test_client()

        fake_cov = {
            "TC-001": {
                "script_id": SCRIPT_ID,
                "filename": "card_trl_42_login.spec.ts",
                "rel_path": f"{PROJECT_ID}/card_trl_42_login.spec.ts",
                "status": "PASS",
                "card_id": "TRL-42",
                "card_title": "Enforce login lockout",
                "updated_at": "2026-12-16T10:00:00+00:00",
            }
        }
        fake_last_exec = {
            "execution_mode": "playwright_automation",
            "verdict": "PASS",
            "saved_script_id": SCRIPT_ID,
            "saved_script_filename": "card_trl_42_login.spec.ts",
            "tc_ids": ["TC-001"],
        }

        # 1. GET card test-cases returns automated_tc_map & last_execution
        with patch("routes.board_cards._load_card_analysis_from_db", return_value=({}, {"test_cases": SAMPLE_TCS})), \
             patch("card_automation_service.get_project_automated_tc_map", return_value=fake_cov), \
             patch("card_automation_service.load_card_last_execution", return_value=fake_last_exec):
            r_card = client.get(f"/api/projects/{PROJECT_ID}/cards/TRL-42/test-cases")
        self.assertEqual(r_card.status_code, 200)
        card_body = r_card.get_json()
        self.assertIn("TC-001", card_body["automated_tc_map"])
        self.assertEqual(card_body["last_execution"]["saved_script_id"], SCRIPT_ID)

        # 2. GET project automation-scripts
        fake_list = {
            "success": True,
            "project_id": PROJECT_ID,
            "scripts": [{"script_id": SCRIPT_ID, "filename": "card_trl_42_login.spec.ts", "tc_ids": ["TC-001"]}],
            "automated_tc_map": fake_cov,
            "total_scripts": 1,
            "total_automated_tcs": 1,
        }
        with patch("card_automation_service.list_project_automation_scripts", return_value=fake_list):
            r_list = client.get(f"/api/projects/{PROJECT_ID}/automation-scripts")
        self.assertEqual(r_list.status_code, 200)
        self.assertEqual(r_list.get_json()["total_automated_tcs"], 1)

        # 3. POST re-run saved script
        fake_rerun = {
            "success": True,
            "script": {"script_id": SCRIPT_ID, "last_run_status": "PASS"},
            "playwright_run": {"executed": True, "passed": True, "counts": {"passed": 1, "failed": 0, "skipped": 0}, "output": "1 passed"},
            "automated_tc_map": fake_cov,
        }
        with patch("card_automation_service.rerun_saved_automation_script", return_value=fake_rerun):
            r_run = client.post(f"/api/projects/{PROJECT_ID}/automation-scripts/{SCRIPT_ID}/run", json={})
        self.assertEqual(r_run.status_code, 200)
        self.assertTrue(r_run.get_json()["playwright_run"]["passed"])


if __name__ == "__main__":
    unittest.main()
