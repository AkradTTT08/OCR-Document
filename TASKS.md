# ✅ TASKS.md — รายการงานย่อยสำหรับทีม AI Agents (Spectra QA)

> **กติกาการทำงานร่วมกันของ AI หลายตัว (Multi-Agent Protocol)**
> 1. **สถานะงาน:**
>    - `[ ]` = รอทำ (พร้อมให้หยิบไปทำ)
>    - `[/]` = กำลังทำ (ต้องระบุชื่อ Agent เช่น `(@agent-backend)` และลงทะเบียนไฟล์ที่ล็อกไว้ใน `STATE.md`)
>    - `[x]` = เสร็จแล้ว (ต้องรันชุดทดสอบผ่านก่อนทำเครื่องหมาย)
> 2. **การแบ่งงานแบบขนาน (Parallel Safety):** งานถูกจัดกลุ่มเป็น **Track A, B, C, D** โดยระบุ **ขอบเขตไฟล์ (Target Files)** ชัดเจน เพื่อไม่ให้ AI หลายตัวแก้ไฟล์ทับกัน
> 3. **ก่อนเริ่มและหลังจบ:** อ่านข้อห้ามใน `PROJECT_SPEC.md` + `ARCHITECTURE.md` ทุกครั้ง และอัปเดต `STATE.md` เมื่อทำเสร็จ

---

## Milestone 0: โครงสร้างหลักที่พัฒนาเสร็จแล้ว (Completed Baseline)

- [x] **M0-1:** ระบบ Hybrid Thai/EN PDF OCR & 3-Layer Spell Checker (`backend/ocr_engine.py`, `backend/spell_checker.py`)
- [x] **M0-2:** ระบบฐานข้อมูลคู่ PostgreSQL 16 + `pgvector` Hybrid RAG 384 มิติ (`backend/db_ingestion.py`, `docker-compose.yml`)
- [x] **M0-3:** คณะผู้เชี่ยวชาญ 8 Specialist QA Agents (`SPEC-01` ถึง `SPEC-08`) และแคตตาล็อกตัวละคร `"ดร."` (`svelte-app/src/lib/qaAgentsCatalog.js`)
- [x] **M0-4:** ระบบ 5-Phase Playwright Test Automation, Encrypted Test Account Store, Test Data Probe (`td()`), Live Run Modal และ Self-Healing (`backend/agent_playwright_automation.py`, `backend/agent_5_test_runner.py`)
- [x] **M0-5:** ระบบ Master Agent + ห้องแล็บ 3 มิติ + เสียงพูด TTS ภาษาไทย และ DAG Workflow Builder พร้อมโหมด Debate (`backend/orchestrator/`, `svelte-app/src/lib/MasterAgentUI.svelte`, `WorkflowBuilder.svelte`)
- [x] **M0-6:** ระบบ 3-Layer QA Security Agent, OWASP ZAP Headless DAST, Nuclei/Trivy/Gitleaks และ HITL/Production Guardrails (`backend/qa_security_agent.py`, `backend/zap_scanner_engine.py`)
- [x] **M0-7:** ระบบ FastMCP Server 38 Tools (ทั้งโหมด Server-Model และ Zero-Token Client Audit) และ Chrome Extension MV3 API Sniffer (`backend/mcp_server.py`, `chrome-extension/`)
- [x] **M0-8:** จัดทำชุดเอกสารค่ากลาง 4 ไฟล์ (`PROJECT_SPEC.md`, `ARCHITECTURE.md`, `STATE.md`, `TASKS.md`) สำหรับประสานงาน Multi-Agent

---

## Track A: แก้ไข Bug วิกฤตระดับฐานข้อมูลและ Logic (P0 — Critical Bugfixes)

