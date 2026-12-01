"""Shared QA text parsing, Buddhist-Era date validation, and page attribution helpers."""
import logging
import re

logger = logging.getLogger(__name__)


def _is_false_future_be_date_claim(claim_text: str, doc_text: str = "") -> bool:
    """
    Detect false-positive 'future date' claims where the document actually uses valid past/present
    Thai Buddhist Era (พ.ศ. / B.E., e.g. 2566-2569) dates that AI mistakenly read as A.D. (ค.ศ.).
    """
    import re
    from datetime import date, datetime
    txt = str(claim_text or "").strip()
    if not txt:
        return False
    low = txt.lower()
    is_future_claim = any(kw in low for kw in [
        "อนาคต", "future date", "in the future", "ยังไม่ถึง", "ล่วงหน้า", "เป็นปีอนาคต", "วันที่ผิดปกติ"
    ])
    if not is_future_claim:
        return False

    today = datetime.now().date()
    cur_be_year = today.year + 543

    # Check explicit 4-digit BE years (2400-2700) in the claim text first
    be_years_in_claim = [int(y) for y in re.findall(r'\b(2[456]\d{2})\b', txt)]
    if be_years_in_claim:
        # If every mentioned BE year converts to <= today's AD year (and if exact DD/MM/YYYY BE date is <= today)
        all_valid_past_or_present = True
        for y in be_years_in_claim:
            if y > cur_be_year:
                all_valid_past_or_present = False
                break
        if not all_valid_past_or_present:
            return False
        # Verify exact DD/MM/YYYY or YYYY-MM-DD dates in claim if present
        dm_matches = re.findall(r'\b(\d{1,2})[/\-](\d{1,2})[/\-](2[456]\d{2})\b', txt)
        for d_s, m_s, y_s in dm_matches:
            try:
                ad_dt = date(int(y_s) - 543, int(m_s), int(d_s))
                if ad_dt > today:
                    return False
            except ValueError:
                pass
        return True

    # If the claim complains about Updated Date / Revision History being in the future without quoting the year,
    # check if the document itself uses valid past/present Thai BE years (25xx <= cur_be_year) and no true future AD years
    if doc_text and any(kw in low for kw in ["updated date", "revision history", "วันที่", "date", "เมตาเดตา", "metadata"]):
        doc_be_years = [int(y) for y in re.findall(r'\b(25\d{2})\b', doc_text[:15000])]
        if doc_be_years and all(y <= cur_be_year for y in doc_be_years):
            return True

    return False


def _filter_false_future_be_date_findings(qa_findings: list, doc_text: str = "") -> list:
    """Remove false-positive 'future date' findings caused by Thai Buddhist Era (พ.ศ.) dates."""
    if not qa_findings or not isinstance(qa_findings, list):
        return qa_findings or []
    filtered = []
    for f in qa_findings:
        if not isinstance(f, dict):
            filtered.append(f)
            continue
        combined = " ".join([
            str(f.get("issue") or ""),
            str(f.get("found_incorrect") or ""),
            str(f.get("recommendation") or ""),
            str(f.get("correct_value") or ""),
        ])
        if _is_false_future_be_date_claim(combined, doc_text=doc_text):
            logger.info(f"Filtered false-positive future-date finding for valid BE (พ.ศ.) date: {f.get('issue')}")
            continue
        filtered.append(f)
    return filtered


PAGE_ROLE_META = {
    "cover": {"label": "หน้าปก", "en": "Cover Page", "is_frontmatter": True},
    "approval": {"label": "หน้าลงนามอนุมัติ", "en": "Approval / Sign-off", "is_frontmatter": True},
    "revision_history": {"label": "ประวัติการแก้ไข", "en": "Revision History", "is_frontmatter": True},
    "toc": {"label": "สารบัญ", "en": "Table of Contents", "is_frontmatter": True},
    "document_control": {"label": "ข้อมูลควบคุมเอกสาร", "en": "Document Control", "is_frontmatter": False},
    "glossary": {"label": "คำศัพท์และตัวย่อ", "en": "Glossary / Acronyms", "is_frontmatter": False},
    "appendix": {"label": "ภาคผนวก", "en": "Appendix", "is_frontmatter": False},
    "content": {"label": "เนื้อหาหลัก", "en": "Main Content", "is_frontmatter": False},
}


