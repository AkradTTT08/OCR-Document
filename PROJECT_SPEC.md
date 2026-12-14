# 📘 PROJECT_SPEC.md — นิยามและขอบเขตงาน (Spectra QA)

> **เอกสารค่ากลางสำหรับทีม AI Agents และนักพัฒนา**
> AI Agent ทุกตัวต้องอ่านไฟล์นี้ก่อนเริ่มวางแผนหรือแก้ไขโค้ด เพื่อทำความเข้าใจเป้าหมาย ขอบเขตฟีเจอร์จริง และ **สิ่งที่ห้ามทำ (Non-goals)**

---

## 1. เป้าหมายของโปรเจกต์ (Project Goal & Vision)

**Spectra QA** คือแพลตฟอร์ม **AI Multi-Agent Software Testing & Bilingual (Thai/English) Document QA** แบบรวมศูนย์บนเว็บ (Project-Scoped Workspace) ที่ออกแบบมาเพื่อเชื่อมทุกขั้นตอนของกระบวนการทดสอบซอฟต์แวร์ (End-to-End STLC) เข้าด้วยกันในที่เดียว:

1. **แปลงเอกสารเป็นข้อมูลโครงสร้างที่ตรวจสอบได้:** สกัดข้อความจากไฟล์ PDF/รูปภาพด้วย Hybrid PDF + Gemini Vision OCR พร้อมตรวจคำผิดภาษาไทย/อังกฤษ 3 ชั้น (พจนานุกรมราชบัณฑิตยสภา + พจนานุกรมเฉพาะทาง + AI บริบท) และนำเข้าสู่ฐานข้อมูลเวกเตอร์ (`pgvector` RAG)
2. **ขับเคลื่อนงาน QA ด้วยทีมผู้เชี่ยวชาญ AI 8 บทบาท (`SPECTRUM_AGENTS`):** ให้วิศวกร QA ทำงานร่วมกับ AI Agent เฉพาะทางตั้งแต่การวาด Flow Diagram, สร้างเอกสาร SRS/Test Case/UAT, ตรวจคุณภาพเอกสารเทียบเกณฑ์ Exit Criteria, วางแผนและรัน Playwright Test Automation พร้อม Self-Healing, สแกนความปลอดภัย (DAST/SAST/Auth Matrix), ค้นคว้ามาตรฐาน QA ไปจนถึงบริหารการ์ดงานบน Trello/GitHub
3. **ประสานงานอัตโนมัติและเชื่อมต่อเครื่องมือภายนอก:** มี `Master Agent` ("Spectra Bot" พร้อมห้องแล็บ 3 มิติ), `DAG Workflow Builder` (พร้อมโหมดโต้วาที Generator vs Critic), `Release & Ops Hub` สำหรับตัดสินใจ Go/No-Go, Chrome Extension สำหรับดักจับ API และ `MCP Server` ให้ AI ภายนอก (เช่น Cursor, Claude Desktop) เรียกใช้เครื่องมือ QA ได้โดยตรง

---

## 2. กลุ่มผู้ใช้งานและขอบเขตสิทธิ์ (Target Users & Roles)

ระบบแบ่งบทบาทผู้ใช้และจำกัดการมองเห็นตาม **เมนู (`allowed_menus`)** และ **โปรเจกต์ (`allowed_projects`)** แบบ **Fail-Closed** (หากไม่มีสิทธิ์หรือค่าว่าง จะไม่อนุญาตให้เข้าถึง):

