"""A scan that failed or checked only a part must never look like a pass. Sites are local; no AI or real database is used."""
import json
import os
import re
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))
os.environ["SPECTRA_SKIP_STARTUP_DDL"] = "true"

from flask import Flask  # noqa: E402

import api_collections_manager as apis  # noqa: E402
import devsecops_starter_stack as stack  # noqa: E402
import qa_security_agent as agent  # noqa: E402
import security_scanner_engine as eng  # noqa: E402
import zap_scanner_engine as zap  # noqa: E402
from routes import research_requirements as routes  # noqa: E402

GOOD = {"Strict-Transport-Security": "max-age=1", "Content-Security-Policy": "default-src 'self'", "X-Frame-Options": "DENY",
        "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Permissions-Policy": "camera=()"}
DOWN = "http://127.0.0.1:9"  # nothing listens here


class Site(BaseHTTPRequestHandler):
    """/<code>/... answers that code. /rbac lets only the admin in."""
    def do_GET(self):
        code = int((re.match(r"/(\d{3})", self.path) or [0, 200])[1])
        self.server.calls = getattr(self.server, "calls", []) + [(self.command, self.path)]
        if self.path.startswith("/json"):  # /json/open answers everyone, /json/closed only those with a token
            code = 401 if "closed" in self.path and not self.headers.get("Authorization") else 200
            self.send_response(code)
            for k, v in {**GOOD, "Content-Type": "application/json"}.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(b'{"orders": 1}' if code == 200 else b'{"error": "login"}')
            return
        if self.path == "/rbac":
            code = 200 if self.headers.get("Authorization") == "Bearer admin" else 403
        self.send_response(code)
        for k, v in GOOD.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(b"<html><title>t</title><body>hello</body></html>")

    do_POST = do_DELETE = do_GET

    def log_message(self, *a):
        pass


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Site)
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def incomplete(self, r, text=""):
        self.assertTrue(eng.incomplete_reasons(r), r.get("scan_meta"))
        self.assertIn(text, " ".join(eng.incomplete_reasons(r)))
        self.assertEqual((r["security_score"], r["grade"]), (None, "N/A"))
        report = r.get("report") or r.get("report_markdown")
        self.assertIn("ผลสแกนไม่ครบ", report)
        self.assertNotIn("/100", report)
        self.assertNotIn("เกณฑ์มาตรฐาน", report.split("## รายละเอียด")[0])
        if "exit_criteria" in r:
            self.assertEqual((r["exit_criteria"]["gate_status"], r["verdict"]["code"]), ("INCOMPLETE", "INCOMPLETE"))

    def complete(self, r):
        self.assertEqual(eng.incomplete_reasons(r), [])
        self.assertIsInstance(r["security_score"], int)


class ZapSeverity(Base):
    def test_risk_name_and_number(self):
        for alert, want in (({"risk": "High"}, "High"), ({"risk": "Medium"}, "Medium"), ({"risk": "Low"}, "Low"),
                            ({"risk": "Informational"}, "Info"), ({"riskcode": "3"}, "High"), ({"riskcode": 0}, "Info"),
                            ({"risk": "High", "cweid": "89"}, "Critical")):
            f = zap.convert_zap_alerts_to_findings([{"alert": "a", "url": "u", **alert}], "u")
            self.assertEqual(f[0]["severity"], want, alert)

    def test_unknown_risk_is_not_guessed(self):
        for alert in ({}, {"risk": "Extreme"}):
            with self.assertRaises(ValueError):
                zap.convert_zap_alerts_to_findings([{"alert": "a", **alert}], "u")


