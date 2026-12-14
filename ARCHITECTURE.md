# 🏛️ ARCHITECTURE.md — โครงสร้างระบบ มาตรฐานโค้ด และกฎเหล็ก (Spectra QA)

> **คู่มือสถาปัตยกรรมกลางสำหรับทีม AI Agents**
> ใช้ไฟล์นี้เป็นแหล่งอ้างอิงหลักด้านเวอร์ชันเทคโนโลยี แผนผังโฟลเดอร์ กฎการเขียนโค้ด และ **ข้อห้ามเด็ดขาด (Hard Constraints)** ก่อนลงมือแก้ไขไฟล์ใดๆ ในโปรเจกต์

---

## 1. Tech Stack & Versions (อ้างอิงจากซอร์สโค้ดจริง)

### 1.1 Backend & AI Orchestration (`backend/`, `requirements.txt`, `Dockerfile.backend`)
- **Runtime:** Python `3.11` (ใน Docker `python:3.11-slim`) และรองรับ Python `3.12` (สำหรับ Local Windows/Linux Dev)
- **Web Server & API:** Flask `3.0.3`, Flask-CORS `4.0.1`, Werkzeug `3.0.4`, Gunicorn `>=22.0.0` (Production: 2 workers × 4 threads, Port `5000` ภายใน / Docker Host Port `8125`)
- **AI / LLM SDK:** `google-genai >=1.0.0` (SDK หลัก) โดยมี `google-generativeai >=0.8.0` เป็น fallback เฉพาะจุดเก่า — ทุกการเรียก Text Generation ถูกควบคุมผ่าน `backend/gemini_utils.py` (`GEMINI_FORCE_MODEL=gemini-3.1-flash-lite`)
- **Vector Embeddings & RAG:** `sentence-transformers >=3.0.0` โมเดล `paraphrase-multilingual-MiniLM-L12-v2` (ขนาดเวกเตอร์ **384 มิติ**) + `psycopg2-binary >=2.9.9`
- **Document, OCR & TTS:** `pypdfium2 >=4.30.0`, `pdf2image ==1.17.0` (+ Poppler), `Pillow ==10.4.0`, `opencv-python ==4.10.0.84`, `openpyxl >=3.1.5`, `reportlab >=4.2.0`, `beautifulsoup4 >=4.12.3`, `markdown >=3.6`, `edge-tts >=7.0.0`, `gTTS >=2.5.0`
- **Browser Automation:** `playwright >=1.40.0` (Python Sync/Async API สำหรับสำรวจเว็บ + Node.js `@playwright/test` TypeScript สำหรับรันสคริปต์ใน `backend/playwright_tests/`)
- **MCP Server:** `mcp[cli] >=1.0.0,<2.0.0` (`FastMCP`), `uvicorn >=0.30.0` (รองรับ `stdio` และ `SSE` บน Port `8000`)
- **Auth & Crypto:** `PyJWT >=2.8.0` (HS256 JWT + DB Revocation Check), Personal API Tokens (`sqa_*` เก็บแบบ SHA-256), Fernet Encryption สำหรับเก็บ Test Site Credentials (`backend/test_account_store.py`)

### 1.2 Frontend (`svelte-app/package.json`)
- **Package Manager:** `npm` เท่านั้น (ยึดตาม `svelte-app/package-lock.json`)
- **Framework & Build:** Svelte `^5.53.7`, Vite `^8.0.0`, `@sveltejs/vite-plugin-svelte ^7.0.0` (Dev Port `5173`, Proxy `/api` และ `/uploads` ไปยัง `http://127.0.0.1:5000`)
- **Visualization Libraries:**
  - `@xyflow/svelte ^1.6.6` — กระดานต่อโหนด DAG Workflow Builder
  - `three ^0.187.0` — ห้องแล็บ 3D Orchestration Lab (`OrchestrationLab3D.svelte`)
  - `mermaid ^11.17.2` — เรนเดอร์แผนภาพ Flow / Sequence / Architecture

### 1.3 Databases & Security Containers (`docker-compose.yml`)
- **Primary QA & Vector DB (`qa_agent_db`):** Image `pgvector/pgvector:pg16` (Host Port `8123` → `5432`) เก็บโปรเจกต์ เอกสาร เวกเตอร์ `VECTOR(384)` ผลการตรวจ Test Cases การสแกน และประวัติการใช้งาน Token/OCR
- **Auth & Governance DB (`spectra_auth_db`):** Image `postgres:16` (Host Port `8124` → `5432`, DB Name ค่าเริ่มต้น `postgres`) เก็บตาราง `users`, `user_api_tokens`, `revoked_jwt_tokens`, `user_audit_logs`, `permission_templates`
- **Headless Security Tools:**
  - `owasp_zap` (`ghcr.io/zaproxy/zaproxy:stable`, Internal Docker Port `8090` เท่านั้น ไม่เปิดออก Host)
  - CLI Binaries ใน Backend Container: **Gitleaks** `v8.21.2`, **Trivy** `v0.58.1`, **Nuclei** `v3.3.7`

