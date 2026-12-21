"""Service for analyzing QA Board Cards against Knowledge Base (Test Cases & SRS) and upserting Test Cases back into KB."""
import json
import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

TESTCASE_CATEGORIES = frozenset({
    "TESTCASE", "TEST CASES", "TEST CASE", "TEST_CASE", "TEST PLAN", "TESTPLAN"
})

SRS_SPEC_CATEGORIES = frozenset({
    "SRS", "REQUIREMENT", "REQUIREMENTS", "REQ", "BRD", "DESIGN",
    "SPEC", "SPECIFICATION", "TOR/SOW", "TOR", "SOW", "USER MANUAL", "USERMANUAL"
})

_TC_FILENAME_RE = re.compile(r"(test[\s_\-]?case|testcase|test[\s_\-]?plan|tc[\s_\-]?\d)", re.IGNORECASE)
_SRS_FILENAME_RE = re.compile(r"(srs|requirement|req[\s_\-]|spec|brd|design|tor|sow|manual)", re.IGNORECASE)
_TC_ID_RE = re.compile(r"\b(TC[-_\s]?\d+[A-Za-z0-9\-]*)\b", re.IGNORECASE)


def _norm_cat(val: Optional[str]) -> str:
    return re.sub(r"\s+", " ", (val or "").strip()).upper()


def is_testcase_doc(doc_category: Optional[str], filename: Optional[str] = "") -> bool:
    if _norm_cat(doc_category) in TESTCASE_CATEGORIES:
        return True
    return bool(_TC_FILENAME_RE.search(filename or ""))


def is_srs_spec_doc(doc_category: Optional[str], filename: Optional[str] = "") -> bool:
    if _norm_cat(doc_category) in SRS_SPEC_CATEGORIES:
        return True
    return bool(_SRS_FILENAME_RE.search(filename or ""))


def _normalize_tc_id(tc_id: Optional[str]) -> str:
    if not tc_id:
        return ""
    cleaned = re.sub(r"[\s_]+", "-", str(tc_id).strip().upper())
    return cleaned


def _normalize_title(title: Optional[str]) -> str:
    if not title:
        return ""
    text = str(title).strip().lower()
    # Strip leading TC-xxx prefix if present inside title
    text = re.sub(r"^tc[-_\s]?\d+[a-z0-9\-]*[\s:\-–—]*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"[^\w\u0E00-\u0E7F]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _extract_highest_tc_number(texts: List[str]) -> int:
    highest = 0
    for txt in texts:
        if not txt:
            continue
        for m in re.finditer(r"\bTC[-_\s]?(\d+)\b", txt, flags=re.IGNORECASE):
            try:
                num = int(m.group(1))
                if num > highest:
                    highest = num
            except ValueError:
                pass
    return highest


def _strip_json_fences(raw_text: str) -> str:
    text = (raw_text or "").strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, flags=re.IGNORECASE)
    if fence_match:
        text = fence_match.group(1).strip()
    start_idx = text.find("{")
    end_idx = text.rfind("}")
    if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
        text = text[start_idx:end_idx + 1]
    # Remove trailing commas before } or ]
    text = re.sub(r",\s*([}\]])", r"\1", text)
    return text


def _parse_llm_json(raw_text: str) -> Dict[str, Any]:
    cleaned = _strip_json_fences(raw_text)
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
        if isinstance(parsed, list):
            return {"test_cases": parsed}
    except json.JSONDecodeError as e:
        logger.warning(f"Initial JSON parse failed ({e}); attempting fallback extraction.")
        # Try extracting test_cases array directly
        arr_match = re.search(r'"test_cases"\s*:\s*(\[[\s\S]*\])', cleaned)
        if arr_match:
            try:
                arr = json.loads(re.sub(r",\s*([}\]])", r"\1", arr_match.group(1)))
                return {"test_cases": arr}
            except Exception:
                pass
        raise ValueError(f"ไม่สามารถแปลงผลลัพธ์จาก AI เป็น JSON ได้: {e}") from e
    return {"test_cases": []}


def _normalize_labels(raw_labels: Any) -> List[str]:
    if not raw_labels:
        return []
    if isinstance(raw_labels, str):
        try:
            raw_labels = json.loads(raw_labels)
        except Exception:
            return [raw_labels.strip()] if raw_labels.strip() else []
    result = []
    if isinstance(raw_labels, list):
        for item in raw_labels:
            if isinstance(item, dict):
                name = (item.get("name") or item.get("label") or "").strip()
                if name:
                    result.append(name)
            elif isinstance(item, str) and item.strip():
                result.append(item.strip())
    return result


def _normalize_comments(raw_comments: Any) -> List[str]:
    if not raw_comments:
        return []
    if isinstance(raw_comments, str):
        try:
            raw_comments = json.loads(raw_comments)
        except Exception:
            return [raw_comments.strip()] if raw_comments.strip() else []
    result = []
    if isinstance(raw_comments, list):
        for item in raw_comments:
            if isinstance(item, dict):
                a_type = item.get("type", "commentCard")
                if a_type and a_type != "commentCard":
                    continue
                txt = (item.get("text") or item.get("comment") or "").strip()
                user = (item.get("user_name") or item.get("author") or "").strip()
                if txt:
                    result.append(f"{user}: {txt}" if user else txt)
            elif isinstance(item, str) and item.strip():
                result.append(item.strip())
    return result[:15]


