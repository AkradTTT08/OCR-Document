"""QA Performance: checking the AI's plan, making test data, who may do what, and following real k6 runs."""
import os
import shutil
import sys
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
os.environ["SPECTRA_SKIP_STARTUP_DDL"] = "true"
os.environ["SPECTRA_SKIP_DB_AUTH_CHECK"] = "true"

import core.auth as auth  # noqa: E402
import perf_data  # noqa: E402
import perf_planner as planner  # noqa: E402
import perf_runner as runner  # noqa: E402
from app import create_app  # noqa: E402
from perf_script import ConfigError, clean_config, clean_dataset  # noqa: E402

A, B = "11111111-1111-4111-8111-111111111111", "22222222-2222-4222-8222-222222222222"
T = "33333333-3333-4333-8333-333333333333"


def api(method, path, **kw):
    return {"key": planner.api_key(method, path), "method": method, "path": path, "name": path, "source": "", "requirement": "", "guessed": False,
            "body": "", "page_title": "", "page_url": "", **kw}


APIS = [api("GET", "/orders"), api("POST", "/orders", requirement="FR-2"), api("POST", "/api/login-api", guessed=True),
        api("GET", "/orders/{{id}}", page_title="รายการสั่งซื้อ", page_url="https://x.test/orders")]
DOCS = {"D1": {"filename": "SRS.md", "content": "3.1 หน้าสั่งซื้อ\nระบบต้อง **ตอบสนอง** ภายใน 2 วินาที\nเมื่อมีผู้ใช้พร้อมกัน 50 คน"}}


def ai_test(**kw):
    return {"menu": "สั่งซื้อ", "name": "โหลดรายการ", "test_type": "load", "priority": "high", "reason": "ใช้บ่อย", "steps": [{"id": "A1"}], "vus": 50,
            "duration": 60, "ramp_up": 10, "ramp_down": 5, "p95_ms": 2000, "max_error_percent": 1, "target_from_document": True,
            "evidence": [{"doc": "D1", "quote": "ระบบต้องตอบสนอง ภายใน 2 วินาที"}], **kw}


class Plan(unittest.TestCase):
    def read(self, *tests, **answer):
        return planner.read_plan({"tests": list(tests), **answer}, APIS, DOCS, "https://x.test")

    def test_a_target_is_the_documents_only_with_a_real_quote(self):
        (good, fake, none), _, _ = self.read(ai_test(), ai_test(name="b", evidence=[{"doc": "D1", "quote": "ต้องรองรับ 9,999 คนพร้อมกัน"}]),
                                             ai_test(name="c", evidence=[]))
        self.assertEqual([t["config"]["thresholds"][0]["source"] for t in (good, fake, none)], ["document", "ai", "ai"])
        self.assertEqual((len(good["evidence"]), fake["evidence"]), (1, []))

    def test_unknown_and_guessed_apis_are_dropped(self):
        (t,), mapping, _ = self.read(ai_test(steps=[{"id": "A99"}, {"id": "A3"}, {"id": "a1"}]),
                                     menus=[{"menu": "สั่งซื้อ", "apis": [{"id": "A1"}, {"id": "A77"}]}, {"menu": "รายงาน", "apis": [{"id": "A1"}]}])
        self.assertEqual([s["path"] for s in t["config"]["steps"]], ["/orders"])
        self.assertEqual({k: v["menus"] for k, v in mapping.items()}, {"GET /orders": ["สั่งซื้อ", "รายงาน"]})

    def test_a_goal_above_the_limit_is_said_not_hidden(self):
        (t,), _, _ = self.read(ai_test(vus=5000, duration=99999))
        self.assertEqual(t["config"]["vus"], 200)
        self.assertIn("5,000", t["reason"])
        self.assertIn("ยังยืนยันเป้าหมายเต็มไม่ได้", t["reason"])

    def test_variables_get_a_field_and_ids_are_never_invented(self):
        (t, u), _, _ = self.read(ai_test(steps=[{"id": "A4"}]), ai_test(name="b", steps=[{"id": "A2", "body": {"n": "{{customer}}"}}],
                                 data_fields=[{"name": "customer", "kind": "thai_name"}]))
        self.assertTrue(t["dataset"]["fields"][0]["must_exist"])
        self.assertEqual(u["dataset"]["fields"][0]["kind"], "thai_name")
        self.assertTrue(u["config"]["steps"][0]["body_guess"])

    def test_nonsense_does_not_break_it(self):
        for bad in ({}, {"tests": "x", "menus": 5, "gaps": {}}, {"tests": [None, {}, {"name": "a", "steps": "x", "vus": "NaN", "evidence": 1, "data_fields": [{"name": "ก"}]}]}):
            planner.read_plan(bad, APIS, DOCS, "")

    def test_a_persons_menu_choice_wins(self):
        old = [{"key": "GET /orders", "menus": ["ของฉัน"], "basis": "manual"}, {"key": "POST /orders", "menus": ["เก่า"], "basis": "ai"}]
        new = {k: {"key": k, "menus": ["ใหม่"], "basis": "ai"} for k in ("GET /orders", "POST /orders")}
        got = {e["key"]: e["menus"] for e in planner.merge_map(old, new, APIS)}
        self.assertEqual(got, {"GET /orders": ["ของฉัน"], "POST /orders": ["ใหม่"], "GET /orders/{{id}}": ["รายการสั่งซื้อ"]})

    def test_long_documents_keep_the_performance_passages(self):
        text, whole = planner.excerpt("ก" * 90_000 + "ระบบต้องรองรับผู้ใช้พร้อมกัน 777 คน" + "ข" * 90_000, 30_000)
        self.assertFalse(whole)
        self.assertIn("777", text)
        self.assertLess(len(text), 31_000)


