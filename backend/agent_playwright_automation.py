"""
Spectra QA — Playwright MCP & Autonomous Test Automation Engine
Supports:
1. Requirement Automation Strategy & ROI Planner (วิเคราะห์ Requirement ว่าควรทำ Automate ตรงไหน ข้อดี/ข้อเสีย ส่วนไหนไม่จำเป็นต้องเขียน)
2. System Test Case Extraction & Sync (ดึง Test Case จาก QA Document Creation, Knowledge Base, QA Consult, QA Analysis Diagram)
3. Playwright MCP Interactive Web Explorer & Action Recorder (เข้า Website จริง เล่นระบบบน Web ดึง Accessibility Tree/Locators และบันทึก Flow)
4. Multi-Mode Playwright Script Generator (สร้างสคริปต์จาก Test Case, จากการเล่นเว็บจริง, หรือ Hybrid รูปแบบ Page Object Model)
5. Flow & Business Accuracy Evaluator (วัดผลความแม่นยำของ Automate เทียบกับ Flow การทำงานและ Business ของลูกค้า)
"""

import os
import re
import json
import uuid
import time
import socket
import ipaddress
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

from db_ingestion import get_db_connection
from gemini_utils import call_gemini

logger = logging.getLogger(__name__)
BASE_DIR = Path(__file__).resolve().parent.parent
WEB_STATES_DIR = BASE_DIR / "uploads" / "cache" / "web_states"

_WEB_STATE_FILENAME_RE = re.compile(r"^web_state_[0-9a-f]{8,32}\.json$")
_EXPLICIT_SCHEME_RE = re.compile(r"^([a-zA-Z][a-zA-Z0-9+.-]*):")

_ALWAYS_BLOCKED_METADATA_HOSTS = frozenset({
    "169.254.169.254",
    "169.254.170.2",
    "fd00:ec2::254",
    "metadata.google.internal",
    "metadata.goog",
    "metadata",
    "instance-data",
})

_DOCKER_INTERNAL_HOSTS = frozenset({
    "owasp_zap",
    "spectra_owasp_zap",
    "qa_agent_db",
    "spectra_auth_db",
    "mcp_server",
    "spectra_mcp_server",
    "spectra_backend",
    "backend",
    "postgres",
    "redis",
    "host.docker.internal",
    "gateway.docker.internal",
})


def resolve_web_state_file(web_state_file: Optional[str], *, must_exist: bool = True) -> Optional[Path]:
    """
    Confine web_state_file strictly to opaque web_state_<hex>.json filenames inside WEB_STATES_DIR.
    Prevents arbitrary local file inclusion / path traversal (CWE-22).
    """
    if web_state_file is None or (isinstance(web_state_file, str) and not web_state_file.strip()):
        return None
    if not isinstance(web_state_file, str):
        raise ValueError("Invalid web_state_file identifier")
    candidate = web_state_file.strip()
    if "/" in candidate or "\\" in candidate or ".." in candidate or not _WEB_STATE_FILENAME_RE.match(candidate):
        raise ValueError("Invalid web_state_file identifier; must match web_state_<hex>.json")

    WEB_STATES_DIR.mkdir(parents=True, exist_ok=True)
    base_real = os.path.realpath(str(WEB_STATES_DIR))
    target_real = os.path.realpath(os.path.join(base_real, candidate))
    if os.path.commonpath([base_real, target_real]) != base_real or target_real == base_real:
        raise ValueError("Invalid web_state_file path")

    target_path = Path(target_real)
    if must_exist and not target_path.is_file():
        return None
    return target_path


def _cleanup_old_web_states(max_age_sec: int = 86400, max_files: int = 100) -> None:
    """Opportunistically prune expired web_state JSON files in WEB_STATES_DIR."""
    try:
        if not WEB_STATES_DIR.is_dir():
            return
        now = time.time()
        entries = []
        for p in WEB_STATES_DIR.glob("web_state_*.json"):
            try:
                st = p.stat()
                if now - st.st_mtime > max_age_sec:
                    p.unlink(missing_ok=True)
                else:
                    entries.append((st.st_mtime, p))
            except OSError:
                pass
        if len(entries) > max_files:
            entries.sort(key=lambda item: item[0])
            for _, stale in entries[:-max_files]:
                try:
                    stale.unlink(missing_ok=True)
                except OSError:
                    pass
    except Exception:
        pass


def _host_in_allowed_domains(hostname: str) -> bool:
    raw_allow = (os.environ.get("ALLOWED_DOMAINS") or "").strip()
    if not raw_allow:
        return False
    host = hostname.strip().lower().rstrip(".")
    patterns = [p.strip().lower() for p in re.split(r"[,;\s]+", raw_allow) if p.strip()]
    for pat in patterns:
        if "://" in pat:
            pat = (urlparse(pat).hostname or "").lower()
        pat = pat.split("/")[0].split(":")[0].strip().rstrip(".")
        if not pat:
            continue
        if pat == host:
            return True
        if pat.startswith("*.") and host.endswith(pat[1:]) and len(host) > len(pat[1:]):
            return True
        try:
            net = ipaddress.ip_network(pat, strict=False)
            ip_obj = ipaddress.ip_address(host)
            if ip_obj in net:
                return True
        except ValueError:
            pass
    return False


def _is_forbidden_ip(ip_obj, *, allow_private: bool) -> Optional[str]:
    """Return block reason if ip_obj is unsafe for SSRF, else None."""
    if isinstance(ip_obj, ipaddress.IPv6Address) and ip_obj.ipv4_mapped is not None:
        ip_obj = ip_obj.ipv4_mapped

    if str(ip_obj) in _ALWAYS_BLOCKED_METADATA_HOSTS:
        return "Blocked cloud metadata target"
    if ip_obj.is_link_local or ip_obj.is_multicast or ip_obj.is_unspecified:
        return "Blocked link-local, multicast, or unspecified IP address"
    if not allow_private and (ip_obj.is_loopback or ip_obj.is_private or ip_obj.is_reserved):
        return "Blocked private or loopback target (set SPECTRA_ALLOW_PRIVATE_URLS=true or ALLOWED_DOMAINS for local QA targets)"
    return None


def validate_navigation_url(raw_url: str, *, allow_private: Optional[bool] = None) -> str:
    """
    Validate a target URL before Playwright browser navigation.
    - Enforces http:// or https:// schemes ONLY (blocks file://, javascript:, data:, ftp:, etc.)
    - Always blocks cloud metadata & link-local addresses (169.254.169.254, fe80::/10, etc.)
    - Blocks loopback, private RFC1918, and Docker-internal hostnames (e.g. owasp_zap) unless
      explicitly allowed via SPECTRA_ALLOW_PRIVATE_URLS=true or ALLOWED_DOMAINS.
    """
    if not isinstance(raw_url, str) or not raw_url.strip():
        raise ValueError("Target URL is required")

    candidate = raw_url.strip()
    if len(candidate) > 2048 or any(ord(ch) < 32 or ch.isspace() for ch in candidate):
        raise ValueError("Invalid characters or whitespace in target URL")

    scheme_match = _EXPLICIT_SCHEME_RE.match(candidate)
    if scheme_match:
        scheme_raw = scheme_match.group(1).lower()
        if scheme_raw not in ("http", "https"):
            raise ValueError(f"Unsupported URL scheme '{scheme_raw}'; only http and https are allowed")
        if not candidate.lower().startswith(("http://", "https://")):
            raise ValueError("Malformed HTTP(S) URL")
    else:
        candidate = "https://" + candidate

    parsed = urlparse(candidate)
    if parsed.scheme.lower() not in ("http", "https"):
        raise ValueError("Only http and https URLs are allowed")
    hostname = (parsed.hostname or "").strip().lower().rstrip(".")
    if not hostname:
        raise ValueError("Target URL must include a valid hostname")

    # Cloud metadata targets are NEVER allowed
    if hostname in _ALWAYS_BLOCKED_METADATA_HOSTS or hostname.endswith(".metadata.google.internal"):
        raise ValueError("Target URL blocked by SSRF protection (metadata endpoint)")

    explicitly_allowed = _host_in_allowed_domains(hostname)
    if allow_private is None:
        allow_private_effective = os.environ.get("SPECTRA_ALLOW_PRIVATE_URLS", "false").strip().lower() in (
            "1", "true", "yes", "on"
        )
    else:
        allow_private_effective = bool(allow_private)

    # Docker internal services (e.g. owasp_zap, qa_agent_db) are blocked unless explicitly in ALLOWED_DOMAINS
    if hostname in _DOCKER_INTERNAL_HOSTS and not explicitly_allowed:
        raise ValueError(f"Target host '{hostname}' is an internal service blocked by SSRF policy")

    effective_allow_private = allow_private_effective or explicitly_allowed

    if not effective_allow_private:
        if hostname == "localhost" or hostname.endswith((".localhost", ".local", ".internal")):
            raise ValueError(f"Private/local host '{hostname}' blocked by SSRF protection")

    # Direct IP literal check
    try:
        ip_literal = ipaddress.ip_address(hostname)
    except ValueError:
        ip_literal = None

    if ip_literal is not None:
        reason = _is_forbidden_ip(ip_literal, allow_private=effective_allow_private)
        if reason:
            raise ValueError(f"Target URL blocked by SSRF protection: {reason}")
        return candidate

    # Reject single-label hostnames (e.g. internal container aliases) unless explicitly allowed
    if "." not in hostname and not effective_allow_private:
        raise ValueError(f"Internal hostname '{hostname}' blocked by SSRF protection")

    # Resolve hostname DNS and check every returned IP
    try:
        port = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)
        addr_infos = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
        for info in addr_infos:
            ip_str = info[4][0]
            try:
                resolved_ip = ipaddress.ip_address(ip_str)
            except ValueError:
                continue
            reason = _is_forbidden_ip(resolved_ip, allow_private=effective_allow_private)
            if reason:
                raise ValueError(f"Target URL resolves to restricted IP ({reason})")
    except ValueError:
        raise
    except OSError:
        # Unresolvable external hostname will fail cleanly during Playwright navigation
        pass

    return candidate


def install_playwright_ssrf_guard(page) -> None:
    """Attach a Playwright route interceptor to block SSRF/file:// redirects and subrequests."""
    def _route_handler(route):
        req_url = route.request.url or ""
        res_type = getattr(route.request, "resource_type", "") or ""
        low = req_url.lower()
        # Permit in-memory data/blob URLs for non-navigation assets (images/fonts/stylesheets)
        if low.startswith(("data:", "blob:")) and res_type not in ("document", "xhr", "fetch", "websocket"):
            route.continue_()
            return
        try:
            validate_navigation_url(req_url)
            route.continue_()
        except ValueError as err:
            logger.warning(f"Playwright SSRF route guard blocked request to {req_url}: {err}")
            route.abort("blockedbyclient")

    page.route("**/*", _route_handler)


def init_playwright_automation_tables():
    """Initializes PostgreSQL tables for Automation Strategy, Extracted Test Cases, Web Play Sessions, and Accuracy Evaluations."""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if not conn:
            return
        conn.autocommit = True
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS qa_automation_strategies (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                project_id UUID NOT NULL,
                summary_metrics JSONB DEFAULT '{}',
                executive_summary TEXT,
                automation_plan_phases JSONB DEFAULT '[]',
                requirement_evaluations JSONB DEFAULT '[]',
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            );
            CREATE INDEX IF NOT EXISTS idx_qa_auto_strat_proj ON qa_automation_strategies(project_id);

            CREATE TABLE IF NOT EXISTS qa_automation_testcases (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                project_id UUID NOT NULL,
                tc_id VARCHAR(100),
                req_code VARCHAR(100),
                module VARCHAR(255),
                title TEXT,
                tc_type VARCHAR(50) DEFAULT 'Positive',
                priority VARCHAR(20) DEFAULT 'P1',
                source_doc TEXT,
                preconditions TEXT,
                test_steps JSONB DEFAULT '[]',
                test_data TEXT,
                expected_result TEXT,
                business_rule TEXT,
                automatable BOOLEAN DEFAULT TRUE,
                selected BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            );
            CREATE INDEX IF NOT EXISTS idx_qa_auto_tc_proj ON qa_automation_testcases(project_id);

            CREATE TABLE IF NOT EXISTS qa_automation_accuracy_reports (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                project_id UUID NOT NULL,
                suite_file VARCHAR(255),
                overall_accuracy_score INT DEFAULT 0,
                flow_alignment_score INT DEFAULT 0,
                business_compliance_score INT DEFAULT 0,
                locator_resilience_score INT DEFAULT 0,
                coverage_score INT DEFAULT 0,
                verdict_status VARCHAR(50) DEFAULT 'VERIFIED',
                summary TEXT,
                traceability_matrix JSONB DEFAULT '[]',
                flow_verification_steps JSONB DEFAULT '[]',
                improvement_recommendations JSONB DEFAULT '[]',
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            );
            CREATE INDEX IF NOT EXISTS idx_qa_auto_acc_proj ON qa_automation_accuracy_reports(project_id);
        """)
        logger.info("Checked/Created qa_automation_strategies, qa_automation_testcases, and qa_automation_accuracy_reports tables.")
    except Exception as e:
        logger.warning(f"Error initializing playwright automation tables: {e}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


try:
    init_playwright_automation_tables()
except Exception:
    pass


def _clean_json_response(raw_text: str):
    """Safely extracts and parses JSON from an LLM response."""
    if not raw_text:
        return None
    text = raw_text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.MULTILINE).strip()
    try:
        return json.loads(text, strict=False)
    except Exception:
        # Try finding first { or [
        start_obj = text.find("{")
        start_arr = text.find("[")
        if start_obj != -1 and (start_arr == -1 or start_obj < start_arr):
            end_obj = text.rfind("}")
            if end_obj > start_obj:
                return json.loads(text[start_obj:end_obj + 1], strict=False)
        if start_arr != -1:
            end_arr = text.rfind("]")
            if end_arr > start_arr:
                return json.loads(text[start_arr:end_arr + 1], strict=False)
        raise


def get_cross_agent_ecosystem_status(project_id: str) -> dict:
    """
    Fetches live summary of all connected Spectra QA Agents for this project:
    - Agent 1: Structured Requirements & Knowledge Base documents
    - Agent 6: QA Document Creation generated documents (Test Cases, SRS, UAT)
    - Agent 7: QA Analysis Diagram (Sitemap, Flowchart, Sequence, Screen Mockups, Traceability Matrix)
    - QA Consult: Audit transactions, findings & Exit Criteria evaluations
    - QA Board Card / Test Runs: Historical test executions
    """
    status = {
        "project_id": project_id,
        "requirements_count": 0,
        "kb_documents_count": 0,
        "generated_docs_count": 0,
        "testcase_docs_count": 0,
        "has_analysis_diagram": False,
        "sitemap_nodes_count": 0,
        "traceability_rows_count": 0,
        "qa_consult_audits_count": 0,
        "qa_consult_findings_count": 0,
        "latest_exit_criteria_status": None,
        "test_cases_count": 0,
        "has_automation_strategy": False,
        "connected_agents": []
    }
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if not conn:
            return status
        cursor = conn.cursor()

        # 1. Structured requirements
        cursor.execute("SELECT COUNT(*) FROM structured_requirements WHERE project_id = %s::uuid", (project_id,))
        status["requirements_count"] = cursor.fetchone()[0] or 0

        # 2. KB Documents
        cursor.execute("""
            SELECT COUNT(*),
                   COUNT(*) FILTER (WHERE doc_category ILIKE '%%test%%' OR doc_type ILIKE '%%test%%' OR original_filename ILIKE '%%tc%%' OR original_filename ILIKE '%%test%%')
            FROM documents
            WHERE project_id = %s::uuid AND (status = 'Active' OR status IS NULL)
        """, (project_id,))
        d_row = cursor.fetchone()
        status["kb_documents_count"] = d_row[0] or 0
        kb_tc_docs = d_row[1] or 0

        # 3. Generated Documents (Agent 6: QA Document Creation)
        try:
            cursor.execute("""
                SELECT COUNT(*),
                       COUNT(*) FILTER (WHERE doc_type ILIKE '%%test%%' OR doc_name ILIKE '%%tc%%' OR doc_name ILIKE '%%test%%')
                FROM qa_generated_documents
                WHERE project_id = %s::uuid
            """, (project_id,))
            g_row = cursor.fetchone()
            status["generated_docs_count"] = g_row[0] or 0
            gen_tc_docs = g_row[1] or 0
        except Exception:
            gen_tc_docs = 0

        status["testcase_docs_count"] = kb_tc_docs + gen_tc_docs

        # 4. QA Analysis Diagram (Agent 7)
        try:
            cursor.execute("""
                SELECT sitemap_data, traceability_matrix
                FROM qa_analysis_diagrams
                WHERE project_id = %s::uuid
                ORDER BY updated_at DESC LIMIT 1
            """, (project_id,))
            diag = cursor.fetchone()
            if diag:
                status["has_analysis_diagram"] = True
                smap = diag[0] if isinstance(diag[0], list) else json.loads(diag[0] or "[]")
                tmat = diag[1] if isinstance(diag[1], list) else json.loads(diag[1] or "[]")
                status["sitemap_nodes_count"] = len(smap)
                status["traceability_rows_count"] = len(tmat)
        except Exception:
            pass

        # 5. QA Consult Transactions
        try:
            cursor.execute("""
                SELECT COUNT(*), qa_findings, exit_criteria_eval
                FROM qa_transactions
                WHERE project_id = %s::uuid
                GROUP BY id, qa_findings, exit_criteria_eval, created_at
                ORDER BY created_at DESC LIMIT 5
            """, (project_id,))
            tx_rows = cursor.fetchall()
            cursor.execute("SELECT COUNT(*) FROM qa_transactions WHERE project_id = %s::uuid", (project_id,))
            status["qa_consult_audits_count"] = cursor.fetchone()[0] or 0
            findings_total = 0
            for r in tx_rows:
                f_list = r[1] if isinstance(r[1], list) else []
                findings_total += len(f_list)
                if not status["latest_exit_criteria_status"] and isinstance(r[2], dict):
                    status["latest_exit_criteria_status"] = r[2].get("status")
            status["qa_consult_findings_count"] = findings_total
        except Exception:
            pass

        # 6. Extracted Test Cases & Strategy
        try:
            cursor.execute("SELECT COUNT(*) FROM qa_automation_testcases WHERE project_id = %s::uuid", (project_id,))
            status["test_cases_count"] = cursor.fetchone()[0] or 0
            cursor.execute("SELECT COUNT(*) FROM qa_automation_strategies WHERE project_id = %s::uuid", (project_id,))
            status["has_automation_strategy"] = (cursor.fetchone()[0] or 0) > 0
        except Exception:
            pass

        # Build connected agents list
        status["connected_agents"] = [
            {
                "id": "qa_consult",
                "name": "QA Consult Agent",
                "active": status["qa_consult_audits_count"] > 0 or status["kb_documents_count"] > 0,
                "metric": f"{status['qa_consult_audits_count']} ผลตรวจ | {status['qa_consult_findings_count']} ประเด็น",
                "role": "ดึงผลการตรวจเอกสาร & ความเสี่ยงมาจัด Priority การทำ Automate"
            },
            {
                "id": "qa_doc_creation",
                "name": "QA Document Creation",
                "active": status["generated_docs_count"] > 0 or status["testcase_docs_count"] > 0,
                "metric": f"{status['generated_docs_count']} เอกสารที่สร้าง ({status['testcase_docs_count']} Test Case)",
                "role": "ดึงเอกสาร Test Case มาสร้างสคริปต์ และส่งแผน Automate กลับไปสร้างเอกสาร"
            },
            {
                "id": "qa_analysis_diagram",
                "name": "QA Analysis Diagram",
                "active": status["has_analysis_diagram"],
                "metric": f"{status['sitemap_nodes_count']} Sitemap Nodes | {status['traceability_rows_count']} Matrix",
                "role": "ใช้ผัง Flowchart, Sitemap & Traceability วัดความถูกต้องของ Flow"
            },
            {
                "id": "playwright_mcp",
                "name": "Playwright MCP Server",
                "active": True,
                "metric": "8 MCP Tools Ready (Chromium/DOM/A11y)",
                "role": "เข้าเล่นระบบบนเว็บจริง ดึง Accessibility Tree & สร้าง/รันสคริปต์อัตโนมัติ"
            }
        ]
        return status
    except Exception as e:
        logger.warning(f"Error getting cross-agent status: {e}")
        return status
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# ==============================================================================
# 1. REQUIREMENT AUTOMATION FEASIBILITY, ROI & TEST STRATEGY PLANNER
# ==============================================================================

def get_saved_automation_strategy(project_id: str):
    """Retrieves the most recent saved automation strategy for a project."""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if not conn:
            return None
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, summary_metrics, executive_summary, automation_plan_phases, requirement_evaluations, updated_at
            FROM qa_automation_strategies
            WHERE project_id = %s::uuid
            ORDER BY updated_at DESC LIMIT 1
        """, (project_id,))
        row = cursor.fetchone()
        if not row:
            return None
        return {
            "strategy_id": str(row[0]),
            "summary_metrics": row[1] if isinstance(row[1], dict) else json.loads(row[1] or "{}"),
            "executive_summary": row[2] or "",
            "automation_plan_phases": row[3] if isinstance(row[3], list) else json.loads(row[3] or "[]"),
            "requirement_evaluations": row[4] if isinstance(row[4], list) else json.loads(row[4] or "[]"),
            "updated_at": row[5].isoformat() if row[5] else None
        }
    except Exception as e:
        logger.warning(f"Failed to load saved automation strategy: {e}")
        return None
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


