# 📍 STATE.md — สถานะระบบล่าสุด บันทึกการตัดสินใจ และประวัติการแก้ไข (Spectra QA)

> **กระดานสถานะกลางสำหรับทีม AI Agents**
> - **ก่อนเริ่มงาน:** อ่านส่วน **1. Active File Locks** และ **3. Decision Log** เพื่อไม่แก้ไฟล์ชนกับ Agent ตัวอื่น และไม่รื้อสิ่งที่ตัดสินใจจบไปแล้วกลับเป็นแบบเก่า
> - **หลังจบงาน:** อัปเดตส่วน **1. Active File Locks** (ปลดล็อก), **2. Current System Status** (หากสถานะโมดูลเปลี่ยน), และเพิ่มบรรทัดสรุปใน **4. Changelog**

---

## 1. Active File Locks (ไฟล์ที่กำลังถูกแก้ไขค้างอยู่)

*สถานะปัจจุบัน: **ไม่มีไฟล์ถูกล็อก (Working Tree สะอาด พร้อมรับงานจาก `TASKS.md`)***

| Task ID | Agent / ผู้รับผิดชอบ | ไฟล์ที่กำลังล็อก (ห้าม Agent ตัวอื่นแก้ทับ) | เวลาเริ่ม | หมายเหตุ |
|---|---|---|---|---|
| *(ว่าง)* | — | — | — | พร้อมให้จองงานใหม่จาก `TASKS.md` |

---

## 2. Current System Status (สถานะความพร้อมของระบบปัจจุบัน)

- **Git Baseline ล่าสุด:** Commit `51598ea` (ต่อจากชุดฟีเจอร์ `7e9c131` Zero-Token MCP Client QA Consult, `22c2c21` Encrypted Project Test Account Store, `87b4aba` Test Data Readiness & Probe, `206da65` Phase 5 Live Run Modal)
- **ภาพรวมความพร้อมรายส่วน:**

| โมดูล / ระบบย่อย | สถานะ | รายละเอียดตามโค้ดจริง |
|---|---|---|
| **Core OCR & 3-Layer Thai/EN Spellcheck** | 🟢 พร้อมใช้งานจริง | Hybrid Native PDF (`pypdfium2`) + Gemini Vision (`thinking_budget=0`) + พจนานุกรมราชบัณฑิตฯ/ศัพท์เฉพาะทาง |
| **Knowledge Base (`pgvector` Hybrid RAG)** | 🟢 พร้อมใช้งานจริง | Semantic Markdown Chunking + 384-dim MiniLM + Keyword/Golden Data Boost |
| **SPEC-01 Flow & Diagram (`agent_7`)** | 🟢 พร้อมใช้งานจริง | สร้าง Sitemap, Mermaid 10+ แบบ, Wireframe Mockups, เชื่อม Google Stitch MCP + Gemini HTML5 fallback |
| **SPEC-02 Document & TC Creator (`agent_6`)** | 🟢 พร้อมใช้งานจริง | สร้าง SRS, Test Case `.xlsx` แยกตามเมนู (คุมเพดานงบ USD), UAT, PDF + Surgical Refinement |
| **SPEC-03 QA Consult & Exit Gate** | 🟢 พร้อมใช้งานจริง | Multi-stage SSE Audit, Visual Page Inspector, เทียบปี พ.ศ./ค.ศ., ประเมิน Exit Criteria |
| **SPEC-04 QA Performance** | 🟡 Client Template เท่านั้น | ดึง API จาก Sniffer/Extension ได้จริง แต่สร้างสคริปต์ `k6` จาก JS Template บนเบราว์เซอร์ (ตามขอบเขต Non-goal: ไม่รัน Load Test บนเซิร์ฟเวอร์) |
| **SPEC-05 Playwright Automation (5-Phase)** | 🟢 พร้อมใช้งานจริง | สกัด Req ตาม ID → ROI → สำรวจเว็บจริง → Coverage 100% + AI Gap → สร้าง POM `.spec.ts` + `td()` Data Probe → Live Run + Self-Healing |
| **SPEC-06 QA Research** | 🟢 พร้อมใช้งานจริง | Streaming Chat 5 โหมด พร้อมดึงบริบทโปรเจกต์ |
| **SPEC-07 QA Security & DevSecOps Stack** | 🟢 พร้อมใช้งานจริง | Web/API/SAST + 3-Layer Security Agent + OWASP ZAP / Nuclei / Trivy / Gitleaks + HITL & Prod Guardrails |
| **SPEC-08 QA Board Card (Trello/GitHub)** | 🟡 ซิงก์จริง / รันเทสต์ยังตื้น | ซิงก์การ์ดสองทางจริง แต่ `agent_card_tester.py` ตอนรันเปิดหน้าเว็บครั้งเดียวเพื่อให้ AI ประเมิน DOM โดยยังไม่ได้คลิก/ล็อกอินตาม `test_steps` |
| **Master Agent & DAG Workflow Debate** | 🟡 รองรับ Sub-Agent จริง 4/8 ตัว | รันจริงสำหรับ `qa_security`, `qa_consult`, `qa_research`, `qa_doc_create` (อีก 4 ตัวใน Master Agent เป็นการดึงภาพรวมโปรเจกต์มาสรุปคำแนะนำ) |
| **MCP Server (`backend/mcp_server.py`)** | 🟡 พร้อมใช้ 38 Tools (มี 2 บั๊กย่อย) | รองรับ `stdio`/`SSE` + Zero-Token Client Audit แต่มีบั๊ก `ocr_document` ไม่ส่ง `project_id` ตอน auto-ingest และคอลัมน์ `qa_transactions` (`id` vs `transaction_id`) |
| **Release & Ops Hub (`platform_intelligence.py`)** | 🔴 มี SQL Bug ค้างอยู่ | ตาราง Traceability & Impact คิวรีคอลัมน์ `id` ที่ไม่มีจริงใน `structured_requirements` (ต้องเป็น `req_id`) และเกณฑ์ Go/No-Go ดูเฉพาะคะแนน Security |
| **Menu RBAC & Multi-Tenant Project Isolation** | 🔴 ต้องเสริมความปลอดภัย | `@menu_required` และ `@project_access_required` เพิ่งติดครบใน `routes/automation_agents.py` ส่วนอีก 12 Blueprints ยังขาดการตรวจสิทธิ์ระดับเมนู/โปรเจกต์ |

