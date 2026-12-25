"""Who may read and change API collections and the traffic captured by the Chrome Extension."""
import io
import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
os.environ["SPECTRA_SKIP_STARTUP_DDL"] = "true"
os.environ["SPECTRA_SKIP_DB_AUTH_CHECK"] = "true"

import time  # noqa: E402

import core.auth as auth  # noqa: E402
from app import create_app  # noqa: E402
import routes.api_collections as routes  # noqa: E402

A, B = "11111111-1111-4111-8111-111111111111", "22222222-2222-4222-8222-222222222222"
COL_A, COL_B = "aaaaaaaa-1111-4111-8111-111111111111", "bbbbbbbb-2222-4222-8222-222222222222"
CODES = {A: "AUD-A", B: "AUD-B"}
MANAGER = ("get_project_api_collections", "get_project_all_endpoints", "save_api_collection", "append_endpoints_to_collection",
           "get_api_collection_by_id", "update_api_collection", "delete_api_collection", "test_api_connection", "sniff_endpoints_from_system")


class FakeDb:
    """Two projects with one collection each."""
    def cursor(self):
        return self

    def execute(self, sql, params=()):
        key = str(params[0]).lower() if params else ""
        self.row = None
        if "FROM project_api_collections c" in sql:
            pid = {COL_A: A, COL_B: B}.get(key)
            self.row = (pid, CODES[pid]) if pid else None
        elif "FROM projects" in sql:
            self.row = next(((p, c) for p, c in CODES.items() if key in (p, c.lower())), None)

    def fetchone(self):
        return self.row

    def close(self):
        pass


def login(projects, role="user"):
    token = auth.encode_jwt({"user_id": "x", "user": "t", "role": role, "allowed_menus": ["qa_performance"],
                             "allowed_projects": projects, "exp": int(time.time()) + 600})
    return {"Authorization": f"Bearer {token}"}


def requests_for(pid, col):
    """Every collection route, naming this project or collection."""
    ep = [{"method": "GET", "url": "/x"}]
    return [
        ("GET", f"/api/projects/{pid}/api-collections", {}),
        ("GET", f"/api/projects/{pid}/endpoints", {}),
        ("GET", f"/api/api-collections?project_id={pid}", {}),
        ("POST", "/api/api-collections/upload", {"data": {"project_id": pid, "file": (io.BytesIO(b"{}"), "a.json")}}),
        ("POST", "/api/api-collections", {"data": {"project_id": pid, "file": (io.BytesIO(b"{}"), "a.json")}}),
        ("POST", "/api/api-collections/manual", {"json": {"project_id": pid, "name": "n", "url": "/x"}}),
        ("POST", "/api/api-collections/sniff", {"json": {"project_id": pid, "target_url": "http://127.0.0.1:9"}}),
        ("POST", "/api/api-collections/save-sniffed", {"json": {"project_id": pid, "endpoints": ep}}),
        ("GET", f"/api/api-collections/{col}", {}),
        ("PUT", f"/api/api-collections/{col}", {"json": {"name": "n"}}),
        ("DELETE", f"/api/api-collections/{col}", {}),
        ("GET", f"/api/api-collections/{col}/export", {}),
        ("POST", f"/api/api-collections/{col}/test", {"json": {}}),
        ("POST", "/api/api-collections/test-direct", {"json": {"collection_id": col}}),
    ]


class Base(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()
        for target in [patch("db_ingestion.get_db_connection", FakeDb), patch.dict(os.environ, {"SPECTRA_ENFORCE_API_AUTH": "true"})]:
            target.start()
            self.addCleanup(target.stop)
        self.manager = {}
        for name in MANAGER:
            p = patch(f"api_collections_manager.{name}", return_value=(True, {}))
            self.manager[name] = p.start()
            self.addCleanup(p.stop)
        self.manager["test_api_connection"].return_value = {"success": True}
        self.manager["sniff_endpoints_from_system"].return_value = []
        self.manager["get_project_all_endpoints"].return_value = (True, [])

    def used(self):
        return [n for n, m in self.manager.items() if m.called]

    def check(self, pid, col, headers, status):
        for method, url, kw in requests_for(pid, col):
            with self.subTest(f"{method} {url}"):
                r = self.client.open(url, method=method, headers=headers, **kw)
                self.assertEqual(r.status_code, status, r.get_data(as_text=True)[:300])


class Collections(Base):
    def test_no_login(self):
        self.check(A, COL_A, {}, 401)
        self.assertEqual(self.used(), [])

    def test_other_project(self):
        self.check(B, COL_B, login([A]), 403)
        self.assertEqual(self.used(), [])

    def test_own_project(self):
        self.check(A, COL_A, login([A]), 200)

    def test_permission_by_project_code(self):
        self.check(A, COL_A, login(["aud-a"]), 200)

    def test_all_projects_and_admin(self):
        self.check(B, COL_B, login(["all"]), 200)
        self.check(B, COL_B, login([], role="admin"), 200)

    def test_own_project_does_not_open_a_foreign_collection(self):
        for path in ("manual", "save-sniffed"):
            r = self.client.post(f"/api/api-collections/{path}?project_id={A}", headers=login([A]), json={
                "project_id": A, "target_collection_id": COL_B, "name": "n", "url": "/x", "endpoints": [{"url": "/x"}]})
            self.assertEqual(r.status_code, 403)
        r = self.client.post(f"/api/api-collections/manual?project_id={A}", headers=login([A]), json={"project_id": B, "name": "n", "url": "/x"})
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.used(), [])

    def test_unknown_collection(self):
        self.assertEqual(self.client.get("/api/api-collections/nope", headers=login([A])).status_code, 404)

    def test_request_runner_works_without_a_project(self):
        r = self.client.post("/api/api-collections/test-direct", headers=login([A]), json={"url": "http://127.0.0.1:9"})
        self.assertEqual(r.status_code, 200)


