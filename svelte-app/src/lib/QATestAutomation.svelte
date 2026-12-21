<script>
  import { onMount, onDestroy, createEventDispatcher, tick } from 'svelte';
  import { slide } from 'svelte/transition';
  import { toast, customConfirm } from './toastStore.js';
  import { downloadWithAuth } from './authDownload.js';
  import { authAllowedMenus, authRole, isMenuAllowedForUser } from './authStore.js';
  import { selectedProjectStore, qaRefinementFeedback } from './qaHistoryStore.js';
  import ProjectSelection from './ProjectSelection.svelte';
  import QAAgentBadge from './QAAgentBadge.svelte';
  import LiveRunModal from './LiveRunModal.svelte';
  import RunHistoryModal from './RunHistoryModal.svelte';
  import McpConnectModal from './McpConnectModal.svelte';
  import LoadingModal, { createLoadingTracker } from './LoadingModal.svelte';
  import TestDataPrepPanel from './TestDataPrepPanel.svelte';
  import QAIcon from './QAIcon.svelte';
  import McpLogo from './McpLogo.svelte';
  import { QA_AGENT_BY_VIEW } from './qaAgentsCatalog.js';

  const qaAgent = QA_AGENT_BY_VIEW.qa_automate;

  const dispatch = createEventDispatcher();

  let projects = [];
  let requirements = [];
  let projectDocuments = [];
  let isLoading = false;
  let isSyncingReqs = false;
  let reqSearchText = '';
  let expandedReqId = null;

  // Cross-Agent Ecosystem & MCP State
  let ecosystemStatus = null;
  let showMcpDrawer = false;
  let mcpBrowserType = 'chromium';
  let mcpTransportMode = 'builtin_playwright_mcp';

  // Phase 1.5: Requirement Automation Strategy & ROI Planner
  let strategyData = null;
  let isAnalyzingStrategy = false;
  let strategyCustomFocus = '';
  let strategyFilter = 'ALL'; // 'ALL' | 'MUST_AUTOMATE' | 'SELECTIVE' | 'MANUAL_ONLY'

  // Phase 2: Dual-Source Input (System Test Cases + Playwright MCP Live Web Play)
  let inputSourceMode = 'hybrid'; // 'testcase' | 'web_play' | 'hybrid'
  let projectTestCases = [];
  let isLoadingTestCases = false;
  let tcSearchText = '';
  let tcTypeFilter = 'ALL';
  // Test Data readiness (Phase 3) and "run only ready cases" (Phase 5)
  let readiness = null;
  let readinessFilter = 'ALL';
  let showDataPrep = false;
  let onlyReady = true;
  let readinessBusyId = '';
  const READY_META = {
    ready: { label: 'พร้อมรัน' },
    needs_data: { label: 'ต้องหาข้อมูลจริง' },
    needs_file: { label: 'ต้องเตรียมไฟล์' },
    needs_account: { label: 'ต้องมีบัญชี/สิทธิ์อื่น' }
  };
  let showAddTcModal = false;
  let newTcForm = {
    tc_id: 'TC-CUSTOM-01',
    req_code: 'REQ-001',
    module: 'Core Flow',
    title: '',
    type: 'Positive',
    priority: 'P0',
    test_steps_text: '1. เปิดหน้าเว็บเป้าหมาย\n2. กรอกข้อมูลและกดปุ่มยืนยัน\n3. ตรวจสอบผลลัพธ์ทางธุรกิจ',
    test_data: 'Valid Input',
    expected_result: '',
    business_rule: ''
  };

  // Phase 2B: Playwright MCP Live Web Play state
  let exploreUrl = '';
  let exploreUsername = '';
  let explorePassword = '';
  // Test-site login saved per project and site (password encrypted on the server, never sent back)
  let savedAccount = null;          // { site, username, password_set, ... }
  let autoFilledUser = '';
  let accountUrlSeen = null;
  let accountTimer = null;
  let accountSaving = false;
  let playInstructions = '';
  let isExploring = false;
  let exploreResult = null;
  let exploreError = null;

  // Phase 3: Alignment state
  let isAligning = false;
  let alignResult = null;
  let alignError = null;

  // Phase 4: Script Generation state
  let generationMode = 'hybrid'; // 'testcase' | 'web_play' | 'hybrid'
  let isGenerating = false;
  let generateResult = null;
  let generateError = null;
  let selectedTestSuite = null;
  let isSavingCode = false;

  // Phase 5: Execution, Self-Healing & Business/Flow Accuracy Evaluation state
  let activePhase = 1; // 1 | 2 | 3 | 4 | 5 | 'all'
  let phase3Workflow = 'studio'; // 'studio' | 'express'
  let tcToolsOpen = false;
  const PHASE_KEYS = [1, 2, 3, 4, 5, 'all'];

  function handleStepperKeydown(event, currentKey) {
    const idx = PHASE_KEYS.indexOf(currentKey);
    if (idx === -1) return;
    let nextIdx = -1;
    if (event.key === 'ArrowRight') nextIdx = (idx + 1) % PHASE_KEYS.length;
    else if (event.key === 'ArrowLeft') nextIdx = (idx - 1 + PHASE_KEYS.length) % PHASE_KEYS.length;
    else if (event.key === 'Home') nextIdx = 0;
    else if (event.key === 'End') nextIdx = PHASE_KEYS.length - 1;
    if (nextIdx === -1) return;
    event.preventDefault();
    const nextKey = PHASE_KEYS[nextIdx];
    activePhase = nextKey;
    const btn = document.getElementById(`qa-phase-tab-${nextKey}`);
    if (btn) btn.focus();
  }

  function markSuitesClean(suites) {
    (suites || []).forEach((s) => {
      if (s) s._savedCode = s.code;
    });
  }

  function isSuiteItemDirty(s) {
    return Boolean(s && s._savedCode !== undefined && s.code !== s._savedCode);
  }

  $: isSuiteDirty = isSuiteItemDirty(selectedTestSuite);

  function handleCodeEditorKeydown(event) {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 's') {
      event.preventDefault();
      saveEditedSuiteCode();
    }
  }
  let isRunningTest = false;
  $: suiteTotalTc = new Set((generateResult?.suites || []).flatMap(s => s.covered_test_cases || [])).size;
  // Phase 5 "run the selected Test Cases": the cases ticked in Phase 3 that have a test in a script
  $: selectedRun = (() => {
    const picked = new Set((selectedTestCasesList || []).map(tc => tc.tc_id));
    const ids = new Set();
    const files = [];
    for (const s of generateResult?.suites || []) {
      const hit = (s.covered_test_cases || []).filter(id => picked.has(id));
      if (hit.length && s.saved_path) { files.push(s.saved_path); hit.forEach(id => ids.add(id)); }
    }
    return { files, tcIds: [...ids], picked: picked.size };
  })();
  let liveRun = null;
  // a Phase 5 run paused part way: offered as "resume" (the backend keeps it, even across restarts)
  let pausedRun = null;
  async function loadPausedRun(pid) {
    if (!pid) { pausedRun = null; return; }
    try {
      const res = await fetch(`/api/agent/live-run/paused?project_id=${encodeURIComponent(pid)}`);
      pausedRun = res.ok ? ((await res.json()).paused || null) : null;
    } catch { pausedRun = null; }
  }
  $: pausedPid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
  $: loadPausedRun(pausedPid);
  function resumePausedRun() {
    if (!pausedRun) return;
    isRunningTest = true;
    liveRun = { files: pausedRun.files || [], allFiles: false, onlyReady, resumeJobId: pausedRun.job_id,
      title: `รันต่อจากที่พักไว้ (เหลือ ${pausedRun.remaining} test)` };
  }
  let showMcpConnect = false;
  let showRunHistory = false;   // { files, allFiles, title } while the live run modal is open
  let runTestSuccess = null;
  let runTestOutput = null;
  let runTestVerdict = null;   // passed | partial | not_run | failed | error (from the real run)
  let runTestCounts = null;    // {total, passed, failed, skipped, fixme, executed}
  let runTestResults = null;   // one row per test from Playwright's JSON report
  let runTestError = null;

  let isHealing = false;
  let healResult = null;
  let healError = null;

  let isEvaluatingAccuracy = false;
  let accuracyReport = null;

  let flowAnalysisData = null;
  let lastLoadedPid = null;

  // Smart Test Data Studio & Autonomous Flow state
  let isSynthesizingData = false;
  let isRunningAutonomous = false;
  let savingTcId = '';
  let datasetFileInput = null;

  // Saved Automation Scripts & TC Coverage (synced from QA Board Cards & Playwright runs)
  let boardAutoScripts = [];
  let automatedTcMap = {};
  let isLoadingAutoScripts = false;
  let runningAutoScriptId = '';
  let expandedAutoScriptId = '';
  let copiedAutoScriptId = '';
  let showSavedScriptsPanel = true;

  async function loadAutomationScripts(pid) {
    if (!pid) {
      boardAutoScripts = [];
      automatedTcMap = {};
      return;
    }
    isLoadingAutoScripts = true;
    try {
      const res = await fetch(`/api/projects/${encodeURIComponent(pid)}/automation-scripts`);
      if (res.ok) {
        const data = await res.json();
        if (data?.success) {
          boardAutoScripts = Array.isArray(data.scripts) ? data.scripts : [];
          automatedTcMap = data.automated_tc_map || {};
        }
      }
    } catch (e) {
      console.warn('Automation scripts load skipped', e);
    } finally {
      isLoadingAutoScripts = false;
    }
  }

  async function rerunSavedAutoScript(script) {
    const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
    if (!pid || !script?.script_id || runningAutoScriptId) return;
    runningAutoScriptId = script.script_id;
    try {
      const res = await fetch(
        `/api/projects/${encodeURIComponent(pid)}/automation-scripts/${encodeURIComponent(script.script_id)}/run`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({})
        }
      );
      const data = await res.json();
      if (res.ok && data.success) {
        if (data.script) {
          boardAutoScripts = boardAutoScripts.map((s) => (s.script_id === data.script.script_id ? data.script : s));
        }
        if (data.automated_tc_map) {
          automatedTcMap = { ...automatedTcMap, ...data.automated_tc_map };
        }
        const st = data.script?.last_run_status || (data.playwright_run?.passed ? 'PASS' : 'FAIL');
        toast(`รันสคริปต์ ${script.filename} เสร็จสิ้น (${st})`, st === 'PASS' ? 'success' : 'warning');
      } else {
        toast(data.error || 'ไม่สามารถรันสคริปต์ได้', 'error');
      }
    } catch (err) {
      toast('เกิดข้อผิดพลาดในการเชื่อมต่อเพื่อรันสคริปต์', 'error');
    } finally {
      runningAutoScriptId = '';
    }
  }

  function loadAutoScriptIntoEditor(script) {
    if (!script) return;
    const suite = {
      filename: script.filename,
      saved_path: script.rel_path || script.filename,
      code: script.script_code || '',
      _savedCode: script.script_code || '',
      covered_test_cases: script.tc_ids || [],
      source_card_title: script.card_title || ''
    };
    const existing = Array.isArray(generateResult?.suites) ? generateResult.suites : [];
    const filtered = existing.filter((s) => s.filename !== suite.filename);
    generateResult = {
      ...(generateResult || {}),
      suites: [suite, ...filtered]
    };
    selectedTestSuite = suite;
    activePhase = 4;
    toast(`โหลดสคริปต์ ${script.filename} เข้าสู่ Phase 4 Editor แล้ว`, 'success');
  }

  async function copyAutoScriptCode(script) {
    if (!script?.script_code) return;
    try {
      await navigator.clipboard.writeText(script.script_code);
      copiedAutoScriptId = script.script_id;
      toast(`คัดลอกโค้ด ${script.filename} แล้ว`, 'success');
      setTimeout(() => {
        if (copiedAutoScriptId === script.script_id) copiedAutoScriptId = '';
      }, 1500);
    } catch {}
  }

  // loading modal shown while the menu reads its data (see LoadingModal.svelte)
  const menuLoader = createLoadingTracker();

  async function loadProjects() {
    try {
      const res = await fetch('/api/projects');
      if (res.ok) {
        const data = await res.json();
        projects = data.projects || [];
      }
    } catch (e) {
      console.error('Failed to load projects', e);
    }
  }

  onMount(() => {
    // with a project already chosen its own load shows the modal; the list loads alongside
    if ($selectedProjectStore) loadProjects();
    else menuLoader.run([['รายชื่อโปรเจกต์', loadProjects]]);
  });

  onDestroy(() => stopPipelinePolling());

  function selectProject(p) {
    selectedProjectStore.set(p);
  }

  $: if ($selectedProjectStore) {
    const pid = $selectedProjectStore.id || $selectedProjectStore.project_id;
    if (pid && pid !== lastLoadedPid) {
      lastLoadedPid = pid;
      // Reset transient workflow state so previous project results never bleed across projects
      exploreResult = null;
      exploreError = null;
      alignResult = null;
      alignError = null;
      generateResult = null;
      generateError = null;
      selectedTestSuite = null;
      runTestSuccess = null;
      runTestOutput = null;
      runTestVerdict = null;
      runTestCounts = null;
      runTestResults = null;
      runTestError = null;
      healResult = null;
      healError = null;
      accuracyReport = null;
      expandedReqId = null;
      selectedDocFilter = 'ALL';
      exploreUrl = '';
      projectSites = [];
      projectDefaultUrl = '';
      menuLoader.run([
        ['เว็บไซต์ของโปรเจกต์', () => loadProjectSites(pid)],
        ['Requirement', () => loadRequirements(pid)],
        ['เอกสารโปรเจกต์', () => loadProjectDocuments(pid)],
        ['Flow ของระบบ', () => loadFlowAnalysis(pid)],
        ['สถานะเครื่องมือ', () => loadEcosystemStatus(pid)],
        ['กลยุทธ์ (Phase 1)', () => loadSavedStrategy(pid)],
        ['Coverage (Phase 2)', () => loadSavedAlignment(pid)],
        ['Test Case', () => loadProjectTestCases(pid, false)],
        ['งานที่รันค้างอยู่', () => resumePipelineJob(pid)],
        ['บัญชีทดสอบ', () => loadTestAccountStatus()],
        ['สคริปต์ (Phase 4)', () => loadCurrentSuites(pid)],
        ['สคริปต์จาก Board & Coverage', () => loadAutomationScripts(pid)],
      ]);
    }
  }

  function handleActivateKeydown(event, callback) {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      callback();
    }
  }

  async function loadProjectWorkspace(pid) {
    await Promise.all([
      loadRequirements(pid),
      loadProjectDocuments(pid),
      loadFlowAnalysis(pid),
      loadEcosystemStatus(pid),
      loadSavedStrategy(pid),
      loadSavedAlignment(pid),
      loadProjectTestCases(pid, false),
      loadAutomationScripts(pid)
    ]);
  }

  async function loadSavedAlignment(projectId) {
    alignResult = null;
    try {
      const res = await fetch(`/api/agent/align?project_id=${projectId}`);
      if (res.ok) {
        const data = await res.json();
        if (data.success && data.alignment_report) alignResult = data.alignment_report;
      }
    } catch (e) {
      console.warn('Saved alignment load skipped', e);
    }
  }

  // Phase 2 result, split by where each item comes from so the page can say so plainly:
  // coverage = exact counting of Req No. in the Test Cases (no AI); analysis = AI review.
  let gapFilter = 'uncovered';
  const isNfrCode = (code) => /^NFR/i.test(String(code || ''));
  $: covPerReq = alignResult?.coverage?.per_requirement || [];
  $: covPerDoc = alignResult?.coverage?.per_doc || [];
  $: covTotals = alignResult?.coverage?.totals || null;
  // Documents with no Test Case at all are summarised on one line instead of listing every requirement
  $: docsWithoutTc = new Set(covPerDoc.filter(d => d.requirements > 0 && d.covered === 0).map(d => d.source_doc));
  $: uncoveredReqs = covPerReq.filter(r => r.test_cases === 0 && !docsWithoutTc.has(r.source_doc));
  $: positiveOnlyReqs = covPerReq.filter(r => r.test_cases > 0 && r.negative === 0 && !isNfrCode(r.req_code));
  $: orphanGaps = (alignResult?.discrepancies || []).filter(g => g.category === 'coverage' && !g.source_doc);
  $: aiGaps = (alignResult?.discrepancies || []).filter(g => g.category !== 'coverage');
  $: alignFlows = alignResult?.flows?.length
    ? alignResult.flows
    : (alignResult?.matched_elements || []).map(m => ({ name: m, req_codes: [], description: '' }));
  $: gapTabs = [
    ['uncovered', 'ยังไม่มี Test Case', uncoveredReqs.length],
    ['positive', 'มีแต่เคส Positive', positiveOnlyReqs.length],
    ['ai', 'AI แนะนำให้เพิ่ม', aiGaps.length],
    ...(orphanGaps.length ? [['orphan', 'อ้างรหัสที่ไม่มีใน SRS', orphanGaps.length]] : [])
  ];
  const shortDocName = (name) => String(name || '').replace(/_Internal_Signed|\.pdf$/gi, '');

  // Pick AI suggestions to send to QA Document Creation as extra conditions for a new Test Case version.
  // "srs_unclear" items need an answer from the BA first, so they cannot be sent.
  let aiDocFilter = '';
  let selectedAiGapKeys = new Set();
  let includePositiveOnly = true;
  let lastAlignResultRef = null;
  $: if (alignResult !== lastAlignResultRef) {
    lastAlignResultRef = alignResult;
    selectedAiGapKeys = new Set();
    aiDocFilter = '';
  }
  $: aiGapsIndexed = aiGaps.map((g, i) => ({ ...g, _key: `${g.source_doc}|${g.req_code}|${i}`, _sendable: g.kind !== 'srs_unclear' }));
  $: aiGapDocs = [...new Set(aiGaps.map(g => g.source_doc).filter(Boolean))];
  $: visibleAiGaps = aiGapsIndexed.filter(g => !aiDocFilter || g.source_doc === aiDocFilter);
  $: selectedAiGaps = aiGapsIndexed.filter(g => selectedAiGapKeys.has(g._key));
  $: selectedGapDocs = [...new Set(selectedAiGaps.map(g => g.source_doc))];
  $: sendDoc = selectedGapDocs.length === 1 ? selectedGapDocs[0] : '';
  $: sendPositiveOnly = sendDoc ? positiveOnlyReqs.filter(r => r.source_doc === sendDoc) : [];
  $: sendDocName = sendDoc ? nextTestCaseDocName(sendDoc, covPerDoc) : '';

  function toggleAiGap(key) {
    const next = new Set(selectedAiGapKeys);
    if (next.has(key)) next.delete(key); else next.add(key);
    selectedAiGapKeys = next;
  }

  function setVisibleAiGaps(on) {
    const next = new Set(selectedAiGapKeys);
    visibleAiGaps.filter(g => g._sendable).forEach(g => (on ? next.add(g._key) : next.delete(g._key)));
    selectedAiGapKeys = next;
  }

  // "[KB] Test Case SEA e-Manifest V.3.md" -> "Test Case SEA e-Manifest V.4"
  function nextTestCaseDocName(srsDoc, perDoc) {
    const d = (perDoc || []).find(x => x.source_doc === srsDoc);
    const names = (d?.tc_sources || []).map(n => String(n).replace(/^\[KB\]\s*/, '').replace(/\.(md|pdf|xlsx|docx)$/i, '').trim());
    let best = null;
    for (const n of names) {
      const m = n.match(/^(.*?\bV\.?\s*)(\d+)$/i);
      const v = m ? Number(m[2]) : 1;
      if (!best || v > best.v) best = { n, v, m };
    }
    if (!best) return `Test Case ${shortDocName(srsDoc)} V.1`;
    return best.m ? `${best.m[1]}${best.v + 1}` : `${best.n} V.2`;
  }

  function sendGapsToDocCreation() {
    if (!sendDoc) {
      toast('เลือกข้อแนะนำจากเอกสาร SRS เดียวกัน (Test Case สร้างทีละเอกสาร)', 'warning');
      return;
    }
    if (!canOpenQaDocCreation) {
      toast('บัญชีของคุณไม่มีสิทธิ์เข้าถึงเมนู QA Document Creation', 'warning');
      return;
    }
    const required = {};
    const add = (code, cond) => {
      if (!code || code === '-' || !cond) return;
      if (!required[code]) required[code] = [];
      required[code].push(cond);
    };
    const findings = [];
    selectedAiGaps.forEach(g => {
      const cond = g.missing_condition || g.issue;
      add(g.req_code, cond);
      findings.push({ severity: g.severity || 'Medium', source: 'AI แนะนำ', req_code: g.req_code, issue: cond });
    });
    if (includePositiveOnly) {
      sendPositiveOnly.forEach(r => {
        const cond = `เพิ่มเคส Negative ของ "${r.title}": กรอกข้อมูลผิดรูปแบบ / ไม่ครบ / ค่าเกินขอบเขต และตรวจข้อความแจ้งเตือน Error ตามที่ SRS ระบุ`;
        add(r.req_code, cond);
        findings.push({ severity: 'Medium', source: 'มีแต่เคส Positive', req_code: r.req_code, issue: cond });
      });
    }
    const payload = {
      mode: 'phase2_gaps',
      project_id: $selectedProjectStore?.id || $selectedProjectStore?.project_id,
      project_name: $selectedProjectStore?.name || $selectedProjectStore?.project_name || 'Project',
      doc_type: 'Test Case',
      doc_name: sendDocName,
      srs_filename: sendDoc,
      required_conditions: required,
      findings
    };
    qaRefinementFeedback.set(payload);
    dispatch('navigate', { view: 'qa_doc_creation', feedback: payload });
    toast(`ส่ง ${findings.length} เงื่อนไขไปยัง QA Document Creation แล้ว`, 'success');
  }

  async function loadEcosystemStatus(projectId) {
    try {
      const res = await fetch(`/api/agent/ecosystem-status?project_id=${projectId}`);
      if (res.ok) {
        const data = await res.json();
        if (data.success) ecosystemStatus = data.ecosystem;
      }
    } catch (e) {
      console.warn('Ecosystem status error', e);
    }
  }

  async function loadSavedStrategy(projectId) {
    try {
      const res = await fetch(`/api/agent/automation-strategy?project_id=${projectId}`);
      if (res.ok) {
        const data = await res.json();
        if (data.success && data.strategy) {
          strategyData = data.strategy;
        } else {
          strategyData = null;
        }
      }
    } catch (e) {
      console.warn('Saved strategy load skipped', e);
    }
  }

  async function runAutomationStrategyAnalysis() {
    const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
    if (!pid) return;
    isAnalyzingStrategy = true;
    try {
      toast('กำลังวิเคราะห์ Requirement ทั้งโครงการเพื่อวางแผน Automate Test และประเมินข้อดี-ข้อเสีย...', 'info');
      const res = await fetch('/api/agent/automation-strategy', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_id: pid,
          custom_focus: strategyCustomFocus
        })
      });
      const data = await res.json();
      if (res.ok && data.success) {
        strategyData = data.strategy;
        toast('วิเคราะห์แผนกลยุทธ์ Automate Test และประเมิน ROI สำเร็จ', 'success');
        loadEcosystemStatus(pid);
      } else {
        toast(`เกิดข้อผิดพลาด: ${data.error || 'ไม่สามารถวิเคราะห์แผนได้'}`, 'error');
      }
    } catch (e) {
      console.error(e);
      toast('ไม่สามารถเชื่อมต่อเซิร์ฟเวอร์เพื่อวิเคราะห์กลยุทธ์ได้', 'error');
    } finally {
      isAnalyzingStrategy = false;
    }
  }

  async function loadProjectTestCases(projectId, forceRefresh = false) {
    isLoadingTestCases = true;
    try {
      const res = await fetch(`/api/agent/project-testcases?project_id=${projectId}&force_refresh=${forceRefresh}`);
      if (res.ok) {
        const data = await res.json();
        if (data.success) {
          projectTestCases = data.test_cases || [];
          loadReadiness(projectId);
          if (forceRefresh) {
            toast(`ดึงและสกัด Test Case จากระบบสำเร็จ ${projectTestCases.length} รายการ`, 'success');
            loadEcosystemStatus(projectId);
          }
        }
      }
    } catch (e) {
      console.warn('Failed to load project test cases', e);
    } finally {
      isLoadingTestCases = false;
    }
  }

  async function loadReadiness(projectId) {
    const pid = projectId || $selectedProjectStore?.id || $selectedProjectStore?.project_id;
    if (!pid) return;
    try {
      const res = await fetch(`/api/agent/test-data/readiness?project_id=${encodeURIComponent(pid)}`);
      if (res.ok) readiness = await res.json();
    } catch (e) {
      console.warn('Failed to load test data readiness', e);
    }
  }

  async function setCaseReadiness(tc, status) {
    const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
    if (!pid) return;
    readinessBusyId = tc.tc_id;
    try {
      const res = await fetch('/api/agent/test-data/readiness', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ project_id: pid, tc_ids: [tc.tc_id], status })
      });
      const data = await res.json();
      if (!res.ok) { toast(data.error || 'บันทึกสถานะไม่สำเร็จ', 'error'); return; }
      await loadReadiness(pid);
      toast(status === 'ready' ? `${tc.tc_id}: ยืนยันว่า Test Data ใช้รันได้แล้ว` : `${tc.tc_id}: เปลี่ยนสถานะแล้ว`, 'success');
    } catch {
      toast('เชื่อมต่อ backend ไม่ได้', 'error');
    } finally {
      readinessBusyId = '';
    }
  }

  async function applyRealData(tc) {
    const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
    readinessBusyId = tc.tc_id;
    try {
      const res = await fetch('/api/agent/test-data/apply', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ project_id: pid, tc_ids: [tc.tc_id] })
      });
      const data = await res.json();
      if (!res.ok || !data.applied?.length) { toast(data.error || 'ใช้ข้อมูลไม่สำเร็จ', 'error'); return; }
      await onDataPrepChanged({ detail: { testCasesChanged: true } });
      const miss = data.applied[0].missing || [];
      if (miss.length) toast(`${tc.tc_id}: ใส่ข้อมูลจริงแล้ว แต่ยังขาด ${miss.join(', ')} — สถานะจึงยังเป็นต้องหาข้อมูลจริง`, 'warning');
      else toast(`${tc.tc_id}: ใช้ข้อมูลจริงแล้ว`, 'success');
    } catch {
      toast('เชื่อมต่อ backend ไม่ได้', 'error');
    } finally {
      readinessBusyId = '';
    }
  }

  // "Find real data and run until it passes": the backend puts real values in, runs each case and
  // tries the next real row when the data was the problem (agent_data_verify.py).
  let verifyJob = null;
  let verifyTimer = null;
  const VERIFY_STATE = {
    pending: ['clock', 'รอคิว'], trying: ['play', 'กำลังลองรัน'], ok: ['checkCircle', 'ข้อมูลใช้ได้'],
    failed: ['xCircle', 'ยังไม่ผ่าน'], no_candidate: ['inbox', 'ไม่มีข้อมูลให้ลอง'], error: ['alert', 'ผิดพลาด']
  };
  async function startVerify() {
    const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
    if (!pid) return;
    try {
      const res = await fetch('/api/agent/test-data/verify', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ project_id: pid })
      });
      const data = await res.json();
      if (!res.ok) { toast(data.error || 'เริ่มตรวจข้อมูลไม่สำเร็จ', 'error'); return; }
      verifyJob = data;
      toast('เริ่มหาข้อมูลจริงและรันยืนยันแล้ว — ระหว่างนี้อย่ากดรันอื่น (บัญชีทดสอบ login ได้ทีละที่)', 'info');
      pollVerify(pid);
    } catch {
      toast('เชื่อมต่อ backend ไม่ได้', 'error');
    }
  }
  function pollVerify(pid) {
    clearTimeout(verifyTimer);
    verifyTimer = setTimeout(async () => {
      try {
        const res = await fetch(`/api/agent/test-data/verify/${verifyJob.job_id}?project_id=${encodeURIComponent(pid)}`);
        if (res.ok) verifyJob = await res.json();
      } catch { /* keep polling */ }
      if (verifyJob?.status === 'running') pollVerify(pid);
      else {
        const ok = (verifyJob?.cases || []).filter(c => c.state === 'ok').length;
        toast(`ตรวจข้อมูลเสร็จ: ใช้ได้ ${ok}/${verifyJob?.cases?.length || 0} ข้อ`, ok ? 'success' : 'warning');
        loadProjectTestCases(pid, false);
      }
    }, 4000);
  }
  onDestroy(() => clearTimeout(verifyTimer));

  async function onDataPrepChanged(e) {
    const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
    if (e?.detail?.testCasesChanged) await loadProjectTestCases(pid, false);
    else await loadReadiness(pid);
  }

  const readyOf = (tc) => readiness?.cases?.[tc.tc_id] || null;

  async function addCustomTestCase() {
    if (!newTcForm.title.trim()) {
      toast('กรุณาระบุชื่อกรณีทดสอบ (Test Case Title)', 'warning');
      return;
    }
    const stepsArr = newTcForm.test_steps_text
      .split('\n')
      .map(s => s.trim())
      .filter(Boolean);
    const created = {
      id: `custom-${Date.now()}`,
      tc_id: newTcForm.tc_id || `TC-${projectTestCases.length + 1}`,
      req_code: newTcForm.req_code || 'REQ-001',
      module: newTcForm.module || 'Custom Module',
      title: newTcForm.title,
      type: newTcForm.type,
      priority: newTcForm.priority,
      source_doc: 'Manual / Custom Input',
      preconditions: 'ผู้ใช้งานพร้อมทดสอบบนหน้าเว็บ',
      test_steps: stepsArr,
      test_data: newTcForm.test_data || 'Valid Input',
      expected_result: newTcForm.expected_result || 'ระบบทำงานถูกต้องตามข้อกำหนด',
      business_rule: newTcForm.business_rule || newTcForm.expected_result || 'ตรงตามเกณฑ์ธุรกิจลูกค้า',
      automatable: true,
      selected: true
    };
    projectTestCases = [created, ...projectTestCases];
    showAddTcModal = false;
    newTcForm.title = '';
    newTcForm.expected_result = '';
    newTcForm.business_rule = '';
    await saveInlineTestCase(created, true);
  }

  async function saveInlineTestCase(tc, isNew = false) {
    const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
    if (!pid || !tc) return;
    const tcKey = tc.id || tc.tc_id;
    savingTcId = tcKey;
    try {
      const res = await fetch(`/api/agent/project-testcases/${encodeURIComponent(tcKey)}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_id: pid,
          tc_id: tc.tc_id,
          req_code: tc.req_code,
          module: tc.module,
          title: tc.title,
          type: tc.type,
          priority: tc.priority,
          source_doc: tc.source_doc,
          preconditions: tc.preconditions,
          test_steps: tc.test_steps,
          test_data: tc.test_data,
          expected_result: tc.expected_result,
          business_rule: tc.business_rule,
          automatable: tc.automatable !== false,
          selected: tc.selected !== false
        })
      });
      const data = await res.json();
      if (res.ok && data.success) {
        if (Array.isArray(data.test_cases) && data.test_cases.length > 0) {
          projectTestCases = data.test_cases;
        }
        toast(isNew ? `บันทึก Test Case ${tc.tc_id} ลงฐานข้อมูลแล้ว` : `บันทึก Test Data ของ ${tc.tc_id} เรียบร้อยแล้ว`, 'success');
        loadReadiness(pid);
      } else {
        toast(data.error || 'ไม่สามารถบันทึก Test Case ได้', 'error');
      }
    } catch (e) {
      console.error(e);
      toast('เกิดข้อผิดพลาดในการบันทึก Test Case', 'error');
    } finally {
      savingTcId = '';
    }
  }

  async function deleteTestCaseItem(tc) {
    const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
    if (!pid || !tc) return;
    const ok = await customConfirm(`ต้องการลบ Test Case ${tc.tc_id} ออกจากรายการหรือไม่?`, {
      title: 'ยืนยันการลบ Test Case',
      detail: 'หากต้องการข้ามเฉพาะการรันรอบนี้ สามารถเอาเครื่องหมายถูกหน้าข้อออกแทนการลบได้',
      confirmText: 'ลบ Test Case',
      variant: 'danger'
    });
    if (!ok) return;
    const tcKey = tc.id || tc.tc_id;
    try {
      const res = await fetch(`/api/agent/project-testcases/${encodeURIComponent(tcKey)}?project_id=${encodeURIComponent(pid)}`, {
        method: 'DELETE'
      });
      const data = await res.json();
      if (res.ok && data.success) {
        projectTestCases = Array.isArray(data.test_cases)
          ? data.test_cases
          : projectTestCases.filter(item => (item.id || item.tc_id) !== tcKey);
        toast(`ลบ Test Case ${tc.tc_id} เรียบร้อยแล้ว`, 'info');
      } else {
        toast(data.error || 'ไม่สามารถลบ Test Case ได้', 'error');
      }
    } catch (e) {
      console.error(e);
      toast('เกิดข้อผิดพลาดในการลบ Test Case', 'error');
    }
  }

  async function synthesizeSmartTestData() {
    const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
    if (!pid) return;
    isSynthesizingData = true;
    try {
      toast('กำลังเติม Test Data ให้ข้อที่ยังว่าง...', 'info');
      const res = await fetch('/api/agent/project-testcases/synthesize-data', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_id: pid,
          web_elements: exploreResult?.interactive_elements || [],
          target_url: exploreUrl || projectDefaultUrl || '',
          custom_context: playInstructions || ''
        })
      });
      const data = await res.json();
      if (res.ok && data.success) {
        projectTestCases = data.test_cases || projectTestCases;
        if (data.filled) {
          toast(`เติม Test Data ให้ ${data.filled} ข้อที่ยังว่าง (ไม่แตะ ${data.kept || 0} ข้อที่มีข้อมูลจากเอกสารแล้ว)`, 'success', 5000);
        } else {
          toast(`ทุกข้อมี Test Data อยู่แล้ว (${data.kept || 0} ข้อ) ไม่ได้เปลี่ยนอะไร`, 'info', 5000);
        }
      } else {
        toast(data.error || 'ไม่สามารถสังเคราะห์ Test Data ได้', 'error');
      }
    } catch (e) {
      console.error(e);
      toast('ไม่สามารถเชื่อมต่อเซิร์ฟเวอร์เพื่อสังเคราะห์ Test Data', 'error');
    } finally {
      isSynthesizingData = false;
    }
  }

  function parseCsvLine(line) {
    const out = [];
    let cur = '';
    let inQuotes = false;
    for (let i = 0; i < line.length; i++) {
      const ch = line[i];
      if (ch === '"') {
        if (inQuotes && line[i + 1] === '"') {
          cur += '"';
          i++;
        } else {
          inQuotes = !inQuotes;
        }
      } else if (ch === ',' && !inQuotes) {
        out.push(cur.trim());
        cur = '';
      } else {
        cur += ch;
      }
    }
    out.push(cur.trim());
    return out;
  }

  async function handleImportDatasetFile(event) {
    const file = event?.target?.files?.[0];
    if (!file) return;
    const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
    if (!pid) return;

    try {
      const text = await file.text();
      let rows = [];
      if (file.name.toLowerCase().endsWith('.json')) {
        const parsed = JSON.parse(text);
        rows = Array.isArray(parsed) ? parsed : (parsed.test_cases || parsed.rows || []);
      } else {
        const lines = text.split(/\r?\n/).map(l => l.trim()).filter(Boolean);
        if (lines.length >= 2) {
          const headers = parseCsvLine(lines[0]).map(h => h.toLowerCase().replace(/\s+/g, '_'));
          for (let i = 1; i < lines.length; i++) {
            const vals = parseCsvLine(lines[i]);
            const rowObj = {};
            headers.forEach((h, idx) => {
              rowObj[h] = vals[idx] ?? '';
            });
            rows.push(rowObj);
          }
        }
      }

      if (!rows.length) {
        toast('ไม่พบข้อมูล Test Case / Test Data ในไฟล์ที่อัปโหลด', 'warning');
        return;
      }

      const res = await fetch('/api/agent/project-testcases/import', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_id: pid,
          rows,
          replace_existing: false
        })
      });
      const data = await res.json();
      if (res.ok && data.success) {
        projectTestCases = data.test_cases || projectTestCases;
        toast(`นำเข้า Test Data / Test Case สำเร็จ ${data.imported_count || rows.length} รายการ`, 'success');
      } else {
        toast(data.error || 'นำเข้าไฟล์ Test Data ไม่สำเร็จ', 'error');
      }
    } catch (e) {
      console.error(e);
      toast('รูปแบบไฟล์ CSV/JSON ไม่ถูกต้อง', 'error');
    } finally {
      if (event?.target) event.target.value = '';
    }
  }

  function exportTestDataset(format = 'json') {
    if (!projectTestCases.length) {
      toast('ยังไม่มีรายการ Test Case ให้ส่งออก', 'warning');
      return;
    }
    const pCode = $selectedProjectStore?.project_code || 'PROJECT';
    if (format === 'json') {
      const blob = new Blob([JSON.stringify(projectTestCases, null, 2)], { type: 'application/json;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${pCode}_TestCases_TestData.json`;
      a.click();
      URL.revokeObjectURL(url);
      toast('ส่งออกไฟล์ Test Data (.json) เรียบร้อยแล้ว', 'success');
      return;
    }

    const headers = ['tc_id', 'req_code', 'module', 'type', 'priority', 'title', 'test_data', 'expected_result', 'business_rule'];
    const esc = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
    const csvLines = [
      headers.join(','),
      ...projectTestCases.map(tc => headers.map(h => esc(tc[h])).join(','))
    ];
    const blob = new Blob(['\uFEFF' + csvLines.join('\n')], { type: 'text/csv;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${pCode}_TestCases_TestData.csv`;
    a.click();
    URL.revokeObjectURL(url);
    toast('ส่งออกไฟล์ Test Data (.csv) เรียบร้อยแล้ว', 'success');
  }

  // ---- One-Click pipeline: runs as a background job on the server; the page polls its steps ----
  let pipelineJob = null;
  let pipelineRerunAlign = false;
  let pipelinePollTimer = null;
  let pipelinePollPid = null;

  const PIPELINE_ICONS = { pending: 'circle', running: 'clock', done: 'checkCircle', skipped: 'skipForward', failed: 'xCircle' };

  function stopPipelinePolling() {
    if (pipelinePollTimer) clearTimeout(pipelinePollTimer);
    pipelinePollTimer = null;
    pipelinePollPid = null;
  }

  function pipelineElapsed(job) {
    if (!job) return '';
    const end = job.finished_at || Date.now() / 1000;
    const s = Math.max(0, Math.round(end - job.created_at));
    return s >= 60 ? `${Math.floor(s / 60)} นาที ${s % 60} วินาที` : `${s} วินาที`;
  }

  function applyPipelineResult(data) {
    if (Array.isArray(data.test_cases) && data.test_cases.length > 0) {
      projectTestCases = data.test_cases;
    }
    if (data.web_state) {
      const ws = data.web_state;
      exploreResult = {
        title: ws.title || 'Target Web Application',
        url: ws.url || exploreUrl,
        browser_engine: ws.browser_engine || mcpBrowserType,
        mcp_protocol: ws.mcp_protocol || 'Playwright MCP v1',
        interactive_elements: ws.interactive_elements || [],
        recorded_actions: ws.recorded_actions || [],
        mcp_tool_calls: ws.mcp_tool_calls || [],
        screenshot_url: ws.screenshot_url || null,
        screenshot_filename: ws.screenshot_filename || null,
        file_saved: data.file_saved,
        total_crawled_pages: ws.total_crawled_pages || 1,
        total_elements_all: ws.total_interactive_elements_across_pages || (ws.interactive_elements || []).length,
        ai_analysis: ws.ai_analysis
      };
    }
    if (data.alignment_report) {
      alignResult = data.alignment_report;
    }
    if (data.test_script) {
      generateResult = data.test_script;
      markSuitesClean(generateResult.suites);
      if (generateResult.suites && generateResult.suites.length > 0) {
        selectedTestSuite = generateResult.suites[0];
      }
      activePhase = 4;
    }
  }

  async function pollPipelineJob(pid, jobId, applyWhenDone = true) {
    pipelinePollPid = pid;
    try {
      const res = await fetch(`/api/agent/autonomous-pipeline/${encodeURIComponent(jobId)}?project_id=${encodeURIComponent(pid)}`);
      if (pipelinePollPid !== pid) return;            // project changed while waiting
      if (!res.ok) {
        if (res.status === 404) { isRunningAutonomous = false; stopPipelinePolling(); return; }
        throw new Error(`HTTP ${res.status}`);
      }
      const data = await res.json();
      pipelineJob = data.job;
      if (pipelineJob.status === 'running') {
        isRunningAutonomous = true;
        pipelinePollTimer = setTimeout(() => pollPipelineJob(pid, jobId, applyWhenDone), 2000);
        return;
      }
      isRunningAutonomous = false;
      stopPipelinePolling();
      if (pipelineJob.status === 'done') {
        if (applyWhenDone && pipelineJob.result) {
          applyPipelineResult(pipelineJob.result);
          toast(pipelineJob.result.test_script?.message || '1-Click ทำงานเสร็จแล้ว', 'success');
          loadEcosystemStatus(pid);
        }
      } else if (applyWhenDone) {
        toast(pipelineJob.error || '1-Click ทำงานไม่สำเร็จ', 'error');
      }
    } catch (e) {
      console.error(e);
      if (pipelinePollPid !== pid) return;
      // keep trying: a short network blip should not lose a long running job
      pipelinePollTimer = setTimeout(() => pollPipelineJob(pid, jobId, applyWhenDone), 5000);
    }
  }

  async function resumePipelineJob(pid) {
    stopPipelinePolling();
    pipelineJob = null;
    isRunningAutonomous = false;
    try {
      const res = await fetch(`/api/agent/autonomous-pipeline/latest?project_id=${encodeURIComponent(pid)}`);
      if (!res.ok) return;
      const data = await res.json();
      if (data?.job) {
        pipelineJob = data.job;
        // a job still running when the page opened: follow it and show its result at the end
        if (data.job.status === 'running') {
          phase3Workflow = 'express';
          pollPipelineJob(pid, data.job.job_id, true);
        }
      }
    } catch (e) {
      console.error('Failed to read pipeline status', e);
    }
  }

  // ---- Target sites set for the project in Admin > Project Management ----
  // Read fresh from the server: the selected project kept in the browser can hold an old URL.
  let projectSites = [];
  let projectDefaultUrl = '';

  async function loadProjectSites(pid) {
    try {
      const res = await fetch('/api/projects');
      if (!res.ok) return;
      const data = await res.json();
      const p = (data.projects || []).find(x => String(x.id || x.project_id) === String(pid));
      if (!p || pid !== lastLoadedPid) return;
      projectSites = (p.site_urls || []).filter(s => s && s.url);
      const def = projectSites.find(s => s.is_default) || projectSites[0];
      projectDefaultUrl = def?.url || p.default_base_url || '';
      if (!exploreUrl) exploreUrl = projectDefaultUrl;   // keep what the user already typed
    } catch (e) {
      console.error('Failed to load project target sites', e);
    }
  }

  // ---- 1-Click pre-start checks ----
  let testAccountStatus = null;   // { base_url_set, base_url, username_set, password_set } from backend/.env

  async function loadSavedAccount() {
    const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
    if (!pid) return;
    const url = exploreUrl || projectDefaultUrl || '';
    try {
      const res = await fetch(`/api/agent/test-account?project_id=${encodeURIComponent(pid)}&url=${encodeURIComponent(url)}`);
      const data = res.ok ? await res.json() : null;
      savedAccount = data?.account || null;
      if (savedAccount && (!exploreUsername || exploreUsername === autoFilledUser)) {
        exploreUsername = savedAccount.username;
        autoFilledUser = savedAccount.username;
        explorePassword = '';
      } else if (!savedAccount && exploreUsername && exploreUsername === autoFilledUser) {
        exploreUsername = '';
        autoFilledUser = '';
      }
    } catch (e) {
      savedAccount = null;
    }
    loadTestAccountStatus();
  }

  // Load the saved login whenever the site changes (typing is debounced)
  $: if (($selectedProjectStore?.id || $selectedProjectStore?.project_id) && exploreUrl !== accountUrlSeen) {
    accountUrlSeen = exploreUrl;
    clearTimeout(accountTimer);
    accountTimer = setTimeout(loadSavedAccount, 400);
  }

  async function saveTestAccount() {
    const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
    const url = exploreUrl || projectDefaultUrl || '';
    const user = (exploreUsername || '').trim();
    if (!pid || !url || !user || accountSaving) return;
    const sameUser = savedAccount && savedAccount.username === user;
    if (!explorePassword && !(sameUser && savedAccount.password_set)) return;   // a new user needs a password
    if (sameUser && !explorePassword) return;                                  // nothing changed
    accountSaving = true;
    try {
      const res = await fetch('/api/agent/test-account', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ project_id: pid, url, username: user, password: explorePassword })
      });
      const data = await res.json();
      if (!res.ok) { toast(data.error || 'บันทึกบัญชีทดสอบไม่สำเร็จ', 'error'); return; }
      savedAccount = data.account;
      autoFilledUser = user;
      explorePassword = '';
      toast(`บันทึกบัญชีทดสอบของ ${savedAccount.site} แล้ว — ครั้งหน้าไม่ต้องกรอกใหม่`, 'success');
      loadTestAccountStatus();
      loadReadiness(pid);
    } catch (e) {
      toast('เชื่อมต่อ backend ไม่ได้', 'error');
    } finally {
      accountSaving = false;
    }
  }

  async function forgetTestAccount() {
    const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
    if (!pid || !savedAccount) return;
    const ok = await customConfirm(`ต้องการลบบัญชีทดสอบที่บันทึกไว้ของ ${savedAccount.site} หรือไม่?`, {
      title: 'ยืนยันการลบบัญชีทดสอบ',
      confirmText: 'ลบบัญชี',
      variant: 'danger'
    });
    if (!ok) return;
    const url = exploreUrl || projectDefaultUrl || '';
    const res = await fetch(`/api/agent/test-account?project_id=${encodeURIComponent(pid)}&url=${encodeURIComponent(url)}`, { method: 'DELETE' });
    if (res.ok) {
      toast('ลบบัญชีที่บันทึกไว้แล้ว', 'success');
      if (exploreUsername === autoFilledUser) exploreUsername = '';
      savedAccount = null;
      autoFilledUser = '';
      loadTestAccountStatus();
      loadReadiness(pid);
    }
  }

  async function loadTestAccountStatus() {
    try {
      const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
      const q = pid ? `?project_id=${encodeURIComponent(pid)}&url=${encodeURIComponent(exploreUrl || projectDefaultUrl || '')}` : '';
      const res = await fetch(`/api/agent/test-account-status${q}`);
      testAccountStatus = res.ok ? await res.json() : null;
    } catch (e) {
      testAccountStatus = null;
    }
  }

  // Mirrors the backend SSRF rule: local and private addresses are refused.
  function checkPipelineUrl(raw) {
    const value = String(raw || '').trim();
    if (!value) return { level: 'warn', text: 'ไม่ได้ใส่ URL — จะข้ามขั้น ① และใช้ Locator จากข้อความใน Test Case อย่างเดียว' };
    let u;
    try { u = new URL(value); } catch (e) { return { level: 'error', text: 'URL ไม่ถูกต้อง — ต้องขึ้นต้นด้วย https:// หรือ http://' }; }
    if (!['http:', 'https:'].includes(u.protocol)) return { level: 'error', text: 'ใช้ได้เฉพาะ http:// หรือ https://' };
    const h = u.hostname.toLowerCase().replace(/^\[|\]$/g, '');
    const isPrivate = h === 'localhost' || h.endsWith('.localhost') || h === '0.0.0.0' || h === '::1'
      || /^127\./.test(h) || /^10\./.test(h) || /^192\.168\./.test(h) || /^169\.254\./.test(h)
      || /^172\.(1[6-9]|2\d|3[01])\./.test(h) || /^f[cd][0-9a-f]{2}:/.test(h) || /^fe80:/.test(h);
    if (isPrivate) return { level: 'error', text: `${u.host} เป็นเครื่องภายใน ระบบไม่อนุญาตให้เปิด — ใส่ URL ของระบบที่จะทดสอบ เช่น https://ezysuite-test.example.com` };
    return { level: 'ok', text: `จะเปิด ${u.host}` };
  }

  function checkPipelineLogin(user, pass, urlLevel, saved) {
    if (urlLevel !== 'ok') return { level: 'muted', text: 'ใช้เมื่อมี URL' };
    if (user && !pass && saved?.password_set && saved.username === user) {
      return { level: 'ok', text: `เข้าสู่ระบบด้วย ${user} (รหัสผ่านที่บันทึกไว้ของ ${saved.site})` };
    }
    if (user && pass) return { level: 'ok', text: `เข้าสู่ระบบด้วย ${user} — ระบบจะบันทึกบัญชีนี้ให้โปรเจกต์ (รหัสผ่านเข้ารหัส)` };
    if (user || pass) return { level: 'warn', text: 'กรอกให้ครบทั้ง Username และ Password' };
    return { level: 'warn', text: 'ไม่ได้กรอก — จะเล่นได้แค่หน้า Login' };
  }

  function checkTestAccount(st, url) {
    if (!st) return { level: 'muted', text: 'ยังอ่านสถานะบัญชีทดสอบไม่ได้ — จะตรวจอีกครั้งตอนกดเริ่ม' };
    if (st.source === 'project') return { level: 'ok', text: `ใช้บัญชีที่บันทึกไว้ของ ${st.saved_site} — Script จะ login ด้วยบัญชีนี้ตอนรัน` };
    const missing = [!st.base_url_set && 'SPECTRA_TEST_BASE_URL', !st.username_set && 'SPECTRA_TEST_USERNAME', !st.password_set && 'SPECTRA_TEST_PASSWORD'].filter(Boolean);
    if (missing.length && !(st.username_set && st.password_set)) return { level: 'warn', text: 'ยังไม่มีบัญชีทดสอบ — ใส่ Username / Password ด้านบนแล้วระบบจะบันทึกให้ (หรือตั้ง SPECTRA_TEST_USERNAME / PASSWORD ใน backend/.env) ไม่อย่างนั้นตอนรันใน Phase 5 ทุก test จะถูกข้าม' };
    if (missing.length) return { level: 'ok', text: 'ใช้บัญชีจาก backend/.env — Script จะ login ที่ URL ที่เขียนไว้ในสคริปต์' };
    try {
      if (url && new URL(st.base_url).host !== new URL(url).host) {
        return { level: 'warn', text: `ตั้งไว้แล้ว แต่ SPECTRA_TEST_BASE_URL (${new URL(st.base_url).host}) ไม่ตรงกับ URL ด้านบน — Script จะรันกับ ${new URL(st.base_url).host}` };
      }
    } catch (e) { /* compare only when both parse */ }
    return { level: 'ok', text: `ตั้งไว้แล้ว — Script จะ login ที่ ${st.base_url}` };
  }

  $: pipelineUrlCheck = checkPipelineUrl(exploreUrl);
  $: pipelineLoginCheck = checkPipelineLogin(exploreUsername, explorePassword, pipelineUrlCheck.level, savedAccount);
  $: pipelineAccountCheck = checkTestAccount(testAccountStatus, exploreUrl);
  $: pipelineBlocked = pipelineUrlCheck.level === 'error' || (pipelineLoginCheck.level === 'warn' && !!(exploreUsername || explorePassword));

  const CHECK_ICONS = { ok: 'checkCircle', warn: 'alert', error: 'xCircle', muted: 'circle' };
  $: isEngineBusy = Boolean(isExploring || isRunningTest || isRunningAutonomous || verifyJob?.status === 'running');

  async function runAutonomousPipeline() {
    const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
    if (!pid || isRunningAutonomous) return;
    if (pipelineBlocked) {
      toast(pipelineUrlCheck.level === 'error' ? pipelineUrlCheck.text : pipelineLoginCheck.text, 'error');
      return;
    }
    if (!testAccountStatus) await loadTestAccountStatus();
    const accountCheck = checkTestAccount(testAccountStatus, exploreUrl);
    const warnings = [pipelineUrlCheck, pipelineLoginCheck, accountCheck].filter(c => c.level === 'warn').map(c => '• ' + c.text);
    if (warnings.length) {
      const ok = await customConfirm('ยังมีข้อควรระวังก่อนเริ่ม 1-Click ต้องการเริ่มทำงานต่อเลยหรือไม่?', {
        title: 'ตรวจสอบข้อมูลก่อนเริ่ม 1-Click',
        detail: warnings.join('\n'),
        confirmText: 'เริ่มต่อเลย',
        variant: 'warning'
      });
      if (!ok) return;
    }
    isRunningAutonomous = true;
    try {
      const res = await fetch('/api/agent/autonomous-pipeline', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_id: pid,
          url: exploreUrl || projectDefaultUrl || '',
          username: exploreUsername,
          password: explorePassword,
          play_instructions: playInstructions,
          browser_type: mcpBrowserType,
          rerun_alignment: pipelineRerunAlign
        })
      });
      const data = await res.json();
      if (!res.ok || !data.job_id) {
        isRunningAutonomous = false;
        toast(data.error || 'ไม่สามารถเริ่ม 1-Click ได้', 'error');
        return;
      }
      if (data.already_running) toast('1-Click ของโปรเจกต์นี้กำลังทำงานอยู่ — แสดงความคืบหน้าของรอบเดิม', 'info');
      stopPipelinePolling();
      pollPipelineJob(pid, data.job_id, true);
    } catch (e) {
      console.error(e);
      isRunningAutonomous = false;
      toast('เกิดข้อผิดพลาดในการเชื่อมต่อ Autonomous Pipeline', 'error');
    }
  }

  async function loadFlowAnalysis(projectId) {
    flowAnalysisData = null;
    try {
      const res = await fetch(`/api/agent/flow_analysis?project_id=${projectId}`);
      if (res.ok) {
        const data = await res.json();
        if (data.success && data.analysis) {
          flowAnalysisData = data.analysis;
        }
      }
    } catch (e) {
      console.warn('Flow analysis not available for project', e);
    }
  }

  async function loadRequirements(projectId) {
    isLoading = true;
    try {
      const res = await fetch(`/api/requirements?project_id=${projectId}`);
      if (res.ok) {
        const data = await res.json();
        requirements = data.requirements || [];
      }
    } catch (e) {
      console.error('Failed to load requirements', e);
    } finally {
      isLoading = false;
    }
  }

  async function loadProjectDocuments(projectId) {
    try {
      const res = await fetch(`/api/kb/documents?project_id=${projectId}`);
      if (res.ok) {
        const data = await res.json();
        // Phase 1 works from SRS documents only (Test Case / Reference / other docs are excluded)
        projectDocuments = (data.documents || []).filter(isSrsDocument);
      }
    } catch (e) {
      console.error('Failed to load project documents', e);
    }
  }

  function isSrsDocument(doc) {
    const cat = String(doc?.doc_category || '').trim().toUpperCase();
    const type = String(doc?.doc_type || '').trim().toUpperCase();
    return cat === 'SRS' || type === 'SRS';
  }

  async function syncRequirementsFromProject() {
    const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
    if (!pid) return;

    const srsDocIds = projectDocuments.map(d => d.id || d.doc_id).filter(Boolean);
    if (srsDocIds.length === 0) {
      toast('ไม่พบเอกสาร SRS ในโครงการนี้', 'error');
      return;
    }

    isSyncingReqs = true;
    try {
      toast('กำลังสกัดและซิงค์ Requirement จากเอกสารในโครงการ...', 'info');
      const res = await fetch('/api/requirements/sync-from-project', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ project_id: pid, doc_ids: srsDocIds })
      });
      const data = await res.json();
      if (res.ok && data.success) {
        requirements = data.requirements || [];
        toast(`สกัด Requirement สำเร็จแล้ว ${requirements.length} รายการ`, 'success');
        loadEcosystemStatus(pid);
      } else {
        toast(`เกิดข้อผิดพลาด: ${data.error || 'ไม่สามารถสกัดข้อมูลได้'}`, 'error');
      }
    } catch (err) {
      console.error(err);
      toast('ไม่สามารถเชื่อมต่อกับเซิร์ฟเวอร์', 'error');
    } finally {
      isSyncingReqs = false;
    }
  }

  let selectedDocFilter = 'ALL';
  let viewMode = 'grouped';

  function getReqDocInfo(req) {
    if (req.doc_name && req.doc_name !== 'ไม่ระบุเอกสาร') {
      return {
        name: req.doc_name,
        category: req.doc_category || req.doc_type || 'Requirements',
        docId: req.doc_id
      };
    }
    const matched = (projectDocuments || []).find(
      d => String(d.id || d.doc_id) === String(req.doc_id)
    );
    if (matched) {
      return {
        name: matched.original_filename || matched.name || matched.filename || 'เอกสารโครงการ',
        category: matched.doc_category || matched.doc_type || 'Requirements',
        docId: matched.id || matched.doc_id
      };
    }
    return {
      name: 'ไม่ระบุเอกสาร',
      category: 'General',
      docId: null
    };
  }

  function getDocReqCount(doc, reqList = requirements) {
    const docId = String(doc.id || doc.doc_id || '');
    const docName = (doc.original_filename || doc.name || doc.filename || '').trim().toLowerCase();
    return (reqList || []).filter(r => {
      if (docId && String(r.doc_id || '') === docId) return true;
      const rName = (r.doc_name || '').trim().toLowerCase();
      if (docName && rName && rName === docName) return true;
      return false;
    }).length;
  }

  function toggleDocFilter(doc) {
    const docKey = String(doc.id || doc.doc_id || doc.original_filename || doc.name);
    selectedDocFilter = selectedDocFilter === docKey ? 'ALL' : docKey;
  }

  $: filteredRequirements = requirements.filter(req => {
    if (selectedDocFilter !== 'ALL') {
      const docInfo = getReqDocInfo(req);
      const matchId = req.doc_id && String(req.doc_id) === String(selectedDocFilter);
      const matchName = docInfo.name === selectedDocFilter;
      if (!matchId && !matchName) return false;
    }
    if (!reqSearchText.trim()) return true;
    const q = reqSearchText.toLowerCase();
    const docInfo = getReqDocInfo(req);
    return (
      (req.req_code && req.req_code.toLowerCase().includes(q)) ||
      (req.title && req.title.toLowerCase().includes(q)) ||
      (req.description && req.description.toLowerCase().includes(q)) ||
      (docInfo.name && docInfo.name.toLowerCase().includes(q))
    );
  });

  $: groupedRequirements = (() => {
    const groupMap = new Map();
    for (const req of filteredRequirements) {
      const docInfo = getReqDocInfo(req);
      const groupKey = docInfo.docId || docInfo.name || 'OTHER';
      if (!groupMap.has(groupKey)) {
        groupMap.set(groupKey, {
          docId: docInfo.docId,
          docName: docInfo.name,
          docCategory: docInfo.category,
          items: []
        });
      }
      groupMap.get(groupKey).items.push(req);
    }
    return Array.from(groupMap.values()).sort((a, b) => b.items.length - a.items.length);
  })();

  $: filteredStrategyEvals = (strategyData?.requirement_evaluations || []).filter(item => {
    if (strategyFilter === 'ALL') return true;
    return item.decision === strategyFilter;
  });

  $: selectedStrategyReqCodes = (strategyData?.requirement_evaluations || [])
    .filter(item => item.selected_for_script)
    .map(item => item.req_code);

  $: filteredTestCases = (projectTestCases || []).filter(tc => {
    if (tcTypeFilter !== 'ALL' && (tc.type || '').toLowerCase() !== tcTypeFilter.toLowerCase()) {
      return false;
    }
    if (readinessFilter !== 'ALL' && readiness?.cases?.[tc.tc_id]?.status !== readinessFilter) {
      return false;
    }
    if (!tcSearchText.trim()) return true;
    const q = tcSearchText.toLowerCase();
    return (
      (tc.tc_id && tc.tc_id.toLowerCase().includes(q)) ||
      (tc.req_code && tc.req_code.toLowerCase().includes(q)) ||
      (tc.title && tc.title.toLowerCase().includes(q)) ||
      (tc.module && tc.module.toLowerCase().includes(q)) ||
      (tc.business_rule && tc.business_rule.toLowerCase().includes(q))
    );
  });

  $: selectedTestCasesList = (projectTestCases || []).filter(tc => tc.selected);

  function toggleAllTestCases(selectVal) {
    projectTestCases = projectTestCases.map(tc => ({ ...tc, selected: selectVal }));
  }

  function toggleExpand(reqId) {
    expandedReqId = expandedReqId === reqId ? null : reqId;
  }

  // Phase 2B: Start Playwright MCP Live Web Exploration & Interactive Play
  async function startExploration() {
    if (!exploreUrl || !exploreUrl.trim()) {
      toast('กรุณาระบุ Target URL ที่ต้องการให้ Playwright MCP เข้าเล่นระบบ', 'warning');
      return;
    }
    isExploring = true;
    exploreResult = null;
    exploreError = null;

    try {
      const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
      toast(`กำลังส่ง Playwright MCP (${mcpBrowserType}) เข้าสำรวจและเล่นระบบบนเว็บจริง...`, 'info');
      const res = await fetch('/api/agent/mcp-play-web', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          url: exploreUrl,
          project_id: pid,
          username: exploreUsername,
          password: explorePassword,
          play_instructions: playInstructions,
          selected_test_cases: selectedTestCasesList.slice(0, 12),
          browser_type: mcpBrowserType
        })
      });
      const data = await res.json();
      if (res.ok && data.success) {
        const ws = data.web_state || {};
        exploreResult = {
          title: ws.title || 'Target Web Application',
          url: ws.url || exploreUrl,
          browser_engine: ws.browser_engine || mcpBrowserType,
          mcp_protocol: ws.mcp_protocol || 'Playwright MCP v1',
          interactive_elements: ws.interactive_elements || [],
          recorded_actions: ws.recorded_actions || [],
          mcp_tool_calls: ws.mcp_tool_calls || [],
          screenshot_url: ws.screenshot_url || null,
          screenshot_filename: ws.screenshot_filename || null,
          file_saved: data.file_saved,
          total_crawled_pages: ws.total_crawled_pages || 1,
          total_elements_all: ws.total_interactive_elements_across_pages || (ws.interactive_elements || []).length,
          ai_analysis: ws.ai_analysis
        };
        toast(`Playwright MCP เล่นระบบบนเว็บจริงสำเร็จ (${exploreResult.recorded_actions.length} ขั้นตอน)`, 'success');
      } else {
        exploreError = data.error || 'ไม่สามารถเข้าถึง URL เป้าหมายได้';
        toast(exploreError, 'error');
      }
    } catch (err) {
      console.error(err);
      exploreError = 'เกิดข้อผิดพลาดในการเชื่อมต่อกับ Playwright MCP Server';
    } finally {
      isExploring = false;
    }
  }

  // Phase 3: Alignment & Gap Analysis
  async function startAlignment() {
    isAligning = true;
    alignResult = null;
    alignError = null;
    try {
      const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
      const res = await fetch('/api/agent/align', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_id: pid,
          web_state_file: exploreResult?.file_saved
        })
      });
      const data = await res.json();
      if (res.ok && data.success) {
        alignResult = data.alignment_report;
        toast('วิเคราะห์ความสอดคล้องของ Flow & Business สำเร็จ', 'success');
      } else {
        alignError = data.error || 'ไม่สามารถวิเคราะห์ความสอดคล้องได้';
      }
    } catch (err) {
      console.error(err);
      alignError = 'Network error during alignment.';
    } finally {
      isAligning = false;
    }
  }

  // Phase 4: Multi-Mode Test Script Generation (From Test Cases, From Live Web Play, or Hybrid)
  // Show the scripts already saved for the project (the latest generated set) after a reload
  async function loadCurrentSuites(pid) {
    try {
      const res = await fetch(`/api/agent/project-scripts/${pid}`);
      if (!res.ok) return;
      const data = await res.json();
      const curPid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
      if (curPid !== pid || generateResult || isGenerating || !data.suites?.length) return;
      generateResult = {
        suites: data.suites,
        total_generated: data.total_generated,
        from_disk: true,
        message: `สคริปต์ชุดล่าสุดที่บันทึกไว้ ${data.files} ไฟล์ (${data.total_generated} test)`
      };
      markSuitesClean(generateResult.suites);
      if (!selectedTestSuite) selectedTestSuite = data.suites[0];
    } catch { /* keep the empty state */ }
  }

  async function startTestGeneration(customMode = null, mergeWith = null, casesOverride = null) {
    if (customMode) generationMode = customMode;
    isGenerating = true;
    generateResult = null;
    generateError = null;
    try {
      const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
      toast(`กำลังสร้างสคริปต์ Playwright (.spec.ts) ในโหมด ${generationMode.toUpperCase()}...`, 'info');
      const res = await fetch('/api/agent/generate-test', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_id: pid,
          mode: generationMode,
          // Read the flags directly: a $: list may not have caught up when this runs from a click handler
          selected_test_cases: casesOverride || (projectTestCases || []).filter(tc => tc.selected),
          selected_req_codes: selectedStrategyReqCodes,
          web_state_file: exploreResult?.file_saved,
          recorded_actions: exploreResult?.recorded_actions || [],
          gap_analysis: alignResult || {},
          target_url: exploreUrl || projectDefaultUrl || '',
          // A normal Generate replaces the previous scripts; "missing only" adds to them
          replace_existing: !mergeWith
        })
      });
      const data = await res.json();
      if (res.ok && data.success) {
        generateResult = data.test_script;
        if (mergeWith?.suites) {
          // Re-run of the cases a previous run missed: keep that run's files in the list
          const fresh = generateResult;
          const names = new Set((fresh.suites || []).map(x => x.file_name));
          generateResult = {
            ...fresh,
            suites: [...mergeWith.suites.filter(x => !names.has(x.file_name)), ...(fresh.suites || [])],
            total_selected: mergeWith.total_selected,
            total_generated: (mergeWith.total_generated || 0) + (fresh.total_generated || 0),
            message: `สร้างเพิ่ม ${fresh.total_generated || 0} test รวมเป็น ${(mergeWith.total_generated || 0) + (fresh.total_generated || 0)}/${mergeWith.total_selected} ข้อ`
          };
        }
        if (generateResult.suites && generateResult.suites.length > 0) {
          markSuitesClean(generateResult.suites);
          selectedTestSuite = generateResult.suites[0];
        }
        activePhase = 4;
        toast(generateResult.message || `สร้างสคริปต์ Playwright สำเร็จ (${generateResult.suites?.length || 0} ไฟล์)`,
          generateResult.not_generated?.length ? 'warning' : 'success', 6000);
      } else {
        generateError = data.error || 'ไม่สามารถสร้างสคริปต์ทดสอบได้';
        toast(generateError, 'error');
      }
    } catch (err) {
      console.error(err);
      generateError = 'Network error during script generation.';
    } finally {
      isGenerating = false;
    }
  }

  async function saveSuiteCodeTarget(suite) {
    if (!suite) return false;
    isSavingCode = true;
    try {
      const res = await fetch('/api/agent/save-test-code', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          file_name: suite.saved_path,
          code: suite.code
        })
      });
      const data = await res.json();
      if (res.ok && data.success) {
        suite._savedCode = suite.code;
        if (selectedTestSuite === suite) selectedTestSuite = selectedTestSuite;
        generateResult = generateResult;
        toast(`บันทึกโค้ด ${suite.file_name || '.spec.ts'} ลงไฟล์เรียบร้อยแล้ว`, 'success');
        return true;
      } else {
        toast(data.error || 'บันทึกโค้ดไม่สำเร็จ', 'error');
        return false;
      }
    } catch (e) {
      toast('ไม่สามารถบันทึกโค้ดได้', 'error');
      return false;
    } finally {
      isSavingCode = false;
    }
  }

  async function saveEditedSuiteCode() {
    if (!selectedTestSuite) return;
    await saveSuiteCodeTarget(selectedTestSuite);
  }

  // Phase 4: ready-to-run packages (no Playwright install needed)
  let bundleStatus = null;      // { available, reasons[], playwright_version }
  let packagingFlavour = null;  // 'full' | 'lite' while building
  async function loadBundleStatus() {
    try {
      const res = await fetch('/api/agent/portable-bundle-status');
      bundleStatus = res.ok ? await res.json() : null;
    } catch { bundleStatus = null; }
  }
  $: if (activePhase === 4 || activePhase === 'all') { if (bundleStatus === null) loadBundleStatus(); }

  async function downloadPackage(flavour) {
    const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
    if (!pid || packagingFlavour) return;
    packagingFlavour = flavour;
    const name = $selectedProjectStore?.project_code || '';
    const qs = new URLSearchParams({ package: flavour, name, base_url: projectDefaultUrl || exploreUrl || '' });
    toast(flavour === 'full'
      ? 'กำลังรวม Node.js + Playwright + Chromium เป็นชุดพร้อมรัน (ครั้งแรกอาจใช้เวลา 1–2 นาที)...'
      : 'กำลังเตรียมชุดสคริปต์แบบเบา...', 'info');
    try {
      await downloadWithAuth(`/api/agent/download-tests/${pid}?${qs}`, `spectra-tests-${flavour}.zip`);
      toast('ดาวน์โหลดแล้ว — แตกไฟล์ ใส่บัญชีทดสอบในไฟล์ .env แล้วดับเบิลคลิก run-tests.bat', 'success');
    } catch (e) {
      toast(`เตรียมแพ็กเกจไม่สำเร็จ: ${e.message}`, 'error');
    } finally {
      packagingFlavour = null;
    }
  }

  async function downloadAllTests() {
    const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
    if (!pid) return;
    try {
      await downloadWithAuth(`/api/agent/download-tests/${pid}`, `playwright_tests_${pid}.zip`);
    } catch (e) {
      toast(`ดาวน์โหลดไฟล์ไม่สำเร็จ: ${e.message}`, 'error');
    }
  }

  // Phase 5: Execute Test & Evaluate Flow + Business Accuracy
  const fmtPct = (v) => (v === null || v === undefined ? '—' : `${v}%`);
  const barPct = (v) => (v === null || v === undefined ? 0 : Math.max(0, Math.min(100, v)));
  const RUN_PILL = {
    passed: { cls: 'ok', text: '✓ ผ่าน' },
    flaky: { cls: 'ok', text: '✓ ผ่าน (รันซ้ำ)' },
    failed: { cls: 'bad', text: '✕ ล้มเหลว' },
    skipped: { cls: 'muted', text: '⤼ ถูกข้าม' },
    fixme: { cls: 'muted', text: '◌ fixme' },
    not_ready: { cls: 'muted', text: '◇ ยังไม่มี Test Data จริง' },
    not_run: { cls: 'muted', text: '– ยังไม่ได้รัน' },
    unknown: { cls: 'muted', text: '? ไม่ทราบผล' }
  };

  function runCountsText(c) {
    if (!c) return '';
    const parts = [`ผ่าน ${c.passed + (c.flaky || 0)}`, `ล้มเหลว ${c.failed}`, `ถูกข้าม ${c.skipped}`];
    if (c.fixme) parts.push(`fixme ${c.fixme}`);
    if (c.not_ready) parts.push(`ยังไม่มี Test Data จริง ${c.not_ready}`);
    return `${parts.join(' · ')} จาก ${c.total} test`;
  }

  // Phase 5 Run: opens the live run modal (page view, steps per test, error location, report)
  async function startTestExecution(allFiles = false, onlySelected = false) {
    const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
    const file = selectedTestSuite?.saved_path;
    if (onlySelected && !selectedRun.tcIds.length) {
      toast('ยังไม่มี Test Case ที่เลือกใน Phase 3 ที่มีสคริปต์แล้ว', 'warning');
      return;
    }
    if (!pid || (!allFiles && !onlySelected && !file)) {
      toast('เลือกไฟล์สคริปต์ใน Phase 4 ก่อนรัน', 'warning');
      return;
    }
    const dirtySuites = allFiles || onlySelected
      ? (generateResult?.suites || []).filter(isSuiteItemDirty)
      : (isSuiteDirty ? [selectedTestSuite] : []);
    if (dirtySuites.length > 0) {
      const ok = await customConfirm(
        `โค้ดในตัวแก้ไขมีการเปลี่ยนแปลงที่ยังไม่บันทึก (${dirtySuites.map(s => s.file_name).join(', ')})`,
        {
          title: 'บันทึกโค้ดก่อนรันหรือไม่?',
          detail: 'Playwright จะรันจากไฟล์ที่บันทึกลง disk แล้วเท่านั้น กดบันทึกเพื่อรันโค้ดล่าสุดที่คุณเพิ่งแก้ไข',
          confirmText: 'บันทึกและรันทันที',
          cancelText: 'กลับไปตรวจโค้ด',
          variant: 'warning'
        }
      );
      if (!ok) return;
      for (const s of dirtySuites) {
        const saved = await saveSuiteCodeTarget(s);
        if (!saved) return;
      }
    }
    isRunningTest = true;
    runTestSuccess = null;
    runTestOutput = null;
    runTestVerdict = null;
    runTestCounts = null;
    runTestResults = null;
    runTestError = null;
    healResult = null;
    healError = null;
    liveRun = onlySelected
      ? { files: selectedRun.files, allFiles: false, onlyReady, tcIds: selectedRun.tcIds,
          title: `Test Case ที่เลือก (${selectedRun.tcIds.length} ข้อ · ${selectedRun.files.length} ไฟล์)` }
      : allFiles
      ? { files: [], allFiles: true, onlyReady, title: `ทุกไฟล์ของโปรเจกต์ (${generateResult?.suites?.length || 0} ไฟล์)` }
      : { files: [file], allFiles: false, onlyReady, title: selectedTestSuite?.file_name || file.split('/').pop() };
  }

  // An Expected Result adjusted to the system's real behaviour (Phase 5 run history): the BA confirms it
  // (written into the Knowledge Management Test Case document) or not (the previous one comes back)
  // rows being saved (tc_id → action): each row waits only for itself, others stay clickable
  let expDeciding = {};
  async function decideExpected(tc, action) {
    if (expDeciding[tc.tc_id]) return;
    const ok = await customConfirm(action === 'confirm'
      ? `ยืนยัน Expected Result ใหม่ของ ${tc.tc_id} และแก้ในเอกสาร Test Case ของคลังความรู้?`
      : `ไม่ยืนยัน — คืน Expected Result เดิมของ ${tc.tc_id}?`, {
      title: action === 'confirm' ? 'BA ยืนยัน Expected Result' : 'ไม่ยืนยัน Expected Result ที่ปรับ',
      detail: action === 'confirm'
        ? 'ระบบจะแก้ช่อง Expected Result ของแถวนี้ในเอกสาร Test Case (คลังความรู้) ให้ตรงกับที่นี่ และใส่ชื่อคุณใน Updated By'
        : 'Test Case จะกลับไปใช้ Expected Result เดิม' + (tc.expected_adjusted?.status === 'confirmed' ? ' ทั้งที่นี่และในเอกสาร' : ''),
      confirmText: action === 'confirm' ? 'ยืนยันและแก้เอกสาร' : 'คืนค่าเดิม', cancelText: 'ยกเลิก',
      variant: action === 'confirm' ? 'primary' : 'warning'
    });
    if (!ok) return;
    expDeciding = { ...expDeciding, [tc.tc_id]: action };
    try {
      const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
      const res = await fetch(`/api/agent/testcase-expected/${action}`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ project_id: pid, tc_id: tc.tc_id })
      });
      const d = await res.json();
      if (!res.ok) throw new Error(d.error || res.statusText);
      if (action === 'confirm') {
        tc.expected_adjusted = { ...tc.expected_adjusted, status: 'confirmed', doc_name: d.doc_name };
        toast(`แก้ ${tc.tc_id} ในเอกสาร ${d.doc_name || 'Test Case'} แล้ว`, 'success', 6000);
      } else {
        if (d.expected_result) tc.expected_result = d.expected_result;
        delete tc.expected_adjusted;
        toast(`คืน Expected Result เดิมของ ${tc.tc_id} แล้ว`, 'success');
      }
      projectTestCases = projectTestCases;
    } catch (e) {
      toast(e.message, 'error');
    } finally {
      const { [tc.tc_id]: _done, ...rest } = expDeciding;
      expDeciding = rest;
    }
  }

  // Run history → "run this Test Case again": a new run window with only that test
  async function rerunTestCase(d, fromRunWindow = false) {
    if (isRunningTest && !fromRunWindow) { toast('มีการรันกำลังทำงานอยู่ — รอให้จบหรือพักก่อน', 'warning'); return; }
    showRunHistory = false;
    if (fromRunWindow) { liveRun = null; await tick(); }
    isRunningTest = true;
    liveRun = { files: d.files, allFiles: false, onlyReady: false, tcIds: d.tcIds, title: d.title };
  }

  function onLiveRunDone(e) {
    const d = e.detail || {};
    runTestResults = Array.isArray(d.results) ? d.results : null;
    runTestCounts = d.counts || null;
    runTestVerdict = d.verdict || null;
    runTestSuccess = d.verdict === 'passed' || d.verdict === 'partial' || d.verdict === 'not_run';
    runTestOutput = d.output || '';
    isRunningTest = false;
    // The scorecard below is for one file; a run of every file is summarised in the modal and its report
    if (liveRun && !liveRun.allFiles && !liveRun.tcIds) runStandaloneAccuracyEvaluation();
  }

  function onLiveRunClose() {
    liveRun = null;
    isRunningTest = false;
    loadPausedRun(pausedPid);
  }

  async function runStandaloneAccuracyEvaluation() {
    const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
    if (!pid || (!selectedTestSuite && !generateResult)) return;
    isEvaluatingAccuracy = true;
    try {
      toast('กำลังตรวจคุณภาพสคริปต์ไฟล์นี้ (ผลรัน · Assertion เทียบ Expected · Locator)...', 'info');
      const res = await fetch('/api/agent/evaluate-automation-accuracy', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_id: pid,
          file_name: selectedTestSuite?.file_name || generateResult?.file_name || 'suite.spec.ts',
          code: selectedTestSuite?.code || generateResult?.code || '',
          test_output: runTestOutput || '',
          run_passed: runTestSuccess,
          run_results: runTestResults,   // null = not run yet: no pass score is given
          selected_test_cases: selectedTestCasesList,
          recorded_actions: exploreResult?.recorded_actions || []
        })
      });
      const data = await res.json();
      if (res.ok && data.success) {
        accuracyReport = data.accuracy_report;
        toast(
          accuracyReport.overall_accuracy_score === null || accuracyReport.overall_accuracy_score === undefined
            ? `${accuracyReport.verdict_label} — ยังไม่มีคะแนนผ่านจริง`
            : `ผ่านจริง ${accuracyReport.overall_accuracy_score}% (${accuracyReport.verdict_label})`,
          accuracyReport.overall_accuracy_score === null || accuracyReport.overall_accuracy_score === undefined ? 'warning' : 'success'
        );
      } else {
        toast(data.error || 'ไม่สามารถประเมินความแม่นยำได้', 'error');
      }
    } catch (e) {
      console.error(e);
      toast('เกิดข้อผิดพลาดในการประเมินความแม่นยำ', 'error');
    } finally {
      isEvaluatingAccuracy = false;
    }
  }

  async function startSelfHealing() {
    isHealing = true;
    healResult = null;
    healError = null;
    try {
      toast('กำลังใช้ Agent 5 วิเคราะห์ Error Log และซ่อมแซมโค้ด Playwright อัตโนมัติ...', 'info');
      const res = await fetch('/api/agent/heal-test', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          file_name: selectedTestSuite?.saved_path || generateResult?.file_name,
          test_output: runTestOutput,
          original_code: selectedTestSuite?.code || generateResult?.code
        })
      });
      const data = await res.json();
      if (res.ok && data.success) {
        healResult = data.healing_result;
        if (selectedTestSuite) {
          selectedTestSuite.code = healResult.fixed_code;
          selectedTestSuite._savedCode = healResult.fixed_code;
          selectedTestSuite = { ...selectedTestSuite };
        } else if (generateResult) {
          generateResult.code = healResult.fixed_code;
        }
        toast('ซ่อมแซมโค้ดและบันทึกทับไฟล์เดิมสำเร็จ สามารถกดรันทดสอบซ้ำได้ทันที', 'success');
      } else {
        healError = data.error || 'Failed to heal test';
      }
    } catch (err) {
      console.error(err);
      healError = 'Network error during self-healing.';
    } finally {
      isHealing = false;
    }
  }

  // Generate again only for the cases the last run could not write (other files and the selection are kept)
  function regenerateMissingScripts() {
    const missing = new Set((generateResult?.not_generated || []).map(m => m.tc_id));
    if (!missing.size) return;
    const cases = (projectTestCases || []).filter(tc => missing.has(tc.tc_id));
    startTestGeneration(generationMode, generateResult, cases);
  }

  // Same grouping as the backend (per menu, AUTOMATION_SCRIPT_BATCH_SIZE = 8): one AI call per group
  function scriptBatchCount(cases) {
    const perMenu = {};
    (cases || []).forEach(tc => {
      const id = String(tc.tc_id || '');
      const menu = tc.module || (id.includes('-') ? id.slice(0, id.lastIndexOf('-')) : 'General');
      perMenu[menu] = (perMenu[menu] || 0) + 1;
    });
    return Object.values(perMenu).reduce((n, c) => n + Math.ceil(c / 8), 0);
  }

  // Cross-Agent Handoff Actions
  function sendStrategyOrReportToDocCreation(mode = 'strategy') {
    const pid = $selectedProjectStore?.id || $selectedProjectStore?.project_id;
    const pName = $selectedProjectStore?.name || $selectedProjectStore?.project_name || 'Project';
    let findings = [];
    let rawMd = '';

    if (mode === 'strategy' && strategyData) {
      findings = (strategyData.requirement_evaluations || [])
        .filter(e => e.decision !== 'MANUAL_ONLY')
        .map(e => ({
          severity: e.priority === 'P0' ? 'Critical' : 'Major',
          category: e.decision_label || e.decision,
          issue: `[${e.req_code}] ${e.title} (ROI: ${e.roi_score}%)`,
          recommendation: `${e.why_or_why_not} — แนวทาง: ${e.recommended_approach || ''}`
        }));
      rawMd = `# แผนกลยุทธ์การทำ Automate Test (${pName})\n\n${strategyData.executive_summary}\n\n` +
        (strategyData.requirement_evaluations || [])
          .map(e => `## ${e.req_code}: ${e.title}\n- การตัดสินใจ: ${e.decision_label}\n- Priority: ${e.priority} | ROI: ${e.roi_score}%\n- ข้อดี: ${(e.pros || []).join(', ')}\n- ข้อเสีย/ข้อควรระวัง: ${(e.cons || []).join(', ')}\n- เหตุผล: ${e.why_or_why_not}`)
          .join('\n\n');
    } else if (accuracyReport) {
      findings = (accuracyReport.traceability_matrix || []).map(m => ({
        severity: m.execution_status === 'FAILED' ? 'High' : 'Info',
        category: 'Automation Accuracy Verification',
        issue: `[${m.tc_id} / ${m.req_code}] ${m.scenario_title} (ความแม่นยำ ${m.accuracy_percent}%)`,
        recommendation: m.remark || m.business_expectation
      }));
      rawMd = `# รายงานผลการวัดความแม่นยำ Automate Test (${pName})\n\n- ผลรัน: ${accuracyReport.verdict_label || '-'}\n- ผ่านจริงบนระบบ: ${fmtPct(accuracyReport.overall_accuracy_score)}\n- ได้รันจริง: ${fmtPct(accuracyReport.coverage_score)}\n- Assertion ตรง Expected Result (AI อ่านโค้ด): ${fmtPct(accuracyReport.business_compliance_score)}\n- Locator แบบ getBy*: ${fmtPct(accuracyReport.locator_resilience_score)}\n\n${accuracyReport.summary}`;
    }

    const payload = {
      project_id: pid,
      project_name: pName,
      doc_type: 'TestCase',
      group_name: 'Automation Test Plan',
      group_type: 'Test Case',
      source_filename: mode === 'strategy' ? 'Automation_Strategy_Plan.md' : 'Automation_Accuracy_Report.md',
      findings,
      raw_markdown: rawMd
    };

    qaRefinementFeedback.set(payload);
    if (!isMenuAllowedForUser('qa_doc_creation', $authAllowedMenus, $authRole)) {
      toast('บัญชีของคุณไม่มีสิทธิ์เข้าถึงเมนู QA Document Creation', 'warning');
      return;
    }
    dispatch('navigate', { view: 'qa_doc_creation', feedback: payload });
    toast('ส่งข้อมูลไปยัง Agent QA Document Creation เรียบร้อยแล้ว', 'success');
  }

  $: canOpenQaConsult = isMenuAllowedForUser('qa_consult', $authAllowedMenus, $authRole);
  $: canOpenQaDocCreation = isMenuAllowedForUser('qa_doc_creation', $authAllowedMenus, $authRole);
  $: canOpenQaDiagram = isMenuAllowedForUser('qa_analysis_diagram', $authAllowedMenus, $authRole);
  $: canOpenQaPerformance = isMenuAllowedForUser('qa_performance', $authAllowedMenus, $authRole);
  $: canOpenQaSecurity = isMenuAllowedForUser('qa_security', $authAllowedMenus, $authRole);
  $: canOpenMasterAgent = isMenuAllowedForUser('master_agent', $authAllowedMenus, $authRole);

  function navigateToOtherAgent(viewName) {
    if (!isMenuAllowedForUser(viewName, $authAllowedMenus, $authRole)) {
      toast('บัญชีของคุณไม่มีสิทธิ์เข้าถึงโมดูลนี้', 'warning');
      return;
    }
    dispatch('navigate', { view: viewName });
  }