---

## 2. Folder Structure & Module Map

```text
d:\OCR\
├── PROJECT_SPEC.md                  # [ค่ากลาง 1] นิยาม เป้าหมาย ขอบเขต และ Non-goals
├── ARCHITECTURE.md                  # [ค่ากลาง 2] โครงสร้างระบบ กฎการเขียนโค้ด และข้อห้าม
├── STATE.md                         # [ค่ากลาง 3] สถานะล่าสุด บั๊กที่พบ และ Decision Log (ADR)
├── TASKS.md                         # [ค่ากลาง 4] รายการงานย่อยสำหรับแบ่งงาน AI Agents
├── DESIGN.md                        # ระบบสี ฟอนต์ และ UI Tokens ("The Spectrum Command Deck")
├── PRODUCT.md                       # ข้อมูลภาพรวมผลิตภัณฑ์และหลักการออกแบบ
├── CLAUDE.md                        # กฎย่อสำหรับการรันเทสต์และการตั้งค่า env/npm
│
├── backend/
│   ├── app.py                       # Flask App Factory, CORS, Security Headers, +07:00 Timestamp Filter
│   ├── mcp_server.py                # FastMCP Server (38 tools, stdio & SSE port 8000)
│   ├── gemini_utils.py              # Global Model Cost Guard (SDK Monkey-Patch) + Multi-Key Rotation
│   ├── db_ingestion.py              # PostgreSQL Connections (Main/OCR/Auth) + pgvector Hybrid RAG
│   ├── ocr_engine.py                # Hybrid Native PDF + Gemini Vision OCR (thinking_budget=0)
│   ├── spell_checker.py             # 3-Layer Thai/English Proofreader & Safe Offset Matcher
│   ├── format_checker.py            # ตรวจสอบรูปแบบเอกสารด้วยกฎ Regex
│   ├── dictionary_manager.py        # จัดการคลังคำศัพท์เฉพาะทางภาษาไทย
│   │
│   ├── core/
│   │   ├── config.py                # โหลด .env, ตั้งค่า Path uploads/, ขนาดไฟล์สูงสุด 50MB, Auto-init DB
│   │   ├── auth.py                  # JWT, sqa_* API Key, Login Rate Limit, Menu/Project RBAC Guards
│   │   └── job_queue.py             # Bounded ThreadPoolExecutor + SSE Progress Stream
│   │
│   ├── routes/                      # 13 Flask Blueprints แยกตามโดเมน
│   │   ├── __init__.py              # ลำดับการลงทะเบียน Blueprints ทั้งหมด
│   │   ├── auth_users.py            # Login/Logout, Users CRUD, Permission Templates, API Keys, SPA Static
│   │   ├── projects.py              # Projects CRUD & Environment URLs
│   │   ├── ocr_dictionary.py        # OCR Stream, Spellcheck, Custom Dictionary, OCR History
│   │   ├── knowledge_base.py        # KB Upload, Chunking, Hybrid Search, Feedback Memory
│   │   ├── skills.py                # Agent Skills CRUD & SKILL.md Seeding
│   │   ├── qa_consult.py            # Multi-stage QA Consult SSE, Visual Pages, Transactions, Email
│   │   ├── exit_criteria.py         # Exit Criteria Templates & Gate Evaluation
│   │   ├── research_requirements.py # QA Research Stream, Requirements, Usage/Credit, & /api/qa/security/*
│   │   ├── automation_agents.py     # 5-Phase Playwright APIs, Master Agent, Companion TTS, Workflows
│   │   ├── doc_creator_flow.py      # Document Creation, Rule Training, Flow Diagrams, Stitch/Figma
│   │   ├── api_collections.py       # OpenAPI/Postman, Sniffer, Extension Sync, Notifications, Webhooks
│   │   ├── board_cards.py           # Trello & GitHub Issues Two-Way Sync
│   │   └── platform_intelligence.py # Release Readiness, Traceability, Issue Sync, AI Observability, Jobs
│   │
│   ├── orchestrator/
│   │   ├── master_agent.py          # MasterAgent Function-Calling Loop (4 steps) & 3D Companion Chat
│   │   ├── workflow_engine.py       # DAG Topological Runner & Generator-vs-Critic Debate Loop
│   │   ├── agents.py                # QAConsultAgent, QAResearchAgent, QASecurityAgent, Spell/Format Agents
│   │   ├── pipeline.py              # Sequential Document Verification Pipeline
│   │   └── state.py                 # Pydantic v2 State Schemas
│   │
│   ├── agent_1_ingestion.py         # สกัด Structured Requirements ตามรหัส ID (FR/NFR/REQ)
│   ├── agent_3_alignment.py         # คำนวณ Req-to-TC Coverage 100% + AI Gap Analysis
│   ├── agent_5_test_runner.py       # รันสคริปต์ Playwright แบบแยก Environment + RCE Denylist + Self-Healing
│   ├── agent_6_doc_creator.py       # สร้างเอกสาร SRS / Test Case / UAT / PDF & Surgical Refinement
│   ├── agent_7_flow_analyzer.py     # สร้าง Sitemap, Mermaid Diagrams, Wireframes & Stitch UI
│   ├── agent_playwright_automation.py # เอนจินหลัก 5-Phase Playwright Automation & SSRF Guard
│   ├── agent_live_run.py            # รัน Playwright พร้อมจับภาพหน้าจอแบบ Live Step-by-Step
│   ├── agent_test_data.py           # ตรวจสอบความพร้อมข้อมูลทดสอบ (Data Probe, Pools, td() JSON)
│   ├── agent_portable_bundle.py     # ส่งออกโปรเจกต์ Playwright เป็นไฟล์ ZIP พร้อมรันนอกระบบ
│   ├── agent_card_tester.py         # จับคู่และรันทดสอบจากการ์ดงาน Trello/GitHub
│   ├── testcase_generator.py        # สร้าง Workbook Test Case แยกตามเมนูพร้อมคุมงบ USD
│   ├── testcase_excel_styler.py     # จัดรูปแบบไฟล์ Excel Test Case มาตรฐานองค์กร
│   ├── test_account_store.py        # จัดเก็บบัญชีล็อกอินเว็บเป้าหมายแบบเข้ารหัส Fernet ต่อโปรเจกต์
│   ├── security_scanner_engine.py   # Web / API Collection / SAST Scanner & Excel/HTML/SARIF/Cert Export
│   ├── qa_security_agent.py         # 3-Layer Security Agent (Rules -> Shift-Left/AuthMatrix/ZAP -> Gate)
│   ├── zap_scanner_engine.py        # OWASP ZAP Client, Allowlist, Production Guard & HITL Approval
│   ├── devsecops_starter_stack.py   # Wrapper รัน Gitleaks, Trivy, Nuclei
│   ├── platform_intelligence.py     # Go/No-Go Engine, Traceability, Jira/GitHub/Slack/Teams Sync
│   ├── agent_2_web_explorer.py      # [LEGACY/ORPHANED] แทนที่ด้วย agent_playwright_automation.py แล้ว
│   └── agent_4_test_generator.py    # [LEGACY/ORPHANED] แทนที่ด้วย agent_playwright_automation.py แล้ว
│
├── svelte-app/                      # Active Frontend (Svelte 5 + Vite 8)
│   ├── src/
│   │   ├── App.svelte               # App Shell, Sidebar Navigation, RBAC Guard & Lazy View Loader
│   │   └── lib/
│   │       ├── qaAgentsCatalog.js   # Single Source of Truth ของ 8 ตัวละคร "ดร." (SPEC-01 ถึง SPEC-08)
│   │       ├── authStore.js         # JWT Store, Fetch Interceptor (/api/*), Auto-Logout & Menu RBAC
│   │       └── *.svelte             # คอมโพเนนต์แต่ละเมนู (QAConsult, QATestAutomation, QASecurity, ฯลฯ)
│   └── package.json
│
├── chrome-extension/                # Manifest V3 Chrome Extension ("Spectra QA - Network & API Sniffer")
├── mcp-proxy/                       # Node.js Bridge แปลง stdio <-> Remote SSE สำหรับ Claude Desktop
├── data/                            # thai_custom_words.txt, qa_security_rules.json, observability logs
├── tests/                           # ชุดทดสอบอัตโนมัติของระบบ (pytest / unittest 16+ ไฟล์)
├── frontend/                        # [LEGACY FALLBACK] หน้าเว็บ Vanilla JS ยุคแรก (ไม่ได้ใช้งานแล้ว)
├── docker-compose.yml               # นิยาม 6 Containers หลักของระบบ
└── Dockerfile.backend               # อิมเมจ Backend พร้อม Poppler, Chromium, Nuclei, Trivy, Gitleaks
```

