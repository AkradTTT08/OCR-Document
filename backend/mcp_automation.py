"""
Phase 5 (QA Test Automation) over MCP: lets an AI client (Claude Desktop, Claude Code, Cursor...)
do what the web page does, in a loop until the tests pass:

  look at scripts and Test Data -> find real Test Data on the system -> run -> read why it failed
  -> fix the script or the data (never the asserts) -> run again.

Every tool calls the Spectra backend API with the caller's own personal API key (sqa_..., made in
QA Member), so the caller's menus and projects apply and the run shows in the web page's history.
The key is read from the MCP request (Authorization: Bearer sqa_... or X-API-Key) or, for a local
stdio server, from the SPECTRA_API_KEY environment variable. It is never taken as a tool argument,
so it does not end up in chat transcripts.
"""
import asyncio
import json
import os
import re
import time
from typing import Optional

import requests
from mcp.server.fastmcp import Context
from mcp.server.fastmcp.utilities.types import Image

_TC_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")
_JOB_RE = re.compile(r"^[0-9a-f]{32}$")
_MAX_WAIT = 600

# Edits that would hide a failure instead of fixing it. The client must report these, not make them.
_WEAKENING = [
    (re.compile(r"\bexpect(?:\.soft)?\s*\("), "ลด expect(...) — ห้ามลบ/ลดการตรวจเพื่อให้ผ่าน"),
]
_HIDING = [
    (re.compile(r"\btest(?:\.describe)?\.(?:skip|fixme|fail)\s*\("), "เพิ่ม test.skip/fixme/fail"),
    (re.compile(r"\.catch\(\s*\(\s*\)\s*=>\s*(?:\{\s*\}|undefined|null|false|true)\s*\)\s*;?\s*$", re.M), None),
]

GUIDE = """\
วิธีใช้เครื่องมือ automation_* (Phase 5) ให้รันจนผ่าน:

1. automation_list_scripts → ดูไฟล์สคริปต์และจำนวน test
2. automation_test_data_status → ดู Test Case ที่ยังไม่พร้อม (needs_data / blocked) และข้อมูลที่ระบบแนะนำ
3. ถ้าขาดข้อมูลจริง: automation_find_test_data (ให้ระบบ login ด้วยบัญชีทดสอบไปอ่านข้อมูลจริงจากเมนู)
   แล้ว automation_apply_test_data กับ Test Case ที่ได้ค่าแนะนำ
4. automation_run_tests (ทีละไฟล์ก่อน) → automation_run_status จนจบ
5. ทุกข้อที่ไม่ผ่านมี cause.who บอกว่าใครผิด:
   - script      → แก้สคริปต์: automation_read_script แล้ว automation_edit_script (แก้ locator/การรอ/ขั้นตอน)
   - data        → หา/ใส่ Test Data ใหม่ (ขั้นตอน 3)
   - environment → ระบบช้า/หลุด/ถูก login ซ้อน: รันซ้ำ อย่าแก้โค้ด
   - system      → ระบบที่ทดสอบผิดจริง (Known Defect): รายงานผู้ใช้ ห้ามแก้ให้ผ่าน
   - spec        → Expected Result ไม่มีที่มาใน SRS: รายงานให้ BA ยืนยัน ห้ามแก้ให้ผ่าน
   ใช้ automation_failure_detail ดู Error, ขั้นตอนที่พัง และภาพหน้าจอตอนพัง
6. รันซ้ำเฉพาะไฟล์ที่แก้ จนผ่าน หรือเหลือแต่ system/spec

กฎ: ห้ามลบหรือผ่อน expect, ห้ามเพิ่ม test.skip/fixme/fail, ห้ามกรอกช่องที่ระบบต้องเติมเองเพื่อกลบปัญหา,
บัญชีทดสอบ login ได้ทีละที่ — รันได้ทีละงาน (ถ้ามีคนรันบนเว็บอยู่จะได้ 409 ให้รอ), แก้แล้วรันไม่เกิน 5 รอบต่อไฟล์
แล้วสรุปให้ผู้ใช้ว่าแก้อะไร ผ่านกี่ข้อ ข้อไหนเป็นข้อบกพร่องของระบบ/รอ BA
"""


