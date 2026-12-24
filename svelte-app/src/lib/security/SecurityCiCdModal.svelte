<script>
  import { createEventDispatcher, onMount } from "svelte";
  import { fade } from "svelte/transition";

  export let open = false;
  export let apiBase = "";
  export let projectId = "";
  export let targetUrl = "https://staging.example.com";

  const dispatch = createEventDispatcher();
  let activeTab = "github";
  let loading = false;
  let copied = false;
  let templates = { github_actions: "", gitlab_ci: "" };

  function close() {
    dispatch("close");
  }

  function focusTrap(node) {
    const prev = document.activeElement;
    const FOCUSABLE = 'button:not([disabled]), [tabindex]:not([tabindex="-1"]), a[href]';
    requestAnimationFrame(() => {
      node.querySelector(FOCUSABLE)?.focus();
    });
    function onKey(e) {
      if (e.key === "Escape") {
        e.preventDefault();
        close();
      }
    }
    node.addEventListener("keydown", onKey);
    return {
      destroy() {
        node.removeEventListener("keydown", onKey);
        if (prev && typeof prev.focus === "function") prev.focus();
      }
    };
  }

  async function loadTemplates() {
    loading = true;
    try {
      const params = new URLSearchParams({
        project_id: projectId || "",
        target_url: targetUrl || "https://staging.example.com"
      });
      const res = await fetch(`${apiBase}/api/qa/security/ci/templates?${params.toString()}`);
      const data = await res.json();
      if (res.ok && data.templates) {
        templates = data.templates;
      }
    } catch (_) {}
    loading = false;
  }

  $: if (open) {
    loadTemplates();
  }

  async function copyActiveYaml() {
    const text = activeTab === "github" ? templates.github_actions : templates.gitlab_ci;
    if (!text) return;
    try {
      await navigator.clipboard.writeText(text);
      copied = true;
      setTimeout(() => (copied = false), 2000);
    } catch (_) {}
  }
</script>

{#if open}
  <div
    class="ci-backdrop"
    role="presentation"
    transition:fade={{ duration: 150 }}
    on:click|self={close}
  >
    <div
      class="ci-modal"
      role="dialog"
      aria-modal="true"
      aria-labelledby="ci-modal-title"
      use:focusTrap
    >
      <div class="ci-head">
        <div>
          <h3 id="ci-modal-title">CI/CD Quality Gate &amp; SARIF 2.1.0 Pipeline</h3>
          <p>คัดลอกไฟล์ Workflow ไปวางใน Repository เพื่อให้ Pipeline รัน Security Gate และอัปโหลด SARIF อัตโนมัติทุก Pull Request</p>
        </div>
        <button type="button" class="ci-close" aria-label="ปิดหน้าต่าง CI/CD" on:click={close}>×</button>
      </div>

      <div class="ci-tabs" role="tablist">
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "github"}
          class="ci-tab"
          class:active={activeTab === "github"}
          on:click={() => (activeTab = "github")}
        >
          GitHub Actions (SARIF Code Scanning)
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "gitlab"}
          class="ci-tab"
          class:active={activeTab === "gitlab"}
          on:click={() => (activeTab = "gitlab")}
        >
          GitLab CI Quality Gate
        </button>
      </div>

      <div class="ci-code-wrap">
        <div class="ci-code-bar">
          <span>{activeTab === "github" ? ".github/workflows/spectra-security-gate.yml" : ".gitlab-ci.yml"}</span>
          <button type="button" class="ci-copy-btn" on:click={copyActiveYaml}>
            {copied ? "คัดลอก YAML แล้ว" : "คัดลอก YAML"}
          </button>
        </div>
        <pre class="ci-pre">{loading ? "กำลังสร้าง Workflow YAML..." : activeTab === "github" ? templates.github_actions : templates.gitlab_ci}</pre>
      </div>

      <div class="ci-footer">
        <span class="ci-hint">Endpoint: <code>POST /api/qa/security/ci/gate</code> — คืน <code>exit_code: 1</code> เมื่อพบ Blocker หรือสแกนไม่ครบ (เช่น ZAP ออฟไลน์) · ต้องตั้ง Secret <code>SPECTRA_API_KEY</code> (API Key ส่วนตัว ขอจากผู้ดูแลในเมนู QA Member)</span>
        <button type="button" class="ci-done-btn" on:click={close}>ปิดหน้าต่าง</button>
      </div>
    </div>
  </div>
{/if}

