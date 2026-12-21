// Content of the "Spectra QA Doc" page (SpectraDocs.svelte).
// Each section: { id, group, title, icon, summary?, tags?, agentView?, blocks: [...] }.
// Block types: lead, p, h (sub-heading, listed in "On this page"), list, steps, ui, callout, code, table,
// cards, flow, engines, agent (card from qaAgentsCatalog by view), agentGrid, arch (animated diagram),
// mcpTools. Inline text supports **bold** and `code`.

import { PLATFORM_SECTIONS, API_SECTIONS } from './menusPlatform.js';
import { DISCOVERY_SECTIONS, QUALITY_SECTIONS } from './menusQuality.js';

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
    id: 'overview', group: 'start', title: 'Overview', icon: 'sparkles',
    summary: 'ภาพรวมแพลตฟอร์ม Spectra QA วงจรการทำงานหลัก และบทบาทผู้ใช้งาน',
    tags: ['overview', 'intro', 'roles', 'rbac', 'admin', 'user', 'ภาพรวม', 'เริ่มต้น'],
    blocks: [
      { t: 'lead', text: 'Spectra QA คือแพลตฟอร์ม QA อัจฉริยะครบวงจร ที่รวม **8 AI Agent ผู้เชี่ยวชาญ**, **Master Agent** และ **AI Workflow Builder** ไว้ในที่เดียว ตั้งแต่อ่านเอกสารต้นทาง (OCR) ตรวจคุณภาพเอกสาร สร้าง Test Case ดักจับ API ผ่าน Chrome Extension ไปจนถึงรัน Automated Test บนระบบจริงและตัดสินใจ Go/No-Go ก่อนขึ้น Production' },
      { t: 'h', id: 'what-you-learn', text: 'คุณจะได้เรียนรู้' },
      { t: 'list', items: [
        'ภาพรวมและสถาปัตยกรรมของระบบ (Web Workspace, Chrome Extension และ MCP Server)',
        'วิธีใช้งานแต่ละเมนูทีละขั้นตอน และ Agent ที่ทำงานอยู่เบื้องหลัง',
        'การสั่งงานหลาย Agent ร่วมกันด้วย Master Agent และ AI Workflow Builder',
        'การเชื่อมต่อ AI ภายนอก (Claude Code / Claude Desktop / Cursor) ผ่าน MCP'
      ] },
      { t: 'h', id: 'core-loop', text: 'วงจรการทำงานหลัก' },
      { t: 'flow', items: [
        { icon: 'inbox', tone: 'cyan', title: 'นำเข้า', text: 'OCR + Knowledge Base' },
        { icon: 'sliders', tone: 'indigo', title: 'กำหนดมาตรฐาน', text: 'AI Skills + Exit Criteria' },
        { icon: 'file-check', tone: 'amber', title: 'สร้าง-ตรวจเอกสาร', text: 'Doc Creation ↔ QA Consult' },
        { icon: 'bot', tone: 'emerald', title: 'ทดสอบ', text: 'Automation / Performance / Security' },
        { icon: 'check-circle', tone: 'violet', title: 'ตัดสินใจ', text: 'Release & Ops Hub' }
      ] },
      { t: 'h', id: 'roles', text: 'บทบาทผู้ใช้งาน' },
      { t: 'table', head: ['บทบาท', 'เห็นเมนู', 'หมายเหตุ'], rows: [
        ['Admin', 'Document & OCR, Platform & Knowledge, API & Telemetry และเมนู QA ตามสิทธิ์ (รวม Release & Ops Hub)', 'จัดการผู้ใช้ สิทธิ์ โครงการ Knowledge Base และ API Key — ไม่มีสิทธิ์ใช้ **Master Agent** ตามนโยบายความปลอดภัย'],
        ['User', 'Discovery & Docs, Quality & Testing และ AI Agents (Master Agent, AI Workflow Builder) ตามที่ Admin เปิดให้', 'ทำงานได้เฉพาะโครงการที่ได้รับมอบหมาย — เข้า **Release & Ops Hub** ได้เมื่อมีสิทธิ์อย่างน้อย 1 เมนู'],
      ] },
      { t: 'callout', kind: 'tip', text: 'เริ่มต้นเสมอด้วยการเลือก **โครงการ** แล้วอัปโหลด SRS ของโครงการเข้า **Knowledge Base** — ทุก Agent จะอ้างอิงเอกสารชุดนี้' }
    ]
  },
  {
    id: 'architecture', group: 'start', title: 'สถาปัตยกรรมระบบ', icon: 'layers',
    summary: 'โครงสร้าง 4 ชั้น Tech Stack, Docker Compose และ Guardrails ความปลอดภัย',
    tags: ['architecture', 'docker', 'stack', 'pgvector', 'gemini', 'playwright', 'zap', 'guardrails', 'สถาปัตยกรรม'],
    blocks: [
      { t: 'lead', text: 'ระบบแบ่งเป็น 4 ชั้น: หน้าเว็บ (Svelte) → API (Flask) → AI Agents & Engines → ฐานข้อมูลและเครื่องมือทดสอบ โดยมี MCP Server และ Chrome Extension เป็นช่องทางเชื่อมต่อภายนอก' },
      { t: 'arch' },
      { t: 'h', id: 'stack', text: 'Tech Stack' },
      { t: 'table', head: ['ชั้น', 'เทคโนโลยี', 'หน้าที่'], rows: [
        ['Frontend', 'Svelte 5 + Vite 8, Mermaid, Three.js, xyflow', 'หน้าจอทุกเมนู แผนภาพ, AI Workflow Builder และห้องแล็บ 3D'],
        ['Web / Proxy', 'nginx', 'เสิร์ฟหน้าเว็บ และส่งต่อ `/api` ไปยัง Backend'],
        ['Backend API', 'Flask 3 + Gunicorn (1 worker × 16 threads)', '13 Blueprints แยกตามโดเมน, JWT + RBAC ระดับเมนูและโครงการ'],
        ['AI', 'Google Gemini (`gemini-3.1-flash-lite`) ผ่าน `gemini_utils.py`', 'สลับ API Key อัตโนมัติ, บันทึก Token และคุมค่าใช้จ่าย'],
        ['RAG', 'pgvector + `paraphrase-multilingual-MiniLM-L12-v2` (384 มิติ)', 'ค้นหาเชิงความหมายภาษาไทย-อังกฤษ (Hybrid Search)'],
        ['Database', 'PostgreSQL 16: `qa_agent_db` (8123), `spectra_auth_db` (8124)', 'ข้อมูล QA / เอกสาร / ผลรัน และข้อมูลผู้ใช้ / สิทธิ์ แยกกัน'],
        ['Test Runner', 'Playwright (`@playwright/test` TypeScript) + Chromium', 'รันสคริปต์ Automation แบบ Live พร้อมภาพหน้าจอและวิดีโอ'],
        ['Security', 'OWASP ZAP, Gitleaks, Trivy, Nuclei', 'DAST, ตรวจ Secret, ช่องโหว่ Dependency และ Template Scan'],
        ['Extension', 'Chrome Extension (Manifest V3 — Network & API Sniffer)', 'ดักจับ API จากเว็บจริงแล้วซิงค์เข้า API Collections / Performance'],
        ['MCP', 'FastMCP (stdio + SSE พอร์ต 8000)', 'เปิด 50 เครื่องมือของระบบให้ Claude / Cursor เรียกใช้'],
      ] },
      { t: 'h', id: 'deploy', text: 'การ Deploy (Docker Compose)' },
      { t: 'cards', items: [
        { icon: 'globe', tone: 'cyan', title: 'frontend', text: 'nginx + ไฟล์ Svelte ที่ build แล้ว' },
        { icon: 'server', tone: 'indigo', title: 'backend', text: 'Flask + Playwright + เครื่องมือ Security' },
        { icon: 'plug', tone: 'violet', title: 'mcp_server', text: 'MCP แบบ SSE พอร์ต 8000' },
        { icon: 'database', tone: 'emerald', title: 'qa_agent_db', text: 'pgvector — ข้อมูล QA และเวกเตอร์' },
        { icon: 'lock', tone: 'amber', title: 'spectra_auth_db', text: 'ผู้ใช้ สิทธิ์ และ Token' },
        { icon: 'shield', tone: 'rose', title: 'owasp_zap', text: 'ZAP ภายใน Docker เท่านั้น' },
      ] },
      { t: 'h', id: 'guardrails', text: 'Guardrails ด้านความปลอดภัย' },
      { t: 'list', items: [
        '**RBAC** — ทุก API ตรวจสิทธิ์เมนู (`menu_required`) และสิทธิ์โครงการ (`project_access_required`)',
        '**SSRF Guard** — Playwright และ MCP ไม่ยอมเปิด URL ภายในเครือข่ายที่ไม่ได้อนุญาต (และจำกัดขนาดไฟล์อัปโหลด OCR ไม่เกิน 50MB)',
        '**RCE Denylist** — สคริปต์ทดสอบที่มีคำสั่งอันตรายจะถูกปฏิเสธก่อนรัน',
        '**Delete Guard** — สคริปต์ Playwright ลบได้เฉพาะข้อมูลที่ชุดทดสอบสร้างเอง',
        '**HITL Approval** — Active Scan ของ ZAP ต้องมีคนอนุมัติก่อนทุกครั้ง',
      ] },
    ]
  },
  {
    id: 'agents-map', group: 'start', title: 'รู้จัก 8 AI Agents', icon: 'users',
    summary: 'แนะนำ ดร. ผู้เชี่ยวชาญทั้ง 8 สถานี พร้อมความเชี่ยวชาญเฉพาะด้าน',
    tags: ['agents', 'doctors', 'spectrum', 'persona', 'ดร', 'ผู้เชี่ยวชาญ'],
    blocks: [
      { t: 'lead', text: 'แต่ละเมนู QA มี "ดร." ประจำสถานี — Agent ผู้เชี่ยวชาญที่มีบุคลิก เสียงพูด และความเชี่ยวชาญเฉพาะด้าน คลิกการ์ดเพื่อไปที่คู่มือของเมนูนั้น' },
      { t: 'agentGrid' },
      { t: 'callout', kind: 'info', text: 'นอกจาก 8 ดร. ยังมี **Engine เบื้องหลัง** เช่น Agent 1 (สกัด Requirement), Agent 3 (Coverage), Agent 6 (สร้างเอกสาร), Agent 7 (Flow/Diagram) รวมถึง **Master Agent** และ **AI Workflow Builder** สำหรับสั่งงานหลาย Agent ต่อกัน' },
    ]
  },
  {
    id: 'quickstart', group: 'start', title: 'เริ่มต้นใช้งานใน 5 นาที', icon: 'zap',
    summary: '5 ขั้นตอนเริ่มต้นตั้งแต่เลือกโครงการ อัปโหลด SRS จนถึงรัน Automated Test',
    tags: ['quickstart', 'getting started', 'onboarding', 'srs', 'เริ่มต้นใช้งาน'],
    blocks: [
      { t: 'lead', text: 'ทำตาม 5 ขั้นตอนสั้นๆ ด้านล่างเพื่อเตรียมคลังความรู้ ตรวจเอกสาร และรัน Automated Test ชุดแรกของโครงการ' },
      { t: 'steps', items: [
        { title: 'เข้าสู่ระบบและเลือกโครงการ', text: 'เลือกโครงการที่รับผิดชอบจากตัวเลือกโครงการ ข้อมูลทุกเมนูจะแยกตามโครงการ' },
        { title: 'อัปโหลด SRS เข้า Knowledge Base', text: 'ตั้งหมวดเป็น SRS และติ๊ก Golden Data ระบบจะตัด Chunk, สร้างเวกเตอร์ และให้ Agent 1 สกัด Requirement (FR/NFR) อัตโนมัติ' },
        { title: 'อัปโหลด Test Case (ถ้ามี)', text: 'ตั้งหมวดเป็น TestCase เพื่อให้ QA Test Automation และ Agent 3 นำไปคำนวณ Coverage' },
        { title: 'ตรวจเอกสารด้วย QA Consult', text: 'ส่งเอกสารเข้า Scan Group เพื่อหา Findings และประเมิน Exit Criteria Gate' },
        { title: 'ทดสอบระบบจริง', text: 'ใช้ QA Test Automation 5 Phase เพื่อสร้างและรันสคริปต์ Playwright แล้วดูผลใน Release & Ops Hub' },
      ] },
    ]
  },

  ...PLATFORM_SECTIONS,
  ...API_SECTIONS,
  ...DISCOVERY_SECTIONS,
  ...QUALITY_SECTIONS,

  // ─────────────────────────────── AI Agents ───────────────────────────────
  {
    id: 'master-agent', group: 'agents', title: 'Master Agent', icon: 'cpu',
    summary: 'สั่งงานภาษาไทยครั้งเดียวในห้องแล็บ 3D เพื่อประสานงาน ดร. ทั้ง 8 คนอัตโนมัติ',
    tags: ['master agent', 'orchestration', '3d lab', 'prism', 'multi-agent', 'ห้องแล็บ'],
    blocks: [
      { t: 'lead', text: 'ศูนย์บัญชาการ AI หลาย Agent ในห้องแล็บ 3D "SPECTRA QA — ORCHESTRATION" — พิมพ์คำสั่งภาษาไทยหรืออังกฤษครั้งเดียวใน Prism Command Prompt แล้ว Master Agent จะวางแผนหักเหลำแสงเรียก ดร. ผู้เชี่ยวชาญที่เกี่ยวข้องมาทำงานร่วมกันอัตโนมัติ' },
      { t: 'media', src: '/docs/screenshots/master-agent.png', alt: 'หน้าจอ Master Agent ห้องแล็บ 3D พร้อม ดร. ทั้ง 8 คน และแผง Prism Command Prompt', caption: 'หน้าจอ Master Agent (OrchestrationLab3D + MasterAgentUI) — เลือกประเภท Input ลำแสง ควบคุมห้องแล็บ 3D และสั่งงานผ่าน Prism Command Prompt ด้านขวา', badge: 'หน้าจอจริง • Master Agent' },

      { t: 'h', id: 'ma-entry', text: 'ทางเข้าเมนู & เงื่อนไขก่อนเริ่ม' },
      { t: 'list', items: [
        '**ทางเข้าเมนู:** `Sidebar ซ้าย → กลุ่ม AI Agents → Master Agent`',
        '**สิทธิ์ผู้ใช้งาน (Role):** เปิดให้เฉพาะบทบาท `User` ที่มีสิทธิ์เมนู `master_agent` เท่านั้น (**Admin ไม่มีสิทธิ์เข้าถึง** ตามนโยบายความปลอดภัยใน `authStore.js`)',
        '**เงื่อนไขก่อนเริ่ม:** แนะนำให้เลือกโครงการและมีเอกสาร SRS / Knowledge Base ของโครงการไว้แล้ว เพื่อให้ ดร. แต่ละคนดึงบริบทจริงของโครงการมาวิเคราะห์ได้แม่นยำ'
      ] },
      { t: 'engines', items: [
        { name: 'MasterAgent', file: 'orchestrator/master_agent.py', text: 'Function-Calling Loop เลือก Agent และเครื่องมือที่เหมาะสม' },
        { name: 'Workflow Engine', file: 'orchestrator/workflow_engine.py', text: 'รันงานเป็นลำดับ (DAG) และ Generator-vs-Critic Debate Loop' },
      ] },

      { t: 'h', id: 'ma-steps', text: 'ขั้นตอนการใช้งาน — ตั้งแต่เลือก Input จนถึงได้คำตอบและส่งต่อ' },
      { t: 'steps', items: [
        { title: 'เลือกประเภท Input ลำแสงสีขาว (Input Conduit)', text: 'เลือกประเภทงานด้านบนระหว่าง **Requirement** (เอกสารข้อกำหนด / SRS), **Code Commit** (ชุดแก้ไขโค้ด / PR) หรือ **User Story** (Acceptance Criteria / Sprint Task)' },
        { title: 'เลือกแม่แบบคำสั่งหรือล็อก ดร. เอง (ทางเลือก)', text: 'คลิก Preset ด่วน (`Full 8-Spectrum Audit`, `Security & Research`, `Performance & k6`, `Board Card + Automation`) หรือกด **ล็อกเอง (n)** เพื่อบังคับให้เฉพาะ ดร. ที่เลือกทำงานแทนการให้ Master Agent เลือกอัตโนมัติ' },
        { title: 'สำรวจสถานีในห้องแล็บ 3D (ทางเลือก)', text: 'คลิกที่สถานีของ ดร. คนใดก็ได้ในฉาก 3D เพื่อเปิดแผงควบคุมและคุยกับ ดร. รายบุคคล หรือกดปุ่มซูมไปหาหุ่นยนต์ **Spectra Bot**, **รีเซ็ตมุมมองรวม**, **ขยายเต็มจอ** และเปิด/ปิดเสียงพูด' },
        { title: 'พิมพ์คำสั่งและยิงลำแสงคำสั่ง', text: 'พิมพ์สิ่งที่ต้องการในกล่อง **Prism Command Prompt** (เช่น "ตรวจ SRS ล่าสุดแล้วสร้าง Test Case ที่ขาด") แล้วกด **ยิงลำแสงคำสั่ง** (หรือกด `Enter`) — ดูลำแสงและสถานะของ ดร. ที่รับงานในห้องแล็บแบบสด (กด **⏹ ยกเลิก** ได้หากต้องการหยุด)' },
        { title: 'นำผลลัพธ์ไปใช้งานต่อ', text: 'กด **คัดลอกข้อความ** บนคำตอบเพื่อนำไปวางในเอกสาร/รายงาน หรือเปิดไปยังเมนูของ ดร. ที่เกี่ยวข้องเพื่อรันงานเชิงลึกต่อ (กด **ล้างแชท** เมื่อต้องการเริ่มงานใหม่)' },
      ] },

      { t: 'h', id: 'ma-fields', text: 'คู่มืออธิบาย Field, ตัวเลือก และปุ่มสำคัญ' },
      { t: 'table', head: ['Field / ปุ่ม / ตัวเลือก', 'ประเภท / ค่าที่รับ', 'หน้าที่และผลลัพธ์'], rows: [
        ['`Requirement / Code Commit / User Story`', 'Input Conduit Selector', 'กำหนดบริบทของข้อมูลนำเข้าก่อนยิงลำแสงเข้าสู่ Prism Core'],
        ['`Preset แม่แบบคำสั่ง (4 ชุด)`', 'Quick Prompt Buttons', 'เติมชุดคำสั่งสำเร็จรูป (`Full 8-Spectrum Audit`, `Security & Research`, `Performance & k6`, `Board Card + Automation`)'],
        ['`ยิงลำแสง 8 สเปกตรัม`', 'ปุ่ม Simulation', 'ยิงลำแสงสาธิตเข้าสู่ Prism Core เพื่อแนะนำทีม ดร. ทั้ง 8 สถานี'],
        ['`ล็อกเอง (n)`', 'Agent Lock Selector', 'เลือกบังคับเฉพาะ ดร. ที่ต้องการให้ทำงาน (ไม่ล็อก = Master Agent เลือกอัตโนมัติ)'],
        ['`ควบคุมห้องแล็บ 3D (เสียง / Spectra Bot / รีเซ็ต / เต็มจอ)`', '3D Stage Controls', 'เปิด-ปิดเสียงพูด ดร., ซูมคุยกับ Spectra Bot, รีเซ็ตกล้อง หรือขยายเต็มจอ (`Esc` ออก)'],
        ['`Prism Command Prompt`', 'Textarea (`Enter` ส่ง)', 'ช่องพิมพ์คำสั่งภาษาไทยหรืออังกฤษถึง Master Agent'],
        ['`ยิงลำแสงคำสั่ง / ⏹ ยกเลิก`', 'ปุ่ม Submit / Danger', 'ส่งคำสั่งให้ Master Agent ประมวลผล หรือหยุดงานที่กำลังรันอยู่'],
        ['`คัดลอกข้อความ / ล้างแชท`', 'Chat Action Buttons', 'คัดลอกคำตอบลง Clipboard หรือล้างประวัติบทสนทนาเพื่อเริ่มรอบใหม่'],
      ] },

      { t: 'callout', kind: 'info', text: 'หากต้องการกำหนดลำดับการทำงานแบบตายตัว (เช่น ให้ Agent สร้างเอกสารแล้ววนให้ Critic ตรวจแก้ซ้ำหลายรอบ) แนะนำให้ใช้เมนู **AI Workflow Builder** คู่กัน — และย้ำว่า **Master Agent เปิดให้เฉพาะบทบาท User เท่านั้น**' },
    ]
  },
  {
    id: 'workflow-builder', group: 'agents', title: 'AI Workflow Builder', icon: 'workflow',
    summary: 'ออกแบบและรัน Pipeline แบบลากวาง (DAG) เชื่อมหลาย AI Agent และ Debate Loop',
    tags: ['workflow', 'pipeline', 'dag', 'xyflow', 'debate loop', 'generator', 'critic', 'node'],
    blocks: [
      { t: 'lead', text: 'ออกแบบและบันทึก Pipeline การทำงานของ AI แบบลากวาง (Node-based DAG ด้วย xyflow) แยกตามโครงการ — เชื่อมต่อ `Input`, `AI Agent` เดี่ยว, `Iterative Debate Loop` (Generator VS Critic) และ `Output` พร้อมหน้าต่างสนทนา AI Agent แบบสด' },
      { t: 'media', src: '/docs/screenshots/workflow-builder.png', alt: 'หน้าจอ AI Workflow Builder แสดง Canvas แบบลากวางและ Node Palette', caption: 'หน้าจอ AI Workflow Builder — แถบ Node Palette ด้านซ้าย ผัง DAG บน Canvas (`Input → Iterative Debate Loop → Output`) และปุ่มบันทึก/รัน Pipeline', badge: 'หน้าจอจริง • AI Workflow Builder' },

      { t: 'h', id: 'wf-entry', text: 'ทางเข้าเมนู & เงื่อนไขก่อนเริ่ม' },
      { t: 'list', items: [
        '**ทางเข้าเมนู:** `Sidebar ซ้าย → กลุ่ม AI Agents → AI Workflow Builder`',
        '**สิทธิ์ผู้ใช้งาน (Role):** บทบาท `User` หรือ `Admin` ที่เปิดสิทธิ์เมนู `workflow_builder`',
        '**เงื่อนไขก่อนเริ่ม:** ต้องเลือก **โครงการ (Project)** เป็นขั้นตอนแรก (ทุก Pipeline ที่บันทึกจะผูกกับโครงการนั้น) และหากต้องการให้ Agent ใช้ **AI Skill** หรือ **Knowledge Base** ควรเตรียมไว้ในโครงการก่อน'
      ] },
      { t: 'engines', items: [
        { name: 'Workflow Engine', file: 'orchestrator/workflow_engine.py', text: 'ประมวลผลกราฟ DAG ตามลำดับโหนดและวน Debate Loop จนผ่านเกณฑ์' },
        { name: 'QA Agents Runtime', file: 'orchestrator/agents.py', text: 'รัน QA Doc Creator, QA Consult, QA Security Scanner และ QA Researcher' },
      ] },

      { t: 'h', id: 'wf-steps', text: 'ขั้นตอนการใช้งาน — ตั้งแต่เลือกโครงการ ออกแบบผัง จนถึงรัน Pipeline' },
      { t: 'steps', items: [
        { title: 'ขั้นตอนที่ 1: เลือกโครงการและ Pipeline', text: 'เลือกโครงการจากหน้า **Project Selection** จากนั้นในหน้า **เลือก Pipeline (Pipeline Selection)** คลิกเปิด Pipeline เดิม หรือกดการ์ด **+ สร้าง Pipeline ใหม่** (ระบบจะสร้างผังตั้งต้น `Input → Debate Loop → Output` ให้อัตโนมัติ)' },
        { title: 'ขั้นตอนที่ 2: วางและเชื่อม Node บน Canvas', text: 'ลากหรือคลิก Node จากแถบซ้าย (`Input`, `AI Agent`, `Debate Loop`, `Output`) ลงบน Canvas จากนั้นลากเส้นเชื่อมจากจุดขวา (Source) ไปจุดซ้าย (Target) ของ Node ถัดไป ใช้ Controls / MiniMap ซูมและจัดมุมมองได้' },
        { title: 'ขั้นตอนที่ 3: ตั้งค่าภายในแต่ละ Node', text: 'พิมพ์คำสั่งตั้งต้นใน Node **Input** จากนั้นกดไอคอน ⚙️ ใน **AI Agent** หรือ **Debate Loop** เพื่อเลือก Agent, ประเภทเอกสาร (`Document Type`), **ทักษะ AI (AI Skill)**, อีเมลผู้รับผล, คำสั่งเพิ่มเติม และจำนวนรอบสูงสุด (`Max Loops` 1–10 รอบ)' },
        { title: 'ขั้นตอนที่ 4: ตั้งชื่อและบันทึก Workflow', text: 'กรอก **ชื่อ Workflow** และ **รายละเอียด (ไม่บังคับ)** ที่แถบซ้ายล่าง แล้วกด **💾 บันทึก** (หากกดออกโดยยังไม่บันทึกระบบจะแสดงหน้าต่างยืนยันก่อนออก)' },
        { title: 'ขั้นตอนที่ 5: รัน Pipeline และคัดลอกผลลัพธ์', text: 'กด **🚀 รัน Pipeline** — หน้าต่าง **AI Agent Conversation** จะเปิดขึ้นแสดงข้อความโต้ตอบของแต่ละ Agent แบบสด (แสดงป้าย `● LIVE`) เมื่อรันเสร็จกด **📋 Copy** ที่แถบ "ผลลัพธ์พร้อมแล้ว" เพื่อคัดลอก Final Output' },
      ] },

      { t: 'h', id: 'wf-fields', text: 'คู่มืออธิบาย Node, Field และปุ่มสำคัญ' },
      { t: 'table', head: ['Field / ปุ่ม / ตัวเลือก', 'ประเภท / ค่าที่รับ', 'หน้าที่และผลลัพธ์'], rows: [
        ['`เปลี่ยนโครงการ / กลับไปเลือก Pipeline`', 'Top Navigation Buttons', 'ย้อนกลับไปเลือกโครงการหรือรายการ Pipeline (มี Confirm Modal เตือนเมื่อยังไม่บันทึก)'],
        ['`+ สร้าง Pipeline ใหม่ / ลบ Pipeline (✕)`', 'Pipeline Selection Cards', 'สร้าง Workflow ใหม่จากแม่แบบ Debate Loop หรือลบ Pipeline เดิมของโครงการ'],
        ['`Node: Input`', 'Start Node (Textarea)', 'จุดเริ่มต้นของ Pipeline — ใส่คำสั่งตั้งต้นหรือบริบทที่จะส่งเข้า Node ถัดไป'],
        ['`Node: AI Agent`', 'Single Agent Node + ⚙️ Config', 'เลือก Agent (`QA Doc Creator`, `QA Consult`, `QA Security Scanner`, `QA Researcher`), Doc Type, AI Skill, อีเมล และ Instructions'],
        ['`Node: Debate Loop`', 'Generator VS Critic + `Max Loops (1–10)`', 'จับคู่ Generator (`QA Doc Creator`/`QA Consult`) VS Critic (`QA Consult`/`QA Security Scanner`) ตั้งค่าแยกฝั่งและวนตรวจแก้จนสมบูรณ์'],
        ['`Node: Output`', 'End Node (Label)', 'จุดรับผลลัพธ์สุดท้าย (Final Output) ของ Pipeline'],
        ['`ชื่อ Workflow / รายละเอียด (ไม่บังคับ)`', 'Text Inputs (แถบซ้ายล่าง)', 'กำหนดชื่อและคำอธิบายของ Pipeline ที่แสดงในการ์ดหน้า Pipeline Selection'],
        ['`💾 บันทึก / 🚀 รัน Pipeline`', 'Primary Action Buttons', 'บันทึกผัง Node/เส้นเชื่อมลงฐานข้อมูล หรือส่งกราฟให้ `Workflow Engine` ประมวลผล'],
        ['`💬 ปุ่มเปิด/ปิดแชท & 📋 Copy`', 'Conversation Drawer Controls', 'เปิดดูบันทึกบทสนทนา AI Agent Conversation (พร้อมตัวนับข้อความ) และคัดลอกผลลัพธ์สุดท้าย'],
      ] },

      { t: 'callout', kind: 'tip', text: 'รูปแบบยอดนิยมคือ **Input → Debate Loop (`QA Doc Creator` VS `QA Consult`, `Max Loops = 2–3`) → Output** เพื่อให้ AI ร่างเอกสารและตรวจแก้เองตาม Knowledge Base กับ Exit Criteria จนผ่านก่อนส่งต่อให้ทีม QA ตรวจรับ' },
    ]
  },

  // ───────────────────────────── MCP Integration ─────────────────────────────
  {
    id: 'mcp-overview', group: 'mcp', title: 'MCP คืออะไร', icon: 'plug',
    summary: 'ทำความรู้จัก Model Context Protocol และชุดเครื่องมือ 50 tools ของ Spectra QA',
    tags: ['mcp', 'fastmcp', 'sse', 'claude', 'cursor', 'tools', 'automation'],
    blocks: [
      { t: 'lead', text: 'Model Context Protocol (MCP) ทำให้ AI ภายนอก เช่น Claude Code, Claude Desktop หรือ Cursor เรียกใช้ความสามารถของ Spectra QA ได้โดยตรง — สั่งงานด้วยภาษาธรรมชาติ แล้ว AI จะเลือกเครื่องมือเอง' },
      { t: 'h', id: 'mcp-flow', text: 'ภาพรวมการเชื่อมต่อ' },
      { t: 'flow', items: [
        { icon: 'user', tone: 'cyan', title: 'คุณ', text: 'สั่งงานในแชท' },
        { icon: 'bot', tone: 'violet', title: 'AI Client', text: 'Claude / Cursor' },
        { icon: 'plug', tone: 'indigo', title: 'MCP Server', text: 'SSE พอร์ต 8000' },
        { icon: 'cpu', tone: 'emerald', title: 'Spectra QA', text: 'Agents + DB' },
      ] },
      { t: 'h', id: 'mcp-toolsets', text: 'ชุดเครื่องมือ MCP' },
      { t: 'table', head: ['ชุดเครื่องมือ', 'ไฟล์', 'จำนวน'], rows: [
        ['Core QA, Automation (Phase 1–4), Security', '`backend/mcp_server.py`', '38 tools'],
        ['Phase 5 — รันและแก้ Test จนผ่าน', '`backend/mcp_automation.py`', '12 tools (`automation_*`) + 1 prompt (`automation_fix_until_pass`)'],
      ] },
      { t: 'callout', kind: 'info', text: 'ทุกคำขอผ่าน MCP ใช้สิทธิ์ของเจ้าของ API Key — เห็นเฉพาะโครงการและเมนูที่บัญชีนั้นมีสิทธิ์' },
    ]
  },
  {
    id: 'mcp-connect', group: 'mcp', title: 'การเชื่อมต่อ MCP', icon: 'link',
    summary: 'วิธีสร้าง API Key, เปิด MCP Server และตั้งค่าบน Claude Code / Claude Desktop / Cursor',
    tags: ['mcp', 'setup', 'api key', 'claude code', 'claude desktop', 'cursor', 'sse', 'config'],
    blocks: [
      { t: 'lead', text: 'เชื่อมต่อ AI Client ภายนอกเข้ากับ Spectra QA ใน 4 ขั้นตอน โดยใช้ Personal API Key ของบัญชีคุณเอง' },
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
      { t: 'callout', kind: 'tip', text: 'ปุ่ม "ให้ AI รันจนผ่าน (MCP)" ใน QA Test Automation Phase 5 สร้างคำสั่งพร้อมคัดลอกโดยใส่ URL และโครงการของคุณให้แล้ว' },
    ]
  },
  {
    id: 'mcp-usage', group: 'mcp', title: 'ใช้ MCP กับแต่ละเมนู', icon: 'terminal',
    summary: 'รายการเครื่องมือ MCP ทั้ง 50 tools และตัวอย่าง Prompt สำหรับแต่ละเมนู',
    tags: ['mcp', 'prompts', 'tools', 'phase 5', 'security', 'consult', 'ocr', 'automation'],
    blocks: [
      { t: 'lead', text: 'ตัวอย่างการสั่งงาน และเครื่องมือทั้งหมด 50 tools (+ 1 prompt) ที่ AI จะเรียกใช้ในแต่ละเมนู คุณไม่ต้องเรียกชื่อเครื่องมือเอง — พิมพ์สิ่งที่ต้องการได้เลย' },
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
        { menu: 'QA Test Automation (Phase 5)', color: '#10b981', tools: ['automation_guide', 'automation_list_scripts', 'automation_test_data_status', 'automation_find_test_data', 'automation_apply_test_data', 'automation_run_tests', 'automation_run_status', 'automation_failure_detail', 'automation_read_script', 'automation_edit_script', 'automation_stop_run', 'automation_run_history'],
          prompt: 'อ่าน automation_guide ก่อน แล้วหา Test Data ที่ขาด รันทีละไฟล์ แก้สคริปต์ตามสาเหตุจนผ่าน ห้ามลด expect ข้อที่เป็น Bug หรือรอ BA ให้สรุปมา' },
        { menu: 'QA Security', color: '#6366f1', tools: ['security_stack_status', 'get_qa_security_rules', 'zap_check_status', 'zap_check_security_headers', 'zap_get_sitemap', 'zap_passive_baseline_scan', 'zap_request_active_scan_approval', 'zap_start_active_scan', 'zap_start_scan', 'zap_get_scan_status', 'zap_get_scan_alerts', 'inspect_zap_traffic', 'gitleaks_scan_secrets', 'trivy_scan_dependencies_or_image', 'nuclei_scan_target', 'run_auth_matrix_test', 'audit_spec_for_security', 'security_stack_unified_report', 'generate_security_report'],
          prompt: 'สแกน Security Header และ Passive Scan ของเว็บทดสอบ แล้วสรุปรายงานรวม' },
      ] },
      { t: 'h', id: 'mcp-phase5', text: 'เครื่องมือ Phase 5 ทีละตัว — ให้ AI รันและแก้ Test จนผ่าน' },
      { t: 'steps', items: [
        { title: 'อ่านกติกา (หรือใช้ Prompt สำเร็จรูป)', text: '`automation_guide` — วิธีใช้และกฎ (ห้ามลด Assertion, รายงาน Bug แทนการซ่อน) หรือเรียก MCP Prompt `automation_fix_until_pass` เพื่อให้ AI เดินตามขั้นตอนทั้งหมดอัตโนมัติ' },
        { title: 'ดูสคริปต์', text: '`automation_list_scripts` — ไฟล์ spec ของโครงการ, เมนู, จำนวน test และ Test Case ID' },
        { title: 'ตรวจ Test Data', text: '`automation_test_data_status` — แต่ละ Test Case พร้อม / ต้องหาข้อมูล / Blocked / ไม่พร้อม และค่าที่ระบบแนะนำ' },
        { title: 'หาข้อมูลจริง', text: '`automation_find_test_data` — ระบบ Login ด้วยบัญชีทดสอบ เปิดเมนูและอ่านค่าจริง (อ่านอย่างเดียว)' },
        { title: 'ใส่ข้อมูล', text: '`automation_apply_test_data` — ใส่ค่าจริงที่หาได้ลง Test Data และตั้งเป็นพร้อมรัน' },
        { title: 'รัน', text: '`automation_run_tests` (ทั้งหมด / บางไฟล์ / บาง Test Case) แล้วติดตามด้วย `automation_run_status` — ผลแยกตามสาเหตุ (ระบบ / สคริปต์ / ข้อมูล / รอ BA)' },
        { title: 'ดูข้อที่พัง', text: '`automation_failure_detail` — Error เต็ม โค้ดตรงจุด ขั้นตอน Test Case และภาพหน้าจอตอนพัง' },
        { title: 'แก้สคริปต์', text: '`automation_read_script` อ่านพร้อมเลขบรรทัด → `automation_edit_script` แทนข้อความที่ตรงจุดเดียว (ระบบไม่ยอมให้ลด expect หรือเพิ่ม skip)' },
        { title: 'วนจนผ่าน', text: 'รันซ้ำเฉพาะข้อที่แก้ — `automation_stop_run` หยุดรอบที่รันอยู่, `automation_run_history` ดูผลรอบก่อนๆ' },
      ] },
      { t: 'callout', kind: 'info', text: 'การรันผ่าน MCP บันทึกใน "ประวัติการรัน" ของ QA Test Automation เหมือนรันจากหน้าเว็บ — ดูรูป / วิดีโอ และปรับ Test Case ต่อจากหน้าเว็บได้' },
      { t: 'callout', kind: 'warn', text: 'ผ่าน MCP ข้อที่เป็นข้อบกพร่องของระบบ หรือรอ BA ยืนยัน AI จะรายงานเท่านั้น ไม่แก้สคริปต์ให้ผ่าน และ Active Scan ต้องได้รับอนุมัติก่อนเสมอ' },
    ]
  },
];
