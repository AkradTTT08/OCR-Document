<script>
  import { createEventDispatcher, onDestroy } from "svelte";
  import { toast } from "../toastStore.js";
  import PerfExploreDialog from "./PerfExploreDialog.svelte";
  import { num, perfApi, when } from "./perfApi.js";

  export let projectId;
  export let overview;

  const dispatch = createEventDispatcher();
  const STATUS = { pending: ["รอเปิด", "none"], running: ["กำลังเปิด", "live"], done: ["เปิดแล้ว", "good"], error: ["เปิดไม่สำเร็จ", "bad"], skipped: ["ข้าม", "none"] };
  let job = null, shot = "", asking = false, sending = false, timer, gone = false, following = "";
  onDestroy(() => { gone = true; clearTimeout(timer); });

  $: last = overview.explored || {};
  $: if (overview.explore_job && overview.explore_job !== following) follow(overview.explore_job);
  $: opened = (job?.menus || []).filter((m) => ["done", "error"].includes(m.status)).length;
  $: total = (job?.menus || []).filter((m) => m.status !== "skipped").length;
  $: problems = (last.menus || []).filter((m) => m.status === "error");
  $: skipped = (last.menus || []).filter((m) => m.status === "skipped");

  async function follow(id, misses = 0) {
    following = id;
    let again = 1500;
    try {
      const d = await perfApi(projectId, `/explore/${id}?shot=${job?.shot_no || 0}`);
      if (gone) return;
      misses = 0;
      if (d.shot) shot = d.shot;
      if (["running", "waiting_login"].includes(d.status)) job = d;
      else {
        again = 0;
        if (d.status === "done") toast(`พบ API ${d.result.apis} เส้น จาก ${d.result.opened} เมนู และเพิ่มการทดสอบให้ ${d.result.added} รายการ`, "success");
        else if (d.status === "stopped") toast("หยุดสำรวจแล้ว ยังไม่พบ API จึงไม่ได้บันทึก", "info");
        else toast(d.error, "error", 9000);
        finish();
      }
    } catch (e) {
      if (gone) return;
      if (e.status === 404 || ++misses > 15) { again = 0; toast(e.message, "error"); finish(); }
    }
    if (again) timer = setTimeout(() => follow(id, misses), again);
  }
  function finish() { overview.explore_job = null; following = ""; job = null; shot = ""; sending = false; dispatch("refresh"); }
  async function tell(what) {
    sending = true;
    try { await perfApi(projectId, `/explore/${following}/${what}`, "POST", {}); } catch (e) { toast(e.message, "error"); }
    finally { if (what !== "stop") sending = false; }
  }
</script>

