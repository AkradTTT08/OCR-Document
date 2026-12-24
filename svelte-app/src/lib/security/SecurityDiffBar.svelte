<script>
  export let diff = null;
</script>

{#if diff && (diff.has_baseline || (diff.trend_points && diff.trend_points.length > 1))}
  <div class="diff-strip" aria-label="สรุปการเปลี่ยนแปลงเทียบกับรอบสแกนก่อนหน้า">
    <div class="diff-left">
      <span class="diff-title">เทียบกับรอบก่อนและแนวโน้ม</span>
      {#if diff.has_baseline}
        <span class="diff-pill new">ใหม่: {diff.summary?.new ?? 0}</span>
        <span class="diff-pill open">ยังไม่แก้: {diff.summary?.open ?? 0}</span>
        <span class="diff-pill fixed">แก้แล้ว: {diff.summary?.fixed ?? 0}</span>
      {/if}
    </div>

    {#if diff.trend_points && diff.trend_points.length > 1}
      <div class="trend-track" title="คะแนนความปลอดภัยย้อนหลังของโครงการ">
        {#each diff.trend_points as pt, i}
          <span class="trend-node" title={`${pt.timestamp}: ${pt.score}/100 (Grade ${pt.grade})`}>
            {pt.score}
          </span>
          {#if i < diff.trend_points.length - 1}
            <span class="trend-arrow" aria-hidden="true">→</span>
          {/if}
        {/each}
      </div>
    {/if}
  </div>
{/if}

<style>
  .diff-strip {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
    padding: 10px 14px;
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.025);
    border: 1px solid rgba(255, 255, 255, 0.08);
    font-size: 0.76rem;
  }

  .diff-left {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
  }

  .diff-title {
    font-weight: 700;
    color: #cbd5e1;
  }

  .diff-pill {
    padding: 2px 8px;
    border-radius: 8px;
    font-family: 'JetBrains Mono', ui-monospace, monospace;
    font-size: 0.69rem;
    font-weight: 700;
  }

  .diff-pill.new {
    background: rgba(244, 63, 94, 0.18);
    color: #fda4af;
    border: 1px solid rgba(251, 113, 133, 0.35);
  }

  .diff-pill.open {
    background: rgba(245, 158, 11, 0.16);
    color: #fcd34d;
    border: 1px solid rgba(251, 191, 36, 0.32);
  }

  .diff-pill.fixed {
    background: rgba(16, 185, 129, 0.16);
    color: #6ee7b7;
    border: 1px solid rgba(52, 211, 153, 0.35);
  }

  .trend-track {
    display: flex;
    align-items: center;
    gap: 5px;
    font-family: 'JetBrains Mono', ui-monospace, monospace;
    font-size: 0.72rem;
    color: #94a3b8;
  }

  .trend-node {
    padding: 2px 6px;
    border-radius: 8px;
    background: rgba(99, 102, 241, 0.14);
    color: #c7d2fe;
    font-weight: 700;
  }

  .trend-arrow {
    color: #64748b;
  }
</style>
