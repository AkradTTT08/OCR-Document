<script>
  // One measure over time. Charts of a run share `cursor`, so pointing at one second shows it in all of them.
  export let title = "";
  export let points = []; // [{t, ...}]
  export let lines = []; // [{key, label, color}]
  export let total = 0; // seconds on the x axis
  export let limit = null; // the pass rule, in the chart's unit
  export let format = (v) => String(v);
  export let area = false;
  export let cursor = null; // index in points

  let width = 600;
  const H = 150, L = 58, R = 14, T = 10, B = 24;

  function niceMax(v) {
    if (!(v > 0)) return 1;
    const p = 10 ** Math.floor(Math.log10(v));
    return [1, 2, 2.5, 5, 10].map((m) => m * p).find((m) => m >= v);
  }
  $: end = Math.max(total, points.length ? points[points.length - 1].t : 0, 1);
  $: top = niceMax(Math.max(limit ?? 0, ...points.flatMap((p) => lines.map((l) => p[l.key] ?? 0))) * 1.05);
  $: x = (t) => L + (t / end) * (width - L - R);
  $: y = (v) => T + (1 - v / top) * (H - T - B);
  // a second without an answer is a gap, not a zero
  $: paths = lines.map((l) => {
    let d = "", pen = false;
    for (const p of points) {
      const v = p[l.key];
      if (v === null || v === undefined) { pen = false; continue; }
      d += `${pen ? "L" : "M"}${x(p.t).toFixed(1)},${y(v).toFixed(1)}`;
      pen = true;
    }
    return d;
  });
  $: at = cursor !== null && points[cursor] ? points[cursor] : null;
  $: shown = at || points[points.length - 1];

  function move(e) {
    if (!points.length) return;
    const box = e.currentTarget.getBoundingClientRect();
    const t = ((e.clientX - box.left - L) / (width - L - R)) * end;
    cursor = points.reduce((best, p, i) => (Math.abs(p.t - t) < Math.abs(points[best].t - t) ? i : best), 0);
  }
  function key(e) {
    if (!points.length || !["ArrowLeft", "ArrowRight"].includes(e.key)) return;
    e.preventDefault();
    const from = cursor ?? points.length - 1;
    cursor = Math.min(points.length - 1, Math.max(0, from + (e.key === "ArrowRight" ? 1 : -1)));
  }
</script>

<figure class="chart">
  <figcaption>
    <span class="name">{title}</span>
    <span class="values">
      {#each lines as l}
        <span><i style="background:{l.color}"></i>{l.label} <b>{shown ? format(shown[l.key]) : "–"}</b></span>
      {/each}
      {#if limit !== null}<span><i class="dash"></i>เกณฑ์ <b>{format(limit)}</b></span>{/if}
      <span class="time">{shown ? `วินาทีที่ ${shown.t}` : ""}</span>
    </span>
  </figcaption>
  <div bind:clientWidth={width}>
    <!-- svelte-ignore a11y_no_noninteractive_tabindex a11y_no_noninteractive_element_interactions -->
    <svg {width} height={H} role="img" aria-label="{title} ใช้ลูกศรซ้ายขวาเพื่อดูทีละวินาที" tabindex="0"
      on:pointermove={move} on:pointerleave={() => (cursor = null)} on:keydown={key} on:blur={() => (cursor = null)}>
      {#each [0, 0.5, 1] as g}
        <line x1={L} x2={width - R} y1={y(top * g)} y2={y(top * g)} class="grid" />
        <text x={L - 8} y={y(top * g) + 4} text-anchor="end">{format(top * g)}</text>
      {/each}
      {#each [0, 0.5, 1] as g}
        <text x={x(end * g)} y={H - 6} text-anchor={g === 0 ? "start" : g === 1 ? "end" : "middle"}>{Math.round(end * g)} วิ</text>
      {/each}
      {#if area && points.length > 1 && paths[0]}
        <path d="{paths[0]}L{x(points[points.length - 1].t)},{y(0)}L{x(points[0].t)},{y(0)}Z" fill={lines[0].color} opacity="0.14" />
      {/if}
      {#if limit !== null}<line x1={L} x2={width - R} y1={y(limit)} y2={y(limit)} class="limit" />{/if}
      {#each lines as l, i}
        <path d={paths[i]} fill="none" stroke={l.color} stroke-width="2" stroke-linejoin="round" stroke-linecap="round" />
        {#if points.length === 1 && points[0][l.key] != null}<circle cx={x(points[0].t)} cy={y(points[0][l.key])} r="4" fill={l.color} />{/if}
      {/each}
      {#if at}
        <line x1={x(at.t)} x2={x(at.t)} y1={T} y2={H - B} class="cross" />
        {#each lines as l}
          {#if at[l.key] != null}<circle cx={x(at.t)} cy={y(at[l.key])} r="4.5" fill={l.color} stroke="#0a1024" stroke-width="2" />{/if}
        {/each}
      {/if}
    </svg>
  </div>
</figure>

<style>
  .chart { margin: 0; min-width: 0; }
  figcaption { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 4px 16px; font-size: 13px; margin-bottom: 4px; }
  .name { font-weight: 600; }
  .values { display: flex; flex-wrap: wrap; gap: 4px 14px; color: var(--text-muted); }
  .values b { color: var(--text-main); font-weight: 600; font-variant-numeric: tabular-nums; }
  .time { min-width: 84px; text-align: right; }
  i { display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 5px; }
  i.dash { height: 0; width: 14px; border-radius: 0; border-top: 2px dashed #cbd5e1; vertical-align: 3px; }
  svg { display: block; touch-action: pan-y; }
  text { fill: var(--text-muted); font-size: 11px; }
  .grid { stroke: rgba(148, 180, 255, 0.12); }
  .limit { stroke: #cbd5e1; stroke-width: 1.5; stroke-dasharray: 6 4; }
  .cross { stroke: rgba(203, 213, 225, 0.6); }
</style>
