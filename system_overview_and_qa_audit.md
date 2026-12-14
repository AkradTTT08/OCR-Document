# 🔬 Spectra QA — สรุปสถาปัตยกรรมระบบและผลวิเคราะห์เชิงลึก (Multi-Agent Tester View)

**Spectra QA** คือแพลตฟอร์ม **AI Multi-Agent Software Testing & Document QA** แบบครบวงจร (End-to-End STLC) ที่รวมศูนย์การทำงานของ QA/Tester ตั้งแต่การสกัดเอกสาร Requirement ด้วย OCR ไทย/อังกฤษ → วิเคราะห์ Flow & Diagram → สร้างเอกสาร SRS/Test Case → ตรวจสอบคุณภาพ (QA Consult & Exit Criteria Gate) → ทดสอบอัตโนมัติด้วย Playwright & Self-Healing → สแกนความปลอดภัย (OWASP ZAP / Nuclei / Trivy / Gitleaks) → ซิงก์การ์ดงาน Trello/GitHub → ประเมินความพร้อมก่อนขึ้นระบบจริง (Go/No-Go) โดยผูกทุกกิจกรรมเข้ากับ **Project** และสิทธิ์ผู้ใช้งาน (**RBAC**)

---

## 🏗️ 1. ภาพรวมสถาปัตยกรรมระบบ (System Architecture)

```mermaid
flowchart TD
    subgraph Clients["ส่วนติดต่อผู้ใช้และเครื่องมือภายนอก"]
        UI["Svelte 5 Web App (Port 5173)\n+ 3D Orchestration Lab (Three.js)\n+ DAG Workflow Canvas (@xyflow)"]
        EXT["Chrome Extension (MV3)\nSpectra QA Network & API Sniffer"]
        MCP_CLI["External AI Clients\n(Cursor / Claude Desktop)"]
    end

    subgraph Orchestration["ชั้นประสานงาน Multi-Agent (User Role Only)"]
        MASTER["Master Agent ('Spectra Bot')\norchestrator/master_agent.py"]
        WF["DAG Workflow & Debate Engine\norchestrator/workflow_engine.py\n(Generator vs Critic Loop)"]
    end

    subgraph Agents["8 Specialist QA Agents ('ดร.' Personas)"]
        A1["SPEC-01 ดร.วิศิษฏ์\nFlow & Diagram (agent_7)"]
        A2["SPEC-02 ดร.อักษรา\nDoc & Test Case Creator (agent_6)"]
        A3["SPEC-03 ดร.ปรีชา\nQA Consult & Exit Gate"]
        A4["SPEC-04 ดร.เวคิน\nPerformance (k6 Template)"]
        A5["SPEC-05 ดร.จักรกฤษณ์\nPlaywright Automation (5-Phase)"]
        A6["SPEC-06 ดร.เมธาวี\nQA Research"]
        A7["SPEC-07 ดร.ภูผา\n3-Layer Security & DAST/SAST"]
        A8["SPEC-08 ดร.กฤตยา\nBoard Card (Trello/GitHub)"]
    end

    subgraph SharedCore["บริการพื้นฐาน, Admin & Guardrails"]
        FLASK["Flask API Factory (Port 5000 / Docker 8125)\n13 Blueprints + Global Auth Guard"]
        MCP_SRV["FastMCP Server (38 Tools)\nstdio / SSE Port 8000"]
        OCR["Hybrid PDF & Gemini Vision OCR\n+ 3-Layer Thai/EN Spell Checker"]
        GEMINI["Gemini Cost Guard (gemini_utils.py)\nForce: gemini-3.1-flash-lite + Key Rotation"]
        SEC_TOOLS["Headless Security Stack\nOWASP ZAP • Nuclei • Trivy • Gitleaks"]
    end

    subgraph DataLayer["ชั้นฐานข้อมูล (PostgreSQL 16)"]
        PG_MAIN[("qa_agent_db (Port 8123)\npgvector RAG (384-dim MiniLM)\nProjects, Docs, TCs, Scans, Logs")]
        PG_AUTH[("spectra_auth_db (Port 8124)\nUsers, sqa_* API Keys,\nRevoked JWTs, Audit Logs")]
    end

    UI --> FLASK
    EXT -->|"POST /api/extension/sync-apis"| FLASK
    MCP_CLI <-->|"stdio / SSE (mcp-proxy)"| MCP_SRV
    FLASK --> MASTER
    FLASK --> WF
    MASTER --> Agents
    WF --> Agents
    FLASK --> Agents
    FLASK --> OCR
    MCP_SRV --> Agents
    MCP_SRV --> SEC_TOOLS
    A7 --> SEC_TOOLS
    Agents --> GEMINI
    OCR --> GEMINI
    FLASK --> PG_MAIN
    FLASK --> PG_AUTH
    MCP_SRV --> PG_MAIN
```