STRATEGY_BATCH_SIZE = 15     # requirements evaluated per model call
STRATEGY_MAX_WORKERS = 4
HEURISTIC_NOTE = "(ประเมินอัตโนมัติจากคำสำคัญ เนื่องจาก AI วิเคราะห์ข้อนี้ไม่สำเร็จ — ควรกดวิเคราะห์ใหม่) "


def _heuristic_eval(item: dict, idx: int) -> dict:
    """Keyword-based evaluation used only for requirements the model did not return. Marked ai_evaluated=False."""
    text = (item.get("title", "") + " " + item.get("description", "")).lower()
    if any(k in text for k in ["visual", "theme", "static", "ความสวยงาม", "อนิเมชัน", "คู่มือ", "help", "about"]):
        dec, label, prio, roi, imp = "MANUAL_ONLY", "ไม่จำเป็นต้องเขียน Automate (แนะนำ Manual)", "P3", 25, "Low"
        pros = ["ประหยัดเวลาเขียนและดูแลสคริปต์ที่ไม่จำเป็น"]
        cons = ["หากทำ Automate จะเกิด False Positive เมื่อปรับ CSS/Layout"]
        approach = "ใช้ Exploratory / Visual Manual Check ก่อน Release"
    elif any(k in text for k in ["export", "pdf", "print", "otp", "captcha", "email", "รายงาน", "excel", "xml"]):
        dec, label, prio, roi, imp = "SELECTIVE", "ทำ Automate เฉพาะจุดหลัก (Selective)", "P2", 70, "Medium"
        pros = ["ตรวจข้อมูลและสถานะการเรียกได้รวดเร็ว"]
        cons = ["การตรวจโครงสร้างไฟล์หรือระบบภายนอกดูแลยาก"]
        approach = "Playwright ตรวจตาราง ตัวกรอง และ Event ดาวน์โหลดไฟล์"
    else:
        dec, label, prio, roi, imp = "MUST_AUTOMATE", "ควรทำ Automate เต็มรูปแบบ (High ROI)", "P1", 80, "High"
        pros = ["รัน Regression ซ้ำได้ทุกครั้งที่แก้โค้ด"]
        cons = ["ต้องมี Locator มาตรฐานและ Test Data ที่พร้อม"]
        approach = "Playwright Page Object Model ครอบคลุม Happy Path และ Negative Validation"
    return {
        "req_code": item.get("req_code", f"REQ-{idx + 1:03d}"), "title": item.get("title", ""),
        "module": item.get("source_doc") or "Core System", "decision": dec, "decision_label": label,
        "priority": prio, "roi_score": roi, "complexity": "Medium", "business_impact": imp,
        "recommended_test_types": ["Manual UX Review"] if dec == "MANUAL_ONLY" else ["E2E Playwright UI"],
        "pros": pros, "cons": cons, "why_or_why_not": HEURISTIC_NOTE, "recommended_approach": approach,
        "selected_for_script": dec != "MANUAL_ONLY", "ai_evaluated": False,
    }


_DECISIONS = {"MUST_AUTOMATE": "ควรทำ Automate เต็มรูปแบบ (High ROI)",
              "SELECTIVE": "ทำ Automate เฉพาะจุดหลัก (Selective)",
              "MANUAL_ONLY": "ไม่จำเป็นต้องเขียน Automate (แนะนำ Manual)"}


def _normalise_eval(e: dict, item: dict) -> dict:
    dec = str(e.get("decision") or "").upper().strip()
    if dec not in _DECISIONS:
        dec = "SELECTIVE"
    try:
        roi = max(0, min(100, int(float(e.get("roi_score", 0)))))
    except (TypeError, ValueError):
        roi = 0
    prio = str(e.get("priority") or "P2").upper()[:2]
    out = dict(e)
    out.update({
        "req_code": item["req_code"], "title": e.get("title") or item.get("title", ""),
        "module": e.get("module") or item.get("source_doc") or "Core System", "source_doc": item.get("source_doc", ""),
        "decision": dec, "decision_label": _DECISIONS[dec], "priority": prio if prio in ("P0", "P1", "P2", "P3") else "P2",
        "roi_score": roi, "pros": e.get("pros") if isinstance(e.get("pros"), list) else [],
        "cons": e.get("cons") if isinstance(e.get("cons"), list) else [],
        "recommended_test_types": e.get("recommended_test_types") if isinstance(e.get("recommended_test_types"), list) else [],
        "selected_for_script": dec != "MANUAL_ONLY", "ai_evaluated": True,
    })
    return out


def _test_case_counts(project_id: str, codes: list) -> dict:
    """How many test cases in the project's Test Case documents reference each requirement code."""
    counts = {c: 0 for c in codes}
    try:
        conn = get_db_connection()
        try:
            cur = conn.cursor()
            cur.execute("""SELECT full_markdown_content FROM documents WHERE project_id = %s::uuid
                           AND doc_category ILIKE '%%test%%' AND (status = 'Active' OR status IS NULL)""", (project_id,))
            texts = [r[0] or "" for r in cur.fetchall()]
        finally:
            conn.close()
        for c in codes:
            pat = re.compile(r"(?<![A-Za-z0-9-])" + re.escape(c) + r"(?![0-9])")
            counts[c] = sum(len(pat.findall(t)) for t in texts)
    except Exception as e:
        logger.warning(f"Test case counts unavailable: {e}")
    return counts


def _build_phases(evals: list) -> list:
    def codes(pred):
        return [e["req_code"] for e in evals if pred(e)]
    return [
        {"phase_no": 1, "phase_name": "Phase 1: Core Business & Smoke Automation (P0)",
         "goal": "สร้างสคริปต์ Playwright สำหรับ Flow หลักที่กระทบธุรกิจลูกค้าโดยตรง",
         "target_reqs": codes(lambda e: e["decision"] != "MANUAL_ONLY" and e["priority"] == "P0"),
         "estimated_effort": "Sprint 1 (ความสำคัญสูงสุด)", "deliverable": "Playwright POM Smoke & Core Business Suite (.spec.ts)"},
        {"phase_no": 2, "phase_name": "Phase 2: Regression & Negative Validation Suite (P1)",
         "goal": "ขยายความครอบคลุมไปยัง Error Handling, Form Validation และตารางข้อมูล",
         "target_reqs": codes(lambda e: e["decision"] != "MANUAL_ONLY" and e["priority"] == "P1"),
         "estimated_effort": "Sprint 2", "deliverable": "Regression & Data Validation Suite (.spec.ts)"},
        {"phase_no": 3, "phase_name": "Phase 3: Selective Integration & Manual UX Gate (P2-P3)",
         "goal": "ทดสอบส่วนเชื่อมต่อภายนอกแบบ Selective และตรวจรับ UX/Visual ด้วยทีม QA",
         "target_reqs": codes(lambda e: e["priority"] in ("P2", "P3") or e["decision"] == "MANUAL_ONLY"),
         "estimated_effort": "ก่อน UAT Sign-off", "deliverable": "Hybrid Verification & Exit Criteria Sign-off"},
    ]


def analyze_requirement_automation_strategy(project_id: str, custom_focus: str = ""):
    """
    Analyzes project requirements, documents, QA Consult findings, and QA Analysis Diagrams
    to determine:
    - Which requirements/modules SHOULD be automated (MUST_AUTOMATE)
    - Which should be partially/selectively automated (SELECTIVE)
    - Which do NOT need automation and are better left manual (MANUAL_ONLY)
    - Pros & Cons, ROI score, Maintenance cost, and a phased Automation Test Plan.
    """
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # 1. Fetch structured requirements
        cursor.execute("""
            SELECT r.req_code, r.title, r.description, r.actors, r.steps, r.expected_results,
                   r.ui_elements, r.api_endpoints, d.original_filename
            FROM structured_requirements r
            LEFT JOIN documents d ON r.doc_id = d.doc_id
            WHERE r.project_id = %s::uuid
            ORDER BY r.req_code ASC, r.created_at ASC
        """, (project_id,))
        req_rows = cursor.fetchall()

        reqs_context = []
        for idx, r in enumerate(req_rows, 1):
            reqs_context.append({
                "req_code": r[0] or f"REQ-{idx:03d}",
                "title": r[1] or f"Requirement {idx}",
                "description": (r[2] or "")[:500],
                "actors": r[3] or "User",
                "steps_count": len(r[4]) if isinstance(r[4], list) else 0,
                "expected_results": r[5] if isinstance(r[5], list) else [],
                "ui_elements": r[6] if isinstance(r[6], list) else [],
                "api_endpoints": r[7] if isinstance(r[7], list) else [],
                "source_doc": r[8] or "Project Document"
            })

        # 2. If no structured requirements yet, fallback to reading project documents & diagram
        doc_snippets = []
        if not reqs_context:
            cursor.execute("""
                SELECT original_filename, doc_category, SUBSTRING(full_markdown_content FROM 1 FOR 3000)
                FROM documents
                WHERE project_id = %s::uuid AND (status = 'Active' OR status IS NULL)
                ORDER BY doc_id DESC LIMIT 5
            """, (project_id,))
            for d in cursor.fetchall():
                doc_snippets.append(f"[{d[0]} ({d[1]})]:\n{d[2]}")

        # 3. Fetch QA Analysis Diagram context
        diagram_summary = ""
        try:
            cursor.execute("""
                SELECT sitemap_data, traceability_matrix
                FROM qa_analysis_diagrams
                WHERE project_id = %s::uuid
                ORDER BY updated_at DESC LIMIT 1
            """, (project_id,))
            d_row = cursor.fetchone()
            if d_row:
                smap = d_row[0] if isinstance(d_row[0], list) else json.loads(d_row[0] or "[]")
                tmat = d_row[1] if isinstance(d_row[1], list) else json.loads(d_row[1] or "[]")
                diagram_summary = f"Sitemap Screens ({len(smap)}): {json.dumps(smap[:12], ensure_ascii=False)}\nTraceability Matrix ({len(tmat)}): {json.dumps(tmat[:10], ensure_ascii=False)}"
        except Exception:
            pass

        # 4. Fetch recent QA Consult Audit Findings to prioritize risky areas
        consult_findings_summary = ""
        try:
            cursor.execute("""
                SELECT filename, qa_findings
                FROM qa_transactions
                WHERE project_id = %s::uuid AND qa_findings IS NOT NULL
                ORDER BY created_at DESC LIMIT 3
            """, (project_id,))
            cf_list = []
            for tx in cursor.fetchall():
                fl = tx[1] if isinstance(tx[1], list) else []
                for f in fl[:5]:
                    cf_list.append(f"[{tx[0]} | {f.get('severity', 'Info')}] {f.get('issue', '')}")
            if cf_list:
                consult_findings_summary = "\n".join(cf_list)
        except Exception:
            pass

        cursor.close()
        conn.close()
        conn = None
        cursor = None

        model_name = os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite")
        shared = (
            f"### ข้อมูลจาก Agent QA Analysis Diagram (Sitemap & Traceability):\n{diagram_summary[:3500] or 'ไม่มี'}\n\n"
            f"### ประเด็นความเสี่ยงจาก Agent QA Consult (Audit Findings):\n{consult_findings_summary[:2000] or 'ไม่มี'}\n\n"
            f"### คำสั่งเพิ่มเติมจากผู้ใช้:\n{custom_focus or 'วิเคราะห์ให้ครอบคลุมทั้ง Business Value, ความยากง่ายทางเทคนิค และความคุ้มค่าในการดูแลรักษาสคริปต์'}\n"
        )
        if not reqs_context:
            # No structured requirements: ask the model to list them from document snippets in one call.
            reqs_context = []
        tc_counts = _test_case_counts(project_id, [r["req_code"] for r in reqs_context])
        for r in reqs_context:
            r["existing_test_cases"] = tc_counts.get(r["req_code"], 0)

        def log_usage(usage_metadata):
            if usage_metadata:
                try:
                    from db_ingestion import log_api_usage
                    log_api_usage("Agent_Playwright_Strategy_Planner", model_name, usage_metadata)
                except Exception:
                    pass

        def eval_batch(batch):
            compact = [{k: r.get(k) for k in ("req_code", "title", "description", "actors", "steps_count",
                                              "expected_results", "ui_elements", "api_endpoints", "source_doc",
                                              "existing_test_cases")} for r in batch]
            prompt = f"""
คุณคือ Chief QA Automation Architect & Test Strategist ผู้เชี่ยวชาญด้าน Playwright และกลยุทธ์การทดสอบระดับ Enterprise
ประเมิน Requirement ต่อไปนี้ทีละข้อ ครบทุกข้อ ({len(batch)} ข้อ) ว่าควรทำ Automate Test แค่ไหน:
- `MUST_AUTOMATE`: Core Business Flow, ทดสอบซ้ำบ่อย (Regression), ความเสี่ยงสูง, ผลลัพธ์ตรวจได้ชัดเจน
- `SELECTIVE`: ทำเฉพาะ Happy Path หรือระดับ API / ส่วนที่พึ่งระบบภายนอก ไฟล์ หรือรายงาน
- `MANUAL_ONLY`: หน้าจอ Static, Visual UX, UI ที่เปลี่ยนบ่อย หรือทำครั้งเดียวไม่คุ้มค่าดูแล
ให้เหตุผลเฉพาะของแต่ละข้อจากเนื้อหาจริง (ห้ามใช้ประโยคเดียวกันซ้ำทุกข้อ) ระบุ ROI 0-100 ตามจริง
Priority: P0 = Flow หลักที่ต้องมีก่อนเสมอ, P1 = Regression สำคัญ, P2 = เสริม, P3 = ต่ำ
`existing_test_cases` คือจำนวน Test Case ที่มีอยู่แล้วในเอกสาร Test Case ของโครงการ ใช้ประกอบการประเมิน

{shared}
### Requirement ที่ต้องประเมิน:
{json.dumps(compact, ensure_ascii=False, indent=1)}

ตอบกลับเป็น JSON เท่านั้น:
{{"requirement_evaluations": [{{
  "req_code": "รหัสตามรายการด้านบนตรงตัว", "source_doc": "source_doc ของข้อนั้นตรงตัว", "title": "ชื่อข้อกำหนด", "module": "ชื่อโมดูล/เมนู",
  "decision": "MUST_AUTOMATE | SELECTIVE | MANUAL_ONLY", "priority": "P0 | P1 | P2 | P3", "roi_score": 0,
  "complexity": "Low | Medium | High", "business_impact": "Critical | High | Medium | Low",
  "recommended_test_types": ["E2E Playwright UI", "API Validation"],
  "pros": ["ข้อดีเฉพาะของข้อนี้"], "cons": ["ข้อเสีย/ข้อควรระวังเฉพาะของข้อนี้"],
  "why_or_why_not": "เหตุผลเฉพาะข้อนี้ และผลกระทบต่อ Business ลูกค้า",
  "recommended_approach": "แนวทาง Playwright / Assertion ที่ควรตรวจ"
}}]}}
"""
            try:
                raw_resp, usage_metadata = call_gemini(prompt, model_name=model_name)
                log_usage(usage_metadata)
                data = _clean_json_response(raw_resp)
                items = data.get("requirement_evaluations") if isinstance(data, dict) else data
                return batch, items if isinstance(items, list) else []
            except Exception as ai_err:
                logger.warning(f"Strategy batch {[r['req_code'] for r in batch][:3]}... failed: {ai_err}")
                return batch, []

        from concurrent.futures import ThreadPoolExecutor
        batches = [reqs_context[i:i + STRATEGY_BATCH_SIZE] for i in range(0, len(reqs_context), STRATEGY_BATCH_SIZE)]
        # The same code can exist in several documents (e.g. FR-VS-07 in Sea and Air), so results are
        # matched to a specific requirement: same code, same source_doc when given, first unmatched.
        for i, r in enumerate(reqs_context):
            r["_idx"] = i
        by_idx = {}
        with ThreadPoolExecutor(max_workers=STRATEGY_MAX_WORKERS) as pool:
            for batch, items in pool.map(eval_batch, batches):
                for e in items:
                    if not isinstance(e, dict):
                        continue
                    code = str(e.get("req_code") or "").strip()
                    src = str(e.get("source_doc") or "").strip()
                    cands = [r for r in batch if r["req_code"] == code and r["_idx"] not in by_idx]
                    match = next((r for r in cands if src and r.get("source_doc") == src), cands[0] if cands else None)
                    if match is not None:
                        by_idx[match["_idx"]] = _normalise_eval(e, match)
        evals = [by_idx.get(i) or _heuristic_eval(r, i) for i, r in enumerate(reqs_context)]
        for r in reqs_context:
            r.pop("_idx", None)
        ai_count = sum(1 for e in evals if e.get("ai_evaluated"))
        logger.info(f"Automation strategy: {ai_count}/{len(evals)} requirements evaluated by AI in {len(batches)} calls.")

        must_c = sum(1 for e in evals if e["decision"] == "MUST_AUTOMATE")
        sel_c = sum(1 for e in evals if e["decision"] == "SELECTIVE")
        man_c = sum(1 for e in evals if e["decision"] == "MANUAL_ONLY")
        automated = [e["roi_score"] for e in evals if e["decision"] != "MANUAL_ONLY"]
        total_r = len(evals) or 1
        rec_cov = round(((must_c + sel_c) / total_r) * 100)

        # Executive summary from the real counts (small call; deterministic text if it fails)
        summary_text = (f"จากการวิเคราะห์ข้อกำหนดทั้งหมด {len(evals)} รายการ (AI วิเคราะห์ {ai_count} รายการ) "
                        f"แนะนำ Automate เต็มรูปแบบ {must_c} รายการ ทำเฉพาะจุด {sel_c} รายการ และทดสอบแบบ Manual {man_c} รายการ "
                        f"คิดเป็นความครอบคลุม Automate {rec_cov}%")
        if evals:
            try:
                digest = [f"{e['req_code']} | {e['title'][:60]} | {e['decision']} | {e['priority']} | ROI {e['roi_score']}" for e in evals]
                raw_sum, usage_metadata = call_gemini(
                    "สรุปกลยุทธ์ Automate Test ของโครงการนี้เป็นภาษาไทย 2-3 ประโยค อ่านเข้าใจง่ายสำหรับผู้บริหาร "
                    "ระบุตัวเลขตามข้อมูลจริงด้านล่าง และชี้ว่ากลุ่มเมนูใดควรเริ่มก่อน ตอบเป็นข้อความล้วน ไม่ต้องมี JSON\n\n"
                    f"สรุป: ทั้งหมด {len(evals)}, MUST_AUTOMATE {must_c}, SELECTIVE {sel_c}, MANUAL_ONLY {man_c}, ครอบคลุม {rec_cov}%\n"
                    + "\n".join(digest), model_name=model_name, max_output_tokens=1024)
                log_usage(usage_metadata)
                if raw_sum and raw_sum.strip():
                    summary_text = raw_sum.strip()[:1500]
            except Exception as sum_err:
                logger.warning(f"Strategy summary call failed, using computed text: {sum_err}")

        strategy_data = {
            "executive_summary": summary_text,
            "summary_metrics": {
                "total_requirements": len(evals), "must_automate_count": must_c, "selective_count": sel_c,
                "manual_only_count": man_c, "recommended_coverage_percent": rec_cov,
                "estimated_roi_score": round(sum(automated) / len(automated)) if automated else 0,
                "estimated_time_saved_percent": round(rec_cov * 0.7),
                "ai_evaluated_count": ai_count,
            },
            "automation_plan_phases": _build_phases(evals),
            "requirement_evaluations": evals,
        }

        # Normalize counts in summary_metrics
        eval_list = strategy_data.get("requirement_evaluations", [])
        must_cnt = sum(1 for e in eval_list if e.get("decision") == "MUST_AUTOMATE")
        sel_cnt = sum(1 for e in eval_list if e.get("decision") == "SELECTIVE")
        man_cnt = sum(1 for e in eval_list if e.get("decision") == "MANUAL_ONLY")
        for e in eval_list:
            if "selected_for_script" not in e:
                e["selected_for_script"] = e.get("decision") != "MANUAL_ONLY"

        total_cnt = len(eval_list) or 1
        sm = strategy_data.setdefault("summary_metrics", {})
        sm["total_requirements"] = len(eval_list)
        sm["must_automate_count"] = must_cnt
        sm["selective_count"] = sel_cnt
        sm["manual_only_count"] = man_cnt
        sm["recommended_coverage_percent"] = sm.get("recommended_coverage_percent") or round(((must_cnt + sel_cnt) / total_cnt) * 100)
        sm["estimated_roi_score"] = sm.get("estimated_roi_score") or 85
        sm["estimated_time_saved_percent"] = sm.get("estimated_time_saved_percent") or 65

        # Save to DB
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM qa_automation_strategies WHERE project_id = %s::uuid", (project_id,))
            cursor.execute("""
                INSERT INTO qa_automation_strategies
                (project_id, summary_metrics, executive_summary, automation_plan_phases, requirement_evaluations)
                VALUES (%s::uuid, %s::jsonb, %s, %s::jsonb, %s::jsonb)
                RETURNING id
            """, (
                project_id,
                json.dumps(strategy_data["summary_metrics"], ensure_ascii=False),
                strategy_data.get("executive_summary", ""),
                json.dumps(strategy_data.get("automation_plan_phases", []), ensure_ascii=False),
                json.dumps(eval_list, ensure_ascii=False)
            ))
            strat_id = str(cursor.fetchone()[0])
            conn.commit()
            cursor.close()
            conn.close()
            strategy_data["strategy_id"] = strat_id

        return True, strategy_data
    except Exception as e:
        logger.error(f"Error in analyze_requirement_automation_strategy: {e}", exc_info=True)
        return False, str(e)
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# ==============================================================================
# 2. SYSTEM TEST CASE AGGREGATION & EXTRACTION (FROM ALL AGENTS)
# ==============================================================================

