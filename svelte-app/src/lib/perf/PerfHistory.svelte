<script>
  import { createEventDispatcher } from "svelte";
  import { customConfirm, toast } from "../toastStore.js";
  import { TEST_TYPES, ms, num, perfApi, verdictOf, when } from "./perfApi.js";

  export let projectId;
  export let overview;
  export let runs = [];
  export let limit = 200;

  const dispatch = createEventDispatcher();
  let menu = "";
  $: shown = runs.filter((r) => !menu || r.menu === menu);
  $: tested = overview.menus.filter((m) => m.runs);

  async function remove(r) {
    if (!(await customConfirm(`ลบผลการรัน "${r.name}" เมื่อ ${when(r.started_at)}? ลบแล้วกู้คืนไม่ได้`))) return;
    try { await perfApi(projectId, `/runs/${r.run_id}`, "DELETE"); dispatch("refresh"); } catch (e) { toast(e.message, "error"); }
  }
</script>

<section class="pf-card">
  <h3>ส่วนไหนของระบบทดสอบแล้วบ้าง</h3>
  <p class="pf-muted">ทดสอบแล้ว {tested.length} จาก {overview.menus.length} เมนู · กดชื่อเมนูเพื่อดูเฉพาะประวัติของเมนูนั้น</p>
  <div class="pf-table-wrap menus"><table class="pf-table">
    <thead><tr><th>เมนู / ส่วนของระบบ</th><th class="n">API</th><th class="n">แผนทดสอบ</th><th class="n">รันแล้ว</th><th>ผลล่าสุด</th><th>เมื่อ</th></tr></thead>
    <tbody>{#each [...overview.menus].sort((a, b) => b.runs - a.runs) as m (m.menu)}{@const v = verdictOf(m)}
      <tr><td><button class="name" aria-pressed={menu === m.menu} on:click={() => (menu = menu === m.menu ? "" : m.menu)}>{m.menu}</button></td><td class="n">{m.apis}</td><td class="n">{m.tests}</td><td class="n">{num(m.runs)}</td><td><span class="pf-badge {v[1]}">{v[0]}</span></td><td class="pf-muted">{when(m.last_run_at)}</td></tr>
    {:else}<tr><td colspan="6" class="pf-muted">ยังไม่มีเมนู กดวิเคราะห์เอกสารในแท็บแผนทดสอบก่อน</td></tr>{/each}</tbody>
  </table></div>
</section>

<section class="pf-card">
  <div class="pf-row pf-between"><h3>ประวัติการรัน {#if menu}<span class="pf-muted">เฉพาะ {menu}</span>{/if}</h3>{#if menu}<button class="pf-btn ghost" on:click={() => (menu = "")}>ดูทุกเมนู</button>{/if}</div>
  <div class="pf-table-wrap"><table class="pf-table">
    <thead><tr><th>เมื่อ</th><th>การทดสอบ</th><th>เมนู</th><th>แบบ</th><th class="n">ผู้ใช้</th><th class="n">คำขอ</th><th class="n">p95</th><th class="n">ล้มเหลว</th><th>ผล</th><th></th></tr></thead>
    <tbody>{#each shown as r (r.run_id)}{@const v = verdictOf(r)}
      <tr><td class="pf-muted">{when(r.started_at)}<br />{r.started_by}</td><td><button class="name" on:click={() => dispatch("open", r.run_id)}>{r.name}</button></td><td>{r.menu}</td><td>{TEST_TYPES[r.config.test_type]?.[0]}</td><td class="n">{r.config.vus}</td>
        <td class="n">{num(r.summary.requests)}</td><td class="n">{ms(r.summary.p95)}</td><td class="n">{r.summary.fail_rate == null ? "–" : `${num(r.summary.fail_rate, 2)}%`}</td><td><span class="pf-badge {v[1]}">{v[0]}</span></td>
        <td>{#if r.status !== "running"}<button class="pf-btn ghost" aria-label="ลบผลการรัน {r.name}" on:click={() => remove(r)}>ลบ</button>{/if}</td></tr>
    {:else}<tr><td colspan="10" class="pf-muted">ยังไม่มีการรัน</td></tr>{/each}</tbody>
  </table></div>
  {#if runs.length >= limit}<p class="pf-muted">แสดง {limit} ครั้งล่าสุด</p>{/if}
</section>

<style>
  .menus { max-height: 340px; overflow-y: auto; margin-top: 10px; }
  .name { padding: 0; border: 0; background: none; color: #c4b5fd; font: inherit; text-align: left; cursor: pointer; }
  .name:hover, .name[aria-pressed='true'] { text-decoration: underline; }
</style>
