"""
Ready-to-run Playwright packages for QA Test Automation (Phase 4 download).

Two flavours, both built from the project's generated ``*.spec.ts`` files:

* ``full``  - unzip and double-click ``run-tests.bat``. Bundles the Node.js
  runtime, ``@playwright/test`` and the Chromium headless shell that this
  server already uses, so nothing has to be installed. Windows only (it ships
  this server's own Windows binaries).
* ``lite``  - scripts plus self-installing run scripts (``run-tests.bat`` /
  ``run-tests.sh``). Needs Node.js; the first run installs Playwright and
  Chromium automatically.

On a Linux/macOS backend (e.g. the Docker image) the full package uses a Windows
``node.exe`` (SPECTRA_BUNDLE_NODE_EXE) and a folder holding the Windows Chromium
headless shell (SPECTRA_BUNDLE_BROWSERS_PATH); Dockerfile.backend downloads both.

Credentials are never packaged. ``.env`` holds the target URL and empty
``SPECTRA_TEST_USERNAME`` / ``SPECTRA_TEST_PASSWORD`` for the tester to fill in.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import shutil
import sys
import threading
import zipfile
from datetime import date
from typing import Optional

from agent_5_test_runner import PLAYWRIGHT_TESTS_DIR

logger = logging.getLogger(__name__)

BUNDLE_CACHE_DIR = os.path.join(PLAYWRIGHT_TESTS_DIR, ".spectra_bundles")
NODE_MODULES_DIR = os.path.join(PLAYWRIGHT_TESTS_DIR, "node_modules")
_BUILD_LOCK = threading.Lock()
SYSTEM_NAME = "Spectra QA"

_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9_-]+")
_URL_RE = re.compile(r"^https?://[^\s\"'<>`^%]+$", re.IGNORECASE)


class BundleError(Exception):
    """Raised with a user-facing (Thai) message when a package cannot be built."""


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------

def safe_bundle_name(name: str, fallback: str) -> str:
    cleaned = _SAFE_NAME_RE.sub("-", (name or "").strip()).strip("-")[:40]
    return cleaned or fallback


def safe_base_url(url: str) -> str:
    url = (url or "").strip()
    if len(url) > 300 or not _URL_RE.match(url):
        return ""
    return url


def playwright_version() -> str:
    try:
        with open(os.path.join(NODE_MODULES_DIR, "@playwright", "test", "package.json"), encoding="utf-8") as fh:
            return json.load(fh).get("version", "")
    except (OSError, ValueError):
        return ""


def _headless_shell_revision() -> str:
    try:
        with open(os.path.join(NODE_MODULES_DIR, "playwright-core", "browsers.json"), encoding="utf-8") as fh:
            for b in json.load(fh).get("browsers", []):
                if b.get("name") == "chromium-headless-shell":
                    return str(b.get("revision", ""))
    except (OSError, ValueError):
        pass
    return ""


def _browsers_root() -> str:
    env = os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "").strip()
    if env and env != "0" and os.path.isdir(env):
        return env
    if os.name == "nt":
        return os.path.join(os.environ.get("LOCALAPPDATA", ""), "ms-playwright")
    if sys.platform == "darwin":
        return os.path.expanduser("~/Library/Caches/ms-playwright")
    return os.path.expanduser("~/.cache/ms-playwright")


def _windows_parts_dir(name: str) -> str:
    """A Windows part kept for the package on a non-Windows backend ('' when not set up)."""
    path = (os.environ.get(name) or "").strip()
    return path if path and os.path.exists(path) else ""


def find_headless_shell_dir() -> Optional[str]:
    """The Windows Chromium headless shell of this @playwright/test version."""
    rev = _headless_shell_revision()
    if not rev:
        return None
    root = _browsers_root() if os.name == "nt" else _windows_parts_dir("SPECTRA_BUNDLE_BROWSERS_PATH")
    if not root:
        return None
    path = os.path.join(root, f"chromium_headless_shell-{rev}")
    return path if os.path.isdir(path) else None


def find_node_executable() -> Optional[str]:
    """A Windows node.exe: this server's own on Windows, else SPECTRA_BUNDLE_NODE_EXE."""
    if os.name != "nt":
        path = _windows_parts_dir("SPECTRA_BUNDLE_NODE_EXE")
        return path if path and os.path.isfile(path) else None
    path = shutil.which("node")
    return os.path.realpath(path) if path else None


