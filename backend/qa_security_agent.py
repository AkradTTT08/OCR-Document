"""
Spectra QA — 3-Layer QA Security AI Agent Engine
Implements the 6-Category QA Security Testing Model across 3 Layers:
  - Layer 1: Rules & Checklist (`data/qa_security_rules.json`)
  - Layer 2: Specialized QA Security Tools
      1. audit_spec_for_security(spec_text)
      2. run_auth_matrix_test(endpoints, tokens, base_url, logout_check_token)
      3. inspect_zap_traffic(target_url)
      4. generate_security_report(findings)
  - Layer 3: Guardrails (Staging/UAT Allowlist, Rate Limit, Circuit Breaker) & Exit Criteria Quality Gate
"""
import json
import logging
import os
import re
import time
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse

import requests

from security_scanner_engine import (
    SEVERITY_ORDER,
    _compute_score_and_grade,
    _is_blocked_metadata_target,
    _format_findings_to_markdown as _render_markdown_report,
    ZAP_RISK_READ,
    compute_report_verdict,
    finish_scan,
    get_security_scan_history,
    incomplete_reasons,
    scan_kind,
    scan_target_key,
    normalize_security_standards,
    save_security_scan_record,
)
from zap_scanner_engine import (
    AllowlistViolationError,
    ProductionGuardrailError,
    check_target_security_headers_passive,
    convert_zap_alerts_to_findings,
    detect_production_target,
    get_zap_config,
    get_zap_status,
    validate_zap_target_allowlist,
    with_original_host,
    zap_reachable_url,
    _zap_request,
)

logger = logging.getLogger(__name__)

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_RULES_PATH = os.path.join(_REPO_ROOT, "data", "qa_security_rules.json")


# =========================================================================
# LAYER 1: RULES & CHECKLIST LOADER
# =========================================================================

