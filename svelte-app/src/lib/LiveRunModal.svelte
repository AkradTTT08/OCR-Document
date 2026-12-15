<script>
  // Phase 5 live run: runs the chosen spec files one test at a time and shows the page,
  // the steps of each test, the Test Case it came from and where an error happened.
  import { onMount, onDestroy, createEventDispatcher } from 'svelte';
  import { toast } from './toastStore.js';
  import { downloadWithAuth } from './authDownload.js';

  export let projectId;
  export let projectName = '';
  export let files = [];          // saved paths, e.g. "<project>/container_list_001_008.spec.ts"
  export let allFiles = false;    // run every spec of the project
  export let onlyReady = false;   // tests whose Test Data is not ready skip themselves
  export let title = '';

  const dispatch = createEventDispatcher();
  const POLL_MS = 700;

  let job = null;           // last status from the server
  let jobId = null;
  let startError = '';
  let pollTimer = null;
  let polling = false;
  let lastFrameVersion = 0;
  let liveUrl = '';         // object URL of the live screen
  let viewUrl = '';         // object URL of a chosen step / final screenshot
  let viewLabel = '';
  let followLive = true;
  let selectedIdx = null;
  let selectedStep = null;
  let stopping = false;
  let doneSent = false;

  const STATUS = {
    pending: { icon: '○', label: 'รอรัน', cls: 'muted' },
    running: { icon: '◌', label: 'กำลังรัน', cls: 'run' },
    passed: { icon: '✓', label: 'ผ่าน', cls: 'ok' },
    flaky: { icon: '✓', label: 'ผ่านหลังรันซ้ำ', cls: 'ok' },
    failed: { icon: '✕', label: 'ล้มเหลว', cls: 'bad' },
    skipped: { icon: '⤼', label: 'ถูกข้าม', cls: 'warn' },
    fixme: { icon: '⤼', label: 'fixme (ไม่ได้รัน)', cls: 'warn' },
    not_ready: { icon: '◇', label: 'ยังไม่มี Test Data จริง', cls: 'nodata' }
  };
  const st = (s) => STATUS[s] || { icon: '•', label: s || '-', cls: 'muted' };
  const q = () => `project_id=${encodeURIComponent(projectId)}`;

  $: tests = job?.state?.tests || [];
  $: total = job?.state?.total || tests.length;
  $: finished = tests.filter(t => !['pending', 'running'].includes(t.status)).length;
  $: running = job?.status === 'running';
  $: counts = tests.reduce((c, t) => { c[t.status] = (c[t.status] || 0) + 1; return c; }, {});
  $: currentIdx = job?.state?.current;
  $: if (followLive && currentIdx !== null && currentIdx !== undefined) selectedIdx = currentIdx;
  $: selected = selectedIdx !== null && selectedIdx !== undefined ? tests[selectedIdx] : null;
  $: tc = selected?.test_case || null;
  $: failedStep = selected?.error?.step ? selected.steps.find(s => s.n === selected.error.step) : null;

  async function fetchImageUrl(name) {
    const res = await fetch(`/api/agent/live-run/${jobId}/image/${encodeURIComponent(name)}?${q()}&t=${Date.now()}`);
    if (!res.ok) return '';
    return URL.createObjectURL(await res.blob());
  }

  async function refreshLiveFrame() {
    if (!job || !job.frame_version || job.frame_version === lastFrameVersion) return;
    lastFrameVersion = job.frame_version;
    const url = await fetchImageUrl('frame');
    if (url) { if (liveUrl) URL.revokeObjectURL(liveUrl); liveUrl = url; }
  }

  async function poll() {
    if (!jobId || polling) return;
    polling = true;
    try {
      const res = await fetch(`/api/agent/live-run/${jobId}?${q()}`);
      if (res.ok) {
        job = await res.json();
        if (running) await refreshLiveFrame();
        if (!running && !doneSent) finish();
      } else if (res.status === 404) {
        startError = 'ไม่พบการรันนี้แล้ว (backend อาจถูกรีสตาร์ท)';
        clearInterval(pollTimer);
      }
    } catch { /* try again next tick */ }
    polling = false;
  }

  function finish() {
    doneSent = true;
    clearInterval(pollTimer);
    pollTimer = null;
    followLive = false;
    // Land on the first failure, else keep the last test
    const firstFail = tests.findIndex(t => t.status === 'failed');
    if (firstFail >= 0) { selectedIdx = firstFail; showFinal(tests[firstFail]); }
    dispatch('done', {
      jobId, results: job.results || [], counts: job.counts || null, verdict: job.verdict || null,
      output: job.output || '', note: job.note || ''
    });
    const c = job.counts || {};
    toast(job.status === 'stopped' ? 'หยุดการรันแล้ว'
      : `รันเสร็จ: ผ่าน ${c.passed || 0} · ล้มเหลว ${c.failed || 0} · ถูกข้าม ${(c.skipped || 0) + (c.fixme || 0)}`
        + (c.not_ready ? ` · ยังไม่มี Test Data จริง ${c.not_ready}` : ''),
      c.failed ? 'error' : (c.executed ? 'success' : 'warning'), 6000);
  }

  async function start() {
    startError = '';
    try {
      const res = await fetch('/api/agent/live-run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ project_id: projectId, files, all_files: allFiles, only_ready: onlyReady })
      });
      const data = await res.json();
      if (res.status === 409 && data.running_job_id) {
        toast('มีการรันค้างอยู่ — แสดงการรันนั้นแทน', 'warning');
        jobId = data.running_job_id;
      } else if (!res.ok) {
        startError = data.error || 'เริ่มการรันไม่สำเร็จ';
        return;
      } else {
        job = data;
        jobId = data.job_id;
      }
      pollTimer = setInterval(poll, POLL_MS);
      poll();
    } catch {
      startError = 'เชื่อมต่อ backend ไม่ได้';
    }
  }

  async function stopRun() {
    if (!jobId || stopping) return;
    stopping = true;
    try { await fetch(`/api/agent/live-run/${jobId}/stop?${q()}`, { method: 'POST' }); } catch { /* polled */ }
  }

  async function downloadReport() {
    try {
      await downloadWithAuth(`/api/agent/live-run/${jobId}/report?${q()}&name=${encodeURIComponent(projectName)}`,
        'playwright-report.html');
    } catch (e) {
      toast(`ดาวน์โหลดรายงานไม่สำเร็จ: ${e.message}`, 'error');
    }
  }

  function clearView() {
    if (viewUrl) URL.revokeObjectURL(viewUrl);
    viewUrl = ''; viewLabel = ''; selectedStep = null;
  }

  function pickTest(i) {
    followLive = false;
    selectedIdx = i;
    clearView();
    const t = tests[i];
    if (t && !['pending', 'running'].includes(t.status)) showFinal(t);
  }

  async function showFinal(t) {
    clearView();
    const name = t?.screenshot || [...(t?.steps || [])].reverse().find(s => s.image)?.image;
    if (!name) return;
    const url = await fetchImageUrl(name);
    if (url) { viewUrl = url; viewLabel = t.status === 'failed' ? 'หน้าจอตอนเกิด Error' : 'หน้าจอเมื่อจบ test'; }
  }

  async function pickStep(s) {
    if (!s.image) return;
    followLive = false;
    const url = await fetchImageUrl(s.image);
    if (!url) return;
    if (viewUrl) URL.revokeObjectURL(viewUrl);
    viewUrl = url; selectedStep = s.n;
    viewLabel = `หลังขั้นตอนที่ ${s.n}: ${s.title}`;
  }

  function goLive() { followLive = true; clearView(); }

  // keep the newest step in view inside its own card while following the run (the screen stays put)
  function keepVisible(node, on) {
    const show = (v) => {
      const box = v && node.closest('.lr-steps-card');
      if (!box) return;
      const n = node.getBoundingClientRect(), b = box.getBoundingClientRect();
      if (n.bottom > b.bottom) box.scrollTop += n.bottom - b.bottom + 4;
      else if (n.top < b.top) box.scrollTop -= b.top - n.top + 4;
    };
    show(on);
    return { update: show };
  }

  function close() {
    if (running && !window.confirm('การรันยังไม่จบ ต้องการหยุดการรันและปิดหน้าต่างนี้หรือไม่?')) return;
    if (running) stopRun();
    dispatch('close');
  }

  function onKey(e) { if (e.key === 'Escape') close(); }

  const fmtSec = (ms) => `${((ms || 0) / 1000).toFixed(1)} s`;
  const asList = (v) => Array.isArray(v) ? v : (v ? String(v).split(/\n+/).filter(Boolean) : []);

  onMount(() => { start(); window.addEventListener('keydown', onKey); });
  onDestroy(() => {
    clearInterval(pollTimer);
    window.removeEventListener('keydown', onKey);
    if (liveUrl) URL.revokeObjectURL(liveUrl);
    if (viewUrl) URL.revokeObjectURL(viewUrl);
  });
