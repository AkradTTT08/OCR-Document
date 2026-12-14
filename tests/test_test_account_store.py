import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

with mock.patch("db_ingestion.get_db_connection", return_value=None):
    import test_account_store as tas

PID = "dc511db0-2b84-4cae-90f2-6f3ffebc9403"
KEY = {"SPECTRA_TEST_ACCOUNT_KEY": "unit-test-account-key-0123456789abcdef"}


def row(site, user, password, url=None):
    with mock.patch.dict(os.environ, KEY):
        enc = tas.encrypt_password(password) if password else ""
    return {"site": site, "site_url": url or f"https://{site}/", "username": user, "password_enc": enc,
            "updated_by": "", "updated_at": ""}


class TestAccountStoreTests(unittest.TestCase):
    def test_site_key(self):
        self.assertEqual(tas.site_key("https://EzySuite-Test.example.com/a?b=1"), "ezysuite-test.example.com")
        self.assertEqual(tas.site_key("ezysuite-test.example.com"), "ezysuite-test.example.com")
        self.assertEqual(tas.site_key("http://host.example.com:8443/x"), "host.example.com:8443")
        self.assertEqual(tas.site_key(""), "")

    def test_password_is_encrypted_and_needs_same_secret(self):
        with mock.patch.dict(os.environ, KEY):
            token = tas.encrypt_password("pw-123")
            self.assertNotIn("pw-123", token)
            self.assertEqual(tas.decrypt_password(token), "pw-123")
        with mock.patch.dict(os.environ, {"SPECTRA_TEST_ACCOUNT_KEY": "another-account-key-abcdefghijklmnop"}):
            self.assertEqual(tas.decrypt_password(token), "")

    def test_key_file_is_created_once_and_reused(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "sub", ".key")
            env = {"SPECTRA_TEST_ACCOUNT_KEY": "", "SPECTRA_TEST_ACCOUNT_KEY_FILE": path}
            with mock.patch.dict(os.environ, env):
                token = tas.encrypt_password("pw")
                first = open(path, encoding="utf-8").read()
                self.assertGreaterEqual(len(first), 32)
                self.assertEqual(tas.decrypt_password(token), "pw")
                self.assertEqual(open(path, encoding="utf-8").read(), first)

    def test_public_view_never_has_password(self):
        r = row("a.example.com", "qa_user", "pw")
        with mock.patch.object(tas, "_rows", return_value=[r]):
            acc = tas.get_account(PID, "https://a.example.com/login")
        self.assertEqual((acc["username"], acc["password_set"]), ("qa_user", True))
        self.assertNotIn("password_enc", acc)
        self.assertNotIn("password", acc)

    def test_fill_password_only_for_same_site_and_user(self):
        rows = [row("a.example.com", "qa_user", "pw")]
        with mock.patch.dict(os.environ, KEY), mock.patch.object(tas, "_rows", return_value=rows):
            self.assertEqual(tas.fill_password(PID, "https://a.example.com/", "qa_user", ""), ("qa_user", "pw"))
            self.assertEqual(tas.fill_password(PID, "https://a.example.com/", "", ""), ("qa_user", "pw"))
            self.assertEqual(tas.fill_password(PID, "https://a.example.com/", "other", ""), ("other", ""))
            self.assertEqual(tas.fill_password(PID, "https://b.example.com/", "qa_user", ""), ("qa_user", ""))
            self.assertEqual(tas.fill_password(PID, "https://a.example.com/", "qa_user", "typed"), ("qa_user", "typed"))

    def test_resolve_prefers_saved_then_env(self):
        env = dict(KEY, SPECTRA_TEST_USERNAME="env_user", SPECTRA_TEST_PASSWORD="env_pw", SPECTRA_TEST_BASE_URL="")
        rows = [row("a.example.com", "qa_user", "pw")]
        with mock.patch.dict(os.environ, env), mock.patch.object(tas, "_rows", return_value=rows):
            acc = tas.resolve(PID, "https://a.example.com/")
            self.assertEqual((acc["username"], acc["password"], acc["source"]), ("qa_user", "pw", "project"))
            other = tas.resolve(PID, "https://b.example.com/")
            self.assertEqual((other["username"], other["source"]), ("env_user", "env"))
            no_url = tas.resolve(PID, "")   # no URL known: the project's saved account
            self.assertEqual(no_url["username"], "qa_user")

    def test_apply_to_env_uses_url_in_helper(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "spectra_auth.ts"), "w", encoding="utf-8") as fh:
                fh.write("const BASE = process.env.SPECTRA_TEST_BASE_URL || 'https://a.example.com/';\n")
            env = {}
            with mock.patch.dict(os.environ, dict(KEY, SPECTRA_TEST_BASE_URL="")), \
                    mock.patch.object(tas, "_rows", return_value=[row("a.example.com", "qa_user", "pw")]):
                tas.apply_to_env(env, PID, d)
        self.assertEqual((env["SPECTRA_TEST_USERNAME"], env["SPECTRA_TEST_PASSWORD"]), ("qa_user", "pw"))

    def test_save_validates(self):
        with self.assertRaises(ValueError):
            tas.save_account(PID, "", "qa_user", "pw")
        with self.assertRaises(ValueError):
            tas.save_account(PID, "https://a.example.com/", "  ", "pw")


if __name__ == "__main__":
    unittest.main()
