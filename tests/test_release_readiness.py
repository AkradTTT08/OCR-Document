"""Release Readiness, scan diff and /api/platform permissions. No scan, AI or real database is used."""
import os
import sys
import unittest
from datetime import datetime
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))
os.environ["SPECTRA_SKIP_STARTUP_DDL"] = "true"

from flask import Flask  # noqa: E402

import api_collections_manager as apis  # noqa: E402
import platform_intelligence as pi  # noqa: E402
import qa_security_agent as agent  # noqa: E402
import security_scanner_engine as scanner  # noqa: E402
from core import auth, job_queue  # noqa: E402
from routes import platform_intelligence as routes  # noqa: E402

A = "11111111-1111-4111-8111-111111111111"
B = "22222222-2222-4222-8222-222222222222"
PROJECTS = {A: "PA", B: "PB"}
CRIT = {"id": "f1", "severity": "Critical", "title": "SQL Injection", "target": "https://a.test/login", "evidence": "SECRET-EVIDENCE"}
HIGH = {"id": "f2", "severity": "High", "title": "Missing CSP", "target": "https://a.test"}
LOW = {"id": "f3", "severity": "Low", "title": "Server banner", "target": "https://a.test"}


def user(name, projects, role="user"):
    return {"user_id": name, "user": name, "role": role, "allowed_menus": ["qa_consult"], "allowed_projects": projects}


UA, UCODE, UALL, UNONE = user("ua", [A]), user("uc", ["pa"]), user("ux", ["all"]), user("un", [])
ADMIN = user("root", [], role="admin")


def scan(sid, findings, score=90, mode="web_url", target="https://a.test/", engine=None, profile="quick", vulns=None, timed_out=False, std="OWASP Top 10 (2021)", zap_risk_read=True):
    """A row of qa_security_scans, as the real query returns it."""
    meta = {"engine": engine, "profile": profile, "timed_out": timed_out, scanner.ZAP_RISK_READ: zap_risk_read}
    return (sid, A, mode, target, std, score, "A", len(findings) if vulns is None else vulns, {}, {"scan_meta": meta},
            findings, "", datetime(2026, 12, 1))


class DB:
    def __init__(self):
        self.scans, self.broken = [], ()
        self.reqs = [(A, "REQ-001", "SQL injection check", "", [])]

    def __call__(self):
        return self
    cursor = __call__

    def execute(self, sql, params=()):
        sql = " ".join(sql.split())
        if any(b in sql for b in self.broken):
            raise RuntimeError("database is down")
        self.rows = []
        if sql.startswith("SELECT project_id, project_code FROM projects"):
            self.rows = [(i, c) for i, c in PROJECTS.items() if params[0].lower() in (i, c.lower())]
        elif sql.startswith("SELECT id, scan_mode, target_label, standard"):
            assert "WHERE project_id = %s" in sql
            self.rows = [(s[0], s[2], s[3], s[4], s[5], s[6], s[7], s[9]["scan_meta"], s[10], s[12]) for s in self.scans if params[0] == A]
        elif "FROM qa_security_scans WHERE project_id" in sql:
            self.rows = self.scans[:params[1]] if params[0] == A else []
        elif "FROM qa_security_scans" in sql:
            raise AssertionError("read the scans of every project")
        elif sql.startswith("SELECT COUNT(*)"):
            self.rows = [(5,)]
        elif sql.startswith("SELECT req_id, req_code, title, description, api_endpoints FROM structured_requirements"):
            self.rows = self.reqs if params[0] == A else []

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def fetchall(self):
        return self.rows

    def close(self): pass
    commit = rollback = close


class Base(unittest.TestCase):
    def setUp(self):
        self.db = DB()
        self.start(mock.patch("db_ingestion.get_db_connection", self.db))
        self.start(mock.patch.object(scanner, "init_security_scans_table"))
        self.apis = self.start(mock.patch.object(apis, "get_project_api_collections", return_value=(True, [])))

    def start(self, p):
        m = p.start()
        self.addCleanup(p.stop)
        return m


