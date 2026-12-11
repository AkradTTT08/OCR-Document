"""
Requirement-driven Test Case workbook generation for Agent 6.

Why this exists: asking the model for the whole workbook in one response caps the
output (all modules + thinking must fit one reply), so it compressed every module to
a handful of cases and silently skipped requirements. Here the code owns coverage:

1. Extract every requirement ID from the SRS (FR / REQ / UR / SR, plus NFR; BR kept
   as referenced business rules).
2. One small "skeleton" call names the workbook, glossary and menu modules, and maps
   each requirement to a module. The code reconciles the mapping so every ID lands
   in exactly one module.
3. Test cases are generated per module in batches of a few requirements, each batch
   given the SRS passages that define those requirements, run in parallel.
4. Coverage is checked against the extracted IDs; missing ones get one gap-fill pass.
5. IDs, counts and estimated hours are computed by the code, not by the model.

The returned dict uses the same JSON schema Agent 6 already turns into Excel.
"""
from __future__ import annotations

import json
import logging
import bisect
import re
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, Dict, Iterable, List, Optional, Tuple

logger = logging.getLogger(__name__)

# Functional requirement IDs: FR-VS-01, FR01, REQ0001, REQ-12, UR-3, SR-AUTH-02 ...
# (\b before FR keeps "NFR-01" out of this set.)
FUNC_ID_RE = re.compile(r"\b(?:FR|REQ|UR|SR|IF)(?:[-_]?[A-Z]{1,8})?[-_]?\d{1,4}\b")   # IF = interface requirement
NFR_ID_RE = re.compile(r"\bNFR(?:[-_]?[A-Z]{1,8})?[-_]?\d{1,4}\b")
BR_ID_RE = re.compile(r"\bBR(?:[-_]?[A-Z]{1,8})?[-_]?\d{1,4}\b")
ANY_ID_RE = re.compile(FUNC_ID_RE.pattern + "|" + NFR_ID_RE.pattern + "|" + BR_ID_RE.pattern)
SECTION_START_RE = re.compile(r"^(?:#{1,6}\s|[ \t*|>_-]*(?:" + ANY_ID_RE.pattern + r"))", re.M)

BATCH_SIZE = 3            # requirements per generation call (small models write ~1-2k tokens per call)
MIN_CASES_FR = 5          # depth floor per functional requirement (at least one Negative)
MIN_CASES_NFR = 3         # depth floor per non-functional requirement
MAX_CASES_TARGET = 20     # cap on the per-requirement target taken from the coverage plan
TOPUP_ROUNDS = 2          # top-up passes for requirements still below their depth target
FLOW_SHEET = "Test Case E2E Flow"
FLOW_CODE = "E2E"
MIN_FLOWS_PER_MENU = 6    # end-to-end scenarios asked for per menu
FLOW_REQ_CAP = 2500       # chars of each requirement passage given to the flow pass
MAX_TOPUP_LIST = 15       # existing objectives / conditions listed per requirement in a top-up prompt
BLOCK_CAP = 12000         # max chars of SRS passage per requirement
OVERVIEW_CHARS = 6000     # SRS opening (scope, roles, glossary) given to every batch
RULE_CAP = 3000           # max chars per related business rule
MAX_WORKERS = 4
HOURS_PER_CASE = 0.25

TC_KEYS = [
    "Test Case ID", "Test Case Objective", "Test Step", "Test Data", "Test Type",
    "Expected Result", "Actual Result", "Status", "Remark", "Automate", "Req No.",
    "Platforms", "Updated By",
]


# ----------------------------------------------------------------------------
# Requirement extraction
# ----------------------------------------------------------------------------
def _ordered_unique(items: Iterable[str]) -> List[str]:
    seen, out = set(), []
    for it in items:
        if it not in seen:
            seen.add(it)
            out.append(it)
    return out


def extract_requirement_ids(texts: Iterable[str], extra_ids: Iterable[str] = ()) -> Dict[str, List[str]]:
    """Return {'functional': [...], 'nfr': [...], 'br': [...]} in order of first appearance."""
    func, nfr, br = [], [], []
    for t in texts:
        if not t:
            continue
        func.extend(m.group() for m in FUNC_ID_RE.finditer(t))
        nfr.extend(m.group() for m in NFR_ID_RE.finditer(t))
        br.extend(m.group() for m in BR_ID_RE.finditer(t))
    for code in extra_ids or ():
        code = str(code or "").strip()
        if FUNC_ID_RE.fullmatch(code):
            func.append(code)
        elif NFR_ID_RE.fullmatch(code):
            nfr.append(code)
    return {"functional": _ordered_unique(func), "nfr": _ordered_unique(nfr), "br": _ordered_unique(br)}


