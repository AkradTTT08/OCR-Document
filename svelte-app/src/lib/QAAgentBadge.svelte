<script>
  import { fade } from "svelte/transition";

  /** @type {import('./qaAgentsCatalog.js').SPECTRUM_AGENTS[number] | null} */
  export let agent = null;
  /** @type {'compact' | 'header' | 'hero'} */
  export let variant = "header";
  /** Whether clicking reveals a lightweight anchored specialist popover */
  export let interactive = true;
  /** Horizontal alignment of popover relative to trigger */
  export let popoverAlign = "left";

  let showPopover = false;
  let rootEl = null;

  function togglePopover() {
    if (!interactive) return;
    showPopover = !showPopover;
  }

  function handleWindowClick(e) {
    if (showPopover && rootEl && !rootEl.contains(e.target)) {
      showPopover = false;
    }
  }

  function handleWindowKeydown(e) {
    if (showPopover && e.key === "Escape") {
      showPopover = false;
    }
  }
</script>

<svelte:window on:click={handleWindowClick} on:keydown={handleWindowKeydown} />

{#if agent}
  <div
    bind:this={rootEl}
    class="qa-agent-badge-root variant-{variant}"
    class:is-open={showPopover}
    style="--agent-accent: {agent.color}; --agent-light: {agent.colorLight};"
  >
    {#if interactive}
      <button
        type="button"
        class="qa-agent-plate"
        aria-expanded={showPopover}
        aria-haspopup="true"
        title="{agent.doctorName} — {agent.titleRole}"
        on:click|stopPropagation={togglePopover}
      >
        <span class="portrait-frame">
          <img
            src={agent.portraitUrl}
            alt={agent.doctorName}
            width={variant === "compact" ? 26 : variant === "hero" ? 52 : 44}
            height={variant === "compact" ? 30 : variant === "hero" ? 64 : 54}
            loading="eager"
          />
        </span>

        <span class="agent-copy">
          <span class="agent-name-row">
            <span class="agent-th-name">{agent.doctorName}</span>
            <span class="agent-code-tag">{agent.badgeCode}</span>
          </span>
          {#if variant !== "compact"}
            <span class="agent-role-sub">
              {variant === "hero" ? `${agent.doctorEn} · ${agent.titleRole}` : agent.titleRole}
            </span>
          {/if}
          {#if variant === "hero" && agent.expertise?.length}
            <span class="agent-hero-skills">
              {#each agent.expertise.slice(0, 3) as skill}
                <span class="hero-skill-chip">{skill}</span>
              {/each}
            </span>
          {/if}
        </span>

        <svg
          class="plate-chevron"
          class:rotated={showPopover}
          viewBox="0 0 24 24"
          width="13"
          height="13"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <polyline points="6 9 12 15 18 9"></polyline>
        </svg>
      </button>
    {:else}
      <div class="qa-agent-plate is-static" title="{agent.doctorName} — {agent.titleRole}">
        <span class="portrait-frame">
          <img
            src={agent.portraitUrl}
            alt={agent.doctorName}
            width={variant === "compact" ? 26 : variant === "hero" ? 52 : 44}
            height={variant === "compact" ? 30 : variant === "hero" ? 64 : 54}
            loading="eager"
          />
        </span>

        <span class="agent-copy">
          <span class="agent-name-row">
            <span class="agent-th-name">{agent.doctorName}</span>
            <span class="agent-code-tag">{agent.badgeCode}</span>
          </span>
          {#if variant !== "compact"}
            <span class="agent-role-sub">{agent.titleRole}</span>
          {/if}
        </span>
      </div>
    {/if}

    {#if showPopover}
      <div
        class="agent-profile-popover align-{popoverAlign}"
        role="region"
        aria-label="ข้อมูลผู้เชี่ยวชาญ {agent.doctorName}"
        transition:fade={{ duration: 140 }}
        on:click|stopPropagation
        on:keydown|stopPropagation
      >
        <div class="popover-top">
          <img
            class="popover-portrait"
            src={agent.portraitUrl}
            alt={agent.doctorName}
            width="64"
            height="80"
          />
          <div class="popover-identity">
            <div class="popover-name-row">
              <strong class="popover-th">{agent.doctorName}</strong>
              <span class="popover-code">{agent.badgeCode}</span>
            </div>
            <div class="popover-en">{agent.doctorEn}</div>
            <div class="popover-title">{agent.titleRole}</div>
            <div class="popover-meta">
              {agent.name} · อายุ {agent.age} ปี
            </div>
          </div>
        </div>

        <p class="popover-bio">{agent.appearance}</p>

        {#if agent.expertise?.length}
          <div class="popover-skills">
            {#each agent.expertise as skill}
              <span class="popover-skill-pill">{skill}</span>
            {/each}
          </div>
        {/if}
      </div>
    {/if}
  </div>
{/if}

<style>
  .qa-agent-badge-root {
    position: relative;
    display: inline-flex;
    align-items: center;
    max-width: 100%;
    flex-shrink: 0;
  }

  .qa-agent-plate {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    padding: 6px 11px 6px 6px;
    border-radius: 12px;
    background: rgba(10, 11, 18, 0.76);
    border: 1px solid rgba(255, 255, 255, 0.1);
    color: #f8fafc;
    text-align: left;
    cursor: pointer;
    transition:
      border-color 0.2s cubic-bezier(0.16, 1, 0.3, 1),
      background-color 0.2s cubic-bezier(0.16, 1, 0.3, 1),
      box-shadow 0.2s cubic-bezier(0.16, 1, 0.3, 1);
    max-width: 100%;
  }

  .qa-agent-plate.is-static {
    cursor: default;
    padding-right: 11px;
  }

  .qa-agent-plate:not(.is-static):hover,
  .qa-agent-badge-root.is-open .qa-agent-plate {
    background: rgba(18, 20, 28, 0.92);
    border-color: color-mix(in srgb, var(--agent-accent) 55%, rgba(255, 255, 255, 0.18));
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.38);
  }

  .qa-agent-plate:focus-visible {
    outline: 2px solid var(--agent-accent);
    outline-offset: 2px;
  }

  /* Compact density (slim chrome topbars) */
  .variant-compact .qa-agent-plate {
    gap: 8px;
    padding: 3px 9px 3px 4px;
    border-radius: 10px;
  }

  /* Hero density (ProjectSelection lead banner) */
  .variant-hero {
    display: flex;
    width: fit-content;
    margin: 14px auto 0;
  }

  .variant-hero .qa-agent-plate {
    gap: 14px;
    padding: 9px 14px 9px 9px;
    border-radius: 14px;
    background: rgba(10, 11, 18, 0.84);
    border-color: rgba(255, 255, 255, 0.11);
  }

  .portrait-frame {
    position: relative;
    display: inline-flex;
    flex-shrink: 0;
    border-radius: 8px;
    overflow: hidden;
    border: 1px solid color-mix(in srgb, var(--agent-accent) 45%, rgba(255, 255, 255, 0.14));
    background: #0a0b12;
  }

  .variant-compact .portrait-frame {
    border-radius: 6px;
  }

  .variant-hero .portrait-frame {
    border-radius: 10px;
  }

  .portrait-frame img {
    display: block;
    object-fit: cover;
    object-position: center 15%;
  }

  .agent-copy {
    display: flex;
    flex-direction: column;
    gap: 2px;
    min-width: 0;
  }

  .agent-name-row {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    min-width: 0;
  }

  .agent-th-name {
    font-family: var(--font-th, "Prompt", sans-serif);
    font-size: 13.5px;
    font-weight: 600;
    color: #f8fafc;
    line-height: 1.25;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .variant-compact .agent-th-name {
    font-size: 12px;
  }

  .variant-hero .agent-th-name {
    font-size: 15px;
  }

  .agent-code-tag {
    font-family: var(--font-en, "Outfit", "Inter", sans-serif);
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.05em;
    color: var(--agent-light);
    background: color-mix(in srgb, var(--agent-accent) 18%, rgba(10, 11, 18, 0.9));
    border: 1px solid color-mix(in srgb, var(--agent-accent) 38%, rgba(255, 255, 255, 0.1));
    padding: 1px 6px;
    border-radius: 6px;
    line-height: 1.35;
    flex-shrink: 0;
  }

  .agent-role-sub {
    font-family: var(--font-en, "Outfit", "Inter", sans-serif);
    font-size: 11px;
    font-weight: 500;
    color: #cbd5e1;
    line-height: 1.3;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .variant-hero .agent-role-sub {
    font-size: 12px;
    white-space: normal;
  }

  .agent-hero-skills {
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
    margin-top: 4px;
  }

  .hero-skill-chip {
    font-family: var(--font-en, "Outfit", "Inter", sans-serif);
    font-size: 10.5px;
    font-weight: 500;
    color: #e2e8f0;
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.1);
    padding: 1px 7px;
    border-radius: 6px;
    line-height: 1.4;
  }

  .plate-chevron {
    color: #94a3b8;
    flex-shrink: 0;
    transition: transform 0.18s ease, color 0.18s ease;
  }

  .qa-agent-plate:hover .plate-chevron,
  .qa-agent-badge-root.is-open .plate-chevron {
    color: var(--agent-light);
  }

  .plate-chevron.rotated {
    transform: rotate(180deg);
  }

  /* Anchored lightweight profile popover */
  .agent-profile-popover {
    position: absolute;
    top: calc(100% + 8px);
    left: 0;
    z-index: 60;
    width: min(340px, calc(100vw - 32px));
    padding: 14px;
    border-radius: 14px;
    background: #0a0b12;
    border: 1px solid color-mix(in srgb, var(--agent-accent) 42%, rgba(255, 255, 255, 0.14));
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.58);
    display: flex;
    flex-direction: column;
    gap: 10px;
  }

  .agent-profile-popover.align-right {
    left: auto;
    right: 0;
  }

  .agent-profile-popover.align-center {
    left: 50%;
    transform: translateX(-50%);
  }

  .popover-top {
    display: flex;
    align-items: flex-start;
    gap: 12px;
  }

  .popover-portrait {
    width: 64px;
    height: 80px;
    object-fit: cover;
    object-position: center 15%;
    border-radius: 10px;
    border: 1px solid color-mix(in srgb, var(--agent-accent) 50%, rgba(255, 255, 255, 0.18));
    flex-shrink: 0;
    background: #12141c;
  }

  .popover-identity {
    display: flex;
    flex-direction: column;
    gap: 2px;
    min-width: 0;
  }

  .popover-name-row {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
  }

  .popover-th {
    font-family: var(--font-th, "Prompt", sans-serif);
    font-size: 14.5px;
    font-weight: 600;
    color: #f8fafc;
    line-height: 1.25;
  }

  .popover-code {
    font-family: var(--font-en, "Outfit", "Inter", sans-serif);
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.05em;
    color: var(--agent-light);
    background: color-mix(in srgb, var(--agent-accent) 20%, #0a0b12);
    border: 1px solid color-mix(in srgb, var(--agent-accent) 42%, transparent);
    padding: 1px 6px;
    border-radius: 6px;
  }

  .popover-en {
    font-family: var(--font-en, "Outfit", "Inter", sans-serif);
    font-size: 11.5px;
    color: #94a3b8;
  }

  .popover-title {
    font-family: var(--font-en, "Outfit", "Inter", sans-serif);
    font-size: 12px;
    font-weight: 600;
    color: var(--agent-light);
    margin-top: 2px;
    line-height: 1.3;
  }

  .popover-meta {
    font-family: var(--font-th, "Prompt", sans-serif);
    font-size: 11px;
    color: #cbd5e1;
    margin-top: 2px;
  }

  .popover-bio {
    margin: 0;
    font-family: var(--font-th, "Prompt", sans-serif);
    font-size: 12px;
    line-height: 1.55;
    color: #cbd5e1;
  }

  .popover-skills {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    padding-top: 2px;
  }

  .popover-skill-pill {
    font-family: var(--font-en, "Outfit", "Inter", sans-serif);
    font-size: 11px;
    font-weight: 500;
    color: #e2e8f0;
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.1);
    padding: 2px 8px;
    border-radius: 8px;
  }

  @media (max-width: 640px) {
    .variant-header .agent-role-sub {
      display: none;
    }

    .variant-hero .qa-agent-plate {
      width: 100%;
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .qa-agent-plate,
    .plate-chevron {
      transition: none;
    }
  }
</style>
