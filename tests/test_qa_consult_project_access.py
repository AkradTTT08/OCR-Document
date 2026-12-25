"""QA Consult APIs give a user only the projects they are allowed. No database, AI or email is touched."""
import io
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from flask import Flask  # noqa: E402

from core import auth  # noqa: E402
from routes import exit_criteria as ec  # noqa: E402
from routes import qa_consult as qc  # noqa: E402

A = "11111111-1111-4111-8111-111111111111"
B = "22222222-2222-4222-8222-222222222222"
PROJECTS = {A: "PA", B: "PB"}
TX = {"1": A, "2": B, "3": None}  # 3 belongs to no project

USER_A = {"user_id": "7", "user": "a", "role": "user", "allowed_projects": [A]}
USER_CODE = dict(USER_A, allowed_projects=["pa"])
USER_NONE = dict(USER_A, allowed_projects=[])
USER_ALL = dict(USER_A, user_id="8", allowed_projects=["all"])
ADMIN = {"user_id": "1", "user": "root", "role": "admin", "allowed_projects": []}
MCP = {"user": "spectra_mcp_service", "role": "admin", "scope": "internal_mcp"}


class FakeDB:
    """Answers the permission lookups; records everything else."""

    def __init__(self):
        self.sql = []

    def __call__(self):
        return self

    cursor = __call__
    autocommit = False

    def execute(self, sql, params=()):
        sql = " ".join(sql.split())
        self.sql.append((sql, params))
        self.rows = []
        if sql.startswith("SELECT project_id, project_code FROM projects"):
            self.rows = [(p, c) for p, c in PROJECTS.items() if params[0].lower() in (p, c.lower())]
        elif sql.startswith("SELECT t.project_id, p.project_code FROM qa_transactions"):
            if params[0] in TX:
                self.rows = [(TX[params[0]], PROJECTS.get(TX[params[0]]))]
        elif sql.startswith("SELECT t.project_id, t.filename"):
            if params[0] in TX:
                p = TX[params[0]]
                self.rows = [(p, "d.pdf", "SRS", "text", "rep", [], "G", "SRS", PROJECTS.get(p), None)]

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def fetchall(self):
        return self.rows

    def commit(self): pass
    rollback = close = commit

    def wrote(self):
        return [s for s, _ in self.sql if s.split()[0] in ("UPDATE", "INSERT", "DELETE")]


class Base(unittest.TestCase):
    def setUp(self):
        self.db = FakeDB()
        app = Flask("t")
        app.register_blueprint(qc.bp)
        app.register_blueprint(ec.bp)
        self.http = app.test_client()
        self.calls = {}
        patches = [mock.patch("db_ingestion.get_db_connection", self.db), mock.patch("db_ingestion.init_qa_transactions")]
        for name, value in {"delete_qa_transaction": (True, "ok"), "delete_qa_group": (True, "ok"), "save_qa_group": (True, "ok"),
                            "get_qa_groups": [{"project_id": A, "project_code": "PA"}, {"project_id": B, "project_code": "PB"},
                                              {"project_id": "", "project_code": ""}]}.items():
            self.calls[name] = mock.MagicMock(return_value=value)
            patches.append(mock.patch(f"db_ingestion.{name}", self.calls[name]))
        self.evaluate = mock.MagicMock(return_value={"status": "PASSED"})
        patches.append(mock.patch.object(ec, "evaluate_document_exit_criteria", self.evaluate))
        patches.append(mock.patch("excel_report.generate_qa_excel", return_value="x.xlsx"))
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def call(self, who, method, url, **kw):
        # Every module resolves the login through this one function
        with mock.patch("core.project_access.resolve_request_auth", return_value=who), \
                mock.patch.object(qc, "resolve_request_auth", return_value=who), \
                mock.patch.object(auth, "resolve_request_auth", return_value=who):
            r = self.http.open(url, method=method, **kw)
            r.get_data()
            return r

    def status(self, *a, **kw):
        return self.call(*a, **kw).status_code


