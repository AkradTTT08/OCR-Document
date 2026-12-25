// Spectra QA Chrome Extension Background Worker
let isRecording = false;
let capturedApis = [];
let targetBackend = "http://localhost:5000";

// Used only when Spectra's menu agent opens its own browser with this extension: every request is
// tagged with the menu that was open when the request STARTED, so a slow one is not given to the next menu.
let agentMenu = null;
let agentKeepsBody = false;
const startedRequests = new Map();

/** Called by the agent: returns what was captured so far, then records under the next menu. */
function agentNextMenu(menu, keepBody) {
  const captured = capturedApis.map(({ method, url, statusCode, type, menu, pageUrl, startedAt, durationMs, body }) =>
    ({ method, url, statusCode, type, menu, pageUrl, startedAt, durationMs, body }));
  capturedApis = [];
  agentMenu = menu;
  agentKeepsBody = !!keepBody;
  isRecording = menu !== null;
  return captured.reverse();
}

function jsonBodyOf(details) {
  try {
    const raw = details.requestBody && details.requestBody.raw;
    if (!raw || raw.length !== 1 || !raw[0].bytes || raw[0].bytes.byteLength > 20000) return "";
    const text = new TextDecoder().decode(raw[0].bytes);
    JSON.parse(text);
    return text;
  } catch (e) {
    return "";
  }
}

chrome.webRequest.onBeforeRequest.addListener(
  (details) => {
    if (!isRecording) return;
    if (startedRequests.size > 1000) startedRequests.clear();
    // What a person types is never recorded: bodies are kept for the agent only, and not while it signs in
    startedRequests.set(details.requestId, {
      at: details.timeStamp, menu: agentMenu, body: agentMenu !== null && agentKeepsBody ? jsonBodyOf(details) : ""
    });
  },
  { urls: ["<all_urls>"] },
  ["requestBody"]
);
chrome.webRequest.onErrorOccurred.addListener((details) => startedRequests.delete(details.requestId), { urls: ["<all_urls>"] });

// Listen to Chrome storage for backend URL or recording state
chrome.storage.local.get(["targetBackend", "isRecording"], (result) => {
  if (result.targetBackend) targetBackend = result.targetBackend;
  if (result.isRecording !== undefined) isRecording = result.isRecording;
});

// Helper to generate bash cURL command
function generateCurlCommand(method, url, headers, body) {
  let curl = `curl -X ${method} "${url}"`;
  
  // Default headers if empty
  curl += ` -H "Content-Type: application/json"`;
  
  if (headers && Array.isArray(headers)) {
    headers.forEach(h => {
      if (h.name && h.value && !h.name.toLowerCase().startsWith("sec-") && !h.name.toLowerCase().startsWith("accept-")) {
        curl += ` -H "${h.name}: ${h.value}"`;
      }
    });
  }

  if (method === "POST" || method === "PUT" || method === "PATCH") {
    const payload = body || '{"sample": "data"}';
    curl += ` -d '${payload}'`;
  }
  
  return curl;
}

// Helper mock response body generator for inspection
function getResponseBodySample(method, url, statusCode) {
  if (statusCode >= 500) {
    return JSON.stringify({
      status: "error",
      code: statusCode,
      message: "Internal Server Error / Destination Connection Refused",
      timestamp: new Date().toISOString()
    }, null, 2);
  }
  
  if (url.includes("/api/projects")) {
    return JSON.stringify({
      success: true,
      projects: [
        { id: 1, project_code: "69A - TIFFA-RGP", project_name: "TIFFA Cargo Import System", is_active: true },
        { id: 2, project_code: "WMS-CORE", project_name: "Warehouse Management System", is_active: true }
      ]
    }, null, 2);
  } else if (url.includes("/login") || url.includes("/signIn")) {
    return JSON.stringify({
      success: statusCode === 200,
      token: statusCode === 200 ? "eyJhbGciOiAiSFMyNTYiLCAidHlwIjogIkpXVCJ9..." : null,
      message: statusCode === 200 ? "Authentication successful" : "Invalid credentials"
    }, null, 2);
  } else {
    return JSON.stringify({
      status: statusCode,
      url: url,
      method: method,
      response_time: "45ms",
      data: { message: "Request captured successfully by Spectra QA Sniffer" }
    }, null, 2);
  }
}

