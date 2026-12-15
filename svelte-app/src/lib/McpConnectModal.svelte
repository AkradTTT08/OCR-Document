<script>
  // How to connect an AI client (Claude Code / Claude Desktop / Cursor) to Phase 5 over MCP, so it can
  // find Test Data, run the scripts and fix them until they pass (tools automation_* in mcp_automation.py).
  import { createEventDispatcher, onMount } from 'svelte';
  import QAIcon from './QAIcon.svelte';
  import McpLogo from './McpLogo.svelte';
  import { trapFocus } from './focusTrap.js';

  export let projectId = '';
  export let projectName = '';

  const dispatch = createEventDispatcher();
  const host = typeof window !== 'undefined' ? window.location.hostname : 'localhost';
  let sseUrl = `http://${host}:8000/sse`;
  let copied = '';

  $: claudeCode = `claude mcp add --transport sse spectra-qa ${sseUrl} --header "Authorization: Bearer sqa_xxxxxxxx"`;
  $: desktopJson = JSON.stringify({
    mcpServers: {
      'spectra-qa': {
        command: 'npx',
        args: ['-y', 'mcp-remote', sseUrl, '--header', 'Authorization: Bearer ${SPECTRA_API_KEY}'],
        env: { SPECTRA_API_KEY: 'sqa_xxxxxxxx' }
      }
    }
  }, null, 2);
  $: prompt = `ใช้ Spectra QA MCP กับโปรเจกต์ ${projectName || projectId}: อ่าน automation_guide ก่อน `
    + `แล้วหา Test Data ที่ยังขาด รันสคริปต์ Phase 5 ทีละไฟล์ แก้สคริปต์ตามสาเหตุที่ระบบบอกจนผ่าน `
    + `ห้ามลด expect ข้อไหนเป็นข้อบกพร่องของระบบหรือรอ BA ให้สรุปมา (project_id: ${projectId})`;

  async function copy(text, what) {
    try { await navigator.clipboard.writeText(text); copied = what; setTimeout(() => (copied = ''), 1500); } catch { copied = ''; }
  }
  function onKey(e) { if (e.key === 'Escape') dispatch('close'); }
  onMount(() => { window.addEventListener('keydown', onKey); return () => window.removeEventListener('keydown', onKey); });

  const TOOLS = [
    ['automation_list_scripts', 'ดูไฟล์สคริปต์และจำนวน test'],
    ['automation_test_data_status', 'Test Case ที่ยังขาด Test Data และค่าที่ระบบแนะนำ'],
    ['automation_find_test_data', 'ให้ระบบ login ด้วยบัญชีทดสอบไปอ่านข้อมูลจริงจากเมนู (อ่านอย่างเดียว)'],
    ['automation_apply_test_data', 'ใส่ค่าจริงที่หาได้ลง Test Data'],
    ['automation_run_tests / automation_run_status', 'รันบนระบบจริงและดูผล แยกสาเหตุว่าใครผิด'],
    ['automation_failure_detail', 'Error, ขั้นตอนที่พัง, Test Case และภาพหน้าจอตอนพัง'],
    ['automation_read_script / automation_edit_script', 'อ่านและแก้สคริปต์ (ไม่ยอมให้ลด expect หรือเพิ่ม skip)'],
    ['automation_run_history', 'ผลการรันรอบก่อน ๆ']
  ];
</script>

