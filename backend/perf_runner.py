"""QA Performance: run one test with k6 and follow it live.

One run at a time for the whole server: two loads at once would spoil each other's numbers.
State is kept in this process (the backend runs one worker) and the finished run in perf_store.
"""
from __future__ import annotations

import atexit
import json
import logging
import math
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import perf_store as store
from perf_script import DURATION_STATS, RATE_METRICS, build_script, stages, threshold_rules

logger = logging.getLogger(__name__)

MAX_POINTS = 600
_JOBS: Dict[str, "Job"] = {}
_LOCK = threading.Lock()
_ENV_KEEP = ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR", "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA",
             "SSL_CERT_FILE", "SSL_CERT_DIR", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY")


class RunError(RuntimeError):
    """The run cannot start (Thai message for the user)."""


def k6_path() -> Optional[str]:
    path = os.environ.get("SPECTRA_K6_PATH") or shutil.which("k6")
    if path and os.name == "nt" and Path(path).parent.parent.name.lower() == "chocolatey":
        # Chocolatey puts a launcher in bin; the real k6 would be its child and outlive it
        path = next((str(p) for p in Path(path).parent.parent.joinpath("lib", "k6").rglob("k6.exe")), path)
    return path


def _die_with_backend(proc: subprocess.Popen) -> Any:
    """Windows: k6 ends when the backend ends, even if it is killed, so no load is left running
    against the site. The returned handle must be kept until the run is over."""
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes as w

    class Basic(ctypes.Structure):
        _fields_ = [("a", ctypes.c_int64), ("b", ctypes.c_int64), ("LimitFlags", w.DWORD), ("c", ctypes.c_size_t), ("d", ctypes.c_size_t),
                    ("e", w.DWORD), ("f", ctypes.c_size_t), ("g", w.DWORD), ("h", w.DWORD)]

    class Extended(ctypes.Structure):
        _fields_ = [("Basic", Basic), ("io", ctypes.c_uint64 * 6), ("m", ctypes.c_size_t * 4)]

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateJobObjectW.restype = w.HANDLE
    k32.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
    k32.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    k32.CloseHandle.argtypes = [w.HANDLE]
    job = k32.CreateJobObjectW(None, None)
    info = Extended()
    info.Basic.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not (job and k32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info))
            and k32.AssignProcessToJobObject(job, int(proc._handle))):
        logger.warning("k6 is not tied to the backend process (error %s)", ctypes.get_last_error())
    return lambda: k32.CloseHandle(job)


def percentile(ordered: List[float], p: float) -> Optional[float]:
    if not ordered:
        return None
    pos = (len(ordered) - 1) * p / 100
    low = math.floor(pos)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (pos - low)


def _ms(value) -> Optional[float]:
    return None if value is None else round(float(value), 2)


def _stats(durations: List[float]) -> dict:
    d = sorted(durations)
    return {"avg": _ms(sum(d) / len(d)) if d else None, "min": _ms(d[0]) if d else None, "med": _ms(percentile(d, 50)),
            "p90": _ms(percentile(d, 90)), "p95": _ms(percentile(d, 95)), "p99": _ms(percentile(d, 99)), "max": _ms(d[-1]) if d else None}