def full_bundle_status() -> dict:
    """What the full package needs and whether this server has it."""
    node = find_node_executable()
    shell = find_headless_shell_dir()
    has_modules = os.path.isfile(os.path.join(NODE_MODULES_DIR, "@playwright", "test", "cli.js"))
    reasons = []
    if not node:
        reasons.append("ไม่พบ Node.js บนเครื่อง backend" if os.name == "nt" else
                       "ไม่พบ node.exe สำหรับ Windows บน Server (SPECTRA_BUNDLE_NODE_EXE) — build image ใหม่")
    if not has_modules:
        reasons.append("ยังไม่ได้ติดตั้ง @playwright/test ใน backend/playwright_tests")
    if not shell:
        reasons.append("ยังไม่ได้ติดตั้ง Chromium headless shell ของ Playwright บนเครื่อง backend" if os.name == "nt" else
                       "ไม่พบ Chromium สำหรับ Windows บน Server (SPECTRA_BUNDLE_BROWSERS_PATH) — build image ใหม่")
    return {"available": not reasons, "reasons": reasons}


def list_project_specs(project_dir: str) -> list:
    """(archive_name, real_path) for every .ts file of the project folder, plus its Test Data
    (test-data.json, read by td() in the specs), files to upload (test-files/) and the recipes
    those files were made from (test-file-recipes.json: the specs read it to give every run's
    import file new keys, so the package can be run again and again)."""
    out = []
    for root, _, files in os.walk(project_dir):
        rel_root = os.path.relpath(root, project_dir).replace("\\", "/")
        for name in sorted(files):
            is_data = (rel_root == "." and name in ("test-data.json", "test-file-recipes.json")) or rel_root == "test-files"
            if not name.endswith(".ts") and not is_data:
                continue
            path = os.path.join(root, name)
            if os.path.islink(path):
                continue
            real = os.path.realpath(path)
            if os.path.commonpath([project_dir, real]) != project_dir:
                continue
            out.append((os.path.relpath(real, project_dir).replace("\\", "/"), real))
    return out


# --------------------------------------------------------------------------
# Package text files
# --------------------------------------------------------------------------

PLAYWRIGHT_CONFIG = """import { defineConfig, devices } from '@playwright/test';

// Generated by Spectra QA. Run with run-tests.bat (Windows) or run-tests.sh.
export default defineConfig({
  testDir: './tests',
  timeout: 45_000,
  // one test at a time, like the Spectra QA run; faster: run-tests.bat --workers=3
  workers: 1,
  fullyParallel: false,
  retries: 0,
  reporter: [['list'], ['html', { open: 'never', outputFolder: 'report' }]],
  outputDir: 'test-results',
  use: {
    headless: true,
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
  ],
});
"""


def _package_json(pw_version: str) -> str:
    return json.dumps({
        "name": "spectra-playwright-tests",
        "version": "1.0.0",
        "private": True,
        "scripts": {"test": "playwright test", "report": "playwright show-report report"},
        "devDependencies": {"@playwright/test": pw_version or "^1.49.0"},
    }, indent=2) + "\n"


def _env_file(base_url: str) -> str:
    return (
        "# Spectra QA - test account for the automated scripts.\r\n"
        "# Use a TEST account only. Do not commit or share this file once filled in.\r\n"
        f"SPECTRA_TEST_BASE_URL={base_url}\r\n"
        "SPECTRA_TEST_USERNAME=\r\n"
        "SPECTRA_TEST_PASSWORD=\r\n"
        "# 1 = skip tests whose Test Data is not ready yet (list in tests/<project>/test-data.json)\r\n"
        "SPECTRA_ONLY_READY=\r\n"
    )


# Batch scripts are written with CRLF line endings and ASCII only (cmd.exe).
_BAT_LOAD_ENV = r"""if not exist ".env" (
  echo [!] .env not found. Copy .env.example to .env and fill in the test account.
  pause
  exit /b 1
)
for /f "usebackq eol=# tokens=1,* delims==" %%A in (".env") do (
  if not "%%A"=="" set "%%A=%%B"
)
if not defined SPECTRA_TEST_USERNAME goto :need_login
if not defined SPECTRA_TEST_PASSWORD goto :need_login
"""

_BAT_NEED_LOGIN = r"""
:need_login
echo.
echo [!] Please fill SPECTRA_TEST_USERNAME and SPECTRA_TEST_PASSWORD in .env
echo     (test account only), save the file, then run this again.
echo.
start "" notepad ".env"
pause
exit /b 1
"""