def requirement_blocks(text: str) -> Dict[str, str]:
    """
    Map each requirement ID to its defining SRS passage.

    An ID usually appears several times (table of contents, use-case table, the
    definition itself). The definition is the occurrence followed by the longest
    run of text before the next requirement ID, so that occurrence is kept.
    """
    if not text:
        return {}
    hits = list(ANY_ID_RE.finditer(text))
    # A section starts at a markdown heading or at a line that begins with an ID (optionally
    # after "#", "**", "|" ...), e.g. "### FR-VS-07 ..." or a "| BR-01 | ... |" table row.
    # IDs mentioned inside a line ("ตรวจตาม BR-05", "| ข้อกำหนด | FR-VS-07 |") stay part of
    # the passage they are in.
    starts = [m.start() for m in SECTION_START_RE.finditer(text)]
    best: Dict[str, Tuple[int, int, str]] = {}
    for m in hits:
        k = bisect.bisect_right(starts, m.start())
        end = starts[k] if k < len(starts) else len(text)
        block = text[m.start():min(end, m.start() + BLOCK_CAP)]
        # Prefer the occurrence that opens a section: a heading ("### FR-VS-07 ...") over a
        # row / line that starts with the ID ("| BR-05 | ..."), over an inline mention.
        line = text[text.rfind("\n", 0, m.start()) + 1:m.start()]
        if line.lstrip().startswith("#"):
            rank = 2
        elif re.fullmatch(r"[ \t*|>_-]*", line):
            rank = 1
        else:
            rank = 0
        key = (rank, len(block))
        if m.group() not in best or key > best[m.group()][:2]:
            best[m.group()] = (rank, len(block), block)
    return {rid: v[2] for rid, v in best.items()}


def requirement_titles(blocks: Dict[str, str], ids: Iterable[str]) -> Dict[str, str]:
    titles = {}
    for rid in ids:
        first_line = (blocks.get(rid) or rid).split("\n", 1)[0]
        titles[rid] = re.sub(r"\s+", " ", first_line).strip()[:120]
    return titles


def referenced_rules(blocks: Dict[str, str], req_ids: Iterable[str]) -> List[str]:
    refs = []
    for rid in req_ids:
        refs.extend(m.group() for m in BR_ID_RE.finditer(blocks.get(rid, "")))
    return _ordered_unique(refs)


# ----------------------------------------------------------------------------
# Module mapping
# ----------------------------------------------------------------------------
def id_prefix(req_id: str) -> str:
    """'FR-VS-07' -> 'FR-VS'; 'REQ0012' -> 'REQ'."""
    return re.sub(r"[-_]?\d+$", "", req_id)


def _sheet_title(name: str, used: set) -> str:
    base = re.sub(r"[\[\]\*\?/\\:]", " ", str(name or "Module")).strip()
    if not base.lower().startswith("test case"):
        base = f"Test Case {base}"
    base = re.sub(r"\s+", " ", base)[:31].strip()
    title, n = base, 2
    while title.lower() in used:
        title = f"{base[:27]}_{n}"
        n += 1
    used.add(title.lower())
    return title


def _short_code(name: str, fallback: str) -> str:
    m = re.search(r"\(([A-Z0-9]{2,10})\)", str(name or ""))
    if m:
        return m.group(1)
    letters = re.sub(r"[^A-Za-z0-9]", "", str(fallback or name or "MOD")).upper()
    return letters[:8] or "MOD"


def reconcile_modules(model_modules: Optional[list], functional_ids: List[str],
                      nfr_ids: List[str]) -> List[dict]:
    """Make sure every requirement ID belongs to exactly one module, keeping SRS order."""
    valid = set(functional_ids)
    modules: List[dict] = []
    assigned: Dict[str, int] = {}
    used_titles: set = set()

    for raw in model_modules or []:
        if not isinstance(raw, dict):
            continue
        ids = [r for r in (raw.get("req_ids") or []) if isinstance(r, str) and r in valid and r not in assigned]
        if not ids:
            continue
        name = raw.get("module_name") or raw.get("function_name") or raw.get("sheet_name") or "Module"
        mod = {
            "sheet_name": _sheet_title(raw.get("sheet_name") or name, used_titles),
            "module_name": raw.get("module_name") or name,
            "function_name": raw.get("function_name") or name,
            "short_code": (re.sub(r"[^A-Za-z0-9]", "", str(raw.get("short_code") or "")).upper()[:8]
                           or _short_code(raw.get("function_name") or name, id_prefix(ids[0]).split("-")[-1])),
            "req_ids": ids,
        }
        for r in ids:
            assigned[r] = len(modules)
        modules.append(mod)

    # Anything the model left out joins the module that holds its siblings (same prefix),
    # otherwise a new module per prefix.
    for rid in functional_ids:
        if rid in assigned:
            continue
        pfx = id_prefix(rid)
        target = next((i for r, i in assigned.items() if id_prefix(r) == pfx), None)
        if target is None:
            name = pfx
            modules.append({
                "sheet_name": _sheet_title(name, used_titles),
                "module_name": name,
                "function_name": name,
                "short_code": _short_code(name, pfx.split("-")[-1]),
                "req_ids": [],
            })
            target = len(modules) - 1
        modules[target]["req_ids"].append(rid)
        assigned[rid] = target

    order = {r: i for i, r in enumerate(functional_ids)}
    for mod in modules:
        mod["req_ids"].sort(key=lambda r: order.get(r, 1 << 30))
    modules.sort(key=lambda m: order.get(m["req_ids"][0], 1 << 30))

    if nfr_ids:
        modules.append({
            "sheet_name": _sheet_title("Test Case NFR", used_titles),
            "module_name": "Non-Functional Requirements",
            "function_name": "Performance / Security / Usability / Compatibility",
            "short_code": "NFR",
            "req_ids": list(nfr_ids),
        })
    for mod in modules:
        mod["req_range"] = mod["req_ids"][0] if len(mod["req_ids"]) == 1 else f"{mod['req_ids'][0]} - {mod['req_ids'][-1]}"
    return modules


