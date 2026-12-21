<script>
  // "Spectra QA Doc": full-screen technical QA documentation workspace.
  // Content: docs/spectraDocsContent.js.
  import { createEventDispatcher, onMount, tick } from 'svelte';
  import { fade } from 'svelte/transition';
  import { DOC_GROUPS, DOC_SECTIONS } from './docs/spectraDocsContent.js';
  import { SPECTRUM_AGENTS, QA_AGENT_BY_VIEW } from './qaAgentsCatalog.js';
  import LegalModal from './LegalModal.svelte';
  import McpLogo from './McpLogo.svelte';
  import DocsIcon from './docs/DocsIcon.svelte';

  const YEAR = new Date().getFullYear();
  let legal = null; // 'privacy' | 'terms' | 'security'

  export let startAt = 'overview';
  const dispatch = createEventDispatcher();

  let current = DOC_SECTIONS.find((s) => s.id === startAt) ? startAt : 'overview';
  let query = '';
  let collapsed = {};
  let mainEl;
  let searchInputEl;
  let searchBoxEl;
  let activeHeading = '';
  let copied = '';
  let copiedAnchor = '';
  let copyTimer;
  let anchorTimer;
  let liveAnnouncement = '';
  let navOpen = false;
  let mobileTocOpen = false;
  let searchOpen = false;
  let searchActiveIdx = 0;
  let scrollProgress = 0;
  let showBackToTop = false;
  let lightbox = null; // { src, alt, caption, badge }

  function mediaItems(b) {
    if (!b) return [];
    if (Array.isArray(b.items)) return b.items.filter((m) => m && m.src);
    return b.src ? [b] : [];
  }

  function openLightbox(m) {
    if (!m?.src) return;
    lightbox = {
      src: m.src,
      alt: m.alt || m.caption || 'ภาพหน้าจอ Spectra QA',
      caption: m.caption || '',
      badge: m.badge || '',
    };
  }

  function closeLightbox() {
    lightbox = null;
  }

  const groupTitleById = new Map(DOC_GROUPS.map((g) => [g.id, g.title]));

  function stripMd(text = '') {
    return String(text).replace(/\*\*(.+?)\*\*/g, '$1').replace(/`([^`]+)`/g, '$1');
  }

  // Extract only human-readable text from a section (never raw JSON keys)
  function extractSectionText(s) {
    const parts = [s.title, groupTitleById.get(s.group) || ''];
    if (s.summary) parts.push(s.summary);
    if (Array.isArray(s.tags)) parts.push(...s.tags);
    for (const b of s.blocks || []) {
      if (b.text) parts.push(stripMd(b.text));
      if (b.title) parts.push(stripMd(b.title));
      if (b.caption) parts.push(stripMd(b.caption));
      if (b.alt) parts.push(stripMd(b.alt));
      if (b.badge) parts.push(stripMd(b.badge));
      if (b.code) parts.push(b.code);
      if (Array.isArray(b.head)) parts.push(...b.head);
      if (Array.isArray(b.rows)) {
        for (const r of b.rows) {
          if (Array.isArray(r)) parts.push(...r.map(stripMd));
        }
      }
      if (Array.isArray(b.items)) {
        for (const it of b.items) {
          if (typeof it === 'string') {
            parts.push(stripMd(it));
          } else if (it && typeof it === 'object') {
            if (it.title) parts.push(stripMd(it.title));
            if (it.text) parts.push(stripMd(it.text));
            if (it.caption) parts.push(stripMd(it.caption));
            if (it.alt) parts.push(stripMd(it.alt));
            if (it.badge) parts.push(stripMd(it.badge));
            if (it.b) parts.push(stripMd(it.b));
            if (it.d) parts.push(stripMd(it.d));
            if (it.name) parts.push(it.name);
            if (it.file) parts.push(it.file);
            if (it.menu) parts.push(it.menu);
            if (it.prompt) parts.push(it.prompt);
            if (Array.isArray(it.tools)) parts.push(...it.tools);
          }
        }
      }
    }
    return parts.filter(Boolean).join(' ').replace(/\s+/g, ' ').trim();
  }

  // Precompute search text and reading time once
  const SECTION_META = new Map(
    DOC_SECTIONS.map((s) => {
      const fullText = extractSectionText(s);
      // Estimate reading time: Thai/EN mixed copy averages ~650 chars/min
      const mins = Math.max(1, Math.round(fullText.length / 650));
      return [
        s.id,
        {
          fullText,
          lowerText: fullText.toLowerCase(),
          lowerTitle: s.title.toLowerCase(),
          readingMinutes: mins,
        },
      ];
    })
  );

  function getSnippet(sectionId, needle) {
    const meta = SECTION_META.get(sectionId);
    if (!meta || !needle) return '';
    const idx = meta.lowerText.indexOf(needle);
    if (idx === -1) return '';
    const start = Math.max(0, idx - 32);
    const end = Math.min(meta.fullText.length, idx + needle.length + 68);
    let snippet = meta.fullText.slice(start, end).trim();
    if (start > 0) snippet = '…' + snippet;
    if (end < meta.fullText.length) snippet += '…';
    return snippet;
  }

  $: section = DOC_SECTIONS.find((s) => s.id === current) || DOC_SECTIONS[0];
  $: idx = DOC_SECTIONS.indexOf(section);
  $: prev = DOC_SECTIONS[idx - 1];
  $: next = DOC_SECTIONS[idx + 1];
  $: group = DOC_GROUPS.find((g) => g.id === section.group);
  $: headings = section.blocks.filter((b) => b.t === 'h');
  $: firstHeadingId = headings[0]?.id || '';
  $: sectionAgent = section.agentView ? QA_AGENT_BY_VIEW[section.agentView] : null;
  $: readingMinutes = SECTION_META.get(section.id)?.readingMinutes || 1;

  $: q = query.trim().toLowerCase();
  $: matches = (s) => {
    if (!q) return true;
    const meta = SECTION_META.get(s.id);
    return meta ? meta.lowerText.includes(q) : s.title.toLowerCase().includes(q);
  };
  $: searchResults = q
    ? DOC_SECTIONS.filter(matches).sort((a, b) => {
        const aTitle = SECTION_META.get(a.id)?.lowerTitle.includes(q) ? 0 : 1;
        const bTitle = SECTION_META.get(b.id)?.lowerTitle.includes(q) ? 0 : 1;
        return aTitle - bTitle;
      })
    : [];
  $: if (searchActiveIdx >= searchResults.length) {
    searchActiveIdx = 0;
  }

  // **bold** and `code` in our own content (escaped first)
  function md(text = '') {
    return String(text)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
      .replace(/`([^`]+)`/g, '<code>$1</code>');
  }

  function announce(msg) {
    liveAnnouncement = '';
    tick().then(() => {
      liveAnnouncement = msg;
    });
  }

  async function go(id, anchor = '') {
    navOpen = false;
    mobileTocOpen = false;
    searchOpen = false;
    if (id !== current) {
      current = id;
      activeHeading = anchor || '';
      scrollProgress = 0;
      showBackToTop = false;
      await tick();
      mainEl?.scrollTo({ top: 0 });
    }
    if (anchor) {
      await tick();
      const target = document.getElementById('doc-' + anchor);
      if (target) {
        target.scrollIntoView({ behavior: 'smooth', block: 'start' });
        activeHeading = anchor;
      }
    }
    try {
      history.replaceState(null, '', '#docs/' + id + (anchor ? '/' + anchor : ''));
    } catch {}
  }

  function updateScrollMetrics() {
    if (!mainEl) return;
    const maxScroll = mainEl.scrollHeight - mainEl.clientHeight;
    scrollProgress = maxScroll > 0 ? Math.min(1, Math.max(0, mainEl.scrollTop / maxScroll)) : 0;
    showBackToTop = mainEl.scrollTop > 480;

    if (!headings.length) {
      activeHeading = '';
      return;
    }
    const top = mainEl.getBoundingClientRect().top + 96;
    let at = '';
    for (const h of headings) {
      const el = document.getElementById('doc-' + h.id);
      if (el && el.getBoundingClientRect().top <= top) at = h.id;
    }
    activeHeading = at;
  }

  function scrollToTop() {
    mainEl?.scrollTo({ top: 0, behavior: 'smooth' });
  }

  async function copy(text, key, label = 'คัดลอกลงคลิปบอร์ดแล้ว') {
    try {
      await navigator.clipboard.writeText(text);
      copied = key;
      announce(label);
      clearTimeout(copyTimer);
      copyTimer = setTimeout(() => (copied = ''), 1600);
    } catch {}
  }

  async function copyHeadingLink(id) {
    await go(current, id);
    try {
      const url = `${location.origin}${location.pathname}${location.search}#docs/${current}/${id}`;
      await navigator.clipboard.writeText(url);
      copiedAnchor = id;
      announce('คัดลอกลิงก์หัวข้อแล้ว');
      clearTimeout(anchorTimer);
      anchorTimer = setTimeout(() => (copiedAnchor = ''), 1600);
    } catch {}
  }

  function clearSearch() {
    query = '';
    searchActiveIdx = 0;
    searchInputEl?.focus();
  }

  function selectSearchResult(item) {
    if (!item) return;
    query = '';
    searchOpen = false;
    searchActiveIdx = 0;
    searchInputEl?.blur();
    go(item.id);
  }

  function close() {
    try {
      if (location.hash.startsWith('#docs')) {
        history.replaceState(null, '', location.pathname + location.search);
      }
    } catch {}
    dispatch('close');
  }

  function isEditableTarget(el) {
    if (!el) return false;
    const tag = el.tagName;
    return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || el.isContentEditable;
  }

  function onSearchKeydown(e) {
    if (!q || !searchResults.length) return;
    const maxIdx = Math.min(searchResults.length, 8) - 1;
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      searchOpen = true;
      searchActiveIdx = searchActiveIdx < maxIdx ? searchActiveIdx + 1 : 0;
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      searchOpen = true;
      searchActiveIdx = searchActiveIdx > 0 ? searchActiveIdx - 1 : maxIdx;
    } else if (e.key === 'Enter') {
      e.preventDefault();
      selectSearchResult(searchResults[searchActiveIdx] || searchResults[0]);
    }
  }

  function onKey(e) {
    if (legal) return; // LegalModal handles its own keys

    if (e.key === 'Escape') {
      e.preventDefault();
      if (lightbox) {
        lightbox = null;
      } else if (navOpen) {
        navOpen = false;
      } else if (searchOpen || query) {
        query = '';
        searchOpen = false;
        searchInputEl?.blur();
      } else {
        close();
      }
      return;
    }

    if (lightbox) return;

    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      searchInputEl?.focus();
      searchInputEl?.select();
      searchOpen = true;
      return;
    }

    if (isEditableTarget(e.target)) return;

    if (e.key === '/' && !e.ctrlKey && !e.metaKey && !e.altKey) {
      e.preventDefault();
      searchInputEl?.focus();
      searchOpen = true;
      return;
    }

    if (e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.key === 'ArrowRight' && next) go(next.id);
    if (e.key === 'ArrowLeft' && prev) go(prev.id);
  }

  function onDocPointerDown(e) {
    if (searchOpen && searchBoxEl && !searchBoxEl.contains(e.target)) {
      searchOpen = false;
    }
  }

  function fromHash() {
    const m = location.hash.match(/^#docs\/([\w-]+)(?:\/([\w-]+))?/);
    if (m && DOC_SECTIONS.find((s) => s.id === m[1])) go(m[1], m[2] || '');
  }

  onMount(() => {
    fromHash();
    window.addEventListener('keydown', onKey);
    window.addEventListener('hashchange', fromHash);
    window.addEventListener('pointerdown', onDocPointerDown);
    return () => {
      window.removeEventListener('keydown', onKey);
      window.removeEventListener('hashchange', fromHash);
      window.removeEventListener('pointerdown', onDocPointerDown);
      clearTimeout(copyTimer);
      clearTimeout(anchorTimer);
    };
  });

  const agentFor = (view) => QA_AGENT_BY_VIEW[view];
  const sectionOfAgent = (a) => DOC_SECTIONS.find((s) => s.agentView === a.view);
</script>

<div class="docs" transition:fade={{ duration: 180 }} role="dialog" aria-modal="true" aria-label="Spectra QA Doc">
  <!-- Calm static spectrum backdrop (no blurred drift loops) -->
  <div class="backdrop-wash" aria-hidden="true"></div>

  <!-- Live region for copy / navigation announcements -->
  <div class="sr-only" aria-live="polite" aria-atomic="true">{liveAnnouncement}</div>

  <!-- ── Top bar ── -->
  <header class="topbar">
    <button
      type="button"
      class="icon-btn hamb"
      on:click={() => (navOpen = !navOpen)}
      aria-label="เปิดเมนูเอกสาร"
      aria-expanded={navOpen}
      aria-controls="docs-sidebar-nav"
    >
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <line x1="3" y1="6" x2="21" y2="6" />
        <line x1="3" y1="12" x2="21" y2="12" />
        <line x1="3" y1="18" x2="21" y2="18" />
      </svg>
    </button>

    <button type="button" class="brand" on:click={() => go('overview')}>
      <span class="logo"><img src="/spectra-logo.png" alt="Spectra QA Logo" /></span>
      <span class="brand-name">Spectra QA</span>
      <span class="brand-tag">Docs</span>
    </button>

    <nav class="top-links" aria-label="หมวดเอกสารหลัก">
      <button type="button" class:on={section.group === 'start'} on:click={() => go('overview')}>Getting Started</button>
      <button
        type="button"
        class:on={['platform', 'api', 'discovery', 'quality', 'agents'].includes(section.group)}
        on:click={() => go('scan-ocr')}
      >Menus</button>
      <button type="button" class:on={section.group === 'mcp'} on:click={() => go('mcp-overview')}>MCP</button>
    </nav>

    <div class="search-wrap" bind:this={searchBoxEl}>
      <label class="search" class:has-query={Boolean(q)}>
        <svg class="search-ico" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <circle cx="11" cy="11" r="8" />
          <line x1="21" y1="21" x2="16.65" y2="16.65" />
        </svg>
        <input
          id="docs-search"
          bind:this={searchInputEl}
          bind:value={query}
          on:focus={() => (searchOpen = true)}
          on:input={() => { searchOpen = true; searchActiveIdx = 0; }}
          on:keydown={onSearchKeydown}
          placeholder="ค้นหาเอกสาร…"
          autocomplete="off"
          role="combobox"
          aria-expanded={searchOpen && Boolean(q)}
          aria-controls="docs-search-results"
          aria-autocomplete="list"
        />
        {#if q}
          <span class="search-count">{searchResults.length} หน้า</span>
          <button type="button" class="search-clear" on:click={clearSearch} aria-label="ล้างคำค้นหา">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        {:else}
          <kbd aria-hidden="true">Ctrl K</kbd>
        {/if}
      </label>

      {#if searchOpen && q}
        <div id="docs-search-results" class="search-dropdown" role="listbox" aria-label="ผลการค้นหาเอกสาร">
          {#if searchResults.length}
            <div class="sd-head">
              <span>พบ {searchResults.length} หัวข้อ</span>
              <span class="sd-hint">↑↓ เลือก · Enter เปิด</span>
            </div>
            {#each searchResults.slice(0, 8) as item, i}
              {@const snippet = getSnippet(item.id, q)}
              <button
                type="button"
                role="option"
                aria-selected={i === searchActiveIdx}
                class="sd-item"
                class:active={i === searchActiveIdx}
                on:mouseenter={() => (searchActiveIdx = i)}
                on:click={() => selectSearchResult(item)}
              >
                <div class="sd-row">
                  <span class="sd-ico" aria-hidden="true"><DocsIcon name={item.icon} size={14} /></span>
                  <span class="sd-title">{item.title}</span>
                  <span class="sd-group">{groupTitleById.get(item.group)}</span>
                </div>
                {#if snippet}
                  <div class="sd-snippet">{snippet}</div>
                {/if}
              </button>
            {/each}
          {:else}
            <div class="sd-empty">ไม่พบเอกสารที่ตรงกับ “{query}” — ลองค้นด้วยคำสั้นลง เช่น OCR, MCP หรือ Playwright</div>
          {/if}
        </div>
      {/if}
    </div>

    <button type="button" class="icon-btn close" on:click={close} title="ปิด (Esc)" aria-label="ปิดเอกสาร">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <line x1="18" y1="6" x2="6" y2="18" />
        <line x1="6" y1="6" x2="18" y2="18" />
      </svg>
    </button>

    <!-- Focal Motion: Spectral Reading Progress Beam -->
    <div class="reading-beam" aria-hidden="true">
      <span style="transform: scaleX({scrollProgress})"></span>
    </div>
  </header>

  <div class="layout">
    <!-- Mobile Drawer Backdrop Scrim -->
    {#if navOpen}
      <button
        type="button"
        class="nav-scrim"
        aria-label="ปิดเมนูด้านข้าง"
        on:click={() => (navOpen = false)}
      ></button>
    {/if}

    <!-- ── Left navigation ── -->
    <aside id="docs-sidebar-nav" class="nav" class:open={navOpen} aria-label="สารบัญเอกสาร">
      {#each DOC_GROUPS as g}
        {@const items = DOC_SECTIONS.filter((s) => s.group === g.id && matches(s))}
        {#if items.length}
          {@const isExpanded = !collapsed[g.id] || Boolean(q)}
          <div class="nav-group">
            <button
              type="button"
              class="nav-group-title"
              aria-expanded={isExpanded}
              on:click={() => (collapsed[g.id] = !collapsed[g.id])}
            >
              <span>{g.title}</span>
              <svg
                class="chev"
                class:rot={!isExpanded}
                width="14"
                height="14"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.75"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <polyline points="6 9 12 15 18 9" />
              </svg>
            </button>
            {#if isExpanded}
              <ul>
                {#each items as s}
                  <li>
                    <button
                      type="button"
                      class="nav-item"
                      class:active={s.id === current}
                      aria-current={s.id === current ? 'page' : undefined}
                      on:click={() => go(s.id)}
                    >
                      <span class="nav-ico" aria-hidden="true"><DocsIcon name={s.icon} size={15} /></span>
                      <span class="nav-label">{s.title}</span>
                      {#if s.agentView && agentFor(s.agentView)}
                        <span class="nav-dot" style="--c:{agentFor(s.agentView).color}" aria-hidden="true"></span>
                      {/if}
                    </button>
                  </li>
                {/each}
              </ul>
            {/if}
          </div>
        {/if}
      {/each}
      {#if q && !DOC_SECTIONS.some(matches)}
        <div class="nav-empty">ไม่พบ “{query}”</div>
      {/if}
    </aside>

    <!-- ── Content ── -->
    <main class="main" bind:this={mainEl} on:scroll={updateScrollMetrics}>
      {#key current}
        <article class="article">
          <nav class="crumbs" aria-label="เส้นทางเอกสาร">
            <button type="button" class="crumb-home" on:click={() => go('overview')} aria-label="หน้าแรก">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />
                <polyline points="9 22 9 12 15 12 15 22" />
              </svg>
            </button>
            <span class="crumb-sep" aria-hidden="true">/</span>
            <span>{group?.title}</span>
            <span class="crumb-sep" aria-hidden="true">/</span>
            <span class="crumb-on">{section.title}</span>
          </nav>

          <h1 class="title">
            <span class="title-ico" aria-hidden="true"><DocsIcon name={section.icon} size={22} /></span>
            <span>{section.title}</span>
          </h1>

          <!-- Compact Article Meta Strip -->
          <div class="meta-strip">
            <span class="meta-pill">{group?.title}</span>
            <span class="meta-item">
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <circle cx="12" cy="12" r="10" />
                <polyline points="12 6 12 12 16 14" />
              </svg>
              ~{readingMinutes} นาที
            </span>
            {#if sectionAgent}
              <span class="meta-agent" style="--c:{sectionAgent.color}">
                <span class="meta-agent-dot" aria-hidden="true"></span>
                {sectionAgent.badgeCode} · {sectionAgent.wavelength}
              </span>
            {/if}
          </div>

          <!-- Tablet/Mobile collapsible "On this page" bar (visible <= 1180px) -->
          {#if headings.length > 1}
            <div class="inline-toc">
              <button
                type="button"
                class="inline-toc-trigger"
                aria-expanded={mobileTocOpen}
                on:click={() => (mobileTocOpen = !mobileTocOpen)}
              >
                <span class="inline-toc-left">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <line x1="8" y1="6" x2="21" y2="6" />
                    <line x1="8" y1="12" x2="21" y2="12" />
                    <line x1="8" y1="18" x2="21" y2="18" />
                    <line x1="3" y1="6" x2="3.01" y2="6" />
                    <line x1="3" y1="12" x2="3.01" y2="12" />
                    <line x1="3" y1="18" x2="3.01" y2="18" />
                  </svg>
                  On this page
                  <span class="inline-toc-count">{headings.length}</span>
                </span>
                <svg
                  class="chev"
                  class:rot={!mobileTocOpen}
                  width="14"
                  height="14"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.75"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  aria-hidden="true"
                >
                  <polyline points="6 9 12 15 18 9" />
                </svg>
              </button>
              {#if mobileTocOpen}
                <div class="inline-toc-list">
                  {#each headings as h}
                    <button
                      type="button"
                      class:on={activeHeading === h.id}
                      aria-current={activeHeading === h.id ? 'location' : undefined}
                      on:click={() => go(current, h.id)}
                    >
                      {h.text}
                    </button>
                  {/each}
                </div>
              {/if}
            </div>
          {/if}

          {#each section.blocks as b, i}
            <div class="blk">
              {#if b.t === 'lead'}
                <p class="lead">{@html md(b.text)}</p>
              {:else if b.t === 'p'}
                <p class="prose-p">{@html md(b.text)}</p>
              {:else if b.t === 'h'}
                <h2 id={'doc-' + b.id} class="h2" class:first-h2={b.id === firstHeadingId}>
                  <a
                    href={'#docs/' + current + '/' + b.id}
                    aria-label={'คัดลอกลิงก์ไปยังหัวข้อ ' + b.text}
                    on:click|preventDefault={() => copyHeadingLink(b.id)}
                  >#</a>
                  <span>{b.text}</span>
                  {#if copiedAnchor === b.id}
                    <span class="anchor-copied">
                      <svg class="check-pop" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                        <polyline points="20 6 9 17 4 12" />
                      </svg>
                      คัดลอกลิงก์แล้ว
                    </span>
                  {/if}
                </h2>
              {:else if b.t === 'list'}
                <ul class="list">{#each b.items as it}<li>{@html md(it)}</li>{/each}</ul>
              {:else if b.t === 'steps'}
                <ol class="steps">
                  {#each b.items as st, n}
                    <li>
                      <span class="step-n">{n + 1}</span>
                      <div>
                        <b>{@html md(st.title)}</b>
                        <p>{@html md(st.text)}</p>
                      </div>
                    </li>
                  {/each}
                </ol>
              {:else if b.t === 'ui'}
                <div class="ui-ref">
                  <div class="ui-ref-title">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                      <rect x="3" y="3" width="18" height="18" rx="2" />
                      <line x1="3" y1="9" x2="21" y2="9" />
                      <line x1="9" y1="21" x2="9" y2="9" />
                    </svg>
                    <span>{b.title || 'ปุ่มและช่องบนหน้าจอ'}</span>
                  </div>
                  {#each b.items as u, n}
                    <div class="ui-row">
                      <span class="ui-n">{n + 1}</span>
                      <span class="ui-chip {u.k || 'btn'}">{u.b}</span>
                      <span class="ui-does">{@html md(u.d)}</span>
                    </div>
                  {/each}
                </div>
              {:else if b.t === 'callout'}
                <div class="callout {b.kind}">
                  <span class="callout-ico" aria-hidden="true">
                    {#if b.kind === 'warn'}
                      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
                        <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
                        <line x1="12" y1="9" x2="12" y2="13" />
                        <line x1="12" y1="17" x2="12.01" y2="17" />
                      </svg>
                    {:else if b.kind === 'tip'}
                      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
                        <path d="M9 18h6" />
                        <path d="M10 22h4" />
                        <path d="M15.09 14c.18-.98.65-1.74 1.41-2.5A4.65 4.65 0 0 0 18 8 6 6 0 0 0 6 8c0 1 .23 2.23 1.5 3.5A4.61 4.61 0 0 1 8.91 14" />
                      </svg>
                    {:else}
                      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
                        <circle cx="12" cy="12" r="10" />
                        <line x1="12" y1="16" x2="12" y2="12" />
                        <line x1="12" y1="8" x2="12.01" y2="8" />
                      </svg>
                    {/if}
                  </span>
                  <div>
                    <b>{b.kind === 'warn' ? 'ข้อควรระวัง' : b.kind === 'tip' ? 'เคล็ดลับ' : 'หมายเหตุ'}</b>
                    <p>{@html md(b.text)}</p>
                  </div>
                </div>
              {:else if b.t === 'code'}
                <div class="code">
                  <div class="code-bar">
                    <span class="dots" aria-hidden="true"><i></i><i></i><i></i></span>
                    <span class="code-lang">{b.lang}</span>
                    <button
                      type="button"
                      class="copy-btn"
                      class:copied={copied === current + i}
                      on:click={() => copy(b.code, current + i, 'คัดลอกโค้ดแล้ว')}
                    >
                      {#if copied === current + i}
                        <svg class="check-pop" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                          <polyline points="20 6 9 17 4 12" />
                        </svg>
                        <span>คัดลอกแล้ว</span>
                      {:else}
                        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                          <rect x="9" y="9" width="13" height="13" rx="2" ry="2" />
                          <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" />
                        </svg>
                        <span>คัดลอก</span>
                      {/if}
                    </button>
                  </div>
                  <pre><code>{b.code}</code></pre>
                </div>
              {:else if b.t === 'table'}
                <div class="table-wrap">
                  <table class:field-table={b.head && b.head.length === 3}>
                    <thead><tr>{#each b.head as h}<th>{h}</th>{/each}</tr></thead>
                    <tbody>{#each b.rows as r}<tr>{#each r as c}<td>{@html md(c)}</td>{/each}</tr>{/each}</tbody>
                  </table>
                </div>
              {:else if b.t === 'media'}
                {@const shots = mediaItems(b)}
                {#if shots.length}
                  <div class="media-grid" class:multi={shots.length > 1}>
                    {#each shots as m}
                      <figure class="media-frame">
                        <div class="media-bar">
                          <span class="dots" aria-hidden="true"><i></i><i></i><i></i></span>
                          {#if m.badge}
                            <span class="media-badge">{m.badge}</span>
                          {:else}
                            <span class="media-badge">หน้าจอระบบ</span>
                          {/if}
                          <span class="media-hint" aria-hidden="true">
                            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
                              <polyline points="15 3 21 3 21 9" />
                              <polyline points="9 21 3 21 3 15" />
                              <line x1="21" y1="3" x2="14" y2="10" />
                              <line x1="3" y1="21" x2="10" y2="14" />
                            </svg>
                            ขยายดูภาพเต็ม
                          </span>
                        </div>
                        <button
                          type="button"
                          class="media-trigger"
                          aria-label={'ขยายดูภาพเต็ม: ' + (m.alt || m.caption || 'ภาพหน้าจอระบบ')}
                          on:click={() => openLightbox(m)}
                        >
                          <img src={m.src} alt={m.alt || m.caption || ''} loading="lazy" />
                          <span class="media-zoom-pill" aria-hidden="true">
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
                              <circle cx="11" cy="11" r="8" />
                              <line x1="21" y1="21" x2="16.65" y2="16.65" />
                              <line x1="11" y1="8" x2="11" y2="14" />
                              <line x1="8" y1="11" x2="14" y2="11" />
                            </svg>
                            ขยายดูภาพเต็ม
                          </span>
                        </button>
                        {#if m.caption}
                          <figcaption class="media-cap">{@html md(m.caption)}</figcaption>
                        {/if}
                      </figure>
                    {/each}
                  </div>
                {/if}
              {:else if b.t === 'cards'}
                <div class="cards">
                  {#each b.items as c}
                    <div class="card tone-{c.tone || 'indigo'}">
                      <span class="card-ico" aria-hidden="true"><DocsIcon name={c.icon} size={18} /></span>
                      <b>{c.title}</b>
                      <p>{@html md(c.text)}</p>
                    </div>
                  {/each}
                </div>
              {:else if b.t === 'flow'}
                <div class="flow">
                  {#each b.items as f, n}
                    <div class="flow-node tone-{f.tone || 'indigo'}">
                      <span class="flow-ico" aria-hidden="true"><DocsIcon name={f.icon} size={20} /></span>
                      <b>{f.title}</b>
                      <small>{f.text}</small>
                    </div>
                    {#if n < b.items.length - 1}
                      <div class="flow-link" aria-hidden="true">
                        <svg width="18" height="14" viewBox="0 0 24 16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
                          <line x1="2" y1="8" x2="20" y2="8" />
                          <polyline points="14 3 20 8 14 13" />
                        </svg>
                      </div>
                    {/if}
                  {/each}
                </div>
              {:else if b.t === 'engines'}
                <div class="engines">
                  <div class="engines-title">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                      <rect x="4" y="4" width="16" height="16" rx="2" ry="2" />
                      <rect x="9" y="9" width="6" height="6" />
                      <line x1="9" y1="1" x2="9" y2="4" />
                      <line x1="15" y1="1" x2="15" y2="4" />
                      <line x1="9" y1="20" x2="9" y2="23" />
                      <line x1="15" y1="20" x2="15" y2="23" />
                      <line x1="20" y1="9" x2="23" y2="9" />
                      <line x1="20" y1="14" x2="23" y2="14" />
                      <line x1="1" y1="9" x2="4" y2="9" />
                      <line x1="1" y1="14" x2="4" y2="14" />
                    </svg>
                    <span>Engine เบื้องหลัง</span>
                  </div>
                  {#each b.items as e}
                    <div class="engine">
                      <b>{e.name}</b>
                      <code>{e.file}</code>
                      <span>{e.text}</span>
                    </div>
                  {/each}
                </div>
              {:else if b.t === 'agent'}
                {@const a = agentFor(b.view)}
                {#if a}
                  <div class="agent" style="--c:{a.color};--c2:{a.colorSecondary || a.color}">
                    <div class="agent-portrait">
                      <img src={a.portraitUrl} alt={a.doctorName} loading="lazy" />
                    </div>
                    <div class="agent-body">
                      <div class="agent-badge">{a.badgeCode} · {a.wavelength}</div>
                      <div class="agent-name">{a.doctorName}</div>
                      <div class="agent-role">{a.doctorEn} — {a.titleRole}</div>
                      <p>{a.roleDesc}</p>
                      <div class="agent-tags">{#each a.expertise as x}<span>{x}</span>{/each}</div>
                    </div>
                  </div>
                {/if}
              {:else if b.t === 'agentGrid'}
                <div class="agent-grid">
                  {#each SPECTRUM_AGENTS as a}
                    {@const s = sectionOfAgent(a)}
                    <button type="button" class="agent-tile" style="--c:{a.color}" on:click={() => s && go(s.id)}>
                      <img src={a.portraitUrl} alt={a.doctorName} loading="lazy" />
                      <span class="tile-badge">{a.badgeCode}</span>
                      <b>{a.doctorName}</b>
                      <small>{a.name}</small>
                      <span class="tile-desc">{a.roleDesc}</span>
                      <span class="tile-cta" aria-hidden="true">
                        ดูคู่มือ
                        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
                          <line x1="5" y1="12" x2="19" y2="12" />
                          <polyline points="12 5 19 12 12 19" />
                        </svg>
                      </span>
                    </button>
                  {/each}
                </div>
              {:else if b.t === 'arch'}
                <div class="arch">
                  <svg viewBox="0 0 760 430" role="img" aria-label="สถาปัตยกรรม Spectra QA">
                    <defs>
                      <linearGradient id="ag1" x1="0" x2="1"><stop offset="0" stop-color="#6366f1" /><stop offset="1" stop-color="#a855f7" /></linearGradient>
                      <linearGradient id="ag2" x1="0" x2="1"><stop offset="0" stop-color="#06b6d4" /><stop offset="1" stop-color="#6366f1" /></linearGradient>
                    </defs>
                    <!-- links -->
                    <g class="links">
                      <path d="M200 62 V108" /><path d="M560 62 V108" />
                      <path d="M380 150 V196" />
                      <path d="M380 238 L130 290" /><path d="M380 238 L290 290" /><path d="M380 238 L470 290" /><path d="M380 238 L630 290" />
                      <path d="M130 332 V368" /><path d="M630 332 V368" /><path d="M470 332 L560 368" /><path d="M290 332 L200 368" />
                      <path d="M560 150 L560 172 L380 172" />
                    </g>
                    <!-- clients -->
                    <g class="node"><rect x="100" y="22" width="200" height="40" rx="10" /><text x="200" y="47">เว็บ Spectra QA</text></g>
                    <g class="node alt"><rect x="460" y="22" width="200" height="40" rx="10" /><text x="560" y="47">Claude / Cursor</text></g>
                    <!-- edge -->
                    <g class="node"><rect x="100" y="108" width="200" height="42" rx="10" /><text x="200" y="134">nginx · Svelte 5</text></g>
                    <g class="node alt"><rect x="470" y="108" width="180" height="42" rx="10" /><text x="560" y="134">MCP Server :8000</text></g>
                    <path class="links solo" d="M200 150 L200 172 L380 172 L380 196" />
                    <!-- api -->
                    <g class="node core"><rect x="230" y="196" width="300" height="42" rx="12" /><text x="380" y="222">Flask API · JWT + RBAC · 13 Blueprints</text></g>
                    <!-- agents -->
                    <g class="node"><rect x="56" y="290" width="148" height="42" rx="10" /><text x="130" y="316">8 ดร. QA Agents</text></g>
                    <g class="node"><rect x="216" y="290" width="148" height="42" rx="10" /><text x="290" y="316">Master / Workflow</text></g>
                    <g class="node"><rect x="396" y="290" width="148" height="42" rx="10" /><text x="470" y="316">Playwright Runner</text></g>
                    <g class="node"><rect x="556" y="290" width="148" height="42" rx="10" /><text x="630" y="316">Security Engines</text></g>
                    <!-- data -->
                    <g class="node data"><rect x="40" y="368" width="180" height="42" rx="10" /><text x="130" y="394">Gemini flash-lite</text></g>
                    <g class="node data"><rect x="230" y="368" width="150" height="42" rx="10" /><text x="305" y="394">qa_agent_db</text></g>
                    <g class="node data"><rect x="390" y="368" width="200" height="42" rx="10" /><text x="490" y="394">ระบบที่ทดสอบ (Chromium)</text></g>
                    <g class="node data"><rect x="600" y="368" width="130" height="42" rx="10" /><text x="665" y="394">ZAP · Trivy</text></g>
                    <!-- moving telemetry packets (hidden under prefers-reduced-motion) -->
                    <circle class="pkt" r="3.5"><animateMotion dur="3.6s" repeatCount="indefinite" path="M200 62 V108 V150 L200 172 L380 172 L380 238 L470 290 L470 332 L560 368" /></circle>
                    <circle class="pkt b" r="3.5"><animateMotion dur="4.2s" begin="1s" repeatCount="indefinite" path="M560 62 V150 L560 172 L380 172 L380 238 L130 290 L130 332 L130 368" /></circle>
                    <circle class="pkt c" r="3"><animateMotion dur="4.8s" begin="2s" repeatCount="indefinite" path="M380 196 V238 L630 290 V332 V368" /></circle>
                  </svg>
                  <div class="arch-legend">
                    <span><i class="l0"></i>Client</span>
                    <span><i class="l2"></i>API</span>
                    <span><i class="l3"></i>Agents &amp; Engines</span>
                    <span><i class="l4"></i>AI · Data · Targets</span>
                  </div>
                </div>
              {:else if b.t === 'mcpTools'}
                <div class="mcp-list">
                  {#each b.items as m, n}
                    <div class="mcp-item" style="--c:{m.color}">
                      <div class="mcp-head">
                        <span class="mcp-dot" aria-hidden="true"></span>
                        <b>{m.menu}</b>
                        <small>{m.tools.length} tools</small>
                      </div>
                      <div class="mcp-prompt">
                        <svg class="mcp-prompt-ico" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                          <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
                        </svg>
                        <span>“{m.prompt}”</span>
                        <button
                          type="button"
                          class="copy-btn compact"
                          class:copied={copied === 'p' + n}
                          on:click={() => copy(m.prompt, 'p' + n, 'คัดลอกคำสั่ง MCP แล้ว')}
                        >
                          {#if copied === 'p' + n}
                            <svg class="check-pop" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                              <polyline points="20 6 9 17 4 12" />
                            </svg>
                            <span>คัดลอกแล้ว</span>
                          {:else}
                            <span>คัดลอก</span>
                          {/if}
                        </button>
                      </div>
                      <div class="mcp-tools">{#each m.tools as t}<code>{t}</code>{/each}</div>
                    </div>
                  {/each}
                </div>
              {/if}
            </div>
          {/each}

          <nav class="pager" aria-label="เปลี่ยนหน้าเอกสาร">
            {#if prev}
              <button type="button" class="pg" on:click={() => go(prev.id)}>
                <small>« ก่อนหน้า</small>
                <b>{prev.title}</b>
              </button>
            {:else}
              <span></span>
            {/if}
            {#if next}
              <button type="button" class="pg nx" on:click={() => go(next.id)}>
                <small>ถัดไป »</small>
                <b>{next.title}</b>
              </button>
            {/if}
          </nav>

          <div class="foot">ใช้ปุ่มลูกศร ← → เพื่อเปลี่ยนหน้า · กด / หรือ Ctrl K เพื่อค้นหา · Esc เพื่อปิด</div>
        </article>
      {/key}

      <footer class="site-foot">
        <div class="sf-top">
          <div class="sf-brand">
            <img src="/spectra-logo.png" alt="Spectra QA Logo" />
            <div>
              <b>Spectra QA</b>
              <span>Unified AI QA Automation &amp; Document Verification</span>
            </div>
          </div>
          <div class="sf-col">
            <h4>Learn</h4>
            <button type="button" on:click={() => go('overview')}>Overview</button>
            <button type="button" on:click={() => go('architecture')}>สถาปัตยกรรมระบบ</button>
            <button type="button" on:click={() => go('quickstart')}>เริ่มต้นใช้งาน</button>
          </div>
          <div class="sf-col">
            <h4>Menus</h4>
            <button type="button" on:click={() => go('qa-consult')}>QA Consult</button>
            <button type="button" on:click={() => go('qa-automation')}>QA Test Automation</button>
            <button type="button" on:click={() => go('qa-security')}>QA Security</button>
          </div>
          <div class="sf-col">
            <h4>MCP</h4>
            <button type="button" on:click={() => go('mcp-overview')}>MCP คืออะไร</button>
            <button type="button" on:click={() => go('mcp-connect')}>การเชื่อมต่อ</button>
            <button type="button" on:click={() => go('mcp-usage')}>ใช้กับแต่ละเมนู</button>
          </div>
          <div class="sf-col">
            <h4>Legal</h4>
            <button type="button" on:click={() => (legal = 'privacy')}>Privacy Policy</button>
            <button type="button" on:click={() => (legal = 'terms')}>Terms of Service</button>
            <button type="button" on:click={() => (legal = 'security')}>Security Architecture</button>
          </div>
        </div>
        <div class="sf-bottom">
          <span>&copy; {YEAR} Spectra QA System. All rights reserved.</span>
          <span class="sf-meta">v1.0.4 <i aria-hidden="true">·</i> Powered by Prism AI <i aria-hidden="true">·</i> <span class="sf-mcp"><McpLogo size={13} /> MCP Compatible</span></span>
        </div>
      </footer>

      {#if showBackToTop}
        <button
          type="button"
          class="back-top"
          on:click={scrollToTop}
          aria-label="กลับไปด้านบน"
          transition:fade={{ duration: 150 }}
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <line x1="12" y1="19" x2="12" y2="5" />
            <polyline points="5 12 12 5 19 12" />
          </svg>
          <span>ด้านบน</span>
        </button>
      {/if}
    </main>

    <!-- ── On this page ── -->
    <aside class="toc" aria-label="หัวข้อในหน้านี้">
      {#if headings.length}
        <div class="toc-title">On this page</div>
        <div class="toc-list">
          {#each headings as h}
            <button
              type="button"
              class:on={activeHeading === h.id}
              aria-current={activeHeading === h.id ? 'location' : undefined}
              on:click={() => go(current, h.id)}
            >
              {h.text}
            </button>
          {/each}
        </div>
      {:else}
        <div class="toc-title">ในหมวดนี้</div>
        <div class="toc-list">
          {#each DOC_SECTIONS.filter((s) => s.group === section.group) as s}
            <button
              type="button"
              class:on={s.id === current}
              aria-current={s.id === current ? 'page' : undefined}
              on:click={() => go(s.id)}
            >
              {s.title}
            </button>
          {/each}
        </div>
      {/if}
    </aside>
  </div>
</div>

{#if lightbox}
  <!-- svelte-ignore a11y_click_events_have_key_events a11y_no_noninteractive_element_interactions -->
  <div
    class="lightbox-backdrop"
    role="dialog"
    aria-modal="true"
    aria-label={lightbox.alt}
    on:click|self={closeLightbox}
  >
    <div class="lightbox-dialog">
      <div class="lightbox-head">
        <div class="lightbox-meta">
          {#if lightbox.badge}
            <span class="media-badge">{lightbox.badge}</span>
          {/if}
          <span class="lightbox-title">{lightbox.alt}</span>
        </div>
        <button type="button" class="icon-btn close" on:click={closeLightbox} aria-label="ปิดภาพขยาย" title="ปิด (Esc)">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <line x1="18" y1="6" x2="6" y2="18" />
            <line x1="6" y1="6" x2="18" y2="18" />
          </svg>
        </button>
      </div>
      <div class="lightbox-body">
        <img src={lightbox.src} alt={lightbox.alt} />
      </div>
      {#if lightbox.caption}
        <div class="lightbox-cap">{@html md(lightbox.caption)}</div>
      {/if}
    </div>
  </div>
{/if}

{#if legal}
  <LegalModal type={legal} on:close={() => (legal = null)} />
{/if}

<style>
  .sr-only {
    position: absolute;
    width: 1px;
    height: 1px;
    padding: 0;
    margin: -1px;
    overflow: hidden;
    clip: rect(0, 0, 0, 0);
    white-space: nowrap;
    border: 0;
  }

  .docs {
    position: fixed;
    inset: 0;
    z-index: 3000;
    display: flex;
    flex-direction: column;
    background: var(--bg-dark, #030409);
    color: var(--text-main, #f8fafc);
    font-family: var(--font-th, 'Prompt', sans-serif);
    overflow: hidden;
  }

  /* Calm, static radial spectrum wash (zero blur loops) */
  .backdrop-wash {
    position: absolute;
    inset: 0;
    pointer-events: none;
    background:
      radial-gradient(60% 45% at 12% 0%, rgba(99, 102, 241, 0.11), transparent 70%),
      radial-gradient(50% 40% at 88% 100%, rgba(168, 85, 247, 0.09), transparent 70%),
      radial-gradient(40% 35% at 52% 28%, rgba(6, 182, 212, 0.045), transparent 72%);
  }

  /* ── Top bar ── */
  .topbar {
    position: relative;
    z-index: 20;
    display: flex;
    align-items: center;
    gap: 16px;
    height: 60px;
    padding: 0 20px;
    background: var(--glass-bg, rgba(7, 11, 24, 0.78));
    backdrop-filter: var(--glass-blur, blur(16px));
    -webkit-backdrop-filter: var(--glass-blur, blur(16px));
    border-bottom: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
  }

  /* Focal Motion: Spectral Reading Progress Beam */
  .reading-beam {
    position: absolute;
    left: 0;
    right: 0;
    bottom: -1px;
    height: 2px;
    pointer-events: none;
    overflow: hidden;
  }
  .reading-beam span {
    display: block;
    width: 100%;
    height: 100%;
    transform-origin: left center;
    background: linear-gradient(90deg, var(--primary, #6366f1), var(--secondary, #a855f7), var(--accent, #06b6d4));
    transition: transform 110ms linear;
  }

  .brand {
    display: flex;
    align-items: center;
    gap: 10px;
    background: none;
    border: 0;
    padding: 4px 6px 4px 0;
    border-radius: var(--radius-sm, 8px);
    cursor: pointer;
    font-family: var(--font-en, 'Outfit', sans-serif);
    color: inherit;
  }
  .logo {
    display: grid;
    place-items: center;
    width: 32px;
    height: 32px;
  }
  .logo img {
    width: 28px;
    height: 28px;
    object-fit: contain;
  }
  .brand-name {
    font-weight: 700;
    font-size: 17px;
    color: var(--text-main, #f8fafc);
    letter-spacing: 0.02em;
  }
  .brand-tag {
    font-size: 11.5px;
    font-weight: 600;
    padding: 2px 9px;
    border-radius: 9999px;
    color: var(--primary-soft-text-hover, #c7d2fe);
    background: rgba(99, 102, 241, 0.16);
    border: 1px solid rgba(129, 140, 248, 0.35);
    letter-spacing: 0.03em;
  }

  .top-links {
    display: flex;
    gap: 4px;
    margin-left: 8px;
  }
  .top-links button {
    background: none;
    border: 0;
    color: var(--text-muted, #94a3b8);
    font: 500 13.5px var(--font-en, 'Outfit', sans-serif);
    padding: 7px 12px;
    border-radius: var(--radius-sm, 8px);
    cursor: pointer;
    transition: color 160ms ease, background-color 160ms ease;
  }
  .top-links button:hover {
    color: var(--text-main, #f8fafc);
    background: var(--glass-bg-hover, rgba(148, 180, 255, 0.06));
  }
  .top-links button.on {
    color: var(--primary-soft-text, #a5b4fc);
    background: rgba(99, 102, 241, 0.12);
  }

  /* Search + Dropdown */
  .search-wrap {
    position: relative;
    margin-left: auto;
    width: 300px;
  }
  .search {
    display: flex;
    align-items: center;
    gap: 8px;
    width: 100%;
    height: 36px;
    padding: 0 10px 0 12px;
    border-radius: var(--radius-md, 12px);
    background: rgba(10, 16, 36, 0.72);
    border: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
    transition: border-color 180ms ease, background-color 180ms ease, box-shadow 180ms ease;
  }
  .search:focus-within {
    border-color: rgba(129, 140, 248, 0.65);
    background: rgba(13, 20, 41, 0.92);
    box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.18);
  }
  .search-ico {
    flex: none;
    color: var(--text-dim, #8494aa);
  }
  .search input {
    flex: 1;
    min-width: 0;
    background: none;
    border: 0;
    outline: none;
    color: var(--text-main, #f8fafc);
    font: inherit;
    font-size: 13.5px;
  }
  .search input::placeholder {
    color: var(--text-dim, #8494aa);
  }
  .search kbd {
    flex: none;
    font: 500 11px var(--font-en, 'Outfit', sans-serif);
    color: var(--text-dim, #8494aa);
    border: 1px solid var(--glass-border-light, rgba(165, 196, 255, 0.18));
    border-radius: 6px;
    padding: 2px 6px;
    line-height: 1.2;
  }
  .search-count {
    flex: none;
    font: 600 11px var(--font-en, 'Outfit', sans-serif);
    font-variant-numeric: tabular-nums;
    color: var(--primary-soft-text, #a5b4fc);
    background: rgba(99, 102, 241, 0.16);
    padding: 2px 7px;
    border-radius: 9999px;
  }
  .search-clear {
    flex: none;
    display: grid;
    place-items: center;
    width: 24px;
    height: 24px;
    border: 0;
    border-radius: var(--radius-sm, 8px);
    background: transparent;
    color: var(--text-muted, #94a3b8);
    cursor: pointer;
    transition: color 140ms ease, background-color 140ms ease;
  }
  .search-clear:hover {
    color: var(--text-main, #f8fafc);
    background: rgba(148, 180, 255, 0.1);
  }

  .search-dropdown {
    position: absolute;
    top: calc(100% + 8px);
    right: 0;
    width: min(440px, calc(100vw - 24px));
    max-height: min(420px, 64vh);
    overflow-y: auto;
    padding: 6px;
    border-radius: var(--radius-md, 12px);
    background: var(--surface-card, #0d1429);
    border: 1px solid var(--glass-border-light, rgba(165, 196, 255, 0.18));
    box-shadow: 0 20px 50px rgba(2, 4, 12, 0.65);
    z-index: 40;
  }
  .sd-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 6px 10px 8px;
    font: 500 11.5px var(--font-en, 'Outfit', sans-serif);
    color: var(--text-dim, #8494aa);
    border-bottom: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
    margin-bottom: 4px;
  }
  .sd-hint {
    font-size: 11px;
  }
  .sd-item {
    display: block;
    width: 100%;
    text-align: left;
    background: transparent;
    border: 1px solid transparent;
    border-radius: var(--radius-sm, 8px);
    padding: 9px 10px;
    cursor: pointer;
    color: inherit;
    font: inherit;
    transition: background-color 140ms ease, border-color 140ms ease;
  }
  .sd-item.active,
  .sd-item:hover {
    background: rgba(99, 102, 241, 0.14);
    border-color: rgba(129, 140, 248, 0.28);
  }
  .sd-row {
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .sd-ico {
    display: inline-grid;
    place-items: center;
    width: 20px;
    height: 20px;
    color: var(--primary-soft-text, #a5b4fc);
  }
  .sd-title {
    font-weight: 600;
    font-size: 13.5px;
    color: var(--text-main, #f8fafc);
  }
  .sd-group {
    margin-left: auto;
    font: 500 11px var(--font-en, 'Outfit', sans-serif);
    color: var(--text-dim, #8494aa);
  }
  .sd-snippet {
    margin-top: 4px;
    padding-left: 21px;
    font-size: 12.5px;
    line-height: 1.5;
    color: var(--text-muted, #94a3b8);
    overflow: hidden;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    -webkit-box-orient: vertical;
  }
  .sd-empty {
    padding: 16px 12px;
    font-size: 13px;
    color: var(--text-muted, #94a3b8);
    text-align: center;
    line-height: 1.6;
  }

  .icon-btn {
    display: grid;
    place-items: center;
    flex: none;
    width: 36px;
    height: 36px;
    border-radius: var(--radius-sm, 8px);
    background: rgba(148, 180, 255, 0.04);
    border: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
    color: var(--text-muted, #94a3b8);
    cursor: pointer;
    transition: color 160ms ease, background-color 160ms ease, border-color 160ms ease, transform 180ms cubic-bezier(0.16, 1, 0.3, 1);
  }
  .icon-btn:hover {
    color: var(--text-main, #f8fafc);
    background: rgba(148, 180, 255, 0.1);
    border-color: var(--glass-border-light, rgba(165, 196, 255, 0.18));
  }
  .close:hover {
    background: rgba(244, 63, 94, 0.14);
    border-color: rgba(244, 63, 94, 0.4);
    color: var(--danger-soft-text-hover, #ffe4e6);
  }
  .hamb {
    display: none;
  }

  /* ── 3-Column Reading Deck ── */
  .layout {
    position: relative;
    z-index: 1;
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template-columns: 264px minmax(0, 1fr) 220px;
  }

  .nav-scrim {
    display: none;
  }

  /* ── Left navigation ── */
  .nav {
    overflow-y: auto;
    padding: 18px 12px 48px;
    border-right: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
    background: rgba(5, 8, 20, 0.62);
  }
  .nav-group {
    margin-bottom: 10px;
  }
  .nav-group-title {
    width: 100%;
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: none;
    border: 0;
    color: var(--text-main, #f8fafc);
    font: 600 12.5px var(--font-en, 'Outfit', sans-serif);
    letter-spacing: 0.04em;
    text-transform: uppercase;
    padding: 8px 10px;
    cursor: pointer;
    border-radius: var(--radius-sm, 8px);
    transition: background-color 150ms ease, color 150ms ease;
  }
  .nav-group-title:hover {
    background: var(--glass-bg-hover, rgba(148, 180, 255, 0.06));
  }
  .chev {
    flex: none;
    color: var(--text-dim, #8494aa);
    transition: transform 180ms cubic-bezier(0.16, 1, 0.3, 1);
  }
  .chev.rot {
    transform: rotate(-90deg);
  }
  .nav ul {
    list-style: none;
    margin: 2px 0 6px;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  .nav-item {
    position: relative;
    width: 100%;
    display: flex;
    align-items: center;
    gap: 9px;
    text-align: left;
    background: transparent;
    border: 1px solid transparent;
    color: var(--text-muted, #94a3b8);
    font: inherit;
    font-size: 13.5px;
    line-height: 1.4;
    padding: 8px 12px;
    border-radius: var(--radius-md, 12px);
    cursor: pointer;
    transition: color 160ms ease, background-color 160ms ease, border-color 160ms ease, transform 180ms cubic-bezier(0.16, 1, 0.3, 1);
  }
  .nav-item:hover {
    color: var(--text-main, #f8fafc);
    background: var(--glass-bg-hover, rgba(148, 180, 255, 0.06));
    transform: translateX(2px);
  }
  .nav-item.active {
    color: var(--text-main, #f8fafc);
    font-weight: 500;
    background: rgba(99, 102, 241, 0.15);
    border-color: rgba(99, 102, 241, 0.3);
  }
  /* DESIGN.md: 4px left gradient bar on active sidebar navigation items */
  .nav-item.active::before {
    content: '';
    position: absolute;
    left: 0;
    top: 7px;
    bottom: 7px;
    width: 4px;
    border-radius: 0 4px 4px 0;
    background: var(--gradient-main, linear-gradient(135deg, #6366f1, #a855f7));
  }
  .nav-ico {
    flex: none;
    display: inline-grid;
    place-items: center;
    width: 18px;
    height: 18px;
    color: var(--text-dim, #8494aa);
  }
  .nav-item.active .nav-ico {
    color: var(--primary-soft-text, #a5b4fc);
  }
  .nav-label {
    flex: 1;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .nav-dot {
    flex: none;
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--c);
  }
  .nav-empty {
    color: var(--text-dim, #8494aa);
    font-size: 13px;
    padding: 12px 10px;
  }

  /* ── Content stage ── */
  .main {
    position: relative;
    overflow-y: auto;
    scroll-behavior: smooth;
  }
  .article {
    max-width: 820px;
    margin: 0 auto;
    padding: 32px 40px 64px;
    animation: articleIn 220ms cubic-bezier(0.16, 1, 0.3, 1) both;
  }
  @keyframes articleIn {
    from {
      opacity: 0;
      transform: translateY(8px);
    }
    to {
      opacity: 1;
      transform: translateY(0);
    }
  }

  .crumbs {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    font: 500 12.5px var(--font-en, 'Outfit', sans-serif);
    color: var(--text-dim, #8494aa);
    margin-bottom: 14px;
  }
  .crumb-home {
    display: inline-grid;
    place-items: center;
    width: 24px;
    height: 24px;
    border-radius: var(--radius-sm, 8px);
    background: none;
    border: 0;
    color: var(--text-muted, #94a3b8);
    cursor: pointer;
    transition: color 150ms ease, background-color 150ms ease;
  }
  .crumb-home:hover {
    color: var(--text-main, #f8fafc);
    background: var(--glass-bg-hover, rgba(148, 180, 255, 0.06));
  }
  .crumb-sep {
    color: var(--text-dim, #8494aa);
    opacity: 0.65;
  }
  .crumb-on {
    color: var(--primary-soft-text, #a5b4fc);
  }

  .title {
    display: flex;
    align-items: center;
    gap: 14px;
    font: 700 32px/1.2 var(--font-en, 'Outfit', sans-serif);
    color: var(--text-main, #f8fafc);
    margin: 0 0 14px;
    letter-spacing: -0.03em;
    text-wrap: balance;
  }
  .title-ico {
    flex: none;
    display: grid;
    place-items: center;
    width: 44px;
    height: 44px;
    border-radius: var(--radius-md, 12px);
    font-size: 20px;
    background: linear-gradient(135deg, rgba(99, 102, 241, 0.2), rgba(168, 85, 247, 0.1));
    border: 1px solid rgba(129, 140, 248, 0.3);
    color: var(--primary-soft-text-hover, #c7d2fe);
  }

  /* Compact Article Meta Strip */
  .meta-strip {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px;
    margin: 0 0 24px;
    padding-bottom: 18px;
    border-bottom: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
    font: 500 12px var(--font-en, 'Outfit', sans-serif);
  }
  .meta-pill {
    padding: 3px 10px;
    border-radius: 9999px;
    color: var(--primary-soft-text, #a5b4fc);
    background: rgba(99, 102, 241, 0.12);
    border: 1px solid rgba(129, 140, 248, 0.25);
  }
  .meta-item {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    color: var(--text-muted, #94a3b8);
    font-variant-numeric: tabular-nums;
  }
  .meta-agent {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 3px 10px;
    border-radius: 9999px;
    color: var(--text-main, #f8fafc);
    background: color-mix(in srgb, var(--c) 14%, transparent);
    border: 1px solid color-mix(in srgb, var(--c) 35%, transparent);
    letter-spacing: 0.03em;
  }
  .meta-agent-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--c);
  }

  /* Inline collapsible TOC for <= 1180px */
  .inline-toc {
    display: none;
    margin: 0 0 24px;
    border-radius: var(--radius-md, 12px);
    background: var(--surface-card, #0d1429);
    border: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
    overflow: hidden;
  }
  .inline-toc-trigger {
    width: 100%;
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 10px 14px;
    background: none;
    border: 0;
    color: var(--text-main, #f8fafc);
    font: 600 12.5px var(--font-en, 'Outfit', sans-serif);
    cursor: pointer;
  }
  .inline-toc-left {
    display: inline-flex;
    align-items: center;
    gap: 8px;
  }
  .inline-toc-count {
    font-size: 11px;
    font-variant-numeric: tabular-nums;
    padding: 1px 7px;
    border-radius: 9999px;
    color: var(--primary-soft-text, #a5b4fc);
    background: rgba(99, 102, 241, 0.15);
  }
  .inline-toc-list {
    display: flex;
    flex-direction: column;
    padding: 4px 10px 10px;
    border-top: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
  }
  .inline-toc-list button {
    text-align: left;
    background: none;
    border: 0;
    padding: 6px 8px;
    border-radius: var(--radius-sm, 8px);
    color: var(--text-muted, #94a3b8);
    font: inherit;
    font-size: 13px;
    cursor: pointer;
    transition: color 140ms ease, background-color 140ms ease;
  }
  .inline-toc-list button:hover,
  .inline-toc-list button.on {
    color: var(--primary-soft-text-hover, #c7d2fe);
    background: rgba(99, 102, 241, 0.12);
  }

  /* Blocks: always visible immediately (no opacity: 0 scroll trapping) */
  .blk {
    opacity: 1;
  }

  /* Constrained reading measure for prose (65-72ch) */
  .lead {
    max-width: 72ch;
    font-size: 15.5px;
    line-height: 1.8;
    color: #e2e8f0;
    margin: 0 0 20px;
  }
  .prose-p {
    max-width: 72ch;
    line-height: 1.75;
    font-size: 14.5px;
    color: #cbd5e1;
    margin: 0 0 14px;
  }
  :global(.docs code) {
    font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Consolas, monospace;
    font-size: 0.86em;
    padding: 2px 6px;
    border-radius: 6px;
    background: rgba(99, 102, 241, 0.14);
    color: var(--primary-soft-text-hover, #c7d2fe);
  }
  :global(.docs strong) {
    color: var(--text-main, #f8fafc);
    font-weight: 600;
  }

  .h2 {
    position: relative;
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    font: 600 21px/1.3 var(--font-th, 'Prompt', sans-serif);
    color: var(--text-main, #f8fafc);
    margin: 40px 0 14px;
    padding-top: 24px;
    border-top: 1px solid rgba(148, 180, 255, 0.08);
    scroll-margin-top: 24px;
    text-wrap: balance;
  }
  .h2.first-h2 {
    margin-top: 28px;
    padding-top: 0;
    border-top: 0;
  }
  .h2 a {
    position: absolute;
    left: -22px;
    color: var(--primary-soft-text, #a5b4fc);
    text-decoration: none;
    opacity: 0;
    font-family: var(--font-en, 'Outfit', sans-serif);
    transition: opacity 150ms ease, color 150ms ease;
  }
  .h2:hover a,
  .h2 a:focus-visible {
    opacity: 1;
  }
  .anchor-copied {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font: 500 11.5px var(--font-th, 'Prompt', sans-serif);
    color: var(--success-soft-text, #6ee7b7);
    background: rgba(16, 185, 129, 0.12);
    border: 1px solid rgba(52, 211, 153, 0.35);
    padding: 2px 9px;
    border-radius: 9999px;
  }

  .list {
    max-width: 72ch;
    margin: 0 0 18px;
    padding-left: 4px;
    list-style: none;
  }
  .list li {
    position: relative;
    padding: 5px 0 5px 22px;
    line-height: 1.75;
    font-size: 14.5px;
    color: #cbd5e1;
  }
  .list li::before {
    content: '';
    position: absolute;
    left: 4px;
    top: 15px;
    width: 6px;
    height: 6px;
    border-radius: 2px;
    transform: rotate(45deg);
    background: linear-gradient(135deg, var(--primary, #6366f1), var(--accent, #06b6d4));
  }

  /* Steps */
  .steps {
    max-width: 72ch;
    list-style: none;
    padding: 0;
    margin: 8px 0 22px;
    position: relative;
  }
  .steps::before {
    content: '';
    position: absolute;
    left: 15px;
    top: 16px;
    bottom: 16px;
    width: 2px;
    background: linear-gradient(180deg, var(--primary, #6366f1), var(--secondary, #a855f7), var(--accent, #06b6d4));
    opacity: 0.45;
  }
  .steps li {
    position: relative;
    display: flex;
    gap: 14px;
    padding: 10px 0 14px;
  }
  .step-n {
    flex: none;
    position: relative;
    z-index: 1;
    display: grid;
    place-items: center;
    width: 32px;
    height: 32px;
    border-radius: 50%;
    font: 700 13px var(--font-en, 'Outfit', sans-serif);
    font-variant-numeric: tabular-nums;
    color: #ffffff;
    background: var(--gradient-main, linear-gradient(135deg, #6366f1, #a855f7));
    box-shadow: 0 0 0 4px var(--bg-dark, #030409);
  }
  .steps b {
    display: block;
    color: var(--text-main, #f8fafc);
    font-size: 15px;
    margin: 4px 0 4px;
  }
  .steps p {
    margin: 0;
    color: #cbd5e1;
    font-size: 14px;
    line-height: 1.75;
  }

  /* UI Button Reference */
  .ui-ref {
    margin: 10px 0 24px;
    border-radius: var(--radius-md, 12px);
    border: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
    background: var(--surface-card, #0d1429);
    overflow: hidden;
  }
  .ui-ref-title {
    display: flex;
    gap: 8px;
    align-items: center;
    padding: 11px 16px;
    font: 600 13px var(--font-en, 'Outfit', sans-serif);
    color: var(--primary-soft-text-hover, #c7d2fe);
    background: rgba(99, 102, 241, 0.08);
    border-bottom: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
  }
  .ui-row {
    display: grid;
    grid-template-columns: 26px minmax(150px, max-content) 1fr;
    gap: 12px;
    align-items: start;
    padding: 10px 16px;
    border-top: 1px solid rgba(148, 180, 255, 0.06);
    transition: background-color 150ms ease;
  }
  .ui-row:first-of-type {
    border-top: 0;
  }
  .ui-row:hover {
    background: rgba(99, 102, 241, 0.06);
  }
  .ui-n {
    display: grid;
    place-items: center;
    width: 22px;
    height: 22px;
    border-radius: 50%;
    font: 600 11px var(--font-en, 'Outfit', sans-serif);
    font-variant-numeric: tabular-nums;
    color: var(--primary-soft-text, #a5b4fc);
    border: 1px solid rgba(129, 140, 248, 0.35);
    margin-top: 2px;
  }
  .ui-chip {
    justify-self: start;
    max-width: 260px;
    font-size: 12.5px;
    line-height: 1.45;
    padding: 3px 10px;
    border-radius: var(--radius-sm, 8px);
    color: #e0e7ff;
    background: rgba(99, 102, 241, 0.2);
    border: 1px solid rgba(129, 140, 248, 0.4);
  }
  .ui-chip.field {
    background: rgba(148, 180, 255, 0.05);
    border: 1px dashed rgba(148, 163, 184, 0.5);
    color: #e2e8f0;
  }
  .ui-chip.tab {
    background: rgba(6, 182, 212, 0.12);
    border-color: rgba(34, 211, 238, 0.42);
    color: #a5f3fc;
  }
  .ui-chip.danger {
    background: rgba(244, 63, 94, 0.12);
    border-color: rgba(251, 113, 133, 0.45);
    color: var(--danger-soft-text-hover, #ffe4e6);
  }
  .ui-does {
    font-size: 13.5px;
    line-height: 1.65;
    color: #cbd5e1;
  }

  /* Callouts (no shine loop, no side-tab border) */
  .callout {
    max-width: 72ch;
    display: flex;
    gap: 12px;
    align-items: flex-start;
    padding: 14px 16px;
    margin: 16px 0 20px;
    border-radius: var(--radius-md, 12px);
    border: 1px solid;
  }
  .callout b {
    display: block;
    font-size: 13px;
    margin-bottom: 3px;
  }
  .callout p {
    margin: 0;
    font-size: 14px;
    line-height: 1.7;
    color: #e2e8f0;
  }
  .callout-ico {
    flex: none;
    margin-top: 2px;
  }
  .callout.tip {
    background: rgba(16, 185, 129, 0.07);
    border-color: rgba(52, 211, 153, 0.3);
  }
  .callout.tip b,
  .callout.tip .callout-ico {
    color: var(--success-soft-text, #6ee7b7);
  }
  .callout.warn {
    background: rgba(245, 158, 11, 0.07);
    border-color: rgba(251, 191, 36, 0.32);
  }
  .callout.warn b,
  .callout.warn .callout-ico {
    color: var(--warning-soft-text, #fcd34d);
  }
  .callout.info {
    background: rgba(99, 102, 241, 0.08);
    border-color: rgba(129, 140, 248, 0.3);
  }
  .callout.info b,
  .callout.info .callout-ico {
    color: var(--primary-soft-text, #a5b4fc);
  }

  /* Code blocks */
  .code {
    margin: 10px 0 20px;
    border-radius: var(--radius-md, 12px);
    overflow: hidden;
    border: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
    background: var(--bg, #050814);
  }
  .code-bar {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 8px 14px;
    background: rgba(148, 180, 255, 0.04);
    border-bottom: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
    font: 500 12px var(--font-en, 'Outfit', sans-serif);
    color: var(--text-dim, #8494aa);
  }
  .dots {
    display: flex;
    gap: 5px;
  }
  .dots i {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: rgba(244, 63, 94, 0.75);
  }
  .dots i:nth-child(2) {
    background: rgba(245, 158, 11, 0.75);
  }
  .dots i:nth-child(3) {
    background: rgba(16, 185, 129, 0.75);
  }
  .code-lang {
    letter-spacing: 0.03em;
  }
  .code pre {
    margin: 0;
    padding: 16px;
    overflow-x: auto;
    font-size: 13px;
    line-height: 1.65;
    color: #e2e8f0;
  }
  .code pre code {
    background: none;
    padding: 0;
    color: inherit;
    font-size: inherit;
  }

  /* Tactile Copy Button (shared by code blocks & MCP prompts) */
  .copy-btn {
    margin-left: auto;
    display: inline-flex;
    align-items: center;
    gap: 5px;
    flex: none;
    background: rgba(99, 102, 241, 0.12);
    border: 1px solid rgba(129, 140, 248, 0.3);
    color: var(--primary-soft-text-hover, #c7d2fe);
    border-radius: var(--radius-sm, 8px);
    padding: 4px 10px;
    font: 500 12px var(--font-th, 'Prompt', sans-serif);
    cursor: pointer;
    transition: color 150ms ease, background-color 150ms ease, border-color 150ms ease, transform 120ms ease;
  }
  .copy-btn:hover {
    background: rgba(99, 102, 241, 0.22);
    border-color: rgba(129, 140, 248, 0.55);
  }
  .copy-btn:active {
    transform: scale(0.97);
  }
  .copy-btn.copied {
    background: rgba(16, 185, 129, 0.14);
    border-color: rgba(52, 211, 153, 0.48);
    color: var(--success-soft-text, #6ee7b7);
  }
  .copy-btn.compact {
    padding: 3px 9px;
    font-size: 11.5px;
  }
  .check-pop {
    animation: checkPop 160ms cubic-bezier(0.16, 1, 0.3, 1) both;
  }
  @keyframes checkPop {
    from {
      opacity: 0;
      transform: scale(0.65);
    }
    to {
      opacity: 1;
      transform: scale(1);
    }
  }

  /* Tables */
  .table-wrap {
    overflow-x: auto;
    margin: 8px 0 22px;
    border-radius: var(--radius-md, 12px);
    border: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
    background: var(--surface-card, #0d1429);
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13.5px;
  }
  th {
    text-align: left;
    font: 600 12.5px var(--font-en, 'Outfit', sans-serif);
    color: var(--primary-soft-text, #a5b4fc);
    background: rgba(99, 102, 241, 0.08);
    padding: 11px 14px;
    letter-spacing: 0.02em;
  }
  td {
    padding: 11px 14px;
    border-top: 1px solid rgba(148, 180, 255, 0.07);
    vertical-align: top;
    line-height: 1.65;
    color: #cbd5e1;
    font-variant-numeric: tabular-nums;
  }
  tbody tr {
    transition: background-color 140ms ease;
  }
  tbody tr:hover {
    background: rgba(148, 180, 255, 0.04);
  }
  table.field-table th:first-child,
  table.field-table td:first-child {
    width: 26%;
    min-width: 150px;
  }
  table.field-table th:nth-child(2),
  table.field-table td:nth-child(2) {
    width: 22%;
    min-width: 130px;
    color: var(--text-muted, #94a3b8);
    font-size: 13px;
  }
  table.field-table td:first-child {
    color: var(--text-main, #f8fafc);
    font-weight: 500;
  }
  table.field-table tbody tr:nth-child(even) {
    background: rgba(148, 180, 255, 0.02);
  }
  table.field-table tbody tr:nth-child(even):hover {
    background: rgba(148, 180, 255, 0.05);
  }

  /* Media / Real Screenshots + Lightbox */
  .media-grid {
    display: grid;
    grid-template-columns: 1fr;
    gap: 16px;
    margin: 14px 0 24px;
  }
  .media-grid.multi {
    grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
  }
  .media-frame {
    margin: 0;
    border-radius: var(--radius-md, 12px);
    overflow: hidden;
    background: var(--surface-card, #0d1429);
    border: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
    transition: border-color 180ms ease, box-shadow 200ms ease;
  }
  .media-frame:hover {
    border-color: rgba(129, 140, 248, 0.42);
    box-shadow: 0 12px 32px rgba(2, 4, 12, 0.5);
  }
  .media-bar {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 8px 14px;
    background: rgba(148, 180, 255, 0.04);
    border-bottom: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
  }
  .media-badge {
    font: 600 11.5px var(--font-th, 'Prompt', sans-serif);
    color: var(--primary-soft-text-hover, #c7d2fe);
    background: rgba(99, 102, 241, 0.16);
    border: 1px solid rgba(129, 140, 248, 0.3);
    padding: 2px 9px;
    border-radius: 9999px;
  }
  .media-hint {
    margin-left: auto;
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font: 500 11.5px var(--font-th, 'Prompt', sans-serif);
    color: var(--text-dim, #8494aa);
    transition: color 160ms ease;
  }
  .media-frame:hover .media-hint {
    color: var(--primary-soft-text, #a5b4fc);
  }
  .media-trigger {
    position: relative;
    display: block;
    width: 100%;
    padding: 0;
    border: 0;
    background: var(--bg, #050814);
    cursor: zoom-in;
    overflow: hidden;
  }
  .media-trigger img {
    display: block;
    width: 100%;
    height: auto;
    transition: transform 240ms cubic-bezier(0.16, 1, 0.3, 1);
  }
  .media-trigger:hover img,
  .media-trigger:focus-visible img {
    transform: scale(1.012);
  }
  .media-zoom-pill {
    position: absolute;
    right: 12px;
    bottom: 12px;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 6px 12px;
    border-radius: 9999px;
    background: rgba(5, 8, 20, 0.86);
    border: 1px solid rgba(129, 140, 248, 0.45);
    color: var(--text-main, #f8fafc);
    font: 500 12px var(--font-th, 'Prompt', sans-serif);
    opacity: 0;
    transform: translateY(4px);
    transition: opacity 160ms ease, transform 180ms cubic-bezier(0.16, 1, 0.3, 1);
    pointer-events: none;
  }
  .media-trigger:hover .media-zoom-pill,
  .media-trigger:focus-visible .media-zoom-pill {
    opacity: 1;
    transform: translateY(0);
  }
  .media-cap {
    padding: 10px 14px;
    font-size: 13px;
    line-height: 1.6;
    color: var(--text-muted, #94a3b8);
    border-top: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
    background: rgba(5, 8, 20, 0.45);
  }

  /* Click-to-Zoom Lightbox Modal */
  .lightbox-backdrop {
    position: fixed;
    inset: 0;
    z-index: 3100;
    display: grid;
    place-items: center;
    padding: 20px;
    background: rgba(3, 4, 9, 0.86);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    animation: lbFade 160ms ease-out both;
  }
  @keyframes lbFade {
    from { opacity: 0; }
    to { opacity: 1; }
  }
  .lightbox-dialog {
    width: min(94vw, 1360px);
    max-height: 92vh;
    display: flex;
    flex-direction: column;
    border-radius: var(--radius-lg, 20px);
    overflow: hidden;
    background: var(--surface-card, #0d1429);
    border: 1px solid var(--glass-border-light, rgba(165, 196, 255, 0.22));
    box-shadow: 0 24px 64px rgba(2, 4, 12, 0.78);
    animation: lbIn 180ms cubic-bezier(0.16, 1, 0.3, 1) both;
  }
  @keyframes lbIn {
    from {
      opacity: 0;
      transform: scale(0.98);
    }
    to {
      opacity: 1;
      transform: scale(1);
    }
  }
  .lightbox-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 12px 16px;
    background: rgba(5, 8, 20, 0.72);
    border-bottom: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
  }
  .lightbox-meta {
    display: flex;
    align-items: center;
    gap: 10px;
    min-width: 0;
  }
  .lightbox-title {
    font-size: 13.5px;
    font-weight: 500;
    color: var(--text-main, #f8fafc);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .lightbox-body {
    flex: 1;
    min-height: 0;
    display: grid;
    place-items: center;
    padding: 16px;
    background: var(--bg-dark, #030409);
    overflow: auto;
  }
  .lightbox-body img {
    max-width: 100%;
    max-height: 76vh;
    width: auto;
    height: auto;
    object-fit: contain;
    border-radius: var(--radius-sm, 8px);
    border: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
  }
  .lightbox-cap {
    padding: 12px 18px;
    font-size: 13.5px;
    line-height: 1.6;
    color: #cbd5e1;
    background: rgba(5, 8, 20, 0.72);
    border-top: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
  }

  /* Spectral Icon Tone System (shared by .card and .flow-node) */
  .tone-indigo { --tone: #818cf8; --tone-bg: rgba(99, 102, 241, 0.14); --tone-bd: rgba(129, 140, 248, 0.32); }
  .tone-violet { --tone: #c084fc; --tone-bg: rgba(168, 85, 247, 0.14); --tone-bd: rgba(192, 132, 252, 0.32); }
  .tone-cyan   { --tone: #22d3ee; --tone-bg: rgba(6, 182, 212, 0.13);  --tone-bd: rgba(34, 211, 238, 0.32); }
  .tone-emerald{ --tone: #34d399; --tone-bg: rgba(16, 185, 129, 0.13); --tone-bd: rgba(52, 211, 153, 0.32); }
  .tone-amber  { --tone: #fbbf24; --tone-bg: rgba(245, 158, 11, 0.13); --tone-bd: rgba(251, 191, 36, 0.32); }
  .tone-rose   { --tone: #fb7185; --tone-bg: rgba(244, 63, 94, 0.13);  --tone-bd: rgba(251, 113, 133, 0.32); }

  /* Cards */
  .cards {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
    gap: 12px;
    margin: 8px 0 22px;
  }
  .card {
    padding: 16px;
    border-radius: var(--radius-md, 12px);
    background: var(--surface-card, #0d1429);
    border: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
    transition: transform 200ms cubic-bezier(0.16, 1, 0.3, 1), border-color 180ms ease, background-color 180ms ease, box-shadow 200ms ease;
  }
  .card:hover {
    transform: translateY(-2px);
    background: var(--surface-card-hover, #131c38);
    border-color: var(--tone-bd, rgba(129, 140, 248, 0.38));
    box-shadow: 0 10px 26px color-mix(in srgb, var(--tone, #818cf8) 14%, rgba(2, 4, 12, 0.45));
  }
  .card-ico {
    display: inline-grid;
    place-items: center;
    width: 36px;
    height: 36px;
    border-radius: var(--radius-sm, 8px);
    color: var(--tone, var(--primary-soft-text, #a5b4fc));
    background: var(--tone-bg, rgba(99, 102, 241, 0.14));
    border: 1px solid var(--tone-bd, rgba(129, 140, 248, 0.3));
    margin-bottom: 2px;
  }
  .card b {
    display: block;
    margin: 10px 0 4px;
    color: var(--text-main, #f8fafc);
    font-family: var(--font-en, 'Outfit', sans-serif);
    font-size: 14.5px;
  }
  .card p {
    margin: 0;
    font-size: 13px;
    color: var(--text-muted, #94a3b8);
    line-height: 1.6;
  }

  /* Flow */
  .flow {
    display: flex;
    align-items: stretch;
    margin: 12px 0 24px;
    overflow-x: auto;
    padding: 4px 2px 8px;
    gap: 2px;
  }
  .flow-node {
    flex: 1 1 0;
    min-width: 112px;
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
    padding: 15px 10px 14px;
    border-radius: var(--radius-md, 12px);
    background: var(--surface-card, #0d1429);
    border: 1px solid var(--glass-border-light, rgba(165, 196, 255, 0.18));
    transition: border-color 180ms ease, background-color 180ms ease, transform 200ms cubic-bezier(0.16, 1, 0.3, 1), box-shadow 200ms ease;
  }
  .flow-node:hover {
    background: var(--surface-card-hover, #131c38);
    border-color: var(--tone-bd, rgba(129, 140, 248, 0.45));
    transform: translateY(-2px);
    box-shadow: 0 10px 24px color-mix(in srgb, var(--tone, #818cf8) 16%, rgba(2, 4, 12, 0.48));
  }
  .flow-ico {
    display: grid;
    place-items: center;
    width: 42px;
    height: 42px;
    border-radius: var(--radius-md, 12px);
    margin-bottom: 10px;
    color: var(--tone, var(--primary-soft-text, #a5b4fc));
    background: var(--tone-bg, rgba(99, 102, 241, 0.14));
    border: 1px solid var(--tone-bd, rgba(129, 140, 248, 0.32));
  }
  .flow-node b {
    display: block;
    color: var(--text-main, #f8fafc);
    font-size: 13.5px;
    margin-bottom: 2px;
  }
  .flow-node small {
    color: var(--text-muted, #94a3b8);
    font-size: 12px;
    line-height: 1.45;
  }
  .flow-link {
    flex: 0 0 22px;
    display: grid;
    place-items: center;
    color: var(--primary-soft-text, #a5b4fc);
    opacity: 0.7;
    transition: transform 200ms cubic-bezier(0.16, 1, 0.3, 1), opacity 180ms ease;
  }
  .flow:hover .flow-link {
    transform: translateX(2px);
    opacity: 1;
  }

  /* Engines */
  .engines {
    margin: 10px 0 22px;
    padding: 14px 16px;
    border-radius: var(--radius-md, 12px);
    background: rgba(6, 182, 212, 0.05);
    border: 1px dashed rgba(34, 211, 238, 0.3);
  }
  .engines-title {
    display: flex;
    align-items: center;
    gap: 7px;
    font: 600 12.5px var(--font-en, 'Outfit', sans-serif);
    color: #67e8f9;
    margin-bottom: 10px;
  }
  .engine {
    display: grid;
    grid-template-columns: 210px 1fr;
    column-gap: 14px;
    row-gap: 3px;
    padding: 8px 0;
    border-top: 1px solid rgba(148, 180, 255, 0.07);
    font-size: 13.5px;
  }
  .engine:first-of-type {
    border-top: 0;
  }
  .engine b {
    color: var(--text-main, #f8fafc);
  }
  .engine code {
    grid-column: 1;
    justify-self: start;
    font-size: 11.5px;
  }
  .engine span {
    grid-column: 2;
    grid-row: 1 / span 2;
    color: var(--text-muted, #94a3b8);
    line-height: 1.65;
  }

  /* Agent card (calm, flat-by-default, no spinning conic or ping) */
  .agent {
    display: flex;
    gap: 18px;
    padding: 18px;
    margin: 10px 0 22px;
    border-radius: var(--radius-lg, 20px);
    background: linear-gradient(135deg, color-mix(in srgb, var(--c) 12%, var(--surface-card, #0d1429)), var(--surface-card, #0d1429) 62%);
    border: 1px solid color-mix(in srgb, var(--c) 38%, var(--glass-border));
  }
  .agent-portrait {
    flex: none;
    width: 88px;
    height: 88px;
  }
  .agent-portrait img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    border-radius: 50%;
    border: 2px solid var(--c);
  }
  .agent-badge {
    font: 600 11.5px var(--font-en, 'Outfit', sans-serif);
    letter-spacing: 0.05em;
    color: var(--c);
  }
  .agent-name {
    font-size: 19px;
    font-weight: 600;
    color: var(--text-main, #f8fafc);
    margin: 3px 0;
  }
  .agent-role {
    font: 12.5px var(--font-en, 'Outfit', sans-serif);
    color: var(--text-muted, #94a3b8);
    margin-bottom: 8px;
  }
  .agent-body p {
    margin: 0 0 10px;
    font-size: 14px;
    color: #cbd5e1;
    line-height: 1.65;
  }
  .agent-tags {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }
  .agent-tags span {
    font-size: 11.5px;
    padding: 3px 10px;
    border-radius: 9999px;
    color: var(--text-main, #f8fafc);
    background: color-mix(in srgb, var(--c) 16%, transparent);
    border: 1px solid color-mix(in srgb, var(--c) 35%, transparent);
  }

  /* Agent Grid */
  .agent-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(185px, 1fr));
    gap: 12px;
    margin: 10px 0 22px;
  }
  .agent-tile {
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
    gap: 4px;
    padding: 18px 14px 14px;
    border-radius: var(--radius-md, 12px);
    cursor: pointer;
    font: inherit;
    color: inherit;
    background: var(--surface-card, #0d1429);
    border: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
    transition: transform 200ms cubic-bezier(0.16, 1, 0.3, 1), border-color 180ms ease, background-color 180ms ease, box-shadow 200ms ease;
  }
  .agent-tile:hover,
  .agent-tile:focus-visible {
    transform: translateY(-3px);
    background: var(--surface-card-hover, #131c38);
    border-color: var(--c);
    box-shadow: 0 12px 28px color-mix(in srgb, var(--c) 20%, rgba(2, 4, 12, 0.5));
  }
  .agent-tile img {
    width: 62px;
    height: 62px;
    border-radius: 50%;
    object-fit: cover;
    border: 2px solid var(--c);
    margin-bottom: 6px;
    transition: transform 200ms cubic-bezier(0.16, 1, 0.3, 1);
  }
  .agent-tile:hover img {
    transform: scale(1.06);
  }
  .tile-badge {
    font: 600 11px var(--font-en, 'Outfit', sans-serif);
    color: var(--c);
    letter-spacing: 0.05em;
  }
  .agent-tile b {
    color: var(--text-main, #f8fafc);
    font-size: 13.5px;
  }
  .agent-tile small {
    color: var(--text-muted, #94a3b8);
    font: 500 12px var(--font-en, 'Outfit', sans-serif);
  }
  .tile-desc {
    font-size: 12px;
    color: var(--text-dim, #8494aa);
    line-height: 1.55;
    margin-top: 4px;
    flex: 1;
  }
  .tile-cta {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    margin-top: 10px;
    font: 500 12px var(--font-th, 'Prompt', sans-serif);
    color: var(--primary-soft-text, #a5b4fc);
    opacity: 0.72;
    transition: opacity 160ms ease, transform 180ms cubic-bezier(0.16, 1, 0.3, 1), color 160ms ease;
  }
  .agent-tile:hover .tile-cta,
  .agent-tile:focus-visible .tile-cta {
    opacity: 1;
    color: var(--primary-soft-text-hover, #c7d2fe);
    transform: translateX(3px);
  }

  /* Architecture Diagram */
  .arch {
    margin: 12px 0 24px;
    padding: 16px;
    border-radius: var(--radius-lg, 20px);
    background: var(--surface-card, #0d1429);
    border: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
  }
  .arch svg {
    width: 100%;
    height: auto;
    display: block;
  }
  .arch .links path,
  .arch path.links {
    fill: none;
    stroke: rgba(129, 140, 248, 0.45);
    stroke-width: 1.5;
    stroke-dasharray: 5 6;
  }
  .arch .node rect {
    fill: rgba(10, 16, 36, 0.96);
    stroke: rgba(129, 140, 248, 0.42);
    stroke-width: 1.2;
  }
  .arch .node text {
    fill: #e2e8f0;
    font: 500 13px 'Prompt', sans-serif;
    text-anchor: middle;
  }
  .arch .node.alt rect {
    stroke: rgba(34, 211, 238, 0.55);
  }
  .arch .node.core rect {
    fill: url(#ag1);
    stroke: none;
  }
  .arch .node.core text {
    fill: #ffffff;
    font-weight: 600;
  }
  .arch .node.data rect {
    stroke: rgba(16, 185, 129, 0.5);
  }
  .pkt {
    fill: #a5b4fc;
  }
  .pkt.b {
    fill: #67e8f9;
  }
  .pkt.c {
    fill: #6ee7b7;
  }
  .arch-legend {
    display: flex;
    flex-wrap: wrap;
    gap: 16px;
    justify-content: center;
    margin-top: 10px;
    font-size: 12px;
    color: var(--text-muted, #94a3b8);
  }
  .arch-legend i {
    display: inline-block;
    width: 10px;
    height: 10px;
    border-radius: 3px;
    margin-right: 6px;
    vertical-align: -1px;
  }
  .l0 {
    border: 1.5px solid #818cf8;
  }
  .l2 {
    background: var(--gradient-main, linear-gradient(90deg, #6366f1, #a855f7));
  }
  .l3 {
    border: 1.5px solid #818cf8;
    background: rgba(129, 140, 248, 0.15);
  }
  .l4 {
    border: 1.5px solid #10b981;
  }

  /* MCP per menu (detector-clean full tinted border, no side-tab, no pulse) */
  .mcp-list {
    display: grid;
    gap: 12px;
    margin: 10px 0 22px;
  }
  .mcp-item {
    padding: 15px 16px;
    border-radius: var(--radius-md, 12px);
    background: var(--surface-card, #0d1429);
    border: 1px solid color-mix(in srgb, var(--c) 24%, var(--glass-border, rgba(148, 180, 255, 0.11)));
    transition: border-color 180ms ease, background-color 180ms ease;
  }
  .mcp-item:hover {
    background: var(--surface-card-hover, #131c38);
    border-color: color-mix(in srgb, var(--c) 48%, var(--glass-border-light, rgba(165, 196, 255, 0.18)));
  }
  .mcp-head {
    display: flex;
    align-items: center;
    gap: 9px;
    margin-bottom: 10px;
  }
  .mcp-head b {
    color: var(--text-main, #f8fafc);
    font-family: var(--font-en, 'Outfit', sans-serif);
    font-size: 14.5px;
  }
  .mcp-head small {
    margin-left: auto;
    color: var(--text-dim, #8494aa);
    font: 500 12px var(--font-en, 'Outfit', sans-serif);
    font-variant-numeric: tabular-nums;
  }
  .mcp-dot {
    width: 9px;
    height: 9px;
    border-radius: 50%;
    background: var(--c);
  }
  .mcp-prompt {
    display: flex;
    gap: 9px;
    align-items: flex-start;
    font-size: 13.5px;
    color: #e2e8f0;
    padding: 10px 12px;
    border-radius: var(--radius-sm, 8px);
    background: rgba(5, 8, 20, 0.55);
    border: 1px solid rgba(148, 180, 255, 0.08);
    margin-bottom: 10px;
    line-height: 1.6;
  }
  .mcp-prompt-ico {
    flex: none;
    margin-top: 3px;
    color: var(--text-dim, #8494aa);
  }
  .mcp-tools {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }
  .mcp-tools code {
    font-size: 11.5px;
    background: color-mix(in srgb, var(--c) 14%, transparent);
    color: var(--text-main, #f8fafc);
  }

  /* Pager */
  .pager {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 14px;
    margin-top: 44px;
  }
  .pg {
    display: flex;
    flex-direction: column;
    gap: 4px;
    padding: 14px 16px;
    border-radius: var(--radius-md, 12px);
    text-align: left;
    cursor: pointer;
    font: inherit;
    color: inherit;
    background: var(--surface-card, #0d1429);
    border: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
    transition: border-color 180ms ease, background-color 180ms ease, transform 200ms cubic-bezier(0.16, 1, 0.3, 1);
  }
  .pg.nx {
    text-align: right;
    grid-column: 2;
  }
  .pg:hover {
    background: var(--surface-card-hover, #131c38);
    border-color: rgba(129, 140, 248, 0.45);
    transform: translateY(-2px);
  }
  .pg small {
    color: var(--text-dim, #8494aa);
    font-size: 12px;
  }
  .pg b {
    color: var(--primary-soft-text-hover, #c7d2fe);
    font-family: var(--font-en, 'Outfit', sans-serif);
    font-size: 14.5px;
  }
  .foot {
    text-align: center;
    color: var(--text-dim, #8494aa);
    font-size: 12px;
    margin-top: 24px;
  }

  /* Site Footer (static 1px spectrum hairline, no sweep loop) */
  .site-foot {
    margin-top: 28px;
    border-top: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
    background: linear-gradient(180deg, rgba(5, 8, 20, 0.35), rgba(3, 4, 9, 0.92));
    position: relative;
  }
  .site-foot::before {
    content: '';
    position: absolute;
    top: -1px;
    left: 0;
    right: 0;
    height: 1px;
    background: linear-gradient(90deg, transparent, rgba(99, 102, 241, 0.55), rgba(168, 85, 247, 0.55), rgba(6, 182, 212, 0.45), transparent);
  }
  .sf-top {
    max-width: 900px;
    margin: 0 auto;
    padding: 32px 40px 22px;
    display: grid;
    grid-template-columns: 1.6fr repeat(4, 1fr);
    gap: 24px;
  }
  .sf-brand {
    display: flex;
    gap: 12px;
    align-items: flex-start;
  }
  .sf-brand img {
    width: 38px;
    height: 38px;
    object-fit: contain;
  }
  .sf-brand b {
    display: block;
    color: var(--text-main, #f8fafc);
    font: 700 15.5px var(--font-en, 'Outfit', sans-serif);
    margin-bottom: 2px;
  }
  .sf-brand span {
    color: var(--text-dim, #8494aa);
    font-size: 12.5px;
    line-height: 1.6;
  }
  .sf-col h4 {
    margin: 0 0 8px;
    font: 600 12px var(--font-en, 'Outfit', sans-serif);
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--primary-soft-text, #a5b4fc);
  }
  .sf-col button {
    display: block;
    background: none;
    border: 0;
    padding: 4px 0;
    color: var(--text-muted, #94a3b8);
    font: inherit;
    font-size: 13px;
    cursor: pointer;
    text-align: left;
    transition: color 150ms ease, transform 160ms cubic-bezier(0.16, 1, 0.3, 1);
  }
  .sf-col button:hover {
    color: var(--text-main, #f8fafc);
    transform: translateX(3px);
  }
  .sf-bottom {
    max-width: 900px;
    margin: 0 auto;
    padding: 14px 40px 24px;
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 10px;
    border-top: 1px solid rgba(148, 180, 255, 0.07);
    font: 12.5px var(--font-en, 'Outfit', sans-serif);
    color: var(--text-dim, #8494aa);
  }
  .sf-meta {
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .sf-meta i {
    font-style: normal;
    color: var(--text-dim, #8494aa);
    opacity: 0.6;
  }
  .sf-mcp {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    color: var(--text-muted, #94a3b8);
  }

  /* Back-to-top floating pill */
  .back-top {
    position: fixed;
    bottom: 24px;
    right: 244px;
    z-index: 15;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 8px 14px;
    border-radius: 9999px;
    background: var(--surface-card, #0d1429);
    border: 1px solid var(--glass-border-light, rgba(165, 196, 255, 0.22));
    color: var(--text-main, #f8fafc);
    font: 500 12.5px var(--font-th, 'Prompt', sans-serif);
    box-shadow: 0 10px 28px rgba(2, 4, 12, 0.55);
    cursor: pointer;
    transition: transform 180ms cubic-bezier(0.16, 1, 0.3, 1), border-color 160ms ease, background-color 160ms ease;
  }
  .back-top:hover {
    transform: translateY(-2px);
    background: var(--surface-card-hover, #131c38);
    border-color: rgba(129, 140, 248, 0.55);
  }

  /* ── Right TOC ── */
  .toc {
    overflow-y: auto;
    padding: 28px 16px;
    border-left: 1px solid var(--glass-border, rgba(148, 180, 255, 0.11));
  }
  .toc-title {
    font: 600 11.5px var(--font-en, 'Outfit', sans-serif);
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--text-dim, #8494aa);
    margin-bottom: 12px;
  }
  .toc-list {
    display: flex;
    flex-direction: column;
    border-left: 1px solid rgba(148, 180, 255, 0.12);
  }
  .toc button {
    position: relative;
    display: block;
    width: 100%;
    text-align: left;
    background: none;
    border: 0;
    color: var(--text-muted, #94a3b8);
    font: inherit;
    font-size: 12.5px;
    padding: 6px 12px;
    cursor: pointer;
    line-height: 1.5;
    transition: color 150ms ease, transform 160ms cubic-bezier(0.16, 1, 0.3, 1);
  }
  .toc button:hover {
    color: var(--text-main, #f8fafc);
  }
  .toc button.on {
    color: var(--primary-soft-text-hover, #c7d2fe);
    font-weight: 500;
    transform: translateX(2px);
  }
  .toc button.on::before {
    content: '';
    position: absolute;
    left: -1px;
    top: 5px;
    bottom: 5px;
    width: 2px;
    border-radius: 2px;
    background: var(--primary, #6366f1);
  }

  /* ── Responsive Breakpoints ── */
  @media (max-width: 1180px) {
    .layout {
      grid-template-columns: 248px minmax(0, 1fr);
    }
    .toc {
      display: none;
    }
    .inline-toc {
      display: block;
    }
    .back-top {
      right: 24px;
    }
  }

  @media (max-width: 820px) {
    .topbar {
      gap: 10px;
      padding: 0 12px;
    }
    .layout {
      grid-template-columns: 1fr;
    }
    .hamb {
      display: grid;
    }
    .top-links,
    .search kbd,
    .brand-tag {
      display: none;
    }
    .search-wrap {
      width: auto;
      flex: 1;
      min-width: 0;
    }
    .nav-scrim {
      display: block;
      position: absolute;
      inset: 0;
      z-index: 9;
      background: rgba(3, 4, 9, 0.72);
      backdrop-filter: blur(4px);
      border: 0;
      padding: 0;
      cursor: pointer;
    }
    .nav {
      position: absolute;
      z-index: 10;
      inset: 0 auto 0 0;
      width: min(288px, 84vw);
      background: var(--bg2, #0a1024);
      transform: translateX(-100%);
      transition: transform 240ms cubic-bezier(0.16, 1, 0.3, 1);
    }
    .nav.open {
      transform: translateX(0);
      box-shadow: 20px 0 48px rgba(2, 4, 12, 0.65);
    }
    .article {
      padding: 24px 18px 56px;
    }
    .title {
      font-size: 25px;
    }
    .h2 a {
      position: static;
      opacity: 0.7;
      order: 2;
    }
    .engine {
      grid-template-columns: 1fr;
    }
    .engine span {
      grid-column: 1;
      grid-row: auto;
    }
    .ui-row {
      grid-template-columns: 26px 1fr;
    }
    .ui-does {
      grid-column: 2;
    }
    .agent {
      flex-direction: column;
      align-items: flex-start;
    }
    .sf-top {
      grid-template-columns: 1fr 1fr;
      padding: 24px 18px 16px;
    }
    .sf-brand {
      grid-column: 1 / -1;
    }
    .sf-bottom {
      padding: 12px 18px 20px;
    }
  }

  @media (max-width: 560px) {
    .pager {
      grid-template-columns: 1fr;
    }
    .pg.nx {
      grid-column: auto;
      text-align: left;
    }
  }

  /* Intentional Reduced Motion: remove spatial movement & SVG loops, preserve crisp 120ms state feedback */
  @media (prefers-reduced-motion: reduce) {
    .main {
      scroll-behavior: auto;
    }
    .article,
    .check-pop,
    .lightbox-backdrop,
    .lightbox-dialog {
      animation: none;
    }
    .reading-beam span,
    .nav,
    .chev {
      transition: opacity 120ms ease;
    }
    .nav-item:hover,
    .card:hover,
    .flow-node:hover,
    .flow:hover .flow-link,
    .agent-tile:hover,
    .agent-tile:hover img,
    .agent-tile:hover .tile-cta,
    .media-trigger:hover img,
    .media-trigger:focus-visible img,
    .media-trigger:hover .media-zoom-pill,
    .media-trigger:focus-visible .media-zoom-pill,
    .pg:hover,
    .sf-col button:hover,
    .back-top:hover,
    .toc button.on,
    .copy-btn:active {
      transform: none;
    }
    .arch .pkt {
      display: none;
    }
  }
</style>
