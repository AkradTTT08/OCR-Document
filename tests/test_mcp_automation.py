import asyncio
import json
import os
import sys
import unittest
from unittest import mock

BACKEND = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend")
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import mcp_automation as ma  # noqa: E402
from mcp.server.fastmcp import FastMCP  # noqa: E402

PID = "dc511db0-2b84-4cae-90f2-6f3ffebc9403"


class FakeResp:
    def __init__(self, status, data):
        self.status_code, self._data, self.ok, self.text = status, data, status < 400, json.dumps(data)

    def json(self):
        return self._data


def server():
    m = FastMCP("t")
    ma.register(m, lambda p: (PID, "69E", "x"))
    return m


def call(m, name, **args):
    res = asyncio.run(m.call_tool(name, args))
    blocks = res[0] if isinstance(res, tuple) else res
    return json.loads(blocks[0].text) if blocks[0].text.lstrip().startswith("{") else blocks[0].text


class McpAutomationTests(unittest.TestCase):
    def test_tools_are_registered(self):
        names = {t.name for t in asyncio.run(server().list_tools())}
        for n in ("automation_guide", "automation_list_scripts", "automation_test_data_status", "automation_find_test_data",
                  "automation_apply_test_data", "automation_run_tests", "automation_run_status",
                  "automation_failure_detail", "automation_read_script", "automation_edit_script", "automation_run_history"):
            self.assertIn(n, names)

    def test_needs_the_callers_own_api_key(self):
        with mock.patch.dict(os.environ, {"SPECTRA_API_KEY": ""}), mock.patch.object(ma.requests, "request") as req:
            out = call(server(), "automation_list_scripts", project_id=PID)
        self.assertEqual(out["status"], "ERROR")
        self.assertIn("API Key", out["message"])
        req.assert_not_called()

    def test_http_callers_never_get_the_servers_env_key(self):
        class Req:
            headers = {}
        class Ctx:
            class request_context:
                request = Req()
        with mock.patch.dict(os.environ, {"SPECTRA_API_KEY": "sqa_owner"}):
            self.assertEqual(ma._caller_key(Ctx()), "")
            Req.headers = {"authorization": "Bearer sqa_caller"}
            self.assertEqual(ma._caller_key(Ctx()), "sqa_caller")
            self.assertEqual(ma._caller_key(None), "sqa_owner")

    def test_run_sends_key_and_reports_failures_by_cause(self):
        job = {"job_id": "a" * 32, "status": "done", "files": [f"{PID}/x.spec.ts"], "state": {"tests": [
            {"tc_id": "T-1", "status": "passed", "title": "T-1: ok"},
            {"tc_id": "T-2", "status": "failed", "title": "T-2: bad", "file": "x.spec.ts", "line": 9,
             "error": {"message": "Error: x\nExpected: 1\nReceived: 2", "step": 3}, "steps": [{"n": 3, "title": "Click Save", "status": "failed"}],
             "cause": {"who": "script", "label": "สคริปต์", "sure": False, "explain": "e", "advice": "a"}}]}}
        calls = []

        def fake(method, url, **kw):
            calls.append((method, url, kw))
            return FakeResp(202 if method == "POST" else 200, job)
        with mock.patch.dict(os.environ, {"SPECTRA_API_KEY": "sqa_test"}), mock.patch.object(ma.requests, "request", side_effect=fake):
            out = call(server(), "automation_run_tests", project_id="69E", files=["x.spec.ts"], wait_seconds=1)
        self.assertEqual(calls[0][2]["headers"]["Authorization"], "Bearer sqa_test")
        self.assertEqual(calls[0][2]["json"]["files"], [f"{PID}/x.spec.ts"])
        self.assertEqual(out["failed_by_cause"], {"script": 1})
        self.assertEqual([t["tc_id"] for t in out["tests"]], ["T-2"])
        self.assertEqual(out["tests"][0]["failed_step"], "Click Save")

    def test_busy_run_is_reported_not_retried(self):
        with mock.patch.dict(os.environ, {"SPECTRA_API_KEY": "sqa_test"}), \
                mock.patch.object(ma.requests, "request", return_value=FakeResp(409, {"error": "busy", "running_job_id": "b" * 32})):
            out = call(server(), "automation_run_tests", project_id=PID, files=["x.spec.ts"])
        self.assertEqual(out["status"], "BUSY")

    def test_edit_refuses_to_weaken_checks(self):
        code = "test('a', async () => {\n  await expect(x).toHaveText('1');\n  await page.click('#a');\n});\n"
        suites = {"suites": [{"file_name": "x.spec.ts", "saved_path": f"{PID}/x.spec.ts", "code": code}]}
        saved = []

        def fake(method, url, **kw):
            if method == "POST":
                saved.append(kw["json"]["code"])
                return FakeResp(200, {"success": True})
            return FakeResp(200, suites)
        with mock.patch.dict(os.environ, {"SPECTRA_API_KEY": "sqa_test"}), mock.patch.object(ma.requests, "request", side_effect=fake):
            m = server()
            bad1 = call(m, "automation_edit_script", project_id=PID, file_name="x.spec.ts",
                        old_text="  await expect(x).toHaveText('1');\n", new_text="")
            bad2 = call(m, "automation_edit_script", project_id=PID, file_name="x.spec.ts",
                        old_text="test('a'", new_text="test.skip('a'")
            ok = call(m, "automation_edit_script", project_id=PID, file_name="x.spec.ts",
                      old_text="page.click('#a')", new_text="page.getByRole('button', { name: 'A' }).click()")
        self.assertEqual((bad1["status"], bad2["status"], ok["status"]), ("ERROR", "ERROR", "SUCCESS"))
        self.assertEqual(len(saved), 1)
        self.assertIn("getByRole", saved[0])
        self.assertEqual(ok["changed_at_line"], 3)


if __name__ == "__main__":
    unittest.main()
