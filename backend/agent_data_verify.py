"""
Find real Test Data and prove it by running, the way a person (or Claude) does it by hand:

  for each Test Case whose script reads values from Test Data that are not there or not real yet:
    put a real value in (a row read from the system by the data probe, or the same value already
    written under another name in the document), run only that test on the system, and look at
    the result:
      - passed, or failed because of the system under test / an Expected Result waiting for the BA
        -> the data works: keep it and mark the case ready ("ยืนยันจากการรันจริง")
      - failed because of the data, the script or the environment -> try the next real row
    after 3 rows without success the case gets its old Test Data back, with what was tried.

One verify job at a time; it uses the normal live run, so it waits for (and never overlaps) a
run started from the page, and every round is saved in the run history.
"""
from __future__ import annotations

import logging
import threading
import time
import uuid
from datetime import datetime
from typing import Optional

import agent_test_data as td

logger = logging.getLogger(__name__)

MAX_ROUNDS = 3
_JOBS: dict = {}
_LOCK = threading.Lock()
DATA_OK_CAUSES = ("system", "spec")   # the test got past the data; what failed is not the data


def _alias_values(data: dict, keys: list) -> dict:
    """Keys the script reads that the document already has under a longer name
    ('ค่า Port of Discharge' -> 'Port of Discharge')."""
    out = {}
    for k in keys:
        nk = td._norm_key(k)
        if any(td._norm_key(d) == nk for d in data):
            continue
        hit = [d for d in data if nk and nk in td._norm_key(d) and str(data[d]).strip()]
        if len(hit) == 1:
            out[k] = str(data[hit[0]]).strip()
    return out


def plan_case(tc: dict, readiness: dict, suggestion: Optional[dict]) -> list:
    """The value sets to try for one case, best first: [{values, source}]."""
    data = td.parse_test_data(tc.get("test_data"))
    script = (readiness or {}).get("script") or {}
    keys = script.get("td_keys") or []
    alias = _alias_values(data, keys)
    tries = []
    if alias:   # the document's own value first, under the name the script reads
        tries.append({"values": alias, "source": "ค่าในเอกสาร (ชื่อช่องไม่ตรงกับที่สคริปต์ใช้)"})
    for c in (suggestion or {}).get("candidates") or []:
        vals = {**alias, **c["values"]}
        if all(td._norm_key(k) in {td._norm_key(a) for a in alias} for k in c["values"]) and alias:
            continue   # the probe matched only keys the document already had
        tries.append({"values": vals, "source": f"ข้อมูลจริงจากเมนู {suggestion.get('menu')} แถว {c['row']}"})
    return tries[:MAX_ROUNDS]


def candidates_for_project(project_id: str, tc_ids: Optional[list] = None) -> list:
    """Cases the verify job can work on, with what it would try."""
    pid = td._canonical(project_id)
    cases = td.load_test_cases(pid)
    ready = td.readiness_for_project(pid, cases)["cases"]
    sugg = td.suggestions_for_project(pid, cases)
    want = {str(t) for t in tc_ids or []}
    out = []
    for tc in cases:
        tc_id = str(tc.get("tc_id") or "")
        r = ready.get(tc_id) or {}
        if want and tc_id not in want:
            continue
        if not want and (r.get("status") != "needs_data" or not tc.get("selected", True)):
            continue
        if not (r.get("script") or {}).get("file"):
            continue
        out.append({"tc": tc, "readiness": r, "tries": plan_case(tc, r, sugg.get(tc_id))})
    return out


def _public(job: dict) -> dict:
    return {k: job[k] for k in ("job_id", "project_id", "status", "round", "started_at", "finished_at",
                                 "started_by", "error", "run_job_id", "cases")}


def get_verify(job_id: str, project_id: str) -> Optional[dict]:
    job = _JOBS.get(str(job_id or ""))
    try:
        pid = td._canonical(project_id)
    except Exception:
        return None
    return _public(job) if job and job["project_id"] == pid else None


def start_verify(project_id: str, tc_ids: Optional[list] = None, started_by: str = "") -> dict:
    pid = td._canonical(project_id)
    plan = candidates_for_project(pid, tc_ids)
    if not plan:
        raise ValueError("ไม่มี Test Case ที่ต้องหาข้อมูลจริง (หรือยังไม่มีสคริปต์ของข้อนั้น)")
    with _LOCK:
        for j in _JOBS.values():
            if j["status"] == "running":
                raise RuntimeError(j["job_id"])
        job = {"job_id": uuid.uuid4().hex, "project_id": pid, "status": "running", "round": 0,
               "started_at": datetime.now().isoformat(timespec="seconds"), "finished_at": "",
               "started_by": started_by, "error": "", "run_job_id": "",
               "cases": [{"tc_id": p["tc"]["tc_id"], "file": p["readiness"]["script"]["file"],
                          "state": "pending" if p["tries"] else "no_candidate",
                          "tries_planned": len(p["tries"]), "attempts": [], "result": "",
                          "need": p["readiness"].get("reason", "")} for p in plan]}
        _JOBS[job["job_id"]] = job
        for old in sorted(_JOBS.values(), key=lambda j: j["started_at"])[:-10]:
            _JOBS.pop(old["job_id"], None)
    threading.Thread(target=_run_verify, args=(job, plan), daemon=True).start()
    return _public(job)


def _wait_run(run: dict, timeout_s: int) -> dict:
    end = time.time() + timeout_s
    while run.get("status") == "running" and time.time() < end:
        time.sleep(3)
    return run