class Data(unittest.TestCase):
    def test_every_kind_fills_every_row(self):
        fields = [{"name": k, "kind": k, "values": "a, b" if k == "list" else ""} for k in perf_data.KINDS]
        d = perf_data.generate(fields, 1000, 7)
        self.assertEqual(len(d["rows"]), 1000)
        self.assertTrue(all(str(v).strip() for r in d["rows"] for v in r.values()))
        self.assertEqual([r["list"] for r in d["rows"][:3]], ["a", "b", "a"])
        for unique in ("sequence", "email", "uuid"):
            self.assertEqual(len({r[unique] for r in d["rows"]}), 1000, unique)
        self.assertEqual(d, perf_data.generate(fields, 1000, 7))
        self.assertEqual(clean_dataset(d)["rows"], d["rows"])

    def test_values_that_must_exist_are_asked_for(self):
        for f in (perf_data.guess_field("order_id"), {"name": "x", "kind": "sequence", "must_exist": True}):
            with self.assertRaises(ConfigError):
                perf_data.generate([f], 5)
        got = perf_data.generate([{**perf_data.guess_field("order_id"), "values": ["7", "8"]}], 3)
        self.assertEqual([r["order_id"] for r in got["rows"]], ["7", "8", "7"])

    def test_bad_requests(self):
        ok = [{"name": "a", "kind": "text"}]
        for fields, n in ((ok, 0), (ok, 1001), (ok, "x"), ([], 5), (ok * 2, 5), ([{"name": "1 a"}], 5), ([{"name": "ก"}], 5)):
            with self.subTest(fields=fields, n=n), self.assertRaises(ConfigError):
                perf_data.generate(fields, n)


class FakeStore:
    """Tests and runs of project B only."""
    def __init__(self):
        self.test = {"test_id": T, "project_id": B, "menu": "m", "name": "n", "dataset": {}, "config": clean_config({
            "base_url": "http://127.0.0.1:9", "vus": 1, "duration": 1, "steps": [{"method": "GET", "path": "/"}], "thresholds": []})}
        self.finished, self.changed = [], []

    def get_test(self, pid, tid):
        return self.test if (pid, tid) == (B, T) else None

    def __getattr__(self, name):
        def call(*a, **k):
            if name in ("create_run", "finish_run"):
                self.finished.append((name, *a))
                return None
            if name.startswith(("save", "add", "update", "delete")):
                self.changed.append(name)
                return T if name == "add_test" else True
            return {"entries": [], "analysis": {}} if name == "get_map" else {} if name == "latest_by" else None if name in ("get_run", "close_interrupted") else []
        return call


class FakeDb:
    def cursor(self):
        return self

    def execute(self, sql, params=()):
        self.row = next(((p, c) for p, c in ((A, "AUD-A"), (B, "AUD-B")) if params and str(params[0]).lower() in (p, c.lower())), None)

    def fetchone(self):
        return self.row

    def close(self):
        pass


def login(projects, menus=("qa_performance",), role="user"):
    token = auth.encode_jwt({"user_id": "x", "user": "t", "role": role, "allowed_menus": list(menus), "allowed_projects": projects, "exp": int(time.time()) + 600})
    return {"Authorization": f"Bearer {token}"}


SITES = [{"name": "TEST", "url": "http://127.0.0.1:9", "is_default": True, "production": False}]