def fetch_project_kb_documents(project_id: str) -> Tuple[str, List[Dict[str, Any]]]:
    """Fetch project name and all active KB documents for the project."""
    from db_ingestion import get_db_connection

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        project_name = ""
        try:
            cursor.execute("SELECT project_name FROM projects WHERE project_id = %s::uuid;", (project_id,))
            p_row = cursor.fetchone()
            if p_row and p_row[0]:
                project_name = str(p_row[0]).strip()
        except Exception:
            conn.rollback()

        cursor.execute(
            """
            SELECT doc_id, original_filename, doc_category, doc_type,
                   full_markdown_content, COALESCE(is_golden_data, FALSE), created_at
            FROM documents
            WHERE project_id = %s::uuid AND (status = 'Active' OR status IS NULL)
            ORDER BY COALESCE(is_golden_data, FALSE) DESC, created_at DESC NULLS LAST, doc_id DESC;
            """,
            (project_id,)
        )
        rows = cursor.fetchall()
        docs = []
        for r in rows:
            docs.append({
                "doc_id": str(r[0]),
                "filename": r[1] or "Untitled.md",
                "doc_category": r[2] or "Reference",
                "doc_type": r[3] or "MD",
                "content": r[4] or "",
                "is_golden_data": bool(r[5]),
                "created_at": r[6].isoformat() if r[6] else None,
            })
        return project_name, docs
    except Exception as e:
        logger.error(f"Error fetching project KB documents for {project_id}: {e}", exc_info=True)
        return "", []
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def _extract_keyword_excerpt(content: str, query: str, max_chars: int = 3500) -> str:
    if not content:
        return ""
    if len(content) <= max_chars:
        return content
    terms = [w.lower() for w in re.findall(r"[a-zA-Z0-9_\-]{3,}|[\u0E00-\u0E7F]{3,}", query or "") if len(w) >= 3]
    if not terms:
        return content[:max_chars]

    paragraphs = re.split(r"\n{2,}", content)
    scored = []
    for idx, para in enumerate(paragraphs):
        low = para.lower()
        score = sum(1 for t in terms if t in low)
        scored.append((score, idx, para))

    scored.sort(key=lambda x: (-x[0], x[1]))
    selected = []
    total = 0
    for score, idx, para in scored:
        if total + len(para) + 2 > max_chars and selected:
            break
        selected.append((idx, para))
        total += len(para) + 2
        if score == 0 and total >= max_chars // 2:
            break

    selected.sort(key=lambda x: x[0])
    return "\n\n".join(p for _, p in selected)[:max_chars]


def _build_suggested_tc_filename(project_name: str) -> str:
    safe_proj = re.sub(r"[^\w\u0E00-\u0E7F\-]+", "_", (project_name or "").strip()).strip("_")
    if safe_proj:
        return f"TestCases_{safe_proj}.md"
    return "TestCases_KB.md"


def _normalize_test_case_item(
    raw: Dict[str, Any],
    idx: int,
    next_tc_num: int,
    doc_name_to_id: Dict[str, str],
) -> Tuple[Dict[str, Any], int]:
    status = str(raw.get("status") or "new").strip().lower()
    if status not in ("existing", "update", "new"):
        status = "new"

    matched_tc_id = (raw.get("matched_tc_id") or "").strip() or None
    tc_id = (raw.get("tc_id") or "").strip()
    if status in ("existing", "update") and matched_tc_id and not tc_id:
        tc_id = matched_tc_id
    if not tc_id:
        tc_id = f"TC-{next_tc_num:03d}"
        next_tc_num += 1

    priority = str(raw.get("priority") or "Medium").strip().capitalize()
    if priority not in ("High", "Medium", "Low"):
        if priority.upper() in ("CRITICAL", "P0", "P1"):
            priority = "High"
        elif priority.upper() in ("P3", "MINOR"):
            priority = "Low"
        else:
            priority = "Medium"

    category = str(raw.get("category") or "Functional").strip() or "Functional"

    raw_steps = raw.get("steps") or []
    if isinstance(raw_steps, str):
        steps = [
            re.sub(r"^\d+[\.\)]\s*", "", ln.strip())
            for ln in raw_steps.splitlines()
            if ln.strip()
        ]
    elif isinstance(raw_steps, list):
        steps = [str(s).strip() for s in raw_steps if str(s).strip()]
    else:
        steps = []

    source_doc = (raw.get("source_doc") or "").strip() or None
    source_doc_id = (raw.get("source_doc_id") or "").strip() or None
    if source_doc and not source_doc_id:
        source_doc_id = doc_name_to_id.get(source_doc.lower())

    item = {
        "tc_id": tc_id,
        "title": (raw.get("title") or f"Test Case {idx + 1}").strip(),
        "priority": priority,
        "category": category,
        "status": status,
        "matched_tc_id": matched_tc_id,
        "source_doc": source_doc,
        "source_doc_id": source_doc_id,
        "preconditions": (raw.get("preconditions") or "-").strip(),
        "steps": steps or ["ดำเนินการตามรายละเอียดในการ์ดและตรวจสอบผลลัพธ์"],
        "expected_result": (raw.get("expected_result") or "-").strip(),
        "reason": (raw.get("reason") or "").strip(),
    }
    return item, next_tc_num


