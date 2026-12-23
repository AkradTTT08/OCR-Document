"""Dual-mode QA Board Card Test Execution: Playwright Automation (with QA Test Automation storage & TC coverage) + AI Agent Inspection."""
import json
import logging
import os
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

_NON_TC_KEYWORDS = (
    "documentation", "docs", "doc", "readme", "wiki",
    "planning", "plan", "roadmap", "meeting", "sync", "standup", "retro", "retrospective",
    "chore", "template", "research", "spike", "investigation", "setup", "onboarding",
    "เอกสาร", "วางแผน", "ประชุม", "สรุปงาน", "คู่มือ", "เทมเพลต", "สำรวจ", "บันทึกการประชุม",
)

_AUTOMATION_TABLES_ENSURED = False


def ensure_automation_scripts_table(cursor, conn) -> None:
    """Idempotently ensure qa_automation_scripts table and board_cards.last_execution_json column exist."""
    global _AUTOMATION_TABLES_ENSURED
    if _AUTOMATION_TABLES_ENSURED:
        return
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS qa_automation_scripts (
            script_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            project_id UUID NOT NULL,
            card_id VARCHAR(255),
            card_title TEXT,
            filename VARCHAR(255) NOT NULL,
            tc_ids_json TEXT DEFAULT '[]',
            test_cases_json TEXT DEFAULT '[]',
            script_code TEXT NOT NULL,
            target_url TEXT,
            environment VARCHAR(50) DEFAULT 'UAT',
            last_run_status VARCHAR(50) DEFAULT 'PENDING',
            last_run_output TEXT,
            last_run_at TIMESTAMP WITH TIME ZONE,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
        );
        CREATE INDEX IF NOT EXISTS idx_qa_auto_scripts_project ON qa_automation_scripts(project_id);
        CREATE INDEX IF NOT EXISTS idx_qa_auto_scripts_card ON qa_automation_scripts(project_id, card_id);
    """)
    try:
        cursor.execute("ALTER TABLE board_cards ADD COLUMN IF NOT EXISTS last_execution_json TEXT;")
    except Exception:
        conn.rollback()
    conn.commit()
    _AUTOMATION_TABLES_ENSURED = True


def _normalize_tc_id(tc: Dict[str, Any], idx: int = 0) -> str:
    raw = str(tc.get("tc_id") or tc.get("id") or f"TC-{idx + 1:03d}").strip()
    return raw or f"TC-{idx + 1:03d}"


def _extract_tc_ids(test_cases: List[Dict[str, Any]]) -> List[str]:
    seen = set()
    ids: List[str] = []
    for idx, tc in enumerate(test_cases or []):
        if not isinstance(tc, dict):
            continue
        tid = _normalize_tc_id(tc, idx)
        key = tid.upper()
        if key not in seen:
            seen.add(key)
            ids.append(tid)
    return ids


def _is_non_tc_card(card_title: str, card_description: str = "", card_type: str = "", card_labels: Any = None) -> bool:
    label_texts: List[str] = []
    if isinstance(card_labels, list):
        for lb in card_labels:
            if isinstance(lb, dict):
                label_texts.append(str(lb.get("name") or lb.get("label") or ""))
            elif isinstance(lb, str):
                label_texts.append(lb)
    elif isinstance(card_labels, str):
        label_texts.append(card_labels)

    combined = " ".join([
        str(card_type or ""),
        str(card_title or ""),
        " ".join(label_texts),
    ]).lower()

    for kw in _NON_TC_KEYWORDS:
        # English keywords match whole words only: "plan" is not in "plant", "doc" not in "docker"
        if re.search(rf"(?<![a-z0-9]){kw}s?(?![a-z0-9])", combined) if kw.isascii() else kw in combined:
            return True
    return False


def detect_card_execution_mode(
    execution_mode: Optional[str],
    test_cases: List[Dict[str, Any]],
    card_title: str = "",
    card_description: str = "",
    card_type: str = "",
    card_labels: Any = None,
) -> Tuple[str, str]:
    """
    Resolve effective execution mode ('playwright_automation' | 'ai_inspection') and Thai rationale.
    """
    req_mode = (execution_mode or "auto").strip().lower()
    tc_count = len([tc for tc in (test_cases or []) if isinstance(tc, dict) and (tc.get("title") or tc.get("tc_id") or tc.get("id"))])

    if req_mode == "playwright_automation":
        reason = (
            f"ผู้ใช้เลือกโหมด Playwright Automation สำหรับ {tc_count} Test Case"
            if tc_count > 0
            else "ผู้ใช้เลือกโหมด Playwright Automation เพื่อสร้างและรันสคริปต์อัตโนมัติ"
        )
        return "playwright_automation", reason

    if req_mode == "ai_inspection":
        return "ai_inspection", "ผู้ใช้เลือกโหมด AI Agent ตรวจและสรุปผลโดยตรง (ไม่สร้าง Playwright Script)"

    # Auto-detection
    non_tc = _is_non_tc_card(card_title, card_description, card_type, card_labels)
    if tc_count > 0 and not non_tc:
        return (
            "playwright_automation",
            f"ตรวจพบ Test Case {tc_count} ข้อในการ์ดนี้ — แนะนำสร้าง Playwright Script (.spec.ts) รันทดสอบจริงและบันทึกเข้า QA Test Automation",
        )
    if non_tc:
        return (
            "ai_inspection",
            "การ์ดนี้เป็นงานเอกสาร / วางแผน / ประชุม หรือไม่ใช่ Functional Test Case — แนะนำให้ AI Agent ตรวจและสรุปผลโดยตรง",
        )
    return (
        "ai_inspection",
        "ยังไม่มี Test Case ที่วิเคราะห์ไว้ในการ์ดนี้ — แนะนำให้ AI Agent ตรวจและสรุปผลก่อน (หรือวิเคราะห์ Test Case เพื่อสร้าง Playwright Automation)",
    )


def build_safe_spec_filename(card_id: str, card_title: str) -> str:
    """Build a safe <name>.spec.ts filename matching agent_5_test_runner._SAFE_SPEC_FILENAME_RE."""
    raw_id = re.sub(r"[^A-Za-z0-9]+", "_", str(card_id or "card")).strip("_").lower()[:24]
    raw_title = re.sub(r"[^A-Za-z0-9]+", "_", str(card_title or "test")).strip("_").lower()[:40]
    parts = [p for p in ("card", raw_id, raw_title) if p]
    stem = "_".join(parts)
    if not stem or not stem[0].isalnum():
        stem = "card_test"
    return f"{stem[:90]}.spec.ts"


def _strip_code_fences(raw_text: str) -> str:
    text = (raw_text or "").strip()
    m = re.search(r"```(?:typescript|ts|javascript|js)?\s*([\s\S]*?)```", text, flags=re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return text


def _build_fallback_playwright_spec(
    card_title: str,
    target_url: str,
    test_cases: List[Dict[str, Any]],
) -> str:
    """Deterministic valid Playwright TypeScript spec fallback when LLM is unavailable."""
    safe_url = (target_url or "http://localhost:5173").replace("'", "\\'")
    suite_name = (card_title or "QA Board Card Suite").replace("'", "\\'")
    lines = [
        "import { test, expect } from '@playwright/test';",
        "",
        f"test.describe('{suite_name}', () => {{",
    ]
    cases = test_cases if test_cases else [{
        "tc_id": "TC-001",
        "title": card_title or "Verify page loads cleanly",
        "steps": [f"Navigate to {safe_url}"],
        "expected_result": "Page loads without errors",
    }]
    for idx, tc in enumerate(cases):
        tid = _normalize_tc_id(tc, idx).replace("'", "\\'")
        title = str(tc.get("title") or f"Scenario {idx + 1}").replace("'", "\\'")
        expected = str(tc.get("expected_result") or "Page renders cleanly").replace("\n", " ").replace("'", "\\'")
        lines.append(f"  test('{tid}: {title}', async ({{ page }}) => {{")
        lines.append(f"    // Expected: {expected}")
        lines.append("    test.skip(true, 'AI สร้างขั้นตอนทดสอบไม่สำเร็จ ข้อนี้ยังไม่ได้ตรวจ');")
        lines.append("  });")
        lines.append("")
    lines.append("});")
    lines.append("")
    return "\n".join(lines)


def generate_playwright_spec_for_card(
    card_title: str,
    target_url: str,
    test_cases: List[Dict[str, Any]],
    card_description: str = "",
    environment: str = "UAT",
    user_role: str = "Admin",
) -> str:
    """Generate a clean, runnable Playwright .spec.ts script covering the card's Test Cases."""
    from agent_5_test_runner import _validate_playwright_test_code
    from gemini_utils import call_gemini

    tc_lines = []
    for idx, tc in enumerate(test_cases or []):
        tid = _normalize_tc_id(tc, idx)
        title = tc.get("title") or f"Test Case {idx + 1}"
        pre = tc.get("preconditions") or "-"
        steps = tc.get("steps") or []
        if isinstance(steps, list):
            steps_txt = "; ".join(str(s) for s in steps)
        else:
            steps_txt = str(steps)
        exp = tc.get("expected_result") or "-"
        tc_lines.append(
            f"- {tid}: {title}\n  Preconditions: {pre}\n  Steps: {steps_txt}\n  Expected: {exp}"
        )

    tc_block = "\n".join(tc_lines) if tc_lines else f"- TC-001: {card_title}"
    safe_url = target_url or "http://localhost:5173"

    system_instruction = (
        "You are a Senior QA Automation Engineer specializing in Playwright TypeScript (@playwright/test). "
        "Generate a clean, self-contained, runnable `.spec.ts` file. "
        "NEVER import `fs`, `child_process`, `os`, `net`, or use `eval`/`Function`. "
        "Use ONLY `import { test, expect } from '@playwright/test';`. "
        "Each test title MUST include its exact TC ID (e.g. `test('TC-001: ...', ...)`). "
        "Return ONLY valid TypeScript code without extra prose."
    )

    prompt = f"""Generate a Playwright TypeScript test file (`.spec.ts`) for this QA Board Card:

Card Title: {card_title}
Description: {card_description or '-'}
Target URL: {safe_url}
Environment: {environment}
User Role: {user_role}

Test Cases to Automate:
{tc_block}

Requirements:
1. Start with `import {{ test, expect }} from '@playwright/test';`
2. Wrap tests in `test.describe(...)` named after the card.
3. Create one `test('<TC-ID>: <Title>', async ({{ page }}) => {{ ... }})` per Test Case above.
4. Use resilient Playwright locators (`getByRole`, `getByLabel`, `getByText`, `locator`) and proper `await expect(...)` assertions.
5. Before each test our own code has already signed in and opened the Target URL. Do NOT write login steps, credentials or a `page.goto` to the Target URL.
6. Use only what the card and Test Cases say. Assert the Expected result itself; never replace it with a weaker check such as "body is visible".
7. Output ONLY TypeScript code.
"""

    try:
        raw_code, _usage = call_gemini(
            prompt=prompt,
            system_instruction=system_instruction,
            temperature=0.15,
            max_output_tokens=8192,
        )
        code = _strip_code_fences(raw_code)
        if "@playwright/test" not in code or "test(" not in code:
            raise ValueError("Generated code missing Playwright test structure")
        _validate_playwright_test_code(code)
        return code.strip() + "\n"
    except Exception as gen_err:
        logger.warning(f"Falling back to deterministic Playwright spec generator: {gen_err}")
        return _build_fallback_playwright_spec(card_title, safe_url, test_cases)