_TC_HEADER_ALIASES = {
    "tc_id": ("test case id", "tc id", "testcase id", "รหัส test case", "รหัสกรณีทดสอบ"),
    "title": ("test case objective", "objective", "test case name", "test case title", "title", "วัตถุประสงค์", "ชื่อกรณีทดสอบ"),
    "test_steps": ("test step", "test steps", "steps", "ขั้นตอน"),
    "test_data": ("test data", "ข้อมูลทดสอบ"),
    "type": ("test type", "type", "ประเภท"),
    "expected_result": ("expected result", "expected", "ผลที่คาดหวัง", "ผลลัพธ์ที่คาดหวัง"),
    "remark": ("remark", "หมายเหตุ"),
    "automate": ("automate", "automation", "automatable"),
    "req_no": ("req no.", "req no", "requirement", "req", "requirement id"),
    "preconditions": ("precondition", "preconditions", "pre-condition", "เงื่อนไขก่อนทดสอบ"),
    "priority": ("priority", "ความสำคัญ"),
}
_REQ_ID_IN_CELL = re.compile(r"\b(?:FR|NFR|IF|REQ|UR|SR)(?:[-_]?[A-Z]{1,8})?[-_]?\d{1,4}\b")
_BR_ID_IN_CELL = re.compile(r"\bBR(?:[-_]?[A-Z]{1,8})?[-_]?\d{1,4}\b")


def _md_cells(line: str) -> list:
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [c.strip() for c in re.split(r"(?<!\\)\|", line)]


def _map_tc_header(cells: list) -> dict:
    out = {}
    for i, c in enumerate(cells):
        key = re.sub(r"[*_`]", "", c).strip().lower()
        for field, aliases in _TC_HEADER_ALIASES.items():
            if field not in out and key in aliases:
                out[field] = i
                break
    return out


def parse_test_case_tables(markdown: str, source_name: str) -> list:
    """
    Read every Test Case row from markdown tables whose header has a Test Case ID column
    (the format QA Document Creation exports and the Knowledge Base stores). No model call:
    IDs, steps, data and expected results are kept exactly as written in the document.
    """
    cases, module = [], ""
    lines = (markdown or "").splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        sheet = re.match(r"^#{1,6}\s*(?:Sheet:\s*)?(.+)$", line.strip())
        if sheet:
            module = re.sub(r"^Test Case\s*", "", sheet.group(1).strip()) or sheet.group(1).strip()
        mod_line = re.match(r"^\s*[-*]\s*\*\*Module\s*/\s*Function:?\*\*:?\s*(.+)$", line)
        if mod_line:
            module = mod_line.group(1).split(" / ")[0].strip()
        if line.lstrip().startswith("|"):
            header = _map_tc_header(_md_cells(line))
            if "tc_id" in header and ("test_steps" in header or "expected_result" in header):
                i += 1
                if i < len(lines) and re.match(r"^\s*\|?\s*:?-{2,}", lines[i]):
                    i += 1
                while i < len(lines) and lines[i].lstrip().startswith("|"):
                    cells = _md_cells(lines[i])
                    get = lambda f: cells[header[f]] if f in header and header[f] < len(cells) else ""
                    tc_id = re.sub(r"[*`]", "", get("tc_id")).strip()
                    if tc_id and not re.fullmatch(r"-+|N/?A", tc_id, re.I):
                        steps_raw = re.sub(r"<br\s*/?>", "\n", get("test_steps"), flags=re.I)
                        steps = [s.strip() for s in steps_raw.split("\n") if s.strip()]
                        remark = re.sub(r"<br\s*/?>", " ", get("remark"), flags=re.I)
                        prio_m = re.search(r"Priority:\s*(High|Medium|Low|P[0-3])", remark + " " + get("priority"), re.I)
                        prio = {"high": "P0", "medium": "P1", "low": "P2"}.get((prio_m.group(1) if prio_m else "").lower(),
                                                                         (prio_m.group(1).upper() if prio_m else "P1"))
                        req_cell = get("req_no")
                        reqs = _REQ_ID_IN_CELL.findall(req_cell)
                        brs = _BR_ID_IN_CELL.findall(req_cell + " " + remark)
                        precond = get("preconditions") or re.sub(r"Priority:\s*\w+[,;]?\s*", "", remark).strip(" ,;") or "-"
                        auto_cell = get("automate").strip().lower()
                        cases.append({
                            "tc_id": tc_id,
                            "req_code": ", ".join(dict.fromkeys(reqs)) or req_cell or "-",
                            "module": module or "General",
                            "title": re.sub(r"<br\s*/?>", " ", get("title")),
                            "type": get("type") or "Positive",
                            "priority": prio,
                            "source_doc": source_name,
                            "preconditions": precond,
                            "test_steps": steps,
                            "test_data": re.sub(r"<br\s*/?>", "\n", get("test_data")) or "-",
                            "expected_result": re.sub(r"<br\s*/?>", "\n", get("expected_result")),
                            "business_rule": ", ".join(dict.fromkeys(brs)),
                            "automatable": auto_cell not in ("false", "no", "n", "manual", "0"),
                        })
                    i += 1
                continue
        i += 1
    return cases


def _strategy_decisions(cursor, project_id: str) -> dict:
    """req_code -> decision from the saved Automate plan (empty when there is no plan)."""
    try:
        cursor.execute("SELECT requirement_evaluations FROM qa_automation_strategies WHERE project_id = %s::uuid "
                       "ORDER BY updated_at DESC LIMIT 1", (project_id,))
        row = cursor.fetchone()
        evals = row[0] if row and isinstance(row[0], list) else json.loads(row[0]) if row and row[0] else []
        out = {}
        for e in evals:
            code, dec = e.get("req_code"), e.get("decision")
            if code and dec and (code not in out or dec != "MANUAL_ONLY"):
                out[code] = dec
        return out
    except Exception as e:
        logger.warning(f"Could not read automation plan decisions: {e}")
        return {}


KB_TC_PREFIX = "[KB] "


def _active_test_case_doc_names(cursor, project_id: str) -> set:
    """Filenames of the project's active Test Case documents in the Knowledge Base."""
    cursor.execute("""
        SELECT original_filename FROM documents
        WHERE project_id = %s::uuid AND (status = 'Active' OR status IS NULL)
          AND (doc_category ILIKE '%%test%%' OR original_filename ILIKE '%%test%%case%%')
    """, (project_id,))
    return {r[0] for r in cursor.fetchall() if r[0]}


def get_or_extract_project_test_cases(project_id: str, force_refresh: bool = False):
    """The project's Test Cases, with the Expected Results adjusted to the system's real behaviour laid
    over them (agent_testcase_overrides): kept when the Test Cases are synced again from their document."""
    ok, res = _get_or_extract_project_test_cases(project_id, force_refresh)
    if ok and isinstance(res, dict) and res.get("test_cases"):
        try:
            from agent_testcase_overrides import apply_overrides
            changed = apply_overrides(project_id, res["test_cases"])
            if changed and res.get("source") != "cached_db":   # re-synced from the document: keep them in the rows
                for tc_id in changed:
                    tc = next(t for t in res["test_cases"] if t.get("tc_id") == tc_id)
                    update_project_test_case(project_id, tc_id, {"expected_result": tc["expected_result"]})
        except Exception as e:
            logger.warning("Adjusted Expected Results not applied: %s", e)
    return ok, res


