"""QA Board Cards as a knowledge source for QA Research.

Loads board cards of one project (all, or a chosen set), turns them into a
grounded context block for the research LLM, and describes them as sources so
the UI can show which cards an answer drew on.
"""
import json
import logging
import re
import threading
import time
from typing import Any, Dict, Iterable, List, Optional, Tuple

logger = logging.getLogger(__name__)

MAX_CARDS = 60
MAX_CARD_CHARS = 5000
MAX_TOTAL_CHARS = 45000
DETAIL_BUDGET = 20000
INDEX_BUDGET = 40000
MAX_COMMENTS = 12
MAX_TEST_CASES = 20

_DEFAULT_COLUMNS = {
    "todo": "To Do",
    "in_progress": "In Progress",
    "testing": "Testing (Agent)",
    "done": "Done",
}


def _loads(val: Any, default: Any) -> Any:
    if val is None or val == "":
        return default
    if isinstance(val, (list, dict)):
        return val
    try:
        parsed = json.loads(val)
    except (TypeError, ValueError):
        return default
    return parsed if parsed is not None else default


def _clip(text: Any, limit: int) -> str:
    s = str(text or "").strip()
    if len(s) <= limit:
        return s
    return s[: max(0, limit - 1)].rstrip() + "…"


def card_ref(card: Dict[str, Any]) -> str:
    """Short, stable citation label for a card, e.g. ``TRL-12`` or the first 8 chars of its id."""
    ext = str(card.get("ext_card_id") or "").strip()
    if ext:
        return ext
    return str(card.get("card_id") or card.get("id") or "CARD")[:8]


def normalize_card_ids(raw: Any) -> List[str]:
    if not raw:
        return []
    if isinstance(raw, str):
        raw = [raw]
    out: List[str] = []
    seen = set()
    for v in raw if isinstance(raw, (list, tuple)) else []:
        s = str(v or "").strip()
        if s and s not in seen and len(s) <= 200:
            seen.add(s)
            out.append(s)
    return out[:MAX_CARDS]


def _column_titles(cursor, project_id: str) -> Dict[str, str]:
    titles = dict(_DEFAULT_COLUMNS)
    try:
        cursor.execute(
            "SELECT columns_json FROM board_integrations WHERE project_id = %s::uuid LIMIT 1;",
            (project_id,),
        )
        row = cursor.fetchone()
        for col in _loads(row[0] if row else None, []) or []:
            if isinstance(col, dict) and col.get("id") and col.get("title"):
                titles[str(col["id"])] = str(col["title"])
    except Exception as e:  # table may not exist yet
        logger.debug(f"No board columns for research: {e}")
        try:
            cursor.connection.rollback()
        except Exception:
            pass
    return titles


def _is_header(title: str, col_titles: Iterable[str]) -> bool:
    try:
        from routes.board_cards import is_header_card
    except Exception:
        return not (title or "").strip()
    return is_header_card(title, list(col_titles))


