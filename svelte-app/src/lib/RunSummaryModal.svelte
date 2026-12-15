<script>
  // Shown when a Phase 5 run ends: the result in numbers, and Spectra Bot (the same 3D model as the
  // Orchestration Lab, /models/pixellabs-companion.glb) walking in. All passed -> it hops and claps
  // with confetti; something failed -> it slumps and cries. The model has no skeleton or clips, so
  // the moves are made here: body bob / tilt plus two small hands and tear drops added in the scene.
  import { onMount, onDestroy, createEventDispatcher } from 'svelte';
  import QAIcon from './QAIcon.svelte';
  import { trapFocus, CAUSE_ICON } from './focusTrap.js';

  export let counts = {};        // passed / failed / skipped / fixme / not_ready / flaky
  export let tcStats = { done: 0, total: 0 };
  export let fileTotal = 0;
  export let durationText = '';
  export let stopped = false;
  export let exporting = false;
  export let causes = {};        // failed tests by cause: { system, script, environment, data, unknown }
  const CAUSE = [['system', 'ระบบที่ทดสอบผิด'], ['script', 'สคริปต์ต้องแก้'], ['environment', 'สภาพแวดล้อม (ระบบช้า/หลุด)'],
                 ['data', 'ข้อมูลทดสอบ'], ['spec', 'รอ BA ยืนยัน Expected'], ['unknown', 'ยังสรุปไม่ได้']];

  const dispatch = createEventDispatcher();
  const passed = (counts.passed || 0) + (counts.flaky || 0);
  const failed = counts.failed || 0;
  const blocked = (counts.skipped || 0) + (counts.fixme || 0);
  const notReady = counts.not_ready || 0;
  const ran = passed + failed;
  const rate = ran ? Math.round((100 * passed) / ran) : null;
  const mood = stopped ? 'stopped' : failed ? 'sad' : passed ? 'happy' : 'stopped';
  const headline = mood === 'happy' ? 'ผ่านทั้งหมด! เยี่ยมมาก'
    : mood === 'sad' ? `มี ${failed} test ที่ไม่ผ่าน`
    : stopped ? 'หยุดการรันก่อนจบ' : 'ไม่มี test ที่ทดสอบได้ในรอบนี้';

  let host;
  let fallback = false;
  let cleanup = () => {};
  const reduceMotion = typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches;
  const confetti = mood === 'happy' && !reduceMotion
    ? Array.from({ length: 70 }, (_, i) => ({
        left: Math.random() * 100, delay: Math.random() * 1.6, dur: 2.4 + Math.random() * 1.8,
        color: ['#4ade80', '#facc15', '#60a5fa', '#f472b6', '#a78bfa'][i % 5], rot: Math.random() * 360
      }))
    : [];

  async function startScene() {
    let THREE, GLTFLoader;
    try {
      THREE = await import('three');
      ({ GLTFLoader } = await import('three/addons/loaders/GLTFLoader.js'));
    } catch { fallback = true; return; }
    if (!host) return;
    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch { fallback = true; return; }
    const w = host.clientWidth || 360, h = host.clientHeight || 300;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(w, h);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(32, w / h, 0.1, 50);
    camera.position.set(0, 1.05, 4.6);
    camera.lookAt(0, 0.8, 0);
    scene.add(new THREE.HemisphereLight(0xdbeafe, 0x1e293b, mood === 'sad' ? 1.4 : 2.1));
    const key = new THREE.DirectionalLight(mood === 'sad' ? 0x93c5fd : 0xffffff, mood === 'sad' ? 1.6 : 2.6);
    key.position.set(2, 4, 3);
    scene.add(key);
    const floor = new THREE.Mesh(new THREE.CircleGeometry(1.1, 48),
      new THREE.MeshBasicMaterial({ color: mood === 'happy' ? 0x22c55e : mood === 'sad' ? 0x3b82f6 : 0x64748b, transparent: true, opacity: 0.18 }));
    floor.rotation.x = -Math.PI / 2;
    scene.add(floor);

    const walker = new THREE.Group();     // moves across the floor
    const body = new THREE.Group();       // bob, tilt, hop
    walker.add(body);
    scene.add(walker);

    // hands for clapping (the model has no arms to move)
    const handMat = new THREE.MeshStandardMaterial({ color: 0xfacc15, emissive: 0x7c5a00, roughness: 0.4 });
    const hands = [-1, 1].map(side => {
      const m = new THREE.Mesh(new THREE.SphereGeometry(0.085, 20, 16), handMat);
      m.position.set(side * 0.42, 0.78, 0.32);
      body.add(m);
      return m;
    });
    hands.forEach(m => (m.visible = mood === 'happy'));

    // tears
    const tearMat = new THREE.MeshStandardMaterial({ color: 0x7dd3fc, emissive: 0x0c4a6e, transparent: true, opacity: 0.9 });
    const tears = mood === 'sad' ? Array.from({ length: 4 }, (_, i) => {
      const m = new THREE.Mesh(new THREE.SphereGeometry(0.03, 12, 10), tearMat);
      m.scale.y = 1.5;
      m.userData = { side: i % 2 ? 1 : -1, phase: Math.floor(i / 2) / 2 };
      body.add(m);
      return m;
    }) : [];

    let loaded = false;
    try {
      const res = await fetch('/models/pixellabs-companion.glb');
      if (!res.ok || (res.headers.get('content-type') || '').includes('text/html')) throw new Error('no model');
      const buf = await res.arrayBuffer();
      await new Promise((resolve, reject) => new GLTFLoader().parse(buf, '/models/', (gltf) => {
        const bot = gltf.scene;
        const box = new THREE.Box3().setFromObject(bot);
        const size = box.getSize(new THREE.Vector3());
        bot.scale.setScalar(size.y > 0.01 ? 1.54 / size.y : 1.5);
        const box2 = new THREE.Box3().setFromObject(bot);
        const c = box2.getCenter(new THREE.Vector3());
        bot.position.set(-c.x, -box2.min.y, -c.z);
        body.add(bot);
        loaded = true;
        resolve();
      }, reject));
    } catch {
      fallback = true;
    }
    if (!loaded) { renderer.dispose(); renderer.domElement.remove(); return; }

    const clock = new THREE.Clock();
    const WALK = reduceMotion ? 0 : 2.2;        // seconds to walk in
    let raf = 0;
    const tick = () => {
      const t = clock.getElapsedTime();
      const walking = t < WALK;
      const k = WALK ? Math.min(1, t / WALK) : 1;
      const ease = 1 - Math.pow(1 - k, 3);
      walker.position.x = -2.6 * (1 - ease);
      walker.rotation.y = walking ? 0.9 * (1 - ease) : 0;
      body.position.y = 0; body.rotation.set(0, 0, 0);
      if (walking) {
        body.position.y = Math.abs(Math.sin(t * 9)) * 0.06;
        body.rotation.z = Math.sin(t * 9) * 0.07;
      } else if (mood === 'happy') {
        const p = t - WALK;
        body.position.y = Math.max(0, Math.sin(p * 5)) * 0.16;          // hops
        body.rotation.y = Math.sin(p * 1.6) * 0.25;
        const clap = (Math.sin(p * 14) + 1) / 2;                          // hands meet in front
        hands[0].position.x = -0.42 + clap * 0.36;
        hands[1].position.x = 0.42 - clap * 0.36;
        hands.forEach(m => (m.position.y = 0.82 + Math.sin(p * 5) * 0.04));
      } else if (mood === 'sad') {
        const p = t - WALK;
        body.rotation.x = 0.28;                                           // head down
        body.rotation.z = Math.sin(p * 18) * 0.02;                        // sobbing
        body.position.y = -0.03 + Math.abs(Math.sin(p * 3)) * 0.02;
        for (const m of tears) {
          const f = ((p * 0.8) + m.userData.phase) % 1;
          m.visible = true;
          m.position.set(m.userData.side * (0.13 + f * 0.04), 1.2 - f * 0.9, 0.44 + f * 0.08);
          m.material.opacity = 0.9 * (1 - f);
        }
      } else {
        body.rotation.y = Math.sin(t * 0.8) * 0.3;                        // looks around
      }
      if (walking) tears.forEach(m => (m.visible = false));
      renderer.render(scene, camera);
      raf = requestAnimationFrame(tick);
    };
    tick();

    const onResize = () => {
      const W = host?.clientWidth || w, H = host?.clientHeight || h;
      renderer.setSize(W, H);
      camera.aspect = W / H;
      camera.updateProjectionMatrix();
    };
    window.addEventListener('resize', onResize);
    cleanup = () => {
      cancelAnimationFrame(raf);
      window.removeEventListener('resize', onResize);
      scene.traverse(o => { o.geometry?.dispose?.(); const m = o.material; (Array.isArray(m) ? m : m ? [m] : []).forEach(x => x.dispose?.()); });
      renderer.dispose();
      renderer.domElement.remove();
    };
  }

  function onKey(e) { if (e.key === 'Escape') dispatch('close'); }
  onMount(() => { startScene(); });
  onDestroy(() => cleanup());