def classify_document_page_role(page_text: str, page_number: int = 1, total_pages: int = 1) -> dict:
    """
    Deterministically classify the structural role of a document page (Cover, Approval/Sign-off,
    Revision History, Table of Contents, Document Control, Glossary, Appendix, or Main Content)
    so QA Consult and Exit Criteria only apply relevant rules to each section.
    """
    raw = (page_text or "").strip()
    low = raw.lower()
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    char_len = len(raw)

    # Strong signals of real functional / requirement / test-case content
    has_req_ids = bool(re.search(r'\b(?:req|fr|nfr|uc|tc|br|us)[-_]?\d{2,}\b', low))
    has_dense_prose = char_len >= 1200 and len(lines) >= 18

    # 1. Table of Contents (สารบัญ / Table of Contents / dotted page leaders)
    toc_header = bool(re.search(r'(?:^|\n)\s*(?:#{1,3}\s*)?(?:สารบัญ|สารบัญตาราง|สารบัญรูปภาพ|table\s+of\s+contents|list\s+of\s+(?:tables|figures))\b', low))
    dotted_leader_lines = sum(1 for ln in lines if re.search(r'(?:\.{3,}|…{2,})\s*\d+\s*$', ln) or re.search(r'^\d+(?:\.\d+)*\s+.+\s+\d{1,3}\s*$', ln))
    if (toc_header and not has_req_ids) or (dotted_leader_lines >= 4 and page_number <= max(10, int(total_pages * 0.35)) and not has_req_ids):
        role = "toc"
        return {"page_role": role, "page_role_label": PAGE_ROLE_META[role]["label"], "page_role_en": PAGE_ROLE_META[role]["en"], "is_frontmatter": True}

    # 2. Approval / Sign-off Page (หน้าลงนามอนุมัติ)
    approval_terms = [
        "approved by", "customer approved", "sign-off", "sign off", "approval",
        "business analyst", "quality assurance", "technology director", "product owner",
        "project manager", "system analyst", "reviewed by", "prepared by", "authorized by",
        "ลงนาม", "ลงชื่อ", "ผู้อนุมัติ", "ผู้ตรวจสอบ", "ผู้จัดทำ", "รับรองเอกสาร", "อนุมัติโดย"
    ]
    approval_hits = sum(1 for t in approval_terms if t in low)
    date_blank_hits = len(re.findall(r'(?:date|วันที่)\s*[._…\-]{3,}|(?:date|วันที่)\s*\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4}', low))
    if not has_req_ids and (
        (approval_hits >= 3 and char_len < 1600)
        or (approval_hits >= 2 and date_blank_hits >= 2 and char_len < 1800)
        or (page_number <= 4 and approval_hits >= 2 and len(lines) <= 30 and not has_dense_prose)
    ):
        role = "approval"
        return {"page_role": role, "page_role_label": PAGE_ROLE_META[role]["label"], "page_role_en": PAGE_ROLE_META[role]["en"], "is_frontmatter": True}

    # 3. Revision History / Document Change Log
    rev_header = bool(re.search(r'(?:revision\s+history|document\s+(?:history|change\s+log)|change\s+history|ประวัติการแก้ไข|ประวัติเอกสาร|ประวัติการปรับปรุง)', low))
    rev_cols = sum(1 for t in ["version", "เวอร์ชัน", "date", "วันที่", "author", "ผู้แก้ไข", "description", "รายละเอียด", "change"] if t in low)
    if rev_header and rev_cols >= 2 and not has_req_ids and page_number <= max(8, int(total_pages * 0.3)):
        role = "revision_history"
        return {"page_role": role, "page_role_label": PAGE_ROLE_META[role]["label"], "page_role_en": PAGE_ROLE_META[role]["en"], "is_frontmatter": True}

    # 4. Document Control / Metadata Table
    doc_ctrl_header = bool(re.search(r'(?:document\s+control|ข้อมูลควบคุมเอกสาร|รายละเอียดเอกสาร|document\s+information)', low))
    if doc_ctrl_header and not has_req_ids and page_number <= max(8, int(total_pages * 0.3)):
        role = "document_control"
        return {"page_role": role, "page_role_label": PAGE_ROLE_META[role]["label"], "page_role_en": PAGE_ROLE_META[role]["en"], "is_frontmatter": False}

    # 5. Cover Page (หน้าปก) — usually page 1 with short title/project/company info and no numbered content sections
    numbered_sections = len(re.findall(r'(?m)^\s*(?:#{1,3}\s*)?\d+\.\d+\s+\S', raw))
    if page_number == 1 and not has_req_ids and numbered_sections == 0 and char_len < 1200:
        role = "cover"
        return {"page_role": role, "page_role_label": PAGE_ROLE_META[role]["label"], "page_role_en": PAGE_ROLE_META[role]["en"], "is_frontmatter": True}

    # 6. Glossary / Acronyms
    if re.search(r'(?:^|\n)\s*(?:#{1,3}\s*)?(?:\d+(?:\.\d+)*\.?\s*)?(?:คำศัพท์|คำย่อ|ตัวย่อ|นิยามศัพท์|glossary|acronyms|definitions\s+and\s+abbreviations)\b', low) and not has_req_ids:
        role = "glossary"
        return {"page_role": role, "page_role_label": PAGE_ROLE_META[role]["label"], "page_role_en": PAGE_ROLE_META[role]["en"], "is_frontmatter": False}

    # 7. Appendix (ภาคผนวก)
    if page_number >= max(3, int(total_pages * 0.7)) and re.search(r'(?:^|\n)\s*(?:#{1,3}\s*)?(?:ภาคผนวก|appendix)\b', low):
        role = "appendix"
        return {"page_role": role, "page_role_label": PAGE_ROLE_META[role]["label"], "page_role_en": PAGE_ROLE_META[role]["en"], "is_frontmatter": False}

    role = "content"
    return {"page_role": role, "page_role_label": PAGE_ROLE_META[role]["label"], "page_role_en": PAGE_ROLE_META[role]["en"], "is_frontmatter": False}