---

## 3. Decision Log (บันทึกเหตุผลการตัดสินใจ — ห้ามแก้ย้อนกลับ!)

| รหัส | การตัดสินใจทางสถาปัตยกรรม | เหตุผล (Why) | ข้อห้ามสำหรับ AI ตัวถัดไป |
|---|---|---|---|
| **ADR-01** | บังคับทุก Text LLM Call ใช้ `GEMINI_FORCE_MODEL=gemini-3.1-flash-lite` ผ่าน SDK Monkey-Patch ใน `backend/gemini_utils.py` | ควบคุมค่าใช้จ่าย API ทั้งองค์กรไม่ให้พุ่งสูงจากการเผลอเรียกโมเดล Pro หรือเปิด Thinking Tokens | ห้ามถอด `_install_sdk_model_guard` และห้ามเพิ่มโมเดลตระกูล `pro` ลงใน `DEFAULT_FALLBACK_MODELS` |
| **ADR-02** | แยกฐานข้อมูล PostgreSQL 16 ออกเป็น 2 เซิร์ฟเวอร์: `qa_agent_db` (Port 8123) และ `spectra_auth_db` (Port 8124) | แยกข้อมูลบัญชีผู้ใช้/รหัสผ่าน/API Keys/JWT Revocation ออกจากข้อมูลเอกสารและผลทดสอบของโปรเจกต์เพื่อความปลอดภัยระดับ Production | ห้ามยุบรวมตาราง Auth ลงใน `qa_agent_db` และห้ามกลับไปใช้ SQLite (`qa_database.db`) หรือชื่อเก่า `AIAgentQA` |
| **ADR-03** | ห้ามบทบาท `admin` เข้าใช้เมนู `master_agent` เด็ดขาด (`ADMIN_FORBIDDEN_MENUS`) และใช้หลัก Fail-Closed RBAC | แยกหน้าที่ผู้ดูแลข้อมูลต้นน้ำ (`admin`) ออกจากผู้ปฏิบัติการทดสอบ (`user`) อย่างชัดเจน และป้องกันกรณี `allowed_menus = []` ได้สิทธิ์เผลอเปิดเมนูทั้งหมด | ห้ามแก้ให้ `admin` เข้า `master_agent` ได้ และห้ามเปลี่ยน `[]` ให้ fallback เป็นสิทธิ์เริ่มต้น |
| **ADR-04** | ยุบรวมการสำรวจเว็บและการสร้างสคริปต์ Playwright ไว้ที่ `backend/agent_playwright_automation.py` | โค้ดเดิมใน `agent_2_web_explorer.py` และ `agent_4_test_generator.py` เก็บไฟล์คนละพาธกับ `agent_5_test_runner.py` และไม่รองรับ SSRF Guard / POM แยกเมนู / `td()` Test Data | ห้ามกลับไปเรียกใช้หรือเพิ่มฟีเจอร์ใน `agent_2` และ `agent_4` |
| **ADR-05** | เพิ่มโหมด **Zero-Token Client-Model Audit** ใน `backend/mcp_server.py` (`prepare_qa_consult` → `submit_qa_consult_report`) | ให้ผู้ใช้ที่ต่อ MCP จาก Cursor หรือ Claude Desktop ใช้โควตา LLM ของฝั่ง Client ตรวจเอกสารเองได้โดยไม่กิน Gemini Token ของเซิร์ฟเวอร์ พร้อมติดป้าย `UNVERIFIED_*` แยกแหล่งที่มาชัดเจน | ห้ามลบ 3 Tools นี้ และห้ามลบการตีตรา `evaluated_by="mcp_client"` |
| **ADR-06** | ใช้ **Hybrid PDF Extraction** ใน `backend/ocr_engine.py` (ดึง Native Text ก่อน ส่งเข้า Gemini Vision เฉพาะหน้าที่สแกนหรือสระไทยเพี้ยน) | เร็วขึ้น ~50 เท่าในเอกสาร PDF ดิจิทัล และประหยัดค่า Vision Token มหาศาลโดยไม่เสียความแม่นยำในหน้าที่มีปัญหาสระลอย/จม | ห้ามบังคับส่งทุกหน้าของ PDF เข้า Vision OCR เสมอเมื่อเปิด `prefer_native_text=True` |
| **ADR-07** | บังคับ **HITL Approval Token + Non-Prod Guardrail** สำหรับ Active Security Scan และ **Static RCE Denylist** สำหรับ Playwright Runner | ป้องกัน AI เผลอยิง Active Attack ใส่เว็บ Production ของจริง และป้องกันสคริปต์ Playwright ที่ AI สร้างหรือซ่อมแซมแอบรันคำสั่ง OS (`child_process`, `fs`, `eval`) บนเซิร์ฟเวอร์ | ห้ามปิด `ZAP_MCP_ACTIVE_REQUIRES_HITL`, `detect_production_target`, หรือ `_FORBIDDEN_CODE_PATTERNS` |
| **ADR-08** | ใช้ `svelte-app/` (Svelte 5 + Vite 8) เป็น Frontend หลักเพียงตัวเดียว | โฟลเดอร์ `frontend/` เป็นเพียงหน้าเว็บ Vanilla JS ยุคเริ่มต้นที่มีแค่ระบบ OCR หน้าเดียว ไม่มี JWT Auth และไม่มีระบบ Multi-Agent | ห้ามแก้ UI ในโฟลเดอร์ `frontend/` ทุกการพัฒนาหน้าเว็บต้องทำใน `svelte-app/` เท่านั้น |