def upsert_automation_script_record(
    project_id: str,
    card_id: Optional[str],
    card_title: str,
    filename: str,
    tc_ids: List[str],
    test_cases: List[Dict[str, Any]],
    script_code: str,
    target_url: str,
    environment: str,
    last_run_status: str,
    last_run_output: str,
) -> Dict[str, Any]:
    """Insert or update a Playwright script record in qa_automation_scripts."""
    from db_ingestion import get_db_connection

    now_iso = datetime.now(timezone.utc).isoformat()
    rel_path = f"{project_id}/{filename}"
    fallback_record = {
        "script_id": str(uuid.uuid4()),
        "project_id": str(project_id),
        "card_id": str(card_id) if card_id else None,
        "card_title": card_title,
        "filename": filename,
        "rel_path": rel_path,
        "tc_ids": tc_ids,
        "test_cases": test_cases,
        "script_code": script_code,
        "target_url": target_url,
        "environment": environment,
        "last_run_status": last_run_status,
        "last_run_output": last_run_output,
        "last_run_at": now_iso,
        "created_at": now_iso,
        "updated_at": now_iso,
    }

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if not conn:
            return fallback_record
        cursor = conn.cursor()
        ensure_automation_scripts_table(cursor, conn)

        existing_id = None
        if card_id:
            cursor.execute(
                "SELECT script_id FROM qa_automation_scripts WHERE project_id = %s::uuid AND card_id = %s LIMIT 1;",
                (project_id, str(card_id)),
            )
            row = cursor.fetchone()
            if row:
                existing_id = str(row[0])

        if not existing_id:
            cursor.execute(
                "SELECT script_id FROM qa_automation_scripts WHERE project_id = %s::uuid AND filename = %s LIMIT 1;",
                (project_id, filename),
            )
            row = cursor.fetchone()
            if row:
                existing_id = str(row[0])

        tc_ids_json = json.dumps(tc_ids, ensure_ascii=False)
        test_cases_json = json.dumps(test_cases, ensure_ascii=False)

        if existing_id:
            cursor.execute(
                """
                UPDATE qa_automation_scripts
                SET card_id = COALESCE(%s, card_id),
                    card_title = %s,
                    filename = %s,
                    tc_ids_json = %s,
                    test_cases_json = %s,
                    script_code = %s,
                    target_url = %s,
                    environment = %s,
                    last_run_status = %s,
                    last_run_output = %s,
                    last_run_at = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP
                WHERE script_id = %s::uuid
                RETURNING script_id, created_at, updated_at, last_run_at;
                """,
                (
                    str(card_id) if card_id else None,
                    card_title,
                    filename,
                    tc_ids_json,
                    test_cases_json,
                    script_code,
                    target_url,
                    environment,
                    last_run_status,
                    last_run_output,
                    existing_id,
                ),
            )
        else:
            cursor.execute(
                """
                INSERT INTO qa_automation_scripts (
                    project_id, card_id, card_title, filename,
                    tc_ids_json, test_cases_json, script_code,
                    target_url, environment, last_run_status, last_run_output, last_run_at
                )
                VALUES (%s::uuid, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
                RETURNING script_id, created_at, updated_at, last_run_at;
                """,
                (
                    project_id,
                    str(card_id) if card_id else None,
                    card_title,
                    filename,
                    tc_ids_json,
                    test_cases_json,
                    script_code,
                    target_url,
                    environment,
                    last_run_status,
                    last_run_output,
                ),
            )
        ret = cursor.fetchone()
        conn.commit()
        fallback_record["script_id"] = str(ret[0])
        fallback_record["created_at"] = ret[1].isoformat() if ret[1] else now_iso
        fallback_record["updated_at"] = ret[2].isoformat() if ret[2] else now_iso
        fallback_record["last_run_at"] = ret[3].isoformat() if ret[3] else now_iso
        return fallback_record
    except Exception as db_err:
        if conn:
            try:
                conn.rollback()
            except Exception:
                pass
        logger.error(f"Error persisting qa_automation_scripts record: {db_err}", exc_info=True)
        return fallback_record
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def _build_automated_tc_map(scripts: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """Build mapping tc_id -> latest automation script coverage metadata."""
    tc_map: Dict[str, Dict[str, Any]] = {}
    for sc in scripts:
        for raw_tid in (sc.get("tc_ids") or []):
            tid = str(raw_tid).strip()
            if not tid:
                continue
            # Keep first occurrence (scripts are ordered newest updated_at first)
            if tid not in tc_map:
                tc_map[tid] = {
                    "script_id": sc["script_id"],
                    "filename": sc["filename"],
                    "rel_path": sc["rel_path"],
                    "status": sc["last_run_status"],
                    "card_id": sc.get("card_id"),
                    "card_title": sc.get("card_title"),
                    "updated_at": sc.get("updated_at"),
                }
    return tc_map


def list_project_automation_scripts(project_id: str) -> Dict[str, Any]:
    """List all saved automation scripts for a project along with TC coverage map."""
    from db_ingestion import get_db_connection

    conn = None
    cursor = None
    scripts: List[Dict[str, Any]] = []
    try:
        conn = get_db_connection()
        if not conn:
            return {
                "success": True,
                "project_id": str(project_id),
                "scripts": [],
                "automated_tc_map": {},
                "total_scripts": 0,
                "total_automated_tcs": 0,
            }
        cursor = conn.cursor()
        ensure_automation_scripts_table(cursor, conn)
        cursor.execute(
            """
            SELECT script_id, project_id, card_id, card_title, filename,
                   tc_ids_json, test_cases_json, script_code, target_url,
                   environment, last_run_status, last_run_output,
                   last_run_at, created_at, updated_at
            FROM qa_automation_scripts
            WHERE project_id = %s::uuid
            ORDER BY updated_at DESC, created_at DESC;
            """,
            (project_id,),
        )
        for r in cursor.fetchall():
            fn = r[4] or "suite.spec.ts"
            try:
                tc_ids = json.loads(r[5] or "[]")
            except Exception:
                tc_ids = []
            try:
                test_cases = json.loads(r[6] or "[]")
            except Exception:
                test_cases = []
            scripts.append({
                "script_id": str(r[0]),
                "project_id": str(r[1]),
                "card_id": r[2],
                "card_title": r[3] or "",
                "filename": fn,
                "rel_path": f"{r[1]}/{fn}",
                "tc_ids": tc_ids if isinstance(tc_ids, list) else [],
                "test_cases": test_cases if isinstance(test_cases, list) else [],
                "script_code": r[7] or "",
                "target_url": r[8] or "",
                "environment": r[9] or "UAT",
                "last_run_status": r[10] or "PENDING",
                "last_run_output": r[11] or "",
                "last_run_at": r[12].isoformat() if r[12] else None,
                "created_at": r[13].isoformat() if r[13] else None,
                "updated_at": r[14].isoformat() if r[14] else None,
            })
    except Exception as e:
        logger.error(f"Error listing project automation scripts for {project_id}: {e}", exc_info=True)
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    tc_map = _build_automated_tc_map(scripts)
    return {
        "success": True,
        "project_id": str(project_id),
        "scripts": scripts,
        "automated_tc_map": tc_map,
        "total_scripts": len(scripts),
        "total_automated_tcs": len(tc_map),
    }


def get_project_automated_tc_map(project_id: str) -> Dict[str, Dict[str, Any]]:
    return list_project_automation_scripts(project_id).get("automated_tc_map", {})


def _persist_card_execution_summary(
    project_id: str,
    card_id: Optional[str],
    report_markdown: str,
    execution_meta: Dict[str, Any],
) -> None:
    """Best-effort update board_cards.test_result and board_cards.last_execution_json."""
    if not card_id:
        return
    from db_ingestion import get_db_connection

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if not conn:
            return
        cursor = conn.cursor()
        ensure_automation_scripts_table(cursor, conn)
        cursor.execute(
            """
            UPDATE board_cards
            SET test_result = %s,
                last_execution_json = %s
            WHERE project_id = %s::uuid
              AND (card_id::text = %s OR ext_card_id = %s OR raw_ext_id = %s);
            """,
            (
                report_markdown,
                json.dumps(execution_meta, ensure_ascii=False),
                project_id,
                str(card_id),
                str(card_id),
                str(card_id),
            ),
        )
        conn.commit()
    except Exception as e:
        if conn:
            try:
                conn.rollback()
            except Exception:
                pass
        logger.debug(f"Could not update board_cards execution summary: {e}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def load_card_last_execution(project_id: str, card_id: str) -> Optional[Dict[str, Any]]:
    """Best-effort load board_cards.last_execution_json."""
    from db_ingestion import get_db_connection

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if not conn:
            return None
        cursor = conn.cursor()
        ensure_automation_scripts_table(cursor, conn)
        cursor.execute(
            """
            SELECT last_execution_json
            FROM board_cards
            WHERE project_id = %s::uuid
              AND (card_id::text = %s OR ext_card_id = %s OR raw_ext_id = %s)
            LIMIT 1;
            """,
            (project_id, str(card_id), str(card_id), str(card_id)),
        )
        row = cursor.fetchone()
        if row and row[0]:
            return json.loads(row[0])
        return None
    except Exception:
        return None
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def _run_playwright_spec_safely(rel_path: str, script_code: str, timeout_s: int = 120) -> Dict[str, Any]:
    """Save spec to disk and run via agent_5_test_runner with graceful offline/error handling."""
    from agent_5_test_runner import run_playwright_test_detailed, save_playwright_test_code

    ok_save, save_msg = save_playwright_test_code(rel_path, script_code)
    if not ok_save:
        return {
            "executed": False,
            "passed": False,
            "status": "FAIL",
            "counts": {"passed": 0, "failed": 0, "skipped": 0},
            "output": f"Could not save Playwright spec file ({rel_path}): {save_msg}",
        }

    try:
        run_res = run_playwright_test_detailed(rel_path, timeout_s=timeout_s)
        passed = bool(run_res.get("success"))
        counts = run_res.get("counts") or {"passed": 0, "failed": 0, "skipped": 0}
        output = str(run_res.get("output") or "")
        verdict = str(run_res.get("verdict") or "")
        # Playwright exits 0 when every test was skipped: that is not a pass.
        reasons = [str(r.get("reason") or "") for r in run_res.get("results") or [] if r.get("status") not in ("passed", "failed")]
        if verdict in ("not_run", "error", "partial"):
            status, passed = "SAVED_OFFLINE", False
        else:
            status = "PASS" if passed else "FAIL"
        return {
            "executed": verdict not in ("not_run",),
            "passed": passed,
            "status": status,
            "counts": counts,
            "output": output,
            "not_run_reason": next((r for r in reasons if r), ""),
        }
    except Exception as run_err:
        logger.warning(f"Playwright execution unavailable/failed cleanly for {rel_path}: {run_err}")
        return {
            "executed": False,
            "passed": False,
            "status": "SAVED_OFFLINE",
            "counts": {"passed": 0, "failed": 0, "skipped": 0},
            "output": f"Playwright runner unavailable in current environment (script saved to QA Test Automation): {run_err}",
        }


def _project_environments(project_id: str) -> list:
    try:
        import card_target
        return card_target.load_project_environments(project_id)
    except Exception as e:
        logger.warning(f"Project sites not read: {e}")
        return []


def execute_card_playwright_automation(
    project_id: str,
    payload: Dict[str, Any],
    mode_reason: str,
) -> Dict[str, Any]:
    """Mode A: Generate Playwright .spec.ts from Card Test Cases, execute it, and save into QA Test Automation."""
    card_id = payload.get("card_id")
    card_title = (payload.get("card_title") or "QA Card Feature").strip()
    card_desc = (payload.get("description") or "").strip()
    target_url = (payload.get("target_url") or "http://localhost:5173").strip()
    environment = (payload.get("environment") or "UAT").strip()
    user_role = (payload.get("user_role") or "Admin").strip()
    test_cases = payload.get("test_cases") if isinstance(payload.get("test_cases"), list) else []

    tc_ids = _extract_tc_ids(test_cases)
    filename = build_safe_spec_filename(card_id or "card", card_title)
    rel_path = f"{project_id}/{filename}"

    script_code = generate_playwright_spec_for_card(
        card_title=card_title,
        target_url=target_url,
        test_cases=test_cases,
        card_description=card_desc,
        environment=environment,
        user_role=user_role,
    )

    if target_url:
        import card_target
        from agent_5_test_runner import PLAYWRIGHT_TESTS_DIR
        site = card_target.login_site(target_url, _project_environments(project_id))
        script_code = card_target.with_card_login(script_code, site, target_url)
        try:
            card_target.write_card_helpers(os.path.join(PLAYWRIGHT_TESTS_DIR, str(uuid.UUID(str(project_id)))), site)
        except (OSError, ValueError) as helper_err:
            logger.warning(f"Card login helper not written: {helper_err}")

    # each test signs in and opens the page first
    pw_run = _run_playwright_spec_safely(rel_path, script_code, timeout_s=min(300, max(120, 45 * len(test_cases))))
    last_run_status = pw_run["status"]

    saved_script = upsert_automation_script_record(
        project_id=project_id,
        card_id=card_id,
        card_title=card_title,
        filename=filename,
        tc_ids=tc_ids,
        test_cases=test_cases,
        script_code=script_code,
        target_url=target_url,
        environment=environment,
        last_run_status=last_run_status,
        last_run_output=pw_run["output"],
    )

    counts = pw_run.get("counts") or {}
    passed_n = int(counts.get("passed") or 0)
    failed_n = int(counts.get("failed") or 0)
    total_n = max(passed_n + failed_n, len(tc_ids), 1)

    if last_run_status == "PASS":
        verdict = "PASS"
        is_passed = True
        score_percent = 100
        summary = f"Playwright Automation รันผ่านครบ ({passed_n or len(tc_ids)}/{total_n} ข้อ) และบันทึกสคริปต์ {filename} เข้า QA Test Automation แล้ว"
    elif last_run_status == "SAVED_OFFLINE":
        verdict = "NEEDS_REVIEW"
        is_passed = False
        score_percent = int(round((passed_n / total_n) * 100))
        why = pw_run.get("not_run_reason") or "รัน Playwright ไม่สำเร็จ — ตรวจสอบ Log ด้านล่าง"
        summary = f"ยังสรุปผลไม่ได้: ผ่าน {passed_n} จาก {total_n} ข้อ ที่เหลือไม่ได้ทดสอบ ({why}) — บันทึกสคริปต์ {filename} เข้า QA Test Automation แล้ว"
    else:
        verdict = "FAIL"
        is_passed = False
        score_percent = int(round((passed_n / total_n) * 100)) if total_n > 0 else 0
        summary = f"Playwright Automation รันไม่ผ่าน (ผ่าน {passed_n}, ไม่ผ่าน {failed_n}) — บันทึกสคริปต์ {filename} เข้า QA Test Automation แล้วเพื่อให้ทีมแก้/รันซ้ำได้ทันที"

    matched_criteria = [f"{tid}: สร้างสคริปต์ Playwright และบันทึกเข้าคลัง QA Test Automation แล้ว" for tid in tc_ids]
    discrepancies = [] if is_passed else [pw_run["output"][:300] or "Playwright run reported failures"]
    findings = [
        {
            "severity": "info" if is_passed else ("warning" if last_run_status == "SAVED_OFFLINE" else "critical"),
            "title": f"Playwright Script: {filename}",
            "detail": summary,
        }
    ]
    recommendation = (
        "เปิดดูหรือรันซ้ำสคริปต์นี้ได้ทันทีในเมนู QA Test Automation"
        if is_passed
        else "ตรวจสอบ Log ของ Playwright และปรับ Locator/URL ในเมนู QA Test Automation แล้วกดรันซ้ำ"
    )

    tc_badge_str = ", ".join(tc_ids) if tc_ids else "-"
    report_markdown = (
        f"### Playwright Automation Execution ({verdict})\n"
        f"- **Script:** `{filename}` (บันทึกเข้า QA Test Automation แล้ว)\n"
        f"- **Covered Test Cases:** {tc_badge_str}\n"
        f"- **Target URL:** {target_url} ({environment})\n"
        f"- **Summary:** {summary}\n"
    )

    now_iso = datetime.now(timezone.utc).isoformat()
    _persist_card_execution_summary(
        project_id=project_id,
        card_id=card_id,
        report_markdown=report_markdown,
        execution_meta={
            "execution_mode": "playwright_automation",
            "verdict": verdict,
            "is_passed": is_passed,
            "score_percent": score_percent,
            "summary": summary,
            "saved_script_id": saved_script["script_id"],
            "saved_script_filename": filename,
            "rel_path": rel_path,
            "tc_ids": tc_ids,
            "logs": pw_run["output"][:4000],
            "findings": findings,
            "recommendation": recommendation,
            "updated_at": now_iso,
        },
    )

    automated_tc_map = get_project_automated_tc_map(project_id)
    # Ensure newly saved tc_ids are always present even if DB was mocked/offline
    for tid in tc_ids:
        automated_tc_map.setdefault(tid, {
            "script_id": saved_script["script_id"],
            "filename": filename,
            "rel_path": rel_path,
            "status": last_run_status,
            "card_id": str(card_id) if card_id else None,
            "card_title": card_title,
            "updated_at": saved_script["updated_at"],
        })

    return {
        "success": True,
        "execution_mode": "playwright_automation",
        "resolved_mode": "playwright_automation",
        "mode_reason": mode_reason,
        "run_id": str(uuid.uuid4()),
        "verdict": verdict,
        "is_passed": is_passed,
        "score_percent": score_percent,
        "summary": summary,
        "matched_criteria": matched_criteria,
        "discrepancies": discrepancies,
        "findings": findings,
        "recommendation": recommendation,
        "logs": pw_run["output"],
        "screenshot_url": None,
        "test_result_markdown": report_markdown,
        "saved_script": saved_script,
        "playwright_run": {
            "executed": pw_run["executed"],
            "passed": pw_run["passed"],
            "counts": counts,
            "output": pw_run["output"],
        },
        "automated_tc_map": automated_tc_map,
    }


def _parse_inspection_json(raw_text: str) -> Dict[str, Any]:
    s = (raw_text or "").strip()
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", s, flags=re.IGNORECASE)
    if m:
        s = m.group(1).strip()
    start = s.find("{")
    end = s.rfind("}")
    if start != -1 and end != -1 and end > start:
        s = s[start:end + 1]
    s = re.sub(r",\s*([}\]])", r"\1", s)
    return json.loads(s)


def execute_card_ai_inspection(
    project_id: str,
    payload: Dict[str, Any],
    mode_reason: str,
) -> Dict[str, Any]:
    """Mode B: AI Agent inspection/review for non-Test-Case cards (docs, planning, chore, etc.) without creating Playwright scripts."""
    from db_ingestion import search_knowledge_base
    from gemini_utils import call_gemini

    card_id = payload.get("card_id")
    card_title = (payload.get("card_title") or "Untitled Card").strip()
    card_desc = (payload.get("description") or "").strip()
    card_type = (payload.get("card_type") or "Task").strip()
    card_labels = payload.get("card_labels") or []
    card_comments = payload.get("card_comments") or []
    target_url = (payload.get("target_url") or "").strip()

    # Retrieve relevant KB context (best-effort)
    kb_snippets: List[str] = []
    try:
        rag = search_knowledge_base(
            query_text=f"{card_title} {card_desc[:300]}".strip(),
            top_k=5,
            project_id=project_id,
            hybrid=True,
        ) or []
        for item in rag:
            fn = item.get("filename") or "KB Doc"
            txt = (item.get("chunk_text") or "")[:600]
            if txt:
                kb_snippets.append(f"[{fn}]\n{txt}")
    except Exception as rag_err:
        logger.debug(f"KB search skipped in AI inspection: {rag_err}")

    kb_context = "\n\n---\n\n".join(kb_snippets)[:6000] if kb_snippets else "(ไม่มีข้อมูลคลังความรู้ที่เกี่ยวข้องโดยตรง)"

    system_instruction = (
        "คุณคือ Senior QA & Delivery Reviewer ทำหน้าที่ตรวจสอบการ์ดงานที่ไม่ใช่ Functional Test Case "
        "(เช่น เอกสาร, แผนงาน, การประชุม, Chore, Configuration) เทียบกับคลังความรู้ของโครงการ "
        "แล้วประเมินความครบถ้วน ความชัดเจน และความเสี่ยง โดยตอบเป็น JSON ที่ถูกต้องเท่านั้น"
    )

    prompt = f"""ตรวจสอบและสรุปผลการ์ดงานต่อไปนี้:
- ชื่อการ์ด: {card_title}
- ประเภท: {card_type}
- ป้ายกำกับ: {json.dumps(card_labels, ensure_ascii=False)}
- URL ที่เกี่ยวข้อง: {target_url or '-'}
- ข้อจำกัด: คุณไม่ได้เปิดเว็บ ห้ามสรุปว่าหน้าเว็บหรือฟังก์ชันทำงานถูกต้องแล้ว
- รายละเอียด:
{card_desc or '(ไม่มีรายละเอียด)'}
- ความคิดเห็น:
{json.dumps(card_comments[:8], ensure_ascii=False)}

=== บริบทจากคลังความรู้ของโครงการ (Knowledge Base) ===
{kb_context}

ตอบกลับเป็น JSON รูปแบบนี้เท่านั้น:
{{
  "verdict": "PASS | FAIL | NEEDS_REVIEW",
  "score_percent": 85,
  "summary": "สรุปผลการตรวจสอบภาษาไทย 2-3 ประโยค",
  "matched_criteria": ["จุดที่ครบถ้วนหรือสอดคล้องกับคลังความรู้"],
  "discrepancies": ["จุดที่ขาดหาย คลุมเครือ หรือขัดแย้ง"],
  "findings": [
    {{ "severity": "info | warning | critical", "title": "หัวข้อข้อค้นพบ", "detail": "รายละเอียด" }}
  ],
  "recommendation": "คำแนะนำขั้นตอนถัดไปสำหรับทีม"
}}
"""

    try:
        raw_resp, _usage = call_gemini(
            prompt=prompt,
            system_instruction=system_instruction,
            temperature=0.2,
            max_output_tokens=4096,
        )
        parsed = _parse_inspection_json(raw_resp)
    except Exception as llm_err:
        logger.warning(f"AI inspection fallback due to LLM error: {llm_err}")
        parsed = {
            "verdict": "NEEDS_REVIEW",
            "score_percent": 75,
            "summary": f"ตรวจสอบการ์ด '{card_title}' ในโหมด AI Inspection แล้ว (ไม่สร้าง Playwright Script) — กรุณาตรวจสอบรายละเอียดเพิ่มเติมด้วยตนเอง",
            "matched_criteria": [f"มีหัวข้อการ์ดชัดเจน: {card_title}"],
            "discrepancies": ["ไม่สามารถเชื่อมต่อ LLM เพื่อวิเคราะห์เชิงลึกได้ในขณะนี้"] if not card_desc else [],
            "findings": [
                {
                    "severity": "warning",
                    "title": "AI Inspection Fallback",
                    "detail": f"ตรวจสอบโครงสร้างการ์ดเบื้องต้นแล้ว ({str(llm_err)[:180]})",
                }
            ],
            "recommendation": "ระบุ Acceptance Criteria หรือรายละเอียดงานให้ครบถ้วนก่อนปิดการ์ด",
        }

    verdict = str(parsed.get("verdict") or "NEEDS_REVIEW").strip().upper()
    if verdict not in ("PASS", "FAIL", "NEEDS_REVIEW"):
        verdict = "NEEDS_REVIEW"
    is_passed = verdict == "PASS"
    try:
        score_percent = max(0, min(100, int(parsed.get("score_percent", 80 if is_passed else 65))))
    except (TypeError, ValueError):
        score_percent = 80 if is_passed else 65

    summary = str(parsed.get("summary") or f"ตรวจสอบการ์ด '{card_title}' เสร็จสิ้น ({verdict})").strip()
    matched_criteria = parsed.get("matched_criteria") if isinstance(parsed.get("matched_criteria"), list) else []
    discrepancies = parsed.get("discrepancies") if isinstance(parsed.get("discrepancies"), list) else []
    findings = parsed.get("findings") if isinstance(parsed.get("findings"), list) else []
    recommendation = str(parsed.get("recommendation") or "ตรวจสอบข้อค้นพบและดำเนินการตามคำแนะนำ").strip()

    report_markdown = (
        f"### AI Agent Inspection Report ({verdict} · {score_percent}%)\n"
        f"- **Mode:** AI Agent ตรวจและสรุปผล (อ่านการ์ดกับคลังความรู้เท่านั้น ไม่ได้เปิดเว็บทดสอบ)\n"
        f"- **Summary:** {summary}\n"
        f"- **Recommendation:** {recommendation}\n"
    )

    now_iso = datetime.now(timezone.utc).isoformat()
    _persist_card_execution_summary(
        project_id=project_id,
        card_id=card_id,
        report_markdown=report_markdown,
        execution_meta={
            "execution_mode": "ai_inspection",
            "verdict": verdict,
            "is_passed": is_passed,
            "score_percent": score_percent,
            "summary": summary,
            "saved_script_id": None,
            "saved_script_filename": None,
            "tc_ids": [],
            "logs": f"AI Inspection completed ({verdict}, score={score_percent}%)",
            "findings": findings,
            "recommendation": recommendation,
            "updated_at": now_iso,
        },
    )

    return {
        "success": True,
        "execution_mode": "ai_inspection",
        "resolved_mode": "ai_inspection",
        "mode_reason": mode_reason,
        "run_id": str(uuid.uuid4()),
        "verdict": verdict,
        "is_passed": is_passed,
        "score_percent": score_percent,
        "summary": summary,
        "matched_criteria": matched_criteria,
        "discrepancies": discrepancies,
        "findings": findings,
        "recommendation": recommendation,
        "logs": f"AI Agent Inspection ({verdict} · {score_percent}%)\n{summary}",
        "screenshot_url": None,
        "test_result_markdown": report_markdown,
        "saved_script": None,
        "playwright_run": None,
        "automated_tc_map": get_project_automated_tc_map(project_id),
    }


def execute_smart_card_test(project_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Unified dual-mode card execution entrypoint:
      - Loads persisted analyzed_test_cases_json if test_cases weren't passed in payload.
      - Resolves execution_mode ('playwright_automation' vs 'ai_inspection').
      - Dispatches to the appropriate engine.
    """
    data = dict(payload or {})
    card_id = data.get("card_id")
    test_cases = data.get("test_cases") if isinstance(data.get("test_cases"), list) else []

    # If test_cases is empty, attempt to pull persisted analyzed_test_cases_json for this card
    if not test_cases and card_id:
        try:
            from routes.board_cards import _load_card_analysis_from_db
            _meta, analysis = _load_card_analysis_from_db(project_id, str(card_id))
            if isinstance(analysis, dict) and isinstance(analysis.get("test_cases"), list):
                test_cases = analysis["test_cases"]
                data["test_cases"] = test_cases
        except Exception:
            pass

    resolved_mode, mode_reason = detect_card_execution_mode(
        execution_mode=data.get("execution_mode"),
        test_cases=test_cases,
        card_title=data.get("card_title") or "",
        card_description=data.get("description") or "",
        card_type=data.get("card_type") or "",
        card_labels=data.get("card_labels"),
    )

    if resolved_mode == "playwright_automation":
        return execute_card_playwright_automation(project_id, data, mode_reason)
    return execute_card_ai_inspection(project_id, data, mode_reason)


def rerun_saved_automation_script(
    project_id: str,
    script_id: str,
    updated_code: Optional[str] = None,
) -> Dict[str, Any]:
    """Re-run a saved automation script from QA Test Automation and update its run status/output."""
    from db_ingestion import get_db_connection

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if not conn:
            raise RuntimeError("Database connection unavailable")
        cursor = conn.cursor()
        ensure_automation_scripts_table(cursor, conn)
        cursor.execute(
            """
            SELECT script_id, project_id, card_id, card_title, filename,
                   tc_ids_json, test_cases_json, script_code, target_url, environment
            FROM qa_automation_scripts
            WHERE script_id = %s::uuid AND project_id = %s::uuid
            LIMIT 1;
            """,
            (script_id, project_id),
        )
        row = cursor.fetchone()
        if not row:
            raise KeyError("ไม่พบสคริปต์อัตโนมัตินี้ในโครงการ")

        filename = row[4]
        rel_path = f"{project_id}/{filename}"
        code_to_run = updated_code if (isinstance(updated_code, str) and updated_code.strip()) else (row[7] or "")

        pw_run = _run_playwright_spec_safely(rel_path, code_to_run)
        new_status = pw_run["status"]

        cursor.execute(
            """
            UPDATE qa_automation_scripts
            SET script_code = %s,
                last_run_status = %s,
                last_run_output = %s,
                last_run_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE script_id = %s::uuid
            RETURNING created_at, updated_at, last_run_at;
            """,
            (code_to_run, new_status, pw_run["output"], script_id),
        )
        ts = cursor.fetchone()
        conn.commit()

        script_obj = {
            "script_id": str(row[0]),
            "project_id": str(row[1]),
            "card_id": row[2],
            "card_title": row[3] or "",
            "filename": filename,
            "rel_path": rel_path,
            "tc_ids": json.loads(row[5] or "[]"),
            "test_cases": json.loads(row[6] or "[]"),
            "script_code": code_to_run,
            "target_url": row[8] or "",
            "environment": row[9] or "UAT",
            "last_run_status": new_status,
            "last_run_output": pw_run["output"],
            "created_at": ts[0].isoformat() if ts and ts[0] else None,
            "updated_at": ts[1].isoformat() if ts and ts[1] else None,
            "last_run_at": ts[2].isoformat() if ts and ts[2] else None,
        }
        return {
            "success": True,
            "script": script_obj,
            "playwright_run": {
                "executed": pw_run["executed"],
                "passed": pw_run["passed"],
                "counts": pw_run["counts"],
                "output": pw_run["output"],
            },
            "automated_tc_map": get_project_automated_tc_map(project_id),
        }
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