def analyze_card_test_cases(
    project_id: str,
    card_id: str,
    card_title: str,
    card_description: str = "",
    card_type: str = "Feature",
    card_priority: str = "Medium",
    card_labels: Any = None,
    card_comments: Any = None,
    project_name: str = "",
) -> Dict[str, Any]:
    """
    Analyze a QA Board Card against the project's Knowledge Base:
      1. First inspect existing Test Case documents in the project's KB.
      2. Retrieve relevant SRS / Requirement / Design context from KB.
      3. Call LLM to classify covered TCs ('existing'), TCs needing updates ('update'),
         and newly generated TCs grounded in SRS/KB ('new').
    """
    from db_ingestion import search_knowledge_base
    from gemini_utils import call_gemini

    labels_list = _normalize_labels(card_labels)
    comments_list = _normalize_comments(card_comments)

    db_project_name, all_docs = fetch_project_kb_documents(project_id)
    effective_project_name = (project_name or db_project_name or "").strip()

    tc_docs = [d for d in all_docs if is_testcase_doc(d["doc_category"], d["filename"])]
    srs_docs = [d for d in all_docs if d not in tc_docs and is_srs_spec_doc(d["doc_category"], d["filename"])]
    other_docs = [d for d in all_docs if d not in tc_docs and d not in srs_docs]

    doc_by_id = {d["doc_id"]: d for d in all_docs}
    doc_name_to_id = {d["filename"].lower(): d["doc_id"] for d in all_docs}

    # Build search query from card details
    query_parts = [card_title or "", (card_description or "")[:500]]
    if labels_list:
        query_parts.append(" ".join(labels_list))
    if comments_list:
        query_parts.append(" ".join(comments_list[:3])[:300])
    search_query = " ".join(p for p in query_parts if p).strip() or "test case"

    # Hybrid RAG search across project KB
    rag_results = []
    try:
        rag_results = search_knowledge_base(
            query_text=search_query,
            top_k=14,
            project_id=project_id,
            hybrid=True,
        ) or []
    except Exception as rag_err:
        logger.warning(f"KB hybrid search failed (continuing with direct doc excerpts): {rag_err}")

    sources_map: Dict[str, Dict[str, Any]] = {}

    def _register_source(doc_id: Optional[str], doc_name: str, doc_cat: str, role: str):
        key = doc_id or doc_name
        if key not in sources_map:
            sources_map[key] = {
                "doc_id": doc_id,
                "doc_name": doc_name,
                "doc_category": doc_cat,
                "role": role,
            }

    # 1. Assemble Existing KB Test Case context
    tc_context_blocks: List[str] = []
    tc_doc_ids = {d["doc_id"] for d in tc_docs}
    for res in rag_results:
        d_id = res.get("doc_id")
        if d_id in tc_doc_ids or is_testcase_doc(res.get("doc_category"), res.get("filename")):
            fn = res.get("filename") or "TestCases.md"
            cat = res.get("doc_category") or "Test Cases"
            _register_source(d_id, fn, cat, "existing_testcase")
            tc_context_blocks.append(f"[เอกสาร Test Case: {fn}]\n{res.get('chunk_text', '')}")

    # Also include direct excerpt from primary TC docs so LLM sees exact TC IDs even if embedder missed them
    for d in tc_docs[:3]:
        _register_source(d["doc_id"], d["filename"], d["doc_category"], "existing_testcase")
        excerpt = _extract_keyword_excerpt(d["content"], search_query, max_chars=4500)
        if excerpt:
            tc_context_blocks.append(f"[เนื้อหาเอกสาร Test Case: {d['filename']} (doc_id={d['doc_id']})]\n{excerpt}")

    # 2. Assemble SRS / Requirement / Design context
    srs_context_blocks: List[str] = []
    for res in rag_results:
        d_id = res.get("doc_id")
        if d_id in tc_doc_ids or is_testcase_doc(res.get("doc_category"), res.get("filename")):
            continue
        fn = res.get("filename") or "Reference.md"
        cat = res.get("doc_category") or "Reference"
        role = "srs_spec" if is_srs_spec_doc(cat, fn) else "reference"
        _register_source(d_id, fn, cat, role)
        srs_context_blocks.append(f"[เอกสารอ้างอิง ({cat}): {fn}]\n{res.get('chunk_text', '')}")

    # Fallback: if RAG returned no SRS chunks, pull keyword excerpts directly from SRS docs
    if not srs_context_blocks:
        for d in (srs_docs[:3] or other_docs[:2]):
            role = "srs_spec" if d in srs_docs else "reference"
            _register_source(d["doc_id"], d["filename"], d["doc_category"], role)
            excerpt = _extract_keyword_excerpt(d["content"], search_query, max_chars=4000)
            if excerpt:
                srs_context_blocks.append(f"[เอกสารอ้างอิง ({d['doc_category']}): {d['filename']}]\n{excerpt}")

    highest_tc_num = _extract_highest_tc_number([d["content"] for d in tc_docs])
    next_tc_num = highest_tc_num + 1

    # Determine default target KB Test Case document
    if tc_docs:
        primary_tc_doc = tc_docs[0]
        target_kb_doc = {
            "doc_id": primary_tc_doc["doc_id"],
            "doc_name": primary_tc_doc["filename"],
            "doc_category": primary_tc_doc["doc_category"] or "Test Cases",
            "will_create_new": False,
        }
    else:
        target_kb_doc = {
            "doc_id": None,
            "doc_name": _build_suggested_tc_filename(effective_project_name),
            "doc_category": "Test Cases",
            "will_create_new": True,
        }

    available_tc_docs = [
        {
            "doc_id": d["doc_id"],
            "doc_name": d["filename"],
            "doc_category": d["doc_category"] or "Test Cases",
        }
        for d in tc_docs
    ]

    # Build LLM prompt
    tc_context_str = "\n\n---\n\n".join(tc_context_blocks)[:12000] if tc_context_blocks else "(ไม่พบเอกสาร Test Case เดิมในคลังความรู้ของโครงการนี้)"
    srs_context_str = "\n\n---\n\n".join(srs_context_blocks)[:12000] if srs_context_blocks else "(ไม่พบเอกสาร SRS / Requirement ในคลังความรู้ของโครงการนี้ — ให้วิเคราะห์จากรายละเอียดของการ์ดโดยตรง)"

    labels_str = ", ".join(labels_list) if labels_list else "-"
    comments_str = "\n".join(f"- {c}" for c in comments_list) if comments_list else "-"

    system_instruction = (
        "คุณคือ Senior QA Architect ผู้เชี่ยวชาญการวิเคราะห์ Requirement/SRS และการออกแบบ Test Case "
        "หน้าที่ของคุณคือวิเคราะห์การ์ดงานจาก QA Board เทียบกับคลังความรู้ (Knowledge Base) ของโครงการ "
        "โดยต้องตรวจสอบก่อนว่ามี Test Case เดิมในคลังความรู้ครอบคลุมอยู่แล้วหรือไม่ "
        "หากมีอยู่แล้วและครอบคลุมครบ ให้ระบุ status='existing' พร้อมอ้างอิง matched_tc_id และ source_doc "
        "หากมีอยู่แล้วแต่การ์ดนี้มีการเปลี่ยนแปลง/เพิ่มเงื่อนไข/ขาดกรณีทดสอบ ให้ระบุ status='update' พร้อม matched_tc_id และอธิบายสิ่งที่ต้องอัปเดตใน reason "
        "หากยังไม่มี Test Case ในคลังความรู้ครอบคลุม ให้สร้าง Test Case ใหม่ (status='new') โดยอ้างอิงจากเอกสาร SRS/Requirement ในคลังความรู้และรายละเอียดของการ์ด "
        "ตอบกลับเป็น JSON ที่ถูกต้องตามโครงสร้างเท่านั้น ห้ามใส่ข้อความอื่นนอก JSON"
    )

    prompt = f"""วิเคราะห์การ์ดงานต่อไปนี้เป็น Test Case โดยละเอียด:

=== ข้อมูลการ์ดงาน (QA Board Card) ===
- โครงการ: {effective_project_name or project_id}
- Card ID: {card_id}
- ชื่อการ์ด (Title): {card_title}
- ประเภท (Type): {card_type}
- ความสำคัญ (Priority): {card_priority}
- ป้ายกำกับ (Labels): {labels_str}
- รายละเอียด (Description):
{card_description or '(ไม่มีรายละเอียดเพิ่มเติม)'}
- ความคิดเห็น (Comments):
{comments_str}

=== 1. เอกสาร Test Case เดิมที่มีอยู่ในคลังความรู้ (EXISTING KB TEST CASES) ===
{tc_context_str}

=== 2. เอกสาร SRS / Requirement / Design ในคลังความรู้ (KB SRS & SPEC CONTEXT) ===
{srs_context_str}

=== ข้อกำหนดการตอบกลับ (Strict JSON Schema) ===
- สำหรับ Test Case ใหม่ ให้เริ่มรหัสต่อจาก TC-{next_tc_num:03d} เป็นต้นไป
- สำหรับ Test Case ที่ตรงกับของเดิม (existing หรือ update) ให้ใช้ matched_tc_id เป็นรหัส TC เดิมจากเอกสารในคลังความรู้ และระบุ source_doc เป็นชื่อไฟล์เอกสารที่พบ
- ให้ครอบคลุมทั้งกรณีปกติ (Functional/Positive), กรณีผิดพลาด (Negative/Validation), และขอบเขต (Edge Case) อย่างเหมาะสม (ประมาณ 3-7 ข้อ ไม่ซ้ำซ้อน)
- เขียนเนื้อหาเป็นภาษาไทยที่ชัดเจน (ใช้คำศัพท์เทคนิคภาษาอังกฤษได้ตามความเหมาะสม)

ตอบเป็น JSON รูปแบบนี้เท่านั้น:
{{
  "summary_note": "สรุปสั้นๆ 1-2 ประโยคว่าพบ TC เดิมกี่ข้อ ต้องอัปเดตกี่ข้อ และสร้างใหม่จาก SRS/การ์ดกี่ข้อ",
  "test_cases": [
    {{
      "tc_id": "TC-001",
      "title": "ชื่อกรณีทดสอบที่ชัดเจน",
      "priority": "High | Medium | Low",
      "category": "Functional | Negative | UI | Security | Edge Case | Integration",
      "status": "existing | update | new",
      "matched_tc_id": "TC-001 หรือ null ถ้าเป็นข้อใหม่",
      "source_doc": "ชื่อไฟล์เอกสารใน KB ที่ใช้อ้างอิง หรือ null",
      "preconditions": "เงื่อนไขเริ่มต้นก่อนทดสอบ",
      "steps": ["ขั้นตอนที่ 1", "ขั้นตอนที่ 2", "ขั้นตอนที่ 3"],
      "expected_result": "ผลลัพธ์ที่คาดหวังอย่างชัดเจน",
      "reason": "เหตุผลที่จัดเป็น existing/update/new หรือจุดที่เปลี่ยนแปลงจาก TC เดิม"
    }}
  ]
}}
"""

    raw_response, _usage = call_gemini(
        prompt=prompt,
        system_instruction=system_instruction,
        temperature=0.15,
        max_output_tokens=8192,
    )

    parsed = _parse_llm_json(raw_response)
    raw_tcs = parsed.get("test_cases") or []
    if not isinstance(raw_tcs, list):
        raw_tcs = []

    normalized_tcs: List[Dict[str, Any]] = []
    cur_next_num = next_tc_num
    for idx, raw_tc in enumerate(raw_tcs):
        if not isinstance(raw_tc, dict):
            continue
        norm_tc, cur_next_num = _normalize_test_case_item(raw_tc, idx, cur_next_num, doc_name_to_id)
        normalized_tcs.append(norm_tc)

    existing_cnt = sum(1 for tc in normalized_tcs if tc["status"] == "existing")
    update_cnt = sum(1 for tc in normalized_tcs if tc["status"] == "update")
    new_cnt = sum(1 for tc in normalized_tcs if tc["status"] == "new")

    default_note = (
        f"พบ Test Case ในคลัง {existing_cnt} ข้อ · แนะนำอัปเดต {update_cnt} ข้อ · สร้างใหม่ {new_cnt} ข้อ"
    )
    summary_note = (parsed.get("summary_note") or "").strip() or default_note

    return {
        "success": True,
        "card_id": str(card_id),
        "project_id": str(project_id),
        "analyzed_at": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "total": len(normalized_tcs),
            "existing": existing_cnt,
            "update": update_cnt,
            "new": new_cnt,
            "kb_has_testcase_doc": bool(tc_docs),
            "kb_has_srs_context": bool(srs_context_blocks),
            "note": summary_note,
        },
        "sources_used": list(sources_map.values()),
        "target_kb_doc": target_kb_doc,
        "available_tc_docs": available_tc_docs,
        "test_cases": normalized_tcs,
    }


