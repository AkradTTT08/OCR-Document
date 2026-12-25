"""
MCP Server สำหรับระบบ Spectra QA - Agent QA Consult
ใช้สำหรับเชื่อมต่อ AI Agents ภายนอก (เช่น Claude Desktop, Cursor, Custom Agents)
ผ่านโปรโตคอล Model Context Protocol (MCP) เพื่อทำหน้าที่เป็น QA Consult Agent โดยเฉพาะ
"""
import os
import sys
import io
import json
import logging
import socket
import ipaddress
from urllib.parse import urlparse
from PIL import Image

from mcp.server.fastmcp import Context, FastMCP

# ตั้งค่า Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("mcp_qa_consult_server")

try:
    import gemini_utils  # noqa: F401  installs the cheap-model guard on the Gemini SDK
except Exception as _guard_err:
    logger.warning(f"Gemini model guard not installed: {_guard_err}")

# สร้าง MCP Server
mcp = FastMCP("Spectra QA Consult Server", host="0.0.0.0")

# ==========================================
# Helper Utilities & Security
# ==========================================

def _is_url(path: str) -> bool:
    try:
        result = urlparse(path)
        return all([result.scheme, result.netloc])
    except ValueError:
        return False

def _is_safe_url(url: str) -> bool:
    """ตรวจสอบ SSRF ป้องกันไม่ให้เข้าถึง Private/Local IP"""
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname
        if not hostname:
            return False
        
        # Resolve to IP
        ip = socket.gethostbyname(hostname)
        ip_obj = ipaddress.ip_address(ip)
        
        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local:
            logger.warning(f"SSRF Blocked: Attempted to access private IP {ip}")
            return False
            
        return True
    except Exception as e:
        logger.warning(f"URL Resolution failed: {e}")
        return False


# ------------------------------------------
# Who is calling: every tool needs the caller's personal API key and only gives that person's projects.
# Same rules as the web APIs (core/project_access.py). A new tool must call _authenticate or _authorize
# first; tests/test_mcp_tools_need_key.py fails when one does not.
# ------------------------------------------
_KEY_REQUIRED = ("ต้องเชื่อมต่อ MCP ด้วย API Key ส่วนตัว (sqa_...) — ขอจากผู้ดูแลในเมนู QA Member แล้วใส่เป็น header "
                 "'Authorization: Bearer sqa_...' (หรือ env SPECTRA_API_KEY เมื่อรันแบบ stdio)")
_KEY_INVALID = "API Key ไม่ถูกต้อง ถูกยกเลิกแล้ว หรือบัญชีถูกปิดใช้งาน — ขอ Key ใหม่จากผู้ดูแลในเมนู QA Member"
_PROJECT_DENIED = "ไม่พบโปรเจกต์นี้ หรือคุณไม่มีสิทธิ์เข้าถึง — ใช้ list_projects เพื่อดูโปรเจกต์ที่คุณใช้ได้"


_MENUS = {"qa_automate": "QA Test Automation", "qa_security": "QA Security"}


def _error(message, code):
    return json.dumps({"status": "ERROR", "code": code, "message": message}, ensure_ascii=False)


def _authenticate(ctx, menu=None):
    """Returns (caller, error_json); exactly one is None. caller: id, key, projects (None = every project).
    menu: the web menu this work belongs to; the caller must have it, as on the web page."""
    from core.auth import decode_api_token, has_menu_access
    from core.project_access import project_keys_for
    key = mcp_automation._caller_key(ctx)
    if not key.startswith("sqa_"):
        return None, _error(_KEY_REQUIRED, "API_KEY_REQUIRED")
    payload = decode_api_token(key)
    if not payload or not payload.get("user_id"):
        return None, _error(_KEY_INVALID, "API_KEY_INVALID")
    ok, _, code = has_menu_access(payload, *([menu] if menu else []), required_scopes=("mcp", "api"))
    if not ok:
        message = {
            "PASSWORD_CHANGE_REQUIRED": "ต้องเปลี่ยนรหัสผ่านในหน้าเว็บ Spectra ก่อนจึงจะใช้ API Key ได้",
            "MENU_FORBIDDEN": f"บัญชีนี้ไม่มีสิทธิ์เมนู {_MENUS.get(menu, menu)} — ขอสิทธิ์จากผู้ดูแลในเมนู QA Member",
        }.get(code, "API Key นี้ไม่ได้เปิดสิทธิ์ใช้งาน MCP (scope mcp)")
        return None, _error(message, code)
    return {"id": str(payload["user_id"]), "user": str(payload.get("user") or payload["user_id"]), "key": key, "projects": project_keys_for(payload)}, None


def _may_use(caller, project_id, project_code=None) -> bool:
    from core.project_access import keys_allow
    return keys_allow(caller["projects"], project_id, project_code)


def _authorize(ctx, project, menu=None):
    """Returns (caller, (project_id, name, code), error_json) for a tool that works on one project."""
    caller, err = _authenticate(ctx, menu)
    if err:
        return None, None, err
    found = _resolve_project(project, caller["projects"])
    if not found[0]:
        return None, None, _error(_PROJECT_DENIED, "PROJECT_FORBIDDEN")
    return caller, found, None


def _authorize_security(ctx, project=""):
    """Returns (caller, project_id, error_json) for QA Security tools, where the project is optional
    ("" = the result is only returned to the caller, not saved to a project)."""
    if str(project or "").strip():
        caller, found, err = _authorize(ctx, project, "qa_security")
        return caller, found[0] if found else "", err
    caller, err = _authenticate(ctx, "qa_security")
    return caller, "", err


def _full_access_only(caller, what):
    """Error for data that belongs to no project, or to any of them: only for people who see every project."""
    if caller["projects"] is None:
        return None
    return _error(f"{what} ใช้ได้เฉพาะผู้ที่มีสิทธิ์ทุกโปรเจกต์", "FULL_ACCESS_REQUIRED")


def _server_file_error(ctx, caller):
    """A path is read on the machine running this server. Over HTTP that is Spectra's server, which holds
    every project's files; a local stdio server only reads its own user's computer."""
    try:
        remote = ctx is not None and ctx.request_context.request is not None
    except Exception:
        remote = False
    return _full_access_only(caller, "การอ่านไฟล์บนเซิร์ฟเวอร์ Spectra") if remote else None

# ==========================================
# Tool 1: OCR & Document Extraction
# ==========================================

@mcp.tool()
def ocr_document(source: str, lang: str = "tha+eng", ctx: Context = None) -> str:
    """
    Extracts structured text/markdown from a document (PDF or Image) using GLM-OCR / Vision OCR.
    
    Args:
        source: A direct HTTP/HTTPS URL to the file, or an absolute path on the machine running this server
            (on the shared Spectra server, only for users with access to every project).
        lang: Language for extraction (default 'tha+eng').
        
    Returns:
        The extracted markdown text from the document.
    """
    caller, err = _authenticate(ctx)
    if not err and not _is_url(source):
        err = _server_file_error(ctx, caller)
    if err:
        return err
    from ocr_engine import ocr_pdf_bytes, ocr_image
    
    logger.info(f"Processing OCR request for source: {source}")
    file_bytes = None
    is_pdf = False
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB
    
    if _is_url(source):
        if not _is_safe_url(source):
            return "Error: URL is not safe or accesses a private internal network."
            
        try:
            import requests
            logger.info("Downloading file from URL...")
            response = requests.get(source, stream=True, timeout=30)
            response.raise_for_status()
            
            content_length = response.headers.get('Content-Length')
            if content_length and int(content_length) > MAX_FILE_SIZE:
                return "Error: File size exceeds the 50MB limit."
                
            downloaded_bytes = io.BytesIO()
            size = 0
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    downloaded_bytes.write(chunk)
                    size += len(chunk)
                    if size > MAX_FILE_SIZE:
                        return "Error: File size exceeds the 50MB limit."
            
            file_bytes = downloaded_bytes.getvalue()
            content_type = response.headers.get('Content-Type', '').lower()
            if 'pdf' in content_type or source.lower().endswith('.pdf'):
                is_pdf = True
        except Exception as e:
            return f"Error downloading file from URL: {str(e)}"
    else:
        if not os.path.exists(source):
            return f"Error: Local file not found at path {source}"
            
        try:
            with open(source, 'rb') as f:
                file_bytes = f.read()
            if source.lower().endswith('.pdf'):
                is_pdf = True
        except Exception as e:
            return f"Error reading local file: {str(e)}"
            
    try:
        extracted_text = ""
        if is_pdf:
            logger.info("Processing as PDF (Hybrid Native Text + Direct-to-Gemini Native PDF)...")
            src_fname = os.path.basename(source) if not _is_url(source) else (source.split('/')[-1] or 'mcp_document.pdf')
            results = ocr_pdf_bytes(
                file_bytes,
                lang=lang,
                filename=src_fname,
                prefer_native_text=True,
                max_workers=3,
            )
            page_items = []
            for page in results:
                p_num = page.get('page_number')
                raw_txt = (page.get('text') or '').strip()
                has_err = bool(page.get('error')) or raw_txt.startswith('❌')
                if has_err:
                    err_detail = str(page.get('error') or raw_txt).lstrip('❌').strip()
                    extracted_text += f"\n\n--- Error on Page {p_num} ---\n{err_detail}"
                else:
                    page_items.append({'page_number': p_num, 'text': raw_txt})
            if page_items:
                try:
                    from core.qa_helpers import annotate_pages_with_roles, format_pages_with_role_headers
                    extracted_text = format_pages_with_role_headers(annotate_pages_with_roles(page_items)) + extracted_text
                except Exception:
                    extracted_text = "\n\n".join(
                        f"--- [หน้า {p['page_number']}] ---\n{p['text']}" for p in page_items
                    ) + extracted_text
        else:
            logger.info("Processing as Image...")
            image = Image.open(io.BytesIO(file_bytes))
            result = ocr_image(image, lang=lang)
            raw_img_txt = (result.get('text') or '').strip()
            if (result.get('error')) or raw_img_txt.startswith('❌'):
                return f"Error during OCR: {result.get('error') or raw_img_txt}"
            extracted_text = raw_img_txt
            
        logger.info("OCR Processing complete.")
        
        # Ingest document if filename is available
        try:
            from db_ingestion import ingest_markdown_document
            filename = os.path.basename(source) if not _is_url(source) else source.split('/')[-1]
            if not filename:
                filename = "mcp_scanned_document.md"
            ingest_markdown_document(filename, extracted_text.strip())
        except Exception as ingest_error:
            logger.warning(f"Note: Document ingestion skipped or failed: {ingest_error}")
            
        return extracted_text.strip()
        
    except Exception as e:
        return f"Unexpected error during OCR processing: {str(e)}"

def _resolve_project(project_id_or_code: str, allowed=None):
    """Resolves project ID, name, and code from UUID, project_code, or project_name.
    allowed: only look among these project ids/codes (None = every project), so that a name shared by
    two projects cannot lead to the one the caller may not see.
    Returns ("", "", "") when the project cannot be matched to an existing project."""
    if not project_id_or_code:
        return "", "", ""
    try:
        from db_ingestion import get_projects
        projects = get_projects()
        if allowed is not None:
            from core.project_access import keys_allow
            projects = [p for p in projects if keys_allow(allowed, p.get("id"), p.get("project_code"))]
        clean_target = str(project_id_or_code).strip().lower()
        for p in projects:
            p_id = str(p.get("id") or p.get("project_id", "")).strip().lower()
            p_code = str(p.get("project_code", "")).strip().lower()
            p_name = str(p.get("name") or p.get("project_name", "")).strip().lower()
            if clean_target in [p_id, p_code, p_name]:
                return str(p.get("id") or p.get("project_id")), (p.get("name") or p.get("project_name") or "Project"), (p.get("project_code") or "")
        logger.warning(f"MCP: project '{project_id_or_code}' not found")
        return "", "", ""
    except Exception as e:
        logger.warning(f"Error resolving project: {e}")
        return "", "", ""

# ==========================================
# Tool 2: Project & Group Management
# ==========================================

