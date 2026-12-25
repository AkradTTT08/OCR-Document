"""
Spectra QA — Official OWASP ZAP Headless DAST Integration Engine.

Connects to an internal-network Headless OWASP ZAP container (`ghcr.io/zaproxy/zaproxy:stable`)
via the official ZAP REST API (`ZAP_API_URL` + `ZAP_API_KEY`) to run:
  - `zap_baseline`: Traditional Spider + Passive Scan (non-intrusive, safe for quick & passive audits)
  - `zap_active`:   Traditional Spider + Passive Scan + Full Active Attack Scan (deep DAST)

Features:
  - Production target detection & mandatory confirmation guardrail before Active Scans
  - Multi-worker safe PostgreSQL job tracking (`qa_security_zap_jobs`) with real-time progress
  - Scoped ZAP Replacer rule injection for Bearer / Basic / Cookie / API Key / Custom Headers
    with guaranteed cleanup in `finally`
  - Unified conversion of ZAP Alerts into Spectra QA findings, multi-standard remapping,
    Markdown reporting, PostgreSQL scan history persistence, Excel export, and
    Zero-Vulnerability Security Certificate compatibility.
"""

import fnmatch
import ipaddress
import json
import logging
import os
import re
import secrets
import threading
import time
import uuid
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import requests

from security_thai import use_fixed_thai
from security_scanner_engine import (
    SEVERITY_ORDER,
    ZAP_RISK_READ,
    _build_auth_session,
    _compute_score_and_grade,
    _format_findings_to_markdown,
    finish_scan,
    normalize_security_standards,
    save_security_scan_record,
)

logger = logging.getLogger(__name__)

# In-memory mirror for fast reads & unit tests without PostgreSQL
_MEMORY_ZAP_JOBS: Dict[str, Dict[str, Any]] = {}
_MEMORY_ZAP_LOCK = threading.Lock()
_CANCELLED_JOB_IDS = set()

NON_PROD_HOST_TOKENS = (
    "localhost",
    "127.0.0.1",
    "dev",
    "develop",
    "development",
    "stg",
    "stage",
    "staging",
    "uat",
    "sit",
    "qa",
    "test",
    "testing",
    "sandbox",
    "preprod",
    "pre-prod",
    "demo",
    "local",
    "internal",
    "intranet",
)

CRITICAL_CWE_ELEVATION = {
    "CWE-89",   # SQL Injection
    "CWE-78",   # OS Command Injection
    "CWE-77",   # Command Injection
    "CWE-94",   # Code Injection
    "CWE-95",   # Eval Injection
    "CWE-22",   # Path Traversal
    "CWE-502",  # Insecure Deserialization
    "CWE-918",  # SSRF
    "CWE-611",  # XXE
}

CWE_TO_DEFAULT_OWASP = {
    "CWE-89": "A03:2021 Injection",
    "CWE-78": "A03:2021 Injection",
    "CWE-79": "A03:2021 Injection",
    "CWE-22": "A01:2021 Broken Access Control",
    "CWE-352": "A01:2021 Broken Access Control",
    "CWE-601": "A01:2021 Broken Access Control",
    "CWE-639": "A01:2021 Broken Access Control",
    "CWE-319": "A02:2021 Cryptographic Failures",
    "CWE-328": "A02:2021 Cryptographic Failures",
    "CWE-295": "A02:2021 Cryptographic Failures",
    "CWE-798": "A07:2021 Identification and Authentication Failures",
    "CWE-614": "A07:2021 Identification and Authentication Failures",
    "CWE-1004": "A07:2021 Identification and Authentication Failures",
    "CWE-1275": "A07:2021 Identification and Authentication Failures",
    "CWE-693": "A05:2021 Security Misconfiguration",
    "CWE-1021": "A05:2021 Security Misconfiguration",
    "CWE-16": "A05:2021 Security Misconfiguration",
    "CWE-942": "A05:2021 Security Misconfiguration",
    "CWE-200": "A05:2021 Security Misconfiguration",
    "CWE-209": "A05:2021 Security Misconfiguration",
    "CWE-525": "A05:2021 Security Misconfiguration",
    "CWE-918": "A10:2021 Server-Side Request Forgery",
    "CWE-502": "A08:2021 Software and Data Integrity Failures",
    "CWE-829": "A08:2021 Software and Data Integrity Failures",
}


class ProductionGuardrailError(ValueError):
    """Raised when an intrusive Active Scan targets a likely Production URL without confirmation."""

    def __init__(self, message: str, assessment: Dict[str, Any]):
        super().__init__(message)
        self.assessment = assessment


class AllowlistViolationError(PermissionError):
    """Raised when target_url is not in ALLOWED_DOMAINS / ZAP_ALLOWED_DOMAINS."""

    def __init__(self, message: str, details: Dict[str, Any]):
        super().__init__(message)
        self.details = details


class HITLApprovalRequiredError(PermissionError):
    """Raised when MCP Active Scan is attempted without a valid Human-in-the-Loop approval token."""

    def __init__(self, message: str, details: Dict[str, Any]):
        super().__init__(message)
        self.details = details


class ConcurrencyLimitError(RuntimeError):
    """Raised when concurrent ZAP jobs exceed ZAP_MAX_CONCURRENT_JOBS."""

    def __init__(self, message: str, active_jobs: int, max_jobs: int):
        super().__init__(message)
        self.active_jobs = active_jobs
        self.max_jobs = max_jobs


class CircuitBreakerOpenError(RuntimeError):
    """Raised when ZAP fails consecutively and the circuit breaker is open."""

    def __init__(self, message: str, retry_after_sec: int):
        super().__init__(message)
        self.retry_after_sec = retry_after_sec


# =========================================================================
# GUARDRAIL CONFIGURATION, ALLOWLIST & CIRCUIT BREAKER
# =========================================================================

class _ZapCircuitBreaker:
    def __init__(self):
        self._lock = threading.Lock()
        self.consecutive_failures = 0
        self.opened_until = 0.0
        self.last_error = ""

    def _threshold(self) -> int:
        return max(1, int(os.environ.get("ZAP_CIRCUIT_BREAKER_THRESHOLD") or 3))

    def _cooldown_sec(self) -> int:
        return max(5, int(os.environ.get("ZAP_CIRCUIT_BREAKER_COOLDOWN_SEC") or 60))

    def check_allowed(self) -> None:
        with self._lock:
            now = time.time()
            if self.opened_until > now:
                remaining = max(1, int(self.opened_until - now))
                raise CircuitBreakerOpenError(
                    f"OWASP ZAP Circuit Breaker เปิดทำงานชั่วคราวเนื่องจาก ZAP ไม่ตอบสนองต่อเนื่อง ({self.consecutive_failures} ครั้ง) — กรุณารออีก {remaining} วินาที",
                    retry_after_sec=remaining,
                )

    def record_success(self) -> None:
        with self._lock:
            self.consecutive_failures = 0
            self.opened_until = 0.0
            self.last_error = ""

    def record_failure(self, err_msg: str) -> None:
        with self._lock:
            self.consecutive_failures += 1
            self.last_error = str(err_msg or "")[:200]
            if self.consecutive_failures >= self._threshold():
                self.opened_until = time.time() + self._cooldown_sec()

    def reset(self) -> None:
        self.record_success()

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            now = time.time()
            is_open = self.opened_until > now
            return {
                "state": "OPEN" if is_open else "CLOSED",
                "consecutive_failures": self.consecutive_failures,
                "threshold": self._threshold(),
                "retry_after_sec": max(0, int(self.opened_until - now)) if is_open else 0,
                "last_error": self.last_error,
            }


_ZAP_CIRCUIT_BREAKER = _ZapCircuitBreaker()


def get_zap_guardrail_config() -> Dict[str, Any]:
    raw_allow = (os.environ.get("ZAP_ALLOWED_DOMAINS") or os.environ.get("ALLOWED_DOMAINS") or "").strip()
    allowed_domains = [p.strip().lower() for p in re.split(r"[,;\s]+", raw_allow) if p.strip()]
    return {
        "allowed_domains": allowed_domains,
        "has_explicit_allowlist": len(allowed_domains) > 0,
        "max_concurrent_jobs": max(1, int(os.environ.get("ZAP_MAX_CONCURRENT_JOBS") or 2)),
        "spider_timeout_sec": max(15, int(os.environ.get("ZAP_SPIDER_TIMEOUT_SEC") or 120)),
        "pscan_timeout_sec": max(10, int(os.environ.get("ZAP_PSCAN_TIMEOUT_SEC") or 45)),
        "ascan_timeout_sec": max(30, int(os.environ.get("ZAP_ASCAN_TIMEOUT_SEC") or 300)),
        "hitl_ttl_sec": max(60, int(os.environ.get("ZAP_HITL_TTL_SEC") or 600)),
        "mcp_active_requires_hitl": str(os.environ.get("ZAP_MCP_ACTIVE_REQUIRES_HITL", "true")).strip().lower() != "false",
        "circuit_breaker": _ZAP_CIRCUIT_BREAKER.snapshot(),
    }


