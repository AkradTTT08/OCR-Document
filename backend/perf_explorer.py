"""QA Performance: an agent that opens the project's site in a browser with Spectra's Chrome extension, opens the
menus one by one, and records which menu calls which API. It then suggests which APIs to test, and how.

It opens menus as a visitor does. It never saves, deletes or approves: such menus are skipped, and requests that
would change data are stopped before they leave the browser.
"""
from __future__ import annotations

import base64
import logging
import os
import re
import shutil
import tempfile
import threading
import time
import uuid
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit

import perf_planner as planner
import perf_store as store
from perf_script import WRITE_METHODS, ConfigError, clean_config, limits, variables_of
from web_page_crawler import _FILE_EXT, _ID_VALUE, may_change_data

logger = logging.getLogger(__name__)

EXTENSION_DIR = Path(__file__).resolve().parent.parent / "chrome-extension"
COLLECTION_FORMAT = "Spectra Menu Agent"
START_MENU, LOGIN_MENU = "เริ่มใช้งาน (หน้าแรก)", "เข้าสู่ระบบ"
MAX_MENUS, MAX_SECONDS, LOGIN_WAIT = 80, 1200, 300
SLOW_MS, STEPS_PER_TEST, STRESS_TESTS, IDS_KEPT = 1000, 5, 3, 50

_ACTION_LABEL = re.compile(r"^\W*(?:(?:save|send|submit|upload|import|export|download|print|confirm|create|add|new|start|run|sync|reset|clear)\b"
                           r"|บันทึก|ส่ง|อัปโหลด|นำเข้า|ดาวน์โหลด|พิมพ์|ยืนยัน|สร้าง|เพิ่ม|เริ่ม|รัน|รีเซ็ต|ล้าง)", re.I)
_WRITE_WORD = re.compile(r"(?:^|[/_\-.])(?:create|save|add|insert|update|edit|submit|upload|import|send|upsert|store|register)", re.I)
_READ_WORD = re.compile(r"search|query|list|filter|find|lookup|fetch|(?:^|[/_\-.])get|count", re.I)
_SECRET = re.compile(r"pass(?:word|wd)?|pwd|token|secret|api_?key|authorization|credential|session|signature|^sig$|^key$|^otp$|^pin$|^code$", re.I)
_CHANGING_PARAM = re.compile(r"^(?:_|t|ts|cb|r|rnd|random|nocache|timestamp|cachebuster)$", re.I)
_TWO_PART_TLD = re.compile(r"\.(?:co|or|go|ac|in|com|net|org|gov|edu)\.[a-z]{2}$")
_JOBS: Dict[str, dict] = {}
_LOCK = threading.Lock()


class _Stopped(Exception):
    pass


class ExploreError(RuntimeError):
    """Exploring cannot go on (Thai message for the user)."""


# --- reading what the extension captured --------------------------------------------------------

def origin(url: str) -> str:
    u = urlsplit(url)
    return f"{u.scheme}://{u.netloc}".lower()


def _family(host: str) -> str:
    """'api.shop.co.th' -> 'shop.co.th': hosts of the same owner."""
    host = (host or "").lower()
    if re.fullmatch(r"[\d.]+|\[?[0-9a-f:]+\]?|[^.]+", host):
        return host
    return ".".join(host.split(".")[-3 if _TWO_PART_TLD.search(host) else -2:])


def _shape(path: str) -> List[str]:
    return ["*" if "{{" in s else s for s in path.split("?")[0].strip("/").split("/")]


def template(method: str, path: str, known: List[dict]) -> Tuple[str, Dict[str, str], Optional[dict]]:
    """(path with {{variables}} for its IDs, the values seen, the documented API it is)."""
    segs = path.strip("/").split("/")
    best = None
    for a in known:
        shape = _shape(a["path"]) if a["method"] == method and not a["guessed"] else []
        if len(shape) == len(segs) and all(k == s or k == "*" and re.search(r"\d", s) for k, s in zip(shape, segs)):
            if best is None or shape.count("*") < _shape(best["path"]).count("*"):
                best = a
    if best:
        values = {}
        for want, got in zip(best["path"].split("?")[0].strip("/").split("/"), segs):
            m = re.fullmatch(r"\{\{\s*(\w+)\s*\}\}", want)
            if m:
                values[m[1]] = unquote(got)
        if len(values) == _shape(best["path"]).count("*"):
            return best["path"].split("?")[0], values, best
    out, values = [], {}
    for i, s in enumerate(segs):
        if not _ID_VALUE.fullmatch(s):
            out.append(s)
            continue
        base = re.sub(r"\W+", "_", segs[i - 1] if i else "", flags=re.A).strip("_").lower()
        base = f"{base}_id" if re.match(r"[a-z]", base) else "id"
        name, n = base, 2
        while name in values:
            name, n = f"{base}{n}", n + 1
        values[name] = unquote(s)
        out.append("{{%s}}" % name)
    return "/" + "/".join(out), values, None


def clean_query(query: str) -> str:
    """The query without login values and values that differ every time."""
    return urlencode([(k, v) for k, v in parse_qsl(query, keep_blank_values=True) if not _SECRET.search(k) and not _CHANGING_PARAM.match(k)])[:1500]