| บทบาท (Role) | ผู้ใช้งานหลัก | ขอบเขตเมนูและหน้าที่ในระบบ |
|---|---|---|
| **`user`** | QA Engineer, Software Tester, Automation/Security Tester | ใช้งานเมนูสายปฏิบัติการ QA: **8 Specialist Agents** (`SPEC-01` ถึง `SPEC-08`), **Master Agent** (`master_agent`), **AI Workflow Builder** (`workflow_builder`), และ **Release & Ops Hub** (`release_hub`) เฉพาะในโปรเจกต์ที่ได้รับมอบหมาย |
| **`admin`** | QA Lead, Platform Admin, Document Controller | จัดการข้อมูลต้นน้ำและโครงสร้างพื้นฐาน: **Thai/EN OCR & Spell Check** (`ocr`), **Project Management**, **Knowledge Base (RAG)**, **AI Skills**, **Members & RBAC**, **Exit Criteria**, **API Collection**, **API Usage & Billing** และ **Release & Ops Hub** *(หมายเหตุ: บัญชี `admin` ถูกห้ามเข้าใช้งาน `master_agent` อย่างเด็ดขาดทั้งฝั่ง UI และ Backend)* |
| **`External AI / Browser`** | นักพัฒนาที่ใช้ IDE AI (Cursor / Claude) หรือ Chrome Browser | เรียกใช้ความสามารถของระบบผ่าน **Spectra QA Consult MCP Server** (`stdio` หรือ `SSE` Port 8000, Personal API Token `sqa_*`) และส่งรายการ API จากเบราว์เซอร์ผ่าน **Chrome Extension (MV3)** |

---

## 3. ฟีเจอร์หลักของระบบ (Core Features)

### 3.1 คณะผู้เชี่ยวชาญ 8 Specialist QA Agents (ฝั่ง `user`)
1. **`SPEC-01` QA Analysis Diagram (ดร.วิศิษฏ์):** วิเคราะห์เอกสารในโปรเจกต์เพื่อสร้าง Sitemap JSON, แผนภาพ Mermaid (Flow, Sequence, Architecture ฯลฯ), โครงร่างหน้าจอ Wireframe/Mockup, Traceability และเชื่อมต่อ Google Stitch MCP / Figma
2. **`SPEC-02` QA Document Creation (ดร.อักษรา):** สร้างและปรับปรุงเอกสาร SRS, Test Case (`.xlsx` จัดรูปแบบอัตโนมัติแยกตามเมนู พร้อมคุมเพดานงบประมาณ USD), UAT, Exit Criteria และส่งออกเป็น PDF/Excel รวมถึงโหมด Surgical Refinement แก้ไขเฉพาะจุดตามผลตรวจ QA Consult
3. **`SPEC-03` QA Consult (ดร.ปรีชา):** ตรวจสอบเอกสารแบบ Multi-stage SSE เทียบกับ Knowledge Base ของโปรเจกต์ (รองรับการคำนวณปี พ.ศ./ค.ศ.), แสดงจุดบกพร่องรายหน้า (Visual Page Inspector) และประเมินผลผ่านเกณฑ์ Exit Criteria Gate
4. **`SPEC-04` QA Performance (ดร.เวคิน):** รวบรวม API Endpoints จาก API Collection / Web Sniffer / Chrome Extension แล้วสร้างสคริปต์ **k6 Load Test** จากเทมเพลตฝั่งเบราว์เซอร์ให้ผู้ใช้ดาวน์โหลดไปรันในเครื่องของตนเอง
5. **`SPEC-05` QA Test Automation (ดร.จักรกฤษณ์):** ระบบอัตโนมัติ 5 ขั้นตอน — (1) สกัด Structured Requirements ตามรหัส ID → (1.5) วิเคราะห์ความคุ้มค่า ROI → (2) สำรวจหน้าเว็บจริงและเก็บ Locator ด้วย Playwright → (3) วัด % Coverage เทียบ Test Case แบบแม่นยำ 100% พร้อมวิเคราะห์ช่องโหว่ด้วย AI → (4) สร้างสคริปต์ Playwright TypeScript แบบ Page Object Model (POM) พร้อมจัดการ Test Data (`td()`) และบัญชีทดสอบเข้ารหัส → (5) รันจริงแบบ Live View, ซ่อมโค้ดอัตโนมัติ (Self-Healing) และส่งออก Portable ZIP Bundle
6. **`SPEC-06` QA Research (ดร.เมธาวี):** ระบบแชตค้นคว้ามาตรฐานสากลด้าน QA, กลยุทธ์การทดสอบ และเปรียบเทียบเครื่องมือแบบ Streaming พร้อมดึงบริบทของโปรเจกต์มาประกอบ
7. **`SPEC-07` QA Security (ดร.ภูผา):** สแกนความปลอดภัยทั้ง Web URL, API Collection, Source Code (SAST) และ 3-Layer Security Agent (Shift-Left Spec Audit, Multi-role Auth Matrix, OWASP ZAP Headless DAST + Nuclei / Trivy / Gitleaks) พร้อมออกรายงาน Excel, HTML, SARIF, ใบรับรอง PDF และ CI Gate
8. **`SPEC-08` QA Board Card (ดร.กฤตยา):** ซิงก์การ์ดงานแบบสองทางกับ **Trello** และ **GitHub Issues**, จัดการบอร์ด Kanban, จับคู่การ์ดเข้ากับ Test Case และบันทึกผลการทดสอบกลับไปยังการ์ด

