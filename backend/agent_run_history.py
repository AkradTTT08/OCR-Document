"""
Phase 5 run history: every finished live run is kept in the database, so the team can look back
at earlier results (and export them) after the run folder is pruned or the backend restarts.

Each run keeps its files, counts, verdict and, per test, what the result export needs: status,
reason, error, notes and the named checks that passed (not every Playwright step or screenshot).
"""

from __future__ import annotations

import json
import logging
import os
import re
import threading
from collections import Counter
from typing import Optional

import psycopg2

from db_ingestion import get_db_connection

logger = logging.getLogger(__name__)

_TABLE_READY = False
_TABLE_LOCK = threading.Lock()
MAX_RUNS_LISTED = 100


def ensure_table() -> None:
    global _TABLE_READY
    if _TABLE_READY:
        return
    with _TABLE_LOCK:
        if _TABLE_READY:
            return
        conn = get_db_connection()
        try:
            conn.autocommit = True
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS qa_live_run_history (
                    job_id TEXT PRIMARY KEY,
                    project_id UUID NOT NULL,
                    started_by TEXT,
                    started_at TIMESTAMP,
                    finished_at TIMESTAMP,
                    status TEXT,
                    verdict TEXT,
                    note TEXT,
                    only_ready BOOLEAN DEFAULT FALSE,
                    files JSONB DEFAULT '[]'::jsonb,
                    counts JSONB DEFAULT '{}'::jsonb,
                    tc_counts JSONB DEFAULT '{}'::jsonb,
                    tests JSONB DEFAULT '[]'::jsonb,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cur.execute("CREATE INDEX IF NOT EXISTS idx_live_run_history_project "
                        "ON qa_live_run_history (project_id, started_at DESC)")
            _TABLE_READY = True
        finally:
            conn.close()


def _clip(text, limit: int) -> str:
    text = str(text or "")
    return text if len(text) <= limit else text[:limit] + "…"


def compact_test(t: dict) -> dict:
    """One test as kept in history: enough for the summary, the history view and the Excel export."""
    steps = t.get("steps") or []
    keep = [{"category": "expect", "status": "passed", "title": _clip(s.get("title"), 300)}
            for s in steps if s.get("category") == "expect" and s.get("status") == "passed"
            and not str(s.get("title") or "").startswith('Expect "')][:12]
    generic = sum(1 for s in steps if s.get("category") == "expect" and s.get("status") == "passed"
                  and str(s.get("title") or "").startswith('Expect "'))
    keep += [{"category": "expect", "status": "passed", "title": 'Expect "…"'}] * min(generic, 40)
    failed = next((s for s in reversed(steps) if s.get("status") == "failed"), None)
    if failed:
        keep.append({"category": failed.get("category"), "status": "failed", "title": _clip(failed.get("title"), 300)})
    err = t.get("error") or {}
    from agent_failure_cause import classify
    cause = t.get("cause") if "cause" in t else classify(t)
    return {
        "cause": cause,
        "tc_id": t.get("tc_id") or "", "title": _clip(t.get("title"), 300), "file": t.get("file") or "",
        "status": t.get("status") or "skipped", "duration_ms": t.get("duration_ms") or 0,
        "reason": _clip(t.get("reason"), 600), "expected_fail": bool(t.get("expected_fail")),
        "notes": [{"type": n.get("type", ""), "text": _clip(n.get("text"), 600)} for n in (t.get("notes") or [])][:6],
        "error": {"message": _clip(err.get("message"), 2000), "timed_out": bool(err.get("timed_out"))} if err else None,
        "steps": keep,
        # evidence of a failure (kept in qa_live_run_media by save_run)
        **({"screenshot": t.get("screenshot") or "", "video": t.get("video") or ""} if t.get("status") == "failed" else {}),
    }


def tc_counts(tests: list) -> dict:
    """Pass / Fail / Blocked / Test Data not ready per Test Case ID (a Test Case counts once, by its last test)."""
    last = {}
    for t in tests:
        if t.get("tc_id"):
            last[t["tc_id"]] = t.get("status")
    c = Counter()
    for st in last.values():
        if st in ("passed", "flaky"):
            c["passed"] += 1
        elif st == "failed":
            c["failed"] += 1
        elif st in ("running", "pending"):
            c["not_run"] += 1
        elif st == "not_ready":
            c["not_ready"] += 1
        else:
            c["blocked"] += 1
    c["total"] = len(last)
    return dict(c)


def save_run(job: dict, state: dict) -> None:
    """Keep a finished run (called when the run ends). Never raises."""
    try:
        ensure_table()
        tests = [compact_test(t) for t in (state.get("tests") or [])]
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO qa_live_run_history (job_id, project_id, started_by, started_at, finished_at, status,
                    verdict, note, only_ready, files, counts, tc_counts, tests)
                VALUES (%s, %s::uuid, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s::jsonb, %s::jsonb)
                ON CONFLICT (job_id) DO UPDATE SET finished_at = EXCLUDED.finished_at, status = EXCLUDED.status,
                    verdict = EXCLUDED.verdict, note = EXCLUDED.note, counts = EXCLUDED.counts,
                    tc_counts = EXCLUDED.tc_counts, tests = EXCLUDED.tests
            """, (job["job_id"], job["project_id"], job.get("started_by") or "", job.get("started_at"),
                  job.get("finished_at"), job.get("status"), job.get("verdict"), job.get("note") or "",
                  bool(job.get("only_ready")), json.dumps(job.get("files") or [], ensure_ascii=False),
                  json.dumps(job.get("counts") or {}, ensure_ascii=False),
                  json.dumps(tc_counts(tests), ensure_ascii=False), json.dumps(tests, ensure_ascii=False)))
            conn.commit()
        finally:
            conn.close()
    except Exception as e:
        logger.error(f"Could not save run history for {job.get('job_id')}: {e}", exc_info=True)
        return
    save_media(job, tests)


# ---------------------------------------------------------------------------
# Screenshot and video of each failed test (evidence of the bug)
# ---------------------------------------------------------------------------

MEDIA_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]{1,80}\.(?:jpg|jpeg|png|webm)$")
MEDIA_MAX_FILE = 25 * 1024 * 1024          # one video
MEDIA_MAX_RUN = 400 * 1024 * 1024          # all evidence of one run
MEDIA_KEEP_RUNS = 30                       # newest runs of a project that keep their evidence
_MEDIA_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webm": "video/webm"}
_MEDIA_READY = False


def ensure_media_table() -> None:
    global _MEDIA_READY
    if _MEDIA_READY:
        return
    conn = get_db_connection()
    try:
        with conn:
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS qa_live_run_media (
                    job_id TEXT NOT NULL,
                    project_id UUID NOT NULL,
                    name TEXT NOT NULL,
                    mime TEXT NOT NULL,
                    size INTEGER NOT NULL,
                    data BYTEA NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (job_id, name)
                )
            """)
            cur.execute("CREATE INDEX IF NOT EXISTS idx_live_run_media_project ON qa_live_run_media (project_id)")
        _MEDIA_READY = True
    finally:
        conn.close()


