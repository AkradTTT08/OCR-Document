"""Menu helpers of the web play (Phase 3) and the menu-label clicker of the data probe."""
import os
import re
import sys
import unittest

BACKEND = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend")
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import agent_playwright_automation as pa  # noqa: E402
import agent_test_data as td  # noqa: E402


class FakeEl:
    def __init__(self, page, text, visible=True):
        self.page, self.text, self.visible = page, text, visible

    def is_visible(self):
        return self.visible

    def click(self, timeout=None):
        self.page.clicked.append(self.text)


class FakeLoc:
    def __init__(self, els):
        self.els = els

    def count(self):
        return len(self.els)

    def nth(self, i):
        return self.els[i]


class FakePage:
    """Visible texts on the page; roles map a role to the texts that carry it."""

    def __init__(self, texts, roles=None, hidden=()):
        self.els = [FakeEl(self, t, t not in hidden) for t in texts]
        self.roles = roles or {}
        self.clicked = []

    def get_by_text(self, what, exact=False):
        if isinstance(what, re.Pattern):
            hit = [e for e in self.els if what.search(e.text)]
        elif exact:
            hit = [e for e in self.els if e.text == what]
        else:
            hit = [e for e in self.els if what.lower() in e.text.lower()]
        return FakeLoc(hit)

    def get_by_role(self, role, name=None, exact=False):
        return FakeLoc([e for e in self.els if e.text in self.roles.get(role, ()) and e.text == name])

    def wait_for_timeout(self, ms):
        pass

    def wait_for_load_state(self, *a, **k):
        pass


class MenuPathTests(unittest.TestCase):
    def test_path_from_instructions(self):
        self.assertEqual(
            pa._menu_path_from_instructions("เข้าเมนู Manifest > Sea Manifest > Inbound > Master Sea Cargo Manifest แล้วดูตาราง"),
            ["Manifest", "Sea Manifest", "Inbound", "Master Sea Cargo Manifest"])
        self.assertEqual(pa._menu_path_from_instructions("Open menu 'Reports' › 'Daily' then export"), ["Reports", "Daily"])
        self.assertEqual(pa._menu_path_from_instructions("ดูหน้าแรก\nA → B, ห้ามกดลบ"), ["A", "B"])

    def test_no_path(self):
        self.assertEqual(pa._menu_path_from_instructions(""), [])
        self.assertEqual(pa._menu_path_from_instructions("เปิดหน้า Home แล้วตรวจสอบ"), [])
        self.assertEqual(pa._menu_path_from_instructions("> Home"), [])          # one step only

    def test_follow_clicks_each_label(self):
        page = FakePage(["Manifest", "Sea Manifest", "Inbound (VSED)", "Inbound"])
        steps = []
        ok = pa._follow_menu_path(page, ["Manifest", "Sea Manifest", "Inbound"], lambda *a: steps.append(a))
        self.assertTrue(ok)
        self.assertEqual(page.clicked, ["Manifest", "Sea Manifest", "Inbound"])   # exact text wins
        self.assertEqual(len(steps), 3)

    def test_follow_falls_back_to_contains(self):
        page = FakePage(["Manifest", "Master Sea Cargo Manifest (Inbound)"])
        ok = pa._follow_menu_path(page, ["Manifest", "Master Sea Cargo Manifest"], lambda *a: None)
        self.assertTrue(ok)
        self.assertEqual(page.clicked[-1], "Master Sea Cargo Manifest (Inbound)")

    def test_follow_stops_on_missing_or_unsafe_label(self):
        steps = []
        page = FakePage(["Manifest"])
        self.assertFalse(pa._follow_menu_path(page, ["Manifest", "Nowhere"], lambda *a: steps.append(a)))
        self.assertEqual(steps[-1][-1], "FAILED")
        page = FakePage(["Manifest", "Delete all"])
        self.assertFalse(pa._follow_menu_path(page, ["Manifest", "Delete all"], lambda *a: None))
        self.assertEqual(page.clicked, ["Manifest"])
        self.assertFalse(pa._follow_menu_path(FakePage([]), [], lambda *a: None))

    def test_follow_skips_hidden_matches(self):
        page = FakePage(["Reports", "Reports"], hidden=())
        page.els[0].visible = False
        self.assertTrue(pa._follow_menu_path(page, ["Reports"], lambda *a: None))
        self.assertEqual(len(page.clicked), 1)


class ClickLabelTests(unittest.TestCase):
    def test_role_and_exact_text(self):
        page = FakePage(["Home", "Manifest"], roles={"menuitem": ["Manifest"]})
        self.assertTrue(td._click_label(page, "Manifest"))
        self.assertEqual(page.clicked, ["Manifest"])

    def test_document_names_differ_from_screen(self):
        page = FakePage(["Inbound (VSED)"])
        self.assertTrue(td._click_label(page, "Inbound"))                 # "Inbound" -> "Inbound (VSED)"
        page = FakePage(["Master Sea Cargo Manifest (Inbound)"])
        self.assertTrue(td._click_label(page, "Master Sea Cargo Manifest"))
        page = FakePage(["Manifest"])
        self.assertTrue(td._click_label(page, "E-manifest"))              # "E-manifest" -> "Manifest"
        page = FakePage(["Sea Manifest"])
        self.assertTrue(td._click_label(page, "Sea Manifest (Import)"))   # label with a note in brackets

    def test_not_found_or_hidden(self):
        self.assertFalse(td._click_label(FakePage(["Home"]), "Reports"))
        self.assertFalse(td._click_label(FakePage(["Reports"], hidden=("Reports",)), "Reports"))


if __name__ == "__main__":
    unittest.main()