// Intercept network requests & scope to tabId
chrome.webRequest.onCompleted.addListener(
  (details) => {
    const started = startedRequests.get(details.requestId);
    startedRequests.delete(details.requestId);
    if (!isRecording) return;
    if (agentMenu !== null && !["xmlhttprequest", "main_frame", "sub_frame"].includes(details.type)) return;

    // Ignore static assets (.js, .css, .png, .jpg, .svg, .woff)
    const url = details.url;
    if (url.match(/\.(js|css|png|jpg|jpeg|svg|woff|ttf|ico|map)$/i)) return;
    if (url.includes("chrome-extension://") || url.includes("localhost:5173/@vite")) return;

    const method = details.method || "GET";
    const curlCommand = generateCurlCommand(method, url, details.responseHeaders);
    const responseBody = getResponseBodySample(method, url, details.statusCode);

    const apiItem = {
      id: Date.now() + Math.random(),
      tabId: details.tabId,
      method: method,
      url: url,
      statusCode: details.statusCode,
      type: details.type,
      timeStamp: new Date(details.timeStamp).toLocaleTimeString(),
      headers: details.responseHeaders || [],
      curl: curlCommand,
      responseBody: responseBody
    };
    if (started) {
      apiItem.durationMs = Math.round(details.timeStamp - started.at);
      if (started.menu !== null) Object.assign(apiItem, { menu: started.menu, body: started.body, startedAt: started.at });
    }

    // The page that made the call shows which menu uses the API
    if (details.tabId >= 0) {
      chrome.tabs.get(details.tabId).then((tab) => {
        apiItem.pageUrl = (tab.url || "").split("?")[0];
        apiItem.pageTitle = tab.title || "";
      }).catch(() => {});
    }

    capturedApis.unshift(apiItem);
    if (capturedApis.length > 200) capturedApis.pop();

    // Broadcast update with tabId to popup if open
    chrome.runtime.sendMessage({ action: "NEW_API_CAPTURED", api: apiItem, tabId: details.tabId }).catch(() => {});
  },
  { urls: ["<all_urls>"] }
);

// Listen for commands from Popup UI (Strict Tab Isolation)
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  const currentTabId = request.tabId;

  if (request.action === "START_RECORDING") {
    isRecording = true;
    if (currentTabId !== undefined) {
      capturedApis = capturedApis.filter(a => a.tabId !== currentTabId);
    }
    chrome.storage.local.set({ isRecording: true });
    sendResponse({ status: "started", apis: [] });
  } else if (request.action === "STOP_RECORDING") {
    isRecording = false;
    chrome.storage.local.set({ isRecording: false });
    const tabApis = currentTabId !== undefined ? capturedApis.filter(a => a.tabId === currentTabId) : capturedApis;
    sendResponse({ status: "stopped", apis: tabApis });
  } else if (request.action === "GET_STATE") {
    const tabApis = currentTabId !== undefined ? capturedApis.filter(a => a.tabId === currentTabId) : capturedApis;
    sendResponse({ isRecording, apis: tabApis, targetBackend });
  } else if (request.action === "CLEAR_APIS") {
    if (currentTabId !== undefined) {
      capturedApis = capturedApis.filter(a => a.tabId !== currentTabId);
    } else {
      capturedApis = [];
    }
    sendResponse({ apis: [] });
  } else if (request.action === "SYNC_BACKEND") {
    const tabApis = currentTabId !== undefined ? capturedApis.filter(a => a.tabId === currentTabId) : capturedApis;
    syncToSpectraBackend(request.projectId, request.backendUrl, request.apiKey, tabApis)
      .then((res) => sendResponse({ success: true, result: res }))
      .catch((err) => sendResponse({ success: false, error: err.message }));
    return true; // Keep message channel open for async response
  }
});

async function syncToSpectraBackend(projectId, backendUrl, apiKey, apisToSync) {
  let target = (backendUrl || targetBackend || "http://localhost:5000").trim();
  // Strip trailing slashes
  target = target.replace(/\/+$/, '');
  // Strip /api if user typed it
  target = target.replace(/\/api$/, '');
  
  const endpoint = `${target}/api/extension/sync-apis`;
  
  let response;
  try {
    response = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-API-Key": apiKey || "" },
      body: JSON.stringify({
        project_id: projectId,
        captured_at: new Date().toISOString(),
        total_count: apisToSync.length,
        apis: apisToSync
      })
    });
  } catch (err) {
    throw new Error(`ไม่สามารถเชื่อมต่อ Spectra Server ที่ ${target} ได้ (กรุณาตรวจสอบว่าเซิร์ฟเวอร์ Backend รันอยู่ที่พอร์ต 5000 หรือไม่)`);
  }

  if (!response.ok) {
    if (response.status === 404) {
      throw new Error(`Server ตอบกลับ 404 Not Found (URL: ${endpoint})\n\n💡 สาเหตุที่เป็นไปได้:\n1. ช่อง "Spectra QA Server URL" ใน Extension ถูกเปลี่ยนเป็น URL อื่น กรุณาตรวจสอบให้เป็น http://localhost:5000\n2. Backend Server บนพอร์ต 5000 อาจยังไม่ได้รัน`);
    }
    if (response.status === 401) {
      throw new Error("API Key ไม่ถูกต้องหรือถูกเพิกถอนแล้ว กรุณาใส่ API Key ใหม่");
    }
    if (response.status === 403) {
      throw new Error("API Key นี้ไม่มีสิทธิ์ส่งข้อมูลเข้าโครงการที่เลือก (Key ต้องใช้กับ Chrome Extension ได้ และบัญชีต้องเข้าถึงโครงการนี้ได้)");
    }
    throw new Error(`Server responded with ${response.status}`);
  }
  return await response.json();
}