def _media_files(run_dir: str, tests: list) -> list:
    """(name, path) of the screenshots first, then the videos, of the failed tests, within the size caps."""
    img_dir = os.path.join(run_dir or "", "img")
    names = [t.get(k) for k in ("screenshot", "video") for t in tests if t.get("status") == "failed" and t.get(k)]
    out, total = [], 0
    for name in dict.fromkeys(names):
        if not MEDIA_NAME_RE.match(str(name)):
            continue
        path = os.path.join(img_dir, name)
        try:
            size = os.path.getsize(path)
        except OSError:
            continue
        if size > MEDIA_MAX_FILE or total + size > MEDIA_MAX_RUN:
            continue
        out.append((name, path))
        total += size
    return out


def save_media(job: dict, tests: list) -> None:
    """Keep the failure screenshots and videos of a finished run; drop those of runs beyond the newest
    MEDIA_KEEP_RUNS of the project. Never raises."""
    try:
        files = _media_files(job.get("run_dir"), tests)
        ensure_media_table()
        conn = get_db_connection()
        try:
            with conn:
                cur = conn.cursor()
                for name, path in files:
                    with open(path, "rb") as fh:
                        data = fh.read()
                    mime = _MEDIA_TYPES.get(os.path.splitext(name)[1].lower(), "application/octet-stream")
                    cur.execute("""
                        INSERT INTO qa_live_run_media (job_id, project_id, name, mime, size, data)
                        VALUES (%s, %s::uuid, %s, %s, %s, %s)
                        ON CONFLICT (job_id, name) DO UPDATE SET data = EXCLUDED.data, size = EXCLUDED.size
                    """, (job["job_id"], job["project_id"], name, mime, len(data), psycopg2.Binary(data)))
                cur.execute("""
                    DELETE FROM qa_live_run_media m WHERE m.project_id = %s::uuid AND m.job_id NOT IN (
                        SELECT job_id FROM qa_live_run_history WHERE project_id = %s::uuid
                        ORDER BY started_at DESC NULLS LAST LIMIT %s)
                """, (job["project_id"], job["project_id"], MEDIA_KEEP_RUNS))
        finally:
            conn.close()
        if files:
            logger.info("Kept %d failure screenshot/video file(s) of run %s", len(files), job.get("job_id"))
    except Exception as e:
        logger.error(f"Could not keep the failure evidence of run {job.get('job_id')}: {e}", exc_info=True)