### 3.2 ชั้นประสานงานและศูนย์ควบคุม (Orchestration & Intelligence)
- **Master Agent ("Spectra Bot" & 3D Orchestration Lab):** แชตสั่งงานกลางพร้อมฉากห้องแล็บ 3 มิติ (Three.js) และเสียงพูดภาษาไทย (TTS) สามารถค้น Knowledge Base, ดูภาพรวมโปรเจกต์ และจ่ายงานต่อไปยัง Sub-Agent
- **AI Workflow Builder:** กระดานต่อโหนดแบบ DAG (`Input → Agent → DebateLoop → Output`) รองรับโหมด **Debate** ให้ Generator Agent และ Critic Agent ถกเถียงปรับปรุงงานหลายรอบจนกว่าจะผ่านเกณฑ์
- **Release & Ops Hub:** แดชบอร์ดประเมินความพร้อมก่อนปล่อยระบบ (Go / Conditional Go / No-Go), ตาราง Traceability & Impact Analysis, ส่ง Issue ไปยัง GitHub / Jira / Slack / MS Teams (พร้อมโหมด Dry-Run Preview) และติดตามค่าใช้จ่าย AI / คิวงานเบื้องหลัง

### 3.3 ระบบจัดการต้นน้ำและการเชื่อมต่อ (Admin, OCR & Integrations)
- **Hybrid Thai/EN OCR & 3-Layer Spell Check:** สกัดข้อความจาก PDF แบบ Native Text ความเร็วสูง และส่งเฉพาะหน้าที่เป็นภาพสแกนหรือสระภาษาไทยเพี้ยนเข้า Gemini Vision จากนั้นตรวจคำผิดภาษาไทย/อังกฤษแบบชี้ตำแหน่งแม่นยำ
- **Knowledge Base (`pgvector` Hybrid RAG):** หั่นเอกสารตามโครงสร้างหัวข้อ Markdown สร้างเวกเตอร์ 384 มิติ ผสานคะแนน Cosine Similarity + Keyword Boost + Golden Data Boost + Feedback Memory
- **MCP Server (38 Tools):** เปิดเครื่องมือผ่าน `backend/mcp_server.py` ทั้งโหมดใช้โมเดลฝั่งเซิร์ฟเวอร์และโหมด **Zero-Token Client Audit** (ให้ LLM ฝั่งผู้เรียกตรวจเองโดยไม่เสียโควตา Gemini ของเซิร์ฟเวอร์)
- **Chrome Extension (MV3):** ดักจับรายการเรียก API รายแท็บจากเบราว์เซอร์และซิงก์เข้าคลัง API Collection ของโปรเจกต์แบบเรียลไทม์

---

## 4. Non-Goals (สิ่งที่จะไม่ทำเด็ดขาด — กฎป้องกัน Scope Creep สำหรับ AI)