_BAT_FULL = r"""@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
title Spectra QA - Playwright tests
""" + _BAT_LOAD_ENV + r"""
set "PLAYWRIGHT_BROWSERS_PATH=%~dp0browsers"
set "PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1"
echo Running Playwright tests against %SPECTRA_TEST_BASE_URL% ...
echo.
"%~dp0runtime\node.exe" "%~dp0node_modules\@playwright\test\cli.js" test %*
set "RC=%ERRORLEVEL%"
echo.
echo Finished (exit code %RC%). HTML report: report\index.html
choice /c YN /n /m "Open the HTML report now? [Y/N] "
if errorlevel 2 goto :end
"%~dp0runtime\node.exe" "%~dp0node_modules\@playwright\test\cli.js" show-report report
:end
pause
exit /b %RC%
""" + _BAT_NEED_LOGIN

_BAT_FULL_REPORT = r"""@echo off
cd /d "%~dp0"
"%~dp0runtime\node.exe" "%~dp0node_modules\@playwright\test\cli.js" show-report report
"""

_BAT_LITE = r"""@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
title Spectra QA - Playwright tests
where node >nul 2>nul
if errorlevel 1 (
  echo [!] Node.js is not installed. Install the LTS version from https://nodejs.org/ then run this again.
  echo     Or download the "ready to run" package from Spectra QA, which needs no installation.
  pause
  exit /b 1
)
""" + _BAT_LOAD_ENV + r"""
if not exist "node_modules\@playwright\test" (
  echo First run: installing Playwright ...
  call npm install --no-audit --no-fund || goto :install_failed
  call npx playwright install chromium || goto :install_failed
)
echo Running Playwright tests against %SPECTRA_TEST_BASE_URL% ...
echo.
call npx playwright test %*
set "RC=%ERRORLEVEL%"
echo.
echo Finished (exit code %RC%). HTML report: report\index.html
choice /c YN /n /m "Open the HTML report now? [Y/N] "
if errorlevel 2 goto :end
call npx playwright show-report report
:end
pause
exit /b %RC%

:install_failed
echo [!] Installing Playwright failed. Check the internet connection and try again.
pause
exit /b 1
""" + _BAT_NEED_LOGIN

_SH_LITE = """#!/usr/bin/env bash
# Spectra QA - run the Playwright tests (macOS / Linux). Needs Node.js 18+.
set -e
cd "$(dirname "$0")"
if ! command -v node >/dev/null 2>&1; then
  echo "[!] Node.js is not installed. Install the LTS version from https://nodejs.org/"; exit 1
fi
if [ ! -f .env ]; then
  echo "[!] .env not found. Copy .env.example to .env and fill in the test account."; exit 1
fi
# read KEY=VALUE lines as plain text (Windows line endings, $, ! or quotes in a password are kept as is)
while IFS= read -r line || [ -n "$line" ]; do
  line="${line%$'\\r'}"
  case "$line" in ''|'#'*) continue ;; esac
  key="${line%%=*}"; value="${line#*=}"
  case "$key" in SPECTRA_*) export "$key=$value" ;; esac
done < .env
if [ -z "$SPECTRA_TEST_USERNAME" ] || [ -z "$SPECTRA_TEST_PASSWORD" ]; then
  echo "[!] Fill SPECTRA_TEST_USERNAME and SPECTRA_TEST_PASSWORD in .env (test account only)."; exit 1
fi
if [ ! -d node_modules/@playwright/test ]; then
  echo "First run: installing Playwright ..."
  npm install --no-audit --no-fund
  npx playwright install chromium
fi
npx playwright test "$@" || RC=$?
echo "HTML report: report/index.html  (open with: npx playwright show-report report)"
exit ${RC:-0}
"""


