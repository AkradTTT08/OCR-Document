# 🔬 Spectra QA — Multi-Agent QA Platform

Spectra QA คือแพลตฟอร์ม **Multi-Agent สำหรับงาน Software Testing** ที่รวมงานของ QA/Tester ไว้ในที่เดียว ตั้งแต่อ่านเอกสาร Requirement → วิเคราะห์ Flow → สร้าง Test Case → ทำ Automation / Performance / Security → ติดตาม Defect → ตัดสิน Go/No-Go ก่อนขึ้นระบบจริง

- ทุกงานผูกกับ **Project** และแต่ละบัญชีเห็นเฉพาะเมนู/โปรเจกต์ที่ได้รับสิทธิ์
- เมนูฝั่ง User แต่ละเมนูคือ **AI Agent หนึ่งตัว** (ตัวละคร "ดร." ที่มีบุคลิก เสียงพูด และความเชี่ยวชาญเฉพาะ) นิยามไว้ที่ [`svelte-app/src/lib/qaAgentsCatalog.js`](svelte-app/src/lib/qaAgentsCatalog.js)
- ขับเคลื่อนด้วย **Google Gemini** (ผ่าน `google-genai` SDK) และรองรับ **MCP (Model Context Protocol)** ให้ AI ภายนอกเรียกใช้ได้

---

## 🧑‍🔬 Agent ต่อเมนู (ฝั่ง User)

| Badge | เมนู | Agent | หน้าที่ | Backend หลัก |
|---|---|---|---|---|
| SPEC-01 | QA Analysis Diagram | ดร.วิศิษฏ์ | แปลง Requirement เป็น Flow / Sequence / Architecture Diagram | `agent_7_flow_analyzer.py` |
| SPEC-02 | QA Document Creation | ดร.อักษรา | สร้างเอกสาร SRS, Test Case, UAT, Exit Criteria | `agent_6_doc_creator.py` |
| SPEC-03 | QA Consult | ดร.ปรีชา | ตรวจเอกสารเทียบ Knowledge Base, Gap Analysis, Exit Criteria Gate | `routes/qa_consult.py` |
| SPEC-04 | QA Performance | ดร.เวคิน | รวบรวม API (Sniffer / API Collection) แล้ว**สร้างสคริปต์ k6 ให้ดาวน์โหลดไปรันเอง** (สร้างจาก template ในเบราว์เซอร์ ไม่ได้รัน Load Test ในระบบ) | `QAPerformance.svelte`, `routes/api_collections.py` |
| SPEC-05 | QA Test Automation | ดร.จักรกฤษณ์ | วางแผน ROI → Gap Analysis → สร้าง/รัน/ซ่อมสคริปต์ Playwright | `agent_playwright_automation.py`, `agent_1`–`agent_5` |
| SPEC-06 | QA Research | ดร.เมธาวี | ค้นคว้ามาตรฐาน QA และเปรียบเทียบเครื่องมือ | `routes/research_requirements.py` |
| SPEC-07 | QA Security | ดร.ภูผา | สแกน OWASP / ZAP / Nuclei และออกรายงาน Excel + ใบรับรอง PDF | `security_scanner_engine.py` (เมนู), `qa_security_agent.py` (MCP tools 3 ชั้น: Rules → Tools → Guardrails) |
| SPEC-08 | QA Board Card | ดร.กฤตยา | Kanban, Defect Severity, ปิด Sprint — เชื่อม **Trello** และ **GitHub** | `routes/board_cards.py`, `agent_card_tester.py` |

### Pipeline ภายใน QA Test Automation

| ขั้น | Agent | สิ่งที่ทำจริงในโค้ดปัจจุบัน |
|---|---|---|
| 1 | Ingestion (`agent_1_ingestion.py`) | สกัด Structured Requirements จากเอกสาร (หน้า Automation ใช้เฉพาะเอกสารประเภท **SRS**) |
| 1.5 | Strategy Planner | ประเมิน ROI ว่าข้อไหนควรทำ Automate / บางส่วน / Manual เท่านั้น (บันทึกใน `qa_automation_strategies`) |
| 2 | Web Explorer (`agent_2_web_explorer.py`) | ใช้ Playwright ไล่เปิดลิงก์ เก็บ element แล้วให้ Gemini สรุปโครงสร้างหน้าเว็บ |
| 3 | Alignment (`agent_3_alignment.py`) | เทียบ Requirement กับเว็บจริง → Gap Report |
| 4 | Test Generator (`agent_4_test_generator.py`) | สร้างสคริปต์ Playwright (TypeScript, Page Object Model) |
| 5 | Runner / Self-Healing (`agent_5_test_runner.py`) | รันสคริปต์ และเมื่อพังจะให้ Gemini แก้โค้ดจาก **error log + โค้ดเดิม** |