class ZapGrouping(Base):
    def findings(self, *alerts):
        return zap.convert_zap_alerts_to_findings([{"alert": "a", "risk": "Medium", **a} for a in alerts], "u")

    def test_one_setting_on_many_pages_counts_once(self):
        f = self.findings(*({"url": f"http://a.test/{i}", "method": "GET"} for i in range(5)))
        self.assertEqual((len(f), len(f[0]["affected_urls"])), (1, 5))
        self.assertIn("พบ 5 ตำแหน่ง", f[0]["evidence"])
        self.assertEqual(eng._compute_score_and_grade(f)[2]["Medium"], 1)
        self.assertEqual(zap.summarize_zap_alerts_for_llm(f)["alerts_summary"][0]["occurrences"], 5)

    def test_different_problems_stay_apart(self):
        a, b = {"url": "http://a.test/1"}, {"url": "http://a.test/2"}
        for extra in ({"risk": "High"}, {"attack": "x"}, {"pluginId": "10003"}):
            self.assertEqual(len(self.findings({**a, **extra}, {**b, **extra})), 2, extra)
        self.assertEqual(len(self.findings({**a, "param": "sid"}, {**a, "param": "lang"})), 2)
        self.assertEqual(len(self.findings(a, {**b, "risk": "High"})), 2)

    def test_same_attack_with_another_payload_counts_once(self):
        f = self.findings(*({"risk": "High", "url": f"http://a.test/s?q={i}", "param": "q", "attack": i} for i in "12"))
        self.assertEqual((len(f), f[0]["severity"]), (1, "High"))


class ZapJob(Base):
    def run_job(self, header="HTTP/1.1 200 OK", urls=("http://a.test/",), alerts=(), access_error=False, mode="zap_baseline", spider="1"):
        def api(path, params=None, timeout=0, **kw):
            if "accessUrl" in path:
                if access_error:
                    raise RuntimeError("cannot open")
                return {"accessUrl": [{"responseHeader": header}]}
            for key, out in (("spider/action/scan", {"scan": spider}), ("ascan/action/scan", {"scan": "2"}), ("/status/", {"status": "100"}),
                             ("recordsToScan", {"recordsToScan": "0"}), ("alerts", {"alerts": list(alerts)}), ("view/urls", {"urls": list(urls)})):
                if key in path:
                    return out
            return {}
        saved = {}
        with mock.patch.object(zap, "_zap_request", side_effect=api), mock.patch.object(zap, "_zap_poll_request", side_effect=api), \
                mock.patch.object(zap, "get_zap_status", return_value={"online": True, "version": "2"}), \
                mock.patch.object(zap, "get_zap_job_status", return_value=None), mock.patch.object(zap, "_save_job_state", side_effect=saved.update), \
                mock.patch.object(zap, "save_security_scan_record", return_value="s") as save:
            zap._execute_zap_job_worker("j", "http://a.test/", mode, ["OWASP Top 10 (2021)"], "OWASP Top 10 (2021)", "p", 5, None)
        self.saves = save.call_count
        return saved

    def test_good_scan(self):
        job = self.run_job(alerts=[{"alert": "SQLi", "risk": "High", "cweid": "89", "url": "http://a.test/"}])
        self.complete(job["result"])
        self.assertEqual(job["result"]["severity_counts"]["Critical"], 1)

    def test_site_down_fails_and_is_not_saved(self):
        job = self.run_job(access_error=True, urls=())
        self.assertEqual((job["status"], self.saves), ("failed", 0))
        self.assertNotIn("result", job)

    def test_partly_checked(self):
        for kw, text in (({"header": "HTTP/1.1 500 Error"}, "HTTP 500"), ({"header": ""}, "ไม่ได้"), ({"access_error": True}, "ไม่ได้"),
                         ({"spider": ""}, "Spider")):
            job = self.run_job(**kw)
            self.incomplete(job["result"], text)
            self.assertNotIn("/100", job["message"])


