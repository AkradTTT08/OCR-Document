<script>
  import { onMount } from "svelte";
  import { selectedProjectStore } from "./qaHistoryStore.js";
  import { toast } from "./toastStore.js";
  import { openWithAuth } from "./authDownload.js";

  $: selectedProjectObj = $selectedProjectStore;
  $: projectId = selectedProjectObj
    ? (selectedProjectObj.id || selectedProjectObj.project_id || selectedProjectObj.project_code || selectedProjectObj.name)
    : "default";

  let activeTab = "readiness"; // "readiness" | "traceability" | "issue_sync" | "observability"

  // Tab 1: Release Readiness
  let readiness = null;
  let loadingReadiness = false;
  let readinessError = "";

  // Tab 2: Traceability & Impact
  let trace = null;
  let traceError = "";
  let changeText = "";
  let impactResult = null;
  let analyzingImpact = false;

  // Tab 3: Issue Sync
  let syncProvider = "github";
  let syncTitle = "";
  let syncSeverity = "High";
  let syncTarget = "";
  let syncDesc = "";
  let syncRem = "";
  let syncResult = null;
  let syncing = false;

  // Tab 4: AI Observability & Job Queue
  let obs = null;
  let jobs = [];
  let routeTaskType = "translate";
  let routeChars = 2500;
  let routeResult = null;

  async function loadReadiness() {
    // Never leave another project's decision on screen
    const pid = projectId;
    loadingReadiness = true;
    readiness = null;
    readinessError = "";
    let data = {};
    let ok = false;
    try {
      const res = await fetch(`/api/platform/release-readiness/${encodeURIComponent(pid)}`);
      data = await res.json();
      ok = res.ok;
    } catch (_) {}
    if (pid !== projectId) return;
    if (ok && data.readiness) readiness = data.readiness;
    else readinessError = data.error || "โหลดผล Release Readiness ไม่สำเร็จ";
    loadingReadiness = false;
  }

  async function loadTraceability() {
    const pid = projectId;
    trace = null;
    traceError = "";
    impactResult = null;
    let data = {};
    let ok = false;
    try {
      const res = await fetch(`/api/platform/traceability/${encodeURIComponent(pid)}`);
      data = await res.json();
      ok = res.ok;
    } catch (_) {}
    if (pid !== projectId) return;
    if (ok && data.traceability) trace = data.traceability;
    else traceError = data.error || "โหลดตาราง Traceability ไม่สำเร็จ";
  }

  async function runImpactAnalysis() {
    if (changeText.trim().length < 4) {
      toast("กรุณาระบุรายละเอียด Requirement ที่เปลี่ยนแปลง", "warning");
      return;
    }
    analyzingImpact = true;
    try {
      const res = await fetch(`/api/platform/traceability/${encodeURIComponent(projectId)}/impact`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ change_text: changeText })
      });
      const data = await res.json();
      if (res.ok && data.impact) {
        impactResult = data.impact;
        toast("วิเคราะห์ Impact Analysis เสร็จสิ้น", "success");
      } else {
        toast(data.error || "วิเคราะห์ไม่สำเร็จ", "error");
      }
    } catch (e) {
      toast(`Error: ${e.message}`, "error");
    }
    analyzingImpact = false;
  }

  async function runIssueSync(dryRun = false) {
    if (!syncTitle.trim()) {
      toast("กรุณาระบุหัวข้อ Issue", "warning");
      return;
    }
    syncing = true;
    try {
      const res = await fetch("/api/platform/issue-sync", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          provider: syncProvider,
          title: syncTitle,
          severity: syncSeverity,
          target: syncTarget,
          description: syncDesc,
          remediation: syncRem,
          dry_run: dryRun
        })
      });
      const data = await res.json();
      if (res.ok && data.success) {
        syncResult = data;
        toast(data.message || `ส่งไปยัง ${syncProvider.toUpperCase()} เรียบร้อย`, "success");
      } else {
        toast(data.error || "ส่ง Issue ไม่สำเร็จ", "error");
      }
    } catch (e) {
      toast(`Sync error: ${e.message}`, "error");
    }
    syncing = false;
  }

  async function loadObservability() {
    try {
      const [oRes, jRes] = await Promise.all([
        fetch(`/api/platform/ai-observability?project_id=${encodeURIComponent(projectId)}`),
        fetch(`/api/platform/jobs?project_id=${encodeURIComponent(projectId)}`)
      ]);
      const oData = await oRes.json();
      const jData = await jRes.json();
      if (oRes.ok && oData.observability) obs = oData.observability;
      if (jRes.ok && Array.isArray(jData.jobs)) jobs = jData.jobs;
    } catch (_) {}
  }

  async function testModelRouter() {
    try {
      const res = await fetch("/api/platform/ai-observability/route", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ task_type: routeTaskType, input_chars: Number(routeChars) || 0 })
      });
      const data = await res.json();
      if (res.ok && data.routing) routeResult = data.routing;
    } catch (_) {}
  }

  async function downloadSignoffHtml() {
    try {
      await openWithAuth(`/api/platform/release-readiness/${encodeURIComponent(projectId)}/signoff-html`);
    } catch (e) {
      toast(`เปิดเอกสาร Sign-off ไม่สำเร็จ: ${e.message}`, "error");
    }
  }

  $: if (projectId) {
    loadReadiness();
    loadTraceability();
    loadObservability();
  }

  onMount(() => {
    testModelRouter();
  });