# =============================================================================
# Markdown Test Case Upsert Engine (Supports BOTH Markdown Tables & Sections)
# =============================================================================

def _escape_md_cell(text: Any) -> str:
    s = str(text or "-").strip()
    s = s.replace("|", "\\|").replace("\r\n", "\n").replace("\n", "<br>")
    return s or "-"


def _format_steps_inline(steps: Any) -> str:
    if isinstance(steps, list):
        cleaned = [str(s).strip() for s in steps if str(s).strip()]
        if not cleaned:
            return "-"
        return "<br>".join(f"{i + 1}. {st}" for i, st in enumerate(cleaned))
    return _escape_md_cell(steps)


def _format_tc_markdown_section(tc: Dict[str, Any]) -> str:
    tc_id = (tc.get("matched_tc_id") or tc.get("tc_id") or "TC-NEW").strip()
    title = (tc.get("title") or "Untitled Test Case").strip()
    priority = (tc.get("priority") or "Medium").strip()
    category = (tc.get("category") or "Functional").strip()
    preconditions = (tc.get("preconditions") or "-").strip()
    expected = (tc.get("expected_result") or "-").strip()
    steps = tc.get("steps") or []
    if isinstance(steps, str):
        steps = [s.strip() for s in steps.splitlines() if s.strip()]

    lines = [
        f"### {tc_id}: {title}",
        f"- **Priority:** {priority}",
        f"- **Category:** {category}",
        f"- **Preconditions:** {preconditions}",
        "- **Test Steps:**",
    ]
    if steps:
        for i, st in enumerate(steps, 1):
            clean_st = re.sub(r"^\d+[\.\)]\s*", "", str(st).strip())
            lines.append(f"  {i}. {clean_st}")
    else:
        lines.append("  1. -")
    lines.append(f"- **Expected Result:** {expected}")
    return "\n".join(lines)


