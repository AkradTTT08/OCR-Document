"""QA Performance: one test's settings -> a k6 script. The only place where k6 scripts are written.

The settings are plain data (which APIs, how much load, pass rules, test data). Users never send script
code to the server, so a run can only do what this template does.
"""
from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, List, Tuple
from urllib.parse import urlsplit

METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")
WRITE_METHODS = ("POST", "PUT", "PATCH", "DELETE")
TEST_TYPES = ("smoke", "load", "stress", "spike", "soak")
MAX_STEPS, MAX_ROWS, MAX_COLUMNS = 30, 1000, 30
# Shorter than k6's 30 s graceful stop: a hung request is then recorded as failed instead of being dropped.
REQUEST_TIMEOUT = "25s"

DURATION_STATS = {"http_req_duration_p95": "p(95)", "http_req_duration_p99": "p(99)", "http_req_duration_avg": "avg",
                  "http_req_duration_med": "med", "http_req_duration_max": "max"}
RATE_METRICS = {"http_req_status_200": "status_200", "http_req_failed": "http_req_failed"}
OPERATORS = (">=", ">", "<=", "<", "==")

_COLUMN_RE = re.compile(r"^[A-Za-z_]\w{0,59}$", re.A)
_VAR_RE = re.compile(r"\{\{\s*([A-Za-z_]\w*)\s*\}\}", re.A)
_PATH_VAR_RE = re.compile(r"(?<!\{)\{([A-Za-z_][\w-]*)\}(?!\})|(?<=/):([A-Za-z_]\w*)", re.A)
_HEADER_RE = re.compile(r"^[A-Za-z0-9!#$%&'*+.^_`|~-]{1,80}$")
# A token belongs in the run form, where it is used once and never stored.
SECRET_HEADERS = {"authorization", "cookie", "proxy-authorization", "x-api-key", "x-auth-token", "x-access-token"}


class ConfigError(ValueError):
    """Settings that cannot make a usable script (Thai message for the user)."""


def _limit(name: str, default: int) -> int:
    try:
        return max(1, int(os.environ.get(name) or default))
    except ValueError:
        return default


def limits() -> Dict[str, int]:
    return {"max_vus": _limit("SPECTRA_PERF_MAX_VUS", 200), "max_seconds": _limit("SPECTRA_PERF_MAX_SECONDS", 1800),
            "max_rows": MAX_ROWS, "max_steps": MAX_STEPS}


def normalize_base_url(value: Any) -> str:
    """http(s) address without a trailing slash, query or login; '' when it is not usable."""
    raw = str(value or "").strip()
    try:
        u = urlsplit(raw)
        if u.scheme.lower() not in ("http", "https") or not u.hostname or u.username or u.password:
            return ""
        port = f":{u.port}" if u.port else ""
    except ValueError:
        return ""
    host = f"[{u.hostname}]" if ":" in u.hostname else u.hostname
    return f"{u.scheme.lower()}://{host}{port}{u.path}".rstrip("/")


def path_with_variables(path: Any) -> str:
    """'/users/{id}' and '/users/:id' -> '/users/{{id}}': filled from the test data."""
    p = str(path or "").strip()
    p = p if p.startswith("/") else f"/{p}"
    return _PATH_VAR_RE.sub(lambda m: "{{%s}}" % (m.group(1) or m.group(2)).replace("-", "_"), p)


def variables_of(steps: List[dict]) -> List[str]:
    found: List[str] = []
    for s in steps:
        for text in (s.get("path"), s.get("body"), *(s.get("headers") or {}).values()):
            for name in _VAR_RE.findall(str(text or "")):
                if name not in found:
                    found.append(name)
    return found


def _whole(value: Any, low: int, message: str) -> int:
    try:
        if isinstance(value, bool) or float(value) != int(float(value)) or int(float(value)) < low:
            raise ValueError
        return int(float(value))
    except (TypeError, ValueError, OverflowError):
        raise ConfigError(message) from None


