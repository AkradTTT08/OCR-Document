"""
Spectra QA — Universal Web (DAST), API Collection, and Source Code (SAST) Security Scanner Engine.
Supports all web architectures:
  1. Static / SSR / Traditional Multi-Page Websites
  2. Single Page Applications (React, Vue, Svelte, Angular, Next.js) via HTTP+JS bundle analysis & optional Playwright Headless Chromium
  3. Authenticated Web Applications (Bearer Token, Session Cookies, Basic Auth, Custom Headers)
  4. REST / GraphQL API Collections from project repository
  5. Source Code, Uploaded Files, and GitHub Repositories (Deterministic SAST + Optional Gemini AI Enrichment)
"""

import hashlib
import html
import ipaddress
import json
import logging
import os
import re
import socket
import ssl
import tempfile
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse, urlencode, parse_qsl, urlunparse

from html.parser import HTMLParser
import requests

try:
    from bs4 import BeautifulSoup  # type: ignore
except ImportError:
    class _SimpleHTMLNode:
        def __init__(self, tag: str, attrs: Optional[Dict[str, str]] = None):
            self.name = (tag or "").lower()
            self.attrs = {str(k).lower(): (v if v is not None else "") for k, v in (attrs or {}).items()}
            self.children: List["_SimpleHTMLNode"] = []

        def get(self, key: str, default: Any = None) -> Any:
            return self.attrs.get(str(key).lower(), default)

        def _matches(self, name: Any, attrs_dict: Dict[str, Any]) -> bool:
            if name is not None:
                if isinstance(name, (list, tuple, set)):
                    allowed = {str(n).lower() for n in name}
                    if self.name not in allowed:
                        return False
                elif self.name != str(name).lower():
                    return False
            for k, expected in attrs_dict.items():
                kl = str(k).lower()
                if expected is True:
                    if kl not in self.attrs or not str(self.attrs.get(kl) or "").strip():
                        return False
                elif expected is False:
                    if kl in self.attrs:
                        return False
                else:
                    if str(self.attrs.get(kl) or "").lower() != str(expected).lower():
                        return False
            return True

        def find_all(self, name: Any = None, attrs: Optional[Dict[str, Any]] = None, **kwargs: Any) -> List["_SimpleHTMLNode"]:
            criteria: Dict[str, Any] = {}
            if isinstance(attrs, dict):
                criteria.update(attrs)
            criteria.update(kwargs)
            matched: List["_SimpleHTMLNode"] = []
            stack = list(reversed(self.children))
            while stack:
                node = stack.pop()
                if node._matches(name, criteria):
                    matched.append(node)
                if node.children:
                    stack.extend(reversed(node.children))
            return matched

    class _SimpleHTMLTreeBuilder(HTMLParser):
        _VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.root = _SimpleHTMLNode("document")
            self._stack = [self.root]

        def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
            node = _SimpleHTMLNode(tag, dict(attrs))
            self._stack[-1].children.append(node)
            if node.name not in self._VOID_TAGS:
                self._stack.append(node)

        def handle_startendtag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
            node = _SimpleHTMLNode(tag, dict(attrs))
            self._stack[-1].children.append(node)

        def handle_endtag(self, tag: str) -> None:
            tl = (tag or "").lower()
            for idx in range(len(self._stack) - 1, 0, -1):
                if self._stack[idx].name == tl:
                    del self._stack[idx:]
                    break

    def BeautifulSoup(markup: str, _parser: str = "html.parser") -> _SimpleHTMLNode:  # type: ignore
        builder = _SimpleHTMLTreeBuilder()
        try:
            builder.feed(markup or "")
            builder.close()
        except Exception:
            pass
        return builder.root

from security_control_review import REVIEW_NOTE, SystemReview, review_report, review_rows
from security_thai import thai_scan
from web_page_crawler import (
    PAGES_AT_ONCE,
    SAMPLES_PER_PATTERN,
    PageBrowser,
    PageOpener,
    PageQueue,
    has_buttons,
    has_password_field,
    is_home_url,
    is_login_url,
    lazy_scripts,
    needs_browser,
    page_links,
    script_routes,
    sitemap_pages,
)

logger = logging.getLogger(__name__)

AVAILABLE_SECURITY_STANDARDS = [
    "OWASP Top 10 (2021)",
    "OWASP API Security Top 10 (2023)",
    "OWASP ASVS 4.0.3",
    "CWE Top 25 Most Dangerous",
]


def normalize_security_standards(
    raw_standards: Any = None,
    fallback_standard: str = "OWASP Top 10 (2021)",
) -> Tuple[List[str], str]:
    """
    Normalizes single or multiple security standards (list or comma-separated string)
    into a de-duplicated canonical list and a clean display string.
    """
    candidates: List[str] = []
    if isinstance(raw_standards, (list, tuple, set)):
        for item in raw_standards:
            txt = str(item or "").strip()
            if txt:
                candidates.append(txt)
    elif isinstance(raw_standards, str) and raw_standards.strip():
        for part in re.split(r"[,;\n]+", raw_standards):
            txt = part.strip()
            if txt:
                candidates.append(txt)

    if not candidates and fallback_standard:
        for part in re.split(r"[,;\n]+", str(fallback_standard)):
            txt = part.strip()
            if txt:
                candidates.append(txt)

    canonical_map = {s.lower(): s for s in AVAILABLE_SECURITY_STANDARDS}
    normalized: List[str] = []
    seen = set()
    for item in candidates:
        low = item.lower()
        if low in canonical_map:
            val = canonical_map[low]
        elif "api" in low and "owasp" in low:
            val = "OWASP API Security Top 10 (2023)"
        elif "asvs" in low:
            val = "OWASP ASVS 4.0.3"
        elif "cwe" in low:
            val = "CWE Top 25 Most Dangerous"
        elif "owasp" in low and "top 10" in low:
            val = "OWASP Top 10 (2021)"
        else:
            val = item
        if val not in seen:
            seen.add(val)
            normalized.append(val)

    if not normalized:
        normalized = ["OWASP Top 10 (2021)"]

    return normalized, ", ".join(normalized)

SEVERITY_WEIGHTS = {
    "Critical": 22,
    "High": 12,
    "Medium": 6,
    "Low": 2,
    "Info": 0,
}

SEVERITY_ORDER = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3, "Info": 4}


def init_security_scans_table() -> None:
    """Ensures the qa_security_scans table exists in PostgreSQL for scan history."""
    try:
        from db_ingestion import get_db_connection
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS qa_security_scans (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                project_id VARCHAR(120),
                scan_mode VARCHAR(50) NOT NULL,
                target_label TEXT NOT NULL,
                standard TEXT DEFAULT 'OWASP Top 10 (2021)',
                security_score INTEGER DEFAULT 100,
                grade VARCHAR(8) DEFAULT 'A',
                vulnerabilities_found INTEGER DEFAULT 0,
                severity_counts JSONB DEFAULT '{}'::jsonb,
                summary_json JSONB DEFAULT '{}'::jsonb,
                findings_json JSONB DEFAULT '[]'::jsonb,
                report_markdown TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        try:
            cur.execute("ALTER TABLE qa_security_scans ALTER COLUMN standard TYPE TEXT;")
        except Exception:
            conn.rollback()
        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        logger.warning(f"Could not init qa_security_scans table: {e}")


def save_security_scan_record(
    project_id: Optional[str],
    scan_mode: str,
    target_label: str,
    standard: str,
    result_payload: Dict[str, Any],
) -> Optional[str]:
    """Persists a completed security scan into qa_security_scans, after putting its findings into Thai (changes result_payload)."""
    thai_scan(result_payload, ai=True)
    init_security_scans_table()
    try:
        from db_ingestion import get_db_connection
        conn = get_db_connection()
        cur = conn.cursor()
        scan_id = str(uuid.uuid4())
        cur.execute(
            """
            INSERT INTO qa_security_scans
            (id, project_id, scan_mode, target_label, standard, security_score, grade,
             vulnerabilities_found, severity_counts, summary_json, findings_json, report_markdown)
            VALUES (%s::uuid, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s::jsonb, %s)
            RETURNING id;
            """,
            (
                scan_id,
                str(project_id or ""),
                scan_mode,
                target_label[:500],
                standard,
                None if incomplete_reasons(result_payload) else int(result_payload.get("security_score", 100)),
                str(result_payload.get("grade", "A")),
                int(result_payload.get("vulnerabilities_found", 0)),
                json.dumps(result_payload.get("severity_counts") or {}, ensure_ascii=False),
                json.dumps(
                    {
                        "header_checks": result_payload.get("header_checks") or [],
                        "attack_surface": result_payload.get("attack_surface") or {},
                        "scan_meta": result_payload.get("scan_meta") or {},
                    },
                    ensure_ascii=False,
                ),
                json.dumps(result_payload.get("findings") or [], ensure_ascii=False),
                str(result_payload.get("report") or ""),
            ),
        )
        row = cur.fetchone()
        conn.commit()
        cur.close()
        conn.close()
        return str(row[0]) if row else scan_id
    except Exception as e:
        logger.warning(f"Failed to save security scan record: {e}")
        return None


def get_security_scan_project(scan_id: str):
    """(found, project_id, project_code) of a saved scan."""
    from db_ingestion import get_db_connection
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT s.project_id, p.project_code FROM qa_security_scans s
            LEFT JOIN projects p ON p.project_id::text = s.project_id
            WHERE s.id::text = %s;
            """,
            (str(scan_id).strip().lower(),),
        )
        row = cur.fetchone()
        cur.close()
    finally:
        conn.close()
    return (True, row[0], row[1]) if row else (False, None, None)


def get_security_scan_history(
    project_id: Optional[str] = None,
    limit: int = 25,
    allowed: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    """Returns recent security scans for a project (or all if project_id omitted).
    allowed: only these lower-cased project ids/codes (None = every project)."""
    init_security_scans_table()
    try:
        from db_ingestion import get_db_connection
        conn = get_db_connection()
        cur = conn.cursor()
        if project_id:
            cur.execute(
                """
                SELECT id, project_id, scan_mode, target_label, standard, security_score, grade,
                       vulnerabilities_found, severity_counts, summary_json, findings_json, report_markdown, created_at
                FROM qa_security_scans
                WHERE project_id = %s
                ORDER BY created_at DESC
                LIMIT %s;
                """,
                (str(project_id), int(limit)),
            )
        else:
            cur.execute(
                """
                SELECT id, project_id, scan_mode, target_label, standard, security_score, grade,
                       vulnerabilities_found, severity_counts, summary_json, findings_json, report_markdown, created_at
                FROM qa_security_scans s
                WHERE %s OR LOWER(project_id) = ANY(%s)
                   OR EXISTS (SELECT 1 FROM projects p WHERE p.project_id::text = s.project_id AND LOWER(p.project_code) = ANY(%s))
                ORDER BY created_at DESC
                LIMIT %s;
                """,
                (allowed is None, allowed or [], allowed or [], int(limit)),
            )
        rows = cur.fetchall()
        cur.close()
        conn.close()

        items = []
        for r in rows:
            summary_obj = r[9] if isinstance(r[9], dict) else {}
            items.append(withhold_score(thai_scan(
                {
                    "id": str(r[0]),
                    "project_id": r[1],
                    "scan_mode": r[2],
                    "target_label": r[3],
                    "standard": r[4],
                    "standards": normalize_security_standards(r[4])[0],
                    "security_score": r[5],
                    "grade": r[6],
                    "vulnerabilities_found": r[7],
                    "severity_counts": r[8] if isinstance(r[8], dict) else {},
                    "header_checks": summary_obj.get("header_checks") or [],
                    "attack_surface": summary_obj.get("attack_surface") or {},
                    "scan_meta": summary_obj.get("scan_meta") or {},
                    "findings": r[10] if isinstance(r[10], list) else [],
                    "report": r[11] or "",
                    "created_at": r[12].isoformat() if r[12] else None,
                }
            )))
        return items
    except Exception as e:
        logger.warning(f"Error fetching security scan history: {e}")
        return []


# A web scan with one of these profiles repeats every check of the profiles listed for it
_PROFILE_INCLUDES = {
    "full_web": {"quick"},
    "spa_headless": {"quick", "full_web"},
    "zap_active": {"zap_baseline"},
}


def scan_target_key(value: Any) -> str:
    return str(value or "").strip().lower().rstrip("/")


def scan_kind(record: Dict[str, Any]) -> tuple:
    """Scans of different kinds check different things, so a finding one of them lacks is not fixed."""
    meta = record.get("scan_meta") if isinstance(record.get("scan_meta"), dict) else {}
    # Some checks run only for some standards
    standards = frozenset(normalize_security_standards(record.get("standard"))[0])
    return record.get("scan_mode"), meta.get("engine"), meta.get("scan_type"), meta.get("profile"), standards


def get_current_security_scans(project_id: str) -> List[Dict[str, Any]]:
    """The scans that together describe a project now, newest first: for each target, the latest of each
    kind of scan. A scan is out of date once a finished later scan of the same target repeats its checks.
    Raises when the history cannot be read."""
    init_security_scans_table()
    from db_ingestion import get_db_connection
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, scan_mode, target_label, standard, security_score, grade, vulnerabilities_found,
                   summary_json->'scan_meta', findings_json, created_at
            FROM qa_security_scans WHERE project_id = %s ORDER BY created_at DESC;
            """,
            (str(project_id),),
        )
        rows = cur.fetchall()
        cur.close()
    finally:
        conn.close()

    current: List[Dict[str, Any]] = []
    newer: List[tuple] = []
    for r in rows:
        scan = {
            "id": str(r[0]), "scan_mode": r[1], "target_label": r[2], "standard": r[3], "security_score": r[4],
            "grade": r[5], "vulnerabilities_found": r[6], "scan_meta": r[7] if isinstance(r[7], dict) else {},
            "findings": r[8] if isinstance(r[8], list) else [], "created_at": r[9].isoformat() if r[9] else None,
        }
        thai_scan(scan)
        *base, profile, standards = (scan_target_key(r[2]), *scan_kind(scan))
        # An unfinished scan is only a sign that something is missing: it does not replace an older result
        incomplete = bool(incomplete_reasons(withhold_score(scan)))
        if any(
            later == base and standards <= more
            and (p == profile or profile in _PROFILE_INCLUDES.get(p, ()))
            and (finished or incomplete)
            for later, p, more, finished in newer
        ):
            continue
        newer.append((base, profile, standards, not incomplete))
        current.append(scan)
    return current


def delete_security_scan_record(scan_id: str) -> bool:
    """Deletes a security scan record by ID."""
    init_security_scans_table()
    try:
        from db_ingestion import get_db_connection
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM qa_security_scans WHERE id = %s::uuid;", (scan_id,))
        deleted = cur.rowcount > 0
        conn.commit()
        cur.close()
        conn.close()
        return deleted
    except Exception as e:
        logger.warning(f"Failed deleting security scan record {scan_id}: {e}")
        return False


# =========================================================================
# INCOMPLETE SCANS: nothing found is not a pass when the target was not (fully) checked
# =========================================================================

# scan_meta mark of results that read ZAP's own severity. Older ones recorded every alert as Info.
ZAP_RISK_READ = "zap_risk_read"
_INCOMPLETE_NOTICE = "## ผลสแกนไม่ครบ ยังสรุปว่าผ่านไม่ได้"
_NO_FINDING_TEXT = "- ไม่พบช่องโหว่ความเสี่ยงสูงในขอบเขตที่ตรวจสอบ ระบบมีการป้องกันพื้นฐานตามเกณฑ์มาตรฐาน"


def incomplete_reasons(scan: Any) -> List[str]:
    """Why a scan result (new, or read from the history) cannot prove that its target passed. Empty = complete."""
    meta = scan.get("scan_meta") if isinstance(scan, dict) else None
    if not isinstance(meta, dict):
        return []
    saved = meta.get("incomplete_reasons")
    reasons = [str(r) for r in saved if str(r).strip()] if isinstance(saved, list) else []
    if not reasons and meta.get("timed_out"):
        reasons.append("หมดเวลาก่อนสแกนเสร็จ")
    if not reasons and meta.get("incomplete"):
        reasons.append("สแกนไม่เสร็จสมบูรณ์")
    if meta.get("engine") in ("owasp_zap", "zap_passive_traffic") and not meta.get(ZAP_RISK_READ):
        old = "ผลรุ่นเก่าบันทึกความรุนแรงของ ZAP ทุกรายการเป็น Info"
        if old not in reasons:
            reasons.append(old)
    return reasons


def withhold_score(scan: Dict[str, Any]) -> Dict[str, Any]:
    """Takes the score, the grade and any claim of a pass away from an incomplete result. Changes and returns scan."""
    reasons = incomplete_reasons(scan)
    if not reasons:
        return scan
    scan["scan_meta"] = {**scan["scan_meta"], "incomplete": True, "incomplete_reasons": reasons}
    scan["security_score"], scan["grade"] = None, "N/A"
    for key in ("report", "report_markdown"):
        text = scan.get(key)
        if text and _INCOMPLETE_NOTICE not in text:
            text = re.sub(r"\*\*\d+/100 \(Grade [^)]*\)\*\*", "**ไม่มีคะแนน (สแกนไม่ครบ)**", text)
            text = text.replace(_NO_FINDING_TEXT, "- ไม่พบช่องโหว่ในส่วนที่ตรวจได้ แต่ยังตรวจไม่ครบ")
            title, _, rest = text.partition("\n")
            scan[key] = "\n".join([title, "", _INCOMPLETE_NOTICE, *(f"- {r}" for r in reasons), "", rest])
    return scan


def finish_scan(result: Dict[str, Any], reasons: Optional[List[str]] = None) -> Dict[str, Any]:
    """Every scanner ends here with the reasons why its result is incomplete, if any."""
    meta = dict(result.get("scan_meta") or {})
    result["scan_meta"] = meta
    known = incomplete_reasons(result) if reasons else []
    if reasons:
        meta["incomplete_reasons"] = list(dict.fromkeys(known + list(reasons)))
    withhold_score(result)
    left = incomplete_reasons(result)
    if left and "verdict" in result:
        result["verdict"] = compute_report_verdict(None, result.get("severity_counts") or {}, left)
    if left and isinstance(result.get("exit_criteria"), dict):
        result["exit_criteria"] = incomplete_gate(result["exit_criteria"], left)
    return result


def incomplete_gate(gate: Dict[str, Any], reasons: List[str]) -> Dict[str, Any]:
    """The quality gate of an incomplete scan: a blocker still fails it, anything else is undecided."""
    gate = {**gate, "incomplete_reasons": list(reasons)}
    if gate.get("gate_status") != "FAIL_BLOCKER":
        gate.update(gate_status="INCOMPLETE", tone="warning",
                    gate_label="INCOMPLETE — สแกนไม่สำเร็จหรือไม่ครบ ยังสรุปว่าผ่านไม่ได้")
    return gate


def _is_blocked_metadata_target(url: str) -> bool:
    """Blocks cloud instance metadata endpoints (169.254.169.254) while allowing localhost/staging/public web apps."""
    try:
        parsed = urlparse(url)
        host = (parsed.hostname or "").strip().lower()
        if not host:
            return True
        if host in ("169.254.169.254", "metadata.google.internal", "100.100.100.200"):
            return True
        try:
            ip = ipaddress.ip_address(host)
            if ip.is_link_local:
                return True
        except ValueError:
            pass
        return False
    except Exception:
        return True