# ----------------------------------------------------------------------------
# Model output handling
# ----------------------------------------------------------------------------
def parse_json_payload(text: str):
    if not text:
        return None
    t = text.strip()
    if "```json" in t:
        t = t.split("```json", 1)[1].split("```", 1)[0]
    elif t.startswith("```"):
        t = t.split("```", 1)[1].split("```", 1)[0]
    t = t.strip()
    try:
        return json.loads(t)
    except Exception:
        pass
    for pattern in (r"(\{[\s\S]*\})", r"(\[[\s\S]*\])"):
        m = re.search(pattern, t)
        if m:
            try:
                return json.loads(m.group(1))
            except Exception:
                continue
    return None


def _cases_from_payload(payload) -> List[dict]:
    if isinstance(payload, dict):
        payload = payload.get("test_cases") or payload.get("testCases") or []
    return [tc for tc in (payload or []) if isinstance(tc, dict)]


def _plan_from_payload(payload) -> Dict[str, List[str]]:
    """coverage_plan: [{"req": "FR-VS-07", "conditions": ["...", ...]}] -> {req: [conditions]}"""
    out: Dict[str, List[str]] = {}
    if not isinstance(payload, dict):
        return out
    for item in payload.get("coverage_plan") or []:
        if not isinstance(item, dict):
            continue
        m = ANY_ID_RE.search(str(item.get("req") or item.get("req_id") or ""))
        conds = item.get("conditions") or []
        if m and isinstance(conds, list):
            out.setdefault(m.group(), []).extend(str(c).strip() for c in conds if str(c).strip())
    return out


def primary_id(tc: dict) -> str:
    """The requirement a case belongs to: its first non-BR ID in Req No."""
    return next((i for i in ids_in_case(tc) if not BR_ID_RE.fullmatch(i)), "")


def _norm_text(text) -> str:
    text = re.sub(r"\((?:positive|negative)\)", "", str(text or "").lower())
    return re.sub(r"[\s!-/:-@\[-`{-~]+", "", text)


def _bigrams(text: str) -> set:
    t = _norm_text(text)
    return {t[i:i + 2] for i in range(len(t) - 1)} or {t}


def match_condition(text: str, conditions: List[str]) -> int:
    """Index of the planned condition a case cites (exact after normalising, else >=80% bigram overlap), or -1."""
    if not text or not conditions:
        return -1
    norm = _norm_text(text)
    for i, c in enumerate(conditions):
        if _norm_text(c) == norm:
            return i
    grams = _bigrams(text)
    best, best_i = 0.0, -1
    for i, c in enumerate(conditions):
        cg = _bigrams(c)
        score = len(grams & cg) / max(1, len(grams | cg))
        if score > best:
            best, best_i = score, i
    return best_i if best >= 0.8 else -1


def depth_target(req_id: str, conditions: List[str]) -> int:
    floor = MIN_CASES_NFR if NFR_ID_RE.fullmatch(req_id) else MIN_CASES_FR
    return min(max(floor, len(conditions)), max(floor, MAX_CASES_TARGET))


def ids_in_case(tc: dict) -> List[str]:
    text = " ".join(str(tc.get(k, "")) for k in ("Req No.", "Req No", "req_no", "Requirement"))
    return [m.group() for m in ANY_ID_RE.finditer(text)]


def covered_ids(cases: Iterable[dict]) -> set:
    out = set()
    for tc in cases:
        out.update(ids_in_case(tc))
    return out


def _normalise_case(tc: dict, updated_by: str) -> dict:
    out = {k: tc.get(k, "") for k in TC_KEYS}
    out["Actual Result"] = ""
    out["Status"] = ""
    out["Test Type"] = out["Test Type"] or "Positive"
    out["Automate"] = str(out["Automate"] or "TRUE").upper()
    out["Platforms"] = out["Platforms"] or "Web Application"
    out["Updated By"] = out["Updated By"] or updated_by
    return out


def order_and_number(cases: List[dict], req_ids: List[str], project_code: str, short_code: str) -> List[dict]:
    """Sort cases by the SRS order of their first requirement and assign unique IDs."""
    rank = {r: i for i, r in enumerate(req_ids)}

    def key(tc):
        ids = [rank[r] for r in ids_in_case(tc) if r in rank]
        return min(ids) if ids else 1 << 30

    ordered = sorted(cases, key=key)  # stable: keeps the model's order within a requirement
    prefix = f"{project_code}-{short_code}" if project_code else short_code
    for n, tc in enumerate(ordered, 1):
        tc["Test Case ID"] = f"{prefix}-{n:03d}"
    return ordered


