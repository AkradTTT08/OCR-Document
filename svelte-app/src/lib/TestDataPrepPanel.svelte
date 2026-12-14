<script>
  // Phase 3: get Test Data ready to run.
  //  - Probe: log in with the test account, open each menu, read real rows, suggest values.
  //  - Files: upload the files that upload tests need (test-files/ next to the specs).
  import { onDestroy, createEventDispatcher } from 'svelte';
  import { toast } from './toastStore.js';

  export let projectId;
  export let readiness = null;      // from GET /api/agent/test-data/readiness

  const dispatch = createEventDispatcher();
  let tab = 'probe';
  let chosenMenus = null;           // Set of menu names, initialised from readiness
  let probeJob = null;
  let probeTimer = null;
  let starting = false;
  let pools = {};
  let openPool = '';
  let shotUrl = '';
  let shotMenu = '';
  let pickedSugg = null;            // Set of tc_ids
  let applying = false;
  let uploading = false;
  let fileInput;

  const q = () => `project_id=${encodeURIComponent(projectId)}`;
  $: menus = readiness?.menus || [];
  $: if (readiness && chosenMenus === null) chosenMenus = new Set(menus.filter(m => m.needs_data > 0).map(m => m.menu));
  $: suggestions = readiness?.suggestions || {};
  $: suggIds = Object.keys(suggestions);
  $: if (readiness && (pickedSugg === null || [...pickedSugg].some(id => !suggestions[id]))) pickedSugg = new Set(suggIds);
  $: probing = probeJob?.status === 'running';
  $: creds = readiness?.probe || {};
  $: files = readiness?.files || [];
  $: fileNames = new Set(files.map(f => f.name));
  $: neededFiles = (() => {
    const need = {};
    for (const [tcId, r] of Object.entries(readiness?.cases || {})) {
      for (const f of r.files || []) (need[f] = need[f] || []).push(tcId);
    }
    return Object.entries(need).sort((a, b) => a[0].localeCompare(b[0]));
  })();
  $: fileCaseCount = Object.values(readiness?.cases || {}).filter(r => r.status === 'needs_file').length;

  function toggleMenu(name) {
    chosenMenus.has(name) ? chosenMenus.delete(name) : chosenMenus.add(name);
    chosenMenus = chosenMenus;
  }

  async function startProbe() {
    starting = true;
    try {
      const res = await fetch('/api/agent/test-data/probe', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ project_id: projectId, menus: [...chosenMenus] })
      });
      const data = await res.json();
      if (res.status === 409 && data.running_job_id) {
        probeJob = { job_id: data.running_job_id, status: 'running', menus: [] };
      } else if (!res.ok) {
        toast(data.error || 'เริ่มค้นหาข้อมูลไม่สำเร็จ', 'error', 8000);
        return;
      } else {
        probeJob = data;
      }
      clearInterval(probeTimer);
      probeTimer = setInterval(pollProbe, 1500);
    } catch {
      toast('เชื่อมต่อ backend ไม่ได้', 'error');
    } finally {
      starting = false;
    }
  }

  async function pollProbe() {
    if (!probeJob) return;
    try {
      const res = await fetch(`/api/agent/test-data/probe/${probeJob.job_id}?${q()}`);
      if (!res.ok) { clearInterval(probeTimer); return; }
      probeJob = await res.json();
      if (probeJob.status !== 'running') {
        clearInterval(probeTimer);
        const found = probeJob.menus.filter(m => m.rows_found > 0).length;
        toast(probeJob.status === 'error' ? `ค้นหาข้อมูลไม่สำเร็จ: ${probeJob.error}`
          : `ค้นหาข้อมูลเสร็จ: ได้ข้อมูลจริง ${found}/${probeJob.menus.length} เมนู`,
          probeJob.status === 'error' ? 'error' : 'success', 7000);
        pools = {};
        dispatch('changed');
      }
    } catch { /* next tick */ }
  }

  async function togglePool(menu) {
    if (openPool === menu) { openPool = ''; return; }
    openPool = menu;
    if (!pools[menu]) {
      const res = await fetch(`/api/agent/test-data/pools?${q()}`);
      if (res.ok) pools = (await res.json()).pools || {};
    }
  }

  async function showShot(menu) {
    if (shotMenu === menu) { closeShot(); return; }
    const res = await fetch(`/api/agent/test-data/probe-shot?${q()}&menu=${encodeURIComponent(menu)}&t=${Date.now()}`);
    if (!res.ok) { toast('ไม่มีภาพหน้าจอของเมนูนี้', 'warning'); return; }
    closeShot();
    shotUrl = URL.createObjectURL(await res.blob());
    shotMenu = menu;
  }
  function closeShot() { if (shotUrl) URL.revokeObjectURL(shotUrl); shotUrl = ''; shotMenu = ''; }

  function toggleSugg(id) {
    pickedSugg.has(id) ? pickedSugg.delete(id) : pickedSugg.add(id);
    pickedSugg = pickedSugg;
  }

  async function applySuggestions() {
    applying = true;
    try {
      const res = await fetch('/api/agent/test-data/apply', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ project_id: projectId, tc_ids: [...pickedSugg] })
      });
      const data = await res.json();
      if (!res.ok) { toast(data.error || 'ใช้ข้อมูลไม่สำเร็จ', 'error'); return; }
      toast(`ใส่ข้อมูลจริงและเปลี่ยนเป็น "พร้อมรัน" แล้ว ${data.applied.length} ข้อ`, 'success', 6000);
      dispatch('changed', { testCasesChanged: true });
    } catch {
      toast('เชื่อมต่อ backend ไม่ได้', 'error');
    } finally {
      applying = false;
    }
  }

  async function uploadFiles(e) {
    const list = [...(e.target.files || [])];
    if (!list.length) return;
    uploading = true;
    let ok = 0;
    for (const f of list) {
      const form = new FormData();
      form.append('file', f);
      try {
        const res = await fetch(`/api/agent/test-data/files?${q()}`, { method: 'POST', body: form });
        const data = await res.json();
        if (res.ok) ok++;
        else toast(`${f.name}: ${data.error || 'อัปโหลดไม่สำเร็จ'}`, 'error', 7000);
      } catch {
        toast(`${f.name}: เชื่อมต่อ backend ไม่ได้`, 'error');
      }
    }
    uploading = false;
    if (fileInput) fileInput.value = '';
    if (ok) { toast(`อัปโหลดแล้ว ${ok} ไฟล์`, 'success'); dispatch('changed'); }
  }

  async function removeFile(name) {
    if (!window.confirm(`ลบไฟล์ทดสอบ ${name} ?`)) return;
    const res = await fetch(`/api/agent/test-data/files/${encodeURIComponent(name)}?${q()}`, { method: 'DELETE' });
    if (res.ok) { toast(`ลบ ${name} แล้ว`, 'success'); dispatch('changed'); }
    else toast('ลบไฟล์ไม่สำเร็จ', 'error');
  }

  const kb = (n) => n > 1024 * 1024 ? `${(n / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1024))} KB`;
  const when = (iso) => iso ? new Date(iso).toLocaleString('th-TH', { dateStyle: 'short', timeStyle: 'short' }) : '';
  const menuState = (name) => probeJob?.menus?.find(m => m.menu === name);

  onDestroy(() => { clearInterval(probeTimer); closeShot(); });
