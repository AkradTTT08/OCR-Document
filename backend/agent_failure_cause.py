"""
Why a Playwright test did not pass, in words a tester can act on: is it the system under test,
our test script, the test environment (slow / offline / session lost) or the test data?

Used by the live run window, the HTML report, the run history and the Test Case Excel export.
The rules read only what the run recorded (error message, failed step, notes, skip reason), so
they are a best guess: the label says how sure it is and what to do next.
"""

from __future__ import annotations

import re
from typing import Optional

SYSTEM, SCRIPT, ENVIRONMENT, DATA, SPEC, UNKNOWN = "system", "script", "environment", "data", "spec", "unknown"

WHO = {
    SYSTEM: ("🐞", "ระบบที่ทดสอบทำงานผิด"),
    SCRIPT: ("🛠", "สคริปต์ทดสอบต้องแก้"),
    ENVIRONMENT: ("🌐", "สภาพแวดล้อมการทดสอบ"),
    DATA: ("📋", "ข้อมูลทดสอบไม่พร้อม"),
    SPEC: ("📝", "รอ BA ยืนยัน Expected Result"),
    UNKNOWN: ("❓", "ยังสรุปไม่ได้"),
}

_ANSI = re.compile(r"\x1b\[[0-9;]*m")
_NET = re.compile(r"net::ERR_|ERR_INTERNET|ERR_NAME_NOT_RESOLVED|ECONNRESET|ECONNREFUSED|socket hang up|"
                  r"Target (page, context or browser|crashed)|browser has been closed|Browser closed", re.I)
_CODE = re.compile(r"\b(TypeError|ReferenceError|SyntaxError|RangeError)\b|is not a function|Cannot read propert|"
                   r"strict mode violation|resolved to \d+ elements|Unknown Test Data|ไม่มี Test Data ชื่อ", re.I)
_NAV_WAIT = re.compile(r"waitForURL|waiting for navigation|page\.goto: Timeout|net timeout|"
                       r"Test timeout of \d+ms exceeded|waitForLoadState", re.I)
_NOT_FOUND = re.compile(r"element\(s\) not found|waiting for (locator|getBy)|locator\.\w+: Timeout", re.I)
_ASSERT = re.compile(r"^\s*(Expected|Received)", re.M)
_LOGIN = re.compile(r"/login\b|ไปหน้า login|session (expired|หมดอายุ)|ไม่มีบัญชีทดสอบ", re.I)
_NO_FILE = re.compile(r"ENOENT: no such file or directory,? (?:open|stat|lstat|access) '([^']+)'", re.I)
_DATA = re.compile(r"Test Data|ข้อมูลทดสอบ|เกินกรอบ 48|ไม่มีรายการ|ไม่พบ(ข้อมูล|เอกสาร|รายการ)|ต้องใช้ RCN|ยังไม่พร้อม", re.I)


def _cause(who: str, explain: str, advice: str, sure: bool = True) -> dict:
    icon, label = WHO[who]
    return {"who": who, "icon": icon, "label": label, "explain": explain.strip(), "advice": advice, "sure": sure}


def _first_line(text: str) -> str:
    for line in _ANSI.sub("", text or "").splitlines():
        line = re.sub(r"^Error:\s*", "", line.strip())
        if line:
            return line[:300]
    return ""


_RECEIVED = re.compile(r"^\s*Received(?: string| value)?:\s*(.+)$", re.M)


def observed(test: dict) -> str:
    """What the system really showed or did, as the script recorded it: its evidence notes, else the
    value Playwright received in the failed check ('' when nothing was recorded)."""
    ev = [str(n.get("text") or "").strip() for n in test.get("notes") or [] if str(n.get("type", "")).lower() == "evidence"]
    ev = [e for e in ev if e]
    if ev:
        return " · ".join(ev[:2])[:600]
    m = _RECEIVED.search(_ANSI.sub("", str((test.get("error") or {}).get("message") or "")))
    if m:
        got = m.group(1).strip()
        return "ระบบไม่แสดงข้อความ (ค่าว่าง)" if got in ('""', "''") else f"ค่าที่ได้จริง: {got[:300]}"
    return ""