---

## 3. Coding Conventions & Style Guide

### 3.1 Python Backend Conventions
1. **การตั้งชื่อ (Naming):** ใช้ `snake_case` สำหรับฟังก์ชัน ตัวแปร และชื่อไฟล์โมดูล; ใช้ `PascalCase` สำหรับคลาส (`MasterAgent`, `QAConsultAgent`); ใช้ `UPPER_SNAKE_CASE` สำหรับค่าคงที่และการตั้งค่า
2. **โครงสร้าง API Routes:**
   - ทุก Endpoint ใหม่ต้องอยู่ใน Blueprint ที่ตรงตามโดเมนใน `backend/routes/` (ห้ามยัด Route ใหม่ลงใน `backend/app.py` โดยตรง)
   - ทุก Endpoint ที่เข้าถึงข้อมูลเฉพาะเมนูหรือเฉพาะโปรเจกต์ **ต้อง** ติด Decorator `@token_required`, `@menu_required("<menu_key>")` และตรวจสิทธิ์โปรเจกต์ด้วย `@project_access_required` หรือ `check_project_access(project_id)` จาก `backend/core/auth.py`
   - รูปแบบ JSON Error มาตรฐาน: คืนค่า `jsonify({"error": "ข้อความอธิบายที่ชัดเจน", "code": "OPTIONAL_ERROR_CODE"}), <status_code>`
