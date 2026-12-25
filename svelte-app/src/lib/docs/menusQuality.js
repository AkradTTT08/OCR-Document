// Spectra QA Doc — Discovery & Docs and Quality & Testing User Manuals (step-by-step, real UI labels).

export const DISCOVERY_SECTIONS = [
  // ───────────────────────────── QA Consult ─────────────────────────────
  {
    id: 'qa-consult', group: 'discovery', title: 'QA Consult', icon: 'scale', agentView: 'qa_consult',
    summary: 'ตรวจคุณภาพเอกสารเทียบ Knowledge Base หา Findings รายหน้า และประเมิน Exit Criteria Gate',
    tags: ['qa consult', 'audit', 'findings', 'scan group', 'exit criteria', 'gap analysis', 'ดร.ปรีชา'],
    blocks: [
      { t: 'lead', text: 'คู่มือการใช้งาน **QA Consult** สำหรับตรวจคุณภาพเอกสารโครงการ (SRS, Test Case, UAT, TOR, SDD ฯลฯ) เทียบกับ Knowledge Base เพื่อค้นหาข้อบกพร่องรายหน้า ประเมินเกณฑ์ **Exit Criteria Review Gate** ส่งแก้ไขอัตโนมัติใน QA Document Creation และส่งรายงานผลทางอีเมล' },
      { t: 'agent', view: 'qa_consult' },
      { t: 'engines', items: [
        { name: 'QAConsultAgent', file: 'orchestrator/agents.py', text: 'ตรวจเอกสารหลายขั้น (Multi-stage) แบบ Streaming เทียบ Knowledge Base และ Golden Data' },
        { name: 'Exit Criteria Gate', file: 'routes/exit_criteria.py', text: 'ประเมินเกณฑ์ผ่านรายข้อตามระดับความรุนแรง (Mandatory / KPI / Severity)' },
      ] },

      { t: 'h', id: 'consult-entry', text: 'ทางเข้าเมนู & เงื่อนไขก่อนเริ่ม' },
      { t: 'list', items: [
        '**ทางเข้า:** แถบเมนูซ้ายหมวด **Discovery & Docs → QA Consult** (ดร.ปรีชา เกณฑ์ประจักษ์) หรือกดปุ่ม **ส่งตรวจ QA** จากประวัติเอกสารในเมนู **QA Document Creation** หรือกด **เปิด QA Consult ↗** จากการ์ด Ecosystem ใน **QA Test Automation**',
        '**สิทธิ์ผู้ใช้งาน (Role):** ใช้ได้ทั้ง **User** และ **Admin** ที่มีสิทธิ์เมนู `qa_consult` และสิทธิ์เข้าถึงโครงการนั้น',
        '**เงื่อนไขก่อนเริ่ม:** ต้องเลือกโครงการที่หน้า **เลือกโครงการ** ก่อน หากต้องการตรวจเทียบความสอดคล้องควรอัปโหลดเอกสารอ้างอิงหลัก (เช่น SRS / Golden Data) ใน **Knowledge Base** และตั้งเกณฑ์ใน **Exit Criteria** ไว้ล่วงหน้า',
      ] },
      { t: 'media', src: '/docs/screenshots/qa-consult.png', alt: 'หน้าจอ QA Consult แสดงกลุ่มการตรวจสอบและพื้นที่อัปโหลดเอกสาร', caption: 'หน้าจอจริง QA Consult — เลือกกลุ่มการตรวจสอบ (Scan Group) อัปโหลดเอกสาร และดูผล QA Audit Findings & Exit Criteria Gate', badge: 'หน้าจอจริง • QA Consult' },

      { t: 'h', id: 'consult-group', text: 'ขั้นตอนที่ 1 — เลือกโครงการและสร้าง Scan Group' },
      { t: 'steps', items: [
        { title: 'เลือกโครงการ', text: 'เมื่อเข้าเมนูระบบจะแสดงหน้า **เลือกโครงการ** ให้คลิกการ์ดโครงการที่ต้องการ (กด **ย้อนกลับไปหน้าเลือกโครงการ** ได้ตลอดเวลา)' },
        { title: 'เลือกกลุ่มเดิม หรือกด "สร้างกลุ่มใหม่"', text: 'หน้า **QA Consult — เลือกกลุ่มการตรวจสอบ (Scan Group)** แสดงกลุ่มที่มีอยู่และตาราง **ประวัติการตรวจสอบล่าสุดในโครงการนี้** — คลิกการ์ดกลุ่มเดิมเพื่อสแกนรอบใหม่ หรือกด **สร้างกลุ่มใหม่**' },
        { title: 'กรอกข้อมูลกลุ่มและเช็กเกณฑ์ Exit Criteria', text: 'กรอก **ชื่อการตรวจสอบ (Group Name)*** เช่น `ตรวจเอกสาร UAT รอบที่ 1` และเลือก **ประเภทเอกสารหลัก (Group Type)** ระบบจะแสดงแถบสถานะว่ากลุ่มนี้เชื่อมโยงกับเกณฑ์ Exit Criteria ชุดใดโดยอัตโนมัติ' },
        { title: 'กด "บันทึกกลุ่มและเข้าสู่หน้าสแกน →"', text: 'ระบบจะพาเข้าสู่หน้าอัปโหลดเอกสารของกลุ่มนั้นทันที' },
      ] },

      { t: 'h', id: 'consult-upload', text: 'ขั้นตอนที่ 2 — อัปโหลดเอกสารและตั้งค่าการตรวจสอบ' },
      { t: 'steps', items: [
        { title: '1. อัปโหลดไฟล์เอกสาร (ฝั่งซ้าย)', text: 'ลากไฟล์มาวางในกล่อง Drop Zone หรือคลิกเลือกไฟล์จากเครื่อง — รองรับ `.pdf`, `.xlsx`, `.xls`, `.xlsm`, `.csv`, `.md`, `.txt` (กดปุ่ม **✕ ลบไฟล์** หากต้องการเปลี่ยนไฟล์)' },
        { title: '2. ตั้งค่าประเภทเอกสาร (Document Type)', text: 'เลือกได้มากกว่า 1 ประเภทเพื่อให้ AI ตรวจตรงตาม Flow มาตรฐาน หรือปล่อยว่าง (หรือกด **ล้างค่า (ให้ AI ตรวจสอบอัตโนมัติ)**) เพื่อให้ AI วิเคราะห์ประเภทและดึงเอกสาร MD ในโครงการมา Cross-check เอง' },
        { title: '3. เลือกทักษะ AI (AI Skill — ไม่บังคับ)', text: 'ติ๊กเลือก Skill ตรวจเอกสารที่สร้างไว้ในเมนู **AI Skills** เพื่อคุมเกณฑ์การตรวจเพิ่มเติม' },
        { title: '4. ระบุอีเมลผู้รับผลการตรวจสอบ', text: 'พิมพ์อีเมลแล้วกด `Enter` หรือปุ่ม **+** ระบบจะจดจำอีเมลที่เคยใช้ไว้ด้านล่าง (คลิกชิปอีเมล หรือกด **+ เพิ่มทั้งหมด** ได้ทันที)' },
        { title: '5. กด "เริ่มตรวจสอบเอกสาร"', text: 'ระบบแสดงความคืบหน้า 4 ระยะ (1. อ่านหน้าเอกสาร → 2. เทียบฐานความรู้โครงการ → 3. AI วิเคราะห์ข้อบกพร่อง → 4. ตรวจเกณฑ์ Exit Criteria) สามารถกด **หยุดการสแกนเอกสาร** ได้ระหว่างรัน' },
      ] },

      { t: 'h', id: 'consult-result', text: 'ขั้นตอนที่ 3 — อ่านผลวิเคราะห์ โฟกัสรายหน้า และส่งแก้ไขต่อ' },
      { t: 'steps', items: [
        { title: 'ใช้แถบ "นำทางด่วน"', text: 'หน้า **ผลการวิเคราะห์ QA & Exit Criteria Review Gate** มีปุ่มลัดไปยัง 4 ส่วนหลัก: **โฟกัสรายหน้า & ไฮไลต์จุดผิดพลาด**, **📊 QA Audit Findings**, **📋 Exit Criteria Gate (%)**, และ **📝 Spectra QA Consult Report**' },
        { title: 'ตรวจจุดผิดพลาดรายหน้า (Document Inspector)', text: 'ในตาราง **QA Audit Findings** คลิกปุ่มเลขหน้า (เช่น `หน้า 3`) เพื่อกระโดดไปยังหน้าเอกสารจริงพร้อมไฮไลต์ตำแหน่งที่พบปัญหาใน **Document Inspector**' },
        { title: 'ตรวจผล Exit Criteria Gate และประเมินใหม่', text: 'สลับแท็บเกณฑ์ (**ทั้งหมด (All Criteria)** / เกณฑ์กลาง / เกณฑ์เฉพาะประเภท) ดูคะแนนสมบูรณ์ PASS / FAIL / N/A — หาก Admin เพิ่งแก้เกณฑ์ กด **🔄 ประเมินเกณฑ์ใหม่** ได้โดยไม่ต้องอัปโหลดไฟล์ซ้ำ' },
        { title: 'อ่านหรือคัดลอกรายงานฉบับเต็ม', text: 'ในกล่อง **Spectra QA Consult Report** กด **ดูข้อความดิบ (Raw)** / **มุมมองอ่านง่าย**, **คัดลอกรายงาน**, หรือ **ดาวน์โหลด Excel** (กรณีมีไฟล์สรุป)' },
        { title: 'ส่งต่อแก้ไขหรือส่งอีเมล', text: 'กด **ส่งแก้ไขใน QA Doc Creation (n ข้อ)** (หรือ **🔄 ส่งแก้ไขตามเกณฑ์ Gate**) เพื่อส่งข้อบกพร่องเข้าโหมด Auto Refine หรือกด **ส่งรายงานเข้าอีเมล** เพื่อส่งรายงานให้ผู้รับที่กำหนด' },
      ] },

      { t: 'h', id: 'consult-fields', text: 'คู่มืออธิบายทุก Field / ปุ่ม / ตัวเลือก' },
      { t: 'table', head: ['Field / ปุ่ม / แถบเครื่องมือ', 'ประเภท / ค่าที่รับ', 'หน้าที่และผลลัพธ์'], rows: [
        ['ชื่อการตรวจสอบ (Group Name) *', 'Text Input (บังคับ)', 'ตั้งชื่อกลุ่มสแกนเพื่อรวมเอกสารหลายรอบไว้เปรียบเทียบกัน'],
        ['ประเภทเอกสารหลัก (Group Type)', 'Dropdown (SRS, Test Case, UAT ฯลฯ)', 'กำหนดประเภทหลักของกลุ่มและผูกกับเกณฑ์ Exit Criteria อัตโนมัติ'],
        ['อัปโหลดไฟล์เอกสาร (Drop Zone)', 'File Upload (.pdf, .xlsx, .xls, .md, .txt)', 'เลือกเอกสารที่ต้องการตรวจ 1 ไฟล์ต่อรอบสแกน'],
        ['ประเภทเอกสาร (Document Type)', 'Multi-select Dropdown (Optional)', 'ระบุ Flow มาตรฐานที่ต้องการตรวจ หรือปล่อยว่างให้ AI ตรวจจับอัตโนมัติ'],
        ['เทียบกับ Requirement จากเอกสาร', 'Checkbox (แสดงเมื่อโครงการมีเอกสารอ้างอิงมากกว่า 1 ฉบับ)', 'เลือกว่าจะเทียบ SRS กับ Requirement ของฉบับไหน ระบบติ๊กฉบับโมดูลเดียวกันให้จากชื่อไฟล์ ถ้าจับคู่ไม่ได้จะเลือกทุกฉบับ ยิ่งเลือกมากยิ่งใช้ค่า AI มาก'],
        ['ทักษะ AI (AI Skill)', 'Multi-select Dropdown (Optional)', 'เพิ่มกฎ/แนวทางตรวจเฉพาะทางจากเมนู AI Skills'],
        ['อีเมลผู้รับผลการตรวจสอบ', 'Combobox + Email Tags (บังคับอย่างน้อย 1)', 'กำหนดผู้รับรายงานผล พร้อมประวัติอีเมลที่จำไว้และปุ่ม + เพิ่มทั้งหมด'],
        ['เริ่มตรวจสอบเอกสาร', 'Primary Button', 'เริ่มรัน Multi-stage Audit พร้อมตัวจับเวลาและปุ่ม หยุดการสแกนเอกสาร'],
        ['ส่งแก้ไขใน QA Doc Creation (n ข้อ)', 'Action Button (Auto Refine)', 'ส่ง Findings และข้อเกณฑ์ที่ FAIL ไปให้ QA Document Creation ผ่าตัดแก้ไขเอกสาร'],
        ['แสดง Modal Animation', 'Outline Button', 'เปิดหน้าต่างสรุปผล Exit Criteria Gate แบบ Visual Card อีกครั้ง'],
        ['🔄 ประเมินเกณฑ์ใหม่', 'Action Button', 'คำนวณผล Exit Criteria Gate ใหม่เทียบกับเกณฑ์ล่าสุดโดยไม่ต้องอัปโหลดไฟล์ใหม่'],
        ['ส่งรายงานเข้าอีเมล', 'Primary Button', 'ส่งรายงานผลวิเคราะห์ไปยังรายการอีเมลที่ระบุ (เปลี่ยนเป็น ส่งแล้ว เมื่อสำเร็จ)'],
        ['เริ่มใหม่ / เปลี่ยนกลุ่ม', 'Navigation Buttons', 'อัปโหลดเอกสารฉบับใหม่ในกลุ่มเดิม หรือย้อนกลับไปเลือก/สร้าง Scan Group อื่น'],
        ['ดูรายงาน / ลบกลุ่มนี้', 'History & Danger Buttons', 'เปิดรายงานรอบย้อนหลัง หรือลบ Scan Group พร้อมประวัติทั้งหมดในกลุ่มอย่างถาวร'],
      ] },

      { t: 'h', id: 'consult-next', text: 'ผลลัพธ์ การเชื่อมต่อไปเมนูถัดไป และข้อควรระวัง' },
      { t: 'list', items: [
        '**ผลลัพธ์:** ตาราง QA Audit Findings รายหน้า, ผลประเมิน Exit Criteria Gate พร้อม % ความสมบูรณ์, ภาพไฮไลต์ใน Document Inspector, รายงาน Markdown/Excel และอีเมลแจ้งผล',
        '**เชื่อมต่อเมนูถัดไป:** กด **ส่งแก้ไขใน QA Doc Creation** เพื่อแก้เอกสารอัตโนมัติ หรือเมื่อเอกสารผ่านเกณฑ์แล้วให้บันทึกเข้า **Knowledge Base** เพื่อใช้ต่อใน **QA Analysis Diagram** และ **QA Test Automation**',
      ] },
      { t: 'callout', kind: 'tip', text: 'ส่งเอกสารฉบับแก้ไขเข้า **Scan Group เดิม** เสมอ เพื่อให้ AI เปรียบเทียบกับรอบก่อนหน้าและยืนยันว่าประเด็น Critical / High เดิมได้รับการแก้ไขครบถ้วนแล้ว' },
    ]
  },

  // ───────────────────────────── QA Document Creation ─────────────────────────────
  {
    id: 'qa-doc-creation', group: 'discovery', title: 'QA Document Creation', icon: 'file-text', agentView: 'qa_doc_creation',
    summary: 'สร้างเอกสาร Test Case, SRS, UAT จาก Requirement พร้อมโหมด Auto Refine และส่งออก Excel/PDF',
    tags: ['doc creation', 'srs', 'test case', 'uat', 'excel', 'pdf', 'auto refine', 'ดร.อักษรา'],
    blocks: [
      { t: 'lead', text: 'คู่มือการใช้งาน **QA Document Creation** สำหรับให้ AI สร้างเอกสารมาตรฐาน QA (Test Case, SRS, SDD, TOR/SOW, UAT, User Manual ฯลฯ รวม 16 ประเภท) จาก Knowledge Base ของโครงการ พร้อมโหมด **Auto Refine** สำหรับผ่าตัดแก้เอกสารตามผลตรวจ QA Consult และรับเงื่อนไขที่ขาดจาก QA Automation Phase 2' },
      { t: 'agent', view: 'qa_doc_creation' },
      { t: 'engines', items: [
        { name: 'Agent 6 — Doc Creator', file: 'agent_6_doc_creator.py', text: 'สร้างเอกสาร PDF/Markdown และผ่าตัดแก้ไขเฉพาะจุด (Surgical Refinement)' },
        { name: 'Test Case Generator', file: 'testcase_generator.py', text: 'สร้างไฟล์ Excel (.xlsx) แยกแผ่นงานตามเมนู SRS พร้อมคุมงบประมาณ' },
      ] },

      { t: 'h', id: 'doc-entry', text: 'ทางเข้าเมนู & เงื่อนไขก่อนเริ่ม' },
      { t: 'list', items: [
        '**ทางเข้า:** แถบเมนูซ้ายหมวด **Discovery & Docs → QA Document Creation** (ดร.อักษรา เอกสารพิสุทธิ์) หรือถูกส่งต่ออัตโนมัติเมื่อกด **ส่งแก้ไขใน QA Doc Creation** จาก **QA Consult** / **ส่งไปสร้าง Test Case ฉบับใหม่ →** จาก **QA Test Automation (Phase 1–2)** / **ส่งไปสร้างเอกสาร** จาก **QA Research**',
        '**สิทธิ์ผู้ใช้งาน (Role):** ใช้ได้ทั้ง **User** และ **Admin** ที่มีสิทธิ์เมนู `qa_doc_creation` และสิทธิ์เข้าถึงโครงการนั้น',
        '**เงื่อนไขก่อนเริ่ม:** เลือกโครงการและควรมีเอกสารตั้งต้น (เช่น SRS, TOR หรือ Golden Data) อยู่ใน **Knowledge Base** ของโครงการอย่างน้อย 1 ไฟล์ (ระบบจะแสดงจำนวนไฟล์ `KB n ไฟล์` บนแถบด้านบน)',
      ] },
      { t: 'media', src: '/docs/screenshots/qa-doc-creation.png', alt: 'หน้าจอ QA Document Creation แสดงฟอร์มสร้างเอกสารและตารางประวัติ', caption: 'หน้าจอจริง QA Document Creation — ฟอร์มสร้างเอกสาร ตัวเลือกเสริม (Skill / KB / Prompt) และตารางประวัติการสร้างเอกสาร', badge: 'หน้าจอจริง • QA Document Creation' },

      { t: 'h', id: 'doc-create', text: 'ขั้นตอนที่ 1 — กรอกฟอร์มและสร้างเอกสารใหม่' },
      { t: 'steps', items: [
        { title: 'เลือกโครงการ', text: 'เลือกโครงการที่ต้องการทำงาน (กด **ย้อนกลับไปหน้าเลือกโครงการ** เพื่อสลับโครงการ และระบบจะจำ Draft ที่กรอกค้างไว้แยกตามโครงการ)' },
        { title: 'ระบุ "ชื่อเอกสาร (Document Name)"', text: 'ตั้งชื่อเอกสารที่ไม่ซ้ำกับรายการเดิมในโครงการ เช่น `System Test Case Suite v1.0` (หากชื่อซ้ำระบบจะแจ้งเตือนให้เติมเวอร์ชัน เช่น `v2`)' },
        { title: 'เลือก "ประเภทเอกสารที่ต้องการสร้าง (Document Type)"', text: 'เลือกจาก 16 ประเภท เช่น `Test Case` (ส่งออกเป็น **Excel .xlsx แยกตามเมนู SRS**), `SRS`, `SDD`, `TOR/SOW`, `UAT`, `User Manual`, `Admin Manual`, `QA Report` ฯลฯ (ส่งออกเป็น **PDF + Markdown**)' },
        { title: 'ตั้งค่า "ตัวเลือกเสริม" (ไม่บังคับ)', text: 'คลิกแถบ **ตัวเลือกเสริม (AI Skill Template · เอกสารอ้างอิง · Prompt เพิ่มเติม)** เพื่อเลือก **AI Skill** คุมหัวข้อ, เลือกเฉพาะไฟล์ใน **อ้างอิงเอกสารในระบบ (Reference Documents)** (ถ้าไม่เลือก AI จะอ่านทุกไฟล์ในโครงการ), หรือพิมพ์ **คำสั่งหรือ Prompt เพิ่มเติม**' },
        { title: 'กด "สร้างเอกสาร (Generate Document)"', text: 'งานจะเข้าคิวในตาราง **ประวัติการสร้างเอกสาร (Generation History)** พร้อมแถบความคืบหน้า `%` แบบ Real-time (กด **ยกเลิก** ได้ระหว่างกำลังสร้าง)' },
      ] },

      { t: 'h', id: 'doc-refine', text: 'ขั้นตอนที่ 2 — โหมดปรับปรุงเอกสาร (Auto Refine & Phase 2 Handoff)' },
      { t: 'steps', items: [
        { title: 'เข้าโหมด Auto Refine', text: 'เมื่อถูกส่งมาจาก **QA Consult** หรือกดปุ่ม **ไม่ผ่าน (n ข้อ) ดูรายละเอียดและส่งแก้** ในตารางประวัติ แล้วกดส่งเข้าโหมดปรับปรุง ด้านบนฟอร์มจะแสดงแบนเนอร์ **โหมดปรับปรุงเอกสารตามผลตรวจ QA Consult (ล็อกคำสั่งแก้ไขอัตโนมัติ)**' },
        { title: 'ตรวจสอบรายการประเด็นที่ล็อกไว้', text: 'กด **ดูประเด็นข้อผิดพลาด (n ข้อ)** เพื่อกางดูรายการ Findings ที่ระบบล็อกให้ AI แก้ไข 100% (หากมาจาก QA Automation Phase 2 จะแสดงป้าย **สร้าง Test Case ฉบับใหม่ + เงื่อนไขที่เลือกจาก QA Automation Phase 2** และล็อกไฟล์ SRS อ้างอิงให้อัตโนมัติ)' },
        { title: 'ปรับชื่อเอกสาร/คำสั่งเสริม แล้วกด "ปรับปรุงและสร้างเอกสารใหม่ (Regenerate & Fix)"', text: 'พิมพ์คำสั่งเสริมในช่อง Prompt ได้โดยไม่กระทบรายการที่ล็อกไว้ หรือกด **ยกเลิกโหมดนี้** หากต้องการกลับไปสร้างเอกสารใหม่ตามปกติ' },
      ] },

      { t: 'h', id: 'doc-history', text: 'ขั้นตอนที่ 3 — ดาวน์โหลด ส่งตรวจ QA และบันทึกเข้า Knowledge Base' },
      { t: 'steps', items: [
        { title: 'ค้นหาและกรองประวัติ', text: 'ใช้ช่องค้นหา **ค้นหาชื่อเอกสาร / ประเภท...** หรือชิปตัวกรอง **ทั้งหมด / ผ่าน / ไม่ผ่าน/ข้อสังเกต / ยังไม่ตรวจ** (กด **พับฟอร์มเพื่อดูประวัติ** เพื่อขยายพื้นที่ตาราง)' },
        { title: 'ดาวน์โหลดเอกสาร', text: 'เมื่อสถานะเป็น **เสร็จสมบูรณ์** กดปุ่ม **Excel** (สำหรับ Test Case) หรือ **PDF** (สำหรับเอกสารประเภทอื่น)' },
        { title: 'กด "ส่งตรวจ QA"', text: 'ส่งเอกสารที่สร้างเสร็จไปตรวจคุณภาพใน **QA Consult** โดยตรง ผลตรวจจะอัปเดตกลับมาที่คอลัมน์ **ผลการตรวจ QA** (ผ่าน + %, ไม่ผ่าน n ข้อ, หรือ ข้อสังเกต n ข้อ)' },
        { title: 'กด "บันทึกเข้า KB"', text: 'เปิดหน้าต่าง **บันทึกเอกสารเข้า Project Knowledge Base** ตั้งชื่อไฟล์, เลือกโครงการ, หมวดหมู่เอกสาร และสวิตช์ **กำหนดเป็น Golden Data** แล้วกด **บันทึกเข้า Project**' },
      ] },

      { t: 'h', id: 'doc-fields', text: 'คู่มืออธิบายทุก Field / ปุ่ม / ตัวเลือก' },
      { t: 'table', head: ['Field / ปุ่ม / แถบเครื่องมือ', 'ประเภท / ค่าที่รับ', 'หน้าที่และผลลัพธ์'], rows: [
        ['ชื่อเอกสาร (Document Name)', 'Text Input (บังคับ, ห้ามซ้ำในโครงการ)', 'ตั้งชื่อเอกสารที่จะสร้างและใช้เป็นชื่อไฟล์ดาวน์โหลด'],
        ['ประเภทเอกสารที่ต้องการสร้าง', 'Dropdown (16 ประเภท)', 'กำหนดโครงสร้างเอกสารและรูปแบบไฟล์ออก (Test Case = `.xlsx`, อื่นๆ = `.pdf` + `.md`)'],
        ['อ้างอิง AI Skill / Template', 'Multi-select Dropdown (Optional)', 'บังคับโครงสร้างหัวข้อและสไตล์ตาม Skill (ไม่เลือก = ใช้ Auto Standard + Exit Criteria)'],
        ['อ้างอิงเอกสารในระบบ (Reference Documents)', 'Multi-select Dropdown (Optional)', 'จำกัดไฟล์ KB ที่ให้ AI อ่าน (เว้นว่าง = อ่านทั้งโครงการ โดยให้ความสำคัญกับ Golden Data/SRS)'],
        ['คำสั่งหรือ Prompt เพิ่มเติม', 'Textarea (Optional)', 'ระบุขอบเขตหรือเคสพิเศษที่ต้องการเน้น พร้อมปุ่ม ล้างข้อความเพิ่มเติม'],
        ['สร้างเอกสาร / ปรับปรุงและสร้างเอกสารใหม่', 'Primary Button', 'เริ่มสร้างเอกสารเบื้องหลัง หรือผ่าตัดแก้เอกสารเดิมในโหมด Auto Refine'],
        ['พับฟอร์มเพื่อดูประวัติ / เปิดฟอร์มสร้างเอกสาร', 'Toggle Button', 'ย่อหรือขยายส่วนฟอร์มเพื่อดูตารางประวัติได้เต็มหน้าจอ'],
        ['ทั้งหมด / ผ่าน / ไม่ผ่าน/ข้อสังเกต / ยังไม่ตรวจ', 'Filter Chips', 'กรองรายการในตารางประวัติตามสถานะผลการตรวจ QA Consult'],
        ['Excel / PDF', 'Download Button', 'ดาวน์โหลดไฟล์เอกสารที่สร้างเสร็จแล้ว'],
        ['ส่งตรวจ QA', 'Action Button', 'ส่งไฟล์เข้าตรวจใน QA Consult ทันทีโดยไม่ต้องดาวน์โหลดแล้วอัปโหลดใหม่'],
        ['บันทึกเข้า KB (และสวิตช์ Golden Data)', 'Modal Action + Toggle Switch', 'นำเอกสารเข้าคลัง Knowledge Base เพื่อให้ Agent อื่นใช้อ้างอิง (มีคำเตือนหากตั้ง Golden Data ก่อนผ่าน QA)'],
        ['ดูสาเหตุ / ลองใหม่ / ยกเลิก / ลบ', 'Recovery & Danger Buttons', 'ดูข้อความ Error เมื่อสร้างล้มเหลว, นำค่ากลับเข้าฟอร์มลองใหม่, ยกเลิกงานที่กำลังรัน หรือลบประวัติ'],
      ] },

      { t: 'h', id: 'doc-next', text: 'ผลลัพธ์ การเชื่อมต่อไปเมนูถัดไป และข้อควรระวัง' },
      { t: 'list', items: [
        '**ผลลัพธ์:** ไฟล์ Test Case `.xlsx` แยกแผ่นงานตามเมนู SRS หรือเอกสาร `.pdf` / `.md` มาตรฐาน พร้อมสถานะการตรวจ QA รายฉบับ',
        '**เชื่อมต่อเมนูถัดไป:** กด **ส่งตรวจ QA** → วนแก้ด้วย **Auto Refine** จนได้สถานะ **ผ่าน** → กด **บันทึกเข้า KB** → นำไปซิงค์ใน **QA Test Automation** (ปุ่ม ซิงค์ Test Case) หรือใช้อ้างอิงใน **QA Analysis Diagram**',
      ] },
      { t: 'callout', kind: 'warn', text: 'ควรส่งตรวจใน **QA Consult** ให้ได้สถานะ **ผ่าน (PASSED)** ก่อนเปิดสวิตช์ **กำหนดเป็น Golden Data** ตอนบันทึกเข้า KB เพื่อไม่ให้ข้อมูลที่ยังไม่สมบูรณ์ถูกนำไปใช้อ้างอิงในเอกสารหรือสคริปต์ฉบับถัดไป' },
    ]
  },

  // ───────────────────────────── QA Analysis Diagram ─────────────────────────────
  {
    id: 'qa-analysis-diagram', group: 'discovery', title: 'QA Analysis Diagram', icon: 'git-branch', agentView: 'qa_analysis_diagram',
    summary: 'สร้าง Flowchart, Sequence, Use Case, Traceability Matrix และ Wireframe / High-Fi UI',
    tags: ['diagram', 'mermaid', 'sitemap', 'flowchart', 'sequence', 'wireframe', 'figma', 'stitch', 'ดร.วิศิษฏ์'],
    blocks: [
      { t: 'lead', text: 'คู่มือการใช้งาน **QA Analysis Diagram** สำหรับสังเคราะห์แผนภาพสถาปัตยกรรมและ Flow การทำงานครบ 6 มุมมองจาก Knowledge Base และ API Collection ของโครงการ พร้อม **Interactive Screen Mockup** (Google Stitch / Gemini Live UI, AI Wireframe, Figma Embed, Upload Image) และซิงค์บริบทให้ Agent อื่นในโครงการ' },
      { t: 'agent', view: 'qa_analysis_diagram' },
      { t: 'engines', items: [
        { name: 'Agent 7 — Flow Analyzer', file: 'agent_7_flow_analyzer.py', text: 'สังเคราะห์ Sitemap, Mermaid Diagrams, Screen Mockups, High-Fi UI และ Traceability Matrix' },
      ] },

      { t: 'h', id: 'diagram-entry', text: 'ทางเข้าเมนู & เงื่อนไขก่อนเริ่ม' },
      { t: 'list', items: [
        '**ทางเข้า:** แถบเมนูซ้ายหมวด **Discovery & Docs → QA Analysis Diagram** (ดร.วิศิษฏ์ ผังสถาปัตย์) หรือกด **เปิด QA Diagram ↗** จาก **QA Test Automation** / **เปิดผัง QA Diagram** จากแหล่งอ้างอิงใน **QA Research**',
        '**สิทธิ์ผู้ใช้งาน (Role):** ใช้ได้ทั้ง **User** และ **Admin** ที่มีสิทธิ์เมนู `qa_analysis_diagram` และสิทธิ์เข้าถึงโครงการนั้น',
        '**เงื่อนไขก่อนเริ่ม:** เลือกโครงการที่มีเอกสาร Requirement (SRS / TOR) ใน **Knowledge Base** และหากมี **API Collections** ในโครงการ AI จะดึงมาเชื่อมโยงใน Sequence & Traceability Matrix ด้วย',
      ] },
      { t: 'media', src: '/docs/screenshots/qa-analysis-diagram.png', alt: 'หน้าจอ QA Analysis Diagram แสดง Flow Sitemap, แท็บแผนภาพ และ Screen Mockup', caption: 'หน้าจอจริง QA Analysis Diagram — แถบสรุปสถาปัตยกรรม, 6 แท็บแผนภาพ, Sitemap Tree และ Interactive Screen Mockup', badge: 'หน้าจอจริง • QA Analysis Diagram' },

      { t: 'h', id: 'diagram-gen', text: 'ขั้นตอนที่ 1 — วิเคราะห์และสร้างแผนภาพทั้ง 6 มุมมอง' },
      { t: 'steps', items: [
        { title: 'เลือกโครงการ', text: 'เลือกโครงการที่ต้องการ (หากเคยสร้างไว้แล้วระบบจะโหลดข้อมูลล่าสุดพร้อมเวลา **ซิงค์ล่าสุด** และแถบ **Shared with: QA Doc Creation · QA Consult · QA Research · Playwright Auto**)' },
        { title: 'ใส่คำสั่งเน้นเฉพาะจุด (ไม่บังคับ)', text: 'คลิก **คำสั่งเพิ่มเติม / Specific Focus Instructions (Optional)** แล้วพิมพ์ขอบเขตที่ต้องการเน้น เช่น `เน้น Flow การชำระเงินและ Payment Gateway`' },
        { title: 'กด "วิเคราะห์และสร้าง Diagram ใหม่ (AI Synthesizer)"', text: 'Agent 7 จะอ่านเอกสารคลังข้อมูลและ API ของโครงการ เพื่อสร้างตัวเลขสรุป (`Modules / Menus`, `Screen Mockups`, `Use Cases`, `Requirements`, `QA Traceability Coverage`) และแผนภาพทุกแท็บ' },
        { title: 'สลับดู 6 แท็บแผนภาพ', text: 'คลิกเลือกแท็บ: **Flow Sitemap & Wireframes**, **System Flowchart**, **Use Case Diagram**, **Activity & Process Flow**, **Sequence & Architecture**, และ **Traceability Matrix**' },
        { title: 'ซูม แก้โค้ด Mermaid และส่งออก', text: 'ใช้ปุ่มซูม (`−`, `Fit`, `100%`, `+`) หรือขยายเต็มจอ — หากต้องการปรับผังเอง กด **เปิดแก้ไขโค้ด Mermaid** แก้โค้ดแล้วกด **บันทึกและซิงค์ Agent** (ส่งออกได้ด้วย **Copy Code** และ **Export SVG**)' },
      ] },

      { t: 'h', id: 'diagram-mockup', text: 'ขั้นตอนที่ 2 — ใช้งาน Screen Mockup & High-Fi UI Wireframe' },
      { t: 'steps', items: [
        { title: 'เลือกหน้าจอจาก Sitemap Tree (ฝั่งซ้าย)', text: 'คลิกโหนดเมนูหลักหรือเมนูย่อยใน **Flow Sitemap (เมนูและโครงสร้างหน้า)** เพื่อเปิดหน้าจอจำลองในแผง **Screen Mockup & UI Wireframe** ฝั่งขวา' },
        { title: 'เลือกโหมดแสดงผล Mockup 4 แท็บ', text: '1) **Stitch / Live UI** — เลือก Engine (`Auto`, `Google Stitch MCP เท่านั้น`, `Gemini Live HTML/Tailwind`) ใส่ Design Prompt แล้วกด **สร้าง High-Fi UI** (ใส่ **Stitch Key** หากใช้ Google Stitch) 2) **AI Wireframe** — Prototype ที่กดโต้ตอบได้ทันที 3) **Figma MCP & Embed** — วาง Figma Frame URL + Token แล้วเชื่อมต่อ 4) **Upload Image** — อัปโหลดภาพหน้าจอจริงจากเครื่อง' },
        { title: 'ทดสอบ Responsive & โต้ตอบกับ Prototype', text: 'สลับขนาดหน้าจอ **Desktop / Tablet / Mobile**, กด **เติมข้อมูลตัวอย่าง (Sample Data)**, **รีเซ็ต**, หรือกด **ทดสอบด้วย AI** เพื่อส่งหน้าจอนี้ไปให้ AI Test Agent ทดสอบ' },
        { title: 'ดูโค้ดหรือดาวน์โหลด HTML', text: 'ในแท็บ Stitch / Live UI กด **โค้ด HTML** เพื่อดู/คัดลอกโค้ด HTML+Tailwind หรือกด **.html** เพื่อดาวน์โหลดไฟล์ไปใช้งานต่อ' },
      ] },

      { t: 'h', id: 'diagram-fields', text: 'คู่มืออธิบายทุก Field / ปุ่ม / ตัวเลือก' },
      { t: 'table', head: ['Field / ปุ่ม / แถบเครื่องมือ', 'ประเภท / ค่าที่รับ', 'หน้าที่และผลลัพธ์'], rows: [
        ['วิเคราะห์และสร้าง Diagram ใหม่ (AI Synthesizer)', 'Primary Button', 'สั่ง Agent 7 สังเคราะห์ Sitemap, แผนภาพ Mermaid 4 ชนิด, Wireframes และ Traceability Matrix ใหม่'],
        ['คำสั่งเพิ่มเติม / Specific Focus Instructions', 'Collapsible Textarea', 'ระบุโมดูลหรือ Flow ที่ต้องการให้ AI ลงรายละเอียดเป็นพิเศษ'],
        ['6 แท็บหลัก (Sitemap / Flowchart / Use Case / Activity / Sequence / Matrix)', 'Tab Bar', 'สลับดูผังระบบและตารางเชื่อมโยง Requirement ↔ Screen ↔ Test Case'],
        ['Stitch / Live UI | AI Wireframe | Figma MCP & Embed | Upload Image', 'Mockup Mode Tabs', 'สลับแหล่งที่มาของหน้าจอ Mockup ในแต่ละโหนดของ Sitemap'],
        ['Engine สร้าง UI (Auto / Stitch MCP / Gemini Live HTML)', 'Dropdown', 'เลือกเอนจินสร้างหน้าจอ High-Fi UI และปุ่ม Stitch Key สำหรับใส่ API Key'],
        ['Design Prompt + สร้าง High-Fi UI / สร้างใหม่', 'Text Input + Button', 'สั่งสร้างหรือปรับดีไซน์หน้าจอ High-Fi HTML/Tailwind สำหรับหน้านั้น'],
        ['Desktop / Tablet / Mobile', 'Viewport Switcher', 'จำลองการแสดงผลหน้าจอ Mockup ขนาด Desktop (100%), Tablet (768px), Mobile (375px)'],
        ['เติมข้อมูลตัวอย่าง (Sample Data) / รีเซ็ต', 'Action Buttons', 'เติมข้อมูลจำลองลงในฟอร์มของ AI Wireframe อัตโนมัติ หรือล้างกลับค่าเริ่มต้น'],
        ['ทดสอบด้วย AI', 'Action Button', 'เปิดระบบ AI Test Agent เพื่อทดสอบหน้าจอ Mockup ที่เลือกอยู่'],
        ['โค้ด HTML / .html / Fullscreen', 'Utility Buttons', 'เปิดดู-คัดลอกโค้ด HTML/Tailwind, ดาวน์โหลดไฟล์ `.html`, หรือขยายภาพเต็มจอ'],
        ['เปิดแก้ไขโค้ด Mermaid / บันทึกและซิงค์ Agent', 'Editor Toggle + Save', 'แก้ไขโค้ด Mermaid ด้วยตนเองแล้วซิงค์ผังฉบับใหม่ให้ Agent อื่นใช้อ้างอิง'],
        ['Copy Code / Export SVG / Zoom Controls', 'Diagram Toolbar', 'คัดลอกโค้ด Mermaid, ดาวน์โหลดภาพ `.svg`, หรือย่อ-ขยาย-จัดพอดีจอ (`Fit`)'],
      ] },

      { t: 'h', id: 'diagram-next', text: 'ผลลัพธ์ การเชื่อมต่อไปเมนูถัดไป และข้อควรระวัง' },
      { t: 'list', items: [
        '**ผลลัพธ์:** ผังระบบครบ 6 มุมมอง, ไฟล์ภาพ SVG, โค้ด HTML/Tailwind ของแต่ละหน้าจอ และบริบทสถาปัตยกรรมที่ซิงค์เข้าฐานข้อมูลกลางของโครงการโดยอัตโนมัติ',
        '**เชื่อมต่อเมนูถัดไป:** ข้อมูล Sitemap และ Flowchart จะถูกดึงไปใช้อัตโนมัติใน **QA Test Automation** (โหมด Hybrid), **QA Document Creation**, **QA Consult** และ **QA Research**',
      ] },
      { t: 'callout', kind: 'tip', text: 'แนะนำให้รัน **QA Analysis Diagram** ให้เสร็จก่อนเข้า **QA Test Automation** เพื่อให้โหมด Hybrid และ Phase 2 มีผัง Business Flow และโครงสร้างหน้าจอครบถ้วน' },
    ]
  },
];