def _host_matches_allowlist_pattern(hostname: str, pattern: str) -> bool:
    host = (hostname or "").lower().strip()
    pat = (pattern or "").lower().strip()
    if not host or not pat:
        return False
    # Strip scheme/path if user put full URL in ALLOWED_DOMAINS
    if "://" in pat:
        pat = (urlparse(pat).hostname or "").lower()
    else:
        pat = pat.split("/")[0].split(":")[0]
    if not pat:
        return False

    # CIDR match (e.g. 192.168.1.0/24)
    if "/" in pattern:
        try:
            net = ipaddress.ip_network(pattern.strip(), strict=False)
            ip_obj = ipaddress.ip_address(host)
            return ip_obj in net
        except ValueError:
            return False

    if pat.startswith("*."):
        base = pat[2:]
        return host == base or host.endswith("." + base)
    if "*" in pat or "?" in pat:
        return fnmatch.fnmatch(host, pat)
    return host == pat


def validate_zap_target_allowlist(target_url: str, source: str = "mcp") -> Dict[str, Any]:
    """
    Strict Target Allowlist Guardrail:
      - If ZAP_ALLOWED_DOMAINS / ALLOWED_DOMAINS is configured: hostname MUST match one of those entries.
      - If NOT configured and source == 'mcp': fail-closed for public/production domains —
        only allow local/private or explicit non-production domains (staging/uat/dev/qa/test/sit)
        until the domain is explicitly added to ALLOWED_DOMAINS.
    """
    clean_url = _normalize_target_url(target_url)
    parsed = urlparse(clean_url)
    hostname = (parsed.hostname or "").lower().strip()
    cfg = get_zap_guardrail_config()
    allowed_patterns = cfg["allowed_domains"]

    if allowed_patterns:
        for pat in allowed_patterns:
            if _host_matches_allowlist_pattern(hostname, pat):
                return {
                    "allowed": True,
                    "hostname": hostname,
                    "matched_rule": pat,
                    "policy": "explicit_allowlist",
                }
        raise AllowlistViolationError(
            f"ปฏิเสธการสแกน: โดเมน '{hostname}' ไม่อยู่ในรายการที่อนุญาต (ALLOWED_DOMAINS / ZAP_ALLOWED_DOMAINS)",
            {
                "hostname": hostname,
                "allowed_domains": allowed_patterns,
                "policy": "explicit_allowlist",
            },
        )

    # No explicit ALLOWED_DOMAINS configured:
    # For MCP agents, enforce fail-closed safe default (block public/production domains!)
    if source == "mcp":
        prod_check = detect_production_target(clean_url)
        if prod_check.get("is_likely_production"):
            raise AllowlistViolationError(
                f"ปฏิเสธการสแกนผ่าน MCP (Strict Allowlist Default): โดเมน '{hostname}' ดูเหมือนเป็นระบบ Production/Public และยังไม่ได้ระบุไว้ในตัวแปร ALLOWED_DOMAINS (ZAP_ALLOWED_DOMAINS)",
                {
                    "hostname": hostname,
                    "allowed_domains": [],
                    "policy": "mcp_safe_nonprod_default",
                    "hint": "เพิ่มโดเมนที่อนุญาตใน .env (เช่น ZAP_ALLOWED_DOMAINS=staging.example.com,*.uat.company.com,localhost)",
                },
            )

    return {
        "allowed": True,
        "hostname": hostname,
        "matched_rule": "non_production_default",
        "policy": "mcp_safe_nonprod_default" if source == "mcp" else "ui_open",
    }


def get_zap_config() -> Tuple[str, str]:
    api_url = (os.environ.get("ZAP_API_URL") or "http://owasp_zap:8090").strip().rstrip("/")
    api_key = (os.environ.get("ZAP_API_KEY") or "spectra_zap_internal_key").strip()
    return api_url, api_key


def _normalize_target_url(raw_url: str) -> str:
    url = (raw_url or "").strip()
    if not url:
        raise ValueError("กรุณาระบุ URL เป้าหมายที่ต้องการสแกน")
    if not re.match(r"^https?://", url, re.I):
        url = "https://" + url
    parsed = urlparse(url)
    if not parsed.netloc:
        raise ValueError("รูปแบบ URL ไม่ถูกต้อง กรุณาระบุเช่น https://staging.example.com")
    return url


def zap_reachable_url(url: str) -> str:
    """The address at which ZAP finds the site. ZAP in Docker has its own localhost: this machine is host.docker.internal there."""
    parts = urlparse(url)
    if (parts.hostname or "").lower() not in ("localhost", "127.0.0.1", "::1"):
        return url
    inside = parts._replace(netloc="host.docker.internal" + (f":{parts.port}" if parts.port else "")).geturl()
    for candidate in (url, inside):
        try:
            _zap_request("/JSON/core/action/accessUrl/", {"url": candidate, "followRedirects": "false"}, timeout=8,
                         bypass_circuit=True, record_failure_on_error=False)
            return candidate
        except Exception:
            continue
    return url


def with_original_host(data: Any, zap_url: str, url: str) -> Any:
    """Puts the address the user typed back into what ZAP reported about zap_url."""
    if zap_url == url:
        return data
    return json.loads(json.dumps(data).replace(urlparse(zap_url).netloc, urlparse(url).netloc))


def detect_production_target(target_url: str) -> Dict[str, Any]:
    """
    Heuristic classifier to warn QA engineers before scanning a Production URL.
    """
    try:
        url = _normalize_target_url(target_url)
    except ValueError:
        return {
            "is_likely_production": False,
            "environment": "unknown",
            "hostname": "",
            "reason": "",
            "warning_title": "",
            "warning_detail": "",
        }

    parsed = urlparse(url)
    hostname = (parsed.hostname or "").lower().strip()

    # Check IP literals (loopback / private / link-local => non-production)
    try:
        ip_obj = ipaddress.ip_address(hostname)
        if ip_obj.is_loopback or ip_obj.is_private or ip_obj.is_link_local:
            return {
                "is_likely_production": False,
                "environment": "local_or_private",
                "hostname": hostname,
                "reason": "Private / Localhost IP address",
                "warning_title": "",
                "warning_detail": "",
            }
    except ValueError:
        pass

    # Check local / internal TLDs
    if hostname == "localhost" or hostname.endswith((".local", ".localhost", ".internal", ".test", ".lan", ".home")):
        return {
            "is_likely_production": False,
            "environment": "non_production",
            "hostname": hostname,
            "reason": "Local / internal domain",
            "warning_title": "",
            "warning_detail": "",
        }

    # Split hostname labels & path segments to check non-prod environment keywords
    tokens = [t for t in re.split(r"[\.\-_/]+", f"{hostname}{parsed.path.lower()}") if t]
    for tok in tokens:
        if tok in NON_PROD_HOST_TOKENS or any(tok.startswith(prefix) and len(tok) <= len(prefix) + 2 and tok[len(prefix):].isdigit() for prefix in ("dev", "stg", "uat", "sit", "qa", "test")):
            return {
                "is_likely_production": False,
                "environment": "non_production",
                "hostname": hostname,
                "reason": f"Detected non-production indicator '{tok}'",
                "warning_title": "",
                "warning_detail": "",
            }

    return {
        "is_likely_production": True,
        "environment": "likely_production",
        "hostname": hostname,
        "reason": f"โดเมน '{hostname}' ไม่มีคำบ่งชี้ว่าเป็น Staging/UAT/Dev/Localhost และดูเหมือนเป็นระบบ Production จริง",
        "warning_title": "คำเตือน: เป้าหมายนี้อาจเป็นระบบ Production (PRD)",
        "warning_detail": (
            "การยิง OWASP ZAP Active Scan ไปยังระบบ Production จริงอาจส่ง Payload ทดสอบจำนวนมาก "
            "ซึ่งเสี่ยงต่อการสร้างข้อมูลขยะในฐานข้อมูล, กระทบประสิทธิภาพเซิร์ฟเวอร์, หรือถูก WAF/Rate-Limit บล็อก IP "
            "แนะนำให้ใช้โหมด OWASP ZAP Baseline (Passive) สำหรับ Production หรือทดสอบ Active Scan บน Staging/UAT แทน"
        ),
    }