# ----------------------------------------------------------------------------
# Prompts
# ----------------------------------------------------------------------------
def build_skeleton_prompt(*, project_name, project_code, doc_name, today_str, framework_header,
                          srs_menus_section, custom_prompt_section, titles: Dict[str, str],
                          functional_ids: List[str], srs_overview: str) -> str:
    req_lines = "\n".join(f"- {rid}: {titles.get(rid, '')}" for rid in functional_ids)
    return f"""
You are a Principal QA Architect preparing the structure of a System Testing Specification workbook
for Project '{project_name}' ({project_code}), document '{doc_name}', dated {today_str}.
Do NOT write test cases in this step. Only define the workbook header data and the module/sheet plan.

{framework_header}

{srs_menus_section}

{custom_prompt_section}

# SRS opening section (scope, roles, terms)
{srs_overview}

# Every functional requirement found in the SRS ({len(functional_ids)} items)
{req_lines}

# Rules
1. Create one module (one Excel sheet) per menu/screen of the SRS. Requirements that share an ID prefix
   (e.g. FR-VS-xx) normally belong to the same menu.
2. Put EVERY requirement ID listed above into exactly one module's "req_ids". Do not invent IDs.
3. "sheet_name" format: "Test Case <short menu code or name>" (max 31 characters).
4. "short_code": 2-8 uppercase letters for test case IDs (e.g. the menu code in the SRS).
5. Glossary: 8-25 important project terms/abbreviations with Thai definitions.
6. All descriptions in Thai (technical terms may stay in English).

# Output: strict JSON only
{{
  "workbook_info": {{"project_name": "{project_name}", "project_code": "{project_code}", "doc_name": "{doc_name}",
                     "author": "QA Team", "version": "1.0", "last_updated_date": "{today_str}",
                     "description": "<คำอธิบายเอกสารและขอบเขตการทดสอบ>"}},
  "change_history": [{{"date": "{today_str}", "version": "v1.0", "prepared_by": "QA Team", "detail": "<รายละเอียด>"}}],
  "glossary": [{{"term": "<คำศัพท์>", "definition": "<ความหมาย>"}}],
  "modules": [{{"sheet_name": "Test Case XXX", "short_code": "XXX", "module_name": "<Module>",
                "function_name": "<Function/เมนู>", "req_ids": ["<ID>", "<ID>"]}}]
}}
"""


def build_batch_prefix(*, project_name, project_code, srs_overview: str, framework_header: str,
                       exit_criteria_section: str, custom_prompt_section: str,
                       learned_rules_section: str, updated_by: str) -> str:
    """
    The part of every batch prompt that never changes. It comes first and is byte-identical
    across batches so Gemini's implicit context cache bills it at the cached rate.
    """
    return f"""
You are a Principal QA Architect writing detailed System Test Cases for Project '{project_name}' ({project_code}).
At the end of this prompt you get one menu and a few requirement IDs; write test cases ONLY for those.

{framework_header}

# Coverage rules (mandatory)
1. Every listed requirement gets its own test cases. "Req No." must contain that requirement ID
   (add related BR IDs too, e.g. "FR-VS-07, BR-05").
2. FIRST build "coverage_plan": for each requirement list EVERY separately verifiable condition in its SRS text:
   - each bullet / rule in Process (กฎการทำงาน), each acceptance criterion (AC1, AC2, ...), each output;
   - each main flow, option, role and direction (e.g. Inbound AND Outbound are two conditions);
   - each screen field, column, filter, button / action and its enabled / hidden state per status;
   - each mandatory field, format/length rule, invalid or duplicate value and error message (Negative);
   - each number, date, size, time window or count limit (Boundary: at, just below, just above);
   - each status / workflow transition (Draft -> Sent -> Accept / Reject / Cancel ...) and each role permission.
3. THEN write ONE test case per condition in the plan. Never merge several conditions into one case.
   Put the condition text, copied exactly from coverage_plan, in the case's "Condition" field.
   Every functional requirement gets at least 3 cases including at least one Negative case.
   Do not pad with duplicates.
4. "Test Step": at least 4 numbered steps separated by \\n: precondition / login, the real menu path,
   the exact screen, field and button names and values from the SRS, then the verification step.
5. "Test Data": concrete realistic values for this domain (IDs, names, dates, numbers, files).
6. "Expected Result": observable, verifiable outcome, quoting exact messages, formats, statuses and calculated values the SRS states.
7. "Remark": "Priority: High|Medium|Low" plus any precondition.
8. "Automate": "TRUE" when it can run as a UI/API automated test, else "FALSE".
9. Thai for Objective, Test Step, Test Data and Expected Result (technical terms may stay in English).
10. Use only behaviour described in the provided material. Never invent features of other systems.

{exit_criteria_section}

{learned_rules_section}

{custom_prompt_section}

# SRS opening section (scope, roles, terms)
{srs_overview}

# Output: strict JSON only
{{"coverage_plan": [{{"req": "<Requirement ID>", "conditions": ["<เงื่อนไขที่ต้องทดสอบ 1>", "<เงื่อนไข 2>"]}}],
 "test_cases": [
  {{"Test Case ID": "TBD", "Test Case Objective": "<วัตถุประสงค์>", "Test Step": "1. ...\\n2. ...\\n3. ...",
    "Test Data": "<ข้อมูลทดสอบ>", "Test Type": "Positive|Negative", "Expected Result": "<ผลที่คาดหวัง>",
    "Actual Result": "", "Status": "", "Remark": "Priority: High", "Automate": "TRUE",
    "Req No.": "<Requirement ID>", "Condition": "<เงื่อนไขจาก coverage_plan>", "Platforms": "Web Application", "Updated By": "{updated_by}"}}
]}}
"""