def clean_steps(raw: Any, draft: bool = False) -> List[dict]:
    steps = []
    for s in raw if isinstance(raw, list) else []:
        if not isinstance(s, dict):
            continue
        method = str(s.get("method") or "GET").strip().upper()
        if method not in METHODS:
            raise ConfigError(f"ไม่รองรับ HTTP method {method[:20]}")
        path = path_with_variables(s.get("path"))
        if len(path) > 2000 or re.search(r"[\s\\]", _VAR_RE.sub("", path)) or path.startswith("//"):
            raise ConfigError(f"path ของ API ไม่ถูกต้อง: {path[:80]}")
        headers = {}
        for k, v in (s.get("headers") if isinstance(s.get("headers"), dict) else {}).items():
            k, v = str(k).strip(), str(v)
            if k.lower() in SECRET_HEADERS:
                continue
            if not _HEADER_RE.match(k) or re.search(r"[\r\n]", v):
                raise ConfigError(f"Header ไม่ถูกต้อง: {k[:40]}")
            headers[k] = v[:2000]
        body = s.get("body")
        body = json.dumps(body, ensure_ascii=False) if isinstance(body, (dict, list)) else str(body or "")
        if len(body) > 100_000:
            raise ConfigError("Body ของ API ใหญ่เกิน 100,000 ตัวอักษร")
        expected = sorted({int(c) for c in (s.get("expected_status") or []) if str(c).isdigit() and 100 <= int(c) <= 599})
        steps.append({"method": method, "path": path, "name": re.sub(r"\s+", " ", str(s.get("name") or path)).strip()[:200],
                      "headers": headers, "body": body if method in WRITE_METHODS else "", "expected_status": expected,
                      **({"body_guess": True} if s.get("body_guess") and body else {})})
    if not steps and not draft:
        raise ConfigError("กรุณาเลือก API อย่างน้อย 1 เส้น")
    if len(steps) > MAX_STEPS:
        raise ConfigError(f"เลือก API ได้ไม่เกิน {MAX_STEPS} เส้นต่อ 1 การทดสอบ")
    return steps


def clean_dataset(raw: Any) -> Dict[str, Any]:
    raw = raw if isinstance(raw, dict) else {}
    columns = [str(c) for c in raw.get("columns") or []]
    rows = raw.get("rows") or []
    if len(columns) > MAX_COLUMNS or len(set(columns)) != len(columns) or not all(_COLUMN_RE.match(c) for c in columns):
        raise ConfigError(f"ชื่อคอลัมน์ข้อมูลทดสอบต้องเป็น a-z, 0-9 หรือ _ ไม่ซ้ำกัน และไม่เกิน {MAX_COLUMNS} คอลัมน์")
    if not isinstance(rows, list) or len(rows) > MAX_ROWS:
        raise ConfigError(f"ข้อมูลทดสอบได้ไม่เกิน {MAX_ROWS:,} แถว")
    return {"columns": columns,
            "rows": [{c: str("" if r.get(c) is None else r.get(c))[:2000] for c in columns} for r in rows if isinstance(r, dict)],
            "fields": [f for f in raw.get("fields") or [] if isinstance(f, dict)][:MAX_COLUMNS]}