def annotate_pages_with_roles(pages_list: list[dict]) -> list[dict]:
    """Attach deterministic page_role metadata to every page dict in pages_list."""
    if not pages_list:
        return []
    total = len(pages_list)
    annotated = []
    for idx, p in enumerate(pages_list):
        item = dict(p) if isinstance(p, dict) else {"page_number": idx + 1, "text": str(p)}
        pn = int(item.get("page_number") or (idx + 1))
        info = classify_document_page_role(item.get("text") or "", page_number=pn, total_pages=total)
        item["page_role"] = info["page_role"]
        item["page_role_label"] = info["page_role_label"]
        item["page_role_en"] = info["page_role_en"]
        item["is_frontmatter"] = info["is_frontmatter"]
        annotated.append(item)
    return annotated


def build_document_structure_map(pages_list: list[dict]) -> str:
    """Build a concise Document Structure Map summarizing each page's role for LLM prompts."""
    if not pages_list:
        return ""
    annotated = annotate_pages_with_roles(pages_list)
    grouped = {}
    for p in annotated:
        r = p.get("page_role") or "content"
        grouped.setdefault(r, []).append(int(p["page_number"]))

    def _fmt_ranges(nums: list[int]) -> str:
        if not nums:
            return "-"
        nums = sorted(set(nums))
        ranges = []
        start = prev = nums[0]
        for n in nums[1:]:
            if n == prev + 1:
                prev = n
            else:
                ranges.append(f"{start}" if start == prev else f"{start}-{prev}")
                start = prev = n
        ranges.append(f"{start}" if start == prev else f"{start}-{prev}")
        return ", ".join(ranges)

    lines = [f"=== แผนผังโครงสร้างหน้าเอกสาร (Document Structure Map — ทั้งหมด {len(annotated)} หน้า) ==="]
    order = ["cover", "approval", "document_control", "revision_history", "toc", "glossary", "content", "appendix"]
    for r in order:
        if r in grouped:
            meta = PAGE_ROLE_META[r]
            lines.append(f"- {meta['label']} ({meta['en']}): หน้า {_fmt_ranges(grouped[r])}")
    return "\n".join(lines)


