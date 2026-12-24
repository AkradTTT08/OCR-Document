"""
Spectra QA — Platform Intelligence Engine
Unifies 4 Enterprise QA Capabilities across all Spectra QA modules:
  1. Release Readiness (Go / No-Go) Dashboard & Sign-Off HTML Package
  2. Requirement Traceability Matrix & Change Impact Analysis (SRS <-> TC <-> API <-> Security)
  3. 1-Click Issue Tracker Sync (GitHub Issues, Jira, Slack, MS Teams)
  4. AI Observability (Acceptance Rate, Project Budget Cap) & Smart Model Routing
"""
import base64
import html
import json
import logging
import os
import re
import threading
from datetime import datetime
from typing import Any, Dict, List, Optional

import requests

logger = logging.getLogger(__name__)

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_FEEDBACK_FILE = os.path.join(_REPO_ROOT, "data", "ai_observability_feedback.json")
_FEEDBACK_LOCK = threading.Lock()


# =========================================================================
# 1. RELEASE READINESS (GO / NO-GO) & SIGN-OFF PACKAGE
# =========================================================================

def _finding_summary(f: Dict[str, Any]) -> Dict[str, Any]:
    """Without evidence or description: Release Hub is open to users who have no QA Security menu."""
    return {k: f.get(k) for k in ("id", "severity", "title", "category", "owasp", "cwe", "target")}


