// Spectra QA Doc — Platform & Knowledge and API & Telemetry User Manuals (step-by-step, field-by-field).
// Block types: see spectraDocsContent.js (including t: 'media' for real screenshots).

export const PLATFORM_SECTIONS = [
  // ───────────────────────────── Scan OCR ─────────────────────────────
  {
    id: 'scan-ocr', group: 'platform', title: 'Scan OCR', icon: 'scan-text',
    summary: 'แปลง PDF / รูปภาพ ไทย-อังกฤษ เป็น Markdown พร้อมตรวจคำผิด 3 ชั้น และบันทึกเข้า KB',
    tags: ['ocr', 'pdf', 'spell check', 'proofread', 'dictionary', 'regex', 'markdown', 'สแกนเอกสาร'],
    blocks: [
      { t: 'lead', text: 'แปลงเอกสาร PDF / รูปภาพ ภาษาไทย-อังกฤษ เป็นข้อความ Markdown พร้อมระบบตรวจคำผิด 3 ชั้น (3-Layer Proofread) ตรวจรูปแบบด้วย Regex และบันทึกเข้า Knowledge Base ของโครงการได้ทันที' },
      { t: 'media', src: '/docs/screenshots/scan-ocr.png', alt: 'หน้าจอ Scan OCR สำหรับอัปโหลดไฟล์ PDF และตั้งค่าการสแกน', caption: 'หน้าจอหลักของเมนู Scan OCR (UploadPanel) — เลือกไฟล์ PDF/รูปภาพ กำหนดช่วงหน้า ความละเอียด DPI และเปิดโหมดตรวจคำผิด 3 ชั้น', badge: 'หน้าจอจริง • Scan OCR' },

      { t: 'h', id: 'ocr-entry', text: 'ทางเข้าเมนู & เงื่อนไขก่อนเริ่ม' },
      { t: 'list', items: [
        '**ทางเข้าเมนู:** `Sidebar ซ้าย → กลุ่ม Document & OCR → Scan OCR` (ประวัติการสแกนเก่าจะแสดงอยู่ในแถบ OCR History ด้านล่าง Sidebar เมื่ออยู่ในเมนูนี้)',
        '**สิทธิ์ผู้ใช้งาน (Role):** บทบาท `Admin` (หรือบัญชีที่ Admin เปิดสิทธิ์เมนู `ocr` ให้)',
        '**เงื่อนไขก่อนเริ่ม:** ไม่ต้องเลือกโครงการก่อนเริ่มสแกน (เลือกโครงการปลายทางตอนกด **บันทึกเข้า Project**) รองรับไฟล์ `.pdf`, `.png`, `.jpg`, `.jpeg` ขนาดไม่เกิน **50MB**'
      ] },
      { t: 'engines', items: [
        { name: 'OCR Engine', file: 'ocr_engine.py', text: 'อ่านข้อความจาก PDF โดยตรงก่อน หน้าที่เป็นภาพสแกนใช้ Gemini Vision' },
        { name: 'Spell Checker (3-Layer)', file: 'spell_checker.py', text: 'ชั้น 1 พจนานุกรม → ชั้น 2 กฎภาษา → ชั้น 3 AI ตรวจคำผิดตามบริบท' },
        { name: 'Format Checker', file: 'format_checker.py', text: 'ตรวจรูปแบบเอกสารตามกฎ Regex ที่ตั้งไว้ (เช่น การเว้นวรรค)' },
      ] },

      { t: 'h', id: 'ocr-scan', text: 'ขั้นตอนที่ 1 — อัปโหลดและตั้งค่าการสแกน' },
      { t: 'steps', items: [
        { title: 'เปิดเมนู Scan OCR', text: 'เข้าสู่หน้าจอ "ศูนย์สกัดข้อความและตรวจสอบคำผิดเอกสารอัจฉริยะ"' },
        { title: 'เลือกไฟล์เอกสาร', text: 'ลากไฟล์ PDF / รูปภาพมาวาง (ขนาดไม่เกิน 50MB) หรือคลิกพื้นที่อัปโหลด หากเลือกผิดให้กด **เปลี่ยนไฟล์** หรือปุ่ม **✕** เพื่อนำไฟล์ออก' },
        { title: 'กำหนดช่วงหน้าที่จะสแกน', text: 'เลือก **ทั้งหมด** หรือ **กำหนดช่วง** แล้วกรอก "เริ่มหน้า – ถึงหน้า" — หรือใช้ทางลัด **5 หน้าแรก (ทดสอบเร็ว)** / **30 หน้าแรก**' },
        { title: 'ตั้งค่าภาษา DPI และโหมดตรวจคำผิด', text: 'เลือก **ภาษาที่ต้องการตรวจ**, ปรับ **ความละเอียดภาพ (DPI)** (ค่าสูงอ่านตัวเล็กได้ดีขึ้นแต่ใช้เวลานานขึ้น) และเปิด/ปิด **โหมดตรวจคำผิดอัตโนมัติ (3-Layer Proofread)**' },
        { title: 'เริ่มประมวลผลและควบคุมระหว่างสแกน', text: 'กด **ประมวลผล OCR + ตรวจคำผิด (3-Layer AI)** ผลจะไหลทีละหน้าแบบ Real-time — ระหว่างสแกนกด **หยุดและดูผลลัพธ์ที่ได้ทันที** (เก็บหน้าที่เสร็จแล้ว) หรือ **ยกเลิกการสแกน** ได้' },
      ] },

      { t: 'h', id: 'ocr-result', text: 'ขั้นตอนที่ 2 — ตรวจผล แก้คำผิด และบันทึกเข้าโครงการ' },
      { t: 'steps', items: [
        { title: 'เทียบภาพต้นฉบับกับข้อความ OCR ทีละหน้า', text: 'ฝั่งซ้ายแสดงภาพหน้าเอกสารจริง (ซูมได้) ฝั่งขวาแสดงข้อความ Markdown และรายการคำผิด ใช้ปุ่มข้ามไปหน้าแรก / ก่อนหน้า / ถัดไป / หน้าสุดท้าย' },
        { title: 'กรองและแก้คำผิด', text: 'กรองตามประเภท (`ไทย` / `อังกฤษ` / `บริบท` / `ฟอร์แมต`) หรือพิมพ์ในช่อง **ค้นหาคำผิด...** เปิดสวิตช์ **แสดงกรอบคำผิดบนภาพ** เพื่อดูตำแหน่งบนภาพ กดเลือกคำแนะนำรายจุด หรือกด **แก้ไขอัตโนมัติ** ทั้งหน้า' },
        { title: 'สอนคำเฉพาะหรือสแกนซ้ำเฉพาะหน้า', text: 'คำเฉพาะองค์กรที่ถูกแจ้งผิดให้กด **+ พจนานุกรม** หากข้อความหรือตารางหน้าใดเพี้ยน กด **↻ สแกน OCR หน้านี้ใหม่** หรือ **↻ ตรวจคำผิดหน้านี้ใหม่**' },
        { title: 'แก้ข้อความด้วยมือและส่งออก', text: 'แก้ไขข้อความในช่อง Markdown แล้วกด **บันทึกการแก้ไขข้อความ** จากนั้นดาวน์โหลดเป็น `.md` / `.txt` / `รายงาน` หรือคัดลอกได้ทันที' },
        { title: 'บันทึกเข้า Project (Knowledge Base)', text: 'กด **บันทึกเข้า Project** → กรอก **ชื่อไฟล์เอกสาร**, เลือก **โครงการ (Project)**, เลือก **หมวดหมู่เอกสาร** (`SRS` / `TestCase` / `Reference` ฯลฯ) และติ๊ก **กำหนดเป็น Golden Data** หากเป็นเอกสารหลัก แล้วกด **บันทึกเข้าโครงการ**' },
      ] },

      { t: 'h', id: 'ocr-dict', text: 'ขั้นตอนที่ 3 — จัดการพจนานุกรมและกฎการจัดฟอร์แมต' },
      { t: 'media', items: [
        { src: '/docs/screenshots/dict-stats.png', alt: 'หน้าต่างพจนานุกรมคำศัพท์เฉพาะทาง (DictStats)', caption: 'พจนานุกรมคำศัพท์เฉพาะทาง — ดูรายการคำเฉพาะองค์กรและเพิ่มคำใหม่ไม่ให้แจ้งสะกดผิดซ้ำ', badge: 'หน้าจอจริง • พจนานุกรม' },
        { src: '/docs/screenshots/format-rules.png', alt: 'หน้าต่างกฎการจัดฟอร์แมตเอกสาร Regex (FormatRules)', caption: 'กฎการจัดฟอร์แมตเอกสาร (Regex) — สร้างและจัดการกฎตรวจรูปแบบเอกสารอัตโนมัติ', badge: 'หน้าจอจริง • กฎฟอร์แมต' }
      ] },
      { t: 'steps', items: [
        { title: 'พจนานุกรมคำศัพท์เฉพาะทาง (DictStats)', text: 'เปิดหน้าต่าง **พจนานุกรม คำศัพท์เฉพาะทาง** เพื่อดูสถิติคำศัพท์ พิมพ์ชื่อระบบ/คำเฉพาะองค์กร แล้วกด **เพิ่ม** เพื่อไม่ให้ระบบแจ้งสะกดผิดซ้ำ' },
        { title: 'กฎการจัดฟอร์แมต Regex (FormatRules)', text: 'เปิดหน้าต่าง **กฎการจัดฟอร์แมต (Regex)** → กด **+ เพิ่มกฎการตรวจรูปแบบใหม่** → กรอกชื่อกฎเกณฑ์, ประเภทการเช็ค, คำที่ค้นหา/รูปแบบ, คำแนะนำ และข้อความเตือน แล้วกด **บันทึกกฎ**' },
      ] },

      { t: 'h', id: 'ocr-fields', text: 'คู่มืออธิบาย Field, ตัวเลือก และปุ่มสำคัญ' },
      { t: 'table', head: ['Field / ปุ่ม / ตัวเลือก', 'ประเภท / ค่าที่รับ', 'หน้าที่และผลลัพธ์'], rows: [
        ['`ภาษาที่ต้องการตรวจ`', 'Dropdown (`ไทย` / `อังกฤษ` / `ไทย+อังกฤษ`)', 'กำหนดชุดพจนานุกรมและกฎภาษาที่ใช้ตรวจคำผิด'],
        ['`ความละเอียดภาพ (DPI)`', 'Dropdown (150 / 200 / 300 DPI)', 'ความละเอียดตอนแปลงหน้า PDF เป็นภาพ — ค่าสูงอ่านตัวอักษรเล็ก/ตารางแม่นขึ้นแต่ช้าลง'],
        ['`โหมดตรวจคำผิดอัตโนมัติ`', 'Toggle (เปิด / ปิด)', 'เปิดเพื่อรัน 3-Layer Proofread ทันทีหลัง OCR (ถ้าปิดสามารถกดตรวจทีหลังได้ที่หน้าผลลัพธ์)'],
        ['`ทั้งหมด / กำหนดช่วง`', 'Segmented Tab + ตัวเลขหน้า', 'เลือกสแกนทั้งเล่ม หรือระบุ "เริ่มหน้า – ถึงหน้า" (มีทางลัด `5 หน้าแรก` / `30 หน้าแรก`)'],
        ['`หยุดและดูผลลัพธ์ที่ได้ทันที`', 'ปุ่มควบคุมระหว่างสแกน', 'หยุดสแกนหน้าถัดไปและเปิดหน้าผลลัพธ์ของหน้าที่เสร็จแล้วทันที'],
        ['`แสดงกรอบคำผิดบนภาพ`', 'Toggle (หน้าผลลัพธ์)', 'วาดกรอบไฮไลต์สีลงบนภาพต้นฉบับตรงตำแหน่งคำผิดแต่ละจุด'],
        ['`แก้ไขอัตโนมัติ (n)`', 'ปุ่ม Action (หน้าผลลัพธ์)', 'แทนที่คำผิดทุกจุดในหน้าปัจจุบันด้วยคำแนะนำอันดับแรก'],
        ['`+ พจนานุกรม`', 'ปุ่ม Action รายคำ', 'เพิ่มคำศัพท์เฉพาะทางเข้าพจนานุกรม (`thai_custom_words.txt`) และยกเลิกการแจ้งเตือนคำนั้น'],
        ['`↻ สแกน OCR หน้านี้ใหม่`', 'ปุ่ม Re-scan รายหน้า', 'อ่านข้อความหน้านี้ใหม่จากภาพต้นฉบับโดยไม่ต้องสแกนใหม่ทั้งเล่ม'],
        ['`บันทึกเข้า Project`', 'Modal (ชื่อไฟล์, โครงการ, หมวดหมู่, Golden Data)', 'ส่งข้อความ Markdown เข้า Knowledge Base ตัด Chunk สร้างเวกเตอร์ และสกัด Requirement อัตโนมัติถ้าเลือกหมวด `SRS`'],
      ] },

      { t: 'callout', kind: 'tip', text: 'ทดลองด้วย **5 หน้าแรก (ทดสอบเร็ว)** ก่อนเสมอ หากตัวอักษรหรือตารางเพี้ยนให้ปรับ **DPI** สูงขึ้นแล้วค่อยสแกนทั้งเล่ม — เมื่อบันทึกเข้า Project เป็นหมวด **SRS** ระบบจะส่งต่อให้ **Knowledge Base** และ **Agent 1** สกัด Requirement อัตโนมัติ' },
    ]
  },

  // ───────────────────────────── Project Management ─────────────────────────────
  {
    id: 'project-management', group: 'platform', title: 'Project Management', icon: 'folder',
    summary: 'สร้างและจัดการโครงการ เอกสารประจำโครงการ และ Target Sites สำหรับทดสอบ',
    tags: ['project', 'target sites', 'uat', 'staging', 'embeddings', 'โครงการ'],
    blocks: [
      { t: 'lead', text: 'สร้างและจัดการโครงการทั้งหมดในระบบ — ทุกข้อมูล (เอกสาร Knowledge Base, ผลตรวจ QA Consult, สคริปต์ Automation, ผลสแกน Security) จะถูกแยกขอบเขตตามโครงการ พร้อมกำหนด Target Sites สำหรับระบบที่ทดสอบ' },
      { t: 'media', src: '/docs/screenshots/project-management.png', alt: 'หน้าจอ Project Management แสดงตารางรายชื่อโครงการและปุ่มสร้างโครงการ', caption: 'หน้าจอการจัดการโครงการ (Project Management) — ค้นหาโครงการ ดู Target Sites และคลิกเข้าจัดการเอกสารในโครงการ', badge: 'หน้าจอจริง • Project Management' },

      { t: 'h', id: 'pm-entry', text: 'ทางเข้าเมนู & เงื่อนไขก่อนเริ่ม' },
      { t: 'list', items: [
        '**ทางเข้าเมนู:** `Sidebar ซ้าย → กลุ่ม Platform & Knowledge → Project Management`',
        '**สิทธิ์ผู้ใช้งาน (Role):** บทบาท `Admin` (หรือบัญชีที่เปิดสิทธิ์เมนู `project_management`)',
        '**เงื่อนไขก่อนเริ่ม:** เป็นเมนูตั้งต้นก่อนเริ่มงาน QA — ควรสร้างโครงการและกำหนด Target Sites (URL ของระบบ Test/UAT) ให้เรียบร้อยก่อนไปเมนู **Knowledge Base**, **QA Test Automation** และ **QA Security**'
      ] },

      { t: 'h', id: 'pm-create', text: 'ขั้นตอนที่ 1 — สร้างหรือแก้ไขโครงการและ Target Sites' },
      { t: 'steps', items: [
        { title: 'เปิดฟอร์มสร้างโครงการ', text: 'กดปุ่ม **สร้างโครงการ** มุมขวาบนของหน้า "การจัดการโครงการ (Project Management)" (หรือกดไอคอน **แก้ไขโครงการ** ที่แถวโครงการเดิม)' },
        { title: 'กรอกข้อมูลพื้นฐาน', text: 'ใส่ **รหัสโครงการ (Project Code)** เช่น `PRJ-2026-001` (เว้นว่างให้ระบบสร้างอัตโนมัติ), **ชื่อโครงการ (Project Name)***, **สถานะ (Status)** และ **รายละเอียด (Description)**' },
        { title: 'กำหนด Target Sites', text: 'กด **+ เพิ่ม Site** เลือกประเภท Environment (เช่น `TEST` / `UAT` / `STAGING`) และกรอก URL เช่น `https://uat.example.com` — เพิ่มได้หลาย Site สำหรับใช้ใน QA Test Automation และ QA Security' },
        { title: 'บันทึกโครงการ', text: 'กดบันทึก โครงการใหม่จะปรากฏในตาราง "รายชื่อโครงการ" และเลือกได้จากตัวเลือกโครงการในทุกเมนูทันที' },
      ] },

      { t: 'h', id: 'pm-docs', text: 'ขั้นตอนที่ 2 — ดูและจัดการเอกสารของโครงการ' },
      { t: 'steps', items: [
        { title: 'เปิดรายการเอกสาร', text: 'คลิกที่แถวโครงการในตารางเพื่อเปิดรายการเอกสารทั้งหมดของโครงการนั้น' },
        { title: 'ค้นหาและกรอง Golden Data', text: 'พิมพ์ในช่อง **ค้นหาเอกสารในโครงการ...** หรือกดปุ่มกรอง **Golden Data** เพื่อดูเฉพาะเอกสารหลัก' },
        { title: 'จัดการเอกสารและ Re-index', text: 'คลิกเปิดเอกสารเพื่อ **คัดลอก MD**, ตั้ง/ยกเลิก **Golden Data**, ลบเอกสาร หรือกด **สร้าง Vector Embeddings ใหม่** เพื่อ Re-index เอกสารทั้งโครงการเมื่อผลค้นหา RAG ไม่ตรง' },
      ] },

      { t: 'h', id: 'pm-fields', text: 'คู่มืออธิบาย Field, ตัวเลือก และปุ่มสำคัญ' },
      { t: 'table', head: ['Field / ปุ่ม / ตัวเลือก', 'ประเภท / ค่าที่รับ', 'หน้าที่และผลลัพธ์'], rows: [
        ['`รหัสโครงการ (Project Code)`', 'Text (ไม่บังคับ)', 'รหัสอ้างอิงสั้นของโครงการ เช่น `PRJ-2026-001` (หากเว้นว่างระบบสร้างให้)'],
        ['`ชื่อโครงการ (Project Name)`', 'Text (บังคับ *)', 'ชื่อโครงการที่แสดงในตัวเลือกโครงการและหัวข้อรายงานทุกเมนู'],
        ['`สถานะ (Status)`', 'Dropdown', 'กำหนดสถานะโครงการ (เช่น Active / Archived)'],
        ['`รายละเอียด (Description)`', 'Textarea', 'คำอธิบายขอบเขตงานหรือระบบของโครงการ'],
        ['`+ เพิ่ม Site / ลบ Site นี้`', 'รายการ URL + Env Tag', 'กำหนด URL เป้าหมายของระบบทดสอบ คลิกป้าย URL ในตารางเพื่อคัดลอกได้ทันที'],
        ['`ค้นหาโครงการ`', 'Search Input', 'กรองตารางจากรหัสโครงการ ชื่อ คำอธิบาย หรือ URL'],
        ['`สร้าง Vector Embeddings ใหม่`', 'ปุ่ม Action (ระดับโครงการ)', 'สร้างเวกเตอร์ใหม่ให้เอกสารทั้งหมดในโครงการ (ใช้หลังอัปเดตโมเดลหรือพบผล RAG เพี้ยน)'],
        ['`Golden Data`', 'Toggle รายเอกสาร', 'ติดป้ายเอกสารหลักของโครงการเพื่อให้ได้น้ำหนักค้นหาสูงกว่าใน RAG'],
        ['`แก้ไขโครงการ / ลบโครงการ`', 'ปุ่ม Icon ท้ายแถว', 'แก้ไขข้อมูลโครงการหรือลบโครงการ (มีหน้าต่างยืนยันก่อนลบ)'],
      ] },

      { t: 'callout', kind: 'warn', text: 'Target Site ควรเป็นระบบทดสอบ (`Test` / `UAT` / `Staging`) เท่านั้น — ระบบ **QA Security** จะบล็อกและแจ้งเตือนหากตรวจพบการยิง Active Scan ใส่ Production URL' },
    ]
  },

  // ───────────────────────────── Knowledge Base ─────────────────────────────
  {
    id: 'knowledge-base', group: 'platform', title: 'Knowledge Base', icon: 'book-open',
    summary: 'คลังเอกสาร RAG ของโครงการ ค้นหาเชิงความหมายไทย-อังกฤษ และสกัด Requirement อัตโนมัติ',
    tags: ['knowledge base', 'kb', 'rag', 'pgvector', 'semantic search', 'golden data', 'srs', 'chunks'],
    blocks: [
      { t: 'lead', text: 'คลังเอกสารกลาง (RAG + pgvector) ของแต่ละโครงการที่ทุก AI Agent ใช้อ้างอิง รองรับการค้นหาเชิงความหมาย (Semantic Search) ภาษาไทย-อังกฤษ การจัดการ Vector Chunks และ Feedback Memory' },
      { t: 'media', src: '/docs/screenshots/knowledge-base.png', alt: 'หน้าจอ Knowledge Base แสดงแถบโครงการ คลังเอกสาร และช่อง Semantic Search', caption: 'หน้าจอ Knowledge Base — แถบเลือกโครงการด้านซ้าย ช่อง Semantic Search ด้านบน และคลังเอกสารพร้อมตัวกรอง Golden Data', badge: 'หน้าจอจริง • Knowledge Base' },

      { t: 'h', id: 'kb-entry', text: 'ทางเข้าเมนู & เงื่อนไขก่อนเริ่ม' },
      { t: 'list', items: [
        '**ทางเข้าเมนู:** `Sidebar ซ้าย → กลุ่ม Platform & Knowledge → Knowledge Base` (หรือพิมพ์คำค้นในช่อง Global Search `Ctrl+K` บน Topbar แล้วกด Enter จะพามาที่หน้านี้ทันที)',
        '**สิทธิ์ผู้ใช้งาน (Role):** เฉพาะบทบาท `Admin` (`ADMIN_ONLY_VIEWS`)',
        '**เงื่อนไขก่อนเริ่ม:** ต้องมีโครงการอย่างน้อย 1 โครงการใน **Project Management** (เอกสาร PDF แนะนำให้แปลงผ่าน **Scan OCR** ก่อน หรือนำเข้าเป็นไฟล์ `.md` / `.txt` ที่นี่โดยตรง)'
      ] },
      { t: 'engines', items: [
        { name: 'Semantic Chunking + Embedding', file: 'db_ingestion.py', text: 'ตัดเอกสารเป็น Chunk ตามหัวข้อ ใส่ Breadcrumb แล้วสร้างเวกเตอร์ 384 มิติ' },
        { name: 'Agent 1 — Requirement Ingestion', file: 'agent_1_ingestion.py', text: 'เมื่อเพิ่ม/แก้เอกสารหมวด SRS จะสกัด Requirement (FR/NFR/REQ) เบื้องหลังอัตโนมัติ' },
      ] },

      { t: 'h', id: 'kb-add', text: 'ขั้นตอนที่ 1 — เพิ่มเอกสารเข้า Knowledge Base' },
      { t: 'steps', items: [
        { title: 'เปิดหน้าเพิ่มเอกสาร', text: 'กดปุ่ม **เพิ่มเอกสาร / นำเข้า .md** ด้านบนของหน้าคลังเอกสาร' },
        { title: 'นำเข้าไฟล์หรือวางเนื้อหา Markdown', text: 'คลิก **นำเข้าไฟล์ .md / .txt** เพื่ออ่านไฟล์จากเครื่อง หรือวางข้อความ Markdown ลงช่อง **เนื้อหาเอกสาร (Markdown)***' },
        { title: 'เลือกโครงการและหมวดหมู่', text: 'เลือก **โครงการ (Project)*** และ **หมวดหมู่เอกสาร** — `SRS` (ใช้สกัด Requirement อัตโนมัติ), `TestCase` (ใช้คำนวณ Coverage และรัน Automation), หรือเลือก **ระบุหมวดหมู่เอง**' },
        { title: 'ตั้งชื่อเอกสารและ Golden Data', text: 'กรอก **ชื่อเอกสาร (Filename / Title)*** เช่น `SRS_AirManifest_v1.0.md` และเปิดสวิตช์ **Golden Data** หากเป็นเอกสารฉบับหลัก แล้วกดบันทึก' },
      ] },

      { t: 'h', id: 'kb-browse', text: 'ขั้นตอนที่ 2 — ค้นหาเชิงความหมายและจัดการรายละเอียดเอกสาร' },
      { t: 'steps', items: [
        { title: 'เลือกโครงการและกรองเอกสาร', text: 'เลือกโครงการจากแถบซ้าย (หรือ **ทุกโครงการ (ทั้งหมด)**), พิมพ์ **กรองชื่อไฟล์...**, เลือกหมวดหมู่ หรือกดแท็บ **Golden (n)** สลับมุมมองแบบการ์ดหรือแบบตารางได้' },
        { title: 'ค้นหาด้วย Semantic Search', text: 'พิมพ์คำถามภาษาไทยหรืออังกฤษในช่องค้นหาด้านบน ระบบจะแสดง Chunk ที่ใกล้เคียงที่สุดพร้อมคะแนนความเหมือน กด **คัดลอก Chunk** หรือ **เปิดดูเอกสารเต็ม** ได้' },
        { title: 'ตรวจสอบและแก้ไขเอกสาร', text: 'คลิกเอกสารเพื่อเปิดหน้ารายละเอียด มี 3 แท็บ: **พรีวิวเอกสาร** (เทียบภาพต้นฉบับได้ถ้ามาจาก OCR), **แก้ไข Markdown** (บันทึกแล้วระบบจะสร้าง Chunk และสกัด Requirement ใหม่ถ้าเป็น SRS), และ **Vector Chunks**' },
        { title: 'สอน AI ด้วย Feedback Memory', text: 'เพิ่มคำแนะนำเฉพาะโดเมนและให้คะแนน `★` (หรือลบ Memory) เพื่อปรับปรุงความแม่นยำเวลา Agent ดึงเอกสารนี้ไปตอบ' },
      ] },

      { t: 'h', id: 'kb-fields', text: 'คู่มืออธิบาย Field, ตัวเลือก และปุ่มสำคัญ' },
      { t: 'table', head: ['Field / ปุ่ม / ตัวเลือก', 'ประเภท / ค่าที่รับ', 'หน้าที่และผลลัพธ์'], rows: [
        ['`แถบโครงการด้านซ้าย`', 'Sidebar Filter (พับ/แสดงได้)', 'เลือกดูเอกสารเฉพาะโครงการ หรือเลือก `ทุกโครงการ (ทั้งหมด)`'],
        ['`ค้นหาเชิงความหมาย (Semantic Search)`', 'Search Input', 'ค้นหาเนื้อหาเชิงความหมายจากเวกเตอร์ pgvector ของเอกสารในโครงการ'],
        ['`เพิ่มเอกสาร / นำเข้า .md`', 'ปุ่มเปิดฟอร์ม', 'เปิดหน้าเพิ่มเอกสารใหม่จากไฟล์ `.md` / `.txt` หรือวาง Markdown'],
        ['`โครงการ / หมวดหมู่เอกสาร`', 'Dropdown (`SRS`, `TestCase`, อื่นๆ)', 'กำหนดขอบเขตโครงการและบทบาทเอกสาร (`SRS` จะกระตุ้น Agent 1 สกัด Requirement)'],
        ['`Golden (n)`', 'Filter Tab & Toggle', 'กรองหรือตั้งค่าเอกสารหลัก — เอกสาร Golden จะได้คะแนนจัดอันดับสูงกว่าใน RAG'],
        ['`แสดงแบบการ์ด / แบบตาราง`', 'View Toggle', 'สลับการแสดงผล (แบบตารางช่วยให้เห็นชื่อไฟล์ยาวๆ ได้ครบ)'],
        ['`พรีวิวเอกสาร / แก้ไข Markdown / Vector Chunks`', '3 แท็บหน้ารายละเอียด', 'อ่านพรีวิว (เทียบภาพ OCR), แก้เนื้อหาพร้อม Re-chunk อัตโนมัติ, และตรวจสอบ Chunk ทีละชิ้น'],
        ['`คัดลอก MD / ดาวน์โหลด .md`', 'ปุ่ม Export', 'คัดลอกหรือดาวน์โหลดเนื้อหา Markdown ของเอกสาร'],
        ['`เริ่ม Re-index`', 'ปุ่ม Action', 'คำนวณ Vector Embeddings ใหม่ทั้งหมดเมื่อผลค้นหาผิดปกติ'],
      ] },

      { t: 'callout', kind: 'tip', text: 'เมื่อมี SRS เวอร์ชันใหม่ ควรเพิ่มฉบับล่าสุดและลบหรือเปลี่ยนหมวดฉบับเก่าเพื่อไม่ให้ AI สับสน — นอกจากนี้เมื่อ BA กด **"BA ยืนยัน & แก้เอกสาร"** ใน **QA Test Automation** ระบบจะอัปเดตช่อง Expected Result ของเอกสาร Test Case ในหน้านี้ให้อัตโนมัติ' },
    ]
  },

  // ───────────────────────────── AI Skills ─────────────────────────────
  {
    id: 'ai-skills', group: 'platform', title: 'AI Skills', icon: 'wand',
    summary: 'สร้างและจัดการไฟล์ SKILL.md กำหนดวิธีคิด โครงสร้างหัวข้อ และกฎเฉพาะทางให้ AI',
    tags: ['skills', 'skill.md', 'instructions', 'prompt', 'template', 'ทักษะ'],
    blocks: [
      { t: 'lead', text: 'กำหนด "วิธีคิด" และมาตรฐานการทำงานให้ AI ในรูปแบบไฟล์ `SKILL.md` — ระบุโครงสร้างหัวข้อ ตาราง Checklist และกฎเฉพาะโดเมน เพื่อให้ QA Consult, QA Document Creation, AI Workflow Builder และ MCP Server นำไปใช้ได้ทันที' },
      { t: 'media', src: '/docs/screenshots/ai-skills.png', alt: 'หน้าจอ AI Skills แสดงรายการ Skill และตัวแก้ไข SKILL.md', caption: 'หน้าจอ AI Skills (SkillManager) — เลือกกรอง Active/Draft แก้ไข Instructions พร้อมพรีวิวและจำลอง Prompt Payload', badge: 'หน้าจอจริง • AI Skills' },

      { t: 'h', id: 'skill-entry', text: 'ทางเข้าเมนู & เงื่อนไขก่อนเริ่ม' },
      { t: 'list', items: [
        '**ทางเข้าเมนู:** `Sidebar ซ้าย → กลุ่ม Platform & Knowledge → AI Skills`',
        '**สิทธิ์ผู้ใช้งาน (Role):** เฉพาะบทบาท `Admin` (`ADMIN_ONLY_VIEWS`)',
        '**เงื่อนไขก่อนเริ่ม:** ไม่ต้องเลือกโครงการ (Skill เป็นคลังกลางที่ใช้เลือกใช้ได้ในทุกโครงการ) สามารถเริ่มจากศูนย์ ใช้ **แม่แบบ QA** หรือนำเข้าไฟล์ `SKILL.md` ที่มีอยู่แล้ว'
      ] },

      { t: 'h', id: 'skill-create', text: 'ขั้นตอนการใช้งาน — สร้าง ทดสอบ Payload และเปิดใช้งาน Skill' },
      { t: 'steps', items: [
        { title: 'สร้างใหม่ นำเข้า หรือเริ่มจากแม่แบบ', text: 'กด **+ สร้าง AI Skill ใหม่**, กด **แม่แบบ QA** เพื่อใช้โครงสร้างมาตรฐาน หรือกด **นำเข้าไฟล์ SKILL.md** จากเครื่อง' },
        { title: 'กรอกข้อมูลพื้นฐาน (แท็บ ตั้งค่า Skill)', text: 'กรอก **ชื่อ Skill*** (เช่น `SRS Rule Inspector`), เลือก **ประเภทเอกสารเป้าหมาย**, ใส่ **คำอธิบายสั้นๆ (Description)** และ **ผู้สร้าง (Author)**' },
        { title: 'เขียนคำสั่ง Instructions (แท็บ แก้ไข Instructions)', text: 'เขียนคำสั่งในรูปแบบ Markdown ใช้แถบเครื่องมือแทรกหัวข้อ H3 / Checklist / Table / Quote / Code และเปิด **Split Preview** เพื่อดูผลลัพธ์คู่กัน' },
        { title: 'ตรวจสอบไฟล์และ Payload ที่ส่งให้ Agent', text: 'ดูหน้าตาไฟล์เต็มในแท็บ **พรีวิว SKILL.md** และทดสอบในแท็บ **โครงสร้าง Prompt ที่ส่งให้ Agent** (สลับดูของ `QA Consult`, `QA Doc Creator`, `MCP Server` และกด **คัดลอก Payload** ได้)' },
        { title: 'เปิดสถานะ Active', text: 'สลับสถานะเป็น **Active** แล้วบันทึก เพื่อให้ผู้ใช้งานเลือก Skill นี้ได้จากเมนู QA อื่นๆ (สถานะ `Draft` จะซ่อนไว้ไม่แสดงในหน้าใช้งาน)' },
      ] },

      { t: 'h', id: 'skill-fields', text: 'คู่มืออธิบาย Field, ตัวเลือก และปุ่มสำคัญ' },
      { t: 'table', head: ['Field / ปุ่ม / ตัวเลือก', 'ประเภท / ค่าที่รับ', 'หน้าที่และผลลัพธ์'], rows: [
        ['`ทั้งหมด / Active / Draft`', 'Filter Tabs', 'กรองรายการ Skill ตามสถานะการเปิดใช้งาน'],
        ['`ค้นหาชื่อ Skill หรือ Prompt...`', 'Search Input + Doc Type Filter', 'ค้นหา Skill จากชื่อ คำสั่ง หรือประเภทเอกสารเป้าหมาย'],
        ['`นำเข้าไฟล์ SKILL.md / แม่แบบ QA`', 'ปุ่มสร้างด่วน', 'อัปโหลดไฟล์ `SKILL.md` หรือโหลดเทมเพลตมาตรฐาน QA'],
        ['`ชื่อ Skill / ประเภทเอกสารเป้าหมาย`', 'Text (บังคับ *) / Dropdown', 'ชื่อเรียกและประเภทเอกสารที่ Skill นี้รองรับ'],
        ['`สถานะ Active`', 'Toggle Switch', 'เปิดให้ Skill แสดงใน Dropdown ของ QA Consult, Doc Creation, Workflow Builder และ MCP'],
        ['`แก้ไข Instructions`', 'Markdown Editor + Split Preview', 'เขียนกฎเกณฑ์และรูปแบบผลลัพธ์ที่ต้องการให้ AI ปฏิบัติตาม'],
        ['`โครงสร้าง Prompt ที่ส่งให้ Agent`', 'Tab จำลอง Payload', 'แสดง Payload จริงที่จะส่งให้ `QA Consult` / `QA Doc Creator` / `MCP Server` พร้อมปุ่มคัดลอก'],
        ['`คัดลอกเป็น Skill ใหม่ (Draft)`', 'ปุ่ม Duplicate', 'ทำสำเนา Skill เดิมเป็นร่างใหม่สำหรับปรับเวอร์ชันโดยไม่กระทบของเดิม'],
        ['`ส่งออกเป็นไฟล์ SKILL.md / ลบ AI Skill นี้`', 'ปุ่ม Export / Danger', 'ดาวน์โหลดไฟล์ `SKILL.md` เก็บเป็น Backup หรือลบ Skill ออกจากระบบ'],
      ] },

      { t: 'callout', kind: 'tip', text: 'ควรแยก Skill สำหรับ **"สร้างเอกสาร"** (`QA Document Creation`) ออกจาก Skill สำหรับ **"ตรวจเอกสาร"** (`QA Consult`) เพื่อไม่ให้คำสั่งและเกณฑ์การตอบตีกัน' },
    ]
  },

  // ───────────────────────────── QA Member ─────────────────────────────
  {
    id: 'qa-member', group: 'platform', title: 'QA Member', icon: 'users',
    summary: 'จัดการบัญชีผู้ใช้ สิทธิ์เมนู สิทธิ์โครงการ โควตา AI Token และ Personal API Key',
    tags: ['member', 'users', 'rbac', 'permissions', 'api key', 'token', 'session', 'admin'],
    blocks: [
      { t: 'lead', text: 'ศูนย์จัดการบัญชีผู้ใช้งาน (RBAC) ขององค์กร — สร้างผู้ใช้ กำหนดสิทธิ์เข้าถึงระดับเมนูและโครงการ คุมโควตา AI Token รายเดือน บังคับออกจากระบบ (Session Control) และออก Personal API Key สำหรับ MCP / Chrome Extension' },
      { t: 'media', src: '/docs/screenshots/qa-member.png', alt: 'หน้าจอ QA Member Management แสดงการ์ดสรุปและตารางรายชื่อผู้ใช้งาน', caption: 'หน้าจอ QA Member Management — การ์ดสรุปสถานะบัญชี ตัวกรองค้นหา การจัดการสิทธิ์หลายคนพร้อมกัน (Bulk) และ Export CSV', badge: 'หน้าจอจริง • QA Member' },

      { t: 'h', id: 'member-entry', text: 'ทางเข้าเมนู & เงื่อนไขก่อนเริ่ม' },
      { t: 'list', items: [
        '**ทางเข้าเมนู:** `Sidebar ซ้าย → กลุ่ม Platform & Knowledge → QA Member`',
        '**สิทธิ์ผู้ใช้งาน (Role):** เฉพาะบทบาท `Admin` (`ADMIN_ONLY_VIEWS`)',
        '**เงื่อนไขก่อนเริ่ม:** ควรสร้างโครงการใน **Project Management** ไว้ก่อนเพื่อกำหนดสิทธิ์โครงการ (`Project Access`) ให้ผู้ใช้ได้ทันทีขณะสร้างบัญชี'
      ] },

      { t: 'h', id: 'member-add', text: 'ขั้นตอนที่ 1 — เพิ่มผู้ใช้งานและกำหนดสิทธิ์' },
      { t: 'steps', items: [
        { title: 'เปิดฟอร์มเพิ่มผู้ใช้งาน', text: 'กดปุ่ม **เพิ่มผู้ใช้งาน** มุมขวาบน จะเปิดหน้าต่างแท็บ **ข้อมูลบัญชี & โปรไฟล์**' },
        { title: 'กรอกข้อมูลบัญชีและโปรไฟล์', text: 'กรอก **Display Name***, **Username***, **Email Address***, เลือก **ระดับสิทธิ์ (Role)** (`Admin` / `User`), **แผนก / ตำแหน่งงาน**, และ `Trello / GitHub / LinkedIn` (ใช้เชื่อมกับ QA Board Card)' },
        { title: 'กำหนดสิทธิ์เมนู (Menu Permissions)', text: 'ติ๊กเลือกเมนูที่อนุญาต แยกกลุ่ม "เมนูผู้ดูแลระบบ" และ "เมนูผู้ใช้" (มีปุ่ม **เลือกทั้งหมด** / **ล้างกลุ่มนี้** หรือเลือกจาก **Template ชุดสิทธิ์** ที่บันทึกไว้)' },
        { title: 'กำหนดสิทธิ์โครงการ (Project Access)', text: 'เลือกให้เข้าถึง **ทุกโครงการ** หรือเลือกเฉพาะโครงการที่รับผิดชอบ' },
        { title: 'ตั้งค่าความปลอดภัย & โควตา Token', text: 'สลับไปแท็บ **ความปลอดภัย & Token** เพื่อตั้ง **โควตา AI Token รายเดือน** (`ไม่จำกัด` / `500K` / `2M` / `5M`) และติ๊ก **บังคับเปลี่ยนรหัสผ่านเมื่อเข้าสู่ระบบครั้งถัดไป**' },
        { title: 'บันทึกและส่งมอบรหัสผ่าน', text: 'หลังบันทึกจะมีหน้าต่างแสดงรหัสผ่านชั่วคราว กด **คัดลอกข้อมูลเข้าสู่ระบบทั้งหมด** เพื่อส่งให้ผู้ใช้งาน' },
      ] },

      { t: 'h', id: 'member-key', text: 'ขั้นตอนที่ 2 — ออก Personal API Key และจัดการหลายคนพร้อมกัน' },
      { t: 'steps', items: [
        { title: 'สร้าง Personal API Key (สำหรับ MCP / Chrome Extension)', text: 'กด **แก้ไขข้อมูลและสิทธิ์** ที่แถวผู้ใช้ → แท็บ **ความปลอดภัย & Token** → ส่วน "Personal API Keys / Extension Tokens" → ตั้งชื่อ Token (เช่น `Claude Code - ออฟฟิศ`) แล้วกดสร้าง' },
        { title: 'คัดลอก Key ทันที', text: 'กด **คัดลอก Token** รูปแบบ `sqa_…` ทันที (ระบบแสดงครั้งเดียวเพื่อความปลอดภัย) นำไปใช้ในเมนู **MCP Integration** หรือ **Chrome Extension**' },
        { title: 'จัดการหลายคนพร้อมกัน (Bulk Actions)', text: 'ติ๊กเลือกผู้ใช้หลายแถวในตาราง → เลือก **กำหนดโครงการ** (เพิ่ม / ถอด / ทุกโครงการ), **ใช้ชุดสิทธิ์ / Template**, **เปิดใช้งาน** หรือ **ปิดใช้งาน** แล้วกด **ยืนยันปรับสิทธิ์ (n คน)**' },
      ] },

      { t: 'h', id: 'member-fields', text: 'คู่มืออธิบาย Field, ตัวเลือก และปุ่มสำคัญ' },
      { t: 'table', head: ['Field / ปุ่ม / ตัวเลือก', 'ประเภท / ค่าที่รับ', 'หน้าที่และผลลัพธ์'], rows: [
        ['`สมาชิกทั้งหมด / Admin / User / เปิดใช้งาน`', 'KPI Filter Cards', 'แสดงยอดสรุปและคลิกเพื่อกรองตารางตามกลุ่มทันที'],
        ['`ค้นหา`', 'Search Input', 'ค้นหาผู้ใช้จาก Display Name, Username, อีเมล หรือแผนก'],
        ['`Display Name / Username / Email`', 'Text (บังคับ *)', 'ข้อมูลประจำตัวสำหรับเข้าสู่ระบบและแสดงผลใน Audit Log'],
        ['`ระดับสิทธิ์ (Role)`', 'Dropdown (`admin` / `user`)', 'กำหนดบทบาทหลัก — `admin` จัดการระบบได้แต่ไม่มีสิทธิ์ใช้ Master Agent'],
        ['`Trello / GitHub Username`', 'Text / URL (ไม่บังคับ)', 'เชื่อมโยงเจ้าของงานกับบอร์ดในเมนู **QA Board Card**'],
        ['`ชุดสิทธิ์เมนู / Template`', 'Checkbox Grid + Preset', 'กำหนดเมนูที่มองเห็นแบบละเอียด และบันทึกเป็น Template เพื่อใช้ซ้ำ'],
        ['`โควตา AI Token รายเดือน`', 'Preset (`ไม่จำกัด` / `500K` / `2M` / `5M`)', 'จำกัดปริมาณการใช้ AI Token ต่อเดือนของบัญชีนั้น'],
        ['`Session Control`', 'ปุ่ม Revoke Session', 'บังคับให้บัญชีนั้นออกจากระบบทุกอุปกรณ์ทันที'],
        ['`Personal API Keys`', 'Token Generator (`sqa_…`)', 'ออกหรือเพิกถอน API Key ส่วนตัวสำหรับ MCP Server และ Chrome Extension'],
        ['`ประวัติกิจกรรม & การใช้ AI Token`', 'Drawer รายบุคคล', 'เปิดดู Audit Log และกราฟการใช้ Token ของผู้ใช้งานคนนั้น'],
        ['`Export CSV`', 'ปุ่ม Export', 'ดาวน์โหลดรายชื่อและสิทธิ์ผู้ใช้งานเป็นไฟล์ CSV (ทั้งหมดหรือเฉพาะที่เลือก)'],
      ] },

      { t: 'callout', kind: 'info', text: 'ตามนโยบายความปลอดภัย **Admin ไม่มีสิทธิ์เข้าถึง Master Agent** — ส่วนผู้ใช้งานทุกคนสามารถแก้ไขรูปโปรไฟล์ อีเมล และเปลี่ยนรหัสผ่านของตัวเองได้จากเมนู **Profile** มุมล่างซ้าย' },
    ]
  },

  // ───────────────────────────── Exit Criteria ─────────────────────────────
  {
    id: 'exit-criteria', group: 'platform', title: 'Exit Criteria', icon: 'shield-check',
    summary: 'กำหนดชุดเกณฑ์ Quality Gate (KPI / Severity / Mandatory) สำหรับตรวจรับเอกสาร',
    tags: ['exit criteria', 'quality gate', 'kpi', 'verdict', 'dry-run', 'เกณฑ์ตรวจรับ'],
    blocks: [
      { t: 'lead', text: 'กำหนดชุดเกณฑ์ตรวจรับคุณภาพเอกสาร (Quality Gate) ที่ **QA Consult** และ **QA Document Creation** ใช้ตัดสินผล `PASS` / `CONDITIONAL PASS` / `FAIL` พร้อมโหมดให้ AI ช่วยร่างเกณฑ์และทดลองตรวจ (Dry-Run)' },
      { t: 'media', src: '/docs/screenshots/exit-criteria.png', alt: 'หน้าจอ Exit Criteria Quality Gate แสดงรายการ Template และข้อตรวจ KPI', caption: 'หน้าจอ Exit Criteria Quality Gate — จัดการชุดเกณฑ์มาตรฐาน 13 ข้อ ตั้งค่า KPI/Severity และทดลองตรวจ (Dry-Run)', badge: 'หน้าจอจริง • Exit Criteria' },

      { t: 'h', id: 'ec-entry', text: 'ทางเข้าเมนู & เงื่อนไขก่อนเริ่ม' },
      { t: 'list', items: [
        '**ทางเข้าเมนู:** `Sidebar ซ้าย → กลุ่ม Platform & Knowledge → Exit Criteria`',
        '**สิทธิ์ผู้ใช้งาน (Role):** เฉพาะบทบาท `Admin` (`ADMIN_ONLY_VIEWS`)',
        '**เงื่อนไขก่อนเริ่ม:** ระบบมีเกณฑ์มาตรฐานกลาง 13 ข้อให้กู้คืนได้ทันที หรือสร้างชุดเกณฑ์เฉพาะโครงการ/เฉพาะประเภทเอกสาร (`SRS`, `TestCase`, `UAT` ฯลฯ) เพิ่มเติมได้'
      ] },

      { t: 'h', id: 'ec-create', text: 'ขั้นตอนการใช้งาน — สร้าง ร่างด้วย AI และทดลองตรวจ' },
      { t: 'steps', items: [
        { title: 'สร้างชุดเกณฑ์ใหม่หรือกู้คืนเกณฑ์กลาง', text: 'กด **สร้างใหม่** เพื่อเริ่มชุดว่าง หรือกด **กู้คืนเกณฑ์กลาง (13 ข้อ)** เพื่อโหลดเกณฑ์มาตรฐานเริ่มต้น' },
        { title: 'ตั้งค่าขอบเขต Template', text: 'กรอก **ชื่อ Template**, เลือก **ประเภทเอกสารเป้าหมาย (Doc Type)** (`ALL` = ใช้กับทุกเอกสาร), เลือก **ขอบเขตโครงการ**, กำหนด **จำกัดรอบส่งแก้ของ AI อัตโนมัติ (1–10 รอบ)** และคำอธิบายวัตถุประสงค์' },
        { title: 'จัดการรายการข้อตรวจ', text: 'กด **เพิ่มข้อตรวจ** กำหนดชื่อข้อตรวจ, ตัวชี้วัด KPI, ค่าเป้าหมาย (เช่น `>= 95% API Pass`), Severity, Mandatory และ **ข้อหมวดผ่อนปรน (Conditional Pass)** — จัดลำดับด้วย **เลื่อนขึ้น / เลื่อนลง** หรือ **จัดรหัสข้อ 1.1–4.x**' },
        { title: 'ให้ AI ช่วยร่างเกณฑ์ (ทางเลือก)', text: 'กด **AI ร่างเกณฑ์** เลือกประเภทเอกสาร ใส่เงื่อนไขเฉพาะโครงการ แล้วเลือกว่าจะ "แทนที่รายการเดิม" หรือ "เพิ่มต่อท้าย"' },
        { title: 'ทดลองตรวจ (Dry-Run) และบันทึก', text: 'กด **ทดลองตรวจ** วางข้อความเอกสารตัวอย่างเพื่อทดสอบความแม่นยำโดยไม่บันทึกผลจริง จากนั้นกด **บันทึกเกณฑ์ Exit Criteria (`Ctrl+S`)**' },
      ] },

      { t: 'h', id: 'ec-fields', text: 'คู่มืออธิบาย Field, ตัวเลือก และปุ่มสำคัญ' },
      { t: 'table', head: ['Field / ปุ่ม / ตัวเลือก', 'ประเภท / ค่าที่รับ', 'หน้าที่และผลลัพธ์'], rows: [
        ['`ชื่อ Template`', 'Text (บังคับ)', 'ชื่อชุดเกณฑ์ เช่น `Universal Document Exit Criteria`'],
        ['`ประเภทเอกสารเป้าหมาย (Doc Type)`', 'Dropdown (`ALL` / `SRS` / `TestCase` ฯลฯ)', 'กำหนดว่าชุดเกณฑ์นี้ใช้กับเอกสารประเภทใด (`ALL` = เกณฑ์กลางทุกเอกสาร)'],
        ['`ขอบเขตโครงการ (Project Scope)`', 'Dropdown (`Global` / รายโครงการ)', 'เลือกใช้กับทุกโครงการหรือเฉพาะโครงการที่ระบุ'],
        ['`จำกัดรอบส่งแก้ของ AI (1–10 รอบ)`', 'Number Input (`1–10`)', 'จำนวนรอบสูงสุดที่ AI Auto Refine จะวนปรับแก้เอกสารให้ผ่านเกณฑ์'],
        ['`กู้คืนเกณฑ์กลาง (13 ข้อ)`', 'ปุ่ม Restore', 'สร้างชุดเกณฑ์มาตรฐานกลาง 13 ข้อกลับมาในระบบ'],
        ['`AI ร่างเกณฑ์`', 'Modal + AI Generator', 'ให้ AI ช่วยสร้างรายการข้อตรวจและค่าเป้าหมายตามบริบทโครงการ'],
        ['`ทดลองตรวจ (Dry-Run)`', 'Modal ทดสอบ', 'ลองประเมินข้อความตัวอย่างกับร่างเกณฑ์ปัจจุบันก่อนบันทึกใช้งานจริง'],
        ['`ข้อหมวดผ่อนปรน (Conditional Pass)`', 'Checkbox รายข้อ', 'อนุญาตให้ข้อที่ไม่ผ่านยังได้สถานะ "ผ่านแบบมีเงื่อนไข" แทน FAIL ทันที'],
        ['`กฎการตัดสินผล / คำอธิบาย KPI`', 'Modal อ้างอิง', 'เปิดดูเงื่อนไขการคำนวณ PASS / CONDITIONAL / FAIL และความหมาย KPI'],
        ['`บันทึกเกณฑ์ Exit Criteria (Ctrl+S)`', 'ปุ่ม Save (+ Undo / คืนค่าเดิม)', 'บันทึกชุดเกณฑ์ลงฐานข้อมูล หรือย้อนกลับค่าที่ยังไม่บันทึก'],
      ] },

      { t: 'callout', kind: 'tip', text: 'หลังแก้ไขเกณฑ์ Exit Criteria **ไม่ต้องอัปโหลดเอกสารใหม่** — ไปที่ผลตรวจเดิมใน **QA Consult** แล้วกด **"ประเมินเกณฑ์ใหม่"** ได้ทันที' },
    ]
  },
];