- [ ] **A-1: แก้ SQL Bug ในหน้า Traceability Matrix และ Change Impact Analysis**
  - **Target Files:** `backend/platform_intelligence.py`, `tests/test_platform_intelligence.py` *(ไฟล์เทสต์ใหม่)*
  - **รายละเอียด:** แก้คิวรีใน `build_traceability_matrix()` (บรรทัด ~256) จาก `SELECT id, title, description FROM structured_requirements` เป็นคอลัมน์จริง `req_id` / `req_code` พร้อมเปลี่ยน `except Exception: pass` ให้บันทึก `logger.warning` และเขียน Unit Test ยืนยันว่าดึง Requirement ออกมาสร้าง Matrix และคำนวณ Impact ได้จริง
- [ ] **A-2: แก้ปัญหาชื่อคอลัมน์ Primary Key ของตาราง `qa_transactions` ไม่ตรงกัน (`transaction_id` vs `id`)**
  - **Target Files:** `backend/db_ingestion.py`, `backend/mcp_server.py`
  - **รายละเอียด:** ตรวจสอบ Schema ตาราง `qa_transactions` ใน `init_qa_transactions()` (`transaction_id`) เทียบกับ `save_qa_transaction()`, `delete_qa_transaction()` และ `_fetch_qa_transactions()` ใน `mcp_server.py` ที่อ้างอิง `id` ให้รองรับได้อย่างปลอดภัยทั้งฐานข้อมูลเก่าและฐานข้อมูลที่เพิ่ง инициалиize ใหม่ (ห้าม `DROP` คอลัมน์ที่มีข้อมูลเดิม)
- [ ] **A-3: แก้ `ocr_document` ใน MCP Server ให้รองรับ `project_id` ตอนบันทึกเข้า Knowledge Base**
  - **Target Files:** `backend/mcp_server.py`, `tests/`
  - **รายละเอียด:** เพิ่มพารามิเตอร์ `project_id: Optional[str] = None` ใน MCP tool `ocr_document` — หากผู้เรียกส่ง `project_id` (UUID ที่ถูกต้อง) มาด้วย จึงเรียก `ingest_markdown_document(..., project_id=project_id)` และหากไม่ได้ส่งมา ให้คืนผล OCR อย่างเดียวโดยไม่เกิด `ValueError` เงียบๆ

---

## Track B: เสริมความแข็งแกร่ง RBAC & Multi-Tenant Project Isolation (P0/P1 — Security Hardening)

- [ ] **B-1: ปิดช่องโหว่ข้อมูลรั่วไหลใน Admin & Debug Endpoints**
  - **Target Files:** `backend/routes/research_requirements.py`, `backend/routes/ocr_dictionary.py`
  - **รายละเอียด:** บังคับสิทธิ์ `role == 'admin'` (หรือ `@menu_required('api_usage')`) สำหรับ `GET /api/admin/usage*` และ `GET /api/admin/credit` (ปัจจุบันตรวจเฉพาะ `POST`) และจำกัดสิทธิ์หรือปิด `GET /api/debug_env` ไม่ให้ผู้ใช้ทั่วไปเรียกดูค่าคอนฟิกได้
- [ ] **B-2: บังคับใช้ `@menu_required` และ `@project_access_required` ในกลุ่ม Blueprints ฝั่งข้อมูลโปรเจกต์ (ชุดที่ 1)**
  - **Target Files:** `backend/routes/projects.py`, `backend/routes/knowledge_base.py`, `backend/routes/skills.py`, `backend/routes/exit_criteria.py`
  - **รายละเอียด:** ตรวจสอบให้ `GET /api/projects` คืนเฉพาะโปรเจกต์ที่ผู้ใช้มีสิทธิ์ใน `allowed_projects` (ระวังกรณี Chrome Extension เรียกใช้งาน ให้รองรับ `sqa_*` Personal API Token อย่างถูกต้อง) และป้องกัน Cross-Project IDOR ใน KB, Skills และ Exit Criteria