def clean_body(body: str) -> str:
    """The JSON body, or '' when it holds anything that looks like a login value."""
    import json
    try:
        data = json.loads(body) if body else None
    except ValueError:
        return ""

    def secret(v: Any) -> bool:
        if isinstance(v, dict):
            return any(_SECRET.search(str(k)) or secret(x) for k, x in v.items())
        return isinstance(v, list) and any(map(secret, v))
    return "" if not isinstance(data, (dict, list)) or secret(data) else body.replace("{{", "{ {")


def summarize(captured: List[dict], site: str, sites: List[str], known: List[dict]) -> Tuple[List[dict], List[str]]:
    """(every API once, with the menus that called it; other hosts that were left out)."""
    own = {origin(s) for s in [site, *sites]}
    family = {_family(urlsplit(o).hostname) for o in own}
    apis: Dict[str, dict] = {}
    others = Counter()
    called = {c.get("menu") for c in captured if c.get("type") == "xmlhttprequest"}
    for c in captured:
        u, method, status = urlsplit(c.get("url") or ""), str(c.get("method") or "GET").upper(), int(c.get("statusCode") or 0)
        if u.scheme not in ("http", "https") or method in ("OPTIONS", "HEAD") or _FILE_EXT.search(u.path):
            continue
        is_page = c.get("type") != "xmlhttprequest"
        if is_page and (c.get("type") != "main_frame" or c.get("menu") in called or 300 <= status < 400):
            continue  # a page itself counts only when the server builds it, without any API
        if origin(c["url"]) not in own and _family(u.hostname) not in family:
            others[u.hostname] += 1
            continue
        path, values, doc = template(method, u.path or "/", known)
        key = planner.api_key(method, path)
        a = apis.setdefault(f"{origin(c['url'])} {key}", {
            "key": key, "method": method, "path": path, "origin": origin(c["url"]), "name": (doc or {}).get("name") or f"{method} {path}",
            "query": "", "body": "", "menus": {}, "statuses": Counter(), "ms": [], "ids": {n: [] for n in values}, "page": is_page,
            "page_url": str(c.get("pageUrl") or "").split("?")[0][:500], "order": len(apis)})
        a["menus"][c["menu"]] = a["menus"].get(c["menu"], 0) + 1
        a["statuses"][str(status)] += 1
        if status < 400:
            a["query"] = a["query"] or clean_query(u.query)
            a["body"] = a["body"] or clean_body(c.get("body") or "")
            a["ms"].append(int(c.get("durationMs") or 0))
            row = tuple(values.values())
            if row and row not in a.setdefault("rows", []) and len(a["rows"]) < IDS_KEPT:
                a["rows"].append(row)
    for a in apis.values():
        a["avg_ms"] = round(sum(a["ms"]) / len(a["ms"])) if a["ms"] else None
        a["bad"] = next((s for s in a["statuses"] if int(s) >= 400 or s == "0"), "")
    return sorted(apis.values(), key=lambda a: a["order"]), [h for h, _ in others.most_common(12)]


# --- which APIs to test, and how ----------------------------------------------------------------

def reads_only(a: dict) -> bool:
    return a["method"] == "GET" or a["method"] == "POST" and bool(_READ_WORD.search(a["path"].rsplit("/", 1)[-1])) and bool(a["body"])


def advise(apis: List[dict], menus: List[str]) -> None:
    """Sets a['advice']: which kind of test fits the API and why, judged only by what was seen."""
    real = [m for m in menus if m != LOGIN_MENU]
    for a in apis:
        n, ms = len([m for m in a["menus"] if m != LOGIN_MENU]), a["avg_ms"]
        speed = f"ตอบใน {ms:,} ms ตอนมีผู้ใช้คนเดียว" if ms is not None else ""
        a["shared"] = len(real) >= 4 and n >= max(3, 0.6 * len(real))
        if set(a["menus"]) == {LOGIN_MENU}:
            test, why = "", "ใช้ตอนล็อกอิน ต้องเตรียมบัญชีทดสอบหลายบัญชีก่อน จึงไม่ได้สร้างการทดสอบให้"
        elif a["bad"]:
            test, why = "", f"ยังไม่ควรเลือก: ตอบ HTTP {a['bad']} ตอนเปิดเมนู ควรให้ทีมตรวจก่อน"
        elif not reads_only(a):
            test, why = "", f"ไม่เลือกให้: {a['method']} อาจเปลี่ยนข้อมูลทุกครั้งที่ยิง"
        elif a["shared"]:
            test, why = "load", f"ควรทดสอบ: {n} จาก {len(real)} เมนูเรียกเส้นนี้ จึงรับโหลดมากที่สุด {speed}"
        elif ms is not None and ms >= SLOW_MS:
            test, why = "stress", f"ควรทดสอบ: ช้าตั้งแต่ใช้คนเดียว {speed}"
        else:
            test, why = "load", f"ทดสอบรวมกับเมนู {speed}"
        a["advice"] = {"test": test, "why": why.strip()}


