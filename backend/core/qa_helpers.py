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
    numbered_sections = len(re.findall(r'(?m)^\s*(?:#{1,3}\s*)?\d+\.\d+\s+\S', raw))
    # A cover that names its approvers is still the cover, and a page with sections 1.1, 1.2 is content
    names_document = page_number == 1 and total_pages >= 5 and bool(re.search(r'(?:ชื่อเอกสาร|รหัสเอกสาร|document\s+(?:title|id|name))', low))
    if not has_req_ids and not names_document and numbered_sections < 2 and (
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
    """Join logical pages using role-annotated headers so AI never confuses cover/sign-off/TOC with main content,
    while preserving image/screenshot-only pages (common in UAT evidence PDFs) so total page numbering stays intact."""
    annotated = annotate_pages_with_roles(pages_list)
    chunks = []
    for p in annotated:
        txt = (p.get("text") or "").strip()
        pn = int(p.get("page_number") or 1)
        role_lbl = p.get("page_role_label") or "เนื้อหาหลัก"
        if not txt:
            if p.get("has_image"):
                chunks.append(f"--- [หน้า {pn} | {role_lbl}] ---\n[หน้าภาพประกอบ / หลักฐานหน้าจอ]")
            continue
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


def _extract_candidate_snippets_for_finding(f: dict) -> list[str]:
    """
    Extract exact searchable phrases/words from found_incorrect AND quoted strings inside issue
    (e.g. 'รหัสสมาตรฐานสากล' from \"พบคำผิด 'รหัสสมาตรฐานสากล'\") so page verification and
    highlighting never miss the real target word.
    """
    candidates = []
    seen = set()

    def _push(val: str):
        s = re.sub(r'^[\"\'\`“”‘’\s]+|[\"\'\`“”‘’\s]+$', '', str(val or '')).strip()
        if not s or len(s) < 2 or s.lower() in ("-", "ไม่มี", "n/a", "ไม่ระบุ", "none", "null"):
            return
        # Remove leading labels like "คำผิด:" or "พบ:"
        s_clean = re.sub(r'^(?:คำผิด|คำที่ผิด|ข้อความในเอกสาร|พบข้อความ|พบคำผิด|ข้อความ)\s*[:\-]\s*', '', s).strip()
        if s_clean and s_clean.lower() not in seen:
            seen.add(s_clean.lower())
            candidates.append(s_clean)

    raw_wrong = str(f.get("found_incorrect") or "").strip()
    if raw_wrong:
        _push(raw_wrong)
        # Also extract quoted phrases inside found_incorrect (e.g. "พบ 'รหัสสมาตรฐานสากล' ควรเป็น ...")
        for qm in re.findall(r'[\"\'“”‘’`]([^\"\'“”‘’`]{2,120})[\"\'“”‘’`]', raw_wrong):
            _push(qm)
        # Split on arrows like "รหัสสมาตรฐานสากล -> รหัสมาตรฐานสากล" and take the left side (actual wrong text)
        if any(sep in raw_wrong for sep in ("->", "→", "ควรเป็น", "(ควรเป็น")):
            left_part = re.split(r'(?:->|→|\(ควรเป็น|ควรเป็น)', raw_wrong, maxsplit=1)[0]
            _push(left_part)

    raw_issue = str(f.get("issue") or "").strip()
    if raw_issue:
        for qm in re.findall(r'[\"\'“”‘’`]([^\"\'“”‘’`]{2,120})[\"\'“”‘’`]', raw_issue):
            _push(qm)

    return candidates


def _filter_ocr_artifact_typo_findings(qa_findings: list[dict], pages_list: list[dict]) -> list[dict]:
    """
    Guard against false-positive spelling/typo findings caused by Vision OCR hallucinating a typo
    (e.g. 'รหัสสมาตรฐานสากล') when the PDF's own native embedded text actually contains the exact
    correct spelling ('รหัสมาตรฐานสากล').
    """
    if not qa_findings or not pages_list:
        return qa_findings or []

    all_native_norm = " ".join(
        re.sub(r'\s+', ' ', (p.get("native_text") or "")).lower()
        for p in pages_list
        if p.get("native_text")
    )
    if not all_native_norm.strip():
        return qa_findings

    filtered = []
    for f in qa_findings:
        if not isinstance(f, dict):
            filtered.append(f)
            continue
        ct_issue_low = f"{f.get('check_type') or ''} {f.get('issue') or ''}".lower()
        is_typo_finding = any(k in ct_issue_low for k in ["คำผิด", "สะกด", "typo", "spelling", "พิมพ์ผิด", "วรรณยุกต์"])
        if not is_typo_finding:
            filtered.append(f)
            continue

        wrong_cands = _extract_candidate_snippets_for_finding(f)
        correct_raw = str(f.get("correct_value") or "").strip()
        correct_cands = [re.sub(r'^[\"\'\`“”‘’\s]+|[\"\'\`“”‘’\s]+$', '', correct_raw).strip()]
        for qm in re.findall(r'[\"\'“”‘’`]([^\"\'“”‘’`]{2,120})[\"\'“”‘’`]', correct_raw):
            correct_cands.append(qm.strip())
        correct_cands = [c for c in correct_cands if len(c) >= 3]

        # Check target page's native text first, then full document native text
        pn = f.get("page_number")
        page_native = ""
        if pn and str(pn).isdigit():
            for p in pages_list:
                if int(p.get("page_number") or 0) == int(pn):
                    page_native = re.sub(r'\s+', ' ', (p.get("native_text") or "")).lower()
                    break
        native_pool = page_native if page_native else all_native_norm

        wrong_in_native = any(re.sub(r'\s+', ' ', wc).lower() in native_pool for wc in wrong_cands if len(wc) >= 3)
        correct_in_native = any(re.sub(r'\s+', ' ', cc).lower() in native_pool for cc in correct_cands)

        if correct_in_native and not wrong_in_native and wrong_cands:
            logger.info(
                f"Filtered false-positive OCR typo finding (PDF native text is already correct): "
                f"wrong={wrong_cands[0]!r}, correct={correct_cands[0]!r}"
            )
            continue
        filtered.append(f)
    return filtered


def _attach_finding_pages(qa_findings: list[dict], pages_list: list[dict]) -> list[dict]:
    """
    Deterministically resolve AND VERIFY page_number, page_label, and highlight_snippet for every QA finding.
    Crucially, even when the AI cites a page number (e.g. 'หน้า 10' due to off-by-1 PDF cover offset),
    we verify whether the quoted/incorrect snippet actually appears on that page — if not, we search
    neighboring pages (±1, ±2) first and auto-correct to the true page where the text lives!
    """
    import re
    if not qa_findings or not isinstance(qa_findings, list):
        return []
    total = len(pages_list)
    page_by_num = {int(p["page_number"]): p for p in pages_list if p.get("page_number")}
    max_pn = max(page_by_num.keys(), default=max(total, 1))
    norm_pages = [
        (int(p["page_number"]), p.get("label") or f"หน้า {p['page_number']}", re.sub(r'\s+', ' ', (p.get("text") or "")).lower())
        for p in pages_list
    ]
    norm_text_by_num = {pn: ntext for pn, _, ntext in norm_pages}

    def _extract_page_num_from_text(val):
        if not val:
            return None
        m = re.search(r'(?:หน้า|page|p\.)\s*[:#]?\s*(\d+)', str(val), re.I)
        if m:
            n = int(m.group(1))
            if 1 <= n <= max_pn:
                return n
        return None

    def _find_best_page_for_snippets(cands: list[str], claimed_pn: int | None):
        """Return (matched_page_num, matched_snippet) prioritizing exact matches & proximity to claimed_pn."""
        if not cands:
            return None, ""
        # Order pages: claimed_pn first, then ±1, ±2, then remaining pages in ascending order
        if claimed_pn and claimed_pn in norm_text_by_num:
            ordered_pns = sorted(
                norm_text_by_num.keys(),
                key=lambda p: (0 if p == claimed_pn else (1 if abs(p - claimed_pn) <= 2 else 2), abs(p - claimed_pn), p)
            )
        else:
            ordered_pns = sorted(norm_text_by_num.keys())

        # Pass 1: Exact substring match on candidate snippets (preferring claimed page, then ±1..2, then rest)
        for cand in cands:
            norm_cand = re.sub(r'\s+', ' ', cand).lower()
            if len(norm_cand) < 3:
                continue
            for pn in ordered_pns:
                if norm_cand in norm_text_by_num[pn]:
                    return pn, cand

        # Pass 2: Sub-clause match for long snippets (>= 12 chars)
        for cand in cands:
            norm_cand = re.sub(r'\s+', ' ', cand).lower()
            if len(norm_cand) < 12:
                continue
            parts = [pt.strip() for pt in re.split(r'[,;\n\|/()]+', norm_cand) if len(pt.strip()) >= 8]
            parts.sort(key=len, reverse=True)
            for pt in parts[:4]:
                for pn in ordered_pns:
                    if pt in norm_text_by_num[pn]:
                        return pn, pt

        # Pass 3: Token overlap match (only if claimed_pn was None)
        if claimed_pn is None:
            norm_snip = re.sub(r'\s+', ' ', cands[0]).lower()
            tokens = [t for t in re.findall(r'[a-zA-Z0-9\u0E00-\u0E7F]{3,}', norm_snip) if len(t) >= 3][:10]
            if len(tokens) >= 2:
                best_pn, best_score = None, 0
                for pn in ordered_pns:
                    ntext = norm_text_by_num[pn]
                    hits = sum(1 for t in tokens if t in ntext)
                    if hits > best_score and hits >= max(2, len(tokens) // 2):
                        best_score = hits
                        best_pn = pn
                if best_pn is not None:
                    return best_pn, cands[0]

        return None, ""

    enriched = []
    for idx, raw_f in enumerate(qa_findings):
        f = dict(raw_f) if isinstance(raw_f, dict) else {"issue": str(raw_f)}
        f["finding_index"] = idx

        claimed_page = None
        raw_pn = f.get("page_number")
        if isinstance(raw_pn, int) and 1 <= raw_pn <= max_pn:
            claimed_page = raw_pn
        elif isinstance(raw_pn, str) and raw_pn.strip().isdigit():
            cand = int(raw_pn.strip())
            if 1 <= cand <= max_pn:
                claimed_page = cand

        if claimed_page is None:
            claimed_page = (
                _extract_page_num_from_text(f.get("location"))
                or _extract_page_num_from_text(f.get("document_page"))
                or _extract_page_num_from_text(f.get("issue"))
            )

        if claimed_page is None and f.get("document_page"):
            dp_low = str(f.get("document_page")).lower()
            for pn, lbl, _ in norm_pages:
                clean_lbl = lbl.replace("Sheet:", "").strip().lower()
                if clean_lbl and len(clean_lbl) >= 2 and clean_lbl in dp_low:
                    claimed_page = pn
                    break

        cands = _extract_candidate_snippets_for_finding(f)
        matched_page, matched_snippet = _find_best_page_for_snippets(cands, claimed_page)

        resolved_page = claimed_page
        if matched_page is not None:
            if claimed_page is not None and matched_page != claimed_page:
                logger.info(
                    f"Auto-corrected off-by-{abs(matched_page - claimed_page)} finding page: "
                    f"หน้า {claimed_page} -> หน้า {matched_page} (matched snippet: {matched_snippet!r})"
                )
                # Update stale page number inside location / document_page if present
                for loc_key in ("location", "document_page"):
                    if f.get(loc_key):
                        f[loc_key] = re.sub(
                            rf'(หน้า\s*){claimed_page}\b',
                            rf'\g<1>{matched_page}',
                            str(f[loc_key])
                        )
            resolved_page = matched_page

        clean_snippet = matched_snippet or (cands[0] if cands else "")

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


_DOC_CODE_RE = re.compile(r'\b[A-Z]{2,6}(?:-[A-Z]{2,6}){0,2}-[A-Z]?\d{2,3}\b')


def _check_findings_against_document(qa_findings: list[dict], pages_list: list[dict]) -> list[dict]:
    """
    What the document itself can say about the AI's findings, by the codes they name (SCR-A18, BR-AM-10):
    - "the picture is missing" is dropped when a picture has its caption under the heading of that code
    - a page without the code the finding is located at becomes the page where that code has its heading
    - a code that is nowhere in the document came from somewhere else: a person is told so
    """
    pages = sorted((int(p['page_number']), p.get('text') or '') for p in (pages_list or []) if p.get('page_number') and p.get('page_role') != 'toc')
    whole = '\n'.join(text for _, text in pages)
    known = set(_DOC_CODE_RE.findall(re.sub(r'-\s+', '-', whole))) | set(_DOC_CODE_RE.findall(whole))
    if not known:
        return qa_findings
    headings = [(number, m.start(), m.group(1)) for number, text in pages
                for m in re.finditer(rf'(?m)^[#*\s]*({_DOC_CODE_RE.pattern})[ \t*]+\S', text)]

    def _bare(text):
        """Without spaces, vowels above or below and tone marks, which PDFs often put in the wrong place."""
        return re.sub(r'[\s\-\u0e31\u0e34-\u0e3a\u0e47-\u0e4e]+', '', str(text or '')).lower()

    def section(code):
        """The text from the only heading of the code to the next heading of the same kind."""
        own = [i for i, h in enumerate(headings) if h[2] == code]
        if len(own) != 1:
            return ''
        kind = code.split('-')[0]
        number, at, _ = headings[own[0]]
        end = next((h for h in headings[own[0] + 1:] if h[2].split('-')[0] == kind), (pages[-1][0], len(pages[-1][1]), ''))
        return '\n'.join(text[at if n == number else 0:end[1] if n == end[0] else None] for n, text in pages if number <= n <= end[0])

    kept = []
    for f in qa_findings or []:
        said = ' '.join(str(f.get(k) or '') for k in ('issue', 'location', 'document_page', 'correct_value', 'recommendation'))
        said = re.sub(r'\S+\.(?:pdf|docx?|md|txt|xlsx?)\b', ' ', said, flags=re.I)
        codes = list(dict.fromkeys(_DOC_CODE_RE.findall(said)))
        if re.search(r'(?:ขาด|ไม่มี|ไม่พบ)\s*(?:ภาพ|รูป|mockup|wireframe)', str(f.get('issue') or ''), re.I):
            screens = [c for c in codes if c.startswith(('SCR', 'UI'))]
            if screens and all(re.search(r'(?m)^\W*(?:รูป|ภาพ|Figure)\S*\s*(?:\(|\d)', section(c)) for c in screens):
                logger.info(f"Dropped a finding about a missing picture that is there: {screens}")
                continue
        place = str(f.get('location') or '') + ' ' + str(f.get('document_page') or '')
        at = [c for c in codes if c in place]
        text_of = dict(pages)
        page = f.get('page_number')
        homes = {h[0] for h in headings if at and h[2] == at[0]}
        if page in text_of and len(at) == 1 and len(homes) == 1 and page not in homes and at[0] not in text_of[page] and at[0] not in str(f.get('found_incorrect') or ''):
            home = homes.pop()
            quote = _bare(f.get('found_incorrect'))
            if len(quote) < 3 or quote in _bare(text_of[home]):
                for key in ('location', 'document_page', 'page_label'):
                    if f.get(key):
                        f[key] = re.sub(rf'(หน้า\s*){page}\b', rf'\g<1>{home}', str(f[key]))
                f['page_number'] = home
        strange = [c for c in codes if c not in known]
        if strange:
            f['recommendation'] = f"{f.get('recommendation') or ''} (รหัส {', '.join(strange)} ไม่มีในเอกสารนี้ AI อาจจำมาจากเอกสารอื่น ให้คนตรวจก่อนแก้)".strip()
            f['needs_review'] = True
        kept.append(f)
    return kept


def attach_page_highlight_boxes(pages_list: list[dict], qa_findings: list[dict], page_boxes_map: dict | None = None) -> list[dict]:
    """
    Compute normalized [0..1] highlight overlay rectangles (`highlight_boxes`) on every page image
    for each finding on that page.
    - Uses real PDFium line bounding boxes when available (pixel-accurate overlay on PDF image!)
    - Falls back to proportional text-line position when no PDFium boxes exist (scanned/legacy docs)
    """
    if not pages_list:
        return pages_list or []

    findings_by_page = {}
    for f in (qa_findings or []):
        pn = f.get("page_number")
        if pn and str(pn).isdigit():
            findings_by_page.setdefault(int(pn), []).append(f)

    boxes_lookup = page_boxes_map if isinstance(page_boxes_map, dict) else {}

    for p in pages_list:
        pn = int(p.get("page_number") or 0)
        p_findings = findings_by_page.get(pn, [])
        if not p_findings:
            p["highlight_boxes"] = []
            continue

        line_boxes = p.get("line_boxes") or boxes_lookup.get(str(pn)) or boxes_lookup.get(pn) or []
        page_lines = [ln for ln in (p.get("text") or "").splitlines() if ln.strip()]
        total_lines = max(len(page_lines), 1)
        hl_boxes = []

        for f in p_findings:
            f_idx = f.get("finding_index", 0)
            sev = str(f.get("severity") or "info").lower()
            cands = _extract_candidate_snippets_for_finding(f)
            if f.get("highlight_snippet") and f["highlight_snippet"] not in cands:
                cands.insert(0, f["highlight_snippet"])

            matched_box = None
            matched_snippet_str = cands[0] if cands else (f.get("issue") or "")

            # 1) Try matching against real PDFium line boxes
            if line_boxes and cands:
                for cand in cands:
                    norm_c = re.sub(r'\s+', ' ', cand).lower()
                    if len(norm_c) < 2:
                        continue
                    for lb in line_boxes:
                        lb_txt = re.sub(r'\s+', ' ', str(lb.get("text") or "")).lower()
                        pos = lb_txt.find(norm_c)
                        if pos >= 0:
                            # Refine horizontal sub-box proportionally along the line width
                            lb_len = max(len(lb_txt), 1)
                            sub_x = float(lb["x"]) + float(lb["w"]) * (pos / lb_len)
                            sub_w = max(0.06, float(lb["w"]) * (len(norm_c) / lb_len) + 0.015)
                            sub_x = max(0.01, min(0.95, sub_x - 0.005))
                            sub_w = min(1.0 - sub_x - 0.01, sub_w)
                            matched_box = {
                                "x": round(sub_x, 4),
                                "y": round(max(0.0, float(lb["y"]) - 0.004), 4),
                                "w": round(sub_w, 4),
                                "h": round(min(0.14, max(0.022, float(lb["h"]) + 0.008)), 4),
                                "exact": True
                            }
                            matched_snippet_str = cand
                            break
                    if matched_box:
                        break

                # Token-overlap fallback on PDFium line boxes
                if not matched_box:
                    tokens = [t for t in re.findall(r'[a-zA-Z0-9\u0E00-\u0E7F]{3,}', " ".join(cands).lower())][:8]
                    if tokens:
                        best_lb, best_hits = None, 0
                        for lb in line_boxes:
                            lb_txt = str(lb.get("text") or "").lower()
                            hits = sum(1 for t in tokens if t in lb_txt)
                            if hits > best_hits:
                                best_hits = hits
                                best_lb = lb
                        if best_lb and best_hits >= 1:
                            matched_box = {
                                "x": round(float(best_lb["x"]), 4),
                                "y": round(max(0.0, float(best_lb["y"]) - 0.004), 4),
                                "w": round(max(0.08, float(best_lb["w"])), 4),
                                "h": round(min(0.14, max(0.024, float(best_lb["h"]) + 0.008)), 4),
                                "exact": True
                            }

            # 2) Proportional text-line fallback (for legacy/scanned pages without PDFium boxes)
            if not matched_box and page_lines and cands:
                for cand in cands:
                    norm_c = re.sub(r'\s+', ' ', cand).lower()
                    if len(norm_c) < 2:
                        continue
                    for l_idx, ln in enumerate(page_lines):
                        ln_low = re.sub(r'\s+', ' ', ln).lower()
                        pos = ln_low.find(norm_c)
                        if pos >= 0:
                            est_y = 0.09 + (l_idx / total_lines) * 0.80
                            ln_len = max(len(ln_low), 1)
                            est_x = 0.08 + 0.82 * (pos / ln_len)
                            est_w = max(0.12, min(0.84 - (est_x - 0.08), 0.82 * (len(norm_c) / ln_len) + 0.04))
                            matched_box = {
                                "x": round(max(0.06, min(0.84, est_x)), 4),
                                "y": round(max(0.06, min(0.90, est_y)), 4),
                                "w": round(min(0.88, est_w), 4),
                                "h": 0.036,
                                "exact": False
                            }
                            matched_snippet_str = cand
                            break
                    if matched_box:
                        break

            if matched_box:
                hl_boxes.append({
                    **matched_box,
                    "finding_index": f_idx,
                    "severity": sev,
                    "issue": str(f.get("issue") or "")[:140],
                    "snippet": str(matched_snippet_str)[:100]
                })

        p["highlight_boxes"] = hl_boxes
        # Don't bloat JSON responses with raw line_boxes array
        p.pop("line_boxes", None)

    return pages_list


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

