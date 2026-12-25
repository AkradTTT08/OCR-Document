"""Finds and opens the pages of one site for the web security scan.

It only opens pages, as a visitor who follows links does. It never presses a button, submits a form, or follows a
link that may change data (log out, delete, ...).
"""
import logging
import re
import time
from collections import Counter, deque
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple
from urllib.parse import parse_qsl, urlencode, urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

MAX_PAGE_BYTES = 3_000_000
PAGES_AT_ONCE = 4
SAMPLES_PER_PATTERN = 2  # /order/1, /order/2, ... are one kind of page

_FILE_EXT = re.compile(
    r"\.(?:css|js|mjs|map|json|xml|txt|csv|pdf|docx?|xlsx?|pptx?|zip|rar|7z|gz|tar|exe|msi|apk|dmg|png|jpe?g|gif|svg|webp|ico|bmp|"
    r"woff2?|ttf|eot|otf|mp[34]|webm|avi|mov|wav|ogg)$", re.I)
_RISKY_WORDS = {
    "logout", "logoff", "signout", "signoff", "delete", "del", "remove", "destroy", "purge", "truncate", "drop", "unsubscribe",
    "revoke", "cancel", "approve", "reject", "disable", "deactivate", "terminate",
}
_RISKY_PAIRS = {("log", "out"), ("log", "off"), ("sign", "out"), ("sign", "off")}
_RISKY_THAI = re.compile(r"ออกจากระบบ|^\s*(?:ลบ|ยกเลิก|อนุมัติ|ไม่อนุมัติ|ปฏิเสธ|ปิดใช้งาน)")
_LOGIN_PATH = re.compile(r"(?:^|[/_\-.#!])(?:log[-_]?in|log[-_]?on|sign[-_]?in|sso|oauth2?|authorize|auth)(?:[/_\-.?]|$)", re.I)
_ID_VALUE = re.compile(r"\d[\d\-]*|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}|(?=[0-9a-f]*\d)[0-9a-f]{16,}", re.I)
_JS_NAVIGATION = re.compile(r"""location(?:\.href)?\s*=\s*['"]([^'"]+)['"]|(?:location\.(?:assign|replace)|window\.open)\(\s*['"]([^'"]+)['"]""")
_JS_ROUTE = re.compile(r"""\bpath\s*:\s*["'`](/[A-Za-z0-9_\-/]+)["'`]""")
_NAMES_ONLY_FOR_HTTP = {"user-agent", "accept", "accept-language", "host", "cookie"}


def is_login_url(url: str) -> bool:
    p = urlparse(url)
    return bool(_LOGIN_PATH.search(p.path) or _LOGIN_PATH.search(p.fragment))


def is_home_url(url: str) -> bool:
    """Whether the address is another name of the site's first page, such as /home, /index.html or /th."""
    p = urlparse(url)
    return bool(re.fullmatch(r"[!/]*(?:[a-z]{2}(?:-[a-z]{2})?/?)?(?:(?:home|index|default|main)(?:\.\w+)?/?)?", p.fragment.lstrip("#") or p.path, re.I))


def may_change_data(url: str, text: str = "") -> bool:
    """Whether opening this link could log the scanner out or change data, judged by its address and its text."""
    p = urlparse(url)
    for part in (p.path, p.query, p.fragment, text if len(text) <= 40 else ""):
        words = [w.lower() for w in re.findall(r"[A-Z]?[a-z]+|[A-Z]+", part)]
        if _RISKY_WORDS.intersection(words) or _RISKY_PAIRS.intersection(zip(words, words[1:])):
            return True
    return bool(len(text) <= 40 and _RISKY_THAI.search(text))


def needs_browser(html: str) -> bool:
    """Whether the HTML is an empty shell that JavaScript fills in."""
    soup = BeautifulSoup(html or "", "html.parser")
    if not soup.find("script") or soup.find("a", href=True) or soup.find("form"):
        return False
    for tag in soup(["script", "style", "noscript", "title", "template"]):
        tag.decompose()
    return len(soup.get_text(strip=True)) < 40


def has_password_field(html: str) -> bool:
    return bool(BeautifulSoup(html or "", "html.parser").find("input", {"type": re.compile("^password$", re.I)}))


def has_buttons(html: str) -> bool:
    soup = BeautifulSoup(html or "", "html.parser")
    return bool(soup.find("button") or soup.find(attrs={"role": re.compile("^(?:button|tab|menuitem)$")}) or soup.find(onclick=True))