def _detect_tc_table(lines: List[str]) -> Optional[Dict[str, Any]]:
    """
    Detect a Markdown table in `lines` that represents Test Cases.
    Returns dict with start_idx, end_idx (exclusive), headers, and column_map, or None.
    """
    i = 0
    while i < len(lines) - 1:
        line = lines[i].strip()
        next_line = lines[i + 1].strip()
        if line.startswith("|") and next_line.startswith("|") and re.match(r"^\|[\s:\-\|]+\|?$", next_line):
            headers = [h.strip() for h in line.strip("|").split("|")]
            lower_headers = [h.lower() for h in headers]
            has_id = any(any(k in h for k in ("tc", "id", "รหัส", "no")) for h in lower_headers)
            has_title_or_exp = any(
                any(k in h for k in ("title", "name", "scenario", "test case", "expected", "step", "หัวข้อ", "ชื่อ", "ผลลัพธ์", "ขั้นตอน"))
                for h in lower_headers
            )
            if has_id and has_title_or_exp and len(headers) >= 3:
                end = i + 2
                while end < len(lines) and lines[end].strip().startswith("|"):
                    end += 1
                return {
                    "header_idx": i,
                    "sep_idx": i + 1,
                    "data_start": i + 2,
                    "data_end": end,
                    "headers": headers,
                }
        i += 1
    return None