def row_to_card(row: Dict[str, Any], col_titles: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """Normalize a ``board_cards`` row (as a dict) into the card shape research uses."""
    col_titles = col_titles or _DEFAULT_COLUMNS
    status = str(row.get("status") or "todo")
    analysis = _loads(row.get("analyzed_test_cases_json"), {}) or {}
    test_cases = analysis.get("test_cases") if isinstance(analysis, dict) else None
    last_exec = _loads(row.get("last_execution_json"), {}) or {}
    return {
        "card_id": str(row.get("card_id") or ""),
        "ext_card_id": row.get("ext_card_id") or "",
        "raw_ext_id": str(row.get("raw_ext_id") or ""),
        "title": (row.get("title") or "").strip(),
        "description": row.get("description") or "",
        "status": status,
        "column": col_titles.get(status, status),
        "card_type": row.get("card_type") or "Feature",
        "priority": row.get("priority") or "Medium",
        "story_points": row.get("story_points") or "",
        "labels": [l for l in (_loads(row.get("labels_json"), []) or []) if isinstance(l, dict)],
        "members": [m for m in (_loads(row.get("members_json"), []) or []) if isinstance(m, dict)],
        "comments": [a for a in (_loads(row.get("actions_json"), []) or []) if isinstance(a, dict)],
        "test_cases": [t for t in (test_cases or []) if isinstance(t, dict)],
        "test_result": row.get("test_result") or "",
        "last_execution": last_exec if isinstance(last_exec, dict) else {},
    }


def load_project_cards(cursor, project_id: str, card_ids: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    """Return the project's board cards; restricted to ``card_ids`` when given (matched by
    card_id, ext_card_id or raw_ext_id, never outside ``project_id``)."""
    col_titles = _column_titles(cursor, project_id)
    params: List[Any] = [project_id]
    where = "project_id = %s::uuid"
    if card_ids:
        where += " AND (card_id::text = ANY(%s) OR ext_card_id = ANY(%s) OR raw_ext_id = ANY(%s))"
        params += [card_ids, card_ids, card_ids]
    try:
        cursor.execute(
            f"SELECT to_jsonb(bc) FROM board_cards bc WHERE {where} ORDER BY created_at DESC LIMIT %s;",
            (*params, MAX_CARDS if card_ids else 500),
        )
        rows = cursor.fetchall()
    except Exception as e:
        logger.warning(f"Could not load board cards for research: {e}")
        try:
            cursor.connection.rollback()
        except Exception:
            pass
        return []

    cards = []
    for (raw,) in rows:
        row = raw if isinstance(raw, dict) else _loads(raw, {})
        card = row_to_card(row, col_titles)
        if _is_header(card["title"], col_titles.values()):
            continue
        cards.append(card)
    return cards


LIVE_CACHE_TTL_SECONDS = 120
_live_cache: Dict[str, Any] = {}
_live_cache_lock = threading.Lock()


def _fetch_live_board(cursor, project_id: str) -> Tuple[List[Dict[str, Any]], Dict[str, str], str]:
    """Live Trello/GitHub cards as QA Board shows them, cached briefly so the picker and the
    following questions do not each call the provider. Returns (cards, column titles, error)."""
    now = time.time()
    with _live_cache_lock:
        hit = _live_cache.get(project_id)
        if hit and now - hit[0] < LIVE_CACHE_TTL_SECONDS:
            return hit[1], hit[2], ""
    try:
        from routes.board_cards import fetch_live_board_data
        ok, live_cards, columns, err, _provider = fetch_live_board_data(cursor, project_id)
        # fetch_live_board_data stores the board's columns on board_integrations
        cursor.connection.commit()
    except Exception as e:
        logger.warning(f"Live board fetch for research failed: {e}")
        try:
            cursor.connection.rollback()
        except Exception:
            pass
        return [], {}, str(e)
    if not ok:
        return [], {}, err or ""
    col_titles = {str(c["id"]): str(c["title"]) for c in (columns or []) if c.get("id") and c.get("title")}
    with _live_cache_lock:
        _live_cache[project_id] = (now, live_cards or [], col_titles)
    return live_cards or [], col_titles, ""


def _live_to_card(live: Dict[str, Any], col_titles: Dict[str, str]) -> Dict[str, Any]:
    status = str(live.get("status") or "todo")
    return {
        "card_id": str(live.get("saved_id") or live.get("raw_ext_id") or live.get("id") or ""),
        "ext_card_id": live.get("ext_card_id") or "",
        "raw_ext_id": str(live.get("raw_ext_id") or ""),
        "title": (live.get("title") or "").strip(),
        "description": live.get("description") or "",
        "status": status,
        "column": col_titles.get(status) or _DEFAULT_COLUMNS.get(status, status),
        "card_type": live.get("type") or "Feature",
        "priority": live.get("priority") or "Medium",
        "story_points": live.get("story_points") or "",
        "labels": [l for l in (live.get("labels") or []) if isinstance(l, dict)],
        "members": [m for m in (live.get("members") or []) if isinstance(m, dict)],
        "comments": [a for a in (live.get("actions") or []) if isinstance(a, dict)],
        "test_cases": [],
        "test_result": live.get("test_result") or "",
        "last_execution": {},
    }


def load_research_cards(
    cursor, project_id: str, card_ids: Optional[List[str]] = None, use_live: bool = True
) -> Tuple[List[Dict[str, Any]], str]:
    """Cards for QA Research: the live board (fresh title, status, assignees, comments) merged with
    cards saved in ``board_cards`` (linked test cases, last run). Saved cards that are no longer on
    the live board are kept. Restricted to ``card_ids`` when given. Returns (cards, live error)."""
    saved = load_project_cards(cursor, project_id)
    live_cards, col_titles, live_err = _fetch_live_board(cursor, project_id) if use_live else ([], {}, "")

    saved_by_key: Dict[str, Dict[str, Any]] = {}
    for s in saved:
        for key in (s["card_id"], s["ext_card_id"], s.get("raw_ext_id")):
            if key:
                saved_by_key[str(key)] = s

    merged: List[Dict[str, Any]] = []
    used_saved = set()
    for live in live_cards:
        card = _live_to_card(live, col_titles)
        match = next(
            (saved_by_key[k] for k in (card["card_id"], card["raw_ext_id"], card["ext_card_id"]) if k and k in saved_by_key),
            None,
        )
        if match:
            used_saved.add(match["card_id"])
            card["card_id"] = match["card_id"]
            card["test_cases"] = match["test_cases"]
            card["last_execution"] = match["last_execution"]
            card["test_result"] = card["test_result"] or match["test_result"]
            card["comments"] = card["comments"] or match["comments"]
        merged.append(card)
    merged.extend(s for s in saved if s["card_id"] not in used_saved)

    if card_ids:
        wanted = set(card_ids)
        merged = [
            c for c in merged
            if wanted.intersection({c["card_id"], c["ext_card_id"], c.get("raw_ext_id") or ""})
        ]
    return merged, live_err


def summarize_card(card: Dict[str, Any]) -> Dict[str, Any]:
    """Lightweight listing entry for the research card picker."""
    return {
        "card_id": card["card_id"],
        "ref": card_ref(card),
        "title": card["title"],
        "status": card["status"],
        "column": card["column"],
        "card_type": card["card_type"],
        "priority": card["priority"],
        "assignees": [m.get("name") or m.get("username") or "" for m in card["members"] if (m.get("name") or m.get("username"))],
        "comments_count": len(card["comments"]),
        "test_cases_count": len(card["test_cases"]),
    }


def format_card_block(card: Dict[str, Any]) -> str:
    ref = card_ref(card)
    labels = ", ".join(l.get("name", "") for l in card["labels"] if l.get("name")) or "-"
    members = ", ".join(
        (m.get("name") or m.get("username") or "") for m in card["members"] if (m.get("name") or m.get("username"))
    ) or "Unassigned"

    lines = [
        f"#### [การ์ด: {ref}] {card['title']}",
        f"- Card ID: {ref} | Type: {card['card_type']} | Priority: {card['priority']}"
        + (f" | Story Points: {card['story_points']}" if card["story_points"] else ""),
        f"- Status / Column: {card['column']}",
        f"- Assignees: {members}",
        f"- Labels: {labels}",
        "- Description:",
        _clip(card["description"], 2500) or "(ไม่มีรายละเอียด)",
    ]

    comments = card["comments"][-MAX_COMMENTS:]
    if comments:
        lines.append(f"- Comments ({len(card['comments'])} total, latest {len(comments)}):")
        for c in comments:
            text = _clip(c.get("text"), 400)
            if text:
                lines.append(f"  - {c.get('user_name') or 'User'} ({c.get('date') or ''}): {text}")

    tcs = card["test_cases"][:MAX_TEST_CASES]
    if tcs:
        lines.append(f"- Linked Test Cases ({len(card['test_cases'])}):")
        for tc in tcs:
            tid = tc.get("matched_tc_id") or tc.get("tc_id") or "TC"
            lines.append(
                f"  - {tid} [{tc.get('priority') or '-'}/{tc.get('category') or '-'}] {_clip(tc.get('title'), 160)}"
                f" → Expected: {_clip(tc.get('expected_result'), 200)}"
            )

    le = card["last_execution"]
    if le:
        summary = le.get("status") or le.get("result") or le.get("summary")
        if summary:
            lines.append(f"- Last Automation Run: {_clip(summary, 300)}")
    elif card["test_result"]:
        lines.append(f"- Last Test Result: {_clip(card['test_result'], 300)}")

    return _clip("\n".join(lines), MAX_CARD_CHARS)


def _query_terms(query: str) -> List[str]:
    terms = re.split(r"[\s,.;:!?()\[\]{}\"'`/\\|<>]+", (query or "").lower())
    return [t for t in terms if len(t) >= 2][:40]


def _relevance(card: Dict[str, Any], terms: List[str]) -> int:
    """Rough keyword overlap between the question and a card (title counts most)."""
    if not terms:
        return 0
    title = card["title"].lower()
    body = " ".join([
        card["description"] or "",
        " ".join(str(c.get("text") or "") for c in card["comments"]),
        " ".join(str(t.get("title") or "") for t in card["test_cases"]),
        card["column"] or "",
        " ".join(str(m.get("name") or "") for m in card["members"]),
    ]).lower()
    ref = card_ref(card).lower()
    score = 0
    for t in terms:
        if t == ref:
            score += 20
        if t in title:
            score += 5
        if t in body:
            score += 1
    return score


def format_card_index_line(card: Dict[str, Any]) -> str:
    members = ", ".join(
        (m.get("name") or m.get("username") or "") for m in card["members"] if (m.get("name") or m.get("username"))
    ) or "Unassigned"
    extras = []
    if card["comments"]:
        extras.append(f"💬{len(card['comments'])}")
    if card["test_cases"]:
        extras.append(f"TC{len(card['test_cases'])}")
    return (
        f"- [การ์ด: {card_ref(card)}] {_clip(card['title'], 60)} | {_clip(card['column'], 24)} | {members}"
        + (f" | {' '.join(extras)}" if extras else "")
    )


def _source(card: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "type": "board_card",
        "name": f"{card_ref(card)} · {_clip(card['title'], 48)}",
        "ref": card_ref(card),
        "category": card["column"],
    }


def build_cards_context(cards: List[Dict[str, Any]], all_cards: bool = False, query: str = "") -> Dict[str, Any]:
    """Build the prompt section and source list for the given cards.

    When every card fits in MAX_TOTAL_CHARS each one is given in full. Otherwise the cards most
    relevant to ``query`` get full detail (DETAIL_BUDGET) and every other card gets a one-line
    index entry (INDEX_BUDGET), so a board of hundreds of cards can still be asked about as a whole.
    Sources list the detailed cards first, most relevant first."""
    if not cards:
        return {"context_str": "", "sources": [], "cards_count": 0, "detailed_count": 0, "truncated": 0}

    blocks = [(c, format_card_block(c)) for c in cards]
    header = (
        f"### [QA BOARD CARDS ({len(cards)} cards{' — all cards in project' if all_cards else ' selected by user'})]\n"
        "ข้อมูลการ์ดจาก QA Board ของโครงการ — เมื่ออ้างอิงให้ใช้รูปแบบ `[การ์ด: <Card ID>]`"
    )

    if sum(len(b) + 2 for _, b in blocks) + len(header) <= MAX_TOTAL_CHARS:
        return {
            "context_str": "\n\n".join([header] + [b for _, b in blocks]),
            "sources": [_source(c) for c in cards],
            "cards_count": len(cards),
            "detailed_count": len(cards),
            "truncated": 0,
        }

    terms = _query_terms(query)
    order = sorted(range(len(blocks)), key=lambda i: (-_relevance(blocks[i][0], terms), i))
    detailed, used = [], 0
    for i in order:
        size = len(blocks[i][1]) + 2
        if used + size > DETAIL_BUDGET:
            if detailed:
                break
            continue
        detailed.append(i)
        used += size
    detailed_set = set(detailed)

    index_lines, index_ids, used, truncated = [], [], 0, 0
    for i, (card, _) in enumerate(blocks):
        if i in detailed_set:
            continue
        line = format_card_index_line(card)
        if used + len(line) + 1 > INDEX_BUDGET:
            truncated += 1
            continue
        index_lines.append(line)
        index_ids.append(i)
        used += len(line) + 1

    parts = [header, f"#### รายละเอียดเต็มของการ์ดที่เกี่ยวข้องกับคำถามมากที่สุด ({len(detailed)} ใบ)"]
    parts += [blocks[i][1] for i in detailed]
    if index_lines:
        parts.append(f"#### ดัชนีการ์ดอื่นๆ ({len(index_lines)} ใบ — สรุปบรรทัดเดียว: Card ID | ชื่อ | สถานะ | ประเภท/ความสำคัญ | ผู้รับผิดชอบ)")
        parts.append("\n".join(index_lines))
    if truncated:
        parts.append(f"(มีการ์ดอีก {truncated} ใบที่ไม่ได้ใส่ในบริบทเนื่องจากขนาดเกินกำหนด)")

    return {
        "context_str": "\n\n".join(parts),
        "sources": [_source(blocks[i][0]) for i in detailed + index_ids],
        "cards_count": len(cards) - truncated,
        "detailed_count": len(detailed),
        "truncated": truncated,
    }
