<script>
  import { toast } from "../toastStore.js";
  import { num, parseCsv, perfApi } from "./perfApi.js";

  export let projectId;
  export let steps = [];
  export let dataset = { columns: [], rows: [], fields: [] };
  export let kinds = {};
  export let maxRows = 1000;

  let count = 50, busy = "", paste = "", showPaste = false, byAi = null;
  const VAR = /\{\{\s*([A-Za-z_]\w*)\s*\}\}/g;
  $: needed = [...new Set(steps.flatMap((s) => [s.path, s.body].flatMap((t) => [...String(t || "").matchAll(VAR)].map((m) => m[1]))))];
  $: missing = needed.filter((n) => !dataset.columns.includes(n) || !dataset.rows.length || dataset.rows.some((r) => !String(r[n] ?? "").trim()));
  $: fields = dataset.fields || [];

  const setFields = (list) => (dataset = { ...dataset, fields: list });
  const edit = (i, patch) => setFields(fields.map((f, n) => (n === i ? { ...f, ...patch } : f)));

  async function suggest() {
    busy = "suggest";
    try {
      const d = await perfApi(projectId, "/data/fields", "POST", { steps });
      if (!d.fields.length) return toast("API ที่เลือกไม่มีตัวแปร จึงไม่ต้องใช้ข้อมูลทดสอบ", "info");
      const kept = Object.fromEntries(fields.filter((f) => f.values?.length).map((f) => [f.name, f.values]));
      setFields(d.fields.map((f) => (kept[f.name] && !f.values.length ? { ...f, values: kept[f.name] } : f)));
      byAi = d.by_ai;
    } catch (e) { toast(e.message, "error"); }
    finally { busy = ""; }
  }
  async function generate() {
    busy = "generate";
    try {
      const d = await perfApi(projectId, "/data/generate", "POST", { fields, count });
      dataset = d.dataset;
      toast(`สร้างข้อมูล ${num(dataset.rows.length)} แถวแล้ว`, "success");
    } catch (e) { toast(e.message, "error"); }
    finally { busy = ""; }
  }
  function importText(text) {
    try {
      const d = parseCsv(text);
      if (d.rows.length > maxRows) throw new Error(`นำเข้าได้ไม่เกิน ${num(maxRows)} แถว (ไฟล์มี ${num(d.rows.length)} แถว)`);
      if (!d.columns.every((c) => /^[A-Za-z_]\w*$/.test(c))) throw new Error("ชื่อคอลัมน์ต้องเป็น a-z, 0-9 หรือ _ เช่น order_id");
      dataset = { ...d, fields };
      paste = ""; showPaste = false;
      toast(`นำเข้า ${num(d.rows.length)} แถวแล้ว`, "success");
    } catch (e) { toast(e.message, "error"); }
  }
  async function pick(e) {
    const file = e.target.files?.[0];
    if (file) importText(await file.text());
    e.target.value = "";
  }
</script>

