import os
import sys
import unittest

BACKEND = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend")
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

from agent_failure_cause import classify, summarize  # noqa: E402


def failed(msg, step=None, notes=None, loc="p/a.spec.ts"):
    steps = [step] if step else []
    if step:
        step.setdefault("n", 5)
    return {"status": "failed", "notes": notes or [], "steps": steps,
            "error": {"message": msg, "step": step["n"] if step else None, "location": {"file": loc, "line": 9}}}


class FailureCauseTests(unittest.TestCase):
    def test_known_defect_is_the_system(self):
        c = classify(failed("Error: x", notes=[{"type": "fail", "text": "KNOWN DEFECT: ลบได้ทั้งที่มีตู้"}]))
        self.assertEqual((c["who"], c["explain"]), ("system", "ลบได้ทั้งที่มีตู้"))

    def test_unsourced_expected_result_waits_for_the_ba(self):
        c = classify(failed("Error: x", notes=[{"type": "fail", "text": "NEEDS CONFIRMATION: ไม่มีใน SRS"}]))
        self.assertEqual((c["who"], c["explain"]), ("spec", "ไม่มีใน SRS"))

    def test_named_check_with_wrong_value_is_the_system(self):
        t = failed("Error: ยอดรวมต้องเพิ่ม\n\nExpected: 3\nReceived: 2",
                   {"category": "expect", "status": "failed", "title": "ยอดรวมต้องเพิ่ม"})
        self.assertEqual(classify(t)["who"], "system")
        self.assertTrue(classify(t)["sure"])

    def test_code_errors_are_the_script(self):
        self.assertEqual(classify(failed("TypeError: x.map is not a function"))["who"], "script")
        self.assertEqual(classify(failed("Error: strict mode violation: locator resolved to 2 elements"))["who"], "script")

    def test_generic_not_found_points_at_the_script_but_unsure(self):
        c = classify(failed("Error: expect(locator).toBeVisible() failed\nLocator: #x\nError: element(s) not found",
                            {"category": "expect", "status": "failed", "title": 'Expect "toBeVisible"'}))
        self.assertEqual((c["who"], c["sure"]), ("script", False))

    def test_network_slowness_and_logout_are_the_environment(self):
        self.assertEqual(classify(failed("Error: page.goto: net::ERR_INTERNET_DISCONNECTED"))["who"], "environment")
        self.assertEqual(classify(failed("TimeoutError: page.waitForURL: Timeout 30000ms exceeded."))["who"], "environment")
        self.assertEqual(classify(failed("Error: navigated to https://x/login"))["who"], "environment")

    def test_skips_and_passes(self):
        self.assertIsNone(classify({"status": "passed"}))
        self.assertEqual(classify({"status": "not_ready", "reason": "ต้องมี RCN"})["who"], "data")
        self.assertEqual(classify({"status": "skipped", "reason": "BLOCKED: ไม่มีเอกสารที่ส่งแล้ว"})["who"], "data")
        self.assertEqual(summarize([failed("TypeError: a"), {"status": "passed"}]), {"script": 1})


if __name__ == "__main__":
    unittest.main()
