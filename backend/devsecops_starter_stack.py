"""
Spectra QA — Unified Free Starter DevSecOps Stack Engine.

Integrates the 4-tool Free Starter Stack behind a single normalized JSON/SARIF schema
and shared MCP Security Guardrails:
  1. Gitleaks  — Secret & API Key leak detection (JSON/SARIF, auto-redacted)
  2. Trivy     — Dependency (SCA), Dockerfile/IaC & Docker Image CVE scanning (JSON)
  3. Nuclei    — Fast Web/API CVE & Misconfiguration scanning (JSONL, rate-limited + Allowlist + HITL)
  4. OWASP ZAP — Deep Web DAST & Passive/Active Traffic Audit (delegated to zap_scanner_engine)

All 4 tools emit Spectra QA canonical findings compatible with:
  - Multi-Standard compliance mapping (OWASP Top 10, API Top 10, ASVS, CWE Top 25)
  - Token-controlled LLM summaries for MCP
  - SARIF 2.1.0 export
  - PostgreSQL scan history (`qa_security_scans`), Excel 4-sheet export, and
    Zero-Vulnerability Security Verification Certificates.
"""

import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
import time
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import requests

from security_scanner_engine import (
    SECRET_PATTERNS,
    SEVERITY_ORDER,
    _compute_score_and_grade,
    _format_findings_to_markdown,
    finish_scan,
    get_security_scan_history,
    incomplete_reasons,
    normalize_security_standards,
    save_security_scan_record,
)
from zap_scanner_engine import (
    AllowlistViolationError,
    HITLApprovalRequiredError,
    ProductionGuardrailError,
    consume_hitl_approval_token,
    detect_production_target,
    get_zap_guardrail_config,
    get_zap_status,
    summarize_zap_alerts_for_llm,
    validate_zap_target_allowlist,
)

logger = logging.getLogger(__name__)

SAFE_IMAGE_REF_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._:/@-]{1,180}$")

# Safe, non-intrusive Nuclei template tags allowed by default
NUCLEI_SAFE_TAGS = "headers,ssl,tls,tech,misconfig,exposure,panel,cors"
# Intrusive Nuclei tags requiring HITL + Production confirmation
NUCLEI_INTRUSIVE_TAGS = "cve,misconfig,exposure,sqli,xss,lfi,ssrf,default-login"


def _probe_cli_version(binary: str, version_args: List[str]) -> Dict[str, Any]:
    path = shutil.which(binary)
    if not path:
        return {"installed": False, "binary": binary, "path": "", "version": ""}
    try:
        proc = subprocess.run(
            [path, *version_args],
            capture_output=True,
            text=True,
            timeout=6,
            check=False,
        )
        out = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
        # Nuclei may print warnings before its version
        found = re.search(r"\bv?\d+\.\d+\.\d+\b", out)
        return {"installed": True, "binary": binary, "path": path, "version": found.group(0) if found else "installed"}
    except Exception as e:
        return {"installed": True, "binary": binary, "path": path, "version": f"unknown ({type(e).__name__})"}


def get_starter_stack_status() -> Dict[str, Any]:
    """Returns live availability, versions, and guardrails for all 4 Free Starter Stack tools."""
    gitleaks = _probe_cli_version("gitleaks", ["version"])
    trivy = _probe_cli_version("trivy", ["--version"])
    nuclei = _probe_cli_version("nuclei", ["-version"])
    zap = get_zap_status()

    return {
        "stack": "Spectra QA Free Starter DevSecOps Stack (4-in-1)",
        "tools": {
            "gitleaks": {
                **gitleaks,
                "role": "Secret & API Key Leak Scanner (Repo / Source Code)",
                "fallback_available": True,
                "ready": bool(gitleaks["installed"]),
            },
            "trivy": {
                **trivy,
                "role": "Dependency (SCA), Dockerfile & Container Image CVE Scanner",
                "fallback_available": True,
                "ready": bool(trivy["installed"]),
            },
            "nuclei": {
                **nuclei,
                "role": "Fast Web/API CVE & Misconfiguration Scanner (Rate-Limited)",
                "fallback_available": False,
                "ready": bool(nuclei["installed"]),
            },
            "owasp_zap": {
                "installed": bool(zap.get("online")),
                "online": bool(zap.get("online")),
                "version": zap.get("version") or "",
                "api_url": zap.get("api_url") or "",
                "role": "Deep Web DAST & Passive/Active Traffic Scanner",
                "ready": bool(zap.get("online")),
                "active_jobs": zap.get("active_jobs", 0),
            },
        },
        "guardrails": get_zap_guardrail_config(),
    }


