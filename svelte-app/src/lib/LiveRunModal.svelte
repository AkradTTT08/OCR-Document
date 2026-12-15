<script>
  // Phase 5 live run: runs the chosen spec files one test at a time and shows the page,
  // the steps of each test, the Test Case it came from and where an error happened.
  import { onMount, onDestroy, createEventDispatcher } from 'svelte';
  import { toast, customConfirm } from './toastStore.js';
  import { downloadWithAuth } from './authDownload.js';
  import RunSummaryModal from './RunSummaryModal.svelte';
  import RunHistoryModal from './RunHistoryModal.svelte';
  import QAIcon from './QAIcon.svelte';
  import { trapFocus, CAUSE_ICON } from './focusTrap.js';

  export let projectId;
  export let projectName = '';
  export let files = [];          // saved paths, e.g. "<project>/container_list_001_008.spec.ts"
  export let allFiles = false;    // run every spec of the project
  export let onlyReady = false;   // tests whose Test Data is not ready skip themselves
  export let tcIds = null;        // run only these Test Cases of the files (null = every test)
  export let title = '';
  export let resumeJobId = null;  // continue a paused run (its next part) instead of starting a new one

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
  let skipping = false;
  let pauseBusy = false;
  let resuming = false;
  let now = Date.now();
  let clock = null;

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
  $: paused = job?.status === 'paused';
  $: pauseRequested = !!job?.pause_requested;
  // how long the running test has waited in its current step (a stuck test shows here first)
  $: runningTest = tests.find(t => t.status === 'running') || null;
  $: waitingStep = runningTest ? [...(runningTest.steps || [])].reverse().find(s => s.status === 'running') : null;
  $: waitSec = waitingStep?.started ? Math.max(0, Math.round((now - waitingStep.started) / 1000)) : 0;
  // file and Test Case progress (a test is finished once it is no longer pending or running)
  const isDone = (t) => !['pending', 'running'].includes(t.status);
  $: fileStats = (() => {
    const order = [], byFile = new Map();
    for (const t of tests) {
      const f = t.file || '';
      if (!byFile.has(f)) { byFile.set(f, []); order.push(f); }
      byFile.get(f).push(t);
    }
    return { order, done: order.filter(f => byFile.get(f).every(isDone)).length };
  })();
  $: fileTotal = fileStats.order.length || (allFiles ? 0 : files.length);
  $: currentFile = (tests.find(t => t.status === 'running') || (currentIdx != null ? tests[currentIdx] : null))?.file || '';
  $: currentFileNo = currentFile ? fileStats.order.indexOf(currentFile) + 1 : fileStats.done;
  $: tcStats = (() => {
    const byTc = new Map();
    for (const t of tests) {
      if (!t.tc_id) continue;
      byTc.set(t.tc_id, (byTc.get(t.tc_id) ?? true) && isDone(t));
    }
    return { total: byTc.size, done: [...byTc.values()].filter(Boolean).length };
  })();
  $: counts = tests.reduce((c, t) => { c[t.status] = (c[t.status] || 0) + 1; return c; }, {});
  $: currentIdx = job?.state?.current;
  $: if (followLive && currentIdx !== null && currentIdx !== undefined) selectedIdx = currentIdx;
  $: selected = selectedIdx !== null && selectedIdx !== undefined ? tests[selectedIdx] : null;
  $: tc = selected?.test_case || null;
  // A step that timed out or threw but the script carried on (e.g. "is the login form showing?" checks,
  // waits that retry): not an error of the test or of the system, so it is shown apart from failures.
  function isHandled(t, s, i) {
    if (s.status !== 'failed') return false;
    if (t.error?.step) return s.n !== t.error.step;
    if (t.status === 'passed' || t.status === 'flaky') return true;
    return i < (t.steps?.length || 0) - 1;
  }
  function handledWhy(s) {
    const file = s.location?.file || '';
    if (/spectra_auth\.ts$/.test(file) && /Wait for selector/i.test(s.title)) return 'สคริปต์ตรวจว่ายังต้อง login ไหม (หน้า login ไม่ขึ้น = login อยู่แล้ว) แล้วทำต่อ';
    if (/wait|timeout/i.test(s.title)) return 'สคริปต์รอแล้วไม่พบ จึงลองวิธีอื่น/ลองใหม่ต่อเอง';
    return 'สคริปต์จัดการกรณีนี้แล้วทำต่อ';
  }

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

  // Live screen as a stream: the backend sends each new frame as it is captured (4-byte length +
  // JPEG), read here with fetch so the login header goes along, and drawn on a canvas. Polling the
  // picture (refreshLiveFrame) is only the fallback when the stream cannot be opened.
  let liveCanvas;
  let streamCtl = null;
  let streamOk = false;
  let streamFailures = 0;
  let pendingFrame = null;
  let drawing = false;

  async function drawLatest() {
    drawing = true;
    while (pendingFrame) {
      const bytes = pendingFrame;
      pendingFrame = null;            // frames that arrive meanwhile replace each other: always the newest
      try {
        const bmp = await createImageBitmap(new Blob([bytes], { type: 'image/jpeg' }));
        if (liveCanvas) {
          if (liveCanvas.width !== bmp.width || liveCanvas.height !== bmp.height) {
            liveCanvas.width = bmp.width;
            liveCanvas.height = bmp.height;
          }
          liveCanvas.getContext('2d').drawImage(bmp, 0, 0);
          streamOk = true;
        }
        bmp.close();
      } catch { /* a bad frame is skipped */ }
    }
    drawing = false;
  }

  async function startStream() {
    if (streamCtl || !jobId || streamFailures >= 3) return;
    const ctl = new AbortController();
    streamCtl = ctl;
    let got = false;
    // the server sends at least a keep-alive every 10 s: nothing for 30 s means the connection is gone
    let lastByte = Date.now();
    const watchdog = setInterval(() => { if (Date.now() - lastByte > 30000) ctl.abort(); }, 5000);
    try {
      const res = await fetch(`/api/agent/live-run/${jobId}/stream?${q()}`, { signal: ctl.signal });
      if (!res.ok || !res.body) throw new Error('no stream');
      const reader = res.body.getReader();
      let buf = new Uint8Array(0);
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        lastByte = Date.now();
        const joined = new Uint8Array(buf.length + value.length);
        joined.set(buf);
        joined.set(value, buf.length);
        buf = joined;
        while (buf.length >= 4) {
          const n = ((buf[0] << 24) | (buf[1] << 16) | (buf[2] << 8) | buf[3]) >>> 0;
          if (buf.length < 4 + n) break;
          if (n) {
            got = true;
            pendingFrame = buf.slice(4, 4 + n);
            if (!drawing) drawLatest();
          }
          buf = buf.slice(4 + n);
        }
      }
    } catch { /* closed or not available: polling takes over */ }
    clearInterval(watchdog);
    if (!got && !ctl.signal.aborted) streamFailures += 1;
    if (streamCtl === ctl) streamCtl = null;
    streamOk = false;
  }

  function stopStream() {
    if (streamCtl) streamCtl.abort();
    streamCtl = null;
    streamOk = false;
  }

  // Light polls: finished tests come without their steps (a whole-project run is several MB in full);
  // the running test and the one on screen come in full. A poll that hangs is given up after 15 s.
  async function poll() {
    if (!jobId || polling) return;
    polling = true;
    const ctl = new AbortController();
    const timer = setTimeout(() => ctl.abort(), 15000);
    try {
      const detail = selectedIdx !== null && selectedIdx !== undefined ? `&detail=${selectedIdx}` : '';
      const res = await fetch(`/api/agent/live-run/${jobId}?${q()}&light=1${detail}`, { signal: ctl.signal });
      if (res.ok) {
        job = await res.json();
        if (running) {
          startStream();
          if (!streamOk) await refreshLiveFrame();
        }
        if (!running && !doneSent) finish();
      } else if (res.status === 404) {
        startError = 'ไม่พบการรันนี้แล้ว (backend อาจถูกรีสตาร์ท)';
        clearInterval(pollTimer);
      }
    } catch { /* try again next tick */ }
    clearTimeout(timer);
    polling = false;
  }
  // a finished test picked from the list: fetch its steps (also after the run has ended)
  $: if (selected && !selected.steps?.length && selected.steps_n) poll();

  let showSummary = false;
  let showHistory = false;
  function runDuration() {
    const a = Date.parse(job?.started_at || ''), b = Date.parse(job?.finished_at || '');
    if (!a || !b || b < a) return '';
    const sec = Math.round((b - a) / 1000);
    return sec >= 3600 ? `${Math.floor(sec / 3600)} ชม. ${Math.round((sec % 3600) / 60)} นาที`
      : sec >= 60 ? `${Math.floor(sec / 60)} นาที ${sec % 60} วิ` : `${sec} วิ`;
  }

  function finish() {
    doneSent = true;
    if (job?.status === 'paused') {
      // the rest can be run later: keep the window, offer "resume"
      stopStream();
      clearInterval(pollTimer);
      pollTimer = null;
      followLive = false;
      dispatch('paused', { jobId });
      toast(`พักการรันแล้ว — ${job.note || ''}`, 'info', 6000);
      return;
    }
    showSummary = job?.status === 'done' || job?.status === 'stopped';
    stopStream();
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
      const res = resumeJobId
        ? await fetch(`/api/agent/live-run/${resumeJobId}/resume?${q()}`, {
          method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' })
        : await fetch('/api/agent/live-run', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ project_id: projectId, files, all_files: allFiles, only_ready: onlyReady,
            ...(Array.isArray(tcIds) ? { tc_ids: tcIds } : {}) })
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

  // give up on the test that is running (stuck): the run goes on with the next one
  async function skipCurrent() {
    if (!jobId || skipping || !runningTest) return;
    skipping = true;
    try {
      const res = await fetch(`/api/agent/live-run/${jobId}/skip?${q()}`, { method: 'POST' });
      const data = await res.json().catch(() => ({}));
      if (res.ok) toast(`ข้าม ${data.skipped?.tc_id || 'test นี้'} แล้ว — รันข้อถัดไปต่อ`, 'info');
      else toast(data.error || 'ข้ามไม่สำเร็จ', 'warning');
    } catch {
      toast('เชื่อมต่อ backend ไม่ได้', 'error');
    } finally {
      setTimeout(() => (skipping = false), 2500);
    }
  }

  // pause once the running test is finished (or take that back)
  async function togglePause() {
    if (!jobId || pauseBusy) return;
    pauseBusy = true;
    try {
      const res = await fetch(`/api/agent/live-run/${jobId}/pause?${q()}`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ cancel: pauseRequested })
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) toast(data.error || 'สั่งพักไม่สำเร็จ', 'warning');
      else {
        toast(pauseRequested ? 'ยกเลิกการพักแล้ว — รันต่อทุกข้อ' : 'จะพักการรันเมื่อ test ที่กำลังรันจบ', 'info');
        poll();
      }
    } catch {
      toast('เชื่อมต่อ backend ไม่ได้', 'error');
    } finally {
      pauseBusy = false;
    }
  }

  async function resumeRun() {
    if (!jobId || resuming) return;
    resuming = true;
    try {
      const res = await fetch(`/api/agent/live-run/${jobId}/resume?${q()}`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) { toast(data.error || 'รันต่อไม่สำเร็จ', 'warning'); return; }
      job = data;
      doneSent = false;
      stopping = false;
      followLive = true;
      streamFailures = 0;
      clearView();
      dispatch('resumed', { jobId });
      clearInterval(pollTimer);
      pollTimer = setInterval(poll, POLL_MS);
      poll();
    } catch {
      toast('เชื่อมต่อ backend ไม่ได้', 'error');
    } finally {
      resuming = false;
    }
  }

  async function stopRun() {
    if (!jobId || stopping) return;
    stopping = true;
    try { await fetch(`/api/agent/live-run/${jobId}/stop?${q()}`, { method: 'POST' }); } catch { /* polled */ }
  }

  // the uploaded Test Case document, in its Excel template, with each case's Status and Actual Result
  let exportingExcel = false;
  async function downloadTestCaseExcel() {
    exportingExcel = true;
    try {
      await downloadWithAuth(`/api/agent/live-run/${jobId}/testcase-excel?${q()}&name=${encodeURIComponent(projectName)}`,
        'Test_Case_Result.xlsx');
      toast('ออกไฟล์ Test Case พร้อมผล Pass / Fail แล้ว', 'success');
    } catch (e) {
      toast(`ออกไฟล์ผลการทดสอบไม่สำเร็จ: ${e.message}`, 'error');
    } finally {
      exportingExcel = false;
    }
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

  async function close() {
    if (running) {
      const ok = await customConfirm('การรันยังไม่จบ ต้องการหยุดการรันและปิดหน้าต่างนี้หรือไม่?', {
        title: 'หยุดการรันและปิดหน้าต่าง?',
        confirmText: 'หยุดการรันและปิด',
        cancelText: 'รันต่อ',
        variant: 'danger'
      });
      if (!ok) return;
      stopRun();
    }
    dispatch('close');
  }

  function onKey(e) {
    if (e.key === 'Escape' && !showSummary && !showHistory && !document.querySelector('.cm-backdrop')) close();
  }

  const fmtSec = (ms) => `${((ms || 0) / 1000).toFixed(1)} s`;
  const asList = (v) => Array.isArray(v) ? v : (v ? String(v).split(/\n+/).filter(Boolean) : []);

  onMount(() => { start(); window.addEventListener('keydown', onKey); clock = setInterval(() => (now = Date.now()), 1000); });
  onDestroy(() => {
    clearInterval(pollTimer);
    clearInterval(clock);
    stopStream();
    window.removeEventListener('keydown', onKey);
    if (liveUrl) URL.revokeObjectURL(liveUrl);
    if (viewUrl) URL.revokeObjectURL(viewUrl);
  });
</script>

{#if showSummary}
  <RunSummaryModal counts={counts} {tcStats} causes={tests.reduce((c, t) => { if (t.status === 'failed' && t.cause) c[t.cause.who] = (c[t.cause.who] || 0) + 1; return c; }, {})} {fileTotal} durationText={runDuration()} stopped={job?.status === 'stopped'}
    exporting={exportingExcel} on:close={() => (showSummary = false)} on:excel={downloadTestCaseExcel}
    on:history={() => { showSummary = false; showHistory = true; }} />
{/if}
{#if showHistory}
  <RunHistoryModal {projectId} {projectName} openJobId={jobId} on:close={() => (showHistory = false)}
    on:rerun={(e) => {
      if (running) { toast('รอบนี้ยังรันอยู่ — รอให้จบหรือพักก่อน แล้วค่อยรันซ้ำ', 'warning'); return; }
      showHistory = false;
      dispatch('rerun', e.detail);   // the parent opens a new run window for it
    }}
    on:resume={(e) => {
      if (running) { toast('รอบนี้ยังรันอยู่ — พักหรือรอให้จบก่อน แล้วค่อยรันต่อรอบอื่น', 'warning'); return; }
      showHistory = false;
      showSummary = false;
      jobId = e.detail.jobId;   // this window carries on with that run
      resumeRun();
    }} />
{/if}

<div class="lr-backdrop" role="presentation">
  <div class="lr-modal" use:trapFocus role="dialog" aria-modal="true" aria-label="รันทดสอบแบบเห็นหน้าจอ">
    <header class="lr-head">
      <div class="lr-title">
        <strong><QAIcon name="play" size={14} /> รันทดสอบแบบเห็นหน้าจอ</strong>
        <span class="lr-sub">{title || (allFiles ? 'ทุกไฟล์ของโปรเจกต์' : files.map(f => f.split('/').pop()).join(', '))}</span>
      </div>
      <div class="lr-progress" aria-label="ความคืบหน้า">
        <div class="lr-bar"><div style="width: {total ? (finished / total) * 100 : 0}%"></div></div>
        <div class="lr-counts">
          <span title="ไฟล์ที่รันเสร็จแล้ว / ไฟล์ทั้งหมดในรอบนี้"><QAIcon name="folder" size={13} /> ไฟล์ <b>{fileStats.done}/{fileTotal || '?'}</b></span>
          <span title="Test Case ที่รันเสร็จแล้ว / Test Case ทั้งหมดในรอบนี้"><QAIcon name="flask" size={13} /> Test Case <b>{tcStats.done}/{tcStats.total || '?'}</b></span>
          <span class="lr-dim">{finished}/{total || '?'} test</span>
        </div>
        {#if running && currentFile}
          <div class="lr-curfile" title={currentFile}><QAIcon name="play" size={11} /> กำลังรันไฟล์ {currentFileNo}/{fileTotal}: <b>{currentFile.split('/').pop()}</b></div>
        {/if}
      </div>
      <div class="lr-chips">
        <span class="chip ok">✓ {(counts.passed || 0) + (counts.flaky || 0)}</span>
        <span class="chip bad">✕ {counts.failed || 0}</span>
        <span class="chip warn">⤼ {(counts.skipped || 0) + (counts.fixme || 0)}</span>
        {#if onlyReady || counts.not_ready}<span class="chip nodata" title="ข้ามเพราะ Test Data ยังไม่พร้อม (ดูใน Phase 3)">◇ {counts.not_ready || 0}</span>{/if}
      </div>
      <div class="lr-actions">
        {#if running}
          <button type="button" class="lr-btn" on:click={skipCurrent} disabled={skipping || !runningTest}
            title="เลิกรอ test ที่กำลังรัน (เช่น ค้าง) แล้วรันข้อถัดไปต่อ — ข้อนี้จะบันทึกว่าข้ามโดยผู้ใช้ พร้อมขั้นที่ค้าง">
            ⤼ {skipping ? 'กำลังข้าม...' : 'ข้ามข้อนี้'}</button>
          <button type="button" class="lr-btn" class:lr-pausing={pauseRequested} on:click={togglePause} disabled={pauseBusy}
            title={pauseRequested ? 'ยกเลิกการพัก แล้วรันต่อทุกข้อ' : 'พักเมื่อ test ที่กำลังรันจบ — ข้อที่เหลือกดรันต่อทีหลังได้ (ผลรวมเป็นรอบเดียวกัน)'}>
            {pauseRequested ? '↺ ยกเลิกการพัก (จะพักหลังข้อนี้)' : '⏸ พักหลังข้อนี้'}</button>
          <button type="button" class="lr-btn danger" on:click={stopRun} disabled={stopping}><QAIcon name="stop" size={13} /> {stopping ? 'กำลังหยุด...' : 'หยุด'}</button>
        {:else if paused}
          <button type="button" class="lr-btn primary" on:click={resumeRun} disabled={resuming}
            title="รันข้อที่เหลือต่อ ผลจะรวมกับข้อที่รันไปแล้ว">▶ {resuming ? 'กำลังเริ่ม...' : `รันต่อ (เหลือ ${job?.remaining || 0} test)`}</button>
        {/if}
        <button type="button" class="lr-btn" on:click={downloadReport} disabled={!jobId || running}><QAIcon name="file" size={13} /> ดาวน์โหลดรายงาน</button>
        <button type="button" class="lr-btn" on:click={() => (showHistory = true)} title="ผลการรันรอบก่อน ๆ ที่บันทึกไว้"><QAIcon name="clock" size={13} /> ประวัติ</button>
        <button type="button" class="lr-btn" on:click={downloadTestCaseExcel} disabled={!jobId || running || exportingExcel}
          title="เอกสาร Test Case ที่อัปโหลดไว้ ในรูปแบบ Excel เดิม พร้อม Status (Pass / Fail) และ Actual Result ของแต่ละข้อ">
          <QAIcon name={exportingExcel ? 'refresh' : 'chart'} size={13} /> {exportingExcel ? 'กำลังออกไฟล์...' : 'Test Case + ผลทดสอบ (Excel)'}
        </button>
        <button type="button" class="lr-btn ghost" on:click={close} aria-label="ปิด"><QAIcon name="close" size={14} /></button>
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
                {#if t.cause && (t.status === 'failed' || t.user_skipped)}<span class="lr-who {t.cause.who}"><QAIcon name={CAUSE_ICON[t.cause.who] || 'help'} size={11} /> {t.cause.label}</span>{/if}
              </span>
              <span class="lr-dur">{t.status === 'running' ? '…' : (t.duration_ms ? fmtSec(t.duration_ms) : '')}</span>
            </button>
          {/each}
        </aside>

        <section class="lr-main">
          <div class="lr-screen">
            <div class="lr-screen-bar" aria-live="polite">
              {#if viewUrl}
                <span class="lr-screen-label"><QAIcon name="image" size={13} /> {viewLabel}</span>
                {#if running}<button type="button" class="lr-link" on:click={goLive}>กลับไปดูสด</button>{/if}
              {:else if running}
                <span class="lr-live-dot"></span><span class="lr-screen-label">สด — {selected ? `${selected.tc_id || ''} ${selected.steps?.length ? '· ขั้นตอนที่ ' + selected.steps.length + ': ' + selected.steps[selected.steps.length - 1].title : ''}` : 'กำลังเริ่ม'}</span>
                {#if waitingStep && waitSec >= 45}
                  <span class="lr-stuck" title="ขั้นนี้รอนานผิดปกติ — ถ้าหน้าจอไม่เปลี่ยน กด ข้ามข้อนี้">⏳ ขั้น {waitingStep.n} รอมา {waitSec} วินาที
                    <button type="button" class="lr-link" on:click={skipCurrent} disabled={skipping}>ข้ามข้อนี้</button></span>
                {/if}
                {#if !followLive}<button type="button" class="lr-link" on:click={goLive}>ติดตาม test ที่กำลังรัน</button>{/if}
              {:else if paused}
                <span class="lr-screen-label">⏸ พักการรันอยู่ — {job?.note} · กด "รันต่อ" เมื่อพร้อม (ปิดหน้าต่างนี้แล้วกลับมารันต่อได้)</span>
              {:else}
                <span class="lr-screen-label">เลือก test หรือขั้นตอนเพื่อดูหน้าจอ</span>
              {/if}
            </div>
            <div class="lr-screen-view">
              {#if running}
                <canvas bind:this={liveCanvas} class="lr-live-canvas" class:lr-hidden={viewUrl || !streamOk}
                  aria-label="หน้าเว็บขณะรัน"></canvas>
              {/if}
              {#if viewUrl}
                <img src={viewUrl} alt={viewLabel} />
              {:else if running && streamOk}
                <!-- the live canvas above shows the page -->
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
                <div class="lr-card-title"><QAIcon name="clipboard" size={14} /> มาจาก Test Case</div>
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
                <div class="lr-file"><QAIcon name="file" size={12} /> {selected.file}:{selected.line}</div>
              </div>

              <div class="lr-card lr-steps-card">
                <div class="lr-card-title">
                  <QAIcon name="compass" size={14} /> ขั้นตอนใน Script
                  <span class="lr-badge {st(selected.status).cls}">{st(selected.status).icon} {st(selected.status).label}</span>
                </div>
                {#if selected.cause}
                  <div class="lr-cause {selected.cause.who}">
                    <div class="lr-cause-title"><QAIcon name={CAUSE_ICON[selected.cause.who] || 'help'} size={13} /> {selected.cause.label}{selected.cause.sure ? '' : ' (น่าจะเป็น)'}</div>
                    <div>{selected.cause.explain}</div>
                    {#if selected.cause.actual}<div class="lr-cause-actual"><b>ระบบจริง:</b> {selected.cause.actual}</div>{/if}
                    <div class="lr-cause-advice">ควรทำ: {selected.cause.advice}</div>
                  </div>
                {/if}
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
                      {@const handled = isHandled(selected, s, i)}
                      <li class={handled ? 'handled' : s.status} class:picked={s.n === selectedStep}
                          use:keepVisible={running && followLive && i === selected.steps.length - 1}>
                        <button type="button" on:click={() => pickStep(s)} disabled={!s.image} title={s.image ? 'ดูหน้าจอหลังขั้นตอนนี้' : ''}>
                          <span class="lr-step-ico">{handled ? '↻' : s.status === 'failed' ? '✕' : (s.status === 'running' ? '◌' : '✓')}</span>
                          {#if s.hook}<span class="lr-hook">{s.hook.replace(' hook', '')}</span>{/if}
                          <span class="lr-step-title">{s.title}</span>
                          <span class="lr-step-loc">{s.location ? `:${s.location.line}` : ''} · {s.duration_ms || 0} ms</span>
                        </button>
                        {#if handled}
                          <div class="lr-step-handled">ไม่ใช่ข้อผิดพลาด — {handledWhy(s)}</div>
                        {:else if s.error}<div class="lr-step-err">{s.error.split('\n')[0]}</div>{/if}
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
  .lr-backdrop { position: fixed; inset: 0; z-index: var(--z-modal, 10000); background: rgba(5, 5, 5, 0.78); backdrop-filter: blur(8px); display: flex; align-items: center; justify-content: center; }
  .lr-modal { width: min(1500px, 96vw); height: 92vh; display: flex; flex-direction: column; background: #0a0b12; border: 1px solid rgba(255, 255, 255, 0.1); border-radius: var(--radius-lg, 20px); box-shadow: 0 20px 50px rgba(0, 0, 0, 0.5); overflow: hidden; color: var(--text-main, #f8fafc); }
  .lr-head { display: flex; align-items: center; gap: 16px; padding: 12px 16px; border-bottom: 1px solid rgba(255, 255, 255, 0.08); flex-wrap: wrap; }
  .lr-title { display: flex; flex-direction: column; min-width: 220px; flex: 1; }
  .lr-title strong { font-size: 15px; color: var(--text-main, #f8fafc); display: inline-flex; align-items: center; gap: 6px; }
  .lr-sub { font-size: 12px; color: var(--text-muted, #94a3b8); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 520px; }
  .lr-progress { display: flex; align-items: center; gap: 6px 10px; font-size: 12.5px; color: #cbd5e1; flex-wrap: wrap; min-width: 0; }
  .lr-counts { display: flex; gap: 12px; flex-wrap: wrap; white-space: nowrap; }
  .lr-counts span { display: inline-flex; align-items: center; gap: 4px; }
  .lr-counts b { color: var(--text-main, #f8fafc); font-family: var(--font-en, 'Outfit', sans-serif); font-variant-numeric: tabular-nums; }
  .lr-dim { color: var(--text-muted, #94a3b8); }
  .lr-curfile { flex-basis: 100%; font-size: 12px; color: #a5b4fc; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 560px; display: inline-flex; align-items: center; gap: 5px; }
  .lr-bar { width: 180px; height: 7px; border-radius: 20px; background: rgba(148, 163, 184, 0.2); overflow: hidden; }
  .lr-bar div { height: 100%; background: linear-gradient(90deg, #6366f1, #22d3ee); transition: width 0.3s; }
  .lr-chips { display: flex; gap: 6px; flex-wrap: wrap; }
  .chip { font-size: 12px; padding: 2px 9px; border-radius: 20px; font-weight: 600; font-family: var(--font-en, 'Outfit', sans-serif); font-variant-numeric: tabular-nums; }
  .chip.ok { background: rgba(34, 197, 94, 0.15); color: #4ade80; }
  .chip.bad { background: rgba(239, 68, 68, 0.15); color: #f87171; }
  .chip.warn { background: rgba(245, 158, 11, 0.15); color: #fbbf24; }
  .chip.nodata { background: rgba(129, 140, 248, 0.15); color: #a5b4fc; }
  .lr-item.nodata .lr-ico { color: #a5b4fc; }
  .lr-badge.nodata { color: #a5b4fc; }
  .lr-cause-actual { margin-top: 4px; padding: 4px 8px; border-left: 3px solid #a5b4fc; background: rgba(99, 102, 241, 0.1); border-radius: 4px; color: #e0e7ff; }
  .lr-nodata { background: rgba(129, 140, 248, 0.1); color: #c7d2fe; border-radius: var(--radius-sm, 8px); padding: 7px 10px; font-size: 12.5px; margin-bottom: 8px; }
  .lr-actions { display: flex; gap: 8px; flex-wrap: wrap; }
  .lr-btn { background: rgba(99, 102, 241, 0.18); color: #e0e7ff; border: 1px solid rgba(99, 102, 241, 0.45); border-radius: var(--radius-sm, 8px); padding: 6px 12px; font-size: 13px; cursor: pointer; display: inline-flex; align-items: center; gap: 6px; }
  .lr-btn:disabled { opacity: 0.45; cursor: not-allowed; }
  .lr-btn.danger { background: rgba(239, 68, 68, 0.15); border-color: rgba(239, 68, 68, 0.5); color: #fecaca; }
  .lr-btn.ghost { background: transparent; border-color: rgba(255, 255, 255, 0.16); padding: 6px 9px; }
  .lr-start-error { margin: 24px; padding: 14px 16px; border-radius: var(--radius-md, 12px); background: rgba(239, 68, 68, 0.12); color: #fecaca; }
  .lr-body { flex: 1; display: grid; grid-template-columns: 320px 1fr; min-height: 0; }
  .lr-list { border-right: 1px solid rgba(255, 255, 255, 0.08); overflow-y: auto; padding: 8px; }
  .lr-empty { color: var(--text-muted, #94a3b8); font-size: 13px; padding: 12px; }
  .lr-item { width: 100%; display: flex; align-items: flex-start; gap: 8px; text-align: left; background: transparent; border: 1px solid transparent; border-radius: var(--radius-sm, 8px); padding: 7px 8px; color: inherit; cursor: pointer; }
  .lr-item:hover { background: rgba(255, 255, 255, 0.04); }
  .lr-item.active { background: rgba(99, 102, 241, 0.16); border-color: rgba(99, 102, 241, 0.45); }
  .lr-ico { width: 16px; font-weight: 700; }
  .lr-item.ok .lr-ico { color: #4ade80; } .lr-item.bad .lr-ico { color: #f87171; } .lr-item.warn .lr-ico { color: #fbbf24; }
  .lr-item.run .lr-ico { color: #22d3ee; animation: lr-spin 1s linear infinite; display: inline-block; }
  .lr-item.muted { opacity: 0.6; }
  .lr-item-text { flex: 1; display: flex; flex-direction: column; min-width: 0; }
  .lr-tc { font-size: 11.5px; font-weight: 700; font-family: var(--font-en, 'Outfit', sans-serif); color: #a5b4fc; }
  .lr-item-title { font-size: 12.5px; color: #e2e8f0; line-height: 1.35; display: -webkit-box; -webkit-line-clamp: 2; line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
  .lr-dur { font-size: 11px; color: var(--text-dim, #8494aa); font-family: var(--font-en, 'Outfit', sans-serif); font-variant-numeric: tabular-nums; white-space: nowrap; }
  /* the screen stays in place; long Test Case / step lists scroll inside their own card */
  .lr-main { overflow: hidden; padding: 12px 14px; display: flex; flex-direction: column; gap: 12px; min-width: 0; min-height: 0; }
  .lr-screen { flex: none; border: 1px solid rgba(255, 255, 255, 0.1); border-radius: var(--radius-md, 12px); overflow: hidden; background: #050505; }
  .lr-screen-bar { display: flex; align-items: center; gap: 8px; padding: 6px 10px; font-size: 12.5px; color: #cbd5e1; border-bottom: 1px solid rgba(255, 255, 255, 0.08); min-height: 30px; }
  .lr-screen-label { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; display: inline-flex; align-items: center; gap: 6px; }
  .lr-live-dot { width: 9px; height: 9px; border-radius: 50%; background: #ef4444; box-shadow: 0 0 8px #ef4444; animation: lr-pulse 1.2s ease-in-out infinite; }
  .lr-link { background: none; border: none; color: #93c5fd; cursor: pointer; font-size: 12.5px; text-decoration: underline; }
  .lr-screen-view { height: 42vh; display: flex; align-items: center; justify-content: center; }
  .lr-screen-view img { max-width: 100%; max-height: 100%; object-fit: contain; }
  .lr-live-canvas { max-width: 100%; max-height: 100%; object-fit: contain; }
  .lr-hidden { display: none; }
  .lr-screen-empty { color: var(--text-dim, #8494aa); font-size: 13px; padding: 20px; text-align: center; }
  .lr-detail { flex: 1; min-height: 0; display: grid; grid-template-columns: minmax(260px, 0.9fr) 1.4fr; grid-template-rows: minmax(0, 1fr); gap: 12px; }
  .lr-card { border: 1px solid rgba(255, 255, 255, 0.08); border-radius: var(--radius-md, 12px); padding: 0 12px 10px; background: #12141c; min-width: 0; min-height: 0; overflow-y: auto; }
  .lr-card-title { position: sticky; top: 0; z-index: 1; background: #12141c; padding: 10px 0 6px; font-size: 13px; font-weight: 700; color: var(--text-main, #f8fafc); margin-bottom: 0; display: flex; align-items: center; gap: 8px; }
  .lr-badge { font-size: 11.5px; padding: 1px 8px; border-radius: 20px; font-weight: 600; font-family: var(--font-en, 'Outfit', sans-serif); background: rgba(148, 163, 184, 0.18); }
  .lr-badge.ok { color: #4ade80; } .lr-badge.bad { color: #f87171; } .lr-badge.warn { color: #fbbf24; } .lr-badge.run { color: #22d3ee; }
  .lr-tc-head { font-size: 13.5px; color: #e2e8f0; }
  .lr-tc-head b { color: #a5b4fc; }
  .lr-meta { font-size: 12.5px; color: var(--text-muted, #94a3b8); margin-top: 4px; }
  .lr-tc-steps { margin: 6px 0 0 18px; padding: 0; font-size: 12.5px; color: #cbd5e1; }
  .lr-expected { margin-top: 6px; font-size: 12.5px; color: #bbf7d0; background: rgba(34, 197, 94, 0.08); border-radius: var(--radius-sm, 8px); padding: 5px 8px; }
  .lr-file { margin-top: 8px; font-size: 11.5px; color: var(--text-dim, #8494aa); font-family: Consolas, monospace; word-break: break-all; display: inline-flex; align-items: center; gap: 5px; }
  .lr-error { background: rgba(239, 68, 68, 0.1); border: 1px solid rgba(239, 68, 68, 0.4); border-radius: var(--radius-sm, 8px); padding: 8px 10px; font-size: 12.5px; margin-bottom: 8px; }
  .lr-error-title { color: #fca5a5; font-weight: 700; margin-bottom: 4px; }
  .lr-error code { color: #fecaca; }
  .lr-error-msg { white-space: pre-wrap; margin: 6px 0 0; font-size: 12px; color: #fecaca; max-height: 140px; overflow: auto; }
  .lr-snippet { margin: 6px 0 0; padding: 8px; background: #050505; border-radius: var(--radius-sm, 8px); font-size: 12px; color: #e2e8f0; overflow-x: auto; }
  .lr-skip { background: rgba(245, 158, 11, 0.1); color: #fde68a; border-radius: var(--radius-sm, 8px); padding: 7px 10px; font-size: 12.5px; margin-bottom: 8px; }
  .lr-steps { list-style: none; margin: 0; padding: 0; }
  .lr-steps li { border-radius: var(--radius-sm, 8px); }
  .lr-steps li button { width: 100%; display: flex; align-items: center; gap: 6px; background: none; border: none; color: inherit; text-align: left; padding: 4px 6px; cursor: pointer; font-size: 12.5px; border-radius: var(--radius-sm, 8px); }
  .lr-steps li button:disabled { cursor: default; }
  .lr-steps li button:not(:disabled):hover { background: rgba(255, 255, 255, 0.06); }
  .lr-steps li.picked button { background: rgba(99, 102, 241, 0.2); }
  .lr-steps li.failed .lr-step-title { color: #f87171; font-weight: 700; }
  .lr-steps li.handled .lr-step-ico, .lr-steps li.handled .lr-step-title { color: #94a3b8; }
  .lr-step-handled { margin-left: 26px; font-size: 11.5px; color: #94a3b8; font-style: italic; }
  .lr-cause { border-radius: var(--radius-sm, 8px); padding: 8px 10px; font-size: 12.5px; margin-bottom: 8px; border: 1px solid rgba(148, 163, 184, 0.35); background: rgba(148, 163, 184, 0.08); color: #e2e8f0; }
  .lr-cause-title { font-weight: 800; margin-bottom: 3px; font-size: 13px; display: inline-flex; align-items: center; gap: 6px; }
  .lr-cause-advice { color: #cbd5e1; margin-top: 3px; }
  .lr-cause.system { border-color: rgba(244, 63, 94, 0.5); background: rgba(244, 63, 94, 0.1); } .lr-cause.system .lr-cause-title { color: #fda4af; }
  .lr-cause.script { border-color: rgba(167, 139, 250, 0.5); background: rgba(139, 92, 246, 0.12); } .lr-cause.script .lr-cause-title { color: #c4b5fd; }
  .lr-cause.environment { border-color: rgba(34, 211, 238, 0.45); background: rgba(6, 182, 212, 0.1); } .lr-cause.environment .lr-cause-title { color: #67e8f9; }
  .lr-cause.data { border-color: rgba(251, 191, 36, 0.45); background: rgba(245, 158, 11, 0.1); } .lr-cause.data .lr-cause-title { color: #fcd34d; }
  .lr-who { display: inline-flex; align-items: center; gap: 4px; font-size: 11px; margin-top: 2px; color: #cbd5e1; }
  .lr-who.system { color: #fda4af; } .lr-who.script { color: #c4b5fd; } .lr-who.environment { color: #67e8f9; } .lr-who.data { color: #fcd34d; } .lr-who.spec { color: #fdba74; }
  .lr-cause.spec { border-color: rgba(251, 146, 60, 0.5); background: rgba(249, 115, 22, 0.1); } .lr-cause.spec .lr-cause-title { color: #fdba74; }
  .lr-step-ico { width: 14px; color: #4ade80; }
  .lr-steps li.failed .lr-step-ico { color: #f87171; }
  .lr-steps li.running .lr-step-ico { color: #22d3ee; }
  .lr-hook { font-size: 10.5px; background: rgba(99, 102, 241, 0.25); color: #c7d2fe; border-radius: 4px; padding: 0 5px; white-space: nowrap; }
  .lr-step-title { flex: 1; font-family: Consolas, monospace; font-size: 12px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .lr-step-loc { font-size: 11px; color: var(--text-dim, #8494aa); white-space: nowrap; }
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
  .lr-stuck { margin-left: 10px; color: #fbbf24; font-size: 12px; font-weight: 600; }
  .lr-btn.lr-pausing { border-color: #fbbf24; color: #fbbf24; }
  .lr-btn.primary { background: #4f46e5; border-color: #6366f1; color: #fff; }
</style>