@mcp.tool()
def list_projects(ctx: Context = None) -> str:
    """
    Retrieves the list of QA projects you have access to.
    Returns project ID, code, name, description, status, and document counts.
    """
    try:
        caller, err = _authenticate(ctx)
        if err:
            return err
        from db_ingestion import get_projects
        projects = [p for p in get_projects() if _may_use(caller, p.get("id"), p.get("project_code"))]
        return json.dumps(projects, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Error in list_projects: {e}", exc_info=True)
        return json.dumps({"status": "ERROR", "message": str(e)})

@mcp.tool()
def list_groups(project_id: str = None, ctx: Context = None) -> str:
    """
    Retrieves the list of existing QA Groups in a given project.
    
    Args:
        project_id: (Optional) The UUID or Code of the project. If not provided, lists the QA groups of every project you have access to.
        
    Returns:
        JSON list of existing groups (group_name, group_type, project_id, project_code, created_at).
    """
    try:
        caller, err = _authenticate(ctx)
        if err:
            return err
        from db_ingestion import get_qa_groups
        resolved_pid = None
        if project_id:
            resolved_pid, _, _ = _resolve_project(project_id, caller["projects"])
            if not resolved_pid:
                return _error(_PROJECT_DENIED, "PROJECT_FORBIDDEN")
        groups = [g for g in get_qa_groups(project_id=resolved_pid)
                  if _may_use(caller, g.get("project_id"), g.get("project_code"))]
        return json.dumps(groups, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Error in list_groups: {e}", exc_info=True)
        return json.dumps({"status": "ERROR", "message": str(e)})

# ==========================================
# Tool 3: Project Context & Knowledge Base (RAG)
# ==========================================

@mcp.tool()
def get_project_context(project_id: str, query: str = "", ctx: Context = None) -> str:
    """
    Fetches the Knowledge Base (RAG) context, active Markdown documents, and golden reference data for a given project.
    Only retrieves resources that exist within that specific project.
    
    Args:
        project_id: The UUID or Code of the project.
        query: (Optional) A specific search query to retrieve semantic matching document chunks.
        
    Returns:
        JSON string containing the project documents list and relevant RAG context chunks.
    """
    try:
        _, project, err = _authorize(ctx, project_id)
        if err:
            return err
        resolved_pid, proj_name, proj_code = project
        from db_ingestion import get_project_markdown_documents_summary, search_knowledge_base, get_kb_feedback_memories
        
        # 1. Available MD Documents in this project only
        docs_summary = get_project_markdown_documents_summary(resolved_pid, limit=20)
        
        # 2. Semantic Search strictly scoped to this project (Hybrid + Golden Boost)
        search_chunks = []
        if query and query.strip():
            search_chunks = search_knowledge_base(query_text=query, project_id=resolved_pid, top_k=6)

        # 3. Persistent AI Self-Learning Memories / Domain Corrections for this project
        feedback_memories = get_kb_feedback_memories(project_id=resolved_pid, limit=15)
            
        result = {
            "project_id": resolved_pid,
            "project_code": proj_code,
            "project_name": proj_name,
            "available_documents": docs_summary,
            "relevant_knowledge_chunks": search_chunks,
            "ai_feedback_memories": feedback_memories
        }
        return json.dumps(result, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Error in get_project_context: {e}", exc_info=True)
        return json.dumps({"status": "ERROR", "message": str(e)})

# ==========================================
# Tool 4: QA Skills & Standards
# ==========================================

@mcp.tool()
def get_qa_skills(skill_id: str = None, ctx: Context = None) -> str:
    """
    Retrieves the list of active QA consulting skills, guidelines, and review standards.
    
    Args:
        skill_id: (Optional) Specific skill UUID or name to fetch detailed instructions for.
    """
    _, err = _authenticate(ctx)
    if err:
        return err
    try:
        from db_ingestion import get_db_connection
        conn = get_db_connection()
        cur = conn.cursor()
        
        if skill_id:
            cur.execute(
                "SELECT skill_id, skill_name, skill_description, markdown_instructions, target_doc_type "
                "FROM agent_skills WHERE (skill_id::text = %s OR skill_name ILIKE %s) AND COALESCE(is_active, TRUE) = TRUE LIMIT 1",
                (skill_id, f"%{skill_id}%")
            )
            row = cur.fetchone()
            if row:
                res = {
                    "skill_id": str(row[0]),
                    "skill_name": row[1],
                    "description": row[2],
                    "markdown_instructions": row[3],
                    "target_doc_type": row[4]
                }
            else:
                res = {"status": "NOT_FOUND", "message": f"Skill '{skill_id}' not found."}
        else:
            cur.execute(
                "SELECT skill_id, skill_name, skill_description, target_doc_type "
                "FROM agent_skills WHERE is_active = TRUE ORDER BY skill_name ASC;"
            )
            rows = cur.fetchall()
            res = [
                {
                    "skill_id": str(r[0]),
                    "skill_name": r[1],
                    "description": r[2],
                    "target_doc_type": r[3]
                }
                for r in rows
            ]
            
        cur.close()
        conn.close()
        return json.dumps(res, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Error in get_qa_skills: {e}", exc_info=True)
        return json.dumps({"status": "ERROR", "message": str(e)})

# ==========================================
# Tool 5: QA Consult (Deep Audit & Cross-check)
# ==========================================

def _qa_consult_context(project_id, document_content, group_name="General", doc_type=None,
                        skill_id=None, filename="MCP_Audited_Document.md", instruction=""):
    """Everything the audit needs, built by Spectra without any LLM call: project, Knowledge Base
    (local embeddings), feedback memory, AI Skill, previous round, instruction and page map.
    None when the project is not found."""
    from orchestrator.state import QAState
    from db_ingestion import (
        search_knowledge_base,
        get_latest_qa_transaction,
        get_project_markdown_documents_summary,
        format_kb_feedback_memory_context
    )
    # 1. Resolve Project
    resolved_pid, project_name, project_code = _resolve_project(project_id)
    if not resolved_pid:
        return None
    
    # 2. Retrieve project documents and knowledge base context (Scoped ONLY to this project)
    available_md_docs = get_project_markdown_documents_summary(resolved_pid, limit=20)
    
    is_explicit = bool(doc_type and doc_type.strip())
    kb_chunks = search_knowledge_base(
        query_text=document_content[:2000],
        doc_type=[doc_type] if is_explicit else None,
        project_id=resolved_pid,
        top_k=6
    )
    
    import requirement_check
    kb_context = ""
    try:
        kb_context = requirement_check.baseline_context(requirement_check.load_requirements(resolved_pid, filename))
    except Exception as req_err:
        logger.warning(f"Failed to load the project requirements: {req_err}")
    memory_ctx = format_kb_feedback_memory_context(resolved_pid, limit=12)
    if memory_ctx:
        kb_context += memory_ctx + "\n"
    if kb_chunks:
        kb_context += f"=== ข้อมูลอ้างอิงจากฐานข้อมูลโครงการ {project_name} ({project_code}) ===\n"
        for c in kb_chunks:
            cat_lbl = c.get('doc_category') or c.get('doc_type', '')
            golden_lbl = " | Golden Data" if c.get('is_golden_data') else ""
            kb_context += f"- [Source: {c.get('filename', 'Doc')} | Category: {cat_lbl}{golden_lbl}]: {c.get('chunk_text', '')}\n\n"
            
    # 3. Retrieve Active AI Skill instructions if skill_id provided (supports single or comma-separated IDs/names)
    skill_instructions = ""
    if skill_id:
        _conn = None
        _cur = None
        try:
            from db_ingestion import get_db_connection
            req_tokens = [s.strip() for s in str(skill_id).split(',') if s.strip()]
            if req_tokens:
                _conn = get_db_connection()
                _cur = _conn.cursor()
                _cur.execute(
                    """
                    SELECT skill_name, target_doc_type, markdown_instructions
                    FROM agent_skills
                    WHERE (skill_id::text = ANY(%s) OR skill_name = ANY(%s))
                      AND COALESCE(is_active, TRUE) = TRUE
                    """,
                    (req_tokens, req_tokens)
                )
                _srows = _cur.fetchall()
                if not _srows and len(req_tokens) == 1:
                    _cur.execute(
                        "SELECT skill_name, target_doc_type, markdown_instructions FROM agent_skills "
                        "WHERE skill_name ILIKE %s AND COALESCE(is_active, TRUE) = TRUE LIMIT 1",
                        (f"%{req_tokens[0]}%",)
                    )
                    _srows = _cur.fetchall()
                if _srows:
                    skill_instructions = "\n\n".join(
                        f"### Skill: {r[0]} ({r[1] or 'General'})\n{r[2]}" for r in _srows if r[2]
                    )
        except Exception as s_err:
            logger.warning(f"Failed to fetch skill instructions: {s_err}")
        finally:
            if _cur: _cur.close()
            if _conn: _conn.close()
            
    # 4. Fetch previous transaction in this group if exists
    prev_report_context = ""
    try:
        prev_tx = get_latest_qa_transaction(resolved_pid, filename=filename, group_name=group_name)
        if prev_tx:
            prev_findings_text = ""
            if prev_tx.get('qa_findings'):
                prev_findings_text = "\n### ประเด็นที่พบในรอบก่อนหน้า:\n" + "\n".join([
                    f"- [{f.get('severity','Info')}] {f.get('issue','')} (ข้อเสนอแนะ: {f.get('recommendation','-')})"
                    for f in (prev_tx.get('qa_findings') or [])[:10]
                ])
            prev_report_context = f"=== ประวัติการตรวจสอบรอบก่อนหน้าในกลุ่ม '{group_name}' ===\n{prev_findings_text}\n\n{prev_tx.get('qa_report','')}\n"
    except Exception as ptx_err:
        logger.warning(f"Could not fetch prev transaction: {ptx_err}")
        
    # 5. Formulate consult instruction
    full_instruction = (
        f"กรุณาวิเคราะห์และจัดทำรายงาน QA Consult Audit Report สำหรับโครงการ '{project_name}' ({project_code}) ในกลุ่ม '{group_name}':\n"
        f"1. ความสอดคล้อง (Conformity): ตรวจสอบความสอดคล้องกับเอกสารอ้างอิงและมาตรฐานในโครงการเท่านั้น\n"
        f"2. จุดที่พบข้อผิดพลาดหรือขัดแย้ง (Discrepancies / Errors): มีส่วนใดที่ไม่ตรงกับฐานข้อมูลโครงการ หรือผิดมาตรฐาน\n"
        f"3. สิ่งที่ขาดหายไป (Missing Information): ข้อมูลสำคัญหรือเงื่อนไขทางเทคนิคที่ควรมี\n"
        f"4. ข้อเสนอแนะแนวทางปรับปรุง (Recommendations)\n\n"
    )
    if is_explicit:
        full_instruction += f"ประเภทเอกสารเป้าหมาย: {doc_type}\n"
    elif available_md_docs:
        full_instruction += f"เอกสารอ้างอิงในโครงการที่มี ({len(available_md_docs)} รายการ):\n"
        for idx, d in enumerate(available_md_docs, 1):
            full_instruction += f"- {idx}. {d['filename']} (หมวดหมู่: {d['category']})\n"
            
    if instruction:
        full_instruction += f"\nคำสั่งหรือข้อกำหนดเพิ่มเติมจากผู้ใช้:\n{instruction}\n"
        
    # Build Structure-Aware Page Map for MCP document_content
    pages_list = []
    enriched_doc_content = document_content
    try:
        from core.qa_helpers import (
            _split_text_into_logical_pages,
            annotate_pages_with_roles,
            build_document_structure_map,
        )
        pages_list = annotate_pages_with_roles(_split_text_into_logical_pages(document_content or "", filename=filename or ""))
        s_map = build_document_structure_map(pages_list)
        if s_map and not (enriched_doc_content or "").startswith("=== แผนผังโครงสร้างหน้าเอกสาร"):
            enriched_doc_content = f"{s_map}\n\n{enriched_doc_content}"
    except Exception as sm_err:
        logger.debug(f"MCP structure map skipped: {sm_err}")

    state = QAState(
        project_id=resolved_pid,
        project_name=project_name,
        doc_type=doc_type if is_explicit else "ไม่ระบุ (Auto-detect)",
        skill_instructions=skill_instructions,
        kb_context=kb_context,
        prev_report_context=prev_report_context,
        original_text=enriched_doc_content,
        instruction=full_instruction
    )
    
    return {
        "state": state, "pages_list": pages_list, "enriched_doc_content": enriched_doc_content,
        "resolved_pid": resolved_pid, "project_name": project_name, "project_code": project_code,
        "is_explicit": is_explicit,
    }


def _qa_consult_impl(
    project_id: str,
    document_content: str,
    group_name: str = "General",
    group_type: str = "Project Plan",
    doc_type: str = None,
    skill_id: str = None,
    email: str = None,
    filename: str = "MCP_Audited_Document.md",
    instruction: str = ""
) -> str:
    """
    Runs the Agent QA Consult multi-agent analysis to audit, cross-examine, and review a document against the project's knowledge base.
    Evaluates Exit Criteria according to the selected Group/Project and saves the result to QA transactions.
    
    Args:
        project_id: (Required) The UUID or Project Code of the project.
        document_content: (Required) The full markdown/text content of the document to audit.
        group_name: (Optional) The QA Group name in the project (e.g., 'Sprint 1', 'General'). Defaults to 'General'.
        group_type: (Optional) The QA Group type (e.g., 'Project Plan', 'Sprint 1', 'Release'). Defaults to 'Project Plan'.
        doc_type: (Optional) Type of document (e.g., 'Requirement', 'SRS', 'SDD', 'TestCase', 'Usermanual', 'UAT'). If not provided, automatically detected.
        skill_id: (Optional) Specific AI Skill ID or skill name to guide the audit.
        email: (Optional) User email to record with the transaction and receive report.
        filename: (Optional) Name of the document (e.g., 'MOM_REQ_01.pdf').
        instruction: (Optional) Custom review instructions or specific focus points.
        
    Returns:
        Structured QA Audit Report covering Conformity, Errors/Discrepancies, Missing Requirements, Exit Criteria Evaluation, and Actionable Recommendations.
    """
    try:
        from orchestrator.pipeline import run_qa_consult
        from db_ingestion import save_qa_transaction

        ctx = _qa_consult_context(project_id, document_content, group_name=group_name, doc_type=doc_type,
                                  skill_id=skill_id, filename=filename, instruction=instruction)
        if not ctx:
            return json.dumps({
                "status": "ERROR",
                "message": f"Project '{project_id}' not found. Use list_projects to get a valid project UUID or project_code."
            }, ensure_ascii=False)
        state = ctx["state"]
        pages_list = ctx["pages_list"]
        enriched_doc_content = ctx["enriched_doc_content"]
        resolved_pid, project_name, project_code = ctx["resolved_pid"], ctx["project_name"], ctx["project_code"]

        result_state = run_qa_consult(state)
        
        if result_state.status == "failed":
            return json.dumps({
                "status": "ERROR",
                "message": f"QA Consult failed: {result_state.error}"
            }, ensure_ascii=False)
            
        qa_report_content = getattr(result_state, 'report', None) or getattr(result_state, 'final_report', None) or ""
        
        # 6. Parse findings (with off-by-1 page verification & front-matter false-positive filtering) & Evaluate Exit Criteria
        qa_findings = []
        coverage_gaps = list(result_state.coverage_gaps)
        try:
            from excel_report import parse_qa_report_parts
            qa_findings, unparsed = parse_qa_report_parts(result_state.report_parts or [qa_report_content], filename)
            if unparsed:
                coverage_gaps.append("แปลงรายงานเป็นรายการประเด็นด้วย AI ไม่สำเร็จ รายการประเด็นอาจไม่ครบ ให้อ่านรายงานฉบับเต็มประกอบ")
            from core.qa_helpers import (
                _filter_false_future_be_date_findings,
                _attach_finding_pages,
                _check_findings_against_document,
                _filter_irrelevant_frontmatter_findings,
            )
            qa_findings = _filter_false_future_be_date_findings(qa_findings, doc_text=enriched_doc_content)
            if pages_list:
                qa_findings = _attach_finding_pages(qa_findings, pages_list)
                qa_findings = _check_findings_against_document(qa_findings, pages_list)
                qa_findings = _filter_irrelevant_frontmatter_findings(qa_findings, pages_list)
        except Exception as pf_err:
            logger.warning(f"Findings parsing note: {pf_err}")
            coverage_gaps.append("จัดทำรายการประเด็นจากรายงานไม่สำเร็จ")
            
        exit_criteria_eval = None
        try:
            try:
                from routes.exit_criteria import evaluate_document_exit_criteria, is_requirement_document
            except ImportError:
                from backend.routes.exit_criteria import evaluate_document_exit_criteria, is_requirement_document
            doc_type_eval = doc_type if doc_type else (group_type or 'ALL')
            compared = None
            if is_requirement_document(doc_type_eval, enriched_doc_content):
                import requirement_check
                compared = requirement_check.check_requirements(enriched_doc_content, resolved_pid, filename)
                qa_findings = [*(qa_findings or []), *requirement_check.requirement_findings(compared)]
                qa_report_content = f"{qa_report_content}\n\n{requirement_check.requirement_report(compared)}"
            exit_criteria_eval = evaluate_document_exit_criteria(
                enriched_doc_content,
                doc_type=doc_type_eval,
                project_id=resolved_pid,
                qa_findings=qa_findings,
                coverage_gaps=coverage_gaps,
                requirement_check=compared,
                filename=filename
            )
        except Exception as eval_err:
            logger.warning(f"Exit criteria evaluation note: {eval_err}")
            exit_criteria_eval = {
                "status": "INCOMPLETE", "score_percentage": 0, "items": [],
                "coverage_gaps": [*coverage_gaps, "ประเมิน Exit Criteria ไม่สำเร็จ"],
                "summary_remarks": "ตรวจไม่ครบ จึงยังสรุปว่าผ่านไม่ได้: ประเมิน Exit Criteria ไม่สำเร็จ",
            }
            
        # 7. Save transaction to QA database
        transaction_id = None
        try:
            transaction_id = save_qa_transaction(
                project_id=resolved_pid,
                group_name=group_name,
                group_type=group_type,
                filename=filename,
                doc_type=doc_type or "Auto-detect",
                extracted_text=enriched_doc_content[:450000],
                qa_report=qa_report_content,
                total_pages=max(len(pages_list), 1),
                email=email,
                qa_findings=qa_findings,
                exit_criteria_eval=exit_criteria_eval,
                project_code=project_code,
                project_name=project_name
            )
        except Exception as save_err:
            logger.error(f"Error saving QA transaction in MCP: {save_err}")
            
        # 8. Send email report if requested
        if email:
            try:
                from email_service import send_qa_report
                send_qa_report(email, doc_type or "QA Consult", filename, qa_report_content, exit_criteria_eval=exit_criteria_eval)
            except Exception as mail_err:
                logger.warning(f"Email send error: {mail_err}")
                
        return json.dumps({
            "status": "SUCCESS",
            "transaction_id": transaction_id,
            "project_id": resolved_pid,
            "project_code": project_code,
            "project_name": project_name,
            "group_name": group_name,
            "group_type": group_type,
            "doc_type": doc_type or "Auto-detect",
            "exit_criteria": exit_criteria_eval,
            "qa_findings": qa_findings,
            "qa_report": qa_report_content
        }, indent=2, ensure_ascii=False)
        
    except Exception as e:
        logger.error(f"Error in qa_consult tool: {e}", exc_info=True)
        return json.dumps({"status": "ERROR", "message": str(e)}, ensure_ascii=False)

# ------------------------------------------
# Background job runner for qa_consult
# The full pipeline (audit + findings parsing + Exit Criteria + save + email) can take
# several minutes, which exceeds typical MCP client timeouts. Jobs run in a worker
# thread so the tool can return quickly with a job_id that the client polls.
# ------------------------------------------
import asyncio
import hashlib
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

_QA_EXECUTOR = ThreadPoolExecutor(
    max_workers=int(os.environ.get("MCP_QA_WORKERS", "3")),
    thread_name_prefix="mcp-qa"
)
_QA_JOBS = {}
_QA_JOBS_LOCK = threading.Lock()
_QA_JOB_TTL_SECONDS = 6 * 3600          # forget finished jobs after 6h
_QA_DEDUP_WINDOW_SECONDS = 30 * 60      # identical submissions within 30 min reuse the same job
_QA_DEFAULT_WAIT = int(os.environ.get("MCP_QA_WAIT_SECONDS", "25"))
_QA_MAX_WAIT = 50                       # keep below common client timeouts (~60s)


def _qa_job_key(owner, project_id, filename, group_name, doc_type, document_content):
    h = hashlib.sha256()
    for part in (owner, project_id, filename, group_name, doc_type, document_content):
        h.update(str(part or "").encode("utf-8", "ignore"))
        h.update(b"\x1f")
    return h.hexdigest()


def _cleanup_qa_jobs():
    now = time.time()
    with _QA_JOBS_LOCK:
        for jid in [j for j, job in _QA_JOBS.items()
                    if job["finished_at"] and now - job["finished_at"] > _QA_JOB_TTL_SECONDS]:
            _QA_JOBS.pop(jid, None)


def _run_qa_job(job_id, kwargs):
    with _QA_JOBS_LOCK:
        job = _QA_JOBS[job_id]
        job["status"] = "RUNNING"
        job["started_at"] = time.time()
    try:
        raw = _qa_consult_impl(**kwargs)
        try:
            result = json.loads(raw)
        except Exception:
            result = {"status": "ERROR", "message": str(raw)}
        ok = result.get("status") == "SUCCESS"
        with _QA_JOBS_LOCK:
            job["result"] = result
            job["status"] = "COMPLETED" if ok else "FAILED"
            job["error"] = None if ok else result.get("message")
    except Exception as e:
        logger.error(f"qa_consult job {job_id} crashed: {e}", exc_info=True)
        with _QA_JOBS_LOCK:
            job["status"] = "FAILED"
            job["error"] = str(e)
    finally:
        with _QA_JOBS_LOCK:
            job["finished_at"] = time.time()
        logger.info(f"qa_consult job {job_id} finished: {job['status']} "
                    f"({job['finished_at'] - (job['started_at'] or job['created_at']):.1f}s)")


def _qa_job_view(job, include_result=True):
    now = time.time()
    view = {
        "job_id": job["id"],
        "status": job["status"],
        "filename": job["filename"],
        "project": job["project"],
        "group_name": job["group_name"],
        "elapsed_seconds": round((job["finished_at"] or now) - job["created_at"], 1),
    }
    if job["status"] in ("QUEUED", "RUNNING"):
        view["message"] = (
            "QA Consult is still processing. Do NOT resubmit the document; "
            f"call get_qa_consult_result(job_id='{job['id']}') again to get the result."
        )
    elif job["status"] == "FAILED":
        view["error"] = job["error"]
    elif include_result and job["result"]:
        view.update({k: v for k, v in job["result"].items() if k != "status"})
    return view


async def _wait_for_job(job, wait_seconds):
    wait_seconds = max(0, min(int(wait_seconds or 0), _QA_MAX_WAIT))
    fut = job["future"]
    if wait_seconds and not fut.done():
        try:
            await asyncio.wait_for(asyncio.shield(asyncio.wrap_future(fut)), timeout=wait_seconds)
        except asyncio.TimeoutError:
            pass
        except Exception:
            pass  # job errors are recorded on the job itself


def _server_ai_allowed():
    """May qa_consult spend Spectra's own AI tokens? Off unless the administrator turns it on."""
    return os.environ.get("MCP_QA_CONSULT_SERVER_AI", "").strip().lower() in ("1", "true", "yes", "on")


@mcp.tool()
async def qa_consult(
    project_id: str,
    document_content: str,
    group_name: str = "General",
    group_type: str = "Project Plan",
    doc_type: str = None,
    skill_id: str = None,
    email: str = None,
    filename: str = "MCP_Audited_Document.md",
    instruction: str = "",
    wait_seconds: int = _QA_DEFAULT_WAIT,
    ctx: Context = None
) -> str:
    """
    QA Consult: audits a document against the project's knowledge base, stored requirements and Exit Criteria,
    and saves the result to QA transactions.

    YOU (the calling model) do the audit, with your own tokens. This tool returns status "READY" with a
    prepare_id, the audit instructions and `next_step`: it has NOT audited anything yet. Carry on at once with
    submit_qa_consult_report -> (submit_requirement_results for an SRS) -> submit_exit_criteria_result, always
    doing what `next_step` says, until you get a transaction_id. Same as prepare_qa_consult.

    Only if the administrator allows Spectra's own model for MCP does this tool run the whole audit on Spectra.
    Large documents can then take several minutes. It waits up to `wait_seconds` (max 50). If the audit is not finished yet it returns
    status "PROCESSING" with a `job_id` - then call `get_qa_consult_result(job_id)` repeatedly
    until status is "SUCCESS" or "ERROR". Never resubmit the same document while it is processing;
    identical submissions within 30 minutes are automatically attached to the existing job.

    Args:
        project_id: (Required) The UUID or Project Code of the project.
        document_content: (Required) The full markdown/text content of the document to audit.
        group_name: (Optional) The QA Group name in the project (e.g., 'Sprint 1', 'General'). Defaults to 'General'.
        group_type: (Optional) The QA Group type (e.g., 'Project Plan', 'Sprint 1', 'Release'). Defaults to 'Project Plan'.
        doc_type: (Optional) Type of document (e.g., 'Requirement', 'SRS', 'SDD', 'TestCase', 'Usermanual', 'UAT'). If not provided, automatically detected.
        skill_id: (Optional) Specific AI Skill ID or skill name to guide the audit.
        email: (Optional) User email to record with the transaction and receive report.
        filename: (Optional) Name of the document (e.g., 'MOM_REQ_01.pdf').
        instruction: (Optional) Custom review instructions or specific focus points.
        wait_seconds: (Optional) How long to wait for the result before returning a job_id. Default 25, max 50.

    Returns:
        READY: prepare_id, audit instructions and next_step for you to carry out.
        SUCCESS: Structured QA Audit Report (Conformity, Errors, Missing Requirements, Exit Criteria, Recommendations) plus transaction_id.
        PROCESSING: job_id to poll with get_qa_consult_result.
    """
    if not _server_ai_allowed():
        return await prepare_qa_consult(project_id, document_content, group_name=group_name, group_type=group_type, doc_type=doc_type,
                                        skill_id=skill_id, email=email, filename=filename, instruction=instruction, ctx=ctx)
    # Check the caller and project up-front so bad input fails immediately instead of after a queued job
    caller, project, err = await asyncio.to_thread(_authorize, ctx, project_id)
    if err:
        return err
    resolved_pid, project_name, project_code = project
    if not document_content or not str(document_content).strip():
        return json.dumps({"status": "ERROR", "message": "document_content is empty."}, ensure_ascii=False)

    _cleanup_qa_jobs()
    # The owner is part of the key: an identical document sent by someone else is that person's own job
    key = _qa_job_key(caller["id"], resolved_pid, filename, group_name, doc_type, document_content)
    now = time.time()
    reused = False
    with _QA_JOBS_LOCK:
        job = next((j for j in _QA_JOBS.values()
                    if j["key"] == key and j["status"] != "FAILED"
                    and now - j["created_at"] < _QA_DEDUP_WINDOW_SECONDS), None)
        if job:
            reused = True
        else:
            job_id = uuid.uuid4().hex[:12]
            job = {
                "id": job_id, "key": key, "status": "QUEUED",
                "owner": caller["id"], "project_id": resolved_pid, "project_code": project_code,
                "filename": filename, "group_name": group_name,
                "project": f"{project_name} ({project_code})" if project_code else project_name,
                "created_at": now, "started_at": None, "finished_at": None,
                "result": None, "error": None, "future": None,
            }
            _QA_JOBS[job_id] = job
            kwargs = dict(project_id=resolved_pid, document_content=document_content,
                          group_name=group_name, group_type=group_type, doc_type=doc_type,
                          skill_id=skill_id, email=email, filename=filename, instruction=instruction)
            job["future"] = _QA_EXECUTOR.submit(_run_qa_job, job_id, kwargs)
    logger.info(f"qa_consult job {job['id']} {'reused' if reused else 'queued'} for '{filename}' ({job['project']})")

    await _wait_for_job(job, wait_seconds)
    with _QA_JOBS_LOCK:
        view = _qa_job_view(job)
    if reused:
        view["deduplicated"] = True
        view["note"] = "An identical document was already submitted recently; returning that job instead of creating a duplicate transaction."
    if view["status"] in ("QUEUED", "RUNNING"):
        view["status"] = "PROCESSING"
    elif view["status"] == "COMPLETED":
        view["status"] = "SUCCESS"
    else:
        view["status"] = "ERROR"
    return json.dumps(view, indent=2, ensure_ascii=False, default=str)


@mcp.tool()
async def get_qa_consult_result(job_id: str, wait_seconds: int = 20, ctx: Context = None) -> str:
    """
    Gets the status/result of a qa_consult job that returned status "PROCESSING".
    Waits up to `wait_seconds` (max 50) for completion before returning.
    Keep calling until status is "SUCCESS" or "ERROR". Do NOT resubmit the document.

    Args:
        job_id: The job_id returned by qa_consult.
        wait_seconds: (Optional) Seconds to wait for completion. Default 20, max 50.
    """
    caller, err = await asyncio.to_thread(_authenticate, ctx)
    if err:
        return err
    with _QA_JOBS_LOCK:
        job = _QA_JOBS.get(str(job_id).strip())
    # Someone else's job looks the same as an unknown one
    if not job or job["owner"] != caller["id"] or not _may_use(caller, job["project_id"], job["project_code"]):
        return json.dumps({
            "status": "NOT_FOUND",
            "message": "Unknown job_id (it may have expired or the server restarted). "
                       "Use list_qa_transactions(project_id, filename) to check whether the result was saved."
        }, ensure_ascii=False)
    await _wait_for_job(job, wait_seconds)
    with _QA_JOBS_LOCK:
        view = _qa_job_view(job)
    view["status"] = {"QUEUED": "PROCESSING", "RUNNING": "PROCESSING",
                      "COMPLETED": "SUCCESS"}.get(view["status"], "ERROR")
    return json.dumps(view, indent=2, ensure_ascii=False, default=str)


def _fetch_qa_transactions(project_id=None, filename=None, transaction_id=None, limit=10, full=False):
    from db_ingestion import get_db_connection
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cols = ("t.id, t.project_id, p.project_code, t.group_name, t.group_type, t.filename, "
                "t.doc_type, t.email, t.created_at, t.exit_criteria_eval")
        if full:
            cols += ", t.qa_findings, t.qa_report"
        sql = f"SELECT {cols} FROM qa_transactions t LEFT JOIN projects p ON t.project_id = p.project_id WHERE 1=1"
        params = []
        if transaction_id:
            sql += " AND CAST(t.id AS TEXT) = %s"
            params.append(str(transaction_id))
        if project_id:
            sql += " AND t.project_id = %s::uuid"
            params.append(project_id)
        if filename:
            sql += " AND t.filename ILIKE %s"
            params.append(f"%{filename}%")
        sql += " ORDER BY t.created_at DESC LIMIT %s"
        params.append(max(1, min(int(limit or 10), 50)))
        cur.execute(sql, params)
        out = []
        for r in cur.fetchall():
            ece = r[9] if isinstance(r[9], dict) else None
            item = {
                "transaction_id": str(r[0]),
                "project_id": str(r[1]) if r[1] else None,
                "project_code": r[2],
                "group_name": r[3],
                "group_type": r[4],
                "filename": r[5],
                "doc_type": r[6],
                "email": r[7],
                "created_at": r[8].isoformat() if r[8] else None,
                "exit_criteria_status": (ece or {}).get("status"),
            }
            if full:
                item["exit_criteria"] = r[9]
                item["qa_findings"] = r[10]
                item["qa_report"] = r[11]
            out.append(item)
        return out
    finally:
        cur.close()
        conn.close()


@mcp.tool()
async def list_qa_transactions(project_id: str, filename: str = None, limit: int = 10, ctx: Context = None) -> str:
    """
    Lists recent saved QA Consult transactions for a project (newest first).
    Use this to recover results of earlier qa_consult calls (e.g. after a client timeout).

    Args:
        project_id: (Required) The UUID or Project Code of the project.
        filename: (Optional) Filter by (partial) filename.
        limit: (Optional) Max rows, default 10, max 50.
    """
    try:
        _, project, err = await asyncio.to_thread(_authorize, ctx, project_id)
        if err:
            return err
        rows = await asyncio.to_thread(_fetch_qa_transactions, project[0], filename, None, limit, False)
        return json.dumps({"status": "SUCCESS", "count": len(rows), "transactions": rows},
                          indent=2, ensure_ascii=False, default=str)
    except Exception as e:
        logger.error(f"Error in list_qa_transactions: {e}", exc_info=True)
        return json.dumps({"status": "ERROR", "message": str(e)}, ensure_ascii=False)


@mcp.tool()
async def get_qa_transaction(transaction_id: str, ctx: Context = None) -> str:
    """
    Retrieves the full saved result (QA report, findings, Exit Criteria) of a QA Consult transaction.

    Args:
        transaction_id: The transaction_id returned by qa_consult / list_qa_transactions.
    """
    try:
        caller, err = await asyncio.to_thread(_authenticate, ctx)
        if err:
            return err
        if not str(transaction_id or "").strip():   # an empty id would match the newest scan of any project
            return json.dumps({"status": "ERROR", "message": "transaction_id is empty."}, ensure_ascii=False)
        rows = await asyncio.to_thread(_fetch_qa_transactions, None, None, transaction_id, 1, True)
        if rows and not _may_use(caller, rows[0]["project_id"], rows[0]["project_code"]):
            return _error("คุณไม่มีสิทธิ์เข้าถึงผลตรวจนี้", "PROJECT_FORBIDDEN")
        if not rows:
            return json.dumps({"status": "NOT_FOUND", "message": f"Transaction '{transaction_id}' not found."}, ensure_ascii=False)
        return json.dumps({"status": "SUCCESS", **rows[0]}, indent=2, ensure_ascii=False, default=str)
    except Exception as e:
        logger.error(f"Error in get_qa_transaction: {e}", exc_info=True)
        return json.dumps({"status": "ERROR", "message": str(e)}, ensure_ascii=False)

# ==========================================
# Tool 6: Exit Criteria & QA Evaluation
# ==========================================

# ------------------------------------------
# QA Consult where the MCP client's own model does the thinking (no Gemini tokens on Spectra)
#   1. prepare_qa_consult        -> Spectra builds the audit prompt (KB, Skill, previous round, page map)
#   2. submit_qa_consult_report  -> client's report + findings; Spectra returns the Exit Criteria prompt
#      submit_requirement_results -> only for an SRS: client's comparison with the stored requirements, in batches
#   3. submit_exit_criteria_result -> client's verdicts; Spectra applies its own cross-checks and scoring,
#                                     saves the transaction (marked UNVERIFIED) and sends the email
# Nothing in these tools calls an LLM on the Spectra side. qa_consult starts the same steps unless the
# administrator allows Spectra's own model for MCP (MCP_QA_CONSULT_SERVER_AI).
# ------------------------------------------
_CLIENT_QA = {}
_CLIENT_QA_LOCK = threading.Lock()
_CLIENT_QA_TTL_SECONDS = 6 * 3600
_CLIENT_QA_MAX = 100
_CLIENT_REPORT_MAX_CHARS = 200000
_CLIENT_LIST_MAX = 300
_SEVERITIES = {"critical": "Critical", "high": "High", "medium": "Medium", "low": "Low", "info": "Info"}
CLIENT_EVALUATED_NOTE = ("⚠️ รายงานนี้เขียนโดย AI ฝั่ง MCP client (ไม่ได้ประมวลผลด้วย AI ของ Spectra) — "
                         "ผล Exit Criteria เป็นผลที่ยังไม่ยืนยัน (UNVERIFIED) หากต้องการผลยืนยันให้สแกนที่หน้า QA Consult บนเว็บ Spectra")

FINDINGS_FORMAT = """qa_findings: JSON array, one object per issue still open in THIS document (never items reported as
Resolved / แก้ไขแล้ว / ผ่านเกณฑ์ from the previous round). [] when there is none. Keys:
- "page_number": integer page as in your report ("[หน้า 3]" -> 3); 1 for missing header / Document Control info; null only when no page applies
- "location": exact place in the page, e.g. "หัวข้อ 2.1 — ตาราง Test Case แถว TC-004" (never just "ในเอกสาร")
- "document_page": page + place, e.g. "หน้า 3 — หัวข้อ 2.1 ตาราง Test Case" (or the filename)
- "issue": short clear description
- "severity": Critical | High | Medium | Low | Info
- "check_type": e.g. SRS Completeness, UI/UX, Security, Performance, Spelling
- "found_incorrect": the wrong text copied exactly from the document (used to highlight it), or the missing heading, or "-"
- "correct_value": what it should be, or "-"
- "recommendation": how to fix it"""


def _cleanup_client_qa():
    now = time.time()
    with _CLIENT_QA_LOCK:
        for k in [k for k, v in _CLIENT_QA.items() if now - v["created_at"] > _CLIENT_QA_TTL_SECONDS]:
            _CLIENT_QA.pop(k, None)
        while len(_CLIENT_QA) > _CLIENT_QA_MAX:
            _CLIENT_QA.pop(min(_CLIENT_QA, key=lambda k: _CLIENT_QA[k]["created_at"]), None)


def _client_qa_get(prepare_id, caller):
    """The prepared scan, only for the person who prepared it and while they still have the project."""
    _cleanup_client_qa()
    with _CLIENT_QA_LOCK:
        entry = _CLIENT_QA.get(str(prepare_id or "").strip())
    if not entry or entry["owner"] != caller["id"]:
        return None
    return entry if _may_use(caller, entry["ctx"]["resolved_pid"], entry["ctx"]["project_code"]) else None


def _client_qa_missing(prepare_id):
    return json.dumps({
        "status": "ERROR",
        "message": f"prepare_id '{prepare_id}' not found or expired (kept {_CLIENT_QA_TTL_SECONDS // 3600}h, "
                   "and lost if the MCP server restarted). Call prepare_qa_consult again."
    }, ensure_ascii=False)


def _as_list(value, name):
    """MCP clients send arrays either as JSON values or as JSON text."""
    if value is None or value == "":
        return []
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except Exception:
            raise ValueError(f"{name} must be a JSON array")
    if isinstance(value, dict):
        value = [value]
    if not isinstance(value, list):
        raise ValueError(f"{name} must be a JSON array")
    if len(value) > _CLIENT_LIST_MAX:
        raise ValueError(f"{name} has {len(value)} entries; at most {_CLIENT_LIST_MAX}")
    return [v for v in value if isinstance(v, dict)]


def _clean_client_findings(findings):
    out = []
    for f in findings:
        item = {}
        for key in ("location", "document_page", "issue", "check_type", "found_incorrect", "correct_value", "recommendation"):
            item[key] = str(f.get(key) or "").strip()[:4000]
        if not item["issue"]:
            continue
        item["severity"] = _SEVERITIES.get(str(f.get("severity") or "").strip().lower(), "Medium")
        try:
            item["page_number"] = int(f.get("page_number")) if f.get("page_number") not in (None, "", "null") else None
        except (TypeError, ValueError):
            item["page_number"] = None
        out.append(item)
    return out


def _postprocess_findings(findings, enriched_doc_content, pages_list):
    """The same rule-based clean-up Spectra applies to its own findings (no AI)."""
    try:
        from core.qa_helpers import (
            _filter_false_future_be_date_findings,
            _attach_finding_pages,
            _check_findings_against_document,
            _filter_irrelevant_frontmatter_findings,
        )
        findings = _filter_false_future_be_date_findings(findings, doc_text=enriched_doc_content)
        if pages_list:
            findings = _attach_finding_pages(findings, pages_list)
            findings = _check_findings_against_document(findings, pages_list)
            findings = _filter_irrelevant_frontmatter_findings(findings, pages_list)
    except Exception as pf_err:
        logger.warning(f"Client findings post-processing note: {pf_err}")
    return findings


def mark_client_evaluated(exit_eval):
    """A verdict written by the client's model never counts as Spectra's PASS."""
    if not isinstance(exit_eval, dict):
        return exit_eval
    status = str(exit_eval.get("status") or "")
    exit_eval["client_status"] = status
    exit_eval["evaluated_by"] = "mcp_client"
    exit_eval["verified"] = False
    if status in ("PASSED", "CONDITIONAL_PASSED"):
        exit_eval["status"] = "UNVERIFIED_" + status
    exit_eval["summary_remarks"] = CLIENT_EVALUATED_NOTE + "\n" + str(exit_eval.get("summary_remarks") or "")
    return exit_eval


def _import_exit_evaluator():
    try:
        from routes.exit_criteria import evaluate_document_exit_criteria
    except ImportError:
        from app import evaluate_document_exit_criteria
    return evaluate_document_exit_criteria


@mcp.tool()
async def prepare_qa_consult(
    project_id: str,
    document_content: str,
    group_name: str = "General",
    group_type: str = "Project Plan",
    doc_type: str = None,
    skill_id: str = None,
    email: str = None,
    filename: str = "MCP_Audited_Document.md",
    instruction: str = "",
    ctx: Context = None
) -> str:
    """
    QA Consult where YOU (the calling model) write the audit, so Spectra spends no AI tokens.
    Step 1 of 3. Spectra builds the exact audit prompt it would give its own model: project Knowledge
    Base, AI Skill, previous round in this group, page map of the document and the audit rules.

    Then:
      2. Follow audit.system_instruction and answer audit.user_prompt with a full QA Consult Audit Report
         (markdown, Thai), then list its open issues as qa_findings (see findings_format) and call
         submit_qa_consult_report(prepare_id, qa_report, qa_findings).
      3. That returns the Exit Criteria checklist; evaluate it and call submit_exit_criteria_result.
    For an SRS of a project with stored requirements, step 2 also returns the requirements to compare: answer them
    with submit_requirement_results until none are left, before step 3.
    The result is saved to QA transactions marked as written by the MCP client (UNVERIFIED).

    Args:
        project_id: (Required) The UUID or Project Code of the project.
        document_content: (Required) The full markdown/text content of the document to audit.
        group_name / group_type / doc_type / skill_id / filename / instruction: as in qa_consult.
        email: (Optional) Who receives the report when the result is saved.
    """
    caller, project, err = await asyncio.to_thread(_authorize, ctx, project_id)
    if err:
        return err
    if not document_content or not str(document_content).strip():
        return json.dumps({"status": "ERROR", "message": "document_content is empty."}, ensure_ascii=False)
    try:
        prepared = await asyncio.to_thread(_qa_consult_context, project[0], document_content, group_name, doc_type,
                                           skill_id, filename, instruction)
    except Exception as e:
        logger.error(f"prepare_qa_consult failed: {e}", exc_info=True)
        return json.dumps({"status": "ERROR", "message": str(e)}, ensure_ascii=False)
    if not prepared:
        return json.dumps({
            "status": "ERROR",
            "message": f"Project '{project_id}' not found. Use list_projects to get a valid project UUID or project_code."
        }, ensure_ascii=False)
    from orchestrator.agents import QAConsultAgent
    system_instruction, user_prompt = QAConsultAgent.build_prompt(prepared["state"])
    requirements = await asyncio.to_thread(_requirements_to_compare, prepared, doc_type or group_type or "ALL", filename)
    ask_po = requirements is not None and not requirements["items"] and not requirements.get("failed")

    prepare_id = uuid.uuid4().hex
    _cleanup_client_qa()
    with _CLIENT_QA_LOCK:
        _CLIENT_QA[prepare_id] = {
            "created_at": time.time(), "owner": caller["id"], "ctx": prepared, "group_name": group_name, "group_type": group_type,
            "doc_type": doc_type, "filename": filename, "email": email,
            "qa_report": None, "qa_findings": None, "requirements": requirements, "requirement_answers": {},
        }
    logger.info(f"prepare_qa_consult {prepare_id} for '{filename}' ({prepared['project_code']})")
    return json.dumps({
        "status": "READY",
        "prepare_id": prepare_id,
        "project_id": prepared["resolved_pid"],
        "project_code": prepared["project_code"],
        "project_name": prepared["project_name"],
        "group_name": group_name,
        "next_step": ("Write the audit report yourself following audit.system_instruction for audit.user_prompt, "
                      "then call submit_qa_consult_report(prepare_id, qa_report, qa_findings)."
                      + (" This project has no stored requirements, so nobody can tell whether the SRS is what was agreed: "
                         "say so in the report and add up to 10 questions for the PO, each with the page and the text it is about."
                         if ask_po else "")),
        "audit": {"system_instruction": system_instruction, "user_prompt": user_prompt},
        "findings_format": FINDINGS_FORMAT,
        "note": CLIENT_EVALUATED_NOTE,
    }, ensure_ascii=False)


def _requirements_to_compare(prepared, doc_type, filename):
    """The stored requirements an SRS has to be compared with, None for other documents."""
    import requirement_check
    try:
        try:
            from routes.exit_criteria import is_requirement_document
        except ImportError:
            from backend.routes.exit_criteria import is_requirement_document
        if not is_requirement_document(doc_type, prepared["enriched_doc_content"]):
            return None
        return requirement_check.load_requirements(prepared["resolved_pid"], filename)
    except Exception as e:
        logger.warning(f"Could not load the project requirements: {e}")
        return {"items": [], "sources": [], "unread": [], "older_srs": [], "failed": True}


def _requirement_step(entry, prepare_id):
    """What the client still has to compare, or None."""
    import requirement_check
    reference = entry.get("requirements")
    if not reference or not reference["items"]:
        return None
    batch = requirement_check.client_batch(reference, entry["requirement_answers"])
    if not batch["remaining"]:
        return None
    return {**batch, "next_step": (f"Compare these {len(batch['requirements'])} requirements with the document following the rules, then call "
                                   f"submit_requirement_results(prepare_id, results) with prepare_id '{prepare_id}'. "
                                   "It returns the next ones until none are left.")}


@mcp.tool()
async def submit_requirement_results(prepare_id: str, results: list, ctx: Context = None) -> str:
    """
    Part of the client-side QA Consult of an SRS (see qa_consult / prepare_qa_consult), between
    submit_qa_consult_report and submit_exit_criteria_result.
    Send your comparison of each requirement you were given, in the format of requirement_check.rules:
    {"id", "conditions": [{"text", "result": "YES"|"NO"|"CONTRADICT", "page", "quote", "difference"}], "srs_codes",
    "out_of_scope", "replaced_by"}. Quotes are looked up in the document: one that is not there proves nothing.
    Returns the next requirements to compare, until none are left. What you leave out is reported as not checked.
    """
    caller, err = await asyncio.to_thread(_authenticate, ctx)
    if err:
        return err
    entry = _client_qa_get(prepare_id, caller)
    if not entry:
        return _client_qa_missing(prepare_id)
    reference = entry.get("requirements")
    if not reference or not reference["items"]:
        return json.dumps({"status": "ERROR", "message": "This scan has no requirements to compare. Go on with submit_exit_criteria_result."}, ensure_ascii=False)
    try:
        answers = _as_list(results, "results")
    except ValueError as ve:
        return json.dumps({"status": "ERROR", "message": str(ve)}, ensure_ascii=False)
    known = {r["id"] for r in reference["items"]}
    got = {str(a.get("id") or "").strip().upper(): a for a in answers}
    accepted = {k: v for k, v in got.items() if k in known and (v.get("conditions") or v.get("kind"))}
    if not accepted:
        return json.dumps({"status": "ERROR", "message": "No result has the id of a requirement of this scan and its conditions."}, ensure_ascii=False)
    with _CLIENT_QA_LOCK:
        entry["requirement_answers"].update(accepted)
    step = _requirement_step(entry, prepare_id)
    return json.dumps({
        "status": "NEEDS_REQUIREMENTS" if step else "NEEDS_EXIT_CRITERIA",
        "prepare_id": prepare_id, "accepted": len(accepted),
        "ignored": [k for k in got if k not in accepted],
        **({"requirement_check": step, "next_step": step["next_step"]} if step else
           {"next_step": "All requirements are compared. Now evaluate the Exit Criteria you got from submit_qa_consult_report "
                         "and call submit_exit_criteria_result(prepare_id, items)."}),
    }, ensure_ascii=False)


@mcp.tool()
async def submit_qa_consult_report(prepare_id: str, qa_report: str, qa_findings: list = None,
                                   ctx: Context = None) -> str:
    """
    Step 2 of 3 of the client-side QA Consult (see prepare_qa_consult).
    Send the audit report you wrote and its open issues. Spectra cleans the findings with its own rules
    (page roles, Buddhist-era dates) and returns the Exit Criteria checklist prompt for you to evaluate;
    then call submit_exit_criteria_result(prepare_id, items).

    Args:
        prepare_id: From prepare_qa_consult.
        qa_report: Your full markdown QA Consult Audit Report.
        qa_findings: JSON array of open issues in the findings_format given by prepare_qa_consult.
    """
    caller, err = await asyncio.to_thread(_authenticate, ctx)
    if err:
        return err
    entry = _client_qa_get(prepare_id, caller)
    if not entry:
        return _client_qa_missing(prepare_id)
    report = str(qa_report or "").strip()
    if not report:
        return json.dumps({"status": "ERROR", "message": "qa_report is empty."}, ensure_ascii=False)
    if len(report) > _CLIENT_REPORT_MAX_CHARS:
        return json.dumps({"status": "ERROR", "message": f"qa_report is longer than {_CLIENT_REPORT_MAX_CHARS} characters."}, ensure_ascii=False)
    try:
        findings = _clean_client_findings(_as_list(qa_findings, "qa_findings"))
    except ValueError as ve:
        return json.dumps({"status": "ERROR", "message": str(ve)}, ensure_ascii=False)
    scan = entry["ctx"]
    findings = await asyncio.to_thread(_postprocess_findings, findings, scan["enriched_doc_content"], scan["pages_list"])
    doc_type_eval = entry["doc_type"] if entry["doc_type"] else (entry["group_type"] or "ALL")
    try:
        evaluator = _import_exit_evaluator()
        ec = await asyncio.to_thread(evaluator, scan["enriched_doc_content"], doc_type_eval, scan["resolved_pid"],
                                     findings, None, False, True)
    except Exception as e:
        logger.error(f"Exit criteria prompt failed: {e}", exc_info=True)
        return json.dumps({"status": "ERROR", "message": f"Could not build the Exit Criteria checklist: {e}"}, ensure_ascii=False)
    with _CLIENT_QA_LOCK:
        entry["qa_report"] = report
        entry["qa_findings"] = findings
    step = _requirement_step(entry, prepare_id)
    if step:
        import requirement_check
        step = {"rules": requirement_check.CLIENT_RULES, **step}
    return json.dumps({
        "status": "NEEDS_REQUIREMENTS" if step else "NEEDS_EXIT_CRITERIA",
        "prepare_id": prepare_id,
        "findings_kept": len(findings),
        **({"requirement_check": step} if step else {}),
        "next_step": (("First do requirement_check.next_step until no requirements are left. Then: " if step else "") +
                      "Evaluate every item of exit_criteria.prompt against the same document and answer with the JSON "
                      "array it asks for, then call submit_exit_criteria_result(prepare_id, items)."),
        "exit_criteria": {"template_title": ec.get("template_title"), "items": ec.get("items"), "prompt": ec.get("prompt")},
    }, ensure_ascii=False)


@mcp.tool()
async def submit_exit_criteria_result(prepare_id: str, items: list, ctx: Context = None) -> str:
    """
    Step 3 of 3 of the client-side QA Consult (see prepare_qa_consult).
    Send your verdict for every Exit Criteria item: JSON array of
    {"item_code", "status": "PASS"|"FAIL"|"NA", "page_numbers": [], "location", "remarks", "evidence_text"}.
    Spectra applies its own deterministic cross-checks and scoring, saves the QA transaction marked as
    written by the MCP client (status UNVERIFIED_* instead of PASSED), sends the email if one was given,
    and returns the final result with transaction_id.
    """
    caller, err = await asyncio.to_thread(_authenticate, ctx)
    if err:
        return err
    entry = _client_qa_get(prepare_id, caller)
    if not entry:
        return _client_qa_missing(prepare_id)
    if entry.get("qa_report") is None:
        return json.dumps({"status": "ERROR", "message": "Call submit_qa_consult_report(prepare_id, ...) first."}, ensure_ascii=False)
    try:
        ai_items = _as_list(items, "items")
    except ValueError as ve:
        return json.dumps({"status": "ERROR", "message": str(ve)}, ensure_ascii=False)
    if not ai_items:
        return json.dumps({"status": "ERROR", "message": "items is empty: evaluate every Exit Criteria item."}, ensure_ascii=False)
    scan = entry["ctx"]
    doc_type_eval = entry["doc_type"] if entry["doc_type"] else (entry["group_type"] or "ALL")
    report = CLIENT_EVALUATED_NOTE + "\n\n" + entry["qa_report"]

    def _finish():
        from db_ingestion import save_qa_transaction
        evaluator = _import_exit_evaluator()
        findings, full_report, compared = list(entry["qa_findings"] or []), report, None
        reference = entry.get("requirements")
        if reference is not None:
            import requirement_check
            compared = (requirement_check.failed_check() if reference.get("failed") else
                        requirement_check.check_client_answers(scan["enriched_doc_content"], reference, entry["requirement_answers"]))
            findings += requirement_check.requirement_findings(compared)
            full_report = f"{report}\n\n{requirement_check.requirement_report(compared)}"
        exit_eval = evaluator(scan["enriched_doc_content"], doc_type=doc_type_eval, project_id=scan["resolved_pid"],
                              qa_findings=findings, ai_items=ai_items, filename=entry["filename"],
                              **({"requirement_check": compared} if compared else {}))
        exit_eval = mark_client_evaluated(exit_eval)
        transaction_id = save_qa_transaction(
            project_id=scan["resolved_pid"], group_name=entry["group_name"], group_type=entry["group_type"],
            filename=entry["filename"], doc_type=entry["doc_type"] or "Auto-detect",
            extracted_text=scan["enriched_doc_content"][:450000], qa_report=full_report,
            total_pages=max(len(scan["pages_list"]), 1), email=entry["email"], qa_findings=findings,
            exit_criteria_eval=exit_eval, project_code=scan["project_code"], project_name=scan["project_name"],
        )
        if entry["email"]:
            try:
                from email_service import send_qa_report
                send_qa_report(entry["email"], entry["doc_type"] or "QA Consult", entry["filename"], full_report,
                               exit_criteria_eval=exit_eval)
            except Exception as mail_err:
                logger.warning(f"Email send error: {mail_err}")
        return exit_eval, transaction_id, findings

    try:
        exit_eval, transaction_id, findings = await asyncio.to_thread(_finish)
    except Exception as e:
        logger.error(f"submit_exit_criteria_result failed: {e}", exc_info=True)
        return json.dumps({"status": "ERROR", "message": str(e)}, ensure_ascii=False)
    with _CLIENT_QA_LOCK:
        _CLIENT_QA.pop(str(prepare_id).strip(), None)
    return json.dumps({
        "status": "SUCCESS",
        "evaluated_by": "mcp_client",
        "transaction_id": transaction_id,
        "project_id": scan["resolved_pid"],
        "project_code": scan["project_code"],
        "project_name": scan["project_name"],
        "group_name": entry["group_name"],
        "doc_type": entry["doc_type"] or "Auto-detect",
        "exit_criteria": exit_eval,
        "qa_findings": findings,
    }, indent=2, ensure_ascii=False)


@mcp.tool()
def evaluate_spectra_qa(
    document_content: str,
    project_id: str = None,
    group_name: str = "General",
    group_type: str = "Project Plan",
    document_type: str = "Requirement",
    target_email: str = "",
    ai_skill: str = None,
    filename: str = "MCP_Document.md",
    session_id: str = None,
    ctx: Context = None
) -> str:
    """
    Evaluates a document's content against Spectra QA Exit Criteria, Rules, and Project Knowledge Base.
    
    Args:
        document_content: The full text/markdown content of the drafted document.
        project_id: The UUID or Code of the project. Optional only for users with access to every project.
        group_name: (Optional) The QA Group name in the project (e.g., 'Sprint 1', 'General'). Defaults to 'General'.
        group_type: (Optional) The QA Group type (e.g., 'Project Plan', 'Sprint 1'). Defaults to 'Project Plan'.
        document_type: (Optional) Category of the document (e.g. 'Requirement', 'SRS', 'SDD', 'TestCase', 'Manual', 'ALL').
        target_email: (Optional) The email address to send the final report to (used for session tracking).
        ai_skill: (Optional) The specific AI Skill or Skill ID to use for evaluation.
        filename: (Optional) The filename of the document being evaluated.
        session_id: (Optional) The session ID from a previous evaluation attempt to track circuit breaker loops.
        
    Returns:
        A JSON string containing the evaluation status (PASS/REJECTED/INCOMPLETE; INCOMPLETE = not everything could be checked, so not a pass), circuit_breaker_hit flag, failed criteria, and recommendations.
    """
    caller, err = _authenticate(ctx)
    if err:
        return err
    resolved_pid = None
    if project_id:
        resolved_pid, _, _ = _resolve_project(project_id, caller["projects"])
        if not resolved_pid:
            return _error(_PROJECT_DENIED, "PROJECT_FORBIDDEN")
    elif caller["projects"] is not None:
        return _error("กรุณาระบุ project_id ของโปรเจกต์ที่คุณมีสิทธิ์", "PROJECT_REQUIRED")
    import requests
    backend_base = os.environ.get("BACKEND_INTERNAL_URL") or ("http://backend:5000" if os.environ.get("DB_HOST") == "qa_agent_db" else "http://127.0.0.1:5000")
    url = f"{backend_base}/api/mcp/submit_document"
    payload = {
        "document_content": document_content,
        "document_type": document_type,
        "group_name": group_name or "General",
        "group_type": group_type or "Project Plan",
        "filename": filename or "MCP_Document.md",
        "target_email": target_email or "qa-consult@spectra.local"
    }
    
    if resolved_pid: payload["project_id"] = resolved_pid
    if ai_skill: payload["ai_skill"] = ai_skill
    if session_id: payload["session_id"] = session_id
        
    try:
        # With the caller's own key, so the backend applies their permissions too
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {caller['key']}"}
        response = requests.post(url, json=payload, headers=headers, timeout=60)
        if response.status_code in (401, 403):   # refused: never evaluate it another way
            return _error("Spectra ไม่อนุญาตให้บัญชีนี้ตรวจเอกสารในโปรเจกต์นี้", "FORBIDDEN")
        response.raise_for_status()
        return json.dumps(response.json(), indent=2, ensure_ascii=False)
    except Exception as e:
        # Fallback to direct python evaluation if local Flask server is not reachable
        try:
            try:
                from routes.exit_criteria import evaluate_document_exit_criteria
            except ImportError:
                from app import evaluate_document_exit_criteria
            eval_result = evaluate_document_exit_criteria(document_content, doc_type=document_type, project_id=resolved_pid)
            final_status = eval_result.get('status')
            failed_criteria_list = [
                f"ข้อ {item.get('item_code')}: {item.get('question_text')} - {item.get('remarks')}"
                for item in eval_result.get('items', []) if item.get('status') == 'FAIL'
            ]
            return json.dumps({
                "status": {"PASSED": "PASS", "CONDITIONAL_PASSED": "PASS", "INCOMPLETE": "INCOMPLETE"}.get(final_status, "REJECTED"),
                "circuit_breaker_hit": False,
                "failed_criteria": failed_criteria_list,
                "recommendation": eval_result.get('summary_remarks', '')
            }, indent=2, ensure_ascii=False)
        except Exception as fallback_err:
            return json.dumps({
                "status": "ERROR",
                "message": f"Failed to evaluate document: {str(e)} (Fallback error: {fallback_err})"
            }, ensure_ascii=False)

# ==========================================
# Tool 7: Send QA Report Email
# ==========================================

@mcp.tool()
def send_email_report(to_email: str, subject: str, report_body: str, ctx: Context = None) -> str:
    """
    Sends an email report containing the final QA Consult evaluation, audit report, or summary.
    
    Args:
        to_email: The recipient's email address.
        subject: The subject of the email (e.g., 'QA Audit Report: Login Module').
        report_body: The main content / markdown of the QA report.
        
    Returns:
        A success or error message.
    """
    caller, err = _authenticate(ctx)
    if err:
        return err
    try:
        import requests
        backend_base = os.environ.get("BACKEND_INTERNAL_URL") or ("http://backend:5000" if os.environ.get("DB_HOST") == "qa_agent_db" else "http://127.0.0.1:5000")
        url = f"{backend_base}/api/qa_send_email"
        payload = {
            "email": to_email,
            "docType": "QA Consult Audit",
            "filename": subject,
            "report": report_body
        }
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {caller['key']}"}
        response = requests.post(url, json=payload, headers=headers, timeout=15)
        if response.status_code in (401, 403):   # refused: never send it another way
            return _error("Spectra ไม่อนุญาตให้บัญชีนี้ส่งอีเมล", "FORBIDDEN")
        response.raise_for_status()
        res_data = response.json()
        if res_data.get('success'):
            return "Email sent successfully."
        else:
            return f"Failed to send email: {res_data.get('error', 'Unknown error')}"
    except Exception as e:
        # Fallback to direct email service
        try:
            from email_service import send_qa_report
            send_qa_report(to_email, "QA Consult Audit", subject, report_body)
            return "Email sent successfully via direct service."
        except Exception as direct_err:
            return f"Failed to send email: {str(e)} (Direct error: {direct_err})"


# ==========================================
# Tool 8: Playwright MCP Test Automation & Strategy Suite
# ==========================================

@mcp.tool()
def analyze_automation_strategy(project_id: str, custom_focus: str = "", ctx: Context = None) -> str:
    """
    Analyzes project requirements, documents, QA Consult audit findings, and QA Analysis Diagrams
    to recommend which features should be automated (MUST_AUTOMATE), partially automated (SELECTIVE),
    or kept manual (MANUAL_ONLY), including Pros & Cons, ROI scores, and a phased Automation Test Plan.

    Args:
        project_id: The UUID or Code of the project.
        custom_focus: (Optional) Specific business focus or constraints for the automation strategy.
    """
    _, project, err = _authorize(ctx, project_id, "qa_automate")
    if err:
        return err
    resolved_pid = project[0]
    try:
        from agent_playwright_automation import analyze_requirement_automation_strategy
        ok, res = analyze_requirement_automation_strategy(resolved_pid, custom_focus=custom_focus)
        return json.dumps({"status": "SUCCESS" if ok else "ERROR", "strategy": res}, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Error in analyze_automation_strategy MCP tool: {e}", exc_info=True)
        return json.dumps({"status": "ERROR", "message": str(e)}, ensure_ascii=False)


@mcp.tool()
def get_project_test_cases(project_id: str, force_refresh: bool = False, ctx: Context = None) -> str:
    """
    Extracts and retrieves structured Test Cases from the project's QA Document Creation documents,
    Knowledge Base, QA Analysis Diagram Traceability Matrix, and Structured Requirements.

    Args:
        project_id: The UUID or Code of the project.
        force_refresh: If True, re-extracts test cases from all connected agent documents.
    """
    try:
        _, project, err = _authorize(ctx, project_id, "qa_automate")
        if err:
            return err
        resolved_pid = project[0]
        from agent_playwright_automation import get_or_extract_project_test_cases
        ok, res = get_or_extract_project_test_cases(resolved_pid, force_refresh=force_refresh)
        return json.dumps({"status": "SUCCESS" if ok else "ERROR", "data": res}, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Error in get_project_test_cases MCP tool: {e}", exc_info=True)
        return json.dumps({"status": "ERROR", "message": str(e)}, ensure_ascii=False)


@mcp.tool()
def playwright_mcp_play_website(
    project_id: str,
    url: str,
    username: str = "",
    password: str = "",
    play_instructions: str = "",
    browser_type: str = "chromium",
    ctx: Context = None
) -> str:
    """
    Connects Playwright MCP to a live website, plays and interacts with the web application,
    captures the Accessibility Tree & resilient Playwright locators (getByRole, getByLabel, getByTestId),
    records step-by-step actions, and takes proof screenshots for script generation.

    Args:
        project_id: The UUID or Code of the project.
        url: Target URL of the web application to play and explore.
        username: (Optional) Login username.
        password: (Optional) Login password.
        play_instructions: (Optional) Specific business flow or scenario to play on the web page.
        browser_type: Browser engine ('chromium', 'firefox', 'webkit').
    """
    _, project, err = _authorize(ctx, project_id, "qa_automate")
    if err:
        return err
    resolved_pid = project[0]
    try:
        from agent_playwright_automation import playwright_mcp_interactive_play
        ok, res = playwright_mcp_interactive_play(
            project_id=resolved_pid,
            url=url,
            username=username,
            password=password,
            play_instructions=play_instructions,
            browser_type=browser_type
        )
        return json.dumps({"status": "SUCCESS" if ok else "ERROR", "result": res}, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Error in playwright_mcp_play_website MCP tool: {e}", exc_info=True)
        return json.dumps({"status": "ERROR", "message": str(e)}, ensure_ascii=False)


@mcp.tool()
def generate_playwright_automation_script(
    project_id: str,
    mode: str = "hybrid",
    target_url: str = "",
    web_state_file: str = "",
    ctx: Context = None
) -> str:
    """
    Generates Playwright TypeScript (.spec.ts) test scripts in Page Object Model (POM) pattern
    from System Test Cases ('testcase'), Live Web Play ('web_play'), or both ('hybrid'),
    and evaluates Flow & Business alignment accuracy.

    Args:
        project_id: The UUID or Code of the project.
        mode: Generation mode ('testcase', 'web_play', or 'hybrid').
        target_url: (Optional) Base URL for the generated test script.
        web_state_file: (Optional) Path to saved web_state JSON from playwright_mcp_play_website.
    """
    _, project, err = _authorize(ctx, project_id, "qa_automate")
    if err:
        return err
    resolved_pid = project[0]
    try:
        from agent_playwright_automation import generate_accurate_playwright_scripts
        ok, res = generate_accurate_playwright_scripts(
            project_id=resolved_pid,
            mode=mode,
            web_state_file=web_state_file,
            target_url=target_url
        )
        return json.dumps({"status": "SUCCESS" if ok else "ERROR", "result": res}, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Error in generate_playwright_automation_script MCP tool: {e}", exc_info=True)
        return json.dumps({"status": "ERROR", "message": str(e)}, ensure_ascii=False)


@mcp.tool()
def run_and_evaluate_playwright_script(project_id: str, file_name: str, ctx: Context = None) -> str:
    """
    Executes a generated Playwright test script (.spec.ts) and evaluates its Business & Flow Accuracy
    against the customer's requirements, test cases, and QA Analysis Diagram.

    Args:
        project_id: The UUID or Code of the project.
        file_name: Relative test file path (e.g. '<project_id>/req001_business_flow.spec.ts').
    """
    _, project, err = _authorize(ctx, project_id, "qa_automate")
    if err:
        return err
    resolved_pid = project[0]
    # The file's own project folder decides whose script it is, as in the web API
    from routes.automation_agents import _extract_project_id_from_test_filename
    file_pid = _extract_project_id_from_test_filename(str(file_name or "").strip())
    if file_pid and file_pid.lower() != resolved_pid.lower():
        return _error("ไฟล์สคริปต์นี้ไม่ได้อยู่ในโปรเจกต์ที่ระบุ", "PROJECT_FORBIDDEN")
    try:
        from agent_5_test_runner import run_playwright_test_detailed, _resolve_test_file
        from agent_playwright_automation import evaluate_automation_business_and_flow_accuracy
        run = run_playwright_test_detailed(file_name)
        code_str = ""
        try:
            _dir, code_path, _rel = _resolve_test_file(file_name)
            with open(code_path, "r", encoding="utf-8") as f:
                code_str = f.read()
        except (ValueError, OSError):
            pass
        eval_ok, eval_report = evaluate_automation_business_and_flow_accuracy(
            project_id=resolved_pid,
            file_name=file_name,
            code=code_str,
            test_output=run["output"],
            run_passed=run["success"],
            run_results=run["results"],
            review_with_ai=run["verdict"] not in ("not_run", "error"),
        )
        return json.dumps({
            "status": "SUCCESS",
            # True only when every test ran on the real system and passed (skipped tests do not count).
            "test_passed": run["verdict"] == "passed",
            "run_verdict": run["verdict"],
            "run_counts": run["counts"],
            "test_output": run["output"],
            "accuracy_evaluation": eval_report if eval_ok else {"error": eval_report}
        }, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Error in run_and_evaluate_playwright_script MCP tool: {e}", exc_info=True)
        return json.dumps({"status": "ERROR", "message": str(e)}, ensure_ascii=False)


# Phase 5 automation loop (find Test Data, run, read failures, fix scripts) with the caller's API key
import mcp_automation  # noqa: E402
mcp_automation.register(mcp, _resolve_project)


# ==========================================
# OWASP ZAP Headless DAST Security MCP Tools
# Guardrails Enforced at MCP Server Layer:
#   1. Strict Target Allowlist (ZAP_ALLOWED_DOMAINS / ALLOWED_DOMAINS)
#   2. Passive-First & Read-Only Default + Human-in-the-Loop (HITL) Approval for Active Scan
#   3. Output Summarization & Token Control (Grouped Compact Alerts)
#   4. Polling Timeout, Concurrency Limit & Circuit Breaker
# ==========================================

def _parse_mcp_custom_headers(custom_headers_json: str):
    if not custom_headers_json or not custom_headers_json.strip():
        return None
    hdrs = json.loads(custom_headers_json)
    if isinstance(hdrs, dict) and hdrs:
        return {
            "type": "none",
            "custom_headers": [{"key": str(k), "value": str(v)} for k, v in hdrs.items()],
        }
    return None


def _format_zap_guardrail_exception(err: Exception) -> str:
    from zap_scanner_engine import (
        AllowlistViolationError,
        CircuitBreakerOpenError,
        ConcurrencyLimitError,
        HITLApprovalRequiredError,
        ProductionGuardrailError,
    )
    if isinstance(err, AllowlistViolationError):
        return json.dumps({
            "status": "BLOCKED_ALLOWLIST_VIOLATION",
            "message": str(err),
            "details": err.details,
        }, indent=2, ensure_ascii=False)
    if isinstance(err, HITLApprovalRequiredError):
        return json.dumps({
            "status": "HITL_APPROVAL_REQUIRED",
            "message": str(err),
            "details": err.details,
            "next_step": "Call zap_request_active_scan_approval(target_url, reason) and ask a human operator to approve it before calling zap_start_active_scan with the issued approval_token.",
        }, indent=2, ensure_ascii=False)
    if isinstance(err, ProductionGuardrailError):
        return json.dumps({
            "status": "BLOCKED_PRODUCTION_GUARDRAIL",
            "message": str(err),
            "production_assessment": err.assessment,
            "hint": "Use zap_passive_baseline_scan for Production, or obtain explicit authorization + confirm_production=True.",
        }, indent=2, ensure_ascii=False)
    if isinstance(err, ConcurrencyLimitError):
        return json.dumps({
            "status": "CONCURRENCY_LIMIT_REACHED",
            "message": str(err),
            "active_jobs": err.active_jobs,
            "max_concurrent_jobs": err.max_jobs,
        }, indent=2, ensure_ascii=False)
    if isinstance(err, CircuitBreakerOpenError):
        return json.dumps({
            "status": "CIRCUIT_BREAKER_OPEN",
            "message": str(err),
            "retry_after_sec": err.retry_after_sec,
        }, indent=2, ensure_ascii=False)
    return json.dumps({"status": "ERROR", "message": str(err)}, ensure_ascii=False)


_ZAP_JOB_OWNERS = {}   # job_id -> caller id, for scans started here (forgotten when the server restarts)


def _may_read_zap_job(caller, job_id, job) -> bool:
    """A scan saved to a project is for people with that project; one without a project is for whoever
    started it and people who see every project."""
    if caller["projects"] is None:
        return True
    if job.get("project_id"):
        return bool(_resolve_project(job["project_id"], caller["projects"])[0])
    return _ZAP_JOB_OWNERS.get(job_id) == caller["id"]


# --- TIER 1: READ-ONLY INSPECTION TOOLS (ZERO LOAD / SAFE DEFAULT) ---

@mcp.tool()
def zap_check_status(ctx: Context = None) -> str:
    """
    [Read-Only] Checks OWASP ZAP daemon health, version, active Target Allowlist policy,
    Concurrency Quota, and Circuit Breaker status.
    """
    _, err = _authenticate(ctx, "qa_security")
    if err:
        return err
    try:
        from zap_scanner_engine import get_zap_status
        return json.dumps(get_zap_status(), indent=2, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"online": False, "error": str(e)}, ensure_ascii=False)


@mcp.tool()
def zap_check_security_headers(target_url: str, ctx: Context = None) -> str:
    """
    [Read-Only / Passive] Performs a lightweight single-request HTTP Security Headers check
    (HSTS, CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy, CORS) without spidering
    or sending active payloads. Enforces Strict Target Allowlist.
    """
    _, err = _authenticate(ctx, "qa_security")
    if err:
        return err
    try:
        from zap_scanner_engine import check_target_security_headers_passive
        return json.dumps(check_target_security_headers_passive(target_url), indent=2, ensure_ascii=False)
    except Exception as e:
        return _format_zap_guardrail_exception(e)


@mcp.tool()
def zap_get_sitemap(base_url: str = "", max_urls: int = 60, ctx: Context = None) -> str:
    """
    [Read-Only] Returns a compact, capped summary of the Sites Tree and discovered URLs
    already present in OWASP ZAP (token-controlled). Enforces Strict Target Allowlist if base_url is provided.
    """
    # ZAP keeps the sites of every project in one tree
    caller, err = _authenticate(ctx, "qa_security")
    err = err or _full_access_only(caller, "ข้อมูลเว็บรวมใน OWASP ZAP")
    if err:
        return err
    try:
        from zap_scanner_engine import get_zap_sitemap_summary
        return json.dumps(get_zap_sitemap_summary(base_url=base_url, max_urls=max_urls), indent=2, ensure_ascii=False)
    except Exception as e:
        return _format_zap_guardrail_exception(e)


@mcp.tool()
def zap_get_scan_status(job_id: str, ctx: Context = None) -> str:
    """
    [Read-Only] Checks live progress (queued / running / completed / failed / cancelled,
    spider %, active scan %, timeout flags) of a ZAP scan job.
    """
    caller, err = _authenticate(ctx, "qa_security")
    if err:
        return err
    try:
        from zap_scanner_engine import get_zap_job_status
        job = get_zap_job_status(job_id)
        if not job or not _may_read_zap_job(caller, job_id, job):
            return json.dumps({"status": "NOT_FOUND", "job_id": job_id}, ensure_ascii=False)
        compact = {k: v for k, v in job.items() if k != "result"}
        if isinstance(job.get("result"), dict):
            from security_scanner_engine import incomplete_reasons, withhold_score
            res = withhold_score(dict(job["result"]))
            compact["summary"] = {
                "security_score": res.get("security_score"),
                "grade": res.get("grade"),
                "vulnerabilities_found": res.get("vulnerabilities_found"),
                "severity_counts": res.get("severity_counts"),
                "timed_out": bool((res.get("scan_meta") or {}).get("timed_out")),
                "incomplete_reasons": incomplete_reasons(res),
                "certificate_eligible": not incomplete_reasons(res) and int(res.get("vulnerabilities_found") or 0) == 0,
                "scan_id": res.get("scan_id"),
            }
        return json.dumps(compact, indent=2, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"status": "ERROR", "message": str(e)}, ensure_ascii=False)


@mcp.tool()
def zap_get_scan_alerts(job_id: str, min_severity: str = "Info", max_groups: int = 20, ctx: Context = None) -> str:
    """
    [Read-Only • Token-Controlled] Retrieves deduplicated, grouped vulnerability alerts from a
    completed OWASP ZAP scan job, returning ONLY essential fields (alert, risk, confidence, cweid,
    owasp, occurrences, sample_urls, evidence_sample, solution) to prevent LLM token overflow.
    """
    caller, err = _authenticate(ctx, "qa_security")
    if err:
        return err
    try:
        from zap_scanner_engine import get_zap_job_status, summarize_zap_alerts_for_llm

        job = get_zap_job_status(job_id)
        if not job or not _may_read_zap_job(caller, job_id, job):
            return json.dumps({"status": "NOT_FOUND", "job_id": job_id}, ensure_ascii=False)
        if job.get("status") != "completed" or not isinstance(job.get("result"), dict):
            return json.dumps(
                {
                    "status": job.get("status", "unknown"),
                    "phase": job.get("phase"),
                    "progress": job.get("progress"),
                    "message": job.get("message") or "Scan is not yet completed.",
                },
                indent=2,
                ensure_ascii=False,
            )

        from security_scanner_engine import incomplete_reasons, withhold_score
        res = withhold_score(dict(job["result"]))
        summary_block = summarize_zap_alerts_for_llm(
            res.get("findings") or [],
            min_severity=min_severity,
            max_groups=max_groups,
        )
        return json.dumps(
            {
                "job_id": job_id,
                "target": res.get("target"),
                "standards": res.get("standards") or [res.get("standard")],
                "security_score": res.get("security_score"),
                "grade": res.get("grade"),
                "vulnerabilities_found": res.get("vulnerabilities_found"),
                "severity_counts": res.get("severity_counts"),
                "incomplete_reasons": incomplete_reasons(res),
                "certificate_eligible": not incomplete_reasons(res) and int(res.get("vulnerabilities_found") or 0) == 0,
                **summary_block,
            },
            indent=2,
            ensure_ascii=False,
        )
    except Exception as e:
        return json.dumps({"status": "ERROR", "message": str(e)}, ensure_ascii=False)


# --- TIER 2: PASSIVE-FIRST SAFE SCAN TOOL (DEFAULT SCANNING ENTRYPOINT) ---

@mcp.tool()
def zap_passive_baseline_scan(
    target_url: str,
    standards: str = "OWASP Top 10 (2021)",
    custom_headers_json: str = "",
    project_id: str = "",
    max_pages: int = 5,
    ctx: Context = None,
) -> str:
    """
    [Passive-First Safe Scan] Starts a non-intrusive OWASP ZAP Baseline Scan (Spider + Passive Rules ONLY,
    no attack payloads). Enforces Strict Target Allowlist, Concurrency Limit, and Circuit Breaker.
    """
    caller, project_id, err = _authorize_security(ctx, project_id)
    if err:
        return err
    try:
        from zap_scanner_engine import start_zap_scan_job
        res = start_zap_scan_job(
            target_url=target_url,
            zap_mode="zap_baseline",
            standards=standards,
            project_id=project_id,
            max_pages=max_pages,
            auth_config=_parse_mcp_custom_headers(custom_headers_json),
            confirm_production=False,
            source="mcp",
        )
        _ZAP_JOB_OWNERS[res.get("job_id")] = caller["id"]
        return json.dumps(res, indent=2, ensure_ascii=False)
    except Exception as e:
        return _format_zap_guardrail_exception(e)


# --- TIER 3: HEAVY ACTIVE SCAN (HUMAN-IN-THE-LOOP GATED) ---

@mcp.tool()
def zap_request_active_scan_approval(target_url: str, reason: str = "", ctx: Context = None) -> str:
    """
    [Human-in-the-Loop Step 1] Requests human operator approval before running a heavy/intrusive
    OWASP ZAP Active Scan. Enforces Strict Target Allowlist first and returns an approval_id
    for the human operator to approve via POST /api/qa/security/zap/approvals/<approval_id>/approve.
    """
    caller, err = _authenticate(ctx, "qa_security")
    if err:
        return err
    try:
        from zap_scanner_engine import request_hitl_active_scan_approval
        return json.dumps(
            request_hitl_active_scan_approval(target_url=target_url, reason=reason, requested_by=caller["user"]),
            indent=2,
            ensure_ascii=False,
        )
    except Exception as e:
        return _format_zap_guardrail_exception(e)


@mcp.tool()
def zap_start_active_scan(
    target_url: str,
    approval_token: str,
    standards: str = "OWASP Top 10 (2021)",
    custom_headers_json: str = "",
    confirm_production: bool = False,
    project_id: str = "",
    max_pages: int = 5,
    ctx: Context = None,
) -> str:
    """
    [Human-in-the-Loop Step 2 • Heavy Active Scan] Runs a full OWASP ZAP Active Scan ONLY when
    supplied with a valid, single-use human-approved `approval_token` bound to target_url's domain.
    Enforces Strict Allowlist + HITL Gate + Production Guardrail + Concurrency Limit + Circuit Breaker.
    """
    caller, project_id, err = _authorize_security(ctx, project_id)
    if err:
        return err
    try:
        from zap_scanner_engine import start_zap_scan_job
        res = start_zap_scan_job(
            target_url=target_url,
            zap_mode="zap_active",
            standards=standards,
            project_id=project_id,
            max_pages=max_pages,
            auth_config=_parse_mcp_custom_headers(custom_headers_json),
            confirm_production=bool(confirm_production),
            source="mcp",
            approval_token=str(approval_token or "").strip(),
        )
        _ZAP_JOB_OWNERS[res.get("job_id")] = caller["id"]
        return json.dumps(res, indent=2, ensure_ascii=False)
    except Exception as e:
        return _format_zap_guardrail_exception(e)


@mcp.tool()
def zap_start_scan(
    target_url: str,
    mode: str = "baseline",
    standards: str = "OWASP Top 10 (2021)",
    custom_headers_json: str = "",
    confirm_production: bool = False,
    approval_token: str = "",
    project_id: str = "",
    max_pages: int = 5,
    ctx: Context = None,
) -> str:
    """
    Unified OWASP ZAP scan wrapper (Passive-First default: mode='baseline').
    For mode='active', requires a human-approved single-use `approval_token` from zap_request_active_scan_approval.
    All 4 MCP Guardrails (Strict Allowlist, HITL Gate, Concurrency Limit, Circuit Breaker) are enforced.
    """
    is_active = str(mode or "baseline").strip().lower() in ("active", "full", "zap_active")
    if is_active:
        return zap_start_active_scan(
            target_url=target_url,
            approval_token=approval_token,
            standards=standards,
            custom_headers_json=custom_headers_json,
            confirm_production=confirm_production,
            project_id=project_id,
            max_pages=max_pages,
            ctx=ctx,
        )
    return zap_passive_baseline_scan(
        target_url=target_url,
        standards=standards,
        custom_headers_json=custom_headers_json,
        project_id=project_id,
        max_pages=max_pages,
        ctx=ctx,
    )


# ==========================================
# Free Starter DevSecOps Stack MCP Tools
# (Gitleaks + Trivy + Nuclei + OWASP ZAP Unified Reporting & SARIF)
# ==========================================

@mcp.tool()
def security_stack_status(ctx: Context = None) -> str:
    """
    [Read-Only] Checks live readiness & versions of all 4 Free Starter Stack security tools
    (Gitleaks, Trivy, Nuclei, OWASP ZAP) and active MCP Guardrail policies.
    """
    _, err = _authenticate(ctx, "qa_security")
    if err:
        return err
    try:
        from devsecops_starter_stack import get_starter_stack_status
        return json.dumps(get_starter_stack_status(), indent=2, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"status": "ERROR", "message": str(e)}, ensure_ascii=False)


@mcp.tool()
def gitleaks_scan_secrets(
    target: str,
    is_path: bool = False,
    project_id: str = "",
    max_groups: int = 20,
    ctx: Context = None,
) -> str:
    """
    [Gitleaks • Auto-Redacted] Scans source code text or a workspace folder/file path for leaked
    secrets, API keys, and credentials. Secrets are always masked/redacted before returning to AI.
    """
    caller, project_id, err = _authorize_security(ctx, project_id)
    if not err and is_path:
        err = _server_file_error(ctx, caller)
    if err:
        return err
    try:
        from devsecops_starter_stack import run_gitleaks_scan
        from zap_scanner_engine import summarize_zap_alerts_for_llm

        res = run_gitleaks_scan(target=target, is_path=bool(is_path), project_id=project_id)
        summary = summarize_zap_alerts_for_llm(res.get("findings") or [], min_severity="Info", max_groups=max_groups)
        return json.dumps({
            "tool": "gitleaks",
            "engine": res.get("engine"),
            "target": res.get("target"),
            "security_score": res.get("security_score"),
            "grade": res.get("grade"),
            "vulnerabilities_found": res.get("vulnerabilities_found"),
            "severity_counts": res.get("severity_counts"),
            "incomplete_reasons": (res.get("scan_meta") or {}).get("incomplete_reasons") or [],
            **summary,
        }, indent=2, ensure_ascii=False)
    except Exception as e:
        return _format_zap_guardrail_exception(e)


@mcp.tool()
def trivy_scan_dependencies_or_image(
    target: str,
    scan_type: str = "fs",
    min_severity: str = "MEDIUM",
    project_id: str = "",
    max_groups: int = 20,
    ctx: Context = None,
) -> str:
    """
    [Trivy SCA & Container] Scans project dependencies/Dockerfiles (scan_type='fs') or a Docker
    image reference (scan_type='image') for CVEs and misconfigurations. Returns a compact,
    token-controlled grouped summary.
    """
    caller, project_id, err = _authorize_security(ctx, project_id)
    if not err and str(scan_type or "fs").strip().lower() != "image":
        err = _server_file_error(ctx, caller)
    if err:
        return err
    try:
        from devsecops_starter_stack import run_trivy_scan
        from zap_scanner_engine import summarize_zap_alerts_for_llm

        res = run_trivy_scan(target=target, scan_type=scan_type, min_severity=min_severity, project_id=project_id)
        summary = summarize_zap_alerts_for_llm(res.get("findings") or [], min_severity=min_severity, max_groups=max_groups)
        return json.dumps({
            "tool": "trivy",
            "engine": res.get("engine"),
            "scan_type": scan_type,
            "target": res.get("target"),
            "security_score": res.get("security_score"),
            "grade": res.get("grade"),
            "vulnerabilities_found": res.get("vulnerabilities_found"),
            "severity_counts": res.get("severity_counts"),
            "incomplete_reasons": (res.get("scan_meta") or {}).get("incomplete_reasons") or [],
            **summary,
        }, indent=2, ensure_ascii=False)
    except Exception as e:
        return _format_zap_guardrail_exception(e)


@mcp.tool()
def nuclei_scan_target(
    target_url: str,
    profile: str = "safe_misconfig",
    min_severity: str = "medium",
    approval_token: str = "",
    confirm_production: bool = False,
    project_id: str = "",
    max_groups: int = 20,
    ctx: Context = None,
) -> str:
    """
    [Nuclei • Rate-Limited & Allowlist-Guarded] Fast CVE and misconfiguration scan for Web/API.
    Defaults to non-intrusive profile='safe_misconfig'. Profile='cve_full' requires HITL approval_token
    and obeys Strict Target Allowlist (ALLOWED_DOMAINS).
    """
    _, project_id, err = _authorize_security(ctx, project_id)
    if err:
        return err
    try:
        from devsecops_starter_stack import run_nuclei_scan
        from zap_scanner_engine import summarize_zap_alerts_for_llm

        res = run_nuclei_scan(
            target_url=target_url,
            profile=profile,
            min_severity=min_severity,
            project_id=project_id,
            source="mcp",
            approval_token=approval_token,
            confirm_production=bool(confirm_production),
        )
        summary = summarize_zap_alerts_for_llm(res.get("findings") or [], min_severity=min_severity, max_groups=max_groups)
        return json.dumps({
            "tool": "nuclei",
            "profile": profile,
            "target": res.get("target"),
            "security_score": res.get("security_score"),
            "grade": res.get("grade"),
            "vulnerabilities_found": res.get("vulnerabilities_found"),
            "severity_counts": res.get("severity_counts"),
            "timed_out": bool((res.get("scan_meta") or {}).get("timed_out")),
            "incomplete_reasons": (res.get("scan_meta") or {}).get("incomplete_reasons") or [],
            **summary,
        }, indent=2, ensure_ascii=False)
    except Exception as e:
        return _format_zap_guardrail_exception(e)


@mcp.tool()
def security_stack_unified_report(
    project_id: str = "",
    limit_recent: int = 8,
    min_severity: str = "Info",
    max_groups: int = 25,
    export_sarif: bool = False,
    ctx: Context = None,
) -> str:
    """
    [Unified 4-Tool Report & SARIF 2.1.0] Aggregates recent security scan findings across
    Gitleaks, Trivy, Nuclei, and OWASP ZAP into a single deduplicated, token-controlled executive
    summary (and optional SARIF 2.1.0 payload) for AI triage and remediation planning.
    """
    caller, project_id, err = _authorize_security(ctx, project_id)
    if not err and not project_id and caller["projects"] is not None:
        err = _error("กรุณาระบุ project_id ของโปรเจกต์ที่คุณมีสิทธิ์", "PROJECT_REQUIRED")
    if err:
        return err
    try:
        from devsecops_starter_stack import build_unified_starter_stack_report
        report = build_unified_starter_stack_report(
            project_id=project_id,
            limit_recent=limit_recent,
            min_severity=min_severity,
            max_groups=max_groups,
            export_sarif=bool(export_sarif),
        )
        return json.dumps(report, indent=2, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"status": "ERROR", "message": str(e)}, ensure_ascii=False)


# ==========================================
# Server Entrypoint
# ==========================================

# ==========================================
# Spectra QA — 3-Layer QA Security AI Agent MCP Tools
# (6-Category QA Model: Rules & Checklist, Spec Audit, Auth Matrix, ZAP Traffic, Quality Gate)
# ==========================================

@mcp.tool()
def get_qa_security_rules(ctx: Context = None) -> str:
    """
    [Layer 1 • Rules & Checklist] Returns the 6 QA Security categories, deterministic audit rules
    (Data Exposure, Access Control 403, Verbose Error, Cookie Flags), Layer 3 Guardrails,
    and Exit Criteria Quality Gate definitions.
    """
    _, err = _authenticate(ctx, "qa_security")
    if err:
        return err
    try:
        from qa_security_agent import load_qa_security_rules
        return json.dumps(load_qa_security_rules(), indent=2, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"status": "ERROR", "message": str(e)}, ensure_ascii=False)


@mcp.tool()
def audit_spec_for_security(
    spec_text: str,
    project_id: str = "",
    use_ai: bool = True,
    ctx: Context = None,
) -> str:
    """
    [Layer 2 • Shift-Left Co-pilot] Analyzes SRS or Swagger/OpenAPI spec text to identify
    security hotspots (IDOR, Parameter Tampering, Role Bypass, File Upload, Sensitive Data)
    and generates Security Test Cases + Manual HITL Business Logic Checklist.
    """
    _, project_id, err = _authorize_security(ctx, project_id)
    if err:
        return err
    try:
        from qa_security_agent import audit_spec_for_security as _audit_spec
        res = _audit_spec(spec_text=spec_text, project_id=project_id, use_ai=bool(use_ai))
        return json.dumps(res, indent=2, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"status": "ERROR", "message": str(e)}, ensure_ascii=False)


@mcp.tool()
def run_auth_matrix_test(
    endpoints_json: str,
    tokens_json: str,
    base_url: str = "",
    logout_check_token: str = "",
    project_id: str = "",
    ctx: Context = None,
) -> str:
    """
    [Layer 2 • Semi-Auto Access Control Matrix] Tests Staging/UAT endpoints across multiple test
    account roles (e.g., admin, user_a, user_b, guest) to verify HTTP 401/403 enforcement,
    detect IDOR/Role Bypass, check JSON sensitive data exposure, and optionally verify revoked
    post-logout tokens. Enforces Layer 3 Staging Allowlist, Rate Limit, and Circuit Breaker.

    Args:
        endpoints_json: JSON array of objects, e.g. '[{"method":"GET","path":"/api/admin/users","allowed_roles":["admin"]}]'
        tokens_json: JSON object of role->token, e.g. '{"admin":"Bearer ...","user_a":"Bearer ...","guest":""}'
        base_url: Staging/UAT base URL (Production domains are strictly blocked).
        logout_check_token: Optional revoked token to verify post-logout invalidation.
    """
    _, project_id, err = _authorize_security(ctx, project_id)
    if err:
        return err
    try:
        from qa_security_agent import run_auth_matrix_test as _run_matrix
        endpoints = json.loads(endpoints_json) if isinstance(endpoints_json, str) else endpoints_json
        tokens = json.loads(tokens_json) if isinstance(tokens_json, str) else tokens_json
        res = _run_matrix(
            endpoints=endpoints,
            tokens=tokens,
            base_url=base_url,
            logout_check_token=logout_check_token,
            project_id=project_id,
            source="mcp",
        )
        return json.dumps(res, indent=2, ensure_ascii=False)
    except Exception as e:
        return _format_zap_guardrail_exception(e)


@mcp.tool()
def inspect_zap_traffic(
    target_url: str,
    project_id: str = "",
    ctx: Context = None,
) -> str:
    """
    [Layer 2 • Auto-Audit ZAP Traffic] Pulls passive alerts and captured HTTP traffic from
    OWASP ZAP (collected during Playwright/Cypress E2E runs) and inspects for Excessive Data
    Exposure (Rule 1), Cookie Flags (Rule 4), and Verbose Errors (Rule 3). Falls back to
    passive HTTP header audit if ZAP is offline. Enforces Strict Target Allowlist.
    """
    # ZAP keeps the traffic of every project together, so target_url does not say whose it is
    caller, project_id, err = _authorize_security(ctx, project_id)
    err = err or _full_access_only(caller, "ข้อมูล Traffic รวมใน OWASP ZAP")
    if err:
        return err
    try:
        from qa_security_agent import inspect_zap_traffic as _inspect_zap
        res = _inspect_zap(target_url=target_url, project_id=project_id, source="mcp")
        return json.dumps(res, indent=2, ensure_ascii=False)
    except Exception as e:
        return _format_zap_guardrail_exception(e)


@mcp.tool()
def generate_security_report(
    findings_json: str,
    target_label: str = "Spectra QA Unified Security Audit",
    include_manual_checklist: bool = True,
    ctx: Context = None,
) -> str:
    """
    [Layer 2 & 3 • Quality Gate Report] Deduplicates findings from ZAP, Auth Matrix, and Spec Audit,
    maps them to OWASP Top 10, evaluates Exit Criteria (FAIL_BLOCKER / WARNING / PASS), and returns
    Markdown + JSON + SARIF 2.1.0 + Manual HITL Business Logic Checklist.
    """
    _, err = _authenticate(ctx, "qa_security")
    if err:
        return err
    try:
        from qa_security_agent import generate_security_report as _gen_report
        findings = json.loads(findings_json) if isinstance(findings_json, str) else findings_json
        res = _gen_report(
            findings=findings,
            target_label=target_label,
            include_manual_checklist=bool(include_manual_checklist),
        )
        return json.dumps(res, indent=2, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"status": "ERROR", "message": str(e)}, ensure_ascii=False)


if __name__ == "__main__":
    # Check if SSE mode is explicitly requested
    is_sse = "--sse" in sys.argv or os.environ.get("MCP_TRANSPORT", "").lower() == "sse"
    
    if is_sse:
        logger.info("Starting Spectra QA Consult MCP Server on SSE transport (Port 8000)...")
        import uvicorn
        app = mcp.sse_app()

        async def logging_middleware(scope, receive, send):
            has_sent_padding = False
            if scope["type"] == "http":
                req_path = scope.get("path", "")
                if req_path in ("/health", "/mcp/health"):
                    tool_count = 0
                    try:
                        tool_count = len(mcp._tool_manager._tools)
                    except Exception:
                        pass
                    payload = json.dumps({
                        "status": "ok",
                        "server": "Spectra QA Consult Server",
                        "transport": "sse",
                        "tools": tool_count,
                    }).encode("utf-8")
                    await send({
                        "type": "http.response.start",
                        "status": 200,
                        "headers": [
                            (b"content-type", b"application/json"),
                            (b"content-length", str(len(payload)).encode("ascii")),
                            (b"cache-control", b"no-store"),
                        ],
                    })
                    body_out = b"" if scope.get("method", "GET").upper() == "HEAD" else payload
                    await send({"type": "http.response.body", "body": body_out, "more_body": False})
                    return
                logger.info(f">>> Incoming Request: {scope['method']} {req_path}")

            async def logging_send(message):
                nonlocal has_sent_padding
                if message["type"] == "http.response.start":
                    headers = message.get("headers", [])
                    new_headers = []
                    is_sse_stream = False
                    for k, v in headers:
                        if k.lower() == b"content-type" and b"text/event-stream" in v.lower():
                            is_sse_stream = True
                        if k.lower() == b"cache-control":
                            v = v + b", no-transform"
                        new_headers.append((k, v))
                    if is_sse_stream:
                        new_headers = [(k, v) for k, v in new_headers if k.lower() != b"content-length"]
                    if not any(k.lower() == b"cache-control" for k, v in headers):
                        new_headers.append((b"cache-control", b"no-cache, no-transform"))
                    message["headers"] = new_headers
                elif message["type"] == "http.response.body":
                    body = message.get("body", b"")
                    if not has_sent_padding and scope.get("path", "").startswith("/sse"):
                        padding = b": " + (b"x" * 8192) + b"\n\n"
                        message["body"] = padding + body
                        has_sent_padding = True
                        
                await send(message)
            await app(scope, receive, logging_send)

        uvicorn.run(logging_middleware, host="0.0.0.0", port=8000, proxy_headers=True, forwarded_allow_ips="*")
    else:
        # Standard stdio mode for Claude Desktop / Cursor
        logger.info("Starting Spectra QA Consult MCP Server on stdio transport...")
        mcp.run(transport="stdio")