def compute_release_readiness(project_id: str) -> Dict[str, Any]:
    """
    Aggregates latest signals across Security Scans, API Collections,
    Project Test Cases, and Exit Criteria into a unified GO / CONDITIONAL_GO / NO_GO decision.

    Security is judged on every scanned target, with the latest scan of each kind; the score is the lowest.
    GO needs evidence: no complete, readable security scan is NO_GO (readiness_score None), and an
    incomplete scan next to a complete one, or another signal that could not be read (its counts are None), is at best CONDITIONAL_GO.
    """
    pid = str(project_id or "").strip()
    unreadable: List[str] = []

    # 1) Security Posture Signal: every scanned target, not only the last one scanned
    sec_score: Optional[int] = None
    sec_grade = "N/A"
    sec_blockers: Optional[int] = None
    sec_warnings: Optional[int] = None
    sec_total_vulns: Optional[int] = None
    sec_last_scan = None
    sec_scans: List[Dict[str, Any]] = []
    sec_findings: List[Dict[str, Any]] = []
    no_evidence = "ยังไม่พบประวัติการสแกนความปลอดภัยของโครงการนี้"
    try:
        from security_scanner_engine import get_current_security_scans, incomplete_reasons
        from qa_security_agent import evaluate_exit_criteria

        # Without a project the history would be everyone's
        scans = get_current_security_scans(pid) if pid else []
        by_severity: Dict[str, List[Dict[str, Any]]] = {}
        seen = set()
        for s in scans:
            findings = [f for f in s["findings"] if isinstance(f, dict)]
            unchecked = incomplete_reasons(s)
            if (s["security_score"] is None and not unchecked) or (int(s["vulnerabilities_found"] or 0) > 0 and not findings):
                raise ValueError(f"scan {s['id']} has no score, or counts findings that it does not list")
            gate = evaluate_exit_criteria(findings)
            meta = s["scan_meta"]
            sec_scans.append({
                "target": str(s["target_label"] or ""),
                "scan_type": str(meta.get("profile") or meta.get("engine") or s["scan_mode"] or ""),
                "score": None if unchecked else int(s["security_score"]),
                "grade": str(s["grade"] or "N/A"),
                "blockers": int(gate["blocker_count"]),
                "warnings": int(gate["warning_count"]),
                "incomplete": bool(unchecked),
                "incomplete_reasons": unchecked,
                "scanned_at": str(s["created_at"] or "")[:19],
            })
            for f in findings:
                # Two kinds of scan can report the same thing
                key = (f.get("severity"), f.get("title"), f.get("target"))
                if key not in seen:
                    seen.add(key)
                    by_severity.setdefault(str(f.get("severity") or "Info").strip().lower(), []).append(f)
        if sec_scans:
            sec_findings = [f for sev in ("critical", "high", "medium", "low") for f in by_severity.pop(sev, [])]
            sec_total_vulns = len(sec_findings)
            sec_findings += [f for rest in by_severity.values() for f in rest]
            gate = evaluate_exit_criteria(sec_findings)
            sec_blockers, sec_warnings = int(gate["blocker_count"]), int(gate["warning_count"])
            scored = [s for s in sec_scans if s["score"] is not None]
            if scored:
                worst = min(scored, key=lambda s: s["score"])
                sec_score, sec_grade = worst["score"], worst["grade"]
            else:
                no_evidence = "ยังไม่มีผลสแกนความปลอดภัยที่เสร็จสมบูรณ์"
            sec_last_scan = sec_scans[0]["scanned_at"]
    except Exception as e:
        logger.warning(f"Release readiness security lookup failed: {e}")
        no_evidence = "อ่านผลสแกนความปลอดภัยไม่ได้"
        sec_score, sec_scans, sec_findings = None, [], []
        sec_blockers = sec_warnings = sec_total_vulns = None

    def where(scans_with_issue):
        return ", ".join(dict.fromkeys(f"{s['target']} ({s['scan_type']})" for s in scans_with_issue))

    incomplete = [s for s in sec_scans if s["incomplete"]]

    # 2) API Collection Coverage Signal
    api_collections_count: Optional[int] = None
    api_endpoints_count: Optional[int] = None
    try:
        from api_collections_manager import get_project_api_collections

        ok, cols = get_project_api_collections(pid) if pid else (False, [])
        if ok and isinstance(cols, list):
            api_collections_count = len(cols)
            api_endpoints_count = sum(len(c.get("endpoints") or []) for c in cols if isinstance(c, dict))
    except Exception as e:
        logger.warning(f"Release readiness API collections lookup failed: {e}")
    if api_endpoints_count is None:
        unreadable.append("API Collections")

    # 3) Requirements & Test Cases Signal
    counts: Dict[str, Optional[int]] = {"structured_requirements": None, "qa_transactions": None}
    try:
        from db_ingestion import get_db_connection

        conn = get_db_connection()
        try:
            cur = conn.cursor()
            for table in counts:
                try:
                    cur.execute(f"SELECT COUNT(*) FROM {table} WHERE project_id = %s", (pid,))
                    counts[table] = int(cur.fetchone()[0])
                except Exception as e:
                    logger.warning(f"Release readiness {table} count failed: {e}")
                    conn.rollback()
            cur.close()
        finally:
            conn.close()
    except Exception as e:
        logger.warning(f"Release readiness DB counts failed: {e}")
    req_count, tc_count = counts["structured_requirements"], counts["qa_transactions"]
    if req_count is None:
        unreadable.append("Requirements")
    if tc_count is None:
        unreadable.append("QA Consult Sessions")

    # 4) Compute Unified GO / CONDITIONAL_GO / NO_GO Decision
    reasons: List[str] = []
    if sec_score is None and not sec_blockers:
        decision = "NO_GO"
        decision_label = f"NO-GO — {no_evidence} จึงยังยืนยันความพร้อมไม่ได้"
        tone = "critical"
        reasons.append(f"{no_evidence} กรุณาสแกนที่เมนู QA Security ก่อนตัดสินใจ Release")
    elif sec_blockers:
        decision = "NO_GO"
        decision_label = "NO-GO — พบ Security Blocker ที่ต้องแก้ไขก่อนขึ้น Production"
        tone = "critical"
        reasons.append(f"พบช่องโหว่ระดับ Blocker จำนวน {sec_blockers} รายการ ที่ {where(s for s in sec_scans if s['blockers'])}")
    elif sec_score < 60:
        decision = "NO_GO"
        decision_label = f"NO-GO — คะแนนความปลอดภัยต่ำกว่าเกณฑ์ ({sec_score}/100)"
        tone = "critical"
        reasons.append(f"Security Posture Score ({sec_score}/100) ต่ำกว่าเกณฑ์ขั้นต่ำ 60/100 ที่ {where(s for s in sec_scans if s['score'] is not None and s['score'] < 60)}")
    elif sec_warnings or incomplete or unreadable:
        decision = "CONDITIONAL_GO"
        decision_label = "CONDITIONAL GO — ไม่พบ Blocker แต่มีรายการ Warning หรือหลักฐานยังไม่ครบ"
        tone = "warning"
    else:
        decision = "GO"
        decision_label = "GO FOR RELEASE — ผ่านเกณฑ์ความปลอดภัยของทุกเป้าหมายที่สแกน"
        tone = "pass"
        reasons.append(f"ไม่พบ Security Blocker หรือ Warning ในสแกนล่าสุดของ {where(sec_scans)}")
    if sec_warnings:
        reasons.append(f"พบ Security Warning จำนวน {sec_warnings} รายการ ที่ {where(s for s in sec_scans if s['warnings'])} ควรแก้ไขหรือขออนุมัติยกเว้นก่อน Release")
    for s in incomplete:
        reasons.append(f"การสแกน {where([s])} ไม่ครบ: {' / '.join(s['incomplete_reasons'])} กรุณาสแกนใหม่")
    if unreadable:
        reasons.append(f"อ่านข้อมูลไม่ได้: {', '.join(unreadable)}")

    readiness_score = sec_score
    if readiness_score is not None and api_endpoints_count:
        readiness_score = min(100, readiness_score + 2)

    return {
        "project_id": pid,
        "generated_at": datetime.now().isoformat(),
        "decision": decision,
        "decision_label": decision_label,
        "tone": tone,
        "readiness_score": readiness_score,
        "reasons": reasons,
        "pillars": {
            "security": {
                "score": sec_score,
                "grade": sec_grade,
                "blockers": sec_blockers,
                "warnings": sec_warnings,
                "total_findings": sec_total_vulns,
                "last_scan": sec_last_scan,
                "scans": sec_scans,
            },
            "api_coverage": {
                "collections": api_collections_count,
                "endpoints": api_endpoints_count,
            },
            "qa_artifacts": {
                "requirements": req_count,
                "qa_transactions": tc_count,
            },
        },
        "top_findings": [_finding_summary(f) for f in sec_findings[:8]],
    }


