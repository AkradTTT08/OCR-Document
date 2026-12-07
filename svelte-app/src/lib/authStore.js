import { writable, derived } from 'svelte/store';
import { toast } from './toastStore.js';

function parseStoredJson(key, defaultVal) {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : defaultVal;
  } catch (e) {
    return defaultVal;
  }
}

export function parseJwt(token) {
  if (!token || typeof token !== 'string') return null;
  try {
    const parts = token.split('.');
    if (parts.length !== 3) return null;
    const base64Url = parts[1];
    const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');
    const jsonPayload = decodeURIComponent(
      atob(base64)
        .split('')
        .map((c) => '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2))
        .join('')
    );
    return JSON.parse(jsonPayload);
  } catch (e) {
    return null;
  }
}

export function isTokenExpired(token) {
  if (!token) return true;
  const payload = parseJwt(token);
  if (!payload || !payload.exp) return false;
  return Date.now() >= payload.exp * 1000;
}

export const DEFAULT_USER_MENUS = [
  'qa_consult', 'qa_doc_creation', 'qa_analysis_diagram', 'qa_board',
  'qa_automate', 'qa_performance', 'qa_security', 'qa_research',
  'master_agent', 'workflow_builder'
];

export const DEFAULT_ADMIN_MENUS = [
  'ocr', 'project_management', 'kb', 'skills', 'qa_member',
  'exit_criteria', 'api_collection', 'api_usage'
];

/**
 * Normalizes allowed menus while enforcing strict Admin separation
 * (Admin MUST NEVER hold or access `master_agent`) and distinguishing
 * `null`/`undefined` (apply role default) from explicit `[]` (fail-closed).
 */
export function sanitizeAllowedMenus(menus, role) {
  if (menus === null || menus === undefined) {
    if (role === 'admin') return [...DEFAULT_ADMIN_MENUS];
    if (role === 'user') return [...DEFAULT_USER_MENUS];
    return [];
  }
  if (!Array.isArray(menus)) {
    return [];
  }
  const unique = Array.from(new Set(menus.filter((m) => typeof m === 'string' && m.trim())));
  return role === 'admin' ? unique.filter((m) => m !== 'master_agent') : unique;
}

/**
 * Single source of truth for frontend menu RBAC.
 * - Strict Admin separation: `role === 'admin'` is ALWAYS denied `master_agent`.
 * - Fail-closed on explicit empty `[]`.
 * - Only falls back to role defaults when `allowedMenus` is `null`/`undefined`.
 */
export function isMenuAllowedForUser(menuKey, allowedMenus, role) {
  if (!menuKey) return false;
  if (role === 'admin' && menuKey === 'master_agent') {
    return false;
  }
  if (allowedMenus === null || allowedMenus === undefined) {
    const fallback =
      role === 'admin'
        ? DEFAULT_ADMIN_MENUS
        : role === 'user'
          ? DEFAULT_USER_MENUS
          : [];
    return fallback.includes(menuKey);
  }
  if (!Array.isArray(allowedMenus)) {
    return false;
  }
  return allowedMenus.includes(menuKey);
}

// Check initial stored token expiration
const initialToken = localStorage.getItem('jwt_token') || '';
const isInitialExpired = initialToken ? isTokenExpired(initialToken) : true;
if (isInitialExpired && initialToken) {
  localStorage.removeItem('jwt_token');
  localStorage.removeItem('auth_user');
  localStorage.removeItem('auth_email');
  localStorage.removeItem('auth_role');
  localStorage.removeItem('auth_display_name');
  localStorage.removeItem('auth_avatar_path');
  localStorage.removeItem('auth_allowed_menus');
  localStorage.removeItem('auth_allowed_projects');
  localStorage.removeItem('auth_must_change_password');
  localStorage.removeItem('spectra_qa_selected_project');
  localStorage.removeItem('spectra_qa_active_group');
}

const initialRole = isInitialExpired ? '' : (localStorage.getItem('auth_role') || '');
const rawInitialMenus = isInitialExpired ? [] : parseStoredJson('auth_allowed_menus', null);
const initialMenus = isInitialExpired ? [] : sanitizeAllowedMenus(rawInitialMenus, initialRole);
let _currentRole = initialRole;

// ── Internal stores ──
const _token = writable(isInitialExpired ? '' : initialToken);
const _user  = writable(isInitialExpired ? '' : (localStorage.getItem('auth_user') || ''));
const _email = writable(isInitialExpired ? '' : (localStorage.getItem('auth_email') || ''));
const _role  = writable(initialRole);
const _displayName = writable(isInitialExpired ? '' : (localStorage.getItem('auth_display_name') || ''));
const _avatarPath = writable(isInitialExpired ? '' : (localStorage.getItem('auth_avatar_path') || ''));
const _allowedMenus = writable(initialMenus);
const _allowedProjects = writable(isInitialExpired ? ['all'] : parseStoredJson('auth_allowed_projects', ['all']));
const _mustChangePassword = writable(isInitialExpired ? false : localStorage.getItem('auth_must_change_password') === 'true');

// ── Derived readable stores for components ──
export const authUser = { subscribe: _user.subscribe };
export const authEmail = { subscribe: _email.subscribe };
export const authRole = { subscribe: _role.subscribe };
export const authDisplayName = { subscribe: _displayName.subscribe };
export const authAvatar = { subscribe: _avatarPath.subscribe };
export const authAllowedMenus = { subscribe: _allowedMenus.subscribe };
export const authAllowedProjects = { subscribe: _allowedProjects.subscribe };
export const authMustChangePassword = { subscribe: _mustChangePassword.subscribe };

/** showLogin is true when there is no valid token */
export const showLogin = derived(_token, ($t) => !$t);

let expiryTimeoutId = null;

function scheduleExpiryTimer(token) {
  if (expiryTimeoutId) {
    clearTimeout(expiryTimeoutId);
    expiryTimeoutId = null;
  }
  if (!token) return;
  const payload = parseJwt(token);
  if (!payload || !payload.exp) return;

  const msRemaining = payload.exp * 1000 - Date.now();
  if (msRemaining <= 0) {
    logout('เซสชันหมดอายุแล้ว กรุณาเข้าสู่ระบบใหม่');
    return;
  }

  expiryTimeoutId = setTimeout(() => {
    logout('เซสชันหมดอายุแล้ว กรุณาเข้าสู่ระบบใหม่');
  }, msRemaining);
}

// ── Actions ──

/**
 * Called after a successful login response.
 * Persists credentials and installs a fetch interceptor that
 * attaches the Authorization header to every subsequent request.
 */
export function login(token, user, role, displayName, avatarPath, allowedMenus, allowedProjects, email = '', mustChangePassword = false) {
  const finalMenus = sanitizeAllowedMenus(
    allowedMenus === undefined ? null : allowedMenus,
    role
  );
  const finalProjects = Array.isArray(allowedProjects) ? allowedProjects : ['all'];
  const finalEmail = (email || (user && user.includes('@') ? user : '') || localStorage.getItem('auth_email') || '').trim();
  const mustChange = Boolean(mustChangePassword);
  _currentRole = role || '';

  // Persist token & profile to localStorage BEFORE updating reactive stores
  // so components mounted synchronously on login immediately attach the fresh Bearer token.
  localStorage.setItem('jwt_token', token);
  localStorage.setItem('auth_user', user);
  if (finalEmail) {
    localStorage.setItem('auth_email', finalEmail);
  }
  localStorage.setItem('auth_role', role);
  localStorage.setItem('auth_display_name', displayName || user);
  localStorage.setItem('auth_allowed_menus', JSON.stringify(finalMenus));
  localStorage.setItem('auth_allowed_projects', JSON.stringify(finalProjects));
  if (mustChange) {
    localStorage.setItem('auth_must_change_password', 'true');
  } else {
    localStorage.removeItem('auth_must_change_password');
  }
  if (avatarPath) {
    localStorage.setItem('auth_avatar_path', avatarPath);
  } else {
    localStorage.removeItem('auth_avatar_path');
  }

  installFetchInterceptor();
  scheduleExpiryTimer(token);

  _user.set(user);
  _email.set(finalEmail);
  _role.set(role);
  _displayName.set(displayName || user);
  _avatarPath.set(avatarPath || '');
  _allowedMenus.set(finalMenus);
  _allowedProjects.set(finalProjects);
  _mustChangePassword.set(mustChange);
  _token.set(token);
}

export function completeForcePasswordChange(newToken) {
  if (newToken) {
    _token.set(newToken);
    localStorage.setItem('jwt_token', newToken);
    scheduleExpiryTimer(newToken);
  }
  _mustChangePassword.set(false);
  localStorage.removeItem('auth_must_change_password');
}

/**
 * Dynamically updates the user's display name and/or avatar path in both
 * reactive stores and localStorage without requiring a full re-login.
 */
export function updateAuthProfile(displayName, avatarPath, email, allowedMenus, allowedProjects) {
  if (displayName) {
    _displayName.set(displayName);
    localStorage.setItem('auth_display_name', displayName);
  }
  if (email !== undefined) {
    _email.set(email || '');
    if (email) {
      localStorage.setItem('auth_email', email);
    } else {
      localStorage.removeItem('auth_email');
    }
  }
  if (avatarPath !== undefined) {
    _avatarPath.set(avatarPath || '');
    if (avatarPath) {
      localStorage.setItem('auth_avatar_path', avatarPath);
    } else {
      localStorage.removeItem('auth_avatar_path');
    }
  }
  if (Array.isArray(allowedMenus)) {
    const sanitizedMenus = sanitizeAllowedMenus(allowedMenus, _currentRole);
    _allowedMenus.set(sanitizedMenus);
    localStorage.setItem('auth_allowed_menus', JSON.stringify(sanitizedMenus));
  }
  if (Array.isArray(allowedProjects)) {
    _allowedProjects.set(allowedProjects);
    localStorage.setItem('auth_allowed_projects', JSON.stringify(allowedProjects));
  }
}

/**
 * Clears all auth state and triggers login screen.
 */
export function logout(reason = '') {
  if (expiryTimeoutId) {
    clearTimeout(expiryTimeoutId);
    expiryTimeoutId = null;
  }

  // Revoke active JWT server-side (best-effort, non-blocking)
  const currentToken = localStorage.getItem('jwt_token');
  if (currentToken) {
    try {
      const fetchFn = window.originalFetch || window.fetch;
      fetchFn('/api/logout', {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${currentToken}` }
      }).catch(() => {});
    } catch (_) {}
  }

  _currentRole = '';
  _token.set('');
  _user.set('');
  _email.set('');
  _role.set('');
  _displayName.set('');
  _avatarPath.set('');
  _allowedMenus.set([]);
  _allowedProjects.set(['all']);
  _mustChangePassword.set(false);

  localStorage.removeItem('jwt_token');
  localStorage.removeItem('auth_user');
  localStorage.removeItem('auth_email');
  localStorage.removeItem('auth_role');
  localStorage.removeItem('auth_display_name');
  localStorage.removeItem('auth_avatar_path');
  localStorage.removeItem('auth_allowed_menus');
  localStorage.removeItem('auth_allowed_projects');
  localStorage.removeItem('auth_must_change_password');
  localStorage.removeItem('spectra_qa_selected_project');
  localStorage.removeItem('spectra_qa_active_group');

  if (reason) {
    toast(reason, 'warning');
  }
}

// ── Fetch interceptor ──
// Transparently adds the JWT token to every fetch() call and catches 401 Unauthorized
// to automatically log out expired sessions.

function isSameOriginApiUrl(rawUrl) {
  if (!rawUrl || typeof rawUrl !== 'string') return false;
  try {
    const parsed = new URL(rawUrl, window.location.origin);
    return parsed.origin === window.location.origin && parsed.pathname.startsWith('/api/');
  } catch {
    return false;
  }
}

function installFetchInterceptor() {
  if (!window.originalFetch) {
    window.originalFetch = window.fetch;
  }

  window.fetch = async function (input, init = {}) {
    let url = '';
    let requestInput = input;

    if (typeof input === 'string') {
      const cleanUrl = input.replace(/^http:\/\/(localhost|127\.0\.0\.1):5000/i, '');
      url = cleanUrl;
      requestInput = cleanUrl;
    } else if (input instanceof URL) {
      const cleanUrl = input.toString().replace(/^http:\/\/(localhost|127\.0\.0\.1):5000/i, '');
      url = cleanUrl;
      requestInput = cleanUrl;
    } else if (input instanceof Request) {
      const cleanUrl = input.url.replace(/^http:\/\/(localhost|127\.0\.0\.1):5000/i, '');
      url = cleanUrl;
      requestInput = cleanUrl !== input.url ? new Request(cleanUrl, input) : input;
    }

    // Strictly restrict JWT Authorization injection & 401 session handling to same-origin `/api/*` requests.
    // Never leak Bearer tokens to external origins or static assets (e.g. `/models/*.glb`).
    const isApiRequest = isSameOriginApiUrl(url);
    if (!isApiRequest) {
      return window.originalFetch(requestInput, init);
    }

    let pathname = '';
    try {
      pathname = new URL(url, window.location.origin).pathname;
    } catch {
      pathname = '';
    }
    const isAuthEndpoint = pathname === '/api/login' || pathname === '/api/auth/login';
    const token = localStorage.getItem('jwt_token');

    // Pre-flight expiration check
    if (token && !isAuthEndpoint && isTokenExpired(token)) {
      logout('เซสชันหมดอายุแล้ว กรุณาเข้าสู่ระบบใหม่');
      return new Response(JSON.stringify({ error: 'Token expired' }), {
        status: 401,
        headers: { 'Content-Type': 'application/json' }
      });
    }

    // Preserve original Request headers when `input instanceof Request`, then overlay `init.headers`
    const headers = new Headers(requestInput instanceof Request ? requestInput.headers : undefined);
    if (init && init.headers) {
      new Headers(init.headers).forEach((value, key) => {
        headers.set(key, value);
      });
    }
    if (token && !headers.has('Authorization')) {
      headers.set('Authorization', `Bearer ${token}`);
    }

    try {
      const response = await window.originalFetch(requestInput, { ...init, headers });

      // If server returns 401 Unauthorized on protected routes, only auto-logout if
      // this request actually used the currently active token (never let a stale pre-login 401 kick out a fresh session).
      if (response.status === 401 && !isAuthEndpoint) {
        const activeToken = localStorage.getItem('jwt_token');
        if (token && activeToken && token === activeToken) {
          logout('เซสชันหมดอายุหรือสิทธิ์ไม่ถูกต้อง กรุณาเข้าสู่ระบบใหม่');
        }
      }

      return response;
    } catch (err) {
      throw err;
    }
  };
}

// ── Bootstrap ──
if (!isInitialExpired && initialToken) {
  scheduleExpiryTimer(initialToken);
}
installFetchInterceptor();