def get_media(project_id: str, job_id: str, name: str):
    """(mime, bytes) of a kept screenshot/video, or None."""
    if not re.fullmatch(r"[0-9a-f]{32}", str(job_id or "")) or not MEDIA_NAME_RE.match(str(name or "")):
        return None
    ensure_media_table()
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT mime, data FROM qa_live_run_media WHERE project_id = %s::uuid AND job_id = %s AND name = %s",
                    (project_id, job_id, name))
        row = cur.fetchone()
        return (row[0], bytes(row[1])) if row else None
    finally:
        conn.close()


def media_names(project_id: str, job_id: str) -> set:
    try:
        ensure_media_table()
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            cur.execute("SELECT name FROM qa_live_run_media WHERE project_id = %s::uuid AND job_id = %s", (project_id, job_id))
            return {r[0] for r in cur.fetchall()}
        finally:
            conn.close()
    except Exception as e:
        logger.warning("Run evidence list failed: %s", e)
        return set()


_COLS = ("job_id", "project_id", "started_by", "started_at", "finished_at", "status", "verdict", "note",
         "only_ready", "files", "counts", "tc_counts")


def _row(cols, row) -> dict:
    out = dict(zip(cols, row))
    out["project_id"] = str(out.get("project_id") or "")
    for k in ("started_at", "finished_at"):
        if out.get(k) is not None:
            out[k] = out[k].isoformat(timespec="seconds")
    return out


# Test Cases whose Test Data was not ready, for runs saved before tc_counts counted them apart from Blocked.
_NOT_READY_SQL = ("(SELECT count(DISTINCT e->>'tc_id') FROM jsonb_array_elements(COALESCE(tests, '[]'::jsonb)) e "
                  "WHERE e->>'status' = 'not_ready' AND COALESCE(e->>'tc_id', '') <> '')")


def _split_not_ready(out: dict, not_ready: int) -> dict:
    """Older rows counted not-ready Test Cases as Blocked: move them to their own count (read only)."""
    c = dict(out.get("tc_counts") or {})
    if "not_ready" not in c and not_ready:
        c["not_ready"] = int(not_ready)
        c["blocked"] = max(0, int(c.get("blocked") or 0) - int(not_ready))
        out["tc_counts"] = c
    return out


def list_runs(project_id: str, limit: int = MAX_RUNS_LISTED) -> list:
    ensure_table()
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(f"SELECT {', '.join(_COLS)}, {_NOT_READY_SQL} FROM qa_live_run_history WHERE project_id = %s::uuid "
                    f"ORDER BY started_at DESC NULLS LAST LIMIT %s", (project_id, max(1, min(int(limit), 500))))
        return [_split_not_ready(_row(_COLS, r[:-1]), r[-1]) for r in cur.fetchall()]
    finally:
        conn.close()


def get_run(project_id: str, job_id: str) -> Optional[dict]:
    if not re.fullmatch(r"[0-9a-f]{32}", str(job_id or "")):
        return None
    ensure_table()
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cols = _COLS + ("tests",)
        cur.execute(f"SELECT {', '.join(cols)} FROM qa_live_run_history WHERE project_id = %s::uuid AND job_id = %s",
                    (project_id, job_id))
        row = cur.fetchone()
        if not row:
            return None
        out = _row(cols, row)
        if out.get("tests"):
            out["tc_counts"] = tc_counts(out["tests"])
            kept = media_names(out["project_id"], job_id)
            from agent_failure_cause import classify, observed
            for t in out["tests"]:
                c = t.get("cause")
                if isinstance(c, dict) and c.get("who") in ("spec", "system"):
                    # saved before a crash (missing file, code error, lost connection) stopped counting as
                    # a system defect / a case for the BA: ask again with today's rules
                    now = classify(t)
                    if now and now.get("who") not in ("spec", "system"):
                        t["cause"] = c = now
                c = t.get("cause")   # runs saved before the cause said what the system really did
                if isinstance(c, dict) and c.get("who") in ("spec", "system") and not c.get("actual"):
                    actual = observed(t)
                    if actual:
                        c["actual"] = actual
            try:   # Expected Results adjusted since (awaiting the BA, or confirmed into the document)
                from agent_testcase_overrides import get_overrides
                adjusted = get_overrides(out["project_id"])
                for t in out["tests"]:
                    if t.get("tc_id") in adjusted:
                        t["adjusted"] = adjusted[t["tc_id"]].get("status") or "pending"
            except Exception as e:
                logger.warning("Adjusted Expected Results not read: %s", e)
            for t in out["tests"]:   # only evidence that was kept (older runs have none)
                for k in ("screenshot", "video"):
                    if t.get(k) and t[k] not in kept:
                        t[k] = ""
        return out
    finally:
        conn.close()


def state_of(run: dict) -> dict:
    """The run in the shape of a live state.json (for the Test Case result export)."""
    return {"tests": run.get("tests") or [], "started_at": run.get("started_at"),
            "finished_at": run.get("finished_at")}
