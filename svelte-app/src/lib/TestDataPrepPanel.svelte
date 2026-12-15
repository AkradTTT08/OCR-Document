<script>
  // Phase 3: get Test Data ready to run.
  //  - Probe: log in with the test account, open each menu, read real rows, suggest values.
  //  - Files: upload the files that upload tests need (test-files/ next to the specs).
  import { onDestroy, createEventDispatcher } from 'svelte';
  import { toast, customConfirm } from './toastStore.js';
  import QAIcon from './QAIcon.svelte';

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
  let shotBusy = '';
  let pickedSugg = null;            // Set of tc_ids
  let applying = false;
  let uploading = false;
  let fileInput;

  const q = () => `project_id=${encodeURIComponent(projectId)}`;
  $: menus = readiness?.menus || [];
  $: if (readiness && chosenMenus === null) chosenMenus = new Set(menus.filter(m => m.needs_data > 0).map(m => m.menu));
  $: suggestions = readiness?.suggestions || {};
  $: suggIds = Object.keys(suggestions);
  // A suggestion with no new value and a value still missing cannot be applied: it is shown, not offered
  $: usableIds = suggIds.filter(id => suggestions[id]?.actionable !== false);
  $: blockedCount = suggIds.length - usableIds.length;
  $: if (readiness && (pickedSugg === null || [...pickedSugg].some(id => !usableIds.includes(id)))) pickedSugg = new Set(usableIds);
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

  let poolLoading = '';
  async function togglePool(menu) {
    if (openPool === menu) { openPool = ''; return; }
    openPool = menu;
    if (pools[menu]) return;
    poolLoading = menu;
    try {
      const res = await fetch(`/api/agent/test-data/pools?${q()}`);
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
      pools = data.pools || {};
      if (!pools[menu]?.rows?.length) { toast(`ไม่พบข้อมูลที่เก็บไว้ของเมนู ${menu} — ลองกดค้นหาข้อมูลจริงอีกครั้ง`, 'warning', 6000); openPool = ''; }
    } catch (e) {
      toast(`โหลดข้อมูลของเมนู ${menu} ไม่สำเร็จ: ${e.message || 'เชื่อมต่อ backend ไม่ได้'}`, 'error', 7000);
      openPool = '';
    } finally {
      poolLoading = '';
    }
  }
  // Checkbox / action-menu columns are empty in every row: hide them (older probes stored them)
  const poolColumns = (pool) => (pool?.columns || []).filter(c => (pool.rows || []).some(r => String(r[c] ?? '').trim()));
  async function showShot(menu) {
    if (shotMenu === menu) { closeShot(); return; }
    shotBusy = menu;
    try {
      const res = await fetch(`/api/agent/test-data/probe-shot?${q()}&menu=${encodeURIComponent(menu)}&t=${Date.now()}`);
      if (!res.ok) { toast('ไม่มีภาพหน้าจอของเมนูนี้', 'warning'); return; }
      closeShot();
      shotUrl = URL.createObjectURL(await res.blob());
      shotMenu = menu;
    } catch {
      toast('โหลดภาพหน้าจอไม่สำเร็จ', 'error');
    } finally {
      shotBusy = '';
    }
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
    const ok = await customConfirm(`ต้องการลบไฟล์ทดสอบ ${name} หรือไม่?`, {
      title: 'ยืนยันการลบไฟล์ทดสอบ',
      confirmText: 'ลบไฟล์',
      variant: 'danger'
    });
    if (!ok) return;
    const res = await fetch(`/api/agent/test-data/files/${encodeURIComponent(name)}?${q()}`, { method: 'DELETE' });
    if (res.ok) { toast(`ลบ ${name} แล้ว`, 'success'); dispatch('changed'); }
    else toast('ลบไฟล์ไม่สำเร็จ', 'error');
  }

  // ---- Row rules per probed menu: which real rows may be suggested ----
  let rulesMenu = '';
  let ruleDraft = [];
  let savingRules = false;
  $: ruleOps = readiness?.rule_ops || {};
  const OP_ORDER = ['equals', 'not_equals', 'contains', 'not_contains', 'not_older_than_hours', 'future'];
  const dateOps = new Set(['not_older_than_hours', 'future']);

  function editRules(m) {
    if (rulesMenu === m.menu) { rulesMenu = ''; return; }
    rulesMenu = m.menu;
    ruleDraft = (m.rules || []).map(r => ({ ...r }));
    if (!ruleDraft.length) addRule(m);
  }
  function addRule(m) {
    ruleDraft = [...ruleDraft, { column: (m.columns || [])[0] || '', op: 'equals', value: '' }];
  }
  function removeRule(i) { ruleDraft = ruleDraft.filter((_, j) => j !== i); }

  async function saveRules(menu) {
    savingRules = true;
    try {
      const res = await fetch('/api/agent/test-data/rules', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ project_id: projectId, menu, rules: ruleDraft })
      });
      const data = await res.json();
      if (!res.ok) { toast(data.error || 'บันทึกกฎไม่สำเร็จ', 'error'); return; }
      toast(data.rules.length ? `บันทึกกฎ ${data.rules.length} ข้อของเมนู ${menu} แล้ว — คำแนะนำจะใช้เฉพาะแถวที่ผ่านกฎ` : `ล้างกฎของเมนู ${menu} แล้ว`, 'success', 6000);
      rulesMenu = '';
      dispatch('changed');
    } catch {
      toast('เชื่อมต่อ backend ไม่ได้', 'error');
    } finally {
      savingRules = false;
    }
  }

  // ---- Test files made from an import template ----
  $: recipes = readiness?.file_recipes || [];
  $: recipeNames = new Set(recipes.map(r => r.name));
  $: templates = files.filter(f => /\.xlsx$/i.test(f.name) && !recipeNames.has(f.name));
  const VARIANT_ORDER = ['valid', 'missing', 'invalid', 'duplicate_key', 'duplicate_child'];
  let tplName = '';
  let tplLayout = null;
  let tplLoading = false;
  let making = false;
  let recipe = { name: '', variant: 'valid', rows: 2, prefix: 'SQA', column: '', overridesText: '' };

  async function loadTemplate(name) {
    tplName = name;
    tplLayout = null;
    if (!name) return;
    tplLoading = true;
    try {
      const res = await fetch(`/api/agent/test-data/template?${q()}&template=${encodeURIComponent(name)}`);
      const data = await res.json();
      if (!res.ok) { toast(data.error || 'อ่านแม่แบบไม่สำเร็จ', 'error', 7000); return; }
      tplLayout = data;
      recipe = { ...recipe, name: recipe.name || name.replace(/\.xlsx$/i, '') + '-valid.xlsx' };
    } catch {
      toast('เชื่อมต่อ backend ไม่ได้', 'error');
    } finally {
      tplLoading = false;
    }
  }
  $: if (tplLayout && (recipe.variant === 'missing' || recipe.variant === 'invalid') && !recipe.column) {
    recipe.column = recipe.variant === 'missing' ? tplLayout.default_missing : tplLayout.default_invalid;
  }

  function parseOverrides(text) {
    const out = {};
    for (const line of String(text || '').split(/\n/)) {
      const m = line.match(/^\s*([^:=]+?)\s*[:=]\s*(.*)$/);
      if (m) out[m[1]] = m[2].trim();
    }
    return out;
  }

  async function makeFile() {
    making = true;
    try {
      const body = { project_id: projectId, recipe: {
        name: recipe.name, template: tplName, variant: recipe.variant, rows: recipe.rows, prefix: recipe.prefix,
        column: (recipe.variant === 'missing' || recipe.variant === 'invalid') ? recipe.column : '',
        overrides: parseOverrides(recipe.overridesText)
      } };
      const res = await fetch('/api/agent/test-data/recipes', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body)
      });
      const data = await res.json();
      if (!res.ok) { toast(data.error || 'สร้างไฟล์ไม่สำเร็จ', 'error', 8000); return; }
      toast(`สร้าง ${data.recipe.name} แล้ว (${data.recipe.last_keys.join(', ')}) — สร้างใหม่ด้วยเลขใหม่ทุกครั้งก่อนรัน`, 'success', 7000);
      dispatch('changed');
    } catch {
      toast('เชื่อมต่อ backend ไม่ได้', 'error');
    } finally {
      making = false;
    }
  }

  async function removeRecipe(name) {
    const ok = await customConfirm(`ต้องการลบสูตรและไฟล์ ${name} หรือไม่?`, {
      title: 'ยืนยันการลบสูตรไฟล์ทดสอบ',
      confirmText: 'ลบสูตร',
      variant: 'danger'
    });
    if (!ok) return;
    const res = await fetch(`/api/agent/test-data/recipes/${encodeURIComponent(name)}?${q()}`, { method: 'DELETE' });
    if (res.ok) { toast(`ลบสูตร ${name} แล้ว`, 'success'); dispatch('changed'); }
    else toast('ลบสูตรไม่สำเร็จ', 'error');
  }
  const variantLabel = (v) => tplLayout?.variants?.[v] || {
    valid: 'ข้อมูลครบ', missing: 'ขาดข้อมูลบังคับ', invalid: 'ค่าผิดรูปแบบ', duplicate_key: 'เลขอ้างอิงซ้ำ', duplicate_child: 'รายการย่อยซ้ำ'
  }[v] || v;

  const kb = (n) => n > 1024 * 1024 ? `${(n / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1024))} KB`;
  const when = (iso) => iso ? new Date(iso).toLocaleString('th-TH', { dateStyle: 'short', timeStyle: 'short' }) : '';
  const menuState = (name) => probeJob?.menus?.find(m => m.menu === name);

  onDestroy(() => { clearInterval(probeTimer); closeShot(); });