def format_pages_with_role_headers(pages_list: list[dict]) -> str:
    """Join logical pages using role-annotated headers so AI never confuses cover/sign-off/TOC with main content."""
    annotated = annotate_pages_with_roles(pages_list)
    chunks = []
    for p in annotated:
        txt = (p.get("text") or "").strip()
        if not txt:
            continue
        pn = int(p.get("page_number") or 1)
        role_lbl = p.get("page_role_label") or "เนื้อหาหลัก"
        chunks.append(f"--- [หน้า {pn} | {role_lbl}] ---\n{txt}")
    return "\n\n".join(chunks)


def _filter_irrelevant_frontmatter_findings(qa_findings: list[dict], pages_list: list[dict]) -> list[dict]:
    """
    Prevent false-positive findings that demand main-content items (e.g., Req No., NFRs, Acceptance Criteria,
    Document ID header) on non-content front-matter pages such as Cover, Approval/Sign-off, TOC, or Revision History.
    If a finding reports a genuinely missing whole-document section (e.g., missing NFRs or missing Document Control)
    but was falsely pinned to Cover/Approval/TOC, re-attribute it to global ('ภาพรวมทั้งเอกสาร') rather than that page.
    """
    if not qa_findings or not pages_list:
        return qa_findings or []

    annotated = annotate_pages_with_roles(pages_list)
    role_by_page = {int(p["page_number"]): p for p in annotated if p.get("page_number")}
    content_only_keywords = [
        "req no", "req-", "req id", "requirement id", "รหัสความต้องการ", "หมายเลขความต้องการ",
        "non-functional", "nfr", "functional requirement", "acceptance criteria", "เกณฑ์การยอมรับ",
        "test case", "test step", "expected result", "use case", "business rule", "error handling",
        "การจัดการข้อผิดพลาด", "system scope", "ขอบเขตระบบ", "business objective", "external interface",
        "input/output", "data dictionary"
    ]
    header_meta_keywords = [
        "document id", "document code", "status ในส่วนหัว", "ส่วนหัวเอกสาร", "document control",
        "ข้อมูลควบคุมเอกสาร"
    ]

    cleaned = []
    for f in qa_findings:
        if not isinstance(f, dict):
            cleaned.append(f)
            continue
        pn = f.get("page_number")
        p_meta = role_by_page.get(int(pn)) if pn and str(pn).isdigit() else None
        if not p_meta or not p_meta.get("is_frontmatter"):
            cleaned.append(f)
            continue

        role = p_meta.get("page_role")
        issue_low = f"{f.get('issue') or ''} {f.get('found_incorrect') or ''} {f.get('recommendation') or ''}".lower()

        # On Cover or Approval/Sign-off page: complaining about missing Document ID/Status in page header is a false positive
        if role in ("cover", "approval") and any(k in issue_low for k in header_meta_keywords) and ("ส่วนหัว" in issue_low or "header" in issue_low):
            logger.info(f"Filtered false-positive header metadata finding on {role} page {pn}: {f.get('issue')}")
            continue

        # On Cover / Approval / TOC / Revision History: demanding Req No. specifically on that page is a false positive
        if any(k in issue_low for k in content_only_keywords):
            # If the finding is explicitly complaining about THAT specific front-matter page lacking Req No., drop it
            mentions_frontmatter_explicitly = any(
                w in issue_low for w in ["หน้าปก", "cover", "หน้าลงนาม", "ลงนาม", "สารบัญ", "หน้า 1", "หน้า 2"]
            )
            is_missing_req_id_on_page = any(k in issue_low for k in ["req no", "req-", "req id", "รหัสความต้องการ"])
            if is_missing_req_id_on_page and mentions_frontmatter_explicitly:
                logger.info(f"Filtered false-positive Req No. finding on {role} page {pn}: {f.get('issue')}")
                continue

            # Otherwise, if it's a real document-wide missing section (e.g., "ขาด NFRs"), detach it from Cover/Approval/TOC
            # so it shows cleanly under 'ภาพรวมทั้งเอกสาร' instead of staining the Cover/Sign-off page!
            f_copy = dict(f)
            f_copy["page_number"] = None
            f_copy["page_label"] = "ภาพรวมทั้งเอกสาร"
            f_copy["document_page"] = "ภาพรวมทั้งเอกสาร"
            cleaned.append(f_copy)
            continue

        cleaned.append(f)
    return cleaned


