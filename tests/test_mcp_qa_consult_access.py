"""QA Consult tools over MCP know who is calling (personal API key) and give only that person's projects.
No real database, AI, email or backend is touched."""
import asyncio
import inspect
import json
import os
import sys
import threading
import time
import unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

import mcp_server as ms  # noqa: E402
from orchestrator.state import QAState  # noqa: E402

A = "11111111-1111-4111-8111-111111111111"
B = "22222222-2222-4222-8222-222222222222"
# Both projects have the same name: a name must never lead to the one the caller may not see
PROJECTS = [{"id": B, "name": "Same", "project_code": "PB"}, {"id": A, "name": "Same", "project_code": "PA"}]
GROUPS = [{"group_name": "ga", "project_id": A, "project_code": "PA"},
          {"group_name": "gb", "project_id": B, "project_code": "PB"},
          {"group_name": "g0", "project_id": "", "project_code": ""}]
TX = {"1": (A, "PA"), "2": (B, "PB"), "3": (None, None)}   # 3 belongs to no project


def login(uid, projects, role="user", **kw):
    return {"user_id": uid, "user": f"u{uid}", "role": role, "allowed_projects": projects, "allowed_menus": ["qa_automate"],
            "must_change_password": False, "auth_type": "api_token", "scopes": "extension,mcp", **kw}


KEYS = {
    "sqa_a": login("7", [A]),
    "sqa_a2": login("9", ["pa"]),                 # another person with the same project, by code
    "sqa_none": login("5", []),
    "sqa_all": login("8", ["all"]),
    "sqa_admin": login("1", [], role="admin"),
    "sqa_ext": login("7", [A], scopes="extension"),
    "sqa_pwd": login("7", [A], must_change_password=True),
}


def ctx(key=None, header="authorization"):
    headers = {} if key is None else {header: f"Bearer {key}" if header == "authorization" else key}
    return SimpleNamespace(request_context=SimpleNamespace(request=SimpleNamespace(headers=headers)))


def call(tool, *args, key=None, **kw):
    out = tool(*args, ctx=ctx(key), **kw)
    return json.loads(asyncio.run(out) if inspect.isawaitable(out) else out)


def prepared(project_id, *_a, **_k):
    state = QAState(project_id=project_id, project_name="Same", doc_type="SRS", skill_instructions="", kb_context="",
                    prev_report_context="", original_text="doc", instruction="x")
    return {"state": state, "pages_list": [], "enriched_doc_content": "doc", "resolved_pid": project_id,
            "project_name": "Same", "project_code": "PA" if project_id == A else "PB", "is_explicit": True}


def fetch(project_id=None, filename=None, transaction_id=None, limit=10, full=False):
    return [{"transaction_id": t, "project_id": p, "project_code": c} for t, (p, c) in TX.items()
            if (not project_id or p == project_id) and (not transaction_id or t == transaction_id)]


TOOLS = {
    ms.list_projects: (), ms.list_groups: (), ms.get_project_context: (A,), ms.get_project_test_cases: (A,),
    ms.list_qa_transactions: (A,), ms.get_qa_transaction: ("1",), ms.qa_consult: (A, "doc"),
    ms.get_qa_consult_result: ("job",), ms.prepare_qa_consult: (A, "doc"),
    ms.submit_qa_consult_report: ("prep", "r", []), ms.submit_requirement_results: ("prep", [{"id": "R1"}]), ms.submit_exit_criteria_result: ("prep", [{"item_code": "1"}]),
    ms.evaluate_spectra_qa: ("doc", A),
}


