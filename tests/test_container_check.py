"""ISO 6346 container check digit used by QA Research."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from container_check import check_digit, context_section, find_containers  # noqa: E402


class CheckDigit(unittest.TestCase):
    def test_known_numbers(self):
        self.assertEqual(check_digit("CSQU305438"), 3)   # CSQU3054383, the standard's own example
        self.assertEqual(check_digit("MIEU476827"), 0)   # MIEU4768270, a real card in 69E

    def test_rejects_non_prefix(self):
        with self.assertRaises(ValueError):
            check_digit("CSQ1305438")


class FindContainers(unittest.TestCase):
    def test_wrong_digit_found_with_expected(self):
        [c] = find_containers('ระบบขึ้น "Invalid Container Number" ทั้งที่เลขตู้ CSQU3054384 ลูกค้ายืนยัน')
        self.assertEqual((c["number"], c["given"], c["expected"], c["valid"]), ("CSQU3054384", 4, 3, False))

    def test_spaced_dashed_lowercase_and_duplicates(self):
        found = find_containers("ตู้ csqu 305438-3 และ CSQU3054383 กับ MIEU4768270")
        self.assertEqual([c["number"] for c in found], ["CSQU3054383", "MIEU4768270"])
        self.assertTrue(all(c["valid"] for c in found))

    def test_ignores_other_codes(self):
        self.assertEqual(find_containers("FR-MM-07 RCN 23691203100000015 ABCD1234567X TC-001"), [])


class ContextSection(unittest.TestCase):
    def test_section_states_the_fact(self):
        text = context_section("เลขตู้ CSQU3054384")
        self.assertIn("ไม่ถูกต้อง", text)
        self.assertIn("ที่ถูกต้องคือ 3", text)

    def test_empty_without_containers(self):
        self.assertEqual(context_section("MMAN คืออะไร"), "")


if __name__ == "__main__":
    unittest.main()