3. **Database Queries (`psycopg2`):**
   - ใช้ Connection Helper จาก `backend/db_ingestion.py` เสมอ: `get_db_connection()` (ข้อมูล QA/RAG), `get_ocr_db_connection()` (ประวัติ OCR/Usage), `get_auth_db_connection()` (ข้อมูลผู้ใช้/Token)
   - **บังคับใช้ Parameterized Queries (`%s`, `%s::uuid`) 100%** ห้ามต่อสตริง SQL ด้วย `f"..."` หรือ `.format()` เด็ดขาด และต้อง `conn.close()` ในบล็อก `finally:` ทุกครั้ง
4. **การเรียกใช้ Gemini LLM & Prompt Security:**
   - เรียกผ่านฟังก์ชันกลางใน `backend/gemini_utils.py` (เช่น `generate_content_with_rotation()` เพื่อรองรับการสลับ API Key อัตโนมัติและบันทึก Token Usage ลง `api_usage_logs`)
   - ข้อมูลที่มาจากผู้ใช้ เอกสารภายนอก หรือ DOM หน้าเว็บ ก่อนใส่ลง Prompt ต้องครอบด้วย `build_untrusted_block(label, content)` เพื่อป้องกัน Prompt Injection
5. **เวลาและเขตเวลา (Timezone):** ระบบแสดงผลเวลาเป็น `Asia/Bangkok (+07:00)` โดย `app.py` มี `localize_json_timestamps` แปลงค่า ISO Timestamp ตอนส่งออก ดังนั้นใน DB ให้เก็บเป็น UTC/TIMESTAMPTZ มาตรฐาน

### 3.2 Svelte 5 Frontend & UI Style Guide
1. **การเรียก API (`fetch`):**
   - เรียกด้วย **Relative Path** เสมอ เช่น `fetch('/api/projects')` **ห้าม Hardcode `http://localhost:5000`** เพื่อให้ Fetch Interceptor ใน `svelte-app/src/lib/authStore.js` แนบ Header `Authorization: Bearer <token>` และจัดการ `401 Auto-Logout` ให้อัตโนมัติ
2. **การเพิ่มหรือแก้ไขหน้าเมนู:**
   - โหลดหน้าจอขนาดใหญ่แบบ Lazy Import ผ่าน `VIEW_LOADERS` ใน `svelte-app/src/App.svelte`
   - ข้อมูลตัวละคร Agent ทั้ง 8 ตัว (ชื่อ ตำแหน่ง สี เสียงพูด คำทักทาย) ต้องอ้างอิงจาก `svelte-app/src/lib/qaAgentsCatalog.js` ที่เดียว ห้ามคัดลอกไป Hardcode ซ้ำตามไฟล์ `.svelte` อื่น
3. **Design System ("The Spectrum Command Deck" — `DESIGN.md`):**
   - พื้นหลังโทนมืดเข้ม (`#050505` `deep-midnight`, `#0a0b12` `obsidian-surface`, `#12141c` `slate-panel`) คั่นด้วยเส้นขอบบางโปร่งแสง 1px และสีเน้น Indigo-Violet (`#6366f1`, `#a855f7`) / Cyan (`#06b6d4`)
   - ฟอนต์สองภาษา: หัวข้อและป้ายกำกับภาษาอังกฤษใช้ `Outfit, Inter, sans-serif` ส่วนเนื้อหาและภาษาไทยใช้ `Prompt, sans-serif`
