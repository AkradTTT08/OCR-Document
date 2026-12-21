"""Tests for QA Board Card Test Case Analysis & Knowledge Base Upsert Sync."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from flask import Flask

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import card_testcase_kb_service as svc  # noqa: E402
from routes.board_cards import bp as board_cards_bp  # noqa: E402


PROJECT_ID = "11111111-1111-1111-1111-111111111111"
TC_DOC_ID = "22222222-2222-2222-2222-222222222222"
SRS_DOC_ID = "33333333-3333-3333-3333-333333333333"


EXISTING_TC_SECTIONS_MD = """# Test Cases — Auth Portal

## Test Cases

### TC-001: Login with valid credentials
- **Priority:** High
- **Category:** Functional
- **Preconditions:** Registered user exists
- **Test Steps:**
  1. Open /login
  2. Enter valid email and password
  3. Click Sign In
- **Expected Result:** User is redirected to /dashboard

### TC-002: Login with invalid password
- **Priority:** High
- **Category:** Negative
- **Preconditions:** Registered user exists
- **Test Steps:**
  1. Open /login
  2. Enter valid email and wrong password
  3. Click Sign In
- **Expected Result:** Error message is shown
"""

EXISTING_TC_TABLE_MD = """# Test Cases — Checkout

| TC ID | Title | Priority | Category | Preconditions | Test Steps | Expected Result |
| --- | --- | --- | --- | --- | --- | --- |
| TC-001 | Checkout with credit card | High | Functional | Cart has 1 item | 1. Open cart<br>2. Pay by card | Order confirmed |
| TC-002 | Apply expired coupon | Medium | Negative | Cart has 1 item | 1. Enter EXPIRED10 | Discount rejected |
"""

SRS_MD = """# SRS — Authentication & MFA

## 3.2 Login Lockout Policy
After 5 consecutive failed login attempts, the account must be locked for 15 minutes
and display an error code AUTH_LOCKED_15M.