export const QUALITY_SECTIONS = [
  // ───────────────────────────── QA Board Card ─────────────────────────────
  {
    id: 'qa-board', group: 'quality', title: 'QA Board Card', icon: 'kanban', agentView: 'qa_board',
    summary: 'เชื่อม Trello / GitHub Issues เก็บการ์ดเข้า RAG และสั่ง AI Test Agent ทดสอบรายใบ',
    tags: ['board', 'trello', 'github', 'kanban', 'sprint', 'card tester', 'rag', 'ดร.กฤตยา'],
    blocks: [
      { t: 'lead', text: 'คู่มือการใช้งาน **QA Board Card** สำหรับเชื่อมต่อบอร์ดงานภายนอก (**Trello Board** หรือ **GitHub Issues**) เข้ากับโครงการ เลือกการ์ดที่เกี่ยวข้องมาเก็บและทำดัชนี **RAG Vector Search** บริหารจัดการผ่าน Kanban Board หรือ QA Execution Table และสั่ง **AI Test Agent** ทดสอบการ์ดแต่ละใบอัตโนมัติ' },
      { t: 'agent', view: 'qa_board' },
      { t: 'engines', items: [
        { name: 'Card Tester', file: 'agent_card_tester.py', text: 'วิเคราะห์รายละเอียดการ์ด จับคู่ Test Case / สคริปต์ และรันทดสอบพร้อมสรุปผล PASSED / FAILED' },
      ] },

      { t: 'h', id: 'board-entry', text: 'ทางเข้าเมนู & เงื่อนไขก่อนเริ่ม' },
      { t: 'list', items: [
        '**ทางเข้า:** แถบเมนูซ้ายหมวด **Quality & Testing → QA Board Card** (ดร.กฤตยา จัดสรรภารกิจ)',
        '**สิทธิ์ผู้ใช้งาน (Role):** ใช้ได้ทั้ง **User** และ **Admin** ที่มีสิทธิ์เมนู `qa_board` และสิทธิ์เข้าถึงโครงการนั้น',
        '**เงื่อนไขก่อนเริ่ม:** เตรียมข้อมูลเชื่อมต่อบอร์ดของโครงการ — สำหรับ **Trello** ใช้ `API Key`, `API Token` และ `Board ID / URL` หรือสำหรับ **GitHub** ใช้ `Personal Access Token`, `Owner` และ `Repository Name`',
      ] },
      { t: 'media', src: '/docs/screenshots/qa-board.png', alt: 'หน้าจอ QA Board Card แสดง Kanban Board และการ์ดในโครงการ & RAG', caption: 'หน้าจอจริง QA Board Card — สลับแท็บบอร์ดสดกับการ์ดในโครงการ & RAG พร้อมตัวกรอง, Agile Story Points และปุ่ม Test Agent', badge: 'หน้าจอจริง • QA Board Card' },

      { t: 'h', id: 'board-connect', text: 'ขั้นตอนที่ 1 — เชื่อมต่อบอร์ด Trello หรือ GitHub' },
      { t: 'steps', items: [
        { title: 'เลือกโครงการและเปิดหน้าต่างตั้งค่า', text: 'เลือกโครงการที่ต้องการ แล้วกดปุ่ม **ตั้งค่าการเชื่อมต่อบอร์ด (Trello / GitHub)** (หรือปุ่ม **ตั้งค่า Board** บนแถบด้านบน)' },
        { title: 'เลือกผู้ให้บริการและกรอก Credentials', text: 'เลือก **Trello** (กรอก API Key, API Token, Board ID/URL) หรือ **GitHub** (กรอก GitHub Token, Owner, Repository)' },
        { title: 'ทดสอบและบันทึกการเชื่อมต่อ', text: 'กดทดสอบการเชื่อมต่อและบันทึก แถบด้านบนจะเปลี่ยนเป็นป้ายสถานะสีเขียวแสดงชื่อบอร์ดที่เชื่อมแล้ว (เช่น `Trello: ...` หรือ `GitHub: owner/repo`)' },
      ] },

      { t: 'h', id: 'board-pick', text: 'ขั้นตอนที่ 2 — คัดเลือกการ์ดจากบอร์ดสดเข้าโครงการ & RAG' },
      { t: 'steps', items: [
        { title: 'เปิดแท็บ "บอร์ด [Trello/GitHub] สด"', text: 'ระบบดึงการ์ดทั้งหมดจากบอร์ดจริงมาแสดงแยกตามคอลัมน์ พร้อมแต้ม Story Points (`pts`) และป้ายกำกับ (Labels)' },
        { title: 'ค้นหาและกรองการ์ด', text: 'พิมพ์ในช่อง **ค้นหาชื่อการ์ด, รหัส, ป้ายกำกับ...** หรือกด **ตัวกรอง** เพื่อกรองตามสมาชิก (Members), ป้ายกำกับ (Labels), ประเภท, สถานะการบันทึก หรือความคืบหน้า (กด **ล้างตัวกรองทั้งหมด** เพื่อรีเซ็ต)' },
        { title: 'เลือกการ์ดและบันทึกเข้า RAG', text: 'ติ๊กช่องสี่เหลี่ยมมุมขวาบนของการ์ดที่ต้องการ หรือกด **เลือกทั้งหมดที่แสดง** จากนั้นกดปุ่ม **บันทึกเข้าโครงการ & RAG (n)** ระบบจะเก็บการ์ดและ Index เข้า Vector Search ทันที' },
      ] },

      { t: 'h', id: 'board-test', text: 'ขั้นตอนที่ 3 — จัดการการ์ดในโครงการ สั่ง Test Agent และคอมเมนต์' },
      { t: 'steps', items: [
        { title: 'สลับไปแท็บ "การ์ดในโครงการ & RAG"', text: 'สลับมุมมองได้ 2 แบบคือ **Kanban Board** (ลากวางย้ายคอลัมน์ได้) และ **QA Execution Table** (ตารางสรุปสถานะคอลัมน์, แต้ม/ความสำคัญ, สถานะ RAG และผลทดสอบ AI Agent)' },
        { title: 'กด "Test Agent" บนการ์ดที่ต้องการ', text: 'ระบบจะสั่ง Card Tester วิเคราะห์และทดสอบการ์ดใบนั้น สถานะจะแสดง `กำลังทดสอบ...` และสรุปผลเป็น **PASSED** หรือ **FAILED**' },
        { title: 'เปิดดูรายละเอียดและตอบกลับ (Card Detail Modal)', text: 'คลิกที่ตัวการ์ดหรือกดปุ่ม **เปิดดู** เพื่ออ่านคำอธิบายเต็ม ดูผลทดสอบ AI Agent เปลี่ยนสถานะคอลัมน์ ยกเลิกการบันทึก หรือพิมพ์คอมเมนต์พร้อมแนบภาพประกอบส่งกลับไปที่บอร์ด' },
        { title: 'ดูสรุปแต้ม Agile', text: 'กดปุ่ม **Agile (n pts)** บนแถบด้านบนเพื่อเปิดหน้าต่างสรุป Story Points แยกตามคอลัมน์และสมาชิก พร้อมตัวเลือกไฮไลต์การ์ดที่ยังไม่ประเมินแต้ม (`Unestimated`)' },
      ] },

      { t: 'h', id: 'board-fields', text: 'คู่มืออธิบายทุก Field / ปุ่ม / ตัวเลือก' },
      { t: 'table', head: ['Field / ปุ่ม / แถบเครื่องมือ', 'ประเภท / ค่าที่รับ', 'หน้าที่และผลลัพธ์'], rows: [
        ['เปลี่ยนโครงการ', 'Navigation Button', 'ย้อนกลับไปหน้าเลือกโครงการเพื่อสลับโครงการ'],
        ['บอร์ด [Provider] สด / การ์ดในโครงการ & RAG', 'Main Tabs', 'สลับระหว่างการ์ดสดจาก Trello/GitHub กับการ์ดที่บันทึกและทำ RAG แล้ว'],
        ['Agile (n pts)', 'Modal Button', 'เปิดหน้าต่างสรุป Story Points รวม แยกคอลัมน์ และตั้งค่าตรวจการ์ด Unestimated'],
        ['ตั้งค่า Board', 'Modal Button', 'ตั้งค่าหรือแก้ไข API Key / Token / Board ID ของ Trello หรือ GitHub'],
        ['Kanban Board / QA Execution Table', 'Segmented Switch (แท็บการ์ดในโครงการ)', 'สลับมุมมองกระดานแบบลากวาง กับตารางควบคุมการทดสอบ'],
        ['ค้นหาชื่อการ์ด, รหัส, ป้ายกำกับ...', 'Search Input', 'กรองการ์ดแบบ Real-time ตามชื่อ รหัส หรือ Label'],
        ['ตัวกรอง / ล้างตัวกรองทั้งหมด', 'Filter Modal + Reset', 'กรองตามสมาชิก, Label, ประเภทการ์ด, สถานะบันทึก และความคืบหน้า'],
        ['เลือกทั้งหมดที่แสดง / ล้างที่เลือก', 'Selection Buttons (แท็บบอร์ดสด)', 'เลือกหรือยกเลิกการเลือกการ์ดทั้งหมดที่ผ่านตัวกรองปัจจุบัน'],
        ['บันทึกเข้าโครงการ & RAG (n)', 'Primary CTA Button', 'บันทึกการ์ดที่เลือกเข้าฐานข้อมูลโครงการและสร้าง RAG Vector Index'],
        ['Test Agent', 'Card / Table Action Button', 'สั่ง AI Test Agent ทดสอบการ์ดใบนั้นและบันทึกผล PASSED / FAILED'],
        ['เปิดดู / ยกเลิก / ล้างทั้งหมด', 'Card & Danger Buttons', 'เปิดดูรายละเอียดการ์ด, ยกเลิกการบันทึกรายใบ, หรือล้างการ์ดที่บันทึกทั้งหมดในโครงการ'],
        ['รีเฟรช / + เลือกการ์ดเพิ่มจากบอร์ดสด', 'Toolbar Buttons', 'โหลดข้อมูลล่าสุดจากบอร์ดภายนอก หรือกลับไปเลือกการ์ดเพิ่มเติม'],
      ] },

      { t: 'h', id: 'board-next', text: 'ผลลัพธ์ การเชื่อมต่อไปเมนูถัดไป และข้อควรระวัง' },
      { t: 'list', items: [
        '**ผลลัพธ์:** การ์ดงานที่ถูก Index เข้า RAG ของโครงการ, สถานะการทดสอบรายการ์ด (PASSED / FAILED), สรุป Agile Story Points และคอมเมนต์ที่ซิงค์กับบอร์ด',
        '**เชื่อมต่อเมนูถัดไป:** การ์ดที่บันทึกเข้า RAG จะถูกดึงเป็นบริบทโดยอัตโนมัติใน **QA Research**, **QA Test Automation** และ **Master Agent**',
      ] },
      { t: 'callout', kind: 'info', text: 'การลากวางการ์ดข้ามคอลัมน์ในแท็บ **การ์ดในโครงการ & RAG** หรือการเปลี่ยนสถานะใน **QA Execution Table** จะอัปเดตสถานะของการ์ดให้สอดคล้องกันทั้งสองมุมมองทันที' },
    ]
  },

  // ───────────────────────────── QA Test Automation ─────────────────────────────
  {
    id: 'qa-automation', group: 'quality', title: 'QA Test Automation', icon: 'play', agentView: 'qa_automate',
    summary: 'สร้างและรันสคริปต์ Playwright TypeScript 5 Phase พร้อม Test Data, Live Run และ Self-Healing',
    tags: ['automation', 'playwright', 'e2e', 'test data', 'self-healing', 'live run', 'phase 5', 'ดร.จักรกฤษณ์'],
    blocks: [
      { t: 'lead', text: 'คู่มือการใช้งาน **QA Test Automation & Playwright MCP Studio** แบบครบวงจรทั้ง **5 Phase** — ตั้งแต่วิเคราะห์ความคุ้มค่า (ROI) จาก Requirement ตรวจความครอบคลุม Test Case เตรียม Test Data จริงและให้ Playwright MCP เล่นเว็บจริง สร้างสคริปต์ `.spec.ts` (Page Object Model) จนถึงรันสดพร้อมภาพ/วิดีโอหลักฐาน แยกสาเหตุความล้มเหลว และซ่อมสคริปต์อัตโนมัติด้วย Self-Healing' },
      { t: 'agent', view: 'qa_automate' },
      { t: 'engines', items: [
        { name: 'Automation Engine', file: 'agent_playwright_automation.py', text: 'เอนจินหลัก 5 Phase + SSRF Guard ป้องกัน URL ภายใน' },
        { name: 'Agent 1 — Requirement', file: 'agent_1_ingestion.py', text: 'สกัด Structured Requirements จากเอกสาร SRS (Phase 1)' },
        { name: 'Agent 3 — Alignment', file: 'agent_3_alignment.py', text: 'ตรวจ Coverage Requirement ↔ Test Case และจัดลำดับ Business Flow (Phase 2)' },
        { name: 'Test Data Agent', file: 'agent_test_data.py', text: 'ค้นหาและยืนยัน Test Data จริงจากระบบแบบอ่านอย่างเดียว (Phase 3)' },
        { name: 'Agent 5 — Runner / Self-Healing', file: 'agent_5_test_runner.py', text: 'รันแยก Environment และซ่อมแซมโค้ดสคริปต์อัตโนมัติ (Phase 5)' },
        { name: 'Live Runner & Failure Cause', file: 'agent_live_run.py', text: 'รันสดแบบเห็นหน้าจอ พัก/ทำต่อได้ เก็บรูป-วิดีโอ และแยกสาเหตุ 5 ประเภท' },
        { name: 'Portable Bundle', file: 'agent_portable_bundle.py', text: 'สร้างแพ็กเกจ `.zip` พร้อมรันบน Windows ไม่ต้องติดตั้ง Playwright (Phase 4)' },
      ] },

      { t: 'h', id: 'auto-entry', text: 'ทางเข้าเมนู & เงื่อนไขก่อนเริ่ม' },
      { t: 'list', items: [
        '**ทางเข้า:** แถบเมนูซ้ายหมวด **Quality & Testing → QA Test Automation** (ดร.จักรกฤษณ์ กลไกอัตโนมัติ) หรือกด **ส่งต่อไปวางแผน Automate** จาก **QA Research**',
        '**สิทธิ์ผู้ใช้งาน (Role):** ใช้ได้ทั้ง **User** และ **Admin** ที่มีสิทธิ์เมนู `qa_automate` และสิทธิ์เข้าถึงโครงการนั้น',
        '**เงื่อนไขก่อนเริ่ม:** ควรมีเอกสาร SRS (และ Test Case หากมี) ใน **Knowledge Base** ของโครงการ และเตรียม **Target URL** (Staging/UAT ที่เข้าถึงได้ — ไม่อนุญาต `localhost` หรือ IP ภายใน) พร้อม **บัญชีทดสอบ (Username / Password)** ที่ใช้งานได้จริง',
        '**แถบเครื่องมือด้านบน:** สามารถเลือก **Browser Engine** (`Chromium` / `Firefox` / `WebKit`), เปิดดู **ตั้งค่า & ดู MCP Tools** (Built-in หรือ SSE Port 8000), กด **ซิงค์ Test Case**, หรือสลับ Phase 1–5 / **แสดงทุก Phase** ได้ตลอดเวลา',
      ] },
      { t: 'media', src: '/docs/screenshots/qa-automation.png', alt: 'หน้าจอ QA Test Automation แสดงแถบ 5 Phase และ Playwright MCP Studio', caption: 'หน้าจอจริง QA Test Automation — แถบควบคุม Playwright MCP, การ์ดเชื่อมต่อ Ecosystem และ Stepper 5 Phase', badge: 'หน้าจอจริง • QA Test Automation' },

      { t: 'h', id: 'phase-1', text: 'Phase 1 — วิเคราะห์ Requirement & วางแผนกลยุทธ์ Automate' },
      { t: 'steps', items: [
        { title: 'สกัด Requirement จากเอกสาร SRS', text: 'กดปุ่ม **สกัด Requirement จากเอกสาร (n ไฟล์)** เพื่อให้ Agent 1 อ่านเอกสาร SRS ของโครงการและแยกเป็น Structured Requirements (ดูรายละเอียดและค้นหาได้ในกล่องด้านล่าง)' },
        { title: 'ระบุโฟกัสเพิ่มเติม (ไม่บังคับ) และสั่งวิเคราะห์', text: 'พิมพ์จุดเน้นในช่องโฟกัส เช่น `เน้นระบบชำระเงิน, ลดเวลา Regression ก่อน UAT` แล้วกด **วิเคราะห์ Requirement & วางแผน Automate**' },
        { title: 'อ่านผล ROI และกรองกลุ่มตัดสินใจ', text: 'คลิกการ์ด KPI หรือปุ่มกรองเพื่อดู 3 กลุ่ม: **ควรทำ Automate เต็มรูปแบบ (High ROI)**, **ทำ Automate เฉพาะจุดหลัก (Selective)**, และ **ไม่จำเป็นต้องเขียน Automate (Manual)** พร้อมเหตุผล Pros / Cons และ Automation Execution Roadmap' },
        { title: 'ติ๊กเลือก Requirement และส่งต่อ Phase 2', text: 'ติ๊กเลือกข้อกำหนดที่ต้องการทำสคริปต์ แล้วกด **นำแผนที่เลือก (n ข้อ) ไปตรวจความครอบคลุม & Flow (Phase 2) →** (หรือกด **ส่งแผนไปสร้างเอกสารใน QA Doc Creation**)' },
      ] },

      { t: 'h', id: 'phase-2', text: 'Phase 2 — ตรวจความครอบคลุม Test Case & วิเคราะห์ Business Flow' },
      { t: 'steps', items: [
        { title: 'กด "เริ่มตรวจความครอบคลุม & วิเคราะห์ Flow"', text: 'ระบบจะนับจับคู่รหัส Requirement กับ `Req No.` ใน Test Case แบบ Deterministic และให้ AI สรุปลำดับ Business Flow (หากเล่นเว็บจริงใน Phase 3 แล้ว ปุ่มจะเปลี่ยนเป็น **ตรวจใหม่ โดยเทียบกับหน้าเว็บจริง (ผล MCP)**)' },
        { title: 'ตรวจตาราง Coverage และสิ่งที่ยังขาด', text: 'ดู % ความครอบคลุมแยกตามไฟล์ SRS พร้อมแท็บรายการข้อกำหนดที่ **ยังไม่มี Test Case**, **มีแต่เคส Positive**, **AI แนะนำให้เพิ่ม**, และ **Orphan**' },
        { title: 'ส่งสร้าง Test Case ที่ขาด (ถ้ามี)', text: 'ติ๊กเลือกข้อแนะนำจาก AI (เลือกทีละไฟล์ SRS) ติ๊กตัวเลือก **เพิ่มเคส Negative** หากต้องการ แล้วกด **ส่งไปสร้าง Test Case ฉบับใหม่ →** เพื่อไปสร้างต่อใน QA Document Creation' },
        { title: 'ไป Phase 3', text: 'กด **ไป Phase 3 (ดึง Test Case & เล่นเว็บจริงผ่าน MCP) →**' },
      ] },

      { t: 'h', id: 'phase-3', text: 'Phase 3 — ตั้งค่าเว็บเป้าหมาย เตรียม Test Data & เล่นเว็บจริง (MCP)' },
      { t: 'steps', items: [
        { title: 'กรอก "เว็บเป้าหมาย & บัญชีทดสอบของโปรเจกต์"', text: 'กรอก **Target URL** (หรือคลิกเลือกจากปุ่ม **Target Sites ของโปรเจกต์**) พร้อม **Username** และ **Password** ระบบจะบันทึกบัญชีแบบเข้ารหัสให้ใช้ร่วมกันทั้ง Phase 3 และ Phase 5 (กด **ลบที่บันทึก** ได้)' },
        { title: 'เลือกรูปแบบการทำงาน: Studio กำหนดเอง หรือ 1-Click Express', text: 'แท็บ **1-Click Express** จะรันอัตโนมัติ 4 ขั้นในคลิกเดียว (เล่นเว็บเก็บ Locator → เติม Test Data → เช็ก Phase 2 → สร้าง `.spec.ts`) ส่วนแท็บ **Studio กำหนดเอง** ให้ควบคุมทีละส่วนด้วย 3 โหมด: **จาก Test Case ระบบ**, **เล่นเว็บจริง (Playwright MCP)**, หรือ **Hybrid (แนะนำสูงสุด)**' },
        { title: 'จัดการคลัง Test Case & เพิ่มเอง', text: 'ค้นหา/กรอง **ทั้งหมด / Positive / Negative**, ติ๊กเลือกข้อที่จะสร้างสคริปต์ (✓ เลือกทั้งหมด / ล้างที่เลือก) หรือกด **+ เพิ่ม Test Case เอง** — เมนู **จัดการข้อมูล & ซิงค์ ▾** มีคำสั่ง **AI เติม Test Data ให้ข้อที่ยังว่าง**, **ดึง/สกัด Test Case ใหม่จากทุก Agent**, และ **นำเข้า/ส่งออก CSV / JSON**' },
        { title: 'ตรวจความพร้อม Test Data และหาข้อมูลจริงจากระบบ', text: 'ดูแถบ **ความพร้อมของ Test Data** — กด **หาข้อมูลจริง + รันยืนยันจนผ่าน** เพื่อให้ระบบ Login ไปดึงค่าจริง (อ่านอย่างเดียว) แล้วรันยืนยันสูงสุด 3 รอบ หรือเปิดแผง **หาข้อมูลจริง / ไฟล์ทดสอบ** เพื่อสร้างไฟล์ Excel จำลองสำหรับเคส Import' },
        { title: 'ส่ง Playwright MCP เข้าเล่นเว็บจริง (โหมด Web Play / Hybrid)', text: 'พิมพ์คำสั่ง Flow ที่ต้องการให้เล่น แล้วกด **ส่ง Playwright MCP เข้าเล่นระบบบนเว็บจริง** ระบบจะเปิดเว็บ บันทึก **Recorded Actions & Locators** พร้อมภาพหน้าจอหลักฐาน จากนั้นกด **ไป Phase 4 (สร้าง Playwright Script .spec.ts) →**' },
      ] },

      { t: 'h', id: 'phase-4', text: 'Phase 4 — สร้าง ตรวจสอบ และดาวน์โหลด Playwright Script (.spec.ts)' },
      { t: 'steps', items: [
        { title: 'เลือกแหล่งที่มาและกดสร้างสคริปต์', text: 'เลือก Radio **สร้างจาก Test Case ระบบ** / **สร้างจากการเล่นเว็บจริงด้วย Playwright MCP** / **สร้างแบบ Hybrid** แล้วกด **สร้าง Playwright Automate Script (.spec.ts)** ระบบแบ่งไฟล์ตามเมนู (ชุดละไม่เกิน 8 ข้อ) ใช้ `spectra_auth.ts` ร่วมกัน และสำรองชุดเก่าไว้ 3 รอบ' },
        { title: 'ตรวจและแก้ไขโค้ดรายไฟล์', text: 'คลิกการ์ดไฟล์ `.spec.ts` เพื่อเปิดโค้ดใน Editor — แก้ไขได้โดยตรงแล้วกด **บันทึกโค้ด (Ctrl+S)** หากมีข้อที่ยังสร้างไม่ได้ให้กด **สร้างใหม่เฉพาะ n ข้อนี้**' },
        { title: 'ดาวน์โหลดไปรันเครื่องอื่น (ทางเลือก)', text: 'เลือก **ดาวน์โหลดชุดพร้อมรัน (.zip)** (รวม Node + Playwright + Chromium ~150 MB ดับเบิลคลิก `run-tests.bat` บน Windows ได้เลย), **ดาวน์โหลดชุดแบบเบา (.zip)**, หรือ **เฉพาะไฟล์ .spec.ts**' },
        { title: 'ส่งต่อไป Phase 5', text: 'กด **รันสคริปต์นี้ & วัดผลความแม่นยำ →**' },
      ] },

      { t: 'h', id: 'phase-5', text: 'Phase 5 — รันสด, Self-Healing, ประวัติการรัน และปรับ Test Case' },
      { t: 'steps', items: [
        { title: 'เลือกขอบเขตการรันทดสอบ', text: 'ติ๊ก **รันเฉพาะข้อที่ Test Data พร้อม** (แนะนำ) แล้วเลือกกด **รันไฟล์ที่เลือก & วัดผลความแม่นยำ**, **รันทุกไฟล์**, หรือ **รันเฉพาะข้อที่เลือก** (จากที่ติ๊กใน Phase 3)' },
        { title: 'ติดตามและควบคุมในหน้าต่างรันสด (Live Run Modal)', text: 'เห็นภาพหน้าจอและขั้นตอนของ test ที่กำลังรันแบบสด — กด **ติดตาม test ที่กำลังรัน**, **พักหลังข้อนี้**, **ข้ามข้อนี้**, หรือ **Stop** (รอบที่พักไว้กด **▶ รันต่อจากที่พักไว้** ได้แม้ Backend restart และกด **ดาวน์โหลดรายงาน** ได้)' },
        { title: 'วิเคราะห์ผลรัน ซ่อมสคริปต์ และวัดความแม่นยำ', text: 'ดูคะแนน 4 แกน (**ผ่านจริงบนระบบ**, **ได้รันจริง**, **Assertion ตรง Expected Result**, **Locator แบบ getBy***) และตาราง Traceability — หากล้มเหลวกด **ซ่อมแซมสคริปต์ด้วย Agent 5 (Self-Healing & Auto-Save)** หรือกด **ตรวจคุณภาพสคริปต์ไฟล์นี้** และส่งรายงานด้วย **ส่งผลวัดความแม่นยำไปสร้างรายงานใน QA Doc Creation**' },
        { title: 'เปิด "ประวัติการรัน" ดูหลักฐานและปรับ Test Case ตามระบบจริง', text: 'กดปุ่ม **ประวัติการรัน** ดูรูป (`📷 รูป`) และวิดีโอ (`🎬 วิดีโอ`) ตอน test พัง, กด **↻ รันข้อนี้อีกครั้ง** — หากผลระบุ **รอ BA ยืนยัน** กด **✎ ปรับ Test Case ตามระบบจริง** แล้วให้ BA กด **✓ BA ยืนยัน & แก้เอกสาร** (อัปเดตเข้า KB) หรือ **✕ ไม่ยืนยัน (คืนค่าเดิม)** และกด **ออกเอกสาร Test Case พร้อมผลของรอบนี้** (Excel)' },
      ] },

      { t: 'h', id: 'auto-fields', text: 'คู่มืออธิบายทุก Field / ปุ่ม / ตัวเลือก' },
      { t: 'table', head: ['Field / ปุ่ม / แถบเครื่องมือ', 'ประเภท / ค่าที่รับ', 'หน้าที่และผลลัพธ์'], rows: [
        ['Browser Engine (Chromium / Firefox / WebKit)', 'Dropdown (แถบด้านบน)', 'เลือกเบราว์เซอร์ที่ใช้เล่นเว็บและรัน Playwright'],
        ['ตั้งค่า & ดู MCP Tools', 'Drawer Toggle + Select', 'สลับ Built-in Playwright MCP กับ Spectra MCP SSE Server (Port 8000) และดูรายชื่อ 5 MCP Tools'],
        ['ซิงค์ Test Case', 'Action Button', 'ดึง Test Case ล่าสุดจาก Knowledge Base (ไม่ทับ Expected Result ที่ปรับไว้)'],
        ['Phase 1–5 Tabs / แสดงทุก Phase', 'Stepper Tab Bar', 'สลับไปยังแต่ละ Phase หรือแสดงทุก Phase ต่อเนื่องในหน้าเดียว'],
        ['Target URL + Username + Password', 'Unified Setup Bar (Phase 3)', 'กำหนดเว็บทดสอบและบัญชี Login (เข้ารหัส) ใช้ร่วมกันทั้ง 1-Click, MCP Play และ Phase 5'],
        ['Studio กำหนดเอง / 1-Click Express', 'Workflow Tabs (Phase 3)', 'เลือกระหว่างจัดการเองทีละขั้น กับรัน Pipeline อัตโนมัติ 4 ขั้นในคลิกเดียว'],
        ['+ เพิ่ม Test Case เอง / จัดการข้อมูล & ซิงค์ ▾', 'Modal & Tools Menu', 'เพิ่ม Test Case เอง, ให้ AI เติม Test Data, สกัดใหม่จากทุก Agent, หรือนำเข้า/ส่งออก CSV/JSON'],
        ['หาข้อมูลจริง + รันยืนยันจนผ่าน / หาข้อมูลจริง / ไฟล์ทดสอบ', 'Test Data Studio Controls', 'ค้นหาข้อมูลจริงแบบอ่านอย่างเดียวแล้วรันยืนยันสูงสุด 3 รอบ และสร้างไฟล์ Excel ทดสอบ Import'],
        ['ส่ง Playwright MCP เข้าเล่นระบบบนเว็บจริง', 'Primary Button (Phase 3)', 'เปิดเบราว์เซอร์จริงเดินตาม Flow บันทึก Accessibility Locators และภาพหลักฐาน'],
        ['สร้าง Playwright Automate Script (.spec.ts)', 'Primary Button (Phase 4)', 'สร้างไฟล์ `.spec.ts` แยกตามเมนูตามโหมดที่เลือก (Test Case / Web Play / Hybrid)'],
        ['ดาวน์โหลดชุดพร้อมรัน (.zip) / ชุดแบบเบา / .spec.ts', 'Download Buttons (Phase 4)', 'ส่งออกสคริปต์ไปรันเครื่องอื่นโดยไม่ฝังรหัสผ่าน (กรอกบัญชีใน `.env` เอง)'],
        ['รันไฟล์ที่เลือก / รันทุกไฟล์ / รันเฉพาะข้อที่เลือก', 'Execution Buttons (Phase 5)', 'รัน Playwright จริงพร้อมหน้าต่าง Live Run Modal (มีสวิตช์ รันเฉพาะข้อที่ Test Data พร้อม)'],
        ['▶ รันต่อจากที่พักไว้ / ประวัติการรัน / ให้ AI รันจนผ่าน (MCP)', 'Phase 5 Utility Buttons', 'รันต่อจากจุดที่พักไว้, เปิดดูประวัติและหลักฐานรูป/วิดีโอ, หรือเปิดคู่มือเชื่อม Claude/Cursor MCP'],
        ['ซ่อมแซมสคริปต์ด้วย Agent 5 (Self-Healing & Auto-Save)', 'Heal Button (Phase 5)', 'ให้ AI วิเคราะห์ Error Log และแก้โค้ดสคริปต์ `.spec.ts` พร้อมบันทึกอัตโนมัติ'],
      ] },

      { t: 'h', id: 'auto-next', text: 'ผลลัพธ์ การเชื่อมต่อไปเมนูถัดไป และข้อควรระวัง' },
      { t: 'list', items: [
        '**ผลลัพธ์:** ไฟล์ `.spec.ts` มาตรฐาน Page Object Model, แพ็กเกจ `.zip` พร้อมรันบน Windows, หลักฐานรูป/วิดีโอรายข้อ, รายงานความแม่นยำ และไฟล์ Excel Test Case พร้อมผลรันจริง',
        '**เชื่อมต่อเมนูถัดไป:** กด **ส่งผลวัดความแม่นยำไปสร้างรายงานใน QA Doc Creation** หรือใช้การ์ด **Spectra Agents Bridge** เพื่อสลับไป **QA Performance**, **QA Security** และสรุป Go/No-Go ที่ **Release & Ops Hub**',
      ] },
      { t: 'callout', kind: 'warn', text: 'บัญชีทดสอบควร Login ทีละ 1 Session — ระหว่างที่ผู้อื่นหรือ AI (ผ่าน MCP) กำลังรันอยู่ระบบจะแจ้งให้รอ และก่อน Deploy ระบบใหม่ควรกด **พักหลังข้อนี้** เพื่อไม่ให้รอบการรันถูกตัดกลางคัน' },
    ]
  },

  // ───────────────────────────── QA Performance ─────────────────────────────
  {
    id: 'qa-performance', group: 'quality', title: 'QA Performance', icon: 'zap', agentView: 'qa_performance',
    summary: 'ให้ AI อ่าน Requirement แล้ววางแผน Performance Test จับคู่ API กับเมนู สร้างข้อมูลทดสอบ และรัน k6 พร้อมกราฟสด',
    tags: ['performance', 'k6', 'load test', 'stress test', 'spike', 'sla', 'vus', 'test data', 'กราฟ', 'ประวัติ', 'ดร.เวคิน'],
    blocks: [
      { t: 'lead', text: 'หน้านี้ช่วยทดสอบว่าเว็บรับผู้ใช้พร้อมกันได้มากแค่ไหน **AI อ่านเอกสารแล้วบอกว่าควรทดสอบอะไร** ระบบสร้างสคริปต์ k6 ให้ กดรันได้จากหน้าเว็บ ดูกราฟสด และเก็บประวัติแยกตามเมนู' },
      { t: 'agent', view: 'qa_performance' },
      { t: 'callout', kind: 'warn', text: 'ยิงโหลดได้เฉพาะ **เว็บที่ได้รับอนุญาตแล้ว** และควรเริ่มที่เว็บทดสอบ (Staging / UAT) ด้วยผู้ใช้จำนวนน้อยก่อน เพราะการยิงโหลดอาจทำให้เว็บช้าหรือล่ม' },

      { t: 'h', id: 'perf-entry', text: 'สิ่งที่ต้องมีก่อนเริ่ม' },
      { t: 'list', items: [
        '**สิทธิ์:** มีสิทธิ์เมนู `qa_performance` และเข้าถึงโครงการนั้นได้',
        '**เอกสาร:** มี Requirement ในคลังเอกสารของโครงการ',
        '**URL ของเว็บ:** ตั้งไว้ในการตั้งค่าโครงการ ระบบจะยิงได้เฉพาะเว็บที่ตั้งไว้เท่านั้น',
        '**รายการ API:** ให้ Agent สำรวจจากเว็บจริง (แนะนำ) หรือใช้จาก Requirement, เมนู **API Collections** และ **Chrome Extension**',
      ] },
      { t: 'media', src: '/docs/screenshots/qa-performance.png', alt: 'หน้าผลการรัน แสดงตัวเลขสรุปและกราฟเวลาตอบสนอง', caption: 'ผลการรัน: ตัวเลขสรุปและกราฟระหว่างยิง (ข้อมูลตัวอย่าง)', badge: 'หน้าจอจริง • QA Performance' },

      { t: 'h', id: 'perf-plan', text: 'ทดสอบครั้งแรกใน 4 ขั้นตอน' },
      { t: 'steps', items: [
        { title: 'กด "เริ่มวิเคราะห์" ในแท็บแผนทดสอบ', text: 'AI อ่าน Requirement ทุกฉบับ หรือเฉพาะที่เลือก แล้วเสนอการทดสอบแยกตามเมนู กด **รายละเอียด** เพื่อดูเหตุผล ข้อความจากเอกสาร และเกณฑ์ผ่าน' },
        { title: 'แก้สิ่งที่ยังขาด', text: 'ถ้ามีเครื่องหมาย ⚠ ให้กด **แก้ตรงนี้** เช่น เติมข้อมูลทดสอบ เลือก API หรือลดจำนวนผู้ใช้' },
        { title: 'กด "▶ รัน"', text: 'ตรวจชื่อเว็บและจำนวนผู้ใช้ แล้วยืนยันว่าได้รับอนุญาต ถ้า API ต้องล็อกอิน ใส่ Token ได้ ระบบใช้ครั้งเดียวและไม่บันทึก' },
        { title: 'ดูกราฟและผล', text: 'กราฟขยับระหว่างยิง กด **หยุดทันที** ได้ตลอด เมื่อจบ ระบบบอกว่าผ่านหรือไม่ผ่าน เพราะอะไร และ API ไหนช้าที่สุด' },
      ] },

      { t: 'h', id: 'perf-explore', text: 'ให้ Agent หาว่าเมนูไหนใช้ API ไหน' },
      { t: 'steps', items: [
        { title: 'เปิดแท็บ API ตามเมนู แล้วกด "เริ่มสำรวจ"', text: 'เลือกเว็บและวิธีล็อกอิน ใช้บัญชีทดสอบ หรือล็อกอินเองในหน้าต่างที่เปิดขึ้นถ้าเว็บมี OTP หรือ SSO' },
        { title: 'ดู Agent ทำงาน', text: 'Agent เปิดเบราว์เซอร์ของตัวเองพร้อม Extension ของ Spectra แล้วกดเมนูทีละเมนู ดูภาพหน้าจอสดได้ และกดหยุดเพื่อเก็บผลที่ได้แล้ว' },
        { title: 'ดูคำแนะนำ', text: 'ระบบบอกว่า API ไหนควรทดสอบ แบบใด และเพราะอะไร แล้วเพิ่มการทดสอบลงแผนให้ แต่ **ไม่กดรันให้เอง**' },
      ] },
      { t: 'callout', kind: 'warn', text: 'Agent ข้ามเมนูที่ลบ อนุมัติ หรือออกจากระบบ และหยุดคำขอที่น่าจะแก้ข้อมูล แต่ตัดสินจากชื่อและ method จึงควรใช้บัญชีทดสอบบนเว็บทดสอบเสมอ' },

      { t: 'h', id: 'perf-data', text: 'สร้างข้อมูลทดสอบหลายแถว' },
      { t: 'steps', items: [
        { title: 'เปิด แก้ไข → ข้อมูลทดสอบ', text: 'ระบบบอกว่า API ต้องใช้ค่าอะไรบ้าง ใช้ค่าใน path หรือ body ด้วยรูปแบบ `{{ชื่อคอลัมน์}}`' },
        { title: 'เลือกวิธีเตรียมข้อมูล', text: 'กด **ให้ AI เลือกชนิดข้อมูล** ตั้งเอง นำเข้า CSV หรือวางจาก Excel ถ้าเป็นรหัสที่ต้องมีจริงในระบบ ต้องใส่ค่าจริงเอง ระบบไม่เดาให้' },
        { title: 'ใส่จำนวนแถวแล้วกด "สร้างข้อมูล"', text: 'แต่ละรอบการยิงใช้แถวถัดไป เมื่อครบแล้ววนใหม่ ผลการรันจะบอกว่าแถวไหนล้มเหลว' },
      ] },

      { t: 'h', id: 'perf-read', text: 'อ่านค่าบนหน้าผล' },
      { t: 'table', head: ['ค่า', 'หมายความว่า'], rows: [
        ['ผู้ใช้พร้อมกัน (VUs)', 'จำนวนผู้ใช้จำลองที่ยิงในเวลาเดียวกัน'],
        ['คำขอต่อวินาที', 'เว็บตอบคำขอได้กี่ครั้งใน 1 วินาที'],
        ['p95', '95 จาก 100 คำขอเร็วกว่าค่านี้ ใช้ตัดสินความเร็วได้ดีกว่าค่าเฉลี่ย'],
        ['ล้มเหลว', 'คำขอที่ไม่ได้ Status 200–299 หรือไม่ได้ Status ที่ตั้งไว้'],
        ['ไม่ได้ตั้งเกณฑ์', 'มีตัวเลขให้ดู แต่ระบบไม่ตัดสินว่าผ่าน'],
        ['หยุดกลางคัน', 'ยิงไม่ครบเวลา จึงไม่ตัดสินว่าผ่านหรือไม่'],
      ] },

      { t: 'h', id: 'perf-types', text: 'รูปแบบการยิง' },
      { t: 'table', head: ['รูปแบบ', 'ใช้เมื่อ'], rows: [
        ['เช็กเบื้องต้น (Smoke)', 'ดูว่า API ตอบได้ก่อนยิงจริง ควรเริ่มจากแบบนี้'],
        ['โหลดปกติ (Load)', 'ดูว่ารับจำนวนผู้ใช้ที่คาดไว้ได้หรือไม่'],
        ['หาจุดที่รับไม่ไหว (Stress)', 'เพิ่มผู้ใช้เป็นขั้นเพื่อดูว่าเริ่มช้าที่จุดไหน'],
        ['คนเข้าพร้อมกันทันที (Spike)', 'จำลองช่วงเปิดจองหรือโปรโมชัน'],
        ['ใช้งานต่อเนื่องนาน (Soak)', 'ดูว่าใช้ไปนานๆ แล้วช้าลงหรือไม่'],
      ] },

      { t: 'h', id: 'perf-tabs', text: 'แท็บอื่นในหน้านี้' },
      { t: 'list', items: [
        '**API ตามเมนู:** ดูว่า API ไหนใช้กับเมนูไหน และรู้จากอะไร แก้เองได้ ค่าที่แก้เองจะไม่ถูก AI ทับ ถ้าอยากให้แม่นขึ้น ให้เปิด Chrome Extension แล้วกดใช้งานเมนูจริงก่อนวิเคราะห์ใหม่',
        '**ผลและประวัติ:** ดูว่าเมนูไหนทดสอบแล้ว ผลล่าสุดเป็นอย่างไร กดชื่อการทดสอบเพื่อเปิดกราฟเดิม',
        '**สร้างสคริปต์เอง:** เลือก API และตั้งค่าเอง ดาวน์โหลดไปรันด้วย `k6 run <ชื่อไฟล์>.js` หรือกด **บันทึกเข้าแผนเพื่อรัน**',
      ] },
      { t: 'callout', kind: 'tip', text: 'ทั้งระบบรันได้ทีละ 1 การทดสอบ เพื่อไม่ให้ตัวเลขของแต่ละการทดสอบรบกวนกัน การวิเคราะห์ใหม่จะไม่ลบการทดสอบที่แก้ไขหรือเคยรันแล้ว' },
    ]
  },

  // ───────────────────────────── QA Security: มือใหม่ ─────────────────────────────
  {
    id: 'qa-security-beginner', group: 'quality', title: 'QA Security สำหรับมือใหม่', icon: 'shield',
    summary: 'ไม่รู้เรื่อง Security ก็ตรวจเว็บได้: วิธีใช้และประโยชน์ของทุกแท็บ ต้องทำกี่แท็บถึงจะพอ อ่านผลอย่างไร และทำอะไรต่อ',
    tags: ['security', 'มือใหม่', 'เริ่มต้น', 'ตรวจเว็บ', 'สแกนเว็บ', 'เลือกโหมดไหน', 'full web', 'ความปลอดภัย', 'ดร.ภูผา'],
    blocks: [
      { t: 'lead', text: 'หน้านี้สำหรับคนที่มีเว็บอยากตรวจ แต่ไม่มีพื้นฐานด้าน Security — **ถ้าไม่แน่ใจว่าควรเลือกอะไร ให้ใส่ URL แล้วใช้ค่าที่ระบบตั้งไว้ให้ทั้งหมด** ค่านี้เหมาะกับการตรวจครั้งแรกของเว็บส่วนใหญ่' },
      { t: 'callout', kind: 'warn', text: 'ตรวจได้เฉพาะ **เว็บของเราเอง หรือเว็บที่เจ้าของอนุญาตแล้ว** เท่านั้น ถ้ามีเว็บทดสอบ (Staging / UAT) ให้ตรวจที่นั่นก่อนเว็บที่ลูกค้าใช้งานจริง' },

      { t: 'h', id: 'secb-start', text: 'ตรวจเว็บครั้งแรกใน 5 ขั้นตอน' },
      { t: 'steps', items: [
        { title: 'เปิดเมนู QA Security', text: 'เลือกโครงการของเว็บนั้นก่อน แล้วกด **QA Security** ในหมวด Quality & Testing ผลสแกนจะเก็บไว้ในโครงการนี้' },
        { title: 'เลือกการ์ด "สแกนเว็บไซต์จริง (Live Web & SPA)"', text: 'เป็นการ์ดแรกและถูกเลือกไว้แล้ว ส่วน **มาตรฐานความปลอดภัย** ใช้ OWASP Top 10 ตามเดิมได้เลย (ดูหัวข้อ "ควรเลือกมาตรฐานไหน คู่กับอันไหน" เมื่อพร้อมตรวจละเอียดขึ้น)' },
        { title: 'ใส่ URL หน้าแรกของเว็บ', text: 'เช่น `https://staging.example.com` ใส่แค่หน้าแรกก็พอ ระบบจะตามลิงก์ไปหน้าอื่นให้เอง' },
        { title: 'ตรวจว่า Scan Profile เป็น "Full Web & Multi-Page Crawl"', text: 'จำนวนหน้าใช้ `300` ตามเดิม ช่อง AI ไม่ต้องติ๊ก และยังไม่ต้องตั้งค่าการยืนยันตัวตน' },
        { title: 'กด "เริ่มสแกนความปลอดภัยเว็บไซต์" แล้วรอ', text: 'เว็บเล็กมักเสร็จในไม่กี่วินาที เว็บใหญ่อาจใช้เวลาหลายนาที ให้เปิดหน้านี้ค้างไว้จนเสร็จ' },
      ] },
      { t: 'callout', kind: 'note', text: 'การสแกนแบบนี้เปิดอ่านหน้าเว็บเหมือนผู้เยี่ยมชม และส่งคำขอทดสอบเบา ๆ เช่น ลองเปิดไฟล์ที่ไม่ควรเปิดเผย ระบบ **ไม่กดปุ่ม ไม่ส่งฟอร์ม** และข้ามลิงก์ที่ดูเหมือนลบข้อมูลหรือออกจากระบบ' },

      { t: 'h', id: 'secb-enough', text: 'ต้องทำกี่แท็บถึงจะพอ' },
      { t: 'p', text: 'ไม่ต้องทำครบทั้ง 5 แท็บ **เว็บทั่วไปทำ 2 แท็บ เว็บที่มีสมาชิกหรือ API ทำ 3–4 แท็บ** โดยเริ่มจากเว็บจริงและโค้ดเสมอ' },
      { t: 'table', head: ['เว็บของคุณ', 'จำนวน', 'แท็บที่ควรทำ'], rows: [
        ['เว็บให้ข้อมูล ไม่มีสมาชิก', '**2 แท็บ**', 'สแกนเว็บไซต์จริง + สแกนโค้ด (แท็บ 3 **หรือ** 4)'],
        ['เว็บที่มีสมาชิกหรือหลายสิทธิ์', '**3 แท็บ**', 'เพิ่ม AI Agent เมนู **Auth Matrix** และสแกนเว็บไซต์จริงอีกรอบแบบเข้าสู่ระบบ'],
        ['เว็บที่มี API เช่น React / Vue / Svelte หรือแอปมือถือ', '**4 แท็บ**', 'เพิ่มสแกนคลัง API โครงการ ถ้าไม่มีสมาชิก ข้าม Auth Matrix ได้'],
        ['เว็บที่รับชำระเงิน หรือเก็บข้อมูลส่วนบุคคลจำนวนมาก', '**4 แท็บ + คน**', 'ทำเหมือนแถวบน แล้วให้ผู้เชี่ยวชาญทำ Penetration Test ก่อนเปิดใช้งาน'],
        ['ยังไม่มีเว็บ มีแต่เอกสาร', '**1 แท็บ**', 'AI Agent เมนู **Shift-Left Spec** แล้วค่อยทำแท็บอื่นเมื่อมีเว็บ'],
      ] },
      { t: 'callout', kind: 'note', text: 'ทำแท็บ 3 กับ 4 ซ้ำกับโค้ดชุดเดียวกันไม่ได้ความมั่นใจเพิ่ม เพราะใช้กฎเดียวกัน ส่วน **ZAP Traffic** เป็นตัวเสริม ข้ามได้' },
      { t: 'p', text: 'จำนวนแท็บอย่างเดียวไม่พอ ก่อนสรุปว่าพร้อมใช้งาน ให้ผ่านครบ 5 ข้อนี้' },
      { t: 'list', items: [
        'ทุกแท็บที่เลือก **สแกนครบ** ไม่มีป้าย "สแกนไม่ครบ" หรือรู้สาเหตุและยอมรับได้ เช่น ไม่ได้เรียก API ที่ลบข้อมูล',
        'ไม่เหลือเรื่องระดับ **วิกฤต** และ **สูง** หรือทีมพัฒนายืนยันแล้วว่าไม่ใช่ปัญหาจริง',
        'ดูแท็บผลลัพธ์ **การป้องกันที่ควรมี** แล้วถามทีมพัฒนาทุกข้อที่ยังไม่พบ',
        'ถ้ามีสมาชิก ได้ตรวจหน้าหลังเข้าสู่ระบบแล้ว',
        'สแกนซ้ำหลังแก้ และสแกนใหม่ทุกครั้งก่อนปล่อยเวอร์ชันใหม่',
      ] },

      { t: 'h', id: 'secb-standard', text: 'ควรเลือกมาตรฐานไหน คู่กับอันไหน' },
      { t: 'p', text: 'มาตรฐานคือชุดเกณฑ์ที่ใช้ตรวจและจัดหมวดผล **ครั้งแรกให้ใช้ OWASP Top 10 (2021) ตัวเดียว** ซึ่งระบบเลือกไว้ให้แล้ว แก้เรื่องที่เจอให้หมดก่อน แล้วค่อยเพิ่มอีกตัวตามประเภทของเว็บ' },
      { t: 'table', head: ['งานของคุณ', 'เลือก', 'เหตุผล'], rows: [
        ['ตรวจครั้งแรก หรือเว็บให้ข้อมูลทั่วไป', '**OWASP Top 10** ตัวเดียว', 'ครอบคลุมความเสี่ยงหลักของเว็บ และผลอ่านง่ายที่สุด'],
        ['เว็บที่หน้าเว็บเรียก API เช่น React / Vue / Svelte', '**OWASP Top 10 + API Security**', 'ตรวจเพิ่มว่ามีการจำกัดจำนวนคำขอ และเปิดคำสั่ง HTTP ที่ไม่จำเป็นไว้หรือไม่'],
        ['เว็บที่มีสมาชิก ข้อมูลส่วนบุคคล หรือรับชำระเงิน', '**OWASP Top 10 + ASVS**', 'ตรวจเพิ่มเรื่องการเก็บหน้าเว็บไว้ในเครื่องผู้ใช้ และการแยกหน้าเว็บจากเว็บอื่น เหมาะเมื่อแก้รอบแรกเสร็จแล้ว'],
        ['เว็บที่ให้อัปโหลดไฟล์ หรือมีชื่อไฟล์ / ลิงก์อยู่ใน URL', '**OWASP Top 10 + CWE Top 25**', 'ตรวจเพิ่มที่ช่องอัปโหลดและค่าใน URL ที่อาจถูกใช้โจมตี'],
        ['สแกนคลัง API โครงการ', '**API Security + OWASP Top 10**', 'ผลจัดหมวดตามความเสี่ยงของ API'],
        ['สแกน Source Code หรือ GitHub', '**OWASP Top 10 + CWE Top 25**', 'ผลมีรหัสจุดอ่อน (CWE) ให้นักพัฒนาค้นวิธีแก้ต่อได้'],
        ['ตรวจละเอียดก่อนส่งมอบ หรือสัญญากำหนดไว้', '**เลือกทั้งหมด**', 'ได้รายการครบที่สุด แต่เรื่องที่ต้องอ่านจะเยอะขึ้น'],
      ] },
      { t: 'callout', kind: 'warn', text: '**เลือกมากขึ้น คะแนนมักลดลง ไม่ได้แปลว่าเว็บแย่ลง** เพราะตรวจเพิ่ม และ ASVS หักคะแนนเรื่องระดับปานกลางกับต่ำมากกว่าปกติ เว็บทดสอบเดียวกันได้ 64 คะแนนเมื่อใช้ OWASP Top 10 และ 36 คะแนนเมื่อเลือกครบ 4 ตัว ถ้าจะเทียบกับรอบก่อน ให้ใช้ **มาตรฐานชุดเดิม** ทุกครั้ง' },
      { t: 'callout', kind: 'note', text: 'การตรวจเพิ่มตามมาตรฐานมีเฉพาะ Scan Profile แบบ **Full Web**, **SPA Headless** และ **Quick** ส่วน ZAP, Nuclei, การสแกน API และ Source Code จะตรวจเท่าเดิม มาตรฐานที่เลือกมีผลแค่การจัดหมวดและการหักคะแนนของ ASVS' },
      { t: 'callout', kind: 'note', text: 'ผลผ่านไม่ได้แปลว่าเว็บได้รับการรับรองตามมาตรฐานนั้น ระบบตรวจได้เฉพาะข้อที่มองเห็นจากภายนอก โดยเฉพาะ **ASVS** ที่มีหลายข้อต้องให้คนตรวจเอง' },

      { t: 'h', id: 'secb-tabs', text: 'แต่ละแท็บมีประโยชน์อะไร' },
      { t: 'p', text: 'แต่ละแท็บมองคนละมุม จึงแทนกันไม่ได้ทั้งหมด วิธีใช้แท็บแรกดูที่หัวข้อ **ตรวจเว็บครั้งแรกใน 5 ขั้นตอน** ส่วนแท็บอื่นอยู่ในหัวข้อถัดไป' },
      { t: 'table', head: ['แท็บ', 'ประโยชน์', 'สิ่งที่มองไม่เห็น'], rows: [
        ['**1. สแกนเว็บไซต์จริง**', 'เห็นเว็บแบบเดียวกับที่คนภายนอกเห็น เช่น การตั้งค่าที่ขาด รหัสลับที่หลุดใน JavaScript และการป้องกันที่ควรมี', 'โค้ดฝั่ง Server และหน้าที่ไม่มีลิงก์ไปถึง'],
        ['**2. สแกนคลัง API โครงการ**', 'รู้ว่า API ส่งข้อมูลลับหรือข้อความ Error ภายในออกมาหรือไม่ และ API ไหนให้ข้อมูลโดยไม่ต้องล็อกอิน', 'API ที่ไม่ได้อยู่ในคลัง'],
        ['**3. สแกน Source Code / อัปโหลดไฟล์**', 'เจอปัญหาที่ต้นเหตุก่อนขึ้นเว็บ เช่น SQL Injection และรหัสผ่านที่ฝังในโค้ด พร้อมชื่อไฟล์และเลขบรรทัด', 'การตั้งค่าของเว็บจริง และตรรกะที่ต้องอ่านหลายไฟล์ประกอบกัน'],
        ['**4. สแกน GitHub Repository**', 'ตรวจแบบเดียวกับแท็บ 3 แต่ได้ทั้งโปรเจกต์ในครั้งเดียว ไม่ต้องเลือกไฟล์เอง', 'เหมือนแท็บ 3 และ Repository แบบ Private'],
        ['**5. QA Security AI Agent**', 'ตรวจเอกสารก่อนเขียนโค้ด ทดสอบว่าผู้ใช้เข้าส่วนที่ไม่มีสิทธิ์ได้ไหม และดูข้อมูลที่เว็บส่งจริง', 'สิทธิ์ของ API ที่ไม่ได้ใส่ในรายการทดสอบ'],
      ] },

      { t: 'h', id: 'secb-api', text: 'วิธีใช้แท็บ 2: สแกนคลัง API โครงการ' },
      { t: 'steps', items: [
        { title: 'เพิ่ม API เข้าโครงการก่อน', text: 'ถ้าการ์ดขึ้น **(0)** แปลว่ายังไม่มี ให้ไปที่เมนู **API Collections** แล้วนำเข้าไฟล์ OpenAPI / Postman หรือเพิ่มเอง ไม่อย่างนั้นปุ่มสแกนจะกดไม่ได้' },
        { title: 'เลือกชุด API', text: 'ครั้งแรกแนะนำให้เลือกทีละชุด เพราะ **สแกนทุก API Collections** จะรวม API ที่ดึงจากเอกสาร Requirement ด้วย' },
        { title: 'ตรวจ Base URL', text: 'ใส่ที่อยู่ของเว็บทดสอบ เช่น `https://api.staging.example.com` ถ้าในชุดบันทึกไว้แล้วเว้นว่างได้' },
        { title: 'ถ้า API ต้องล็อกอิน ให้ใส่ Token', text: 'เปิด **ตั้งค่าการยืนยันตัวตน (Authentication & Custom Headers)** ระบบจะลองเรียกซ้ำแบบไม่มี Token เพื่อดูว่า API กันคนนอกจริงไหม' },
        { title: 'กด "เริ่มสแกนความปลอดภัยคลัง API"', text: 'ปกติระบบเรียกเฉพาะ API ที่อ่านข้อมูล ถ้าขึ้นว่าไม่ได้เรียก Endpoint ที่แก้หรือลบข้อมูล เป็นเรื่องปกติและตั้งใจกันไว้' },
      ] },
      { t: 'callout', kind: 'warn', text: 'ช่อง **ทดสอบ API ที่แก้หรือลบข้อมูลด้วย** ให้ติ๊กเฉพาะกับระบบทดสอบ เพราะข้อมูลอาจถูกแก้หรือลบจริง' },

      { t: 'h', id: 'secb-code', text: 'วิธีใช้แท็บ 3 และ 4: สแกนโค้ด' },
      { t: 'p', text: 'สองแท็บนี้ใช้กฎตรวจชุดเดียวกัน **เลือกทำแท็บเดียวพอ** ถ้าโค้ดอยู่บน GitHub แบบ Public ให้ใช้แท็บ 4 เพราะได้ครบทั้งโปรเจกต์ ถ้าเป็น Private หรือไม่มี GitHub ให้ใช้แท็บ 3' },
      { t: 'steps', items: [
        { title: 'แท็บ 3: เลือกไฟล์โค้ด', text: 'คลิกหรือลากหลายไฟล์มาวาง หรือวางโค้ดในช่องข้อความ อยากลองก่อนให้กด **โหลดโค้ดตัวอย่าง** แล้วกด **เริ่มสแกนช่องโหว่ Source Code**' },
        { title: 'แท็บ 4: วางลิงก์ Repository', text: 'เช่น `https://github.com/organization/repository` แล้วกด **เริ่มสแกน GitHub Repository** โปรเจกต์ใหญ่อาจใช้เวลาราวครึ่งนาทีหรือมากกว่า' },
        { title: 'อ่านผลจากระดับวิกฤตก่อน', text: 'แต่ละรายการบอกชื่อไฟล์และเลขบรรทัด ส่งให้ทีมพัฒนาดูว่าใช่ปัญหาจริงไหม เพราะบางรายการเป็นไฟล์ทดสอบหรือโค้ดที่ปลอดภัยอยู่แล้ว' },
      ] },
      { t: 'callout', kind: 'note', text: 'ช่อง **เปิดใช้ AI Security Architect** จะส่งโค้ดบางส่วนไปให้ Gemini ถ้าโค้ดเป็นความลับของลูกค้า ไม่ต้องติ๊ก' },

      { t: 'h', id: 'secb-agent', text: 'วิธีใช้แท็บ 5: QA Security AI Agent' },
      { t: 'p', text: 'มี 3 เมนูย่อย ใช้แยกกันได้ ไม่ต้องทำครบ สำหรับเว็บที่มีสมาชิก เมนูที่สำคัญที่สุดคือ **2. Auth Matrix**' },
      { t: 'table', head: ['เมนูย่อย', 'ใช้เมื่อ', 'วิธีใช้'], rows: [
        ['**1. Shift-Left Spec**', 'ยังไม่มีเว็บ มีแต่เอกสารความต้องการหรือ API Spec', 'วางเอกสาร แล้วกดเริ่ม จะได้จุดเสี่ยงและ Test Case ด้านความปลอดภัยไปใช้ต่อ'],
        ['**2. Auth Matrix**', 'เว็บมีสมาชิกหรือหลายสิทธิ์ และอยากรู้ว่าผู้ใช้ทั่วไปเข้าส่วนของ Admin ได้ไหม', 'ใส่ URL เว็บทดสอบ รายการ API และ Token ของบัญชีทดสอบ'],
        ['**3. ZAP Traffic**', 'อยากรู้ว่า Cookie และข้อมูลที่เว็บส่งจริงปลอดภัยไหม', 'ใส่ URL แล้วกดเริ่ม ป้าย OWASP ZAP ต้องไม่ขึ้นว่า Offline'],
      ] },
      { t: 'steps', items: [
        { title: 'Auth Matrix: ขอ Token ของบัญชีทดสอบ', text: 'ขอจากทีมพัฒนาอย่างน้อย 2 บัญชี คือ Admin และผู้ใช้ทั่วไป ถ้าไม่ใส่เลย ผลจะขึ้นว่าสแกนไม่ครบ' },
        { title: 'Auth Matrix: ใส่รายการ API บรรทัดละ 1 รายการ', text: 'เขียนว่าใครควรเข้าได้ เช่น `GET /api/admin/users | admin` หรือกด **ดึงจาก API Collection** แล้วแก้สิทธิ์ให้ตรงกับเว็บจริง' },
        { title: 'Auth Matrix: กดเริ่ม แล้วดูรายการวิกฤต', text: 'ถ้าขึ้นว่า Role ใดเข้าถึง API ที่ไม่ควรเข้าได้ ให้แจ้งทีมพัฒนาทันที' },
      ] },
      { t: 'callout', kind: 'warn', text: 'Auth Matrix เรียก API ทุกรายการที่ใส่ไว้จริง ให้ใช้กับเว็บทดสอบ และอย่าใส่ API ที่ลบข้อมูลถ้าไม่ตั้งใจ' },

      { t: 'h', id: 'secb-choose', text: 'ควรเลือก Scan Profile แบบไหน' },
      { t: 'table', head: ['สถานการณ์ของคุณ', 'เลือก', 'เหตุผล'], rows: [
        ['ตรวจครั้งแรก หรือไม่แน่ใจ', '**Full Web & Multi-Page Crawl** (แนะนำ)', 'ตรวจหลายหน้าในครั้งเดียว และเปิดด้วยเบราว์เซอร์จริงให้เองเมื่อเว็บสร้างหน้าด้วย JavaScript'],
        ['อยากดูผลคร่าว ๆ ทันที', '**Quick Passive & Header Audit**', 'เร็วที่สุด แต่ดูเฉพาะหน้าแรก จึงใช้สรุปทั้งเว็บไม่ได้'],
        ['ใช้ Full Web แล้วพบหน้าน้อยผิดปกติ', '**SPA Headless Browser**', 'บังคับเปิดทุกหน้าด้วยเบราว์เซอร์จริง เหมาะกับเว็บ React / Vue / Svelte'],
        ['อยากได้ความเห็นที่สองจากเครื่องมืออื่น', '**OWASP ZAP Baseline**', 'ตรวจโดยไม่ยิงโจมตี ใช้ได้เมื่อป้าย OWASP ZAP บนหน้าจอไม่ขึ้นว่า Offline'],
        ['ใกล้ส่งมอบ และมีเว็บทดสอบแยก', '**OWASP ZAP Full Active Scan**', 'จำลองการโจมตีจริง อาจทำให้เว็บช้าหรือมีข้อมูลขยะ ใช้กับ Staging / UAT และขออนุญาตเจ้าของระบบก่อน'],
        ['อยากหาการตั้งค่าผิดพลาดที่พบบ่อยอย่างรวดเร็ว', '**Nuclei Fast CVE & Misconfig**', 'เทียบกับรายการปัญหาที่รู้จัก เช่น ไฟล์ที่เปิดเผยและการตั้งค่า TLS ใช้ได้เมื่อ Server ติดตั้ง Nuclei แล้ว'],
      ] },
      { t: 'callout', kind: 'note', text: 'ถ้าตัวเลือกขึ้นว่า **ยังไม่พร้อม** แปลว่า Server ยังไม่มีโปรแกรมที่ใช้สแกนแบบนั้น ให้ใช้ **Full Web** แทน หรือแจ้งผู้ดูแลระบบ' },
      { t: 'callout', kind: 'warn', text: 'มือใหม่ **ไม่ควรเลือก OWASP ZAP Full Active Scan เอง** โดยเฉพาะกับเว็บที่มีลูกค้าใช้งานอยู่ เมื่อกดจากหน้าเว็บ ระบบ **ไม่ได้รอให้ใครอนุมัติ** มีเพียงหน้าต่างให้ยืนยันเมื่อเว็บดูเหมือน Production (การสั่งผ่าน MCP หรือ API Key ต้องมีผู้อนุมัติก่อนตามค่าเริ่มต้น)' },

      { t: 'h', id: 'secb-read', text: 'อ่านผลอย่างไร' },
      { t: 'p', text: 'ดูป้ายใหญ่ด้านบนของผลก่อน แล้วค่อยดูรายการช่องโหว่ด้านล่าง' },
      { t: 'table', head: ['ป้ายที่เห็น', 'แปลว่า', 'ทำอะไรต่อ'], rows: [
        ['**ผ่าน • ปลอดภัย**', 'ไม่พบช่องโหว่ระดับวิกฤต สูง หรือปานกลางในส่วนที่ตรวจ', 'เก็บรายงานไว้ และตรวจซ้ำเมื่อเว็บมีการแก้ไข'],
        ['**ผ่านแบบมีเงื่อนไข • เฝ้าระวัง**', 'มีเรื่องระดับปานกลางที่ควรปรับ', 'ส่งให้ทีมพัฒนาวางแผนแก้'],
        ['**ความเสี่ยงสูง** หรือ **ความเสี่ยงวิกฤต**', 'มีช่องโหว่ที่อาจถูกใช้โจมตีได้', 'แจ้งทีมพัฒนาทันที และยังไม่ควรขึ้นใช้งานจริง'],
        ['**สแกนไม่ครบ**', 'ระบบตรวจบางส่วนไม่ได้ จึงไม่ให้คะแนน ไม่ได้แปลว่าเว็บไม่ปลอดภัย', 'อ่านสาเหตุใต้ป้าย แล้วดูวิธีแก้ในหัวข้อถัดไป'],
      ] },
      { t: 'table', head: ['ระดับ', 'ความหมายแบบง่าย', 'ควรแก้เมื่อไร'], rows: [
        ['**วิกฤต**', 'เหมือนประตูบ้านเปิดทิ้งไว้ เช่น รหัสลับหลุด', 'ทันที'],
        ['**สูง**', 'เหมือนกุญแจประตูพัง ใช้โจมตีได้จริง', 'ก่อนขึ้นใช้งานจริง'],
        ['**ปานกลาง**', 'ขาดชั้นป้องกันบางอย่าง ทำให้การโจมตีอื่นได้ผลง่ายขึ้น', 'ในรอบพัฒนาถัดไป'],
        ['**ต่ำ / ข้อมูล**', 'ความเสี่ยงน้อย หรือเป็นข้อมูลให้ทราบ', 'เมื่อสะดวก แต่ควรอ่านรายละเอียดก่อนข้าม'],
      ] },

      { t: 'h', id: 'secb-review', text: 'เว็บเรามีการป้องกันครบไหม' },
      { t: 'p', text: 'เปิดแท็บ **การป้องกันที่ควรมี** ระบบจะดูว่าเว็บทำอะไรได้ เช่น เข้าสู่ระบบ รับชำระเงิน หรืออัปโหลดไฟล์ แล้วบอกว่าเว็บแบบนี้ควรมีอะไร เช่น **2FA** หรือ **Payment Gateway** (มีเฉพาะการสแกนแบบ Full Web และ SPA Headless Browser)' },
      { t: 'table', head: ['สถานะ', 'แปลว่า', 'ทำอะไรต่อ'], rows: [
        ['**พบแล้ว**', 'เห็นร่องรอยว่าเว็บมีการป้องกันนี้', 'ให้ทีมทดสอบว่าใช้งานได้จริง'],
        ['**ยังไม่พบ ต้องยืนยัน**', 'มองจากภายนอกไม่เห็น อาจไม่มี หรืออาจอยู่ฝั่ง Server', 'ถามทีมพัฒนาว่ามีหรือไม่ ถ้าไม่มีให้วางแผนเพิ่ม'],
        ['**ต้องทดสอบเอง**', 'เครื่องมือตรวจให้ไม่ได้', 'เปิด **วิธีทดสอบเจาะระบบด้วยตนเอง** แล้วทำตามบน Staging / UAT'],
      ] },

      { t: 'h', id: 'secb-incomplete', text: 'ถ้าขึ้นว่า "สแกนไม่ครบ"' },
      { t: 'table', head: ['สาเหตุที่ระบบแจ้ง', 'วิธีแก้'], rows: [
        ['มีหน้าที่ต้องเข้าสู่ระบบ', 'ตั้งค่าการยืนยันตัวตนตามหัวข้อ "ตรวจหน้าหลังเข้าสู่ระบบ" แล้วสแกนใหม่'],
        ['ยังมีหน้าที่ไม่ได้ตรวจ (ตั้งไว้สูงสุด … หน้า)', 'เพิ่ม **จำนวนหน้าสูงสุดที่ตรวจ** ได้ถึง `500` แล้วสแกนใหม่'],
        ['ยังมีหน้าที่ไม่ได้ตรวจ (หมดเวลา)', 'เว็บใหญ่หรือช้าเกินเวลาที่กำหนด ให้สแกนแยกโดยใส่ URL ของแต่ละส่วน หรือปรึกษาผู้ดูแลระบบ'],
        ['เปิดไม่สำเร็จ หรือเว็บจำกัดจำนวนคำขอ', 'ตรวจว่าเปิดเว็บได้ตามปกติ รอสักครู่แล้วสแกนใหม่ ถ้ายังไม่ได้ให้แจ้งผู้ดูแลเว็บ'],
      ] },

      { t: 'h', id: 'secb-login', text: 'ตรวจหน้าหลังเข้าสู่ระบบ (ทำทีหลังได้)' },
      { t: 'p', text: 'การสแกนครั้งแรกเห็นเฉพาะหน้าที่ทุกคนเปิดได้ ถ้าเว็บมีระบบสมาชิกหรือหลังบ้าน ควรสแกนอีกรอบแบบเข้าสู่ระบบ' },
      { t: 'steps', items: [
        { title: 'เตรียมบัญชีทดสอบ', text: 'ใช้บัญชีที่สร้างไว้ทดสอบบน Staging / UAT อย่าใช้บัญชีของลูกค้าหรือบัญชีผู้ดูแลระบบจริง' },
        { title: 'ถามทีมพัฒนาว่าเว็บเข้าสู่ระบบแบบไหน', text: 'ส่งคำถามนี้ได้เลย: "เว็บนี้ใช้ Session Cookie, Bearer Token, Basic Auth หรือ API Key และขอค่าของบัญชีทดสอบสำหรับสแกนความปลอดภัยได้ไหม"' },
        { title: 'กดเปิด "ตั้งค่าการยืนยันตัวตน (Authentication & Custom Headers)"', text: 'เลือกรูปแบบตามที่ทีมพัฒนาบอก วางค่าที่ได้มา แล้วกดเริ่มสแกน' },
        { title: 'ตรวจว่าเข้าสู่ระบบได้จริง', text: 'เปิดแท็บ **หน้าเว็บที่สำรวจ** ควรเห็นหน้าหลังเข้าสู่ระบบ ถ้ายังแจ้งว่าต้องเข้าสู่ระบบ ค่าที่ใส่อาจหมดอายุหรือไม่ตรงรูปแบบ' },
      ] },
      { t: 'callout', kind: 'note', text: 'เว็บที่เก็บการเข้าสู่ระบบไว้ใน **localStorage** ของเบราว์เซอร์ ระบบยังสแกนหน้าหลังเข้าสู่ระบบได้ไม่ครบ ให้ทีมพัฒนาช่วยตรวจส่วนนั้นเพิ่ม' },

      { t: 'h', id: 'secb-after', text: 'ได้ผลแล้วทำอะไรต่อ' },
      { t: 'steps', items: [
        { title: 'เริ่มจากระดับวิกฤตและสูง', text: 'กดกรองตามระดับ แล้วอ่าน **แนวทางแก้ไข** ในแต่ละรายการ ไม่จำเป็นต้องเข้าใจศัพท์เทคนิคทั้งหมด' },
        { title: 'ส่งให้ทีมพัฒนา', text: 'กด **ส่ง Issue** หรือ **คัดลอกวิธีแก้** ในรายการนั้น หรือส่งไฟล์จากปุ่ม **ออกรายงาน Excel (.xlsx)** ทั้งชุด' },
        { title: 'สแกนซ้ำหลังแก้เสร็จ', text: 'ใช้ URL และ Scan Profile เดิม เพื่อเทียบกับรอบก่อนว่าเรื่องไหนแก้แล้วหรือยังเหลืออยู่' },
      ] },

      { t: 'h', id: 'secb-check', text: 'เช็กลิสต์ก่อนกดสแกน' },
      { t: 'list', items: [
        'เป็นเว็บของเรา หรือได้รับอนุญาตแล้ว',
        'เลือกโครงการถูกต้อง และ URL เปิดได้จริง',
        'มาตรฐานเป็น **OWASP Top 10 (2021)** ถ้าเป็นการตรวจครั้งแรก',
        'Scan Profile เป็น **Full Web & Multi-Page Crawl**',
        'ถ้าใส่ข้อมูลเข้าสู่ระบบ ต้องเป็นบัญชีทดสอบเท่านั้น',
      ] },
      { t: 'callout', kind: 'tip', text: 'ผล "ผ่าน" แปลว่าไม่พบปัญหาในส่วนที่ระบบตรวจได้ **ไม่ได้รับประกันว่าเว็บปลอดภัย 100%** ถ้าเว็บเก็บข้อมูลส่วนบุคคลหรือรับชำระเงิน ควรให้ผู้เชี่ยวชาญทดสอบเจาะระบบ (Penetration Test) เพิ่ม ส่วนรายละเอียดทุกโหมดและทุกปุ่ม ดูได้ที่หน้า **QA Security**' },
    ]
  },

  // ───────────────────────────── QA Security ─────────────────────────────
  {
    id: 'qa-security', group: 'quality', title: 'QA Security', icon: 'shield', agentView: 'qa_security',
    summary: 'สแกนช่องโหว่ 5 โหมด (DAST, API, SAST, GitHub, 3-Layer AI Agent) ตาม OWASP พร้อม Auth Matrix และ ZAP',
    tags: ['security', 'owasp', 'zap', 'dast', 'sast', 'gitleaks', 'trivy', 'nuclei', 'auth matrix', 'ดร.ภูผา'],
    blocks: [
      { t: 'lead', text: 'คู่มือการใช้งาน **QA Security Scanner — Universal Web DAST, API & Code Audit** สำหรับตรวจช่องโหว่ตามมาตรฐาน OWASP Top 10 / ASVS ครบ **5 โหมด**: สแกนเว็บไซต์จริง (Live Web & SPA), สแกนคลัง API โครงการ, สแกน Source Code / อัปโหลดไฟล์, สแกน GitHub Repository, และ **QA Security AI Agent (3-Layer)** (Shift-Left Spec, Auth Matrix สลับสิทธิ์, ZAP Traffic) พร้อมออกรายงาน Excel / HTML / SARIF และใบรับรองความปลอดภัย (PDF Certificate)' },
      { t: 'callout', kind: 'tip', text: 'ไม่เคยตรวจความปลอดภัยเว็บมาก่อน? เริ่มจากหน้า **QA Security สำหรับมือใหม่** ก่อน มีวิธีใช้ทุกแท็บและบอกว่าต้องทำกี่แท็บถึงจะพอ' },
      { t: 'agent', view: 'qa_security' },
      { t: 'engines', items: [
        { name: 'QA Security Agent (3-Layer)', file: 'qa_security_agent.py', text: '6 หมวดมาตรฐาน → Shift-Left Spec / Auth Matrix / ZAP Traffic → Quality Gate' },
        { name: 'Security Scanner Engine', file: 'security_scanner_engine.py', text: 'Deterministic Web DAST / API / SAST + ส่งออก Excel, HTML, SARIF, PDF Certificate' },
        { name: 'OWASP ZAP Engine', file: 'zap_scanner_engine.py', text: 'Allowlist, ระบบเตือนและกันยิง Production พร้อม HITL Approval' },
        { name: 'DevSecOps Starter Stack', file: 'devsecops_starter_stack.py', text: 'Gitleaks (Secret), Trivy (Dependency), Nuclei (Template), OWASP ZAP' },
      ] },

      { t: 'h', id: 'sec-entry', text: 'ทางเข้าเมนู & เงื่อนไขก่อนเริ่ม' },
      { t: 'list', items: [
        '**ทางเข้า:** แถบเมนูซ้ายหมวด **Quality & Testing → QA Security** (ดร.ภูผา ปราการนิรภัย) หรือกดปุ่ม **Security** จากการ์ด Spectra Agents Bridge ใน **QA Test Automation**',
        '**สิทธิ์ผู้ใช้งาน (Role):** ใช้ได้ทั้ง **User** และ **Admin** ที่มีสิทธิ์เมนู `qa_security` และสิทธิ์เข้าถึงโครงการนั้น',
        '**เงื่อนไขก่อนเริ่ม:** ได้รับอนุญาตจากเจ้าของระบบเป้าหมายก่อนสแกน (แนะนำให้ทดสอบบน Staging / UAT / Localhost ก่อนเสมอ) หากสแกนระบบหลัง Login ให้เตรียม Bearer Token, Cookie, Basic Auth หรือ API Key',
      ] },
      { t: 'media', src: '/docs/screenshots/qa-security.png', alt: 'หน้าจอ QA Security แสดง 5 โหมดสแกน มาตรฐาน OWASP และผลลัพธ์ช่องโหว่', caption: 'หน้าจอจริง QA Security — เลือก 5 โหมดการตรวจสอบ, มาตรฐานอ้างอิง, ตั้งค่า Authentication และแผงรายงานผลช่องโหว่', badge: 'หน้าจอจริง • QA Security' },

      { t: 'h', id: 'sec-scan', text: 'ขั้นตอนที่ 1 — เลือกโหมด มาตรฐาน และตั้งค่าเป้าหมายการสแกน' },
      { t: 'steps', items: [
        { title: 'เลือกโหมดการตรวจสอบ (5 การ์ดด้านบน)', text: '1) **สแกนเว็บไซต์จริง (Live Web & SPA)** 2) **สแกนคลัง API โครงการ** 3) **สแกน Source Code / อัปโหลดไฟล์** 4) **สแกน GitHub Repository** 5) **QA Security AI Agent (3-Layer)**' },
        { title: 'เลือก "มาตรฐานความปลอดภัยที่ใช้อ้างอิง (Security Standards)"', text: 'คลิก Dropdown เพื่อเลือกได้มากกว่า 1 มาตรฐานพร้อมกัน (มีปุ่ม **เลือกทั้งหมด** และ **ค่าเริ่มต้น** คือ OWASP Top 10) วิธีจับคู่ดูที่หน้า **QA Security สำหรับมือใหม่** หัวข้อ "ควรเลือกมาตรฐานไหน คู่กับอันไหน"' },
        { title: 'กรอกเป้าหมายฝั่งซ้ายตามโหมดที่เลือก', text: '**เว็บจริง:** กรอก URL (หรือกดทางลัด `Local Backend (:5000)`, `Local Frontend (:5173)`, `example.com`) เลือก **Scan Profile** (เช็กป้ายสถานะ `OWASP ZAP`) และ **จำนวนหน้าสูงสุดที่ตรวจ** (`1–500`, ค่าเริ่มต้น `300`) | **คลัง API:** เลือก API Collection + Base URL | **Source Code:** เลือกภาษาแล้วลากไฟล์มาวางหรือวางโค้ด (ลองได้ด้วย **โหลดโค้ดตัวอย่าง**) | **GitHub:** วาง Public Repo URL' },
        { title: 'ตั้งค่า Authentication (สำหรับเว็บ/API ที่ต้อง Login)', text: 'คลิกเปิด **ตั้งค่าการยืนยันตัวตน (Authentication & Custom Headers)** เลือกรูปแบบ (`Bearer Token`, `Cookie`, `Basic Auth`, `API Key`) และเพิ่ม Header เสริมด้วย **+ เพิ่ม Header**' },
        { title: 'เลือก AI Enrichment (ไม่บังคับ) แล้วกดเริ่มสแกน', text: 'ติ๊ก **เปิดใช้ AI Security Architect วิเคราะห์เชิงลึกเพิ่มเติม** หากต้องการคำแนะนำจาก Gemini เพิ่มเติม แล้วกดปุ่ม **เริ่มสแกน...** (กด **หยุดการสแกน (Cancel Scan)** ได้ระหว่างรัน)' },
      ] },

      { t: 'h', id: 'sec-agent', text: 'ขั้นตอนที่ 2 — ใช้งานโหมด QA Security AI Agent (3-Layer)' },
      { t: 'steps', items: [
        { title: '1. Shift-Left Spec', text: 'วางเอกสาร SRS, User Story หรือ Swagger/OpenAPI (หรือกด **โหลดตัวอย่าง Spec**) เพื่อวิเคราะห์จุดเสี่ยง IDOR, Parameter Tampering, Role Bypass ตั้งแต่ขั้นออกแบบ พร้อมสร้าง Security Test Cases' },
        { title: '2. Auth Matrix', text: 'กรอก **Staging / UAT Base URL** (บล็อก Production อัตโนมัติ), ใส่รายการ Endpoint (`METHOD /path | allowed_roles` หรือกด **ดึงจาก API Collection**), กรอก Token ของ **Admin / User A / User B (IDOR Check) / Revoked Token** (กด **จำ Token ในเซสชัน** หรือ **ล้าง Token** ได้) เพื่อทดสอบการสลับสิทธิ์' },
        { title: '3. ZAP Traffic', text: 'กรอก **Target URL ใน OWASP ZAP Proxy** ติ๊กตัวเลือก **รัน Playwright E2E วิ่งผ่าน OWASP ZAP Passive Proxy** เพื่อดัก SPA/Cookies และตรวจหา Sensitive Data Exposure' },
      ] },

      { t: 'h', id: 'sec-results', text: 'ขั้นตอนที่ 3 — อ่านผล ส่งออกรายงาน ออกใบรับรอง และส่ง Issue' },
      { t: 'steps', items: [
        { title: 'อ่านคะแนน Security Posture และกรองตามความรุนแรง', text: 'ดูเกรด (`A–F`) และคะแนน `/100` พร้อมปุ่มกรอง **ทั้งหมด / วิกฤต / สูง / ปานกลาง / ต่ำ / ข้อมูล** และแถบเปรียบเทียบผลสแกนก่อนหน้า (Security Diff)' },
        { title: 'สำรวจผลลัพธ์', text: 'สลับดูแท็บผลลัพธ์ (**ช่องโหว่ & วิธีแก้ไข**, **Header ความปลอดภัยและ TLS**, **หน้าเว็บที่สำรวจ**, **การป้องกันที่ควรมี** (เทียบสิ่งที่เว็บทำได้กับการป้องกัน เช่น 2FA และ Payment Gateway), **รายงานฉบับเต็ม**) ผลแสดงเป็นภาษาไทย กด **ดูต้นฉบับอังกฤษ** ได้เมื่อมีต้นฉบับ หรือกด **ส่ง Issue** ไปยัง Jira / GitHub / Slack / Teams' },
        { title: 'ส่งออกรายงานและออกใบรับรอง', text: 'กด **ออกรายงาน Excel (.xlsx)**, **รายงาน HTML**, ส่งออก **SARIF / JSON / Markdown**, เปิดโค้ด Pipeline จากปุ่ม **CI/CD Gate**, หรือกด **ออกใบรับรองความปลอดภัย (Certificate)** (เมื่อผ่านเกณฑ์) เพื่อกรอกชื่อผู้ลงนามและพิมพ์ PDF Certificate' },
        { title: 'ดูประวัติและสแกนซ้ำ', text: 'กด **ประวัติการสแกน (n)** บนแถบด้านบนเพื่อเปิดดูผลสแกนย้อนหลัง หรือกด **สแกนซ้ำ** / **สแกนเป้าหมายนี้ซ้ำอีกครั้ง**' },
      ] },

      { t: 'h', id: 'sec-fields', text: 'คู่มืออธิบายทุก Field / ปุ่ม / ตัวเลือก' },
      { t: 'table', head: ['Field / ปุ่ม / แถบเครื่องมือ', 'ประเภท / ค่าที่รับ', 'หน้าที่และผลลัพธ์'], rows: [
        ['5 โหมดการตรวจสอบ (Live Web / API / Code / GitHub / 3-Layer AI)', 'Mode Selector Tabs', 'เปลี่ยนประเภทเป้าหมายและเอนจินการตรวจสอบความปลอดภัย'],
        ['มาตรฐานความปลอดภัยที่ใช้อ้างอิง', 'Multi-select Dropdown', 'เลือกมาตรฐาน Compliance (OWASP Top 10 ฯลฯ) พร้อมปุ่ม เลือกทั้งหมด / ค่าเริ่มต้น'],
        ['URL เว็บไซต์เป้าหมาย / Scan Profile / จำนวนหน้าสูงสุดที่ตรวจ', 'URL + Select + Number (1–500)', 'กำหนดเป้าหมาย Web DAST, ความลึก (Quick Passive / ZAP Baseline / ZAP Active / Nuclei) และจำนวนหน้า'],
        ['ตั้งค่าการยืนยันตัวตน (Authentication & Custom Headers)', 'Accordion (Bearer / Cookie / Basic / API Key)', 'ส่ง Credential และ Custom HTTP Headers สำหรับสแกนระบบหลัง Login'],
        ['1. Shift-Left Spec / 2. Auth Matrix / 3. ZAP Traffic', 'Sub-tabs (โหมด 3-Layer AI)', 'ตรวจ Spec ก่อนเขียนโค้ด, ทดสอบสลับสิทธิ์ 4 Role Token, และตรวจ Traffic ผ่าน ZAP Proxy'],
        ['เปิดใช้ AI Security Architect วิเคราะห์เชิงลึกเพิ่มเติม', 'Checkbox Toggle (Optional)', 'เสริมคำแนะนำจาก Gemini บนผลสแกน Deterministic 100%'],
        ['เริ่มสแกน... / หยุดการสแกน (Cancel Scan)', 'Primary / Cancel Buttons', 'เริ่มหรือยกเลิกการสแกน พร้อมแสดงระยะการทำงานแบบ Real-time'],
        ['ปุ่มกรองระดับ (วิกฤต–ข้อมูล)', 'Filter Chips', 'กรองรายการช่องโหว่ตามระดับความรุนแรง'],
        ['ออกรายงาน Excel (.xlsx) / รายงาน HTML / SARIF / CI/CD Gate', 'Export & Modal Buttons', 'ส่งออกรายงานหลายรูปแบบ และคัดลอกสคริปต์ GitHub Actions / GitLab CI Gate'],
        ['ออกใบรับรองความปลอดภัย (Certificate)', 'Modal Button', 'กรอก Signatory, Title, Organization เพื่อออก PDF Security Verification Certificate'],
        ['ประวัติการสแกน (n) / ล้างผลลัพธ์ปัจจุบัน / วิธีใช้งาน (Info)', 'Top Bar Controls', 'เปิดดูประวัติสแกนย้อนหลัง, ล้างหน้าจอผลลัพธ์, หรือเปิดคู่มือย่อในหน้า'],
      ] },

      { t: 'h', id: 'sec-next', text: 'ผลลัพธ์ การเชื่อมต่อไปเมนูถัดไป และข้อควรระวัง' },
      { t: 'list', items: [
        '**ผลลัพธ์:** คะแนน Security Posture (เกรด A–F), รายการช่องโหว่พร้อมแนวทางแก้ไข, ไฟล์ Excel / HTML / SARIF, และใบรับรอง PDF Certificate',
        '**เชื่อมต่อเมนูถัดไป:** คะแนน Security Posture และ Blockers จะถูกส่งไปคำนวณอัตโนมัติในหน้า **Release & Ops Hub (แท็บ Release Go / No-Go และ Traceability Matrix)**',
      ] },
      { t: 'callout', kind: 'warn', text: 'หากระบบตรวจพบว่าเป้าหมายเป็นโดเมน **Production (PRD)** ระบบจะแสดงแถบเตือนความเสี่ยงสูง — สำหรับระบบใช้งานจริงควรเลือก **สลับใช้ ZAP Baseline (ปลอดภัยกว่า)** หรือ **Quick Passive** และใช้ **ยืนยันยิง Active Scan** เฉพาะเมื่อได้รับอนุญาตเป็นลายลักษณ์อักษรแล้วเท่านั้น' },
    ]
  },

  // ───────────────────────────── Release & Ops Hub ─────────────────────────────
  {
    id: 'release-hub', group: 'quality', title: 'Release & Ops Hub', icon: 'check-circle',
    summary: 'ตัดสินใจ Go / No-Go, Traceability & Impact, ซิงค์ Issue (Jira/GitHub/Slack/Teams) และ AI Observability',
    tags: ['release', 'go no-go', 'sign-off', 'traceability', 'impact', 'jira', 'slack', 'teams', 'observability'],
    blocks: [
      { t: 'lead', text: 'คู่มือการใช้งาน **Release Readiness & Platform Ops Hub** ศูนย์รวมข้อมูลจากทุกเมนูเพื่อประเมินความพร้อม **Go / No-Go** ก่อนปล่อยระบบขึ้น Production ออกเอกสาร **Release Sign-Off (HTML/PDF)** วิเคราะห์ผลกระทบเมื่อมีการแก้ Requirement (Change Impact) ส่ง Issue เข้า Jira / GitHub / Slack / Teams ในคลิกเดียว และติดตามงบประมาณ AI พร้อม Smart Model Router' },
      { t: 'engines', items: [
        { name: 'Platform Intelligence', file: 'platform_intelligence.py', text: 'Go/No-Go Readiness Engine, Requirement Traceability Matrix, Change Impact, Issue Sync และ Model Router' },
      ] },

      { t: 'h', id: 'rh-entry', text: 'ทางเข้าเมนู & เงื่อนไขก่อนเริ่ม' },
      { t: 'list', items: [
        '**ทางเข้า:** แถบเมนูซ้ายหมวด **Quality & Testing → Release & Ops Hub**',
        '**สิทธิ์ผู้ใช้งาน (Role):** เข้าใช้งานได้ทั้ง **Admin** และ **User** ที่มีสิทธิ์เข้าถึงอย่างน้อย 1 เมนูในระบบ',
        '**เงื่อนไขก่อนเริ่ม:** เลือกโครงการที่ต้องการในแถบ Sidebar — ยิ่งโครงการมีผลตรวจจาก **QA Consult**, **API Collections**, **QA Security** และ Structured Requirements ครบถ้วน คะแนน Readiness และ Traceability Matrix ยิ่งแม่นยำ',
      ] },
      { t: 'media', src: '/docs/screenshots/release-hub.png', alt: 'หน้าจอ Release & Ops Hub แสดงคะแนน Go/No-Go และ 4 แท็บหลัก', caption: 'หน้าจอจริง Release & Ops Hub — แบนเนอร์ตัดสินใจ Go/No-Go, การ์ด KPI 3 แกน และ 4 แท็บจัดการ Release Ops', badge: 'หน้าจอจริง • Release & Ops Hub' },

      { t: 'h', id: 'rh-tabs', text: 'ขั้นตอนการใช้งานครบทั้ง 4 แท็บ' },
      { t: 'steps', items: [
        { title: 'แท็บ 1 — 1. Release Go / No-Go', text: 'ตรวจสอบแบนเนอร์ตัดสินใจ (**GO / CONDITIONAL / NO-GO**), คะแนน **Readiness Score (/100)**, เหตุผลประกอบ และ KPI 3 แกน (**Security Posture**, **API Collection Coverage**, **QA Artifacts & Reqs**) จากนั้นกดปุ่ม **ดาวน์โหลด Release Sign-Off (HTML/PDF)** มุมขวาบนเพื่อใช้ลงนามปล่อยระบบ' },
        { title: 'แท็บ 2 — 2. Traceability & Impact', text: 'ในส่วน **Requirement Change Impact Analysis** พิมพ์การเปลี่ยนแปลงที่ต้องการ เช่น `แก้ไขระบบ Login / เพิ่มการอัปโหลดสลิป` แล้วกด **วิเคราะห์ผลกระทบ** เพื่อดู Requirement ที่กระทบและชุด Security & Regression ที่ต้องรันซ้ำ — ด้านล่างแสดงตาราง **Requirement Traceability Matrix** (`Req ID → Title → Linked APIs → Security Findings → Status`)' },
        { title: 'แท็บ 3 — 3. Issue Tracker Sync', text: 'เลือก **ปลายทาง (Provider)** (`GitHub Issues`, `Jira (Bug Ticket)`, `Slack Webhook`, `Microsoft Teams Webhook`), เลือก **ความรุนแรง (Severity)**, กรอก **หัวข้อ Issue**, **ตำแหน่งเป้าหมาย (URL / Endpoint)**, **รายละเอียด**, และ **แนวทางแก้ไข (Remediation)** → กด **Preview Payload** เพื่อตรวจโครงสร้างข้อมูลก่อน แล้วกด **ส่งเข้า [PROVIDER]**' },
        { title: 'แท็บ 4 — 4. AI Observability & Jobs', text: 'ตรวจสอบ **AI Acceptance Rate**, **Monthly AI Budget (฿)** และ **Background Job Queue** (`Running / Queued / Done`) — ใช้เครื่องมือ **Smart Model Router** เลือกประเภทงาน (`แปลภาษา`, `งาน QA ทั่วไป`, `Business Logic / Security`, `Deep SAST`) ใส่จำนวนตัวอักษร Input แล้วกด **คำนวณโมเดล** เพื่อดูโมเดลที่คุ้มค่าที่สุด' },
      ] },

      { t: 'h', id: 'rh-fields', text: 'คู่มืออธิบายทุก Field / ปุ่ม / ตัวเลือก' },
      { t: 'table', head: ['Field / ปุ่ม / แถบเครื่องมือ', 'ประเภท / ค่าที่รับ', 'หน้าที่และผลลัพธ์'], rows: [
        ['รีเฟรชข้อมูล', 'Header Outline Button', 'โหลดข้อมูล Readiness, Traceability และ Observability ใหม่พร้อมกันทุกแท็บ'],
        ['ดาวน์โหลด Release Sign-Off (HTML/PDF)', 'Header Primary Button', 'ส่งออกเอกสารสรุปผล Go/No-Go พร้อมคะแนนและหลักฐานสำหรับลงนามปล่อยระบบ'],
        ['1. Release Go / No-Go | 2. Traceability & Impact | 3. Issue Tracker Sync | 4. AI Observability & Jobs', 'Main Tabs', 'สลับระหว่าง 4 โมดูลหลักของ Release & Ops Hub'],
        ['ช่องพิมพ์การเปลี่ยนแปลง + วิเคราะห์ผลกระทบ', 'Text Input + Primary Button (แท็บ 2)', 'วิเคราะห์ว่า Change Request กระทบ Requirement ใดและต้องรัน Security Check ชุดไหนซ้ำ'],
        ['ปลายทาง (Provider) / ความรุนแรง (Severity)', 'Dropdowns (แท็บ 3)', 'เลือก GitHub / Jira / Slack / MS Teams และระดับ Critical / High / Medium / Low'],
        ['หัวข้อ Issue / ตำแหน่งเป้าหมาย / รายละเอียด / แนวทางแก้ไข', 'Text Inputs & Textareas (แท็บ 3)', 'กรอกรายละเอียด Defect หรือช่องโหว่ที่จะส่งไปยัง Issue Tracker'],
        ['Preview Payload / ส่งเข้า <Provider>', 'Outline & Primary Buttons (แท็บ 3)', 'ดูตัวอย่าง JSON Payload (ใช้งานได้แม้ยังไม่ตั้ง Token ใน `.env`) หรือยิงส่งเข้าปลายทางจริง'],
        ['Smart Model Router (ประเภทงาน + Input chars + คำนวณโมเดล)', 'Select + Number + Button (แท็บ 4)', 'คำนวณโมเดล AI ที่เหมาะสม, Tier และ % การประหยัดต้นทุน Token'],
      ] },

      { t: 'h', id: 'rh-next', text: 'ผลลัพธ์ การเชื่อมต่อไปเมนูถัดไป และข้อควรระวัง' },
      { t: 'list', items: [
        '**ผลลัพธ์:** เอกสาร **Release Sign-Off (HTML/PDF)**, รายการผลกระทบจากการแก้ Requirement, Ticket/Alert บน Jira/GitHub/Slack/Teams และรายงานงบประมาณ AI รายเดือน',
        '**เชื่อมต่อเมนูถัดไป:** หากผลเป็น **NO-GO** หรือพบ Security Blockers ให้กลับไปแก้ที่ **QA Security** / **QA Consult** / **QA Test Automation** แล้วกด **รีเฟรชข้อมูล** เพื่อประเมินใหม่',
      ] },
      { t: 'callout', kind: 'info', text: 'หากยังไม่ได้ตั้งค่า Webhook หรือ Token ของ Jira / GitHub / Slack / MS Teams ในไฟล์ `.env` ระบบยังคงอนุญาตให้กด **Preview Payload** เพื่อคัดลอกข้อความที่จัดรูปแบบแล้วไปวางแจ้งทีมพัฒนาได้ทันที' },
    ]
  },

  // ───────────────────────────── QA Research ─────────────────────────────
  {
    id: 'qa-research', group: 'quality', title: 'QA Research', icon: 'search', agentView: 'qa_research',
    summary: 'ถาม-ตอบเชิงลึกจากเอกสารและผล Cross-Agent พร้อม 5 Research Lens และแหล่งอ้างอิง',
    tags: ['research', 'lens', 'deep research', 'gap audit', 'change impact', 'voice', 'ดร.เมธาวี'],
    blocks: [
      { t: 'lead', text: 'คู่มือการใช้งาน **QA Research** ห้องค้นคว้าและถาม-ตอบเชิงลึกจากเอกสาร Knowledge Base, Requirements, ผลตรวจ QA Consult, System Diagram และ Test Case ทั้งหมดของโครงการ มาพร้อม **5 โหมดการวิเคราะห์ (Research Lens)** แหล่งอ้างอิงที่คลิกตรวจสอบต้นฉบับได้ การป้อนคำถามด้วยเสียง (ไทย/อังกฤษ) และการส่งต่อคำตอบไปยังเมนูสร้างเอกสารหรือ Automation ได้ในคลิกเดียว' },
      { t: 'agent', view: 'qa_research' },

      { t: 'h', id: 'res-entry', text: 'ทางเข้าเมนู & เงื่อนไขก่อนเริ่ม' },
      { t: 'list', items: [
        '**ทางเข้า:** แถบเมนูซ้ายหมวด **Quality & Testing → QA Research** (ดร.เมธาวี วิจัยพัฒน์)',
        '**สิทธิ์ผู้ใช้งาน (Role):** ใช้ได้ทั้ง **User** และ **Admin** ที่มีสิทธิ์เมนู `qa_research` และสิทธิ์เข้าถึงโครงการนั้น',
        '**เงื่อนไขก่อนเริ่ม:** เลือกโครงการที่มีเอกสารใน **Knowledge Base** อย่างน้อย 1 ไฟล์ (หากยังไม่มี ระบบจะแสดงหน้าจอแนะนำพร้อมปุ่มลัด **ไปอัปโหลดเอกสารที่ Knowledge Base**)',
      ] },
      { t: 'media', src: '/docs/screenshots/qa-research.png', alt: 'หน้าจอ QA Research แสดงแถบ 5 Research Lens ดัชนีฐานความรู้ และพื้นที่ถาม-ตอบ', caption: 'หน้าจอจริง QA Research — แถบเครื่องมือซ้าย (5 Research Lens, ดัชนีฐานความรู้, ขอบเขตเอกสาร) และพื้นที่สนทนาพร้อมปุ่มส่งต่อ', badge: 'หน้าจอจริง • QA Research' },

      { t: 'h', id: 'res-lenses', text: 'เลือกโหมดการวิเคราะห์ (5 Research Lens)' },
      { t: 'table', head: ['Research Lens', 'ใช้เมื่อ', 'ผลลัพธ์ที่ได้'], rows: [
        ['Deep QA Research', 'ต้องการสังเคราะห์คำตอบเชิงลึกจากเอกสารทุกแหล่งและผล Cross-Agent', 'คำตอบแบบมีโครงสร้างครบถ้วนพร้อมแหล่งอ้างอิงทุกไฟล์'],
        ['Gap & Risk Audit', 'เปรียบเทียบ Requirement, Test Case และผล QA Consult เพื่อหาช่องโหว่', 'รายการจุดขัดแย้ง ความเสี่ยง และสิ่งที่ตกหล่น'],
        ['Test Scenarios', 'ต้องการระดมสมองสร้างกรณีทดสอบจาก Business Rules', 'ชุด Positive / Negative / Boundary Test Scenarios'],
        ['Change Impact', 'มี Change Request และต้องการประเมินผลกระทบก่อนลงมือแก้', 'รายการหน้าจอ, API, เอกสาร และ Test Case ที่ต้องกระทบและต้อง Regression'],
        ['Quick Lookup', 'ต้องการคำตอบสั้น กระชับ ตรงประเด็น', 'คำตอบรูปแบบตารางหรือรายการสั้นพร้อมชื่อเอกสารอ้างอิง'],
      ] },

      { t: 'h', id: 'res-steps', text: 'ขั้นตอนการค้นคว้าและการนำคำตอบไปใช้งานต่อ' },
      { t: 'steps', items: [
        { title: 'ตรวจและอัปเดตดัชนีฐานความรู้ (แถบซ้าย)', text: 'ดูสรุป **ดัชนีฐานความรู้** (`เอกสาร · Reqs · Audits`) กด **ดูทั้งหมด** เพื่อขยายดูรายละเอียดครบ 6 แหล่ง (Knowledge Base, Requirements, QA Documents, Consult Audits, System Diagram, Test Cases) และกดไอคอนรีเฟรช **อัปเดตดัชนีเอกสาร** หลังอัปโหลดไฟล์ใหม่' },
        { title: 'เลือก Lens และจำกัดขอบเขตเอกสาร (ไม่บังคับ)', text: 'คลิกเลือก 1 ใน 5 โหมดใน **โหมดการวิเคราะห์ (Lens)** — หากต้องการค้นหาเฉพาะบางไฟล์ ให้ติ๊กไฟล์ในส่วน **ขอบเขตเอกสาร** (ใช้ช่อง **กรองชื่อเอกสาร...** หรือปุ่ม **เลือกทั้งหมด / ล้าง** ได้)' },
        { title: 'ถามคำถาม (พิมพ์หรือใช้เสียง)', text: 'คลิกคำถามแนะนำบนหน้าจอ หรือพิมพ์คำถามในช่องด้านล่าง (กด `Shift+Enter` เพื่อขึ้นบรรทัดใหม่) หรือกดปุ่มไมโครโฟน **ป้อนคำถามด้วยเสียง** (สลับภาษาด้วยปุ่ม **TH / EN**) แล้วกด **ค้นคว้า** (กด **หยุด** ได้ขณะกำลังสตรีมคำตอบ)' },
        { title: 'ตรวจสอบแหล่งอ้างอิง (Grounded Sources)', text: 'ใต้คำตอบแต่ละข้อจะมีแถบ **แหล่งอ้างอิง (n แหล่ง · m ส่วนข้อความ)** คลิกป้ายชื่อแหล่งอ้างอิงเพื่อเปิด Popover แล้วเลือก **จำกัดการค้นหาเฉพาะไฟล์นี้**, **เปิดผัง QA Diagram**, หรือ **เปิดผลตรวจ QA Consult**' },
        { title: 'นำคำตอบไปใช้ต่อและส่งออก', text: 'ใต้คำตอบมีปุ่มลัด **คัดลอก**, **ส่งไปสร้างเอกสาร** (เปิด QA Document Creation พร้อมข้อมูล), และ **ส่งต่อไปวางแผน Automate** (เปิด QA Test Automation) — หรือกด **ส่งออก .md** ที่มุมซ้ายล่างเพื่อบันทึกบทสนทนาทั้งหมดเป็นไฟล์ Markdown' },
      ] },

      { t: 'h', id: 'res-fields', text: 'คู่มืออธิบายทุก Field / ปุ่ม / ตัวเลือก' },
      { t: 'table', head: ['Field / ปุ่ม / แถบเครื่องมือ', 'ประเภท / ค่าที่รับ', 'หน้าที่และผลลัพธ์'], rows: [
        ['เปลี่ยนโครงการ (มุมซ้ายบน)', 'Navigation Button', 'ย้อนกลับไปหน้าเลือกโครงการเพื่อสลับโครงการค้นคว้า'],
        ['ซ่อน/แสดงแถบเครื่องมือซ้าย', 'Sidebar Toggle Icon', 'พับหรือกาง Inspector Rail เพื่อเพิ่มพื้นที่อ่านคำตอบ'],
        ['โหมดการวิเคราะห์ (Lens)', 'Radio Group (5 โหมด)', 'กำหนดกรอบการวิเคราะห์และรูปแบบคำตอบของ AI'],
        ['ดัชนีฐานความรู้ + อัปเดตดัชนีเอกสาร', 'Collapsible Ledger + Refresh', 'ตรวจสอบจำนวนข้อมูลที่ถูก Index ทั้ง 6 แหล่ง และซิงค์ดัชนีใหม่'],
        ['ขอบเขตเอกสาร + กรองชื่อเอกสาร...', 'Checkbox List + Search + เลือกทั้งหมด/ล้าง', 'จำกัดการค้นหาเฉพาะไฟล์ที่ติ๊ก (ผล QA Consult และ Diagram ยังคงเชื่อมประกอบ)'],
        ['ช่องพิมพ์คำถาม (Composer)', 'Auto-resize Textarea', 'พิมพ์คำถามวิจัย (`Enter` ส่ง, `Shift+Enter` ขึ้นบรรทัดใหม่) พิมพ์ร่างคำถามถัดไประหว่างสตรีมได้'],
        ['TH / EN + 🎤 ป้อนคำถามด้วยเสียง', 'Voice Controls', 'สลับภาษาการรับเสียง (ไทย/อังกฤษ) และสั่งพิมพ์ด้วยเสียงผ่าน Web Speech API'],
        ['ค้นคว้า / หยุด / ลองส่งคำถามนี้อีกครั้ง', 'Submit & Recovery Buttons', 'ส่งคำถาม, หยุดการสตรีมคำตอบกลางคัน, หรือส่งซ้ำเมื่อเกิดข้อผิดพลาด'],
        ['คัดลอก / ส่งไปสร้างเอกสาร / ส่งต่อไปวางแผน Automate', 'Answer Action Row', 'คัดลอกคำตอบ หรือส่งต่อบริบทไปสร้างเอกสาร / วางแผน Automate ข้ามเมนูทันที'],
        ['ส่งออก .md / ล้างประวัติ / กู้คืนประวัติที่ล้างไป', 'Session Footer & Undo Bar', 'ดาวน์โหลดบทสนทนาเป็นไฟล์ `.md`, ล้างประวัติแชท (กดยืนยัน 2 ครั้ง) และกดกู้คืนได้ทันทีหากเผลอล้าง'],
      ] },

      { t: 'h', id: 'res-next', text: 'ผลลัพธ์ การเชื่อมต่อไปเมนูถัดไป และข้อควรระวัง' },
      { t: 'list', items: [
        '**ผลลัพธ์:** บทวิเคราะห์เชิงลึกพร้อมแหล่งอ้างอิงที่ตรวจสอบย้อนกลับได้ และไฟล์บันทึกการค้นคว้า `.md`',
        '**เชื่อมต่อเมนูถัดไป:** กด **ส่งไปสร้างเอกสาร** เพื่อนำผลการวิเคราะห์ไปสร้าง SRS/Test Case ใน **QA Document Creation** หรือกด **ส่งต่อไปวางแผน Automate** เพื่อส่งต่อไป **QA Test Automation**',
      ] },
      { t: 'callout', kind: 'tip', text: 'ใช้ Lens **Change Impact** ทุกครั้งที่มี Change Request เพื่อดูทันทีว่าต้องแก้เอกสารหน้าไหน และต้อง Regression Test จุดใดบ้างก่อนเริ่มลงมือแก้ไข' },
    ]
  },
];
