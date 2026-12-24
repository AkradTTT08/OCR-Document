"""The web security scan checks every page it can reach, opens nothing that may change data, and says what it did not check."""
import os
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))
os.environ["SPECTRA_SKIP_STARTUP_DDL"] = "true"

import security_scanner_engine as eng  # noqa: E402
import web_page_crawler as crawler  # noqa: E402

GOOD = {"Content-Security-Policy": "default-src 'self' 'unsafe-inline'", "X-Frame-Options": "DENY", "X-Content-Type-Options": "nosniff"}
KEY = "AKIA" + "ABCDEFGHIJKLMNOP"  # not a real key


class Site(BaseHTTPRequestHandler):
    pages, seen, tokens = {}, [], []

    def do_GET(self):
        Site.seen.append(self.path)
        Site.tokens.append((self.headers.get("Host"), self.headers.get("X-Key")))
        page = Site.pages.get(self.path, (404, "nothing here"))
        code, body, headers = (page + ({},))[:3] if isinstance(page, tuple) else (200, page, {})
        self.send_response(code)
        for k, v in {"Content-Type": "text/html; charset=utf-8", **GOOD, **headers}.items():
            if v is not None:
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body.encode())

    def do_POST(self):
        Site.seen.append("POST " + self.path)
        self.send_response(200)
        self.end_headers()

    do_HEAD = do_GET

    def log_message(self, *a):
        pass


def links(*hrefs):
    return "<html><body>hello" + "".join(f'<a href="{h}">go</a>' for h in hrefs) + "</body></html>"


