"""Work of the other Spectra QA agents, as a knowledge source for QA Research.

For the selected project this reads what each agent has saved (test cases and run results of QA Test
Automation, its strategy and requirement coverage, security scans, k6 scripts, board cards ...) and
turns it into prompt sections, plus one roster saying which agents have work here and which have none,
so the research answer never has to guess. Every query is limited to the one project. Test accounts are
never read.
"""
import json
import logging
import re
import uuid
from collections import Counter
from typing import Any, Dict, List

logger = logging.getLogger(__name__)

MAX_RUNS_READ = 30
MAX_PERF_REPORTS = 5

# agent id -> (name, menu, words in a question that point at this agent). "bug" is not one:
# a customer bug is answered from the documents first, with the run results as evidence.
AGENTS = {
    "diagram": ("ดร.วิศิษฏ์ ผังสถาปัตย์", "QA Analysis Diagram", ("วิศิษฏ์", "diagram", "flowchart", "sitemap", "ผังระบบ")),
    "doc_creation": ("ดร.อักษรา เอกสารพิสุทธิ์", "QA Document Creation", ("อักษรา", "document creation", "สร้างเอกสาร")),
    "consult": ("ดร.ปรีชา เกณฑ์ประจักษ์", "QA Consult", ("ปรีชา", "consult", "exit criteria", "ผลตรวจเอกสาร")),
    "performance": ("ดร.เวคิน สมรรถนะเลิศ", "QA Performance", ("เวคิน", "performance", "k6", "load test", "stress", "ประสิทธิภาพ", "โหลดเทส")),
    "automation": ("ดร.จักรกฤษณ์ กลไกอัตโนมัติ", "QA Test Automation",
                   ("จักรกฤษณ์", "automat", "playwright", "test case", "testcase", "ผลรัน", "ผลการทดสอบ", "ผลทดสอบ",
                    "ไม่ผ่าน", "failed", "regression", "coverage", "ครอบคลุม")),
    "security": ("ดร.ภูผา ปราการนิรภัย", "QA Security", ("ภูผา", "security", "owasp", "zap", "ช่องโหว่", "ความปลอดภัย", "pentest")),
    "board_card": ("ดร.กฤตยา จัดสรรภารกิจ", "QA Board", ("กฤตยา", "board", "การ์ด", "sprint")),
}
_VIEWS = {"diagram": "qa_analysis_diagram", "doc_creation": "qa_doc_creation", "consult": "qa_consult",
          "performance": "qa_performance", "automation": "qa_automate", "security": "qa_security",
          "board_card": "qa_board"}

# characters per section; the agent the question is about gets FOCUS_FACTOR times as much
_CAPS = {"testcases": 8000, "runs": 7000, "strategy": 3000, "security": 3500, "performance": 2000}
FOCUS_FACTOR = 2.5
_SECTION_AGENT = {"testcases": "automation", "runs": "automation", "strategy": "automation",
                  "security": "security", "performance": "performance"}

_TC_ID_RE = re.compile(r"\b[A-Z0-9]{2,6}(?:-[A-Z0-9]{2,8})*-\d{2,4}\b")
_WORD_RE = re.compile(r"[A-Za-z0-9_\-/.]{3,}|[\u0E00-\u0E7F]{3,}")
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
_SEVERITY = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}


def _one_line(text: Any, limit: int) -> str:
    s = re.sub(r"\s+", " ", _ANSI_RE.sub("", str(text or ""))).strip()
    return s if len(s) <= limit else s[: limit - 1].rstrip() + "…"


def _day(v: Any) -> str:
    return str(v or "")[:16].replace("T", " ")


def focused_agents(query: str) -> List[str]:
    """Agents the question names, by doctor name, menu or subject."""
    q = (query or "").lower()
    return [aid for aid, (_n, _m, words) in AGENTS.items() if any(w in q for w in words)]


def _cite(aid: str) -> str:
    return f"[Agent: {AGENTS[aid][0]}]"


def _fit_lines(head: List[str], lines: List[str], cap: int, what: str) -> str:
    """Whole lines only, up to cap; says how many were left out."""
    out, used = list(head), sum(len(h) + 1 for h in head)
    for i, line in enumerate(lines):
        if used + len(line) + 1 > cap - 80:
            out.append(f"(ยังมี{what}อีก {len(lines) - i} รายการที่ไม่ได้แสดง)")
            break
        out.append(line)
        used += len(line) + 1
    return "\n".join(out)