def generate_release_signoff_html(readiness: Dict[str, Any]) -> str:
    """Generates a printable executive Release Sign-Off HTML document."""
    esc = html.escape
    logo_src = ""
    try:
        logo_path = os.path.join(_REPO_ROOT, "svelte-app", "public", "spectra-logo.png")
        if os.path.isfile(logo_path):
            with open(logo_path, "rb") as f:
                logo_src = "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")
    except Exception:
        pass

    sec = (readiness.get("pillars") or {}).get("security") or {}
    api_c = (readiness.get("pillars") or {}).get("api_coverage") or {}
    qa_a = (readiness.get("pillars") or {}).get("qa_artifacts") or {}

    def num(value: Any) -> Any:
        return "N/A" if value is None else value

    reasons_li = "".join(f"<li>{esc(r)}</li>" for r in (readiness.get("reasons") or []))
    logo_img = f'<img src="{logo_src}" alt="Spectra QA Logo" />' if logo_src else ""

    return f"""<!DOCTYPE html>
<html lang="th">
<head>
  <meta charset="UTF-8" />
  <title>Spectra QA Release Sign-Off — {esc(str(readiness.get('project_id') or 'Project'))}</title>
  <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@700;800&family=Prompt:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <style>
    body {{ margin:0; background:#090b12; color:#f8fafc; font-family:'Prompt',sans-serif; padding:32px 20px; }}
    .card {{ max-width:920px; margin:0 auto; padding:28px; border-radius:20px; background:#111420; border:1px solid rgba(255,255,255,.12); }}
    .head {{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px; border-bottom:1px solid rgba(255,255,255,.1); padding-bottom:18px; }}
    .brand {{ display:flex; align-items:center; gap:14px; }}
    .logo {{ width:48px; height:48px; border-radius:12px; overflow:hidden; background:#080912; border:1px solid rgba(168,85,247,.45); }}
    .logo img {{ width:100%; height:100%; object-fit:cover; }}
    .decision {{ padding:8px 18px; border-radius:999px; font-family:'Outfit',sans-serif; font-weight:800; font-size:1rem; }}
    .tone-pass {{ background:rgba(16,185,129,.18); color:#6ee7b7; border:1px solid rgba(52,211,153,.45); }}
    .tone-warning {{ background:rgba(245,158,11,.18); color:#fcd34d; border:1px solid rgba(251,191,36,.45); }}
    .tone-critical {{ background:rgba(244,63,94,.2); color:#fda4af; border:1px solid rgba(251,113,133,.45); }}
    .grid {{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:14px; margin:20px 0; }}
    .kpi {{ padding:16px; border-radius:12px; background:#0b0d16; border:1px solid rgba(255,255,255,.08); }}
    .kpi small {{ color:#94a3b8; display:block; font-size:.76rem; }}
    .kpi strong {{ font-family:'Outfit',sans-serif; font-size:1.45rem; }}
    .btn {{ padding:8px 14px; border-radius:10px; background:#6366f1; color:#fff; border:none; font-family:inherit; font-weight:600; cursor:pointer; }}
    @media print {{ body {{ background:#fff; color:#0f172a; }} .card,.kpi {{ background:#fff; color:#0f172a; border-color:#cbd5e1; }} .btn {{ display:none; }} }}
  </style>
</head>
<body>
  <div class="card">
    <div class="head">
      <div class="brand">
        <div class="logo">{logo_img}</div>
        <div>
          <h1 style="margin:0;font-size:1.3rem;">SPECTRA QA — Release Readiness Sign-Off</h1>
          <div style="color:#94a3b8;font-size:.82rem;">Project: {esc(str(readiness.get('project_id') or 'Workspace'))} • {esc(str(readiness.get('generated_at') or '')[:19].replace('T',' '))}</div>
        </div>
      </div>
      <div style="display:flex;align-items:center;gap:10px;">
        <span class="decision tone-{esc(str(readiness.get('tone') or 'warning'))}">{esc(str(readiness.get('decision') or 'CONDITIONAL_GO'))}</span>
        <button class="btn" onclick="window.print()">พิมพ์ / PDF</button>
      </div>
    </div>
    <p style="margin:16px 0 0;font-weight:600;">{esc(str(readiness.get('decision_label') or ''))}</p>
    <ul style="color:#cbd5e1;font-size:.88rem;">{reasons_li}</ul>
    <div class="grid">
      <div class="kpi"><small>Security Posture</small><strong>{num(sec.get('score'))}/100 ({esc(str(sec.get('grade') or 'N/A'))})</strong><div>Blockers: {num(sec.get('blockers'))} • Warnings: {num(sec.get('warnings'))}</div></div>
      <div class="kpi"><small>API Coverage</small><strong>{num(api_c.get('endpoints'))} Endpoints</strong><div>{num(api_c.get('collections'))} Collections</div></div>
      <div class="kpi"><small>QA Artifacts</small><strong>{num(qa_a.get('requirements'))} Reqs</strong><div>{num(qa_a.get('qa_transactions'))} QA Sessions</div></div>
    </div>
  </div>
</body>
</html>"""