def load_qa_security_rules() -> Dict[str, Any]:
    """Loads Layer 1 QA Security Rules, 6 Categories, Guardrails, and Exit Criteria."""
    try:
        if os.path.isfile(_RULES_PATH):
            with open(_RULES_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
    except Exception as e:
        logger.warning(f"Failed to load qa_security_rules.json: {e}")

    return {
        "version": "1.0.0",
        "framework": "Spectra QA — 6-Category / 3-Layer QA Security Agent",
        "categories": [],
        "rules": {
            "data_exposure": {
                "id": "RULE-01",
                "forbidden_keys": ["password", "password_hash", "secret", "token", "api_key", "citizen_id", "id_card"],
            },
            "access_control": {
                "id": "RULE-02",
                "admin_path_patterns": ["/api/admin", "/admin", "/api/internal"],
                "expected_denied_statuses": [401, 403],
            },
            "verbose_error": {
                "id": "RULE-03",
                "error_signatures": ["Traceback (most recent call last)", "SQLSyntaxError", "psycopg2.errors", "SQLSTATE["],
            },
            "cookie_flags": {
                "id": "RULE-04",
                "required_flags": ["httponly", "secure", "samesite"],
            },
        },
        "guardrails": {
            "staging_only_for_active_matrix": True,
            "max_endpoints_per_run": 15,
            "max_requests_per_run": 45,
            "min_request_interval_sec": 0.15,
            "circuit_breaker_consecutive_errors": 5,
            "request_timeout_sec": 7,
        },
        "exit_criteria": {
            "blocker_keywords": ["idor", "privilege escalation", "role bypass", "exposed secret", "revoked token"],
            "blocker_severities": ["Critical"],
            "warning_severities": ["High", "Medium"],
            "manual_hitl_checklist": [],
        },
    }


# =========================================================================
# LAYER 3: EXIT CRITERIA QUALITY GATE & DEDUPLICATION
# =========================================================================

def deduplicate_findings(findings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Deduplicates findings across ZAP, Auth Matrix, and Spec Audit by (title, target, cwe)."""
    seen = set()
    unique: List[Dict[str, Any]] = []
    for f in findings or []:
        if not isinstance(f, dict):
            continue
        key = (
            str(f.get("title") or "").strip().lower(),
            str(f.get("target") or "").strip().lower(),
            str(f.get("cwe") or "").strip().lower(),
        )
        if key in seen:
            continue
        seen.add(key)
        unique.append(f)
    unique.sort(key=lambda item: SEVERITY_ORDER.get(item.get("severity", "Info"), 99))
    return unique


def evaluate_exit_criteria(
    findings: List[Dict[str, Any]],
    rules_cfg: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Evaluates findings against Layer 3 Exit Criteria (Quality Gate):
      - FAIL_BLOCKER: Any IDOR / Privilege Escalation / Exposed Secret / Critical finding
      - WARNING: Any High/Medium finding (e.g., Missing Security Header, Verbose Error, Cookie Flag)
      - PASS: 0 Blockers & 0 Warnings
    """
    cfg = rules_cfg or load_qa_security_rules()
    ec = cfg.get("exit_criteria") or {}
    blocker_keywords = [k.lower() for k in (ec.get("blocker_keywords") or [])]
    blocker_sevs = {s.lower() for s in (ec.get("blocker_severities") or ["Critical"])}
    warning_sevs = {s.lower() for s in (ec.get("warning_severities") or ["High", "Medium"])}

    blockers: List[Dict[str, Any]] = []
    warnings: List[Dict[str, Any]] = []
    infos: List[Dict[str, Any]] = []

    for f in findings or []:
        if not isinstance(f, dict):
            continue
        sev = str(f.get("severity") or "Info").strip().lower()
        haystack = " ".join([
            str(f.get("title") or ""),
            str(f.get("category") or ""),
            str(f.get("owasp") or ""),
            str(f.get("description") or ""),
        ]).lower()
        # The name of an attack (guessing logins), not a leaked credential
        haystack = re.sub(r"credential[\s-]+stuffing", " ", haystack)

        is_blocker = sev in blocker_sevs or any(kw in haystack for kw in blocker_keywords)
        if is_blocker:
            blockers.append({
                "id": f.get("id"),
                "severity": f.get("severity"),
                "title": f.get("title"),
                "target": f.get("target"),
                "reason": "เข้าเงื่อนไข Blocker (IDOR / Privilege Escalation / Exposed Secret / Critical)",
            })
        elif sev in warning_sevs:
            warnings.append({
                "id": f.get("id"),
                "severity": f.get("severity"),
                "title": f.get("title"),
                "target": f.get("target"),
                "reason": "เข้าเงื่อนไข Warning (ควรแก้ไขก่อน Release)",
            })
        else:
            infos.append({"id": f.get("id"), "title": f.get("title")})

    if blockers:
        gate_status = "FAIL_BLOCKER"
        gate_label = "FAIL (Blocker) — ห้ามขึ้น Production จนกว่าจะแก้ไขรายการ Blocker"
        tone = "critical"
    elif warnings:
        gate_status = "WARNING"
        gate_label = "WARNING — พบประเด็นที่ควรแก้ไขก่อน Release"
        tone = "warning"
    else:
        gate_status = "PASS"
        gate_label = "PASS — ผ่านเกณฑ์ Quality Gate อัตโนมัติ (ดำเนินการ Manual HITL Checklist ปิดท้าย)"
        tone = "pass"

    return {
        "gate_status": gate_status,
        "gate_label": gate_label,
        "tone": tone,
        "blocker_count": len(blockers),
        "warning_count": len(warnings),
        "info_count": len(infos),
        "blockers": blockers,
        "warnings": warnings,
        "manual_hitl_checklist": ec.get("manual_hitl_checklist") or [],
    }


def _scan_json_for_sensitive_keys(obj: Any, forbidden_keys: List[str], prefix: str = "") -> List[str]:
    """Recursively inspects a parsed JSON object for forbidden sensitive field names."""
    hits: List[str] = []
    forbidden_set = {k.lower() for k in forbidden_keys}

    def _walk(node: Any, path: str, depth: int):
        if depth > 6 or len(hits) >= 20:
            return
        if isinstance(node, dict):
            for k, v in node.items():
                k_str = str(k)
                k_low = k_str.lower()
                cur = f"{path}.{k_str}" if path else k_str
                if k_low in forbidden_set and v not in (None, "", False):
                    hits.append(cur)
                _walk(v, cur, depth + 1)
        elif isinstance(node, list):
            for idx, item in enumerate(node[:15]):
                _walk(item, f"{path}[{idx}]", depth + 1)

    _walk(obj, prefix, 0)
    return sorted(set(hits))


# =========================================================================
# LAYER 2 TOOL 1: SHIFT-LEFT SPEC & SRS SECURITY AUDIT
# =========================================================================

def audit_spec_for_security(
    spec_text: str,
    project_id: str = "",
    use_ai: bool = True,
) -> Dict[str, Any]:
    """
    [Layer 2 • Co-pilot Shift-Left]
    Analyzes SRS, user stories, or Swagger/OpenAPI specifications to identify
    security hotspots (IDOR, Parameter Tampering, Role Bypass, File Upload,
    Sensitive Data Exposure) and generates Security Test Cases + Manual HITL Checklist.
    """
    raw_spec = str(spec_text or "").strip()
    if len(raw_spec) < 15:
        raise ValueError("กรุณาวางข้อความ SRS, API Spec หรือ OpenAPI/Swagger อย่างน้อย 15 ตัวอักษร")

    rules_cfg = load_qa_security_rules()
    started = time.time()
    findings: List[Dict[str, Any]] = []
    checklist_cases: List[Dict[str, Any]] = []
    seq = 1

    def _add_spec_finding(
        severity: str,
        category: str,
        owasp: str,
        cwe: str,
        title: str,
        target: str,
        description: str,
        remediation: str,
        evidence: str = "",
        test_case: str = "",
    ):
        nonlocal seq
        fid = f"SPEC-{seq:03d}"
        seq += 1
        findings.append({
            "id": fid,
            "severity": severity,
            "category": category,
            "owasp": owasp,
            "cwe": cwe,
            "title": title,
            "target": target,
            "description": description,
            "evidence": evidence[:260],
            "remediation": remediation,
            "source_engine": "QA Security Agent (Shift-Left)",
        })
        if test_case:
            checklist_cases.append({
                "id": f"TC-SEC-{seq - 1:03d}",
                "category": category,
                "risk": severity,
                "target": target,
                "test_case": test_case,
            })

    # Extract endpoints mentioned in OpenAPI/Swagger or SRS text
    endpoint_matches = re.findall(
        r'(?:(GET|POST|PUT|PATCH|DELETE)\s+)?(/(?:api|v\d+|admin|auth|users|orders|payments|files|upload)[^\s"\'`,)]*)',
        raw_spec,
        flags=re.IGNORECASE,
    )
    seen_eps = set()
    extracted_endpoints: List[Tuple[str, str]] = []
    for method, path in endpoint_matches:
        m = (method or "ANY").upper()
        p = path.strip()
        if (m, p) not in seen_eps:
            seen_eps.add((m, p))
            extracted_endpoints.append((m, p))

    # 1. IDOR Risk: endpoints with {id}, :id, /<id>, user_id, order_id, account_id
    for m, p in extracted_endpoints[:25]:
        if re.search(r'(\{[^}]*id[^}]*\}|:[a-z_]*id\b|<[^>]*id[^>]*>|\b(?:user_id|order_id|account_id|doc_id|project_id)\b)', p, re.I):
            _add_spec_finding(
                severity="High",
                category="Authorization (IDOR / Role Bypass)",
                owasp="A01:2021 Broken Access Control",
                cwe="CWE-639",
                title=f"จุดเสี่ยง IDOR บน Endpoint `{m} {p}`",
                target=f"{m} {p}",
                description="Endpoint รับตัวระบุ Resource ID โดยตรงจาก Path/Query หาก Backend ไม่ตรวจ Ownership ของเจ้าของข้อมูล ผู้ใช้รายอื่นอาจเข้าถึงหรือแก้ไขข้อมูลข้ามบัญชีได้",
                remediation="ตรวจสอบสิทธิ์เจ้าของ Resource (Object-Level Authorization) จาก Token ปัจจุบันทุกครั้งก่อนคืนค่าหรือแก้ไขข้อมูล และคืน HTTP 403 เมื่อไม่มีสิทธิ์",
                evidence=f"Detected object identifier parameter in `{m} {p}`",
                test_case=f"ใช้ Token ของ User B ยิง `{m} {p}` ด้วย ID ของ User A — ต้องได้ HTTP 403 Forbidden และไม่คืนข้อมูลของ User A",
            )

        # 2. Admin / Privilege Escalation Path Risk
        if re.search(r'/(admin|internal|system|billing|roles|permissions|users/all)', p, re.I):
            _add_spec_finding(
                severity="High",
                category="Authorization (IDOR / Role Bypass)",
                owasp="A01:2021 Broken Access Control",
                cwe="CWE-285",
                title=f"จุดเสี่ยง Role Bypass / Privilege Escalation บน `{m} {p}`",
                target=f"{m} {p}",
                description="Endpoint อยู่ในกลุ่มเส้นทางผู้ดูแลระบบหรือจัดการสิทธิ์ หากไม่บังคับตรวจ Role ฝั่งเซิร์ฟเวอร์ ผู้ใช้ทั่วไปอาจเรียกใช้งานได้",
                remediation="บังคับใช้ RBAC Middleware ฝั่ง Backend ให้เฉพาะ Role `admin` เท่านั้น และเพิ่มการทดสอบใน Auth Matrix (Role User/Guest ต้องได้ 403/401)",
                evidence=f"Privileged path pattern matched: `{m} {p}`",
                test_case=f"ยิง `{m} {p}` ด้วย Token ของ User ทั่วไป และ Guest (ไม่มี Token) — ต้องถูกปฏิเสธด้วย 403/401 ทั้งหมด",
            )

        # 3. File Upload Risk
        if re.search(r'/(upload|file|attachment|import|avatar|media)', p, re.I):
            _add_spec_finding(
                severity="Medium",
                category="Input & File Upload",
                owasp="A03:2021 Injection",
                cwe="CWE-434",
                title=f"จุดเสี่ยงการอัปโหลดไฟล์บน `{m} {p}`",
                target=f"{m} {p}",
                description="Endpoint รองรับการอัปโหลดไฟล์ หากไม่ตรวจ Magic Bytes, นามสกุลไฟล์ที่อนุญาต (Allowlist) และขนาดไฟล์ อาจเสี่ยงต่อการอัปโหลดไฟล์อันตรายหรือ Path Traversal",
                remediation="ตรวจสอบ Content-Type + Magic Bytes ฝั่งเซิร์ฟเวอร์, จำกัดขนาดไฟล์, เปลี่ยนชื่อไฟล์เป็น UUID และเก็บนอก Web Root",
                evidence=f"Upload endpoint detected: `{m} {p}`",
                test_case=f"ทดสอบอัปโหลดไฟล์นามสกุลต้องห้าม (.html/.svg/.php/.exe), ไฟล์ขนาดเกินกำหนด และชื่อไฟล์ `../../evil.txt` ไปที่ `{m} {p}` — Backend ต้องปฏิเสธด้วย HTTP 400/415",
            )

    # 4. Business Logic & Parameter Tampering Keywords across Spec
    if re.search(r'\b(price|amount|total|discount|coupon|voucher|qty|quantity|balance|credit|wallet)\b', raw_spec, re.I):
        _add_spec_finding(
            severity="High",
            category="Business Logic Flaws",
            owasp="A04:2021 Insecure Design",
            cwe="CWE-840",
            title="จุดเสี่ยง Parameter Tampering & Race Condition (ราคา/ส่วนลด/ยอดเงิน)",
            target="Business Logic / Transaction Flow",
            description="เอกสาร Spec มีฟิลด์เกี่ยวกับราคา จำนวนสินค้า ส่วนลด คูปอง หรือยอดเครดิต หาก Backend เชื่อค่าที่ส่งมาจาก Client หรือไม่มี Transaction Lock อาจเกิดการแก้ราคาติดลบหรือใช้คูปองซ้ำได้",
            remediation="คำนวณราคาและส่วนลดจากฐานข้อมูลฝั่ง Backend เท่านั้น, ปฏิเสธค่าติดลบ/ศูนย์ และใช้ Database Transaction Lock / Idempotency Key ป้องกัน Race Condition",
            evidence="Detected financial/quantity parameters in spec (price/amount/discount/coupon/qty/credit)",
            test_case="1) ส่งค่า `price: -100` หรือ `qty: 0` ใน Request Body 2) ยิง Request ใช้คูปอง/ตัดยอดพร้อมกัน 5 ครั้ง (Concurrency) — ระบบต้องปฏิเสธและไม่ตัดซ้ำ",
        )

    # 5. Sensitive Data Exposure in Spec Schema
    if re.search(r'\b(password|password_hash|secret|citizen_id|id_card|credit_card|cvv|private_key)\b', raw_spec, re.I):
        _add_spec_finding(
            severity="Medium",
            category="API & Data Exposure",
            owasp="A02:2021 Cryptographic Failures",
            cwe="CWE-200",
            title="พบฟิลด์ข้อมูลอ่อนไหว (PII / Secret) ในเอกสาร Spec — ต้องตรวจ Response Masking",
            target="API Response Schema",
            description="เอกสาร Spec ระบุฟิลด์ข้อมูลอ่อนไหว เช่น password, citizen_id หรือ secret หาก Response DTO ไม่กรองฟิลด์ออกจะเกิด Excessive Data Exposure",
            remediation="ใช้ Response Schema / Serializer แบบ Allowlist คืนเฉพาะฟิลด์ที่จำเป็น ห้ามส่ง password/secret/citizen_id เต็มใน API Response",
            evidence="Sensitive field keywords detected in spec text",
            test_case="ตรวจสอบ JSON Response ของทุก Endpoint ที่เกี่ยวข้องว่าไม่มีฟิลด์ `password`, `secret`, `citizen_id` หลุดออกมา",
        )

    # 6. Auth / Session / Logout Flow check
    if re.search(r'\b(login|logout|token|jwt|session|refresh|otp|password\s*reset)\b', raw_spec, re.I):
        _add_spec_finding(
            severity="Medium",
            category="Auth & Session",
            owasp="A07:2021 Identification and Authentication Failures",
            cwe="CWE-613",
            title="จุดตรวจสอบความปลอดภัย Session, Token Revocation & Rate Limiting",
            target="Authentication & Session Flow",
            description="Spec มีระบบยืนยันตัวตน/Token/OTP จำเป็นต้องตรวจสอบว่า Token เก่าหลัง Logout ใช้งานต่อไม่ได้, Cookie มี HttpOnly/Secure/SameSite และมี Rate Limit ป้องกัน Brute-Force",
            remediation="ใช้ Token Blacklist/Rotation เมื่อ Logout, ตั้ง Cookie Flag ครบถ้วน และจำกัดจำนวนครั้งการลองรหัสผ่าน/OTP",
            evidence="Authentication/session flow keywords detected in spec",
            test_case="1) Logout แล้วนำ Token เดิมมายิง API ต้องได้ 401 2) ตรวจ Set-Cookie header ต้องมี HttpOnly, Secure, SameSite",
        )

    # Optional Gemini Shift-Left Co-pilot enrichment for tailored Thai security test cases
    ai_copilot_summary = None
    if use_ai:
        try:
            from ocr_engine import get_all_api_keys, _get_gemini_client
            from google.genai import types

            keys = get_all_api_keys()
            if keys:
                client = _get_gemini_client(0)
                model_name = os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite")
                prompt = (
                    "คุณคือ QA Security Shift-Left Co-pilot อ่าน SRS/API Spec ต่อไปนี้แล้วสรุป:\n"
                    "1. จุดเสี่ยง Business Logic & Authorization ที่สำคัญที่สุด 3-5 ข้อ\n"
                    "2. Security Test Cases แบบสั้นกระชับ (ภาษาไทย) ที่ทีม QA ควรเพิ่มใน Test Suite\n"
                    "3. รายการ Manual Checklist ที่ QA คนจริงต้องตรวจเองก่อนขึ้น Production\n\n"
                    f"Spec:\n{raw_spec[:12000]}"
                )
                resp = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(temperature=0.15),
                )
                if resp and resp.text:
                    ai_copilot_summary = resp.text.strip()
        except Exception as e:
            logger.info(f"Optional Shift-Left AI summary skipped: {e}")

    findings = deduplicate_findings(findings)
    standard_display = "OWASP Top 10 (2021) + QA 6-Category Security"
    score, grade, counts = _compute_score_and_grade(findings, standard_display)
    exit_criteria = evaluate_exit_criteria(findings, rules_cfg)
    duration_sec = round(time.time() - started, 2)

    report_md = _render_markdown_report(
        target_label="Shift-Left Spec / SRS Security Audit",
        scan_mode_label="QA Security AI Agent — Shift-Left Co-pilot",
        standard=standard_display,
        score=score,
        grade=grade,
        counts=counts,
        findings=findings,
        ai_summary=ai_copilot_summary,
    )

    unchecked = [] if findings or extracted_endpoints else [
        "ไม่พบ API Endpoint หรือหัวข้อความปลอดภัยในเอกสาร จึงยังไม่มีอะไรให้ตรวจ"]
    return finish_scan({
        "scan_mode": "ai_agent",
        "agent_tool": "audit_spec_for_security",
        "target": "Shift-Left Spec / SRS Audit",
        "standard": standard_display,
        "standards": normalize_security_standards("OWASP Top 10 (2021)")[0],
        "security_score": score,
        "grade": grade,
        "vulnerabilities_found": len(findings),
        "severity_counts": counts,
        "verdict": compute_report_verdict(score, counts),
        "exit_criteria": exit_criteria,
        "findings": findings,
        "spec_audit": {
            "endpoints_detected": [f"{m} {p}" for m, p in extracted_endpoints[:25]],
            "security_test_cases": checklist_cases,
            "manual_hitl_checklist": exit_criteria["manual_hitl_checklist"],
        },
        "ai_summary": ai_copilot_summary,
        "report_markdown": report_md,
        "scan_meta": {
            "duration_sec": duration_sec,
            "engine": "qa_security_agent_spec_audit",
            "pages_scanned": len(extracted_endpoints) or 1,
            "timestamp": datetime.now().isoformat(),
        },
    }, unchecked)


# =========================================================================
# LAYER 2 TOOL 2: SEMI-AUTO ACCESS CONTROL MATRIX (AUTH MATRIX TEST)
# =========================================================================

def _build_auth_header_for_token(token_value: str) -> Dict[str, str]:
    tok = str(token_value or "").strip()
    if not tok:
        return {}
    if tok.lower().startswith(("bearer ", "basic ", "token ")):
        return {"Authorization": tok}
    if "=" in tok and (";" in tok or tok.lower().startswith("session")):
        return {"Cookie": tok}
    return {"Authorization": f"Bearer {tok}"}


def run_auth_matrix_test(
    endpoints: List[Dict[str, Any]],
    tokens: Dict[str, str],
    base_url: str = "",
    logout_check_token: str = "",
    project_id: str = "",
    source: str = "ui",
) -> Dict[str, Any]:
    """
    [Layer 2 • Semi-Auto Authorization & Session Matrix]
    Tests endpoints across multiple test-account roles (e.g., admin, user_a, user_b, guest)
    to verify Access Control (Rule 2: 401/403), Data Exposure (Rule 1), Verbose Errors (Rule 3),
    and optional revoked/post-logout token rejection (Rule 4).

    Layer 3 Guardrails strictly enforced:
      - Staging/UAT Allowlist only (Production domains are blocked!)
      - Rate limit & Max requests per run
      - Consecutive error Circuit Breaker
    """
    rules_cfg = load_qa_security_rules()
    guardrails = rules_cfg.get("guardrails") or {}
    max_endpoints = int(guardrails.get("max_endpoints_per_run", 15))
    max_requests = int(guardrails.get("max_requests_per_run", 45))
    min_interval = float(guardrails.get("min_request_interval_sec", 0.15))
    cb_limit = int(guardrails.get("circuit_breaker_consecutive_errors", 5))
    timeout_sec = int(guardrails.get("request_timeout_sec", 7))

    if not isinstance(endpoints, list) or len(endpoints) == 0:
        raise ValueError("กรุณาระบุรายการ Endpoints อย่างน้อย 1 รายการสำหรับทดสอบ Auth Matrix")
    if not isinstance(tokens, dict) or len(tokens) == 0:
        raise ValueError("กรุณาระบุ Role & Token อย่างน้อย 1 บทบาท (เช่น admin, user_a, guest)")

    norm_base = str(base_url or "").strip().rstrip("/")
    # Validate target allowlist & block Production targets strictly (Staging/UAT only!)
    sample_url = norm_base
    if not sample_url:
        first_path = str((endpoints[0] or {}).get("path") or (endpoints[0] or {}).get("url") or "").strip()
        sample_url = first_path
    if not sample_url.startswith(("http://", "https://")):
        raise ValueError("กรุณาระบุ Base URL ที่ขึ้นต้นด้วย http:// หรือ https:// (เฉพาะ Staging/UAT/Localhost)")

    allow_info = validate_zap_target_allowlist(sample_url, source=source)
    prod_check = detect_production_target(sample_url)
    if prod_check.get("is_likely_production") and guardrails.get("staging_only_for_active_matrix", True):
        raise ProductionGuardrailError(
            "Layer 3 Guardrail: ไม่อนุญาตให้รัน Auth Matrix Test กับโดเมน Production — กรุณาใช้ Staging/UAT หรือ Localhost เท่านั้น",
            assessment=prod_check,
        )

    started = time.time()
    forbidden_keys = (rules_cfg.get("rules") or {}).get("data_exposure", {}).get("forbidden_keys") or []
    admin_patterns = (rules_cfg.get("rules") or {}).get("access_control", {}).get("admin_path_patterns") or ["/api/admin", "/admin"]
    denied_statuses = set((rules_cfg.get("rules") or {}).get("access_control", {}).get("expected_denied_statuses") or [401, 403])
    error_sigs = (rules_cfg.get("rules") or {}).get("verbose_error", {}).get("error_signatures") or []

    session = requests.Session()
    session.headers.update({"User-Agent": "SpectraQA-SecurityAgent/1.0 (Staging-AuthMatrix)"})

    matrix_rows: List[Dict[str, Any]] = []
    findings: List[Dict[str, Any]] = []
    seq = 1
    req_count = 0
    consecutive_errors = 0
    circuit_tripped = False
    no_answer = unclear = 0  # cells that prove nothing about the permission

    def _add_finding(severity: str, category: str, owasp: str, cwe: str, title: str, target: str, desc: str, rem: str, ev: str):
        nonlocal seq
        findings.append({
            "id": f"AUTH-{seq:03d}",
            "severity": severity,
            "category": category,
            "owasp": owasp,
            "cwe": cwe,
            "title": title,
            "target": target,
            "description": desc,
            "evidence": ev[:260],
            "remediation": rem,
            "source_engine": "QA Security Agent (Auth Matrix)",
        })
        seq += 1

    roles_list = list(tokens.items())
    if logout_check_token and str(logout_check_token).strip():
        roles_list.append(("revoked_logout_token", str(logout_check_token).strip()))

    for ep in endpoints[:max_endpoints]:
        if circuit_tripped or req_count >= max_requests:
            break
        if not isinstance(ep, dict):
            continue
        method = str(ep.get("method") or "GET").strip().upper()
        if method not in ("GET", "HEAD", "OPTIONS", "POST", "PUT", "PATCH", "DELETE"):
            method = "GET"
        raw_path = str(ep.get("path") or ep.get("url") or "").strip()
        if not raw_path:
            continue
        full_url = raw_path if raw_path.startswith(("http://", "https://")) else urljoin(norm_base + "/", raw_path.lstrip("/"))
        if _is_blocked_metadata_target(full_url):
            continue

        allowed_roles_raw = ep.get("allowed_roles")
        if isinstance(allowed_roles_raw, list) and allowed_roles_raw:
            allowed_roles = {str(r).strip().lower() for r in allowed_roles_raw}
        else:
            is_admin_path = any(pat.lower() in raw_path.lower() for pat in admin_patterns)
            allowed_roles = {"admin"} if is_admin_path else {"admin", "user", "user_a"}

        role_results: Dict[str, Any] = {}
        for role_name, tok_val in roles_list:
            if req_count >= max_requests:
                break
            if consecutive_errors >= cb_limit:
                circuit_tripped = True
                break

            role_key = str(role_name).strip().lower()
            headers = _build_auth_header_for_token(tok_val)
            if req_count > 0:
                time.sleep(min_interval)
            req_count += 1

            t0 = time.time()
            try:
                res = session.request(
                    method=method,
                    url=full_url,
                    headers=headers,
                    timeout=timeout_sec,
                    verify=False,
                    allow_redirects=False,
                )
                latency_ms = int((time.time() - t0) * 1000)
                status = res.status_code
                consecutive_errors = 0 if status < 500 else consecutive_errors + 1

                should_allow = role_key in allowed_roles and role_key != "revoked_logout_token"
                if should_allow:
                    verdict = "PASS" if status < 400 else "WARN"
                else:
                    verdict = "PASS" if status in denied_statuses else "FAIL"

                # 401/403 for a role that may enter: its token may not work. 404/5xx, or a refusal that is not
                # 401/403: the endpoint did not decide on the permission.
                if status >= 500 or status == 404 or (status >= 400 and should_allow == (status in denied_statuses)):
                    unclear += 1

                role_results[role_name] = {
                    "status_code": status,
                    "latency_ms": latency_ms,
                    "expected": "ALLOW (<400)" if should_allow else "DENY (401/403)",
                    "verdict": verdict,
                }

                # RULE-02: Unauthorized role bypass / IDOR / Revoked token still valid
                if not should_allow and status < 400:
                    if role_key == "revoked_logout_token":
                        _add_finding(
                            severity="Critical",
                            category="Auth & Session",
                            owasp="A07:2021 Identification and Authentication Failures",
                            cwe="CWE-613",
                            title=f"Revoked Token หลัง Logout ยังเข้าถึง `{method} {raw_path}` ได้ (HTTP {status})",
                            target=f"{method} {full_url}",
                            desc="Token ที่ถูก Logout / เพิกถอนแล้วยังสามารถเรียกใช้งาน Endpoint ได้สำเร็จ (Session Still Valid)",
                            rem="เพิ่มการเพิกถอน Token (Token Blacklist / Session Store Invalidation) ฝั่งเซิร์ฟเวอร์ทันทีเมื่อผู้ใช้ Logout",
                            ev=f"Role: revoked_logout_token | HTTP {status} | Expected: 401/403",
                        )
                    else:
                        _add_finding(
                            severity="Critical",
                            category="Authorization (IDOR / Role Bypass)",
                            owasp="A01:2021 Broken Access Control",
                            cwe="CWE-639",
                            title=f"Role Bypass / IDOR: Role `{role_name}` เข้าถึง `{method} {raw_path}` ได้ (HTTP {status})",
                            target=f"{method} {full_url}",
                            desc=f"สิทธิ์ `{role_name}` ไม่ได้รับอนุญาตสำหรับ Endpoint นี้ (Allowed: {', '.join(sorted(allowed_roles))}) แต่เซิร์ฟเวอร์ตอบกลับ HTTP {status} แทน 401/403",
                            rem="บังคับตรวจสอบ Role-Based Access Control (RBAC) และ Object Ownership ฝั่ง Backend ก่อนประมวลผล และส่งกลับ HTTP 403 Forbidden",
                            ev=f"Role: {role_name} | HTTP {status} | Expected: 401/403 | Allowed Roles: {sorted(allowed_roles)}",
                        )

                # RULE-01: Sensitive keys exposed in JSON response
                ctype = (res.headers.get("Content-Type") or "").lower()
                if "json" in ctype and status < 400:
                    try:
                        parsed_json = res.json()
                        leaked = _scan_json_for_sensitive_keys(parsed_json, forbidden_keys)
                        if leaked:
                            _add_finding(
                                severity="High",
                                category="API & Data Exposure",
                                owasp="A02:2021 Cryptographic Failures",
                                cwe="CWE-200",
                                title=f"พบฟิลด์ข้อมูลอ่อนไหวหลุดใน JSON Response ของ `{method} {raw_path}` (Role: {role_name})",
                                target=f"{method} {full_url}",
                                desc=f"ตรวจพบคีย์ต้องห้ามตาม Rule 1: {', '.join(leaked[:8])}",
                                rem="ตัดฟิลด์ข้อมูลอ่อนไหวออกจาก Response Serializer / DTO ก่อนส่งกลับ Client",
                                ev=f"Leaked JSON keys: {', '.join(leaked[:10])}",
                            )
                    except Exception:
                        pass

                # RULE-03: Verbose Error / Stack Trace on 4xx/5xx
                body_txt = (res.text or "")[:4000]
                if status >= 400 and any(sig in body_txt for sig in error_sigs):
                    _add_finding(
                        severity="Medium",
                        category="Error Handling & Config",
                        owasp="A05:2021 Security Misconfiguration",
                        cwe="CWE-209",
                        title=f"Verbose Error / Stack Trace หลุดใน `{method} {raw_path}` (HTTP {status})",
                        target=f"{method} {full_url}",
                        desc="Response แสดง Stack Trace, SQL Error หรือเส้นทางไฟล์บนเซิร์ฟเวอร์ ซึ่งละเมิด Rule 3",
                        rem="จับ Exception ที่ Backend แล้วคืนเฉพาะข้อความ Error ทั่วไป โดยเก็บรายละเอียดไว้ใน Server Log เท่านั้น",
                        ev=body_txt[:220],
                    )
            except Exception as req_err:
                consecutive_errors += 1
                no_answer += 1
                role_results[role_name] = {
                    "status_code": 0,
                    "latency_ms": int((time.time() - t0) * 1000),
                    "expected": "DENY" if role_key not in allowed_roles else "ALLOW",
                    "verdict": "ERROR",
                    "error": str(req_err)[:120],
                }

        matrix_rows.append({
            "method": method,
            "path": raw_path,
            "url": full_url,
            "allowed_roles": sorted(allowed_roles),
            "results": role_results,
        })

    findings = deduplicate_findings(findings)
    standard_display = "OWASP Top 10 (2021) + Access Control Matrix"
    score, grade, counts = _compute_score_and_grade(findings, standard_display)
    exit_criteria = evaluate_exit_criteria(findings, rules_cfg)
    duration_sec = round(time.time() - started, 2)

    report_md = _render_markdown_report(
        target_label=norm_base or sample_url,
        scan_mode_label="QA Security AI Agent — Auth Matrix Test",
        standard=standard_display,
        score=score,
        grade=grade,
        counts=counts,
        findings=findings,
    )

    planned = len(endpoints) * len(roles_list)
    unchecked = []
    if not any(str(t or "").strip() for t in tokens.values()):
        unchecked.append("ไม่ได้ใส่ Token ของผู้ใช้ จึงทดสอบได้เฉพาะคนที่ไม่ได้ล็อกอิน ยังไม่รู้ว่าผู้ใช้ทั่วไปเข้าส่วนของ Admin ได้หรือไม่")
    if no_answer:
        unchecked.append(f"เชื่อมต่อเซิร์ฟเวอร์ไม่ได้ {no_answer} จาก {planned} ครั้งที่ต้องทดสอบ")
    if unclear:
        unchecked.append(f"ยืนยันสิทธิ์ไม่ได้ {unclear} จาก {planned} ครั้ง เพราะ API ตอบ 404, 5xx หรือสิทธิ์ที่ควรเข้าได้ถูกปฏิเสธ")
    if planned > req_count:
        unchecked.append(f"ทดสอบได้ {req_count} จาก {planned} ครั้ง"
                         + (" ระบบหยุดเองเพราะเซิร์ฟเวอร์ผิดพลาดติดกัน" if circuit_tripped else ""))
    return finish_scan({
        "scan_mode": "ai_agent",
        "agent_tool": "run_auth_matrix_test",
        "target": norm_base or sample_url,
        "standard": standard_display,
        "standards": normalize_security_standards("OWASP Top 10 (2021)")[0],
        "security_score": score,
        "grade": grade,
        "vulnerabilities_found": len(findings),
        "severity_counts": counts,
        "verdict": compute_report_verdict(score, counts),
        "exit_criteria": exit_criteria,
        "findings": findings,
        "auth_matrix": {
            "roles": [r for r, _ in roles_list],
            "rows": matrix_rows,
            "requests_executed": req_count,
            "max_requests": max_requests,
            "circuit_breaker_tripped": circuit_tripped,
            "allowlist_rule": allow_info.get("matched_rule"),
        },
        "report_markdown": report_md,
        "scan_meta": {
            "duration_sec": duration_sec,
            "engine": "qa_security_agent_auth_matrix",
            "pages_scanned": len(matrix_rows),
            "timestamp": datetime.now().isoformat(),
        },
    }, unchecked)


# =========================================================================
# LAYER 2 TOOL 3: AUTO-AUDIT OWASP ZAP TRAFFIC & PASSIVE INSPECTOR
# =========================================================================

def inspect_zap_traffic(
    target_url: str,
    project_id: str = "",
    source: str = "ui",
) -> Dict[str, Any]:
    """
    [Layer 2 • Auto-Audit ZAP Traffic Inspector]
    Pulls passive alerts and captured HTTP traffic from the local OWASP ZAP container
    (e.g., collected during Playwright/Cypress E2E tests proxied via ZAP) and audits:
      - Excessive Data Exposure in JSON responses (Rule 1)
      - Cookie Flags: HttpOnly, Secure, SameSite (Rule 4)
      - Verbose 4xx/5xx Errors & Stack Traces (Rule 3)
      - Security Headers (Passive fallback if ZAP is offline)
    """
    url = str(target_url or "").strip()
    if not url.startswith(("http://", "https://")):
        raise ValueError("กรุณาระบุ target_url ที่ขึ้นต้นด้วย http:// หรือ https://")

    allow_info = validate_zap_target_allowlist(url, source=source)
    rules_cfg = load_qa_security_rules()
    forbidden_keys = (rules_cfg.get("rules") or {}).get("data_exposure", {}).get("forbidden_keys") or []
    error_sigs = (rules_cfg.get("rules") or {}).get("verbose_error", {}).get("error_signatures") or []

    started = time.time()
    findings: List[Dict[str, Any]] = []
    zap_status = get_zap_status()
    engine_used = "zap_passive_traffic"
    messages_inspected = 0
    unchecked: List[str] = []
    site_answered = False

    if zap_status.get("online"):
        zap_url = zap_reachable_url(url)
        # ZAP checks a page a moment after it was opened: alerts read too early would look like a clean site
        try:
            deadline = time.time() + 20
            while left := int(_zap_request("/JSON/pscan/view/recordsToScan/", timeout=8).get("recordsToScan") or 0):
                if time.time() > deadline:
                    unchecked.append(f"ZAP ยังวิเคราะห์ Traffic ไม่เสร็จ เหลือ {left} รายการ กรุณาสแกนอีกครั้ง")
                    break
                time.sleep(0.5)
        except Exception as e:
            logger.warning(f"ZAP passive queue warning: {e}")
            unchecked.append("ไม่รู้ว่า ZAP วิเคราะห์ Traffic เสร็จหรือยัง")
        # 1. Fetch passive alerts from ZAP for this target
        try:
            alerts_res = _zap_request("/JSON/alert/view/alerts/", {"baseurl": zap_url, "start": 0, "count": 120}, timeout=12)
            raw_alerts = alerts_res.get("alerts") if isinstance(alerts_res, dict) else []
            raw_alerts = with_original_host(raw_alerts, zap_url, url)
            if isinstance(raw_alerts, list) and raw_alerts:
                findings.extend(convert_zap_alerts_to_findings(raw_alerts, url))
        except Exception as e:
            logger.warning(f"ZAP alerts fetch warning: {e}")
            unchecked.append("อ่าน Alert จาก ZAP ไม่สำเร็จ")

        # 2. Fetch recent captured HTTP messages from ZAP history for Rule 1/3/4 deep audit
        try:
            msgs_res = _zap_request("/JSON/core/view/messages/", {"baseurl": zap_url, "start": 0, "count": 30}, timeout=12)
            msgs = msgs_res.get("messages") if isinstance(msgs_res, dict) else []
            msgs = with_original_host(msgs, zap_url, url)
            seq = 1
            for msg in msgs if isinstance(msgs, list) else []:
                messages_inspected += 1
                resp_hdr = str(msg.get("responseHeader") or "")
                site_answered = site_answered or bool(re.match(r"HTTP/\S+\s+[23]\d\d", resp_hdr))
                resp_body = str(msg.get("responseBody") or "")
                req_hdr = str(msg.get("requestHeader") or "")
                req_line = req_hdr.splitlines()[0] if req_hdr else url

                # Rule 4: Set-Cookie flag check
                for line in resp_hdr.splitlines():
                    if line.lower().startswith("set-cookie:"):
                        low = line.lower()
                        missing_flags = [f for f in ("httponly", "secure", "samesite") if f not in low]
                        if missing_flags:
                            findings.append({
                                "id": f"ZAP-TRF-{seq:03d}",
                                "severity": "Medium",
                                "category": "Auth & Session",
                                "owasp": "A07:2021 Identification and Authentication Failures",
                                "cwe": "CWE-614",
                                "title": f"Cookie ขาด Security Flag ({', '.join(missing_flags)})",
                                "target": req_line[:140],
                                "description": f"ตรวจพบ Set-Cookie จาก ZAP Traffic ที่ขาดคุณสมบัติความปลอดภัย: {', '.join(missing_flags)}",
                                "evidence": line[:200],
                                "remediation": "ตั้งค่า Cookie ให้มี HttpOnly, Secure และ SameSite=Lax/Strict เพื่อป้องกันการขโมย Session",
                                "source_engine": "QA Security Agent (ZAP Traffic)",
                            })
                            seq += 1

                # Rule 1: Excessive Data Exposure in JSON traffic
                if resp_body.strip().startswith(("{", "[")):
                    try:
                        parsed = json.loads(resp_body)
                        leaked = _scan_json_for_sensitive_keys(parsed, forbidden_keys)
                        if leaked:
                            findings.append({
                                "id": f"ZAP-TRF-{seq:03d}",
                                "severity": "High",
                                "category": "API & Data Exposure",
                                "owasp": "A02:2021 Cryptographic Failures",
                                "cwe": "CWE-200",
                                "title": f"Excessive Data Exposure ใน ZAP Traffic ({', '.join(leaked[:4])})",
                                "target": req_line[:140],
                                "description": f"ตรวจพบฟิลด์ข้อมูลอ่อนไหวใน JSON Response ที่ดักได้จาก ZAP: {', '.join(leaked[:8])}",
                                "evidence": f"Sensitive keys: {', '.join(leaked[:10])}",
                                "remediation": "กรองฟิลด์อ่อนไหวออกจาก API Response DTO ก่อนส่งกลับไปยัง Client",
                                "source_engine": "QA Security Agent (ZAP Traffic)",
                            })
                            seq += 1
                    except Exception:
                        pass

                # Rule 3: Verbose error in traffic
                if any(sig in resp_body for sig in error_sigs):
                    findings.append({
                        "id": f"ZAP-TRF-{seq:03d}",
                        "severity": "Medium",
                        "category": "Error Handling & Config",
                        "owasp": "A05:2021 Security Misconfiguration",
                        "cwe": "CWE-209",
                        "title": "ตรวจพบ Stack Trace / SQL Error ใน ZAP Traffic",
                        "target": req_line[:140],
                        "description": "Response ที่บันทึกโดย ZAP มีข้อความ Error ภายในเซิร์ฟเวอร์หลุดออกมา",
                        "evidence": resp_body[:220],
                        "remediation": "ปิด Debug Mode และส่งกลับข้อความ Error มาตรฐานแทน Stack Trace",
                        "source_engine": "QA Security Agent (ZAP Traffic)",
                    })
                    seq += 1
        except Exception as e:
            logger.warning(f"ZAP messages inspection warning: {e}")
            unchecked.append("อ่าน Traffic จาก ZAP ไม่สำเร็จ")
        else:
            if not messages_inspected:
                unchecked.append("ZAP ยังไม่มี Traffic ของเว็บนี้ กรุณาเปิดเว็บผ่าน ZAP Proxy ก่อน")
            elif not site_answered:
                unchecked.append("Traffic ที่ ZAP เก็บไว้ไม่มีหน้าที่เปิดสำเร็จ")
    else:
        # Graceful passive fallback when ZAP container is offline
        engine_used = "passive_http_fallback"
        passive = check_target_security_headers_passive(url)
        messages_inspected = 1
        unchecked.append("ZAP ออฟไลน์ จึงตรวจได้เฉพาะ HTTP Header ยังไม่ได้ตรวจ Cookie, ข้อมูลใน JSON และข้อความ Error")
        if int(passive.get("status_code") or 0) >= 400:
            unchecked.append(f"เว็บตอบ HTTP {passive.get('status_code')}")
        for idx, mf in enumerate(passive.get("missing_recommended_headers") or passive.get("missing_headers") or [], start=1):
            findings.append({
                "id": f"HDR-{idx:03d}",
                "severity": "Medium",
                "category": "Error Handling & Config",
                "owasp": "A05:2021 Security Misconfiguration",
                "cwe": "CWE-693",
                "title": f"ขาด HTTP Security Header: {mf}",
                "target": url,
                "description": f"ตรวจสอบแบบ Passive (ZAP Offline Fallback) พบว่า Response ขาด Header `{mf}`",
                "evidence": f"Missing header: {mf} (HTTP {passive.get('status_code')})",
                "remediation": f"ตั้งค่า Web Server / Reverse Proxy ให้ส่ง Header `{mf}` ในทุก Response",
                "source_engine": "QA Security Agent (Passive Fallback)",
            })

    findings = deduplicate_findings(findings)
    standard_display = "OWASP Top 10 (2021) + ZAP Traffic Audit"
    score, grade, counts = _compute_score_and_grade(findings, standard_display)
    exit_criteria = evaluate_exit_criteria(findings, rules_cfg)
    duration_sec = round(time.time() - started, 2)

    report_md = _render_markdown_report(
        target_label=url,
        scan_mode_label="QA Security AI Agent — ZAP Traffic Inspector",
        standard=standard_display,
        score=score,
        grade=grade,
        counts=counts,
        findings=findings,
    )

    return finish_scan({
        "scan_mode": "ai_agent",
        "agent_tool": "inspect_zap_traffic",
        "target": url,
        "standard": standard_display,
        "standards": normalize_security_standards("OWASP Top 10 (2021)")[0],
        "security_score": score,
        "grade": grade,
        "vulnerabilities_found": len(findings),
        "severity_counts": counts,
        "verdict": compute_report_verdict(score, counts),
        "exit_criteria": exit_criteria,
        "findings": findings,
        "zap_traffic_meta": {
            "zap_online": bool(zap_status.get("online")),
            "engine": engine_used,
            "messages_inspected": messages_inspected,
            "allowlist_rule": allow_info.get("matched_rule"),
        },
        "report_markdown": report_md,
        "scan_meta": {
            "duration_sec": duration_sec,
            "engine": engine_used,
            "pages_scanned": messages_inspected,
            ZAP_RISK_READ: True,
            "timestamp": datetime.now().isoformat(),
        },
    }, unchecked)


# =========================================================================
# LAYER 2 TOOL 4: UNIFIED REPORT & EXIT CRITERIA QUALITY GATE GENERATOR
# =========================================================================

def generate_security_report(
    findings: List[Dict[str, Any]],
    target_label: str = "Spectra QA Unified Security Audit",
    include_manual_checklist: bool = True,
    unchecked: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    [Layer 2 • Audit & HITL Quality Gate Report]
    Deduplicates findings across ZAP + Auth Matrix + Spec Audit, maps to OWASP Top 10,
    evaluates Layer 3 Exit Criteria (FAIL Blocker / WARNING / PASS), and produces
    Markdown + JSON + SARIF 2.1.0 + Manual HITL Business Logic Checklist.
    unchecked: why the scan that gave these findings is incomplete, if it is.
    """
    from devsecops_starter_stack import convert_findings_to_sarif

    rules_cfg = load_qa_security_rules()
    deduped = deduplicate_findings(findings or [])
    standard_display = "OWASP Top 10 (2021) + Spectra QA Quality Gate"
    score, grade, counts = _compute_score_and_grade(deduped, standard_display)
    exit_criteria = evaluate_exit_criteria(deduped, rules_cfg)

    owasp_breakdown: Dict[str, int] = {}
    for f in deduped:
        ow = str(f.get("owasp") or "Other")
        owasp_breakdown[ow] = owasp_breakdown.get(ow, 0) + 1

    checklist_md = ""
    if include_manual_checklist and exit_criteria.get("manual_hitl_checklist"):
        lines = ["\n## Manual HITL Checklist (สำหรับ QA ตรวจสอบก่อนขึ้น Production)"]
        for item in exit_criteria["manual_hitl_checklist"]:
            lines.append(f"- [ ] **[{item.get('category')}]** {item.get('title')}")
        checklist_md = "\n".join(lines)

    report_md = _render_markdown_report(
        target_label=target_label,
        scan_mode_label=f"QA Security AI Agent — Quality Gate ({exit_criteria['gate_status']})",
        standard=standard_display,
        score=score,
        grade=grade,
        counts=counts,
        findings=deduped,
    ) + checklist_md

    sarif_doc = convert_findings_to_sarif(
        {"target": target_label, "findings": deduped, "scan_meta": {"incomplete_reasons": unchecked or []}})

    return finish_scan({
        "scan_mode": "ai_agent",
        "agent_tool": "generate_security_report",
        "target": target_label,
        "standard": standard_display,
        "security_score": score,
        "grade": grade,
        "vulnerabilities_found": len(deduped),
        "severity_counts": counts,
        "verdict": compute_report_verdict(score, counts),
        "exit_criteria": exit_criteria,
        "owasp_breakdown": owasp_breakdown,
        "findings": deduped,
        "report_markdown": report_md,
        "sarif": sarif_doc,
        "scan_meta": {
            "duration_sec": 0.01,
            "engine": "qa_security_agent_quality_gate",
            "pages_scanned": len(deduped),
            "timestamp": datetime.now().isoformat(),
        },
    }, unchecked)


def persist_agent_scan_if_scoped(project_id: str, result: Dict[str, Any]) -> Dict[str, Any]:
    """Saves an AI Agent scan into qa_security_scans when project_id is provided."""
    if not project_id or not isinstance(result, dict):
        return result
    try:
        scan_id = save_security_scan_record(
            project_id=project_id,
            scan_mode=str(result.get("scan_mode") or "ai_agent"),
            target_label=str(result.get("target") or "QA Security Agent"),
            standard=str(result.get("standard") or "OWASP Top 10 (2021)"),
            result_payload=result,
        )
        if scan_id:
            result["scan_id"] = scan_id
    except Exception as e:
        logger.info(f"Skipping AI agent scan history save: {e}")
    return result


# =========================================================================
# PHASE 2: SECURITY DIFF & REGRESSION TRACKING (NEW / OPEN / FIXED + TREND)
# =========================================================================

def _finding_fingerprint(f: Dict[str, Any]) -> str:
    return "|".join([
        str(f.get("title_en") or f.get("title") or "").strip().lower(),
        str(f.get("cwe") or "").strip().lower(),
        str(f.get("owasp") or "").strip().lower(),
    ])


def _previous_scan(records: List[Dict[str, Any]], target: str, current_scan_id: str) -> Optional[Dict[str, Any]]:
    """The newest scan of the same target older than the current one, which is usually saved already.
    records: newest first. Without current_scan_id the current scan was not saved."""
    current = None
    if current_scan_id:
        idx = next((i for i, r in enumerate(records) if str(r.get("id") or "") == current_scan_id), None)
        if idx is None:
            return None
        current, records = records[idx], records[idx + 1:]
    want = scan_target_key(current.get("target_label") if current else target)
    for r in records:
        if want and scan_target_key(r.get("target_label")) != want:
            continue
        if incomplete_reasons(r):
            continue  # what it lacks may only be unchecked
        if current is None or scan_kind(r) == scan_kind(current):
            return r
    return None


def compute_security_scan_diff(
    project_id: str,
    target: str,
    current_findings: List[Dict[str, Any]],
    current_scan_id: str = "",
) -> Dict[str, Any]:
    """
    Compares current findings against the previous saved scan for the same project/target
    and returns NEW / OPEN / FIXED classification + score trend points.
    current_scan_id: the current scan's own record, so that it is not compared with itself.
    """
    records = get_security_scan_history(project_id=project_id or None, limit=20)
    norm_target = str(target or "").strip().lower()

    matching_records = []
    for r in records:
        if not isinstance(r, dict):
            continue
        r_target = str(r.get("target_label") or "").strip().lower()
        if not norm_target or r_target == norm_target or norm_target in r_target:
            matching_records.append(r)

    trend_points = []
    for r in reversed([r for r in matching_records if not incomplete_reasons(r)][:8]):
        trend_points.append({
            "timestamp": str(r.get("created_at") or "")[:16],
            "score": int(r.get("security_score") if r.get("security_score") is not None else 100),
            "grade": str(r.get("grade") or "A"),
            "vulns": int(r.get("vulnerabilities_found") or 0),
            "mode": str(r.get("scan_mode") or ""),
        })

    baseline = _previous_scan([r for r in records if isinstance(r, dict)], target, str(current_scan_id or "").strip())
    if not baseline:
        return {
            "has_baseline": False,
            "baseline_timestamp": None,
            "new_ids": [str(f.get("id") or "") for f in current_findings],
            "open_ids": [],
            "fixed_findings": [],
            "summary": {"new": len(current_findings), "open": 0, "fixed": 0},
            "trend_points": trend_points,
        }

    # A finding that an incomplete scan lacks is not fixed
    current = next((r for r in records if current_scan_id and str(r.get("id") or "") == str(current_scan_id)), None)
    current_incomplete = bool(incomplete_reasons(current))
    prev_findings = baseline.get("findings") if isinstance(baseline.get("findings"), list) else []

    prev_by_fp = {_finding_fingerprint(f): f for f in prev_findings if isinstance(f, dict)}
    cur_fps = set()
    new_ids: List[str] = []
    open_ids: List[str] = []

    for f in current_findings or []:
        if not isinstance(f, dict):
            continue
        fp = _finding_fingerprint(f)
        cur_fps.add(fp)
        fid = str(f.get("id") or "")
        if fp in prev_by_fp:
            open_ids.append(fid)
        else:
            new_ids.append(fid)

    fixed_findings = [
        {
            "id": pf.get("id"),
            "severity": pf.get("severity"),
            "title": pf.get("title"),
            "owasp": pf.get("owasp"),
        }
        for fp, pf in prev_by_fp.items()
        if fp not in cur_fps and not current_incomplete
    ]

    return {
        "has_baseline": True,
        "baseline_timestamp": str(baseline.get("created_at") or "")[:19],
        "baseline_score": baseline.get("security_score"),
        "new_ids": new_ids,
        "open_ids": open_ids,
        "fixed_findings": fixed_findings,
        "summary": {"new": len(new_ids), "open": len(open_ids), "fixed": len(fixed_findings)},
        "trend_points": trend_points,
    }


# =========================================================================
# PHASE 2: CI/CD QUALITY GATE + SARIF TEMPLATES & PLAYWRIGHT-ZAP PROXY AUDIT
# =========================================================================

def build_cicd_templates(
    api_base_url: str = "http://localhost:5000",
    project_id: str = "",
    target_url: str = "https://staging.example.com",
) -> Dict[str, str]:
    """Generates ready-to-copy GitHub Actions (SARIF upload) & GitLab CI Quality Gate YAML."""
    api = str(api_base_url or "http://localhost:5000").rstrip("/")
    proj = str(project_id or "your-project-id")
    tgt = str(target_url or "https://staging.example.com")

    github_actions = f"""name: Spectra QA Security Quality Gate

on:
  pull_request:
    branches: [ main, develop ]
  workflow_dispatch:

permissions:
  contents: read
  security-events: write

jobs:
  spectra-security-gate:
    runs-on: ubuntu-latest
    steps:
      - name: Run Spectra QA Security Gate & Export SARIF
        env:
          SPECTRA_API: ${{{{ secrets.SPECTRA_QA_API_URL || '{api}' }}}}
          # Personal API key (sqa_...) of a user with the QA Security menu and this project
          SPECTRA_API_KEY: ${{{{ secrets.SPECTRA_API_KEY }}}}
        run: |
          curl -sS -X POST "$SPECTRA_API/api/qa/security/ci/gate" \\
            -H "Content-Type: application/json" \\
            -H "Authorization: Bearer $SPECTRA_API_KEY" \\
            -d '{{"project_id":"{proj}","target_url":"{tgt}","fail_on_warning":false}}' \\
            -o spectra-gate-result.json

          python3 -c "
          import json, sys
          d = json.load(open('spectra-gate-result.json'))
          json.dump(d.get('sarif', {{}}), open('spectra-security.sarif.json', 'w'), indent=2)
          print('Quality Gate:', d.get('gate_status') or d.get('error'), '| Score:', d.get('security_score'))
          sys.exit(int(d.get('exit_code', 1)))
          "

      - name: Upload SARIF to GitHub Code Scanning
        if: always()
        uses: github/codeql-action/upload-sarif@v3
        with:
          sarif_file: spectra-security.sarif.json
"""

    gitlab_ci = f"""# Add a masked CI/CD variable SPECTRA_API_KEY: personal API key (sqa_...) of a user
# with the QA Security menu and this project
spectra_security_gate:
  stage: test
  image: python:3.11-slim
  script:
    - apt-get update && apt-get install -y curl
    - |
      curl -sS -X POST "${{SPECTRA_QA_API_URL:-{api}}}/api/qa/security/ci/gate" \\
        -H "Content-Type: application/json" \\
        -H "Authorization: Bearer $SPECTRA_API_KEY" \\
        -d '{{"project_id":"{proj}","target_url":"{tgt}","fail_on_warning":false}}' \\
        -o spectra-gate-result.json
    - |
      python3 -c "
      import json, sys
      d = json.load(open('spectra-gate-result.json'))
      json.dump(d.get('sarif', {{}}), open('spectra-security.sarif.json', 'w'), indent=2)
      print('Quality Gate:', d.get('gate_status') or d.get('error'), '| Score:', d.get('security_score'))
      sys.exit(int(d.get('exit_code', 1)))
      "
  artifacts:
    when: always
    paths:
      - spectra-security.sarif.json
      - spectra-gate-result.json
"""
    return {"github_actions": github_actions, "gitlab_ci": gitlab_ci}


def run_playwright_zap_passive_audit(
    target_url: str,
    project_id: str = "",
    source: str = "ui",
) -> Dict[str, Any]:
    """
    [Phase 2 • Playwright E2E + OWASP ZAP Passive Proxy]
    Visits target_url with Playwright Headless Chromium routed through OWASP ZAP's HTTP proxy
    (when ZAP is online) to capture real SPA/browser traffic, then immediately runs
    inspect_zap_traffic() to audit Cookie Flags, JSON Data Exposure, and Verbose Errors.
    """
    url = str(target_url or "").strip()
    if not url.startswith(("http://", "https://")):
        raise ValueError("กรุณาระบุ target_url ที่ขึ้นต้นด้วย http:// หรือ https://")

    validate_zap_target_allowlist(url, source=source)
    zap_status = get_zap_status()
    playwright_captured = False
    playwright_note = "ZAP Offline — ใช้ Passive Fallback"

    if zap_status.get("online"):
        zap_api_url, _ = get_zap_config()
        try:
            from playwright.sync_api import sync_playwright

            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=True,
                    proxy={"server": zap_api_url},
                    args=["--no-sandbox", "--disable-dev-shm-usage", "--ignore-certificate-errors"],
                )
                context = browser.new_context(ignore_https_errors=True)
                page = context.new_page()
                page.goto(zap_reachable_url(url), wait_until="networkidle", timeout=15000)
                page.wait_for_timeout(1200)
                browser.close()
                playwright_captured = True
                playwright_note = f"Playwright E2E วิ่งผ่าน ZAP Proxy ({zap_api_url}) สำเร็จ"
        except Exception as e:
            playwright_note = f"Playwright proxy capture skipped: {str(e)[:120]}"
            logger.info(playwright_note)

    res = inspect_zap_traffic(target_url=url, project_id=project_id, source=source)
    if isinstance(res.get("zap_traffic_meta"), dict):
        res["zap_traffic_meta"]["playwright_proxied"] = playwright_captured
        res["zap_traffic_meta"]["playwright_note"] = playwright_note
    if zap_status.get("online") and not playwright_captured:
        res = finish_scan(res, ["เปิดเว็บผ่าน ZAP Proxy ไม่สำเร็จ ผลนี้มาจาก Traffic เดิมที่ ZAP เก็บไว้"])
    return persist_agent_scan_if_scoped(project_id, res)

