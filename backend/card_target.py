"""
Which website and page a QA Board card is tested on, and how its script gets there.

- Website: the project's Site URLs (จัดการโปรเจกต์). The form's default http://localhost:5173 and
  example.com count as "not set": localhost:5173 is Spectra QA itself, not the project's system.
- Page: a path written in the card, else a clear Sitemap match, else nothing (the tester types it).
  A page is never made up from the card's title.
- Login: the script goes through the project's shared spectra_auth.ts, with the test account saved
  for that site, so the delete guard and live view work as in QA Test Automation.
"""
from __future__ import annotations

import json
import logging
import os
import re
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

CARD_HELPER_FILE = "spectra_card.ts"
SITEMAP_MIN_SCORE = 5   # one keyword in the page's title

_LOGIN_TAIL_RE = re.compile(
    r"/(?:(?:auth|account|user|users)/)?(?:sign[-_]?in|log[-_]?in)(?:\.[a-z]{2,5})?/?(?:\?.*)?$", re.IGNORECASE)
_URL_RE = re.compile(r"https?://[^\s)\"'<>\]]+")
_PATH = r"/[A-Za-z][A-Za-z0-9_\-]*(?:/[A-Za-z0-9_\-]+)*"
# "หน้า /OCE_Data_Management", "Route: /orders/list", "path=/x"
_NAMED_PATH_RE = re.compile(
    r"(?:หน้าจอ|หน้า|เมนู|\b(?:page|route|path|menu|screen|url)\b)\s*[:=]?\s*[`'\"(]?(" + _PATH + r")(?![\w./-]*\.[A-Za-z])",
    re.IGNORECASE)
_BARE_PATH_RE = re.compile(r"(?:^|[\s`'\"(])(" + _PATH + r")(?![\w./-]*\.[A-Za-z])", re.MULTILINE)
_NOT_A_PAGE_RE = re.compile(r"^/(?:api|src|app|backend|frontend|usr|etc|var|home|tmp|node_modules)(?:/|$)", re.IGNORECASE)
_SITE_COMMENT_RE = re.compile(r"^// spectra-site: (https?://\S+)\s*$", re.MULTILINE)


def is_placeholder_site(url: str) -> bool:
    """True when no real website is set: empty, the form's default, or example.com."""
    raw = str(url or "").strip()
    if not raw:
        return True
    try:
        parsed = urlparse(raw if "://" in raw else "https://" + raw)
        host, port = (parsed.hostname or "").lower(), parsed.port
    except ValueError:
        return True
    if not host or host == "example.com" or host.endswith(".example.com"):
        return True
    return host in ("localhost", "127.0.0.1", "::1") and port == 5173


def is_login_url(url: str) -> bool:
    return bool(_LOGIN_TAIL_RE.search(str(url or "").strip()))


def app_base_url(url: str) -> str:
    """The site without its sign-in page: http://host/SignIn -> http://host"""
    return _LOGIN_TAIL_RE.sub("", str(url or "").strip()).rstrip("/")


def join_url(base: str, route: str) -> str:
    base, route = app_base_url(base), str(route or "").strip()
    if not base or not route:
        return ""
    return base + (route if route.startswith("/") else "/" + route)


def _same_site(a: str, b: str) -> bool:
    from test_account_store import site_key
    try:
        return bool(site_key(a)) and site_key(a) == site_key(b)
    except ValueError:
        return False


def card_routes(text: str, site_urls: list | None = None) -> list:
    """Pages written in the card, best first: a link to one of the project's sites, a path after a
    word such as "หน้า" or "route", then a path on its own. API and source-file paths are left out."""
    text = str(text or "")
    found = []
    for url in _URL_RE.findall(text):
        if any(_same_site(url, s) for s in site_urls or []):
            parsed = urlparse(url)
            path = parsed.path + (f"#{parsed.fragment}" if parsed.fragment.startswith("/") else "")
            if path.strip("/"):
                found.append(path)
    plain = _URL_RE.sub(" ", text)
    found += _NAMED_PATH_RE.findall(plain) + _BARE_PATH_RE.findall(plain)
    return list(dict.fromkeys(p for p in found if not _NOT_A_PAGE_RE.match(p)))[:6]