- [ ] **B-3: บังคับใช้ `@menu_required` และ `@project_access_required` ในกลุ่ม Blueprints ฝั่ง QA Agents (ชุดที่ 2)**
  - **Target Files:** `backend/routes/qa_consult.py`, `backend/routes/doc_creator_flow.py`, `backend/routes/board_cards.py`, `backend/routes/platform_intelligence.py`, `backend/routes/research_requirements.py` (`/api/qa/security/*`, `/api/research/*`)
  - **รายละเอียด:** ติดตั้งการตรวจสิทธิ์เมนูและ `check_project_access(project_id)` ทุกจุดที่รับ `project_id` จาก Query, Path หรือ JSON Body เพื่อป้องกันผู้ใช้เข้าถึงโปรเจกต์ที่ไม่ได้รับอนุญาต
- [ ] **B-4: เพิ่มการยืนยันตัวตนด้วย API Token (`sqa_*`) ให้กับ Chrome Extension Sync Endpoints**
  - **Target Files:** `backend/routes/api_collections.py`, `backend/core/auth.py`, `chrome-extension/popup.html`, `chrome-extension/popup.js`, `chrome-extension/background.js`
  - **รายละเอียด:** เพิ่มช่องกรอก Personal API Token (`sqa_*` scope `extension`) ใน Popup ของ Chrome Extension และบังคับตรวจ Token บน `/api/extension/*` (เช่น `sync-apis` และ `traffic/clear`) แทนการเปิด Public โดยไม่มี Auth
- [ ] **B-5: ปรับปรุง `_verify_jwt_revocation_in_db` ให้รองรับโหมด Fail-Closed อย่างปลอดภัย**
  - **Target Files:** `backend/core/auth.py`
  - **รายละเอียด:** บันทึก Warning/Alert ชัดเจนและตั้งค่าเริ่มต้นในโหมด Production ให้ปฏิเสธ Token หากตรวจสอบตาราง `revoked_jwt_tokens` ใน Auth DB ไม่ได้

---

## Track C: ยกระดับความลึกของ AI Agents และความสมบูรณ์ของฟีเจอร์ (P1/P2 — Agent Capabilities)

- [ ] **C-1: อัปเกรด `agent_card_tester.py` (SPEC-08) ให้รันขั้นตอนทดสอบบนเว็บจริง**
  - **Target Files:** `backend/agent_card_tester.py`, `tests/`
  - **รายละเอียด:** ปรับปรุง `execute_customized_test_run()` ให้ดึงบัญชีทดสอบจาก `test_account_store.py` ตาม `user_role` และสั่ง Playwright ดำเนินตาม `test_steps` (คลิก/กรอกข้อมูล/ตรวจผลลัพธ์) พร้อมใช้ SSRF Guard มาตรฐานเดียวกับ `agent_playwright_automation.py` แทนการเปิดหน้าแรกครั้งเดียวแล้วให้ LLM เดาผล
- [ ] **C-2: ปรับปรุงเกณฑ์ตัดสิน Go / Conditional Go / No-Go ใน Release & Ops Hub ให้ครบทุกมิติ**
  - **Target Files:** `backend/platform_intelligence.py`, `svelte-app/src/lib/ReleaseReadinessHub.svelte`
  - **รายละเอียด:** ปรับ `compute_release_readiness()` ให้นำผล Document Exit Criteria, อัตราความครอบคลุม Requirement-to-TC Coverage และผลการรัน Playwright ล่าสุด มาคำนวณร่วมกับคะแนน Security Scan (ไม่ให้โปรเจกต์ที่ไม่มี Requirement หรือเทสต์ตกทั้งหมดได้สถานะ `GO`)
- [ ] **C-3: เปลี่ยน `/api/webhooks/ci-cd` จาก Hardcoded Stub ให้ประเมินสถานะโปรเจกต์จริง**
  - **Target Files:** `backend/routes/api_collections.py`
  - **รายละเอียด:** เชื่อม `POST /api/webhooks/ci-cd` เข้ากับการตรวจ API Token (`sqa_*`) และเรียกผลประเมินจริงจาก `compute_release_readiness(project_id)` / ผลสแกนล่าสุด แทนการคืนค่า `"PASSED"` ตายตัว