def _tool_failed(tool: str, proc: Any) -> RuntimeError:
    """A tool that stopped with an error checked nothing: there is no result to show."""
    lines = [ln.strip() for ln in str(getattr(proc, "stderr", "") or "").splitlines() if ln.strip()]
    detail = f": {lines[-1][:200]}" if lines else ""
    return RuntimeError(f"{tool} ทำงานไม่สำเร็จ (exit code {proc.returncode}) จึงยังไม่มีผลสแกน{detail}")


def _mask_secret(raw: str) -> str:
    s = str(raw or "").strip()
    if not s:
        return "REDACTED"
    if len(s) <= 8:
        return "****"
    return f"{s[:4]}...{s[-4:]}"


def _resolve_safe_workspace_path(target_path: str) -> str:
    """Ensures filesystem scans stay inside the current workspace or temp directory (no arbitrary host traversal)."""
    raw = str(target_path or "").strip()
    if not raw:
        raise ValueError("กรุณาระบุเส้นทางโฟลเดอร์หรือไฟล์ที่ต้องการสแกน")
    abs_target = os.path.abspath(raw)
    workspace_root = os.path.abspath(os.environ.get("SPECTRA_WORKSPACE_ROOT") or os.getcwd())
    parent_root = os.path.dirname(workspace_root) if os.path.basename(workspace_root).lower() == "backend" else workspace_root
    tmp_root = os.path.abspath(tempfile.gettempdir())
    allowed_roots = [parent_root, workspace_root, tmp_root]

    if not any(abs_target == r or abs_target.startswith(r + os.sep) for r in allowed_roots):
        raise AllowlistViolationError(
            f"ปฏิเสธการเข้าถึงเส้นทางนอก Workspace ที่อนุญาต: {abs_target}",
            {"requested_path": abs_target, "allowed_roots": [parent_root, tmp_root]},
        )
    if not os.path.exists(abs_target):
        raise ValueError(f"ไม่พบไฟล์หรือโฟลเดอร์ที่ระบุ: {raw}")
    return abs_target


# =========================================================================
# 1. GITLEAKS — SECRET & CREDENTIAL LEAK SCANNER (JSON + AUTO-REDACTION)
# =========================================================================