<style>
  .ci-backdrop {
    position: fixed;
    inset: 0;
    z-index: 1050;
    background: rgba(5, 7, 14, 0.78);
    backdrop-filter: blur(8px);
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 20px;
  }

  .ci-modal {
    width: min(820px, 95vw);
    max-height: 88vh;
    overflow-y: auto;
    border-radius: 20px;
    background: #111420;
    border: 1px solid rgba(255, 255, 255, 0.14);
    box-shadow: 0 24px 60px rgba(0, 0, 0, 0.65);
    padding: 22px 24px;
    display: flex;
    flex-direction: column;
    gap: 16px;
    color: #f8fafc;
    font-family: 'Prompt', sans-serif;
  }

  .ci-head {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 12px;
  }

  .ci-head h3 {
    margin: 0;
    font-family: 'Outfit', 'Prompt', sans-serif;
    font-size: 1.12rem;
  }

  .ci-head p {
    margin: 4px 0 0;
    font-size: 0.8rem;
    color: #94a3b8;
  }

  .ci-close {
    width: 34px;
    height: 34px;
    border-radius: 8px;
    border: 1px solid rgba(255, 255, 255, 0.12);
    background: rgba(255, 255, 255, 0.05);
    color: #cbd5e1;
    font-size: 1.2rem;
    cursor: pointer;
  }

  .ci-tabs {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
  }

  .ci-tab {
    padding: 8px 14px;
    border-radius: 8px;
    border: 1px solid rgba(255, 255, 255, 0.1);
    background: rgba(255, 255, 255, 0.04);
    color: #cbd5e1;
    font-family: inherit;
    font-size: 0.78rem;
    font-weight: 600;
    cursor: pointer;
  }

  .ci-tab.active {
    background: rgba(99, 102, 241, 0.22);
    border-color: #818cf8;
    color: #ffffff;
  }

  .ci-code-wrap {
    border-radius: 12px;
    background: #080a11;
    border: 1px solid rgba(255, 255, 255, 0.12);
    overflow: hidden;
  }

  .ci-code-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 10px 14px;
    background: rgba(255, 255, 255, 0.03);
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    font-family: 'JetBrains Mono', ui-monospace, monospace;
    font-size: 0.75rem;
    color: #a5b4fc;
  }

  .ci-copy-btn {
    padding: 6px 12px;
    border-radius: 8px;
    border: 1px solid rgba(129, 140, 248, 0.45);
    background: rgba(99, 102, 241, 0.2);
    color: #e0e7ff;
    font-family: 'Prompt', sans-serif;
    font-size: 0.74rem;
    font-weight: 600;
    cursor: pointer;
  }

  .ci-pre {
    margin: 0;
    padding: 14px 16px;
    overflow-x: auto;
    font-family: 'JetBrains Mono', ui-monospace, monospace;
    font-size: 0.76rem;
    line-height: 1.55;
    color: #e2e8f0;
  }

  .ci-footer {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
  }

  .ci-hint {
    font-size: 0.76rem;
    color: #94a3b8;
  }

  .ci-hint code {
    font-family: 'JetBrains Mono', ui-monospace, monospace;
    color: #6ee7b7;
  }

  .ci-done-btn {
    padding: 8px 16px;
    border-radius: 12px;
    border: 1px solid rgba(255, 255, 255, 0.14);
    background: rgba(255, 255, 255, 0.06);
    color: #f8fafc;
    font-family: inherit;
    font-weight: 600;
    cursor: pointer;
  }
</style>