class WebAndApi(Base):
    def test_web(self):
        for path, text in (("/500", "HTTP 500"), ("/403", "HTTP 403"), ("/404", "HTTP 404")):
            self.incomplete(eng.scan_web_application(self.url + path, scan_profile="quick"), text)
        self.complete(eng.scan_web_application(self.url, scan_profile="quick"))

    def test_browser_that_does_not_open(self):
        with mock.patch.object(eng.PageBrowser, "open", return_value={"rendered": False}):
            self.incomplete(eng.scan_web_application(self.url, scan_profile="spa_headless", max_pages=1), "เบราว์เซอร์")

    def scan(self, base, *paths):
        eps = [{"method": "GET", "url": p} for p in paths]
        with mock.patch.object(apis, "get_project_all_endpoints", return_value=(True, eps)):
            return eng.scan_project_api_collection("p", base_url_override=base)

    def test_api_collection(self):
        self.incomplete(self.scan("", "/a"), "Base URL")
        self.incomplete(self.scan(DOWN, "/a", "/b"), "2 จาก 2")
        self.incomplete(self.scan(self.url, "/a", DOWN + "/b"), "1 จาก 2")
        self.incomplete(self.scan(self.url, "/404/a"), "404")
        self.incomplete(self.scan(self.url, *[f"/{i}" for i in range(31)]), "30 จาก 31")
        self.complete(self.scan(self.url, "/a"))


    def collection(self, *eps, **kw):
        self.server.calls = []
        with mock.patch.object(apis, "get_project_all_endpoints", return_value=(True, [{"method": m, "url": u, "base_url": self.url} for m, u in eps])):
            return eng.scan_project_api_collection("p", **kw)

    def test_api_that_changes_data_is_called_only_when_asked(self):
        eps = (("DELETE", "/a/1"), ("post", "/a"), ("GET", "/a"))
        self.incomplete(self.collection(*eps), "2 Endpoint ที่แก้หรือลบ")
        self.assertEqual(self.server.calls, [("GET", "/a")])
        self.complete(self.collection(*eps, allow_write=True))
        self.assertEqual([m for m, _ in self.server.calls], ["GET", "DELETE", "POST"])
        with mock.patch.object(zap, "detect_production_target", return_value={"is_likely_production": True}):
            self.incomplete(self.collection(*eps, allow_write=True), "Production")
        self.assertEqual(self.server.calls, [("GET", "/a")])

    def test_api_login(self):
        token = {"type": "bearer", "token": "t"}
        r = self.collection(("GET", "/json/open"), ("GET", "/json/closed"), auth_config=token)
        self.assertEqual([(f["cwe"], "/json/open" in f["target"]) for f in r["findings"]], [("CWE-306", True)])
        self.complete(r)
        r = self.collection(("GET", "/json/open"))
        self.assertEqual([f["severity"] for f in r["findings"]], ["Info"])
        self.complete(r)
        self.incomplete(self.collection(("GET", "/json/closed")), "401/403")


class SourceCode(Base):
    def scan(self, code):
        return eng.scan_source_code_sast(code, use_ai=False)

    def test_line_numbers_are_those_of_the_file(self):
        code = "import x\n\nx = 1\ny = eval(x)\n"
        r = self.scan(f"--- FILE: a.py ---\n{code}\n\n--- FILE: b.py ---\n{code}")
        self.assertEqual([f["target"] for f in r["findings"]], ["a.py (บรรทัดที่ 4)", "b.py (บรรทัดที่ 4)"])
        self.assertTrue(all("4: y = eval(x)" in f["code_snippet"] and "FILE" not in f["code_snippet"] for f in r["findings"]))
        self.assertIn("บรรทัดที่ 4", self.scan(code)["findings"][0]["target"])

    def test_rules(self):
        for code, cwes in ((r"""q = f"SELECT * FROM users WHERE name = '{name}'" """, ["CWE-89"]), ("const q = `DELETE FROM t WHERE id=${id}`", ["CWE-89"]),
                           ("""q = "SELECT * FROM t WHERE id=" + uid""", ["CWE-89"]), ("""cur.execute(f"SELECT * FROM {t}")""", ["CWE-89"]),
                           ("""cur.execute("SELECT * FROM t WHERE id = %s", (uid,))""", []), ("""msg = f"select one from {names}" """, []),
                           ("yaml.load(f.read(), Loader=yaml.SafeLoader)", []), ("yaml.load(f)", ["CWE-502"]), ("shell_exec($cmd);", ["CWE-78"])):
            self.assertEqual([f["cwe"] for f in self.scan(code)["findings"]], cwes, code)

    def test_every_rule_can_be_reached(self):
        for r in eng.SAST_RULES:
            self.assertTrue(r["needles"] and all(n == n.lower() for n in r["needles"]), r["title"])

    def test_text_that_is_not_code(self):
        self.incomplete(self.scan("สวัสดีครับ วันนี้อากาศดี"), "ไม่เหมือน Source Code")
        for code in ("def add(a, b):\n    return a + b", "<p>hi</p>", "key: value", "SELECT 1"):
            self.complete(self.scan(code))

    def test_a_secret_is_masked(self):
        key = "AKIA" + "Q" * 16
        self.assertNotIn(key, json.dumps(self.scan(f"k = {key}")))