def classify(test: dict) -> Optional[dict]:
    """The cause of a test that did not pass; None when it passed or has not finished.
    For a case waiting on the BA (spec) or a system defect, 'actual' says what the system really did."""
    c = _classify(test)
    if c and c["who"] in (SPEC, SYSTEM):
        actual = observed(test)
        if actual:
            c["actual"] = actual
    return c


def _classify(test: dict) -> Optional[dict]:
    status = test.get("status")
    if status in ("passed", "flaky", "pending", "running", None):
        return None
    reason = str(test.get("reason") or "")
    if status == "not_ready":
        return _cause(DATA, f"ยังไม่มี Test Data จริงของข้อนี้ — {reason}".rstrip(" —"),
                      "เตรียม Test Data ใน Phase 3 แล้วรันใหม่")
    stuck = test.get("stuck") or {}
    stuck_text = f"ค้างที่ขั้น {stuck.get('n')}: {stuck.get('title')} (รอ {stuck.get('seconds')} วินาที)" if stuck else ""
    look = ("ดูภาพหน้าจอตอนค้าง — ถ้าระบบขึ้นข้อความ Error/ไม่สำเร็จไว้ แปลว่าขั้นก่อนหน้าไม่ผ่าน (ระบบหรือข้อมูล) "
            "แต่สคริปต์ไม่ได้ตรวจ ให้แก้สคริปต์ให้ตรวจผลขั้นนั้น · ถ้าหน้าจอปกติ แปลว่าสคริปต์รอสิ่งที่ไม่มีบนหน้าจอ ให้แก้ selector")
    if test.get("user_skipped"):
        return _cause(UNKNOWN, "ข้ามโดยผู้ใช้ระหว่างรัน — " + (stuck_text or "ไม่มีข้อมูลขั้นที่ค้าง"), look, sure=False)
    if status in ("skipped", "fixme"):
        text = re.sub(r"^BLOCKED:\s*", "", reason) or "สคริปต์ข้ามข้อนี้"
        who = ENVIRONMENT if (_LOGIN.search(text) or _NET.search(text)
                              or re.search(r"timeout|ไม่ตอบ|ไม่ว่าง|ล่ม|offline|เชื่อมต่อไม่ได้", text, re.I)) else DATA
        return _cause(who, f"ไม่ได้ทดสอบ — {text}", "เตรียมเงื่อนไขที่ข้อนี้ต้องการ แล้วรันใหม่ (ข้อนี้ไม่ได้ตรวจกับระบบ)")

    notes = test.get("notes") or []
    err = test.get("error") or {}
    msg = _ANSI.sub("", str(err.get("message") or ""))
    steps = test.get("steps") or []
    failed = next((s for s in steps if s.get("n") is not None and s.get("n") == err.get("step")), None) \
        or next((s for s in reversed(steps) if s.get("status") == "failed"), None) or {}
    title = str(failed.get("title") or "")
    named_check = failed.get("category") == "expect" and title and not title.startswith('Expect "')
    loc_file = str((err.get("location") or {}).get("file") or "")

    # A test that crashed before its check never saw the system's answer: its known-defect / BA note
    # does not apply, the crash is the cause
    missing = _NO_FILE.search(msg)
    if missing:
        name = missing.group(1).replace("\\", "/").split("/")[-1]
        where = "test-files" in missing.group(1)
        return _cause(DATA, f"ไม่มีไฟล์ {name} บนเครื่องที่รันสคริปต์" + (" (ไฟล์ทดสอบไม่ได้อยู่ใน git — เครื่อง/เซิร์ฟเวอร์อื่นจึงไม่มี)" if where else ""),
                      "อัปโหลดไฟล์ทดสอบนี้ใน Phase 3 (คลัง Test Case & Test Data Studio) บนเครื่องที่รัน แล้วรันใหม่" if where
                      else "ตรวจว่าไฟล์นี้มีอยู่บนเครื่องที่รัน แล้วรันใหม่")
    if _NET.search(msg):
        return _cause(ENVIRONMENT, "เชื่อมต่อระบบที่ทดสอบไม่ได้ หรือเบราว์เซอร์ถูกปิดระหว่างรัน — " + _first_line(msg),
                      "ตรวจอินเทอร์เน็ต/ระบบปลายทาง แล้วรันใหม่ ก่อนสรุปว่าไม่ผ่าน")
    if _LOGIN.search(msg):
        return _cause(ENVIRONMENT, "หลุดออกจากระบบระหว่างทดสอบ (เซสชันหมดหรือบัญชีเดียวกันถูก login จากที่อื่น)",
                      "อย่ารันพร้อมกันหลายชุดด้วยบัญชีทดสอบเดียวกัน แล้วรันใหม่")
    if _CODE.search(msg):
        return _cause(SCRIPT, "โค้ดหรือ selector ในสคริปต์ผิด — " + _first_line(msg),
                      f"แก้สคริปต์{' (' + loc_file.split('/')[-1] + ')' if loc_file else ''} แล้วรันใหม่")

    defect = next((str(n.get("text") or "") for n in notes if str(n.get("type", "")).lower() == "fail"), "")
    if defect.startswith("NEEDS CONFIRMATION:"):
        return _cause(SPEC, re.sub(r"^NEEDS CONFIRMATION:\s*", "", defect),
                      "ยังไม่นับเป็นข้อบกพร่องของระบบ — ให้ BA ยืนยันว่าระบบควรทำอย่างไร แล้วแก้ Test Case หรือแจ้งเป็นข้อบกพร่อง")
    if defect:
        return _cause(SYSTEM, re.sub(r"^KNOWN DEFECT:\s*", "", defect),
                      "เป็นข้อบกพร่องของระบบที่ยืนยันแล้ว — แจ้งทีมพัฒนา/ติดตามการแก้ไข")
    if named_check and _ASSERT.search(msg) and not _NOT_FOUND.search(msg):
        return _cause(SYSTEM, f"ระบบแสดงผลไม่ตรงกับที่ Test Case คาดไว้: {title}",
                      "ตรวจหน้าจอตอนเกิด Error — ถ้าระบบผิดจริง แจ้งเป็นข้อบกพร่อง")
    if named_check:
        return _cause(SYSTEM, f"ไม่พบสิ่งที่ระบบควรแสดง: {title}",
                      "ตรวจหน้าจอตอนเกิด Error — ถ้าระบบแสดงอยู่แต่หน้าตาเปลี่ยน ให้แก้สคริปต์แทน", sure=False)
    if re.match(r"^\s*Error:\s*[฀-๿]", msg) and _DATA.search(msg):
        return _cause(DATA, _first_line(msg), "เตรียมข้อมูลที่ข้อนี้ต้องใช้ (Phase 3) แล้วรันใหม่")
    if err.get("timed_out") and stuck_text:
        # the whole test ran out of time waiting in one step: most often an earlier step failed silently
        return _cause(UNKNOWN, "หมดเวลา — " + stuck_text, look, sure=False)
    if _NAV_WAIT.search(msg) or err.get("timed_out"):
        return _cause(ENVIRONMENT, "ระบบตอบช้าหรือหน้าไม่เปลี่ยนตามที่รอ — " + _first_line(msg),
                      "รันข้อนี้ซ้ำ ถ้ายังไม่ผ่านให้ดูหน้าจอตอนเกิด Error ว่าระบบแจ้งอะไร", sure=False)
    if _NOT_FOUND.search(msg):
        return _cause(SCRIPT, "หา element บนหน้าจอไม่เจอ — selector ในสคริปต์อาจไม่ตรงกับหน้าจอ (หรือหน้าจอระบบเปลี่ยน)",
                      "ดูหน้าจอตอนเกิด Error แล้วแก้ selector ในสคริปต์", sure=False)
    if re.match(r"^\s*Error:\s*[฀-๿]", msg):
        return _cause(SYSTEM, _first_line(msg), "ตรวจหน้าจอตอนเกิด Error เพื่อยืนยัน", sure=False)
    return _cause(UNKNOWN, _first_line(msg) or "ไม่มีรายละเอียด Error",
                  "ดู Error และหน้าจอตอนเกิด Error เพื่อหาสาเหตุ", sure=False)


def summarize(tests: list) -> dict:
    """{who: count} over the tests that failed."""
    out: dict = {}
    for t in tests or []:
        if t.get("status") == "failed":
            c = t.get("cause") or classify(t)
            if c:
                out[c["who"]] = out.get(c["who"], 0) + 1
    return out