class Results:
    """Adds up k6's measurements while they arrive."""

    def __init__(self, total_seconds: int):
        self.bucket = max(1, math.ceil(total_seconds / MAX_POINTS))
        self.start: Optional[float] = None
        self.points: Dict[int, dict] = {}
        self.endpoints: Dict[str, dict] = {}
        self.statuses, self.errors, self.failed_rows = Counter(), Counter(), Counter()
        self.durations: List[float] = []
        self.failed = 0
        self.vus = self.vus_max = 0
        self.lock = threading.Lock()

    def add_line(self, line: str) -> None:
        if '"type":"Point"' not in line or not line.startswith(('{"metric":"http_req_duration"', '{"metric":"vus"', '{"metric":"failed_rows"')):
            return
        try:
            p = json.loads(line)
            data, tags = p["data"], p["data"].get("tags") or {}
            # k6 writes 7-9 decimals; Python 3.10 reads at most 6
            at = datetime.fromisoformat(re.sub(r"(\.\d{1,6})\d*", r"\1", data["time"]).replace("Z", "+00:00")).timestamp()
            value = float(data["value"])
        except (KeyError, TypeError, ValueError):
            return
        with self.lock:
            if self.start is None:
                self.start = at
            t = max(0, int((at - self.start) // self.bucket))
            b = self.points.setdefault(t, {"d": [], "failed": 0, "vus": None})
            if p["metric"] == "vus":
                self.vus = b["vus"] = int(value)
                self.vus_max = max(self.vus_max, int(value))
            elif p["metric"] == "failed_rows":
                self.failed_rows[tags.get("row") or "?"] += int(value)
            else:
                bad = tags.get("expected_response") == "false"
                e = self.endpoints.setdefault(tags.get("name") or "?", {"d": [], "failed": 0, "statuses": Counter()})
                status = str(tags.get("status") or "0")
                b["d"].append(value)
                e["d"].append(value)
                self.durations.append(value)
                self.statuses[status] += 1
                e["statuses"][status] += 1
                if bad:
                    self.failed += 1
                    b["failed"] += 1
                    e["failed"] += 1
                    self.errors[explain_failure(status, tags.get("error") or "")] += 1

    def snapshot(self) -> dict:
        with self.lock:
            series, vus = [], 0
            for t in sorted(self.points):
                b = self.points[t]
                vus = vus if b["vus"] is None else b["vus"]
                s = _stats(b["d"])
                series.append({"t": t * self.bucket, "vus": vus, "rps": round(len(b["d"]) / self.bucket, 2), "avg": s["avg"], "p95": s["p95"],
                               "failed": b["failed"], "requests": len(b["d"])})
            seconds = max(1, (max(self.points) + 1) * self.bucket) if self.points else 1
            n = len(self.durations)
            return {
                "bucket": self.bucket, "series": series,
                "summary": {"requests": n, "failed": self.failed, "fail_rate": round(100 * self.failed / n, 2) if n else None,
                            "rps": round(n / seconds, 2), "vus": self.vus, "vus_max": self.vus_max, **_stats(self.durations)},
                "endpoints": sorted(({"name": k, "requests": len(e["d"]), "failed": e["failed"], "statuses": dict(e["statuses"]), **_stats(e["d"])}
                                     for k, e in self.endpoints.items()), key=lambda e: -(e["p95"] or 0)),
                "statuses": dict(self.statuses), "errors": [{"text": k, "count": n} for k, n in self.errors.most_common(8)],
                "failed_rows": [{"row": k, "count": n} for k, n in self.failed_rows.most_common(20)],
                "failed_rows_total": len(self.failed_rows)}


def explain_failure(status: str, error: str) -> str:
    if status == "0":
        low = error.lower()
        why = ("หมดเวลารอ" if "timeout" in low else "หาที่อยู่เว็บไม่พบ (DNS)" if "lookup" in low or "no such host" in low
               else "เว็บปฏิเสธการเชื่อมต่อ" if "refused" in low else "ใบรับรอง HTTPS ไม่ถูกต้อง" if "x509" in low or "certificate" in low
               else "การเชื่อมต่อถูกตัด" if "reset" in low or "eof" in low else "เชื่อมต่อไม่ได้")
        return f"{why} ไม่ได้รับคำตอบจากเว็บ"
    meaning = {"400": "ข้อมูลที่ส่งไม่ถูกต้อง", "401": "ยังไม่ได้ล็อกอิน หรือ Token ใช้ไม่ได้", "403": "ไม่มีสิทธิ์", "404": "ไม่พบ API หรือข้อมูลนี้",
               "405": "method ไม่ถูกต้อง", "409": "ข้อมูลซ้ำหรือขัดแย้ง", "422": "ข้อมูลไม่ผ่านการตรวจของเว็บ", "429": "เว็บจำกัดจำนวนคำขอ",
               "500": "เว็บเกิดข้อผิดพลาดภายใน", "502": "เซิร์ฟเวอร์ปลายทางไม่ตอบ", "503": "เว็บรับโหลดไม่ไหวหรือปิดปรับปรุง", "504": "เซิร์ฟเวอร์ปลายทางตอบช้าเกินไป"}
    if status.startswith("3"):
        return f"HTTP {status}: ถูกส่งไปหน้าอื่น มักเป็นหน้าล็อกอิน"
    return f"HTTP {status}: {meaning.get(status, 'ไม่ใช่สถานะที่กำหนดว่าสำเร็จ')}"


def threshold_results(cfg: dict, metrics: dict) -> List[dict]:
    """Every rule with the measured value, as k6 judged it."""
    out = []
    for t in cfg["thresholds"]:
        name, expr = next(iter({k: v for k, v in threshold_rules({"thresholds": [t]}).items() if k != "successful_responses"}.items()))
        m = metrics.get(name) or {}
        crossed = (m.get("thresholds") or {}).get(expr[0])
        actual = m.get("value") if t["metric"] in RATE_METRICS else m.get(DURATION_STATS[t["metric"]])
        if actual is not None:
            actual = round(actual * 100, 2) if t["metric"] in RATE_METRICS else _ms(actual)
        out.append({**t, "actual": actual, "passed": crossed is False})
    return out


class Job:
    def __init__(self, run: dict, auth: str):
        self.run, self.auth = run, auth
        self.total = sum(s for s, _ in stages(run["config"]))
        self.results = Results(self.total)
        self.started = time.time()
        self.proc: Optional[subprocess.Popen] = None
        self.release: Any = None
        self.stopped_by = ""
        self.timed_out = False
        self.done: Optional[dict] = None

    def view(self) -> dict:
        live = self.results.snapshot()
        r = self.run
        return {"run_id": r["run_id"], "project_id": r["project_id"], "test_id": r.get("test_id"), "menu": r["menu"], "name": r["name"],
                "status": "running", "verdict": None, "config": r["config"], "data_rows": r["data_rows"], "script": r["script"],
                "elapsed": round(time.time() - self.started), "total_seconds": self.total, "started_by": r.get("started_by"),
                **live, **(self.done or {})}

    def _command(self, folder: Path) -> List[str]:
        return [k6_path() or "k6", "run", "--quiet", "--no-color", "--no-usage-report", "--address", "127.0.0.1:0", "--out", "json=-",
                "--system-tags", "status,method,name,error,error_code,expected_response", "--summary-trend-stats", "avg,min,med,max,p(90),p(95),p(99)",
                "--summary-export", str(folder / "summary.json"), str(folder / "test.js")]

    def execute(self) -> None:
        folder = Path(tempfile.mkdtemp(prefix="spectra_k6_"))
        code, errors = None, ""
        try:
            (folder / "test.js").write_text(self.run["script"], encoding="utf-8")
            env = {k: v for k, v in os.environ.items() if k.upper() in _ENV_KEEP}  # never the backend's own keys
            if self.auth:
                env["AUTH"] = self.auth
            with open(folder / "err.txt", "wb") as err:
                with _LOCK:
                    if not self.stopped_by:
                        self.proc = subprocess.Popen(self._command(folder), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=err, env=env,
                                                     cwd=folder, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                        self.release = _die_with_backend(self.proc)
                if self.proc:
                    timer = threading.Timer(self.total + 90, self._timeout)
                    timer.daemon = True
                    timer.start()
                    try:
                        for raw in self.proc.stdout:
                            self.results.add_line(raw.decode("utf-8", "replace"))
                        code = self.proc.wait(30)
                    finally:
                        timer.cancel()
            errors = (folder / "err.txt").read_text(encoding="utf-8", errors="replace")
            path = folder / "summary.json"
            metrics = json.loads(path.read_text(encoding="utf-8")).get("metrics") or {} if path.exists() else {}
            self._finish(code, metrics, errors)
        except Exception as e:
            logger.error("Performance run %s failed: %s", self.run["run_id"], e, exc_info=True)
            self._close("error", None, "ระบบรัน k6 ไม่สำเร็จ กรุณาลองใหม่หรือแจ้งผู้ดูแลระบบ", self.results.snapshot())
        finally:
            self.kill()
            if self.release:
                self.release()
            shutil.rmtree(folder, ignore_errors=True)
            self.auth = ""

    def _finish(self, code: Optional[int], metrics: dict, errors: str) -> None:
        result = self.results.snapshot()
        s = result["summary"]
        if self.stopped_by:
            return self._close("stopped", None, f"หยุดโดย {self.stopped_by} ก่อนครบเวลา ตัวเลขเป็นผลบางส่วน จึงไม่ตัดสินว่าผ่านหรือไม่", result)
        if self.timed_out:
            return self._close("error", None, "k6 ไม่จบตามเวลาที่กำหนด ระบบจึงหยุดให้ ไม่มีผลตัดสิน", result)
        if code not in (0, 99) or not metrics:
            detail = [re.sub(r'^time="[^"]*" level=\w+ msg=', "", ln) for ln in errors.splitlines() if ln.strip()][-3:]
            text = " ".join(detail).replace(self.auth, "***") if self.auth else " ".join(detail)
            return self._close("error", None, f"k6 ทำงานไม่สำเร็จ (รหัส {code}) {text}"[:600], result)
        # k6's own totals, so the page and `k6 run` say the same
        dur = metrics.get("http_req_duration") or {}
        for ours, theirs in (("avg", "avg"), ("min", "min"), ("med", "med"), ("max", "max"), ("p90", "p(90)"), ("p95", "p(95)"), ("p99", "p(99)")):
            if theirs in dur:
                s[ours] = _ms(dur[theirs])
        if metrics.get("http_reqs"):
            s["requests"], s["rps"] = int(metrics["http_reqs"]["count"]), round(metrics["http_reqs"]["rate"], 2)
        if "value" in (metrics.get("http_req_failed") or {}):
            s["fail_rate"] = round(100 * metrics["http_req_failed"]["value"], 2)
        s["iterations"] = int((metrics.get("iterations") or {}).get("count") or 0)
        s["data_received"] = int((metrics.get("data_received") or {}).get("count") or 0)
        rules = result["thresholds"] = threshold_results(self.run["config"], metrics)
        broken = [r for r in rules if not r["passed"]]
        if code == 99:
            none_ok = not (metrics.get("successful_responses") or {}).get("count")
            note = "ไม่มีคำขอที่สำเร็จเลย" if none_ok else f"ไม่ผ่าน {len(broken)} จาก {len(rules)} เกณฑ์"
            return self._close("completed", "failed", note, result)
        if not rules:
            return self._close("completed", "no_criteria", "ไม่ได้ตั้งเกณฑ์ไว้ จึงไม่ตัดสินว่าผ่านหรือไม่", result)
        self._close("completed", "passed", f"ผ่านครบ {len(rules)} เกณฑ์", result)

    def _close(self, status: str, verdict: Optional[str], note: str, result: dict) -> None:
        try:
            store.finish_run(self.run["run_id"], status, verdict, note, result)
        except Exception as e:
            logger.error("Could not save performance run %s: %s", self.run["run_id"], e, exc_info=True)
            note += " (บันทึกลงประวัติไม่สำเร็จ)"
        self.done = {**result, "status": status, "verdict": verdict, "note": note}

    def _timeout(self) -> None:
        self.timed_out = True
        self.kill()

    def kill(self) -> None:
        if self.proc and self.proc.poll() is None:
            if os.name == "nt":  # with everything it started
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(self.proc.pid)], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
            self.proc.kill()

    def stop(self, user: str) -> None:
        with _LOCK:
            self.stopped_by = self.stopped_by or user or "ผู้ใช้"
        self.kill()


def active() -> Optional[Job]:
    return next((j for j in list(_JOBS.values()) if j.done is None), None)


def active_ids() -> List[str]:
    return [k for k, j in list(_JOBS.items()) if j.done is None]


def get(run_id: str) -> Optional[Job]:
    return _JOBS.get(run_id)


def start(project_id: str, test: dict, cfg: dict, dataset: dict, auth: str, user: str) -> Job:
    if not k6_path():
        raise RunError("เครื่องเซิร์ฟเวอร์ยังไม่ได้ติดตั้ง k6 กรุณาแจ้งผู้ดูแลระบบ หรือดาวน์โหลดสคริปต์ไปรันเอง")
    run = {"run_id": str(uuid.uuid4()), "project_id": project_id, "test_id": test.get("test_id"), "menu": test["menu"], "name": test["name"],
           "config": cfg, "data_rows": len(dataset.get("rows") or []), "script": build_script(cfg, dataset), "started_by": user}
    job = Job(run, auth)
    with _LOCK:
        if active():
            raise RunError("มีการทดสอบ Performance อื่นกำลังรันอยู่ กรุณารอให้จบก่อน เพื่อไม่ให้ผลปนกัน")
        for old in [k for k, j in _JOBS.items() if j.done is not None][:-10]:
            del _JOBS[old]
        _JOBS[run["run_id"]] = job
    try:
        store.create_run(run)
    except Exception:
        with _LOCK:
            _JOBS.pop(run["run_id"], None)
        raise
    threading.Thread(target=job.execute, name=f"perf-{run['run_id'][:8]}", daemon=True).start()
    return job


@atexit.register
def _stop_all() -> None:
    for j in list(_JOBS.values()):
        j.kill()
