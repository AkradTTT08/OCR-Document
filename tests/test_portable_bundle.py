import os
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

BACKEND = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend")
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import agent_portable_bundle as pb  # noqa: E402


class PortableBundleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.project_dir = os.path.join(self.tmp.name, "proj")
        os.makedirs(self.project_dir)
        with open(os.path.join(self.project_dir, "spectra_auth.ts"), "w", encoding="utf-8") as fh:
            fh.write("test.skip(!user, 'ตั้งค่า X ใน .env ของ backend ก่อนรัน');\n")
        with open(os.path.join(self.project_dir, "a_001.spec.ts"), "w", encoding="utf-8") as fh:
            fh.write("import { test } from '@playwright/test';\n")
        self.cache = os.path.join(self.tmp.name, "cache")
        patcher = mock.patch.object(pb, "BUNDLE_CACHE_DIR", self.cache)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.tmp.cleanup)

    def test_safe_values(self):
        self.assertEqual(pb.safe_bundle_name("69E / TIFFA", "x"), "69E-TIFFA")
        self.assertEqual(pb.safe_bundle_name("", "fallback"), "fallback")
        self.assertEqual(pb.safe_base_url("https://ezysuite-test.tiffaedi.com/"), "https://ezysuite-test.tiffaedi.com/")
        self.assertEqual(pb.safe_base_url("javascript:alert(1)"), "")
        self.assertEqual(pb.safe_base_url("https://x.com/a%0d%0aB"), "")

    def test_lite_package_contents_and_no_credentials(self):
        path, name = pb.build_bundle(self.project_dir, "pid-1234-5678", "lite", "69E", "https://t.example.com/")
        self.assertEqual(name, "spectra-tests-69E-lite.zip")
        with zipfile.ZipFile(path) as zf:
            names = set(zf.namelist())
            root = "spectra-tests-69E/"
            for f in ("tests/a_001.spec.ts", "tests/spectra_auth.ts", "playwright.config.ts", "package.json",
                      ".env", ".env.example", "README.txt", "run-tests.bat", "run-tests.sh"):
                self.assertIn(root + f, names)
            self.assertFalse(any("/runtime/" in n or "/node_modules/" in n for n in names))
            env = zf.read(root + ".env").decode()
            self.assertIn("SPECTRA_TEST_BASE_URL=https://t.example.com/", env)
            self.assertIn("SPECTRA_TEST_USERNAME=\r\n", env)
            self.assertIn("SPECTRA_TEST_PASSWORD=\r\n", env)
            bat = zf.read(root + "run-tests.bat")
            self.assertIn(b"\r\n", bat)
            self.assertNotIn(b"\r\r\n", bat)
            auth = zf.read(root + "tests/spectra_auth.ts").decode()
            self.assertIn("ของแพ็กเกจนี้", auth)
            readme = zf.read(root + "README.txt").decode("utf-8-sig")
            year = pb.date.today().year
            self.assertIn(f"ลิขสิทธิ์ © {year} Spectra QA สงวนลิขสิทธิ์", readme)
            self.assertIn(f"Copyright © {year} Spectra QA. All rights reserved.", readme)
            self.assertIn('"สร้างโดยระบบ Spectra QA"', readme)

    def test_package_runs_like_spectra_and_again(self):
        # the recipes let every run give the import files new keys; data files travel with the specs
        for name in ("test-data.json", "test-file-recipes.json", "other.json"):
            with open(os.path.join(self.project_dir, name), "w", encoding="utf-8") as fh:
                fh.write("[]")
        path, _ = pb.build_bundle(self.project_dir, "pid", "lite", "69E", "")
        with zipfile.ZipFile(path) as zf:
            names = set(zf.namelist())
            root = "spectra-tests-69E/"
            self.assertIn(root + "tests/test-data.json", names)
            self.assertIn(root + "tests/test-file-recipes.json", names)
            self.assertNotIn(root + "tests/other.json", names)
            config = zf.read(root + "playwright.config.ts").decode()
            self.assertIn("workers: 1", config)   # one test at a time, as in the Spectra QA run
            sh = zf.read(root + "run-tests.sh").decode()
            self.assertNotIn(". ./.env", sh)       # .env is read as text, never run as shell code
            self.assertIn("line%$'\\r'", sh)       # Windows line endings removed on macOS / Linux

    def test_cache_reused_until_specs_change(self):
        p1, _ = pb.build_bundle(self.project_dir, "pid", "lite", "69E", "")
        p2, _ = pb.build_bundle(self.project_dir, "pid", "lite", "69E", "")
        self.assertEqual(p1, p2)
        spec = os.path.join(self.project_dir, "a_001.spec.ts")
        with open(spec, "a", encoding="utf-8") as fh:
            fh.write("// changed\n")
        os.utime(spec, ns=(1, 2))
        p3, _ = pb.build_bundle(self.project_dir, "pid", "lite", "69E", "")
        self.assertNotEqual(p1, p3)
        self.assertFalse(os.path.exists(p1))

    def test_no_specs_and_unavailable_full(self):
        empty = os.path.join(self.tmp.name, "empty")
        os.makedirs(empty)
        with self.assertRaises(pb.BundleError):
            pb.build_bundle(empty, "pid", "lite")
        with mock.patch.object(pb, "full_bundle_status", return_value={"available": False, "reasons": ["no node"]}):
            with self.assertRaises(pb.BundleError) as ctx:
                pb.build_bundle(self.project_dir, "pid", "full")
            self.assertIn("no node", str(ctx.exception))
        with self.assertRaises(pb.BundleError):
            pb.build_bundle(self.project_dir, "pid", "other")


if __name__ == "__main__":
    unittest.main()
