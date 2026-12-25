/** One call to QA Performance's API. Throws an Error whose message can be shown to the user. */
export async function perfApi(projectId, path = '', method = 'GET', body) {
  let res;
  try {
    res = await fetch(`/api/projects/${projectId}/performance${path}`, {
      method,
      ...(body === undefined ? {} : { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
    });
  } catch {
    throw new Error('เชื่อมต่อระบบไม่ได้ กรุณาตรวจสอบอินเทอร์เน็ตแล้วลองใหม่');
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw Object.assign(new Error(data.error || `ระบบตอบผิดพลาด (HTTP ${res.status})`), { status: res.status, data });
  return data;
}

export const TEST_TYPES = {
  smoke: ['เช็กเบื้องต้น', 'ผู้ใช้น้อย เวลาสั้น ดูว่าระบบตอบได้'],
  load: ['โหลดปกติ', 'จำนวนผู้ใช้ตามที่คาดไว้'],
  stress: ['หาจุดที่รับไม่ไหว', 'เพิ่มผู้ใช้เป็น 4 ขั้นจนถึงค่าสูงสุด'],
  spike: ['คนเข้าพร้อมกันทันที', 'จากคนน้อยพุ่งขึ้นทันที แล้วกลับมาปกติ'],
  soak: ['ใช้งานต่อเนื่องนาน', 'โหลดคงที่เป็นเวลานาน ดูว่าช้าลงหรือไม่']
};

export const METRICS = {
  http_req_duration_p95: ['เวลาตอบสนอง p95', 'ms'],
  http_req_duration_p99: ['เวลาตอบสนอง p99', 'ms'],
  http_req_duration_avg: ['เวลาตอบสนองเฉลี่ย', 'ms'],
  http_req_duration_med: ['เวลาตอบสนองค่ากลาง', 'ms'],
  http_req_duration_max: ['เวลาตอบสนองสูงสุด', 'ms'],
  http_req_failed: ['คำขอที่ล้มเหลว', '%'],
  http_req_status_200: ['คำขอที่ได้ Status 200', '%']
};

export const OPERATORS = { '<=': 'ไม่เกิน', '<': 'น้อยกว่า', '>=': 'อย่างน้อย', '>': 'มากกว่า' };

/** [label, tone] of a run or of the last run of a menu. */
export function verdictOf(run) {
  if (!run || !run.status) return ['ยังไม่เคยรัน', 'none'];
  if (run.status === 'running') return ['กำลังรัน', 'live'];
  if (run.verdict === 'passed') return ['✓ ผ่าน', 'good'];
  if (run.verdict === 'failed') return ['✕ ไม่ผ่าน', 'bad'];
  if (run.verdict === 'no_criteria') return ['ไม่ได้ตั้งเกณฑ์', 'none'];
  return { stopped: ['หยุดกลางคัน', 'warn'], interrupted: ['ถูกตัดระหว่างรัน', 'warn'] }[run.status] || ['⚠ รันไม่สำเร็จ', 'warn'];
}

export const num = (v, digits = 0) => (v === null || v === undefined ? '–' : Number(v).toLocaleString('th-TH', { maximumFractionDigits: digits }));
export const ms = (v) => (v === null || v === undefined ? '–' : v >= 10000 ? `${num(v / 1000, 1)} วิ` : `${num(v, v < 10 ? 1 : 0)} ms`);
export const when = (v) => (v ? new Date(v).toLocaleString('th-TH', { dateStyle: 'medium', timeStyle: 'short' }) : '–');
export const totalSeconds = (c) => Number(c.ramp_up || 0) + Number(c.duration || 0) + Number(c.ramp_down || 0);

export function download(name, text, type = 'text/javascript') {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = Object.assign(document.createElement('a'), { href: url, download: name });
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

/** Rows of a CSV file or of cells copied from a spreadsheet; the first line holds the column names. */
export function parseCsv(text) {
  const src = text.replace(/^\uFEFF/, '');
  const sep = src.split('\n')[0].includes('\t') ? '\t' : ',';
  const table = [[]];
  let cell = '', quoted = false;
  const push = () => { table[table.length - 1].push(cell); cell = ''; };
  for (let i = 0; i < src.length; i++) {
    const c = src[i];
    if (quoted) {
      if (c === '"' && src[i + 1] === '"') { cell += '"'; i++; }
      else if (c === '"') quoted = false;
      else cell += c;
    } else if (c === '"' && cell === '') quoted = true;
    else if (c === sep) push();
    else if (c === '\n') { push(); table.push([]); }
    else if (c !== '\r') cell += c;
  }
  push();
  const [head, ...rows] = table.filter((r) => r.some((v) => v.trim() !== ''));
  if (!head || rows.length === 0) throw new Error('ไฟล์ต้องมีบรรทัดแรกเป็นชื่อคอลัมน์ และมีข้อมูลอย่างน้อย 1 แถว');
  const columns = head.map((h) => h.trim());
  return { columns, rows: rows.map((r) => Object.fromEntries(columns.map((c, i) => [c, (r[i] ?? '').trim()]))) };
}