def _readme(flavour: str, base_url: str, spec_count: int, pw_version: str) -> str:
    if flavour == "full":
        how = (
            "วิธีใช้ (Windows ไม่ต้องติดตั้งอะไรเพิ่ม)\r\n"
            "  1. แตกไฟล์ .zip ทั้งโฟลเดอร์ (อย่ารันจากในไฟล์ zip)\r\n"
            "  2. เปิดไฟล์ .env ใส่ SPECTRA_TEST_USERNAME และ SPECTRA_TEST_PASSWORD ของบัญชีทดสอบ แล้วบันทึก\r\n"
            "  3. ดับเบิลคลิก run-tests.bat\r\n"
            "  4. ดูรายงานด้วย open-report.bat หรือเปิด report\\index.html\r\n"
            "\r\n"
            "ในแพ็กเกจมี Node.js (runtime\\), Playwright (node_modules\\) และ Chromium (browsers\\) ให้แล้ว\r\n"
            "รันแบบเห็นหน้าจอไม่ได้ เพราะใส่มาเฉพาะ Chromium แบบ headless เพื่อให้ไฟล์เล็กลง\r\n"
        )
    else:
        how = (
            "วิธีใช้ (ต้องมี Node.js 18 ขึ้นไป)\r\n"
            "  1. แตกไฟล์ .zip\r\n"
            "  2. เปิดไฟล์ .env ใส่ SPECTRA_TEST_USERNAME และ SPECTRA_TEST_PASSWORD ของบัญชีทดสอบ แล้วบันทึก\r\n"
            "  3. Windows: ดับเบิลคลิก run-tests.bat / macOS, Linux: รัน ./run-tests.sh\r\n"
            "     ครั้งแรกจะติดตั้ง Playwright และ Chromium ให้อัตโนมัติ (ต้องต่ออินเทอร์เน็ต)\r\n"
            "  4. ดูรายงานที่ report\\index.html\r\n"
        )
    return (
        "Spectra QA - ชุดสคริปต์ Playwright\r\n"
        "==================================\r\n"
        f"สคริปต์: {spec_count} ไฟล์ในโฟลเดอร์ tests\\   Playwright {pw_version or '-'}\r\n"
        f"ระบบที่ทดสอบ: {base_url or '(ใส่ใน .env)'}\r\n"
        "\r\n" + how + "\r\n"
        "รันบางไฟล์: run-tests.bat tests\\container_list_001_008.spec.ts\r\n"
        "รันเฉพาะ Test Case: run-tests.bat -g \"69E-CLIS-001\"\r\n"
        "รันทีละ 1 test เหมือนใน Spectra QA (ผลเท่ากัน) ถ้าต้องการให้เร็วขึ้น: run-tests.bat --workers=3\r\n"
        "  (ระบบทดสอบที่ช้าอาจทำให้บาง test หมดเวลาเมื่อรันพร้อมกันหลายตัว)\r\n"
        "\r\n"
        "Test Data: สคริปต์อ่านค่าจาก tests\\test-data.json (แก้ค่าได้โดยไม่ต้องแก้สคริปต์)\r\n"
        "ไฟล์ที่ใช้อัปโหลดอยู่ใน tests\\test-files\\ — ทุกครั้งที่รัน สคริปต์จะเปลี่ยนเลขตู้/เลขอ้างอิงในไฟล์นำเข้าให้ใหม่\r\n"
        "  ตาม tests\\test-file-recipes.json จึงรันซ้ำได้โดยไม่ชนข้อมูลเดิม\r\n"
        "รันเฉพาะข้อที่ Test Data พร้อม: ใส่ SPECTRA_ONLY_READY=1 ในไฟล์ .env\r\n"
        "\r\n"
        "ความปลอดภัย: ใช้บัญชีทดสอบเท่านั้น และอย่าส่งต่อไฟล์ .env ที่ใส่รหัสผ่านแล้ว\r\n"
        "\r\n"
        "----------------------------------\r\n"
        f"สร้างโดยระบบ {SYSTEM_NAME} (QA Test Automation)\r\n"
        f"ลิขสิทธิ์ © {date.today().year} {SYSTEM_NAME} สงวนลิขสิทธิ์\r\n"
        f"Copyright © {date.today().year} {SYSTEM_NAME}. All rights reserved.\r\n"
        f"เมื่อนำไปใช้หรือเผยแพร่ต่อ กรุณาอ้างอิงที่มา: \"สร้างโดยระบบ {SYSTEM_NAME}\"\r\n"
    )