---

## 4. Changelog (ประวัติการอัปเดตสำคัญ)

- **2026-12-15 (Multi-Agent Docs Bootstrap):**
  - สำรวจและตรวจสอบซอร์สโค้ดจริงทั้งระบบแบบ Multi-Agent Code Audit (Backend 13 Blueprints, 8 Specialist Agents, Orchestrator, Svelte 5 UI, Chrome Extension, MCP Server 38 Tools, PostgreSQL Schemas และ Test Suites)
  - จัดทำชุดเอกสารค่ากลาง 4 ไฟล์ (`PROJECT_SPEC.md`, `ARCHITECTURE.md`, `STATE.md`, `TASKS.md`) สำหรับใช้ประสานงาน AI Agents หลายตัว
- **ประวัติฟีเจอร์ล่าสุดจาก Git (`206da65` → `51598ea`):**
  - เพิ่มโหมด MCP Zero-Token Client QA Consult (`7e9c131`)
  - เพิ่มระบบบันทึกบัญชีทดสอบเข้ารหัส Fernet ต่อโปรเจกต์ (`22c2c21`)
  - เพิ่มระบบตรวจสอบความพร้อม Test Data (`td()` JSON, Data Probe, Run-only-ready) และการแสดงข้อมูลที่ใช้รันจริงใน Phase 3 (`87b4aba`, `53995a2`)
  - เพิ่มหน้าต่าง Live Run แสดงภาพหน้าจอ ขั้นตอนการรัน และจุดเกิด Error ใน Phase 5 (`206da65`)