# =========================================================================
# 2. REQUIREMENT TRACEABILITY MATRIX & CHANGE IMPACT ANALYSIS
# =========================================================================

def _extract_keywords(text: str) -> set:
    tokens = re.findall(r"[a-zA-Z0-9_/-]{3,}|[\u0E00-\u0E7F]{3,}", str(text or "").lower())
    stop = {"the", "and", "for", "with", "from", "api", "http", "https", "get", "post", "put", "delete", "การ", "ของ", "และ", "ระบบ"}
    return {t for t in tokens if t not in stop}


# Words in most requirements, URLs or findings: sharing one does not make two of them related
_COMMON_WORDS = {
    "the", "and", "for", "with", "from", "via", "not", "all", "can", "api", "http", "https", "get", "post", "put", "patch", "delete",
    "user", "users", "system", "data", "web", "page", "app", "application", "static", "assets", "health", "healthz",
    "test", "index", "html", "missing", "header", "headers", "content", "information", "security", "policy", "type", "set", "server",
}


def _words(text: Any) -> set:
    found = re.findall(r"[a-z][a-z0-9]{2,}|[\u0E00-\u0E7F]{3,}", str(text or "").lower())
    # "orders" and "order" are the same word here
    return {w[:-1] if w.endswith("s") and len(w) > 4 else w for w in found if w not in _COMMON_WORDS}


def _url_path(url: Any) -> str:
    """The path in 'https://host/a/b?x=1' or '/a/b', without '/' at the end."""
    path = re.sub(r"^[a-z][a-z0-9+.-]*://[^/?#]*", "", str(url or "").strip(), flags=re.I)
    return re.split(r"[?#]", path)[0].rstrip("/").lower()


def _declared_endpoint(text: Any) -> Optional[tuple]:
    """(method, path) of a requirement's API such as 'POST /api/orders (implied)', or None."""
    m = re.search(r"\b(GET|POST|PUT|PATCH|DELETE)\s+(\S+)", str(text or ""), re.I)
    return (m.group(1).upper(), _url_path(m.group(2).rstrip(",;)"))) if m else None


