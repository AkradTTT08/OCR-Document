"""QA Performance's menu agent: a real browser with the real Chrome extension, on an invented site in this process."""
import json
import os
import sys
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
from urllib.parse import urlsplit

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
os.environ["SPECTRA_SKIP_STARTUP_DDL"] = "true"
os.environ["SPECTRA_SKIP_DB_AUTH_CHECK"] = "true"

import api_collections_manager as collections  # noqa: E402
import perf_explorer as ex  # noqa: E402
import perf_planner as planner  # noqa: E402
import perf_runner as runner  # noqa: E402
import routes.qa_performance as routes  # noqa: E402
import test_account_store as accounts  # noqa: E402
from app import create_app  # noqa: E402
from test_qa_performance import B, SITES, FakeDb, FakeStore, login  # noqa: E402

SITE = "https://app.shop.co.th"


def call(menu, path, method="GET", status=200, ms=50, host=SITE, **kw):
    return {"menu": menu, "url": host + path, "method": method, "statusCode": status, "durationMs": ms, "type": "xmlhttprequest", "body": "", **kw}


def known(method, path):
    return {"method": method, "path": path, "guessed": False, "name": "จากเอกสาร"}


class Reading(unittest.TestCase):
    def read(self, *calls, docs=()):
        apis, others = ex.summarize(list(calls), SITE, [SITE], list(docs))
        return {a["key"]: a for a in apis}, others

    def test_ids_become_data_and_documented_paths_win(self):
        apis, _ = self.read(call("a", "/orders/101"), call("a", "/orders/102"), call("a", "/users/77/files/88"), call("a", "/orders/summary"),
                            docs=[known("GET", "/orders/{{no}}")])
        self.assertEqual(list(apis), ["GET /orders/{{no}}", "GET /users/{{users_id}}/files/{{files_id}}", "GET /orders/summary"])
        self.assertEqual((apis["GET /orders/{{no}}"]["rows"], apis["GET /orders/{{no}}"]["name"]), ([("101",), ("102",)], "จากเอกสาร"))

    def test_login_values_are_not_kept(self):
        apis, _ = self.read(call("a", "/list?size=20&access_token=abc&_=17"), call("a", "/search", "POST", body='{"q":"x"}'),
                            call("a", "/find", "POST", body='{"user":{"Password":"abc"}}'))
        self.assertEqual([(a["query"], a["body"]) for a in apis.values()], [("size=20", ""), ("", '{"q":"x"}'), ("", "")])

    def test_only_the_projects_own_hosts(self):
        apis, others = self.read(call("a", "/x", host="https://api.shop.co.th"), call("a", "/collect", host="https://stats.other.co.th"),
                                 call("a", "/logo.png"), call("a", "/x", "OPTIONS"))
        self.assertEqual((list(apis), others), (["GET /x"], ["stats.other.co.th"]))

    def test_a_page_counts_only_without_apis(self):
        apis, _ = self.read(call("server", "/stock", type="main_frame"), call("app", "/home", type="main_frame"), call("app", "/api/home"))
        self.assertEqual(list(apis), ["GET /stock", "GET /api/home"])

    def suggest(self, *calls):
        apis, _ = ex.summarize(list(calls), SITE, [SITE], [])
        menus = list(dict.fromkeys(c["menu"] for c in calls))
        ex.advise(apis, menus)
        return {a["key"]: a["advice"]["test"] for a in apis}, {t["name"]: t for t in ex.suggest_tests(apis, menus)}

    def test_what_is_suggested_and_what_never_is(self):
        advice, tests = self.suggest(*[call(m, "/me") for m in "abcd"], call("a", "/slow", ms=3000), call("b", "/broken", status=500), call("b", "/orders/5"),
                                     call("c", "/orders", "POST", body="{}"), call("c", "/orders/search", "POST", body='{"q":1}'), call("d", "/x", "DELETE"))
        self.assertEqual(advice, {"GET /me": "load", "GET /slow": "stress", "GET /broken": "", "GET /orders/{{orders_id}}": "load", "POST /orders": "",
                                  "POST /orders/search": "load", "DELETE /x": ""})
        self.assertEqual({n: [s["path"] for s in t["config"]["steps"]] for n, t in tests.items()},
                         {"API ที่ทุกเมนูเรียกร่วมกัน": ["/me"], "หาจุดที่รับไม่ไหว: GET /slow": ["/slow"], "เปิดเมนู b พร้อมกันหลายคน": ["/orders/{{orders_id}}"],
                          "เปิดเมนู c พร้อมกันหลายคน": ["/orders/search"]})
        self.assertEqual(tests["เปิดเมนู b พร้อมกันหลายคน"]["dataset"]["rows"], [{"orders_id": "5"}])

    def test_a_persons_menu_and_what_was_not_opened_stay(self):
        apis, _ = ex.summarize([call("ใหม่", "/a"), call("ใหม่", "/b")], SITE, [SITE], [])
        ex.advise(apis, ["ใหม่"])
        old = [{"key": "GET /a", "menus": ["คนเลือก"], "basis": "manual"}, {"key": "GET /b", "menus": ["เก่า"], "basis": "page", "seen": {"calls": 1}},
               {"key": "GET /c", "menus": ["อื่น"], "basis": "page", "seen": {"calls": 1}}]
        part = {e["key"]: e for e in ex.merge_entries(old, apis, whole=False)}
        self.assertEqual([part[k]["menus"] for k in ("GET /a", "GET /b", "GET /c")], [["คนเลือก"], ["ใหม่", "เก่า"], ["อื่น"]])
        whole = {e["key"]: e for e in ex.merge_entries(old, apis, whole=True)}
        self.assertEqual((whole["GET /b"]["menus"], "seen" in whole["GET /c"]), (["ใหม่"], False))
        # the AI's later guess does not replace a call that was seen
        kept = planner.merge_map(list(part.values()), {"GET /b": {"key": "GET /b", "menus": ["AI"], "basis": "ai"}}, [])
        self.assertEqual({e["key"]: e["menus"] for e in kept}["GET /b"], ["ใหม่", "เก่า"])

    def test_the_page_survives_saving_a_collection(self):
        saved = collections._normalize_endpoint_entry({"method": "GET", "path": "/a", "page_title": "เมนู", "page_url": SITE, "query": "x=1"})
        self.assertEqual((saved["page_title"], saved["page_url"], saved["query"]), ("เมนู", SITE, "x=1"))


