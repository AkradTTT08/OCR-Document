// Spectra QA Doc — Discovery & Docs and Quality & Testing menus (detailed, button by button).

export const DISCOVERY_SECTIONS = [
  // ───────────────────────────── QA Consult ─────────────────────────────
  {
    id: 'qa-consult', group: 'discovery', title: 'QA Consult', icon: '⚖', agentView: 'qa_consult',
    blocks: [
      { t: 'lead', text: 'ตรวจคุณภาพเอกสาร (SRS, Test Case, UAT ฯลฯ) เทียบ Knowledge Base ของโครงการ หาข้อบกพร่องรายหน้า และประเมิน Exit Criteria Gate พร้อมส่งรายงานทางอีเมล' },
      { t: 'agent', view: 'qa_consult' },
      { t: 'engines', items: [
        { name: 'QAConsultAgent', file: 'orchestrator/agents.py', text: 'ตรวจหลายขั้น (Multi-stage) แบบ Streaming เทียบ Knowledge Base' },
        { name: 'Exit Criteria Gate', file: 'routes/exit_criteria.py', text: 'ให้ผลรายข้อตามเกณฑ์ Mandatory / KPI / Severity' },
      ] },
      { t: 'h', id: 'consult-group', text: 'ขั้นตอนที่ 1 — เลือกหรือสร้าง Scan Group' },
      { t: 'steps', items: [
        { title: 'เข้าเมนู QA Consult', text: 'หน้า "เลือกกลุ่มการตรวจสอบ (Scan Group)" แสดงกลุ่มที่มีในโครงการ และ "ประวัติการตรวจสอบล่าสุด"' },
        { title: 'เลือกกลุ่ม หรือกด "สร้างกลุ่มใหม่"', text: 'กรอก "ชื่อการตรวจสอบ (Group Name)" * เช่น "ตรวจเอกสาร UAT รอบที่ 1" และ "ประเภทเอกสารหลัก (Group Type)"' },
        { title: 'กด "บันทึกกลุ่มและเข้าสู่หน้าสแกน"', text: 'เข้าหน้าอัปโหลด' },
      ] },
      { t: 'h', id: 'consult-upload', text: 'ขั้นตอนที่ 2 — อัปโหลดและตั้งค่าการตรวจ' },
      { t: 'steps', items: [
        { title: 'อัปโหลดไฟล์เอกสาร', text: 'รองรับ PDF, Excel และ Markdown (กด **ลบไฟล์** เพื่อเปลี่ยน)' },
        { title: 'ประเภทเอกสาร (ทางเลือก)', text: 'เลือกประเภทเพื่อใช้เกณฑ์ตรงประเภท หรือกด **ล้างค่า (ให้ AI ตรวจสอบอัตโนมัติ)**' },
        { title: 'ทักษะ AI (AI Skill)', text: 'เลือก Skill ตรวจเอกสารที่สร้างไว้ในเมนู AI Skills (ไม่บังคับ)' },
        { title: 'อีเมลผู้รับผล', text: 'พิมพ์อีเมลแล้วกด Enter หรือ **+ เพิ่ม** — อีเมลที่เคยใช้จะแสดงให้เลือก (**เพิ่มทั้งหมด**)' },
        { title: 'กด "เริ่มตรวจสอบเอกสาร"', text: 'ดูความคืบหน้าแบบ Real-time' },
      ] },
      { t: 'h', id: 'consult-result', text: 'ขั้นตอนที่ 3 — อ่านผลและส่งต่อ' },
      { t: 'p', text: 'หน้าผล "ผลการวิเคราะห์ QA & Exit Criteria Review Gate" มี 3 แท็บ:' },
      { t: 'ui', items: [
        { b: '📊 QA Audit Findings (n)', k: 'tab', d: 'ตารางข้อบกพร่อง: หน้า / ตำแหน่ง, ประเภทการตรวจ, ประเด็นที่พบ, ความรุนแรง, สิ่งที่ควรเป็น และข้อเสนอแนะ — คลิกเลขหน้าเพื่อไปยังจุดนั้น' },
        { b: '📋 Exit Criteria Gate (%)', k: 'tab', d: 'ผลรายข้อของเกณฑ์: ผ่าน / ไม่ผ่าน พร้อม KPI และร่องรอยที่พบ' },
        { b: '📝 Spectra QA Consult Report', k: 'tab', d: 'รายงานวิเคราะห์ฉบับเต็ม — **สลับมุมมอง** จัดหัวข้อ/ข้อความดิบ และ **คัดลอกรายงาน**' },
        { b: 'โฟกัสรายหน้า & ไฮไลต์จุดผิดพลาด', d: 'เปิดดูภาพเอกสารรายหน้าพร้อมไฮไลต์จุดที่พบปัญหา' },
        { b: 'ประเมินเกณฑ์ใหม่', d: 'ประเมินเอกสารเดิมกับ Exit Criteria ล่าสุดอีกครั้ง โดยไม่ต้องอัปโหลดไฟล์ใหม่' },
        { b: '🔄 ส่งแก้ไขใน QA Doc Creation', d: 'ส่ง Findings ไปให้ QA Document Creation แก้เอกสารอัตโนมัติ (Auto Refine)' },
        { b: '🔄 ส่งแก้ไขตามเกณฑ์ Gate', d: 'ส่งเฉพาะข้อเกณฑ์ที่ไม่ผ่านไปแก้' },
        { b: 'ส่งรายงานเข้าอีเมล', d: 'ส่งรายงานให้ผู้รับที่กำหนด (มีหน้าต่างยืนยัน)' },
        { b: 'เริ่มใหม่', d: 'กลับไปอัปโหลดเอกสารฉบับใหม่ในกลุ่มเดิม' },
        { b: 'เปลี่ยนกลุ่ม', d: 'กลับไปเลือก Scan Group' },
        { b: 'ดูรายงาน', d: '(ในประวัติ) เปิดผลตรวจรอบก่อน' },
        { b: 'ลบกลุ่มนี้', k: 'danger', d: 'ลบ Scan Group และประวัติของกลุ่ม' },
      ] },
      { t: 'callout', kind: 'tip', text: 'ส่งเอกสารฉบับแก้ไขเข้า **Scan Group เดิม** เพื่อให้ AI เทียบกับรอบก่อนและยืนยันว่าประเด็น Critical / High เดิมถูกแก้แล้ว' },
    ]
  },

  // ───────────────────────────── QA Document Creation ─────────────────────────────
  {
    id: 'qa-doc-creation', group: 'discovery', title: 'QA Document Creation', icon: '✎', agentView: 'qa_doc_creation',
    blocks: [
      { t: 'lead', text: 'สร้างเอกสาร QA (System Test Case, SRS, UAT Script, Test Plan ฯลฯ) จาก Requirement และเอกสารในคลังของโครงการ ส่งออก Excel / PDF ส่งตรวจ QA Consult และบันทึกเข้า Knowledge Base' },
      { t: 'agent', view: 'qa_doc_creation' },
      { t: 'engines', items: [
        { name: 'Agent 6 — Doc Creator', file: 'agent_6_doc_creator.py', text: 'สร้างเอกสาร / PDF และแก้เฉพาะจุด (Surgical Refinement)' },
        { name: 'Test Case Generator', file: 'testcase_generator.py', text: 'สร้าง Workbook Test Case แยกตามเมนู พร้อมคุมงบ USD' },
      ] },
      { t: 'h', id: 'doc-create', text: 'สร้างเอกสาร' },
      { t: 'steps', items: [
        { title: 'ชื่อเอกสาร (Document Name)', text: 'เช่น "System Test Case Suite v1.0"' },
        { title: 'ประเภทเอกสารที่ต้องการสร้าง', text: 'เลือก Test Case / SRS / UAT ฯลฯ' },
        { title: 'อ้างอิง AI Skill / Template (ทางเลือก)', text: 'กำหนดโครงสร้างหัวข้อตาม Skill' },
        { title: 'อ้างอิงเอกสารในระบบ (ทางเลือก)', text: 'เลือกเอกสาร Knowledge Base ที่ให้ AI ใช้เป็นแหล่งข้อมูล — ไม่เลือก = ใช้ทั้งโครงการ' },
        { title: 'คำสั่งเพิ่มเติม (ทางเลือก)', text: 'เช่น "เน้นเคส Negative ของการชำระเงิน" (**ล้างข้อความเพิ่มเติม** เพื่อลบ)' },
        { title: 'กดสร้าง', text: 'งานจะแสดงใน "ประวัติการสร้างเอกสาร" พร้อมสถานะ' },
      ] },
      { t: 'h', id: 'doc-history', text: 'ประวัติการสร้างเอกสาร' },
      { t: 'ui', items: [
        { b: 'ทั้งหมด / ผ่าน / ไม่ผ่าน/ข้อสังเกต / ยังไม่ตรวจ', k: 'tab', d: 'กรองตามผลตรวจ QA' },
        { b: 'Excel / PDF', d: 'ดาวน์โหลดเอกสารที่สร้าง' },
        { b: 'ส่งตรวจ QA', d: 'ส่งเอกสารไปตรวจกับ QA Consult โดยตรง' },
        { b: 'ไม่ผ่าน (n ข้อ) ดูรายละเอียดและส่งแก้', d: 'เปิดผลตรวจ แล้วกด **ส่งข้อผิดพลาดเข้าโหมดปรับปรุงเอกสาร (Auto Refine)**' },
        { b: 'ข้อสังเกต (n ข้อ)', d: 'ดูข้อสังเกตจากการตรวจ' },
        { b: 'บันทึกเข้า KB', d: 'บันทึกเอกสารเข้า Knowledge Base (เลือกชื่อไฟล์ โครงการ หมวดหมู่) — แนะนำเมื่อผ่านการตรวจแล้ว' },
        { b: 'ดูสาเหตุ / ลองใหม่', d: 'เมื่อสร้างไม่สำเร็จ: ดู Error, **คัดลอกข้อความ Error** หรือ **นำกลับเข้าฟอร์มเพื่อลองใหม่**' },
        { b: 'ยกเลิกโหมดนี้', d: 'ออกจากโหมดปรับปรุงเอกสาร (Auto Refine)' },
        { b: 'ลบประวัติรายการนี้', k: 'danger', d: 'ลบเอกสารที่สร้าง' },
      ] },
      { t: 'callout', kind: 'info', text: 'ในโหมด Auto Refine คำสั่งแก้จาก QA Consult จะถูกล็อกไว้ในฟอร์ม พิมพ์คำสั่งเสริมหรือเลือก Skill เพิ่มได้โดยไม่กระทบรายการที่ต้องแก้' },
    ]
  },

  // ───────────────────────────── QA Analysis Diagram ─────────────────────────────
  {
    id: 'qa-analysis-diagram', group: 'discovery', title: 'QA Analysis Diagram', icon: '⌘', agentView: 'qa_analysis_diagram',
    blocks: [
      { t: 'lead', text: 'สร้างแผนภาพจาก Requirement ของโครงการ: Flow Sitemap, Flowchart, Use Case, Activity, Sequence / Architecture และ Traceability Matrix รวมถึง Screen Mockup / Wireframe' },
      { t: 'agent', view: 'qa_analysis_diagram' },
      { t: 'engines', items: [
        { name: 'Agent 7 — Flow Analyzer', file: 'agent_7_flow_analyzer.py', text: 'สร้าง Sitemap, Mermaid Diagram, Wireframe และ High-Fi UI' },
      ] },
      { t: 'h', id: 'diagram-gen', text: 'สร้างแผนภาพ' },
      { t: 'steps', items: [
        { title: 'คำสั่งเพิ่มเติม (ทางเลือก)', text: 'เปิด "คำสั่งเพิ่มเติม / Specific Focus Instructions" เพื่อเน้นโมดูลที่ต้องการ' },
        { title: 'กด "วิเคราะห์และสร้าง Diagram ใหม่ (AI Synthesizer)"', text: 'AI อ่านเอกสารของโครงการและสร้างแผนภาพทุกประเภท' },
        { title: 'เลือกแท็บแผนภาพ', text: 'Flow Sitemap & Wireframes / System Flowchart / Use Case Diagram / Activity & Process Flow / Sequence & Architecture / Traceability Matrix' },
        { title: 'ปรับแต่ง', text: 'Zoom In / Out / Fit / 100%, ขยายเต็มจอ — กด **เปิดแก้ไขโค้ด Mermaid** แล้ว **บันทึกและซิงค์ Agent** เพื่อให้ Agent อื่นใช้ฉบับที่แก้' },
      ] },
      { t: 'h', id: 'diagram-ui', text: 'Screen Mockup & UI Wireframe' },
      { t: 'ui', items: [
        { b: 'Stitch / Live UI', k: 'tab', d: 'สร้างหน้าจอ High-Fidelity ด้วย Stitch (ใส่ **Stitch Key** ครั้งแรก) — กด **สร้าง High-Fi UI สำหรับหน้าจอนี้ทันที**' },
        { b: 'AI Wireframe', k: 'tab', d: 'Prototype ที่ AI สร้าง ทดลองกดได้ — **เติมข้อมูลตัวอย่าง**, **รีเซ็ต**, **ทดสอบด้วย AI**' },
        { b: 'Figma MCP & Embed', k: 'tab', d: 'เชื่อม Figma: วาง URL ของ Frame และ Token แล้วกด **Connect & Save** / **Sync MCP / API**' },
        { b: 'Upload Image', k: 'tab', d: 'อัปโหลดรูป Mockup / Wireframe ที่มีอยู่ (**เลือกไฟล์ภาพจากเครื่อง**, **เปลี่ยนภาพ**, **ลบภาพ**)' },
        { b: 'Desktop / Tablet / Mobile', d: 'สลับขนาดหน้าจอแสดงผล' },
        { b: 'ดูหรือคัดลอกโค้ด HTML/Tailwind / .html', d: 'ดูโค้ด คัดลอก หรือดาวน์โหลดไฟล์ HTML' },
        { b: 'Fullscreen', d: 'ดูแบบเต็มจอ' },
        { b: 'Copy Code / Export SVG', d: '(แผนภาพ Mermaid) คัดลอกโค้ด หรือส่งออกภาพ SVG' },
      ] },
      { t: 'callout', kind: 'tip', text: 'สร้าง System Flow ไว้ก่อนจะช่วยให้ QA Test Automation (โหมด Hybrid) สร้าง Test Case และสคริปต์ได้ครบทุกเส้นทาง' },
    ]
  },
];