def best_sitemap_node(nodes: list, terms: list):
    """The Sitemap page that matches the card, or None when nothing matches clearly."""
    best, best_score = None, 0
    words = list(dict.fromkeys(t.lower() for t in terms if t and len(t) >= 2))
    for node in nodes or []:
        title, path, desc = (str(node.get(k) or "").lower() for k in ("title", "path", "description"))
        score = sum(5 * (w in title) + 4 * (w in path) + 2 * (w in desc) for w in words)
        if score > best_score:
            best, best_score = node, score
    return best if best_score >= SITEMAP_MIN_SCORE else None


def has_login(project_id: str, url: str) -> bool:
    """Whether a run on this site has a test account (never returns the account itself)."""
    try:
        acc = site_account(project_id, url)
        return bool(acc["username"] and acc["password"])
    except Exception as e:
        logger.info("Test account not checked: %s", e)
        return False


def site_account(project_id: str, url: str) -> dict:
    """The account for exactly this site. The backend .env account is used only for its own site,
    so it is never typed into another website."""
    import test_account_store as store
    acc = store.resolve(project_id, url)
    if acc["source"] == "env" and not _same_site(url, os.environ.get("SPECTRA_TEST_BASE_URL") or ""):
        return {**acc, "username": "", "password": ""}
    return acc


def project_environments(project_id: str, site_urls: list, default_base_url: str = "") -> list:
    """The project's websites for the launcher. url '' = not set yet."""
    rows = [s for s in site_urls or [] if isinstance(s, dict)]
    if not any(not is_placeholder_site(s.get("url")) for s in rows) and not is_placeholder_site(default_base_url):
        rows = [{"env_type": "TEST", "url": default_base_url, "is_default": True}]
    envs = []
    for s in rows:
        raw = str(s.get("url") or "").strip()
        ready = not is_placeholder_site(raw)
        envs.append({
            "name": str(s.get("env_type") or "TEST").upper(),
            "url": app_base_url(raw) if ready else "",
            "login_url": raw if ready else "",
            "is_default": bool(s.get("is_default")) and ready,
            "configured": ready,
            "has_account": ready and has_login(project_id, raw),
        })
    if not any(e["is_default"] for e in envs):
        first = next((e for e in envs if e["configured"]), None)
        if first:
            first["is_default"] = True
    return envs


def load_project_environments(project_id: str) -> list:
    from db_ingestion import get_db_connection
    conn = get_db_connection()
    if not conn:
        return []
    try:
        cur = conn.cursor()
        cur.execute("SELECT default_base_url, site_urls FROM projects WHERE project_id = %s::uuid LIMIT 1", (project_id,))
        row = cur.fetchone()
    finally:
        conn.close()
    if not row:
        return []
    sites = row[1] if isinstance(row[1], list) else json.loads(row[1] or "[]")
    return project_environments(project_id, sites, row[0] or "")


def login_site(target_url: str, environments: list) -> str:
    """Where the script signs in: the project's own URL of that site (it may name the sign-in page),
    else the root of the target's site."""
    for env in environments or []:
        if env.get("login_url") and _same_site(env["login_url"], target_url):
            return env["login_url"]
    parsed = urlparse(target_url)
    return f"{parsed.scheme}://{parsed.netloc}/"


# --- the script -------------------------------------------------------------