class Crawl(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Site)
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def scan(self, pages, path="/", **kw):
        Site.pages, Site.seen, Site.tokens = pages, [], []
        r = eng.scan_web_application(self.url + path, **kw)
        self.cov = r["scan_meta"]["coverage"]
        self.why = " ".join(eng.incomplete_reasons(r))
        return r

    def titles(self, r):
        return " ".join(f["title"] for f in r["findings"])

    def test_deep_page_is_checked(self):
        r = self.scan({"/": links("/a"), "/a": links("/b"), "/b": links("/c"),
                       "/c": f"<form method=GET action=/x><input type=password name=p></form><script>k='{KEY}'</script>"})
        self.assertEqual((self.cov["checked"], self.why), (4, ""))
        self.assertIn("HTTP GET", self.titles(r))
        self.assertIn("AWS", self.titles(r))
        self.assertEqual({f["target"] for f in r["findings"] if f["severity"] == "Critical"}, {self.url + "/c"})

    def test_header_missing_on_one_page(self):
        r = self.scan({"/": links("/a"), "/a": (200, "x", {"X-Frame-Options": None})})
        self.assertEqual([f["target"] for f in r["findings"] if "Clickjacking" in f["title"]], [self.url + "/a"])

    def test_same_problem_on_many_pages_counts_once(self):
        bare = {"X-Content-Type-Options": None}
        one = self.scan({"/": (200, "x", bare)})
        many = self.scan({"/": (200, links(*"abcde"), bare), **{f"/{p}": (200, "x", bare) for p in "abcde"}})
        self.assertEqual(one["security_score"], many["security_score"])
        f = next(f for f in many["findings"] if "nosniff" in f["title"])
        self.assertEqual(len(f["affected_urls"]), 6)
        self.assertNotIn("places", f)

    def test_page_limit_makes_it_incomplete(self):
        r = self.scan({"/": links(*"abcde"), **{f"/{p}": "x" for p in "abcde"}}, max_pages=3)
        self.assertEqual((self.cov["checked"], self.cov["waiting"], r["security_score"]), (3, 3, None))
        self.assertIn("3 หน้า", self.why)

    def test_nothing_that_may_change_data_is_opened(self):
        risky = ["/logout", "/users/delete/5", "/a?action=remove", "/item/deleteAll", "/log-out"]
        self.scan({"/": links(*risky, "/ok") + '<a href="/q">ออกจากระบบ</a><a href="/w">ลบ</a><form method=post action=/save><button>go</button></form>',
                   "/ok": (302, "", {"Location": "/logout?x=1"})})
        self.assertFalse([p for p in Site.seen if any(w in p.lower() for w in ("log", "delete", "remove", "/q", "/w", "/save"))], Site.seen)
        self.assertEqual((len(self.cov["skipped_risky"]), self.why), (8, ""))
        self.assertFalse(crawler.may_change_data("http://a/orders/cancelled/blog/dropdown", "go"))

    def test_same_kind_of_page_is_sampled(self):
        self.scan({"/": links(*(f"/order/{i}" for i in range(9)), "/x?page=users", "/x?page=roles", "/x?page=logs"),
                   **{f"/order/{i}": "x" for i in range(9)}, **{f"/x?page={p}": "x" for p in ("users", "roles", "logs")}})
        self.assertEqual((self.cov["checked"], self.cov["sampled_out"], self.why), (6, 7, ""))

    def test_pages_that_did_not_open(self):
        for page, text in (((500, "x"), "เปิดไม่สำเร็จ 1"), ((403, "x"), "ต้องเข้าสู่ระบบ"), ((302, "", {"Location": "/login"}), "ต้องเข้าสู่ระบบ"),
                           ((302, "", {"Location": "/a"}), "เปิดไม่สำเร็จ 1"), ((429, "x"), "เปิดไม่สำเร็จ 1")):
            r = self.scan({"/": links("/a"), "/a": page, "/login": "x"})
            self.assertIn(text, self.why, page)
            self.assertIsNone(r["security_score"])
            self.assertEqual(self.cov["not_checked"][0]["url"], self.url + "/a")

    def test_broken_link_file_and_other_site_do_not_matter(self):
        self.scan({"/": links("/gone", "/f.pdf", "/report", "https://other.invalid/x", "mailto:a@b.c", "/#top", "/out"),
                   "/report": (200, "%PDF", {"Content-Type": "application/pdf"}), "/out": (302, "", {"Location": "http://other.invalid/"})})
        self.assertEqual((self.cov["checked"], self.why), (1, ""))

    def test_login_page_is_not_the_whole_system(self):
        form = "<form method=post><input type=password name=p><input name=csrf></form>"
        self.scan({"/": (302, "", {"Location": "/login"}), "/login": form})
        self.assertIn("หน้าแรกเป็นหน้าเข้าสู่ระบบ", self.why)
        self.scan({"/": (302, "", {"Location": "/login"}), "/login": form}, auth_config={"type": "bearer", "token": "x"})
        self.assertIn("ใช้ไม่ได้", self.why)

    def test_sitemap_and_onclick(self):
        self.scan({"/": "hi<button onclick=\"location.href='/btn'\">x</button>", "/btn": "x", "/map": "x",
                   "/sitemap.xml": (200, f"<urlset><url><loc>{self.url}/map</loc></url></urlset>", {"Content-Type": "application/xml"})})
        self.assertEqual((self.cov["checked"], self.why), (3, ""))

    def test_time_limit(self):
        with mock.patch.object(eng, "MAX_CRAWL_SECONDS", -1):
            self.scan({"/": links("/a"), "/a": "x"})
        self.assertIn("หมดเวลา", self.why)

    def test_big_site_is_checked_in_full(self):
        names = [f"/p-{a}{b}" for a in "abcdefghijkl" for b in "abcdefghijkl"]
        r = self.scan({"/": links(*names), **dict.fromkeys(names, "x")})
        self.assertEqual((self.cov["checked"], self.why), (145, ""))
        self.assertIsNotNone(r["security_score"])
        self.assertEqual([p["url"] for p in r["attack_surface"]["crawled_pages"]][1:], [self.url + n for n in names])
        self.assertEqual(max(Site.seen.count(n) for n in names), 1)

    def test_site_that_limits_requests_is_left_alone(self):
        names = [f"/{c}" for c in "abcdefghijklmnopqrst"]
        self.scan({"/": links(*names), **dict.fromkeys(names, (429, "x"))})
        self.assertLessEqual(len([p for p in Site.seen if p in names]), crawler.PAGES_AT_ONCE)
        self.assertIn("เว็บจำกัดจำนวนคำขอ", self.why)

    def test_quick_is_the_first_page_only(self):
        r = self.scan({"/": links("/a"), "/a": "x"}, scan_profile="quick")
        self.assertNotIn("/a", Site.seen)
        self.assertIn("เฉพาะหน้าแรก", r["report"])

    # --- a real headless browser ---
    SHELL = "<html><body><div id=app></div><script src=/app.js></script></body></html>"

    def app(self, js):
        return {p: self.SHELL for p in ("/", "/one", "/two")} | {"/app.js": (200, js, {"Content-Type": "text/javascript"})}

    def test_single_page_app(self):
        js = ("const R=[{path:'/two'}];const p=location.pathname;document.getElementById('app').innerHTML="
              "p=='/'?'<a href=/one>one</a>':p=='/two'?'<form method=GET><input type=password name=p></form>':'<b>one</b>'")
        r = self.scan(self.app(js))
        self.assertEqual((self.cov["checked"], self.why), (3, ""))
        self.assertIn("HTTP GET", self.titles(r))

    def test_app_pages_open_side_by_side_and_every_browser_closes(self):
        made = []
        real = crawler.PageBrowser.__init__

        def init(b, *args, **kw):
            real(b, *args, **kw)
            made.append(b)
        names = [f"/{c}" for c in "abcdefgh"]
        js = "document.getElementById('app').innerHTML=" + repr("".join(f"<a href={n}>go</a>" for n in names))
        with mock.patch.object(crawler.PageBrowser, "__init__", init):
            self.scan({**self.app(js), **dict.fromkeys(names, self.SHELL)})
        self.assertEqual((self.cov["checked"], self.why), (9, ""))
        self.assertEqual(len(made), 1 + crawler.PAGES_AT_ONCE)
        self.assertFalse([b for b in made if b._browser or b._playwright])

    def test_app_with_buttons_only(self):
        self.scan(self.app("document.getElementById('app').innerHTML='<button>menu</button>'"))
        self.assertIn("หน้าจอที่ต้องกดปุ่ม", self.why)

    def test_app_that_sends_to_login(self):
        self.scan({**self.app("const p=location.pathname;if(p=='/one')location.replace('/login');"
                              "document.getElementById('app').innerHTML='<a href=/one>one</a>'"), "/login": "x"})
        self.assertIn("ต้องเข้าสู่ระบบ", self.why)

    def test_page_that_sends_visitors_home_is_not_a_pass(self):
        js = ("const p=location.pathname;if(p=='/admin'||p=='/home')history.replaceState({},'','/');"
              "document.getElementById('app').innerHTML='<a href=/admin>a</a><a href=/home>h</a>'")
        r = self.scan({**self.app(js), "/admin": self.SHELL, "/home": self.SHELL})
        self.assertIsNone(r["security_score"])
        self.assertEqual([(p["url"], p["reason"]) for p in self.cov["not_checked"]], [(self.url + "/admin", eng.SENT_HOME)])
        r = self.scan({"/": links("/admin", "/index.html"), **dict.fromkeys(("/admin", "/index.html"), (302, "", {"Location": "/"}))})
        self.assertIsNone(r["security_score"])
        self.assertEqual([p["url"] for p in self.cov["not_checked"]], [self.url + "/admin"])

    def test_browser_sends_credentials_to_the_site_only(self):
        port = self.server.server_port
        self.scan({**self.app(f"document.getElementById('app').innerHTML='<img src=http://localhost:{port}/pic>';fetch('/api/me')"),
                   "/": (200, self.SHELL, {"Content-Security-Policy": None})}, auth_config={"type": "apikey", "key": "X-Key", "value": "abc"})
        by_host = {h: {k for hh, k in Site.tokens if hh == h} for h, _ in Site.tokens}
        self.assertEqual(by_host, {f"127.0.0.1:{port}": {"abc"}, f"localhost:{port}": {None}})


if __name__ == "__main__":
    unittest.main()
