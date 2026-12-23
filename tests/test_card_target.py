"""Which website and page a QA Board card is tested on (backend/card_target.py)."""
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))

import card_automation_service as auto_svc
import card_target as ct

PID = "11111111-1111-1111-1111-111111111111"
SITE = "https://app.acme.test/"
CARD = """- ทำทั้งหน้าบ้านและหลังบ้าน (validate ซ้ำที่ API นำเข้ากำหนดการ)
โค้ดที่เกี่ยวข้อง: หน้า /OCE_Data_Management, oceMGTController.js, fg.schedule_picking (sp_plant_id)"""


class CardTargetTests(unittest.TestCase):
    def test_page_is_read_from_the_card(self):
        self.assertEqual(ct.card_routes(CARD), ["/OCE_Data_Management"])
        self.assertEqual(ct.card_routes("Orders => /orders/list"), ["/orders/list"])

    def test_text_that_is_not_a_page_is_ignored(self):
        text = "เพิ่ม/ลบ and/or 22/12 KB/SRS เรียก /api/orders แก้ /src/app.js ดู /lib/x.py https://trello.com/c/abc </b>"
        self.assertEqual(ct.card_routes(text, [SITE]), [])

    def test_link_counts_only_on_the_projects_own_site(self):
        text = "https://trello.com/c/abc แล้วดู https://app.acme.test/orders/12"
        self.assertEqual(ct.card_routes(text, [SITE]), ["/orders/12"])

    def test_default_and_example_sites_are_not_set(self):
        for url in ("", None, "http://localhost:5173", "http://127.0.0.1:5173/x", "https://uat.example.com"):
            self.assertTrue(ct.is_placeholder_site(url), url)
        for url in (SITE, "http://localhost:3000", "http://203.0.113.5:5019/SignIn"):
            self.assertFalse(ct.is_placeholder_site(url), url)

    def test_sign_in_page_is_cut_from_the_base_url(self):
        self.assertEqual(ct.join_url("http://h.test:5019/SignIn", "/orders"), "http://h.test:5019/orders")
        self.assertEqual(ct.join_url("https://h.test/app/", "orders"), "https://h.test/app/orders")
        self.assertEqual(ct.join_url("https://h.test", ""), "")

    def test_sitemap_needs_a_real_match(self):
        nodes = [{"title": "Dashboard", "path": "/dashboard"}, {"title": "Orders", "path": "/orders"}]
        self.assertIsNone(ct.best_sitemap_node(nodes, ["container"]))
        self.assertEqual(ct.best_sitemap_node(nodes, ["orders"])["path"], "/orders")

    def test_environments(self):
        with patch.object(ct, "has_login", return_value=True):
            envs = ct.project_environments(PID, [
                {"env_type": "test", "url": "http://localhost:5173", "is_default": True},
                {"env_type": "uat", "url": "https://app.acme.test/login"}])
        self.assertEqual([(e["name"], e["url"], e["configured"], e["is_default"]) for e in envs],
                         [("TEST", "", False, False), ("UAT", "https://app.acme.test", True, True)])
        self.assertEqual(ct.login_site("https://app.acme.test/orders", envs), "https://app.acme.test/login")

    def test_env_account_is_never_used_on_another_site(self):
        acc = {"username": "u", "password": "p", "source": "env", "site": "x", "base_url": ""}
        with patch("test_account_store.resolve", return_value=acc), \
             patch.dict(os.environ, {"SPECTRA_TEST_BASE_URL": SITE}):
            self.assertEqual(ct.site_account(PID, SITE + "orders")["username"], "u")
            self.assertEqual(ct.site_account(PID, "https://other.test/")["password"], "")


class CardScriptTests(unittest.TestCase):
    AI = "import { test, expect } from '@playwright/test';\nimport x from 'y';\ntest('TC-001: a', async ({ page }) => {});\n"

    def test_every_test_signs_in_and_opens_the_page(self):
        code = ct.with_card_login(self.AI, SITE, SITE + "orders")
        self.assertIn(f'await openCardPage(page, "{SITE}", "{SITE}orders");', code)
        self.assertEqual(code.count("@playwright/test"), 1)
        self.assertNotIn("from 'y'", code)
        self.assertIn("TC-001: a", code)

    def test_a_card_about_the_sign_in_page_does_not_sign_in_first(self):
        self.assertIn('login", false);', ct.with_card_login(self.AI, SITE, SITE + "login"))

    def test_run_uses_the_site_named_in_the_script(self):
        with tempfile.TemporaryDirectory() as d:
            card, plain = os.path.join(d, "a.spec.ts"), os.path.join(d, "b.spec.ts")
            with open(card, "w", encoding="utf-8") as fh:
                fh.write(ct.with_card_login(self.AI, SITE, SITE + "orders"))
            with open(plain, "w", encoding="utf-8") as fh:
                fh.write(self.AI)
            env = {"SPECTRA_TEST_USERNAME": "old", "SPECTRA_TEST_PASSWORD": "old"}
            with patch.object(ct, "site_account", return_value={"username": "", "password": ""}):
                ct.apply_run_account(env, PID, d, [card])
            self.assertEqual(env, {"SPECTRA_TEST_BASE_URL": SITE})
            with patch("test_account_store.apply_to_env") as usual:
                ct.apply_run_account({}, PID, d, [card, plain])
            usual.assert_called_once()

    def test_all_skipped_is_not_a_pass(self):
        run = {"success": True, "output": "2 skipped", "verdict": "not_run",
               "counts": {"passed": 0, "failed": 0, "skipped": 2},
               "results": [{"status": "skipped", "reason": "หน้านี้ต้องล็อกอิน"}]}
        with patch("agent_5_test_runner.save_playwright_test_code", return_value=(True, "ok")), \
             patch("agent_5_test_runner.run_playwright_test_detailed", return_value=run):
            res = auto_svc._run_playwright_spec_safely("p/a.spec.ts", "x")
        self.assertEqual((res["status"], res["passed"]), ("SAVED_OFFLINE", False))
        self.assertEqual(res["not_run_reason"], "หน้านี้ต้องล็อกอิน")


if __name__ == "__main__":
    unittest.main()
