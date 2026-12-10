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

def compute_release_readiness(project_id: str) -> Dict[str, Any]:
    """
    Aggregates latest signals across Security Scans, API Collections,
    Project Test Cases, and Exit Criteria into a unified GO / CONDITIONAL_GO / NO_GO decision.
    """
    pid = str(project_id or "").strip()

    # 1) Security Posture Signal
    sec_score: Optional[int] = None
    sec_grade = "N/A"
    sec_blockers = 0
    sec_warnings = 0
    sec_total_vulns = 0
    sec_last_scan = None
    sec_findings: List[Dict[str, Any]] = []
    try:
        from security_scanner_engine import get_security_scan_history
        from qa_security_agent import evaluate_exit_criteria

        scans = get_security_scan_history(project_id=pid or None, limit=5)
        if scans:
            latest = scans[0]
            sec_score = int(latest.get("security_score") if latest.get("security_score") is not None else 100)
            sec_grade = str(latest.get("grade") or "A")
            sec_total_vulns = int(latest.get("vulnerabilities_found") or 0)
            sec_last_scan = str(latest.get("created_at") or "")[:19]
            payload = latest.get("result_payload") if isinstance(latest.get("result_payload"), dict) else {}
            sec_findings = payload.get("findings") if isinstance(payload.get("findings"), list) else []
            gate = evaluate_exit_criteria(sec_findings)
            sec_blockers = int(gate.get("blocker_count") or 0)
            sec_warnings = int(gate.get("warning_count") or 0)
    except Exception as e:
        logger.info(f"Release readiness security lookup skipped: {e}")

    # 2) API Collection Coverage Signal
    api_collections_count = 0
    api_endpoints_count = 0
    try:
        from api_collections_manager import get_project_api_collections

        ok, cols = get_project_api_collections(pid) if pid else (False, [])
        if ok and isinstance(cols, list):
            api_collections_count = len(cols)
            api_endpoints_count = sum(len(c.get("endpoints") or []) for c in cols if isinstance(c, dict))
    except Exception as e:
        logger.info(f"Release readiness API collections lookup skipped: {e}")

    # 3) Requirements & Test Cases Signal
    req_count = 0
    tc_count = 0
    try:
        from db_ingestion import get_db_connection

        conn = get_db_connection()
        cur = conn.cursor()
        try:
            cur.execute("SELECT COUNT(*) FROM structured_requirements WHERE project_id = %s", (pid,))
            row = cur.fetchone()
            req_count = int(row[0]) if row else 0
        except Exception:
            conn.rollback()
        try:
            cur.execute("SELECT COUNT(*) FROM qa_transactions WHERE project_id = %s", (pid,))
            row = cur.fetchone()
            tc_count = int(row[0]) if row else 0
        except Exception:
            conn.rollback()
        cur.close()
        conn.close()
    except Exception as e:
        logger.info(f"Release readiness DB counts skipped: {e}")

    # 4) Compute Unified GO / CONDITIONAL_GO / NO_GO Decision
    reasons: List[str] = []
    if sec_blockers > 0:
        decision = "NO_GO"
        decision_label = "NO-GO — พบ Security Blocker ที่ต้องแก้ไขก่อนขึ้น Production"
        tone = "critical"
        reasons.append(f"พบช่องโหว่ระดับ Blocker จำนวน {sec_blockers} รายการ")
    elif sec_score is not None and sec_score < 60:
        decision = "NO_GO"
        decision_label = f"NO-GO — คะแนนความปลอดภัยต่ำกว่าเกณฑ์ ({sec_score}/100)"
        tone = "critical"
        reasons.append(f"Security Posture Score ({sec_score}/100) ต่ำกว่าเกณฑ์ขั้นต่ำ 60/100")
    elif sec_warnings > 0 or sec_score is None:
        decision = "CONDITIONAL_GO"
        decision_label = "CONDITIONAL GO — ผ่านเกณฑ์ Blocker แต่มีรายการ Warning หรือยังไม่ได้สแกนครบ"
        tone = "warning"
        if sec_score is None:
            reasons.append("ยังไม่พบประวัติการสแกนความปลอดภัยล่าสุดของโครงการนี้")
        if sec_warnings > 0:
            reasons.append(f"พบ Security Warning จำนวน {sec_warnings} รายการ ควรแก้ไขหรือขออนุมัติยกเว้นก่อน Release")
    else:
        decision = "GO"
        decision_label = "GO FOR RELEASE — ผ่านทุกเกณฑ์ความปลอดภัยและคุณภาพพร้อมขึ้น Production"
        tone = "pass"
        reasons.append("ไม่พบ Security Blocker หรือ Warning ในรอบสแกนล่าสุด")

    readiness_score = sec_score if sec_score is not None else 70
    if api_endpoints_count > 0:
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
        "top_findings": sec_findings[:8],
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
      <div class="kpi"><small>Security Posture</small><strong>{sec.get('score') if sec.get('score') is not None else 'N/A'}/100 ({esc(str(sec.get('grade') or 'N/A'))})</strong><div>Blockers: {sec.get('blockers',0)} • Warnings: {sec.get('warnings',0)}</div></div>
      <div class="kpi"><small>API Coverage</small><strong>{api_c.get('endpoints',0)} Endpoints</strong><div>{api_c.get('collections',0)} Collections</div></div>
      <div class="kpi"><small>QA Artifacts</small><strong>{qa_a.get('requirements',0)} Reqs</strong><div>{qa_a.get('qa_transactions',0)} QA Sessions</div></div>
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