</script>

<div class="hub-root">
  <header class="hub-header">
    <div>
      <h2>Release Readiness &amp; Platform Ops Hub</h2>
      <p>รวม Go/No-Go Sign-Off, Requirement Traceability, Issue Tracker Sync (Jira/GitHub/Slack/Teams) และ AI Observability ในหน้าเดียว</p>
    </div>
    <div class="hub-actions">
      <button type="button" class="btn-outline" on:click={() => { loadReadiness(); loadTraceability(); loadObservability(); }}>
        รีเฟรชข้อมูล
      </button>
      <button type="button" class="btn-primary" on:click={downloadSignoffHtml}>
        ดาวน์โหลด Release Sign-Off (HTML/PDF)
      </button>
    </div>
  </header>

  <div class="hub-tabs" role="tablist">
    <button type="button" role="tab" aria-selected={activeTab === "readiness"} class="hub-tab" class:active={activeTab === "readiness"} on:click={() => (activeTab = "readiness")}>
      1. Release Go / No-Go
    </button>
    <button type="button" role="tab" aria-selected={activeTab === "traceability"} class="hub-tab" class:active={activeTab === "traceability"} on:click={() => (activeTab = "traceability")}>
      2. Traceability &amp; Impact
    </button>
    <button type="button" role="tab" aria-selected={activeTab === "issue_sync"} class="hub-tab" class:active={activeTab === "issue_sync"} on:click={() => (activeTab = "issue_sync")}>
      3. Issue Tracker Sync
    </button>
    <button type="button" role="tab" aria-selected={activeTab === "observability"} class="hub-tab" class:active={activeTab === "observability"} on:click={() => (activeTab = "observability")}>
      4. AI Observability &amp; Jobs
    </button>
  </div>

  {#if activeTab === "readiness"}
    {#if loadingReadiness}
      <div class="panel">กำลังประมวลผล Release Readiness...</div>
    {:else if readiness}
      <section class="decision-banner tone-{readiness.tone}">
        <div>
          <span class="decision-pill">{readiness.decision}</span>
          <h3>{readiness.decision_label}</h3>
          <ul>
            {#each readiness.reasons as r}
              <li>{r}</li>
            {/each}
          </ul>
        </div>
        <div class="score-box">
          <span>Readiness Score</span>
          <strong>{readiness.readiness_score ?? "N/A"}/100</strong>
        </div>
      </section>

      <div class="kpi-grid">
        <div class="kpi-card">
          <span>Security Posture</span>
          <strong>{readiness.pillars.security.score ?? "N/A"}/100 ({readiness.pillars.security.grade})</strong>
          <small>Blockers: {readiness.pillars.security.blockers ?? "N/A"} • Warnings: {readiness.pillars.security.warnings ?? "N/A"}</small>
        </div>
        <div class="kpi-card">
          <span>API Collection Coverage</span>
          <strong>{readiness.pillars.api_coverage.endpoints ?? "N/A"} Endpoints</strong>
          <small>{readiness.pillars.api_coverage.collections ?? "N/A"} Collections ในโครงการ</small>
        </div>
        <div class="kpi-card">
          <span>QA Artifacts &amp; Reqs</span>
          <strong>{readiness.pillars.qa_artifacts.requirements ?? "N/A"} Requirements</strong>
          <small>{readiness.pillars.qa_artifacts.qa_transactions ?? "N/A"} QA Consult Sessions</small>
        </div>
      </div>

      {#if readiness.pillars.security.scans?.length}
        <section class="panel">
          <h3>ผลสแกนล่าสุดของแต่ละเป้าหมาย</h3>
          <div class="table-wrap">
            <table>
              <thead>
                <tr><th>เป้าหมาย</th><th>ชนิดสแกน</th><th>คะแนน</th><th>Blockers</th><th>Warnings</th><th>สแกนเมื่อ</th></tr>
              </thead>
              <tbody>
                {#each readiness.pillars.security.scans as s}
                  <tr>
                    <td>{s.target}</td>
                    <td>{s.scan_type}{s.incomplete ? " (สแกนไม่ครบ)" : ""}</td>
                    <td>{s.score == null ? "ไม่มีคะแนน" : `${s.score}/100`}</td>
                    <td>{s.blockers}</td>
                    <td>{s.warnings}</td>
                    <td>{s.scanned_at.replace("T", " ")}</td>
                  </tr>
                {/each}
              </tbody>
            </table>
          </div>
        </section>
      {/if}
    {:else if readinessError}
      <div class="panel">{readinessError}</div>
    {/if}

  {:else if activeTab === "traceability"}
    <section class="panel">
      <h3>Requirement Change Impact Analysis</h3>
      <p class="muted">พิมพ์ฟีเจอร์หรือ Requirement ที่มีการแก้ไข ระบบจะชี้เป้า Requirement ที่กระทบพร้อมชุด Security Check ที่ต้องรันซ้ำทันที</p>
      <div class="inline-row">
        <input
          type="text"
          class="hub-input"
          placeholder="เช่น แก้ไขระบบ Login / เพิ่มส่วนลดคูปอง / เพิ่มการอัปโหลดสลิปโอนเงิน"
          bind:value={changeText}
        />
        <button type="button" class="btn-primary" disabled={analyzingImpact} on:click={runImpactAnalysis}>
          {analyzingImpact ? "กำลังวิเคราะห์..." : "วิเคราะห์ผลกระทบ"}
        </button>
      </div>

      {#if impactResult}
        <div class="impact-box">
          <strong>ชุด Security &amp; Regression ที่ต้องรันซ้ำ:</strong>
          <ul>
            {#each impactResult.recommended_security_checks as chk}
              <li>{chk}</li>
            {/each}
          </ul>
          {#if impactResult.impacted_requirements?.length}
            <strong>Requirements ที่เกี่ยวข้อง ({impactResult.impacted_requirements.length}):</strong>
            <ul>
              {#each impactResult.impacted_requirements as req}
                <li><code>{req.req_id}</code> {req.title}</li>
              {/each}
            </ul>
          {/if}
        </div>
      {/if}
    </section>

    <section class="panel">
      <h3>Requirement Traceability Matrix ({trace?.total_requirements || 0} Requirements)</h3>
      {#if trace?.unreadable?.length}
        <p class="muted">อ่านข้อมูลไม่ได้: {trace.unreadable.join(", ")} ผลในตารางจึงยังไม่ครบ</p>
      {/if}
      {#if trace?.matrix?.length}
        <div class="table-wrap trace-table">
          <table>
            <thead>
              <tr><th>Req ID</th><th>Title</th><th>Linked APIs</th><th>Security Findings</th><th>Status</th></tr>
            </thead>
            <tbody>
              {#each trace.matrix as row}
                <tr>
                  <td><code>{row.req_id}</code></td>
                  <td>{row.title}</td>
                  <td>
                    {row.linked_endpoints.length ? row.linked_endpoints.join(", ") : "—"}
                    {#if !row.linked_endpoints.length && row.declared_endpoints?.length}
                      <small class="muted">ระบุใน Requirement แต่ยังไม่มีใน Collection: {row.declared_endpoints.join(", ")}</small>
                    {/if}
                  </td>
                  <td>{row.linked_security_findings.length ? row.linked_security_findings.join(", ") : "—"}</td>
                  <td><span class="mini-badge">{row.coverage_status}</span></td>
                </tr>
              {/each}
            </tbody>
          </table>
        </div>
      {:else if traceError}
        <p class="muted">{traceError}</p>
      {:else if trace}
        <p class="muted">ยังไม่มีข้อมูล Structured Requirements ในโครงการนี้ — นำเข้าเอกสาร SRS ในเมนู QA Consult / Requirement เพื่อสร้าง Traceability Matrix อัตโนมัติ</p>
      {/if}
    </section>

  {:else if activeTab === "issue_sync"}
    <section class="panel">
      <h3>1-Click Issue Tracker &amp; Alert Sync</h3>
      <p class="muted">ส่ง Defect / ช่องโหว่ไปยัง GitHub Issues, Jira, Slack หรือ MS Teams (หากยังไม่ตั้งค่า Token ใน <code>.env</code> ระบบจะแสดง Payload Preview ให้คัดลอกได้ทันที)</p>

      <div class="form-grid">
        <div>
          <label for="sync-provider">ปลายทาง (Provider)</label>
          <select id="sync-provider" class="hub-input" bind:value={syncProvider}>
            <option value="github">GitHub Issues</option>
            <option value="jira">Jira (Bug Ticket)</option>
            <option value="slack">Slack Webhook</option>
            <option value="teams">Microsoft Teams Webhook</option>
          </select>
        </div>
        <div>
          <label for="sync-sev">ความรุนแรง (Severity)</label>
          <select id="sync-sev" class="hub-input" bind:value={syncSeverity}>
            <option value="Critical">Critical</option>
            <option value="High">High</option>
            <option value="Medium">Medium</option>
            <option value="Low">Low</option>
          </select>
        </div>
      </div>

      <label for="sync-title">หัวข้อ Issue</label>
      <input id="sync-title" type="text" class="hub-input" placeholder="เช่น Role Bypass บน /api/admin/users" bind:value={syncTitle} />

      <label for="sync-target">ตำแหน่งเป้าหมาย (URL / Endpoint)</label>
      <input id="sync-target" type="text" class="hub-input" placeholder="เช่น GET https://staging.example.com/api/admin/users" bind:value={syncTarget} />

      <label for="sync-desc">รายละเอียด</label>
      <textarea id="sync-desc" class="hub-input" rows="3" bind:value={syncDesc} placeholder="อธิบายปัญหาและหลักฐานที่พบ..."></textarea>

      <label for="sync-rem">แนวทางแก้ไข (Remediation)</label>
      <textarea id="sync-rem" class="hub-input" rows="2" bind:value={syncRem} placeholder="คำแนะนำสำหรับทีม Dev..."></textarea>

      <div class="inline-row">
        <button type="button" class="btn-outline" disabled={syncing} on:click={() => runIssueSync(true)}>Preview Payload</button>
        <button type="button" class="btn-primary" disabled={syncing} on:click={() => runIssueSync(false)}>
          {syncing ? "กำลังส่ง..." : `ส่งเข้า ${syncProvider.toUpperCase()}`}
        </button>
      </div>

      {#if syncResult}
        <pre class="code-out">{JSON.stringify(syncResult, null, 2)}</pre>
      {/if}
    </section>

  {:else}
    <div class="kpi-grid">
      <div class="kpi-card">
        <span>AI Acceptance Rate</span>
        <strong>{obs?.acceptance_rate_pct != null ? `${obs.acceptance_rate_pct}%` : "N/A"}</strong>
        <small>จาก {obs?.total_feedback || 0} Feedback</small>
      </div>
      <div class="kpi-card">
        <span>Monthly AI Budget ({obs?.budget?.status || "HEALTHY"})</span>
        <strong>{obs?.budget?.spent_thb ?? 0} / {obs?.budget?.monthly_cap_thb ?? 1500} ฿</strong>
        <small>ใช้ไป {obs?.budget?.utilization_pct ?? 0}% ของงบประมาณเดือนนี้</small>
      </div>
      <div class="kpi-card">
        <span>Background Job Queue</span>
        <strong>{obs?.job_queue?.running ?? 0} Running / {obs?.job_queue?.queued ?? 0} Queued</strong>
        <small>Workers: {obs?.job_queue?.max_workers ?? 4} • Done: {obs?.job_queue?.completed ?? 0}</small>
      </div>
    </div>

    <section class="panel">
      <h3>Smart Model Router (ลดต้นทุน AI Token อัตโนมัติ)</h3>
      <div class="inline-row">
        <select class="hub-input" bind:value={routeTaskType} on:change={testModelRouter}>
          <option value="translate">แปลภาษา / สรุปสั้น (Translate)</option>
          <option value="general">งาน QA ทั่วไป (General)</option>
          <option value="business_logic">วิเคราะห์ Business Logic / Security เชิงลึก</option>
          <option value="deep_sast">Deep SAST Code Review</option>
        </select>
        <input type="number" class="hub-input" style="max-width:180px;" bind:value={routeChars} on:change={testModelRouter} placeholder="Input chars" />
        <button type="button" class="btn-outline" on:click={testModelRouter}>คำนวณโมเดล</button>
      </div>
      {#if routeResult}
        <div class="impact-box">
          <strong>แนะนำโมเดล:</strong> <code>{routeResult.recommended_model}</code> (Tier: <code>{routeResult.tier}</code> • ประหยัดต้นทุน ~{routeResult.estimated_cost_saving_pct}%) — {routeResult.reason}
        </div>
      {/if}
    </section>
  {/if}
</div>

<style>
  .hub-root {
    display: flex;
    flex-direction: column;
    gap: 18px;
    padding: 20px 24px 48px;
    color: #f8fafc;
    font-family: 'Prompt', sans-serif;
  }

  .hub-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    flex-wrap: wrap;
    gap: 14px;
    padding: 20px 22px;
    border-radius: 20px;
    background: #111420;
    border: 1px solid rgba(255, 255, 255, 0.1);
  }

  .hub-header h2 { margin: 0; font-family: 'Outfit', 'Prompt', sans-serif; font-size: 1.3rem; }
  .hub-header p { margin: 4px 0 0; font-size: 0.84rem; color: #94a3b8; }
  .hub-actions { display: flex; gap: 10px; flex-wrap: wrap; }

  .hub-tabs { display: flex; gap: 8px; flex-wrap: wrap; }
  .hub-tab {
    padding: 9px 14px;
    border-radius: 12px;
    border: 1px solid rgba(255, 255, 255, 0.1);
    background: rgba(255, 255, 255, 0.04);
    color: #cbd5e1;
    font-family: inherit;
    font-size: 0.8rem;
    font-weight: 600;
    cursor: pointer;
  }
  .hub-tab.active {
    background: rgba(99, 102, 241, 0.22);
    border-color: #818cf8;
    color: #ffffff;
  }

  .decision-banner {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 16px;
    padding: 20px 22px;
    border-radius: 20px;
    border: 1px solid rgba(255, 255, 255, 0.14);
    background: #111420;
  }
  .decision-banner.tone-pass { border-color: rgba(52, 211, 153, 0.45); background: rgba(16, 185, 129, 0.08); }
  .decision-banner.tone-warning { border-color: rgba(251, 191, 36, 0.45); background: rgba(245, 158, 11, 0.08); }
  .decision-banner.tone-critical { border-color: rgba(251, 113, 133, 0.5); background: rgba(244, 63, 94, 0.09); }
  .decision-banner h3 { margin: 8px 0 6px; font-size: 1.05rem; }
  .decision-banner ul { margin: 0; padding-left: 18px; color: #cbd5e1; font-size: 0.84rem; }

  .decision-pill {
    display: inline-block;
    padding: 4px 12px;
    border-radius: 999px;
    font-family: 'JetBrains Mono', ui-monospace, monospace;
    font-size: 0.76rem;
    font-weight: 700;
    background: rgba(255, 255, 255, 0.1);
  }

  .score-box {
    text-align: right;
    padding: 12px 18px;
    border-radius: 12px;
    background: rgba(0, 0, 0, 0.25);
  }
  .score-box span { display: block; font-size: 0.74rem; color: #94a3b8; }
  .score-box strong { font-family: 'Outfit', sans-serif; font-size: 1.8rem; }

  .kpi-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
  .kpi-card {
    padding: 16px 18px;
    border-radius: 12px;
    background: #111420;
    border: 1px solid rgba(255, 255, 255, 0.09);
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .kpi-card span { font-size: 0.76rem; color: #94a3b8; }
  .kpi-card strong { font-family: 'Outfit', 'Prompt', sans-serif; font-size: 1.3rem; }
  .kpi-card small { font-size: 0.75rem; color: #cbd5e1; }

  .panel {
    padding: 20px 22px;
    border-radius: 20px;
    background: #111420;
    border: 1px solid rgba(255, 255, 255, 0.09);
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .panel h3 { margin: 0; font-size: 1rem; }
  .muted { margin: 0; font-size: 0.82rem; color: #94a3b8; }

  .inline-row { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }
  .form-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
  label { display: block; font-size: 0.78rem; color: #cbd5e1; margin-bottom: 4px; font-weight: 600; }

  .hub-input {
    width: 100%;
    padding: 10px 12px;
    border-radius: 12px;
    border: 1px solid rgba(255, 255, 255, 0.12);
    background: #0a0b12;
    color: #f8fafc;
    font-family: inherit;
    font-size: 0.84rem;
    box-sizing: border-box;
  }

  .btn-primary {
    padding: 10px 16px;
    border-radius: 12px;
    border: none;
    background: linear-gradient(135deg, #6366f1, #a855f7);
    color: #ffffff;
    font-family: inherit;
    font-size: 0.82rem;
    font-weight: 600;
    cursor: pointer;
    white-space: nowrap;
  }

  .btn-outline {
    padding: 10px 14px;
    border-radius: 12px;
    border: 1px solid rgba(255, 255, 255, 0.15);
    background: rgba(255, 255, 255, 0.05);
    color: #e2e8f0;
    font-family: inherit;
    font-size: 0.82rem;
    font-weight: 600;
    cursor: pointer;
    white-space: nowrap;
  }

  .impact-box {
    padding: 12px 14px;
    border-radius: 12px;
    background: rgba(99, 102, 241, 0.1);
    border: 1px solid rgba(129, 140, 248, 0.32);
    font-size: 0.82rem;
    color: #e0e7ff;
  }
  .impact-box ul { margin: 6px 0 0; padding-left: 18px; }

  .table-wrap { overflow-x: auto; }
  .trace-table { max-height: 560px; overflow-y: auto; }
  table { width: 100%; border-collapse: collapse; font-size: 0.8rem; }
  th, td { padding: 8px 10px; text-align: left; border-bottom: 1px solid rgba(255, 255, 255, 0.08); }
  th { color: #94a3b8; font-size: 0.74rem; }
  .mini-badge { padding: 2px 8px; border-radius: 8px; background: rgba(16, 185, 129, 0.16); color: #6ee7b7; font-size: 0.7rem; font-weight: 700; }

  .code-out {
    margin: 0;
    padding: 12px 14px;
    border-radius: 12px;
    background: #080a11;
    border: 1px solid rgba(255, 255, 255, 0.12);
    font-family: 'JetBrains Mono', ui-monospace, monospace;
    font-size: 0.75rem;
    overflow-x: auto;
    color: #c7d2fe;
  }

  @media (max-width: 820px) {
    .kpi-grid, .form-grid { grid-template-columns: 1fr; }
  }
</style>