class Readiness(Base):
    def decide(self, *scans):
        self.db.scans = list(scans)
        self.r = pi.compute_release_readiness(A)
        return self.r["decision"]

    def test_real_findings_decide(self):
        self.assertEqual(self.decide(scan("s", [CRIT])), "NO_GO")
        self.assertEqual(self.r["pillars"]["security"]["blockers"], 1)
        self.assertEqual(self.decide(scan("s", [HIGH])), "CONDITIONAL_GO")
        self.assertEqual(self.decide(scan("s", [LOW], score=55)), "NO_GO")
        self.assertEqual(self.decide(scan("s", [LOW])), "GO")
        self.assertEqual(self.decide(scan("s", [])), "GO")

    def test_credential_stuffing_is_not_a_leaked_credential(self):
        for text, severity, want in (("Brute-force, Credential Stuffing or DoS", "Medium", "CONDITIONAL_GO"),
                                     ("credential-stuffing", "Low", "GO"),
                                     ("Credential Stuffing with a leaked credential", "Medium", "NO_GO"),
                                     ("Credential found in the page", "Low", "NO_GO"),
                                     ("Credential Stuffing", "Critical", "NO_GO")):
            self.assertEqual(self.decide(scan("s", [{**LOW, "severity": severity, "description": text}])), want, text)

    def test_evidence_is_not_sent(self):
        self.decide(scan("s", [CRIT]))
        self.assertEqual(self.r["top_findings"][0]["title"], "SQL Injection")
        self.assertNotIn("SECRET-EVIDENCE", str(self.r))

    def test_no_security_evidence_is_no_go(self):
        self.assertEqual(self.decide(), "NO_GO")
        self.assertIsNone(self.r["readiness_score"])
        self.assertIn("ยังไม่พบประวัติ", self.r["reasons"][0])
        for bad in (scan("s", [LOW], score=None), scan("s", [], vulns=3)):
            self.assertEqual(self.decide(bad), "NO_GO")
            self.assertIn("อ่านผลสแกน", self.r["reasons"][0])
        self.db.broken = ("qa_security_scans",)
        self.assertEqual(self.decide(scan("s", [])), "NO_GO")
        self.assertIn("อ่านผลสแกน", self.r["reasons"][0])

    def test_gate_failure_is_no_go(self):
        with mock.patch.object(agent, "evaluate_exit_criteria", side_effect=RuntimeError):
            self.assertEqual(self.decide(scan("s", [])), "NO_GO")

    def test_unfinished_scan_is_not_go(self):
        done, other = scan("d", []), "https://b.test"
        old_zap = {"engine": "owasp_zap", "zap_risk_read": False}
        for kw in ({"timed_out": True}, old_zap):
            # Alone it proves nothing; next to a complete scan the evidence is only partial
            self.assertEqual(self.decide(scan("s", [], **kw)), "NO_GO")
            self.assertIsNone(self.r["readiness_score"])
            self.assertIn("เสร็จสมบูรณ์", self.r["reasons"][0])
            self.assertEqual(self.decide(scan("s", [], target=other, **kw), done), "CONDITIONAL_GO")
            self.assertEqual(self.r["readiness_score"], 90)
            self.assertIn(other, self.r["reasons"][0])
        self.assertEqual(self.decide(scan("s", [CRIT], timed_out=True)), "NO_GO")
        self.assertIn("Blocker", self.r["decision_label"])
        # A new ZAP scan replaces one whose severities were lost
        zap = {"engine": "owasp_zap", "profile": "zap_active"}
        self.assertEqual(self.decide(scan("n", [], **zap), scan("o", [], **{**zap, **old_zap})), "GO")

    def test_every_target_counts(self):
        good, other = scan("n", [LOW], score=98), "http://b.test:5019/SignIn"
        self.assertEqual(self.decide(good, scan("o", [CRIT], target=other, score=70)), "NO_GO")
        self.assertIn(other, self.r["reasons"][0])
        self.assertNotIn("a.test", self.r["reasons"][0])
        self.assertEqual(self.decide(good, scan("o", [HIGH], target=other, score=72)), "CONDITIONAL_GO")
        self.assertEqual((self.r["pillars"]["security"]["score"], len(self.r["pillars"]["security"]["scans"])), (72, 2))
        self.assertEqual(self.decide(good, scan("o", [], target=other, score=50)), "NO_GO")
        self.assertEqual(self.decide(good, scan("o", [], target=other)), "GO")
        self.assertEqual(self.decide(good, scan("o", [], target=other, score=None)), "NO_GO")
        self.assertIsNone(self.r["pillars"]["security"]["blockers"])

    def test_which_scan_replaces_an_older_one(self):
        def kept(new, old):
            self.decide(scan("n", [], **new), scan("o", [CRIT], **old))
            return bool(self.r["pillars"]["security"]["blockers"])
        full, wide = {"profile": "full_web"}, "OWASP Top 10 (2021), OWASP API Security Top 10 (2023)"
        for new, old in (({}, {}), ({}, {"target": "HTTPS://A.test"}), (full, {}), ({"profile": "spa_headless"}, full),
                         ({"engine": "owasp_zap", "profile": "zap_active"}, {"engine": "owasp_zap", "profile": "zap_baseline"}),
                         ({"std": wide}, {}), ({"timed_out": True}, {"timed_out": True})):
            self.assertFalse(kept(new, old), (new, old))
        for new, old in (({}, full), ({"engine": "owasp_zap", "profile": "zap_active"}, full), ({"mode": "ai_agent"}, {}),
                         ({}, {"std": wide}), ({"timed_out": True}, {}), ({}, {"target": "https://a.test/other"})):
            self.assertTrue(kept(new, old), (new, old))
        # The unfinished scan is still reported next to the older result
        self.assertEqual(self.decide(scan("n", [], timed_out=True), scan("o", [])), "CONDITIONAL_GO")
        self.assertEqual(self.decide(scan("n", []), scan("o", [], timed_out=True)), "GO")

    def test_same_finding_of_two_scans_counts_once(self):
        self.decide(scan("n", [LOW, HIGH]), scan("o", [HIGH, CRIT], mode="ai_agent"))
        sec = self.r["pillars"]["security"]
        self.assertEqual((sec["blockers"], sec["warnings"], sec["total_findings"]), (1, 1, 3))
        self.assertEqual([f["severity"] for f in self.r["top_findings"]], ["Critical", "High", "Low"])

    def test_other_unreadable_signals_are_not_go(self):
        for table in ("structured_requirements", "qa_transactions"):
            self.db.broken = (table,)
            self.assertEqual(self.decide(scan("s", [])), "CONDITIONAL_GO")
        self.db.broken = ()
        self.apis.return_value = (False, "down")
        self.assertEqual(self.decide(scan("s", [])), "CONDITIONAL_GO")
        self.assertIsNone(self.r["pillars"]["api_coverage"]["endpoints"])
        self.db.broken = ("structured_requirements",)
        self.assertEqual(self.decide(scan("s", [CRIT])), "NO_GO")

    def test_blank_project_does_not_read_every_project(self):
        self.assertEqual(pi.compute_release_readiness(" ")["decision"], "NO_GO")
        self.assertEqual(pi.build_traceability_matrix("")["total_security_findings"], 0)

    def test_signoff_page(self):
        self.decide()
        page = pi.generate_release_signoff_html(self.r)
        self.assertIn("NO_GO", page)
        self.assertIn("N/A/100", page)
        self.assertNotIn("None", page)

    def test_traceability(self):
        self.db.scans = [scan("s2", [CRIT, LOW]), scan("s1", [CRIT])]
        t = pi.build_traceability_matrix(A)
        self.assertEqual(t["total_security_findings"], 2)
        self.assertEqual(t["matrix"][0]["linked_security_findings"], ["[Critical] SQL Injection"])
        self.assertEqual((t["matrix"][0]["req_id"], t["matrix"][0]["coverage_status"]), ("REQ-001", "NEEDS_LINKING"))

    def test_traceability_endpoints(self):
        self.db.reqs = [(A, "R1", "Checkout", "", ["POST /api/pay/{id} (implied)", "Zoho API"]), (A, "R2", "Order history", "", []),
                        (A, "R3", "System web page", "", ["GET /api/pay/{id}"]), (B, None, "Unrelated", "", None)]
        ep = lambda m, u: {"method": m, "url": u}  # noqa: E731
        dup = ep("POST", "https://a.test/api/pay/15?x=1")
        self.apis.return_value = (True, [{"name": "c", "endpoints": [dup, dup, ep("GET", "/api/v1/orders"), ep("GET", "https://a.test/api/health")]}])
        t = pi.build_traceability_matrix(A)
        rows = {r["req_id"]: r for r in t["matrix"]}
        self.assertEqual((t["total_requirements"], t["total_endpoints"], t["unreadable"]), (4, 3, []))
        self.assertEqual(rows["R1"]["linked_endpoints"], ["POST https://a.test/api/pay/15?x=1"])
        self.assertEqual(rows["R2"]["linked_endpoints"], ["GET /api/v1/orders"])
        self.assertEqual((rows["R3"]["coverage_status"], rows["R3"]["declared_endpoints"]), ("NEEDS_LINKING", ["GET /api/pay/{id}"]))
        self.assertEqual(rows["REQ-22222222"]["coverage_status"], "NEEDS_LINKING")

    def test_traceability_does_not_hide_a_failure(self):
        self.db.broken = ("qa_security_scans",)
        self.apis.return_value = (False, "down")
        self.assertEqual(pi.build_traceability_matrix(A)["unreadable"], ["API Collections", "Security Findings"])
        self.db.broken = ("structured_requirements",)
        with self.assertRaises(RuntimeError):
            pi.build_traceability_matrix(A)


