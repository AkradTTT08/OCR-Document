<script>
  // "Spectra QA Doc": a documentation site in the style of the Playwright docs (left navigation,
  // content, "On this page"), opened full screen from the sidebar. Content: docs/spectraDocsContent.js.
  import { createEventDispatcher, onMount, tick } from 'svelte';
  import { fly, fade } from 'svelte/transition';
  import { cubicOut } from 'svelte/easing';
  import { DOC_GROUPS, DOC_SECTIONS } from './docs/spectraDocsContent.js';
  import { SPECTRUM_AGENTS, QA_AGENT_BY_VIEW } from './qaAgentsCatalog.js';
  import LegalModal from './LegalModal.svelte';
  import McpLogo from './McpLogo.svelte';

  const YEAR = new Date().getFullYear();
  let legal = null;   // 'privacy' | 'terms' | 'security'

  export let startAt = 'overview';
  const dispatch = createEventDispatcher();

  let current = DOC_SECTIONS.find((s) => s.id === startAt) ? startAt : 'overview';
  let query = '';
  let collapsed = {};
  let mainEl;
  let activeHeading = '';
  let copied = '';
  let navOpen = false;   // small screens

  $: section = DOC_SECTIONS.find((s) => s.id === current) || DOC_SECTIONS[0];
  $: idx = DOC_SECTIONS.indexOf(section);
  $: prev = DOC_SECTIONS[idx - 1];
  $: next = DOC_SECTIONS[idx + 1];
  $: group = DOC_GROUPS.find((g) => g.id === section.group);
  $: headings = section.blocks.filter((b) => b.t === 'h');
  $: q = query.trim().toLowerCase();
  $: matches = (s) => !q || s.title.toLowerCase().includes(q)
    || JSON.stringify(s.blocks).toLowerCase().includes(q);

  // **bold** and `code` in our own content (escaped first)
  function md(text = '') {
    return String(text)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
      .replace(/`([^`]+)`/g, '<code>$1</code>');
  }

  async function go(id, anchor = '') {
    navOpen = false;
    if (id !== current) {
      current = id;
      activeHeading = '';
      await tick();
      mainEl?.scrollTo({ top: 0 });
    }
    if (anchor) {
      await tick();
      document.getElementById('doc-' + anchor)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
    try { history.replaceState(null, '', '#docs/' + id + (anchor ? '/' + anchor : '')); } catch {}
  }

  function onScroll() {
    if (!mainEl || !headings.length) return;
    const top = mainEl.getBoundingClientRect().top + 90;
    let at = '';
    for (const h of headings) {
      const el = document.getElementById('doc-' + h.id);
      if (el && el.getBoundingClientRect().top <= top) at = h.id;
    }
    activeHeading = at;
  }

  async function copy(text, key) {
    try { await navigator.clipboard.writeText(text); copied = key; setTimeout(() => (copied = ''), 1400); } catch {}
  }

  function close() {
    try { if (location.hash.startsWith('#docs')) history.replaceState(null, '', location.pathname + location.search); } catch {}
    dispatch('close');
  }

  function onKey(e) {
    if (legal) return;   // the legal window handles its own keys
    if (e.key === 'Escape') { if (query) query = ''; else close(); }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); document.getElementById('docs-search')?.focus(); }
    if (e.target?.tagName === 'INPUT') return;
    if (e.key === 'ArrowRight' && next) go(next.id);
    if (e.key === 'ArrowLeft' && prev) go(prev.id);
  }

  // reveal blocks as they scroll into view
  function reveal(node) {
    const io = new IntersectionObserver((entries) => {
      for (const e of entries) if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
    }, { threshold: 0.12 });
    io.observe(node);
    return { destroy: () => io.disconnect() };
  }

  function fromHash() {
    const m = location.hash.match(/^#docs\/([\w-]+)(?:\/([\w-]+))?/);
    if (m && DOC_SECTIONS.find((s) => s.id === m[1])) go(m[1], m[2] || '');
  }

  onMount(() => {
    fromHash();
    window.addEventListener('keydown', onKey);
    window.addEventListener('hashchange', fromHash);
    return () => { window.removeEventListener('keydown', onKey); window.removeEventListener('hashchange', fromHash); };
  });

  const agentFor = (view) => QA_AGENT_BY_VIEW[view];
  const sectionOfAgent = (a) => DOC_SECTIONS.find((s) => s.agentView === a.view);
</script>

<div class="docs" transition:fade={{ duration: 180 }} role="dialog" aria-modal="true" aria-label="Spectra QA Doc">
  <div class="aurora" aria-hidden="true"><span></span><span></span><span></span></div>

  <!-- ── Top bar ── -->
  <header class="topbar">
    <button type="button" class="hamb" on:click={() => (navOpen = !navOpen)} aria-label="เมนูเอกสาร">☰</button>
    <div class="brand">
      <span class="logo"><img src="/spectra-logo.png" alt="Spectra QA Logo" /><i aria-hidden="true"></i></span>
      <span class="brand-name">Spectra QA</span>
      <span class="brand-tag">Docs</span>
    </div>
    <nav class="top-links">
      <button type="button" class:on={section.group === 'start'} on:click={() => go('overview')}>Getting Started</button>
      <button type="button" class:on={['platform','api','discovery','quality','agents'].includes(section.group)} on:click={() => go('scan-ocr')}>Menus</button>
      <button type="button" class:on={section.group === 'mcp'} on:click={() => go('mcp-overview')}>MCP</button>
    </nav>
    <label class="search">
      <span aria-hidden="true">⌕</span>
      <input id="docs-search" bind:value={query} placeholder="ค้นหาเอกสาร…" autocomplete="off" />
      <kbd>Ctrl K</kbd>
    </label>
    <button type="button" class="close" on:click={close} title="ปิด (Esc)" aria-label="ปิด">✕</button>
  </header>

  <div class="layout">
    <!-- ── Left navigation ── -->
    <aside class="nav" class:open={navOpen}>
      {#each DOC_GROUPS as g}
        {@const items = DOC_SECTIONS.filter((s) => s.group === g.id && matches(s))}
        {#if items.length}
          <div class="nav-group">
            <button type="button" class="nav-group-title" on:click={() => (collapsed[g.id] = !collapsed[g.id])}>
              {g.title}<span class="chev" class:rot={collapsed[g.id]}>⌄</span>
            </button>
            {#if !collapsed[g.id] || q}
              <ul transition:fly={{ y: -6, duration: 160 }}>
                {#each items as s}
                  <li>
                    <button type="button" class="nav-item" class:active={s.id === current} on:click={() => go(s.id)}>
                      <span class="nav-ico">{s.icon}</span>{s.title}
                      {#if s.agentView && agentFor(s.agentView)}
                        <span class="nav-dot" style="--c:{agentFor(s.agentView).color}"></span>
                      {/if}
                    </button>
                  </li>
                {/each}
              </ul>
            {/if}
          </div>
        {/if}
      {/each}
      {#if q && !DOC_SECTIONS.some(matches)}<div class="nav-empty">ไม่พบ “{query}”</div>{/if}
    </aside>

    <!-- ── Content ── -->
    <main class="main" bind:this={mainEl} on:scroll={onScroll}>
      {#key current}
        <article class="article" in:fly={{ y: 18, duration: 380, easing: cubicOut }}>
          <div class="crumbs">
            <button type="button" on:click={() => go('overview')} aria-label="หน้าแรก">⌂</button>
            <span>›</span><span>{group?.title}</span><span>›</span><span class="crumb-on">{section.title}</span>
          </div>
          <h1 class="title"><span class="title-ico">{section.icon}</span>{section.title}</h1>

          {#each section.blocks as b, i}
            <div class="blk" use:reveal style="--d:{Math.min(i, 8) * 55}ms">
              {#if b.t === 'lead'}
                <p class="lead">{@html md(b.text)}</p>
              {:else if b.t === 'p'}
                <p>{@html md(b.text)}</p>
              {:else if b.t === 'h'}
                <h2 id={'doc-' + b.id} class="h2"><a href={'#docs/' + current + '/' + b.id} on:click|preventDefault={() => go(current, b.id)}>#</a>{b.text}</h2>
              {:else if b.t === 'list'}
                <ul class="list">{#each b.items as it}<li>{@html md(it)}</li>{/each}</ul>
              {:else if b.t === 'steps'}
                <ol class="steps">
                  {#each b.items as st, n}
                    <li style="--n:{n}"><span class="step-n">{n + 1}</span><div><b>{@html md(st.title)}</b><p>{@html md(st.text)}</p></div></li>
                  {/each}
                </ol>
              {:else if b.t === 'ui'}
                <div class="ui-ref">
                  <div class="ui-ref-title"><span>🖱</span>{b.title || 'ปุ่มและช่องบนหน้าจอ'}</div>
                  {#each b.items as u, n}
                    <div class="ui-row" style="--n:{n}">
                      <span class="ui-n">{n + 1}</span>
                      <span class="ui-chip {u.k || 'btn'}">{u.b}</span>
                      <span class="ui-does">{@html md(u.d)}</span>
                    </div>
                  {/each}
                </div>
              {:else if b.t === 'callout'}
                <div class="callout {b.kind}">
                  <span class="callout-ico">{b.kind === 'warn' ? '⚠' : b.kind === 'tip' ? '💡' : 'ℹ'}</span>
                  <div><b>{b.kind === 'warn' ? 'ข้อควรระวัง' : b.kind === 'tip' ? 'เคล็ดลับ' : 'หมายเหตุ'}</b><p>{@html md(b.text)}</p></div>
                </div>
              {:else if b.t === 'code'}
                <div class="code">
                  <div class="code-bar"><span class="dots"><i></i><i></i><i></i></span><span>{b.lang}</span>
                    <button type="button" on:click={() => copy(b.code, current + i)}>{copied === current + i ? '✓ คัดลอกแล้ว' : 'คัดลอก'}</button></div>
                  <pre><code>{b.code}</code><span class="caret"></span></pre>
                </div>
              {:else if b.t === 'table'}
                <div class="table-wrap"><table>
                  <thead><tr>{#each b.head as h}<th>{h}</th>{/each}</tr></thead>
                  <tbody>{#each b.rows as r}<tr>{#each r as c}<td>{@html md(c)}</td>{/each}</tr>{/each}</tbody>
                </table></div>
              {:else if b.t === 'cards'}
                <div class="cards">{#each b.items as c, n}<div class="card" style="--n:{n}"><span class="card-ico">{c.icon}</span><b>{c.title}</b><p>{@html md(c.text)}</p></div>{/each}</div>
              {:else if b.t === 'flow'}
                <div class="flow">
                  {#each b.items as f, n}
                    <div class="flow-node" style="--n:{n}"><span class="flow-ico">{f.icon}</span><b>{f.title}</b><small>{f.text}</small></div>
                    {#if n < b.items.length - 1}<div class="flow-link" style="--n:{n}"><i></i></div>{/if}
                  {/each}
                </div>
              {:else if b.t === 'engines'}
                <div class="engines">
                  <div class="engines-title">⚙ Engine เบื้องหลัง</div>
                  {#each b.items as e}
                    <div class="engine"><b>{e.name}</b><code>{e.file}</code><span>{e.text}</span></div>
                  {/each}
                </div>
              {:else if b.t === 'agent'}
                {@const a = agentFor(b.view)}
                {#if a}
                  <div class="agent" style="--c:{a.color};--c2:{a.colorSecondary || a.color}">
                    <div class="agent-portrait"><img src={a.portraitUrl} alt={a.doctorName} loading="lazy" /><span class="ring"></span></div>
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
                  {#each SPECTRUM_AGENTS as a, n}
                    {@const s = sectionOfAgent(a)}
                    <button type="button" class="agent-tile" style="--c:{a.color};--n:{n}" on:click={() => s && go(s.id)}>
                      <img src={a.portraitUrl} alt="" loading="lazy" />
                      <span class="tile-badge">{a.badgeCode}</span>
                      <b>{a.doctorName}</b>
                      <small>{a.name}</small>
                      <span class="tile-desc">{a.roleDesc}</span>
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
                    <g class="node n0"><rect x="100" y="22" width="200" height="40" rx="10" /><text x="200" y="47">🧑‍💻 เว็บ Spectra QA</text></g>
                    <g class="node n0 alt"><rect x="460" y="22" width="200" height="40" rx="10" /><text x="560" y="47">🤖 Claude / Cursor</text></g>
                    <!-- edge -->
                    <g class="node n1"><rect x="100" y="108" width="200" height="42" rx="10" /><text x="200" y="134">nginx · Svelte 5</text></g>
                    <g class="node n1 alt"><rect x="470" y="108" width="180" height="42" rx="10" /><text x="560" y="134">MCP Server :8000</text></g>
                    <path class="links solo" d="M200 150 L200 172 L380 172 L380 196" />
                    <!-- api -->
                    <g class="node n2 core"><rect x="230" y="196" width="300" height="42" rx="12" /><text x="380" y="222">Flask API · JWT + RBAC · 13 Blueprints</text></g>
                    <!-- agents -->
                    <g class="node n3"><rect x="56" y="290" width="148" height="42" rx="10" /><text x="130" y="316">8 ดร. QA Agents</text></g>
                    <g class="node n3"><rect x="216" y="290" width="148" height="42" rx="10" /><text x="290" y="316">Master / Workflow</text></g>
                    <g class="node n3"><rect x="396" y="290" width="148" height="42" rx="10" /><text x="470" y="316">Playwright Runner</text></g>
                    <g class="node n3"><rect x="556" y="290" width="148" height="42" rx="10" /><text x="630" y="316">Security Engines</text></g>
                    <!-- data -->
                    <g class="node n4 data"><rect x="40" y="368" width="180" height="42" rx="10" /><text x="130" y="394">Gemini flash-lite</text></g>
                    <g class="node n4 data"><rect x="230" y="368" width="150" height="42" rx="10" /><text x="305" y="394">qa_agent_db</text></g>
                    <g class="node n4 data"><rect x="390" y="368" width="200" height="42" rx="10" /><text x="490" y="394">ระบบที่ทดสอบ (Chromium)</text></g>
                    <g class="node n4 data"><rect x="600" y="368" width="130" height="42" rx="10" /><text x="665" y="394">ZAP · Trivy</text></g>
                    <!-- moving packets -->
                    <circle class="pkt" r="4"><animateMotion dur="3.2s" repeatCount="indefinite" path="M200 62 V108 V150 L200 172 L380 172 L380 238 L470 290 L470 332 L560 368" /></circle>
                    <circle class="pkt b" r="4"><animateMotion dur="3.8s" begin="1s" repeatCount="indefinite" path="M560 62 V150 L560 172 L380 172 L380 238 L130 290 L130 332 L130 368" /></circle>
                    <circle class="pkt c" r="3.5"><animateMotion dur="4.4s" begin="2s" repeatCount="indefinite" path="M380 196 V238 L630 290 V332 V368" /></circle>
                  </svg>
                  <div class="arch-legend"><span><i class="l0"></i>Client</span><span><i class="l2"></i>API</span><span><i class="l3"></i>Agents & Engines</span><span><i class="l4"></i>AI · Data · Targets</span></div>
                </div>
              {:else if b.t === 'mcpTools'}
                <div class="mcp-list">
                  {#each b.items as m, n}
                    <div class="mcp-item" style="--c:{m.color};--n:{n}">
                      <div class="mcp-head"><span class="mcp-dot"></span><b>{m.menu}</b><small>{m.tools.length} tools</small></div>
                      <div class="mcp-prompt"><span>💬</span>“{m.prompt}”
                        <button type="button" on:click={() => copy(m.prompt, 'p' + n)}>{copied === 'p' + n ? '✓' : 'คัดลอก'}</button></div>
                      <div class="mcp-tools">{#each m.tools as t}<code>{t}</code>{/each}</div>
                    </div>
                  {/each}
                </div>
              {/if}
            </div>
          {/each}

          <div class="pager">
            {#if prev}<button type="button" class="pg" on:click={() => go(prev.id)}><small>« ก่อนหน้า</small><b>{prev.title}</b></button>{:else}<span></span>{/if}
            {#if next}<button type="button" class="pg nx" on:click={() => go(next.id)}><small>ถัดไป »</small><b>{next.title}</b></button>{/if}
          </div>
          <div class="foot">ใช้ปุ่มลูกศร ← → เพื่อเปลี่ยนหน้า · Esc เพื่อปิด</div>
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
          <span class="sf-meta">v1.0.4 <i>·</i> Powered by Prism AI <i>·</i> <span class="sf-mcp"><McpLogo size={13} /> MCP Compatible</span></span>
        </div>
      </footer>
    </main>

    <!-- ── On this page ── -->
    <aside class="toc">
      {#if headings.length}
        <div class="toc-title">On this page</div>
        {#each headings as h}
          <button type="button" class:on={activeHeading === h.id} on:click={() => go(current, h.id)}>{h.text}</button>
        {/each}
      {:else}
        <div class="toc-title">ในหมวดนี้</div>
        {#each DOC_SECTIONS.filter((s) => s.group === section.group) as s}
          <button type="button" class:on={s.id === current} on:click={() => go(s.id)}>{s.title}</button>
        {/each}
      {/if}
    </aside>
  </div>
</div>

{#if legal}
  <LegalModal type={legal} on:close={() => (legal = null)} />
{/if}

<style>
  .docs {
    position: fixed; inset: 0; z-index: 3000; display: flex; flex-direction: column;
    background: #050505; color: #cbd5e1; font-family: var(--font-th, 'Prompt', sans-serif); overflow: hidden;
  }
  .aurora { position: absolute; inset: 0; pointer-events: none; overflow: hidden; }
  .aurora span { position: absolute; width: 46vw; height: 46vw; border-radius: 50%; filter: blur(90px); opacity: 0.16; animation: drift 22s ease-in-out infinite alternate; }
  .aurora span:nth-child(1) { background: #6366f1; top: -18vw; left: -8vw; }
  .aurora span:nth-child(2) { background: #a855f7; bottom: -22vw; right: -10vw; animation-delay: -7s; }
  .aurora span:nth-child(3) { background: #06b6d4; top: 30%; left: 40%; width: 30vw; height: 30vw; opacity: 0.08; animation-delay: -13s; }
  @keyframes drift { to { transform: translate(6vw, 4vw) scale(1.15); } }

  /* top bar */
  .topbar {
    position: relative; z-index: 2; display: flex; align-items: center; gap: 18px; height: 56px; padding: 0 20px;
    background: rgba(10, 11, 18, 0.82); backdrop-filter: blur(14px); border-bottom: 1px solid rgba(255, 255, 255, 0.07);
  }
  .brand { display: flex; align-items: center; gap: 10px; font-family: var(--font-en, 'Outfit', sans-serif); }
  .logo { position: relative; display: grid; place-items: center; width: 34px; height: 34px; }
  .logo img { position: relative; z-index: 1; width: 30px; height: 30px; object-fit: contain; filter: drop-shadow(0 0 6px rgba(129, 140, 248, 0.55)); animation: logoGlow 3.2s ease-in-out infinite; }
  .logo i { position: absolute; inset: -2px; border-radius: 50%; background: conic-gradient(from 0deg, #6366f1, #a855f7, #06b6d4, #6366f1); opacity: 0.22; filter: blur(6px); animation: spin 6s linear infinite; }
  @keyframes logoGlow { 50% { filter: drop-shadow(0 0 12px rgba(168, 85, 247, 0.75)); transform: scale(1.04); } }
  @keyframes spin { to { transform: rotate(360deg); } }
  .brand-name { font-weight: 700; font-size: 17px; color: #f1f5f9; letter-spacing: 0.2px; }
  .brand-tag { font-size: 12px; font-weight: 600; padding: 2px 9px; border-radius: 20px; color: #c4b5fd; background: rgba(99, 102, 241, 0.16); border: 1px solid rgba(129, 140, 248, 0.35); }
  .top-links { display: flex; gap: 4px; margin-left: 10px; }
  .top-links button { background: none; border: 0; color: #94a3b8; font: 500 14px var(--font-en, 'Outfit', sans-serif); padding: 6px 10px; border-radius: 8px; cursor: pointer; transition: color .2s, background .2s; }
  .top-links button:hover { color: #e2e8f0; background: rgba(255, 255, 255, 0.04); }
  .top-links button.on { color: #a5b4fc; }
  .search { margin-left: auto; display: flex; align-items: center; gap: 8px; width: 280px; padding: 6px 10px; border-radius: 10px; background: rgba(255, 255, 255, 0.04); border: 1px solid rgba(255, 255, 255, 0.08); transition: border-color .2s, box-shadow .2s; }
  .search:focus-within { border-color: rgba(129, 140, 248, 0.6); box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.15); }
  .search input { flex: 1; min-width: 0; background: none; border: 0; outline: none; color: #e2e8f0; font: inherit; font-size: 13.5px; }
  .search kbd { font: 10.5px var(--font-en, 'Outfit', sans-serif); color: #64748b; border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 5px; padding: 1px 5px; }
  .close, .hamb { background: rgba(255, 255, 255, 0.04); border: 1px solid rgba(255, 255, 255, 0.08); color: #cbd5e1; width: 34px; height: 34px; border-radius: 9px; cursor: pointer; transition: all .2s; }
  .close:hover { background: rgba(244, 63, 94, 0.15); border-color: rgba(244, 63, 94, 0.4); color: #fecdd3; transform: rotate(90deg); }
  .hamb { display: none; }

  .layout { position: relative; z-index: 1; flex: 1; min-height: 0; display: grid; grid-template-columns: 270px minmax(0, 1fr) 230px; }

  /* left nav */
  .nav { overflow-y: auto; padding: 18px 12px 40px; border-right: 1px solid rgba(255, 255, 255, 0.06); background: rgba(10, 11, 18, 0.45); }
  .nav-group { margin-bottom: 6px; }
  .nav-group-title { width: 100%; display: flex; justify-content: space-between; align-items: center; background: none; border: 0; color: #e2e8f0; font: 600 13.5px var(--font-en, 'Outfit', sans-serif); padding: 8px 8px; cursor: pointer; border-radius: 8px; }
  .nav-group-title:hover { background: rgba(255, 255, 255, 0.03); }
  .chev { transition: transform .25s; color: #64748b; }
  .chev.rot { transform: rotate(-90deg); }
  .nav ul { list-style: none; margin: 0 0 4px; padding: 0 0 0 6px; border-left: 1px solid rgba(255, 255, 255, 0.06); margin-left: 12px; }
  .nav-item { position: relative; width: 100%; display: flex; align-items: center; gap: 8px; text-align: left; background: none; border: 0; color: #94a3b8; font: inherit; font-size: 13px; padding: 6px 10px; border-radius: 7px; cursor: pointer; transition: color .2s, background .2s, padding .2s; }
  .nav-item:hover { color: #e2e8f0; background: rgba(255, 255, 255, 0.035); padding-left: 13px; }
  .nav-item.active { color: #c4b5fd; background: linear-gradient(90deg, rgba(99, 102, 241, 0.2), rgba(168, 85, 247, 0.06)); }
  .nav-item.active::before { content: ''; position: absolute; left: -7px; top: 6px; bottom: 6px; width: 2px; border-radius: 2px; background: linear-gradient(#6366f1, #a855f7); box-shadow: 0 0 8px #818cf8; animation: grow .3s ease-out; }
  @keyframes grow { from { transform: scaleY(0); } }
  .nav-ico { width: 16px; text-align: center; color: #64748b; font-size: 12px; }
  .nav-item.active .nav-ico { color: #a5b4fc; }
  .nav-dot { margin-left: auto; width: 7px; height: 7px; border-radius: 50%; background: var(--c); box-shadow: 0 0 6px var(--c); }
  .nav-empty { color: #64748b; font-size: 13px; padding: 10px; }

  /* content */
  .main { overflow-y: auto; scroll-behavior: smooth; }
  .article { max-width: 860px; margin: 0 auto; padding: 26px 40px 60px; }
  .crumbs { display: flex; align-items: center; gap: 8px; font: 12.5px var(--font-en, 'Outfit', sans-serif); color: #64748b; margin-bottom: 14px; }
  .crumbs button { background: none; border: 0; color: #94a3b8; cursor: pointer; font-size: 15px; padding: 0; }
  .crumb-on { color: #a5b4fc; padding: 2px 9px; border-radius: 20px; background: rgba(99, 102, 241, 0.12); border: 1px solid rgba(129, 140, 248, 0.25); }
  .title { display: flex; align-items: center; gap: 14px; font: 700 34px var(--font-en, 'Outfit', sans-serif); color: #f8fafc; margin: 0 0 18px; letter-spacing: -0.3px; }
  .title-ico { display: grid; place-items: center; width: 46px; height: 46px; border-radius: 13px; font-size: 22px; background: linear-gradient(135deg, rgba(99, 102, 241, 0.25), rgba(168, 85, 247, 0.12)); border: 1px solid rgba(129, 140, 248, 0.3); color: #c4b5fd; box-shadow: 0 0 24px rgba(99, 102, 241, 0.2); }

  .blk { opacity: 0; transform: translateY(14px); transition: opacity .55s ease var(--d), transform .55s cubic-bezier(.2, .7, .2, 1) var(--d); }
  .blk:global(.in) { opacity: 1; transform: none; }

  .lead { font-size: 16px; line-height: 1.85; color: #cbd5e1; margin: 0 0 18px; }
  p { line-height: 1.8; font-size: 14.5px; margin: 0 0 12px; }
  :global(.docs code) { font-family: 'JetBrains Mono', Consolas, monospace; font-size: 0.86em; padding: 1px 6px; border-radius: 5px; background: rgba(99, 102, 241, 0.12); color: #c7d2fe; }
  :global(.docs strong) { color: #f1f5f9; }
  .h2 { position: relative; font: 600 22px var(--font-en, 'Outfit', sans-serif); color: #f1f5f9; margin: 34px 0 14px; padding-top: 6px; scroll-margin-top: 20px; }
  .h2 a { position: absolute; left: -22px; color: #6366f1; text-decoration: none; opacity: 0; transition: opacity .2s; }
  .h2:hover a { opacity: 1; }
  .list { margin: 0 0 16px; padding-left: 4px; list-style: none; }
  .list li { position: relative; padding: 5px 0 5px 22px; line-height: 1.75; font-size: 14.5px; }
  .list li::before { content: ''; position: absolute; left: 4px; top: 15px; width: 7px; height: 7px; border-radius: 2px; transform: rotate(45deg); background: linear-gradient(135deg, #6366f1, #06b6d4); }

  /* steps */
  .steps { list-style: none; padding: 0; margin: 4px 0 18px; position: relative; }
  .steps::before { content: ''; position: absolute; left: 15px; top: 14px; bottom: 14px; width: 2px; background: linear-gradient(#6366f1, #a855f7, #06b6d4); transform-origin: top; animation: draw 1.1s ease-out both; opacity: 0.55; }
  @keyframes draw { from { transform: scaleY(0); } }
  .steps li { position: relative; display: flex; gap: 14px; padding: 6px 0 10px; animation: stepIn .5s ease-out both; animation-delay: calc(var(--n) * 90ms + 150ms); }
  @keyframes stepIn { from { opacity: 0; transform: translateX(-10px); } }
  .step-n { flex: none; position: relative; z-index: 1; display: grid; place-items: center; width: 32px; height: 32px; border-radius: 50%; font: 700 13px var(--font-en, 'Outfit', sans-serif); color: #fff; background: linear-gradient(135deg, #6366f1, #a855f7); box-shadow: 0 0 0 4px #050505, 0 0 16px rgba(129, 140, 248, 0.45); }
  .steps b { display: block; color: #f1f5f9; font-size: 15px; margin: 5px 0 3px; }
  .steps p { margin: 0; color: #94a3b8; font-size: 14px; }

  /* button reference */
  .ui-ref { margin: 8px 0 22px; border-radius: 14px; border: 1px solid rgba(255, 255, 255, 0.07); background: rgba(10, 11, 18, 0.6); overflow: hidden; }
  .ui-ref-title { display: flex; gap: 8px; align-items: center; padding: 10px 14px; font: 600 13px var(--font-en, 'Outfit', sans-serif); color: #c4b5fd; background: linear-gradient(90deg, rgba(99, 102, 241, 0.14), transparent); border-bottom: 1px solid rgba(255, 255, 255, 0.06); }
  .ui-row { display: grid; grid-template-columns: 26px minmax(150px, max-content) 1fr; gap: 12px; align-items: start; padding: 9px 14px; border-top: 1px solid rgba(255, 255, 255, 0.04); animation: stepIn .4s ease-out both; animation-delay: calc(var(--n) * 35ms); transition: background .2s; }
  .ui-row:first-of-type { border-top: 0; }
  .ui-row:hover { background: rgba(99, 102, 241, 0.06); }
  .ui-n { display: grid; place-items: center; width: 22px; height: 22px; border-radius: 50%; font: 600 11px var(--font-en, 'Outfit', sans-serif); color: #a5b4fc; border: 1px solid rgba(129, 140, 248, 0.4); margin-top: 1px; }
  .ui-chip { justify-self: start; max-width: 260px; font-size: 12.5px; line-height: 1.45; padding: 3px 10px; border-radius: 7px; color: #e0e7ff; background: linear-gradient(135deg, rgba(99, 102, 241, 0.28), rgba(168, 85, 247, 0.16)); border: 1px solid rgba(129, 140, 248, 0.45); box-shadow: 0 2px 0 rgba(0, 0, 0, 0.35); }
  .ui-chip.field { background: rgba(255, 255, 255, 0.04); border: 1px dashed rgba(148, 163, 184, 0.5); color: #cbd5e1; box-shadow: none; }
  .ui-chip.tab { background: rgba(6, 182, 212, 0.12); border-color: rgba(34, 211, 238, 0.45); color: #a5f3fc; border-radius: 7px 7px 2px 2px; }
  .ui-chip.danger { background: rgba(244, 63, 94, 0.12); border-color: rgba(251, 113, 133, 0.45); color: #fecdd3; }
  .ui-does { font-size: 13.5px; line-height: 1.65; color: #cbd5e1; }

  /* callout */
  .callout { display: flex; gap: 12px; padding: 13px 16px; margin: 14px 0 18px; border-radius: 12px; border: 1px solid; position: relative; overflow: hidden; }
  .callout::after { content: ''; position: absolute; inset: 0; background: linear-gradient(110deg, transparent 30%, rgba(255, 255, 255, 0.05) 50%, transparent 70%); transform: translateX(-100%); animation: shine 3.5s ease-in-out infinite 1s; }
  @keyframes shine { 60%, 100% { transform: translateX(100%); } }
  .callout b { display: block; font-size: 13px; margin-bottom: 2px; }
  .callout p { margin: 0; font-size: 14px; }
  .callout-ico { font-size: 18px; }
  .callout.tip { background: rgba(16, 185, 129, 0.07); border-color: rgba(52, 211, 153, 0.3); }
  .callout.tip b { color: #6ee7b7; }
  .callout.warn { background: rgba(245, 158, 11, 0.07); border-color: rgba(251, 191, 36, 0.32); }
  .callout.warn b { color: #fcd34d; }
  .callout.info { background: rgba(99, 102, 241, 0.08); border-color: rgba(129, 140, 248, 0.3); }
  .callout.info b { color: #a5b4fc; }

  /* code */
  .code { margin: 8px 0 18px; border-radius: 12px; overflow: hidden; border: 1px solid rgba(255, 255, 255, 0.08); background: #0a0b12; box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35); }
  .code-bar { display: flex; align-items: center; gap: 10px; padding: 7px 12px; background: rgba(255, 255, 255, 0.03); border-bottom: 1px solid rgba(255, 255, 255, 0.06); font: 12px var(--font-en, 'Outfit', sans-serif); color: #64748b; }
  .dots { display: flex; gap: 5px; }
  .dots i { width: 9px; height: 9px; border-radius: 50%; background: #f43f5e; }
  .dots i:nth-child(2) { background: #f59e0b; }
  .dots i:nth-child(3) { background: #10b981; }
  .code-bar button { margin-left: auto; background: rgba(99, 102, 241, 0.14); border: 1px solid rgba(129, 140, 248, 0.3); color: #c7d2fe; border-radius: 6px; padding: 2px 9px; font-size: 12px; cursor: pointer; }
  .code pre { margin: 0; padding: 14px 16px; overflow-x: auto; font-size: 13px; line-height: 1.65; color: #e2e8f0; }
  .code pre code { background: none; padding: 0; color: inherit; font-size: inherit; }
  .caret { display: inline-block; width: 8px; height: 15px; margin-left: 2px; vertical-align: -2px; background: #a5b4fc; animation: blink 1s steps(1) infinite; }
  @keyframes blink { 50% { opacity: 0; } }

  /* table */
  .table-wrap { overflow-x: auto; margin: 6px 0 18px; border-radius: 12px; border: 1px solid rgba(255, 255, 255, 0.07); }
  table { width: 100%; border-collapse: collapse; font-size: 13.5px; }
  th { text-align: left; font: 600 12.5px var(--font-en, 'Outfit', sans-serif); color: #a5b4fc; background: rgba(99, 102, 241, 0.08); padding: 10px 12px; }
  td { padding: 10px 12px; border-top: 1px solid rgba(255, 255, 255, 0.05); vertical-align: top; line-height: 1.6; }
  tbody tr { transition: background .2s; }
  tbody tr:hover { background: rgba(255, 255, 255, 0.025); }

  /* cards */
  .cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 12px; margin: 6px 0 18px; }
  .card { padding: 14px; border-radius: 12px; background: rgba(18, 20, 28, 0.75); border: 1px solid rgba(255, 255, 255, 0.07); transition: transform .25s, border-color .25s, box-shadow .25s; animation: pop .45s ease-out both; animation-delay: calc(var(--n) * 70ms); }
  .card:hover { transform: translateY(-3px); border-color: rgba(129, 140, 248, 0.4); box-shadow: 0 10px 26px rgba(99, 102, 241, 0.14); }
  .card-ico { font-size: 20px; }
  .card b { display: block; margin: 6px 0 3px; color: #f1f5f9; font-family: var(--font-en, 'Outfit', sans-serif); }
  .card p { margin: 0; font-size: 13px; color: #94a3b8; line-height: 1.6; }
  @keyframes pop { from { opacity: 0; transform: scale(.94); } }

  /* flow */
  .flow { display: flex; align-items: stretch; margin: 10px 0 22px; overflow-x: auto; padding: 4px 2px 8px; }
  .flow-node { flex: 1; min-width: 120px; text-align: center; padding: 14px 10px; border-radius: 14px; background: rgba(18, 20, 28, 0.8); border: 1px solid rgba(129, 140, 248, 0.22); animation: pop .5s ease-out both; animation-delay: calc(var(--n) * 140ms); }
  .flow-ico { display: block; font-size: 24px; margin-bottom: 6px; animation: bob 3s ease-in-out infinite; animation-delay: calc(var(--n) * 300ms); }
  @keyframes bob { 50% { transform: translateY(-4px); } }
  .flow-node b { display: block; color: #f1f5f9; font-size: 13.5px; }
  .flow-node small { color: #94a3b8; font-size: 12px; }
  .flow-link { flex: 0 0 34px; position: relative; align-self: center; height: 2px; background: rgba(129, 140, 248, 0.25); }
  .flow-link i { position: absolute; top: -3px; width: 8px; height: 8px; border-radius: 50%; background: #a5b4fc; box-shadow: 0 0 10px #818cf8; animation: travel 1.6s linear infinite; animation-delay: calc(var(--n) * 250ms); }
  @keyframes travel { from { left: -4px; opacity: 0; } 20% { opacity: 1; } 80% { opacity: 1; } to { left: 30px; opacity: 0; } }

  /* engines */
  .engines { margin: 8px 0 18px; padding: 12px 14px; border-radius: 12px; background: rgba(6, 182, 212, 0.05); border: 1px dashed rgba(34, 211, 238, 0.28); }
  .engines-title { font: 600 12.5px var(--font-en, 'Outfit', sans-serif); color: #67e8f9; margin-bottom: 8px; }
  .engine { display: grid; grid-template-columns: 210px 1fr; column-gap: 12px; row-gap: 2px; padding: 7px 0; border-top: 1px solid rgba(255, 255, 255, 0.04); font-size: 13.5px; }
  .engine:first-of-type { border-top: 0; }
  .engine b { color: #e2e8f0; }
  .engine code { grid-column: 1; justify-self: start; font-size: 11.5px; }
  .engine span { grid-column: 2; grid-row: 1 / span 2; color: #94a3b8; line-height: 1.6; }

  /* agent card */
  .agent { position: relative; display: flex; gap: 18px; padding: 16px; margin: 8px 0 20px; border-radius: 16px; background: linear-gradient(135deg, color-mix(in srgb, var(--c) 14%, transparent), rgba(18, 20, 28, 0.85) 60%); border: 1px solid color-mix(in srgb, var(--c) 40%, transparent); overflow: hidden; }
  .agent::before { content: ''; position: absolute; inset: -1px; background: conic-gradient(from 0deg, transparent, var(--c), transparent 30%); opacity: 0.12; animation: spin 8s linear infinite; }
  .agent > * { position: relative; }
  .agent-portrait { position: relative; flex: none; width: 92px; height: 92px; }
  .agent-portrait img { width: 100%; height: 100%; object-fit: cover; border-radius: 50%; border: 2px solid var(--c); }
  .ring { position: absolute; inset: -6px; border-radius: 50%; border: 2px solid var(--c); opacity: 0; animation: ping 2.4s ease-out infinite; }
  @keyframes ping { 0% { transform: scale(.9); opacity: .7; } 100% { transform: scale(1.25); opacity: 0; } }
  .agent-badge { font: 600 11px var(--font-en, 'Outfit', sans-serif); letter-spacing: .6px; color: var(--c); }
  .agent-name { font-size: 19px; font-weight: 600; color: #f8fafc; margin: 2px 0; }
  .agent-role { font: 12.5px var(--font-en, 'Outfit', sans-serif); color: #94a3b8; margin-bottom: 6px; }
  .agent-body p { margin: 0 0 8px; font-size: 14px; }
  .agent-tags { display: flex; flex-wrap: wrap; gap: 6px; }
  .agent-tags span { font-size: 11.5px; padding: 2px 9px; border-radius: 20px; color: #e2e8f0; background: color-mix(in srgb, var(--c) 18%, transparent); border: 1px solid color-mix(in srgb, var(--c) 35%, transparent); }

  .agent-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 12px; margin: 8px 0 18px; }
  .agent-tile { position: relative; display: flex; flex-direction: column; align-items: center; text-align: center; gap: 4px; padding: 16px 12px; border-radius: 14px; cursor: pointer; font: inherit; color: inherit; background: rgba(18, 20, 28, 0.8); border: 1px solid rgba(255, 255, 255, 0.07); transition: transform .3s, border-color .3s, box-shadow .3s; animation: pop .5s ease-out both; animation-delay: calc(var(--n) * 80ms); }
  .agent-tile:hover { transform: translateY(-5px); border-color: var(--c); box-shadow: 0 14px 30px color-mix(in srgb, var(--c) 28%, transparent); }
  .agent-tile img { width: 64px; height: 64px; border-radius: 50%; object-fit: cover; border: 2px solid var(--c); margin-bottom: 4px; transition: transform .3s; }
  .agent-tile:hover img { transform: scale(1.08); }
  .tile-badge { font: 600 10.5px var(--font-en, 'Outfit', sans-serif); color: var(--c); letter-spacing: .5px; }
  .agent-tile b { color: #f1f5f9; font-size: 13.5px; }
  .agent-tile small { color: #94a3b8; font: 12px var(--font-en, 'Outfit', sans-serif); }
  .tile-desc { font-size: 12px; color: #64748b; line-height: 1.5; margin-top: 4px; }

  /* architecture */
  .arch { margin: 10px 0 22px; padding: 14px; border-radius: 16px; background: rgba(10, 11, 18, 0.7); border: 1px solid rgba(255, 255, 255, 0.07); }
  .arch svg { width: 100%; height: auto; display: block; }
  .arch .links path, .arch path.links { fill: none; stroke: rgba(129, 140, 248, 0.45); stroke-width: 1.6; stroke-dasharray: 5 6; animation: dash 1.2s linear infinite; }
  @keyframes dash { to { stroke-dashoffset: -22; } }
  .arch .node rect { fill: rgba(18, 20, 28, 0.95); stroke: rgba(129, 140, 248, 0.45); stroke-width: 1.2; }
  .arch .node text { fill: #e2e8f0; font: 500 13px 'Prompt', sans-serif; text-anchor: middle; }
  .arch .node.alt rect { stroke: rgba(34, 211, 238, 0.55); }
  .arch .node.core rect { fill: url(#ag1); stroke: none; filter: drop-shadow(0 0 10px rgba(129, 140, 248, 0.5)); }
  .arch .node.core text { fill: #fff; font-weight: 600; }
  .arch .node.data rect { stroke: rgba(16, 185, 129, 0.5); }
  .arch .node { opacity: 0; animation: nodeIn .5s ease-out forwards; }
  .arch .n0 { animation-delay: .1s; } .arch .n1 { animation-delay: .3s; } .arch .n2 { animation-delay: .5s; } .arch .n3 { animation-delay: .7s; } .arch .n4 { animation-delay: .9s; }
  @keyframes nodeIn { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
  .pkt { fill: #a5b4fc; filter: drop-shadow(0 0 5px #818cf8); }
  .pkt.b { fill: #67e8f9; filter: drop-shadow(0 0 5px #22d3ee); }
  .pkt.c { fill: #6ee7b7; filter: drop-shadow(0 0 5px #10b981); }
  .arch-legend { display: flex; flex-wrap: wrap; gap: 16px; justify-content: center; margin-top: 8px; font-size: 12px; color: #94a3b8; }
  .arch-legend i { display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 6px; vertical-align: -1px; }
  .l0 { border: 1.5px solid #818cf8; } .l2 { background: linear-gradient(90deg, #6366f1, #a855f7); } .l3 { border: 1.5px solid #818cf8; background: rgba(129,140,248,.15); } .l4 { border: 1.5px solid #10b981; }

  /* MCP per menu */
  .mcp-list { display: grid; gap: 12px; margin: 8px 0 18px; }
  .mcp-item { padding: 14px 16px; border-radius: 14px; background: rgba(18, 20, 28, 0.8); border: 1px solid rgba(255, 255, 255, 0.07); border-left: 3px solid var(--c); animation: pop .45s ease-out both; animation-delay: calc(var(--n) * 70ms); transition: box-shadow .25s, transform .25s; }
  .mcp-item:hover { transform: translateX(3px); box-shadow: 0 8px 24px color-mix(in srgb, var(--c) 18%, transparent); }
  .mcp-head { display: flex; align-items: center; gap: 9px; margin-bottom: 8px; }
  .mcp-head b { color: #f1f5f9; font-family: var(--font-en, 'Outfit', sans-serif); }
  .mcp-head small { margin-left: auto; color: #64748b; font-size: 12px; }
  .mcp-dot { width: 9px; height: 9px; border-radius: 50%; background: var(--c); box-shadow: 0 0 0 0 var(--c); animation: pulse 2s infinite; }
  @keyframes pulse { 70% { box-shadow: 0 0 0 8px transparent; } }
  .mcp-prompt { display: flex; gap: 8px; align-items: flex-start; font-size: 13.5px; color: #cbd5e1; padding: 9px 11px; border-radius: 10px; background: rgba(255, 255, 255, 0.03); margin-bottom: 9px; line-height: 1.6; }
  .mcp-prompt button { margin-left: auto; flex: none; background: none; border: 1px solid rgba(255, 255, 255, 0.12); color: #94a3b8; border-radius: 6px; padding: 1px 8px; font-size: 11.5px; cursor: pointer; }
  .mcp-tools { display: flex; flex-wrap: wrap; gap: 6px; }
  .mcp-tools code { font-size: 11.5px; background: color-mix(in srgb, var(--c) 12%, transparent); color: #e2e8f0; }

  /* pager */
  .pager { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 40px; }
  .pg { display: flex; flex-direction: column; gap: 3px; padding: 14px 16px; border-radius: 12px; text-align: left; cursor: pointer; font: inherit; color: inherit; background: rgba(18, 20, 28, 0.7); border: 1px solid rgba(255, 255, 255, 0.08); transition: border-color .25s, transform .25s; }
  .pg.nx { text-align: right; grid-column: 2; }
  .pg:hover { border-color: rgba(129, 140, 248, 0.5); transform: translateY(-2px); }
  .pg small { color: #64748b; font-size: 12px; }
  .pg b { color: #a5b4fc; font-family: var(--font-en, 'Outfit', sans-serif); }
  .foot { text-align: center; color: #475569; font-size: 12px; margin-top: 22px; }

  /* site footer */
  .site-foot { margin-top: 30px; border-top: 1px solid rgba(255, 255, 255, 0.07); background: linear-gradient(180deg, rgba(10, 11, 18, 0.2), rgba(10, 11, 18, 0.85)); position: relative; }
  .site-foot::before { content: ''; position: absolute; top: -1px; left: 0; right: 0; height: 1px; background: linear-gradient(90deg, transparent, #6366f1, #a855f7, #06b6d4, transparent); background-size: 200% 100%; animation: sweep 6s linear infinite; }
  @keyframes sweep { to { background-position: -200% 0; } }
  .sf-top { max-width: 940px; margin: 0 auto; padding: 30px 40px 20px; display: grid; grid-template-columns: 1.6fr repeat(4, 1fr); gap: 24px; }
  .sf-brand { display: flex; gap: 12px; align-items: flex-start; }
  .sf-brand img { width: 42px; height: 42px; object-fit: contain; filter: drop-shadow(0 0 8px rgba(129, 140, 248, 0.45)); }
  .sf-brand b { display: block; color: #f1f5f9; font: 700 16px var(--font-en, 'Outfit', sans-serif); }
  .sf-brand span { color: #64748b; font-size: 12.5px; line-height: 1.6; }
  .sf-col h4 { margin: 0 0 8px; font: 600 12px var(--font-en, 'Outfit', sans-serif); text-transform: uppercase; letter-spacing: .8px; color: #a5b4fc; }
  .sf-col button { display: block; background: none; border: 0; padding: 3px 0; color: #94a3b8; font: inherit; font-size: 13px; cursor: pointer; text-align: left; transition: color .2s, transform .2s; }
  .sf-col button:hover { color: #e2e8f0; transform: translateX(3px); }
  .sf-bottom { max-width: 940px; margin: 0 auto; padding: 14px 40px 22px; display: flex; flex-wrap: wrap; justify-content: space-between; gap: 10px; border-top: 1px solid rgba(255, 255, 255, 0.05); font: 12.5px var(--font-en, 'Outfit', sans-serif); color: #64748b; }
  .sf-meta { display: flex; align-items: center; gap: 8px; }
  .sf-meta i { font-style: normal; color: #334155; }
  .sf-mcp { display: inline-flex; align-items: center; gap: 5px; color: #94a3b8; }

  /* right toc */
  .toc { overflow-y: auto; padding: 26px 16px; border-left: 1px solid rgba(255, 255, 255, 0.05); }
  .toc-title { font: 600 12px var(--font-en, 'Outfit', sans-serif); text-transform: uppercase; letter-spacing: .8px; color: #64748b; margin-bottom: 10px; }
  .toc button { display: block; width: 100%; text-align: left; background: none; border: 0; border-left: 2px solid rgba(255, 255, 255, 0.06); color: #94a3b8; font: inherit; font-size: 12.5px; padding: 5px 10px; cursor: pointer; transition: color .2s, border-color .2s, padding .2s; line-height: 1.5; }
  .toc button:hover { color: #e2e8f0; }
  .toc button.on { color: #c4b5fd; border-left-color: #818cf8; padding-left: 14px; }

  @media (max-width: 1180px) { .layout { grid-template-columns: 250px minmax(0, 1fr); } .toc { display: none; } }
  @media (max-width: 820px) {
    .layout { grid-template-columns: 1fr; }
    .hamb { display: block; }
    .top-links, .search kbd { display: none; }
    .search { width: auto; flex: 1; }
    .nav { position: absolute; z-index: 5; inset: 0 auto 0 0; width: 280px; background: #0a0b12; transform: translateX(-100%); transition: transform .3s; }
    .nav.open { transform: none; box-shadow: 20px 0 40px rgba(0, 0, 0, 0.5); }
    .article { padding: 20px 18px 50px; }
    .title { font-size: 26px; }
    .engine { grid-template-columns: 1fr; } .engine span { grid-column: 1; grid-row: auto; }
    .ui-row { grid-template-columns: 26px 1fr; } .ui-does { grid-column: 2; }
    .sf-top { grid-template-columns: 1fr 1fr; padding: 24px 18px 16px; } .sf-brand { grid-column: 1 / -1; }
    .sf-bottom { padding: 12px 18px 20px; }
  }
  @media (prefers-reduced-motion: reduce) {
    .docs *, .docs *::before, .docs *::after { animation: none !important; transition: none !important; }
    .blk { opacity: 1; transform: none; }
    .arch .node { opacity: 1; }
  }
</style>