class ExtensionTraffic(Base):
    READ = ("latest", "traffic", "sync-apis")

    def setUp(self):
        super().setUp()
        routes.LATEST_EXTENSION_SYNC, routes.PROJECT_EXTENSION_SYNCS = {}, {}
        self.assertEqual(self.sync(login([B])).status_code, 200)

    def sync(self, headers, pid=B):
        return self.client.post("/api/extension/sync-apis", headers=headers, json={"project_id": pid, "apis": [
            {"method": "GET", "url": "https://x.test/me", "curl": "curl -H 'Authorization: Bearer CAPTURED'"}]})

    def sync_with_key(self, projects, scopes, pid=B):
        """The way the extension calls: a personal API key."""
        owner = {"user_id": "7", "user": "t", "role": "user", "allowed_menus": [], "allowed_projects": projects,
                 "auth_type": "api_token", "scopes": scopes}
        with patch("core.auth.decode_api_token", side_effect=lambda k: owner if k == "sqa_good" else None):
            return self.sync({"X-API-Key": "sqa_good"}, pid).status_code, self.sync({"X-API-Key": "sqa_revoked"}, pid).status_code

    def read(self, headers, pid=None):
        for name in self.READ:
            yield self.client.get(f"/api/extension/{name}" + (f"?project_id={pid}" if pid else ""), headers=headers)

    def test_sync_needs_a_key_for_that_project(self):
        save = self.manager["save_api_collection"]
        save.reset_mock()
        self.assertEqual(self.sync({}).status_code, 401)
        self.assertEqual(self.sync(login([A])).status_code, 403)
        self.assertEqual(self.sync_with_key([A], "extension,mcp"), (403, 401))
        self.assertEqual(self.sync_with_key([B], "mcp"), (403, 401))
        for pid in ("1", "", None):  # never guess a project
            self.assertEqual(self.sync(login(["all"]), pid).status_code, 400)
        save.assert_not_called()
        self.assertEqual(self.sync_with_key([B], "extension"), (200, 401))
        self.assertEqual(save.call_args.kwargs["project_id"], B)

    def test_no_login_reads_and_clears_nothing(self):
        for pid in (None, A, B):
            for r in self.read({}, pid):
                self.assertEqual(r.status_code, 401)
                self.assertNotIn("CAPTURED", r.get_data(as_text=True))
        self.assertEqual(self.client.post("/api/extension/traffic/clear", json={}).status_code, 401)
        self.assertTrue(routes.LATEST_EXTENSION_SYNC)

    def test_other_project(self):
        for r in self.read(login([A]), B):
            self.assertEqual(r.status_code, 403)
        for pid in (None, A):  # the latest capture is used when a project has none: not across permissions
            for r in self.read(login([A]), pid):
                self.assertEqual((r.status_code, r.get_json()["apis"]), (200, []))
        for body in ({}, {"project_id": B}):
            self.assertEqual(self.client.post("/api/extension/traffic/clear", headers=login([A]), json=body).status_code, 403)
        self.assertTrue(routes.LATEST_EXTENSION_SYNC)

    def test_allowed(self):
        for headers, pid in ((login([B]), B), (login([B]), None), (login(["all"]), A)):
            for r in self.read(headers, pid):
                self.assertEqual((r.status_code, len(r.get_json()["apis"])), (200, 1))
        self.assertEqual(self.client.post("/api/extension/traffic/clear", headers=login([B]), json={"project_id": B}).status_code, 200)
        self.assertEqual((routes.LATEST_EXTENSION_SYNC, routes.PROJECT_EXTENSION_SYNCS), ({}, {}))


class ProjectList(Base):
    def test_only_with_a_login_and_only_allowed_projects(self):
        rows = [{"id": A, "project_code": "AUD-A"}, {"id": B, "project_code": "AUD-B"}]
        with patch("db_ingestion.get_projects", return_value=rows) as get:
            self.assertEqual(self.client.get("/api/projects").status_code, 401)
            get.assert_not_called()
            for headers, want in ((login([A]), [A]), (login([]), []), (login(["aud-b"]), [B]), (login(["all"]), [A, B]), (login([], role="admin"), [A, B])):
                r = self.client.get("/api/projects", headers=headers)
                self.assertEqual([p["id"] for p in r.get_json()["projects"]], want)


if __name__ == "__main__":
    unittest.main()
