<script>
  import { onMount } from "svelte";
  import { toast } from "./toastStore.js";
  import { fade, slide } from "svelte/transition";
  import { addPerfHistory, selectedPerfHistory } from "./perfHistoryStore.js";
  import { selectedProjectStore } from "./qaHistoryStore.js";
  import CustomSelect from "./CustomSelect.svelte";
  import ProjectSelection from "./ProjectSelection.svelte";
  import QAAgentBadge from "./QAAgentBadge.svelte";
  import { QA_AGENT_BY_VIEW } from "./qaAgentsCatalog.js";
  import ExtensionSyncModal from "./ExtensionSyncModal.svelte";

  const qaAgent = QA_AGENT_BY_VIEW.qa_performance;
  import SpectraLoading from "./SpectraLoading.svelte";

  let projects = [];
  $: selectedProjectId = $selectedProjectStore ? ($selectedProjectStore.id || $selectedProjectStore.project_id) : "";
  let showExtensionModal = false;

  onMount(async () => {
    await fetchProjects();
  });

  async function fetchProjects() {
    try {
      const res = await fetch("/api/projects");
      if (res.ok) {
        const data = await res.json();
        projects = data.projects || [];
      }
    } catch (err) {
      console.error("Failed to fetch projects", err);
    }
  }
  
  let testName = "";
  let scriptFileName = "";
  let vus = 10;
  let duration = 30;
  let rampUp = 10;
  let rampDown = 10;

  let scriptType = "single";
  let apiEndpoints = [];
  let selectedEndpointIds = [];
  
  let isGenerating = false;
  let generatedCode = "";
  
  // --- Performance Analytic Modal State ---
  let showAnalyticModal = false;
  let kbDocuments = [];
  let analyticSkills = [];
  let selectedDocs = [];
  let selectedAnalyticSkill = "";
  let isAnalyzing = false;
  let generatedAnalyticScripts = [];
  let showAnalyticResult = false;
  
  async function openAnalyticModal() {
    showAnalyticModal = true;
    selectedDocs = [];
    selectedAnalyticSkill = "";
    generatedAnalyticScripts = [];
    isAnalyzing = false;
    showAnalyticResult = false;
    
    if ($selectedProjectStore) {
      const pid = $selectedProjectStore.project_id || $selectedProjectStore.id;
      try {
        const res = await fetch(`/api/kb/documents?project_id=${pid}`);
        if (res.ok) {
          const data = await res.json();
          kbDocuments = data.documents || [];
        }
      } catch (e) {
        console.error("Failed to fetch documents", e);
      }
    }
    
    if (analyticSkills.length === 0) {
      try {
        const res = await fetch(`/api/skills`);
        if (res.ok) {
          const data = await res.json();
          analyticSkills = data.skills || [];
        }
      } catch (e) {
        console.error("Failed to fetch skills", e);
      }
    }
  }

  function runAnalytic() {
    if (selectedDocs.length === 0 || !selectedAnalyticSkill) return;
    isAnalyzing = true;
    
    // Mocking AI response for now
    setTimeout(() => {
      generatedAnalyticScripts = [
        { id: 1, name: "Login Load Test (Spike)", description: "ทดสอบการ Login เข้าสู่ระบบพร้อมกัน 100 users", selected: true },
        { id: 2, name: "Upload Document Stress Test", description: "ทดสอบการอัปโหลดไฟล์ขนาดใหญ่แบบต่อเนื่อง", selected: true },
        { id: 3, name: "Search API Endurance Test", description: "ทดสอบการค้นหาข้อมูลเป็นเวลา 1 ชั่วโมง", selected: false }
      ];
      isAnalyzing = false;
      showAnalyticResult = true;
    }, 2500);
  }
  
  function saveAnalyticScripts() {
    const selected = generatedAnalyticScripts.filter(s => s.selected);
    toast(`บันทึก Script จำนวน ${selected.length} รายการเรียบร้อยแล้ว`, "success");
    showAnalyticModal = false;
    showAnalyticResult = false;
  }
  // ----------------------------------------

  // --- Web API Sniffer / Scraper State ---
  let showSnifferModal = false;
  let targetSniffUrl = "http://localhost:5173";
  let isSniffing = false;
  let sniffedEndpoints = [];
  let selectedSniffIds = [];

  function openSnifferModal() {
    showSnifferModal = true;
    targetSniffUrl = window.location.origin || "http://localhost:5173";
    sniffedEndpoints = [];
    selectedSniffIds = [];
    isSniffing = false;
  }

  async function runWebSniffer() {
    if (!targetSniffUrl.trim()) {
      toast("กรุณาระบุ URL ของเว็บไซต์ที่ต้องการแกะ API", "warning");
      return;
    }
    
    isSniffing = true;
    sniffedEndpoints = [];
    selectedSniffIds = [];

    toast("🔍 กำลังสแกน Network Calls & Inspecting Web APIs...", "info");

    try {
      const res = await fetch("/api/api-collections/sniff", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project_id: selectedProjectId,
          target_url: targetSniffUrl
        })
      });

      if (res.ok) {
        const data = await res.json();
        sniffedEndpoints = (data.endpoints || []).map((ep, idx) => ({
          id: ep.id || (idx + 1),
          method: (ep.method || "GET").toUpperCase(),
          path: ep.path || (ep.url ? new URL(ep.url, window.location.origin).pathname : `/api/endpoint_${idx+1}`),
          name: ep.name || ep.summary || ep.path || "API Endpoint",
          status: ep.status || 200,
          category: ep.category || "General"
        }));
      } else {
        sniffedEndpoints = [];
      }

      selectedSniffIds = sniffedEndpoints.map(e => e.id);
      toast(`✅ พบ API ทั้งหมด ${sniffedEndpoints.length} รายการ!`, "success");
    } catch (e) {
      console.error("Sniff error", e);
      toast("เกิดข้อผิดพลาดในการแกะ API", "error");
    } finally {
      isSniffing = false;
    }
  }

  async function importSelectedSniffedApis() {
    const toImport = sniffedEndpoints.filter(e => selectedSniffIds.includes(e.id));
    if (toImport.length === 0) {
      toast("กรุณาเลือก API อย่างน้อย 1 รายการ", "warning");
      return;
    }

    // Merge with current apiEndpoints
    const newItems = toImport
      .filter(imp => !apiEndpoints.some(curr => curr.path === imp.path && curr.method === imp.method))
      .map((item, idx) => ({
        id: apiEndpoints.length + idx + 1,
        method: item.method,
        path: item.path,
        name: item.name,
        source: "Web Sniffer"
      }));

    apiEndpoints = [...apiEndpoints, ...newItems];
    if (newItems.length > 0 && selectedEndpointIds.length === 0) {
      selectedEndpointIds = [newItems[0].id];
    }
    toast(`นำเข้า API เพิ่มเติม ${newItems.length} รายการเรียบร้อยแล้ว!`, "success");
    showSnifferModal = false;

    // Persist to backend if project is selected
    if (selectedProjectId && newItems.length > 0) {
      try {
        await fetch("/api/api-collections/save-sniffed", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            project_id: selectedProjectId,
            endpoints: newItems.map(f => ({
              method: f.method,
              url: f.path,
              name: f.name,
              category: "Web Sniffer"
            }))
          })
        });
      } catch (e) {
        console.warn("Failed to persist sniffed APIs to backend", e);
      }
    }
  }

  function handleExtensionSynced(event) {
    const syncedList = event.detail || [];
    if (syncedList.length === 0) return;

    const newEndpoints = syncedList.map((item, idx) => ({
      id: apiEndpoints.length + idx + 1,
      method: (item.method || "GET").toUpperCase(),
      path: item.path || item.url || "",
      name: item.summary || item.name || `${item.method || "GET"} ${item.path || item.url || ""}`,
      source: "Chrome Extension"
    }));

    const filtered = newEndpoints.filter(imp => !apiEndpoints.some(curr => curr.path === imp.path && curr.method === imp.method));
    apiEndpoints = [...apiEndpoints, ...filtered];
    if (filtered.length > 0 && selectedEndpointIds.length === 0) {
      selectedEndpointIds = [filtered[0].id];
    }
    toast(`📥 นำเข้า API จาก Chrome Extension เพิ่มเติม ${filtered.length} รายการแล้ว`, "success");
  }

  let isLoadingEndpoints = false;

  $: if (selectedProjectId) {
      fetchProjectEndpoints(selectedProjectId);
  }

  async function fetchProjectEndpoints(projectId) {
    if (!projectId) {
      apiEndpoints = [];
      selectedEndpointIds = [];
      return;
    }
    isLoadingEndpoints = true;
    try {
      // 1. Try dedicated project endpoints route first
      const res = await fetch(`/api/projects/${projectId}/endpoints`);
      if (res.ok) {
        const data = await res.json();
        apiEndpoints = data.endpoints || [];
      } else {
        // Fallback: Query collections and requirements directly
        const [colRes, reqRes] = await Promise.all([
          fetch(`/api/projects/${projectId}/api-collections`),
          fetch(`/api/requirements?project_id=${projectId}`)
        ]);

        let combined = [];
        let seen = new Set();

        if (colRes.ok) {
          const colData = await colRes.json();
          const collections = colData.collections || [];
          collections.forEach(col => {
            (col.endpoints || []).forEach(ep => {
              const method = (ep.method || 'GET').toUpperCase();
              let rawPath = ep.path || ep.url || '';
              if (rawPath.includes('://')) {
                try {
                  rawPath = new URL(rawPath).pathname;
                } catch (e) {}
              }
              const path = rawPath.startsWith('/') ? rawPath : `/${rawPath}`;
              const key = `${method}:${path}`;
              if (path && !seen.has(key)) {
                seen.add(key);
                combined.push({
                  id: combined.length + 1,
                  method,
                  path,
                  name: ep.summary || ep.name || path,
                  source: `Collection: ${col.name}`
                });
              }
            });
          });
        }

        if (reqRes.ok) {
          const reqData = await reqRes.json();
          const reqs = reqData.requirements || [];
          reqs.forEach(req => {
            const apiList = req.api_endpoints || [];
            apiList.forEach(item => {
              if (typeof item === 'string') {
                const s = item.trim();
                const m = s.match(/^(GET|POST|PUT|DELETE|PATCH|OPTIONS|HEAD)\s+(.+)$/i);
                let method = 'POST';
                let rawPath = s;
                if (m) {
                  method = m[1].toUpperCase();
                  rawPath = m[2].trim();
                } else if (s.startsWith('/')) {
                  method = 'GET';
                  rawPath = s;
                } else {
                  method = 'POST';
                  const slug = s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
                  rawPath = `/api/${slug}`;
                }

                if (rawPath.includes('://')) {
                  try {
                    rawPath = new URL(rawPath).pathname;
                  } catch (e) {}
                }
                const path = rawPath.startsWith('/') ? rawPath : `/${rawPath}`;
                const key = `${method}:${path}`;
                if (path && !seen.has(key)) {
                  seen.add(key);
                  combined.push({
                    id: combined.length + 1,
                    method,
                    path,
                    name: req.title ? `${req.title} (${req.req_code})` : s,
                    source: `Requirement: ${req.req_code}`
                  });
                }
              }
            });
          });
        }

        apiEndpoints = combined;
      }
    } catch (err) {
      console.error("Failed to load project endpoints", err);
      apiEndpoints = [];
    } finally {
      isLoadingEndpoints = false;
      if (apiEndpoints.length > 0) {
        selectedEndpointIds = [apiEndpoints[0].id];
      } else {
        selectedEndpointIds = [];
      }
    }
  }

  $: if (scriptType === 'single' && selectedEndpointIds.length > 1) {
      selectedEndpointIds = [selectedEndpointIds[0]];
  }

  // --- Threshold & SLA Criteria State ---
  let enableThresholds = true;

  const thresholdMetricOptions = [
    { value: 'http_req_status_200', label: 'Status 200 Success Rate (อัตราตอบกลับ 200)', unit: '%', defaultOp: '>=', defaultVal: 90, desc: 'อัตราคำขอที่ตอบกลับด้วย Status 200' },
    { value: 'http_req_failed', label: 'HTTP Error Rate (อัตราคำขอล้มเหลว)', unit: '%', defaultOp: '<=', defaultVal: 5, desc: 'อัตราคำขอที่เกิด Error (4xx, 5xx)' },
    { value: 'http_req_duration_p95', label: 'Response Time (p95 - 95% เร็วกว่า)', unit: 'ms', defaultOp: '<=', defaultVal: 500, desc: '95% ของคำขอต้องตอบกลับเร็วกว่าเกณฑ์' },
    { value: 'http_req_duration_p99', label: 'Response Time (p99 - 99% เร็วกว่า)', unit: 'ms', defaultOp: '<=', defaultVal: 1000, desc: '99% ของคำขอต้องตอบกลับเร็วกว่าเกณฑ์' },
    { value: 'http_req_duration_avg', label: 'Average Response Time (เวลาเฉลี่ย)', unit: 'ms', defaultOp: '<=', defaultVal: 200, desc: 'ระยะเวลาตอบสนองเฉลี่ย' },
    { value: 'http_req_duration_med', label: 'Median Response Time (มัธยฐาน p50)', unit: 'ms', defaultOp: '<=', defaultVal: 150, desc: 'ระยะเวลาตอบสนองมัธยฐาน 50%' },
    { value: 'http_req_duration_max', label: 'Max Response Time (เวลาสูงสุด)', unit: 'ms', defaultOp: '<=', defaultVal: 2000, desc: 'ระยะเวลาตอบสนองสูงสุดไม่เกิน' }
  ];

  const thresholdOperatorOptions = [
    { value: '>=', label: '>= (มากกว่าหรือเท่ากับ)' },
    { value: '>', label: '> (มากกว่า)' },
    { value: '<=', label: '<= (น้อยกว่าหรือเท่ากับ)' },
    { value: '<', label: '< (น้อยกว่า)' },
    { value: '==', label: '== (เท่ากับ)' }
  ];

  let thresholds = [
    { id: 1, enabled: true, metric: 'http_req_status_200', operator: '>=', value: 90, unit: '%' },
    { id: 2, enabled: true, metric: 'http_req_failed', operator: '<=', value: 5, unit: '%' },
    { id: 3, enabled: true, metric: 'http_req_duration_p95', operator: '<=', value: 500, unit: 'ms' }
  ];

  function addThresholdRule() {
    const nextId = thresholds.length > 0 ? Math.max(...thresholds.map(t => t.id)) + 1 : 1;
    thresholds = [
      ...thresholds,
      { id: nextId, enabled: true, metric: 'http_req_status_200', operator: '>=', value: 90, unit: '%' }
    ];
  }

  function removeThresholdRule(id) {
    thresholds = thresholds.filter(t => t.id !== id);
  }

  function handleMetricChange(rule) {
    const meta = thresholdMetricOptions.find(m => m.value === rule.metric);
    if (meta) {
      rule.unit = meta.unit;
      rule.operator = meta.defaultOp;
      rule.value = meta.defaultVal;
      thresholds = [...thresholds];
    }
  }

  function applyThresholdPreset(type) {
    if (type === 'standard') {
      thresholds = [
        { id: 1, enabled: true, metric: 'http_req_status_200', operator: '>=', value: 90, unit: '%' },
        { id: 2, enabled: true, metric: 'http_req_failed', operator: '<=', value: 5, unit: '%' },
        { id: 3, enabled: true, metric: 'http_req_duration_p95', operator: '<=', value: 500, unit: 'ms' }
      ];
      enableThresholds = true;
      toast('โหลด Preset: Standard SLA (200 >= 90%, p95 <= 500ms) แล้ว', 'info');
    } else if (type === 'strict') {
      thresholds = [
        { id: 1, enabled: true, metric: 'http_req_status_200', operator: '>=', value: 99, unit: '%' },
        { id: 2, enabled: true, metric: 'http_req_failed', operator: '<=', value: 1, unit: '%' },
        { id: 3, enabled: true, metric: 'http_req_duration_p95', operator: '<=', value: 200, unit: 'ms' },
        { id: 4, enabled: true, metric: 'http_req_duration_p99', operator: '<=', value: 500, unit: 'ms' }
      ];
      enableThresholds = true;
      toast('โหลด Preset: Strict SLA (200 >= 99%, p95 <= 200ms) แล้ว', 'info');
    } else if (type === 'stress') {
      thresholds = [
        { id: 1, enabled: true, metric: 'http_req_status_200', operator: '>=', value: 80, unit: '%' },
        { id: 2, enabled: true, metric: 'http_req_failed', operator: '<=', value: 15, unit: '%' },
        { id: 3, enabled: true, metric: 'http_req_duration_max', operator: '<=', value: 5000, unit: 'ms' }
      ];
      enableThresholds = true;
      toast('โหลด Preset: High Load / Stress Test แล้ว', 'info');
    }
  }

  // React to selected history
  $: if ($selectedPerfHistory) {
      testName = $selectedPerfHistory.name;
      scriptFileName = $selectedPerfHistory.scriptFileName || "";
      selectedProjectId = $selectedPerfHistory.project_id;
      vus = $selectedPerfHistory.vus;
      duration = $selectedPerfHistory.duration;
      rampUp = $selectedPerfHistory.rampUp;
      rampDown = $selectedPerfHistory.rampDown || 10;
      if ($selectedPerfHistory.enableThresholds !== undefined) {
        enableThresholds = $selectedPerfHistory.enableThresholds;
      }
      if ($selectedPerfHistory.thresholds && Array.isArray($selectedPerfHistory.thresholds)) {
        thresholds = JSON.parse(JSON.stringify($selectedPerfHistory.thresholds));
      }
      generatedCode = $selectedPerfHistory.code;
  }

  $: projectOptions = projects.map(p => ({
      value: p.id || p.project_id,
      label: `[${p.project_code || 'N/A'}] ${p.project_name || p.name}`
  }));

  const scriptTypeOptions = [
      { value: 'single', label: 'Single Endpoint (1 เส้นต่อ 1 สคริปต์)' },
      { value: 'scenario', label: 'Scenario (ทดสอบหลายเส้นต่อเนื่องกัน)' }
  ];

  async function generateScript() {
    if (!selectedProjectId) {
      toast("กรุณาเลือกโปรเจกต์", "error");
      return;
    }
    if (!testName.trim()) {
      toast("กรุณาระบุชื่อการทดสอบ (Test Name)", "error");
      return;
    }
    if (selectedEndpointIds.length === 0) {
      toast("กรุณาเลือก API อย่างน้อย 1 เส้น", "error");
      return;
    }
    
    isGenerating = true;
    generatedCode = "";
    
    // Simulate AI generation time
    setTimeout(() => {
    const selectedApis = apiEndpoints.filter(a => selectedEndpointIds.includes(a.id));
    const isScenario = scriptType === 'scenario';
    
    let httpImports = "import http from 'k6/http';\nimport { check, sleep } from 'k6';";
    
    // Compile Thresholds for K6 Options
    let thresholdsObj = {};
    let activeThresholdsList = [];
    if (enableThresholds) {
      activeThresholdsList = thresholds.filter(t => t.enabled);
      activeThresholdsList.forEach(t => {
        const op = t.operator;
        const val = Number(t.value);
        if (t.metric === 'http_req_status_200') {
          const rateVal = (val / 100).toFixed(2);
          if (!thresholdsObj['checks']) thresholdsObj['checks'] = [];
          thresholdsObj['checks'].push(`rate${op}${rateVal}`);
        } else if (t.metric === 'http_req_failed') {
          const rateVal = (val / 100).toFixed(2);
          if (!thresholdsObj['http_req_failed']) thresholdsObj['http_req_failed'] = [];
          thresholdsObj['http_req_failed'].push(`rate${op}${rateVal}`);
        } else if (t.metric === 'http_req_duration_p95') {
          if (!thresholdsObj['http_req_duration']) thresholdsObj['http_req_duration'] = [];
          thresholdsObj['http_req_duration'].push(`p(95)${op}${val}`);
        } else if (t.metric === 'http_req_duration_p99') {
          if (!thresholdsObj['http_req_duration']) thresholdsObj['http_req_duration'] = [];
          thresholdsObj['http_req_duration'].push(`p(99)${op}${val}`);
        } else if (t.metric === 'http_req_duration_avg') {
          if (!thresholdsObj['http_req_duration']) thresholdsObj['http_req_duration'] = [];
          thresholdsObj['http_req_duration'].push(`avg${op}${val}`);
        } else if (t.metric === 'http_req_duration_med') {
          if (!thresholdsObj['http_req_duration']) thresholdsObj['http_req_duration'] = [];
          thresholdsObj['http_req_duration'].push(`med${op}${val}`);
        } else if (t.metric === 'http_req_duration_max') {
          if (!thresholdsObj['http_req_duration']) thresholdsObj['http_req_duration'] = [];
          thresholdsObj['http_req_duration'].push(`max${op}${val}`);
        }
      });
    }

    let thresholdsFormatted = '';
    if (enableThresholds && Object.keys(thresholdsObj).length > 0) {
      thresholdsFormatted = `,\n  thresholds: {\n`;
      for (const [key, rules] of Object.entries(thresholdsObj)) {
        thresholdsFormatted += `    '${key}': [${rules.map(r => `'${r}'`).join(', ')}],\n`;
      }
      thresholdsFormatted += `  }`;
    }

    let optionsCode = `export const options = {
  stages: [
    { duration: '${rampUp}s', target: ${vus} }, // Ramp-up
    { duration: '${duration}s', target: ${vus} }, // Sustained load
    { duration: '${rampDown}s', target: 0 }, // Ramp-down
  ]${thresholdsFormatted}
};`;
    
    let defaultFuncCode = `export default function () {
  const BASE_URL = 'http://localhost:8125';\n`;

    if (isScenario) {
      defaultFuncCode += `  // Scenario: Execute multiple endpoints sequentially\n`;
      selectedApis.forEach((api, idx) => {
        defaultFuncCode += `
  // ${idx + 1}. ${api.name}
  let res${idx} = http.${api.method.toLowerCase()}('` + '${BASE_URL}' + api.path + `');
  check(res${idx}, {
    '${api.path} status is 200': (r) => r.status === 200,
    '${api.path} response OK': (r) => r.timings.duration < 500,
  });\n`;
      });
    } else {
      let api = selectedApis[0];
      defaultFuncCode += `  // Single Endpoint Test: ${api.name}
  const url = '` + '${BASE_URL}' + api.path + `';
  const res = http.${api.method.toLowerCase()}(url);
  
  check(res, {
    'status is 200': (r) => r.status === 200,
    'transaction time OK': (r) => r.timings.duration < 500,
  });\n`;
    }

    defaultFuncCode += `  
  sleep(1);
}`;

      generatedCode = `${httpImports}\n\n${optionsCode}\n\n${defaultFuncCode}`;
      isGenerating = false;
      
      const projCode = projects.find(p => (p.id || p.project_id) === selectedProjectId)?.project_code || 'Project';
      addPerfHistory({
          id: Date.now(),
          name: testName,
          scriptFileName: scriptFileName,
          project_id: selectedProjectId,
          project_code: projCode,
          vus, duration, rampUp, rampDown,
          enableThresholds,
          thresholds: JSON.parse(JSON.stringify(thresholds)),
          code: generatedCode,
          date: new Date().toISOString()
      });
      
      toast("สร้างสคริปต์ K6 สำเร็จ และบันทึกประวัติแล้ว", "success");
    }, 2000);
  }

  function copyCode() {
    if (generatedCode) {
      navigator.clipboard.writeText(generatedCode);
      toast("คัดลอกสคริปต์ไปยังคลิปบอร์ดแล้ว", "success");
    }
  }

  function downloadCode() {
    if (generatedCode) {
      const blob = new Blob([generatedCode], { type: 'text/javascript' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      const projCode = projects.find(p => (p.id || p.project_id) === selectedProjectId)?.project_code || 'test';
      a.download = scriptFileName.trim() ? (scriptFileName.trim().endsWith('.js') ? scriptFileName.trim() : `${scriptFileName.trim()}.js`) : `k6_performance_test_${projCode}.js`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    }
  }
  function selectProject(p) {
    selectedProjectStore.set(p);
  }

  function handleModalKeydown(e) {
    if (e.key === "Escape") {
      if (showSnifferModal) {
        showSnifferModal = false;
      } else if (showAnalyticModal && !isAnalyzing) {
        showAnalyticModal = false;
      }
    }
  }
</script>

<svelte:window on:keydown={handleModalKeydown} />

<div class="perf-container" in:fade>
  {#if !$selectedProjectStore}
    <ProjectSelection 
      {projects} 
      agent={qaAgent}
      title="QA Performance"
      subtitle="กรุณาเลือกโครงการที่ต้องการ เพื่อเริ่มสร้าง Performance Test Script ร่วมกับ ดร.เวคิน สมรรถนะเลิศ" 
      on:select={(e) => selectProject(e.detail)} 
    />
  {:else}
  <!-- MAIN QA PERFORMANCE SCREEN -->
  <div class="top-nav">
    <button type="button" class="btn-back" style="background: transparent; border: none; color: #a78bfa; font-size: 14px; display: flex; align-items: center; gap: 8px; cursor: pointer;" on:click={() => { selectedProjectStore.set(null); }}>
      <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" viewBox="0 0 16 16">
        <path fill-rule="evenodd" d="M11.354 1.646a.5.5 0 0 1 0 .708L5.707 8l5.647 5.646a.5.5 0 0 1-.708.708l-6-6a.5.5 0 0 1 0-.708l6-6a.5.5 0 0 1 .708 0z"/>
      </svg>
      ย้อนกลับไปหน้าเลือกโครงการ
    </button>
  </div>

  <div class="perf-header">
    <div class="perf-header-main">
      <div class="header-icon">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"></path></svg>
      </div>
      <div class="header-text">
        <div class="header-title-row">
          <h2>Performance AIAgent</h2>
          <QAAgentBadge agent={qaAgent} variant="header" popoverAlign="left" />
          <div class="project-pill">
            โครงการปัจจุบัน: <strong style="color: #a78bfa; margin-left: 6px;">{$selectedProjectStore.project_code} - {$selectedProjectStore.name || $selectedProjectStore.project_name}</strong>
          </div>
        </div>
        <p style="margin-top: 4px;">สร้าง K6 Performance Test Script แบบอัตโนมัติจาก API Collection ของคุณ</p>
      </div>
    </div>
    <button type="button" class="btn-primary analytic-btn" on:click={openAnalyticModal}>
      <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" viewBox="0 0 16 16">
        <path d="M12.5 10a.5.5 0 0 1 .5.5v3a.5.5 0 0 1-1 0v-3a.5.5 0 0 1 .5-.5zm-4-4a.5.5 0 0 1 .5.5v7a.5.5 0 0 1-1 0v-7a.5.5 0 0 1 .5-.5zm-4 2a.5.5 0 0 1 .5.5v5a.5.5 0 0 1-1 0v-5a.5.5 0 0 1 .5-.5z"/>
        <path d="M0 2a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H2a2 2 0 0 1-2-2V2zm15 2h-4v3h4V4zm0 4h-4v3h4V8zm0 4h-4v3h3a1 1 0 0 0 1-1v-2zm-5 3v-3H6v3h4zm-5 0v-3H1v2a1 1 0 0 0 1 1h3zm-4-4h4V8H1v3zm0-4h4V4H1v3zm5-3v3h4V4H6z"/>
      </svg>
      Performance Analytic
    </button>
  </div>

  <div class="perf-content">
    <div class="config-panel glass-panel">
      <h3>การตั้งค่า (Test Configuration)</h3>
      
      <div class="form-group">
        <label>ชื่อการทดสอบ (Test Name)</label>
        <input type="text" bind:value={testName} placeholder="e.g. Load Test - Login Flow" />
      </div>

      <div class="form-group">
        <label>ชื่อไฟล์สคริปต์ (Script File Name)</label>
        <input type="text" bind:value={scriptFileName} placeholder="e.g. login_load_test.js" />
        <span class="help-text">ชื่อไฟล์ที่จะดาวน์โหลด (ค่าเริ่มต้น: k6_performance_test.js)</span>
      </div>

      <!-- Target Project is handled globally -->
        <div class="form-group" in:slide>
          <label>รูปแบบสคริปต์ (Script Type)</label>
          <CustomSelect 
            bind:value={scriptType} 
            options={scriptTypeOptions} 
          />
        </div>

        <div class="form-group" in:slide>
          <div class="api-toolbar-row">
            <label style="margin-bottom: 0;">เลือก API ที่ต้องการนำไปสร้าง Script</label>
            <div class="api-toolbar-actions">
              <button type="button" class="btn-sm" style="background: rgba(168, 85, 247, 0.15); border: 1px solid rgba(168, 85, 247, 0.35); color: #c084fc; border-radius: 6px; padding: 3px 8px; font-size: 11px; cursor: pointer; display: flex; align-items: center; gap: 4px;" on:click={openSnifferModal}>
                🔍 แกะ API จากเว็บ
              </button>
              <button type="button" class="btn-sm" style="background: linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%); border: none; color: white; border-radius: 6px; padding: 3px 10px; font-size: 11px; cursor: pointer; display: flex; align-items: center; gap: 4px;" on:click={() => showExtensionModal = true}>
                🧩 Chrome Extension Live Sync
              </button>
            </div>
          </div>
          {#if isLoadingEndpoints}
            <div class="api-loading-state">
              <div class="spinner-sm"></div>
              <span>กำลังดึงรายการ API ของโครงการ...</span>
            </div>
          {:else if apiEndpoints.length === 0}
            <div class="api-empty-state">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="28" height="28" style="color: #94a3b8; margin-bottom: 6px;">
                <circle cx="12" cy="12" r="10"></circle>
                <line x1="12" y1="8" x2="12" y2="12"></line>
                <line x1="12" y1="16" x2="12.01" y2="16"></line>
              </svg>
              <div style="font-size: 13px; font-weight: 600; color: #cbd5e1;">ไม่พบ API ในโครงการนี้</div>
              <div style="font-size: 11px; color: #94a3b8; margin-top: 2px;">
                สามารถคลิก <strong>"🔍 แกะ API จากเว็บ"</strong> หรือ <strong>"🧩 Chrome Extension Live Sync"</strong> เพื่อสแกนและนำเข้า API ได้
              </div>
            </div>
          {:else}
            <div class="api-list">
              {#each apiEndpoints as api}
                <label class="api-item" class:selected={selectedEndpointIds.includes(api.id)}>
                  {#if scriptType === 'single'}
                    <input type="radio" name="api_selection" value={api.id} 
                           checked={selectedEndpointIds[0] == api.id} 
                           on:change={() => selectedEndpointIds = [api.id]} />
                  {:else}
                    <input type="checkbox" value={api.id} bind:group={selectedEndpointIds} />
                  {/if}
                  <span class="method {api.method.toLowerCase()}">{api.method}</span>
                  <span class="path">{api.path}</span>
                  <span class="name" title={api.name}>({api.name})</span>
                  {#if api.source}
                    <span class="badge-source">{api.source}</span>
                  {/if}
                </label>
              {/each}
            </div>
            <div class="api-list-footer">
              <span class="api-count">พบทั้งหมด {apiEndpoints.length} รายการ API</span>
              {#if scriptType === 'scenario'}
                <div style="display: flex; gap: 8px;">
                  <button type="button" class="btn-text-action" on:click={() => selectedEndpointIds = apiEndpoints.map(a => a.id)}>เลือกทั้งหมด</button>
                  <button type="button" class="btn-text-action" on:click={() => selectedEndpointIds = []}>ล้างการเลือก</button>
                </div>
              {/if}
            </div>
          {/if}
        </div>

      <div class="params-grid">
        <div class="form-group">
          <label>Virtual Users (VUs)</label>
          <input type="number" bind:value={vus} min="1" placeholder="e.g. 100" />
          <span class="help-text">จำนวนผู้ใช้งานจำลองพร้อมกัน</span>
        </div>
        
        <div class="form-group">
          <label>Duration (วินาที)</label>
          <input type="number" bind:value={duration} min="1" placeholder="e.g. 60" />
          <span class="help-text">ระยะเวลาการยิงโหลดหลัก</span>
        </div>
        
        <div class="form-group">
          <label>Ramp-up (วินาที)</label>
          <input type="number" bind:value={rampUp} min="0" placeholder="e.g. 10" />
          <span class="help-text">เวลาไต่ระดับจาก 0 ไปถึง VUs ที่ตั้งไว้</span>
        </div>
        
        <div class="form-group">
          <label>Ramp-down (วินาที)</label>
          <input type="number" bind:value={rampDown} min="0" placeholder="e.g. 10" />
          <span class="help-text">เวลาลดระดับจาก VUs กลับเป็น 0</span>
        </div>
      </div>

      <!-- Thresholds & SLA Criteria Section -->
      <div class="thresholds-section" in:slide>
        <div class="thresholds-header">
          <div class="title-with-toggle">
            <label class="switch">
              <input type="checkbox" bind:checked={enableThresholds} />
              <span class="slider"></span>
            </label>
            <div class="header-titles">
              <span class="section-title">🎯 เกณฑ์การทดสอบผ่าน (Pass/Fail Thresholds)</span>
              <span class="help-text">กำหนดเงื่อนไข SLA สำหรับประเมินว่าการทดสอบผ่านหรือตก</span>
            </div>
          </div>
          {#if enableThresholds}
            <div class="preset-badges">
              <button type="button" class="preset-badge" on:click={() => applyThresholdPreset('standard')} title="Status 200 >= 90%, Failed <= 5%, p95 <= 500ms">
                Standard (90%)
              </button>
              <button type="button" class="preset-badge" on:click={() => applyThresholdPreset('strict')} title="Status 200 >= 99%, Failed <= 1%, p95 <= 200ms">
                Strict (99%)
              </button>
              <button type="button" class="preset-badge" on:click={() => applyThresholdPreset('stress')} title="Status 200 >= 80%, Failed <= 15%, max <= 5000ms">
                Stress Test
              </button>
            </div>
          {/if}
        </div>

        {#if enableThresholds}
          <div class="threshold-rules-list" transition:slide>
            {#if thresholds.length === 0}
              <div class="empty-rules">
                <span>ยังไม่มีเกณฑ์ที่กำหนด คลิก "+ เพิ่มเกณฑ์ Threshold" เพื่อเริ่มต้น</span>
              </div>
            {:else}
              {#each thresholds as rule, index (rule.id)}
                <div class="rule-card" class:disabled={!rule.enabled}>
                  <div class="rule-header-row">
                    <label class="rule-enable-cb">
                      <input type="checkbox" bind:checked={rule.enabled} />
                      <span class="rule-num">เงื่อนไข #{index + 1}</span>
                    </label>
                    <button type="button" class="btn-del-rule" on:click={() => removeThresholdRule(rule.id)} title="ลบเงื่อนไขนี้" aria-label="ลบเงื่อนไขนี้">
                      ✕
                    </button>
                  </div>
                  <div class="rule-controls-grid">
                    <div class="control-item metric-select">
                      <label>Metric / ตัววัด</label>
                      <select bind:value={rule.metric} on:change={() => handleMetricChange(rule)}>
                        {#each thresholdMetricOptions as opt}
                          <option value={opt.value}>{opt.label}</option>
                        {/each}
                      </select>
                    </div>
                    <div class="control-item op-select">
                      <label>เงื่อนไข</label>
                      <select bind:value={rule.operator}>
                        {#each thresholdOperatorOptions as op}
                          <option value={op.value}>{op.label}</option>
                        {/each}
                      </select>
                    </div>
                    <div class="control-item val-input">
                      <label>ค่าเป้าหมาย ({rule.unit})</label>
                      <div class="input-with-unit">
                        <input type="number" bind:value={rule.value} min="0" step={rule.unit === '%' ? '1' : '10'} />
                        <span class="unit-tag">{rule.unit}</span>
                      </div>
                    </div>
                  </div>
                  <div class="rule-preview-badge">
                    {#if rule.metric === 'http_req_status_200'}
                      <span>✅ อัตรา Status 200 ต้อง <strong>{rule.operator} {rule.value}%</strong></span>
                    {:else if rule.metric === 'http_req_failed'}
                      <span>⚠️ อัตรา Error ต้อง <strong>{rule.operator} {rule.value}%</strong></span>
                    {:else if rule.metric.includes('duration')}
                      <span>⚡ เวลาตอบสนอง ({rule.metric.replace('http_req_duration_', '')}) ต้อง <strong>{rule.operator} {rule.value} ms</strong></span>
                    {:else}
                      <span>🎯 {rule.metric} <strong>{rule.operator} {rule.value} {rule.unit}</strong></span>
                    {/if}
                  </div>
                </div>
              {/each}
            {/if}

            <div class="threshold-actions">
              <button type="button" class="btn-add-rule" on:click={addThresholdRule}>
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><line x1="12" y1="5" x2="12" y2="19"></line><line x1="5" y1="12" x2="19" y2="12"></line></svg>
                + เพิ่มเกณฑ์ Threshold
              </button>
            </div>
          </div>
        {/if}
      </div>

      <button class="btn-primary generate-btn" on:click={generateScript} disabled={isGenerating}>
        {#if isGenerating}
          <div class="spinner"></div> กำลังสร้างสคริปต์ด้วย AI...
        {:else}
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18"><path d="M12 2v20M17 5H9.5a3.5 3.5 0 000 7h5a3.5 3.5 0 010 7H6"></path></svg>
          สร้าง K6 Script
        {/if}
      </button>
    </div>

    <div class="result-panel glass-panel">
      <div class="result-header">
        <h3>สคริปต์ที่สร้าง (Generated K6 Script)</h3>
        {#if generatedCode}
          <div class="action-buttons" in:fade>
            <button class="btn-icon" on:click={copyCode} title="Copy Code">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path></svg>
              Copy
            </button>
            <button class="btn-icon primary" on:click={downloadCode} title="Download .js">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="7 10 12 15 17 10"></polyline><line x1="12" y1="15" x2="12" y2="3"></line></svg>
              Download
            </button>
          </div>
        {/if}
      </div>

      <div class="code-container">
        {#if isGenerating}
          <div class="loading-state">
            <div class="spinner-large"></div>
            <p>AI กำลังวิเคราะห์ API Collection และเขียนโค้ด...</p>
          </div>
        {:else if generatedCode}
          <pre class="code-block"><code>{generatedCode}</code></pre>
        {:else}
          <div class="empty-state">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"></path></svg>
            <p>กรุณากำหนดค่าและกด "สร้าง K6 Script"</p>
          </div>
        {/if}
      </div>
    </div>
  </div>
  {/if}
</div>

{#if showAnalyticModal}
  <div class="modal-backdrop" transition:fade={{ duration: 150 }} on:click|self={() => { if (!isAnalyzing) showAnalyticModal = false; }}>
    <div
      class="analytic-modal"
      role="dialog"
      aria-modal="true"
      aria-labelledby="analytic-modal-title"
      on:click|stopPropagation
    >
      <div class="modal-header">
        <h2 id="analytic-modal-title"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="20" height="20"><path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"></path></svg> Performance Analytic AI</h2>
        <button type="button" class="btn-close" aria-label="ปิดหน้าต่าง" on:click={() => { if (!isAnalyzing) showAnalyticModal = false; }}>&times;</button>
      </div>

      <div class="modal-content">
        {#if isAnalyzing}
          <div class="loading-state">
            <SpectraLoading 
              title="AI กำลังวิเคราะห์เอกสาร..." 
              status="กรุณารอสักครู่ ระบบกำลังสร้างแบบทดสอบตาม Requirement" 
              size="compact"
            />
          </div>
        {:else if showAnalyticResult}
          <div class="result-state">
            <div class="result-summary-box">
              <span class="highlight">{generatedAnalyticScripts.length}</span> Scripts Generated
            </div>
            <p class="subtitle">เลือก Script ที่ต้องการนำไปใช้งาน</p>
            
            <div class="scripts-list">
              {#each generatedAnalyticScripts as script}
                <label class="script-item" class:selected={script.selected}>
                  <input type="checkbox" bind:checked={script.selected} />
                  <div class="script-info">
                    <div class="script-name">{script.name}</div>
                    <div class="script-desc">{script.description}</div>
                  </div>
                </label>
              {/each}
            </div>
            
            <div class="modal-footer">
              <button type="button" class="btn-outline" on:click={() => showAnalyticResult = false}>ย้อนกลับ</button>
              <button type="button" class="btn-primary" on:click={saveAnalyticScripts}>บันทึก Script ({generatedAnalyticScripts.filter(s => s.selected).length})</button>
            </div>
          </div>
        {:else}
          <!-- Configuration State -->
          <div class="form-group">
            <label>เลือกเอกสารที่เกี่ยวข้อง (Requirement / UAT)</label>
            <div class="docs-list">
              {#if kbDocuments.length === 0}
                <div class="empty-list">ไม่พบเอกสารในโครงการนี้</div>
              {:else}
                {#each kbDocuments as doc}
                  <label class="doc-checkbox">
                    <input type="checkbox" value={doc.id} bind:group={selectedDocs} />
                    <span>{doc.name}</span>
                  </label>
                {/each}
              {/if}
            </div>
          </div>
          
          <div class="form-group" style="margin-top: 20px;">
            <label>เลือก Skill AI สำหรับการวิเคราะห์</label>
            <select class="custom-select" bind:value={selectedAnalyticSkill}>
              <option value="" disabled>-- เลือก Skill --</option>
              {#each analyticSkills as skill}
                <option value={skill.skill_id}>{skill.skill_name}</option>
              {/each}
            </select>
          </div>
          
          <div class="modal-footer" style="margin-top: 30px;">
            <button type="button" class="btn-primary" style="width: 100%;" disabled={selectedDocs.length === 0 || !selectedAnalyticSkill} on:click={runAnalytic}>
              วิเคราะห์และสร้าง Script อัตโนมัติ
            </button>
          </div>
        {/if}
      </div>
    </div>
  </div>
{/if}

<ExtensionSyncModal bind:showModal={showExtensionModal} projectId={selectedProjectId} on:synced={handleExtensionSynced} />

<!-- Web API Sniffer Modal -->
{#if showSnifferModal}
<div class="modal-backdrop" transition:fade={{duration: 200}} on:click|self={() => showSnifferModal = false}>
  <div
    class="modal-card sniffer-modal-card"
    role="dialog"
    aria-modal="true"
    aria-labelledby="sniffer-modal-title"
    transition:slide={{duration: 200}}
    on:click|stopPropagation
  >
    <div class="sniffer-modal-header">
      <div style="min-width: 0;">
        <h3 id="sniffer-modal-title" style="margin: 0; font-size: 1.2rem; color: var(--text-main, #f8fafc);">🔍 แกะ API จากหน้าเว็บ (Web Network API Sniffer)</h3>
        <p style="font-size: 0.85rem; color: var(--text-muted, #94a3b8); margin: 4px 0 0 0;">สแกน Network Calls บนหน้าเว็บและดึง Endpoints เพื่อนำมาสร้าง K6 Performance Script</p>
      </div>
      <button type="button" class="btn-close" aria-label="ปิดหน้าต่าง" on:click={() => showSnifferModal = false}>✕</button>
    </div>

    <!-- URL Input & Scan Action -->
    <div class="sniffer-url-row">
      <input type="text" style="flex: 1; min-width: 200px; background: rgba(0,0,0,0.3); border: 1px solid rgba(255,255,255,0.15); border-radius: 8px; padding: 10px 14px; color: white;" bind:value={targetSniffUrl} placeholder="http://localhost:5173 หรือ URL ของหน้าเว็บที่ต้องการสแกน" />
      <button type="button" class="btn-primary" style="background: linear-gradient(135deg, #8b5cf6 0%, #6d28d9 100%); border: none; min-width: 140px; padding: 10px 16px; border-radius: 8px; color: white; font-weight: 600; cursor: pointer;" disabled={isSniffing} on:click={runWebSniffer}>
        {#if isSniffing}
          สแกน...
        {:else}
          🔍 สแกนหา API
        {/if}
      </button>
    </div>

    <!-- Results Table -->
    {#if sniffedEndpoints.length > 0}
      <div class="sniffer-table-wrap">
        <table style="width: 100%; border-collapse: collapse; font-size: 0.85rem; text-align: left;">
          <thead>
            <tr style="background: rgba(30, 41, 59, 0.8); border-bottom: 1px solid rgba(255,255,255,0.1); color: #cbd5e1;">
              <th style="padding: 10px 14px; width: 40px; text-align: center;">
                <input type="checkbox" aria-label="เลือกทั้งหมด" checked={selectedSniffIds.length === sniffedEndpoints.length} on:change={(e) => selectedSniffIds = e.target.checked ? sniffedEndpoints.map(item => item.id) : []} />
              </th>
              <th style="padding: 10px 14px;">Method</th>
              <th style="padding: 10px 14px;">API Name</th>
              <th style="padding: 10px 14px;">Endpoint Path</th>
              <th style="padding: 10px 14px; text-align: center;">Status</th>
            </tr>
          </thead>
          <tbody>
            {#each sniffedEndpoints as item}
              {@const mLower = (item.method || 'GET').toLowerCase()}
              {@const statusCode = item.status || 200}
              <tr style="border-bottom: 1px solid rgba(255,255,255,0.04); color: #e2e8f0;">
                <td style="padding: 10px 14px; text-align: center;">
                  <input type="checkbox" value={item.id} bind:group={selectedSniffIds} />
                </td>
                <td style="padding: 10px 14px;">
                  <span class="sniffer-method {mLower}">{(item.method || 'GET').toUpperCase()}</span>
                </td>
                <td style="padding: 10px 14px; font-weight: 500;">{item.name}</td>
                <td style="padding: 10px 14px; font-family: monospace; color: #a78bfa;">{item.path}</td>
                <td style="padding: 10px 14px; text-align: center; white-space: nowrap; font-weight: 600; color: {statusCode >= 400 ? '#f87171' : '#34d399'};">
                  {statusCode}{statusCode < 400 ? ' OK' : ' ERR'}
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
    {:else if isSniffing}
      <div style="padding: 40px 20px; text-align: center; color: #a78bfa;">
        <div>กำลังแกะ Network API Endpoints จากหน้าเว็บ...</div>
      </div>
    {:else}
      <div style="padding: 30px 20px; text-align: center; color: var(--text-dim, #8494aa); background: rgba(15,23,42,0.4); border-radius: 8px; border: 1px dashed rgba(255,255,255,0.08); margin-bottom: 20px;">
        กดปุ่ม "🔍 สแกนหา API" เพื่อดึง API Endpoints จากหน้าเว็บอัตโนมัติ
      </div>
    {/if}

    <div style="display: flex; justify-content: flex-end; gap: 10px; flex-wrap: wrap;">
      <button type="button" class="btn-outline" on:click={() => showSnifferModal = false}>ปิด</button>
      <button type="button" class="btn-primary" style="padding: 10px 20px; border-radius: var(--radius-md); background: linear-gradient(135deg, #10b981 0%, #059669 100%); border: none; color: white; font-weight: 600; cursor: pointer;" disabled={selectedSniffIds.length === 0} on:click={importSelectedSniffedApis}>
        📥 นำเข้า ({selectedSniffIds.length}) API เข้าสู่ List
      </button>
    </div>
  </div>
</div>
{/if}

<style>
  /* Main QA Performance Styles */
  .perf-container {
    padding: 20px 24px;
    width: 100%;
    max-width: 100%;
    box-sizing: border-box;
    height: 100%;
    display: flex;
    flex-direction: column;
    gap: 24px;
    overflow-y: auto;
  }

  .analytic-btn {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 10px 20px;
    font-size: 14px;
    font-weight: 600;
    border-radius: 8px;
    background: linear-gradient(135deg, #a855f7, #7c3aed);
    color: white;
    border: none;
    cursor: pointer;
    box-shadow: 0 4px 12px rgba(124, 58, 237, 0.2);
    transition: all 0.2s ease;
    flex-shrink: 0;
  }
  .analytic-btn:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 16px rgba(124, 58, 237, 0.3);
  }

  .perf-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    width: 100%;
  }

  .perf-header-main {
    display: flex;
    align-items: center;
    gap: 16px;
    min-width: 0;
    flex: 1 1 320px;
  }

  .header-icon {
    width: 48px;
    height: 48px;
    background: linear-gradient(135deg, rgba(234, 179, 8, 0.2), rgba(234, 179, 8, 0.05));
    border: 1px solid rgba(234, 179, 8, 0.3);
    border-radius: 12px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #facc15;
    flex-shrink: 0;
  }

  .header-icon svg {
    width: 24px;
    height: 24px;
  }

  .header-text {
    display: flex;
    flex-direction: column;
    justify-content: center;
    min-width: 0;
  }

  .header-title-row {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px 16px;
  }

  .project-pill {
    font-size: 13px;
    color: #cbd5e1;
    background: rgba(15, 23, 42, 0.4);
    padding: 4px 10px;
    border-radius: 8px;
    border: 1px solid rgba(255, 255, 255, 0.05);
    display: inline-flex;
    align-items: center;
    flex-wrap: wrap;
    max-width: 100%;
  }

  .header-text h2 {
    margin: 0;
    font-size: 24px;
    font-weight: 600;
    color: var(--text-main, #f8fafc);
    font-family: var(--font-en);
  }

  .header-text p {
    margin: 0;
    font-size: 14px;
    color: var(--text-muted);
  }

  .api-toolbar-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    margin-bottom: 4px;
  }

  .api-toolbar-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }

  .perf-content {
    display: grid;
    grid-template-columns: minmax(340px, 410px) minmax(0, 1fr);
    gap: 24px;
    flex: 1;
    min-height: 0;
  }

  .glass-panel {
    background: var(--glass-bg);
    border: 1px solid var(--glass-border);
    border-radius: var(--radius-lg);
    padding: 20px 24px;
    display: flex;
    flex-direction: column;
    gap: 16px;
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.2);
  }

  .config-panel {
    overflow-y: auto;
    overflow-x: hidden;
    min-width: 0;
  }
  
  .config-panel::-webkit-scrollbar {
    width: 6px;
  }
  
  .config-panel::-webkit-scrollbar-track {
    background: transparent;
  }
  
  .config-panel::-webkit-scrollbar-thumb {
    background: rgba(148, 163, 184, 0.3);
    border-radius: 4px;
  }
  
  .config-panel::-webkit-scrollbar-thumb:hover {
    background: rgba(148, 163, 184, 0.5);
  }

  h3 {
    margin: 0;
    font-size: 16px;
    font-weight: 600;
    color: #e2e8f0;
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .form-group {
    display: flex;
    flex-direction: column;
    gap: 8px;
    min-width: 0;
  }

  .form-group label {
    font-size: 13px;
    font-weight: 500;
    color: #cbd5e1;
  }

  .form-group select, .form-group input {
    background: rgba(15, 23, 42, 0.5);
    border: 1px solid rgba(148, 163, 184, 0.2);
    color: #fff;
    padding: 8px 12px;
    border-radius: var(--radius-md);
    font-size: 14px;
    transition: all 0.2s;
    width: 100%;
    box-sizing: border-box;
  }

  .form-group select:focus, .form-group input:focus {
    outline: none;
    border-color: #facc15;
    box-shadow: 0 0 0 2px rgba(234, 179, 8, 0.15);
  }

  .form-group select:focus-visible, .form-group input:focus-visible {
    outline: 2px solid var(--primary, #6366f1);
    outline-offset: 2px;
  }

  .help-text {
    font-size: 11px;
    color: var(--text-muted);
  }

  .params-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 16px;
    padding-top: 12px;
    border-top: 1px dashed var(--glass-border);
  }

  /* Thresholds Section Styles */
  .thresholds-section {
    display: flex;
    flex-direction: column;
    gap: 12px;
    padding: 14px;
    background: rgba(15, 23, 42, 0.45);
    border: 1px solid rgba(168, 85, 247, 0.25);
    border-radius: var(--radius-md);
    margin-top: 4px;
  }

  .thresholds-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
  }

  .title-with-toggle {
    display: flex;
    align-items: center;
    gap: 10px;
  }

  .header-titles {
    display: flex;
    flex-direction: column;
  }

  .section-title {
    font-size: 13.5px;
    font-weight: 600;
    color: #f1f5f9;
  }

  /* Switch Toggle */
  .switch {
    position: relative;
    display: inline-block;
    width: 36px;
    height: 20px;
    flex-shrink: 0;
  }

  .switch input {
    opacity: 0;
    width: 0;
    height: 0;
  }

  .slider {
    position: absolute;
    cursor: pointer;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background-color: rgba(100, 116, 139, 0.5);
    transition: .3s;
    border-radius: 20px;
  }

  .slider:before {
    position: absolute;
    content: "";
    height: 14px;
    width: 14px;
    left: 3px;
    bottom: 3px;
    background-color: white;
    transition: .3s;
    border-radius: 50%;
  }

  input:checked + .slider {
    background-color: #8b5cf6;
  }

  input:checked + .slider:before {
    transform: translateX(16px);
  }

  .switch input:focus-visible + .slider {
    outline: 2px solid var(--primary, #6366f1);
    outline-offset: 2px;
  }

  .preset-badges {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
  }

  .preset-badge {
    background: rgba(168, 85, 247, 0.12);
    border: 1px solid rgba(168, 85, 247, 0.3);
    color: #d8b4fe;
    padding: 3px 8px;
    font-size: 11px;
    border-radius: 6px;
    cursor: pointer;
    transition: all 0.2s;
  }

  .preset-badge:hover {
    background: rgba(168, 85, 247, 0.25);
    border-color: #c084fc;
    color: #fff;
  }

  .threshold-rules-list {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }

  .empty-rules {
    text-align: center;
    padding: 14px;
    color: var(--text-muted);
    font-size: 12px;
    background: rgba(0, 0, 0, 0.2);
    border-radius: 6px;
  }

  .rule-card {
    background: rgba(30, 41, 59, 0.5);
    border: 1px solid rgba(148, 163, 184, 0.2);
    border-radius: 8px;
    padding: 10px 12px;
    display: flex;
    flex-direction: column;
    gap: 8px;
    transition: all 0.2s;
  }

  .rule-card.disabled {
    opacity: 0.5;
    background: rgba(15, 23, 42, 0.3);
  }

  .rule-card:hover {
    border-color: rgba(168, 85, 247, 0.4);
  }

  .rule-header-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .rule-enable-cb {
    display: flex;
    align-items: center;
    gap: 8px;
    cursor: pointer;
    font-size: 12px;
    color: #e2e8f0;
    font-weight: 500;
  }

  .rule-enable-cb input {
    accent-color: #8b5cf6;
    cursor: pointer;
  }

  .rule-num {
    color: #a78bfa;
    font-weight: 600;
  }

  .btn-del-rule {
    background: transparent;
    border: none;
    color: #94a3b8;
    cursor: pointer;
    font-size: 13px;
    padding: 2px 6px;
    border-radius: 4px;
    line-height: 1;
  }

  .btn-del-rule:hover {
    color: #ef4444;
    background: rgba(239, 68, 68, 0.15);
  }

  .rule-controls-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
  }

  .rule-controls-grid .metric-select {
    grid-column: 1 / -1;
  }

  @media (max-width: 480px) {
    .rule-controls-grid {
      grid-template-columns: 1fr;
    }
  }

  .control-item {
    display: flex;
    flex-direction: column;
    gap: 4px;
    min-width: 0;
  }

  .control-item label {
    font-size: 10.5px;
    color: #94a3b8;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }

  .rule-controls-grid select,
  .rule-controls-grid input {
    background-color: rgba(15, 23, 42, 0.7);
    border: 1px solid rgba(148, 163, 184, 0.2);
    color: #fff;
    height: 36px;
    padding: 0 10px;
    border-radius: 8px;
    font-size: 12.5px;
    width: 100%;
    box-sizing: border-box;
  }

  .rule-controls-grid select {
    padding-right: 30px;
  }

  .rule-controls-grid input[type="number"] {
    -moz-appearance: textfield;
    appearance: textfield;
  }

  .rule-controls-grid input[type="number"]::-webkit-outer-spin-button,
  .rule-controls-grid input[type="number"]::-webkit-inner-spin-button {
    -webkit-appearance: none;
    margin: 0;
    display: none;
  }

  .rule-controls-grid select:focus,
  .rule-controls-grid input:focus {
    outline: none;
    border-color: #8b5cf6;
  }

  .rule-controls-grid select:focus-visible,
  .rule-controls-grid input:focus-visible {
    outline: 2px solid var(--primary, #6366f1);
    outline-offset: 2px;
  }

  .input-with-unit {
    position: relative;
    display: flex;
    align-items: center;
  }

  .input-with-unit input {
    padding-right: 34px;
  }

  .unit-tag {
    position: absolute;
    right: 10px;
    font-size: 11px;
    color: #a78bfa;
    font-weight: 600;
    pointer-events: none;
  }

  .rule-preview-badge {
    font-size: 11px;
    color: #cbd5e1;
    background: rgba(0, 0, 0, 0.25);
    padding: 5px 10px;
    border-radius: 6px;
    border: 1px solid rgba(139, 92, 246, 0.3);
  }

  .rule-preview-badge strong {
    color: #facc15;
  }

  .threshold-actions {
    display: flex;
    justify-content: flex-end;
    margin-top: 4px;
  }

  .btn-add-rule {
    display: flex;
    align-items: center;
    gap: 6px;
    background: rgba(139, 92, 246, 0.15);
    border: 1px dashed rgba(139, 92, 246, 0.4);
    color: #c084fc;
    font-size: 12px;
    padding: 6px 12px;
    border-radius: 6px;
    cursor: pointer;
    transition: all 0.2s;
  }

  .btn-add-rule:hover {
    background: rgba(139, 92, 246, 0.25);
    border-color: #a855f7;
    color: #fff;
  }

  .generate-btn {
    margin-top: auto;
    padding: 12px;
    font-size: 15px;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    background: linear-gradient(135deg, #eab308, #ca8a04);
    border: none;
    color: #fff;
    font-weight: 600;
    border-radius: var(--radius-md);
    cursor: pointer;
    transition: all 0.3s;
    box-shadow: 0 4px 14px rgba(234, 179, 8, 0.2);
  }

  .generate-btn:hover:not(:disabled) {
    transform: translateY(-2px);
    box-shadow: 0 6px 20px rgba(234, 179, 8, 0.3);
  }

  .generate-btn:disabled {
    opacity: 0.7;
    cursor: not-allowed;
    background: linear-gradient(135deg, #94a3b8, #64748b);
    box-shadow: none;
  }

  .api-loading-state {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 10px;
    padding: 24px;
    background: rgba(15, 23, 42, 0.3);
    border: 1px dashed rgba(148, 163, 184, 0.2);
    border-radius: var(--radius-md);
    color: #94a3b8;
    font-size: 13px;
  }

  .api-empty-state {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 24px 16px;
    background: rgba(15, 23, 42, 0.3);
    border: 1px dashed rgba(148, 163, 184, 0.2);
    border-radius: var(--radius-md);
  }

  .api-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
    background: rgba(15, 23, 42, 0.3);
    border: 1px solid rgba(148, 163, 184, 0.2);
    border-radius: var(--radius-md);
    padding: 12px;
    max-height: 220px;
    overflow-y: auto;
  }

  .api-list-footer {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-top: 6px;
    font-size: 11px;
    color: #94a3b8;
    padding: 0 4px;
  }

  .api-count {
    color: #a78bfa;
    font-weight: 500;
  }

  .btn-text-action {
    background: transparent;
    border: none;
    color: #a78bfa;
    font-size: 11px;
    cursor: pointer;
    text-decoration: underline;
    padding: 0 4px;
  }
  .btn-text-action:hover {
    color: #c084fc;
  }

  .api-item {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 8px 12px;
    background: rgba(255, 255, 255, 0.03);
    border-radius: 6px;
    cursor: pointer;
    border: 1px solid transparent;
    transition: all 0.2s;
  }

  .api-item:hover {
    background: rgba(255, 255, 255, 0.08);
    border-color: rgba(148, 163, 184, 0.3);
  }

  .api-item.selected {
    background: rgba(168, 85, 247, 0.12);
    border-color: rgba(168, 85, 247, 0.35);
  }

  .api-item input {
    margin: 0;
    width: auto;
    cursor: pointer;
    flex-shrink: 0;
  }

  .badge-source {
    margin-left: auto;
    font-size: 10px;
    padding: 2px 6px;
    border-radius: 4px;
    background: rgba(148, 163, 184, 0.1);
    color: #94a3b8;
    border: 1px solid rgba(148, 163, 184, 0.15);
    white-space: nowrap;
    flex-shrink: 0;
  }

  .method {
    font-size: 11px;
    font-weight: 700;
    padding: 2px 6px;
    border-radius: 4px;
    color: #fff;
    min-width: 42px;
    text-align: center;
    flex-shrink: 0;
  }
  .method.get { background: #3b82f6; }
  .method.post { background: #10b981; }
  .method.put { background: #f59e0b; }
  .method.delete { background: #ef4444; }
  .method.patch { background: #8b5cf6; }
  .method.options, .method.head { background: #64748b; }

  .path {
    font-family: monospace;
    font-size: 13px;
    color: #e2e8f0;
    min-width: 0;
    flex: 1 1 auto;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .name {
    font-size: 12px;
    color: #94a3b8;
    min-width: 0;
    flex: 0 1 160px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .spinner-sm {
    width: 14px;
    height: 14px;
    border: 2px solid rgba(255, 255, 255, 0.2);
    border-top-color: #a78bfa;
    border-radius: 50%;
    animation: spin 0.8s linear infinite;
  }

  .result-panel {
    padding: 20px 24px;
    overflow: hidden;
    min-width: 0;
  }

  .result-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0;
  }

  .action-buttons {
    display: flex;
    gap: 8px;
  }

  .btn-icon {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 6px 12px;
    background: rgba(30, 41, 59, 0.6);
    border: 1px solid rgba(148, 163, 184, 0.2);
    color: #cbd5e1;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 500;
    cursor: pointer;
    transition: all 0.2s;
  }

  .btn-icon:hover {
    background: rgba(30, 41, 59, 0.9);
    color: #fff;
  }

  .btn-icon.primary {
    background: rgba(234, 179, 8, 0.15);
    border-color: rgba(234, 179, 8, 0.3);
    color: #fde047;
  }
  
  .btn-icon.primary:hover {
    background: rgba(234, 179, 8, 0.25);
  }

  .code-container {
    flex: 1;
    background: rgba(15, 23, 42, 0.6);
    border: 1px solid rgba(148, 163, 184, 0.15);
    border-radius: 8px;
    overflow: hidden;
    display: flex;
    position: relative;
  }

  .code-block {
    flex: 1;
    margin: 0;
    padding: 20px;
    overflow: auto;
    font-family: 'JetBrains Mono', 'Fira Code', monospace;
    font-size: 13px;
    line-height: 1.5;
    color: #a5b4fc;
  }

  .empty-state, .loading-state {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 16px;
    color: var(--text-muted);
  }

  .empty-state svg {
    width: 48px;
    height: 48px;
    opacity: 0.5;
  }

  .spinner {
    width: 16px;
    height: 16px;
    border: 2px solid rgba(255,255,255,0.3);
    border-top-color: #fff;
    border-radius: 50%;
    animation: spin 1s linear infinite;
  }

  .spinner-large {
    width: 40px;
    height: 40px;
    border: 3px solid rgba(234, 179, 8, 0.2);
    border-top-color: #facc15;
    border-radius: 50%;
    animation: spin 1s linear infinite;
  }

  @keyframes spin {
    to { transform: rotate(360deg); }
  }

  @media (max-width: 900px) {
    .perf-content {
      grid-template-columns: 1fr;
      flex: none;
    }

    .config-panel,
    .result-panel {
      overflow: visible;
      height: auto;
    }

    .code-container {
      min-height: 320px;
    }
  }
  .custom-select {
    width: 100%;
    background-color: rgba(15, 23, 42, 0.6);
    border: 1px solid var(--glass-border);
    border-radius: 8px;
    color: #fff;
    padding: 10px 34px 10px 16px;
    font-size: 14px;
    appearance: none;
    outline: none;
  }
  .custom-select:focus {
    border-color: #a855f7;
  }

  .btn-outline {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid var(--glass-border-light);
    color: var(--text-main);
    padding: 10px 20px;
    border-radius: var(--radius-md);
    font-size: 14px;
    font-weight: 500;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    transition: background 0.2s, border-color 0.2s;
  }
  .btn-outline:hover {
    background: rgba(255, 255, 255, 0.1);
    border-color: rgba(255, 255, 255, 0.28);
  }

  /* Analytic & Sniffer Modal Styles */
  .modal-backdrop {
    position: fixed;
    inset: 0;
    padding: 16px;
    overflow-y: auto;
    background: rgba(0, 0, 0, 0.75);
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: var(--z-modal, 10000);
  }
  .analytic-modal {
    background: var(--bg2, #12141c);
    border: 1px solid var(--glass-border, rgba(255, 255, 255, 0.08));
    border-radius: 16px;
    width: 100%;
    max-width: 600px;
    max-height: 90vh;
    box-shadow: 0 20px 40px rgba(0, 0, 0, 0.4);
    display: flex;
    flex-direction: column;
    overflow-y: auto;
  }
  .sniffer-modal-card {
    text-align: left;
    max-width: 820px;
    width: 100%;
    max-height: 88vh;
    overflow-y: auto;
    background: rgba(15, 23, 42, 0.96);
    border: 1px solid rgba(168, 85, 247, 0.3);
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.8);
    border-radius: 16px;
    padding: 24px;
  }
  .sniffer-modal-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 12px;
    margin-bottom: 16px;
  }
  .sniffer-url-row {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-bottom: 20px;
  }
  .sniffer-table-wrap {
    max-height: 320px;
    overflow-y: auto;
    overflow-x: auto;
    background: rgba(15, 23, 42, 0.6);
    border: 1px solid var(--glass-border, rgba(255, 255, 255, 0.08));
    border-radius: 8px;
    margin-bottom: 20px;
  }
  .sniffer-method {
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 4px;
    font-size: 11px;
    display: inline-block;
    white-space: nowrap;
  }
  .sniffer-method.get { background: rgba(59, 130, 246, 0.2); color: #60a5fa; }
  .sniffer-method.post { background: rgba(16, 185, 129, 0.2); color: #34d399; }
  .sniffer-method.put { background: rgba(245, 158, 11, 0.2); color: #fbbf24; }
  .sniffer-method.patch { background: rgba(168, 85, 247, 0.2); color: #c084fc; }
  .sniffer-method.delete { background: rgba(239, 68, 68, 0.2); color: #f87171; }
  .sniffer-method.options,
  .sniffer-method.head { background: rgba(148, 163, 184, 0.2); color: #cbd5e1; }

  .modal-header {
    padding: 20px 24px;
    border-bottom: 1px solid var(--glass-border, rgba(255, 255, 255, 0.08));
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    background: rgba(255, 255, 255, 0.02);
  }
  .modal-header h2 {
    margin: 0;
    font-size: 18px;
    display: flex;
    align-items: center;
    gap: 10px;
    color: #c084fc;
  }
  .btn-close {
    background: transparent;
    border: 1px solid transparent;
    color: var(--text-muted);
    font-size: 20px;
    cursor: pointer;
    line-height: 1;
    width: 32px;
    height: 32px;
    border-radius: 8px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    transition: background 0.15s, color 0.15s;
  }
  .btn-close:hover {
    background: rgba(255, 255, 255, 0.08);
    color: #fff;
  }
  .modal-content {
    padding: 24px;
  }
  .docs-list {
    max-height: 200px;
    overflow-y: auto;
    background: rgba(0, 0, 0, 0.2);
    border: 1px solid var(--glass-border, rgba(255, 255, 255, 0.08));
    border-radius: 8px;
    padding: 12px;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .empty-list {
    color: var(--text-muted);
    text-align: center;
    padding: 20px;
  }
  .doc-checkbox {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 8px 12px;
    border-radius: 6px;
    cursor: pointer;
    background: rgba(255,255,255,0.03);
    transition: background 0.2s;
  }
  .doc-checkbox:hover {
    background: rgba(255,255,255,0.08);
  }
  .doc-checkbox input {
    accent-color: #a855f7;
    width: 16px;
    height: 16px;
  }
  .modal-footer {
    display: flex;
    justify-content: flex-end;
    gap: 12px;
    margin-top: 24px;
  }
  
  .result-summary-box {
    text-align: center;
    font-size: 20px;
    margin-bottom: 8px;
    color: #fff;
  }
  .result-summary-box .highlight {
    color: #a855f7;
    font-size: 28px;
    font-weight: bold;
  }
  .subtitle {
    text-align: center;
    color: var(--text-muted);
    margin-bottom: 20px;
  }
  
  .scripts-list {
    display: flex;
    flex-direction: column;
    gap: 12px;
    max-height: 300px;
    overflow-y: auto;
  }
  .script-item {
    display: flex;
    align-items: flex-start;
    gap: 16px;
    padding: 16px;
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid var(--glass-border, rgba(255, 255, 255, 0.08));
    border-radius: 8px;
    cursor: pointer;
    transition: all 0.2s;
  }
  .script-item:hover {
    background: rgba(255, 255, 255, 0.06);
  }
  .script-item.selected {
    background: rgba(168, 85, 247, 0.1);
    border-color: rgba(168, 85, 247, 0.5);
  }
  .script-item input {
    accent-color: #a855f7;
    width: 18px;
    height: 18px;
    margin-top: 2px;
  }
  .script-name {
    font-weight: 600;
    color: #fff;
    margin-bottom: 4px;
  }
  .script-desc {
    font-size: 13px;
    color: var(--text-muted);
    line-height: 1.4;
  }
</style>
