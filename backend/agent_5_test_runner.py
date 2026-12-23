import subprocess
import os
import re
import json
import logging
import shutil
import uuid
from gemini_utils import call_gemini, get_actual_model_for_usage
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

# Deterministic Playwright test workspace (independent of process CWD)
PLAYWRIGHT_TESTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "playwright_tests")

_MAX_TEST_CODE_CHARS = 200_000
_SAFE_DIR_SEGMENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
_SAFE_SPEC_FILENAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,120}\.spec\.ts$")
_SHELL_META_RE = re.compile(r'[\x00-\x1f\x7f&|;`$<>()"\'\*\?!%^]')

# Denylist of dangerous Node.js OS/process/filesystem primitives in user-editable Playwright tests
_FORBIDDEN_CODE_PATTERNS = (
    (re.compile(r"""(?:require\s*\(\s*['"]|from\s+['"])(?:node:)?child_process['"]""", re.IGNORECASE), "child_process import/require is forbidden"),
    (re.compile(r"""\b(?:execSync|execFileSync|spawnSync|child_process)\b"""), "OS process execution primitives are forbidden"),
    (re.compile(r"""(?:require\s*\(\s*['"]|from\s+['"])(?:node:)?(?:fs|fs/promises|os|vm|worker_threads|cluster|net|dgram|tls|http2)['"]""", re.IGNORECASE), "Direct Node.js system module access is forbidden in Playwright specs"),
    (re.compile(r"""\bprocess\s*\.\s*(?:binding|dlopen|kill|exit|mainModule)\b"""), "Direct Node process control APIs are forbidden"),
    (re.compile(r"""\b(?:eval|Function)\s*\("""), "Dynamic code evaluation (eval/Function) is forbidden"),
)

_SAFE_SUBPROCESS_ENV_KEYS = (
    "PATH",
    "PATHEXT",
    "SYSTEMROOT",
    "SYSTEMDRIVE",
    "WINDIR",
    "COMSPEC",
    "TEMP",
    "TMP",
    "HOME",
    "USERPROFILE",
    "HOMEDRIVE",
    "HOMEPATH",
    "APPDATA",
    "LOCALAPPDATA",
    "NODE_ENV",
    "PLAYWRIGHT_BROWSERS_PATH",
    "PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD",
    "CI",
    "TERM",
    "LANG",
    "LC_ALL",
    # Test-account values for generated specs (spectra_auth.ts); never backend secrets
    "SPECTRA_TEST_BASE_URL",
    "SPECTRA_TEST_USERNAME",
    "SPECTRA_TEST_PASSWORD",
)


def _extract_json_object(raw_text: str) -> dict:
    s = (raw_text or "").strip()
    fence = re.search(r"```(?:json)?\s*(\{[\s\S]*\})\s*```", s)
    if fence:
        s = fence.group(1).strip()
    else:
        first = s.find("{")
        last = s.rfind("}")
        if first != -1 and last != -1 and last > first:
            s = s[first:last + 1]
    return json.loads(s, strict=False)


def _validate_playwright_test_code(code: str) -> None:
    """Validate that Playwright test code stays within safe size and does not invoke OS/RCE APIs."""
    if not isinstance(code, str):
        raise ValueError("Test code must be a string")
    if len(code) > _MAX_TEST_CODE_CHARS:
        raise ValueError(f"Test code exceeds maximum allowed size ({_MAX_TEST_CODE_CHARS} chars)")
    for pattern, reason in _FORBIDDEN_CODE_PATTERNS:
        if pattern.search(code):
            raise ValueError(f"Blocked unsafe Playwright test code: {reason}")


def _build_sanitized_subprocess_env() -> dict:
    """Return a minimal environment for Playwright execution with all backend secrets stripped."""
    safe_env = {}
    for key in _SAFE_SUBPROCESS_ENV_KEYS:
        val = os.environ.get(key)
        if val is not None:
            safe_env[key] = val
    safe_env.setdefault("CI", "1")
    return safe_env