class Base(unittest.TestCase):
    def setUp(self):
        ms._CLIENT_QA.clear()
        ms._QA_JOBS.clear()
        self.audit = mock.Mock(side_effect=lambda **kw: json.dumps(
            {"status": "SUCCESS", "transaction_id": "tx", "project_id": kw["project_id"]}))
        self.save = mock.Mock(return_value="tx")
        self.evaluator = mock.Mock(side_effect=lambda *a, **k: {
            "status": "PASSED", "items": [], "prompt": "p", "template_title": "t"})
        self.post = mock.Mock(return_value=mock.Mock(status_code=200, json=lambda: {"status": "PASS"}))
        self.cases = mock.Mock(side_effect=lambda pid, **k: (True, pid))
        for p in (
            mock.patch.dict(os.environ, {"SPECTRA_API_KEY": ""}),
            mock.patch("core.auth.decode_api_token", side_effect=lambda k: KEYS.get(k)),
            mock.patch("db_ingestion.get_db_connection", side_effect=AssertionError("real database")),
            mock.patch("db_ingestion.get_projects", side_effect=lambda: list(PROJECTS)),
            mock.patch("db_ingestion.get_qa_groups",
                       side_effect=lambda project_id=None: [g for g in GROUPS if project_id in (None, g["project_id"])]),
            mock.patch("db_ingestion.get_project_markdown_documents_summary", side_effect=lambda pid, **k: [pid]),
            mock.patch("db_ingestion.get_kb_feedback_memories", return_value=[]),
            mock.patch("db_ingestion.save_qa_transaction", self.save),
            mock.patch("agent_playwright_automation.get_or_extract_project_test_cases", self.cases),
            mock.patch("requests.post", self.post),
            mock.patch.object(ms, "_fetch_qa_transactions", side_effect=fetch),
            mock.patch.object(ms, "_qa_consult_context", side_effect=prepared),
            mock.patch.object(ms, "_qa_consult_impl", self.audit),
            mock.patch.object(ms, "_import_exit_evaluator", return_value=self.evaluator),
        ):
            p.start()
            self.addCleanup(p.stop)

    def denied(self, out, code="PROJECT_FORBIDDEN"):
        self.assertEqual((out["status"], out["code"]), ("ERROR", code), out)


class KeyTests(Base):
    def refused(self, key, code, word):
        for tool, args in TOOLS.items():
            with self.subTest(tool=tool.__name__):
                out = call(tool, *args, key=key)
                self.denied(out, code)
                self.assertIn(word, out["message"])
        for side_effect in (self.audit, self.save, self.evaluator, self.post, self.cases):
            side_effect.assert_not_called()

    def test_no_key(self):
        self.refused(None, "API_KEY_REQUIRED", "ต้องเชื่อมต่อ MCP ด้วย API Key ส่วนตัว")

    def test_other_token_is_not_a_personal_key(self):
        self.refused("eyJhbGciOi", "API_KEY_REQUIRED", "sqa_")

    def test_unknown_or_revoked_key(self):
        self.refused("sqa_revoked", "API_KEY_INVALID", "API Key ไม่ถูกต้อง")

    def test_key_without_mcp_scope(self):
        self.refused("sqa_ext", "INSUFFICIENT_TOKEN_SCOPE", "scope mcp")

    def test_password_change_required(self):
        self.refused("sqa_pwd", "PASSWORD_CHANGE_REQUIRED", "เปลี่ยนรหัสผ่าน")

    def test_server_env_key_is_only_for_stdio(self):
        with mock.patch.dict(os.environ, {"SPECTRA_API_KEY": "sqa_admin"}):
            self.denied(call(ms.list_projects), "API_KEY_REQUIRED")      # came over HTTP without a key
            self.assertEqual(len(json.loads(ms.list_projects())), 2)     # local stdio

    def test_x_api_key_header(self):
        self.assertEqual(len(json.loads(ms.list_projects(ctx=ctx("sqa_a", "x-api-key")))), 1)

    def test_clients_do_not_see_ctx_as_an_argument(self):
        tools = {t.name: t for t in asyncio.run(ms.mcp.list_tools())}
        for tool in TOOLS:
            self.assertNotIn("ctx", tools[tool.__name__].inputSchema["properties"])
            self.assertEqual(ms.mcp._tool_manager.get_tool(tool.__name__).context_kwarg, "ctx")


