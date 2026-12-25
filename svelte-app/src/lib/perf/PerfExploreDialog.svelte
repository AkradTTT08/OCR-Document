<script>
  import { createEventDispatcher, onMount } from "svelte";
  import { perfApi } from "./perfApi.js";

  export let projectId;
  export let overview;

  const dispatch = createEventDispatcher();
  let site = overview.sites.find((s) => s.is_default)?.url || overview.sites[0].url;
  let login = "account", username = "", password = "", saved = null, max_menus = 40, show_window = false, press_search = true;
  let allowed = false, production = false, busy = false, error = "", dialog;
  onMount(() => dialog?.focus());
  $: chosen = overview.sites.find((s) => s.url === site);
  $: account(site);
  $: ready = allowed && (!chosen?.production || production) && (login !== "account" || saved || (username.trim() && password));

  async function account(url) {
    saved = null;
    try { const d = await perfApi(projectId, `/explore/account?site=${encodeURIComponent(url)}`); if (url === site) saved = d.saved; }
    catch { if (url === site) saved = false; }
  }
  async function start() {
    busy = true; error = "";
    try {
      const d = await perfApi(projectId, "/explore", "POST", { site, login, max_menus, show_window, press_search, confirm_allowed: allowed, confirm_production: production,
        ...(login === "account" ? { username, password } : {}) });
      password = "";
      dispatch("started", d.job_id);
    } catch (e) { error = e.message; busy = false; }
  }
</script>

<svelte:window on:keydown={(e) => e.key === "Escape" && !busy && dispatch("close")} />
<div class="pf-backdrop">
  <div class="pf-modal small" role="dialog" aria-modal="true" aria-labelledby="pf-explore-title" tabindex="-1" bind:this={dialog}>
    <header><h3 id="pf-explore-title">ให้ Agent สำรวจเมนู</h3></header>
    <div class="pf-body">
      <label class="pf-field"><span>เว็บที่จะเปิด</span><select class="pf-input" bind:value={site}>{#each overview.sites as s}<option value={s.url}>{s.name} · {s.url}</option>{/each}</select></label>
      <div class="pf-field" role="radiogroup" aria-label="การล็อกอิน"><span>การล็อกอิน</span>
        <label class="pf-check"><input type="radio" value="account" bind:group={login} /><span>ใช้บัญชีทดสอบ</span></label>
        {#if overview.can_show_window}<label class="pf-check"><input type="radio" value="hand" bind:group={login} /><span>ฉันล็อกอินเอง <span class="pf-muted">เปิดหน้าต่างบนเครื่องที่รัน Spectra เหมาะกับเว็บที่มี OTP หรือ SSO</span></span></label>{/if}
        <label class="pf-check"><input type="radio" value="none" bind:group={login} /><span>เว็บนี้ไม่ต้องล็อกอิน</span></label></div>
      {#if login === "account"}
        <p class="pf-muted">{saved === null ? "กำลังตรวจบัญชีที่บันทึกไว้..." : saved ? "มีบัญชีทดสอบของเว็บนี้บันทึกไว้แล้ว เว้นว่างเพื่อใช้บัญชีนั้น หรือใส่บัญชีอื่น" : "ยังไม่มีบัญชีที่บันทึกไว้สำหรับเว็บนี้ กรุณาใส่บัญชีทดสอบ (ใช้ครั้งนี้แล้วทิ้ง ไม่ถูกบันทึก)"}</p>
        <div class="pf-grid"><label class="pf-field"><span>ชื่อผู้ใช้</span><input class="pf-input" autocomplete="off" bind:value={username} /></label>
          <label class="pf-field"><span>รหัสผ่าน</span><input class="pf-input" type="password" autocomplete="new-password" bind:value={password} /></label></div>
      {/if}
      <label class="pf-field"><span>เปิดไม่เกินกี่เมนู</span><select class="pf-input" bind:value={max_menus}>{#each [10, 20, 40, 80] as n}<option value={n}>{n} เมนู</option>{/each}</select></label>
      <label class="pf-check"><input type="checkbox" bind:checked={press_search} /><span>กดปุ่ม “ค้นหา” ในแต่ละเมนูด้วย <span class="pf-muted">หลายเมนูเรียก API หลังกดค้นหาเท่านั้น</span></span></label>
      {#if overview.can_show_window && login !== "hand"}<label class="pf-check"><input type="checkbox" bind:checked={show_window} /><span>เปิดหน้าต่างเบราว์เซอร์ให้เห็นบนเครื่องที่รัน Spectra <span class="pf-muted">ถ้าไม่เลือก ดูภาพหน้าจอสดได้ที่หน้านี้</span></span></label>{/if}
      <p class="pf-muted">Agent ข้ามเมนูที่ลบ อนุมัติ หรือออกจากระบบ และหยุดคำขอที่น่าจะแก้ข้อมูลก่อนส่ง แต่ควรใช้บัญชีทดสอบเสมอ</p>
      <label class="pf-check"><input type="checkbox" bind:checked={allowed} /><span>ฉันได้รับอนุญาตให้เปิดเว็บนี้ด้วยระบบอัตโนมัติ</span></label>
      {#if chosen?.production}<div class="pf-note bad">เว็บนี้น่าจะเป็น<b>ระบบที่ลูกค้าใช้งานจริง</b>
        <label class="pf-check"><input type="checkbox" bind:checked={production} /><span>ยืนยันว่าต้องการให้ Agent เปิดระบบจริง</span></label></div>{/if}
      {#if error}<div class="pf-note bad" role="alert">{error}</div>{/if}
    </div>
    <footer><button class="pf-btn" on:click={() => dispatch("close")} disabled={busy}>ยกเลิก</button>
      <button class="pf-btn primary" on:click={start} disabled={!ready || busy}>{busy ? "กำลังเริ่ม..." : "เริ่มสำรวจ"}</button></footer>
  </div>
</div>