# --- QA Test Automation -------------------------------------------------------------------------

_DONE = ("passed", "flaky", "failed")


def latest_results(runs: List[tuple]) -> Dict[str, dict]:
    """{tc_id: its latest test} from (started_at, tests) rows, newest first. A result that really ran
    (passed / failed) wins over a newer run that skipped or never reached the case."""
    ran, other = {}, {}
    for started_at, tests in runs:
        for t in tests or []:
            tc, st = t.get("tc_id"), t.get("status")
            if not tc or st in (None, "pending", "running"):
                continue
            row = dict(t, run_at=_day(started_at))
            if st in _DONE:
                prev = ran.get(tc)
                # one run may hold several tests of a case: any failure in that run is what counts
                if prev is None or (prev["_run"] == str(started_at) and st == "failed" and prev["status"] != "failed"):
                    ran[tc] = dict(row, _run=str(started_at))
            else:
                other.setdefault(tc, row)
    return {**other, **ran}


def _cause(t: dict) -> dict:
    from agent_failure_cause import classify
    c = t.get("cause")
    if not isinstance(c, dict) or c.get("who") in ("spec", "system"):
        c = classify(t) or {}    # today's rules: older runs called crashes system defects
    return c


def _score(text: str, words: set, named: set, ids: tuple) -> int:
    low = text.lower()
    return sum(1 for w in words if w in low) + (20 if named.intersection(ids) else 0)


