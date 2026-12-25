<script>
  import { createEventDispatcher, onDestroy } from "svelte";
  import { customConfirm, toast } from "../toastStore.js";
  import { METRICS, OPERATORS, TEST_TYPES, num, perfApi, totalSeconds, verdictOf, when } from "./perfApi.js";

  export let projectId;
  export let overview;

  const dispatch = createEventDispatcher();
  let job = null, timer, docs = null, picked = [], choosing = false, menu = "", open = {}, gone = false;
  onDestroy(() => { gone = true; clearTimeout(timer); });

  $: analysis = overview.analysis || {};
  $: if (overview.analysis_job && !job) follow(overview.analysis_job);
  $: groups = Object.entries(overview.tests.filter((t) => !menu || t.menu === menu).reduce((g, t) => ({ ...g, [t.menu]: [...(g[t.menu] || []), t] }), {}));
  $: testMenus = [...new Set(overview.tests.map((t) => t.menu))].sort();
  $: partial = (analysis.documents || []).filter((d) => d.read !== "all");
  const PRIORITY = { high: "สำคัญมาก", medium: "ปานกลาง", low: "ทำทีหลังได้" };

  async function chooseDocs() {
    choosing = !choosing;
    if (!choosing || docs) return;
    try {
      const r = await fetch(`/api/kb/documents?project_id=${projectId}&limit=200`);
      if (!r.ok) throw new Error();
      docs = (await r.json()).documents || [];
    } catch { toast("โหลดรายชื่อเอกสารไม่สำเร็จ", "error"); choosing = false; }
  }
  async function analyze() {
    job = { step: "กำลังเริ่ม" };
    choosing = false;
    try {
      const id = (await perfApi(projectId, "/analyze", "POST", { doc_ids: picked })).job_id;
      overview.analysis_job = id; // so that the page follows it again after another tab was open
      if (!gone) follow(id);
    }
    catch (e) { job = null; toast(e.message, "error"); }
  }
  async function follow(id, misses = 0) {
    job = job || { step: "กำลังวิเคราะห์" };
    let again = 2000;
    try {
      const d = await perfApi(projectId, `/analyze/${id}`);
      if (gone) return;
      misses = 0;
      if (d.status === "running") job = { step: d.step };
      else {
        again = 0;
        if (d.status === "done") toast(`AI วางแผนให้ ${d.result.added} การทดสอบ`, "success"); else toast(d.error, "error", 9000);
        dispatch("refresh");
        overview.analysis_job = null;
        job = null;
      }
    } catch (e) {
      if (gone) return;
      if (e.status === 404 || ++misses > 15) { again = 0; overview.analysis_job = null; job = null; toast(e.message, "error"); }
    }
    if (again) timer = setTimeout(() => follow(id, misses), again);
  }
  async function remove(t) {
    if (!(await customConfirm(`ลบ "${t.name}" ออกจากแผน? ประวัติการรันที่มีอยู่จะยังเก็บไว้`))) return;
    try { await perfApi(projectId, `/tests/${t.test_id}`, "DELETE"); dispatch("refresh"); } catch (e) { toast(e.message, "error"); }
  }
</script>