def _run_verify(job: dict, plan: list) -> None:
    from agent_live_run import start_live_run, read_state, stop_job
    from agent_failure_cause import classify
    from agent_playwright_automation import update_project_test_case
    pid = job["project_id"]
    by_id = {p["tc"]["tc_id"]: p for p in plan}
    rows = {c["tc_id"]: c for c in job["cases"]}
    originals = {tc_id: str(p["tc"].get("test_data") or "") for tc_id, p in by_id.items()}
    try:
        for rnd in range(MAX_ROUNDS):
            todo = [tc_id for tc_id, c in rows.items() if c["state"] in ("pending", "trying") and rnd < len(by_id[tc_id]["tries"])]
            if not todo:
                break
            job["round"] = rnd + 1
            cases = td.load_test_cases(pid)
            for tc_id in todo:
                tc = next((x for x in cases if x.get("tc_id") == tc_id), by_id[tc_id]["tc"])
                data = td.parse_test_data(originals[tc_id])
                tr = by_id[tc_id]["tries"][rnd]
                data.update(tr["values"])
                text = td.format_test_data(data)
                ok, _ = update_project_test_case(pid, tc.get("id") or tc_id, {"test_data": text})
                rows[tc_id]["state"] = "trying" if ok else "error"
                rows[tc_id]["attempts"].append({"values": tr["values"], "source": tr["source"], "result": "",
                                                "detail": "" if ok else "บันทึก Test Data ไม่สำเร็จ"})
            todo = [t for t in todo if rows[t]["state"] == "trying"]
            if not todo:
                continue
            files = sorted({f"{pid}/{rows[t]['file']}" for t in todo})
            cases = td.load_test_cases(pid)
            # wait for any run from the page to finish; never run at the same time on the same account
            run = None
            for _ in range(120):
                try:
                    run = start_live_run(pid, files, cases, started_by=job["started_by"] or "data-verify",
                                         only_ready=False, tc_ids=todo)
                    break
                except RuntimeError:
                    time.sleep(10)
            if not run:
                raise ValueError("มีการรันอื่นค้างอยู่นานเกินไป ลองใหม่ภายหลัง")
            job["run_job_id"] = run["job_id"]
            _wait_run(run, 900 * len(files) + 300)
            if run.get("status") == "running":
                stop_job(run)
            results = {}
            for t in (read_state(run).get("tests") or []):
                if t.get("tc_id") in todo:
                    results[t["tc_id"]] = t
            for tc_id in todo:
                att = rows[tc_id]["attempts"][-1]
                t = results.get(tc_id)
                if not t or t.get("status") in ("pending", "running", "skipped"):
                    att.update({"result": "not_run", "detail": "ไม่ได้รัน"})
                    continue
                cause = classify(t)
                att["run_job_id"] = run["job_id"]
                # data is proven only when the test passed, or got as far as a recorded system defect /
                # an Expected Result waiting for the BA (a sure cause, not a guess)
                if t["status"] in ("passed", "flaky") or (cause and cause.get("who") in DATA_OK_CAUSES and cause.get("sure")):
                    passed = t["status"] in ("passed", "flaky")
                    att.update({"result": "passed" if passed else "data_ok",
                                "detail": "ผ่าน" if passed else f"ข้อมูลใช้ได้ — ไม่ผ่านเพราะ{cause['label']}: {cause['explain'][:160]}"})
                    rows[tc_id].update({"state": "ok", "result": att["detail"]})
                    vals = ", ".join(f"{k}={v}" for k, v in att["values"].items())
                    td.set_readiness(pid, [tc_id], "ready", updated_by=job["started_by"], source="verified",
                                     note=f"ยืนยันจากการรันจริง ({att['source']}: {vals}) — {att['detail']}")
                else:
                    msg = str((t.get("error") or {}).get("message") or t.get("reason") or "").strip().splitlines()
                    att.update({"result": "failed", "cause": (cause or {}).get("who", ""),
                                "detail": ((cause or {}).get("label", "") + ": " + (msg[0] if msg else ""))[:240]})
        for tc_id, c in rows.items():
            if c["state"] in ("pending", "trying", "error"):
                update_project_test_case(pid, by_id[tc_id]["tc"].get("id") or tc_id, {"test_data": originals[tc_id]})
                c.update({"state": "failed", "result": f"ลอง {len(c['attempts'])} ชุดแล้วยังไม่ผ่าน — คืน Test Data เดิมแล้ว"})
            elif c["state"] == "no_candidate":
                c["result"] = ("ต้องอัปโหลดไฟล์ทดสอบที่สคริปต์ใช้ แล้วใส่ชื่อไฟล์ใน Test Data" if "File" in c["need"]
                               else "ยังไม่มีข้อมูลจริงให้ลอง — กด 'หาข้อมูลจริง' ในเมนูของข้อนี้ก่อน หรือใส่ค่าเอง")
        job["status"] = "done"
    except Exception as e:
        logger.error("Test data verify failed: %s", e, exc_info=True)
        for tc_id, c in rows.items():   # never leave trial values behind
            if c["state"] in ("pending", "trying", "error"):
                try:
                    update_project_test_case(pid, by_id[tc_id]["tc"].get("id") or tc_id, {"test_data": originals[tc_id]})
                except Exception:
                    pass
                c["state"] = "failed"
        job.update({"status": "error", "error": str(e) if isinstance(e, ValueError) else "ตรวจข้อมูลไม่สำเร็จ"})
    finally:
        job["finished_at"] = datetime.now().isoformat(timespec="seconds")
