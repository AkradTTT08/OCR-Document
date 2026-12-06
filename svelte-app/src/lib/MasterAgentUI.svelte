<script>
  import { createEventDispatcher, onMount, onDestroy, afterUpdate } from "svelte";
  import { fade, slide } from "svelte/transition";
  import { toast } from "./toastStore.js";
  import OrchestrationLab3D from "./OrchestrationLab3D.svelte";
  import { SPECTRUM_AGENTS } from "./qaAgentsCatalog.js";

  const dispatch = createEventDispatcher();

  // Input Conduit Types (White Beam Source)
  const INPUT_SOURCES = [
    { id: "requirement", label: "Requirement", icon: "📄", desc: "เอกสารข้อกำหนดระบบ / SRS" },
    { id: "code_commit", label: "Code Commit", icon: "💻", desc: "ชุดแก้ไขโค้ด / Pull Request" },
    { id: "user_story", label: "User Story", icon: "🎯", desc: "Acceptance Criteria / Sprint Task" }
  ];

  let selectedInputSource = "requirement";
  let routingMode = "auto"; // 'auto' | 'manual'
  let manualSelectedAgents = SPECTRUM_AGENTS.map(a => a.id);

  // Active Beam & Refraction Animation State
  let activeAgentIds = SPECTRUM_AGENTS.map(a => a.id);
  let isWhiteCommandFiring = false;
  let isSpectrumRefracting = false;
  let activeCommandSummary = "PRISM STANDBY • READY FOR WHITE BEAM INPUT";
  let totalDispatchedCount = SPECTRUM_AGENTS.length;
  let beamPulseNonce = 0;
  let pulseTimer = null;
  let labFocusRequest = null;
  let labFocusNonce = 0;
  let soundEnabled = true;
  const SOUND_STORAGE_KEY = "spectra_master_agent_sound";

  function toggleMasterSound() {
    soundEnabled = !soundEnabled;
    try {
      localStorage.setItem(SOUND_STORAGE_KEY, String(soundEnabled));
    } catch {
      // Ignore storage quota / privacy restrictions
    }
    toast(
      soundEnabled
        ? "เปิดเสียงระบบและเสียงพูด Spectra Bot แล้ว"
        : "ปิดเสียงเมนู Master Agent แล้ว",
      "info"
    );
  }

  const INITIAL_WELCOME = {
    role: "assistant",
    content: "ยินดีต้อนรับสู่ **Spectra QA — Prism Core Orchestration** 💎\n\nศูนย์กลางปริซึมอัจฉริยะพร้อมทีมนักวิทยาศาสตร์ QA ผู้เชี่ยวชาญทั้ง 8 ท่าน (คลิกที่ชื่อเพื่อโฟกัส, กด **View** ดูนามบัตร+ฟังเสียงแนะนำตัว, หรือกด **คุยกับ ดร.** ได้โดยตรง):\n- 🟣 **ดร.วิศิษฏ์ ผังสถาปัตย์** (`Analysis Diagram`): วิเคราะห์ Flow & Sequence Diagram\n- 🩷 **ดร.อักษรา เอกสารพิสุทธิ์** (`Doc Creation`): สร้างเอกสาร SRS, Test Case & UAT\n- 🟠 **ดร.ปรีชา เกณฑ์ประจักษ์** (`QA Consult`): ตรวจเอกสารเทียบ KB & Exit Gate\n- 🔵 **ดร.เวคิน สมรรถนะเลิศ** (`QA Performance`): วางแผน Load Test & k6 SLA\n- 🟢 **ดร.จักรกฤษณ์ กลไกอัตโนมัติ** (`Test Automation`): สร้างสคริปต์ Playwright / API\n- 💠 **ดร.เมธาวี วิจัยพัฒน์** (`QA Research`): วิจัยมาตรฐาน QA & Best Practices\n- 🔷 **ดร.ภูผา ปราการนิรภัย** (`QA Security`): ตรวจช่องโหว่ OWASP Top 10 & Pen-Test\n- 🟣 **ดร.กฤตยา จัดสรรภารกิจ** (`QA Board Card`): บริหาร QA Board & Sprint Card\n\nพิมพ์คำสั่งทางช่อง Prompt ด้านขวา หรือคลิกที่สถานี/ชื่อนักวิทยาศาสตร์ในห้องแล็บ 3D ได้ทันทีครับ!",
    timestamp: getFormattedTime(),
    agents: SPECTRUM_AGENTS.map(a => a.id),
    inputSource: "requirement"
  };

  let messages = [INITIAL_WELCOME];
  let currentInput = "";
  let isLoading = false;
  let chatContainer;
  let copiedIndex = null;
  let prevMessageCount = messages.length;
  let prevLoadingState = false;

  function getFormattedTime() {
    const now = new Date();
    return now.toLocaleTimeString("th-TH", { hour: "2-digit", minute: "2-digit" });
  }

  function isNearBottom() {
    if (!chatContainer) return true;
    return chatContainer.scrollHeight - chatContainer.scrollTop - chatContainer.clientHeight < 120;
  }

  afterUpdate(() => {
    const messageAdded = messages.length > prevMessageCount;
    const loadingStarted = isLoading && !prevLoadingState;
    if (messageAdded) {
      scrollToBottom();
    } else if (loadingStarted && isNearBottom()) {
      scrollToBottom();
    }
    prevMessageCount = messages.length;
    prevLoadingState = isLoading;
  });

  function scrollToBottom() {
    if (chatContainer) {
      chatContainer.scrollTop = chatContainer.scrollHeight;
    }
  }

  // Detect which Specialist Agents should be activated by a prompt text
  function detectAgentsFromPrompt(text) {
    if (routingMode === "manual" && manualSelectedAgents.length > 0) {
      return [...manualSelectedAgents];
    }
    const lower = String(text || "").toLowerCase();
    if (!lower.trim()) {
      return SPECTRUM_AGENTS.map(a => a.id);
    }
    if (
      lower.includes("ทั้งหมด") ||
      lower.includes("ทุก agent") ||
      lower.includes("all agent") ||
      lower.includes("full spectrum") ||
      lower.includes("ครบวงจร") ||
      lower.includes("end-to-end")
    ) {
      return SPECTRUM_AGENTS.map(a => a.id);
    }

    const matched = [];
    for (const agent of SPECTRUM_AGENTS) {
      if (agent.keywords.some(kw => lower.includes(kw))) {
        matched.push(agent.id);
      }
    }
    return matched.length > 0 ? matched : SPECTRUM_AGENTS.map(a => a.id);
  }

  // Live preview of which agents will be triggered as the user types
  $: previewTargetAgents = currentInput.trim()
    ? detectAgentsFromPrompt(currentInput)
    : routingMode === "manual"
      ? manualSelectedAgents
      : activeAgentIds;

  function triggerPrismRefractionSequence(targetIds, labelText = "DISPATCHING WHITE COMMAND BEAM", durationMs = 4200) {
    if (pulseTimer) clearTimeout(pulseTimer);
    activeAgentIds = targetIds && targetIds.length > 0 ? [...targetIds] : SPECTRUM_AGENTS.map(a => a.id);
    activeCommandSummary = labelText;
    isWhiteCommandFiring = true;
    isSpectrumRefracting = true;
    totalDispatchedCount += activeAgentIds.length;
    beamPulseNonce += 1;

    if (!isLoading && durationMs > 0) {
      pulseTimer = setTimeout(() => {
        if (!isLoading) {
          isWhiteCommandFiring = false;
        }
      }, durationMs);
    }
  }

  function simulateFullSpectrumPulse() {
    const allIds = SPECTRUM_AGENTS.map(a => a.id);
    routingMode = "auto";
    labFocusRequest = { id: null, nonce: ++labFocusNonce };
    triggerPrismRefractionSequence(
      allIds,
      `FULL ${allIds.length}-SPECTRUM REFRACTION • [${selectedInputSource.toUpperCase()}]`,
      4500
    );
    toast(`ยิงลำแสงสีขาวเข้าสู่ Prism Core และหักเหออกเป็น ${allIds.length} สเปกตรัมครบทุก Agent แล้ว`, "info");
  }

  function handleAgentPillClick(agent) {
    handleStationClick(agent);
    labFocusRequest = { id: agent.id, nonce: ++labFocusNonce };
  }

  function handleStationClick(agent) {
    if (routingMode === "manual") {
      if (manualSelectedAgents.includes(agent.id)) {
        if (manualSelectedAgents.length > 1) {
          manualSelectedAgents = manualSelectedAgents.filter(id => id !== agent.id);
        }
      } else {
        manualSelectedAgents = [...manualSelectedAgents, agent.id];
      }
      triggerPrismRefractionSequence(
        manualSelectedAgents,
        `TARGETING ${manualSelectedAgents.length} AGENT(S) • WHITE COMMAND LOCKED`,
        3200
      );
    } else {
      triggerPrismRefractionSequence(
        [agent.id],
        `WHITE COMMAND → ${agent.name.toUpperCase()} (${agent.wavelength})`,
        3600
      );
    }
  }

  function dispatchAgentPrompt(agent) {
    routingMode = "auto";
    currentInput = agent.promptTemplate;
    sendMessage([agent.id]);
  }

  function navigateToAgentModule(agent) {
    dispatch("navigate", { view: agent.view });
  }

  const QUICK_PROMPTS = [
    {
      icon: "🌈",
      title: "Full 8-Spectrum Audit",
      agents: SPECTRUM_AGENTS.map(a => a.id),
      text: "วิเคราะห์ User Story ระบบโอนเงินแบบครบวงจรทั้ง 8 สายงาน (Diagram, SRS, Consult Gate, Performance, Playwright, Research, OWASP Security และ QA Board Card)"
    },
    {
      icon: "🛡️",
      title: "Security & Research",
      agents: ["security", "research"],
      text: "ช่วยวิจัยมาตรฐานความปลอดภัยและตรวจสอบช่องโหว่ OWASP Top 10 ในโค้ด API Authentication"
    },
    {
      icon: "⚡",
      title: "Performance & k6",
      agents: ["performance"],
      text: "ช่วยวางแผนทดสอบ Load Testing & SLA ด้วย k6 สำหรับ API รองรับ 1,500 VUs"
    },
    {
      icon: "📋",
      title: "Board Card + Automation",
      agents: ["board_card", "doc_creation", "automation"],
      text: "ช่วยแตก QA Board Card, Test Cases และ Playwright Script สำหรับฟีเจอร์ Login 2FA"
    }
  ];

  function useQuickPrompt(qp) {
    currentInput = qp.text;
    sendMessage(qp.agents);
  }

  function clearChat() {
    messages = [{ ...INITIAL_WELCOME, timestamp: getFormattedTime() }];
    activeAgentIds = SPECTRUM_AGENTS.map(a => a.id);
    isWhiteCommandFiring = false;
    activeCommandSummary = "PRISM STANDBY • READY FOR WHITE BEAM INPUT";
    toast("ล้างประวัติคอนโซลและรีเซ็ตสถานะ Prism Core เรียบร้อยแล้ว", "info");
  }

  async function copyToClipboard(text, index) {
    try {
      await navigator.clipboard.writeText(text);
      copiedIndex = index;
      toast("คัดลอกข้อความลง Clipboard แล้ว", "success");
      setTimeout(() => {
        copiedIndex = null;
      }, 2000);
    } catch (err) {
      toast("ไม่สามารถคัดลอกข้อความได้", "error");
    }
  }

  async function sendMessage(explicitAgentIds = null) {
    if (!currentInput.trim() || isLoading) return;

    const userMsgText = currentInput.trim();
    const targetIds =
      explicitAgentIds && explicitAgentIds.length > 0
        ? explicitAgentIds
        : detectAgentsFromPrompt(userMsgText);

    const srcObj = INPUT_SOURCES.find(s => s.id === selectedInputSource) || INPUT_SOURCES[0];
    const targetNames = SPECTRUM_AGENTS.filter(a => targetIds.includes(a.id)).map(a => a.name);

    // 1. Ignite White Command Beam + Refract to Target Spectrum Agents
    if (pulseTimer) clearTimeout(pulseTimer);
    activeAgentIds = [...targetIds];
    isWhiteCommandFiring = true;
    isSpectrumRefracting = true;
    activeCommandSummary = `WHITE BEAM [${srcObj.label.toUpperCase()}]: "${userMsgText.slice(0, 46)}${userMsgText.length > 46 ? "..." : ""}"`;
    totalDispatchedCount += targetIds.length;
    beamPulseNonce += 1;

    const userMsg = {
      role: "user",
      content: userMsgText,
      timestamp: getFormattedTime(),
      inputSource: selectedInputSource,
      agents: [...targetIds]
    };
    messages = [...messages, userMsg];
    currentInput = "";
    isLoading = true;

    try {
      const apiMessages = messages.map((m, idx) => {
        if (idx === messages.length - 1 && m.role === "user") {
          return {
            role: "user",
            content: `[Input Source: ${srcObj.label}] [Target QA Agents: ${targetNames.join(", ")}]\n${m.content}`
          };
        }
        return { role: m.role, content: m.content };
      });

      const response = await fetch("/api/qa/master", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: apiMessages })
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || "Failed to communicate with Prism Core Orchestrator");
      }

      messages = [
        ...messages,
        {
          role: "assistant",
          content: data.response || "ประมวลผลเสร็จสิ้น",
          timestamp: getFormattedTime(),
          agents: [...targetIds],
          inputSource: selectedInputSource
        }
      ];
    } catch (err) {
      toast(`Error: ${err.message}`, "error");
      messages = [
        ...messages,
        {
          role: "assistant",
          content: `เกิดข้อผิดพลาดในการเชื่อมต่อ: ${err.message}`,
          timestamp: getFormattedTime(),
          agents: [...targetIds],
          inputSource: selectedInputSource
        }
      ];
    } finally {
      isLoading = false;
      pulseTimer = setTimeout(() => {
        isWhiteCommandFiring = false;
      }, 2800);
    }
  }

  function handleKeydown(event) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      sendMessage();
    }
  }

  function getAgentById(id) {
    return SPECTRUM_AGENTS.find(a => a.id === id);
  }

  // Lightweight Markdown Helper for Rich AI Responses
  function renderFormattedText(text) {
    if (!text) return "";
    let escaped = text
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");

    escaped = escaped.replace(/```([\s\S]*?)```/g, (match, p1) => {
      return `<div class="code-block-wrapper"><div class="code-header"><span>SPECTRUM OUTPUT CODE</span></div><pre><code>${p1.trim()}</code></pre></div>`;
    });

    escaped = escaped.replace(/`([^`]+)`/g, '<code class="inline-code">$1</code>');
    escaped = escaped.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    escaped = escaped.replace(/^[\s]*[-*]\s+(.*)$/gm, '<li class="list-item">$1</li>');
    escaped = escaped.replace(/(<li class="list-item">.*<\/li>)/s, '<ul class="custom-list">$1</ul>');
    escaped = escaped.replace(/\n\n/g, "<br/><br/>");
    escaped = escaped.replace(/\n/g, "<br/>");

    return escaped;
  }

  onMount(() => {
    try {
      const savedSound = localStorage.getItem(SOUND_STORAGE_KEY);
      if (savedSound !== null) {
        soundEnabled = savedSound !== "false";
      }
    } catch {
      // Default to soundEnabled = true
    }
    triggerPrismRefractionSequence(
      SPECTRUM_AGENTS.map(a => a.id),
      `PRISM CORE INITIALIZED • ${SPECTRUM_AGENTS.length} SPECTRUM CHANNELS SYNCHRONIZED`,
      3000
    );
  });

  onDestroy(() => {
    if (pulseTimer) clearTimeout(pulseTimer);
  });
</script>

<div class="spectra-orchestration-shell" in:fade={{ duration: 250 }}>
  <!-- ── TOP COMMAND HEADER BAR ── -->
  <header class="orchestration-top-bar">
    <div class="top-bar-brand">
      <div class="prism-emblem" class:core-blazing={isWhiteCommandFiring || isLoading}>
        <svg viewBox="0 0 32 32" width="24" height="24" fill="none">
          <polygon points="16,3 29,10 29,22 16,29 3,22 3,10" stroke="currentColor" stroke-width="1.8" fill="rgba(255,255,255,0.08)" />
          <polygon points="16,7 25,19 7,19" stroke="#ffffff" stroke-width="1.8" fill="rgba(255,255,255,0.22)" />
          <line x1="16" y1="3" x2="16" y2="7" stroke="#ffffff" stroke-width="1.6" />
        </svg>
      </div>
      <div class="brand-titles">
        <div class="brand-title-row">
          <h2>SPECTRA QA — ORCHESTRATION</h2>
          <span class="prism-status-pill" class:firing={isWhiteCommandFiring || isLoading}>
            <span class="status-dot"></span>
            {isLoading ? "REFRACTING WHITE COMMAND..." : isWhiteCommandFiring ? "WHITE BEAM ACTIVE" : "PRISM CORE READY"}
          </span>
        </div>
        <p class="brand-sub">
          Prism Core Orchestrator (ศูนย์กลางปริซึม): รับ Input เป็นลำแสงสีขาวบริสุทธิ์ หักเหกระจายออกเป็นสเปกตรัม {SPECTRUM_AGENTS.length} เฉดสีไปยัง Agent ผู้เชี่ยวชาญแบบ Real-time
        </p>
      </div>
    </div>

    <div class="top-bar-controls">
      <div class="input-conduit-selector" role="group" aria-label="เลือกประเภท Input ลำแสงสีขาว">
        <span class="conduit-label">Input Beam:</span>
        {#each INPUT_SOURCES as src}
          <button
            type="button"
            class="conduit-pill"
            class:active={selectedInputSource === src.id}
            on:click={() => {
              selectedInputSource = src.id;
              triggerPrismRefractionSequence(
                previewTargetAgents,
                `INPUT CONDUIT SWITCHED → [${src.label.toUpperCase()}] WHITE BEAM`,
                2400
              );
            }}
            title={src.desc}
          >
            <span>{src.icon}</span>
            <span>{src.label}</span>
          </button>
        {/each}
      </div>

      <button
        type="button"
        class="btn-sound-toggle"
        class:is-on={soundEnabled}
        aria-pressed={soundEnabled}
        on:click={toggleMasterSound}
        title={soundEnabled ? "ปิดเสียงระบบและเสียงพูด Spectra Bot" : "เปิดเสียงระบบและเสียงพูด Spectra Bot"}
      >
        {#if soundEnabled}
          <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
            <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"></polygon>
            <path d="M15.54 8.46a5 5 0 0 1 0 7.07"></path>
            <path d="M19.07 4.93a10 10 0 0 1 0 14.14"></path>
          </svg>
          <span>เปิดเสียง</span>
        {:else}
          <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
            <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"></polygon>
            <line x1="23" y1="9" x2="17" y2="15"></line>
            <line x1="17" y1="9" x2="23" y2="15"></line>
          </svg>
          <span>ปิดเสียง</span>
        {/if}
      </button>

      <button type="button" class="btn-simulate-prism" on:click={simulateFullSpectrumPulse} title="ทดสอบยิงลำแสงสีขาวและหักเห {SPECTRUM_AGENTS.length} สเปกตรัม">
        <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2">
          <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"></polygon>
        </svg>
        <span>ยิงลำแสง {SPECTRUM_AGENTS.length} สเปกตรัม</span>
      </button>
    </div>
  </header>

  <!-- ── MAIN 2-COLUMN WORKSPACE: PRISM STAGE (LEFT) + COMPACT PROMPT DOCK (RIGHT) ── -->
  <div class="orchestration-deck-grid">
    <!-- ═══════════════════════════════════════════════════════════════════
         LEFT / CENTER STAGE: HOLOGRAPHIC PRISM CORE & 6 AGENT STATIONS
         ═══════════════════════════════════════════════════════════════════ -->
    <section class="prism-stage-card" aria-label="Prism Core Orchestration Visual Stage">
      <!-- Top Dual Angled Holographic Telemetry Monitors -->
      <div class="hud-monitors-row">
        <!-- Left Monitor: Input Conduit & Spectrum Refraction Matrix -->
        <div class="hud-monitor left-monitor">
          <div class="hud-monitor-bar">
            <span class="hud-title">SPECTRA QA — INPUT &amp; REFRACTION TELEMETRY</span>
            <span class="hud-tag white-beam-tag">λ WHITE 380–750nm</span>
          </div>
          <div class="hud-monitor-body">
            <div class="hud-beam-readout" class:active={isWhiteCommandFiring || isLoading}>
              <span class="white-laser-dot"></span>
              <span class="readout-text">{activeCommandSummary}</span>
            </div>
            <div class="hud-spectrum-bars">
              {#each SPECTRUM_AGENTS as ag}
                {@const isAgActive = previewTargetAgents.includes(ag.id)}
                <button
                  type="button"
                  class="hud-spec-bar"
                  class:active={isAgActive}
                  style="--ag-color: {ag.color};"
                  on:click={() => handleAgentPillClick(ag)}
                  title="คลิกเพื่อโฟกัสสถานี {ag.doctorName} ({ag.name})"
                >
                  <span class="spec-dot"></span>
                  <span class="spec-name">{ag.doctorShort} · {ag.shortName}</span>
                  <span class="spec-state">{isAgActive ? (isLoading || isWhiteCommandFiring ? "ACTIVE" : "LOCKED") : "IDLE"}</span>
                </button>
              {/each}
            </div>
          </div>
        </div>

        <!-- Right Monitor: Exit Criteria & Orchestration Gate Matrix -->
        <div class="hud-monitor right-monitor">
          <div class="hud-monitor-bar">
            <span class="hud-title">ORCHESTRATION GATE &amp; EXIT CRITERIA MATRIX</span>
            <span class="hud-tag gate-pass-tag">PASSED • MCP ONLINE</span>
          </div>
          <div class="hud-kpi-grid">
            <div class="hud-kpi-box">
              <span class="kpi-val">100%</span>
              <span class="kpi-lbl">Beam Coherence</span>
            </div>
            <div class="hud-kpi-box green">
              <span class="kpi-val">{previewTargetAgents.length}/{SPECTRUM_AGENTS.length}</span>
              <span class="kpi-lbl">Active Agents</span>
            </div>
            <div class="hud-kpi-box cyan">
              <span class="kpi-val">{totalDispatchedCount}</span>
              <span class="kpi-lbl">Dispatched</span>
            </div>
            <div class="hud-kpi-box violet">
              <span class="kpi-val">{routingMode === "auto" ? "AUTO" : "MANUAL"}</span>
              <span class="kpi-lbl">Routing Mode</span>
            </div>
          </div>
        </div>
      </div>

      <!-- ── CENTRAL 3D SCI-FI CIRCULAR LAB VIEWPORT ── -->
      <div class="prism-3d-lab-host">
        {#key SPECTRUM_AGENTS.map(a => a.id).join(",")}
          <OrchestrationLab3D
            agents={SPECTRUM_AGENTS}
            activeAgentIds={previewTargetAgents}
            isFiring={isWhiteCommandFiring || isLoading}
            {isLoading}
            inputSourceLabel={INPUT_SOURCES.find(s => s.id === selectedInputSource)?.label || "Requirement"}
            commandSummary={activeCommandSummary}
            pulseNonce={beamPulseNonce}
            focusRequest={labFocusRequest}
            {soundEnabled}
            on:toggleSound={toggleMasterSound}
            on:selectAgent={(e) => handleStationClick(e.detail.agent)}
            on:dispatchAgent={(e) => dispatchAgentPrompt(e.detail.agent)}
            on:openModule={(e) => navigateToAgentModule(e.detail.agent)}
            on:simulateAll={simulateFullSpectrumPulse}
          />
        {/key}
      </div>
    </section>

    <!-- ═══════════════════════════════════════════════════════════════════
         RIGHT DOCKED PANEL: COMPACT AI PROMPT & COMMAND CONSOLE
         ═══════════════════════════════════════════════════════════════════ -->
    <aside class="prism-prompt-dock" aria-label="Prism AI Command Prompt Console">
      <div class="dock-header">
        <div class="dock-header-left">
          <div class="dock-prism-icon">
            <svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2.2">
              <polygon points="12 2 2 20 22 20 12 2"></polygon>
              <line x1="12" y1="2" x2="12" y2="20"></line>
            </svg>
          </div>
          <div>
            <h3>Prism Command Prompt</h3>
            <p>สั่งการด้วยลำแสงสีขาว • หักเหสู่ Agent อัตโนมัติ</p>
          </div>
        </div>
        <button type="button" class="btn-dock-clear" on:click={clearChat} title="ล้างประวัติการสนทนา">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14">
            <polyline points="3 6 5 6 21 6"></polyline>
            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
          </svg>
          <span>ล้างแชท</span>
        </button>
      </div>

      <!-- Target Agent Routing Bar -->
      <div class="dock-routing-strip">
        <div class="routing-strip-top">
          <span class="routing-lbl">เป้าหมายการหักเหแสง (Target Agents):</span>
          <div class="routing-mode-switch">
            <button
              type="button"
              class="mode-btn"
              class:active={routingMode === "auto"}
              on:click={() => {
                routingMode = "auto";
                activeAgentIds = SPECTRUM_AGENTS.map(a => a.id);
                labFocusRequest = { id: null, nonce: ++labFocusNonce };
              }}
            >
              Auto-Route
            </button>
            <button
              type="button"
              class="mode-btn"
              class:active={routingMode === "manual"}
              on:click={() => {
                routingMode = "manual";
              }}
            >
              ล็อกเอง ({manualSelectedAgents.length})
            </button>
          </div>
        </div>

        <div class="agent-mini-pills">
          {#each SPECTRUM_AGENTS as ag}
            {@const isTargeted = previewTargetAgents.includes(ag.id)}
            <button
              type="button"
              class="agent-mini-pill"
              class:active={isTargeted}
              style="--pill-color: {ag.color};"
              on:click={() => handleAgentPillClick(ag)}
              title="คลิกเพื่อโฟกัสและทดสอบลำแสง {ag.doctorName} ({ag.name})"
            >
              <span class="pill-dot"></span>
              <span>{ag.doctorShort}</span>
            </button>
          {/each}
        </div>
      </div>

      <!-- Chat Messages Stream -->
      <div class="dock-chat-messages" bind:this={chatContainer}>
        {#each messages as msg, i}
          <div class="dock-msg-row {msg.role}" in:fade={{ duration: 180 }}>
            <div class="dock-msg-meta">
              {#if msg.role === "user"}
                <span class="white-cmd-badge">
                  <span class="w-dot"></span>
                  WHITE COMMAND • {(msg.inputSource || "requirement").toUpperCase()}
                </span>
              {:else}
                <span class="role-label">💎 Prism Core Orchestrator</span>
              {/if}
              <span class="msg-time">{msg.timestamp || ""}</span>
            </div>

            <div class="dock-msg-bubble {msg.role}">
              <div class="markdown-preview">
                {@html renderFormattedText(msg.content)}
              </div>

              {#if msg.agents && msg.agents.length > 0}
                <div class="msg-spectrum-tags">
                  {#each msg.agents as agId}
                    {@const agObj = getAgentById(agId)}
                    {#if agObj}
                      <span class="msg-ag-chip" style="--chip-color: {agObj.color};">
                        <span class="c-dot"></span>
                        {agObj.shortName}
                      </span>
                    {/if}
                  {/each}
                </div>
              {/if}

              {#if msg.role === "assistant"}
                <button
                  type="button"
                  class="btn-copy-msg"
                  aria-label="คัดลอกข้อความ"
                  on:click={() => copyToClipboard(msg.content, i)}
                  title="คัดลอกข้อความ"
                >
                  {#if copiedIndex === i}
                    <svg viewBox="0 0 24 24" fill="none" stroke="#10b981" stroke-width="2" width="14" height="14" aria-hidden="true"><polyline points="20 6 9 17 4 12"></polyline></svg>
                  {:else}
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14" aria-hidden="true"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path></svg>
                  {/if}
                </button>
              {/if}
            </div>
          </div>
        {/each}

        {#if isLoading}
          <div class="dock-msg-row assistant" in:slide={{ duration: 180 }}>
            <div class="dock-msg-meta">
              <span class="role-label">💎 Prism Core Orchestrator</span>
              <span class="msg-time">กำลังหักเหสเปกตรัม...</span>
            </div>
            <div class="dock-msg-bubble assistant loading-bubble">
              <div class="prism-loading-row">
                <div class="typing-indicator">
                  <span></span><span></span><span></span>
                </div>
                <span class="loading-label">กำลังยิงลำแสงสีขาวและประมวลผลร่วมกับ {activeAgentIds.length} QA Agent(s)...</span>
              </div>
            </div>
          </div>
        {/if}
      </div>

      <!-- Compact Quick Prompt Chips -->
      <div class="dock-quick-prompts">
        <div class="qp-scroll-row">
          {#each QUICK_PROMPTS as qp}
            <button
              type="button"
              class="dock-qp-chip"
              on:click={() => useQuickPrompt(qp)}
              disabled={isLoading}
              title={qp.text}
            >
              <span class="qp-ico">{qp.icon}</span>
              <span class="qp-lbl">{qp.title}</span>
            </button>
          {/each}
        </div>
      </div>

      <!-- Bottom Prompt Input Box -->
      <div class="dock-input-area">
        <div class="dock-input-box" class:has-text={!!currentInput.trim()}>
          <textarea
            bind:value={currentInput}
            on:keydown={handleKeydown}
            aria-label="พิมพ์คำสั่งถึง Master Agent"
            placeholder="พิมพ์คำสั่ง ({INPUT_SOURCES.find(s => s.id === selectedInputSource)?.label}) เพื่อยิงลำแสงสีขาวเข้าสู่ Prism Core..."
            disabled={isLoading}
            rows="2"
          ></textarea>
          <div class="dock-input-footer">
            <span class="input-hint">
              ลำแสงคำสั่งสีขาว &rarr; หักเหสู่ <strong>{previewTargetAgents.length} Agent(s)</strong>
            </span>
            <button
              type="button"
              class="btn-dispatch-beam"
              class:active={!!currentInput.trim() && !isLoading}
              on:click={() => sendMessage()}
              disabled={isLoading || !currentInput.trim()}
              title="ยิงลำแสงคำสั่งเข้าสู่ Prism Core (Enter)"
            >
              <span>ยิงลำแสงคำสั่ง</span>
              <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.2">
                <line x1="22" y1="2" x2="11" y2="13"></line>
                <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
              </svg>
            </button>
          </div>
        </div>
      </div>
    </aside>
  </div>
</div>

<style>
  .spectra-orchestration-shell {
    width: 100%;
    height: 100%;
    padding: 12px 18px 16px;
    box-sizing: border-box;
    display: flex;
    flex-direction: column;
    gap: 12px;
    min-height: 0;
    overflow: hidden;
  }

  @media (max-width: 1220px) {
    .spectra-orchestration-shell {
      overflow-y: auto;
    }
  }

  /* ── TOP COMMAND HEADER BAR ── */
  .orchestration-top-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 12px;
    padding: 12px 18px;
    background: linear-gradient(135deg, rgba(16, 19, 32, 0.88), rgba(12, 15, 26, 0.78));
    border: 1px solid rgba(168, 85, 247, 0.28);
    border-radius: 16px;
    backdrop-filter: blur(14px);
    box-shadow: 0 8px 28px -8px rgba(0, 0, 0, 0.45);
    flex-shrink: 0;
  }

  .top-bar-brand {
    display: flex;
    align-items: center;
    gap: 14px;
    min-width: 0;
    flex: 1 1 420px;
  }

  .prism-emblem {
    width: 42px;
    height: 42px;
    border-radius: 12px;
    background: radial-gradient(circle at 50% 45%, rgba(255, 255, 255, 0.25), rgba(99, 102, 241, 0.28) 55%, rgba(168, 85, 247, 0.35));
    border: 1px solid rgba(255, 255, 255, 0.45);
    color: #e0f2fe;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    box-shadow: 0 0 18px rgba(168, 85, 247, 0.35);
    transition: all 0.3s ease;
  }
  .prism-emblem.core-blazing {
    background: radial-gradient(circle at 50% 45%, #ffffff, rgba(56, 189, 248, 0.65) 55%, rgba(168, 85, 247, 0.75));
    border-color: #ffffff;
    box-shadow: 0 0 26px rgba(255, 255, 255, 0.85), 0 0 40px rgba(168, 85, 247, 0.6);
    transform: scale(1.05);
  }

  .brand-titles {
    min-width: 0;
  }
  .brand-title-row {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
  }
  .brand-title-row h2 {
    margin: 0;
    font-family: var(--font-en, 'Outfit', sans-serif);
    font-size: 18px;
    font-weight: 800;
    letter-spacing: 0.04em;
    color: #f8fafc;
  }
  .prism-status-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-family: var(--font-en, 'Outfit', sans-serif);
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.05em;
    padding: 3px 10px;
    border-radius: 999px;
    color: #34d399;
    background: rgba(16, 185, 129, 0.14);
    border: 1px solid rgba(16, 185, 129, 0.35);
    transition: all 0.25s ease;
  }
  .prism-status-pill.firing {
    color: #ffffff;
    background: linear-gradient(90deg, rgba(56, 189, 248, 0.35), rgba(168, 85, 247, 0.45));
    border-color: #ffffff;
    box-shadow: 0 0 14px rgba(255, 255, 255, 0.45);
  }
  .status-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: currentColor;
    box-shadow: 0 0 8px currentColor;
    animation: pulseOrb 1.6s infinite ease-in-out;
  }

  .brand-sub {
    margin: 2px 0 0 0;
    font-size: 12px;
    color: #94a3b8;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .top-bar-controls {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
  }

  .input-conduit-selector {
    display: inline-flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 4px;
    background: rgba(9, 11, 19, 0.72);
    border: 1px solid rgba(255, 255, 255, 0.1);
    padding: 4px 6px;
    border-radius: 11px;
  }
  .conduit-label {
    font-size: 11px;
    font-weight: 600;
    color: #94a3b8;
    padding: 0 6px;
  }
  .conduit-pill {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 5px 10px;
    border-radius: 8px;
    border: 1px solid transparent;
    background: transparent;
    color: #cbd5e1;
    font-size: 11.5px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.2s ease;
  }
  .conduit-pill:hover {
    color: #ffffff;
    background: rgba(255, 255, 255, 0.06);
  }
  .conduit-pill.active {
    background: rgba(255, 255, 255, 0.16);
    border-color: rgba(255, 255, 255, 0.65);
    color: #ffffff;
    box-shadow: 0 0 12px rgba(255, 255, 255, 0.22);
  }

  .btn-sound-toggle {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    height: 34px;
    padding: 0 12px;
    border-radius: 10px;
    border: 1px solid rgba(148, 163, 184, 0.28);
    background: rgba(15, 23, 42, 0.72);
    color: #94a3b8;
    font-family: var(--font-th, "Prompt", sans-serif);
    font-size: 11.5px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.2s ease;
  }
  .btn-sound-toggle:hover {
    border-color: rgba(186, 230, 253, 0.6);
    color: #f8fafc;
    transform: translateY(-1px);
  }
  .btn-sound-toggle.is-on {
    border-color: rgba(56, 189, 248, 0.55);
    background: linear-gradient(135deg, rgba(14, 116, 144, 0.35), rgba(37, 99, 235, 0.28));
    color: #e0f2fe;
    box-shadow: 0 0 14px rgba(56, 189, 248, 0.2);
  }

  .btn-simulate-prism {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    height: 34px;
    padding: 0 14px;
    border-radius: 10px;
    border: 1px solid rgba(255, 255, 255, 0.45);
    background: linear-gradient(135deg, rgba(255, 255, 255, 0.18), rgba(99, 102, 241, 0.32), rgba(236, 72, 153, 0.32));
    color: #ffffff;
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
    box-shadow: 0 4px 14px rgba(168, 85, 247, 0.28);
    transition: all 0.22s cubic-bezier(0.16, 1, 0.3, 1);
  }
  .btn-simulate-prism:hover {
    transform: translateY(-1px);
    border-color: #ffffff;
    box-shadow: 0 0 20px rgba(255, 255, 255, 0.45), 0 6px 18px rgba(168, 85, 247, 0.45);
  }

  /* ── MAIN 2-COLUMN WORKSPACE GRID ── */
  .orchestration-deck-grid {
    flex: 1;
    display: grid;
    grid-template-columns: minmax(0, 1.75fr) minmax(340px, 410px);
    gap: 14px;
    min-height: 0;
    align-items: stretch;
  }

  @media (max-width: 1220px) {
    .orchestration-deck-grid {
      grid-template-columns: 1fr;
    }
  }

  /* ═══════════════════════════════════════════════════════════════════
     LEFT / CENTER STAGE: PRISM CORE & 6 AGENT STATIONS
     ═══════════════════════════════════════════════════════════════════ */
  .prism-stage-card {
    display: flex;
    flex-direction: column;
    gap: 10px;
    background: radial-gradient(circle at 50% 48%, rgba(30, 27, 75, 0.55), rgba(8, 10, 18, 0.94) 75%);
    border: 1px solid rgba(168, 85, 247, 0.28);
    border-radius: 18px;
    padding: 12px 14px;
    box-shadow: inset 0 0 60px rgba(0, 0, 0, 0.65), 0 12px 32px rgba(0, 0, 0, 0.4);
    min-height: 0;
    min-width: 0;
    height: 100%;
    overflow: hidden;
    position: relative;
  }

  /* Top Dual Holographic HUD Monitors */
  .hud-monitors-row {
    display: grid;
    grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr);
    gap: 12px;
    z-index: 3;
    flex-shrink: 0;
  }
  @media (max-width: 860px) {
    .hud-monitors-row {
      grid-template-columns: 1fr;
    }
  }

  .hud-monitor {
    min-width: 0;
    background: rgba(11, 15, 28, 0.82);
    border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 12px;
    padding: 8px 12px;
    backdrop-filter: blur(10px);
    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.35);
  }
  .hud-monitor-body {
    min-width: 0;
  }
  .left-monitor {
    border-color: rgba(56, 189, 248, 0.3);
  }
  .right-monitor {
    border-color: rgba(168, 85, 247, 0.3);
  }

  .hud-monitor-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    padding-bottom: 6px;
    margin-bottom: 6px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.07);
  }
  .hud-title {
    font-family: var(--font-en, 'Outfit', sans-serif);
    font-size: 10.5px;
    font-weight: 800;
    letter-spacing: 0.06em;
    color: #cbd5e1;
    min-width: 0;
  }
  .hud-tag {
    font-family: var(--font-en, 'Outfit', sans-serif);
    font-size: 9.5px;
    font-weight: 700;
    padding: 1.5px 7px;
    border-radius: 6px;
    flex-shrink: 0;
  }
  .white-beam-tag {
    background: rgba(255, 255, 255, 0.14);
    border: 1px solid rgba(255, 255, 255, 0.4);
    color: #ffffff;
  }
  .gate-pass-tag {
    background: rgba(16, 185, 129, 0.16);
    border: 1px solid rgba(16, 185, 129, 0.4);
    color: #34d399;
  }

  .hud-beam-readout {
    display: flex;
    align-items: center;
    gap: 7px;
    min-width: 0;
    padding: 4px 8px;
    border-radius: 7px;
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.08);
    margin-bottom: 6px;
    font-size: 11px;
    color: #e2e8f0;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .hud-beam-readout.active {
    background: rgba(255, 255, 255, 0.12);
    border-color: rgba(255, 255, 255, 0.55);
    color: #ffffff;
    box-shadow: 0 0 12px rgba(255, 255, 255, 0.18);
  }
  .white-laser-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #ffffff;
    box-shadow: 0 0 8px #ffffff;
    flex-shrink: 0;
  }
  .readout-text {
    min-width: 0;
    flex: 1;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-family: var(--font-en, 'Outfit', sans-serif);
    font-weight: 600;
    font-size: 10.5px;
  }

  .hud-spectrum-bars {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 4px;
  }
  .hud-spec-bar {
    display: flex;
    align-items: center;
    gap: 5px;
    min-width: 0;
    width: 100%;
    padding: 3px 6px;
    border-radius: 5px;
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.06);
    font-family: inherit;
    font-size: 10px;
    color: #94a3b8;
    text-align: left;
    cursor: pointer;
    transition: all 0.2s ease;
  }
  .hud-spec-bar:hover {
    border-color: var(--ag-color);
    background: rgba(255, 255, 255, 0.08);
    color: #ffffff;
  }
  .hud-spec-bar.active {
    background: rgba(255, 255, 255, 0.07);
    border-color: var(--ag-color);
    color: #f8fafc;
  }
  .spec-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--ag-color);
    box-shadow: 0 0 6px var(--ag-color);
    flex-shrink: 0;
  }
  .spec-name {
    flex: 1;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-weight: 600;
  }
  .spec-state {
    font-family: var(--font-en, 'Outfit', sans-serif);
    font-size: 9px;
    font-weight: 700;
    color: var(--ag-color);
    flex-shrink: 0;
  }

  .hud-kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 6px;
  }
  @media (max-width: 1024px) {
    .hud-kpi-grid {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
  }
  @media (max-width: 640px) {
    .hud-spectrum-bars {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
  }
  .hud-kpi-box {
    background: rgba(15, 23, 42, 0.75);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 8px;
    padding: 6px 4px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
  }
  .hud-kpi-box.green {
    background: rgba(16, 185, 129, 0.1);
    border-color: rgba(16, 185, 129, 0.3);
  }
  .hud-kpi-box.cyan {
    background: rgba(6, 182, 212, 0.1);
    border-color: rgba(6, 182, 212, 0.3);
  }
  .hud-kpi-box.violet {
    background: rgba(168, 85, 247, 0.1);
    border-color: rgba(168, 85, 247, 0.3);
  }
  .kpi-val {
    font-family: var(--font-en, 'Outfit', sans-serif);
    font-size: 14px;
    font-weight: 800;
    color: #f8fafc;
    line-height: 1.1;
  }
  .hud-kpi-box.green .kpi-val { color: #34d399; }
  .hud-kpi-box.cyan .kpi-val { color: #38bdf8; }
  .hud-kpi-box.violet .kpi-val { color: #c084fc; }
  .kpi-lbl {
    font-size: 9.5px;
    color: #94a3b8;
    margin-top: 2px;
  }

  /* ── CENTRAL 3D SCI-FI LAB HOST ── */
  .prism-3d-lab-host {
    position: relative;
    flex: 1;
    width: 100%;
    min-height: 260px;
    display: flex;
    flex-direction: column;
  }

  /* ═══════════════════════════════════════════════════════════════════
     RIGHT DOCKED PANEL: COMPACT AI PROMPT & COMMAND CONSOLE
     ═══════════════════════════════════════════════════════════════════ */
  .prism-prompt-dock {
    display: flex;
    flex-direction: column;
    background: rgba(14, 17, 28, 0.86);
    border: 1px solid rgba(168, 85, 247, 0.28);
    border-radius: 18px;
    backdrop-filter: blur(18px);
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.42);
    min-height: 0;
    min-width: 0;
    height: 100%;
    overflow: hidden;
  }

  @media (max-width: 1220px) {
    .prism-stage-card {
      height: auto;
    }
    .prism-prompt-dock {
      height: 560px;
      min-height: 460px;
    }
  }

  .dock-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 12px 16px;
    background: rgba(20, 24, 38, 0.85);
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  }
  .dock-header-left {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .dock-prism-icon {
    width: 34px;
    height: 34px;
    border-radius: 10px;
    background: linear-gradient(135deg, rgba(255, 255, 255, 0.2), rgba(168, 85, 247, 0.35));
    border: 1px solid rgba(255, 255, 255, 0.4);
    color: #ffffff;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }
  .dock-header h3 {
    margin: 0;
    font-size: 14.5px;
    font-weight: 700;
    color: #f8fafc;
  }
  .dock-header p {
    margin: 1px 0 0 0;
    font-size: 11px;
    color: #94a3b8;
  }

  .btn-dock-clear {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 5px 10px;
    border-radius: 8px;
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.1);
    color: #94a3b8;
    font-size: 11.5px;
    cursor: pointer;
    transition: all 0.2s ease;
  }
  .btn-dock-clear:hover {
    background: rgba(244, 63, 94, 0.15);
    border-color: rgba(244, 63, 94, 0.35);
    color: #fda4af;
  }

  /* Target Agent Routing Bar */
  .dock-routing-strip {
    padding: 8px 14px;
    background: rgba(10, 12, 22, 0.65);
    border-bottom: 1px solid rgba(255, 255, 255, 0.07);
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .routing-strip-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
  }
  .routing-lbl {
    font-size: 11px;
    font-weight: 600;
    color: #94a3b8;
  }
  .routing-mode-switch {
    display: inline-flex;
    gap: 4px;
    background: rgba(255, 255, 255, 0.04);
    padding: 2px;
    border-radius: 7px;
  }
  .mode-btn {
    border: none;
    background: transparent;
    color: #94a3b8;
    font-size: 10.5px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 5px;
    cursor: pointer;
    transition: all 0.18s ease;
  }
  .mode-btn.active {
    background: rgba(168, 85, 247, 0.28);
    color: #ffffff;
  }

  .agent-mini-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
  }
  .agent-mini-pill {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 3px 8px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.08);
    color: #94a3b8;
    font-size: 10.5px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.18s ease;
  }
  .agent-mini-pill.active {
    background: rgba(255, 255, 255, 0.09);
    border-color: var(--pill-color);
    color: #f8fafc;
  }
  .pill-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--pill-color);
    box-shadow: 0 0 6px var(--pill-color);
  }

  /* Chat Messages Feed */
  .dock-chat-messages {
    flex: 1;
    min-height: 0;
    min-width: 0;
    overflow-y: auto;
    padding: 14px;
    display: flex;
    flex-direction: column;
    gap: 14px;
    scroll-behavior: smooth;
  }

  .dock-msg-row {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .dock-msg-row.user {
    align-items: flex-end;
  }
  .dock-msg-row.assistant {
    align-items: flex-start;
  }

  .dock-msg-meta {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 10.5px;
    padding: 0 4px;
  }
  .white-cmd-badge {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 1.5px 8px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.16);
    border: 1px solid rgba(255, 255, 255, 0.55);
    color: #ffffff;
    font-family: var(--font-en, 'Outfit', sans-serif);
    font-size: 9.5px;
    font-weight: 700;
  }
  .w-dot {
    width: 5px;
    height: 5px;
    border-radius: 50%;
    background: #ffffff;
    box-shadow: 0 0 6px #ffffff;
  }
  .role-label {
    font-weight: 700;
    color: #c084fc;
  }
  .msg-time {
    color: #94a3b8;
  }

  .dock-msg-bubble {
    position: relative;
    max-width: 94%;
    padding: 11px 14px;
    border-radius: 14px;
    font-size: 13px;
    line-height: 1.55;
    color: #f1f5f9;
    background: rgba(22, 26, 42, 0.9);
    border: 1px solid rgba(255, 255, 255, 0.09);
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.25);
  }
  .dock-msg-bubble.assistant {
    border-top-left-radius: 4px;
    border-color: rgba(168, 85, 247, 0.24);
    padding-right: 38px;
  }
  .dock-msg-bubble.user {
    border-top-right-radius: 4px;
    background: linear-gradient(135deg, rgba(255, 255, 255, 0.14), rgba(99, 102, 241, 0.24));
    border-color: rgba(255, 255, 255, 0.45);
    color: #ffffff;
  }

  .msg-spectrum-tags {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
    margin-top: 8px;
    padding-top: 7px;
    border-top: 1px solid rgba(255, 255, 255, 0.07);
  }
  .msg-ag-chip {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 1.5px 7px;
    border-radius: 6px;
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid var(--chip-color);
    color: #e2e8f0;
    font-size: 10px;
    font-weight: 600;
  }
  .c-dot {
    width: 5px;
    height: 5px;
    border-radius: 50%;
    background: var(--chip-color);
  }

  .btn-copy-msg {
    position: absolute;
    top: 8px;
    right: 8px;
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.12);
    color: #94a3b8;
    border-radius: 6px;
    width: 26px;
    height: 26px;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    opacity: 0;
    transition: all 0.2s ease;
  }
  .dock-msg-bubble:hover .btn-copy-msg,
  .dock-msg-bubble:focus-within .btn-copy-msg,
  .btn-copy-msg:focus-visible {
    opacity: 1;
  }
  .btn-copy-msg:hover {
    background: rgba(255, 255, 255, 0.15);
    color: #ffffff;
  }
  .btn-copy-msg:focus-visible {
    outline: 2px solid var(--primary, #6366f1);
    outline-offset: 2px;
  }
  @media (hover: none), (pointer: coarse) {
    .btn-copy-msg {
      opacity: 1;
    }
  }

  /* Quick Prompt Chips Bar */
  .dock-quick-prompts {
    padding: 8px 12px;
    background: rgba(10, 12, 20, 0.72);
    border-top: 1px solid rgba(255, 255, 255, 0.07);
  }
  .qp-scroll-row {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 6px;
  }
  .dock-qp-chip {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 6px 9px;
    border-radius: 8px;
    background: rgba(255, 255, 255, 0.035);
    border: 1px solid rgba(255, 255, 255, 0.09);
    color: #e2e8f0;
    font-size: 11px;
    font-weight: 600;
    cursor: pointer;
    text-align: left;
    transition: all 0.18s ease;
    overflow: hidden;
  }
  .dock-qp-chip:hover:not(:disabled) {
    background: rgba(168, 85, 247, 0.15);
    border-color: rgba(255, 255, 255, 0.4);
    transform: translateY(-1px);
  }
  .qp-ico {
    flex-shrink: 0;
  }
  .qp-lbl {
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  /* Bottom Prompt Input Box */
  .dock-input-area {
    padding: 10px 12px 12px;
    background: rgba(9, 11, 18, 0.9);
    border-top: 1px solid rgba(255, 255, 255, 0.08);
  }
  .dock-input-box {
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 10px 12px;
    border-radius: 13px;
    background: rgba(18, 22, 36, 0.92);
    border: 1px solid rgba(168, 85, 247, 0.3);
    transition: all 0.25s ease;
  }
  .dock-input-box:focus-within,
  .dock-input-box.has-text {
    border-color: rgba(255, 255, 255, 0.65);
    box-shadow: 0 0 18px rgba(255, 255, 255, 0.12), 0 0 24px rgba(168, 85, 247, 0.2);
  }
  .dock-input-box textarea {
    width: 100%;
    background: transparent;
    border: none;
    color: #f8fafc;
    font-family: var(--font-th);
    font-size: 13px;
    line-height: 1.45;
    resize: none;
    min-height: 38px;
    max-height: 110px;
    outline: none;
  }
  .dock-input-footer {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding-top: 6px;
    border-top: 1px solid rgba(255, 255, 255, 0.06);
  }
  .input-hint {
    font-size: 10.5px;
    color: #94a3b8;
  }
  .input-hint strong {
    color: #ffffff;
  }

  .btn-dispatch-beam {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 6px 13px;
    border-radius: 9px;
    border: 1px solid rgba(255, 255, 255, 0.12);
    background: rgba(255, 255, 255, 0.06);
    color: #94a3b8;
    font-size: 12px;
    font-weight: 700;
    cursor: not-allowed;
    transition: all 0.22s cubic-bezier(0.16, 1, 0.3, 1);
  }
  .btn-dispatch-beam.active {
    background: linear-gradient(135deg, #ffffff 0%, #c7d2fe 30%, #818cf8 65%, #a855f7 100%);
    border-color: #ffffff;
    color: #090b10;
    cursor: pointer;
    box-shadow: 0 0 18px rgba(255, 255, 255, 0.45), 0 4px 14px rgba(168, 85, 247, 0.4);
  }
  .btn-dispatch-beam.active:hover {
    transform: translateY(-1px) scale(1.02);
    box-shadow: 0 0 24px rgba(255, 255, 255, 0.7), 0 6px 18px rgba(168, 85, 247, 0.55);
  }

  /* Loading & Typing Indicator */
  .prism-loading-row {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .typing-indicator {
    display: flex;
    align-items: center;
    gap: 4px;
  }
  .typing-indicator span {
    width: 6px;
    height: 6px;
    background: #ffffff;
    box-shadow: 0 0 8px #ffffff;
    border-radius: 50%;
    animation: typingPulseWave 1.4s infinite ease-in-out both;
  }
  .typing-indicator span:nth-child(1) { animation-delay: -0.32s; }
  .typing-indicator span:nth-child(2) { animation-delay: -0.16s; }

  @keyframes typingPulseWave {
    0%, 80%, 100% { transform: scale(0.35); opacity: 0.4; }
    40% { transform: scale(1); opacity: 1; }
  }
  @keyframes pulseOrb {
    0%, 100% { opacity: 1; transform: scale(1); }
    50% { opacity: 0.5; transform: scale(0.85); }
  }

  .loading-label {
    font-size: 11.5px;
    color: #e2e8f0;
  }

  /* Markdown Preview inside Chat Dock */
  :global(.markdown-preview .code-block-wrapper) {
    margin: 8px 0;
    border-radius: 8px;
    overflow: hidden;
    background: #090b10;
    border: 1px solid rgba(255, 255, 255, 0.1);
  }
  :global(.markdown-preview .code-header) {
    background: rgba(255, 255, 255, 0.05);
    padding: 4px 10px;
    font-size: 9.5px;
    font-weight: 700;
    color: #c084fc;
    letter-spacing: 0.08em;
    border-bottom: 1px solid rgba(255, 255, 255, 0.06);
  }
  :global(.markdown-preview pre) {
    margin: 0;
    padding: 10px;
    overflow-x: auto;
    font-family: 'Fira Code', 'Courier New', monospace;
    font-size: 12px;
    color: #e6edf3;
  }
  :global(.markdown-preview .inline-code) {
    background: rgba(168, 85, 247, 0.16);
    color: #d8b4fe;
    padding: 1px 5px;
    border-radius: 4px;
    font-family: monospace;
    font-size: 12px;
  }
  :global(.markdown-preview .custom-list) {
    margin: 6px 0;
    padding-left: 18px;
  }
  :global(.markdown-preview .list-item) {
    margin-bottom: 3px;
  }

  @media (prefers-reduced-motion: reduce) {
    .status-dot,
    .typing-indicator span {
      animation: none !important;
    }
  }
</style>