<div class="mc-backdrop" role="presentation" on:click|self={() => dispatch('close')}>
  <div class="mc-modal" use:trapFocus role="dialog" aria-modal="true" aria-label="เชื่อม AI ผ่าน MCP">
    <div class="mc-head">
      <div>
        <div class="mc-title"><McpLogo size={18} /> ให้ AI รันและแก้ Test จนผ่าน (MCP)</div>
        <div class="mc-sub">เชื่อม Claude Code / Claude Desktop / Cursor เข้ากับ Phase 5 — AI จะหา Test Data, รัน, อ่านสาเหตุ และแก้สคริปต์เป็นรอบ ๆ จนผ่าน</div>
      </div>
      <button type="button" class="mc-x" on:click={() => dispatch('close')} aria-label="ปิด"><QAIcon name="close" size={15} /></button>
    </div>

    <div class="mc-body">
      <section>
        <h4>1. ขอ API Key ส่วนตัว</h4>
        <p>ให้ผู้ดูแลสร้าง API Key (<code>sqa_…</code>) ให้บัญชีของคุณในเมนู <b>QA Member</b> — AI จะทำงานด้วยสิทธิ์ของคุณ
          (ต้องมีสิทธิ์เมนู QA Test Automation และโปรเจกต์นี้) อย่าแชร์ Key หรือวางในแชต</p>
      </section>

      <section>
        <h4>2. เปิด MCP Server</h4>
        <p>Docker เปิดให้แล้วที่พอร์ต 8000 · รันเองบนเครื่อง: <code>cd backend; python mcp_server.py --sse</code></p>
        <label class="mc-url">URL ของ MCP <input bind:value={sseUrl} spellcheck="false" /></label>
      </section>

      <section>
        <h4>3. เพิ่มเข้า AI client</h4>
        <div class="mc-label">Claude Code (เทอร์มินัล)</div>
        <div class="mc-code"><pre>{claudeCode}</pre><button type="button" on:click={() => copy(claudeCode, 'cc')}>{copied === 'cc' ? '✓' : 'คัดลอก'}</button></div>
        <div class="mc-label">Claude Desktop / Cursor (ไฟล์ตั้งค่า MCP)</div>
        <div class="mc-code"><pre>{desktopJson}</pre><button type="button" on:click={() => copy(desktopJson, 'cd')}>{copied === 'cd' ? '✓' : 'คัดลอก'}</button></div>
        <p class="mc-hint">แทน <code>sqa_xxxxxxxx</code> ด้วย Key ของคุณ</p>
      </section>

      <section>
        <h4>4. สั่งงาน</h4>
        <div class="mc-code"><pre class="wrap">{prompt}</pre><button type="button" on:click={() => copy(prompt, 'p')}>{copied === 'p' ? '✓' : 'คัดลอก'}</button></div>
        <ul class="mc-rules">
          <li>บัญชีทดสอบ login ได้ทีละที่ — ระหว่างที่ AI รัน อย่ากดรันบนหน้านี้ (ระบบจะตอบว่าไม่ว่างให้รอ)</li>
          <li>การรันของ AI บันทึกใน <span class="mc-inline-ico"><QAIcon name="clock" size={13} /> ประวัติการรัน</span> เหมือนรันจากหน้านี้</li>
          <li>ข้อที่ระบบที่ทดสอบผิด (<QAIcon name="bug" size={13} />) หรือรอ BA ยืนยัน (<QAIcon name="fileText" size={13} />) AI จะรายงาน ไม่แก้ให้ผ่าน</li>
        </ul>
      </section>

      <section>
        <h4>เครื่องมือที่ AI ใช้ได้</h4>
        <table class="mc-tools"><tbody>
          {#each TOOLS as [name, what]}<tr><td><code>{name}</code></td><td>{what}</td></tr>{/each}
        </tbody></table>
      </section>
    </div>
  </div>
</div>

<style>
  .mc-backdrop { position: fixed; inset: 0; z-index: var(--z-modal, 10000); background: rgba(5, 5, 5, 0.78); backdrop-filter: blur(8px); display: flex; align-items: center; justify-content: center; padding: 24px; }
  .mc-modal { width: min(860px, 100%); max-height: 88vh; display: flex; flex-direction: column; background: #0a0b12; color: var(--text-main, #f8fafc); border: 1px solid rgba(255, 255, 255, 0.1); border-radius: var(--radius-lg, 20px); box-shadow: 0 20px 50px rgba(0, 0, 0, 0.5); }
  .mc-head { display: flex; align-items: flex-start; gap: 12px; padding: 14px 18px; border-bottom: 1px solid rgba(255, 255, 255, 0.08); }
  .mc-head > div { flex: 1; }
  .mc-title { font-weight: 700; font-size: 16px; display: inline-flex; align-items: center; gap: 8px; }
  .mc-sub { font-size: 12.5px; color: var(--text-muted, #94a3b8); margin-top: 3px; }
  .mc-x { background: rgba(255, 255, 255, 0.04); border: 1px solid rgba(255, 255, 255, 0.14); color: #cbd5e1; border-radius: var(--radius-sm, 8px); width: 32px; height: 32px; display: inline-flex; align-items: center; justify-content: center; cursor: pointer; }
  .mc-body { overflow: auto; padding: 6px 18px 18px; font-size: 13px; }
  h4 { margin: 14px 0 6px; font-size: 13.5px; color: #a5b4fc; }
  p { margin: 4px 0; color: #cbd5e1; line-height: 1.55; }
  code { background: rgba(99, 102, 241, 0.14); color: #c7d2fe; padding: 1px 5px; border-radius: 4px; font-size: 12px; font-family: var(--font-en, ui-monospace, monospace); }
  .mc-url { display: flex; align-items: center; gap: 8px; margin-top: 6px; color: var(--text-muted, #94a3b8); font-size: 12.5px; }
  .mc-url input { flex: 1; background: #12141c; border: 1px solid rgba(255, 255, 255, 0.14); color: var(--text-main, #f8fafc); border-radius: var(--radius-sm, 8px); padding: 6px 8px; font-family: ui-monospace, monospace; font-size: 12.5px; }
  .mc-label { font-size: 12px; color: var(--text-muted, #94a3b8); margin: 8px 0 4px; }
  .mc-code { position: relative; background: #12141c; border: 1px solid rgba(255, 255, 255, 0.1); border-radius: var(--radius-sm, 8px); }
  .mc-code pre { margin: 0; padding: 10px 70px 10px 12px; font-size: 12px; overflow-x: auto; color: #e2e8f0; font-family: ui-monospace, monospace; }
  .mc-code pre { white-space: pre-wrap; word-break: break-all; }
  .mc-code button { position: absolute; top: 6px; right: 6px; background: rgba(99, 102, 241, 0.2); color: #c7d2fe; border: 1px solid rgba(99, 102, 241, 0.4); border-radius: var(--radius-sm, 8px); padding: 3px 9px; font-size: 11.5px; cursor: pointer; }
  .mc-hint { font-size: 12px; color: var(--text-muted, #94a3b8); }
  .mc-rules { margin: 8px 0 0; padding-left: 18px; color: #cbd5e1; line-height: 1.6; }
  .mc-inline-ico { display: inline-flex; align-items: center; gap: 4px; color: #e2e8f0; }
  .mc-tools { width: 100%; border-collapse: collapse; font-size: 12.5px; }
  .mc-tools td { padding: 5px 6px; border-top: 1px solid rgba(255, 255, 255, 0.08); vertical-align: top; color: #cbd5e1; }
  .mc-tools td:first-child { white-space: nowrap; width: 1%; }
</style>
