"""The k6 script offered by QA Performance, run with the real k6 against a small local site."""
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
from perf_script import ConfigError, build_script, clean_config, clean_dataset, limits, missing_data, stages  # noqa: E402

MODULE = (Path(__file__).resolve().parent.parent / "svelte-app/src/lib/k6Script.js").as_uri()
NODE, K6 = shutil.which("node"), shutil.which("k6")
CLOSED = "http://127.0.0.1:9"


def node(expr, arg):
    code = f"import * as m from {json.dumps(MODULE)};const a={json.dumps(arg)};process.stdout.write(JSON.stringify({expr}))"
    p = subprocess.run([NODE, "--input-type=module", "-e", code], capture_output=True, text=True, encoding="utf-8")
    if p.returncode:
        raise AssertionError(p.stderr)
    return json.loads(p.stdout)


def rule(metric, op, value, enabled=True):
    return {"enabled": enabled, "metric": metric, "operator": op, "value": value}


STANDARD = [rule("http_req_status_200", ">=", 90), rule("http_req_failed", "<=", 5), rule("http_req_duration_p95", "<=", 500)]
P95 = [rule("http_req_duration_p95", "<=", 500)]


def config(base, *apis, **kw):
    steps = [{"method": m, "path": p, "name": "ชื่อ 'x'\nบรรทัดสอง", **(rest[0] if rest else {})} for m, p, *rest in apis]
    return {"base_url": base, "steps": steps, "vus": 2, "duration": 2, "ramp_up": 0, "ramp_down": 1, "thresholds": STANDARD, **kw}


def script(cfg):
    return build_script(clean_config(cfg), clean_dataset(cfg.get("dataset")))


