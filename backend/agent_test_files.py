"""
Test files made from a real import template (Phase 3 · ไฟล์ทดสอบ).

A tester uploads the system's own Excel import template once. Spectra reads its layout (header
row, the optional hint row, the sample row, and which sheet holds the main records and which
sheets refer to them by key) and writes test files from a "recipe":

  valid            complete rows that should import
  missing          one required-looking column left empty
  invalid          letters in a number column
  duplicate_key    the same key twice in the main sheet
  duplicate_child  the same child row twice under one key (e.g. one container twice in a B/L)

Keys (e.g. Master B/L numbers) get a new unique value every time the files are made, because
systems refuse to import numbers that already exist. Recipes are kept next to the specs in
test-file-recipes.json and every file is made again before each run (write_test_data_file), so
a suite can be run any number of times. Tests read the rows from the screen after the import
instead of hard-coding the keys; the keys of the last run are kept in the recipe for reference.
"""
from __future__ import annotations

import io
import json
import logging
import os
import re
import time
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)

RECIPES_FILE = "test-file-recipes.json"
MAX_RECIPES = 50
MAX_ROWS = 200
VARIANTS = {
    "valid": "ข้อมูลครบ (ควรนำเข้าได้)",
    "missing": "ขาดข้อมูลบังคับ 1 ช่อง",
    "invalid": "ค่าผิดรูปแบบ (ตัวอักษรในช่องตัวเลข)",
    "duplicate_key": "เลขอ้างอิงซ้ำกันในไฟล์",
    "duplicate_child": "รายการย่อยซ้ำภายใต้เลขอ้างอิงเดียวกัน",
}
_HINT_MARK_RE = re.compile(r"·|=|ห้าม|ต้อง|เช่น|บังคับ|\ban\.\.|\bn\.\.|UN/LOCODE|ISO", re.I)
_SKIP_SHEET_RE = re.compile(r"code\s*list|codelist|readme|อ่านก่อน|lookup|instruction|คู่มือ", re.I)
_NAME_COL_RE = re.compile(r"\bname\b|ชื่อ", re.I)


def _text(v) -> str:
    return "" if v is None else str(v).strip()


def _row_values(ws, r: int, width: int) -> list:
    return [ws.cell(row=r, column=c).value for c in range(1, width + 1)]


def _is_hint_row(values: list) -> bool:
    filled = [_text(v) for v in values if _text(v)]
    if not filled:
        return False
    hinty = sum(1 for v in filled if len(v) > 24 or _HINT_MARK_RE.search(v))
    return hinty * 2 >= len(filled)


def _analyze_sheet(ws) -> Optional[dict]:
    width = min(ws.max_column or 0, 200)
    if width < 2:
        return None
    for r in range(1, min(ws.max_row or 0, 15) + 1):
        vals = _row_values(ws, r, width)
        names = [_text(v) for v in vals]
        filled = [n for n in names if n]
        if len(filled) < 2 or any(not isinstance(v, str) for v in vals if v is not None):
            continue
        if sum(len(n) for n in filled) / len(filled) > 40:
            continue
        hint_row, sample_row = None, None
        for rr in range(r + 1, min(r + 4, ws.max_row or r) + 1):
            row = _row_values(ws, rr, width)
            if not any(_text(v) for v in row):
                continue
            if hint_row is None and sample_row is None and _is_hint_row(row) and rr < (ws.max_row or rr):
                nxt = _row_values(ws, rr + 1, width)
                if any(_text(v) for v in nxt):
                    hint_row = rr
                    continue
            sample_row = rr
            break
        if sample_row is None:
            continue
        last = max((i for i, n in enumerate(names) if n), default=-1) + 1
        hints = _row_values(ws, hint_row, width) if hint_row else [None] * width
        sample = _row_values(ws, sample_row, width)
        cols = [{"name": names[i], "hint": _text(hints[i]), "sample": sample[i],
                 "numeric": isinstance(sample[i], (int, float)) and not isinstance(sample[i], bool)}
                for i in range(last)]
        return {"name": ws.title, "header_row": r, "hint_row": hint_row, "sample_row": sample_row, "columns": cols}
    return None