class Agent(Base):
    def test_auth_matrix_without_a_user(self):
        self.incomplete(agent.run_auth_matrix_test([{"path": "/rbac"}], {"guest": ""}, base_url=self.url), "Token")

    def test_zap_in_docker_reaches_this_machine(self):
        def only_inside(p, q, **kw):
            if "host.docker.internal" not in q["url"]:
                raise OSError("refused")
        with mock.patch.object(zap, "_zap_request", side_effect=only_inside):
            self.assertEqual(zap.zap_reachable_url("http://localhost:5000/a?b=1"), "http://host.docker.internal:5000/a?b=1")
            self.assertEqual(zap.zap_reachable_url("https://uat.example.com/"), "https://uat.example.com/")
        with mock.patch.object(zap, "_zap_request", return_value={}):
            self.assertEqual(zap.zap_reachable_url("http://localhost:5000/"), "http://localhost:5000/")
        self.assertEqual(zap.with_original_host([{"url": "http://host.docker.internal:5000/a"}], "http://host.docker.internal:5000/", "http://localhost:5000/"),
                         [{"url": "http://localhost:5000/a"}])

    def matrix(self, base, path="/rbac", admin="admin", **kw):
        return agent.run_auth_matrix_test([{"method": "GET", "path": path, "allowed_roles": ["admin"]}], {"admin": admin, "guest": ""}, base_url=base, **kw)

    def test_auth_matrix(self):
        self.incomplete(self.matrix(DOWN), "เชื่อมต่อ")
        self.incomplete(self.matrix(self.url, "/500"), "ยืนยันสิทธิ์")
        self.incomplete(self.matrix(self.url, "/404"), "ยืนยันสิทธิ์")
        self.incomplete(self.matrix(self.url, admin="expired"), "ยืนยันสิทธิ์")
        good = self.matrix(self.url)
        self.complete(good)
        self.assertEqual(good["exit_criteria"]["gate_status"], "PASS")

    def test_a_real_blocker_still_fails(self):
        r = agent.run_auth_matrix_test([{"path": "/open", "allowed_roles": ["admin"]}, {"path": "/500", "allowed_roles": ["admin"]}],
                                       {"admin": "admin", "guest": ""}, base_url=self.url)
        self.assertEqual((r["exit_criteria"]["gate_status"], r["verdict"]["code"], r["security_score"]), ("FAIL_BLOCKER", "FAIL_CRITICAL", None))

    def traffic(self, online=True, messages=(), error=None, path=""):
        def api(p, *a, **kw):
            if error:
                raise error
            return {"alerts": []} if "alerts" in p else {"messages": list(messages)}
        with mock.patch.object(agent, "zap_reachable_url", side_effect=lambda u: u), mock.patch.object(agent, "get_zap_status", return_value={"online": online}), mock.patch.object(agent, "_zap_request", side_effect=api):
            return agent.inspect_zap_traffic(self.url + path)

    def test_zap_traffic(self):
        ok = {"responseHeader": "HTTP/1.1 200 OK", "responseBody": "", "requestHeader": "GET / HTTP/1.1"}
        self.complete(self.traffic(messages=[ok]))
        self.incomplete(self.traffic(), "Traffic")
        self.incomplete(self.traffic(messages=[{**ok, "responseHeader": "HTTP/1.1 500 Error"}]), "เปิดสำเร็จ")
        self.incomplete(self.traffic(error=RuntimeError("down")), "ไม่สำเร็จ")
        self.incomplete(self.traffic(online=False), "ออฟไลน์")
        self.incomplete(self.traffic(online=False, path="/500"), "HTTP 500")

    def test_spec_without_anything_to_check(self):
        self.incomplete(agent.audit_spec_for_security("สวัสดี ทดสอบเอกสารทั่วไป", use_ai=False), "Endpoint")
        self.complete(agent.audit_spec_for_security("GET /api/admin/users returns password", use_ai=False))


