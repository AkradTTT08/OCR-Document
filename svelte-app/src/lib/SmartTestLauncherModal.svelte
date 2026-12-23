<script>
  import { createEventDispatcher, onDestroy } from 'svelte';
  import { fade, scale, slide } from 'svelte/transition';
  import SpectraLoading from './SpectraLoading.svelte';
  import { toast } from './toastStore.js';

  export let projectId = '';
  export let projectName = '';
  export let cardData = null; // { id, title, description, ext_card_id, ... }
  export let isOpen = false;

  const dispatch = createEventDispatcher();

  let isLoadingMapping = true;
  let mappingError = null;

  // Configuration state
  let targetEnvironment = '';
  let userRole = 'Admin';
  let baseUrl = '';
  let routePath = '';
  let fullTargetUrl = '';
  let routeSource = 'none'; // 'card' | 'sitemap' | 'none'
  let routeCandidates = [];

  let environments = [];

  $: selectedEnv = environments.find(e => e.name === targetEnvironment) || null;
  $: siteEnv = environments.find(e => e.configured && hostOf(e.url) === hostOf(baseUrl)) || null;

  function hostOf(url) {
    try { return new URL(url).host; } catch { return ''; }
  }

  let testCases = [];
  let testSteps = [];
  let matchedSitemapNode = null;
  let srsReferences = [];

  // Smart Dual-Mode Execution state ('playwright_automation' | 'ai_inspection')
  let executionMode = 'playwright_automation';
  let recommendedMode = 'playwright_automation';
  let modeReason = '';
  let automatedTcMap = {};

  // Execution state
  let isExecuting = false;
  let executionProgressStep = 0;
  let executionResult = null;
  let executionError = null;
  let isLogsOpen = false;
  let progressInterval = null;

  $: {
    const cleanBase = (baseUrl || '').trim().replace(/\/+$/, '');
    const trimmedRoute = (routePath || '').trim();
    if (!cleanBase) {
      fullTargetUrl = '';
    } else if (!trimmedRoute) {
      fullTargetUrl = '';
    } else {
      const cleanRoute = trimmedRoute.startsWith('/') ? trimmedRoute : `/${trimmedRoute}`;
      fullTargetUrl = `${cleanBase}${cleanRoute}`;
    }
  }

  $: if (isOpen && cardData) {
    loadMapping();
  }

  onDestroy(() => {
    if (progressInterval) {
      clearInterval(progressInterval);
      progressInterval = null;
    }
  });

  function handleWindowKeydown(event) {
    if (isOpen && event.key === 'Escape' && !isExecuting) {
      closeModal();
    }
  }

  function handleEnvChange(envName) {
    targetEnvironment = envName;
    const found = environments.find(e => e.name === envName);
    if (found && found.url) {
      baseUrl = found.url;
    }
  }

  async function loadMapping() {
    isLoadingMapping = true;
    mappingError = null;
    executionResult = null;
    executionError = null;

    try {
      const res = await fetch('/api/agent/map_test_card', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_id: projectId,
          card_data: cardData
        })
      });

      if (!res.ok) throw new Error(`Server returned HTTP ${res.status}`);
      const data = await res.json();

      if (data.success) {
        routePath = data.target_route || '';
        routeSource = data.route_source || 'none';
        routeCandidates = data.route_candidates || [];
        environments = data.environments || [];
        
        // Automatically select the configured default site environment
        const defEnv = (environments || []).find(e => e.is_default);
        if (defEnv) {
          targetEnvironment = defEnv.name;
          baseUrl = defEnv.url;
        } else {
          targetEnvironment = '';
          baseUrl = '';
        }
        
        testCases = (data.test_cases || []).map((tc, i) => ({
          ...tc,
          tc_id: tc.tc_id || tc.id || `TC-${i + 1}`,
          id: tc.tc_id || tc.id || `TC-${i + 1}`,
          source: tc.source || 'srs',
          selected: true
        }));
        testSteps = data.test_steps || [];
        matchedSitemapNode = data.matched_sitemap_node;
        srsReferences = data.srs_references || [];
        automatedTcMap = data.automated_tc_map || {};
        recommendedMode = data.recommended_mode || (testCases.length > 0 ? 'playwright_automation' : 'ai_inspection');
        executionMode = recommendedMode;
        modeReason = data.mode_reason || '';
      } else {
        mappingError = data.error || 'Failed to auto-map test card';
      }
    } catch (err) {
      console.error('Error auto-mapping test card:', err);
      mappingError = 'ไม่สามารถเชื่อมต่อ AI Mapping Engine ได้ กรุณาลองใหม่อีกครั้ง';
    } finally {
      isLoadingMapping = false;
    }
  }

  // Custom Test Case Management
  let showAddCustomTc = false;
  let newTcTitle = '';
  let newTcExpected = '';
  let newTcType = 'Positive';

  function addCustomTestCase() {
    if (!newTcTitle.trim()) return;
    const newId = `TC-CUSTOM-${testCases.length + 1}`;
    testCases = [
      ...testCases,
      {
        id: newId,
        title: newTcTitle.trim(),
        expected_result: newTcExpected.trim(),
        type: newTcType,
        source: 'custom',
        selected: true
      }
    ];
    newTcTitle = '';
    newTcExpected = '';
    newTcType = 'Positive';
    showAddCustomTc = false;
  }

  function removeTestCase(index) {
    testCases = testCases.filter((_, i) => i !== index);
  }

  function toggleAllTestCases(select) {
    testCases = testCases.map(tc => ({ ...tc, selected: select }));
  }

  $: selectedTestCasesCount = testCases.filter(tc => tc.selected).length;

  async function startExecution() {
    if (executionMode === 'playwright_automation' && selectedTestCasesCount === 0) {
      toast('กรุณาเลือก Test Case อย่างน้อย 1 ข้อ หรือสลับเป็นโหมด AI Agent ตรวจและสรุปผล', 'warning');
      return;
    }

    if (executionMode === 'playwright_automation' && !fullTargetUrl) {
      toast('กรุณาระบุ Base URL และ Route Path ของหน้าที่จะทดสอบ', 'warning');
      return;
    }

    isExecuting = true;
    executionError = null;
    executionResult = null;
    executionProgressStep = 1;

    // Simulated progress steps during execution
    if (progressInterval) {
      clearInterval(progressInterval);
    }
    progressInterval = setInterval(() => {
      if (executionProgressStep < 3) {
        executionProgressStep += 1;
      }
    }, 2000);

    try {
      const selectedCases = testCases.filter(tc => tc.selected).map(tc => ({
        ...tc,
        tc_id: tc.tc_id || tc.id
      }));
      const res = await fetch('/api/agent/execute_test_card', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_id: projectId,
          execution_mode: executionMode,
          save_to_automation: executionMode === 'playwright_automation',
          target_url: executionMode === 'playwright_automation' ? fullTargetUrl : '',
          environment: targetEnvironment || 'CUSTOM',
          user_role: userRole,
          test_cases: selectedCases,
          test_steps: testSteps,
          card_id: cardData?.saved_id || cardData?.id || cardData?.raw_ext_id || cardData?.ext_card_id,
          card_title: cardData?.title || 'Test Feature',
          description: cardData?.description || '',
          card_labels: cardData?.labels || [],
          card_type: cardData?.type || '',
          card_comments: (cardData?.actions || []).map(a => a.text || '').filter(Boolean)
        })
      });

      if (progressInterval) {
        clearInterval(progressInterval);
        progressInterval = null;
      }
      const data = await res.json().catch(() => ({}));
      if (!res.ok && !data.error) throw new Error(`Server returned HTTP ${res.status}`);

      if (data.success) {
        executionResult = data;
        if (data.automated_tc_map) {
          automatedTcMap = { ...automatedTcMap, ...data.automated_tc_map };
        }
        dispatch('test_completed', data);
      } else {
        executionError = data.error || 'Execution failed';
      }
    } catch (err) {
      if (progressInterval) {
        clearInterval(progressInterval);
        progressInterval = null;
      }
      console.error('Test execution error:', err);
      executionError = 'เกิดข้อผิดพลาดในการรัน Playwright หรือ AI Evaluator: ' + err.message;
    } finally {
      if (progressInterval) {
        clearInterval(progressInterval);
        progressInterval = null;
      }
      isExecuting = false;
    }
  }

  function closeModal() {
    if (isExecuting) return;
    dispatch('close');
  }
