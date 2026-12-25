"""QA Performance: planned tests, which API belongs to which menu, and the history of runs (per project)."""
from __future__ import annotations

import json
import threading
import uuid
from contextlib import contextmanager
from typing import Any, Dict, List, Optional

from db_ingestion import get_db_connection

_READY = False
_LOCK = threading.Lock()
UNKNOWN_MENU = "ยังไม่ระบุเมนู"
MAX_RUNS_LISTED = 200


@contextmanager
def _cursor():
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        yield cur
        conn.commit()
    finally:
        conn.close()


def ensure_tables() -> None:
    global _READY
    if _READY:
        return
    with _LOCK:
        if _READY:
            return
        with _cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS qa_performance_tests (
                    test_id UUID PRIMARY KEY, project_id UUID NOT NULL, menu TEXT NOT NULL, name TEXT NOT NULL,
                    priority TEXT, reason TEXT, source TEXT NOT NULL, evidence JSONB DEFAULT '[]'::jsonb,
                    config JSONB NOT NULL, dataset JSONB DEFAULT '{}'::jsonb, edited BOOLEAN DEFAULT FALSE,
                    created_by TEXT, created_at TIMESTAMPTZ DEFAULT now(), updated_at TIMESTAMPTZ DEFAULT now());
                CREATE INDEX IF NOT EXISTS idx_perf_tests_project ON qa_performance_tests (project_id);
                CREATE TABLE IF NOT EXISTS qa_performance_maps (
                    project_id UUID PRIMARY KEY, entries JSONB DEFAULT '[]'::jsonb, analysis JSONB DEFAULT '{}'::jsonb,
                    updated_at TIMESTAMPTZ DEFAULT now());
                ALTER TABLE qa_performance_maps ADD COLUMN IF NOT EXISTS explored JSONB DEFAULT '{}'::jsonb;
                CREATE TABLE IF NOT EXISTS qa_performance_runs (
                    run_id UUID PRIMARY KEY, project_id UUID NOT NULL, test_id UUID, menu TEXT NOT NULL, name TEXT NOT NULL,
                    status TEXT NOT NULL, verdict TEXT, note TEXT, config JSONB NOT NULL, data_rows INTEGER DEFAULT 0,
                    script TEXT, result JSONB DEFAULT '{}'::jsonb, started_by TEXT,
                    started_at TIMESTAMPTZ DEFAULT now(), finished_at TIMESTAMPTZ);
                CREATE INDEX IF NOT EXISTS idx_perf_runs_project ON qa_performance_runs (project_id, started_at DESC);
            """)
        _READY = True


def _j(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False).replace("\\u0000", "")


def _time(value) -> Optional[str]:
    return value.isoformat() if value else None


# --- tests --------------------------------------------------------------------------------------

_TEST_COLS = "test_id, project_id, menu, name, priority, reason, source, evidence, config, dataset, edited, created_by, updated_at"


def _test(r) -> dict:
    t = dict(zip(_TEST_COLS.split(", "), r))
    return {**t, "test_id": str(t["test_id"]), "project_id": str(t["project_id"]), "updated_at": _time(t["updated_at"])}


def list_tests(project_id: str) -> List[dict]:
    ensure_tables()
    with _cursor() as cur:
        cur.execute(f"SELECT {_TEST_COLS} FROM qa_performance_tests WHERE project_id = %s::uuid ORDER BY menu, created_at, name", (project_id,))
        return [_test(r) for r in cur.fetchall()]


def get_test(project_id: str, test_id: str) -> Optional[dict]:
    ensure_tables()
    with _cursor() as cur:
        cur.execute(f"SELECT {_TEST_COLS} FROM qa_performance_tests WHERE project_id = %s::uuid AND test_id = %s::uuid", (project_id, test_id))
        r = cur.fetchone()
    return _test(r) if r else None


def _insert(cur, project_id: str, t: dict, source: str, user: str) -> str:
    tid = str(uuid.uuid4())
    cur.execute("""INSERT INTO qa_performance_tests (test_id, project_id, menu, name, priority, reason, source, evidence, config, dataset, created_by)
                   VALUES (%s::uuid, %s::uuid, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s::jsonb, %s)""",
                (tid, project_id, t["menu"], t["name"], t.get("priority") or "", t.get("reason") or "", source,
                 _j(t.get("evidence") or []), _j(t["config"]), _j(t.get("dataset") or {}), user or ""))
    return tid


def add_test(project_id: str, test: dict, user: str) -> str:
    ensure_tables()
    with _cursor() as cur:
        return _insert(cur, project_id, test, "manual", user)


def update_test(project_id: str, test_id: str, changes: dict) -> bool:
    ensure_tables()
    with _cursor() as cur:
        cur.execute("""UPDATE qa_performance_tests SET menu = %s, name = %s, config = %s::jsonb, dataset = %s::jsonb, edited = TRUE,
                       updated_at = now() WHERE project_id = %s::uuid AND test_id = %s::uuid""",
                    (changes["menu"], changes["name"], _j(changes["config"]), _j(changes["dataset"]), project_id, test_id))
        return cur.rowcount > 0


def delete_test(project_id: str, test_id: str) -> bool:
    """The runs of the test stay in the history."""
    ensure_tables()
    with _cursor() as cur:
        cur.execute("DELETE FROM qa_performance_tests WHERE project_id = %s::uuid AND test_id = %s::uuid", (project_id, test_id))
        return cur.rowcount > 0


def save_analysis(project_id: str, tests: List[dict], entries: List[dict], analysis: dict, user: str) -> dict:
    """Replace the previous AI plan and the map."""
    ensure_tables()
    with _cursor() as cur:
        result = _replace_tests(cur, project_id, tests, "ai", user)
        _save_map(cur, project_id, entries, analysis)
    return result


def save_exploration(project_id: str, tests: List[dict], entries: List[dict], explored: dict, user: str) -> dict:
    """Replace the menu agent's previous suggestions, the map, and what the agent found."""
    ensure_tables()
    with _cursor() as cur:
        result = _replace_tests(cur, project_id, tests, "agent", user)
        _save_map(cur, project_id, entries, None)
        cur.execute("UPDATE qa_performance_maps SET explored = %s::jsonb WHERE project_id = %s::uuid", (_j({**explored, "tests": result}), project_id))
    return result