class Tools(Base):
    def run_tool(self, fn, code=0, out="", report=None, error=None, installed=True):
        def run(cmd, **kw):
            if error:
                raise error
            if report is not None and "--report-path" in cmd:
                with open(cmd[cmd.index("--report-path") + 1], "w", encoding="utf-8") as f:
                    f.write(report)
            return subprocess.CompletedProcess(cmd, code, out, "FTL broken")
        with mock.patch.object(stack.shutil, "which", return_value="tool" if installed else None), mock.patch.object(stack.subprocess, "run", side_effect=run):
            return fn()

    def test_nuclei(self):
        def scan(url=self.url):
            return stack.run_nuclei_scan(url)
        hit = json.dumps({"template-id": "t", "info": {"severity": "low", "name": "n"}})
        self.complete(self.run_tool(scan))
        self.incomplete(self.run_tool(scan, error=subprocess.TimeoutExpired("n", 90)), "หมดเวลา")
        self.incomplete(self.run_tool(scan, code=1, out=hit), "exit code 1")
        with self.assertRaisesRegex(RuntimeError, "ไม่สำเร็จ"):
            self.run_tool(scan, code=1)
        with self.assertRaisesRegex(RuntimeError, "เชื่อมต่อ"):
            self.run_tool(lambda: scan(DOWN))

    def test_nuclei_does_not_wait_for_input(self):
        done = subprocess.CompletedProcess([], 0, "", "")
        with mock.patch.object(stack.shutil, "which", return_value="tool"), mock.patch.object(stack.subprocess, "run", return_value=done) as run:
            stack.run_nuclei_scan(self.url)
        self.assertEqual(run.call_args.kwargs.get("stdin"), subprocess.DEVNULL)

    def test_trivy(self):
        def scan():
            return stack.run_trivy_scan("python:3.11-slim", scan_type="image")
        self.complete(self.run_tool(scan, out='{"Results": []}'))
        for kw in ({"code": 1}, {"code": 0, "out": ""}, {"installed": False}):
            with self.assertRaises(RuntimeError):
                self.run_tool(scan, **kw)
        docs = os.path.join(os.path.dirname(os.path.abspath(__file__)))
        self.incomplete(self.run_tool(lambda: stack.run_trivy_scan(docs), installed=False), "Trivy")

    def test_gitleaks(self):
        def scan():
            return stack.run_gitleaks_scan("x = 1")
        self.complete(self.run_tool(scan, report="[]"))
        found = self.run_tool(scan, code=1, report='[{"RuleID": "aws-key"}]')
        self.assertEqual(found["severity_counts"]["Critical"], 1)
        for kw in ({"code": 1}, {"code": 126, "report": "[]"}):
            with self.assertRaises(RuntimeError):
                self.run_tool(scan, **kw)
        self.incomplete(self.run_tool(scan, installed=False), "Gitleaks")

    def test_version_is_read_past_a_warning(self):
        out = "[\x1b[31mERR\x1b[0m] GOOGLE_API_KEY env variable exists\n[INF] Nuclei Engine Version: v3.3.7\n"
        done = subprocess.CompletedProcess([], 0, "", out)
        with mock.patch.object(stack.shutil, "which", return_value="tool"), mock.patch.object(stack.subprocess, "run", return_value=done):
            self.assertEqual(stack._probe_cli_version("nuclei", ["-version"])["version"], "v3.3.7")

    def test_status_does_not_call_a_missing_tool_ready(self):
        with mock.patch.object(stack.shutil, "which", return_value=None), mock.patch.object(stack, "get_zap_status", return_value={}):
            self.assertEqual({t["ready"] for t in stack.get_starter_stack_status()["tools"].values()}, {False})


class Github(Base):
    def fetch(self, files):
        def clone(cmd, **kw):
            for name, text in files.items():
                with open(os.path.join(cmd[-1], name), "wb") as f:
                    f.write(text if isinstance(text, bytes) else text.encode())
            return subprocess.CompletedProcess(cmd, 0, "", "")
        with mock.patch("subprocess.run", side_effect=clone):
            return routes._fetch_github_code("https://github.com/x/y")

    def test_what_is_not_read_is_reported(self):
        code, why = self.fetch({"a.py": "x = 1", ".env": "SECRET=abc", "c.yml": "k: v", "D.svelte": "<p/>", "package-lock.json": "LOCK"})
        self.assertEqual(why, [])
        for part in ("SECRET=abc", "k: v", "<p/>"):
            self.assertIn(part, code)
        self.assertNotIn("LOCK", code)
        with mock.patch.object(routes, "GITHUB_MAX_CHARS", 100):
            code, why = self.fetch({"a.json": "z" * 90, "b.py": "y" * 101, "c.py": b"\xff\xfe\xff", "d.py": "small" * 4, "e.py": "small" * 4})
        self.assertEqual(code.count("small" * 4), 1)  # code first, and a copy only once
        self.assertNotIn("zz", code)
        self.assertEqual(why, ["Repository ใหญ่เกินไป ยังไม่ได้ตรวจ 2 ไฟล์", "อ่านไม่ได้ 1 ไฟล์"])