def _resolve_test_file(filename: str):
    """
    Safely resolves a relative *.spec.ts test filename strictly inside PLAYWRIGHT_TESTS_DIR.
    Blocks prefix-bypass sibling traversal, absolute paths, CLI flag injection, shell
    metacharacters, and non-.spec.ts config overwrites (e.g. package.json, playwright.config.ts).
    """
    if not isinstance(filename, str) or not filename.strip():
        raise ValueError("Invalid test file path")
    raw = filename.strip()
    if len(raw) > 255 or _SHELL_META_RE.search(raw):
        raise ValueError("Invalid characters in test file path")
    if raw.startswith(("/", "\\")) or ":" in raw or os.path.isabs(raw):
        raise ValueError("Absolute test file paths are not allowed")

    normalized = raw.replace("\\", "/")
    parts = normalized.split("/")
    if not parts or len(parts) > 3:
        raise ValueError("Invalid test file path depth")

    for seg in parts[:-1]:
        if not seg or seg in (".", "..") or not _SAFE_DIR_SEGMENT_RE.match(seg):
            raise ValueError("Invalid directory segment in test file path")

    leaf = parts[-1]
    if ".." in leaf or not _SAFE_SPEC_FILENAME_RE.match(leaf):
        raise ValueError("Test filename must be a safe *.spec.ts file")

    clean_rel = "/".join(parts)
    os.makedirs(PLAYWRIGHT_TESTS_DIR, exist_ok=True)
    base = os.path.realpath(PLAYWRIGHT_TESTS_DIR)
    target = os.path.realpath(os.path.join(base, *parts))

    if os.path.commonpath([base, target]) != base or target == base:
        raise ValueError("Invalid test file path")
    return base, target, clean_rel


def initialize_playwright_env(tests_dir: str):
    """
    Ensure the Playwright tests directory has a package.json and playwright.config.ts.
    """
    os.makedirs(tests_dir, exist_ok=True)
    pkg_json_path = os.path.join(tests_dir, "package.json")
    if not os.path.exists(pkg_json_path):
        with open(pkg_json_path, 'w', encoding='utf-8') as f:
            f.write('{"name":"spectra-playwright-tests","version":"1.0.0","devDependencies":{"@playwright/test":"^1.49.0"}}\n')

    config_path = os.path.join(tests_dir, "playwright.config.ts")
    if not os.path.exists(config_path):
        with open(config_path, 'w', encoding='utf-8') as f:
            f.write("""import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: '.',
  timeout: 45_000,
  use: {
    headless: true,
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
  ],
});
""")


def _build_playwright_command(tests_dir: str, clean_rel: str):
    """
    Build a shell=False argument list to invoke Playwright safely without cmd.exe shell parsing.
    No "--" before the file: Playwright then ignores the file filter and runs every spec in the
    folder. clean_rel cannot start with "-" (_resolve_test_file), so it cannot be read as a flag.
    Prefers direct `node <cli.js>` invocation when available to bypass Windows .cmd wrappers.
    """
    node_bin = shutil.which("node")
    for rel_cli in (
        os.path.join("node_modules", "@playwright", "test", "cli.js"),
        os.path.join("node_modules", "playwright", "cli.js"),
    ):
        cli_js = os.path.join(tests_dir, rel_cli)
        if node_bin and os.path.isfile(cli_js):
            return [node_bin, cli_js, "test", "--reporter=list,json", clean_rel]

    local_pw_bin = os.path.join(
        tests_dir,
        "node_modules",
        ".bin",
        "playwright.cmd" if os.name == "nt" else "playwright",
    )
    if os.path.isfile(local_pw_bin):
        return [local_pw_bin, "test", "--reporter=list,json", clean_rel]
    return None