class ProjectTests(Base):
    def test_list_projects(self):
        for key, want in (("sqa_a", {A}), ("sqa_a2", {A}), ("sqa_none", set()), ("sqa_all", {A, B}), ("sqa_admin", {A, B})):
            self.assertEqual({p["id"] for p in call(ms.list_projects, key=key)}, want, key)

    def test_list_groups(self):
        names = lambda key, *a: [g["group_name"] for g in call(ms.list_groups, *a, key=key)]  # noqa: E731
        self.assertEqual(names("sqa_a"), ["ga"])
        self.assertEqual(names("sqa_a", "PA"), ["ga"])
        self.assertEqual(names("sqa_none"), [])
        self.assertEqual(names("sqa_admin"), ["ga", "gb", "g0"])
        self.denied(call(ms.list_groups, "PB", key="sqa_a"))

    def test_tools_that_take_a_project(self):
        for tool, args, got in (
            (ms.get_project_context, (), lambda o: o["project_id"]),
            (ms.get_project_test_cases, (), lambda o: o["data"]),
            (ms.list_qa_transactions, (), lambda o: o["transactions"][0]["project_id"]),
            (ms.qa_consult, ("doc",), lambda o: o["project_id"]),
            (ms.prepare_qa_consult, ("doc",), lambda o: o["project_id"]),
        ):
            with self.subTest(tool=tool.__name__):
                for ref in (A, "pa", "Same"):
                    self.assertEqual(got(call(tool, ref, *args, key="sqa_a")), A)
                for key in ("sqa_all", "sqa_admin"):
                    self.assertEqual(got(call(tool, B, *args, key=key)), B)
                for key, ref in (("sqa_a", B), ("sqa_a", "PB"), ("sqa_none", A), ("sqa_a", "nope"), ("sqa_a", ""),
                                 ("sqa_admin", "nope")):
                    self.denied(call(tool, ref, *args, key=key))

    def test_get_qa_transaction(self):
        self.assertEqual(call(ms.get_qa_transaction, "1", key="sqa_a")["project_id"], A)
        self.denied(call(ms.get_qa_transaction, "2", key="sqa_a"))
        self.denied(call(ms.get_qa_transaction, "3", key="sqa_a"))
        for tid in TX:
            self.assertEqual(call(ms.get_qa_transaction, tid, key="sqa_admin")["status"], "SUCCESS")
        self.assertEqual(call(ms.get_qa_transaction, "99", key="sqa_a")["status"], "NOT_FOUND")
        self.assertEqual(call(ms.get_qa_transaction, " ", key="sqa_admin")["status"], "ERROR")


class EvaluateTests(Base):
    def test_allowed_uses_the_callers_key(self):
        for key, ref, want in (("sqa_a", "PA", A), ("sqa_admin", "PB", B)):
            self.assertEqual(call(ms.evaluate_spectra_qa, "doc", ref, key=key)["status"], "PASS")
            sent = self.post.call_args.kwargs
            self.assertEqual((sent["json"]["project_id"], sent["headers"]["Authorization"]), (want, f"Bearer {key}"))

    def test_denied(self):
        self.denied(call(ms.evaluate_spectra_qa, "doc", "PB", key="sqa_a"))
        self.denied(call(ms.evaluate_spectra_qa, "doc", key="sqa_a"), "PROJECT_REQUIRED")
        self.post.assert_not_called()
        self.assertEqual(call(ms.evaluate_spectra_qa, "doc", key="sqa_admin")["status"], "PASS")

    def test_backend_refusal_is_not_worked_around(self):
        self.post.return_value = mock.Mock(status_code=403)
        with mock.patch("routes.exit_criteria.evaluate_document_exit_criteria") as direct:
            self.denied(call(ms.evaluate_spectra_qa, "doc", A, key="sqa_a"), "FORBIDDEN")
            direct.assert_not_called()

    def test_fallback_when_backend_is_down_keeps_the_project(self):
        self.post.side_effect = OSError("down")
        with mock.patch("routes.exit_criteria.evaluate_document_exit_criteria",
                        return_value={"status": "PASSED", "items": []}) as direct:
            self.assertEqual(call(ms.evaluate_spectra_qa, "doc", "PA", key="sqa_a")["status"], "PASS")
            self.assertEqual(direct.call_args.kwargs["project_id"], A)


