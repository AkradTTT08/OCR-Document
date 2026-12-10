import subprocess
import os
import re
import json
import logging
import shutil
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
    Prefers direct `node <cli.js>` invocation when available to bypass Windows .cmd wrappers.
    """
    node_bin = shutil.which("node")
    for rel_cli in (
        os.path.join("node_modules", "@playwright", "test", "cli.js"),
        os.path.join("node_modules", "playwright", "cli.js"),
    ):
        cli_js = os.path.join(tests_dir, rel_cli)
        if node_bin and os.path.isfile(cli_js):
            return [node_bin, cli_js, "test", "--reporter=list", "--", clean_rel]

    local_pw_bin = os.path.join(
        tests_dir,
        "node_modules",
        ".bin",
        "playwright.cmd" if os.name == "nt" else "playwright",
    )
    if os.path.isfile(local_pw_bin):
        return [local_pw_bin, "test", "--reporter=list", "--", clean_rel]
    return None


def run_playwright_test(filename: str):
    """
    Agent 5 (Part 1): Test Runner
    Executes the generated Playwright test script from PLAYWRIGHT_TESTS_DIR
    using shell=False, strict path/extension validation, code safety checks,
    and a secret-stripped subprocess environment.
    """
    if os.environ.get("SPECTRA_ENABLE_PLAYWRIGHT_RUNNER", "true").strip().lower() in ("0", "false", "no", "off"):
        return False, "Playwright test execution is disabled by server policy (SPECTRA_ENABLE_PLAYWRIGHT_RUNNER=false)"

    try:
        tests_dir, target_file, clean_rel = _resolve_test_file(filename)
        if not os.path.isfile(target_file):
            return False, f"ไม่พบไฟล์สคริปต์ทดสอบ '{clean_rel}'"

        with open(target_file, "r", encoding="utf-8", errors="replace") as f:
            disk_code = f.read()
        _validate_playwright_test_code(disk_code)

        initialize_playwright_env(tests_dir)

        cmd_args = _build_playwright_command(tests_dir, clean_rel)
        if not cmd_args:
            return False, (
                "ยังไม่ได้ติดตั้ง @playwright/test ในโฟลเดอร์รันทดสอบ\n"
                "กรุณาติดตั้ง @playwright/test และ chromium ใน workspace ทดสอบก่อนใช้งาน"
            )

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
            env=_build_sanitized_subprocess_env(),
            timeout=120,
        )

        output = ((process.stdout or "") + "\n" + (process.stderr or "")).strip()
        success = process.returncode == 0
        return success, output

    except ValueError as ve:
        return False, str(ve)
    except subprocess.TimeoutExpired:
        return False, "การรันสคริปต์ Playwright หมดเวลา (Timeout เกิน 120 วินาที)"
    except Exception as e:
        logger.error(f"Error running test {filename}: {e}", exc_info=True)
        return False, "เกิดข้อผิดพลาดระหว่างการรันสคริปต์ Playwright"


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
