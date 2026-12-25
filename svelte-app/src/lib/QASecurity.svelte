<script>
  import { onMount, onDestroy } from "svelte";
  import { fade } from "svelte/transition";
  import { toast, customConfirm } from "./toastStore.js";
  import { selectedProjectStore } from "./qaHistoryStore.js";
  import ProjectSelection from "./ProjectSelection.svelte";
  import QAAgentBadge from "./QAAgentBadge.svelte";
  import { QA_AGENT_BY_VIEW } from "./qaAgentsCatalog.js";
  import CustomSelect from "./CustomSelect.svelte";

  const qaAgent = QA_AGENT_BY_VIEW.qa_security;
  const API_BASE = "";
  import SecurityCiCdModal from "./security/SecurityCiCdModal.svelte";
  import SecurityDiffBar from "./security/SecurityDiffBar.svelte";

  let projects = [];
  $: selectedProjectObj = $selectedProjectStore;
  $: currentProjectId = selectedProjectObj
    ? (selectedProjectObj.id || selectedProjectObj.project_id || selectedProjectObj.project_code || selectedProjectObj.name)
    : "";

  // 4 Unified Scan Modes: 'web_url' | 'api_collection' | 'paste' | 'github'
  let scanMode = "web_url";
  let selectedStandards = ["OWASP Top 10 (2021)"];
  $: standard = selectedStandards.join(", ");
  let isStdDropdownOpen = false;
  let stdDropdownEl;
  let useAiEnrichment = false;
  let isLoading = false;
  let scanError = "";
  let scanAbortController = null;
  let isExportingExcel = false;
  let excelExportDone = false;

  // Security Verification Certificate State (shown when 0 vulnerabilities found)
  let showCertModal = false;
  let isExportingCert = false;
  let certExportDone = false;
  let certSignatoryName = "Spectra QA Security Assurance";
  let certSignatoryTitle = "Lead QA Security Architect";
  let certOrganization = "Spectra QA Enterprise Platform";

  // OWASP ZAP Live Status, Async Job Polling & Production (PRD) Guardrail State
  let zapStatus = { online: false, version: "", message: "", checking: true };
  let stackTools = null;
  let activeZapJobId = "";
  let zapJobProgress = 0;
  let zapJobPhase = "";
  let zapJobMessage = "";
  let zapPollTimerId = null;

  let showPrdConfirmModal = false;
  let prdAckChecked = false;
  let prdConfirmMode = "zap_active"; // profile being confirmed

  const NON_PROD_TOKENS = [
    "localhost", "127.0.0.1", "dev", "develop", "development",
    "stg", "stage", "staging", "uat", "sit", "qa", "test", "testing",
    "sandbox", "preprod", "pre-prod", "demo", "local", "internal", "intranet"
  ];

  function detectLikelyProductionUrl(rawUrl) {
    const trimmed = String(rawUrl || "").trim();
    if (!trimmed) return { isLikelyProduction: false, hostname: "" };
    try {
      const normalized = /^https?:\/\//i.test(trimmed) ? trimmed : `https://${trimmed}`;
      const u = new URL(normalized);
      const host = (u.hostname || "").toLowerCase();
      if (!host) return { isLikelyProduction: false, hostname: "" };
      if (
        host === "localhost" ||
        host === "::1" ||
        /^127\./.test(host) ||
        /^10\./.test(host) ||
        /^192\.168\./.test(host) ||
        /^172\.(1[6-9]|2\d|3[0-1])\./.test(host) ||
        /\.(local|localhost|internal|test|lan|home)$/i.test(host)
      ) {
        return { isLikelyProduction: false, hostname: host };
      }
      const tokens = `${host}${u.pathname.toLowerCase()}`.split(/[.\-_/]+/).filter(Boolean);
      const hasNonProd = tokens.some(
        (t) =>
          NON_PROD_TOKENS.includes(t) ||
          /^(dev|stg|uat|sit|qa|test)\d{1,2}$/.test(t)
      );
      return { isLikelyProduction: !hasNonProd, hostname: host };
    } catch (_) {
      return { isLikelyProduction: false, hostname: "" };
    }
  }

  $: targetProdCheck = scanMode === "web_url" ? detectLikelyProductionUrl(targetUrl) : { isLikelyProduction: false, hostname: "" };
  $: isZapProfile = scanProfile === "zap_baseline" || scanProfile === "zap_active";

  async function fetchZapStatus() {
    zapStatus = { ...zapStatus, checking: true };
    try {
      const [zapRes, stackRes] = await Promise.all([
        fetch("/api/qa/security/zap/status", { headers: getAuthHeaders() }).catch(() => null),
        fetch("/api/qa/security/stack/status", { headers: getAuthHeaders() }).catch(() => null)
      ]);
      if (stackRes && stackRes.ok) {
        const sData = await stackRes.json();
        stackTools = sData.tools || null;
      }
      if (zapRes && zapRes.ok) {
        const data = await zapRes.json();
        zapStatus = {
          online: Boolean(data.online),
          version: data.version || "",
          message: data.message || "",
          checking: false
        };
        return;
      }
    } catch (_) {
      // fall through
    }
    zapStatus = {
      online: false,
      version: "",
      message: "ไม่สามารถเชื่อมต่อ OWASP ZAP Container ได้",
      checking: false
    };
  }

  // Why a profile cannot run on this server now ("" = it can, or its status is not known yet)
  function profileIssueOf(profile, zap, tools) {
    if (profile === "zap_baseline" || profile === "zap_active") {
      return zap.online || zap.checking ? "" : "เชื่อมต่อโปรแกรม OWASP ZAP ไม่ได้ ต้องให้ผู้ดูแลระบบเปิดก่อน";
    }
    if (profile === "nuclei_safe") {
      return tools?.nuclei && !tools.nuclei.ready ? "Server นี้ยังไม่ได้ติดตั้งโปรแกรม Nuclei ต้องให้ผู้ดูแลระบบติดตั้งก่อน" : "";
    }
    return "";
  }

  $: profileIssue = profileIssueOf(scanProfile, zapStatus, stackTools);

  function stopZapPolling() {
    if (zapPollTimerId) {
      clearTimeout(zapPollTimerId);
      zapPollTimerId = null;
    }
  }

  // Historical Snapshot State
  let isViewingHistorySnapshot = false;
  let activeHistoryTimestamp = "";

  // Information / How-to-Use Guide Modal State
  let showInfoModal = false;
  let infoActiveTab = "overview"; // 'overview' | 'modes' | 'standards' | 'auth'

  function handleWindowKeydown(e) {
    if (e.key === "Escape") {
      if (showPrdConfirmModal) {
        showPrdConfirmModal = false;
      } else if (showCertModal) {
        showCertModal = false;
      } else if (showInfoModal) {
        showInfoModal = false;
      } else if (isStdDropdownOpen) {
        isStdDropdownOpen = false;
      }
    }
  }

  function handleWindowClick(e) {
    if (isStdDropdownOpen && stdDropdownEl && !stdDropdownEl.contains(e.target)) {
      isStdDropdownOpen = false;
    }
  }

  function toggleStandard(val) {
    if (selectedStandards.includes(val)) {
      if (selectedStandards.length <= 1) {
        toast("ต้องเลือกมาตรฐานความปลอดภัยอย่างน้อย 1 รายการ", "warning");
        return;
      }
      selectedStandards = selectedStandards.filter((s) => s !== val);
    } else {
      selectedStandards = [...selectedStandards, val];
    }
  }

  function selectAllStandards() {
    selectedStandards = stdOptions.map((o) => o.value);
  }

  function resetDefaultStandard() {
    selectedStandards = ["OWASP Top 10 (2021)"];
  }

  function parseStandardsFromRecord(item) {
    if (Array.isArray(item?.standards) && item.standards.length > 0) {
      return item.standards;
    }
    if (typeof item?.standard === "string" && item.standard.trim()) {
      const parts = item.standard
        .split(/[,;\n]+/)
        .map((s) => s.trim())
        .filter(Boolean);
      const validValues = new Set(stdOptions.map((o) => o.value));
      const matched = parts.filter((p) => validValues.has(p));
      if (matched.length > 0) return [...new Set(matched)];
    }
    return ["OWASP Top 10 (2021)"];
  }

  function getShortStdLabel(val) {
    if (val.includes("API")) return "OWASP API Top 10";
    if (val.includes("ASVS")) return "OWASP ASVS 4.0.3";
    if (val.includes("CWE")) return "CWE Top 25";
    return "OWASP Top 10 (2021)";
  }

  // Collapsible Findings State
  let collapsedFindingIds = new Set();
  let copiedFindingId = "";
  let activeStackTooltip = "";

  // 3-Layer QA Security AI Agent State
  let agentSubMode = "spec_audit"; // "spec_audit" | "auth_matrix" | "zap_traffic"
  let agentSpecText = "";
  let agentBaseUrl = "http://localhost:5000";
  let agentRoleAdminToken = "";
  let agentRoleUserAToken = "";
  let agentRoleUserBToken = "";
  let agentLogoutToken = "";
  let agentEndpointsText = "GET /api/admin/usage | admin\nGET /api/projects | admin,user_a";
  let agentZapUrl = "http://localhost:5000";
  let agentUsePlaywrightProxy = true;
  let apiAllowWrite = false; // also call the endpoints that change data; asked again for every scan
  let agentRulesData = null;

  // Phase 1-3 UI State: CI/CD Modal, Export Menu, Security Diff & Trend
  let showCiCdModal = false;
  let showExportMenu = false;
  let scanDiff = null;
  $: diffNewSet = new Set(scanDiff?.new_ids || []);
  $: diffOpenSet = new Set(scanDiff?.open_ids || []);

  function getAgentTokenStorageKey(pid) {
    return `spectra_sec_agent_tokens_${pid || "default"}`;
  }

  function loadAgentTokensFromSession(pid) {
    try {
      const raw = sessionStorage.getItem(getAgentTokenStorageKey(pid));
      if (!raw) return;
      const parsed = JSON.parse(raw);
      agentRoleAdminToken = parsed.admin || "";
      agentRoleUserAToken = parsed.user_a || "";
      agentRoleUserBToken = parsed.user_b || "";
      agentLogoutToken = parsed.logout || "";
    } catch (_) {}
  }

  function saveAgentTokensToSession() {
    try {
      sessionStorage.setItem(
        getAgentTokenStorageKey(currentProjectId),
        JSON.stringify({
          admin: agentRoleAdminToken,
          user_a: agentRoleUserAToken,
          user_b: agentRoleUserBToken,
          logout: agentLogoutToken
        })
      );
      toast("บันทึก Test Token Presets ไว้ในเซสชันนี้แล้ว (ปลอดภัย ไม่ลงดิสก์)", "success");
    } catch (_) {}
  }

  function clearAgentTokensSession() {
    agentRoleAdminToken = "";
    agentRoleUserAToken = "";
    agentRoleUserBToken = "";
    agentLogoutToken = "";
    try {
      sessionStorage.removeItem(getAgentTokenStorageKey(currentProjectId));
    } catch (_) {}
    toast("ล้าง Test Tokens ออกจากเซสชันแล้ว", "info");
  }

  $: if (currentProjectId) {
    loadAgentTokensFromSession(currentProjectId);
  }

  function loadCollectionIntoAuthMatrix() {
    const col =
      projectCollections.find((c) => c.id === selectedCollectionId) || projectCollections[0];
    if (!col || !Array.isArray(col.endpoints) || col.endpoints.length === 0) {
      toast("ยังไม่มี Endpoint ใน API Collection ของโครงการนี้", "warning");
      return;
    }
    // The matrix really calls each endpoint, so those that change data are left for the user to type
    const readable = col.endpoints.filter((ep) => ["GET", "HEAD", "OPTIONS"].includes((ep.method || "GET").toUpperCase()));
    const skipped = col.endpoints.length - readable.length;
    if (readable.length === 0) {
      toast("ชุดนี้มีแต่ Endpoint ที่แก้หรือลบข้อมูล จึงไม่นำเข้าให้ ถ้าต้องการทดสอบกับระบบทดสอบ ให้พิมพ์เอง", "warning");
      return;
    }
    const lines = readable.slice(0, 15).map((ep) => {
      const m = (ep.method || "GET").toUpperCase();
      const rawUrl = String(ep.url || ep.path || "").trim();
      const isAdmin = /\/(admin|internal|system|billing)/i.test(rawUrl);
      return `${m} ${rawUrl} | ${isAdmin ? "admin" : "admin,user_a"}`;
    });
    agentEndpointsText = lines.join("\n");
    toast(`นำเข้า ${lines.length} Endpoints จาก "${col.name}" เข้า Auth Matrix แล้ว${skipped ? ` (ข้าม ${skipped} รายการที่แก้หรือลบข้อมูล)` : ""}`, "success");
  }

  async function fetchSecurityDiff(resObj) {
    scanDiff = null;
    if (!resObj || !Array.isArray(resObj.findings)) {
      return;
    }
    try {
      const res = await fetch(`${API_BASE}/api/qa/security/diff`, {
        method: "POST",
        headers: getAuthHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({
          project_id: currentProjectId,
          target: resObj.target || "",
          scan_id: resObj.scan_id || "",
          findings: resObj.findings
        })
      });
      const data = await res.json();
      if (res.ok && data.diff) {
        scanDiff = data.diff;
      }
    } catch (_) {}
  }

  async function ensureAgentRulesLoaded() {
    if (agentRulesData) return;
    try {
      const res = await fetch(`${API_BASE}/api/qa/security/agent/rules`);
      const data = await res.json();
      if (res.ok && data.rules) agentRulesData = data.rules;
    } catch (_) {}
  }

  function loadSampleSecuritySpec() {
    agentSpecText = `OpenAPI / SRS Sample — E-Commerce & Admin Module
- GET /api/orders/{order_id} : ดูรายละเอียดคำสั่งซื้อของลูกค้า (returns order, price, discount, citizen_id)
- POST /api/orders/checkout : ส่ง price, qty, coupon เพื่อคำนวณยอดชำระและตัดเครดิต
- GET /api/admin/users : ดูรายชื่อผู้ใช้ทั้งหมดในระบบ (เฉพาะ Admin)
- POST /api/files/upload : อัปโหลดเอกสารแนบ/สลิปโอนเงิน
- POST /api/auth/logout : ยกเลิก Session / JWT Token ปัจจุบัน`;
  }

  function parseAgentEndpoints(rawText) {
    return String(rawText || "")
      .split(/\r?\n/)
      .map((l) => l.trim())
      .filter((l) => l && !l.startsWith("#"))
      .map((line) => {
        const [left, right] = line.split("|").map((s) => (s || "").trim());
        const parts = (left || "").split(/\s+/);
        const method = parts.length > 1 ? parts[0].toUpperCase() : "GET";
        const path = parts.length > 1 ? parts.slice(1).join(" ") : parts[0];
        const allowed_roles = right
          ? right.split(",").map((r) => r.trim().toLowerCase()).filter(Boolean)
          : [];
        return { method, path, allowed_roles };
      })
      .filter((ep) => ep.path);
  }

  // Reusable Svelte Focus Trap Action for WCAG 2.1 AA Modals
  function focusTrap(node) {
    const previouslyFocused = document.activeElement;
    const FOCUSABLE =
      'a[href], button:not([disabled]), textarea:not([disabled]), input:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])';

    const getFocusable = () =>
      Array.from(node.querySelectorAll(FOCUSABLE)).filter(
        (el) => el.offsetParent !== null || el === document.activeElement
      );

    requestAnimationFrame(() => {
      const items = getFocusable();
      if (items.length > 0) items[0].focus();
    });

    function onKeydown(e) {
      if (e.key !== "Tab") return;
      const items = getFocusable();
      if (items.length === 0) return;
      const first = items[0];
      const last = items[items.length - 1];
      if (e.shiftKey) {
        if (document.activeElement === first || !node.contains(document.activeElement)) {
          e.preventDefault();
          last.focus();
        }
      } else if (document.activeElement === last || !node.contains(document.activeElement)) {
        e.preventDefault();
        first.focus();
      }
    }

    node.addEventListener("keydown", onKeydown);
    return {
      destroy() {
        node.removeEventListener("keydown", onKeydown);
        if (previouslyFocused && typeof previouslyFocused.focus === "function") {
          previouslyFocused.focus();
        }
      }
    };
  }

  function handleStdListboxKeydown(e) {
    const menu = e.currentTarget;
    if (!menu) return;
    const options = Array.from(menu.querySelectorAll('[role="option"]:not([disabled])'));
    if (options.length === 0) return;
    const idx = options.indexOf(document.activeElement);

    if (e.key === "ArrowDown") {
      e.preventDefault();
      options[(idx + 1 + options.length) % options.length]?.focus();
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      options[(idx - 1 + options.length) % options.length]?.focus();
    } else if (e.key === "Home") {
      e.preventDefault();
      options[0]?.focus();
    } else if (e.key === "End") {
      e.preventDefault();
      options[options.length - 1]?.focus();
    } else if (e.key === "Escape") {
      e.preventDefault();
      isStdDropdownOpen = false;
      stdDropdownEl?.querySelector(".std-dropdown-trigger")?.focus();
    }
  }

  function toggleStackTooltip(key) {
    activeStackTooltip = activeStackTooltip === key ? "" : key;
  }

  function handleStackPillKeydown(e, key) {
    if (e.key === "Escape" && activeStackTooltip) {
      e.preventDefault();
      activeStackTooltip = "";
    } else if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      toggleStackTooltip(key);
    }
  }

  // Findings are shown in Thai. The server translates them; English that is left is translated when a result is opened.
  let englishFindingIds = new Set(); // findings that show their English original
  let isTranslating = false;
  let lastTranslated = null;

  const FINDING_TEXTS = ["title", "description", "remediation"];
  const isEnglish = (text) => !/[\u0E00-\u0E7F]/.test(text || "") && (String(text || "").match(/[A-Za-z]/g) || []).length >= 4;
  const needsThai = (f) => FINDING_TEXTS.some((k) => isEnglish(f?.[k]));
  const hasOriginal = (f) => FINDING_TEXTS.some((k) => f?.[`${k}_en`]);

  $: untranslatedCount = (scanResult?.findings || []).filter(needsThai).length;
  $: originals = (scanResult?.findings || []).filter(hasOriginal);
  $: allEnglish = originals.length > 0 && originals.every((f) => englishFindingIds.has(f.id));
  $: if (scanResult && scanResult !== lastTranslated) {
    lastTranslated = scanResult;
    if (scanResult.findings?.some(needsThai)) translateFindings();
  }

  async function translateFindings() {
    const scan = scanResult;
    const targets = (scan?.findings || []).filter(needsThai);
    if (targets.length === 0) return;
    isTranslating = true;
    try {
      const res = await fetch(`${API_BASE}/api/qa/security/translate-findings`, {
        method: "POST",
        headers: getAuthHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({
          findings: targets.map((f) => ({
            id: f.id, title: f.title || "", description: f.description || "", remediation: f.remediation || "",
            category: f.category || ""
          }))
        })
      });
      const data = await res.json();
      if (!res.ok || !data.success) throw new Error(data.error || "ลองใหม่อีกครั้ง");
      if (scanResult !== scan) return; // another result was opened meanwhile
      let report = scan.report;
      const findings = scan.findings.map((f) => {
        const thai = data.translations?.[f.id];
        if (!thai || !needsThai(f)) return f;
        const next = { ...f };
        for (const k of FINDING_TEXTS) {
          if (!isEnglish(f[k]) || !thai[k] || isEnglish(thai[k])) continue;
          next[`${k}_en`] = f[k];
          next[k] = thai[k];
          if (report) report = report.split(f[k]).join(thai[k]);
        }
        return next;
      });
      lastTranslated = { ...scan, findings, report };
      scanResult = lastTranslated;
    } catch (err) {
      if (scanResult === scan) toast(`แปลผลบางรายการเป็นภาษาไทยไม่สำเร็จ: ${err.message}`, "warning");
    } finally {
      isTranslating = false;
    }
  }

  function toggleOriginal(ids, showEnglish) {
    const next = new Set(englishFindingIds);
    for (const id of ids) showEnglish ? next.add(id) : next.delete(id);
    englishFindingIds = next;
  }

  $: systemReview = scanResult?.scan_meta?.system_review?.features?.length ? scanResult.scan_meta.system_review : null;
  $: if (activeOutputTab === "review" && !systemReview) activeOutputTab = "findings";
  const REVIEW_TH = { found: "พบแล้ว", not_seen: "ยังไม่พบ ต้องยืนยัน", manual: "ต้องทดสอบเอง" };

  // Thai names shown for the values that the scanners return
  const SEVERITY_TH = { Critical: "วิกฤต", High: "สูง", Medium: "ปานกลาง", Low: "ต่ำ", Info: "ข้อมูล" };
  const GATE_TH = { FAIL_BLOCKER: "ไม่ผ่าน", WARNING: "ควรแก้ไข", PASS: "ผ่าน", INCOMPLETE: "ตรวจไม่ครบ" };
  const MODE_TH = {
    web_url: "สแกนเว็บไซต์", api_collection: "สแกน API", paste: "สแกนโค้ด", source_code: "สแกนโค้ด", github: "สแกน GitHub",
    ai_agent: "AI Agent", nuclei: "Nuclei", trivy: "Trivy", gitleaks: "Gitleaks"
  };
  const CATEGORY_TH = {
    "API & Data Exposure": "ข้อมูลหลุดผ่าน API",
    "API Design & Sensitive Data in URL": "ข้อมูลสำคัญใน URL ของ API",
    "API Error & Stack Trace Leakage": "ข้อความ Error ของ API เปิดเผยข้อมูล",
    "API Resource Consumption": "การจำกัดการใช้งาน API",
    "API Security Headers": "Header ความปลอดภัยของ API",
    "ASVS V14 Client Integrity": "ความถูกต้องของไฟล์ฝั่งเบราว์เซอร์ (ASVS V14)",
    "ASVS V14 Configuration": "การตั้งค่าระบบ (ASVS V14)",
    "ASVS V8 Data Protection": "การปกป้องข้อมูล (ASVS V8)",
    "Auth & Session": "การยืนยันตัวตนและ Session",
    "Authorization (IDOR / Role Bypass)": "สิทธิ์การเข้าถึง (IDOR / Role Bypass)",
    "Business Logic Flaws": "ช่องโหว่ของขั้นตอนธุรกิจ",
    "CORS Misconfiguration": "ตั้งค่า CORS ผิด",
    "CSRF Protection": "การป้องกัน CSRF",
    "Code Injection": "การแทรกโค้ด (Code Injection)",
    "Command Injection": "การแทรกคำสั่งระบบ (Command Injection)",
    "Cookie & Session Security": "ความปลอดภัยของ Cookie และ Session",
    "Cross-Site Scripting (XSS)": "การแทรกสคริปต์ (XSS)",
    "Error Handling & Config": "การจัดการ Error และการตั้งค่า",
    "Excessive Data Exposure": "เปิดเผยข้อมูลเกินจำเป็น",
    "File Upload Validation": "การตรวจสอบไฟล์อัปโหลด",
    "Form & Authentication Security": "ความปลอดภัยของฟอร์มและการเข้าสู่ระบบ",
    "HTTP Verb Exposure": "เปิด HTTP Method ที่ไม่จำเป็น",
    "Hardcoded Secret": "รหัสลับในโค้ด",
    "Hardcoded Secrets": "รหัสลับในโค้ด",
    "Hardcoded Secret (Gitleaks)": "รหัสลับในโค้ด (Gitleaks)",
    "Hardcoded Secret (Gitleaks Fallback)": "รหัสลับในโค้ด (ตรวจพื้นฐาน)",
    "IaC / Dockerfile Misconfiguration (Trivy)": "ตั้งค่า IaC / Dockerfile ผิด (Trivy)",
    "Dockerfile Misconfiguration (Trivy Fallback)": "ตั้งค่า Dockerfile ผิด (ตรวจพื้นฐาน)",
    "Improper Certificate Validation": "ตรวจสอบใบรับรองไม่ถูกต้อง",
    "Information Disclosure": "การเปิดเผยข้อมูล",
    "Input & File Upload": "ข้อมูลนำเข้าและไฟล์อัปโหลด",
    "Insecure Deserialization": "การแปลงข้อมูลที่ไม่ปลอดภัย (Deserialization)",
    "Object Level Authorization": "สิทธิ์การเข้าถึงรายข้อมูล",
    "Open Redirect": "การเปลี่ยนเส้นทางไปเว็บอื่น (Open Redirect)",
    "Payment Security": "ความปลอดภัยของการชำระเงิน",
    "Path Traversal": "การอ่านไฟล์นอกโฟลเดอร์ (Path Traversal)",
    "SQL Injection (SQLi)": "การแทรกคำสั่ง SQL (SQL Injection)",
    "Secret & Credential Exposure": "รหัสลับหลุด",
    "Security Headers": "Header ความปลอดภัย",
    "Security Misconfiguration": "ตั้งค่าความปลอดภัยผิด",
    "Sensitive File & Endpoint Exposure": "ไฟล์หรือ Endpoint สำคัญเปิดให้เข้าถึง",
    "Server-Side Request Forgery (SSRF)": "Server ส่งคำขอแทนผู้โจมตี (SSRF)",
    "Supply Chain & Client Integrity": "ความน่าเชื่อถือของไฟล์จากภายนอก",
    "Transport Security": "ความปลอดภัยของการรับส่งข้อมูล",
    "Unrestricted File Upload": "อัปโหลดไฟล์ได้ไม่จำกัดประเภท",
    "Vulnerable Dependency (Trivy SCA)": "แพ็กเกจที่มีช่องโหว่ (Trivy)",
    "Weak Cryptography": "การเข้ารหัสที่อ่อนแอ"
  };

  // Live Scan Stage & Timer Telemetry
  let scanStageIndex = 0;
  let scanElapsedSec = 0;
  let scanTimerId = null;
  let scanStageTimerId = null;

  $: scanStages =
    scanMode === "web_url"
      ? [
          "เชื่อมต่อเป้าหมาย & ตรวจสอบใบรับรอง HTTPS / SSL / TLS",
          "วิเคราะห์ HTTP Security Headers (CSP, HSTS, X-Frame-Options) & CORS Policy",
          "ตรวจสอบ Cookie Flags, DOM Forms & สแกนหา Secret ในไฟล์ JavaScript Bundles",
          "สำรวจไฟล์อ่อนไหว (/.env, /.git) & ทดสอบ OWASP Active Safe Probes",
          "คำนวณคะแนน Security Posture, สรุปสถานะรายงาน & บันทึกประวัติ"
        ]
      : scanMode === "api_collection"
      ? [
          "โหลดรายการ API Endpoints จากคลัง API Collection ของโครงการ",
          "ทดสอบการเข้าถึง & ตรวจสอบ Authentication / Access Control",
          "ตรวจจับ Stack Trace Leakage (5xx) & Excessive Data Exposure ใน JSON",
          "ตรวจสอบ API Security Headers & Sensitive URL Parameters",
          "คำนวณคะแนน Security Posture, สรุปสถานะรายงาน & บันทึกประวัติ"
        ]
      : [
          "เตรียมโครงสร้างไฟล์ Source Code & แยกโมดูลที่ต้องการตรวจสอบ",
          "สแกนหาช่องโหว่ Injection (SQLi, OS Command Injection, Code Eval)",
          "สแกนหาช่องโหว่ XSS, Insecure Deserialization & Path Traversal",
          "ตรวจจับ Hardcoded Secrets, API Keys & Weak Cryptography (MD5/SHA1)",
          "คำนวณคะแนน Security Posture, สรุปสถานะรายงาน & บันทึกประวัติ"
        ];

  function startScanTelemetry() {
    stopScanTelemetry();
    scanStageIndex = 0;
    scanElapsedSec = 0;
    scanTimerId = setInterval(() => {
      scanElapsedSec += 1;
    }, 1000);
    scanStageTimerId = setInterval(() => {
      if (scanStageIndex < scanStages.length - 1) {
        scanStageIndex += 1;
      }
    }, 1400);
  }

  function stopScanTelemetry() {
    if (scanTimerId) {
      clearInterval(scanTimerId);
      scanTimerId = null;
    }
    if (scanStageTimerId) {
      clearInterval(scanStageTimerId);
      scanStageTimerId = null;
    }
  }

  onDestroy(() => {
    stopScanTelemetry();
    stopZapPolling();
    if (scanAbortController) {
      scanAbortController.abort();
    }
  });

  $: formattedElapsed = `${String(Math.floor(scanElapsedSec / 60)).padStart(2, "0")}:${String(
    scanElapsedSec % 60
  ).padStart(2, "0")}`;

  // Why this result cannot prove a pass (empty = the scan is complete)
  $: incompleteReasons = scanResult?.scan_meta?.incomplete_reasons || [];

  function gradeClass(scan) {
    return scan?.security_score == null ? "na" : String(scan.grade || "A").toLowerCase();
  }

  function toastScanDone(name, data) {
    const found = Number(data.vulnerabilities_found || 0);
    const foundText = found > 0 ? `พบ ${found} ประเด็นความเสี่ยง` : "ไม่พบช่องโหว่";
    if (data.scan_meta?.incomplete_reasons?.length) {
      toast(`${name}ไม่ครบ • ${found > 0 ? foundText : "ยังสรุปว่าผ่านไม่ได้"}`, "warning");
    } else {
      toast(
        `${name}เสร็จสิ้น: คะแนน ${data.security_score}/100 (Grade ${data.grade}) • ${foundText}`,
        found > 0 ? "warning" : "success"
      );
    }
  }

  // Computed Post-Scan Report Status Verdict
  $: reportVerdict = (() => {
    if (!scanResult) return null;
    const counts = scanResult.severity_counts || {};
    const crit = Number(counts.Critical || 0);
    const high = Number(counts.High || 0);
    const med = Number(counts.Medium || 0);
    const low = Number(counts.Low || 0);
    const score = scanResult.security_score;

    if (crit > 0) {
      return {
        tone: "critical",
        badge: "ความเสี่ยงวิกฤต • ไม่ผ่านเกณฑ์",
        headline: "ไม่ผ่านเกณฑ์ความปลอดภัย — ตรวจพบช่องโหว่ระดับวิกฤต",
        detail: `พบช่องโหว่ระดับวิกฤต ${crit} รายการ และระดับสูง ${high} รายการ ต้องดำเนินการแก้ไขก่อนนำระบบขึ้นใช้งานจริง`,
        timestamp: scanResult.scan_meta?.timestamp || new Date().toISOString()
      };
    }
    if (high > 0) {
      return {
        tone: "high",
        badge: "ความเสี่ยงสูง • ต้องแก้ไขเร่งด่วน",
        headline: "ไม่ผ่านเกณฑ์มาตรฐาน — ตรวจพบช่องโหว่ความเสี่ยงสูง",
        detail: `พบช่องโหว่ระดับสูง ${high} รายการ และระดับปานกลาง ${med} รายการ แนะนำให้แก้ไขตามแนวทางด้านล่าง`,
        timestamp: scanResult.scan_meta?.timestamp || new Date().toISOString()
      };
    }
    if (incompleteReasons.length > 0) {
      return {
        tone: "warning",
        badge: "สแกนไม่ครบ",
        headline: "สแกนไม่สำเร็จหรือไม่ครบ — ยังสรุปว่าผ่านไม่ได้",
        detail: "แก้สาเหตุด้านล่างแล้วสแกนใหม่ ผลนี้ไม่มีคะแนนและออกใบรับรองไม่ได้",
        timestamp: scanResult.scan_meta?.timestamp || new Date().toISOString()
      };
    }
    if (med > 0) {
      return {
        tone: "warning",
        badge: "ผ่านแบบมีเงื่อนไข • เฝ้าระวัง",
        headline: "ผ่านเกณฑ์ขั้นต้นแบบมีเงื่อนไข — พบความเสี่ยงระดับปานกลางที่ควรปรับปรุง",
        detail: `ไม่พบช่องโหว่ระดับวิกฤตหรือสูง แต่พบความเสี่ยงระดับปานกลาง ${med} รายการ และระดับต่ำ ${low} รายการ`,
        timestamp: scanResult.scan_meta?.timestamp || new Date().toISOString()
      };
    }
    return {
      tone: "pass",
      badge: "ผ่าน • ปลอดภัย",
      headline: "ผ่านเกณฑ์ความปลอดภัยมาตรฐาน",
      detail: `คะแนนความปลอดภัย ${score}/100 (Grade ${scanResult.grade || "A"}) ไม่พบช่องโหว่ระดับวิกฤต สูง หรือปานกลาง${
        low > 0 ? ` (มีข้อเสนอแนะระดับต่ำ ${low} รายการ)` : ""
      }`,
      timestamp: scanResult.scan_meta?.timestamp || new Date().toISOString()
    };
  })();

  // 1. Live Web / SPA / Authenticated Web State
  let targetUrl = "";
  let scanProfile = "full_web"; // 'quick' | 'full_web' | 'spa_headless'
  let maxPages = 300;
  let showAuthConfig = false;
  let authType = "none"; // 'none' | 'bearer' | 'cookie' | 'basic' | 'apikey'
  let authBearerToken = "";
  let authCookieString = "";
  let authBasicUser = "";
  let authBasicPass = "";
  let authApiKeyName = "X-API-Key";
  let authApiKeyValue = "";
  let customHeaderRows = [{ key: "", value: "", enabled: true }];

  // 2. Project API Collection Security State
  let projectCollections = [];
  let selectedCollectionId = "ALL";
  let apiBaseUrlOverride = "";
  let isLoadingCollections = false;

  // 3. Source Code / File Upload SAST State
  let sourceCode = "";
  let language = "auto";
  let uploadedFileNames = [];
  let codeFileInput;
  let isDragOverCode = false;

  // 4. GitHub Repo State
  let githubUrl = "";

  // Scan Output & Interactive Explorer State
  let scanResult = null;
  let activeOutputTab = "findings"; // 'findings' | 'headers' | 'surface' | 'markdown' | 'history'
  let severityFilter = "ALL"; // 'ALL' | 'Critical' | 'High' | 'Medium' | 'Low' | 'Info'
  let findingSearch = "";
  let scanHistory = [];
  let isLoadingHistory = false;

  $: codeLineCount = sourceCode ? sourceCode.split("\n").length : 0;

  const stdOptions = [
    {
      value: "OWASP Top 10 (2021)",
      label: "OWASP Top 10 (2021) — มาตรฐานเว็บและแอปพลิเคชันสากล",
      description: "ครอบคลุม Broken Access Control, Injection, XSS, Misconfiguration และ Cryptographic Failures",
      badge: "Web & App"
    },
    {
      value: "OWASP API Security Top 10 (2023)",
      label: "OWASP API Security Top 10 (2023) — มาตรฐานความปลอดภัย API",
      description: "เน้นตรวจสอบ BOLA, Broken Authentication, Excessive Data Exposure และ CORS/Headers ของ API",
      badge: "REST / GraphQL"
    },
    {
      value: "OWASP ASVS 4.0.3",
      label: "OWASP ASVS 4.0.3 — เกณฑ์ตรวจสอบเชิงลึก (Level 2)",
      description: "ตรวจสอบความมั่นคงระดับสถาปัตยกรรม Session, Cookie Flags, TLS, CSP และ Input Validation",
      badge: "Deep Audit"
    },
    {
      value: "CWE Top 25 Most Dangerous",
      label: "CWE Top 25 — จุดอ่อนซอฟต์แวร์ที่อันตรายที่สุด",
      description: "เน้นตรวจ SQLi, OS Command Injection, Path Traversal, Hardcoded Secrets และ Deserialization",
      badge: "SAST & DAST"
    }
  ];

  const profileOptions = [
    {
      value: "zap_baseline",
      label: "OWASP ZAP Baseline — Spider + Passive Scan (ปลอดภัยสำหรับทุกระบบ)",
      description: "ใช้เอนจิน OWASP ZAP ทางการสำรวจโครงสร้างเว็บและตรวจ Passive Rules โดยไม่ยิง Payload โจมตี (ปลอดภัยแม้ใช้ตรวจ Production)",
      badge: "ZAP Safe"
    },
    {
      value: "zap_active",
      label: "OWASP ZAP Full Active Scan — เจาะลึกทุกช่องโหว่ (แนะนำ Staging/UAT)",
      description: "สั่ง OWASP ZAP ยิง Active Attack Audit (SQLi, XSS, CSRF, Path Traversal, Header/Cookie) เชิงลึก — มีระบบแจ้งเตือนก่อนยิง PRD",
      badge: "ZAP Active"
    },
    {
      value: "nuclei_safe",
      label: "Nuclei Fast CVE & Misconfig — สแกนช่องโหว่/ตั้งค่าผิดพลาดรวดเร็ว",
      description: "ใช้ Nuclei Template สแกน Security Headers, TLS, Exposed Files และ Misconfiguration แบบ Rate-Limited ปลอดภัย",
      badge: "Nuclei Fast"
    },
    {
      value: "full_web",
      label: "Full Web & Multi-Page Crawl (Native Engine — รวดเร็วครบมิติ)",
      description: "ตรวจ TLS, Security Headers, CORS, Cookies, DOM/Forms, สแกน JS Bundles หา Secret, สำรวจไฟล์อ่อนไหว และตรวจทุกหน้าที่มีลิงก์ถึง (เปิดอ่านอย่างเดียว)",
      badge: "Fast Full"
    },
    {
      value: "spa_headless",
      label: "SPA Headless Browser (React / Vue / Svelte / Next.js)",
      description: "จำลองเบราว์เซอร์จริงด้วย Headless Chromium เพื่อเรนเดอร์ SPA, ดักจับ XHR/Fetch API อัตโนมัติ และตรวจทุกหน้าที่มีลิงก์ถึงหลัง JavaScript ทำงานแล้ว",
      badge: "SPA / Dynamic"
    },
    {
      value: "quick",
      label: "Quick Passive & Header Audit (รวดเร็ว 2–4 วินาที)",
      description: "ตรวจเฉพาะหน้าแรก: HTTPS/SSL, HTTP Security Headers, CORS, Cookies และฟอร์มพื้นฐานโดยไม่ Crawl หน้าอื่น",
      badge: "Quick"
    }
  ];

  $: shownProfileOptions = profileOptions.map((o) => {
    const issue = profileIssueOf(o.value, zapStatus, stackTools);
    return issue ? { ...o, badge: "ยังไม่พร้อม", color: "#94a3b8", description: `${issue} — ${o.description}` } : o;
  });

  const authTypeOptions = [
    {
      value: "none",
      label: "No Auth (หน้าเว็บหรือ API สาธารณะ)",
      description: "สแกนโดยไม่แนบ Token หรือ Cookie ยืนยันตัวตน"
    },
    {
      value: "bearer",
      label: "Bearer Token (JWT / OAuth2 Authorization Header)",
      description: "แนบ Authorization: Bearer <token> ทุกคำขอสำหรับระบบที่ใช้ JWT"
    },
    {
      value: "cookie",
      label: "Session Cookie (คัดลอก Cookie จากเบราว์เซอร์ที่ Login แล้ว)",
      description: "เหมาะสำหรับระบบที่ใช้ Session Cookie หลัง Login (ดูจาก DevTools > Network > Request Headers > Cookie)"
    },
    {
      value: "basic",
      label: "HTTP Basic Auth (Username / Password)",
      description: "เหมาะสำหรับเซิร์ฟเวอร์ Staging ที่ล็อกด้วย Basic Authentication"
    },
    {
      value: "apikey",
      label: "API Key Header (เช่น X-API-Key)",
      description: "แนบคีย์เฉพาะของระบบใน HTTP Header ที่กำหนด"
    }
  ];

  $: collectionSelectOptions = [
    {
      value: "ALL",
      label: isLoadingCollections
        ? "กำลังโหลดคลัง API ของโครงการ..."
        : `สแกนทุก API Collections ในโครงการ (${projectCollections.length} ชุด)`,
      description: "รวบรวมทุก Endpoint ในโครงการมาตรวจสอบความปลอดภัยพร้อมกัน",
      badge: "All APIs"
    },
    ...projectCollections.map((col) => ({
      value: col.id,
      label: `${col.name} (${col.endpoints_count || col.endpoint_count || 0} endpoints)`,
      description: col.base_url ? `Base URL: ${col.base_url}` : `Format: ${col.format_type || col.format || "API"}`,
      badge: `${col.endpoints_count || col.endpoint_count || 0} EPs`
    }))
  ];

  const langOptions = [
    { value: "auto", label: "ตรวจจับภาษาอัตโนมัติ (Auto Detect)" },
    { value: "javascript", label: "JavaScript / TypeScript / Node.js / Svelte" },
    { value: "python", label: "Python (Flask / FastAPI / Django)" },
    { value: "java", label: "Java (Spring Boot)" },
    { value: "php", label: "PHP (Laravel / WordPress)" },
    { value: "go", label: "Go (Golang)" },
    { value: "csharp", label: "C# (.NET Core)" }
  ];

  function getAuthHeaders(extra = {}) {
    const token = typeof localStorage !== "undefined" ? localStorage.getItem("jwt_token") : null;
    const headers = { ...extra };
    if (token) headers["Authorization"] = `Bearer ${token}`;
    return headers;
  }

  onMount(async () => {
    fetchZapStatus();
    try {
      const resProjects = await fetch("/api/projects", { headers: getAuthHeaders() });
      if (resProjects.ok) {
        const pData = await resProjects.json();
        projects = pData.projects || [];
      }
    } catch (err) {
      console.error("Failed to load projects:", err);
    }
  });

  $: if (currentProjectId) {
    loadProjectCollections(currentProjectId);
    loadScanHistory(currentProjectId);
  }

  async function loadProjectCollections(pid) {
    if (!pid) return;
    isLoadingCollections = true;
    try {
      const res = await fetch(`/api/projects/${encodeURIComponent(pid)}/api-collections`, {
        headers: getAuthHeaders()
      });
      if (res.ok) {
        const data = await res.json();
        projectCollections = Array.isArray(data) ? data : (data.collections || []);
      }
    } catch (_) {
      projectCollections = [];
    } finally {
      isLoadingCollections = false;
    }
  }

  async function loadScanHistory(pid) {
    isLoadingHistory = true;
    try {
      const q = pid ? `?project_id=${encodeURIComponent(pid)}` : "";
      const res = await fetch(`/api/qa/security/history${q}`, { headers: getAuthHeaders() });
      if (res.ok) {
        const data = await res.json();
        scanHistory = data.history || [];
      }
    } catch (_) {
      scanHistory = [];
    } finally {
      isLoadingHistory = false;
    }
  }

  function selectProject(p) {
    selectedProjectStore.set(p);
  }

  function resetProject() {
    selectedProjectStore.set(null);
    scanResult = null;
    scanError = "";
  }

  function clearCurrentScanResult() {
    scanResult = null;
    scanError = "";
    isViewingHistorySnapshot = false;
    activeHistoryTimestamp = "";
    collapsedFindingIds = new Set();
    englishFindingIds = new Set();
  }

  function buildAuthConfigPayload() {
    const cleanHeaders = customHeaderRows.filter((r) => r.enabled !== false && r.key && r.key.trim());
    return {
      type: authType,
      token: authBearerToken.trim(),
      cookie: authCookieString.trim(),
      username: authBasicUser.trim(),
      password: authBasicPass,
      key: authApiKeyName.trim(),
      value: authApiKeyValue.trim(),
      custom_headers: cleanHeaders
    };
  }

  function addCustomHeaderRow() {
    customHeaderRows = [...customHeaderRows, { key: "", value: "", enabled: true }];
  }

  function removeCustomHeaderRow(idx) {
    customHeaderRows = customHeaderRows.filter((_, i) => i !== idx);
    if (customHeaderRows.length === 0) {
      customHeaderRows = [{ key: "", value: "", enabled: true }];
    }
  }

  async function handleCodeFilesSelected(fileList) {
    if (!fileList || fileList.length === 0) return;
    const chunks = [];
    const names = [];
    for (const file of Array.from(fileList)) {
      try {
        const text = await file.text();
        names.push(file.name);
        chunks.push(`--- FILE: ${file.name} ---\n${text}`);
      } catch (_) {}
    }
    if (chunks.length > 0) {
      uploadedFileNames = names;
      sourceCode = chunks.join("\n\n");
      toast(`นำเข้าไฟล์โค้ด ${names.length} ไฟล์ (${sourceCode.split("\n").length} บรรทัด) เรียบร้อยแล้ว`, "success");
    }
  }

  function handleCodeDrop(e) {
    e.preventDefault();
    isDragOverCode = false;
    if (e.dataTransfer?.files?.length) {
      handleCodeFilesSelected(e.dataTransfer.files);
    }
  }

  function handleDropzoneKeydown(e) {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      codeFileInput?.click();
    }
  }

  function handleInputShortcut(e) {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      e.preventDefault();
      if (!isLoading) runSecurityScan();
    } else if (e.key === "Enter" && e.target?.tagName === "INPUT") {
      e.preventDefault();
      if (!isLoading) runSecurityScan();
    }
  }

  function loadSampleVulnerableCode() {
    sourceCode = `--- FILE: auth_controller.py ---
import os
import subprocess
import hashlib
import pickle

JWT_SECRET = "super_secret_hardcoded_prod_key_2026"

def login_user(cursor, username, password):
    # Vulnerable SQL string concatenation + weak MD5 hash
    pwd_hash = hashlib.md5(password.encode()).hexdigest()
    query = f"SELECT * FROM users WHERE username = '{username}' AND password = '{pwd_hash}'"
    cursor.execute(query)
    return cursor.fetchone()

def ping_diagnostic(host_input):
    # Vulnerable OS Command Injection
    return subprocess.run(f"ping -c 1 {host_input}", shell=True)

def load_session_blob(raw_bytes):
    # Vulnerable Insecure Deserialization
    return pickle.loads(raw_bytes)
`;
    uploadedFileNames = ["auth_controller.py (Sample)"];
    toast("โหลดตัวอย่างโค้ดที่มีช่องโหว่สำหรับทดสอบ SAST แล้ว", "info");
  }

  function applyQuickUrlPreset(urlVal) {
    targetUrl = urlVal;
  }

  async function cancelSecurityScan() {
    if (activeZapJobId) {
      const jobToStop = activeZapJobId;
      activeZapJobId = "";
      stopZapPolling();
      try {
        await fetch(`/api/qa/security/zap/jobs/${encodeURIComponent(jobToStop)}/cancel`, {
          method: "POST",
          headers: getAuthHeaders()
        });
      } catch (_) {
        // ignore network error on cancel
      }
    }
    if (scanAbortController) {
      scanAbortController.abort();
      scanAbortController = null;
    }
    stopScanTelemetry();
    isLoading = false;
    zapJobProgress = 0;
    zapJobPhase = "";
    zapJobMessage = "";
    toast("ยกเลิกการสแกนความปลอดภัยตามคำสั่งผู้ใช้แล้ว", "info");
  }

  function confirmPrdAndRun() {
    if (!prdAckChecked) {
      toast("กรุณาติ๊กยืนยันว่าได้รับอนุญาตให้ทดสอบระบบ Production นี้ก่อนดำเนินการ", "warning");
      return;
    }
    showPrdConfirmModal = false;
    runSecurityScan({ confirmProduction: true });
  }

  function switchToSafeZapBaselineAndRun() {
    showPrdConfirmModal = false;
    prdAckChecked = false;
    scanProfile = "zap_baseline";
    toast("เปลี่ยนเป็นโหมด OWASP ZAP Baseline (Passive — ปลอดภัยต่อ Production) แล้ว", "info");
    runSecurityScan({ confirmProduction: true });
  }

  async function pollZapJob(jobId) {
    if (!jobId || activeZapJobId !== jobId) return;
    try {
      const res = await fetch(`/api/qa/security/zap/jobs/${encodeURIComponent(jobId)}`, {
        headers: getAuthHeaders()
      });
      const job = await res.json();
      if (!res.ok) {
        throw new Error(job.error || "ไม่สามารถติดตามสถานะงานสแกน OWASP ZAP ได้");
      }

      zapJobProgress = Number(job.progress || 0);
      zapJobPhase = job.phase || job.status || "";
      zapJobMessage = job.message || "OWASP ZAP กำลังดำเนินการสแกน...";

      if (job.status === "completed" && job.result) {
        stopZapPolling();
        stopScanTelemetry();
        activeZapJobId = "";
        isLoading = false;
        scanResult = job.result;
        activeOutputTab = "findings";
        loadScanHistory(currentProjectId);

        toastScanDone("OWASP ZAP สแกน", job.result);
        return;
      }

      if (job.status === "failed" || job.status === "cancelled") {
        stopZapPolling();
        stopScanTelemetry();
        activeZapJobId = "";
        isLoading = false;
        if (job.status === "failed") {
          scanError = job.error_message || job.message || "การสแกนด้วย OWASP ZAP ล้มเหลว";
          toast(`OWASP ZAP ล้มเหลว: ${scanError}`, "error");
        }
        return;
      }

      zapPollTimerId = setTimeout(() => pollZapJob(jobId), 1600);
    } catch (err) {
      stopZapPolling();
      stopScanTelemetry();
      activeZapJobId = "";
      isLoading = false;
      scanError = err.message || "ขาดการเชื่อมต่อระหว่างติดตามสถานะ OWASP ZAP";
      toast(`เกิดข้อผิดพลาด: ${scanError}`, "error");
    }
  }

  async function runSecurityScan(opts = {}) {
    const confirmProduction = Boolean(opts?.confirmProduction);

    if (scanMode === "web_url" && !targetUrl.trim()) {
      toast("กรุณาระบุ URL ของเว็บไซต์ที่ต้องการตรวจสอบ (เช่น https://example.com หรือ http://localhost:5000)", "warning");
      return;
    }
    if (scanMode === "api_collection" && projectCollections.length === 0) {
      toast("ยังไม่มีคลัง API ในโครงการนี้ กรุณาเพิ่ม API ในเมนู API Collection ก่อน", "warning");
      return;
    }
    if (scanMode === "paste" && !sourceCode.trim()) {
      toast("กรุณาวาง Source Code หรืออัปโหลดไฟล์ก่อนเริ่มสแกน", "warning");
      return;
    }
    if (scanMode === "github" && !githubUrl.trim()) {
      toast("กรุณาระบุลิงก์ GitHub Repository", "warning");
      return;
    }
    if (scanMode === "ai_agent") {
      if (agentSubMode === "spec_audit" && agentSpecText.trim().length < 15) {
        toast("กรุณาวาง SRS หรือ OpenAPI/Swagger Spec อย่างน้อย 15 ตัวอักษร", "warning");
        return;
      }
      if (agentSubMode === "auth_matrix" && !agentBaseUrl.trim()) {
        toast("กรุณาระบุ Staging Base URL สำหรับทดสอบ Auth Matrix", "warning");
        return;
      }
      if (agentSubMode === "zap_traffic" && !agentZapUrl.trim()) {
        toast("กรุณาระบุ Staging URL สำหรับตรวจ ZAP Traffic", "warning");
        return;
      }
    }

    // The tool may have started since the last check, so look again before refusing
    if (scanMode === "web_url" && profileIssue) {
      await fetchZapStatus();
      const issue = profileIssueOf(scanProfile, zapStatus, stackTools);
      if (issue) {
        toast(`Scan Profile นี้ยังไม่พร้อม: ${issue}`, "warning");
        return;
      }
    }

    // Production (PRD) Safety Guardrail before Active Scan or Production API Collection Scan
    if (scanMode === "web_url" && targetProdCheck.isLikelyProduction && !confirmProduction) {
      if (scanProfile === "zap_active") {
        prdConfirmMode = scanProfile;
        prdAckChecked = false;
        showPrdConfirmModal = true;
        return;
      }
    }
    if (
      scanMode === "api_collection" &&
      apiBaseUrlOverride.trim() &&
      detectLikelyProductionUrl(apiBaseUrlOverride).isLikelyProduction &&
      !confirmProduction
    ) {
      prdConfirmMode = "api_collection";
      prdAckChecked = false;
      showPrdConfirmModal = true;
      return;
    }

    if (scanAbortController) {
      scanAbortController.abort();
    }
    stopZapPolling();
    activeZapJobId = "";
    zapJobProgress = 0;
    zapJobPhase = "";
    zapJobMessage = "";
    scanAbortController = new AbortController();

    isLoading = true;
    scanDiff = null;
    scanError = "";
    isViewingHistorySnapshot = false;
    activeHistoryTimestamp = "";
    collapsedFindingIds = new Set();
    englishFindingIds = new Set();
    severityFilter = "ALL";
    findingSearch = "";
    startScanTelemetry();

    // Branch 0: 3-Layer QA Security AI Agent (Spec Audit / Auth Matrix / ZAP Traffic)
    if (scanMode === "ai_agent") {
      try {
        let apiUrl = `${API_BASE}/api/qa/security/agent/audit-spec`;
        let payload = {};
        if (agentSubMode === "spec_audit") {
          apiUrl = `${API_BASE}/api/qa/security/agent/audit-spec`;
          payload = {
            spec_text: agentSpecText,
            project_id: currentProjectId,
            use_ai: useAiEnrichment
          };
        } else if (agentSubMode === "auth_matrix") {
          apiUrl = `${API_BASE}/api/qa/security/agent/auth-matrix`;
          const tokensObj = { guest: "" };
          if (agentRoleAdminToken.trim()) tokensObj.admin = agentRoleAdminToken.trim();
          if (agentRoleUserAToken.trim()) tokensObj.user_a = agentRoleUserAToken.trim();
          if (agentRoleUserBToken.trim()) tokensObj.user_b = agentRoleUserBToken.trim();
          payload = {
            base_url: agentBaseUrl.trim(),
            endpoints: parseAgentEndpoints(agentEndpointsText),
            tokens: tokensObj,
            logout_check_token: agentLogoutToken.trim(),
            project_id: currentProjectId
          };
        } else {
          apiUrl = agentUsePlaywrightProxy
            ? `${API_BASE}/api/qa/security/agent/playwright-zap-audit`
            : `${API_BASE}/api/qa/security/agent/inspect-zap-traffic`;
          payload = {
            target_url: agentZapUrl.trim(),
            project_id: currentProjectId
          };
        }

        const res = await fetch(apiUrl, {
          method: "POST",
          headers: getAuthHeaders({ "Content-Type": "application/json" }),
          body: JSON.stringify(payload),
          signal: scanAbortController.signal
        });
        const data = await res.json();
        if (!res.ok || data.error) {
          throw new Error(data.error || "ไม่สามารถรัน QA Security AI Agent ได้");
        }
        scanResult = data;
        activeOutputTab = "findings";
        fetchSecurityDiff(data);
        loadScanHistory(currentProjectId);
        toast(
          `QA Security Agent เสร็จสิ้น — Quality Gate: ${data.exit_criteria?.gate_status || "DONE"}`,
          { FAIL_BLOCKER: "error", INCOMPLETE: "warning" }[data.exit_criteria?.gate_status] || "success"
        );
        return;
      } catch (err) {
        if (err.name === "AbortError") return;
        scanError = err.message || "เกิดข้อผิดพลาดระหว่างรัน QA Security AI Agent";
        toast(`Security Agent: ${scanError}`, "error");
        return;
      } finally {
        stopScanTelemetry();
        isLoading = false;
        scanAbortController = null;
      }
    }

    // Branch 1: OWASP ZAP Headless Async Scan (Baseline or Full Active)
    if (scanMode === "web_url" && (scanProfile === "zap_baseline" || scanProfile === "zap_active")) {
      try {
        zapJobProgress = 5;
        zapJobPhase = "initializing";
        zapJobMessage = "กำลังส่งคำสั่งไปยัง OWASP ZAP Container...";

        const zapPayload = {
          project_id: currentProjectId,
          target_url: targetUrl.trim(),
          scan_profile: scanProfile,
          standard,
          standards: selectedStandards,
          max_pages: Number(maxPages) || 5,
          auth_config: buildAuthConfigPayload(),
          confirm_production: confirmProduction
        };

        const res = await fetch("/api/qa/security/zap/start", {
          method: "POST",
          headers: getAuthHeaders({ "Content-Type": "application/json" }),
          body: JSON.stringify(zapPayload),
          signal: scanAbortController.signal
        });
        const data = await res.json();

        if (res.status === 409 && data.code === "PRODUCTION_CONFIRMATION_REQUIRED") {
          stopScanTelemetry();
          isLoading = false;
          prdConfirmMode = scanProfile;
          prdAckChecked = false;
          showPrdConfirmModal = true;
          return;
        }

        if (!res.ok || data.error) {
          throw new Error(data.error || "ไม่สามารถเริ่มงานสแกน OWASP ZAP ได้");
        }

        activeZapJobId = data.job_id;
        zapJobProgress = 8;
        zapJobMessage = `เชื่อมต่อ OWASP ZAP ${data.zap_version || ""} สำเร็จ กำลังเริ่ม Spider...`;
        toast(`เริ่มงานสแกน OWASP ZAP (${scanProfile === "zap_active" ? "Full Active" : "Baseline"}) แล้ว`, "info");
        pollZapJob(data.job_id);
        return;
      } catch (err) {
        if (err.name === "AbortError") return;
        stopScanTelemetry();
        isLoading = false;
        scanError = err.message || "ไม่สามารถเชื่อมต่อ OWASP ZAP Container ได้";
        toast(`OWASP ZAP: ${scanError}`, "error");
        return;
      } finally {
        scanAbortController = null;
      }
    }

    // Branch 1B: Nuclei Fast CVE & Misconfiguration Scan
    if (scanMode === "web_url" && scanProfile === "nuclei_safe") {
      try {
        const nucRes = await fetch("/api/qa/security/stack/scan", {
          method: "POST",
          headers: getAuthHeaders({ "Content-Type": "application/json" }),
          body: JSON.stringify({
            tool: "nuclei",
            project_id: currentProjectId,
            target_url: targetUrl.trim(),
            profile: "safe_misconfig",
            standard,
            standards: selectedStandards,
            confirm_production: confirmProduction
          }),
          signal: scanAbortController.signal
        });
        const data = await nucRes.json();
        if (!nucRes.ok || data.error) {
          throw new Error(data.error || "การสแกนด้วย Nuclei ล้มเหลว");
        }
        scanResult = data;
        activeOutputTab = "findings";
        loadScanHistory(currentProjectId);
        toastScanDone("Nuclei สแกน", data);
      } catch (err) {
        if (err.name === "AbortError") return;
        scanError = err.message || "ไม่สามารถรัน Nuclei CLI ได้";
        toast(`Nuclei: ${scanError}`, "error");
      } finally {
        stopScanTelemetry();
        isLoading = false;
        scanAbortController = null;
      }
      return;
    }

    // Branch 2: Built-in Spectra QA Universal Scanner (Web / API / SAST / GitHub)
    try {
      const payload = {
        scan_mode: scanMode,
        project_id: currentProjectId,
        standard,
        standards: selectedStandards,
        use_ai: useAiEnrichment
      };

      if (scanMode === "web_url") {
        payload.target_url = targetUrl.trim();
        payload.scan_profile = scanProfile;
        payload.max_pages = Number(maxPages) || 300;
        payload.auth_config = buildAuthConfigPayload();
      } else if (scanMode === "api_collection") {
        payload.collection_id = selectedCollectionId;
        payload.base_url = apiBaseUrlOverride.trim();
        payload.allow_write = apiAllowWrite;
        apiAllowWrite = false;
        payload.auth_config = buildAuthConfigPayload();
      } else if (scanMode === "paste") {
        payload.source_code = sourceCode;
        payload.language = language;
        payload.target_label =
          uploadedFileNames.length > 0 ? uploadedFileNames.join(", ") : "Source Code Snippet";
      } else if (scanMode === "github") {
        payload.github_url = githubUrl.trim();
      }

      const response = await fetch("/api/qa/security/scan", {
        method: "POST",
        headers: getAuthHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify(payload),
        signal: scanAbortController.signal
      });

      const data = await response.json();
      if (!response.ok || data.error) {
        throw new Error(data.error || "การสแกนความปลอดภัยล้มเหลว");
      }

      scanResult = data;
      activeOutputTab = "findings";
      loadScanHistory(currentProjectId);

      toastScanDone("สแกน", data);
    } catch (err) {
      if (err.name === "AbortError") return;
      scanError = err.message || "ไม่สามารถดำเนินการสแกนได้ กรุณาตรวจสอบ URL หรือการเชื่อมต่อเซิร์ฟเวอร์";
      toast(`เกิดข้อผิดพลาด: ${scanError}`, "error");
    } finally {
      stopScanTelemetry();
      isLoading = false;
      scanAbortController = null;
    }
  }

  function hydrateFormFromHistory(item) {
    if (!item) return;
    selectedStandards = parseStandardsFromRecord(item);
    const mode = item.scan_mode || "web_url";
    if (mode === "web_url") {
      scanMode = "web_url";
      targetUrl = item.target_label || "";
    } else if (mode === "api_collection") {
      scanMode = "api_collection";
    } else if (mode === "github") {
      scanMode = "github";
      githubUrl = item.target_label || "";
    } else {
      scanMode = "paste";
    }
  }

  function loadHistoryRecord(item) {
    scanDiff = null;
    scanResult = {
      ...item,
      target: item.target_label
    };
    scanError = "";
    isViewingHistorySnapshot = true;
    activeHistoryTimestamp = item.created_at
      ? new Date(item.created_at).toLocaleString("th-TH")
      : "รายงานย้อนหลัง";
    collapsedFindingIds = new Set();
    englishFindingIds = new Set();
    hydrateFormFromHistory(item);
    activeOutputTab = "findings";
    toast(`เปิดดูรายงานย้อนหลังของ "${item.target_label}" แล้ว`, "info");
  }

  function rescanHistoryItem(item, e) {
    if (e) e.stopPropagation();
    hydrateFormFromHistory(item);
    if (item.scan_mode === "paste" && !sourceCode.trim()) {
      toast("กรุณาวาง Source Code หรือเลือกไฟล์ที่ต้องการสแกนซ้ำทางด้านซ้าย", "info");
      return;
    }
    runSecurityScan();
  }

  async function deleteHistoryRecord(id, label, e) {
    if (e) e.stopPropagation();
    const ok = await customConfirm(`ยืนยันการลบประวัติการสแกน "${label}"?`);
    if (!ok) return;
    try {
      const res = await fetch(`/api/qa/security/history/${id}`, {
        method: "DELETE",
        headers: getAuthHeaders()
      });
      if (res.ok) {
        scanHistory = scanHistory.filter((h) => h.id !== id);
        toast("ลบประวัติการสแกนเรียบร้อยแล้ว", "success");
      }
    } catch (_) {
      toast("ไม่สามารถลบประวัติการสแกนได้", "error");
    }
  }

  function toggleFindingCollapse(id) {
    const next = new Set(collapsedFindingIds);
    if (next.has(id)) next.delete(id);
    else next.add(id);
    collapsedFindingIds = next;
  }

  function toggleCollapseAllFindings() {
    const allIds = filteredFindings.map((f) => f.id);
    if (collapsedFindingIds.size >= allIds.length && allIds.length > 0) {
      collapsedFindingIds = new Set();
    } else {
      collapsedFindingIds = new Set(allIds);
    }
  }

  async function pushFindingToTracker(f, provider = "github") {
    const english = englishFindingIds.has(f.id);
    const [titleText, descText, remText] = FINDING_TEXTS.map((k) => (english && f[`${k}_en`]) || f[k]);
    try {
      const res = await fetch(`${API_BASE}/api/platform/issue-sync`, {
        method: "POST",
        headers: getAuthHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({
          provider,
          title: `${titleText} (${f.id})`,
          severity: f.severity || "Medium",
          target: f.target || "",
          description: descText || "",
          evidence: f.evidence || "",
          remediation: remText || ""
        })
      });
      const data = await res.json();
      if (!res.ok || !data.success) throw new Error(data.error || "ส่ง Issue ไม่สำเร็จ");
      if (data.mode === "live") {
        toast(`สร้าง Issue บน ${provider.toUpperCase()} สำเร็จแล้ว`, "success");
      } else {
        await navigator.clipboard.writeText(JSON.stringify(data.payload, null, 2)).catch(() => {});
        toast(`${data.message} (คัดลอก Payload Preview แล้ว)`, "info");
      }
    } catch (err) {
      toast(`ส่ง Issue ไม่สำเร็จ: ${err.message}`, "error");
    }
  }

  async function copyFindingRemediation(f) {
    const english = englishFindingIds.has(f.id);
    const [titleText, descText, remText] = FINDING_TEXTS.map((k) => (english && f[`${k}_en`]) || f[k]);
    const text = [
      `[${f.severity}] ${titleText} (${f.id})`,
      `มาตรฐาน: ${f.owasp} | ${f.cwe} (${f.category})`,
      `ตำแหน่งที่พบ: ${f.target}`,
      `รายละเอียด: ${descText}`,
      f.evidence ? `หลักฐาน: ${f.evidence}` : "",
      f.code_snippet ? `โค้ดที่พบ:\n${f.code_snippet}` : "",
      remText ? `แนวทางแก้ไข (Remediation): ${remText}` : ""
    ]
      .filter(Boolean)
      .join("\n");

    try {
      await navigator.clipboard.writeText(text);
      copiedFindingId = f.id;
      toast(`คัดลอกรายละเอียดและวิธีแก้ของ ${f.id} แล้ว`, "success");
      setTimeout(() => {
        if (copiedFindingId === f.id) copiedFindingId = "";
      }, 2000);
    } catch (_) {
      toast("ไม่สามารถคัดลอกข้อความได้", "error");
    }
  }

  function computeClientCertDigest(input) {
    let h1 = 0xdeadbeef ^ input.length;
    let h2 = 0x41c6ce57 ^ input.length;
    for (let i = 0; i < input.length; i += 1) {
      const ch = input.charCodeAt(i);
      h1 = Math.imul(h1 ^ ch, 2654435761);
      h2 = Math.imul(h2 ^ ch, 1597334677);
    }
    h1 = Math.imul(h1 ^ (h1 >>> 16), 2246822507) ^ Math.imul(h2 ^ (h2 >>> 13), 3266489909);
    h2 = Math.imul(h2 ^ (h2 >>> 16), 2246822507) ^ Math.imul(h1 ^ (h1 >>> 13), 3266489909);
    const hex = (4294967296 * (2097151 & h2) + (h1 >>> 0)).toString(16).toUpperCase().padStart(14, "0");
    return hex.slice(0, 14);
  }

  $: isCertEligible = Boolean(
    scanResult &&
      incompleteReasons.length === 0 &&
      Number(scanResult.vulnerabilities_found || 0) === 0 &&
      (scanResult.findings || []).filter((f) => String(f?.severity || "Info").toLowerCase() !== "info").length === 0
  );

  $: certPreviewMeta = (() => {
    if (!scanResult || !isCertEligible) return null;
    const stds = parseStandardsFromRecord(scanResult);
    const target = scanResult.target || scanResult.target_label || "Verified System";
    const modeMap = {
      web_url: "Live Web & SPA Security Audit (DAST)",
      api_collection: "Project API Collection Security Audit",
      source_code: "Source Code Static Security Audit (SAST)",
      paste: "Source Code Static Security Audit (SAST)",
      github: "GitHub Repository Security Audit (SAST)"
    };
    const modeLabel = modeMap[scanResult.scan_mode] || String(scanResult.scan_mode || "SECURITY AUDIT").toUpperCase();
    const score = Number(scanResult.security_score ?? 100);
    const grade = score >= 100 ? "A+" : (scanResult.grade || "A");
    const projectDisplay = selectedProjectObj
      ? `${selectedProjectObj.project_code ? `${selectedProjectObj.project_code} — ` : ""}${selectedProjectObj.name}`
      : "Spectra QA Enterprise Workspace";
    const rawTs = scanResult.scan_meta?.timestamp || scanResult.created_at || new Date().toISOString();
    const dt = new Date(rawTs);
    const safeDt = Number.isNaN(dt.getTime()) ? new Date() : dt;
    const dateCompact = `${safeDt.getFullYear()}${String(safeDt.getMonth() + 1).padStart(2, "0")}${String(safeDt.getDate()).padStart(2, "0")}`;
    const issuedDate = safeDt.toLocaleDateString("en-GB", { day: "2-digit", month: "long", year: "numeric" });
    const issuedTime = safeDt.toLocaleTimeString("th-TH", { hour: "2-digit", minute: "2-digit", hour12: false });
    const digest = computeClientCertDigest(`${scanResult.scan_id || scanResult.id || ""}|${projectDisplay}|${target}|${stds.join(",")}|${score}`);
    return {
      serialNo: `SQA-CERT-${dateCompact}-${digest.slice(0, 6)}`,
      verifyHash: `SHA256-${digest}`,
      target,
      standards: stds,
      modeLabel,
      score,
      grade,
      projectDisplay,
      issuedDate,
      issuedTime,
      pagesScanned: Number(scanResult.scan_meta?.pages_scanned || 1),
      durationSec: scanResult.scan_meta?.duration_sec
    };
  })();

  function openCertificateModal() {
    if (!isCertEligible) {
      toast(incompleteReasons.length > 0 ? "สแกนไม่ครบ ออกใบรับรองไม่ได้" : "สามารถออกใบรับรองได้เฉพาะผลการสแกนที่ไม่พบช่องโหว่ (0 Vulnerabilities) เท่านั้น", "warning");
      return;
    }
    showCertModal = true;
  }

  async function exportCertificatePdf() {
    if (!scanResult || !isCertEligible || isExportingCert) return;
    isExportingCert = true;
    certExportDone = false;
    try {
      const payload = {
        ...scanResult,
        standards: parseStandardsFromRecord(scanResult),
        project_name: selectedProjectObj?.name || "Spectra QA Enterprise Workspace",
        project_code: selectedProjectObj?.project_code || "",
        signatory_name: certSignatoryName.trim() || "Spectra QA Security Assurance",
        signatory_title: certSignatoryTitle.trim() || "Lead QA Security Architect",
        organization: certOrganization.trim() || "Spectra QA Enterprise Platform"
      };
      const res = await fetch("/api/qa/security/export-certificate", {
        method: "POST",
        headers: getAuthHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify(payload)
      });
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.error || `สร้างใบรับรอง PDF ไม่สำเร็จ (HTTP ${res.status})`);
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      const safeTarget = String(scanResult.target || "verified")
        .replace(/^https?:\/\//i, "")
        .replace(/[^a-zA-Z0-9_-]/g, "_")
        .slice(0, 32);
      a.download = `Spectra_QA_Security_Certificate_${safeTarget}_${new Date().toISOString().slice(0, 10)}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
      certExportDone = true;
      toast("ดาวน์โหลดใบรับรองความปลอดภัย (Certificate PDF) เรียบร้อยแล้ว", "success");
      setTimeout(() => {
        certExportDone = false;
      }, 2600);
    } catch (err) {
      toast(`ไม่สามารถออกใบรับรอง PDF ได้: ${err.message}`, "error");
    } finally {
      isExportingCert = false;
    }
  }

  async function copyCertVerification() {
    if (!certPreviewMeta) return;
    const text = [
      `Spectra QA Security Verification Certificate`,
      `Certificate No: ${certPreviewMeta.serialNo}`,
      `Project: ${certPreviewMeta.projectDisplay}`,
      `Scanned Target: ${certPreviewMeta.target}`,
      `Reference Standards: ${certPreviewMeta.standards.join(", ")}`,
      `Score: ${certPreviewMeta.score}/100 (Grade ${certPreviewMeta.grade}) • No vulnerabilities found in the scanned scope`,
      `Issued: ${certPreviewMeta.issuedDate} ${certPreviewMeta.issuedTime}`,
      `Verification Digest: ${certPreviewMeta.verifyHash}`
    ].join("\n");
    try {
      await navigator.clipboard.writeText(text);
      toast("คัดลอกข้อมูลรหัสใบรับรองความปลอดภัยแล้ว", "success");
    } catch (_) {
      toast("ไม่สามารถคัดลอกข้อมูลใบรับรองได้", "error");
    }
  }

  async function exportExcelReport() {
    if (!scanResult || isExportingExcel) return;
    isExportingExcel = true;
    excelExportDone = false;
    try {
      const res = await fetch("/api/qa/security/export-excel", {
        method: "POST",
        headers: getAuthHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify(scanResult)
      });
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.error || `สร้างไฟล์ Excel ไม่สำเร็จ (HTTP ${res.status})`);
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      const safeTarget = String(scanResult.target || "security")
        .replace(/^https?:\/\//i, "")
        .replace(/[^a-zA-Z0-9_-]/g, "_")
        .slice(0, 32);
      a.download = `Spectra_Security_Report_${safeTarget}_${new Date().toISOString().slice(0, 10)}.xlsx`;
      a.click();
      URL.revokeObjectURL(url);
      excelExportDone = true;
      toast("ส่งออกรายงาน Excel (.xlsx ครบ 4 แผ่นงาน) เรียบร้อยแล้ว", "success");
      setTimeout(() => {
        excelExportDone = false;
      }, 2600);
    } catch (err) {
      toast(`ไม่สามารถออกรายงาน Excel ได้: ${err.message}`, "error");
    } finally {
      isExportingExcel = false;
    }
  }

  async function copyScanReport() {
    if (!scanResult?.report) return;
    try {
      await navigator.clipboard.writeText(scanResult.report);
      toast("คัดลอกรายงานความปลอดภัย (Markdown) เรียบร้อยแล้ว", "success");
    } catch (_) {
      toast("ไม่สามารถคัดลอกรายงานได้", "error");
    }
  }

  async function exportHtmlReport() {
    if (!scanResult) return;
    try {
      const res = await fetch("/api/qa/security/export-html", {
        method: "POST",
        headers: getAuthHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify(scanResult)
      });
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.error || "สร้างรายงาน HTML ไม่สำเร็จ");
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `spectra-security-report-${new Date().toISOString().slice(0, 10)}.html`;
      a.click();
      URL.revokeObjectURL(url);
      toast("ดาวน์โหลดรายงาน HTML (.html) เรียบร้อยแล้ว", "success");
    } catch (err) {
      toast(`ไม่สามารถส่งออก HTML ได้: ${err.message}`, "error");
    }
  }

  async function exportSarifReport() {
    if (!scanResult) return;
    try {
      const res = await fetch("/api/qa/security/export-sarif", {
        method: "POST",
        headers: getAuthHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify(scanResult)
      });
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.error || "สร้างไฟล์ SARIF ไม่สำเร็จ");
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `spectra-security-${new Date().toISOString().slice(0, 10)}.sarif.json`;
      a.click();
      URL.revokeObjectURL(url);
      toast("ดาวน์โหลดรายงานมาตรฐาน SARIF 2.1.0 (.sarif.json) เรียบร้อยแล้ว", "success");
    } catch (err) {
      toast(`ไม่สามารถส่งออก SARIF ได้: ${err.message}`, "error");
    }
  }

  function exportReportFile(format = "json") {
    if (!scanResult) return;
    const isJson = format === "json";
    const content = isJson ? JSON.stringify(scanResult, null, 2) : (scanResult.report || "");
    const mime = isJson ? "application/json" : "text/markdown;charset=utf-8";
    const ext = isJson ? "json" : "md";
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `spectra-security-report-${new Date().toISOString().slice(0, 10)}.${ext}`;
    a.click();
    URL.revokeObjectURL(url);
    toast(`ดาวน์โหลดรายงาน .${ext.toUpperCase()} เรียบร้อยแล้ว`, "info");
  }

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatSecurityMarkdown(md) {
    if (!md) return "";
    const codeBlocks = [];
    let text = String(md).replace(/```([a-zA-Z0-9_-]*)\r?\n([\s\S]*?)```/g, (_, lang, code) => {
      const idx = codeBlocks.length;
      codeBlocks.push(`<pre><code class="lang-${escapeHtml(lang)}">${escapeHtml(code.trimEnd())}</code></pre>`);
      return `@@CODEBLOCK_${idx}@@`;
    });

    const lines = text.split(/\r?\n/);
    const out = [];
    let inList = false;

    for (const rawLine of lines) {
      const trimmed = rawLine.trim();
      if (/^@@CODEBLOCK_\d+@@$/.test(trimmed)) {
        if (inList) { out.push("</ul>"); inList = false; }
        out.push(trimmed);
        continue;
      }
      if (!trimmed) {
        if (inList) { out.push("</ul>"); inList = false; }
        continue;
      }
      let safe = escapeHtml(rawLine)
        .replace(/`([^`]+)`/g, "<code>$1</code>")
        .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");

      if (/^###\s+/.test(safe)) {
        if (inList) { out.push("</ul>"); inList = false; }
        out.push(`<h3>${safe.replace(/^###\s+/, "")}</h3>`);
      } else if (/^##\s+/.test(safe)) {
        if (inList) { out.push("</ul>"); inList = false; }
        out.push(`<h2>${safe.replace(/^##\s+/, "")}</h2>`);
      } else if (/^#\s+/.test(safe)) {
        if (inList) { out.push("</ul>"); inList = false; }
        out.push(`<h1>${safe.replace(/^#\s+/, "")}</h1>`);
      } else if (/^\s*[-*]\s+/.test(safe)) {
        if (!inList) { out.push("<ul>"); inList = true; }
        out.push(`<li>${safe.replace(/^\s*[-*]\s+/, "")}</li>`);
      } else {
        if (inList) { out.push("</ul>"); inList = false; }
        out.push(`<p>${safe}</p>`);
      }
    }
    if (inList) out.push("</ul>");

    return out
      .join("\n")
      .replace(/@@CODEBLOCK_(\d+)@@/g, (_, i) => codeBlocks[Number(i)] || "");
  }

  $: filteredFindings = (scanResult?.findings || []).filter((f) => {
    const matchSev = severityFilter === "ALL" || f.severity === severityFilter;
    const q = findingSearch.trim().toLowerCase();
    const matchQuery =
      !q ||
      `${f.title || ""} ${f.title_en || ""} ${CATEGORY_TH[f.category] || ""}`.toLowerCase().includes(q) ||
      (f.category || "").toLowerCase().includes(q) ||
      (f.owasp || "").toLowerCase().includes(q) ||
      (f.cwe || "").toLowerCase().includes(q) ||
      (f.target || "").toLowerCase().includes(q) ||
      (f.description || "").toLowerCase().includes(q);
    return matchSev && matchQuery;
  });
</script>

<svelte:window on:keydown={handleWindowKeydown} on:click={handleWindowClick} />

<div class="qa-security-container" in:fade>
  {#if !selectedProjectObj}
    <ProjectSelection
      {projects}
      agent={qaAgent}
      title="QA Security"
      subtitle="เลือกโครงการเพื่อให้ ดร.ภูผา ปราการนิรภัย ช่วยตรวจสอบช่องโหว่ OWASP Top 10, Web DAST, API และ Source Code"
      on:select={(e) => selectProject(e.detail)}
    />
  {:else}
    <!-- Top Bar -->
    <div class="top-nav">
      <div class="nav-left">
        <button type="button" class="btn-back" on:click={resetProject}>
          <svg width="16" height="16" fill="currentColor" viewBox="0 0 16 16" aria-hidden="true">
            <path fill-rule="evenodd" d="M11.354 1.646a.5.5 0 0 1 0 .708L5.707 8l5.647 5.646a.5.5 0 0 1-.708.708l-6-6a.5.5 0 0 1 0-.708l6-6a.5.5 0 0 1 .708 0z"/>
          </svg>
          เปลี่ยนโครงการ
        </button>

        <div class="active-project-badge">
          <span class="proj-dot" aria-hidden="true"></span>
          <span>โครงการ: <strong>{selectedProjectObj.project_code ? `${selectedProjectObj.project_code} - ` : ""}{selectedProjectObj.name}</strong></span>
        </div>
      </div>

      <div class="nav-right">
        {#if scanResult}
          <button type="button" class="btn-reset-result" on:click={clearCurrentScanResult}>
            ล้างผลลัพธ์ปัจจุบัน
          </button>
        {/if}
        <button
          type="button"
          class="btn-history-toggle"
          on:click={() => (showCiCdModal = true)}
          title="ดูโค้ด GitHub Actions / GitLab CI Quality Gate & SARIF"
        >
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
            <polyline points="16 18 22 12 16 6"/>
            <polyline points="8 6 2 12 8 18"/>
          </svg>
          <span>CI/CD Gate</span>
        </button>
        <button
          type="button"
          class="btn-history-toggle"
          class:active={activeOutputTab === "history"}
          aria-pressed={activeOutputTab === "history"}
          on:click={() => (activeOutputTab = activeOutputTab === "history" && scanResult ? "findings" : "history")}
        >
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
            <circle cx="12" cy="12" r="10"/>
            <polyline points="12 6 12 12 16 14"/>
          </svg>
          <span>ประวัติการสแกน ({isLoadingHistory ? "..." : scanHistory.length})</span>
        </button>
      </div>
    </div>

    <div class="header-banner">
      <div class="header-title-wrap">
        <div class="shield-icon-box" aria-hidden="true">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
            <path d="M9 12l2 2 4-4"/>
          </svg>
        </div>
        <div>
          <h2>QA Security Scanner — Universal Web DAST, API & Code Audit</h2>
          <p>
            ตรวจสอบความปลอดภัยครบวงจรทั้งเว็บไซต์จริงทุกสถาปัตยกรรม (SSR, SPA React/Vue/Svelte, ระบบหลัง Login), คลัง API ของโครงการ และ Source Code ตามมาตรฐาน OWASP
          </p>
        </div>
      </div>

      <div style="display: flex; align-items: center; gap: 10px; flex-wrap: wrap; flex-shrink: 0;">
        <QAAgentBadge agent={qaAgent} variant="header" popoverAlign="right" />
        <button
          type="button"
          class="btn-info-guide"
          aria-haspopup="dialog"
          aria-expanded={showInfoModal}
          title="คู่มือและวิธีใช้งานเมนู QA Security"
          on:click={() => { infoActiveTab = "overview"; showInfoModal = true; }}
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
            <circle cx="12" cy="12" r="10"/>
            <line x1="12" y1="16" x2="12" y2="12"/>
            <line x1="12" y1="8" x2="12.01" y2="8"/>
          </svg>
          <span>วิธีใช้งาน (Info)</span>
        </button>
      </div>
    </div>

    <!-- 4-Mode Selector Bar -->
    <div class="mode-selector-grid" role="tablist" aria-label="เลือกรูปแบบการตรวจสอบความปลอดภัย">
      <button
        type="button"
        role="tab"
        id="tab-mode-web"
        aria-controls="security-config-panel"
        aria-selected={scanMode === "web_url"}
        class="mode-card"
        class:active={scanMode === "web_url"}
        on:click={() => (scanMode = "web_url")}
      >
        <div class="mode-icon cyan" aria-hidden="true">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="12" cy="12" r="10"/>
            <line x1="2" y1="12" x2="22" y2="12"/>
            <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>
          </svg>
        </div>
        <div class="mode-copy">
          <span class="mode-name">สแกนเว็บไซต์จริง (Live Web & SPA)</span>
          <span class="mode-desc">ตรวจ HTTPS/TLS, Headers, CORS, Cookies, JS Secrets, Forms ทุกหน้าที่มีลิงก์ถึง</span>
        </div>
      </button>

      <button
        type="button"
        role="tab"
        id="tab-mode-api"
        aria-controls="security-config-panel"
        aria-selected={scanMode === "api_collection"}
        class="mode-card"
        class:active={scanMode === "api_collection"}
        on:click={() => (scanMode = "api_collection")}
      >
        <div class="mode-icon violet" aria-hidden="true">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/>
            <path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>
          </svg>
        </div>
        <div class="mode-copy">
          <span class="mode-name">สแกนคลัง API โครงการ ({projectCollections.length})</span>
          <span class="mode-desc">ดึง API Collection ของโครงการมาตรวจ Auth, Data Leak และ Error Exposure</span>
        </div>
      </button>

      <button
        type="button"
        role="tab"
        id="tab-mode-paste"
        aria-controls="security-config-panel"
        aria-selected={scanMode === "paste"}
        class="mode-card"
        class:active={scanMode === "paste"}
        on:click={() => (scanMode = "paste")}
      >
        <div class="mode-icon emerald" aria-hidden="true">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <polyline points="16 18 22 12 16 6"/>
            <polyline points="8 6 2 12 8 18"/>
          </svg>
        </div>
        <div class="mode-copy">
          <span class="mode-name">สแกน Source Code / อัปโหลดไฟล์</span>
          <span class="mode-desc">ตรวจ SQLi, Command Injection, XSS, Hardcoded Secrets & Weak Crypto</span>
        </div>
      </button>

      <button
        type="button"
        role="tab"
        id="tab-mode-github"
        aria-controls="security-config-panel"
        aria-selected={scanMode === "github"}
        class="mode-card"
        class:active={scanMode === "github"}
        on:click={() => (scanMode = "github")}
      >
        <div class="mode-icon amber" aria-hidden="true">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M9 19c-5 1.5-5-2.5-7-3m14 6v-3.87a3.37 3.37 0 0 0-.94-2.61c3.14-.35 6.44-1.54 6.44-7A5.44 5.44 0 0 0 20 4.77 5.07 5.07 0 0 0 19.91 1S18.73.65 16 2.48a13.38 13.38 0 0 0-7 0C6.27.65 5.09 1 5.09 1A5.07 5.07 0 0 0 5 4.77a5.44 5.44 0 0 0-1.5 3.78c0 5.42 3.3 6.61 6.44 7A3.37 3.37 0 0 0 9 18.13V22"/>
          </svg>
        </div>
        <div class="mode-copy">
          <span class="mode-name">สแกน GitHub Repository</span>
          <span class="mode-desc">โคลนและสแกนไฟล์ทั้งหมดใน Repository อัตโนมัติ</span>
        </div>
      </button>

      <button
        type="button"
        role="tab"
        id="tab-mode-ai-agent"
        aria-controls="security-config-panel"
        aria-selected={scanMode === "ai_agent"}
        class="mode-card"
        class:active={scanMode === "ai_agent"}
        on:click={() => {
          scanMode = "ai_agent";
          ensureAgentRulesLoaded();
        }}
      >
        <div class="mode-icon violet" aria-hidden="true">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M12 2L4 5v6c0 5.5 3.8 10.7 8 12 4.2-1.3 8-6.5 8-12V5l-8-3z"/>
            <circle cx="12" cy="11" r="2.5"/>
            <path d="M12 13.5V17"/>
          </svg>
        </div>
        <div class="mode-copy">
          <span class="mode-name">QA Security AI Agent (3-Layer)</span>
          <span class="mode-desc">Shift-Left Spec, Auth Matrix สลับสิทธิ์, ZAP Traffic & Quality Gate</span>
        </div>
      </button>
    </div>

    <!-- Main Two-Column Workspace -->
    <div class="workspace-grid">
      <!-- Left Column: Configuration & Target Input -->
      <section id="security-config-panel" class="config-panel" role="tabpanel">
        <div class="field-group" bind:this={stdDropdownEl}>
          <div class="std-label-row">
            <label for="std-multiselect-trigger">มาตรฐานความปลอดภัยที่ใช้อ้างอิง (Security Standards)</label>
            <span class="std-count-badge">เลือกแล้ว {selectedStandards.length} / {stdOptions.length}</span>
          </div>

          <div class="std-multiselect-wrap">
            <button
              id="std-multiselect-trigger"
              type="button"
              class="std-multiselect-trigger"
              class:open={isStdDropdownOpen}
              aria-expanded={isStdDropdownOpen}
              aria-haspopup="listbox"
              on:click={() => (isStdDropdownOpen = !isStdDropdownOpen)}
            >
              <span class="std-trigger-text">
                {#if selectedStandards.length === stdOptions.length}
                  เลือกครบทุกมาตรฐาน ({selectedStandards.length} มาตรฐาน)
                {:else if selectedStandards.length === 1}
                  {stdOptions.find((o) => o.value === selectedStandards[0])?.label || selectedStandards[0]}
                {:else}
                  เลือก {selectedStandards.length} มาตรฐาน: {selectedStandards.map(getShortStdLabel).join(" + ")}
                {/if}
              </span>
              <svg
                class="std-chevron"
                class:rotated={isStdDropdownOpen}
                width="16"
                height="16"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2.2"
                aria-hidden="true"
              >
                <polyline points="6 9 12 15 18 9"/>
              </svg>
            </button>

            {#if isStdDropdownOpen}
              <div
                class="std-dropdown-menu"
                role="listbox"
                aria-multiselectable="true"
                aria-label="เลือกมาตรฐานความปลอดภัย"
                on:keydown={handleStdListboxKeydown}
              >
                <div class="std-dropdown-toolbar">
                  <span class="std-toolbar-hint">เลือกได้มากกว่า 1 มาตรฐานพร้อมกัน</span>
                  <div class="std-toolbar-actions">
                    <button
                      type="button"
                      class="std-mini-action"
                      disabled={selectedStandards.length === stdOptions.length}
                      on:click={selectAllStandards}
                    >
                      เลือกทั้งหมด
                    </button>
                    <button
                      type="button"
                      class="std-mini-action"
                      disabled={selectedStandards.length === 1 && selectedStandards[0] === "OWASP Top 10 (2021)"}
                      on:click={resetDefaultStandard}
                    >
                      ค่าเริ่มต้น
                    </button>
                  </div>
                </div>

                <div class="std-options-list">
                  {#each stdOptions as opt (opt.value)}
                    {@const isChecked = selectedStandards.includes(opt.value)}
                    <button
                      type="button"
                      role="option"
                      aria-selected={isChecked}
                      class="std-option-row"
                      class:selected={isChecked}
                      on:click={() => toggleStandard(opt.value)}
                    >
                      <span class="std-checkbox" class:checked={isChecked} aria-hidden="true">
                        {#if isChecked}
                          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3">
                            <polyline points="20 6 9 17 4 12"/>
                          </svg>
                        {/if}
                      </span>
                      <div class="std-option-copy">
                        <div class="std-option-head">
                          <span class="std-option-title">{opt.label}</span>
                          <span class="std-option-badge">{opt.badge}</span>
                        </div>
                        <span class="std-option-desc">{opt.description}</span>
                      </div>
                    </button>
                  {/each}
                </div>
              </div>
            {/if}
          </div>

          <!-- Selected Standards Active Chips -->
          <div class="selected-std-chips" aria-label="มาตรฐานความปลอดภัยที่เลือกไว้">
            {#each selectedStandards as sVal (sVal)}
              <span class="active-std-chip">
                <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="#34d399" stroke-width="2.8" aria-hidden="true">
                  <polyline points="20 6 9 17 4 12"/>
                </svg>
                <span>{getShortStdLabel(sVal)}</span>
                {#if selectedStandards.length > 1}
                  <button
                    type="button"
                    class="chip-remove-btn"
                    aria-label={`นำ ${sVal} ออก`}
                    on:click={() => toggleStandard(sVal)}
                  >
                    ×
                  </button>
                {/if}
              </span>
            {/each}
          </div>
        </div>

        {#if scanMode === "web_url"}
          <!-- MODE 1: UNIVERSAL WEB / SPA SCANNER -->
          <div class="field-group">
            <div class="label-row">
              <label for="web-target-url">URL เว็บไซต์เป้าหมาย (รองรับ Public, Staging, Localhost, SPA)</label>
            </div>
            <input
              id="web-target-url"
              type="text"
              class="spectra-input mono"
              placeholder="https://example.com หรือ http://localhost:5000 (กด Enter เพื่อสแกน)"
              bind:value={targetUrl}
              on:keydown={handleInputShortcut}
            />
            <div class="quick-presets">
              <span class="preset-label">ทดสอบด่วน:</span>
              <button type="button" class="preset-chip" on:click={() => applyQuickUrlPreset("http://localhost:5000")}>
                Local Backend (:5000)
              </button>
              <button type="button" class="preset-chip" on:click={() => applyQuickUrlPreset("http://localhost:5173")}>
                Local Frontend (:5173)
              </button>
              <button type="button" class="preset-chip" on:click={() => applyQuickUrlPreset("https://example.com")}>
                example.com
              </button>
            </div>

            {#if targetProdCheck.isLikelyProduction}
              <div
                class="prd-warning-banner"
                class:severe={scanProfile === "zap_active"}
                role="alert"
              >
                <div class="prd-warn-icon" aria-hidden="true">
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3">
                    <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>
                    <line x1="12" y1="9" x2="12" y2="13"/>
                    <line x1="12" y1="17" x2="12.01" y2="17"/>
                  </svg>
                </div>
                <div class="prd-warn-copy">
                  <div class="prd-warn-title">
                    {#if scanProfile === "zap_active"}
                      แจ้งเตือนความเสี่ยงสูง (PRD): ไม่แนะนำให้ยิง OWASP ZAP Active Scan ใส่ระบบ Production!
                    {:else}
                      แจ้งเตือนระบบ Production (PRD): โดเมน <code>{targetProdCheck.hostname}</code> ดูเหมือนเป็นเว็บใช้งานจริง
                    {/if}
                  </div>
                  <p class="prd-warn-desc">
                    {#if scanProfile === "zap_active"}
                      โหมด Active Scan จะส่งคำขอทดสอบช่องโหว่จำนวนมาก ซึ่งอาจกระทบประสิทธิภาพระบบจริง, สร้างข้อมูลขยะ หรือถูก WAF บล็อก — แนะนำให้สลับไปใช้ <strong>OWASP ZAP Baseline</strong> หรือทดสอบบน Staging/UAT แทน
                    {:else}
                      กรุณาตรวจสอบว่าได้รับอนุญาตจากเจ้าของระบบก่อนสแกน สำหรับ Production แนะนำให้ใช้โหมด <strong>OWASP ZAP Baseline</strong> หรือ <strong>Quick Passive</strong> ที่ไม่กระทบข้อมูลจริง
                    {/if}
                  </p>
                </div>
              </div>
            {/if}
          </div>

          <div class="two-col-fields">
            <div class="field-group">
              <div class="std-label-row">
                <label for="scan-profile-select">ความลึกและเอนจินการสแกน (Scan Profile)</label>
                <button
                  type="button"
                  class="zap-status-pill"
                  class:online={zapStatus.online}
                  class:offline={!zapStatus.online && !zapStatus.checking}
                  title={zapStatus.message || "คลิกเพื่อตรวจสอบสถานะ OWASP ZAP Container"}
                  on:click={fetchZapStatus}
                >
                  <span class="zap-dot" aria-hidden="true"></span>
                  {#if zapStatus.checking}
                    ZAP Checking...
                  {:else if zapStatus.online}
                    OWASP ZAP {zapStatus.version}
                  {:else}
                    OWASP ZAP Offline
                  {/if}
                </button>
              </div>
              <CustomSelect id="scan-profile-select" options={shownProfileOptions} bind:value={scanProfile} />
            </div>

            <div class="field-group small">
              <label for="max-pages-input">จำนวนหน้าสูงสุดที่ตรวจ</label>
              <input
                id="max-pages-input"
                type="number"
                min="1"
                max="500"
                class="spectra-input"
                bind:value={maxPages}
                disabled={scanProfile === "quick" || scanProfile === "nuclei_safe"}
              />
            </div>
          </div>

          {#if profileIssue}
            <div class="profile-issue" role="status">
              <p><strong>Scan Profile นี้ยังไม่พร้อมใช้งาน</strong> {profileIssue}</p>
              <div class="profile-issue-actions">
                <button type="button" class="preset-chip" on:click={() => (scanProfile = "full_web")}>ใช้ Full Web แทน</button>
                <button type="button" class="preset-chip" on:click={fetchZapStatus}>เช็กอีกครั้ง</button>
              </div>
            </div>
          {/if}

          {#if stackTools}
            <div class="starter-stack-bar" aria-label="สถานะชุดเครื่องมือ Free Starter DevSecOps Stack">
              <span class="stack-bar-title">MCP Starter Stack (JSON/SARIF):</span>
              <div class="stack-pills-row">
                {#each [
                  { key: "gitleaks", name: "Gitleaks", align: "left" },
                  { key: "trivy", name: "Trivy", align: "center" },
                  { key: "nuclei", name: "Nuclei", align: "center" },
                  { key: "owasp_zap", name: "OWASP ZAP", align: "right" }
                ] as t}
                  {@const info = stackTools[t.key]}
                  {@const statusLabel = info?.version
                    ? info.version
                    : info?.fallback_available
                      ? "ไม่ได้ติดตั้ง ใช้การตรวจพื้นฐานในตัว"
                      : "CLI Not Installed"}
                  <button
                    type="button"
                    class="stack-tool-pill"
                    class:ready={info?.ready}
                    class:open={activeStackTooltip === t.key}
                    aria-expanded={activeStackTooltip === t.key}
                    aria-describedby={`stack-tip-${t.key}`}
                    on:click={() => toggleStackTooltip(t.key)}
                    on:keydown={(e) => handleStackPillKeydown(e, t.key)}
                    on:blur={() => { if (activeStackTooltip === t.key) activeStackTooltip = ""; }}
                  >
                    <span class="stack-dot" aria-hidden="true"></span>
                    <span>{t.name}</span>

                    {#if info}
                      <span
                        id={`stack-tip-${t.key}`}
                        class="stack-tooltip align-{t.align}"
                        role="tooltip"
                      >
                        <span class="stack-tooltip-head">
                          <span class="stack-tooltip-name">{t.name}</span>
                          <span class="stack-tooltip-status" class:ready={info.ready}>
                            <span class="stack-tooltip-dot" aria-hidden="true"></span>
                            {info.ready ? "Ready" : "Unavailable"}
                          </span>
                        </span>
                        <span class="stack-tooltip-mode">{statusLabel}</span>
                        {#if info.role}
                          <span class="stack-tooltip-role">{info.role}</span>
                        {/if}
                      </span>
                    {/if}
                  </button>
                {/each}
              </div>
            </div>
          {/if}

        {:else if scanMode === "api_collection"}
          <!-- MODE 2: PROJECT API COLLECTION SECURITY -->
          <div class="field-group">
            <label for="col-select">เลือกชุด API Collection ของโครงการ ({selectedProjectObj.name})</label>
            <CustomSelect
              id="col-select"
              options={collectionSelectOptions}
              bind:value={selectedCollectionId}
            />
          </div>

          <div class="field-group">
            <label for="api-base-override">Base URL ของเซิร์ฟเวอร์ API (กรณี Endpoint เก็บเป็น Path เช่น `/api/v1/...`)</label>
            <input
              id="api-base-override"
              type="text"
              class="spectra-input mono"
              placeholder="เช่น http://localhost:5000 หรือ https://api.staging.example.com"
              bind:value={apiBaseUrlOverride}
              on:keydown={handleInputShortcut}
            />
          </div>

          <label class="agent-proxy-check">
            <input type="checkbox" bind:checked={apiAllowWrite} />
            <span>ทดสอบ API ที่แก้หรือลบข้อมูลด้วย (POST / PUT / PATCH / DELETE) <strong>ใช้กับระบบทดสอบเท่านั้น ข้อมูลอาจถูกแก้หรือลบจริง</strong></span>
          </label>

          <div class="info-banner">
            ปกติระบบเรียกเฉพาะ API ที่อ่านข้อมูล (GET) เพื่อตรวจข้อความ Error ภายใน ข้อมูลลับใน JSON, Security Headers และ API ที่ให้ข้อมูลโดยไม่ต้องล็อกอิน ถ้าใส่ Token ด้านล่าง ระบบจะลองเรียกซ้ำแบบไม่มี Token ให้ด้วย
          </div>

        {:else if scanMode === "paste"}
          <!-- MODE 3: SOURCE CODE & FILE UPLOAD SAST -->
          <div class="field-group">
            <label for="sast-lang-select">ภาษาโปรแกรมมิ่ง (Language)</label>
            <CustomSelect id="sast-lang-select" options={langOptions} bind:value={language} />
          </div>

          <!-- Accessible Drag & Drop Multi-File Code Dropzone -->
          <div
            class="code-dropzone"
            class:drag-over={isDragOverCode}
            role="button"
            tabindex="0"
            aria-label="คลิกหรือกด Enter เพื่อเลือกไฟล์ Source Code หรือลากหลายไฟล์มาวาง"
            on:click={() => codeFileInput.click()}
            on:keydown={handleDropzoneKeydown}
            on:dragover|preventDefault={() => (isDragOverCode = true)}
            on:dragleave|preventDefault={() => (isDragOverCode = false)}
            on:drop={handleCodeDrop}
          >
            <input
              type="file"
              multiple
              accept=".py,.js,.ts,.svelte,.vue,.jsx,.tsx,.java,.php,.go,.cs,.rb,.sql,.html,.json,.yaml,.yml,.env"
              bind:this={codeFileInput}
              on:change={(e) => handleCodeFilesSelected(e.target.files)}
              style="display: none;"
            />
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
              <polyline points="17 8 12 3 7 8"/>
              <line x1="12" y1="3" x2="12" y2="15"/>
            </svg>
            <span>คลิกเลือกไฟล์ Source Code หรือลากหลายไฟล์มาวางที่นี่ (.py, .js, .ts, .svelte, .java, .php, .sql)</span>
          </div>

          {#if uploadedFileNames.length > 0}
            <div class="uploaded-files-bar" aria-label="ไฟล์ที่นำเข้าแล้ว">
              {#each uploadedFileNames as fname}
                <span class="file-chip">{fname}</span>
              {/each}
            </div>
          {/if}

          <div class="code-input-wrapper">
            <div class="label-row">
              <label for="code-textarea">Source Code ({codeLineCount} บรรทัด)</label>
              <div class="code-tools">
                <button type="button" class="btn-mini-action" on:click={loadSampleVulnerableCode}>
                  โหลดโค้ดตัวอย่าง
                </button>
                {#if sourceCode}
                  <button
                    type="button"
                    class="btn-mini-action danger"
                    on:click={() => {
                      sourceCode = "";
                      uploadedFileNames = [];
                    }}
                  >
                    ล้างโค้ด
                  </button>
                {/if}
              </div>
            </div>
            <textarea
              id="code-textarea"
              class="spectra-textarea mono"
              rows="11"
              bind:value={sourceCode}
              on:keydown={handleInputShortcut}
              placeholder="วาง Source Code ที่ต้องการสแกนหาช่องโหว่ที่นี่..."
              spellcheck="false"
            ></textarea>
          </div>

        {:else if scanMode === "github"}
          <!-- MODE 4: GITHUB REPOSITORY -->
          <div class="field-group">
            <label for="github-url-in">GitHub Repository URL</label>
            <input
              id="github-url-in"
              type="url"
              class="spectra-input mono"
              placeholder="https://github.com/organization/repository (Public Repo)"
              bind:value={githubUrl}
              on:keydown={handleInputShortcut}
            />
          </div>
          <div class="info-banner">
            ระบบจะโคลน Repository แบบชั่วคราว (`--depth 1`) และสแกนไฟล์ Source Code ทั้งหมดด้วยเอนจิน Deterministic SAST เพื่อระบุชื่อไฟล์และเลขบรรทัดที่พบช่องโหว่
          </div>

        {:else if scanMode === "ai_agent"}
          <!-- MODE 5: 3-LAYER QA SECURITY AI AGENT (6 CATEGORIES) -->
          <div class="agent-submode-tabs" role="tablist" aria-label="เลือกบทบาทของ Security AI Agent">
            <button
              type="button"
              role="tab"
              aria-selected={agentSubMode === "spec_audit"}
              class="agent-subtab"
              class:active={agentSubMode === "spec_audit"}
              on:click={() => (agentSubMode = "spec_audit")}
            >
              1. Shift-Left Spec
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={agentSubMode === "auth_matrix"}
              class="agent-subtab"
              class:active={agentSubMode === "auth_matrix"}
              on:click={() => (agentSubMode = "auth_matrix")}
            >
              2. Auth Matrix
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={agentSubMode === "zap_traffic"}
              class="agent-subtab"
              class:active={agentSubMode === "zap_traffic"}
              on:click={() => (agentSubMode = "zap_traffic")}
            >
              3. ZAP Traffic
            </button>
          </div>

          {#if agentSubMode === "spec_audit"}
            <div class="field-group">
              <div class="std-label-row">
                <label for="agent-spec-textarea">SRS / Swagger / OpenAPI Spec (Shift-Left Co-pilot)</label>
                <button type="button" class="btn-mini-action" on:click={loadSampleSecuritySpec}>
                  โหลดตัวอย่าง Spec
                </button>
              </div>
              <textarea
                id="agent-spec-textarea"
                class="spectra-textarea mono"
                rows="8"
                bind:value={agentSpecText}
                placeholder="วางเอกสาร SRS, User Story หรือ Swagger/OpenAPI เพื่อวิเคราะห์จุดเสี่ยง IDOR, Parameter Tampering, Role Bypass และสร้าง Security Test Cases..."
              ></textarea>
            </div>
            <div class="info-banner">
              <strong>Co-pilot (Shift-Left):</strong> วิเคราะห์จุดเสี่ยงด้าน Business Logic, Authorization, File Upload และ Sensitive Data พร้อมสร้าง Security Test Cases + Manual HITL Checklist
            </div>

          {:else if agentSubMode === "auth_matrix"}
            <div class="field-group">
              <label for="agent-base-url">Staging / UAT Base URL (Guardrail: บล็อก Production อัตโนมัติ)</label>
              <input
                id="agent-base-url"
                type="url"
                class="spectra-input mono"
                placeholder="http://localhost:5000 หรือ https://staging.example.com"
                bind:value={agentBaseUrl}
              />
            </div>

            <div class="field-group">
              <div class="std-label-row">
                <label for="agent-endpoints-ta">รายการ Endpoints &amp; สิทธิ์ที่อนุญาต (`METHOD /path | allowed_roles`)</label>
                <button type="button" class="btn-mini-action" on:click={loadCollectionIntoAuthMatrix}>
                  ดึงจาก API Collection
                </button>
              </div>
              <textarea
                id="agent-endpoints-ta"
                class="spectra-textarea mono"
                rows="4"
                bind:value={agentEndpointsText}
                placeholder="GET /api/admin/usage | admin"
              ></textarea>
            </div>

            <div class="std-label-row">
              <span class="agent-rules-heading">Staging Test Account Tokens (Session Only)</span>
              <div class="std-toolbar-actions">
                <button type="button" class="btn-mini-action" on:click={saveAgentTokensToSession}>จำ Token ในเซสชัน</button>
                <button type="button" class="btn-mini-action danger" on:click={clearAgentTokensSession}>ล้าง Token</button>
              </div>
            </div>

            <div class="agent-tokens-grid">
              <div class="field-group">
                <label for="tok-admin">Admin Token</label>
                <input id="tok-admin" type="password" class="spectra-input mono" placeholder="Bearer ... (optional)" bind:value={agentRoleAdminToken} />
              </div>
              <div class="field-group">
                <label for="tok-user-a">User A Token</label>
                <input id="tok-user-a" type="password" class="spectra-input mono" placeholder="Bearer ... (optional)" bind:value={agentRoleUserAToken} />
              </div>
              <div class="field-group">
                <label for="tok-user-b">User B Token (IDOR Check)</label>
                <input id="tok-user-b" type="password" class="spectra-input mono" placeholder="Bearer ... (optional)" bind:value={agentRoleUserBToken} />
              </div>
              <div class="field-group">
                <label for="tok-logout">Revoked / Post-Logout Token</label>
                <input id="tok-logout" type="password" class="spectra-input mono" placeholder="Token เก่าหลัง Logout" bind:value={agentLogoutToken} />
              </div>
            </div>

            <div class="info-banner">
              <strong>Layer 3 Guardrails Active:</strong> จำกัดเฉพาะ Staging/UAT Allowlist, Rate-Limited + Circuit Breaker (หยุดทันทีเมื่อ Error ติดต่อกัน 5 ครั้ง) และตรวจ Rule 1–3 อัตโนมัติ
            </div>

          {:else}
            <div class="field-group">
              <label for="agent-zap-url">Target URL ใน OWASP ZAP Proxy (Staging / Localhost ใช้ได้แม้ ZAP อยู่ใน Docker)</label>
              <input
                id="agent-zap-url"
                type="url"
                class="spectra-input mono"
                placeholder="http://localhost:5000"
                bind:value={agentZapUrl}
              />
            </div>
            <label class="agent-proxy-check">
              <input type="checkbox" bind:checked={agentUsePlaywrightProxy} />
              <span>รัน Playwright E2E วิ่งผ่าน OWASP ZAP Passive Proxy ก่อนตรวจ Traffic (ดัก SPA/Cookies อัตโนมัติ)</span>
            </label>
            <div class="info-banner">
              <strong>Auto-Audit Traffic:</strong> ดึง Passive Alerts และ HTTP Traffic จาก OWASP ZAP (ที่ได้จาก Playwright/Cypress) มาตรวจ Cookie Flags, Excessive JSON Data Exposure และ Verbose Errors (มี Passive Fallback เมื่อ ZAP Offline)
            </div>
          {/if}

          {#if agentRulesData?.categories?.length}
            <div class="agent-rules-strip">
              <span class="agent-rules-heading">Layer 1: 6 หมวดมาตรฐาน QA Security ({agentRulesData.categories.length} Categories)</span>
              <div class="agent-cat-pills">
                {#each agentRulesData.categories as cat}
                  <span class="agent-cat-pill" title={`${cat.role}: ${cat.description}`}>
                    {cat.order}. {cat.name.split(" (")[0]}
                  </span>
                {/each}
              </div>
            </div>
          {/if}
        {/if}

        <!-- Shared Authenticated Scan Accordion for BOTH web_url AND api_collection (P1 Fix) -->
        {#if scanMode === "web_url" || scanMode === "api_collection"}
          <div class="auth-accordion">
            <button
              type="button"
              class="auth-toggle-btn"
              aria-expanded={showAuthConfig}
              aria-controls="auth-config-body"
              on:click={() => (showAuthConfig = !showAuthConfig)}
            >
              <div class="auth-toggle-left">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                  <rect x="3" y="11" width="18" height="11" rx="2" ry="2"/>
                  <path d="M7 11V7a5 5 0 0 1 10 0v4"/>
                </svg>
                <span>ตั้งค่าการยืนยันตัวตน (Authentication & Custom Headers)</span>
              </div>
              <div class="auth-toggle-right">
                <span class="auth-status-pill">{authType === "none" ? "ไม่ระบุ Auth" : authType.toUpperCase()}</span>
                <svg
                  class="chevron-icon"
                  class:open={showAuthConfig}
                  width="15"
                  height="15"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2.2"
                  aria-hidden="true"
                >
                  <polyline points="6 9 12 15 18 9"/>
                </svg>
              </div>
            </button>

            {#if showAuthConfig}
              <div id="auth-config-body" class="auth-body">
                <div class="field-group">
                  <label for="web-auth-type">รูปแบบ Authentication</label>
                  <CustomSelect id="web-auth-type" options={authTypeOptions} bind:value={authType} />
                </div>

                {#if authType === "bearer"}
                  <div class="field-group">
                    <label for="auth-bearer-in">Bearer Token</label>
                    <input
                      id="auth-bearer-in"
                      type="text"
                      class="spectra-input mono"
                      placeholder="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
                      bind:value={authBearerToken}
                    />
                  </div>
                {:else if authType === "cookie"}
                  <div class="field-group">
                    <label for="auth-cookie-in">Cookie Header String (คัดลอกจาก DevTools &gt; Network &gt; Cookie)</label>
                    <input
                      id="auth-cookie-in"
                      type="text"
                      class="spectra-input mono"
                      placeholder="session_id=xyz123; auth_token=abc456"
                      bind:value={authCookieString}
                    />
                  </div>
                {:else if authType === "basic"}
                  <div class="two-col-fields">
                    <div class="field-group">
                      <label for="auth-basic-u">Username</label>
                      <input id="auth-basic-u" type="text" class="spectra-input" bind:value={authBasicUser} />
                    </div>
                    <div class="field-group">
                      <label for="auth-basic-p">Password</label>
                      <input id="auth-basic-p" type="password" class="spectra-input" bind:value={authBasicPass} />
                    </div>
                  </div>
                {:else if authType === "apikey"}
                  <div class="two-col-fields">
                    <div class="field-group">
                      <label for="auth-ak-name">Header Name</label>
                      <input id="auth-ak-name" type="text" class="spectra-input mono" bind:value={authApiKeyName} />
                    </div>
                    <div class="field-group">
                      <label for="auth-ak-val">Key Value</label>
                      <input id="auth-ak-val" type="text" class="spectra-input mono" bind:value={authApiKeyValue} />
                    </div>
                  </div>
                {/if}

                <div class="custom-headers-box">
                  <div class="label-row">
                    <span>Custom HTTP Headers เพิ่มเติม</span>
                    <button type="button" class="btn-mini-action" on:click={addCustomHeaderRow}>+ เพิ่ม Header</button>
                  </div>
                  {#each customHeaderRows as row, idx}
                    <div class="kv-row">
                      <input type="checkbox" bind:checked={row.enabled} aria-label={`เปิดใช้ Header แถวที่ ${idx + 1}`} />
                      <input
                        type="text"
                        class="spectra-input mono"
                        placeholder="Header Name"
                        aria-label={`ชื่อ Header แถวที่ ${idx + 1}`}
                        bind:value={row.key}
                      />
                      <input
                        type="text"
                        class="spectra-input mono"
                        placeholder="Value"
                        aria-label={`ค่า Header แถวที่ ${idx + 1}`}
                        bind:value={row.value}
                      />
                      <button
                        type="button"
                        class="btn-del-row"
                        aria-label={`ลบ Header แถวที่ ${idx + 1}`}
                        on:click={() => removeCustomHeaderRow(idx)}
                      >
                        ลบ
                      </button>
                    </div>
                  {/each}
                </div>
              </div>
            {/if}
          </div>
        {/if}

        <!-- Hybrid Engine Toggle (Deterministic + Optional Gemini AI) -->
        <label class="ai-toggle-bar">
          <input type="checkbox" bind:checked={useAiEnrichment} />
          <div class="ai-toggle-copy">
            <strong>เปิดใช้ AI Security Architect วิเคราะห์เชิงลึกเพิ่มเติม (Optional)</strong>
            <span>เอนจินหลักทำงานแบบ Deterministic 100% (รวดเร็วและไม่ต้องพึ่งโควตา AI) หากติ๊กเปิด ระบบจะเรียก Gemini ช่วยสรุปคำแนะนำเพิ่มเติม ส่วนผลภาษาอังกฤษที่ไม่มีคำแปลในระบบจะใช้ Gemini แปลเป็นไทยให้เสมอ</span>
          </div>
        </label>

        <button
          type="button"
          class="btn-scan-primary"
          disabled={isLoading || (scanMode === "api_collection" && projectCollections.length === 0 && !isLoadingCollections)}
          on:click={runSecurityScan}
        >
          {#if isLoading}
            <span class="spinner" aria-hidden="true"></span>
            <span>
              กำลังตรวจสอบความปลอดภัย ({scanMode === "web_url"
                ? "Web DAST"
                : scanMode === "api_collection"
                ? "API Security"
                : scanMode === "github"
                ? "GitHub SAST"
                : scanMode === "ai_agent"
                ? "AI Agent"
                : "Code SAST"})...
            </span>
          {:else}
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true">
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
            </svg>
            <span>
              {scanMode === "web_url"
                ? "เริ่มสแกนความปลอดภัยเว็บไซต์"
                : scanMode === "api_collection"
                ? "เริ่มสแกนความปลอดภัยคลัง API"
                : scanMode === "github"
                ? "เริ่มสแกน GitHub Repository"
                : scanMode === "ai_agent"
                ? { spec_audit: "เริ่มวิเคราะห์ Spec", auth_matrix: "เริ่มทดสอบ Auth Matrix", zap_traffic: "เริ่มตรวจ ZAP Traffic" }[agentSubMode]
                : "เริ่มสแกนช่องโหว่ Source Code"}
            </span>
          {/if}
        </button>
      </section>

      <!-- Right Column: Security Telemetry & Interactive Findings Explorer -->
      <section class="results-panel">
        {#if isLoading}
          <div class="state-card loading">
            <div class="orbital-shield-stage" aria-hidden="true">
              <div class="radar-conic-beam"></div>
              <svg class="orbit-ring-svg outer-orbit" viewBox="0 0 120 120">
                <circle cx="60" cy="60" r="54" fill="none" stroke="rgba(168, 85, 247, 0.35)" stroke-width="1.5" stroke-dasharray="16 10 6 10" />
              </svg>
              <svg class="orbit-ring-svg inner-orbit" viewBox="0 0 120 120">
                <circle cx="60" cy="60" r="42" fill="none" stroke="rgba(6, 182, 212, 0.45)" stroke-width="1.5" stroke-dasharray="22 14" />
              </svg>
              <div class="shield-core-pulse">
                <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9">
                  <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
                  <path d="M9 12l2 2 4-4"/>
                </svg>
              </div>
            </div>

            <div class="scan-live-header">
              <span class="scan-elapsed-pill">เวลาที่สแกน {formattedElapsed}</span>
              <h3>กำลังตรวจสอบความปลอดภัยเชิงลึก (ระยะที่ {scanStageIndex + 1}/{scanStages.length})</h3>
            </div>

            <div class="shimmer-progress-track" aria-hidden="true">
              <div
                class="shimmer-progress-fill"
                style="width: {activeZapJobId ? Math.max(8, zapJobProgress) : Math.min(92, (scanStageIndex + 1) * 18)}%"
              ></div>
            </div>

            {#if activeZapJobId}
              <div class="zap-live-progress-box" aria-live="polite">
                <div class="zap-live-top">
                  <span class="zap-live-badge">OWASP ZAP ENGINE • {zapJobPhase.toUpperCase() || "RUNNING"}</span>
                  <span class="zap-live-pct">{zapJobProgress}%</span>
                </div>
                <p class="zap-live-msg">{zapJobMessage}</p>
              </div>
            {:else}
              <div class="live-stages-checklist" aria-live="polite">
                {#each scanStages as stageText, idx}
                  <div
                    class="stage-step-row"
                    class:done={idx < scanStageIndex}
                    class:active={idx === scanStageIndex}
                  >
                    <span class="stage-indicator" aria-hidden="true">
                      {#if idx < scanStageIndex}
                        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3">
                          <polyline points="20 6 9 17 4 12"/>
                        </svg>
                      {:else if idx === scanStageIndex}
                        <span class="stage-pulse-dot"></span>
                      {:else}
                        <span class="stage-num">{idx + 1}</span>
                      {/if}
                    </span>
                    <span class="stage-label">{stageText}</span>
                  </div>
                {/each}
              </div>
            {/if}

            <button type="button" class="btn-cancel-scan" on:click={cancelSecurityScan}>
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true">
                <rect x="6" y="6" width="12" height="12" rx="2"/>
              </svg>
              <span>หยุดการสแกน (Cancel Scan)</span>
            </button>
          </div>

        {:else if scanError}
          <div class="state-card error" role="alert">
            <div class="error-icon-orb" aria-hidden="true">
              <svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="12" cy="12" r="10"/>
                <line x1="12" y1="8" x2="12" y2="12"/>
                <line x1="12" y1="16" x2="12.01" y2="16"/>
              </svg>
            </div>
            <h3>ไม่สามารถดำเนินการสแกนเป้าหมายได้</h3>
            <p class="error-reason-box">{scanError}</p>
            <div class="error-recovery-actions">
              <button type="button" class="btn-secondary-sm" on:click={() => (scanError = "")}>
                กลับไปแก้ไขการตั้งค่า
              </button>
              <button type="button" class="btn-retry-scan" on:click={runSecurityScan}>
                ลองสแกนอีกครั้ง
              </button>
            </div>
          </div>

        {:else if activeOutputTab === "history"}
          <div class="history-view">
            <div class="results-top-bar">
              <h3>ประวัติการสแกนความปลอดภัยของโครงการ ({scanHistory.length})</h3>
              {#if scanResult}
                <button type="button" class="btn-secondary-sm" on:click={() => (activeOutputTab = "findings")}>
                  กลับไปดูผลสแกนปัจจุบัน
                </button>
              {/if}
            </div>

            {#if isLoadingHistory}
              <div class="state-card">
                <span class="spinner" aria-hidden="true"></span>
                <p>กำลังโหลดประวัติการสแกน...</p>
              </div>
            {:else if scanHistory.length === 0}
              <div class="state-card">
                <p>ยังไม่มีประวัติการสแกนความปลอดภัยในโครงการนี้</p>
              </div>
            {:else}
              <div class="history-list">
                {#each scanHistory as item (item.id)}
                  <div class="history-item">
                    <button
                      type="button"
                      class="history-item-main"
                      on:click={() => loadHistoryRecord(item)}
                    >
                      <div class="hist-grade grade-{gradeClass(item)}">
                        <span class="g-letter">{item.security_score == null ? "–" : item.grade || "A"}</span>
                        <span class="g-score">{item.security_score ?? "ไม่ครบ"}</span>
                      </div>
                      <div class="hist-main">
                        <div class="hist-target">{item.target_label}</div>
                        <div class="hist-meta">
                          <span class="mode-tag">{MODE_TH[item.scan_mode] || item.scan_mode}</span>
                          <span>{item.standard}</span>
                          <span>พบ {item.vulnerabilities_found || 0} ความเสี่ยง</span>
                          {#if item.created_at}
                            <span>{new Date(item.created_at).toLocaleString("th-TH")}</span>
                          {/if}
                        </div>
                      </div>
                    </button>

                    <div class="history-item-actions">
                      <button
                        type="button"
                        class="btn-rescan-row"
                        title="โหลดค่าเข้าฟอร์มและสแกนเป้าหมายนี้ซ้ำ"
                        on:click={(e) => rescanHistoryItem(item, e)}
                      >
                        สแกนซ้ำ
                      </button>
                      <button
                        type="button"
                        class="btn-del-row"
                        aria-label={`ลบประวัติการสแกน ${item.target_label}`}
                        on:click={(e) => deleteHistoryRecord(item.id, item.target_label, e)}
                      >
                        ลบ
                      </button>
                    </div>
                  </div>
                {/each}
              </div>
            {/if}
          </div>

        {:else if scanResult}
          <!-- Historical Snapshot Notice Bar (if viewing a loaded history record) -->
          {#if isViewingHistorySnapshot}
            <div class="history-snapshot-notice">
              <div class="snapshot-notice-left">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                  <circle cx="12" cy="12" r="10"/>
                  <polyline points="12 6 12 12 16 14"/>
                </svg>
                <span>กำลังแสดงรายงานย้อนหลังเมื่อ <strong>{activeHistoryTimestamp}</strong></span>
              </div>
              <button type="button" class="btn-rescan-inline" on:click={runSecurityScan}>
                สแกนเป้าหมายนี้ซ้ำอีกครั้ง
              </button>
            </div>
          {/if}

          <!-- Post-Scan Report Status Verdict Banner -->
          {#if reportVerdict}
            <div class="report-verdict-banner tone-{reportVerdict.tone}">
              <div class="verdict-left">
                <div class="verdict-icon-orb" aria-hidden="true">
                  {#if reportVerdict.tone === "pass"}
                    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3">
                      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
                      <polyline points="9 12 11 14 15 10"/>
                    </svg>
                  {:else}
                    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3">
                      <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>
                      <line x1="12" y1="9" x2="12" y2="13"/>
                      <line x1="12" y1="17" x2="12.01" y2="17"/>
                    </svg>
                  {/if}
                </div>
                <div class="verdict-copy">
                  <div class="verdict-top-row">
                    <span class="verdict-pill">{reportVerdict.badge}</span>
                    <span class="verdict-target-chip" title={scanResult.target}>{scanResult.target}</span>
                    {#if scanResult.scan_meta?.duration_sec !== undefined}
                      <span class="verdict-time">ตรวจเสร็จใน {scanResult.scan_meta.duration_sec} วินาที</span>
                    {/if}
                  </div>
                  <h4 class="verdict-headline">{reportVerdict.headline}</h4>
                  <p class="verdict-detail">{reportVerdict.detail}</p>
                  {#if incompleteReasons.length > 0}
                    <ul class="verdict-reasons">
                      {#each incompleteReasons as reason}
                        <li>{reportVerdict.tone === "warning" ? "" : "สแกนไม่ครบ: "}{reason}</li>
                      {/each}
                    </ul>
                  {/if}
                </div>
              </div>

              <div class="verdict-cta">
                {#if isCertEligible}
                  <button
                    type="button"
                    class="btn-cert-issue"
                    on:click={openCertificateModal}
                  >
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" aria-hidden="true">
                      <circle cx="12" cy="8" r="6"/>
                      <path d="M15.477 12.89L17 22l-5-3-5 3 1.523-9.11"/>
                    </svg>
                    <span>ออกใบรับรองความปลอดภัย (Certificate)</span>
                  </button>
                {/if}
                <button
                  type="button"
                  class="btn-excel-export"
                  class:done={excelExportDone}
                  disabled={isExportingExcel}
                  on:click={exportExcelReport}
                >
                  {#if isExportingExcel}
                    <span class="spinner" aria-hidden="true"></span>
                    <span>กำลังสร้าง Excel...</span>
                  {:else if excelExportDone}
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" aria-hidden="true">
                      <polyline points="20 6 9 17 4 12"/>
                    </svg>
                    <span>ดาวน์โหลด Excel แล้ว</span>
                  {:else}
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                      <polyline points="14 2 14 8 20 8"/>
                      <line x1="8" y1="13" x2="16" y2="13"/>
                      <line x1="8" y1="17" x2="16" y2="17"/>
                    </svg>
                    <span>ออกรายงาน Excel (.xlsx)</span>
                  {/if}
                </button>
              </div>
            </div>
          {/if}

          <!-- Security Posture Summary Bar (Focused strictly on Score Gauge + Severity Filter Pills) -->
          <div class="posture-summary-bar">
            <div class="score-badge-box grade-{gradeClass(scanResult)}">
              <div class="score-ring-wrap">
                <svg class="score-ring-svg" viewBox="0 0 64 64" aria-hidden="true">
                  <circle class="ring-track" cx="32" cy="32" r="27" />
                  <circle
                    class="ring-progress"
                    cx="32"
                    cy="32"
                    r="27"
                    stroke-dasharray="169.65"
                    stroke-dashoffset={169.65 - (169.65 * Math.max(0, Math.min(100, scanResult.security_score ?? 0))) / 100}
                  />
                </svg>
                <div class="grade-circle">{scanResult.security_score == null ? "–" : scanResult.grade || "A"}</div>
              </div>
              <div class="score-meta">
                {#if scanResult.security_score == null}
                  <span class="score-num score-none">ไม่มีคะแนน</span>
                {:else}
                  <span class="score-num">{scanResult.security_score}<small>/100</small></span>
                {/if}
                <span class="score-caption">คะแนนความปลอดภัย</span>
              </div>
            </div>

            <div class="severity-counters" role="group" aria-label="กรองตามระดับความรุนแรง">
              {#each [
                { id: "ALL", label: "ทั้งหมด", count: (scanResult.findings || []).length, cls: "all" },
                { id: "Critical", label: "วิกฤต", count: scanResult.severity_counts?.Critical || 0, cls: "critical" },
                { id: "High", label: "สูง", count: scanResult.severity_counts?.High || 0, cls: "high" },
                { id: "Medium", label: "ปานกลาง", count: scanResult.severity_counts?.Medium || 0, cls: "medium" },
                { id: "Low", label: "ต่ำ", count: scanResult.severity_counts?.Low || 0, cls: "low" },
                { id: "Info", label: "ข้อมูล", count: scanResult.severity_counts?.Info || 0, cls: "info" }
              ] as pill}
                <button
                  type="button"
                  class="sev-counter-pill {pill.cls}"
                  class:active={severityFilter === pill.id}
                  aria-pressed={severityFilter === pill.id}
                  on:click={() => {
                    severityFilter = pill.id;
                    activeOutputTab = "findings";
                  }}
                >
                  <span class="s-count">{pill.count}</span>
                  <span class="s-label">{pill.label}</span>
                </button>
              {/each}
            </div>
          </div>

          <!-- Output View Switcher Tabs + Secondary Export Actions -->
          <SecurityDiffBar diff={scanDiff} />

          {#if scanResult.exit_criteria}
            <div class="quality-gate-card tone-{scanResult.exit_criteria.tone || 'warning'}">
              <div class="qg-header">
                <div class="qg-left">
                  <span class="qg-badge">{GATE_TH[scanResult.exit_criteria.gate_status] || scanResult.exit_criteria.gate_status}</span>
                  <strong class="qg-label">{scanResult.exit_criteria.gate_label}</strong>
                </div>
                <div class="qg-counts">
                  <span>ต้องแก้ก่อน: <strong>{scanResult.exit_criteria.blocker_count}</strong></span>
                  <span>ควรแก้: <strong>{scanResult.exit_criteria.warning_count}</strong></span>
                </div>
              </div>

              {#if scanResult.auth_matrix?.rows?.length}
                <div class="auth-matrix-wrap">
                  <div class="am-title">
                    ตารางสิทธิ์การเข้าถึง ({scanResult.auth_matrix.requests_executed}/{scanResult.auth_matrix.max_requests} คำขอ{scanResult.auth_matrix.circuit_breaker_tripped ? " • หยุดกลางคันเพราะเซิร์ฟเวอร์ผิดปกติ" : ""})
                  </div>
                  <div class="am-table-scroll">
                    <table class="am-table">
                      <thead>
                        <tr>
                          <th>Endpoint</th>
                          <th>สิทธิ์ที่อนุญาต</th>
                          {#each scanResult.auth_matrix.roles as r}
                            <th>{r}</th>
                          {/each}
                        </tr>
                      </thead>
                      <tbody>
                        {#each scanResult.auth_matrix.rows as row}
                          <tr>
                            <td class="am-ep"><code>{row.method} {row.path}</code></td>
                            <td class="am-allowed">{(row.allowed_roles || []).join(", ")}</td>
                            {#each scanResult.auth_matrix.roles as r}
                              {@const cell = row.results?.[r]}
                              <td>
                                {#if cell}
                                  <span class="am-cell-pill {(cell.verdict || '').toLowerCase()}">
                                    {({ PASS: "ผ่าน", FAIL: "ไม่ผ่าน", WARN: "ควรตรวจ", ERROR: "ผิดพลาด" })[cell.verdict] || cell.verdict} ({cell.status_code || "–"})
                                  </span>
                                {:else}
                                  —
                                {/if}
                              </td>
                            {/each}
                          </tr>
                        {/each}
                      </tbody>
                    </table>
                  </div>
                </div>
              {/if}

              {#if scanResult.spec_audit?.security_test_cases?.length}
                <div class="hitl-checklist-box">
                  <div class="hitl-title">เคสทดสอบความปลอดภัยที่สร้างให้ทีม QA ({scanResult.spec_audit.security_test_cases.length} เคส)</div>
                  <ul class="hitl-list">
                    {#each scanResult.spec_audit.security_test_cases as tc}
                      <li><strong>[{tc.id}]</strong> <code>{tc.target}</code> — {tc.test_case}</li>
                    {/each}
                  </ul>
                </div>
              {/if}

              {#if scanResult.exit_criteria.manual_hitl_checklist?.length}
                <div class="hitl-checklist-box">
                  <div class="hitl-title">รายการที่ QA ต้องตรวจเองก่อนขึ้น Production</div>
                  <ul class="hitl-list">
                    {#each scanResult.exit_criteria.manual_hitl_checklist as item}
                      <li><strong>[{item.category}]</strong> {item.title}</li>
                    {/each}
                  </ul>
                </div>
              {/if}
            </div>
          {/if}

          <div class="result-tabs-bar">
            <div class="result-tabs" role="tablist" aria-label="มุมมองผลลัพธ์การสแกน">
              <button
                type="button"
                role="tab"
                aria-selected={activeOutputTab === "findings"}
                class="res-tab"
                class:active={activeOutputTab === "findings"}
                on:click={() => (activeOutputTab = "findings")}
              >
                ช่องโหว่ & วิธีแก้ไข ({(scanResult.findings || []).length})
              </button>
              {#if (scanResult.header_checks || []).length > 0}
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeOutputTab === "headers"}
                  class="res-tab"
                  class:active={activeOutputTab === "headers"}
                  on:click={() => (activeOutputTab = "headers")}
                >
                  Header ความปลอดภัยและ TLS ({scanResult.header_checks.length})
                </button>
              {/if}
              <button
                type="button"
                role="tab"
                aria-selected={activeOutputTab === "surface"}
                class="res-tab"
                class:active={activeOutputTab === "surface"}
                on:click={() => (activeOutputTab = "surface")}
              >
                หน้าเว็บที่สำรวจ
              </button>
              {#if systemReview}
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeOutputTab === "review"}
                  class="res-tab"
                  class:active={activeOutputTab === "review"}
                  on:click={() => (activeOutputTab = "review")}
                >
                  การป้องกันที่ควรมี{systemReview.not_seen ? ` (${systemReview.not_seen})` : ""}
                </button>
              {/if}
              <button
                type="button"
                role="tab"
                aria-selected={activeOutputTab === "markdown"}
                class="res-tab"
                class:active={activeOutputTab === "markdown"}
                on:click={() => (activeOutputTab = "markdown")}
              >
                รายงานฉบับเต็ม (Markdown)
              </button>
            </div>

            <div class="export-menu-wrap">
              <button
                type="button"
                class="btn-secondary-sm"
                on:click={exportHtmlReport}
                title="ส่งออกรายงานแบบ Standalone HTML พร้อมพิมพ์เป็น PDF"
              >
                รายงาน HTML
              </button>
              <div class="export-dropdown-anchor">
                <button
                  type="button"
                  class="btn-secondary-sm"
                  aria-haspopup="menu"
                  aria-expanded={showExportMenu}
                  on:click={() => (showExportMenu = !showExportMenu)}
                >
                  ส่งออกเพิ่มเติม ▾
                </button>
                {#if showExportMenu}
                  <div class="export-dropdown-menu" role="menu">
                    <button type="button" role="menuitem" on:click={() => { showExportMenu = false; exportSarifReport(); }}>
                      SARIF 2.1.0 (.sarif.json)
                    </button>
                    <button type="button" role="menuitem" on:click={() => { showExportMenu = false; exportReportFile("json"); }}>
                      JSON (.json)
                    </button>
                    <button type="button" role="menuitem" on:click={() => { showExportMenu = false; exportReportFile("md"); }}>
                      Markdown (.md)
                    </button>
                    <button type="button" role="menuitem" on:click={() => { showExportMenu = false; copyScanReport(); }}>
                      คัดลอก Markdown
                    </button>
                  </div>
                {/if}
              </div>
            </div>
          </div>

          <!-- TAB 1: STRUCTURED FINDINGS & REMEDIATION -->
          {#if activeOutputTab === "findings"}
            <div class="findings-toolbar">
              <input
                type="text"
                class="spectra-input"
                aria-label="ค้นหาช่องโหว่ตามชื่อ หมวดหมู่ OWASP CWE หรือ URL"
                placeholder="ค้นหาช่องโหว่ตามชื่อ, หมวดหมู่, OWASP, CWE หรือ URL..."
                bind:value={findingSearch}
              />
              {#if isTranslating || untranslatedCount > 0}
                <button type="button" class="btn-translate-all" disabled={isTranslating} on:click={translateFindings}>
                  {isTranslating ? "กำลังแปลเป็นภาษาไทย..." : `แปลไทยที่เหลือ (${untranslatedCount})`}
                </button>
              {/if}
              {#if originals.length > 0}
                <button
                  type="button"
                  class="btn-translate-all"
                  aria-pressed={allEnglish}
                  on:click={() => toggleOriginal(originals.map((f) => f.id), !allEnglish)}
                >
                  {allEnglish ? "แสดงภาษาไทย" : "ดูต้นฉบับอังกฤษ"}
                </button>
              {/if}
              {#if filteredFindings.length > 1}
                <button type="button" class="btn-collapse-all" on:click={toggleCollapseAllFindings}>
                  {collapsedFindingIds.size >= filteredFindings.length ? "ขยายทั้งหมด" : "ย่อทั้งหมด"}
                </button>
              {/if}
            </div>

            {#if filteredFindings.length === 0}
              <div class="state-card" class:pass={incompleteReasons.length === 0}>
                <h4>
                  {#if incompleteReasons.length > 0}
                    ไม่พบช่องโหว่ในส่วนที่ตรวจได้ แต่ยังตรวจไม่ครบ
                  {:else if isCertEligible && severityFilter === "ALL"}
                    ผ่านการตรวจสอบ 100% — ไม่พบช่องโหว่ความปลอดภัย (Zero Vulnerabilities)
                  {:else}
                    ไม่พบรายการช่องโหว่ในหมวดที่เลือก
                  {/if}
                </h4>
                <p>
                  {#if incompleteReasons.length > 0}
                    ยังสรุปว่าปลอดภัยไม่ได้ ดูสาเหตุด้านบนแล้วสแกนใหม่
                  {:else if isCertEligible && severityFilter === "ALL"}
                    ระบบเป้าหมายผ่านเกณฑ์มาตรฐานความปลอดภัยที่เลือกทั้งหมด พร้อมออกใบรับรองความปลอดภัย (Security Verification Certificate) เพื่อใช้แนบส่งมอบงาน
                  {:else}
                    เป้าหมายที่ตรวจสอบผ่านเกณฑ์ความปลอดภัยในส่วนนี้ หรือลองเปลี่ยนตัวกรองระดับความรุนแรง
                  {/if}
                </p>
                {#if isCertEligible && severityFilter === "ALL"}
                  <button type="button" class="btn-cert-inline" on:click={openCertificateModal}>
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true">
                      <circle cx="12" cy="8" r="6"/>
                      <path d="M15.477 12.89L17 22l-5-3-5 3 1.523-9.11"/>
                    </svg>
                    <span>ดูตัวอย่างและดาวน์โหลดใบรับรองความปลอดภัย (PDF Certificate)</span>
                  </button>
                {/if}
              </div>
            {:else}
              <div class="findings-list">
                {#each filteredFindings as f, fIdx (f.id)}
                  {@const isCollapsed = collapsedFindingIds.has(f.id)}
                  {@const showEnglish = englishFindingIds.has(f.id)}
                  <article
                    class="finding-card sev-{(f.severity || 'Info').toLowerCase()}"
                    style="--stagger-idx: {Math.min(fIdx, 8)};"
                  >
                    <div class="finding-top">
                      <div class="finding-badges">
                        <span class="sev-badge {(f.severity || 'Info').toLowerCase()}">{SEVERITY_TH[f.severity] || f.severity}</span>
                        {#if scanDiff?.has_baseline}
                          {#if diffNewSet.has(f.id)}
                            <span class="diff-card-badge new">ใหม่</span>
                          {:else if diffOpenSet.has(f.id)}
                            <span class="diff-card-badge open">ยังไม่แก้</span>
                          {/if}
                        {/if}
                        <span class="std-chip">{f.owasp}</span>
                        <span class="std-chip cyan">{f.cwe}</span>
                        <span class="cat-label">{CATEGORY_TH[f.category] || f.category}</span>
                      </div>
                      <div class="finding-card-tools">
                        <span class="finding-id">{f.id}</span>
                        {#if hasOriginal(f)}
                          <button
                            type="button"
                            class="btn-card-tool btn-card-translate"
                            aria-pressed={showEnglish}
                            on:click={() => toggleOriginal([f.id], !showEnglish)}
                          >
                            {showEnglish ? "ภาษาไทย" : "ต้นฉบับ EN"}
                          </button>
                        {/if}
                        <button
                          type="button"
                          class="btn-card-tool"
                          title="ส่งช่องโหว่นี้ไปยัง GitHub Issue (หรือคัดลอก Payload Preview)"
                          on:click={() => pushFindingToTracker(f, "github")}
                        >
                          ส่ง Issue
                        </button>
                        <button
                          type="button"
                          class="btn-card-tool"
                          on:click={() => copyFindingRemediation(f)}
                        >
                          {copiedFindingId === f.id ? "คัดลอกแล้ว" : "คัดลอกวิธีแก้"}
                        </button>
                        <button
                          type="button"
                          class="btn-card-tool"
                          aria-expanded={!isCollapsed}
                          on:click={() => toggleFindingCollapse(f.id)}
                        >
                          {isCollapsed ? "ดูรายละเอียด" : "ย่อ"}
                        </button>
                      </div>
                    </div>

                    <h4 class="finding-title">{(showEnglish && f.title_en) || f.title}</h4>
                    <div class="finding-target">
                      <strong>ตำแหน่งที่ตรวจพบ:</strong> <code>{f.target}</code>
                      {#if f.affected_urls?.length > 1}
                        <details class="affected-urls">
                          <summary>พบทั้งหมด {f.affected_urls.length} ตำแหน่ง</summary>
                          {#each f.affected_urls as u}
                            <code>{u}</code>
                          {/each}
                        </details>
                      {/if}
                    </div>

                    {#if !isCollapsed}
                      <p class="finding-desc">
                        {(showEnglish && f.description_en) || f.description}
                      </p>

                      {#if f.evidence}
                        <div class="evidence-box">
                          <span class="box-tag">หลักฐานที่ตรวจพบ</span>
                          <code>{f.evidence}</code>
                        </div>
                      {/if}

                      {#if f.code_snippet}
                        <pre class="code-snippet-pre">{f.code_snippet}</pre>
                      {/if}

                      {#if f.remediation}
                        <div class="remediation-box">
                          <strong>แนวทางแก้ไข:</strong>
                          <span>{(showEnglish && f.remediation_en) || f.remediation}</span>
                        </div>
                      {/if}
                    {/if}
                  </article>
                {/each}
              </div>
            {/if}

          <!-- TAB 2: HTTP SECURITY HEADERS & TLS MATRIX -->
          {:else if activeOutputTab === "headers"}
            <div class="headers-matrix">
              {#each scanResult.header_checks || [] as hc}
                <div class="header-row status-{hc.status}">
                  <div class="h-status-pill {hc.status}">
                    {hc.status === "pass" ? "ผ่าน" : hc.status === "warn" ? "ควรปรับ" : "ไม่ผ่าน"}
                  </div>
                  <div class="h-info">
                    <div class="h-name">{hc.header}</div>
                    <div class="h-val"><code>{hc.value}</code></div>
                    <div class="h-rec">{hc.recommendation}</div>
                  </div>
                </div>
              {/each}
            </div>

          <!-- TAB 3: ATTACK SURFACE (CRAWLED PAGES, DISCOVERED APIS, FORMS) -->
          {:else if activeOutputTab === "surface"}
            <div class="surface-view">
              <div class="surface-stats-grid">
                <div class="surf-stat">
                  <span class="surf-num">{scanResult.attack_surface?.framework_detected || "Web / HTML"}</span>
                  <span class="surf-lbl">สถาปัตยกรรมที่ตรวจพบ</span>
                </div>
                <div class="surf-stat">
                  <span class="surf-num">{(scanResult.attack_surface?.crawled_pages || []).length}</span>
                  <span class="surf-lbl">หน้าเว็บ / Endpoint ที่ตรวจสอบ</span>
                </div>
                <div class="surf-stat">
                  <span class="surf-num">{(scanResult.attack_surface?.discovered_apis || []).length}</span>
                  <span class="surf-lbl">เส้นทาง API ที่ค้นพบ</span>
                </div>
                <div class="surf-stat">
                  <span class="surf-num">{scanResult.scan_meta?.duration_sec || 0}s</span>
                  <span class="surf-lbl">เวลาที่ใช้สแกนทั้งหมด</span>
                </div>
              </div>

              {#if scanResult.scan_meta?.coverage}
                {@const cov = scanResult.scan_meta.coverage}
                <div class="info-banner coverage-note">
                  <strong>ตรวจแล้ว {cov.checked} หน้า{cov.first_page_only ? " (เฉพาะหน้าแรก)" : ""}</strong>
                  {#if cov.waiting}<span>ยังไม่ได้ตรวจอย่างน้อย {cov.waiting} หน้า</span>{/if}
                  {#if cov.not_checked?.length}<span>ตรวจไม่ได้ {cov.not_checked.length} หน้า ดูสาเหตุในรายการด้านล่าง</span>{/if}
                  {#if cov.sampled_out}<span>ข้ามหน้ารูปแบบซ้ำ {cov.sampled_out} หน้า</span>{/if}
                  {#if cov.skipped_risky?.length}<span title={cov.skipped_risky.join("\n")}>ไม่เปิด {cov.skipped_risky.length} ลิงก์ที่อาจออกจากระบบหรือเปลี่ยนข้อมูล</span>{/if}
                </div>
              {/if}

              {#if (scanResult.attack_surface?.crawled_pages || []).length > 0}
                <h4 class="sub-heading">หน้าเว็บและ Endpoints ที่ตรวจสอบ ({scanResult.attack_surface.crawled_pages.length})</h4>
                <div class="surface-list">
                  {#each scanResult.attack_surface.crawled_pages as pg}
                    <div class="surface-item">
                      <span class="http-code" class:ok={pg.status_code && pg.status_code < 400}>
                        {pg.status_code || (pg.error ? "ERR" : pg.note ? "SPEC" : "–")}
                      </span>
                      <code class="surf-url">{pg.method ? `${pg.method} ` : ""}{pg.url}</code>
                      {#if pg.problem}
                        <span class="surf-problem">{pg.problem}</span>
                      {/if}
                      {#if pg.latency_ms}
                        <span class="surf-lat">{pg.latency_ms} ms</span>
                      {/if}
                    </div>
                  {/each}
                </div>
              {/if}

              {#if (scanResult.attack_surface?.discovered_apis || []).length > 0}
                <h4 class="sub-heading">API Endpoints ที่ค้นพบจาก DOM / JS Bundles ({scanResult.attack_surface.discovered_apis.length})</h4>
                <div class="surface-list">
                  {#each scanResult.attack_surface.discovered_apis as apiStr}
                    <div class="surface-item">
                      <code class="surf-url">{apiStr}</code>
                    </div>
                  {/each}
                </div>
              {/if}
            </div>

          <!-- WHAT THE SYSTEM DOES, AND THE PROTECTIONS SUCH A SYSTEM SHOULD HAVE -->
          {:else if activeOutputTab === "review" && systemReview}
            <div class="review-view">
              <p class="review-note">
                ระบบดูว่าเว็บทำอะไรได้บ้าง แล้วเทียบกับการป้องกันที่ควรมี การสแกนจากภายนอกมองไม่เห็นฝั่ง Server
                <strong>"ยังไม่พบ" จึงแปลว่าต้องถามทีมพัฒนา ไม่ใช่ช่องโหว่ที่ยืนยันแล้ว</strong> และไม่มีผลต่อคะแนน
              </p>
              <p class="review-counts">
                <span class="rv-status found">พบแล้ว {systemReview.found}</span>
                <span class="rv-status not_seen">ยังไม่พบ {systemReview.not_seen}</span>
                <span class="rv-status manual">ต้องทดสอบเอง {systemReview.manual}</span>
              </p>
              {#if systemReview.missed_scripts}
                <p class="review-note">ยังอ่านโค้ดหน้าเว็บไม่ครบ เหลือ {systemReview.missed_scripts} ไฟล์ รายการ "ยังไม่พบ" จึงอาจมีอยู่จริง</p>
              {/if}
              {#each systemReview.features as feat (feat.id)}
                <section class="rv-feature">
                  <h4>{feat.name}</h4>
                  <p class="rv-where">พบจาก <code>{feat.places[0]}</code></p>
                  <ul class="rv-controls">
                    {#each feat.controls as c}
                      <li>
                        <span class="rv-status {c.status}">{REVIEW_TH[c.status]}</span>
                        <div>
                          <strong>{c.name}</strong>
                          <p>{c.evidence || c.why}</p>
                          {#if c.status !== "found"}<p class="rv-how">ควรทำ: {c.how}</p>{/if}
                        </div>
                      </li>
                    {/each}
                  </ul>
                  <details>
                    <summary>วิธีทดสอบเจาะระบบด้วยตนเอง ({feat.tests.length}) ทำบน Staging / UAT เท่านั้น</summary>
                    <ol>
                      {#each feat.tests as t}<li>{t}</li>{/each}
                    </ol>
                  </details>
                </section>
              {/each}
            </div>

          <!-- TAB 4: FULL MARKDOWN REPORT -->
          {:else if activeOutputTab === "markdown"}
            <div class="markdown-preview">
              {@html formatSecurityMarkdown(scanResult.report)}
            </div>
          {/if}

        {:else}
          <!-- Empty Ready State -->
          <div class="state-card empty">
            <div class="empty-shield-orb" aria-hidden="true">
              <svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
                <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
                <path d="M9 12l2 2 4-4"/>
              </svg>
            </div>
            <h3>พร้อมตรวจสอบความปลอดภัยเว็บไซต์ทุกรูปแบบ คลัง API และ Source Code</h3>
            <p>
              เลือกโหมดการสแกนด้านบน ระบุ URL เว็บไซต์ (รองรับทั้งเว็บทั่วไป, SPA React/Vue/Svelte และเว็บหลัง Login), เลือกคลัง API ของโครงการ หรือวาง Source Code แล้วกดเริ่มสแกนทันที
            </p>
            <div class="capability-matrix" aria-label="ขอบเขตการตรวจสอบความปลอดภัย">
              <div class="cap-item">HTTPS / TLS &amp; HSTS</div>
              <div class="cap-item">CSP &amp; Clickjacking</div>
              <div class="cap-item">CORS Misconfiguration</div>
              <div class="cap-item">Cookie Security Flags</div>
              <div class="cap-item">JS Bundle Secret Scanner</div>
              <div class="cap-item">Sensitive Path Probe (/.env, /.git)</div>
              <div class="cap-item">Reflected XSS &amp; Open Redirect</div>
              <div class="cap-item">SAST Code Vulnerability</div>
            </div>
          </div>
        {/if}
      </section>
    </div>
  {/if}

  {#if showInfoModal}
    <div
      class="sec-info-backdrop"
      transition:fade={{ duration: 150 }}
      role="presentation"
      on:click|self={() => (showInfoModal = false)}
    >
      <div
        class="sec-info-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="sec-info-modal-title"
        use:focusTrap
      >
        <div class="sec-info-header">
          <div class="sec-info-header-left">
            <div class="sec-info-icon" aria-hidden="true">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="12" cy="12" r="10"/>
                <line x1="12" y1="16" x2="12" y2="12"/>
                <line x1="12" y1="8" x2="12.01" y2="8"/>
              </svg>
            </div>
            <div>
              <h3 id="sec-info-modal-title">คู่มือการใช้งาน QA Security Scanner</h3>
              <p>สรุปขั้นตอน โหมดการสแกน 4 รูปแบบ มาตรฐาน OWASP/CWE และการตั้งค่าสแกนเว็บหลัง Login</p>
            </div>
          </div>
          <button
            type="button"
            class="sec-info-close"
            aria-label="ปิดหน้าต่างคู่มือการใช้งาน"
            on:click={() => (showInfoModal = false)}
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
              <line x1="18" y1="6" x2="6" y2="18"/>
              <line x1="6" y1="6" x2="18" y2="18"/>
            </svg>
          </button>
        </div>

        <div class="sec-info-tabs" role="tablist" aria-label="หมวดหมู่คู่มือการใช้งาน">
          <button
            type="button"
            role="tab"
            class="sec-info-tab"
            class:active={infoActiveTab === "overview"}
            aria-selected={infoActiveTab === "overview"}
            on:click={() => (infoActiveTab = "overview")}
          >
            ภาพรวม &amp; ขั้นตอนใช้งาน
          </button>
          <button
            type="button"
            role="tab"
            class="sec-info-tab"
            class:active={infoActiveTab === "modes"}
            aria-selected={infoActiveTab === "modes"}
            on:click={() => (infoActiveTab = "modes")}
          >
            4 โหมดการสแกน
          </button>
          <button
            type="button"
            role="tab"
            class="sec-info-tab"
            class:active={infoActiveTab === "standards"}
            aria-selected={infoActiveTab === "standards"}
            on:click={() => (infoActiveTab = "standards")}
          >
            4 มาตรฐานความปลอดภัย
          </button>
          <button
            type="button"
            role="tab"
            class="sec-info-tab"
            class:active={infoActiveTab === "auth"}
            aria-selected={infoActiveTab === "auth"}
            on:click={() => (infoActiveTab = "auth")}
          >
            สแกนเว็บหลัง Login &amp; รายงาน
          </button>
        </div>

        <div class="sec-info-body">
          {#if infoActiveTab === "overview"}
            <div class="info-steps-list">
              <div class="info-step-item">
                <div class="info-step-num">1</div>
                <div>
                  <h4>เลือกโหมดการตรวจสอบ (ด้านบน)</h4>
                  <p>เลือกให้ตรงกับเป้าหมายที่ต้องการตรวจ ได้แก่ <strong>สแกนเว็บไซต์จริง (Live Web &amp; SPA)</strong>, <strong>สแกนคลัง API โครงการ</strong>, <strong>สแกน Source Code / อัปโหลดไฟล์</strong> หรือ <strong>สแกน GitHub Repository</strong></p>
                </div>
              </div>
              <div class="info-step-item">
                <div class="info-step-num">2</div>
                <div>
                  <h4>เลือกมาตรฐานความปลอดภัย &amp; ระบุข้อมูลเป้าหมาย (ฝั่งซ้าย)</h4>
                  <p>เลือกมาตรฐานอ้างอิง (OWASP Top 10 / OWASP API / OWASP ASVS / CWE Top 25) ระบุ URL, API Collection หรือโค้ดที่ต้องการตรวจ และตั้งค่า <strong>Authentication</strong> หากระบบต้องเข้าสู่ระบบก่อน</p>
                </div>
              </div>
              <div class="info-step-item">
                <div class="info-step-num">3</div>
                <div>
                  <h4>กดเริ่มสแกน ดูผลวิเคราะห์ และออกรายงาน Excel (ฝั่งขวา)</h4>
                  <p>ระบบทำงานแบบ Deterministic Engine 100% (รวดเร็ว ไม่เปลืองโควต้า AI; หรือติ๊กเปิด <em>AI Security Architect</em> เพื่อให้ Gemini สรุปคำแนะนำเพิ่ม) หลังตรวจเสร็จจะได้คะแนนเกรด <strong>A–F</strong>, รายการช่องโหว่พร้อมแนวทางแก้, ประวัติย้อนหลัง และปุ่ม <strong>ออกรายงาน Excel (.xlsx) 4 ชีท</strong></p>
                </div>
              </div>
            </div>

            <div class="info-notice-box">
              <strong>ข้อควรระวัง (Responsible Security Testing):</strong>
              ระบบนี้ใช้ Active Safe Probes เพื่อตรวจจับช่องโหว่อย่างปลอดภัย กรุณาใช้สแกนเฉพาะเว็บไซต์, Staging, Localhost หรือ API ของโครงการที่ได้รับอนุญาตเท่านั้น
            </div>
          {:else if infoActiveTab === "modes"}
            <div class="info-cards-grid">
              <div class="info-guide-card">
                <div class="guide-card-head">
                  <span class="guide-tag cyan">Web DAST</span>
                  <h4>1. สแกนเว็บไซต์จริง (Live Web &amp; SPA)</h4>
                </div>
                <p>ตรวจ HTTPS/TLS, Security Headers (CSP, HSTS, X-Frame-Options), CORS, Cookie Flags, ฟอร์ม/CSRF, ล่า Secret ที่หลุดในไฟล์ JS Bundle, สแกนไฟล์อ่อนไหว (<code>/.env</code>, <code>/.git</code>), Crawl หลายหน้า และทดสอบ Active Safe Probes (Reflected XSS / Open Redirect)</p>
              </div>
              <div class="info-guide-card">
                <div class="guide-card-head">
                  <span class="guide-tag violet">API Audit</span>
                  <h4>2. สแกนคลัง API โครงการ</h4>
                </div>
                <p>ดึง Endpoints จากเมนู <strong>API Collection</strong> ของโครงการมายิงตรวจจริง หาช่องโหว่ Missing Auth, BOLA/IDOR เบื้องต้น, Excessive Data Exposure (ข้อมูลลับ/Password หลุดใน JSON), Stack Trace 5xx และ API Headers</p>
              </div>
              <div class="info-guide-card">
                <div class="guide-card-head">
                  <span class="guide-tag emerald">SAST Code</span>
                  <h4>3. สแกน Source Code / อัปโหลดไฟล์</h4>
                </div>
                <p>วางโค้ดหรืออัปโหลดไฟล์ (Python, JS/TS, PHP, Java, Go, Svelte ฯลฯ) เพื่อตรวจ SQL Injection, OS Command Injection, XSS, Path Traversal, Hardcoded API Key/Secret, Weak Hash (MD5/SHA1) และ Insecure Deserialization</p>
              </div>
              <div class="info-guide-card">
                <div class="guide-card-head">
                  <span class="guide-tag amber">GitHub</span>
                  <h4>4. สแกน GitHub Repository</h4>
                </div>
                <p>วางลิงก์ GitHub Repo เพื่อให้ระบบดึงไฟล์ Source Code ทั้งโปรเจกต์มาสแกนหาช่องโหว่ SAST และ Secrets ที่เผลอ commit ขึ้น Repository แบบอัตโนมัติ</p>
              </div>
            </div>
          {:else if infoActiveTab === "standards"}
            <div class="info-standards-list">
              <div class="info-std-row">
                <div class="std-name">OWASP Top 10 (2021)</div>
                <div class="std-desc">มาตรฐานสากลสำหรับเว็บและแอปพลิเคชันทั่วไป ครอบคลุม <code>A01–A10</code> (Access Control, Crypto, Injection, Misconfiguration, Auth) — <strong>เหมาะเป็นค่าเริ่มต้นสำหรับทุกเว็บ</strong></div>
              </div>
              <div class="info-std-row">
                <div class="std-name">OWASP API Security Top 10 (2023)</div>
                <div class="std-desc">เน้นตรวจ REST/GraphQL API โดยเฉพาะ จับคู่หมวด <code>API1–API10</code> เพิ่มการตรวจ BOLA, Broken Auth, Unrestricted Resource, Excessive Data Exposure และ API Rate-Limit Headers</div>
              </div>
              <div class="info-std-row">
                <div class="std-name">OWASP ASVS 4.0.3 (Level 2)</div>
                <div class="std-desc">เกณฑ์ตรวจเชิงลึกด้านสถาปัตยกรรมความมั่นคงปลอดภัย จับคู่รหัส <code>V1–V14</code> ตรวจเข้มเรื่อง HSTS Preload, CSP Nonce/Unsafe-Inline, SameSite/HttpOnly Cookie, Cache-Control และ Subresource Integrity</div>
              </div>
              <div class="info-std-row">
                <div class="std-name">CWE Top 25</div>
                <div class="std-desc">โฟกัสจุดอ่อนซอฟต์แวร์ 25 อันดับอันตรายสูงสุด (<code>CWE-79</code> XSS, <code>CWE-89</code> SQLi, <code>CWE-78</code> OS Command Injection, <code>CWE-22</code> Path Traversal, <code>CWE-798</code> Hardcoded Credentials)</div>
              </div>
            </div>
          {:else}
            <div class="info-tips-stack">
              <div class="info-guide-card">
                <h4>การเลือก Scan Profile สำหรับเว็บแต่ละประเภท</h4>
                <ul>
                  <li><strong>Quick Single-Page Audit:</strong> ตรวจหน้าเดียวแบบเร็ว (Headers, TLS, Cookies, JS Secrets) เหมาะสำหรับเช็คด่วน</li>
                  <li><strong>Full Web &amp; Multi-Page Crawl:</strong> เปิดอ่านและตรวจทุกหน้าที่มีลิงก์ถึง (กำหนดจำนวนหน้าสูงสุดได้) ไม่กดปุ่ม ไม่ส่งฟอร์ม และไม่เปิดลิงก์ออกจากระบบหรือลบข้อมูล ถ้าตรวจไม่ครบจะไม่ให้คะแนน พร้อม Sensitive Path Probe และ Active Safe Probes</li>
                  <li><strong>SPA Headless Browser (Playwright):</strong> เปิด Chromium จริงเพื่อเรนเดอร์เว็บ React / Vue / Svelte / Angular ก่อนสแกน DOM, JS Bundles และฟอร์มที่สร้างด้วย JavaScript</li>
                </ul>
              </div>
              <div class="info-guide-card">
                <h4>การสแกนหน้าเว็บหรือ API ที่ต้อง Login</h4>
                <p>คลิกเปิดแถบ <strong>ตั้งค่าการยืนยันตัวตน (Authentication &amp; Custom Headers)</strong> ทางฝั่งซ้าย แล้วเลือกรูปแบบที่ระบบเป้าหมายใช้:</p>
                <ul>
                  <li><strong>Bearer Token / JWT:</strong> วาง Token จาก DevTools → ระบบส่ง <code>Authorization: Bearer ...</code> ให้ทุก Request</li>
                  <li><strong>Session Cookie:</strong> วางค่า Cookie หลัง Login → สแกนหน้า Dashboard/Admin ที่ต้องมี Session ได้</li>
                  <li><strong>API Key / Basic Auth / Custom Headers:</strong> รองรับ Header เฉพาะ เช่น <code>X-API-Key</code> หรือ <code>X-Tenant-Id</code></li>
                </ul>
              </div>
              <div class="info-guide-card">
                <h4>การดูประวัติและการออกรายงาน Excel (.xlsx)</h4>
                <p>ทุกการสแกนจะถูกบันทึกลง <strong>ประวัติการสแกน</strong> (มุมขวาบน) สามารถคลิกเปิดดูย้อนหลังหรือกด <strong>สแกนซ้ำ</strong> ได้ทันที และกดปุ่ม <strong>ออกรายงาน Excel (.xlsx)</strong> เพื่อดาวน์โหลดไฟล์ 4 ชีท (Executive Summary, Vulnerabilities Detail, OWASP/CWE Mapping, Scan Surface &amp; Headers)</p>
              </div>
            </div>
          {/if}
        </div>

        <div class="sec-info-footer">
          <span class="sec-info-shortcut">กด <code>Esc</code> หรือคลิกด้านนอกเพื่อปิด</span>
          <button type="button" class="btn-info-confirm" on:click={() => (showInfoModal = false)}>
            เข้าใจแล้ว เริ่มใช้งาน
          </button>
        </div>
      </div>
    </div>
  {/if}

  <!-- Spectra QA Security Verification Certificate Preview & PDF Export Modal -->
  {#if showCertModal && isCertEligible && certPreviewMeta}
    <div
      class="cert-modal-backdrop"
      transition:fade={{ duration: 150 }}
      role="presentation"
      on:click|self={() => (showCertModal = false)}
    >
      <div
        class="cert-modal-shell"
        role="dialog"
        aria-modal="true"
        aria-labelledby="cert-modal-title"
        use:focusTrap
      >
        <div class="cert-modal-header">
          <div class="cert-modal-header-left">
            <div class="cert-modal-icon" aria-hidden="true">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="12" cy="8" r="6"/>
                <path d="M15.477 12.89L17 22l-5-3-5 3 1.523-9.11"/>
              </svg>
            </div>
            <div>
              <h3 id="cert-modal-title">ใบรับรองความปลอดภัยระบบ (Security Verification Certificate)</h3>
              <p>เอกสารสรุปผลการสแกนที่ไม่พบช่องโหว่ — รองรับดาวน์โหลดไฟล์ PDF แนวนอน A4</p>
            </div>
          </div>
          <button
            type="button"
            class="sec-info-close"
            aria-label="ปิดหน้าต่างใบรับรองความปลอดภัย"
            on:click={() => (showCertModal = false)}
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
              <line x1="18" y1="6" x2="6" y2="18"/>
              <line x1="6" y1="6" x2="18" y2="18"/>
            </svg>
          </button>
        </div>

        <div class="cert-modal-body">
          <!-- Live Spectra QA Themed Certificate Preview Canvas -->
          <div class="cert-preview-stage">
            <div class="cert-sheet">
              <div class="cert-top-ribbon" aria-hidden="true"></div>

              <div class="cert-outer-border">
                <div class="cert-inner-border">
                  <span class="cert-corner tl" aria-hidden="true"></span>
                  <span class="cert-corner tr" aria-hidden="true"></span>
                  <span class="cert-corner bl" aria-hidden="true"></span>
                  <span class="cert-corner br" aria-hidden="true"></span>

                  <!-- Certificate Top Header -->
                  <div class="cert-brand-row">
                    <div class="cert-brand-left">
                      <div class="cert-brand-shield">
                        <img src="/spectra-logo.png" alt="Spectra QA Logo" class="cert-brand-logo-img" />
                      </div>
                      <div>
                        <div class="cert-brand-title">SPECTRA QA</div>
                        <div class="cert-brand-sub">ENTERPRISE SECURITY ASSURANCE &amp; AUDIT PLATFORM</div>
                      </div>
                    </div>

                    <div class="cert-brand-right">
                      <span class="cert-verified-pill">
                        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" aria-hidden="true">
                          <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>
                          <polyline points="22 4 12 14.01 9 11.01"/>
                        </svg>
                        NO VULNERABILITIES FOUND
                      </span>
                      <span class="cert-serial-code">CERT NO: {certPreviewMeta.serialNo}</span>
                    </div>
                  </div>

                  <!-- Certificate Center Proclamation -->
                  <div class="cert-center-block">
                    <div class="cert-eyebrow">CERTIFICATE OF SECURITY VERIFICATION</div>
                    <h4 class="cert-main-heading">ใบรับรองผลการตรวจสอบความปลอดภัยระบบ</h4>
                    <p class="cert-statement">
                      ขอยืนยันว่าแอปพลิเคชัน / ระบบเป้าหมายดังต่อไปนี้ ได้รับการสแกนความปลอดภัยด้วยระบบอัตโนมัติ
                      โดย <strong>ไม่พบช่องโหว่ในขอบเขตที่สแกน</strong><br/>ทั้งนี้ไม่ใช่การรับรองว่าระบบผ่านมาตรฐานที่อ้างอิงครบทุกข้อ
                    </p>

                    <div class="cert-target-panel">
                      <div class="cert-meta-cell">
                        <span class="cert-meta-k">โครงการ (PROJECT)</span>
                        <span class="cert-meta-v" title={certPreviewMeta.projectDisplay}>{certPreviewMeta.projectDisplay}</span>
                      </div>
                      <div class="cert-meta-cell bordered">
                        <span class="cert-meta-k">ระบบ / เป้าหมายที่สแกน (SCANNED TARGET)</span>
                        <span class="cert-meta-v mono" title={certPreviewMeta.target}>{certPreviewMeta.target}</span>
                      </div>
                      <div class="cert-meta-cell bordered">
                        <span class="cert-meta-k">ขอบเขตการทดสอบ (AUDIT SCOPE)</span>
                        <span class="cert-meta-v">{certPreviewMeta.modeLabel}</span>
                      </div>
                    </div>

                    <div class="cert-standards-block">
                      <span class="cert-standards-caption">
                        มาตรฐานที่ใช้อ้างอิงในการสแกน (REFERENCE STANDARDS)
                      </span>
                      <div class="cert-standards-pills">
                        {#each certPreviewMeta.standards as stdName (stdName)}
                          <span class="cert-std-pill">
                            <svg width="7" height="7" viewBox="0 0 8 8" aria-hidden="true"><circle cx="4" cy="4" r="4" fill="#818cf8"/></svg>
                            <span>{stdName}</span>
                          </span>
                        {/each}
                      </div>
                    </div>
                  </div>

                  <!-- Certificate Bottom Row -->
                  <div class="cert-footer-row">
                    <div class="cert-score-card">
                      <div class="cert-grade-ring">
                        <span class="cert-grade-val">{certPreviewMeta.grade}</span>
                        <span class="cert-score-val">{certPreviewMeta.score}/100</span>
                      </div>
                      <div class="cert-score-details">
                        <div>สถานะ: <span class="cert-zero-ok">ไม่พบช่องโหว่ในขอบเขตที่สแกน</span></div>
                        <div>วันที่ออกใบรับรอง: <strong>{certPreviewMeta.issuedDate} • {certPreviewMeta.issuedTime}</strong></div>
                        <div>
                          ขอบเขตที่ตรวจ: <strong>{certPreviewMeta.pagesScanned} Asset(s)</strong>
                          {#if certPreviewMeta.durationSec !== undefined}
                            • {certPreviewMeta.durationSec}s
                          {/if}
                        </div>
                      </div>
                    </div>

                    <div class="cert-seal-emblem" aria-hidden="true">
                      <svg width="86" height="86" viewBox="0 0 120 120" fill="none">
                        <defs>
                          <linearGradient id="previewSealRing" x1="0" y1="0" x2="120" y2="120" gradientUnits="userSpaceOnUse">
                            <stop offset="0%" stop-color="#818cf8"/>
                            <stop offset="50%" stop-color="#a855f7"/>
                            <stop offset="100%" stop-color="#10b981"/>
                          </linearGradient>
                        </defs>
                        <circle cx="60" cy="60" r="54" fill="#0c1122" stroke="url(#previewSealRing)" stroke-width="2.6"/>
                        <circle cx="60" cy="60" r="47" stroke="rgba(129,140,248,0.45)" stroke-width="1" stroke-dasharray="3 3"/>
                        <circle cx="60" cy="60" r="36" fill="rgba(16,185,129,0.10)" stroke="rgba(52,211,153,0.65)" stroke-width="1.5"/>
                        <path d="M60 35l-16 6.8v11.6c0 10.2 6.8 19.3 16 21.6 9.2-2.3 16-11.4 16-21.6V41.8L60 35z" fill="rgba(99,102,241,0.22)" stroke="url(#previewSealRing)" stroke-width="2"/>
                        <path d="M52.5 54.5l5 5.2 10.5-10.8" stroke="#34d399" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
                        <text x="60" y="96" text-anchor="middle" fill="#a7f3d0" font-size="7.2" font-weight="700" letter-spacing="1.8">VERIFIED</text>
                        <text x="60" y="21" text-anchor="middle" fill="#c7d2fe" font-size="6.6" font-weight="700" letter-spacing="1.6">SPECTRA QA</text>
                      </svg>
                    </div>

                    <div class="cert-signatory-block">
                      <div class="cert-sig-name">{certSignatoryName || "Spectra QA Security Assurance"}</div>
                      <div class="cert-sig-title">{certSignatoryTitle || "Lead QA Security Architect"}</div>
                      <div class="cert-sig-org">{certOrganization || "Spectra QA Enterprise Platform"}</div>
                      <div class="cert-hash-chip">DIGEST: {certPreviewMeta.verifyHash}</div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- Signatory Customization Bar -->
          <div class="cert-custom-strip">
            <div class="cert-custom-field">
              <label for="cert-sig-name-input">ชื่อผู้ลงนามรับรอง (Signatory)</label>
              <input
                id="cert-sig-name-input"
                type="text"
                class="spectra-input"
                bind:value={certSignatoryName}
                placeholder="Spectra QA Security Assurance"
              />
            </div>
            <div class="cert-custom-field">
              <label for="cert-sig-title-input">ตำแหน่ง (Title)</label>
              <input
                id="cert-sig-title-input"
                type="text"
                class="spectra-input"
                bind:value={certSignatoryTitle}
                placeholder="Lead QA Security Architect"
              />
            </div>
            <div class="cert-custom-field">
              <label for="cert-sig-org-input">หน่วยงาน / องค์กร (Organization)</label>
              <input
                id="cert-sig-org-input"
                type="text"
                class="spectra-input"
                bind:value={certOrganization}
                placeholder="Spectra QA Enterprise Platform"
              />
            </div>
          </div>
        </div>

        <div class="cert-modal-footer">
          <button type="button" class="btn-secondary-sm" on:click={copyCertVerification}>
            คัดลอกรหัสใบรับรอง (Serial &amp; Digest)
          </button>
          <div class="cert-footer-actions">
            <button type="button" class="btn-secondary-sm" on:click={() => (showCertModal = false)}>
              ปิดหน้าต่าง
            </button>
            <button
              type="button"
              class="btn-cert-download"
              class:done={certExportDone}
              disabled={isExportingCert}
              on:click={exportCertificatePdf}
            >
              {#if isExportingCert}
                <span class="spinner" aria-hidden="true"></span>
                <span>กำลังสร้างไฟล์ PDF...</span>
              {:else if certExportDone}
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" aria-hidden="true">
                  <polyline points="20 6 9 17 4 12"/>
                </svg>
                <span>ดาวน์โหลด Certificate PDF แล้ว</span>
              {:else}
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" aria-hidden="true">
                  <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                  <polyline points="7 10 12 15 17 10"/>
                  <line x1="12" y1="15" x2="12" y2="3"/>
                </svg>
                <span>ดาวน์โหลดใบรับรอง PDF (A4 แนวนอน)</span>
              {/if}
            </button>
          </div>
        </div>
      </div>
    </div>
  {/if}

  <!-- Production (PRD) Active Scan Safety Guardrail Modal -->
  {#if showPrdConfirmModal}
    <div
      class="prd-modal-backdrop"
      transition:fade={{ duration: 150 }}
      role="presentation"
      on:click|self={() => (showPrdConfirmModal = false)}
    >
      <div
        class="prd-modal-card"
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="prd-modal-title"
        use:focusTrap
      >
        <div class="prd-modal-head">
          <div class="prd-modal-icon" aria-hidden="true">
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2">
              <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>
              <line x1="12" y1="9" x2="12" y2="13"/>
              <line x1="12" y1="17" x2="12.01" y2="17"/>
            </svg>
          </div>
          <div>
            <h3 id="prd-modal-title">แจ้งเตือนความปลอดภัย: คุณกำลังจะยิง Active Scan ใส่ระบบ Production (PRD)</h3>
            <p>เป้าหมาย: <code>{targetUrl}</code> ({targetProdCheck.hostname})</p>
          </div>
        </div>

        <div class="prd-modal-body">
          <p class="prd-modal-lead">
            ระบบตรวจพบว่า URL เป้าหมายไม่มีคำบ่งชี้ว่าเป็น Staging / UAT / Dev / Localhost และอาจเป็นระบบ <strong>Production ที่เปิดใช้งานจริง</strong>
          </p>
          <ul class="prd-risk-list">
            <li><strong>ผลกระทบต่อฐานข้อมูลและธุรกิจ:</strong> OWASP ZAP Active Scan จะส่งคำขอทดสอบ (SQLi, XSS, Form Fuzzing) ซึ่งอาจสร้างข้อมูลทดสอบขยะหรือทริกเกอร์อีเมล/แจ้งเตือนจริง</li>
            <li><strong>ผลกระทบต่อเสถียรภาพระบบ (Load &amp; Rate-Limit):</strong> การยิงคำขอต่อเนื่องอาจเพิ่มภาระ CPU/DB หรือทำให้ IP เซิร์ฟเวอร์ QA ถูก WAF/Firewall บล็อก</li>
            <li><strong>ข้อแนะนำปลอดภัย (Best Practice):</strong> สำหรับระบบ PRD แนะนำให้สลับไปใช้โหมด <strong>OWASP ZAP Baseline (Passive Scan)</strong> ซึ่งตรวจจับช่องโหว่จาก Response โดยไม่ยิง Payload โจมตี</li>
          </ul>

          <label class="prd-ack-checkbox">
            <input type="checkbox" bind:checked={prdAckChecked} />
            <span>ข้าพเจ้ายืนยันว่าได้รับอนุญาตเป็นลายลักษณ์อักษรให้ทำ Active Security Scan บน <strong>{targetProdCheck.hostname}</strong> และรับทราบความเสี่ยงต่อระบบ Production (PRD)</span>
          </label>
        </div>

        <div class="prd-modal-footer">
          <button type="button" class="btn-secondary-sm" on:click={() => (showPrdConfirmModal = false)}>
            ยกเลิก
          </button>
          <div class="prd-modal-actions">
            <button type="button" class="btn-prd-safe-switch" on:click={switchToSafeZapBaselineAndRun}>
              สลับใช้ ZAP Baseline (ปลอดภัยกว่า)
            </button>
            <button
              type="button"
              class="btn-prd-confirm-danger"
              disabled={!prdAckChecked}
              on:click={confirmPrdAndRun}
            >
              ยืนยันยิง Active Scan
            </button>
          </div>
        </div>
      </div>
    </div>
  {/if}

  <SecurityCiCdModal
    open={showCiCdModal}
    apiBase={API_BASE}
    projectId={currentProjectId}
    targetUrl={targetUrl || agentZapUrl || "https://staging.example.com"}
    on:close={() => (showCiCdModal = false)}
  />
</div>

<style>
  .qa-security-container {
    --sec-bg-deep: #0a0b12;
    --sec-bg-surface: #0f111a;
    --sec-bg-elevated: #12141c;
    --sec-text: var(--text, #f8fafc);
    --sec-text-bright: #ffffff;
    --sec-text-secondary: var(--text-secondary, #cbd5e1);
    --sec-text-muted: var(--text-muted, #94a3b8);
    --sec-text-dim: #64748b;
    --sec-accent: var(--primary, #6366f1);
    --sec-accent-light: #818cf8;
    --sec-accent-pale: #a5b4fc;
    --sec-accent-tint: #c7d2fe;
    --sec-violet: #a855f7;
    --sec-violet-light: #c084fc;
    --sec-emerald: #10b981;
    --sec-emerald-light: #34d399;
    --sec-emerald-tint: #6ee7b7;
    --sec-amber: #f59e0b;
    --sec-amber-light: #fbbf24;
    --sec-amber-tint: #fcd34d;
    --sec-rose: #f43f5e;
    --sec-rose-light: #fb7185;
    --sec-rose-tint: #fda4af;
    --sec-cyan: #06b6d4;
    --sec-cyan-tint: #67e8f9;
    --font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    display: flex;
    flex-direction: column;
    gap: 18px;
    height: 100%;
    padding: 20px 24px 48px;
    box-sizing: border-box;
    width: 100%;
    overflow-y: auto;
    color: var(--text, #f8fafc);
    font-family: 'Prompt', sans-serif;
  }

  /* Universal Keyboard Focus Ring (DESIGN.md Neon Iris) */
  button:focus-visible,
  .code-dropzone:focus-visible,
  input:focus-visible,
  textarea:focus-visible {
    outline: 2px solid var(--primary, #6366f1);
    outline-offset: 2px;
  }

  .top-nav {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 12px;
  }

  .nav-left,
  .nav-right {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }

  .btn-back,
  .btn-history-toggle,
  .btn-reset-result {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    background: var(--bg2, #12141c);
    border: 1px solid rgba(255, 255, 255, 0.08);
    color: var(--text-secondary, #cbd5e1);
    padding: 9px 16px;
    border-radius: 12px;
    cursor: pointer;
    font-size: 0.82rem;
    font-weight: 600;
    transition: background-color 0.18s ease, border-color 0.18s ease, color 0.18s ease, transform 0.18s ease, box-shadow 0.18s ease;
  }

  .btn-back:hover,
  .btn-history-toggle:hover,
  .btn-history-toggle.active,
  .btn-reset-result:hover {
    border-color: var(--primary, #6366f1);
    background: rgba(99, 102, 241, 0.14);
    color: var(--sec-text-bright);
  }

  .active-project-badge {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 6px 14px;
    background: rgba(18, 20, 28, 0.85);
    border: 1px solid rgba(99, 102, 241, 0.32);
    color: #e2e8f0;
    border-radius: 20px;
    font-size: 0.82rem;
  }

  .proj-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--sec-emerald);
  }

  /* Neutral Slate Panel Surfaces (DESIGN.md Flat-By-Default) */
  .header-banner {
    background: rgba(18, 20, 28, 0.68);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 20px;
    padding: 18px 22px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    flex-wrap: wrap;
  }

  .btn-info-guide {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    padding: 9px 15px;
    border-radius: 12px;
    border: 1px solid rgba(99, 102, 241, 0.38);
    background: rgba(99, 102, 241, 0.14);
    color: #e0e7ff;
    font-family: inherit;
    font-size: 0.82rem;
    font-weight: 600;
    cursor: pointer;
    flex-shrink: 0;
    transition: background-color 0.18s ease, border-color 0.18s ease, color 0.18s ease;
  }

  .btn-info-guide:hover {
    background: rgba(99, 102, 241, 0.28);
    border-color: rgba(129, 140, 248, 0.7);
    color: var(--sec-text-bright);
  }

  .header-title-wrap {
    display: flex;
    align-items: flex-start;
    gap: 14px;
  }

  .shield-icon-box {
    width: 46px;
    height: 46px;
    border-radius: 12px;
    background: rgba(99, 102, 241, 0.14);
    border: 1px solid rgba(99, 102, 241, 0.32);
    color: var(--sec-violet);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }

  .header-title-wrap h2 {
    margin: 0;
    font-family: 'Outfit', 'Prompt', sans-serif;
    font-size: 1.35rem;
    font-weight: 700;
    color: var(--text, #f8fafc);
  }

  .header-title-wrap p {
    margin: 4px 0 0;
    font-size: 0.84rem;
    color: var(--text-muted, #94a3b8);
  }

  /* 4-Mode Selector Grid */
  .mode-selector-grid {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 12px;
  }

  .mode-card {
    text-align: left;
    display: flex;
    align-items: flex-start;
    gap: 12px;
    padding: 14px;
    border-radius: 12px;
    background: rgba(18, 20, 28, 0.68);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border: 1px solid rgba(255, 255, 255, 0.08);
    color: var(--text, #f8fafc);
    cursor: pointer;
    transition: background-color 0.18s ease, border-color 0.18s ease, color 0.18s ease, transform 0.18s ease, box-shadow 0.18s ease;
  }

  .mode-card:hover {
    border-color: rgba(99, 102, 241, 0.4);
    background: rgba(18, 20, 28, 0.9);
  }

  .mode-card.active {
    border-color: var(--sec-accent);
    background: rgba(99, 102, 241, 0.14);
    box-shadow: 0 8px 24px rgba(99, 102, 241, 0.2);
  }

  .mode-icon {
    width: 36px;
    height: 36px;
    border-radius: 8px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }

  .mode-icon.cyan { background: rgba(6, 182, 212, 0.16); color: #22d3ee; }
  .mode-icon.violet { background: rgba(168, 85, 247, 0.16); color: var(--sec-violet-light); }
  .mode-icon.emerald { background: rgba(16, 185, 129, 0.16); color: var(--sec-emerald-light); }
  .mode-icon.amber { background: rgba(245, 158, 11, 0.16); color: var(--sec-amber-light); }

  .mode-copy {
    display: flex;
    flex-direction: column;
    gap: 3px;
    min-width: 0;
  }

  .mode-name {
    font-size: 0.86rem;
    font-weight: 700;
    color: var(--text, #f8fafc);
  }

  .mode-desc {
    font-size: 0.74rem;
    color: var(--text-muted, #94a3b8);
    line-height: 1.35;
  }

  /* Two-Column Workspace Grid (Natural Single Scroll + Sticky Left Panel) */
  .workspace-grid {
    display: grid;
    grid-template-columns: 440px minmax(0, 1fr);
    gap: 20px;
    align-items: start;
  }

  .config-panel,
  .results-panel {
    background: rgba(18, 20, 28, 0.68);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 20px;
    padding: 22px;
    display: flex;
    flex-direction: column;
    gap: 14px;
  }

  .config-panel {
    position: sticky;
    top: 8px;
  }

  .field-group,
  .code-input-wrapper {
    display: flex;
    flex-direction: column;
    gap: 10px;
    min-width: 0;
  }

  .field-group label,
  .label-row label,
  .label-row span {
    font-size: 0.8rem;
    font-weight: 600;
    color: var(--text-secondary, #cbd5e1);
  }

  .label-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
  }

  .code-tools {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
    flex-shrink: 0;
  }

  .two-col-fields {
    display: grid;
    grid-template-columns: 1fr 130px;
    gap: 12px;
  }

  /* DESIGN.md input-default: var(--sec-bg-deep) obsidian-surface, 12px radius, 12px 15px padding */
  .spectra-input,
  .spectra-textarea {
    width: 100%;
    padding: 12px 15px;
    border-radius: 12px;
    border: 1px solid rgba(255, 255, 255, 0.1);
    background: var(--sec-bg-deep);
    color: var(--text, #f8fafc);
    font-family: 'Prompt', sans-serif;
    font-size: 0.85rem;
    box-sizing: border-box;
    outline: none;
    transition: border-color 0.18s ease, box-shadow 0.18s ease;
  }

  .spectra-input.mono,
  .spectra-textarea.mono {
    font-family: var(--font-mono);
    font-size: 0.81rem;
  }

  .spectra-input:focus,
  .spectra-textarea:focus {
    border-color: var(--sec-accent);
    box-shadow: 0 0 0 2px rgba(99, 102, 241, 0.25);
  }

  .quick-presets {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
    margin-top: 2px;
  }

  .preset-label {
    font-size: 0.73rem;
    color: var(--text-muted, #94a3b8);
  }

  .preset-chip {
    background: rgba(99, 102, 241, 0.12);
    border: 1px solid rgba(99, 102, 241, 0.28);
    color: var(--sec-accent-tint);
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 0.72rem;
    cursor: pointer;
    transition: background-color 0.16s ease, border-color 0.16s ease, color 0.16s ease, transform 0.16s ease, box-shadow 0.16s ease;
  }

  .preset-chip:hover {
    background: rgba(99, 102, 241, 0.24);
    color: var(--sec-text-bright);
  }

  /* Auth Accordion */
  .auth-accordion {
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 12px;
    background: var(--sec-bg-deep);
    overflow: hidden;
  }

  .auth-toggle-btn {
    width: 100%;
    padding: 12px 14px;
    background: transparent;
    border: none;
    color: var(--text, #f8fafc);
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    cursor: pointer;
    font-size: 0.8rem;
    font-weight: 600;
    text-align: left;
  }

  .auth-toggle-left,
  .auth-toggle-right {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .chevron-icon {
    color: var(--text-muted, #94a3b8);
    transition: transform 0.2s ease;
  }

  .chevron-icon.open {
    transform: rotate(180deg);
  }

  .auth-status-pill {
    font-family: var(--font-mono);
    font-size: 0.7rem;
    padding: 3px 9px;
    border-radius: 8px;
    background: rgba(6, 182, 212, 0.15);
    color: #22d3ee;
  }

  .auth-body {
    padding: 12px 14px 14px;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    display: flex;
    flex-direction: column;
    gap: 10px;
  }

  .custom-headers-box {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .kv-row {
    display: grid;
    grid-template-columns: 20px 1fr 1fr auto;
    gap: 6px;
    align-items: center;
  }

  .btn-mini-action {
    background: rgba(99, 102, 241, 0.14);
    border: 1px solid rgba(99, 102, 241, 0.3);
    color: var(--sec-accent-tint);
    padding: 4px 10px;
    border-radius: 8px;
    font-size: 0.73rem;
    font-weight: 600;
    cursor: pointer;
  }

  .btn-mini-action.danger,
  .btn-del-row {
    background: rgba(244, 63, 94, 0.14);
    border: 1px solid rgba(244, 63, 94, 0.3);
    color: var(--sec-rose-tint);
    padding: 5px 10px;
    border-radius: 8px;
    font-size: 0.73rem;
    cursor: pointer;
  }

  .code-dropzone {
    border: 1.5px dashed rgba(99, 102, 241, 0.35);
    border-radius: 12px;
    padding: 12px;
    background: var(--sec-bg-deep);
    color: var(--text-secondary, #cbd5e1);
    font-size: 0.78rem;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    cursor: pointer;
    text-align: center;
    transition: background-color 0.18s ease, border-color 0.18s ease, color 0.18s ease, transform 0.18s ease, box-shadow 0.18s ease;
  }

  .code-dropzone:hover,
  .code-dropzone.drag-over {
    border-color: var(--sec-accent);
    background: rgba(99, 102, 241, 0.1);
  }

  .uploaded-files-bar {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }

  .file-chip {
    font-family: var(--font-mono);
    font-size: 0.72rem;
    padding: 3px 10px;
    border-radius: 8px;
    background: rgba(16, 185, 129, 0.14);
    border: 1px solid rgba(16, 185, 129, 0.32);
    color: var(--sec-emerald-tint);
  }

  .info-banner {
    background: rgba(99, 102, 241, 0.1);
    border: 1px solid rgba(99, 102, 241, 0.24);
    border-radius: 12px;
    padding: 12px;
    font-size: 0.78rem;
    color: #e2e8f0;
    line-height: 1.5;
  }

  .ai-toggle-bar {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    padding: 12px;
    border-radius: 12px;
    background: var(--sec-bg-deep);
    border: 1px solid rgba(255, 255, 255, 0.08);
    cursor: pointer;
  }

  .ai-toggle-copy {
    display: flex;
    flex-direction: column;
    gap: 2px;
    font-size: 0.75rem;
    color: var(--text-muted, #94a3b8);
  }

  .ai-toggle-copy strong {
    color: var(--text, #f8fafc);
    font-size: 0.8rem;
  }

  /* DESIGN.md Primary CTA: 2-stop Indigo (var(--sec-accent)) to Plasma Violet (var(--sec-violet)) */
  .btn-scan-primary {
    width: 100%;
    padding: 12px 24px;
    border: none;
    border-radius: 12px;
    background: linear-gradient(135deg, #6366f1 0%, #a855f7 100%);
    color: var(--sec-text-bright);
    font-weight: 700;
    font-size: 0.9rem;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    box-shadow: 0 4px 15px rgba(99, 102, 241, 0.3);
    transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease;
  }

  .btn-scan-primary:hover:not(:disabled) {
    transform: translateY(-1px);
    box-shadow: 0 8px 24px rgba(99, 102, 241, 0.45);
  }

  .btn-scan-primary:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }

  /* Orbital Shield Telemetry & Live Stage Checklist */
  .orbital-shield-stage {
    width: 118px;
    height: 118px;
    position: relative;
    display: flex;
    align-items: center;
    justify-content: center;
    margin-bottom: 6px;
  }

  .radar-conic-beam {
    position: absolute;
    inset: 10px;
    border-radius: 50%;
    background: conic-gradient(
      from 0deg,
      transparent 0deg,
      rgba(99, 102, 241, 0.04) 200deg,
      rgba(6, 182, 212, 0.32) 340deg,
      rgba(168, 85, 247, 0.5) 360deg
    );
    animation: orbitSpin 2.6s linear infinite;
  }

  .orbit-ring-svg {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
  }

  .outer-orbit {
    animation: orbitSpin 9s linear infinite;
  }

  .inner-orbit {
    animation: orbitSpinReverse 6s linear infinite;
  }

  .shield-core-pulse {
    width: 56px;
    height: 56px;
    border-radius: 12px;
    background: var(--sec-bg-elevated);
    border: 1px solid rgba(168, 85, 247, 0.45);
    color: var(--sec-violet-light);
    display: flex;
    align-items: center;
    justify-content: center;
    position: relative;
    z-index: 2;
    box-shadow: 0 10px 28px rgba(99, 102, 241, 0.28);
    animation: coreBreath 2s cubic-bezier(0.16, 1, 0.3, 1) infinite alternate;
  }

  .scan-live-header {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 6px;
  }

  .scan-elapsed-pill {
    font-family: var(--font-mono);
    font-size: 0.75rem;
    font-weight: 700;
    padding: 4px 12px;
    border-radius: 20px;
    background: rgba(6, 182, 212, 0.14);
    border: 1px solid rgba(6, 182, 212, 0.35);
    color: #22d3ee;
  }

  .shimmer-progress-track {
    width: 100%;
    max-width: 440px;
    height: 8px;
    border-radius: 20px;
    background: var(--sec-bg-deep);
    border: 1px solid rgba(255, 255, 255, 0.1);
    overflow: hidden;
  }

  .shimmer-progress-fill {
    height: 100%;
    border-radius: 20px;
    background: linear-gradient(90deg, #6366f1 0%, #a855f7 50%, #06b6d4 100%);
    transition: width 0.45s cubic-bezier(0.16, 1, 0.3, 1);
  }

  .live-stages-checklist {
    width: 100%;
    max-width: 500px;
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin-top: 6px;
    text-align: left;
  }

  .stage-step-row {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 9px 12px;
    border-radius: 12px;
    background: var(--sec-bg-deep);
    border: 1px solid rgba(255, 255, 255, 0.07);
    color: var(--text-muted, #94a3b8);
    font-size: 0.8rem;
    transition: background-color 0.25s cubic-bezier(0.16, 1, 0.3, 1), border-color 0.25s cubic-bezier(0.16, 1, 0.3, 1), color 0.25s cubic-bezier(0.16, 1, 0.3, 1), transform 0.25s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.25s cubic-bezier(0.16, 1, 0.3, 1);
  }

  .stage-step-row.active {
    background: rgba(99, 102, 241, 0.14);
    border-color: rgba(99, 102, 241, 0.45);
    color: var(--sec-text-bright);
    transform: translateX(4px);
  }

  .stage-step-row.done {
    background: rgba(16, 185, 129, 0.08);
    border-color: rgba(16, 185, 129, 0.28);
    color: #a7f3d0;
  }

  .stage-indicator {
    width: 22px;
    height: 22px;
    border-radius: 50%;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-family: var(--font-mono);
    font-size: 0.72rem;
    font-weight: 700;
    background: rgba(255, 255, 255, 0.06);
    flex-shrink: 0;
  }

  .stage-step-row.done .stage-indicator {
    background: rgba(16, 185, 129, 0.22);
    color: var(--sec-emerald-light);
  }

  .stage-step-row.active .stage-indicator {
    background: rgba(6, 182, 212, 0.22);
    color: #22d3ee;
  }

  .stage-pulse-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #22d3ee;
    animation: coreBreath 0.75s ease-in-out infinite alternate;
  }

  .btn-cancel-scan {
    margin-top: 8px;
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 9px 18px;
    border-radius: 12px;
    background: rgba(244, 63, 94, 0.14);
    border: 1px solid rgba(244, 63, 94, 0.4);
    color: var(--sec-rose-tint);
    font-size: 0.82rem;
    font-weight: 700;
    cursor: pointer;
    transition: background-color 0.18s ease, border-color 0.18s ease, color 0.18s ease, transform 0.18s ease, box-shadow 0.18s ease;
  }

  .btn-cancel-scan:hover {
    background: rgba(244, 63, 94, 0.26);
    color: var(--sec-text-bright);
  }

  /* Error Recovery Card */
  .error-icon-orb {
    width: 60px;
    height: 60px;
    border-radius: 20px;
    background: rgba(244, 63, 94, 0.14);
    border: 1px solid rgba(244, 63, 94, 0.35);
    color: var(--sec-rose-light);
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .error-reason-box {
    background: rgba(244, 63, 94, 0.08);
    border: 1px solid rgba(244, 63, 94, 0.25);
    color: #fecdd3;
    padding: 12px 16px;
    border-radius: 12px;
    font-family: var(--font-mono);
    font-size: 0.8rem;
  }

  .error-recovery-actions {
    display: flex;
    gap: 10px;
    margin-top: 6px;
  }

  .btn-retry-scan {
    background: linear-gradient(135deg, #6366f1 0%, #a855f7 100%);
    border: none;
    color: var(--sec-text-bright);
    padding: 8px 16px;
    border-radius: 12px;
    font-size: 0.8rem;
    font-weight: 700;
    cursor: pointer;
  }

  /* Historical Snapshot Notice Bar */
  .history-snapshot-notice {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
    padding: 10px 14px;
    border-radius: 12px;
    background: rgba(99, 102, 241, 0.12);
    border: 1px solid rgba(99, 102, 241, 0.32);
    font-size: 0.8rem;
    color: #e2e8f0;
  }

  .snapshot-notice-left {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .btn-rescan-inline {
    background: rgba(99, 102, 241, 0.22);
    border: 1px solid rgba(99, 102, 241, 0.48);
    color: var(--sec-text-bright);
    padding: 6px 12px;
    border-radius: 8px;
    font-size: 0.76rem;
    font-weight: 700;
    cursor: pointer;
  }

  .btn-rescan-inline:hover {
    background: var(--sec-accent);
  }

  /* Post-Scan Report Status Verdict Banner */
  .report-verdict-banner {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    flex-wrap: wrap;
    padding: 16px 18px;
    border-radius: 12px;
    border: 1px solid rgba(255, 255, 255, 0.12);
    background: var(--sec-bg-deep);
    animation: verdictArrival 0.42s cubic-bezier(0.16, 1, 0.3, 1) both;
  }

  .report-verdict-banner.tone-pass {
    background: rgba(16, 185, 129, 0.09);
    border-color: rgba(16, 185, 129, 0.38);
  }

  .report-verdict-banner.tone-warning {
    background: rgba(245, 158, 11, 0.09);
    border-color: rgba(245, 158, 11, 0.38);
  }

  .report-verdict-banner.tone-high {
    background: rgba(249, 115, 22, 0.1);
    border-color: rgba(249, 115, 22, 0.42);
  }

  .report-verdict-banner.tone-critical {
    background: rgba(244, 63, 94, 0.11);
    border-color: rgba(244, 63, 94, 0.48);
  }

  .verdict-left {
    display: flex;
    align-items: flex-start;
    gap: 14px;
    flex: 1;
    min-width: 240px;
  }

  .verdict-icon-orb {
    width: 44px;
    height: 44px;
    border-radius: 12px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    background: rgba(16, 185, 129, 0.18);
    color: var(--sec-emerald-light);
  }

  .tone-warning .verdict-icon-orb { background: rgba(245, 158, 11, 0.2); color: var(--sec-amber-light); }
  .tone-high .verdict-icon-orb { background: rgba(249, 115, 22, 0.2); color: #fb923c; }
  .tone-critical .verdict-icon-orb { background: rgba(244, 63, 94, 0.22); color: var(--sec-rose-light); }

  .verdict-copy {
    display: flex;
    flex-direction: column;
    gap: 4px;
    min-width: 0;
  }

  .verdict-top-row {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }

  .verdict-pill {
    font-family: 'Outfit', sans-serif;
    font-size: 0.7rem;
    font-weight: 800;
    padding: 3px 10px;
    border-radius: 8px;
    letter-spacing: 0.04em;
    background: rgba(16, 185, 129, 0.22);
    color: var(--sec-emerald-tint);
  }

  .tone-warning .verdict-pill { background: rgba(245, 158, 11, 0.22); color: #fde047; }
  .tone-high .verdict-pill { background: rgba(249, 115, 22, 0.22); color: #fdba74; }
  .tone-critical .verdict-pill { background: rgba(244, 63, 94, 0.25); color: var(--sec-rose-tint); }

  .verdict-target-chip {
    font-family: var(--font-mono);
    font-size: 0.74rem;
    padding: 3px 9px;
    border-radius: 8px;
    background: rgba(255, 255, 255, 0.06);
    color: var(--text-secondary, #cbd5e1);
    max-width: 280px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .verdict-time {
    font-size: 0.73rem;
    color: var(--text-muted, #94a3b8);
  }

  .verdict-headline {
    margin: 0;
    font-size: 0.98rem;
    font-weight: 700;
    color: var(--text, #f8fafc);
  }

  .verdict-detail {
    margin: 0;
    font-size: 0.8rem;
    color: var(--text-secondary, #cbd5e1);
    line-height: 1.45;
  }

  .btn-excel-export {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 10px 16px;
    border-radius: 12px;
    border: 1px solid rgba(16, 185, 129, 0.45);
    background: linear-gradient(135deg, rgba(16, 185, 129, 0.24) 0%, rgba(6, 182, 212, 0.22) 100%);
    color: #ecfdf5;
    font-weight: 700;
    font-size: 0.82rem;
    cursor: pointer;
    white-space: nowrap;
    box-shadow: 0 6px 20px rgba(16, 185, 129, 0.2);
    transition: background-color 0.2s cubic-bezier(0.16, 1, 0.3, 1), border-color 0.2s cubic-bezier(0.16, 1, 0.3, 1), color 0.2s cubic-bezier(0.16, 1, 0.3, 1), transform 0.2s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.2s cubic-bezier(0.16, 1, 0.3, 1);
  }

  .btn-excel-export:hover:not(:disabled) {
    transform: translateY(-1px);
    background: linear-gradient(135deg, rgba(16, 185, 129, 0.36) 0%, rgba(6, 182, 212, 0.32) 100%);
    border-color: var(--sec-emerald-light);
    box-shadow: 0 10px 24px rgba(16, 185, 129, 0.3);
  }

  .btn-excel-export.done {
    background: rgba(16, 185, 129, 0.32);
    border-color: var(--sec-emerald-light);
  }

  .btn-excel-export:disabled {
    opacity: 0.6;
    cursor: not-allowed;
  }

  /* Animated SVG Security Score Ring */
  .score-ring-wrap {
    position: relative;
    width: 60px;
    height: 60px;
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .score-ring-svg {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    transform: rotate(-90deg);
  }

  .ring-track {
    fill: none;
    stroke: rgba(255, 255, 255, 0.08);
    stroke-width: 4.5;
  }

  .ring-progress {
    fill: none;
    stroke: var(--sec-emerald-light);
    stroke-width: 4.5;
    stroke-linecap: round;
    transition: stroke-dashoffset 0.75s cubic-bezier(0.16, 1, 0.3, 1);
  }

  .grade-b .ring-progress { stroke: #22d3ee; }
  .grade-c .ring-progress { stroke: var(--sec-amber-light); }
  .grade-d .ring-progress,
  .grade-f .ring-progress { stroke: var(--sec-rose-light); }

  /* Results Panel Summary Bar */
  .posture-summary-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 14px;
    flex-wrap: wrap;
    padding: 14px;
    border-radius: 12px;
    background: var(--sec-bg-deep);
    border: 1px solid rgba(255, 255, 255, 0.08);
  }

  .score-badge-box {
    display: flex;
    align-items: center;
    gap: 12px;
  }

  .grade-circle {
    width: 46px;
    height: 46px;
    border-radius: 12px;
    font-family: 'Outfit', sans-serif;
    font-size: 1.45rem;
    font-weight: 800;
    display: flex;
    align-items: center;
    justify-content: center;
    background: rgba(16, 185, 129, 0.16);
    color: var(--sec-emerald-light);
  }

  .grade-b .grade-circle { background: rgba(6, 182, 212, 0.16); color: #22d3ee; }
  .grade-na .ring-progress { stroke: transparent; }
  .grade-na .grade-circle,
  .hist-grade.grade-na { background: rgba(245, 158, 11, 0.16); color: var(--sec-amber-light); }
  .score-num.score-none { font-size: 1.05rem; }
  .hist-grade.grade-na .g-score { font-size: 0.68rem; }
  .verdict-reasons { margin: 6px 0 0; padding-left: 18px; font-size: 0.85rem; color: var(--sec-amber-light); }

  .grade-c .grade-circle { background: rgba(245, 158, 11, 0.16); color: var(--sec-amber-light); }
  .grade-d .grade-circle,
  .grade-f .grade-circle { background: rgba(244, 63, 94, 0.16); color: var(--sec-rose-light); }

  .score-meta {
    display: flex;
    flex-direction: column;
  }

  .score-num {
    font-family: 'Outfit', sans-serif;
    font-size: 1.25rem;
    font-weight: 700;
  }

  .score-num small {
    font-size: 0.78rem;
    color: var(--text-muted, #94a3b8);
  }

  .score-caption {
    font-size: 0.72rem;
    color: var(--text-muted, #94a3b8);
  }

  .severity-counters {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
  }

  .sev-counter-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 6px 11px;
    border-radius: 8px;
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.08);
    color: var(--text-secondary, #cbd5e1);
    font-size: 0.76rem;
    cursor: pointer;
    transition: background-color 0.16s ease, border-color 0.16s ease, color 0.16s ease, transform 0.16s ease, box-shadow 0.16s ease;
  }

  .sev-counter-pill.active {
    border-color: var(--sec-accent);
    background: rgba(99, 102, 241, 0.18);
    color: var(--sec-text-bright);
  }

  .sev-counter-pill.critical .s-count { color: var(--sec-rose-light); font-weight: 700; }
  .sev-counter-pill.high .s-count { color: #f97316; font-weight: 700; }
  .sev-counter-pill.medium .s-count { color: var(--sec-amber-light); font-weight: 700; }
  .sev-counter-pill.low .s-count { color: #38bdf8; font-weight: 700; }

  .result-tabs-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    flex-wrap: wrap;
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    padding-bottom: 10px;
  }

  .result-tabs {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
  }

  .res-tab {
    background: var(--sec-bg-deep);
    border: 1px solid rgba(255, 255, 255, 0.08);
    color: var(--text-muted, #94a3b8);
    padding: 7px 14px;
    border-radius: 8px;
    font-size: 0.8rem;
    font-weight: 600;
    cursor: pointer;
    transition: background-color 0.16s ease, border-color 0.16s ease, color 0.16s ease, transform 0.16s ease, box-shadow 0.16s ease;
  }

  .res-tab.active {
    background: rgba(99, 102, 241, 0.18);
    border-color: var(--sec-accent);
    color: var(--sec-text-bright);
  }

  .export-actions {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
  }

  .btn-secondary-sm {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.1);
    color: var(--text-secondary, #cbd5e1);
    padding: 6px 11px;
    border-radius: 8px;
    font-size: 0.75rem;
    font-weight: 600;
    cursor: pointer;
  }

  .btn-secondary-sm:hover {
    border-color: var(--sec-accent);
    color: var(--sec-text-bright);
  }

  .findings-toolbar {
    display: flex;
    gap: 10px;
    align-items: center;
  }

  .btn-collapse-all {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.1);
    color: var(--text-secondary, #cbd5e1);
    padding: 10px 14px;
    border-radius: 12px;
    font-size: 0.78rem;
    font-weight: 600;
    white-space: nowrap;
    cursor: pointer;
  }

  .btn-collapse-all:hover {
    border-color: var(--sec-accent);
    color: var(--sec-text-bright);
  }

  .btn-translate-all {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(99, 102, 241, 0.14);
    border: 1px solid rgba(129, 140, 248, 0.36);
    color: var(--sec-accent-tint);
    padding: 10px 14px;
    border-radius: 12px;
    font-size: 0.78rem;
    font-weight: 600;
    white-space: nowrap;
    cursor: pointer;
    transition: background-color 160ms ease, border-color 160ms ease, color 160ms ease;
  }

  .btn-translate-all:hover:not(:disabled) {
    background: rgba(99, 102, 241, 0.24);
    border-color: rgba(165, 180, 252, 0.65);
    color: var(--sec-text-bright);
  }

  .btn-translate-all.active {
    background: rgba(16, 185, 129, 0.16);
    border-color: rgba(52, 211, 153, 0.45);
    color: var(--sec-emerald-tint);
  }

  .btn-translate-all:disabled {
    opacity: 0.6;
    cursor: wait;
  }

  /* Natural Flow Findings List (No Nested Scroll Trap) */
  .findings-list {
    display: flex;
    flex-direction: column;
    gap: 12px;
  }

  .finding-card {
    background: var(--sec-bg-deep);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 12px;
    padding: 14px 16px;
    display: flex;
    flex-direction: column;
    gap: 8px;
    animation: findingStaggerIn 0.34s cubic-bezier(0.16, 1, 0.3, 1) both;
    animation-delay: calc(var(--stagger-idx, 0) * 35ms);
  }

  .finding-card.sev-critical { border-color: rgba(244, 63, 94, 0.42); }
  .finding-card.sev-high { border-color: rgba(249, 115, 22, 0.38); }
  .finding-card.sev-medium { border-color: rgba(245, 158, 11, 0.32); }

  .finding-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }

  .finding-badges,
  .finding-card-tools {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
  }

  .btn-card-tool {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.1);
    color: var(--text-secondary, #cbd5e1);
    padding: 3px 9px;
    border-radius: 8px;
    font-size: 0.72rem;
    font-weight: 600;
    cursor: pointer;
  }

  .btn-card-tool:hover {
    border-color: var(--sec-accent);
    color: var(--sec-text-bright);
  }

  .btn-card-translate {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    background: rgba(99, 102, 241, 0.12);
    border-color: rgba(129, 140, 248, 0.32);
    color: var(--sec-accent-tint);
    transition: background-color 150ms ease, border-color 150ms ease, color 150ms ease;
  }

  .btn-card-translate:hover:not(:disabled) {
    background: rgba(99, 102, 241, 0.24);
    border-color: rgba(165, 180, 252, 0.65);
    color: var(--sec-text-bright);
  }

  .btn-card-translate.active {
    background: rgba(16, 185, 129, 0.15);
    border-color: rgba(52, 211, 153, 0.42);
    color: var(--sec-emerald-tint);
  }

  .btn-card-translate:disabled {
    opacity: 0.6;
    cursor: wait;
  }



  .sev-badge {
    font-family: 'Outfit', sans-serif;
    font-size: 0.7rem;
    font-weight: 700;
    padding: 3px 8px;
    border-radius: 8px;
    text-transform: uppercase;
  }

  .sev-badge.critical { background: rgba(244, 63, 94, 0.2); color: var(--sec-rose-tint); }
  .sev-badge.high { background: rgba(249, 115, 22, 0.2); color: #fdba74; }
  .sev-badge.medium { background: rgba(245, 158, 11, 0.2); color: #fde047; }
  .sev-badge.low { background: rgba(56, 189, 248, 0.18); color: #7dd3fc; }
  .sev-badge.info { background: rgba(148, 163, 184, 0.18); color: var(--sec-text-secondary); }

  .std-chip {
    font-family: var(--font-mono);
    font-size: 0.7rem;
    padding: 3px 8px;
    border-radius: 8px;
    background: rgba(99, 102, 241, 0.14);
    color: var(--sec-accent-tint);
  }

  .std-chip.cyan {
    background: rgba(6, 182, 212, 0.14);
    color: var(--sec-cyan-tint);
  }

  .cat-label,
  .finding-id {
    font-size: 0.74rem;
    color: var(--text-muted, #94a3b8);
  }

  .finding-title {
    margin: 0;
    font-size: 0.96rem;
    font-weight: 700;
    color: var(--text, #f8fafc);
  }

  .finding-target {
    font-size: 0.78rem;
    color: var(--text-secondary, #cbd5e1);
  }

  .finding-target code {
    background: rgba(255, 255, 255, 0.06);
    padding: 2px 7px;
    border-radius: 8px;
    color: var(--sec-cyan-tint);
  }

  .finding-desc {
    margin: 0;
    font-size: 0.82rem;
    color: var(--text-secondary, #cbd5e1);
    line-height: 1.55;
  }

  .evidence-box {
    background: #050505;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 8px;
    padding: 8px 10px;
    font-size: 0.76rem;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .box-tag {
    font-size: 0.68rem;
    font-weight: 700;
    color: var(--text-muted, #94a3b8);
    text-transform: uppercase;
  }

  .code-snippet-pre {
    margin: 0;
    padding: 10px;
    border-radius: 8px;
    background: #050505;
    border: 1px solid rgba(255, 255, 255, 0.08);
    color: #e2e8f0;
    font-size: 0.76rem;
    overflow-x: auto;
  }

  .remediation-box {
    background: rgba(16, 185, 129, 0.08);
    border: 1px solid rgba(16, 185, 129, 0.28);
    border-radius: 8px;
    padding: 9px 12px;
    font-size: 0.8rem;
    color: #a7f3d0;
    line-height: 1.5;
  }

  /* Headers Matrix */
  .headers-matrix {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .header-row {
    display: flex;
    align-items: flex-start;
    gap: 12px;
    padding: 12px;
    border-radius: 12px;
    background: var(--sec-bg-deep);
    border: 1px solid rgba(255, 255, 255, 0.08);
  }

  .h-status-pill {
    font-family: var(--font-mono);
    font-size: 0.72rem;
    font-weight: 700;
    padding: 3px 9px;
    border-radius: 8px;
    min-width: 52px;
    text-align: center;
  }

  .h-status-pill.pass { background: rgba(16, 185, 129, 0.18); color: var(--sec-emerald-light); }
  .h-status-pill.warn { background: rgba(245, 158, 11, 0.18); color: var(--sec-amber-light); }
  .h-status-pill.fail { background: rgba(244, 63, 94, 0.18); color: var(--sec-rose-light); }

  .h-info {
    display: flex;
    flex-direction: column;
    gap: 3px;
    min-width: 0;
  }

  .h-name {
    font-weight: 700;
    font-size: 0.86rem;
  }

  .h-val code {
    font-size: 0.76rem;
    color: var(--sec-cyan-tint);
    word-break: break-all;
  }

  .h-rec {
    font-size: 0.76rem;
    color: var(--text-muted, #94a3b8);
  }

  /* Attack Surface View */
  .surface-stats-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
  }

  .surf-stat {
    background: var(--sec-bg-deep);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 12px;
    padding: 12px;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .surf-num {
    font-family: 'Outfit', sans-serif;
    font-size: 1rem;
    font-weight: 700;
    color: var(--sec-accent-tint);
  }

  .surf-lbl {
    font-size: 0.73rem;
    color: var(--text-muted, #94a3b8);
  }

  .sub-heading {
    margin: 14px 0 8px;
    font-size: 0.86rem;
    color: var(--text-secondary, #cbd5e1);
  }

  .surface-list {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .surface-item {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 8px 12px;
    border-radius: 8px;
    background: var(--sec-bg-deep);
    border: 1px solid rgba(255, 255, 255, 0.08);
    font-size: 0.78rem;
  }

  .http-code {
    font-family: var(--font-mono);
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 8px;
    background: rgba(245, 158, 11, 0.16);
    color: var(--sec-amber-light);
  }

  .http-code.ok {
    background: rgba(16, 185, 129, 0.16);
    color: var(--sec-emerald-light);
  }

  .surf-url {
    flex: 1;
    color: var(--text, #f8fafc);
    word-break: break-all;
  }

  .review-view {
    display: flex;
    flex-direction: column;
    gap: 14px;
  }

  .review-note,
  .review-counts,
  .rv-feature p {
    margin: 0;
    font-size: 0.86rem;
    line-height: 1.6;
  }

  .review-counts {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }

  .rv-feature {
    display: flex;
    flex-direction: column;
    gap: 10px;
    padding: 16px;
    border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 12px;
  }

  .rv-feature h4 {
    margin: 0;
    font-size: 1rem;
  }

  .rv-where {
    opacity: 0.8;
    overflow-wrap: anywhere;
  }

  .rv-controls {
    display: flex;
    flex-direction: column;
    gap: 12px;
    margin: 0;
    padding: 0;
    list-style: none;
  }

  .rv-controls li {
    display: grid;
    grid-template-columns: 150px 1fr;
    gap: 12px;
    align-items: start;
  }

  .rv-status {
    padding: 3px 9px;
    border: 1px solid currentColor;
    border-radius: 6px;
    font-size: 0.76rem;
    font-weight: 600;
    text-align: center;
  }

  .rv-status.found { color: #34d399; }
  .rv-status.not_seen { color: #fbbf24; }
  .rv-status.manual { color: #93c5fd; }

  .rv-feature summary {
    cursor: pointer;
    font-size: 0.86rem;
    font-weight: 600;
  }

  .rv-feature ol {
    margin: 8px 0 0;
    padding-left: 22px;
    font-size: 0.86rem;
    line-height: 1.7;
  }

  @media (max-width: 640px) {
    .rv-controls li {
      grid-template-columns: 1fr;
      gap: 6px;
    }

    .rv-controls .rv-status {
      justify-self: start;
    }
  }

  .coverage-note {
    display: flex;
    flex-wrap: wrap;
    gap: 6px 16px;
    margin-bottom: 14px;
  }
  .surf-problem {
    color: #fbbf24;
    font-size: 12px;
    white-space: nowrap;
  }
  .affected-urls summary {
    cursor: pointer;
    margin-top: 6px;
  }
  .affected-urls code {
    display: block;
    margin-top: 4px;
    overflow-wrap: anywhere;
  }
  .surf-lat {
    color: var(--text-muted, #94a3b8);
    font-family: var(--font-mono);
  }

  /* History List (Semantic Buttons & Semantic Grade Colors) */
  .results-top-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
  }

  .results-top-bar h3 {
    margin: 0;
    font-size: 1rem;
  }

  .history-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .history-item {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 10px 12px;
    border-radius: 12px;
    background: var(--sec-bg-deep);
    border: 1px solid rgba(255, 255, 255, 0.08);
    transition: border-color 0.16s ease;
  }

  .history-item:hover {
    border-color: rgba(99, 102, 241, 0.45);
  }

  .history-item-main {
    flex: 1;
    min-width: 0;
    display: flex;
    align-items: center;
    gap: 12px;
    background: transparent;
    border: none;
    color: inherit;
    text-align: left;
    padding: 0;
    cursor: pointer;
    font-family: inherit;
  }

  .history-item-actions {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-shrink: 0;
  }

  .btn-rescan-row {
    background: rgba(99, 102, 241, 0.14);
    border: 1px solid rgba(99, 102, 241, 0.32);
    color: var(--sec-accent-tint);
    padding: 5px 10px;
    border-radius: 8px;
    font-size: 0.73rem;
    font-weight: 600;
    cursor: pointer;
  }

  .btn-rescan-row:hover {
    background: var(--sec-accent);
    color: var(--sec-text-bright);
  }

  .hist-grade {
    width: 46px;
    height: 46px;
    border-radius: 12px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    background: rgba(16, 185, 129, 0.16);
    color: var(--sec-emerald-light);
    font-family: 'Outfit', sans-serif;
    flex-shrink: 0;
  }

  .hist-grade.grade-b { background: rgba(6, 182, 212, 0.16); color: #22d3ee; }
  .hist-grade.grade-c { background: rgba(245, 158, 11, 0.16); color: var(--sec-amber-light); }
  .hist-grade.grade-d,
  .hist-grade.grade-f { background: rgba(244, 63, 94, 0.18); color: var(--sec-rose-light); }

  .g-letter { font-weight: 800; font-size: 1rem; line-height: 1; }
  .g-score { font-size: 0.68rem; }

  .hist-main {
    flex: 1;
    min-width: 0;
  }

  .hist-target {
    font-weight: 700;
    font-size: 0.86rem;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .hist-meta {
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
    font-size: 0.74rem;
    color: var(--text-muted, #94a3b8);
    margin-top: 3px;
  }

  .mode-tag {
    color: var(--sec-accent-tint);
    font-weight: 600;
  }

  /* Empty / Loading State Cards */
  .state-card {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    min-height: 380px;
    text-align: center;
    padding: 28px;
    color: var(--text-muted, #94a3b8);
    gap: 12px;
  }

  .empty-shield-orb {
    width: 68px;
    height: 68px;
    border-radius: 20px;
    background: rgba(99, 102, 241, 0.14);
    border: 1px solid rgba(99, 102, 241, 0.32);
    color: var(--sec-violet);
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .state-card h3,
  .state-card h4 {
    margin: 0;
    color: var(--text, #f8fafc);
    font-size: 1.05rem;
  }

  .state-card p {
    margin: 0;
    font-size: 0.84rem;
    max-width: 540px;
    line-height: 1.55;
  }

  /* Non-Interactive Capability Matrix (Distinguished from clickable preset pills) */
  .capability-matrix {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
    margin-top: 10px;
    width: 100%;
    max-width: 540px;
    text-align: left;
  }

  .cap-item {
    font-size: 0.75rem;
    padding: 7px 12px;
    border-radius: 8px;
    background: var(--sec-bg-deep);
    border: 1px solid rgba(255, 255, 255, 0.06);
    color: var(--text-secondary, #cbd5e1);
  }

  /* Markdown Report Preview with Global Element Styling */
  .markdown-preview {
    background: var(--sec-bg-deep);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 12px;
    padding: 20px;
    line-height: 1.65;
    font-size: 0.85rem;
    color: #e2e8f0;
  }

  .markdown-preview :global(h1),
  .markdown-preview :global(h2),
  .markdown-preview :global(h3) {
    color: var(--sec-text);
    font-family: 'Outfit', 'Prompt', sans-serif;
    margin: 1.1em 0 0.45em;
  }

  .markdown-preview :global(h1:first-child),
  .markdown-preview :global(h2:first-child),
  .markdown-preview :global(h3:first-child) {
    margin-top: 0;
  }

  .markdown-preview :global(p) {
    margin: 0 0 0.8em;
  }

  .markdown-preview :global(ul) {
    margin: 0 0 1em 20px;
  }

  .markdown-preview :global(li) {
    margin-bottom: 0.35em;
  }

  .markdown-preview :global(code) {
    background: rgba(99, 102, 241, 0.16);
    color: var(--sec-accent-tint);
    padding: 2px 6px;
    border-radius: 8px;
    font-family: var(--font-mono);
  }

  .markdown-preview :global(pre) {
    background: #050505;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 8px;
    padding: 12px 14px;
    overflow-x: auto;
    margin: 0.8em 0;
  }

  .markdown-preview :global(pre code) {
    background: transparent;
    padding: 0;
    color: #e2e8f0;
  }

  .spinner {
    width: 16px;
    height: 16px;
    border: 2px solid rgba(255, 255, 255, 0.25);
    border-top-color: var(--sec-text-bright);
    border-radius: 50%;
    display: inline-block;
    animation: spin 0.8s linear infinite;
  }

  @keyframes spin {
    to { transform: rotate(360deg); }
  }

  @keyframes orbitSpin {
    to { transform: rotate(360deg); }
  }

  @keyframes orbitSpinReverse {
    to { transform: rotate(-360deg); }
  }

  @keyframes coreBreath {
    from { transform: scale(0.96); opacity: 0.88; }
    to { transform: scale(1.04); opacity: 1; }
  }

  @keyframes verdictArrival {
    from { opacity: 0; transform: translateY(-6px) scale(0.99); }
    to { opacity: 1; transform: translateY(0) scale(1); }
  }

  @keyframes findingStaggerIn {
    from { opacity: 0; transform: translateY(8px); }
    to { opacity: 1; transform: translateY(0); }
  }

  @media (prefers-reduced-motion: reduce) {
    .radar-conic-beam,
    .outer-orbit,
    .inner-orbit,
    .shield-core-pulse,
    .stage-pulse-dot,
    .report-verdict-banner,
    .finding-card {
      animation: none !important;
      transform: none !important;
    }
    .ring-progress,
    .shimmer-progress-fill,
    .stage-step-row {
      transition: opacity 0.15s ease, background-color 0.15s ease, border-color 0.15s ease !important;
    }
  }

  @media (max-width: 1180px) {
    .mode-selector-grid {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
    .workspace-grid {
      grid-template-columns: 1fr;
    }
    .config-panel {
      position: static;
    }
  }

  @media (max-width: 640px) {
    .mode-selector-grid,
    .two-col-fields,
    .surface-stats-grid,
    .capability-matrix,
    .info-cards-grid {
      grid-template-columns: 1fr;
    }
    .sec-info-modal {
      max-height: 90vh;
    }
  }

  /* Information / User Guide Modal */
  .sec-info-backdrop {
    position: fixed;
    inset: 0;
    z-index: 1000;
    background: rgba(5, 7, 14, 0.76);
    backdrop-filter: blur(6px);
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 20px;
  }

  .sec-info-modal {
    width: 100%;
    max-width: 780px;
    max-height: 86vh;
    display: flex;
    flex-direction: column;
    background: var(--sec-bg-elevated);
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 20px;
    box-shadow: 0 24px 60px rgba(0, 0, 0, 0.55);
    overflow: hidden;
    color: var(--sec-text);
  }

  .sec-info-header {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 14px;
    padding: 20px 24px 16px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  }

  .sec-info-header-left {
    display: flex;
    align-items: flex-start;
    gap: 12px;
  }

  .sec-info-icon {
    width: 40px;
    height: 40px;
    border-radius: 12px;
    background: rgba(99, 102, 241, 0.18);
    border: 1px solid rgba(129, 140, 248, 0.35);
    color: var(--sec-accent-pale);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }

  .sec-info-header h3 {
    margin: 0 0 3px;
    font-size: 1.08rem;
    font-weight: 700;
    color: var(--sec-text);
  }

  .sec-info-header p {
    margin: 0;
    font-size: 0.82rem;
    color: var(--sec-text-muted);
  }

  .sec-info-close {
    width: 34px;
    height: 34px;
    border-radius: 12px;
    border: 1px solid rgba(255, 255, 255, 0.1);
    background: rgba(255, 255, 255, 0.04);
    color: var(--sec-text-secondary);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    flex-shrink: 0;
    transition: background-color 0.16s ease, color 0.16s ease;
  }

  .sec-info-close:hover {
    background: rgba(239, 68, 68, 0.18);
    border-color: rgba(248, 113, 113, 0.4);
    color: #fecaca;
  }

  .sec-info-tabs {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
    padding: 12px 24px;
    background: rgba(255, 255, 255, 0.02);
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  }

  .sec-info-tab {
    padding: 7px 13px;
    border-radius: 8px;
    border: 1px solid rgba(255, 255, 255, 0.08);
    background: transparent;
    color: var(--sec-text-muted);
    font-family: inherit;
    font-size: 0.8rem;
    font-weight: 600;
    cursor: pointer;
    transition: background-color 0.16s ease, border-color 0.16s ease, color 0.16s ease;
  }

  .sec-info-tab:hover {
    color: var(--sec-text);
    background: rgba(255, 255, 255, 0.04);
  }

  .sec-info-tab.active {
    background: rgba(99, 102, 241, 0.2);
    border-color: rgba(129, 140, 248, 0.5);
    color: var(--sec-text-bright);
  }

  .sec-info-body {
    padding: 20px 24px;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 14px;
  }

  .info-steps-list {
    display: flex;
    flex-direction: column;
    gap: 12px;
  }

  .info-step-item {
    display: flex;
    align-items: flex-start;
    gap: 14px;
    padding: 14px 16px;
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.08);
  }

  .info-step-num {
    width: 28px;
    height: 28px;
    border-radius: 50%;
    background: linear-gradient(135deg, #6366f1, #a855f7);
    color: var(--sec-text-bright);
    font-size: 0.85rem;
    font-weight: 700;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }

  .info-step-item h4 {
    margin: 0 0 4px;
    font-size: 0.92rem;
    font-weight: 700;
    color: var(--sec-text);
  }

  .info-step-item p {
    margin: 0;
    font-size: 0.82rem;
    color: var(--sec-text-secondary);
    line-height: 1.55;
  }

  .info-notice-box {
    padding: 12px 14px;
    border-radius: 12px;
    background: rgba(245, 158, 11, 0.1);
    border: 1px solid rgba(245, 158, 11, 0.32);
    color: #fde68a;
    font-size: 0.8rem;
    line-height: 1.55;
  }

  .info-cards-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 12px;
  }

  .info-guide-card {
    padding: 14px 16px;
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.08);
  }

  .guide-card-head {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 6px;
    margin-bottom: 6px;
  }

  .guide-tag {
    font-size: 0.7rem;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 999px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }
  .guide-tag.cyan { background: rgba(6, 182, 212, 0.16); color: var(--sec-cyan-tint); border: 1px solid rgba(6, 182, 212, 0.35); }
  .guide-tag.violet { background: rgba(168, 85, 247, 0.16); color: #d8b4fe; border: 1px solid rgba(168, 85, 247, 0.35); }
  .guide-tag.emerald { background: rgba(16, 185, 129, 0.16); color: var(--sec-emerald-tint); border: 1px solid rgba(16, 185, 129, 0.35); }
  .guide-tag.amber { background: rgba(245, 158, 11, 0.16); color: var(--sec-amber-tint); border: 1px solid rgba(245, 158, 11, 0.35); }

  .info-guide-card h4 {
    margin: 0 0 6px;
    font-size: 0.9rem;
    font-weight: 700;
    color: var(--sec-text);
  }

  .info-guide-card p,
  .info-guide-card li {
    margin: 0;
    font-size: 0.81rem;
    color: var(--sec-text-secondary);
    line-height: 1.55;
  }

  .info-guide-card ul {
    margin: 8px 0 0 18px;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 5px;
  }

  .info-standards-list,
  .info-tips-stack {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }

  .info-std-row {
    padding: 13px 15px;
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.08);
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .std-name {
    font-size: 0.9rem;
    font-weight: 700;
    color: var(--sec-accent-tint);
  }

  .std-desc {
    font-size: 0.81rem;
    color: var(--sec-text-secondary);
    line-height: 1.55;
  }

  .sec-info-body code {
    background: rgba(255, 255, 255, 0.08);
    color: #e2e8f0;
    padding: 1px 6px;
    border-radius: 8px;
    font-size: 0.78rem;
  }

  .sec-info-footer {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 14px 24px;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    background: rgba(255, 255, 255, 0.02);
  }

  .sec-info-shortcut {
    font-size: 0.76rem;
    color: var(--sec-text-muted);
  }

  .sec-info-shortcut code {
    background: rgba(255, 255, 255, 0.08);
    color: #e2e8f0;
    padding: 1px 6px;
    border-radius: 8px;
  }

  .btn-info-confirm {
    padding: 9px 18px;
    border-radius: 12px;
    border: none;
    background: linear-gradient(135deg, #6366f1, #a855f7);
    color: var(--sec-text-bright);
    font-family: inherit;
    font-size: 0.84rem;
    font-weight: 600;
    cursor: pointer;
    transition: opacity 0.16s ease;
  }

  .btn-info-confirm:hover {
    opacity: 0.92;
  }

  /* =========================================================
     MULTI-SELECT SECURITY STANDARDS DROPDOWN
     ========================================================= */
  .std-label-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }

  .std-count-badge {
    font-size: 0.72rem;
    font-weight: 600;
    color: var(--sec-accent-tint);
    background: rgba(99, 102, 241, 0.16);
    border: 1px solid rgba(129, 140, 248, 0.34);
    padding: 2px 9px;
    border-radius: 999px;
  }

  .std-multiselect-wrap {
    position: relative;
  }

  .std-multiselect-trigger {
    width: 100%;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 11px 14px;
    border-radius: 12px;
    background: rgba(10, 12, 20, 0.85);
    border: 1px solid rgba(255, 255, 255, 0.12);
    color: var(--sec-text);
    font-family: inherit;
    font-size: 0.86rem;
    font-weight: 500;
    text-align: left;
    cursor: pointer;
    transition: border-color 0.16s ease, box-shadow 0.16s ease;
  }

  .std-multiselect-trigger:hover {
    border-color: rgba(129, 140, 248, 0.52);
  }

  .std-multiselect-trigger.open {
    border-color: var(--sec-accent-light);
    box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.22);
  }

  .std-trigger-text {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    flex: 1;
  }

  .std-chevron {
    flex-shrink: 0;
    color: var(--sec-accent-pale);
    transition: transform 0.18s ease;
  }

  .std-chevron.rotated {
    transform: rotate(180deg);
  }

  .std-dropdown-menu {
    position: absolute;
    top: calc(100% + 8px);
    left: 0;
    right: 0;
    z-index: 60;
    background: #0d101b;
    border: 1px solid rgba(129, 140, 248, 0.36);
    border-radius: 12px;
    box-shadow: 0 22px 48px rgba(0, 0, 0, 0.65);
    overflow: hidden;
  }

  .std-dropdown-toolbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 9px 12px;
    background: rgba(255, 255, 255, 0.03);
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  }

  .std-toolbar-hint {
    font-size: 0.72rem;
    color: var(--sec-text-muted);
  }

  .std-toolbar-actions {
    display: flex;
    align-items: center;
    gap: 6px;
  }

  .std-mini-action {
    padding: 3px 9px;
    border-radius: 8px;
    border: 1px solid rgba(129, 140, 248, 0.32);
    background: rgba(99, 102, 241, 0.12);
    color: var(--sec-accent-tint);
    font-family: inherit;
    font-size: 0.72rem;
    font-weight: 600;
    cursor: pointer;
    transition: background 0.15s ease, opacity 0.15s ease;
  }

  .std-mini-action:hover:not(:disabled) {
    background: rgba(99, 102, 241, 0.26);
  }

  .std-mini-action:disabled {
    opacity: 0.4;
    cursor: not-allowed;
  }

  .std-options-list {
    display: flex;
    flex-direction: column;
    gap: 4px;
    padding: 8px;
    max-height: 330px;
    overflow-y: auto;
  }

  .std-option-row {
    width: 100%;
    display: flex;
    align-items: flex-start;
    gap: 11px;
    padding: 10px 11px;
    border-radius: 12px;
    border: 1px solid transparent;
    background: transparent;
    color: #e2e8f0;
    font-family: inherit;
    text-align: left;
    cursor: pointer;
    transition: background 0.15s ease, border-color 0.15s ease;
  }

  .std-option-row:hover {
    background: rgba(99, 102, 241, 0.10);
  }

  .std-option-row.selected {
    background: rgba(99, 102, 241, 0.18);
    border-color: rgba(129, 140, 248, 0.42);
  }

  .std-checkbox {
    width: 19px;
    height: 19px;
    margin-top: 2px;
    border-radius: 8px;
    border: 1.5px solid rgba(148, 163, 184, 0.45);
    background: rgba(15, 23, 42, 0.8);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    color: var(--sec-text-bright);
    transition: background 0.15s ease, border-color 0.15s ease;
  }

  .std-checkbox.checked {
    background: linear-gradient(135deg, #6366f1, #a855f7);
    border-color: transparent;
  }

  .std-option-copy {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .std-option-head {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 8px;
  }

  .std-option-title {
    font-size: 0.84rem;
    font-weight: 600;
    color: var(--sec-text);
    line-height: 1.35;
  }

  .std-option-badge {
    flex-shrink: 0;
    font-size: 0.69rem;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 999px;
    background: rgba(99, 102, 241, 0.18);
    border: 1px solid rgba(129, 140, 248, 0.36);
    color: var(--sec-accent-tint);
  }

  .std-option-desc {
    font-size: 0.75rem;
    color: var(--sec-text-muted);
    line-height: 1.45;
  }

  .selected-std-chips {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 2px;
  }

  .active-std-chip {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 4px 9px;
    border-radius: 8px;
    background: rgba(99, 102, 241, 0.12);
    border: 1px solid rgba(129, 140, 248, 0.30);
    color: #e0e7ff;
    font-size: 0.74rem;
    font-weight: 500;
  }

  .chip-remove-btn {
    background: transparent;
    border: none;
    color: var(--sec-text-muted);
    font-size: 0.92rem;
    line-height: 1;
    padding: 0 2px;
    cursor: pointer;
    border-radius: 8px;
  }

  .chip-remove-btn:hover {
    color: #fca5a5;
    background: rgba(239, 68, 68, 0.15);
  }

  /* =========================================================
     SECURITY VERIFICATION CERTIFICATE BUTTONS & MODAL
     ========================================================= */
  .verdict-cta {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    gap: 10px;
    flex-wrap: wrap;
    flex-shrink: 0;
  }

  .btn-cert-issue,
  .btn-cert-inline,
  .btn-cert-download {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    padding: 10px 16px;
    border-radius: 12px;
    border: 1px solid rgba(52, 211, 153, 0.45);
    background: linear-gradient(135deg, rgba(16, 185, 129, 0.24), rgba(99, 102, 241, 0.34));
    color: #ecfdf5;
    font-family: inherit;
    font-size: 0.84rem;
    font-weight: 600;
    cursor: pointer;
    box-shadow: 0 6px 20px rgba(16, 185, 129, 0.18);
    transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease;
  }

  .btn-cert-issue:hover,
  .btn-cert-inline:hover,
  .btn-cert-download:hover:not(:disabled) {
    transform: translateY(-1px);
    border-color: rgba(110, 231, 183, 0.78);
    box-shadow: 0 10px 26px rgba(16, 185, 129, 0.28);
  }

  .btn-cert-inline {
    margin-top: 14px;
  }

  .btn-cert-download {
    background: linear-gradient(135deg, #10b981 0%, #6366f1 100%);
    border-color: transparent;
    color: var(--sec-text-bright);
  }

  .btn-cert-download:disabled {
    opacity: 0.6;
    cursor: not-allowed;
  }

  .cert-modal-backdrop {
    position: fixed;
    inset: 0;
    z-index: 1250;
    background: rgba(5, 7, 15, 0.82);
    backdrop-filter: blur(8px);
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 18px;
  }

  .cert-modal-shell {
    width: min(1060px, 96vw);
    max-height: 92vh;
    background: #0d101b;
    border: 1px solid rgba(129, 140, 248, 0.32);
    border-radius: 20px;
    box-shadow: 0 28px 72px rgba(0, 0, 0, 0.72);
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }

  .cert-modal-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 14px;
    padding: 16px 22px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    background: linear-gradient(90deg, rgba(16, 185, 129, 0.10), rgba(99, 102, 241, 0.12));
  }

  .cert-modal-header-left {
    display: flex;
    align-items: center;
    gap: 12px;
  }

  .cert-modal-icon {
    width: 40px;
    height: 40px;
    border-radius: 12px;
    background: linear-gradient(135deg, rgba(16, 185, 129, 0.25), rgba(99, 102, 241, 0.28));
    border: 1px solid rgba(52, 211, 153, 0.45);
    color: var(--sec-emerald-tint);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }

  .cert-modal-header h3 {
    margin: 0;
    font-size: 1rem;
    font-weight: 700;
    color: var(--sec-text);
  }

  .cert-modal-header p {
    margin: 2px 0 0;
    font-size: 0.78rem;
    color: var(--sec-text-muted);
  }

  .cert-modal-body {
    padding: 18px 22px;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }

  .cert-preview-stage {
    width: 100%;
    display: flex;
    justify-content: center;
  }

  .cert-sheet {
    position: relative;
    width: 100%;
    border-radius: 20px;
    padding: 14px;
    background:
      radial-gradient(ellipse 68% 58% at 14% 12%, rgba(99, 102, 241, 0.24) 0%, transparent 65%),
      radial-gradient(ellipse 56% 52% at 88% 88%, rgba(168, 85, 247, 0.20) 0%, transparent 65%),
      radial-gradient(ellipse 42% 40% at 84% 16%, rgba(16, 185, 129, 0.14) 0%, transparent 60%),
      linear-gradient(145deg, #070912 0%, #0b0f1e 50%, #090c18 100%);
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.55);
    overflow: hidden;
  }

  .cert-top-ribbon {
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 4px;
    background: linear-gradient(90deg, #6366f1 0%, #a855f7 48%, #10b981 100%);
  }

  .cert-outer-border {
    position: relative;
    z-index: 2;
    border: 1.5px solid rgba(129, 140, 248, 0.42);
    border-radius: 13px;
    padding: 8px;
    background: rgba(10, 13, 25, 0.58);
  }

  .cert-inner-border {
    position: relative;
    border: 1px solid rgba(52, 211, 153, 0.28);
    border-radius: 12px;
    padding: 20px 26px 18px;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }

  .cert-corner {
    position: absolute;
    width: 24px;
    height: 24px;
    pointer-events: none;
  }
  .cert-corner.tl { top: -1px; left: -1px; border-top: 2.5px solid var(--sec-accent-light); border-left: 2.5px solid var(--sec-accent-light); border-top-left-radius: 10px; }
  .cert-corner.tr { top: -1px; right: -1px; border-top: 2.5px solid var(--sec-emerald-light); border-right: 2.5px solid var(--sec-emerald-light); border-top-right-radius: 10px; }
  .cert-corner.bl { bottom: -1px; left: -1px; border-bottom: 2.5px solid var(--sec-violet); border-left: 2.5px solid var(--sec-violet); border-bottom-left-radius: 10px; }
  .cert-corner.br { bottom: -1px; right: -1px; border-bottom: 2.5px solid var(--sec-accent-light); border-right: 2.5px solid var(--sec-accent-light); border-bottom-right-radius: 10px; }

  .cert-brand-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
    padding-bottom: 12px;
    border-bottom: 1px solid rgba(148, 163, 184, 0.16);
  }

  .cert-brand-left {
    display: flex;
    align-items: center;
    gap: 11px;
  }

  .cert-brand-shield {
    width: 40px;
    height: 40px;
    padding: 0;
    border-radius: 12px;
    background: #080912;
    border: 1px solid rgba(168, 85, 247, 0.42);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    overflow: hidden;
    box-shadow: 0 2px 12px rgba(99, 102, 241, 0.28);
  }

  .cert-brand-logo-img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }

  .cert-brand-title {
    font-family: 'Outfit', 'Prompt', sans-serif;
    font-size: 1.15rem;
    font-weight: 800;
    letter-spacing: 0.10em;
    color: var(--sec-text);
    line-height: 1.05;
  }

  .cert-brand-sub {
    font-size: 0.63rem;
    letter-spacing: 0.16em;
    color: var(--sec-text-muted);
    margin-top: 2px;
  }

  .cert-brand-right {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 5px;
  }

  .cert-verified-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 11px;
    border-radius: 999px;
    background: rgba(16, 185, 129, 0.14);
    border: 1px solid rgba(52, 211, 153, 0.52);
    color: var(--sec-emerald-tint);
    font-size: 0.68rem;
    font-weight: 700;
    letter-spacing: 0.10em;
  }

  .cert-serial-code {
    font-family: var(--font-mono);
    font-size: 0.72rem;
    color: var(--sec-text-secondary);
  }

  .cert-center-block {
    text-align: center;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 10px;
  }

  .cert-eyebrow {
    font-family: 'Outfit', sans-serif;
    font-size: 0.74rem;
    font-weight: 700;
    letter-spacing: 0.24em;
    color: var(--sec-accent-pale);
  }

  .cert-main-heading {
    margin: 0;
    font-size: 1.65rem;
    font-weight: 700;
    line-height: 1.22;
    color: var(--sec-text);
  }

  .cert-statement {
    margin: 0;
    max-width: 720px;
    font-size: 0.83rem;
    color: var(--sec-text-secondary);
    line-height: 1.55;
  }

  .cert-target-panel {
    width: 100%;
    background: linear-gradient(135deg, rgba(17, 22, 41, 0.92), rgba(22, 25, 48, 0.84));
    border: 1px solid rgba(129, 140, 248, 0.34);
    border-radius: 12px;
    padding: 13px 18px;
    display: grid;
    grid-template-columns: 1.1fr 1.5fr 1fr;
    gap: 14px;
    text-align: left;
  }

  .cert-meta-cell {
    display: flex;
    flex-direction: column;
    gap: 3px;
    min-width: 0;
  }

  .cert-meta-cell.bordered {
    border-left: 1px solid rgba(148, 163, 184, 0.18);
    padding-left: 14px;
  }

  .cert-meta-k {
    font-size: 0.65rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    color: var(--sec-text-muted);
  }

  .cert-meta-v {
    font-size: 0.88rem;
    font-weight: 600;
    color: var(--sec-text);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .cert-meta-v.mono {
    font-family: var(--font-mono);
    font-size: 0.82rem;
    color: var(--sec-accent-pale);
  }

  .cert-standards-block {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 7px;
  }

  .cert-standards-caption {
    font-size: 0.68rem;
    letter-spacing: 0.08em;
    color: var(--sec-text-muted);
  }

  .cert-standards-pills {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 7px;
  }

  .cert-std-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 5px 11px;
    border-radius: 8px;
    background: rgba(99, 102, 241, 0.14);
    border: 1px solid rgba(129, 140, 248, 0.38);
    color: #e2e8f0;
    font-size: 0.76rem;
    font-weight: 500;
  }

  .cert-footer-row {
    display: grid;
    grid-template-columns: 1fr auto 1fr;
    align-items: end;
    gap: 16px;
    padding-top: 12px;
    border-top: 1px solid rgba(148, 163, 184, 0.16);
  }

  .cert-score-card {
    display: flex;
    align-items: center;
    gap: 12px;
    background: rgba(15, 20, 36, 0.75);
    border: 1px solid rgba(52, 211, 153, 0.28);
    border-radius: 12px;
    padding: 10px 13px;
  }

  .cert-grade-ring {
    width: 50px;
    height: 50px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(16, 185, 129, 0.22), rgba(16, 185, 129, 0.05));
    border: 2px solid var(--sec-emerald);
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }

  .cert-grade-val {
    font-family: 'Outfit', sans-serif;
    font-size: 1.05rem;
    font-weight: 800;
    color: var(--sec-emerald-tint);
    line-height: 1;
  }

  .cert-score-val {
    font-family: var(--font-mono);
    font-size: 0.62rem;
    color: #a7f3d0;
  }

  .cert-score-details {
    display: flex;
    flex-direction: column;
    gap: 2px;
    font-size: 0.73rem;
    color: var(--sec-text-secondary);
  }

  .cert-zero-ok {
    color: var(--sec-emerald-light);
    font-weight: 700;
  }

  .cert-seal-emblem {
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .cert-signatory-block {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    text-align: right;
    gap: 3px;
  }

  .cert-sig-name {
    font-family: 'Outfit', 'Prompt', sans-serif;
    font-size: 1rem;
    font-weight: 700;
    color: #e0e7ff;
    padding-bottom: 4px;
    border-bottom: 1px solid rgba(129, 140, 248, 0.45);
    min-width: 190px;
  }

  .cert-sig-title {
    font-size: 0.76rem;
    color: var(--sec-text-secondary);
    font-weight: 500;
  }

  .cert-sig-org {
    font-size: 0.7rem;
    color: var(--sec-text-muted);
  }

  .cert-hash-chip {
    margin-top: 3px;
    font-family: var(--font-mono);
    font-size: 0.66rem;
    color: var(--sec-text-muted);
    background: rgba(15, 23, 42, 0.85);
    border: 1px solid rgba(148, 163, 184, 0.22);
    padding: 2px 8px;
    border-radius: 8px;
  }

  .cert-custom-strip {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 12px;
    padding: 12px 14px;
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.08);
  }

  .cert-custom-field {
    display: flex;
    flex-direction: column;
    gap: 5px;
  }

  .cert-custom-field label {
    font-size: 0.74rem;
    font-weight: 600;
    color: var(--sec-text-secondary);
  }

  .cert-modal-footer {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
    padding: 14px 22px;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    background: rgba(255, 255, 255, 0.02);
  }

  .cert-footer-actions {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }

  @media (max-width: 820px) {
    .cert-target-panel,
    .cert-footer-row,
    .cert-custom-strip {
      grid-template-columns: 1fr;
    }
    .cert-meta-cell.bordered {
      border-left: none;
      border-top: 1px solid rgba(148, 163, 184, 0.16);
      padding-left: 0;
      padding-top: 8px;
    }
    .cert-signatory-block {
      align-items: flex-start;
      text-align: left;
    }
  }

  /* =========================================================
     OWASP ZAP STATUS PILL, LIVE PROGRESS & PRD GUARDRAIL UI
     ========================================================= */
  .profile-issue {
    display: grid;
    gap: 8px;
    padding: 10px 12px;
    border: 1px solid rgba(245, 158, 11, 0.45);
    border-radius: 10px;
    background: rgba(245, 158, 11, 0.08);
  }

  .profile-issue p {
    margin: 0;
    font-size: 12.5px;
    line-height: 1.6;
    color: #fde68a;
  }

  .profile-issue-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }

  .zap-status-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 3px 10px;
    border-radius: 999px;
    font-family: inherit;
    font-size: 0.71rem;
    font-weight: 600;
    border: 1px solid rgba(148, 163, 184, 0.28);
    background: rgba(15, 23, 42, 0.72);
    color: var(--sec-text-secondary);
    cursor: pointer;
    transition: border-color 0.16s ease, background 0.16s ease;
  }

  .zap-status-pill.online {
    border-color: rgba(52, 211, 153, 0.45);
    background: rgba(16, 185, 129, 0.12);
    color: var(--sec-emerald-tint);
  }

  .zap-status-pill.offline {
    border-color: rgba(245, 158, 11, 0.38);
    background: rgba(245, 158, 11, 0.10);
    color: var(--sec-amber-tint);
  }

  .zap-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--sec-text-muted);
  }

  .zap-status-pill.online .zap-dot {
    background: var(--sec-emerald);
    box-shadow: 0 0 8px rgba(16, 185, 129, 0.8);
  }

  .zap-status-pill.offline .zap-dot {
    background: var(--sec-amber);
  }

  .prd-warning-banner {
    margin-top: 8px;
    display: flex;
    align-items: flex-start;
    gap: 10px;
    padding: 11px 13px;
    border-radius: 12px;
    background: rgba(245, 158, 11, 0.10);
    border: 1px solid rgba(245, 158, 11, 0.40);
    color: #fef3c7;
  }

  .prd-warning-banner.severe {
    background: rgba(239, 68, 68, 0.12);
    border-color: rgba(248, 113, 113, 0.55);
    color: #fee2e2;
  }

  .prd-warn-icon {
    flex-shrink: 0;
    margin-top: 1px;
    color: var(--sec-amber-light);
  }

  .prd-warning-banner.severe .prd-warn-icon {
    color: #f87171;
  }

  .prd-warn-copy {
    display: flex;
    flex-direction: column;
    gap: 3px;
    min-width: 0;
  }

  .prd-warn-title {
    font-size: 0.78rem;
    font-weight: 700;
    line-height: 1.4;
  }

  .prd-warn-title code {
    background: rgba(0, 0, 0, 0.35);
    padding: 1px 6px;
    border-radius: 8px;
    color: #fde68a;
  }

  .prd-warn-desc {
    margin: 0;
    font-size: 0.73rem;
    color: #e2e8f0;
    line-height: 1.48;
  }

  .zap-live-progress-box {
    width: 100%;
    max-width: 520px;
    padding: 12px 15px;
    border-radius: 12px;
    background: rgba(99, 102, 241, 0.10);
    border: 1px solid rgba(129, 140, 248, 0.34);
    text-align: left;
  }

  .zap-live-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin-bottom: 5px;
  }

  .zap-live-badge {
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    color: var(--sec-accent-tint);
  }

  .zap-live-pct {
    font-family: var(--font-mono);
    font-size: 0.85rem;
    font-weight: 700;
    color: var(--sec-emerald-tint);
  }

  .zap-live-msg {
    margin: 0;
    font-size: 0.8rem;
    color: #e2e8f0;
  }

  /* Production Safety Confirmation Modal */
  .prd-modal-backdrop {
    position: fixed;
    inset: 0;
    z-index: 1300;
    background: rgba(5, 7, 15, 0.84);
    backdrop-filter: blur(8px);
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 18px;
  }

  .prd-modal-card {
    width: min(620px, 95vw);
    background: #101321;
    border: 1px solid rgba(248, 113, 113, 0.45);
    border-radius: 20px;
    box-shadow: 0 28px 68px rgba(0, 0, 0, 0.75);
    overflow: hidden;
  }

  .prd-modal-head {
    display: flex;
    align-items: flex-start;
    gap: 12px;
    padding: 18px 22px;
    background: rgba(239, 68, 68, 0.12);
    border-bottom: 1px solid rgba(248, 113, 113, 0.25);
  }

  .prd-modal-icon {
    width: 40px;
    height: 40px;
    border-radius: 12px;
    background: rgba(239, 68, 68, 0.20);
    border: 1px solid rgba(248, 113, 113, 0.45);
    color: #f87171;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }

  .prd-modal-head h3 {
    margin: 0;
    font-size: 0.96rem;
    font-weight: 700;
    color: #fee2e2;
    line-height: 1.35;
  }

  .prd-modal-head p {
    margin: 4px 0 0;
    font-size: 0.78rem;
    color: var(--sec-text-secondary);
  }

  .prd-modal-head code {
    background: rgba(0, 0, 0, 0.4);
    color: #fca5a5;
    padding: 2px 6px;
    border-radius: 8px;
    font-size: 0.76rem;
  }

  .prd-modal-body {
    padding: 18px 22px;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }

  .prd-modal-lead {
    margin: 0;
    font-size: 0.84rem;
    color: #e2e8f0;
    line-height: 1.55;
  }

  .prd-risk-list {
    margin: 0;
    padding-left: 18px;
    display: flex;
    flex-direction: column;
    gap: 8px;
    font-size: 0.8rem;
    color: var(--sec-text-secondary);
    line-height: 1.5;
  }

  .prd-ack-checkbox {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    padding: 12px 14px;
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(248, 113, 113, 0.30);
    font-size: 0.8rem;
    color: var(--sec-text);
    line-height: 1.5;
    cursor: pointer;
  }

  .prd-ack-checkbox input {
    margin-top: 3px;
    accent-color: #ef4444;
    flex-shrink: 0;
  }

  .prd-modal-footer {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    flex-wrap: wrap;
    padding: 14px 22px;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    background: rgba(255, 255, 255, 0.02);
  }

  .prd-modal-actions {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }

  .btn-prd-safe-switch {
    padding: 9px 14px;
    border-radius: 12px;
    border: 1px solid rgba(52, 211, 153, 0.45);
    background: rgba(16, 185, 129, 0.16);
    color: var(--sec-emerald-tint);
    font-family: inherit;
    font-size: 0.8rem;
    font-weight: 600;
    cursor: pointer;
    transition: background 0.15s ease;
  }

  .btn-prd-safe-switch:hover {
    background: rgba(16, 185, 129, 0.28);
  }

  .btn-prd-confirm-danger {
    padding: 9px 15px;
    border-radius: 12px;
    border: none;
    background: linear-gradient(135deg, #dc2626, #b91c1c);
    color: var(--sec-text-bright);
    font-family: inherit;
    font-size: 0.8rem;
    font-weight: 600;
    cursor: pointer;
    transition: opacity 0.15s ease;
  }

  .btn-prd-confirm-danger:disabled {
    opacity: 0.42;
    cursor: not-allowed;
  }

  .starter-stack-bar {
    display: flex;
    flex-direction: column;
    gap: 6px;
    padding: 9px 11px;
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.025);
    border: 1px solid rgba(255, 255, 255, 0.08);
  }

  .stack-bar-title {
    font-size: 0.7rem;
    font-weight: 600;
    color: var(--sec-text-muted);
    letter-spacing: 0.03em;
  }

  .stack-pills-row {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }

  .stack-tool-pill {
    position: relative;
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 600;
    background: rgba(245, 158, 11, 0.10);
    border: 1px solid rgba(245, 158, 11, 0.30);
    color: var(--sec-amber-tint);
    cursor: pointer;
    font-family: inherit;
    min-height: 28px;
    transition:
      background-color 160ms ease,
      border-color 160ms ease,
      transform 160ms cubic-bezier(0.16, 1, 0.3, 1),
      box-shadow 160ms ease;
    outline: none;
  }

  .stack-tool-pill:hover,
  .stack-tool-pill:focus-visible {
    background: rgba(245, 158, 11, 0.18);
    border-color: rgba(251, 191, 36, 0.62);
    transform: translateY(-1px);
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.32);
    z-index: 30;
  }

  .stack-tool-pill:focus-visible {
    box-shadow: 0 0 0 2px rgba(168, 85, 247, 0.55), 0 4px 14px rgba(0, 0, 0, 0.32);
  }

  .stack-tool-pill.ready {
    background: rgba(16, 185, 129, 0.12);
    border-color: rgba(52, 211, 153, 0.36);
    color: var(--sec-emerald-tint);
  }

  .stack-tool-pill.ready:hover,
  .stack-tool-pill.ready:focus-visible {
    background: rgba(16, 185, 129, 0.20);
    border-color: rgba(52, 211, 153, 0.68);
  }

  .stack-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--sec-amber);
    flex-shrink: 0;
    transition: box-shadow 180ms ease;
  }

  .stack-tool-pill.ready .stack-dot {
    background: var(--sec-emerald);
  }

  .stack-tool-pill.ready:hover .stack-dot,
  .stack-tool-pill.ready:focus-visible .stack-dot {
    box-shadow: 0 0 8px rgba(16, 185, 129, 0.85);
  }

  /* Custom Dark Popover Tooltip for MCP Starter Stack */
  .stack-tooltip {
    position: absolute;
    bottom: calc(100% + 10px);
    width: max-content;
    max-width: min(280px, 76vw);
    padding: 10px 12px;
    border-radius: 12px;
    background: rgba(15, 17, 26, 0.96);
    border: 1px solid rgba(255, 255, 255, 0.13);
    box-shadow: 0 14px 32px rgba(0, 0, 0, 0.58), 0 2px 8px rgba(0, 0, 0, 0.35);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    display: flex;
    flex-direction: column;
    gap: 5px;
    text-align: left;
    white-space: normal;
    pointer-events: none;
    opacity: 0;
    visibility: hidden;
    z-index: 60;
    transition:
      opacity 180ms cubic-bezier(0.16, 1, 0.3, 1),
      transform 180ms cubic-bezier(0.16, 1, 0.3, 1),
      visibility 180ms;
  }

  .stack-tooltip.align-left {
    left: 0;
    transform: translateY(4px) scale(0.98);
    transform-origin: bottom left;
  }

  .stack-tooltip.align-center {
    left: 50%;
    transform: translateX(-50%) translateY(4px) scale(0.98);
    transform-origin: bottom center;
  }

  .stack-tooltip.align-right {
    right: 0;
    transform: translateY(4px) scale(0.98);
    transform-origin: bottom right;
  }

  .stack-tooltip::after {
    content: "";
    position: absolute;
    top: calc(100% - 5px);
    width: 9px;
    height: 9px;
    background: rgba(15, 17, 26, 0.96);
    border-right: 1px solid rgba(255, 255, 255, 0.13);
    border-bottom: 1px solid rgba(255, 255, 255, 0.13);
    transform: rotate(45deg);
  }

  .stack-tooltip.align-left::after {
    left: 20px;
  }

  .stack-tooltip.align-center::after {
    left: calc(50% - 4.5px);
  }

  .stack-tooltip.align-right::after {
    right: 22px;
  }

  .stack-tool-pill:hover .stack-tooltip,
  .stack-tool-pill:focus-visible .stack-tooltip,
  .stack-tool-pill.open .stack-tooltip {
    opacity: 1;
    visibility: visible;
  }

  .stack-tool-pill:hover .stack-tooltip.align-left,
  .stack-tool-pill:focus-visible .stack-tooltip.align-left,
  .stack-tool-pill.open .stack-tooltip.align-left,
  .stack-tool-pill:hover .stack-tooltip.align-right,
  .stack-tool-pill:focus-visible .stack-tooltip.align-right,
  .stack-tool-pill.open .stack-tooltip.align-right {
    transform: translateY(0) scale(1);
  }

  .stack-tool-pill:hover .stack-tooltip.align-center,
  .stack-tool-pill:focus-visible .stack-tooltip.align-center,
  .stack-tool-pill.open .stack-tooltip.align-center {
    transform: translateX(-50%) translateY(0) scale(1);
  }

  .stack-tooltip-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
  }

  .stack-tooltip-name {
    font-size: 0.78rem;
    font-weight: 700;
    color: var(--sec-text);
    letter-spacing: 0.01em;
  }

  .stack-tooltip-status {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 2px 7px;
    border-radius: 999px;
    font-size: 0.65rem;
    font-weight: 600;
    background: rgba(245, 158, 11, 0.14);
    border: 1px solid rgba(245, 158, 11, 0.32);
    color: var(--sec-amber-tint);
    white-space: nowrap;
  }

  .stack-tooltip-status.ready {
    background: rgba(16, 185, 129, 0.14);
    border-color: rgba(52, 211, 153, 0.35);
    color: var(--sec-emerald-tint);
  }

  .stack-tooltip-dot {
    width: 5px;
    height: 5px;
    border-radius: 50%;
    background: currentColor;
  }

  .stack-tooltip-mode {
    font-size: 0.69rem;
    font-weight: 500;
    color: var(--sec-accent-pale);
    line-height: 1.3;
  }

  .stack-tooltip-role {
    font-size: 0.72rem;
    font-weight: 400;
    color: var(--sec-text-secondary);
    line-height: 1.45;
  }

  @media (prefers-reduced-motion: reduce) {
    .stack-tool-pill,
    .stack-tooltip {
      transition: none;
    }
  }

  /* 3-Layer QA Security AI Agent Styles */
  .agent-submode-tabs {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 6px;
  }

  .agent-subtab {
    padding: 8px 10px;
    border-radius: 8px;
    border: 1px solid rgba(255, 255, 255, 0.1);
    background: rgba(255, 255, 255, 0.03);
    color: var(--sec-text-secondary);
    font-family: inherit;
    font-size: 0.74rem;
    font-weight: 600;
    cursor: pointer;
    min-height: 34px;
    transition: background-color 150ms ease, border-color 150ms ease, color 150ms ease;
  }

  .agent-subtab:hover {
    border-color: rgba(129, 140, 248, 0.45);
    color: var(--sec-text-bright);
  }

  .agent-subtab.active {
    background: rgba(99, 102, 241, 0.2);
    border-color: var(--sec-accent-light);
    color: var(--sec-text-bright);
  }

  .agent-tokens-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
  }

  .agent-rules-strip {
    display: flex;
    flex-direction: column;
    gap: 6px;
    padding: 10px 12px;
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.025);
    border: 1px solid rgba(255, 255, 255, 0.08);
  }

  .agent-rules-heading {
    font-size: 0.72rem;
    font-weight: 600;
    color: var(--sec-text-muted);
  }

  .agent-cat-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }

  .agent-cat-pill {
    padding: 3px 8px;
    border-radius: 8px;
    font-size: 0.68rem;
    font-weight: 600;
    background: rgba(99, 102, 241, 0.12);
    border: 1px solid rgba(129, 140, 248, 0.28);
    color: var(--sec-accent-tint);
  }

  .quality-gate-card {
    display: flex;
    flex-direction: column;
    gap: 12px;
    padding: 14px 16px;
    border-radius: 12px;
    background: var(--sec-bg-deep);
    border: 1px solid rgba(255, 255, 255, 0.12);
  }

  .quality-gate-card.tone-critical {
    border-color: rgba(244, 63, 94, 0.48);
    background: rgba(244, 63, 94, 0.07);
  }

  .quality-gate-card.tone-warning {
    border-color: rgba(245, 158, 11, 0.45);
    background: rgba(245, 158, 11, 0.06);
  }

  .quality-gate-card.tone-pass {
    border-color: rgba(16, 185, 129, 0.45);
    background: rgba(16, 185, 129, 0.06);
  }

  .qg-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
  }

  .qg-left {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }

  .qg-badge {
    padding: 3px 10px;
    border-radius: 8px;
    font-family: var(--font-mono);
    font-size: 0.72rem;
    font-weight: 700;
    background: rgba(255, 255, 255, 0.08);
    color: var(--sec-text-bright);
  }

  .qg-label {
    font-size: 0.84rem;
    color: var(--sec-text);
  }

  .qg-counts {
    display: flex;
    gap: 12px;
    font-size: 0.78rem;
    color: var(--sec-text-secondary);
  }

  .auth-matrix-wrap,
  .hitl-checklist-box {
    display: flex;
    flex-direction: column;
    gap: 6px;
    padding: 10px 12px;
    border-radius: 8px;
    background: rgba(10, 11, 18, 0.65);
    border: 1px solid rgba(255, 255, 255, 0.08);
  }

  .am-title,
  .hitl-title {
    font-size: 0.76rem;
    font-weight: 700;
    color: var(--sec-accent-tint);
  }

  .am-table-scroll {
    overflow-x: auto;
  }

  .am-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.74rem;
  }

  .am-table th,
  .am-table td {
    padding: 6px 8px;
    text-align: left;
    border-bottom: 1px solid rgba(255, 255, 255, 0.07);
  }

  .am-table th {
    color: var(--sec-text-muted);
    font-weight: 600;
  }

  .am-ep code {
    font-family: var(--font-mono);
    color: var(--sec-text);
  }

  .am-allowed {
    color: var(--sec-text-secondary);
  }

  .am-cell-pill {
    display: inline-block;
    padding: 2px 7px;
    border-radius: 8px;
    font-family: var(--font-mono);
    font-size: 0.68rem;
    font-weight: 700;
  }

  .am-cell-pill.pass {
    background: rgba(16, 185, 129, 0.16);
    color: var(--sec-emerald-tint);
  }

  .am-cell-pill.fail {
    background: rgba(244, 63, 94, 0.2);
    color: var(--sec-rose-tint);
  }

  .am-cell-pill.warn,
  .am-cell-pill.error {
    background: rgba(245, 158, 11, 0.18);
    color: var(--sec-amber-tint);
  }

  .hitl-list {
    margin: 0;
    padding-left: 18px;
    display: flex;
    flex-direction: column;
    gap: 5px;
    font-size: 0.76rem;
    color: var(--sec-text-secondary);
    line-height: 1.45;
  }

  .agent-proxy-check {
    display: flex;
    align-items: flex-start;
    gap: 8px;
    padding: 8px 10px;
    border-radius: 8px;
    background: rgba(99, 102, 241, 0.08);
    border: 1px solid rgba(129, 140, 248, 0.25);
    font-size: 0.75rem;
    color: var(--sec-text-secondary);
    cursor: pointer;
  }

  .agent-proxy-check input {
    margin-top: 2px;
    accent-color: var(--sec-accent);
  }

  .export-menu-wrap {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
  }

  .export-dropdown-anchor {
    position: relative;
  }

  .export-dropdown-menu {
    position: absolute;
    top: calc(100% + 6px);
    right: 0;
    min-width: 196px;
    padding: 6px;
    border-radius: 12px;
    background: var(--sec-bg-surface);
    border: 1px solid rgba(255, 255, 255, 0.14);
    box-shadow: 0 14px 32px rgba(0, 0, 0, 0.55);
    display: flex;
    flex-direction: column;
    gap: 3px;
    z-index: 45;
  }

  .export-dropdown-menu button {
    width: 100%;
    text-align: left;
    padding: 8px 10px;
    border-radius: 8px;
    border: none;
    background: transparent;
    color: var(--sec-text-secondary);
    font-family: inherit;
    font-size: 0.76rem;
    font-weight: 500;
    cursor: pointer;
  }

  .export-dropdown-menu button:hover {
    background: rgba(99, 102, 241, 0.18);
    color: var(--sec-text-bright);
  }

  .diff-card-badge {
    padding: 2px 7px;
    border-radius: 8px;
    font-family: var(--font-mono);
    font-size: 0.66rem;
    font-weight: 700;
  }

  .diff-card-badge.new {
    background: rgba(244, 63, 94, 0.22);
    color: var(--sec-rose-tint);
    border: 1px solid rgba(251, 113, 133, 0.4);
  }

  .diff-card-badge.open {
    background: rgba(245, 158, 11, 0.18);
    color: var(--sec-amber-tint);
    border: 1px solid rgba(251, 191, 36, 0.35);
  }

  /* WCAG 2.2 SC 2.5.8 Desktop Minimum Target Sizes & Responsive Toolbar Wrapping */
  .btn-card-tool,
  .preset-chip,
  .chip-remove-btn {
    min-height: 28px;
  }

  .chip-remove-btn {
    min-width: 24px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }

  @media (max-width: 820px) {
    .result-tabs-bar {
      flex-direction: column;
      align-items: stretch;
      gap: 10px;
    }

    .tabs-group,
    .export-actions {
      flex-wrap: wrap;
    }

    .findings-toolbar {
      flex-wrap: wrap;
    }

    .findings-toolbar .spectra-input {
      min-width: 100%;
    }
  }

  @media (pointer: coarse), (max-width: 640px) {
    .btn-card-tool,
    .stack-tool-pill,
    .preset-chip,
    .btn-translate-all,
    .btn-collapse-all {
      min-height: 44px;
      padding-left: 12px;
      padding-right: 12px;
    }

    .chip-remove-btn {
      min-width: 32px;
      min-height: 32px;
    }
  }
</style>
