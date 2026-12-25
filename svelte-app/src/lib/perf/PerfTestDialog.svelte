<script>
  import { createEventDispatcher, onMount } from "svelte";
  import { toast } from "../toastStore.js";
  import PerfDataEditor from "./PerfDataEditor.svelte";
  import { METRICS, TEST_TYPES, download, perfApi, totalSeconds } from "./perfApi.js";

  export let projectId;
  export let test; // a saved test, or {} for a new one
  export let overview;
  export let tab = "load";

  const dispatch = createEventDispatcher();
  const copy = (v) => JSON.parse(JSON.stringify(v));
  let t = copy({
    name: "", menu: "", dataset: {},
    config: { base_url: overview.sites.find((s) => s.is_default)?.url || overview.sites[0]?.url || "", test_type: "load", vus: 10, duration: 30, ramp_up: 10, ramp_down: 5, steps: [],
      thresholds: [{ metric: "http_req_duration_p95", operator: "<=", value: 2000 }, { metric: "http_req_failed", operator: "<=", value: 1 }] },
    ...test
  });
  t.dataset = { columns: [], rows: [], fields: [], ...t.dataset };
  const before = JSON.stringify(t);
  let saving = false, search = "", script = "", scriptError = "", dialog, askClose = false;

  onMount(() => dialog?.focus());
  const TABS = [["load", "1. โหลดและเกณฑ์"], ["apis", "2. API"], ["data", "3. ข้อมูลทดสอบ"], ["script", "4. สคริปต์"]];
  $: menus = [...new Set(overview.menus.map((m) => m.menu))];
  $: siteKnown = overview.sites.some((s) => s.url === t.config.base_url);
  $: chosen = new Set(t.config.steps.flatMap((s) => [`${s.method} ${s.path}`, `${s.method} ${s.path.split("?")[0]}`]));
  $: found = overview.apis
    .filter((a) => `${a.key} ${a.name} ${a.menus.join(" ")}`.toLowerCase().includes(search.trim().toLowerCase()))
    .sort((a, b) => Number(b.menus.includes(t.menu)) - Number(a.menus.includes(t.menu)));
  $: if (tab === "script") preview(t);

  const addStep = (a) => (t.config.steps = [...t.config.steps, { method: a.method, path: a.query && !a.path.includes("?") ? `${a.path}?${a.query}` : a.path, name: a.name, body: a.body || "", headers: {}, expected_status: [] }]);
  const dropStep = (i) => (t.config.steps = t.config.steps.filter((_, n) => n !== i));

  async function preview(value) {
    try { script = (await perfApi(projectId, "/script", "POST", { config: value.config, dataset: value.dataset })).script; scriptError = ""; }
    catch (e) { script = ""; scriptError = e.message; }
  }
  async function save() {
    saving = true;
    try {
      const d = await perfApi(projectId, t.test_id ? `/tests/${t.test_id}` : "/tests", t.test_id ? "PUT" : "POST", { name: t.name, menu: t.menu, config: t.config, dataset: t.dataset });
      toast("บันทึกการทดสอบแล้ว", "success");
      dispatch("saved", d.test);
    } catch (e) { toast(e.message, "error"); }
    finally { saving = false; }
  }
  function close() {
    if (JSON.stringify(t) !== before && !askClose) askClose = true;
    else dispatch("close");
  }
</script>