</script>

<svelte:window on:keydown={onKey} />

<div class="rs-backdrop" role="presentation" on:click|self={() => dispatch('close')}>
  <div class="rs-modal {mood}" use:trapFocus role="dialog" aria-modal="true" aria-label="สรุปผลการรัน">
    {#each confetti as c}
      <i class="rs-confetti" style="left:{c.left}%; background:{c.color}; animation-delay:{c.delay}s; animation-duration:{c.dur}s; --rs-rot:{c.rot}deg"></i>
    {/each}
    <div class="rs-stage" bind:this={host}>
      {#if fallback}
        <div class="rs-emoji" aria-hidden="true"><QAIcon name="bot" size={72} strokeWidth={1.6} /></div>
      {/if}
    </div>
    <div class="rs-info">
      <h2>{headline}</h2>
      <div class="rs-sub">สรุปผลการรัน Phase 5</div>
      <div class="rs-grid">
        <div class="ok"><b>{passed}</b><span>ผ่าน</span></div>
        <div class="bad"><b>{failed}</b><span>ไม่ผ่าน</span></div>
        <div class="warn"><b>{blocked}</b><span>Blocked / ข้าม</span></div>
        {#if notReady}<div class="nodata"><b>{notReady}</b><span>Test Data ไม่พร้อม</span></div>{/if}
      </div>
      {#if failed}
        <div class="rs-causes">
          <span>สาเหตุที่ไม่ผ่าน:</span>
          {#each CAUSE.filter(([k]) => causes[k]) as [k, label]}
            <b class={k}><QAIcon name={CAUSE_ICON[k] || 'help'} size={13} /> {label} {causes[k]}</b>
          {/each}
        </div>
      {/if}
      <ul class="rs-facts">
        <li><QAIcon name="flask" size={14} /> Test Case ที่รัน <b>{tcStats.done}/{tcStats.total}</b></li>
        <li><QAIcon name="folder" size={14} /> ไฟล์ <b>{fileTotal}</b></li>
        {#if rate !== null}<li><QAIcon name="target" size={14} /> ผ่าน <b>{rate}%</b> ของข้อที่ทดสอบได้</li>{/if}
        {#if durationText}<li><QAIcon name="clock" size={14} /> ใช้เวลา <b>{durationText}</b></li>{/if}
      </ul>
      <p class="rs-saved"><QAIcon name="save" size={13} /> บันทึกผลรอบนี้ไว้ในประวัติการรันแล้ว</p>
      <div class="rs-actions">
        <button type="button" class="primary" on:click={() => dispatch('close')}>ดูรายละเอียดแต่ละ test</button>
        <button type="button" on:click={() => dispatch('excel')} disabled={exporting}>
          <QAIcon name={exporting ? 'refresh' : 'chart'} size={14} /> {exporting ? 'กำลังออกไฟล์...' : 'Test Case + ผล (Excel)'}
        </button>
        <button type="button" on:click={() => dispatch('history')}>
          <QAIcon name="clock" size={14} /> ประวัติการรัน
        </button>
      </div>
    </div>
  </div>
</div>

<style>
  .rs-backdrop { position: fixed; inset: 0; z-index: calc(var(--z-modal, 10000) + 20); background: rgba(5, 5, 5, 0.78); backdrop-filter: blur(8px); display: flex; align-items: center; justify-content: center; padding: 20px; animation: rs-fade 0.25s ease-out; }
  .rs-modal { position: relative; overflow: hidden; width: min(860px, 100%); display: grid; grid-template-columns: minmax(260px, 1fr) minmax(0, 1.1fr); background: radial-gradient(circle at 25% 30%, rgba(99, 102, 241, 0.2), transparent 60%), #0a0b12; color: var(--text-main, #f8fafc); border: 1px solid rgba(255, 255, 255, 0.1); border-radius: var(--radius-lg, 20px); box-shadow: 0 20px 50px rgba(0, 0, 0, 0.55); animation: rs-pop 0.3s cubic-bezier(0.16, 1, 0.3, 1); }
  .rs-modal.happy { border-color: rgba(74, 222, 128, 0.45); background: radial-gradient(circle at 25% 30%, rgba(34, 197, 94, 0.22), transparent 60%), #0a0b12; }
  .rs-modal.sad { border-color: rgba(248, 113, 113, 0.45); background: radial-gradient(circle at 25% 30%, rgba(59, 130, 246, 0.22), transparent 60%), #0a0b12; }
  .rs-stage { position: relative; min-height: 320px; }
  .rs-stage :global(canvas) { display: block; width: 100%; height: 100%; }
  .rs-emoji { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; color: #a5b4fc; }
  .rs-info { padding: 26px 26px 22px 8px; display: flex; flex-direction: column; gap: 12px; }
  h2 { margin: 0; font-size: 24px; }
  .rs-sub { font-size: 12.5px; color: var(--text-muted, #94a3b8); margin-top: -6px; }
  .happy h2 { color: #86efac; } .sad h2 { color: #fca5a5; }
  .rs-grid { display: flex; gap: 10px; flex-wrap: wrap; }
  .rs-grid div { flex: 1 1 80px; background: #12141c; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: var(--radius-md, 12px); padding: 10px 12px; display: flex; flex-direction: column; }
  .rs-grid b { font-size: 26px; line-height: 1.1; font-family: var(--font-en, 'Outfit', sans-serif); font-variant-numeric: tabular-nums; }
  .rs-grid span { font-size: 12px; color: var(--text-muted, #94a3b8); }
  .rs-grid .ok b { color: #4ade80; } .rs-grid .bad b { color: #f87171; } .rs-grid .warn b { color: #fbbf24; } .rs-grid .nodata b { color: #a5b4fc; }
  .rs-causes { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; font-size: 12.5px; color: var(--text-muted, #94a3b8); }
  .rs-causes b { font-weight: 600; padding: 3px 10px; border-radius: 20px; background: rgba(148, 163, 184, 0.15); color: #e2e8f0; display: inline-flex; align-items: center; gap: 5px; }
  .rs-causes b.system { background: rgba(244, 63, 94, 0.18); color: #fda4af; } .rs-causes b.script { background: rgba(139, 92, 246, 0.2); color: #c4b5fd; }
  .rs-causes b.environment { background: rgba(6, 182, 212, 0.18); color: #67e8f9; } .rs-causes b.data { background: rgba(245, 158, 11, 0.18); color: #fcd34d; }
  .rs-causes b.spec { background: rgba(249, 115, 22, 0.18); color: #fdba74; }
  .rs-facts { margin: 0; padding: 0; list-style: none; display: grid; gap: 5px; font-size: 13.5px; color: #cbd5e1; }
  .rs-facts li { display: flex; align-items: center; gap: 7px; }
  .rs-facts b { color: var(--text-main, #f8fafc); font-family: var(--font-en, 'Outfit', sans-serif); font-variant-numeric: tabular-nums; }
  .rs-saved { margin: 0; font-size: 12.5px; color: var(--text-muted, #94a3b8); display: flex; align-items: center; gap: 6px; }
  .rs-actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 4px; }
  .rs-actions button { background: #12141c; border: 1px solid rgba(255, 255, 255, 0.14); color: #e2e8f0; border-radius: var(--radius-md, 12px); padding: 8px 13px; cursor: pointer; font-size: 13px; display: inline-flex; align-items: center; gap: 6px; }
  .rs-actions button.primary { background: linear-gradient(135deg, #6366f1, #a855f7); border-color: transparent; color: #fff; font-weight: 600; }
  .rs-confetti { position: absolute; top: -14px; width: 8px; height: 13px; border-radius: 2px; z-index: 2; pointer-events: none; transform: translate3d(0, 0, 0) rotate(var(--rs-rot, 0deg)); animation: rs-fall linear infinite; }
  @keyframes rs-fall {
    from { transform: translate3d(0, 0, 0) rotate(var(--rs-rot, 0deg)); }
    to { transform: translate3d(30px, 95vh, 0) rotate(calc(var(--rs-rot, 0deg) + 540deg)); }
  }
  @keyframes rs-pop { from { transform: scale(.96); opacity: 0; } to { transform: none; opacity: 1; } }
  @keyframes rs-fade { from { opacity: 0; } }
  @media (max-width: 720px) {
    .rs-modal { grid-template-columns: 1fr; }
    .rs-stage { min-height: 230px; }
    .rs-info { padding: 4px 20px 20px; }
  }
  @media (prefers-reduced-motion: reduce) { .rs-modal, .rs-backdrop { animation: none; } }
</style>
