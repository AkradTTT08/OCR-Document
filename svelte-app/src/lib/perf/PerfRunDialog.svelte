<script>
  import { createEventDispatcher, onMount } from "svelte";
  import { TEST_TYPES, num, perfApi, totalSeconds } from "./perfApi.js";

  export let projectId;
  export let test;

  const dispatch = createEventDispatcher();
  let allowed = false, writes = false, production = false, auth = "", busy = false, error = "", dialog;
  onMount(() => dialog?.focus());
  $: c = test.config;
  $: ready = allowed && (!test.writes.length || writes) && (!test.production || production);

  async function run() {
    busy = true; error = "";
    try {
      const d = await perfApi(projectId, `/tests/${test.test_id}/run`, "POST", { confirm_allowed: allowed, confirm_writes: writes, confirm_production: production, auth });
      auth = "";
      dispatch("started", d.run_id);
    } catch (e) { error = e.message; busy = false; }
  }
</script>

<svelte:window on:keydown={(e) => e.key === "Escape" && !busy && dispatch("close")} />
<div class="pf-backdrop">
  <div class="pf-modal small" role="dialog" aria-modal="true" aria-labelledby="pf-run-title" tabindex="-1" bind:this={dialog}>
    <header><h3 id="pf-run-title">รัน: {test.name}</h3></header>
    <div class="pf-body">
      <div>จะยิงไปที่ <b class="pf-code">{c.base_url}</b><br />{TEST_TYPES[c.test_type]?.[0]} · สูงสุด <b>{num(c.vus)} ผู้ใช้พร้อมกัน</b> · นาน <b>{num(totalSeconds(c))} วินาที</b> · API {c.steps.length} เส้น{#if test.dataset.rows?.length} · ข้อมูล {num(test.dataset.rows.length)} แถว{/if}</div>
      <label class="pf-check"><input type="checkbox" bind:checked={allowed} /><span>ฉันได้รับอนุญาตให้ทดสอบโหลดกับเว็บนี้ และแจ้งผู้ดูแลเว็บแล้ว</span></label>
      {#if test.writes.length}
        <div class="pf-note">การทดสอบนี้มี {test.writes.join(", ")} ซึ่งจะ<b>สร้าง แก้ไข หรือลบข้อมูลจริง</b>ทุกครั้งที่ยิง
          <label class="pf-check"><input type="checkbox" bind:checked={writes} /><span>เข้าใจ และข้อมูลที่เปลี่ยนไม่กระทบงานของผู้อื่น</span></label></div>
      {/if}
      {#if test.production}
        <div class="pf-note bad">เว็บนี้น่าจะเป็น<b>ระบบที่ลูกค้าใช้งานจริง</b> การยิงโหลดอาจทำให้ช้าหรือล่ม
          <label class="pf-check"><input type="checkbox" bind:checked={production} /><span>ยืนยันว่าต้องการยิงใส่ระบบจริง</span></label></div>
      {/if}
      <label class="pf-field"><span>Token สำหรับ API ที่ต้องล็อกอิน (ไม่บังคับ ใช้ครั้งนี้แล้วทิ้ง ไม่ถูกบันทึก)</span>
        <input class="pf-input" type="password" autocomplete="off" bind:value={auth} placeholder="Bearer ..." /></label>
      {#if error}<div class="pf-note bad" role="alert">{error}</div>{/if}
    </div>
    <footer><button class="pf-btn" on:click={() => dispatch("close")} disabled={busy}>ยกเลิก</button>
      <button class="pf-btn primary" on:click={run} disabled={!ready || busy}>{busy ? "กำลังเริ่ม..." : "▶ เริ่มรัน"}</button></footer>
  </div>
</div>

<style>.pf-note .pf-check { margin-top: 8px; }</style>
