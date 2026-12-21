<script>
  // Unified 24x24 single-weight stroke icon renderer for Spectra QA Doc.
  // Delegates shared keys to QAIcon.svelte and supplies docs-specific Spectra vector icons.
  import QAIcon from '../QAIcon.svelte';

  export let name = 'circle';
  export let size = 16;
  export let strokeWidth = 1.75;

  const QA_ICON_ALIAS = {
    bot: 'bot',
    chart: 'chart',
    'check-circle': 'checkCircle',
    cpu: 'cpu',
    'file-text': 'fileText',
    folder: 'folder',
    globe: 'globe',
    inbox: 'inbox',
    layers: 'layers',
    link: 'link',
    lock: 'lock',
    play: 'play',
    search: 'search',
    shield: 'shield',
    sparkles: 'sparkles',
    user: 'user',
    zap: 'zap',
  };

  // Static, trusted 24x24 Feather-style stroke paths (never interpolate user input)
  const DOCS_ICONS = {
    'arrow-left-right':
      '<polyline points="17 11 21 7 17 3"></polyline><line x1="21" y1="7" x2="9" y2="7"></line><polyline points="7 21 3 17 7 13"></polyline><line x1="15" y1="17" x2="3" y2="17"></line>',
    'book-open':
      '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"></path><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"></path>',
    database:
      '<ellipse cx="12" cy="5" rx="9" ry="3"></ellipse><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"></path><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"></path>',
    'file-check':
      '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><polyline points="9 15 11 17 15 13"></polyline>',
    'git-branch':
      '<line x1="6" y1="3" x2="6" y2="15"></line><circle cx="18" cy="6" r="3"></circle><circle cx="6" cy="18" r="3"></circle><path d="M18 9a9 9 0 0 1-9 9"></path>',
    kanban:
      '<rect x="3" y="3" width="18" height="18" rx="2"></rect><line x1="9" y1="7" x2="9" y2="15"></line><line x1="15" y1="7" x2="15" y2="11"></line><line x1="9" y1="7" x2="9" y2="7"></line>',
    plug:
      '<path d="M12 22v-5"></path><path d="M9 8V2"></path><path d="M15 8V2"></path><path d="M18 8v4a6 6 0 0 1-12 0V8z"></path>',
    scale:
      '<line x1="12" y1="3" x2="12" y2="21"></line><line x1="5" y1="7" x2="19" y2="7"></line><path d="M5 7l-3 7h6l-3-7z"></path><path d="M19 7l-3 7h6l-3-7z"></path><line x1="8" y1="21" x2="16" y2="21"></line>',
    'scan-text':
      '<path d="M3 7V5a2 2 0 0 1 2-2h2"></path><path d="M17 3h2a2 2 0 0 1 2 2v2"></path><path d="M21 17v2a2 2 0 0 1-2 2h-2"></path><path d="M7 21H5a2 2 0 0 1-2-2v-2"></path><line x1="7" y1="9" x2="17" y2="9"></line><line x1="7" y1="13" x2="15" y2="13"></line><line x1="7" y1="17" x2="12" y2="17"></line>',
    server:
      '<rect x="2" y="3" width="20" height="7" rx="2"></rect><rect x="2" y="14" width="20" height="7" rx="2"></rect><line x1="6" y1="6.5" x2="6.01" y2="6.5"></line><line x1="6" y1="17.5" x2="6.01" y2="17.5"></line>',
    'shield-check':
      '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path><polyline points="9 12 11 14 15 10"></polyline>',
    sliders:
      '<line x1="4" y1="21" x2="4" y2="14"></line><line x1="4" y1="10" x2="4" y2="3"></line><line x1="12" y1="21" x2="12" y2="12"></line><line x1="12" y1="8" x2="12" y2="3"></line><line x1="20" y1="21" x2="20" y2="16"></line><line x1="20" y1="12" x2="20" y2="3"></line><line x1="1" y1="14" x2="7" y2="14"></line><line x1="9" y1="8" x2="15" y2="8"></line><line x1="17" y1="16" x2="23" y2="16"></line>',
    terminal:
      '<polyline points="4 17 10 11 4 5"></polyline><line x1="12" y1="19" x2="20" y2="19"></line>',
    users:
      '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M23 21v-2a4 4 0 0 0-3-3.87"></path><path d="M16 3.13a4 4 0 0 1 0 7.75"></path>',
    wand:
      '<path d="M15 4V2"></path><path d="M15 16v-2"></path><path d="M8 9h2"></path><path d="M20 9h2"></path><path d="M17.8 11.8L19 13"></path><path d="M15 9h0"></path><path d="M17.8 6.2L19 5"></path><path d="M3 21l9-9"></path><path d="M12.2 6.2L11 5"></path>',
    workflow:
      '<rect x="3" y="3" width="6" height="6" rx="1.5"></rect><rect x="15" y="3" width="6" height="6" rx="1.5"></rect><rect x="9" y="15" width="6" height="6" rx="1.5"></rect><path d="M6 9v3a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2V9"></path><line x1="12" y1="14" x2="12" y2="15"></line>',
  };

  $: qaName = QA_ICON_ALIAS[name];
  $: docsMarkup = DOCS_ICONS[name];
</script>

{#if qaName}
  <QAIcon name={qaName} {size} {strokeWidth} />
{:else if docsMarkup}
  <svg
    class="docs-icon"
    width={size}
    height={size}
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width={strokeWidth}
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    focusable="false"
  >{@html docsMarkup}</svg>
{:else}
  <QAIcon name="circle" {size} {strokeWidth} />
{/if}

<style>
  .docs-icon {
    display: inline-block;
    vertical-align: -0.16em;
    flex-shrink: 0;
  }
</style>