def run_gitleaks_scan(
    target: str,
    is_path: bool = False,
    standards: Any = None,
    project_id: str = "",
    target_label: str = "",
) -> Dict[str, Any]:
    """
    Scans source code or a repository path for leaked secrets/API keys using Gitleaks CLI
    (`--redact --report-format json`) with a built-in deterministic fallback when CLI is absent.
    """
    t0 = time.time()
    standards_list, standard_display = normalize_security_standards(standards, fallback_standard="OWASP Top 10 (2021), CWE Top 25 Most Dangerous")
    findings: List[Dict[str, Any]] = []
    engine_used = "gitleaks_cli"
    unchecked: List[str] = []
    tmp_dir_ctx = None
    scan_dir = ""

    try:
        if is_path:
            scan_dir = _resolve_safe_workspace_path(target)
            label = target_label or os.path.basename(scan_dir) or scan_dir
        else:
            if not target or not str(target).strip():
                raise ValueError("กรุณาระบุ Source Code หรือเส้นทางโฟลเดอร์ที่ต้องการสแกน Secret")
            tmp_dir_ctx = tempfile.TemporaryDirectory(prefix="spectra_gitleaks_")
            scan_dir = tmp_dir_ctx.name
            with open(os.path.join(scan_dir, "snippet_input.txt"), "w", encoding="utf-8") as f:
                f.write(str(target))
            label = target_label or "Source Code Snippet (Gitleaks)"

        gitleaks_bin = shutil.which("gitleaks")
        if gitleaks_bin:
            report_file = os.path.join(tempfile.gettempdir(), f"spectra_gl_{int(time.time()*1000)}.json")
            try:
                cmd = [
                    gitleaks_bin,
                    "detect",
                    "--source", scan_dir,
                    "--no-git",
                    "--redact",
                    "--report-format", "json",
                    "--report-path", report_file,
                ]
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=False)
                # 0 = no leak, 1 = leaks found or an error; only a finished scan writes the report
                if proc.returncode not in (0, 1) or not os.path.exists(report_file):
                    raise _tool_failed("Gitleaks", proc)
                if os.path.getsize(report_file) > 0:
                    with open(report_file, "r", encoding="utf-8", errors="ignore") as rf:
                        raw_leaks = json.load(rf) or []
                    for idx, leak in enumerate(raw_leaks, 1):
                        rule_id = str(leak.get("RuleID") or "secret-leak")
                        desc = str(leak.get("Description") or rule_id)
                        fpath = str(leak.get("File") or label)
                        line_no = leak.get("StartLine") or 1
                        secret_masked = _mask_secret(leak.get("Secret") or leak.get("Match") or "REDACTED")
                        findings.append({
                            "id": f"GL-{idx:03d}",
                            "severity": "Critical" if any(k in rule_id.lower() for k in ("private-key", "aws", "gcp", "github", "stripe", "jwt", "openai", "google")) else "High",
                            "category": "Hardcoded Secret (Gitleaks)",
                            "owasp": "A02:2021 Cryptographic Failures",
                            "cwe": "CWE-798",
                            "title": f"Gitleaks ตรวจพบความลับหลุดในโค้ด: {desc} ({rule_id})",
                            "target": f"{fpath} (บรรทัดที่ {line_no})",
                            "description": f"ตรวจพบกุญแจความลับหรือ Credential ({desc}) ด้วย Gitleaks Rule `{rule_id}` ซึ่งเสี่ยงต่อการรั่วไหลและถูกนำไปใช้งานโดยไม่ได้รับอนุญาต",
                            "evidence": f"Rule: {rule_id} | Masked: {secret_masked} | Line: {line_no}",
                            "remediation": "เพิกถอน (Revoke/Rotate) กุญแจที่รั่วไหลทันที ลบออกจาก Git History และย้ายไปเก็บใน Environment Variable หรือ Secret Manager",
                            "source_engine": "Gitleaks",
                        })
            finally:
                if os.path.exists(report_file):
                    try:
                        os.remove(report_file)
                    except Exception:
                        pass
        else:
            engine_used = "gitleaks_builtin_fallback"
            unchecked.append("ไม่ได้ติดตั้ง Gitleaks จึงตรวจด้วยกฎพื้นฐานในตัวเท่านั้น")
            files_to_scan: List[Tuple[str, str]] = []
            if is_path and os.path.isdir(scan_dir):
                for root, dirs, files in os.walk(scan_dir):
                    dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "__pycache__", "dist", ".venv", "venv")]
                    for fn in files:
                        if fn.lower().endswith((".py", ".js", ".ts", ".svelte", ".env", ".json", ".yml", ".yaml", ".sh", ".properties", ".xml", ".txt", ".go", ".java")):
                            full_p = os.path.join(root, fn)
                            if os.path.getsize(full_p) <= 512_000:
                                try:
                                    rel = os.path.relpath(full_p, scan_dir)
                                    files_to_scan.append((rel, open(full_p, encoding="utf-8", errors="ignore").read()))
                                except Exception:
                                    pass
                        if len(files_to_scan) >= 120:
                            break
            elif is_path and os.path.isfile(scan_dir):
                files_to_scan.append((os.path.basename(scan_dir), open(scan_dir, encoding="utf-8", errors="ignore").read()))
            else:
                files_to_scan.append((label, str(target)))

            for rel_name, content in files_to_scan:
                for line_no, line in enumerate(content.splitlines(), 1):
                    for sec_name, pattern, cwe_id, sev in SECRET_PATTERNS:
                        m = re.search(pattern, line)
                        if m:
                            findings.append({
                                "id": f"GL-{len(findings)+1:03d}",
                                "severity": sev,
                                "category": "Hardcoded Secret (Gitleaks Fallback)",
                                "owasp": "A02:2021 Cryptographic Failures",
                                "cwe": cwe_id,
                                "title": f"ตรวจพบ {sec_name} ฝังอยู่ในโค้ด",
                                "target": f"{rel_name} (บรรทัดที่ {line_no})",
                                "description": f"ตรวจพบกุญแจความลับ ({sec_name}) ในไฟล์ `{rel_name}` บรรทัดที่ {line_no}",
                                "evidence": f"Masked: {_mask_secret(m.group(0))} | Line: {line_no}",
                                "remediation": "เพิกถอน (Revoke/Rotate) กุญแจนี้ทันที และใช้ Environment Variable หรือ Secret Manager แทน",
                                "source_engine": "Gitleaks (Fallback)",
                            })

        findings.sort(key=lambda item: SEVERITY_ORDER.get(item.get("severity", "Info"), 99))
        score, grade, counts = _compute_score_and_grade(findings, standard_display)
        duration_sec = round(time.time() - t0, 2)
        report_md = _format_findings_to_markdown(
            target_label=label,
            scan_mode_label=f"Gitleaks Secret Audit ({engine_used})",
            standard=standard_display,
            score=score,
            grade=grade,
            counts=counts,
            findings=findings,
        )

        result = finish_scan({
            "success": True,
            "scan_mode": "gitleaks",
            "engine": engine_used,
            "target": label,
            "standard": standard_display,
            "standards": standards_list,
            "security_score": score,
            "grade": grade,
            "vulnerabilities_found": counts["Critical"] + counts["High"] + counts["Medium"] + counts["Low"],
            "severity_counts": counts,
            "findings": findings,
            "header_checks": [],
            "attack_surface": {"crawled_pages": [], "discovered_apis": [], "forms": [], "scripts_analyzed": [label]},
            "scan_meta": {"duration_sec": duration_sec, "engine": engine_used, "pages_scanned": 1, "timestamp": datetime.now().isoformat()},
            "report": report_md,
        }, unchecked)
        if project_id:
            result["scan_id"] = save_security_scan_record(project_id, "gitleaks", label, standard_display, result)
        return result
    finally:
        if tmp_dir_ctx is not None:
            tmp_dir_ctx.cleanup()


