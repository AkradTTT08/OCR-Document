// Content of the "Spectra QA Doc" page (SpectraDocs.svelte).
// Each section: { id, group, title, icon, agentView?, blocks: [...] }.
// Block types: lead, p, h (sub-heading, listed in "On this page"), steps, callout, code, table,
// cards, flow, engines, agent (card from qaAgentsCatalog by view), arch (animated diagram),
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

  ...PLATFORM_SECTIONS,
  ...API_SECTIONS,
  ...DISCOVERY_SECTIONS,
  ...QUALITY_SECTIONS,

  // ─────────────────────────────── AI Agents ───────────────────────────────
  {
    id: 'master-agent', group: 'agents', title: 'Master Agent', icon: '✺',
    blocks: [
      { t: 'lead', text: 'สั่งงานภาษาไทยครั้งเดียวในห้องแล็บ 3D "SPECTRA QA — ORCHESTRATION" แล้ว Master Agent จะวางแผนและเรียก ดร. ผู้เชี่ยวชาญที่เกี่ยวข้องให้ทำงานต่อกัน' },
      { t: 'engines', items: [
        { name: 'MasterAgent', file: 'orchestrator/master_agent.py', text: 'Function-Calling Loop เลือก Agent และเครื่องมือที่เหมาะสม' },
        { name: 'Workflow Engine', file: 'orchestrator/workflow_engine.py', text: 'รันงานเป็นลำดับ (DAG) และ Generator-vs-Critic Debate Loop' },
      ] },
      { t: 'steps', items: [
        { title: 'เปิดเมนู Master Agent', text: 'ห้องแล็บ 3D แสดง ดร. ทั้ง 8 คน (เฉพาะบทบาท User)' },
        { title: 'เลือกแม่แบบ (ทางเลือก)', text: 'Full 8-Spectrum Audit / Board Card + Automation / Performance & k6 / Security & Research — หรือเลือกประเภทงาน Requirement / User Story / Code Commit' },
        { title: 'พิมพ์คำสั่ง', text: 'ในกล่อง "Prism Command Prompt" เช่น "ตรวจ SRS ล่าสุดแล้วสร้าง Test Case ที่ขาด"' },
        { title: 'กด "ยิงลำแสงคำสั่ง"', text: 'ดู ดร. แต่ละคนรับงานและส่งต่อผลกันในห้องแล็บ พร้อมคำตอบในแชท' },
        { title: 'ใช้ผล', text: '**คัดลอกข้อความ** คำตอบ หรือเปิดเมนูของ ดร. คนนั้นเพื่อทำงานต่อ' },
      ] },
      { t: 'ui', items: [
        { b: 'เปิดเสียง / ปิดเสียง', d: 'เปิด/ปิดเสียงพูดของ ดร.' },
        { b: 'ยิงลำแสงสเปกตรัม', d: 'Animation แนะนำทีม Agent' },
        { b: 'ล็อกเอง (n)', d: 'ล็อก ดร. ที่ต้องการให้ทำงานเอง แทนให้ Master Agent เลือก' },
        { b: 'ยิงลำแสงคำสั่ง', d: 'ส่งคำสั่ง' },
        { b: '⏹ ยกเลิก', k: 'danger', d: 'หยุดงานที่กำลังทำ' },
        { b: 'คัดลอกข้อความ', d: 'คัดลอกคำตอบ' },
        { b: 'ล้างแชท', d: 'เริ่มบทสนทนาใหม่' },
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
      { t: 'h', id: 'mcp-phase5', text: 'เครื่องมือ Phase 5 ทีละตัว — ให้ AI รันและแก้ Test จนผ่าน' },
      { t: 'steps', items: [
        { title: 'อ่านกติกา', text: '`automation_guide` — วิธีใช้และกฎ (ห้ามลด Assertion, รายงาน Bug แทนการซ่อน) AI ควรเรียกก่อนเสมอ' },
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
