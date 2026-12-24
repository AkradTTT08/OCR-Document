"""
Spectra QA — Background Job Queue with Real-Time SSE Progress Streaming
Offloads long-running tasks (Security scans, Playwright E2E, OCR batches, AI jobs)
onto a bounded ThreadPoolExecutor so Flask HTTP workers remain responsive under load.
"""
import json
import logging
import os
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Generator, List, Optional

logger = logging.getLogger(__name__)

_MAX_WORKERS = max(2, min(12, int(os.environ.get("SPECTRA_JOB_WORKERS", "4"))))
_MAX_JOB_HISTORY = 100

_EXECUTOR = ThreadPoolExecutor(max_workers=_MAX_WORKERS, thread_name_prefix="spectra-job")
_LOCK = threading.Lock()
_JOBS: Dict[str, Dict[str, Any]] = {}


def _prune_old_jobs() -> None:
    if len(_JOBS) <= _MAX_JOB_HISTORY:
        return
    ordered = sorted(_JOBS.values(), key=lambda j: j.get("created_at_ts", 0))
    for job in ordered[: len(_JOBS) - _MAX_JOB_HISTORY]:
        if job.get("status") in ("completed", "failed", "cancelled"):
            _JOBS.pop(job["job_id"], None)


def submit_background_job(
    job_type: str,
    title: str,
    fn: Callable[[Callable[[int, str], None]], Any],
    project_id: str = "",
    created_by: str = "",
) -> Dict[str, Any]:
    """Submits a callable to the background pool and returns initial job metadata."""
    job_id = f"job_{uuid.uuid4().hex[:12]}"
    now_iso = datetime.now(timezone.utc).isoformat()
    record: Dict[str, Any] = {
        "job_id": job_id,
        "job_type": job_type,
        "title": title,
        "project_id": project_id,
        "created_by": created_by,
        "status": "queued",
        "progress": 0,
        "message": "อยู่ในคิวรอประมวลผล...",
        "logs": [f"[{now_iso[11:19]}] Queued: {title}"],
        "result": None,
        "error": None,
        "created_at": now_iso,
        "created_at_ts": time.time(),
        "updated_at": now_iso,
        "finished_at": None,
    }
    with _LOCK:
        _JOBS[job_id] = record
        _prune_old_jobs()

    def _update(pct: int, msg: str) -> None:
        ts = datetime.now(timezone.utc).isoformat()
        with _LOCK:
            j = _JOBS.get(job_id)
            if not j:
                return
            j["progress"] = max(0, min(100, int(pct)))
            j["message"] = str(msg)
            j["updated_at"] = ts
            j["logs"].append(f"[{ts[11:19]}] ({j['progress']}%) {msg}")
            if len(j["logs"]) > 40:
                j["logs"] = j["logs"][-40:]

    def _runner() -> None:
        ts_start = datetime.now(timezone.utc).isoformat()
        with _LOCK:
            j = _JOBS.get(job_id)
            if not j or j["status"] == "cancelled":
                return
            j["status"] = "running"
            j["progress"] = 5
            j["message"] = "กำลังประมวลผล..."
            j["updated_at"] = ts_start
        try:
            res = fn(_update)
            ts_done = datetime.now(timezone.utc).isoformat()
            with _LOCK:
                j = _JOBS.get(job_id)
                if j and j["status"] != "cancelled":
                    j["status"] = "completed"
                    j["progress"] = 100
                    j["message"] = "เสร็จสมบูรณ์"
                    j["result"] = res
                    j["updated_at"] = ts_done
                    j["finished_at"] = ts_done
                    j["logs"].append(f"[{ts_done[11:19]}] Completed successfully")
        except Exception as exc:
            logger.error(f"Background job {job_id} failed: {exc}", exc_info=True)
            ts_err = datetime.now(timezone.utc).isoformat()
            with _LOCK:
                j = _JOBS.get(job_id)
                if j:
                    j["status"] = "failed"
                    j["error"] = str(exc)
                    j["message"] = f"ล้มเหลว: {str(exc)[:140]}"
                    j["updated_at"] = ts_err
                    j["finished_at"] = ts_err
                    j["logs"].append(f"[{ts_err[11:19]}] Error: {exc}")

    _EXECUTOR.submit(_runner)
    return get_job(job_id) or record


def get_job(job_id: str) -> Optional[Dict[str, Any]]:
    with _LOCK:
        j = _JOBS.get(job_id)
        if not j:
            return None
        return {k: v for k, v in j.items() if k != "created_at_ts"}


def list_jobs(
    project_id: str = "",
    limit: int = 25,
    visible: Optional[Callable[[Dict[str, Any]], bool]] = None,
) -> List[Dict[str, Any]]:
    """visible: keep only the jobs it accepts (None = every job)."""
    with _LOCK:
        items = list(_JOBS.values())
    if project_id:
        items = [j for j in items if j.get("project_id") == project_id]
    if visible:
        items = [j for j in items if visible(j)]
    items.sort(key=lambda j: j.get("created_at_ts", 0), reverse=True)
    return [
        {k: v for k, v in j.items() if k not in ("created_at_ts", "result")}
        for j in items[: max(1, min(50, int(limit or 25)))]
    ]


def get_queue_stats() -> Dict[str, Any]:
    with _LOCK:
        items = list(_JOBS.values())
    return {
        "max_workers": _MAX_WORKERS,
        "queued": sum(1 for j in items if j.get("status") == "queued"),
        "running": sum(1 for j in items if j.get("status") == "running"),
        "completed": sum(1 for j in items if j.get("status") == "completed"),
        "failed": sum(1 for j in items if j.get("status") == "failed"),
        "total_tracked": len(items),
    }


def stream_job_sse(job_id: str, max_seconds: int = 120) -> Generator[str, None, None]:
    """Yields Server-Sent Events (SSE) for real-time job progress updates."""
    started = time.time()
    last_sig = ""
    while (time.time() - started) < max_seconds:
        snap = get_job(job_id)
        if not snap:
            yield f"data: {json.dumps({'error': 'Job not found', 'job_id': job_id}, ensure_ascii=False)}\n\n"
            return
        sig = f"{snap['status']}:{snap['progress']}:{snap['updated_at']}"
        if sig != last_sig:
            last_sig = sig
            payload = {k: v for k, v in snap.items() if k != "result"}
            yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
        if snap["status"] in ("completed", "failed", "cancelled"):
            return
        time.sleep(0.5)