class Routes(unittest.TestCase):
    CALLS = [("GET", ""), ("POST", "/analyze"), ("GET", f"/analyze/{T}"), ("PUT", "/menus"), ("POST", "/tests"), ("PUT", f"/tests/{T}"), ("DELETE", f"/tests/{T}"),
             ("POST", "/script"), ("POST", "/data/fields"), ("POST", "/data/generate"), ("POST", f"/tests/{T}/run"), ("GET", "/runs"), ("GET", f"/runs/{T}"),
             ("POST", f"/runs/{T}/stop"), ("DELETE", f"/runs/{T}"), ("POST", "/explore"), ("GET", "/explore/account"), ("GET", f"/explore/{T}"),
             ("POST", f"/explore/{T}/stop"), ("POST", f"/explore/{T}/logged-in")]

    def setUp(self):
        import routes.qa_performance as routes
        self.client, self.store, self.sites = create_app().test_client(), FakeStore(), [dict(s) for s in SITES]
        self.start = patch.object(runner, "start").start()
        self.start.return_value.run = {"run_id": T}
        self.analysis = patch.object(planner, "start_analysis", return_value={"job_id": T}).start()
        for p in (patch.object(routes, "store", self.store), patch.object(planner, "store", self.store), patch.object(planner, "load_apis", return_value=APIS),
                  patch.object(routes, "project_sites", lambda pid: self.sites), patch("db_ingestion.get_db_connection", FakeDb),
                  patch.dict(os.environ, {"SPECTRA_ENFORCE_API_AUTH": "true"})):
            p.start()
        self.addCleanup(patch.stopall)

    def call(self, method, path, headers, pid=B, **json):
        return self.client.open(f"/api/projects/{pid}/performance{path}", method=method, headers=headers, json=json if method != "GET" else None)

    def test_every_route_checks_login_project_and_menu(self):
        self.assertEqual({(m, r.rule) for r in self.client.application.url_map.iter_rules() if "/performance" in r.rule for m in r.methods - {"HEAD", "OPTIONS"}},
                         {(m, "/api/projects/<project_id>/performance" + p.replace(f"tests/{T}", "tests/<test_id>").replace(f"runs/{T}", "runs/<run_id>").replace(f"analyze/{T}", "analyze/<job_id>").replace(f"explore/{T}", "explore/<job_id>"))
                          for m, p in self.CALLS})
        for headers, want in (({}, 401), (login([A]), 403), (login([B], menus=["qa_consult"]), 403)):
            for method, path in self.CALLS:
                with self.subTest(f"{method} {path} {want}"):
                    self.assertEqual(self.call(method, path, headers).status_code, want)
        self.assertEqual(self.store.changed, [])
        self.start.assert_not_called()
        self.analysis.assert_not_called()

    def test_allowed_people_get_in(self):
        for headers in (login([B]), login(["all"]), login([], role="admin")):
            r = self.call("GET", "", headers)
            self.assertEqual((r.status_code, r.get_json()["sites"]), (200, self.sites))

    def test_another_projects_test_cannot_be_run(self):
        self.assertEqual(self.call("POST", f"/tests/{T}/run", login([A, B]), pid=A, confirm_allowed=True).status_code, 404)

    def run_it(self, **json):
        return self.call("POST", f"/tests/{T}/run", login([B]), **json)

    def test_a_run_needs_every_confirmation(self):
        self.store.test["config"]["steps"] = [{"method": "DELETE", "path": "/", "name": "", "headers": {}, "body": "", "expected_status": []}]
        self.sites[0]["production"] = True
        self.assertEqual(self.run_it().get_json()["need"], ["allowed", "writes", "production"])
        self.assertEqual(self.run_it(confirm_allowed=True, confirm_writes="true").get_json()["need"], ["writes", "production"])
        self.start.assert_not_called()
        self.assertEqual(self.run_it(confirm_allowed=True, confirm_writes=True, confirm_production=True, auth="abc").status_code, 202)
        self.assertEqual(self.start.call_args.args[4], "Bearer abc")

    def test_only_the_projects_own_sites_are_hit(self):
        for url in ("http://127.0.0.1:10", "https://127.0.0.1:9", "http://evil.test", ""):
            self.store.test["config"]["base_url"] = url
            self.assertEqual(self.run_it(confirm_allowed=True).status_code, 400, url)
        self.start.assert_not_called()

    def test_missing_data_or_apis_stop_the_run(self):
        self.store.test["config"]["steps"][0]["path"] = "/{{id}}"
        self.assertIn("id", self.run_it(confirm_allowed=True).get_json()["error"])
        self.store.test["config"]["steps"] = []
        self.assertEqual(self.run_it(confirm_allowed=True).status_code, 400)
        self.start.assert_not_called()


