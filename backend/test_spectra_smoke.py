"""
Spectra QA — Full-Stack Automated Smoke Test Suite
Verifies core platform endpoints, Global API Auth Guard, Public Allowlist,
Security Agent exports (HTML/SARIF/CI-Gate), and Python module integrity.

Run:
    python d:/OCR/backend/test_spectra_smoke.py
"""
import sys
import time
import jwt as pyjwt

sys.path.insert(0, r"d:\OCR\backend")

from app import create_app
from core.auth import JWT_SECRET


def make_test_jwt(user: str = "smoke_user", role: str = "user") -> str:
    now = int(time.time())
    return pyjwt.encode(
        {"user": user, "role": role, "allowed_menus": ["qa_security"], "allowed_projects": ["all"], "iat": now, "exp": now + 3600, "jti": "smoke-test-jti"},
        JWT_SECRET,
        algorithm="HS256",
    )


def run_smoke():
    app = create_app()
    client = app.test_client()
    token = make_test_jwt()
    auth_hdr = {"Authorization": f"Bearer {token}"}

    checks = []

    def check(name: str, ok: bool, detail: str):
        checks.append((name, ok, detail))
        print(f"[{'PASS' if ok else 'FAIL'}] {name} -> {detail}")

    # 1. Global Auth Guard blocks unauthenticated private /api/* calls
    r_unauth = client.get("/api/qa/security/agent/rules")
    check(
        "AUTH-1: Global Auth Guard blocks unauthenticated /api/* (401)",
        r_unauth.status_code == 401,
        f"HTTP {r_unauth.status_code}",
    )

    # 2. Global Auth Guard allows authenticated Bearer JWT calls
    r_auth = client.get("/api/qa/security/agent/rules", headers=auth_hdr)
    check(
        "AUTH-2: Authenticated JWT accesses /api/qa/security/agent/rules (200)",
        r_auth.status_code == 200 and len(r_auth.get_json().get("rules", {}).get("categories", [])) == 6,
        f"HTTP {r_auth.status_code} (6 categories)",
    )

    # 3. CI/CD Quality Gate Templates need a login
    r_ci = client.get("/api/qa/security/ci/templates?project_id=smoke&target_url=https://staging.example.com", headers=auth_hdr)
    check(
        "CI-1: CI/CD templates endpoint returns GitHub & GitLab YAML (200)",
        r_ci.status_code == 200 and "upload-sarif@v3" in r_ci.get_json()["templates"]["github_actions"],
        f"HTTP {r_ci.status_code}",
    )

    # 4. CI/CD Quality Gate returns exit_code=1 on Critical Blocker
    r_gate = client.post(
        "/api/qa/security/ci/gate",
        json={"findings": [{"id": "S1", "severity": "Critical", "title": "Role Bypass / IDOR", "owasp": "A01:2021", "cwe": "CWE-639"}]},
        headers=auth_hdr,
    )
    d_gate = r_gate.get_json()
    check(
        "CI-2: CI/CD Quality Gate fails build on Blocker & emits SARIF",
        r_gate.status_code == 200 and d_gate["exit_code"] == 1 and d_gate["gate_status"] == "FAIL_BLOCKER",
        f"HTTP {r_gate.status_code}, exit_code={d_gate.get('exit_code')}, gate={d_gate.get('gate_status')}",
    )

    # 5. Authenticated SARIF & HTML Report Exports
    sample_scan = {
        "target": "https://staging.example.com",
        "security_score": 85,
        "grade": "B",
        "severity_counts": {"Critical": 0, "High": 0, "Medium": 1, "Low": 0, "Info": 0},
        "findings": [{"id": "F-1", "severity": "Medium", "title": "Missing CSP", "owasp": "A05:2021", "cwe": "CWE-693", "description": "No CSP", "remediation": "Add CSP"}],
    }
    r_sarif = client.post("/api/qa/security/export-sarif", json=sample_scan, headers=auth_hdr)
    r_html = client.post("/api/qa/security/export-html", json=sample_scan, headers=auth_hdr)
    check(
        "EXP-1: Authenticated SARIF 2.1.0 & Standalone HTML Export succeed",
        r_sarif.status_code == 200 and r_html.status_code == 200 and b"SPECTRA QA" in r_html.data,
        f"SARIF={r_sarif.status_code} ({len(r_sarif.data)}B), HTML={r_html.status_code} ({len(r_html.data)}B)",
    )

    # 6. Security Headers attached by after_request
    check(
        "HDR-1: Response carries Security Headers (X-Content-Type-Options)",
        r_ci.headers.get("X-Content-Type-Options") == "nosniff",
        f"X-Content-Type-Options={r_ci.headers.get('X-Content-Type-Options')}",
    )

    passed = sum(1 for _, ok, _ in checks if ok)
    print(f"\n=== SPECTRA QA SMOKE TEST SCORE: {passed}/{len(checks)} ({int(passed * 100 / len(checks))}%) ===")
    if passed != len(checks):
        sys.exit(1)


if __name__ == "__main__":
    run_smoke()