def build_batch_prompt(*, prefix: str, module: dict, batch_ids: List[str], blocks: Dict[str, str],
                       structured_reqs: List[dict], gap_fill: bool = False,
                       existing: Optional[Dict[str, List[str]]] = None,
                       planned: Optional[Dict[str, List[str]]] = None,
                       targets: Optional[Dict[str, int]] = None,
                       uncovered: Optional[Dict[str, List[str]]] = None,
                       required: Optional[Dict[str, List[str]]] = None) -> str:
    """Static prefix + the batch-specific material (menu, requirement passages, related rules)."""
    rule_ids = referenced_rules(blocks, batch_ids)
    req_text = "\n\n".join(
        f"## {rid}\n{blocks.get(rid) or '(ไม่พบเนื้อหาข้อกำหนดนี้ในเอกสาร ใช้ข้อมูลจาก Structured requirement records ด้านล่าง)'}"
        for rid in batch_ids)
    rule_text = "\n\n".join(f"## {bid}\n{blocks[bid][:RULE_CAP]}" for bid in rule_ids if bid in blocks)
    sr = [r for r in structured_reqs or [] if str(r.get("req_code", "")) in batch_ids]
    parts = [
        prefix,
        "# ===== THIS BATCH =====",
        f"Menu / sheet: {module['module_name']} - {module['function_name']} ({module['sheet_name']}).",
        f"Write test cases ONLY for these requirements: {', '.join(batch_ids)}.",
    ]
    if gap_fill:
        existing, planned, targets, uncovered = existing or {}, planned or {}, targets or {}, uncovered or {}
        empty = [r for r in batch_ids if not existing.get(r)]
        note = ["# TOP-UP PASS: these requirements do not yet have enough test cases."]
        if empty:
            note.append("NOTE: A previous pass produced NO test case for: " + ", ".join(empty) + ".")
        for rid in batch_ids:
            have = existing.get(rid) or []
            need = max(1, targets.get(rid, MIN_CASES_FR) - len(have))
            note.append(f"## {rid}: has {len(have)} case(s); write at least {need} NEW case(s).")
            if have:
                note.append("Already written (do NOT repeat these):")
                note += [f"- {o}" for o in have[:MAX_TOPUP_LIST]]
            todo = uncovered.get(rid) if rid in uncovered else planned.get(rid)
            if todo:
                note.append("Conditions NOT yet tested (write one case for each):")
                note += [f"- {c}" for c in todo[:MAX_TOPUP_LIST]]
            elif have:
                note.append("Every planned condition already has a case: find further conditions in the SRS text "
                            "(more Negative, Boundary, status, role or direction cases) and test those.")
        note.append("Return only the NEW cases, plus a coverage_plan listing only the NEW conditions you add.")
        parts.append("\n".join(note))
    own_required = {rid: (required or {}).get(rid) for rid in batch_ids if (required or {}).get(rid)}
    if own_required and not gap_fill:
        note = ["# CONDITIONS A QA REVIEWER FOUND MISSING (mandatory)",
                "A review of the previous version of this document found these conditions untested. "
                "Add each one to coverage_plan for its requirement, copied as written, and write one case for each. "
                "If the SRS text below contradicts a condition, follow the SRS and state that in the case's Remark."]
        for rid, conds in own_required.items():
            note.append(f"## {rid}")
            note += [f"- {c}" for c in conds]
        parts.append("\n".join(note))
    parts += ["# SRS definitions of the requirements to test", req_text]
    if rule_text:
        parts += ["# Related business rules", rule_text]
    if sr:
        parts += ["# Structured requirement records", json.dumps(sr, ensure_ascii=False, indent=2)]
    return "\n\n".join(parts) + "\n"


FLOW_FOCUS = {
    "main": "the main happy path from entering the menu, through every step / tab, to the final accepted status; "
            "each alternative path a user can choose (options, Import vs manual entry, each direction Inbound / Outbound); "
            "and search / filter / view / export flows that end in a verifiable result.",
    "exception": "every exception path: validation errors and fixing them, rejected / error responses then edit and "
                 "resend, amend after sending, cancel (single item and whole document), delete, time-limit and "
                 "permission restrictions, and hand-offs to / from the other menus listed below.",
}


