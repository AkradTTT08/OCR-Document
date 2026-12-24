"""QA Security web APIs: menu, project, approval and CI rules. No scan, ZAP, AI or database is used."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))
os.environ["SPECTRA_SKIP_STARTUP_DDL"] = "true"

from flask import Flask  # noqa: E402

import devsecops_starter_stack as stack  # noqa: E402
import qa_security_agent as agent  # noqa: E402
import security_scanner_engine as scanner  # noqa: E402
import zap_scanner_engine as zap  # noqa: E402
from core import auth  # noqa: E402
from routes import research_requirements as rr  # noqa: E402

A = "11111111-1111-4111-8111-111111111111"
B = "22222222-2222-4222-8222-222222222222"
PROJECTS = {A: "PA", B: "PB"}
P = "/api/qa/security/"
SCANS = {"sa": A, "sb": B, "s0": ""}
HOSTS = [(A, "PA", "https://a.test/x"), (B, "PB", "https://b.test/"), (A, "PA", "https://both.test"), (B, "PB", "https://both.test"),
         ("", None, "https://none.test"), (B, "PB", "not a url [")]


def user(name, projects, role="user", menus=("qa_security",), **kw):
    return {"user_id": name, "user": name, "role": role, "allowed_menus": list(menus), "allowed_projects": projects, **kw}


UA, UCODE, UALL = user("ua", [A]), user("uc", ["pa"]), user("ux", ["all"])
KEY = user("ua", [A], auth_type="api_token", scopes="extension,mcp")
KEY_ALL = user("ux", ["all"], auth_type="api_token", scopes="mcp")
NOMENU = user("un", ["all"], menus=("qa_consult",))
ADMIN = user("root", ["all"], role="admin", menus=("ocr", "qa_member"))


class DB:
    def __call__(self):
        return self
    cursor = __call__

    def execute(self, sql, params=()):
        sql = " ".join(sql.split())
        self.last = (sql, params)
        self.rows = []
        if sql.startswith("SELECT project_id, project_code FROM projects"):
            self.rows = [(i, c) for i, c in PROJECTS.items() if params[0].lower() in (i, c.lower())]
        elif sql.startswith("SELECT s.project_id, p.project_code FROM qa_security_scans"):
            self.rows = [(SCANS[params[0]], PROJECTS.get(SCANS[params[0]]))] if params[0] in SCANS else []
        elif sql.startswith("SELECT s.project_id, p.project_code, s.target"):
            self.rows = HOSTS

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def fetchall(self):
        return self.rows

    def close(self): pass
    commit = rollback = close


class Base(unittest.TestCase):
    def setUp(self):
        app = Flask("t")
        app.before_request(auth.enforce_global_api_auth)
        app.register_blueprint(rr.bp)
        self.app, self.http, self.db = app, app.test_client(), DB()
        self.start(mock.patch("db_ingestion.get_db_connection", self.db))
        for mod, name in ((scanner, "init_security_scans_table"), (zap, "init_zap_jobs_table"), (zap, "init_zap_hitl_table")):
            self.start(mock.patch.object(mod, name))

    def start(self, p):
        m = p.start()
        self.addCleanup(p.stop)
        return m

    def call(self, who, method, path, **kw):
        with mock.patch.object(auth, "resolve_request_auth", return_value=who), \
                mock.patch.object(rr, "resolve_request_auth", return_value=who), \
                mock.patch("core.project_access.resolve_request_auth", return_value=who):
            return self.http.open(P + path, method=method, **kw)

    def code(self, r, status, code):
        self.assertEqual((r.status_code, r.get_json().get("code")), (status, code), r.get_json())


class EveryRoute(Base):
    def routes(self):
        for rule in self.app.url_map.iter_rules():
            if rule.rule.startswith(P):
                path = rule.rule[len(P):].replace("<scan_id>", "sa").replace("<job_id>", "j").replace("<approval_id>", "h")
                for method in rule.methods - {"HEAD", "OPTIONS"}:
                    yield method, path

    def test_login_menu_project(self):
        seen = list(self.routes())
        self.assertGreaterEqual(len(seen), 25)
        for method, path in seen:
            with self.subTest(path=path, method=method):
                self.assertEqual(self.call(None, method, path, json={}).status_code, 401)
                self.code(self.call(NOMENU, method, path, json={}), 403, "MENU_FORBIDDEN")
                if not path.startswith("zap/approvals"):
                    self.code(self.call(ADMIN, method, path, json={}), 403, "MENU_FORBIDDEN")
                for pid in (B, "PB", "nope"):
                    self.code(self.call(UA, method, path, json={"project_id": pid}), 403, "PROJECT_FORBIDDEN")
                    self.code(self.call(UA, method, f"{path}?project_id={pid}", json={"project_id": A}), 403, "PROJECT_FORBIDDEN")


class History(Base):
    def test_list(self):
        def query(who, q=""):
            self.assertEqual(self.call(who, "GET", "history" + q).status_code, 200)
            return self.db.last[1]
        self.assertEqual(query(UA), (False, [A], [A], 20))
        self.assertEqual(query(UALL), (True, [], [], 20))
        self.assertEqual(query(UA, f"?project_id={A}"), (A, 20))

    def test_delete(self):
        with mock.patch.object(scanner, "delete_security_scan_record", return_value=True) as delete:
            for who, sid in ((UA, "sb"), (UA, "s0"), (UCODE, "sb")):
                self.code(self.call(who, "DELETE", "history/" + sid), 403, "PROJECT_FORBIDDEN")
            self.assertEqual(self.call(UA, "DELETE", "history/none").status_code, 404)
            delete.assert_not_called()
            for who, sid in ((UA, "sa"), (UCODE, "sa"), (UALL, "s0")):
                self.assertEqual(self.call(who, "DELETE", "history/" + sid).status_code, 200)

    def test_diff_needs_a_project(self):
        with mock.patch.object(agent, "compute_security_scan_diff", return_value={}) as diff:
            self.code(self.call(UA, "POST", "diff", json={}), 400, "PROJECT_REQUIRED")
            diff.assert_not_called()
            self.assertEqual(self.call(UA, "POST", "diff", json={"project_id": A}).status_code, 200)
            self.assertEqual(self.call(UALL, "POST", "diff", json={}).status_code, 200)


class Jobs(Base):
    def test_read_and_cancel(self):
        get = lambda j: {"job_id": j, "project_id": SCANS[j]} if j in SCANS else None  # noqa: E731
        with mock.patch.object(zap, "get_zap_job_status", side_effect=get), \
                mock.patch.object(zap, "cancel_zap_job", return_value={"success": True}) as cancel:
            for method, end in (("GET", ""), ("POST", "/cancel")):
                for who, job, status in ((UA, "sa", 200), (UCODE, "sa", 200), (UALL, "s0", 200),
                                         (UA, "sb", 403), (UA, "s0", 403), (UCODE, "sb", 403)):
                    cancel.reset_mock()
                    self.assertEqual(self.call(who, method, f"zap/jobs/{job}{end}").status_code, status, (who["user"], job))
                    self.assertEqual(cancel.called, bool(end) and status == 200)
            self.assertEqual(self.call(UA, "GET", "zap/jobs/none").status_code, 404)

    def test_start(self):
        with mock.patch.object(zap, "start_zap_scan_job", return_value={"job_id": "j"}) as run:
            self.code(self.call(UA, "POST", "zap/start", json={"target_url": "https://a.test"}), 400, "PROJECT_REQUIRED")
            run.assert_not_called()
            for who, source in ((UA, "ui"), (KEY, "mcp")):
                self.assertEqual(self.call(who, "POST", "zap/start", json={"target_url": "https://a.test", "project_id": A}).status_code, 200)
                self.assertEqual(run.call_args.kwargs["source"], source)

    def test_api_key_cannot_skip_the_approval(self):
        body = {"target_url": "http://localhost:1", "project_id": A}
        with mock.patch.object(zap, "_find_hitl_by_token", return_value=None), \
                mock.patch.object(zap, "get_zap_status", side_effect=AssertionError("went past the approval")):
            r = self.call(KEY, "POST", "zap/start", json={**body, "zap_mode": "zap_active"})
            self.code(r, 403, "HUMAN_APPROVAL_REQUIRED")
        with mock.patch.object(stack, "run_nuclei_scan", return_value={}) as run:
            self.call(KEY, "POST", "stack/scan", json={**body, "tool": "nuclei"})
            self.assertEqual(run.call_args.kwargs["source"], "mcp")


class ServerFiles(Base):
    def test_paths(self):
        with mock.patch.object(stack, "run_gitleaks_scan", return_value={}) as gl, mock.patch.object(stack, "run_trivy_scan", return_value={}) as tr:
            for body in ({"tool": "gitleaks", "is_path": True}, {"tool": "trivy"}, {"tool": "Trivy", "scan_type": " FS "}):
                self.code(self.call(UA, "POST", "stack/scan", json=body), 403, "FULL_ACCESS_REQUIRED")
            gl.assert_not_called()
            tr.assert_not_called()
            for who, body in ((UA, {"tool": "gitleaks", "target": "x"}), (UA, {"tool": "trivy", "scan_type": "image"}), (UALL, {"tool": "trivy"})):
                self.assertEqual(self.call(who, "POST", "stack/scan", json=body).status_code, 200)


class Traffic(Base):
    def test_hosts(self):
        for path, work in (("agent/inspect-zap-traffic", "inspect_zap_traffic"), ("agent/playwright-zap-audit", "run_playwright_zap_passive_audit")):
            with self.subTest(path), mock.patch.object(agent, work, return_value={}) as run, \
                    mock.patch.object(agent, "persist_agent_scan_if_scoped", side_effect=lambda _p, r: r):
                go = lambda who, url, **b: self.call(who, "POST", path, json={"target_url": url, **b})  # noqa: E731
                self.code(go(UA, "https://a.test"), 400, "PROJECT_REQUIRED")
                for url in ("https://b.test/y", "https://B.TEST:443", "http://none.test"):
                    self.code(go(UA, url, project_id=A), 403, "PROJECT_FORBIDDEN")
                run.assert_not_called()
                for who, url in ((UA, "https://a.test"), (UCODE, "https://a.test"), (UA, "https://both.test"), (UA, "https://new.test"), (UALL, "https://b.test")):
                    self.assertEqual(go(who, url, project_id=A).status_code, 200, url)


class Approval(Base):
    def setUp(self):
        super().setUp()
        self.store = {}
        self.start(mock.patch.object(zap, "_save_hitl_record", side_effect=lambda r: self.store.update({r["approval_id"]: dict(r)})))
        self.start(mock.patch.object(zap, "_load_hitl_record", side_effect=lambda i: self.store.get(i)))

    def test_who_may_approve(self):
        aid = zap.request_hitl_active_scan_approval("http://localhost:1", requested_by="UA")["approval_id"]
        path = f"zap/approvals/{aid}/approve"
        self.code(self.call(UA, "POST", path, json={"approved_by": "someone else"}), 403, "SELF_APPROVAL_FORBIDDEN")
        self.code(self.call(KEY_ALL, "POST", path, json={}), 403, "HUMAN_LOGIN_REQUIRED")
        self.code(self.call(NOMENU, "POST", path, json={}), 403, "MENU_FORBIDDEN")
        self.assertEqual(self.store[aid]["status"], "pending")
        for who in (UALL, ADMIN):
            r = self.call(who, "POST", path, json={"approved_by": "someone else"})
            self.assertEqual((r.status_code, r.get_json()["approved_by"]), (200, who["user"]))


class CiGate(Base):
    def test_refusal_fails_the_pipeline(self):
        for who, body in ((None, {}), (NOMENU, {}), (KEY, {"project_id": B}), (KEY, {}),
                          (KEY, {"project_id": A, "target_url": "https://b.test"}), (KEY, {"target_url": "https://a.test"})):
            with mock.patch.object(agent, "inspect_zap_traffic") as run:
                r = self.call(who, "POST", "ci/gate", json=body)
                self.assertGreaterEqual(r.status_code, 400)
                self.assertEqual(r.get_json()["exit_code"], 1)
                run.assert_not_called()

    def test_with_key(self):
        with mock.patch.object(agent, "inspect_zap_traffic", return_value={"findings": []}):
            r = self.call(KEY, "POST", "ci/gate", json={"project_id": A, "target_url": "https://a.test"})
        self.assertEqual((r.status_code, r.get_json()["exit_code"]), (200, 0))

    def test_templates(self):
        for text in agent.build_cicd_templates().values():
            self.assertIn('-H "Authorization: Bearer $SPECTRA_API_KEY" \\\n', text)
            self.assertIn("d.get('exit_code', 1)", text)


if __name__ == "__main__":
    unittest.main()