# ---------------------------------------------------------------------------
# Per-test results: read from Playwright's JSON reporter, so a skipped test is
# never reported as a passed one.
# ---------------------------------------------------------------------------
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
_TC_TITLE_RE = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*?-\d+[A-Za-z]?)\s*:")
_SUMMARY_RE = re.compile(r"^\s*(\d+)\s+(passed|failed|skipped|flaky|did not run)\b", re.MULTILINE)


def _first_line(text: str, limit: int = 300) -> str:
    for line in _ANSI_RE.sub("", str(text or "")).splitlines():
        if line.strip():
            return line.strip()[:limit]
    return ""


def parse_playwright_json_report(report: dict) -> list:
    """Flatten a Playwright JSON report into one row per test:
    {title, tc_id, status: passed|failed|skipped|fixme|flaky, reason, duration_ms}."""
    rows = []

    def walk(suites):
        for suite in suites or []:
            for spec in suite.get("specs") or []:
                title = str(spec.get("title") or "")
                m = _TC_TITLE_RE.match(title)
                for t in spec.get("tests") or []:
                    results = t.get("results") or []
                    last = results[-1] if results else {}
                    annotations = (t.get("annotations") or []) + (last.get("annotations") or [])
                    types = {str(a.get("type") or "").lower() for a in annotations}
                    note = next((a.get("description") for a in annotations
                                 if str(a.get("type") or "").lower() in ("fixme", "skip") and a.get("description")), "")
                    raw = str(t.get("status") or "")
                    if raw == "skipped" or last.get("status") == "skipped":
                        status = "fixme" if "fixme" in types else "skipped"
                        reason = note
                        if str(note or "").startswith("[ยังไม่พร้อมรัน]"):   # spectra_auth.ts readiness skip
                            status, reason = "not_ready", str(note)[len("[ยังไม่พร้อมรัน]"):].strip()
                    elif raw == "unexpected":
                        status = "failed"
                        err = last.get("error") or (last.get("errors") or [{}])[0]
                        reason = _first_line((err or {}).get("message") or last.get("status") or "")
                    elif raw == "flaky":
                        status, reason = "flaky", "ผ่านหลังรันซ้ำ"
                    else:
                        status, reason = "passed", ""
                    rows.append({
                        "title": title,
                        "tc_id": m.group(1) if m else "",
                        "status": status,
                        "reason": reason or "",
                        "duration_ms": int(last.get("duration") or 0),
                    })
            walk(suite.get("suites"))

    walk((report or {}).get("suites"))
    return rows


def summarize_run_results(results: list, output: str = "") -> dict:
    """Counts per status. Without per-test rows, falls back to the list reporter's summary lines."""
    counts = {"total": 0, "passed": 0, "failed": 0, "skipped": 0, "fixme": 0, "flaky": 0, "not_ready": 0}
    if results:
        for r in results:
            counts[r["status"]] = counts.get(r["status"], 0) + 1
        counts["total"] = len(results)
    else:
        for num, word in _SUMMARY_RE.findall(_ANSI_RE.sub("", output or "")):
            key = "skipped" if word == "did not run" else word
            counts[key] = counts.get(key, 0) + int(num)
        counts["total"] = counts["passed"] + counts["failed"] + counts["skipped"] + counts["fixme"] + counts["flaky"]
    counts["executed"] = counts["passed"] + counts["failed"] + counts["flaky"]
    return counts


def run_verdict(counts: dict, returncode_ok: bool) -> str:
    """passed: every test ran and passed · partial: no failures but some were skipped ·
    not_run: nothing actually ran · failed: at least one failure · error: the run itself broke."""
    if counts.get("failed"):
        return "failed"
    if not counts.get("total"):
        return "error" if not returncode_ok else "not_run"
    if not counts.get("executed"):
        return "not_run"
    if counts["executed"] < counts["total"]:
        return "partial"
    return "passed"


def run_playwright_test(filename: str):
    """
    Agent 5 (Part 1): Test Runner. Returns (success, output) where success means
    "no test failed" (Playwright's exit code). Use run_playwright_test_detailed to
    tell passed tests from skipped ones.
    """
    detail = run_playwright_test_detailed(filename)
    return detail["success"], detail["output"]