## 🧭 ชั้นประสานงานและเมนูอื่น

- **Master Agent** (`orchestrator/master_agent.py`, เมนูฝั่ง **User เท่านั้น** — บัญชี Admin ถูกห้ามเข้าทั้งฝั่งหน้าเว็บและ backend): แชตกลาง "Spectra Bot" ที่เรียก tool ได้ เช่น ค้น Knowledge Base, ดูภาพรวมโปรเจกต์, ส่งงานต่อให้ Agent ตัวอื่น
- **AI Workflow Builder** (`orchestrator/workflow_engine.py`, ฝั่ง User): ต่อ node `input → agent → debate → output` เป็น DAG มีโหมด debate ให้ Agent ถกกันหลายรอบจนผ่าน critic
- **Release & Ops Hub** (`platform_intelligence.py`, ทุกบัญชีที่มีสิทธิ์อย่างน้อยหนึ่งเมนู): Go/No-Go Dashboard, Traceability Matrix (SRS ↔ TC ↔ API ↔ Security), Issue Sync ไป GitHub / Jira / Slack / MS Teams, AI Observability
- **เมนูฝั่ง Admin:** Thai/EN OCR & Spell Check, Project Management, Knowledge Base, Skills, Members, Exit Criteria, API Collection, API Usage

สิทธิ์เมนูเริ่มต้นกำหนดไว้ที่ `DEFAULT_USER_MENUS` / `DEFAULT_ADMIN_MENUS` ใน [`backend/core/auth.py`](backend/core/auth.py) และ [`svelte-app/src/lib/authStore.js`](svelte-app/src/lib/authStore.js)

---

## 🏗️ Tech Stack

| ส่วน | เทคโนโลยี |
|---|---|
| Frontend | Svelte 5 + Vite (`svelte-app/`, dev port **5173**) |
| Backend | Flask (`backend/app.py`, port **5000**, ตั้งด้วย `PORT`) |
| Database | **PostgreSQL 16 + pgvector** — `qa_agent_db` (ข้อมูลหลัก, OCR, RAG chunks) และ Auth DB แยก (`AUTH_DB_*`, port 8124) |
| LLM | **Google Gemini** ทุก Agent รวมถึง OCR (Gemini Vision) — ค่าเริ่มต้นบังคับให้ทุก Agent ใช้ `gemini-3.1-flash-lite` รุ่นเดียวผ่าน `GEMINI_FORCE_MODEL` (ตั้ง `off` เพื่อใช้รุ่นแยกตาม Agent) |
| Browser Automation | Playwright |
| Security Tools | OWASP ZAP, Nuclei, Trivy, Gitleaks |
| อื่นๆ | MCP Server (`backend/mcp_server.py`), Chrome Extension "Spectra QA - Network & API Sniffer" (`chrome-extension/`) |

---

## 📋 ความต้องการของระบบ