---

## 🧑‍🔬 2. ระบบ Multi-Agent Tester ทำงานอย่างไรในโค้ดจริง?

### 2.1 คณะผู้เชี่ยวชาญ 8 AI Agents (`SPECTRUM_AGENTS`)
นิยามศูนย์กลางอยู่ที่ [qaAgentsCatalog.js](file:///d:/OCR/svelte-app/src/lib/qaAgentsCatalog.js) และฝั่ง Backend ที่ [master_agent.py](file:///d:/OCR/backend/orchestrator/master_agent.py) โดยแต่ละเมนูฝั่ง User แทนตัวเองด้วยนักวิทยาศาสตร์ `"ดร."` ที่มีคลื่นแสงประจำตัว เสียงพูด TTS ภาษาไทย และความรับผิดชอบเฉพาะทาง:

| รหัส | เมนู / บทบาท | ตัวละคร | โมดูลหลักในโค้ดจริง | สถานะการทำงานจริง (Code Reality) |
|---|---|---|---|---|
| **SPEC-01** | QA Analysis Diagram | ดร.วิศิษฏ์ | [agent_7_flow_analyzer.py](file:///d:/OCR/backend/agent_7_flow_analyzer.py) | **ทำงานจริงเต็มระบบ** — สร้าง Sitemap JSON, Mermaid 10+ ไดอะแกรม, Screen Mockup, Traceability และต่อ Google Stitch MCP (มี Gemini HTML5/Tailwind fallback) |
| **SPEC-02** | QA Document Creation | ดร.อักษรา | [agent_6_doc_creator.py](file:///d:/OCR/backend/agent_6_doc_creator.py), [testcase_generator.py](file:///d:/OCR/backend/testcase_generator.py) | **ทำงานจริงเต็มระบบ** — สร้าง SRS, Test Case (`.xlsx` แยกตามเมนู มีเพดานงบ `TESTCASE_MAX_COST_USD`), UAT, Exit Criteria, PDF และโหมด Surgical Refinement แก้เอกสารตามผลตรวจ |
| **SPEC-03** | QA Consult | ดร.ปรีชา | [qa_consult.py](file:///d:/OCR/backend/routes/qa_consult.py), [exit_criteria.py](file:///d:/OCR/backend/routes/exit_criteria.py) | **ทำงานจริงเต็มระบบ** — ตรวจเอกสารแบบ Multi-stage SSE เทียบ RAG Knowledge Base (รองรับปี พ.ศ./ค.ศ.), Visual Page Inspector และประเมิน Exit Criteria Gate |
| **SPEC-04** | QA Performance | ดร.เวคิน | [QAPerformance.svelte](file:///d:/OCR/svelte-app/src/lib/QAPerformance.svelte), [api_collections.py](file:///d:/OCR/backend/routes/api_collections.py) | **สร้าง Template ฝั่งเบราว์เซอร์เท่านั้น** — ดึง API จาก Sniffer/Extension ได้จริง แต่การสร้างสคริปต์ `k6` เป็น String Template ฝั่ง Frontend (ไม่มี Backend LLM และไม่ได้รัน Load Test จริง) |
| **SPEC-05** | QA Test Automation | ดร.จักรกฤษณ์ | [agent_playwright_automation.py](file:///d:/OCR/backend/agent_playwright_automation.py), [agent_1_ingestion.py](file:///d:/OCR/backend/agent_1_ingestion.py), [agent_3_alignment.py](file:///d:/OCR/backend/agent_3_alignment.py), [agent_5_test_runner.py](file:///d:/OCR/backend/agent_5_test_runner.py) | **ทำงานจริงเต็มระบบ (5-Phase Pipeline)** — สกัด Req ตามรหัส ID → ประเมิน ROI → สำรวจเว็บจริงด้วย Playwright (พร้อม SSRF Guard) → วัด Coverage 100% + AI Gap → สร้าง `.spec.ts` (POM) → รันจริง + Self-Healing ซ่อมโค้ด (ป้องกัน RCE ด้วย AST/Regex Denylist) |
| **SPEC-06** | QA Research | ดร.เมธาวี | [research_requirements.py](file:///d:/OCR/backend/routes/research_requirements.py), [agents.py](file:///d:/OCR/backend/orchestrator/agents.py) | **ทำงานจริงเต็มระบบ** — แชตค้นคว้ามาตรฐาน QA 5 โหมดแบบ Streaming เชื่อมบริบทโปรเจกต์ |
| **SPEC-07** | QA Security | ดร.ภูผา | [security_scanner_engine.py](file:///d:/OCR/backend/security_scanner_engine.py), [qa_security_agent.py](file:///d:/OCR/backend/qa_security_agent.py), [zap_scanner_engine.py](file:///d:/OCR/backend/zap_scanner_engine.py) | **ทำงานจริงเต็มระบบ** — สแกน Web/API/SAST + 3-Layer Security Agent (Shift-Left Spec Audit, Multi-role Auth Matrix, Headless OWASP ZAP + Nuclei/Trivy/Gitleaks) พร้อม Production Guardrail & HITL Approval |
| **SPEC-08** | QA Board Card | ดร.กฤตยา | [board_cards.py](file:///d:/OCR/backend/routes/board_cards.py), [agent_card_tester.py](file:///d:/OCR/backend/agent_card_tester.py) | **ซิงก์ Trello/GitHub จริง แต่การรันเทสต์บนเว็บยังตื้น (Shallow)** — สร้าง Test Steps จาก Sitemap ได้จริง แต่ตอนกดรัน Playwright เพียงเปิดหน้า URL ครั้งเดียวเพื่อกวาดปุ่ม/ตารางมาให้ Gemini เดาผล `PASSED`/`FAILED` โดยไม่ได้คลิกหรือล็อกอินตาม Step |

> [!NOTE]
> ไฟล์ [agent_2_web_explorer.py](file:///d:/OCR/backend/agent_2_web_explorer.py) และ [agent_4_test_generator.py](file:///d:/OCR/backend/agent_4_test_generator.py) เป็นโค้ดยุคแรกที่ไม่ได้ถูกเรียกใช้แล้ว (Orphaned) โดย Route ปัจจุบันเปลี่ยนไปใช้เอนจินหลักใน [agent_playwright_automation.py](file:///d:/OCR/backend/agent_playwright_automation.py) แทนทั้งหมด

---

### 2.2 ชั้นควบคุมและประสานงาน (Orchestration Layer)
1. **Master Agent ("Spectra Bot" + 3D Lab)** — [master_agent.py](file:///d:/OCR/backend/orchestrator/master_agent.py) และ [OrchestrationLab3D.svelte](file:///d:/OCR/svelte-app/src/lib/OrchestrationLab3D.svelte):
   - ทำงานแบบ Bounded Gemini Function-Calling Loop (สูงสุด 4 ขั้นตอน, Timeout 45 วินาที) พร้อมห่อข้อมูลภายนอกด้วย `<untrusted_data nonce="...">` ป้องกัน Prompt Injection
   - เรียกใช้ 4 Tools: `search_knowledge_base`, `get_project_overview`, `list_project_skills`, และ `dispatch_sub_agent`
   - *ข้อสังเกตเชิงโค้ด:* `dispatch_sub_agent` สั่งรัน Agent จริงสำหรับ 4 ตัว (`qa_security`, `qa_consult`, `qa_research`, `qa_doc_create`) ส่วนอีก 4 ตัว (`qa_diagram`, `qa_performance`, `qa_automation`, `qa_board`) จะดึงข้อมูลภาพรวมโปรเจกต์และ KB มาให้ Master Agent สรุปคำแนะนำแทน
2. **DAG Workflow Builder & Multi-Agent Debate** — [workflow_engine.py](file:///d:/OCR/backend/orchestrator/workflow_engine.py) และ [WorkflowBuilder.svelte](file:///d:/OCR/svelte-app/src/lib/WorkflowBuilder.svelte):
   - ต่อกราฟ `Input → Agent → DebateLoop → Output` (ตรวจ Cycle ด้วย Kahn's Topological Sort จำกัด 30 โหนด / 100 เส้นเชื่อม)
   - **Debate Mode** ให้ **Generator Agent** สร้างผลลัพธ์และให้ **Critic Agent** วิจารณ์โต้ตอบกันสูงสุด 5 รอบ จนกว่า Critic จะตอบขึ้นต้นด้วย `PASS` (`^PASS\b`)
3. **การแยกสิทธิ์ Admin vs User อย่างเด็ดขาด** — [auth.py](file:///d:/OCR/backend/core/auth.py) และ [authStore.js](file:///d:/OCR/svelte-app/src/lib/authStore.js):
   - **Admin** ดูแลต้นน้ำ: Thai/EN OCR & Spell Check ([ocr_engine.py](file:///d:/OCR/backend/ocr_engine.py) + [spell_checker.py](file:///d:/OCR/backend/spell_checker.py)), Projects, Knowledge Base (`pgvector` 384-dim), Skills, Members/RBAC, Exit Criteria, API Collection, API Usage และ **ถูกบล็อกไม่ให้ใช้ Master Agent ทั้งฝั่ง UI และ Backend (`ADMIN_FORBIDDEN_MENUS`)**
   - **User** ใช้งาน 8 Specialist Agents + Master Agent + Workflow Builder
   - **Release & Ops Hub** ([platform_intelligence.py](file:///d:/OCR/backend/platform_intelligence.py)) เปิดให้ทุกบัญชีที่มีสิทธิ์อย่างน้อย 1 เมนู

### 2.3 ระบบนิเวศเสริม (MCP Server, Chrome Extension & Cost Guard)
- **MCP Server (38 Tools จริงในโค้ด)** — [mcp_server.py](file:///d:/OCR/backend/mcp_server.py) และ [mcp-proxy.js](file:///d:/OCR/mcp-proxy/mcp-proxy.js): เปิด 38 `@mcp.tool()` (เอกสาร README ระบุไว้ 35) รองรับทั้ง `stdio` และ `SSE` (Port 8000) มีโหมด **Zero-Token Client Audit** (`prepare_qa_consult` → ให้ LLM ฝั่ง Cursor/Claude ตรวจเอง → `submit_qa_consult_report`) และบังคับ **Human-in-the-Loop (HITL) Approval Token** ก่อนยิง OWASP ZAP Active Scan หรือ Nuclei CVE Full Scan
- **Chrome Extension (Manifest V3)** — [background.js](file:///d:/OCR/chrome-extension/background.js): ดักจับ URL/Method/Status ราย Tab แล้วซิงก์เข้า `/api/extension/sync-apis` (หมายเหตุ: เนื่องจากข้อจำกัด `chrome.webRequest` บน MV3 ส่วน Request Payload และ Response Body ใน Extension จึงเป็นการจำลอง Sample JSON ไม่ใช่ Body จริงจากเครือข่าย)
- **Gemini Global Cost Guard** — [gemini_utils.py](file:///d:/OCR/backend/gemini_utils.py): Monkey-patch SDK `google.genai` ตอนเริ่มต้นระบบเพื่อบังคับทุก Text Call ให้ใช้โมเดลประหยัด `GEMINI_FORCE_MODEL` (`gemini-3.1-flash-lite`) พร้อมระบบสลับ API Key อัตโนมัติ (`generate_content_with_rotation`) และปิด `thinking_budget=0` ในงาน OCR

---

## 🐛 3. ผลการตรวจพบสำคัญในมุมมอง Multiple-Agent Tester (Code Audit Findings)

จากการให้ทีม Subagents ไล่ตรวจโค้ดเทียบกับเอกสารและ Schema จริง พบประเด็นสำคัญที่ควรทราบหากต้องทดสอบหรือพัฒนาต่อดังนี้:

> [!WARNING]
> **ช่องโหว่การบังคับใช้สิทธิ์ RBAC และ Project Isolation (Cross-Project IDOR) ใน 12 จาก 13 Blueprints**
> Decorator `@menu_required` และ `@project_access_required` ถูกใช้งานจริงเฉพาะใน [automation_agents.py](file:///d:/OCR/backend/routes/automation_agents.py) เท่านั้น ส่วนอีก 12 Blueprints อาศัยเพียง `enforce_global_api_auth()` (ขอแค่ล็อกอินผ่านก็เรียกข้าม `project_id` หรือข้ามเมนูได้) นอกจากนี้ `GET /api/projects` และ `/api/extension/*` เปิดให้เรียกโดยไม่ต้องใช้ Token และ `GET /api/admin/usage` กับ `GET /api/admin/credit` ใน [research_requirements.py](file:///d:/OCR/backend/routes/research_requirements.py#L24-L55) ตรวจสิทธิ์ `admin` เฉพาะตอน `POST` แต่ไม่ตรวจตอน `GET`

### รายการ Bug และข้อจำกัดที่ยืนยันจากซอร์สโค้ด

1. **SQL Bug ทำหน้า Traceability Matrix & Change Impact คืนค่าว่างเสมอ**
   - ใน [platform_intelligence.py](file:///d:/OCR/backend/platform_intelligence.py#L256) คำสั่ง `SELECT id, title, description FROM structured_requirements ...` อ้างอิงคอลัมน์ `id` ที่ไม่มีอยู่จริง (ตาราง `structured_requirements` ใน [agent_1_ingestion.py](file:///d:/OCR/backend/agent_1_ingestion.py#L22-L37) ใช้ Primary Key ชื่อ `req_id`) และถูกครอบด้วย `except Exception: pass` ทำให้ API คืนค่า `total_requirements: 0` ตลอดเวลา
2. **ความไม่ตรงกันของคอลัมน์ Primary Key ใน `qa_transactions` (`transaction_id` vs `id`)**
   - `init_qa_transactions()` ใน [db_ingestion.py](file:///d:/OCR/backend/db_ingestion.py#L1539) สร้างตารางด้วย PK ชื่อ `transaction_id` แต่ `save_qa_transaction()`, `delete_qa_transaction()` และ `_fetch_qa_transactions()` ใน [mcp_server.py](file:///d:/OCR/backend/mcp_server.py#L894-L901) คิวรีหาคอลัมน์ `id` ซึ่งจะพังทันทีหากรันบนฐานข้อมูลที่เพิ่งสร้างใหม่จาก `init_qa_transactions()`
3. **`ocr_document` ผ่าน MCP บันทึกเข้า Knowledge Base ไม่สำเร็จ**
   - ใน [mcp_server.py](file:///d:/OCR/backend/mcp_server.py#L205) เรียก `ingest_markdown_document(filename, extracted_text.strip())` โดยไม่ส่ง `project_id` ในขณะที่ [db_ingestion.py](file:///d:/OCR/backend/db_ingestion.py#L562-L563) บังคับ `project_id` เป็น UUID เสมอ จึงเกิด `ValueError` และข้ามการบันทึกทุกครั้ง
4. **CI/CD Webhook Endpoint เป็น Hardcoded Stub 100%**
   - `POST /api/webhooks/ci-cd` ใน [api_collections.py](file:///d:/OCR/backend/routes/api_collections.py#L644-L679) คืนค่า `"PASSED"` ตายตัวเสมอโดยไม่ได้รันสแกนจริง (หากต้องการ Gate จริงใน CI ต้องใช้ `POST /api/qa/security/ci/gate` ใน [research_requirements.py](file:///d:/OCR/backend/routes/research_requirements.py#L874) แทน)
5. **เกณฑ์ตัดสิน Go / No-Go ดูเฉพาะคะแนน Security**
   - `compute_release_readiness()` ใน [platform_intelligence.py](file:///d:/OCR/backend/platform_intelligence.py#L105-L129) คำนวณ `GO / CONDITIONAL_GO / NO_GO` จากผล `qa_security_scans` เพียงอย่างเดียว แม้โปรเจกต์จะมี Requirement = 0 หรือ Playwright Test ตกทั้งหมดก็ยังได้ `GO` ได้หากคะแนน Security ผ่าน
6. **ชุดทดสอบอัตโนมัติของระบบเอง (`tests/`)**
   - มีชุดทดสอบ Python `pytest` / `unittest` จำนวน **16 ไฟล์** ใน `d:\OCR\tests\` (เช่น [test_master_agent_core.py](file:///d:/OCR/tests/test_master_agent_core.py), [test_master_agent_routes_rbac.py](file:///d:/OCR/tests/test_master_agent_routes_rbac.py), [test_phase5_run_scoring.py](file:///d:/OCR/tests/test_phase5_run_scoring.py)) และ Smoke/Security Ground-Truth ใน [test_spectra_smoke.py](file:///d:/OCR/backend/test_spectra_smoke.py) กับ [test_qa_security_ground_truth.py](file:///d:/OCR/backend/test_qa_security_ground_truth.py) แต่ยังไม่มีชุดทดสอบฝั่ง Frontend (`svelte-app/`)