def run_playwright_test_detailed(filename: str, timeout_s: int = 120) -> dict:
    """
    Executes the generated Playwright test script from PLAYWRIGHT_TESTS_DIR
    using shell=False, strict path/extension validation, code safety checks,
    and a secret-stripped subprocess environment.
    Returns {success, output, results: [per test], counts, verdict}.
    """
    def fail(msg):
        return {"success": False, "output": msg, "results": [], "counts": summarize_run_results([], ""),
                "verdict": "error"}

    if os.environ.get("SPECTRA_ENABLE_PLAYWRIGHT_RUNNER", "true").strip().lower() in ("0", "false", "no", "off"):
        return fail("Playwright test execution is disabled by server policy (SPECTRA_ENABLE_PLAYWRIGHT_RUNNER=false)")

    report_path = None
    try:
        tests_dir, target_file, clean_rel = _resolve_test_file(filename)
        if not os.path.isfile(target_file):
            return fail(f"ไม่พบไฟล์สคริปต์ทดสอบ '{clean_rel}'")

        with open(target_file, "r", encoding="utf-8", errors="replace") as f:
            disk_code = f.read()
        _validate_playwright_test_code(disk_code)

        initialize_playwright_env(tests_dir)
        try:   # fresh test-data.json for td() in the specs
            from agent_test_data import write_test_data_file
            write_test_data_file(clean_rel.split("/")[0])
        except Exception as td_err:
            logger.info(f"test-data.json not written: {td_err}")

        cmd_args = _build_playwright_command(tests_dir, clean_rel)
        if not cmd_args:
            return fail(
                "ยังไม่ได้ติดตั้ง @playwright/test ในโฟลเดอร์รันทดสอบ\n"
                "กรุณาติดตั้ง @playwright/test และ chromium ใน workspace ทดสอบก่อนใช้งาน"
            )

        report_dir = os.path.join(tests_dir, ".spectra_reports")
        os.makedirs(report_dir, exist_ok=True)
        report_path = os.path.join(report_dir, f"run_{uuid.uuid4().hex}.json")
        env = _build_sanitized_subprocess_env()
        try:   # the test account saved for the project's site (else backend .env)
            import card_target
            pid_part = clean_rel.split("/")[0]
            card_target.apply_run_account(env, pid_part, os.path.join(tests_dir, pid_part), [target_file])
        except Exception as acc_err:
            logger.info(f"Saved test account not applied: {acc_err}")
        env["PLAYWRIGHT_JSON_OUTPUT_FILE"] = report_path   # current Playwright
        env["PLAYWRIGHT_JSON_OUTPUT_NAME"] = report_path   # older Playwright

        logger.info(f"Running Playwright test: {clean_rel}")
        process = subprocess.run(
            cmd_args,
            cwd=tests_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            shell=False,
            env=env,
            timeout=timeout_s,
        )

        output = ((process.stdout or "") + "\n" + (process.stderr or "")).strip()
        success = process.returncode == 0
        results = []
        try:
            with open(report_path, "r", encoding="utf-8") as fh:
                results = parse_playwright_json_report(json.load(fh))
        except (OSError, ValueError) as rep_err:
            logger.warning(f"Playwright JSON report not read ({rep_err}); using the summary lines")
        counts = summarize_run_results(results, output)
        return {"success": success, "output": output, "results": results, "counts": counts,
                "verdict": run_verdict(counts, success)}

    except ValueError as ve:
        return fail(str(ve))
    except subprocess.TimeoutExpired:
        return fail(f"การรันสคริปต์ Playwright หมดเวลา (Timeout เกิน {timeout_s} วินาที)")
    except Exception as e:
        logger.error(f"Error running test {filename}: {e}", exc_info=True)
        return fail("เกิดข้อผิดพลาดระหว่างการรันสคริปต์ Playwright")
    finally:
        if report_path:
            try:
                os.remove(report_path)
            except OSError:
                pass


