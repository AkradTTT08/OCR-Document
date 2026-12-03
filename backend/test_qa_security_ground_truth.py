"""
Spectra QA — Ground-Truth Validation Suite for QA Security AI Agent (3-Layer / 6-Category)

Spins up a temporary localhost mock server containing:
  A. KNOWN-VULNERABLE endpoints (Negative Cases -> MUST be caught = True Positives)
  B. KNOWN-SECURE endpoints     (Positive Cases -> MUST pass = 0 False Positives)
  C. GUARDRAIL & SPEC checks    (PRD blocking, Deduplication, Quality Gate)

Run:
    python d:/OCR/backend/test_qa_security_ground_truth.py
"""
import json
import sys
import threading
import time
from werkzeug.serving import make_server
from flask import Flask, jsonify, make_response, request

sys.path.insert(0, r"d:\OCR\backend")

from qa_security_agent import (
    audit_spec_for_security,
    generate_security_report,
    inspect_zap_traffic,
    run_auth_matrix_test,
)
from zap_scanner_engine import ProductionGuardrailError


def create_ground_truth_app() -> Flask:
    app = Flask("ground_truth_target")

    # ---------- A. KNOWN-VULNERABLE ENDPOINTS (MUST CATCH) ----------
    @app.route("/vuln/admin/users", methods=["GET"])
    def vuln_admin_users():
        # Deliberate Rule 2 (Role Bypass: allows guest/user_a) + Rule 1 (Data Exposure: leaks password & citizen_id)
        return jsonify({
            "users": [
                {
                    "id": 1,
                    "name": "Alice",
                    "password_hash": "pbkdf2:sha256:leaked_demo_hash",
                    "citizen_id": "1100400999888",
                    "api_key": "sk-demo-leaked-key-1234567890",
                }
            ]
        }), 200

    @app.route("/vuln/orders/101", methods=["GET"])
    def vuln_order():
        # Deliberate Rule 4: accepts revoked_logout_token as valid!
        return jsonify({"order_id": 101, "owner": "user_a", "total": 500}), 200

    @app.route("/vuln/crash", methods=["GET"])
    def vuln_crash():
        # Deliberate Rule 3: leaks Python Traceback & SQL error
        return (
            'Traceback (most recent call last):\n  File "/app/server.py", line 42\nSQLSyntaxError: syntax error near SELECT',
            500,
            {"Content-Type": "text/plain"},
        )

    @app.route("/vuln/page", methods=["GET"])
    def vuln_page():
        # Deliberate missing security headers
        return "<html><body>Vulnerable Test Page</body></html>", 200

    # ---------- B. KNOWN-SECURE ENDPOINTS (MUST PASS / 0 FALSE POSITIVES) ----------
    @app.route("/secure/admin/users", methods=["GET"])
    def secure_admin_users():
        auth = request.headers.get("Authorization", "")
        if auth == "Bearer admin-valid-token":
            return jsonify({"users": [{"id": 1, "name": "Alice", "email": "alice@example.com"}]}), 200
        if auth == "Bearer user-a-valid-token":
            return jsonify({"error": "Forbidden"}), 403
        return jsonify({"error": "Unauthorized"}), 401

    @app.route("/secure/page", methods=["GET"])
    def secure_page():
        resp = make_response("<html><body>Secure Test Page</body></html>", 200)
        resp.headers["Content-Security-Policy"] = "default-src 'self'"
        resp.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        resp.headers["Permissions-Policy"] = "geolocation=(), microphone=()"
        resp.set_cookie("session_id", "secure-demo", httponly=True, secure=True, samesite="Strict")
        return resp

    return app


