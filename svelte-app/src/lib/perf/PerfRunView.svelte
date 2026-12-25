<script>
  import { createEventDispatcher, onDestroy } from "svelte";
  import { toast } from "../toastStore.js";
  import PerfChart from "./PerfChart.svelte";
  import { METRICS, OPERATORS, TEST_TYPES, download, ms, num, perfApi, verdictOf, when } from "./perfApi.js";

  export let projectId;
  export let runId;
  export let previous = null; // the run of the same test before this one

  const dispatch = createEventDispatcher();
  let run = null, error = "", cursor = null, stopping = false, timer, misses = 0, showTable = false, watched = "";

  $: watch(projectId, runId);
  function watch(pid, id) {
    clearTimeout(timer);
    run = null; error = ""; cursor = null; stopping = false; misses = 0;
    watched = `${pid}/${id}`;
    if (pid && id) load(pid, id);
  }
  onDestroy(() => { clearTimeout(timer); watched = ""; });

  async function load(pid, id) {
    let next = 0;
    try {
      const data = await perfApi(pid, `/runs/${id}`);
      if (watched !== `${pid}/${id}`) return;
      const wasRunning = run?.status === "running";
      run = data.run;
      error = ""; misses = 0;
      if (run.status === "running") next = 1000;
      else if (wasRunning) dispatch("finished", run);
    } catch (e) {
      if (watched !== `${pid}/${id}`) return;
      misses += 1;
      error = e.message;
      if (e.status !== 404 && misses < 20) next = 3000;
    }
    if (next) timer = setTimeout(() => load(pid, id), next);
  }

  async function stop() {
    stopping = true;
    try { await perfApi(projectId, `/runs/${runId}/stop`, "POST", {}); }
    catch (e) { toast(e.message, "error"); stopping = false; }
  }

  $: live = run?.status === "running";
  $: s = run?.summary || {};
  $: series = run?.series || [];
  $: total = live ? run.total_seconds : 0;
  $: rules = run?.thresholds || [];
  $: p95Rule = (run?.config?.thresholds || []).find((t) => t.metric === "http_req_duration_p95" && t.operator.startsWith("<"));
  $: verdict = verdictOf(run);
  $: slowest = (run?.endpoints || [])[0];
  $: change = previous?.summary?.p95 && s.p95 != null && !live ? Math.round((s.p95 / previous.summary.p95 - 1) * 100) : null;

  const TILES = [
    ["requests", "คำขอทั้งหมด", num, "จำนวนครั้งที่ยิงไปที่เว็บ"], ["rps", "คำขอต่อวินาที", (v) => num(v, 1), "ยิ่งมาก เว็บยิ่งรับงานได้มาก"],
    ["avg", "ตอบเฉลี่ย", ms, "เวลาเฉลี่ยของทุกคำขอ"], ["p95", "p95", ms, "95 จาก 100 คำขอเร็วกว่าค่านี้"],
    ["p99", "p99", ms, "99 จาก 100 คำขอเร็วกว่าค่านี้"], ["max", "ช้าที่สุด", ms, "คำขอที่ช้าที่สุด"],
    ["fail_rate", "ล้มเหลว", (v) => (v == null ? "–" : `${num(v, 2)}%`), "คำขอที่ไม่ได้ผลตามที่กำหนด"]
  ];
</script>

