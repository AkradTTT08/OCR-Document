/**
 * Shared Svelte action that traps Tab/Shift+Tab focus inside a modal dialog
 * and restores focus to the previously focused element on unmount.
 * @param {HTMLElement} node
 */
export function trapFocus(node) {
  const previouslyFocused = typeof document !== 'undefined' ? document.activeElement : null;
  const selector = 'button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

  const timer = setTimeout(() => {
    if (!node || (typeof document !== 'undefined' && node.contains(document.activeElement))) return;
    const items = node.querySelectorAll(selector);
    if (items.length > 0 && typeof /** @type {HTMLElement} */ (items[0]).focus === 'function') {
      /** @type {HTMLElement} */ (items[0]).focus();
    }
  }, 20);

  function onKeydown(e) {
    if (e.key !== 'Tab') return;
    const items = Array.from(node.querySelectorAll(selector));
    if (items.length === 0) return;
    const first = /** @type {HTMLElement} */ (items[0]);
    const last = /** @type {HTMLElement} */ (items[items.length - 1]);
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

  node.addEventListener('keydown', onKeydown);
  return {
    destroy() {
      clearTimeout(timer);
      node.removeEventListener('keydown', onKeydown);
      if (previouslyFocused && typeof /** @type {HTMLElement} */ (previouslyFocused).focus === 'function') {
        /** @type {HTMLElement} */ (previouslyFocused).focus();
      }
    }
  };
}

/**
 * Maps Phase 5 failure root-cause bucket keys to QAIcon SVG names.
 */
export const CAUSE_ICON = {
  system: 'bug',
  script: 'wrench',
  environment: 'globe',
  data: 'clipboard',
  spec: 'fileText',
  unknown: 'help'
};