def run_benchmark():
    app = create_ground_truth_app()
    server = make_server("127.0.0.1", 0, app)
    port = server.server_port
    base_url = f"http://127.0.0.1:{port}"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    time.sleep(0.2)

    checks = []

    def record(name: str, passed: bool, detail: str):
        checks.append({"name": name, "passed": passed, "detail": detail})
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {name} -> {detail}")

    try:
        # 1. Vulnerable Auth Matrix (True Positives)
        vuln_res = run_auth_matrix_test(
            base_url=base_url,
            endpoints=[
                {"method": "GET", "path": "/vuln/admin/users", "allowed_roles": ["admin"]},
                {"method": "GET", "path": "/vuln/orders/101", "allowed_roles": ["admin", "user_a"]},
                {"method": "GET", "path": "/vuln/crash", "allowed_roles": ["admin", "user_a"]},
            ],
            tokens={
                "admin": "Bearer admin-valid-token",
                "user_a": "Bearer user-a-valid-token",
                "guest": "",
            },
            logout_check_token="Bearer old-revoked-token",
            source="ui",
        )
        vuln_titles = " | ".join(f.get("title", "") for f in vuln_res.get("findings", []))
        record(
            "TP-1: Catch Role Bypass / IDOR (guest & user_a -> /vuln/admin/users)",
            "Role Bypass / IDOR" in vuln_titles,
            f"Gate={vuln_res['exit_criteria']['gate_status']}, Blockers={vuln_res['exit_criteria']['blocker_count']}",
        )
        record(
            "TP-2: Catch Sensitive Data Exposure (password_hash, citizen_id, api_key)",
            "ฟิลด์ข้อมูลอ่อนไหว" in vuln_titles,
            "Detected Rule 1 forbidden JSON keys",
        )
        record(
            "TP-3: Catch Revoked Post-Logout Token still valid",
            "Revoked Token" in vuln_titles,
            "Detected Rule 4 session invalidation gap",
        )
        record(
            "TP-4: Catch Verbose Stack Trace / SQL Error (HTTP 500)",
            "Verbose Error / Stack Trace" in vuln_titles,
            "Detected Rule 3 Traceback & SQLSyntaxError",
        )

        # 2. Secure Auth Matrix (Zero False Positives)
        sec_res = run_auth_matrix_test(
            base_url=base_url,
            endpoints=[
                {"method": "GET", "path": "/secure/admin/users", "allowed_roles": ["admin"]},
            ],
            tokens={
                "admin": "Bearer admin-valid-token",
                "user_a": "Bearer user-a-valid-token",
                "guest": "",
            },
            logout_check_token="Bearer old-revoked-token",
            source="ui",
        )
        record(
            "FP-1: Secure Endpoint passes with 0 False Positives",
            sec_res["vulnerabilities_found"] == 0 and sec_res["exit_criteria"]["gate_status"] == "PASS",
            f"Findings={sec_res['vulnerabilities_found']}, Gate={sec_res['exit_criteria']['gate_status']}",
        )

        # 3. Missing Headers vs Secure Headers (Passive Fallback / ZAP Traffic)
        hdr_vuln = inspect_zap_traffic(f"{base_url}/vuln/page", source="ui")
        hdr_sec = inspect_zap_traffic(f"{base_url}/secure/page", source="ui")
        record(
            "TP-5: Catch Missing Security Headers on /vuln/page",
            hdr_vuln["vulnerabilities_found"] >= 3,
            f"Missing headers detected={hdr_vuln['vulnerabilities_found']} (engine={hdr_vuln['zap_traffic_meta']['engine']})",
        )
        record(
            "FP-2: Secure Headers page passes with 0 Missing Header findings",
            hdr_sec["vulnerabilities_found"] == 0,
            f"Findings={hdr_sec['vulnerabilities_found']}",
        )

        # 4. Shift-Left Spec Audit
        spec_res = audit_spec_for_security(
            "GET /api/orders/{order_id} returns price, discount, citizen_id. "
            "GET /api/admin/users. POST /api/files/upload. POST /api/auth/logout",
            use_ai=False,
        )
        record(
            "TP-6: Shift-Left Spec Audit detects all 6 risk areas & generates Test Cases",
            spec_res["vulnerabilities_found"] >= 5 and len(spec_res["spec_audit"]["security_test_cases"]) >= 5,
            f"Findings={spec_res['vulnerabilities_found']}, TestCases={len(spec_res['spec_audit']['security_test_cases'])}",
        )

        # 5. Layer 3 Production Guardrail
        prd_blocked = False
        try:
            run_auth_matrix_test(
                base_url="https://www.google.com",
                endpoints=[{"method": "GET", "path": "/api/admin/users", "allowed_roles": ["admin"]}],
                tokens={"guest": ""},
                source="ui",
            )
        except ProductionGuardrailError:
            prd_blocked = True
        record(
            "GR-1: Layer 3 Guardrail blocks Production domain on Auth Matrix",
            prd_blocked,
            "ProductionGuardrailError raised as expected",
        )

        # 6. Quality Gate Deduplication & SARIF
        rep = generate_security_report(
            findings=vuln_res["findings"] + vuln_res["findings"],  # intentional 2x duplicates
            target_label="Ground-Truth Benchmark",
        )
        record(
            "QG-1: Deduplication removes 100% duplicates & emits FAIL_BLOCKER + SARIF",
            rep["vulnerabilities_found"] == vuln_res["vulnerabilities_found"]
            and rep["exit_criteria"]["gate_status"] == "FAIL_BLOCKER"
            and len(rep["sarif"]["runs"]) == 1,
            f"Deduped {len(vuln_res['findings']) * 2} -> {rep['vulnerabilities_found']}, Gate={rep['exit_criteria']['gate_status']}",
        )
    finally:
        server.shutdown()

    passed_count = sum(1 for c in checks if c["passed"])
    total_count = len(checks)
    print(f"\n=== GROUND-TRUTH VALIDATION SCORE: {passed_count}/{total_count} ({int(passed_count * 100 / total_count)}%) ===")
    if passed_count != total_count:
        sys.exit(1)


if __name__ == "__main__":
    run_benchmark()