# =========================================================================
# 2. TRIVY — DEPENDENCY (SCA), DOCKERFILE & CONTAINER IMAGE CVE SCANNER
# =========================================================================

def _map_trivy_severity(raw: str) -> str:
    m = {"CRITICAL": "Critical", "HIGH": "High", "MEDIUM": "Medium", "LOW": "Low", "UNKNOWN": "Info"}
    return m.get(str(raw or "").upper(), "Info")


def run_trivy_scan(
    target: str,
    scan_type: str = "fs",
    min_severity: str = "MEDIUM",
    standards: Any = None,
    project_id: str = "",
) -> Dict[str, Any]:
    """
    Runs Trivy vulnerability & misconfiguration scanning on either:
      - scan_type='fs'    : Project workspace folder / dependency manifests / Dockerfiles
      - scan_type='image' : Docker image reference (e.g. 'python:3.11-slim')
    """
    t0 = time.time()
    stype = str(scan_type or "fs").strip().lower()
    if stype not in ("fs", "image"):
        raise ValueError("scan_type ของ Trivy รองรับเฉพาะ 'fs' หรือ 'image'")

    standards_list, standard_display = normalize_security_standards(standards, fallback_standard="OWASP Top 10 (2021), CWE Top 25 Most Dangerous")
    sev_chain_map = {
        "CRITICAL": "CRITICAL",
        "HIGH": "CRITICAL,HIGH",
        "MEDIUM": "CRITICAL,HIGH,MEDIUM",
        "LOW": "CRITICAL,HIGH,MEDIUM,LOW",
        "INFO": "CRITICAL,HIGH,MEDIUM,LOW,UNKNOWN",
    }
    sev_flag = sev_chain_map.get(str(min_severity or "MEDIUM").upper(), "CRITICAL,HIGH,MEDIUM")

    if stype == "fs":
        resolved_target = _resolve_safe_workspace_path(target)
        label = os.path.basename(resolved_target) or resolved_target
    else:
        resolved_target = str(target or "").strip()
        if not SAFE_IMAGE_REF_RE.match(resolved_target):
            raise ValueError(f"ชื่อ Docker Image ไม่ถูกต้องตามรูปแบบมาตรฐาน: {resolved_target}")
        label = f"Docker Image: {resolved_target}"

    trivy_bin = shutil.which("trivy")
    findings: List[Dict[str, Any]] = []
    engine_used = "trivy_cli"
    unchecked: List[str] = []

    if trivy_bin:
        timeout_sec = max(30, int(os.environ.get("TRIVY_TIMEOUT_SEC") or 120))
        cmd = [
            trivy_bin,
            stype,
            "--format", "json",
            "--quiet",
            "--severity", sev_flag,
        ]
        if stype == "fs":
            cmd.extend(["--scanners", "vuln,misconfig"])
        cmd.append(resolved_target)

        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_sec, check=False)
        raw_out = (proc.stdout or "").strip()
        if proc.returncode != 0 or not raw_out:
            raise _tool_failed("Trivy", proc)
        data = json.loads(raw_out)
        if data:
            for res_block in (data.get("Results") or []):
                target_file = str(res_block.get("Target") or label)
                for v in (res_block.get("Vulnerabilities") or []):
                    cve_id = str(v.get("VulnerabilityID") or "CVE")
                    pkg = str(v.get("PkgName") or "")
                    inst_v = str(v.get("InstalledVersion") or "")
                    fix_v = str(v.get("FixedVersion") or "ยังไม่มีเวอร์ชันแก้ไข")
                    cwes = v.get("CweIDs") or []
                    cwe_code = str(cwes[0]) if cwes else "CWE-1104"
                    findings.append({
                        "id": f"TRV-{len(findings)+1:03d}",
                        "severity": _map_trivy_severity(v.get("Severity")),
                        "category": "Vulnerable Dependency (Trivy SCA)",
                        "owasp": "A06:2021 Vulnerable and Outdated Components",
                        "cwe": cwe_code,
                        "title": f"{cve_id} ในแพ็กเกจ `{pkg}` ({inst_v})",
                        "target": f"{target_file} :: {pkg}@{inst_v}",
                        "description": str(v.get("Title") or v.get("Description") or f"พบช่องโหว่ {cve_id} ใน {pkg}")[:360],
                        "evidence": f"CVE: {cve_id} | Package: {pkg} | Installed: {inst_v} | Fixed: {fix_v}",
                        "remediation": f"อัปเกรด `{pkg}` จาก `{inst_v}` เป็นเวอร์ชัน `{fix_v}`" if v.get("FixedVersion") else f"ตรวจสอบคำแนะนำและมาตรการบรรเทาผลกระทบสำหรับ {cve_id}",
                        "source_engine": "Trivy",
                    })
                for mc in (res_block.get("Misconfigurations") or []):
                    mc_id = str(mc.get("ID") or "MISCONFIG")
                    findings.append({
                        "id": f"TRV-{len(findings)+1:03d}",
                        "severity": _map_trivy_severity(mc.get("Severity")),
                        "category": "IaC / Dockerfile Misconfiguration (Trivy)",
                        "owasp": "A05:2021 Security Misconfiguration",
                        "cwe": "CWE-16",
                        "title": f"[{mc_id}] {mc.get('Title') or 'Configuration Issue'}",
                        "target": target_file,
                        "description": str(mc.get("Description") or mc.get("Message") or "")[:360],
                        "evidence": str(mc.get("Message") or mc_id)[:240],
                        "remediation": str(mc.get("Resolution") or "ปรับปรุงการตั้งค่าความปลอดภัยตามมาตรฐาน CIS/Trivy")[:300],
                        "source_engine": "Trivy",
                    })
    else:
        # Lightweight fallback for Dockerfile / requirements.txt static hygiene when Trivy binary isn't installed locally
        engine_used = "trivy_builtin_fallback"
        unchecked.append("ไม่ได้ติดตั้ง Trivy จึงตรวจได้เฉพาะ Dockerfile ยังไม่ได้ตรวจช่องโหว่ของแพ็กเกจ")
        if stype == "image":
            raise RuntimeError("ยังไม่ได้ติดตั้ง Trivy CLI บนเครื่องนี้ (ติดตั้งอัตโนมัติใน Dockerfile.backend เมื่อรันผ่าน Docker)")
        for root, dirs, files in os.walk(resolved_target) if os.path.isdir(resolved_target) else [(os.path.dirname(resolved_target), [], [os.path.basename(resolved_target)])]:
            dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "__pycache__", "dist")]
            for fn in files:
                full_p = os.path.join(root, fn)
                if fn.lower().startswith("dockerfile"):
                    txt = open(full_p, encoding="utf-8", errors="ignore").read()
                    if "USER " not in txt.upper():
                        findings.append({
                            "id": f"TRV-{len(findings)+1:03d}",
                            "severity": "Medium",
                            "category": "Dockerfile Misconfiguration (Trivy Fallback)",
                            "owasp": "A05:2021 Security Misconfiguration",
                            "cwe": "CWE-250",
                            "title": f"{fn} รัน Container ด้วยสิทธิ์ root (ไม่พบคำสั่ง USER)",
                            "target": fn,
                            "description": "ไม่พบคำสั่ง `USER` สำหรับลดสิทธิ์ใน Dockerfile ทำให้โปรเซสใน Container รันด้วยสิทธิ์ root โดยค่าเริ่มต้น",
                            "evidence": f"Missing non-root USER directive in {fn}",
                            "remediation": "เพิ่มผู้ใช้ non-root (เช่น `USER appuser`) ก่อนคำสั่ง CMD/ENTRYPOINT",
                            "source_engine": "Trivy (Fallback)",
                        })
                    if re.search(r"FROM\s+\S+:latest\b", txt, re.I):
                        findings.append({
                            "id": f"TRV-{len(findings)+1:03d}",
                            "severity": "Low",
                            "category": "Dockerfile Misconfiguration (Trivy Fallback)",
                            "owasp": "A06:2021 Vulnerable and Outdated Components",
                            "cwe": "CWE-1104",
                            "title": f"{fn} อ้างอิง Base Image แท็ก `:latest`",
                            "target": fn,
                            "description": "การใช้แท็ก `:latest` ทำให้ Build ไม่สามารถทำซ้ำได้และอาจดึงเวอร์ชันที่มีช่องโหว่เข้ามาโดยไม่ตั้งใจ",
                            "evidence": "FROM ...:latest",
                            "remediation": "ระบุเวอร์ชันเฉพาะ (Pin Tag หรือ SHA256 Digest) แทน `:latest`",
                            "source_engine": "Trivy (Fallback)",
                        })

    findings.sort(key=lambda item: SEVERITY_ORDER.get(item.get("severity", "Info"), 99))
    score, grade, counts = _compute_score_and_grade(findings, standard_display)
    duration_sec = round(time.time() - t0, 2)
    report_md = _format_findings_to_markdown(
        target_label=label,
        scan_mode_label=f"Trivy {stype.upper()} Scan ({engine_used})",
        standard=standard_display,
        score=score,
        grade=grade,
        counts=counts,
        findings=findings,
    )

    result = finish_scan({
        "success": True,
        "scan_mode": "trivy",
        "engine": engine_used,
        "target": label,
        "standard": standard_display,
        "standards": standards_list,
        "security_score": score,
        "grade": grade,
        "vulnerabilities_found": counts["Critical"] + counts["High"] + counts["Medium"] + counts["Low"],
        "severity_counts": counts,
        "findings": findings,
        "header_checks": [],
        "attack_surface": {"crawled_pages": [], "discovered_apis": [], "forms": [], "scripts_analyzed": [label]},
        "scan_meta": {"duration_sec": duration_sec, "engine": engine_used, "scan_type": stype, "pages_scanned": 1, "timestamp": datetime.now().isoformat()},
        "report": report_md,
    }, unchecked)
    if project_id:
        result["scan_id"] = save_security_scan_record(project_id, "trivy", label, standard_display, result)
    return result


