"""QA Performance: test data with many rows, made from a list of fields. No AI is needed to make the rows."""
from __future__ import annotations

import random
import re
import uuid
from datetime import date, timedelta
from typing import Any, Dict, List

from perf_script import MAX_COLUMNS, MAX_ROWS, _COLUMN_RE, ConfigError

KINDS = {
    "list": "ค่าที่กำหนดเอง (วนใช้ตามลำดับ)", "sequence": "เลข/รหัสเรียงลำดับ", "integer": "ตัวเลขจำนวนเต็ม",
    "decimal": "ตัวเลขทศนิยม", "text": "ข้อความ", "thai_name": "ชื่อ-นามสกุลไทย", "email": "อีเมล", "phone": "เบอร์โทร",
    "date": "วันที่", "boolean": "จริง/เท็จ", "uuid": "UUID",
}
_FIRST = ("สมชาย", "สมหญิง", "วิชัย", "กานดา", "ธนา", "พิมพ์ใจ", "อนุชา", "มาลี", "ประเสริฐ", "ศิริพร", "ณัฐพล", "จิราภรณ์")
_LAST = ("ใจดี", "รักไทย", "มั่นคง", "ศรีสุข", "ทองดี", "แสงทอง", "บุญมา", "วงศ์ใหญ่", "พงษ์พันธ์", "สุขสบาย")
_WORDS = ("ทดสอบ", "ข้อมูล", "รายการ", "สินค้า", "เอกสาร", "ระบบ", "ตัวอย่าง", "คำขอ")


def _num(value: Any, default: float, cast=float):
    try:
        return cast(float(value))
    except (TypeError, ValueError, OverflowError):
        return default


def clean_fields(raw: Any) -> List[dict]:
    fields, seen = [], set()
    for f in raw if isinstance(raw, list) else []:
        if not isinstance(f, dict):
            continue
        name = re.sub(r"\W+", "_", str(f.get("name") or "").strip(), flags=re.A)
        if not _COLUMN_RE.match(name) or not name.strip("_"):
            raise ConfigError(f"ชื่อคอลัมน์ไม่ถูกต้อง: {str(f.get('name'))[:40]} (ใช้ a-z, 0-9 และ _)")
        if name in seen:
            raise ConfigError(f"ชื่อคอลัมน์ซ้ำ: {name}")
        seen.add(name)
        kind = f.get("kind") if f.get("kind") in KINDS else "text"
        values = f.get("values")
        values = [v.strip() for v in re.split(r"[\n,]", values)] if isinstance(values, str) else [str(v).strip() for v in values or []]
        fields.append({"name": name, "kind": kind, "values": [v for v in values if v][:MAX_ROWS], "min": f.get("min"), "max": f.get("max"),
                       "prefix": str(f.get("prefix") or "")[:60], "note": str(f.get("note") or "")[:300],
                       "must_exist": bool(f.get("must_exist"))})
    if len(fields) > MAX_COLUMNS:
        raise ConfigError(f"ใช้ได้ไม่เกิน {MAX_COLUMNS} คอลัมน์")
    return fields


def generate(raw_fields: Any, count: Any, seed: Any = None) -> Dict[str, Any]:
    """{'columns', 'rows', 'fields'}. The same seed gives the same rows."""
    fields = clean_fields(raw_fields)
    if not fields:
        raise ConfigError("กรุณาเพิ่มคอลัมน์ข้อมูลอย่างน้อย 1 คอลัมน์")
    count = _num(count, 0, int)
    if not 1 <= count <= MAX_ROWS:
        raise ConfigError(f"จำนวนแถวต้องอยู่ระหว่าง 1 ถึง {MAX_ROWS:,}")
    for f in fields:
        if (f["kind"] == "list" or f["must_exist"]) and not f["values"]:
            raise ConfigError(f"คอลัมน์ {f['name']} ต้องใช้ค่าที่มีอยู่จริงในระบบที่ทดสอบ กรุณาใส่ค่าก่อนสร้างข้อมูล")
    rnd = random.Random(seed)

    def value(f: dict, i: int) -> str:
        kind, low, high = f["kind"], f["min"], f["max"]
        if f["values"] and (kind == "list" or f["must_exist"]):
            return f["values"][i % len(f["values"])]
        if kind == "sequence":
            return f"{f['prefix']}{_num(low, 1, int) + i}"
        if kind == "integer":
            a = _num(low, 1, int)
            return str(rnd.randint(a, max(a, _num(high, max(a, 100), int))))
        if kind == "decimal":
            a = _num(low, 1)
            return f"{rnd.uniform(a, max(a, _num(high, max(a, 1000)))):.2f}"
        if kind == "thai_name":
            return f"{rnd.choice(_FIRST)} {rnd.choice(_LAST)}"
        if kind == "email":  # example.com never belongs to a real person
            return f"{f['prefix'] or 'perf'}{i + 1}_{rnd.randrange(16 ** 4):04x}@example.com"
        if kind == "phone":
            return f"08{rnd.randrange(10 ** 8):08d}"
        if kind == "date":
            try:
                a, b = date.fromisoformat(str(low)[:10]), date.fromisoformat(str(high)[:10])
            except ValueError:
                b = date.today()
                a = b - timedelta(days=365)
            return (a + timedelta(days=rnd.randint(0, max(0, (b - a).days)))).isoformat()
        if kind == "boolean":
            return rnd.choice(("true", "false"))
        if kind == "uuid":
            return str(uuid.UUID(int=rnd.getrandbits(128), version=4))
        return f"{f['prefix'] or rnd.choice(_WORDS)} {i + 1}"

    return {"columns": [f["name"] for f in fields], "rows": [{f["name"]: value(f, i) for f in fields} for i in range(count)], "fields": fields}


def guess_field(name: str) -> dict:
    """A starting point when the AI gives none."""
    n = name.lower()
    rules = ((r"email|mail", {"kind": "email"}), (r"phone|mobile|tel", {"kind": "phone"}), (r"date|_at$|day", {"kind": "date"}),
             (r"(^|_)(id|code|no|uuid|key)$|id$", {"kind": "list", "must_exist": True}),
             (r"page", {"kind": "integer", "min": 1, "max": 5}), (r"limit|size", {"kind": "integer", "min": 10, "max": 50}),
             (r"qty|quantity|count|amount|total", {"kind": "integer", "min": 1, "max": 100}), (r"price|rate|weight", {"kind": "decimal"}),
             (r"^(is|has)_|enabled|active", {"kind": "boolean"}), (r"name", {"kind": "thai_name"}))
    return {"name": name, **next((dict(f) for pattern, f in rules if re.search(pattern, n)), {"kind": "text"})}