</script>

<div class="tdp">
  <div class="tdp-head">
    <div class="tdp-tabs" role="tablist">
      <button type="button" role="tab" class:active={tab === 'probe'} aria-selected={tab === 'probe'} on:click={() => (tab = 'probe')}>
        🔎 ค้นหาข้อมูลจริงจากระบบ {#if suggIds.length}<span class="tdp-count">{suggIds.length} แนะนำ</span>{/if}
      </button>
      <button type="button" role="tab" class:active={tab === 'files'} aria-selected={tab === 'files'} on:click={() => (tab = 'files')}>
        📁 ไฟล์ทดสอบ <span class="tdp-count">{files.length}</span>
      </button>
    </div>
    <button type="button" class="tdp-close" on:click={() => dispatch('close')} aria-label="ปิด">✕</button>
  </div>

  {#if tab === 'probe'}
    <p class="tdp-desc">
      ระบบจะล็อกอินด้วยบัญชีทดสอบ เปิดแต่ละเมนูตามเส้นทางที่เขียนในขั้นตอนของ Test Case กด "ค้นหา" แล้วอ่านแถวแรก ๆ ของตารางผลลัพธ์
      จากนั้นแนะนำค่าที่มีอยู่จริงแทนค่าตัวอย่างในเอกสาร (เช่น Vessel, Voyage, Container No) — <b>อ่านอย่างเดียว ไม่บันทึกหรือแก้ข้อมูลในระบบ</b>
    </p>
    {#if !creds.has_credentials || !creds.has_base_url}
      <div class="tdp-warn">
        ⚠️ ยังค้นหาไม่ได้: ตั้งค่า
        {#if !creds.has_credentials}<code>SPECTRA_TEST_USERNAME</code> และ <code>SPECTRA_TEST_PASSWORD</code> (บัญชีทดสอบ){/if}
        {#if !creds.has_base_url}{#if !creds.has_credentials} และ {/if}<code>SPECTRA_TEST_BASE_URL</code>{/if}
        ในไฟล์ <code>backend/.env</code> แล้วรีสตาร์ท backend
      </div>
    {:else}
      <div class="tdp-meta">ระบบที่ค้นหา: <code>{creds.base_url}</code></div>
    {/if}

    <table class="tdp-table">
      <thead><tr><th></th><th>เมนู</th><th>เส้นทางที่จะคลิก</th><th>ต้องหาข้อมูล</th><th>ผลค้นหาล่าสุด</th><th></th></tr></thead>
      <tbody>
        {#each menus as m (m.menu)}
          {@const live = menuState(m.menu)}
          <tr>
            <td><input type="checkbox" checked={chosenMenus?.has(m.menu)} on:change={() => toggleMenu(m.menu)} disabled={probing} aria-label="ค้นหาเมนู {m.menu}" /></td>
            <td><b>{m.menu}</b> <span class="tdp-dim">({m.cases} ข้อ)</span></td>
            <td class="tdp-path">{m.path.length ? m.path.join(' › ') : '— ไม่พบในขั้นตอน —'}</td>
            <td>{#if m.needs_data}<span class="tdp-need">🟡 {m.needs_data}</span>{:else}<span class="tdp-dim">-</span>{/if}</td>
            <td>
              {#if live && live.status !== 'done' && live.status !== 'error'}
                <span class="tdp-run">{live.status === 'running' ? '◌ กำลังค้นหา...' : (live.status === 'stopped' ? 'หยุด' : 'รอคิว')}</span>
              {:else if (live?.error || m.error) && !(live?.rows_found || m.rows_found)}
                <span class="tdp-bad" title={live?.error || m.error}>✕ {live?.error || m.error}</span>
              {:else if live?.rows_found || m.rows_found}
                <span class="tdp-ok">✓ {live?.rows_found || m.rows_found} แถว</span> <span class="tdp-dim">{when(m.probed_at)}</span>
              {:else}
                <span class="tdp-dim">ยังไม่เคยค้นหา</span>
              {/if}
            </td>
            <td class="tdp-actions">
              {#if m.probed_at}
                <button type="button" class="tdp-link" on:click={() => showShot(m.menu)}>{shotMenu === m.menu ? 'ซ่อนภาพ' : 'ภาพหน้าจอ'}</button>
                {#if m.rows_found}<button type="button" class="tdp-link" on:click={() => togglePool(m.menu)}>{openPool === m.menu ? 'ซ่อนข้อมูล' : 'ดูข้อมูล'}</button>{/if}
              {/if}
            </td>
          </tr>
          {#if shotMenu === m.menu && shotUrl}
            <tr><td colspan="6"><img class="tdp-shot" src={shotUrl} alt="หน้าจอเมนู {m.menu} ตอนค้นหาข้อมูล" /></td></tr>
          {/if}
          {#if openPool === m.menu && pools[m.menu]}
            <tr><td colspan="6">
              <div class="tdp-pool">
                <table>
                  <thead><tr><th>#</th>{#each pools[m.menu].columns as c}<th>{c}</th>{/each}</tr></thead>
                  <tbody>
                    {#each pools[m.menu].rows as r, i}
                      <tr><td>{i + 1}</td>{#each pools[m.menu].columns as c}<td>{r[c] ?? ''}</td>{/each}</tr>
                    {/each}
                  </tbody>
                </table>
              </div>
            </td></tr>
          {/if}
        {/each}
      </tbody>
    </table>

    <div class="tdp-bar">
      <button type="button" class="btn-primary-action" on:click={startProbe}
        disabled={probing || starting || !chosenMenus?.size || !creds.has_credentials || !creds.has_base_url}>
        {#if probing}<div class="spinner-small"></div> กำลังค้นหา {probeJob.phase === 'login' ? '(ล็อกอิน)' : probeJob.phase ? `(${probeJob.phase})` : ''}...
        {:else}🔎 ค้นหาข้อมูลจริง {chosenMenus?.size || 0} เมนู{/if}
      </button>
      {#if probeJob?.status === 'error'}<span class="tdp-bad">✕ {probeJob.error}</span>{/if}
    </div>

    <h5 class="tdp-sub">💡 ข้อมูลจริงที่แนะนำ ({suggIds.length} ข้อ)</h5>
    {#if !suggIds.length}
      <p class="tdp-dim">ยังไม่มีคำแนะนำ — ค้นหาข้อมูลจริงก่อน หรือแก้ Test Data ของข้อที่ 🟡 เองแล้วกด "✓ ข้อมูลนี้ใช้ได้จริง" ที่การ์ด</p>
    {:else}
      <div class="tdp-sugg">
        <table class="tdp-table">
          <thead><tr><th></th><th>Test Case</th><th>ค่าเดิมในเอกสาร</th><th>ค่าจริงที่จะใช้</th><th>จาก</th></tr></thead>
          <tbody>
            {#each suggIds as id (id)}
              {@const s = suggestions[id]}
              <tr>
                <td><input type="checkbox" checked={pickedSugg?.has(id)} on:change={() => toggleSugg(id)} aria-label="ใช้ข้อมูลกับ {id}" /></td>
                <td><b>{id}</b></td>
                <td class="tdp-old">{Object.entries(s.old).map(([k, v]) => `${k}: ${v}`).join(', ')}</td>
                <td class="tdp-new">
                  {Object.entries(s.values).map(([k, v]) => `${k}: ${v}`).join(', ')}
                  {#if s.missing?.length}<div class="tdp-dim">ยังขาด: {s.missing.join(', ')}</div>{/if}
                </td>
                <td class="tdp-dim">{s.menu} แถว {s.row}</td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
      <div class="tdp-bar">
        <button type="button" class="btn-primary-action" on:click={applySuggestions} disabled={applying || !pickedSugg?.size}>
          {applying ? 'กำลังบันทึก...' : `✓ ใช้ข้อมูลที่เลือก (${pickedSugg?.size || 0} ข้อ)`}
        </button>
        <span class="tdp-dim">ค่าเดิมจะถูกเก็บไว้ในหมายเหตุของสถานะ และแก้กลับได้ที่การ์ด</span>
      </div>
    {/if}
  {:else}
    <p class="tdp-desc">
      ไฟล์ที่ Test Case ต้องใช้อัปโหลด (Excel, CSV, XML ฯลฯ) เก็บในโฟลเดอร์ <code>test-files/</code> ข้างสคริปต์ และรวมในแพ็กเกจดาวน์โหลด
      สคริปต์เรียกใช้ด้วย <code>tdFile('&lt;TC&gt;', '&lt;key&gt;')</code> — ใช้ไฟล์ทดสอบเท่านั้น ห้ามใส่ข้อมูลลูกค้าจริง
    </p>
    {#if neededFiles.length}
      <h5 class="tdp-sub">ไฟล์ที่ Test Case อ้างถึง ({fileCaseCount} ข้อรอไฟล์)</h5>
      <ul class="tdp-files">
        {#each neededFiles as [name, ids]}
          <li class:have={fileNames.has(name)}>
            <span>{fileNames.has(name) ? '✓' : '○'}</span> <code>{name}</code>
            <span class="tdp-dim">ใช้ใน {ids.join(', ')}</span>
          </li>
        {/each}
      </ul>
    {/if}
    <div class="tdp-bar">
      <input type="file" multiple bind:this={fileInput} on:change={uploadFiles} hidden
        accept=".xlsx,.xls,.csv,.txt,.pdf,.xml,.edi,.json,.zip,.doc,.docx,.png,.jpg,.jpeg" />
      <button type="button" class="btn-primary-action" on:click={() => fileInput.click()} disabled={uploading}>
        {uploading ? 'กำลังอัปโหลด...' : '⬆️ อัปโหลดไฟล์ทดสอบ'}
      </button>
      <span class="tdp-dim">ไม่เกิน 10 MB ต่อไฟล์ · ชื่อไฟล์ต้องตรงกับที่เขียนใน Test Data</span>
    </div>
    {#if files.length}
      <h5 class="tdp-sub">ไฟล์ที่อัปโหลดแล้ว</h5>
      <ul class="tdp-files">
        {#each files as f (f.name)}
          <li class="have"><span>📄</span> <code>{f.name}</code> <span class="tdp-dim">{kb(f.size)}</span>
            <button type="button" class="tdp-link danger" on:click={() => removeFile(f.name)}>ลบ</button></li>
        {/each}
      </ul>
    {/if}
  {/if}
</div>

<style>
  .tdp { border: 1px solid rgba(99, 102, 241, 0.35); border-radius: 12px; padding: 12px 14px; margin: 12px 0; background: rgba(15, 23, 42, 0.55); }
  .tdp-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .tdp-tabs { display: flex; gap: 6px; }
  .tdp-tabs button { background: transparent; border: 1px solid rgba(148, 163, 184, 0.3); color: #cbd5e1; border-radius: 8px; padding: 6px 12px; cursor: pointer; font-size: 13px; }
  .tdp-tabs button.active { background: rgba(99, 102, 241, 0.2); border-color: rgba(99, 102, 241, 0.6); color: #e0e7ff; }
  .tdp-count { margin-left: 4px; font-size: 11px; background: rgba(99, 102, 241, 0.35); border-radius: 99px; padding: 0 7px; }
  .tdp-close { background: none; border: none; color: #94a3b8; font-size: 16px; cursor: pointer; }
  .tdp-desc { font-size: 12.5px; color: #94a3b8; margin: 10px 0; line-height: 1.55; }
  .tdp-warn { background: rgba(245, 158, 11, 0.12); border: 1px solid rgba(245, 158, 11, 0.4); color: #fde68a; border-radius: 8px; padding: 8px 10px; font-size: 12.5px; margin-bottom: 8px; }
  .tdp-meta { font-size: 12px; color: #94a3b8; margin-bottom: 6px; }
  .tdp-table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
  .tdp-table th { text-align: left; color: #94a3b8; font-weight: 600; padding: 5px 6px; border-bottom: 1px solid rgba(148, 163, 184, 0.2); }
  .tdp-table td { padding: 5px 6px; border-bottom: 1px solid rgba(148, 163, 184, 0.1); color: #e2e8f0; vertical-align: top; }
  .tdp-path { font-size: 12px; color: #a5b4fc; }
  .tdp-dim { color: #64748b; font-size: 12px; }
  .tdp-need { color: #fbbf24; font-weight: 600; }
  .tdp-ok { color: #4ade80; } .tdp-bad { color: #f87171; font-size: 12px; } .tdp-run { color: #22d3ee; }
  .tdp-actions { white-space: nowrap; }
  .tdp-link { background: none; border: none; color: #93c5fd; cursor: pointer; font-size: 12px; text-decoration: underline; padding: 0 4px; }
  .tdp-link.danger { color: #fca5a5; }
  .tdp-shot { max-width: 100%; max-height: 420px; border-radius: 8px; border: 1px solid rgba(148, 163, 184, 0.25); }
  .tdp-pool { max-height: 260px; overflow: auto; border: 1px solid rgba(148, 163, 184, 0.2); border-radius: 8px; }
  .tdp-pool table { border-collapse: collapse; font-size: 11.5px; width: max-content; min-width: 100%; }
  .tdp-pool th, .tdp-pool td { padding: 4px 8px; border-bottom: 1px solid rgba(148, 163, 184, 0.12); white-space: nowrap; text-align: left; }
  .tdp-pool th { position: sticky; top: 0; background: #0f172a; color: #94a3b8; }
  .tdp-bar { display: flex; align-items: center; gap: 10px; margin: 10px 0; flex-wrap: wrap; }
  .tdp-sub { margin: 14px 0 6px; font-size: 13px; color: #f8fafc; }
  .tdp-sugg { max-height: 320px; overflow: auto; }
  .tdp-old { color: #94a3b8; text-decoration: line-through; }
  .tdp-new { color: #bbf7d0; }
  .tdp-files { list-style: none; padding: 0; margin: 0; font-size: 12.5px; }
  .tdp-files li { display: flex; align-items: center; gap: 8px; padding: 3px 0; color: #fbbf24; }
  .tdp-files li.have { color: #4ade80; }
  .tdp-files code { color: #e2e8f0; }
</style>