def _same_path(declared: str, actual: str) -> bool:
    """'/api/orders/{id}' is the same endpoint as '/api/orders/15'."""
    pattern = re.sub(r"\\\{[^/]*?\\\}|:[a-z_]\w*", "[^/]+", re.escape(declared))
    return bool(declared) and re.fullmatch(pattern, actual) is not None


def build_traceability_matrix(project_id: str) -> Dict[str, Any]:
    """Links Requirements <-> API Endpoints <-> Security Findings for a project.
    COVERED needs an endpoint in an API Collection; a security finding alone is not coverage.
    Raises when the requirements cannot be read; 'unreadable' names the other sources that could not be."""
    pid = str(project_id or "").strip()
    reqs: List[Dict[str, Any]] = []
    endpoints: List[Dict[str, Any]] = []
    sec_findings: List[Dict[str, Any]] = []
    unreadable: List[str] = []

    if pid:
        from db_ingestion import get_db_connection
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT req_id, req_code, title, description, api_endpoints FROM structured_requirements "
                "WHERE project_id = %s ORDER BY created_at DESC, req_code",
                (pid,),
            )
            for row in cur.fetchall() or []:
                reqs.append({
                    "id": str(row[1] or f"REQ-{str(row[0])[:8]}"),
                    "title": str(row[2] or ""),
                    "words": _words(f"{row[2] or ''} {row[3] or ''}"),
                    "declared": [str(e) for e in row[4] if e] if isinstance(row[4], list) else [],
                })
            cur.close()
        finally:
            conn.close()

        try:
            from api_collections_manager import get_project_api_collections
            ok, cols = get_project_api_collections(pid)
            if not ok or not isinstance(cols, list):
                raise RuntimeError(cols)
            for c in cols:
                for ep in c.get("endpoints") or []:
                    url = str(ep.get("url") or ep.get("path") or "")
                    path = _url_path(url)
                    entry = {"method": (ep.get("method") or "GET").upper(), "url": url, "path": path, "words": _words(path)}
                    # The same request is often captured more than once
                    if entry not in endpoints:
                        endpoints.append(entry)
        except Exception as e:
            logger.warning(f"Traceability API collections lookup failed: {e}")
            unreadable.append("API Collections")

        try:
            from security_scanner_engine import get_current_security_scans
            seen = set()
            for s in get_current_security_scans(pid):
                for f in s["findings"]:
                    key = (f.get("title"), f.get("target")) if isinstance(f, dict) else None
                    if key and key not in seen:
                        seen.add(key)
                        path = _url_path(f.get("target"))
                        asset = re.search(r"\.(js|css|svg|png|jpe?g|ico|woff2?|xml|txt|map)$", path)
                        sec_findings.append({
                            "label": f"[{f.get('severity')}] {f.get('title')}",
                            "title_words": _words(f"{f.get('title')} {f.get('title_en') or ''}"),
                            "path_words": set() if asset else _words(path),
                        })
        except Exception as e:
            logger.warning(f"Traceability security lookup failed: {e}")
            unreadable.append("Security Findings")

    rows: List[Dict[str, Any]] = []
    for req in reqs:
        declared = [d for d in map(_declared_endpoint, req["declared"]) if d]
        linked_eps = [
            ep for ep in endpoints
            if req["words"] & ep["words"]
            or any(method == ep["method"] and _same_path(path, ep["path"]) for method, path in declared)
        ]
        linked_sec = [
            f for f in sec_findings
            if req["words"] & f["path_words"] or len(req["words"] & f["title_words"]) >= 2
        ]
        rows.append({
            "req_id": req["id"],
            "title": req["title"],
            "linked_endpoints": [f"{e['method']} {e['url']}" for e in linked_eps[:5]],
            "declared_endpoints": req["declared"][:5],
            "linked_security_findings": list(dict.fromkeys(f["label"] for f in linked_sec))[:5],
            "coverage_status": "COVERED" if linked_eps else "NEEDS_LINKING",
        })

    return {
        "project_id": pid,
        "total_requirements": len(reqs),
        "total_endpoints": len(endpoints),
        "total_security_findings": len(sec_findings),
        "unreadable": unreadable,
        "matrix": rows,
    }