def _build_auth_session(auth_config: Optional[Dict[str, Any]] = None) -> Tuple[requests.Session, Dict[str, str]]:
    """Configures a requests.Session with user-specified authentication (Bearer, Cookie, Basic, Custom Headers)."""
    session = requests.Session()
    extra_headers: Dict[str, str] = {
        "User-Agent": "Spectra-QA-Security-Scanner/2.0 (OWASP-Audit; +https://spectra-qa.local)",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/json,*/*;q=0.8",
        "Accept-Language": "th,en-US;q=0.9,en;q=0.8",
    }
    if not isinstance(auth_config, dict):
        session.headers.update(extra_headers)
        return session, extra_headers

    auth_type = str(auth_config.get("type") or "none").lower().strip()
    if auth_type == "bearer":
        token = str(auth_config.get("token") or "").strip()
        if token:
            extra_headers["Authorization"] = token if token.lower().startswith("bearer ") else f"Bearer {token}"
    elif auth_type == "cookie":
        cookie_str = str(auth_config.get("cookie") or "").strip()
        if cookie_str:
            extra_headers["Cookie"] = cookie_str
    elif auth_type == "basic":
        user = str(auth_config.get("username") or "")
        pwd = str(auth_config.get("password") or "")
        if user or pwd:
            session.auth = (user, pwd)
    elif auth_type == "apikey":
        k = str(auth_config.get("key") or "X-API-Key").strip()
        v = str(auth_config.get("value") or "").strip()
        if k and v:
            extra_headers[k] = v

    custom_headers = auth_config.get("custom_headers")
    if isinstance(custom_headers, dict):
        for k, v in custom_headers.items():
            if k and str(k).strip():
                extra_headers[str(k).strip()] = str(v)
    elif isinstance(custom_headers, list):
        for row in custom_headers:
            if isinstance(row, dict) and row.get("enabled", True) is not False:
                k = str(row.get("key") or "").strip()
                v = str(row.get("value") or "").strip()
                if k:
                    extra_headers[k] = v

    session.headers.update(extra_headers)
    return session, extra_headers


def _compute_score_and_grade(findings: List[Dict[str, Any]], standard: str = "") -> Tuple[int, str, Dict[str, int]]:
    """Calculates a 0-100 Security Posture Score, Letter Grade, and severity counts, remapping tags to the chosen standard."""
    std_upper = (standard or "").upper()
    asvs_map = {
        "CWE-89": "ASVS V5.3.4 (SQL Injection)",
        "CWE-78": "ASVS V5.3.8 (OS Command Injection)",
        "CWE-79": "ASVS V5.3.3 (Output Encoding / XSS)",
        "CWE-95": "ASVS V5.2.4 (Dynamic Code Execution)",
        "CWE-798": "ASVS V2.10.4 / V6.4.1 (Secret Management)",
        "CWE-502": "ASVS V5.5.3 (Deserialization)",
        "CWE-328": "ASVS V6.2.2 (Approved Cryptography)",
        "CWE-295": "ASVS V9.2.1 (TLS Certificate Validation)",
        "CWE-319": "ASVS V9.1.1 (TLS Everywhere)",
        "CWE-693": "ASVS V14.4.3 (Content-Security-Policy)",
        "CWE-1021": "ASVS V14.4.4 (Clickjacking X-Frame-Options)",
        "CWE-16": "ASVS V14.4.1 (X-Content-Type-Options)",
        "CWE-942": "ASVS V14.5.3 (CORS Origin Validation)",
        "CWE-614": "ASVS V3.4.1 (Cookie Secure/HttpOnly/SameSite)",
        "CWE-352": "ASVS V4.2.2 (Anti-CSRF Protection)",
        "CWE-22": "ASVS V12.3.1 (Path Traversal Protection)",
        "CWE-918": "ASVS V12.6.1 (SSRF Protection)",
        "CWE-434": "ASVS V12.1.1 (File Upload Validation)",
        "CWE-601": "ASVS V5.1.5 (Safe URL Redirects)",
    }
    api_map = {
        "CWE-639": "API1:2023 Broken Object Level Authorization",
        "CWE-798": "API2:2023 Broken Authentication",
        "CWE-598": "API2:2023 Broken Authentication",
        "CWE-614": "API2:2023 Broken Authentication",
        "CWE-213": "API3:2023 Broken Object Property Level Authorization",
        "CWE-770": "API4:2023 Unrestricted Resource Consumption",
        "CWE-918": "API7:2023 Server Side Request Forgery",
        "CWE-942": "API8:2023 Security Misconfiguration (CORS)",
        "CWE-693": "API8:2023 Security Misconfiguration (Headers)",
        "CWE-209": "API8:2023 Security Misconfiguration (Error Leak)",
        "CWE-319": "API8:2023 Security Misconfiguration (TLS)",
        "CWE-89": "API8:2023 / Injection in API Parameter",
        "CWE-78": "API8:2023 / Command Injection in API",
    }
    cwe_top25_map = {
        "CWE-79": "CWE Top 25 #2 — Cross-site Scripting (XSS)",
        "CWE-89": "CWE Top 25 #3 — SQL Injection",
        "CWE-352": "CWE Top 25 #4 — Cross-Site Request Forgery (CSRF)",
        "CWE-22": "CWE Top 25 #5 — Path Traversal",
        "CWE-78": "CWE Top 25 #7 — OS Command Injection",
        "CWE-434": "CWE Top 25 #10 — Unrestricted File Upload",
        "CWE-502": "CWE Top 25 #15 — Deserialization of Untrusted Data",
        "CWE-798": "CWE Top 25 #18 — Hard-coded Credentials",
        "CWE-918": "CWE Top 25 #19 — Server-Side Request Forgery (SSRF)",
        "CWE-306": "CWE Top 25 #20 — Missing Authentication",
    }

    standards_list, _ = normalize_security_standards(standard)
    has_owasp_web = any("TOP 10 (2021)" in s.upper() or ("OWASP" in s.upper() and "API" not in s.upper() and "ASVS" not in s.upper()) for s in standards_list)
    has_asvs = "ASVS" in std_upper
    has_api = "API" in std_upper
    has_cwe = "CWE" in std_upper

    for f in findings:
        cwe_code = str(f.get("cwe") or "")
        orig_owasp = str(f.get("owasp") or "").strip()
        mapped_tags: List[str] = []

        if has_owasp_web and orig_owasp:
            mapped_tags.append(orig_owasp)
        if has_asvs and cwe_code in asvs_map:
            mapped_tags.append(asvs_map[cwe_code])
        if has_api and cwe_code in api_map:
            mapped_tags.append(api_map[cwe_code])
        if has_cwe and cwe_code in cwe_top25_map:
            mapped_tags.append(cwe_top25_map[cwe_code])

        # De-duplicate preserving order; fall back to original tag if none mapped
        dedup_tags: List[str] = []
        for t in mapped_tags:
            if t and t not in dedup_tags:
                dedup_tags.append(t)
        if not dedup_tags and orig_owasp:
            dedup_tags = [orig_owasp]

        if dedup_tags:
            f["owasp"] = " • ".join(dedup_tags)
            f["standard_tags"] = dedup_tags

    counts = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0, "Info": 0}
    penalty = 0
    # ASVS Level 2 applies stricter scoring on Medium/Low misconfigurations
    asvs_strict = "ASVS" in std_upper
    for f in findings:
        sev = f.get("severity", "Info")
        if sev not in counts:
            sev = "Info"
        counts[sev] += 1
        base_w = SEVERITY_WEIGHTS.get(sev, 0)
        if asvs_strict and sev in ("Medium", "Low"):
            base_w += 2
        penalty += base_w

    score = max(0, min(100, 100 - penalty))
    if counts["Critical"] > 0:
        score = min(score, 68)

    if score >= 90 and counts["Critical"] == 0 and counts["High"] == 0:
        grade = "A"
    elif score >= 78 and counts["Critical"] == 0:
        grade = "B"
    elif score >= 62:
        grade = "C"
    elif score >= 45:
        grade = "D"
    else:
        grade = "F"

    return score, grade, counts


def _format_findings_to_markdown(
    target_label: str,
    scan_mode_label: str,
    standard: str,
    score: int,
    grade: str,
    counts: Dict[str, int],
    findings: List[Dict[str, Any]],
    header_checks: Optional[List[Dict[str, Any]]] = None,
    ai_summary: Optional[str] = None,
) -> str:
    """Generates a comprehensive Thai Markdown report from structured findings."""
    total_vulns = counts["Critical"] + counts["High"] + counts["Medium"] + counts["Low"]
    lines = [
        f"# รายงานผลการตรวจสอบความปลอดภัย (Spectra QA Security Report)",
        f"- **เป้าหมายการตรวจสอบ (Target)**: `{target_label}`",
        f"- **รูปแบบการสแกน (Scan Mode)**: {scan_mode_label}",
        f"- **มาตรฐานอ้างอิง (Standard)**: {standard}",
        f"- **คะแนนความปลอดภัย (Security Score)**: **{score}/100 (Grade {grade})**",
        f"- **ช่องโหว่ที่พบทั้งหมด**: **{total_vulns} รายการ** (Critical: {counts['Critical']}, High: {counts['High']}, Medium: {counts['Medium']}, Low: {counts['Low']}, Info: {counts['Info']})",
        "",
    ]

    if ai_summary:
        lines.extend([
            "## บทวิเคราะห์เชิงลึกโดย AI (AI Security Architect Insights)",
            ai_summary.strip(),
            "",
        ])

    if not findings:
        lines.extend([
            "## สรุปผลการตรวจสอบ",
            "- ไม่พบช่องโหว่ความเสี่ยงสูงในขอบเขตที่ตรวจสอบ ระบบมีการป้องกันพื้นฐานตามเกณฑ์มาตรฐาน",
        ])
        return "\n".join(lines)

    lines.append("## รายละเอียดช่องโหว่และแนวทางแก้ไข (Vulnerability Findings & Remediation)")
    for idx, f in enumerate(findings, 1):
        lines.extend([
            f"### {idx}. [{f.get('severity', 'Info').upper()}] {f.get('title', 'พบประเด็นความปลอดภัย')}",
            f"- **หมวดหมู่ / มาตรฐาน**: `{f.get('owasp', 'OWASP')}` • `{f.get('cwe', 'CWE')}` ({f.get('category', 'Security')})",
            f"- **ตำแหน่งที่พบ (Target / Location)**: `{f.get('target', target_label)}`",
            f"- **รายละเอียดความเสี่ยง**: {f.get('description', '')}",
        ])
        if f.get("evidence"):
            lines.append(f"- **หลักฐานที่ตรวจพบ (Evidence)**: `{str(f['evidence'])[:300]}`")
        if f.get("remediation"):
            lines.append(f"- **แนวทางแก้ไข (Remediation)**: {f.get('remediation')}")
        if f.get("code_snippet"):
            lines.extend([
                "```",
                str(f["code_snippet"]).strip(),
                "```",
            ])
        lines.append("")

    return "\n".join(lines)


# =========================================================================
# 1. UNIVERSAL WEB SECURITY SCANNER (DAST FOR ALL WEB TYPES)
# =========================================================================

SECRET_PATTERNS = [
    ("Google API Key", r"AIza[0-9A-Za-z\-_]{35}", "CWE-798", "Critical"),
    ("AWS Access Key ID", r"AKIA[0-9A-Z]{16}", "CWE-798", "Critical"),
    ("OpenAI / Secret API Key", r"sk-[A-Za-z0-9]{32,}", "CWE-798", "Critical"),
    ("Slack Token", r"xox[baprs]-[0-9A-Za-z\-]{10,48}", "CWE-798", "High"),
    ("Private RSA/SSH Key", r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", "CWE-321", "Critical"),
    ("Stripe Live Secret Key", r"sk_live_[0-9a-zA-Z]{24,}", "CWE-798", "Critical"),
    ("GitHub Personal Access Token", r"ghp_[0-9a-zA-Z]{36}", "CWE-798", "Critical"),
    ("Hardcoded Bearer JWT in JS", r"eyJ[A-Za-z0-9_-]{20,}\.eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}", "CWE-798", "High"),
]


MAX_CRAWL_SECONDS = 220  # browsers give up on a request after 300 seconds
MAX_SCRIPTS = 1500
MAX_LATER_SCRIPTS = 600
TOO_MANY_REQUESTS = "เว็บจำกัดจำนวนคำขอ"
NEEDS_LOGIN = "ต้องเข้าสู่ระบบหรือไม่มีสิทธิ์"
SENT_HOME = "เว็บส่งกลับหน้าแรก น่าจะต้องเข้าสู่ระบบก่อน"


def coverage_report(c: Dict[str, Any]) -> str:
    """The report section that says which pages the scan did and did not check."""
    lines = ["", "", "## หน้าที่ตรวจ (Scan Coverage)", f"- ตรวจแล้ว **{c['checked']} หน้า**" + (" (เฉพาะหน้าแรก)" if c["first_page_only"] else "")]
    if c["waiting"]:
        lines.append(f"- พบแล้วแต่ยังไม่ได้ตรวจอย่างน้อย {c['waiting']} หน้า")
    if c["sampled_out"]:
        lines.append(f"- ข้ามหน้ารูปแบบซ้ำที่ต่างกันแค่รหัสข้อมูล {c['sampled_out']} หน้า (สุ่มตรวจแบบละไม่เกิน {SAMPLES_PER_PATTERN} หน้า)")
    if c["skipped_risky"]:
        lines.append(f"- ไม่เปิด {len(c['skipped_risky'])} ลิงก์ที่อาจออกจากระบบหรือเปลี่ยนข้อมูล เช่น `{c['skipped_risky'][0]}`")
    lines += [f"- ตรวจไม่ได้: `{p['url']}` ({p['reason']})" for p in c["not_checked"][:20]]
    return "\n".join(lines)


def scan_web_application(
    target_url: str,
    standard: str = "OWASP Top 10 (2021)",
    scan_profile: str = "full_web",  # 'quick' | 'full_web' | 'spa_headless'
    max_pages: int = 300,
    auth_config: Optional[Dict[str, Any]] = None,
    use_ai: bool = False,
) -> Dict[str, Any]:
    """
    Universal Web Application Security Scanner (DAST).
    Works across traditional SSR sites, SPAs, local dev servers, and authenticated staging/production portals.
    Every profile but 'quick' follows the site's own links and checks each page, up to max_pages. Pages that it could not
    check make the result incomplete.
    """
    openers: List[Any] = []
    try:
        return _scan_web_pages(target_url, standard, scan_profile, max_pages, auth_config, use_ai, openers)
    finally:
        for opener in openers:
            opener.close()


def _scan_web_pages(
    target_url: str,
    standard: str,
    scan_profile: str,
    max_pages: int,
    auth_config: Optional[Dict[str, Any]],
    use_ai: bool,
    openers: List[Any],
) -> Dict[str, Any]:
    """scan_web_application, which closes the browsers put in openers."""
    t0 = time.time()
    raw_url = (target_url or "").strip()
    if not raw_url:
        raise ValueError("กรุณาระบุ URL ของเว็บไซต์ที่ต้องการตรวจสอบ")
    if not re.match(r"^https?://", raw_url, re.I):
        raw_url = "https://" + raw_url

    if _is_blocked_metadata_target(raw_url):
        raise ValueError("ไม่อนุญาตให้สแกน IP ของ Cloud Metadata Service")

    parsed_root = urlparse(raw_url)
    base_origin = f"{parsed_root.scheme}://{parsed_root.netloc}"

    session, extra_headers = _build_auth_session(auth_config)
    findings: List[Dict[str, Any]] = []
    header_checks: List[Dict[str, Any]] = []
    crawled_pages: List[Dict[str, Any]] = []
    discovered_apis: List[str] = []
    discovered_forms: List[Dict[str, Any]] = []
    scripts_analyzed: List[str] = []
    finding_places: Dict[Any, List[str]] = {}
    script_urls: Dict[str, bool] = {}  # address -> already read
    external_scripts_seen = set()
    std_key = (standard or "").upper()
    crawls = scan_profile in ("full_web", "spa_headless")

    def add_finding(
        severity: str,
        category: str,
        owasp: str,
        cwe: str,
        title: str,
        description: str,
        remediation: str,
        target: str = raw_url,
        evidence: str = "",
        code_snippet: str = "",
        key: Any = None,
    ):
        # The same problem on many pages is one finding that lists its pages, so that it lowers the score once
        places = finding_places.setdefault((cwe, key or (title, evidence)), [])
        if target not in places:
            places.append(target)
        if len(places) > 1 or any(f["places"] is places for f in findings):
            return
        findings.append(
            {
                "id": f"SEC-{len(findings) + 1:03d}",
                "severity": severity,
                "category": category,
                "owasp": owasp,
                "cwe": cwe,
                "title": title,
                "target": target,
                "description": description,
                "evidence": evidence,
                "remediation": remediation,
                "code_snippet": code_snippet,
                "places": places,
            }
        )

    # --- 1. Fetch Primary Target URL (with SSL fallback inspection) ---
    ssl_valid = True
    ssl_error_detail = ""
    resp = None
    req_start = time.time()
    try:
        resp = session.get(raw_url, timeout=12, allow_redirects=True, verify=True)
    except requests.exceptions.SSLError as ssl_err:
        ssl_valid = False
        ssl_error_detail = str(ssl_err)
        try:
            import urllib3
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
            resp = session.get(raw_url, timeout=12, allow_redirects=True, verify=False)
        except Exception as inner_err:
            raise ValueError(f"ไม่สามารถเชื่อมต่อกับ {raw_url} ได้: {inner_err}")
    except Exception as req_err:
        # If https:// failed on localhost, automatically try http://
        if raw_url.startswith("https://") and ("localhost" in raw_url or "127.0.0.1" in raw_url):
            raw_url = "http://" + raw_url[len("https://"):]
            parsed_root = urlparse(raw_url)
            base_origin = f"{parsed_root.scheme}://{parsed_root.netloc}"
            resp = session.get(raw_url, timeout=12, allow_redirects=True, verify=False)
        else:
            raise ValueError(f"ไม่สามารถเชื่อมต่อกับเว็บไซต์เป้าหมาย ({raw_url}): {req_err}")

    primary_latency_ms = int((time.time() - req_start) * 1000)
    final_url = resp.url or raw_url
    final_parsed = urlparse(final_url)
    headers_lower = {k.lower(): v for k, v in resp.headers.items()}
    html_body = resp.text or ""

    crawled_pages.append(
        {
            "url": final_url,
            "status_code": resp.status_code,
            "latency_ms": primary_latency_ms,
            "content_type": headers_lower.get("content-type", ""),
            "size_bytes": len(resp.content or b""),
        }
    )

    unchecked: List[str] = []
    if resp.status_code >= 400:
        unchecked.append(f"เว็บตอบ HTTP {resp.status_code} จึงยังไม่ได้ตรวจหน้าเว็บจริง")

    # --- 2. Headless Chromium render (for React/Vue/Svelte/Next.js) ---
    spa_info: Dict[str, Any] = {"rendered": False, "framework_detected": ""}
    basic = auth_config if isinstance(auth_config, dict) and str(auth_config.get("type") or "").lower().strip() == "basic" else None

    def open_browser(url: str) -> PageBrowser:
        return PageBrowser(url, extra_headers, (str(basic.get("username") or ""), str(basic.get("password") or "")) if basic else None)

    browser = open_browser(final_url)
    openers.append(browser)
    use_browser = scan_profile == "spa_headless" or (scan_profile == "full_web" and needs_browser(html_body))

    def note_browser_calls(info: Dict[str, Any]):
        for call in info.get("xhr_urls") or []:
            if call not in discovered_apis and len(discovered_apis) < 100:
                discovered_apis.append(call)
        for src in info.get("scripts") or []:
            script_urls.setdefault(src, False)

    if use_browser:
        spa_info = browser.open(final_url)
        if spa_info.get("rendered") and spa_info.get("html"):
            html_body = spa_info["html"]
            note_browser_calls(spa_info)
        else:
            unchecked.append("เปิดหน้าเว็บด้วยเบราว์เซอร์จำลองไม่สำเร็จ จึงตรวจได้เฉพาะ HTML เริ่มต้น")

    # --- 3. Transport & TLS / HTTPS Checks ---
    if final_parsed.scheme != "https":
        header_checks.append(
            {
                "header": "HTTPS / TLS Encryption",
                "status": "fail",
                "value": f"ใช้โปรโตคอล {final_parsed.scheme.upper()} (ไม่เข้ารหัส)",
                "recommendation": "เปิดใช้งาน HTTPS (TLS 1.2/1.3) และบังคับ Redirect HTTP -> HTTPS",
            }
        )
        add_finding(
            severity="High",
            category="Transport Security",
            owasp="A02:2021 Cryptographic Failures",
            cwe="CWE-319",
            title="เว็บไซต์ไม่ได้ใช้งาน HTTPS (Cleartext HTTP Transmission)",
            description="การรับส่งข้อมูลผ่าน HTTP ปกติทำให้ข้อมูลสำคัญ เช่น รหัสผ่าน, Session Cookie หรือ Token เสี่ยงต่อการถูกดักฟัง (Man-in-the-Middle)",
            remediation="ติดตั้งใบรับรอง SSL/TLS (เช่น Let's Encrypt หรือ Cloudflare) และตั้งค่า HTTP 301 Redirect ไปยัง HTTPS ทุกเส้นทาง",
            target=final_url,
            evidence=f"Scheme: {final_parsed.scheme}://",
        )
    elif not ssl_valid:
        header_checks.append(
            {
                "header": "SSL/TLS Certificate",
                "status": "fail",
                "value": "ใบรับรอง SSL ไม่ถูกต้องหรือหมดอายุ",
                "recommendation": "ตรวจสอบใบรับรอง SSL/TLS ให้ตรงกับโดเมนและยังไม่หมดอายุ",
            }
        )
        add_finding(
            severity="High",
            category="Transport Security",
            owasp="A02:2021 Cryptographic Failures",
            cwe="CWE-295",
            title="ใบรับรอง SSL/TLS ไม่ผ่านการตรวจสอบ (Invalid / Self-Signed Certificate)",
            description="ใบรับรอง SSL ของเซิร์ฟเวอร์ไม่ถูกต้อง หมดอายุ หรือเป็น Self-Signed ทำให้เบราว์เซอร์แจ้งเตือนและเสี่ยงต่อการถูกปลอมแปลงเซิร์ฟเวอร์",
            remediation="ต่ออายุหรือติดตั้งใบรับรอง SSL จาก Certificate Authority (CA) ที่เชื่อถือได้ และตรวจสอบ Intermediate Chain ให้ครบถ้วน",
            target=final_url,
            evidence=ssl_error_detail[:220],
        )
    else:
        header_checks.append(
            {
                "header": "HTTPS / TLS Encryption",
                "status": "pass",
                "value": "ใช้ HTTPS และใบรับรองถูกต้อง",
                "recommendation": "เข้ารหัสการเชื่อมต่อด้วย HTTPS เรียบร้อยแล้ว",
            }
        )

    def audit_page(final_url: str, headers_lower: Dict[str, str], raw_set_cookies: List[str], html_body: str,
                   header_checks: List[Dict[str, Any]], framework: str):
        """Everything that is checked on each page. header_checks receives the table of header results."""
        final_parsed = urlparse(final_url)

        # --- 4. HTTP Security Headers Audit ---
        # 4.1 CSP
        csp = headers_lower.get("content-security-policy", "")
        if not csp:
            header_checks.append(
                {
                    "header": "Content-Security-Policy (CSP)",
                    "status": "fail",
                    "value": "ไม่พบ Header นี้",
                    "recommendation": "กำหนด Content-Security-Policy เพื่อจำกัดแหล่งที่มาของ Script และป้องกัน XSS",
                }
            )
            add_finding(
                severity="Medium",
                category="Security Headers",
                owasp="A05:2021 Security Misconfiguration",
                cwe="CWE-693",
                title="ไม่พบการกำหนด Content-Security-Policy (CSP) Header",
                description="การไม่ระบุ Content-Security-Policy ทำให้เบราว์เซอร์อนุญาตให้รัน Inline Script หรือโหลด Script จากโดเมนภายนอกได้หากเกิดช่องโหว่ XSS",
                remediation="เพิ่ม HTTP Response Header `Content-Security-Policy: default-src 'self'; object-src 'none'; frame-ancestors 'self'; base-uri 'self'`",
                target=final_url,
                evidence="Missing response header: Content-Security-Policy",
            )
        elif "'unsafe-inline'" in csp or "'unsafe-eval'" in csp or " *" in csp:
            header_checks.append(
                {
                    "header": "Content-Security-Policy (CSP)",
                    "status": "warn",
                    "value": csp[:120],
                    "recommendation": "หลีกเลี่ยงการใช้ 'unsafe-inline', 'unsafe-eval' หรือ Wildcard (*) ใน CSP",
                }
            )
            add_finding(
                severity="Low",
                category="Security Headers",
                owasp="A05:2021 Security Misconfiguration",
                cwe="CWE-693",
                title="นโยบาย Content-Security-Policy (CSP) อนุญาต 'unsafe-inline' หรือ 'unsafe-eval'",
                description="พบการตั้งค่า CSP ที่ยังมีคำสั่ง `'unsafe-inline'` หรือ `'unsafe-eval'` ซึ่งลดทอนประสิทธิภาพในการป้องกัน Cross-Site Scripting (XSS)",
                remediation="เปลี่ยนไปใช้ CSP Nonce หรือ Hash สำหรับ Inline Script และนำ `'unsafe-eval'` ออก",
                target=final_url,
                evidence=csp[:200],
                key=("csp", re.sub(r"'nonce-[^']*'", "", csp)),
            )
        else:
            header_checks.append(
                {
                    "header": "Content-Security-Policy (CSP)",
                    "status": "pass",
                    "value": csp[:120],
                    "recommendation": "ตั้งค่า CSP อย่างรัดกุมแล้ว",
                }
            )

        # 4.2 HSTS
        hsts = headers_lower.get("strict-transport-security", "")
        if final_parsed.scheme == "https":
            if not hsts:
                header_checks.append(
                    {
                        "header": "Strict-Transport-Security (HSTS)",
                        "status": "warn",
                        "value": "ไม่พบ Header นี้",
                        "recommendation": "เพิ่ม Strict-Transport-Security: max-age=31536000; includeSubDomains",
                    }
                )
                add_finding(
                    severity="Low",
                    category="Security Headers",
                    owasp="A05:2021 Security Misconfiguration",
                    cwe="CWE-319",
                    title="ไม่พบ Strict-Transport-Security (HSTS) Header บน HTTPS",
                    description="เว็บไซต์ใช้ HTTPS แต่ไม่ได้ส่ง HSTS Header ทำให้ผู้ใช้ที่เข้าผ่านลิงก์ HTTP ครั้งแรกยังเสี่ยงต่อ SSL Stripping",
                    remediation="ตั้งค่า Header `Strict-Transport-Security: max-age=31536000; includeSubDomains; preload`",
                    target=final_url,
                    evidence="Missing response header: Strict-Transport-Security",
                )
            else:
                header_checks.append(
                    {
                        "header": "Strict-Transport-Security (HSTS)",
                        "status": "pass",
                        "value": hsts[:100],
                        "recommendation": "เปิดใช้งาน HSTS เรียบร้อยแล้ว",
                    }
                )

        # 4.3 Clickjacking (X-Frame-Options / frame-ancestors)
        xfo = headers_lower.get("x-frame-options", "")
        has_frame_ancestors = "frame-ancestors" in csp.lower()
        if not xfo and not has_frame_ancestors:
            header_checks.append(
                {
                    "header": "X-Frame-Options / frame-ancestors",
                    "status": "fail",
                    "value": "ไม่พบการป้องกัน Clickjacking",
                    "recommendation": "กำหนด X-Frame-Options: DENY หรือ SAMEORIGIN",
                }
            )
            add_finding(
                severity="Medium",
                category="Security Headers",
                owasp="A05:2021 Security Misconfiguration",
                cwe="CWE-1021",
                title="ขาดการป้องกัน Clickjacking (ไม่พบ X-Frame-Options หรือ CSP frame-ancestors)",
                description="หน้าเว็บสามารถถูกนำไปฝังใน `<iframe>` บนเว็บไซต์ของผู้โจมตีเพื่อหลอกให้ผู้ใช้คลิกทำรายการโดยไม่รู้ตัว (Clickjacking)",
                remediation="เพิ่ม Header `X-Frame-Options: SAMEORIGIN` (หรือ `DENY`) และกำหนด `frame-ancestors 'self'` ใน CSP",
                target=final_url,
                evidence="Missing X-Frame-Options and CSP frame-ancestors",
            )
        else:
            header_checks.append(
                {
                    "header": "X-Frame-Options / frame-ancestors",
                    "status": "pass",
                    "value": xfo or "CSP frame-ancestors",
                    "recommendation": "มีการป้องกันการฝัง Iframe (Clickjacking) แล้ว",
                }
            )

        # 4.4 X-Content-Type-Options
        xcto = headers_lower.get("x-content-type-options", "")
        if xcto.lower() != "nosniff":
            header_checks.append(
                {
                    "header": "X-Content-Type-Options",
                    "status": "warn",
                    "value": xcto or "ไม่พบ Header นี้",
                    "recommendation": "ตั้งค่า X-Content-Type-Options: nosniff",
                }
            )
            add_finding(
                severity="Low",
                category="Security Headers",
                owasp="A05:2021 Security Misconfiguration",
                cwe="CWE-16",
                title="ไม่พบ Header X-Content-Type-Options: nosniff",
                description="เบราว์เซอร์อาจพยายามเดาประเภทไฟล์เอง (MIME-Sniffing) ซึ่งอาจนำไปสู่การรันโค้ดจากไฟล์ที่อัปโหลด",
                remediation="เพิ่ม HTTP Response Header `X-Content-Type-Options: nosniff`",
                target=final_url,
                evidence="Missing X-Content-Type-Options: nosniff",
            )
        else:
            header_checks.append(
                {
                    "header": "X-Content-Type-Options",
                    "status": "pass",
                    "value": "nosniff",
                    "recommendation": "ป้องกัน MIME-Sniffing เรียบร้อยแล้ว",
                }
            )

        # 4.5 Referrer-Policy & Permissions-Policy
        ref_pol = headers_lower.get("referrer-policy", "")
        perm_pol = headers_lower.get("permissions-policy", "")
        header_checks.append(
            {
                "header": "Referrer-Policy",
                "status": "pass" if ref_pol else "warn",
                "value": ref_pol or "ไม่พบ Header นี้",
                "recommendation": "แนะนำ strict-origin-when-cross-origin หรือ no-referrer",
            }
        )
        header_checks.append(
            {
                "header": "Permissions-Policy",
                "status": "pass" if perm_pol else "warn",
                "value": (perm_pol[:90] if perm_pol else "ไม่พบ Header นี้"),
                "recommendation": "แนะนำจำกัดสิทธิ์ Browser API เช่น camera=(), microphone=(), geolocation=()",
            }
        )

        # 4.6 Server Version / Technology Fingerprint Disclosure
        leaked_tech = []
        for h_name in ("server", "x-powered-by", "x-aspnet-version", "x-aspnetmvc-version", "x-generator"):
            val = headers_lower.get(h_name, "")
            if val and re.search(r"\d+\.\d+", val):
                leaked_tech.append(f"{h_name}: {val}")
        if leaked_tech:
            add_finding(
                severity="Low",
                category="Information Disclosure",
                owasp="A05:2021 Security Misconfiguration",
                cwe="CWE-200",
                title="เซิร์ฟเวอร์เปิดเผยหมายเลขเวอร์ชันของซอฟต์แวร์ใน HTTP Headers",
                description="การเปิดเผยชื่อและหมายเลขเวอร์ชันของ Web Server หรือ Framework ช่วยให้ผู้โจมตีค้นหา CVE ที่จำเพาะเจาะจงกับเวอร์ชันนั้นได้ง่ายขึ้น",
                remediation="ปิดการแสดงเลขเวอร์ชันใน Web Server (เช่น `server_tokens off;` ใน Nginx หรือ `app.disable('x-powered-by')` ใน Express)",
                target=final_url,
                evidence="; ".join(leaked_tech),
            )

        # --- 6. Cookie & Session Security Audit ---
        for sc in raw_set_cookies:
            if not sc:
                continue
            cookie_name = sc.split("=", 1)[0].strip()
            sc_lower = sc.lower()
            missing_flags = []
            if "httponly" not in sc_lower:
                missing_flags.append("HttpOnly")
            if final_parsed.scheme == "https" and "secure" not in sc_lower:
                missing_flags.append("Secure")
            if "samesite" not in sc_lower:
                missing_flags.append("SameSite")

            if missing_flags:
                is_session_like = any(k in cookie_name.lower() for k in ("sess", "token", "jwt", "auth", "sid", "user"))
                add_finding(
                    severity="Medium" if is_session_like else "Low",
                    category="Cookie & Session Security",
                    owasp="A07:2021 Identification and Authentication Failures",
                    cwe="CWE-614",
                    title=f"คุกกี้ `{cookie_name}` ขาดคุณสมบัติความปลอดภัย ({', '.join(missing_flags)})",
                    description=f"คุกกี้ `{cookie_name}` ถูกตั้งค่าโดยไม่มีแฟล็ก {', '.join(missing_flags)} ทำให้เสี่ยงต่อการถูกอ่านด้วย JavaScript (XSS) หรือถูกส่งผ่านช่องทางที่ไม่ปลอดภัย",
                    remediation=f"ตั้งค่าคุกกี้โดยระบุ `HttpOnly; Secure; SameSite=Lax` (หรือ `Strict` สำหรับ Session Cookie)",
                    target=final_url,
                    evidence=sc[:180],
                    key=("cookie", cookie_name, tuple(missing_flags)),
                )

        # --- 7. DOM, Forms, Mixed Content, SRI & Client-Side JS Bundle Audit ---
        soup = BeautifulSoup(html_body, "html.parser")

        # 7.1 Mixed Content on HTTPS page
        if final_parsed.scheme == "https":
            mixed_resources = []
            for tag, attr in (("script", "src"), ("iframe", "src"), ("link", "href"), ("img", "src")):
                for el in soup.find_all(tag):
                    val = (el.get(attr) or "").strip()
                    if val.startswith("http://"):
                        mixed_resources.append(f"<{tag} {attr}=\"{val}\">")
            if mixed_resources:
                add_finding(
                    severity="Medium",
                    category="Transport Security",
                    owasp="A02:2021 Cryptographic Failures",
                    cwe="CWE-311",
                    title="ตรวจพบ Mixed Content (โหลดทรัพยากรผ่าน HTTP บนหน้าเว็บ HTTPS)",
                    description="หน้าเว็บ HTTPS มีการเรียกโหลด Script, Iframe หรือทรัพยากรผ่าน `http://` ซึ่งอาจถูกบล็อกโดยเบราว์เซอร์หรือถูกดัดแปลงระหว่างทาง",
                    remediation="เปลี่ยน URL ของทรัพยากรทั้งหมดให้เป็น `https://`",
                    target=final_url,
                    evidence=", ".join(mixed_resources[:3]),
                )

        # 7.2 External Scripts without Subresource Integrity (SRI)
        external_no_sri = []
        for s_tag in soup.find_all("script"):
            src = (s_tag.get("src") or "").strip()
            if not src:
                continue
            full_src = urljoin(final_url, src)
            src_parsed = urlparse(full_src)
            if src_parsed.netloc and src_parsed.netloc != final_parsed.netloc:
                if not s_tag.get("integrity") and full_src not in external_scripts_seen:
                    external_scripts_seen.add(full_src)
                    external_no_sri.append(full_src)
            elif src_parsed.netloc == final_parsed.netloc:
                script_urls.setdefault(full_src, False)
        for l_tag in soup.find_all("link", rel="modulepreload", href=True):
            full_src = urljoin(final_url, l_tag["href"].strip())
            if urlparse(full_src).netloc == final_parsed.netloc:
                script_urls.setdefault(full_src, False)

        if external_no_sri:
            add_finding(
                severity="Low",
                category="Supply Chain & Client Integrity",
                owasp="A08:2021 Software and Data Integrity Failures",
                cwe="CWE-829",
                title=f"โหลด JavaScript จากภายนอก ({len(external_no_sri)} ไฟล์) โดยไม่ระบุ Subresource Integrity (SRI)",
                description="การโหลดสคริปต์จาก CDN หรือโดเมนภายนอกโดยไม่มีแอตทริบิวต์ `integrity` ทำให้หาก CDN ถูกเจาะ ผู้โจมตีจะสามารถรันโค้ดอันตรายบนเว็บได้ทันที",
                remediation="เพิ่ม `integrity=\"sha384-...\" crossorigin=\"anonymous\"` ให้กับ `<script>` ที่โหลดจาก CDN ภายนอก",
                target=final_url,
                evidence=external_no_sri[0],
            )

        # 7.3 Forms Security (Insecure HTTP action, missing CSRF on POST, password autocomplete)
        for idx, form in enumerate(soup.find_all("form"), 1):
            action = (form.get("action") or "").strip()
            method = (form.get("method") or "GET").upper().strip()
            full_action = urljoin(final_url, action) if action else final_url
            inputs = form.find_all(["input", "textarea", "select"])
            input_names = [(inp.get("name") or inp.get("id") or "").lower() for inp in inputs]
            has_password = any((inp.get("type") or "").lower() == "password" for inp in inputs)
            has_csrf = any(any(k in nm for k in ("csrf", "xsrf", "token", "_token", "authenticity")) for nm in input_names)

            discovered_forms.append(
                {
                    "page": final_url,
                    "action": full_action,
                    "method": method,
                    "inputs_count": len(inputs),
                    "has_password": has_password,
                    "has_csrf_field": has_csrf,
                }
            )

            if full_action.startswith("http://") and final_parsed.scheme == "https":
                add_finding(
                    severity="High",
                    category="Form & Authentication Security",
                    owasp="A02:2021 Cryptographic Failures",
                    cwe="CWE-319",
                    title="พบฟอร์มที่ส่งข้อมูลไปยังปลายทาง HTTP ที่ไม่เข้ารหัส",
                    description="ฟอร์มบนหน้า HTTPS มีการตั้งค่า `action` ส่งข้อมูลออกไปที่ `http://` ทำให้ข้อมูลที่ผู้ใช้กรอกถูกส่งแบบไม่เข้ารหัส",
                    remediation="แก้ไข `action` ของ `<form>` ให้ชี้ไปยัง `https://` เสมอ",
                    target=final_url,
                    evidence=f"<form method=\"{method}\" action=\"{full_action}\">",
                )

            if has_password and method == "GET":
                add_finding(
                    severity="Critical",
                    category="Form & Authentication Security",
                    owasp="A07:2021 Identification and Authentication Failures",
                    cwe="CWE-598",
                    title="ฟอร์มรหัสผ่านใช้ HTTP GET ทำให้รหัสผ่านหลุดไปอยู่ใน URL Query String",
                    description="พบช่องกรอกรหัสผ่าน (`type=\"password\"`) อยู่ใน `<form method=\"GET\">` ซึ่งจะทำให้รหัสผ่านปรากฏใน URL, Browser History และ Server Access Logs",
                    remediation="เปลี่ยน `<form method=\"POST\">` สำหรับฟอร์มเข้าสู่ระบบหรือฟอร์มที่มีข้อมูลสำคัญทั้งหมด",
                    target=final_url,
                    evidence=f"Form #{idx} action={full_action} method=GET with password input",
                    key=("password-get", action or tuple(input_names)),
                )

            if method == "POST" and not has_csrf and not framework:
                add_finding(
                    severity="Low",
                    category="CSRF Protection",
                    owasp="A01:2021 Broken Access Control",
                    cwe="CWE-352",
                    title="พบฟอร์ม POST ที่ไม่มีฟิลด์ Anti-CSRF Token ใน HTML",
                    description="ฟอร์มแบบ `<form method=\"POST\">` ไม่มีฟิลด์ซ่อนสำหรับตรวจสอบ CSRF Token ซึ่งอาจเสี่ยงต่อ Cross-Site Request Forgery หากใช้ Cookie-based Session",
                    remediation="เพิ่ม Anti-CSRF Token ในฟอร์ม หรือใช้ `SameSite=Strict/Lax` คู่กับการส่ง Custom Headerผ่าน Fetch/XHR",
                    target=final_url,
                    evidence=f"<form method=\"POST\" action=\"{full_action}\">",
                    key=("csrf", action or tuple(input_names)),
                )

        if "ASVS" in std_key:
            # OWASP ASVS 4.0.3 (Level 2) Specific Checks
            cc_val = headers_lower.get("cache-control", "")
            if "no-store" not in cc_val.lower():
                header_checks.append(
                    {
                        "header": "Cache-Control (ASVS V8.3.4)",
                        "status": "warn",
                        "value": cc_val or "ไม่พบ Header นี้",
                        "recommendation": "กำหนด Cache-Control: no-store, max-age=0 สำหรับหน้าเว็บหรือ API ที่มีข้อมูลผู้ใช้",
                    }
                )
                add_finding(
                    severity="Low",
                    category="ASVS V8 Data Protection",
                    owasp="ASVS V8.3.4 / V14.4.7",
                    cwe="CWE-525",
                    title="ไม่ได้กำหนด Cache-Control: no-store ตามเกณฑ์ OWASP ASVS 4.0.3",
                    description="การไม่ระบุ `Cache-Control: no-store` อาจทำให้เบราว์เซอร์หรือ Shared Proxy บันทึกหน้าเว็บที่มีข้อมูลสำคัญไว้ใน Local Cache",
                    remediation="ตั้งค่า Header `Cache-Control: no-store, no-cache, must-revalidate, max-age=0`",
                    target=final_url,
                    evidence=f"Cache-Control: {cc_val or 'Missing'}",
                )
            else:
                header_checks.append(
                    {
                        "header": "Cache-Control (ASVS V8.3.4)",
                        "status": "pass",
                        "value": cc_val,
                        "recommendation": "ป้องกันการแคชข้อมูลสำคัญตามเกณฑ์ ASVS แล้ว",
                    }
                )

            coop_val = headers_lower.get("cross-origin-opener-policy", "")
            corp_val = headers_lower.get("cross-origin-resource-policy", "")
            if not coop_val or not corp_val:
                header_checks.append(
                    {
                        "header": "COOP / CORP Isolation (ASVS V14.4)",
                        "status": "warn",
                        "value": f"COOP: {coop_val or 'Missing'}, CORP: {corp_val or 'Missing'}",
                        "recommendation": "กำหนด Cross-Origin-Opener-Policy: same-origin และ Cross-Origin-Resource-Policy: same-origin",
                    }
                )
                add_finding(
                    severity="Low",
                    category="ASVS V14 Configuration",
                    owasp="ASVS V14.4.5 / V14.4.6",
                    cwe="CWE-693",
                    title="ขาด Cross-Origin Isolation Headers (COOP / CORP) ตามเกณฑ์เชิงลึก ASVS 4.0.3",
                    description="ไม่พบ `Cross-Origin-Opener-Policy` หรือ `Cross-Origin-Resource-Policy` ซึ่งช่วยป้องกันการโจมตีระดับโปรเซสของเบราว์เซอร์ (Spectre / Cross-Window Leaks)",
                    remediation="เพิ่ม Header `Cross-Origin-Opener-Policy: same-origin` และ `Cross-Origin-Resource-Policy: same-origin`",
                    target=final_url,
                    evidence=f"COOP={coop_val or 'none'}, CORP={corp_val or 'none'}",
                )

            unsafe_blank_links = []
            for a_el in soup.find_all("a", target="_blank"):
                rel_val = " ".join(a_el.get("rel") or []) if isinstance(a_el.get("rel"), list) else str(a_el.get("rel") or "")
                if "noopener" not in rel_val.lower() and "noreferrer" not in rel_val.lower():
                    unsafe_blank_links.append(a_el.get("href") or "target=_blank")
            if unsafe_blank_links:
                add_finding(
                    severity="Low",
                    category="ASVS V14 Client Integrity",
                    owasp="ASVS V14.2.2",
                    cwe="CWE-1022",
                    title=f"พบลิงก์ `target=\"_blank\"` ({len(unsafe_blank_links)} จุด) ที่ไม่ระบุ `rel=\"noopener\"` (Reverse Tabnabbing)",
                    description="การเปิดแท็บใหม่ด้วย `target=\"_blank\"` โดยไม่มี `rel=\"noopener noreferrer\"` อาจทำให้หน้าเว็บปลายทางเข้าถึง `window.opener` ได้บนเบราว์เซอร์รุ่นเก่า",
                    remediation="เพิ่ม `rel=\"noopener noreferrer\"` ให้กับลิงก์ที่เปิดแท็บใหม่ทั้งหมด",
                    target=final_url,
                    evidence=str(unsafe_blank_links[0])[:160],
                    key="blank-target",
                )

        if "CWE" in std_key:
            # CWE Top 25 Specific Web & DOM Checks
            unrestricted_file_inputs = []
            for f_inp in soup.find_all("input", {"type": "file"}):
                if not (f_inp.get("accept") or "").strip():
                    unrestricted_file_inputs.append(f_inp.get("name") or f_inp.get("id") or "<input type='file'>")
            if unrestricted_file_inputs:
                add_finding(
                    severity="Medium",
                    category="File Upload Validation",
                    owasp="CWE Top 25 (#10 CWE-434)",
                    cwe="CWE-434",
                    title="พบช่องอัปโหลดไฟล์ `<input type=\"file\">` ที่ไม่จำกัดนามสกุลไฟล์ (`accept` attribute)",
                    description="ฟอร์มอัปโหลดไฟล์ไม่ได้กำหนดแอตทริบิวต์ `accept` เพื่อจำกัดประเภทไฟล์ฝั่ง Client และต้องตรวจสอบ Magic Bytes / Whitelist นามสกุลไฟล์ที่ฝั่ง Server เพื่อป้องกันการอัปโหลด Web Shell",
                    remediation="กำหนด `accept=\".pdf,.png,.jpg\"` ที่ฝั่ง Frontend และตรวจสอบ MIME Type + นามสกุลไฟล์ด้วย Whitelist ที่ฝั่ง Backend เสมอ",
                    target=final_url,
                    evidence=f"Unrestricted file input: {', '.join(unrestricted_file_inputs[:3])}",
                )

            ssrf_or_traversal_params = []
            for qk, _ in parse_qsl(final_parsed.query, keep_blank_values=True):
                if any(p in qk.lower() for p in ("file", "path", "doc", "template", "dir", "folder")):
                    ssrf_or_traversal_params.append(("CWE-22 Path Traversal", "CWE-22", qk))
                elif any(p in qk.lower() for p in ("url", "uri", "webhook", "callback", "proxy", "fetch", "target")):
                    ssrf_or_traversal_params.append(("CWE-918 SSRF", "CWE-918", qk))
            for cat_lbl, cwe_code, param_nm in ssrf_or_traversal_params:
                add_finding(
                    severity="Medium",
                    category=cat_lbl,
                    owasp=f"CWE Top 25 ({cwe_code})",
                    cwe=cwe_code,
                    title=f"พบพารามิเตอร์ `{param_nm}` ที่เป็นจุดรับค่าไฟล์หรือ URL ({cat_lbl} Attack Surface)",
                    description=f"พารามิเตอร์ `{param_nm}` บน URL มีลักษณะใช้ระบุตำแหน่งไฟล์หรือ URL ปลายทาง ซึ่งติดอันดับ CWE Top 25 ที่ต้องมีการกรอง Path Traversal (`../`) และ SSRF Internal IP",
                    remediation="ห้ามนำค่าจากพารามิเตอร์ไปเปิดไฟล์หรือยิง HTTP Request โดยตรง ให้ใช้ ID อ้างอิงจากฐานข้อมูล หรือตรวจสอบด้วย Whitelist อย่างเข้มงวด",
                    target=final_url,
                    evidence=f"Query parameter: ?{param_nm}=...",
                )

    entry_url = spa_info.get("url") or final_url
    raw_set_cookies = resp.raw.headers.getlist("Set-Cookie") if hasattr(getattr(resp.raw, "headers", None), "getlist") else []
    audit_page(entry_url, headers_lower, raw_set_cookies, html_body, header_checks, spa_info.get("framework_detected") or "")

    # --- 5. CORS Misconfiguration Probe ---
    try:
        evil_origin = "https://evil.scanner.invalid"
        cors_resp = session.get(
            final_url,
            headers={**extra_headers, "Origin": evil_origin},
            timeout=6,
            verify=False,
        )
        acao = (cors_resp.headers.get("Access-Control-Allow-Origin") or "").strip()
        acac = (cors_resp.headers.get("Access-Control-Allow-Credentials") or "").strip().lower()
        if acao == evil_origin and acac == "true":
            header_checks.append(
                {
                    "header": "CORS Policy",
                    "status": "fail",
                    "value": f"Allow-Origin สะท้อน {evil_origin} + Allow-Credentials: true",
                    "recommendation": "ตรวจสอบ Origin กับ Whitelist ที่อนุญาตเท่านั้น",
                }
            )
            add_finding(
                severity="Critical",
                category="CORS Misconfiguration",
                owasp="A01:2021 Broken Access Control",
                cwe="CWE-942",
                title="ตั้งค่า CORS อันตราย: สะท้อน Origin แปลกปลอมพร้อมอนุญาต Credentials",
                description="เซิร์ฟเวอร์ตอบกลับ `Access-Control-Allow-Origin` ตาม Origin ใดๆ ที่ส่งเข้าไป พร้อมกับ `Access-Control-Allow-Credentials: true` ทำให้เว็บไซต์ภายนอกสามารถขโมยข้อมูลผู้ใช้ที่ล็อกอินอยู่ได้ทันที",
                remediation="กำหนด Whitelist ของโดเมนที่อนุญาตอย่างชัดเจน และห้ามสะท้อนค่า `Origin` จาก Request Header โดยไม่ตรวจสอบ",
                target=final_url,
                evidence=f"Access-Control-Allow-Origin: {acao}, Access-Control-Allow-Credentials: {acac}",
            )
        elif acao == "*":
            header_checks.append(
                {
                    "header": "CORS Policy",
                    "status": "warn",
                    "value": "Access-Control-Allow-Origin: *",
                    "recommendation": "หากเป็น API ภายใน ควรจำกัดเฉพาะโดเมนของ Frontend ที่ใช้งานจริง",
                }
            )
        else:
            header_checks.append(
                {
                    "header": "CORS Policy",
                    "status": "pass",
                    "value": acao or "จำกัดเฉพาะเว็บเดียวกัน (Same-Origin)",
                    "recommendation": "ไม่พบการเปิด CORS แบบไม่ปลอดภัย",
                }
            )
    except Exception:
        pass

    # --- 5.2 Hardcoded Secrets & API Routes in HTML and Same-Origin JS Bundles ---
    api_route_regex = re.compile(r"""['"`](/(?:api|v1|v2|v3|graphql|auth|admin|users|orders)[a-zA-Z0-9_\-/]*?)['"`]""")
    review = SystemReview()

    def scan_text(src_label: str, content_blob: str):
        if crawls:
            review.read(src_label, content_blob)
        # Extract API routes referenced in frontend code
        for m in api_route_regex.finditer(content_blob):
            route_path = m.group(1)
            if len(route_path) > 3 and not route_path.endswith((".png", ".jpg", ".svg", ".css", ".js")):
                entry = f"GET {urljoin(base_origin, route_path)}"
                if entry not in discovered_apis and len(discovered_apis) < 100:
                    discovered_apis.append(entry)

        # Scan for hardcoded secrets
        for sec_name, pattern, cwe_id, sev in SECRET_PATTERNS:
            m = re.search(pattern, content_blob)
            if m:
                matched_val = m.group(0)
                masked = matched_val[:8] + "..." + matched_val[-4:] if len(matched_val) > 14 else matched_val
                add_finding(
                    severity=sev,
                    category="Secret & Credential Exposure",
                    owasp="A02:2021 Cryptographic Failures",
                    cwe=cwe_id,
                    title=f"ตรวจพบ {sec_name} ฝังอยู่ในโค้ดฝั่ง Client / HTML",
                    description=f"พบกุญแจความลับหรือ Token ({sec_name}) ถูกส่งมาในไฟล์ HTML หรือ JavaScript Bundle ซึ่งผู้ใช้ทุกคนสามารถเปิดดูผ่าน DevTools ได้",
                    remediation="ทำการ Revoke กุญแจดังกล่าวทันที และย้ายการเรียก API ที่ต้องใช้ Secret Key ไปไว้ที่ฝั่ง Backend Server เท่านั้น",
                    target=src_label,
                    evidence=masked,
                    key=("secret", sec_name, matched_val),
                )

    unread_scripts = set()
    later_scripts: Dict[str, None] = {}  # parts of the app that its scripts name, for pages that the scan could not open

    def read_later_scripts():
        """Reads those parts too: they show what the pages behind the sign-in do."""
        todo = [u for u in later_scripts if u not in script_urls]

        def load(u: str) -> Optional[str]:
            if time.time() - t0 > MAX_CRAWL_SECONDS:
                return None
            try:
                r = session.get(u, timeout=6, verify=False)
                return r.text if r.status_code == 200 and "html" not in (r.headers.get("Content-Type") or "").lower() else ""
            except Exception:
                return None
        with ThreadPoolExecutor(PAGES_AT_ONCE) as pool:
            for u, text in zip(todo[:MAX_LATER_SCRIPTS], pool.map(load, todo[:MAX_LATER_SCRIPTS])):
                if text:
                    scripts_analyzed.append(u)
                    scan_text(u, text)
                elif text is None:
                    review.missed_scripts += 1
        review.missed_scripts += len(todo[MAX_LATER_SCRIPTS:])

    def read_new_scripts():
        """Reads the site's scripts that no earlier page has shown."""
        for js_url in [u for u, done in script_urls.items() if not done]:
            if len(scripts_analyzed) + len(unread_scripts) >= (MAX_SCRIPTS if crawls else 6) or time.time() - t0 > MAX_CRAWL_SECONDS:
                return
            script_urls[js_url] = True
            try:
                js_res = session.get(js_url, timeout=6, verify=False)
                if js_res.status_code in (404, 410):
                    continue
                if js_res.status_code != 200 or len(js_res.text) >= 10_000_000:
                    unread_scripts.add(js_url)
                    continue
                scripts_analyzed.append(js_url)
                scan_text(js_url, js_res.text)
                later_scripts.update(dict.fromkeys(lazy_scripts(js_url, js_res.text)))
                if use_browser and "/node_modules/" not in js_url:
                    app_routes.extend(script_routes(js_res.text))
            except Exception:
                unread_scripts.add(js_url)
                continue
            try:
                # Check if source map (.map) is publicly exposed
                if crawls:
                    map_url = js_url + ".map"
                    map_res = session.head(map_url, timeout=4, verify=False)
                    if map_res.status_code == 200 and "html" not in (map_res.headers.get("Content-Type") or "").lower():
                        add_finding(
                            severity="Low",
                            category="Information Disclosure",
                            owasp="A05:2021 Security Misconfiguration",
                            cwe="CWE-540",
                            title="เปิดเผยไฟล์ JavaScript Source Map (.js.map) บน Production",
                            description="ไฟล์ `.js.map` สามารถเข้าถึงได้จากภายนอก ทำให้ผู้โจมตีสามารถถอดรหัสโครงสร้าง Source Code ต้นฉบับของ Frontend ได้ทั้งหมด",
                            remediation="ปิดการสร้างหรือบล็อกการเข้าถึงไฟล์ `*.map` บน Production Web Server",
                            target=map_url,
                            evidence=f"HTTP 200 on {map_url}",
                            key="source-map",
                        )
            except Exception:
                pass

    # --- 8. Sensitive Path & Manifest Probing (with Soft-404 Baseline Detection) ---
    if crawls:
        baseline_404_len = -1
        baseline_404_text = ""
        try:
            b404 = session.get(urljoin(base_origin, f"/__spectra_nonexistent_{uuid.uuid4().hex[:8]}__"), timeout=5, verify=False)
            baseline_404_len = len(b404.text or "")
            baseline_404_text = (b404.text or "")[:300]
        except Exception:
            pass

        sensitive_probes = [
            ("/.env", "Critical", "CWE-538", "ไฟล์ตัวแปรสภาพแวดล้อม (/.env) เปิดให้เข้าถึงจากภายนอก", "DB_PASSWORD", "บล็อกการเข้าถึงไฟล์ที่ขึ้นต้นด้วยจุด (`.env`, `.git`) ใน Web Server ทันที"),
            ("/.git/config", "Critical", "CWE-538", "โฟลเดอร์ Git Repository (/.git/config) เปิดให้ดาวน์โหลดจากภายนอก", "[core]", "บล็อกการเข้าถึง `/.git` ใน Nginx/Apache และลบโฟลเดอร์ `.git` ออกจาก Production"),
            ("/swagger.json", "Info", "CWE-200", "ตรวจพบเอกสาร OpenAPI / Swagger Specification เปิดสาธารณะ (/swagger.json)", "\"paths\"", "หากไม่ใช่ Public API ควรจำกัดสิทธิ์การเข้าถึงหน้า Swagger/OpenAPI เฉพาะเครือข่ายภายใน"),
            ("/openapi.json", "Info", "CWE-200", "ตรวจพบเอกสาร OpenAPI Specification เปิดสาธารณะ (/openapi.json)", "\"openapi\"", "หากไม่ใช่ Public API ควรจำกัดสิทธิ์การเข้าถึงหน้า OpenAPI เฉพาะผู้ดูแลระบบ"),
            ("/actuator/env", "Critical", "CWE-200", "Spring Boot Actuator (/actuator/env) เปิดเผยข้อมูล Environment สู่สาธารณะ", "propertySources", "ปิด Spring Boot Actuator Endpoints บน Production หรือบังคับ Authentication"),
            ("/phpinfo.php", "High", "CWE-200", "ตรวจพบหน้า phpinfo.php เปิดเผยโครงสร้างเซิร์ฟเวอร์", "phpinfo()", "ลบไฟล์ `phpinfo.php` ออกจากเซิร์ฟเวอร์ Production"),
        ]

        for probe_path, sev, cwe_id, title_th, must_contain, remed_th in sensitive_probes:
            probe_url = urljoin(base_origin, probe_path)
            try:
                p_res = session.get(probe_url, timeout=4, allow_redirects=False, verify=False)
                body_sample = p_res.text or ""
                is_soft_404 = (
                    baseline_404_len > 0
                    and abs(len(body_sample) - baseline_404_len) < 60
                    and body_sample[:120] == baseline_404_text[:120]
                )
                if p_res.status_code == 200 and not is_soft_404 and must_contain.lower() in body_sample.lower():
                    add_finding(
                        severity=sev,
                        category="Sensitive File & Endpoint Exposure",
                        owasp="A05:2021 Security Misconfiguration",
                        cwe=cwe_id,
                        title=title_th,
                        description=f"สามารถเข้าถึง `{probe_path}` ได้โดยไม่ต้องยืนยันตัวตน (HTTP 200) และพบเนื้อหาสำคัญภายในไฟล์",
                        remediation=remed_th,
                        target=probe_url,
                        evidence=f"HTTP 200 OK on {probe_url} (matched '{must_contain}')",
                    )
            except Exception:
                pass

    # --- 9. Open and check the site's other pages ---
    pages_checked = 1 if resp.status_code < 400 else 0
    not_checked: List[Dict[str, str]] = []
    app_routes: List[str] = []
    queue = PageQueue(final_url, hash_routes=use_browser)
    has_login = any(k for k in (auth_config or {}) if k != "type" and auth_config.get(k))

    scan_text(entry_url, html_body)
    read_new_scripts()

    if crawls:
        queue.first_visit(entry_url)
        queue.add(entry_url, page_links(html_body))
        first_links = len(queue.waiting)
        left_site = urlparse(raw_url).netloc != urlparse(final_url).netloc
        starts_at_login = (left_site and is_login_url(final_url)) or (
            has_password_field(html_body) and (is_login_url(entry_url) or first_links <= 3)
        )
        if starts_at_login:
            unchecked.append(
                "ข้อมูลเข้าสู่ระบบที่ใส่ไว้ใช้ไม่ได้ เว็บยังแสดงหน้าเข้าสู่ระบบ" if has_login
                else "หน้าแรกเป็นหน้าเข้าสู่ระบบ จึงยังไม่ได้ตรวจหน้าหลังเข้าสู่ระบบ"
            )
        queue.add(final_url, [(u, "") for u in sitemap_pages(session, base_origin)])
        queue.add(final_url, [(u, "") for u in app_routes])

        def sent_home(asked: str, got: str) -> bool:
            """Sites send visitors who may not see a page to their first page. /home and /index.html are that page."""
            return urlparse(got).netloc == final_parsed.netloc and (queue.same_page(got, entry_url) or queue.same_page(got, base_origin)) and not queue.same_page(asked, got) \
                and not is_login_url(asked) and not is_home_url(asked)

        opened, stop_reason, needs_login = 1, "", 0
        opener = PageOpener(session, final_url, use_browser, lambda: open_browser(final_url), queue.is_known)
        openers.append(opener)
        while True:
            while queue.waiting and not stop_reason and not opener.full:
                if opened >= max_pages:
                    stop_reason = f"ตั้งไว้สูงสุด {max_pages} หน้า"
                elif time.time() - t0 > MAX_CRAWL_SECONDS:
                    stop_reason = "หมดเวลา"
                else:
                    opener.open(queue.waiting.popleft())
                    opened += 1
            if not opener.pending:
                break
            url, page = opener.next()
            entry: Dict[str, Any] = {"url": url, "status_code": None}
            problem, framework = page.get("problem", ""), ""
            if not problem:
                moved = not queue.same_page(page["url"], url)
                if page.get("risky"):
                    queue.skipped_risky.append(url)
                    continue
                if (moved or page.get("offsite")) and is_login_url(page["url"]) and not is_login_url(url):
                    problem = NEEDS_LOGIN
                elif sent_home(url, page["url"]):
                    problem = SENT_HOME
                elif page.get("offsite") or (moved and not queue.first_visit(page["url"])):
                    continue  # another site, or a page that has its own turn
                else:
                    entry.update(url=page["url"], status_code=page["status"], latency_ms=page["latency_ms"],
                                 content_type=page["headers"].get("Content-Type", ""), size_bytes=page["size"])
                    if page["status"] in (401, 403):
                        problem = NEEDS_LOGIN
                    elif page["status"] == 429:
                        problem = "HTTP 429"
                        stop_reason = TOO_MANY_REQUESTS
                    elif page["status"] in (404, 410) or (page["status"] < 400 and not page["is_html"]):
                        crawled_pages.append(entry)  # a broken link or a file: no page to check
                        continue
                    elif page["status"] >= 400:
                        problem = f"HTTP {page['status']}"
                    elif page["cut"]:
                        problem = "หน้าใหญ่เกินไป"

            shown = page.get("shown")
            if not problem and shown is not None:
                if not shown.get("rendered"):
                    problem = "เบราว์เซอร์จำลองเปิดไม่ได้"
                elif not queue.same_page(shown["url"], url) and not queue.same_page(shown["url"], page["url"]):
                    if is_login_url(shown["url"]) and not is_login_url(url):
                        problem = NEEDS_LOGIN
                    elif sent_home(url, shown["url"]):
                        problem = SENT_HOME
                    elif urlparse(shown["url"]).netloc != final_parsed.netloc or not queue.first_visit(shown["url"]):
                        continue
                if not problem:
                    page["html"], page["url"], framework = shown["html"], shown["url"], shown.get("framework_detected") or "SPA"
                    entry["url"] = page["url"]
                    note_browser_calls(shown)

            crawled_pages.append(entry)
            if problem:
                entry["problem"] = problem
                needs_login += problem in (NEEDS_LOGIN, SENT_HOME)
                not_checked.append({"url": url, "reason": problem})
                continue
            pages_checked += 1
            audit_page(page["url"], {k.lower(): v for k, v in page["headers"].items()}, page["cookies"], page["html"], [], framework)
            scan_text(page["url"], page["html"])
            queue.add(page["url"], page_links(page["html"]))
            read_new_scripts()
            if app_routes:
                queue.add(final_url, [(u, "") for u in app_routes])
                app_routes.clear()

        if queue.waiting:
            unchecked.append(f"ยังมีหน้าที่ไม่ได้ตรวจอย่างน้อย {len(queue.waiting)} หน้า ({stop_reason})")
        if needs_login:
            unchecked.append(f"มี {needs_login} หน้าที่ต้องเข้าสู่ระบบหรือไม่มีสิทธิ์เปิด จึงยังไม่ได้ตรวจ")
        if len(not_checked) > needs_login:
            unchecked.append(f"เปิดไม่สำเร็จ {len(not_checked) - needs_login} หน้า")
        if use_browser and not starts_at_login and pages_checked == 1 and not not_checked and not queue.waiting and has_buttons(html_body):
            unchecked.append("เว็บเป็นแอปหน้าเดียวที่ไม่มีลิงก์ไปหน้าอื่น จึงตรวจได้เฉพาะหน้าจอแรก หน้าจอที่ต้องกดปุ่มยังไม่ได้ตรวจ")
        left_scripts = len(unread_scripts) + sum(not done for done in script_urls.values())
        if left_scripts:
            unchecked.append(f"ยังไม่ได้อ่านไฟล์ JavaScript {left_scripts} ไฟล์")
        if stop_reason != TOO_MANY_REQUESTS:
            read_later_scripts()
        review.read_addresses(queue.known_addresses())
        if review.card_field_without_gateway:
            add_finding(
                severity="Medium",
                category="Payment Security",
                owasp="A04:2021 Insecure Design",
                cwe="CWE-359",
                title="หน้าเว็บรับหมายเลขบัตรเองโดยไม่พบ Payment Gateway",
                description="พบช่องกรอกหมายเลขบัตรหรือรหัส CVV บนหน้าเว็บ แต่ไม่พบผู้ให้บริการรับชำระเงินที่รู้จัก ถ้าเว็บรับหรือเก็บข้อมูลบัตรเอง จะต้องผ่านมาตรฐาน PCI DSS และเสี่ยงต่อการรั่วไหลของข้อมูลบัตร",
                remediation="ใช้ช่องกรอกบัตรหรือหน้าชำระเงินของ Payment Gateway ที่ผ่าน PCI DSS เพื่อไม่ให้ข้อมูลบัตรผ่าน Server ของเว็บ",
                target=review.card_field_without_gateway,
                evidence="Card number / CVV input without a known payment provider",
            )
    coverage = {
        "checked": pages_checked,
        "max_pages": max_pages if crawls else 1,
        "first_page_only": not crawls,
        "waiting": len(queue.waiting),
        "sampled_out": queue.sampled_out,
        "skipped_risky": queue.skipped_risky[:50],
        "not_checked": not_checked[:50],
    }

    # --- 9.1 Safe Reflection & Open Redirect Probe, on the parameters of the address that the user gave ---
    if crawls:

        # Safe Reflection & Open Redirect Probe on query parameters
        query_pairs = parse_qsl(final_parsed.query, keep_blank_values=True)
        redirect_param_names = {"next", "redirect", "url", "return", "returnurl", "return_to", "goto", "dest", "continue"}
        canary = f"SpectraProbe{uuid.uuid4().hex[:6]}"
        for q_key, _ in query_pairs[:4]:
            if q_key.lower() in redirect_param_names:
                test_q = dict(query_pairs)
                test_q[q_key] = "https://evil.scanner.invalid"
                probe_u = urlunparse(final_parsed._replace(query=urlencode(test_q)))
                try:
                    r_res = session.get(probe_u, timeout=5, allow_redirects=False, verify=False)
                    loc = (r_res.headers.get("Location") or "").strip()
                    if r_res.status_code in (301, 302, 303, 307, 308) and loc.startswith("https://evil.scanner.invalid"):
                        add_finding(
                            severity="High",
                            category="Open Redirect",
                            owasp="A01:2021 Broken Access Control",
                            cwe="CWE-601",
                            title=f"ตรวจพบช่องโหว่ Open Redirect ที่พารามิเตอร์ `{q_key}`",
                            description=f"พารามิเตอร์ `{q_key}` ยอมให้ Redirect ผู้ใช้ไปยังโดเมนภายนอกใดๆ ได้โดยไม่ตรวจสอบ ทำให้เสี่ยงต่อการถูกใช้ทำ Phishing",
                            remediation="ตรวจสอบค่า URL ปลายทางให้เป็น Relative Path ภายในระบบ หรือเทียบกับรายการโดเมนที่อนุญาตเท่านั้น",
                            target=probe_u,
                            evidence=f"HTTP {r_res.status_code} Location: {loc}",
                        )
                except Exception:
                    pass

            # Safe XSS reflection context probe using harmless alphanumeric canary + symbol check
            test_q = dict(query_pairs)
            test_q[q_key] = f"{canary}<\"'>"
            probe_u = urlunparse(final_parsed._replace(query=urlencode(test_q)))
            try:
                x_res = session.get(probe_u, timeout=5, verify=False)
                if f"{canary}<\"'>" in (x_res.text or ""):
                    add_finding(
                        severity="High",
                        category="Cross-Site Scripting (XSS)",
                        owasp="A03:2021 Injection",
                        cwe="CWE-79",
                        title=f"พารามิเตอร์ `{q_key}` สะท้อนอักขระพิเศษ `<\"'>` กลับใน HTML โดยไม่ทำ HTML Encoding",
                        description=f"ค่าที่ส่งผ่าน Query Parameter `{q_key}` ถูกแสดงผลกลับในหน้าเว็บโดยตรงโดยไม่แปลงอักขระพิเศษ (`<`, `>`, `\"`, `'`) ทำให้มีความเสี่ยงสูงต่อ Reflected XSS",
                        remediation="ทำ Contextual Output Encoding (HTML Entity Encoding) ทุกครั้งก่อนนำค่าจาก Request ไปแสดงผลใน HTML",
                        target=probe_u,
                        evidence=f"Unescaped reflection of {canary}<\"'> in response body",
                    )
            except Exception:
                pass

    # --- 10. OWASP API Security Top 10 (2023) Specific Checks ---
    if "API" in std_key:
        # OWASP API Security Top 10 (2023) Specific Checks
        rl_headers = [k for k in headers_lower if "ratelimit" in k or k in ("retry-after", "x-rate-limit-limit")]
        if not rl_headers:
            header_checks.append(
                {
                    "header": "Rate Limiting Headers (API4:2023)",
                    "status": "warn",
                    "value": "ไม่พบ X-RateLimit-Limit / RateLimit-Limit",
                    "recommendation": "กำหนด Rate Limiting และส่ง Header X-RateLimit-Limit, X-RateLimit-Remaining",
                }
            )
            add_finding(
                severity="Medium",
                category="API Resource Consumption",
                owasp="API4:2023 Unrestricted Resource Consumption",
                cwe="CWE-770",
                title="ไม่พบการกำหนด Rate Limiting Headers ป้องกันการยิงคำขอรัว (API4:2023)",
                description="เป้าหมายไม่มีการส่ง Rate Limit Headers (`X-RateLimit-Limit`, `RateLimit-Remaining`) ซึ่งอาจเสี่ยงต่อการถูกยิง Brute-force, Credential Stuffing หรือ DoS",
                remediation="ติดตั้ง Rate Limiter (เช่น Flask-Limiter, Nginx `limit_req_zone` หรือ API Gateway) และส่ง RateLimit Headers กลับเสมอ",
                target=final_url,
                evidence="Missing RateLimit / X-RateLimit-* response headers",
            )

        # Probe HTTP OPTIONS for overly permissive HTTP verbs (API8:2023)
        try:
            opt_res = session.options(final_url, timeout=5, verify=False)
            allow_hdr = (opt_res.headers.get("Allow") or opt_res.headers.get("Access-Control-Allow-Methods") or "").upper()
            risky_verbs = [v for v in ("TRACE", "TRACK", "DELETE", "PUT") if v in allow_hdr]
            if "TRACE" in risky_verbs:
                add_finding(
                    severity="Medium",
                    category="HTTP Verb Exposure",
                    owasp="API8:2023 Security Misconfiguration",
                    cwe="CWE-749",
                    title="เปิดใช้งาน HTTP TRACE Method บนเซิร์ฟเวอร์ (Cross-Site Tracing Risk)",
                    description="เซิร์ฟเวอร์อนุญาตให้เรียกใช้ HTTP `TRACE` ซึ่งจะสะท้อน Request Headers ทั้งหมดกลับไปยังผู้เรียก",
                    remediation="ปิด HTTP `TRACE` Method ในการตั้งค่า Web Server",
                    target=final_url,
                    evidence=f"Allow: {allow_hdr}",
                )
        except Exception:
            pass

        # BOLA / IDOR pattern detection in discovered API routes or URL
        bola_candidates = [
            u for u in ([p["url"] for p in crawled_pages] + discovered_apis)
            if re.search(r"/(?:users|accounts|orders|invoices|profiles|documents|items)/\d+\b|[?&](?:user_id|account_id|order_id|doc_id|id)=\d+", u, re.I)
        ]
        if bola_candidates:
            add_finding(
                severity="Medium",
                category="Object Level Authorization",
                owasp="API1:2023 Broken Object Level Authorization",
                cwe="CWE-639",
                title="พบโครงสร้าง API/URL ที่อ้างอิง Object ID แบบตัวเลขเรียงลำดับ (BOLA / IDOR Surface)",
                description="ตรวจพบเส้นทางหรือพารามิเตอร์ที่ระบุหมายเลข ID โดยตรง ซึ่งต้องตรวจสอบที่ฝั่ง Backend ว่าผู้ใช้ที่ล็อกอินมีสิทธิ์เป็นเจ้าของ Object นั้นจริงหรือไม่",
                remediation="ตรวจสอบ Ownership (`resource.owner_id == current_user.id`) ในทุก Endpoint ที่รับ Object ID และพิจารณาใช้ UUID แทนตัวเลขเรียงลำดับ",
                target=final_url,
                evidence=bola_candidates[0][:180],
            )

    guarded_pages = [p["url"] for p in not_checked if p["reason"] in (NEEDS_LOGIN, SENT_HOME)]
    system_review = review.result([p["url"] for p in crawled_pages if not p.get("problem") and (p.get("status_code") or 0) < 400], guarded_pages) if crawls else None
    for f in findings:
        places = f.pop("places")
        if len(places) > 1:
            f["affected_urls"] = places[:50]
            f["description"] += f" (พบ {len(places)} ตำแหน่ง เช่น {', '.join(places[:3])})"
    findings.sort(key=lambda item: SEVERITY_ORDER.get(item.get("severity", "Info"), 99))
    score, grade, counts = _compute_score_and_grade(findings, standard)

    # Optional AI Security Architect Summary
    ai_summary = None
    if use_ai and not unchecked:
        ai_summary = _run_optional_ai_web_summary(final_url, standard, score, grade, findings, header_checks)

    duration_sec = round(time.time() - t0, 2)
    scan_mode_label = (
        "Web DAST + Headless SPA Browser" if spa_info.get("rendered") else f"Web DAST ({scan_profile})"
    )
    report_md = _format_findings_to_markdown(
        target_label=final_url,
        scan_mode_label=scan_mode_label,
        standard=standard,
        score=score,
        grade=grade,
        counts=counts,
        findings=findings,
        header_checks=header_checks,
        ai_summary=ai_summary,
    )

    return finish_scan({
        "success": True,
        "scan_mode": "web_url",
        "target": final_url,
        "standard": standard,
        "standards": normalize_security_standards(standard)[0],
        "security_score": score,
        "grade": grade,
        "vulnerabilities_found": counts["Critical"] + counts["High"] + counts["Medium"] + counts["Low"],
        "severity_counts": counts,
        "findings": findings,
        "header_checks": header_checks,
        "attack_surface": {
            "crawled_pages": crawled_pages,
            "discovered_apis": discovered_apis,
            "forms": discovered_forms,
            "scripts_analyzed": scripts_analyzed,
            "spa_rendered": spa_info.get("rendered", False),
            "framework_detected": spa_info.get("framework_detected") or "Standard Web / HTML",
        },
        "scan_meta": {
            "duration_sec": duration_sec,
            "profile": scan_profile,
            "pages_scanned": max(1, pages_checked),
            "coverage": coverage,
            "system_review": system_review,
            "timestamp": datetime.now().isoformat(),
        },
        "report": report_md + review_report(system_review or {}) + coverage_report(coverage),
    }, unchecked)


# =========================================================================
# 2. PROJECT API COLLECTION SECURITY AUDITOR
# =========================================================================

def _json_shape(res: requests.Response) -> Optional[str]:
    """The fields of a JSON answer that holds data, to compare two answers. None = no JSON or nothing in it."""
    try:
        data = res.json()
    except ValueError:
        return None
    if isinstance(data, list) and data:
        data = data[0]
        return f"list {sorted(data)}" if isinstance(data, dict) else "list"
    return str(sorted(data)) if isinstance(data, dict) and data else None


def scan_project_api_collection(
    project_id: str,
    collection_id: Optional[str] = None,
    base_url_override: str = "",
    auth_config: Optional[Dict[str, Any]] = None,
    standard: str = "OWASP API Security Top 10 (2023)",
    use_ai: bool = False,
    allow_write: bool = False,
) -> Dict[str, Any]:
    """
    Audits saved API endpoints from the project's API Collections for:
    - Broken Authentication: data that is also sent without the credentials
    - Missing API Security Headers (nosniff,Cache-Control, CORS wildcard)
    - Verbose Stack Traces / SQL error leakage
    - Sensitive PII/credential keys exposed in JSON response payloads
    Endpoints that can change data (POST, PUT, PATCH, DELETE) are called only with allow_write, and never on Production.
    """
    t0 = time.time()
    from api_collections_manager import get_api_collection_by_id, get_project_all_endpoints

    endpoints: List[Dict[str, Any]] = []
    target_label = f"Project APIs ({project_id})"
    col_base_url = (base_url_override or "").strip().rstrip("/")

    if collection_id and collection_id != "ALL":
        ok, col = get_api_collection_by_id(collection_id)
        if not ok or not isinstance(col, dict):
            raise ValueError(f"ไม่พบ API Collection ที่เลือก: {col}")
        endpoints = col.get("endpoints") or []
        target_label = f"API Collection: {col.get('name')}"
        if not col_base_url:
            col_base_url = str(col.get("base_url") or "").strip().rstrip("/")
    else:
        ok, eps = get_project_all_endpoints(project_id)
        if not ok:
            raise ValueError(f"ไม่สามารถดึงรายการ API ของโครงการได้: {eps}")
        endpoints = eps or []

    if not endpoints:
        raise ValueError("ไม่พบรายการ API Endpoint ในชุดข้อมูลที่เลือก กรุณาเพิ่ม API ในเมนู API Collection ก่อน")

    from zap_scanner_engine import detect_production_target

    session, extra_headers = _build_auth_session(auth_config)
    secret_headers = {k.lower() for k in extra_headers} - {"user-agent", "accept", "accept-language"}
    findings: List[Dict[str, Any]] = []
    not_called: List[str] = []  # methods of the endpoints left out because they can change data
    on_production = False
    open_endpoints: List[str] = []  # gave data although no credentials were sent
    probed_endpoints: List[Dict[str, Any]] = []

    def add_finding(severity, category, owasp, cwe, title, description, remediation, target, evidence=""):
        findings.append(
            {
                "id": f"API-SEC-{len(findings) + 1:03d}",
                "severity": severity,
                "category": category,
                "owasp": owasp,
                "cwe": cwe,
                "title": title,
                "target": target,
                "description": description,
                "evidence": evidence,
                "remediation": remediation,
                "code_snippet": "",
            }
        )

    sensitive_json_keys = {"password", "passwd", "pwd", "secret", "private_key", "credit_card", "cvv", "ssn", "api_key"}

    def is_write(ep):
        return str(ep.get("method") or "GET").strip().upper() not in ("GET", "HEAD", "OPTIONS")

    if not allow_write:
        not_called = [str(ep.get("method")).strip().upper() for ep in endpoints if is_write(ep)]
        callable_endpoints = [ep for ep in endpoints if not is_write(ep)]
    else:
        callable_endpoints = sorted(endpoints, key=is_write)  # read first, then change

    for ep in callable_endpoints[:30]:
        method = str(ep.get("method") or "GET").strip().upper()
        raw_path = str(ep.get("url") or ep.get("path") or "").strip()
        if not raw_path:
            continue

        if re.match(r"^https?://", raw_path, re.I):
            full_url = raw_path
        elif col_base_url or ep.get("base_url"):
            full_url = f"{col_base_url or str(ep['base_url']).strip().rstrip('/')}/{raw_path.lstrip('/')}"
        else:
            # Static specification check when no base_url is configured
            probed_endpoints.append(
                {
                    "method": method,
                    "url": raw_path,
                    "status_code": 0,
                    "latency_ms": 0,
                    "note": "Static Spec Audit (ไม่ได้ระบุ Base URL)",
                }
            )
            if any(k in raw_path.lower() for k in ("password", "token", "secret", "apikey", "api_key")):
                add_finding(
                    severity="Medium",
                    category="API Design & Sensitive Data in URL",
                    owasp="API3:2023 Broken Object Property Level Authorization",
                    cwe="CWE-598",
                    title=f"พารามิเตอร์ที่มีความอ่อนไหวปรากฏใน Path/URL ของ `{method} {raw_path}`",
                    description="การส่ง Token, API Key หรือรหัสผ่านทาง URL Query String ทำให้ข้อมูลถูกบันทึกใน Access Logs และ Proxy Logs",
                    remediation="ย้ายการส่งข้อมูลลับไปไว้ใน HTTP Authorization Header หรือ Request Body (POST)",
                    target=f"{method} {raw_path}",
                    evidence=raw_path,
                )
            continue

        if _is_blocked_metadata_target(full_url):
            continue
        if is_write(ep) and detect_production_target(full_url).get("is_likely_production"):
            not_called.append(method)
            on_production = True
            continue

        # Live probe of the API endpoint (safe read or configured payload)
        t_ep = time.time()
        try:
            ep_headers = dict(extra_headers)
            if isinstance(ep.get("headers"), dict):
                for hk, hv in ep["headers"].items():
                    if hk and str(hk).lower() not in ("host", "content-length"):
                        ep_headers[str(hk)] = str(hv)

            body_payload = ep.get("body") if method in ("POST", "PUT", "PATCH") else None
            res = session.request(
                method=method,
                url=full_url,
                headers=ep_headers,
                data=body_payload.encode("utf-8") if isinstance(body_payload, str) and body_payload else None,
                timeout=7,
                verify=False,
            )
            lat_ms = int((time.time() - t_ep) * 1000)
            probed_endpoints.append(
                {
                    "method": method,
                    "url": full_url,
                    "status_code": res.status_code,
                    "latency_ms": lat_ms,
                    "content_type": res.headers.get("Content-Type", ""),
                }
            )

            # Check 1: Server 500 / Stack trace disclosure
            body_txt = res.text or ""
            if res.status_code >= 500 or any(
                sig in body_txt for sig in ("Traceback (most recent call last)", "SyntaxError:", "psycopg2.errors", "SQLSTATE[", "at Object.<anonymous>")
            ):
                add_finding(
                    severity="Medium",
                    category="API Error & Stack Trace Leakage",
                    owasp="API8:2023 Security Misconfiguration",
                    cwe="CWE-209",
                    title=f"Endpoint `{method} {raw_path}` เปิดเผยรายละเอียดข้อผิดพลาดภายใน (HTTP {res.status_code})",
                    description="API ตอบกลับสถานะ 5xx หรือแสดง Stack Trace / Database Error ซึ่งช่วยให้ผู้โจมตีทราบโครงสร้างฐานข้อมูลและไลบรารีที่ใช้",
                    remediation="ดักจับ Exception ที่ฝั่ง Backend และส่งกลับเฉพาะข้อความแจ้งเตือนมาตรฐาน (Generic Error Response) โดยเก็บ Stack Trace ไว้ใน Server Log เท่านั้น",
                    target=f"{method} {full_url}",
                    evidence=body_txt[:220],
                )

            # Check 2: Is the login really needed?
            if method == "GET" and res.status_code < 300 and _json_shape(res) is not None:
                secrets = {k for k in ep_headers if k.lower() in secret_headers
                           or re.search(r"auth|token|cookie|session|api[-_]?key", k, re.I)}
                if not secrets and not session.auth:
                    open_endpoints.append(f"{method} {raw_path}")
                else:
                    anonymous = requests.get(full_url, headers={k: v for k, v in ep_headers.items() if k not in secrets}, timeout=7, verify=False)
                    if anonymous.status_code < 300 and _json_shape(anonymous) == _json_shape(res):
                        add_finding(
                            severity="Medium",
                            category="Broken Authentication",
                            owasp="API2:2023 Broken Authentication",
                            cwe="CWE-306",
                            title=f"API `{method} {raw_path}` ให้ข้อมูลแม้ไม่ได้ล็อกอิน",
                            description="เรียกโดยไม่แนบ Token หรือ Cookie แล้วยังได้ข้อมูลรูปแบบเดียวกับตอนที่ล็อกอิน ถ้า API นี้ตั้งใจเปิดสาธารณะถือว่าปกติ",
                            remediation="ตรวจ Token หรือ Session ฝั่งเซิร์ฟเวอร์ก่อนส่งข้อมูล และตอบ HTTP 401 เมื่อไม่ได้ล็อกอิน",
                            target=f"{method} {full_url}",
                            evidence=f"ไม่แนบ Token: HTTP {anonymous.status_code}",
                        )

            # Check 3: Sensitive fields in JSON response
            if "json" in (res.headers.get("Content-Type") or "").lower():
                try:
                    j_data = res.json()
                    raw_j_str = json.dumps(j_data).lower()
                    leaked_fields = [k for k in sensitive_json_keys if f'"{k}"' in raw_j_str]
                    if leaked_fields:
                        add_finding(
                            severity="High",
                            category="Excessive Data Exposure",
                            owasp="API3:2023 Broken Object Property Level Authorization",
                            cwe="CWE-213",
                            title=f"API `{method} {raw_path}` ส่งฟิลด์ข้อมูลความลับกลับมาใน JSON Response ({', '.join(leaked_fields)})",
                            description="ตรวจพบคีย์ที่เกี่ยวข้องกับรหัสผ่านหรือกุญแจความลับถูกส่งกลับมาใน JSON Payload ของ API",
                            remediation="ใช้ DTO / Response Serializer เพื่อคัดกรองฟิลด์ความลับออกก่อนส่ง JSON กลับไปยัง Client",
                            target=f"{method} {full_url}",
                            evidence=f"Exposed JSON keys: {', '.join(leaked_fields)}",
                        )
                except Exception:
                    pass

            # Check 4: Missing X-Content-Type-Options on API response
            if (res.headers.get("X-Content-Type-Options") or "").lower() != "nosniff":
                add_finding(
                    severity="Low",
                    category="API Security Headers",
                    owasp="API8:2023 Security Misconfiguration",
                    cwe="CWE-16",
                    title=f"API `{method} {raw_path}` ไม่ได้กำหนด `X-Content-Type-Options: nosniff`",
                    description="การตอบกลับของ API ไม่มี Header ป้องกันการตีความ MIME Type ผิดพลาด",
                    remediation="กำหนด `X-Content-Type-Options: nosniff` ใน Middleware ของ API ทุกเส้นทาง",
                    target=f"{method} {full_url}",
                    evidence="Missing X-Content-Type-Options: nosniff",
                )
        except Exception as ep_err:
            probed_endpoints.append(
                {
                    "method": method,
                    "url": full_url,
                    "status_code": 0,
                    "latency_ms": int((time.time() - t_ep) * 1000),
                    "error": str(ep_err)[:140],
                }
            )

    if open_endpoints:
        add_finding(
            severity="Info",
            category="Broken Authentication",
            owasp="API2:2023 Broken Authentication",
            cwe="CWE-306",
            title=f"มี {len(open_endpoints)} API ที่ให้ข้อมูลโดยไม่ต้องล็อกอิน กรุณายืนยันว่าตั้งใจเปิด",
            description="การสแกนครั้งนี้ไม่ได้แนบ Token แต่ API เหล่านี้ส่งข้อมูลกลับมา ระบบบอกไม่ได้ว่าข้อมูลนั้นควรเป็นสาธารณะหรือไม่",
            remediation="ให้เจ้าของระบบตรวจรายการนี้ ถ้าไม่ควรเปิดสาธารณะ ให้ตรวจ Token ฝั่งเซิร์ฟเวอร์และตอบ HTTP 401 เมื่อไม่ได้ล็อกอิน",
            target=target_label,
            evidence=", ".join(open_endpoints),
        )

    findings.sort(key=lambda item: SEVERITY_ORDER.get(item.get("severity", "Info"), 99))
    score, grade, counts = _compute_score_and_grade(findings, standard)
    duration_sec = round(time.time() - t0, 2)

    report_md = _format_findings_to_markdown(
        target_label=target_label,
        scan_mode_label="API Collection Security Audit",
        standard=standard,
        score=score,
        grade=grade,
        counts=counts,
        findings=findings,
    )

    total, statuses = len(endpoints), [e["status_code"] for e in probed_endpoints]
    static = sum(1 for e in probed_endpoints if e.get("note"))
    failed = sum(1 for e in probed_endpoints if e.get("error"))
    unchecked = []
    if static:
        unchecked.append(f"{static} จาก {total} Endpoint ไม่มี Base URL จึงยังไม่ได้เรียก API จริง")
    if failed:
        unchecked.append(f"เชื่อมต่อไม่ได้ {failed} จาก {total} Endpoint")
    if not_called:
        why = ("เพราะปลายทางน่าจะเป็น Production" if on_production
               else 'ถ้าเป็นระบบทดสอบ ให้ติ๊ก "ทดสอบ API ที่แก้หรือลบข้อมูลด้วย"')
        unchecked.append(f"ไม่ได้เรียก {len(not_called)} Endpoint ที่แก้หรือลบข้อมูลได้ ({', '.join(sorted(set(not_called)))}) {why}")
    refused = sum(1 for s in statuses if s in (401, 403))
    if refused:
        unchecked.append(f"{refused} Endpoint ตอบ 401/403 จึงยังไม่ได้ตรวจข้อมูลข้างใน กรุณาใส่ Token ที่มีสิทธิ์")
    if total - len(not_called) > len(probed_endpoints):
        unchecked.append(f"ตรวจได้ {len(probed_endpoints)} จาก {total} Endpoint")
    if statuses and all(s == 404 for s in statuses):
        unchecked.append("ทุก Endpoint ตอบ HTTP 404 กรุณาตรวจ Base URL")

    return finish_scan({
        "success": True,
        "scan_mode": "api_collection",
        "target": target_label,
        "standard": standard,
        "standards": normalize_security_standards(standard)[0],
        "security_score": score,
        "grade": grade,
        "vulnerabilities_found": counts["Critical"] + counts["High"] + counts["Medium"] + counts["Low"],
        "severity_counts": counts,
        "findings": findings,
        "header_checks": [],
        "attack_surface": {
            "crawled_pages": probed_endpoints,
            "discovered_apis": [f"{e.get('method')} {e.get('url')}" for e in probed_endpoints],
            "forms": [],
            "scripts_analyzed": [],
            "spa_rendered": False,
            "framework_detected": "REST / HTTP API Collection",
        },
        "scan_meta": {
            "duration_sec": duration_sec,
            "profile": "api_audit",
            "pages_scanned": len(probed_endpoints),
            "timestamp": datetime.now().isoformat(),
        },
        "report": report_md,
    }, unchecked)


# =========================================================================
# 3. SOURCE CODE, UPLOADED FILES & GITHUB REPOSITORY SCANNER (SAST + AI)
# =========================================================================

SAST_RULES = [
    {
        "title": "ความเสี่ยง SQL Injection จากการต่อสตริงในคำสั่ง SQL โดยตรง",
        "severity": "Critical",
        "category": "SQL Injection (SQLi)",
        "owasp": "A03:2021 Injection",
        "cwe": "CWE-89",
        "needles": ("execute", "query", "raw"),
        "pattern": r"""(?i)(?:execute|query|raw|cursor\.execute)\s*\(\s*(?:f['"]|['"][^'"]*(?:SELECT|INSERT|UPDATE|DELETE)[^'"]*['"]\s*(?:\+|%|\.format\())""",
        "description": "พบการสร้างคำสั่ง SQL ด้วยการต่อสตริง (`+`, `%`, `.format()`, หรือ `f-string`) โดยนำตัวแปรไปแทรกใน Query โดยตรง ทำให้ผู้โจมตีสามารถแทรกคำสั่ง SQL เพื่อดึงหรือแก้ไขฐานข้อมูลได้",
        "remediation": "เปลี่ยนไปใช้ Parameterized Queries / Prepared Statements เสมอ เช่น `cursor.execute('SELECT * FROM users WHERE id = %s', (user_id,))`",
    },
    {
        "title": "คำสั่ง SQL ที่สร้างจากการแทรกตัวแปรลงในข้อความ",
        "severity": "High",
        "category": "SQL Injection (SQLi)",
        "owasp": "A03:2021 Injection",
        "cwe": "CWE-89",
        "needles": ("select", "insert", "update", "delete"),
        # Upper case only: "select ... from" is also plain English
        "pattern": (
            r"""(?:\bf["'].*?%(sql)s.*\{|`[^`]*?%(sql)s[^`]*\$\{|["'][^"']*?%(sql)s[^"]*["']\s*(?:\+|\.format\(|%%\s*[\w(])|["'][^"']*?%(sql)s[^"]*\$\w)"""
            % {"sql": r"\b(?:SELECT\b.+?\bFROM|INSERT\s+INTO|UPDATE\b.+?\bSET|DELETE\s+FROM)\b"}
        ),
        "description": "พบการแทรกตัวแปรลงในข้อความ SQL ก่อนนำไปรัน ถ้าตัวแปรนั้นมาจากผู้ใช้ ผู้โจมตีจะแทรกคำสั่ง SQL เพื่อดึงหรือแก้ฐานข้อมูลได้",
        "remediation": "ส่งค่าด้วย Parameterized Query เช่น `cursor.execute('SELECT * FROM users WHERE id = %s', (user_id,))` ถ้าเป็นชื่อตารางหรือคอลัมน์ ให้เลือกจากรายการที่กำหนดไว้เท่านั้น",
    },
    {
        "title": "ความเสี่ยง OS Command Injection จากการรันคำสั่งระบบด้วย shell=True หรือ os.system",
        "severity": "Critical",
        "category": "Command Injection",
        "owasp": "A03:2021 Injection",
        "cwe": "CWE-78",
        "needles": ("system", "popen", "child_process", "subprocess", "shell_exec", "passthru", "proc_open"),
        "pattern": r"""(?i)(?:os\.system|os\.popen|child_process\.exec)\s*\(|subprocess\.(?:Popen|run|call|check_output)\s*\([^)]*shell\s*=\s*True|\b(?:shell_exec|passthru|proc_open|system)\s*\([^)]*\$""",
        "description": "การเรียกใช้คำสั่ง Shell (`os.system`, `child_process.exec`, หรือ `subprocess` พร้อม `shell=True`) เสี่ยงต่อการถูกแทรกคำสั่งระบบ (`; rm -rf`, `&& whoami`) หากมีข้อมูลจากผู้ใช้ปะปน",
        "remediation": "ใช้ `subprocess.run(['cmd', 'arg1'], shell=False)` โดยส่งอาร์กิวเมนต์เป็น List และตรวจสอบค่า Input ด้วย Whitelist",
    },
    {
        "title": "การใช้ฟังก์ชันประมวลผลโค้ดแบบไดนามิก (eval / exec / Function)",
        "severity": "High",
        "category": "Code Injection",
        "owasp": "A03:2021 Injection",
        "cwe": "CWE-95",
        "needles": ("eval", "exec", "function"),
        "pattern": r"""\b(?:eval|exec)\s*\(|new\s+Function\s*\(""",
        "description": "การใช้ `eval()` หรือ `exec()` เปิดช่องให้รันโค้ดใดๆ ก็ได้ (Remote Code Execution / DOM XSS) หากข้อมูลที่ส่งเข้าไปสามารถถูกควบคุมโดยผู้ใช้งาน",
        "remediation": "หลีกเลี่ยงการใช้ `eval()`/`exec()` โดยสิ้นเชิง หากต้องการแปลงข้อมูล JSON ให้ใช้ `json.loads()` หรือ `JSON.parse()` แทน",
    },
    {
        "title": "ความเสี่ยง Cross-Site Scripting (XSS) จากการเรนเดอร์ HTML ดิบโดยไม่ผ่าน Sanitizer",
        "severity": "High",
        "category": "Cross-Site Scripting (XSS)",
        "owasp": "A03:2021 Injection",
        "cwe": "CWE-79",
        "needles": ("@html", "dangerouslysetinnerhtml", "v-html", "innerhtml", "document.write"),
        "pattern": r"""(?:\{\s*@html\s+|dangerouslySetInnerHTML|v-html\s*=|\.innerHTML\s*=|document\.write\s*\()""",
        "description": "พบการนำข้อความไปเรนเดอร์เป็น HTML ดิบ (`{@html}`, `dangerouslySetInnerHTML`, `v-html`, `innerHTML`) ซึ่งหากข้อมูลมาจากผู้ใช้หรือ AI โดยไม่ผ่านการกรอง `<script>` หรือ `onerror=` จะเกิด XSS ทันที",
        "remediation": "ใช้ DOMPurify หรือ HTML Sanitizer กรองแท็กและแอตทริบิวต์อันตรายออกก่อนเรนเดอร์ หรือใช้ Text Binding ปกติแทน",
    },
    {
        "title": "การฝังรหัสผ่านหรือ Secret Key ไว้ใน Source Code (Hardcoded Credentials)",
        "severity": "Critical",
        "category": "Hardcoded Secrets",
        "owasp": "A07:2021 Identification and Authentication Failures",
        "cwe": "CWE-798",
        "needles": ("passw", "secret_key", "api_key", "jwt_secret", "private_key", "access_token"),
        "pattern": r"""(?i)\b(?:password|passwd|secret_key|api_key|jwt_secret|private_key|access_token)\s*[:=]\s*['"][A-Za-z0-9_\-\.!@#$%^&*]{8,}['"]""",
        "description": "ตรวจพบการกำหนดรหัสผ่านหรือกุญแจความลับแบบตายตัว (Hardcoded) ใน Source Code ซึ่งเสี่ยงต่อการรั่วไหลผ่าน Git Repository",
        "remediation": "ย้ายค่าความลับทั้งหมดไปอ่านจาก Environment Variables (`os.environ.get(...)` หรือ `process.env...`) หรือระบบ Secret Manager",
    },
    {
        "title": "ความเสี่ยง Insecure Deserialization (pickle / yaml.load แบบไม่ระบุ SafeLoader)",
        "severity": "Critical",
        "category": "Insecure Deserialization",
        "owasp": "A08:2021 Software and Data Integrity Failures",
        "cwe": "CWE-502",
        "needles": ("pickle", "yaml"),
        "pattern": r"""\bpickle\.loads?\s*\(|yaml\.load\s*\((?!.*Safe)""",
        "description": "การใช้ `pickle.loads()` หรือ `yaml.load()` กับข้อมูลภายนอกทำให้ผู้โจมตีสามารถสร้าง Payload เพื่อสั่งรันคำสั่งบนเซิร์ฟเวอร์ (Remote Code Execution) ได้ทันที",
        "remediation": "ใช้ `json.loads()` หรือ `yaml.safe_load()` แทนการใช้ `pickle` หรือ `yaml.load()`",
    },
    {
        "title": "การใช้อัลกอริทึมแฮชที่ล้าสมัยและไม่ปลอดภัย (MD5 / SHA1)",
        "severity": "Medium",
        "category": "Weak Cryptography",
        "owasp": "A02:2021 Cryptographic Failures",
        "cwe": "CWE-328",
        "needles": ("md5", "sha1"),
        "pattern": r"""(?i)\b(?:hashlib\.md5|hashlib\.sha1|md5\s*\(|sha1\s*\(|CryptoJS\.MD5|CryptoJS\.SHA1)""",
        "description": "อัลกอริทึม MD5 และ SHA1 มีความเสี่ยงต่อการเกิด Collision และสามารถถูกถอดรหัสด้วย Rainbow Tables ได้อย่างรวดเร็ว ไม่เหมาะสำหรับเก็บรหัสผ่านหรือตรวจสอบความถูกต้องสำคัญ",
        "remediation": "ใช้ `bcrypt`, `Argon2` หรือ `PBKDF2` สำหรับรหัสผ่าน และใช้ `SHA-256` / `SHA-512` สำหรับตรวจสอบความสมบูรณ์ของข้อมูล",
    },
    {
        "title": "การปิดการตรวจสอบใบรับรอง SSL/TLS (verify=False / rejectUnauthorized: false)",
        "severity": "Medium",
        "category": "Improper Certificate Validation",
        "owasp": "A02:2021 Cryptographic Failures",
        "cwe": "CWE-295",
        "needles": ("verify", "rejectunauthorized", "node_tls"),
        "pattern": r"""(?:\bverify\s*=\s*False\b|rejectUnauthorized\s*:\s*false|NODE_TLS_REJECT_UNAUTHORIZED\s*=\s*['"]?0)""",
        "description": "การตั้งค่าข้ามการตรวจสอบใบรับรอง SSL (`verify=False` หรือ `rejectUnauthorized: false`) ทำให้การเชื่อมต่อเสี่ยงต่อการถูกดักฟังแบบ Man-in-the-Middle (MitM)",
        "remediation": "เปิดใช้งานการตรวจสอบใบรับรอง SSL (`verify=True`) บน Production และระบุ CA Bundle ที่ถูกต้องหากใช้ Internal CA",
    },
    {
        "title": "การเปิดโหมด Debug ทิ้งไว้ในโค้ดแอปพลิเคชัน (debug=True)",
        "severity": "Medium",
        "category": "Security Misconfiguration",
        "owasp": "A05:2021 Security Misconfiguration",
        "cwe": "CWE-489",
        "needles": ("debug",),
        "pattern": r"""\bapp\.run\s*\([^)]*debug\s*=\s*True|^\s*DEBUG\s*=\s*True\b""",
        "description": "การเปิด `debug=True` บนเซิร์ฟเวอร์จริงจะแสดงหน้า Interactive Debugger และ Stack Trace เชิงลึกเมื่อเกิดข้อผิดพลาด ซึ่งอาจนำไปสู่การรันโค้ดจากระยะไกล",
        "remediation": "ตั้งค่า `debug=False` เป็นค่าเริ่มต้น และควบคุมผ่าน Environment Variable เฉพาะในเครื่องพัฒนา",
    },
    {
        "title": "ความเสี่ยง Path Traversal จากการนำข้อมูลผู้ใช้ไปเปิดไฟล์โดยไม่กรองเส้นทาง (CWE-22)",
        "severity": "High",
        "category": "Path Traversal",
        "owasp": "A01:2021 Broken Access Control",
        "cwe": "CWE-22",
        "needles": ("request.", "req."),
        "pattern": r"""(?i)(?:open|send_file|os\.path\.join|Path)\s*\([^)]*(?:request\.(?:args|form|json|values)|req\.(?:query|body|params))""",
        "description": "พบการนำพารามิเตอร์จาก Request ของผู้ใช้ไปประกอบเป็น Path เพื่อเปิดหรือส่งไฟล์โดยตรง ทำให้ผู้โจมตีสามารถใช้ `../../` เพื่ออ่านไฟล์สำคัญของระบบได้",
        "remediation": "ใช้ `werkzeug.utils.secure_filename()` และตรวจสอบ `os.path.realpath(target).startswith(BASE_DIR)` ก่อนเปิดไฟล์เสมอ",
    },
    {
        "title": "ความเสี่ยง Server-Side Request Forgery (SSRF) จากการนำ URL จากผู้ใช้ไปยิง Request โดยตรง (CWE-918)",
        "severity": "High",
        "category": "Server-Side Request Forgery (SSRF)",
        "owasp": "A10:2021 Server-Side Request Forgery",
        "cwe": "CWE-918",
        "needles": ("request.", "req."),
        "pattern": r"""(?i)(?:requests\.(?:get|post|request|put|delete)|urllib\.request\.urlopen|axios\.(?:get|post)|fetch)\s*\([^)]*(?:request\.(?:args|form|json)|req\.(?:query|body|params))""",
        "description": "การนำ URL ที่รับจากผู้ใช้ไปสั่งให้เซิร์ฟเวอร์ยิง HTTP Request ออกไปโดยตรง ทำให้ผู้โจมตีสามารถสั่งสแกนเครือข่ายภายใน (`127.0.0.1`) หรือดึง Cloud Metadata (`169.254.169.254`) ได้",
        "remediation": "ตรวจสอบ Hostname กับ Whitelist และแปลง DNS เพื่อบล็อก Private/Loopback/Link-Local IP ทั้งหมดก่อนทำการเชื่อมต่อ",
    },
    {
        "title": "ความเสี่ยง Unrestricted File Upload จากการบันทึกไฟล์อัปโหลดโดยไม่ผ่าน secure_filename (CWE-434)",
        "severity": "High",
        "category": "Unrestricted File Upload",
        "owasp": "A04:2021 Insecure Design",
        "cwe": "CWE-434",
        "needles": (".filename",),
        "pattern": r"""(?i)\.save\s*\([^)]*\.filename\b""",
        "description": "พบการบันทึกไฟล์ที่อัปโหลดโดยใช้ `.filename` ดิบจากผู้ใช้โดยตรงโดยไม่ผ่านการทำความสะอาดชื่อไฟล์และตรวจสอบนามสกุล เสี่ยงต่อการอัปโหลดสคริปต์อันตรายหรือเขียนทับไฟล์ระบบ",
        "remediation": "ตรวจสอบนามสกุลไฟล์กับ `ALLOWED_EXTENSIONS`, ใช้ `secure_filename(file.filename)` หรือตั้งชื่อไฟล์ใหม่ด้วย `uuid.uuid4()`",
    },
    {
        "title": "ความเสี่ยง Open Redirect จากการนำค่าพารามิเตอร์ไปสั่ง Redirect โดยไม่ตรวจสอบโดเมน (CWE-601)",
        "severity": "Medium",
        "category": "Open Redirect",
        "owasp": "A01:2021 Broken Access Control",
        "cwe": "CWE-601",
        "needles": ("redirect",),
        "pattern": r"""(?i)\b(?:redirect|res\.redirect)\s*\([^)]*(?:request\.(?:args|form|values)|req\.(?:query|body|params))""",
        "description": "การนำค่า URL จากพารามิเตอร์ของผู้ใช้ไปใส่ในฟังก์ชัน `redirect()` โดยตรง ทำให้ผู้โจมตีสร้างลิงก์หลอกส่งผู้ใช้ไปยังเว็บปลอม (Phishing) ได้",
        "remediation": "ตรวจสอบว่า URL ปลายทางเป็น Relative Path ภายในระบบ (`urlparse(target).netloc == ''`) ก่อนทำการ Redirect",
    },
]


# A cheap test before the slow patterns: a secret can only be in a line that has one of these texts (lower case).
_SECRET_NEEDLES = ("aiza", "akia", "sk-", "xox", "-----begin", "sk_live_", "ghp_", "eyj")
_CODE_LINE = re.compile(
    r"""[;{}]\s*$|^\s*(?:import|from|def|class|function|const|let|var|if|for|while|return|package|using|public|private|func|
    SELECT|INSERT|UPDATE|CREATE)\b|^\s*[\w.\-\[\]'"]+\s*(?:[:+\-*/]?=|:)\s*\S|[\w\])]\(.*\)|^\s*<[/!?]?\w+|=>""", re.X)


def scan_source_code_sast(
    source_code: str,
    language: str = "auto",
    standard: str = "OWASP Top 10 (2021)",
    target_label: str = "Source Code Snippet",
    use_ai: bool = True,
) -> Dict[str, Any]:
    """
    Runs deterministic line-by-line SAST rules + secret detection on source code,
    and optionally enriches with Gemini AI Security Architect review.
    """
    t0 = time.time()
    if not source_code or not source_code.strip():
        raise ValueError("กรุณาระบุ Source Code หรืออัปโหลดไฟล์ที่ต้องการตรวจสอบ")

    findings: List[Dict[str, Any]] = []
    lines = source_code.splitlines()
    current_file = target_label
    file_start = 0  # lines before the current file; findings give the line in the file
    has_code = False

    def shown(i, limit):
        return lines[i].rstrip()[:limit]

    for line_no, line in enumerate(lines, 1):
        file_marker = re.match(r"^---\s*FILE:\s*(.+?)\s*---$", line.strip())
        if file_marker:
            current_file = file_marker.group(1).strip()
            file_start = line_no
            continue

        stripped = line.strip()
        if not stripped or stripped.startswith(("//", "#", "/*", "*")):
            continue

        has_code = has_code or bool(_CODE_LINE.search(line[:2000]))
        file_line = line_no - file_start
        low = line.lower()
        found_here = set()
        for rule in SAST_RULES:
            if rule["cwe"] not in found_here and any(n in low for n in rule["needles"]) and re.search(rule["pattern"], line):
                found_here.add(rule["cwe"])
                start_l = max(file_start, line_no - 2)
                end_l = min(len(lines), line_no + 1)
                snippet = "\n".join(f"{i + 1 - file_start}: {shown(i, 300)}" for i in range(start_l, end_l))
                findings.append(
                    {
                        "id": f"SAST-{len(findings) + 1:03d}",
                        "severity": rule["severity"],
                        "category": rule["category"],
                        "owasp": rule["owasp"],
                        "cwe": rule["cwe"],
                        "title": rule["title"],
                        "target": f"{current_file} (บรรทัดที่ {file_line})",
                        "description": rule["description"],
                        "evidence": stripped[:220],
                        "remediation": rule["remediation"],
                        "code_snippet": snippet,
                    }
                )

        for sec_name, pattern, cwe_id, sev in SECRET_PATTERNS if any(n in low for n in _SECRET_NEEDLES) else ():
            m = re.search(pattern, line)
            if m:
                matched_val = m.group(0)
                masked = matched_val[:8] + "..." + matched_val[-4:] if len(matched_val) > 14 else matched_val
                findings.append(
                    {
                        "id": f"SAST-{len(findings) + 1:03d}",
                        "severity": sev,
                        "category": "Hardcoded Secret",
                        "owasp": "A02:2021 Cryptographic Failures",
                        "cwe": cwe_id,
                        "title": f"ตรวจพบ {sec_name} ฝังอยู่ใน Source Code",
                        "target": f"{current_file} (บรรทัดที่ {file_line})",
                        "description": f"พบกุญแจความลับ ({sec_name}) อยู่ในโค้ดโดยตรง ซึ่งเสี่ยงต่อการรั่วไหลในระบบควบคุมเวอร์ชัน (Git)",
                        "evidence": masked,
                        "remediation": "ทำการเพิกถอน (Revoke) กุญแจนี้ทันที และเปลี่ยนไปใช้ Environment Variable แทน",
                        "code_snippet": f"{file_line}: {stripped.replace(matched_val, masked)[:180]}",
                    }
                )

    findings.sort(key=lambda item: SEVERITY_ORDER.get(item.get("severity", "Info"), 99))
    score, grade, counts = _compute_score_and_grade(findings, standard)

    ai_summary = None
    if use_ai:
        ai_summary = _run_optional_ai_code_review(source_code, language, standard, findings)

    duration_sec = round(time.time() - t0, 2)
    report_md = _format_findings_to_markdown(
        target_label=target_label,
        scan_mode_label=f"Source Code SAST ({language})",
        standard=standard,
        score=score,
        grade=grade,
        counts=counts,
        findings=findings,
        ai_summary=ai_summary,
    )

    unchecked = [] if findings or has_code else ["ข้อความนี้ไม่เหมือน Source Code จึงยังไม่มีอะไรให้ตรวจ"]
    return finish_scan({
        "success": True,
        "scan_mode": "source_code",
        "target": target_label,
        "standard": standard,
        "standards": normalize_security_standards(standard)[0],
        "security_score": score,
        "grade": grade,
        "vulnerabilities_found": counts["Critical"] + counts["High"] + counts["Medium"] + counts["Low"],
        "severity_counts": counts,
        "findings": findings,
        "header_checks": [],
        "attack_surface": {
            "crawled_pages": [],
            "discovered_apis": [],
            "forms": [],
            "scripts_analyzed": [target_label],
            "spa_rendered": False,
            "framework_detected": f"Source Code ({len(lines)} lines)",
        },
        "scan_meta": {
            "duration_sec": duration_sec,
            "profile": "sast_hybrid" if use_ai else "sast_deterministic",
            "pages_scanned": 1,
            "lines_scanned": len(lines),
            "timestamp": datetime.now().isoformat(),
        },
        "report": report_md,
    }, unchecked)


def _run_optional_ai_web_summary(
    target_url: str,
    standard: str,
    score: int,
    grade: str,
    findings: List[Dict[str, Any]],
    header_checks: List[Dict[str, Any]],
) -> Optional[str]:
    """Calls Gemini if available to synthesize executive security advice; fails silently if credits are depleted."""
    try:
        from ocr_engine import get_all_api_keys, _get_gemini_client
        from google.genai import types

        keys = get_all_api_keys()
        if not keys:
            return None
        client = _get_gemini_client(0)
        model_name = os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite")
        brief_findings = [
            f"- [{f.get('severity')}] {f.get('title')} ({f.get('owasp')})" for f in findings[:12]
        ]
        prompt = (
            f"คุณคือ Application Security Architect สรุปคำแนะนำเชิงกลยุทธ์สั้นๆ (ไม่เกิน 8 บรรทัด) เป็นภาษาไทย "
            f"สำหรับผลการสแกนเว็บไซต์ {target_url} ตามมาตรฐาน {standard} (Score: {score}/100, Grade {grade}):\n"
            + ("\n".join(brief_findings) if brief_findings else "- ไม่พบช่องโหว่ความเสี่ยงสูง")
        )
        resp = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.15),
        )
        return resp.text if resp and resp.text else None
    except Exception as e:
        logger.info(f"Optional AI web summary skipped: {e}")
        return None


def _run_optional_ai_code_review(
    source_code: str,
    language: str,
    standard: str,
    existing_findings: List[Dict[str, Any]],
) -> Optional[str]:
    """Calls Gemini if available to provide deeper logic/contextual code security review; never breaks the scan on 402/429."""
    try:
        from ocr_engine import get_all_api_keys, _get_gemini_client
        from google.genai import types

        keys = get_all_api_keys()
        if not keys:
            return None
        client = _get_gemini_client(0)
        model_name = os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite")
        prompt = (
            f"วิเคราะห์ช่องโหว่เชิงตรรกะ (Business Logic / Auth / Injection) เพิ่มเติมสำหรับโค้ดภาษา {language} "
            f"ตามเกณฑ์ {standard} เป็นภาษาไทยแบบกระชับ พร้อมตัวอย่างโค้ดที่แก้ไขแล้ว:\n\n"
            f"```\n{source_code[:18000]}\n```"
        )
        resp = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.15),
        )
        return resp.text if resp and resp.text else None
    except Exception as e:
        logger.info(f"Optional AI code review skipped: {e}")
        return None


# =========================================================================
# 4. MULTI-SHEET EXECUTIVE EXCEL (.XLSX) REPORT GENERATOR
# =========================================================================

def compute_report_verdict(
    score: Optional[int], counts: Dict[str, int], incomplete: Optional[List[str]] = None
) -> Dict[str, str]:
    """Determines the executive post-scan report status verdict. incomplete: why the scan proves no pass."""
    crit = int(counts.get("Critical", 0))
    high = int(counts.get("High", 0))
    med = int(counts.get("Medium", 0))
    low = int(counts.get("Low", 0))

    if crit > 0:
        return {
            "code": "FAIL_CRITICAL",
            "status_label": "ไม่ผ่านเกณฑ์ความปลอดภัย (CRITICAL ACTION REQUIRED)",
            "badge_text": "CRITICAL RISK",
            "tone": "critical",
            "summary": f"ตรวจพบช่องโหว่ระดับวิกฤต (Critical) {crit} รายการ และระดับสูง (High) {high} รายการ ต้องดำเนินการแก้ไขก่อนนำขึ้น Production",
        }
    if high > 0:
        return {
            "code": "FAIL_HIGH",
            "status_label": "ไม่ผ่านเกณฑ์มาตรฐาน — พบช่องโหว่ความเสี่ยงสูง (HIGH RISK)",
            "badge_text": "HIGH RISK",
            "tone": "high",
            "summary": f"ตรวจพบช่องโหว่ระดับสูง (High) {high} รายการ และระดับปานกลาง (Medium) {med} รายการ แนะนำให้แก้ไขตามแนวทาง Remediation",
        }
    if incomplete:
        return {
            "code": "INCOMPLETE",
            "status_label": "สแกนไม่สำเร็จหรือไม่ครบ — ยังสรุปว่าผ่านไม่ได้ (INCOMPLETE)",
            "badge_text": "INCOMPLETE",
            "tone": "warning",
            "summary": " / ".join(incomplete),
        }
    if med > 0:
        return {
            "code": "WARN_MEDIUM",
            "status_label": "ผ่านแบบมีเงื่อนไข — พบความเสี่ยงระดับปานกลาง (CONDITIONAL PASS)",
            "badge_text": "WARNING",
            "tone": "warning",
            "summary": f"ไม่พบช่องโหว่ระดับวิกฤตหรือสูง แต่พบความเสี่ยงระดับปานกลาง {med} รายการ และระดับต่ำ {low} รายการที่ควรปรับปรุง",
        }
    return {
        "code": "PASS",
        "status_label": "ผ่านเกณฑ์ความปลอดภัยมาตรฐาน (SECURITY VERIFIED PASS)",
        "badge_text": "PASSED",
        "tone": "pass",
        "summary": (
            f"คะแนนความปลอดภัย {score}/100 ไม่พบช่องโหว่ระดับ Critical, High หรือ Medium "
            + (f"(พบข้อเสนอแนะระดับต่ำ {low} รายการ)" if low > 0 else "ระบบมีการป้องกันตามเกณฑ์มาตรฐานครบถ้วน")
        ),
    }


def generate_security_excel_bytes(scan_data: Dict[str, Any]) -> bytes:
    """
    Generates a 4-sheet professional Excel (.xlsx) Security Assessment Report:
      Sheet 1: สรุปผลการตรวจ (Executive Summary)
      Sheet 2: รายการช่องโหว่ (Vulnerability Findings)
      Sheet 3: Security Headers & TLS
      Sheet 4: Attack Surface & Assets
    """
    import io
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    wb = openpyxl.Workbook()

    target = str(scan_data.get("target") or scan_data.get("target_label") or "Target Application")
    scan_mode = str(scan_data.get("scan_mode") or "web_url")
    standard = str(scan_data.get("standard") or "OWASP Top 10 (2021)")
    score = int(scan_data.get("security_score") if scan_data.get("security_score") is not None else 100)
    grade = str(scan_data.get("grade") or "A")
    counts = scan_data.get("severity_counts") if isinstance(scan_data.get("severity_counts"), dict) else {}
    findings = scan_data.get("findings") if isinstance(scan_data.get("findings"), list) else []
    header_checks = scan_data.get("header_checks") if isinstance(scan_data.get("header_checks"), list) else []
    attack_surface = scan_data.get("attack_surface") if isinstance(scan_data.get("attack_surface"), dict) else {}
    scan_meta = scan_data.get("scan_meta") if isinstance(scan_data.get("scan_meta"), dict) else {}

    unchecked = incomplete_reasons(scan_data)
    verdict = compute_report_verdict(score, counts, unchecked)
    score_text = "ไม่มีคะแนน (สแกนไม่ครบ)" if unchecked else f"{score} / 100 (Grade {grade})"

    # Color Palette
    dark_header_fill = PatternFill(start_color="1E1B4B", end_color="1E1B4B", fill_type="solid")
    sub_header_fill = PatternFill(start_color="312E81", end_color="312E81", fill_type="solid")
    zebra_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
    white_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")

    sev_fills = {
        "Critical": PatternFill(start_color="FFE4E6", end_color="FFE4E6", fill_type="solid"),
        "High": PatternFill(start_color="FFEDD5", end_color="FFEDD5", fill_type="solid"),
        "Medium": PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid"),
        "Low": PatternFill(start_color="E0F2FE", end_color="E0F2FE", fill_type="solid"),
        "Info": PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid"),
    }
    sev_fonts = {
        "Critical": Font(name="Tahoma", size=10, bold=True, color="BE123C"),
        "High": Font(name="Tahoma", size=10, bold=True, color="C2410C"),
        "Medium": Font(name="Tahoma", size=10, bold=True, color="B45309"),
        "Low": Font(name="Tahoma", size=10, bold=True, color="0369A1"),
        "Info": Font(name="Tahoma", size=10, bold=True, color="475569"),
    }

    title_font = Font(name="Tahoma", size=14, bold=True, color="FFFFFF")
    th_font = Font(name="Tahoma", size=10, bold=True, color="FFFFFF")
    label_font = Font(name="Tahoma", size=10, bold=True, color="1E293B")
    body_font = Font(name="Tahoma", size=10, color="0F172A")

    thin_side = Side(border_style="thin", color="CBD5E1")
    cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    # -----------------------------------------------------------------
    # SHEET 1: สรุปผลการตรวจ (Executive Summary)
    # -----------------------------------------------------------------
    ws1 = wb.active
    ws1.title = "Executive Summary"
    ws1.views.sheetView[0].showGridLines = True

    ws1.merge_cells("A1:D1")
    ws1["A1"] = "SPECTRA QA — รายงานผลการตรวจสอบความปลอดภัย (SECURITY ASSESSMENT REPORT)"
    ws1["A1"].font = title_font
    ws1["A1"].fill = dark_header_fill
    ws1["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws1.row_dimensions[1].height = 34

    verdict_fill = (
        sev_fills["Critical"]
        if verdict["tone"] == "critical"
        else sev_fills["High"]
        if verdict["tone"] == "high"
        else sev_fills["Medium"]
        if verdict["tone"] == "warning"
        else PatternFill(start_color="D1FAE5", end_color="D1FAE5", fill_type="solid")
    )
    verdict_font = (
        sev_fonts["Critical"]
        if verdict["tone"] == "critical"
        else sev_fonts["High"]
        if verdict["tone"] == "high"
        else sev_fonts["Medium"]
        if verdict["tone"] == "warning"
        else Font(name="Tahoma", size=11, bold=True, color="065F46")
    )

    ws1.merge_cells("A3:D3")
    ws1["A3"] = f"สถานะรายงาน (Report Status): {verdict['status_label']}"
    ws1["A3"].font = verdict_font
    ws1["A3"].fill = verdict_fill
    ws1["A3"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws1.row_dimensions[3].height = 26

    ws1.merge_cells("A4:D4")
    ws1["A4"] = verdict["summary"]
    ws1["A4"].font = body_font
    ws1["A4"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws1.row_dimensions[4].height = 22

    meta_rows = [
        ("เป้าหมายการตรวจสอบ (Target)", target, "คะแนนความปลอดภัย (Security Score)", score_text),
        ("โหมดการตรวจสอบ (Scan Mode)", scan_mode.upper(), "มาตรฐานอ้างอิง (Standard)", standard),
        (
            "สถาปัตยกรรมที่ตรวจพบ (Architecture)",
            str(attack_surface.get("framework_detected") or "Web / Application"),
            "จำนวนหน้า/Endpoint ที่ตรวจ",
            str(scan_meta.get("pages_scanned") or len(attack_surface.get("crawled_pages") or []) or 1),
        ),
        (
            "เวลาที่ใช้ตรวจสอบ (Duration)",
            f"{scan_meta.get('duration_sec', 0)} วินาที",
            "วันที่และเวลาที่ตรวจสอบ",
            str(scan_meta.get("timestamp") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        ),
    ]

    row_idx = 6
    for l1, v1, l2, v2 in meta_rows:
        ws1.cell(row=row_idx, column=1, value=l1).font = label_font
        ws1.cell(row=row_idx, column=1).fill = zebra_fill
        ws1.cell(row=row_idx, column=2, value=v1).font = body_font
        ws1.cell(row=row_idx, column=3, value=l2).font = label_font
        ws1.cell(row=row_idx, column=3).fill = zebra_fill
        ws1.cell(row=row_idx, column=4, value=v2).font = body_font
        for col_i in range(1, 5):
            ws1.cell(row=row_idx, column=col_i).border = cell_border
            ws1.cell(row=row_idx, column=col_i).alignment = Alignment(vertical="center", wrap_text=True)
        ws1.row_dimensions[row_idx].height = 22
        row_idx += 1

    row_idx += 1
    ws1.cell(row=row_idx, column=1, value="ระดับความรุนแรง (Severity Level)").font = th_font
    ws1.cell(row=row_idx, column=2, value="จำนวนที่พบ (Count)").font = th_font
    ws1.cell(row=row_idx, column=3, value="ผลกระทบต่อคะแนน (Weight)").font = th_font
    ws1.cell(row=row_idx, column=4, value="คำแนะนำการดำเนินการ (Action SLA)").font = th_font
    for col_i in range(1, 5):
        c = ws1.cell(row=row_idx, column=col_i)
        c.fill = sub_header_fill
        c.border = cell_border
        c.alignment = Alignment(horizontal="center" if col_i in (2, 3) else "left", vertical="center")
    ws1.row_dimensions[row_idx].height = 24

    sla_map = {
        "Critical": ("-22 คะแนน/จุด", "ต้องแก้ไขทันที (Immediate Blocker ก่อนขึ้น Production)"),
        "High": ("-12 คะแนน/จุด", "แก้ไขเร่งด่วนภายในรอบ Sprint ปัจจุบัน"),
        "Medium": ("-6 คะแนน/จุด", "วางแผนแก้ไขและเพิ่มการป้องกันเชิงลึก (Defense-in-Depth)"),
        "Low": ("-2 คะแนน/จุด", "ปรับปรุงตาม Best Practices เพื่อลดพื้นที่โจมตี"),
        "Info": ("0 คะแนน", "ข้อสังเกตเชิงสถาปัตยกรรมเพื่อรับทราบ"),
    }
    for sev_key in ("Critical", "High", "Medium", "Low", "Info"):
        row_idx += 1
        cnt = int(counts.get(sev_key, 0))
        w_txt, sla_txt = sla_map[sev_key]
        c1 = ws1.cell(row=row_idx, column=1, value=sev_key)
        c1.font = sev_fonts[sev_key]
        c1.fill = sev_fills[sev_key]
        c2 = ws1.cell(row=row_idx, column=2, value=cnt)
        c2.font = sev_fonts[sev_key] if cnt > 0 else body_font
        c2.alignment = Alignment(horizontal="center", vertical="center")
        c3 = ws1.cell(row=row_idx, column=3, value=w_txt)
        c3.font = body_font
        c3.alignment = Alignment(horizontal="center", vertical="center")
        c4 = ws1.cell(row=row_idx, column=4, value=sla_txt)
        c4.font = body_font
        for col_i in range(1, 5):
            ws1.cell(row=row_idx, column=col_i).border = cell_border
        ws1.row_dimensions[row_idx].height = 21

    ws1.column_dimensions["A"].width = 34
    ws1.column_dimensions["B"].width = 42
    ws1.column_dimensions["C"].width = 34
    ws1.column_dimensions["D"].width = 48

    # -----------------------------------------------------------------
    # SHEET 2: รายการช่องโหว่และวิธีแก้ไข (Vulnerability Findings)
    # -----------------------------------------------------------------
    ws2 = wb.create_sheet(title="Vulnerability Findings")
    headers2 = [
        "ลำดับ",
        "รหัส (ID)",
        "ความรุนแรง (Severity)",
        "ชื่อช่องโหว่ (Vulnerability Title)",
        "หมวดหมู่ (Category)",
        "มาตรฐาน OWASP",
        "รหัส CWE",
        "ตำแหน่งที่พบ (Target / Location)",
        "รายละเอียดความเสี่ยง (Description)",
        "หลักฐานที่พบ (Evidence / Snippet)",
        "แนวทางแก้ไข (Remediation)",
    ]
    ws2.append(headers2)
    ws2.row_dimensions[1].height = 26
    for col_i in range(1, len(headers2) + 1):
        cell = ws2.cell(row=1, column=col_i)
        cell.font = th_font
        cell.fill = dark_header_fill
        cell.border = cell_border
        cell.alignment = Alignment(horizontal="center" if col_i <= 3 else "left", vertical="center", wrap_text=True)

    if not findings:
        ws2.append([1, "-", "PASS", "ไม่พบช่องโหว่ความเสี่ยงสูงในขอบเขตที่ตรวจสอบ", "-", standard, "-", target, "ผ่านเกณฑ์มาตรฐาน", "-", "-"])
    else:
        for idx, f in enumerate(findings, 1):
            sev = str(f.get("severity") or "Info")
            ev_text = str(f.get("evidence") or "")
            if f.get("code_snippet"):
                ev_text = (ev_text + "\n" + str(f.get("code_snippet"))).strip()
            row_vals = [
                idx,
                str(f.get("id") or f"SEC-{idx:03d}"),
                sev,
                str(f.get("title") or ""),
                str(f.get("category") or ""),
                str(f.get("owasp") or ""),
                str(f.get("cwe") or ""),
                str(f.get("target") or target),
                str(f.get("description") or ""),
                ev_text,
                str(f.get("remediation") or ""),
            ]
            ws2.append(row_vals)
            r_num = idx + 1
            ws2.row_dimensions[r_num].height = 42
            row_bg = zebra_fill if idx % 2 == 0 else white_fill
            for col_i in range(1, len(headers2) + 1):
                c = ws2.cell(row=r_num, column=col_i)
                c.border = cell_border
                if col_i == 3:
                    c.fill = sev_fills.get(sev, white_fill)
                    c.font = sev_fonts.get(sev, body_font)
                    c.alignment = Alignment(horizontal="center", vertical="top")
                else:
                    c.fill = row_bg
                    c.font = label_font if col_i == 4 else body_font
                    c.alignment = Alignment(
                        horizontal="center" if col_i in (1, 2, 7) else "left",
                        vertical="top",
                        wrap_text=True,
                    )

    ws2.freeze_panes = "A2"
    ws2.auto_filter.ref = f"A1:{get_column_letter(len(headers2))}{max(2, len(findings) + 1)}"
    col_widths2 = [8, 13, 16, 38, 24, 28, 12, 36, 46, 42, 48]
    for i, w in enumerate(col_widths2, 1):
        ws2.column_dimensions[get_column_letter(i)].width = w

    # -----------------------------------------------------------------
    # SHEET 3: Security Headers & TLS Matrix
    # -----------------------------------------------------------------
    ws3 = wb.create_sheet(title="Security Headers & TLS")
    headers3 = ["ลำดับ", "รายการตรวจสอบ (Header / Check)", "สถานะ (Status)", "ค่าที่ตรวจพบ (Detected Value)", "คำแนะนำ (Recommendation)"]
    ws3.append(headers3)
    ws3.row_dimensions[1].height = 25
    for col_i in range(1, len(headers3) + 1):
        c = ws3.cell(row=1, column=col_i)
        c.font = th_font
        c.fill = dark_header_fill
        c.border = cell_border
        c.alignment = Alignment(horizontal="center" if col_i in (1, 3) else "left", vertical="center")

    for idx, hc in enumerate(header_checks, 1):
        st = str(hc.get("status") or "info").upper()
        ws3.append([idx, str(hc.get("header") or ""), st, str(hc.get("value") or ""), str(hc.get("recommendation") or "")])
        r_num = idx + 1
        ws3.row_dimensions[r_num].height = 24
        for col_i in range(1, 6):
            c = ws3.cell(row=r_num, column=col_i)
            c.border = cell_border
            c.font = body_font
            c.alignment = Alignment(horizontal="center" if col_i in (1, 3) else "left", vertical="center", wrap_text=True)
            if col_i == 3:
                if st == "PASS":
                    c.fill = PatternFill(start_color="D1FAE5", end_color="D1FAE5", fill_type="solid")
                    c.font = Font(name="Tahoma", size=10, bold=True, color="065F46")
                elif st == "WARN":
                    c.fill = sev_fills["Medium"]
                    c.font = sev_fonts["Medium"]
                else:
                    c.fill = sev_fills["Critical"]
                    c.font = sev_fonts["Critical"]

    ws3.freeze_panes = "A2"
    for i, w in enumerate([8, 34, 15, 48, 52], 1):
        ws3.column_dimensions[get_column_letter(i)].width = w

    # -----------------------------------------------------------------
    # SHEET 4: Attack Surface & Crawled Assets
    # -----------------------------------------------------------------
    ws4 = wb.create_sheet(title="Attack Surface & Assets")
    headers4 = ["ลำดับ", "ประเภท (Type)", "HTTP Method", "URL / Endpoint", "HTTP Status", "Latency (ms)", "Content-Type / หมายเหตุ"]
    ws4.append(headers4)
    ws4.row_dimensions[1].height = 25
    for col_i in range(1, len(headers4) + 1):
        c = ws4.cell(row=1, column=col_i)
        c.font = th_font
        c.fill = dark_header_fill
        c.border = cell_border

    asset_idx = 0
    for pg in attack_surface.get("crawled_pages") or []:
        asset_idx += 1
        ws4.append([
            asset_idx,
            "Crawled Page / Endpoint",
            str(pg.get("method") or "GET"),
            str(pg.get("url") or ""),
            pg.get("status_code") or "-",
            pg.get("latency_ms") or 0,
            str(pg.get("problem") and f"ยังไม่ได้ตรวจ: {pg['problem']}" or pg.get("content_type") or pg.get("note") or pg.get("error") or ""),
        ])
    for api_str in attack_surface.get("discovered_apis") or []:
        asset_idx += 1
        parts = str(api_str).split(" ", 1)
        m_str = parts[0] if len(parts) == 2 else "GET"
        u_str = parts[1] if len(parts) == 2 else str(api_str)
        ws4.append([asset_idx, "Discovered API Route", m_str, u_str, "-", "-", "Extracted from DOM / JS Bundle"])

    for r_num in range(2, asset_idx + 2):
        ws4.row_dimensions[r_num].height = 21
        for col_i in range(1, 8):
            c = ws4.cell(row=r_num, column=col_i)
            c.border = cell_border
            c.font = body_font
            c.alignment = Alignment(horizontal="center" if col_i in (1, 3, 5, 6) else "left", vertical="center")

    ws4.freeze_panes = "A2"
    for i, w in enumerate([8, 24, 14, 54, 14, 15, 36], 1):
        ws4.column_dimensions[get_column_letter(i)].width = w

    rows5 = review_rows(scan_meta.get("system_review"))
    if rows5:
        ws5 = wb.create_sheet(title="การป้องกันที่ควรมี")
        for row in [("ส่วนของระบบ", "สิ่งที่ต้องตรวจ", "สถานะ", "เหตุผล / หลักฐาน", "สิ่งที่ควรทำ"), *rows5, (REVIEW_NOTE,)]:
            ws5.append(row)
        for r_num in range(1, len(rows5) + 2):
            for col_i in range(1, 6):
                c = ws5.cell(row=r_num, column=col_i)
                c.border = cell_border
                c.font = th_font if r_num == 1 else body_font
                c.alignment = Alignment(vertical="center" if r_num == 1 else "top", wrap_text=True)
                if r_num == 1:
                    c.fill = dark_header_fill
        ws5.freeze_panes = "A2"
        for i, w in enumerate([28, 32, 20, 56, 56], 1):
            ws5.column_dimensions[get_column_letter(i)].width = w

    out = io.BytesIO()
    wb.save(out)
    out.seek(0)
    return out.getvalue()


# =========================================================================
# 5. SPECTRA QA SECURITY VERIFICATION CERTIFICATE (LANDSCAPE A4 PDF)
# =========================================================================

SCAN_MODE_CERT_LABELS = {
    "web_url": "Live Web & SPA Security Audit (DAST)",
    "api_collection": "Project API Collection Security Audit",
    "source_code": "Source Code Static Security Audit (SAST)",
    "paste": "Source Code Static Security Audit (SAST)",
    "github": "GitHub Repository Security Audit (SAST)",
}


def build_certificate_metadata(scan_data: Dict[str, Any]) -> Dict[str, Any]:
    """Builds canonical, tamper-evident metadata for a Zero-Vulnerability Security Certificate."""
    target = str(scan_data.get("target") or scan_data.get("target_label") or "Verified Application").strip()
    raw_stds = scan_data.get("standards") or scan_data.get("standard") or "OWASP Top 10 (2021)"
    standards_list, standard_display = normalize_security_standards(raw_stds)
    scan_mode = str(scan_data.get("scan_mode") or "web_url").strip().lower()
    scan_mode_label = SCAN_MODE_CERT_LABELS.get(scan_mode, scan_mode.upper())
    score = int(scan_data.get("security_score", 100))
    grade = str(scan_data.get("grade") or ("A+" if score >= 100 else "A")).strip()
    if score >= 100 and grade.upper() == "A":
        grade = "A+"

    project_name = str(scan_data.get("project_name") or "Spectra QA Enterprise Workspace").strip()
    project_code = str(scan_data.get("project_code") or "").strip()
    project_display = f"{project_code} — {project_name}" if project_code and project_code not in project_name else project_name

    signatory_name = str(scan_data.get("signatory_name") or "Spectra QA Security Assurance").strip()
    signatory_title = str(scan_data.get("signatory_title") or "Lead QA Security Architect").strip()
    organization = str(scan_data.get("organization") or "Spectra QA Enterprise Platform").strip()

    meta = scan_data.get("scan_meta") if isinstance(scan_data.get("scan_meta"), dict) else {}
    raw_ts = str(meta.get("timestamp") or scan_data.get("created_at") or datetime.now().isoformat())
    try:
        dt = datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
    except Exception:
        dt = datetime.now()

    issued_date_str = dt.strftime("%d %B %Y")
    issued_time_str = dt.strftime("%H:%M")
    date_compact = dt.strftime("%Y%m%d")

    scan_id = str(scan_data.get("scan_id") or scan_data.get("id") or "").strip()
    digest_source = f"{scan_id}|{project_display}|{target}|{standard_display}|{score}|{dt.strftime('%Y-%m-%dT%H:%M')}"
    full_hash = hashlib.sha256(digest_source.encode("utf-8")).hexdigest().upper()
    serial_no = f"SQA-CERT-{date_compact}-{full_hash[:6]}"
    verify_hash = f"SHA256-{full_hash[:16]}"

    pages_scanned = int(meta.get("pages_scanned") or 1)
    duration_sec = meta.get("duration_sec")

    return {
        "serial_no": serial_no,
        "verify_hash": verify_hash,
        "target": target,
        "standards": standards_list,
        "standard_display": standard_display,
        "scan_mode": scan_mode,
        "scan_mode_label": scan_mode_label,
        "score": score,
        "grade": grade,
        "vulnerabilities_found": int(scan_data.get("vulnerabilities_found") or 0),
        "project_display": project_display,
        "signatory_name": signatory_name,
        "signatory_title": signatory_title,
        "organization": organization,
        "issued_date": issued_date_str,
        "issued_time": issued_time_str,
        "pages_scanned": pages_scanned,
        "duration_sec": duration_sec,
    }


def build_security_certificate_html(scan_data: Dict[str, Any]) -> str:
    """
    Renders a full-bleed Landscape A4 Security Verification Certificate HTML document
    aligned with the Spectra QA Obsidian + Neon Iris (#6366f1) + Plasma Violet (#a855f7) + Emerald (#10b981) theme.
    """
    c = build_certificate_metadata(scan_data)
    esc = html.escape

    std_pills_html = "".join(
        f"""<span class="std-pill">
            <svg width="7" height="7" viewBox="0 0 8 8"><circle cx="4" cy="4" r="4" fill="#818cf8"/></svg>
            <span>{esc(s)}</span>
        </span>"""
        for s in c["standards"]
    )

    duration_badge = (
        f" &bull; Audit Time: {esc(str(c['duration_sec']))}s"
        if c.get("duration_sec") is not None
        else ""
    )

    logo_data_uri = ""
    try:
        import base64
        repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for rel_logo in (
            os.path.join("svelte-app", "public", "spectra-logo.png"),
            os.path.join("svelte-app", "dist", "spectra-logo.png"),
        ):
            candidate = os.path.join(repo_root, rel_logo)
            if os.path.isfile(candidate):
                with open(candidate, "rb") as lf:
                    logo_data_uri = "data:image/png;base64," + base64.b64encode(lf.read()).decode("ascii")
                break
    except Exception:
        logo_data_uri = ""

    brand_emblem_html = (
        f'<img src="{logo_data_uri}" alt="Spectra QA Logo" />'
        if logo_data_uri
        else """<svg width="24" height="24" viewBox="0 0 24 24" fill="none">
                <defs>
                  <linearGradient id="shieldGrad" x1="0" y1="0" x2="24" y2="24" gradientUnits="userSpaceOnUse">
                    <stop offset="0%" stop-color="#818cf8"/>
                    <stop offset="55%" stop-color="#c084fc"/>
                    <stop offset="100%" stop-color="#34d399"/>
                  </linearGradient>
                </defs>
                <path d="M12 2.5L4 6v5.8c0 5.1 3.4 9.6 8 10.7 4.6-1.1 8-5.6 8-10.7V6l-8-3.5z" stroke="url(#shieldGrad)" stroke-width="2" fill="rgba(99,102,241,0.16)"/>
                <path d="M8.8 12.2l2.2 2.2 4.4-4.6" stroke="#6ee7b7" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
              </svg>"""
    )

    return f"""<!DOCTYPE html>
<html lang="th">
<head>
<meta charset="UTF-8" />
<title>Spectra QA Security Verification Certificate — {esc(c['serial_no'])}</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700;800&family=Prompt:wght@300;400;500;600;700&family=JetBrains+Mono:wght@500;600;700&display=swap');

  @page {{
    size: 297mm 210mm;
    margin: 0;
  }}

  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
    -webkit-print-color-adjust: exact !important;
    print-color-adjust: exact !important;
  }}

  html, body {{
    width: 297mm;
    height: 210mm;
    overflow: hidden;
    background: #070912;
    color: #f8fafc;
    font-family: 'Prompt', 'Sarabun', 'Segoe UI', Tahoma, sans-serif;
  }}

  .cert-canvas {{
    position: relative;
    width: 297mm;
    height: 210mm;
    background:
      radial-gradient(ellipse 68% 58% at 14% 12%, rgba(99, 102, 241, 0.24) 0%, transparent 65%),
      radial-gradient(ellipse 56% 52% at 88% 88%, rgba(168, 85, 247, 0.20) 0%, transparent 65%),
      radial-gradient(ellipse 42% 40% at 84% 16%, rgba(16, 185, 129, 0.14) 0%, transparent 60%),
      linear-gradient(145deg, #070912 0%, #0b0f1e 50%, #090c18 100%);
    padding: 9.5mm;
    overflow: hidden;
  }}

  /* Subtle precision security grid background */
  .grid-overlay {{
    position: absolute;
    inset: 0;
    background-image:
      linear-gradient(rgba(99, 102, 241, 0.055) 1px, transparent 1px),
      linear-gradient(90deg, rgba(99, 102, 241, 0.055) 1px, transparent 1px);
    background-size: 14mm 14mm;
    pointer-events: none;
  }}

  /* Top rainbow-iris specular accent bar */
  .top-ribbon {{
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 2.2mm;
    background: linear-gradient(90deg, #6366f1 0%, #a855f7 48%, #10b981 100%);
  }}

  /* Outer & Inner Security Borders */
  .outer-frame {{
    position: relative;
    z-index: 2;
    width: 100%;
    height: 100%;
    border: 1.5px solid rgba(129, 140, 248, 0.42);
    border-radius: 6mm;
    padding: 3.2mm;
    background: rgba(10, 13, 25, 0.56);
    box-shadow: inset 0 0 42px rgba(99, 102, 241, 0.10);
  }}

  .inner-frame {{
    position: relative;
    width: 100%;
    height: 100%;
    border: 1px solid rgba(52, 211, 153, 0.28);
    border-radius: 4mm;
    padding: 8mm 12mm 7.5mm 12mm;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}

  /* Ornamental Corner Brackets */
  .corner {{
    position: absolute;
    width: 11mm;
    height: 11mm;
    pointer-events: none;
  }}
  .corner.tl {{ top: -1px; left: -1px; border-top: 2.5px solid #818cf8; border-left: 2.5px solid #818cf8; border-top-left-radius: 4mm; }}
  .corner.tr {{ top: -1px; right: -1px; border-top: 2.5px solid #34d399; border-right: 2.5px solid #34d399; border-top-right-radius: 4mm; }}
  .corner.bl {{ bottom: -1px; left: -1px; border-bottom: 2.5px solid #a855f7; border-left: 2.5px solid #a855f7; border-bottom-left-radius: 4mm; }}
  .corner.br {{ bottom: -1px; right: -1px; border-bottom: 2.5px solid #818cf8; border-right: 2.5px solid #818cf8; border-bottom-right-radius: 4mm; }}

  /* Header Bar */
  .cert-header {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding-bottom: 4.5mm;
    border-bottom: 1px solid rgba(148, 163, 184, 0.16);
  }}

  .brand-lockup {{
    display: flex;
    align-items: center;
    gap: 3.8mm;
  }}

  .brand-shield {{
    width: 12mm;
    height: 12mm;
    padding: 0;
    border-radius: 3mm;
    background: #080912;
    border: 1px solid rgba(168, 85, 247, 0.45);
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
    box-shadow: 0 0 18px rgba(99, 102, 241, 0.28);
  }}

  .brand-shield img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }}

  .brand-name {{
    font-family: 'Outfit', 'Prompt', sans-serif;
    font-size: 16pt;
    font-weight: 800;
    letter-spacing: 0.10em;
    color: #f8fafc;
    line-height: 1.05;
  }}

  .brand-sub {{
    font-family: 'Outfit', sans-serif;
    font-size: 7.2pt;
    letter-spacing: 0.18em;
    color: #94a3b8;
    margin-top: 1mm;
    text-transform: uppercase;
  }}

  .header-right {{
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 1.6mm;
  }}

  .verified-pill {{
    display: inline-flex;
    align-items: center;
    gap: 2mm;
    padding: 1.2mm 3.6mm;
    border-radius: 999px;
    background: rgba(16, 185, 129, 0.14);
    border: 1px solid rgba(52, 211, 153, 0.52);
    color: #6ee7b7;
    font-family: 'Outfit', sans-serif;
    font-size: 7.8pt;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
  }}

  .serial-tag {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 8pt;
    color: #cbd5e1;
    letter-spacing: 0.04em;
  }}

  /* Main Body Proclamation */
  .cert-body {{
    text-align: center;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 3.4mm;
    padding: 2mm 0;
  }}

  .eyebrow {{
    font-family: 'Outfit', sans-serif;
    font-size: 8.8pt;
    font-weight: 700;
    letter-spacing: 0.28em;
    text-transform: uppercase;
    color: #a5b4fc;
  }}

  .main-title {{
    font-size: 23.5pt;
    font-weight: 700;
    letter-spacing: -0.01em;
    line-height: 1.18;
    color: #f8fafc;
  }}

  .proclamation-copy {{
    font-size: 9.8pt;
    color: #cbd5e1;
    max-width: 215mm;
    line-height: 1.5;
  }}

  /* Target & Project Showcase Box */
  .target-showcase {{
    width: 100%;
    max-width: 228mm;
    background: linear-gradient(135deg, rgba(17, 22, 41, 0.92) 0%, rgba(22, 25, 48, 0.84) 100%);
    border: 1px solid rgba(129, 140, 248, 0.34);
    border-radius: 3.6mm;
    padding: 4.2mm 7mm;
    display: grid;
    grid-template-columns: 1.15fr 1.6fr 1.05fr;
    gap: 5mm;
    text-align: left;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.32);
  }}

  .meta-col {{
    display: flex;
    flex-direction: column;
    gap: 0.8mm;
    min-width: 0;
  }}

  .meta-col.bordered {{
    border-left: 1px solid rgba(148, 163, 184, 0.16);
    padding-left: 5mm;
  }}

  .meta-label {{
    font-family: 'Outfit', 'Prompt', sans-serif;
    font-size: 7.2pt;
    font-weight: 600;
    letter-spacing: 0.10em;
    text-transform: uppercase;
    color: #94a3b8;
  }}

  .meta-val {{
    font-size: 10.6pt;
    font-weight: 600;
    color: #f8fafc;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }}

  .meta-val.mono {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 9.6pt;
    color: #a5b4fc;
  }}

  /* Standards Row */
  .standards-section {{
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 2mm;
    margin-top: 0.8mm;
  }}

  .standards-label {{
    font-size: 7.8pt;
    color: #94a3b8;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    font-family: 'Outfit', 'Prompt', sans-serif;
  }}

  .standards-row {{
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 2.4mm;
  }}

  .std-pill {{
    display: inline-flex;
    align-items: center;
    gap: 1.6mm;
    padding: 1.3mm 3.4mm;
    border-radius: 2.2mm;
    background: rgba(99, 102, 241, 0.14);
    border: 1px solid rgba(129, 140, 248, 0.40);
    color: #e2e8f0;
    font-size: 8.3pt;
    font-weight: 500;
  }}

  /* Footer 3-Column Grid */
  .cert-footer {{
    display: grid;
    grid-template-columns: 1fr auto 1fr;
    align-items: end;
    gap: 8mm;
    padding-top: 4mm;
    border-top: 1px solid rgba(148, 163, 184, 0.16);
  }}

  .metrics-box {{
    display: flex;
    align-items: center;
    gap: 4mm;
    background: rgba(15, 20, 36, 0.72);
    border: 1px solid rgba(52, 211, 153, 0.28);
    border-radius: 3mm;
    padding: 3.2mm 4.6mm;
  }}

  .score-ring {{
    width: 15.5mm;
    height: 15.5mm;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(16, 185, 129, 0.22) 0%, rgba(16, 185, 129, 0.06) 70%);
    border: 2px solid #10b981;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }}

  .score-grade {{
    font-family: 'Outfit', sans-serif;
    font-size: 13pt;
    font-weight: 800;
    color: #6ee7b7;
    line-height: 1;
  }}

  .score-pts {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 6.8pt;
    color: #a7f3d0;
    margin-top: 0.5mm;
  }}

  .metrics-list {{
    display: flex;
    flex-direction: column;
    gap: 0.7mm;
    font-size: 8pt;
    color: #cbd5e1;
  }}

  .metrics-list strong {{
    color: #ffffff;
    font-weight: 600;
  }}

  .metrics-list .zero-ok {{
    color: #34d399;
    font-weight: 700;
  }}

  /* Official Seal */
  .seal-wrap {{
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    margin-bottom: -1mm;
  }}

  /* Signatory Block */
  .signatory-box {{
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    text-align: right;
    gap: 1.2mm;
  }}

  .sig-script {{
    font-family: 'Outfit', 'Prompt', sans-serif;
    font-size: 13pt;
    font-weight: 700;
    letter-spacing: 0.03em;
    color: #e0e7ff;
    padding-bottom: 1.4mm;
    border-bottom: 1px solid rgba(129, 140, 248, 0.45);
    min-width: 66mm;
  }}

  .sig-title {{
    font-size: 8.2pt;
    color: #cbd5e1;
    font-weight: 500;
  }}

  .sig-org {{
    font-size: 7.4pt;
    color: #94a3b8;
  }}

  .hash-badge {{
    margin-top: 1.2mm;
    font-family: 'JetBrains Mono', monospace;
    font-size: 6.9pt;
    color: #94a3b8;
    background: rgba(15, 23, 42, 0.8);
    border: 1px solid rgba(148, 163, 184, 0.22);
    padding: 0.8mm 2.4mm;
    border-radius: 1.5mm;
  }}
</style>
</head>
<body>
  <div class="cert-canvas">
    <div class="top-ribbon"></div>
    <div class="grid-overlay"></div>

    <div class="outer-frame">
      <div class="inner-frame">
        <div class="corner tl"></div>
        <div class="corner tr"></div>
        <div class="corner bl"></div>
        <div class="corner br"></div>

        <!-- TOP HEADER -->
        <header class="cert-header">
          <div class="brand-lockup">
            <div class="brand-shield">
              {brand_emblem_html}
            </div>
            <div>
              <div class="brand-name">SPECTRA QA</div>
              <div class="brand-sub">Enterprise Security Assurance &amp; Audit Platform</div>
            </div>
          </div>

          <div class="header-right">
            <div class="verified-pill">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#34d399" stroke-width="2.6">
                <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>
                <polyline points="22 4 12 14.01 9 11.01"/>
              </svg>
              <span>NO VULNERABILITIES FOUND</span>
            </div>
            <div class="serial-tag">CERT NO: {esc(c['serial_no'])}</div>
          </div>
        </header>

        <!-- CENTERPIECE PROCLAMATION -->
        <main class="cert-body">
          <div class="eyebrow">Certificate of Security Verification</div>
          <h1 class="main-title">ใบรับรองผลการตรวจสอบความปลอดภัยระบบ</h1>
          <p class="proclamation-copy">
            ขอยืนยันว่าแอปพลิเคชัน / ระบบเป้าหมายดังต่อไปนี้ ได้รับการสแกนความปลอดภัยด้วยระบบอัตโนมัติ
            โดย <strong>ไม่พบช่องโหว่ในขอบเขตที่สแกน</strong><br/>ทั้งนี้ไม่ใช่การรับรองว่าระบบผ่านมาตรฐานที่อ้างอิงครบทุกข้อ
          </p>

          <div class="target-showcase">
            <div class="meta-col">
              <span class="meta-label">โครงการ (Project)</span>
              <span class="meta-val">{esc(c['project_display'])}</span>
            </div>
            <div class="meta-col bordered">
              <span class="meta-label">ระบบ / เป้าหมายที่สแกน (Scanned Target)</span>
              <span class="meta-val mono">{esc(c['target'])}</span>
            </div>
            <div class="meta-col bordered">
              <span class="meta-label">ขอบเขตการทดสอบ (Audit Scope)</span>
              <span class="meta-val">{esc(c['scan_mode_label'])}</span>
            </div>
          </div>

          <div class="standards-section">
            <div class="standards-label">มาตรฐานที่ใช้อ้างอิงในการสแกน (Reference Standards)</div>
            <div class="standards-row">
              {std_pills_html}
            </div>
          </div>
        </main>

        <!-- FOOTER: METRICS + SEAL + SIGNATORY -->
        <footer class="cert-footer">
          <div class="metrics-box">
            <div class="score-ring">
              <span class="score-grade">{esc(c['grade'])}</span>
              <span class="score-pts">{c['score']}/100</span>
            </div>
            <div class="metrics-list">
              <div>สถานะการประเมิน: <span class="zero-ok">ไม่พบช่องโหว่ในขอบเขตที่สแกน</span></div>
              <div>วันที่ออกใบรับรอง: <strong>{esc(c['issued_date'])} &bull; {esc(c['issued_time'])}</strong></div>
              <div>ขอบเขตที่ตรวจ: <strong>{c['pages_scanned']} Asset(s)</strong>{duration_badge}</div>
            </div>
          </div>

          <!-- Official Vector Verified Seal -->
          <div class="seal-wrap">
            <svg width="96" height="96" viewBox="0 0 120 120" fill="none">
              <defs>
                <linearGradient id="sealRing" x1="0" y1="0" x2="120" y2="120" gradientUnits="userSpaceOnUse">
                  <stop offset="0%" stop-color="#818cf8"/>
                  <stop offset="50%" stop-color="#a855f7"/>
                  <stop offset="100%" stop-color="#10b981"/>
                </linearGradient>
                <radialGradient id="sealBg" cx="50%" cy="50%" r="50%">
                  <stop offset="0%" stop-color="#151b33"/>
                  <stop offset="100%" stop-color="#090d1a"/>
                </radialGradient>
              </defs>
              <circle cx="60" cy="60" r="54" fill="url(#sealBg)" stroke="url(#sealRing)" stroke-width="2.5"/>
              <circle cx="60" cy="60" r="47" stroke="rgba(129,140,248,0.45)" stroke-width="1" stroke-dasharray="3 3"/>
              <circle cx="60" cy="60" r="36" fill="rgba(16,185,129,0.10)" stroke="rgba(52,211,153,0.65)" stroke-width="1.5"/>
              <path d="M60 35l-16 6.8v11.6c0 10.2 6.8 19.3 16 21.6 9.2-2.3 16-11.4 16-21.6V41.8L60 35z" fill="rgba(99,102,241,0.22)" stroke="url(#sealRing)" stroke-width="2"/>
              <path d="M52.5 54.5l5 5.2 10.5-10.8" stroke="#34d399" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
              <text x="60" y="96" text-anchor="middle" fill="#a7f3d0" font-family="Outfit, sans-serif" font-size="7.2" font-weight="700" letter-spacing="1.8">VERIFIED</text>
              <text x="60" y="21" text-anchor="middle" fill="#c7d2fe" font-family="Outfit, sans-serif" font-size="6.6" font-weight="700" letter-spacing="1.6">SPECTRA QA</text>
            </svg>
          </div>

          <div class="signatory-box">
            <div class="sig-script">{esc(c['signatory_name'])}</div>
            <div class="sig-title">{esc(c['signatory_title'])}</div>
            <div class="sig-org">{esc(c['organization'])}</div>
            <div class="hash-badge">DIGEST: {esc(c['verify_hash'])}</div>
          </div>
        </footer>
      </div>
    </div>
  </div>
</body>
</html>
"""


def generate_security_certificate_pdf_bytes(scan_data: Dict[str, Any]) -> bytes:
    """
    Renders the Spectra QA Security Verification Certificate to a full-bleed Landscape A4 PDF
    using Playwright Headless Chromium.
    """
    html_doc = build_security_certificate_html(scan_data)
    tmp_path = None
    try:
        from playwright.sync_api import sync_playwright

        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp_path = tmp.name

        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                    "--font-render-hinting=none",
                ],
            )
            page = browser.new_page(viewport={"width": 1122, "height": 793})
            page.set_content(html_doc, wait_until="load", timeout=30000)
            try:
                page.evaluate("() => document.fonts ? document.fonts.ready : Promise.resolve()")
            except Exception:
                pass
            page.pdf(
                path=tmp_path,
                format="A4",
                landscape=True,
                print_background=True,
                prefer_css_page_size=True,
                margin={"top": "0", "bottom": "0", "left": "0", "right": "0"},
            )
            browser.close()

        with open(tmp_path, "rb") as f:
            pdf_bytes = f.read()
        if not pdf_bytes:
            raise RuntimeError("Generated PDF certificate is empty")
        return pdf_bytes
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass


def generate_security_html_report(scan_data: Dict[str, Any]) -> str:
    """
    Generates a standalone, print-ready dark-theme Spectra QA HTML Security Report
    with embedded logo, KPI summary, Exit Criteria Quality Gate, and all findings.
    """
    import base64

    esc = html.escape
    target = str(scan_data.get("target") or scan_data.get("target_label") or "Target System")
    scan_mode = str(scan_data.get("scan_mode") or "security_audit")
    standard = str(scan_data.get("standard") or "OWASP Top 10 (2021)")
    score = int(scan_data.get("security_score") if scan_data.get("security_score") is not None else 100)
    grade = str(scan_data.get("grade") or "A")
    counts = scan_data.get("severity_counts") if isinstance(scan_data.get("severity_counts"), dict) else {}
    findings = scan_data.get("findings") if isinstance(scan_data.get("findings"), list) else []
    exit_criteria = scan_data.get("exit_criteria") if isinstance(scan_data.get("exit_criteria"), dict) else None
    meta = scan_data.get("scan_meta") if isinstance(scan_data.get("scan_meta"), dict) else {}
    ts = str(meta.get("timestamp") or datetime.now().strftime("%Y-%m-%d %H:%M:%S"))[:19].replace("T", " ")

    logo_src = ""
    try:
        repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for rel in (
            os.path.join("svelte-app", "public", "spectra-logo.png"),
            os.path.join("svelte-app", "dist", "spectra-logo.png"),
        ):
            cand = os.path.join(repo_root, rel)
            if os.path.isfile(cand):
                with open(cand, "rb") as lf:
                    logo_src = "data:image/png;base64," + base64.b64encode(lf.read()).decode("ascii")
                break
    except Exception:
        logo_src = ""

    crit = int(counts.get("Critical", 0))
    high = int(counts.get("High", 0))
    med = int(counts.get("Medium", 0))
    low = int(counts.get("Low", 0))
    info = int(counts.get("Info", 0))

    review_html = ""
    rows = review_rows(meta.get("system_review"))
    if rows:
        cell = 'style="padding:8px 10px;border-top:1px solid rgba(148,163,184,.25);text-align:left;vertical-align:top;"'
        head = "".join(f"<th {cell}>{h}</th>" for h in ("ส่วนของระบบ", "สิ่งที่ต้องตรวจ", "สถานะ", "เหตุผล / หลักฐาน", "สิ่งที่ควรทำ"))
        body = "".join("<tr>" + "".join(f"<td {cell}>{esc(v)}</td>" for v in row) + "</tr>" for row in rows)
        review_html = f"""<section style="margin-top:24px;"><h2 style="font-size:18px;">การป้องกันที่ระบบแบบนี้ควรมี</h2>
        <p style="font-size:13px;">{esc(REVIEW_NOTE)}</p>
        <table style="width:100%;border-collapse:collapse;font-size:13px;"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></section>"""

    qg_html = ""
    if exit_criteria:
        tone = esc(str(exit_criteria.get("tone") or "warning"))
        qg_html = f"""
        <section class="qg-banner tone-{tone}">
          <div>
            <span class="badge tag">{esc(str(exit_criteria.get("gate_status") or "DONE"))}</span>
            <strong>{esc(str(exit_criteria.get("gate_label") or ""))}</strong>
          </div>
          <div class="meta-line">Blockers: {int(exit_criteria.get("blocker_count", 0))} • Warnings: {int(exit_criteria.get("warning_count", 0))}</div>
        </section>"""

    unchecked = incomplete_reasons(scan_data)
    score_text = "ไม่มีคะแนน" if unchecked else f"{score}/100 (Grade {grade})"
    cards_parts: List[str] = []
    if unchecked:
        cards_parts.append(
            '<div class="incomplete"><strong>สแกนไม่สำเร็จหรือไม่ครบ ยังสรุปว่าผ่านไม่ได้</strong><ul>'
            + "".join(f"<li>{esc(r)}</li>" for r in unchecked) + "</ul></div>"
        )
    elif not findings:
        cards_parts.append(
            '<div class="empty-pass">ผ่านการตรวจสอบ 100% — ไม่พบช่องโหว่ความปลอดภัย (0 Vulnerabilities)</div>'
        )
    if findings:
        for idx, f in enumerate(findings, start=1):
            sev = str(f.get("severity") or "Info")
            sev_cls = sev.lower()
            ev_html = f'<div class="evidence-box">Evidence: {esc(str(f.get("evidence")))}</div>' if f.get("evidence") else ""
            rem_html = (
                f'<div class="remediation-box"><strong>แนวทางแก้ไข (Remediation):</strong> {esc(str(f.get("remediation")))}</div>'
                if f.get("remediation")
                else ""
            )
            diff_badge = ""
            if f.get("diff_status"):
                ds = str(f.get("diff_status")).upper()
                diff_badge = f'<span class="badge diff-{ds.lower()}">{esc(ds)}</span>'
            cards_parts.append(
                f"""<article class="finding-card sev-{esc(sev_cls)}">
                  <div class="finding-top">
                    <div class="finding-badges">
                      <span class="badge {esc(sev_cls)}">{esc(sev.upper())}</span>
                      {diff_badge}
                      <span class="badge tag">{esc(str(f.get("owasp") or ""))}</span>
                      <span class="badge tag">{esc(str(f.get("cwe") or ""))}</span>
                    </div>
                    <span class="meta-line">{esc(str(f.get("id") or f"F-{idx:03d}"))}</span>
                  </div>
                  <h3 class="finding-title">{idx}. {esc(str(f.get("title") or "Security Finding"))}</h3>
                  <div class="meta-line">Target: <code>{esc(str(f.get("target") or target))}</code></div>
                  <p class="finding-desc">{esc(str(f.get("description") or ""))}</p>
                  {ev_html}
                  {rem_html}
                </article>"""
            )

    findings_html = "\n".join(cards_parts)
    logo_img = f'<img src="{logo_src}" alt="Spectra QA Logo" />' if logo_src else ""

    return f"""<!DOCTYPE html>
<html lang="th">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Spectra QA Security Report — {esc(target)}</title>
  <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;600;700&family=Outfit:wght@600;700;800&family=Prompt:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <style>
    :root {{ --bg:#090b12; --surf:#111420; --border:rgba(255,255,255,.1); --text:#f8fafc; --sec:#cbd5e1; --muted:#94a3b8; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--bg); color:var(--text); font-family:'Prompt',sans-serif; line-height:1.55; }}
    .wrap {{ max-width:1080px; margin:0 auto; padding:32px 20px 56px; display:flex; flex-direction:column; gap:22px; }}
    .head {{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px; padding:22px 24px; border-radius:20px; background:var(--surf); border:1px solid var(--border); }}
    .brand {{ display:flex; align-items:center; gap:14px; }}
    .logo {{ width:48px; height:48px; border-radius:12px; overflow:hidden; background:#080912; border:1px solid rgba(168,85,247,.45); }}
    .logo img {{ width:100%; height:100%; object-fit:cover; display:block; }}
    h1 {{ margin:0; font-family:'Outfit','Prompt',sans-serif; font-size:1.35rem; }}
    .sub {{ font-size:.82rem; color:var(--muted); }}
    .btn-print {{ padding:8px 14px; border-radius:12px; border:1px solid rgba(129,140,248,.4); background:rgba(99,102,241,.18); color:#c7d2fe; font-family:inherit; font-weight:600; cursor:pointer; }}
    .kpis {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; }}
    .kpi {{ padding:16px 18px; border-radius:12px; background:var(--surf); border:1px solid var(--border); }}
    .kpi-l {{ font-size:.75rem; color:var(--muted); display:block; }}
    .kpi-v {{ font-family:'Outfit',sans-serif; font-size:1.6rem; font-weight:800; }}
    .qg-banner {{ padding:14px 18px; border-radius:12px; background:rgba(99,102,241,.08); border:1px solid rgba(129,140,248,.35); display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; }}
    .qg-banner.tone-critical {{ background:rgba(244,63,94,.09); border-color:rgba(244,63,94,.45); }}
    .qg-banner.tone-pass {{ background:rgba(16,185,129,.09); border-color:rgba(16,185,129,.45); }}
    .finding-card {{ padding:16px 18px; border-radius:12px; background:var(--surf); border:1px solid var(--border); display:flex; flex-direction:column; gap:8px; }}
    .finding-card.sev-critical,.finding-card.sev-high {{ border-left:3px solid #f43f5e; }}
    .finding-card.sev-medium {{ border-left:3px solid #f59e0b; }}
    .finding-card.sev-low {{ border-left:3px solid #06b6d4; }}
    .finding-top {{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; }}
    .finding-badges {{ display:flex; flex-wrap:wrap; gap:6px; }}
    .badge {{ padding:2px 8px; border-radius:8px; font-family:'JetBrains Mono',monospace; font-size:.7rem; font-weight:700; }}
    .badge.critical,.badge.high {{ background:rgba(244,63,94,.18); color:#fda4af; }}
    .badge.medium {{ background:rgba(245,158,11,.18); color:#fcd34d; }}
    .badge.low,.badge.info {{ background:rgba(6,182,212,.16); color:#67e8f9; }}
    .badge.tag {{ background:rgba(99,102,241,.16); color:#c7d2fe; }}
    .badge.diff-new {{ background:rgba(244,63,94,.25); color:#fecdd3; }}
    .badge.diff-open {{ background:rgba(245,158,11,.22); color:#fde68a; }}
    .finding-title {{ margin:0; font-size:.98rem; }}
    .finding-desc {{ margin:0; font-size:.85rem; color:var(--sec); }}
    .meta-line {{ font-family:'JetBrains Mono',monospace; font-size:.75rem; color:var(--muted); }}
    .evidence-box {{ padding:8px 10px; border-radius:8px; background:rgba(255,255,255,.03); border:1px solid var(--border); font-family:'JetBrains Mono',monospace; font-size:.76rem; color:#fcd34d; word-break:break-word; }}
    .remediation-box {{ padding:10px 12px; border-radius:8px; background:rgba(16,185,129,.08); border:1px solid rgba(52,211,153,.3); font-size:.83rem; color:#6ee7b7; }}
    .incomplete {{ padding:16px 18px; border-radius:12px; background:rgba(245,158,11,.1); border:1px solid rgba(245,158,11,.45); color:#fcd34d; }}
    .empty-pass {{ padding:24px; border-radius:12px; background:rgba(16,185,129,.1); border:1px solid rgba(52,211,153,.4); color:#6ee7b7; text-align:center; font-weight:600; }}
    @media (max-width:760px) {{ .kpis {{ grid-template-columns:repeat(2,minmax(0,1fr)); }} }}
    @media print {{ body {{ background:#fff; color:#0f172a; }} .btn-print {{ display:none; }} .head,.kpi,.finding-card {{ background:#fff; color:#0f172a; border-color:#cbd5e1; }} .finding-desc,.sub {{ color:#334155; }} }}
  </style>
</head>
<body>
  <div class="wrap">
    <header class="head">
      <div class="brand">
        <div class="logo">{logo_img}</div>
        <div>
          <h1>SPECTRA QA — Security Assessment Report</h1>
          <div class="sub">Target: <code>{esc(target)}</code> • Mode: {esc(scan_mode)} • Standard: {esc(standard)}</div>
        </div>
      </div>
      <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
        <span class="meta-line">{esc(ts)}</span>
        <button type="button" class="btn-print" onclick="window.print()">พิมพ์ / PDF</button>
      </div>
    </header>
    <section class="kpis">
      <div class="kpi"><span class="kpi-l">Security Score</span><span class="kpi-v">{esc(score_text)}</span></div>
      <div class="kpi"><span class="kpi-l">Total Findings</span><span class="kpi-v">{len(findings)}</span></div>
      <div class="kpi"><span class="kpi-l">Critical / High</span><span class="kpi-v" style="color:#fda4af;">{crit} / {high}</span></div>
      <div class="kpi"><span class="kpi-l">Medium / Low / Info</span><span class="kpi-v" style="color:#fcd34d;">{med} / {low} / {info}</span></div>
    </section>
    {qg_html}
    <section style="display:flex;flex-direction:column;gap:12px;">
      {findings_html}
    </section>
    {review_html}
  </div>
</body>
</html>"""