def _map_table_columns(headers: List[str]) -> Dict[str, int]:
    mapping: Dict[str, int] = {}
    for idx, h in enumerate(headers):
        hl = h.lower().strip()
        if "tc_id" not in mapping and (
            hl in ("id", "tc id", "tc_id", "test case id", "รหัส", "รหัสทดสอบ")
            or ("tc" in hl and "id" in hl)
            or hl.startswith("tc")
        ):
            mapping["tc_id"] = idx
        elif "title" not in mapping and any(k in hl for k in ("title", "name", "scenario", "case name", "หัวข้อ", "ชื่อ", "รายการ")):
            mapping["title"] = idx
        elif "priority" not in mapping and any(k in hl for k in ("priority", "ความสำคัญ", "ระดับ")):
            mapping["priority"] = idx
        elif "category" not in mapping and any(k in hl for k in ("category", "type", "ประเภท", "หมวด")):
            mapping["category"] = idx
        elif "preconditions" not in mapping and any(k in hl for k in ("precondition", "prereq", "เงื่อนไข")):
            mapping["preconditions"] = idx
        elif "steps" not in mapping and any(k in hl for k in ("step", "procedure", "action", "ขั้นตอน")):
            mapping["steps"] = idx
        elif "expected_result" not in mapping and any(k in hl for k in ("expected", "result", "ผลลัพธ์", "คาดหวัง")):
            mapping["expected_result"] = idx
    return mapping


def _build_table_row(tc: Dict[str, Any], headers: List[str], col_map: Dict[str, int], existing_cells: Optional[List[str]] = None) -> str:
    cells = list(existing_cells) if existing_cells else ["-"] * len(headers)
    if len(cells) < len(headers):
        cells.extend(["-"] * (len(headers) - len(cells)))
    elif len(cells) > len(headers):
        cells = cells[:len(headers)]

    tc_id_val = (tc.get("matched_tc_id") or tc.get("tc_id") or "").strip()
    if "tc_id" in col_map and tc_id_val:
        cells[col_map["tc_id"]] = _escape_md_cell(tc_id_val)
    if "title" in col_map:
        cells[col_map["title"]] = _escape_md_cell(tc.get("title") or "-")
    if "priority" in col_map:
        cells[col_map["priority"]] = _escape_md_cell(tc.get("priority") or "Medium")
    if "category" in col_map:
        cells[col_map["category"]] = _escape_md_cell(tc.get("category") or "Functional")
    if "preconditions" in col_map:
        cells[col_map["preconditions"]] = _escape_md_cell(tc.get("preconditions") or "-")
    if "steps" in col_map:
        cells[col_map["steps"]] = _escape_md_cell(_format_steps_inline(tc.get("steps")))
    if "expected_result" in col_map:
        cells[col_map["expected_result"]] = _escape_md_cell(tc.get("expected_result") or "-")

    return "| " + " | ".join(cells) + " |"


