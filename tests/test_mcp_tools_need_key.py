"""Every MCP tool needs the caller's API key before it does anything, and follows the web's menu and
project permissions. No email, scan, script, AI, backend or database is really used."""
import asyncio
import json
import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

import mcp_server as ms  # noqa: E402
import agent_5_test_runner  # noqa: E402,F401
import agent_playwright_automation  # noqa: E402,F401
import devsecops_starter_stack  # noqa: E402,F401
import email_service  # noqa: E402,F401
import ocr_engine  # noqa: E402,F401
import qa_security_agent  # noqa: E402,F401
import routes.automation_agents  # noqa: E402,F401
import zap_scanner_engine  # noqa: E402,F401

A = "11111111-1111-4111-8111-111111111111"
B = "22222222-2222-4222-8222-222222222222"
PROJECTS = [{"id": A, "name": "Alpha", "project_code": "PA"}, {"id": B, "name": "Beta", "project_code": "PB"}]
URL = "http://staging.example.test"

# Fixed help text only: nothing about any project, account or server. Do not add tools that do anything.
PUBLIC = {"automation_guide"}


def login(uid, projects, menus=("qa_automate", "qa_security"), role="user", **kw):
    return {"user_id": uid, "user": f"u{uid}", "role": role, "allowed_projects": projects, "allowed_menus": list(menus),
            "must_change_password": False, "auth_type": "api_token", "scopes": "extension,mcp", **kw}


KEYS = {
    "sqa_a": login("7", [A]), "sqa_a2": login("9", ["pa"]), "sqa_b": login("6", [B]),
    "sqa_all": login("8", ["all"]),
    "sqa_nomenu": login("5", ["all"], menus=("qa_consult",)),
    "sqa_admin": login("1", [], menus=("ocr", "qa_member"), role="admin"),
    "sqa_ext": login("7", ["all"], scopes="extension"),
}


def ctx(key=None):
    headers = {"authorization": f"Bearer {key}"} if key else {}
    return SimpleNamespace(request_context=SimpleNamespace(request=SimpleNamespace(headers=headers)))


def registered():
    return {t.name: t for t in ms.mcp._tool_manager.list_tools()}


def sample_args(tool):
    """Arguments that pass the tool's own schema, so the call reaches the tool's code."""
    values = {"string": A, "integer": 1, "number": 1, "boolean": False, "array": ["x"], "object": {}}
    props = tool.parameters.get("properties", {})
    args = {n: values[props[n].get("type", "string")] for n in tool.parameters.get("required", [])}
    if "project_id" in props:
        args["project_id"] = A
    if "job_id" in args:
        args["job_id"] = "0" * 32
    if "all_files" in props:
        args["all_files"] = True
    return args


def text(out):
    return out if isinstance(out, str) else json.dumps(out, ensure_ascii=False, default=str)


class NoSideEffects(unittest.TestCase):
    """Anything that would leave the process is recorded and stopped."""

    def setUp(self):
        self.touched = []

        def stop(name):
            def _stop(*_a, **_k):
                self.touched.append(name)
                raise AssertionError(f"tool reached {name}")
            return _stop
        self.start_patches(
            mock.patch.dict(os.environ, {"SPECTRA_API_KEY": ""}),
            mock.patch("core.auth.decode_api_token", side_effect=lambda k: KEYS.get(k)),
            mock.patch("db_ingestion.get_projects", side_effect=lambda: list(PROJECTS)),
            mock.patch("db_ingestion.get_db_connection", side_effect=stop("database")),
            mock.patch("db_ingestion.get_auth_db_connection", side_effect=stop("auth database")),
            mock.patch("requests.sessions.Session.request", side_effect=stop("http")),
            mock.patch("socket.gethostbyname", side_effect=stop("dns")),
            mock.patch("smtplib.SMTP", side_effect=stop("email")),
            mock.patch("smtplib.SMTP_SSL", side_effect=stop("email")),
            mock.patch("subprocess.Popen", side_effect=stop("process")),
            mock.patch("ocr_engine._get_gemini_client", side_effect=stop("AI")),
        )

    def start_patches(self, *patches):
        started = []
        for p in patches:
            started.append(p.start())
            self.addCleanup(p.stop)
        return started

    def error(self, out, code):
        out = json.loads(out)
        self.assertEqual((out.get("status"), out.get("code")), ("ERROR", code), out)