def analyze_requirement_impact(project_id: str, change_text: str) -> Dict[str, Any]:
    """Given a changed requirement/feature description, pinpoints impacted APIs, Reqs & Security checks."""
    change = str(change_text or "").strip()
    if len(change) < 4:
        raise ValueError("กรุณาระบุรายละเอียด Requirement หรือฟีเจอร์ที่เปลี่ยนแปลง")

    trace = build_traceability_matrix(project_id)
    ck = _extract_keywords(change)

    impacted_reqs = [r for r in trace["matrix"] if ck & _extract_keywords(r["title"])]
    recommended_security_checks: List[str] = []
    low = change.lower()
    if any(k in low for k in ("login", "auth", "token", "session", "logout", "password", "otp")):
        recommended_security_checks.append("Auth & Session: ตรวจ Cookie Flags (HttpOnly/Secure/SameSite) และทดสอบ Revoked Token หลัง Logout")
    if any(k in low for k in ("role", "admin", "permission", "user", "id", "order", "profile", "สิทธิ์")):
        recommended_security_checks.append("Authorization (IDOR/RBAC): รัน Auth Matrix Test สลับ Token Admin / User A / User B / Guest")
    if any(k in low for k in ("price", "discount", "coupon", "payment", "credit", "ราคา", "ชำระเงิน", "ส่วนลด")):
        recommended_security_checks.append("Business Logic: ทดสอบ Parameter Tampering (ราคาติดลบ) และ Race Condition การตัดยอดซ้ำ")
    if any(k in low for k in ("upload", "file", "pdf", "image", "อัปโหลด", "ไฟล์")):
        recommended_security_checks.append("Input & File Upload: ทดสอบนามสกุลไฟล์ต้องห้าม, Magic Bytes และขนาดไฟล์เกินกำหนด")
    if not recommended_security_checks:
        recommended_security_checks.append("API & Error Config: รัน OWASP ZAP Passive Proxy + ตรวจ JSON Data Exposure & Security Headers")

    return {
        "project_id": project_id,
        "change_summary": change,
        "keywords_matched": sorted(list(ck))[:12],
        "impacted_requirements": impacted_reqs[:10],
        "recommended_security_checks": recommended_security_checks,
        "total_impacted_reqs": len(impacted_reqs),
    }


# =========================================================================
# 3. 1-CLICK ISSUE TRACKER SYNC (GITHUB / JIRA / SLACK / MS TEAMS)
# =========================================================================