</script>

<div class="qa-automate-wrapper">
  <div class="qa-automate-container">
    {#if !$selectedProjectStore}
      <ProjectSelection
        {projects}
        agent={qaAgent}
        title="QA Test Automation"
        subtitle="เลือกโครงการเพื่อให้ ดร.จักรกฤษณ์ กลไกอัตโนมัติ ช่วยออกแบบและสร้าง Automated Test Script ด้วย Playwright MCP"
        on:select={(e) => selectProject(e.detail)}
      />
    {:else}
      <!-- Top Bar: Back Button + Playwright MCP Bridge Status -->
      <div class="top-command-bar">
        <button type="button" class="btn-back" on:click={() => selectedProjectStore.set(null)}>
          <svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" fill="currentColor" viewBox="0 0 16 16" aria-hidden="true">
            <path fill-rule="evenodd" d="M11.354 1.646a.5.5 0 0 1 0 .708L5.707 8l5.647 5.646a.5.5 0 0 1-.708.708l-6-6a.5.5 0 0 1 0-.708l6-6a.5.5 0 0 1 .708 0z"/>
          </svg>
          <span>เปลี่ยนโครงการ</span>
        </button>

        <div class="mcp-status-cluster">
          <div class="mcp-live-pill">
            <span class="pulse-dot" class:busy={isEngineBusy}></span>
            <span>{mcpTransportMode === 'sse_endpoint' ? 'MCP SSE Bridge (:8000)' : (isEngineBusy ? 'Playwright Engine Running' : 'Playwright Engine Ready')}</span>
            <span class="mcp-tag">@playwright/mcp • {mcpBrowserType.toUpperCase()}</span>
          </div>

          <select
            bind:value={mcpBrowserType}
            class="mcp-browser-select"
            title="เลือก Browser Engine สำหรับ Playwright MCP"
            aria-label="เลือก Browser Engine สำหรับ Playwright MCP"
          >
            <option value="chromium">Chromium Engine</option>
            <option value="firefox">Firefox Engine</option>
            <option value="webkit">WebKit Engine</option>
          </select>

          <button type="button" class="btn-mcp-config" on:click={() => (showMcpDrawer = !showMcpDrawer)}>
            <McpLogo size={14} /> ตั้งค่า & ดู MCP Tools ({showMcpDrawer ? 'ซ่อน' : '5 Tools'})
          </button>
        </div>
      </div>

      <!-- Header & Cross-Agent Ecosystem Hub -->
      <div class="header-section">
        <div class="header-title-row">
          <div>
            <div style="display: flex; align-items: center; gap: 12px; flex-wrap: wrap;">
              <h2>QA Test Automation & Playwright MCP Studio</h2>
              <QAAgentBadge agent={qaAgent} variant="header" popoverAlign="left" />
            </div>
            <p class="subtitle">
              วิเคราะห์ความคุ้มค่าในการทำ Automate จาก Requirement • สร้างสคริปต์จาก Test Case ระบบ หรือส่ง Playwright MCP เข้าเล่นระบบบนเว็บจริง • วัดผลความแม่นยำตาม Flow และ Business ของลูกค้า
            </p>
          </div>
          <div class="active-project-badge">
            <span>โครงการ:</span>
            <strong>{$selectedProjectStore.project_code} — {$selectedProjectStore.name}</strong>
          </div>
        </div>

        <!-- Playwright MCP Configuration & Tools Drawer -->
        {#if showMcpDrawer}
          <div class="mcp-drawer-card" transition:slide>
            <div class="mcp-drawer-header">
              <div>
                <h4 class="ico-heading"><McpLogo size={16} /> Playwright MCP Architecture & External Agent Bridge</h4>
                <p>เชื่อมต่อการทำงานทั้งภายในระบบ Spectra QA และเปิดให้ AI Agent ภายนอก (Claude Desktop / Cursor / Playwright MCP Client) เรียกใช้งานได้โดยตรง</p>
              </div>
              <select
                bind:value={mcpTransportMode}
                class="mcp-browser-select"
                aria-label="เลือกโหมดการเชื่อมต่อ Playwright MCP"
              >
                <option value="builtin_playwright_mcp">Built-in Playwright MCP Engine (Active)</option>
                <option value="sse_endpoint">Spectra MCP SSE Server (Port 8000)</option>
              </select>
            </div>
            {#if mcpTransportMode === 'sse_endpoint'}
              <div class="mcp-sse-banner">
                <span><McpLogo size={14} /> โหมด SSE Server (Port 8000) ใช้เชื่อมต่อ AI Client ภายนอก (Claude Code / Cursor / Claude Desktop)</span>
                <button type="button" class="btn-secondary-sm" on:click={() => (showMcpConnect = true)}>
                  เปิดคู่มือเชื่อมต่อ AI Client →
                </button>
              </div>
            {/if}
            <div class="mcp-tools-grid">
              <div class="mcp-tool-chip">
                <code>analyze_automation_strategy</code>
                <span>วิเคราะห์ Requirement ควรทำ/ไม่ควรทำ Automate + ข้อดีข้อเสีย</span>
              </div>
              <div class="mcp-tool-chip">
                <code>get_project_test_cases</code>
                <span>ดึง Test Case จาก QA Doc Creation, KB และ Diagram</span>
              </div>
              <div class="mcp-tool-chip">
                <code>playwright_mcp_play_website</code>
                <span>เข้าเล่นเว็บจริง ดึง Accessibility Tree & บันทึก Locators</span>
              </div>
              <div class="mcp-tool-chip">
                <code>generate_playwright_automation_script</code>
                <span>สร้างสคริปต์ .spec.ts รูปแบบ Page Object Model</span>
              </div>
              <div class="mcp-tool-chip">
                <code>run_and_evaluate_playwright_script</code>
                <span>รันสคริปต์จริง & วัดคะแนนความแม่นยำตาม Flow/Business</span>
              </div>
            </div>
          </div>
        {/if}

        <!-- Cross-Agent Live Ecosystem Hub -->
        <div class="ecosystem-hub-bar">
          <div class="eco-card" class:linked={ecosystemStatus?.requirements_count > 0}>
            <div class="eco-card-top">
              <span class="eco-icon"><QAIcon name="clipboard" size={15} /></span>
              <span class="eco-name">QA Consult & KB</span>
              <span class="eco-status-dot" class:on={ecosystemStatus?.kb_documents_count > 0}></span>
            </div>
            <div class="eco-metric">
              {projectDocuments.length} เอกสาร • {requirements.length} Requirements • {ecosystemStatus?.qa_consult_audits_count || 0} ผลตรวจ
            </div>
            <div class="eco-btn-group">
              {#if canOpenQaConsult}
                <button type="button" class="eco-link-btn" on:click={() => navigateToOtherAgent('qa_consult')}>
                  เปิด QA Consult ↗
                </button>
              {/if}
            </div>
          </div>

          <div class="eco-card" class:linked={projectTestCases.length > 0}>
            <div class="eco-card-top">
              <span class="eco-icon"><QAIcon name="fileText" size={15} /></span>
              <span class="eco-name">QA Document Creation</span>
              <span class="eco-status-dot" class:on={projectTestCases.length > 0}></span>
            </div>
            <div class="eco-metric">
              {ecosystemStatus?.generated_docs_count || 0} เอกสารที่สร้าง • พร้อมดึง {projectTestCases.length} Test Cases
            </div>
            <div class="eco-btn-group">
              <button type="button" class="eco-link-btn" on:click={() => loadProjectTestCases($selectedProjectStore.id || $selectedProjectStore.project_id, true)}>
                <QAIcon name="refresh" size={12} /> ซิงค์ Test Case
              </button>
              {#if canOpenQaDocCreation}
                <button type="button" class="eco-link-btn" on:click={() => navigateToOtherAgent('qa_doc_creation')}>
                  เปิดโมดูล ↗
                </button>
              {/if}
            </div>
          </div>

          <div class="eco-card" class:linked={!!flowAnalysisData}>
            <div class="eco-card-top">
              <span class="eco-icon"><QAIcon name="chart" size={15} /></span>
              <span class="eco-name">QA Analysis Diagram</span>
              <span class="eco-status-dot" class:on={!!flowAnalysisData}></span>
            </div>
            <div class="eco-metric">
              {#if flowAnalysisData}
                เชื่อม Sitemap ({ecosystemStatus?.sitemap_nodes_count || 0} หน้า) & Flowchart แล้ว
              {:else}
                ยังไม่มีผัง Flowchart (คลิกเพื่อไปสร้างผังระบบ)
              {/if}
            </div>
            <div class="eco-btn-group">
              {#if canOpenQaDiagram}
                <button type="button" class="eco-link-btn" on:click={() => navigateToOtherAgent('qa_analysis_diagram')}>
                  เปิด QA Diagram ↗
                </button>
              {/if}
            </div>
          </div>

          {#if canOpenQaPerformance || canOpenQaSecurity || canOpenMasterAgent}
            <div class="eco-card linked">
              <div class="eco-card-top">
                <span class="eco-icon"><QAIcon name="diamond" size={15} /></span>
                <span class="eco-name">Spectra Agents Bridge</span>
                <span class="eco-status-dot on"></span>
              </div>
              <div class="eco-metric">
                {canOpenMasterAgent
                  ? 'สลับไปใช้งานโมดูล Performance, Security และ Prism Core'
                  : 'สลับไปใช้งานโมดูล Performance และ Security'}
              </div>
              <div class="eco-btn-group">
                {#if canOpenQaPerformance}
                  <button type="button" class="eco-link-btn" on:click={() => navigateToOtherAgent('qa_performance')}>
                    <QAIcon name="zap" size={12} /> Performance
                  </button>
                {/if}
                {#if canOpenQaSecurity}
                  <button type="button" class="eco-link-btn" on:click={() => navigateToOtherAgent('qa_security')}>
                    <QAIcon name="shield" size={12} /> Security
                  </button>
                {/if}
                {#if canOpenMasterAgent}
                  <button type="button" class="eco-link-btn" on:click={() => navigateToOtherAgent('master_agent')}>
                    <QAIcon name="diamond" size={12} /> Prism Core
                  </button>
                {/if}
              </div>
            </div>
          {/if}
        </div>
      </div>

      <!-- Stepped Phase Navigation Bar -->
      <div class="phase-stepper" role="tablist" aria-label="QA Automation Phases">
        <button
          id="qa-phase-tab-1"
          type="button"
          role="tab"
          aria-selected={activePhase === 1}
          aria-controls={activePhase === 'all' ? undefined : 'qa-phase-panel-1'}
          tabindex={activePhase === 1 ? 0 : -1}
          class="phase-step-btn"
          class:active={activePhase === 1}
          class:done={requirements.length > 0 || !!strategyData}
          on:click={() => (activePhase = 1)}
          on:keydown={(e) => handleStepperKeydown(e, 1)}
        >
          1. วิเคราะห์ Requirement & วางแผน Automate
        </button>
        <button
          id="qa-phase-tab-2"
          type="button"
          role="tab"
          aria-selected={activePhase === 2}
          aria-controls={activePhase === 'all' ? undefined : 'qa-phase-panel-2'}
          tabindex={activePhase === 2 ? 0 : -1}
          class="phase-step-btn"
          class:active={activePhase === 2}
          class:done={!!alignResult}
          on:click={() => (activePhase = 2)}
          on:keydown={(e) => handleStepperKeydown(e, 2)}
        >
          2. ตรวจความครอบคลุม & Flow
        </button>
        <button
          id="qa-phase-tab-3"
          type="button"
          role="tab"
          aria-selected={activePhase === 3}
          aria-controls={activePhase === 'all' ? undefined : 'qa-phase-panel-3'}
          tabindex={activePhase === 3 ? 0 : -1}
          class="phase-step-btn"
          class:active={activePhase === 3}
          class:done={projectTestCases.length > 0 || !!(exploreResult && exploreResult.file_saved)}
          on:click={() => (activePhase = 3)}
          on:keydown={(e) => handleStepperKeydown(e, 3)}
        >
          3. ดึง Test Case ระบบ & เล่นเว็บจริง (MCP)
        </button>
        <button
          id="qa-phase-tab-4"
          type="button"
          role="tab"
          aria-selected={activePhase === 4}
          aria-controls={activePhase === 'all' ? undefined : 'qa-phase-panel-4'}
          tabindex={activePhase === 4 ? 0 : -1}
          class="phase-step-btn"
          class:active={activePhase === 4}
          class:done={!!generateResult}
          on:click={() => (activePhase = 4)}
          on:keydown={(e) => handleStepperKeydown(e, 4)}
        >
          4. สร้าง Playwright Script (.spec.ts)
        </button>
        <button
          id="qa-phase-tab-5"
          type="button"
          role="tab"
          aria-selected={activePhase === 5}
          aria-controls={activePhase === 'all' ? undefined : 'qa-phase-panel-5'}
          tabindex={activePhase === 5 ? 0 : -1}
          class="phase-step-btn"
          class:active={activePhase === 5}
          class:done={runTestSuccess === true || !!accuracyReport}
          on:click={() => (activePhase = 5)}
          on:keydown={(e) => handleStepperKeydown(e, 5)}
        >
          5. รันทดสอบ & วัดความแม่นยำ Business/Flow
        </button>
        <button
          id="qa-phase-tab-all"
          type="button"
          role="tab"
          aria-selected={activePhase === 'all'}
          tabindex={activePhase === 'all' ? 0 : -1}
          class="phase-step-btn phase-all-btn"
          class:active={activePhase === 'all'}
          on:click={() => (activePhase = 'all')}
          on:keydown={(e) => handleStepperKeydown(e, 'all')}
        >
          แสดงทุก Phase
        </button>
      </div>

      <!-- SAVED AUTOMATION SCRIPTS & TEST CASE COVERAGE (Synced from QA Board Cards) -->
      {#if boardAutoScripts.length > 0 || isLoadingAutoScripts}
        <section class="glass-panel saved-scripts-panel" aria-label="สคริปต์ Automation ที่บันทึกจาก QA Board และ Coverage">
          <div class="saved-scripts-head">
            <div class="saved-scripts-title">
              <span class="saved-scripts-ico" aria-hidden="true"><QAIcon name="bot" size={16} /></span>
              <div>
                <h4>Saved Automation Scripts &amp; Test Case Coverage</h4>
                <p>สคริปต์ Playwright ที่สร้างและบันทึกจาก QA Board Card พร้อมสถานะการครอบคลุม Test Case</p>
              </div>
            </div>
            <div class="saved-scripts-meta">
              <span class="auto-cov-pill">{boardAutoScripts.length} scripts</span>
              <span class="auto-cov-pill emerald">Automated ✓ {Object.keys(automatedTcMap).length} TCs</span>
              <button
                type="button"
                class="btn-secondary-sm"
                on:click={() => (showSavedScriptsPanel = !showSavedScriptsPanel)}
              >
                {showSavedScriptsPanel ? 'ซ่อนรายการ' : 'แสดงรายการ'}
              </button>
            </div>
          </div>

          {#if showSavedScriptsPanel}
            {#if isLoadingAutoScripts && boardAutoScripts.length === 0}
              <div class="saved-scripts-loading">กำลังโหลดรายการสคริปต์ Automation ของโครงการ...</div>
            {:else}
              <div class="saved-scripts-grid">
                {#each boardAutoScripts as sc (sc.script_id)}
                  {@const statusUp = String(sc.last_run_status || 'PENDING').toUpperCase()}
                  <div class="saved-script-card">
                    <div class="sc-top">
                      <div class="sc-title-col">
                        <code class="sc-filename">{sc.filename}</code>
                        {#if sc.card_title}
                          <span class="sc-card-source">จาก Card: {sc.card_title}</span>
                        {/if}
                      </div>
                      <span class="sc-status-pill {statusUp === 'PASS' ? 'pass' : statusUp === 'FAIL' ? 'fail' : 'pending'}">
                        {statusUp}
                      </span>
                    </div>

                    {#if Array.isArray(sc.tc_ids) && sc.tc_ids.length > 0}
                      <div class="sc-tcs-row">
                        <span class="sc-auto-tag">Automated ✓</span>
                        {#each sc.tc_ids as tid}
                          <span class="tc-id-badge">{tid}</span>
                        {/each}
                      </div>
                    {/if}

                    <div class="sc-actions">
                      <button
                        type="button"
                        class="btn-secondary-sm"
                        on:click={() => (expandedAutoScriptId = expandedAutoScriptId === sc.script_id ? '' : sc.script_id)}
                      >
                        {expandedAutoScriptId === sc.script_id ? 'ซ่อนโค้ด' : 'ดูโค้ด'}
                      </button>
                      <button
                        type="button"
                        class="btn-secondary-sm"
                        on:click={() => copyAutoScriptCode(sc)}
                      >
                        {copiedAutoScriptId === sc.script_id ? 'คัดลอกแล้ว ✓' : 'คัดลอก'}
                      </button>
                      <button
                        type="button"
                        class="btn-secondary-sm"
                        on:click={() => loadAutoScriptIntoEditor(sc)}
                      >
                        เปิดใน Phase 4
                      </button>
                      <button
                        type="button"
                        class="btn-sc-rerun"
                        disabled={runningAutoScriptId === sc.script_id}
                        on:click={() => rerunSavedAutoScript(sc)}
                      >
                        {runningAutoScriptId === sc.script_id ? 'กำลังรัน...' : 'Re-run'}
                      </button>
                    </div>

                    {#if expandedAutoScriptId === sc.script_id && sc.script_code}
                      <pre class="sc-code-preview"><code>{sc.script_code}</code></pre>
                    {/if}
                  </div>
                {/each}
              </div>
            {/if}
          {/if}
        </section>
      {/if}

      <!-- ===================================================================== -->
      <!-- PHASE 1: REQUIREMENT EXTRACTION & AUTOMATION STRATEGY PLANNER         -->
      <!-- ===================================================================== -->
      {#if activePhase === 'all' || activePhase === 1}
        <div class="glass-panel" id="qa-phase-panel-1">
          <div class="panel-header">
            <div class="header-left-cluster">
              <h3>Phase 1: วิเคราะห์ Requirement & วางแผนกลยุทธ์การทำ Automate Test</h3>
              {#if requirements.length > 0}
                <span class="badge">✓ สกัดแล้ว {requirements.length} ข้อกำหนด</span>
              {/if}
              {#if strategyData}
                <span class="badge badge-cyan">
                  <QAIcon name="target" size={12} /> แนะนำทำ Automate {strategyData.summary_metrics?.recommended_coverage_percent ?? 0}% (ROI {strategyData.summary_metrics?.estimated_roi_score ?? 0}%)
                </span>
              {/if}
            </div>
            <div class="header-actions-cluster">
              <button type="button" class="btn-secondary-sm" on:click={syncRequirementsFromProject} disabled={isSyncingReqs}>
                {#if isSyncingReqs}
                  <div class="spinner-small"></div> กำลังสกัด Requirement...
                {:else}
                  <QAIcon name="refresh" size={13} /> สกัด Requirement จากเอกสาร ({projectDocuments.length} ไฟล์)
                {/if}
              </button>
            </div>
          </div>
          <p class="desc-text">
            วิเคราะห์เอกสารและ Requirement ของโครงการร่วมกับข้อมูลจาก QA Consult และ QA Analysis Diagram เพื่อประเมินว่า <strong>ส่วนไหนควรทำ Automate</strong>, <strong>ข้อดี-ข้อเสียคืออะไร</strong> และ <strong>ส่วนไหนไม่จำเป็นต้องเขียน Automate</strong> พร้อมจัดทำแผน Roadmap ให้ผู้ใช้งาน
          </p>

          <!-- AI AUTOMATION STRATEGY & ROI PLANNER BOX -->
          <div class="strategy-planner-box">
            <div class="strategy-box-top">
              <div>
                <h4 class="ico-heading"><QAIcon name="cpu" size={16} /> AI Automation Feasibility, Pros/Cons & Test Strategy Planner</h4>
                <p>ให้ AI วิเคราะห์ความคุ้มค่า (ROI), ความซับซ้อน, ผลกระทบต่อ Business ลูกค้า และคัดแยกฟีเจอร์ที่ควรทำ vs ไม่จำเป็นต้องเขียน Automate</p>
              </div>
              <div class="strategy-controls">
                <input
                  type="text"
                  bind:value={strategyCustomFocus}
                  placeholder="ระบุโฟกัสเพิ่มเติม (เช่น เน้นระบบชำระเงิน, ลดเวลา Regression ก่อน UAT)..."
                  aria-label="ระบุโฟกัสเพิ่มเติมสำหรับการวิเคราะห์กลยุทธ์ Automate"
                  class="strategy-focus-input"
                />
                <button
                  type="button"
                  class="btn-primary-action"
                  on:click={runAutomationStrategyAnalysis}
                  disabled={isAnalyzingStrategy}
                >
                  {#if isAnalyzingStrategy}
                    <div class="spinner-small"></div> กำลังวิเคราะห์และวางแผน...
                  {:else}
                    <QAIcon name="zap" size={14} /> วิเคราะห์ Requirement & วางแผน Automate
                  {/if}
                </button>
              </div>
            </div>

            {#if strategyData}
              <div class="strategy-dashboard" transition:slide>
                <!-- Executive Summary Banner -->
                <div class="exec-summary-banner">
                  <div class="exec-summary-text">
                    <strong class="ico-heading"><QAIcon name="clipboard" size={14} /> สรุปแผนกลยุทธ์การทำ Automate Test ของโครงการ:</strong>
                    <p>{strategyData.executive_summary}</p>
                  </div>
                  <div class="exec-summary-actions">
                    <button type="button" class="btn-doc-handoff" on:click={() => sendStrategyOrReportToDocCreation('strategy')}>
                      <QAIcon name="fileText" size={13} /> ส่งแผนไปสร้างเอกสารใน QA Doc Creation
                    </button>
                    <button type="button" class="btn-next-phase" on:click={() => (activePhase = 2)}>
                      นำแผนที่เลือก ({selectedStrategyReqCodes.length} ข้อ) ไปตรวจความครอบคลุม & Flow (Phase 2) →
                    </button>
                  </div>
                </div>

                <!-- 4 KPI Decision Cards -->
                <div class="strategy-kpi-grid">
                  <button
                    type="button"
                    class="strat-kpi-card must"
                    class:active={strategyFilter === 'MUST_AUTOMATE'}
                    on:click={() => (strategyFilter = strategyFilter === 'MUST_AUTOMATE' ? 'ALL' : 'MUST_AUTOMATE')}
                  >
                    <span class="kpi-title"><span class="status-dot dot-ready" aria-hidden="true"></span> ควรทำ Automate เต็มรูปแบบ (High ROI)</span>
                    <span class="kpi-num">{strategyData.summary_metrics?.must_automate_count || 0} ข้อกำหนด</span>
                    <span class="kpi-sub">Core Business Flow & Regression หลัก</span>
                  </button>

                  <button
                    type="button"
                    class="strat-kpi-card selective"
                    class:active={strategyFilter === 'SELECTIVE'}
                    on:click={() => (strategyFilter = strategyFilter === 'SELECTIVE' ? 'ALL' : 'SELECTIVE')}
                  >
                    <span class="kpi-title"><span class="status-dot dot-needs_data" aria-hidden="true"></span> ทำ Automate เฉพาะจุดหลัก (Selective)</span>
                    <span class="kpi-num">{strategyData.summary_metrics?.selective_count || 0} ข้อกำหนด</span>
                    <span class="kpi-sub">ทำเฉพาะ Happy Path / ตรวจร่วมกับ Manual</span>
                  </button>

                  <button
                    type="button"
                    class="strat-kpi-card manual"
                    class:active={strategyFilter === 'MANUAL_ONLY'}
                    on:click={() => (strategyFilter = strategyFilter === 'MANUAL_ONLY' ? 'ALL' : 'MANUAL_ONLY')}
                  >
                    <span class="kpi-title"><span class="status-dot dot-muted" aria-hidden="true"></span> ไม่จำเป็นต้องเขียน Automate (Manual)</span>
                    <span class="kpi-num">{strategyData.summary_metrics?.manual_only_count || 0} ข้อกำหนด</span>
                    <span class="kpi-sub">Static UI / Visual UX / เปลี่ยนแปลงบ่อย</span>
                  </button>

                  <div class="strat-kpi-card roi">
                    <span class="kpi-title"><QAIcon name="target" size={12} /> สัดส่วน Automate ที่เหมาะสม & ROI</span>
                    <span class="kpi-num">{strategyData.summary_metrics?.recommended_coverage_percent || 75}% Coverage</span>
                    <span class="kpi-sub">ประหยัดเวลาทดสอบซ้ำ ~{strategyData.summary_metrics?.estimated_time_saved_percent || 65}%</span>
                  </div>
                </div>

                <!-- Phased Automation Roadmap -->
                {#if strategyData.automation_plan_phases && strategyData.automation_plan_phases.length > 0}
                  <div class="roadmap-section">
                    <h5 class="ico-heading"><QAIcon name="map" size={14} /> แผนการดำเนินงาน Automate Test แบ่งตามระยะ (Automation Execution Roadmap)</h5>
                    <div class="roadmap-grid">
                      {#each strategyData.automation_plan_phases as phase}
                        <div class="roadmap-card">
                          <div class="roadmap-header">
                            <span class="phase-pill">ระยะที่ {phase.phase_no}</span>
                            <strong>{phase.phase_name}</strong>
                          </div>
                          <p class="roadmap-goal">{phase.goal}</p>
                          <div class="roadmap-meta">
                            <span class="ico-inline"><QAIcon name="pin" size={12} /> เป้าหมาย: {(phase.target_reqs || []).join(', ') || 'Core Flows'}</span>
                            <span class="ico-inline"><QAIcon name="package" size={12} /> ผลลัพธ์: {phase.deliverable}</span>
                          </div>
                        </div>
                      {/each}
                    </div>
                  </div>
                {/if}

                <!-- Detailed Requirement-by-Requirement Pros & Cons Matrix -->
                <div class="eval-list-header">
                  <h5 class="ico-heading"><QAIcon name="search" size={14} /> ตารางวิเคราะห์ราย Requirement: ควรทำตรงไหน ข้อดี-ข้อเสีย และส่วนไหนไม่จำเป็นต้องเขียน ({filteredStrategyEvals.length} รายการ)</h5>
                  <div class="filter-pills">
                    <button type="button" class="pill-btn" class:active={strategyFilter === 'ALL'} on:click={() => (strategyFilter = 'ALL')}>ทั้งหมด</button>
                    <button type="button" class="pill-btn" class:active={strategyFilter === 'MUST_AUTOMATE'} on:click={() => (strategyFilter = 'MUST_AUTOMATE')}><span class="status-dot dot-ready" aria-hidden="true"></span> ควรทำ Automate</button>
                    <button type="button" class="pill-btn" class:active={strategyFilter === 'SELECTIVE'} on:click={() => (strategyFilter = 'SELECTIVE')}><span class="status-dot dot-needs_data" aria-hidden="true"></span> ทำเฉพาะจุด</button>
                    <button type="button" class="pill-btn" class:active={strategyFilter === 'MANUAL_ONLY'} on:click={() => (strategyFilter = 'MANUAL_ONLY')}><span class="status-dot dot-muted" aria-hidden="true"></span> ไม่จำเป็นต้องเขียน</button>
                  </div>
                </div>

                <div class="eval-cards-list">
                  {#each filteredStrategyEvals as item, idx (`${item.req_code}|${item.title}|${idx}`)}
                    <div class="eval-item-card decision-{item.decision?.toLowerCase()}">
                      <div class="eval-item-top">
                        <label class="eval-checkbox-label">
                          <input
                            type="checkbox"
                            bind:checked={item.selected_for_script}
                            on:change={() => { strategyData = strategyData; }}
                          />
                          <span class="req-code">{item.req_code}</span>
                          <strong>{item.title}</strong>
                        </label>
                        <div class="eval-badges">
                          <span class="priority-tag prio-{item.priority?.toLowerCase()}">{item.priority}</span>
                          <span class="roi-tag">ROI {item.roi_score}%</span>
                          {#if item.ai_evaluated === false}
                            <span class="heuristic-tag" title="AI วิเคราะห์ข้อนี้ไม่สำเร็จ ผลนี้มาจากการประเมินด้วยคำสำคัญ ควรกดวิเคราะห์ใหม่"><QAIcon name="alert" size={12} /> ประเมินอัตโนมัติ</span>
                          {/if}
                          <span class="decision-badge dec-{item.decision?.toLowerCase()}">
                            {item.decision_label || item.decision}
                          </span>
                        </div>
                      </div>

                      <p class="eval-why">
                        <strong class="ico-inline"><QAIcon name="lightbulb" size={13} /> เหตุผลและผลกระทบต่อ Business ลูกค้า ({item.business_impact || 'High'}):</strong> {item.why_or_why_not}
                      </p>

                      <div class="pros-cons-grid">
                        <div class="pros-box">
                          <strong class="ico-inline"><QAIcon name="checkCircle" size={13} /> ข้อดีของการทำ Automate ส่วนนี้ (Pros):</strong>
                          <ul>
                            {#each (item.pros || []) as pro}
                              <li>{pro}</li>
                            {/each}
                          </ul>
                        </div>
                        <div class="cons-box">
                          <strong class="ico-inline"><QAIcon name="alert" size={13} /> ข้อเสีย / ข้อควรระวังในการดูแลรักษา (Cons & Trade-offs):</strong>
                          <ul>
                            {#each (item.cons || []) as con}
                              <li>{con}</li>
                            {/each}
                          </ul>
                        </div>
                      </div>

                      {#if item.recommended_approach}
                        <div class="eval-approach">
                          <span class="ico-inline"><QAIcon name="wrench" size={13} /> <strong>แนวทางที่แนะนำ:</strong> {item.recommended_approach}</span>
                          <div class="test-type-chips">
                            {#each (item.recommended_test_types || []) as tt}
                              <span class="tt-chip">{tt}</span>
                            {/each}
                          </div>
                        </div>
                      {/if}
                    </div>
                  {/each}
                </div>
              </div>
            {/if}
          </div>

          <!-- Project Resources & Structured Requirements Browser -->
          <div class="project-resources-box" style="margin-top: 20px;">
            <div class="res-box-header">
              <div style="display: flex; align-items: center; gap: 8px;">
                <strong class="ico-inline" style="color: #f1f5f9; font-size: 14px;"><QAIcon name="file" size={15} /> เอกสารต้นทางและ Structured Requirements ในโครงการ:</strong>
                <span class="doc-count-badge">{projectDocuments.length} ไฟล์ • {requirements.length} ข้อกำหนด</span>
              </div>
            </div>

            {#if projectDocuments.length > 0}
              <div class="doc-chips-list">
                <button
                  type="button"
                  class="doc-chip-btn"
                  class:active={selectedDocFilter === 'ALL'}
                  on:click={() => (selectedDocFilter = 'ALL')}
                >
                  <span class="doc-type-tag all">ALL</span>
                  <span class="doc-name">เอกสารทั้งหมด</span>
                  <span class="doc-req-count">{requirements.length} ข้อ</span>
                </button>
                {#each projectDocuments as doc}
                  {@const count = getDocReqCount(doc, requirements)}
                  <button
                    type="button"
                    class="doc-chip-btn"
                    class:active={selectedDocFilter === String(doc.id || doc.doc_id) || selectedDocFilter === (doc.original_filename || doc.name)}
                    on:click={() => toggleDocFilter(doc)}
                  >
                    <span class="doc-type-tag">{doc.doc_category || doc.doc_type || 'DOC'}</span>
                    <span class="doc-name">{doc.original_filename || doc.name || doc.filename}</span>
                    <span class="doc-req-count" class:has-reqs={count > 0}>{count} ข้อ</span>
                  </button>
                {/each}
              </div>
            {/if}

            {#if requirements.length > 0}
              <div class="req-toolbar" style="margin-top: 14px;">
                <div class="search-box">
                  <input
                    type="text"
                    bind:value={reqSearchText}
                    placeholder="ค้นหา Requirement (รหัส, ชื่อหัวข้อ, รายละเอียด)..."
                    aria-label="ค้นหา Requirement"
                    class="search-input"
                  />
                </div>
              </div>

              <div class="requirements-list" style="margin-top: 12px; max-height: 520px; overflow-y: auto;">
                {#each filteredRequirements as req (req.req_id)}
                  {@const docInfo = getReqDocInfo(req)}
                  <div class="req-card" class:expanded={expandedReqId === req.req_id}>
                    <button
                      type="button"
                      class="req-header"
                      aria-expanded={expandedReqId === req.req_id}
                      on:click={() => toggleExpand(req.req_id)}
                    >
                      <div class="req-title">
                        <span class="req-code">{req.req_code}</span>
                        <span class="req-title-text">{req.title}</span>
                        <span class="req-doc-chip">{docInfo.name}</span>
                      </div>
                      <div class="req-header-right">
                        <span class="status-badge">{req.status || 'Active'}</span>
                        <svg
                          class="req-chevron"
                          class:rotated={expandedReqId === req.req_id}
                          viewBox="0 0 24 24"
                          fill="none"
                          stroke="currentColor"
                          stroke-width="2"
                          stroke-linecap="round"
                          stroke-linejoin="round"
                          width="16"
                          height="16"
                          aria-hidden="true"
                        >
                          <polyline points="6 9 12 15 18 9"></polyline>
                        </svg>
                      </div>
                    </button>
                    {#if expandedReqId === req.req_id}
                      <div class="req-body" transition:slide>
                        <p>{req.description}</p>
                        <div class="req-lists">
                          <div class="list-box">
                            <strong>Steps:</strong>
                            <ul>
                              {#each (req.steps || []) as step}
                                <li>{step}</li>
                              {/each}
                            </ul>
                          </div>
                          <div class="list-box">
                            <strong>Expected Results:</strong>
                            <ul>
                              {#each (req.expected_results || []) as res}
                                <li>{res}</li>
                              {/each}
                            </ul>
                          </div>
                        </div>
                      </div>
                    {/if}
                  </div>
                {/each}
              </div>
            {/if}
          </div>
        </div>
      {/if}

      <!-- ===================================================================== -->
      <!-- PHASE 2: STLC FLOW ANALYSIS & BUSINESS GAP ANALYSIS (AGENT 3)         -->
      <!-- ===================================================================== -->
      {#if activePhase === 'all' || activePhase === 2}
        <div class="glass-panel" id="qa-phase-panel-2">
          <div class="panel-header">
            <div class="header-left-cluster">
              <h3>Phase 2: ตรวจความครอบคลุมของ Test Case & วิเคราะห์ Business Flow</h3>
              {#if alignResult}
                <span class="badge">✓ ตรวจแล้ว</span>
              {:else if exploreResult?.file_saved}
                <span class="badge badge-cyan">มีผลเล่นเว็บจริง (MCP) ให้เทียบได้</span>
              {/if}
            </div>
          </div>
          <div class="phase2-explainer">
            <p>ก่อนเขียน Automate ต้องรู้ก่อนว่า <strong>ข้อกำหนด (Requirement) แต่ละข้อมี Test Case รองรับแล้วหรือยัง</strong> Phase นี้ทำ 3 อย่าง:</p>
            <ol>
              <li><strong>ตรวจความครอบคลุม</strong> — ระบบนับเอง (ไม่ใช้ AI): จับคู่รหัสข้อกำหนดใน SRS กับช่อง <code>Req No.</code> ของ Test Case ในโครงการ</li>
              <li><strong>สรุป Business Flow</strong> — AI จัดกลุ่มข้อกำหนดที่ทำงานต่อเนื่องกัน เพื่อใช้เป็นลำดับในการเขียน Automate</li>
              <li><strong>ชี้สิ่งที่ Test Case ยังขาด</strong> — รวมข้อกำหนดที่ยังไม่มี Test Case, มีแต่เคส Positive และประเด็นที่ AI แนะนำให้เพิ่ม</li>
            </ol>
            <p class="phase2-note">ถ้าเล่นเว็บจริงผ่าน MCP ใน Phase 3 แล้ว กลับมากดวิเคราะห์อีกครั้งได้ AI จะเทียบข้อกำหนดกับหน้าเว็บจริงด้วย</p>
          </div>

          <div style="display: flex; gap: 12px; flex-wrap: wrap;">
            <button
              type="button"
              class="btn-primary-action"
              on:click={startAlignment}
              disabled={isAligning || requirements.length === 0}
            >
              {#if isAligning}
                <div class="spinner-small"></div> กำลังตรวจความครอบคลุมและวิเคราะห์ Flow...
              {:else if exploreResult?.file_saved}
                <QAIcon name="search" size={14} /> ตรวจใหม่ โดยเทียบกับหน้าเว็บจริง (ผล MCP)
              {:else if alignResult}
                <QAIcon name="refresh" size={14} /> ตรวจใหม่อีกครั้ง
              {:else}
                <QAIcon name="search" size={14} /> เริ่มตรวจความครอบคลุม & วิเคราะห์ Flow
              {/if}
            </button>
            <button
              type="button"
              class="btn-secondary-sm"
              on:click={() => (activePhase = 3)}
            >
              ไป Phase 3 (ดึง Test Case & เล่นเว็บจริงผ่าน MCP) →
            </button>
          </div>

          {#if alignResult}
            <div class="align-result" transition:slide>
              <h4>
                ผลการตรวจ
                {#if alignResult.analysis_mode === 'live_web_alignment'}
                  <span class="p2-mode-tag">เทียบกับหน้าเว็บจริง (MCP) ด้วย</span>
                {/if}
              </h4>
              <div class="align-summary">
                {#if covTotals}
                  <p>
                    ข้อกำหนดทั้งหมด <strong>{covTotals.requirements}</strong> ข้อ —
                    มี Test Case รองรับแล้ว <strong>{covTotals.covered}</strong> ข้อ ({covTotals.coverage_percent}%),
                    ยังไม่มี <strong>{covTotals.uncovered}</strong> ข้อ ·
                    Test Case ในโครงการ {covTotals.test_cases} ข้อ
                  </p>
                {:else}
                  <p>{alignResult.analysis_summary}</p>
                {/if}
                {#if alignResult.failed_batches}
                  <p class="p2-warn"><QAIcon name="alert" size={13} /> AI วิเคราะห์ไม่สำเร็จ {alignResult.failed_batches}/{alignResult.batches} ชุด ส่วนที่ ② และ ③ อาจไม่ครบ — ควรกดตรวจใหม่</p>
                {/if}
                {#if alignResult.updated_at}
                  <p class="align-updated">ตรวจเมื่อ {new Date(alignResult.updated_at).toLocaleString('th-TH', { timeZone: 'Asia/Bangkok' })}</p>
                {/if}
              </div>

              <!-- ① Coverage: exact counting, no AI -->
              {#if covPerDoc.length}
                <section class="p2-section">
                  <div class="p2-section-head">
                    <h5>① ความครอบคลุมของ Test Case แยกตามเอกสาร SRS</h5>
                    <span class="p2-source p2-source-count">ระบบนับเอง · ไม่ใช้ AI</span>
                  </div>
                  <p class="p2-hint">นับจากรหัสข้อกำหนดที่ Test Case ระบุไว้ในช่อง <code>Req No.</code> ถ้า Test Case ทดสอบเรื่องนั้นแต่ระบุรหัสอื่น ระบบจะยังนับว่าไม่มี</p>
                  <div class="coverage-table-wrap">
                  <table class="coverage-table">
                    <thead>
                      <tr><th>เอกสาร SRS</th><th>ข้อกำหนด</th><th>มี Test Case รองรับ</th><th>ครอบคลุม</th><th>จำนวน Test Case</th><th>มีแต่เคส Positive</th></tr>
                    </thead>
                    <tbody>
                      {#each covPerDoc as d}
                        <tr>
                          <td>{shortDocName(d.source_doc)}</td>
                          <td>{d.requirements}</td>
                          <td>{d.covered}</td>
                          <td><span class="cov-pill" class:cov-zero={d.coverage_percent === 0} class:cov-full={d.coverage_percent >= 90}>{d.coverage_percent}%</span></td>
                          <td>{d.test_cases}</td>
                          <td>{d.no_negative}</td>
                        </tr>
                      {/each}
                    </tbody>
                  </table>
                  </div>
                  {#each covPerDoc.filter(d => docsWithoutTc.has(d.source_doc)) as d}
                    <div class="p2-doc-missing">
                      <span class="ico-inline"><QAIcon name="file" size={13} /> <strong>{shortDocName(d.source_doc)}</strong> ยังไม่มี Test Case เลย ({d.requirements} ข้อกำหนด)</span>
                      <button type="button" class="btn-secondary-sm" on:click={() => navigateToOtherAgent('qa_doc_creation')}>สร้าง Test Case ใน QA Document Creation →</button>
                    </div>
                  {/each}
                </section>
              {/if}

              <!-- ② Business flows: AI grouping -->
              {#if alignFlows.length}
                <section class="p2-section">
                  <div class="p2-section-head">
                    <h5>② Business Flow ที่ AI สรุปจากข้อกำหนด ({alignFlows.length} Flow)</h5>
                    <span class="p2-source p2-source-ai">AI สรุป</span>
                  </div>
                  <p class="p2-hint">AI จัดกลุ่มข้อกำหนดที่ทำงานต่อเนื่องกันตามลำดับการใช้งาน ใช้เป็นลำดับในการเขียน Automate ได้ (ยังไม่ได้ตรวจกับระบบจริง)</p>
                  <ul class="p2-flow-list">
                    {#each alignFlows as f}
                      <li>
                        <strong>{f.name}</strong>
                        {#if f.source_doc}<span class="issue-doc">{shortDocName(f.source_doc)}</span>{/if}
                        {#if f.req_codes?.length}
                          <div class="p2-flow-codes">{f.req_codes.join(' → ')}</div>
                        {/if}
                        {#if f.description}<div class="p2-flow-desc">{f.description}</div>{/if}
                      </li>
                    {/each}
                  </ul>
                </section>
              {/if}

              <!-- ③ What the Test Cases still lack -->
              <section class="p2-section">
                <div class="p2-section-head">
                  <h5>③ สิ่งที่ Test Case ยังขาด</h5>
                </div>
                {#if covTotals}
                  <div class="gap-filters">
                    {#each gapTabs as [k, label, n]}
                      <button type="button" class="gap-filter" class:active={gapFilter === k} on:click={() => (gapFilter = k)}>{label} ({n})</button>
                    {/each}
                  </div>

                  {#if gapFilter === 'uncovered'}
                    <p class="p2-hint"><span class="p2-source p2-source-count">ระบบนับเอง</span> ข้อกำหนดที่ยังไม่มี Test Case ใดระบุรหัสไว้ (ไม่รวมเอกสารที่ยังไม่มี Test Case เลย ซึ่งสรุปไว้ในข้อ ①) — <strong>ควรเพิ่ม Test Case ก่อนเขียน Automate</strong></p>
                    {#if uncoveredReqs.length}
                      <ul class="gap-list">
                        {#each uncoveredReqs as r}
                          <li class="issue-item severity-{isNfrCode(r.req_code) ? 'medium' : 'high'}">
                            <span class="issue-req">{r.req_code}</span>
                            <span class="issue-doc">{shortDocName(r.source_doc)}</span>
                            {r.title}
                          </li>
                        {/each}
                      </ul>
                    {:else}
                      <p class="no-issue">✓ ข้อกำหนดในเอกสารที่มี Test Case แล้ว มี Test Case รองรับครบทุกข้อ</p>
                    {/if}
                  {:else if gapFilter === 'positive'}
                    <p class="p2-hint"><span class="p2-source p2-source-count">ระบบนับเอง</span> มี Test Case แล้ว แต่ทุกเคสเป็น Positive (ยังไม่ทดสอบกรอกผิด / ค่าขอบเขต / การแจ้งเตือน Error) — ควรเพิ่มเคส Negative</p>
                    {#if positiveOnlyReqs.length}
                      <ul class="gap-list">
                        {#each positiveOnlyReqs as r}
                          <li class="issue-item severity-medium">
                            <span class="issue-req">{r.req_code}</span>
                            <span class="issue-doc">{shortDocName(r.source_doc)}</span>
                            {r.title} <span class="p2-muted">— มี Positive {r.positive} เคส</span>
                          </li>
                        {/each}
                      </ul>
                    {:else}
                      <p class="no-issue">✓ ทุกข้อกำหนดที่มี Test Case มีเคส Negative แล้ว</p>
                    {/if}
                  {:else if gapFilter === 'ai'}
                    <p class="p2-hint"><span class="p2-source p2-source-ai">AI</span> อ่านข้อกำหนดเทียบกับ Test Case ที่มี แล้วชี้เงื่อนไข / Edge Case ที่ยังไม่ถูกทดสอบ ระดับความสำคัญ <strong>AI เป็นผู้ประเมิน และอาจผิดได้</strong> — ติ๊กเฉพาะข้อที่ตรวจแล้วว่าถูก แล้วกดส่งไปสร้าง Test Case ฉบับใหม่</p>
                    {#if aiGaps.length}
                      {#if aiGapDocs.length > 1}
                        <div class="gap-filters p2-doc-filters">
                          <button type="button" class="gap-filter" class:active={!aiDocFilter} on:click={() => (aiDocFilter = '')}>ทุกเอกสาร ({aiGaps.length})</button>
                          {#each aiGapDocs as d}
                            <button type="button" class="gap-filter" class:active={aiDocFilter === d} on:click={() => (aiDocFilter = d)}>{shortDocName(d)} ({aiGaps.filter(g => g.source_doc === d).length})</button>
                          {/each}
                        </div>
                      {/if}
                      <div class="p2-select-tools">
                        <button type="button" class="p2-link-btn" on:click={() => setVisibleAiGaps(true)}>เลือกทั้งหมดที่แสดง</button>
                        <button type="button" class="p2-link-btn" on:click={() => setVisibleAiGaps(false)}>ล้างที่เลือก</button>
                        <span class="p2-muted">เลือกแล้ว {selectedAiGaps.length} ข้อ</span>
                      </div>
                      <ul class="gap-list">
                        {#each visibleAiGaps as g (g._key)}
                          <li class="issue-item severity-{g.severity?.toLowerCase() || 'medium'} p2-pick" class:p2-picked={selectedAiGapKeys.has(g._key)}>
                            <label class="p2-pick-row">
                              <input type="checkbox" checked={selectedAiGapKeys.has(g._key)} disabled={!g._sendable} on:change={() => toggleAiGap(g._key)} aria-label="เลือกข้อแนะนำ {g.req_code}" />
                              <span>
                                <span class="p2-sev p2-sev-{g.severity?.toLowerCase() || 'medium'}">{g.severity === 'High' ? 'สำคัญมาก' : g.severity === 'Low' ? 'สำคัญน้อย' : 'ปานกลาง'}</span>
                                {#if !g._sendable}<span class="p2-ask-ba">SRS ไม่ชัด ต้องถาม BA</span>{/if}
                                <span class="issue-req">{g.req_code}</span>
                                {#if g.source_doc}<span class="issue-doc">{shortDocName(g.source_doc)}</span>{/if}
                                {g.issue}
                                {#if g.missing_condition}
                                  <span class="p2-cond">เงื่อนไขที่จะเพิ่ม: {g.missing_condition}</span>
                                {/if}
                              </span>
                            </label>
                          </li>
                        {/each}
                      </ul>
                      {#if selectedAiGaps.length}
                        <div class="p2-send-bar" transition:slide>
                          {#if selectedGapDocs.length > 1}
                            <p class="p2-send-warn">เลือกมาจาก {selectedGapDocs.length} เอกสาร — Test Case สร้างทีละ SRS ให้เลือกเฉพาะเอกสารเดียว</p>
                          {:else}
                            <p>
                              จะเปิด QA Document Creation เพื่อสร้าง <strong>{sendDocName}</strong> จาก {shortDocName(sendDoc)} ทั้งชุด
                              และสั่งให้เขียน Test Case เพิ่มตาม {selectedAiGaps.length} เงื่อนไขที่เลือก (ส่งให้เฉพาะข้อกำหนดที่เกี่ยวข้อง) ยังไม่เริ่มสร้างจนกว่าจะกดยืนยันที่หน้านั้น
                            </p>
                            {#if sendPositiveOnly.length}
                              <label class="p2-pick-row p2-send-opt">
                                <input type="checkbox" bind:checked={includePositiveOnly} />
                                <span>เพิ่มเคส Negative ให้ {sendPositiveOnly.length} ข้อกำหนดของเอกสารนี้ที่มีแต่เคส Positive ด้วย</span>
                              </label>
                            {/if}
                            <button type="button" class="btn-primary-action" on:click={sendGapsToDocCreation} disabled={!canOpenQaDocCreation}>
                              ส่งไปสร้าง Test Case ฉบับใหม่ →
                            </button>
                          {/if}
                        </div>
                      {/if}
                    {:else}
                      <p class="no-issue">✓ AI ไม่พบประเด็นเพิ่มเติม</p>
                    {/if}
                  {:else if gapFilter === 'orphan'}
                    <p class="p2-hint"><span class="p2-source p2-source-count">ระบบนับเอง</span> Test Case ที่ระบุรหัสข้อกำหนดซึ่งไม่มีใน SRS ที่สกัดไว้ — อาจพิมพ์รหัสผิด หรือ SRS ยังไม่ได้สกัดข้อนั้น</p>
                    <ul class="gap-list">
                      {#each orphanGaps as g}
                        <li class="issue-item severity-low">
                          <span class="issue-req">{g.req_code}</span>
                          {g.issue}
                        </li>
                      {/each}
                    </ul>
                  {/if}
                {:else if alignResult.discrepancies?.length}
                  <!-- Older saved reports without coverage data -->
                  <ul class="gap-list">
                    {#each alignResult.discrepancies as issue}
                      <li class="issue-item severity-{issue.severity?.toLowerCase() || 'low'}">
                        <span class="issue-req">{issue.req_code}</span>
                        {#if issue.source_doc}<span class="issue-doc">{shortDocName(issue.source_doc)}</span>{/if}
                        {issue.issue}
                      </li>
                    {/each}
                  </ul>
                {:else}
                  <p class="no-issue">✓ ไม่พบสิ่งที่ Test Case ยังขาด</p>
                {/if}
              </section>

              <!-- Next steps, derived from the numbers above -->
              <div class="align-recommendation">
                <p><strong class="ico-inline"><QAIcon name="lightbulb" size={13} /> ขั้นตอนถัดไป</strong></p>
                {#if covTotals}
                  <ol class="p2-steps">
                    {#if docsWithoutTc.size}
                      <li>สร้าง Test Case ของ {[...docsWithoutTc].map(shortDocName).join(', ')} ใน QA Document Creation แล้วกลับมากด "ตรวจใหม่อีกครั้ง"</li>
                    {/if}
                    {#if uncoveredReqs.length}
                      <li>เพิ่ม Test Case ให้ข้อกำหนดที่ยังไม่มี {uncoveredReqs.length} ข้อ (ดูแท็บ "ยังไม่มี Test Case")</li>
                    {/if}
                    {#if positiveOnlyReqs.length}
                      <li>เพิ่มเคส Negative ให้ {positiveOnlyReqs.length} ข้อกำหนดที่มีแต่เคส Positive</li>
                    {/if}
                    {#if aiGaps.length}
                      <li>ตรวจข้อแนะนำในแท็บ "AI แนะนำให้เพิ่ม" ติ๊กข้อที่ถูก แล้วกด "ส่งไปสร้าง Test Case ฉบับใหม่"</li>
                    {/if}
                    <li>ไป Phase 3 ดึง Test Case เข้ามา แล้วเขียน Automate ตามลำดับ Business Flow ในข้อ ②</li>
                  </ol>
                {:else}
                  <p>{alignResult.recommendation}</p>
                {/if}
              </div>
            </div>
          {/if}
          {#if alignError}
            <div class="explore-error" transition:slide>
              <p>{alignError}</p>
            </div>
          {/if}
        </div>
      {/if}

      <!-- ===================================================================== -->
      <!-- PHASE 3: DUAL-SOURCE INPUT (SYSTEM TEST CASES & PLAYWRIGHT MCP PLAY)  -->
      <!-- ===================================================================== -->
      {#if activePhase === 'all' || activePhase === 3}
        <div class="glass-panel" id="qa-phase-panel-3">
          <div class="panel-header">
            <div class="header-left-cluster">
              <h3>Phase 3: เลือกแหล่งข้อมูลสร้าง Automate — จาก Test Case ของระบบ หรือ เข้าเล่นระบบบน Web จริง (Playwright MCP)</h3>
              <span class="badge badge-cyan">Dual-Engine Ready</span>
            </div>
          </div>
          <p class="desc-text">
            ตั้งค่า Target URL และบัญชีทดสอบครั้งเดียวด้านบน แล้วเลือกทำงานแบบ <strong>Studio กำหนดเอง</strong> (จัดการ Test Case, เตรียมข้อมูลจริง, สั่ง MCP เล่นเว็บ) หรือ <strong>1-Click Express</strong>
          </p>

          <!-- Unified Target Website & Test Account Setup Bar -->
          <div class="p3-target-bar">
            <div class="p3-target-head">
              <strong><QAIcon name="globe" size={14} /> เว็บเป้าหมาย & บัญชีทดสอบของโปรเจกต์</strong>
              <span class="p3-target-hint">ใช้ร่วมกันทั้ง 1-Click, ค้นหาข้อมูลจริง, Playwright MCP Web Play และ Phase 5</span>
            </div>
            <div class="p3-target-inputs">
              <input
                type="text"
                bind:value={exploreUrl}
                placeholder="ระบุ Target URL (เช่น https://staging.example.com — ไม่อนุญาต localhost / IP ภายใน)"
                aria-label="Target Website URL"
                class="url-input p3-url-field"
                list="project-target-sites"
              />
              <datalist id="project-target-sites">
                {#each projectSites as site}
                  <option value={site.url}>{site.env_type}{site.is_default ? ' (ค่าเริ่มต้น)' : ''}</option>
                {/each}
              </datalist>
              <input
                type="text"
                bind:value={exploreUsername}
                on:change={saveTestAccount}
                placeholder="Username สำหรับ Login เว็บทดสอบ"
                aria-label="Username สำหรับ Login เว็บทดสอบ"
                autocomplete="off"
                class="url-input p3-cred-field"
                disabled={isRunningAutonomous}
              />
              <input
                type="password"
                bind:value={explorePassword}
                on:change={saveTestAccount}
                placeholder={savedAccount?.password_set && savedAccount.username === exploreUsername ? '•••••••• (บันทึกไว้แล้ว — เว้นว่างได้)' : 'Password (ถ้ามี)'}
                aria-label="Password สำหรับ Login เว็บทดสอบ"
                autocomplete="new-password"
                class="url-input p3-cred-field"
                disabled={isRunningAutonomous}
              />
            </div>
            {#if projectSites.length}
              <div class="pipeline-sites" aria-label="Target Sites ของโปรเจกต์">
                <span>Target Sites ของโปรเจกต์:</span>
                {#each projectSites as site}
                  <button
                    type="button"
                    class="pipeline-site"
                    class:is-active={exploreUrl === site.url}
                    on:click={() => (exploreUrl = site.url)}
                    disabled={isRunningAutonomous}
                    title={site.url}
                  >
                    <b>{site.env_type}</b> {site.url}{site.is_default ? ' ★' : ''}
                  </button>
                {/each}
              </div>
            {/if}
            <div class="account-saved-line">
              {#if accountSaving}
                <span>กำลังบันทึกบัญชี...</span>
              {:else if savedAccount}
                <span class="ico-inline"><QAIcon name="save" size={13} /> บันทึกบัญชี <b>{savedAccount.username}</b> ของ {savedAccount.site} แล้ว (รหัสผ่านเข้ารหัส)</span>
                <button type="button" class="tdp-link-inline" on:click={forgetTestAccount}>ลบที่บันทึก</button>
              {:else}
                <span>กรอก Username และ Password แล้วระบบจะบันทึกให้โปรเจกต์นี้ (ใช้บัญชีทดสอบเท่านั้น)</span>
              {/if}
            </div>
          </div>

          <!-- Segmented Workflow Switcher: Studio vs 1-Click Express -->
          <div class="p3-workflow-switch" role="tablist" aria-label="รูปแบบการทำงาน Phase 3">
            <button
              type="button"
              role="tab"
              aria-selected={phase3Workflow === 'studio'}
              class="p3-wf-btn"
              class:active={phase3Workflow === 'studio'}
              on:click={() => (phase3Workflow = 'studio')}
            >
              <QAIcon name="wrench" size={14} /> Studio กำหนดเอง (Test Case · Data Studio · MCP Play)
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={phase3Workflow === 'express'}
              class="p3-wf-btn"
              class:active={phase3Workflow === 'express'}
              on:click={() => (phase3Workflow = 'express')}
            >
              <QAIcon name="rocket" size={14} /> 1-Click Express (อัตโนมัติ 4 ขั้นในคลิกเดียว)
              {#if pipelineJob?.status === 'running'}
                <span class="p3-wf-pill running">กำลังทำงาน</span>
              {:else if pipelineJob?.status === 'done'}
                <span class="p3-wf-pill done">เสร็จแล้ว</span>
              {:else if pipelineJob?.status === 'failed'}
                <span class="p3-wf-pill failed">ไม่สำเร็จ</span>
              {/if}
            </button>
          </div>

          {#if phase3Workflow === 'express'}
            <!-- One-Click Autonomous Flow & Test Data Banner -->
            <div class="auto-pipeline-banner" transition:slide>
              <div class="auto-pipeline-header">
                <div class="auto-pipeline-info">
                  <div class="auto-pipeline-title">
                    <span class="ico-heading"><QAIcon name="rocket" size={15} /> One-Click Autonomous Flow & Smart Test Data Pipeline</span>
                    <span class="badge badge-cyan">Auto Flow + Auto Test Data</span>
                  </div>
                  <p>
                    ทำ 4 ขั้นในคลิกเดียว: ① เล่นเว็บจริงและเก็บ Locator → ② เติม Test Data ให้ข้อที่ยังว่าง (ข้อที่มีอยู่แล้วไม่ถูกแก้) → ③ ตรวจความครอบคลุม Phase 2 (ใช้รายงานที่บันทึกไว้) → ④ สร้างไฟล์ <code>.spec.ts</code> จาก Test Case ที่เลือก — ทำงานเบื้องหลัง ปิดหน้านี้แล้วกลับมาดูความคืบหน้าได้
                  </p>
                </div>
                <button
                  type="button"
                  class="btn-primary-action"
                  on:click={runAutonomousPipeline}
                  disabled={isRunningAutonomous || pipelineBlocked}
                >
                  {#if isRunningAutonomous}
                    <div class="spinner-small"></div> กำลังทำงาน — ดูความคืบหน้าด้านล่าง
                  {:else}
                    <QAIcon name="rocket" size={14} /> วิเคราะห์เว็บ + สังเคราะห์ Test Data + เจนสคริปต์อัตโนมัติ (1-Click)
                  {/if}
                </button>
              </div>
              <ul class="pipeline-checklist" aria-label="ตรวจก่อนเริ่ม 1-Click">
                <li class="chk-{pipelineUrlCheck.level}">
                  <span class="pipeline-chk-ico" aria-hidden="true"><QAIcon name={CHECK_ICONS[pipelineUrlCheck.level] || 'checkCircle'} size={13} /></span>
                  <b>เว็บที่จะทดสอบ:</b> {pipelineUrlCheck.text}
                </li>
                <li class="chk-{pipelineLoginCheck.level}">
                  <span class="pipeline-chk-ico" aria-hidden="true"><QAIcon name={CHECK_ICONS[pipelineLoginCheck.level] || 'checkCircle'} size={13} /></span>
                  <b>บัญชีสำหรับเล่นเว็บ (ขั้น ①):</b> {pipelineLoginCheck.text}
                </li>
                <li class="chk-{pipelineAccountCheck.level}">
                  <span class="pipeline-chk-ico" aria-hidden="true"><QAIcon name={CHECK_ICONS[pipelineAccountCheck.level] || 'checkCircle'} size={13} /></span>
                  <b>บัญชีที่ Script ใช้ตอนรัน (Phase 5):</b> {pipelineAccountCheck.text}
                </li>
              </ul>
              <label class="pipeline-rerun">
                <input type="checkbox" bind:checked={pipelineRerunAlign} disabled={isRunningAutonomous} />
                ตรวจ Phase 2 ใหม่ด้วย (ปกติใช้รายงานที่บันทึกไว้ — ประหยัด AI)
              </label>
              {#if pipelineJob}
                <div class="pipeline-progress" class:is-failed={pipelineJob.status === 'failed'} transition:slide>
                  <div class="pipeline-progress-head">
                    <strong>
                      {#if pipelineJob.status === 'running'}กำลังทำงาน
                      {:else if pipelineJob.status === 'done'}รอบล่าสุดเสร็จแล้ว
                      {:else}รอบล่าสุดไม่สำเร็จ{/if}
                    </strong>
                    <span>เริ่ม {new Date(pipelineJob.created_at * 1000).toLocaleTimeString('th-TH')} · ใช้เวลา {pipelineElapsed(pipelineJob)}</span>
                  </div>
                  <ol class="pipeline-steps">
                    {#each pipelineJob.steps as st, i (st.key)}
                      <li class="pipeline-step step-{st.status}">
                        <span class="pipeline-step-icon" aria-hidden="true"><QAIcon name={PIPELINE_ICONS[st.status] || 'circle'} size={13} /></span>
                        <div class="pipeline-step-body">
                          <div class="pipeline-step-label">{i + 1}. {st.label}</div>
                          {#if st.detail}<div class="pipeline-step-detail">{st.detail}</div>{/if}
                          {#if st.key === 'scripts' && st.status === 'running' && pipelineJob.progress}
                            <div class="pipeline-bar" role="progressbar" aria-valuemin="0" aria-valuemax={pipelineJob.progress.total} aria-valuenow={pipelineJob.progress.done}>
                              <div class="pipeline-bar-fill" style="width: {Math.round(pipelineJob.progress.done / Math.max(1, pipelineJob.progress.total) * 100)}%"></div>
                            </div>
                            <div class="pipeline-step-detail">เรียก AI แล้ว {pipelineJob.progress.done}/{pipelineJob.progress.total} ครั้ง (ชุดละ 8 Test Case) · ล่าสุด: {pipelineJob.progress.label}</div>
                          {/if}
                        </div>
                      </li>
                    {/each}
                  </ol>
                  {#if pipelineJob.status === 'failed' && pipelineJob.error}
                    <div class="pipeline-error">{pipelineJob.error}</div>
                  {/if}
                  {#if pipelineJob.status === 'done' && !generateResult && pipelineJob.result}
                    <button type="button" class="pipeline-show" on:click={() => applyPipelineResult(pipelineJob.result)}>แสดงผลรอบนี้ใน Phase 4</button>
                  {/if}
                </div>
              {/if}
            </div>
          {:else}
          <!-- Mode Selector Tabs -->
          <div class="mode-selector-grid">
            <button
              type="button"
              class="mode-card-btn"
              class:active={inputSourceMode === 'testcase'}
              on:click={() => { inputSourceMode = 'testcase'; generationMode = 'testcase'; }}
            >
              <div class="mode-card-title"><QAIcon name="clipboard" size={15} /> โหมดที่ 1: สร้างจาก Test Case ของระบบ</div>
              <p>ดึงเอกสาร Test Case ของโครงการมาแตกขั้นตอน Steps & Expected Results แล้วแปลงเป็น Playwright Script พร้อมรัน</p>
            </button>

            <button
              type="button"
              class="mode-card-btn"
              class:active={inputSourceMode === 'web_play'}
              on:click={() => { inputSourceMode = 'web_play'; generationMode = 'web_play'; }}
            >
              <div class="mode-card-title"><QAIcon name="globe" size={15} /> โหมดที่ 2: เข้า Website และให้เล่นระบบบน Web (Playwright MCP)</div>
              <p>ส่ง Playwright MCP เข้าหน้าเว็บจริง ทดลองคลิก กรอกข้อมูล ดึง Accessibility Locators และบันทึกเป็นสคริปต์</p>
            </button>

            <button
              type="button"
              class="mode-card-btn"
              class:active={inputSourceMode === 'hybrid'}
              on:click={() => { inputSourceMode = 'hybrid'; generationMode = 'hybrid'; }}
            >
              <div class="mode-card-title"><QAIcon name="zap" size={15} /> โหมดที่ 3: Hybrid (Test Case ระบบ + เล่นเว็บจริงด้วย MCP)</div>
              <p>แนะนำสูงสุด: ใช้ Test Case ของระบบเป็นเกณฑ์ Business แล้วให้ Playwright MCP เข้าเว็บจริงเพื่อจับคู่ Selector ที่แม่นยำ 100%</p>
            </button>
          </div>

          <!-- SECTION 2A: SYSTEM TEST CASES REPOSITORY -->
          {#if inputSourceMode === 'testcase' || inputSourceMode === 'hybrid'}
            <div class="sub-panel-box" transition:slide>
              <div class="sub-panel-header">
                <div>
                  <h4 class="ico-heading"><QAIcon name="clipboard" size={15} /> คลัง Test Case & Test Data Studio (เลือกแล้ว {selectedTestCasesList.length} / {projectTestCases.length} ข้อ)</h4>
                  <p>รวบรวมจาก QA Document Creation, Knowledge Base, API Collection และ DOM จริง — สามารถแก้ไข Test Data (<code>key=value</code>) รายข้อ หรือให้ AI สังเคราะห์ตามฟิลด์จริงได้ทันที</p>
                </div>
                <div class="sub-panel-actions">
                  <input
                    type="file"
                    accept=".json,.csv"
                    bind:this={datasetFileInput}
                    on:change={handleImportDatasetFile}
                    style="display: none;"
                  />
                  <button
                    type="button"
                    class="btn-secondary-sm"
                    on:click={() => (showAddTcModal = !showAddTcModal)}
                  >
                    + เพิ่ม Test Case เอง
                  </button>
                  <details
                    class="tc-tools-dropdown"
                    bind:open={tcToolsOpen}
                    on:keydown={(e) => { if (e.key === 'Escape') tcToolsOpen = false; }}
                  >
                    <summary class="btn-secondary-sm"><QAIcon name="settings" size={13} /> จัดการข้อมูล & ซิงค์ ▾</summary>
                    <div class="tc-tools-menu">
                      <button
                        type="button"
                        class="tc-tools-item"
                        on:click={() => { tcToolsOpen = false; synthesizeSmartTestData(); }}
                        disabled={isSynthesizingData}
                      >
                        {#if isSynthesizingData}
                          <QAIcon name="clock" size={13} /> กำลังเติม Test Data...
                        {:else}
                          <QAIcon name="sparkles" size={13} /> AI เติม Test Data ให้ข้อที่ยังว่าง
                        {/if}
                      </button>
                      <button
                        type="button"
                        class="tc-tools-item"
                        on:click={() => { tcToolsOpen = false; loadProjectTestCases($selectedProjectStore.id || $selectedProjectStore.project_id, true); }}
                        disabled={isLoadingTestCases}
                      >
                        {#if isLoadingTestCases}
                          <QAIcon name="clock" size={13} /> กำลังดึง Test Case...
                        {:else}
                          <QAIcon name="refresh" size={13} /> ดึง/สกัด Test Case ใหม่จากทุก Agent
                        {/if}
                      </button>
                      <button
                        type="button"
                        class="tc-tools-item"
                        on:click={() => { tcToolsOpen = false; datasetFileInput && datasetFileInput.click(); }}
                      >
                        <QAIcon name="download" size={13} /> นำเข้า CSV / JSON
                      </button>
                      <button
                        type="button"
                        class="tc-tools-item"
                        on:click={() => { tcToolsOpen = false; exportTestDataset('csv'); }}
                      >
                        <QAIcon name="upload" size={13} /> ส่งออก CSV
                      </button>
                      <button
                        type="button"
                        class="tc-tools-item"
                        on:click={() => { tcToolsOpen = false; exportTestDataset('json'); }}
                      >
                        <QAIcon name="upload" size={13} /> ส่งออก JSON
                      </button>
                    </div>
                  </details>
                  <button
                    type="button"
                    class="btn-primary-action"
                    on:click={() => startTestGeneration('testcase')}
                    disabled={isGenerating || selectedTestCasesList.length === 0}
                  >
                    {#if isGenerating}
                      <div class="spinner-small"></div> กำลังสร้าง {selectedTestCasesList.length} test (AI {scriptBatchCount(selectedTestCasesList)} ครั้ง)...
                    {:else}
                      <QAIcon name="zap" size={14} /> สร้าง Playwright Script ({selectedTestCasesList.length})
                    {/if}
                  </button>
                </div>
              </div>

              {#if showAddTcModal}
                <div class="add-tc-form" transition:slide on:keydown={(e) => { if (e.key === 'Escape') showAddTcModal = false; }}>
                  <h5>+ เพิ่ม Test Case สำหรับสร้าง Automate Script</h5>
                  <div class="tc-form-grid">
                    <input type="text" bind:value={newTcForm.tc_id} placeholder="รหัส TC (เช่น TC-LOGIN-01)" aria-label="รหัส Test Case" class="url-input" />
                    <input type="text" bind:value={newTcForm.req_code} placeholder="รหัส Req (เช่น REQ-001)" aria-label="รหัส Requirement" class="url-input" />
                    <input type="text" bind:value={newTcForm.module} placeholder="โมดูล/หน้าจอ" aria-label="โมดูลหรือหน้าจอ" class="url-input" />
                    <select bind:value={newTcForm.type} aria-label="ประเภท Test Case" class="url-input">
                      <option value="Positive">Positive (Happy Path)</option>
                      <option value="Negative">Negative (Validation / Error)</option>
                      <option value="Boundary">Boundary Check</option>
                    </select>
                  </div>
                  <input type="text" bind:value={newTcForm.title} placeholder="ชื่อกรณีทดสอบ (Test Case Title)..." aria-label="ชื่อกรณีทดสอบ" class="url-input" style="margin-top: 8px; width: 100%;" />
                  <textarea bind:value={newTcForm.test_steps_text} rows="3" placeholder="ขั้นตอนการทดสอบ (บรรทัดละ 1 ขั้นตอน)..." aria-label="ขั้นตอนการทดสอบ" class="url-input" style="margin-top: 8px; width: 100%;"></textarea>
                  <input
                    type="text"
                    bind:value={newTcForm.test_data}
                    placeholder="ข้อมูลทดสอบ Test Data (เช่น username=qa_user@company.co.th, amount=1500, phone=0812345678)..."
                    aria-label="ข้อมูลทดสอบ Test Data"
                    class="url-input"
                    style="margin-top: 8px; width: 100%;"
                  />
                  <div class="tc-form-grid" style="margin-top: 8px;">
                    <input type="text" bind:value={newTcForm.expected_result} placeholder="ผลลัพธ์ที่คาดหวัง (Expected Result)..." aria-label="ผลลัพธ์ที่คาดหวัง" class="url-input" />
                    <input type="text" bind:value={newTcForm.business_rule} placeholder="กฎทางธุรกิจของลูกค้า (Business Rule)..." aria-label="กฎทางธุรกิจของลูกค้า" class="url-input" />
                  </div>
                  <div style="display: flex; gap: 8px; justify-content: flex-end; flex-wrap: wrap; margin-top: 10px;">
                    <button type="button" class="btn-secondary-sm" on:click={() => (showAddTcModal = false)}>ยกเลิก</button>
                    <button type="button" class="btn-primary-action" on:click={addCustomTestCase}>บันทึก Test Case</button>
                  </div>
                </div>
              {/if}

              <div class="tc-filter-bar">
                <input
                  type="text"
                  bind:value={tcSearchText}
                  placeholder="ค้นหา Test Case (TC-ID, REQ-ID, ชื่อกรณีทดสอบ, กฎธุรกิจ)..."
                  aria-label="ค้นหา Test Case"
                  class="search-input"
                  style="flex: 1; min-width: 220px;"
                />
                <div class="filter-pills">
                  <button type="button" class="pill-btn" class:active={tcTypeFilter === 'ALL'} on:click={() => (tcTypeFilter = 'ALL')}>ทั้งหมด ({projectTestCases.length})</button>
                  <button type="button" class="pill-btn" class:active={tcTypeFilter === 'Positive'} on:click={() => (tcTypeFilter = 'Positive')}>Positive</button>
                  <button type="button" class="pill-btn" class:active={tcTypeFilter === 'Negative'} on:click={() => (tcTypeFilter = 'Negative')}>Negative</button>
                  <button type="button" class="pill-btn" on:click={() => toggleAllTestCases(true)}>✓ เลือกทั้งหมด</button>
                  <button type="button" class="pill-btn" on:click={() => toggleAllTestCases(false)}>ล้างที่เลือก</button>
                </div>
              </div>

              {#if readiness && projectTestCases.length}
                <div class="readiness-bar" aria-label="ความพร้อมของ Test Data">
                  <span class="readiness-title">ความพร้อมของ Test Data (ข้อที่เลือก):</span>
                  <button type="button" class="ready-chip" class:active={readinessFilter === 'ALL'} on:click={() => (readinessFilter = 'ALL')}>ทั้งหมด</button>
                  {#each Object.entries(READY_META) as [key, meta]}
                    <button type="button" class="ready-chip chip-{key}" class:active={readinessFilter === key}
                      on:click={() => (readinessFilter = readinessFilter === key ? 'ALL' : key)}>
                      <span class="status-dot dot-{key}" aria-hidden="true"></span> {meta.label} <b>{readiness.counts?.[key] || 0}</b>
                    </button>
                  {/each}
                  {#if readiness.counts?.needs_data}
                    <button type="button" class="btn-verify-data" on:click={startVerify} disabled={verifyJob?.status === 'running'}
                      title="ใส่ข้อมูลจริงจากระบบ รันข้อนั้นจริง ถ้าไม่ผ่านเพราะข้อมูลจะลองแถวถัดไป (สูงสุด 3 ชุด) — ผ่านแล้วบันทึกเป็นพร้อมรัน">
                      {#if verifyJob?.status === 'running'}
                        <QAIcon name="bot" size={13} /> กำลังลองรอบ {verifyJob.round || 1}…
                      {:else}
                        <QAIcon name="bot" size={13} /> หาข้อมูลจริง + รันยืนยันจนผ่าน ({readiness.counts.needs_data})
                      {/if}
                    </button>
                  {/if}
                  <button type="button" class="btn-secondary-sm" on:click={() => (showDataPrep = !showDataPrep)}>
                    {#if showDataPrep}
                      ซ่อนเครื่องมือเตรียมข้อมูล
                    {:else}
                      <QAIcon name="search" size={13} /> หาข้อมูลจริง / <QAIcon name="folder" size={13} /> ไฟล์ทดสอบ
                    {/if}
                    {#if Object.keys(readiness.suggestions || {}).length}<span class="ready-sugg-dot">{Object.keys(readiness.suggestions).length}</span>{/if}
                  </button>
                </div>
                {#if verifyJob}
                  <div class="verify-panel">
                    <div class="verify-head">
                      <b class="ico-inline"><QAIcon name="bot" size={14} /> หาข้อมูลจริง + รันยืนยัน</b>
                      <span>{verifyJob.status === 'running' ? `กำลังทำรอบ ${verifyJob.round || 1}/3` : verifyJob.status === 'error' ? `ผิดพลาด: ${verifyJob.error}` : 'เสร็จแล้ว'}</span>
                      <span class="verify-sum">ใช้ได้ {verifyJob.cases.filter(c => c.state === 'ok').length}/{verifyJob.cases.length}</span>
                      {#if verifyJob.status !== 'running'}<button type="button" class="btn-secondary-sm" on:click={() => (verifyJob = null)}>ปิด</button>{/if}
                    </div>
                    <table class="verify-table"><tbody>
                      {#each verifyJob.cases as c (c.tc_id)}
                        {@const last = c.attempts[c.attempts.length - 1]}
                        <tr class="vs-{c.state}">
                          <td class="nw"><span class="ico-inline"><QAIcon name={VERIFY_STATE[c.state]?.[0] || 'circle'} size={13} /></span> <b>{c.tc_id}</b></td>
                          <td class="nw">{VERIFY_STATE[c.state]?.[1]}{c.attempts.length ? ` · ลอง ${c.attempts.length}/${c.tries_planned}` : ''}</td>
                          <td>
                            {#if last}<code>{Object.entries(last.values).map(([k, v]) => `${k}: ${v}`).join(', ')}</code>{/if}
                            <div class="verify-detail">{c.result || last?.detail || c.need}</div>
                          </td>
                        </tr>
                      {/each}
                    </tbody></table>
                  </div>
                {/if}
                {#if showDataPrep}
                  <TestDataPrepPanel
                    projectId={$selectedProjectStore?.id || $selectedProjectStore?.project_id}
                    {readiness}
                    on:changed={onDataPrepChanged}
                    on:close={() => (showDataPrep = false)}
                  />
                {/if}
              {/if}

              {#if isLoadingTestCases}
                <div class="loading-state">
                  <div class="spinner"></div>
                  <p>กำลังสกัดและรวบรวม Test Case จากเอกสารของระบบ...</p>
                </div>
              {:else if filteredTestCases.length === 0}
                <div class="empty-state">
                  <p>ยังไม่มีรายการ Test Case ที่ดึงไว้สำหรับโครงการนี้</p>
                  <button
                    type="button"
                    class="btn-primary-action"
                    on:click={() => loadProjectTestCases($selectedProjectStore.id || $selectedProjectStore.project_id, true)}
                  >
                    <QAIcon name="zap" size={14} /> สกัด Test Case จากเอกสารและ Requirement ในระบบทันที
                  </button>
                </div>
              {:else}
                <div class="tc-cards-grid">
                  {#each filteredTestCases as tc (tc.id || tc.tc_id)}
                    <div class="tc-item-card" class:selected={tc.selected}>
                      <div class="tc-item-top">
                        <label class="tc-check-wrap">
                          <input
                            type="checkbox"
                            bind:checked={tc.selected}
                            on:change={() => { projectTestCases = [...projectTestCases]; }}
                          />
                          <span class="tc-id-badge">{tc.tc_id}</span>
                          <span class="req-code">{tc.req_code}</span>
                          <strong>{tc.title}</strong>
                        </label>
                        <div class="tc-tags">
                          <span class="tc-type-badge type-{(tc.type || 'Positive').toLowerCase()}">{tc.type || 'Positive'}</span>
                          <span class="priority-tag prio-{(tc.priority || 'P1').toLowerCase()}">{tc.priority || 'P1'}</span>
                          <span class="tc-src-tag">{tc.source_doc}</span>
                          {#if automatedTcMap[tc.tc_id]}
                            <span
                              class="tc-automated-badge"
                              title={`มีสคริปต์ Playwright แล้ว: ${automatedTcMap[tc.tc_id].filename} (${automatedTcMap[tc.tc_id].status || 'SAVED'})`}
                            >
                              Automated ✓
                            </span>
                          {/if}
                          {#if readyOf(tc)}
                            <span class="tc-ready-badge chip-{readyOf(tc).status}" title={readyOf(tc).reason}>
                              <span class="status-dot dot-{readyOf(tc).status}" aria-hidden="true"></span> {READY_META[readyOf(tc).status]?.label}
                            </span>
                          {/if}
                        </div>
                      </div>

                      <div class="tc-details-grid">
                        <div>
                          <strong>ขั้นตอนการทดสอบ (Test Steps):</strong>
                          <ol class="tc-steps-ol">
                            {#each (tc.test_steps || []) as st}
                              <li>{st}</li>
                            {/each}
                          </ol>
                        </div>
                        <div>
                          <strong>ผลลัพธ์ที่คาดหวัง (Expected Result):</strong>
                          <p>{tc.expected_result}</p>
                          {#if tc.expected_adjusted}
                            {@const adj = tc.expected_adjusted}
                            <div class="exp-adjusted" class:confirmed={adj.status === 'confirmed'}>
                              {#if adj.status === 'confirmed'}
                                ✓ ปรับตามระบบจริง — BA ยืนยันแล้ว{adj.confirmed_by ? ` (${adj.confirmed_by})` : ''} · แก้ในเอกสาร {adj.doc_name || 'Test Case'} แล้ว
                              {:else}
                                ✎ ปรับตามระบบจริงโดย {adj.updated_by || '-'} · <b>รอ BA ยืนยัน</b> (เอกสารในคลังความรู้ยังเป็นค่าเดิม)
                              {/if}
                              {#if adj.previous_expected}<div class="exp-adjusted-old">ค่าเดิม: {adj.previous_expected}</div>{/if}
                              {#if adj.observed}<div class="exp-adjusted-old">ระบบจริง: {adj.observed}</div>{/if}
                              <div class="exp-adjusted-actions">
                                {#if adj.status !== 'confirmed'}
                                  <button type="button" class="btn-secondary-sm" disabled={!!expDeciding[tc.tc_id]}
                                    on:click={() => decideExpected(tc, 'confirm')}>{expDeciding[tc.tc_id] === 'confirm' ? 'กำลังแก้เอกสาร…' : '✓ BA ยืนยัน & แก้เอกสาร'}</button>
                                {/if}
                                <button type="button" class="btn-secondary-sm" disabled={!!expDeciding[tc.tc_id]}
                                  on:click={() => decideExpected(tc, 'reject')}>{expDeciding[tc.tc_id] === 'reject' ? 'กำลังคืนค่า…' : '✕ ไม่ยืนยัน (คืนค่าเดิม)'}</button>
                              </div>
                            </div>
                          {/if}
                          <strong class="ico-inline"><QAIcon name="target" size={13} /> เกณฑ์ Business ของลูกค้าที่ต้องวัดผล:</strong>
                          <p class="biz-rule-highlight">{tc.business_rule || tc.expected_result}</p>
                        </div>
                      </div>

                      <!-- Inline Editable Test Data Studio Bar -->
                      <div class="tc-testdata-editor">
                        <span class="tc-testdata-label"><QAIcon name="flask" size={13} /> Test Data (<code>key=value</code>):</span>
                        <input
                          type="text"
                          class="url-input tc-testdata-input"
                          bind:value={tc.test_data}
                          placeholder="เช่น username=qa_user@company.co.th, amount=1500, search=DOC-2026"
                          aria-label="Test Data สำหรับ {tc.tc_id}"
                        />
                        <button
                          type="button"
                          class="btn-secondary-sm"
                          on:click={() => saveInlineTestCase(tc, false)}
                          disabled={savingTcId === (tc.id || tc.tc_id)}
                        >
                          {#if savingTcId === (tc.id || tc.tc_id)}
                            กำลังบันทึก...
                          {:else}
                            <QAIcon name="save" size={13} /> บันทึก
                          {/if}
                        </button>
                        <button
                          type="button"
                          class="btn-secondary-sm btn-danger-outline"
                          on:click={() => deleteTestCaseItem(tc)}
                          title="ลบ Test Case นี้"
                        >
                          <QAIcon name="trash" size={13} /> ลบ
                        </button>
                      </div>
                      {#if readyOf(tc)}
                        {@const r = readyOf(tc)}
                        {@const sugg = readiness?.suggestions?.[tc.tc_id]}
                        <div class="tc-ready-row chip-{r.status}">
                          <span class="tc-ready-reason"><span class="status-dot dot-{r.status}" aria-hidden="true"></span> {r.reason}</span>
                          {#if sugg}
                            <span class="tc-ready-sugg"><span class="ico-inline"><QAIcon name="lightbulb" size={13} /></span> ข้อมูลจริงจาก {sugg.menu}: <b>{Object.entries(sugg.values).map(([k, v]) => `${k}: ${v}`).join(', ')}</b>
                              {#if sugg.missing?.length}<span class="tc-ready-missing"><span class="ico-inline"><QAIcon name="alertTriangle" size={12} /></span> ยังขาด {sugg.missing.join(', ')}{sugg.missing_note ? ` — ${sugg.missing_note}` : ''} · ใส่ค่าที่มีจริงในระบบเองใน Test Data</span>{/if}
                            </span>
                            {#if sugg.changes !== false}
                              <button type="button" class="btn-secondary-sm" disabled={readinessBusyId === tc.tc_id} on:click={() => applyRealData(tc)}>ใช้ข้อมูลนี้</button>
                            {/if}
                          {/if}
                          {#if r.status !== 'ready'}
                            <button type="button" class="btn-secondary-sm" disabled={readinessBusyId === tc.tc_id}
                              title="ยืนยันว่าค่าใน Test Data ด้านบนมีอยู่จริงในระบบทดสอบ (ถ้าแก้ Test Data ภายหลัง ต้องยืนยันใหม่)"
                              on:click={() => setCaseReadiness(tc, 'ready')}>✓ ข้อมูลนี้ใช้ได้จริง</button>
                          {/if}
                          <select class="tc-ready-select" aria-label="สถานะความพร้อมของ {tc.tc_id}" disabled={readinessBusyId === tc.tc_id}
                            value={r.source === 'auto' ? 'auto' : r.status}
                            on:change={(e) => setCaseReadiness(tc, e.currentTarget.value)}>
                            <option value="auto">อัตโนมัติ ({READY_META[r.auto_status]?.label})</option>
                            {#each Object.entries(READY_META) as [key, meta]}<option value={key}>{meta.label}</option>{/each}
                          </select>
                        </div>
                      {/if}
                      {#if readiness}
                        {@const rd = readiness.run_data?.[tc.tc_id]}
                        {@const rdHasWarn = rd && (rd.fixme || !rd.checks?.length || (rd.inputs || []).some(i => i.missing || i.differs_from))}
                        <details class="tc-run-data">
                          <summary>
                            <QAIcon name="search" size={13} /> ข้อมูลที่ใช้ตอนรันจริง
                            {#if rd}
                              <span class="rd-src">{rd.file}:{rd.line}</span>
                              <span class="rd-summary-meta">{rd.inputs?.length || 0} inputs · {rd.checks?.length || 0} expects</span>
                              {#if rdHasWarn}<span class="rd-summary-warn"><QAIcon name="alertTriangle" size={12} /> ตรวจจุดที่ต้องแก้</span>{/if}
                            {/if}
                          </summary>
                          {#if !rd}
                            <div class="rd-empty">ยังไม่มีสคริปต์ของข้อนี้ — สร้างใน Phase 4 แล้วจะเห็นค่าที่ใช้รันจริง</div>
                          {:else}
                            {#if rd.fixme}<div class="rd-warn"><span class="ico-inline"><QAIcon name="pause" size={13} /></span> สคริปต์ทำเครื่องหมาย fixme ไว้ ข้อนี้จะไม่ถูกรันจนกว่าจะแก้หรือสร้างใหม่</div>{/if}
                            <div class="rd-grid">
                              <span class="rd-label">เริ่มต้น</span>
                              <span>
                                {#if rd.start === 'login'}
                                  ล็อกอินด้วยบัญชีทดสอบ
                                  {#if readiness.probe?.has_credentials}<span class="rd-ok">(ตั้งค่าแล้ว)</span>
                                  {:else}<span class="rd-bad">(ยังไม่มีบัญชีทดสอบ — ใส่ Username / Password ในช่องด้านบนของ Phase 3 ไม่อย่างนั้น test จะถูกข้าม)</span>{/if}
                                {:else if rd.start === 'openApp'}เปิดหน้าแรกโดยไม่ล็อกอิน{:else}—{/if}
                                {#if readiness.probe?.base_url}ที่ <code>{readiness.probe.base_url}</code>{/if}
                              </span>
                              {#if rd.navigation.length}
                                <span class="rd-label">คลิก</span>
                                <span class="rd-path">{rd.navigation.join(' › ')}</span>
                              {/if}
                              <span class="rd-label">ค่าที่กรอก</span>
                              <span>
                                {#if !rd.inputs.length}
                                  <span class="rd-dim">ไม่มีการกรอกข้อมูล</span>
                                {:else}
                                  <span class="rd-inputs">
                                    {#each rd.inputs as inp}
                                      <span class="rd-input" class:bad={inp.missing || inp.differs_from}>
                                        <b>{inp.field || '(ช่อง)'}</b> = <code>{inp.missing ? 'ไม่มีใน Test Data' : (inp.value || '""')}</code>
                                        <span class="rd-tag">{inp.source === 'td' ? 'จาก Test Data' : inp.source === 'file' ? 'ไฟล์' : inp.source === 'variable' ? 'ตัวแปร' : 'เขียนในสคริปต์'}</span>
                                        {#if inp.differs_from}<span class="rd-bad">ไม่ตรงกับ Test Data ({inp.differs_from})</span>{/if}
                                      </span>
                                    {/each}
                                  </span>
                                {/if}
                              </span>
                              <span class="rd-label">ค่าที่ตรวจ</span>
                              <span>
                                {#if !rd.checks.length}
                                  <span class="rd-bad"><span class="ico-inline"><QAIcon name="alertTriangle" size={12} /></span> สคริปต์ไม่มีการตรวจผล (expect) — ผ่านได้แม้ระบบทำงานผิด ควรสร้างใหม่หรือเพิ่มการตรวจ</span>
                                {:else}
                                  <span class="rd-checks">
                                    {#each rd.checks as c}<span class="rd-check"><i>{c.kind}</i> {c.text}</span>{/each}
                                  </span>
                                {/if}
                              </span>
                            </div>
                          {/if}
                        </details>
                      {/if}
                    </div>
                  {/each}
                </div>
              {/if}
            </div>
          {/if}

          <!-- SECTION 2B: PLAYWRIGHT MCP INTERACTIVE LIVE WEB EXPLORER & RECORDER -->
          {#if inputSourceMode === 'web_play' || inputSourceMode === 'hybrid'}
            <div class="sub-panel-box mcp-web-box" style="margin-top: 20px;" transition:slide>
              <div class="sub-panel-header">
                <div>
                  <h4 class="ico-heading"><QAIcon name="globe" size={15} /> ส่ง Playwright MCP เข้า Website และเล่นระบบบน Web จริง (Live Web Play & Action Recorder)</h4>
                  <p>AI จะเปิดบราวเซอร์ผ่าน Playwright MCP เข้าไปยัง URL เป้าหมาย ทดลองเล่นตาม Flow ดึง Accessibility Tree และบันทึก Playwright Locators จริงพร้อมภาพหลักฐาน</p>
                </div>
              </div>

              <div class="mcp-play-form">
                <div class="p3-target-summary">
                  <span><QAIcon name="target" size={13} /> เป้าหมายปัจจุบัน: <code>{exploreUrl || projectDefaultUrl || 'ยังไม่ได้ระบุ Target URL (กรอกที่แถบด้านบน)'}</code></span>
                  {#if savedAccount}
                    <span class="p3-acct-chip"><QAIcon name="user" size={13} /> {savedAccount.username}</span>
                  {/if}
                </div>
                <div class="mcp-form-row" style="margin-top: 10px;">
                  <input
                    type="text"
                    bind:value={playInstructions}
                    placeholder="สั่งให้ AI เล่น Flow อะไรบนเว็บ (เช่น ล็อกอินแล้วเข้าเมนูค้นหา กรอกข้อมูลทดสอบ และกดปุ่มตรวจสอบตาราง)..."
                    aria-label="คำสั่งให้ AI เล่น Flow บนเว็บ"
                    class="url-input"
                    style="flex: 1;"
                  />
                  <button
                    type="button"
                    class="btn-primary-action"
                    on:click={startExploration}
                    disabled={isExploring || !exploreUrl}
                  >
                    {#if isExploring}
                      <div class="spinner-small"></div> Playwright MCP กำลังเปิดเว็บและเล่นระบบ...
                    {:else}
                      <QAIcon name="play" size={14} /> ส่ง Playwright MCP เข้าเล่นระบบบนเว็บจริง
                    {/if}
                  </button>
                </div>
              </div>

              {#if exploreResult}
                <div class="explore-result" transition:slide>
                  <div class="result-header">
                    <div class="status-title">
                      <span class="check-icon">✓</span>
                      <h4>Playwright MCP เล่นระบบบนเว็บจริงและบันทึก Locators สำเร็จ ({exploreResult.title})</h4>
                    </div>
                    <div style="display: flex; gap: 8px; align-items: center; flex-wrap: wrap;">
                      <span class="saved-tag"><QAIcon name="save" size={13} /> {exploreResult.file_saved}</span>
                      <button
                        type="button"
                        class="btn-primary-action"
                        on:click={() => startTestGeneration(inputSourceMode === 'web_play' ? 'web_play' : 'hybrid')}
                        disabled={isGenerating}
                      >
                        <QAIcon name="zap" size={14} /> นำผลการเล่นเว็บไปสร้าง Playwright Script ทันที →
                      </button>
                    </div>
                  </div>

                  <div class="metrics-grid">
                    <div class="metric-card">
                      <span class="metric-label"><QAIcon name="globe" size={13} /> หน้าที่สำรวจและเล่นจริง</span>
                      <span class="metric-value">{exploreResult.total_crawled_pages || 1} หน้าจอ</span>
                    </div>
                    <div class="metric-card">
                      <span class="metric-label"><QAIcon name="film" size={13} /> ขั้นตอนที่เล่นและบันทึกได้</span>
                      <span class="metric-value highlight-green">{exploreResult.recorded_actions?.length || 0} Actions</span>
                    </div>
                    <div class="metric-card">
                      <span class="metric-label"><QAIcon name="target" size={13} /> Playwright Locators ที่สกัดได้</span>
                      <span class="metric-value highlight-blue">{exploreResult.total_elements_all || 0} จุด</span>
                    </div>
                    <div class="metric-card">
                      <span class="metric-label"><McpLogo size={14} /> โปรโตคอลเชื่อมต่อ</span>
                      <span class="metric-value highlight-purple">{exploreResult.browser_engine?.toUpperCase()} MCP</span>
                    </div>
                  </div>

                  <!-- Recorded Actions Timeline + Live Screenshot Grid -->
                  <div class="mcp-evidence-split" class:single-col={!exploreResult.screenshot_url}>
                    <div class="recorded-timeline-box">
                      <h5 class="ico-heading"><QAIcon name="film" size={14} /> บันทึกลำดับการเล่นระบบบนเว็บจริง (Playwright MCP Recorded Actions & Locators)</h5>
                      <div class="recorded-steps-list">
                        {#each (exploreResult.recorded_actions || []) as act}
                          <div class="recorded-step-item">
                            <div class="rec-step-badge">Step {act.step_no}</div>
                            <div class="rec-step-content">
                              <div class="rec-step-top">
                                <span class="mcp-tool-tag">{act.mcp_tool}</span>
                                <strong>{act.description}</strong>
                              </div>
                              <code class="rec-pw-code">{act.playwright_code}</code>
                            </div>
                          </div>
                        {/each}
                      </div>
                    </div>

                    {#if exploreResult.screenshot_url}
                      <div class="mcp-screenshot-box">
                        <h5 class="ico-heading"><QAIcon name="camera" size={14} /> ภาพหลักฐานหน้าจอจากการเข้าเล่นระบบจริง</h5>
                        <img src={exploreResult.screenshot_url} alt="Playwright MCP Live Web Play Evidence" class="mcp-shot-img" />
                      </div>
                    {/if}
                  </div>

                  {#if exploreResult.ai_analysis}
                    <div class="ai-analysis-panel" style="margin-top: 16px; padding: 15px; background: rgba(30, 41, 59, 0.7); border-radius: 10px; border: 1px solid rgba(147, 197, 253, 0.2);">
                      <h5 class="ico-heading" style="margin: 0 0 8px 0; color: #93c5fd;"><QAIcon name="cpu" size={14} /> AI วิเคราะห์การทำงานของหน้าเว็บเทียบกับ Business ลูกค้า</h5>
                      <p style="margin: 0 0 8px 0; font-size: 13.5px; color: #e2e8f0;">{exploreResult.ai_analysis.system_overview}</p>
                      {#if exploreResult.ai_analysis.flow_play_summary}
                        <p style="margin: 0; font-size: 13px; color: #34d399;">✓ {exploreResult.ai_analysis.flow_play_summary}</p>
                      {/if}
                    </div>
                  {/if}
                </div>
              {/if}

              {#if exploreError}
                <div class="explore-error" transition:slide>
                  <p>{exploreError}</p>
                </div>
              {/if}
            </div>
          {/if}
          {/if}

          <div style="display: flex; gap: 12px; flex-wrap: wrap; margin-top: 18px; padding-top: 14px; border-top: 1px solid rgba(255, 255, 255, 0.08);">
            {#if exploreResult?.file_saved}
              <button
                type="button"
                class="btn-secondary-sm"
                on:click={() => (activePhase = 2)}
              >
                <QAIcon name="search" size={13} /> กลับไป Phase 2 เพื่อวิเคราะห์ใหม่โดยเทียบกับหน้าเว็บจริง
              </button>
            {/if}
            <button
              type="button"
              class="btn-next-phase"
              on:click={() => (activePhase = 4)}
            >
              ไป Phase 4 (สร้าง Playwright Script .spec.ts) →
            </button>
          </div>
        </div>
      {/if}

      <!-- ===================================================================== -->
      <!-- PHASE 4: MULTI-MODE PLAYWRIGHT SCRIPT GENERATION (.spec.ts POM)       -->
      <!-- ===================================================================== -->
      {#if activePhase === 'all' || activePhase === 4}
        <div class="glass-panel" id="qa-phase-panel-4">
          <div class="panel-header">
            <div class="header-left-cluster">
              <h3>Phase 4: สร้าง Automate Script มาตรฐาน Playwright TypeScript (Page Object Model)</h3>
              {#if generateResult}
                <span class="badge">✓ {generateResult.total_generated ?? ''}{generateResult.total_selected ? `/${generateResult.total_selected} test` : ''} ใน {generateResult.suites?.length || 0} ไฟล์</span>
              {/if}
            </div>
          </div>
          <p class="desc-text">
            สร้างสคริปต์ Playwright (`.spec.ts`) ครบทุก Test Case ที่เลือก แบ่งไฟล์ตามเมนู (ชุดละไม่เกิน 8 ข้อ) ทุกไฟล์ Login ผ่าน <code>spectra_auth.ts</code> ร่วมกัน และมี Tag <code>@tc_id</code> / <code>@req_code</code> โยงกลับไปที่ Test Case · กดสร้างใหม่จะ<strong>แทนที่ชุดเดิมทั้งหมด</strong> (ชุดเก่าย้ายไปเก็บสำรอง 3 รอบล่าสุด ไม่ลบทิ้ง)
          </p>

          <div class="gen-mode-bar">
            <label class="gen-radio">
              <input type="radio" bind:group={generationMode} value="testcase" />
              <span><QAIcon name="clipboard" size={13} /> สร้างจาก Test Case ระบบ ({selectedTestCasesList.length} ข้อ)</span>
            </label>
            <label class="gen-radio">
              <input type="radio" bind:group={generationMode} value="web_play" />
              <span><QAIcon name="globe" size={13} /> สร้างจากการเล่นเว็บจริงด้วย Playwright MCP ({exploreResult?.recorded_actions?.length || 0} Steps)</span>
            </label>
            <label class="gen-radio">
              <input type="radio" bind:group={generationMode} value="hybrid" />
              <span><QAIcon name="zap" size={13} /> สร้างแบบ Hybrid (ผสาน Test Case + เล่นเว็บจริง + ผัง Diagram)</span>
            </label>

            <button
              type="button"
              class="btn-primary-action"
              on:click={() => startTestGeneration()}
              disabled={isGenerating}
            >
              {#if isGenerating}
                <div class="spinner-small"></div> กำลังสร้าง {selectedTestCasesList.length} test (AI {scriptBatchCount(selectedTestCasesList)} ครั้ง)...
              {:else}
                <QAIcon name="rocket" size={14} /> สร้าง Playwright Automate Script (.spec.ts)
              {/if}
            </button>
          </div>

          <div class="pkg-box">
            <div class="pkg-head">
              <strong class="ico-inline"><QAIcon name="package" size={14} /> ดาวน์โหลดไปรันที่เครื่องอื่น</strong>
              <span class="p2-muted">ใช้สคริปต์ทั้งหมดของโปรเจกต์ที่สร้างไว้แล้ว · ไม่ใส่รหัสผ่านในแพ็กเกจ ผู้รันกรอกบัญชีทดสอบเองในไฟล์ <code>.env</code></span>
            </div>
            <div class="pkg-options">
              <div class="pkg-card pkg-main">
                <div class="pkg-title ico-inline"><QAIcon name="checkCircle" size={14} /> ชุดพร้อมรัน (Windows) — ไม่ต้องติดตั้งอะไร</div>
                <div class="pkg-desc">รวม Node.js, Playwright {bundleStatus?.playwright_version || ''} และ Chromium ไว้ในไฟล์เดียว (ประมาณ 150 MB) · แตกไฟล์ → ใส่บัญชีทดสอบใน <code>.env</code> → ดับเบิลคลิก <code>run-tests.bat</code> → ได้รายงาน HTML</div>
                {#if bundleStatus && !bundleStatus.available}
                  <div class="p4-warn">สร้างชุดนี้ไม่ได้: {bundleStatus.reasons.join(' / ')}</div>
                {/if}
                <button type="button" class="btn-primary-action" on:click={() => downloadPackage('full')}
                  disabled={!!packagingFlavour || (bundleStatus && !bundleStatus.available)}>
                  {#if packagingFlavour === 'full'}<div class="spinner-small"></div> กำลังรวมไฟล์...{:else}<QAIcon name="download" size={14} /> ดาวน์โหลดชุดพร้อมรัน (.zip){/if}
                </button>
              </div>
              <div class="pkg-card">
                <div class="pkg-title">ชุดแบบเบา — ติดตั้งให้อัตโนมัติครั้งแรก</div>
                <div class="pkg-desc">ไฟล์เล็ก ใช้ได้ทั้ง Windows / macOS / Linux แต่เครื่องต้องมี Node.js และต่ออินเทอร์เน็ตตอนรันครั้งแรก (<code>run-tests.bat</code> / <code>run-tests.sh</code>)</div>
                <button type="button" class="btn-secondary-sm" on:click={() => downloadPackage('lite')} disabled={!!packagingFlavour}>
                  {#if packagingFlavour === 'lite'}<div class="spinner-small"></div> กำลังเตรียม...{:else}<QAIcon name="download" size={13} /> ดาวน์โหลดชุดแบบเบา (.zip){/if}
                </button>
                <button type="button" class="btn-secondary-sm" on:click={downloadAllTests} disabled={!!packagingFlavour}>
                  เฉพาะไฟล์ .spec.ts
                </button>
              </div>
            </div>
          </div>

          {#if generateResult}
            <div class="align-result" transition:slide>
              {#if generateResult.total_selected}
                <div class="p4-summary">
                  <p>
                    <strong>สร้าง test ได้ {generateResult.total_generated}/{generateResult.total_selected} ข้อ</strong> ใน {generateResult.suites?.length || 0} ไฟล์
                    {#if generateResult.suites?.some(s => s.fixme_count)}
                      — มี {generateResult.suites.reduce((n, s) => n + (s.fixme_count || 0), 0)} test ที่ AI ทำเครื่องหมาย <code>test.fixme</code> (พึ่งระบบภายนอกหรือช่วงเวลา รันอัตโนมัติไม่ได้ — ส่วนข้อที่รอข้อมูลจริง ดูสถานะความพร้อมใน Phase 3)
                    {/if}
                  </p>
                  {#if generateResult.locator_source === 'test_case_text'}
                    <p class="p4-warn">Locator สร้างจากชื่อปุ่ม / ฟิลด์ / ข้อความใน Test Case ยังไม่ได้ตรวจกับหน้าเว็บจริง — รันครั้งแรกอาจต้องแก้ Locator บางจุด (ถ้าเล่นเว็บจริงใน Phase 3 ก่อน ระบบจะใช้ Locator ที่บันทึกได้)</p>
                  {/if}
                  {#if !savedAccount && !testAccountStatus?.username_set}
                    <p class="p2-muted">ก่อนรัน: ตั้งค่าบัญชีทดสอบใน <code>backend/.env</code> — <code>SPECTRA_TEST_BASE_URL</code>, <code>SPECTRA_TEST_USERNAME</code>, <code>SPECTRA_TEST_PASSWORD</code> (ถ้าไม่ตั้ง test จะถูก skip)</p>
                  {/if}
                  {#if generateResult.not_generated?.length}
                    <details class="p4-missing">
                      <summary>ยังสร้างไม่ได้ {generateResult.not_generated.length} ข้อ</summary>
                      <button type="button" class="btn-secondary-sm p4-retry" on:click={regenerateMissingScripts} disabled={isGenerating}>
                        <QAIcon name="refresh" size={13} /> สร้างใหม่เฉพาะ {generateResult.not_generated.length} ข้อนี้
                      </button>
                      <ul>
                        {#each generateResult.not_generated as m}
                          <li><span class="issue-req">{m.tc_id}</span> {m.reason}</li>
                        {/each}
                      </ul>
                    </details>
                  {/if}
                </div>
              {/if}
              {#if generateResult.suites}
                {@const suiteTcCount = new Set(generateResult.suites.flatMap(s => s.covered_test_cases || [])).size}
                {@const suiteTestCount = generateResult.suites.reduce((n, s) => n + (s.test_count || 0), 0)}
                <div class="suite-totals" aria-label="สรุปไฟล์สคริปต์">
                  <span><QAIcon name="folder" size={13} /> ทั้งหมด <strong>{generateResult.suites.length}</strong> ไฟล์</span>
                  <span><QAIcon name="flask" size={13} /> <strong>{suiteTcCount}</strong> Test Case</span>
                  {#if suiteTestCount !== suiteTcCount}<span><QAIcon name="play" size={12} /> <strong>{suiteTestCount}</strong> test ในสคริปต์</span>{/if}
                </div>
                <div class="suite-list">
                  {#each generateResult.suites as suite}
                    <button
                      type="button"
                      class="suite-card"
                      class:active={selectedTestSuite === suite}
                      aria-pressed={selectedTestSuite === suite}
                      on:click={() => (selectedTestSuite = suite)}
                    >
                      <div class="suite-header">
                        <strong class="suite-title">{suite.menu_name}</strong>
                        {#if isSuiteItemDirty(suite)}<span class="dirty-dot" title="ยังไม่ได้บันทึก">●</span>{/if}
                        <span class="test-count">{suite.test_count} Tests</span>
                      </div>
                      <div class="suite-meta">
                        <span class="suite-file" title={suite.file_name}>{suite.file_name}</span>
                      </div>
                      <div class="suite-mini-scores">
                        <span>{(suite.covered_test_cases || []).slice(0, 3).join(', ')}{(suite.covered_test_cases || []).length > 3 ? ' …' : ''}</span>
                        {#if suite.fixme_count}<span>fixme: <strong>{suite.fixme_count}</strong></span>{/if}
                      </div>
                    </button>
                  {/each}
                </div>

                {#if selectedTestSuite}
                  <div class="suite-editor-box">
                    <div class="suite-editor-toolbar">
                      <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap;">
                        <strong class="ico-inline" style="color: #f8fafc;"><QAIcon name="fileText" size={14} /> {selectedTestSuite.saved_path}</strong>
                        {#if isSuiteDirty}
                          <span class="dirty-badge">● ยังไม่บันทึก (Ctrl+S)</span>
                        {/if}
                        {#if selectedTestSuite.business_flow_summary}
                          <span style="color: #94a3b8; font-size: 12.5px;">— {selectedTestSuite.business_flow_summary}</span>
                        {/if}
                      </div>
                      <div style="display: flex; gap: 8px; flex-wrap: wrap;">
                        <button type="button" class="btn-secondary-sm" class:btn-dirty={isSuiteDirty} on:click={saveEditedSuiteCode} disabled={isSavingCode}>
                          {#if isSavingCode}
                            กำลังบันทึก...
                          {:else}
                            <QAIcon name="save" size={13} /> {isSuiteDirty ? 'บันทึกโค้ด (Ctrl+S)' : 'บันทึกการแก้ไขโค้ด'}
                          {/if}
                        </button>
                        <button
                          type="button"
                          class="btn-primary-action"
                          on:click={() => { activePhase = 5; startTestExecution(false); }}
                        >
                          <QAIcon name="play" size={14} /> รันสคริปต์นี้ & วัดผลความแม่นยำ →
                        </button>
                      </div>
                    </div>
                    <textarea
                      bind:value={selectedTestSuite.code}
                      on:keydown={handleCodeEditorKeydown}
                      rows="18"
                      aria-label="โค้ดสคริปต์ Playwright (.spec.ts)"
                      class="code-editor-textarea"
                      spellcheck="false"
                    ></textarea>
                  </div>
                {/if}
              {/if}
            </div>
          {/if}
          {#if generateError}
            <div class="explore-error" transition:slide>
              <p>{generateError}</p>
            </div>
          {/if}
        </div>
      {/if}

      <!-- ===================================================================== -->
      <!-- PHASE 5: TEST EXECUTION, SELF-HEALING & BUSINESS/FLOW ACCURACY AUDIT  -->
      <!-- ===================================================================== -->
      {#if activePhase === 'all' || activePhase === 5}
        <div class="glass-panel" id="qa-phase-panel-5" class:disabled={!generateResult}>
          <div class="panel-header">
            <div class="header-left-cluster">
              <h3>Phase 5: รันทดสอบ, ซ่อมแซมอัตโนมัติ (Self-Healing) & วัดผลความแม่นยำตาม Flow และ Business ลูกค้า</h3>
              {#if runTestVerdict === 'passed'}
                <span class="badge">✓ ผ่านจริงทุก test ({runTestCounts?.passed}/{runTestCounts?.total})</span>
              {:else if runTestVerdict === 'partial'}
                <span class="badge badge-warn">◐ ผ่านจริง {runTestCounts?.passed}/{runTestCounts?.total} — ที่เหลือไม่ได้รัน</span>
              {:else if runTestVerdict === 'not_run'}
                <span class="badge badge-warn"><QAIcon name="alertTriangle" size={12} /> ยังไม่ได้ตรวจกับระบบจริง — ถูกข้ามทั้ง {runTestCounts?.total || 0} test</span>
              {:else if runTestVerdict === 'failed'}
                <span class="badge badge-danger">✕ ล้มเหลว {runTestCounts?.failed} test (ซ่อมด้วย Self-Healing ได้)</span>
              {:else if runTestVerdict === 'error'}
                <span class="badge badge-danger">✕ รันสคริปต์ไม่สำเร็จ</span>
              {/if}
            </div>
          </div>
          <p class="desc-text">
            รันไฟล์ที่เลือกด้วย Playwright จริง ทีละ test ในหน้าต่างที่<strong>เห็นหน้าเว็บขณะรัน</strong> พร้อมบอกว่ามาจาก Test Case ข้อไหน, Error ตรงบรรทัดไหน และดาวน์โหลดรายงานได้ แล้วสรุป <strong>ผลรันราย test</strong> (ผ่าน / ล้มเหลว / ถูกข้าม) — คะแนน "ผ่านจริง" นับเฉพาะ test ที่ได้รันและผ่านบนระบบจริง ส่วนการตรวจ Assertion ด้วย AI เป็นการอ่านโค้ด ไม่ใช่ผลรัน
          </p>

          <div class="execution-action-bar">
            <button
              type="button"
              class="btn-primary-action"
              on:click={() => startTestExecution(false)}
              disabled={isRunningTest || !selectedTestSuite}
              title={selectedTestSuite ? `รัน ${selectedTestSuite.file_name}` : 'เลือกไฟล์ใน Phase 4 ก่อน'}
            >
              {#if isRunningTest}
                <div class="spinner-small"></div> กำลังรัน Playwright...
              {:else}
                <QAIcon name="play" size={14} /> รันไฟล์ที่เลือก & วัดผลความแม่นยำ
                {#if selectedTestSuite}<span class="run-one-file">({selectedTestSuite.file_name?.replace(/\.spec\.ts$/, '')})</span>{/if}
              {/if}
            </button>

            <label class="only-ready-toggle" title="ข้อที่ Test Data ยังไม่พร้อม (ดูใน Phase 3) จะถูกข้ามพร้อมเหตุผล แทนที่จะรันแล้วล้มเหลวเพราะข้อมูลตัวอย่าง">
              <input type="checkbox" bind:checked={onlyReady} disabled={isRunningTest} />
              <span>รันเฉพาะข้อที่ Test Data พร้อม</span>
              {#if readiness}<span class="only-ready-count"><span class="status-dot dot-ready" aria-hidden="true"></span> {readiness.counts?.ready || 0}/{Object.values(readiness.counts || {}).reduce((a, b) => a + b, 0)}</span>{/if}
            </label>

            <button
              type="button"
              class="btn-secondary-sm"
              on:click={() => startTestExecution(true)}
              disabled={isRunningTest || !generateResult?.suites?.length}
              title="รันทุกไฟล์ทีละ test พร้อมดูหน้าจอและออกรายงานรวม"
            >
              <QAIcon name="play" size={13} /> รันทุกไฟล์ ({generateResult?.suites?.length || 0} ไฟล์ · {suiteTotalTc || 0} Test Case)
            </button>

            <button
              type="button"
              class="btn-secondary-sm"
              on:click={() => startTestExecution(false, true)}
              disabled={isRunningTest || !selectedRun.tcIds.length}
              title={`รันเฉพาะ Test Case ที่ติ๊กเลือกไว้ใน Phase 3 (${selectedRun.picked} ข้อ) ที่มีสคริปต์แล้ว`
                + (selectedRun.picked > selectedRun.tcIds.length ? ` — อีก ${selectedRun.picked - selectedRun.tcIds.length} ข้อยังไม่มีสคริปต์` : '')}
            >
              <QAIcon name="play" size={13} /> รันเฉพาะข้อที่เลือก ({selectedRun.files.length} ไฟล์ · {selectedRun.tcIds.length} Test Case)
            </button>

            {#if pausedRun}
              <button type="button" class="btn-secondary-sm btn-resume-run" on:click={resumePausedRun} disabled={isRunningTest}
                title="รอบที่พักไว้ {pausedRun.paused_at ? new Date(pausedRun.paused_at).toLocaleString('th-TH') : ''}: รันแล้ว {pausedRun.done} test — รันข้อที่เหลือต่อ ผลรวมเป็นรอบเดียวกัน">
                ▶ รันต่อจากที่พักไว้ (เหลือ {pausedRun.remaining} test)
              </button>
            {/if}

            <button type="button" class="btn-secondary-sm" on:click={() => (showRunHistory = true)}
              disabled={!($selectedProjectStore?.id || $selectedProjectStore?.project_id)} title="ผลการรัน Phase 5 รอบก่อน ๆ ที่บันทึกไว้ในระบบ">
              <QAIcon name="history" size={13} /> ประวัติการรัน
            </button>

            <button type="button" class="btn-secondary-sm" on:click={() => (showMcpConnect = true)}
              title="เชื่อม Claude / Cursor ผ่าน MCP ให้ AI หา Test Data รัน และแก้สคริปต์จนผ่าน">
              <McpLogo size={14} /> ให้ AI รันจนผ่าน (MCP)
            </button>

            <button
              type="button"
              class="btn-secondary-sm"
              on:click={runStandaloneAccuracyEvaluation}
              title="ไฟล์ที่เลือกใน Phase 4: % test ที่ผ่านจริงจากการรันล่าสุด, AI อ่านโค้ดว่า Assertion ตรง Expected Result หรือไม่, และความทนทานของ Locator — ควรกดหลังรันไฟล์นี้แล้ว"
              disabled={isEvaluatingAccuracy || !generateResult}
            >
              {#if isEvaluatingAccuracy}
                <div class="spinner-small"></div> กำลังตรวจคุณภาพสคริปต์...
              {:else}
                <QAIcon name="barChart" size={13} /> ตรวจคุณภาพสคริปต์ไฟล์นี้ (ผลรัน · Assertion · Locator)
              {/if}
            </button>

            {#if runTestSuccess === false && runTestOutput}
              <button
                type="button"
                class="btn-heal-action"
                on:click={startSelfHealing}
                disabled={isHealing}
              >
                {#if isHealing}
                  <div class="spinner-small"></div> กำลังซ่อมแซมโค้ดอัตโนมัติ...
                {:else}
                  <QAIcon name="wrench" size={13} /> ซ่อมแซมสคริปต์ด้วย Agent 5 (Self-Healing & Auto-Save)
                {/if}
              </button>
            {/if}
          </div>

          <!-- BUSINESS & FLOW ACCURACY SCORECARD -->
          {#if accuracyReport}
            <div class="accuracy-scorecard" transition:slide>
              <div class="scorecard-header">
                <div>
                  <h4 class="ico-heading"><QAIcon name="barChart" size={15} /> รายงานผลการรันและความแม่นยำของสคริปต์ — {accuracyReport.verdict_label || accuracyReport.verdict_status}</h4>
                  <p>{accuracyReport.summary}</p>
                </div>
                <div class="scorecard-actions">
                  <button type="button" class="btn-doc-handoff" on:click={() => sendStrategyOrReportToDocCreation('accuracy')}>
                    <QAIcon name="fileText" size={13} /> ส่งผลวัดความแม่นยำไปสร้างรายงานใน QA Doc Creation
                  </button>
                </div>
              </div>

              <!-- 4 gauges: two from the real run, two read from the code -->
              <div class="accuracy-metrics-grid">
                <div class="acc-gauge-card primary">
                  <span class="acc-label"><QAIcon name="target" size={13} /> ผ่านจริงบนระบบ</span>
                  <span class="acc-score">{fmtPct(accuracyReport.overall_accuracy_score)}</span>
                  <div class="acc-bar"><div class="acc-fill" style="width: {barPct(accuracyReport.overall_accuracy_score)}%;"></div></div>
                  <span class="acc-sub">{accuracyReport.execution ? runCountsText(accuracyReport.execution) : accuracyReport.verdict_label}</span>
                </div>

                <div class="acc-gauge-card">
                  <span class="acc-label"><QAIcon name="play" size={13} /> ได้รันจริง</span>
                  <span class="acc-score">{fmtPct(accuracyReport.coverage_score)}</span>
                  <div class="acc-bar"><div class="acc-fill" style="width: {barPct(accuracyReport.coverage_score)}%;"></div></div>
                  <span class="acc-sub">test ที่ถูกข้ามหรือ fixme นับว่ายังไม่ได้ตรวจ</span>
                </div>

                <div class="acc-gauge-card">
                  <span class="acc-label"><QAIcon name="briefcase" size={13} /> Assertion ตรง Expected Result</span>
                  <span class="acc-score">{fmtPct(accuracyReport.business_compliance_score)}</span>
                  <div class="acc-bar"><div class="acc-fill" style="width: {barPct(accuracyReport.business_compliance_score)}%;"></div></div>
                  <span class="acc-sub">
                    {accuracyReport.business_compliance_score === null || accuracyReport.business_compliance_score === undefined
                      ? 'ยังไม่ได้ตรวจ (ไม่เรียก AI เมื่อไม่มี test ที่รันได้)'
                      : `AI อ่านโค้ด ${accuracyReport.assertions_reviewed || 0} test · ไม่ใช่ผลรัน`}
                  </span>
                </div>

                <div class="acc-gauge-card">
                  <span class="acc-label"><QAIcon name="shield" size={13} /> Locator แบบ getBy*</span>
                  <span class="acc-score">{fmtPct(accuracyReport.locator_resilience_score)}</span>
                  <div class="acc-bar"><div class="acc-fill" style="width: {barPct(accuracyReport.locator_resilience_score)}%;"></div></div>
                  <span class="acc-sub">
                    {accuracyReport.locators ? `getBy* ${accuracyReport.locators.semantic} · CSS ${accuracyReport.locators.css} (นับจากโค้ด ไม่ได้ตรวจกับหน้าเว็บ)` : 'นับจากโค้ด'}
                  </span>
                </div>
              </div>
              {#if accuracyReport.score_basis}
                <p class="acc-basis">ที่มาของตัวเลข: {accuracyReport.score_basis}</p>
              {/if}

              {#if accuracyReport.traceability_matrix && accuracyReport.traceability_matrix.length > 0}
                <div class="trace-matrix-section">
                  <h5 class="ico-heading"><QAIcon name="link" size={14} /> ผลรายข้อ (Test Case ↔ ผลรันจริง ↔ Assertion ในสคริปต์)</h5>
                  <div class="trace-table-wrap">
                    <table class="trace-table">
                      <thead>
                        <tr>
                          <th>TC / Req ID</th>
                          <th>กรณีทดสอบ</th>
                          <th>ผลที่คาดหวัง (Expected Result)</th>
                          <th>Assertion ในสคริปต์</th>
                          <th>ผลรันจริง</th>
                          <th>Assertion ตรง Expected?</th>
                        </tr>
                      </thead>
                      <tbody>
                        {#each accuracyReport.traceability_matrix as row}
                          {@const pill = RUN_PILL[row.execution_status] || (row.flow_matched ? RUN_PILL.passed : RUN_PILL.unknown)}
                          <tr>
                            <td>
                              <span class="tc-id-badge">{row.tc_id}</span>
                              {#if row.req_code}<span class="req-code">{row.req_code}</span>{/if}
                            </td>
                            <td><strong>{row.scenario_title}</strong></td>
                            <td>{row.business_expectation}</td>
                            <td>{#if row.script_assertion}<code class="inline-code">{row.script_assertion}</code>{:else}<span class="muted-dash">—</span>{/if}</td>
                            <td>
                              <span class="run-pill {pill.cls}">{pill.text}</span>
                              {#if row.execution_reason}<div class="run-reason">{row.execution_reason}</div>{/if}
                            </td>
                            <td>
                              {#if row.business_matched === true}
                                <span class="match-pill ok">✓ ตรง</span>
                              {:else if row.business_matched === false}
                                <span class="match-pill">✕ ไม่ตรง</span>
                              {:else}
                                <span class="muted-dash">ยังไม่ได้ตรวจ</span>
                              {/if}
                              {#if row.remark}<div class="run-reason">{row.remark}</div>{/if}
                            </td>
                          </tr>
                        {/each}
                      </tbody>
                    </table>
                  </div>
                </div>
              {/if}

              <!-- Improvement Recommendations -->
              {#if accuracyReport.improvement_recommendations && accuracyReport.improvement_recommendations.length > 0}
                <div class="acc-recommendations">
                  <strong class="ico-inline"><QAIcon name="lightbulb" size={14} /> ข้อเสนอแนะเพื่อยกระดับความแม่นยำของ Automate Test:</strong>
                  <ul>
                    {#each accuracyReport.improvement_recommendations as rec}
                      <li>{rec}</li>
                    {/each}
                  </ul>
                </div>
              {/if}
            </div>
          {/if}

          {#if runTestOutput}
            <div class="align-result" transition:slide>
              <h4>ผลลัพธ์การรันสคริปต์ (Playwright Runner Console Output)</h4>
              <div class="code-preview-container" style={runTestVerdict === 'passed' ? 'border-color: rgba(16, 185, 129, 0.45);' : (runTestVerdict === 'failed' || runTestVerdict === 'error' ? 'border-color: rgba(239, 68, 68, 0.45);' : 'border-color: rgba(245, 158, 11, 0.45);')}>
                <pre class="code-preview"><code>{runTestOutput}</code></pre>
              </div>
            </div>
          {/if}
          {#if runTestError}
            <div class="explore-error" transition:slide>
              <p>{runTestError}</p>
            </div>
          {/if}

          {#if healResult}
            <div class="align-result" transition:slide style="margin-top: 16px; border: 1px solid rgba(245, 158, 11, 0.4);">
              <h4 class="ico-heading"><QAIcon name="sparkles" size={15} /> Self-Healing สำเร็จ! อัปเดตและบันทึกสคริปต์ลงไฟล์เรียบร้อยแล้ว</h4>
              <p><strong>สาเหตุที่ตรวจพบ (Analysis):</strong> {healResult.analysis}</p>
              <p><strong>สิ่งที่แก้ไข (Fix Applied):</strong> {healResult.fix_explanation}</p>
            </div>
          {/if}
          {#if healError}
            <div class="explore-error" transition:slide>
              <p>{healError}</p>
            </div>
          {/if}
        </div>
      {/if}
    {/if}
  </div>
</div>

{#if liveRun}
  <LiveRunModal
    projectId={$selectedProjectStore?.id || $selectedProjectStore?.project_id}
    projectName={$selectedProjectStore?.project_code || $selectedProjectStore?.name || ''}
    files={liveRun.files}
    allFiles={liveRun.allFiles}
    onlyReady={liveRun.onlyReady}
    tcIds={liveRun.tcIds || null}
    title={liveRun.title}
    resumeJobId={liveRun.resumeJobId || null}
    on:rerun={(e) => rerunTestCase(e.detail, true)}
    on:done={onLiveRunDone}
    on:paused={() => { isRunningTest = false; loadPausedRun(pausedPid); }}
    on:resumed={() => { isRunningTest = true; pausedRun = null; }}
    on:close={onLiveRunClose}
  />
{/if}
{#if showMcpConnect}
  <McpConnectModal projectId={$selectedProjectStore?.id || $selectedProjectStore?.project_id || ''}
    projectName={$selectedProjectStore?.name || $selectedProjectStore?.project_name || ''}
    on:close={() => (showMcpConnect = false)} />
{/if}

{#if showRunHistory}
  <RunHistoryModal
    projectId={$selectedProjectStore?.id || $selectedProjectStore?.project_id}
    projectName={$selectedProjectStore?.project_code || $selectedProjectStore?.name || ''}
    on:close={() => (showRunHistory = false)}
    on:rerun={(e) => rerunTestCase(e.detail)}
    on:resume={(e) => {
      if (isRunningTest) { toast('มีการรันกำลังทำงานอยู่ — รอให้จบหรือพักก่อน', 'warning'); return; }
      showRunHistory = false;
      isRunningTest = true;
      liveRun = { files: e.detail.files, allFiles: false, onlyReady, resumeJobId: e.detail.jobId, title: 'รันต่อจากที่พักไว้' };
    }}
  />
{/if}

<LoadingModal
  tracker={menuLoader}
  title="กำลังโหลด QA Test Automation"
/>

<style>
  .account-saved-line { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 12px; color: #94a3b8; margin: 6px 0 2px; }
  .account-saved-line b { color: #e2e8f0; }
  .tdp-link-inline { background: none; border: none; color: #fca5a5; cursor: pointer; font-size: 12px; text-decoration: underline; padding: 0; }

  .tc-run-data { margin-top: 8px; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: var(--radius-sm, 8px); padding: 6px 10px; font-size: 12.5px; background: rgba(10, 11, 18, 0.65); }
  .tc-run-data summary { cursor: pointer; color: #e2e8f0; font-weight: 600; display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
  .rd-src { margin-left: 4px; font-weight: 400; color: var(--text-dim, #8494aa); font-size: 11.5px; font-family: Consolas, monospace; }
  .rd-summary-meta { font-size: 11.5px; font-weight: 500; font-family: var(--font-en, 'Outfit', sans-serif); color: var(--text-muted, #94a3b8); background: rgba(255, 255, 255, 0.05); border-radius: 20px; padding: 1px 8px; }
  .rd-summary-warn { font-size: 11px; font-weight: 600; color: #fcd34d; background: rgba(245, 158, 11, 0.14); border: 1px solid rgba(245, 158, 11, 0.35); border-radius: 20px; padding: 1px 8px; }
  .rd-grid { display: grid; grid-template-columns: 88px 1fr; gap: 6px 10px; margin-top: 8px; align-items: start; }
  .rd-label { color: #94a3b8; }
  .rd-path { color: #a5b4fc; }
  .rd-dim, .rd-empty { color: var(--text-dim, #8494aa); }
  .rd-ok { color: #4ade80; } .rd-bad { color: #fca5a5; }
  .rd-warn { color: #fde68a; margin-top: 6px; }
  .rd-inputs, .rd-checks { display: flex; flex-wrap: wrap; gap: 6px; }
  .rd-input { background: rgba(34, 197, 94, 0.08); border: 1px solid rgba(34, 197, 94, 0.25); border-radius: 6px; padding: 2px 8px; }
  .rd-input.bad { background: rgba(239, 68, 68, 0.08); border-color: rgba(239, 68, 68, 0.35); }
  .rd-input code { color: #bbf7d0; }
  .rd-tag { margin-left: 4px; font-size: 10.5px; color: #94a3b8; }
  .rd-check { background: rgba(99, 102, 241, 0.12); border-radius: 6px; padding: 2px 8px; color: #e0e7ff; }
  .rd-check i { font-style: normal; color: #94a3b8; font-size: 11px; margin-right: 3px; }

  .readiness-bar { display: flex; align-items: center; flex-wrap: wrap; gap: 6px; margin: 10px 0 4px; font-size: 12.5px; }
  .readiness-title { color: #94a3b8; margin-right: 4px; }
  .ready-chip { display: inline-flex; align-items: center; gap: 5px; background: rgba(148, 163, 184, 0.1); border: 1px solid rgba(148, 163, 184, 0.25); color: #cbd5e1; border-radius: 20px; padding: 3px 10px; cursor: pointer; font-size: 12px; }
  .ready-chip b { margin-left: 2px; }
  .ready-chip.active { border-color: rgba(99, 102, 241, 0.8); background: rgba(99, 102, 241, 0.22); color: #fff; }
  .ready-sugg-dot { margin-left: 6px; background: #f59e0b; color: #111827; border-radius: 99px; padding: 0 6px; font-size: 11px; font-weight: 700; }
  .tc-ready-badge { display: inline-flex; align-items: center; gap: 5px; font-size: 11px; font-family: var(--font-en, 'Outfit', sans-serif); padding: 2px 8px; border-radius: 20px; background: rgba(148, 163, 184, 0.15); white-space: nowrap; }
  .tc-ready-badge.chip-ready { color: #4ade80; } .tc-ready-badge.chip-needs_data { color: #fbbf24; }
  .tc-ready-badge.chip-needs_file { color: #fb923c; } .tc-ready-badge.chip-needs_account { color: #f87171; }
  .tc-ready-row { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; margin-top: 8px; padding: 6px 10px; border-radius: var(--radius-sm, 8px); font-size: 12.5px; background: rgba(18, 20, 28, 0.72); border: 1px solid rgba(255, 255, 255, 0.12); }
  .tc-ready-row.chip-ready { border-color: rgba(34, 197, 94, 0.35); background: rgba(34, 197, 94, 0.06); }
  .tc-ready-row.chip-needs_data { border-color: rgba(245, 158, 11, 0.35); background: rgba(245, 158, 11, 0.06); }
  .tc-ready-row.chip-needs_file { border-color: rgba(251, 146, 60, 0.35); background: rgba(251, 146, 60, 0.06); }
  .tc-ready-row.chip-needs_account { border-color: rgba(239, 68, 68, 0.35); background: rgba(239, 68, 68, 0.06); }
  .tc-ready-reason { display: inline-flex; align-items: center; gap: 6px; flex: 1; min-width: 200px; color: #cbd5e1; }
  .tc-ready-missing { display: block; margin-top: 2px; color: #fbbf24; font-weight: 500; }
  .tc-ready-sugg { color: #bbf7d0; }
  .tc-ready-select { background: #0a0b12; color: #e2e8f0; border: 1px solid rgba(255, 255, 255, 0.14); border-radius: var(--radius-sm, 8px); padding: 3px 6px; font-size: 12px; }
  .run-one-file { font-weight: 500; opacity: 0.85; font-size: 0.92em; }
  .only-ready-toggle { display: inline-flex; align-items: center; gap: 6px; font-size: 13px; color: #cbd5e1; cursor: pointer; }
  .only-ready-count { display: inline-flex; align-items: center; gap: 5px; color: #4ade80; font-size: 12px; }

  .ico-heading,
  .ico-inline {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
  }

  .status-dot {
    display: inline-block;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    flex-shrink: 0;
  }
  .status-dot.dot-ready { background: #34d399; }
  .status-dot.dot-needs_data { background: #fbbf24; }
  .status-dot.dot-needs_file { background: #fb923c; }
  .status-dot.dot-needs_account { background: #f87171; }
  .status-dot.dot-muted { background: var(--text-dim, #8494aa); }

  .qa-automate-wrapper {
    width: 100%;
    height: 100%;
    overflow-y: auto;
    overflow-x: hidden;
  }

  .qa-automate-container {
    max-width: 100%;
    width: 100%;
    margin: 0;
    padding: 18px 24px 36px;
    box-sizing: border-box;
    display: flex;
    flex-direction: column;
    gap: 18px;
    color: var(--text-main);
  }

  .top-command-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
  }

  .btn-back {
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 8px;
    padding: 7px 14px;
    color: #cbd5e1;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 8px;
    font-size: 13px;
    transition: all 0.2s ease;
  }

  .btn-back:hover {
    background: rgba(255, 255, 255, 0.08);
    color: #ffffff;
  }

  .mcp-status-cluster {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }

  .mcp-live-pill {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    min-height: 34px;
    padding: 4px 12px;
    background: rgba(16, 185, 129, 0.12);
    border: 1px solid rgba(16, 185, 129, 0.35);
    border-radius: 20px;
    font-family: var(--font-en, 'Outfit', sans-serif);
    font-size: 12.5px;
    color: #34d399;
    font-weight: 600;
  }

  .pulse-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #10b981;
    flex-shrink: 0;
  }

  .pulse-dot.busy {
    box-shadow: 0 0 8px #10b981;
    animation: qa-dot-pulse 1.2s ease-in-out infinite;
  }

  @keyframes qa-dot-pulse {
    0%, 100% { opacity: 1; transform: scale(1); }
    50% { opacity: 0.45; transform: scale(0.82); }
  }

  .mcp-tag {
    background: rgba(10, 11, 18, 0.75);
    padding: 2px 8px;
    border-radius: 20px;
    color: #a7f3d0;
    font-family: monospace;
    font-size: 11.5px;
  }

  .mcp-browser-select {
    height: 34px;
    background-color: rgba(18, 20, 28, 0.85);
    border: 1px solid rgba(168, 85, 247, 0.35);
    color: #e2e8f0;
    padding: 0 28px 0 10px;
    border-radius: var(--radius-md, 12px);
    font-size: 12.5px;
    cursor: pointer;
  }

  .btn-mcp-config {
    min-height: 34px;
    background: rgba(99, 102, 241, 0.14);
    border: 1px solid rgba(99, 102, 241, 0.35);
    color: #c7d2fe;
    padding: 0 12px;
    border-radius: 8px;
    font-size: 12.5px;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    cursor: pointer;
    transition: all 0.2s ease;
  }

  .btn-mcp-config:hover {
    background: rgba(99, 102, 241, 0.25);
    color: #ffffff;
  }

  .header-title-row {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 16px;
    flex-wrap: wrap;
  }

  h2 {
    font-size: 24px;
    font-weight: 700;
    margin: 0;
    color: var(--text-main);
  }

  .subtitle {
    color: var(--text-muted);
    font-size: 13.5px;
    margin: 4px 0 0;
  }

  .active-project-badge {
    padding: 7px 14px;
    background: rgba(139, 92, 246, 0.12);
    border-radius: 999px;
    border: 1px solid rgba(139, 92, 246, 0.35);
    font-size: 13px;
    color: #cbd5e1;
    white-space: nowrap;
    max-width: 100%;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .active-project-badge strong {
    color: #c4b5fd;
  }

  /* MCP Drawer */
  .mcp-drawer-card {
    margin-top: 14px;
    padding: 16px;
    background: rgba(18, 20, 28, 0.78);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: var(--radius-md, 12px);
  }

  .mcp-drawer-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
    margin-bottom: 12px;
  }

  .mcp-drawer-header h4 {
    margin: 0;
    font-size: 15px;
    color: #38bdf8;
  }

  .mcp-drawer-header p {
    margin: 3px 0 0;
    font-size: 12.5px;
    color: #94a3b8;
  }

  .mcp-sse-banner {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    flex-wrap: wrap;
    padding: 8px 12px;
    margin-bottom: 12px;
    border-radius: var(--radius-sm, 8px);
    background: rgba(56, 189, 248, 0.08);
    border: 1px solid rgba(56, 189, 248, 0.28);
    font-size: 12.5px;
    color: #cbd5e1;
  }

  .mcp-tools-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr));
    gap: 10px;
  }

  .mcp-tool-chip {
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.08);
    padding: 10px 12px;
    border-radius: 8px;
    display: flex;
    flex-direction: column;
    gap: 4px;
    min-width: 0;
  }

  .mcp-tool-chip code {
    color: #34d399;
    font-size: 12px;
    font-weight: 600;
    overflow-wrap: anywhere;
  }

  .mcp-tool-chip span {
    color: #cbd5e1;
    font-size: 12px;
  }

  /* Cross-Agent Ecosystem Bar */
  .ecosystem-hub-bar {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(240px, 100%), 1fr));
    gap: 12px;
    margin-top: 14px;
  }

  .eco-card {
    background: rgba(18, 20, 28, 0.62);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: var(--radius-md, 12px);
    padding: 12px 14px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 8px;
  }

  .eco-card.linked {
    border-color: rgba(16, 185, 129, 0.3);
  }

  .eco-card-top {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .eco-name {
    font-size: 13.5px;
    font-weight: 600;
    color: #f1f5f9;
    flex: 1;
  }

  .eco-status-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--text-dim, #8494aa);
  }

  .eco-status-dot.on {
    background: #10b981;
    box-shadow: 0 0 6px #10b981;
  }

  .eco-metric {
    font-size: 12px;
    color: #94a3b8;
    font-variant-numeric: tabular-nums;
  }

  .eco-btn-group {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
  }

  .eco-link-btn {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.1);
    color: #cbd5e1;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 11.5px;
    cursor: pointer;
    align-self: flex-start;
    transition: all 0.18s ease;
  }

  .eco-link-btn:hover {
    background: rgba(99, 102, 241, 0.2);
    border-color: rgba(99, 102, 241, 0.45);
    color: #ffffff;
  }

  /* Phase Stepper */
  .phase-stepper {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    padding: 8px;
    background: var(--glass-bg);
    border: 1px solid var(--glass-border);
    border-radius: 12px;
  }

  .phase-step-btn {
    flex: 1 1 auto;
    min-width: 140px;
    padding: 9px 12px;
    border-radius: 8px;
    border: 1px solid transparent;
    background: transparent;
    color: var(--text-muted);
    font-size: 12.5px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.2s ease;
    text-align: center;
  }

  .phase-step-btn:hover {
    color: var(--text-main);
    background: rgba(255, 255, 255, 0.04);
  }

  .phase-step-btn.done {
    color: #34d399;
    border-color: rgba(16, 185, 129, 0.25);
  }

  .phase-step-btn.active {
    color: #ffffff;
    background: rgba(99, 102, 241, 0.22);
    border-color: rgba(99, 102, 241, 0.5);
  }

  .glass-panel {
    background: var(--glass-bg);
    border: 1px solid var(--glass-border);
    border-radius: var(--radius-lg, 20px);
    padding: 22px;
    backdrop-filter: var(--glass-blur);
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.37);
  }

  .glass-panel.disabled {
    opacity: 0.6;
  }

  .panel-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    margin-bottom: 8px;
  }

  .header-left-cluster,
  .header-actions-cluster {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }

  .panel-header h3 {
    margin: 0;
    font-size: 18.5px;
    color: #f1f5f9;
  }

  .badge {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    background: rgba(16, 185, 129, 0.18);
    color: #34d399;
    padding: 4px 12px;
    border-radius: 20px;
    font-family: var(--font-en, 'Outfit', sans-serif);
    font-size: 12px;
    font-weight: 600;
    border: 1px solid rgba(16, 185, 129, 0.35);
  }

  .badge-cyan {
    background: rgba(6, 182, 212, 0.16);
    color: #22d3ee;
    border-color: rgba(6, 182, 212, 0.35);
  }

  .badge-danger {
    background: rgba(239, 68, 68, 0.18);
    color: #f87171;
    border-color: rgba(239, 68, 68, 0.4);
  }
  .badge-warn {
    background: rgba(245, 158, 11, 0.16);
    color: #fbbf24;
    border-color: rgba(245, 158, 11, 0.4);
  }

  .desc-text {
    color: var(--text-muted);
    font-size: 13.5px;
    margin: 0 0 18px;
    line-height: 1.55;
  }

  /* Strategy Planner Box */
  .strategy-planner-box {
    background: rgba(18, 20, 28, 0.65);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: var(--radius-md, 12px);
    padding: 18px;
  }

  .strategy-box-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
    flex-wrap: wrap;
  }

  .strategy-box-top h4 {
    margin: 0;
    font-size: 16px;
    color: #c4b5fd;
  }

  .strategy-box-top p {
    margin: 4px 0 0;
    font-size: 12.5px;
    color: #94a3b8;
  }

  .strategy-controls {
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
    flex: 1;
    min-width: 0;
    justify-content: flex-end;
  }

  .strategy-focus-input {
    flex: 1;
    min-width: min(220px, 100%);
    background: rgba(10, 11, 18, 0.8);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: var(--radius-md, 12px);
    padding: 9px 12px;
    color: var(--text-main, #f8fafc);
    font-size: 13px;
  }

  .btn-primary-action {
    background: linear-gradient(135deg, var(--primary, #6366f1), var(--secondary, #a855f7));
    border: none;
    min-height: 36px;
    padding: 8px 18px;
    border-radius: var(--radius-md, 12px);
    color: #ffffff;
    font-weight: 600;
    font-size: 13px;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    box-shadow: 0 4px 15px rgba(99, 102, 241, 0.3);
    transition: transform 0.18s ease, box-shadow 0.18s ease, filter 0.18s ease;
    white-space: nowrap;
  }

  .btn-primary-action:hover:not(:disabled) {
    transform: translateY(-1px);
    box-shadow: 0 8px 25px rgba(99, 102, 241, 0.5);
  }

  .btn-primary-action:disabled {
    opacity: 0.5;
    cursor: not-allowed;
    box-shadow: none;
  }

  @media (prefers-reduced-motion: reduce) {
    .btn-primary-action:hover:not(:disabled) {
      transform: none;
    }
  }

  .btn-secondary-sm {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.12);
    color: #e2e8f0;
    min-height: 36px;
    padding: 7px 13px;
    border-radius: var(--radius-md, 12px);
    font-size: 12.5px;
    font-weight: 500;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    transition: background 0.18s ease, border-color 0.18s ease;
  }

  .btn-secondary-sm:hover:not(:disabled) {
    background: rgba(255, 255, 255, 0.1);
  }

  .btn-secondary-sm.btn-dirty {
    border-color: rgba(245, 158, 11, 0.65);
    background: rgba(245, 158, 11, 0.14);
    color: #fde68a;
  }

  .strategy-dashboard {
    margin-top: 16px;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }

  .exec-summary-banner {
    background: rgba(99, 102, 241, 0.1);
    border: 1px solid rgba(99, 102, 241, 0.3);
    border-radius: 10px;
    padding: 14px 16px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 14px;
    flex-wrap: wrap;
  }

  .exec-summary-text strong {
    color: #a5b4fc;
    font-size: 13.5px;
  }

  .exec-summary-text p {
    margin: 4px 0 0;
    color: #e2e8f0;
    font-size: 13px;
    line-height: 1.5;
  }

  .exec-summary-actions {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
  }

  .btn-doc-handoff {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(245, 158, 11, 0.16);
    border: 1px solid rgba(245, 158, 11, 0.4);
    color: #fcd34d;
    padding: 8px 12px;
    border-radius: 8px;
    font-size: 12.5px;
    font-weight: 600;
    cursor: pointer;
  }

  .btn-next-phase {
    background: rgba(16, 185, 129, 0.2);
    border: 1px solid rgba(16, 185, 129, 0.45);
    color: #6ee7b7;
    padding: 8px 14px;
    border-radius: 8px;
    font-size: 12.5px;
    font-weight: 600;
    cursor: pointer;
  }

  .strategy-kpi-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(210px, 100%), 1fr));
    gap: 12px;
  }

  .strat-kpi-card {
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px;
    padding: 12px 14px;
    display: flex;
    flex-direction: column;
    gap: 4px;
    text-align: left;
    cursor: pointer;
    color: inherit;
  }

  .strat-kpi-card.must {
    border-color: rgba(16, 185, 129, 0.35);
    background: rgba(16, 185, 129, 0.05);
  }

  .strat-kpi-card.selective {
    border-color: rgba(245, 158, 11, 0.35);
    background: rgba(245, 158, 11, 0.05);
  }

  .strat-kpi-card.manual {
    border-color: rgba(148, 163, 184, 0.25);
    background: rgba(148, 163, 184, 0.04);
  }

  .strat-kpi-card.roi {
    border-color: rgba(56, 189, 248, 0.35);
    background: rgba(56, 189, 248, 0.05);
    cursor: default;
  }

  .strat-kpi-card.active {
    background: rgba(99, 102, 241, 0.16);
    border-color: rgba(99, 102, 241, 0.5);
  }

  .kpi-title {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 12px;
    color: #cbd5e1;
    font-weight: 600;
  }

  .kpi-num {
    font-family: var(--font-en, 'Outfit', sans-serif);
    font-size: 20px;
    font-weight: 700;
    color: #f8fafc;
    font-variant-numeric: tabular-nums;
  }

  .kpi-sub {
    font-size: 11.5px;
    color: #94a3b8;
  }

  .roadmap-section h5,
  .eval-list-header h5 {
    margin: 0 0 10px;
    font-size: 14px;
    color: #e2e8f0;
  }

  .roadmap-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(250px, 100%), 1fr));
    gap: 12px;
  }

  .roadmap-card {
    background: rgba(255, 255, 255, 0.025);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px;
    padding: 12px 14px;
  }

  .roadmap-header {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 6px;
  }

  .phase-pill {
    background: rgba(56, 189, 248, 0.16);
    color: #38bdf8;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 600;
  }

  .roadmap-goal {
    margin: 0 0 8px;
    font-size: 12.5px;
    color: #cbd5e1;
  }

  .roadmap-meta {
    display: flex;
    flex-direction: column;
    gap: 3px;
    font-size: 11.5px;
    color: #94a3b8;
  }

  .eval-list-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
  }

  .filter-pills {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
  }

  .pill-btn {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.1);
    color: #cbd5e1;
    padding: 5px 10px;
    border-radius: 999px;
    font-size: 12px;
    cursor: pointer;
  }

  .pill-btn.active {
    background: rgba(99, 102, 241, 0.25);
    border-color: rgba(99, 102, 241, 0.55);
    color: #ffffff;
  }

  .eval-cards-list {
    display: flex;
    flex-direction: column;
    gap: 12px;
    max-height: 520px;
    overflow-y: auto;
    padding-right: 4px;
  }

  .eval-item-card {
    background: rgba(18, 20, 28, 0.72);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: var(--radius-md, 12px);
    padding: 14px;
  }

  .eval-item-card.decision-must_automate {
    border-color: rgba(16, 185, 129, 0.3);
    background: rgba(18, 20, 28, 0.78);
  }

  .eval-item-card.decision-selective {
    border-color: rgba(245, 158, 11, 0.3);
    background: rgba(18, 20, 28, 0.78);
  }

  .eval-item-card.decision-manual_only {
    border-color: rgba(255, 255, 255, 0.08);
    opacity: 0.9;
  }

  .eval-item-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
    margin-bottom: 8px;
  }

  .eval-checkbox-label {
    display: flex;
    align-items: center;
    gap: 8px;
    cursor: pointer;
    font-size: 14px;
    color: #f8fafc;
  }

  .eval-badges {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
  }

  .priority-tag {
    padding: 2px 8px;
    border-radius: var(--radius-sm, 8px);
    font-family: var(--font-en, 'Outfit', sans-serif);
    font-size: 11.5px;
    font-weight: 700;
    background: rgba(239, 68, 68, 0.2);
    color: #fca5a5;
  }

  .priority-tag.prio-p1 {
    background: rgba(245, 158, 11, 0.2);
    color: #fcd34d;
  }

  .priority-tag.prio-p2,
  .priority-tag.prio-p3 {
    background: rgba(148, 163, 184, 0.2);
    color: #cbd5e1;
  }

  .heuristic-tag {
    background: rgba(251, 191, 36, 0.16);
    color: #fcd34d;
    padding: 2px 8px;
    border-radius: 6px;
    font-size: 0.75rem;
    font-weight: 600;
  }

  .roi-tag {
    background: rgba(56, 189, 248, 0.16);
    color: #7dd3fc;
    padding: 2px 8px;
    border-radius: var(--radius-sm, 8px);
    font-family: var(--font-en, 'Outfit', sans-serif);
    font-size: 11.5px;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
  }

  .decision-badge {
    padding: 3px 10px;
    border-radius: 999px;
    font-size: 11.5px;
    font-weight: 600;
  }

  .decision-badge.dec-must_automate {
    background: rgba(16, 185, 129, 0.2);
    color: #6ee7b7;
  }

  .decision-badge.dec-selective {
    background: rgba(245, 158, 11, 0.2);
    color: #fde68a;
  }

  .decision-badge.dec-manual_only {
    background: rgba(148, 163, 184, 0.18);
    color: #cbd5e1;
  }

  .eval-why {
    margin: 0 0 10px;
    font-size: 13px;
    color: #cbd5e1;
    line-height: 1.5;
  }

  .pros-cons-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
  }

  .pros-cons-grid > div {
    min-width: 0;
  }

  .pros-box,
  .cons-box {
    background: rgba(255, 255, 255, 0.025);
    border-radius: 8px;
    padding: 10px 12px;
    font-size: 12.5px;
  }

  .pros-box strong {
    color: #34d399;
  }

  .cons-box strong {
    color: #fbbf24;
  }

  .pros-box ul,
  .cons-box ul {
    margin: 6px 0 0;
    padding-left: 18px;
    color: #cbd5e1;
    line-height: 1.45;
  }

  .eval-approach {
    margin-top: 10px;
    padding-top: 8px;
    border-top: 1px dashed rgba(255, 255, 255, 0.08);
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
    font-size: 12.5px;
    color: #93c5fd;
  }

  .test-type-chips {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
  }

  .tt-chip {
    background: rgba(99, 102, 241, 0.16);
    color: #c7d2fe;
    padding: 2px 8px;
    border-radius: 6px;
    font-size: 11px;
  }

  /* Phase 2 Dual-Source Styles */
  .mode-selector-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(250px, 100%), 1fr));
    gap: 12px;
    margin-bottom: 18px;
  }

  .mode-card-btn {
    background: rgba(18, 20, 28, 0.65);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: var(--radius-md, 12px);
    padding: 14px 16px;
    text-align: left;
    color: inherit;
    cursor: pointer;
    transition: border-color 0.2s ease, background 0.2s ease;
  }

  .mode-card-btn.active {
    background: rgba(99, 102, 241, 0.16);
    border-color: rgba(99, 102, 241, 0.55);
    box-shadow: 0 4px 20px rgba(99, 102, 241, 0.15);
  }

  .mode-card-title {
    display: flex;
    align-items: center;
    gap: 7px;
    font-size: 14px;
    font-weight: 700;
    color: #f8fafc;
    margin-bottom: 6px;
  }

  .mode-card-btn p {
    margin: 0;
    font-size: 12.5px;
    color: #94a3b8;
    line-height: 1.45;
  }

  .sub-panel-box {
    background: rgba(18, 20, 28, 0.65);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: var(--radius-md, 12px);
    padding: 18px;
  }

  .mcp-web-box {
    border-color: rgba(255, 255, 255, 0.1);
  }

  .sub-panel-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 14px;
    flex-wrap: wrap;
    margin-bottom: 14px;
  }

  .sub-panel-header h4 {
    margin: 0;
    font-size: 16px;
    color: #f1f5f9;
  }

  .sub-panel-header p {
    margin: 4px 0 0;
    font-size: 12.5px;
    color: #94a3b8;
  }

  .sub-panel-actions {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    align-items: center;
  }

  /* Phase 3 Distilled Controls */
  .p3-target-bar {
    background: rgba(18, 20, 28, 0.72);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: var(--radius-md, 12px);
    padding: 14px 16px;
    margin-bottom: 14px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }

  .p3-target-head {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 10px;
    flex-wrap: wrap;
  }

  .p3-target-head strong {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 13.5px;
    color: var(--text-main, #f8fafc);
  }

  .p3-target-hint {
    font-size: 12px;
    color: var(--text-muted, #94a3b8);
  }

  .p3-target-inputs {
    display: grid;
    grid-template-columns: 2fr 1fr 1fr;
    gap: 10px;
  }

  @media (max-width: 900px) {
    .p3-target-inputs {
      grid-template-columns: 1fr;
    }
  }

  .p3-url-field,
  .p3-cred-field {
    width: 100%;
    min-width: 0;
  }

  .p3-workflow-switch {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
    padding: 6px;
    background: rgba(10, 11, 18, 0.75);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: var(--radius-md, 12px);
    margin-bottom: 16px;
  }

  @media (max-width: 720px) {
    .p3-workflow-switch {
      grid-template-columns: 1fr;
    }
  }

  .p3-wf-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    flex-wrap: wrap;
    padding: 10px 14px;
    border-radius: var(--radius-sm, 8px);
    border: 1px solid transparent;
    background: transparent;
    color: var(--text-muted, #94a3b8);
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    transition: background 0.18s ease, color 0.18s ease, border-color 0.18s ease;
  }

  .p3-wf-btn:hover {
    color: var(--text-main, #f8fafc);
    background: rgba(255, 255, 255, 0.04);
  }

  .p3-wf-btn.active {
    background: rgba(99, 102, 241, 0.2);
    border-color: rgba(99, 102, 241, 0.5);
    color: var(--text-main, #f8fafc);
  }

  .p3-wf-pill {
    font-size: 11px;
    font-family: var(--font-en, 'Outfit', sans-serif);
    padding: 1px 8px;
    border-radius: 20px;
    font-weight: 600;
  }

  .p3-wf-pill.running {
    background: rgba(6, 182, 212, 0.18);
    color: #22d3ee;
  }

  .p3-wf-pill.done {
    background: rgba(16, 185, 129, 0.18);
    color: #34d399;
  }

  .p3-wf-pill.failed {
    background: rgba(244, 63, 94, 0.18);
    color: #fda4af;
  }

  .tc-tools-dropdown {
    position: relative;
  }

  .tc-tools-dropdown > summary {
    list-style: none;
  }

  .tc-tools-dropdown > summary::-webkit-details-marker {
    display: none;
  }

  .tc-tools-menu {
    position: absolute;
    right: 0;
    top: calc(100% + 6px);
    min-width: 240px;
    z-index: 40;
    background: #0a0b12;
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: var(--radius-md, 12px);
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.55);
    padding: 6px;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }

  .tc-tools-item {
    width: 100%;
    text-align: left;
    display: flex;
    align-items: center;
    gap: 7px;
    background: transparent;
    border: none;
    color: #e2e8f0;
    padding: 8px 10px;
    border-radius: var(--radius-sm, 8px);
    font-size: 12.5px;
    cursor: pointer;
    transition: background 0.15s ease;
  }

  .tc-tools-item:hover:not(:disabled) {
    background: rgba(99, 102, 241, 0.18);
    color: #ffffff;
  }

  .tc-tools-item:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }

  .p3-target-summary {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    flex-wrap: wrap;
    padding: 8px 12px;
    border-radius: var(--radius-sm, 8px);
    background: rgba(10, 11, 18, 0.65);
    border: 1px solid rgba(255, 255, 255, 0.08);
    font-size: 12.5px;
    color: var(--text-muted, #94a3b8);
  }

  .p3-target-summary > span:first-child {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
  }

  .p3-target-summary code {
    color: #a5b4fc;
  }

  .p3-acct-chip {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    background: rgba(16, 185, 129, 0.14);
    color: #6ee7b7;
    border: 1px solid rgba(16, 185, 129, 0.3);
    border-radius: 20px;
    padding: 2px 10px;
    font-size: 12px;
    font-weight: 600;
  }

  .add-tc-form {
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(139, 92, 246, 0.35);
    border-radius: 10px;
    padding: 14px;
    margin-bottom: 14px;
  }

  .add-tc-form h5 {
    margin: 0 0 10px;
    color: #c4b5fd;
  }

  .tc-form-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(180px, 100%), 1fr));
    gap: 8px;
  }

  .tc-form-grid input.url-input,
  .tc-form-grid select.url-input {
    height: 38px;
    border-radius: var(--radius-md, 12px);
    font-size: 13px;
    border: 1px solid rgba(255, 255, 255, 0.12);
    background-color: rgba(10, 11, 18, 0.85);
    color: var(--text-main, #f8fafc);
  }

  .tc-form-grid select.url-input {
    padding: 0 32px 0 12px;
  }

  .tc-filter-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
    margin-bottom: 14px;
  }

  .tc-cards-grid {
    display: flex;
    flex-direction: column;
    gap: 10px;
    max-height: 440px;
    overflow-y: auto;
    padding-right: 4px;
  }

  .tc-item-card {
    background: rgba(255, 255, 255, 0.025);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px;
    padding: 12px 14px;
  }

  .exp-adjusted { margin: 4px 0 10px; padding: 8px 10px; border: 1px solid rgba(245, 158, 11, 0.35); background: rgba(245, 158, 11, 0.08); border-radius: var(--radius-sm, 8px); font-size: 12.5px; color: #fde68a; }
  .exp-adjusted.confirmed { border-color: rgba(34, 197, 94, 0.38); background: rgba(34, 197, 94, 0.08); color: #bbf7d0; }
  .exp-adjusted-old { color: var(--text-muted, #94a3b8); margin-top: 4px; overflow-wrap: anywhere; }
  .exp-adjusted-actions { display: flex; gap: 6px; margin-top: 6px; flex-wrap: wrap; }
  .tc-item-card.selected {
    border-color: rgba(99, 102, 241, 0.45);
    background: rgba(99, 102, 241, 0.06);
  }

  .tc-item-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
    margin-bottom: 8px;
  }

  .tc-check-wrap {
    display: flex;
    align-items: center;
    gap: 8px;
    cursor: pointer;
    font-size: 13.5px;
    color: #f8fafc;
  }

  .tc-id-badge {
    background: rgba(56, 189, 248, 0.18);
    color: #7dd3fc;
    padding: 2px 8px;
    border-radius: var(--radius-sm, 8px);
    font-size: 12px;
    font-weight: 700;
    font-family: var(--font-en, 'Outfit', monospace);
  }

  .tc-tags {
    display: flex;
    gap: 6px;
    align-items: center;
    flex-wrap: wrap;
  }

  .tc-type-badge {
    padding: 2px 8px;
    border-radius: 20px;
    font-family: var(--font-en, 'Outfit', sans-serif);
    font-size: 11px;
    font-weight: 600;
    background: rgba(16, 185, 129, 0.18);
    color: #6ee7b7;
  }

  .tc-type-badge.type-negative {
    background: rgba(245, 158, 11, 0.2);
    color: #fcd34d;
  }

  .tc-src-tag {
    font-size: 11px;
    color: #94a3b8;
    background: rgba(255, 255, 255, 0.05);
    padding: 2px 8px;
    border-radius: 6px;
  }

  .tc-details-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    font-size: 12.5px;
    color: #cbd5e1;
  }

  .tc-details-grid > div {
    min-width: 0;
  }

  .tc-steps-ol {
    margin: 4px 0 0;
    padding-left: 18px;
    line-height: 1.5;
  }

  .biz-rule-highlight {
    margin: 4px 0 0;
    color: #a5b4fc;
    background: rgba(99, 102, 241, 0.1);
    padding: 6px 10px;
    border-radius: 6px;
  }

  /* MCP Live Web Play Timeline & Screenshot */
  .mcp-form-row {
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
  }

  .mcp-evidence-split {
    display: grid;
    grid-template-columns: 1.4fr 1fr;
    gap: 16px;
    margin-top: 14px;
  }

  .mcp-evidence-split.single-col {
    grid-template-columns: 1fr;
  }

  .recorded-timeline-box,
  .mcp-screenshot-box {
    background: rgba(10, 11, 18, 0.75);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: var(--radius-md, 12px);
    padding: 14px;
    min-width: 0;
  }

  .recorded-timeline-box h5,
  .mcp-screenshot-box h5 {
    margin: 0 0 10px;
    font-size: 13.5px;
    color: #e2e8f0;
  }

  .recorded-steps-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
    max-height: 320px;
    overflow-y: auto;
  }

  .recorded-step-item {
    display: flex;
    gap: 10px;
    align-items: flex-start;
    background: rgba(255, 255, 255, 0.025);
    border: 1px solid rgba(255, 255, 255, 0.06);
    border-radius: 8px;
    padding: 8px 10px;
  }

  .rec-step-badge {
    background: rgba(16, 185, 129, 0.2);
    color: #34d399;
    font-size: 11px;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 6px;
    white-space: nowrap;
  }

  .rec-step-content {
    display: flex;
    flex-direction: column;
    gap: 4px;
    flex: 1;
    min-width: 0;
  }

  .rec-step-top {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
    font-size: 12.5px;
  }

  .mcp-tool-tag {
    background: rgba(56, 189, 248, 0.16);
    color: #38bdf8;
    font-family: monospace;
    font-size: 11px;
    padding: 1px 6px;
    border-radius: 4px;
  }

  .rec-pw-code {
    font-family: monospace;
    font-size: 11.5px;
    color: #a5b4fc;
    background: rgba(0, 0, 0, 0.35);
    padding: 4px 8px;
    border-radius: 5px;
    display: block;
    overflow-x: auto;
  }

  .mcp-shot-img {
    width: 100%;
    border-radius: 8px;
    border: 1px solid rgba(255, 255, 255, 0.12);
    object-fit: cover;
  }

  /* Phase 4 & 5 Script Editor & Accuracy Scorecard */
  .gen-mode-bar {
    display: flex;
    align-items: center;
    gap: 16px;
    flex-wrap: wrap;
    background: rgba(18, 20, 28, 0.65);
    border: 1px solid rgba(255, 255, 255, 0.08);
    padding: 12px 16px;
    border-radius: var(--radius-md, 12px);
  }

  .gen-radio {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 13px;
    color: #e2e8f0;
    cursor: pointer;
  }

  .gen-radio span {
    display: inline-flex;
    align-items: center;
    gap: 5px;
  }

  .suite-mini-scores {
    display: flex;
    flex-wrap: wrap;
    min-width: 0;
    overflow-wrap: anywhere;
    gap: 10px;
    font-size: 11.5px;
    color: #94a3b8;
    margin-top: 6px;
    font-variant-numeric: tabular-nums;
  }

  .suite-mini-scores strong {
    color: #34d399;
  }

  .suite-editor-box {
    margin-top: 14px;
    background: rgba(10, 11, 18, 0.9);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: var(--radius-md, 12px);
    overflow: hidden;
  }

  .suite-editor-toolbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    padding: 10px 14px;
    background: rgba(18, 20, 28, 0.9);
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  }

  .dirty-badge {
    font-size: 11.5px;
    font-weight: 600;
    color: #fcd34d;
    background: rgba(245, 158, 11, 0.16);
    border: 1px solid rgba(245, 158, 11, 0.4);
    border-radius: 20px;
    padding: 2px 10px;
  }

  .dirty-dot {
    color: #fbbf24;
    font-size: 12px;
    line-height: 1;
  }

  .code-editor-textarea {
    width: 100%;
    box-sizing: border-box;
    background: #050505;
    color: #e2e8f0;
    border: none;
    padding: 14px;
    font-family: 'Fira Code', Consolas, monospace;
    font-size: 12.5px;
    line-height: 1.55;
    resize: vertical;
  }

  .code-editor-textarea:focus-visible {
    outline: 2px solid var(--primary);
    outline-offset: -2px;
  }

  .execution-action-bar {
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
    margin-bottom: 16px;
  }

  .btn-heal-action {
    background: linear-gradient(90deg, #f59e0b, #ef4444);
    border: none;
    color: #ffffff;
    min-height: 36px;
    padding: 8px 16px;
    border-radius: 8px;
    font-weight: 600;
    font-size: 13px;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
  }

  .accuracy-scorecard {
    background: rgba(18, 20, 28, 0.72);
    border: 1px solid rgba(16, 185, 129, 0.3);
    border-radius: var(--radius-md, 12px);
    padding: 18px;
    margin-bottom: 18px;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }

  .scorecard-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 14px;
    flex-wrap: wrap;
  }

  .scorecard-header h4 {
    margin: 0;
    font-size: 16px;
    color: #34d399;
  }

  .scorecard-header p {
    margin: 4px 0 0;
    font-size: 13px;
    color: #cbd5e1;
  }

  .accuracy-metrics-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(210px, 100%), 1fr));
    gap: 12px;
  }

  .acc-gauge-card {
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px;
    padding: 12px 14px;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .acc-gauge-card.primary {
    border-color: rgba(16, 185, 129, 0.45);
    background: rgba(16, 185, 129, 0.06);
  }

  .acc-basis {
    margin: 8px 0 0;
    font-size: 12px;
    color: #94a3b8;
  }
  .run-pill {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 12px;
    white-space: nowrap;
    border: 1px solid rgba(148, 163, 184, 0.35);
    color: #cbd5e1;
  }
  .run-pill.ok {
    border-color: rgba(16, 185, 129, 0.5);
    color: #6ee7b7;
    background: rgba(16, 185, 129, 0.12);
  }
  .run-pill.bad {
    border-color: rgba(239, 68, 68, 0.5);
    color: #fca5a5;
    background: rgba(239, 68, 68, 0.12);
  }
  .run-pill.muted {
    color: #94a3b8;
  }
  .run-reason {
    margin-top: 4px;
    font-size: 11.5px;
    color: #94a3b8;
    max-width: 260px;
    overflow-wrap: anywhere;
  }
  .muted-dash {
    color: var(--text-dim, #8494aa);
    font-size: 12px;
  }
  .acc-label {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font-size: 12px;
    color: #cbd5e1;
    font-weight: 600;
  }

  .acc-score {
    font-family: var(--font-en, 'Outfit', sans-serif);
    font-size: 24px;
    font-weight: 800;
    color: #34d399;
    font-variant-numeric: tabular-nums;
  }

  .acc-bar {
    height: 6px;
    background: rgba(255, 255, 255, 0.08);
    border-radius: 999px;
    overflow: hidden;
  }

  .acc-fill {
    height: 100%;
    background: linear-gradient(90deg, #10b981, #38bdf8);
    border-radius: 999px;
  }

  .acc-sub {
    font-size: 11.5px;
    color: #94a3b8;
  }

  .trace-matrix-section h5 {
    margin: 0 0 10px;
    font-size: 14px;
    color: #f1f5f9;
  }

  .trace-table-wrap {
    overflow-x: auto;
    min-width: 0;
  }

  .trace-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 12.5px;
  }

  .trace-table th,
  .trace-table td {
    padding: 10px 12px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.07);
    text-align: left;
  }

  .trace-table th {
    background: rgba(10, 11, 18, 0.75);
    color: #94a3b8;
    font-weight: 600;
  }

  .inline-code {
    font-family: monospace;
    font-size: 11.5px;
    color: #a5b4fc;
    background: rgba(0, 0, 0, 0.3);
    padding: 2px 6px;
    border-radius: 4px;
  }

  .match-pill {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 600;
    white-space: nowrap;
    background: rgba(245, 158, 11, 0.16);
    color: #fcd34d;
  }

  .match-pill.ok {
    background: rgba(16, 185, 129, 0.18);
    color: #6ee7b7;
  }

  .acc-recommendations {
    background: rgba(56, 189, 248, 0.08);
    border: 1px solid rgba(56, 189, 248, 0.25);
    border-radius: 8px;
    padding: 12px 14px;
    font-size: 12.5px;
    color: #e2e8f0;
  }

  .acc-recommendations ul {
    margin: 6px 0 0;
    padding-left: 20px;
  }

  /* Shared existing cards & utilities */
  .empty-state,
  .loading-state {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 32px;
    color: var(--text-muted);
    background: rgba(255, 255, 255, 0.02);
    border-radius: 12px;
    border: 1px dashed rgba(255, 255, 255, 0.1);
    gap: 10px;
  }

  .spinner {
    width: 28px;
    height: 28px;
    border: 3px solid rgba(255, 255, 255, 0.1);
    border-top-color: #a78bfa;
    border-radius: 50%;
    animation: spin 1s linear infinite;
  }

  .spinner-small {
    width: 14px;
    height: 14px;
    border: 2px solid rgba(255, 255, 255, 0.2);
    border-top-color: #ffffff;
    border-radius: 50%;
    animation: spin 0.8s linear infinite;
  }

  @keyframes spin {
    100% {
      transform: rotate(360deg);
    }
  }

  .req-toolbar {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
    margin-bottom: 12px;
  }

  .search-box {
    flex: 1;
    min-width: 220px;
    display: flex;
  }

  .requirements-list {
    display: flex;
    flex-direction: column;
    gap: 10px;
    padding-right: 4px;
  }

  .req-card {
    flex-shrink: 0;
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px;
    overflow: hidden;
    transition: border-color 0.18s ease, background-color 0.18s ease;
  }

  .req-card:hover {
    border-color: rgba(167, 139, 250, 0.3);
    background: rgba(255, 255, 255, 0.045);
  }

  .req-card.expanded {
    border-color: rgba(167, 139, 250, 0.42);
    background: rgba(255, 255, 255, 0.05);
  }

  .req-header {
    width: 100%;
    background: none;
    border: none;
    color: inherit;
    font-family: inherit;
    text-align: left;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
    padding: 13px 16px;
    cursor: pointer;
  }

  .req-header-right {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    flex-shrink: 0;
  }

  .req-chevron {
    color: #94a3b8;
    transition: transform 0.2s ease, color 0.2s ease;
  }

  .req-chevron.rotated {
    transform: rotate(180deg);
    color: #c4b5fd;
  }

  .req-header:focus-visible {
    outline: 2px solid var(--primary);
    outline-offset: -2px;
  }

  .req-title {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
    flex: 1;
    min-width: 0;
  }

  .req-code {
    background: rgba(167, 139, 250, 0.2);
    color: #c4b5fd;
    padding: 2px 8px;
    border-radius: var(--radius-sm, 8px);
    font-size: 12px;
    font-weight: 600;
    font-family: var(--font-en, 'Outfit', monospace);
  }

  .req-title-text {
    margin: 0;
    font-size: 14.5px;
    font-weight: 600;
    color: var(--text-main, #f8fafc);
  }

  .req-doc-chip {
    font-size: 11.5px;
    color: #93c5fd;
    background: rgba(59, 130, 246, 0.12);
    padding: 2px 8px;
    border-radius: 999px;
  }

  .status-badge {
    padding: 3px 10px;
    border-radius: 999px;
    font-size: 11.5px;
    background: rgba(16, 185, 129, 0.16);
    color: #34d399;
  }

  .req-body {
    padding: 12px 16px 16px;
    border-top: 1px solid rgba(255, 255, 255, 0.06);
    font-size: 13px;
    color: #cbd5e1;
  }

  .req-lists {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    margin-top: 10px;
  }

  .req-lists > .list-box {
    min-width: 0;
  }

  .list-box {
    background: rgba(0, 0, 0, 0.22);
    padding: 12px;
    border-radius: 8px;
  }

  .list-box ul {
    margin: 6px 0 0;
    padding-left: 18px;
  }

  .url-input,
  .search-input {
    background: rgba(10, 11, 18, 0.8);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: var(--radius-md, 12px);
    padding: 10px 14px;
    color: #ffffff;
    font-size: 13px;
  }

  .search-input {
    width: 100%;
  }

  .url-input:focus,
  .search-input:focus {
    border-color: #a78bfa;
  }

  .url-input:focus-visible,
  .search-input:focus-visible {
    outline: 2px solid var(--primary);
    outline-offset: 2px;
    border-color: #a78bfa;
  }

  .explore-result,
  .align-result {
    margin-top: 18px;
    padding: 18px;
    background: rgba(18, 20, 28, 0.65);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: var(--radius-md, 12px);
  }

  /* Phase 3 Alignment Report Styles */
  .align-result h4 {
    margin: 0 0 12px;
    font-size: 15.5px;
    color: #f8fafc;
  }

  .align-summary {
    background: rgba(99, 102, 241, 0.08);
    border: 1px solid rgba(99, 102, 241, 0.28);
    border-radius: 10px;
    padding: 12px 14px;
    margin-bottom: 14px;
    font-size: 13.5px;
    color: #e2e8f0;
    line-height: 1.55;
  }

  .align-summary p {
    margin: 0;
  }

  .matched-elements-box {
    background: rgba(16, 185, 129, 0.07);
    border: 1px solid rgba(16, 185, 129, 0.28);
    border-radius: 10px;
    padding: 12px 14px;
    margin-bottom: 14px;
    font-size: 13px;
    color: #cbd5e1;
  }

  .align-updated {
    font-size: 12px;
    color: #94a3b8;
    margin-top: 4px;
  }

  .coverage-table-wrap {
    width: 100%;
    min-width: 0;
    overflow-x: auto;
    margin-bottom: 14px;
  }

  .coverage-table {
    width: 100%;
    min-width: 580px;
    border-collapse: collapse;
    margin: 0;
    font-size: 13px;
    color: #cbd5e1;
  }

  .coverage-table th,
  .coverage-table td {
    border-bottom: 1px solid rgba(148, 163, 184, 0.18);
    padding: 6px 8px;
    text-align: left;
  }

  .coverage-table th {
    color: #94a3b8;
    font-weight: 600;
  }

  .cov-pill {
    padding: 1px 8px;
    border-radius: 6px;
    background: rgba(251, 191, 36, 0.16);
    color: #fcd34d;
    font-weight: 600;
  }

  .cov-pill.cov-zero {
    background: rgba(248, 113, 113, 0.16);
    color: #fca5a5;
  }

  .cov-pill.cov-full {
    background: rgba(52, 211, 153, 0.16);
    color: #6ee7b7;
  }

  .gap-filters {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
    margin: 8px 0;
  }

  .gap-filter {
    background: rgba(148, 163, 184, 0.12);
    color: #cbd5e1;
    border: 1px solid rgba(148, 163, 184, 0.25);
    border-radius: 6px;
    padding: 3px 10px;
    font-size: 12px;
    cursor: pointer;
  }

  .gap-filter.active {
    background: rgba(99, 102, 241, 0.3);
    border-color: #818cf8;
    color: #fff;
  }

  .gap-list {
    max-height: 520px;
    overflow-y: auto;
  }

  .issue-doc {
    font-size: 11px;
    color: #94a3b8;
    background: rgba(148, 163, 184, 0.12);
    border-radius: 4px;
    padding: 0 6px;
    margin-right: 4px;
  }

  .align-issues {
    background: rgba(15, 23, 42, 0.72);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 10px;
    padding: 12px 14px;
    margin-bottom: 14px;
  }

  .align-issues strong {
    display: block;
    color: #fbbf24;
    font-size: 13.5px;
    margin-bottom: 8px;
  }

  .align-issues ul {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .issue-item {
    padding: 10px 12px;
    border-radius: 8px;
    border: 1px solid rgba(255, 255, 255, 0.1);
    background: rgba(255, 255, 255, 0.03);
    font-size: 13px;
    color: #e2e8f0;
    line-height: 1.5;
  }

  .issue-item.severity-low {
    background: rgba(56, 189, 248, 0.08);
    border-color: rgba(56, 189, 248, 0.3);
    color: #e0f2fe;
  }

  .issue-item.severity-medium {
    background: rgba(245, 158, 11, 0.1);
    border-color: rgba(245, 158, 11, 0.35);
    color: #fef3c7;
  }

  .issue-item.severity-high {
    background: rgba(244, 63, 94, 0.12);
    border-color: rgba(244, 63, 94, 0.4);
    color: #ffe4e6;
  }

  .issue-req {
    display: inline-block;
    font-family: monospace;
    font-size: 11.5px;
    font-weight: 700;
    padding: 1px 6px;
    border-radius: 4px;
    margin-right: 6px;
    background: rgba(15, 23, 42, 0.65);
    border: 1px solid rgba(255, 255, 255, 0.12);
    color: #c4b5fd;
  }

  .no-issue {
    margin: 0;
    padding: 10px 12px;
    border-radius: 8px;
    background: rgba(16, 185, 129, 0.1);
    border: 1px solid rgba(16, 185, 129, 0.3);
    color: #6ee7b7;
    font-size: 13px;
  }

  .align-recommendation {
    background: rgba(56, 189, 248, 0.08);
    border: 1px solid rgba(56, 189, 248, 0.28);
    border-radius: 10px;
    padding: 12px 14px;
    font-size: 13px;
    color: #e2e8f0;
    line-height: 1.55;
  }

  .align-recommendation p {
    margin: 0;
  }

  .align-recommendation strong {
    color: #7dd3fc;
  }

  /* Phase 2: coverage & flow — plain-language layout */
  .phase2-explainer {
    background: rgba(99, 102, 241, 0.06);
    border: 1px solid rgba(99, 102, 241, 0.22);
    border-radius: 10px;
    padding: 12px 16px;
    margin: 0 0 14px;
    font-size: 13.5px;
    color: #cbd5e1;
    line-height: 1.6;
  }

  .phase2-explainer p {
    margin: 0;
  }

  .phase2-explainer ol {
    margin: 6px 0 6px;
    padding-left: 22px;
  }

  .phase2-explainer code,
  .p2-hint code {
    background: rgba(15, 23, 42, 0.7);
    border-radius: 4px;
    padding: 0 5px;
    font-size: 12px;
    color: #c4b5fd;
  }

  .phase2-note {
    color: #94a3b8;
    font-size: 12.5px;
  }

  .p2-mode-tag {
    font-size: 12px;
    font-weight: 500;
    color: #7dd3fc;
    margin-left: 6px;
  }

  .p2-warn {
    color: #fcd34d;
    margin-top: 6px !important;
  }

  .p2-section {
    background: rgba(15, 23, 42, 0.55);
    border: 1px solid rgba(148, 163, 184, 0.16);
    border-radius: 10px;
    padding: 12px 14px;
    margin-bottom: 14px;
  }

  .p2-section-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    flex-wrap: wrap;
    margin-bottom: 4px;
  }

  .p2-section-head h5 {
    margin: 0;
    font-size: 14px;
    color: #f1f5f9;
  }

  .p2-source {
    display: inline-block;
    font-size: 11px;
    font-weight: 600;
    border-radius: 999px;
    padding: 1px 9px;
    margin-right: 4px;
    white-space: nowrap;
  }

  .p2-source-count {
    background: rgba(52, 211, 153, 0.14);
    color: #6ee7b7;
    border: 1px solid rgba(52, 211, 153, 0.35);
  }

  .p2-source-ai {
    background: rgba(167, 139, 250, 0.14);
    color: #c4b5fd;
    border: 1px solid rgba(167, 139, 250, 0.35);
  }

  .p2-hint {
    margin: 4px 0 10px;
    font-size: 12.5px;
    color: #94a3b8;
    line-height: 1.55;
  }

  .p2-doc-missing {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    flex-wrap: wrap;
    padding: 8px 12px;
    margin-top: 8px;
    border-radius: 8px;
    background: rgba(244, 63, 94, 0.08);
    border: 1px solid rgba(244, 63, 94, 0.3);
    font-size: 13px;
    color: #fecdd3;
  }

  .p2-flow-list {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    gap: 8px;
    max-height: 420px;
    overflow-y: auto;
  }

  .p2-flow-list li {
    padding: 8px 10px;
    border-radius: 8px;
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.08);
    font-size: 13px;
    color: #e2e8f0;
  }

  .p2-flow-codes {
    margin-top: 4px;
    font-family: monospace;
    font-size: 12px;
    color: #a5b4fc;
    word-break: break-word;
  }

  .p2-flow-desc {
    margin-top: 3px;
    font-size: 12.5px;
    color: #94a3b8;
  }

  .p2-muted {
    color: #94a3b8;
    font-size: 12px;
  }

  .p2-sev {
    display: inline-block;
    font-size: 11px;
    font-weight: 700;
    border-radius: 4px;
    padding: 1px 6px;
    margin-right: 6px;
  }

  .p2-sev-high {
    background: rgba(244, 63, 94, 0.25);
    color: #fecdd3;
  }

  .p2-sev-medium {
    background: rgba(245, 158, 11, 0.25);
    color: #fde68a;
  }

  .p2-sev-low {
    background: rgba(56, 189, 248, 0.22);
    color: #bae6fd;
  }

  .p4-summary {
    margin-bottom: 12px;
    padding: 12px 14px;
    border-radius: 10px;
    border: 1px solid rgba(148, 163, 184, 0.25);
    background: rgba(15, 23, 42, 0.5);
    font-size: 13px;
    color: #e2e8f0;
  }

  .p4-summary p {
    margin: 0 0 6px;
  }

  .p4-warn {
    color: #fde68a;
  }

  .p4-missing summary {
    cursor: pointer;
    color: #fca5a5;
  }

  .p4-retry {
    margin-top: 6px;
  }

  .p4-missing ul {
    margin: 6px 0 0;
    padding-left: 18px;
    max-height: 200px;
    overflow: auto;
  }

  .p2-doc-filters {
    margin-top: 4px;
  }

  .p2-select-tools {
    display: flex;
    align-items: center;
    gap: 12px;
    margin: 6px 0;
  }

  .p2-link-btn {
    background: none;
    border: none;
    padding: 0;
    color: #a5b4fc;
    font-size: 12.5px;
    cursor: pointer;
    text-decoration: underline;
  }

  .p2-pick-row {
    display: flex;
    align-items: flex-start;
    gap: 8px;
    cursor: pointer;
  }

  .p2-pick-row input[type="checkbox"] {
    margin-top: 3px;
    flex-shrink: 0;
    accent-color: #818cf8;
  }

  .p2-pick-row input[type="checkbox"]:disabled {
    cursor: not-allowed;
  }

  .p2-picked {
    background: rgba(99, 102, 241, 0.12);
  }

  .p2-cond {
    display: block;
    margin-top: 4px;
    font-size: 12.5px;
    color: #c7d2fe;
  }

  .p2-ask-ba {
    display: inline-block;
    font-size: 11px;
    font-weight: 700;
    border-radius: 4px;
    padding: 1px 6px;
    margin-right: 6px;
    background: rgba(148, 163, 184, 0.25);
    color: #e2e8f0;
  }

  .p2-send-bar {
    position: sticky;
    bottom: 0;
    margin-top: 10px;
    padding: 12px 14px;
    border-radius: 10px;
    border: 1px solid rgba(129, 140, 248, 0.45);
    background: rgba(30, 27, 75, 0.95);
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
    font-size: 13px;
    color: #e2e8f0;
  }

  .p2-send-bar p {
    margin: 0;
  }

  .p2-send-warn {
    color: #fde68a;
  }

  .p2-send-opt {
    font-size: 12.5px;
  }

  .p2-steps {
    margin: 6px 0 0;
    padding-left: 22px;
  }

  .result-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    margin-bottom: 14px;
  }

  .status-title {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .check-icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 22px;
    height: 22px;
    background: #10b981;
    color: #042f2e;
    font-weight: 700;
    border-radius: 50%;
    font-size: 13px;
  }

  .saved-tag {
    font-family: monospace;
    font-size: 12px;
    color: #a78bfa;
    background: rgba(167, 139, 250, 0.12);
    padding: 4px 10px;
    border-radius: 6px;
  }

  .metrics-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(160px, 100%), 1fr));
    gap: 12px;
  }

  .metric-card {
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.07);
    border-radius: 10px;
    padding: 12px 14px;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .metric-label {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font-size: 12px;
    color: #94a3b8;
  }

  .metric-value {
    font-family: var(--font-en, 'Outfit', sans-serif);
    font-size: 16px;
    font-weight: 700;
    color: #f8fafc;
    font-variant-numeric: tabular-nums;
  }

  .highlight-green { color: #34d399; }
  .highlight-blue { color: #38bdf8; }
  .highlight-purple { color: #c084fc; }

  .project-resources-box {
    background: rgba(18, 20, 28, 0.55);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: var(--radius-md, 12px);
    padding: 14px 16px;
  }

  .doc-count-badge {
    background: rgba(59, 130, 246, 0.18);
    color: #93c5fd;
    font-size: 12px;
    font-weight: 600;
    padding: 2px 10px;
    border-radius: 999px;
  }

  .doc-chips-list {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 10px;
  }

  .doc-chip-btn {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 6px 12px;
    background: rgba(30, 41, 59, 0.7);
    border: 1px solid rgba(148, 163, 184, 0.2);
    border-radius: 8px;
    color: #cbd5e1;
    font-size: 12.5px;
    cursor: pointer;
    max-width: 100%;
  }

  .doc-chip-btn.active {
    background: rgba(59, 130, 246, 0.2);
    border-color: #60a5fa;
    color: #ffffff;
  }

  .doc-name {
    max-width: 220px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .doc-type-tag {
    font-size: 10px;
    font-weight: 700;
    padding: 2px 6px;
    border-radius: 4px;
    background: rgba(148, 163, 184, 0.2);
    flex-shrink: 0;
  }

  .doc-req-count {
    font-size: 11px;
    padding: 1px 7px;
    border-radius: 999px;
    background: rgba(15, 23, 42, 0.6);
    flex-shrink: 0;
  }

  .doc-req-count.has-reqs {
    color: #34d399;
  }

  .suite-list {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(250px, 100%), 1fr));
    gap: 12px;
  }

  .suite-card {
    width: 100%;
    text-align: left;
    color: inherit;
    font-family: inherit;
    background: rgba(18, 20, 28, 0.72);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: var(--radius-md, 12px);
    padding: 14px;
    cursor: pointer;
    min-width: 0;
  }

  .suite-card:focus-visible {
    outline: 2px solid var(--primary);
    outline-offset: 2px;
  }

  .suite-card.active {
    background: rgba(99, 102, 241, 0.18);
    border-color: #818cf8;
  }

  .suite-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
    margin-bottom: 6px;
  }

  .test-count {
    background: rgba(16, 185, 129, 0.2);
    color: #34d399;
    padding: 2px 8px;
    border-radius: 20px;
    font-family: var(--font-en, 'Outfit', sans-serif);
    font-size: 11.5px;
    flex-shrink: 0;
  }

  .suite-meta {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
    font-size: 12px;
    color: #94a3b8;
    min-width: 0;
  }

  /* long menu titles and file names wrap inside the card instead of running past its edge */
  .suite-title {
    flex: 1 1 0;
    min-width: 0;
    overflow-wrap: anywhere;
  }

  .suite-file {
    min-width: 0;
    max-width: 100%;
    overflow-wrap: anywhere;
    word-break: break-all;
  }

  .suite-totals {
    display: flex;
    flex-wrap: wrap;
    gap: 8px 18px;
    margin: 4px 0 12px;
    padding: 9px 14px;
    border-radius: 10px;
    background: rgba(99, 102, 241, 0.1);
    border: 1px solid rgba(99, 102, 241, 0.3);
    font-size: 13px;
    color: #cbd5e1;
  }

  .suite-totals strong {
    color: #f8fafc;
    font-variant-numeric: tabular-nums;
  }

  .suite-totals span {
    display: inline-flex;
    align-items: center;
    gap: 5px;
  }

  .code-preview-container {
    margin-top: 12px;
    background: #090d16;
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 8px;
    padding: 14px;
    max-height: 360px;
    overflow-y: auto;
    overflow-x: auto;
  }

  .code-preview {
    margin: 0;
    font-family: monospace;
    font-size: 12.5px;
    color: #e2e8f0;
    white-space: pre-wrap;
  }

  .explore-error {
    margin-top: 14px;
    padding: 12px 16px;
    background: rgba(239, 68, 68, 0.12);
    border: 1px solid rgba(239, 68, 68, 0.35);
    border-radius: 8px;
    color: #fca5a5;
    font-size: 13px;
  }

  .auto-pipeline-banner {
    background: rgba(18, 20, 28, 0.72);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: var(--radius-md, 12px);
    padding: 16px;
    margin-bottom: 18px;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }

  .auto-pipeline-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 14px;
    flex-wrap: wrap;
  }

  .auto-pipeline-info {
    flex: 1;
    min-width: min(280px, 100%);
  }

  .auto-pipeline-title {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    font-size: 15px;
    font-weight: 700;
    color: #f8fafc;
    margin-bottom: 4px;
  }

  .auto-pipeline-info p {
    margin: 0;
    font-size: 13px;
    color: #cbd5e1;
    line-height: 1.5;
  }

  .pipeline-sites {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
    margin-top: 10px;
    font-size: 12px;
    color: #94a3b8;
  }
  .pipeline-site {
    padding: 4px 10px;
    border-radius: 20px;
    border: 1px solid rgba(255, 255, 255, 0.12);
    background: rgba(10, 11, 18, 0.75);
    color: #cbd5e1;
    font-size: 12px;
    cursor: pointer;
    max-width: 100%;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .pipeline-site b {
    color: #38bdf8;
    margin-right: 4px;
  }
  .pipeline-site.is-active {
    border-color: rgba(56, 189, 248, 0.7);
    background: rgba(56, 189, 248, 0.14);
    color: #e0f2fe;
  }
  .pipeline-checklist {
    list-style: none;
    margin: 6px 0 0;
    padding: 10px 12px;
    border-radius: var(--radius-md, 12px);
    background: rgba(10, 11, 18, 0.65);
    border: 1px solid rgba(255, 255, 255, 0.08);
    display: flex;
    flex-direction: column;
    gap: 6px;
    font-size: 12.5px;
    color: #cbd5e1;
  }
  .pipeline-checklist li {
    display: flex;
    gap: 8px;
    align-items: baseline;
    overflow-wrap: anywhere;
  }
  .pipeline-checklist li > span,
  .pipeline-chk-ico {
    width: 18px;
    flex-shrink: 0;
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }
  .pipeline-checklist b {
    color: #e2e8f0;
    font-weight: 600;
    white-space: nowrap;
  }
  .pipeline-checklist .chk-warn {
    color: #fcd34d;
  }
  .pipeline-checklist .chk-error {
    color: #fca5a5;
  }
  .pipeline-checklist .chk-muted {
    color: var(--text-dim, #8494aa);
  }
  .pipeline-rerun {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-top: 10px;
    font-size: 12.5px;
    color: #94a3b8;
    cursor: pointer;
  }
  .pipeline-progress {
    margin-top: 12px;
    padding: 12px 14px;
    border-radius: 10px;
    background: rgba(2, 6, 23, 0.55);
    border: 1px solid rgba(56, 189, 248, 0.22);
  }
  .pipeline-progress.is-failed {
    border-color: rgba(248, 113, 113, 0.45);
  }
  .pipeline-progress-head {
    display: flex;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
    font-size: 13px;
    color: #cbd5e1;
    margin-bottom: 8px;
  }
  .pipeline-progress-head span {
    color: #94a3b8;
    font-size: 12px;
  }
  .pipeline-steps {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .pipeline-step {
    display: flex;
    gap: 10px;
    align-items: flex-start;
  }
  .pipeline-step-icon {
    width: 20px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    margin-top: 2px;
    flex-shrink: 0;
    color: var(--text-dim, #8494aa);
  }
  .pipeline-step-body {
    flex: 1;
    min-width: 0;
  }
  .pipeline-step-label {
    font-size: 13px;
    color: #e2e8f0;
  }
  .pipeline-step.step-pending .pipeline-step-label {
    color: var(--text-dim, #8494aa);
  }
  .pipeline-step.step-running .pipeline-step-label {
    color: #38bdf8;
    font-weight: 600;
  }
  .pipeline-step.step-failed .pipeline-step-label {
    color: #f87171;
  }
  .pipeline-step-detail {
    font-size: 12px;
    color: #94a3b8;
    margin-top: 2px;
    overflow-wrap: anywhere;
  }
  .pipeline-bar {
    height: 6px;
    margin-top: 6px;
    border-radius: 999px;
    background: rgba(148, 163, 184, 0.18);
    overflow: hidden;
  }
  .pipeline-bar-fill {
    height: 100%;
    background: linear-gradient(90deg, #38bdf8, #818cf8);
    transition: width 0.4s ease;
  }
  .pipeline-error {
    margin-top: 8px;
    font-size: 12.5px;
    color: #fca5a5;
  }
  .pipeline-show {
    margin-top: 10px;
    padding: 6px 12px;
    font-size: 12.5px;
    border-radius: 8px;
    border: 1px solid rgba(56, 189, 248, 0.4);
    background: rgba(56, 189, 248, 0.12);
    color: #e0f2fe;
    cursor: pointer;
  }

  .tc-testdata-editor {
    margin-top: 12px;
    padding-top: 10px;
    border-top: 1px solid rgba(148, 163, 184, 0.16);
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
  }

  .tc-testdata-label {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font-size: 12.5px;
    font-weight: 600;
    color: #93c5fd;
    white-space: nowrap;
  }

  .tc-testdata-input {
    flex: 1;
    min-width: 220px;
    font-family: monospace;
    font-size: 12.5px;
  }

  .btn-danger-outline {
    border-color: rgba(244, 63, 94, 0.35);
    color: #fda4af;
  }

  .btn-danger-outline:hover:not(:disabled) {
    background: rgba(244, 63, 94, 0.15);
    border-color: rgba(244, 63, 94, 0.55);
  }

  @media (max-width: 900px) {
    .qa-automate-container {
      padding: 14px 16px 28px;
    }

    .glass-panel {
      padding: 16px;
    }

    .pros-cons-grid,
    .tc-details-grid,
    .mcp-evidence-split,
    .req-lists {
      grid-template-columns: 1fr;
    }

    .strategy-controls {
      width: 100%;
      justify-content: stretch;
    }
  }

  @media (max-width: 640px) {
    .qa-automate-container {
      padding: 12px 12px 24px;
      gap: 14px;
    }

    .glass-panel {
      padding: 14px;
      border-radius: 12px;
    }

    h2 {
      font-size: 20px;
    }

    .panel-header h3 {
      font-size: 16px;
    }

    .btn-primary-action {
      white-space: normal;
      text-align: center;
      line-height: 1.35;
    }

    .mcp-form-row {
      flex-direction: column;
    }

    .mcp-form-row .url-input {
      width: 100%;
    }

    .search-box {
      min-width: 0;
      width: 100%;
    }

    .doc-name {
      max-width: 150px;
    }
  }
  .pkg-box { margin-top: 14px; padding: 14px 16px; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: var(--radius-md, 12px); background: rgba(18, 20, 28, 0.55); }
  .pkg-head { display: flex; flex-direction: column; gap: 4px; margin-bottom: 10px; color: #e2e8f0; }
  .pkg-options { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 12px; }
  .pkg-card { display: flex; flex-direction: column; gap: 8px; align-items: flex-start; padding: 12px 14px; border-radius: var(--radius-md, 12px); border: 1px solid rgba(255, 255, 255, 0.08); background: rgba(10, 11, 18, 0.65); }
  .pkg-card.pkg-main { border-color: rgba(52, 211, 153, 0.35); }
  .pkg-card button { margin-top: 2px; }
  .pkg-title { font-weight: 600; color: #f8fafc; }
  .pkg-desc { font-size: 12.5px; color: #94a3b8; line-height: 1.55; }
  .btn-verify-data { display: inline-flex; align-items: center; gap: 6px; background: linear-gradient(135deg, #6366f1, #a855f7); color: #fff; border: none; border-radius: 20px; padding: 6px 14px; font-size: 12.5px; font-weight: 700; cursor: pointer; }
  .btn-verify-data:disabled { opacity: 0.75; cursor: progress; }
  .verify-panel { margin: 8px 0 12px; border: 1px solid rgba(99, 102, 241, 0.35); background: rgba(99, 102, 241, 0.07); border-radius: var(--radius-md, 12px); padding: 10px 12px; font-size: 12.5px; }
  .verify-head { display: flex; gap: 12px; align-items: center; margin-bottom: 6px; flex-wrap: wrap; }
  .verify-sum { margin-left: auto; font-weight: 700; }
  .verify-table { width: 100%; border-collapse: collapse; }
  .verify-table td { padding: 5px 6px; border-top: 1px solid rgba(148, 163, 184, 0.15); vertical-align: top; }
  .verify-table td.nw { white-space: nowrap; }
  .verify-table code { font-size: 11.5px; }
  .verify-detail { color: #94a3b8; margin-top: 2px; }
  tr.vs-ok b { color: #34d399; } tr.vs-failed b { color: #f87171; } tr.vs-no_candidate b { color: #fbbf24; }
  .btn-resume-run { border-color: #fbbf24 !important; color: #fde68a !important; }

  /* Saved Automation Scripts & TC Coverage Panel */
  .saved-scripts-panel {
    margin: 12px 0 16px;
    padding: 16px 18px;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .saved-scripts-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
  }
  .saved-scripts-title {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .saved-scripts-ico {
    width: 34px;
    height: 34px;
    border-radius: var(--radius-sm, 8px);
    background: rgba(99, 102, 241, 0.16);
    border: 1px solid rgba(129, 140, 248, 0.34);
    color: var(--primary-soft-text-hover, #c7d2fe);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }
  .saved-scripts-title h4 {
    margin: 0;
    font-size: 14.5px;
    font-weight: 700;
    color: var(--text-main, #f8fafc);
  }
  .saved-scripts-title p {
    margin: 2px 0 0;
    font-size: 12px;
    color: var(--text-muted, #94a3b8);
  }
  .saved-scripts-meta {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }
  .auto-cov-pill {
    padding: 3px 10px;
    border-radius: 999px;
    background: rgba(99, 102, 241, 0.16);
    border: 1px solid rgba(129, 140, 248, 0.34);
    color: var(--primary-soft-text-hover, #c7d2fe);
    font-size: 11.5px;
    font-weight: 600;
    font-family: var(--font-en, 'Outfit', sans-serif);
    font-variant-numeric: tabular-nums;
  }
  .auto-cov-pill.emerald {
    background: rgba(16, 185, 129, 0.15);
    border-color: rgba(16, 185, 129, 0.38);
    color: var(--success-soft-text, #6ee7b7);
  }
  .saved-scripts-loading {
    font-size: 12.5px;
    color: var(--text-muted, #94a3b8);
    padding: 6px 0;
  }
  .saved-scripts-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
    gap: 10px;
  }
  .saved-script-card {
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 12px 14px;
    border-radius: var(--radius-md, 12px);
    background: var(--surface-card, #0d1429);
    border: 1px solid var(--glass-border, rgba(148, 180, 255, 0.14));
  }
  .sc-top {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 8px;
  }
  .sc-title-col {
    display: flex;
    flex-direction: column;
    gap: 3px;
    min-width: 0;
  }
  .sc-filename {
    font-family: 'JetBrains Mono', ui-monospace, Consolas, monospace;
    font-size: 12px;
    font-weight: 600;
    color: var(--text-main, #f8fafc);
    word-break: break-all;
  }
  .sc-card-source {
    font-size: 11.5px;
    color: var(--text-muted, #94a3b8);
  }
  .sc-status-pill {
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 10.5px;
    font-weight: 700;
    font-family: var(--font-en, 'Outfit', sans-serif);
    flex-shrink: 0;
  }
  .sc-status-pill.pass {
    background: rgba(16, 185, 129, 0.16);
    border: 1px solid rgba(16, 185, 129, 0.38);
    color: var(--success-soft-text, #6ee7b7);
  }
  .sc-status-pill.fail {
    background: rgba(244, 63, 94, 0.16);
    border: 1px solid rgba(244, 63, 94, 0.38);
    color: var(--danger-soft-text, #fda4af);
  }
  .sc-status-pill.pending {
    background: rgba(245, 158, 11, 0.14);
    border: 1px solid rgba(245, 158, 11, 0.34);
    color: var(--warning-soft-text, #fcd34d);
  }
  .sc-tcs-row {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
  }
  .sc-auto-tag,
  .tc-automated-badge {
    display: inline-flex;
    align-items: center;
    padding: 2px 8px;
    border-radius: 999px;
    background: rgba(16, 185, 129, 0.16);
    border: 1px solid rgba(16, 185, 129, 0.38);
    color: var(--success-soft-text, #6ee7b7);
    font-size: 11px;
    font-weight: 600;
    white-space: nowrap;
  }
  .sc-actions {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
    padding-top: 4px;
    border-top: 1px solid var(--glass-border, rgba(148, 180, 255, 0.1));
  }
  .btn-sc-rerun {
    margin-left: auto;
    min-height: 28px;
    padding: 4px 10px;
    border-radius: var(--radius-sm, 8px);
    background: var(--gradient-main, linear-gradient(135deg, #6366f1, #a855f7));
    border: 1px solid rgba(129, 140, 248, 0.45);
    color: #ffffff;
    font-size: 11.5px;
    font-weight: 600;
    cursor: pointer;
    font-family: inherit;
  }
  .btn-sc-rerun:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
  .sc-code-preview {
    margin: 4px 0 0;
    padding: 10px 12px;
    border-radius: var(--radius-sm, 8px);
    background: var(--bg, #050814);
    border: 1px solid var(--glass-border, rgba(148, 180, 255, 0.12));
    font-size: 11.5px;
    line-height: 1.55;
    color: #e2e8f0;
    max-height: 240px;
    overflow: auto;
  }
</style>