เพื่อไม่ให้ AI Agent คิดเผื่อ เพิ่มความซับซ้อนเกินจำเป็น หรือรื้อสถาปัตยกรรมที่เสถียรอยู่แล้ว **ห้ามดำเนินการสิ่งต่อไปนี้ เว้นแต่ผู้ใช้จะสั่งเปลี่ยนสเปกอย่างชัดเจน**:

1. **ไม่สร้างเอนจินยิง Load Test (`k6` / Locust / JMeter) บนฝั่ง Backend Server:**
   - เมนู `QA Performance` มีหน้าที่เพียงเตรียมและสร้างไฟล์สคริปต์ `k6` ให้ผู้ใช้ดาวน์โหลดไปรันเอง ห้ามรันกระบวนการยิงโหลดออกจากเซิร์ฟเวอร์ของ Spectra QA เพื่อป้องกันทรัพยากรระบบล่มและความเสี่ยงด้านเครือข่าย
2. **ไม่เปลี่ยนเฟรมเวิร์กหลักหรือเขียน ORM ทับชั้นฐานข้อมูลเดิม:**
   - ห้ามย้าย Flask ไปเป็น FastAPI/Django, ห้ามย้าย Svelte 5 ไปเป็น React/Next.js/Vue, และห้ามนำ SQLAlchemy/Prisma มาเขียนทับระบบ Connection/Query `psycopg2` เดิมใน `backend/db_ingestion.py`
3. **ไม่ยุบรวมฐานข้อมูล Auth เข้ากับฐานข้อมูล QA และไม่กลับไปใช้ SQLite:**
   - ระบบแยก `qa_agent_db` (ข้อมูล QA + `pgvector`) ออกจาก `spectra_auth_db` (บัญชีผู้ใช้ + JWT Revocation + API Keys) เพื่อความปลอดภัย ห้ามยุบรวมกัน ห้ามกลับไปใช้ไฟล์ `qa_database.db` (SQLite เก่า) และห้ามสร้างฐานข้อมูลชื่อ `AIAgentQA` เพิ่ม
4. **ไม่ปลดล็อกให้บัญชี `admin` เข้าใช้ `Master Agent`:**
   - การแยกบทบาท `ADMIN_FORBIDDEN_MENUS = {'master_agent'}` เป็นกฎธุรกิจที่ตั้งใจออกแบบไว้ ห้ามแก้ให้ `admin` เข้าหน้า `master_agent` ได้
5. **ไม่ถอดหรือลดระดับระบบควบคุมต้นทุนและความปลอดภัย (Cost & Security Guardrails):**
   - ห้ามถอดระบบบังคับโมเดลประหยัด (`GEMINI_FORCE_MODEL`) ใน `backend/gemini_utils.py` เพื่อแอบสลับไปเรียกโมเดลราคาแพงเอง
   - ห้ามปิดระบบ Human-in-the-Loop (HITL) Approval ก่อนยิง Active ZAP / Nuclei Scan, ห้ามปิด Production Domain Guardrail, ห้ามปิด SSRF Guard และห้ามลบรายการบล็อกโค้ดอันตราย (`_FORBIDDEN_CODE_PATTERNS`) ในตัวรัน Playwright
6. **ไม่รื้อดีไซน์เป็นธีมสีขาวสว่าง และไม่แต่งเติมข้อมูลการตลาดปลอม:**
   - อินเทอร์เฟซต้องยึดตามระบบสี Dark Glassmorphism ("The Spectrum Command Deck" ใน `DESIGN.md`) และห้ามสร้างรีวิวลูกค้าปลอม ราคาแพ็กเกจสมมติ หรือป้ายรับรองที่ไม่มีอยู่จริงลงใน UI
7. **ไม่ขยายฟีเจอร์นอกโดเมน Software QA:**
   - ไม่สร้างระบบชำระเงินออนไลน์ (Payment Gateway), ไม่สร้างระบบ ERP/HR, และไม่ทำระบบแชตองค์กรทั่วไปที่ไม่เกี่ยวกับกระบวนการตรวจสอบคุณภาพซอฟต์แวร์