def _split_text_into_logical_pages(raw_text: str, filename: str = "", chunk_size: int = 2600) -> list[dict]:
    """Split extracted text into numbered pages so AI and Document Inspector can pinpoint locations."""
    import re
    text = (raw_text or "").replace("\r\n", "\n").strip()
    if not text:
        return []

    explicit_matches = list(re.finditer(r'(?m)^---\s*\[(?:หน้า|Page)\s+(\d+)(?:\s*[:|]\s*([^\]]+))?\]\s*---\s*$', text))
    if explicit_matches:
        pages = []
        for idx, m in enumerate(explicit_matches):
            p_num = int(m.group(1))
            custom_lbl = (m.group(2) or "").strip()
            start = m.end()
            end = explicit_matches[idx + 1].start() if idx + 1 < len(explicit_matches) else len(text)
            pages.append({"page_number": p_num, "label": f"หน้า {p_num}" if (not custom_lbl or custom_lbl in [v["label"] for v in PAGE_ROLE_META.values()]) else custom_lbl, "text": text[start:end].strip(), "has_image": False})
        return annotate_pages_with_roles(pages)

    sheet_matches = list(re.finditer(r'(?m)^(?:===|#{1,3})\s*(?:Sheet|แผ่นงาน)\s*[:\-]?\s*([^\n=]+?)\s*(?:===)?\s*$', text, re.I))
    if sheet_matches:
        pages = []
        for idx, m in enumerate(sheet_matches):
            s_name = m.group(1).strip()
            start = m.start()
            end = sheet_matches[idx + 1].start() if idx + 1 < len(sheet_matches) else len(text)
            pages.append({"page_number": idx + 1, "label": f"Sheet: {s_name}", "text": text[start:end].strip(), "has_image": False})
        return pages

    paragraphs = re.split(r'\n{2,}', text)
    pages, buf, buf_len = [], [], 0
    for para in paragraphs:
        is_major_heading = bool(re.match(r'^#{1,2}\s+\S', para.strip()))
        if buf and (buf_len + len(para) > chunk_size or (is_major_heading and buf_len > chunk_size * 0.45)):
            p_num = len(pages) + 1
            pages.append({"page_number": p_num, "label": f"หน้า {p_num}", "text": "\n\n".join(buf).strip(), "has_image": False})
            buf, buf_len = [para], len(para)
        else:
            buf.append(para)
            buf_len += len(para) + 2
    if buf:
        p_num = len(pages) + 1
        pages.append({"page_number": p_num, "label": f"หน้า {p_num}", "text": "\n\n".join(buf).strip(), "has_image": False})
    return annotate_pages_with_roles(pages)