def sync_issue_to_tracker(
    provider: str,
    title: str,
    description: str,
    severity: str = "High",
    evidence: str = "",
    remediation: str = "",
    target: str = "",
    dry_run: bool = False,
) -> Dict[str, Any]:
    """
    Pushes a security finding or failed QA defect to GitHub Issues, Jira, Slack, or MS Teams.
    Reads credentials from environment variables (GITHUB_TOKEN + GITHUB_REPO, JIRA_URL + JIRA_EMAIL +
    JIRA_API_TOKEN + JIRA_PROJECT_KEY, SLACK_WEBHOOK_URL, TEAMS_WEBHOOK_URL).
    When credentials are not configured or dry_run=True, returns a ready-to-use formatted payload preview.
    """
    prov = str(provider or "github").strip().lower()
    if prov not in ("github", "jira", "slack", "teams"):
        raise ValueError("รองรับเฉพาะ provider: github, jira, slack หรือ teams")

    issue_title = f"[{severity.upper()}] {title}".strip()
    body_md = "\n".join(filter(None, [
        f"**Severity:** `{severity}`",
        f"**Target:** `{target}`" if target else "",
        f"\n### รายละเอียด (Description)\n{description}" if description else "",
        f"\n### หลักฐานที่ตรวจพบ (Evidence)\n```\n{evidence}\n```" if evidence else "",
        f"\n### แนวทางแก้ไข (Remediation)\n{remediation}" if remediation else "",
        "\n---\n*Synced by Spectra QA Platform*",
    ]))

    if prov == "github":
        gh_token = os.environ.get("GITHUB_TOKEN", "").strip()
        gh_repo = os.environ.get("GITHUB_REPO", "").strip()
        payload = {"title": issue_title, "body": body_md, "labels": ["security", f"severity:{severity.lower()}", "spectra-qa"]}
        if dry_run or not gh_token or not gh_repo:
            return {
                "success": True,
                "mode": "dry_run_preview",
                "provider": "github",
                "message": "โหมด Preview (ตั้งค่า GITHUB_TOKEN และ GITHUB_REPO ใน .env เพื่อส่งจริง)",
                "payload": payload,
            }
        res = requests.post(
            f"https://api.github.com/repos/{gh_repo}/issues",
            headers={"Authorization": f"Bearer {gh_token}", "Accept": "application/vnd.github+json"},
            json=payload,
            timeout=12,
        )
        res.raise_for_status()
        data = res.json()
        return {"success": True, "mode": "live", "provider": "github", "issue_url": data.get("html_url"), "issue_number": data.get("number")}

    if prov == "jira":
        j_url = os.environ.get("JIRA_URL", "").strip().rstrip("/")
        j_email = os.environ.get("JIRA_EMAIL", "").strip()
        j_tok = os.environ.get("JIRA_API_TOKEN", "").strip()
        j_proj = os.environ.get("JIRA_PROJECT_KEY", "QA").strip()
        payload = {
            "fields": {
                "project": {"key": j_proj},
                "summary": issue_title[:240],
                "description": body_md,
                "issuetype": {"name": "Bug"},
                "labels": ["spectra-qa", "security"],
            }
        }
        if dry_run or not (j_url and j_email and j_tok):
            return {
                "success": True,
                "mode": "dry_run_preview",
                "provider": "jira",
                "message": "โหมด Preview (ตั้งค่า JIRA_URL, JIRA_EMAIL, JIRA_API_TOKEN, JIRA_PROJECT_KEY ใน .env เพื่อส่งจริง)",
                "payload": payload,
            }
        res = requests.post(f"{j_url}/rest/api/2/issue", auth=(j_email, j_tok), json=payload, timeout=12)
        res.raise_for_status()
        data = res.json()
        return {"success": True, "mode": "live", "provider": "jira", "issue_key": data.get("key"), "issue_url": f"{j_url}/browse/{data.get('key')}"}

    if prov == "slack":
        hook = os.environ.get("SLACK_WEBHOOK_URL", "").strip()
        payload = {"text": f":shield: *{issue_title}*\nTarget: `{target}`\n{description[:300]}\n*Remediation:* {remediation[:300]}"}
        if dry_run or not hook:
            return {
                "success": True,
                "mode": "dry_run_preview",
                "provider": "slack",
                "message": "โหมด Preview (ตั้งค่า SLACK_WEBHOOK_URL ใน .env เพื่อส่งจริง)",
                "payload": payload,
            }
        res = requests.post(hook, json=payload, timeout=10)
        res.raise_for_status()
        return {"success": True, "mode": "live", "provider": "slack", "message": "ส่งแจ้งเตือนเข้า Slack เรียบร้อยแล้ว"}

    # MS Teams
    hook = os.environ.get("TEAMS_WEBHOOK_URL", "").strip()
    payload = {
        "@type": "MessageCard",
        "themeColor": "F43F5E" if severity.lower() in ("critical", "high") else "F59E0B",
        "summary": issue_title,
        "sections": [{"activityTitle": issue_title, "text": body_md}],
    }
    if dry_run or not hook:
        return {
            "success": True,
            "mode": "dry_run_preview",
            "provider": "teams",
            "message": "โหมด Preview (ตั้งค่า TEAMS_WEBHOOK_URL ใน .env เพื่อส่งจริง)",
            "payload": payload,
        }
    res = requests.post(hook, json=payload, timeout=10)
    res.raise_for_status()
    return {"success": True, "mode": "live", "provider": "teams", "message": "ส่งแจ้งเตือนเข้า Microsoft Teams เรียบร้อยแล้ว"}


# =========================================================================
# 4. AI OBSERVABILITY (ACCEPTANCE RATE + BUDGET CAP) & SMART MODEL ROUTING
# =========================================================================