<section class="pf-card">
  <div class="pf-row pf-between">
    <div class="pf-grow"><h3>ให้ Agent เปิดเว็บแล้วดูว่าเมนูไหนใช้ API ไหน</h3>
      <p class="pf-muted">Agent เปิดเบราว์เซอร์ที่ติดตั้ง Extension ของ Spectra ไว้แล้ว กดเมนูทีละเมนู จากนั้นแนะนำว่าควรทดสอบเส้นไหนและแบบใด ไม่ต้องใช้เครดิต AI</p></div>
    {#if job}<button class="pf-btn danger" disabled={sending} on:click={() => tell("stop")}>■ หยุดและเก็บผลที่ได้</button>
    {:else}<button class="pf-btn primary" disabled={!overview.sites.length} on:click={() => (asking = true)}>🧭 {last.at ? "สำรวจใหม่" : "เริ่มสำรวจ"}</button>{/if}
  </div>

  {#if !overview.sites.length}<div class="pf-note gap">โครงการนี้ยังไม่ได้ตั้งค่า URL ของเว็บ กรุณาเพิ่มในการตั้งค่าโครงการก่อน</div>{/if}

  {#if job}
    <div class="pf-row gap" role="status"><span class="pf-spin"></span><span>{job.step}</span>{#if total}<span class="pf-muted">เปิดแล้ว {opened} จาก {total} เมนูที่พบ</span>{/if}</div>
    {#if job.status === "waiting_login"}<div class="pf-note gap">ล็อกอินในหน้าต่างเบราว์เซอร์ที่เปิดขึ้น เมื่อเข้าระบบแล้วกดปุ่มนี้ <button class="pf-btn primary" disabled={sending} on:click={() => tell("logged-in")}>ล็อกอินแล้ว เริ่มสำรวจ</button></div>{/if}
    <div class="watch gap">
      <div class="screen">{#if shot}<img src={shot} alt="หน้าจอที่ Agent กำลังเปิด" />{:else}<span class="pf-muted">รอภาพหน้าจอ</span>{/if}</div>
      <ol>{#each [...job.menus].filter((m) => m.status !== "skipped").reverse().sort((a, b) => (b.status === "running") - (a.status === "running") || (a.status === "pending") - (b.status === "pending")) as m (m.menu)}
        <li><span class="pf-badge {STATUS[m.status]?.[1]}">{STATUS[m.status]?.[0]}</span><span class="name">{m.menu}{#if m.note}<span class="pf-muted"> {m.note}</span>{/if}</span>{#if m.status === "done"}<span class="pf-muted n">{m.apis} API</span>{/if}</li>{/each}</ol>
    </div>
  {:else if last.at}
    <p class="pf-muted gap">สำรวจล่าสุด {when(last.at)} ที่ {last.site} · เปิด {num(last.opened)} เมนู · พบ API {num(last.apis)} เส้น · แนะนำให้ทดสอบ {num(last.picked)} เส้น</p>
    {#if last.tests?.added}<div class="pf-row gap"><span>เพิ่มการทดสอบลงแผนให้แล้ว {last.tests.added} รายการ</span><button class="pf-btn" on:click={() => dispatch("plan")}>ดูแผนทดสอบ</button></div>{/if}
    {#if last.ended || last.not_opened}<div class="pf-note gap">สำรวจไม่ครบ{last.ended ? `: ${last.ended}` : ""}{last.not_opened ? ` ยังไม่ได้เปิด ${last.not_opened} เมนู` : ""}</div>{/if}
    {#if last.login_note}<p class="pf-muted">{last.login_note}</p>{/if}
    {#if problems.length || skipped.length || last.blocked?.length || last.other_hosts?.length}
      <details class="gap"><summary>สิ่งที่ Agent ไม่ได้เปิดหรือไม่ได้เก็บ</summary>
        {#if problems.length}<b>เปิดไม่สำเร็จ {problems.length} เมนู</b><ul>{#each problems as m}<li>{m.menu}: {m.note}</li>{/each}</ul>{/if}
        {#if skipped.length}<b>ข้าม {skipped.length} เมนู</b><ul>{#each skipped as m}<li>{m.menu}: {m.note}</li>{/each}</ul>{/if}
        {#if last.blocked?.length}<b>คำขอที่หยุดไว้เพราะอาจเปลี่ยนข้อมูล</b><ul>{#each last.blocked as b}<li><span class="pf-method">{b.method}</span> <span class="pf-code">{b.path}</span> ({b.menu})</li>{/each}</ul>{/if}
        {#if last.other_hosts?.length}<b>เว็บอื่นที่ไม่ได้เก็บ</b><p class="pf-code">{last.other_hosts.join(", ")}</p><p class="pf-muted">ถ้าเป็น API ของโครงการนี้ ให้เพิ่ม URL ในการตั้งค่าโครงการแล้วสำรวจใหม่</p>{/if}
      </details>
    {/if}
  {/if}
</section>

{#if asking}<PerfExploreDialog {projectId} {overview} on:close={() => (asking = false)} on:started={(e) => { asking = false; job = { step: "กำลังเริ่ม", menus: [], shot_no: 0 }; overview.explore_job = e.detail; }} />{/if}

<style>
  .gap { margin-top: 12px; }
  .watch { display: grid; grid-template-columns: minmax(0, 3fr) minmax(220px, 2fr); gap: 14px; }
  .screen { display: grid; place-items: center; aspect-ratio: 16 / 10; border: 1px solid var(--glass-border); border-radius: var(--radius-sm); background: #050814; overflow: hidden; }
  .screen img { width: 100%; height: 100%; object-fit: contain; }
  ol { list-style: none; margin: 0; padding: 0; max-height: 360px; overflow-y: auto; }
  li { line-height: 1.7; }
  ol li { display: flex; align-items: center; gap: 8px; padding: 5px 0; border-bottom: 1px solid var(--glass-border); font-size: 13px; }
  .name { flex: 1; min-width: 0; overflow-wrap: anywhere; }
  .n { white-space: nowrap; }
  ul { margin: 4px 0 12px; padding-left: 20px; }
  details { font-size: 13px; }
  summary { cursor: pointer; margin-bottom: 8px; }
  @media (max-width: 760px) { .watch { grid-template-columns: 1fr; } }
</style>