# =========================================================================
# 3. NUCLEI — FAST CVE & MISCONFIGURATION SCANNER (ALLOWLIST + RATE-LIMIT + HITL)
# =========================================================================

def run_nuclei_scan(
    target_url: str,
    profile: str = "safe_misconfig",
    min_severity: str = "low",
    standards: Any = None,
    project_id: str = "",
    source: str = "ui",
    approval_token: str = "",
    confirm_production: bool = False,
) -> Dict[str, Any]:
    """
    Runs ProjectDiscovery Nuclei with strict rate limiting (`-rl 25 -c 10`), execution timeout,
    Strict Target Allowlist, and HITL/PRD Guardrail for intrusive CVE/attack templates.
    """
    t0 = time.time()
    allow_info = validate_zap_target_allowlist(target_url, source=source)
    prod_assessment = detect_production_target(target_url)
    prof = str(profile or "safe_misconfig").strip().lower()
    is_intrusive = prof in ("cve_full", "intrusive", "active")

    g_cfg = get_zap_guardrail_config()
    if is_intrusive and source == "mcp" and g_cfg["mcp_active_requires_hitl"]:
        consume_hitl_approval_token(approval_token, target_url)
    if is_intrusive and prod_assessment.get("is_likely_production") and not confirm_production:
        raise ProductionGuardrailError(
            "ตรวจพบว่าเป้าหมายอาจเป็นระบบ Production (PRD) — กรุณายืนยันสิทธิ์ (confirm_production=true) ก่อนรัน Nuclei โหมด cve_full หรือใช้โหมด safe_misconfig แทน",
            prod_assessment,
        )

    nuclei_bin = shutil.which("nuclei")
    if not nuclei_bin:
        raise RuntimeError("ยังไม่ได้ติดตั้ง Nuclei CLI บนเครื่องนี้ (ติดตั้งอัตโนมัติใน Dockerfile.backend เมื่อรันผ่าน Docker)")

    standards_list, standard_display = normalize_security_standards(standards, fallback_standard="OWASP Top 10 (2021), CWE Top 25 Most Dangerous")
    tags = NUCLEI_INTRUSIVE_TAGS if is_intrusive else NUCLEI_SAFE_TAGS
    sev_levels = {
        "critical": "critical",
        "high": "critical,high",
        "medium": "critical,high,medium",
        "low": "critical,high,medium,low",
        "info": "critical,high,medium,low,info",
    }.get(str(min_severity or "low").lower(), "critical,high,medium,low")

    timeout_sec = max(20, int(os.environ.get("NUCLEI_TIMEOUT_SEC") or 90))
    rate_limit = max(5, min(50, int(os.environ.get("NUCLEI_RATE_LIMIT") or 25)))

    cmd = [
        nuclei_bin,
        "-u", target_url,
        "-tags", tags,
        "-severity", sev_levels,
        "-rl", str(rate_limit),
        "-c", "10",
        "-jsonl",
        "-silent",
        "-nc",
    ]
    timed_out = False
    unchecked: List[str] = []
    # Nuclei also ends normally, with nothing found, when the site does not answer
    try:
        status = requests.get(target_url, timeout=10, verify=False, stream=True).status_code
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"เชื่อมต่อเว็บเป้าหมายไม่ได้ จึงยังไม่ได้สแกน ({type(e).__name__})") from e
    if status >= 500:
        unchecked.append(f"เว็บตอบ HTTP {status}")
    raw_lines: List[str] = []
    try:
        # With an open stdin inherited from the server, Nuclei waits minutes for targets on it
        proc = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                              timeout=timeout_sec, check=False)
        raw_lines = [ln.strip() for ln in (proc.stdout or "").splitlines() if ln.strip()]
        if proc.returncode != 0:
            if not raw_lines:
                raise _tool_failed("Nuclei", proc)
            unchecked.append(f"Nuclei หยุดก่อนสแกนเสร็จ (exit code {proc.returncode})")
    except subprocess.TimeoutExpired as te:
        timed_out = True
        unchecked.append(f"หมดเวลา {timeout_sec} วินาทีก่อนสแกนเสร็จ")
        if te.stdout:
            out_txt = te.stdout.decode("utf-8", errors="ignore") if isinstance(te.stdout, bytes) else str(te.stdout)
            raw_lines = [ln.strip() for ln in out_txt.splitlines() if ln.strip()]

    findings: List[Dict[str, Any]] = []
    seen = set()
    for line in raw_lines:
        try:
            obj = json.loads(line)
        except Exception:
            continue
        info = obj.get("info") if isinstance(obj.get("info"), dict) else {}
        tpl_id = str(obj.get("template-id") or "nuclei-template")
        matched_at = str(obj.get("matched-at") or obj.get("host") or target_url)
        dedup_k = (tpl_id, matched_at)
        if dedup_k in seen:
            continue
        seen.add(dedup_k)

        classification = info.get("classification") if isinstance(info.get("classification"), dict) else {}
        cwe_list = classification.get("cwe-id") or []
        cwe_code = str(cwe_list[0]).upper() if isinstance(cwe_list, list) and cwe_list else "CWE-693"
        cve_list = classification.get("cve-id") or []
        cve_tag = f" ({cve_list[0]})" if isinstance(cve_list, list) and cve_list else ""

        sev_raw = str(info.get("severity") or "info").capitalize()
        sev = sev_raw if sev_raw in SEVERITY_ORDER else "Info"
        findings.append({
            "id": f"NUC-{len(findings)+1:03d}",
            "severity": sev,
            "category": f"Nuclei • {tpl_id}",
            "owasp": "A05:2021 Security Misconfiguration",
            "cwe": cwe_code,
            "title": f"{info.get('name') or tpl_id}{cve_tag}",
            "target": matched_at,
            "description": str(info.get("description") or f"ตรวจพบตาม Nuclei Template `{tpl_id}`")[:360],
            "evidence": f"Template: {tpl_id} | Matcher: {obj.get('matcher-name') or 'matched'} | Target: {matched_at}"[:280],
            "remediation": str(info.get("remediation") or "ตรวจสอบการตั้งค่าและอัปเดตแพตช์ที่เกี่ยวข้องตามคำแนะนำ OWASP/CVE")[:320],
            "source_engine": "Nuclei",
        })

    findings.sort(key=lambda item: SEVERITY_ORDER.get(item.get("severity", "Info"), 99))
    score, grade, counts = _compute_score_and_grade(findings, standard_display)
    duration_sec = round(time.time() - t0, 2)
    report_md = _format_findings_to_markdown(
        target_label=target_url,
        scan_mode_label=f"Nuclei Fast Scan ({prof})",
        standard=standard_display,
        score=score,
        grade=grade,
        counts=counts,
        findings=findings,
    )

    result = finish_scan({
        "success": True,
        "scan_mode": "nuclei",
        "engine": "nuclei_cli",
        "target": target_url,
        "standard": standard_display,
        "standards": standards_list,
        "security_score": score,
        "grade": grade,
        "vulnerabilities_found": counts["Critical"] + counts["High"] + counts["Medium"] + counts["Low"],
        "severity_counts": counts,
        "findings": findings,
        "header_checks": [],
        "attack_surface": {"crawled_pages": [{"url": target_url, "method": "GET", "status_code": status}], "discovered_apis": [], "forms": [], "scripts_analyzed": []},
        "scan_meta": {
            "duration_sec": duration_sec,
            "engine": "nuclei_cli",
            "profile": prof,
            "rate_limit": rate_limit,
            "timed_out": timed_out,
            "allowlist_rule": allow_info.get("matched_rule"),
            "pages_scanned": 1,
            "timestamp": datetime.now().isoformat(),
        },
        "report": report_md,
    }, unchecked)
    if project_id:
        result["scan_id"] = save_security_scan_record(project_id, "nuclei", target_url, standard_display, result)
    return result