<section class="pf-card">
  <div class="pf-row pf-between">
    <div class="pf-grow"><h3>ให้ AI อ่านเอกสารแล้ววางแผน Performance Test</h3>
      <p class="pf-muted">AI อ่าน Requirement ในคลังของโครงการ บอกว่าควรทดสอบอะไร เพราะอะไร และจับคู่ API กับเมนูให้</p></div>
    <button class="pf-btn" on:click={chooseDocs} disabled={!!job} aria-expanded={choosing}>{picked.length ? `เลือกไว้ ${picked.length} เอกสาร` : "เอกสาร: ทุก Requirement"}</button>
    <button class="pf-btn primary" on:click={analyze} disabled={!!job}>{#if job}<span class="pf-spin"></span>{/if}{job ? "กำลังวิเคราะห์" : overview.tests.length ? "✨ วิเคราะห์ใหม่" : "✨ เริ่มวิเคราะห์"}</button>
  </div>
  {#if job}<p class="pf-muted" role="status">{job.step} · อาจใช้เวลาหลายนาที เปลี่ยนไปเมนูอื่นได้</p>{/if}
  {#if choosing && docs}
    <div class="docs">{#each docs as d (d.id)}<label class="pf-check"><input type="checkbox" value={d.id} bind:group={picked} /><span>{d.name} <span class="pf-muted">{d.doc_category || ""}</span></span></label>
      {:else}<span class="pf-muted">โครงการนี้ยังไม่มีเอกสารในคลัง</span>{/each}</div>
    {#if picked.length}<button class="pf-btn ghost" on:click={() => (picked = [])}>ล้างการเลือก (ใช้ทุก Requirement)</button>{/if}
  {/if}
  {#if analysis.at}
    <p class="pf-muted">วิเคราะห์ล่าสุด {when(analysis.at)} · เอกสาร {analysis.documents?.length || 0} ฉบับ · Requirement {num(analysis.requirements)} ข้อ · API {num(analysis.apis)} เส้น</p>
    {#if partial.length}<p class="pf-muted">⚠ อ่านไม่ครบเพราะเอกสารยาว: {partial.map((d) => `${d.name} (${d.read === "part" ? "อ่านส่วนต้นและช่วงที่พูดถึง Performance" : "ยังไม่ได้อ่าน"})`).join(", ")}</p>{/if}
    {#if analysis.gaps?.length}<details><summary>เอกสารยังขาดข้อมูล {analysis.gaps.length} เรื่อง ควรถามทีม</summary><ul>{#each analysis.gaps as g}<li>{g}</li>{/each}</ul></details>{/if}
  {/if}
</section>

{#if !overview.k6_ready}<div class="pf-note">เซิร์ฟเวอร์นี้ยังไม่ได้ติดตั้ง k6 จึงกดรันไม่ได้ แต่ดาวน์โหลดสคริปต์ไปรันเองได้</div>{/if}
{#if !overview.sites.length}<div class="pf-note">โครงการนี้ยังไม่ได้ตั้งค่า URL ของเว็บ กรุณาเพิ่มในการตั้งค่าโครงการก่อนกดรัน</div>{/if}

<div class="pf-row pf-between">
  <label class="pf-row">เมนู <select class="pf-input menu" bind:value={menu}><option value="">ทั้งหมด ({overview.tests.length} การทดสอบ)</option>{#each testMenus as m}<option>{m}</option>{/each}</select></label>
  <span class="pf-grow"></span><button class="pf-btn" on:click={() => dispatch("explore")}>🧭 ให้ Agent เปิดเว็บหา API</button>
  <button class="pf-btn" on:click={() => dispatch("edit", { test: {} })}>+ เพิ่มการทดสอบเอง</button>
</div>

{#each groups as [name, tests] (name)}
  <section class="group">
    <h3>{name} <span class="pf-muted">{tests.length} การทดสอบ</span></h3>
    {#each tests as t (t.test_id)}
      {@const v = verdictOf(t.last_run)}
      <article class="pf-card">
        <div class="pf-row pf-between">
          <div class="pf-grow">
            <div class="pf-row"><b>{t.name}</b>
              {#if t.last_run}<button class="pf-badge link {v[1]}" title="เปิดผลล่าสุด" on:click={() => dispatch("open", t.last_run.run_id)}>{v[0]}</button>{:else}<span class="pf-badge none">{v[0]}</span>{/if}
              {#if PRIORITY[t.priority]}<span class="pf-badge none">{PRIORITY[t.priority]}</span>{/if}</div>
            <p class="pf-muted">{TEST_TYPES[t.config.test_type]?.[0]} · {num(t.config.vus)} ผู้ใช้ · {num(totalSeconds(t.config))} วินาที · API {t.config.steps.length} เส้น{t.dataset.rows?.length ? ` · ข้อมูล ${num(t.dataset.rows.length)} แถว` : ""}</p>
          </div>
          <button class="pf-btn ghost" aria-expanded={!!open[t.test_id]} on:click={() => (open[t.test_id] = !open[t.test_id])}>{open[t.test_id] ? "ซ่อน" : "รายละเอียด"}</button>
          <button class="pf-btn" on:click={() => dispatch("edit", { test: t })}>แก้ไข</button>
          <button class="pf-btn primary" disabled={!!t.problems.length || !overview.k6_ready || overview.busy} title={overview.busy ? "มีการทดสอบอื่นกำลังรัน" : ""} on:click={() => dispatch("run", t)}>▶ รัน</button>
        </div>
        {#each t.problems as p}<div class="problem">⚠ {p} <button class="pf-btn ghost" on:click={() => dispatch("edit", { test: t, tab: p.includes("ข้อมูลทดสอบ") ? "data" : p.includes("API") ? "apis" : "load" })}>แก้ตรงนี้</button></div>{/each}
        {#if open[t.test_id]}
          <div class="more">
            {#if t.reason}<p>{t.reason}</p>{/if}
            {#each t.evidence as e}<blockquote>“{e.quote}” <cite>{e.doc}</cite></blockquote>{/each}
            {#if t.source === "ai" && !t.evidence.length}<p class="pf-muted">AI แนะนำเอง ไม่พบข้อความในเอกสารที่ยืนยัน</p>{/if}
            <ul>{#each t.config.steps as s}<li><span class="pf-method">{s.method}</span> <span class="pf-code">{s.path}</span></li>{/each}</ul>
            <p>ผ่านเมื่อ: {t.config.thresholds.map((r) => `${METRICS[r.metric]?.[0]} ${OPERATORS[r.operator]} ${num(r.value, 2)} ${METRICS[r.metric]?.[1]}${{ document: " (จากเอกสาร)", ai: " (AI แนะนำ)", agent: " (Agent แนะนำ)" }[r.source] || ""}`).join(" และ ") || "ยังไม่ได้ตั้งเกณฑ์"}</p>
            <button class="pf-btn ghost" on:click={() => remove(t)}>ลบออกจากแผน</button>
          </div>
        {/if}
      </article>
    {/each}
  </section>
{:else}
  <div class="pf-card empty"><h3>ยังไม่มีแผนทดสอบ</h3><p class="pf-muted">กด "เริ่มวิเคราะห์" ให้ AI อ่านเอกสาร ให้ Agent เปิดเว็บหา API หรือเพิ่มการทดสอบเอง</p></div>
{/each}

<style>
  .docs { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 8px 16px; max-height: 220px; overflow-y: auto; margin-top: 12px; }
  .menu { width: auto; max-width: 320px; }
  .group { display: flex; flex-direction: column; gap: 10px; }
  .link { cursor: pointer; font-family: inherit; }
  .problem { margin-top: 8px; font-size: 13px; color: #fde9b8; }
  .more { margin-top: 12px; padding-top: 12px; border-top: 1px solid var(--glass-border); line-height: 1.7; }
  blockquote { margin: 8px 0; padding-left: 12px; border-left: 3px solid #7c3aed; color: #dbe4ff; }
  cite { color: var(--text-muted); font-style: normal; font-size: 12.5px; }
  ul { margin: 8px 0; padding-left: 20px; }
  details { margin-top: 8px; font-size: 13px; }
  summary { cursor: pointer; }
  .empty { text-align: center; padding: 36px 18px; }
</style>