def _upsert_into_markdown_table(
    lines: List[str],
    table_info: Dict[str, Any],
    test_cases: List[Dict[str, Any]],
) -> Tuple[str, int, int, List[Dict[str, Any]]]:
    headers = table_info["headers"]
    col_map = _map_table_columns(headers)
    data_rows = lines[table_info["data_start"]:table_info["data_end"]]

    updated_count = 0
    added_count = 0
    details: List[Dict[str, Any]] = []

    for tc in test_cases:
        target_ids = {
            _normalize_tc_id(tc.get("matched_tc_id")),
            _normalize_tc_id(tc.get("tc_id")),
        } - {""}
        target_title = _normalize_title(tc.get("title"))

        matched_row_idx = None
        matched_id_found = None

        for r_idx, row_line in enumerate(data_rows):
            cells = [c.strip() for c in row_line.strip().strip("|").split("|")]
            row_id = _normalize_tc_id(cells[col_map["tc_id"]]) if "tc_id" in col_map and col_map["tc_id"] < len(cells) else ""
            row_title = _normalize_title(cells[col_map["title"]]) if "title" in col_map and col_map["title"] < len(cells) else ""

            if row_id and row_id in target_ids:
                matched_row_idx = r_idx
                matched_id_found = cells[col_map["tc_id"]].strip()
                break
            if target_title and row_title and row_title == target_title:
                matched_row_idx = r_idx
                matched_id_found = cells[col_map["tc_id"]].strip() if "tc_id" in col_map and col_map["tc_id"] < len(cells) else None
                break

        if matched_row_idx is not None:
            existing_cells = [c.strip() for c in data_rows[matched_row_idx].strip().strip("|").split("|")]
            tc_copy = dict(tc)
            if matched_id_found:
                tc_copy["matched_tc_id"] = matched_id_found
            data_rows[matched_row_idx] = _build_table_row(tc_copy, headers, col_map, existing_cells)
            updated_count += 1
            details.append({
                "tc_id": matched_id_found or tc.get("tc_id"),
                "title": tc.get("title"),
                "action": "updated",
                "matched_tc_id": matched_id_found,
            })
        else:
            new_row = _build_table_row(tc, headers, col_map)
            data_rows.append(new_row)
            added_count += 1
            details.append({
                "tc_id": tc.get("tc_id"),
                "title": tc.get("title"),
                "action": "added",
                "matched_tc_id": None,
            })

    new_lines = lines[:table_info["data_start"]] + data_rows + lines[table_info["data_end"]:]
    return "\n".join(new_lines).strip() + "\n", updated_count, added_count, details


def _upsert_into_markdown_sections(
    content: str,
    test_cases: List[Dict[str, Any]],
) -> Tuple[str, int, int, List[Dict[str, Any]]]:
    """
    Parse Markdown sections (## / ### headings), update matching TC sections in place,
    and append non-matching TCs cleanly at the end.
    """
    lines = content.splitlines()
    # Find heading ranges: each section starts at a '##' or '###' heading and ends before next heading of <= level
    heading_re = re.compile(r"^(#{2,4})\s+(.+?)\s*$")
    sections: List[Dict[str, Any]] = []
    for idx, ln in enumerate(lines):
        m = heading_re.match(ln)
        if m:
            sections.append({
                "start": idx,
                "level": len(m.group(1)),
                "heading_text": m.group(2).strip(),
                "end": len(lines),
            })

    for s_idx, sec in enumerate(sections):
        for nxt in sections[s_idx + 1:]:
            if nxt["level"] <= sec["level"]:
                sec["end"] = nxt["start"]
                break

    updated_count = 0
    added_count = 0
    details: List[Dict[str, Any]] = []
    replacements: Dict[int, List[str]] = {}  # section index -> replacement lines
    to_append: List[str] = []

    for tc in test_cases:
        target_ids = {
            _normalize_tc_id(tc.get("matched_tc_id")),
            _normalize_tc_id(tc.get("tc_id")),
        } - {""}
        target_title = _normalize_title(tc.get("title"))

        matched_sec_idx = None
        matched_id_found = None

        for s_idx, sec in enumerate(sections):
            h_text = sec["heading_text"]
            id_m = _TC_ID_RE.search(h_text)
            sec_id = _normalize_tc_id(id_m.group(1)) if id_m else ""
            sec_title = _normalize_title(h_text)

            if sec_id and sec_id in target_ids:
                matched_sec_idx = s_idx
                matched_id_found = id_m.group(1).strip()
                break
            if target_title and sec_title and sec_title == target_title:
                matched_sec_idx = s_idx
                matched_id_found = id_m.group(1).strip() if id_m else None
                break

        if matched_sec_idx is not None:
            tc_copy = dict(tc)
            if matched_id_found:
                tc_copy["matched_tc_id"] = matched_id_found
            replacements[matched_sec_idx] = _format_tc_markdown_section(tc_copy).splitlines() + [""]
            updated_count += 1
            details.append({
                "tc_id": matched_id_found or tc.get("tc_id"),
                "title": tc.get("title"),
                "action": "updated",
                "matched_tc_id": matched_id_found,
            })
        else:
            to_append.append(_format_tc_markdown_section(tc))
            added_count += 1
            details.append({
                "tc_id": tc.get("tc_id"),
                "title": tc.get("title"),
                "action": "added",
                "matched_tc_id": None,
            })

    # Reconstruct lines applying in-place replacements from bottom to top
    result_lines = list(lines)
    for s_idx in sorted(replacements.keys(), reverse=True):
        sec = sections[s_idx]
        result_lines[sec["start"]:sec["end"]] = replacements[s_idx]

    merged = "\n".join(result_lines).rstrip()
    if to_append:
        append_block = "\n\n".join(to_append)
        merged = f"{merged}\n\n{append_block}" if merged else append_block

    return merged.strip() + "\n", updated_count, added_count, details