def _load_feedback_records() -> List[Dict[str, Any]]:
    try:
        if os.path.isfile(_FEEDBACK_FILE):
            with open(_FEEDBACK_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
    except Exception:
        pass
    return []


def record_ai_feedback(module: str, accepted: bool, project_id: str = "", note: str = "") -> Dict[str, Any]:
    """Records whether a QA engineer accepted or edited an AI-generated output (Test Case / Translation / Remediation)."""
    entry = {
        "timestamp": datetime.now().isoformat(),
        "module": str(module or "qa_security"),
        "project_id": str(project_id or ""),
        "accepted": bool(accepted),
        "note": str(note or "")[:200],
    }
    with _FEEDBACK_LOCK:
        records = _load_feedback_records()
        records.append(entry)
        records = records[-500:]
        os.makedirs(os.path.dirname(_FEEDBACK_FILE), exist_ok=True)
        with open(_FEEDBACK_FILE, "w", encoding="utf-8") as f:
            json.dump(records, f, indent=2, ensure_ascii=False)
    return entry


def route_ai_model(task_type: str, input_chars: int = 0) -> Dict[str, Any]:
    """
    Smart Model Router: picks the most cost-effective model for the task complexity.
      - Fast / Lightweight (translate, summarize, header_advice): gemini-3.1-flash-lite
      - Complex Reasoning (business_logic, architecture_review, deep_sast): gemini-3.1-flash-lite (forced)
    """
    t = str(task_type or "general").strip().lower()
    chars = int(input_chars or 0)
    if t in ("translate", "translation", "short_summary", "classify", "spellcheck") and chars < 8000:
        return {
            "task_type": t,
            "recommended_model": os.environ.get("GEMINI_FAST_MODEL", "gemini-3.1-flash-lite"),
            "tier": "fast_economy",
            "estimated_cost_saving_pct": 65,
            "reason": "งานแปล/สรุปความยาวปานกลาง ใช้โมเดล Flash ได้ความแม่นยำสูงและประหยัดต้นทุนกว่า Pro ~65%",
        }
    if t in ("business_logic", "deep_sast", "architecture_review", "security_audit") or chars >= 20000:
        return {
            "task_type": t,
            "recommended_model": os.environ.get("GEMINI_PRO_MODEL", "gemini-3.1-flash-lite"),
            "tier": "deep_reasoning",
            "estimated_cost_saving_pct": 0,
            "reason": "งานวิเคราะห์ Business Logic / Security เชิงลึกหรืออินพุตยาว แนะนำใช้โมเดล Pro เพื่อความแม่นยำสูงสุด",
        }
    return {
        "task_type": t,
        "recommended_model": os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite"),
        "tier": "balanced",
        "estimated_cost_saving_pct": 40,
        "reason": "งาน QA ทั่วไป ใช้โมเดล Balanced Flash เพื่อความเร็วและต้นทุนที่สมดุล",
    }


def get_ai_observability_stats(project_id: str = "") -> Dict[str, Any]:
    """Returns AI Acceptance Rate, Project Budget Cap status, and Job Queue health."""
    from core.job_queue import get_queue_stats

    records = _load_feedback_records()
    if project_id:
        records = [r for r in records if r.get("project_id") == project_id]

    total_fb = len(records)
    accepted_fb = sum(1 for r in records if r.get("accepted"))
    acceptance_rate = round((accepted_fb / total_fb) * 100, 1) if total_fb > 0 else None

    monthly_budget_thb = float(os.environ.get("SPECTRA_AI_MONTHLY_BUDGET_THB", "1500"))
    spent_thb = 0.0
    try:
        from db_ingestion import get_api_usage_stats
        stats = get_api_usage_stats(time_filter="month")
        if isinstance(stats, dict):
            spent_thb = float(stats.get("total_cost_thb") or 0.0)
    except Exception:
        pass

    budget_pct = round((spent_thb / monthly_budget_thb) * 100, 1) if monthly_budget_thb > 0 else 0.0

    return {
        "project_id": project_id or "all",
        "acceptance_rate_pct": acceptance_rate,
        "total_feedback": total_fb,
        "accepted_count": accepted_fb,
        "budget": {
            "monthly_cap_thb": monthly_budget_thb,
            "spent_thb": round(spent_thb, 2),
            "utilization_pct": budget_pct,
            "status": "OVER_BUDGET" if budget_pct >= 100 else "WARNING" if budget_pct >= 80 else "HEALTHY",
        },
        "job_queue": get_queue_stats(),
        "routing_policy": {
            "fast_economy": os.environ.get("GEMINI_FAST_MODEL", "gemini-3.1-flash-lite"),
            "deep_reasoning": os.environ.get("GEMINI_PRO_MODEL", "gemini-3.1-flash-lite"),
        },
    }