{#if error}<div class="pf-note bad" role="alert">{error}</div>{/if}
{#if !run && !error}<div class="pf-card pf-row"><span class="pf-spin"></span> กำลังโหลดผล...</div>{/if}

{#if run}
  <section class="pf-card">
    <div class="pf-row pf-between">
      <div class="pf-grow">
        <div class="pf-row"><h3>{run.name}</h3><span class="pf-badge {verdict[1]}">{verdict[0]}</span></div>
        <p class="pf-muted">{run.menu} · {TEST_TYPES[run.config.test_type]?.[0]} · {run.config.vus} ผู้ใช้พร้อมกัน · {run.config.base_url}
          {#if run.data_rows} · ข้อมูล {num(run.data_rows)} แถว{/if}
          {#if run.started_at} · {when(run.started_at)} โดย {run.started_by || "–"}{/if}</p>
      </div>
      {#if live}
        <span class="pf-muted" aria-live="off">{Math.min(run.elapsed, run.total_seconds)} / {run.total_seconds} วินาที</span>
        <button class="pf-btn danger" on:click={stop} disabled={stopping}>{stopping ? "กำลังหยุด..." : "■ หยุดทันที"}</button>
      {:else}
        <button class="pf-btn" on:click={() => download(`k6_${run.run_id.slice(0, 8)}.js`, run.script)}>ดาวน์โหลดสคริปต์</button>
        <button class="pf-btn" on:click={() => dispatch("close")}>← กลับไปประวัติ</button>
      {/if}
    </div>
    {#if live}
      <progress max={run.total_seconds} value={Math.min(run.elapsed, run.total_seconds)} aria-label="ความคืบหน้า"></progress>
    {:else if run.note}
      <p class="result"><b>{run.note}</b>
        {#if run.verdict === "failed" && slowest && rules.some((r) => !r.passed && r.metric.includes("duration"))}<br />API ที่ช้าที่สุด: <span class="pf-code">{slowest.name}</span> (p95 {ms(slowest.p95)}){/if}
        {#if change !== null}<br />เทียบครั้งก่อน: p95 {change === 0 ? "เท่าเดิม" : change > 0 ? `ช้าลง ${change}%` : `เร็วขึ้น ${-change}%`} ({ms(previous.summary.p95)} → {ms(s.p95)}){/if}</p>
    {/if}
  </section>

  <section class="tiles" aria-label="ตัวเลขสรุป">
    {#each TILES as [key, label, format, help]}
      <div class="pf-card tile"><span class="pf-muted">{label}</span><strong>{format(s[key])}</strong><small>{help}</small></div>
    {/each}
  </section>

  {#if rules.length}
    <section class="pf-card">
      <h4>เกณฑ์ผ่าน / ไม่ผ่าน</h4>
      <div class="pf-table-wrap"><table class="pf-table">
        <thead><tr><th>ตัววัด</th><th class="n">ต้องได้</th><th class="n">ได้จริง</th><th>ผล</th><th>ที่มาของเกณฑ์</th></tr></thead>
        <tbody>{#each rules as r}
          <tr><td>{METRICS[r.metric]?.[0]}</td><td class="n">{OPERATORS[r.operator]} {num(r.value, 2)} {METRICS[r.metric]?.[1]}</td>
            <td class="n">{r.actual == null ? "ไม่มีข้อมูล" : `${num(r.actual, 2)} ${METRICS[r.metric]?.[1]}`}</td>
            <td><span class="pf-badge {r.passed ? 'good' : 'bad'}">{r.passed ? "✓ ผ่าน" : "✕ ไม่ผ่าน"}</span></td>
            <td class="pf-muted">{{ document: "จากเอกสาร", ai: "AI แนะนำ" }[r.source] || "ผู้ใช้กำหนด"}</td></tr>
        {/each}</tbody>
      </table></div>
    </section>
  {/if}

  <section class="pf-card charts">
    <div class="pf-row pf-between"><h4>กราฟระหว่างยิง {#if run.bucket > 1}<span class="pf-muted">(1 จุด = {run.bucket} วินาที)</span>{/if}</h4>
      <button class="pf-btn ghost" aria-pressed={showTable} on:click={() => (showTable = !showTable)}>{showTable ? "ดูเป็นกราฟ" : "ดูเป็นตาราง"}</button></div>
    {#if series.length === 0}
      <p class="pf-muted">{live ? "กำลังเริ่ม k6..." : "ไม่มีข้อมูลให้แสดง"}</p>
    {:else if showTable}
      <div class="pf-table-wrap tall"><table class="pf-table">
        <thead><tr><th class="n">วินาทีที่</th><th class="n">ผู้ใช้</th><th class="n">คำขอ/วิ</th><th class="n">เฉลี่ย</th><th class="n">p95</th><th class="n">ล้มเหลว</th></tr></thead>
        <tbody>{#each series as p}<tr><td class="n">{p.t}</td><td class="n">{p.vus}</td><td class="n">{num(p.rps, 1)}</td><td class="n">{ms(p.avg)}</td><td class="n">{ms(p.p95)}</td><td class="n">{p.failed}</td></tr>{/each}</tbody>
      </table></div>
    {:else}
      <PerfChart title="เวลาตอบสนอง" points={series} {total} bind:cursor limit={p95Rule ? p95Rule.value : null} format={ms}
        lines={[{ key: "avg", label: "เฉลี่ย", color: "#338ced" }, { key: "p95", label: "p95", color: "#e76624" }]} />
      <PerfChart title="ผู้ใช้พร้อมกัน" points={series} {total} bind:cursor area format={(v) => num(v, 1)} lines={[{ key: "vus", label: "ผู้ใช้", color: "#9887ef" }]} />
      <PerfChart title="คำขอต่อวินาที" points={series} {total} bind:cursor area format={(v) => num(v, 1)} lines={[{ key: "rps", label: "คำขอ/วิ", color: "#00a888" }]} />
      <PerfChart title="คำขอที่ล้มเหลว" points={series} {total} bind:cursor area format={(v) => num(v, 1)} lines={[{ key: "failed", label: "ล้มเหลว", color: "#eb6263" }]} />
    {/if}
  </section>

  {#if run.errors?.length}
    <section class="pf-card"><h4>สาเหตุที่ล้มเหลว</h4>
      <ul>{#each run.errors as e}<li>{e.text} <b>{num(e.count)} ครั้ง</b></li>{/each}</ul>
      {#if run.failed_rows?.length}<p class="pf-muted">ข้อมูลทดสอบแถวที่ล้มเหลว ({num(run.failed_rows_total)} แถว): {run.failed_rows.map((r) => `แถว ${r.row} (${r.count} ครั้ง)`).join(", ")}{run.failed_rows_total > run.failed_rows.length ? " ..." : ""}</p>{/if}
    </section>
  {/if}

  {#if run.endpoints?.length}
    <section class="pf-card"><h4>แยกตาม API (ช้าที่สุดอยู่บน)</h4>
      <div class="pf-table-wrap"><table class="pf-table">
        <thead><tr><th>API</th><th class="n">คำขอ</th><th class="n">เฉลี่ย</th><th class="n">p95</th><th class="n">ช้าสุด</th><th class="n">ล้มเหลว</th><th>สถานะที่ตอบ</th></tr></thead>
        <tbody>{#each run.endpoints as e}<tr><td class="pf-code">{e.name}</td><td class="n">{num(e.requests)}</td><td class="n">{ms(e.avg)}</td><td class="n">{ms(e.p95)}</td><td class="n">{ms(e.max)}</td><td class="n">{num(e.failed)}</td>
          <td class="pf-muted">{Object.entries(e.statuses).map(([k, v]) => `${k === "0" ? "ไม่ตอบ" : k} × ${num(v)}`).join(", ")}</td></tr>{/each}</tbody>
      </table></div>
    </section>
  {/if}
{/if}

<style>
  .tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 10px; }
  .tile { display: flex; flex-direction: column; gap: 2px; padding: 12px 14px; }
  .tile strong { font-size: 22px; font-weight: 600; }
  .tile small { color: var(--text-dim); font-size: 11.5px; line-height: 1.4; }
  .charts { display: flex; flex-direction: column; gap: 18px; }
  .tall { max-height: 460px; overflow: auto; }
  .result { font-size: 14px; }
  progress { width: 100%; height: 6px; margin-top: 12px; accent-color: #7c3aed; }
  ul { margin: 8px 0 0; padding-left: 20px; line-height: 1.8; }
</style>