1. **Python** 3.12 และ **Node.js** (สำหรับ `svelte-app/` และ Playwright)
2. **PostgreSQL 16 + pgvector** (รันเองหรือผ่าน `docker-compose.yml`)
3. **Gemini API Key** จาก [Google AI Studio](https://aistudio.google.com/app/apikey)
4. **Poppler** (แปลง PDF เป็นรูปสำหรับ OCR) — [Windows build](https://github.com/oschwartz10612/poppler-windows/releases)

---

## 🚀 การติดตั้ง

### 1. Python packages
```bat
pip install -r requirements.txt
```

### 2. Frontend packages
```bat
cd svelte-app
npm install
```

### 3. ตั้งค่า `.env`
คัดลอก `.env.example` เป็น `.env` แล้วกรอกค่า (ดูรายการทั้งหมดใน `.env.example`):
```env
# PostgreSQL หลัก + pgvector
DB_HOST=127.0.0.1
DB_PORT=5432
DB_NAME=qa_agent_db
DB_USER=qa_admin
DB_PASS=...

# Auth DB
AUTH_DB_HOST=127.0.0.1
AUTH_DB_PORT=8124
AUTH_DB_NAME=postgres
AUTH_DB_USER=postgres
AUTH_DB_PASS=...

# Gemini (รับได้ทั้ง GEMINI_API_KEY หรือ GOOGLE_API_KEY)
GOOGLE_API_KEY=...
GEMINI_FORCE_MODEL=gemini-3.1-flash-lite

# Production: ต้องเป็นค่าสุ่มยาว 32+ ตัวอักษร (ค่า *_change_me จะถูกปฏิเสธ)
SECRET_KEY=...
JWT_SECRET=...

# (Windows) พาธ Poppler ถ้าไม่ได้อยู่ใน C:\poppler
# POPPLER_PATH=C:\poppler\Library\bin
```

---

## ▶️ การใช้งานผ่านหน้าเว็บ

```bat
run.bat
```
สคริปต์จะเปิด Flask backend (port 5000) และ Svelte dev server (port 5173) แล้วเปิด **http://localhost:5173** ให้อัตโนมัติ

หรือรันแยกเอง:
```bat
python backend\app.py
npm --prefix svelte-app run dev
```

---

## 🔌 การใช้งานผ่าน MCP

`backend/mcp_server.py` ("Spectra QA Consult Server") เปิด **51 tools** ให้ AI ภายนอกอย่าง Cursor หรือ Claude เรียกใช้ เช่น
`ocr_document`, `qa_consult`, `get_project_context`, `analyze_automation_strategy`, `generate_playwright_automation_script`, `run_and_evaluate_playwright_script`, `zap_*`, `nuclei_scan_target`, `trivy_scan_dependencies_or_image`, `run_auth_matrix_test`, `generate_security_report`

`qa_consult` ผ่าน MCP ให้ AI ของ client (เช่น Claude) ตรวจเองด้วย token ของ client: `qa_consult` → `submit_qa_consult_report` → `submit_requirement_results` (เฉพาะ SRS) → `submit_exit_criteria_result` ผลจะติดป้าย UNVERIFIED ถ้าต้องการให้ใช้ Gemini ของ Spectra ให้ตั้ง `MCP_QA_CONSULT_SERVER_AI=true`

- **stdio** (Cursor / Claude Desktop): `python <path-to-project>/backend/mcp_server.py`
- **SSE** (เชื่อมผ่านเครือข่าย, port 8000): `python backend/mcp_server.py --sse` หรือตั้ง `MCP_TRANSPORT=sse`

`ocr_document` มี SSRF Protection (บล็อก Private/Local IP) และจำกัดขนาดไฟล์ 50MB ส่วนการ Active Scan ของ ZAP ต้องผ่าน Human-in-the-Loop และ `ALLOWED_DOMAINS` ก่อน

---

## 📁 โครงสร้างไฟล์

```text
OCR-Document/
├── backend/
│   ├── app.py                       # Flask API
│   ├── mcp_server.py                # MCP Server (51 tools, stdio / SSE)
│   ├── core/                        # config, auth (RBAC), job queue
│   ├── routes/                      # Blueprint ต่อโมดูล (qa_consult, board_cards, automation_agents, ...)
│   ├── orchestrator/                # Master Agent, Workflow Engine (DAG + debate)
│   ├── agent_1_ingestion.py … agent_7_flow_analyzer.py   # Agent pipeline
│   ├── agent_playwright_automation.py  # QA Test Automation engine
│   ├── qa_security_agent.py         # QA Security 3-layer engine
│   ├── platform_intelligence.py     # Release & Ops Hub
│   ├── ocr_engine.py                # OCR ด้วย Gemini Vision
│   ├── spell_checker.py             # ตรวจคำผิดไทย/อังกฤษ
│   ├── gemini_utils.py              # Gemini client + บังคับรุ่นโมเดล (cost guard)
│   └── db_ingestion.py              # PostgreSQL / pgvector connections & RAG
├── svelte-app/                      # Frontend (Svelte 5 + Vite)
├── chrome-extension/                # Network & API Sniffer
├── data/                            # thai_custom_words.txt, qa_security_rules.json
├── tests/                           # pytest / unittest
├── docker-compose.yml               # qa_agent_db, auth DB, backend, frontend, mcp_server, owasp_zap
├── requirements.txt
└── run.bat
```