class SavedScans(Base):
    def test_transaction_routes(self):
        for method, url in (("GET", "/api/qa_consult/transaction/{}/pages"), ("DELETE", "/api/qa_transactions/{}"),
                            ("GET", "/api/qa_consult/page_image/{}/1"), ("GET", "/api/qa_report/download/QA_Report_d_{}.xlsx")):
            with self.subTest(url):
                for who, tx in ((USER_A, "2"), (USER_CODE, "2"), (USER_NONE, "1"), (USER_A, "3")):
                    self.assertEqual(self.status(who, method, url.format(tx)), 403, (who, tx))
                self.assertEqual(self.status(None, method, url.format("1")), 401)
                for who, tx in ((USER_A, "1"), (USER_CODE, "1"), (USER_ALL, "2"), (USER_ALL, "3"), (ADMIN, "2")):
                    self.assertNotIn(self.status(who, method, url.format(tx)), (401, 403), (who, tx))

    def test_requirement_sources(self):
        url = "/api/qa_consult/requirement_sources?filename=SRS.pdf&project_id="
        with mock.patch("requirement_check.load_requirements", return_value={"choices": [{"name": "a.pdf", "count": 1, "used": True}]}) as load:
            for who, project, code in ((None, A, 401), (USER_A, B, 403), (USER_NONE, A, 403)):
                self.assertEqual(self.status(who, "GET", url + project), code)
            load.assert_not_called()
            self.assertEqual(self.call(USER_A, "GET", url + A).get_json()["sources"][0]["name"], "a.pdf")

    def test_denied_delete_deletes_nothing(self):
        self.call(USER_A, "DELETE", "/api/qa_transactions/2")
        self.calls["delete_qa_transaction"].assert_not_called()

    def test_reevaluate(self):
        url = "/api/qa_consult/reevaluate_exit_criteria"
        # Naming an allowed project in the body does not open another project's scan
        for tx in ("2", "3"):
            self.assertEqual(self.status(USER_A, "POST", url, json={"transaction_id": tx, "project_id": A}), 403)
        self.assertEqual(self.status(USER_A, "POST", url, json={"project_id": B, "extracted_text": "x"}), 403)
        self.evaluate.assert_not_called()
        self.assertEqual(self.db.wrote(), [])
        self.assertEqual(self.status(USER_A, "POST", url, json={"transaction_id": "1"}), 200)
        self.assertEqual(self.status(ADMIN, "POST", url, json={"transaction_id": "2"}), 200)

    def test_list_is_filtered_in_sql(self):
        def query(who):
            self.db.sql.clear()
            self.assertEqual(self.status(who, "GET", "/api/qa_transactions"), 200)
            return self.db.sql[-1]
        sql, params = query(USER_A)
        self.assertIn("= ANY(%s)", sql)
        self.assertEqual(params, [[A], [A], 500])
        self.assertEqual(query(USER_NONE)[1], [[], [], 500])
        self.assertNotIn("WHERE", query(ADMIN)[0])
        self.assertNotIn("WHERE", query(USER_ALL)[0])