export const API_SECTIONS = [
  // ───────────────────────────── API Collections ─────────────────────────────
  {
    id: 'api-collections', group: 'api', title: 'API Collections', icon: 'arrow-left-right',
    summary: 'นำเข้า OpenAPI / Postman / cURL ดักจับ API ผ่าน Sniffer หรือ Chrome Extension และยิงทดสอบ',
    tags: ['api', 'openapi', 'swagger', 'postman', 'curl', 'sniffer', 'chrome extension', 'chrome sync'],
    blocks: [
      { t: 'lead', text: 'คลัง API ของโครงการที่ใช้งานเหมือน Postman — รองรับการนำเข้า OpenAPI / Swagger / Postman / cURL, ดักจับ API อัตโนมัติจากเว็บจริงผ่าน Sniffer หรือ Chrome Extension, ยิงทดสอบ Request และส่งต่อไปยัง QA Performance (k6) และ QA Security' },
      { t: 'media', src: '/docs/screenshots/api-collections.png', alt: 'หน้าจอ API Collections แสดงรายการ Collection ตัวแก้ไข Request และแผง Response', caption: 'หน้าจอ API Collections — เลือกโครงการ/Base URL ด้านบน จัดการคอลเลกชันด้านซ้าย และสร้าง/ยิงทดสอบ Request พร้อมดู Response ด้านขวา', badge: 'หน้าจอจริง • API Collections' },

      { t: 'h', id: 'api-entry', text: 'ทางเข้าเมนู & เงื่อนไขก่อนเริ่ม' },
      { t: 'list', items: [
        '**ทางเข้าเมนู:** `Sidebar ซ้าย → กลุ่ม API & Telemetry → API Collections`',
        '**สิทธิ์ผู้ใช้งาน (Role):** เฉพาะบทบาท `Admin` (`ADMIN_ONLY_VIEWS`)',
        '**เงื่อนไขก่อนเริ่ม:** เลือก **โครงการ** และ **Base URL** ของ Environment จากแถบด้านบนก่อนนำเข้าหรือบันทึก Request (หากใช้ **Chrome Sync** ต้องติดตั้ง Chrome Extension `Spectra QA - Network & API Sniffer` และใส่ Personal API Key จากเมนู **QA Member**)'
      ] },

      { t: 'h', id: 'api-import', text: 'ขั้นตอนที่ 1 — นำเข้า API หรือดักจับจากเว็บจริง' },
      { t: 'steps', items: [
        { title: 'เลือกโครงการและ Base URL', text: 'เลือก **โครงการ** และ **Base URL** ของ Environment ด้านบนสุดของหน้าจอ' },
        { title: 'นำเข้าจากไฟล์ Spec หรือ cURL (Import)', text: 'กด **Import** → เลือก **ไฟล์ OpenAPI / Swagger / Postman** (ตั้งชื่อ Collection หรือเว้นว่างเพื่อใช้ชื่อจากไฟล์) หรือวางคำสั่ง **cURL (Raw Text)** จาก Chrome DevTools แล้วเลือกเติมลงแท็บปัจจุบันหรือเปิดแท็บใหม่' },
        { title: 'ดักจับผ่าน Web API Discovery (Sniffer)', text: 'กด **Sniffer** ใส่ URL เว็บเป้าหมาย (และ Username/Password ถ้าต้อง Login) ระบบจะสำรวจและแสดงรายการ API ที่พบ — ติ๊กเลือก API ที่ต้องการแล้วกด **สร้างชุดใหม่** หรือ **เพิ่มเข้าชุดเดิม**' },
        { title: 'ซิงค์จาก Chrome Extension (Chrome Sync)', text: 'เปิดใช้งาน Extension `Spectra QA - Network & API Sniffer` ระหว่างกดใช้งานเว็บจริง จากนั้นกลับมากด **Chrome Sync** เพื่อดึง Endpoint ที่ดักจับได้เข้า Collection' },
      ] },

      { t: 'h', id: 'api-send', text: 'ขั้นตอนที่ 2 — สร้าง ยิงทดสอบ และบันทึก Request' },
      { t: 'steps', items: [
        { title: 'เปิดแท็บ Request ใหม่', text: 'กด **New Request** (หรือคลิก Request เดิมจาก Collection ด้านซ้าย) พิมพ์ URL หรือวางคำสั่ง `curl` ลงช่อง URL ได้โดยตรง' },
        { title: 'ตั้งค่าพารามิเตอร์และ Auth', text: 'กำหนดค่าในแท็บ **Params**, **Authorization** (`Bearer Token` / `API Key` / `Basic`), **Headers**, **Body** (Key-Value หรือ Bulk JSON พร้อมปุ่ม **Beautify**) และแท็บ **Settings** (หมวดหมู่, Base URL เฉพาะรายการ, คำอธิบาย Endpoint ให้ AI QA เข้าใจ)' },
        { title: 'ยิงทดสอบและตรวจสอบผลลัพธ์', text: 'กดส่ง Request (กด **Cancel Send** ได้หากค้าง) ดูผลตอบกลับในแท็บ **Response Body** (`Pretty` / `Raw`) และคัดลอก **cURL Snippet**' },
        { title: 'บันทึกเข้า Collection หรือส่งออก', text: 'กด **บันทึก Request (`Ctrl+S`)** เลือก Collection ปลายทางหรือสร้างชุดใหม่ และสามารถกด **ส่งออก JSON** เพื่อสำรอง Collection ได้' },
      ] },

      { t: 'h', id: 'api-fields', text: 'คู่มืออธิบาย Field, ตัวเลือก และปุ่มสำคัญ' },
      { t: 'table', head: ['Field / ปุ่ม / ตัวเลือก', 'ประเภท / ค่าที่รับ', 'หน้าที่และผลลัพธ์'], rows: [
        ['`โครงการ / Base URL`', 'Dropdown (แถบบน)', 'เลือกโครงการและ Environment URL ตั้งต้นสำหรับทุก Request ในหน้า'],
        ['`Import`', 'Modal (OpenAPI / Postman / cURL)', 'นำเข้าชุด API จากไฟล์ Spec หรือแปลงคำสั่ง cURL เป็น Request'],
        ['`Sniffer`', 'Modal (URL + Login ทางเลือก)', 'สำรวจเส้นทาง API อัตโนมัติจาก OpenAPI หรือการเปิดหน้าเว็บจริง'],
        ['`Chrome Sync`', 'Modal ซิงค์ Extension', 'ดึงรายการ API ที่ Chrome Extension ดักจับไว้เข้า Collection'],
        ['`Collections / History (n)`', 'Sidebar Tabs', 'สลับดูคอลเลกชันที่บันทึกไว้ หรือประวัติการยิง Request ย้อนหลัง'],
        ['`Params / Authorization / Headers / Body`', 'Request Builder Tabs', 'ตั้งค่า Query Params, Auth (`Bearer`/`API Key`/`Basic`), Headers และ Body JSON'],
        ['`Settings (Category & คำอธิบาย Endpoint)`', 'Request Metadata Tab', 'จัดโฟลเดอร์ใน Sidebar และเขียนคำอธิบายให้ AI QA นำไปสร้าง Test/Load Script ได้แม่นยำขึ้น'],
        ['`บันทึก Request (Ctrl+S) / บันทึกเป็น...`', 'ปุ่ม Save', 'บันทึก Request ลง Collection ปัจจุบันหรือคัดลอกไปชุดอื่น'],
        ['`ส่งออก JSON / ทำสำเนา / ลบ`', 'Collection & Request Actions', 'ส่งออกชุด API เป็นไฟล์ JSON ทำสำเนารายการ หรือลบชุด/รายการ'],
      ] },

      { t: 'callout', kind: 'tip', text: 'การเขียน **"คำอธิบาย Endpoint"** ในแท็บ Settings และจัดหมวดหมู่ให้ชัดเจน จะช่วยให้ **QA Performance** (สร้างสคริปต์ k6) และ **QA Security** (API Scan & Auth Matrix) วิเคราะห์ Endpoint ได้แม่นยำขึ้นมาก' },
    ]
  },

  // ───────────────────────────── Token Usage ─────────────────────────────
  {
    id: 'token-usage', group: 'api', title: 'Token Usage', icon: 'chart',
    summary: 'ติดตามการใช้งาน Gemini API, จำนวน Token, ค่าใช้จ่าย USD/THB และเครดิตคงเหลือ',
    tags: ['token', 'usage', 'cost', 'billing', 'gemini', 'telemetry', 'credits', 'ค่าใช้จ่าย'],
    blocks: [
      { t: 'lead', text: 'Dashboard ติดตามการใช้งาน Gemini API และค่าใช้จ่าย (USD / THB) แบบเรียลไทม์ แยกตามฟีเจอร์ Agent, โมเดล AI (Input / Output + Think) พร้อมคำนวณยอดเครดิตคงเหลือขององค์กร' },
      { t: 'media', src: '/docs/screenshots/token-usage.png', alt: 'หน้าจอ Token Usage แสดงการ์ดสรุป Token ค่าใช้จ่าย และตารางแยกตามฟีเจอร์', caption: 'หน้าจอ Gemini API Usage & Cost Dashboard — สรุปจำนวน Request, Token, ค่าใช้จ่าย USD/THB และยอดเครดิตคงเหลือ', badge: 'หน้าจอจริง • Token Usage' },

      { t: 'h', id: 'tu-entry', text: 'ทางเข้าเมนู & เงื่อนไขก่อนเริ่ม' },
      { t: 'list', items: [
        '**ทางเข้าเมนู:** `Sidebar ซ้าย → กลุ่ม API & Telemetry → Token Usage`',
        '**สิทธิ์ผู้ใช้งาน (Role):** เฉพาะบทบาท `Admin` (`ADMIN_ONLY_VIEWS`)',
        '**เงื่อนไขก่อนเริ่ม:** ระบบบันทึก Token จากทุกการเรียก Gemini API ผ่าน `gemini_utils.py` อัตโนมัติ ไม่ต้องตั้งค่าเพิ่ม (หากต้องการดูยอดเครดิตคงเหลือ ให้กรอกยอดเครดิตสะสม THB ในปุ่ม **แก้ไขเครดิต**)'
      ] },

      { t: 'h', id: 'tu-usage', text: 'ขั้นตอนการใช้งาน — ตรวจสอบต้นทุนและจัดการเครดิต' },
      { t: 'steps', items: [
        { title: 'เลือกช่วงเวลาที่ต้องการดู', text: 'เลือกตัวกรอง **กรอง:** เป็น `ทั้งหมด (All-time)` / `วันนี้` / `เดือนนี้` / `ปีนี้` การ์ดสรุปและตารางทั้งหมดจะอัปเดตตามช่วงเวลาทันที' },
        { title: 'อ่านการ์ดสรุปภาพรวม', text: 'ตรวจสอบจำนวน Request รวม, ปริมาณ Token รวม, ค่าใช้จ่ายประมาณการ (USD / THB) และยอดเครดิตคงเหลือ' },
        { title: 'วิเคราะห์ตารางแยกตามฟีเจอร์และโมเดล', text: 'ดูตาราง **การใช้งานแยกตามฟีเจอร์ / Agent** เพื่อหาว่าเมนูใดใช้ Token สูงสุด, ตาราง **การใช้งานแยกตามโมเดล AI** (แยก Input / Output + Think), และ **ประวัติการสแกนและการเรียกใช้ AI Agent** รายรายการ' },
        { title: 'ตั้งยอดเครดิตสะสม (Admin)', text: 'กด **แก้ไขเครดิต** กรอก **เครดิตสะสมทั้งหมด (THB)** (เช่น `1000`) แล้วบันทึก เพื่อให้ระบบคำนวณยอดคงเหลือและแจ้งเตือนเมื่อใกล้หมด' },
      ] },

      { t: 'h', id: 'tu-fields', text: 'คู่มืออธิบาย Field, ตัวเลือก และปุ่มสำคัญ' },
      { t: 'table', head: ['Field / ปุ่ม / ตัวเลือก', 'ประเภท / ค่าที่รับ', 'หน้าที่และผลลัพธ์'], rows: [
        ['`กรอง:`', 'Dropdown (`ทั้งหมด` / `วันนี้` / `เดือนนี้` / `ปีนี้`)', 'กำหนดช่วงเวลาของข้อมูลสรุปและประวัติการใช้งานทั้งหมด'],
        ['`การ์ดสรุป KPI`', 'Metric Cards (4 ใบ)', 'แสดงจำนวน Request, ปริมาณ Token, ค่าใช้จ่าย USD/THB และเครดิตคงเหลือ'],
        ['`แก้ไขเครดิต`', 'Inline Input (THB)', 'ระบุยอดเครดิตสะสมทั้งหมดเป็นบาท (THB) เพื่อใช้หักลบค่าใช้จ่ายจริง'],
        ['`ตารางราคา`', 'Modal อ้างอิง', 'แสดงอัตราค่าบริการต่อ 1M Input / Output Token ของแต่ละโมเดล Gemini ที่ใช้คำนวณ'],
        ['`การใช้งานแยกตามฟีเจอร์ / Agent`', 'Summary Table', 'สรุปจำนวนครั้ง Token และต้นทุนแยกตามเมนู/Agent'],
        ['`การใช้งานแยกตามโมเดล AI`', 'Summary Table', 'เปรียบเทียบปริมาณ Input Token และ Output + Thinking Token ของแต่ละโมเดล'],
        ['`ประวัติการสแกนและการเรียกใช้ AI Agent`', 'Log Table', 'แสดงประวัติการเรียกใช้ AI รายครั้งพร้อมเวลา ฟีเจอร์ โมเดล และค่าใช้จ่าย'],
        ['`รีเฟรช`', 'ปุ่ม Reload', 'โหลดข้อมูลสถิติและประวัติการใช้งานล่าสุดจากฐานข้อมูล'],
      ] },

      { t: 'callout', kind: 'info', text: 'หากต้องการจำกัดปริมาณการใช้ AI Token รายบุคคล ให้ไปตั้งค่าที่เมนู **QA Member → ความปลอดภัย & Token** และสามารถดู Job Queue กับ Smart Model Router เพิ่มเติมได้ที่ **Release & Ops Hub**' },
    ]
  },
];