</script>

<svelte:window on:keydown={handleWindowKeydown} />

{#if isOpen}
  <!-- Backdrop -->
  <!-- svelte-ignore a11y-click-events-have-key-events -->
  <!-- svelte-ignore a11y-no-static-element-interactions -->
  <div class="test-modal-backdrop" transition:fade={{ duration: 180 }} on:click={closeModal}>
    <div
      class="test-modal-window"
      role="dialog"
      aria-modal="true"
      aria-labelledby="smart-launcher-title"
      in:scale={{ start: 0.96, duration: 200 }}
      on:click|stopPropagation
    >
      
      <!-- Top Modal Header -->
      <div class="test-modal-header">
        <div class="header-left">
          <div class="agent-icon-badge" aria-hidden="true">🚀</div>
          <div class="header-title-wrap">
            <div class="modal-title-row">
              <h3 class="modal-main-title" id="smart-launcher-title">Smart AI Test Agent Execution</h3>
              <span class="project-tag-pill">{projectName || 'Project'}</span>
            </div>
            <p class="modal-subtitle">AI Auto-Mapping: ระบุ Target URL, หน้าจอ, และ Test Cases จาก RAG & Traceability Matrix โดยอัตโนมัติ</p>
          </div>
        </div>

        <button
          type="button"
          class="btn-modal-close"
          aria-label="ปิดหน้าต่าง"
          on:click={closeModal}
          disabled={isExecuting}
        >✕</button>
      </div>

      <!-- Modal Body -->
      <div class="test-modal-body">
        
        <!-- Target Card Summary Card -->
        {#if cardData}
          <div class="target-feature-card">
            <div class="feature-info-row">
              <span class="feature-icon" aria-hidden="true">🎯</span>
              <div class="feature-text">
                <div class="feature-label">Feature / Task ที่เลือกทดสอบ:</div>
                <div class="feature-title">{cardData.title}</div>
                {#if cardData.description}
                  <div class="feature-desc">{cardData.description}</div>
                {/if}
              </div>
            </div>
          </div>
        {/if}

        {#if isLoadingMapping}
          <div class="mapping-loading-state">
            <SpectraLoading 
              title="AI Agent กำลังวิเคราะห์ RAG Knowledge Base & Sitemap..." 
              status="กำลังจับคู่ Route URL, เมนูหน้าจอ, Use Cases, และเลือก Test Cases ที่เกี่ยวข้อง" 
              size="compact"
            />
          </div>

        {:else if mappingError}
          <div class="error-banner" role="alert">
            <span>❌ {mappingError}</span>
            <button type="button" class="btn-retry" on:click={loadMapping}>🔄 ลองใหม่</button>
          </div>

        {:else}
          {#if executionError}
            <div class="error-banner" role="alert" transition:slide={{ duration: 160 }}>
              <span>❌ {executionError}</span>
              <button type="button" class="btn-retry" on:click={() => (executionError = null)}>ปิดข้อความ</button>
            </div>
          {/if}

          <!-- MAIN CONFIG & EXECUTION VIEW -->
          {#if !executionResult}
            <!-- Smart Dual-Mode Selector -->
            <div class="exec-mode-panel" role="radiogroup" aria-label="เลือกโหมดการทดสอบ">
              <div class="exec-mode-grid">
                <button
                  type="button"
                  role="radio"
                  aria-checked={executionMode === 'playwright_automation'}
                  class="exec-mode-card"
                  class:active={executionMode === 'playwright_automation'}
                  on:click={() => (executionMode = 'playwright_automation')}
                >
                  <div class="mode-card-head">
                    <span class="mode-ico indigo" aria-hidden="true">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" width="16" height="16">
                        <polygon points="5 3 19 12 5 21 5 3"></polygon>
                      </svg>
                    </span>
                    <strong>Playwright Automate</strong>
                    {#if recommendedMode === 'playwright_automation'}
                      <span class="mode-rec-pill">แนะนำ</span>
                    {/if}
                  </div>
                  <p>แปลง Test Cases เป็นสคริปต์ <code>.spec.ts</code> รันทดสอบจริงด้วย Playwright และบันทึกเข้า <strong>QA Test Automation</strong> เพื่อติดตาม Coverage</p>
                </button>

                <button
                  type="button"
                  role="radio"
                  aria-checked={executionMode === 'ai_inspection'}
                  class="exec-mode-card"
                  class:active={executionMode === 'ai_inspection'}
                  on:click={() => (executionMode = 'ai_inspection')}
                >
                  <div class="mode-card-head">
                    <span class="mode-ico cyan" aria-hidden="true">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" width="16" height="16">
                        <circle cx="11" cy="11" r="8"></circle>
                        <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
                      </svg>
                    </span>
                    <strong>AI Agent ตรวจและสรุปผล</strong>
                    {#if recommendedMode === 'ai_inspection'}
                      <span class="mode-rec-pill">แนะนำ</span>
                    {/if}
                  </div>
                  <p>สำหรับการ์ดที่ไม่ใช่ Test Case (เช่น เอกสาร / แผนงาน / Config) — AI ตรวจสอบรายละเอียด คอมเมนต์ และคลัง KB แล้วสรุป Verdict &amp; Findings <strong>โหมดนี้ไม่ได้เปิดเว็บทดสอบ</strong></p>
                </button>
              </div>
              {#if modeReason}
                <div class="mode-reason-line">{modeReason}</div>
              {/if}
            </div>

            <div class="config-grid-layout" transition:fade>
              
              <!-- LEFT COLUMN: ENVIRONMENT & TARGET URL -->
              <div class="config-col left">
                <div class="section-card">
                  <div class="section-card-title">
                    <span>🌐 1. กำหนด Environment & Target URL</span>
                  </div>

                  <!-- Environment Buttons -->
                  <div class="form-group">
                    <span class="form-label" id="env-select-label">เลือกสภาพแวดล้อม (Environment):</span>
                    <div class="env-button-group" role="group" aria-labelledby="env-select-label">
                      {#each environments as env}
                        <button 
                          type="button"
                          class="btn-env-select" 
                          class:active={selectedEnv === env} 
                          disabled={!env.configured}
                          on:click={() => handleEnvChange(env.name)}>
                          <span class="env-code">
                            {env.name}
                            {#if env.is_default}
                              <span class="env-default-tag">★ Default</span>
                            {/if}
                          </span>
                          <span class="env-desc">{env.configured ? hostOf(env.url) : 'ยังไม่ได้ตั้ง URL'}</span>
                        </button>
                      {/each}
                    </div>
                  </div>

                  <!-- Base URL & Route Path -->
                  <div class="form-group">
                    <label class="form-label" for="base-url-input">Base URL:</label>
                    <input 
                      id="base-url-input"
                      type="text" 
                      class="custom-text-input" 
                      bind:value={baseUrl} 
                      placeholder="เช่น https://uat.example.com"
                    />
                    {#if !environments.some(e => e.configured)}
                      <p class="target-hint warn">โปรเจกต์นี้ยังไม่ได้ตั้งเว็บจริง — ตั้ง Site URL ในหน้าจัดการโปรเจกต์ หรือกรอก Base URL ที่นี่สำหรับรอบนี้</p>
                    {/if}
                  </div>

                  <div class="form-group">
                    <div class="label-with-badge">
                      <label class="form-label" for="route-path-input">Route Path (เส้นทางหน้าจอ):</label>
                      {#if matchedSitemapNode}
                        <span class="sitemap-match-tag">🗺️ Matched Sitemap: {matchedSitemapNode.title}</span>
                      {/if}
                    </div>
                    <input 
                      id="route-path-input"
                      type="text" 
                      class="custom-text-input" 
                      bind:value={routePath} 
                      placeholder="เช่น /transection-cert/table (หน้าแรกใส่ /)"
                    />
                    {#if routeSource === 'card'}
                      <p class="target-hint">อ่านจากรายละเอียดการ์ด</p>
                      {#if routeCandidates.length > 1}
                        <div class="route-choices">
                          {#each routeCandidates as r}
                            <button type="button" class="route-choice" class:active={routePath === r} on:click={() => (routePath = r)}>{r}</button>
                          {/each}
                        </div>
                      {/if}
                    {:else if routeSource === 'sitemap'}
                      <p class="target-hint">เทียบจาก Sitemap ของโปรเจกต์ กรุณาตรวจว่าตรงกับการ์ด</p>
                    {:else}
                      <p class="target-hint warn">การ์ดไม่ได้ระบุหน้าไว้ กรุณากรอก Route Path เอง (ใส่ในการ์ดว่า "หน้า /ชื่อหน้า" แล้วครั้งต่อไประบบจะอ่านให้)</p>
                    {/if}
                  </div>

                  <!-- Full Resolved URL Preview Box -->
                  <div class="resolved-url-preview">
                    <div class="preview-label">👉 Target Full URL ที่ Agent จะเข้าไปทดสอบ:</div>
                    <div class="preview-url-text">{fullTargetUrl || '— กรุณาระบุ Base URL และ Route Path —'}</div>
                  </div>

                  {#if baseUrl}
                    <p class="target-hint" class:warn={!siteEnv?.has_account}>
                      {siteEnv?.has_account
                        ? 'จะล็อกอินด้วยบัญชีทดสอบที่บันทึกไว้ของเว็บนี้ก่อนเปิดหน้า'
                        : 'ยังไม่พบบัญชีทดสอบของเว็บนี้ ถ้าหน้านี้ต้องล็อกอินจะทดสอบไม่ได้ — บันทึกบัญชีใน QA Test Automation (Phase 3)'}
                    </p>
                  {/if}

                  <!-- User Role (context for the script only) -->
                  <div class="form-group mt-3">
                    <label class="form-label" for="user-role-select">บทบาทที่ระบุในสคริปต์ (ไม่ได้สลับบัญชีล็อกอิน):</label>
                    <select id="user-role-select" class="custom-select-input" bind:value={userRole}>
                      <option value="Admin">🛡️ Admin (ผู้ดูแลระบบสูงสุด)</option>
                      <option value="Operator">👷 Operator (เจ้าหน้าที่ปฏิบัติการ)</option>
                      <option value="Approver">✍️ Approver (ผู้อนุมัติเอกสาร)</option>
                      <option value="User">👤 Standard User (ผู้ใช้งานทั่วไป)</option>
                    </select>
                  </div>

                  {#if srsReferences && srsReferences.length > 0}
                    <div class="srs-refs-box">
                      <span class="srs-label">📚 อ้างอิงข้อกำหนดจาก RAG:</span>
                      {#each srsReferences as srs}
                        <span class="srs-tag">{srs}</span>
                      {/each}
                    </div>
                  {/if}
                </div>
              </div>

              <!-- RIGHT COLUMN: TEST CASES (Playwright mode) OR INSPECTION SCOPE (AI Inspection mode) -->
              <div class="config-col right">
                {#if executionMode === 'ai_inspection'}
                  <div class="section-card">
                    <div class="section-card-title">
                      <span>2. ขอบเขตการตรวจสอบด้วย AI Agent (AI Inspection)</span>
                    </div>
                    <div class="inspection-scope-box">
                      <p class="inspection-lead">
                        โหมดนี้เหมาะสำหรับการ์ดงานที่ไม่ได้เป็น Functional Test Case (เช่น งานเอกสาร, การตั้งค่า, งานวางแผน หรือรีวิว) — ระบบจะไม่สร้างสคริปต์ Playwright แต่จะให้ AI Agent ตรวจสอบความครบถ้วนและสรุปผลทันที:
                      </p>
                      <ul class="inspection-checklist">
                        <li><strong>ไม่ได้เปิดเว็บ</strong> ผล PASS จึงไม่ได้แปลว่าหน้าเว็บทำงานถูกต้อง</li>
                        <li>ตรวจสอบรายละเอียดการ์ด (Title, Description, Labels) และความคิดเห็นล่าสุด</li>
                        <li>เทียบความสอดคล้องกับเอกสารในคลังความรู้ (Knowledge Base / SRS) ของโครงการ</li>
                        <li>สรุปสถานะ <strong>PASS / FAIL / NEEDS_REVIEW</strong> พร้อม Findings และข้อเสนอแนะ</li>
                      </ul>
                    </div>
                  </div>
                {:else}
                <div class="section-card">
                  <div class="section-card-title-row">
                    <div class="section-card-title">
                      <span>📋 2. รายการ Test Cases ({testCases.length})</span>
                    </div>
                    <div class="test-case-actions">
                      <button type="button" class="btn-toggle-tc" on:click={() => toggleAllTestCases(true)}>เลือกทั้งหมด</button>
                      <button type="button" class="btn-toggle-tc" on:click={() => toggleAllTestCases(false)}>ยกเลิกทั้งหมด</button>
                      <button type="button" class="btn-add-custom-tc" on:click={() => showAddCustomTc = !showAddCustomTc}>
                        {showAddCustomTc ? '✕ ปิดฟอร์ม' : '➕ เพิ่มเคสเอง'}
                      </button>
                    </div>
                  </div>

                  <div class="tc-source-explainer">
                    <span class="explainer-icon">💡</span>
                    <span>
                      เนื่องจากการ์ดนี้ยังไม่มีการเขียน Test Case ไว้ AI Agent จึงวิเคราะห์จากเอกสาร SRS & Sitemap ของโครงการเพื่อร่างเคสทดสอบตั้งต้นให้ ท่านสามารถกดลบ (🗑️) หรือกด <b>"➕ เพิ่มเคสเอง"</b> เพื่อกำหนดเคสที่ต้องการทดสอบจริงได้
                    </span>
                  </div>

                  <!-- Custom Test Case Inline Form -->
                  {#if showAddCustomTc}
                    <div class="custom-tc-form-box" transition:slide={{ duration: 160 }}>
                      <div class="custom-form-title">✍️ เพิ่ม Test Case กำหนดเอง</div>
                      <div class="custom-form-fields">
                        <div class="form-subgroup">
                          <span class="subgroup-label" id="new-tc-type-label">ประเภท (Type):</span>
                          <div class="type-toggle-group" role="group" aria-labelledby="new-tc-type-label">
                            <button type="button" class="type-pill" class:active={newTcType === 'Positive'} on:click={() => newTcType = 'Positive'}>
                              ✅ Positive Case
                            </button>
                            <button type="button" class="type-pill" class:active={newTcType === 'Negative'} on:click={() => newTcType = 'Negative'}>
                              ⚠️ Negative Case
                            </button>
                          </div>
                        </div>
                        <div class="form-subgroup">
                          <label for="new-tc-title">ชื่อเคสทดสอบ (Title) *:</label>
                          <input id="new-tc-title" type="text" class="form-input-sm" placeholder="เช่น ทดสอบบันทึกข้อมูลแบบไม่กรอกข้อมูลบังคับ..." bind:value={newTcTitle} />
                        </div>
                        <div class="form-subgroup">
                          <label for="new-tc-expected">ผลลัพธ์ที่คาดหวัง (Expected Result):</label>
                          <input id="new-tc-expected" type="text" class="form-input-sm" placeholder="เช่น ระบบต้องแจ้งเตือนข้อผิดพลาดและไม่ให้บันทึก..." bind:value={newTcExpected} />
                        </div>
                        <div class="custom-form-buttons">
                          <button type="button" class="btn-save-custom-tc" on:click={addCustomTestCase} disabled={!newTcTitle.trim()}>
                            ➕ เพิ่มลงในรายการ
                          </button>
                          <button type="button" class="btn-cancel-custom-tc" on:click={() => showAddCustomTc = false}>
                            ยกเลิก
                          </button>
                        </div>
                      </div>
                    </div>
                  {/if}

                  <div class="test-cases-scroll-list">
                    {#if testCases.length === 0}
                      <div class="empty-tc-text">ไม่พบ Test Cases ในระบบ (กด "➕ เพิ่มเคสเอง" เพื่อสร้างเคสใหม่)</div>
                    {:else}
                      {#each testCases as tc, idx (tc.id || idx)}
                        <div class="test-case-item-card" class:checked={tc.selected}>
                          <input type="checkbox" bind:checked={tc.selected} class="tc-checkbox" id={`tc-chk-${idx}`} />
                          <label for={`tc-chk-${idx}`} class="tc-info">
                            <div class="tc-header-row">
                              <span class="tc-id-badge">{tc.tc_id || tc.id || `TC-${idx+1}`}</span>
                              {#if automatedTcMap[tc.tc_id || tc.id]}
                                <span class="tc-auto-pill" title={`มีสคริปต์ใน QA Test Automation แล้ว: ${automatedTcMap[tc.tc_id || tc.id].filename}`}>
                                  Automated ✓
                                </span>
                              {/if}
                              <span class="tc-type-badge {tc.type === 'Negative' ? 'neg' : 'pos'}">
                                {tc.type === 'Negative' ? '⚠️ Negative' : '✅ Positive'}
                              </span>
                              {#if tc.source === 'custom'}
                                <span class="tc-source-badge custom">✍️ กำหนดเอง</span>
                              {:else}
                                <span class="tc-source-badge srs" title="AI วิเคราะห์สร้างขึ้นจากข้อกำหนด SRS ในระบบ">🤖 จากเอกสาร SRS</span>
                              {/if}
                            </div>
                            <div class="tc-title">{tc.title}</div>
                            {#if tc.expected_result}
                              <div class="tc-expected"><b>Expected:</b> {tc.expected_result}</div>
                            {/if}
                          </label>
                          <button
                            type="button"
                            class="btn-tc-delete"
                            title="ลบเคสนี้ออกจากการทดสอบ"
                            aria-label="ลบเคสนี้ออกจากการทดสอบ"
                            on:click|preventDefault|stopPropagation={() => removeTestCase(idx)}
                          >
                            🗑️
                          </button>
                        </div>
                      {/each}
                    {/if}
                  </div>

                  <!-- Suggested Test Steps Preview -->
                  {#if testSteps && testSteps.length > 0}
                    <div class="steps-preview-section">
                      <div class="steps-header">⚙️ ขั้นตอนการทดสอบ (Browser Action Steps):</div>
                      <div class="steps-list">
                        {#each testSteps as step}
                          <div class="step-row">
                            <span class="step-num">{step.step}</span>
                            <span class="step-action">{step.action}</span>
                            {#if step.target}
                              <span class="step-target">{step.target}</span>
                            {/if}
                          </div>
                        {/each}
                      </div>
                    </div>
                  {/if}
                </div>
                {/if}
              </div>

            </div>

          {:else}
            <!-- EXECUTION RESULT & EVIDENCE VIEW -->
            <div class="execution-result-view" transition:fade>
              
              <!-- Result Banner -->
              <div class="result-banner" class:passed={executionResult.is_passed} class:failed={!executionResult.is_passed}>
                <div class="result-badge-icon" aria-hidden="true">
                  {#if executionResult.is_passed}
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="24" height="24">
                      <polyline points="20 6 9 17 4 12"></polyline>
                    </svg>
                  {:else}
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="24" height="24">
                      <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path>
                      <line x1="12" y1="9" x2="12" y2="13"></line>
                      <line x1="12" y1="17" x2="12.01" y2="17"></line>
                    </svg>
                  {/if}
                </div>
                <div class="result-summary-text">
                  <div class="result-verdict-title">
                    <span class="result-mode-tag {(executionResult.resolved_mode || executionResult.execution_mode) === 'ai_inspection' ? 'inspect' : 'pw'}">
                      {(executionResult.resolved_mode || executionResult.execution_mode) === 'ai_inspection' ? 'AI Agent Inspection' : 'Playwright Automation Run'}
                    </span>
                    <span>VERDICT: {executionResult.verdict} (คะแนนความสอดคล้อง: {executionResult.score_percent || 0}%)</span>
                  </div>
                  <div class="result-summary-desc">{executionResult.summary}</div>
                </div>
              </div>

              {#if executionResult.saved_script}
                <div class="saved-script-banner">
                  <div class="saved-script-info">
                    <div class="saved-script-head">
                      <span class="tc-auto-pill">Automated ✓ บันทึกเข้า QA Test Automation แล้ว</span>
                      <code class="saved-script-file">{executionResult.saved_script.filename}</code>
                    </div>
                    {#if executionResult.saved_script.tc_ids && executionResult.saved_script.tc_ids.length > 0}
                      <div class="saved-script-tcs">
                        <span>ครอบคลุม Test Cases:</span>
                        {#each executionResult.saved_script.tc_ids as tid}
                          <span class="tc-id-badge">{tid}</span>
                        {/each}
                      </div>
                    {/if}
                  </div>
                  <button type="button" class="btn-goto-auto" on:click={() => dispatch('openAutomation')}>
                    ดู Script ใน QA Test Automation →
                  </button>
                </div>
              {/if}

              {#if executionResult.findings && executionResult.findings.length > 0}
                <div class="findings-panel">
                  <h4>รายการข้อค้นพบ (AI Inspection Findings)</h4>
                  <div class="findings-list">
                    {#each executionResult.findings as f}
                      <div class="finding-item sev-{(f.severity || 'info').toLowerCase()}">
                        <span class="finding-sev">{(f.severity || 'info').toUpperCase()}</span>
                        <div>
                          <strong>{f.title}</strong>
                          {#if f.detail}<p>{f.detail}</p>{/if}
                        </div>
                      </div>
                    {/each}
                  </div>
                </div>
              {/if}

              <!-- 2-Col Layout: Left (Criteria & Defects), Right (Screenshot Evidence) -->
              <div class="result-details-grid">
                
                <!-- Left: Evaluation Details -->
                <div class="eval-details-box">
                  
                  <!-- Matched Criteria -->
                  <div class="eval-section">
                    <h4>✅ รายการที่ผ่านการตรวจสอบ (Passed Requirements):</h4>
                    <ul class="criteria-list">
                      {#each (executionResult.matched_criteria || []) as mc}
                        <li class="criteria-item pass">{mc}</li>
                      {/each}
                    </ul>
                  </div>

                  <!-- Defects & Discrepancies -->
                  {#if executionResult.discrepancies && executionResult.discrepancies.length > 0}
                    <div class="eval-section defects">
                      <h4>❌ ข้อบกพร่องที่ตรวจพบ (Defects Detected):</h4>
                      <div class="defects-stack">
                        {#each executionResult.discrepancies as def}
                          <div class="defect-card">
                            <div class="defect-header">
                              <span class="defect-severity {def.severity?.toLowerCase()}">[{def.severity || 'Defect'}]</span>
                              <span class="defect-item">{def.item}</span>
                            </div>
                            {#if def.impact}
                              <div class="defect-impact"><b>ผลกระทบ:</b> {def.impact}</div>
                            {/if}
                          </div>
                        {/each}
                      </div>
                    </div>
                  {/if}

                  <!-- Recommendation -->
                  {#if executionResult.recommendation}
                    <div class="recommendation-card">
                      <b>💡 ข้อเสนอแนะสำหรับทีมพัฒนา/QA:</b>
                      <p>{executionResult.recommendation}</p>
                    </div>
                  {/if}

                  <!-- Execution Logs Accordion -->
                  {#if executionResult.logs}
                    <div class="logs-accordion">
                      <button type="button" class="btn-logs-toggle" on:click={() => isLogsOpen = !isLogsOpen}>
                        <span>📜 Browser Step Logs ({isLogsOpen ? 'ซ่อน' : 'แสดง'})</span>
                        <span>{isLogsOpen ? '▲' : '▼'}</span>
                      </button>
                      {#if isLogsOpen}
                        <pre class="logs-pre" transition:slide>{executionResult.logs}</pre>
                      {/if}
                    </div>
                  {/if}

                </div>

                <!-- Right: Screenshot Proof -->
                <div class="evidence-box">
                  <h4>📸 หลักฐานภาพถ่ายหน้าจอจริง (Live Proof Screenshot):</h4>
                  {#if executionResult.screenshot_url}
                    <div class="screenshot-frame">
                      <a href={executionResult.screenshot_url} target="_blank" rel="noreferrer" title="คลิกเพื่อดูภาพขนาดเต็ม">
                        <img src={executionResult.screenshot_url} alt="Test Evidence" class="proof-img" />
                      </a>
                      <div class="screenshot-caption">🔍 คลิกที่ภาพเพื่อเปิดดูความละเอียดสูงในแท็บใหม่</div>
                    </div>
                  {:else}
                    <div class="empty-shot">ไม่มีภาพถ่ายหน้าจอสำหรับรอบนี้</div>
                  {/if}
                </div>

              </div>

            </div>
          {/if}
        {/if}

      </div>

      <!-- Modal Footer -->
      <div class="test-modal-footer">
        {#if !executionResult}
          <div class="footer-left-info">
            {#if executionMode === 'playwright_automation'}
              <span class="tc-count-pill">Playwright Automate · เลือกแล้ว {selectedTestCasesCount} / {testCases.length} Test Cases</span>
            {:else}
              <span class="tc-count-pill">AI Agent Inspection · ตรวจการ์ด &amp; สรุปผล</span>
            {/if}
            {#if executionMode === 'playwright_automation'}<span class="target-env-pill">{targetEnvironment || 'CUSTOM'} ({userRole})</span>{/if}
          </div>

          <div class="footer-actions">
            <button type="button" class="btn-cancel" on:click={closeModal} disabled={isExecuting}>ยกเลิก</button>
            <button 
              type="button"
              class="btn-start-run" 
              on:click={startExecution} 
              disabled={isExecuting || isLoadingMapping || (executionMode === 'playwright_automation' && (selectedTestCasesCount === 0 || !fullTargetUrl))}>
              {#if isExecuting}
                <span class="spinner-small"></span>
                <span>{executionMode === 'ai_inspection' ? `กำลังตรวจสอบด้วย AI Agent (${executionProgressStep}/3)...` : `กำลังสร้าง & รัน Playwright (${executionProgressStep}/3)...`}</span>
              {:else}
                <span>{executionMode === 'ai_inspection' ? 'เริ่มตรวจและสรุปผลด้วย AI Agent' : 'สร้าง Script & รัน Playwright Automate'}</span>
              {/if}
            </button>
          </div>
        {:else}
          <div class="footer-left-info">
            <span class="test-done-pill">🎉 บันทึกผลการทดสอบลงประวัติโครงการเรียบร้อย</span>
          </div>
          <div class="footer-actions">
            <button type="button" class="btn-cancel" on:click={() => executionResult = null}>🔄 ปรับแต่งและรันใหม่</button>
            <button type="button" class="btn-finish" on:click={closeModal}>✅ เสร็จสิ้นและปิดหน้าต่าง</button>
          </div>
        {/if}
      </div>

    </div>
  </div>
{/if}

<style>
  .test-modal-backdrop {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background: rgba(3, 7, 18, 0.85);
    backdrop-filter: blur(8px);
    z-index: var(--z-modal, 10000);
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 20px;
  }

  .test-modal-window {
    background: #0b0f19;
    border: 1px solid rgba(139, 92, 246, 0.35);
    border-radius: 14px;
    width: 100%;
    max-width: 1100px;
    max-height: 90vh;
    display: flex;
    flex-direction: column;
    box-shadow: 0 25px 60px rgba(0, 0, 0, 0.8), 0 0 30px rgba(124, 58, 237, 0.15);
    overflow: hidden;
  }

  /* Header */
  .test-modal-header {
    background: linear-gradient(90deg, rgba(30, 58, 138, 0.35), rgba(15, 23, 42, 0.8));
    border-bottom: 1px solid rgba(255, 255, 255, 0.1);
    padding: 16px 22px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }

  .header-left {
    display: flex;
    align-items: center;
    gap: 14px;
    min-width: 0;
    flex: 1;
  }

  .header-title-wrap {
    min-width: 0;
    flex: 1;
  }

  .agent-icon-badge {
    font-size: 26px;
    background: rgba(124, 58, 237, 0.25);
    border: 1px solid rgba(139, 92, 246, 0.5);
    border-radius: 10px;
    width: 46px;
    height: 46px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }

  .modal-title-row {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }

  .modal-main-title {
    margin: 0;
    font-size: 1.15rem;
    font-weight: 700;
    color: #f8fafc;
    letter-spacing: 0.3px;
  }

  .project-tag-pill {
    background: rgba(59, 130, 246, 0.2);
    border: 1px solid rgba(59, 130, 246, 0.4);
    color: #93c5fd;
    font-size: 11px;
    padding: 2px 8px;
    border-radius: 4px;
    font-weight: 600;
  }

  .modal-subtitle {
    margin: 2px 0 0 0;
    font-size: 12px;
    color: #94a3b8;
  }

  .btn-modal-close {
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.12);
    color: #94a3b8;
    width: 32px;
    height: 32px;
    border-radius: 8px;
    cursor: pointer;
    font-size: 14px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    transition: all 0.15s;
  }
  .btn-modal-close:hover:not(:disabled) {
    background: rgba(239, 68, 68, 0.2);
    border-color: rgba(239, 68, 68, 0.4);
    color: #fca5a5;
  }

  /* Body */
  .test-modal-body {
    padding: 20px 24px;
    overflow-y: auto;
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }

  /* Target Feature Card */
  .target-feature-card {
    background: rgba(30, 41, 59, 0.5);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px;
    padding: 12px 16px;
  }

  .feature-info-row {
    display: flex;
    align-items: flex-start;
    gap: 12px;
  }
  .feature-icon { font-size: 20px; flex-shrink: 0; }
  .feature-text { min-width: 0; flex: 1; }
  .feature-label { font-size: 11px; color: #94a3b8; font-weight: 600; text-transform: uppercase; }
  .feature-title { font-size: 14px; color: #f1f5f9; font-weight: 700; margin-top: 2px; overflow-wrap: break-word; }
  .feature-desc { font-size: 12px; color: #cbd5e1; margin-top: 4px; line-height: 1.4; overflow-wrap: break-word; }

  /* Loading State */
  .mapping-loading-state {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 60px 20px;
    text-align: center;
    color: #94a3b8;
  }

  @keyframes spin {
    to { transform: rotate(360deg); }
  }

  /* Error Banner */
  .error-banner {
    background: rgba(239, 68, 68, 0.15);
    border: 1px solid rgba(239, 68, 68, 0.35);
    color: #fca5a5;
    padding: 12px 16px;
    border-radius: 8px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
    font-size: 13px;
  }
  .btn-retry {
    background: #ef4444;
    color: white;
    border: none;
    padding: 5px 12px;
    border-radius: 5px;
    font-size: 12px;
    cursor: pointer;
    font-weight: 600;
    flex-shrink: 0;
  }
  .btn-retry:hover {
    background: #dc2626;
  }

  /* Config Grid Layout */
  .config-grid-layout {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 18px;
    align-items: start;
  }

  .config-col {
    min-width: 0;
  }

  .section-card {
    background: rgba(15, 23, 42, 0.6);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px;
    padding: 16px;
    display: flex;
    flex-direction: column;
    gap: 12px;
    box-sizing: border-box;
  }

  .section-card-title {
    font-size: 13px;
    font-weight: 700;
    color: #60a5fa;
  }

  .section-card-title-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }

  .test-case-actions {
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
  }

  .btn-toggle-tc {
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.1);
    color: #cbd5e1;
    font-size: 11px;
    padding: 3px 8px;
    border-radius: 4px;
    cursor: pointer;
  }
  .btn-toggle-tc:hover { background: rgba(255, 255, 255, 0.15); color: white; }

  .form-group {
    display: flex;
    flex-direction: column;
    gap: 5px;
  }

  .mt-3 {
    margin-top: 12px;
  }

  .form-label {
    font-size: 11.5px;
    color: #94a3b8;
    font-weight: 600;
  }

  .label-with-badge {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }

  .sitemap-match-tag {
    background: rgba(16, 185, 129, 0.15);
    border: 1px solid rgba(16, 185, 129, 0.35);
    color: #6ee7b7;
    font-size: 11px;
    padding: 1px 6px;
    border-radius: 4px;
    font-weight: 600;
  }

  .custom-text-input {
    height: 36px;
    background: #030712;
    border: 1px solid var(--glass-border);
    color: #f1f5f9;
    padding: 0 10px;
    border-radius: 8px;
    font-size: 12.5px;
    font-family: monospace;
    transition: border-color 0.15s ease, box-shadow 0.15s ease;
  }
  .custom-text-input:focus {
    border-color: #8b5cf6;
  }
  .custom-text-input:focus-visible {
    outline: 2px solid var(--primary);
    outline-offset: 2px;
  }

  .custom-select-input {
    height: 36px;
    padding: 0 30px 0 10px;
    border-radius: 8px;
    font-size: 12.5px;
    border: 1px solid var(--glass-border);
    background-color: #030712;
    color: #f1f5f9;
  }
  .custom-select-input:focus-visible {
    border-color: #8b5cf6;
    outline: 2px solid var(--primary);
    outline-offset: 2px;
  }

  .env-button-group {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(100px, 1fr));
    gap: 8px;
  }

  .btn-env-select {
    background: #030712;
    border: 1px solid #334155;
    border-radius: 6px;
    padding: 8px;
    display: flex;
    flex-direction: column;
    align-items: center;
    cursor: pointer;
    transition: all 0.15s;
  }
  .btn-env-select:hover:not(:disabled) { border-color: #60a5fa; }
  .btn-env-select:disabled { opacity: 0.5; cursor: not-allowed; }
  .target-hint { margin: 4px 0 0; font-size: 12px; line-height: 1.5; color: #94a3b8; }
  .target-hint.warn { color: #fbbf24; }
  .route-choices { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }
  .route-choice {
    background: #030712;
    border: 1px solid #334155;
    border-radius: 6px;
    color: #cbd5e1;
    font-family: monospace;
    font-size: 12px;
    padding: 4px 8px;
    cursor: pointer;
  }
  .route-choice:hover { border-color: #60a5fa; }
  .route-choice.active { border-color: #3b82f6; color: #60a5fa; }
  .btn-env-select.active {
    background: rgba(59, 130, 246, 0.15);
    border-color: #3b82f6;
  }

  .env-code { font-weight: 700; color: #f8fafc; font-size: 12px; }
  .btn-env-select.active .env-code { color: #60a5fa; }
  .env-default-tag { font-size: 11px; color: #38bdf8; margin-left: 4px; font-weight: 600; }
  .env-desc { font-size: 11px; color: #94a3b8; margin-top: 2px; text-align: center; }

  /* Resolved URL Preview */
  .resolved-url-preview {
    background: rgba(30, 58, 138, 0.2);
    border: 1px dashed rgba(96, 165, 250, 0.4);
    border-radius: 6px;
    padding: 8px 12px;
  }
  .preview-label { font-size: 11px; color: #93c5fd; font-weight: 600; margin-bottom: 3px; }
  .preview-url-text { font-size: 12px; color: #38bdf8; font-family: monospace; word-break: break-all; }

  .srs-refs-box {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
    font-size: 11px;
    color: #94a3b8;
    margin-top: 4px;
  }
  .srs-tag {
    background: rgba(255, 255, 255, 0.08);
    color: #e2e8f0;
    padding: 1px 6px;
    border-radius: 4px;
    font-family: monospace;
    font-size: 11px;
  }

  /* Test Cases List */
  .test-cases-scroll-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
    max-height: 220px;
    overflow-y: auto;
    padding-right: 4px;
  }

  .empty-tc-text {
    padding: 18px 14px;
    text-align: center;
    font-size: 12.5px;
    color: var(--text-muted);
    background: rgba(255, 255, 255, 0.02);
    border: 1px dashed rgba(255, 255, 255, 0.12);
    border-radius: 8px;
  }

  .test-case-item-card {
    background: rgba(3, 7, 18, 0.6);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 6px;
    padding: 8px 12px;
    display: flex;
    gap: 10px;
    align-items: flex-start;
    cursor: pointer;
    transition: all 0.15s;
  }
  .test-case-item-card:hover { border-color: rgba(255, 255, 255, 0.2); }
  .test-case-item-card.checked {
    background: rgba(139, 92, 246, 0.1);
    border-color: rgba(139, 92, 246, 0.4);
  }

  .tc-checkbox { margin-top: 3px; cursor: pointer; flex-shrink: 0; }
  .tc-info { flex: 1; min-width: 0; }
  .tc-header-row { display: flex; align-items: center; gap: 6px 10px; flex-wrap: wrap; margin-bottom: 3px; }
  .tc-id-badge { background: #1e293b; color: #cbd5e1; font-size: 11px; font-weight: 700; padding: 1px 6px; border-radius: 3px; font-family: monospace; }
  .tc-type-badge { font-size: 11px; font-weight: 600; padding: 1px 6px; border-radius: 3px; }
  .tc-type-badge.pos { background: rgba(16, 185, 129, 0.2); color: #6ee7b7; }
  .tc-type-badge.neg { background: rgba(245, 158, 11, 0.2); color: #fcd34d; }
  .tc-title { font-size: 12px; color: #f1f5f9; font-weight: 600; overflow-wrap: break-word; }
  .tc-expected { font-size: 11px; color: #94a3b8; margin-top: 2px; overflow-wrap: break-word; }

  /* Custom Test Case Add & Badges */
  .btn-add-custom-tc {
    background: rgba(16, 185, 129, 0.15);
    border: 1px solid rgba(16, 185, 129, 0.4);
    color: #6ee7b7;
    font-size: 11px;
    padding: 3px 8px;
    border-radius: 4px;
    cursor: pointer;
    font-weight: 600;
    transition: all 0.15s;
  }
  .btn-add-custom-tc:hover {
    background: rgba(16, 185, 129, 0.3);
    color: white;
  }

  .tc-source-explainer {
    background: rgba(59, 130, 246, 0.08);
    border: 1px solid rgba(59, 130, 246, 0.2);
    border-radius: 6px;
    padding: 7px 10px;
    font-size: 11px;
    color: #93c5fd;
    line-height: 1.45;
    display: flex;
    gap: 6px;
    align-items: flex-start;
    margin-bottom: 8px;
  }

  .custom-tc-form-box {
    background: rgba(15, 23, 42, 0.95);
    border: 1px solid rgba(139, 92, 246, 0.4);
    border-radius: 8px;
    padding: 10px 12px;
    margin-bottom: 10px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
  }
  .custom-form-title {
    font-size: 12px;
    font-weight: 700;
    color: #c4b5fd;
    margin-bottom: 8px;
  }
  .custom-form-fields {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .form-subgroup {
    display: flex;
    flex-direction: column;
    gap: 3px;
  }
  .form-subgroup label,
  .subgroup-label {
    font-size: 11px;
    color: #cbd5e1;
    font-weight: 600;
  }
  .form-input-sm {
    background: #0b0f19;
    border: 1px solid rgba(255, 255, 255, 0.15);
    border-radius: 6px;
    padding: 6px 9px;
    font-size: 12px;
    color: white;
  }
  .form-input-sm:focus {
    border-color: #8b5cf6;
  }
  .form-input-sm:focus-visible {
    outline: 2px solid var(--primary);
    outline-offset: 2px;
  }
  .type-toggle-group {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
  }
  .type-pill {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.15);
    border-radius: 4px;
    padding: 4px 8px;
    font-size: 11px;
    color: #94a3b8;
    cursor: pointer;
  }
  .type-pill.active {
    background: rgba(139, 92, 246, 0.25);
    border-color: #a78bfa;
    color: #f1f5f9;
    font-weight: 600;
  }
  .custom-form-buttons {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    margin-top: 4px;
  }
  .btn-save-custom-tc {
    background: #10b981;
    border: none;
    border-radius: 4px;
    color: white;
    font-size: 11px;
    font-weight: 600;
    padding: 5px 12px;
    cursor: pointer;
  }
  .btn-save-custom-tc:disabled { opacity: 0.5; cursor: not-allowed; }
  .btn-cancel-custom-tc {
    background: transparent;
    border: 1px solid rgba(255, 255, 255, 0.15);
    color: #94a3b8;
    border-radius: 4px;
    font-size: 11px;
    padding: 5px 10px;
    cursor: pointer;
  }

  .tc-source-badge {
    font-size: 11px;
    padding: 1px 6px;
    border-radius: 3px;
    font-weight: 500;
  }
  .tc-source-badge.srs {
    background: rgba(99, 102, 241, 0.2);
    color: #c7d2fe;
    border: 1px solid rgba(99, 102, 241, 0.3);
  }
  .tc-source-badge.custom {
    background: rgba(16, 185, 129, 0.2);
    color: #a7f3d0;
    border: 1px solid rgba(16, 185, 129, 0.3);
  }

  .btn-tc-delete {
    background: transparent;
    border: none;
    font-size: 13px;
    cursor: pointer;
    opacity: 0.65;
    padding: 2px 5px;
    border-radius: 4px;
    transition: all 0.15s;
    align-self: flex-start;
    flex-shrink: 0;
  }
  .btn-tc-delete:hover {
    opacity: 1;
    background: rgba(239, 68, 68, 0.25);
  }

  /* Steps Preview */
  .steps-preview-section {
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    padding-top: 10px;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .steps-header { font-size: 11.5px; font-weight: 700; color: #c084fc; }
  .steps-list { display: flex; flex-direction: column; gap: 4px; max-height: 120px; overflow-y: auto; }
  .step-row { display: flex; align-items: center; gap: 8px; font-size: 11.5px; color: #cbd5e1; }
  .step-num {
    width: 20px;
    height: 20px;
    background: rgba(139, 92, 246, 0.25);
    color: #d8b4fe;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 11px;
    font-weight: 700;
    flex-shrink: 0;
  }
  .step-action { flex: 1; min-width: 0; overflow-wrap: break-word; }
  .step-target { font-size: 11px; background: rgba(255, 255, 255, 0.06); padding: 1px 6px; border-radius: 3px; color: #94a3b8; }

  /* Execution Result View */
  .execution-result-view {
    display: flex;
    flex-direction: column;
    gap: 16px;
  }

  .result-banner {
    padding: 14px 18px;
    border-radius: 8px;
    display: flex;
    align-items: center;
    gap: 14px;
  }
  .result-banner.passed {
    background: rgba(16, 185, 129, 0.15);
    border: 1px solid rgba(16, 185, 129, 0.4);
    color: #6ee7b7;
  }
  .result-banner.failed {
    background: rgba(239, 68, 68, 0.15);
    border: 1px solid rgba(239, 68, 68, 0.4);
    color: #fca5a5;
  }
  .result-badge-icon { font-size: 28px; flex-shrink: 0; }
  .result-summary-text { min-width: 0; flex: 1; }
  .result-verdict-title { font-size: 15px; font-weight: 700; color: #f8fafc; }
  .result-summary-desc { font-size: 12.5px; margin-top: 2px; }

  .result-details-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 16px;
  }

  .eval-details-box { display: flex; flex-direction: column; gap: 12px; min-width: 0; }
  .eval-section h4 { margin: 0 0 6px 0; font-size: 12.5px; color: #f1f5f9; }
  .criteria-list { margin: 0; padding-left: 20px; font-size: 12px; color: #cbd5e1; }
  .criteria-item { margin-bottom: 4px; }
  .criteria-item.pass { color: #a7f3d0; }

  .defects-stack { display: flex; flex-direction: column; gap: 6px; }
  .defect-card {
    background: rgba(239, 68, 68, 0.1);
    border: 1px solid rgba(239, 68, 68, 0.25);
    padding: 8px 12px;
    border-radius: 6px;
    font-size: 12px;
  }
  .defect-header {
    display: flex;
    align-items: baseline;
    flex-wrap: wrap;
    gap: 6px;
  }
  .defect-severity {
    color: #f87171;
    font-weight: 700;
    font-size: 11.5px;
    padding: 1px 6px;
    border-radius: 4px;
    background: rgba(239, 68, 68, 0.18);
  }
  .defect-severity.critical {
    color: #fecaca;
    background: rgba(220, 38, 38, 0.35);
    border: 1px solid rgba(248, 113, 113, 0.45);
  }
  .defect-severity.high {
    color: #fca5a5;
    background: rgba(239, 68, 68, 0.22);
    border: 1px solid rgba(239, 68, 68, 0.4);
  }
  .defect-severity.medium {
    color: #fcd34d;
    background: rgba(245, 158, 11, 0.2);
    border: 1px solid rgba(245, 158, 11, 0.38);
  }
  .defect-severity.low {
    color: #93c5fd;
    background: rgba(59, 130, 246, 0.2);
    border: 1px solid rgba(59, 130, 246, 0.38);
  }
  .defect-item { color: #fca5a5; font-weight: 600; }
  .defect-impact { font-size: 11.5px; color: #fecaca; margin-top: 4px; }

  .recommendation-card {
    background: rgba(245, 158, 11, 0.1);
    border: 1px solid rgba(245, 158, 11, 0.3);
    padding: 10px 14px;
    border-radius: 6px;
    font-size: 12px;
    color: #fde68a;
  }
  .recommendation-card p { margin: 4px 0 0 0; }

  .logs-accordion { border-top: 1px solid rgba(255, 255, 255, 0.08); padding-top: 8px; }
  .btn-logs-toggle {
    width: 100%;
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.08);
    color: #94a3b8;
    padding: 6px 12px;
    border-radius: 5px;
    display: flex;
    justify-content: space-between;
    font-size: 11.5px;
    cursor: pointer;
  }
  .logs-pre {
    background: #030712;
    border: 1px solid #1f2937;
    color: #a5f3fc;
    padding: 10px;
    border-radius: 6px;
    font-size: 11px;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    max-height: 140px;
    overflow-y: auto;
    margin-top: 6px;
  }

  /* Evidence Box */
  .evidence-box {
    background: rgba(15, 23, 42, 0.6);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px;
    padding: 14px;
    display: flex;
    flex-direction: column;
    gap: 8px;
    min-width: 0;
  }
  .evidence-box h4 { margin: 0; font-size: 12.5px; color: #93c5fd; }
  .screenshot-frame {
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 6px;
    overflow: hidden;
    background: #030712;
    text-align: center;
  }
  .proof-img {
    max-width: 100%;
    max-height: 320px;
    object-fit: contain;
    display: block;
    margin: 0 auto;
    cursor: zoom-in;
    transition: transform 0.2s;
  }
  .proof-img:hover { transform: scale(1.02); }
  .screenshot-caption { font-size: 11px; color: #94a3b8; padding: 6px; background: #0f172a; }
  .empty-shot {
    padding: 32px 16px;
    text-align: center;
    font-size: 12.5px;
    color: var(--text-muted);
    background: rgba(3, 7, 18, 0.55);
    border: 1px dashed rgba(255, 255, 255, 0.12);
    border-radius: 8px;
  }

  /* Footer */
  .test-modal-footer {
    background: #090d16;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    padding: 14px 22px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }

  .footer-left-info { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .tc-count-pill { background: rgba(139, 92, 246, 0.2); color: #c4b5fd; font-size: 11.5px; font-weight: 600; padding: 3px 8px; border-radius: 4px; }
  .target-env-pill { background: rgba(59, 130, 246, 0.2); color: #93c5fd; font-size: 11.5px; font-weight: 600; padding: 3px 8px; border-radius: 4px; }
  .test-done-pill { color: #6ee7b7; font-size: 12px; font-weight: 600; }

  .footer-actions { display: flex; gap: 10px; flex-wrap: wrap; }
  .btn-cancel {
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(255, 255, 255, 0.15);
    color: #cbd5e1;
    padding: 8px 16px;
    min-height: 38px;
    border-radius: var(--radius-sm);
    font-size: 12.5px;
    font-weight: 600;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }
  .btn-cancel:hover:not(:disabled) { background: rgba(255, 255, 255, 0.15); color: white; }

  .btn-start-run {
    background: linear-gradient(135deg, #7c3aed, #4f46e5);
    border: none;
    color: white;
    padding: 8px 20px;
    min-height: 38px;
    border-radius: var(--radius-sm);
    font-size: 13px;
    font-weight: 700;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    box-shadow: 0 4px 14px rgba(124, 58, 237, 0.4);
    transition: all 0.15s;
  }
  .btn-start-run:hover:not(:disabled) {
    background: linear-gradient(135deg, #6d28d9, #4338ca);
    box-shadow: 0 6px 20px rgba(124, 58, 237, 0.6);
  }
  .btn-start-run:disabled { opacity: 0.5; cursor: not-allowed; }

  .btn-finish {
    background: #10b981;
    border: none;
    color: white;
    padding: 8px 20px;
    min-height: 38px;
    border-radius: var(--radius-sm);
    font-size: 13px;
    font-weight: 700;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }
  .btn-finish:hover { background: #059669; }

  .spinner-small {
    width: 14px;
    height: 14px;
    border: 2px solid rgba(255, 255, 255, 0.3);
    border-top-color: white;
    border-radius: 50%;
    animation: spin 0.8s linear infinite;
    display: inline-block;
    flex-shrink: 0;
  }

  /* Smart Dual-Mode Selector & Automation Result Banners */
  .exec-mode-panel {
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin-bottom: 14px;
  }
  .exec-mode-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
  }
  .exec-mode-card {
    text-align: left;
    padding: 12px 14px;
    border-radius: var(--radius-md, 12px);
    background: var(--surface-card, #0d1429);
    border: 1px solid var(--glass-border, rgba(148, 180, 255, 0.14));
    color: var(--text-main, #f8fafc);
    cursor: pointer;
    font-family: inherit;
    transition: border-color 0.16s ease, background-color 0.16s ease;
  }
  .exec-mode-card:hover {
    background: var(--surface-card-hover, #131c38);
    border-color: rgba(129, 140, 248, 0.45);
  }
  .exec-mode-card.active {
    background: rgba(99, 102, 241, 0.14);
    border-color: rgba(129, 140, 248, 0.7);
  }
  .mode-card-head {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 6px;
  }
  .mode-card-head strong {
    font-size: 13.5px;
    color: var(--text-main, #f8fafc);
  }
  .mode-ico {
    width: 28px;
    height: 28px;
    border-radius: var(--radius-sm, 8px);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }
  .mode-ico.indigo {
    background: rgba(99, 102, 241, 0.18);
    color: var(--primary-soft-text-hover, #c7d2fe);
  }
  .mode-ico.cyan {
    background: rgba(6, 182, 212, 0.16);
    color: #67e8f9;
  }
  .mode-rec-pill {
    margin-left: auto;
    padding: 2px 8px;
    border-radius: 999px;
    background: rgba(16, 185, 129, 0.16);
    border: 1px solid rgba(16, 185, 129, 0.38);
    color: var(--success-soft-text, #6ee7b7);
    font-size: 11px;
    font-weight: 600;
  }
  .exec-mode-card p {
    margin: 0;
    font-size: 12.2px;
    line-height: 1.5;
    color: var(--text-muted, #94a3b8);
  }
  .mode-reason-line {
    font-size: 12px;
    color: var(--text-muted, #94a3b8);
    padding: 6px 10px;
    border-radius: var(--radius-sm, 8px);
    background: rgba(99, 102, 241, 0.08);
    border: 1px solid rgba(129, 140, 248, 0.22);
  }
  .inspection-scope-box {
    display: flex;
    flex-direction: column;
    gap: 10px;
    padding: 4px 2px;
  }
  .inspection-lead {
    margin: 0;
    font-size: 13px;
    line-height: 1.6;
    color: #cbd5e1;
  }
  .inspection-checklist {
    margin: 0;
    padding-left: 18px;
    display: flex;
    flex-direction: column;
    gap: 6px;
    font-size: 12.8px;
    line-height: 1.55;
    color: var(--text-muted, #94a3b8);
  }
  .tc-auto-pill {
    display: inline-flex;
    align-items: center;
    padding: 2px 8px;
    border-radius: 999px;
    background: rgba(16, 185, 129, 0.15);
    border: 1px solid rgba(16, 185, 129, 0.36);
    color: var(--success-soft-text, #6ee7b7);
    font-size: 11px;
    font-weight: 600;
    white-space: nowrap;
  }
  .result-mode-tag {
    display: inline-flex;
    align-items: center;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 600;
    margin-right: 8px;
  }
  .result-mode-tag.pw {
    background: rgba(99, 102, 241, 0.2);
    border: 1px solid rgba(129, 140, 248, 0.4);
    color: var(--primary-soft-text-hover, #c7d2fe);
  }
  .result-mode-tag.inspect {
    background: rgba(6, 182, 212, 0.18);
    border: 1px solid rgba(34, 211, 238, 0.4);
    color: #a5f3fc;
  }
  .saved-script-banner {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
    padding: 12px 14px;
    margin-bottom: 14px;
    border-radius: var(--radius-md, 12px);
    background: rgba(16, 185, 129, 0.08);
    border: 1px solid rgba(16, 185, 129, 0.32);
  }
  .saved-script-info {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .saved-script-head {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }
  .saved-script-file {
    font-family: 'JetBrains Mono', ui-monospace, Consolas, monospace;
    font-size: 12px;
    color: var(--text-main, #f8fafc);
  }
  .saved-script-tcs {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
    font-size: 12px;
    color: var(--text-muted, #94a3b8);
  }
  .btn-goto-auto {
    min-height: 34px;
    padding: 6px 14px;
    border-radius: var(--radius-sm, 8px);
    background: var(--gradient-main, linear-gradient(135deg, #6366f1, #a855f7));
    border: 1px solid rgba(129, 140, 248, 0.45);
    color: #ffffff;
    font-size: 12.5px;
    font-weight: 600;
    cursor: pointer;
    font-family: inherit;
    white-space: nowrap;
  }
  .findings-panel {
    margin-bottom: 14px;
    padding: 12px 14px;
    border-radius: var(--radius-md, 12px);
    background: var(--surface-card, #0d1429);
    border: 1px solid var(--glass-border, rgba(148, 180, 255, 0.14));
  }
  .findings-panel h4 {
    margin: 0 0 8px;
    font-size: 13px;
    color: var(--text-main, #f8fafc);
  }
  .findings-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .finding-item {
    display: flex;
    align-items: flex-start;
    gap: 8px;
    padding: 8px 10px;
    border-radius: var(--radius-sm, 8px);
    background: var(--bg, #050814);
    border: 1px solid var(--glass-border, rgba(148, 180, 255, 0.12));
    font-size: 12.5px;
  }
  .finding-item strong {
    display: block;
    color: var(--text-main, #f8fafc);
  }
  .finding-item p {
    margin: 2px 0 0;
    color: var(--text-muted, #94a3b8);
    line-height: 1.5;
  }
  .finding-sev {
    padding: 1px 6px;
    border-radius: var(--radius-sm, 8px);
    font-size: 10.5px;
    font-weight: 700;
    font-family: var(--font-en, 'Outfit', sans-serif);
    flex-shrink: 0;
  }
  .finding-item.sev-critical .finding-sev {
    background: rgba(244, 63, 94, 0.16);
    color: var(--danger-soft-text, #fda4af);
  }
  .finding-item.sev-warning .finding-sev {
    background: rgba(245, 158, 11, 0.16);
    color: var(--warning-soft-text, #fcd34d);
  }
  .finding-item.sev-info .finding-sev {
    background: rgba(6, 182, 212, 0.16);
    color: #a5f3fc;
  }

  @media (max-width: 860px) {
    .exec-mode-grid,
    .config-grid-layout,
    .result-details-grid {
      grid-template-columns: 1fr;
    }

    .test-modal-footer {
      flex-wrap: wrap;
      gap: 10px;
    }
  }

  @media (max-width: 560px) {
    .test-modal-backdrop {
      padding: 10px;
    }

    .test-modal-header,
    .test-modal-footer {
      padding: 12px 14px;
    }

    .test-modal-body {
      padding: 14px;
    }

    .env-button-group {
      grid-template-columns: repeat(auto-fit, minmax(110px, 1fr));
    }

    .footer-actions {
      width: 100%;
    }

    .btn-cancel,
    .btn-start-run,
    .btn-finish {
      flex: 1 1 auto;
    }
  }
</style>