class EveryToolTests(NoSideEffects):
    def run_all(self, key, expect, skip=()):
        for name, tool in registered().items():
            if name in PUBLIC or name.startswith(skip or ("\0",)):
                continue
            with self.subTest(tool=name):
                self.assertTrue(tool.context_kwarg, "tool has no ctx: Context, so it cannot know its caller")
                out = asyncio.run(tool.run(sample_args(tool), context=ctx(key)))
                self.assertIn(expect, text(out))
                self.assertEqual(self.touched, [])

    def test_no_key(self):
        self.assertGreaterEqual(len(registered()), 50)
        self.run_all(None, "ต้องเชื่อมต่อ MCP ด้วย API Key ส่วนตัว")

    # automation_* pass the key on to the backend, which checks it there
    def test_revoked_key(self):
        self.run_all("sqa_revoked", "API_KEY_INVALID", skip=("automation_",))

    def test_key_without_mcp_scope(self):
        self.run_all("sqa_ext", "INSUFFICIENT_TOKEN_SCOPE", skip=("automation_",))

    def test_a_tool_that_forgets_the_key_is_caught(self):
        def forgetful(project_id: str) -> str:
            return "data"
        ms.mcp.add_tool(forgetful)
        self.addCleanup(ms.mcp._tool_manager._tools.pop, "forgetful")
        result = unittest.TestResult()
        EveryToolTests("test_no_key").run(result)
        self.assertEqual(["forgetful" in str(t) for t, _ in result.failures], [True])

    def test_automation_tools_send_the_callers_key(self):
        reply = mock.Mock(ok=True, status_code=200, json=lambda: {"suites": []})
        with mock.patch("mcp_automation.requests.request", return_value=reply) as req:
            tool = registered()["automation_list_scripts"]
            asyncio.run(tool.run({"project_id": A}, context=ctx("sqa_a")))
        self.assertEqual(req.call_args.kwargs["headers"]["Authorization"], "Bearer sqa_a")


AUTOMATE = {   # tool -> (arguments, the function that does the work)
    ms.analyze_automation_strategy: ({}, "analyze_requirement_automation_strategy"),
    ms.get_project_test_cases: ({}, "get_or_extract_project_test_cases"),
    ms.playwright_mcp_play_website: ({"url": URL}, "playwright_mcp_interactive_play"),
    ms.generate_playwright_automation_script: ({}, "generate_accurate_playwright_scripts"),
}


class AutomationMenuTests(NoSideEffects):
    def test_menu_and_project(self):
        for tool, (args, work) in AUTOMATE.items():
            with self.subTest(tool=tool.__name__), \
                    mock.patch(f"agent_playwright_automation.{work}", return_value=(True, {"ok": 1})) as run:
                for key in ("sqa_nomenu", "sqa_admin"):
                    self.error(tool(project_id=A, ctx=ctx(key), **args), "MENU_FORBIDDEN")
                for ref in (B, "PB", "nope", ""):
                    self.error(tool(project_id=ref, ctx=ctx("sqa_a"), **args), "PROJECT_FORBIDDEN")
                run.assert_not_called()
                for key, ref, pid in (("sqa_a", "PA", A), ("sqa_all", B, B)):
                    self.assertEqual(json.loads(tool(project_id=ref, ctx=ctx(key), **args))["status"], "SUCCESS")
                    self.assertIn(pid, [*run.call_args.args, *run.call_args.kwargs.values()])

    def test_run_script(self):
        ran = {"output": "", "success": True, "results": [], "verdict": "passed", "counts": {}}
        with mock.patch("agent_5_test_runner.run_playwright_test_detailed", return_value=ran) as run, \
                mock.patch("agent_playwright_automation.evaluate_automation_business_and_flow_accuracy",
                           return_value=(True, {})):
            call = lambda key, ref, f: ms.run_and_evaluate_playwright_script(ref, f, ctx=ctx(key))  # noqa: E731
            self.error(call("sqa_nomenu", A, f"{A}/x.spec.ts"), "MENU_FORBIDDEN")
            self.error(call("sqa_a", B, f"{B}/x.spec.ts"), "PROJECT_FORBIDDEN")
            for path in (f"{B}/x.spec.ts", f" {B}/x.spec.ts", f"{B}\\x.spec.ts", f"{B.upper()}/x.spec.ts"):
                self.error(call("sqa_a", A, path), "PROJECT_FORBIDDEN")
                self.error(call("sqa_all", A, path), "PROJECT_FORBIDDEN")
            run.assert_not_called()
            self.assertTrue(json.loads(call("sqa_a", A, f"{A}/x.spec.ts"))["test_passed"])


