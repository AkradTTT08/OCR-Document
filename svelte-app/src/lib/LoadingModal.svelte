<script>
  // Reusable full-screen loading modal. Use it with a list of tasks that tracks itself:
  //
  //   import LoadingModal, { createLoadingTracker } from './LoadingModal.svelte';
  //   const loader = createLoadingTracker();
  //   loader.run([
  //     ['ข้อมูลโปรเจกต์', () => loadProject(pid)],
  //     ['Test Case', () => loadCases(pid)],
  //   ]);
  //   <LoadingModal tracker={loader} title="กำลังโหลด QA Test Automation" />
  //
  // or drive it yourself: <LoadingModal open={busy} title="..." status="..." />
  import { onDestroy } from 'svelte';
  import { fade } from 'svelte/transition';
  import SpectraLoading from './SpectraLoading.svelte';

  /** @type {{ subscribe: Function, dismiss: Function } | null} */
  export let tracker = null;
  export let open = false;
  export let title = 'กำลังโหลดข้อมูล...';
  export let status = '';
  /** @type {{ label: string, state: 'pending' | 'done' | 'error' }[]} */
  export let tasks = [];
  export let delayMs = 250;        // quick loads never flash the modal
  export let dismissAfterMs = 8000; // offer "ซ่อน" when a load takes this long
  export let dismissible = true;

  let state = { open: false, tasks: [] };
  let unsubscribe = null;
  $: {
    if (unsubscribe) unsubscribe();
    unsubscribe = tracker ? tracker.subscribe(v => (state = v)) : null;
  }
  onDestroy(() => unsubscribe && unsubscribe());

  $: active = tracker ? state.open : open;
  $: list = tracker ? state.tasks : tasks;
  $: done = list.filter(t => t.state !== 'pending').length;
  $: pct = list.length ? (done / list.length) * 100 : null;
  $: current = list.find(t => t.state === 'pending');
  $: shownStatus = status || (list.length ? `${done}/${list.length} รายการ${current ? ' · กำลังโหลด ' + current.label : ''}` : '');

  // show only after delayMs, offer to hide after dismissAfterMs
  let visible = false, canDismiss = false, hidden = false;
  let showTimer = null, dismissTimer = null;
  $: if (active) start(); else stop();
  function start() {
    if (showTimer || visible) return;
    hidden = false;
    showTimer = setTimeout(() => { visible = true; }, delayMs);
    dismissTimer = setTimeout(() => { canDismiss = true; }, dismissAfterMs);
  }
  function stop() {
    clearTimeout(showTimer); clearTimeout(dismissTimer);
    showTimer = dismissTimer = null;
    visible = false; canDismiss = false;
  }
  onDestroy(stop);

  function hide() {
    hidden = true;
    if (tracker) tracker.dismiss();
  }
</script>

{#if active && visible && !hidden}
  <div class="lm-backdrop" transition:fade={{ duration: 150 }} role="dialog" aria-modal="true" aria-label={title}>
    <div class="lm-box">
      <SpectraLoading size="compact" {title} status={shownStatus} progressPct={pct} />
      {#if list.length}
        <ul class="lm-tasks">
          {#each list as t}
            <li class={t.state}>
              <span class="lm-ico">{t.state === 'done' ? '✓' : t.state === 'error' ? '!' : '◌'}</span>
              {t.label}{t.state === 'error' ? ' — โหลดไม่สำเร็จ' : ''}
            </li>
          {/each}
        </ul>
      {/if}
      {#if dismissible && canDismiss}
        <button type="button" class="lm-hide" on:click={hide}>ซ่อน — ใช้งานหน้าต่อระหว่างโหลด</button>
      {/if}
    </div>
  </div>
{/if}

<script module>
  import { writable } from 'svelte/store';

  /**
   * A store for LoadingModal: run([[label, fn], ...]) runs every fn at once and marks each
   * label done (or error) as it settles; the modal closes when all have settled.
   * A newer run() replaces an older one (e.g. the user switched project).
   */
  export function createLoadingTracker() {
    const { subscribe, set, update } = writable({ open: false, tasks: [] });
    let runId = 0;
    async function run(items) {
      const id = ++runId;
      set({ open: true, tasks: items.map(([label]) => ({ label, state: 'pending' })) });
      await Promise.all(items.map(async ([, fn], i) => {
        let ok = true;
        try { await fn(); } catch (e) { ok = false; console.error('Loading failed:', items[i][0], e); }
        if (id !== runId) return;
        update(s => {
          const tasks = s.tasks.slice();
          tasks[i] = { ...tasks[i], state: ok ? 'done' : 'error' };
          return { ...s, tasks };
        });
      }));
      if (id === runId) update(s => ({ ...s, open: false }));
    }
    function dismiss() { update(s => ({ ...s, open: false })); }
    return { subscribe, run, dismiss };
  }
</script>

<style>
  .lm-backdrop {
    position: fixed;
    inset: 0;
    z-index: 1100;
    display: flex;
    align-items: center;
    justify-content: center;
    background: rgba(2, 6, 23, 0.66);
    backdrop-filter: blur(3px);
  }
  .lm-box {
    width: min(440px, 92vw);
    max-height: 88vh;
    overflow-y: auto;
    padding: 18px 20px 16px;
    border-radius: 16px;
    background: #0b1120;
    border: 1px solid rgba(129, 140, 248, 0.3);
    box-shadow: 0 30px 80px rgba(0, 0, 0, 0.55);
    color: #e2e8f0;
  }
  .lm-tasks {
    list-style: none;
    margin: 10px 0 0;
    padding: 0;
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(170px, 1fr));
    gap: 4px 12px;
    font-size: 12.5px;
    color: #94a3b8;
  }
  .lm-tasks li { display: flex; align-items: center; gap: 6px; min-width: 0; overflow-wrap: anywhere; }
  .lm-tasks li.done { color: #cbd5e1; }
  .lm-tasks li.error { color: #fca5a5; }
  .lm-ico { width: 14px; flex: none; text-align: center; color: #22d3ee; }
  .lm-tasks li.done .lm-ico { color: #4ade80; }
  .lm-tasks li.error .lm-ico { color: #f87171; font-weight: 700; }
  .lm-tasks li.pending .lm-ico { display: inline-block; animation: lm-spin 1s linear infinite; }
  .lm-hide {
    display: block;
    margin: 14px auto 0;
    background: transparent;
    border: 1px solid rgba(148, 163, 184, 0.35);
    color: #cbd5e1;
    border-radius: 8px;
    padding: 6px 12px;
    font-size: 12.5px;
    cursor: pointer;
  }
  .lm-hide:hover { background: rgba(148, 163, 184, 0.1); }
  @keyframes lm-spin { to { transform: rotate(360deg); } }
  @media (prefers-reduced-motion: reduce) {
    .lm-tasks li.pending .lm-ico { animation: none; }
  }
</style>