class Safety(unittest.TestCase):
    def test_requests_that_change_data_are_stopped(self):
        for method, path, body in (("DELETE", "/x", b""), ("PUT", "/x", b""), ("PATCH", "/x", b""), ("POST", "/orders/create", b""), ("POST", "/order/approve", b""),
                                   ("POST", "/logout", b""), ("POST", "/graphql", b'{"query":"mutation { a }"}')):
            self.assertTrue(ex.must_block(method, SITE + path, body), path)
        for method, path, body in (("GET", "/x", b""), ("POST", "/orders/search", b""), ("POST", "/graphql", b'{"query":"query { a }"}'), ("POST", "/getUpdateList", b"")):
            self.assertFalse(ex.must_block(method, SITE + path, body), path)

    def test_menus_that_are_not_opened(self):
        def why(label, href="", button=False, download=False):
            return ex.skip_reason({"label": label, "href": href, "button": button, "download": download}, SITE)
        for args in (("ออกจากระบบ",), ("Logout", SITE + "/x"), ("บัญชี", SITE + "/sign-out"), ("ลบข้อมูล",), ("บันทึก", "", True), ("Help", "https://other.com/"),
                     ("คู่มือ", SITE + "/a.pdf"), ("โทร", "tel:1")):
            self.assertTrue(why(*args), args)
        for args in (("จัดการขนส่ง", "", True), ("สร้างใบสั่งซื้อ", SITE + "/orders/new"), ("Import", ""), ("Reports", SITE + "/reports")):
            self.assertEqual(why(*args), "", args)

    def test_the_backends_own_account_is_not_sent_to_another_site(self):
        env = {"SPECTRA_TEST_BASE_URL": "https://a.test", "SPECTRA_TEST_USERNAME": "u", "SPECTRA_TEST_PASSWORD": "p"}
        with patch.dict(os.environ, env), patch.object(accounts, "_rows", return_value=[]):
            self.assertEqual(ex.saved_account(B, "https://a.test")["username"], "u")
            self.assertEqual(ex.saved_account(B, "https://b.test"), {"username": "", "password": ""})


class Starting(unittest.TestCase):
    def setUp(self):
        self.sites = [dict(s) for s in SITES]
        self.start = patch.object(ex, "start", return_value={"job_id": B}).start()
        for p in (patch.object(routes, "store", FakeStore()), patch.object(routes, "project_sites", lambda pid: self.sites), patch("db_ingestion.get_db_connection", FakeDb),
                  patch.dict(os.environ, {"SPECTRA_ENFORCE_API_AUTH": "true"})):
            p.start()
        self.addCleanup(patch.stopall)
        self.client = create_app().test_client()

    def post(self, **json_body):
        return self.client.post(f"/api/projects/{B}/performance/explore", headers=login([B]), json=json_body)

    def test_confirmation_own_site_and_no_load_running(self):
        self.sites[0]["production"] = True
        self.assertEqual(self.post().get_json()["need"], ["allowed", "production"])
        self.assertEqual(self.post(site="http://evil.test", confirm_allowed=True, confirm_production=True).status_code, 400)
        with patch.object(runner, "active", return_value=object()):
            self.assertEqual(self.post(confirm_allowed=True, confirm_production=True).status_code, 400)
        self.start.assert_not_called()
        self.assertEqual(self.post(confirm_allowed=True, confirm_production=True).status_code, 202)