# =========================================================================
# 4. SARIF 2.1.0 CONVERTER & UNIFIED 4-TOOL EXECUTIVE SUMMARY
# =========================================================================

def convert_findings_to_sarif(scan_data: Dict[str, Any]) -> Dict[str, Any]:
    """Converts any Spectra QA / Gitleaks / Trivy / Nuclei / OWASP ZAP result into SARIF 2.1.0."""
    sev_to_sarif = {
        "Critical": "error",
        "High": "error",
        "Medium": "warning",
        "Low": "note",
        "Info": "note",
    }
    findings = scan_data.get("findings") or []
    unchecked = incomplete_reasons(scan_data)
    rules_map: Dict[str, Dict[str, Any]] = {}
    results_list: List[Dict[str, Any]] = []

    for f in findings:
        rule_id = str(f.get("cwe") or f.get("id") or "SPECTRA-SEC")
        if rule_id not in rules_map:
            rules_map[rule_id] = {
                "id": rule_id,
                "name": str(f.get("category") or rule_id),
                "shortDescription": {"text": str(f.get("title") or rule_id)[:180]},
                "fullDescription": {"text": str(f.get("description") or "")[:400]},
                "help": {"text": str(f.get("remediation") or "")[:400]},
                "properties": {"owasp": str(f.get("owasp") or "")},
            }
        results_list.append({
            "ruleId": rule_id,
            "level": sev_to_sarif.get(str(f.get("severity") or "Info"), "note"),
            "message": {
                "text": f"[{f.get('severity', 'Info')}] {f.get('title', '')} — {f.get('evidence', '')}".strip(" —"),
            },
            "locations": [
                {
                    "physicalLocation": {
                        "artifactLocation": {"uri": str(f.get("target") or scan_data.get("target") or "unknown")},
                    }
                }
            ],
            "properties": {
                "source_engine": str(f.get("source_engine") or scan_data.get("engine") or "Spectra QA"),
                "owasp": str(f.get("owasp") or ""),
                "cwe": str(f.get("cwe") or ""),
            },
        })

    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "Spectra QA Unified Security Stack (Gitleaks + Trivy + Nuclei + OWASP ZAP)",
                        "version": "2.0.0",
                        "rules": list(rules_map.values()),
                    }
                },
                "invocations": [{
                    "executionSuccessful": not unchecked,
                    "toolExecutionNotifications": [{"level": "error", "message": {"text": r}} for r in unchecked],
                }],
                "results": results_list,
            }
        ],
    }