def _zap_request(
    endpoint: str,
    params: Optional[Dict[str, Any]] = None,
    timeout: int = 12,
    bypass_circuit: bool = False,
    record_failure_on_error: bool = True,
) -> Dict[str, Any]:
    if not bypass_circuit:
        _ZAP_CIRCUIT_BREAKER.check_allowed()
    api_url, api_key = get_zap_config()
    q = dict(params or {})
    if api_key:
        q["apikey"] = api_key
    full_url = f"{api_url}{endpoint}"
    try:
        res = requests.get(full_url, params=q, timeout=timeout)
        res.raise_for_status()
        data = res.json()
        _ZAP_CIRCUIT_BREAKER.record_success()
        return data
    except Exception as err:
        if record_failure_on_error:
            _ZAP_CIRCUIT_BREAKER.record_failure(f"{type(err).__name__}: {err}")
        raise


def _zap_poll_request(
    endpoint: str,
    params: Optional[Dict[str, Any]] = None,
    timeout: int = 8,
    retries: int = 4,
    delay_sec: float = 2.5,
) -> Dict[str, Any]:
    """Poll ZAP status endpoints with transient retry for Docker DNS or container restarts."""
    last_err: Optional[Exception] = None
    for attempt in range(1, max(1, retries) + 1):
        try:
            return _zap_request(
                endpoint,
                params=params,
                timeout=timeout,
                bypass_circuit=(attempt < retries),
                record_failure_on_error=(attempt == retries),
            )
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as err:
            last_err = err
            logger.warning(
                "OWASP ZAP poll transient error (%s) attempt %d/%d: %s",
                endpoint,
                attempt,
                retries,
                err,
            )
            if attempt < retries:
                time.sleep(delay_sec)
    err_str = str(last_err or "Connection failed")
    if "NameResolutionError" in err_str or "Failed to resolve" in err_str:
        raise RuntimeError(
            "ไม่สามารถติดต่อ OWASP ZAP Container ('owasp_zap') ระหว่างสแกนได้ "
            f"(ZAP container อาจหยุดทำงานหรือกำลังรีสตาร์ทจากหน่วยความจำเต็ม) — รายละเอียด: {err_str}"
        ) from last_err
    raise last_err  # type: ignore[misc]


def count_active_zap_jobs() -> int:
    """Counts currently queued/running ZAP jobs (multi-worker safe via DB + memory)."""
    cutoff = datetime.now() - timedelta(minutes=20)
    try:
        from db_ingestion import get_db_connection
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """
            SELECT COUNT(*) FROM qa_security_zap_jobs
            WHERE status IN ('queued', 'running') AND updated_at >= %s;
            """,
            (cutoff,),
        )
        row = cur.fetchone()
        cur.close()
        conn.close()
        if row is not None:
            return int(row[0] or 0)
    except Exception:
        pass

    with _MEMORY_ZAP_LOCK:
        active = 0
        for j in _MEMORY_ZAP_JOBS.values():
            if j.get("status") in ("queued", "running"):
                active += 1
        return active


def get_zap_status() -> Dict[str, Any]:
    """Checks connectivity, version, and active guardrail/circuit-breaker posture of OWASP ZAP."""
    api_url, _ = get_zap_config()
    guardrails = get_zap_guardrail_config()
    active_jobs = count_active_zap_jobs()
    try:
        data = _zap_request("/JSON/core/view/version/", timeout=3, bypass_circuit=True)
        version = str(data.get("version") or "unknown")
        return {
            "online": True,
            "version": version,
            "api_url": api_url,
            "message": f"OWASP ZAP {version} พร้อมใช้งาน",
            "active_jobs": active_jobs,
            "guardrails": {
                **guardrails,
                "circuit_breaker": _ZAP_CIRCUIT_BREAKER.snapshot(),
            },
        }
    except Exception as e:
        return {
            "online": False,
            "version": "",
            "api_url": api_url,
            "message": f"ไม่สามารถเชื่อมต่อ OWASP ZAP ({api_url}) — กรุณาตรวจสอบว่า Container `owasp_zap` ทำงานอยู่ ({type(e).__name__})",
            "active_jobs": active_jobs,
            "guardrails": {
                **guardrails,
                "circuit_breaker": _ZAP_CIRCUIT_BREAKER.snapshot(),
            },
        }


# =========================================================================
# HUMAN-IN-THE-LOOP (HITL) APPROVAL STORE FOR HEAVY ACTIVE SCANS
# =========================================================================

_MEMORY_HITL_APPROVALS: Dict[str, Dict[str, Any]] = {}
_MEMORY_HITL_LOCK = threading.Lock()