def _replace_tests(cur, project_id: str, tests: List[dict], source: str, user: str) -> dict:
    """Tests a person edited, made or already ran are kept, and so are those of the other source."""
    cur.execute("""DELETE FROM qa_performance_tests t WHERE project_id = %s::uuid AND source = %s AND NOT edited
                   AND NOT EXISTS (SELECT 1 FROM qa_performance_runs r WHERE r.test_id = t.test_id)""", (project_id, source))
    cur.execute("SELECT menu, name FROM qa_performance_tests WHERE project_id = %s::uuid", (project_id,))
    kept = {(r[0], r[1]) for r in cur.fetchall()}
    new = [t for t in tests if (t["menu"], t["name"]) not in kept]
    for t in new:
        _insert(cur, project_id, t, source, user)
    return {"added": len(new), "kept": len(kept)}


# --- API <-> menu -------------------------------------------------------------------------------

def _save_map(cur, project_id: str, entries: List[dict], analysis: Optional[dict]) -> None:
    cur.execute("""INSERT INTO qa_performance_maps (project_id, entries, analysis) VALUES (%s::uuid, %s::jsonb, %s::jsonb)
                   ON CONFLICT (project_id) DO UPDATE SET entries = EXCLUDED.entries, updated_at = now(),
                   analysis = CASE WHEN %s THEN EXCLUDED.analysis ELSE qa_performance_maps.analysis END""",
                (project_id, _j(entries), _j(analysis or {}), analysis is not None))


def get_map(project_id: str) -> Dict[str, Any]:
    ensure_tables()
    with _cursor() as cur:
        cur.execute("SELECT entries, analysis, explored FROM qa_performance_maps WHERE project_id = %s::uuid", (project_id,))
        r = cur.fetchone()
    return {"entries": (r[0] if r else None) or [], "analysis": (r[1] if r else None) or {}, "explored": (r[2] if r else None) or {}}


def save_map(project_id: str, entries: List[dict]) -> None:
    ensure_tables()
    with _cursor() as cur:
        _save_map(cur, project_id, entries, None)


