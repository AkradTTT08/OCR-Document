<script>
  // Earlier Phase 5 runs of a project (kept in the database when each run ends): when, who, which
  // files, Pass / Fail / Blocked per Test Case, and each test's result. Any run can be exported
  // as the Test Case document in Excel with its results.
  import { onMount, createEventDispatcher } from 'svelte';
  import { toast } from './toastStore.js';
  import { downloadWithAuth } from './authDownload.js';
  import QAIcon from './QAIcon.svelte';
  import { trapFocus, CAUSE_ICON } from './focusTrap.js';

  export let projectId;
  export let projectName = '';
  export let openJobId = '';     // show this run's detail first

  const dispatch = createEventDispatcher();
  let runs = [];
  let loading = true;
  let error = '';
  let detail = null;
  let detailLoading = false;
  let filter = 'all';
  let exporting = '';

  const q = () => `project_id=${encodeURIComponent(projectId)}`;
  // a paused run is continued by the window that runs tests (the parent opens it)
  function resume(r) {
    dispatch('resume', { jobId: r.job_id, files: r.files || [] });
  }
  // run one Test Case again (the parent opens the run window)
  function rerun(t) {
    dispatch('rerun', { files: [t.file], tcIds: [t.tc_id], title: `รันซ้ำ ${t.tc_id}` });
  }

  // screenshot / video of a failed test, kept with the run history
  let media = null;            // { kind, url, label }
  let mediaLoading = '';
  async function openMedia(t, kind) {
    const name = kind === 'video' ? t.video : t.screenshot;
    if (!name || !detail) return;
    mediaLoading = `${t.tc_id}-${kind}`;
    try {
      const res = await fetch(`/api/agent/live-run/history/${detail.job_id}/media/${encodeURIComponent(name)}?${q()}`);
      if (!res.ok) throw new Error((await res.json().catch(() => ({}))).error || res.statusText);
      closeMedia();
      media = { kind, url: URL.createObjectURL(await res.blob()), name,
        label: `${t.tc_id} — ${kind === 'video' ? 'วิดีโอขณะทดสอบ' : 'หน้าจอตอนที่ล้มเหลว'}` };
    } catch (e) {
      toast(`เปิดหลักฐานไม่สำเร็จ: ${e.message}`, 'error');
    } finally {
      mediaLoading = '';
    }
  }
  function closeMedia() {
    if (media?.url) URL.revokeObjectURL(media.url);
    media = null;
  }
  const fmtDate = (iso) => iso ? new Date(iso).toLocaleString('th-TH', { dateStyle: 'medium', timeStyle: 'short' }) : '-';
  const fmtDur = (a, b) => {
    if (!a || !b) return '-';
    const s = Math.max(0, Math.round((new Date(b) - new Date(a)) / 1000));
    return s >= 3600 ? `${Math.floor(s / 3600)} ชม. ${Math.round((s % 3600) / 60)} นาที`
      : s >= 60 ? `${Math.floor(s / 60)} นาที ${s % 60} วิ` : `${s} วิ`;
  };
  const pct = (c) => {
    const ran = (c?.passed || 0) + (c?.failed || 0);
    return ran ? Math.round((100 * (c.passed || 0)) / ran) : null;
  };
  const STATUS = {
    passed: ['ผ่าน', 'ok'], flaky: ['ผ่าน (รันซ้ำ)', 'ok'], failed: ['ไม่ผ่าน', 'bad'],
    skipped: ['Blocked', 'warn'], fixme: ['Blocked', 'warn'], not_ready: ['Test Data ไม่พร้อม', 'nodata'],
    pending: ['ไม่ได้รัน', 'dim'], running: ['ไม่ได้รัน', 'dim']
  };
  const short = (f) => String(f || '').split('/').pop();

  async function load() {
    loading = true;
    error = '';
    try {
      const res = await fetch(`/api/agent/live-run/history?${q()}`);
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || res.statusText);
      runs = data.runs || [];
      if (openJobId) openRun(openJobId);
    } catch (e) {
      error = `โหลดประวัติการรันไม่สำเร็จ: ${e.message}`;
    } finally {
      loading = false;
    }
  }

  async function openRun(jobId) {
    detailLoading = true;
    filter = 'all';
    try {
      const res = await fetch(`/api/agent/live-run/history/${jobId}?${q()}`);
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || res.statusText);
      detail = data;
    } catch (e) {
      toast(`เปิดผลการรันไม่สำเร็จ: ${e.message}`, 'error');
    } finally {
      detailLoading = false;
    }
  }

  async function exportExcel(jobId) {
    exporting = jobId;
    try {
      await downloadWithAuth(`/api/agent/live-run/${jobId}/testcase-excel?${q()}&name=${encodeURIComponent(projectName)}`,
        'Test_Case_Result.xlsx');
    } catch (e) {
      toast(`ออกไฟล์ผลการทดสอบไม่สำเร็จ: ${e.message}`, 'error');
    } finally {
      exporting = '';
    }
  }

  // the previous run with the same files, to show what changed
  $: previous = detail ? runs.find(r => r.started_at < detail.started_at
      && JSON.stringify([...(r.files || [])].sort()) === JSON.stringify([...(detail.files || [])].sort())) : null;
  $: detailTests = (detail?.tests || []).filter(t => filter === 'all'
      || (filter === 'passed' && ['passed', 'flaky'].includes(t.status))
      || (filter === 'failed' && t.status === 'failed')
      || (filter === 'not_ready' && t.status === 'not_ready')
      || (filter === 'blocked' && !['passed', 'flaky', 'failed', 'not_ready'].includes(t.status)));

  function onKey(e) { if (e.key === 'Escape') { if (media) closeMedia(); else if (detail) detail = null; else dispatch('close'); } }
  onMount(() => { load(); });