class Reports(Base):
    def test_no_lookup_by_similar_name(self):
        self.assertEqual(self.status(ADMIN, "GET", "/api/qa_report/download/QA_Report_nothing_like_it.xlsx"), 404)
        self.assertFalse([s for s, _ in self.db.sql if "ILIKE" in s])

    def test_names_without_a_scan(self):
        self.assertEqual(self.status(USER_A, "GET", "/api/qa_report/download/other.xlsx"), 403)
        self.assertEqual(self.status(USER_A, "GET", "/api/qa_report/download/QA_Report_d_0a1b2c3d.xlsx"), 404)

    def test_email_does_not_attach_another_projects_report(self):
        body = {"email": "x@example.invalid", "docType": "SRS", "filename": "d", "report": "r"}
        with mock.patch("email_service.send_qa_report_detailed", return_value=(True, "")) as send:
            denied = self.status(USER_A, "POST", "/api/qa_send_email", json=dict(body, excel_url="/api/qa_report/download/QA_Report_d_2.xlsx"))
            self.assertEqual(denied, 403)
            send.assert_not_called()
            ok = self.status(USER_A, "POST", "/api/qa_send_email", json=dict(body, excel_url="/api/qa_report/download/QA_Report_d_1.xlsx"))
            self.assertEqual(ok, 200)

    def test_page_image(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(qc, "_QA_CONSULT_PAGES_DIR", tmp):
            for key in ("1", "2", "tmp_0123456789ab"):
                Path(tmp, key).mkdir()
                Path(tmp, key, "page_1.jpg").write_bytes(b"jpg")
            get = lambda key: self.call(USER_A, "GET", f"/api/qa_consult/page_image/{key}/1")
            self.assertEqual(get("1").status_code, 200)
            self.assertEqual(get("2").status_code, 403)
            self.assertEqual(get("tmp_0123456789ab").status_code, 200)


class Groups(Base):
    def test_list(self):
        ids = lambda who: [g["project_id"] for g in self.call(who, "GET", "/api/qa_groups").get_json()["groups"]]
        self.assertEqual(ids(USER_A), [A])
        self.assertEqual(ids(USER_NONE), [])
        self.assertEqual(ids(ADMIN), [A, B, ""])

    def test_change(self):
        for method, url, fn in (("POST", "/api/qa_groups", "save_qa_group"), ("DELETE", "/api/qa_groups", "delete_qa_group"),
                                ("POST", "/api/qa_groups/delete", "delete_qa_group")):
            with self.subTest(url=url, method=method):
                fake = self.calls[fn]
                fake.reset_mock()
                for pid in (B, "PB", "unknown"):
                    self.assertEqual(self.status(USER_A, method, url, json={"project_id": pid, "group_name": "G"}), 403)
                fake.assert_not_called()
                self.assertEqual(self.status(USER_A, method, url, json={"project_id": "pa", "group_name": "G"}), 200)
                self.assertEqual(fake.call_args[0][0], A)


class GroupDeleteSql(unittest.TestCase):
    def test_leaves_rows_without_a_project(self):
        import db_ingestion
        db = FakeDB()
        with mock.patch.object(db_ingestion, "get_db_connection", db), mock.patch.object(db_ingestion, "init_qa_groups_table"), \
                mock.patch.object(db_ingestion, "init_qa_transactions"):
            db_ingestion.delete_qa_group(A, "G")
        self.assertEqual(len(db.wrote()), 2)
        self.assertFalse([s for s in db.wrote() if "IS NULL" in s])


class Scans(Base):
    def scan(self, who, project_id):
        form = {"file": (io.BytesIO(b"x"), "a.pdf"), "email": "x@example.invalid", "project_id": project_id}
        return self.call(who, "POST", "/api/qa_consult", data=form, content_type="multipart/form-data")

    def test_start(self):
        with mock.patch.object(qc, "ocr_pdf_bytes") as ocr, mock.patch("ocr_engine.ocr_pdf_bytes") as ocr2:
            self.assertEqual(self.scan(USER_A, B).status_code, 403)
            self.assertEqual(self.scan(USER_A, "").status_code, 400)
            self.assertEqual(self.scan(None, A).status_code, 401)
            ocr.assert_not_called()
            ocr2.assert_not_called()
        self.assertEqual(qc._ACTIVE_QA_CONSULT_CANCELS, {})

    def test_cancel_own_only(self):
        mine, mine2, other = threading.Event(), threading.Event(), threading.Event()
        with mock.patch.dict(qc._ACTIVE_QA_CONSULT_CANCELS, {("7", "s1"): mine, ("7", "s2"): mine2, ("8", "s3"): other}, clear=True):
            cancel = lambda body: self.call(USER_A, "POST", "/api/qa_consult/cancel", json=body).get_json()["cancelled"]
            self.assertFalse(cancel({"scan_id": "s3"}))
            self.assertTrue(cancel({"scan_id": "s1"}))
            self.assertFalse(mine2.is_set())
            self.assertTrue(cancel({}))
            self.assertTrue(mine2.is_set())
            self.assertFalse(other.is_set())

    def test_mcp_submit(self):
        projects = [{"id": A, "project_code": "PA", "name": "One"}, {"id": B, "project_code": "PB", "name": "Two"}]
        body = {"document_content": "x", "document_type": "SRS"}
        with mock.patch("db_ingestion.get_projects", return_value=projects), \
                mock.patch.object(qc, "evaluate_document_exit_criteria", self.evaluate):
            for pid, code in (("PB", 403), ("Two", 403), (None, 400)):
                self.assertEqual(self.status(USER_A, "POST", "/api/mcp/submit_document", json=dict(body, project_id=pid)), code)
            self.assertEqual(self.db.wrote(), [])
            self.evaluate.assert_not_called()
            # The MCP server's own token carries no project list and must keep working
            self.assertNotIn(self.status(MCP, "POST", "/api/mcp/submit_document", json=dict(body, project_id="PB")), (400, 401, 403))


class Templates(Base):
    def test_project_templates(self):
        self.assertEqual(self.status(USER_A, "GET", f"/api/exit-criteria/effective-preview?project_id={B}"), 403)
        self.db.sql.clear()
        self.assertEqual(self.status(USER_A, "GET", "/api/exit-criteria/templates"), 200)
        sql, params = self.db.sql[-1]
        self.assertIn("t.project_id IS NULL OR", sql)
        self.assertEqual(params, [[A], [A]])


if __name__ == "__main__":
    unittest.main()
