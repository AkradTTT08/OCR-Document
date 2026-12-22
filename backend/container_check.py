"""ISO 6346 container numbers: find them in free text and check their check digit.

QA Research uses this so the AI gets a computed fact ("the check digit should be 3, not 4") instead of
guessing that a container number "may" be wrong.
"""
import re

# owner code (3 letters) + category (U, J or Z) + serial (6 digits) + check digit; spaces or a dash
# before the check digit are common in customer messages ("CSQU 305438-3")
_CONTAINER_RE = re.compile(r"(?<![A-Za-z0-9])([A-Za-z]{3}[UJZujz])\s?(\d{6})\s?-?\s?(\d)(?![A-Za-z0-9])")

# letter values skip multiples of 11
_LETTER_VALUES = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ",
                          (10, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 23, 24, 25, 26, 27, 28, 29, 30, 31,
                           32, 34, 35, 36, 37, 38)))


def check_digit(first10: str) -> int:
    """The ISO 6346 check digit of the first 10 characters (owner code, category, serial)."""
    s = first10.upper()
    if not re.fullmatch(r"[A-Z]{4}\d{6}", s):
        raise ValueError(f"not a container prefix: {first10!r}")
    total = sum((_LETTER_VALUES[c] if c.isalpha() else int(c)) * (2 ** i) for i, c in enumerate(s))
    return total % 11 % 10


def find_containers(text: str) -> list:
    """Each distinct container number in the text: number, given and expected check digit, valid."""
    out, seen = [], set()
    for m in _CONTAINER_RE.finditer(text or ""):
        prefix = (m.group(1) + m.group(2)).upper()
        number = prefix + m.group(3)
        if number in seen:
            continue
        seen.add(number)
        expected = check_digit(prefix)
        out.append({"number": number, "given": int(m.group(3)), "expected": expected,
                    "valid": int(m.group(3)) == expected, "corrected": prefix + str(expected)})
    return out


def context_section(text: str) -> str:
    """A context block for the AI, or '' when the text names no container number."""
    found = find_containers(text)
    if not found:
        return ""
    lines = ["### [ตรวจเลขตู้อัตโนมัติ (ISO 6346 Check Digit — คำนวณโดยระบบ ไม่ใช่ข้อมูลจากเอกสารโครงการ)]"]
    for c in found:
        if c["valid"]:
            lines.append(f"- {c['number']}: Check Digit ถูกต้อง (หลักสุดท้าย {c['given']})")
        else:
            lines.append(f"- {c['number']}: Check Digit ไม่ถูกต้อง — หลักสุดท้ายเป็น {c['given']} แต่ที่ถูกต้องคือ "
                         f"{c['expected']} — เลขตู้นี้ไม่ผ่านมาตรฐาน ISO 6346 (ถ้า 10 ตัวแรกถูก เลขที่ถูกคือ {c['corrected']} "
                         f"แต่อาจพิมพ์ผิดที่ตัวอื่นก็ได้ ต้องยืนยันกับเอกสารตู้จริง)")
    return "\n".join(lines)