def build_unified_starter_stack_report(
    project_id: str = "",
    limit_recent: int = 8,
    min_severity: str = "Info",
    max_groups: int = 25,
    export_sarif: bool = False,
) -> Dict[str, Any]:
    """
    Aggregates recent scans across Gitleaks, Trivy, Nuclei, OWASP ZAP, and Native scanners
    from PostgreSQL into a single deduplicated, token-controlled Executive Security Report.
    """
    records = get_security_scan_history(project_id=project_id or None, limit=max(1, min(25, int(limit_recent or 8))))
    combined_findings: List[Dict[str, Any]] = []
    tools_covered = set()
    targets_covered = set()

    for rec in records:
        tools_covered.add(str(rec.get("scan_mode") or "unknown"))
        if rec.get("target_label"):
            targets_covered.add(str(rec.get("target_label")))
        for f in (rec.get("findings") or []):
            if isinstance(f, dict):
                f_copy = dict(f)
                if not f_copy.get("source_engine"):
                    f_copy["source_engine"] = str(rec.get("scan_mode") or "Spectra QA")
                combined_findings.append(f_copy)

    score, grade, counts = _compute_score_and_grade(combined_findings, "OWASP Top 10 (2021), OWASP ASVS 4.0.3, CWE Top 25 Most Dangerous")
    vuln_total = counts["Critical"] + counts["High"] + counts["Medium"] + counts["Low"]
    incomplete_scans = [
        {"scan_mode": rec.get("scan_mode"), "target": rec.get("target_label"), "reasons": incomplete_reasons(rec)}
        for rec in records if incomplete_reasons(rec)
    ]
    scored = bool(records) and not incomplete_scans
    summary_block = summarize_zap_alerts_for_llm(
        combined_findings,
        min_severity=min_severity,
        max_groups=max_groups,
    )

    payload: Dict[str, Any] = {
        "unified_stack": "Gitleaks + Trivy + Nuclei + OWASP ZAP",
        "scans_aggregated": len(records),
        "tools_covered": sorted(tools_covered),
        "targets_covered": sorted(targets_covered)[:15],
        "overall_security_score": score if scored else None,
        "overall_grade": "N/A" if not scored else "A+" if vuln_total == 0 and score >= 100 else grade,
        "total_vulnerabilities": vuln_total,
        "severity_counts": counts,
        "incomplete_scans": incomplete_scans,
        "certificate_eligible": vuln_total == 0 and scored,
        **summary_block,
    }
    if export_sarif:
        payload["sarif"] = convert_findings_to_sarif({"target": ", ".join(sorted(targets_covered)[:3]), "findings": combined_findings})
    return payload