def upsert_test_cases_in_markdown(
    existing_markdown: str,
    test_cases: List[Dict[str, Any]],
) -> Tuple[str, int, int, List[Dict[str, Any]]]:
    """
    Upsert a list of structured Test Cases into an existing KB Markdown document.
    Detects whether the document uses a Markdown table or Markdown sections.
    Returns (new_markdown, updated_count, added_count, details).
    """
    lines = (existing_markdown or "").splitlines()
    table_info = _detect_tc_table(lines)
    if table_info is not None:
        return _upsert_into_markdown_table(lines, table_info, test_cases)
    return _upsert_into_markdown_sections(existing_markdown or "", test_cases)


def build_new_testcase_kb_markdown(
    project_name: str,
    card_title: str,
    test_cases: List[Dict[str, Any]],
) -> str:
    """Create a clean, structured Markdown Test Case document for KB ingestion."""
    header_title = f"# Test Cases — {project_name}" if project_name else "# Project Test Cases"
    lines = [
        header_title,
        "",
        f"> Generated & synced from QA Board Card: **{card_title or 'Board Card'}**",
        "",
        "## Test Cases",
        "",
    ]
    for tc in test_cases:
        lines.append(_format_tc_markdown_section(tc))
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def sync_test_cases_to_kb(
    project_id: str,
    card_id: str,
    test_cases: List[Dict[str, Any]],
    card_title: str = "",
    project_name: str = "",
    target_doc_id: Optional[str] = None,
    target_doc_name: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Save / Upsert selected Test Cases into the project's Knowledge Base:
      - If target_doc_id is provided (or project has an existing Test Case KB doc),
        update matching TCs in place and append new TCs, then call update_markdown_document
        which re-chunks and re-embeds the document in pgvector.
      - If project has no Test Case KB doc yet, create a new KB document via
        ingest_markdown_document (which chunks and embeds it immediately).
    """
    from db_ingestion import ingest_markdown_document, update_markdown_document

    valid_tcs = [tc for tc in (test_cases or []) if isinstance(tc, dict) and (tc.get("title") or tc.get("tc_id"))]
    if not valid_tcs:
        raise ValueError("กรุณาเลือก Test Case อย่างน้อย 1 ข้อเพื่อบันทึกเข้าคลังความรู้")

    db_project_name, all_docs = fetch_project_kb_documents(project_id)
    effective_project_name = (project_name or db_project_name or "").strip()

    target_doc = None
    if target_doc_id:
        for d in all_docs:
            if d["doc_id"] == str(target_doc_id):
                target_doc = d
                break
    if target_doc is None and not target_doc_id:
        tc_docs = [d for d in all_docs if is_testcase_doc(d["doc_category"], d["filename"])]
        if tc_docs:
            target_doc = tc_docs[0]

    if target_doc is not None:
        updated_md, updated_count, added_count, details = upsert_test_cases_in_markdown(
            target_doc["content"],
            valid_tcs,
        )
        ok, msg = update_markdown_document(
            doc_id=target_doc["doc_id"],
            new_markdown_text=updated_md,
        )
        if not ok:
            raise RuntimeError(f"ไม่สามารถอัปเดตเอกสารคลังความรู้ได้: {msg}")

        doc_name = target_doc["filename"]
        summary_msg = f"อัปเดตข้อเดิม {updated_count} ข้อ · เพิ่มใหม่ {added_count} ข้อ ใน {doc_name}"
        return {
            "success": True,
            "updated_count": updated_count,
            "added_count": added_count,
            "unchanged_count": 0,
            "target_doc_id": target_doc["doc_id"],
            "target_doc_name": doc_name,
            "created_new_doc": False,
            "reindexed": True,
            "details": details,
            "message": summary_msg,
        }

    # No Test Case doc exists yet -> create a new KB Test Case document
    new_filename = (target_doc_name or "").strip() or _build_suggested_tc_filename(effective_project_name)
    if not new_filename.lower().endswith(".md"):
        new_filename += ".md"

    new_md = build_new_testcase_kb_markdown(
        project_name=effective_project_name,
        card_title=card_title,
        test_cases=valid_tcs,
    )
    ok, doc_id_or_err = ingest_markdown_document(
        filename=new_filename,
        markdown_text=new_md,
        project_id=project_id,
        doc_category="Test Cases",
        doc_type="MD",
        is_golden_data=False,
    )
    if not ok:
        raise RuntimeError(f"ไม่สามารถสร้างเอกสาร Test Case ใหม่ในคลังความรู้ได้: {doc_id_or_err}")

    details = [
        {
            "tc_id": tc.get("tc_id"),
            "title": tc.get("title"),
            "action": "added",
            "matched_tc_id": None,
        }
        for tc in valid_tcs
    ]
    summary_msg = f"สร้างเอกสารใหม่ {new_filename} และเพิ่ม Test Case {len(valid_tcs)} ข้อเข้าคลังความรู้เรียบร้อยแล้ว"
    return {
        "success": True,
        "updated_count": 0,
        "added_count": len(valid_tcs),
        "unchanged_count": 0,
        "target_doc_id": str(doc_id_or_err),
        "target_doc_name": new_filename,
        "created_new_doc": True,
        "reindexed": True,
        "details": details,
        "message": summary_msg,
    }