<p class="pf-muted">แต่ละรอบการยิงจะใช้ข้อมูลแถวถัดไป เมื่อครบแล้ววนใหม่ ใช้ค่าใน path หรือ body ด้วยรูปแบบ <span class="pf-code">{"{{ชื่อคอลัมน์}}"}</span></p>
{#if needed.length}
  <div class="pf-row">API ที่เลือกต้องใช้:
    {#each needed as n}<span class="pf-badge {missing.includes(n) ? 'warn' : 'good'}">{missing.includes(n) ? "ยังไม่มี" : "✓"} {n}</span>{/each}</div>
{:else}<div class="pf-muted">API ที่เลือกไม่มีตัวแปร รันได้โดยไม่ต้องมีข้อมูลทดสอบ</div>{/if}

<div class="pf-row">
  <button type="button" class="pf-btn" on:click={suggest} disabled={!!busy || !needed.length}>{#if busy === "suggest"}<span class="pf-spin"></span>{/if}✨ ให้ AI เลือกชนิดข้อมูล</button>
  <button type="button" class="pf-btn" on:click={() => setFields([...fields, { name: `col${fields.length + 1}`, kind: "text", values: [] }])}>+ เพิ่มคอลัมน์</button>
  <label class="pf-btn">นำเข้าไฟล์ CSV<input type="file" accept=".csv,.tsv,.txt,text/csv" on:change={pick} hidden /></label>
  <button type="button" class="pf-btn" aria-expanded={showPaste} on:click={() => (showPaste = !showPaste)}>วางจาก Excel</button>
</div>
{#if byAi === false}<div class="pf-note">AI ตอบไม่ได้ในตอนนี้ ระบบเลือกชนิดข้อมูลจากชื่อตัวแปรให้ก่อน กรุณาตรวจอีกครั้ง</div>{/if}
{#if showPaste}
  <label class="pf-field"><span>วางตาราง (บรรทัดแรกเป็นชื่อคอลัมน์)</span><textarea class="pf-input" bind:value={paste} placeholder={"order_id,status\n1001,NEW"}></textarea></label>
  <div><button type="button" class="pf-btn" on:click={() => importText(paste)} disabled={!paste.trim()}>ใช้ข้อมูลนี้</button></div>
{/if}

{#if fields.length}
  <div class="pf-table-wrap"><table class="pf-table">
    <thead><tr><th>คอลัมน์</th><th>ชนิดข้อมูล</th><th>ค่า / ช่วง</th><th></th></tr></thead>
    <tbody>
      {#each fields as f, i}
        {@const list = f.kind === "list" || f.must_exist}
        <tr>
          <td><input class="pf-input" aria-label="ชื่อคอลัมน์" value={f.name} on:change={(e) => edit(i, { name: e.target.value.trim() })} /></td>
          <td><select class="pf-input" aria-label="ชนิดข้อมูลของ {f.name}" value={f.kind} on:change={(e) => edit(i, { kind: e.target.value, must_exist: false })}>
            {#each Object.entries(kinds) as [k, label]}<option value={k}>{label}</option>{/each}</select></td>
          <td>
            {#if list}
              <input class="pf-input" aria-label="ค่าของ {f.name}" value={(f.values || []).join(", ")} placeholder={f.must_exist ? "ใส่รหัสที่มีจริงในระบบ คั่นด้วย ," : "ค่า 1, ค่า 2"}
                on:change={(e) => edit(i, { values: e.target.value.split(",").map((v) => v.trim()).filter(Boolean) })} />
            {:else if ["integer", "decimal", "date"].includes(f.kind)}
              <div class="range">{#each ["min", "max"] as k}<input class="pf-input" type={f.kind === "date" ? "date" : "number"} aria-label="{k === 'min' ? 'ต่ำสุด' : 'สูงสุด'} ของ {f.name}" placeholder={k === "min" ? "ต่ำสุด" : "สูงสุด"} value={f[k] ?? ""} on:change={(e) => edit(i, { [k]: e.target.value })} />{/each}</div>
            {:else if ["sequence", "text", "email"].includes(f.kind)}
              <input class="pf-input" aria-label="คำนำหน้าของ {f.name}" placeholder="คำนำหน้า (ไม่บังคับ)" value={f.prefix || ""} on:change={(e) => edit(i, { prefix: e.target.value })} />
            {:else}<span class="pf-muted">สร้างให้อัตโนมัติ</span>{/if}
            {#if f.note}<div class="pf-muted">{f.note}</div>{/if}
          </td>
          <td><button type="button" class="pf-btn ghost" aria-label="ลบคอลัมน์ {f.name}" on:click={() => setFields(fields.filter((_, n) => n !== i))}>✕</button></td>
        </tr>
      {/each}
    </tbody>
  </table></div>
  <div class="pf-row">
    <label class="pf-row">จำนวนแถว <input class="pf-input count" type="number" min="1" max={maxRows} bind:value={count} /></label>
    <button type="button" class="pf-btn primary" on:click={generate} disabled={!!busy}>{#if busy === "generate"}<span class="pf-spin"></span>{/if}สร้างข้อมูล</button>
    <span class="pf-muted">สูงสุด {num(maxRows)} แถว</span>
  </div>
{/if}

{#if dataset.rows.length}
  <div class="pf-row pf-between"><h4>ข้อมูลที่จะใช้ {num(dataset.rows.length)} แถว {#if dataset.rows.length > 8}<span class="pf-muted">(แสดง 8 แถวแรก)</span>{/if}</h4>
    <button type="button" class="pf-btn ghost" on:click={() => (dataset = { columns: [], rows: [], fields })}>ล้างข้อมูล</button></div>
  <div class="pf-table-wrap"><table class="pf-table">
    <thead><tr><th class="n">แถว</th>{#each dataset.columns as c}<th>{c}</th>{/each}</tr></thead>
    <tbody>{#each dataset.rows.slice(0, 8) as r, i}<tr><td class="n">{i + 1}</td>{#each dataset.columns as c}<td class="pf-code">{r[c]}</td>{/each}</tr>{/each}</tbody>
  </table></div>
{/if}

<style>
  .range { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
  .count { width: 100px; }
</style>