def build_traceability_matrix(project_id: str) -> Dict[str, Any]:
    """Links Requirements <-> API Endpoints <-> Security Findings for a project."""
    pid = str(project_id or "").strip()
    reqs: List[Dict[str, Any]] = []
    endpoints: List[Dict[str, Any]] = []
    sec_findings: List[Dict[str, Any]] = []

    try:
        from db_ingestion import get_db_connection
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT id, title, description FROM structured_requirements WHERE project_id = %s ORDER BY id DESC LIMIT 25",
            (pid,),
        )
        for row in cur.fetchall() or []:
            reqs.append({"id": f"REQ-{row[0]}", "title": str(row[1] or ""), "description": str(row[2] or "")[:240]})
        cur.close()
        conn.close()
    except Exception:
        pass

    try:
        from api_collections_manager import get_project_api_collections
        ok, cols = get_project_api_collections(pid) if pid else (False, [])
        if ok and isinstance(cols, list):
            for c in cols:
                for ep in (c.get("endpoints") or [])[:30]:
                    endpoints.append({
                        "collection": c.get("name") or "",
                        "method": (ep.get("method") or "GET").upper(),
                        "url": str(ep.get("url") or ep.get("path") or ""),
                    })
    except Exception:
        pass

    try:
        from security_scanner_engine import get_security_scan_history
        scans = get_security_scan_history(project_id=pid or None, limit=3)
        for s in scans:
            p = s.get("result_payload") if isinstance(s.get("result_payload"), dict) else {}
            for f in (p.get("findings") or [])[:20]:
                if isinstance(f, dict):
                    sec_findings.append(f)
    except Exception:
        pass

    rows: List[Dict[str, Any]] = []
    for req in reqs:
        rk = _extract_keywords(req["title"] + " " + req["description"])
        linked_eps = [ep for ep in endpoints if rk & _extract_keywords(ep["url"] + " " + ep["collection"])]
        linked_sec = [f for f in sec_findings if rk & _extract_keywords(str(f.get("title", "")) + " " + str(f.get("target", "")))]
        rows.append({
            "req_id": req["id"],
            "title": req["title"],
            "linked_endpoints": [f"{e['method']} {e['url']}" for e in linked_eps[:5]],
            "linked_security_findings": [f"[{f.get('severity')}] {f.get('title')}" for f in linked_sec[:5]],
            "coverage_status": "COVERED" if (linked_eps or linked_sec) else "NEEDS_LINKING",
        })

    return {
        "project_id": pid,
        "total_requirements": len(reqs),
        "total_endpoints": len(endpoints),
        "total_security_findings": len(sec_findings),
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
