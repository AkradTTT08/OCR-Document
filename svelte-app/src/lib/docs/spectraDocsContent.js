// Content of the "Spectra QA Doc" page (SpectraDocs.svelte).
// Each section: { id, group, title, icon, agentView?, blocks: [...] }.
// Block types: lead, p, h (sub-heading, listed in "On this page"), steps, callout, code, table,
// cards, flow, engines, agent (card from qaAgentsCatalog by view), arch (animated diagram),
// mcpTools. Inline text supports **bold** and `code`.

export const DOC_GROUPS = [
  { id: 'start', title: 'Getting Started' },
  { id: 'platform', title: 'Platform & Knowledge' },
  { id: 'api', title: 'API & Telemetry' },
  { id: 'discovery', title: 'Discovery & Docs' },
  { id: 'quality', title: 'Quality & Testing' },
  { id: 'agents', title: 'AI Agents' },
  { id: 'mcp', title: 'MCP Integration' }
];

export const DOC_SECTIONS = [
  // ───────────────────────────── Getting Started ─────────────────────────────
  {
    id: 'overview', group: 'start', title: 'Overview', icon: '✦',
    blocks: [
      { t: 'lead', text: 'Spectra QA คือแพลตฟอร์ม QA อัจฉริยะครบวงจร ที่รวม **8 AI Agent ผู้เชี่ยวชาญ** ไว้ในที่เดียว ตั้งแต่อ่านเอกสารต้นทาง ตรวจคุณภาพเอกสาร สร้าง Test Case ไปจนถึงรัน Automated Test บนระบบจริงและตัดสินใจ Go/No-Go ก่อนขึ้น Production' },
      { t: 'h', id: 'what-you-learn', text: 'คุณจะได้เรียนรู้' },
      { t: 'list', items: [
        'ภาพรวมและสถาปัตยกรรมของระบบ',
        'วิธีใช้งานแต่ละเมนูทีละขั้นตอน และ Agent ที่ทำงานอยู่เบื้องหลัง',
        'การเชื่อมต่อ AI ภายนอก (Claude Code / Claude Desktop / Cursor) ผ่าน MCP',
        'การใช้ MCP ทำงานแต่ละเมนูแทนการกดหน้าจอ'
      ] },
      { t: 'h', id: 'core-loop', text: 'วงจรการทำงานหลัก' },
      { t: 'flow', items: [
        { icon: '📥', title: 'นำเข้า', text: 'OCR + Knowledge Base' },
        { icon: '📐', title: 'กำหนดมาตรฐาน', text: 'AI Skills + Exit Criteria' },
        { icon: '📝', title: 'สร้าง-ตรวจเอกสาร', text: 'Doc Creation ↔ QA Consult' },
        { icon: '🤖', title: 'ทดสอบ', text: 'Automation / Performance / Security' },
        { icon: '🚦', title: 'ตัดสินใจ', text: 'Release & Ops Hub' }
      ] },
      { t: 'h', id: 'roles', text: 'บทบาทผู้ใช้งาน' },
      { t: 'table', head: ['บทบาท', 'เห็นเมนู', 'หมายเหตุ'], rows: [
        ['Admin', 'Platform & Knowledge, API & Telemetry และเมนู QA ตามสิทธิ์', 'จัดการผู้ใช้ สิทธิ์ โครงการ และ API Key — ไม่มีสิทธิ์ใช้ Master Agent'],
        ['User', 'เมนู QA ตามที่ Admin เปิดให้', 'ทำงานได้เฉพาะโครงการที่ได้รับมอบหมาย'],
      ] },
      { t: 'callout', kind: 'tip', text: 'เริ่มต้นเสมอด้วยการเลือก **โครงการ** แล้วอัปโหลด SRS ของโครงการเข้า **Knowledge Base** — ทุก Agent จะอ้างอิงเอกสารชุดนี้' }
    ]
  },
  {
    id: 'architecture', group: 'start', title: 'สถาปัตยกรรมระบบ', icon: '⬡',
    blocks: [
      { t: 'lead', text: 'ระบบแบ่งเป็น 4 ชั้น: หน้าเว็บ (Svelte) → API (Flask) → AI Agents & Engines → ฐานข้อมูลและเครื่องมือทดสอบ โดยมี MCP Server เป็นประตูให้ AI ภายนอกเรียกใช้ความสามารถเดียวกัน' },
      { t: 'arch' },
      { t: 'h', id: 'stack', text: 'Tech Stack' },
      { t: 'table', head: ['ชั้น', 'เทคโนโลยี', 'หน้าที่'], rows: [
        ['Frontend', 'Svelte 5 + Vite 8, Mermaid, Three.js, xyflow', 'หน้าจอทุกเมนู แผนภาพ และห้องแล็บ 3D'],
        ['Web / Proxy', 'nginx', 'เสิร์ฟหน้าเว็บ และส่งต่อ `/api` ไปยัง Backend'],
        ['Backend API', 'Flask 3 + Gunicorn (1 worker × 16 threads)', '13 Blueprints แยกตามโดเมน, JWT + RBAC ระดับเมนูและโครงการ'],
        ['AI', 'Google Gemini (`gemini-3.1-flash-lite`) ผ่าน `gemini_utils.py`', 'สลับ API Key อัตโนมัติ, บันทึก Token และคุมค่าใช้จ่าย'],
        ['RAG', 'pgvector + `paraphrase-multilingual-MiniLM-L12-v2` (384 มิติ)', 'ค้นหาเชิงความหมายภาษาไทย-อังกฤษ (Hybrid Search)'],
        ['Database', 'PostgreSQL 16: `qa_agent_db` (8123), `spectra_auth_db` (8124)', 'ข้อมูล QA / เอกสาร / ผลรัน และข้อมูลผู้ใช้ / สิทธิ์ แยกกัน'],
        ['Test Runner', 'Playwright (`@playwright/test` TypeScript) + Chromium', 'รันสคริปต์ Automation แบบ Live พร้อมภาพหน้าจอและวิดีโอ'],
        ['Security', 'OWASP ZAP, Gitleaks, Trivy, Nuclei', 'DAST, ตรวจ Secret, ช่องโหว่ Dependency และ Template Scan'],
        ['MCP', 'FastMCP (stdio + SSE พอร์ต 8000)', 'เปิดเครื่องมือของระบบให้ Claude / Cursor เรียกใช้'],
      ] },
      { t: 'h', id: 'deploy', text: 'การ Deploy (Docker Compose)' },
      { t: 'cards', items: [
        { icon: '🌐', title: 'frontend', text: 'nginx + ไฟล์ Svelte ที่ build แล้ว' },
        { icon: '⚙️', title: 'backend', text: 'Flask + Playwright + เครื่องมือ Security' },
        { icon: '🔌', title: 'mcp_server', text: 'MCP แบบ SSE พอร์ต 8000' },
        { icon: '🗄️', title: 'qa_agent_db', text: 'pgvector — ข้อมูล QA และเวกเตอร์' },
        { icon: '🔐', title: 'spectra_auth_db', text: 'ผู้ใช้ สิทธิ์ และ Token' },
        { icon: '🛡️', title: 'owasp_zap', text: 'ZAP ภายใน Docker เท่านั้น' },
      ] },
      { t: 'h', id: 'guardrails', text: 'Guardrails ด้านความปลอดภัย' },
      { t: 'list', items: [
        '**RBAC** — ทุก API ตรวจสิทธิ์เมนู (`menu_required`) และสิทธิ์โครงการ (`project_access_required`)',
        '**SSRF Guard** — Playwright และ MCP ไม่ยอมเปิด URL ภายในเครือข่ายที่ไม่ได้อนุญาต',
        '**RCE Denylist** — สคริปต์ทดสอบที่มีคำสั่งอันตรายจะถูกปฏิเสธก่อนรัน',
        '**Delete Guard** — สคริปต์ Playwright ลบได้เฉพาะข้อมูลที่ชุดทดสอบสร้างเอง',
        '**HITL Approval** — Active Scan ของ ZAP ต้องมีคนอนุมัติก่อนทุกครั้ง',
      ] },
    ]
  },
  {
    id: 'agents-map', group: 'start', title: 'รู้จัก 8 AI Agents', icon: '◎',
    blocks: [
      { t: 'lead', text: 'แต่ละเมนู QA มี "ดร." ประจำสถานี — Agent ผู้เชี่ยวชาญที่มีบุคลิก เสียงพูด และความเชี่ยวชาญเฉพาะด้าน คลิกการ์ดเพื่อไปที่คู่มือของเมนูนั้น' },
      { t: 'agentGrid' },
      { t: 'callout', kind: 'info', text: 'นอกจาก 8 ดร. ยังมี **Engine เบื้องหลัง** เช่น Agent 1 (สกัด Requirement), Agent 3 (Coverage), Agent 6 (สร้างเอกสาร), Agent 7 (Flow/Diagram) และ Master Agent ซึ่งอธิบายไว้ในแต่ละเมนู' },
    ]
  },
  {
    id: 'quickstart', group: 'start', title: 'เริ่มต้นใช้งานใน 5 นาที', icon: '⚡',
    blocks: [
      { t: 'steps', items: [
        { title: 'เข้าสู่ระบบและเลือกโครงการ', text: 'เลือกโครงการที่รับผิดชอบจากตัวเลือกโครงการ ข้อมูลทุกเมนูจะแยกตามโครงการ' },
        { title: 'อัปโหลด SRS เข้า Knowledge Base', text: 'ตั้งหมวดเป็น SRS และติ๊ก Golden Data ระบบจะตัด Chunk, สร้างเวกเตอร์ และให้ Agent 1 สกัด Requirement (FR/NFR) อัตโนมัติ' },
        { title: 'อัปโหลด Test Case (ถ้ามี)', text: 'ตั้งหมวดเป็น TestCase เพื่อให้ QA Test Automation และ Agent 3 นำไปคำนวณ Coverage' },
        { title: 'ตรวจเอกสารด้วย QA Consult', text: 'ส่งเอกสารเข้า Scan Group เพื่อหา Findings และประเมิน Exit Criteria Gate' },
        { title: 'ทดสอบระบบจริง', text: 'ใช้ QA Test Automation 5 Phase เพื่อสร้างและรันสคริปต์ Playwright แล้วดูผลใน Release & Ops Hub' },
      ] },
    ]
  },

  // ─────────────────────────── Platform & Knowledge ───────────────────────────
  {
    id: 'scan-ocr', group: 'platform', title: 'Scan OCR', icon: '⌗',
    blocks: [
      { t: 'lead', text: 'สแกน PDF / รูปภาพภาษาไทย-อังกฤษ เป็น Markdown พร้อมตรวจคำผิดและรูปแบบเอกสาร' },
      { t: 'engines', items: [
        { name: 'OCR Engine', file: 'ocr_engine.py', text: 'Hybrid: อ่านข้อความจาก PDF โดยตรงก่อน หน้าที่เป็นภาพใช้ Gemini Vision' },
        { name: 'Spell Checker', file: 'spell_checker.py', text: 'ตรวจคำผิด 3 ชั้น (พจนานุกรม → กฎ → AI) พร้อมพจนานุกรมเฉพาะทาง' },
        { name: 'Format Checker', file: 'format_checker.py', text: 'ตรวจรูปแบบเอกสารด้วยกฎ Regex' },
      ] },
      { t: 'steps', items: [
        { title: 'อัปโหลดไฟล์', text: 'ลากไฟล์ PDF หรือรูปภาพ เลือก "ทั้งหมด" หรือ "กำหนดช่วง" หน้า' },
        { title: 'ดูผลแบบ Real-time', text: 'ผล OCR แสดงทีละหน้าพร้อมรายการคำผิดและตำแหน่ง' },
        { title: 'จัดการคำศัพท์', text: 'คำเฉพาะธุรกิจที่ถูกแจ้งผิด เพิ่มเข้า Custom Dictionary เพื่อไม่ให้แจ้งซ้ำ' },
        { title: 'ส่งต่อ', text: 'ดาวน์โหลดผล หรือส่งเข้า Knowledge Base เป็นเอกสารของโครงการ' },
      ] },
    ]
  },
  {
    id: 'project-management', group: 'platform', title: 'Project Management', icon: '▣',
    blocks: [
      { t: 'lead', text: 'ศูนย์กลางจัดการโครงการ — ข้อมูลทุกอย่าง (เอกสาร ผลตรวจ สคริปต์ ผลรัน) แยกตามโครงการ (Project Isolation)' },
      { t: 'steps', items: [
        { title: 'สร้างโครงการ', text: 'กด + New Project ใส่ชื่อและ Project Code สั้นๆ (เช่น PRJ-2026) — รหัสนี้แสดงบนหัวรายงานและไฟล์ Excel' },
        { title: 'เพิ่ม Site / Environment', text: 'กด + เพิ่ม Site เพื่อกำหนด URL ของระบบที่ทดสอบ (เช่น Test / UAT) ใช้ใน QA Test Automation และ Security' },
        { title: 'ตรวจความพร้อมคลังข้อมูล', text: 'ดูจำนวนเอกสารและ Requirement ของโครงการก่อนเริ่มงาน' },
      ] },
      { t: 'callout', kind: 'warn', text: 'ระบบทดสอบควรเป็น Environment ทดสอบเท่านั้น ห้ามชี้ไปที่ Production' },
    ]
  },
  {
    id: 'knowledge-base', group: 'platform', title: 'Knowledge Base', icon: '◈',
    blocks: [
      { t: 'lead', text: 'คลังเอกสารของโครงการ (RAG) ที่ทุก Agent ใช้อ้างอิง — ค้นหาเชิงความหมายได้ทั้งภาษาไทยและอังกฤษ' },
      { t: 'engines', items: [
        { name: 'Semantic Chunking + Embedding', file: 'db_ingestion.py', text: 'ตัดเอกสารเป็น Chunk ตามหัวข้อ ใส่ Breadcrumb แล้วสร้างเวกเตอร์ 384 มิติ' },
        { name: 'Agent 1 — Requirement Ingestion', file: 'agent_1_ingestion.py', text: 'สกัด Requirement ตามรหัส (FR/NFR/REQ) จากเอกสาร SRS เป็นข้อมูลโครงสร้าง' },
      ] },
      { t: 'steps', items: [
        { title: 'เพิ่มเอกสาร', text: 'กด "เพิ่มเอกสารเข้า Knowledge Base" รองรับ PDF / Markdown / Excel' },
        { title: 'เลือกหมวดให้ถูก', text: 'SRS = เอกสารข้อกำหนด (ใช้สกัด Requirement), TestCase = เอกสาร Test Case, Reference = เอกสารอ้างอิงอื่น' },
        { title: 'ตั้ง Golden Data', text: 'ติ๊กเอกสารหลักเป็น Golden Data — ได้คะแนนความสำคัญสูงกว่าเวลาค้นหา' },
        { title: 'ทดสอบค้นหา', text: 'พิมพ์คำถาม แล้วกด "ดู Chunk ที่ตรงกัน" เพื่อตรวจว่า AI จะเห็นข้อมูลส่วนไหน' },
        { title: 'Re-index', text: 'หลังแก้เอกสารหรือเปลี่ยนโมเดล กด "เริ่ม Re-index" เพื่อสร้างเวกเตอร์ใหม่' },
      ] },
      { t: 'callout', kind: 'tip', text: 'เมื่อ BA ยืนยัน Expected Result ที่ปรับจากผลรันจริง (QA Test Automation → ประวัติการรัน) ระบบจะแก้แถวนั้นในเอกสาร Test Case ของ Knowledge Base ให้อัตโนมัติ' },
    ]
  },
  {
    id: 'ai-skills', group: 'platform', title: 'AI Skills', icon: '✧',
    blocks: [
      { t: 'lead', text: 'กำหนด "วิธีคิด" ให้ AI — โครงสร้างหัวข้อ ตาราง และกฎเฉพาะทางของเอกสารแต่ละประเภท' },
      { t: 'steps', items: [
        { title: 'สร้าง Skill', text: 'กด + สร้าง AI Skill ใหม่ ระบุประเภทเอกสารเป้าหมาย' },
        { title: 'เขียน Blueprint', text: 'กำหนดหัวข้อ ตาราง ระดับรายละเอียด และกฎที่ต้องตรวจ' },
        { title: 'ทดลองกับ Agent', text: 'เลือก QA Doc Creator / QA Consult / MCP Server เพื่อดู Payload ที่ Agent จะได้รับ' },
      ] },
      { t: 'callout', kind: 'tip', text: 'แยก Skill สำหรับ "สร้างเอกสาร" ออกจาก Skill สำหรับ "ตรวจเอกสาร" เพื่อไม่ให้กฎตีกัน' },
    ]
  },
  {
    id: 'qa-member', group: 'platform', title: 'QA Member', icon: '☰',
    blocks: [
      { t: 'lead', text: 'จัดการบัญชีผู้ใช้ สิทธิ์เมนู ขอบเขตโครงการ โควตา Token และ API Key (Admin)' },
      { t: 'steps', items: [
        { title: 'สร้างบัญชี', text: 'กำหนดบทบาท Admin / User และเลือกเมนูที่มองเห็นได้' },
        { title: 'กำหนดโครงการ', text: 'ผูกผู้ใช้กับโครงการ (ทีละคนหรือแบบ Bulk)' },
        { title: 'โควตา Token', text: 'ตั้งโควตารายเดือน 500K / 2M / 5M หรือไม่จำกัด' },
        { title: 'Personal API Keys', text: 'สร้าง Key รูปแบบ `sqa_…` ให้ผู้ใช้ — ใช้กับ MCP และ Chrome Extension' },
        { title: 'Session Control', text: 'บังคับออกจากระบบ หรือปิดใช้งานบัญชีได้ทันที' },
      ] },
    ]
  },
  {
    id: 'exit-criteria', group: 'platform', title: 'Exit Criteria', icon: '⛉',
    blocks: [
      { t: 'lead', text: 'เกณฑ์ตรวจรับเอกสาร (Quality Gate) ที่ QA Consult และ QA Document Creation ใช้ตัดสินผ่าน / ไม่ผ่าน' },
      { t: 'steps', items: [
        { title: 'แยกเกณฑ์กลางและเฉพาะประเภท', text: 'เกณฑ์ ALL ใช้กับทุกเอกสาร ส่วนเกณฑ์เฉพาะใช้กับประเภทนั้น (SRS, Test Case ฯลฯ)' },
        { title: 'กำหนด KPI / Severity / Mandatory', text: 'ข้อ Mandatory ที่ไม่ผ่านจะทำให้ Gate ไม่ผ่านทันที' },
        { title: 'ให้ AI ช่วยร่าง', text: 'กด "AI ช่วยร่างรายการ Exit Criteria" แล้วปรับแก้ก่อนบันทึก' },
      ] },
    ]
  },

  // ──────────────────────────── API & Telemetry ────────────────────────────
  {
    id: 'api-collections', group: 'api', title: 'API Collections', icon: '⇄',
    blocks: [
      { t: 'lead', text: 'คลัง API ของโครงการ — นำเข้า OpenAPI / Postman / cURL หรือดักจับจากเบราว์เซอร์จริง' },
      { t: 'steps', items: [
        { title: 'นำเข้า API', text: 'กด "นำเข้า API (Import Spec หรือ cURL)"' },
        { title: 'ดักจับจากเว็บจริง', text: 'ติดตั้ง Chrome Extension "Spectra QA - Network & API Sniffer" ใช้ Personal API Key แล้ว Sync เข้าคลัง' },
        { title: 'Web API Discovery', text: 'ให้ระบบสำรวจ Route จาก OpenAPI หรือ Sniffer ของเว็บเป้าหมาย' },
        { title: 'ใช้ต่อ', text: 'API ในคลังถูกใช้โดย QA Performance (k6) และ QA Security (API Scan)' },
      ] },
    ]
  },
  {
    id: 'token-usage', group: 'api', title: 'Token Usage', icon: '◔',
    blocks: [
      { t: 'lead', text: 'Dashboard การใช้งาน Gemini และค่าใช้จ่าย แยกตามโมเดล เมนู และผู้ใช้' },
      { t: 'list', items: [
        'ดูจำนวน Token และค่าใช้จ่าย (USD) ตามช่วงเวลา',
        'แยกตามโมเดล AI และ Endpoint ที่เรียกใช้',
        'ตรวจเครดิตคงเหลือและผู้ใช้ที่ใช้เกินโควตา',
      ] },
    ]
  },

  // ─────────────────────────── Discovery & Docs ───────────────────────────
  {
    id: 'qa-consult', group: 'discovery', title: 'QA Consult', icon: '⚖', agentView: 'qa_consult',
    blocks: [
      { t: 'lead', text: 'ตรวจคุณภาพเอกสารเทียบ Knowledge Base ของโครงการ และประเมิน Exit Criteria Gate' },
      { t: 'agent', view: 'qa_consult' },
      { t: 'engines', items: [
        { name: 'QAConsultAgent', file: 'orchestrator/agents.py', text: 'ตรวจหลายขั้น (Multi-stage) แบบ Streaming' },
        { name: 'Exit Criteria Gate', file: 'routes/exit_criteria.py', text: 'ให้คะแนนตามเกณฑ์ Mandatory / KPI / Severity' },
      ] },
      { t: 'steps', items: [
        { title: 'เลือก Scan Group', text: 'สร้างหรือเลือกกลุ่มการตรวจ เอกสารเวอร์ชันใหม่ควรส่งเข้ากลุ่มเดิมเพื่อเทียบกับรอบก่อน' },
        { title: 'อัปโหลดเอกสาร', text: 'รองรับ PDF, Excel และ Markdown' },
        { title: 'อ่าน QA Audit Findings', text: 'รายการปัญหาแยก Critical / High / Medium / Low พร้อมหลักฐานจากเอกสาร' },
        { title: 'ดูผล Exit Criteria', text: 'ผ่าน / ไม่ผ่านรายข้อ กด "ประเมินเกณฑ์ใหม่" ได้โดยไม่ต้องอัปโหลดซ้ำ' },
        { title: 'ส่งต่อ', text: 'ส่งอีเมลรายงาน, ส่งแก้กลับ QA Document Creation (Auto Refine) หรือบันทึกเข้า KB เมื่อผ่าน' },
      ] },
    ]
  },
  {
    id: 'qa-doc-creation', group: 'discovery', title: 'QA Document Creation', icon: '✎', agentView: 'qa_doc_creation',
    blocks: [
      { t: 'lead', text: 'สร้างและปรับปรุงเอกสาร QA (SRS, Test Case, UAT, Exit Criteria) จากคลังเอกสารของโครงการ' },
      { t: 'agent', view: 'qa_doc_creation' },
      { t: 'engines', items: [
        { name: 'Agent 6 — Doc Creator', file: 'agent_6_doc_creator.py', text: 'สร้างเอกสาร / PDF และแก้เฉพาะจุด (Surgical Refinement)' },
        { name: 'Test Case Generator', file: 'testcase_generator.py', text: 'สร้าง Workbook Test Case แยกตามเมนู คุมงบ USD' },
      ] },
      { t: 'steps', items: [
        { title: 'กรอกชื่อและเลือกประเภทเอกสาร', text: 'เช่น Test Case, SRS, UAT Script' },
        { title: 'ตัวเลือกเสริม', text: 'เลือก AI Skill, เอกสารอ้างอิง และพิมพ์คำสั่งเพิ่มเติม' },
        { title: 'สร้างเอกสาร', text: 'ดูผลและดาวน์โหลด (Markdown / Excel / PDF)' },
        { title: 'ส่งตรวจ QA Consult', text: 'คลิกเดียวส่งตรวจ ถ้าไม่ผ่านใช้ Auto Refine ให้ AI แก้ตาม Findings' },
      ] },
    ]
  },
  {
    id: 'qa-analysis-diagram', group: 'discovery', title: 'QA Analysis Diagram', icon: '⌘', agentView: 'qa_analysis_diagram',
    blocks: [
      { t: 'lead', text: 'สร้างแผนภาพ System Flow, Sequence, Architecture และ Screen Flow จาก Requirement' },
      { t: 'agent', view: 'qa_analysis_diagram' },
      { t: 'engines', items: [
        { name: 'Agent 7 — Flow Analyzer', file: 'agent_7_flow_analyzer.py', text: 'สร้าง Sitemap, Mermaid Diagram, Wireframe และ UI Mockup' },
      ] },
      { t: 'steps', items: [
        { title: 'เลือกประเภทแผนภาพ', text: 'System Flow / Sequence / Architecture / Screen Flow' },
        { title: 'เพิ่มบริบท', text: 'อัปโหลดรูป Screen Mockup / Wireframe หรือเชื่อม Figma MCP' },
        { title: 'ตรวจและปรับ', text: 'แก้โค้ด Mermaid หรือคัดลอกเป็น HTML' },
        { title: 'บันทึก', text: 'แผนภาพที่บันทึกจะเป็นบริบทให้ Agent อื่น (เช่นสร้าง Test Case ครบทุกเส้นทาง)' },
      ] },
    ]
  },

  // ─────────────────────────── Quality & Testing ───────────────────────────
  {
    id: 'qa-board', group: 'quality', title: 'QA Board Card', icon: '▤', agentView: 'qa_board',
    blocks: [
      { t: 'lead', text: 'กระดานงาน QA เชื่อม Trello / GitHub Issues แบบสองทาง พร้อมให้ Agent ทดสอบจากการ์ดงาน' },
      { t: 'agent', view: 'qa_board' },
      { t: 'engines', items: [
        { name: 'Card Tester', file: 'agent_card_tester.py', text: 'จับคู่การ์ดกับ Test Case / สคริปต์ แล้วรันทดสอบ' },
      ] },
      { t: 'steps', items: [
        { title: 'เชื่อมต่อ', text: 'ใส่ Trello API Key / Token / Board ID หรือ GitHub Repository' },
        { title: 'จัดการการ์ด', text: 'คอลัมน์ To Do → In Progress → Feature Testing → Testing (Agent) → Done' },
        { title: 'กรองและค้นหา', text: 'กรองตาม Label, สมาชิก, ประเภท และสถานะ' },
        { title: 'ให้ Agent ทดสอบ', text: 'ย้ายการ์ดไป Testing (Agent) เพื่อให้ระบบหาและรันทดสอบที่เกี่ยวข้อง แล้วอัปเดตผลกลับการ์ด' },
      ] },
    ]
  },
  {
    id: 'qa-automation', group: 'quality', title: 'QA Test Automation', icon: '▶', agentView: 'qa_automate',
    blocks: [
      { t: 'lead', text: 'สร้างและรัน Automated Test (Playwright TypeScript, Page Object Model) บนระบบจริงใน 5 Phase พร้อมหลักฐานรูป/วิดีโอและการแยกสาเหตุว่าใครผิด' },
      { t: 'agent', view: 'qa_automate' },
      { t: 'engines', items: [
        { name: 'Automation Engine', file: 'agent_playwright_automation.py', text: 'เอนจินหลัก 5 Phase + SSRF Guard' },
        { name: 'Agent 3 — Alignment', file: 'agent_3_alignment.py', text: 'Coverage Requirement ↔ Test Case และ Gap Analysis' },
        { name: 'Test Data Agent', file: 'agent_test_data.py', text: 'ตรวจความพร้อม Test Data และหาค่าจริงจากระบบ (อ่านอย่างเดียว)' },
        { name: 'Live Runner', file: 'agent_live_run.py', text: 'รันแบบเห็นทีละขั้น พัก/ทำต่อได้ เก็บรูปและวิดีโอตอนพัง' },
        { name: 'Failure Cause', file: 'agent_failure_cause.py', text: 'แยกสาเหตุ: ระบบผิด / สคริปต์ผิด / Data ไม่พร้อม / รอ BA / สภาพแวดล้อม' },
        { name: 'Portable Bundle', file: 'agent_portable_bundle.py', text: 'ชุดพร้อมรันบน Windows ไม่ต้องติดตั้ง Playwright' },
      ] },
      { t: 'h', id: 'phase-1', text: 'Phase 1 — วิเคราะห์ Requirement & กลยุทธ์ Automate' },
      { t: 'p', text: 'อ่านเอกสาร SRS ของโครงการ ให้คะแนนความคุ้มค่า (ROI) ว่า Requirement ใดควรทำ Automate ก่อน' },
      { t: 'h', id: 'phase-2', text: 'Phase 2 — Coverage ของ Test Case & Business Flow' },
      { t: 'p', text: 'Agent 3 จับคู่ Requirement กับ Test Case หาข้อที่ยังไม่มี Test Case และวิเคราะห์ Business Flow' },
      { t: 'h', id: 'phase-3', text: 'Phase 3 — เลือกแหล่งที่มา & เตรียม Test Data' },
      { t: 'list', items: [
        '**จาก Test Case ของระบบ** — ใช้ Test Case จากเอกสาร (ซิงค์จาก Knowledge Base)',
        '**เล่นบนเว็บจริง (Playwright MCP)** — ให้ AI เปิดเว็บ บันทึก Selector จริง',
        '**Hybrid (แนะนำ)** — ใช้ Test Case + Selector จากหน้าเว็บจริง',
        'ตรวจ Test Data ที่ยังขาด ใส่บัญชีทดสอบ (เข้ารหัสเก็บต่อโครงการ) และอัปโหลดไฟล์ทดสอบ',
      ] },
      { t: 'h', id: 'phase-4', text: 'Phase 4 — สร้างสคริปต์ Playwright' },
      { t: 'p', text: 'สร้างไฟล์ `.spec.ts` แบบ Page Object Model แยกตามเมนู ดาวน์โหลด "ชุดพร้อมรัน" ไปรันบนเครื่อง Windows ได้' },
      { t: 'h', id: 'phase-5', text: 'Phase 5 — รัน, Self-Healing & วัดผล' },
      { t: 'steps', items: [
        { title: 'เลือกขอบเขต', text: 'รันทั้งหมด หรือ "รันเฉพาะข้อที่เลือก" จาก Phase 3' },
        { title: 'ดูแบบ Live', text: 'เห็นภาพหน้าจอทีละขั้น ปิดหน้าต่างได้ การรันทำต่อเบื้องหลังจนกว่าจะกด Stop หรือ "พักหลังข้อนี้"' },
        { title: 'อ่านผล', text: 'ผ่าน / ระบบผิด / สคริปต์ผิด / Data ไม่พร้อม (ม่วง) / รอ BA ยืนยัน พร้อมรูปและวิดีโอตอนพัง' },
        { title: 'รันข้อเดียวซ้ำ', text: 'กด "↻ รันข้อนี้อีกครั้ง" ในประวัติการรัน' },
        { title: 'ปรับ Test Case ตามระบบจริง', text: 'ข้อที่รอ BA ยืนยันจะแสดง "ระบบจริง" — กดปรับ Expected Result (AI ช่วยเสนอ) แล้วให้ BA กด "ยืนยัน & แก้เอกสาร" หรือ "ไม่ยืนยัน (คืนค่าเดิม)"' },
      ] },
      { t: 'callout', kind: 'warn', text: 'บัญชีทดสอบ login ได้ทีละที่ — ระหว่างที่ AI (ผ่าน MCP) หรือคนอื่นกำลังรัน ระบบจะแจ้งว่าไม่ว่างให้รอ' },
    ]
  },
  {
    id: 'qa-performance', group: 'quality', title: 'QA Performance', icon: '⚡', agentView: 'qa_performance',
    blocks: [
      { t: 'lead', text: 'วางแผนและสร้างสคริปต์ k6 สำหรับ Load / Stress / Spike Test พร้อมเกณฑ์ SLA' },
      { t: 'agent', view: 'qa_performance' },
      { t: 'steps', items: [
        { title: 'เลือก Endpoint', text: 'เลือกจาก API Collections หรือดักจับด้วย Sniffer' },
        { title: 'ตั้งค่า Test Configuration', text: 'จำนวน VUs, ระยะเวลา, Ramp-up และเกณฑ์ (p95, p99, Average, Max, Median)' },
        { title: 'สร้างสคริปต์ k6', text: 'ดูและคัดลอก Generated K6 Script' },
        { title: 'วิเคราะห์ผล', text: 'อัปโหลดผล k6 ให้ Agent สรุปคอขวดเทียบ SLA' },
      ] },
      { t: 'callout', kind: 'tip', text: 'เริ่มจาก Smoke Test (VUs น้อย) ก่อนค่อยขยับเป็น Load และ Stress' },
    ]
  },
  {
    id: 'qa-security', group: 'quality', title: 'QA Security', icon: '⛨', agentView: 'qa_security',
    blocks: [
      { t: 'lead', text: 'ตรวจช่องโหว่ตาม OWASP Top 10 / ASVS ทั้งเว็บ (DAST), API และ Source Code' },
      { t: 'agent', view: 'qa_security' },
      { t: 'engines', items: [
        { name: 'QA Security Agent', file: 'qa_security_agent.py', text: '3 ชั้น: Rules → Shift-Left / Auth Matrix / ZAP → Gate' },
        { name: 'ZAP Engine', file: 'zap_scanner_engine.py', text: 'Allowlist, กันยิง Production และ HITL Approval' },
        { name: 'DevSecOps Stack', file: 'devsecops_starter_stack.py', text: 'Gitleaks (Secret), Trivy (Dependency), Nuclei (Template)' },
      ] },
      { t: 'steps', items: [
        { title: 'สแกนเว็บ (DAST)', text: 'ใส่ URL และวิธี Auth (Bearer / API Key / Basic / SPA Browser)' },
        { title: 'สแกนคลัง API โครงการ', text: 'ใช้ API จาก API Collections' },
        { title: 'สแกน Source Code', text: 'อัปโหลดไฟล์ หรือสแกน GitHub Repository เลือกภาษา' },
        { title: 'อ่านรายงาน', text: 'กรองตาม Critical → Info พร้อมโค้ดแนะนำการแก้ ส่งออก Excel / HTML / SARIF' },
      ] },
      { t: 'callout', kind: 'warn', text: 'Active Scan ส่งคำขอโจมตีจริง — ต้องได้รับอนุมัติ (HITL) และใช้กับระบบทดสอบใน Allowlist เท่านั้น' },
    ]
  },
  {
    id: 'release-hub', group: 'quality', title: 'Release & Ops Hub', icon: '⛳',
    blocks: [
      { t: 'lead', text: 'รวมข้อมูลทุกเมนูเพื่อตัดสินใจ Go / No-Go ก่อนปล่อยระบบ' },
      { t: 'engines', items: [
        { name: 'Platform Intelligence', file: 'platform_intelligence.py', text: 'Go/No-Go Engine, Traceability, Change Impact และ Issue Sync' },
      ] },
      { t: 'list', items: [
        '**Release Readiness** — คะแนนความพร้อมจากผลตรวจเอกสาร ผลรัน Automation และ Security',
        '**Requirement Traceability** — Requirement → Test Case → ผลรัน',
        '**Change Impact Analysis** — ประเมินผลกระทบเมื่อ Requirement เปลี่ยน',
        '**1-Click Issue Sync** — ส่ง Defect ไป Jira / GitHub / Slack / Teams (กด Preview Payload ก่อนส่ง)',
        '**AI Observability** — ติดตามการทำงานและต้นทุนของ AI',
      ] },
    ]
  },
  {
    id: 'qa-research', group: 'quality', title: 'QA Research', icon: '⌕', agentView: 'qa_research',
    blocks: [
      { t: 'lead', text: 'ผู้ช่วยค้นคว้าจากคลังเอกสารและผลงานของทุก Agent ในโครงการ พร้อมแหล่งอ้างอิง' },
      { t: 'agent', view: 'qa_research' },
      { t: 'table', head: ['Research Lens', 'ใช้เมื่อ'], rows: [
        ['Deep QA Research', 'สังเคราะห์ข้อมูลจากเอกสารทุกแหล่งและ Cross-Agent พร้อมแหล่งอ้างอิง'],
        ['Gap & Risk Audit', 'เปรียบเทียบ Requirement, Test Case และผล QA Consult หาจุดขัดแย้ง'],
        ['Test Scenarios', 'สร้าง Positive / Negative / Boundary Test Cases จาก Business Rules'],
        ['Change Impact', 'ประเมินผลกระทบต่อหน้าจอ, API และ Test Case เมื่อมีการแก้ไข'],
        ['Quick Lookup', 'คำตอบสั้นเป็นตารางหรือรายการ พร้อมชื่อเอกสารอ้างอิง'],
      ] },
      { t: 'steps', items: [
        { title: 'เลือก Lens', text: 'เลือกโหมดให้ตรงกับงาน' },
        { title: 'เลือกเอกสาร (ถ้าต้องการ)', text: 'จำกัดขอบเขตเฉพาะเอกสารที่เลือก หรือใช้ทั้งโครงการ' },
        { title: 'ถามคำถาม', text: 'คลิกแหล่งอ้างอิงเพื่อดูข้อความต้นฉบับ' },
      ] },
    ]
  },

  // ─────────────────────────────── AI Agents ───────────────────────────────
  {
    id: 'master-agent', group: 'agents', title: 'Master Agent', icon: '✺',
    blocks: [
      { t: 'lead', text: 'สั่งงานภาษาไทยครั้งเดียว Master Agent จะวางแผนและเรียก Agent ผู้เชี่ยวชาญที่เกี่ยวข้องให้' },
      { t: 'engines', items: [
        { name: 'MasterAgent', file: 'orchestrator/master_agent.py', text: 'Function-Calling Loop เลือก Agent และเครื่องมือที่เหมาะสม' },
        { name: 'Workflow Engine', file: 'orchestrator/workflow_engine.py', text: 'รัน DAG และ Generator-vs-Critic Debate Loop' },
      ] },
      { t: 'steps', items: [
        { title: 'พิมพ์คำสั่งใน Prism Command Prompt', text: 'เช่น "ตรวจ SRS ล่าสุดแล้วสร้าง Test Case ที่ขาด"' },
        { title: 'เลือกแม่แบบ (ถ้าต้องการ)', text: 'Full 8-Spectrum Audit, Board Card + Automation, Performance & k6, Security & Research' },
        { title: 'ติดตามในห้องแล็บ 3D', text: 'เห็นว่า ดร. คนไหนกำลังทำงานและส่งต่อผลให้กัน' },
      ] },
      { t: 'callout', kind: 'info', text: 'Master Agent เปิดให้บทบาท User เท่านั้น (Admin ไม่มีสิทธิ์ใช้ตามนโยบายความปลอดภัย)' },
    ]
  },

  // ───────────────────────────── MCP Integration ─────────────────────────────
  {
    id: 'mcp-overview', group: 'mcp', title: 'MCP คืออะไร', icon: '⧉',
    blocks: [
      { t: 'lead', text: 'Model Context Protocol (MCP) ทำให้ AI ภายนอก เช่น Claude Code, Claude Desktop หรือ Cursor เรียกใช้ความสามารถของ Spectra QA ได้โดยตรง — สั่งงานด้วยภาษาธรรมชาติ แล้ว AI จะเลือกเครื่องมือเอง' },
      { t: 'flow', items: [
        { icon: '🧑‍💻', title: 'คุณ', text: 'สั่งงานในแชท' },
        { icon: '🤖', title: 'AI Client', text: 'Claude / Cursor' },
        { icon: '🔌', title: 'MCP Server', text: 'SSE พอร์ต 8000' },
        { icon: '⚙️', title: 'Spectra QA', text: 'Agents + DB' },
      ] },
      { t: 'table', head: ['ชุดเครื่องมือ', 'ไฟล์', 'จำนวน'], rows: [
        ['Core QA, Automation, Security', '`backend/mcp_server.py`', '38 tools'],
        ['Phase 5 — รันและแก้ Test จนผ่าน', '`backend/mcp_automation.py`', '13 tools (`automation_*`)'],
      ] },
      { t: 'callout', kind: 'info', text: 'ทุกคำขอผ่าน MCP ใช้สิทธิ์ของเจ้าของ API Key — เห็นเฉพาะโครงการและเมนูที่บัญชีนั้นมีสิทธิ์' },
    ]
  },
  {
    id: 'mcp-connect', group: 'mcp', title: 'การเชื่อมต่อ MCP', icon: '⚯',
    blocks: [
      { t: 'h', id: 'mcp-key', text: '1. ขอ API Key ส่วนตัว' },
      { t: 'p', text: 'ให้ Admin สร้าง Personal API Key (`sqa_…`) ให้บัญชีของคุณในเมนู **QA Member → Personal API Keys** เก็บ Key ไว้เป็นความลับ' },
      { t: 'h', id: 'mcp-server', text: '2. เปิด MCP Server' },
      { t: 'p', text: 'บน Server ที่ Deploy ด้วย Docker เปิดไว้แล้วที่พอร์ต `8000` — URL คือ `http://<server>:8000/sse` ถ้ารันเองบนเครื่อง:' },
      { t: 'code', lang: 'powershell', code: 'cd backend\npython mcp_server.py --sse' },
      { t: 'h', id: 'mcp-claude-code', text: '3a. Claude Code (เทอร์มินัล)' },
      { t: 'code', lang: 'bash', code: 'claude mcp add --transport sse spectra-qa http://<server>:8000/sse --header "Authorization: Bearer sqa_xxxxxxxx"' },
      { t: 'h', id: 'mcp-desktop', text: '3b. Claude Desktop / Cursor' },
      { t: 'p', text: 'แก้ไฟล์ตั้งค่า MCP — Claude Desktop บน Windows อยู่ที่ `%APPDATA%\\Claude\\claude_desktop_config.json` แล้วปิดเปิดโปรแกรมใหม่' },
      { t: 'code', lang: 'json', code: '{\n  "mcpServers": {\n    "spectra-qa": {\n      "command": "npx",\n      "args": ["-y", "mcp-remote", "http://<server>:8000/sse",\n               "--header", "Authorization: Bearer ${SPECTRA_API_KEY}"],\n      "env": { "SPECTRA_API_KEY": "sqa_xxxxxxxx" }\n    }\n  }\n}' },
      { t: 'h', id: 'mcp-verify', text: '4. ตรวจการเชื่อมต่อ' },
      { t: 'steps', items: [
        { title: 'ดูรายการเครื่องมือ', text: 'Claude Code: พิมพ์ `/mcp` · Claude Desktop: ไอคอนเครื่องมือในช่องแชทต้องเห็น spectra-qa' },
        { title: 'ลองคำสั่งแรก', text: 'พิมพ์ "แสดงรายชื่อโครงการใน Spectra QA" — AI จะเรียก `list_projects`' },
      ] },
      { t: 'callout', kind: 'tip', text: 'ปุ่ม "เชื่อม AI ผ่าน MCP" ใน QA Test Automation Phase 5 สร้างคำสั่งพร้อมคัดลอกโดยใส่ URL และโครงการของคุณให้แล้ว' },
    ]
  },
  {
    id: 'mcp-usage', group: 'mcp', title: 'ใช้ MCP กับแต่ละเมนู', icon: '⌬',
    blocks: [
      { t: 'lead', text: 'ตัวอย่างการสั่งงาน และเครื่องมือที่ AI จะเรียกใช้ในแต่ละเมนู คุณไม่ต้องเรียกชื่อเครื่องมือเอง — พิมพ์สิ่งที่ต้องการได้เลย' },
      { t: 'mcpTools', items: [
        { menu: 'Project & Knowledge Base', color: '#22d3ee', tools: ['list_projects', 'list_groups', 'get_project_context', 'get_qa_skills'],
          prompt: 'สรุปบริบทของโครงการ e-Manifest ให้หน่อย มีเอกสารอะไรบ้าง' },
        { menu: 'Scan OCR', color: '#a78bfa', tools: ['ocr_document'],
          prompt: 'อ่านไฟล์ SRS.pdf นี้เป็น Markdown' },
        { menu: 'QA Consult', color: '#f59e0b', tools: ['prepare_qa_consult', 'qa_consult', 'get_qa_consult_result', 'submit_qa_consult_report', 'submit_exit_criteria_result', 'list_qa_transactions', 'get_qa_transaction'],
          prompt: 'ตรวจเอกสาร Test Case ล่าสุดเทียบ Knowledge Base และประเมิน Exit Criteria' },
        { menu: 'QA Document Creation', color: '#f43f5e', tools: ['evaluate_spectra_qa', 'send_email_report'],
          prompt: 'ร่าง SRS ระบบ Login แล้วตรวจกับ Exit Criteria จนผ่าน ส่งอีเมลผลให้ทีม' },
        { menu: 'QA Test Automation (Phase 1–4)', color: '#10b981', tools: ['analyze_automation_strategy', 'get_project_test_cases', 'playwright_mcp_play_website', 'generate_playwright_automation_script', 'run_and_evaluate_playwright_script'],
          prompt: 'วิเคราะห์ว่า Requirement ไหนควรทำ Automate แล้วสร้างสคริปต์ให้เมนู Ship Agent Operator' },
        { menu: 'QA Test Automation (Phase 5)', color: '#10b981', tools: ['automation_guide', 'automation_list_scripts', 'automation_test_data_status', 'automation_find_test_data', 'automation_apply_test_data', 'automation_run_tests', 'automation_run_status', 'automation_failure_detail', 'automation_read_script', 'automation_edit_script', 'automation_stop_run', 'automation_run_history', 'automation_fix_until_pass'],
          prompt: 'อ่าน automation_guide ก่อน แล้วหา Test Data ที่ขาด รันทีละไฟล์ แก้สคริปต์ตามสาเหตุจนผ่าน ห้ามลด expect ข้อที่เป็น Bug หรือรอ BA ให้สรุปมา' },
        { menu: 'QA Security', color: '#6366f1', tools: ['security_stack_status', 'zap_passive_baseline_scan', 'zap_check_security_headers', 'zap_request_active_scan_approval', 'zap_start_active_scan', 'gitleaks_scan_secrets', 'trivy_scan_dependencies_or_image', 'nuclei_scan_target', 'run_auth_matrix_test', 'audit_spec_for_security', 'security_stack_unified_report', 'generate_security_report'],
          prompt: 'สแกน Security Header และ Passive Scan ของเว็บทดสอบ แล้วสรุปรายงานรวม' },
      ] },
      { t: 'callout', kind: 'warn', text: 'ผ่าน MCP ข้อที่เป็นข้อบกพร่องของระบบ หรือรอ BA ยืนยัน AI จะรายงานเท่านั้น ไม่แก้สคริปต์ให้ผ่าน และ Active Scan ต้องได้รับอนุมัติก่อนเสมอ' },
    ]
  },
];