class AutomationError(Exception):
    pass


def _backend() -> str:
    return (os.environ.get("BACKEND_INTERNAL_URL")
            or ("http://backend:5000" if os.environ.get("DB_HOST") == "qa_agent_db" else "http://127.0.0.1:5000")).rstrip("/")


def _caller_key(ctx: Optional[Context]) -> str:
    """The caller's personal API key: from the MCP HTTP request, else SPECTRA_API_KEY (stdio)."""
    req = None
    try:
        req = ctx.request_context.request if ctx else None
    except Exception:
        req = None
    headers = getattr(req, "headers", None)
    if headers is not None:
        auth = str(headers.get("authorization") or "")
        key = str(headers.get("x-api-key") or "").strip()
        if auth.lower().startswith("bearer "):
            key = key or auth.split(" ", 1)[1].strip()
        return key
    # No HTTP request = local stdio server started by the user's own AI client: its env key is theirs.
    # Over SSE/HTTP the key must come with each request, never from the server's env (anyone who can
    # reach the port would act as the server owner).
    return os.environ.get("SPECTRA_API_KEY", "").strip()


def _api(ctx, method: str, path: str, *, params=None, body=None, raw=False, timeout=60):
    key = _caller_key(ctx)
    if not key.startswith("sqa_"):
        raise AutomationError(
            "ต้องเชื่อมต่อ MCP ด้วย API Key ส่วนตัว (sqa_...) — ขอจากผู้ดูแลในเมนู QA Member แล้วใส่เป็น header "
            "'Authorization: Bearer sqa_...' (หรือ env SPECTRA_API_KEY เมื่อรันแบบ stdio)")
    try:
        r = requests.request(method, _backend() + path, params=params, json=body, timeout=timeout,
                             headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    except requests.RequestException as e:
        raise AutomationError(f"เชื่อมต่อ Spectra backend ไม่ได้: {type(e).__name__}")
    if raw and r.ok:
        return r
    try:
        data = r.json()
    except ValueError:
        data = {"error": r.text[:300]}
    if r.status_code == 401:
        raise AutomationError("API Key ไม่ถูกต้องหรือถูกยกเลิกแล้ว")
    if r.status_code == 403:
        raise AutomationError(f"ไม่มีสิทธิ์: {data.get('error') or 'ต้องมีสิทธิ์เมนู QA Test Automation และโปรเจกต์นี้'}")
    if not r.ok and r.status_code != 409:
        raise AutomationError(str(data.get("error") or f"HTTP {r.status_code}"))
    if r.status_code == 409:
        data = {**data, "busy": True}
    return data


_resolve_project = None   # set by register(): mcp_server's project lookup (UUID, code or name)


def _project_id(ctx, project: str) -> str:
    """Project UUID from a UUID, code or name. Access is still checked by the backend per caller."""
    project = str(project or "").strip()
    if re.fullmatch(r"[0-9a-fA-F-]{36}", project):
        return project.lower()
    try:
        pid, _, _ = _resolve_project(project) if _resolve_project else (None, None, None)
        if pid:
            return str(pid)
    except Exception:
        pass
    raise AutomationError(f"ไม่พบโปรเจกต์ '{project}' — ใช้ list_projects ดู project_id")


def _out(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=1)


def _err(e: Exception) -> str:
    msg = str(e) if isinstance(e, AutomationError) else f"เกิดข้อผิดพลาด: {type(e).__name__}"
    return _out({"status": "ERROR", "message": msg})


def _clip(s, n=400):
    s = str(s or "")
    return s if len(s) <= n else s[:n] + "…"


def _error_head(msg: str) -> str:
    lines = [l.strip() for l in str(msg or "").splitlines() if l.strip() and not l.strip().startswith(("at ", "Call log"))]
    keep = [l for l in lines if l.startswith(("Expected", "Received", "Locator", "Error", "TimeoutError"))] or lines
    return _clip(" | ".join(keep[:5]), 600)


def _compact_test(t: dict, detail=False) -> dict:
    err = t.get("error") or {}
    failed_step = next((s for s in (t.get("steps") or []) if s.get("n") == err.get("step")), None) \
        or next((s for s in reversed(t.get("steps") or []) if s.get("status") == "failed"), None)
    out = {"tc_id": t.get("tc_id"), "title": _clip(t.get("title"), 160), "status": t.get("status"),
           "file": (t.get("file") or "").split("/")[-1], "line": t.get("line")}
    if t.get("status") in ("failed", "timedOut", "interrupted"):
        out["error"] = _error_head(err.get("message") or t.get("reason"))
        if failed_step:
            out["failed_step"] = _clip(failed_step.get("title"), 200)
        loc = err.get("location") or {}
        if loc.get("file"):
            out["at"] = f"{str(loc.get('file')).replace(chr(92), '/').split('/')[-1]}:{loc.get('line')}"
    elif t.get("reason"):
        out["reason"] = _clip(t.get("reason"), 300)
    if t.get("cause"):
        c = t["cause"]
        out["cause"] = {"who": c.get("who"), "label": c.get("label"), "sure": c.get("sure"),
                        "explain": _clip(c.get("explain"), 300), "advice": _clip(c.get("advice"), 300)}
    if detail:
        out["error_full"] = _clip(err.get("message"), 4000)
        out["snippet"] = _clip(err.get("snippet"), 2000)
        out["notes"] = [n for n in (t.get("notes") or [])][:10]
        tc = t.get("test_case") or {}
        if tc:
            out["test_case"] = {k: tc.get(k) for k in ("title", "test_steps", "test_data", "expected_result", "req_code")}
        steps = t.get("steps") or []
        out["steps"] = [{"n": s.get("n"), "title": _clip(s.get("title"), 160), "status": s.get("status"),
                         **({"error": _clip(s.get("error"), 300)} if s.get("error") else {})}
                        for s in steps if s.get("status") == "failed" or s.get("category") in ("expect", "test.step")][-40:]
    return out


def _summarize_job(job: dict, include_passed=False) -> dict:
    tests = (job.get("state") or {}).get("tests") or []
    counts = {}
    causes = {}
    for t in tests:
        counts[t.get("status")] = counts.get(t.get("status"), 0) + 1
        if t.get("status") == "failed" and t.get("cause"):
            causes[t["cause"]["who"]] = causes.get(t["cause"]["who"], 0) + 1
    current = next((t for t in tests if t.get("status") == "running"), None)
    rows = [_compact_test(t) for t in tests
            if include_passed or t.get("status") not in ("passed", "flaky", "pending", "running")]
    return {
        "job_id": job.get("job_id"), "run_status": job.get("status"), "verdict": job.get("verdict"),
        "files": [f.split("/")[-1] for f in job.get("files") or []],
        "progress": f"{sum(v for k, v in counts.items() if k not in ('pending', 'running'))}/{len(tests)}",
        "counts": counts, "failed_by_cause": causes,
        "running_now": (current or {}).get("tc_id"),
        "tests": rows,
        **({"note": job.get("note")} if job.get("note") else {}),
        **({"error": _clip(job.get("error"), 500)} if job.get("error") else {}),
        **({"next": "ดูรายละเอียดข้อที่ไม่ผ่านด้วย automation_failure_detail แล้วแก้ตาม cause.who"} if causes else {}),
    }


async def _poll(ctx, fn, done, wait_seconds: int, every=5):
    """Call fn() until done(result) or wait_seconds pass; reports progress to the client."""
    end = time.monotonic() + max(0, min(int(wait_seconds or 0), _MAX_WAIT))
    while True:
        res = await asyncio.to_thread(fn)
        if done(res) or time.monotonic() >= end:
            return res
        if ctx:
            try:
                await ctx.report_progress(0, None, str(res.get("progress") or res.get("status") or ""))
            except Exception:
                pass
        await asyncio.sleep(every)


def _check_edit(old_code: str, new_code: str) -> Optional[str]:
    for rx, why in _WEAKENING:
        if len(rx.findall(new_code)) < len(rx.findall(old_code)):
            return why
    rx, why = _HIDING[0]
    if len(rx.findall(new_code)) > len(rx.findall(old_code)):
        return why
    return None


def register(mcp, resolve_project=None):
    """Add the automation_* tools and the fix-until-pass prompt to the FastMCP server."""
    global _resolve_project
    _resolve_project = resolve_project

    @mcp.prompt(name="automation_fix_until_pass", description="ขั้นตอนให้ AI หา Test Data และรัน Phase 5 จนผ่าน")
    def automation_fix_until_pass(project: str, file_name: str = "") -> str:
        target = f"ไฟล์ {file_name}" if file_name else "ทุกไฟล์ (ทีละไฟล์)"
        return f"โปรเจกต์ {project}: รันสคริปต์ Phase 5 {target} ให้ผ่าน\n\n{GUIDE}"

    @mcp.tool()
    async def automation_guide() -> str:
        """How to use the automation_* tools to find Test Data and run Phase 5 until the tests pass,
        and the rules (never weaken asserts; report system defects instead of hiding them). Read first."""
        return GUIDE

    @mcp.tool()
    async def automation_list_scripts(project_id: str, ctx: Context = None) -> str:
        """Phase 5 spec files of a project: file_name, menu, number of tests and their Test Case IDs.

        Args:
            project_id: Project UUID or code (see list_projects).
        """
        try:
            pid = _project_id(ctx, project_id)
            d = await asyncio.to_thread(_api, ctx, "GET", f"/api/agent/project-scripts/{pid}")
            suites = [{"file_name": s["file_name"], "menu": s.get("menu_name"), "tests": s.get("test_count"),
                       "fixme": s.get("fixme_count"), "tc_ids": s.get("covered_test_cases", [])[:60]}
                      for s in d.get("suites", [])]
            return _out({"status": "SUCCESS", "project_id": pid, "files": len(suites),
                         "total_tests": d.get("total_generated"), "scripts": suites})
        except Exception as e:
            return _err(e)

    @mcp.tool()
    async def automation_test_data_status(project_id: str, only_not_ready: bool = True, tc_ids: list = None,
                                          ctx: Context = None) -> str:
        """Test Data readiness per Test Case: ready / needs_data / blocked / not_ready, why, the Test Data
        text, and a real value the system suggests (from data found by automation_find_test_data).
        Also lists the menus that can be probed for real data.

        Args:
            project_id: Project UUID or code.
            only_not_ready: True = only cases that are not ready yet.
            tc_ids: Optional list of Test Case IDs to show.
        """
        try:
            pid = _project_id(ctx, project_id)
            d = await asyncio.to_thread(_api, ctx, "GET", "/api/agent/test-data/readiness",
                                        params={"project_id": pid}, timeout=120)
            cases = d.get("cases") or {}
            want = {str(t) for t in tc_ids or []}
            sugg = d.get("suggestions") or {}
            rows = []
            for tc_id, c in cases.items():
                if want and tc_id not in want:
                    continue
                if only_not_ready and not want and c.get("status") == "ready":
                    continue
                row = {"tc_id": tc_id, "status": c.get("status"), "reason": _clip(c.get("reason"), 200)}
                if c.get("test_data"):
                    row["test_data"] = _clip(c.get("test_data"), 300)
                if tc_id in sugg:
                    s = sugg[tc_id]
                    row["suggestion"] = {"menu": s.get("menu"), "values": s.get("values"), "replaces": s.get("old")}
                rows.append(row)
            counts = {}
            for c in cases.values():
                counts[c.get("status")] = counts.get(c.get("status"), 0) + 1
            return _out({"status": "SUCCESS", "counts": counts, "cases": rows[:300],
                         "menus_to_probe": [{"menu": m.get("menu"), "cases": m.get("cases"), "needs_data": m.get("needs_data"),
                                             "rows_found_last_probe": m.get("rows_found"), "probed_at": m.get("probed_at")}
                                            for m in (d.get("menus") or [])][:40],
                         "test_account": (d.get("probe") or {}).get("status") or d.get("probe"),
                         "files_on_hand": [f.get("name") if isinstance(f, dict) else f for f in d.get("files") or []][:50]})
        except Exception as e:
            return _err(e)

    @mcp.tool()
    async def automation_find_test_data(project_id: str, menus: list, wait_seconds: int = 180,
                                        ctx: Context = None) -> str:
        """Find real Test Data: the system logs in with the project's test account, opens each menu and
        reads its table rows (read-only, nothing is saved on the system). Afterwards
        automation_test_data_status shows suggested real values per Test Case.

        Args:
            project_id: Project UUID or code.
            menus: Menu names from automation_test_data_status 'menus_to_probe'.
            wait_seconds: How long to wait for the probe to finish (max 600).
        """
        try:
            pid = _project_id(ctx, project_id)
            job = await asyncio.to_thread(_api, ctx, "POST", "/api/agent/test-data/probe",
                                          body={"project_id": pid, "menus": [str(m) for m in menus or []][:50]})
            if job.get("busy"):
                return _out({"status": "BUSY", "message": job.get("error"), "running_job_id": job.get("running_job_id")})
            jid = job.get("job_id")
            res = await _poll(ctx, lambda: _api(ctx, "GET", f"/api/agent/test-data/probe/{jid}", params={"project_id": pid}),
                              lambda r: r.get("status") not in ("running", "queued"), wait_seconds)
            menus_out = [{k: (_clip(v, 300) if isinstance(v, str) else v) for k, v in m.items() if k not in ("rows",)}
                         for m in (res.get("menus") or res.get("results") or [])][:40]
            return _out({"status": "SUCCESS" if res.get("status") not in ("running", "queued") else "RUNNING",
                         "job_id": jid, "probe_status": res.get("status"), "menus": menus_out,
                         "next": "เรียก automation_test_data_status เพื่อดูค่าที่แนะนำ แล้ว automation_apply_test_data"})
        except Exception as e:
            return _err(e)

    @mcp.tool()
    async def automation_apply_test_data(project_id: str, tc_ids: list, ctx: Context = None) -> str:
        """Put the suggested real values into these Test Cases' Test Data and mark them ready,
        so the next run uses data that exists on the system.

        Args:
            project_id: Project UUID or code.
            tc_ids: Test Case IDs that have a 'suggestion' in automation_test_data_status.
        """
        try:
            pid = _project_id(ctx, project_id)
            ids = [str(t) for t in tc_ids or [] if _TC_RE.match(str(t))][:500]
            d = await asyncio.to_thread(_api, ctx, "POST", "/api/agent/test-data/apply", body={"project_id": pid, "tc_ids": ids})
            return _out({"status": "SUCCESS", "applied": d.get("applied")})
        except Exception as e:
            return _err(e)

    @mcp.tool()
    async def automation_run_tests(project_id: str, files: list = None, all_files: bool = False,
                                   only_ready: bool = True, wait_seconds: int = 0, ctx: Context = None) -> str:
        """Run Phase 5 spec files on the real system with the test account (same as the web page's
        Run button; the run appears in the page's run history). One run at a time per server: when
        someone else is running, returns BUSY: wait and try again, never run in parallel.

        Args:
            project_id: Project UUID or code.
            files: file_name values from automation_list_scripts (e.g. ['mman_017_024.spec.ts']).
            all_files: Run every file instead (long).
            only_ready: Skip Test Cases whose Test Data is not ready.
            wait_seconds: Wait for the run to finish up to this long (max 600); 0 = return at once
                and follow with automation_run_status.
        """
        try:
            pid = _project_id(ctx, project_id)
            names = [str(f).replace("\\", "/").split("/")[-1] for f in files or []]
            if not all_files and not names:
                raise AutomationError("ระบุ files หรือ all_files=true")
            if any(not re.fullmatch(r"[\w.-]+\.spec\.ts", n) for n in names):
                raise AutomationError("ชื่อไฟล์ต้องเป็น <name>.spec.ts จาก automation_list_scripts")
            body = {"project_id": pid, "files": [f"{pid}/{n}" for n in names][:300],
                    "all_files": bool(all_files), "only_ready": bool(only_ready)}
            job = await asyncio.to_thread(_api, ctx, "POST", "/api/agent/live-run", body=body)
            if job.get("busy"):
                return _out({"status": "BUSY", "message": job.get("error"), "running_job_id": job.get("running_job_id"),
                             "next": "รอให้รอบนั้นจบ (บัญชีทดสอบ login ได้ทีละที่) แล้วลองใหม่"})
            jid = job.get("job_id")
            if wait_seconds:
                job = await _poll(ctx, lambda: _api(ctx, "GET", f"/api/agent/live-run/{jid}", params={"project_id": pid}),
                                  lambda r: r.get("status") != "running", wait_seconds)
            return _out({"status": "SUCCESS", **_summarize_job(job)})
        except Exception as e:
            return _err(e)

    @mcp.tool()
    async def automation_run_status(project_id: str, job_id: str, wait_seconds: int = 60,
                                    include_passed: bool = False, ctx: Context = None) -> str:
        """Progress and result of a run: counts, failures grouped by cause (system / script /
        environment / data / spec), and for each failure the error, the failed step and what to do.

        Args:
            project_id: Project UUID or code.
            job_id: From automation_run_tests.
            wait_seconds: Wait up to this long for the run to finish (max 600).
            include_passed: Also list passed tests.
        """
        try:
            pid = _project_id(ctx, project_id)
            if not _JOB_RE.match(str(job_id or "")):
                raise AutomationError("job_id ไม่ถูกต้อง")
            job = await _poll(ctx, lambda: _api(ctx, "GET", f"/api/agent/live-run/{job_id}", params={"project_id": pid}),
                              lambda r: r.get("status") != "running", wait_seconds)
            return _out({"status": "SUCCESS", **_summarize_job(job, include_passed)})
        except Exception as e:
            return _err(e)

    @mcp.tool()
    async def automation_failure_detail(project_id: str, job_id: str, tc_id: str, include_screenshot: bool = True,
                                        ctx: Context = None):
        """Everything about one failed test of a run: full error, code snippet, the steps and checks,
        notes and evidence, its Test Case (steps, Test Data, Expected Result), the cause, and the
        screenshot at the moment it failed.

        Args:
            project_id: Project UUID or code.
            job_id: From automation_run_tests.
            tc_id: Test Case ID, e.g. 69E-MMAN-018.
            include_screenshot: Return the failure screenshot as an image.
        """
        try:
            pid = _project_id(ctx, project_id)
            if not _JOB_RE.match(str(job_id or "")):
                raise AutomationError("job_id ไม่ถูกต้อง")
            job = await asyncio.to_thread(_api, ctx, "GET", f"/api/agent/live-run/{job_id}", params={"project_id": pid})
            tests = [t for t in (job.get("state") or {}).get("tests") or [] if t.get("tc_id") == tc_id]
            if not tests:
                raise AutomationError(f"ไม่พบ {tc_id} ในการรันนี้")
            t = tests[-1]
            out = [_out({**_compact_test(t, detail=True), "status": "SUCCESS", "test_status": t.get("status")})]
            err_step = (t.get("error") or {}).get("step")
            img = next((s.get("image") for s in t.get("steps") or [] if s.get("n") == err_step and s.get("image")), None) \
                or t.get("screenshot")
            if include_screenshot and img:
                try:
                    r = await asyncio.to_thread(_api, ctx, "GET", f"/api/agent/live-run/{job_id}/image/{img}",
                                                params={"project_id": pid}, raw=True)
                    fmt = "png" if img.endswith(".png") else "jpeg"
                    out.append(Image(data=r.content, format=fmt))
                except AutomationError:
                    pass
            return out
        except Exception as e:
            return _err(e)

    @mcp.tool()
    async def automation_stop_run(project_id: str, job_id: str, ctx: Context = None) -> str:
        """Stop a run started by automation_run_tests.

        Args:
            project_id: Project UUID or code.
            job_id: The run to stop.
        """
        try:
            pid = _project_id(ctx, project_id)
            if not _JOB_RE.match(str(job_id or "")):
                raise AutomationError("job_id ไม่ถูกต้อง")
            d = await asyncio.to_thread(_api, ctx, "POST", f"/api/agent/live-run/{job_id}/stop", params={"project_id": pid},
                                        body={"project_id": pid})
            return _out({"status": "SUCCESS", "run_status": d.get("status")})
        except Exception as e:
            return _err(e)

    def _script(ctx, pid, file_name):
        name = str(file_name or "").replace("\\", "/").split("/")[-1]
        d = _api(ctx, "GET", f"/api/agent/project-scripts/{pid}")
        s = next((x for x in d.get("suites", []) if x["file_name"] == name), None)
        if not s:
            raise AutomationError(f"ไม่พบไฟล์ {name} — ดูชื่อจาก automation_list_scripts")
        return s

    @mcp.tool()
    async def automation_read_script(project_id: str, file_name: str, start_line: int = 1, max_lines: int = 400,
                                     ctx: Context = None) -> str:
        """Read a Phase 5 spec file with line numbers (use the line from a failure's 'at').

        Args:
            project_id: Project UUID or code.
            file_name: e.g. 'mman_017_024.spec.ts'.
            start_line: First line to return.
            max_lines: Number of lines (max 800).
        """
        try:
            pid = _project_id(ctx, project_id)
            s = await asyncio.to_thread(_script, ctx, pid, file_name)
            lines = s["code"].splitlines()
            a = max(1, int(start_line or 1))
            b = min(len(lines), a - 1 + max(1, min(int(max_lines or 400), 800)))
            body = "\n".join(f"{i:>5}  {lines[i - 1]}" for i in range(a, b + 1))
            return f"{s['file_name']} — บรรทัด {a}-{b} จาก {len(lines)}\n{body}"
        except Exception as e:
            return _err(e)

    @mcp.tool()
    async def automation_edit_script(project_id: str, file_name: str, old_text: str, new_text: str,
                                     why: str = "", ctx: Context = None) -> str:
        """Fix a spec file by replacing one exact piece of text (it must occur exactly once).
        For script causes only: locators, waits, steps, test data use. Refused when the edit removes
        expect(...) checks or adds test.skip/fixme/fail: report those cases to the user instead.

        Args:
            project_id: Project UUID or code.
            file_name: e.g. 'mman_017_024.spec.ts'.
            old_text: Exact text to replace (include enough lines to be unique).
            new_text: Replacement text.
            why: One line on what the fix is for (returned in the result for the summary).
        """
        try:
            pid = _project_id(ctx, project_id)
            s = await asyncio.to_thread(_script, ctx, pid, file_name)
            code = s["code"]
            n = code.count(old_text) if old_text else 0
            if n != 1:
                raise AutomationError(f"old_text ต้องพบในไฟล์ 1 ที่พอดี (พบ {n}) — อ่านไฟล์ด้วย automation_read_script")
            new_code = code.replace(old_text, new_text, 1)
            bad = _check_edit(code, new_code)
            if bad:
                raise AutomationError(f"ไม่บันทึก: การแก้นี้{bad} — ถ้าระบบผิดจริงให้รายงานผู้ใช้แทน")
            d = await asyncio.to_thread(_api, ctx, "POST", "/api/agent/save-test-code",
                                        body={"project_id": pid, "file_name": s["saved_path"], "code": new_code})
            if not d.get("success"):
                raise AutomationError(d.get("error") or "บันทึกไม่สำเร็จ")
            line = code[:code.index(old_text)].count("\n") + 1
            return _out({"status": "SUCCESS", "file": s["file_name"], "changed_at_line": line, "why": why,
                         "next": "รันไฟล์นี้ซ้ำด้วย automation_run_tests"})
        except Exception as e:
            return _err(e)

    @mcp.tool()
    async def automation_run_history(project_id: str, limit: int = 10, ctx: Context = None) -> str:
        """Earlier Phase 5 runs of the project (web and MCP): when, files, passed/failed/blocked.

        Args:
            project_id: Project UUID or code.
            limit: Number of runs (max 50).
        """
        try:
            pid = _project_id(ctx, project_id)
            d = await asyncio.to_thread(_api, ctx, "GET", "/api/agent/live-run/history",
                                        params={"project_id": pid, "limit": max(1, min(int(limit or 10), 50))})
            runs = [{"job_id": r.get("job_id"), "started_at": r.get("started_at"), "status": r.get("status"),
                     "started_by": r.get("started_by"), "files": [f.split("/")[-1] for f in r.get("files") or []][:20],
                     "test_cases": r.get("tc_counts")} for r in d.get("runs") or []]
            return _out({"status": "SUCCESS", "runs": runs})
        except Exception as e:
            return _err(e)