- [ ] **C-4: เพิ่ม Multi-Key Rotation ให้กับ `call_gemini()` ใน `gemini_utils.py`**
  - **Target Files:** `backend/gemini_utils.py`
  - **รายละเอียด:** ปรับ `call_gemini()` (ที่ Agents 1–7 เรียกใช้) ให้หมุนเวียน API Keys ผ่านกลไกเดียวกับ `generate_content_with_rotation()` แทนการใช้แค่ Key ตัวแรกตัวเดียว
- [ ] **C-5: จัดระเบียบไฟล์ Agent ยุคเก่าที่ไม่ได้ใช้งานแล้ว (Orphaned Files Cleanup)**
  - **Target Files:** `backend/agent_2_web_explorer.py`, `backend/agent_4_test_generator.py`
  - **รายละเอียด:** ตรวจสอบจุด `import` ทั้งโปรเจกต์ซ้ำอีกครั้ง หากไม่มีโมดูลหรือเทสต์ใดเรียกใช้แล้ว ให้ใส่คำเตือน Deprecation ชัดเจนหรือย้ายเข้าโฟลเดอร์ archive เพื่อไม่ให้ AI สับสน

---

## Track D: ชุดทดสอบอัตโนมัติและปรับปรุงเอกสารให้ตรงโค้ดจริง (P1/P2 — QA & Docs Sync)

- [ ] **D-1: รันและตรวจสอบสุขภาพชุดทดสอบเดิมทั้งหมด (Baseline Test Verification)**
  - **Target Files:** `tests/*.py`, `backend/test_spectra_smoke.py`, `backend/test_qa_security_ground_truth.py`
  - **รายละเอียด:** รัน `pytest tests/` และสคริปต์ Smoke/Security Test ทั้งหมด บันทึกผลการรัน และแก้ไข Test ที่ล้มเหลว (ถ้ามี)
- [ ] **D-2: เพิ่มชุดทดสอบ RBAC & Cross-Project IDOR ครอบคลุมทั้ง 13 Blueprints**
  - **Target Files:** `tests/test_all_blueprints_rbac.py` *(ไฟล์เทสต์ใหม่)*
  - **รายละเอียด:** ขยายแนวทางจาก `tests/test_master_agent_routes_rbac.py` เพื่อทดสอบว่าผู้ใช้ที่ไม่มีสิทธิ์ในเมนูหรือไม่ได้อยู่ใน `allowed_projects` จะได้รับ HTTP `403` ในทุก Blueprint
- [ ] **D-3: เพิ่มชุดทดสอบฝั่ง Frontend (`svelte-app/`)**
  - **Target Files:** `svelte-app/package.json`, `svelte-app/src/lib/__tests__/` *(โฟลเดอร์ใหม่)*
  - **รายละเอียด:** ตั้งค่า Vitest ใน `svelte-app/` เพื่อทดสอบ Logic สำคัญฝั่ง Client เช่น `authStore.js` (RBAC fail-closed, Admin `master_agent` block, Fetch interceptor), `qaAgentsCatalog.js` และ `qaBoardUtils.js`
- [ ] **D-4: ปรับปรุงเอกสารเดิมให้ตรงกับซอร์สโค้ดปัจจุบัน**
  - **Target Files:** `README.md`, `PRODUCT.md`, `database_documentation.md`, `MCP_Integration_Guide.md`
  - **รายละเอียด:** อัปเดตจำนวน MCP Tools จาก `35` เป็น `38`, แก้ตาราง Markdown ที่เพี้ยนใน `database_documentation.md` พร้อมเพิ่มคำอธิบายฐานข้อมูล `spectra_auth_db`, และลบการอ้างอิงคอนเทนเนอร์เก่า `qa_agent_mcp` ใน `MCP_Integration_Guide.md`