SCAN = {"findings": [], "target": "t"}
SECURITY = {   # tools with an optional project -> (arguments, the function that does the work, its result)
    ms.gitleaks_scan_secrets: ({"target": "code"}, "devsecops_starter_stack.run_gitleaks_scan", SCAN),
    ms.trivy_scan_dependencies_or_image: ({"target": "python:3", "scan_type": "image"},
                                          "devsecops_starter_stack.run_trivy_scan", SCAN),
    ms.nuclei_scan_target: ({"target_url": URL}, "devsecops_starter_stack.run_nuclei_scan", SCAN),
    ms.audit_spec_for_security: ({"spec_text": "x"}, "qa_security_agent.audit_spec_for_security", {}),
    ms.run_auth_matrix_test: ({"endpoints_json": "[]", "tokens_json": "{}"}, "qa_security_agent.run_auth_matrix_test", {}),
    ms.zap_passive_baseline_scan: ({"target_url": URL}, "zap_scanner_engine.start_zap_scan_job", {"job_id": "j"}),
    ms.zap_start_active_scan: ({"target_url": URL, "approval_token": "t"}, "zap_scanner_engine.start_zap_scan_job",
                               {"job_id": "j"}),
    ms.zap_start_scan: ({"target_url": URL}, "zap_scanner_engine.start_zap_scan_job", {"job_id": "j"}),
}
NO_PROJECT = {   # tools about no project
    ms.zap_check_status: ({}, "zap_scanner_engine.get_zap_status"),
    ms.zap_check_security_headers: ({"target_url": URL}, "zap_scanner_engine.check_target_security_headers_passive"),
    ms.zap_request_active_scan_approval: ({"target_url": URL}, "zap_scanner_engine.request_hitl_active_scan_approval"),
    ms.security_stack_status: ({}, "devsecops_starter_stack.get_starter_stack_status"),
    ms.get_qa_security_rules: ({}, "qa_security_agent.load_qa_security_rules"),
    ms.generate_security_report: ({"findings_json": "[]"}, "qa_security_agent.generate_security_report"),
}


class SecurityMenuTests(NoSideEffects):
    def setUp(self):
        super().setUp()
        ms._ZAP_JOB_OWNERS.clear()

    def test_menu_and_optional_project(self):
        for tool, (args, work, result) in SECURITY.items():
            with self.subTest(tool=tool.__name__), mock.patch(work, return_value=result) as run:
                for key in ("sqa_nomenu", "sqa_admin"):
                    self.error(tool(ctx=ctx(key), **args), "MENU_FORBIDDEN")
                for ref in (B, "PB", "nope"):
                    self.error(tool(project_id=ref, ctx=ctx("sqa_a"), **args), "PROJECT_FORBIDDEN")
                run.assert_not_called()
                for key, ref, pid in (("sqa_a", "PA", A), ("sqa_all", "PB", B), ("sqa_a", "", "")):
                    self.assertNotIn('"code"', tool(project_id=ref, ctx=ctx(key), **args))
                    self.assertEqual(run.call_args.kwargs["project_id"], pid)

    def test_menu_only(self):
        for tool, (args, work) in NO_PROJECT.items():
            with self.subTest(tool=tool.__name__), mock.patch(work, return_value={"ok": 1}) as run:
                self.error(tool(ctx=ctx("sqa_nomenu"), **args), "MENU_FORBIDDEN")
                run.assert_not_called()
                self.assertEqual(json.loads(tool(ctx=ctx("sqa_a"), **args)), {"ok": 1})

    def test_unified_report_needs_a_project_unless_full_access(self):
        with mock.patch("devsecops_starter_stack.build_unified_starter_stack_report", return_value={"ok": 1}) as run:
            self.error(ms.security_stack_unified_report(ctx=ctx("sqa_a")), "PROJECT_REQUIRED")
            self.error(ms.security_stack_unified_report(project_id=B, ctx=ctx("sqa_a")), "PROJECT_FORBIDDEN")
            run.assert_not_called()
            ms.security_stack_unified_report(project_id="PA", ctx=ctx("sqa_a"))
            self.assertEqual(run.call_args.kwargs["project_id"], A)
            self.assertEqual(json.loads(ms.security_stack_unified_report(ctx=ctx("sqa_all"))), {"ok": 1})

    def test_data_zap_keeps_for_every_project(self):
        for tool, args, work in ((ms.zap_get_sitemap, {}, "zap_scanner_engine.get_zap_sitemap_summary"),
                                 (ms.inspect_zap_traffic, {"target_url": URL, "project_id": A},
                                  "qa_security_agent.inspect_zap_traffic")):
            with self.subTest(tool=tool.__name__), mock.patch(work, return_value={"ok": 1}) as run:
                self.error(tool(ctx=ctx("sqa_a"), **args), "FULL_ACCESS_REQUIRED")
                run.assert_not_called()
                self.assertEqual(json.loads(tool(ctx=ctx("sqa_all"), **args)), {"ok": 1})

    def test_scan_results_by_job_id(self):
        jobs = {"ja": A, "jcode": "PA", "jb": B, "jnone": ""}
        get = lambda j: {"job_id": j, "project_id": jobs[j], "status": "running"} if j in jobs else None  # noqa: E731
        with mock.patch("zap_scanner_engine.start_zap_scan_job", return_value={"job_id": "jnone"}):
            ms.zap_start_scan(target_url=URL, ctx=ctx("sqa_a"))
        with mock.patch("zap_scanner_engine.get_zap_job_status", side_effect=get):
            for tool in (ms.zap_get_scan_status, ms.zap_get_scan_alerts):
                seen = lambda key: {j for j in jobs  # noqa: E731
                                    if json.loads(tool(j, ctx=ctx(key)))["status"] != "NOT_FOUND"}
                self.assertEqual(seen("sqa_a"), {"ja", "jcode", "jnone"})   # started jnone
                self.assertEqual(seen("sqa_a2"), {"ja", "jcode"})
                self.assertEqual(seen("sqa_b"), {"jb"})
                self.assertEqual(seen("sqa_all"), set(jobs))
                self.error(tool("ja", ctx=ctx("sqa_nomenu")), "MENU_FORBIDDEN")