class Diff(Base):
    def diff(self, sid, *scans, findings=(HIGH, LOW), target="https://a.test"):
        self.db.scans = list(scans)
        d = agent.compute_security_scan_diff(A, target, list(findings), current_scan_id=sid)
        return d["has_baseline"], d["new_ids"], d["open_ids"], [f["id"] for f in d["fixed_findings"]]

    def test_new_open_fixed_against_the_previous_scan(self):
        now, old, older = scan("now", [HIGH, LOW]), scan("old", [CRIT, LOW]), scan("older", [])
        want = (True, ["f2"], ["f3"], ["f1"])
        self.assertEqual(self.diff("now", now, old, older), want)
        # A scan that could not be saved has no id: the newest saved one is the previous
        self.assertEqual(self.diff("", old, older), want)
        # A newer scan saved meanwhile is not the previous one
        self.assertEqual(self.diff("now", scan("newer", []), now, old), want)

    def test_incomplete_scans_prove_no_fix(self):
        now, old, older = scan("now", [LOW]), scan("old", [], timed_out=True), scan("older", [CRIT, LOW])
        self.assertEqual(self.diff("now", now, old, older, findings=[LOW]), (True, [], ["f3"], ["f1"]))
        self.assertEqual(self.diff("now", scan("now", [LOW], timed_out=True), older, findings=[LOW]), (True, [], ["f3"], []))

    def test_never_with_itself(self):
        now = scan("now", [HIGH, LOW])
        none = (False, ["f2", "f3"], [], [])
        self.assertEqual(self.diff("now", now), none)
        self.assertEqual(self.diff("unknown", now), none)

    def test_only_a_comparable_scan(self):
        now = scan("now", [HIGH, LOW])
        for other in (scan("o", [CRIT], target="https://a.test/other"), scan("o", [CRIT], mode="ai_agent"),
                      scan("o", [CRIT], engine="owasp_zap"), scan("o", [CRIT], profile="full_web"), scan("o", [CRIT], std="OWASP ASVS 4.0.3")):
            self.assertFalse(self.diff("now", now, other)[0])
            self.assertEqual(self.diff("now", now, other, scan("old", [CRIT, LOW])), (True, ["f2"], ["f3"], ["f1"]))


