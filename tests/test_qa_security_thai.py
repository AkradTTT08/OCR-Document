"""Scan results are in Thai, whatever tool reported them. No AI or real database is used."""
import copy
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))
os.environ["SPECTRA_SKIP_STARTUP_DDL"] = "true"

import qa_security_agent as agent  # noqa: E402
import security_scanner_engine as eng  # noqa: E402
import security_thai as thai  # noqa: E402
import zap_scanner_engine as zap  # noqa: E402

OLD = {"id": "ZAP-001", "severity": "Info", "category": "OWASP ZAP • WASC-15", "cwe": "CWE-693", "owasp": "A05", "target": "u",
       "title": "Missing Anti-clickjacking Header", "description": "The response does not protect.", "remediation": "Modern Web browsers support it.",
       "evidence": "Method: GET | Param: x-frame-options | Evidence: a\r\nConfidence: x | Confidence: Medium"}
OTHER = {"id": "N-1", "severity": "Low", "category": "Nuclei • x", "cwe": "CWE-1", "owasp": "A05", "target": "u",
         "title": "Some Exposed Panel [CVE-2020-1]", "description": "A panel was found.", "remediation": "ปิดหน้า Panel นี้"}


def report(*findings):
    return eng._format_findings_to_markdown("u", "m", "s", 90, "A", dict.fromkeys(("Critical", "High", "Medium", "Low", "Info"), 0), list(findings))


class Thai(unittest.TestCase):
    def setUp(self):
        thai._ai_cache.clear()

    def in_thai(self, f):
        for k in thai.FIELDS:
            self.assertFalse(thai.is_english(f[k]), f[k])

    def test_every_fixed_text_is_thai(self):
        for name, texts in thai._ZAP.items():
            self.assertEqual((name, len(texts)), (name.lower(), 3))
            for t in texts:
                self.assertRegex(t, "[\u0e00-\u0e7f]{2}", name)

    def test_new_zap_scan(self):
        f, g = zap.convert_zap_alerts_to_findings([
            {"alert": "X-Content-Type-Options Header Missing", "risk": "Low", "url": "u", "description": "d is long", "solution": "s is long", "method": "GET", "confidence": "High"},
            {"alert": "nginx Version with Known Vulnerabilities", "risk": "Low", "url": "u", "description": "The server", "solution": "Upgrade"}], "u")
        self.in_thai(f)
        self.in_thai(g)
        self.assertIn("nginx", g["title"])
        self.assertEqual((f["title_en"], f["evidence"]), ("X-Content-Type-Options Header Missing", "เมธอด: GET | ความมั่นใจ: สูง"))
        self.assertEqual(zap.summarize_zap_alerts_for_llm([f])["alerts_summary"][0]["confidence"], "สูง")

    def test_old_result_and_its_report(self):
        scan = thai.thai_scan({"findings": [copy.deepcopy(OLD)], "report": report(OLD)})
        self.in_thai(scan["findings"][0])
        for text in ("Missing Anti", "does not protect", "browsers support", "Method:", "Confidence: Medium"):
            self.assertNotIn(text, scan["report"])
        again = copy.deepcopy(scan)
        self.assertEqual(thai.thai_scan(again), scan)

    def test_same_name_from_another_tool_is_not_replaced(self):
        f = {**OLD, "category": "Nuclei • x"}
        self.assertEqual(len(thai.use_fixed_thai([f])), 1)
        self.assertNotIn("title_en", f)

    def test_ai_translates_the_rest_once(self):
        def ai(batch):
            for t in batch:
                thai._ai_cache[t] = {"title": "พบหน้า Panel [CVE-2020-1]", "description": "พบหน้าจัดการ", "remediation": ""}
        with mock.patch.object(thai, "_ask_ai", side_effect=ai) as ask:
            for _ in range(2):
                scan = {"findings": [copy.deepcopy(OLD), copy.deepcopy(OTHER)], "report": report(OLD, OTHER)}
                thai.thai_scan(scan, ai=True)
        self.assertEqual(ask.call_count, 1)
        self.assertEqual(ask.call_args[0][0], [(OTHER["title"], OTHER["description"], "")])
        f = scan["findings"][1]
        self.assertEqual((f["title"], f["title_en"], f["remediation"]), ("พบหน้า Panel [CVE-2020-1]", OTHER["title"], OTHER["remediation"]))
        self.assertNotIn("Some Exposed", scan["report"])

    def test_failed_translation_keeps_the_scan(self):
        with mock.patch.object(thai, "_ask_ai", side_effect=RuntimeError("no key")):
            scan = thai.thai_scan({"findings": [copy.deepcopy(OLD), copy.deepcopy(OTHER)]}, ai=True)
        self.in_thai(scan["findings"][0])
        self.assertEqual(scan["findings"][1], OTHER)

    def test_thai_and_english_results_are_the_same_finding(self):
        new = thai.thai_scan({"findings": [copy.deepcopy(OLD)]})["findings"][0]
        self.assertEqual(agent._finding_fingerprint(new), agent._finding_fingerprint(OLD))


if __name__ == "__main__":
    unittest.main()