class ServerFilesTests(NoSideEffects):
    def test_paths_on_the_shared_server(self):
        calls = (
            (ms.ocr_document, {"source": __file__}, "ocr_engine.ocr_image", None),
            (ms.gitleaks_scan_secrets, {"target": ".", "is_path": True}, "devsecops_starter_stack.run_gitleaks_scan", SCAN),
            (ms.trivy_scan_dependencies_or_image, {"target": "."}, "devsecops_starter_stack.run_trivy_scan", SCAN),
            (ms.trivy_scan_dependencies_or_image, {"target": ".", "scan_type": ""},
             "devsecops_starter_stack.run_trivy_scan", SCAN),
        )
        for tool, args, work, result in calls:
            with self.subTest(tool=tool.__name__, args=args), mock.patch(work, return_value=result) as run:
                self.error(tool(ctx=ctx("sqa_a"), **args), "FULL_ACCESS_REQUIRED")
                run.assert_not_called()
                self.assertNotIn("FULL_ACCESS_REQUIRED", tool(ctx=ctx("sqa_all"), **args))
                # stdio: the server runs on the caller's own computer
                with mock.patch.dict(os.environ, {"SPECTRA_API_KEY": "sqa_a"}):
                    self.assertNotIn("FULL_ACCESS_REQUIRED", tool(**args))


class KeyOnlyTests(NoSideEffects):
    def test_ocr_from_url(self):
        with mock.patch.object(ms, "_is_safe_url", return_value=False) as check:
            self.assertIn("not safe", ms.ocr_document("http://10.0.0.1/a.pdf", ctx=ctx("sqa_a")))
            check.assert_called_once()

    def test_skills(self):
        db = mock.MagicMock()
        db.cursor.return_value.fetchall.return_value = [("1", "S", "d", "SRS")]
        with mock.patch("db_ingestion.get_db_connection", return_value=db):
            self.assertEqual(json.loads(ms.get_qa_skills(ctx=ctx("sqa_nomenu")))[0]["skill_name"], "S")

    def test_email_goes_out_as_the_caller(self):
        ok = mock.Mock(status_code=200, json=lambda: {"success": True})
        with mock.patch("requests.post", return_value=ok) as post, mock.patch("email_service.send_qa_report") as direct:
            self.assertIn("successfully", ms.send_email_report("x@example.test", "s", "b", ctx=ctx("sqa_a")))
            self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer sqa_a")
            post.return_value = mock.Mock(status_code=403)
            self.error(ms.send_email_report("x@example.test", "s", "b", ctx=ctx("sqa_a")), "FORBIDDEN")
            direct.assert_not_called()


if __name__ == "__main__":
    unittest.main()