<svelte:window on:keydown={(e) => e.key === "Escape" && close()} />
<div class="pf-backdrop">
  <div class="pf-modal" role="dialog" aria-modal="true" aria-labelledby="pf-test-title" tabindex="-1" bind:this={dialog}>
    <header><h3 id="pf-test-title">{t.test_id ? "แก้ไขการทดสอบ" : "เพิ่มการทดสอบ"}</h3><button class="pf-btn ghost" aria-label="ปิด" on:click={close}>✕</button></header>
    <div class="pf-body">
      <div class="pf-grid two">
        <label class="pf-field"><span>ชื่อการทดสอบ</span><input class="pf-input" bind:value={t.name} placeholder="เช่น ค้นหาใบสั่งซื้อพร้อมกัน 50 คน" /></label>
        <label class="pf-field"><span>เมนู / ส่วนของระบบ</span><input class="pf-input" list="pf-menus" bind:value={t.menu} placeholder="เลือกหรือพิมพ์ชื่อเมนู" /></label>
        <datalist id="pf-menus">{#each menus as m}<option value={m}></option>{/each}</datalist>
      </div>
      <div class="pf-tabs" role="tablist">{#each TABS as [k, label]}<button class="pf-tab" role="tab" aria-selected={tab === k} on:click={() => (tab = k)}>{label}</button>{/each}</div>

      {#if tab === "load"}
        <label class="pf-field"><span>เว็บที่จะทดสอบ (มาจากการตั้งค่าโครงการ)</span>
          <select class="pf-input" bind:value={t.config.base_url}>
            {#if !siteKnown}<option value={t.config.base_url}>{t.config.base_url || "ยังไม่ได้ตั้งค่า URL ในโครงการ"}</option>{/if}
            {#each overview.sites as s}<option value={s.url}>{s.name} · {s.url}{s.production ? " (ระบบจริง)" : ""}</option>{/each}
          </select></label>
        <div class="types" role="radiogroup" aria-label="รูปแบบการยิง">
          {#each Object.entries(TEST_TYPES) as [k, [label, help]]}
            <label class="type" class:on={t.config.test_type === k}><input type="radio" value={k} bind:group={t.config.test_type} /><b>{label}</b><small>{help}</small></label>
          {/each}
        </div>
        <div class="pf-grid">
          <label class="pf-field"><span>ผู้ใช้พร้อมกัน (สูงสุด {overview.limits.max_vus})</span><input class="pf-input" type="number" min="1" max={overview.limits.max_vus} bind:value={t.config.vus} /></label>
          <label class="pf-field"><span>เวลายิงหลัก (วินาที)</span><input class="pf-input" type="number" min="1" bind:value={t.config.duration} /></label>
          <label class="pf-field"><span>ค่อยๆ เพิ่มผู้ใช้ (วินาที)</span><input class="pf-input" type="number" min="0" bind:value={t.config.ramp_up} /></label>
          <label class="pf-field"><span>ค่อยๆ ลดผู้ใช้ (วินาที)</span><input class="pf-input" type="number" min="0" bind:value={t.config.ramp_down} /></label>
        </div>
        <p class="pf-muted">ใช้เวลารวม {totalSeconds(t.config)} วินาที (ระบบจำกัด {overview.limits.max_seconds} วินาที)</p>
        <h4>เกณฑ์ที่ถือว่าผ่าน</h4>
        {#each t.config.thresholds as r, i}
          <div class="rule">
            <select class="pf-input" aria-label="ตัววัด" bind:value={r.metric} on:change={() => (r.source = "")}>{#each Object.entries(METRICS) as [k, [label, unit]]}<option value={k}>{label} ({unit})</option>{/each}</select>
            <select class="pf-input" aria-label="เงื่อนไข" bind:value={r.operator} on:change={() => (r.source = "")}><option value="<=">ไม่เกิน</option><option value="<">น้อยกว่า</option><option value=">=">อย่างน้อย</option><option value=">">มากกว่า</option></select>
            <input class="pf-input" aria-label="ค่าเป้าหมาย" type="number" min="0" step="any" bind:value={r.value} on:input={() => (r.source = "")} />
            <button class="pf-btn ghost" aria-label="ลบเกณฑ์" on:click={() => (t.config.thresholds = t.config.thresholds.filter((_, n) => n !== i))}>✕</button>
          </div>
        {/each}
        <div><button class="pf-btn" on:click={() => (t.config.thresholds = [...t.config.thresholds, { metric: "http_req_duration_p95", operator: "<=", value: 1000 }])}>+ เพิ่มเกณฑ์</button></div>
        {#if !t.config.thresholds.length}<div class="pf-note">ไม่มีเกณฑ์ ระบบจะแสดงตัวเลขแต่ไม่ตัดสินว่าผ่านหรือไม่</div>{/if}
      {:else if tab === "apis"}
        <h4>API ที่จะยิงตามลำดับ</h4>
        {#each t.config.steps as s, i}
          <div class="step">
            <div class="pf-row"><b>{i + 1}</b><span class="pf-method">{s.method}</span><input class="pf-input pf-grow pf-code" aria-label="path" bind:value={s.path} />
              <button class="pf-btn ghost" aria-label="เลื่อนขึ้น" disabled={i === 0} on:click={() => { const l = t.config.steps; [l[i - 1], l[i]] = [l[i], l[i - 1]]; t.config.steps = l; }}>↑</button>
              <button class="pf-btn ghost" aria-label="เอาออก" on:click={() => dropStep(i)}>✕</button></div>
            {#if ["POST", "PUT", "PATCH", "DELETE"].includes(s.method)}
              {#if s.body_guess}<div class="pf-note">AI ร่าง body นี้จากเอกสาร กรุณาตรวจชื่อฟิลด์ก่อนรัน</div>{/if}
              <label class="pf-field"><span>Body (JSON) ใช้ {"{{ชื่อคอลัมน์}}"} แทนค่าจากข้อมูลทดสอบได้</span><textarea class="pf-input" bind:value={s.body} on:input={() => (s.body_guess = false)}></textarea></label>
            {/if}
            <label class="pf-field narrow"><span>Status ที่ถือว่าสำเร็จ (ว่าง = 200–299)</span>
              <input class="pf-input" value={(s.expected_status || []).join(", ")} placeholder="เช่น 200, 401" on:change={(e) => (s.expected_status = (e.target.value.match(/\d{3}/g) || []).map(Number))} /></label>
          </div>
        {:else}<div class="pf-muted">ยังไม่ได้เลือก API</div>{/each}
        <label class="pf-field"><span>เพิ่ม API จากโครงการ ({overview.apis.length} เส้น)</span><input class="pf-input" bind:value={search} placeholder="ค้นหาจาก path ชื่อ หรือเมนู" /></label>
        <div class="pick">
          {#each found.slice(0, 60) as a (a.key)}
            <button class="api" disabled={chosen.has(a.key)} on:click={() => addStep(a)}><span class="pf-method">{a.method}</span><span class="pf-code">{a.path}</span>
              <small>{a.menus.join(", ") || "ยังไม่ระบุเมนู"}{a.guessed ? " · เอกสารไม่ได้บอก path จริง" : ""}</small></button>
          {:else}<div class="pf-muted">ไม่พบ API</div>{/each}
          {#if found.length > 60}<div class="pf-muted">แสดง 60 จาก {found.length} เส้น พิมพ์เพื่อค้นหาให้แคบลง</div>{/if}
        </div>
      {:else if tab === "data"}
        <PerfDataEditor {projectId} steps={t.config.steps} bind:dataset={t.dataset} kinds={overview.field_kinds} maxRows={overview.limits.max_rows} />
      {:else}
        {#if scriptError}<div class="pf-note">{scriptError}</div>{:else}
          <div class="pf-row"><button class="pf-btn" on:click={() => navigator.clipboard.writeText(script).then(() => toast("คัดลอกสคริปต์แล้ว", "success"), () => toast("คัดลอกไม่ได้ กรุณาใช้ปุ่มดาวน์โหลด", "error"))}>คัดลอก</button>
            <button class="pf-btn" on:click={() => download("k6_performance_test.js", script)}>ดาวน์โหลด .js</button><span class="pf-muted">สคริปต์ปรับตามค่าที่ตั้งไว้ ไม่ต้องแก้เอง</span></div>
          <pre class="pf-pre">{script}</pre>{/if}
      {/if}
    </div>
    <footer>
      {#if askClose}<span class="pf-grow">ยังไม่ได้บันทึก</span><button class="pf-btn" on:click={() => dispatch("close")}>ทิ้งการแก้ไข</button>
      {:else}<button class="pf-btn" on:click={close}>ปิด</button>{/if}
      <button class="pf-btn primary" on:click={save} disabled={saving || !t.name.trim()}>{saving ? "กำลังบันทึก..." : "บันทึก"}</button>
    </footer>
  </div>
</div>

<style>
  .two { grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); }
  .types { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 8px; }
  .type { display: flex; flex-direction: column; gap: 3px; padding: 10px 12px; border: 1px solid var(--glass-border-light); border-radius: var(--radius-sm); cursor: pointer; font-size: 13px; }
  .type.on { border-color: #a78bfa; background: rgba(124, 58, 237, 0.16); }
  .type input { position: absolute; opacity: 0; }
  .type:focus-within { outline: 2px solid var(--primary-soft-text); }
  .type small { color: var(--text-muted); line-height: 1.45; }
  .rule { display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 1fr) minmax(0, 1fr) auto; gap: 8px; }
  .step { display: flex; flex-direction: column; gap: 10px; padding: 12px; border: 1px solid var(--glass-border); border-radius: var(--radius-sm); }
  .narrow { max-width: 280px; }
  .pick { display: flex; flex-direction: column; gap: 4px; max-height: 280px; overflow-y: auto; flex: none; }
  .api { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 10px; padding: 8px 10px; border: 1px solid var(--glass-border); border-radius: var(--radius-sm); background: none; color: var(--text-main); font: inherit; text-align: left; cursor: pointer; }
  .api:hover:not(:disabled) { background: rgba(148, 180, 255, 0.08); }
  .api:disabled { opacity: 0.45; cursor: default; }
  .api small { color: var(--text-muted); }
</style>