# --- runs ---------------------------------------------------------------------------------------

_RUN_COLS = "run_id, project_id, test_id, menu, name, status, verdict, note, config, data_rows, started_by, started_at, finished_at"


def _run(r) -> dict:
    d = dict(zip(_RUN_COLS.split(", "), r))
    return {**d, "run_id": str(d["run_id"]), "project_id": str(d["project_id"]), "test_id": str(d["test_id"]) if d["test_id"] else None,
            "started_at": _time(d["started_at"]), "finished_at": _time(d["finished_at"])}


def create_run(run: dict) -> None:
    ensure_tables()
    with _cursor() as cur:
        cur.execute("""INSERT INTO qa_performance_runs (run_id, project_id, test_id, menu, name, status, config, data_rows, script, started_by)
                       VALUES (%s::uuid, %s::uuid, %s::uuid, %s, %s, 'running', %s::jsonb, %s, %s, %s)""",
                    (run["run_id"], run["project_id"], run.get("test_id"), run["menu"], run["name"], _j(run["config"]),
                     run["data_rows"], run["script"], run.get("started_by") or ""))


def finish_run(run_id: str, status: str, verdict: Optional[str], note: str, result: dict) -> None:
    with _cursor() as cur:
        cur.execute("""UPDATE qa_performance_runs SET status = %s, verdict = %s, note = %s, result = %s::jsonb, finished_at = now()
                       WHERE run_id = %s::uuid""", (status, verdict, note, _j(result), run_id))


def close_interrupted(active_ids: List[str]) -> None:
    """Runs left 'running' by a backend that stopped: they have no result and must not look alive."""
    ensure_tables()
    with _cursor() as cur:
        cur.execute("""UPDATE qa_performance_runs SET status = 'interrupted', finished_at = now(),
                       note = 'ระบบ Spectra ถูกปิดหรือรีสตาร์ทระหว่างรัน จึงไม่มีผลสรุป'
                       WHERE status = 'running' AND NOT (run_id::text = ANY(%s)) AND started_at < now() - interval '5 seconds'""", (active_ids,))


def list_runs(project_id: str, limit: int = MAX_RUNS_LISTED) -> List[dict]:
    ensure_tables()
    with _cursor() as cur:
        cur.execute(f"""SELECT {_RUN_COLS}, result->'summary' FROM qa_performance_runs WHERE project_id = %s::uuid
                        ORDER BY started_at DESC LIMIT %s""", (project_id, limit))
        return [{**_run(r[:-1]), "summary": r[-1] or {}} for r in cur.fetchall()]


def latest_by(project_id: str, group: str) -> Dict[str, dict]:
    """Per 'menu' or 'test_id': how many runs, and the last one. Counts all history, not only the listed runs."""
    if group not in ("menu", "test_id"):
        raise ValueError(group)
    ensure_tables()
    with _cursor() as cur:
        cur.execute(f"""SELECT DISTINCT ON ({group}) {group}::text, count(*) OVER (PARTITION BY {group}), status, verdict, started_at, run_id
                        FROM qa_performance_runs WHERE project_id = %s::uuid AND {group} IS NOT NULL ORDER BY {group}, started_at DESC""", (project_id,))
        return {r[0]: {"runs": r[1], "status": r[2], "verdict": r[3], "last_run_at": _time(r[4]), "run_id": str(r[5])} for r in cur.fetchall()}


def get_run(project_id: str, run_id: str) -> Optional[dict]:
    ensure_tables()
    with _cursor() as cur:
        cur.execute(f"SELECT {_RUN_COLS}, script, result FROM qa_performance_runs WHERE project_id = %s::uuid AND run_id = %s::uuid",
                    (project_id, run_id))
        r = cur.fetchone()
    return {**_run(r[:-2]), "script": r[-2] or "", **(r[-1] or {})} if r else None


def delete_run(project_id: str, run_id: str) -> bool:
    with _cursor() as cur:
        cur.execute("DELETE FROM qa_performance_runs WHERE project_id = %s::uuid AND run_id = %s::uuid AND status <> 'running'", (project_id, run_id))
        return cur.rowcount > 0
