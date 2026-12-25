<script>
  import { createEventDispatcher } from "svelte";
  import { toast } from "../toastStore.js";
  import { perfApi } from "./perfApi.js";

  export let projectId;
  export let overview;

  const dispatch = createEventDispatcher();
  const NONE = "ยังไม่ระบุเมนู";
  const BASIS = { page: ["เห็นการเรียกจริง", "good"], requirement: ["จับคู่จาก Requirement", "none"], ai: ["AI จับคู่จากเอกสาร", "none"], manual: ["ผู้ใช้กำหนด", "none"] };
  let search = "", editing = "", value = "", saving = false;

  $: found = overview.apis.filter((a) => `${a.key} ${a.name} ${a.menus.join(" ")}`.toLowerCase().includes(search.trim().toLowerCase()));
  $: groups = Object.entries(found.reduce((g, a) => { for (const m of a.menus.length ? a.menus : [NONE]) (g[m] ||= []).push(a); return g; }, {}))
    .sort(([a], [b]) => (a === NONE) - (b === NONE) || a.localeCompare(b, "th"));
  $: unknown = overview.apis.filter((a) => !a.menus.length).length;

  async function save(a) {
    saving = true;
    try {
      await perfApi(projectId, "/menus", "PUT", { changes: [{ key: a.key, menus: value.split(",") }] });
      editing = "";
      dispatch("refresh");
    } catch (e) { toast(e.message, "error"); }
    finally { saving = false; }
  }
</script>

<section class="pf-card">
  <div class="pf-row pf-between"><div class="pf-grow"><h3>API ไหนใช้กับเมนูไหน</h3>
    <p class="pf-muted">มี API {overview.apis.length} เส้น จับคู่แล้ว {overview.apis.length - unknown} เส้น{unknown ? ` ยังไม่ระบุ ${unknown} เส้น` : ""} · AI จับคู่ให้ตอนวิเคราะห์เอกสาร และแก้เองได้</p></div>
    <input class="pf-input search" bind:value={search} placeholder="ค้นหา API หรือเมนู" aria-label="ค้นหา API หรือเมนู" /></div>
  <p class="pf-muted">ให้แม่นที่สุด: เปิด Chrome Extension ของ Spectra แล้วกดใช้งานเมนูจริง ระบบจะรู้ว่า API ถูกเรียกจากหน้าไหน จากนั้นกดวิเคราะห์ใหม่</p>
</section>

<datalist id="pf-all-menus">{#each overview.menus as m}<option value={m.menu}></option>{/each}</datalist>
{#each groups as [menu, apis] (menu)}
  <section class="pf-card">
    <h4>{menu} <span class="pf-muted">{apis.length} เส้น</span></h4>
    <div class="pf-table-wrap"><table class="pf-table"><tbody>
      {#each apis as a (a.key)}
        <tr>
          <td class="m"><span class="pf-method">{a.method}</span></td>
          <td><span class="pf-code">{a.path}</span><div class="pf-muted">{a.name}</div>{#if a.guessed}<div class="pf-muted">⚠ เอกสารไม่ได้บอก path จริง ใช้รันไม่ได้จนกว่าจะแก้</div>{/if}</td>
          <td>{#if BASIS[a.basis]}<span class="pf-badge {BASIS[a.basis][1]}">{BASIS[a.basis][0]}</span>{/if}{#if a.detail}<div class="pf-muted">{a.detail}</div>{/if}</td>
          <td class="e">
            {#if editing === `${menu}|${a.key}`}
              <form class="pf-row" on:submit|preventDefault={() => save(a)}><input class="pf-input" list="pf-all-menus" bind:value aria-label="เมนู คั่นด้วย ," placeholder="เมนู 1, เมนู 2" />
                <button class="pf-btn primary" disabled={saving}>บันทึก</button><button type="button" class="pf-btn ghost" on:click={() => (editing = "")}>ยกเลิก</button></form>
            {:else}<button class="pf-btn ghost" on:click={() => { editing = `${menu}|${a.key}`; value = a.menus.join(", "); }}>แก้เมนู</button>{/if}
          </td>
        </tr>
      {/each}
    </tbody></table></div>
  </section>
{:else}
  <div class="pf-card">{overview.apis.length ? "ไม่พบ API ที่ค้นหา" : "โครงการนี้ยังไม่มี API: นำเข้าไฟล์ OpenAPI/Postman ที่เมนู API Collections หรือ Sync จาก Chrome Extension"}</div>
{/each}

<style>
  .search { width: 260px; }
  .m { width: 64px; }
  .e { text-align: right; min-width: 110px; }
</style>
