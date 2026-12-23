// Downloads that need the user's login.
// Navigating to an /api URL (window.location / window.open / <a href>) sends no
// Authorization header, so protected endpoints answer 401. These helpers go through
// fetch, which the auth interceptor in authStore.js signs with the Bearer token.

function filenameFromResponse(res, fallbackName) {
  const cd = res.headers.get('Content-Disposition') || '';
  const star = cd.match(/filename\*\s*=\s*UTF-8''([^;]+)/i);
  if (star) {
    try { return decodeURIComponent(star[1].trim()); } catch { /* fall through */ }
  }
  const plain = cd.match(/filename\s*=\s*"?([^";]+)"?/i);
  return plain ? plain[1].trim() : fallbackName;
}

async function fetchOk(url) {
  const res = await fetch(url);
  if (!res.ok) {
    let detail = '';
    try { detail = (await res.json())?.error || ''; } catch { /* non-JSON body */ }
    throw new Error(detail || `HTTP ${res.status}`);
  }
  return res;
}

/** Fetch a protected file and save it with the server-provided filename. */
export async function downloadWithAuth(url, fallbackName = 'download') {
  const res = await fetchOk(url);
  const blob = await res.blob();
  const objectUrl = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = objectUrl;
  a.download = filenameFromResponse(res, fallbackName);
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(objectUrl), 60_000);
}

/** Fetch a protected page (e.g. printable HTML) and open it in a new tab. */
export async function openWithAuth(url) {
  // Open the tab synchronously so popup blockers allow it, then fill it in.
  const win = window.open('', '_blank');
  try {
    const res = await fetchOk(url);
    const objectUrl = URL.createObjectURL(await res.blob());
    if (win) win.location.href = objectUrl;
    else window.location.href = objectUrl;
    setTimeout(() => URL.revokeObjectURL(objectUrl), 60_000);
  } catch (err) {
    if (win) win.close();
    throw err;
  }
}

/** Svelte action: <img use:authSrc={url}> shows a protected image (a plain src sends no login). */
export function authSrc(img, url) {
  let current = null;
  let objectUrl = '';

  function clear() {
    if (objectUrl) URL.revokeObjectURL(objectUrl);
    objectUrl = '';
    img.removeAttribute('src');
  }

  async function load(next) {
    if (next === current) return;
    current = next;
    clear();
    if (!next) return;
    try {
      const blob = await (await fetchOk(next)).blob();
      if (current !== next) return; // another page was opened meanwhile
      objectUrl = URL.createObjectURL(blob);
      img.src = objectUrl;
    } catch (err) {
      console.warn('Could not load protected image:', err);
    }
  }

  load(url);
  return {
    update: load,
    destroy() {
      current = null;
      clear();
    }
  };
}