def _get_or_extract_project_test_cases(project_id: str, force_refresh: bool = False):
    """
    Retrieves or extracts structured Test Cases from across the Spectra QA ecosystem:
    1. QA Document Creation (`generated_documents` where doc_type is TestCase / UAT / SRS)
    2. Knowledge Base / QA Consult (`documents` with TestCase / SRS / Requirements)
    3. QA Analysis Diagram (`traceability_matrix`)
    4. Agent 1 (`structured_requirements`)
    """
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if not conn:
            return False, "Database connection unavailable"
        cursor = conn.cursor()

        # Set when the cached list was read from Test Case documents that have since been
        # replaced or removed: rebuild from the current documents, keep manual/imported rows.
        keep_non_document_rows = False

        if not force_refresh:
            cursor.execute("""
                SELECT id, tc_id, req_code, module, title, tc_type, priority, source_doc,
                       preconditions, test_steps, test_data, expected_result, business_rule,
                       automatable, selected
                FROM qa_automation_testcases
                WHERE project_id = %s::uuid
                ORDER BY tc_id ASC, created_at ASC
            """, (project_id,))
            existing_rows = cursor.fetchall()

            cached_doc_names = {str(r[7])[len(KB_TC_PREFIX):] for r in existing_rows
                                if str(r[7] or "").startswith(KB_TC_PREFIX)}
            if cached_doc_names:
                active_doc_names = _active_test_case_doc_names(cursor, project_id)
                if cached_doc_names != active_doc_names:
                    logger.info(f"Test case cache for {project_id} is stale (cached {sorted(cached_doc_names)}, "
                                f"active {sorted(active_doc_names)}); rebuilding from current documents.")
                    if active_doc_names:
                        keep_non_document_rows = True
                    else:
                        # No Test Case document left: drop its rows, keep manual/imported ones (no AI call).
                        cursor.execute("DELETE FROM qa_automation_testcases WHERE project_id = %s::uuid AND source_doc LIKE %s",
                                       (project_id, KB_TC_PREFIX + "%"))
                        conn.commit()
                        existing_rows = [r for r in existing_rows if not str(r[7] or "").startswith(KB_TC_PREFIX)]

            if existing_rows and not keep_non_document_rows:
                tcs = []
                for r in existing_rows:
                    tcs.append({
                        "id": str(r[0]),
                        "tc_id": r[1],
                        "req_code": r[2],
                        "module": r[3],
                        "title": r[4],
                        "type": r[5] or "Positive",
                        "priority": r[6] or "P1",
                        "source_doc": r[7] or "System",
                        "preconditions": r[8] or "-",
                        "test_steps": r[9] if isinstance(r[9], list) else json.loads(r[9] or "[]"),
                        "test_data": r[10] or "-",
                        "expected_result": r[11] or "",
                        "business_rule": r[12] or "",
                        "automatable": bool(r[13]),
                        "selected": bool(r[14])
                    })
                return True, {"test_cases": tcs, "source": "cached_db"}

        # Test Case documents are the source of truth: read every row of their tables, no model call.
        doc_cases = []
        try:
            cursor.execute("""
                SELECT original_filename, full_markdown_content
                FROM documents
                WHERE project_id = %s::uuid AND (status = 'Active' OR status IS NULL)
                  AND (doc_category ILIKE '%%test%%' OR original_filename ILIKE '%%test%%case%%')
                ORDER BY doc_id DESC
            """, (project_id,))
            for fname, md in cursor.fetchall():
                doc_cases += parse_test_case_tables(md or "", f"[KB] {fname}")
        except Exception as kb_tc_err:
            logger.warning(f"KB test case table parse skipped: {kb_tc_err}")
        if not doc_cases:
            try:
                cursor.execute("""
                    SELECT doc_name, markdown_content FROM qa_generated_documents
                    WHERE project_id = %s::uuid AND UPPER(COALESCE(status, '')) = 'COMPLETED' AND doc_type ILIKE '%%test%%'
                    ORDER BY created_at DESC LIMIT 1
                """, (project_id,))
                row = cursor.fetchone()
                if row:
                    doc_cases = parse_test_case_tables(row[1] or "", f"[QA Doc Creation] {row[0]}")
            except Exception as gen_tc_err:
                logger.warning(f"Generated test case table parse skipped: {gen_tc_err}")

        seen_ids, unique_cases = set(), []
        for tc in doc_cases:
            key = (tc["source_doc"], tc["tc_id"])
            if key not in seen_ids:
                seen_ids.add(key)
                unique_cases.append(tc)
        doc_cases = unique_cases

        # Collect raw sources from across agents
        raw_sources = []

        # Source A: Generated Documents from QA Document Creation (Agent 6)
        try:
            cursor.execute("""
                SELECT doc_name, doc_type, SUBSTRING(markdown_content FROM 1 FOR 12000)
                FROM qa_generated_documents
                WHERE project_id = %s::uuid AND UPPER(COALESCE(status, '')) = 'COMPLETED'
                ORDER BY CASE WHEN doc_type ILIKE '%%test%%' THEN 0 ELSE 1 END, created_at DESC
                LIMIT 4
            """, (project_id,))
            for gd in cursor.fetchall():
                if gd[2] and gd[2].strip():
                    raw_sources.append({
                        "source_name": f"[QA Doc Creation] {gd[0]} ({gd[1]})",
                        "doc_type": gd[1],
                        "content": gd[2]
                    })
        except Exception as gd_err:
            logger.warning(f"Generated docs query skipped: {gd_err}")

        # Source B: Scanned / Knowledge Base Documents (especially TestCase / SRS)
        try:
            cursor.execute("""
                SELECT original_filename, doc_category, SUBSTRING(full_markdown_content FROM 1 FOR 12000)
                FROM documents
                WHERE project_id = %s::uuid AND (status = 'Active' OR status IS NULL)
                ORDER BY CASE WHEN doc_category ILIKE '%%test%%' OR original_filename ILIKE '%%tc%%' OR original_filename ILIKE '%%test%%' THEN 0 ELSE 1 END, doc_id DESC
                LIMIT 5
            """, (project_id,))
            for kd in cursor.fetchall():
                if kd[2] and kd[2].strip():
                    raw_sources.append({
                        "source_name": f"[KB / QA Consult] {kd[0]} ({kd[1]})",
                        "doc_type": kd[1],
                        "content": kd[2]
                    })
        except Exception as kd_err:
            logger.warning(f"KB docs query skipped: {kd_err}")

        # Source C: Structured Requirements (Agent 1)
        cursor.execute("""
            SELECT r.req_code, r.title, r.description, r.preconditions, r.steps, r.expected_results, d.original_filename
            FROM structured_requirements r
            LEFT JOIN documents d ON r.doc_id = d.doc_id
            WHERE r.project_id = %s::uuid
            ORDER BY r.req_code ASC
        """, (project_id,))
        struct_reqs = cursor.fetchall()

        # Source D: QA Analysis Diagram Traceability Matrix (Agent 7)
        matrix_items = []
        try:
            cursor.execute("""
                SELECT traceability_matrix
                FROM qa_analysis_diagrams
                WHERE project_id = %s::uuid
                ORDER BY updated_at DESC LIMIT 1
            """, (project_id,))
            m_row = cursor.fetchone()
            if m_row and m_row[0]:
                matrix_items = m_row[0] if isinstance(m_row[0], list) else json.loads(m_row[0] or "[]")
        except Exception:
            pass

        # Prepare prompt for AI to extract rich, business-aligned Test Cases
        reqs_summary = [
            {
                "req_code": r[0],
                "title": r[1],
                "description": (r[2] or "")[:300],
                "preconditions": r[3],
                "steps": r[4],
                "expected_results": r[5],
                "doc_name": r[6] or "Requirement Doc"
            }
            for r in struct_reqs[:25]
        ]

        docs_excerpt = "\n\n---\n\n".join([
            f"Source: {s['source_name']}\n{s['content'][:4500]}"
            for s in raw_sources[:4]
        ])

        prompt = f"""
คุณคือ Senior QA Test Architect งานของคุณคือสกัดและจัดทำรายการ **System Test Cases** ที่มีความแม่นยำสำหรับนำไปสร้าง Playwright Automate Script
โดยดึงข้อมูลจากเอกสาร Test Case ของระบบ, เอกสารจาก QA Document Creation, ผัง Traceability Matrix และ Structured Requirements ด้านล่างนี้

### 1. เอกสาร Test Case และเอกสารในโครงการ:
{docs_excerpt if docs_excerpt else "ไม่มีเอกสาร Markdown โดยตรง ให้สร้างจาก Structured Requirements ด้านล่าง"}

### 2. Structured Requirements ของระบบ:
{json.dumps(reqs_summary, ensure_ascii=False, indent=2) if reqs_summary else "ไม่มี"}

### 3. Traceability Matrix จาก QA Analysis Diagram:
{json.dumps(matrix_items[:15], ensure_ascii=False, indent=2) if matrix_items else "ไม่มี"}

คำแนะนำ:
- หากในเอกสารมีตารางหรือรายการ Test Case อยู่แล้ว ให้ดึงรหัส `tc_id`, ชื่อเรื่อง, ขั้นตอน (`test_steps`), ข้อมูลทดสอบ (`test_data`) และผลลัพธ์ที่คาดหวัง (`expected_result`) ออกมาให้ครบถ้วน
- ให้ครอบคลุมทั้งกรณี **Positive (Happy Path)** และ **Negative / Validation (ตรวจสอบ Business Rule ของลูกค้า)**
- ระบุ `business_rule` (เงื่อนไขทางธุรกิจของลูกค้าที่ต้องการวัดผลความถูกต้อง) ในทุก Test Case

ตอบกลับเป็น JSON Array เท่านั้น ตามโครงสร้างนี้:
[
  {{
    "tc_id": "TC-001",
    "req_code": "REQ-001",
    "module": "ชื่อโมดูลหรือหน้าจอ",
    "title": "ชื่อกรณีทดสอบ (Test Case Title)",
    "type": "Positive | Negative | Boundary",
    "priority": "P0 | P1 | P2",
    "source_doc": "ชื่อเอกสารต้นทาง",
    "preconditions": "เงื่อนไขก่อนเริ่มทดสอบ",
    "test_steps": [
      "1. เปิดหน้าจอ...",
      "2. กรอกข้อมูล...",
      "3. คลิกปุ่ม..."
    ],
    "test_data": "ข้อมูลที่ใช้ทดสอบ เช่น username=admin, status=Active",
    "expected_result": "ผลลัพธ์ที่ระบบต้องแสดงผล",
    "business_rule": "กฎทางธุรกิจของลูกค้าที่ตรวจสอบในข้อนี้",
    "automatable": true,
    "selected": true
  }}
]
"""
        extracted_tcs = None
        if doc_cases:
            logger.info(f"Project test cases: {len(doc_cases)} read from Test Case document tables (no AI call).")
            decisions = _strategy_decisions(cursor, project_id)
            for tc in doc_cases:
                codes = [c.strip() for c in str(tc["req_code"]).split(",") if c.strip()]
                manual_plan = bool(codes) and all(decisions.get(c) == "MANUAL_ONLY" for c in codes)
                tc["selected"] = bool(tc["automatable"]) and not manual_plan
            extracted_tcs = doc_cases
        elif docs_excerpt or reqs_summary or matrix_items:
            try:
                raw_resp, usage_metadata = call_gemini(prompt)
                if usage_metadata:
                    try:
                        from db_ingestion import log_api_usage
                        log_api_usage("Agent_Playwright_TestCase_Extractor", os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite"), usage_metadata)
                    except Exception:
                        pass
                parsed = _clean_json_response(raw_resp)
                if isinstance(parsed, dict) and "test_cases" in parsed:
                    extracted_tcs = parsed["test_cases"]
                elif isinstance(parsed, list):
                    extracted_tcs = parsed
            except Exception as tc_ai_err:
                logger.warning(f"AI Test Case extraction fallback: {tc_ai_err}")

        # Fallback: convert structured_requirements directly into Positive + Negative Test Cases
        if not extracted_tcs:
            extracted_tcs = []
            for idx, r in enumerate(struct_reqs, 1):
                r_code = r[0] or f"REQ-{idx:03d}"
                r_title = r[1] or f"Feature {idx}"
                r_steps = r[4] if isinstance(r[4], list) and r[4] else [
                    f"1. เข้าสู่หน้าจอ {r_title}",
                    "2. กรอกข้อมูลหรือเลือกเงื่อนไขตามที่กำหนด",
                    "3. กดปุ่มดำเนินการและตรวจสอบผลลัพธ์"
                ]
                r_exp = r[5] if isinstance(r[5], list) and r[5] else ["ระบบบันทึกและแสดงผลข้อมูลถูกต้องตามข้อกำหนด"]
                doc_name = r[6] or "Project Requirement"

                extracted_tcs.append({
                    "tc_id": f"TC-{idx:03d}-POS",
                    "req_code": r_code,
                    "module": r_title.split("-")[0].strip()[:40] or "Core Module",
                    "title": f"[Positive] ตรวจสอบการทำงานปกติของ {r_title}",
                    "type": "Positive",
                    "priority": "P0" if idx <= 3 else "P1",
                    "source_doc": doc_name,
                    "preconditions": r[3] or "ผู้ใช้งานเข้าสู่ระบบสำเร็จและมีสิทธิ์เข้าถึงเมนู",
                    "test_steps": r_steps,
                    "test_data": "Valid Business Input Data",
                    "expected_result": " / ".join(str(x) for x in r_exp),
                    "business_rule": f"ระบบต้องทำงานตามขั้นตอนของ {r_code} ({r_title}) และแสดงผลลัพธ์ตรงตามเกณฑ์ธุรกิจ",
                    "automatable": True,
                    "selected": True
                })
                extracted_tcs.append({
                    "tc_id": f"TC-{idx:03d}-NEG",
                    "req_code": r_code,
                    "module": r_title.split("-")[0].strip()[:40] or "Core Module",
                    "title": f"[Negative] ตรวจสอบ Validation และการแจ้งเตือนข้อผิดพลาดของ {r_title}",
                    "type": "Negative",
                    "priority": "P1",
                    "source_doc": doc_name,
                    "preconditions": r[3] or "ผู้ใช้งานอยู่ในหน้าจอที่ต้องการทดสอบ",
                    "test_steps": [
                        f"1. เปิดหน้าจอ {r_title}",
                        "2. เว้นว่างข้อมูลสำคัญ หรือกรอกข้อมูลผิดรูปแบบเงื่อนไขธุรกิจ",
                        "3. กดปุ่มยืนยัน / บันทึกข้อมูล"
                    ],
                    "test_data": "Empty / Invalid Boundary Data",
                    "expected_result": "ระบบไม่อนุญาตให้บันทึกและแสดงข้อความแจ้งเตือน Validation อย่างถูกต้องโดยไม่เกิดข้อผิดพลาด",
                    "business_rule": f"ป้องกันข้อมูลผิดพลาดเข้าสู่ระบบตามกฎ Validation ของ {r_code}",
                    "automatable": True,
                    "selected": True
                })

        # Save to DB
        if keep_non_document_rows:
            cursor.execute("DELETE FROM qa_automation_testcases WHERE project_id = %s::uuid AND source_doc LIKE %s",
                           (project_id, KB_TC_PREFIX + "%"))
        else:
            cursor.execute("DELETE FROM qa_automation_testcases WHERE project_id = %s::uuid", (project_id,))
        saved_tcs = []
        for idx, tc in enumerate(extracted_tcs, 1):
            tc_id = tc.get("tc_id") or f"TC-{idx:03d}"
            req_code = tc.get("req_code") or f"REQ-{idx:03d}"
            module = tc.get("module") or "General"
            title = tc.get("title") or f"Test Case {idx}"
            tc_type = tc.get("type") or "Positive"
            prio = tc.get("priority") or "P1"
            src_doc = tc.get("source_doc") or "Project Knowledge Base"
            precond = tc.get("preconditions") or "-"
            steps = tc.get("test_steps") if isinstance(tc.get("test_steps"), list) else [str(tc.get("test_steps") or "")]
            t_data = tc.get("test_data") or "-"
            exp_res = tc.get("expected_result") or ""
            biz_rule = tc.get("business_rule") or exp_res
            auto_ok = bool(tc.get("automatable", True))
            sel_ok = bool(tc.get("selected", True))

            cursor.execute("""
                INSERT INTO qa_automation_testcases
                (project_id, tc_id, req_code, module, title, tc_type, priority, source_doc,
                 preconditions, test_steps, test_data, expected_result, business_rule, automatable, selected)
                VALUES (%s::uuid, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s, %s, %s, %s)
                RETURNING id
            """, (
                project_id, tc_id, req_code, module, title, tc_type, prio, src_doc,
                precond, json.dumps(steps, ensure_ascii=False), t_data, exp_res, biz_rule, auto_ok, sel_ok
            ))
            row_id = str(cursor.fetchone()[0])
            saved_tcs.append({
                "id": row_id,
                "tc_id": tc_id,
                "req_code": req_code,
                "module": module,
                "title": title,
                "type": tc_type,
                "priority": prio,
                "source_doc": src_doc,
                "preconditions": precond,
                "test_steps": steps,
                "test_data": t_data,
                "expected_result": exp_res,
                "business_rule": biz_rule,
                "automatable": auto_ok,
                "selected": sel_ok
            })

        conn.commit()
        if keep_non_document_rows:
            # Return the rebuilt document rows together with the manual/imported rows that were kept
            ok_all, all_rows = get_or_extract_project_test_cases(project_id, force_refresh=False)
            if ok_all:
                return True, {"test_cases": all_rows.get("test_cases", saved_tcs), "source": "test_case_document"}
        return True, {"test_cases": saved_tcs, "source": "test_case_document" if doc_cases else "extracted"}
    except Exception as e:
        logger.error(f"Error in get_or_extract_project_test_cases: {e}", exc_info=True)
        return False, str(e)
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# ==============================================================================
# 2.5 TEST DATA SYNTHESIS, INLINE CRUD & DATA-DRIVEN IMPORT
# ==============================================================================

def _parse_test_data_map(selected_test_cases: list = None, play_instructions: str = "") -> dict:
    """
    Extracts structured key-value pairs from test_cases[i]['test_data'] and play_instructions.
    Supports formats like:
      - 'username=somchai, email=somchai@company.co.th, amount=2500'
      - JSON object string '{"username": "somchai", "amount": 2500}'
      - play_instructions: 'กรอก email=qa@company.com, ค้นหาคำว่า INV-2026'
    """
    data_map = {}

    def _absorb_string(raw_str: str):
        if not raw_str or not isinstance(raw_str, str):
            return
        txt = raw_str.strip()
        if txt.startswith("{") and txt.endswith("}"):
            try:
                parsed = json.loads(txt)
                if isinstance(parsed, dict):
                    for k, v in parsed.items():
                        if k and v is not None:
                            data_map[str(k).strip().lower()] = str(v).strip()
                    return
            except Exception:
                pass
        for m in re.finditer(r"([a-zA-Z0-9_\-ก-๙]+)\s*[:=]\s*(['\"]?)([^,'\"\n]+)\2", txt):
            k = m.group(1).strip().lower()
            v = m.group(3).strip()
            if k and v and k not in ("http", "https", "step"):
                data_map[k] = v

        q_match = re.search(r"(?:ค้นหา(?:คำว่า)?|search(?:\s+for)?)\s+['\"]?([^,'\"\n]{2,40})['\"]?", txt, re.I)
        if q_match:
            data_map.setdefault("search", q_match.group(1).strip())
            data_map.setdefault("q", q_match.group(1).strip())

    for tc in (selected_test_cases or []):
        if isinstance(tc, dict):
            _absorb_string(str(tc.get("test_data") or ""))

    _absorb_string(play_instructions)
    return data_map


def _resolve_smart_field_value(el: dict, data_map: dict, tc_type: str = "Positive") -> str:
    """
    Matches a live DOM input element against parsed Test Data or generates a realistic
    domain-appropriate Thai/English value based on input type, name, id, placeholder, and label.
    """
    el_type = (el.get("type") or "text").lower()
    candidates = [
        (el.get("name") or "").lower(),
        (el.get("id") or "").lower(),
        (el.get("placeholder") or "").lower(),
        (el.get("ariaLabel") or "").lower(),
        (el.get("text") or "").lower(),
    ]
    joined_hint = " ".join(c for c in candidates if c)

    # 1. Exact or substring key match from user/test-case data_map
    for k, v in data_map.items():
        if not k or not v:
            continue
        if any(k == c or (len(k) >= 3 and k in c) for c in candidates if c):
            return v

    # 2. Negative / Boundary mode intentional validation values
    if (tc_type or "").lower() == "negative":
        if el_type == "email" or "email" in joined_hint or "อีเมล" in joined_hint:
            return "invalid-email-format@"
        if el_type == "number" or any(w in joined_hint for w in ("amount", "price", "qty", "ราคา", "จำนวน")):
            return "-99999"
        if any(w in joined_hint for w in ("phone", "tel", "เบอร์")):
            return "abc-invalid-phone"
        return ""

    # 3. Domain-aware realistic Positive defaults
    if el_type == "email" or any(w in joined_hint for w in ("email", "e-mail", "อีเมล")):
        return data_map.get("email") or "qa.automate@spectra-enterprise.co.th"
    if el_type == "tel" or any(w in joined_hint for w in ("phone", "tel", "mobile", "เบอร์โทร", "โทรศัพท์")):
        return data_map.get("phone") or "081-234-5678"
    if el_type == "url" or any(w in joined_hint for w in ("url", "website", "link", "เว็บไซต์")):
        return data_map.get("url") or "https://spectra-qa.example.com"
    if el_type == "date" or any(w in joined_hint for w in ("date", "birth", "วันที่")):
        return data_map.get("date") or "2026-11-30"
    if el_type == "number" or any(w in joined_hint for w in ("amount", "price", "cost", "total", "qty", "quantity", "ราคา", "จำนวน", "ยอดเงิน")):
        return data_map.get("amount") or "2500"
    if any(w in joined_hint for w in ("tax", "citizen", "national", "บัตรประชาชน", "เลขผู้เสียภาษี")):
        return data_map.get("tax_id") or "1100501234567"
    if el_type == "search" or any(w in joined_hint for w in ("search", "query", "keyword", "filter", "ค้นหา", "รหัส")):
        return data_map.get("search") or data_map.get("q") or "REQ-001"
    if any(w in joined_hint for w in ("user", "username", "login", "account", "ชื่อผู้ใช้")):
        return data_map.get("username") or "qa_enterprise_user"
    if any(w in joined_hint for w in ("name", "fullname", "firstname", "customer", "ชื่อ", "ลูกค้า")):
        return data_map.get("name") or "สมชาย ทดสอบระบบ (QA Verified)"
    if any(w in joined_hint for w in ("address", "location", "ที่อยู่")):
        return data_map.get("address") or "99 อาคารสเปกตรา ถนนสุขุมวิท กรุงเทพฯ 10110"

    # Fallback to first available value in data_map or realistic identifier
    if data_map:
        first_val = next(iter(data_map.values()))
        if first_val:
            return first_val
    return "Spectra_QA_Verified_2026"


def update_project_test_case(project_id: str, tc_identifier: str, updates: dict):
    """Updates or inserts an edited Test Case (including inline test_data edits) in PostgreSQL."""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if not conn:
            return False, "Database connection unavailable"
        cursor = conn.cursor()

        steps = updates.get("test_steps")
        if isinstance(steps, str):
            steps = [s.strip() for s in steps.split("\n") if s.strip()]
        elif not isinstance(steps, list):
            steps = None

        # Match by UUID id or by tc_id within project
        is_uuid = False
        try:
            uuid.UUID(str(tc_identifier))
            is_uuid = True
        except Exception:
            is_uuid = False

        if is_uuid:
            cursor.execute(
                "SELECT id FROM qa_automation_testcases WHERE id = %s::uuid AND project_id = %s::uuid",
                (tc_identifier, project_id)
            )
        else:
            cursor.execute(
                "SELECT id FROM qa_automation_testcases WHERE tc_id = %s AND project_id = %s::uuid LIMIT 1",
                (tc_identifier, project_id)
            )
        row = cursor.fetchone()

        if row:
            target_uuid = str(row[0])
            cursor.execute("""
                UPDATE qa_automation_testcases
                SET tc_id = COALESCE(%s, tc_id),
                    req_code = COALESCE(%s, req_code),
                    module = COALESCE(%s, module),
                    title = COALESCE(%s, title),
                    tc_type = COALESCE(%s, tc_type),
                    priority = COALESCE(%s, priority),
                    preconditions = COALESCE(%s, preconditions),
                    test_steps = COALESCE(%s::jsonb, test_steps),
                    test_data = COALESCE(%s, test_data),
                    expected_result = COALESCE(%s, expected_result),
                    business_rule = COALESCE(%s, business_rule),
                    selected = COALESCE(%s, selected)
                WHERE id = %s::uuid
            """, (
                updates.get("tc_id"),
                updates.get("req_code"),
                updates.get("module"),
                updates.get("title"),
                updates.get("type") or updates.get("tc_type"),
                updates.get("priority"),
                updates.get("preconditions"),
                json.dumps(steps, ensure_ascii=False) if steps is not None else None,
                updates.get("test_data"),
                updates.get("expected_result"),
                updates.get("business_rule"),
                updates.get("selected") if isinstance(updates.get("selected"), bool) else None,
                target_uuid
            ))
            conn.commit()
            return True, {"id": target_uuid, "updated": True}
        else:
            # Insert as new persisted test case
            cursor.execute("""
                INSERT INTO qa_automation_testcases
                (project_id, tc_id, req_code, module, title, tc_type, priority, source_doc,
                 preconditions, test_steps, test_data, expected_result, business_rule, automatable, selected)
                VALUES (%s::uuid, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s, %s, TRUE, TRUE)
                RETURNING id
            """, (
                project_id,
                updates.get("tc_id") or tc_identifier or "TC-CUSTOM-01",
                updates.get("req_code") or "REQ-001",
                updates.get("module") or "Custom Module",
                updates.get("title") or "Custom Test Case",
                updates.get("type") or "Positive",
                updates.get("priority") or "P1",
                updates.get("source_doc") or "Manual / Custom Studio",
                updates.get("preconditions") or "ผู้ใช้งานพร้อมทดสอบบนหน้าเว็บ",
                json.dumps(steps or ["1. เปิดหน้าเว็บเป้าหมาย", "2. กรอกข้อมูลตาม Test Data", "3. ตรวจสอบผลลัพธ์"], ensure_ascii=False),
                updates.get("test_data") or "username=qa_user, status=Active",
                updates.get("expected_result") or "ระบบทำงานถูกต้องตามข้อกำหนด",
                updates.get("business_rule") or updates.get("expected_result") or "ตรงตามเกณฑ์ธุรกิจลูกค้า"
            ))
            new_id = str(cursor.fetchone()[0])
            conn.commit()
            return True, {"id": new_id, "created": True}
    except Exception as e:
        logger.error(f"Error updating test case {tc_identifier}: {e}", exc_info=True)
        return False, str(e)
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def delete_project_test_case(project_id: str, tc_identifier: str):
    """Deletes a Test Case from qa_automation_testcases."""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            uuid.UUID(str(tc_identifier))
            cursor.execute("DELETE FROM qa_automation_testcases WHERE id = %s::uuid AND project_id = %s::uuid", (tc_identifier, project_id))
        except Exception:
            cursor.execute("DELETE FROM qa_automation_testcases WHERE tc_id = %s AND project_id = %s::uuid", (tc_identifier, project_id))
        conn.commit()
        return True, {"deleted": cursor.rowcount > 0}
    except Exception as e:
        return False, str(e)
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def import_test_cases_dataset(project_id: str, rows: list, replace_existing: bool = False):
    """Imports Data-Driven Test Cases / Test Data rows (from JSON or CSV) into qa_automation_testcases."""
    conn = None
    cursor = None
    try:
        if not isinstance(rows, list) or len(rows) == 0:
            return False, "ไม่พบรายการข้อมูลสำหรับนำเข้า"
        conn = get_db_connection()
        cursor = conn.cursor()
        if replace_existing:
            cursor.execute("DELETE FROM qa_automation_testcases WHERE project_id = %s::uuid", (project_id,))

        imported_count = 0
        for idx, r in enumerate(rows, 1):
            if not isinstance(r, dict):
                continue
            tc_id = str(r.get("tc_id") or r.get("id") or f"TC-DATA-{idx:03d}").strip()
            req_code = str(r.get("req_code") or r.get("requirement") or "REQ-001").strip()
            module = str(r.get("module") or "Data-Driven Suite").strip()
            title = str(r.get("title") or r.get("scenario") or f"Data-Driven Test {tc_id}").strip()
            tc_type = str(r.get("type") or r.get("tc_type") or "Positive").strip()
            prio = str(r.get("priority") or "P1").strip()
            steps = r.get("test_steps")
            if isinstance(steps, str):
                steps = [s.strip() for s in re.split(r"[\n;|]+", steps) if s.strip()]
            elif not isinstance(steps, list) or not steps:
                steps = ["1. เปิดหน้าเว็บเป้าหมาย", "2. กรอกข้อมูลตามชุด Test Data", "3. ตรวจสอบผลลัพธ์"]

            t_data = r.get("test_data")
            if isinstance(t_data, dict):
                t_data = ", ".join(f"{k}={v}" for k, v in t_data.items())
            elif not t_data:
                # Build key=value string from remaining CSV/JSON columns
                reserved = {"tc_id", "id", "req_code", "requirement", "module", "title", "scenario", "type", "tc_type", "priority", "test_steps", "test_data", "expected_result", "business_rule", "source_doc", "preconditions"}
                extra_kv = [f"{k}={v}" for k, v in r.items() if k not in reserved and v not in (None, "")]
                t_data = ", ".join(extra_kv) if extra_kv else "status=Active"

            exp_res = str(r.get("expected_result") or "ระบบประมวลผลข้อมูลถูกต้องตามเงื่อนไข").strip()
            biz_rule = str(r.get("business_rule") or exp_res).strip()

            cursor.execute("""
                INSERT INTO qa_automation_testcases
                (project_id, tc_id, req_code, module, title, tc_type, priority, source_doc,
                 preconditions, test_steps, test_data, expected_result, business_rule, automatable, selected)
                VALUES (%s::uuid, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s, %s, TRUE, TRUE)
            """, (
                project_id, tc_id, req_code, module, title, tc_type, prio,
                str(r.get("source_doc") or "Imported Dataset (CSV/JSON)"),
                str(r.get("preconditions") or "-"),
                json.dumps(steps, ensure_ascii=False),
                str(t_data), exp_res, biz_rule
            ))
            imported_count += 1

        conn.commit()
        ok, latest = get_or_extract_project_test_cases(project_id, force_refresh=False)
        return True, {"imported_count": imported_count, "test_cases": latest.get("test_cases", []) if ok else []}
    except Exception as e:
        logger.error(f"Error importing test dataset: {e}", exc_info=True)
        return False, str(e)
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def synthesize_smart_test_data(project_id: str, web_elements: list = None, target_url: str = "", custom_context: str = ""):
    """
    Fills key=value Test Data ONLY for test cases that have none yet, using live DOM input fields
    (if any), API Collection endpoints and the case's own steps. Test Data that came from the
    Test Case document or was typed by a user is never overwritten.
    """
    try:
        ok, res = get_or_extract_project_test_cases(project_id, force_refresh=False)
        if not ok or not res.get("test_cases"):
            ok, res = get_or_extract_project_test_cases(project_id, force_refresh=True)
        if not ok:
            return False, res

        test_cases = res.get("test_cases", [])
        if not test_cases:
            return False, "ยังไม่มีรายการ Test Case ในโครงการ กรุณาดึง Requirement หรือสร้าง Test Case ก่อน"

        # Collect input field names from web_elements if available
        input_fields = []
        for el in (web_elements or []):
            if isinstance(el, dict) and el.get("tag") in ("input", "textarea", "select"):
                fname = el.get("name") or el.get("id") or el.get("placeholder") or el.get("ariaLabel")
                ftype = el.get("type") or el.get("tag")
                if fname:
                    input_fields.append({"field": str(fname).strip(), "type": str(ftype).strip()})

        # Collect API sample fields from project API Collections
        api_endpoints = []
        try:
            from api_collections_manager import get_project_all_endpoints
            ok_api, eps = get_project_all_endpoints(project_id)
            if ok_api and eps:
                api_endpoints = [{"method": e.get("method"), "path": e.get("path"), "summary": e.get("summary")} for e in eps[:12]]
        except Exception:
            pass

        field_names = [f["field"] for f in input_fields[:8]]
        targets = [tc for tc in test_cases if not str(tc.get("test_data") or "").strip()]
        kept = len(test_cases) - len(targets)
        if not targets:
            return True, {"test_cases": test_cases, "fields_detected": field_names, "filled": 0, "kept": kept}

        # Deterministic field-aware test data builder (always succeeds immediately, then optionally enriched by AI)
        for idx, tc in enumerate(targets, 1):
            tc_type = (tc.get("type") or "Positive").lower()
            title_low = (tc.get("title") or "").lower() + " " + (tc.get("module") or "").lower()
            kv_pairs = []

            if input_fields:
                for f_obj in input_fields[:5]:
                    fn = f_obj["field"]
                    val = _resolve_smart_field_value(
                        {"name": fn, "type": f_obj["type"], "placeholder": fn},
                        {},
                        tc_type=tc.get("type", "Positive")
                    )
                    kv_pairs.append(f"{fn}={val if val != '' else '<EMPTY>'}")
            else:
                if any(w in title_low for w in ("login", "auth", "เข้าสู่ระบบ", "รหัสผ่าน", "สมาชิก")):
                    if tc_type == "negative":
                        kv_pairs = ["username=invalid_user@company.co.th", "password=WrongPass!00", "expected_status=401_Unauthorized"]
                    elif tc_type == "boundary":
                        kv_pairs = ["username=a@b.co", "password=MaxLen_72_Chars_Boundary_Check_2026!@#"]
                    else:
                        kv_pairs = ["username=qa.admin@spectra.co.th", "password=Spectra@2026!", "role=Admin"]
                elif any(w in title_low for w in ("search", "filter", "ค้นหา", "รายงาน", "ตาราง")):
                    if tc_type == "negative":
                        kv_pairs = ["keyword=__NON_EXISTENT_99999__", "date_from=2026-12-31", "date_to=2026-01-01"]
                    else:
                        kv_pairs = [f"keyword={tc.get('req_code', 'REQ-001')}", "status=Active", "page=1", "limit=20"]
                elif any(w in title_low for w in ("payment", "order", "invoice", "ชำระเงิน", "คำสั่งซื้อ", "ราคา", "งบประมาณ")):
                    if tc_type == "negative":
                        kv_pairs = ["order_id=ORD-INVALID", "amount=-500.00", "currency=THB"]
                    elif tc_type == "boundary":
                        kv_pairs = ["order_id=ORD-2026-MAX", "amount=9999999.99", "discount_percent=100"]
                    else:
                        kv_pairs = [f"order_id=ORD-2026-{idx:03d}", "customer_name=บริษัท สเปกตรา จำกัด", "amount=15400.00", "status=PAID"]
                else:
                    if tc_type == "negative":
                        kv_pairs = [f"record_id=INVALID-{idx:03d}", "input_value=<EMPTY_REQUIRED>", "action=Submit"]
                    elif tc_type == "boundary":
                        kv_pairs = [f"record_id=BND-{idx:03d}", "max_length_text=255_CHARS_LIMIT", "min_value=0"]
                    else:
                        kv_pairs = [
                            f"record_id=QA-2026-{idx:03d}",
                            f"ref_code={tc.get('req_code', 'REQ-001')}",
                            "name=ข้อมูลทดสอบมาตรฐาน (Verified Input)",
                            "status=Active"
                        ]

            tc["test_data"] = ", ".join(kv_pairs)

        # Optional AI refinement for richer domain-specific values if Gemini credits are available
        try:
            prompt = f"""
คุณคือ Principal QA Data Architect จงสร้าง **Test Data (key=value)** ที่สมจริงและพร้อมนำไปกรอกใน Playwright Automate Script
สำหรับรายการ Test Cases ด้านล่างนี้ โดยอ้างอิงจากฟิลด์บนหน้าเว็บจริง: {json.dumps(field_names, ensure_ascii=False)}
และ API Endpoints ของโครงการ: {json.dumps(api_endpoints, ensure_ascii=False)}
บริบทเพิ่มเติม: {custom_context or target_url}

รายการ Test Cases:
{json.dumps([{"tc_id": t["tc_id"], "title": t["title"], "type": t["type"], "test_steps": t.get("test_steps"),
              "expected_result": t.get("expected_result")} for t in targets[:30]], ensure_ascii=False, indent=2)}

ตอบกลับเป็น JSON Object ที่จับคู่ `tc_id` กับสตริง `test_data` (รูปแบบ `key1=value1, key2=value2`) เท่านั้น:
{{
  "TC-001": "username=somchai@company.co.th, amount=2500, status=Active"
}}
"""
            raw_ai, _ = call_gemini(prompt)
            ai_map = _clean_json_response(raw_ai)
            if isinstance(ai_map, dict):
                for tc in targets:
                    mapped_val = ai_map.get(tc["tc_id"])
                    if mapped_val and isinstance(mapped_val, str) and len(mapped_val.strip()) > 3:
                        tc["test_data"] = mapped_val.strip()
        except Exception as ai_td_err:
            logger.info(f"Using deterministic field-aware Test Data synthesis: {ai_td_err}")

        # Persist only the values filled in this run
        conn = get_db_connection()
        if conn:
            cur = conn.cursor()
            for tc in targets:
                cur.execute(
                    "UPDATE qa_automation_testcases SET test_data = %s WHERE id = %s::uuid AND project_id = %s::uuid",
                    (tc["test_data"], tc["id"], project_id)
                )
            conn.commit()
            cur.close()
            conn.close()

        return True, {"test_cases": test_cases, "fields_detected": field_names, "filled": len(targets), "kept": kept}
    except Exception as e:
        logger.error(f"Error synthesizing smart test data: {e}", exc_info=True)
        return False, str(e)


# ==============================================================================
# 3. PLAYWRIGHT MCP INTERACTIVE WEB EXPLORER & LIVE ACTION RECORDER
# ==============================================================================

_MENU_SEP_RE = re.compile(r"\s*(?:>|›|»|→)\s*")
_MENU_UNSAFE_RE = re.compile(r"delete|remove|logout|log out|sign out|ลบ|ออกจากระบบ|ยกเลิก|cancel|submit|send|ส่ง|บันทึก|save", re.I)


def _menu_path_from_instructions(text: str) -> list:
    """The first 'A > B > C' path in the play instructions (at least 2 steps), else []."""
    for line in re.split(r"[\n;]+", str(text or "")):
        if not re.search(r">|›|»|→", line):
            continue
        parts = [p.strip(" '\"`“”") for p in _MENU_SEP_RE.split(line)]
        # drop leading words before the first menu name ("เข้าเมนู Manifest" -> "Manifest")
        parts[0] = re.sub(r"^.*?(?:เมนู|menu)\s*", "", parts[0], flags=re.I).strip() or parts[0]
        parts[-1] = re.split(r"\s+(?:แล้ว|และ|เพื่อ)|\s+(?:then|and)\s+|[,(]\s*(?:ห้าม|do not)", parts[-1], 1, flags=re.I)[0].strip()
        parts = [p.strip(" '\"`“”") for p in parts]
        parts = [p for p in parts if 0 < len(p) <= 60]
        if len(parts) >= 2:
            return parts
    return []


def _follow_menu_path(page, path: list, record_step) -> bool:
    """Click each menu label in turn (exact text first, then contains). Never clicks labels that
    look like delete / send / save / logout. True when the whole path was followed."""
    if not path:
        return False
    for label in path:
        if _MENU_UNSAFE_RE.search(label):
            return False
        safe = label.replace("'", "\\'")
        loc = page.get_by_text(label, exact=True)
        code = f"page.getByText('{safe}', {{ exact: true }})"
        try:
            if not loc.count():
                loc = page.get_by_text(label)
                code = f"page.getByText('{safe}')"
            target = next((loc.nth(i) for i in range(min(loc.count(), 5)) if loc.nth(i).is_visible()), None)
            if target is None:
                record_step("click", "browser_click", f"หาเมนู '{label}' ไม่เจอ", code, f"await {code}.first().click();", "FAILED")
                return False
            target.click(timeout=5000)
            record_step("click", "browser_click", f"เปิดเมนู '{label}'", code, f"await {code}.first().click();")
            page.wait_for_timeout(900)
        except Exception as e:
            record_step("click", "browser_click", f"คลิกเมนู '{label}' ไม่สำเร็จ: {str(e)[:120]}", code, f"await {code}.first().click();", "FAILED")
            return False
    try:
        page.wait_for_load_state("networkidle", timeout=8000)
    except Exception:
        pass
    page.wait_for_timeout(800)
    return True


def playwright_mcp_interactive_play(
    project_id: str,
    url: str,
    username: str = "",
    password: str = "",
    play_instructions: str = "",
    selected_test_cases: list = None,
    browser_type: str = "chromium"
):
    """
    Playwright MCP Interactive Web Play & Recorder:
    - Connects to the target URL using Playwright (Chromium/Firefox/WebKit)
    - Emulates Playwright MCP Server tools:
      * browser_navigate
      * browser_snapshot (Accessibility Tree + Best Playwright Locators: getByRole, getByLabel, getByPlaceholder, getByTestId)
      * browser_click / browser_type / browser_fill / browser_verify
      * browser_take_screenshot
    - Autonomous exploration & flow play guided by selected Test Cases or user instructions
    - Records every executed step with exact Playwright TypeScript code snippet & locator
    """
    from playwright.sync_api import sync_playwright

    if not url or not url.strip():
        return False, "กรุณาระบุ Target URL ที่ต้องการให้ Playwright MCP เข้าสำรวจและเล่นระบบ"

    try:
        target_url = validate_navigation_url(url)
    except ValueError as url_err:
        return False, f"URL เป้าหมายไม่ผ่านการตรวจสอบความปลอดภัย: {url_err}"

    attachments_dir = BASE_DIR / "uploads" / "attachments"
    attachments_dir.mkdir(parents=True, exist_ok=True)
    shot_filename = f"mcp_play_{uuid.uuid4().hex[:10]}.png"
    shot_path = attachments_dir / shot_filename

    recorded_actions = []
    mcp_tool_calls = []
    pages_state = []
    console_errors = []
    step_counter = 0

    def record_step(action_type, mcp_tool, description, locator_code, playwright_line, status="PASSED", details=""):
        nonlocal step_counter
        step_counter += 1
        entry = {
            "step_no": step_counter,
            "action_type": action_type,
            "mcp_tool": mcp_tool,
            "description": description,
            "locator": locator_code,
            "playwright_code": playwright_line,
            "status": status,
            "details": details,
            "timestamp": datetime.now(timezone.utc).strftime("%H:%M:%S")
        }
        recorded_actions.append(entry)
        mcp_tool_calls.append(f"[MCP:{mcp_tool}] {description} -> {playwright_line}")

    try:
        with sync_playwright() as p:
            launcher = getattr(p, browser_type if browser_type in ("chromium", "firefox", "webkit") else "chromium", p.chromium)
            browser = launcher.launch(headless=True, args=["--no-sandbox", "--disable-setuid-sandbox"] if browser_type == "chromium" else [])
            context = browser.new_context(
                viewport={"width": 1366, "height": 820},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
            )
            page = context.new_page()
            install_playwright_ssrf_guard(page)
            page.on("console", lambda msg: console_errors.append(f"[{msg.type}] {msg.text}") if msg.type in ("error", "warning") else None)

            # Step 1: browser_navigate
            t0 = time.time()
            page.goto(target_url, wait_until="domcontentloaded", timeout=20000)
            try:
                page.wait_for_load_state("networkidle", timeout=6000)
            except Exception:
                pass
            nav_ms = round((time.time() - t0) * 1000)
            page_title = page.title() or "Target Application"

            record_step(
                "navigate",
                "browser_navigate",
                f"เข้าสู่หน้าเว็บไซต์เป้าหมาย ({page_title}) ใช้เวลา {nav_ms}ms",
                f"'{target_url}'",
                f"await page.goto('{target_url}');",
                "PASSED",
                f"Title: {page_title}"
            )

            # Step 2: Optional Auto-Login via Playwright MCP
            if username and password:
                user_loc = page.locator('input[type="text"], input[type="email"], input[name*="user" i], input[name*="email" i], input[id*="user" i]').first
                pass_loc = page.locator('input[type="password"], input[name*="pass" i], input[id*="pass" i]').first
                if user_loc.count() > 0 and pass_loc.count() > 0 and user_loc.is_visible():
                    user_loc.fill(username)
                    record_step(
                        "fill",
                        "browser_type",
                        f"กรอกข้อมูลผู้ใช้งาน (Username: {username})",
                        "page.locator('input[type=\"text\"], input[type=\"email\"]').first",
                        f"await page.locator('input[type=\"text\"], input[type=\"email\"]').first.fill('{username}');"
                    )
                    pass_loc.fill(password)
                    record_step(
                        "fill",
                        "browser_type",
                        "กรอกรหัสผ่าน (Password)",
                        "page.locator('input[type=\"password\"]').first",
                        "await page.locator('input[type=\"password\"]').first.fill(process.env.TEST_PASSWORD || '***');"
                    )
                    submit_btn = page.locator('button[type="submit"], input[type="submit"], button:has-text("Login"), button:has-text("เข้าสู่ระบบ"), button:has-text("Sign in")').first
                    if submit_btn.count() > 0 and submit_btn.is_visible():
                        submit_btn.click()
                        record_step(
                            "click",
                            "browser_click",
                            "คลิกปุ่มเข้าสู่ระบบ (Submit Login)",
                            "page.locator('button[type=\"submit\"]').first",
                            "await page.locator('button[type=\"submit\"]').first.click();"
                        )
                    else:
                        pass_loc.press("Enter")
                        record_step(
                            "press",
                            "browser_press_key",
                            "กดปุ่ม Enter เพื่อเข้าสู่ระบบ",
                            "page.locator('input[type=\"password\"]').first",
                            "await page.locator('input[type=\"password\"]').first.press('Enter');"
                        )
                    # Single-page apps keep loading after the click: wait for the login form to go
                    # and the next page to settle, or the snapshot reads an empty page
                    try:
                        pass_loc.wait_for(state="hidden", timeout=20000)
                    except Exception:
                        pass
                    try:
                        page.wait_for_load_state("networkidle", timeout=8000)
                    except Exception:
                        pass
                    page.wait_for_timeout(1200)

            # Helper to extract rich Accessibility & Smart Playwright Locator Snapshot
            def capture_mcp_snapshot(curr_page):
                c_title = curr_page.title()
                c_url = curr_page.url
                snapshot_data = curr_page.evaluate("""() => {
                    const elements = [];
                    const tables = [];
                    const forms = [];
                    const headings = [];

                    document.querySelectorAll('h1, h2, h3, [role="heading"]').forEach(h => {
                        const t = (h.innerText || '').trim();
                        if (t && t.length < 120) headings.push({ tag: h.tagName.toLowerCase(), text: t });
                    });

                    document.querySelectorAll('table, [role="table"], [role="grid"]').forEach(tbl => {
                        const headers = [];
                        tbl.querySelectorAll('th, [role="columnheader"]').forEach(th => {
                            const ht = (th.innerText || '').trim();
                            if (ht) headers.push(ht);
                        });
                        const rows = tbl.querySelectorAll('tr, [role="row"]').length;
                        tables.push({ headers, rows });
                    });

                    const selector = 'button, a, input, select, textarea, [role="button"], [role="tab"], [role="menuitem"], [data-testid]';
                    document.querySelectorAll(selector).forEach(el => {
                        const rect = el.getBoundingClientRect();
                        if (rect.width <= 0 || rect.height <= 0) return;

                        const tag = el.tagName.toLowerCase();
                        const text = (el.innerText || el.value || '').trim().slice(0, 80);
                        const placeholder = el.getAttribute('placeholder') || '';
                        const ariaLabel = el.getAttribute('aria-label') || '';
                        const testId = el.getAttribute('data-testid') || el.getAttribute('data-test') || '';
                        const role = el.getAttribute('role') || (tag === 'button' ? 'button' : tag === 'a' ? 'link' : '');
                        const id = el.id || null;
                        const name = el.getAttribute('name') || null;
                        const type = el.getAttribute('type') || null;
                        const href = el.getAttribute('href') || null;

                        // Synthesize best resilient Playwright locator
                        let recommendedLocator = '';
                        if (testId) {
                            recommendedLocator = `page.getByTestId('${testId.replace(/'/g, "\\'")}')`;
                        } else if (role && (ariaLabel || text) && text.length <= 45) {
                            const lbl = (ariaLabel || text).replace(/'/g, "\\'").replace(/\\n/g, ' ');
                            recommendedLocator = `page.getByRole('${role}', { name: '${lbl}' })`;
                        } else if (placeholder) {
                            recommendedLocator = `page.getByPlaceholder('${placeholder.replace(/'/g, "\\'")}')`;
                        } else if (ariaLabel) {
                            recommendedLocator = `page.getByLabel('${ariaLabel.replace(/'/g, "\\'")}')`;
                        } else if (id) {
                            recommendedLocator = `page.locator('#${id}')`;
                        } else if (name) {
                            recommendedLocator = `page.locator('${tag}[name="${name}"]')`;
                        } else if (text && text.length <= 40) {
                            recommendedLocator = `page.getByText('${text.replace(/'/g, "\\'").replace(/\\n/g, ' ')}')`;
                        } else {
                            recommendedLocator = `page.locator('${tag}').first()`;
                        }

                        elements.push({
                            tag,
                            text: text || placeholder || ariaLabel || id || name || tag,
                            id,
                            name,
                            type,
                            role,
                            testId: testId || null,
                            placeholder: placeholder || null,
                            ariaLabel: ariaLabel || null,
                            href,
                            className: typeof el.className === 'string' ? el.className.slice(0, 80) : null,
                            recommended_locator: recommendedLocator
                        });
                    });

                    return {
                        elements: elements.slice(0, 120),
                        tables,
                        headings: headings.slice(0, 20)
                    };
                }""")
                return {
                    "url": c_url,
                    "title": c_title,
                    "elements": snapshot_data.get("elements", []),
                    "tables": snapshot_data.get("tables", []),
                    "headings": snapshot_data.get("headings", [])
                }

            # Step 2b: follow a menu path from the instructions ("Manifest > Sea Manifest > ...")
            followed_menu = _follow_menu_path(page, _menu_path_from_instructions(play_instructions), record_step)

            # Step 3: browser_snapshot on main page (wait for content: SPAs render after load)
            initial_state = capture_mcp_snapshot(page)
            for _ in range(6):
                if initial_state["elements"]:
                    break
                page.wait_for_timeout(1000)
                initial_state = capture_mcp_snapshot(page)
            pages_state.append(initial_state)

            record_step(
                "snapshot",
                "browser_snapshot",
                f"ดึงโครงสร้าง Accessibility Tree & Playwright Locators พบ {len(initial_state['elements'])} Interactive Elements",
                "page",
                f"await expect(page).toHaveTitle(/{re.escape(initial_state['title'][:25])}/i);" if initial_state["title"] else "await expect(page.locator('body')).toBeVisible();",
                "PASSED",
                f"Headings: {len(initial_state['headings'])}, Tables: {len(initial_state['tables'])}"
            )

            # Step 4: Interactive Play — Fill inputs using Smart Test Data & Play Instructions + Capture XHR APIs
            data_map = _parse_test_data_map(selected_test_cases, play_instructions)
            active_tc_type = "Positive"
            if selected_test_cases and isinstance(selected_test_cases[0], dict):
                active_tc_type = selected_test_cases[0].get("type") or "Positive"

            played_interactions = 0
            for el in initial_state["elements"]:
                if played_interactions >= 6:
                    break
                tag = el.get("tag")
                el_type = (el.get("type") or "").lower()
                rec_loc = el.get("recommended_locator") or "page.locator('body')"
                label_txt = (el.get("text") or "").strip()

                # Fill inputs / textareas using context-aware Test Data instead of dummy constant
                if tag in ("input", "textarea") and el_type in ("text", "search", "email", "tel", "number", "url", "date", "") and played_interactions < 4:
                    try:
                        sel_str = (
                            f"#{el['id']}"
                            if el.get("id")
                            else (
                                f"{tag}[name='{el['name']}']"
                                if el.get("name")
                                else f"{tag}[placeholder='{el['placeholder']}']"
                                if el.get("placeholder")
                                else None
                            )
                        )
                        if sel_str:
                            loc = page.locator(sel_str).first
                            if loc.count() > 0 and loc.is_visible():
                                sample_val = _resolve_smart_field_value(el, data_map, tc_type=active_tc_type)
                                loc.fill(sample_val)
                                safe_val_js = sample_val.replace("'", "\\'")
                                record_step(
                                    "fill",
                                    "browser_type",
                                    f"กรอกข้อมูลทดสอบ (Test Data: '{sample_val}') ลงในฟิลด์ '{label_txt}'",
                                    rec_loc,
                                    f"await {rec_loc}.fill('{safe_val_js}');"
                                )
                                played_interactions += 1
                    except Exception:
                        pass

                # Verify or click buttons/tabs (prioritizing buttons mentioned in play_instructions)
                elif tag in ("button", "a") and label_txt and len(label_txt) <= 35:
                    lower_lbl = label_txt.lower()
                    if any(bad in lower_lbl for bad in ("delete", "ลบ", "logout", "ออกจากระบบ", "remove", "reset")):
                        continue
                    if play_instructions and label_txt.lower() in play_instructions.lower():
                        try:
                            btn_loc = page.get_by_text(label_txt).first
                            if btn_loc.count() > 0 and btn_loc.is_visible():
                                btn_loc.click(timeout=3000)
                                record_step(
                                    "click",
                                    "browser_click",
                                    f"คลิกปุ่ม/แท็บ '{label_txt}' ตามคำสั่ง Play Instructions",
                                    rec_loc,
                                    f"await {rec_loc}.first().click();"
                                )
                                played_interactions += 1
                                continue
                        except Exception:
                            pass
                    record_step(
                        "assert_visible",
                        "browser_verify_element_visible",
                        f"ตรวจสอบปุ่ม/เมนู '{label_txt}' พร้อมใช้งานบนหน้าจอ",
                        rec_loc,
                        f"await expect({rec_loc}.first()).toBeVisible();"
                    )
                    played_interactions += 1

            # Step 5: Crawl up to 2 safe internal links to map multi-page user flow
            base_origin = "/".join(page.url.split("/")[:3])
            internal_links = []
            for el in initial_state["elements"]:
                href = el.get("href") or ""
                if el.get("tag") == "a" and href and not href.startswith("javascript:") and not href.endswith("#"):
                    full_h = href if href.startswith("http") else (base_origin + (href if href.startswith("/") else "/" + href))
                    if full_h.startswith(base_origin) and full_h != page.url and full_h not in internal_links:
                        if not any(x in full_h.lower() for x in ("logout", "signout", "delete")):
                            internal_links.append((full_h, el.get("text") or full_h, el.get("recommended_locator")))

            for link_url, link_text, link_loc in ([] if followed_menu else internal_links[:2]):
                try:
                    safe_link_url = validate_navigation_url(link_url)
                    page.goto(safe_link_url, wait_until="domcontentloaded", timeout=10000)
                    page.wait_for_timeout(800)
                    sub_state = capture_mcp_snapshot(page)
                    pages_state.append(sub_state)
                    record_step(
                        "navigate_flow",
                        "browser_click_and_navigate",
                        f"สำรวจหน้าจอถัดไปใน Flow: '{link_text}' ({sub_state['title'] or link_url})",
                        link_loc or f"'{link_url}'",
                        f"await page.goto('{link_url}');",
                        "PASSED",
                        f"พบ {len(sub_state['elements'])} Interactive Elements"
                    )
                except Exception as nav_e:
                    logger.warning(f"Sub-page crawl note for {link_url}: {nav_e}")

            # Return to main target URL for final screenshot evidence (keep the menu page when one was followed)
            if page.url != target_url and not followed_menu:
                try:
                    page.goto(target_url, wait_until="domcontentloaded", timeout=10000)
                    page.wait_for_timeout(600)
                except Exception:
                    pass

            page.screenshot(path=str(shot_path), full_page=False)
            record_step(
                "screenshot",
                "browser_take_screenshot",
                f"บันทึกภาพหลักฐานหน้าจอจากการเล่นระบบจริง ({shot_filename})",
                "page",
                f"await page.screenshot({{ path: '{shot_filename}' }});"
            )

            browser.close()

        # AI Semantic & Flow Alignment Analysis on captured MCP session
        formatted_reqs = []
        if project_id:
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT req_code, title, description
                    FROM structured_requirements
                    WHERE project_id = %s::uuid
                    LIMIT 25
                """, (project_id,))
                for r in cursor.fetchall():
                    formatted_reqs.append({"req_code": r[0], "title": r[1], "description": (r[2] or "")[:250]})
                cursor.close()
                conn.close()
            except Exception:
                pass

        ai_analysis = None
        try:
            nav_labels = list(dict.fromkeys([
                (e.get("text") or "").strip()
                for p_s in pages_state
                for e in p_s.get("elements", [])
                if e.get("tag") in ("a", "button") and (e.get("text") or "").strip()
            ]))[:80]

            prompt = f"""
คุณคือ Playwright MCP Web Exploration Analyst
เราได้ส่ง Playwright MCP Agent เข้าไปเล่นระบบบนเว็บจริงที่ `{target_url}` และบันทึก Interactive Locators + Recorded Steps มาแล้ว

### ข้อมูลหน้าเว็บที่สำรวจพบ:
- Titles: {[p.get('title') for p in pages_state]}
- ปุ่มและเมนูที่ตรวจพบ: {json.dumps(nav_labels, ensure_ascii=False)}
- จำนวน Steps ที่ทดลองเล่นจริง: {len(recorded_actions)} ขั้นตอน
- คำสั่งการเล่นเพิ่มเติมจากผู้ใช้: {play_instructions or 'สำรวจ Flow หลักอัตโนมัติ'}
- Requirements ของโครงการ: {json.dumps(formatted_reqs[:15], ensure_ascii=False)}
- Test Cases ที่เลือก: {json.dumps((selected_test_cases or [])[:10], ensure_ascii=False)}

วิเคราะห์โครงสร้างหน้าเว็บและจับคู่กับ Business Requirement ของลูกค้า ตอบกลับเป็น JSON เท่านั้น:
{{
  "system_overview": "สรุปภาพรวมของระบบเว็บที่เข้าเล่นจริง (ภาษาไทย)",
  "identified_menus": [
    {{
      "menu_name": "ชื่อเมนู/ปุ่มที่พบ",
      "purpose": "หน้าที่การทำงานทางธุรกิจ",
      "related_req_code": "รหัส REQ หรือ TC ที่ตรงกัน (ถ้ามี)",
      "recommended_locator": "Playwright locator ที่แนะนำ"
    }}
  ],
  "flow_play_summary": "สรุปผลการจำลองเล่นระบบบนเว็บจริงและความพร้อมในการนำไปสร้าง Automate Script",
  "analysis_summary": "สรุปความสอดคล้องระหว่างหน้าเว็บจริงกับ Requirement และ Test Case ของลูกค้า"
}}
"""
            raw_ai, usage_meta = call_gemini(prompt)
            if usage_meta:
                try:
                    from db_ingestion import log_api_usage
                    log_api_usage("Agent_2_Playwright_MCP_Explorer", os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite"), usage_meta)
                except Exception:
                    pass
            ai_analysis = _clean_json_response(raw_ai)
        except Exception as ai_err:
            logger.warning(f"AI analysis fallback in MCP play: {ai_err}")

        if not ai_analysis:
            ai_analysis = {
                "system_overview": f"Playwright MCP เข้าสำรวจและเล่นระบบที่ {target_url} สำเร็จ พบ {len(pages_state)} หน้าจอ และองค์ประกอบที่ตอบสนองได้รวม {sum(len(p['elements']) for p in pages_state)} จุด",
                "identified_menus": [
                    {
                        "menu_name": el.get("text", "Control"),
                        "purpose": f"องค์ประกอบ <{el.get('tag')}> สำหรับโต้ตอบในหน้า {pages_state[0].get('title', 'Main')}",
                        "related_req_code": formatted_reqs[0]["req_code"] if formatted_reqs else "REQ-001",
                        "recommended_locator": el.get("recommended_locator", "")
                    }
                    for el in (pages_state[0].get("elements", []) if pages_state else [])[:8]
                ],
                "flow_play_summary": f"บันทึกขั้นตอนการเล่นเว็บจริง {len(recorded_actions)} ขั้นตอน พร้อมสกัด Resilient Playwright Locators (getByRole/getByLabel/getByTestId) พร้อมสร้างสคริปต์",
                "analysis_summary": "โครงสร้าง DOM และ Accessibility Tree บนหน้าเว็บจริงพร้อมสำหรับการสร้างสคริปต์ Playwright แบบ Page Object Model"
            }

        total_elements = sum(len(p["elements"]) for p in pages_state)
        output_file = f"web_state_{uuid.uuid4().hex[:12]}.json"
        output_path = resolve_web_state_file(output_file, must_exist=False)

        web_state = {
            "project_id": str(project_id or ""),
            "url": target_url,
            "title": pages_state[0]["title"] if pages_state else "Target Web App",
            "browser_engine": browser_type,
            "mcp_protocol": "Playwright MCP v1 (DOM + Accessibility Snapshot + Action Recorder)",
            "interactive_elements": pages_state[0]["elements"] if pages_state else [],
            "tables_detected": pages_state[0].get("tables", []) if pages_state else [],
            "headings_detected": pages_state[0].get("headings", []) if pages_state else [],
            "total_crawled_pages": len(pages_state),
            "total_interactive_elements_across_pages": total_elements,
            "recorded_actions": recorded_actions,
            "mcp_tool_calls": mcp_tool_calls,
            "console_errors": console_errors,
            "screenshot_filename": shot_filename,
            "screenshot_url": f"/api/attachments/{shot_filename}",
            "ai_analysis": ai_analysis,
            "pages": pages_state
        }

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(web_state, f, ensure_ascii=False, indent=2)
        _cleanup_old_web_states()

        return True, {"web_state": web_state, "file_saved": output_file}
    except Exception as e:
        logger.error(f"Playwright MCP play failed on {url}: {e}", exc_info=True)
        return False, f"ไม่สามารถเชื่อมต่อหรือเล่นหน้าเว็บ {url} ได้: {str(e)}"


# ==============================================================================
# 4. MULTI-MODE PLAYWRIGHT SCRIPT GENERATOR (TEST CASE / WEB PLAY / HYBRID)
# ==============================================================================

# ------------------------------------------------------------------------------
# Script generation helpers (no I/O, unit-tested)
# ------------------------------------------------------------------------------
AUTH_HELPER_FILE = "spectra_auth.ts"
AUTH_HELPER_VERSION = "spectra-auth v5"   # bump when build_auth_helper changes; older files are rewritten
NOT_READY_MARK = "[ยังไม่พร้อมรัน]"         # same as agent_test_data.NOT_READY_PREFIX


def _env_int(name: str, default: int) -> int:
    try:
        return max(1, int(os.environ.get(name, default)))
    except (TypeError, ValueError):
        return default


def _script_slug(name: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "_", str(name or "")).strip("_").lower()
    return (slug or "suite")[:60]


def script_file_name(menu: str, tc_ids: list) -> str:
    """Stable per set of cases (menu + first/last ID), so regenerating some cases never
    overwrites the file of other cases: 'Container List', [69E-CLIS-001..008] -> container_list_001_008.spec.ts"""
    tail = lambda i: _script_slug(str(i).rsplit("-", 1)[-1])[:12]
    ids = [i for i in tc_ids if i] or ["x"]
    span = tail(ids[0]) if len(ids) == 1 else f"{tail(ids[0])}_{tail(ids[-1])}"
    return f"{_script_slug(menu)[:50]}_{span}.spec.ts"


def _case_menu(tc: dict) -> str:
    """Menu a test case belongs to: its module, else the prefix of its ID (69E-CLIS-001 -> 69E-CLIS)."""
    module = str(tc.get("module") or "").strip()
    if module:
        return module
    tc_id = str(tc.get("tc_id") or "")
    return tc_id.rsplit("-", 1)[0] if "-" in tc_id else "General"


def group_cases_for_scripts(cases: list, batch_size: int = 8) -> list:
    """[(menu, [cases])] in first-seen menu order, each list at most batch_size long."""
    by_menu = {}
    for tc in cases:
        by_menu.setdefault(_case_menu(tc), []).append(tc)
    jobs = []
    for menu, items in by_menu.items():
        for i in range(0, len(items), max(1, batch_size)):
            jobs.append((menu, items[i:i + batch_size]))
    return jobs


SCRIPT_ARCHIVE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "playwright_archive")
SCRIPT_ARCHIVE_KEEP = 3


def archive_old_specs(project_tests_dir: str, canonical_pid: str, keep_names: set) -> dict:
    """Move every *.spec.ts in the project folder that is not in keep_names out of the
    Playwright test folder into playwright_archive/<project>/<timestamp>/ so a new
    generation replaces the previous one instead of piling up duplicate tests.
    Only the newest SCRIPT_ARCHIVE_KEEP archives per project are kept."""
    import shutil
    stale = sorted(
        name for name in os.listdir(project_tests_dir)
        if name.endswith(".spec.ts") and name not in keep_names
        and os.path.isfile(os.path.join(project_tests_dir, name))
        and not os.path.islink(os.path.join(project_tests_dir, name))
    )
    if not stale:
        return {"archived": 0, "archive_dir": ""}
    project_archive = os.path.join(SCRIPT_ARCHIVE_DIR, canonical_pid)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = os.path.join(project_archive, stamp)
    n = 2
    while os.path.exists(dest):
        dest = os.path.join(project_archive, f"{stamp}-{n}")
        n += 1
    os.makedirs(dest, exist_ok=True)
    for name in stale:
        shutil.move(os.path.join(project_tests_dir, name), os.path.join(dest, name))
    try:
        olds = sorted(d for d in os.listdir(project_archive) if os.path.isdir(os.path.join(project_archive, d)))
        for d in olds[:-SCRIPT_ARCHIVE_KEEP]:
            shutil.rmtree(os.path.join(project_archive, d), ignore_errors=True)
    except OSError:
        pass
    logger.info("Archived %d old spec file(s) of %s to %s", len(stale), canonical_pid, dest)
    return {"archived": len(stale), "archive_dir": os.path.relpath(dest, os.path.dirname(SCRIPT_ARCHIVE_DIR)).replace("\\", "/")}


def list_current_suites(project_id: str) -> list:
    """The spec files currently in the project's Playwright folder, in the same shape
    generate_accurate_playwright_scripts returns, so Phase 4 can show them after a reload."""
    from agent_5_test_runner import PLAYWRIGHT_TESTS_DIR
    canonical_pid = str(uuid.UUID(str(project_id).strip()))
    base = os.path.realpath(PLAYWRIGHT_TESTS_DIR)
    pdir = os.path.realpath(os.path.join(base, canonical_pid))
    if os.path.commonpath([base, pdir]) != base or pdir == base or not os.path.isdir(pdir):
        return []
    suites = []
    for name in sorted(os.listdir(pdir)):
        path = os.path.join(pdir, name)
        if not name.endswith(".spec.ts") or not os.path.isfile(path) or os.path.islink(path):
            continue
        try:
            with open(path, encoding="utf-8") as fh:
                code = fh.read()
        except OSError:
            continue
        ids = [t["tc_id"] for t in tests_in_code(code) if t["tc_id"]]
        m = re.search(r"test\.describe\(\s*(['\"`])(.+?)\1", code)
        menu = m.group(2) if m else name.replace(".spec.ts", "")
        suites.append({
            "menu_name": menu,
            "file_name": name,
            "saved_path": f"{canonical_pid}/{name}",
            "code": code,
            "covered_test_cases": ids,
            "test_count": len(ids),
            "fixme_count": len(re.findall(r"\btest\.fixme\s*\(", code)),
            "modified_at": datetime.fromtimestamp(os.path.getmtime(path), tz=timezone.utc).isoformat(),
            "business_flow_summary": f"{len(ids)} test จาก Test Case เมนู {menu}",
        })
    return suites


def tests_written(code: str, tc_ids: list) -> set:
    """Test case IDs that have a test(...) block whose title starts with that ID."""
    found = set()
    for tc_id in tc_ids:
        pat = r"""\btest(?:\.fixme|\.skip|\.only)?\s*\(\s*['"`]\s*""" + re.escape(str(tc_id)) + r"""(?![\w-])"""
        if re.search(pat, code or ""):
            found.add(tc_id)
    return found


def extract_typescript_code(text: str) -> str:
    """The TypeScript block of a model answer (fenced or bare)."""
    text = text or ""
    m = re.search(r"```(?:typescript|ts|javascript|js)?\s*\n(.*?)```", text, re.S)
    code = (m.group(1) if m else text).strip()
    if "@playwright/test" not in code:
        raise ValueError("Model answer has no Playwright test code")
    return code + "\n"


def build_auth_helper(target_url: str) -> str:
    """Shared login used by every generated spec. Credentials come from the runner's environment,
    never from the code: SPECTRA_TEST_BASE_URL, SPECTRA_TEST_USERNAME, SPECTRA_TEST_PASSWORD."""
    safe_url = str(target_url or "").replace("\\", "").replace("'", "")
    return f"""import {{ test, expect, Page }} from '@playwright/test';

// Generated by Spectra QA ({AUTH_HELPER_VERSION}). Set these in the backend .env (test account only):
//   SPECTRA_TEST_BASE_URL, SPECTRA_TEST_USERNAME, SPECTRA_TEST_PASSWORD
export const BASE_URL = process.env.SPECTRA_TEST_BASE_URL || '{safe_url}';

// Test Data lives in test-data.json next to this file (written by Spectra QA from Phase 3),
// so changing data never needs a new script: td('69E-CLIS-016', 'Vessel') -> 'EVER GIVEN'.
let testData: any;
function loadTestData(): any {{
  if (!testData) {{
    try {{
      const fs = require('fs');
      const path = require('path');
      testData = JSON.parse(fs.readFileSync(path.join(__dirname, 'test-data.json'), 'utf-8'));
    }} catch {{
      testData = {{ cases: {{}}, not_ready: {{}} }};
    }}
  }}
  return testData;
}}
const normKey = (s: string) => String(s).toLowerCase().replace(/[^a-z0-9\\u0e00-\\u0e7f]/g, '');

export function td(tcId: string, key: string): string {{
  const row = (loadTestData().cases || {{}})[tcId] || {{}};
  if (Object.prototype.hasOwnProperty.call(row, key)) return String(row[key]);
  const found = Object.keys(row).find(k => normKey(k) === normKey(key));
  if (found !== undefined) return String(row[found]);
  throw new Error(`ไม่มี Test Data "${{key}}" ของ ${{tcId}} ใน test-data.json — เพิ่มใน Phase 3 (key: value) แล้วรันใหม่`);
}}

// A file to upload, from the test-files folder next to this file.
export function tdFile(tcId: string, key: string): string {{
  const path = require('path');
  return path.join(__dirname, 'test-files', path.basename(td(tcId, key)));
}}

// With SPECTRA_ONLY_READY=1 (the app's "run only ready cases"), a case whose Test Data is not
// ready yet is skipped with the reason instead of failing on made-up data.
function skipIfNotReady() {{
  if (process.env.SPECTRA_ONLY_READY !== '1') return;
  let title = '';
  try {{ title = test.info().title; }} catch {{ return; }}
  const m = /^\\s*([A-Za-z0-9][A-Za-z0-9._-]*?-\\d+[A-Za-z]?)\\s*:/.exec(title);
  const reason = m ? (loadTestData().not_ready || {{}})[m[1]] : '';
  test.skip(!!reason, `{NOT_READY_MARK} ${{reason}}`);
}}

// Live view for the Spectra QA run modal: only when the app sets SPECTRA_LIVE_DIR, the page's
// screen is streamed (Chrome DevTools screencast) to <SPECTRA_LIVE_DIR>/frame.jpg. No effect otherwise.
const liveStarted = new WeakSet<Page>();
export async function startLiveView(page: Page) {{
  const dir = process.env.SPECTRA_LIVE_DIR;
  if (!dir || liveStarted.has(page)) return;
  liveStarted.add(page);
  try {{
    const fs = require('fs');
    const path = require('path');
    const target = path.join(dir, 'frame.jpg');
    const cdp = await page.context().newCDPSession(page);
    cdp.on('Page.screencastFrame', (f: any) => {{
      try {{
        const tmp = target + '.' + process.pid + '.tmp';
        fs.writeFileSync(tmp, Buffer.from(f.data, 'base64'));
        try {{ fs.renameSync(tmp, target); }} catch {{ fs.copyFileSync(tmp, target); fs.rmSync(tmp, {{ force: true }}); }}
      }} catch {{ /* a dropped frame is fine */ }}
      cdp.send('Page.screencastFrameAck', {{ sessionId: f.sessionId }}).catch(() => {{}});
    }});
    await cdp.send('Page.startScreencast', {{ format: 'jpeg', quality: 60, maxWidth: 1280, maxHeight: 800 }});
  }} catch {{ /* live view is optional (non-Chromium browsers) */ }}
}}

// Delete guard: a test never deletes data it did not create. Every request that deletes
// (HTTP DELETE, or a POST/PUT/PATCH to a .../delete, /remove, /destroy, /purge address, or with
// "action": "delete" in its body) is checked:
//   - it names a record this test created (an id from a response to the test's own create/save
//     request, or a value passed to ownRecord()) -> sent to the system for real;
//   - otherwise it never reaches the system. SPECTRA_DELETE_MODE=simulate (default) answers it with
//     success so the screen goes on as after a delete; block makes it fail; allow turns the guard off.
// Each stopped request is written in the test's notes ("delete-guard").
const DELETE_PATH_RE = /(?:(?:^|[\\/_.\\-?=&])(?:delete|remove|destroy|purge|erase|trash|DELETE|REMOVE)|[a-z0-9](?:Delete|Remove|Destroy|Purge|Erase|Trash))(?=[\\/_.\\-?=&A-Z0-9]|$)/;
const DELETE_BODY_RE = /["']?(?:action|operation|op|mode|method)["']?\\s*[:=]\\s*["']?(?:delete|remove|destroy)\\b/i;
const ID_KEY_RE = /(^id$|_id$|Id$|ID$|^uuid$|^key$|^code$|No$|_no$|Number$)/;
const ownValues = new WeakMap<Page, Set<string>>();
const guarded = new WeakSet<Page>();

export function isDeleteRequest(method: string, url: string, body: string | null): boolean {{
  const m = String(method || '').toUpperCase();
  if (m === 'DELETE') return true;
  if (m === 'GET' || m === 'HEAD' || m === 'OPTIONS') return false;
  let path = url;
  try {{ const u = new URL(url); path = u.pathname + u.search; }} catch {{ /* keep url */ }}
  return DELETE_PATH_RE.test(path) || DELETE_BODY_RE.test(String(body || '').slice(0, 4000));
}}

function owned(page: Page): Set<string> {{
  let set = ownValues.get(page);
  if (!set) {{ set = new Set(); ownValues.set(page, set); }}
  return set;
}}

// Mark a value (the unique name or number of a record this test created) as safe to delete.
export function ownRecord(page: Page, value: string): string {{
  const v = String(value ?? '').trim();
  if (v.length >= 3) owned(page).add(v);
  return value;
}}

function harvestIds(obj: any, out: Set<string>, depth = 0) {{
  if (!obj || depth > 4 || out.size > 200) return;
  if (Array.isArray(obj)) {{ for (const x of obj.slice(0, 20)) harvestIds(x, out, depth + 1); return; }}
  if (typeof obj !== 'object') return;
  for (const [k, v] of Object.entries(obj)) {{
    if ((typeof v === 'string' || typeof v === 'number') && ID_KEY_RE.test(k) && String(v).length >= 3) out.add(String(v));
    else if (v && typeof v === 'object') harvestIds(v, out, depth + 1);
  }}
}}

function note(text: string) {{
  try {{ test.info().annotations.push({{ type: 'delete-guard', description: text }}); }} catch {{ /* outside a test */ }}
}}

export async function guardDeletes(page: Page) {{
  const mode = String(process.env.SPECTRA_DELETE_MODE || 'simulate').toLowerCase();
  if (mode === 'allow' || guarded.has(page)) return;
  guarded.add(page);
  await page.route('**/*', async (route) => {{
    const req = route.request();
    const body = req.postData();
    if (!isDeleteRequest(req.method(), req.url(), body)) {{
      if (!['POST', 'PUT', 'PATCH'].includes(req.method())) return route.fallback();
      // a create / save: remember the ids the system returns, before the page sees the answer
      // (the page may delete the new record straight away)
      let res;
      try {{ res = await route.fetch(); }} catch {{ return route.fallback(); }}
      try {{
        if (/json/i.test(res.headers()['content-type'] || '')) harvestIds(await res.json(), owned(page));
      }} catch {{ /* not JSON */ }}
      return route.fulfill({{ response: res }});
    }}
    const hay = decodeURIComponent(req.url()) + ' ' + String(body || '');
    const mine = [...owned(page)].find(v => hay.includes(v));
    let where = req.url();
    try {{ where = new URL(req.url()).pathname; }} catch {{ /* keep url */ }}
    if (mine) {{
      note(`ลบจริง: ${{req.method()}} ${{where}} (รายการที่ test นี้สร้างเอง: ${{mine}})`);
      return route.fallback();
    }}
    if (mode === 'block') {{
      note(`กันการลบ: ${{req.method()}} ${{where}} — ไม่ได้ส่งไปที่ระบบ (รายการนี้ test ไม่ได้สร้างเอง)`);
      return route.abort('blockedbyclient');
    }}
    note(`จำลองการลบ: ${{req.method()}} ${{where}} — ไม่ได้ส่งไปที่ระบบ ตอบว่าสำเร็จแทน ข้อมูลจริงไม่ถูกลบ`);
    return route.fulfill({{ status: 200, contentType: 'application/json',
      body: JSON.stringify({{ success: true, status: 'success', code: 200, message: 'Deleted', data: null }}) }});
  }});
}}

export async function openApp(page: Page) {{
  skipIfNotReady();
  await guardDeletes(page);
  await startLiveView(page);
  await page.goto(BASE_URL, {{ waitUntil: 'domcontentloaded' }});
}}

export async function login(page: Page) {{
  skipIfNotReady();
  const user = process.env.SPECTRA_TEST_USERNAME;
  const pass = process.env.SPECTRA_TEST_PASSWORD;
  test.skip(!user || !pass, 'ยังไม่มีบัญชีทดสอบ: ใส่ Username / Password ของเว็บที่จะทดสอบใน Phase 3 ของ Spectra QA หรือตั้ง SPECTRA_TEST_USERNAME และ SPECTRA_TEST_PASSWORD ใน .env ของ backend');
  await openApp(page);
  const passField = page.locator('input[type="password"]').first();
  const onLoginPage = await passField.waitFor({{ state: 'visible', timeout: 8000 }}).then(() => true).catch(() => false);
  if (!onLoginPage) return; // already signed in
  const userField = page.locator('input[type="email"], input[type="text"], input[name*="user" i], input[id*="user" i]').first();
  await userField.fill(user!);
  await passField.fill(pass!);
  const submit = page.locator('button[type="submit"], input[type="submit"]').first();
  if (await submit.count()) {{
    await submit.click();
  }} else {{
    await passField.press('Enter');
  }}
  await expect(passField).toBeHidden({{ timeout: 20000 }});
}}
"""


def ensure_live_auth_helper(project_tests_dir: str) -> None:
    """An older spectra_auth.ts (without the live view, td() or the readiness check) is rewritten
    with the same default URL. Specs are not touched."""
    path = os.path.join(project_tests_dir, AUTH_HELPER_FILE)
    try:
        with open(path, encoding="utf-8") as fh:
            current = fh.read()
    except OSError:
        current = ""
    if AUTH_HELPER_VERSION in current:
        return
    m = re.search(r"SPECTRA_TEST_BASE_URL \|\| '([^']*)'", current)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(build_auth_helper(m.group(1) if m else ""))


def build_script_batch_prompt(menu: str, cases: list, target_url: str, web_context: str = "") -> str:
    from agent_test_data import parse_test_data
    compact = []
    for tc in cases:
        row = {k: tc.get(k) for k in ("tc_id", "req_code", "title", "type", "test_steps", "test_data",
                                      "expected_result", "business_rule") if tc.get(k)}
        keys = parse_test_data(tc.get("test_data"))
        if keys:
            row["test_data_keys"] = keys
        compact.append(row)
    ids = ", ".join(str(tc.get("tc_id")) for tc in cases)
    return f"""You are a senior Playwright (TypeScript) automation engineer.
Write ONE Playwright spec file for the menu "{menu}" of a web system at {target_url}.

# Test cases to automate ({len(cases)}): {ids}
{json.dumps(compact, ensure_ascii=False, indent=1)}

{web_context}

# Rules (mandatory)
1. Start with:
   import {{ test, expect }} from '@playwright/test';
   import {{ login, openApp, BASE_URL, td, tdFile, ownRecord }} from './spectra_auth';
2. Write exactly one test per test case above, none skipped, titled exactly '<Test Case ID>: <title>'.
3. Inside test.describe('{menu}', ...) use test.beforeEach(async ({{ page }}) => {{ await login(page); }}).
   Test cases about the login screen itself go in a separate test.describe that calls openApp(page) instead.
4. Never call page.goto with a path you made up. Reach screens the way the steps say: click the menu path
   with the exact labels from the steps (page.getByRole('link' | 'menuitem' | 'button' | 'tab', {{ name: '...' }})
   or page.getByText('...', {{ exact: true }})).
5. Locators: use a recorded locator when its label matches; otherwise getByRole / getByLabel / getByPlaceholder /
   getByText with the exact field, button, column and message text written in the steps and expected result.
   Never invent CSS classes, ids or name attributes.
6. Test Data: read every value listed in a case's test_data_keys with td('<Test Case ID>', '<key>') using the key
   exactly as listed, e.g. await page.getByLabel('Vessel').fill(td('69E-CLIS-016', 'Vessel')), and in assertions
   too. For a file to upload use setInputFiles(tdFile('<Test Case ID>', '<key>')). Never write those values as
   literals: the team changes Test Data without regenerating the script. Other fixed texts may be literals.
   Assert the Expected Result with expect(...): exact messages, statuses, column headers, enabled/disabled
   buttons, values.
7. If a step cannot run in a browser (it needs a reply from an external system or a time window), still write the
   test, call test.fixme(true, '<reason in Thai>') as its first line, and keep the steps that can be written.
   Do NOT use test.fixme because data must already exist in the system: read it with td(); the app skips the
   test by itself until its Test Data is confirmed.
8. A comment above each test: // @tc_id ... @req_code ...
9. No other imports, no fs / child_process / process control, no eval.
10. Re-runnable, always: a good automated test passes or fails the same way on every run, run alone or with the
   rest, in any order, on any day. So each test:
   - creates the records it changes (e.g. its own Draft) instead of editing a shared record; where the system
     needs a unique value, append a run suffix to the Test Data value: `${{td('<Test Case ID>', '<key>')}}-${{Date.now()}}`;
   - never depends on another test, on data a previous run left behind, or on the order of rows; find its own row
     by the unique value it created (search, filter or page through the list), never by position such as nth(0);
   - never relies on today's date or the current time being a certain value: compute dates relative to now;
   - waits with web-first assertions (await expect(locator).toBeVisible() / toHaveText()), never page.waitForTimeout;
   - removes or cancels only the records it created itself, never other users' records.
11. A failure must show whether the system or the script is wrong: give every expect a message naming the
   expected system behaviour (expect(x, 'ระบบต้องแสดงข้อความ ...')), and assert what the system shows rather than
   what the script did. Never loosen an assertion, add a catch or make it optional to make a test pass: a system
   that behaves differently from the Expected Result must fail the test, because it is a defect to report.
12. Deleting (the system under test holds real data): a test must never delete a record it did not create.
   - A test that checks a delete works: first create its own record with a unique value
     (const name = ownRecord(page, `${{td('<Test Case ID>', '<key>')}}-${{Date.now()}}`)), find that row by the
     unique value, delete it, then assert it is gone. ownRecord() tells the delete guard this record may really
     be deleted.
   - A test that checks only the Delete button, its permission, the confirmation dialog or its message: open the
     dialog, assert it, then click the dialog's Cancel / ยกเลิก / No button and assert the row is still there.
   - A test whose record cannot be created by the test (a status set by another system, e.g. Partial Accept):
     select the row from Test Data, confirm the delete and assert what the screen shows. The delete guard in
     login() stops the request before it reaches the system and answers it with success, so the test checks
     the screen only; write a comment: // ลบจำลอง: ตรวจเฉพาะหน้าจอ ข้อมูลจริงไม่ถูกลบ
   - Never call the system's delete API directly (page.request / fetch) and never remove page routes.

Return only the complete file in one ```typescript code block.
"""


def generate_accurate_playwright_scripts(
    project_id: str,
    mode: str = "hybrid",
    selected_test_cases: list = None,
    selected_req_codes: list = None,
    web_state_file: str = None,
    recorded_actions: list = None,
    gap_analysis_data: dict = None,
    target_url: str = "",
    on_progress=None,
    replace_existing: bool = True,
):
    """
    Writes Playwright TypeScript specs for EVERY selected test case: cases are grouped by menu,
    sent to the model in batches (one spec file per batch), and a case the model skipped gets one
    retry. Cases still missing are returned in "not_generated", never dropped silently.
    Every spec logs in through a shared spectra_auth.ts helper that reads the test account from
    the runner's environment. In web_play / hybrid mode the recorded page locators are included.
    gap_analysis_data is accepted for API compatibility and not used.
    on_progress(done_batches, total_batches, menu) is called after each model call.
    replace_existing=True (a normal Generate): after the new files are written, every other
    .spec.ts of the project is moved to playwright_archive/, so the folder holds only the
    latest set. False ("generate only the missing cases"): existing files are kept.
    """
    try:
        # 1. Validate project_id UUID (defense-in-depth) and load Structured Requirements
        try:
            canonical_pid = str(uuid.UUID(str(project_id).strip()))
        except Exception:
            return False, "Invalid project_id format (UUID required)"

        conn = None
        cursor = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            # Also fetch project default_base_url if target_url not provided
            if not target_url:
                try:
                    cursor.execute("SELECT default_base_url FROM projects WHERE project_id = %s::uuid", (canonical_pid,))
                    pr = cursor.fetchone()
                    if pr and pr[0]:
                        target_url = pr[0].strip()
                except Exception:
                    pass
        finally:
            if cursor:
                try:
                    cursor.close()
                except Exception:
                    pass
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass
        if not target_url:
            target_url = "http://localhost:5173"

        # 2. Cases the user picked are used as they are. Without a pick, take the cases marked
        #    selected, narrowed to the strategy's requirement codes when given (any code in Req No.).
        if not selected_test_cases:
            ok_tc, tc_res = get_or_extract_project_test_cases(project_id, force_refresh=False)
            if ok_tc and isinstance(tc_res, dict):
                selected_test_cases = [tc for tc in tc_res.get("test_cases", []) if tc.get("selected", True)]
            if selected_req_codes and selected_test_cases:
                wanted = {str(c).strip() for c in selected_req_codes}
                filtered_tc = [tc for tc in selected_test_cases
                               if wanted & {c.strip() for c in str(tc.get("req_code") or "").split(",")}]
                if filtered_tc:
                    selected_test_cases = filtered_tc

        # 3. Load Web State & Recorded Actions strictly from confined WEB_STATES_DIR
        web_state = {}
        resolved_ws = resolve_web_state_file(web_state_file, must_exist=True)
        if resolved_ws is not None:
            with open(resolved_ws, "r", encoding="utf-8") as f:
                web_state = json.load(f)
            ws_pid = str(web_state.get("project_id") or "").strip()
            if ws_pid and ws_pid.lower() != canonical_pid.lower():
                return False, "web_state_file does not belong to the requested project"
            if not recorded_actions:
                recorded_actions = web_state.get("recorded_actions", [])
            if web_state.get("url"):
                target_url = web_state.get("url")

        # 4. Write one .spec.ts per menu batch, covering every selected test case
        from agent_5_test_runner import PLAYWRIGHT_TESTS_DIR, _validate_playwright_test_code
        os.makedirs(PLAYWRIGHT_TESTS_DIR, exist_ok=True)
        base_tests_dir = os.path.realpath(PLAYWRIGHT_TESTS_DIR)
        project_tests_dir = os.path.realpath(os.path.join(base_tests_dir, canonical_pid))
        if os.path.commonpath([base_tests_dir, project_tests_dir]) != base_tests_dir or project_tests_dir == base_tests_dir:
            return False, "Invalid project test directory"
        os.makedirs(project_tests_dir, exist_ok=True)

        cases = [tc for tc in (selected_test_cases or []) if isinstance(tc, dict) and str(tc.get("tc_id") or "").strip()]
        if not cases:
            return False, "ยังไม่มี Test Case ที่เลือก กรุณาเลือก Test Case ใน Phase 3 ก่อนสร้างสคริปต์"
        max_cases = _env_int("AUTOMATION_SCRIPT_MAX_CASES", 500)
        not_generated = [{"tc_id": tc["tc_id"], "reason": f"เกินจำนวนสูงสุดต่อรอบ ({max_cases} ข้อ)"} for tc in cases[max_cases:]]
        cases = cases[:max_cases]

        with open(os.path.join(project_tests_dir, AUTH_HELPER_FILE), "w", encoding="utf-8") as f:
            f.write(build_auth_helper(target_url))
        try:
            from agent_test_data import write_test_data_file
            write_test_data_file(canonical_pid)
        except Exception as td_err:
            logger.warning(f"Could not write test-data.json: {td_err}")

        has_web_locators = bool(recorded_actions or web_state.get("interactive_elements"))
        web_context = ""
        if has_web_locators:
            web_context = (
                "# Locators recorded on the real page (prefer these when a label matches)\n"
                + json.dumps((recorded_actions or [])[:25], ensure_ascii=False)
                + "\n" + json.dumps((web_state.get("interactive_elements") or [])[:45], ensure_ascii=False)
            )

        def run_batch(job):
            menu, batch = job
            try:
                text, usage = call_gemini(build_script_batch_prompt(menu, batch, target_url, web_context),
                                          max_output_tokens=65536)
                if usage:
                    try:
                        from db_ingestion import log_api_usage
                        log_api_usage("Agent_4_Test_Generator", os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite"), usage)
                    except Exception:
                        pass
                code = extract_typescript_code(text)
                _validate_playwright_test_code(code)
                return menu, batch, code, None
            except Exception as gen_err:
                logger.warning(f"Script batch '{menu}' failed: {gen_err}")
                return menu, batch, "", str(gen_err)[:200]

        from concurrent.futures import ThreadPoolExecutor
        batch_size = _env_int("AUTOMATION_SCRIPT_BATCH_SIZE", 8)
        workers = _env_int("AUTOMATION_SCRIPT_WORKERS", 4)
        written = []   # (menu, code, tc_ids written)
        progress = {"done": 0, "total": 0}

        def run_round(jobs):
            missing = []
            progress["total"] += len(jobs)
            with ThreadPoolExecutor(max_workers=workers) as pool:
                for menu, batch, code, err in pool.map(run_batch, jobs):
                    progress["done"] += 1
                    if on_progress:
                        try:
                            on_progress(progress["done"], progress["total"], menu)
                        except Exception:
                            pass
                    ids = [tc["tc_id"] for tc in batch]
                    got = tests_written(code, ids) if code else set()
                    if got:
                        written.append((menu, code, [i for i in ids if i in got]))
                    missing += [(menu, tc, err) for tc in batch if tc["tc_id"] not in got]
            return missing

        missing = run_round(group_cases_for_scripts(cases, batch_size))
        if missing:   # one retry for cases the model skipped or whose batch failed
            retry_cases = [tc for _, tc, _ in missing]
            last_err = {tc["tc_id"]: err for _, tc, err in missing}
            missing = run_round(group_cases_for_scripts(retry_cases, batch_size))
            not_generated += [{"tc_id": tc["tc_id"],
                               "reason": "AI ไม่ได้เขียน test ของข้อนี้" + (f" ({err or last_err.get(tc['tc_id'])})" if (err or last_err.get(tc["tc_id"])) else "")}
                              for _, tc, err in missing]

        saved_suites = []
        used_names = set()
        for menu, code, ids in written:
            fname = script_file_name(menu, ids)
            n = 2
            while fname in used_names:
                fname = script_file_name(menu, ids).replace(".spec.ts", f"_{n}.spec.ts")
                n += 1
            used_names.add(fname)
            file_path = os.path.realpath(os.path.join(project_tests_dir, fname))
            if os.path.commonpath([project_tests_dir, file_path]) != project_tests_dir:
                continue
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(code)
            saved_suites.append({
                "menu_name": menu,
                "file_name": fname,
                "saved_path": f"{canonical_pid}/{fname}",
                "code": code,
                "covered_test_cases": ids,
                "test_count": len(ids),
                "fixme_count": len(re.findall(r"\btest\.fixme\s*\(", code)),
                "locator_source": "recorded" if has_web_locators else "test_case_text",
                "business_flow_summary": f"{len(ids)} test จาก Test Case เมนู {menu}",
            })

        total = len(cases) + len([x for x in not_generated if "เกินจำนวน" in x["reason"]])
        done = sum(s["test_count"] for s in saved_suites)
        if not saved_suites:
            return False, "AI สร้างสคริปต์ไม่สำเร็จเลย: " + (not_generated[0]["reason"] if not_generated else "ไม่ทราบสาเหตุ")
        replaced = {"archived": 0, "archive_dir": ""}
        if replace_existing:
            try:
                replaced = archive_old_specs(project_tests_dir, canonical_pid, used_names)
            except Exception as arch_err:
                logger.warning(f"Could not archive old spec files: {arch_err}")
        return True, {
            "suites": saved_suites,
            "generation_mode": mode,
            "target_url": target_url,
            "project_id": project_id,
            "auth_helper": AUTH_HELPER_FILE,
            "total_selected": total,
            "total_generated": done,
            "not_generated": not_generated,
            "locator_source": "recorded" if has_web_locators else "test_case_text",
            "replaced_files": replaced["archived"],
            "archive_dir": replaced["archive_dir"],
            "message": f"สร้าง test {done}/{total} ข้อ ใน {len(saved_suites)} ไฟล์"
                       + (f" (แทนที่ชุดเดิม {replaced['archived']} ไฟล์)" if replaced["archived"] else "")
        }
    except Exception as e:
        logger.error(f"Error in generate_accurate_playwright_scripts: {e}", exc_info=True)
        return False, str(e)


# ==============================================================================
# 5. BUSINESS & FLOW ACCURACY EVALUATION ENGINE
# ==============================================================================

_CODE_TEST_RE = re.compile(r"""\btest(?:\.(fixme|skip|only))?\s*\(\s*(['"`])(.+?)\2""")
_SEMANTIC_LOCATOR_RE = re.compile(r"\.getBy(?:Role|Label|Text|Placeholder|TestId|Title|AltText)\s*\(")
_CSS_LOCATOR_RE = re.compile(r"\.(?:locator|\$\$?)\s*\(")
_TC_PREFIX_RE = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*?-\d+[A-Za-z]?)\s*:")

RUN_STATUS_LABELS = {
    "passed": "ผ่าน", "failed": "ล้มเหลว", "skipped": "ถูกข้าม", "fixme": "fixme (ไม่ได้รัน)",
    "flaky": "ผ่านหลังรันซ้ำ", "not_run": "ยังไม่ได้รัน", "unknown": "ไม่ทราบผล",
    "not_ready": "ยังไม่มี Test Data จริง",
}


def tests_in_code(code: str) -> list:
    """[{tc_id, title, kind}] for every test(...) / test.fixme(...) / test.skip(...) in a spec."""
    out = []
    for kind, _q, title in _CODE_TEST_RE.findall(code or ""):
        m = _TC_PREFIX_RE.match(title)
        out.append({"tc_id": m.group(1) if m else "", "title": title, "kind": kind or "test"})
    return out


def locator_stats(code: str) -> dict:
    """Share of getBy* (role/label/text...) locators versus raw CSS/XPath locator() calls, read from the code."""
    semantic = len(_SEMANTIC_LOCATOR_RE.findall(code or ""))
    css = len(_CSS_LOCATOR_RE.findall(code or ""))
    total = semantic + css
    return {"semantic": semantic, "css": css, "score": round(semantic / total * 100) if total else None}


def _review_assertions_with_ai(file_name: str, code: str, cases: list):
    """Ask the model, per test, whether its expect(...) checks the case's expected result.
    Returns (rows_by_tc_id, recommendations) or (None, []) when the model is unavailable.
    The model gives yes/no per test only: every score is computed here, not by the model."""
    if not cases:
        return None, []
    brief = [{"tc_id": c["tc_id"], "title": c.get("title", ""), "expected_result": c.get("expected_result", "")[:400]}
             for c in cases[:40]]
    prompt = f"""คุณคือผู้ตรวจสคริปต์ Playwright อ่านโค้ด `{file_name}` แล้วตอบทีละ test ว่าคำสั่ง expect(...) ของ test นั้น
ตรวจผลลัพธ์ที่คาดหวัง (expected_result) ของ Test Case จริงหรือไม่

กติกา:
- ตอบตามโค้ดที่เห็นเท่านั้น คุณไม่รู้ว่า Locator มีอยู่จริงบนหน้าเว็บหรือไม่ ห้ามเดา
- matches_expected = true เฉพาะเมื่อ expect ตรวจสิ่งที่ expected_result ระบุไว้โดยตรง
- test ที่เป็น test.fixme / test.skip หรือไม่มี expect ให้ matches_expected = false
- ไม่ต้องให้คะแนนเป็นเปอร์เซ็นต์

### โค้ด
```typescript
{(code or '')[:12000]}
```

### Test Case ในไฟล์นี้
{json.dumps(brief, ensure_ascii=False, indent=1)}

ตอบเป็น JSON เท่านั้น:
{{"tests": [{{"tc_id": "<รหัส>", "assertion": "<expect หลักที่ใช้ตรวจ หรือ ว่าง>", "matches_expected": <true|false>, "note": "<เหตุผลสั้นๆ>"}}],
 "recommendations": ["<ข้อแนะนำที่ทำได้จริง>"]}}"""
    try:
        raw_resp, usage_meta = call_gemini(prompt)
        if usage_meta:
            try:
                from db_ingestion import log_api_usage
                log_api_usage("Agent_Playwright_Business_Evaluator", os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite"), usage_meta)
            except Exception:
                pass
        data = _clean_json_response(raw_resp)
    except Exception as ev_err:
        logger.warning(f"Assertion review by AI skipped: {ev_err}")
        return None, []
    if not isinstance(data, dict) or not isinstance(data.get("tests"), list):
        return None, []
    rows = {}
    for t in data["tests"]:
        if isinstance(t, dict) and t.get("tc_id"):
            rows[str(t["tc_id"]).strip()] = {
                "assertion": str(t.get("assertion") or "")[:300],
                "matches_expected": t.get("matches_expected") is True,
                "note": str(t.get("note") or "")[:300],
            }
    recs = [str(r)[:300] for r in (data.get("recommendations") or []) if r][:6]
    return rows, recs


def evaluate_automation_business_and_flow_accuracy(
    project_id: str,
    file_name: str,
    code: str,
    test_output: str = "",
    run_passed: bool = None,
    selected_test_cases: list = None,
    recorded_actions: list = None,
    run_results: list = None,
    review_with_ai: bool = True,
):
    """
    Accuracy report for one spec file, built from facts:
    - overall_accuracy_score: tests that passed on the real system / all tests in the file
      (None when nothing ran, e.g. every test was skipped).
    - coverage_score: tests that actually ran (passed or failed) / all tests in the file.
    - locator_resilience_score: getBy* locators versus raw CSS locators, read from the code.
    - business_compliance_score: tests whose expect(...) checks the case's expected result,
      judged by AI from the code (None without AI). Not a run result.
    run_results are the per-test rows from agent_5_test_runner.run_playwright_test_detailed.
    test_output / run_passed / recorded_actions are kept for API compatibility.
    """
    try:
        from agent_5_test_runner import summarize_run_results, run_verdict

        code_tests = tests_in_code(code)

        # Test Cases of this file only, looked up by the IDs in the test titles.
        ids = [t["tc_id"] for t in code_tests if t["tc_id"]]
        case_by_id = {}
        for tc in selected_test_cases or []:
            if isinstance(tc, dict) and tc.get("tc_id") in ids:
                case_by_id[tc["tc_id"]] = tc
        if len(case_by_id) < len(set(ids)):
            ok_tc, tc_res = get_or_extract_project_test_cases(project_id, force_refresh=False)
            if ok_tc and isinstance(tc_res, dict):
                for tc in tc_res.get("test_cases", []):
                    if tc.get("tc_id") in ids and tc["tc_id"] not in case_by_id:
                        case_by_id[tc["tc_id"]] = tc

        # Real run results per test.
        has_run = run_results is not None
        results = [r for r in (run_results or []) if isinstance(r, dict)]
        result_by_id = {r.get("tc_id"): r for r in results if r.get("tc_id")}
        result_by_title = {r.get("title"): r for r in results}
        counts = summarize_run_results(results, test_output if has_run else "")
        total = len(code_tests) or counts["total"]
        verdict = run_verdict(counts, run_passed is not False) if has_run else "not_run"

        # Assertion review by AI (code only).
        review_rows, recommendations = (None, [])
        if review_with_ai and case_by_id:
            review_rows, recommendations = _review_assertions_with_ai(
                file_name, code, [case_by_id[i] for i in dict.fromkeys(ids) if i in case_by_id])

        matrix = []
        for t in code_tests:
            case = case_by_id.get(t["tc_id"], {})
            res = result_by_id.get(t["tc_id"]) or result_by_title.get(t["title"])
            if res:
                status = res.get("status", "unknown")
            elif not has_run:
                status = "fixme" if t["kind"] in ("fixme", "skip") else "not_run"
            else:
                status = "unknown"
            review = (review_rows or {}).get(t["tc_id"]) if review_rows is not None else None
            matrix.append({
                "tc_id": t["tc_id"] or "-",
                "req_code": case.get("req_code", ""),
                "scenario_title": case.get("title") or t["title"],
                "business_expectation": case.get("expected_result") or case.get("business_rule") or "",
                "script_assertion": (review or {}).get("assertion", ""),
                "execution_status": status,
                "execution_label": RUN_STATUS_LABELS.get(status, status),
                "execution_reason": (res or {}).get("reason", ""),
                "business_matched": (review or {}).get("matches_expected") if review else None,
                "flow_matched": status in ("passed", "flaky"),
                "accuracy_percent": 100 if status in ("passed", "flaky") else (0 if status == "failed" else None),
                "remark": (review or {}).get("note", ""),
            })

        passed = counts["passed"] + counts["flaky"]
        executed = counts["executed"]
        overall = round(passed / total * 100) if (total and executed) else None
        coverage = round(executed / total * 100) if total else 0
        reviewed = [m for m in matrix if m["business_matched"] is not None]
        business = round(sum(1 for m in reviewed if m["business_matched"]) / len(reviewed) * 100) if reviewed else None
        loc = locator_stats(code)

        verdict_map = {
            "passed": ("VERIFIED", f"ผ่านจริงบนระบบทุก test ({passed}/{total})"),
            "partial": ("PARTIAL", f"ผ่านจริง {passed} จาก {total} test — อีก {total - executed} test ไม่ได้รัน"),
            "failed": ("FAILED", f"มี test ล้มเหลว {counts['failed']} จาก {total} test"),
            "not_run": ("NOT_RUN", "ยังไม่ได้ตรวจกับระบบจริง — ไม่มี test ไหนได้รัน" if has_run else "ยังไม่ได้รันสคริปต์นี้"),
            "error": ("ERROR", "รันสคริปต์ไม่สำเร็จ — ดู Console Output"),
        }
        verdict_status, verdict_label = verdict_map.get(verdict, verdict_map["error"])

        if not has_run:
            summary = f"ยังไม่มีผลรันของ `{file_name}` คะแนนผ่านจริงจะคำนวณหลังกดรัน"
        else:
            summary = (f"`{file_name}` มี {total} test: ผ่าน {passed}, ล้มเหลว {counts['failed']}, "
                       f"ถูกข้าม {counts['skipped']}, fixme {counts['fixme']}"
                       + (f", ยังไม่มี Test Data จริง {counts.get('not_ready', 0)}" if counts.get("not_ready") else ""))
            if counts["skipped"] and not executed:
                reasons = {r.get("reason") for r in results if r.get("status") == "skipped" and r.get("reason")}
                if reasons:
                    summary += f" — สาเหตุที่ข้าม: {next(iter(reasons))}"
        if business is None and review_with_ai:
            summary += " · ยังไม่ได้ตรวจ Assertion ด้วย AI"

        if not recommendations:
            if has_run and counts["skipped"] and not executed:
                recommendations.append("ใส่ Username / Password ของเว็บที่จะทดสอบใน Phase 3 (ระบบบันทึกให้ต่อโปรเจกต์) หรือตั้ง SPECTRA_TEST_USERNAME / SPECTRA_TEST_PASSWORD ใน backend/.env แล้วรันอีกครั้ง")
            if counts.get("not_ready"):
                recommendations.append(f"เตรียม Test Data จริงให้อีก {counts['not_ready']} test ใน Phase 3 (ค้นหาข้อมูลจริงจากระบบ หรือยืนยันข้อมูลเอง) แล้วรันใหม่")
            if counts["failed"]:
                recommendations.append("ดูข้อความ error ของ test ที่ล้มเหลว ถ้าหา Locator ไม่เจอ ให้เล่นเว็บจริงใน Phase 3 แล้วสร้างใหม่ หรือใช้ Self-Healing")
            if loc["score"] is not None and loc["score"] < 70:
                recommendations.append("เปลี่ยน page.locator('css') เป็น getByRole / getByLabel เพื่อให้ทนต่อการเปลี่ยนหน้าจอ")

        eval_report = {
            "overall_accuracy_score": overall,
            "coverage_score": coverage,
            "business_compliance_score": business,
            "locator_resilience_score": loc["score"],
            "flow_alignment_score": None,
            "verdict_status": verdict_status,
            "verdict_label": verdict_label,
            "summary": summary,
            "execution": {**counts, "total": total, "verdict": verdict, "has_run": has_run},
            "locators": loc,
            "assertions_reviewed": len(reviewed),
            "traceability_matrix": matrix,
            "flow_verification_steps": [],
            "improvement_recommendations": recommendations,
            "score_basis": "คะแนนผ่านจริง = test ที่ผ่านบนระบบจริง / test ทั้งหมดในไฟล์ (test ที่ถูกข้ามนับเป็นไม่ผ่าน) · "
                           "Assertion ตรง Expected = AI อ่านโค้ด ไม่ใช่ผลรัน · Locator = นับจากโค้ด",
        }

        # Persist report to DB
        try:
            conn = get_db_connection()
            if conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO qa_automation_accuracy_reports
                    (project_id, suite_file, overall_accuracy_score, flow_alignment_score,
                     business_compliance_score, locator_resilience_score, coverage_score,
                     verdict_status, summary, traceability_matrix, flow_verification_steps, improvement_recommendations)
                    VALUES (%s::uuid, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s::jsonb)
                """, (
                    project_id, file_name, overall, None, business, loc["score"], coverage,
                    verdict_status, summary,
                    json.dumps(matrix, ensure_ascii=False),
                    json.dumps([], ensure_ascii=False),
                    json.dumps(recommendations, ensure_ascii=False),
                ))
                conn.commit()
                cursor.close()
                conn.close()
        except Exception as db_err:
            logger.warning(f"Could not save accuracy report to DB: {db_err}")

        return True, eval_report
    except Exception as e:
        logger.error(f"Error in evaluate_automation_business_and_flow_accuracy: {e}", exc_info=True)
        return False, str(e)