class Outputs(Base):
    def done(self, reasons=(), findings=(), **meta):
        counts = eng._compute_score_and_grade(list(findings))[2]
        return eng.finish_scan({"target": "t", "scan_mode": "web_url", "security_score": 100, "grade": "A", "vulnerabilities_found": 0,
                                "severity_counts": counts, "findings": list(findings), "scan_meta": meta, "report": "# r\n- **100/100 (Grade A)**"}, list(reasons))

    def test_old_results(self):
        for meta in ({"timed_out": True}, {"engine": "owasp_zap"}, {"engine": "owasp_zap", "timed_out": True}):
            self.assertIsNone(self.done(**meta)["security_score"], meta)
        for meta in ({}, {"timed_out": False}, {"engine": "owasp_zap", eng.ZAP_RISK_READ: True}):
            self.assertEqual(self.done(**meta)["security_score"], 100, meta)

    def test_exports(self):
        bad = self.done(["เว็บล่ม"])
        page = eng.generate_security_html_report(bad)
        self.assertIn("เว็บล่ม", page)
        self.assertNotIn("ผ่านการตรวจสอบ 100%", page)
        self.assertNotIn("/100 (Grade", page)
        self.assertIn("ผ่านการตรวจสอบ 100%", eng.generate_security_html_report(self.done()))
        import io
        import openpyxl
        sheet = openpyxl.load_workbook(io.BytesIO(eng.generate_security_excel_bytes(bad))).worksheets[0]
        text = " ".join(str(c.value) for row in sheet.iter_rows() for c in row if c.value)
        self.assertIn("INCOMPLETE", text)
        self.assertNotIn("100 / 100", text)
        self.assertFalse(stack.convert_findings_to_sarif(bad)["runs"][0]["invocations"][0]["executionSuccessful"])
        self.assertTrue(stack.convert_findings_to_sarif(self.done())["runs"][0]["invocations"][0]["executionSuccessful"])

    def test_unified_report(self):
        rec = {**self.done(["x"]), "target_label": "t"}
        with mock.patch.object(stack, "get_security_scan_history", return_value=[rec]):
            r = stack.build_unified_starter_stack_report("p")
        self.assertEqual((r["overall_security_score"], r["certificate_eligible"], len(r["incomplete_scans"])), (None, False, 1))

    def client(self, path, body):
        app = Flask(__name__)
        with app.test_request_context(json=body), mock.patch.object(routes, "_zap_traffic_error", return_value=None):
            r = getattr(routes, path)()
        return (r[0], r[1]) if isinstance(r, tuple) else (r, r.status_code)

    def test_certificate_does_not_claim_the_standards_are_met(self):
        html = eng.build_security_certificate_html(self.done() | {"standards": list(eng.AVAILABLE_SECURITY_STANDARDS)})
        self.assertIn("มาตรฐานที่ใช้อ้างอิงในการสแกน", html)
        for claim in ("Verified Standards", "ผ่านการรับรอง", "ผ่านเกณฑ์ 100%"):
            self.assertNotIn(claim, html)

    def test_certificate_is_refused(self):
        with mock.patch.object(eng, "generate_security_certificate_pdf_bytes", return_value=b"%PDF") as pdf:
            r, status = self.client("api_qa_security_export_certificate", self.done(["เว็บล่ม"]))
            self.assertEqual(status, 400)
            self.assertIn("เว็บล่ม", r.get_json()["error"])
            pdf.assert_not_called()
            self.assertEqual(self.client("api_qa_security_export_certificate", self.done())[1], 200)

    def test_ci_gate_fails_closed(self):
        for scan, want in ((self.done(["x"]), (1, "INCOMPLETE", None)), (self.done(), (0, "PASS", 100))):
            with mock.patch.object(agent, "inspect_zap_traffic", return_value=scan):
                d = self.client("api_qa_security_ci_gate", {"target_url": "https://a.test"})[0].get_json()
            self.assertEqual((d["exit_code"], d["gate_status"], d["security_score"]), want)


if __name__ == "__main__":
    unittest.main()