def _crlf(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\n", "\r\n")


def _patch_auth_helper(code: str) -> str:
    return code.replace("ใน .env ของ backend", "ในไฟล์ .env ของแพ็กเกจนี้").replace(
        "Set these in the backend .env", "Set these in the package .env"
    )


# --------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------

def _add_tree(zf: zipfile.ZipFile, src_dir: str, arc_prefix: str, compress: bool = True) -> None:
    for root, dirs, files in os.walk(src_dir):
        dirs[:] = [d for d in dirs if d != ".cache"]
        for name in files:
            path = os.path.join(root, name)
            if os.path.islink(path):
                continue
            rel = os.path.relpath(path, src_dir).replace("\\", "/")
            zf.write(path, f"{arc_prefix}/{rel}",
                     compress_type=zipfile.ZIP_DEFLATED if compress else zipfile.ZIP_STORED)


def _cache_key(flavour: str, specs: list, base_url: str, folder: str) -> str:
    h = hashlib.sha256()
    h.update(f"v3|{date.today().year}|{flavour}|{base_url}|{folder}|{playwright_version()}|{_headless_shell_revision()}".encode())
    for arc, real in specs:
        st = os.stat(real)
        h.update(f"|{arc}|{st.st_size}|{st.st_mtime_ns}".encode())
    return h.hexdigest()[:20]


def build_bundle(project_dir: str, project_id: str, flavour: str = "full",
                 name: str = "", base_url: str = "") -> tuple:
    """Build (or reuse) a package zip. Returns (zip_path, download_name)."""
    if flavour not in ("full", "lite"):
        raise BundleError("รูปแบบแพ็กเกจไม่ถูกต้อง")
    specs = list_project_specs(project_dir)
    if not any(a.endswith(".spec.ts") for a, _ in specs):
        raise BundleError("ยังไม่มีสคริปต์ .spec.ts ของโปรเจกต์นี้ ให้สร้างสคริปต์ใน Phase 4 ก่อน")

    if flavour == "full":
        status = full_bundle_status()
        if not status["available"]:
            raise BundleError(" / ".join(status["reasons"]))

    folder = f"spectra-tests-{safe_bundle_name(name, project_id[:8])}"
    base_url = safe_base_url(base_url)
    suffix = "ready-to-run-windows" if flavour == "full" else "lite"
    download_name = f"{folder}-{suffix}.zip"

    os.makedirs(BUNDLE_CACHE_DIR, exist_ok=True)
    key = _cache_key(flavour, specs, base_url, folder)
    zip_path = os.path.join(BUNDLE_CACHE_DIR, f"{project_id}-{flavour}-{key}.zip")

    with _BUILD_LOCK:
        if os.path.isfile(zip_path):
            return zip_path, download_name
        # Drop older packages of this project/flavour; they are superseded.
        for old in os.listdir(BUNDLE_CACHE_DIR):
            if old.startswith(f"{project_id}-{flavour}-"):
                try:
                    os.remove(os.path.join(BUNDLE_CACHE_DIR, old))
                except OSError:
                    pass

        pw_version = playwright_version()
        tmp_path = zip_path + ".part"
        try:
            with zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
                for arc, real in specs:
                    if not arc.endswith(".ts"):   # test-data.json, test-files/*
                        zf.write(real, f"{folder}/tests/{arc}")
                        continue
                    with open(real, encoding="utf-8") as fh:
                        code = fh.read()
                    if arc.endswith("spectra_auth.ts"):
                        code = _patch_auth_helper(code)
                    zf.writestr(f"{folder}/tests/{arc}", code)
                zf.writestr(f"{folder}/playwright.config.ts", PLAYWRIGHT_CONFIG)
                zf.writestr(f"{folder}/package.json", _package_json(pw_version))
                zf.writestr(f"{folder}/.env", _env_file(base_url))
                zf.writestr(f"{folder}/.env.example", _env_file(base_url))
                zf.writestr(f"{folder}/README.txt", "﻿" + _readme(flavour, base_url, sum(1 for a, _ in specs if a.endswith('.spec.ts')), pw_version))

                if flavour == "full":
                    zf.writestr(f"{folder}/run-tests.bat", _crlf(_BAT_FULL))
                    zf.writestr(f"{folder}/open-report.bat", _crlf(_BAT_FULL_REPORT))
                    zf.write(find_node_executable(), f"{folder}/runtime/node.exe")
                    _add_tree(zf, NODE_MODULES_DIR, f"{folder}/node_modules")
                    shell_dir = find_headless_shell_dir()
                    _add_tree(zf, shell_dir, f"{folder}/browsers/{os.path.basename(shell_dir)}")
                else:
                    zf.writestr(f"{folder}/run-tests.bat", _crlf(_BAT_LITE))
                    info = zipfile.ZipInfo(f"{folder}/run-tests.sh")
                    info.external_attr = 0o755 << 16
                    info.compress_type = zipfile.ZIP_DEFLATED
                    zf.writestr(info, _SH_LITE)
            os.replace(tmp_path, zip_path)
        except Exception:
            try:
                os.remove(tmp_path)
            except OSError:
                pass
            raise
    logger.info("Built %s Playwright package for %s (%d files)", flavour, project_id, len(specs))
    return zip_path, download_name