def build_flow_prompt(*, prefix: str, module: dict, blocks: Dict[str, str], titles: Dict[str, str],
                      all_modules: List[dict], focus: str = "main") -> str:
    """Static prefix + end-to-end business-flow instructions for one menu."""
    own = module["req_ids"]
    req_text = "\n\n".join(f"## {rid}\n{(blocks.get(rid) or titles.get(rid) or '')[:FLOW_REQ_CAP]}" for rid in own)
    rule_ids = referenced_rules(blocks, own)
    rule_text = "\n\n".join(f"## {bid}\n{blocks[bid][:RULE_CAP]}" for bid in rule_ids if bid in blocks)
    others = "\n".join(
        f"- {m['sheet_name']} ({m['function_name']}): " + ", ".join(f"{r} {titles.get(r, '')}".strip() for r in m["req_ids"][:20])
        for m in all_modules if m is not module and m["short_code"] != "NFR")
    parts = [
        prefix,
        "# ===== THIS BATCH =====",
        "# END-TO-END FLOW PASS",
        f"Menu / sheet: {module['module_name']} - {module['function_name']} ({module['sheet_name']}).",
        f"Write test cases ONLY for these requirements: {', '.join(own)}.",
        "This pass replaces the per-requirement rule: write END-TO-END business flow scenarios, each chaining several "
        "requirements of this menu in the order a real user performs them. Cover:",
        f"- THIS CALL covers: {FLOW_FOCUS.get(focus, FLOW_FOCUS['main'])}",
        "- Follow the full status chain of each scenario (e.g. Draft -> Sent -> Accept, "
        "Draft -> Sent -> Reject -> Edit -> Resend -> Accept).",
        f"Write at least {MIN_FLOWS_PER_MENU} scenarios, more when the SRS has more flows. Each scenario has 8-15 numbered "
        "steps: every user action is its own step and every check (status, number format, message, enabled buttons) "
        "is its own step. Give concrete Test Data for every value entered. "
        "\"Test Case Objective\" starts with \"[E2E] \". "
        "\"Req No.\" lists EVERY requirement and business rule the scenario passes through. "
        "In coverage_plan use the menu name as \"req\" and list the flows you identified.",
        "# SRS definitions of this menu's requirements", req_text,
    ]
    if rule_text:
        parts += ["# Related business rules", rule_text]
    if others:
        parts += ["# Other menus in this system (for hand-offs)", others]
    return "\n\n".join(parts) + "\n"


# ----------------------------------------------------------------------------
# Orchestration
# ----------------------------------------------------------------------------
def _chunks(items: List[str], n: int) -> List[List[str]]:
    return [items[i:i + n] for i in range(0, len(items), n)]