_CARD_HELPER = """import { test, Page } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

// Generated by Spectra QA for scripts made from QA Board cards: sign in, then open the card's page.
export async function openCardPage(page: Page, site: string, target: string, signIn = true) {
  test.skip(new URL(BASE_URL).host !== new URL(site).host,
    `สคริปต์นี้เป็นของเว็บ ${new URL(site).host} แต่รอบนี้รันกับ ${new URL(BASE_URL).host} — รันไฟล์นี้แยกต่างหาก`);
  const hasAccount = !!(process.env.SPECTRA_TEST_USERNAME && process.env.SPECTRA_TEST_PASSWORD);
  if (signIn && hasAccount) await login(page);
  else await openApp(page);
  const res = await page.goto(target, { waitUntil: 'domcontentloaded' });
  if (res && res.status() >= 400) throw new Error(`เปิดหน้า ${target} ไม่ได้ (HTTP ${res.status()}) — ตรวจ Route Path ของการ์ด`);
  if (!signIn) return;
  const loginForm = await page.locator('input[type="password"]').first()
    .waitFor({ state: 'visible', timeout: 3000 }).then(() => true).catch(() => false);
  if (loginForm && hasAccount) throw new Error(`ล็อกอินแล้ว แต่เปิด ${target} กลับมาที่หน้าล็อกอิน — ตรวจ Route Path หรือสิทธิ์ของบัญชีทดสอบ`);
  test.skip(loginForm, 'หน้านี้ต้องล็อกอิน แต่ยังไม่มีบัญชีทดสอบของเว็บนี้ — บันทึกบัญชีใน QA Test Automation (Phase 3) แล้วรันใหม่');
}
"""


def write_card_helpers(project_tests_dir: str, site: str) -> None:
    """spectra_card.ts, and spectra_auth.ts when the project has none yet."""
    from agent_playwright_automation import AUTH_HELPER_FILE, build_auth_helper, ensure_live_auth_helper
    os.makedirs(project_tests_dir, exist_ok=True)
    auth = os.path.join(project_tests_dir, AUTH_HELPER_FILE)
    if os.path.isfile(auth):
        ensure_live_auth_helper(project_tests_dir)
    else:
        with open(auth, "w", encoding="utf-8") as fh:
            fh.write(build_auth_helper(site))
    with open(os.path.join(project_tests_dir, CARD_HELPER_FILE), "w", encoding="utf-8") as fh:
        fh.write(_CARD_HELPER)


_IMPORT_RE = re.compile(r"^\s*import\s[^;]*?from\s+['\"][^'\"]+['\"]\s*;?[ \t]*\n?", re.MULTILINE)


def with_card_login(code: str, site: str, target_url: str) -> str:
    """The generated tests with our own opening: every test starts signed in, on the card's page."""
    body = _IMPORT_RE.sub("", code).strip()
    sign_in = "" if not is_login_url(target_url) else ", false"
    return (
        "import { test, expect } from '@playwright/test';\n"
        f"import {{ openCardPage }} from './{CARD_HELPER_FILE[:-3]}';\n\n"
        f"// spectra-site: {site}\n"
        "test.beforeEach(async ({ page }) => {\n"
        f"  await openCardPage(page, {json.dumps(site)}, {json.dumps(target_url)}{sign_in});\n"
        "});\n\n"
        f"{body}\n"
    )


def site_of_specs(paths: list) -> str:
    """The one site all these spec files name, or '' (specs made in QA Test Automation name none)."""
    sites = set()
    for p in paths:
        try:
            with open(p, encoding="utf-8", errors="replace") as fh:
                m = _SITE_COMMENT_RE.search(fh.read(4000))
        except OSError:
            m = None
        sites.add(m.group(1) if m else "")
    return sites.pop() if len(sites) == 1 else ""


def apply_run_account(env: dict, project_id: str, project_tests_dir: str, spec_paths: list) -> None:
    """Site and test account of a Playwright run. Card specs run on the site they name."""
    import test_account_store
    site = site_of_specs(spec_paths)
    if not site:
        test_account_store.apply_to_env(env, project_id, project_tests_dir)
        return
    env.pop("SPECTRA_TEST_USERNAME", None)
    env.pop("SPECTRA_TEST_PASSWORD", None)
    env["SPECTRA_TEST_BASE_URL"] = site
    acc = site_account(project_id, site)
    if acc["username"] and acc["password"]:
        env["SPECTRA_TEST_USERNAME"], env["SPECTRA_TEST_PASSWORD"] = acc["username"], acc["password"]