def clean_config(raw: Any, draft: bool = False) -> Dict[str, Any]:
    """Validated settings, or ConfigError with the first problem. A draft may still miss its site and APIs."""
    raw = raw if isinstance(raw, dict) else {}
    base_url = normalize_base_url(raw.get("base_url"))
    if not base_url and not draft:
        raise ConfigError("กรุณาระบุที่อยู่เว็บเป้าหมายที่ขึ้นต้นด้วย http:// หรือ https://")
    cap = limits()
    vus = _whole(raw.get("vus"), 1, "จำนวนผู้ใช้พร้อมกัน (VUs) ต้องเป็นจำนวนเต็มตั้งแต่ 1 ขึ้นไป")
    duration = _whole(raw.get("duration"), 1, "ระยะเวลาทดสอบต้องเป็นจำนวนเต็มตั้งแต่ 1 วินาทีขึ้นไป")
    ramp_up = _whole(raw.get("ramp_up", 0), 0, "Ramp-up ต้องเป็นจำนวนเต็มตั้งแต่ 0 วินาทีขึ้นไป")
    ramp_down = _whole(raw.get("ramp_down", 0), 0, "Ramp-down ต้องเป็นจำนวนเต็มตั้งแต่ 0 วินาทีขึ้นไป")
    if vus > cap["max_vus"]:
        raise ConfigError(f"ระบบจำกัดไว้ไม่เกิน {cap['max_vus']} VUs")
    if ramp_up + duration + ramp_down > cap["max_seconds"]:
        raise ConfigError(f"ระบบจำกัดเวลารวมไว้ไม่เกิน {cap['max_seconds']} วินาที")
    rules = []
    for t in raw.get("thresholds") or []:
        if not isinstance(t, dict) or t.get("enabled") is False:
            continue
        metric, op = t.get("metric"), t.get("operator")
        if metric not in RATE_METRICS and metric not in DURATION_STATS or op not in OPERATORS:
            raise ConfigError("เกณฑ์ผ่าน/ไม่ผ่านไม่ถูกต้อง")
        try:
            value = float(t.get("value"))
            if isinstance(t.get("value"), bool) or not 0 <= value < 1e9:
                raise ValueError
        except (TypeError, ValueError):
            raise ConfigError("กรุณากรอกค่าเป้าหมายของเกณฑ์ที่เปิดใช้ให้ครบ") from None
        if metric in RATE_METRICS and value > 100:
            raise ConfigError("ค่าเป้าหมายที่เป็น % ต้องไม่เกิน 100")
        rules.append({"metric": metric, "operator": op, "value": value, "source": str(t.get("source") or "")[:20]})
    kind = raw.get("test_type") if raw.get("test_type") in TEST_TYPES else "load"
    return {"base_url": base_url, "test_type": kind, "vus": vus, "duration": duration, "ramp_up": ramp_up,
            "ramp_down": ramp_down, "steps": clean_steps(raw.get("steps"), draft), "thresholds": rules}