def init_zap_hitl_table() -> None:
    try:
        from db_ingestion import get_db_connection
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS qa_security_zap_approvals (
                approval_id VARCHAR(64) PRIMARY KEY,
                target_url TEXT NOT NULL,
                hostname VARCHAR(255) NOT NULL,
                reason TEXT DEFAULT '',
                requested_by VARCHAR(120) DEFAULT 'mcp_agent',
                status VARCHAR(32) NOT NULL DEFAULT 'pending',
                approval_token VARCHAR(128) DEFAULT '',
                approved_by VARCHAR(120) DEFAULT '',
                expires_at TIMESTAMP NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        logger.debug(f"init_zap_hitl_table fallback to memory: {e}")


def _save_hitl_record(rec: Dict[str, Any]) -> None:
    aid = rec["approval_id"]
    with _MEMORY_HITL_LOCK:
        _MEMORY_HITL_APPROVALS[aid] = dict(rec)
    try:
        from db_ingestion import get_db_connection
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO qa_security_zap_approvals
            (approval_id, target_url, hostname, reason, requested_by, status, approval_token, approved_by, expires_at, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
            ON CONFLICT (approval_id) DO UPDATE SET
                status = EXCLUDED.status,
                approval_token = EXCLUDED.approval_token,
                approved_by = EXCLUDED.approved_by,
                updated_at = CURRENT_TIMESTAMP;
            """,
            (
                aid,
                rec["target_url"],
                rec["hostname"],
                rec.get("reason") or "",
                rec.get("requested_by") or "mcp_agent",
                rec["status"],
                rec.get("approval_token") or "",
                rec.get("approved_by") or "",
                datetime.fromisoformat(rec["expires_at"]),
            ),
        )
        conn.commit()
        cur.close()
        conn.close()
    except Exception:
        pass


def _load_hitl_record(approval_id: str) -> Optional[Dict[str, Any]]:
    try:
        from db_ingestion import get_db_connection
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """
            SELECT approval_id, target_url, hostname, reason, requested_by, status, approval_token, approved_by, expires_at, created_at
            FROM qa_security_zap_approvals WHERE approval_id = %s;
            """,
            (approval_id,),
        )
        r = cur.fetchone()
        cur.close()
        conn.close()
        if r:
            return {
                "approval_id": r[0],
                "target_url": r[1],
                "hostname": r[2],
                "reason": r[3],
                "requested_by": r[4],
                "status": r[5],
                "approval_token": r[6],
                "approved_by": r[7],
                "expires_at": r[8].isoformat() if r[8] else "",
                "created_at": r[9].isoformat() if r[9] else "",
            }
    except Exception:
        pass
    with _MEMORY_HITL_LOCK:
        rec = _MEMORY_HITL_APPROVALS.get(approval_id)
        return dict(rec) if rec else None


def _find_hitl_by_token(token: str) -> Optional[Dict[str, Any]]:
    tok = str(token or "").strip()
    if not tok:
        return None
    try:
        from db_ingestion import get_db_connection
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """
            SELECT approval_id, target_url, hostname, reason, requested_by, status, approval_token, approved_by, expires_at, created_at
            FROM qa_security_zap_approvals WHERE approval_token = %s;
            """,
            (tok,),
        )
        r = cur.fetchone()
        cur.close()
        conn.close()
        if r:
            return {
                "approval_id": r[0],
                "target_url": r[1],
                "hostname": r[2],
                "reason": r[3],
                "requested_by": r[4],
                "status": r[5],
                "approval_token": r[6],
                "approved_by": r[7],
                "expires_at": r[8].isoformat() if r[8] else "",
                "created_at": r[9].isoformat() if r[9] else "",
            }
    except Exception:
        pass
    with _MEMORY_HITL_LOCK:
        for rec in _MEMORY_HITL_APPROVALS.values():
            if rec.get("approval_token") == tok:
                return dict(rec)
    return None


def request_hitl_active_scan_approval(
    target_url: str,
    reason: str = "",
    requested_by: str = "mcp_agent",
) -> Dict[str, Any]:
    """
    Step 1 of Human-in-the-Loop (HITL): creates a pending Active Scan approval request.
    Enforces Allowlist FIRST so disallowed targets cannot even request approval.
    """
    clean_url = _normalize_target_url(target_url)
    allow_info = validate_zap_target_allowlist(clean_url, source="mcp")
    init_zap_hitl_table()

    ttl_sec = get_zap_guardrail_config()["hitl_ttl_sec"]
    approval_id = f"hitl_{uuid.uuid4().hex[:10]}"
    now = datetime.now()
    rec = {
        "approval_id": approval_id,
        "target_url": clean_url,
        "hostname": allow_info["hostname"],
        "reason": str(reason or "Requested OWASP ZAP Active Scan via MCP").strip()[:300],
        "requested_by": str(requested_by or "mcp_agent")[:100],
        "status": "pending",
        "approval_token": "",
        "approved_by": "",
        "expires_at": (now + timedelta(seconds=ttl_sec)).isoformat(),
        "created_at": now.isoformat(),
    }
    _save_hitl_record(rec)
    return {
        "status": "PENDING_HUMAN_APPROVAL",
        "approval_id": approval_id,
        "target_url": clean_url,
        "hostname": allow_info["hostname"],
        "expires_in_sec": ttl_sec,
        "human_approve_endpoint": f"POST /api/qa/security/zap/approvals/{approval_id}/approve",
        "instruction": (
            f"คำขอ Active Scan สำหรับ '{allow_info['hostname']}' ถูกสร้างแล้ว (ID: {approval_id}) "
            f"กรุณาให้ผู้ดูแลระบบ (Human Operator) อนุมัติผ่าน POST /api/qa/security/zap/approvals/{approval_id}/approve "
            "เพื่อรับ approval_token แบบใช้ครั้งเดียว (Single-Use) ก่อนเรียก zap_start_active_scan"
        ),
    }


class SelfApprovalError(ValueError):
    """The person who asked for an Active Scan tried to approve it."""


def approve_hitl_request(approval_id: str, approved_by: str = "human_operator") -> Dict[str, Any]:
    """Step 2 of HITL (called ONLY by a Human Operator via authenticated REST API)."""
    rec = _load_hitl_record(approval_id)
    if not rec:
        raise ValueError(f"ไม่พบคำขออนุมัติ HITL รหัส '{approval_id}'")
    if str(rec.get("requested_by") or "").strip().lower() == str(approved_by or "").strip().lower():
        raise SelfApprovalError("ผู้ขอ Active Scan อนุมัติคำขอของตัวเองไม่ได้ ต้องให้ผู้ดูแลหรือผู้ใช้ QA Security คนอื่นอนุมัติ")
    if rec.get("status") == "consumed":
        raise ValueError("คำขออนุมัตินี้ถูกใช้งานไปแล้ว (Single-Use)")
    if datetime.now() > datetime.fromisoformat(rec["expires_at"]):
        rec["status"] = "expired"
        _save_hitl_record(rec)
        raise ValueError("คำขออนุมัติ HITL หมดอายุแล้ว กรุณาสร้างคำขอใหม่")

    token = f"zap_hitl_{secrets.token_urlsafe(24)}"
    rec["status"] = "approved"
    rec["approval_token"] = token
    rec["approved_by"] = str(approved_by or "human_operator")[:100]
    _save_hitl_record(rec)
    return {
        "success": True,
        "approval_id": approval_id,
        "target_url": rec["target_url"],
        "hostname": rec["hostname"],
        "status": "approved",
        "approval_token": token,
        "approved_by": rec["approved_by"],
        "expires_at": rec["expires_at"],
    }


def list_hitl_approvals(limit: int = 20) -> List[Dict[str, Any]]:
    try:
        from db_ingestion import get_db_connection
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """
            SELECT approval_id, target_url, hostname, reason, requested_by, status, approved_by, expires_at, created_at
            FROM qa_security_zap_approvals
            ORDER BY created_at DESC LIMIT %s;
            """,
            (int(limit),),
        )
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return [
            {
                "approval_id": r[0],
                "target_url": r[1],
                "hostname": r[2],
                "reason": r[3],
                "requested_by": r[4],
                "status": r[5],
                "approved_by": r[6],
                "expires_at": r[7].isoformat() if r[7] else "",
                "created_at": r[8].isoformat() if r[8] else "",
            }
            for r in rows
        ]
    except Exception:
        pass
    with _MEMORY_HITL_LOCK:
        items = sorted(_MEMORY_HITL_APPROVALS.values(), key=lambda x: x.get("created_at", ""), reverse=True)[:limit]
        return [{k: v for k, v in it.items() if k != "approval_token"} for it in items]


def consume_hitl_approval_token(approval_token: str, target_url: str) -> Dict[str, Any]:
    """Validates and consumes a single-use HITL approval token bound to target_url's hostname."""
    clean_url = _normalize_target_url(target_url)
    target_host = (urlparse(clean_url).hostname or "").lower().strip()
    rec = _find_hitl_by_token(approval_token)
    if not rec:
        raise HITLApprovalRequiredError(
            "ต้องได้รับการอนุมัติจากมนุษย์ (Human-in-the-Loop) ก่อนสั่งรัน Active Scan ผ่าน MCP — กรุณาเรียก zap_request_active_scan_approval ก่อน",
            {"hostname": target_host, "reason": "missing_or_invalid_token"},
        )
    if rec.get("status") != "approved":
        raise HITLApprovalRequiredError(
            f"Approval token ไม่สามารถใช้งานได้ (สถานะปัจจุบัน: {rec.get('status')})",
            {"approval_id": rec.get("approval_id"), "status": rec.get("status")},
        )
    if datetime.now() > datetime.fromisoformat(rec["expires_at"]):
        rec["status"] = "expired"
        _save_hitl_record(rec)
        raise HITLApprovalRequiredError(
            "Approval token หมดอายุแล้ว กรุณาขออนุมัติ HITL ใหม่",
            {"approval_id": rec.get("approval_id"), "status": "expired"},
        )
    if rec.get("hostname", "").lower() != target_host:
        raise HITLApprovalRequiredError(
            f"Approval token นี้ผูกกับโดเมน '{rec.get('hostname')}' ไม่ตรงกับเป้าหมาย '{target_host}'",
            {"expected_hostname": rec.get("hostname"), "requested_hostname": target_host},
        )

    rec["status"] = "consumed"
    _save_hitl_record(rec)
    return rec


# =========================================================================
# READ-ONLY PASSIVE HELPERS & LLM TOKEN-CONTROLLED SUMMARIZER
# =========================================================================

def summarize_zap_alerts_for_llm(
    findings: List[Dict[str, Any]],
    min_severity: str = "Info",
    max_groups: int = 20,
    max_urls_per_group: int = 5,
    max_text_chars: int = 240,
) -> Dict[str, Any]:
    """
    Output Summarization & Token Control Guardrail for MCP:
    - Filters by min_severity
    - Deduplicates & groups identical alerts across multiple URLs
    - Projects ONLY essential fields (alert, risk, cwe, owasp, occurrences, sample_urls, evidence, solution)
    - Caps group count and field lengths to protect LLM context windows.
    """
    threshold = SEVERITY_ORDER.get(str(min_severity or "Info").strip().capitalize(), 4)
    filtered = [
        f for f in (findings or [])
        if SEVERITY_ORDER.get(str(f.get("severity") or "Info"), 4) <= threshold
    ]

    grouped: Dict[Tuple[str, str, str], Dict[str, Any]] = {}
    for f in filtered:
        title = str(f.get("title") or "ZAP Alert").strip()
        sev = str(f.get("severity") or "Info").strip()
        cwe = str(f.get("cwe") or "").strip()
        key = (title.lower(), sev, cwe)

        if key not in grouped:
            # Extract confidence if embedded in evidence
            ev_str = str(f.get("evidence") or "")
            conf_m = re.search(r"(?:Confidence|ความมั่นใจ):\s*([A-Za-z\u0e00-\u0e7f]+)", ev_str)
            confidence = conf_m.group(1) if conf_m else "Medium"
            sol_clean = str(f.get("remediation") or "").strip()
            if len(sol_clean) > max_text_chars:
                sol_clean = sol_clean[: max_text_chars - 1].rstrip() + "…"
            ev_clean = ev_str.strip()
            if len(ev_clean) > max_text_chars:
                ev_clean = ev_clean[: max_text_chars - 1].rstrip() + "…"

            grouped[key] = {
                "alert": title,
                "risk": sev,
                "confidence": confidence,
                "cweid": cwe,
                "owasp": str(f.get("owasp") or ""),
                "occurrences": 0,
                "sample_urls": [],
                "evidence_sample": ev_clean,
                "solution": sol_clean,
            }

        grp = grouped[key]
        urls = f.get("affected_urls") or [f.get("target")]
        grp["occurrences"] += len(urls)
        for u in (str(x or "").strip() for x in urls):
            if u and u not in grp["sample_urls"] and len(grp["sample_urls"]) < max_urls_per_group:
                grp["sample_urls"].append(u)

    all_groups = sorted(
        grouped.values(),
        key=lambda g: (SEVERITY_ORDER.get(g["risk"], 99), -g["occurrences"], g["alert"]),
    )
    cap = max(1, min(50, int(max_groups or 20)))
    returned = all_groups[:cap]

    return {
        "raw_alerts_matched": len(filtered),
        "unique_alert_groups": len(all_groups),
        "returned_groups": len(returned),
        "truncated": len(all_groups) > cap,
        "alerts_summary": returned,
    }


def get_zap_sitemap_summary(base_url: str = "", max_urls: int = 60) -> Dict[str, Any]:
    """Read-only inspection of ZAP's discovered Sites Tree & URLs (capped for LLM token safety)."""
    params = {}
    if base_url and base_url.strip():
        clean = _normalize_target_url(base_url)
        validate_zap_target_allowlist(clean, source="mcp")
        p = urlparse(clean)
        params["baseurl"] = f"{p.scheme}://{p.netloc}"

    sites_res = _zap_request("/JSON/core/view/sites/", timeout=8)
    urls_res = _zap_request("/JSON/core/view/urls/", params=params, timeout=10)
    sites = sites_res.get("sites") if isinstance(sites_res, dict) else []
    urls = urls_res.get("urls") if isinstance(urls_res, dict) else []
    cap = max(5, min(150, int(max_urls or 60)))
    dedup_urls = list(dict.fromkeys(str(u) for u in (urls or [])))
    return {
        "sites_count": len(sites or []),
        "sites": (sites or [])[:25],
        "total_urls_discovered": len(dedup_urls),
        "returned_urls": min(len(dedup_urls), cap),
        "truncated": len(dedup_urls) > cap,
        "urls": dedup_urls[:cap],
    }


def check_target_security_headers_passive(target_url: str) -> Dict[str, Any]:
    """
    Ultra-lightweight Read-Only Passive HTTP Security Headers check (1 single GET request,
    zero spidering, zero attack payloads) for MCP Passive-First inspection.
    """
    clean_url = _normalize_target_url(target_url)
    allow_info = validate_zap_target_allowlist(clean_url, source="mcp")
    res = requests.get(clean_url, timeout=8, allow_redirects=True, verify=False)
    hdrs = {k.lower(): v for k, v in res.headers.items()}
    important_headers = [
        "strict-transport-security",
        "content-security-policy",
        "x-frame-options",
        "x-content-type-options",
        "referrer-policy",
        "permissions-policy",
        "access-control-allow-origin",
        "server",
        "x-powered-by",
    ]
    present = {h: hdrs[h][:200] for h in important_headers if h in hdrs}
    missing_recommended = [
        h for h in (
            "strict-transport-security",
            "content-security-policy",
            "x-frame-options",
            "x-content-type-options",
            "referrer-policy",
        )
        if h not in hdrs
    ]
    return {
        "target": res.url,
        "hostname": allow_info["hostname"],
        "status_code": res.status_code,
        "https": urlparse(res.url).scheme == "https",
        "security_headers_present": present,
        "missing_recommended_headers": missing_recommended,
        "mode": "read_only_passive_headers",
    }


# =========================================================================
# POSTGRESQL-BACKED ASYNC JOB STORE (MULTI-WORKER SAFE)
# =========================================================================

def init_zap_jobs_table() -> None:
    try:
        from db_ingestion import get_db_connection
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS qa_security_zap_jobs (
                job_id VARCHAR(64) PRIMARY KEY,
                project_id VARCHAR(120) DEFAULT '',
                target_url TEXT NOT NULL,
                zap_mode VARCHAR(32) NOT NULL,
                standard TEXT DEFAULT 'OWASP Top 10 (2021)',
                status VARCHAR(32) NOT NULL DEFAULT 'queued',
                phase VARCHAR(64) NOT NULL DEFAULT 'queued',
                progress INTEGER NOT NULL DEFAULT 0,
                spider_id VARCHAR(32) DEFAULT '',
                ascan_id VARCHAR(32) DEFAULT '',
                spider_progress INTEGER DEFAULT 0,
                pscan_remaining INTEGER DEFAULT 0,
                ascan_progress INTEGER DEFAULT 0,
                message TEXT DEFAULT '',
                error_message TEXT DEFAULT '',
                result_json JSONB,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        logger.debug(f"init_zap_jobs_table fallback to memory: {e}")


def _save_job_state(job: Dict[str, Any]) -> None:
    job_id = job["job_id"]
    job["updated_at"] = datetime.now().isoformat()
    with _MEMORY_ZAP_LOCK:
        _MEMORY_ZAP_JOBS[job_id] = dict(job)

    try:
        from db_ingestion import get_db_connection
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO qa_security_zap_jobs (
                job_id, project_id, target_url, zap_mode, standard,
                status, phase, progress, spider_id, ascan_id,
                spider_progress, pscan_remaining, ascan_progress,
                message, error_message, result_json, updated_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, CURRENT_TIMESTAMP)
            ON CONFLICT (job_id) DO UPDATE SET
                status = EXCLUDED.status,
                phase = EXCLUDED.phase,
                progress = EXCLUDED.progress,
                spider_id = EXCLUDED.spider_id,
                ascan_id = EXCLUDED.ascan_id,
                spider_progress = EXCLUDED.spider_progress,
                pscan_remaining = EXCLUDED.pscan_remaining,
                ascan_progress = EXCLUDED.ascan_progress,
                message = EXCLUDED.message,
                error_message = EXCLUDED.error_message,
                result_json = EXCLUDED.result_json,
                updated_at = CURRENT_TIMESTAMP;
            """,
            (
                job_id,
                str(job.get("project_id") or ""),
                str(job.get("target_url") or ""),
                str(job.get("zap_mode") or "zap_baseline"),
                str(job.get("standard") or "OWASP Top 10 (2021)"),
                str(job.get("status") or "queued"),
                str(job.get("phase") or "queued"),
                int(job.get("progress") or 0),
                str(job.get("spider_id") or ""),
                str(job.get("ascan_id") or ""),
                int(job.get("spider_progress") or 0),
                int(job.get("pscan_remaining") or 0),
                int(job.get("ascan_progress") or 0),
                str(job.get("message") or ""),
                str(job.get("error_message") or ""),
                json.dumps(job.get("result"), ensure_ascii=False) if job.get("result") is not None else None,
            ),
        )
        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        logger.debug(f"_save_job_state DB skip (using memory): {e}")


def get_zap_job_status(job_id: str) -> Optional[Dict[str, Any]]:
    """Loads job state from PostgreSQL (multi-worker consistent) with memory fallback."""
    try:
        from db_ingestion import get_db_connection
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """
            SELECT job_id, project_id, target_url, zap_mode, standard,
                   status, phase, progress, spider_id, ascan_id,
                   spider_progress, pscan_remaining, ascan_progress,
                   message, error_message, result_json, created_at, updated_at
            FROM qa_security_zap_jobs
            WHERE job_id = %s;
            """,
            (str(job_id),),
        )
        r = cur.fetchone()
        cur.close()
        conn.close()
        if r:
            return {
                "job_id": r[0],
                "project_id": r[1],
                "target_url": r[2],
                "zap_mode": r[3],
                "standard": r[4],
                "status": r[5],
                "phase": r[6],
                "progress": r[7],
                "spider_id": r[8],
                "ascan_id": r[9],
                "spider_progress": r[10],
                "pscan_remaining": r[11],
                "ascan_progress": r[12],
                "message": r[13],
                "error_message": r[14],
                "result": r[15] if isinstance(r[15], dict) else None,
                "created_at": r[16].isoformat() if r[16] else None,
                "updated_at": r[17].isoformat() if r[17] else None,
            }
    except Exception:
        pass

    with _MEMORY_ZAP_LOCK:
        j = _MEMORY_ZAP_JOBS.get(job_id)
        return dict(j) if j else None


def cancel_zap_job(job_id: str) -> Dict[str, Any]:
    """Requests cancellation of an active OWASP ZAP scan job."""
    _CANCELLED_JOB_IDS.add(job_id)
    job = get_zap_job_status(job_id)
    if not job:
        return {"success": False, "error": "ไม่พบงานสแกน OWASP ZAP ที่ระบุ"}

    spider_id = job.get("spider_id")
    ascan_id = job.get("ascan_id")
    try:
        if spider_id:
            _zap_request("/JSON/spider/action/stop/", {"scanId": spider_id}, timeout=4)
    except Exception:
        pass
    try:
        if ascan_id:
            _zap_request("/JSON/ascan/action/stop/", {"scanId": ascan_id}, timeout=4)
    except Exception:
        pass

    job["status"] = "cancelled"
    job["phase"] = "cancelled"
    job["message"] = "ยกเลิกการสแกน OWASP ZAP ตามคำสั่งผู้ใช้แล้ว"
    _save_job_state(job)
    return {"success": True, "job_id": job_id, "status": "cancelled"}


def _is_job_cancelled(job_id: str) -> bool:
    if job_id in _CANCELLED_JOB_IDS:
        return True
    cur = get_zap_job_status(job_id)
    return bool(cur and cur.get("status") == "cancelled")


# =========================================================================
# ZAP REPLACER AUTH INJECTION & ALERT CONVERSION
# =========================================================================

def _strip_html_tags(raw: str) -> str:
    txt = re.sub(r"<[^>]+>", " ", str(raw or ""))
    return re.sub(r"\s+", " ", txt).strip()


def _install_zap_auth_rules(job_id: str, auth_config: Optional[Dict[str, Any]]) -> List[str]:
    """
    Translates Spectra QA auth_config (Bearer / Basic / Cookie / API Key / Custom Headers)
    into scoped ZAP Replacer rules and returns rule descriptions for guaranteed cleanup.
    """
    if not auth_config or not isinstance(auth_config, dict):
        return []

    _, extra_headers = _build_auth_session(auth_config)
    installed_rules: List[str] = []
    for idx, (h_name, h_val) in enumerate(extra_headers.items(), 1):
        if not h_name or h_val is None or str(h_val) == "":
            continue
        desc = f"spectra_zap_auth_{job_id}_{idx}"
        try:
            _zap_request(
                "/JSON/replacer/action/addRule/",
                {
                    "description": desc,
                    "enabled": "true",
                    "matchType": "REQ_HEADER",
                    "matchRegex": "false",
                    "matchString": str(h_name),
                    "replacement": str(h_val),
                    "initiators": "",
                },
                timeout=6,
            )
            installed_rules.append(desc)
        except Exception as e:
            logger.warning(f"Failed adding ZAP replacer header '{h_name}': {e}")
    return installed_rules


def _cleanup_zap_auth_rules(rule_descriptions: List[str]) -> None:
    for desc in rule_descriptions:
        try:
            _zap_request("/JSON/replacer/action/removeRule/", {"description": desc}, timeout=5)
        except Exception:
            pass


def _last_status_code(messages: Any) -> Optional[int]:
    """HTTP status of the last message ZAP returns (0 = the site gave no response, None = ZAP does not say)."""
    msg = messages[-1] if isinstance(messages, list) and messages else None
    if not isinstance(msg, dict) or "responseHeader" not in msg:
        return None
    m = re.match(r"HTTP/\S+\s+(\d+)", str(msg.get("responseHeader") or ""))
    return int(m.group(1)) if m else 0


# Passive ZAP rules whose alert is a separate problem at every place: directory browsing, vulnerable JS library,
# debug error, personal data, source code, application error, .htaccess, .env and hidden file
_ZAP_PER_PLACE_RULES = {"0", "10003", "10023", "10033", "10062", "10099", "40032", "40034", "40035", "90022"}


def convert_zap_alerts_to_findings(
    zap_alerts: List[Dict[str, Any]],
    fallback_target: str,
) -> List[Dict[str, Any]]:
    """
    Converts raw OWASP ZAP alerts into Spectra QA's canonical finding objects
    A setting that is wrong on many pages (header, cookie, ...) is one finding with all its pages in affected_urls,
    so that it lowers the score once. A High, an attack that worked and _ZAP_PER_PLACE_RULES stay one finding per
    path + parameter.
    """
    # The API sends the name in `risk`; ZAP's report files send the number in `riskcode`
    risk_map = {"3": "High", "2": "Medium", "1": "Low", "0": "Info",
                "high": "High", "medium": "Medium", "low": "Low", "informational": "Info", "info": "Info"}
    findings: List[Dict[str, Any]] = []
    places: Dict[Tuple[str, ...], List[str]] = {}

    for alert in zap_alerts or []:
        if not isinstance(alert, dict):
            continue
        name = str(alert.get("alert") or alert.get("name") or "ZAP Security Alert").strip()
        url = str(alert.get("url") or fallback_target).strip()
        param = str(alert.get("param") or "").strip()
        cwe_raw = str(alert.get("cweid") or "").strip()
        cwe_code = f"CWE-{cwe_raw}" if cwe_raw and cwe_raw not in ("-1", "0") else "CWE-693"

        risk = next((str(alert[k]).strip().lower() for k in ("risk", "riskcode") if alert.get(k) is not None), "")
        severity = risk_map.get(risk)
        if severity is None:
            # Never guess: a High recorded as Info looks like a pass
            raise ValueError(f"อ่านระดับความรุนแรงของ ZAP Alert '{name}' ไม่ได้ (risk={risk or 'ไม่มี'})")
        if severity == "High" and cwe_code in CRITICAL_CWE_ELEVATION:
            severity = "Critical"

        key: Tuple[str, ...] = (name.lower(), severity, param.lower())
        rule = str(alert.get("pluginId") or alert.get("pluginid") or "")
        if severity in ("Critical", "High") or alert.get("attack") or rule in _ZAP_PER_PLACE_RULES:
            key += (re.split(r"[?#]", url)[0], str(alert.get("method") or "").upper())
        if key in places:
            if url not in places[key]:
                places[key].append(url)
            continue
        places[key] = [url]

        owasp = CWE_TO_DEFAULT_OWASP.get(cwe_code, "A05:2021 Security Misconfiguration")
        wasc_id = str(alert.get("wascid") or "").strip()
        confidence = str(alert.get("confidence") or "").strip()
        category = f"OWASP ZAP • {f'WASC-{wasc_id}' if wasc_id and wasc_id != '0' else 'DAST Alert'}"

        desc = _strip_html_tags(alert.get("description") or "")
        sol = _strip_html_tags(alert.get("solution") or "")
        ev_parts = []
        if alert.get("method"):
            ev_parts.append(f"Method: {alert.get('method')}")
        if param:
            ev_parts.append(f"Param: {param}")
        if alert.get("attack"):
            ev_parts.append(f"Attack Probe: {str(alert.get('attack'))[:140]}")
        if alert.get("evidence"):
            ev_parts.append(f"Evidence: {str(alert.get('evidence'))[:200]}")
        if confidence:
            ev_parts.append(f"Confidence: {confidence}")

        findings.append(
            {
                "id": f"ZAP-{len(findings) + 1:03d}",
                "severity": severity,
                "category": category,
                "owasp": owasp,
                "cwe": cwe_code,
                "title": name,
                "target": url,
                "description": desc or "ตรวจพบประเด็นความเสี่ยงจากการสแกน OWASP ZAP DAST",
                "evidence": " | ".join(ev_parts)[:360],
                "remediation": sol or "ตรวจสอบการตั้งค่าและแก้ไขตามคำแนะนำมาตรฐาน OWASP ที่เกี่ยวข้อง",
                "source_engine": "OWASP ZAP",
            }
        )

    use_fixed_thai(findings)
    for f, urls in zip(findings, places.values()):
        if len(urls) > 1:
            f["affected_urls"] = urls[:50]
            f["evidence"] = f"พบ {len(urls)} ตำแหน่ง เช่น {', '.join(u[:80] for u in urls[:3])} | {f['evidence']}".rstrip(" |")
    findings.sort(key=lambda item: SEVERITY_ORDER.get(item.get("severity", "Info"), 99))
    for i, f in enumerate(findings, 1):
        f["id"] = f"ZAP-{i:03d}"
    return findings


def _execute_zap_job_worker(
    job_id: str,
    target_url: str,
    zap_mode: str,
    standards_list: List[str],
    standard_display: str,
    project_id: str,
    max_pages: int,
    auth_config: Optional[Dict[str, Any]],
) -> None:
    t0 = time.time()
    job = get_zap_job_status(job_id) or {
        "job_id": job_id,
        "project_id": project_id,
        "target_url": target_url,
        "zap_mode": zap_mode,
        "standard": standard_display,
    }
    installed_rules: List[str] = []

    try:
        job.update({
            "status": "running",
            "phase": "initializing",
            "progress": 5,
            "message": "กำลังเชื่อมต่อ OWASP ZAP Daemon และตั้งค่าการยืนยันตัวตน...",
        })
        _save_job_state(job)

        status_info = get_zap_status()
        if not status_info.get("online"):
            raise RuntimeError(status_info.get("message") or "ไม่สามารถเชื่อมต่อ OWASP ZAP ได้")

        # Install scoped Replacer Auth Headers
        installed_rules = _install_zap_auth_rules(job_id, auth_config)

        # Seed the target URL into ZAP's sites tree
        shown_url, target_url = target_url, zap_reachable_url(target_url)
        unchecked: List[str] = []
        try:
            seed = _zap_request("/JSON/core/action/accessUrl/", {"url": target_url, "followRedirects": "true"}, timeout=15)
            status = _last_status_code(seed.get("accessUrl") if isinstance(seed, dict) else None)
            if status is not None and not 200 <= status < 400:
                unchecked.append(f"เว็บตอบ HTTP {status} เมื่อ ZAP เปิดหน้าแรก" if status else "ZAP เปิดหน้าแรกของเว็บไม่ได้")
        except Exception as seed_err:
            logger.warning(f"ZAP accessUrl warning for {target_url}: {seed_err}")
            unchecked.append("ZAP เปิดหน้าแรกของเว็บไม่ได้")

        if _is_job_cancelled(job_id):
            return

        # Phase 1: Traditional Spider
        job.update({
            "phase": "spider",
            "progress": 12,
            "message": "กำลังสำรวจโครงสร้างเว็บไซต์และลิงก์ทั้งหมดด้วย OWASP ZAP Spider...",
        })
        _save_job_state(job)

        max_children = max(5, min(60, int(max_pages or 5) * 4))
        spider_res = _zap_request(
            "/JSON/spider/action/scan/",
            {
                "url": target_url,
                "maxChildren": str(max_children),
                "recurse": "true",
                "subtreeOnly": "false",
            },
            timeout=15,
        )
        spider_id = str(spider_res.get("scan") or "")
        job["spider_id"] = spider_id
        if not spider_id:
            unchecked.append("ZAP ไม่ได้เริ่มสำรวจหน้าเว็บ (Spider)")
        _save_job_state(job)

        g_cfg = get_zap_guardrail_config()
        timed_out_phases: List[str] = []

        spider_deadline = time.time() + g_cfg["spider_timeout_sec"]
        spider_completed = False
        while spider_id and time.time() < spider_deadline:
            if _is_job_cancelled(job_id):
                return
            st = _zap_poll_request("/JSON/spider/view/status/", {"scanId": spider_id}, timeout=8)
            sp_pct = int(st.get("status") or 0)
            overall = 12 + int(sp_pct * (0.33 if zap_mode == "zap_active" else 0.62))
            job.update({
                "spider_progress": sp_pct,
                "progress": min(90, overall),
                "message": f"OWASP ZAP Spider กำลังสำรวจหน้าเว็บ ({sp_pct}%)...",
            })
            _save_job_state(job)
            if sp_pct >= 100:
                spider_completed = True
                break
            time.sleep(1.5)

        if spider_id and not spider_completed:
            timed_out_phases.append(f"spider ({g_cfg['spider_timeout_sec']}s)")
            try:
                _zap_request("/JSON/spider/action/stop/", {"scanId": spider_id}, timeout=5)
            except Exception:
                pass

        if _is_job_cancelled(job_id):
            return

        # Phase 2: Wait for Passive Scan Queue
        job.update({
            "phase": "passive_scan",
            "progress": 48 if zap_mode == "zap_active" else 78,
            "message": "OWASP ZAP กำลังวิเคราะห์ Passive Security Rules (Headers, Cookies, Sensitive Leaks)...",
        })
        _save_job_state(job)

        pscan_deadline = time.time() + g_cfg["pscan_timeout_sec"]
        pscan_completed = False
        while time.time() < pscan_deadline:
            if _is_job_cancelled(job_id):
                return
            ps = _zap_poll_request("/JSON/pscan/view/recordsToScan/", timeout=8)
            rem = int(ps.get("recordsToScan") or 0)
            job["pscan_remaining"] = rem
            if rem <= 0:
                pscan_completed = True
                break
            job["message"] = f"OWASP ZAP Passive Scanner กำลังวิเคราะห์คิวที่เหลือ ({rem} รายการ)..."
            _save_job_state(job)
            time.sleep(1.2)
        if not pscan_completed:
            timed_out_phases.append(f"passive_scan ({g_cfg['pscan_timeout_sec']}s)")

        # Phase 3: Active Scan (only for zap_active)
        if zap_mode == "zap_active":
            if _is_job_cancelled(job_id):
                return
            job.update({
                "phase": "active_scan",
                "progress": 55,
                "message": "OWASP ZAP กำลังยิง Active Security Audit (SQLi, XSS, CSRF, Path Traversal)...",
            })
            _save_job_state(job)

            ascan_res = _zap_request(
                "/JSON/ascan/action/scan/",
                {
                    "url": target_url,
                    "recurse": "true",
                    "inScopeOnly": "false",
                },
                timeout=15,
            )
            ascan_id = str(ascan_res.get("scan") or "")
            job["ascan_id"] = ascan_id
            if not ascan_id:
                unchecked.append("ZAP ไม่ได้เริ่มทดสอบเจาะระบบ (Active Scan)")
            _save_job_state(job)

            ascan_deadline = time.time() + g_cfg["ascan_timeout_sec"]
            ascan_completed = False
            while ascan_id and time.time() < ascan_deadline:
                if _is_job_cancelled(job_id):
                    return
                ast = _zap_poll_request("/JSON/ascan/view/status/", {"scanId": ascan_id}, timeout=8)
                as_pct = int(ast.get("status") or 0)
                overall = 55 + int(as_pct * 0.38)
                job.update({
                    "ascan_progress": as_pct,
                    "progress": min(94, overall),
                    "message": f"OWASP ZAP Active Scan กำลังทดสอบเจาะลึกช่องโหว่ ({as_pct}%)...",
                })
                _save_job_state(job)
                if as_pct >= 100:
                    ascan_completed = True
                    break
                time.sleep(2.0)

            if ascan_id and not ascan_completed:
                timed_out_phases.append(f"active_scan ({g_cfg['ascan_timeout_sec']}s)")
                try:
                    _zap_request("/JSON/ascan/action/stop/", {"scanId": ascan_id}, timeout=5)
                except Exception:
                    pass

        if _is_job_cancelled(job_id):
            return

        # Phase 4: Collect Alerts & Crawled URLs
        job.update({
            "phase": "compiling",
            "progress": 96,
            "message": "กำลังรวบรวม OWASP ZAP Alerts, แมปมาตรฐานความปลอดภัย และสร้างรายงาน...",
        })
        _save_job_state(job)

        parsed = urlparse(target_url)
        baseurl = f"{parsed.scheme}://{parsed.netloc}"

        alerts_res = _zap_request("/JSON/core/view/alerts/", {"baseurl": baseurl, "start": "0", "count": "500"}, timeout=15)
        raw_alerts = alerts_res.get("alerts") if isinstance(alerts_res, dict) else []
        raw_alerts = with_original_host(raw_alerts, target_url, shown_url)
        findings = convert_zap_alerts_to_findings(raw_alerts, shown_url)

        urls_res = _zap_request("/JSON/core/view/urls/", {"baseurl": baseurl}, timeout=12)
        raw_urls = urls_res.get("urls") if isinstance(urls_res, dict) else []
        raw_urls = with_original_host(raw_urls, target_url, shown_url)
        target_url = shown_url
        crawled_pages = [
            {
                "url": str(u),
                "method": "GET",
                "status_code": None,  # ZAP lists the URL, not what it answered
                "latency_ms": 0,
                "content_type": "Discovered by OWASP ZAP Spider",
            }
            for u in (raw_urls or [])[:80]
        ]
        if not crawled_pages:
            raise RuntimeError("ZAP เข้าเว็บเป้าหมายไม่ได้เลย จึงยังไม่ได้ตรวจอะไร กรุณาตรวจ URL และให้ ZAP เข้าถึงเว็บนี้ได้")
        if timed_out_phases:
            unchecked.append(f"หมดเวลาก่อนสแกนเสร็จ: {', '.join(timed_out_phases)}")
        if len(raw_alerts or []) >= 500:
            unchecked.append("ZAP พบรายการเกิน 500 รายการ แสดงได้เพียง 500 รายการแรก")

        score, grade, counts = _compute_score_and_grade(findings, standard_display)
        duration_sec = round(time.time() - t0, 2)
        mode_label = (
            f"OWASP ZAP {status_info.get('version', '')} — Full Active Scan"
            if zap_mode == "zap_active"
            else f"OWASP ZAP {status_info.get('version', '')} — Baseline Passive Scan"
        )
        report_md = _format_findings_to_markdown(
            target_label=target_url,
            scan_mode_label=mode_label,
            standard=standard_display,
            score=score,
            grade=grade,
            counts=counts,
            findings=findings,
            header_checks=[],
            ai_summary=None,
        )

        result_payload = finish_scan({
            "success": True,
            "scan_mode": "web_url",
            "engine": "owasp_zap",
            "zap_version": status_info.get("version", ""),
            "target": target_url,
            "standard": standard_display,
            "standards": standards_list,
            "security_score": score,
            "grade": grade,
            "vulnerabilities_found": counts["Critical"] + counts["High"] + counts["Medium"] + counts["Low"],
            "severity_counts": counts,
            "findings": findings,
            "header_checks": [],
            "attack_surface": {
                "crawled_pages": crawled_pages,
                "discovered_apis": [str(u) for u in (raw_urls or []) if "/api/" in str(u).lower()][:50],
                "forms": [],
                "scripts_analyzed": [str(u) for u in (raw_urls or []) if str(u).lower().endswith(".js")][:30],
                "spa_rendered": False,
                "framework_detected": f"OWASP ZAP {status_info.get('version', '')} ({'Active' if zap_mode == 'zap_active' else 'Baseline'})",
            },
            "scan_meta": {
                "duration_sec": duration_sec,
                "profile": zap_mode,
                "engine": "owasp_zap",
                "zap_version": status_info.get("version", ""),
                "pages_scanned": len(crawled_pages),
                "raw_zap_alerts": len(raw_alerts or []),
                "timed_out": len(timed_out_phases) > 0,
                "timed_out_phases": timed_out_phases,
                ZAP_RISK_READ: True,
                "timestamp": datetime.now().isoformat(),
            },
            "report": report_md,
        }, unchecked)

        scan_id = save_security_scan_record(project_id, "web_url", target_url, standard_display, result_payload)
        result_payload["scan_id"] = scan_id

        job.update({
            "status": "completed",
            "phase": "completed",
            "progress": 100,
            "message": (f"OWASP ZAP สแกนไม่ครบ ({'; '.join(unchecked)})" if unchecked
                        else f"OWASP ZAP สแกนเสร็จสิ้น • คะแนน {score}/100 (Grade {grade})")
                       + f" • พบ {result_payload['vulnerabilities_found']} ช่องโหว่",
            "result": result_payload,
        })
        _save_job_state(job)
    except Exception as e:
        logger.error(f"OWASP ZAP job {job_id} failed: {e}", exc_info=True)
        job.update({
            "status": "failed",
            "phase": "failed",
            "error_message": str(e),
            "message": f"การสแกน OWASP ZAP ล้มเหลว: {e}",
        })
        _save_job_state(job)
    finally:
        _cleanup_zap_auth_rules(installed_rules)


def start_zap_scan_job(
    target_url: str,
    zap_mode: str = "zap_baseline",
    standards: Any = None,
    fallback_standard: str = "OWASP Top 10 (2021)",
    project_id: str = "",
    max_pages: int = 5,
    auth_config: Optional[Dict[str, Any]] = None,
    confirm_production: bool = False,
    source: str = "ui",
    approval_token: str = "",
) -> Dict[str, Any]:
    """
    Validates all Guardrails (Strict Allowlist, HITL Gate for MCP Active Scan,
    Production Guardrail, Circuit Breaker, Concurrency Limit), creates an async ZAP job record,
    and spawns the background scanner thread.
    """
    clean_url = _normalize_target_url(target_url)
    mode = (zap_mode or "zap_baseline").strip().lower()
    if mode not in ("zap_baseline", "zap_active"):
        mode = "zap_baseline"

    # Guardrail 1: Strict Target Allowlist (always enforced on MCP, and on UI when ALLOWED_DOMAINS is configured)
    allowlist_check = validate_zap_target_allowlist(clean_url, source=source)

    standards_list, standard_display = normalize_security_standards(standards, fallback_standard=fallback_standard)
    prod_assessment = detect_production_target(clean_url)
    g_cfg = get_zap_guardrail_config()

    # Guardrail 2: Human-in-the-Loop (HITL) Gate for MCP Active Scans
    hitl_record = None
    if source == "mcp" and mode == "zap_active" and g_cfg["mcp_active_requires_hitl"]:
        hitl_record = consume_hitl_approval_token(approval_token, clean_url)

    # Guardrail 3: Production (PRD) Confirmation Guardrail for Active Scans
    if mode == "zap_active" and prod_assessment.get("is_likely_production") and not confirm_production:
        raise ProductionGuardrailError(
            "ตรวจพบว่าเป้าหมายอาจเป็นระบบ Production (PRD) — กรุณายืนยันสิทธิ์และความเสี่ยง (confirm_production=true) ก่อนรัน OWASP ZAP Active Scan หรือเปลี่ยนเป็นโหมด zap_baseline ที่ปลอดภัยกว่า",
            prod_assessment,
        )

    # Guardrail 4a: Circuit Breaker Check
    _ZAP_CIRCUIT_BREAKER.check_allowed()

    # Guardrail 4b: Concurrency Limit Check
    init_zap_jobs_table()
    active_count = count_active_zap_jobs()
    max_concurrent = g_cfg["max_concurrent_jobs"]
    if active_count >= max_concurrent:
        raise ConcurrencyLimitError(
            f"OWASP ZAP มีงานสแกนที่กำลังทำงานเต็มโควตาแล้ว ({active_count}/{max_concurrent} งานพร้อมกัน) — กรุณารอให้งานก่อนหน้าเสร็จสิ้นหรือยกเลิกงานเดิมก่อน",
            active_jobs=active_count,
            max_jobs=max_concurrent,
        )

    # Verify ZAP daemon is reachable before creating a job
    zap_health = get_zap_status()
    if not zap_health.get("online"):
        raise RuntimeError(zap_health.get("message") or "OWASP ZAP Daemon ยังไม่พร้อมใช้งาน")

    job_id = f"zap_{uuid.uuid4().hex[:12]}"
    initial_job = {
        "job_id": job_id,
        "project_id": str(project_id or ""),
        "target_url": clean_url,
        "zap_mode": mode,
        "standard": standard_display,
        "standards": standards_list,
        "status": "queued",
        "phase": "queued",
        "progress": 2,
        "spider_id": "",
        "ascan_id": "",
        "spider_progress": 0,
        "pscan_remaining": 0,
        "ascan_progress": 0,
        "message": "เริ่มต้นคิวการสแกน OWASP ZAP...",
        "error_message": "",
        "result": None,
        "created_at": datetime.now().isoformat(),
    }
    _save_job_state(initial_job)

    worker = threading.Thread(
        target=_execute_zap_job_worker,
        args=(
            job_id,
            clean_url,
            mode,
            standards_list,
            standard_display,
            str(project_id or ""),
            max_pages,
            auth_config,
        ),
        daemon=True,
    )
    worker.start()

    return {
        "success": True,
        "job_id": job_id,
        "status": "queued",
        "zap_mode": mode,
        "zap_version": zap_health.get("version", ""),
        "target": clean_url,
        "standard": standard_display,
        "standards": standards_list,
        "allowlist_check": allowlist_check,
        "hitl_approved_by": hitl_record.get("approved_by") if hitl_record else None,
        "concurrency": {"active_jobs": active_count + 1, "max_concurrent_jobs": max_concurrent},
        "production_assessment": prod_assessment,
    }