</script>

<svelte:window on:keydown={onKey} />

<div class="rh-backdrop" role="presentation" on:click|self={() => dispatch('close')}>
  <div class="rh-modal" use:trapFocus role="dialog" aria-modal="true" aria-label="ประวัติการรัน">
    <header class="rh-head">
      {#if detail}
        <button type="button" class="rh-back" on:click={() => (detail = null)}>← ทุกรอบ</button>
        <strong>ผลการรัน {fmtDate(detail.started_at)}</strong>
      {:else}
        <strong class="rh-title-head"><QAIcon name="clock" size={16} /> ประวัติการรัน Phase 5</strong>
        <span class="rh-sub">{projectName} · เก็บไว้ทุกรอบที่รันจบ (ล่าสุดอยู่บน)</span>
      {/if}
      <button type="button" class="rh-close" on:click={() => dispatch('close')} aria-label="ปิด"><QAIcon name="close" size={15} /></button>
    </header>

    <div class="rh-body">
      {#if loading || detailLoading}
        <div class="rh-empty">กำลังโหลด...</div>
      {:else if error}
        <div class="rh-empty rh-error">{error}</div>
      {:else if detail}
        {@const c = detail.tc_counts || {}}
        <div class="rh-summary">
          <div class="rh-card ok"><span>ผ่าน</span><b>{c.passed || 0}</b></div>
          <div class="rh-card bad"><span>ไม่ผ่าน</span><b>{c.failed || 0}</b></div>
          <div class="rh-card warn"><span>Blocked / ข้าม</span><b>{c.blocked || 0}</b></div>
          <div class="rh-card nodata"><span>Test Data ไม่พร้อม</span><b>{c.not_ready || 0}</b></div>
          <div class="rh-card"><span>Test Case ทั้งหมด</span><b>{c.total || 0}</b></div>
          <div class="rh-card"><span>% ผ่าน (ข้อที่ทดสอบได้)</span><b>{pct(c) ?? '-'}{pct(c) !== null ? '%' : ''}</b></div>
        </div>
        <div class="rh-meta">
          <span class="rh-meta-item"><QAIcon name="folder" size={13} /> {detail.files?.length || 0} ไฟล์</span>
          <span class="rh-meta-item"><QAIcon name="clock" size={13} /> {fmtDur(detail.started_at, detail.finished_at)}</span>
          {#if detail.started_by}<span class="rh-meta-item"><QAIcon name="user" size={13} /> {detail.started_by}</span>{/if}
          {#if detail.only_ready}<span>◇ รันเฉพาะข้อที่ Test Data พร้อม</span>{/if}
          {#if detail.status === 'stopped'}<span class="rh-stopped"><QAIcon name="stop" size={12} /> หยุดก่อนจบ</span>{/if}
          {#if detail.status === 'paused'}
            {@const left = (detail.tests || []).filter(t => t.status === 'pending').length}
            <span class="rh-stopped">⏸ พักไว้ — ยังรันไม่ครบ{left ? ` (เหลือ ${left} test)` : ''}</span>
            <button type="button" class="rh-resume" on:click={() => resume(detail)}
              title="รันข้อที่เหลือต่อ ผลรวมเป็นรอบเดียวกับที่รันไปแล้ว">▶ รันต่อจากที่พักไว้</button>
          {/if}
          {#if previous}
            {@const pc = previous.tc_counts || {}}
            <span class="rh-delta" title="เทียบกับรอบก่อนหน้าที่รันไฟล์ชุดเดียวกัน ({fmtDate(previous.started_at)})">
              เทียบรอบก่อน: ผ่าน {(c.passed || 0) - (pc.passed || 0) >= 0 ? '+' : ''}{(c.passed || 0) - (pc.passed || 0)}
              · ไม่ผ่าน {(c.failed || 0) - (pc.failed || 0) >= 0 ? '+' : ''}{(c.failed || 0) - (pc.failed || 0)}
            </span>
          {/if}
          <button type="button" class="rh-btn" on:click={() => exportExcel(detail.job_id)} disabled={!!exporting}>
            <QAIcon name={exporting ? 'refresh' : 'chart'} size={13} />
            {exporting ? 'กำลังออกไฟล์...' : 'Test Case + ผลทดสอบ (Excel)'}
          </button>
        </div>
        <div class="rh-filters">
          {#each [['all', 'ทั้งหมด'], ['passed', 'ผ่าน'], ['failed', 'ไม่ผ่าน'], ['blocked', 'Blocked / ข้าม'], ['not_ready', 'Test Data ไม่พร้อม']] as [k, label]}
            <button type="button" class:active={filter === k} on:click={() => (filter = k)}>{label}</button>
          {/each}
        </div>
        <div class="rh-table-wrap">
        <table class="rh-table">
          <thead><tr><th>Test Case</th><th>ผล</th><th>รายละเอียด</th><th>ไฟล์</th></tr></thead>
          <tbody>
            {#each detailTests as t}
              {@const st = STATUS[t.status] || [t.status, 'dim']}
              <tr>
                <td><b>{t.tc_id || '-'}</b><div class="rh-title">{t.title.replace(/^[A-Z0-9]+-[A-Z0-9]+-\d+:?\s*/, '')}</div></td>
                <td><span class="rh-pill {st[1]}">{st[0]}</span>
                  {#if t.cause && t.status === 'failed'}<div class="rh-who {t.cause.who}"><QAIcon name={CAUSE_ICON[t.cause.who] || 'help'} size={12} /> {t.cause.label}</div>{/if}
                  {#if t.screenshot || t.video}
                    <div class="rh-evidence">
                      {#if t.screenshot}<button type="button" class="rh-ev" on:click={() => openMedia(t, 'image')}
                        disabled={!!mediaLoading} title="หน้าจอตอนที่ล้มเหลว">{mediaLoading === `${t.tc_id}-image` ? '…' : '📷'} รูป</button>{/if}
                      {#if t.video}<button type="button" class="rh-ev" on:click={() => openMedia(t, 'video')}
                        disabled={!!mediaLoading} title="วิดีโอขณะทดสอบจนล้มเหลว">{mediaLoading === `${t.tc_id}-video` ? '…' : '🎬'} วิดีโอ</button>{/if}
                    </div>
                  {/if}</td>
                <td class="rh-why">
                  {#if t.status === 'failed'}
                    {(t.notes || []).find(n => n.type === 'fail')?.text?.replace(/^(KNOWN DEFECT|NEEDS CONFIRMATION):\s*/, '') || (t.error?.message || '').split('\n')[0]}
                  {:else if ['passed', 'flaky'].includes(t.status)}
                    {(t.steps || []).filter(s => s.status === 'passed' && !s.title.startsWith('Expect "')).map(s => '✓ ' + s.title).slice(0, 3).join('  ') || 'ผ่านตาม Expected Result'}
                  {:else}
                    {(t.reason || '').replace(/^BLOCKED:\s*/, '')}
                  {/if}
                </td>
                <td class="rh-file" title={t.file}>{short(t.file)}
                  {#if t.tc_id && t.file}<div><button type="button" class="rh-rerun" on:click={() => rerun(t)}
                    title="รันเฉพาะ {t.tc_id} อีกครั้งเพื่อดูผลล่าสุด">↻ รันข้อนี้อีกครั้ง</button></div>{/if}</td>
              </tr>
            {/each}
          </tbody>
        </table>
        </div>
      {:else if !runs.length}
        <div class="rh-empty">ยังไม่มีประวัติ — รอบที่รันจบใน Phase 5 จะถูกเก็บไว้ที่นี่</div>
      {:else}
        <div class="rh-table-wrap">
        <table class="rh-table rh-runs">
          <thead><tr><th>วันเวลา</th><th>ไฟล์</th><th>ผ่าน</th><th>ไม่ผ่าน</th><th>Blocked</th><th title="ข้ามเพราะ Test Data ยังไม่พร้อม">Data ไม่พร้อม</th><th>% ผ่าน</th><th>ใช้เวลา</th><th></th></tr></thead>
          <tbody>
            {#each runs as r}
              {@const c = r.tc_counts || {}}
              <tr class="rh-row" on:click={() => openRun(r.job_id)}>
                <td>
                  <button
                    type="button"
                    class="rh-row-btn"
                    on:click|stopPropagation={() => openRun(r.job_id)}
                    aria-label="เปิดดูผลการรันเมื่อ {fmtDate(r.started_at)}"
                  >
                    {fmtDate(r.started_at)}{#if r.status === 'stopped'}<span class="rh-stopped"> <QAIcon name="stop" size={11} /></span>{/if}{#if r.status === 'paused'}<span class="rh-stopped" title="พักไว้ ยังรันไม่ครบ"> ⏸</span>{/if}
                    {#if r.started_by}<div class="rh-title">{r.started_by}</div>{/if}
                  </button>
                </td>
                <td title={(r.files || []).map(short).join('\n')}>{(r.files || []).length === 1 ? short(r.files[0]) : `${(r.files || []).length} ไฟล์`}
                  <div class="rh-title">{c.total || 0} Test Case</div></td>
                <td class="num ok">{c.passed || 0}</td>
                <td class="num bad">{c.failed || 0}</td>
                <td class="num warn">{c.blocked || 0}</td>
                <td class="num nodata">{c.not_ready || 0}</td>
                <td class="num">{pct(c) ?? '-'}{pct(c) !== null ? '%' : ''}</td>
                <td>{fmtDur(r.started_at, r.finished_at)}</td>
                <td>{#if r.status === 'paused'}<button type="button" class="rh-resume sm" on:click|stopPropagation={() => resume(r)}
                  title="รันข้อที่เหลือของรอบนี้ต่อ">▶ รันต่อ</button>{/if}
                  <button type="button" class="rh-link" on:click|stopPropagation={() => exportExcel(r.job_id)} disabled={!!exporting}
                  title="ออกเอกสาร Test Case พร้อมผลของรอบนี้"><QAIcon name={exporting === r.job_id ? 'refresh' : 'chart'} size={12} /> {exporting === r.job_id ? '...' : 'Excel'}</button></td>
              </tr>
            {/each}
          </tbody>
        </table>
        </div>
      {/if}
    </div>
    {#if media}
      <div class="rh-media" role="dialog" aria-modal="true" aria-label={media.label}>
        <div class="rh-media-head">
          <b>{media.label}</b>
          <a class="rh-link" href={media.url} download={media.name}>ดาวน์โหลด</a>
          <button type="button" class="rh-media-close" on:click={closeMedia} aria-label="ปิด">✕</button>
        </div>
        {#if media.kind === 'video'}
          <!-- svelte-ignore a11y-media-has-caption -->
          <video src={media.url} controls autoplay></video>
        {:else}
          <img src={media.url} alt={media.label} />
        {/if}
      </div>
    {/if}
  </div>
</div>

<style>
  .rh-backdrop { position: fixed; inset: 0; z-index: calc(var(--z-modal, 10000) + 10); background: rgba(5, 5, 5, 0.78); backdrop-filter: blur(8px); display: flex; align-items: center; justify-content: center; padding: 24px; }
  .rh-modal { position: relative; width: min(1100px, 100%); max-height: 88vh; display: flex; flex-direction: column; background: #0a0b12; color: var(--text-main, #f8fafc); border: 1px solid rgba(255, 255, 255, 0.1); border-radius: var(--radius-lg, 20px); box-shadow: 0 20px 50px rgba(0, 0, 0, 0.5); }
  .rh-head { display: flex; align-items: center; gap: 12px; padding: 14px 18px; border-bottom: 1px solid rgba(255, 255, 255, 0.08); }
  .rh-title-head { display: inline-flex; align-items: center; gap: 7px; }
  .rh-sub { color: var(--text-muted, #94a3b8); font-size: 12.5px; }
  .rh-close { margin-left: auto; background: rgba(255, 255, 255, 0.04); border: 1px solid rgba(255, 255, 255, 0.14); color: #cbd5e1; border-radius: var(--radius-sm, 8px); width: 32px; height: 32px; display: inline-flex; align-items: center; justify-content: center; cursor: pointer; }
  .rh-back { background: rgba(99, 102, 241, 0.15); border: 1px solid rgba(129, 140, 248, 0.4); color: #c7d2fe; border-radius: var(--radius-sm, 8px); padding: 5px 10px; cursor: pointer; }
  .rh-body { overflow: auto; padding: 14px 18px 18px; }
  .rh-empty { padding: 40px; text-align: center; color: var(--text-muted, #94a3b8); }
  .rh-error { color: #fca5a5; }
  .rh-summary { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 10px; margin-bottom: 10px; }
  .rh-card { background: #12141c; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: var(--radius-md, 12px); padding: 10px 12px; display: flex; flex-direction: column; gap: 4px; }
  .rh-card span { font-size: 12px; color: var(--text-muted, #94a3b8); }
  .rh-card b { font-size: 22px; font-family: var(--font-en, 'Outfit', sans-serif); font-variant-numeric: tabular-nums; }
  .rh-card.ok b { color: #4ade80; } .rh-card.bad b { color: #f87171; } .rh-card.warn b { color: #fbbf24; } .rh-card.nodata b { color: #a5b4fc; }
  .rh-meta { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px; font-size: 12.5px; color: #cbd5e1; margin-bottom: 10px; }
  .rh-meta-item { display: inline-flex; align-items: center; gap: 5px; }
  .rh-delta { color: #a5b4fc; }
  .rh-stopped { color: #fbbf24; display: inline-flex; align-items: center; gap: 4px; }
  .rh-btn { margin-left: auto; background: rgba(34, 197, 94, 0.14); border: 1px solid rgba(74, 222, 128, 0.4); color: #bbf7d0; border-radius: var(--radius-sm, 8px); padding: 6px 12px; cursor: pointer; display: inline-flex; align-items: center; gap: 6px; }
  .rh-filters { display: flex; gap: 6px; margin-bottom: 8px; flex-wrap: wrap; }
  .rh-filters button { background: #12141c; border: 1px solid rgba(255, 255, 255, 0.1); color: #cbd5e1; border-radius: 20px; padding: 4px 12px; cursor: pointer; font-size: 12.5px; }
  .rh-filters button.active { background: rgba(99, 102, 241, 0.25); border-color: rgba(129, 140, 248, 0.6); color: #e0e7ff; }
  .rh-table-wrap { overflow-x: auto; min-width: 0; width: 100%; }
  .rh-table { width: 100%; border-collapse: collapse; font-size: 13px; }
  .rh-table th { text-align: left; color: var(--text-muted, #94a3b8); font-weight: 600; padding: 8px; border-bottom: 1px solid rgba(255, 255, 255, 0.1); position: sticky; top: 0; background: #0a0b12; }
  .rh-table td { padding: 8px; border-bottom: 1px solid rgba(255, 255, 255, 0.06); vertical-align: top; }
  .rh-row { cursor: pointer; }
  .rh-row:hover td, .rh-row:focus-within td { background: rgba(99, 102, 241, 0.1); }
  .rh-row-btn { background: none; border: none; color: inherit; font: inherit; text-align: left; padding: 0; cursor: pointer; width: 100%; border-radius: 4px; }
  .rh-row-btn:focus-visible { outline: 2px solid var(--primary, #6366f1); outline-offset: 2px; }
  .rh-title { color: var(--text-muted, #94a3b8); font-size: 12px; margin-top: 2px; }
  .rh-why { max-width: 460px; color: #cbd5e1; font-size: 12.5px; overflow-wrap: anywhere; }
  .rh-file { color: var(--text-muted, #94a3b8); font-size: 12px; overflow-wrap: anywhere; max-width: 200px; }
  .num { text-align: center; font-weight: 700; font-family: var(--font-en, 'Outfit', sans-serif); font-variant-numeric: tabular-nums; }
  .num.ok { color: #4ade80; } .num.bad { color: #f87171; } .num.warn { color: #fbbf24; } .num.nodata { color: #a5b4fc; }
  .rh-pill { display: inline-block; padding: 2px 8px; border-radius: 20px; font-size: 12px; font-weight: 600; font-family: var(--font-en, 'Outfit', sans-serif); white-space: nowrap; }
  .rh-pill.ok { background: rgba(34, 197, 94, 0.18); color: #86efac; }
  .rh-pill.bad { background: rgba(239, 68, 68, 0.18); color: #fca5a5; }
  .rh-pill.warn { background: rgba(245, 158, 11, 0.18); color: #fcd34d; }
  .rh-pill.nodata { background: rgba(99, 102, 241, 0.18); color: #c7d2fe; }
  .rh-pill.dim { background: rgba(148, 163, 184, 0.15); color: #cbd5e1; }
  .rh-who { font-size: 11.5px; margin-top: 4px; white-space: nowrap; color: #cbd5e1; display: inline-flex; align-items: center; gap: 4px; }
  .rh-who.system { color: #fda4af; } .rh-who.script { color: #c4b5fd; } .rh-who.environment { color: #67e8f9; } .rh-who.data { color: #fcd34d; } .rh-who.spec { color: #fdba74; }
  .rh-link { background: none; border: 1px solid rgba(74, 222, 128, 0.35); color: #bbf7d0; border-radius: var(--radius-sm, 8px); padding: 3px 8px; cursor: pointer; font-size: 12px; white-space: nowrap; display: inline-flex; align-items: center; gap: 4px; }
  @media (max-width: 760px) { .rh-summary { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
  .rh-resume { margin-left: 8px; background: #4f46e5; border: 1px solid #6366f1; color: #fff; border-radius: 6px; padding: 4px 10px; font-size: 12px; cursor: pointer; }
  .rh-evidence { display: flex; gap: 6px; margin-top: 6px; flex-wrap: wrap; }
  .rh-ev { background: rgba(148, 163, 184, 0.12); border: 1px solid rgba(148, 163, 184, 0.3); color: #e2e8f0; border-radius: 6px; padding: 2px 8px; font-size: 12px; cursor: pointer; white-space: nowrap; }
  .rh-ev:hover:not(:disabled) { background: rgba(99, 102, 241, 0.2); }
  .rh-rerun { margin-top: 6px; background: none; border: 1px solid rgba(99, 102, 241, 0.5); color: #c7d2fe; border-radius: 6px; padding: 2px 8px; font-size: 12px; cursor: pointer; white-space: nowrap; }
  .rh-rerun:hover { background: rgba(99, 102, 241, 0.2); }
  .rh-media { position: absolute; inset: 0; background: rgba(2, 6, 23, 0.94); border-radius: inherit; display: flex; flex-direction: column; padding: 14px; gap: 10px; z-index: 5; }
  .rh-media-head { display: flex; align-items: center; gap: 12px; }
  .rh-media-head b { flex: 1; }
  .rh-media-close { background: none; border: 1px solid rgba(148, 163, 184, 0.4); color: #e2e8f0; border-radius: 6px; padding: 2px 9px; cursor: pointer; }
  .rh-media img, .rh-media video { flex: 1; min-height: 0; width: 100%; object-fit: contain; background: #000; border-radius: 8px; }
  .rh-resume.sm { margin: 0 6px 0 0; padding: 2px 8px; }
</style>