def _attach_finding_pages(qa_findings: list[dict], pages_list: list[dict]) -> list[dict]:
    """Deterministically resolve page_number, page_label, and highlight_snippet for every QA finding."""
    import re
    if not qa_findings or not isinstance(qa_findings, list):
        return []
    total = len(pages_list)
    page_by_num = {int(p["page_number"]): p for p in pages_list if p.get("page_number")}
    norm_pages = [
        (int(p["page_number"]), p.get("label") or f"หน้า {p['page_number']}", re.sub(r'\s+', ' ', (p.get("text") or "")).lower())
        for p in pages_list
    ]

    def _extract_page_num_from_text(val):
        if not val:
            return None
        m = re.search(r'(?:หน้า|page|p\.)\s*[:#]?\s*(\d+)', str(val), re.I)
        if m:
            n = int(m.group(1))
            if 1 <= n <= max(total, 1):
                return n
        return None

    enriched = []
    for idx, raw_f in enumerate(qa_findings):
        f = dict(raw_f) if isinstance(raw_f, dict) else {"issue": str(raw_f)}
        f["finding_index"] = idx

        resolved_page = None
        raw_pn = f.get("page_number")
        if isinstance(raw_pn, int) and 1 <= raw_pn <= total:
            resolved_page = raw_pn
        elif isinstance(raw_pn, str) and raw_pn.strip().isdigit():
            cand = int(raw_pn.strip())
            if 1 <= cand <= total:
                resolved_page = cand

        if resolved_page is None:
            resolved_page = _extract_page_num_from_text(f.get("document_page")) or _extract_page_num_from_text(f.get("issue"))

        if resolved_page is None and f.get("document_page"):
            dp_low = str(f.get("document_page")).lower()
            for pn, lbl, _ in norm_pages:
                clean_lbl = lbl.replace("Sheet:", "").strip().lower()
                if clean_lbl and len(clean_lbl) >= 2 and clean_lbl in dp_low:
                    resolved_page = pn
                    break

        snippet = str(f.get("found_incorrect") or "").strip()
        clean_snippet = re.sub(r'^[\"\'\`“”]+|[\"\'\`“”]+$', '', snippet).strip()
        if clean_snippet in ("-", "ไม่มี", "N/A", "n/a", "ไม่ระบุ"):
            clean_snippet = ""

        if resolved_page is None and clean_snippet and len(clean_snippet) >= 4:
            norm_snip = re.sub(r'\s+', ' ', clean_snippet).lower()
            for pn, _, ntext in norm_pages:
                if norm_snip in ntext:
                    resolved_page = pn
                    break
            if resolved_page is None and len(norm_snip) >= 12:
                parts = [pt.strip() for pt in re.split(r'[,;\n\|/()]+', norm_snip) if len(pt.strip()) >= 8]
                parts.sort(key=len, reverse=True)
                for pt in parts[:4]:
                    for pn, _, ntext in norm_pages:
                        if pt in ntext:
                            resolved_page = pn
                            break
                    if resolved_page is not None:
                        break
            if resolved_page is None:
                tokens = [t for t in re.findall(r'[a-zA-Z0-9\u0E00-\u0E7F]{3,}', norm_snip) if len(t) >= 3][:10]
                if len(tokens) >= 2:
                    best_pn, best_score = None, 0
                    for pn, _, ntext in norm_pages:
                        hits = sum(1 for t in tokens if t in ntext)
                        if hits > best_score and hits >= max(2, len(tokens) // 2):
                            best_score = hits
                            best_pn = pn
                    resolved_page = best_pn

        f["page_number"] = resolved_page
        if resolved_page and resolved_page in page_by_num:
            f["page_label"] = page_by_num[resolved_page].get("label") or f"หน้า {resolved_page}"
            if not f.get("document_page") or str(f.get("document_page")).strip().lower().endswith((".pdf", ".xlsx", ".md", ".txt")):
                f["document_page"] = f["page_label"]
        else:
            f["page_label"] = "ภาพรวมทั้งเอกสาร"

        f["highlight_snippet"] = clean_snippet
        enriched.append(f)
    return enriched


def _build_page_issue_summary(qa_findings: list[dict], pages_list: list[dict]) -> dict:
    """Build per-page error counters so the UI can focus the user directly on pages with issues."""
    by_page = {}
    for p in annotate_pages_with_roles(pages_list):
        pn = int(p["page_number"])
        by_page[pn] = {
            "page_number": pn,
            "label": p.get("label") or f"หน้า {pn}",
            "page_role": p.get("page_role") or "content",
            "page_role_label": p.get("page_role_label") or "เนื้อหาหลัก",
            "is_frontmatter": bool(p.get("is_frontmatter")),
            "total_issues": 0,
            "critical_high": 0,
            "medium": 0,
            "low_info": 0,
            "has_image": bool(p.get("has_image"))
        }

    global_issues = 0
    for f in (qa_findings or []):
        pn = f.get("page_number")
        sev = str(f.get("severity") or "info").lower()
        if pn and int(pn) in by_page:
            slot = by_page[int(pn)]
            slot["total_issues"] += 1
            if sev in ("critical", "high"): slot["critical_high"] += 1
            elif sev == "medium": slot["medium"] += 1
            else: slot["low_info"] += 1
        else:
            global_issues += 1

    pages_ordered = [by_page[k] for k in sorted(by_page.keys())]
    error_pages = [p for p in pages_ordered if p["total_issues"] > 0]
    return {
        "total_pages": len(pages_ordered),
        "pages_with_issues_count": len(error_pages),
        "global_issues_count": global_issues,
        "pages": pages_ordered
    }