def runs_section(runs: List[tuple], results: Dict[str, dict], overrides: Dict[str, dict], total_tcs: int,
                 query: str, cap: int) -> str:
    if not results:
        return ""
    words = {w.lower() for w in _WORD_RE.findall(query or "")}
    named = set(_TC_ID_RE.findall((query or "").upper()))
    n = Counter("passed" if t["status"] in ("passed", "flaky") else "failed" if t["status"] == "failed" else "not_run"
                for t in results.values())
    failed = [(tc, t, _cause(t)) for tc, t in results.items() if t["status"] == "failed"]
    causes = Counter(c.get("label") or "ยังสรุปไม่ได้" for _tc, _t, c in failed)
    head = [
        f"### [ผลรัน AUTOMATION ล่าสุดของแต่ละ TEST CASE — {_cite('automation')}]",
        f"- ผลล่าสุดต่อ Test Case: ผ่าน {n['passed']} · ไม่ผ่าน {n['failed']} · ยังไม่ได้ทดสอบจริง (ข้าม/ข้อมูลไม่พร้อม) {n['not_run']}"
        + (f" · ยังไม่เคยรัน {max(0, total_tcs - len(results))} จากทั้งหมด {total_tcs}" if total_tcs else ""),
    ]
    if runs:
        days = sorted(t["run_at"] for t in results.values() if t["status"] in _DONE and t.get("run_at"))
        head.append(f"- รวมจาก {len(runs)} รอบ รอบล่าสุด {_day(runs[0][0])}"
                    + (f" · ผลผ่าน/ไม่ผ่านที่ใช้มาจากการรันช่วง {days[0]} ถึง {days[-1]}" if days else ""))
    if causes:
        head.append("- สาเหตุของข้อที่ไม่ผ่าน (ระบบจัดกลุ่มอัตโนมัติ): " + " · ".join(f"{k} {v} ข้อ" for k, v in causes.most_common()))
        bugs = [c for _tc, _t, c in failed if c.get("who") == "system"]
        if bugs:
            sure = sum(1 for c in bugs if c.get("sure"))
            head.append(f"- ในกลุ่ม \"ระบบที่ทดสอบทำงานผิด\" {len(bugs)} ข้อ: ยืนยันแล้วว่าเป็นบัก {sure} ข้อ · "
                        f"คาดว่าเป็นบักแต่ยังต้องตรวจหน้าจอยืนยัน {len(bugs) - sure} ข้อ")

    def rank(item):
        tc, t, c = item
        text = " ".join(str(x or "") for x in (tc, t.get("title"), t.get("reason"), c.get("explain"), c.get("actual")))
        return (-_score(text, words, named, (tc,)), 0 if c.get("who") == "system" else 1, 0 if c.get("sure") else 1, tc)

    lines = []
    # a case named in the question is answered even when it passed or was skipped
    for tc in sorted(named.intersection(results)):
        t = results[tc]
        if t["status"] != "failed":
            lines.append(f"- {tc} {t['status'].upper()} ({t['run_at']}) {_one_line(t.get('title'), 120)}"
                         + (f" | เหตุผล: {_one_line(t.get('reason'), 200)}" if t.get("reason") else ""))
    for tc, t, c in sorted(failed, key=rank):
        title = _one_line(re.sub(rf"^{re.escape(tc)}\s*:?\s*", "", str(t.get("title") or "")), 110)
        sure = "ยืนยันแล้ว" if c.get("sure") else "ยังไม่ยืนยัน"
        line = (f"- {tc} FAILED ({t['run_at']}) {title} | สาเหตุ: {c.get('label') or 'ยังสรุปไม่ได้'} ({sure}) — "
                f"{_one_line(c.get('explain') or t.get('reason'), 180)}")
        if c.get("actual"):
            line += f" | ที่เกิดจริง: {_one_line(c['actual'], 140)}"
        lines.append(line)
    text = _fit_lines(head, lines, cap, "ข้อที่ไม่ผ่าน") if lines else "\n".join(head)
    if overrides:
        ov = sorted(overrides.items(), key=lambda kv: (kv[0] not in named, kv[0]))
        text += "\n" + _fit_lines(
            [f"- Expected Result ที่ถูกปรับหลังรันจริง {len(ov)} ข้อ:"],
            [f"  * {tc} ({'BA ยืนยันแล้ว' if o.get('status') == 'confirmed' else 'รอ BA ยืนยัน'}): เดิม \"{_one_line(o.get('previous_expected'), 110)}\""
             f" → ใหม่ \"{_one_line(o.get('expected_result'), 110)}\"" for tc, o in ov],
            max(900, cap // 5), "ข้อ")
    return text


def testcases_section(tcs: List[dict], results: Dict[str, dict], overrides: Dict[str, dict], query: str, cap: int) -> str:
    """How many Test Cases each module has, then those closest to the question with their latest result."""
    if not tcs:
        return ""
    words = {w.lower() for w in _WORD_RE.findall(query or "")}
    named = set(_TC_ID_RE.findall((query or "").upper()))
    modules = Counter(t.get("module") or "ไม่ระบุโมดูล" for t in tcs)
    types = Counter(t.get("type") or "-" for t in tcs)
    head = [
        f"### [TEST CASES ของโครงการ ({len(tcs)} ข้อ) — {_cite('automation')}]",
        "- แยกตามโมดูล: " + " · ".join(f"{m} {c}" for m, c in modules.most_common(20)),
        "- แยกตามประเภท: " + " · ".join(f"{k} {v}" for k, v in types.most_common()),
        "- รายการด้านล่างเรียงตามความเกี่ยวข้องกับคำถาม:",
    ]
    ranked = sorted(enumerate(tcs), key=lambda it: (-_score(
        " ".join(str(it[1].get(k) or "") for k in ("tc_id", "req_code", "module", "title", "expected", "business_rule")),
        words, named, (it[1].get("tc_id"), it[1].get("req_code"))), it[0]))
    lines = []
    for _i, t in ranked:
        tc = t.get("tc_id")
        r = results.get(tc)
        expected = (overrides.get(tc) or {}).get("expected_result") or t.get("expected")
        line = (f"- [{tc} | {t.get('req_code') or '-'}] {_one_line(t.get('title'), 120)} ({t.get('type') or '-'}/{t.get('priority') or '-'})"
                f" → Expected: {_one_line(expected, 180)} | ผลล่าสุด: {r['status'] if r else 'ยังไม่เคยรัน'}")
        if tc in named:
            line += f" | ขั้นตอน: {_one_line(' / '.join(map(str, t.get('steps') or [])), 700)} | Test Data: {_one_line(t.get('test_data'), 200)}"
        lines.append(line)
    return _fit_lines(head, lines, cap, " Test Case ")


def strategy_section(strategy: tuple, alignment: dict, cap: int) -> str:
    if not strategy and not alignment:
        return ""
    lines = []
    if strategy:
        m = strategy[0] if isinstance(strategy[0], dict) else {}
        lines.append(f"- กลยุทธ์ Automation (Phase 1): ข้อกำหนด {m.get('total_requirements', '-')} ข้อ · ต้อง Automate {m.get('must_automate_count', '-')}"
                     f" · เลือกทำ {m.get('selective_count', '-')} · Manual {m.get('manual_only_count', '-')}")
        lines.append(f"- สรุป: {_one_line(strategy[1], 700)}")
    if alignment:
        if alignment.get("analysis_summary"):
            lines.append(f"- ความครอบคลุมและ Flow (Phase 2): {_one_line(alignment['analysis_summary'], 700)}")
        if alignment.get("recommendation"):
            lines.append(f"- คำแนะนำ: {_one_line(alignment['recommendation'], 500)}")
        gaps = [g for g in alignment.get("discrepancies") or [] if isinstance(g, dict)]
        # findings of the analysis first; "no test case yet" is already in the coverage summary
        gaps.sort(key=lambda g: (g.get("category") == "coverage", _SEVERITY.get(str(g.get("severity")).lower(), 5)))
        lines += [f"  * [{g.get('severity') or '-'}] {g.get('req_code') or '-'}: {_one_line(g.get('issue'), 200)}" for g in gaps]
    return _fit_lines([f"### [กลยุทธ์และความครอบคลุมของ AUTOMATION — {_cite('automation')}]"], lines, cap, "ประเด็น")


# --- QA Security / QA Performance ---------------------------------------------------------------

def security_section(scans: List[dict], cap: int) -> str:
    """The latest scan of each target, worst findings first."""
    if not scans:
        return ""
    from security_scanner_engine import incomplete_reasons
    lines, seen = [], set()
    for s in scans:
        target = str(s.get("target") or "").rstrip("/").lower()
        if (target, s.get("mode")) in seen:
            continue
        seen.add((target, s.get("mode")))
        sev = s.get("severity") if isinstance(s.get("severity"), dict) else {}
        unchecked = incomplete_reasons(s)
        result = f"สแกนไม่ครบ ไม่มีคะแนน ห้ามสรุปว่าผ่าน ({' / '.join(unchecked)})" if unchecked else f"คะแนน {s.get('score')} เกรด {s.get('grade')}"
        lines.append(f"- เป้าหมาย {_one_line(s.get('target'), 120)} ({s.get('mode')}, {_day(s.get('created_at'))}): {result} · "
                     + " ".join(f"{k} {sev.get(k, 0)}" for k in ("Critical", "High", "Medium", "Low", "Info")))
        findings = [f for f in s.get("findings") or [] if isinstance(f, dict)]
        findings.sort(key=lambda f: _SEVERITY.get(str(f.get("severity")).lower(), 5))
        for f in findings[:12]:
            lines.append(f"  * [{f.get('severity')}] {_one_line(f.get('title'), 140)} ({f.get('owasp') or f.get('cwe') or '-'})"
                         f" — แก้ไข: {_one_line(f.get('remediation'), 180)}")
    return _fit_lines([f"### [ผลสแกน SECURITY — {_cite('security')}]"], lines, cap, "รายการ")


def normalize_perf_reports(raw: Any, project_id: str) -> List[dict]:
    """k6 scripts the user made by hand; they are kept in the browser. Runs are read from qa_performance_runs."""
    out = []
    for r in raw if isinstance(raw, list) else []:
        if isinstance(r, dict) and str(r.get("project_id") or "") == str(project_id):
            out.append({k: r.get(k) for k in ("name", "vus", "duration", "rampUp", "rampDown", "thresholds", "date", "code")})
        if len(out) >= MAX_PERF_REPORTS:
            break
    return out


_PERF_VERDICT = {"passed": "ผ่านเกณฑ์", "failed": "ไม่ผ่านเกณฑ์", "no_criteria": "ไม่ได้ตั้งเกณฑ์ ห้ามสรุปว่าผ่าน"}


def performance_runs_section(runs: List[dict], cap: int) -> str:
    """Real k6 runs, newest first."""
    if not runs:
        return ""
    lines = []
    for r in runs:
        s, c = r.get("summary") or {}, r.get("config") or {}
        verdict = _PERF_VERDICT.get(r.get("verdict"), "รันไม่จบ ไม่มีผลตัดสิน ห้ามสรุปว่าผ่าน")
        lines.append(f"- {_one_line(r.get('menu'), 80)} / {_one_line(r.get('name'), 120)} ({_day(r.get('started_at'))}): {verdict} · "
                     f"{c.get('test_type')} {c.get('vus')} ผู้ใช้ · คำขอ {s.get('requests', '-')} · p95 {s.get('p95', '-')} ms · ล้มเหลว {s.get('fail_rate', '-')}%"
                     f" · {_one_line(r.get('note'), 200)}")
    return _fit_lines([f"### [ผลรัน K6 PERFORMANCE — {_cite('performance')}]"], lines, cap, "การรัน")


def performance_section(reports: List[dict], cap: int) -> str:
    if not reports:
        return ""
    lines = []
    for r in reports:
        lines.append(f"- {_one_line(r.get('name'), 120)} ({_day(r.get('date'))}): VUs {_one_line(r.get('vus'), 20)} · Duration {_one_line(r.get('duration'), 20)}"
                     f" · Ramp-up {_one_line(r.get('rampUp'), 20)} · Ramp-down {_one_line(r.get('rampDown'), 20)}"
                     f" · Thresholds {_one_line(json.dumps(r.get('thresholds'), ensure_ascii=False), 300)}")
    code = str(reports[0].get("code") or "")
    text = _fit_lines([f"### [สคริปต์ K6 PERFORMANCE — {_cite('performance')}]",
                       "(เป็นสคริปต์และเป้าหมายที่ตั้งไว้เท่านั้น สคริปต์กลุ่มนี้ไม่มีผลการรันจริง ห้ามสรุปว่าผ่านหรือไม่ผ่าน)"], lines, cap, "สคริปต์")
    room = cap - len(text) - 60
    if code and room > 300:
        text += f"\nสคริปต์ล่าสุด:\n{code[:room]}"
    return text


# --- everything together ------------------------------------------------------------------------

def _rows(cur, sql: str, params: tuple) -> list:
    """Rows of a query; [] when the table does not exist yet (the agent was never used)."""
    try:
        cur.execute(sql, params)
        return cur.fetchall()
    except Exception as e:
        logger.debug("Agent work not read: %s", e)
        cur.connection.rollback()
        return []


def _roster(counts: Dict[str, str]) -> str:
    lines = ["### [ผลงานของ AGENT อื่นในโครงการนี้]"]
    for aid, (name, menu, _w) in AGENTS.items():
        lines.append(f"- {name} ({menu}): {counts.get(aid) or 'ยังไม่มีผลงานในโครงการนี้'}")
    return "\n".join(lines)


def build_agent_work(project_id: str, query: str, perf_reports: Any = None) -> Dict[str, Any]:
    """{'sections': {key: text}, 'focus': [section keys], 'sources': [...]} for one project."""
    empty = {"sections": {}, "focus": [], "sources": []}
    try:
        pid = str(uuid.UUID(str(project_id)))
    except (TypeError, ValueError):
        return empty
    from db_ingestion import get_db_connection
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        one = (pid,)
        tcs = [dict(zip(("tc_id", "req_code", "module", "title", "type", "priority", "steps", "test_data", "expected", "business_rule"), r))
               for r in _rows(cur, """SELECT tc_id, req_code, module, title, tc_type, priority, test_steps, test_data,
                                             expected_result, business_rule
                                      FROM qa_automation_testcases WHERE project_id = %s::uuid ORDER BY tc_id""", one)]
        runs = _rows(cur, """SELECT started_at, tests FROM qa_live_run_history WHERE project_id = %s::uuid
                             ORDER BY started_at DESC NULLS LAST LIMIT %s""", (pid, MAX_RUNS_READ))
        overrides = {r[0]: {"expected_result": r[1], "previous_expected": r[2], "status": r[3]}
                     for r in _rows(cur, """SELECT tc_id, expected_result, previous_expected, COALESCE(status, 'pending')
                                            FROM qa_testcase_overrides WHERE project_id = %s::uuid""", one)}
        strategy = _rows(cur, """SELECT summary_metrics, executive_summary FROM qa_automation_strategies
                                 WHERE project_id = %s::uuid ORDER BY updated_at DESC LIMIT 1""", one)
        alignment = _rows(cur, "SELECT report FROM qa_alignment_reports WHERE project_id = %s::uuid LIMIT 1", one)
        scans = [dict(zip(("mode", "target", "score", "grade", "severity", "findings", "created_at", "scan_meta"), r))
                 for r in _rows(cur, """SELECT scan_mode, target_label, security_score, grade, severity_counts, findings_json, created_at,
                                               summary_json->'scan_meta'
                                        FROM qa_security_scans WHERE project_id = %s ORDER BY created_at DESC LIMIT 15""", one)]
        perf_runs = [dict(zip(("menu", "name", "verdict", "note", "config", "started_at", "summary"), r))
                     for r in _rows(cur, """SELECT menu, name, verdict, note, config, started_at, result->'summary'
                                            FROM qa_performance_runs WHERE project_id = %s::uuid AND status <> 'running'
                                            ORDER BY started_at DESC LIMIT 15""", one)]

        def count(sql):
            rows = _rows(cur, sql, one)
            return int(rows[0][0]) if rows else 0
        docs = count("SELECT count(*) FROM qa_generated_documents WHERE project_id = %s::uuid AND UPPER(COALESCE(status, '')) = 'COMPLETED'")
        audits = count("SELECT count(*) FROM qa_transactions WHERE project_id = %s::uuid")
        diagrams = count("SELECT count(*) FROM qa_analysis_diagrams WHERE project_id = %s::uuid")
        cards = count("SELECT count(*) FROM board_cards WHERE project_id = %s::uuid")
    finally:
        conn.close()

    focus = focused_agents(query)
    known_ids = {t["tc_id"] for t in tcs}
    if known_ids.intersection(_TC_ID_RE.findall((query or "").upper())) and "automation" not in focus:
        focus.append("automation")
    caps = {k: int(v * (FOCUS_FACTOR if _SECTION_AGENT[k] in focus else 1)) for k, v in _CAPS.items()}
    results = latest_results(runs)
    perf = normalize_perf_reports(perf_reports, pid)
    align = alignment[0][0] if alignment and isinstance(alignment[0][0], dict) else {}
    sections = {
        "testcases": testcases_section(tcs, results, overrides, query, caps["testcases"]),
        "runs": runs_section(runs, results, overrides, len(tcs), query, caps["runs"]),
        "strategy": strategy_section(strategy[0] if strategy else None, align, caps["strategy"]),
        "security": security_section(scans, caps["security"]),
        "performance": "\n\n".join(filter(None, [performance_runs_section(perf_runs, caps["performance"]), performance_section(perf, caps["performance"])])),
    }
    sections = {k: v for k, v in sections.items() if v}

    automation = [f"Test Case {len(tcs)} ข้อ" if tcs else "", f"รันแล้ว {len(runs)} รอบ" if runs else "",
                  "กลยุทธ์ Automation" if strategy else "", "ผลวิเคราะห์ความครอบคลุม" if align else ""]
    counts = {
        "diagram": "มีผังระบบ" if diagrams else "",
        "doc_creation": f"เอกสารที่สร้าง {docs} ฉบับ" if docs else "",
        "consult": f"ผลตรวจเอกสาร {audits} ครั้ง" if audits else "",
        "performance": " · ".join(filter(None, [f"ผลรัน k6 {len(perf_runs)}{'+' if len(perf_runs) == 15 else ''} ครั้ง" if perf_runs else "",
                                                f"สคริปต์ที่ยังไม่ได้รัน {len(perf)} ชุด" if perf else ""])),
        "automation": " · ".join(a for a in automation if a),
        "security": f"ผลสแกน {len(scans)}{'+' if len(scans) == 15 else ''} ครั้ง" if scans else "",
        "board_card": f"การ์ดที่บันทึกไว้ {cards} ใบ (เลือกการ์ดจากแถบด้านข้างเพื่อให้วิเคราะห์รายละเอียด)" if cards else "",
    }
    sections["agents"] = _roster(counts)
    # diagram, documents and QA Consult already list their own sources (db_ingestion)
    sources = [{"type": "agent", "name": f"{AGENTS[a][0]} · {counts[a]}", "category": AGENTS[a][1], "view": _VIEWS[a]}
               for a in ("automation", "security", "performance") if counts[a]]
    return {"sections": sections, "focus": [k for k in ("runs", "testcases", "strategy", "security", "performance")
                                            if k in sections and _SECTION_AGENT[k] in focus]
            + [k for k, a in (("audits", "consult"), ("diagram", "diagram"), ("generated", "doc_creation")) if a in focus],
            "sources": sources}