export const QUALITY_SECTIONS = [
  // ───────────────────────────── QA Board Card ─────────────────────────────
  {
    id: 'qa-board', group: 'quality', title: 'QA Board Card', icon: '▤', agentView: 'qa_board',
    blocks: [
      { t: 'lead', text: 'ดึงการ์ดงานจาก Trello / GitHub Issues เข้าโครงการ เก็บเข้า RAG ให้ Agent ใช้เป็นบริบท และสั่ง Test Agent ทดสอบการ์ดแต่ละใบ' },
      { t: 'agent', view: 'qa_board' },
      { t: 'engines', items: [
        { name: 'Card Tester', file: 'agent_card_tester.py', text: 'จับคู่การ์ดกับ Test Case / สคริปต์ แล้วรันทดสอบ' },
      ] },
      { t: 'h', id: 'board-connect', text: 'ขั้นตอนที่ 1 — เชื่อมต่อบอร์ด' },
      { t: 'steps', items: [
        { title: 'กด "ตั้งค่าการเชื่อมต่อบอร์ด (Trello / GitHub)"', text: 'หรือ **ตั้งค่า Board** ที่แถบด้านบน' },
        { title: 'Trello', text: 'ใส่ Trello API Key, API Token และ Board ID หรือ URL ของบอร์ด' },
        { title: 'GitHub', text: 'ใส่ Repository และ Token สำหรับอ่าน Issues' },
        { title: 'บันทึก', text: 'แถบด้านบนจะแสดงชื่อบอร์ดที่เชื่อมแล้ว' },
      ] },
      { t: 'h', id: 'board-pick', text: 'ขั้นตอนที่ 2 — เลือกการ์ดเข้าโครงการ' },
      { t: 'steps', items: [
        { title: 'แท็บ "บอร์ด สด"', text: 'ดูการ์ดทั้งหมดจากบอร์ดจริง แบบ **Kanban Board** หรือ **QA Execution Table**' },
        { title: 'กรองและเลือก', text: 'ใช้ **ตัวกรอง** (Label, สมาชิก, ประเภท, สถานะ) แล้วติ๊กการ์ด หรือ **เลือกทั้งหมดที่แสดง**' },
        { title: 'กด "บันทึกเข้าโครงการ & RAG (n)"', text: 'ระบบเก็บการ์ดและ Index เข้า RAG' },
      ] },
      { t: 'h', id: 'board-test', text: 'ขั้นตอนที่ 3 — ทดสอบการ์ด' },
      { t: 'steps', items: [
        { title: 'แท็บ "การ์ดในโครงการ & RAG"', text: 'ตารางการ์ดที่บันทึก: สถานะคอลัมน์, แต้ม / ความสำคัญ, สถานะ RAG, ผลทดสอบ AI Agent' },
        { title: 'กด "Test Agent"', text: 'ระบบหาและรันทดสอบที่เกี่ยวข้องกับการ์ด แล้วแสดงผลในคอลัมน์ "ผลทดสอบ AI Agent"' },
        { title: 'กด "เปิดดู"', text: 'ดูรายละเอียดการ์ดและผลทดสอบ' },
      ] },
      { t: 'ui', items: [
        { b: 'เปลี่ยนโครงการ', d: 'สลับโครงการ' },
        { b: 'บอร์ด สด', k: 'tab', d: 'การ์ดจาก Trello / GitHub แบบ Real-time' },
        { b: 'การ์ดในโครงการ & RAG', k: 'tab', d: 'การ์ดที่บันทึกเข้าโครงการแล้ว' },
        { b: 'Agile pts', d: 'แสดง Story Point' },
        { b: 'ตั้งค่า Board', d: 'แก้การเชื่อมต่อบอร์ด' },
        { b: 'Kanban Board / QA Execution Table', k: 'tab', d: 'สลับมุมมองกระดานหรือตาราง' },
        { b: 'ตัวกรอง / ล้างตัวกรองทั้งหมด', d: 'กรองการ์ด' },
        { b: '+ เลือกการ์ดเพิ่มจากบอร์ดสด', d: 'กลับไปเลือกการ์ดเพิ่ม' },
        { b: 'Test Agent', d: 'สั่ง AI ทดสอบการ์ดนี้' },
        { b: 'ลองใหม่อีกครั้ง / ตรวจสอบการตั้งค่า Board', d: 'เมื่อโหลดบอร์ดไม่สำเร็จ' },
      ] },
    ]
  },

  // ───────────────────────────── QA Test Automation ─────────────────────────────
  {
    id: 'qa-automation', group: 'quality', title: 'QA Test Automation', icon: '▶', agentView: 'qa_automate',
    blocks: [
      { t: 'lead', text: 'สร้างและรัน Automated Test (Playwright TypeScript, Page Object Model) บนระบบจริงใน 5 Phase — ตั้งแต่วิเคราะห์ Requirement จนถึงรันพร้อมรูป/วิดีโอหลักฐาน และแยกสาเหตุว่าใครผิด' },
      { t: 'agent', view: 'qa_automate' },
      { t: 'engines', items: [
        { name: 'Automation Engine', file: 'agent_playwright_automation.py', text: 'เอนจินหลัก 5 Phase + SSRF Guard' },
        { name: 'Agent 1 — Requirement', file: 'agent_1_ingestion.py', text: 'สกัด Requirement จาก SRS (Phase 1)' },
        { name: 'Agent 3 — Alignment', file: 'agent_3_alignment.py', text: 'Coverage Requirement ↔ Test Case (Phase 2)' },
        { name: 'Test Data Agent', file: 'agent_test_data.py', text: 'ตรวจและหา Test Data จริงจากระบบ แบบอ่านอย่างเดียว (Phase 3)' },
        { name: 'Agent 5 — Runner / Self-Healing', file: 'agent_5_test_runner.py', text: 'รันแยก Environment และซ่อมสคริปต์อัตโนมัติ' },
        { name: 'Live Runner', file: 'agent_live_run.py', text: 'รันแบบเห็นทีละขั้น พัก/ทำต่อได้ เก็บรูปและวิดีโอตอนพัง (Phase 5)' },
        { name: 'Failure Cause', file: 'agent_failure_cause.py', text: 'แยกสาเหตุ: ระบบผิด / สคริปต์ผิด / Data ไม่พร้อม / รอ BA / สภาพแวดล้อม' },
        { name: 'Portable Bundle', file: 'agent_portable_bundle.py', text: 'ชุดพร้อมรันบน Windows ไม่ต้องติดตั้ง Playwright (Phase 4)' },
      ] },
      { t: 'ui', title: 'แถบด้านบน', items: [
        { b: 'เปลี่ยนโครงการ', d: 'สลับโครงการ' },
        { b: 'ตั้งค่า & ดู MCP Tools', d: 'ดูเครื่องมือ MCP และคู่มือเชื่อม AI Client' },
        { b: 'ซิงค์ Test Case', d: 'ดึง Test Case จากเอกสาร Test Case ใน Knowledge Base มาใหม่ (Expected Result ที่ปรับไว้จะไม่หาย)' },
        { b: 'เปิด QA Consult / QA Diagram ↗', d: 'ลิงก์ไปเมนูที่เกี่ยวข้อง' },
        { b: '1. … 5. (แท็บ Phase)', k: 'tab', d: 'ไปยัง Phase ที่ต้องการ หรือ **แสดงทุก Phase**' },
      ] },

      { t: 'h', id: 'phase-1', text: 'Phase 1 — วิเคราะห์ Requirement & วางแผน Automate' },
      { t: 'steps', items: [
        { title: 'กด "สกัด Requirement จากเอกสาร (n ไฟล์)"', text: 'Agent 1 อ่านเอกสาร SRS ของโครงการและสกัด Requirement (ใช้เฉพาะเอกสาร SRS)' },
        { title: 'ระบุโฟกัส (ทางเลือก)', text: 'เช่น "เน้นระบบชำระเงิน, ลดเวลา Regression ก่อน UAT"' },
        { title: 'กด "วิเคราะห์ Requirement & วางแผน Automate"', text: 'AI จัดกลุ่ม: **ควรทำ Automate เต็มรูปแบบ (High ROI)** / **ทำเฉพาะจุดหลัก (Selective)** / **ไม่จำเป็นต้องเขียน (Manual)**' },
        { title: 'กรองและเลือก', text: 'กรองตามกลุ่มหรือเอกสาร ค้นหา Requirement แล้วติ๊กข้อที่จะทำ' },
        { title: 'ส่งต่อ', text: 'กด **นำแผนที่เลือก (n ข้อ) ไปตรวจความครอบคลุม & Flow (Phase 2) →** หรือ **ส่งแผนไปสร้างเอกสารใน QA Doc Creation**' },
      ] },

      { t: 'h', id: 'phase-2', text: 'Phase 2 — ตรวจความครอบคลุม & Business Flow' },
      { t: 'steps', items: [
        { title: 'ดูตาราง Coverage', text: 'แต่ละเอกสาร SRS: จำนวนข้อกำหนด, มี Test Case รองรับ, % ครอบคลุม, จำนวน Test Case, ข้อที่มีแต่เคส Positive' },
        { title: 'เลือกข้อที่ขาด', text: 'ติ๊กข้อที่ยังไม่มี Test Case — ติ๊ก "เพิ่มเคส Negative" ให้ข้อที่มีแต่ Positive และใส่เงื่อนไขที่ต้องถาม BA ถ้า SRS ไม่ชัด' },
        { title: 'สร้าง Test Case ที่ขาด', text: 'กด **ส่งไปสร้าง Test Case ฉบับใหม่ →** (ไปที่ QA Document Creation)' },
        { title: 'ไป Phase 3', text: 'กด **ไป Phase 3 (ดึง Test Case & เล่นเว็บจริงผ่าน MCP) →**' },
      ] },

      { t: 'h', id: 'phase-3', text: 'Phase 3 — Test Case, Test Data & เล่นเว็บจริง' },
      { t: 'steps', items: [
        { title: 'ตั้งเว็บเป้าหมายและบัญชีทดสอบ', text: 'กรอก Target URL (ไม่อนุญาต localhost / IP ภายใน) หรือเลือกจาก Target Sites ของโครงการ ใส่ Username / Password แล้วกด **บันทึกบัญชี** (เก็บแบบเข้ารหัส)' },
        { title: 'เลือกรูปแบบการทำงาน', text: '**Studio กำหนดเอง** (จัดการเองทีละส่วน) หรือ **1-Click Express** (อัตโนมัติ 4 ขั้นในคลิกเดียว: Flow + Test Data + Script)' },
        { title: 'จัดการคลัง Test Case', text: 'กรอง Positive / Negative, ค้นหา, ติ๊กเลือกข้อที่จะสร้างสคริปต์ — เพิ่มเองได้ด้วย **+ เพิ่ม Test Case เอง**' },
        { title: 'เตรียม Test Data', text: 'กด **AI เติม Test Data ให้ข้อที่ยังว่าง** หรือใช้แผง "ค้นหาข้อมูลจริงจากระบบ" ให้ระบบ Login ไปอ่านค่าจริงจากเมนู (อ่านอย่างเดียว) แล้ว **✓ ใช้ข้อมูลที่เลือก**' },
        { title: 'ไฟล์ทดสอบ', text: 'แท็บ **ไฟล์ทดสอบ** สร้างไฟล์ Excel สำหรับเคส Import จากแม่แบบ (ชื่อไฟล์, จำนวนแถว, เลขอ้างอิง, ค่าที่แทน)' },
        { title: 'เล่นเว็บจริง (ทางเลือก)', text: 'กด **ส่ง Playwright MCP เข้าเล่นระบบบนเว็บจริง** ระบบเปิดเว็บ เดินตาม Flow และบันทึก Locator จริง' },
        { title: 'ไป Phase 4', text: 'กด **สร้าง Playwright Script (n)** หรือ **ไป Phase 4 →**' },
      ] },
      { t: 'ui', title: 'คลัง Test Case & Test Data Studio', items: [
        { b: '+ เพิ่ม Test Case เอง', d: 'กรอกรหัส TC, รหัส Req, โมดูล, ชื่อ, ขั้นตอน, Expected Result, Business Rule และ Test Data แล้ว **บันทึก Test Case**' },
        { b: 'AI เติม Test Data ให้ข้อที่ยังว่าง', d: 'AI เสนอค่า Test Data ให้ข้อที่ยังไม่มี' },
        { b: 'ดึง/สกัด Test Case ใหม่จากทุก Agent', d: 'ดึง Test Case จากเอกสารและผลของ Agent อื่นอีกครั้ง' },
        { b: 'นำเข้า CSV / JSON — ส่งออก CSV / JSON', d: 'นำเข้าหรือส่งออก Test Case' },
        { b: 'ทั้งหมด / Positive / Negative', k: 'tab', d: 'กรองประเภทเคส' },
        { b: '✓ เลือกทั้งหมด', d: 'เลือกทุกข้อที่แสดง' },
        { b: 'หาข้อมูลจริง + รันยืนยันจนผ่าน', d: 'ให้ระบบหา Test Data จริงแล้วรันยืนยันซ้ำจนผ่าน' },
        { b: '✓ ข้อมูลนี้ใช้ได้จริง / ใช้ข้อมูลนี้', d: 'ยืนยันหรือเลือกค่าที่ระบบหาได้' },
        { b: 'ค้นหาข้อมูลจริงจากระบบ', k: 'tab', d: 'ตารางเมนู → เส้นทางที่จะคลิก → ข้อมูลที่ต้องหา — ตั้ง **กฎคัดแถว** ได้' },
        { b: 'ไฟล์ทดสอบ', k: 'tab', d: 'สร้างและจัดการไฟล์ Excel ที่ใช้ทดสอบ Import' },
        { b: 'ลบ Test Case นี้', k: 'danger', d: 'ลบ Test Case' },
      ] },
      { t: 'callout', kind: 'info', text: 'ใต้ Expected Result ของการ์ด Test Case จะแสดงป้าย "ปรับตามระบบจริง" ถ้าข้อนั้นถูกปรับจากผลรัน — BA กด **✓ BA ยืนยัน & แก้เอกสาร** หรือ **✕ ไม่ยืนยัน (คืนค่าเดิม)** ได้ที่นี่' },

      { t: 'h', id: 'phase-4', text: 'Phase 4 — สร้าง Playwright Script' },
      { t: 'steps', items: [
        { title: 'เลือกแหล่งที่มา', text: '**สร้างจาก Test Case ระบบ** / **สร้างจากการเล่นเว็บจริงด้วย Playwright MCP** / **Hybrid** (Test Case + เว็บจริง + Diagram — แนะนำ)' },
        { title: 'กด "สร้าง Playwright Automate Script (.spec.ts)"', text: 'AI สร้างไฟล์ `.spec.ts` แยกตามเมนู แบบ Page Object Model' },
        { title: 'ตรวจไฟล์', text: 'เปิดดูโค้ดแต่ละไฟล์ ข้อที่ยังทำไม่ได้จะเป็น `fixme` — กด **สร้างใหม่เฉพาะข้อนี้** เพื่อสร้างใหม่ทีละข้อ' },
        { title: 'ดาวน์โหลด (ทางเลือก)', text: '**ดาวน์โหลดชุดพร้อมรัน (.zip)** รันบน Windows ได้เลย / **ชุดแบบเบา** (ต้องมี Node) / **เฉพาะไฟล์ .spec.ts**' },
        { title: 'ไป Phase 5', text: 'กด **รันสคริปต์นี้ & วัดผลความแม่นยำ →**' },
      ] },

      { t: 'h', id: 'phase-5', text: 'Phase 5 — รัน, Self-Healing & วัดผล' },
      { t: 'steps', items: [
        { title: 'เลือกขอบเขตการรัน', text: '**รันทุกไฟล์**, **รันไฟล์ที่เลือก** หรือ **รันเฉพาะข้อที่เลือก** (Test Case ที่ติ๊กใน Phase 3)' },
        { title: 'ดูหน้าต่างรันสด', text: 'เห็นภาพหน้าจอและขั้นตอนของ test ที่กำลังรัน — ปิดหน้าต่างได้ การรันทำต่อเบื้องหลัง' },
        { title: 'ควบคุมการรัน', text: '**พักหลังข้อนี้**, **ข้ามข้อนี้**, **Stop** — รอบที่พักไว้กด **▶ รันต่อจากที่พักไว้** ได้ แม้ Backend restart' },
        { title: 'อ่านผล', text: 'แต่ละข้อแสดงสาเหตุ: 🐞 ระบบที่ทดสอบผิด / สคริปต์ผิด / Data ไม่พร้อม (ม่วง) / รอ BA ยืนยัน / สภาพแวดล้อม พร้อม "ระบบจริง:" สิ่งที่ระบบทำจริง' },
        { title: 'แก้สคริปต์', text: '**ตรวจคุณภาพสคริปต์ไฟล์นี้** (ผลรัน · Assertion · Locator) หรือ **ซ่อมแซมสคริปต์ด้วย Agent 5 (Self-Healing & Auto-Save)**' },
        { title: 'รายงานความแม่นยำ', text: 'ตาราง TC / Expected Result / Assertion ในสคริปต์ / ผลรันจริง / ตรงกันไหม — กด **ส่งผลวัดความแม่นยำไปสร้างรายงานใน QA Doc Creation**' },
      ] },
      { t: 'ui', title: 'ปุ่มใน Phase 5 และหน้าต่างรัน', items: [
        { b: 'รันทุกไฟล์ (n ไฟล์ · m Test Case)', d: 'รันทั้งชุด' },
        { b: 'รันเฉพาะข้อที่เลือก', d: 'รันเฉพาะ Test Case ที่เลือกใน Phase 3' },
        { b: '▶ รันต่อจากที่พักไว้ (เหลือ n test)', d: 'ทำต่อจากรอบที่พักไว้' },
        { b: 'ประวัติการรัน', d: 'เปิดประวัติทุกรอบ (ดูหัวข้อถัดไป)' },
        { b: 'ให้ AI รันจนผ่าน (MCP)', d: 'คู่มือเชื่อม Claude / Cursor ให้หา Test Data รัน และแก้สคริปต์จนผ่าน' },
        { b: 'ติดตาม test ที่กำลังรัน', d: '(หน้าต่างรันสด) เลื่อนไปยัง test ปัจจุบันอัตโนมัติ' },
        { b: 'ข้ามข้อนี้', d: 'ข้าม test ที่กำลังรัน' },
        { b: 'ดาวน์โหลดรายงาน', d: 'ดาวน์โหลดรายงานผลรอบนี้' },
        { b: 'ประวัติ / กลับไปดูสด', k: 'tab', d: 'สลับระหว่างผลสดกับประวัติในหน้าต่างเดียว' },
      ] },

      { t: 'h', id: 'run-history', text: 'ประวัติการรัน & ปรับ Test Case ตามระบบจริง' },
      { t: 'steps', items: [
        { title: 'เลือกรอบ', text: 'ตารางทุกรอบ: ผ่าน / ไม่ผ่าน / Blocked / Data ไม่พร้อม / % ผ่าน / ใช้เวลา — คลิกเพื่อดูรายละเอียด' },
        { title: 'ดูหลักฐาน', text: 'กด **📷 รูป** หรือ **🎬 วิดีโอ** เพื่อดูหน้าจอตอนที่ test ไม่ผ่าน' },
        { title: 'รันข้อเดียวซ้ำ', text: 'กด **↻ รันข้อนี้อีกครั้ง**' },
        { title: 'ปรับ Expected Result (ข้อ "รอ BA ยืนยัน")', text: 'กด **✎ ปรับ Test Case ตามระบบจริง** → AI เสนอข้อความใหม่จากสิ่งที่ระบบทำจริง → แก้ได้ → **บันทึก (รอ BA ยืนยัน)** มีผลใน QA Automation ทันที' },
        { title: 'BA ตัดสินใจ', text: '**✓ BA ยืนยัน & แก้เอกสาร** = แก้ Expected Result ในเอกสาร Test Case ของ Knowledge Base ด้วย / **✕ ไม่ยืนยัน (คืนค่าเดิม)** = กลับไปใช้ค่าเดิม' },
        { title: 'สร้างสคริปต์ใหม่', text: 'หลังปรับ Test Case ให้สร้างสคริปต์ข้อนั้นใหม่ใน Phase 4 แล้ว **รันข้อนี้อีกครั้ง**' },
        { title: 'ออกเอกสาร', text: 'กด **ออกเอกสาร Test Case พร้อมผลของรอบนี้** (Excel)' },
      ] },
      { t: 'callout', kind: 'warn', text: 'บัญชีทดสอบ Login ได้ทีละที่ — ระหว่างที่คนอื่นหรือ AI (ผ่าน MCP) กำลังรัน ระบบจะแจ้งว่าไม่ว่างให้รอ และการ Deploy ใหม่จะหยุดการรันที่ค้างอยู่ ให้กด "พักหลังข้อนี้" ก่อน' },
    ]
  },

  // ───────────────────────────── QA Performance ─────────────────────────────
  {
    id: 'qa-performance', group: 'quality', title: 'QA Performance', icon: '⚡', agentView: 'qa_performance',
    blocks: [
      { t: 'lead', text: 'สร้างสคริปต์ k6 สำหรับ Load / Stress / Spike Test จาก API ของโครงการ พร้อมเกณฑ์ Threshold (SLA) และให้ AI วิเคราะห์จาก Requirement' },
      { t: 'agent', view: 'qa_performance' },
      { t: 'h', id: 'perf-config', text: 'สร้างสคริปต์ k6' },
      { t: 'steps', items: [
        { title: 'ตั้งชื่อ', text: '"ชื่อการทดสอบ" เช่น "Load Test - Login Flow" และ "ชื่อไฟล์สคริปต์" เช่น login_load_test.js เลือก "รูปแบบสคริปต์"' },
        { title: 'เลือก API', text: 'ติ๊ก API จากคลัง API Collections (**เลือกทั้งหมด** / **ล้างการเลือก**) — ถ้ายังไม่มี กด **🔍 แกะ API จากเว็บ** หรือ **🧩 Chrome Extension Live Sync**' },
        { title: 'กำหนดโหลด', text: '"Virtual Users (VUs)", "Duration (วินาที)", "Ramp-up" และ "Ramp-down" (วินาที)' },
        { title: 'กำหนดเกณฑ์ผ่าน', text: 'เลือกชุดสำเร็จรูป (Standard 90% / Strict 99% / Stress 80%) หรือ **+ เพิ่มเกณฑ์ Threshold** เลือก Metric (p95, p99, Average, Max, Median) เงื่อนไข และค่าเป้าหมาย' },
        { title: 'กด "สร้าง K6 Script"', text: 'สคริปต์แสดงในกล่อง "Generated K6 Script" — **Copy** หรือ **Download**' },
        { title: 'รันด้วย k6', text: 'นำไฟล์ไปรันด้วย `k6 run <ไฟล์>.js` บนเครื่องที่ติดตั้ง k6' },
      ] },
      { t: 'h', id: 'perf-ai', text: 'Performance Analytic AI' },
      { t: 'steps', items: [
        { title: 'กด "Performance Analytic"', text: 'เปิดโหมดวิเคราะห์' },
        { title: 'เลือกเอกสารและ Skill', text: '"เลือกเอกสารที่เกี่ยวข้อง (Requirement / UAT)" และ "เลือก Skill AI สำหรับการวิเคราะห์"' },
        { title: 'กด "วิเคราะห์และสร้าง Script อัตโนมัติ"', text: 'AI กำหนดเป้าหมายโหลดและเกณฑ์ SLA จาก Requirement — กด **บันทึก Script** เพื่อเก็บ' },
      ] },
      { t: 'ui', items: [
        { b: '🔍 แกะ API จากเว็บ', d: 'ใส่ URL หน้าเว็บ กด **🔍 สแกนหา API** แล้ว **📥 นำเข้า (n) API เข้าสู่ List**' },
        { b: '🧩 Chrome Extension Live Sync', d: 'ดึง API ที่ Chrome Extension จับได้' },
        { b: '+ เพิ่มเกณฑ์ Threshold / ลบเงื่อนไขนี้', d: 'จัดการเกณฑ์ผ่าน' },
        { b: 'สร้าง K6 Script', d: 'ให้ AI สร้างสคริปต์' },
        { b: 'Copy / Download', d: 'คัดลอกหรือดาวน์โหลดสคริปต์' },
        { b: 'Performance Analytic', d: 'โหมดวิเคราะห์จาก Requirement' },
      ] },
      { t: 'callout', kind: 'tip', text: 'เริ่มจาก Smoke Test (VUs น้อย) ก่อนขยับเป็น Load และ Stress เพื่อไม่ให้ระบบเป้าหมายล่มกะทันหัน' },
    ]
  },

  // ───────────────────────────── QA Security ─────────────────────────────
  {
    id: 'qa-security', group: 'quality', title: 'QA Security', icon: '⛨', agentView: 'qa_security',
    blocks: [
      { t: 'lead', text: 'ตรวจช่องโหว่ตาม OWASP Top 10 / ASVS และมาตรฐานอื่น ได้ 4 โหมด: เว็บจริง (DAST), คลัง API ของโครงการ, Source Code และ GitHub Repository พร้อมเครื่องมือ Shift-Left, Auth Matrix และ ZAP Traffic' },
      { t: 'agent', view: 'qa_security' },
      { t: 'engines', items: [
        { name: 'QA Security Agent', file: 'qa_security_agent.py', text: '3 ชั้น: Rules → Shift-Left / Auth Matrix / ZAP → Gate' },
        { name: 'Security Scanner', file: 'security_scanner_engine.py', text: 'Web / API Collection / SAST และส่งออก Excel / HTML / SARIF / Certificate' },
        { name: 'ZAP Engine', file: 'zap_scanner_engine.py', text: 'Allowlist, กันยิง Production และ HITL Approval' },
        { name: 'DevSecOps Stack', file: 'devsecops_starter_stack.py', text: 'Gitleaks (Secret), Trivy (Dependency), Nuclei (Template)' },
      ] },
      { t: 'h', id: 'sec-scan', text: 'สแกนความปลอดภัย' },
      { t: 'steps', items: [
        { title: 'เลือกโหมด (ด้านบน)', text: '1) สแกนเว็บไซต์จริง 2) สแกนคลัง API โครงการ 3) สแกน Source Code / อัปโหลดไฟล์ 4) สแกน GitHub Repository' },
        { title: 'เลือกมาตรฐาน', text: '"มาตรฐานความปลอดภัยที่ใช้อ้างอิง" — **เลือกทั้งหมด** หรือ **ค่าเริ่มต้น**' },
        { title: 'ระบุเป้าหมาย (ฝั่งซ้าย)', text: 'เว็บ: URL + "ความลึกและเอนจินการสแกน (Scan Profile)" + "หน้าสูงสุดที่ Crawl" / API: เลือก API Collection + Base URL / Code: เลือกภาษาและวางโค้ด / GitHub: URL ของ Repository (Public)' },
        { title: 'เว็บที่ต้อง Login', text: 'กด **ตั้งค่าการยืนยันตัวตน** เลือก Bearer Token / Cookie / Basic (Username, Password) หรือ Custom Header (**+ เพิ่ม Header**)' },
        { title: 'เริ่มสแกน', text: 'กด Enter ในช่อง URL หรือปุ่มเริ่มสแกน — ดูความคืบหน้าทีละระยะ (**หยุดการสแกน** ได้)' },
        { title: 'อ่านผล (ฝั่งขวา)', text: 'แท็บ **ช่องโหว่ & วิธีแก้ไข**, **Security Headers & TLS**, **Attack Surface & หน้าเว็บที่สำรวจ**, **รายงานฉบับเต็ม (Markdown)**' },
        { title: 'ส่งออก', text: '**ออกรายงาน Excel (.xlsx)**, **HTML Report**, **ส่งออกเพิ่มเติม ▾** (SARIF / JSON / Markdown), **ออกใบรับรองความปลอดภัย (PDF Certificate)**' },
      ] },
      { t: 'h', id: 'sec-tools', text: 'เครื่องมือขั้นสูง' },
      { t: 'ui', items: [
        { b: '1. Shift-Left Spec', k: 'tab', d: 'วาง SRS / Swagger / OpenAPI ให้ AI หาจุดเสี่ยงตั้งแต่ขั้นออกแบบ (**โหลดตัวอย่าง Spec**)' },
        { b: '2. Auth Matrix', k: 'tab', d: 'ทดสอบสิทธิ์: ใส่ Staging URL, รายการ Endpoint พร้อม Role ที่อนุญาต (หรือ **ดึงจาก API Collection**) และ Token ของ Admin / User A / User B (ตรวจ IDOR) / Token หลัง Logout' },
        { b: '3. ZAP Traffic', k: 'tab', d: 'ดูทราฟฟิกที่ผ่าน OWASP ZAP Proxy ของ Target URL' },
        { b: 'จำ Token ในเซสชัน / ล้าง Token', d: 'จำ Token ที่ใส่ไว้ระหว่างใช้งาน (ไม่บันทึกถาวร)' },
        { b: 'Local Backend / Local Frontend / example.com', d: 'ทางลัดเติม URL ตัวอย่าง' },
        { b: 'CI/CD Gate', d: 'ดูผลแบบ Gate สำหรับ Pipeline' },
        { b: 'ประวัติการสแกน (n)', d: 'ผลสแกนเก่า — **สแกนซ้ำ** หรือ **กลับไปดูผลสแกนปัจจุบัน**' },
        { b: 'แปลไทยทั้งหมด / ต้นฉบับ EN', d: 'แปลคำอธิบายช่องโหว่เป็นภาษาไทย' },
        { b: 'ส่ง Issue', d: 'ส่งช่องโหว่เป็น Issue ไป Jira / GitHub / Slack / Teams' },
        { b: 'วิธีใช้งาน (Info)', d: 'คู่มือ 4 โหมด, 4 มาตรฐาน, การสแกนหลัง Login และการออกรายงาน' },
        { b: 'ล้างผลลัพธ์ปัจจุบัน', k: 'danger', d: 'ล้างผลบนหน้าจอ' },
      ] },
      { t: 'callout', kind: 'warn', text: 'ถ้าเป้าหมายเป็น Production ระบบจะเตือนก่อนยิง Active Scan — เลือก **สลับใช้ ZAP Baseline (ปลอดภัยกว่า)** หรือ **ยกเลิก** / ยิงจริงเฉพาะเมื่อได้รับอนุญาตแล้วเท่านั้น' },
    ]
  },

  // ───────────────────────────── Release & Ops Hub ─────────────────────────────
  {
    id: 'release-hub', group: 'quality', title: 'Release & Ops Hub', icon: '⛳',
    blocks: [
      { t: 'lead', text: 'รวมผลจากทุกเมนูเพื่อตัดสินใจ Go / No-Go ก่อนปล่อยระบบ ติดตาม Traceability ส่ง Issue และดูต้นทุน AI' },
      { t: 'engines', items: [
        { name: 'Platform Intelligence', file: 'platform_intelligence.py', text: 'Go/No-Go Engine, Traceability, Change Impact และ Issue Sync' },
      ] },
      { t: 'steps', items: [
        { title: 'แท็บ 1. Release Go / No-Go', text: 'คะแนนความพร้อมจากผลตรวจเอกสาร ผลรัน Automation และ Security — กด **ดาวน์โหลด Release Sign-Off (HTML/PDF)** เพื่อลงนาม' },
        { title: 'แท็บ 2. Traceability & Impact', text: '"Requirement Traceability Matrix" (Req ID → API ที่เกี่ยวข้อง → Security Findings → สถานะ) และ "Requirement Change Impact Analysis": พิมพ์การเปลี่ยนแปลง เช่น "เพิ่มการอัปโหลดสลิป" เพื่อดูหน้าจอ / API / Test Case ที่กระทบ' },
        { title: 'แท็บ 3. Issue Tracker Sync', text: 'เลือก "ปลายทาง (Provider)" Jira / GitHub / Slack / Teams, "ความรุนแรง", "หัวข้อ Issue", "ตำแหน่งเป้าหมาย", "รายละเอียด", "แนวทางแก้ไข" → **Preview Payload** → **ส่งเข้า …**' },
        { title: 'แท็บ 4. AI Observability & Jobs', text: 'ดูงานเบื้องหลังและต้นทุน AI — "Smart Model Router" ใส่จำนวนตัวอักษร Input แล้วกด **คำนวณโมเดล** เพื่อดูโมเดลที่คุ้มที่สุด' },
      ] },
      { t: 'ui', items: [
        { b: 'รีเฟรชข้อมูล', d: 'โหลดข้อมูลทุกแท็บใหม่' },
        { b: 'ดาวน์โหลด Release Sign-Off', d: 'เอกสารสรุปการตัดสินใจปล่อยระบบ' },
        { b: 'Preview Payload', d: 'ดูข้อมูลที่จะส่งก่อนส่ง Issue จริง' },
        { b: 'ส่งเข้า <Provider>', d: 'ส่ง Issue' },
        { b: 'คำนวณโมเดล', d: 'แนะนำโมเดล AI ตามขนาดงาน' },
      ] },
    ]
  },

  // ───────────────────────────── QA Research ─────────────────────────────
  {
    id: 'qa-research', group: 'quality', title: 'QA Research', icon: '⌕', agentView: 'qa_research',
    blocks: [
      { t: 'lead', text: 'ถาม-ตอบเชิงลึกจากเอกสาร Requirement และผลงานของทุก Agent ในโครงการ พร้อมแหล่งอ้างอิงที่คลิกดูต้นฉบับได้ ถามด้วยเสียงได้' },
      { t: 'agent', view: 'qa_research' },
      { t: 'table', head: ['Research Lens', 'ใช้เมื่อ'], rows: [
        ['Deep QA Research', 'สังเคราะห์ข้อมูลจากเอกสารทุกแหล่งและ Cross-Agent พร้อมแหล่งอ้างอิง'],
        ['Gap & Risk Audit', 'เปรียบเทียบ Requirement, Test Case และผล QA Consult หาจุดขัดแย้ง'],
        ['Test Scenarios', 'สร้าง Positive / Negative / Boundary Test Cases จาก Business Rules'],
        ['Change Impact', 'ประเมินผลกระทบต่อหน้าจอ, API และ Test Case เมื่อมีการแก้ไข'],
        ['Quick Lookup', 'คำตอบสั้นเป็นตารางหรือรายการ พร้อมชื่อเอกสารอ้างอิง'],
      ] },
      { t: 'steps', items: [
        { title: 'ตรวจดัชนี', text: 'แถบ "ดัชนีฐานความรู้" แสดงจำนวนเอกสาร · Reqs · Audits — กด **อัปเดตดัชนีเอกสาร** หลังเพิ่มเอกสารใหม่' },
        { title: 'เลือก Lens', text: 'เลือกโหมดให้ตรงกับงาน' },
        { title: 'จำกัดเอกสาร (ทางเลือก)', text: 'กด **ดูทั้งหมด** แล้วติ๊กเอกสาร (**เลือกทั้งหมด** / **ล้าง**) หรือกด **จำกัดการค้นหาเฉพาะไฟล์นี้** จากแหล่งอ้างอิง' },
        { title: 'ถามคำถาม', text: 'พิมพ์ หรือกด 🎤 **ป้อนคำถามด้วยเสียง** (สลับภาษาไทย / อังกฤษได้) แล้วกด **ค้นคว้า**' },
        { title: 'ใช้คำตอบต่อ', text: '**ส่งไปสร้างเอกสาร** (QA Doc Creation), **ส่งต่อไปวางแผน Automate** (QA Test Automation), **เปิดผัง QA Diagram**, **เปิดผลตรวจ QA Consult**, **คัดลอก**' },
        { title: 'ส่งออก', text: 'กด **ส่งออก .md** เพื่อเก็บบทสนทนา' },
      ] },
      { t: 'ui', items: [
        { b: 'อัปเดตดัชนีเอกสาร', d: 'สร้างดัชนีค้นหาใหม่' },
        { b: 'หยุด', d: 'หยุดคำตอบที่กำลังสร้าง' },
        { b: 'ลองส่งคำถามนี้อีกครั้ง', d: 'ถามซ้ำเมื่อผิดพลาด' },
        { b: 'กู้คืนประวัติที่ล้างไป', d: 'นำบทสนทนาที่ล้างกลับมา' },
        { b: 'ไปอัปโหลดเอกสารที่ Knowledge Base', d: 'เมื่อโครงการยังไม่มีเอกสาร' },
      ] },
      { t: 'callout', kind: 'tip', text: 'ใช้ Lens "Change Impact" ทุกครั้งที่มี Change Request เพื่อดูว่าต้องแก้เอกสารหรือ Regression Test จุดใดบ้าง' },
    ]
  },
];