def run_self_healing(filename: str, test_output: str, original_code: str):
    """
    Agent 5 (Part 2): Self-Healing Agent
    Analyzes test failures and suggests code fixes.
    """
    try:
        _, target_file, clean_rel = _resolve_test_file(filename)
        prompt = f"""คุณคือ Expert QA Automation Engineer และ Self-Healing Test Agent
สคริปต์ Playwright (TypeScript) ด้านล่างรันไม่ผ่าน กรุณาวิเคราะห์ Error Log และแก้ไขโค้ดให้ทำงานได้ถูกต้อง

### Test Filename:
{clean_rel}

### Test Execution Output (Error Log):
{(test_output or '')[:12000]}

### Original Test Code:
```typescript
{(original_code or '')[:_MAX_TEST_CODE_CHARS]}
```

กฎ: ตอบ `analysis` และ `fix_explanation` เป็นภาษาไทยที่เข้าใจง่าย และตอบกลับเป็น JSON เท่านั้น:
{{
    "analysis": "อธิบายสาเหตุที่เทสต์ไม่ผ่านอย่างชัดเจน (เช่น Timeout, Locator ไม่พบ, Assertion ไม่ตรง)",
    "fix_explanation": "สรุปสิ่งที่แก้ไขในโค้ด",
    "fixed_code": "โค้ด TypeScript ฉบับสมบูรณ์ที่แก้ไขแล้ว (ไม่ต้องครอบด้วย ```typescript)"
}}
"""
        model_name = os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite")
        text_response, usage_metadata = call_gemini(prompt, model_name=model_name)

        if usage_metadata:
            try:
                from db_ingestion import log_api_usage
                actual_model = get_actual_model_for_usage(model_name)
                log_api_usage("Agent_5_Test_Runner", actual_model, usage_metadata)
            except Exception as log_err:
                logger.warning(f"Failed to log API usage in Agent 5: {log_err}")

        healing_result = _extract_json_object(text_response)

        fixed_code = (healing_result.get('fixed_code') or '').strip()
        fixed_code = re.sub(r'^```(?:typescript|ts)?\s*', '', fixed_code)
        fixed_code = re.sub(r'\s*```$', '', fixed_code).strip()
        healing_result['fixed_code'] = fixed_code

        # Persist the healed code back to PLAYWRIGHT_TESTS_DIR only if safe
        try:
            if fixed_code:
                _validate_playwright_test_code(fixed_code)
                os.makedirs(os.path.dirname(target_file), exist_ok=True)
                with open(target_file, 'w', encoding='utf-8') as f:
                    f.write(fixed_code)
                healing_result['saved_to_disk'] = True
        except Exception as save_err:
            logger.warning(f"Could not overwrite healed test file {clean_rel}: {save_err}")
            healing_result['saved_to_disk'] = False

        return True, healing_result

    except ValueError as ve:
        return False, str(ve)
    except Exception as e:
        logger.error(f"Error in Agent 5 Self-Healing: {e}", exc_info=True)
        return False, "เกิดข้อผิดพลาดระหว่างการวิเคราะห์ Self-Healing"


def save_playwright_test_code(filename: str, code: str):
    """Saves user-edited Playwright TypeScript code safely to disk inside PLAYWRIGHT_TESTS_DIR."""
    try:
        _, target_file, clean_rel = _resolve_test_file(filename)
        code_str = code if isinstance(code, str) else ''
        _validate_playwright_test_code(code_str)
        os.makedirs(os.path.dirname(target_file), exist_ok=True)
        with open(target_file, 'w', encoding='utf-8') as f:
            f.write(code_str)
        return True, f"บันทึกสคริปต์ {clean_rel} เรียบร้อยแล้ว"
    except ValueError as ve:
        return False, str(ve)
    except Exception as e:
        logger.error(f"Error saving test code {filename}: {e}", exc_info=True)
        return False, "ไม่สามารถบันทึกไฟล์สคริปต์ทดสอบได้"