class Site(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def do_GET(self):
        self.server.auth.add(self.headers.get("Authorization"))
        self.send_response(500 if self.path.endswith("bad") else 200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")


class SiteServer(ThreadingHTTPServer):
    daemon_threads, block_on_close, request_queue_size = True, False, 64

    def handle_error(self, request, client_address):
        """k6 drops its connections when a run ends."""


@unittest.skipUnless(shutil.which("k6"), "k6 is required")
class Runs(unittest.TestCase):
    def setUp(self):
        self.site = SiteServer(("127.0.0.1", 0), Site)
        self.site.auth = set()
        threading.Thread(target=self.site.serve_forever, daemon=True).start()
        self.addCleanup(self.site.server_close)
        self.addCleanup(self.site.shutdown)
        self.store = FakeStore()
        p = patch.object(runner, "store", self.store)
        p.start()
        self.addCleanup(p.stop)

    def start(self, path="/ok", rules=(("http_req_duration_p95", "<=", 5000),), dataset=None, auth="", **kw):
        cfg = clean_config({"base_url": f"http://127.0.0.1:{self.site.server_port}", "vus": 3, "duration": 3, "steps": [{"method": "GET", "path": path}],
                            "thresholds": [dict(zip(("metric", "operator", "value"), r)) for r in rules], **kw})
        return runner.start(B, {"menu": "m", "name": "n"}, cfg, clean_dataset(dataset), auth, "สมชาย")

    def wait(self, job):
        end = time.time() + 40
        while job.done is None and time.time() < end:
            time.sleep(0.1)
        self.assertIsNotNone(job.done)
        return job.done

    def test_pass_with_live_numbers(self):
        job = self.start(auth="Bearer S3CRET", rules=(("http_req_duration_p95", "<=", 5000), ("http_req_failed", "<=", 1), ("http_req_status_200", ">=", 99)))
        live = 0
        while job.done is None:
            v = job.view()
            live = max(live, v["summary"]["requests"]) if v["status"] == "running" else live
            time.sleep(0.2)
        done = job.done
        self.assertGreater(live, 0, "numbers must arrive while k6 is running")
        self.assertEqual((done["status"], done["verdict"]), ("completed", "passed"))
        self.assertEqual([t["passed"] for t in done["thresholds"]], [True] * 3)
        self.assertEqual(done["thresholds"][2]["actual"], 100)
        self.assertEqual(sum(p["requests"] for p in done["series"]), done["summary"]["requests"])
        self.assertEqual(done["summary"]["vus_max"], 3)
        self.assertEqual(self.site.auth, {"Bearer S3CRET"})
        self.assertNotIn("S3CRET", repr(self.store.finished) + repr(job.view()) + job.auth)

    def test_fail_names_the_rule_and_the_rows(self):
        job = self.start("/{{x}}", rules=(("http_req_failed", "<=", 1),), dataset={"columns": ["x"], "rows": [{"x": "ok"}, {"x": "bad"}]})
        done = self.wait(job)
        self.assertEqual((done["verdict"], done["note"]), ("failed", "ไม่ผ่าน 1 จาก 1 เกณฑ์"))
        self.assertGreater(done["thresholds"][0]["actual"], 10)
        self.assertEqual([r["row"] for r in done["failed_rows"]], ["2"])
        self.assertIn("500", done["errors"][0]["text"])

    def test_everything_failing_is_never_a_pass(self):
        done = self.wait(self.start("/bad"))
        self.assertEqual((done["verdict"], done["note"]), ("failed", "ไม่มีคำขอที่สำเร็จเลย"))

    def test_no_rules_is_not_a_pass(self):
        self.assertEqual(self.wait(self.start(rules=()))["verdict"], "no_criteria")

    def test_one_at_a_time_and_a_stopped_run_has_no_verdict(self):
        job = self.start(duration=60)
        with self.assertRaises(runner.RunError):
            self.start()
        time.sleep(2.5)
        job.stop("สมชาย")
        done = self.wait(job)
        self.assertEqual((done["status"], done["verdict"]), ("stopped", None))
        self.assertGreater(done["summary"]["requests"], 0)
        self.assertIsNotNone(job.proc.poll())

    def test_a_broken_k6_is_an_error_not_a_result(self):
        with patch.object(runner, "build_script", return_value="this is not a script"):
            done = self.wait(self.start())
        self.assertEqual((done["status"], done["verdict"]), ("error", None))


if __name__ == "__main__":
    unittest.main()