def stages(cfg: dict) -> List[Tuple[int, int]]:
    """(seconds, users) for the test type; always ramp_up + duration + ramp_down seconds in total."""
    vus, dur, up, down = cfg["vus"], cfg["duration"], cfg["ramp_up"], cfg["ramp_down"]
    if cfg["test_type"] == "stress" and dur >= 4 and vus >= 4:  # climb in four steps to find where it breaks
        part = dur // 4
        middle = [(part, max(1, vus * n // 4)) for n in (1, 2, 3)] + [(dur - part * 3, vus)]
        return [(up, middle[0][1]), *middle, (down, 0)]
    if cfg["test_type"] == "spike" and dur >= 5 and vus >= 2:  # normal, sudden peak, back to normal
        calm, side = max(1, vus // 10), dur // 5
        return [(up, calm), (side, calm), (1, vus), (dur - 2 * side - 2, vus), (1, calm), (side, calm), (down, 0)]
    return [(up, vus), (dur, vus), (down, 0)]


def missing_data(cfg: dict, dataset: dict) -> List[str]:
    """Variables the APIs use that no filled data column provides."""
    rows = dataset.get("rows") or []
    return [v for v in variables_of(cfg["steps"]) if v not in (dataset.get("columns") or []) or not rows
            or any(str(r.get(v, "")).strip() == "" for r in rows)]


def _js(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False).replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def threshold_rules(cfg: dict) -> Dict[str, List[str]]:
    # Always present: a run where every request failed, or where nothing was measured (k6 then skips
    # the other rules), must not count as a pass.
    out: Dict[str, List[str]] = {"successful_responses": ["count>0"]}
    for t in cfg["thresholds"]:
        if t["metric"] in RATE_METRICS:
            out.setdefault(RATE_METRICS[t["metric"]], []).append(f"rate{t['operator']}{round(t['value'] / 100, 6):.10g}")
        else:
            out.setdefault("http_req_duration", []).append(f"{DURATION_STATS[t['metric']]}{t['operator']}{t['value']:.10g}")
    return out


def build_script(cfg: dict, dataset: dict | None = None) -> str:
    """A script ready for `k6 run`, from clean_config() and clean_dataset()."""
    rows = (dataset or {}).get("rows") or []
    used = variables_of(cfg["steps"])
    data = [{k: r.get(k, "") for k in used} for r in rows] if used else []
    calls = "\n".join(f"  call(row, {_js({k: v for k, v in s.items() if k in ('method', 'path') or v and k in ('headers', 'body', 'expected_status')})});" for s in cfg["steps"])
    stage_lines = "\n".join(f"    {{ duration: '{sec}s', target: {users} }}," for sec, users in stages(cfg))
    rule_lines = "\n".join(f"    {m}: {_js(r)}," for m, r in threshold_rules(cfg).items())
    return f"""import http from 'k6/http';
import {{ check, sleep }} from 'k6';
import {{ Counter, Rate }} from 'k6/metrics';
import {{ SharedArray }} from 'k6/data';
import exec from 'k6/execution';

// Target address. Override without editing: k6 run -e BASE_URL=https://staging.example.com <file>.js
const BASE_URL = __ENV.BASE_URL || {_js(cfg['base_url'])};
// Login for the tested site, given only when running: k6 run -e AUTH="Bearer <token>" <file>.js
const AUTH = __ENV.AUTH || '';

// Test data: each round uses the next row
const DATA = new SharedArray('data', () => {_js(data)});

const status200 = new Rate('status_200');
const successfulResponses = new Counter('successful_responses');
const failedRows = new Counter('failed_rows');

export const options = {{
  stages: [
{stage_lines}
  ],
  thresholds: {{
    // successful_responses: the run fails when no request succeeded
{rule_lines}
  }},
}};

const fill = (text, row, encode) => text.replace(/\\{{\\{{\\s*(\\w+)\\s*\\}}\\}}/g, (_, name) => encode(String(row[name])));
const inJson = (value) => JSON.stringify(value).slice(1, -1);

function call(row, step) {{
  const headers = {{}};
  if (step.body) headers['Content-Type'] = 'application/json';
  for (const name in step.headers || {{}}) headers[name] = fill(step.headers[name], row, String);
  if (AUTH) headers.Authorization = AUTH;
  const type = String(headers['Content-Type'] || headers['content-type'] || '');
  const body = step.body ? fill(step.body, row, type.includes('urlencoded') ? encodeURIComponent : inJson) : null;
  // Only 2xx counts as success unless the API lists other codes. A redirect is not followed: it is
  // often the login page, which would answer 200 without the API having run.
  const expected = step.expected_status || [{{ min: 200, max: 299 }}];
  const label = `${{step.method}} ${{step.path}}`;
  const res = http.request(step.method, BASE_URL + fill(step.path, row, encodeURIComponent), body, {{
    headers, timeout: '{REQUEST_TIMEOUT}', redirects: 0, tags: {{ name: label }},
    responseCallback: http.expectedStatuses(...expected),
  }});
  const ok = expected.some((e) => (typeof e === 'number' ? res.status === e : res.status >= e.min && res.status <= e.max));
  status200.add(res.status === 200);
  if (ok) successfulResponses.add(1);
  else if (DATA.length) failedRows.add(1, {{ row: String(row.__row) }});
  check(res, {{ [`${{label}} status is expected`]: () => ok }});
}}

export default function () {{
  const nth = DATA.length ? exec.scenario.iterationInTest % DATA.length : 0;
  const row = DATA.length ? Object.assign({{ __row: nth + 1 }}, DATA[nth]) : {{}};
{calls}
  sleep(1);
}}
"""