def analyze_template(data: bytes) -> dict:
    """Layout of an .xlsx import template: data sheets, the main sheet, its key and child sheets."""
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(data))
    sheets = []
    for ws in wb.worksheets:
        if _SKIP_SHEET_RE.search(ws.title):
            continue
        info = _analyze_sheet(ws)
        if info:
            sheets.append(info)
    if not sheets:
        raise ValueError("ไม่พบชีตที่มีหัวคอลัมน์และแถวตัวอย่างในไฟล์นี้")
    headers = {s["name"]: [c["name"] for c in s["columns"]] for s in sheets}
    main, key = None, None
    for s in sorted(sheets, key=lambda s: -len(s["columns"])):
        first = s["columns"][0]["name"]
        if any(first in headers[o["name"]] for o in sheets if o is not s):
            main, key = s, first
            break
    if not main:
        main = max(sheets, key=lambda s: len(s["columns"]))
        key = main["columns"][0]["name"]
    children = [s["name"] for s in sheets if s is not main and key in headers[s["name"]]]
    for s in sheets:
        s["role"] = "main" if s is main else ("child" if s["name"] in children else "other")
    return {"sheets": sheets, "main": main["name"], "key": key, "children": children}


def default_column(layout: dict, variant: str) -> str:
    main = next(s for s in layout["sheets"] if s["name"] == layout["main"])
    cols = [c for c in main["columns"] if c["name"] != layout["key"] and _text(c["sample"])]
    if variant == "invalid":
        num = [c for c in cols if c["numeric"]]
        if not num:
            raise ValueError("แม่แบบนี้ไม่มีคอลัมน์ตัวเลขในแถวตัวอย่าง")
        return num[0]["name"]
    named = [c for c in cols if _NAME_COL_RE.search(c["name"])]
    return (named or cols)[0]["name"] if (named or cols) else ""


_last_tick = [0]


def _unique_prefix(prefix: str) -> str:
    """prefix + 6 base-36 digits of the time in tenths of a second; never the same twice in a process,
    so two files made in the same instant still get different keys."""
    stamp = ""
    tick = max(int(time.time() * 10), _last_tick[0] + 1)
    _last_tick[0] = tick
    n = tick % (36 ** 6)
    for _ in range(6):
        n, d = divmod(n, 36)
        stamp = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"[d] + stamp
    return re.sub(r"[^A-Za-z0-9]", "", prefix or "SQA")[:6].upper() + stamp


_CONTAINER_KEY_RE = re.compile(r"container\s*(no\.?|number)|เลขตู้", re.I)


def _iso_check_digit(code: str) -> str:
    """ISO 6346 check digit of a 10-character owner+serial (A=10 … Z=38, skipping multiples of 11)."""
    def val(c: str) -> int:
        if c.isdigit():
            return int(c)
        v = ord(c) - 55
        return v + (v - 1) // 10
    return str(sum(val(c) * (2 ** i) for i, c in enumerate(code)) % 11 % 10)


def _iso_containers(prefix: str, rows: int) -> list:
    """Container numbers with valid check digits: owner code from the prefix (3 letters + U),
    serials from the time so two files never repeat."""
    letters = re.sub(r"[^A-Z]", "", (prefix or "SQA").upper())
    owner = (letters + "SQA")[:3] + "U"
    tick = max(int(time.time() * 10), _last_tick[0] + 1)
    _last_tick[0] = tick + rows
    out = []
    for i in range(rows):
        code = owner + f"{(tick + i) % 1_000_000:06d}"
        out.append(code + _iso_check_digit(code))
    return out