</script>

<div class="lr-backdrop" role="presentation">
  <div class="lr-modal" role="dialog" aria-modal="true" aria-label="รันทดสอบแบบเห็นหน้าจอ">
    <header class="lr-head">
      <div class="lr-title">
        <strong>▶ รันทดสอบแบบเห็นหน้าจอ</strong>
        <span class="lr-sub">{title || (allFiles ? 'ทุกไฟล์ของโปรเจกต์' : files.map(f => f.split('/').pop()).join(', '))}</span>
      </div>
      <div class="lr-progress" aria-label="ความคืบหน้า">
        <div class="lr-bar"><div style="width: {total ? (finished / total) * 100 : 0}%"></div></div>
        <span>{finished}/{total || '?'} test</span>
      </div>
      <div class="lr-chips">
        <span class="chip ok">✓ {(counts.passed || 0) + (counts.flaky || 0)}</span>
        <span class="chip bad">✕ {counts.failed || 0}</span>
        <span class="chip warn">⤼ {(counts.skipped || 0) + (counts.fixme || 0)}</span>
        {#if onlyReady || counts.not_ready}<span class="chip nodata" title="ข้ามเพราะ Test Data ยังไม่พร้อม (ดูใน Phase 3)">◇ {counts.not_ready || 0}</span>{/if}
      </div>
      <div class="lr-actions">
        {#if running}
          <button type="button" class="lr-btn danger" on:click={stopRun} disabled={stopping}>{stopping ? 'กำลังหยุด...' : '⏹ หยุด'}</button>
        {/if}
        <button type="button" class="lr-btn" on:click={downloadReport} disabled={!jobId || running}>📄 ดาวน์โหลดรายงาน</button>
        <button type="button" class="lr-btn ghost" on:click={close} aria-label="ปิด">✕</button>
      </div>
    </header>

    {#if startError}
      <div class="lr-start-error">{startError}</div>
    {:else}
      <div class="lr-body">
        <aside class="lr-list">
          {#if !tests.length}
            <div class="lr-empty">{running || !job ? 'กำลังเตรียมเบราว์เซอร์และอ่านรายการ test...' : 'ไม่พบ test ในไฟล์ที่เลือก'}</div>
          {/if}
          {#each tests as t (t.idx)}
            <button type="button" class="lr-item {st(t.status).cls}" class:active={t.idx === selectedIdx} on:click={() => pickTest(t.idx)}>
              <span class="lr-ico">{st(t.status).icon}</span>
              <span class="lr-item-text">
                <span class="lr-tc">{t.tc_id || 'ไม่มีรหัส TC'}</span>
                <span class="lr-item-title">{t.test_case?.title || t.title.replace(/^[^:]*:\s*/, '')}</span>
              </span>
              <span class="lr-dur">{t.status === 'running' ? '…' : (t.duration_ms ? fmtSec(t.duration_ms) : '')}</span>
            </button>
          {/each}
        </aside>

        <section class="lr-main">
          <div class="lr-screen">
            <div class="lr-screen-bar">
              {#if viewUrl}
                <span class="lr-screen-label">🖼 {viewLabel}</span>
                {#if running}<button type="button" class="lr-link" on:click={goLive}>กลับไปดูสด</button>{/if}
              {:else if running}
                <span class="lr-live-dot"></span><span class="lr-screen-label">สด — {selected ? `${selected.tc_id || ''} ${selected.steps?.length ? '· ขั้นตอนที่ ' + selected.steps.length + ': ' + selected.steps[selected.steps.length - 1].title : ''}` : 'กำลังเริ่ม'}</span>
                {#if !followLive}<button type="button" class="lr-link" on:click={goLive}>ติดตาม test ที่กำลังรัน</button>{/if}
              {:else}
                <span class="lr-screen-label">เลือก test หรือขั้นตอนเพื่อดูหน้าจอ</span>
              {/if}
            </div>
            <div class="lr-screen-view">
              {#if viewUrl}
                <img src={viewUrl} alt={viewLabel} />
              {:else if liveUrl && running}
                <img src={liveUrl} alt="หน้าเว็บขณะรัน" />
              {:else}
                <div class="lr-screen-empty">
                  {#if selected?.status === 'not_ready'}
                    ยังไม่ได้รัน เพราะ Test Data ยังไม่พร้อม — เตรียมข้อมูลใน Phase 3 แล้วรันใหม่
                  {:else if selected?.status === 'skipped' || selected?.status === 'fixme'}
                    test นี้ไม่ได้เปิดหน้าเว็บ — {selected.reason || 'ถูกข้าม'}
                  {:else if running}
                    รอหน้าเว็บแรก...
                  {:else}
                    ไม่มีภาพหน้าจอ
                  {/if}
                </div>
              {/if}
            </div>
          </div>

          {#if selected}
            <div class="lr-detail">
              <div class="lr-card">
                <div class="lr-card-title">📋 มาจาก Test Case</div>
                {#if tc}
                  <div class="lr-tc-head"><b>{tc.tc_id}</b> {tc.title}</div>
                  <div class="lr-meta">
                    {#if tc.req_code}Requirement: <b>{tc.req_code}</b>{/if}
                    {#if tc.module} · เมนู {tc.module}{/if}
                    {#if tc.type} · {tc.type}{/if}
                  </div>
                  {#if asList(tc.test_steps).length}
                    <ol class="lr-tc-steps">{#each asList(tc.test_steps) as s}<li>{s}</li>{/each}</ol>
                  {/if}
                  {#if tc.test_data}<div class="lr-meta">Test Data: {tc.test_data}</div>{/if}
                  {#if tc.expected_result}<div class="lr-expected">Expected: {tc.expected_result}</div>{/if}
                {:else}
                  <div class="lr-meta">{selected.tc_id ? `ไม่พบ ${selected.tc_id} ในรายการ Test Case ของโปรเจกต์` : 'ชื่อ test ไม่มีรหัส Test Case นำหน้า'}</div>
                {/if}
                <div class="lr-file">📄 {selected.file}:{selected.line}</div>
              </div>

              <div class="lr-card lr-steps-card">
                <div class="lr-card-title">
                  🧭 ขั้นตอนใน Script
                  <span class="lr-badge {st(selected.status).cls}">{st(selected.status).icon} {st(selected.status).label}</span>
                </div>
                {#if selected.error}
                  <div class="lr-error">
                    <div class="lr-error-title">✕ Error ที่เกิดขึ้น</div>
                    {#if selected.error.location}
                      <div>ตำแหน่ง: <code>{selected.error.location.file}:{selected.error.location.line}</code></div>
                    {/if}
                    {#if failedStep}<div>ที่ขั้นตอนที่ {failedStep.n}: <code>{failedStep.title}</code></div>{/if}
                    <pre class="lr-error-msg">{selected.error.message}</pre>
                    {#if selected.error.snippet}<pre class="lr-snippet">{selected.error.snippet}</pre>{/if}
                  </div>
                {:else if selected.reason && selected.status === 'not_ready'}
                  <div class="lr-nodata">◇ ยังไม่มี Test Data จริง: {selected.reason}</div>
                {:else if selected.reason && (selected.status === 'skipped' || selected.status === 'fixme')}
                  <div class="lr-skip">⤼ {selected.reason}</div>
                {/if}
                {#if selected.steps?.length}
                  <ol class="lr-steps">
                    {#each selected.steps as s, i (s.n)}
                      <li class={s.status} class:picked={s.n === selectedStep}
                          use:keepVisible={running && followLive && i === selected.steps.length - 1}>
                        <button type="button" on:click={() => pickStep(s)} disabled={!s.image} title={s.image ? 'ดูหน้าจอหลังขั้นตอนนี้' : ''}>
                          <span class="lr-step-ico">{s.status === 'failed' ? '✕' : (s.status === 'running' ? '◌' : '✓')}</span>
                          {#if s.hook}<span class="lr-hook">{s.hook.replace(' hook', '')}</span>{/if}
                          <span class="lr-step-title">{s.title}</span>
                          <span class="lr-step-loc">{s.location ? `:${s.location.line}` : ''} · {s.duration_ms || 0} ms</span>
                        </button>
                        {#if s.error}<div class="lr-step-err">{s.error.split('\n')[0]}</div>{/if}
                      </li>
                    {/each}
                  </ol>
                {:else if selected.status === 'pending'}
                  <div class="lr-meta">ยังไม่ถึงคิว</div>
                {/if}
              </div>
            </div>
          {/if}
        </section>
      </div>
      {#if job && !running && job.note}<div class="lr-note">{job.note}</div>{/if}
    {/if}
  </div>
</div>

<style>
  .lr-backdrop { position: fixed; inset: 0; z-index: 1200; background: rgba(2, 6, 23, 0.72); backdrop-filter: blur(3px); display: flex; align-items: center; justify-content: center; }
  .lr-modal { width: min(1500px, 96vw); height: 92vh; display: flex; flex-direction: column; background: #0b1120; border: 1px solid rgba(148, 163, 184, 0.22); border-radius: 14px; box-shadow: 0 30px 80px rgba(0, 0, 0, 0.55); overflow: hidden; color: #e2e8f0; }
  .lr-head { display: flex; align-items: center; gap: 16px; padding: 12px 16px; border-bottom: 1px solid rgba(148, 163, 184, 0.16); flex-wrap: wrap; }
  .lr-title { display: flex; flex-direction: column; min-width: 220px; flex: 1; }
  .lr-title strong { font-size: 15px; color: #f8fafc; }
  .lr-sub { font-size: 12px; color: #94a3b8; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 520px; }
  .lr-progress { display: flex; align-items: center; gap: 8px; font-size: 12.5px; color: #cbd5e1; }
  .lr-bar { width: 180px; height: 7px; border-radius: 99px; background: rgba(148, 163, 184, 0.2); overflow: hidden; }
  .lr-bar div { height: 100%; background: linear-gradient(90deg, #6366f1, #22d3ee); transition: width 0.3s; }
  .lr-chips { display: flex; gap: 6px; }
  .chip { font-size: 12px; padding: 2px 9px; border-radius: 99px; font-weight: 600; }
  .chip.ok { background: rgba(34, 197, 94, 0.15); color: #4ade80; }
  .chip.bad { background: rgba(239, 68, 68, 0.15); color: #f87171; }
  .chip.warn { background: rgba(245, 158, 11, 0.15); color: #fbbf24; }
  .chip.nodata { background: rgba(129, 140, 248, 0.15); color: #a5b4fc; }
  .lr-item.nodata .lr-ico { color: #a5b4fc; }
  .lr-badge.nodata { color: #a5b4fc; }
  .lr-nodata { background: rgba(129, 140, 248, 0.1); color: #c7d2fe; border-radius: 8px; padding: 7px 10px; font-size: 12.5px; margin-bottom: 8px; }
  .lr-actions { display: flex; gap: 8px; }
  .lr-btn { background: rgba(99, 102, 241, 0.18); color: #e0e7ff; border: 1px solid rgba(99, 102, 241, 0.45); border-radius: 8px; padding: 6px 12px; font-size: 13px; cursor: pointer; }
  .lr-btn:disabled { opacity: 0.45; cursor: not-allowed; }
  .lr-btn.danger { background: rgba(239, 68, 68, 0.15); border-color: rgba(239, 68, 68, 0.5); color: #fecaca; }
  .lr-btn.ghost { background: transparent; border-color: rgba(148, 163, 184, 0.3); }
  .lr-start-error { margin: 24px; padding: 14px 16px; border-radius: 10px; background: rgba(239, 68, 68, 0.12); color: #fecaca; }
  .lr-body { flex: 1; display: grid; grid-template-columns: 320px 1fr; min-height: 0; }
  .lr-list { border-right: 1px solid rgba(148, 163, 184, 0.14); overflow-y: auto; padding: 8px; }
  .lr-empty { color: #94a3b8; font-size: 13px; padding: 12px; }
  .lr-item { width: 100%; display: flex; align-items: flex-start; gap: 8px; text-align: left; background: transparent; border: 1px solid transparent; border-radius: 8px; padding: 7px 8px; color: inherit; cursor: pointer; }
  .lr-item:hover { background: rgba(148, 163, 184, 0.08); }
  .lr-item.active { background: rgba(99, 102, 241, 0.16); border-color: rgba(99, 102, 241, 0.45); }
  .lr-ico { width: 16px; font-weight: 700; }
  .lr-item.ok .lr-ico { color: #4ade80; } .lr-item.bad .lr-ico { color: #f87171; } .lr-item.warn .lr-ico { color: #fbbf24; }
  .lr-item.run .lr-ico { color: #22d3ee; animation: lr-spin 1s linear infinite; display: inline-block; }
  .lr-item.muted { opacity: 0.6; }
  .lr-item-text { flex: 1; display: flex; flex-direction: column; min-width: 0; }
  .lr-tc { font-size: 11.5px; font-weight: 700; color: #a5b4fc; }
  .lr-item-title { font-size: 12.5px; color: #e2e8f0; line-height: 1.35; display: -webkit-box; -webkit-line-clamp: 2; line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
  .lr-dur { font-size: 11px; color: #64748b; white-space: nowrap; }
  /* the screen stays in place; long Test Case / step lists scroll inside their own card */
  .lr-main { overflow: hidden; padding: 12px 14px; display: flex; flex-direction: column; gap: 12px; min-width: 0; min-height: 0; }
  .lr-screen { flex: none; border: 1px solid rgba(148, 163, 184, 0.18); border-radius: 10px; overflow: hidden; background: #020617; }
  .lr-screen-bar { display: flex; align-items: center; gap: 8px; padding: 6px 10px; font-size: 12.5px; color: #cbd5e1; border-bottom: 1px solid rgba(148, 163, 184, 0.12); min-height: 30px; }
  .lr-screen-label { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .lr-live-dot { width: 9px; height: 9px; border-radius: 50%; background: #ef4444; box-shadow: 0 0 8px #ef4444; animation: lr-pulse 1.2s ease-in-out infinite; }
  .lr-link { background: none; border: none; color: #93c5fd; cursor: pointer; font-size: 12.5px; text-decoration: underline; }
  .lr-screen-view { height: 42vh; display: flex; align-items: center; justify-content: center; }
  .lr-screen-view img { max-width: 100%; max-height: 100%; object-fit: contain; }
  .lr-screen-empty { color: #64748b; font-size: 13px; padding: 20px; text-align: center; }
  .lr-detail { flex: 1; min-height: 0; display: grid; grid-template-columns: minmax(260px, 0.9fr) 1.4fr; grid-template-rows: minmax(0, 1fr); gap: 12px; }
  .lr-card { border: 1px solid rgba(148, 163, 184, 0.16); border-radius: 10px; padding: 0 12px 10px; background: #0f172a; min-width: 0; min-height: 0; overflow-y: auto; }
  .lr-card-title { position: sticky; top: 0; z-index: 1; background: #0f172a; padding: 10px 0 6px; font-size: 13px; font-weight: 700; color: #f8fafc; margin-bottom: 0; display: flex; align-items: center; gap: 8px; }
  .lr-badge { font-size: 11.5px; padding: 1px 8px; border-radius: 99px; font-weight: 600; background: rgba(148, 163, 184, 0.18); }
  .lr-badge.ok { color: #4ade80; } .lr-badge.bad { color: #f87171; } .lr-badge.warn { color: #fbbf24; } .lr-badge.run { color: #22d3ee; }
  .lr-tc-head { font-size: 13.5px; color: #e2e8f0; }
  .lr-tc-head b { color: #a5b4fc; }
  .lr-meta { font-size: 12.5px; color: #94a3b8; margin-top: 4px; }
  .lr-tc-steps { margin: 6px 0 0 18px; padding: 0; font-size: 12.5px; color: #cbd5e1; }
  .lr-expected { margin-top: 6px; font-size: 12.5px; color: #bbf7d0; background: rgba(34, 197, 94, 0.08); border-radius: 6px; padding: 5px 8px; }
  .lr-file { margin-top: 8px; font-size: 11.5px; color: #64748b; font-family: Consolas, monospace; word-break: break-all; }
  .lr-error { background: rgba(239, 68, 68, 0.1); border: 1px solid rgba(239, 68, 68, 0.4); border-radius: 8px; padding: 8px 10px; font-size: 12.5px; margin-bottom: 8px; }
  .lr-error-title { color: #fca5a5; font-weight: 700; margin-bottom: 4px; }
  .lr-error code { color: #fecaca; }
  .lr-error-msg { white-space: pre-wrap; margin: 6px 0 0; font-size: 12px; color: #fecaca; max-height: 140px; overflow: auto; }
  .lr-snippet { margin: 6px 0 0; padding: 8px; background: #020617; border-radius: 6px; font-size: 12px; color: #e2e8f0; overflow-x: auto; }
  .lr-skip { background: rgba(245, 158, 11, 0.1); color: #fde68a; border-radius: 8px; padding: 7px 10px; font-size: 12.5px; margin-bottom: 8px; }
  .lr-steps { list-style: none; margin: 0; padding: 0; }
  .lr-steps li { border-radius: 6px; }
  .lr-steps li button { width: 100%; display: flex; align-items: center; gap: 6px; background: none; border: none; color: inherit; text-align: left; padding: 4px 6px; cursor: pointer; font-size: 12.5px; border-radius: 6px; }
  .lr-steps li button:disabled { cursor: default; }
  .lr-steps li button:not(:disabled):hover { background: rgba(148, 163, 184, 0.1); }
  .lr-steps li.picked button { background: rgba(99, 102, 241, 0.2); }
  .lr-steps li.failed .lr-step-title { color: #f87171; font-weight: 700; }
  .lr-step-ico { width: 14px; color: #4ade80; }
  .lr-steps li.failed .lr-step-ico { color: #f87171; }
  .lr-steps li.running .lr-step-ico { color: #22d3ee; }
  .lr-hook { font-size: 10.5px; background: rgba(99, 102, 241, 0.25); color: #c7d2fe; border-radius: 4px; padding: 0 5px; white-space: nowrap; }
  .lr-step-title { flex: 1; font-family: Consolas, monospace; font-size: 12px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .lr-step-loc { font-size: 11px; color: #64748b; white-space: nowrap; }
  .lr-step-err { margin: 0 0 4px 26px; font-size: 11.5px; color: #fca5a5; }
  .lr-note { padding: 6px 16px; font-size: 12.5px; color: #fbbf24; border-top: 1px solid rgba(148, 163, 184, 0.14); }
  @keyframes lr-spin { to { transform: rotate(360deg); } }
  @keyframes lr-pulse { 50% { opacity: 0.35; } }
  @media (max-width: 1000px) {
    .lr-body { grid-template-columns: 1fr; }
    .lr-list { max-height: 28vh; border-right: none; border-bottom: 1px solid rgba(148, 163, 184, 0.14); }
    .lr-detail { grid-template-columns: 1fr; }
    /* narrow: the page scrolls, the screen sticks to the top so it never leaves view */
    .lr-main { overflow-y: auto; }
    .lr-screen { position: sticky; top: -12px; z-index: 2; }
    .lr-screen-view { height: 32vh; }
    .lr-detail { flex: none; grid-template-rows: none; }
    .lr-card { overflow: visible; }
  }
</style>