def generate_test_case_workbook(
    *,
    call_model: Callable[[str, int], str],
    srs_texts: List[str],
    project_name: str,
    project_code: str,
    doc_name: str,
    today_str: str,
    framework_header: str = "",
    srs_menus_section: str = "",
    exit_criteria_section: str = "",
    custom_prompt_section: str = "",
    learned_rules_section: str = "",
    structured_reqs: Optional[List[dict]] = None,
    required_conditions: Optional[Dict[str, List[str]]] = None,
    fallback_context: str = "",
    updated_by: str = "QA Team",
    on_progress: Optional[Callable[[int, int, str], None]] = None,
    budget_ok: Optional[Callable[[], bool]] = None,
) -> Optional[dict]:
    """
    Build the Test Case workbook JSON. Returns None when no requirement IDs can be
    found, so the caller can fall back to the single-call generator.
    `call_model(prompt, max_output_tokens) -> str` performs one model call.
    `on_progress(done, total, message)` is called as model calls finish.
    `budget_ok()` is checked before each model call; when it returns False the remaining
    batches are skipped and their requirements are reported as uncovered.
    `fallback_context` is only searched for passages of requirements the SRS lacks; it is
    never sent whole.
    `required_conditions` ({req_id: [condition]}, e.g. gaps a reviewer selected in QA Automation
    Phase 2) are shown only to the batch that holds that requirement and are added to its
    coverage plan, so the top-up pass writes a case for any that are still missing.
    """
    required_conditions = {str(k): [str(c) for c in v if str(c).strip()]
                           for k, v in (required_conditions or {}).items() if v}
    budget_stopped = {"hit": False}

    def can_spend():
        if budget_ok is None or budget_ok():
            return True
        budget_stopped["hit"] = True
        return False
    def report(done, total, msg):
        if on_progress:
            try:
                on_progress(done, total, msg)
            except Exception:
                pass
    structured_reqs = structured_reqs or []
    ids = extract_requirement_ids(srs_texts, (r.get("req_code") for r in structured_reqs))
    functional, nfr = ids["functional"], ids["nfr"]
    if not functional and not nfr:
        logger.info("Test case generator: no requirement IDs found; using single-call fallback.")
        return None

    joined = "\n\n".join(t for t in srs_texts if t)
    blocks = requirement_blocks(joined)
    if fallback_context:
        for rid, block in requirement_blocks(fallback_context).items():
            blocks.setdefault(rid, block)
    srs_overview = joined[:OVERVIEW_CHARS]
    titles = requirement_titles(blocks, functional)
    logger.info(f"Test case generator: {len(functional)} functional, {len(nfr)} NFR, {len(ids['br'])} BR IDs.")

    # 1) Skeleton: workbook header + module plan
    skeleton = {}
    if functional:
        try:
            skeleton = parse_json_payload(call_model(build_skeleton_prompt(
                project_name=project_name, project_code=project_code, doc_name=doc_name, today_str=today_str,
                framework_header=framework_header, srs_menus_section=srs_menus_section,
                custom_prompt_section=custom_prompt_section, titles=titles,
                functional_ids=functional, srs_overview=srs_overview), 16384)) or {}
        except Exception as e:
            logger.warning(f"Test case skeleton call failed, grouping by ID prefix: {e}")
            skeleton = {}
    if not isinstance(skeleton, dict):
        skeleton = {}
    modules = reconcile_modules(skeleton.get("modules"), functional, nfr)
    flow_modules = [i for i, m in enumerate(modules) if m["short_code"] != "NFR"]
    n_batches = sum(len(_chunks(m["req_ids"], BATCH_SIZE)) for m in modules) + len(flow_modules) * 2
    # +1 skeleton, +1 reserve for the top-up passes
    progress = {"done": 1, "total": n_batches + 2}
    report(1, progress["total"], f"วางโครงสร้าง {len(modules)} เมนู / {len(functional) + len(nfr)} Requirement แล้ว")

    prefix = build_batch_prefix(
        project_name=project_name, project_code=project_code, srs_overview=srs_overview,
        framework_header=framework_header, exit_criteria_section=exit_criteria_section,
        custom_prompt_section=custom_prompt_section, learned_rules_section=learned_rules_section,
        updated_by=updated_by)

    cases_by_module: Dict[int, List[dict]] = {i: [] for i in range(len(modules))}
    plan: Dict[str, List[str]] = {}

    covered_conds: Dict[str, set] = {}

    def cases_for(m_idx: int, rid: str) -> List[dict]:
        return [tc for tc in cases_by_module[m_idx] if primary_id(tc) == rid]

    def uncovered_conditions(rid: str) -> List[str]:
        done = covered_conds.get(rid, set())
        return [c for i, c in enumerate(plan.get(rid, [])) if i not in done]

    def accept(m_idx: int, cases: List[dict], topup: bool) -> List[dict]:
        """Drop repeats: identical objective within a requirement, or (top-up) a condition already covered."""
        kept = []
        for tc in cases:
            rid = primary_id(tc)
            obj = _norm_text(tc.get("Test Case Objective"))
            if rid and obj and any(_norm_text(o.get("Test Case Objective")) == obj for o in cases_for(m_idx, rid) + kept
                                   if primary_id(o) == rid):
                continue
            ci = match_condition(str(tc.get("Condition", "")), plan.get(rid, []))
            if topup and ci >= 0 and ci in covered_conds.get(rid, set()):
                continue
            if ci >= 0:
                covered_conds.setdefault(rid, set()).add(ci)
            kept.append(tc)
        return kept

    def run_batch(job: Tuple[int, List[str], bool]) -> Tuple[int, List[dict], Dict[str, List[str]], bool]:
        m_idx, batch_ids, gap = job
        if not can_spend():
            return m_idx, [], {}, gap
        try:
            existing = targets = todo = None
            if gap:
                existing = {r: [str(tc.get("Test Case Objective", "")) for tc in cases_for(m_idx, r)] for r in batch_ids}
                targets = {r: depth_target(r, plan.get(r, [])) for r in batch_ids}
                todo = {r: uncovered_conditions(r) for r in batch_ids if plan.get(r)}
            text = call_model(build_batch_prompt(prefix=prefix, module=modules[m_idx], batch_ids=batch_ids,
                                                 blocks=blocks, structured_reqs=structured_reqs,
                                                 gap_fill=gap, existing=existing, planned=plan,
                                                 targets=targets, uncovered=todo if gap else None,
                                                 required=required_conditions), 65536)
            payload = parse_json_payload(text)
            return m_idx, _cases_from_payload(payload), _plan_from_payload(payload), gap
        except Exception as e:
            logger.warning(f"Test case batch {modules[m_idx]['sheet_name']} {batch_ids} failed: {e}")
            return m_idx, [], {}, gap

    flow_cases: Dict[int, List[dict]] = {i: [] for i in flow_modules}

    def run_flow(job: Tuple[int, str]) -> Tuple[int, List[dict]]:
        m_idx, focus = job
        if not can_spend():
            return m_idx, []
        try:
            text = call_model(build_flow_prompt(prefix=prefix, module=modules[m_idx], blocks=blocks,
                                                titles=titles, all_modules=modules, focus=focus), 65536)
            cases = _cases_from_payload(parse_json_payload(text))
            for tc in cases:
                obj = str(tc.get("Test Case Objective", "")).strip()
                if not obj.startswith("[E2E]"):
                    tc["Test Case Objective"] = f"[E2E] {obj}"
            return m_idx, cases
        except Exception as e:
            logger.warning(f"E2E flow batch {modules[m_idx]['sheet_name']} failed: {e}")
            return m_idx, []

    def run_jobs(jobs):
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
            for m_idx, cases, batch_plan, topup in pool.map(run_batch, jobs):
                for rid, conds in batch_plan.items():
                    if topup:   # top-up plans list NEW conditions: append those not already planned
                        known = plan.setdefault(rid, [])
                        known += [c for c in conds if match_condition(c, known) < 0]
                    elif len(conds) > len(plan.get(rid, [])):
                        plan[rid] = conds
                cases_by_module[m_idx].extend(accept(m_idx, cases, topup))
                progress["done"] += 1
                report(min(progress["done"], progress["total"] - 1), progress["total"],
                       f"เขียน Test Case แล้ว {progress['done'] - 1}/{n_batches} ชุด ({modules[m_idx]['sheet_name']})")

    # 2) Per-module batches
    run_jobs([(i, b, False) for i, m in enumerate(modules) for b in _chunks(m["req_ids"], BATCH_SIZE)])

    # Reviewer-required conditions join the plan, and get marked covered when a written case names
    # them, so the top-up pass below targets only the ones still missing.
    for rid, conds in required_conditions.items():
        known = plan.setdefault(rid, [])
        known += [c for c in conds if match_condition(c, known) < 0]
    for m_idx in cases_by_module:
        for tc in cases_by_module[m_idx]:
            rid = primary_id(tc)
            if rid in required_conditions:
                ci = match_condition(str(tc.get("Condition", "")), plan.get(rid, []))
                if ci >= 0:
                    covered_conds.setdefault(rid, set()).add(ci)

    # 2b) End-to-end business flows, one call per functional menu
    if flow_modules:
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
            for m_idx, cases in pool.map(run_flow, [(i, f) for i in flow_modules for f in FLOW_FOCUS]):
                seen = {_norm_text(tc.get("Test Case Objective")) for tc in flow_cases[m_idx]}
                flow_cases[m_idx] += [tc for tc in cases if _norm_text(tc.get("Test Case Objective")) not in seen]
                progress["done"] += 1
                report(min(progress["done"], progress["total"] - 1), progress["total"],
                       f"เขียน E2E Flow แล้ว ({modules[m_idx]['sheet_name']})")

    # 3) One top-up pass for requirements with fewer cases than their planned conditions
    #    (or the depth floor), including requirements that got no case at all.
    for round_no in range(1, TOPUP_ROUNDS + 1):
        gap_jobs = []
        for i, m in enumerate(modules):
            short = [r for r in m["req_ids"] if len(cases_for(i, r)) < depth_target(r, plan.get(r, []))]
            gap_jobs += [(i, b, True) for b in _chunks(short, BATCH_SIZE)]
        if not gap_jobs or not can_spend():
            break
        before = sum(len(v) for v in cases_by_module.values())
        progress["total"] = progress["done"] + len(gap_jobs) + 1
        report(progress["done"], progress["total"], f"กำลังเติม Test Case ให้ Requirement ที่ยังไม่ละเอียดพอ (รอบ {round_no})")
        logger.info(f"Test case generator: top-up round {round_no}: {sum(len(j[1]) for j in gap_jobs)} requirements below depth target.")
        run_jobs(gap_jobs)
        if sum(len(v) for v in cases_by_module.values()) == before:
            break   # the model added nothing; another round would not help

    report(progress["total"], progress["total"], "เขียน Test Case ครบทุก Requirement แล้ว")
    # 4) Assemble the workbook JSON (counts and hours computed here)
    sheets, summary, uncovered = [], [], []
    for i, m in enumerate(modules):
        cases = [_normalise_case(tc, updated_by) for tc in cases_by_module[i]]
        cases = order_and_number(cases, m["req_ids"], project_code, m["short_code"])
        miss = [r for r in m["req_ids"] if r not in covered_ids(cases)]
        uncovered += miss
        sheets.append({
            "sheet_name": m["sheet_name"], "module_name": m["module_name"],
            "function_name": m["function_name"], "req_range": m["req_range"], "test_cases": cases,
        })
        covered_n = len(m["req_ids"]) - len(miss)
        summary.append({
            "ref_no": str(i + 1), "module": m["module_name"], "function": m["function_name"],
            "pass_criteria": f"ผ่านเกณฑ์การทดสอบครบทุก Requirement ({m['req_range']}) ครอบคลุม {covered_n}/{len(m['req_ids'])} ข้อ",
            "remark": "-" if not miss else "ยังไม่มีเคสสำหรับ: " + ", ".join(miss),
            "tc_count": len(cases), "est_hours": round(len(cases) * HOURS_PER_CASE, 2),
        })

    flows = [tc for i in flow_modules for tc in flow_cases.get(i, [])]
    if flows:
        flows = [_normalise_case(tc, updated_by) for tc in flows]
        prefix_id = f"{project_code}-{FLOW_CODE}" if project_code else FLOW_CODE
        for n, tc in enumerate(flows, 1):
            tc["Test Case ID"] = f"{prefix_id}-{n:03d}"
        menus = ", ".join(modules[i]["function_name"] for i in flow_modules)
        sheets.append({
            "sheet_name": FLOW_SHEET, "module_name": "End-to-End Business Flow",
            "function_name": menus, "req_range": "E2E (หลาย Requirement ต่อ Scenario)", "test_cases": flows,
        })
        summary.append({
            "ref_no": str(len(summary) + 1), "module": "End-to-End Business Flow", "function": menus,
            "pass_criteria": "ผ่านทุก Scenario แบบ End-to-End ตั้งแต่สร้างรายการจนถึงสถานะสุดท้าย รวมทางเลือกและกรณีผิดพลาด",
            "remark": "-", "tc_count": len(flows), "est_hours": round(len(flows) * HOURS_PER_CASE * 2, 2),
        })

    total = sum(len(s["test_cases"]) for s in sheets)
    logger.info(f"Test case generator: {total} cases in {len(sheets)} sheets; uncovered={uncovered}")
    return {
        "workbook_info": skeleton.get("workbook_info") or {
            "project_name": project_name, "project_code": project_code, "doc_name": doc_name,
            "author": updated_by, "version": "1.0", "last_updated_date": today_str,
        },
        "change_history": skeleton.get("change_history") or [],
        "glossary": skeleton.get("glossary") or [],
        "execute_test_summary": summary,
        "test_case_sheets": sheets,
        "coverage": {
            "stopped_by_budget": budget_stopped["hit"],
            "requirements_total": len(functional) + len(nfr),
            "requirements_uncovered": uncovered,
            "business_rules_found": ids["br"],
        },
    }