def page_links(html: str) -> List[Tuple[str, str]]:
    """(address, text) of everything on the page that leads to another page."""
    soup = BeautifulSoup(html or "", "html.parser")
    out = [(el["href"].strip(), el.get_text(" ", strip=True) or el.get("title") or el.get("aria-label") or "")
           for el in soup.find_all(["a", "area"], href=True)]
    out += [(el["src"].strip(), "") for el in soup.find_all(["iframe", "frame"], src=True)]
    for el in soup.find_all(onclick=True):
        for m in _JS_NAVIGATION.finditer(el["onclick"]):
            out.append((m.group(1) or m.group(2), el.get_text(" ", strip=True)))
    return out


def script_routes(js: str) -> List[str]:
    """Page addresses that a single-page app declares in its router."""
    return list(dict.fromkeys(m.group(1) for m in _JS_ROUTE.finditer(js)))


def lazy_scripts(js_url: str, js: str) -> List[str]:
    """The site's other scripts that this script loads when they are needed."""
    p, out = urlparse(js_url), []
    for name in dict.fromkeys(re.findall(r"""["'`]((?:\.{0,2}/)?(?:[\w\-]+/)*[\w.\-]+\.m?js)["'`]""", js)):
        if "/" not in name:
            continue
        url = urljoin(js_url if name.startswith(".") else f"{p.scheme}://{p.netloc}/", name)
        if "/node_modules/" not in url:
            out.append(url)
    return out


