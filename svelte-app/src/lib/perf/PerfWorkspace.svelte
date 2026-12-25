<script>
  import { onDestroy } from "svelte";
  import { toast } from "../toastStore.js";
  import "./perf.css";
  import PerfHistory from "./PerfHistory.svelte";
  import PerfMenus from "./PerfMenus.svelte";
  import PerfPlan from "./PerfPlan.svelte";
  import PerfRunDialog from "./PerfRunDialog.svelte";
  import PerfRunView from "./PerfRunView.svelte";
  import PerfTestDialog from "./PerfTestDialog.svelte";
  import { perfApi } from "./perfApi.js";

  export let projectId;
  export let tab = "plan"; // plan | menus | runs | manual (the slot)

  let overview = null, runs = [], limit = 200, error = "", runId = "", editing = null, running = null, current = "", timer;
  const TABS = [["plan", "แผนทดสอบ"], ["menus", "API ตามเมนู"], ["runs", "ผลและประวัติ"], ["manual", "สร้างสคริปต์เอง"]];

  $: change(projectId);
  function change(pid) {
    current = pid; overview = null; runs = []; runId = ""; editing = null; running = null;
    if (pid) refresh();
  }
  onDestroy(() => { current = ""; clearTimeout(timer); });

  export async function refresh() {
    const pid = projectId;
    clearTimeout(timer);
    try {
      const [o, r] = await Promise.all([perfApi(pid), perfApi(pid, "/runs")]);
      if (current !== pid) return;
      const first = !overview;
      overview = o; runs = r.runs; limit = r.limit; error = "";
      if (first && o.active_run) { runId = o.active_run; if (tab !== "manual") tab = "runs"; }
      if (o.busy) timer = setTimeout(refresh, 5000); // the run button opens again when the other run ends
    } catch (e) { if (current === pid) error = e.message; }
  }
  export const edit = (test) => (editing = { test });
  function openRun(id) { runId = id; tab = "runs"; }

  $: shownRun = runs.find((r) => r.run_id === runId);
  $: previous = shownRun && runs.find((r) => r.test_id && r.test_id === shownRun.test_id && r.started_at < shownRun.started_at && r.status === "completed" && r.config.vus === shownRun.config.vus);
</script>

<div class="pf">
  <div class="pf-tabs" role="tablist" aria-label="QA Performance">
    {#each TABS as [k, label]}<button class="pf-tab" role="tab" aria-selected={tab === k} on:click={() => { if (k === "runs" && tab === "runs") runId = ""; tab = k; }}>{label}{#if k === "runs" && overview?.active_run} <span class="pf-badge live">กำลังรัน</span>{/if}{#if k === "menus" && overview?.explore_job} <span class="pf-badge live">กำลังสำรวจ</span>{/if}</button>{/each}
  </div>
  {#if tab === "manual"}
    <slot />
  {:else if error && !overview}
    <div class="pf-note bad" role="alert">{error} <button class="pf-btn" on:click={refresh}>ลองใหม่</button></div>
  {:else if !overview}
    <div class="pf-card pf-row"><span class="pf-spin"></span> กำลังโหลด...</div>
  {:else if tab === "plan"}
    <PerfPlan {projectId} bind:overview on:refresh={refresh} on:edit={(e) => (editing = e.detail)} on:explore={() => (tab = "menus")} on:run={(e) => (running = e.detail)} on:open={(e) => openRun(e.detail)} />
  {:else if tab === "menus"}
    <PerfMenus {projectId} bind:overview on:refresh={refresh} on:plan={() => (tab = "plan")} />
  {:else if runId}
    <PerfRunView {projectId} {runId} {previous} on:finished={refresh} on:close={() => { runId = ""; refresh(); }} />
  {:else}
    <PerfHistory {projectId} {overview} {runs} {limit} on:refresh={refresh} on:open={(e) => openRun(e.detail)} />
  {/if}
</div>

{#if editing && overview}
  <div class="pf"><PerfTestDialog {projectId} {overview} test={editing.test} tab={editing.tab || "load"} on:close={() => (editing = null)} on:saved={() => { editing = null; if (tab === "manual") tab = "plan"; refresh(); }} /></div>
{/if}
{#if running}
  <div class="pf"><PerfRunDialog {projectId} test={running} on:close={() => (running = null)} on:started={(e) => { running = null; openRun(e.detail); refresh(); toast("เริ่มยิงแล้ว ดูกราฟสดได้ที่หน้านี้", "success"); }} /></div>
{/if}