class Site(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    release = threading.Event()

    def log_message(self, *a):
        pass

    def go(self):
        with self.server.lock:
            self.server.hits.append((self.command, self.path))
            self.server.seen.append((self.path, self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode("utf-8"),
                                     self.headers.get("Authorization")))
            nth = len(self.server.hits)
        if self.path == "/hang":
            self.release.wait(60)
            self.close_connection = True
            return
        if self.path == "/slow":
            time.sleep(0.7)
        failed = self.path == "/err" or (self.path == "/p7" and nth % 7 == 0)
        self.send_response(500 if failed else {"/missing": 404, "/private": 401, "/to-login": 302}.get(self.path, 200))
        if self.path == "/to-login":
            self.send_header("Location", "/login")
        self.send_header("Content-Length", "0")
        self.end_headers()

    do_GET = do_POST = do_DELETE = go


class SiteServer(ThreadingHTTPServer):
    daemon_threads, block_on_close = True, False
    request_queue_size = 64  # the default of 5 refuses connections when every VU starts at once

    def handle_error(self, request, client_address):
        """k6 drops its connections when a run ends."""


class Generator(unittest.TestCase):
    def test_percentages_are_not_rounded(self):
        s = script(config("http://x.test", ("GET", "/"), thresholds=[rule("http_req_status_200", ">=", 99.9)]))
        self.assertIn('status_200: ["rate>=0.999"]', s)

    def test_unusable_settings_are_refused(self):
        ok = config("https://x.test/app/", ("GET", "/"))
        self.assertEqual(clean_config(ok)["base_url"], "https://x.test/app")
        for bad in ({"base_url": ""}, {"base_url": "x.test"}, {"base_url": "htp://x"}, {"base_url": "http://user:pw@x.test"}, {"vus": 0}, {"vus": -5},
                    {"vus": None}, {"vus": 1.5}, {"vus": True}, {"vus": limits()["max_vus"] + 1}, {"duration": ""}, {"duration": 0},
                    {"duration": limits()["max_seconds"]}, {"ramp_up": None}, {"ramp_down": -1}, {"steps": []},
                    {"steps": [{"method": "TRACE", "path": "/"}]}, {"steps": [{"method": "GET", "path": "//evil.test/x"}]},
                    {"steps": [{"method": "GET", "path": "/", "headers": {"X-A": "1\r\nX-B: 2"}}]},
                    {"thresholds": [rule("http_req_failed", "<=", None)]}, {"thresholds": [rule("http_req_failed", "<=", 101)]},
                    {"thresholds": [rule("x']}; evil()//", "<=", 1)]}, {"thresholds": [rule("http_req_failed", "<=1'];//", 1)]}):
            with self.subTest(bad), self.assertRaises(ConfigError):
                clean_config({**ok, **bad})

    def test_switched_off_rules_are_ignored(self):
        self.assertEqual(clean_config(config("http://x.test", ("GET", "/"), thresholds=[rule("http_req_failed", "<=", None, False)]))["thresholds"], [])

    def test_load_shapes_keep_the_total_time(self):
        for kind in ("smoke", "load", "stress", "spike", "soak"):
            for vus, dur in ((1, 1), (3, 4), (4, 4), (10, 5), (200, 61)):
                got = stages(clean_config(config("http://x.test", ("GET", "/"), test_type=kind, vus=vus, duration=dur, ramp_up=7, ramp_down=3)))
                with self.subTest(kind=kind, vus=vus, dur=dur):
                    self.assertEqual(sum(s for s, _ in got), dur + 10)
                    self.assertEqual(max(u for _, u in got), vus)
                    self.assertTrue(all(s >= 0 for s, _ in got))

    def test_login_headers_never_reach_the_script(self):
        s = script(config("http://x.test", ("GET", "/", {"headers": {"Authorization": "Bearer SECRET", "Cookie": "SECRET", "X-Ok": "1"}})))
        self.assertNotIn("SECRET", s)
        self.assertIn("X-Ok", s)

    def test_missing_data_is_named(self):
        cfg = clean_config(config("http://x.test", ("GET", "/users/{user-id}?q={{q}}")))
        self.assertEqual(missing_data(cfg, {}), ["user_id", "q"])
        self.assertEqual(missing_data(cfg, clean_dataset({"columns": ["user_id", "q"], "rows": [{"user_id": "1", "q": "a"}, {"user_id": " ", "q": "b"}]})), ["user_id"])
        self.assertEqual(missing_data(cfg, clean_dataset({"columns": ["user_id", "q"], "rows": [{"user_id": 1, "q": "a"}]})), [])


@unittest.skipUnless(NODE, "node is not installed")
class PageHelpers(unittest.TestCase):
    def test_spectra_itself_is_never_suggested(self):
        suggest = lambda url: node("m.suggestedBaseUrl(a, 'https://spectra.test')", url)
        self.assertEqual(suggest("https://shop.test/app/"), "https://shop.test/app")
        for url in ("http://localhost:5173", "https://spectra.test/x", "", None):
            self.assertEqual(suggest(url), "")

    def test_old_broken_scripts_are_recognised(self):
        self.assertTrue(node("m.isBrokenLegacyScript(a)", "http.get('${BASE_URL}/api')"))
        self.assertFalse(node("m.isBrokenLegacyScript(a)", script(config("http://x.test", ("GET", "/")))))


DATA = {"columns": ["id", "name"], "rows": [{"id": "ก/1", "name": 'ส"ม\\ชาย'}, {"id": "2", "name": "b\nc"}, {"id": "3", "name": "d"}]}


@unittest.skipUnless(K6, "k6 is required")
class RealRuns(unittest.TestCase):
    """name -> (config, extra k6 arguments, should pass). All cases run once, side by side, each on its own site."""
    CASES = {
        "hang": (lambda u: config(u, ("GET", "/hang")), [], False),  # about 30 s, so it starts first
        "ok": (lambda u: config(u, ("GET", "/ok")), [], True),
        "scenario": (lambda u: config(u, ("GET", "/ok"), ("POST", "/ok"), ("DELETE", "/ok")), [], True),
        "http_500": (lambda u: config(u, ("GET", "/err")), [], False),
        "slow": (lambda u: config(u, ("GET", "/slow")), [], False),
        "slow_status_only": (lambda u: config(u, ("GET", "/slow"), thresholds=STANDARD[:1]), [], True),
        "one_in_seven_fails": (lambda u: config(u, ("GET", "/p7"), vus=10, thresholds=STANDARD[:1]), [], False),
        "closed": (lambda u: config(CLOSED, ("GET", "/ok")), [], False),
        "closed_p95_only": (lambda u: config(CLOSED, ("GET", "/ok"), thresholds=P95), [], False),
        "closed_no_rules": (lambda u: config(CLOSED, ("GET", "/ok"), thresholds=[]), [], False),
        # everything fails: never a pass, whatever rules are left
        "http_500_p95_only": (lambda u: config(u, ("GET", "/err"), thresholds=P95), [], False),
        "http_500_no_rules": (lambda u: config(u, ("GET", "/err"), thresholds=[]), [], False),
        "http_404_no_rules": (lambda u: config(u, ("GET", "/missing"), thresholds=[]), [], False),
        # some fail: only the user's own rules decide
        "partial_p95_only": (lambda u: config(u, ("GET", "/p7"), vus=10, thresholds=P95), [], True),
        "partial_no_rules": (lambda u: config(u, ("GET", "/p7"), vus=10, thresholds=[]), [], True),
        # a redirect (usually to the login page) is not a success
        "redirect": (lambda u: config(u, ("GET", "/to-login")), [], False),
        "wanted_401": (lambda u: config(u, ("GET", "/private", {"expected_status": [401]}), thresholds=STANDARD[1:]), [], True),
        "data": (lambda u: config(u, ("POST", "/item/{id}", {"body": '{"name": "{{name}}", "n": 1}'}), dataset=DATA), ["-e", "AUTH=Bearer t0k"], True),
        "stress": (lambda u: config(u, ("GET", "/ok"), test_type="stress", vus=8, duration=4), [], True),
        "spike": (lambda u: config(u, ("GET", "/ok"), test_type="spike", vus=10, duration=5), [], True),
        "env_override": (lambda u: config(CLOSED, ("GET", "/ok")), ["-e", "BASE_URL={url}"], True),
    }

    @classmethod
    def setUpClass(cls):
        cls.tmp, cls.seen = tempfile.TemporaryDirectory(), {}
        with ThreadPoolExecutor(4) as pool:
            cls.results = dict(zip(cls.CASES, pool.map(cls.run_case, cls.CASES)))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @classmethod
    def run_case(cls, name):
        make, args, _ = cls.CASES[name]
        site = SiteServer(("127.0.0.1", 0), Site)
        site.hits, site.seen, site.lock = [], [], threading.Lock()
        threading.Thread(target=site.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{site.server_port}"
        try:
            path, summary = Path(cls.tmp.name, f"{name}.js"), Path(cls.tmp.name, f"{name}.json")
            path.write_text(script(make(url)), encoding="utf-8")
            p = subprocess.run([K6, "run", "--quiet", "--no-color", "--address", "127.0.0.1:0", "--summary-export", str(summary),
                                *[a.format(url=url) for a in args], str(path)],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
            metrics = json.loads(summary.read_text(encoding="utf-8"))["metrics"] if summary.exists() else {}
            cls.seen[name] = list(site.seen)
            return p.returncode, list(site.hits), metrics, p.stdout + p.stderr
        finally:
            site.shutdown()
            site.server_close()

    def test_pass_and_fail_are_right(self):
        for name, (_, _, passes) in self.CASES.items():
            code, _, _, out = self.results[name]
            with self.subTest(name):
                self.assertEqual(code, 0 if passes else 99, out[-1500:])  # 99 = thresholds crossed

    def test_every_request_reaches_the_site(self):
        for name in ("ok", "scenario", "env_override"):
            _, hits, metrics, _ = self.results[name]
            with self.subTest(name):
                self.assertGreater(len(hits), 0)
                self.assertEqual(metrics["http_reqs"]["count"], len(hits))

    def test_scenario_sends_each_method(self):
        self.assertEqual({m for m, _ in self.results["scenario"][1]}, {"GET", "POST", "DELETE"})

    def test_every_row_is_sent_intact_with_the_login(self):
        seen = self.seen["data"]
        self.assertEqual({(unquote(p), json.loads(b)["name"]) for p, b, _ in seen}, {(f"/item/{r['id']}", r["name"]) for r in DATA["rows"]})
        self.assertEqual({a for _, _, a in seen}, {"Bearer t0k"})
        self.assertEqual({a for _, _, a in self.seen["ok"]}, {None})

    def test_redirects_are_not_followed(self):
        self.assertEqual({p for _, p in self.results["redirect"][1]}, {"/to-login"})

    def test_status_rate_counts_only_the_status(self):
        self.assertEqual(self.results["slow_status_only"][2]["status_200"]["value"], 1)
        _, hits, metrics, _ = self.results["one_in_seven_fails"]
        self.assertAlmostEqual(metrics["status_200"]["value"], 1 - (len(hits) // 7) / len(hits), places=6)

    def test_hung_requests_are_counted_as_failed(self):
        self.assertEqual(self.results["hang"][2]["http_req_failed"]["value"], 1)


if __name__ == "__main__":
    unittest.main()
