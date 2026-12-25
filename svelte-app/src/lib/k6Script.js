// Address helpers for QA Performance. The k6 scripts themselves are written by backend/perf_script.py.

/** The target address without a trailing slash, or '' when it is not a usable http(s) URL. */
export function normalizeBaseUrl(value) {
  const raw = String(value ?? '').trim();
  if (!/^https?:\/\//i.test(raw)) return '';
  try {
    const url = new URL(raw);
    return `${url.origin}${url.pathname}`.replace(/\/+$/, '');
  } catch {
    return '';
  }
}

/**
 * The project's address to prefill, or '' when it is Spectra itself: a project without an address
 * comes back from the API as http://localhost:5173, and Spectra must not be load tested by accident.
 */
export function suggestedBaseUrl(projectUrl, spectraOrigin) {
  const url = normalizeBaseUrl(projectUrl);
  return url && ![spectraOrigin, 'http://localhost:5173'].includes(new URL(url).origin) ? url : '';
}

/** Scripts made before the URL fix never reach the server ('${BASE_URL}' in plain quotes). */
export function isBrokenLegacyScript(code) {
  return /'\$\{BASE_URL\}/.test(code || '');
}