class PageQueue:
    """The pages of one site still to open. Remembers what was left out, and why."""

    def __init__(self, site_url: str, hash_routes: bool = False):
        self.site = urlparse(site_url)
        self.hash_routes = hash_routes
        self.waiting: deque = deque()
        self.skipped_risky: List[str] = []
        self.sampled_out = 0
        self._known = {self._key(self._clean(site_url) or site_url)}
        self._patterns = Counter()

    def _clean(self, url: str) -> Optional[str]:
        try:
            p = urlparse(url)
            if p.scheme not in ("http", "https") or p.netloc.lower() != self.site.netloc.lower():
                return None
        except ValueError:
            return None
        query = urlencode([(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if not k.lower().startswith("utm_")])
        fragment = p.fragment if self.hash_routes and p.fragment.startswith(("/", "!/")) else ""
        return urlunparse((self.site.scheme, self.site.netloc, p.path or "/", p.params, query, fragment))

    @staticmethod
    def _key(url: str) -> tuple:
        p = urlparse(url)
        return p.path.rstrip("/"), p.params, tuple(sorted(parse_qsl(p.query, keep_blank_values=True))), p.fragment.rstrip("/")

    def same_page(self, a: str, b: str) -> bool:
        return self._key(self._clean(a) or a) == self._key(self._clean(b) or b)

    @classmethod
    def _pattern(cls, url: str) -> Optional[tuple]:
        """The address with its IDs taken out, or None if it has none."""
        def blank(v: str) -> str:
            return "{id}" if _ID_VALUE.fullmatch(v) else v
        path, params, query, fragment = cls._key(url)
        out = ("/".join(map(blank, path.split("/"))), params, tuple((k, blank(v)) for k, v in query), "/".join(map(blank, fragment.split("/"))))
        return out if out != (path, params, query, fragment) else None

    def add(self, base_url: str, links: Iterable[Tuple[str, str]]) -> None:
        for href, text in links:
            try:
                url = self._clean(urljoin(base_url, href))
            except ValueError:
                continue
            if not url or _FILE_EXT.search(urlparse(url).path) or not self.first_visit(url):
                continue
            if may_change_data(url, text):
                self.skipped_risky.append(url)
                continue
            pattern = self._pattern(url)
            if pattern:
                self._patterns[pattern] += 1
                if self._patterns[pattern] > SAMPLES_PER_PATTERN:
                    self.sampled_out += 1
                    continue
            self.waiting.append(url)

    def known_addresses(self) -> List[str]:
        """Every page address seen, opened or not."""
        return [urlunparse((self.site.scheme, self.site.netloc, path or "/", "", "", "")) for path in sorted({k[0] for k in self._known})]

    def is_known(self, url: str) -> bool:
        return self._key(self._clean(url) or url) in self._known

    def first_visit(self, url: str) -> bool:
        """Marks the address as known. False if it already was."""
        key = self._key(self._clean(url) or url)
        if key in self._known:
            return False
        self._known.add(key)
        return True


def fetch_page(session, url: str) -> Dict[str, Any]:
    """Opens a page and follows redirects inside the site only, so that credentials never go to another host."""
    host = urlparse(url).netloc.lower()
    for _ in range(8):
        with session.get(url, timeout=10, allow_redirects=False, verify=False, stream=True) as r:
            location = r.headers.get("Location")
            if r.is_redirect and location:
                url = urljoin(url, location)
                if urlparse(url).netloc.lower() != host:
                    return {"url": url, "offsite": True, "status": r.status_code}
                if may_change_data(url):
                    return {"url": url, "risky": True, "status": r.status_code}
                continue
            body = b""
            is_html = "html" in (r.headers.get("Content-Type") or "text/html").lower()
            if is_html:
                for chunk in r.iter_content(65536):
                    body += chunk
                    if len(body) > MAX_PAGE_BYTES:
                        break
            charset = r.encoding if "charset" in (r.headers.get("Content-Type") or "").lower() else "utf-8"
            try:
                text = body.decode(charset or "utf-8", "replace")
            except LookupError:
                text = body.decode("utf-8", "replace")
            cookies = r.raw.headers.getlist("Set-Cookie") if hasattr(r.raw.headers, "getlist") else []
            return {"url": url, "status": r.status_code, "headers": dict(r.headers), "cookies": cookies, "html": text,
                    "is_html": is_html, "size": len(body), "cut": len(body) > MAX_PAGE_BYTES}
    raise RuntimeError("redirect วนไม่จบ")


def sitemap_pages(session, origin: str) -> List[str]:
    """Page addresses in /sitemap.xml, including the sitemaps that it lists."""
    todo, pages, host = [origin + "/sitemap.xml"], [], urlparse(origin).netloc.lower()
    for url in todo:
        try:
            r = session.get(url, timeout=6, verify=False, allow_redirects=False)
        except Exception:
            continue
        if r.status_code != 200 or "<loc" not in r.text[:MAX_PAGE_BYTES]:
            continue
        found = [u.strip().replace("&amp;", "&") for u in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", r.text[:MAX_PAGE_BYTES])]
        found = [u for u in found if urlparse(u).netloc.lower() == host]
        if "<sitemapindex" in r.text[:2000]:
            todo.extend(u for u in found if u not in todo and len(todo) < 10)
        else:
            pages.extend(found)
    return pages


class PageBrowser:
    """One headless Chromium for the whole scan. open() shows a page as a visitor sees it, after its JavaScript has run."""

    def __init__(self, site_url: str, headers: Dict[str, str], basic_auth: Optional[Tuple[str, str]] = None):
        self.site = urlparse(site_url)
        self.headers = headers
        self.basic_auth = basic_auth
        self._playwright = self._browser = self._context = None
        self._broken = False

    def _start(self) -> None:
        from playwright.sync_api import sync_playwright
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(headless=True)
        options: Dict[str, Any] = {"ignore_https_errors": True, "service_workers": "block"}
        lower = {k.lower(): v for k, v in self.headers.items()}
        if lower.get("user-agent"):
            options["user_agent"] = lower["user-agent"]
        if self.basic_auth:
            options["http_credentials"] = {"username": self.basic_auth[0], "password": self.basic_auth[1],
                                           "origin": f"{self.site.scheme}://{self.site.netloc}"}
        self._context = self._browser.new_context(**options)
        cookies = [c.strip().split("=", 1) for c in lower.get("cookie", "").split(";") if "=" in c]
        if cookies:
            self._context.add_cookies([{"name": n.strip(), "value": v.strip(), "url": f"{self.site.scheme}://{self.site.netloc}"}
                                       for n, v in cookies])
        secret = {k: v for k, v in self.headers.items() if k.lower() not in _NAMES_ONLY_FOR_HTTP}
        if secret:
            def add_headers(route):
                # The user's credentials go to the scanned host only, never to a CDN or an analytics service
                own = urlparse(route.request.url).hostname == self.site.hostname
                route.continue_(headers={**route.request.headers, **secret}) if own else route.continue_()
            self._context.route("**/*", add_headers)

    def open(self, url: str, idle_ms: int = 12000) -> Dict[str, Any]:
        """{'rendered': False} when the page or the browser does not open."""
        capture: Dict[str, Any] = {"rendered": False, "html": "", "url": url, "xhr_urls": [], "scripts": [], "framework_detected": ""}
        if self._broken:
            return capture
        page = None
        try:
            if not self._context:
                self._start()
            page = self._context.new_page()
            page.on("dialog", lambda d: d.dismiss())
            calls, scripts = set(), {}

            def on_request(req):
                if req.resource_type == "script" and urlparse(req.url).netloc == self.site.netloc:
                    scripts[req.url] = True
                if req.resource_type in ("xhr", "fetch") or "/api/" in req.url or "/graphql" in req.url:
                    calls.add(f"{req.method} {req.url}")
            page.on("request", on_request)
            page.goto(url, wait_until="load", timeout=12000)
            try:
                page.wait_for_load_state("networkidle", timeout=idle_ms)
            except Exception:
                pass  # a page that keeps polling is never idle: use what it has shown
            capture["html"] = page.content()
            capture["url"] = page.url
            capture["xhr_urls"] = sorted(calls)[:40]
            capture["scripts"] = list(scripts)
            try:
                capture["framework_detected"] = page.evaluate("""() => {
                    if (window.__NEXT_DATA__) return 'Next.js';
                    if (window.__NUXT__) return 'Nuxt / Vue';
                    if (document.querySelector('[class*="svelte-"]')) return 'Svelte SPA';
                    if (document.querySelector('[data-reactroot], #__next, #root')) return 'React / SPA';
                    if (document.querySelector('#app, [data-v-]')) return 'Vue / Vite SPA';
                    return '';
                }""") or ""
            except Exception:
                pass
            capture["rendered"] = True
        except Exception as e:
            logger.info(f"Headless browser could not open the page: {type(e).__name__}")
            if not self._context:
                self._broken = True
        finally:
            if page:
                try:
                    page.close()
                except Exception:
                    pass
        return capture

    def close(self) -> None:
        for thing, method in ((self._context, "close"), (self._browser, "close"), (self._playwright, "stop")):
            try:
                if thing:
                    getattr(thing, method)()
            except Exception:
                pass
        self._context = self._browser = self._playwright = None


class PageOpener:
    """Opens up to PAGES_AT_ONCE pages at the same time and gives them back in the order they were asked for.

    Playwright's browser belongs to the thread that started it, so each worker is one thread with its own browser.
    """

    def __init__(self, session, site_url: str, use_browser: bool, new_browser: Callable[[], PageBrowser], is_known: Callable[[str], bool]):
        self.session, self.site_url, self.use_browser = session, site_url, use_browser
        self.new_browser, self.is_known = new_browser, is_known
        self.pending: deque = deque()  # (url, worker, result to come)
        self._free: List[tuple] = []
        self._workers: List[tuple] = []

    @property
    def full(self) -> bool:
        return len(self.pending) >= PAGES_AT_ONCE

    def open(self, url: str) -> None:
        if not self._free:
            self._workers.append((ThreadPoolExecutor(1), self.new_browser()))
            self._free.append(self._workers[-1])
        worker = self._free.pop()
        self.pending.append((url, worker, worker[0].submit(self._load, url, worker[1])))

    def next(self) -> Tuple[str, Dict[str, Any]]:
        """The oldest page asked for. It has 'problem' if it did not open, and 'shown' if a browser showed it."""
        url, worker, result = self.pending.popleft()
        page = result.result()
        self._free.append(worker)
        return url, page

    def _load(self, url: str, browser: PageBrowser) -> Dict[str, Any]:
        started = time.time()
        try:
            page = fetch_page(self.session, url)
        except requests.exceptions.Timeout:
            return {"problem": "ไม่ตอบภายในเวลา"}
        except Exception:
            return {"problem": "เปิดไม่ได้"}
        page["latency_ms"] = int((time.time() - started) * 1000)
        if page.get("risky") or page.get("offsite") or page["status"] >= 400 or not page["is_html"] or page["cut"]:
            return page
        if self.is_known(page["url"]) and page["url"].rstrip("/") != url.rstrip("/"):
            return page  # it led to a page that has its own turn
        if self.use_browser or needs_browser(page["html"]):
            page["shown"] = browser.open(url if urlparse(url).fragment else page["url"], idle_ms=4000)
        return page

    def close(self) -> None:
        for pool, browser in self._workers:
            pool.submit(browser.close)
        for pool, _ in self._workers:
            pool.shutdown(wait=True, cancel_futures=False)