class OwnerTests(Base):
    def setUp(self):
        super().setUp()
        allowed = mock.patch.dict(os.environ, {"MCP_QA_CONSULT_SERVER_AI": "true"})   # jobs exist only then
        allowed.start()
        self.addCleanup(allowed.stop)

    def test_job_only_for_its_owner(self):
        job = call(ms.qa_consult, A, "doc", key="sqa_a")["job_id"]
        self.assertEqual(call(ms.get_qa_consult_result, job, key="sqa_a")["status"], "SUCCESS")
        for key in ("sqa_a2", "sqa_all", "sqa_admin", "sqa_none"):
            self.assertEqual(call(ms.get_qa_consult_result, job, key=key)["status"], "NOT_FOUND", key)
        self.assertEqual(call(ms.get_qa_consult_result, call(ms.qa_consult, B, "doc", key="sqa_admin")["job_id"],
                              key="sqa_admin")["status"], "SUCCESS")

    def test_identical_document_is_shared_only_with_yourself(self):
        first = call(ms.qa_consult, A, "doc", key="sqa_a")
        self.assertEqual(call(ms.qa_consult, A, "doc", key="sqa_a")["job_id"], first["job_id"])
        other = call(ms.qa_consult, A, "doc", key="sqa_a2")
        self.assertNotEqual(other["job_id"], first["job_id"])
        self.assertNotIn("deduplicated", other)

    def test_losing_the_project_ends_access(self):
        job = call(ms.qa_consult, A, "doc", key="sqa_a")["job_id"]
        prep = call(ms.prepare_qa_consult, A, "doc", key="sqa_a")["prepare_id"]
        with mock.patch.dict(KEYS, {"sqa_a": login("7", [B])}):
            self.assertEqual(call(ms.get_qa_consult_result, job, key="sqa_a")["status"], "NOT_FOUND")
            self.assertIn("not found", call(ms.submit_qa_consult_report, prep, "r", [], key="sqa_a")["message"])

    def test_prepared_scan_only_for_its_owner(self):
        for owner, project in (("sqa_a", A), ("sqa_admin", B)):
            with self.subTest(owner=owner):
                self.save.reset_mock()
                prep = call(ms.prepare_qa_consult, project, "doc", key=owner)["prepare_id"]
                others = [k for k in ("sqa_a", "sqa_a2", "sqa_all", "sqa_admin") if k != owner]
                for key in others:
                    self.assertIn("not found", call(ms.submit_qa_consult_report, prep, "hack", [], key=key)["message"])
                self.assertIsNone(ms._CLIENT_QA[prep]["qa_report"])
                self.assertEqual(call(ms.submit_qa_consult_report, prep, "r", [], key=owner)["status"], "NEEDS_EXIT_CRITERIA")
                items = [{"item_code": "1", "status": "PASS"}]
                for key in others:
                    self.assertIn("not found", call(ms.submit_exit_criteria_result, prep, items, key=key)["message"])
                self.save.assert_not_called()
                self.assertEqual(call(ms.submit_exit_criteria_result, prep, items, key=owner)["status"], "SUCCESS")
                self.assertEqual(self.save.call_args.kwargs["project_id"], project)


class OverSseTests(Base):
    def test_each_client_is_known_by_its_own_header(self):
        """Real SSE server and clients: the key travels in the HTTP header to the tool."""
        import uvicorn
        from mcp import ClientSession
        from mcp.client.sse import sse_client
        server = uvicorn.Server(uvicorn.Config(ms.mcp.sse_app(), host="127.0.0.1", port=0, log_level="error"))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.05)
        self.assertTrue(server.started)
        port = server.servers[0].sockets[0].getsockname()[1]

        async def projects(key):
            headers = {"Authorization": f"Bearer {key}"} if key else {}
            async with sse_client(f"http://127.0.0.1:{port}/sse", headers=headers) as streams:
                async with ClientSession(*streams) as session:
                    await session.initialize()
                    return json.loads((await session.call_tool("list_projects", {})).content[0].text)

        try:
            self.assertEqual([p["id"] for p in asyncio.run(projects("sqa_a"))], [A])
            self.assertEqual(len(asyncio.run(projects("sqa_admin"))), 2)
            self.denied(asyncio.run(projects(None)), "API_KEY_REQUIRED")
        finally:
            server.should_exit = True
            thread.join(10)


if __name__ == "__main__":
    unittest.main()