SHELL = """<!doctype html><meta charset=utf8><body><script>
const get = (u, o) => fetch(u, o).catch(() => {});
const pages = { "/": () => get("/api/home"), "/stock": () => { get("/api/stock/7"); get("/api/seen", { method: "PUT" }); setTimeout(() => get("/api/late"), 300); } };
const show = () => {
  if (needLogin && !localStorage.t) { document.body.innerHTML = "<form><input type=text id=u><input type=password id=p><button type=submit>เข้า</button></form>";
    document.forms[0].onsubmit = async (e) => { e.preventDefault(); const r = await fetch("/api/login", { method: "POST", body: JSON.stringify({ u: u.value, p: p.value }) });
      if (r.ok) { localStorage.t = 1; show(); } }; return; }
  document.body.innerHTML = '<nav><a href="/">หน้าแรก</a><a href="/stock">สต็อก</a><a href="/logout">ออกจากระบบ</a></nav>';
  document.querySelectorAll("a").forEach((a) => a.onclick = (e) => { e.preventDefault(); history.pushState({}, "", a.href); show(); });
  (pages[location.pathname] || (() => {}))();
};
const needLogin = %s; show();
</script>"""


class Site(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def go(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        path = urlsplit(self.path).path
        self.server.log.append((self.command, path))
        if path == "/api/login":
            status, out = (200 if json.loads(body)["p"] == "right" else 401), b"{}"
        else:
            status, out = 200, b"{}" if path.startswith("/api/") else (SHELL % self.server.need_login).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json" if out == b"{}" else "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    do_GET = do_POST = do_PUT = go


def chromium_ready():
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            return os.path.exists(pw.chromium.executable_path)
    except Exception:
        return False


@unittest.skipUnless(chromium_ready(), "Playwright's Chromium is required")
class Browser(unittest.TestCase):
    def explore(self, need_login="false", stop=False, **options):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Site)
        server.daemon_threads, server.log, server.need_login = True, [], need_login
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        site = f"http://127.0.0.1:{server.server_port}"
        job = {"job_id": "1", "project_id": B, "status": "running", "menus": [], "error": "", "stop": stop, "logged_in": True}
        saved = {}
        o = {"username": "", "password": "", "by_hand": False, "show_window": False, "press_search": True, "max_menus": 9, **options}
        with patch.dict(os.environ, {"SPECTRA_ALLOW_PRIVATE_URLS": "true"}), patch.object(planner, "known_menus", return_value=[]), \
                patch.object(planner, "load_apis", return_value=[]), patch.object(ex, "_save_collection"), patch.object(ex.store, "get_map", return_value={"entries": []}), \
                patch.object(ex.store, "save_exploration", lambda pid, tests, entries, info, user: saved.update(entries=entries, info=info) or {"added": len(tests), "kept": 0}):
            ex._run(job, site, [site], o, "t")
        self.assertEqual(o, {})  # the login is gone
        return job, {e["key"]: e["menus"] for e in saved.get("entries", [])}, saved.get("info"), server.log

    def test_menus_apis_and_nothing_changed_on_the_site(self):
        job, found, info, log = self.explore()
        self.assertEqual((job["status"], job["error"]), ("done", ""))
        self.assertEqual(found, {"GET /api/home": ["หน้าแรก"], "GET /api/stock/{{stock_id}}": ["สต็อก"], "GET /api/late": ["สต็อก"]})
        self.assertEqual(info["blocked"], [{"method": "PUT", "path": "/api/seen", "menu": "สต็อก"}])
        self.assertFalse([r for r in log if r[0] != "GET" or r[1] == "/logout"])

    def test_sign_in_with_an_account(self):
        job, found, _, _ = self.explore("true", username="a", password="right")
        self.assertEqual((job["status"], found.get("POST /api/login"), "GET /api/late" in found), ("done", ["เข้าสู่ระบบ"], True))

    def test_a_login_that_fails_or_is_missing_is_said(self):
        job, found, _, _ = self.explore("true")
        self.assertEqual((job["status"], found), ("error", {}))
        self.assertIn("ล็อกอิน", job["error"])

    def test_stopped_before_anything_was_found(self):
        job, found, _, _ = self.explore(stop=True, by_hand=True)
        self.assertEqual((job["status"], found), ("stopped", {}))


if __name__ == "__main__":
    unittest.main()