4. **โทนภาษาสองภาษา (Bilingual Thai/English):**
   - ข้อความแจ้งเตือน รายงานผล QA และคำอธิบายสำหรับผู้ใช้ทั่วไปใช้ภาษาไทยที่เป็นทางการและเข้าใจง่าย ควบคู่กับศัพท์เทคนิคภาษาอังกฤษที่แม่นยำ (เช่น `Test Case`, `Exit Criteria`, `Severity`, `Playwright`)
   - การตรวจสอบวันที่ในเอกสารราชการหรือเอกสารองค์กรไทย ต้องรองรับการแปลงปีพุทธศักราช (`พ.ศ. - 543 = ค.ศ.`) เสมอ

---

## 4. Constraints (ข้อห้ามเด็ดขาดสำหรับ AI ทุกตัว)

1. **ห้ามแก้หรือบายพาส `backend/gemini_utils.py` (`enforce_model`):**
   - ห้ามลบ SDK Monkey-Patch หรือเปลี่ยน `DEFAULT_FALLBACK_MODELS` ให้ชี้ไปหาโมเดลตระกูล `pro` โดยพลการ เพราะเป็นกลไกป้องกันค่าใช้จ่ายบานปลายของทั้งแพลตฟอร์ม
2. **ห้ามแก้ไขไฟล์ Legacy / Orphaned แทนไฟล์จริง:**
   - ห้ามแก้ไข UI ในโฟลเดอร์ `frontend/` (ให้แก้ใน `svelte-app/` เท่านั้น)
   - ห้ามเพิ่มฟีเจอร์ลงใน `backend/agent_2_web_explorer.py` หรือ `backend/agent_4_test_generator.py` (ให้แก้ที่ `backend/agent_playwright_automation.py`)
   - ห้ามเขียนโค้ดเชื่อมต่อไฟล์ `qa_database.db`
3. **ห้ามทำ Destructive Database Schema Changes:**
   - ห้ามรัน `DROP TABLE`, `TRUNCATE`, หรือลบ/เปลี่ยนชื่อคอลัมน์ที่มีข้อมูลอยู่แล้วใน `qa_agent_db` และ `spectra_auth_db` การเพิ่มโครงสร้างต้องทำผ่าน `CREATE TABLE IF NOT EXISTS` หรือ `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` ที่ไม่กระทบข้อมูลเดิม
4. **ห้ามลดทอน Security Guardrails ทั้ง 5 จุด:**
   - (1) `ADMIN_FORBIDDEN_MENUS = frozenset({'master_agent'})` ใน `backend/core/auth.py`
   - (2) SSRF Guards ใน `mcp_server.py` (`_is_safe_url`) และ `agent_playwright_automation.py` (`validate_navigation_url`, `install_playwright_ssrf_guard`)
   - (3) Static RCE Code Denylist (`_FORBIDDEN_CODE_PATTERNS`) และการรัน `subprocess.run(..., shell=False)` แบบตัดตัวแปรความลับใน `agent_5_test_runner.py`
   - (4) HITL Approval Token (`ZAP_MCP_ACTIVE_REQUIRES_HITL`) และ `validate_zap_target_allowlist` / `detect_production_target` ใน `zap_scanner_engine.py`
   - (5) การตรวจสอบความแข็งแรงของ `SECRET_KEY` และ `JWT_SECRET` (ห้ามใส่ค่า `*_change_me` ใน Production)
5. **กฎการจัดการ Error (No Silent Swallowing of Critical Bugs):**
   - ห้ามเขียน `except Exception: pass` กลืน Error ของคำสั่ง SQL หรือ Auth โดยไม่บันทึก `logger.warning` / `logger.error` เด็ดขาด (ยกเว้นจุดที่เป็น Optional Enrichment ที่ระบุเหตุผลชัดเจนและมีค่า Fallback ที่ถูกต้อง)
6. **กฎการทำงานร่วมกันของ AI หลายตัว (Multi-Agent File Locking Rule):**
   - ก่อนแก้ไขโค้ด ต้องตรวจไฟล์ `STATE.md` และ `TASKS.md` เสมอ
   - ห้าม AI สองตัวแก้ไขไฟล์เดียวกันพร้อมกัน ให้เปลี่ยนสถานะงานใน `TASKS.md` เป็น `[/]` พร้อมระบุชื่อ Agent และรายชื่อไฟล์ที่ล็อกไว้ก่อนเริ่มแก้ และรัน `pytest` ยืนยันก่อนเปลี่ยนสถานะเป็น `[x]`