def generate(data: bytes, variant: str, rows: int = 2, prefix: str = "SQA", column: str = "",
             overrides: Optional[dict] = None, keep_children: bool = False, clear_hint: bool = False,
             bad_rows: int = 1) -> tuple:
    """Make one test file from the template. Returns (xlsx bytes, keys used, column changed).

    clear_hint empties the template's description row under the headings: some screens read it as data."""
    import openpyxl
    if variant not in VARIANTS:
        raise ValueError("ไม่รู้จักชนิดไฟล์ " + str(variant))
    rows = max(1, min(int(rows or 1), MAX_ROWS))
    layout = analyze_template(data)
    wb = openpyxl.load_workbook(io.BytesIO(data))
    overrides = {str(k): v for k, v in (overrides or {}).items()}
    if variant in ("missing", "invalid"):
        column = column or default_column(layout, variant)
    by_name = {s["name"]: s for s in layout["sheets"]}
    main = by_name[layout["main"]]
    names = [c["name"] for c in main["columns"]]
    if column and column not in names:
        raise ValueError(f"ไม่มีคอลัมน์ {column} ในชีต {main['name']}")
    if _CONTAINER_KEY_RE.search(layout["key"] or ""):
        keys = _iso_containers(prefix, rows)      # the screens check the ISO 6346 check digit
    else:
        base = _unique_prefix(prefix)
        keys = [f"{base}{i + 1:03d}" for i in range(rows)]
    if variant == "duplicate_key":
        keys = [keys[0], keys[0]] + keys[1:max(1, rows - 1)]

    def write_rows(sheet: dict, records: list):
        ws = wb[sheet["name"]]
        width = len(sheet["columns"])
        for r in range(sheet["sample_row"], (ws.max_row or sheet["sample_row"]) + 1):
            for c in range(1, width + 1):
                ws.cell(row=r, column=c).value = None
        for i, rec in enumerate(records):
            for j, col in enumerate(sheet["columns"]):
                ws.cell(row=sheet["sample_row"] + i, column=j + 1).value = rec.get(col["name"])

    def record(sheet: dict, key: str) -> dict:
        rec = {c["name"]: c["sample"] for c in sheet["columns"]}
        for k, v in overrides.items():
            if k in rec:
                rec[k] = None if v in (None, "") else v
        rec[layout["key"]] = key
        return rec

    recs = [record(main, k) for k in keys]
    # missing/invalid break bad_rows rows, spread through the file (row 1 first)
    bad_rows = max(1, min(int(bad_rows or 1), len(recs)))
    for i in range(0, len(recs), max(1, len(recs) // bad_rows))[:bad_rows]:
        if variant == "missing":
            recs[i][column] = None
        elif variant == "invalid":
            recs[i][column] = "ABC"
    write_rows(main, recs)
    if clear_hint:
        for sheet in [main] + [by_name[c] for c in layout["children"]]:
            if sheet.get("hint_row"):
                ws = wb[sheet["name"]]
                for c in range(1, len(sheet["columns"]) + 1):
                    ws.cell(row=sheet["hint_row"], column=c).value = None
    for child in layout["children"]:
        sheet = by_name[child]
        if variant == "duplicate_child":
            write_rows(sheet, [record(sheet, keys[0]), record(sheet, keys[0])])
        elif keep_children:
            write_rows(sheet, [record(sheet, k) for k in keys])
        else:
            write_rows(sheet, [])
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue(), sorted(set(keys), key=keys.index), column


# ------------------------------------------------------------------------------------------
# Recipes kept with the project, made again before each run
# ------------------------------------------------------------------------------------------

def _recipes_path(project_id: str) -> str:
    from agent_test_data import project_tests_dir
    return os.path.join(project_tests_dir(project_id), RECIPES_FILE)


def list_recipes(project_id: str) -> list:
    try:
        with open(_recipes_path(project_id), encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def _write_recipes(project_id: str, recipes: list) -> None:
    path = _recipes_path(project_id)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(recipes, fh, ensure_ascii=False, indent=2)


def clean_recipe(r: dict) -> dict:
    from agent_test_data import safe_test_file_name
    if not isinstance(r, dict):
        raise ValueError("สูตรไฟล์ไม่ถูกต้อง")
    name = safe_test_file_name(r.get("name"))
    template = safe_test_file_name(r.get("template"))
    if not name.lower().endswith(".xlsx") or not template.lower().endswith(".xlsx"):
        raise ValueError("รองรับเฉพาะแม่แบบและไฟล์ .xlsx")
    if name == template:
        raise ValueError("ชื่อไฟล์ที่สร้างต้องไม่ซ้ำกับชื่อแม่แบบ")
    variant = str(r.get("variant") or "valid")
    if variant not in VARIANTS:
        raise ValueError("ไม่รู้จักชนิดไฟล์ " + variant)
    overrides = r.get("overrides") if isinstance(r.get("overrides"), dict) else {}
    overrides = {str(k)[:120]: ("" if v is None else str(v)[:200]) for k, v in list(overrides.items())[:60]}
    return {"name": name, "template": template, "variant": variant,
            "rows": max(1, min(int(r.get("rows") or 2), MAX_ROWS)),
            "prefix": re.sub(r"[^A-Za-z0-9]", "", str(r.get("prefix") or "SQA"))[:6] or "SQA",
            "column": str(r.get("column") or "")[:120], "overrides": overrides,
            "keep_children": bool(r.get("keep_children")), "clear_hint": bool(r.get("clear_hint")),
            "bad_rows": max(1, min(int(r.get("bad_rows") or 1), MAX_ROWS))}


def _make(project_id: str, recipe: dict) -> dict:
    from agent_test_data import _files_dir, save_test_file
    with open(os.path.join(_files_dir(project_id), recipe["template"]), "rb") as fh:
        data = fh.read()
    body, keys, column = generate(data, recipe["variant"], recipe["rows"], recipe["prefix"], recipe["column"],
                                  recipe["overrides"], recipe["keep_children"], recipe.get("clear_hint", False),
                                  recipe.get("bad_rows", 1))
    save_test_file(project_id, recipe["name"], body)
    return {**recipe, "column": column, "last_keys": keys, "made_at": datetime.now().astimezone().isoformat(timespec="seconds")}


def save_recipe(project_id: str, recipe: dict) -> dict:
    """Add or replace a recipe (by output name) and make its file now."""
    from agent_test_data import _files_dir
    r = clean_recipe(recipe)
    if not os.path.isfile(os.path.join(_files_dir(project_id), r["template"])):
        raise ValueError(f"ยังไม่มีแม่แบบ {r['template']} — อัปโหลดไฟล์แม่แบบก่อน")
    made = _make(project_id, r)
    recipes = [x for x in list_recipes(project_id) if x.get("name") != r["name"]]
    if len(recipes) >= MAX_RECIPES:
        raise ValueError(f"มีสูตรไฟล์ครบ {MAX_RECIPES} สูตรแล้ว")
    recipes.append(made)
    _write_recipes(project_id, recipes)
    return made


def delete_recipe(project_id: str, name: str, remove_file: bool = True) -> bool:
    from agent_test_data import delete_test_file
    recipes = list_recipes(project_id)
    kept = [x for x in recipes if x.get("name") != name]
    if len(kept) == len(recipes):
        return False
    _write_recipes(project_id, kept)
    if remove_file:
        try:
            delete_test_file(project_id, name)
        except ValueError:
            pass
    return True


def refresh_generated_files(project_id: str) -> list:
    """Make every recipe's file again with new keys (called before each run). Errors are logged
    per recipe and do not stop the others."""
    recipes, out, errors = list_recipes(project_id), [], []
    if not recipes:
        return []
    for r in recipes:
        try:
            out.append(_make(project_id, clean_recipe(r)))
        except Exception as e:
            logger.warning(f"Test file recipe {r.get('name')} not made: {e}")
            errors.append(r.get("name"))
            out.append(r)
    _write_recipes(project_id, out)
    return [r["name"] for r in out if r.get("name") not in errors]


def template_columns(project_id: str, template: str) -> dict:
    """Layout of an uploaded template, for the recipe form (columns of the main sheet etc.)."""
    from agent_test_data import _files_dir, safe_test_file_name
    with open(os.path.join(_files_dir(project_id), safe_test_file_name(template)), "rb") as fh:
        layout = analyze_template(fh.read())
    main = next(s for s in layout["sheets"] if s["name"] == layout["main"])
    return {"main": layout["main"], "key": layout["key"], "children": layout["children"],
            "columns": [{"name": c["name"], "hint": c["hint"], "sample": _text(c["sample"]), "numeric": c["numeric"]}
                        for c in main["columns"]],
            "default_missing": default_column(layout, "missing"),
            "default_invalid": next((c["name"] for c in main["columns"] if c["numeric"] and c["name"] != layout["key"]), ""),
            "variants": VARIANTS}