class Access(Base):
    def setUp(self):
        super().setUp()
        app = Flask("t")
        app.before_request(auth.enforce_global_api_auth)
        app.register_blueprint(routes.bp)
        self.app, self.http = app, app.test_client()
        self.db.scans = [scan("s", [CRIT])]
        self.start(mock.patch.object(pi, "record_ai_feedback", side_effect=lambda **kw: kw))
        self.sync = self.start(mock.patch.object(pi, "sync_issue_to_tracker", return_value={"success": True}))
        self.stats = self.start(mock.patch.object(pi, "get_ai_observability_stats", side_effect=lambda pid: {"project_id": pid}))
        jobs = {j: {"job_id": j, "project_id": p, "created_by": by, "status": "completed", "progress": 100, "updated_at": "",
                    "title": j, "result": "R"} for j, p, by in (("ja", A, "x"), ("jcode", "PA", "x"), ("jb", B, "ua"), ("mine", "", "UA"), ("none", "", ""))}
        self.start(mock.patch.dict(job_queue._JOBS, jobs, clear=True))

    def call(self, who, method, path, **kw):
        with mock.patch.object(auth, "resolve_request_auth", return_value=who), \
                mock.patch.object(routes, "resolve_request_auth", return_value=who), \
                mock.patch("core.project_access.resolve_request_auth", return_value=who):
            return self.http.open("/api/platform/" + path, method=method, **kw)

    PROJECT_ROUTES = (("GET", "release-readiness/{}"), ("GET", "release-readiness/{}/signoff-html"),
                      ("GET", "traceability/{}"), ("POST", "traceability/{}/impact"))

    def test_every_route_needs_a_login(self):
        seen = 0
        for rule in self.app.url_map.iter_rules():
            if rule.rule.startswith("/api/platform/"):
                path = rule.rule[len("/api/platform/"):].replace("<project_id>", A).replace("<job_id>", "ja")
                for method in rule.methods - {"HEAD", "OPTIONS"}:
                    seen += 1
                    self.assertEqual(self.call(None, method, path, json={}).status_code, 401, path)
                    with mock.patch.dict(os.environ, {"SPECTRA_ENFORCE_API_AUTH": "false"}):
                        self.assertEqual(self.call(None, method, path, json={}).status_code, 401, path)
                    if "<project_id>" not in rule.rule:
                        for kw in ({"query_string": {"project_id": B}}, {"json": {"project_id": "PB"}}):
                            self.assertEqual(self.call(UA, method, path, **kw).status_code, 403, path)
        self.assertGreaterEqual(seen, 11)

    def test_project_routes(self):
        for method, path in self.PROJECT_ROUTES:
            go = lambda who, pid: self.call(who, method, path.format(pid), json={"change_text": "login page"})  # noqa: E731
            for who, pid in ((UA, A), (UA, "PA"), (UCODE, A), (UCODE, "pa"), (UALL, B), (ADMIN, A)):
                self.assertEqual(go(who, pid).status_code, 200, (path, who["user"], pid))
            for who, pid in ((UA, B), (UA, "PB"), (UCODE, B), (UNONE, A), (UA, "default")):
                r = go(who, pid)
                self.assertEqual((r.status_code, r.get_json()["code"]), (403, "PROJECT_FORBIDDEN"), (path, who["user"], pid))

    def test_code_reads_the_same_project(self):
        r = self.call(UCODE, "GET", "release-readiness/PA").get_json()["readiness"]
        self.assertEqual((r["project_id"], r["decision"], r["pillars"]["security"]["blockers"]), (A, "NO_GO", 1))

    def test_figures_of_every_project(self):
        self.assertEqual(self.call(UA, "GET", "ai-observability").status_code, 400)
        self.assertEqual(self.call(UA, "POST", "ai-observability/feedback", json={}).status_code, 400)
        self.assertEqual(self.call(UA, "GET", "ai-observability?project_id=PA").get_json()["observability"]["project_id"], A)
        for who in (UALL, ADMIN):
            self.assertEqual(self.call(who, "GET", "ai-observability").status_code, 200)

    def test_issue_sync(self):
        self.assertEqual(self.call(UA, "POST", "issue-sync", json={"project_id": B, "title": "x"}).status_code, 403)
        self.sync.assert_not_called()
        self.assertEqual(self.call(UA, "POST", "issue-sync", json={"title": "x"}).status_code, 200)

    def test_jobs(self):
        def listed(who, q=""):
            return {j["job_id"] for j in self.call(who, "GET", "jobs" + q).get_json()["jobs"]}
        everything = {"ja", "jcode", "jb", "mine", "none"}
        for who, seen in ((UA, {"ja", "jcode", "mine"}), (UCODE, {"ja", "jcode"}), (UNONE, set()), (UALL, everything), (ADMIN, everything)):
            self.assertEqual(listed(who), seen, who["user"])
            for job in everything:
                for end in ("", "/stream"):
                    self.assertEqual(self.call(who, "GET", f"jobs/{job}{end}").status_code, 200 if job in seen else 403, (who["user"], job))
        self.assertEqual(listed(UA, f"?project_id={A}"), {"ja"})
        self.assertEqual(self.call(UA, "GET", f"jobs?project_id={B}").status_code, 403)
        self.assertEqual(self.call(UA, "GET", "jobs/gone").status_code, 404)


if __name__ == "__main__":
    unittest.main()