## 3.3 Remember Me Session
When 'Remember Me' is checked, session cookie lasts 30 days.
"""


class TestCardTestCaseKB(unittest.TestCase):
    def test_analyze_detects_existing_update_and_new_from_kb_and_srs(self):
        """Verify KB Test Cases are checked first and missing TCs are generated from SRS."""
        mock_docs = [
            {
                "doc_id": TC_DOC_ID,
                "filename": "TestCases_Auth.md",
                "doc_category": "Test Cases",
                "doc_type": "MD",
                "content": EXISTING_TC_SECTIONS_MD,
                "is_golden_data": True,
                "created_at": "2026-01-01T00:00:00",
            },
            {
                "doc_id": SRS_DOC_ID,
                "filename": "SRS_Auth_v2.md",
                "doc_category": "SRS",
                "doc_type": "PDF",
                "content": SRS_MD,
                "is_golden_data": True,
                "created_at": "2026-01-02T00:00:00",
            },
        ]

        mock_rag = [
            {
                "doc_id": TC_DOC_ID,
                "filename": "TestCases_Auth.md",
                "doc_category": "Test Cases",
                "chunk_text": "### TC-002: Login with invalid password\nExpected Result: Error message is shown",
                "similarity": 0.91,
            },
            {
                "doc_id": SRS_DOC_ID,
                "filename": "SRS_Auth_v2.md",
                "doc_category": "SRS",
                "chunk_text": "After 5 consecutive failed login attempts, lock account for 15 minutes (AUTH_LOCKED_15M).",
                "similarity": 0.89,
            },
        ]

        llm_fenced_json = """```json
        {
          "summary_note": "พบในคลัง 1 ข้อ แนะนำอัปเดต 1 ข้อ และสร้างใหม่จาก SRS 1 ข้อ",
          "test_cases": [
            {
              "tc_id": "TC-001",
              "title": "Login with valid credentials",
              "priority": "High",
              "category": "Functional",
              "status": "existing",
              "matched_tc_id": "TC-001",
              "source_doc": "TestCases_Auth.md",
              "preconditions": "Registered user exists",
              "steps": ["Open /login", "Enter valid credentials", "Click Sign In"],
              "expected_result": "User is redirected to /dashboard",
              "reason": "ครอบคลุมอยู่แล้วใน TestCases_Auth.md"
            },
            {
              "tc_id": "TC-002",
              "title": "Login with invalid password and lockout counter",
              "priority": "High",
              "category": "Negative",
              "status": "update",
              "matched_tc_id": "TC-002",
              "source_doc": "TestCases_Auth.md",
              "preconditions": "Registered user exists",
              "steps": ["Open /login", "Enter wrong password", "Verify remaining attempts counter"],
              "expected_result": "Error shown and failed attempt count increments",
              "reason": "การ์ดเพิ่มการนับจำนวนครั้งที่ผิดพลาดเพื่อเชื่อมกับ Lockout policy"
            },
            {
              "tc_id": "TC-003",
              "title": "Account locked 15 minutes after 5 failed attempts",
              "priority": "High",
              "category": "Security",
              "status": "new",
              "matched_tc_id": null,
              "source_doc": "SRS_Auth_v2.md",
              "preconditions": "User has 4 failed attempts",
              "steps": ["Submit 5th invalid password", "Attempt valid login immediately"],
              "expected_result": "Account locked for 15 minutes with code AUTH_LOCKED_15M",
              "reason": "สร้างใหม่จาก SRS Section 3.2 Login Lockout Policy"
            },
          ]
        }
        ```"""

        captured_prompt = {}

        def fake_call_gemini(prompt, **kwargs):
            captured_prompt["prompt"] = prompt
            return llm_fenced_json, None

        with patch.object(svc, "fetch_project_kb_documents", return_value=("Auth Portal", mock_docs)), \
             patch("db_ingestion.search_knowledge_base", return_value=mock_rag), \
             patch("gemini_utils.call_gemini", side_effect=fake_call_gemini):
            res = svc.analyze_card_test_cases(
                project_id=PROJECT_ID,
                card_id="TRL-42",
                card_title="Enforce 5-attempt login lockout",
                card_description="Lock account for 15 mins after 5 failed logins per SRS 3.2",
                card_labels=["Security", "Auth"],
                card_comments=[{"type": "commentCard", "user_name": "QA Lead", "text": "Check AUTH_LOCKED_15M"}],
            )

        self.assertTrue(res["success"])
        self.assertEqual(res["summary"]["total"], 3)
        self.assertEqual(res["summary"]["existing"], 1)
        self.assertEqual(res["summary"]["update"], 1)
        self.assertEqual(res["summary"]["new"], 1)
        self.assertTrue(res["summary"]["kb_has_testcase_doc"])
        self.assertTrue(res["summary"]["kb_has_srs_context"])
        self.assertEqual(res["target_kb_doc"]["doc_id"], TC_DOC_ID)
        self.assertFalse(res["target_kb_doc"]["will_create_new"])
        self.assertEqual(len(res["sources_used"]), 2)
        self.assertIn("TestCases_Auth.md", captured_prompt["prompt"])
        self.assertIn("SRS_Auth_v2.md", captured_prompt["prompt"])
        self.assertIn("AUTH_LOCKED_15M", captured_prompt["prompt"])

        by_id = {tc["tc_id"]: tc for tc in res["test_cases"]}
        self.assertEqual(by_id["TC-001"]["status"], "existing")
        self.assertEqual(by_id["TC-001"]["source_doc_id"], TC_DOC_ID)
        self.assertEqual(by_id["TC-002"]["status"], "update")
        self.assertEqual(by_id["TC-002"]["matched_tc_id"], "TC-002")
        self.assertEqual(by_id["TC-003"]["status"], "new")
        self.assertEqual(by_id["TC-003"]["source_doc_id"], SRS_DOC_ID)

    def test_analyze_generates_new_tcs_when_no_kb_tc_doc_exists(self):
        """When KB has SRS only (no TC doc), target_kb_doc.will_create_new should be True."""
        mock_docs = [
            {
                "doc_id": SRS_DOC_ID,
                "filename": "SRS_Auth_v2.md",
                "doc_category": "SRS",
                "doc_type": "PDF",
                "content": SRS_MD,
                "is_golden_data": False,
                "created_at": "2026-01-02T00:00:00",
            }
        ]
        llm_resp = json.dumps({
            "test_cases": [
                {
                    "tc_id": "TC-001",
                    "title": "Remember Me persists session for 30 days",
                    "priority": "Medium",
                    "category": "Functional",
                    "status": "new",
                    "source_doc": "SRS_Auth_v2.md",
                    "preconditions": "User on login page",
                    "steps": ["Check Remember Me", "Login"],
                    "expected_result": "Session cookie expiry is 30 days",
                }
            ]
        })

        with patch.object(svc, "fetch_project_kb_documents", return_value=("Auth Portal", mock_docs)), \
             patch("db_ingestion.search_knowledge_base", return_value=[]), \
             patch("gemini_utils.call_gemini", return_value=(llm_resp, None)):
            res = svc.analyze_card_test_cases(
                project_id=PROJECT_ID,
                card_id="TRL-99",
                card_title="Remember Me 30-day session",
                card_description="Implement Remember Me checkbox per SRS 3.3",
            )

        self.assertFalse(res["summary"]["kb_has_testcase_doc"])
        self.assertTrue(res["summary"]["kb_has_srs_context"])
        self.assertTrue(res["target_kb_doc"]["will_create_new"])
        self.assertEqual(res["target_kb_doc"]["doc_name"], "TestCases_Auth_Portal.md")
        self.assertEqual(res["summary"]["new"], 1)

    def test_upsert_sections_updates_duplicate_and_appends_new(self):
        """Upsert into section-based Markdown updates matching TC in place and appends new TC."""
        tcs_to_sync = [
            {
                "tc_id": "TC-002",
                "matched_tc_id": "TC-002",
                "title": "Login with invalid password (updated with counter)",
                "priority": "High",
                "category": "Negative",
                "preconditions": "Registered user exists",
                "steps": ["Open /login", "Submit wrong password", "Check remaining attempts"],
                "expected_result": "Shows error and remaining attempts = 4",
            },
            {
                "tc_id": "TC-003",
                "matched_tc_id": None,
                "title": "Lockout after 5 failed attempts",
                "priority": "High",
                "category": "Security",
                "preconditions": "User has 4 failed attempts",
                "steps": ["Submit 5th wrong password"],
                "expected_result": "Account locked 15 minutes (AUTH_LOCKED_15M)",
            },
        ]

        new_md, updated_cnt, added_cnt, details = svc.upsert_test_cases_in_markdown(
            EXISTING_TC_SECTIONS_MD, tcs_to_sync
        )

        self.assertEqual(updated_cnt, 1)
        self.assertEqual(added_cnt, 1)
        self.assertEqual([d["action"] for d in details], ["updated", "added"])
        self.assertIn("### TC-001: Login with valid credentials", new_md)
        self.assertEqual(new_md.count("### TC-002:"), 1)
        self.assertIn("Shows error and remaining attempts = 4", new_md)
        self.assertIn("### TC-003: Lockout after 5 failed attempts", new_md)
        self.assertIn("AUTH_LOCKED_15M", new_md)

    def test_upsert_markdown_table_updates_row_and_appends_new_row(self):
        """Upsert into table-based Markdown updates matching row in place and appends new row."""
        tcs_to_sync = [
            {
                "tc_id": "TC-002",
                "matched_tc_id": "TC-002",
                "title": "Apply expired coupon shows expiry date",
                "priority": "High",
                "category": "Negative",
                "preconditions": "Cart has 1 item",
                "steps": ["Enter EXPIRED10", "Click Apply"],
                "expected_result": "Error mentions coupon expiry date",
            },
            {
                "tc_id": "TC-003",
                "title": "Apply valid 20% coupon",
                "priority": "High",
                "category": "Functional",
                "preconditions": "Cart total >= 500",
                "steps": ["Enter SAVE20", "Click Apply"],
                "expected_result": "Total reduced by 20%",
            },
        ]

        new_md, updated_cnt, added_cnt, details = svc.upsert_test_cases_in_markdown(
            EXISTING_TC_TABLE_MD, tcs_to_sync
        )

        self.assertEqual(updated_cnt, 1)
        self.assertEqual(added_cnt, 1)
        self.assertEqual(new_md.count("| TC-001 |"), 1)
        self.assertEqual(new_md.count("| TC-002 |"), 1)
        self.assertIn("Error mentions coupon expiry date", new_md)
        self.assertIn("| TC-003 | Apply valid 20% coupon |", new_md)

    def test_sync_to_kb_updates_existing_doc_and_reindexes(self):
        """sync_test_cases_to_kb calls update_markdown_document (which re-chunks & re-embeds)."""
        mock_docs = [
            {
                "doc_id": TC_DOC_ID,
                "filename": "TestCases_Auth.md",
                "doc_category": "Test Cases",
                "doc_type": "MD",
                "content": EXISTING_TC_SECTIONS_MD,
                "is_golden_data": True,
                "created_at": "2026-01-01T00:00:00",
            }
        ]
        mock_update = MagicMock(return_value=(True, "Update successful"))

        with patch.object(svc, "fetch_project_kb_documents", return_value=("Auth Portal", mock_docs)), \
             patch("db_ingestion.update_markdown_document", mock_update):
            res = svc.sync_test_cases_to_kb(
                project_id=PROJECT_ID,
                card_id="TRL-42",
                card_title="Enforce lockout",
                test_cases=[
                    {
                        "tc_id": "TC-002",
                        "matched_tc_id": "TC-002",
                        "title": "Login with invalid password updated",
                        "priority": "High",
                        "category": "Negative",
                        "preconditions": "Registered user",
                        "steps": ["Submit wrong password"],
                        "expected_result": "Lockout counter increments",
                    },
                    {
                        "tc_id": "TC-003",
                        "title": "Lockout after 5 failures",
                        "priority": "High",
                        "category": "Security",
                        "preconditions": "4 failed attempts",
                        "steps": ["Submit 5th wrong password"],
                        "expected_result": "Account locked 15 min",
                    },
                ],
            )

        self.assertTrue(res["success"])
        self.assertEqual(res["updated_count"], 1)
        self.assertEqual(res["added_count"], 1)
        self.assertFalse(res["created_new_doc"])
        self.assertTrue(res["reindexed"])
        self.assertEqual(res["target_doc_id"], TC_DOC_ID)
        mock_update.assert_called_once()
        called_md = mock_update.call_args.kwargs["new_markdown_text"]
        self.assertIn("Lockout counter increments", called_md)
        self.assertIn("### TC-003: Lockout after 5 failures", called_md)

    def test_sync_to_kb_creates_new_doc_when_project_has_no_tc_doc(self):
        """sync_test_cases_to_kb calls ingest_markdown_document when no TC doc exists in KB."""
        mock_ingest = MagicMock(return_value=(True, "99999999-9999-9999-9999-999999999999"))

        with patch.object(svc, "fetch_project_kb_documents", return_value=("New App", [])), \
             patch("db_ingestion.ingest_markdown_document", mock_ingest):
            res = svc.sync_test_cases_to_kb(
                project_id=PROJECT_ID,
                card_id="TRL-10",
                card_title="Create user profile",
                test_cases=[
                    {
                        "tc_id": "TC-001",
                        "title": "Create profile with valid name",
                        "priority": "High",
                        "category": "Functional",
                        "preconditions": "Authenticated",
                        "steps": ["Fill name", "Click Save"],
                        "expected_result": "Profile saved",
                    }
                ],
            )

        self.assertTrue(res["success"])
        self.assertTrue(res["created_new_doc"])
        self.assertEqual(res["added_count"], 1)
        self.assertEqual(res["updated_count"], 0)
        self.assertTrue(res["reindexed"])
        self.assertEqual(res["target_doc_id"], "99999999-9999-9999-9999-999999999999")
        mock_ingest.assert_called_once()
        self.assertEqual(mock_ingest.call_args.kwargs["doc_category"], "Test Cases")
        self.assertEqual(mock_ingest.call_args.kwargs["filename"], "TestCases_New_App.md")

    def test_flask_routes_end_to_end(self):
        """Test Flask endpoints via test_client for analyze, get cached, sync, and validation errors."""
        app = Flask(__name__)
        app.register_blueprint(board_cards_bp)
        client = app.test_client()

        with patch("routes.board_cards._load_card_analysis_from_db", return_value=(None, None)):
            resp_bad = client.post(
                f"/api/projects/{PROJECT_ID}/cards/TRL-1/analyze-test-cases",
                json={},
            )
        self.assertEqual(resp_bad.status_code, 400)

        fake_analysis = {
            "success": True,
            "card_id": "TRL-1",
            "project_id": PROJECT_ID,
            "analyzed_at": "2026-12-16T06:00:00+00:00",
            "summary": {"total": 1, "existing": 0, "update": 0, "new": 1, "kb_has_testcase_doc": False, "kb_has_srs_context": True, "note": "สร้างใหม่ 1 ข้อ"},
            "sources_used": [{"doc_id": SRS_DOC_ID, "doc_name": "SRS.md", "doc_category": "SRS", "role": "srs_spec"}],
            "target_kb_doc": {"doc_id": None, "doc_name": "TestCases_KB.md", "doc_category": "Test Cases", "will_create_new": True},
            "available_tc_docs": [],
            "test_cases": [
                {
                    "tc_id": "TC-001",
                    "title": "Verify search filter",
                    "priority": "High",
                    "category": "Functional",
                    "status": "new",
                    "matched_tc_id": None,
                    "source_doc": "SRS.md",
                    "source_doc_id": SRS_DOC_ID,
                    "preconditions": "On list page",
                    "steps": ["Enter keyword", "Press Enter"],
                    "expected_result": "Filtered results shown",
                    "reason": "New from SRS",
                }
            ],
        }

        with patch("card_testcase_kb_service.analyze_card_test_cases", return_value=fake_analysis), \
             patch("routes.board_cards._save_card_analysis_to_db") as mock_save:
            resp_ok = client.post(
                f"/api/projects/{PROJECT_ID}/cards/TRL-1/analyze-test-cases",
                json={"card_title": "Add search filter", "card_description": "Filter list by keyword"},
            )
        self.assertEqual(resp_ok.status_code, 200)
        self.assertEqual(resp_ok.get_json()["summary"]["new"], 1)
        mock_save.assert_called_once()

        with patch("routes.board_cards._load_card_analysis_from_db", return_value=({}, fake_analysis)):
            resp_get = client.get(f"/api/projects/{PROJECT_ID}/cards/TRL-1/test-cases")
        self.assertEqual(resp_get.status_code, 200)
        self.assertTrue(resp_get.get_json()["has_analysis"])

        resp_sync_bad = client.post(
            f"/api/projects/{PROJECT_ID}/cards/TRL-1/sync-test-cases-kb",
            json={"test_cases": []},
        )
        self.assertEqual(resp_sync_bad.status_code, 400)

        fake_sync = {
            "success": True,
            "updated_count": 0,
            "added_count": 1,
            "unchanged_count": 0,
            "target_doc_id": TC_DOC_ID,
            "target_doc_name": "TestCases_KB.md",
            "created_new_doc": True,
            "reindexed": True,
            "details": [{"tc_id": "TC-001", "title": "Verify search filter", "action": "added", "matched_tc_id": None}],
            "message": "สร้างเอกสารใหม่ TestCases_KB.md และเพิ่ม Test Case 1 ข้อเข้าคลังความรู้เรียบร้อยแล้ว",
        }
        with patch("card_testcase_kb_service.sync_test_cases_to_kb", return_value=fake_sync), \
             patch("routes.board_cards._load_card_analysis_from_db", return_value=({}, fake_analysis)), \
             patch("routes.board_cards._save_card_analysis_to_db") as mock_save_after_sync:
            resp_sync = client.post(
                f"/api/projects/{PROJECT_ID}/cards/TRL-1/sync-test-cases-kb",
                json={"card_title": "Add search filter", "test_cases": fake_analysis["test_cases"]},
            )
        self.assertEqual(resp_sync.status_code, 200)
        body = resp_sync.get_json()
        self.assertTrue(body["success"])
        self.assertEqual(body["added_count"], 1)
        self.assertTrue(body["reindexed"])
        mock_save_after_sync.assert_called_once()


if __name__ == "__main__":
    unittest.main()