</script>

<div class="tdp">
  <div class="tdp-head">
    <div class="tdp-tabs" role="tablist">
      <button type="button" role="tab" class:active={tab === 'probe'} aria-selected={tab === 'probe'} on:click={() => (tab = 'probe')}>
        <QAIcon name="search" size={14} /> ค้นหาข้อมูลจริงจากระบบ {#if suggIds.length}<span class="tdp-count">{suggIds.length} แนะนำ</span>{/if}
      </button>
      <button type="button" role="tab" class:active={tab === 'files'} aria-selected={tab === 'files'} on:click={() => (tab = 'files')}>
        <QAIcon name="folder" size={14} /> ไฟล์ทดสอบ <span class="tdp-count">{files.length}</span>
      </button>
    </div>
    <button type="button" class="tdp-close" on:click={() => dispatch('close')} aria-label="ปิด"><QAIcon name="close" size={14} /></button>
  </div>

  {#if tab === 'probe'}
    <p class="tdp-desc">
      ระบบจะล็อกอินด้วยบัญชีทดสอบ เปิดแต่ละเมนูตามเส้นทางที่เขียนในขั้นตอนของ Test Case กด "ค้นหา" แล้วอ่านแถวแรก ๆ ของตารางผลลัพธ์
      จากนั้นแนะนำค่าที่มีอยู่จริงแทนค่าตัวอย่างในเอกสาร (เช่น Vessel, Voyage, Container No) — <b>อ่านอย่างเดียว ไม่บันทึกหรือแก้ข้อมูลในระบบ</b>
    </p>
    {#if !creds.has_credentials || !creds.has_base_url}
      <div class="tdp-warn">
        <QAIcon name="alert" size={14} /> <span>ยังค้นหาไม่ได้:
        {#if !creds.has_credentials}ยังไม่มีบัญชีทดสอบ — ใส่ Username / Password ของเว็บที่จะทดสอบในช่องด้านบนของ Phase 3 (ระบบบันทึกให้){/if}
        {#if !creds.has_base_url}{#if !creds.has_credentials} และ {/if}ยังไม่มี URL ของระบบทดสอบ — ตั้ง Target Site ของโปรเจกต์{/if}
        </span>
      </div>
    {:else}
      <div class="tdp-meta">ระบบที่ค้นหา: <code>{creds.base_url}</code></div>
    {/if}

    <div class="tdp-scroll">
    <table class="tdp-table tdp-menus">
      <colgroup><col class="c-check" /><col class="c-menu" /><col /><col class="c-need" /><col class="c-result" /><col class="c-actions" /></colgroup>
      <thead><tr><th></th><th>เมนู</th><th>เส้นทางที่จะคลิก</th><th class="tdp-center">ต้องหาข้อมูล</th><th>ผลค้นหาล่าสุด</th><th></th></tr></thead>
      <tbody>
        {#each menus as m (m.menu)}
          {@const live = menuState(m.menu)}
          <tr class:chosen={chosenMenus?.has(m.menu)}>
            <td><input type="checkbox" checked={chosenMenus?.has(m.menu)} on:change={() => toggleMenu(m.menu)} disabled={probing} aria-label="ค้นหาเมนู {m.menu}" /></td>
            <td><b>{m.menu}</b> <span class="tdp-dim">({m.cases} ข้อ)</span></td>
            <td>
              {#if m.path.length}
                <span class="tdp-path">{#each m.path as p, i}{#if i}<span class="tdp-sep">›</span>{/if}<span class="tdp-crumb" class:last={i === m.path.length - 1}>{p}</span>{/each}</span>
              {:else}<span class="tdp-dim">— ไม่พบในขั้นตอน —</span>{/if}
            </td>
            <td class="tdp-center">{#if m.needs_data}<span class="tdp-need" title="ข้อที่ยังต้องหาข้อมูลจริง">{m.needs_data} ข้อ</span>{:else}<span class="tdp-dim">—</span>{/if}</td>
            <td>
              {#if live && live.status !== 'done' && live.status !== 'error'}
                <span class="tdp-run">{live.status === 'running' ? '◌ กำลังค้นหา...' : (live.status === 'stopped' ? 'หยุด' : 'รอคิว')}</span>
              {:else if (live?.error || m.error) && !(live?.rows_found || m.rows_found)}
                <span class="tdp-bad" title={live?.error || m.error}>✕ {live?.error || m.error}</span>
              {:else if live?.rows_found || m.rows_found}
                <span class="tdp-ok">✓ {live?.rows_found || m.rows_found} แถว</span>
                <div class="tdp-dim">{when(m.probed_at)}</div>
                {#if m.rules?.length}<div class="tdp-rulecount" class:none={!m.rows_passing}>ผ่านกฎ {m.rows_passing}/{m.rows_found} แถว</div>{/if}
              {:else}
                <span class="tdp-dim">ยังไม่เคยค้นหา</span>
              {/if}
            </td>
            <td>
              {#if m.probed_at}
                <div class="tdp-actions">
                  <button type="button" class="tdp-chip" class:on={shotMenu === m.menu} disabled={shotBusy === m.menu} on:click={() => showShot(m.menu)}>
                    <QAIcon name="image" size={12} /> {shotBusy === m.menu ? 'กำลังโหลด...' : shotMenu === m.menu ? 'ซ่อนภาพ' : 'ภาพหน้าจอ'}</button>
                  {#if m.rows_found}
                    <button type="button" class="tdp-chip" class:on={openPool === m.menu} on:click={() => togglePool(m.menu)} disabled={poolLoading === m.menu}>
                      <QAIcon name="clipboard" size={12} /> {poolLoading === m.menu ? 'กำลังโหลด...' : openPool === m.menu ? 'ซ่อนข้อมูล' : 'ดูข้อมูล'}</button>
                    <button type="button" class="tdp-chip" class:on={rulesMenu === m.menu} on:click={() => editRules(m)}><QAIcon name="settings" size={12} /> {rulesMenu === m.menu ? 'ปิดกฎ' : `กฎคัดแถว${m.rules?.length ? ` (${m.rules.length})` : ''}`}</button>
                  {/if}
                </div>
              {/if}
            </td>
          </tr>
          {#if rulesMenu === m.menu}
            <tr class="tdp-detail"><td colspan="6">
              <div class="tdp-rules">
                <div class="tdp-dim">ใช้เฉพาะแถวที่ผ่าน<b>ทุก</b>กฎ เช่น วันที่เรือเข้า/ออกไม่เก่ากว่า 48 ชั่วโมง, สถานะเท่ากับ Draft, ท่าปลายทางไม่เท่ากับ THBKK</div>
                {#each ruleDraft as r, i}
                  <div class="tdp-rule">
                    <select bind:value={r.column} aria-label="คอลัมน์">
                      {#each m.columns || [] as c}<option value={c}>{c}</option>{/each}
                    </select>
                    <select bind:value={r.op} aria-label="เงื่อนไข">
                      {#each OP_ORDER.filter(op => ruleOps[op]) as op}<option value={op}>{ruleOps[op]}</option>{/each}
                    </select>
                    {#if r.op !== 'future'}
                      <input bind:value={r.value} type={r.op === 'not_older_than_hours' ? 'number' : 'text'} min="0"
                        placeholder={dateOps.has(r.op) ? 'ชั่วโมง เช่น 48' : 'ค่า'} aria-label="ค่าของกฎ" />
                    {/if}
                    <button type="button" class="tdp-link danger" on:click={() => removeRule(i)}>ลบ</button>
                  </div>
                {/each}
                <div class="tdp-bar">
                  <button type="button" class="tdp-link" on:click={() => addRule(m)}>+ เพิ่มกฎ</button>
                  <button type="button" class="tdp-btn" on:click={() => saveRules(m.menu)} disabled={savingRules}>
                    {savingRules ? 'กำลังบันทึก...' : 'บันทึกกฎ'}
                  </button>
                </div>
              </div>
            </td></tr>
          {/if}
          {#if shotMenu === m.menu && shotUrl}
            <tr class="tdp-detail"><td colspan="6">
              <div class="tdp-detail-head"><span><QAIcon name="image" size={13} /> หน้าจอ <b>{m.menu}</b> ตอนค้นหาข้อมูล</span>
                <button type="button" class="tdp-chip" on:click={closeShot}><QAIcon name="close" size={11} /> ปิด</button></div>
              <a href={shotUrl} target="_blank" rel="noopener"><img class="tdp-shot" src={shotUrl} alt="หน้าจอเมนู {m.menu} ตอนค้นหาข้อมูล" /></a>
            </td></tr>
          {/if}
          {#if openPool === m.menu && pools[m.menu]}
            {@const pool = pools[m.menu]}
            {@const cols = poolColumns(pool)}
            <tr class="tdp-detail"><td colspan="6">
              <div class="tdp-detail-head"><span><QAIcon name="clipboard" size={13} /> ข้อมูลจริงจาก <b>{m.menu}</b> · {pool.rows.length} แถว · {cols.length} คอลัมน์ <span class="tdp-dim">({when(pool.probed_at)})</span></span>
                <button type="button" class="tdp-chip" on:click={() => (openPool = '')}><QAIcon name="close" size={11} /> ปิด</button></div>
              <div class="tdp-pool">
                <table>
                  <thead><tr><th>#</th>{#each cols as c}<th>{c}</th>{/each}</tr></thead>
                  <tbody>
                    {#each pool.rows as r, i}
                      <tr><td class="tdp-num">{i + 1}</td>{#each cols as c}<td title={r[c] ?? ''}>{r[c] ?? ''}</td>{/each}</tr>
                    {/each}
                  </tbody>
                </table>
              </div>
            </td></tr>
          {/if}
        {/each}
      </tbody>
    </table>
    </div>

    <div class="tdp-bar">
      <button type="button" class="tdp-btn" on:click={startProbe}
        disabled={probing || starting || !chosenMenus?.size || !creds.has_credentials || !creds.has_base_url}>
        {#if probing}<span class="tdp-spin"></span> กำลังค้นหา {probeJob.phase === 'login' ? '(ล็อกอิน)' : probeJob.phase ? `(${probeJob.phase})` : ''}...
        {:else}<QAIcon name="search" size={13} /> ค้นหาข้อมูลจริง {chosenMenus?.size || 0} เมนู{/if}
      </button>
      {#if probeJob?.status === 'error'}<span class="tdp-bad">✕ {probeJob.error}</span>{/if}
    </div>

    <h5 class="tdp-sub"><QAIcon name="lightbulb" size={14} /> ข้อมูลจริงที่แนะนำ ({usableIds.length} ข้อ){#if blockedCount}<span class="tdp-dim"> · อีก {blockedCount} ข้อต้องใส่ข้อมูลเอง</span>{/if}</h5>
    {#if !suggIds.length}
      <p class="tdp-dim">ยังไม่มีคำแนะนำ — ค้นหาข้อมูลจริงก่อน หรือแก้ Test Data ของข้อที่ <span class="tdp-dot-warn" aria-label="ต้องหาข้อมูลจริง"></span> เองแล้วกด "✓ ข้อมูลนี้ใช้ได้จริง" ที่การ์ด</p>
    {:else}
      <div class="tdp-sugg">
        <table class="tdp-table">
          <thead><tr><th></th><th>Test Case</th><th>ค่าเดิมในเอกสาร</th><th>ค่าจริงที่จะใช้</th><th>จาก</th></tr></thead>
          <tbody>
            {#each suggIds as id (id)}
              {@const s = suggestions[id]}
              {@const blocked = s.actionable === false}
              <tr class:tdp-blocked={blocked}>
                <td><input type="checkbox" checked={!blocked && pickedSugg?.has(id)} disabled={blocked} on:change={() => toggleSugg(id)}
                  aria-label="ใช้ข้อมูลกับ {id}" title={blocked ? 'ไม่มีค่าใหม่ให้ใส่ — ใส่ข้อมูลเองที่การ์ด' : ''} /></td>
                <td><b>{id}</b></td>
                <td class:tdp-old={!blocked} class:tdp-dim={blocked}>{Object.entries(s.old).map(([k, v]) => `${k}: ${v}`).join(', ')}</td>
                <td class="tdp-new">
                  {#if blocked}
                    <div class="tdp-warn-text">ไม่มีค่าใหม่ให้ใส่ — ค่าที่พบตรงกับในเอกสารอยู่แล้ว</div>
                  {:else}
                    {Object.entries(s.values).map(([k, v]) => `${k}: ${v}`).join(', ')}
                  {/if}
                  {#if s.missing?.length}<div class="tdp-dim">ยังขาด: {s.missing.join(', ')}{#if s.missing_note} — {s.missing_note}{/if}</div>{/if}
                  {#if blocked}<div class="tdp-dim">ใส่ค่าที่มีอยู่จริงในระบบเองใน Test Data ของการ์ดข้อนี้ แล้วกด "✓ ข้อมูลนี้ใช้ได้จริง"</div>{/if}
                </td>
                <td class="tdp-dim">{s.menu} แถว {s.row}{#if s.rules}<div class="tdp-rulecount">ตามกฎ: {s.rules}</div>{/if}</td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
      <div class="tdp-bar">
        <button type="button" class="tdp-btn" on:click={applySuggestions} disabled={applying || !pickedSugg?.size}>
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
      <button type="button" class="tdp-btn" on:click={() => fileInput.click()} disabled={uploading}>
        <QAIcon name="upload" size={13} /> {uploading ? 'กำลังอัปโหลด...' : 'อัปโหลดไฟล์ทดสอบ'}
      </button>
      <span class="tdp-dim">ไม่เกิน 10 MB ต่อไฟล์ · ชื่อไฟล์ต้องตรงกับที่เขียนใน Test Data</span>
    </div>
    <h5 class="tdp-sub"><QAIcon name="flask" size={14} /> สร้างไฟล์ทดสอบจากแม่แบบ (Excel)</h5>
    <p class="tdp-desc">
      อัปโหลดแม่แบบนำเข้าของระบบที่ทดสอบ (.xlsx) แล้วให้ Spectra สร้างไฟล์ทดสอบจากแถวตัวอย่างในแม่แบบ — ข้อมูลครบ, ขาดช่องบังคับ, ค่าผิดรูปแบบ, เลขซ้ำ
      <b>ไฟล์จะถูกสร้างใหม่ด้วยเลขอ้างอิงใหม่ทุกครั้งก่อนรัน</b> จึงรันซ้ำได้โดยระบบไม่ปฏิเสธว่าเลขซ้ำ
    </p>
    {#if !templates.length}
      <p class="tdp-dim">ยังไม่มีแม่แบบ .xlsx — อัปโหลดแม่แบบด้านบนก่อน (ตั้งชื่อต่างจากไฟล์ที่จะสร้าง เช่น template-MMAN.xlsx)</p>
    {:else}
      <div class="tdp-recipe">
        <label>แม่แบบ
          <select value={tplName} on:change={(e) => loadTemplate(e.currentTarget.value)}>
            <option value="">— เลือกแม่แบบ —</option>
            {#each templates as f}<option value={f.name}>{f.name}</option>{/each}
          </select>
        </label>
        {#if tplLoading}<span class="tdp-dim">กำลังอ่านแม่แบบ...</span>{/if}
        {#if tplLayout}
          <div class="tdp-dim">ชีตหลัก <b>{tplLayout.main}</b> · เลขอ้างอิง <b>{tplLayout.key}</b>{#if tplLayout.children.length} · ชีตย่อย {tplLayout.children.join(', ')}{/if}</div>
          <label>ชื่อไฟล์ที่จะสร้าง <input bind:value={recipe.name} placeholder="เช่น MMAN-Import-Valid.xlsx" /></label>
          <label>ชนิด
            <select bind:value={recipe.variant} on:change={() => (recipe.column = '')}>
              {#each VARIANT_ORDER.filter(v => tplLayout.variants[v]) as v}<option value={v}>{tplLayout.variants[v]}</option>{/each}
            </select>
          </label>
          <label>จำนวนแถว <input type="number" min="1" max="200" bind:value={recipe.rows} /></label>
          <label>ขึ้นต้นเลขอ้างอิง <input bind:value={recipe.prefix} maxlength="6" /></label>
          {#if recipe.variant === 'missing' || recipe.variant === 'invalid'}
            <label>{recipe.variant === 'missing' ? 'คอลัมน์ที่เว้นว่าง' : 'คอลัมน์ตัวเลขที่ใส่ค่าผิด'}
              <select bind:value={recipe.column}>
                {#each tplLayout.columns.filter(c => c.name !== tplLayout.key && (recipe.variant === 'missing' || c.numeric)) as c}
                  <option value={c.name}>{c.name}</option>
                {/each}
              </select>
            </label>
          {/if}
          <label class="wide">แทนค่าในแถวตัวอย่าง (บรรทัดละ 1 ช่อง <code>คอลัมน์: ค่า</code>, เว้นค่าว่างเพื่อลบค่า)
            <textarea rows="3" bind:value={recipe.overridesText} placeholder={'Port of Discharge: THBKK — กรุงเทพ\nShipper Name: SPECTRA QA SHIPPER CO., LTD.'}></textarea>
          </label>
          <div class="tdp-bar">
            <button type="button" class="tdp-btn" on:click={makeFile} disabled={making || !recipe.name}>
              <QAIcon name="flask" size={13} /> {making ? 'กำลังสร้าง...' : 'สร้างไฟล์ทดสอบ'}
            </button>
          </div>
        {/if}
      </div>
    {/if}
    {#if recipes.length}
      <ul class="tdp-files">
        {#each recipes as r (r.name)}
          <li class="have"><QAIcon name="flask" size={13} /> <code>{r.name}</code>
            <span class="tdp-dim">{variantLabel(r.variant)} · จาก {r.template} · {r.rows} แถว{r.column ? ` · ${r.column}` : ''} · ล่าสุด {(r.last_keys || []).join(', ')} {when(r.made_at)}</span>
            <button type="button" class="tdp-link danger" on:click={() => removeRecipe(r.name)}>ลบสูตร</button></li>
        {/each}
      </ul>
    {/if}
    {#if files.length}
      <h5 class="tdp-sub">ไฟล์ที่อัปโหลดแล้ว</h5>
      <ul class="tdp-files">
        {#each files as f (f.name)}
          <li class="have"><QAIcon name="file" size={13} /> <code>{f.name}</code> <span class="tdp-dim">{kb(f.size)}</span>
            <button type="button" class="tdp-link danger" on:click={() => removeFile(f.name)}>ลบ</button></li>
        {/each}
      </ul>
    {/if}
  {/if}
</div>

<style>
  .tdp { border: 1px solid rgba(255, 255, 255, 0.08); border-radius: var(--radius-lg, 20px); padding: 16px 18px; margin: 12px 0;
    background: rgba(18, 20, 28, 0.72); box-shadow: 0 8px 32px rgba(0, 0, 0, 0.37); }
  .tdp-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .tdp-tabs { display: flex; gap: 6px; flex-wrap: wrap; }
  .tdp-tabs button { background: transparent; border: 1px solid rgba(255, 255, 255, 0.12); color: #cbd5e1; border-radius: var(--radius-md, 12px); padding: 7px 14px; cursor: pointer; font-size: 13px; display: inline-flex; align-items: center; gap: 6px; transition: background .15s, border-color .15s; }
  .tdp-tabs button:hover { border-color: rgba(129, 140, 248, 0.6); }
  .tdp-tabs button.active { background: rgba(99, 102, 241, 0.22); border-color: rgba(129, 140, 248, 0.7); color: #e0e7ff; font-weight: 600; }
  .tdp-count { margin-left: 4px; font-size: 11px; font-family: var(--font-en, 'Outfit', sans-serif); background: rgba(99, 102, 241, 0.4); border-radius: 20px; padding: 1px 8px; }
  .tdp-close { background: none; border: 1px solid transparent; color: var(--text-muted, #94a3b8); font-size: 15px; cursor: pointer; border-radius: var(--radius-sm, 8px); width: 30px; height: 30px; display: inline-flex; align-items: center; justify-content: center; }
  .tdp-close:hover { border-color: rgba(255, 255, 255, 0.2); color: var(--text-main, #f8fafc); }
  .tdp-desc { font-size: 12.5px; color: #a3b0c2; margin: 12px 0; line-height: 1.6; }
  .tdp-warn { background: rgba(245, 158, 11, 0.12); border: 1px solid rgba(245, 158, 11, 0.4); color: #fde68a; border-radius: var(--radius-sm, 8px); padding: 8px 10px; font-size: 12.5px; margin-bottom: 8px; display: flex; align-items: flex-start; gap: 7px; }
  .tdp-meta { font-size: 12px; color: #a3b0c2; margin-bottom: 8px; }
  .tdp-meta code { color: #c7d2fe; }

  /* Menu table: fixed columns so an opened detail row (data, screenshot) scrolls inside instead of widening the panel */
  .tdp-scroll { overflow-x: auto; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: var(--radius-md, 12px); }
  .tdp-table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
  .tdp-menus { table-layout: fixed; min-width: 760px; }
  .tdp-menus .c-check { width: 36px; } .tdp-menus .c-menu { width: 22%; } .tdp-menus .c-need { width: 92px; }
  .tdp-menus .c-result { width: 150px; } .tdp-menus .c-actions { width: 190px; }
  .tdp-table th { text-align: left; color: var(--text-muted, #94a3b8); font-weight: 600; font-size: 11.5px; letter-spacing: .02em; padding: 9px 8px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.1); background: rgba(10, 11, 18, 0.85); white-space: nowrap; }
  .tdp-table td { padding: 9px 8px; border-bottom: 1px solid rgba(255, 255, 255, 0.06); color: #e2e8f0; vertical-align: top; overflow-wrap: anywhere; }
  .tdp-menus > tbody > tr:not(.tdp-detail):hover { background: rgba(99, 102, 241, 0.06); }
  .tdp-menus tr.chosen td { background: rgba(99, 102, 241, 0.1); }
  .tdp-menus input[type=checkbox] { width: 15px; height: 15px; accent-color: #6366f1; cursor: pointer; }
  .tdp-center { text-align: center !important; }
  .tdp-path { display: inline-flex; flex-wrap: wrap; align-items: center; gap: 2px 4px; font-size: 12px; }
  .tdp-crumb { color: var(--text-muted, #94a3b8); } .tdp-crumb.last { color: #c7d2fe; font-weight: 600; }
  .tdp-sep { color: var(--text-dim, #8494aa); }
  .tdp-dim { color: var(--text-dim, #8494aa); font-size: 12px; }
  .tdp-need { display: inline-block; color: #fbbf24; font-weight: 600; font-family: var(--font-en, 'Outfit', sans-serif); background: rgba(251, 191, 36, 0.12); border: 1px solid rgba(251, 191, 36, 0.35); border-radius: 20px; padding: 1px 9px; font-size: 11.5px; }
  .tdp-ok { color: #4ade80; font-weight: 600; } .tdp-bad { color: #f87171; font-size: 12px; } .tdp-run { color: #22d3ee; }
  .tdp-actions { display: flex; flex-wrap: wrap; gap: 5px; }
  .tdp-chip { background: rgba(255, 255, 255, 0.05); border: 1px solid rgba(255, 255, 255, 0.12); color: #cbd5e1; border-radius: var(--radius-sm, 8px);
    padding: 3px 9px; font-size: 11.5px; cursor: pointer; white-space: nowrap; display: inline-flex; align-items: center; gap: 4px; transition: background .15s, border-color .15s, color .15s; }
  .tdp-chip:hover:not(:disabled) { border-color: rgba(129, 140, 248, 0.7); color: #e0e7ff; }
  .tdp-chip.on { background: rgba(99, 102, 241, 0.25); border-color: rgba(129, 140, 248, 0.8); color: #e0e7ff; }
  .tdp-chip:disabled { opacity: .6; cursor: wait; }
  .tdp-link { background: none; border: none; color: #93c5fd; cursor: pointer; font-size: 12px; text-decoration: underline; padding: 0 4px; }
  .tdp-link.danger { color: #fca5a5; }

  .tdp-detail > td { background: rgba(10, 11, 18, 0.6); }
  .tdp-detail-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 8px; font-size: 12.5px; color: #cbd5e1; }
  .tdp-detail-head > span { display: inline-flex; align-items: center; gap: 6px; }
  .tdp-dot-warn { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #f59e0b; vertical-align: middle; }
  .tdp-shot { display: block; max-width: 100%; max-height: 460px; border-radius: var(--radius-sm, 8px); border: 1px solid rgba(255, 255, 255, 0.14); cursor: zoom-in; }
  .tdp-pool { max-height: 300px; overflow: auto; border: 1px solid rgba(255, 255, 255, 0.1); border-radius: var(--radius-sm, 8px); }
  .tdp-pool table { border-collapse: collapse; font-size: 11.5px; width: max-content; min-width: 100%; }
  .tdp-pool th, .tdp-pool td { padding: 5px 10px; border-bottom: 1px solid rgba(255, 255, 255, 0.08); white-space: nowrap; text-align: left; max-width: 260px; overflow: hidden; text-overflow: ellipsis; }
  .tdp-pool th { position: sticky; top: 0; z-index: 1; background: #12141c; color: #a3b0c2; font-weight: 600; }
  .tdp-pool tbody tr:nth-child(even) td { background: rgba(255, 255, 255, 0.02); }
  .tdp-pool tbody tr:hover td { background: rgba(99, 102, 241, 0.1); }
  .tdp-num { color: var(--text-muted, #94a3b8); font-family: var(--font-en, 'Outfit', sans-serif); font-variant-numeric: tabular-nums; text-align: right !important; }

  .tdp-bar { display: flex; align-items: center; gap: 10px; margin: 12px 0; flex-wrap: wrap; }
  .tdp-btn { display: inline-flex; align-items: center; gap: 7px; background: linear-gradient(135deg, #6366f1, #a855f7); color: #fff; border: none;
    border-radius: var(--radius-md, 12px); padding: 8px 16px; font-size: 13px; font-weight: 600; cursor: pointer; box-shadow: 0 4px 15px rgba(99, 102, 241, 0.3);
    transition: transform .12s, box-shadow .12s, opacity .12s; }
  .tdp-btn:hover:not(:disabled) { transform: translateY(-1px); box-shadow: 0 8px 25px rgba(99, 102, 241, 0.45); }
  .tdp-btn:disabled { opacity: .45; cursor: not-allowed; box-shadow: none; }
  @media (prefers-reduced-motion: reduce) { .tdp-btn:hover:not(:disabled) { transform: none; } }
  .tdp-spin { width: 13px; height: 13px; border: 2px solid rgba(255, 255, 255, 0.35); border-top-color: #fff; border-radius: 50%; animation: tdp-spin .8s linear infinite; }
  @keyframes tdp-spin { to { transform: rotate(360deg); } }
  .tdp-sub { margin: 18px 0 8px; font-size: 13.5px; color: var(--text-main, #f8fafc); display: flex; align-items: center; gap: 6px; }
  .tdp-sugg { max-height: 320px; overflow: auto; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: var(--radius-md, 12px); }
  .tdp-old { color: var(--text-muted, #94a3b8); text-decoration: line-through; }
  .tdp-blocked td { opacity: 0.85; }
  .tdp-warn-text { color: #fcd34d; font-size: 12.5px; }
  .tdp-new { color: #bbf7d0; }
  .tdp-files { list-style: none; padding: 0; margin: 0; font-size: 12.5px; }
  .tdp-files li { display: flex; align-items: center; gap: 8px; padding: 4px 0; color: #fbbf24; flex-wrap: wrap; }
  .tdp-files li.have { color: #4ade80; }
  .tdp-files code { color: #e2e8f0; }
  .tdp-rulecount { font-size: 11.5px; color: #a5b4fc; }
  .tdp-rulecount.none { color: #f87171; }
  .tdp-rules { border: 1px dashed rgba(99, 102, 241, 0.45); border-radius: var(--radius-sm, 8px); padding: 10px 12px; display: flex; flex-direction: column; gap: 8px; }
  .tdp-rule { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
  .tdp-rule select, .tdp-rule input, .tdp-recipe select, .tdp-recipe input, .tdp-recipe textarea {
    background: #0a0b12; color: var(--text-main, #f8fafc); border: 1px solid rgba(255, 255, 255, 0.14); border-radius: var(--radius-sm, 8px); padding: 5px 8px; font-size: 12.5px; }
  .tdp-rule select:focus, .tdp-rule input:focus, .tdp-recipe select:focus, .tdp-recipe input:focus, .tdp-recipe textarea:focus {
    outline: none; border-color: var(--primary, #6366f1); box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.28); }
  .tdp-recipe { display: flex; flex-wrap: wrap; gap: 8px 14px; align-items: flex-end; font-size: 12.5px; color: #cbd5e1; margin-bottom: 8px; }
  .tdp-recipe label { display: flex; flex-direction: column; gap: 3px; }
  .tdp-recipe label.wide { flex-basis: 100%; }
  .tdp-recipe textarea { width: 100%; font-family: inherit; box-sizing: border-box; }
  .tdp-recipe > .tdp-dim, .tdp-recipe > .tdp-bar { flex-basis: 100%; }
</style>