def _test(menu: str, name: str, priority: str, reason: str, apis: List[dict], kind: str, vus: int, seconds: int) -> dict:
    cap = limits()
    steps = [{"method": a["method"], "path": planner.with_query(a), "name": a["name"], "body": a["body"]} for a in apis]
    config = clean_config({
        "base_url": apis[0]["origin"], "test_type": kind, "vus": min(vus, cap["max_vus"]), "ramp_up": min(10, cap["max_seconds"] // 4),
        "duration": max(1, min(seconds, cap["max_seconds"] // 2)), "ramp_down": min(5, cap["max_seconds"] // 8), "steps": steps,
        "thresholds": [{"metric": "http_req_duration_p95", "operator": "<=", "value": 2000, "source": "agent"},
                       {"metric": "http_req_failed", "operator": "<=", "value": 1, "source": "agent"}]}, draft=True)
    # IDs that the pages really used. Two APIs with the same variable must both know the value: the first one's is used.
    columns: Dict[str, List[str]] = {}
    for a in apis:
        for i, var in enumerate(a["ids"]):
            columns.setdefault(var, [r[i] for r in a.get("rows") or []])
    used = {k: v for k, v in columns.items() if v and k in variables_of(config["steps"])}
    size = max(map(len, used.values()), default=0)
    rows = [{k: v[i % len(v)] for k, v in used.items()} for i in range(size)]
    return {"menu": menu, "name": name, "priority": priority, "reason": reason, "evidence": [], "config": config,
            "dataset": {"columns": list(used), "rows": rows, "fields": planner._fields_for(variables_of(config["steps"]), [])}}


def suggest_tests(apis: List[dict], menus: List[str], login_note: str = "") -> List[dict]:
    good = [a for a in apis if a["advice"]["test"]]
    note = f" {login_note}" if login_note else ""
    tests = []

    def add(menu, name, priority, reason, chosen, kind, vus, seconds):
        by_origin = Counter(a["origin"] for a in chosen)
        chosen = [a for a in chosen if a["origin"] == by_origin.most_common(1)[0][0]] if chosen else []
        if chosen:
            try:
                tests.append(_test(menu, name, priority, reason + note, chosen, kind, vus, seconds))
            except ConfigError as e:
                logger.warning("Suggested test '%s' skipped: %s", name, e)

    shared = [a for a in good if a["shared"]]
    add("ทุกเมนู (ส่วนกลาง)", "API ที่ทุกเมนูเรียกร่วมกัน", "high",
        f"Agent พบว่าเมนูส่วนใหญ่เรียก API {min(len(shared), STEPS_PER_TEST)} เส้นนี้ทุกครั้งที่เปิด ถ้าช้าจะกระทบทั้งระบบ",
        sorted(shared, key=lambda a: -len(a["menus"]))[:STEPS_PER_TEST], "load", 20, 60)
    slow = sorted((a for a in good if a["advice"]["test"] == "stress"), key=lambda a: -(a["avg_ms"] or 0))[:STRESS_TESTS]
    for a in slow:
        add(next(m for m in a["menus"] if m != LOGIN_MENU), f"หาจุดที่รับไม่ไหว: {a['method']} {a['path']}"[:200], "high",
            f"Agent เปิดเมนูคนเดียวแล้ว API นี้ใช้เวลา {a['avg_ms']:,} ms ซึ่งช้าอยู่แล้ว จึงควรรู้ว่ารับผู้ใช้ได้กี่คน", [a], "stress", 20, 80)
    for m in menus:
        own = [a for a in good if m in a["menus"] and not a["shared"]]
        if all(a in slow for a in own):
            continue  # already covered by the stress test
        slowest = max((a["avg_ms"] or 0 for a in own), default=0)
        picked = sorted(sorted(own, key=lambda a: -(a["avg_ms"] or 0))[:STEPS_PER_TEST], key=lambda a: a["order"])
        left = f" (เลือกเส้นที่ช้าที่สุดจาก {len(own)} เส้น)" if len(own) > len(picked) else ""
        add(m, f"เปิดเมนู {m} พร้อมกันหลายคน"[:200], "high" if slowest >= SLOW_MS else "medium",
            f"Agent เปิดเมนูนี้แล้วเห็นการเรียก API {len(picked)} เส้นนี้{left} เส้นที่ช้าสุดใช้ {slowest:,} ms", picked, "load", 10, 30)
    return tests


# --- the browser --------------------------------------------------------------------------------

_MENUS_JS = r"""(want) => {
  const NAV = 'nav, aside, [role=navigation], [role=menu], [role=menubar], [role=tree], [class*=sidebar i], [class*=side-bar i], [class*=sidenav i],'
    + '[class*=sider i], [class*=navbar i], [class*=nav-menu i], [class*=main-menu i], [class*=menu-list i], #menu, #sidebar, #nav';
  const ITEM = 'a, button, summary, [role=menuitem], [role=treeitem], [role=button], [class*=submenu-title i]';
  const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden'; };
  const text = e => { for (const t of [e.innerText || e.textContent, e.getAttribute('aria-label'), e.title]) {
      const line = String(t || '').split('\n').map(x => x.replace(/\s+/g, ' ').trim()).find(x => /[A-Za-z\u0E00-\u0E7F]{2}/.test(x)); if (line) return line; } return ''; };
  let items = [...document.querySelectorAll(NAV)].flatMap(n => [...n.querySelectorAll(ITEM)]);
  if (!items.some(e => vis(e) && text(e))) items = [...document.querySelectorAll('a[href]')];
  items = [...new Set(items)].filter(e => !e.querySelector(ITEM) && !e.closest('form') && !e.disabled);
  const seen = new Map(), out = [];
  for (const e of items) {
    const label = text(e);
    if (!label || label.length > 80) continue;
    const a = e.closest('a[href]'), raw = a ? a.getAttribute('href') : '';
    const href = raw && !/^(#|javascript:)?$/i.test(raw) && !/^javascript:/i.test(raw) ? a.href : '';
    const own = e.closest('li'), up = own && own.parentElement && own.parentElement.closest('li');
    const head = up && [...up.children].find(c => !c.contains(e) && text(c));
    const parent = head ? text(head) : '';
    const base = JSON.stringify([parent, label, href]), n = seen.get(base) || 0;
    seen.set(base, n + 1);
    const key = base + n;
    if (want) { if (want === key) return e; continue; }
    out.push({ key, label, href, parent, visible: vis(e), button: (e.tagName === 'BUTTON' || e.getAttribute('role') === 'button') && !e.hasAttribute('aria-expanded') && !e.hasAttribute('aria-haspopup'), download: !!(a && a.hasAttribute('download')) });
  }
  return want ? null : out;
}"""
_LOGIN_FIELD = 'input[type="password"]'


def skip_reason(item: dict, site: str) -> str:
    """Why this menu must not be opened, or ''."""
    href = item["href"]
    if href:
        u = urlsplit(href)
        if u.scheme not in ("http", "https"):
            return "ไม่ใช่หน้าเว็บ"
        if _family(u.hostname) != _family(urlsplit(site).hostname):
            return "ลิงก์ไปเว็บอื่น"
        if item["download"] or _FILE_EXT.search(u.path):
            return "เป็นไฟล์ดาวน์โหลด"
    if may_change_data(href, item["label"]) or not href and item["button"] and _ACTION_LABEL.search(item["label"]):
        return "อาจเปลี่ยนข้อมูลหรือออกจากระบบ"
    return ""


def must_block(method: str, url: str, body: bytes = b"") -> bool:
    """Whether a request a menu sends by itself could change data."""
    path = urlsplit(url).path
    if method in ("PUT", "PATCH", "DELETE"):
        return True
    if method != "POST":
        return False
    if re.search(rb'"query"\s*:\s*"\s*mutation\b', body or b""):
        return True
    return may_change_data(url) or bool(_WRITE_WORD.search(path.rsplit("/", 1)[-1]) and not _READ_WORD.search(path.rsplit("/", 1)[-1]))


class Explorer:
    def __init__(self, job: dict, site: str, options: dict):
        self.job, self.site, self.o = job, site, options
        self.captured: List[dict] = []
        self.menu = ""
        self.guarding = False
        self.blocked: Dict[Tuple[str, str], str] = {}
        self.inflight: set = set()
        self.last_request = 0.0
        self.hosts_ok: Dict[str, bool] = {}
        self.bearer = False
        self.deadline = 0.0

    # -- plumbing

    def check(self) -> None:
        if self.job.get("stop"):
            raise _Stopped("ผู้ใช้กดหยุด")
        if self.deadline and time.time() > self.deadline:
            raise _Stopped(f"ครบเวลา {MAX_SECONDS // 60} นาที")

    def _guard(self, route) -> None:
        from agent_playwright_automation import validate_navigation_url
        r = route.request
        if r.url.startswith(("data:", "blob:")) and r.resource_type != "document":
            return route.continue_()
        place = origin(r.url)
        if place not in self.hosts_ok:
            try:
                validate_navigation_url(place)
                self.hosts_ok[place] = True
            except ValueError:
                self.hosts_ok[place] = False
        if not self.hosts_ok[place]:
            return route.abort("blockedbyclient")
        if self.guarding:
            leaves = r.method == "GET" and r.is_navigation_request() and may_change_data(r.url)
            if leaves or must_block(r.method, r.url, r.post_data_buffer or b""):
                self.blocked.setdefault((r.method, urlsplit(r.url).path), self.menu)
                return route.abort("blockedbyclient")
        route.continue_()

    def _on_request(self, r) -> None:
        if r.resource_type in ("xhr", "fetch", "document"):
            self.last_request = time.time()
            self.inflight.add(r)
            if r.resource_type != "document" and "authorization" in r.headers:
                self.bearer = True

    def _extension(self):
        found = [w for w in self.context.service_workers if w.url.endswith("/background.js")]
        return found[0] if found else self.context.wait_for_event("serviceworker", timeout=15000)

    def record(self, menu: Optional[str], keep_body: bool = True) -> List[dict]:
        """What the extension captured since the last call; from now on it records under this menu."""
        for attempt in (1, 2):
            try:
                found = self._extension().evaluate("([menu, body]) => agentNextMenu(menu, body)", [menu, keep_body])
                break
            except Exception:
                if attempt == 2:
                    raise ExploreError("Chrome Extension ของ Spectra ไม่ทำงานในเบราว์เซอร์ของ Agent กรุณาลองใหม่")
                self.page.wait_for_timeout(500)
        self.menu = menu or ""
        self.captured += found
        return found

    def settle(self, longest: float = 10.0) -> None:
        """Until the page has stopped calling APIs for half a second."""
        end, calm = time.time() + longest, time.time() + 0.8
        while time.time() < end:
            self.check()
            self.page.wait_for_timeout(120)
            if not self.inflight and time.time() - self.last_request > 0.5 and time.time() > calm:
                return
        self.inflight.clear()  # a request that never ends must not slow every next menu

    def shot(self) -> None:
        try:
            data = self.page.screenshot(type="jpeg", quality=45, scale="css", timeout=4000, animations="disabled")
            self.job["shot"] = "data:image/jpeg;base64," + base64.b64encode(data).decode()
            self.job["shot_no"] = self.job.get("shot_no", 0) + 1
        except Exception:
            pass

    def login_shown(self) -> bool:
        return self.page.locator(_LOGIN_FIELD).first.is_visible()

    # -- steps

    def login(self) -> None:
        from agent_test_data import LoginError, _login
        self.guarding = False
        if self.o["by_hand"]:
            self.page.goto(self.site, wait_until="domcontentloaded", timeout=45000)
            self.job.update(status="waiting_login", step="รอคุณล็อกอินในหน้าต่างเบราว์เซอร์ที่เปิดขึ้น แล้วกลับมากด “ล็อกอินแล้ว”")
            end = time.time() + LOGIN_WAIT
            while not self.job.get("logged_in"):
                self.check()
                if time.time() > end or self.page.is_closed():
                    raise ExploreError("ไม่ได้ยืนยันการล็อกอินภายใน 5 นาที หรือหน้าต่างถูกปิด กรุณาเริ่มใหม่")
                self.page.wait_for_timeout(300)
            self.job["status"] = "running"
            return
        self.job["step"] = "กำลังเปิดเว็บและล็อกอินด้วยบัญชีทดสอบ" if self.o["username"] else "กำลังเปิดเว็บ"
        try:
            if self.o["username"]:
                _login(self.page, self.site, self.o["username"], self.o["password"])
            else:
                self.page.goto(self.site, wait_until="domcontentloaded", timeout=45000)
        except LoginError:
            raise ExploreError("ล็อกอินด้วยบัญชีทดสอบไม่สำเร็จ กรุณาตรวจชื่อผู้ใช้และรหัสผ่าน หรือเลือกล็อกอินเองในหน้าต่างเบราว์เซอร์") from None

    def start_page(self) -> None:
        self.settle()
        if self.login_shown():
            raise ExploreError("เว็บนี้ต้องล็อกอินก่อน กรุณาใส่บัญชีทดสอบ หรือเลือกล็อกอินเองในหน้าต่างเบราว์เซอร์")
        self.home = self.page.url

    def read_menus(self) -> List[dict]:
        for _ in range(3):
            try:
                return self.page.evaluate(_MENUS_JS, None)
            except Exception:  # the page was changing
                self.page.wait_for_timeout(500)
        return []

    def _click(self, item: dict) -> bool:
        el = self.page.evaluate_handle(_MENUS_JS, item["key"]).as_element()
        if not el or not el.is_visible():
            return False
        try:
            el.click(timeout=4000)
        except Exception:  # often an open dialog on top
            self.page.keyboard.press("Escape")
            self.page.wait_for_timeout(300)
            try:
                el.click(timeout=3000)
            except Exception:
                return False
        return True

    def open(self, item: dict) -> None:
        if self._click(item):
            return
        by = item.get("revealed_by")
        if by and self._click(by):
            self.page.wait_for_timeout(500)
            if self._click(item):
                return
        if not item["href"]:
            self.page.goto(self.home, wait_until="domcontentloaded", timeout=30000)
            self.settle()
            self.record(item["name"])  # calls of the start page do not belong to this menu
            self.captured = [c for c in self.captured if c.get("menu") != item["name"]]
            if by:
                self._click(by)
                self.page.wait_for_timeout(500)
            if self._click(item):
                return
            raise ExploreError("หาเมนูนี้บนหน้าจอไม่เจอ")
        self.page.goto(item["href"], wait_until="domcontentloaded", timeout=30000)

    def press_search(self) -> None:
        """Many menus call their API only after Search is pressed."""
        button = self.page.get_by_role("button", name=re.compile(r"^\s*(?:ค้นหา|ค้นหาข้อมูล|search)\s*$", re.I)).first
        try:
            if button.is_visible() and button.is_enabled():
                button.click(timeout=3000)
                self.settle()
        except _Stopped:
            raise
        except Exception:
            pass

    def visit(self, item: dict, row: dict) -> None:
        """Opens one menu and fills in its row of the report."""
        before_url, before = self.page.url, {m["key"] for m in self.items_now if m["visible"]}
        self.record(item["name"])
        pages = list(self.context.pages)
        self.open(item)
        self.settle()
        if len(self.context.pages) > len(pages):  # it opened in a new tab: the extension records that tab too
            self.page.wait_for_timeout(1500)
            for extra in [p for p in self.context.pages if p not in pages]:
                extra.close()
        if self.login_shown():
            self.record(LOGIN_MENU, False)
            self.login()
            self.start_page()
            raise ExploreError("เว็บพากลับไปหน้าล็อกอิน บัญชีนี้อาจไม่มีสิทธิ์เปิดเมนูนี้")
        found = self.record(item["name"])
        if self.o["press_search"] and (found or self.page.url != before_url):  # not when only a group opened
            self.press_search()
            found = found + self.record(item["name"])
        url = self.page.url
        self.items_now = self.read_menus()
        for m in self.items_now:
            if m["key"] not in before and m["visible"]:
                self.queue_item(m, item)
        calls = [c for c in found if c.get("type") == "xmlhttprequest"]
        revealed = any(m["visible"] and m["key"] not in before for m in self.items_now)
        self.shot()
        if not calls and url == before_url and revealed:
            row["status"] = "group"
        elif url.rstrip("/") == self.home.rstrip("/") and not self.home_name:
            # the menu of the page that was open at the start: those calls are its own
            self.home_name = item["name"]
            row.update(status="done", apis=max(self.home_calls, len({(c["method"], urlsplit(c["url"]).path) for c in calls})), url=url.split("?")[0][:500])
        else:
            own = {(c["method"], urlsplit(c["url"]).path) for c in calls}
            row.update(status="done", apis=len(own), url=url.split("?")[0][:500])
        if _family(urlsplit(url).hostname) != _family(urlsplit(self.site).hostname):
            row["note"] = "พาไปเว็บอื่น"
            self.page.goto(self.home, wait_until="domcontentloaded", timeout=30000)
            self.settle()

    def queue_item(self, m: dict, revealed_by: Optional[dict] = None) -> None:
        address = m["href"] or m["key"]
        if m["key"] in self.known or address in self.addresses:
            return
        self.known.add(m["key"])
        self.addresses.add(address)
        parent = m["parent"] or (revealed_by["label"] if revealed_by else "")
        name = f"{parent} > {m['label']}" if parent and parent != m["label"] else m["label"]
        n = sum(r["menu"] == name or r["menu"].startswith(f"{name} (") for r in self.job["menus"])
        name = planner._clean_name(f"{name} ({n + 1})" if n else name)
        item, why = {**m, "name": name, "revealed_by": revealed_by}, skip_reason(m, self.site)
        row = {"menu": name, "status": "skipped" if why else "pending", "apis": 0, "note": why}
        self.job["menus"].append(row)
        if not why:
            self.queue.append((item, row))

    def explore(self) -> None:
        self.known, self.addresses, self.queue, self.home_name = set(), set(), [], ""
        self.record(LOGIN_MENU, False)
        self.login()
        self.start_page()
        # Opened again, so that the APIs every session starts with are not mixed with those of signing in
        self.record(START_MENU)
        self.guarding = True
        self.deadline = time.time() + MAX_SECONDS
        self.page.goto(self.home, wait_until="domcontentloaded", timeout=30000)
        self.settle()
        if self.login_shown():  # the login lives in the page's memory only: sign in again and stay
            self.record(LOGIN_MENU, False)
            self.login()
            self.start_page()
            self.guarding = True
        self.home_calls = len({(c["method"], urlsplit(c["url"]).path) for c in self.record(START_MENU) if c.get("type") == "xmlhttprequest"})
        self.shot()
        self.items_now = self.read_menus()
        for visible in (True, False):  # hidden ones usually appear when their parent opens; the rest are opened by address
            for m in self.items_now:
                if m["visible"] is visible and (visible or m["href"]):
                    if visible:
                        self.queue_item(m)
                    else:
                        self.job.setdefault("hidden", []).append(m)
        while True:
            if not self.queue:
                for m in self.job.pop("hidden", []):
                    self.queue_item(m)
                if not self.queue:
                    return
            item, row = self.queue.pop(0)
            done = sum(r["status"] in ("done", "error") for r in self.job["menus"])
            if done >= self.o["max_menus"]:
                for r in self.job["menus"]:
                    if r["status"] == "pending":
                        r.update(status="skipped", note=f"เกินจำนวนที่ตั้งไว้ {self.o['max_menus']} เมนู")
                self.job["cut"] = True
                return
            self.check()
            row["status"] = "running"
            self.job["step"] = f"กำลังเปิดเมนู {item['name']}"
            try:
                self.visit(item, row)
            except _Stopped:
                row["status"] = "pending"
                raise
            except ExploreError as e:
                row.update(status="error", note=str(e))
            except Exception as e:
                logger.info("Menu could not be opened: %s", str(e).split("\n")[0])
                row.update(status="error", note="เปิดเมนูไม่สำเร็จ")
                if self.page.is_closed():
                    raise ExploreError("หน้าต่างเบราว์เซอร์ถูกปิดระหว่างสำรวจ") from None

    def run(self) -> str:
        """'' when every menu was opened, else why it ended early. The captured calls are in self.captured."""
        from playwright.sync_api import sync_playwright
        folder = tempfile.mkdtemp(prefix="spectra_explore_")
        try:
            with sync_playwright() as pw:
                ext = str(EXTENSION_DIR)
                args = [f"--disable-extensions-except={ext}", f"--load-extension={ext}"] + ([] if os.name == "nt" else ["--no-sandbox"])
                try:
                    self.context = pw.chromium.launch_persistent_context(
                        folder, channel="chromium", headless=not self.o["show_window"], args=args, viewport={"width": 1440, "height": 900},
                        ignore_https_errors=True, service_workers="block", accept_downloads=False)
                except Exception as e:
                    logger.error("Menu agent browser did not start: %s", e)
                    raise ExploreError("เปิดเบราว์เซอร์บนเครื่องเซิร์ฟเวอร์ไม่ได้ กรุณาแจ้งผู้ดูแลระบบให้ติดตั้ง Chromium ของ Playwright") from None
                try:
                    self.context.route("**/*", self._guard)
                    self.context.on("request", self._on_request)
                    for event in ("requestfinished", "requestfailed"):
                        self.context.on(event, lambda r: self.inflight.discard(r))
                    self.page = self.context.pages[0] if self.context.pages else self.context.new_page()
                    self.context.on("page", lambda p: p.on("dialog", lambda d: d.dismiss()))
                    self.page.on("dialog", lambda d: d.dismiss())
                    try:
                        self.explore()
                        return ""
                    except _Stopped as e:
                        self.record(None)
                        return str(e)
                finally:
                    try:
                        self.context.close()
                    except Exception:
                        pass
        finally:
            shutil.rmtree(folder, ignore_errors=True)


# --- saving -------------------------------------------------------------------------------------

def _align(menu: str, names: List[str]) -> str:
    """The name the documents or the plan already use for this menu, if it is the same one."""
    mine = {planner._flat(menu), planner._flat(menu.rsplit(" > ", 1)[-1])}
    return next((n for n in names if planner._flat(n) in mine), menu)


def _save_collection(project_id: str, site: str, apis: List[dict], whole: bool) -> None:
    from api_collections_manager import get_project_api_collections, save_api_collection, update_api_collection
    endpoints = [{"method": a["method"], "path": a["path"], "url": a["origin"] + a["path"], "summary": a["name"], "category": next(iter(a["menus"])),
                  "query": a["query"], "body": a["body"], "page_title": ", ".join(a["menus"])[:200], "page_url": a["page_url"]} for a in apis]
    ok, found = get_project_api_collections(project_id)
    if not ok:
        raise RuntimeError("API collections cannot be read")
    old = next((c for c in found if c["format"] == COLLECTION_FORMAT and c["base_url"] == site), None)
    if old:
        if not whole:  # menus not opened this time keep what was found before
            now = {(e["method"], e["path"]) for e in endpoints}
            endpoints += [e for e in old["endpoints"] if (e["method"], e["path"]) not in now]
        ok, _ = update_api_collection(old["id"], endpoints=endpoints)
    else:
        ok, _ = save_api_collection(project_id, f"[Agent] API ตามเมนู - {urlsplit(site).netloc}", COLLECTION_FORMAT, "1.0", "-", "",
                                    {"base_url": site, "endpoints": endpoints}, len(endpoints))
    if not ok:
        raise RuntimeError("API collection cannot be saved")


def merge_entries(old: List[dict], apis: List[dict], whole: bool) -> List[dict]:
    """Seen calls win over what the AI matched; menus a person chose stay."""
    entries = {e["key"]: dict(e) for e in old if e.get("key")}
    if whole:
        for e in entries.values():
            e.pop("seen", None)
            e.pop("advice", None)
    for a in apis:
        before, menus = entries.get(a["key"]) or {}, list(a["menus"])
        extra = {"advice": a["advice"], "seen": {"calls": sum(a["menus"].values()), "avg_ms": a["avg_ms"], "status": a["bad"] or "", "host": urlsplit(a["origin"]).netloc}}
        if before.get("basis") == "manual":
            entries[a["key"]] = {**before, **extra}
            continue
        if not whole and before.get("seen"):
            menus += [m for m in before["menus"] if m not in menus]
        entries[a["key"]] = {"key": a["key"], "menus": menus[:MAX_MENUS], "basis": "page", "detail": "Agent เปิดเมนูแล้วเห็นการเรียกจริง", **extra}
    return list(entries.values())


def finish(job: dict, ex: Explorer, ended: str, sites: List[str], user: str) -> None:
    pid = job["project_id"]
    job["step"] = "กำลังสรุปว่าเมนูไหนใช้ API ไหน"
    if ex.home_name:
        for c in ex.captured:
            if c.get("menu") == START_MENU:
                c["menu"] = ex.home_name
    signed_in = bool(ex.o["username"] or ex.o["by_hand"])
    elsewhere = {(c["method"], urlsplit(c["url"]).path) for c in ex.captured if c.get("menu") != LOGIN_MENU}
    ex.captured = [c for c in ex.captured if c.get("menu") != LOGIN_MENU  # what only signing in calls
                   or signed_in and (c["method"], urlsplit(c["url"]).path) not in elsewhere]
    names = planner.known_menus(pid)
    aligned = {r["menu"]: _align(r["menu"], names) for r in job["menus"]}
    for r in job["menus"]:
        r["menu"] = aligned[r["menu"]]
    for c in ex.captured:
        c["menu"] = aligned.get(c.get("menu"), c.get("menu")) or START_MENU
    apis, others = summarize(ex.captured, ex.site, sites, planner.load_apis(pid))
    if not apis:
        raise ExploreError("เปิดเมนูแล้วแต่ไม่พบการเรียก API ของเว็บนี้ ข้อมูลเดิมยังอยู่ครบ" + (f" ({ended})" if ended else ""))
    menus = list(dict.fromkeys(m for a in apis for m in a["menus"]))
    opened = list(dict.fromkeys([START_MENU] * (START_MENU in menus) + [r["menu"] for r in job["menus"] if r["status"] == "done"]))
    advise(apis, opened)
    note = "" if not signed_in else "ต้องใส่ Token ตอนกดรัน" if ex.bearer else \
        "⚠️ เว็บนี้ล็อกอินด้วย Cookie แต่หน้ารันรองรับเฉพาะ Token แบบ Authorization จึงอาจได้ HTTP 401"
    tests = suggest_tests(apis, [m for m in opened if m in menus], note)
    whole = not ended and not job.get("cut") and not any(r["status"] == "error" for r in job["menus"])
    _save_collection(pid, ex.site, apis, whole)
    counts = Counter(r["status"] for r in job["menus"])
    info = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "by": user, "site": ex.site, "apis": len(apis), "ended": ended,
            "opened": counts["done"], "errors": counts["error"], "skipped": counts["skipped"], "not_opened": counts["pending"],
            "picked": sum(bool(a["advice"]["test"]) for a in apis), "login_note": note, "other_hosts": others,
            "blocked": [{"method": m, "path": p, "menu": aligned.get(menu, menu)} for (m, p), menu in list(ex.blocked.items())[:50]],
            "menus": [r for r in job["menus"] if r["status"] != "group"][:200]}
    result = store.save_exploration(pid, tests, merge_entries(store.get_map(pid)["entries"], apis, whole), info, user)
    job["result"] = {**result, "apis": len(apis), "opened": counts["done"], "picked": info["picked"]}


# --- the job ------------------------------------------------------------------------------------

def _run(job: dict, site: str, sites: List[str], options: dict, user: str) -> None:
    ex = Explorer(job, site, options)
    try:
        ended = ex.run()
        if ended and all(c.get("menu") == LOGIN_MENU for c in ex.captured):  # nothing to replace the last result with
            job.update(status="stopped", step="")
            return
        finish(job, ex, ended, sites, user)
        job.update(status="done", step="")
    except ExploreError as e:
        job.update(status="error", error=str(e))
    except _Stopped:
        job.update(status="stopped", step="")
    except Exception as e:
        logger.error("Menu agent failed for %s: %s", job["project_id"], str(e).split("Call log")[0], exc_info=True)
        unreachable = "net::ERR" in str(e) or "Timeout" in type(e).__name__
        job.update(status="error", error="เปิดเว็บไม่ได้ กรุณาตรวจว่าเว็บเปิดใช้งานอยู่ และเครื่องเซิร์ฟเวอร์เข้าถึงได้" if unreachable
                   else "Agent สำรวจไม่สำเร็จ กรุณาลองใหม่ ข้อมูลเดิมยังอยู่ครบ")
    finally:
        options.clear()  # the login is used once
        job["shot"] = ""


def can_show_window() -> bool:
    return os.name == "nt" or bool(os.environ.get("DISPLAY"))


def saved_account(project_id: str, site: str) -> dict:
    """The project's saved test account for this site. The backend's own .env account only for its own site."""
    import test_account_store as accounts
    acc = accounts.resolve(project_id, site)
    if acc["source"] == "env" and accounts.site_key(os.environ.get("SPECTRA_TEST_BASE_URL") or "") != accounts.site_key(site):
        return {"username": "", "password": ""}
    return {"username": acc["username"], "password": acc["password"]} if acc["username"] and acc["password"] else {"username": "", "password": ""}


def start(project_id: str, site: str, sites: List[str], raw: dict, user: str) -> dict:
    from agent_playwright_automation import validate_navigation_url
    if not (EXTENSION_DIR / "manifest.json").exists():
        raise ExploreError("ไม่พบ Chrome Extension ของ Spectra บนเครื่องเซิร์ฟเวอร์ กรุณาแจ้งผู้ดูแลระบบ")
    try:
        validate_navigation_url(site)
    except ValueError:
        raise ExploreError("ระบบไม่อนุญาตให้เบราว์เซอร์ของ Agent เปิดที่อยู่ภายในเครือข่ายนี้ กรุณาแจ้งผู้ดูแลระบบ") from None
    by_hand = raw.get("login") == "hand"
    if by_hand and not can_show_window():
        raise ExploreError("เครื่องเซิร์ฟเวอร์นี้เปิดหน้าต่างเบราว์เซอร์ไม่ได้ กรุณาใช้บัญชีทดสอบ")
    username, password = str(raw.get("username") or "").strip()[:255], str(raw.get("password") or "")[:512]
    if bool(username) != bool(password):
        raise ExploreError("กรุณาใส่ทั้งชื่อผู้ใช้และรหัสผ่าน หรือเว้นว่างทั้งสองช่อง")
    account = {"username": "", "password": ""} if by_hand or raw.get("login") == "none" else \
        {"username": username, "password": password} if username else saved_account(project_id, site)
    try:
        count = min(MAX_MENUS, max(1, int(raw.get("max_menus") or 40)))
    except (TypeError, ValueError):
        count = 40
    options = {**account, "by_hand": by_hand, "show_window": can_show_window() and (by_hand or raw.get("show_window") is True),
               "press_search": raw.get("press_search") is not False, "max_menus": count}
    with _LOCK:
        if active():
            raise ExploreError("Agent กำลังสำรวจเว็บอื่นอยู่ กรุณารอให้จบก่อน")
        for k in [k for k, j in _JOBS.items() if j["status"] not in ("running", "waiting_login")][:-5]:
            del _JOBS[k]
        job = {"job_id": str(uuid.uuid4()), "project_id": project_id, "status": "running", "step": "กำลังเปิดเบราว์เซอร์พร้อม Extension", "site": site,
               "menus": [], "shot": "", "shot_no": 0, "error": ""}
        _JOBS[job["job_id"]] = job
    threading.Thread(target=_run, args=(job, site, sites, options, user), name="perf-explorer", daemon=True).start()
    return job


def active(project_id: str = "") -> Optional[dict]:
    return next((j for j in list(_JOBS.values()) if j["status"] in ("running", "waiting_login") and project_id in ("", j["project_id"])), None)


def get(project_id: str, job_id: str) -> Optional[dict]:
    j = _JOBS.get(job_id)
    return j if j and j["project_id"] == project_id else None


def view(job: dict, seen_shot: int = 0) -> dict:
    out = {k: job.get(k) for k in ("job_id", "status", "step", "site", "error", "result", "shot_no")}
    out["menus"] = [dict(r) for r in list(job["menus"]) if r["status"] != "group"]
    if job.get("shot") and job.get("shot_no") != seen_shot:
        out["shot"] = job["shot"]
    return out
