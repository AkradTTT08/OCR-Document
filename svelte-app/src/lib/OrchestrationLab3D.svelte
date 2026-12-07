<script>
  import { createEventDispatcher, onMount, onDestroy, tick } from "svelte";
  import { authAllowedMenus, authRole, isMenuAllowedForUser } from "./authStore.js";

  export let agents = [];
  export let activeAgentIds = [];
  export let isFiring = false;
  export let isLoading = false;
  export let inputSourceLabel = "Requirement";
  export let commandSummary = "";
  export let pulseNonce = 0;
  export let focusRequest = null; // Optional external trigger: { id: string | null, nonce: number }
  export let soundEnabled = true;

  const dispatch = createEventDispatcher();

  let rootEl;
  let canvasEl;
  let labelMountEl;

  let selectedAgentId = null;
  let isFullscreen = false;
  let webglError = "";

  // Walking & Interactive 3D Companion Robot + 8 Dr. Scientists Chat & Profile ID Card State
  let activeChatTarget = null; // null | "bot" | agent.id
  let profileCardAgentId = null; // null | agent.id (Holographic 2-inch Scientist ID Card Modal)
  let companionLoaded = false;
  let thinkingByTarget = {};
  let activeCompanionAborts = {};
  let companionReqSeq = {};
  let isDestroyed = false;
  let walkAutoCloseTimer = null;
  let companionIsSpeaking = false;
  let speakingTargetId = null; // null | "bot" | agent.id | `profile:${agent.id}`
  let companionSpeakUntilMs = 0;
  let companionGreetUntilMs = 0;
  let companionChatInput = "";
  let companionChatScrollEl;
  let companionInputEl;
  let companionSpeechTimer = null;
  let stationSpeechTimer = null;

  $: companionIsThinking = Boolean(activeChatTarget && thinkingByTarget[activeChatTarget]);
  $: companionChatOpen = activeChatTarget === "bot";
  $: activeChatAgent = activeChatTarget && activeChatTarget !== "bot"
    ? (agents || []).find((a) => a.id === activeChatTarget) || null
    : null;
  $: profileCardAgent = profileCardAgentId
    ? (agents || []).find((a) => a.id === profileCardAgentId) || null
    : null;

  // ── Studio Thai Male Neural Robot Voice (Backend th-TH-NiwatNeural + Web Audio Sci-Fi Male Robot DSP + Live Analyser) ──
  let audioCtx = null;
  let cachedBotVoice = null;
  let speakingMsgIndex = -1;
  let activeBotSource = null;
  let activeBotOsc = null;
  let activeBotTtsAbort = null;
  let botSpeakToken = 0;
  let botAnalyser = null;
  let botMasterOut = null;
  let botAudioData = null;
  let botVoiceLevel = 0;
  let activeUtteranceNodes = [];
  const botAudioCache = new Map();

  function disconnectUtteranceNodes(nodes) {
    if (!Array.isArray(nodes) || nodes.length === 0) return;
    for (const node of nodes) {
      if (!node) continue;
      try {
        node.disconnect();
      } catch {
        // Already disconnected
      }
    }
  }

  function ensureAudioContext() {
    if (isDestroyed || typeof window === "undefined") return null;
    const Ctor = window.AudioContext || window.webkitAudioContext;
    if (!Ctor) return null;
    if (!audioCtx) {
      audioCtx = new Ctor();
    }
    if (audioCtx.state === "suspended") {
      audioCtx.resume().catch(() => {});
    }
    return audioCtx;
  }

  function playBotSfx(kind = "greet", forcePlay = false) {
    if (isDestroyed || (!forcePlay && !soundEnabled)) return;
    const ctx = ensureAudioContext();
    if (!ctx) return;

    const triggerTones = () => {
      if (ctx.state !== "running") return;
      const now = ctx.currentTime;
      const playTone = (freqStart, freqEnd, startOff, dur, gainPeak = 0.08, type = "sine") => {
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = type;
        osc.frequency.setValueAtTime(freqStart, now + startOff);
        if (freqEnd !== freqStart) {
          osc.frequency.exponentialRampToValueAtTime(Math.max(40, freqEnd), now + startOff + dur);
        }
        gain.gain.setValueAtTime(0.0001, now + startOff);
        gain.gain.linearRampToValueAtTime(gainPeak, now + startOff + Math.min(0.02, dur * 0.25));
        gain.gain.exponentialRampToValueAtTime(0.0001, now + startOff + dur);
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start(now + startOff);
        osc.stop(now + startOff + dur + 0.02);
      };

      if (kind === "greet") {
        // Warm deep male droid greeting cadence
        playTone(293.66, 369.99, 0.0, 0.09, 0.08, "triangle");
        playTone(369.99, 440.0, 0.08, 0.09, 0.085, "triangle");
        playTone(440.0, 587.33, 0.16, 0.13, 0.075, "sine");
      } else if (kind === "think") {
        // Deep subtle tactical droid sonar blip
        playTone(330, 415, 0.0, 0.08, 0.055, "sine");
        playTone(415, 466, 0.085, 0.085, 0.048, "sine");
      } else if (kind === "reply") {
        // Warm baritone confirmation chime right before speaking
        playTone(349.23, 440.0, 0.0, 0.075, 0.065, "triangle");
        playTone(440.0, 523.25, 0.07, 0.11, 0.06, "sine");
      } else if (kind === "walk") {
        // Friendly descending male robot servo farewell
        playTone(440.0, 349.23, 0.0, 0.085, 0.065, "triangle");
        playTone(349.23, 261.63, 0.085, 0.12, 0.06, "sine");
      } else if (kind === "beam") {
        // Deep harmonic prism refraction resonance
        playTone(220, 440, 0.0, 0.24, 0.055, "sine");
        playTone(329.63, 659.25, 0.04, 0.26, 0.045, "triangle");
      } else if (kind === "step") {
        // Subtle low metallic footstep servo tick while patrolling
        playTone(105, 62, 0.0, 0.05, 0.02, "triangle");
      } else if (kind === "toggleOn") {
        playTone(349.23, 523.25, 0.0, 0.11, 0.065, "sine");
      }
    };

    if (ctx.state === "running") {
      triggerTones();
    } else if (kind !== "step") {
      ctx.resume().then(triggerTones).catch(() => {});
    }
  }

  function pickBestBotVoice() {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) return null;
    const voices = window.speechSynthesis.getVoices() || [];
    if (!voices.length) return cachedBotVoice;

    const thaiVoices = voices.filter((v) => String(v.lang || "").toLowerCase().startsWith("th"));
    // Prefer Thai male neural voice (Niwat) if available as local fallback
    const preferred =
      thaiVoices.find((v) => /niwat|male|pattara|google/i.test(v.name)) ||
      thaiVoices[0] ||
      null;
    cachedBotVoice = preferred;
    return cachedBotVoice;
  }

  function cleanTextForSpeech(rawText) {
    return String(rawText || "")
      .replace(/```[\s\S]*?```/g, " ")
      .replace(/`([^`]+)`/g, "$1")
      .replace(/\*\*([^*]+)\*\*/g, "$1")
      .replace(/\[([^\]]+)\]/g, "$1")
      .replace(/^\s*[-*•▪►▸●]\s*/gm, ", ")
      .replace(/\n+/g, ", ")
      .replace(/ดร\.\s*/g, "ดอกเตอร์ ")
      .replace(/\b(\d{1,2})[:.](\d{2})\s*น\.?/g, (_, h, m) =>
        Number(m) === 0 ? ` ${Number(h)} นาฬิกาตรง ` : ` ${Number(h)} นาฬิกา ${Number(m)} นาที `
      )
      .replace(/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}\u{FE0F}\u{200D}]/gu, " ")
      .replace(/Spectra\s*Bot/gi, "สเปกตร้าบอท")
      .replace(/Spectra\s*QA/gi, "สเปกตร้า คิวเอ")
      .replace(/\bOWASP\b/gi, "โอวาสป์")
      .replace(/\bSRS\b/g, "เอสอาร์เอส")
      .replace(/\bAPI\b/g, "เอพีไอ")
      .replace(/\bQA\b/gi, "คิวเอ")
      .replace(/\b3D\b/gi, "สามมิติ")
      .replace(/(นะครับ|นะคะ|ครับผม|ครับ|ค่ะ)\s+(?=[^\s,!?.])/g, "$1, ")
      .replace(/\s*,\s*(?:,\s*)+/g, ", ")
      .replace(/\s+/g, " ")
      .trim();
  }

  function stopBotSpeech() {
    botSpeakToken += 1;
    companionIsSpeaking = false;
    speakingMsgIndex = -1;
    speakingTargetId = null;
    botVoiceLevel = 0;

    if (activeBotTtsAbort) {
      try {
        activeBotTtsAbort.abort();
      } catch {
        // Ignore abort cleanup error
      }
      activeBotTtsAbort = null;
    }
    if (activeBotSource) {
      try {
        activeBotSource.onended = null;
        activeBotSource.stop();
        activeBotSource.disconnect();
      } catch {
        // Already stopped
      }
      activeBotSource = null;
    }
    if (activeBotOsc) {
      try {
        activeBotOsc.stop();
        activeBotOsc.disconnect();
      } catch {
        // Already stopped
      }
      activeBotOsc = null;
    }
    if (activeUtteranceNodes.length > 0) {
      const nodesToClean = activeUtteranceNodes;
      activeUtteranceNodes = [];
      disconnectUtteranceNodes(nodesToClean);
    }
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      try {
        window.speechSynthesis.cancel();
      } catch {
        // Ignore browser speech cancel edge cases
      }
    }
  }

  function playDecodedVoiceBuffer(ctx, audioBuffer, token, msgIndex, voiceOpts = {}) {
    if (isDestroyed || token !== botSpeakToken) return;
    const isRobotDsp = (voiceOpts.dsp || "robot") === "robot";
    const targetKey = voiceOpts.targetId || "bot";

    // Clean up any leftover DSP nodes from an interrupted utterance
    if (activeUtteranceNodes.length > 0) {
      const stale = activeUtteranceNodes;
      activeUtteranceNodes = [];
      disconnectUtteranceNodes(stale);
    }

    const utteranceNodes = [];
    const trackNode = (node) => {
      if (node) utteranceNodes.push(node);
      return node;
    };

    const source = trackNode(ctx.createBufferSource());
    source.buffer = audioBuffer;
    source.playbackRate.value = Number(voiceOpts.playbackRate) || 1.0;

    // Master Compressor + Real-Time Amplitude Analyser for 3D character syllable sync
    const compressor = trackNode(ctx.createDynamicsCompressor());
    compressor.threshold.value = -16;
    compressor.knee.value = 18;
    compressor.ratio.value = 4.2;
    compressor.attack.value = 0.005;
    compressor.release.value = 0.12;

    // Create persistent botAnalyser + ONE persistent botMasterOut GainNode per AudioContext
    // (prevents cumulative N× fan-out clipping & node leak across utterances)
    if (!botAnalyser || botAnalyser.context !== ctx || !botMasterOut || botMasterOut.context !== ctx) {
      try { botAnalyser?.disconnect(); } catch {}
      try { botMasterOut?.disconnect(); } catch {}
      botAnalyser = ctx.createAnalyser();
      botAnalyser.fftSize = 256;
      botAnalyser.smoothingTimeConstant = 0.72;
      botAudioData = new Uint8Array(botAnalyser.fftSize);
      botMasterOut = ctx.createGain();
      botAnalyser.connect(botMasterOut);
      botMasterOut.connect(ctx.destination);
    }

    botMasterOut.gain.value = isRobotDsp ? 1.06 : 1.04;
    compressor.connect(botAnalyser);

    let modOsc = null;

    if (isRobotDsp) {
      // ── Spectra Bot: Silky, Crystal-Clear JARVIS-Style Male Android DSP Rack ──
      const hpFilter = trackNode(ctx.createBiquadFilter());
      hpFilter.type = "highpass";
      hpFilter.frequency.value = 82;

      const chestWarmth = trackNode(ctx.createBiquadFilter());
      chestWarmth.type = "lowshelf";
      chestWarmth.frequency.value = 152;
      chestWarmth.gain.value = 2.6;

      const commsClarity = trackNode(ctx.createBiquadFilter());
      commsClarity.type = "peaking";
      commsClarity.frequency.value = 2500;
      commsClarity.Q.value = 1.0;
      commsClarity.gain.value = 2.0;

      source.connect(hpFilter);
      hpFilter.connect(chestWarmth);
      chestWarmth.connect(commsClarity);

      // Dry Natural Thai Male Voice (92% for crisp Thai tonal & English clarity)
      const dryGain = trackNode(ctx.createGain());
      dryGain.gain.value = 0.92;
      commsClarity.connect(dryGain);
      dryGain.connect(compressor);

      // Subtle Precision Metallic Sheen (12% — clean android timbre without muddy echo)
      const combDelay = trackNode(ctx.createDelay(0.05));
      combDelay.delayTime.value = 0.0065;
      const combBand = trackNode(ctx.createBiquadFilter());
      combBand.type = "bandpass";
      combBand.frequency.value = 1750;
      combBand.Q.value = 0.8;
      const combFeedback = trackNode(ctx.createGain());
      combFeedback.gain.value = 0.16;
      const combOutGain = trackNode(ctx.createGain());
      combOutGain.gain.value = 0.12;

      commsClarity.connect(combDelay);
      combDelay.connect(combBand);
      combBand.connect(combFeedback);
      combFeedback.connect(combDelay);
      combBand.connect(combOutGain);
      combOutGain.connect(compressor);

      // Ultra-Subtle Mechanical Shimmer (1.8% — keeps vowels silky smooth)
      const modTap = trackNode(ctx.createBiquadFilter());
      modTap.type = "bandpass";
      modTap.frequency.value = 1350;
      modTap.Q.value = 1.1;
      const modGain = trackNode(ctx.createGain());
      modGain.gain.value = 0.0;
      modOsc = trackNode(ctx.createOscillator());
      modOsc.type = "sine";
      modOsc.frequency.value = 54;
      const modDepth = trackNode(ctx.createGain());
      modDepth.gain.value = 0.018;

      commsClarity.connect(modTap);
      modTap.connect(modGain);
      modOsc.connect(modDepth);
      modDepth.connect(modGain.gain);
      modGain.connect(compressor);

      // Gentle Lab Room Presence (5%)
      const roomDelay = trackNode(ctx.createDelay(0.1));
      roomDelay.delayTime.value = 0.026;
      const roomLP = trackNode(ctx.createBiquadFilter());
      roomLP.type = "lowpass";
      roomLP.frequency.value = 2300;
      const roomGain = trackNode(ctx.createGain());
      roomGain.gain.value = 0.05;

      commsClarity.connect(roomDelay);
      roomDelay.connect(roomLP);
      roomLP.connect(roomGain);
      roomGain.connect(compressor);
    } else {
      // ── Human Dr. Scientists: Crisp Natural Studio Voice + Subtle Lab Room Presence (ZERO robotic buzz) ──
      const hpFilter = trackNode(ctx.createBiquadFilter());
      hpFilter.type = "highpass";
      hpFilter.frequency.value = 78;

      const warmShelf = trackNode(ctx.createBiquadFilter());
      warmShelf.type = "lowshelf";
      warmShelf.frequency.value = 180;
      warmShelf.gain.value = voiceOpts.gender === "female" ? 1.2 : 2.2;

      const vocalPresence = trackNode(ctx.createBiquadFilter());
      vocalPresence.type = "peaking";
      vocalPresence.frequency.value = 2600;
      vocalPresence.Q.value = 1.0;
      vocalPresence.gain.value = 1.8;

      source.connect(hpFilter);
      hpFilter.connect(warmShelf);
      warmShelf.connect(vocalPresence);

      const dryHuman = trackNode(ctx.createGain());
      dryHuman.gain.value = 0.94;
      vocalPresence.connect(dryHuman);
      dryHuman.connect(compressor);

      // Ultra-subtle lab studio ambience (6%)
      const labEcho = trackNode(ctx.createDelay(0.08));
      labEcho.delayTime.value = 0.026;
      const labEchoLP = trackNode(ctx.createBiquadFilter());
      labEchoLP.type = "lowpass";
      labEchoLP.frequency.value = 2400;
      const labEchoGain = trackNode(ctx.createGain());
      labEchoGain.gain.value = 0.06;

      vocalPresence.connect(labEcho);
      labEcho.connect(labEchoLP);
      labEchoLP.connect(labEchoGain);
      labEchoGain.connect(compressor);
    }

    activeBotSource = source;
    activeBotOsc = modOsc;
    activeUtteranceNodes = utteranceNodes;
    companionIsSpeaking = true;
    speakingMsgIndex = msgIndex;
    speakingTargetId = targetKey;

    source.onended = () => {
      if (modOsc) {
        try {
          modOsc.stop();
          modOsc.disconnect();
        } catch {
          // Ignore stop error
        }
      }
      disconnectUtteranceNodes(utteranceNodes);
      if (activeUtteranceNodes === utteranceNodes) {
        activeUtteranceNodes = [];
      }
      if (activeBotSource === source) {
        activeBotSource = null;
        activeBotOsc = null;
      }
      if (token === botSpeakToken) {
        companionIsSpeaking = false;
        speakingMsgIndex = -1;
        speakingTargetId = null;
        botVoiceLevel = 0;
      }
    };

    if (modOsc) modOsc.start();
    source.start(0);
  }

  function speakFallbackBrowserTts(spoken, token, msgIndex, voiceOpts = {}) {
    if (token !== botSpeakToken) return;
    if (typeof window === "undefined" || !("speechSynthesis" in window)) {
      companionIsSpeaking = false;
      speakingMsgIndex = -1;
      speakingTargetId = null;
      return;
    }
    const voice = pickBestBotVoice();
    // Only use browser SpeechSynthesis if a genuine Thai voice exists; never speak Thai with an English voice!
    if (!voice) {
      companionIsSpeaking = false;
      speakingMsgIndex = -1;
      speakingTargetId = null;
      return;
    }
    try {
      window.speechSynthesis.cancel();
      const utter = new SpeechSynthesisUtterance(spoken);
      utter.voice = voice;
      utter.lang = "th-TH";
      utter.pitch = voiceOpts.gender === "female" ? 1.12 : (voiceOpts.dsp === "robot" ? 0.78 : 0.92);
      utter.rate = 0.98;
      utter.volume = 0.96;
      utter.onstart = () => {
        if (token === botSpeakToken) {
          companionIsSpeaking = true;
          speakingMsgIndex = msgIndex;
          speakingTargetId = voiceOpts.targetId || "bot";
        }
      };
      utter.onend = () => {
        if (token === botSpeakToken) {
          companionIsSpeaking = false;
          speakingMsgIndex = -1;
          speakingTargetId = null;
        }
      };
      utter.onerror = () => {
        if (token === botSpeakToken) {
          companionIsSpeaking = false;
          speakingMsgIndex = -1;
          speakingTargetId = null;
        }
      };
      window.speechSynthesis.speak(utter);
    } catch {
      companionIsSpeaking = false;
      speakingMsgIndex = -1;
      speakingTargetId = null;
    }
  }

  async function speakBotText(rawText, options = {}) {
    const {
      msgIndex = -1,
      forcePlay = false,
      geminiVoice = "Achird",
      voiceStyle = "",
      voice = "th-TH-NiwatNeural",
      gender = "male",
      rate = "+0%",
      pitch = "-6Hz",
      playbackRate = 1.0,
      dsp = "robot",
      targetId = "bot"
    } = options;
    if (isDestroyed || (!forcePlay && !soundEnabled)) return;
    const rawTrimmed = String(rawText || "").trim();
    const fallbackSpoken = cleanTextForSpeech(rawTrimmed);
    if (!rawTrimmed || !fallbackSpoken) return;

    stopBotSpeech();
    const myToken = botSpeakToken;
    const voiceOpts = { geminiVoice, voiceStyle, voice, gender, rate, pitch, playbackRate, dsp, targetId };
    const ctx = ensureAudioContext();
    if (!ctx) {
      speakFallbackBrowserTts(fallbackSpoken, myToken, msgIndex, voiceOpts);
      return;
    }

    companionIsSpeaking = true;
    speakingMsgIndex = msgIndex;
    speakingTargetId = targetId;

    // Pass full persona voice metadata + raw text to /api/qa/bot-tts (Gemini 2.5 Flash TTS + Edge/gTTS fallback)
    const cacheKey = `${geminiVoice}|${gender}|${voice}|${rate}|${pitch}|${rawTrimmed}`;
    try {
      let cachedEntry = botAudioCache.get(cacheKey);
      if (!cachedEntry) {
        const controller = new AbortController();
        activeBotTtsAbort = controller;
        const timeoutId = setTimeout(() => controller.abort(), 18000);
        let res;
        try {
          res = await fetch("/api/qa/bot-tts", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              text: rawTrimmed,
              targetId,
              geminiVoice,
              voiceStyle,
              voice,
              gender,
              rate,
              pitch
            }),
            signal: controller.signal
          });
        } finally {
          clearTimeout(timeoutId);
          if (activeBotTtsAbort === controller) {
            activeBotTtsAbort = null;
          }
        }
        if (isDestroyed || myToken !== botSpeakToken) return;
        if (!res.ok) {
          throw new Error(`TTS HTTP ${res.status}`);
        }
        const ttsEngine = res.headers.get("X-TTS-Engine") || "";
        const buf = await res.arrayBuffer();
        cachedEntry = { buf, engine: ttsEngine };
        if (botAudioCache.size >= 64) {
          const oldest = botAudioCache.keys().next().value;
          botAudioCache.delete(oldest);
        }
        botAudioCache.set(cacheKey, cachedEntry);
      }

      if (isDestroyed || myToken !== botSpeakToken) return;
      if (ctx.state === "suspended") {
        await ctx.resume();
      }
      if (isDestroyed || myToken !== botSpeakToken) return;

      const decoded = await ctx.decodeAudioData(cachedEntry.buf.slice(0));
      if (isDestroyed || myToken !== botSpeakToken) return;
      // Preserve natural studio pitch/tempo on Gemini voices; keep custom playbackRate for Edge/gTTS fallback
      const effectiveVoiceOpts = cachedEntry.engine.startsWith("gemini")
        ? { ...voiceOpts, playbackRate: 1.0 }
        : voiceOpts;
      playDecodedVoiceBuffer(ctx, decoded, myToken, msgIndex, effectiveVoiceOpts);
    } catch {
      if (isDestroyed || myToken !== botSpeakToken) return;
      speakFallbackBrowserTts(fallbackSpoken, myToken, msgIndex, voiceOpts);
    }
  }

  function getVoiceOptionsForTarget(targetKey) {
    if (!targetKey || targetKey === "bot") {
      return {
        geminiVoice: "Achird",
        voiceStyle: "น้ำเสียงผู้ชายนุ่มนวล ฉลาด อารมณ์ดี เป็นกันเอง พูดภาษาไทยและอังกฤษชัดเจนจังหวะลื่นไหล",
        voice: "th-TH-NiwatNeural",
        gender: "male",
        rate: "+0%",
        pitch: "-6Hz",
        playbackRate: 1.0,
        dsp: "robot",
        targetId: "bot"
      };
    }
    const ag = (agents || []).find((a) => a.id === targetKey);
    const vc = ag?.voiceConfig || {};
    return {
      geminiVoice: vc.geminiVoice || (ag?.gender === "female" ? "Sulafat" : "Orus"),
      voiceStyle: vc.voiceStyle || "",
      voice: vc.voice || (ag?.gender === "female" ? "th-TH-PremwadeeNeural" : "th-TH-NiwatNeural"),
      gender: vc.gender || ag?.gender || "male",
      rate: vc.rate || "+0%",
      pitch: vc.pitch || "-4Hz",
      playbackRate: vc.playbackRate || 1.0,
      dsp: vc.dsp || "human",
      targetId: targetKey
    };
  }

  function handleToggleSound() {
    const nextState = !soundEnabled;
    if (!nextState) {
      stopBotSpeech();
    } else {
      ensureAudioContext();
      playBotSfx("toggleOn", true);
    }
    dispatch("toggleSound");
  }

  function replayMessageVoice(text, idx) {
    const tId = activeChatTarget || "bot";
    if (companionIsSpeaking && speakingMsgIndex === idx && speakingTargetId === tId) {
      stopBotSpeech();
      return;
    }
    if (!soundEnabled) {
      dispatch("toggleSound");
    }
    ensureAudioContext();
    playBotSfx("reply", true);
    speakBotText(text, { ...getVoiceOptionsForTarget(tId), msgIndex: idx, forcePlay: true });
  }

  function toggleProfileIntroVoice(agent) {
    if (!agent) return;
    const pTarget = `profile:${agent.id}`;
    if (companionIsSpeaking && speakingTargetId === pTarget) {
      stopBotSpeech();
      return;
    }
    if (!soundEnabled) {
      dispatch("toggleSound");
    }
    ensureAudioContext();
    const introText =
      agent.voiceIntro ||
      `สวัสดีครับ ผม ${agent.doctorName || agent.name} ผู้เชี่ยวชาญด้าน ${agent.roleDesc}`;
    speakBotText(introText, {
      ...getVoiceOptionsForTarget(agent.id),
      targetId: pTarget,
      msgIndex: -2,
      forcePlay: true
    });
  }

  $: if (!soundEnabled) {
    stopBotSpeech();
  }

  function formatBotTime() {
    return new Date().toLocaleTimeString("th-TH", { hour: "2-digit", minute: "2-digit" });
  }

  const DEFAULT_BOT_THREAD = [
    {
      role: "assistant",
      isGreeting: true,
      text: "สวัสดีครับ! ผม **Spectra Bot** 🤖 ผู้ช่วยประจำห้องแล็บ 3D Spectra QA ครับ ชวนคุยเรื่องทั่วไปอย่างถามเวลา กินข้าวยัง เล่าเรื่องเล่นๆ หรือให้ช่วยวางแผน QA และตรวจสถานะห้องแล็บ บอกผมได้เลยนะครับ!",
      time: formatBotTime()
    }
  ];

  // Persistent per-character conversation threads ("bot" + each of the 8 Doctors!)
  let chatThreads = {
    bot: [...DEFAULT_BOT_THREAD]
  };

  function getOrInitThread(targetKey) {
    if (!targetKey) return [];
    if (chatThreads[targetKey]) return chatThreads[targetKey];
    const ag = (agents || []).find((a) => a.id === targetKey);
    const greet =
      ag?.chatGreeting ||
      `สวัสดีครับ ผม **${ag?.doctorName || ag?.name}** ผู้เชี่ยวชาญด้าน ${ag?.roleDesc || "QA"} ยินดีให้คำปรึกษาครับ`;
    chatThreads = {
      ...chatThreads,
      [targetKey]: [{ role: "assistant", isGreeting: true, text: greet, time: formatBotTime() }]
    };
    return chatThreads[targetKey];
  }

  $: activeChatMessages = activeChatTarget ? chatThreads[activeChatTarget] || [] : [];
  $: activeChatQuickPrompts = activeChatAgent
    ? activeChatAgent.quickPrompts || [
        { label: "🪪 แนะนำตัวหน่อย", text: `ช่วยแนะนำตัวและหน้าที่ของ ${activeChatAgent.doctorName} หน่อย` },
        { label: "💡 ขอคำแนะนำ QA", text: activeChatAgent.promptTemplate }
      ]
    : COMPANION_QUICK_PROMPTS;

  const COMPANION_QUICK_PROMPTS = [
    { label: "🕒 กี่โมงแล้ว", text: "ตอนนี้กี่โมงแล้วครับ?" },
    { label: "🍜 กินข้าวยัง", text: "กินข้าวหรือยังครับ?" },
    { label: "📊 สถานะห้องแล็บ", text: "รายงานสถานะห้องแล็บและทีม ดร. ตอนนี้หน่อย" },
    { label: "🚶 เดินตรวจต่อ", text: "เดินตรวจตราห้องแล็บต่อได้เลย" }
  ];

  // Internal bridge from Svelte reactive props -> Three.js animation loop
  let liveActiveSet = new Set();
  let liveIsFiring = false;
  let liveIsLoading = false;
  let burstUntilMs = 0;
  let prevPulseNonce = pulseNonce;
  let prevFocusNonce = 0;

  let focusStationFn = null;
  let focusCompanionFn = null;
  let resumeCompanionWalkFn = null;
  let setCompanionBubbleFn = null;
  let setStationBubbleFn = null;
  let resetCameraFn = null;
  let disposeSceneFn = null;
  let syncLabelsFn = null;

  $: liveActiveSet = new Set(activeAgentIds || []);
  $: liveIsFiring = Boolean(isFiring);
  $: liveIsLoading = Boolean(isLoading);
  $: if (pulseNonce !== prevPulseNonce) {
    prevPulseNonce = pulseNonce;
    burstUntilMs = performance.now() + 3600;
  }
  $: if (focusRequest && focusRequest.nonce && focusRequest.nonce !== prevFocusNonce) {
    prevFocusNonce = focusRequest.nonce;
    if (focusRequest.id) {
      selectStationById(focusRequest.id, false);
    } else {
      handleResetView();
    }
  }
  $: if (syncLabelsFn) {
    syncLabelsFn(liveActiveSet, liveIsFiring || liveIsLoading, selectedAgentId);
  }
  $: selectedAgent = (agents || []).find((a) => a.id === selectedAgentId) || null;

  function showCompanionSpeech(text, durationMs = 5200) {
    if (companionSpeechTimer) clearTimeout(companionSpeechTimer);
    setCompanionBubbleFn?.(text);
    if (text && durationMs > 0) {
      companionSpeechTimer = setTimeout(() => {
        if (activeChatTarget !== "bot") {
          setCompanionBubbleFn?.("");
        }
      }, durationMs);
    }
  }

  function showStationSpeech(agentId, text, durationMs = 0) {
    if (stationSpeechTimer) clearTimeout(stationSpeechTimer);
    setStationBubbleFn?.(agentId, text);
    if (text && durationMs > 0) {
      stationSpeechTimer = setTimeout(() => {
        if (activeChatTarget !== agentId) {
          setStationBubbleFn?.(agentId, "");
        }
      }, durationMs);
    }
  }

  async function scrollCompanionChat() {
    await tick();
    if (companionChatScrollEl) {
      companionChatScrollEl.scrollTop = companionChatScrollEl.scrollHeight;
    }
  }

  function openProfileCard(agent) {
    if (!agent) return;
    stopBotSpeech();
    profileCardAgentId = agent.id;
    selectedAgentId = agent.id;
    focusStationFn?.(agent.id);
    if (soundEnabled) {
      ensureAudioContext();
      playBotSfx("think");
    }
  }

  function closeProfileCard() {
    if (speakingTargetId && String(speakingTargetId).startsWith("profile:")) {
      stopBotSpeech();
    }
    profileCardAgentId = null;
  }

  function abortCompanionRequest(targetKey = null) {
    if (targetKey) {
      companionReqSeq[targetKey] = (companionReqSeq[targetKey] || 0) + 1;
      const ctrl = activeCompanionAborts[targetKey];
      if (ctrl) {
        try { ctrl.abort(); } catch {}
        delete activeCompanionAborts[targetKey];
      }
      if (thinkingByTarget[targetKey]) {
        thinkingByTarget = { ...thinkingByTarget, [targetKey]: false };
      }
      return;
    }
    for (const [key, ctrl] of Object.entries(activeCompanionAborts)) {
      companionReqSeq[key] = (companionReqSeq[key] || 0) + 1;
      try { ctrl.abort(); } catch {}
    }
    activeCompanionAborts = {};
    thinkingByTarget = {};
  }

  function clearWalkAutoCloseTimer() {
    if (walkAutoCloseTimer) {
      clearTimeout(walkAutoCloseTimer);
      walkAutoCloseTimer = null;
    }
  }

  async function openCompanionChat() {
    clearWalkAutoCloseTimer();
    if (activeChatTarget && activeChatTarget !== "bot") {
      abortCompanionRequest(activeChatTarget);
    }
    profileCardAgentId = null;
    selectedAgentId = null;
    setStationBubbleFn?.(null, "");
    getOrInitThread("bot");
    activeChatTarget = "bot";
    companionGreetUntilMs = performance.now() + 900;
    companionSpeakUntilMs = performance.now() + 1800;
    focusCompanionFn?.();
    showCompanionSpeech("สวัสดีครับ! คุยเล่นหรือให้ช่วยเรื่องแล็บ บอกได้เลยนะ 🤖✨", 0);
    if (soundEnabled) {
      ensureAudioContext();
      playBotSfx("greet");
      speakBotText("สวัสดีครับ ผม Spectra Bot ครับ มีอะไรอยากคุยเล่น หรือให้ช่วยดูงานในแล็บ บอกผมได้เลยนะครับ", {
        ...getVoiceOptionsForTarget("bot"),
        msgIndex: 0
      });
    }
    await scrollCompanionChat();
    companionInputEl?.focus();
  }

  async function openAgentChat(agent) {
    if (!agent) return;
    clearWalkAutoCloseTimer();
    if (activeChatTarget && activeChatTarget !== agent.id) {
      abortCompanionRequest(activeChatTarget);
    }
    profileCardAgentId = null;
    if (activeChatTarget === "bot") {
      resumeCompanionWalkFn?.();
      setCompanionBubbleFn?.("");
    }
    selectedAgentId = agent.id;
    focusStationFn?.(agent.id);
    getOrInitThread(agent.id);
    activeChatTarget = agent.id;
    const isFem = agent.gender === "female";
    const greetShort = isFem
      ? `สวัสดีค่ะ ${agent.doctorShort} ยินดีให้คำปรึกษาเรื่อง ${agent.shortName} ค่ะ`
      : `สวัสดีครับ ${agent.doctorShort} ยินดีให้คำปรึกษาเรื่อง ${agent.shortName} ครับ`;
    showStationSpeech(agent.id, greetShort, 0);
    if (soundEnabled) {
      ensureAudioContext();
      playBotSfx("reply");
      speakBotText(greetShort, {
        ...getVoiceOptionsForTarget(agent.id),
        msgIndex: 0
      });
    }
    await scrollCompanionChat();
    companionInputEl?.focus();
  }

  function closeActiveChat(shouldResetCam = true) {
    clearWalkAutoCloseTimer();
    if (!activeChatTarget) return;
    const wasBot = activeChatTarget === "bot";
    const prevId = activeChatTarget;
    abortCompanionRequest(prevId);
    activeChatTarget = null;
    stopBotSpeech();

    if (wasBot) {
      companionGreetUntilMs = performance.now() + 650;
      if (soundEnabled) playBotSfx("walk");
      resumeCompanionWalkFn?.();
      showCompanionSpeech("รับทราบครับ! ขอเดินลาดตระเวนตรวจแล็บต่อก่อนนะ 🚶‍♂️", 3600);
      if (shouldResetCam) resetCameraFn?.();
    } else {
      setStationBubbleFn?.(prevId, "");
      if (shouldResetCam) {
        selectedAgentId = null;
        resetCameraFn?.();
      }
    }
  }

  function buildCharacterFallbackReply(targetKey, userText) {
    const lower = String(userText || "").toLowerCase();
    const now = new Date();
    const hh = String(now.getHours()).padStart(2, "0");
    const mm = String(now.getMinutes()).padStart(2, "0");
    const thaiDays = ["วันอาทิตย์", "วันจันทร์", "วันอังคาร", "วันพุธ", "วันพฤหัสบดี", "วันศุกร์", "วันเสาร์"];
    const thaiMonths = [
      "มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน",
      "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม"
    ];
    const dateLabel = `${thaiDays[now.getDay()]}ที่ ${now.getDate()} ${thaiMonths[now.getMonth()]} พ.ศ. ${now.getFullYear() + 543}`;
    const hourNum = now.getHours();
    const periodLabel =
      hourNum >= 5 && hourNum < 12 ? "ช่วงเช้า" :
      hourNum >= 12 && hourNum < 13 ? "ช่วงเที่ยง" :
      hourNum >= 13 && hourNum < 17 ? "ช่วงบ่าย" :
      hourNum >= 17 && hourNum < 20 ? "ช่วงเย็น" : "ช่วงดึก";

    if (targetKey === "bot") {
      const allAgents = agents || [];
      const activeNames = allAgents
        .filter((a) => (activeAgentIds || []).includes(a.id))
        .map((a) => a.doctorShort || a.shortName);

      if (lower.includes("กี่โมง") || lower.includes("เวลาเท่าไร") || lower.includes("เวลาเท่าไหร่") || lower.includes("กี่ทุ่ม") || lower.includes("time")) {
        return `ตอนนี้เวลา ${hh}:${mm} น. ${periodLabel} ของ${dateLabel} แล้วครับ อย่าลืมพักสายตาบ้างนะครับ`;
      }
      if (lower.includes("วันอะไร") || lower.includes("วันที่เท่าไร") || lower.includes("วันที่เท่าไหร่")) {
        return `วันนี้คือ${dateLabel} ตอนนี้เวลา ${hh}:${mm} น. ครับ`;
      }
      if (lower.includes("กินข้าว") || lower.includes("ทานข้าว") || lower.includes("หิว") || lower.includes("อิ่ม")) {
        return "ผมเพิ่งชาร์จพลังงานจากแกนปริซึมเต็มร้อยไปเมื่อกี้เองครับ ส่วนคุณอย่าลืมหาอะไรอร่อยๆ ทานด้วยนะครับ เดี๋ยวจะไม่มีแรงลุยงานนะ";
      }
      if (lower.includes("เหนื่อย") || lower.includes("ง่วง") || lower.includes("เครียด")) {
        return "พักหายใจลึกๆ สักครู่ก่อนนะครับ เดี๋ยวผมช่วยเฝ้าห้องแล็บให้เอง พักผ่อนให้หายเหนื่อยแล้วค่อยมาลุยกันต่อนะครับ";
      }
      if (lower.includes("แนะนำตัว") || lower.includes("ใคร") || lower.includes("ทำอะไร")) {
        return `ผมชื่อ **Spectra Bot** 🤖 หุ่นยนต์ผู้ช่วยลาดตระเวนประจำห้องแล็บ 3D **Spectra QA** ครับ หน้าที่ของผมคือเดินตรวจตราความเรียบร้อยรอบแท่นปริซึม ประสานงานกับทีม ดร. ทั้ง ${allAgents.length || 8} ท่าน และชวนคุณคุยแก้เหงาได้ตลอดเลยครับ`;
      }
      if (lower.includes("สถานะ") || lower.includes("status") || lower.includes("ห้องแล็บ")) {
        return `📊 **รายงานสถานะห้องแล็บ Spectra QA:**\n• แกนปริซึมกลาง ออนไลน์ 100% พร้อมรับลำแสง ${inputSourceLabel}\n• ทีม ดร. ที่กำลัง Active (${activeNames.length}/${allAgents.length || 8}): ${activeNames.length > 0 ? activeNames.join(", ") : "พร้อมรับคำสั่งทุกสถานี"}\n• โหมดระบบ: ${isFiring || isLoading ? "กำลังยิงลำแสงประมวลผล" : "สแตนด์บายพร้อมทำงาน"} ครับ`;
      }
      return `รับทราบครับ เรื่อง "${userText.slice(0, 48)}${userText.length > 48 ? "..." : ""}" ผมพร้อมคุยและประสานงานกับทีม ดร. ทั้ง ${allAgents.length || 8} ท่านให้เลยครับ 🤖✨`;
    }

    const ag = (agents || []).find((a) => a.id === targetKey);
    if (!ag) return "รับทราบครับ พร้อมดำเนินการให้ทันทีครับ";
    const polite = ag.gender === "female" ? "ค่ะ" : "ครับ";
    const selfPronoun = ag.gender === "female" ? "ดิฉัน" : "ผม";
    if (lower.includes("กี่โมง") || lower.includes("เวลาเท่าไร") || lower.includes("เวลาเท่าไหร่")) {
      return `ตอนนี้เวลา ${hh}:${mm} น. ${periodLabel} แล้ว${polite} อย่าลืมพักสายตาบ้างนะ${polite}`;
    }
    if (lower.includes("กินข้าว") || lower.includes("ทานข้าว") || lower.includes("หิว")) {
      return `${selfPronoun}ทานเรียบร้อยแล้ว${polite} แล้วคุณล่ะ${ag.gender === "female" ? "คะ" : "ครับ"} หาอะไรอร่อยๆ ทานหรือยัง อย่าปล่อยให้หิวนะ${polite}`;
    }
    if (lower.includes("แนะนำตัว") || lower.includes("ประวัติ") || lower.includes("หน้าที่") || lower.includes("บทบาท")) {
      return ag.voiceIntro || `${selfPronoun} **${ag.doctorName}** ผู้ดูแลสถานี **${ag.name}** (${ag.roleDesc})${polite}`;
    }
    return `รับทราบ${polite} ในฐานะผู้ดูแลสถานี **${ag.name}** ${selfPronoun} (**${ag.doctorName}**) แนะนำให้เริ่มตรวจสอบประเด็น "${userText.slice(0, 52)}${userText.length > 52 ? "..." : ""}" โดยยึดหลัก ${(ag.expertise || []).slice(0, 2).join(" และ ")} เพื่อให้ได้มาตรฐานสูงสุดของทีม Spectra QA ${polite}`;
  }

  function renderBotMarkdown(text) {
    return String(text || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(/\n/g, "<br/>");
  }

  async function sendCompanionMessage(overrideText = null) {
    const targetKey = activeChatTarget;
    if (isDestroyed || !targetKey) return;
    const rawText = overrideText !== null ? overrideText : companionChatInput;
    const text = String(rawText || "").trim();
    if (!text || thinkingByTarget[targetKey]) return;

    clearWalkAutoCloseTimer();
    const isBot = targetKey === "bot";
    const targetAg = isBot ? null : (agents || []).find((a) => a.id === targetKey);

    companionChatInput = "";
    const curThread = getOrInitThread(targetKey);
    const updatedUserThread = [...curThread, { role: "user", text, time: formatBotTime() }];
    chatThreads = { ...chatThreads, [targetKey]: updatedUserThread };
    await scrollCompanionChat();

    const lower = text.toLowerCase();
    // Instant friendly movement command for Spectra Bot
    if (isBot && (lower.includes("เดินต่อ") || lower.includes("เดินตรวจต่อ") || lower.includes("ไปเดิน"))) {
      const reply = "ได้เลยครับ! ผมจะกลับไปเดินลาดตระเวนตรวจตราทั้ง 8 สถานีต่อทันที ถ้ามีอะไรเรียกคลิกผมได้ทุกเมื่อนะครับ 🤖🚶‍♂️";
      const nextThread = [...updatedUserThread, { role: "assistant", text: reply, time: formatBotTime() }];
      chatThreads = { ...chatThreads, [targetKey]: nextThread };
      companionSpeakUntilMs = performance.now() + 2200;
      showCompanionSpeech("ได้ครับ! ไปเดินตรวจแล็บต่อก่อนนะ 🚶‍♂️✨", 3600);
      if (soundEnabled && !isDestroyed) {
        ensureAudioContext();
        playBotSfx("walk");
        speakBotText("ได้เลยครับ ผมขอเดินลาดตระเวนตรวจแล็บต่อก่อนนะครับ", {
          ...getVoiceOptionsForTarget("bot"),
          msgIndex: nextThread.length - 1
        });
      }
      await scrollCompanionChat();
      clearWalkAutoCloseTimer();
      walkAutoCloseTimer = setTimeout(() => {
        walkAutoCloseTimer = null;
        if (!isDestroyed && activeChatTarget === "bot") {
          activeChatTarget = null;
          resumeCompanionWalkFn?.();
          resetCameraFn?.();
        }
      }, 2400);
      return;
    }

    if (lower.includes("ยิงลำแสง") || lower.includes("full spectrum")) {
      handleSimulateAll();
    }

    const myReqId = (companionReqSeq[targetKey] = (companionReqSeq[targetKey] || 0) + 1);
    const prevCtrl = activeCompanionAborts[targetKey];
    if (prevCtrl) {
      try { prevCtrl.abort(); } catch {}
    }
    const controller = new AbortController();
    activeCompanionAborts[targetKey] = controller;
    thinkingByTarget = { ...thinkingByTarget, [targetKey]: true };

    if (soundEnabled && !isDestroyed) {
      ensureAudioContext();
      playBotSfx("think");
    }
    if (activeChatTarget === targetKey) {
      if (isBot) {
        showCompanionSpeech("กำลังวิเคราะห์ข้อมูลสักครู่นะครับ... ⚡", 0);
      } else if (targetAg) {
        const thinkMsg = targetAg.gender === "female" ? "กำลังวิเคราะห์ให้สักครู่นะคะ..." : "กำลังวิเคราะห์ให้สักครู่นะครับ...";
        showStationSpeech(targetAg.id, thinkMsg, 0);
      }
    }

    let replyText = "";
    let fallbackNotice = "";
    let timedOut = false;
    const timeoutId = setTimeout(() => {
      timedOut = true;
      controller.abort();
    }, 14000);

    try {
      const activeNames = (agents || [])
        .filter((a) => (activeAgentIds || []).includes(a.id))
        .map((a) => `${a.doctorName} (${a.name})`);

      const historyPayload = updatedUserThread
        .filter((m) => !m.isGreeting && !m.fallbackNotice)
        .slice(-8)
        .map((m) => ({
          role: m.role,
          content: m.text
        }));

      // Send allowlisted `persona_id` + minimal safe identity fields (server resolves canonical persona)
      const personaId = isBot ? "bot" : targetKey;
      const personaPayload = {
        id: personaId,
        is_bot: isBot,
        name: isBot ? "Spectra Bot" : (targetAg?.doctorName || targetAg?.name || ""),
        gender: isBot ? "male" : (targetAg?.gender || "male"),
        active_agents: activeNames.join(", ")
      };

      const res = await fetch("/api/qa/companion-chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          messages: historyPayload,
          persona_id: personaId,
          active_agents: activeNames,
          persona: personaPayload
        }),
        signal: controller.signal
      });

      if (isDestroyed || companionReqSeq[targetKey] !== myReqId) return;

      const contentType = (res.headers.get("content-type") || "").toLowerCase();
      const data = contentType.includes("application/json")
        ? await res.json().catch(() => null)
        : null;

      if (isDestroyed || companionReqSeq[targetKey] !== myReqId) return;

      if (res.ok && data?.response && String(data.response).trim()) {
        replyText = String(data.response).trim();
        if (data.fallback || data.success === false) {
          fallbackNotice = data.error || "ระบบตอบกลับในโหมดสำรองชั่วคราว";
        }
      } else if (data?.fallback && data?.response && String(data.response).trim()) {
        replyText = String(data.response).trim();
        fallbackNotice = data.error || `AI ไม่พร้อมใช้งานชั่วคราว (HTTP ${res.status})`;
      } else {
        fallbackNotice = data?.error || `ไม่สามารถเชื่อมต่อบริการ AI ได้ (HTTP ${res.status}) — แสดงคำตอบสำรอง`;
      }
    } catch (err) {
      if (isDestroyed || companionReqSeq[targetKey] !== myReqId) return;
      if (err?.name === "AbortError" && !timedOut) return;
      fallbackNotice = timedOut
        ? "หมดเวลาการเชื่อมต่อ AI — แสดงคำตอบสำรอง"
        : "เชื่อมต่อบริการ AI ไม่สำเร็จ — แสดงคำตอบสำรอง";
    } finally {
      clearTimeout(timeoutId);
      if (activeCompanionAborts[targetKey] === controller) {
        delete activeCompanionAborts[targetKey];
      }
      if (!isDestroyed && companionReqSeq[targetKey] === myReqId) {
        thinkingByTarget = { ...thinkingByTarget, [targetKey]: false };
      }
    }

    if (isDestroyed || companionReqSeq[targetKey] !== myReqId) return;

    if (!replyText) {
      replyText = buildCharacterFallbackReply(targetKey, text);
    }

    const latestThread = chatThreads[targetKey] || updatedUserThread;
    const replyIndex = latestThread.length;
    chatThreads = {
      ...chatThreads,
      [targetKey]: [
        ...latestThread,
        {
          role: "assistant",
          text: replyText,
          time: formatBotTime(),
          fallbackNotice
        }
      ]
    };

    // Only update bubbles, audio, and scroll if this character is still the active chat target
    if (isDestroyed || activeChatTarget !== targetKey) return;

    companionSpeakUntilMs = performance.now() + 3400;
    const cleanSnippet = replyText.replace(/\*\*/g, "").replace(/\n+/g, " ").trim();
    const bubbleSnippet = cleanSnippet.length > 74 ? `${cleanSnippet.slice(0, 74)}...` : cleanSnippet;
    if (isBot) {
      showCompanionSpeech(bubbleSnippet, 0);
    } else if (targetAg) {
      showStationSpeech(targetAg.id, bubbleSnippet, 0);
    }

    if (soundEnabled) {
      ensureAudioContext();
      playBotSfx("reply");
      speakBotText(replyText, {
        ...getVoiceOptionsForTarget(targetKey),
        msgIndex: replyIndex
      });
    }
    await scrollCompanionChat();
  }

  function handleCompanionInputKeydown(e) {
    e.stopPropagation();
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendCompanionMessage();
    } else if (e.key === "Escape") {
      e.preventDefault();
      closeActiveChat(true);
    }
  }

  function selectStationById(agentId, shouldDispatch = true) {
    const agent = (agents || []).find((a) => a.id === agentId);
    if (!agent) return;
    profileCardAgentId = null;
    if (activeChatTarget && activeChatTarget !== agent.id) {
      clearWalkAutoCloseTimer();
      abortCompanionRequest(activeChatTarget);
      if (activeChatTarget === "bot") {
        resumeCompanionWalkFn?.();
        setCompanionBubbleFn?.("");
      } else {
        setStationBubbleFn?.(activeChatTarget, "");
      }
      activeChatTarget = null;
      stopBotSpeech();
    }
    selectedAgentId = agent.id;
    focusStationFn?.(agent.id);
    if (shouldDispatch) {
      dispatch("selectAgent", { agent });
    }
  }

  function handleResetView() {
    profileCardAgentId = null;
    selectedAgentId = null;
    if (activeChatTarget) {
      closeActiveChat(false);
    }
    setStationBubbleFn?.(null, "");
    resetCameraFn?.();
  }

  function toggleFullscreen() {
    isFullscreen = !isFullscreen;
  }

  function handleKeydown(e) {
    if (e.defaultPrevented) return;
    if (e.key === "Escape") {
      if (profileCardAgentId) {
        e.preventDefault();
        closeProfileCard();
      } else if (activeChatTarget) {
        e.preventDefault();
        closeActiveChat(true);
      } else if (isFullscreen) {
        e.preventDefault();
        isFullscreen = false;
      } else if (selectedAgentId) {
        e.preventDefault();
        handleResetView();
      }
    }
  }

  function handleCardDispatch() {
    if (!selectedAgent) return;
    dispatch("dispatchAgent", { agent: selectedAgent });
  }

  function handleCardOpenModule() {
    if (!selectedAgent) return;
    dispatch("openModule", { agent: selectedAgent });
  }

  function handleSimulateAll() {
    burstUntilMs = performance.now() + 3800;
    if (soundEnabled) {
      ensureAudioContext();
      playBotSfx("beam");
    }
    dispatch("simulateAll");
  }

  onMount(() => {
    let disposed = false;

    // Pre-warm browser SpeechSynthesis voice registry for crisp Thai voice selection
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      pickBestBotVoice();
      window.speechSynthesis.addEventListener?.("voiceschanged", pickBestBotVoice);
    }

    async function initLab3D() {
      if (!canvasEl || !rootEl || !labelMountEl || disposed) return;

      const [
        THREE,
        { OrbitControls },
        { GLTFLoader },
        { CSS2DRenderer, CSS2DObject },
        { EffectComposer },
        { RenderPass },
        { UnrealBloomPass },
        { OutputPass }
      ] = await Promise.all([
        import("three"),
        import("three/addons/controls/OrbitControls.js"),
        import("three/addons/loaders/GLTFLoader.js"),
        import("three/addons/renderers/CSS2DRenderer.js"),
        import("three/addons/postprocessing/EffectComposer.js"),
        import("three/addons/postprocessing/RenderPass.js"),
        import("three/addons/postprocessing/UnrealBloomPass.js"),
        import("three/addons/postprocessing/OutputPass.js")
      ]);

      if (disposed || !canvasEl || !rootEl || !labelMountEl) return;

      let width = Math.max(320, rootEl.clientWidth || 800);
      let height = Math.max(280, rootEl.clientHeight || 500);
      let dpr = Math.min(window.devicePixelRatio || 1, 2);

      const glbAbortController = new AbortController();

      function disposeObject3D(root) {
        if (!root) return;
        root.traverse((obj) => {
          if (obj.geometry) obj.geometry.dispose();
          if (obj.material) {
            const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
            for (const mat of mats) {
              for (const val of Object.values(mat)) {
                if (val && typeof val === "object" && "isTexture" in val && val.isTexture) {
                  val.dispose();
                }
              }
              if (mat.uniforms) {
                for (const u of Object.values(mat.uniforms)) {
                  if (u?.value && typeof u.value === "object" && "isTexture" in u.value && u.value.isTexture) {
                    u.value.dispose();
                  }
                }
              }
              mat.dispose();
            }
          }
        });
      }

      // 1. WebGLRenderer + CSS2DRenderer
      const renderer = new THREE.WebGLRenderer({
        canvas: canvasEl,
        antialias: true,
        powerPreference: "high-performance",
        alpha: false
      });
      renderer.setPixelRatio(dpr);
      renderer.setSize(width, height, false);
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.25;

      const onWebglContextLost = (ev) => {
        ev.preventDefault();
        webglError = "การเชื่อมต่อกราฟิก 3D (WebGL) ถูกขัดจังหวะ กำลังพยายามกู้คืน...";
      };
      const onWebglContextRestored = () => {
        webglError = "";
      };
      renderer.domElement.addEventListener("webglcontextlost", onWebglContextLost, false);
      renderer.domElement.addEventListener("webglcontextrestored", onWebglContextRestored, false);

      const labelRenderer = new CSS2DRenderer();
      labelRenderer.setSize(width, height);
      labelRenderer.domElement.style.position = "absolute";
      labelRenderer.domElement.style.inset = "0";
      labelRenderer.domElement.style.pointerEvents = "none";
      labelRenderer.domElement.style.overflow = "hidden";
      labelMountEl.innerHTML = "";
      labelMountEl.appendChild(labelRenderer.domElement);

      // 2. Enclosed 360° Sci-Fi Lab Dimensions, Architectural Fog & Locked Interior Camera
      const LAB_RADIUS = 22;
      const LAB_HEIGHT = 13;

      const scene = new THREE.Scene();
      scene.background = new THREE.Color(0x0b1222);
      scene.fog = new THREE.FogExp2(0x0b1222, 0.011);

      const camera = new THREE.PerspectiveCamera(50, width / Math.max(1, height), 0.1, 140);
      const overviewCamPos = new THREE.Vector3(0, 7.6, 13.8);
      const overviewTarget = new THREE.Vector3(0, 1.55, 0);
      camera.position.copy(overviewCamPos);

      const controls = new OrbitControls(camera, renderer.domElement);
      controls.target.copy(overviewTarget);
      controls.enableDamping = true;
      controls.dampingFactor = 0.06;
      controls.minDistance = 5.5;
      controls.maxDistance = 15.5;
      controls.minPolarAngle = 0.25;
      controls.maxPolarAngle = Math.PI / 2 - 0.08;
      controls.enablePan = false;
      controls.update();

      // 3. High-Contrast Virtual Studio Environment Map (PMREM) — Slim razor-sharp light slits over pitch dark for jewel facet contrast
      const envScene = new THREE.Scene();
      envScene.background = new THREE.Color(0x010206);
      const envStrips = [
        // Narrow high-contrast overhead & angled studio strips (calibrated for ACES 1.25 + bloom threshold 0.45)
        { size: [12, 0.42], pos: [0, 9.4, 2.2], rot: [Math.PI / 2, 0, 0], color: 0xffffff, intensity: 4.4 },
        { size: [8.5, 0.34], pos: [0, 7.2, 7.6], rot: [Math.PI * 0.35, 0, 0], color: 0xe0f2fe, intensity: 3.4 },
        { size: [0.42, 10.5], pos: [-8.8, 4.4, 5.2], rot: [0, 0.92, 0], color: 0xbae6fd, intensity: 3.8 },
        { size: [0.42, 10.5], pos: [8.8, 4.4, 4.8], rot: [0, -0.96, 0], color: 0x38bdf8, intensity: 3.4 },
        { size: [0.38, 9.5], pos: [-9.0, 3.8, -4.8], rot: [0, 2.1, 0], color: 0xa855f7, intensity: 3.2 },
        { size: [0.38, 9.5], pos: [9.0, 3.8, -4.8], rot: [0, -2.1, 0], color: 0x818cf8, intensity: 3.4 },
        { size: [10, 0.38], pos: [0, 5.8, -8.8], rot: [-0.3, 0, 0], color: 0xffffff, intensity: 3.9 },
        { size: [7.5, 0.3], pos: [-4.8, 1.5, 8.2], rot: [-0.15, 0.45, 0], color: 0x38bdf8, intensity: 2.2 },
        { size: [7.5, 0.3], pos: [4.8, 1.5, 8.2], rot: [-0.15, -0.45, 0], color: 0x8b5cf6, intensity: 2.4 }
      ];
      for (const s of envStrips) {
        const g = new THREE.PlaneGeometry(s.size[0], s.size[1]);
        const m = new THREE.MeshBasicMaterial({
          color: new THREE.Color(s.color).multiplyScalar(s.intensity),
          side: THREE.DoubleSide
        });
        const mesh = new THREE.Mesh(g, m);
        mesh.position.set(...s.pos);
        mesh.rotation.set(...s.rot);
        envScene.add(mesh);
      }
      const pmrem = new THREE.PMREMGenerator(renderer);
      pmrem.compileEquirectangularShader();
      const envRT = pmrem.fromScene(envScene, 0.01);
      scene.environment = envRT.texture;
      scene.environmentIntensity = 0.88;
      envScene.traverse((obj) => {
        if (obj.geometry) obj.geometry.dispose();
        if (obj.material) obj.material.dispose();
      });
      pmrem.dispose();

      // Architectural Lab Lighting (Balanced 360° dual-key directional relief + cool hemisphere fill, zero floor glare blobs)
      const hemiLight = new THREE.HemisphereLight(0x8ab5e8, 0x18253d, 1.15);
      scene.add(hemiLight);

      const archKeyDir = new THREE.DirectionalLight(0xa8d0ff, 0.92);
      archKeyDir.position.set(9, 10, 14);
      scene.add(archKeyDir);

      const archFillDir = new THREE.DirectionalLight(0x7db3fc, 0.72);
      archFillDir.position.set(-10, 9, 12);
      scene.add(archFillDir);

      const archBackDir = new THREE.DirectionalLight(0x60a5fa, 0.48);
      archBackDir.position.set(0, 8, -14);
      scene.add(archBackDir);

      const overheadSpot = new THREE.SpotLight(0xe0f2fe, 4.2, 34, Math.PI / 4.2, 0.65, 1.4);
      overheadSpot.position.set(0, LAB_HEIGHT - 0.8, 2.2);
      overheadSpot.target.position.set(0, 0.5, 0);
      scene.add(overheadSpot);
      scene.add(overheadSpot.target);

      const crystalRimCyan = new THREE.PointLight(0x38bdf8, 2.1, 9.0, 1.9);
      crystalRimCyan.position.set(-2.4, 3.4, 2.3);
      scene.add(crystalRimCyan);

      const crystalRimViolet = new THREE.PointLight(0x8b5cf6, 1.9, 9.0, 1.9);
      crystalRimViolet.position.set(2.4, 3.0, -1.9);
      scene.add(crystalRimViolet);

      const corePointLight = new THREE.PointLight(0x7dd3fc, 2.5, 16, 1.65);
      corePointLight.position.set(0, 2.42, 0);
      scene.add(corePointLight);

      // Dedicated dual overhead studio key lights illuminating the White-Beam Emitter Rig, Gantry & Articulated Robotic Arms cleanly
      const rigFrontLeftLight = new THREE.PointLight(0xdbeafe, 9.5, 14.0, 1.45);
      rigFrontLeftLight.position.set(-3.2, 6.2, 3.6);
      scene.add(rigFrontLeftLight);

      const rigFrontRightLight = new THREE.PointLight(0xdbeafe, 9.5, 14.0, 1.45);
      rigFrontRightLight.position.set(3.2, 6.2, 3.6);
      scene.add(rigFrontRightLight);

      const rigCenterKeyLight = new THREE.PointLight(0xe0f2fe, 7.2, 12.0, 1.45);
      rigCenterKeyLight.position.set(0, 5.6, 2.8);
      scene.add(rigCenterKeyLight);

      const rigBackRimLight = new THREE.PointLight(0x38bdf8, 4.5, 15, 1.5);
      rigBackRimLight.position.set(0, 6.2, -4.0);
      scene.add(rigBackRimLight);

      // Subtle Wall-Hugging Architectural Accent Lights (#38bdf8) tucked tight to the perimeter wall (highlights 3D wall relief without floor glare blobs)
      for (let u = 0; u < 6; u++) {
        const ua = (u / 6) * Math.PI * 2 + Math.PI / 6;
        const uplight = new THREE.PointLight(0x38bdf8, 3.6, 12.0, 1.75);
        uplight.position.set(Math.cos(ua) * (LAB_RADIUS - 1.35), 5.2, Math.sin(ua) * (LAB_RADIUS - 1.35));
        scene.add(uplight);
      }
      for (const cxLight of [-9.5, 9.5]) {
        const ceilWash = new THREE.PointLight(0x60a5fa, 5.2, 22, 1.4);
        ceilWash.position.set(cxLight, LAB_HEIGHT - 2.0, -4.5);
        scene.add(ceilWash);
      }

      // 4. Detailed Industrial Metallic Lab Floor (Procedural map + bumpMap + roughnessMap covering full LAB_RADIUS = 22)
      function createLabFloorTextures(agentCount) {
        const size = 1024;
        const colorCanvas = document.createElement("canvas");
        colorCanvas.width = size;
        colorCanvas.height = size;
        const cCtx = colorCanvas.getContext("2d");

        const bumpCanvas = document.createElement("canvas");
        bumpCanvas.width = size;
        bumpCanvas.height = size;
        const bCtx = bumpCanvas.getContext("2d");

        const roughCanvas = document.createElement("canvas");
        roughCanvas.width = size;
        roughCanvas.height = size;
        const rCtx = roughCanvas.getContext("2d");

        const cx = size / 2;
        const cy = size / 2;

        // Industrial slate-steel base deck (distinct concentric metallic zones)
        const baseGrad = cCtx.createRadialGradient(cx, cy, 40, cx, cy, size * 0.5);
        baseGrad.addColorStop(0.0, "#1c263a");
        baseGrad.addColorStop(0.28, "#161f31");
        baseGrad.addColorStop(0.56, "#141d2e");
        baseGrad.addColorStop(0.82, "#121a2a");
        baseGrad.addColorStop(1.0, "#0f1726");
        cCtx.fillStyle = baseGrad;
        cCtx.fillRect(0, 0, size, size);

        bCtx.fillStyle = "#888888";
        bCtx.fillRect(0, 0, size, size);

        // Brushed glossy panel interior (~0.62 * 0.34 = ~0.21 effective roughness for crisp rainbow reflections)
        rCtx.fillStyle = "#9c9c9c";
        rCtx.fillRect(0, 0, size, size);

        // Concentric industrial steel plate rings with alternating subtle tones
        const ringBands = [
          { rIn: 60, rOut: 105, fill: "rgba(32, 46, 70, 0.45)", rough: "#909090" },
          { rIn: 168, rOut: 224, fill: "rgba(24, 34, 52, 0.52)", rough: "#b0b0b0" },
          { rIn: 280, rOut: 342, fill: "rgba(30, 42, 64, 0.44)", rough: "#a4a4a4" },
          { rIn: 396, rOut: 458, fill: "rgba(22, 32, 48, 0.55)", rough: "#b8b8b8" }
        ];
        for (const rb of ringBands) {
          cCtx.strokeStyle = rb.fill;
          cCtx.lineWidth = rb.rOut - rb.rIn;
          cCtx.beginPath();
          cCtx.arc(cx, cy, (rb.rIn + rb.rOut) * 0.5, 0, Math.PI * 2);
          cCtx.stroke();

          rCtx.strokeStyle = rb.rough;
          rCtx.lineWidth = rb.rOut - rb.rIn;
          rCtx.beginPath();
          rCtx.arc(cx, cy, (rb.rIn + rb.rOut) * 0.5, 0, Math.PI * 2);
          rCtx.stroke();
        }

        // Industrial Metal Grating (ตะแกรงเหล็ก) slotted tread rings along walkway & perimeter
        const gratingBands = [
          { rMid: 204, width: 28, teeth: 144 },
          { rMid: 372, width: 32, teeth: 180 }
        ];
        for (const gb of gratingBands) {
          // Dark perforated tread channel
          cCtx.strokeStyle = "#0b111e";
          cCtx.lineWidth = gb.width;
          cCtx.beginPath();
          cCtx.arc(cx, cy, gb.rMid, 0, Math.PI * 2);
          cCtx.stroke();

          bCtx.strokeStyle = "#484848";
          bCtx.lineWidth = gb.width;
          bCtx.beginPath();
          bCtx.arc(cx, cy, gb.rMid, 0, Math.PI * 2);
          bCtx.stroke();

          rCtx.strokeStyle = "#e0e0e0";
          rCtx.lineWidth = gb.width;
          rCtx.beginPath();
          rCtx.arc(cx, cy, gb.rMid, 0, Math.PI * 2);
          rCtx.stroke();

          // Raised cross-ribs of steel grating
          for (let g = 0; g < gb.teeth; g++) {
            const ga = (g / gb.teeth) * Math.PI * 2;
            const x0 = cx + Math.cos(ga) * (gb.rMid - gb.width * 0.45);
            const y0 = cy + Math.sin(ga) * (gb.rMid - gb.width * 0.45);
            const x1 = cx + Math.cos(ga) * (gb.rMid + gb.width * 0.45);
            const y1 = cy + Math.sin(ga) * (gb.rMid + gb.width * 0.45);

            cCtx.strokeStyle = "#2c3d59";
            cCtx.lineWidth = 2;
            cCtx.beginPath();
            cCtx.moveTo(x0, y0);
            cCtx.lineTo(x1, y1);
            cCtx.stroke();

            bCtx.strokeStyle = "#d8d8d8";
            bCtx.lineWidth = 2;
            bCtx.beginPath();
            bCtx.moveTo(x0, y0);
            bCtx.lineTo(x1, y1);
            bCtx.stroke();
          }
        }

        // Fine concentric lathe-brushed steel grain
        for (let r = 24; r < size * 0.5; r += 4) {
          const shade = 128 + Math.round(Math.sin(r * 0.55) * 12);
          bCtx.strokeStyle = `rgb(${shade},${shade},${shade})`;
          bCtx.lineWidth = 1;
          bCtx.beginPath();
          bCtx.arc(cx, cy, r, 0, Math.PI * 2);
          bCtx.stroke();
        }

        // Recessed Industrial Floor Cable Trenches radiating from central pedestal to each Agent station & outer wall
        const trenchCount = Math.max(6, agentCount);
        for (let i = 0; i < trenchCount; i++) {
          const ang = ((i + 0.5) * Math.PI * 2) / trenchCount;
          const tx0 = cx + Math.cos(ang) * 52;
          const ty0 = cy + Math.sin(ang) * 52;
          const tx1 = cx + Math.cos(ang) * 488;
          const ty1 = cy + Math.sin(ang) * 488;

          // Recessed trench floor
          cCtx.strokeStyle = "#0a0f1a";
          cCtx.lineWidth = 14;
          cCtx.beginPath();
          cCtx.moveTo(tx0, ty0);
          cCtx.lineTo(tx1, ty1);
          cCtx.stroke();

          // Metallic trench flange rails
          cCtx.strokeStyle = "#2b3b55";
          cCtx.lineWidth = 2;
          const nx = -Math.sin(ang) * 7.5;
          const ny = Math.cos(ang) * 7.5;
          cCtx.beginPath();
          cCtx.moveTo(tx0 + nx, ty0 + ny);
          cCtx.lineTo(tx1 + nx, ty1 + ny);
          cCtx.moveTo(tx0 - nx, ty0 - ny);
          cCtx.lineTo(tx1 - nx, ty1 - ny);
          cCtx.stroke();

          bCtx.strokeStyle = "#202020";
          bCtx.lineWidth = 14;
          bCtx.beginPath();
          bCtx.moveTo(tx0, ty0);
          bCtx.lineTo(tx1, ty1);
          bCtx.stroke();

          rCtx.strokeStyle = "#d4d4d4";
          rCtx.lineWidth = 14;
          rCtx.beginPath();
          rCtx.moveTo(tx0, ty0);
          rCtx.lineTo(tx1, ty1);
          rCtx.stroke();
        }

        // Crisp concentric & radial steel deck plate Panel Seams + corner bolts
        const seamRadii = [60, 106, 168, 224, 282, 344, 404, 464];
        for (const sr of seamRadii) {
          cCtx.strokeStyle = "#080d18";
          cCtx.lineWidth = 3;
          cCtx.beginPath();
          cCtx.arc(cx, cy, sr, 0, Math.PI * 2);
          cCtx.stroke();

          cCtx.strokeStyle = "rgba(100, 132, 178, 0.28)";
          cCtx.lineWidth = 1;
          cCtx.beginPath();
          cCtx.arc(cx, cy, sr + 2, 0, Math.PI * 2);
          cCtx.stroke();

          bCtx.strokeStyle = "#1c1c1c";
          bCtx.lineWidth = 3;
          bCtx.beginPath();
          bCtx.arc(cx, cy, sr, 0, Math.PI * 2);
          bCtx.stroke();

          rCtx.strokeStyle = "#f2f2f2";
          rCtx.lineWidth = 4;
          rCtx.beginPath();
          rCtx.arc(cx, cy, sr, 0, Math.PI * 2);
          rCtx.stroke();
        }

        for (let i = 0; i < 24; i++) {
          const ang = (i / 24) * Math.PI * 2;
          const isMajor = i % 3 === 0;
          cCtx.strokeStyle = isMajor ? "#080d18" : "rgba(10, 16, 28, 0.72)";
          cCtx.lineWidth = isMajor ? 2.8 : 1.5;
          cCtx.beginPath();
          cCtx.moveTo(cx + Math.cos(ang) * 58, cy + Math.sin(ang) * 58);
          cCtx.lineTo(cx + Math.cos(ang) * 508, cy + Math.sin(ang) * 508);
          cCtx.stroke();

          bCtx.strokeStyle = isMajor ? "#1e1e1e" : "#404040";
          bCtx.lineWidth = isMajor ? 2.8 : 1.5;
          bCtx.beginPath();
          bCtx.moveTo(cx + Math.cos(ang) * 58, cy + Math.sin(ang) * 58);
          bCtx.lineTo(cx + Math.cos(ang) * 508, cy + Math.sin(ang) * 508);
          bCtx.stroke();

          rCtx.strokeStyle = "#ececec";
          rCtx.lineWidth = isMajor ? 3 : 1.5;
          rCtx.beginPath();
          rCtx.moveTo(cx + Math.cos(ang) * 58, cy + Math.sin(ang) * 58);
          rCtx.lineTo(cx + Math.cos(ang) * 508, cy + Math.sin(ang) * 508);
          rCtx.stroke();
        }

        const colorTex = new THREE.CanvasTexture(colorCanvas);
        colorTex.colorSpace = THREE.SRGBColorSpace;
        colorTex.anisotropy = 8;

        const bumpTex = new THREE.CanvasTexture(bumpCanvas);
        bumpTex.anisotropy = 8;

        const roughTex = new THREE.CanvasTexture(roughCanvas);
        roughTex.anisotropy = 8;

        return { colorTex, bumpTex, roughTex };
      }

      const {
        colorTex: floorColorTex,
        bumpTex: floorBumpTex,
        roughTex: floorRoughTex
      } = createLabFloorTextures((agents || []).length || 8);

      // Full-Chamber Industrial Reflective Metallic Floor extending all the way to the LAB_RADIUS = 22 enclosed walls
      const labFloorGeo = new THREE.CylinderGeometry(LAB_RADIUS + 0.4, LAB_RADIUS + 0.4, 0.36, 72);
      const labFloorMat = new THREE.MeshStandardMaterial({
        map: floorColorTex,
        bumpMap: floorBumpTex,
        bumpScale: 0.045,
        roughnessMap: floorRoughTex,
        roughness: 0.34,
        metalness: 0.76,
        envMapIntensity: 1.45
      });
      const labFloor = new THREE.Mesh(labFloorGeo, labFloorMat);
      labFloor.position.y = -0.18;
      scene.add(labFloor);

      // Outer deck bevel accent ring & perimeter floor trim
      const deckRimGeo = new THREE.RingGeometry(10.2, 10.38, 96);
      const deckRimMat = new THREE.MeshBasicMaterial({
        color: 0x38bdf8,
        transparent: true,
        opacity: 0.36,
        blending: THREE.AdditiveBlending,
        side: THREE.DoubleSide,
        depthWrite: false
      });
      const deckRim = new THREE.Mesh(deckRimGeo, deckRimMat);
      deckRim.rotation.x = -Math.PI / 2;
      deckRim.position.y = 0.008;
      scene.add(deckRim);

      // Concentric glowing floor circuit grooves (calibrated for bloom threshold 0.45)
      const grooveSpecs = [
        { inner: 2.5, outer: 2.55, color: 0x38bdf8, opacity: 0.42 },
        { inner: 4.05, outer: 4.09, color: 0x6366f1, opacity: 0.22 },
        { inner: 7.55, outer: 7.6, color: 0x38bdf8, opacity: 0.28 },
        { inner: 14.8, outer: 14.86, color: 0x38bdf8, opacity: 0.22 },
        { inner: LAB_RADIUS - 1.2, outer: LAB_RADIUS - 1.12, color: 0x38bdf8, opacity: 0.26 }
      ];
      for (const gs of grooveSpecs) {
        const rg = new THREE.RingGeometry(gs.inner, gs.outer, 96);
        const rm = new THREE.MeshBasicMaterial({
          color: gs.color,
          transparent: true,
          opacity: gs.opacity,
          blending: THREE.AdditiveBlending,
          side: THREE.DoubleSide,
          depthWrite: false
        });
        const rMesh = new THREE.Mesh(rg, rm);
        rMesh.rotation.x = -Math.PI / 2;
        rMesh.position.y = 0.006;
        scene.add(rMesh);
      }

      // Subtle architectural degree ticks along walkway ring
      const tickGroup = new THREE.Group();
      const tickGeo = new THREE.PlaneGeometry(0.032, 0.24);
      const tickMat = new THREE.MeshBasicMaterial({
        color: 0x60a5fa,
        transparent: true,
        opacity: 0.25,
        blending: THREE.AdditiveBlending,
        side: THREE.DoubleSide,
        depthWrite: false
      });
      for (let t = 0; t < 48; t++) {
        const a = (t / 48) * Math.PI * 2;
        const tm = new THREE.Mesh(tickGeo, tickMat);
        tm.rotation.x = -Math.PI / 2;
        tm.rotation.z = -a;
        tm.position.set(Math.cos(a) * 9.8, 0.007, Math.sin(a) * 9.8);
        tickGroup.add(tm);
      }
      scene.add(tickGroup);

      // 4B. Full 360° Deeply Dimensional Enclosed Sci-Fi Lab Chamber (Triple-Map Bulkheads, 3D Bay Alcoves, Upper Catwalk, Pipes & Coffered Ceiling)
      const chamberGroup = new THREE.Group();
      scene.add(chamberGroup);

      // Synchronized Quad-Map (color + bump + roughness + subtle architectural emissive) Procedural Sci-Fi Bulkhead Wall Textures
      function createChamberWallTextures() {
        const w = 1024;
        const h = 512;

        const colCanvas = document.createElement("canvas");
        colCanvas.width = w;
        colCanvas.height = h;
        const cCtx = colCanvas.getContext("2d");

        const bmpCanvas = document.createElement("canvas");
        bmpCanvas.width = w;
        bmpCanvas.height = h;
        const bCtx = bmpCanvas.getContext("2d");

        const rghCanvas = document.createElement("canvas");
        rghCanvas.width = w;
        rghCanvas.height = h;
        const rCtx = rghCanvas.getContext("2d");

        const emiCanvas = document.createElement("canvas");
        emiCanvas.width = w;
        emiCanvas.height = h;
        const eCtx = emiCanvas.getContext("2d");

        // Calibrated cool aerospace titanium-slate palette (readable in linear sRGB under ACESFilmic!)
        cCtx.fillStyle = "#1b273d";
        cCtx.fillRect(0, 0, w, h);
        bCtx.fillStyle = "#7a7a7a";
        bCtx.fillRect(0, 0, w, h);
        rCtx.fillStyle = "#9e9e9e";
        rCtx.fillRect(0, 0, w, h);
        eCtx.fillStyle = "#000000";
        eCtx.fillRect(0, 0, w, h);

        const bayW = 512;
        const tierH = 256;

        for (let bx = 0; bx < 2; bx++) {
          for (let by = 0; by < 2; by++) {
            const ox = bx * bayW;
            const oy = by * tierH;

            // Deep recessed shadow channel around each armor module
            cCtx.fillStyle = "#0f1727";
            cCtx.fillRect(ox + 6, oy + 6, bayW - 12, tierH - 12);
            bCtx.fillStyle = "#181818";
            bCtx.fillRect(ox + 6, oy + 6, bayW - 12, tierH - 12);
            rCtx.fillStyle = "#ececec";
            rCtx.fillRect(ox + 6, oy + 6, bayW - 12, tierH - 12);

            // Sculpted Chamfered Octagonal Bulkhead Armor Plate
            const drawChamferPlate = (ctx, x, y, pw, ph, ch) => {
              ctx.beginPath();
              ctx.moveTo(x + ch, y);
              ctx.lineTo(x + pw - ch, y);
              ctx.lineTo(x + pw, y + ch);
              ctx.lineTo(x + pw, y + ph - ch);
              ctx.lineTo(x + pw - ch, y + ph);
              ctx.lineTo(x + ch, y + ph);
              ctx.lineTo(x, y + ph - ch);
              ctx.lineTo(x, y + ch);
              ctx.closePath();
            };

            const grad = cCtx.createLinearGradient(ox, oy + 14, ox, oy + tierH - 14);
            grad.addColorStop(0.0, "#3b5073");
            grad.addColorStop(0.45, "#2b3d5c");
            grad.addColorStop(1.0, "#1f2e48");
            drawChamferPlate(cCtx, ox + 16, oy + 14, bayW - 32, tierH - 28, 24);
            cCtx.fillStyle = grad;
            cCtx.fill();
            cCtx.strokeStyle = "rgba(186, 224, 255, 0.42)";
            cCtx.lineWidth = 2.5;
            cCtx.stroke();

            drawChamferPlate(bCtx, ox + 16, oy + 14, bayW - 32, tierH - 28, 24);
            bCtx.fillStyle = "#d4d4d4";
            bCtx.fill();

            drawChamferPlate(rCtx, ox + 16, oy + 14, bayW - 32, tierH - 28, 24);
            rCtx.fillStyle = "#7a7a7a";
            rCtx.fill();

            // Center vertical heavy expansion joint & horizontal mid-seam
            cCtx.strokeStyle = "#0e1524";
            cCtx.lineWidth = 5;
            cCtx.beginPath();
            cCtx.moveTo(ox + bayW * 0.5, oy + 16);
            cCtx.lineTo(ox + bayW * 0.5, oy + tierH - 16);
            cCtx.stroke();

            bCtx.strokeStyle = "#1c1c1c";
            bCtx.lineWidth = 6;
            bCtx.beginPath();
            bCtx.moveTo(ox + bayW * 0.5, oy + 16);
            bCtx.lineTo(ox + bayW * 0.5, oy + tierH - 16);
            bCtx.stroke();

            // Recessed Ventilation Louver Grille Banks (Left & Right sub-panels)
            for (const subX of [ox + 40, ox + bayW * 0.5 + 24]) {
              const ventW = 192;
              const ventH = 98;
              const ventY = oy + 78;

              cCtx.fillStyle = "#0f1728";
              cCtx.fillRect(subX, ventY, ventW, ventH);
              cCtx.strokeStyle = "#526f99";
              cCtx.lineWidth = 2.5;
              cCtx.strokeRect(subX, ventY, ventW, ventH);

              bCtx.fillStyle = "#1a1a1a";
              bCtx.fillRect(subX, ventY, ventW, ventH);
              rCtx.fillStyle = "#efefef";
              rCtx.fillRect(subX, ventY, ventW, ventH);

              // Individual high-contrast angled metallic louver slats
              for (let sl = 0; sl < 6; sl++) {
                const sy = ventY + 10 + sl * 14;
                cCtx.fillStyle = "#344a6e";
                cCtx.fillRect(subX + 8, sy, ventW - 16, 7);
                cCtx.fillStyle = "rgba(186, 230, 253, 0.45)";
                cCtx.fillRect(subX + 8, sy, ventW - 16, 2);

                bCtx.fillStyle = "#e4e4e4";
                bCtx.fillRect(subX + 8, sy, ventW - 16, 7);
              }
            }

            // Heavy corner bolt rivets
            const rivets = [
              [ox + 34, oy + 32],
              [ox + bayW - 34, oy + 32],
              [ox + 34, oy + tierH - 32],
              [ox + bayW - 34, oy + tierH - 32],
              [ox + bayW * 0.5 - 16, oy + 32],
              [ox + bayW * 0.5 + 16, oy + 32]
            ];
            for (const [rx, ry] of rivets) {
              cCtx.fillStyle = "#0c1322";
              cCtx.beginPath();
              cCtx.arc(rx, ry, 5.5, 0, Math.PI * 2);
              cCtx.fill();
              cCtx.fillStyle = "#7a98c4";
              cCtx.beginPath();
              cCtx.arc(rx - 1, ry - 1, 2.8, 0, Math.PI * 2);
              cCtx.fill();

              bCtx.fillStyle = "#ffffff";
              bCtx.beginPath();
              bCtx.arc(rx, ry, 5, 0, Math.PI * 2);
              bCtx.fill();
            }

            // Subtle self-illuminated architectural technical accents (glow softly in emissiveMap without blooming out)
            cCtx.fillStyle = "rgba(147, 197, 253, 0.68)";
            cCtx.font = "700 13px monospace";
            cCtx.fillText(`LAB-BULKHEAD // BAY-0${bx + by * 2 + 1}`, ox + 46, oy + 56);

            eCtx.fillStyle = by === 0 ? "#1f6f99" : "#2d4c8c";
            eCtx.fillRect(ox + bayW - 96, oy + 46, 38, 6);
            eCtx.fillStyle = "#164e70";
            for (let t = 0; t < 8; t++) {
              eCtx.fillRect(ox + 44 + t * 14, oy + tierH - 42, 7, 11);
            }
            // Thin recessed cyan perimeter panel glow trim
            eCtx.strokeStyle = "rgba(38, 120, 175, 0.35)";
            eCtx.lineWidth = 2;
            drawChamferPlate(eCtx, ox + 16, oy + 14, bayW - 32, tierH - 28, 24);
            eCtx.stroke();
          }
        }

        const colorTex = new THREE.CanvasTexture(colCanvas);
        colorTex.colorSpace = THREE.SRGBColorSpace;
        colorTex.wrapS = THREE.RepeatWrapping;
        colorTex.wrapT = THREE.RepeatWrapping;
        colorTex.repeat.set(6, 2);
        colorTex.anisotropy = 8;

        const bumpTex = new THREE.CanvasTexture(bmpCanvas);
        bumpTex.wrapS = THREE.RepeatWrapping;
        bumpTex.wrapT = THREE.RepeatWrapping;
        bumpTex.repeat.set(6, 2);
        bumpTex.anisotropy = 8;

        const roughTex = new THREE.CanvasTexture(rghCanvas);
        roughTex.wrapS = THREE.RepeatWrapping;
        roughTex.wrapT = THREE.RepeatWrapping;
        roughTex.repeat.set(6, 2);
        roughTex.anisotropy = 8;

        const emissiveTex = new THREE.CanvasTexture(emiCanvas);
        emissiveTex.colorSpace = THREE.SRGBColorSpace;
        emissiveTex.wrapS = THREE.RepeatWrapping;
        emissiveTex.wrapT = THREE.RepeatWrapping;
        emissiveTex.repeat.set(6, 2);
        emissiveTex.anisotropy = 8;

        return { colorTex, bumpTex, roughTex, emissiveTex };
      }

      // Procedural Radial Coffered Ceiling Texture (map + bumpMap)
      function createCeilingCofferTextures() {
        const sz = 1024;
        const cCanvas = document.createElement("canvas");
        cCanvas.width = sz;
        cCanvas.height = sz;
        const cCtx = cCanvas.getContext("2d");

        const bCanvas = document.createElement("canvas");
        bCanvas.width = sz;
        bCanvas.height = sz;
        const bCtx = bCanvas.getContext("2d");

        const cx = sz / 2;
        const cy = sz / 2;
        cCtx.fillStyle = "#263652";
        cCtx.fillRect(0, 0, sz, sz);
        bCtx.fillStyle = "#808080";
        bCtx.fillRect(0, 0, sz, sz);

        for (const r of [110, 210, 315, 420, 490]) {
          cCtx.strokeStyle = "#0e1524";
          cCtx.lineWidth = 8;
          cCtx.beginPath();
          cCtx.arc(cx, cy, r, 0, Math.PI * 2);
          cCtx.stroke();

          cCtx.strokeStyle = "rgba(148, 197, 255, 0.34)";
          cCtx.lineWidth = 2;
          cCtx.beginPath();
          cCtx.arc(cx, cy, r + 5, 0, Math.PI * 2);
          cCtx.stroke();

          bCtx.strokeStyle = "#1c1c1c";
          bCtx.lineWidth = 9;
          bCtx.beginPath();
          bCtx.arc(cx, cy, r, 0, Math.PI * 2);
          bCtx.stroke();
        }
        for (let i = 0; i < 24; i++) {
          const a = (i / 24) * Math.PI * 2;
          cCtx.strokeStyle = "#0e1524";
          cCtx.lineWidth = i % 2 === 0 ? 6 : 3;
          cCtx.beginPath();
          cCtx.moveTo(cx + Math.cos(a) * 90, cy + Math.sin(a) * 90);
          cCtx.lineTo(cx + Math.cos(a) * 510, cy + Math.sin(a) * 510);
          cCtx.stroke();

          bCtx.strokeStyle = "#222222";
          bCtx.lineWidth = i % 2 === 0 ? 7 : 3;
          bCtx.beginPath();
          bCtx.moveTo(cx + Math.cos(a) * 90, cy + Math.sin(a) * 90);
          bCtx.lineTo(cx + Math.cos(a) * 510, cy + Math.sin(a) * 510);
          bCtx.stroke();
        }

        const colorTex = new THREE.CanvasTexture(cCanvas);
        colorTex.colorSpace = THREE.SRGBColorSpace;
        const bumpTex = new THREE.CanvasTexture(bCanvas);
        return { colorTex, bumpTex };
      }

      const {
        colorTex: wallColorTex,
        bumpTex: wallBumpTex,
        roughTex: wallRoughTex,
        emissiveTex: wallEmissiveTex
      } = createChamberWallTextures();

      const chamberWallMat = new THREE.MeshStandardMaterial({
        map: wallColorTex,
        bumpMap: wallBumpTex,
        bumpScale: 0.2,
        roughnessMap: wallRoughTex,
        emissiveMap: wallEmissiveTex,
        emissive: new THREE.Color(0xffffff),
        emissiveIntensity: 0.85,
        color: 0xffffff,
        roughness: 0.44,
        metalness: 0.38,
        side: THREE.BackSide,
        envMapIntensity: 1.35
      });
      const chamberWall = new THREE.Mesh(
        new THREE.CylinderGeometry(LAB_RADIUS, LAB_RADIUS, LAB_HEIGHT, 48, 1, true),
        chamberWallMat
      );
      chamberWall.position.y = LAB_HEIGHT * 0.5;
      chamberGroup.add(chamberWall);

      // Enclosed Coffered Ceiling Roof Cap
      const { colorTex: ceilColorTex, bumpTex: ceilBumpTex } = createCeilingCofferTextures();
      const ceilingMat = new THREE.MeshStandardMaterial({
        map: ceilColorTex,
        bumpMap: ceilBumpTex,
        bumpScale: 0.16,
        color: 0xffffff,
        roughness: 0.45,
        metalness: 0.42,
        envMapIntensity: 1.25
      });
      const ceilingRoof = new THREE.Mesh(new THREE.CircleGeometry(LAB_RADIUS + 0.5, 48), ceilingMat);
      ceilingRoof.rotation.x = Math.PI / 2;
      ceilingRoof.position.y = LAB_HEIGHT;
      chamberGroup.add(ceilingRoof);

      // Sculpted Multi-Tier Structural Alloy Materials (clear tonal hierarchy from deep shadow cavity -> armored monolith -> bright brushed alloy bevels)
      const wallRecessDarkMat = new THREE.MeshStandardMaterial({
        color: 0x0c1424,
        roughness: 0.62,
        metalness: 0.36,
        envMapIntensity: 0.9
      });
      const ceilingTrussMat = new THREE.MeshStandardMaterial({
        color: 0x334766,
        roughness: 0.34,
        metalness: 0.5,
        envMapIntensity: 1.55
      });
      const wallArmorPanelMat = new THREE.MeshStandardMaterial({
        color: 0x3e567b,
        roughness: 0.3,
        metalness: 0.44,
        envMapIntensity: 1.65
      });
      const wallTrimAlloyMat = new THREE.MeshStandardMaterial({
        color: 0x6f8bb3,
        roughness: 0.24,
        metalness: 0.56,
        envMapIntensity: 1.85
      });
      const wallSconceLedMat = new THREE.MeshBasicMaterial({
        color: 0x7dd3fc,
        transparent: true,
        opacity: 0.76,
        blending: THREE.AdditiveBlending,
        depthWrite: false
      });
      const wallCoveGlowMat = new THREE.MeshBasicMaterial({
        color: 0x38bdf8,
        transparent: true,
        opacity: 0.48,
        blending: THREE.AdditiveBlending,
        depthWrite: false
      });
      const wallVentCoreMat = new THREE.MeshBasicMaterial({
        color: 0x38bdf8,
        transparent: true,
        opacity: 0.24,
        blending: THREE.AdditiveBlending,
        depthWrite: false
      });
      const wallAmberLedMat = new THREE.MeshBasicMaterial({
        color: 0xf59e0b,
        transparent: true,
        opacity: 0.85,
        blending: THREE.AdditiveBlending,
        depthWrite: false
      });
      const galleryGlassMat = new THREE.MeshStandardMaterial({
        color: 0x102c4f,
        roughness: 0.14,
        metalness: 0.28,
        emissive: new THREE.Color(0x164e7a),
        emissiveIntensity: 0.55,
        envMapIntensity: 1.8
      });

      for (const cr of [5.8, 11.4, 16.8, LAB_RADIUS - 0.6]) {
        const cRing = new THREE.Mesh(new THREE.TorusGeometry(cr, cr > 15 ? 0.3 : 0.22, 10, 64), ceilingTrussMat);
        cRing.rotation.x = Math.PI / 2;
        cRing.position.y = LAB_HEIGHT - 0.35;
        chamberGroup.add(cRing);
      }
      for (const lr of [8.6, 14.2]) {
        const ceilLedRing = new THREE.Mesh(
          new THREE.RingGeometry(lr - 0.08, lr + 0.08, 72),
          new THREE.MeshBasicMaterial({
            color: 0x38bdf8,
            transparent: true,
            opacity: 0.32,
            blending: THREE.AdditiveBlending,
            side: THREE.DoubleSide,
            depthWrite: false
          })
        );
        ceilLedRing.rotation.x = Math.PI / 2;
        ceilLedRing.position.y = LAB_HEIGHT - 0.08;
        chamberGroup.add(ceilLedRing);
      }

      // 12 Monumental Multi-Part Structural Pillars + Multi-Depth 3D Wall Bay Alcoves, Floating Monoliths, Physical Louver Blades & Upper Gallery Viewports
      const pillarMat = new THREE.MeshStandardMaterial({
        color: 0x334868,
        roughness: 0.34,
        metalness: 0.46,
        envMapIntensity: 1.6
      });
      const pillarAccentMat = new THREE.MeshBasicMaterial({
        color: 0x38bdf8,
        transparent: true,
        opacity: 0.58,
        blending: THREE.AdditiveBlending,
        depthWrite: false
      });

      const pillarRadius = LAB_RADIUS - 1.05;
      const pillarCount = 12;
      const pillarCoreGeo = new THREE.BoxGeometry(0.82, LAB_HEIGHT, 1.38);
      const pillarFlangeGeo = new THREE.BoxGeometry(0.22, LAB_HEIGHT - 0.4, 1.66);
      const pillarCollarGeo = new THREE.BoxGeometry(1.48, 0.48, 1.62);
      const pillarFootGeo = new THREE.BoxGeometry(1.68, 1.45, 2.2);
      const pillarFootSlopeGeo = new THREE.BoxGeometry(1.12, 1.4, 0.72);
      const pillarCorbelGeo = new THREE.BoxGeometry(0.68, 0.95, 0.78);
      const pillarSegLedGeo = new THREE.PlaneGeometry(0.11, 2.15);
      const ceilingBeamGeo = new THREE.BoxGeometry(0.48, 0.56, LAB_RADIUS - 4.2);

      // Shared Multi-Depth 3D Wall Bay Relief Geometries (shifted inward to bayR = LAB_RADIUS - 0.58 to clear wall sagitta cleanly!)
      const bayBackRecessGeo = new THREE.BoxGeometry(6.5, 5.2, 0.14);
      const bayWainscotGeo = new THREE.BoxGeometry(8.6, 1.24, 0.62);
      const bayWainscotCapGeo = new THREE.BoxGeometry(8.65, 0.14, 0.72);
      const bayLintelGeo = new THREE.BoxGeometry(8.5, 0.48, 0.74);
      const bayJambGeo = new THREE.BoxGeometry(0.42, 5.35, 0.62);
      const bayMonolithGeo = new THREE.BoxGeometry(2.42, 3.25, 0.36);
      const bayMonolithTrimGeo = new THREE.BoxGeometry(2.48, 0.12, 0.44);
      const bayCoveVGeo = new THREE.PlaneGeometry(0.085, 3.35);
      const bayCoveHGeo = new THREE.PlaneGeometry(5.55, 0.08);
      const baySpineGeo = new THREE.BoxGeometry(0.28, 3.65, 0.42);
      const bayConsoleBoxGeo = new THREE.BoxGeometry(0.88, 1.12, 0.32);
      const bayConsoleLedGeo = new THREE.PlaneGeometry(0.56, 0.09);
      const bayAmberDotGeo = new THREE.PlaneGeometry(0.14, 0.08);
      const bayDiagBraceGeo = new THREE.BoxGeometry(0.24, 1.75, 0.46);
      const bayCatwalkBracketGeo = new THREE.BoxGeometry(0.32, 0.85, 1.05);
      const bayVentPlenumGeo = new THREE.BoxGeometry(4.95, 0.96, 0.24);
      const bayVentCoreGeo = new THREE.PlaneGeometry(4.65, 0.74);
      const bayVentBladeGeo = new THREE.BoxGeometry(4.78, 0.08, 0.34);
      const baySconceHoodGeo = new THREE.BoxGeometry(3.8, 0.18, 0.46);
      const baySconceLedGeo = new THREE.PlaneGeometry(3.4, 0.1);
      const bayPipeRiserGeo = new THREE.CylinderGeometry(0.12, 0.12, LAB_HEIGHT - 1.0, 10);
      const bayPipeClampGeo = new THREE.BoxGeometry(0.44, 0.22, 0.38);
      const bayHorizClampGeo = new THREE.BoxGeometry(0.34, 0.72, 0.38);
      const bayGalleryFrameGeo = new THREE.BoxGeometry(5.5, 2.05, 0.44);
      const bayGalleryGlassGeo = new THREE.PlaneGeometry(5.1, 1.62);
      const bayGalleryMullionGeo = new THREE.BoxGeometry(0.18, 1.74, 0.24);
      const bayGalleryGlowGeo = new THREE.PlaneGeometry(4.8, 0.16);

      const catwalkY = 7.02;

      for (let p = 0; p < pillarCount; p++) {
        const pAngle = (p / pillarCount) * Math.PI * 2 + Math.PI / 12;
        const px = Math.cos(pAngle) * pillarRadius;
        const pz = Math.sin(pAngle) * pillarRadius;

        const pillarWrap = new THREE.Group();
        pillarWrap.position.set(px, 0, pz);
        pillarWrap.lookAt(0, 0, 0);

        const core = new THREE.Mesh(pillarCoreGeo, pillarMat);
        core.position.y = LAB_HEIGHT * 0.5;
        pillarWrap.add(core);

        for (const side of [-1, 1]) {
          const flange = new THREE.Mesh(pillarFlangeGeo, wallTrimAlloyMat);
          flange.position.set(side * 0.5, LAB_HEIGHT * 0.5, 0.1);
          pillarWrap.add(flange);
        }

        const foot = new THREE.Mesh(pillarFootGeo, pillarMat);
        foot.position.set(0, 0.72, 0.32);
        pillarWrap.add(foot);

        // Angled armored plinth ramp on front of pillar footing
        const footSlope = new THREE.Mesh(pillarFootSlopeGeo, wallTrimAlloyMat);
        footSlope.position.set(0, 1.12, 1.08);
        footSlope.rotation.x = -0.52;
        pillarWrap.add(footSlope);

        for (const collarY of [3.45, catwalkY, 10.1]) {
          const collar = new THREE.Mesh(pillarCollarGeo, wallTrimAlloyMat);
          collar.position.set(0, collarY, 0.16);
          pillarWrap.add(collar);
        }

        // Cantilevered structural corbel physically supporting the 360° mezzanine catwalk deck
        const catwalkCorbel = new THREE.Mesh(pillarCorbelGeo, ceilingTrussMat);
        catwalkCorbel.position.set(0, catwalkY - 0.52, 0.72);
        catwalkCorbel.rotation.x = 0.54;
        pillarWrap.add(catwalkCorbel);

        const haunch = new THREE.Mesh(new THREE.BoxGeometry(0.76, 2.8, 0.88), ceilingTrussMat);
        haunch.position.set(0, LAB_HEIGHT - 1.4, 1.12);
        haunch.rotation.x = 0.62;
        pillarWrap.add(haunch);

        // 3 Segmented optical architectural light-slots running up each monumental pillar
        for (const ly of [2.35, 5.18, 8.6]) {
          const segLed = new THREE.Mesh(pillarSegLedGeo, pillarAccentMat);
          segLed.position.set(0, ly, 0.72);
          pillarWrap.add(segLed);
        }

        chamberGroup.add(pillarWrap);

        // Radial Steel Ceiling Truss Beam
        const trussBeam = new THREE.Mesh(ceilingBeamGeo, ceilingTrussMat);
        const midR = (LAB_RADIUS - 1.2 + 3.2) * 0.5;
        trussBeam.position.set(Math.cos(pAngle) * midR, LAB_HEIGHT - 0.55, Math.sin(pAngle) * midR);
        trussBeam.lookAt(0, LAB_HEIGHT - 0.55, 0);
        chamberGroup.add(trussBeam);

        // Multi-Depth 3D Sculpted Wall Bay Relief Assembly midway between pillar p and pillar p+1
        // Placed at bayR = LAB_RADIUS - 0.58 so the full 8.6m bay width stays cleanly INSIDE cylinder sagitta with zero clipping
        const bayAngle = pAngle + Math.PI / pillarCount;
        const bayR = LAB_RADIUS - 0.58;
        const bayGroup = new THREE.Group();
        bayGroup.position.set(Math.cos(bayAngle) * bayR, 0, Math.sin(bayAngle) * bayR);
        bayGroup.lookAt(0, 0, 0);

        // Depth Layer 1: Dark Shadow Alcove Cavity Backing + Armored Lower Wainscot + Upper Transom Lintel
        const backRecess = new THREE.Mesh(bayBackRecessGeo, wallRecessDarkMat);
        backRecess.position.set(0, 3.85, -0.02);
        bayGroup.add(backRecess);

        const wainscot = new THREE.Mesh(bayWainscotGeo, pillarMat);
        wainscot.position.set(0, 0.62, 0.24);
        bayGroup.add(wainscot);

        const wainscotCap = new THREE.Mesh(bayWainscotCapGeo, wallTrimAlloyMat);
        wainscotCap.position.set(0, 1.26, 0.28);
        bayGroup.add(wainscotCap);

        const midBeam = new THREE.Mesh(bayLintelGeo, wallTrimAlloyMat);
        midBeam.position.set(0, 6.52, 0.34);
        bayGroup.add(midBeam);

        // Depth Layer 2: Twin Protruding Floating Armored Bulkhead Monoliths + Bevel Trim Lips + Indirect Cove Glow
        for (const side of [-1, 1]) {
          // Heavy protruding side jamb ribs framing the bay alcove
          const jamb = new THREE.Mesh(bayJambGeo, ceilingTrussMat);
          jamb.position.set(side * 3.18, 3.85, 0.3);
          bayGroup.add(jamb);

          // Floating beveled bulkhead armor monolith standing proudly off the dark recess cavity
          const monolith = new THREE.Mesh(bayMonolithGeo, wallArmorPanelMat);
          monolith.position.set(side * 1.48, 3.35, 0.24);
          bayGroup.add(monolith);

          // Bright machined top & bottom bevel lip strips catching overhead directional highlights
          for (const ty of [1.74, 4.96]) {
            const lip = new THREE.Mesh(bayMonolithTrimGeo, wallTrimAlloyMat);
            lip.position.set(side * 1.48, ty, 0.3);
            bayGroup.add(lip);
          }

          // Subtle indirect vertical cove light strip tucked cleanly into the recessed bevel gap
          const coveV = new THREE.Mesh(bayCoveVGeo, wallCoveGlowMat);
          coveV.position.set(side * 2.84, 3.38, 0.14);
          bayGroup.add(coveV);

          // Lower 45° diagonal armored buttress knee anchoring jamb into wainscot
          const lowerBrace = new THREE.Mesh(bayDiagBraceGeo, wallTrimAlloyMat);
          lowerBrace.position.set(side * 2.68, 1.72, 0.42);
          lowerBrace.rotation.z = -side * 0.62;
          bayGroup.add(lowerBrace);

          // Upper cantilevered diagonal gusset bracket physically supporting the mezzanine catwalk
          const upperBracket = new THREE.Mesh(bayCatwalkBracketGeo, ceilingTrussMat);
          upperBracket.position.set(side * 2.45, 6.42, 0.68);
          upperBracket.rotation.x = 0.52;
          bayGroup.add(upperBracket);
        }

        // Center Armored Vertical Interlock Spine + Protruding Mechanical Control Console (with Cyan + Amber Status LEDs)
        const centerSpine = new THREE.Mesh(baySpineGeo, wallTrimAlloyMat);
        centerSpine.position.set(0, 3.35, 0.34);
        bayGroup.add(centerSpine);

        const consoleBox = new THREE.Mesh(bayConsoleBoxGeo, ceilingTrussMat);
        consoleBox.position.set(0, 3.45, 0.46);
        bayGroup.add(consoleBox);

        const consoleLed = new THREE.Mesh(bayConsoleLedGeo, wallSconceLedMat);
        consoleLed.position.set(0, 3.72, 0.63);
        bayGroup.add(consoleLed);

        const amberDot = new THREE.Mesh(bayAmberDotGeo, wallAmberLedMat);
        amberDot.position.set(0.22, 3.24, 0.63);
        bayGroup.add(amberDot);

        // Indirect horizontal cove light reveal bar beneath upper louver bank
        const coveH = new THREE.Mesh(bayCoveHGeo, wallCoveGlowMat);
        coveH.position.set(0, 5.14, 0.18);
        bayGroup.add(coveH);

        // Depth Layer 3: Real 3D Multi-Slat Angled Ventilation Louver Cassette (y = 5.72)
        const ventPlenum = new THREE.Mesh(bayVentPlenumGeo, wallRecessDarkMat);
        ventPlenum.position.set(0, 5.74, 0.16);
        bayGroup.add(ventPlenum);

        const ventCore = new THREE.Mesh(bayVentCoreGeo, wallVentCoreMat);
        ventCore.position.set(0, 5.74, 0.29);
        bayGroup.add(ventCore);

        for (let lb = 0; lb < 4; lb++) {
          const blade = new THREE.Mesh(bayVentBladeGeo, wallTrimAlloyMat);
          blade.position.set(0, 5.44 + lb * 0.2, 0.38);
          blade.rotation.x = 0.45;
          bayGroup.add(blade);
        }

        // Architectural Wall Light Sconces at wainscot top (y = 1.38) & catwalk lintel underside (y = 6.26)
        for (const sy of [1.38, 6.26]) {
          const hood = new THREE.Mesh(baySconceHoodGeo, wallTrimAlloyMat);
          hood.position.set(0, sy, 0.46);
          bayGroup.add(hood);

          const ledBar = new THREE.Mesh(baySconceLedGeo, wallSconceLedMat);
          ledBar.position.set(0, sy + (sy < 3 ? 0.1 : -0.1), 0.56);
          ledBar.rotation.x = sy < 3 ? -0.35 : 0.35;
          bayGroup.add(ledBar);
        }

        // Twin Gleaming Vertical Conduit Risers + Machined Industrial Pipe Clamp Collars
        for (const pipeSide of [-1, 1]) {
          const riser = new THREE.Mesh(bayPipeRiserGeo, wallTrimAlloyMat);
          riser.position.set(pipeSide * 3.76, LAB_HEIGHT * 0.5, 0.28);
          bayGroup.add(riser);

          for (const cy of [2.05, 4.1, 6.1, 8.6, 10.6]) {
            const clamp = new THREE.Mesh(bayPipeClampGeo, ceilingTrussMat);
            clamp.position.set(pipeSide * 3.76, cy, 0.28);
            bayGroup.add(clamp);
          }
        }

        // Machined Saddle Clamps gripping the twin horizontal utility conduit pipes (y = 1.85, 2.24)
        for (const hx of [-2.35, 0, 2.35]) {
          const hClamp = new THREE.Mesh(bayHorizClampGeo, ceilingTrussMat);
          hClamp.position.set(hx, 2.04, 0.14);
          bayGroup.add(hClamp);
        }

        // Depth Layer 4: Upper Mezzanine Observation Gallery Viewport (y = 9.25, cleanly above catwalk railings!)
        const galFrame = new THREE.Mesh(bayGalleryFrameGeo, pillarMat);
        galFrame.position.set(0, 9.25, 0.22);
        bayGroup.add(galFrame);

        const galGlass = new THREE.Mesh(bayGalleryGlassGeo, galleryGlassMat);
        galGlass.position.set(0, 9.25, 0.45);
        bayGroup.add(galGlass);

        for (const mx of [-1.65, 0, 1.65]) {
          const mullion = new THREE.Mesh(bayGalleryMullionGeo, wallTrimAlloyMat);
          mullion.position.set(mx, 9.25, 0.48);
          bayGroup.add(mullion);
        }

        const galGlow = new THREE.Mesh(bayGalleryGlowGeo, wallCoveGlowMat);
        galGlow.position.set(0, 8.6, 0.47);
        bayGroup.add(galGlow);

        // Illuminated Lab Sector Stencil Plate ("SEC-01" .. "SEC-12") mounted on upper transom lintel
        const secCanvas = document.createElement("canvas");
        secCanvas.width = 256;
        secCanvas.height = 48;
        const sCtx = secCanvas.getContext("2d");
        sCtx.fillStyle = "#0b1324";
        sCtx.fillRect(0, 0, 256, 48);
        sCtx.strokeStyle = "#38bdf8";
        sCtx.lineWidth = 3;
        sCtx.strokeRect(3, 3, 250, 42);
        sCtx.fillStyle = "#f59e0b";
        sCtx.fillRect(10, 10, 8, 28);
        sCtx.fillStyle = "#bae6fd";
        sCtx.font = "bold 20px monospace";
        sCtx.fillText(`SEC-${String(p + 1).padStart(2, "0")} // PRISM`, 28, 31);
        const secTex = new THREE.CanvasTexture(secCanvas);
        secTex.colorSpace = THREE.SRGBColorSpace;
        const secPlaque = new THREE.Mesh(
          new THREE.PlaneGeometry(1.75, 0.34),
          new THREE.MeshBasicMaterial({ map: secTex, transparent: true, opacity: 0.9 })
        );
        secPlaque.position.set(0, 6.52, 0.73);
        bayGroup.add(secPlaque);

        chamberGroup.add(bayGroup);
      }

      // Continuous 360° Upper Mezzanine Maintenance Catwalk (y = 7.02 — visible in overview AND cleanly above all wall monitors!) + Dual Handrails & 48 Stanchions
      const catwalkDeck = new THREE.Mesh(
        new THREE.RingGeometry(LAB_RADIUS - 1.9, LAB_RADIUS - 0.15, 72),
        ceilingTrussMat
      );
      catwalkDeck.rotation.x = -Math.PI / 2;
      catwalkDeck.position.y = catwalkY;
      chamberGroup.add(catwalkDeck);

      const catwalkFasciaMat = wallTrimAlloyMat.clone();
      catwalkFasciaMat.side = THREE.DoubleSide;
      const catwalkFascia = new THREE.Mesh(
        new THREE.CylinderGeometry(LAB_RADIUS - 1.88, LAB_RADIUS - 1.88, 0.36, 72, 1, true),
        catwalkFasciaMat
      );
      catwalkFascia.position.y = catwalkY - 0.14;
      chamberGroup.add(catwalkFascia);

      // Subtle glowing ice-cyan architectural accent edge running around the catwalk fascia
      const catwalkEdgeLed = new THREE.Mesh(
        new THREE.TorusGeometry(LAB_RADIUS - 1.9, 0.032, 8, 72),
        new THREE.MeshBasicMaterial({
          color: 0x38bdf8,
          transparent: true,
          opacity: 0.46,
          blending: THREE.AdditiveBlending
        })
      );
      catwalkEdgeLed.rotation.x = Math.PI / 2;
      catwalkEdgeLed.position.y = catwalkY - 0.3;
      chamberGroup.add(catwalkEdgeLed);

      // Dual Brushed-Steel Safety Handrails around 360° Mezzanine Catwalk
      for (const railY of [catwalkY + 0.42, catwalkY + 0.82]) {
        const handrail = new THREE.Mesh(
          new THREE.TorusGeometry(LAB_RADIUS - 1.84, 0.04, 8, 72),
          wallTrimAlloyMat
        );
        handrail.rotation.x = Math.PI / 2;
        handrail.position.y = railY;
        chamberGroup.add(handrail);
      }
      const stanchionGeo = new THREE.CylinderGeometry(0.034, 0.034, 0.88, 8);
      for (let st = 0; st < 48; st++) {
        const sa = (st / 48) * Math.PI * 2;
        const post = new THREE.Mesh(stanchionGeo, wallTrimAlloyMat);
        post.position.set(Math.cos(sa) * (LAB_RADIUS - 1.84), catwalkY + 0.44, Math.sin(sa) * (LAB_RADIUS - 1.84));
        chamberGroup.add(post);
      }

      // 4 Industrial Vertical Maintenance Access Ladders + Protective Safety Cage Hoops climbing cleanly from floor to Mezzanine Catwalk
      const ladderAngles = [-0.02, Math.PI - 0.02, 0.64, 2.48];
      const ladderRailGeo = new THREE.CylinderGeometry(0.032, 0.032, catwalkY + 0.85, 8);
      const ladderRungGeo = new THREE.CylinderGeometry(0.022, 0.022, 0.64, 8);
      const ladderCageHoopGeo = new THREE.TorusGeometry(0.46, 0.024, 6, 16, Math.PI * 1.15);
      for (const la of ladderAngles) {
        const lGroup = new THREE.Group();
        const lRadius = LAB_RADIUS - 1.72;
        lGroup.position.set(Math.cos(la) * lRadius, 0, Math.sin(la) * lRadius);
        lGroup.lookAt(0, 0, 0);

        for (const side of [-1, 1]) {
          const rail = new THREE.Mesh(ladderRailGeo, wallTrimAlloyMat);
          rail.position.set(side * 0.32, (catwalkY + 0.85) * 0.5, 0);
          lGroup.add(rail);
        }
        for (let r = 0; r < 18; r++) {
          const rung = new THREE.Mesh(ladderRungGeo, ceilingTrussMat);
          rung.rotation.z = Math.PI / 2;
          rung.position.set(0, 0.36 + r * 0.38, 0);
          lGroup.add(rung);
        }
        // Protective industrial safety cage hoops from y = 2.6 up to catwalk entry
        for (let ch = 0; ch < 5; ch++) {
          const hoop = new THREE.Mesh(ladderCageHoopGeo, wallTrimAlloyMat);
          hoop.rotation.x = Math.PI / 2;
          hoop.rotation.z = -Math.PI * 0.075;
          hoop.position.set(0, 2.55 + ch * 1.08, 0.2);
          lGroup.add(hoop);
        }
        chamberGroup.add(lGroup);
      }

      // Exposed 3D Horizontal Coolant/Power Conduit Pipe Bundles & Horizontal Structural Bulkhead Rib Bands
      const wallBandMat = new THREE.MeshStandardMaterial({
        color: 0x3d5478,
        roughness: 0.28,
        metalness: 0.56,
        envMapIntensity: 1.7
      });
      for (const bandY of [0.55, 3.65, catwalkY, 10.6, LAB_HEIGHT - 0.9]) {
        const band = new THREE.Mesh(
          new THREE.TorusGeometry(LAB_RADIUS - 0.42, bandY < 1 ? 0.28 : 0.18, 10, 72),
          wallBandMat
        );
        band.rotation.x = Math.PI / 2;
        band.position.y = bandY;
        chamberGroup.add(band);
      }
      for (const pipeY of [1.85, 2.24, 10.95, 11.32]) {
        const wallPipe = new THREE.Mesh(
          new THREE.TorusGeometry(LAB_RADIUS - 0.56, 0.11, 10, 72),
          wallTrimAlloyMat
        );
        wallPipe.rotation.x = Math.PI / 2;
        wallPipe.position.y = pipeY;
        chamberGroup.add(wallPipe);
      }

      // 4C. Visible Overhead White-Beam Emitter Rig (anchored cleanly into closed ceiling @ y = 13) + Gantry + 4 Animated Robotic Arms
      const emitterRigGroup = new THREE.Group();
      scene.add(emitterRigGroup);

      const rigArmorMat = new THREE.MeshStandardMaterial({
        color: 0x3b4860,
        roughness: 0.34,
        metalness: 0.72,
        envMapIntensity: 2.1
      });
      const rigDarkMat = new THREE.MeshStandardMaterial({
        color: 0x222d42,
        roughness: 0.38,
        metalness: 0.68,
        envMapIntensity: 1.7
      });
      const rigSteelMat = new THREE.MeshStandardMaterial({
        color: 0x94a3b8,
        roughness: 0.24,
        metalness: 0.85,
        envMapIntensity: 2.2
      });
      const rigLedMat = new THREE.MeshBasicMaterial({
        color: 0x38bdf8,
        transparent: true,
        opacity: 0.78,
        blending: THREE.AdditiveBlending
      });

      // Heavy overhead circular gantry ring & full-span industrial conduit bridges
      const gantryRing = new THREE.Mesh(new THREE.TorusGeometry(4.75, 0.16, 10, 56), rigDarkMat);
      gantryRing.rotation.x = Math.PI / 2;
      gantryRing.position.y = 7.0;
      emitterRigGroup.add(gantryRing);

      // Vertical suspension stanchions tying gantry ring cleanly up into the closed ceiling roof (y = 13)
      for (let s = 0; s < 4; s++) {
        const sa = (s * Math.PI) / 2 + Math.PI / 4;
        const stanchion = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.18, LAB_HEIGHT - 7.0, 12), rigDarkMat);
        stanchion.position.set(Math.cos(sa) * 4.75, 7.0 + (LAB_HEIGHT - 7.0) * 0.5, Math.sin(sa) * 4.75);
        emitterRigGroup.add(stanchion);
      }

      const gantryBridge = new THREE.Mesh(new THREE.BoxGeometry(16.0, 0.3, 0.58), rigDarkMat);
      gantryBridge.position.set(0, 7.12, -1.25);
      emitterRigGroup.add(gantryBridge);

      // Overhead industrial coolant/power pipes sweeping across upper-left and upper-right
      const pipeGeo = new THREE.CylinderGeometry(0.13, 0.13, 14.0, 12);
      const pipeLeft = new THREE.Mesh(pipeGeo, rigArmorMat);
      pipeLeft.rotation.z = Math.PI / 2;
      pipeLeft.position.set(-8.6, 7.35, -2.6);
      emitterRigGroup.add(pipeLeft);

      const pipeRight = new THREE.Mesh(pipeGeo, rigArmorMat);
      pipeRight.rotation.z = Math.PI / 2;
      pipeRight.position.set(8.6, 7.35, -2.6);
      emitterRigGroup.add(pipeRight);

      // Upper heavy central emitter column rising cleanly up to the closed ceiling @ y = LAB_HEIGHT (13)
      const upperCeilingCore = new THREE.Mesh(new THREE.CylinderGeometry(2.1, 1.55, LAB_HEIGHT - 7.5, 8), rigDarkMat);
      upperCeilingCore.position.y = 7.5 + (LAB_HEIGHT - 7.5) * 0.5;
      upperCeilingCore.rotation.y = Math.PI / 8;
      emitterRigGroup.add(upperCeilingCore);

      // Central White-Beam Emitter Platform (clearly visible at upper-center y = 5.62 to 7.45)
      const emitterMountNeck = new THREE.Mesh(new THREE.CylinderGeometry(1.42, 1.82, 1.35, 8), rigDarkMat);
      emitterMountNeck.position.y = 7.38;
      emitterMountNeck.rotation.y = Math.PI / 8;
      emitterRigGroup.add(emitterMountNeck);

      const emitterHood = new THREE.Mesh(new THREE.CylinderGeometry(1.96, 1.48, 0.66, 8), rigArmorMat);
      emitterHood.position.y = 6.46;
      emitterHood.rotation.y = Math.PI / 8;
      emitterRigGroup.add(emitterHood);

      const emitterTrimBand = new THREE.Mesh(new THREE.TorusGeometry(1.72, 0.065, 10, 8), rigSteelMat);
      emitterTrimBand.rotation.x = Math.PI / 2;
      emitterTrimBand.rotation.z = Math.PI / 8;
      emitterTrimBand.position.y = 6.48;
      emitterRigGroup.add(emitterTrimBand);

      // 4 Chamfered Armor Cheek Baffles + glowing status bars + diagonal suspension struts anchoring emitter to overhead gantry
      const baffleGeo = new THREE.BoxGeometry(0.42, 0.54, 1.12);
      const baffleLedGeo = new THREE.PlaneGeometry(0.62, 0.045);
      const strutGeo = new THREE.CylinderGeometry(0.075, 0.075, 3.2, 8);
      for (let b = 0; b < 4; b++) {
        const ba = (b * Math.PI) / 2 + Math.PI / 4;
        const baffle = new THREE.Mesh(baffleGeo, rigArmorMat);
        baffle.position.set(Math.cos(ba) * 1.52, 6.38, Math.sin(ba) * 1.52);
        baffle.rotation.y = -ba + Math.PI / 2;
        baffle.rotation.x = -0.22;
        emitterRigGroup.add(baffle);

        const strut = new THREE.Mesh(strutGeo, rigArmorMat);
        strut.position.set(Math.cos(ba) * 3.1, 6.82, Math.sin(ba) * 3.1);
        strut.rotation.z = Math.cos(ba) * 1.22;
        strut.rotation.x = -Math.sin(ba) * 1.22;
        emitterRigGroup.add(strut);
      }

      // 4 Braided Overhead Hydraulic Coolant Hoses looping gracefully from gantry ring into emitter hood + 4 gantry status strips
      for (let h = 0; h < 4; h++) {
        const ha = (h * Math.PI) / 2;
        const hoseCurve = new THREE.CatmullRomCurve3([
          new THREE.Vector3(Math.cos(ha) * 4.68, 6.96, Math.sin(ha) * 4.68),
          new THREE.Vector3(Math.cos(ha + 0.14) * 3.45, 6.18, Math.sin(ha + 0.14) * 3.45),
          new THREE.Vector3(Math.cos(ha + 0.06) * 2.25, 6.08, Math.sin(ha + 0.06) * 2.25),
          new THREE.Vector3(Math.cos(ha) * 1.66, 6.38, Math.sin(ha) * 1.66)
        ]);
        const hoseMesh = new THREE.Mesh(new THREE.TubeGeometry(hoseCurve, 20, 0.058, 8, false), rigArmorMat);
        emitterRigGroup.add(hoseMesh);

        // Glowing cyan pressure ring clamp midway along each hydraulic hose
        const midHose = hoseCurve.getPoint(0.5);
        const clampMesh = new THREE.Mesh(new THREE.SphereGeometry(0.088, 10, 10), rigSteelMat);
        clampMesh.position.copy(midHose);
        emitterRigGroup.add(clampMesh);

        // Overhead gantry curved status beacon strip & spotlight housing pod
        const podAngle = ha + Math.PI / 4;
        const pod = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.22, 0.26, 12), rigArmorMat);
        pod.position.set(Math.cos(podAngle) * 4.72, 6.78, Math.sin(podAngle) * 4.72);
        pod.lookAt(0, 2.4, 0);
        emitterRigGroup.add(pod);

        const podLens = new THREE.Mesh(new THREE.CircleGeometry(0.14, 16), rigLedMat);
        podLens.position.set(Math.cos(podAngle) * 4.62, 6.69, Math.sin(podAngle) * 4.62);
        podLens.lookAt(0, 2.4, 0);
        emitterRigGroup.add(podLens);
      }

      // Front-facing crisp cyan-white status bar along emitter hood bevel
      const frontHoodLed = new THREE.Mesh(baffleLedGeo, rigLedMat);
      frontHoodLed.position.set(0, 6.36, 1.66);
      emitterRigGroup.add(frontHoodLed);

      // Lower Optical Focusing Nozzle Shroud, Counter-Rotating Iris Rings & Glowing Emitter Aperture (y = 5.62)
      const emitterNozzleY = 5.62;
      const emitterNozzle = new THREE.Mesh(new THREE.CylinderGeometry(1.16, 0.72, 0.48, 16), rigDarkMat);
      emitterNozzle.position.y = 5.92;
      emitterRigGroup.add(emitterNozzle);

      const emitterCollarRing = new THREE.Mesh(new THREE.TorusGeometry(0.76, 0.055, 12, 32), rigSteelMat);
      emitterCollarRing.rotation.x = Math.PI / 2;
      emitterCollarRing.position.y = 5.72;
      emitterRigGroup.add(emitterCollarRing);

      // Counter-rotating notched optical iris aperture rings around the focusing nozzle
      const emitterIrisOuter = new THREE.Group();
      emitterIrisOuter.position.y = 5.78;
      const irisToothGeo = new THREE.BoxGeometry(0.14, 0.09, 0.22);
      for (let t = 0; t < 8; t++) {
        const ta = (t * Math.PI * 2) / 8;
        const tooth = new THREE.Mesh(irisToothGeo, rigSteelMat);
        tooth.position.set(Math.cos(ta) * 0.96, 0, Math.sin(ta) * 0.96);
        tooth.rotation.y = -ta + Math.PI / 2;
        emitterIrisOuter.add(tooth);
      }
      emitterRigGroup.add(emitterIrisOuter);

      const emitterIrisInner = new THREE.Group();
      emitterIrisInner.position.y = 5.66;
      const irisBladeGeo = new THREE.BoxGeometry(0.16, 0.04, 0.14);
      for (let t = 0; t < 6; t++) {
        const ta = (t * Math.PI * 2) / 6;
        const blade = new THREE.Mesh(irisBladeGeo, rigArmorMat);
        blade.position.set(Math.cos(ta) * 0.64, 0, Math.sin(ta) * 0.64);
        blade.rotation.y = -ta + 0.4;
        emitterIrisInner.add(blade);
      }
      emitterRigGroup.add(emitterIrisInner);

      const emitterRingMat = new THREE.MeshBasicMaterial({
        color: 0xe0f2fe,
        transparent: true,
        opacity: 0.85,
        blending: THREE.AdditiveBlending
      });
      const emitterRing = new THREE.Mesh(new THREE.TorusGeometry(0.56, 0.032, 10, 48), emitterRingMat);
      emitterRing.rotation.x = Math.PI / 2;
      emitterRing.position.y = emitterNozzleY + 0.03;
      emitterRigGroup.add(emitterRing);

      const emitterLensDisc = new THREE.Mesh(
        new THREE.CircleGeometry(0.48, 32),
        new THREE.MeshBasicMaterial({
          color: 0xffffff,
          transparent: true,
          opacity: 0.9,
          blending: THREE.AdditiveBlending,
          side: THREE.DoubleSide,
          depthWrite: false
        })
      );
      emitterLensDisc.rotation.x = Math.PI / 2;
      emitterLensDisc.position.y = emitterNozzleY + 0.01;
      emitterRigGroup.add(emitterLensDisc);

      // Articulated Multi-Joint Industrial Robotic Arm Builder (true nested kinematic hierarchy)
      function createArticulatedRoboticArm(cfg) {
        const armRoot = new THREE.Group();
        armRoot.position.set(cfg.pos[0], cfg.pos[1], cfg.pos[2]);
        armRoot.scale.setScalar(cfg.scale || 1.0);

        // Heavy ceiling servo mount collar + gantry clamp
        const mountBase = new THREE.Mesh(new THREE.CylinderGeometry(0.36, 0.46, 0.38, 16), rigDarkMat);
        mountBase.position.y = 0.06;
        armRoot.add(mountBase);

        const mountLed = new THREE.Mesh(new THREE.TorusGeometry(0.4, 0.02, 8, 24), rigLedMat);
        mountLed.rotation.x = Math.PI / 2;
        mountLed.position.y = -0.1;
        armRoot.add(mountLed);

        // Joint 1: Turret Yaw Pivot
        const turretYaw = new THREE.Group();
        turretYaw.position.y = -0.16;
        turretYaw.rotation.y = cfg.baseYaw;
        armRoot.add(turretYaw);

        const turretBody = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.28, 0.28, 14), rigArmorMat);
        turretBody.position.y = -0.12;
        turretYaw.add(turretBody);

        // Yoke shoulder cheeks
        const cheekGeo = new THREE.BoxGeometry(0.1, 0.36, 0.36);
        const cheekL = new THREE.Mesh(cheekGeo, rigArmorMat);
        cheekL.position.set(-0.22, -0.34, 0);
        const cheekR = new THREE.Mesh(cheekGeo, rigArmorMat);
        cheekR.position.set(0.22, -0.34, 0);
        turretYaw.add(cheekL, cheekR);

        // Joint 2: Shoulder Pitch Pivot
        const shoulderPitch = new THREE.Group();
        shoulderPitch.position.set(0, -0.44, 0);
        turretYaw.add(shoulderPitch);

        const shoulderAxle = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.16, 0.56, 16), rigSteelMat);
        shoulderAxle.rotation.z = Math.PI / 2;
        shoulderPitch.add(shoulderAxle);

        // Upper Arm Boom (extends from 0 down to -upperLen along local -Y)
        const upperLen = 1.38;
        const upperBeamL = new THREE.Mesh(new THREE.BoxGeometry(0.11, upperLen, 0.24), rigArmorMat);
        upperBeamL.position.set(-0.12, -upperLen * 0.5, 0);
        const upperBeamR = new THREE.Mesh(new THREE.BoxGeometry(0.11, upperLen, 0.24), rigArmorMat);
        upperBeamR.position.set(0.12, -upperLen * 0.5, 0);
        shoulderPitch.add(upperBeamL, upperBeamR);

        // Hydraulic cylinder & gleaming chrome piston rod along upper arm back
        const hydroTube = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, upperLen * 0.56, 10), rigDarkMat);
        hydroTube.position.set(0, -upperLen * 0.28, -0.18);
        const hydroRod = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.032, upperLen * 0.72, 10), rigSteelMat);
        hydroRod.position.set(0, -upperLen * 0.54, -0.18);
        shoulderPitch.add(hydroTube, hydroRod);

        // Joint 3: Elbow Pitch Pivot
        const elbowPitch = new THREE.Group();
        elbowPitch.position.set(0, -upperLen, 0);
        shoulderPitch.add(elbowPitch);

        const elbowDrum = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.18, 0.44, 16), rigSteelMat);
        elbowDrum.rotation.z = Math.PI / 2;
        elbowPitch.add(elbowDrum);

        const elbowLedL = new THREE.Mesh(new THREE.TorusGeometry(0.15, 0.016, 8, 20), rigLedMat);
        elbowLedL.rotation.y = Math.PI / 2;
        elbowLedL.position.x = -0.225;
        const elbowLedR = new THREE.Mesh(new THREE.TorusGeometry(0.15, 0.016, 8, 20), rigLedMat);
        elbowLedR.rotation.y = Math.PI / 2;
        elbowLedR.position.x = 0.225;
        elbowPitch.add(elbowLedL, elbowLedR);

        // Forearm Boom (tapered precision actuator from 0 down to -foreLen)
        const foreLen = 1.12;
        const forearmBody = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.09, foreLen, 10), rigArmorMat);
        forearmBody.position.y = -foreLen * 0.5;
        elbowPitch.add(forearmBody);

        const forearmPiston = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.028, foreLen * 0.78, 8), rigSteelMat);
        forearmPiston.position.set(0, -foreLen * 0.44, 0.13);
        elbowPitch.add(forearmPiston);

        // Joint 4: Wrist Roll + Articulated 3-Finger Mechanical Calibration Claw
        const wristRoll = new THREE.Group();
        wristRoll.position.set(0, -foreLen, 0);
        elbowPitch.add(wristRoll);

        const wristHousing = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.15, 0.22, 12), rigDarkMat);
        wristHousing.position.y = -0.08;
        wristRoll.add(wristHousing);

        // Glowing optical calibration emitter lens in center of gripper palm
        const sensorMat = new THREE.MeshBasicMaterial({
          color: cfg.sensorColor || 0x38bdf8,
          transparent: true,
          opacity: 0.9,
          blending: THREE.AdditiveBlending
        });
        const sensorEye = new THREE.Mesh(new THREE.SphereGeometry(0.055, 10, 10), sensorMat);
        sensorEye.position.y = -0.21;
        wristRoll.add(sensorEye);

        // 3 Articulated Mechanical Claw Fingers
        const jawPivots = [];
        const fingerSeg1Geo = new THREE.BoxGeometry(0.045, 0.24, 0.055);
        const fingerSeg2Geo = new THREE.BoxGeometry(0.036, 0.22, 0.045);
        for (let f = 0; f < 3; f++) {
          const fa = (f * Math.PI * 2) / 3;
          const fingerHolder = new THREE.Group();
          fingerHolder.rotation.y = fa;
          fingerHolder.position.set(Math.sin(fa) * 0.11, -0.18, Math.cos(fa) * 0.11);

          const jawPivot = new THREE.Group();
          const seg1 = new THREE.Mesh(fingerSeg1Geo, rigSteelMat);
          seg1.position.set(0, -0.11, 0.04);
          seg1.rotation.x = -0.35;
          jawPivot.add(seg1);

          const seg2 = new THREE.Mesh(fingerSeg2Geo, rigArmorMat);
          seg2.position.set(0, -0.29, 0.055);
          seg2.rotation.x = 0.42;
          jawPivot.add(seg2);

          fingerHolder.add(jawPivot);
          wristRoll.add(fingerHolder);
          jawPivots.push(jawPivot);
        }

        emitterRigGroup.add(armRoot);
        return {
          cfg,
          turretYaw,
          shoulderPitch,
          elbowPitch,
          wristRoll,
          jawPivots,
          sensorMat
        };
      }

      // Mount 4 articulated ceiling robotic arms flanking the white-beam emitter (framed cleanly between the twin wall displays)
      const roboticArms = [
        createArticulatedRoboticArm({
          pos: [-2.85, 6.9, -0.35],
          scale: 1.05,
          baseYaw: 1.38,
          baseShoulder: 0.44,
          baseElbow: -0.96,
          speed: 0.72,
          phase: 0.0,
          sensorColor: 0x38bdf8
        }),
        createArticulatedRoboticArm({
          pos: [-1.55, 6.95, -1.75],
          scale: 0.88,
          baseYaw: 0.75,
          baseShoulder: 0.5,
          baseElbow: -1.04,
          speed: 0.64,
          phase: 1.8,
          sensorColor: 0x818cf8
        }),
        createArticulatedRoboticArm({
          pos: [2.45, 6.9, -0.75],
          scale: 1.02,
          baseYaw: -1.22,
          baseShoulder: 0.46,
          baseElbow: -0.98,
          speed: 0.68,
          phase: 3.1,
          sensorColor: 0x38bdf8
        }),
        createArticulatedRoboticArm({
          pos: [3.45, 6.95, -1.95],
          scale: 0.86,
          baseYaw: -1.02,
          baseShoulder: 0.36,
          baseElbow: -0.82,
          speed: 0.58,
          phase: 4.5,
          sensorColor: 0x22d3ee
        })
      ];

      // 4D. 360° Modular Wall Props: 6 Glowing Cyan (#06b6d4) Containment Tubes & 14 Perimeter Server Racks
      const coolantTubeCores = [];
      const coolantAngles = [-1.85, -1.29, -2.92, -0.22, 0.96, 2.18]; // 2 framing rear center + 4 wrapping 360° chamber corners
      const glassShellMat = new THREE.MeshPhysicalMaterial({
        color: 0x67e8f9,
        transparent: true,
        opacity: 0.28,
        roughness: 0.08,
        metalness: 0.1,
        clearcoat: 1.0,
        depthWrite: false
      });

      for (const cAngle of coolantAngles) {
        const cRadius = LAB_RADIUS - 2.6;
        const cGroup = new THREE.Group();
        cGroup.position.set(Math.cos(cAngle) * cRadius, 0, Math.sin(cAngle) * cRadius);

        // Industrial base + upper collar + feed pipe rising cleanly all the way into ceiling (LAB_HEIGHT = 13)
        const basePed = new THREE.Mesh(new THREE.CylinderGeometry(0.68, 0.82, 1.5, 16), rigArmorMat);
        basePed.position.y = 0.75;
        cGroup.add(basePed);

        const capBottom = new THREE.Mesh(new THREE.CylinderGeometry(0.6, 0.66, 0.28, 16), rigSteelMat);
        capBottom.position.y = 1.62;
        cGroup.add(capBottom);

        // Cylindrical volumetric Fresnel Cyan (#06b6d4) plasma column inside translucent glass tube
        const coreMat = new THREE.ShaderMaterial({
          transparent: true,
          depthWrite: false,
          blending: THREE.AdditiveBlending,
          uniforms: {
            uTime: { value: 0 },
            uBoost: { value: 0.88 }
          },
          vertexShader: `
            varying vec3 vNormalView;
            varying vec3 vViewDir;
            varying vec2 vUv;
            void main() {
              vUv = uv;
              vec4 mv = modelViewMatrix * vec4(position, 1.0);
              vNormalView = normalize(normalMatrix * normal);
              vViewDir = normalize(-mv.xyz);
              gl_Position = projectionMatrix * mv;
            }
          `,
          fragmentShader: `
            varying vec3 vNormalView;
            varying vec3 vViewDir;
            varying vec2 vUv;
            uniform float uTime;
            uniform float uBoost;
            void main() {
              float ndotv = clamp(abs(dot(normalize(vNormalView), normalize(vViewDir))), 0.0, 1.0);
              float coreFocus = pow(ndotv, 1.55);
              float bubbles = 0.86 + 0.14 * sin(vUv.y * 28.0 - uTime * 2.8);
              float endFade = smoothstep(0.0, 0.1, vUv.y) * smoothstep(1.0, 0.9, vUv.y);
              vec3 deepCyan = vec3(0.024, 0.714, 0.831); // #06b6d4
              vec3 brightCore = vec3(0.68, 0.96, 1.0);
              vec3 col = mix(deepCyan, brightCore, pow(ndotv, 2.1));
              float alpha = (0.2 + 0.75 * coreFocus) * bubbles * endFade * uBoost;
              gl_FragColor = vec4(col * alpha, clamp(alpha, 0.0, 0.95));
            }
          `
        });
        const coreCyl = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 0.4, 4.1, 24), coreMat);
        coreCyl.position.y = 3.8;
        cGroup.add(coreCyl);
        coolantTubeCores.push(coreMat);

        const glassCyl = new THREE.Mesh(new THREE.CylinderGeometry(0.52, 0.52, 4.2, 24), glassShellMat);
        glassCyl.position.y = 3.8;
        cGroup.add(glassCyl);

        for (const ringY of [2.6, 3.8, 5.0]) {
          const hoop = new THREE.Mesh(new THREE.TorusGeometry(0.55, 0.038, 8, 24), rigArmorMat);
          hoop.rotation.x = Math.PI / 2;
          hoop.position.y = ringY;
          cGroup.add(hoop);
        }

        const capTop = new THREE.Mesh(new THREE.CylinderGeometry(0.66, 0.6, 0.4, 16), rigSteelMat);
        capTop.position.y = 6.05;
        cGroup.add(capTop);

        const pipeLen = LAB_HEIGHT - 6.2;
        const upperPipe = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.3, pipeLen, 12), rigArmorMat);
        upperPipe.position.y = 6.2 + pipeLen * 0.5;
        cGroup.add(upperPipe);

        chamberGroup.add(cGroup);
      }

      // Procedural Optical Compute Server Rack Cabinets ringing the enclosed 360° perimeter between pillars
      function createServerRackTexture() {
        const c = document.createElement("canvas");
        c.width = 256;
        c.height = 512;
        const ctx = c.getContext("2d");

        ctx.fillStyle = "#0e1525";
        ctx.fillRect(0, 0, 256, 512);
        ctx.strokeStyle = "#2b3b55";
        ctx.lineWidth = 4;
        ctx.strokeRect(4, 4, 248, 504);

        const ledColors = ["#38bdf8", "#10b981", "#f59e0b", "#60a5fa"];
        for (let row = 0; row < 18; row++) {
          const y = 18 + row * 26;
          ctx.fillStyle = "#162033";
          ctx.fillRect(14, y, 228, 18);
          ctx.fillStyle = "#26354d";
          for (let v = 0; v < 12; v++) {
            ctx.fillRect(22 + v * 12, y + 4, 7, 10);
          }
          for (let d = 0; d < 3; d++) {
            if ((row * 3 + d) % 4 !== 0) {
              ctx.fillStyle = ledColors[(row + d) % ledColors.length];
              ctx.globalAlpha = 0.85;
              ctx.fillRect(184 + d * 16, y + 6, 8, 5);
              ctx.globalAlpha = 1;
            }
          }
        }
        const tex = new THREE.CanvasTexture(c);
        tex.colorSpace = THREE.SRGBColorSpace;
        return tex;
      }

      const serverRackTex = createServerRackTexture();
      const serverFaceMat = new THREE.MeshBasicMaterial({ map: serverRackTex, color: 0xb8cce4 });
      const serverChassisMat = new THREE.MeshStandardMaterial({
        color: 0x162033,
        roughness: 0.4,
        metalness: 0.76,
        envMapIntensity: 1.2
      });
      // Distribute server rack pairs around all 360° bays between pillars
      const serverAngles = [
        -2.01, -1.94, -1.2, -1.13,
        -2.68, -2.6, -0.54, -0.46,
        0.24, 0.32, 1.38, 1.76, 2.74, 2.82
      ];
      for (const sAngle of serverAngles) {
        const sRadius = LAB_RADIUS - 1.95;
        const rack = new THREE.Mesh(new THREE.BoxGeometry(1.5, 5.2, 1.05), [
          serverChassisMat,
          serverChassisMat,
          serverChassisMat,
          serverChassisMat,
          serverFaceMat,
          serverChassisMat
        ]);
        rack.position.set(Math.cos(sAngle) * sRadius, 2.6, Math.sin(sAngle) * sRadius);
        rack.lookAt(0, 2.6, 0);
        chamberGroup.add(rack);
      }

      // Helper: Large "SPECTRA QA - ORCHESTRATION" Panoramic Wall Monitors (Left & Right walls, matching reference image!)
      function createWallMonitorTexture(variant) {
        const c = document.createElement("canvas");
        c.width = 768;
        c.height = 384;
        const ctx = c.getContext("2d");

        const isLightGlass = variant === 1;
        // Left monitor: dark navy telemetry; Right monitor: bright cool frosted slate-blue dashboard
        ctx.fillStyle = isLightGlass ? "rgba(38, 56, 82, 0.9)" : "rgba(10, 18, 36, 0.92)";
        ctx.fillRect(0, 0, 768, 384);

        // Subtle HUD grid lines
        ctx.strokeStyle = isLightGlass ? "rgba(186, 230, 253, 0.08)" : "rgba(56, 189, 248, 0.07)";
        ctx.lineWidth = 1;
        for (let gx = 0; gx < 768; gx += 32) {
          ctx.beginPath();
          ctx.moveTo(gx, 0);
          ctx.lineTo(gx, 384);
          ctx.stroke();
        }
        for (let gy = 0; gy < 384; gy += 32) {
          ctx.beginPath();
          ctx.moveTo(0, gy);
          ctx.lineTo(768, gy);
          ctx.stroke();
        }

        // Crisp outer monitor frame
        ctx.strokeStyle = isLightGlass ? "#7dd3fc" : "#38bdf8";
        ctx.globalAlpha = 0.62;
        ctx.lineWidth = 3;
        ctx.strokeRect(10, 10, 748, 364);
        ctx.globalAlpha = 1;

        // Prominent Header Banner: "SPECTRA QA - ORCHESTRATION"
        ctx.fillStyle = isLightGlass ? "rgba(56, 189, 248, 0.22)" : "rgba(37, 99, 235, 0.26)";
        ctx.fillRect(16, 16, 736, 48);
        ctx.fillStyle = isLightGlass ? "#e0f2fe" : "#dbeafe";
        ctx.font = "bold 25px Outfit, sans-serif";
        ctx.textAlign = "center";
        ctx.fillText("SPECTRA QA - ORCHESTRATION", 384, 49);
        ctx.textAlign = "left";

        if (variant === 0) {
          // Left Wall Display: sidebar telemetry list + gridded signal graph + bar meters
          ctx.fillStyle = "rgba(15, 23, 42, 0.7)";
          ctx.fillRect(24, 78, 162, 280);
          ctx.fillRect(202, 78, 344, 178);
          ctx.fillRect(202, 268, 344, 90);
          ctx.fillRect(562, 78, 182, 134);
          ctx.fillRect(562, 224, 182, 134);

          // Left metric rows
          ctx.fillStyle = "#93c5fd";
          ctx.font = "600 13px monospace";
          const labels = ["PRISM LOCK", "SPECTRUM 8CH", "MCP GATE", "OPTICAL SYNC", "QA PIPELINE", "DRIFT 0.002"];
          labels.forEach((lbl, idx) => {
            ctx.fillText(lbl, 36, 106 + idx * 42);
            ctx.fillStyle = idx % 2 === 0 ? "#38bdf8" : "#818cf8";
            ctx.fillRect(36, 114 + idx * 42, 74 + ((idx * 29) % 60), 6);
            ctx.fillStyle = "#93c5fd";
          });

          // Center gridded waveform
          ctx.strokeStyle = "#38bdf8";
          ctx.lineWidth = 2.5;
          ctx.beginPath();
          for (let x = 216; x <= 532; x += 10) {
            const y = 168 + Math.sin(x * 0.045) * 42 + Math.cos(x * 0.11) * 16;
            if (x === 216) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
          }
          ctx.stroke();

          ctx.strokeStyle = "#a78bfa";
          ctx.lineWidth = 2;
          ctx.beginPath();
          for (let x = 216; x <= 532; x += 10) {
            const y = 186 + Math.cos(x * 0.035) * 28;
            if (x === 216) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
          }
          ctx.stroke();

          // Right side horizontal throughput bars & lower spectrum histogram
          for (let r = 0; r < 5; r++) {
            ctx.fillStyle = r % 2 === 0 ? "#38bdf8" : "#60a5fa";
            ctx.fillRect(578, 94 + r * 22, 86 + ((r * 31) % 66), 11);
          }
          for (let b = 0; b < 11; b++) {
            const bh = 22 + ((b * 27) % 86);
            ctx.fillStyle = b % 3 === 0 ? "#818cf8" : "#38bdf8";
            ctx.fillRect(576 + b * 14, 344 - bh, 9, bh);
          }
        } else {
          // Right Wall Display: cool silver-cyan translucent dashboard with sliders, dials & 94% circular gauge
          ctx.fillStyle = "rgba(15, 23, 42, 0.42)";
          ctx.fillRect(24, 78, 224, 280);
          ctx.fillRect(264, 78, 260, 280);
          ctx.fillRect(540, 78, 204, 134);
          ctx.fillRect(540, 224, 204, 134);

          // Left horizontal progress bars + 4 mini circular dial rings
          for (let r = 0; r < 5; r++) {
            ctx.fillStyle = "rgba(186, 230, 253, 0.25)";
            ctx.fillRect(40, 102 + r * 28, 192, 10);
            ctx.fillStyle = "#7dd3fc";
            ctx.fillRect(40, 102 + r * 28, 92 + ((r * 37) % 90), 10);
          }
          for (let d = 0; d < 4; d++) {
            ctx.strokeStyle = "#bae6fd";
            ctx.lineWidth = 3;
            ctx.beginPath();
            ctx.arc(62 + d * 48, 294, 16, 0, Math.PI * (1.2 + d * 0.2));
            ctx.stroke();
          }

          // Middle wave matrix + telemetry grid
          ctx.strokeStyle = "#e0f2fe";
          ctx.lineWidth = 2;
          ctx.beginPath();
          for (let x = 280; x <= 508; x += 8) {
            const y = 162 + Math.sin(x * 0.05) * 32 + Math.cos(x * 0.12) * 14;
            if (x === 280) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
          }
          ctx.stroke();

          ctx.fillStyle = "rgba(224, 242, 254, 0.72)";
          ctx.font = "600 13px monospace";
          const rows = ["CORE IOR   : 2.30", "DISPERSION : 0.45", "AGENTS     : 08/08", "LASER FLUX : 99.8%"];
          rows.forEach((line, idx) => ctx.fillText(line, 284, 236 + idx * 28));

          // Bottom-right circular 94% KPI donut gauge
          ctx.strokeStyle = "rgba(186, 230, 253, 0.25)";
          ctx.lineWidth = 8;
          ctx.beginPath();
          ctx.arc(642, 292, 44, 0, Math.PI * 2);
          ctx.stroke();

          ctx.strokeStyle = "#38bdf8";
          ctx.lineWidth = 8;
          ctx.beginPath();
          ctx.arc(642, 292, 44, -Math.PI / 2, Math.PI * 1.38);
          ctx.stroke();

          ctx.fillStyle = "#f0f9ff";
          ctx.font = "bold 22px Outfit, sans-serif";
          ctx.textAlign = "center";
          ctx.fillText("94%", 642, 300);
          ctx.textAlign = "left";
        }

        const tex = new THREE.CanvasTexture(c);
        tex.colorSpace = THREE.SRGBColorSpace;
        return tex;
      }

      // Mount 3 Large "SPECTRA QA - ORCHESTRATION" Wall Monitors cleanly framed below the mezzanine catwalk and clear of foreground gantry & pillars
      const wallMonitorConfigs = [
        { angle: -2.32, variant: 0, width: 7.2, height: 3.45, y: 4.26, tint: 0xa8cef0, opacity: 0.9 },
        { angle: -0.82, variant: 1, width: 7.2, height: 3.45, y: 4.26, tint: 0xbcd6ec, opacity: 0.86 },
        { angle: Math.PI / 2, variant: 0, width: 8.0, height: 3.55, y: 4.35, tint: 0xa4c8eb, opacity: 0.88 }
      ];
      const wallMonitorFrameMat = new THREE.MeshStandardMaterial({
        color: 0x1a263b,
        roughness: 0.32,
        metalness: 0.78,
        envMapIntensity: 1.5
      });
      const monitorArmGeo = new THREE.BoxGeometry(0.32, 0.32, 2.35);

      for (const mc of wallMonitorConfigs) {
        const mRadius = LAB_RADIUS - 2.75;
        const mGroup = new THREE.Group();
        mGroup.position.set(Math.cos(mc.angle) * mRadius, mc.y, Math.sin(mc.angle) * mRadius);
        mGroup.lookAt(0, mc.y, 0);

        const mTex = createWallMonitorTexture(mc.variant);
        const mScreen = new THREE.Mesh(
          new THREE.PlaneGeometry(mc.width, mc.height),
          new THREE.MeshBasicMaterial({
            map: mTex,
            color: mc.tint,
            transparent: true,
            opacity: mc.opacity,
            side: THREE.FrontSide,
            depthWrite: false
          })
        );
        mGroup.add(mScreen);

        const mFrame = new THREE.Mesh(new THREE.BoxGeometry(mc.width + 0.36, mc.height + 0.34, 0.2), wallMonitorFrameMat);
        mFrame.position.z = -0.12;
        mGroup.add(mFrame);

        // Brushed-alloy lower chin accent bar + flanking glowing cyan side bezel strips + 4 rear wall-mount cantilever struts
        const mChin = new THREE.Mesh(new THREE.BoxGeometry(mc.width + 0.44, 0.14, 0.28), wallTrimAlloyMat);
        mChin.position.set(0, -(mc.height * 0.5 + 0.22), -0.06);
        mGroup.add(mChin);

        for (const side of [-1, 1]) {
          const sideLed = new THREE.Mesh(new THREE.PlaneGeometry(0.06, mc.height * 0.88), wallSconceLedMat);
          sideLed.position.set(side * (mc.width * 0.5 + 0.21), 0, 0.01);
          mGroup.add(sideLed);
        }

        for (const sx of [-mc.width * 0.32, mc.width * 0.32]) {
          for (const sy of [-mc.height * 0.26, mc.height * 0.26]) {
            const strut = new THREE.Mesh(monitorArmGeo, ceilingTrussMat);
            strut.position.set(sx, sy, -1.3);
            mGroup.add(strut);
          }
        }

        chamberGroup.add(mGroup);
      }

      // 4 Floor-Mounted Articulated Perimeter Diagnostic Scanner Droids (echoing far-left/right robotic units in reference image!)
      const perimeterDroids = [];
      const droidAngles = [-2.54, -0.6, 0.55, 2.59];
      const droidBaseGeo = new THREE.CylinderGeometry(0.42, 0.58, 0.36, 8);
      const droidColGeo = new THREE.CylinderGeometry(0.18, 0.26, 1.35, 10);
      const droidHeadGeo = new THREE.BoxGeometry(0.46, 0.34, 0.52);
      const droidArmGeo = new THREE.BoxGeometry(0.09, 0.55, 0.11);
      for (let di = 0; di < droidAngles.length; di++) {
        const da = droidAngles[di];
        const dRadius = 16.5;
        const dGroup = new THREE.Group();
        dGroup.position.set(Math.cos(da) * dRadius, 0, Math.sin(da) * dRadius);
        dGroup.lookAt(0, 0, 0);

        const dBase = new THREE.Mesh(droidBaseGeo, rigDarkMat);
        dBase.position.y = 0.18;
        dGroup.add(dBase);

        const dRing = new THREE.Mesh(new THREE.TorusGeometry(0.56, 0.022, 8, 24), wallCoveGlowMat);
        dRing.rotation.x = Math.PI / 2;
        dRing.position.y = 0.04;
        dGroup.add(dRing);

        const dCol = new THREE.Mesh(droidColGeo, rigArmorMat);
        dCol.position.y = 1.02;
        dGroup.add(dCol);

        const headPivot = new THREE.Group();
        headPivot.position.set(0, 1.82, 0);
        const headBody = new THREE.Mesh(droidHeadGeo, rigDarkMat);
        headPivot.add(headBody);

        const headCrest = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.08, 0.44), wallTrimAlloyMat);
        headCrest.position.y = 0.2;
        headPivot.add(headCrest);

        const eyeMat = new THREE.MeshBasicMaterial({
          color: 0x38bdf8,
          transparent: true,
          opacity: 0.9,
          blending: THREE.AdditiveBlending
        });
        const eyeLens = new THREE.Mesh(new THREE.CircleGeometry(0.11, 16), eyeMat);
        eyeLens.position.set(0, 0.02, 0.27);
        headPivot.add(eyeLens);

        const amberStatus = new THREE.Mesh(new THREE.PlaneGeometry(0.08, 0.04), wallAmberLedMat);
        amberStatus.position.set(0.14, -0.09, 0.27);
        headPivot.add(amberStatus);

        // Twin mini diagnostic probe arms flanking chassis
        for (const side of [-1, 1]) {
          const probe = new THREE.Mesh(droidArmGeo, wallTrimAlloyMat);
          probe.position.set(side * 0.32, -0.28, 0.08);
          probe.rotation.x = -0.35;
          headPivot.add(probe);
        }

        dGroup.add(headPivot);
        chamberGroup.add(dGroup);
        perimeterDroids.push({ headPivot, eyeMat, phase: di * 1.6 });
      }

      // 5. Upgraded Multi-Tier Central Pedestal (#111827 Machined Metal) + 3-Layer Crystal + Volumetric Laser
      const pedestalGroup = new THREE.Group();
      scene.add(pedestalGroup);

      const metalDarkMat = new THREE.MeshStandardMaterial({
        color: 0x111827,
        roughness: 0.25,
        metalness: 0.85,
        envMapIntensity: 1.55
      });
      const metalTrimMat = new THREE.MeshStandardMaterial({
        color: 0x1e293b,
        roughness: 0.22,
        metalness: 0.88,
        envMapIntensity: 1.65
      });

      // Tier 1: Wide industrial foundation plate + beveled metallic torus collar
      const tier1 = new THREE.Mesh(new THREE.CylinderGeometry(2.26, 2.52, 0.2, 48), metalDarkMat);
      tier1.position.y = 0.1;
      pedestalGroup.add(tier1);

      const tier1Collar = new THREE.Mesh(new THREE.TorusGeometry(2.34, 0.055, 12, 64), metalTrimMat);
      tier1Collar.rotation.x = Math.PI / 2;
      tier1Collar.position.y = 0.2;
      pedestalGroup.add(tier1Collar);

      // Tier 2: Stepped precision turbine ring housing
      const tier2 = new THREE.Mesh(new THREE.CylinderGeometry(1.66, 1.98, 0.3, 48), metalDarkMat);
      tier2.position.y = 0.35;
      pedestalGroup.add(tier2);

      const tier2Bevel = new THREE.Mesh(new THREE.TorusGeometry(1.82, 0.048, 12, 64), metalTrimMat);
      tier2Bevel.rotation.x = Math.PI / 2;
      tier2Bevel.position.y = 0.48;
      pedestalGroup.add(tier2Bevel);

      // Tier 3: Upper projector core pedestal + machined emitter crown
      const tier3 = new THREE.Mesh(new THREE.CylinderGeometry(1.12, 1.42, 0.32, 48), metalDarkMat);
      tier3.position.y = 0.66;
      pedestalGroup.add(tier3);

      const tier3Crown = new THREE.Mesh(new THREE.TorusGeometry(1.14, 0.06, 14, 64), metalTrimMat);
      tier3Crown.rotation.x = Math.PI / 2;
      tier3Crown.position.y = 0.82;
      pedestalGroup.add(tier3Crown);

      // 8 Sculpted Armored Radial Turbine Buttress Jaws + Cooling Vent Slots + Machined Cable-Exit Port Manifolds
      const ribCount = Math.max(6, (agents || []).length);
      const ribGeo = new THREE.BoxGeometry(0.24, 0.58, 0.96);
      const ribCapGeo = new THREE.BoxGeometry(0.28, 0.09, 0.78);
      const ribVentLedGeo = new THREE.PlaneGeometry(0.14, 0.24);
      const portManifoldGeo = new THREE.BoxGeometry(0.36, 0.2, 0.42);
      const portSocketGeo = new THREE.CylinderGeometry(0.065, 0.075, 0.14, 10);
      const pedVentLedMat = new THREE.MeshBasicMaterial({
        color: 0x38bdf8,
        transparent: true,
        opacity: 0.68,
        blending: THREE.AdditiveBlending,
        depthWrite: false
      });

      for (let r = 0; r < ribCount; r++) {
        // Primary radial buttresses seated squarely between station conduits
        const ra = (r * Math.PI * 2) / ribCount;
        const ribWrap = new THREE.Group();
        ribWrap.position.set(Math.cos(ra) * 1.66, 0.44, Math.sin(ra) * 1.66);
        ribWrap.rotation.y = -ra + Math.PI / 2;

        const rib = new THREE.Mesh(ribGeo, metalTrimMat);
        rib.rotation.x = 0.34;
        ribWrap.add(rib);

        const ribCap = new THREE.Mesh(ribCapGeo, wallTrimAlloyMat);
        ribCap.position.set(0, 0.24, 0.08);
        ribCap.rotation.x = 0.34;
        ribWrap.add(ribCap);

        const ribLed = new THREE.Mesh(ribVentLedGeo, pedVentLedMat);
        ribLed.position.set(0, 0.02, 0.48);
        ribLed.rotation.x = 0.34;
        ribWrap.add(ribLed);

        pedestalGroup.add(ribWrap);

        // Machined Cable-Exit Port Manifold aligned straight toward each station's floor conduit bundle
        const pa = ((r + 0.5) * Math.PI * 2) / ribCount;
        const portWrap = new THREE.Group();
        portWrap.position.set(Math.cos(pa) * 2.34, 0.11, Math.sin(pa) * 2.34);
        portWrap.rotation.y = -pa + Math.PI / 2;

        const manifold = new THREE.Mesh(portManifoldGeo, metalTrimMat);
        portWrap.add(manifold);

        const manifoldLip = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.04, 0.44), wallTrimAlloyMat);
        manifoldLip.position.y = 0.11;
        portWrap.add(manifoldLip);

        for (const sx of [-0.1, 0, 0.1]) {
          const sock = new THREE.Mesh(portSocketGeo, wallTrimAlloyMat);
          sock.rotation.x = Math.PI / 2;
          sock.position.set(sx, -0.02, 0.22);
          portWrap.add(sock);
        }

        pedestalGroup.add(portWrap);
      }

      // Rotating 16-Fin Inner Optical Reactor Turbine Ring around top crown (animated slowly beneath floating crystal)
      const pedTurbineRing = new THREE.Group();
      pedTurbineRing.position.y = 0.835;
      const turbineFinGeo = new THREE.BoxGeometry(0.055, 0.075, 0.24);
      for (let tf = 0; tf < 16; tf++) {
        const ta = (tf * Math.PI * 2) / 16;
        const fin = new THREE.Mesh(turbineFinGeo, wallTrimAlloyMat);
        fin.position.set(Math.cos(ta) * 1.18, 0, Math.sin(ta) * 1.18);
        fin.rotation.y = -ta + Math.PI / 2 + 0.32;
        pedTurbineRing.add(fin);
      }
      pedestalGroup.add(pedTurbineRing);

      // Glowing energy conduit rings embedded between tiers
      const pedRing1Mat = new THREE.MeshBasicMaterial({
        color: 0x38bdf8,
        transparent: true,
        opacity: 0.62,
        blending: THREE.AdditiveBlending
      });
      const pedRing1 = new THREE.Mesh(new THREE.TorusGeometry(2.04, 0.024, 12, 64), pedRing1Mat);
      pedRing1.rotation.x = Math.PI / 2;
      pedRing1.position.y = 0.23;
      pedestalGroup.add(pedRing1);

      const pedRingMid = new THREE.Mesh(new THREE.TorusGeometry(1.52, 0.018, 10, 64), pedRing1Mat);
      pedRingMid.rotation.x = Math.PI / 2;
      pedRingMid.position.y = 0.52;
      pedestalGroup.add(pedRingMid);

      const pedRing2Mat = new THREE.MeshBasicMaterial({
        color: 0xbae6fd,
        transparent: true,
        opacity: 0.72,
        blending: THREE.AdditiveBlending
      });
      const pedRing2 = new THREE.Mesh(new THREE.TorusGeometry(1.02, 0.024, 12, 64), pedRing2Mat);
      pedRing2.rotation.x = Math.PI / 2;
      pedRing2.position.y = 0.845;
      pedestalGroup.add(pedRing2);

      // Soft radial flare / glow texture helper (tight hot center + smooth exponential halo to prevent over-bloom washout)
      function createRadialFlareTexture(withCrossGlint = false) {
        const size = 256;
        const c = document.createElement("canvas");
        c.width = size;
        c.height = size;
        const ctx = c.getContext("2d");
        const half = size / 2;

        const grad = ctx.createRadialGradient(half, half, 0, half, half, half);
        grad.addColorStop(0.0, "rgba(255, 255, 255, 1.0)");
        grad.addColorStop(0.09, "rgba(224, 242, 254, 0.85)");
        grad.addColorStop(0.24, "rgba(125, 211, 252, 0.28)");
        grad.addColorStop(0.54, "rgba(99, 102, 241, 0.06)");
        grad.addColorStop(1.0, "rgba(0, 0, 0, 0.0)");
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, size, size);

        if (withCrossGlint) {
          // Fine razor-sharp anamorphic laser impact glint
          ctx.save();
          ctx.translate(half, half);
          const hGrad = ctx.createLinearGradient(-half, 0, half, 0);
          hGrad.addColorStop(0, "rgba(186, 230, 253, 0)");
          hGrad.addColorStop(0.38, "rgba(186, 230, 253, 0.35)");
          hGrad.addColorStop(0.5, "rgba(255, 255, 255, 0.9)");
          hGrad.addColorStop(0.62, "rgba(186, 230, 253, 0.35)");
          hGrad.addColorStop(1, "rgba(186, 230, 253, 0)");
          ctx.fillStyle = hGrad;
          ctx.fillRect(-half, -2.5, size, 5);

          const vGrad = ctx.createLinearGradient(0, -half * 0.55, 0, half * 0.55);
          vGrad.addColorStop(0, "rgba(224, 242, 254, 0)");
          vGrad.addColorStop(0.5, "rgba(255, 255, 255, 0.65)");
          vGrad.addColorStop(1, "rgba(224, 242, 254, 0)");
          ctx.fillStyle = vGrad;
          ctx.fillRect(-2, -half * 0.55, 4, size * 0.55);
          ctx.restore();
        }

        const tex = new THREE.CanvasTexture(c);
        tex.colorSpace = THREE.SRGBColorSpace;
        return tex;
      }

      const softGlowTex = createRadialFlareTexture(false);
      const apexFlareTex = createRadialFlareTexture(true);

      // Recessed upward crystal projector emitter lens + concentric prismatic caustic aperture rings in top of pedestal
      const pedLensMesh = new THREE.Mesh(
        new THREE.CircleGeometry(0.96, 48),
        new THREE.MeshBasicMaterial({
          map: softGlowTex,
          color: 0x7dd3fc,
          transparent: true,
          opacity: 0.62,
          blending: THREE.AdditiveBlending,
          depthWrite: false
        })
      );
      pedLensMesh.rotation.x = -Math.PI / 2;
      pedLensMesh.position.y = 0.835;
      pedestalGroup.add(pedLensMesh);

      const pedCausticCore = new THREE.Mesh(
        new THREE.CircleGeometry(0.52, 32),
        new THREE.MeshBasicMaterial({
          map: apexFlareTex,
          color: 0xffffff,
          transparent: true,
          opacity: 0.58,
          blending: THREE.AdditiveBlending,
          depthWrite: false
        })
      );
      pedCausticCore.rotation.x = -Math.PI / 2;
      pedCausticCore.position.y = 0.842;
      pedestalGroup.add(pedCausticCore);

      // 5B. 4-Layer Diamond-Brilliant Refracting Prismatic Crystal Core + Iridescent Facet Lattice + 8 Spectrum Exit Nodes
      const crystalY = 2.42;
      const crystalGroup = new THREE.Group();
      crystalGroup.position.y = crystalY;
      scene.add(crystalGroup);

      // Layer 1: Outer Faceted Diamond Crystal Shell (bright icy-glass IOR 2.35 + strong dispersion 0.55 so it gleams rather than turning dark)
      const crystalGeo = new THREE.IcosahedronGeometry(1.16, 0).toNonIndexed();
      crystalGeo.computeVertexNormals();

      const crystalMat = new THREE.MeshPhysicalMaterial({
        color: new THREE.Color("#f0f9ff"),
        transmission: 0.96,
        ior: 2.35,
        thickness: 2.6,
        roughness: 0.015,
        metalness: 0.0,
        clearcoat: 1.0,
        clearcoatRoughness: 0.0,
        envMapIntensity: 4.8,
        dispersion: 0.55,
        attenuationColor: new THREE.Color("#93c5fd"),
        attenuationDistance: 4.5,
        sheen: 0.65,
        sheenColor: new THREE.Color("#e0f2fe"),
        specularIntensity: 1.0,
        specularColor: new THREE.Color("#ffffff"),
        flatShading: true,
        depthWrite: false
      });
      const crystalMesh = new THREE.Mesh(crystalGeo, crystalMat);
      crystalMesh.renderOrder = 2;
      crystalGroup.add(crystalMesh);

      // Layer 1B: Luminous Internal Prismatic Faceted Lattice (iridescent multi-spectrum caustic glow visible through every outer crystal facet!)
      const prismLatticeGeo = new THREE.IcosahedronGeometry(0.86, 0).toNonIndexed();
      prismLatticeGeo.computeVertexNormals();
      const prismLatticeMat = new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        side: THREE.DoubleSide,
        uniforms: {
          uTime: { value: 0 },
          uBoost: { value: 0.95 }
        },
        vertexShader: `
          varying vec3 vNormalView;
          varying vec3 vViewDir;
          varying vec3 vWorldNormal;
          void main() {
            vec4 mv = modelViewMatrix * vec4(position, 1.0);
            vNormalView = normalize(normalMatrix * normal);
            vViewDir = normalize(-mv.xyz);
            vWorldNormal = normalize(mat3(modelMatrix) * normal);
            gl_Position = projectionMatrix * mv;
          }
        `,
        fragmentShader: `
          varying vec3 vNormalView;
          varying vec3 vViewDir;
          varying vec3 vWorldNormal;
          uniform float uTime;
          uniform float uBoost;
          void main() {
            float ndotv = clamp(abs(dot(normalize(vNormalView), normalize(vViewDir))), 0.0, 1.0);
            float fresnel = pow(1.0 - ndotv, 1.45);
            // Subtle diamond rainbow dispersion shifting across flat facets
            float phase = vWorldNormal.x * 2.4 + vWorldNormal.y * 1.9 + vWorldNormal.z * 2.1 + uTime * 0.7;
            vec3 rainbow = 0.55 + 0.45 * cos(phase + vec3(0.0, 2.094, 4.188));
            vec3 icyDiamond = vec3(0.84, 0.95, 1.0);
            vec3 col = mix(icyDiamond, rainbow, 0.36 + 0.24 * fresnel);
            float glint = pow(ndotv, 5.0) * 0.35;
            float alpha = (0.16 + 0.56 * fresnel + glint) * uBoost;
            gl_FragColor = vec4(col * alpha, clamp(alpha, 0.0, 0.92));
          }
        `
      });
      const prismLatticeMesh = new THREE.Mesh(prismLatticeGeo, prismLatticeMat);
      prismLatticeMesh.renderOrder = 3;
      crystalGroup.add(prismLatticeMesh);

      // Refractive internal prism heart (blazing white-cyan diamond core refracted by IOR 2.35)
      const refractiveHeartGeo = new THREE.OctahedronGeometry(0.36, 0).toNonIndexed();
      refractiveHeartGeo.computeVertexNormals();
      const refractiveHeartMat = new THREE.MeshStandardMaterial({
        color: new THREE.Color("#f0f9ff"),
        emissive: new THREE.Color("#7dd3fc"),
        emissiveIntensity: 1.95,
        roughness: 0.08,
        metalness: 0.15,
        flatShading: true
      });
      const refractiveHeart = new THREE.Mesh(refractiveHeartGeo, refractiveHeartMat);
      crystalGroup.add(refractiveHeart);

      // Layer 2: Inner Glowing Energy Core — OctahedronGeometry(0.58, 0) with Custom Fresnel + Additive Shader
      const innerCoreGeo = new THREE.OctahedronGeometry(0.58, 0).toNonIndexed();
      innerCoreGeo.computeVertexNormals();
      const innerCoreMat = new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        depthTest: true,
        blending: THREE.AdditiveBlending,
        side: THREE.DoubleSide,
        uniforms: {
          uTime: { value: 0 },
          uBoost: { value: 1.05 }
        },
        vertexShader: `
          varying vec3 vNormalView;
          varying vec3 vViewDir;
          varying vec3 vPos;
          void main() {
            vPos = position;
            vec4 mv = modelViewMatrix * vec4(position, 1.0);
            vNormalView = normalize(normalMatrix * normal);
            vViewDir = normalize(-mv.xyz);
            gl_Position = projectionMatrix * mv;
          }
        `,
        fragmentShader: `
          varying vec3 vNormalView;
          varying vec3 vViewDir;
          varying vec3 vPos;
          uniform float uTime;
          uniform float uBoost;
          void main() {
            float ndotv = clamp(abs(dot(normalize(vNormalView), normalize(vViewDir))), 0.0, 1.0);
            float fresnel = pow(1.0 - ndotv, 1.55);
            float pulse = 0.88 + 0.12 * sin(uTime * 3.4 + vPos.y * 5.0);
            vec3 icyCyan = vec3(0.84, 0.96, 1.0);
            vec3 prismViolet = vec3(0.58, 0.56, 1.0);
            vec3 col = mix(vec3(1.0), icyCyan, 0.35);
            col = mix(col, prismViolet, fresnel * 0.32);
            float intensity = (0.28 + 0.68 * fresnel) * pulse * uBoost;
            gl_FragColor = vec4(col * intensity, clamp(intensity, 0.0, 0.96));
          }
        `
      });
      const innerCoreMesh = new THREE.Mesh(innerCoreGeo, innerCoreMat);
      innerCoreMesh.renderOrder = 4;
      crystalGroup.add(innerCoreMesh);

      // Layer 3: Crisp Luminous Diamond Crystal Edges + Inner Lattice Edges
      const crystalEdgesGeo = new THREE.EdgesGeometry(crystalGeo, 1);
      const crystalEdgesMat = new THREE.LineBasicMaterial({
        color: 0xe0f2fe,
        transparent: true,
        opacity: 0.44,
        blending: THREE.AdditiveBlending,
        depthWrite: false
      });
      const crystalEdges = new THREE.LineSegments(crystalEdgesGeo, crystalEdgesMat);
      crystalEdges.scale.setScalar(1.004);
      crystalEdges.renderOrder = 5;
      crystalMesh.add(crystalEdges);

      const innerLatticeEdges = new THREE.LineSegments(
        new THREE.EdgesGeometry(prismLatticeGeo, 1),
        new THREE.LineBasicMaterial({
          color: 0x7dd3fc,
          transparent: true,
          opacity: 0.32,
          blending: THREE.AdditiveBlending,
          depthWrite: false
        })
      );
      innerLatticeEdges.renderOrder = 5;
      prismLatticeMesh.add(innerLatticeEdges);

      // Orbiting Crystal Sparkle Dust (THREE.Points with twinkling starlight shader)
      const sparkleCount = 110;
      const sparklePositions = new Float32Array(sparkleCount * 3);
      const sparkleColors = new Float32Array(sparkleCount * 3);
      const sparkleSizes = new Float32Array(sparkleCount);
      const sparklePhases = new Float32Array(sparkleCount);
      const sparklePalette = [
        new THREE.Color("#ffffff"),
        new THREE.Color("#bae6fd"),
        new THREE.Color("#38bdf8"),
        new THREE.Color("#c4b5fd")
      ];
      for (let i = 0; i < sparkleCount; i++) {
        const theta = Math.random() * Math.PI * 2;
        const phi = Math.acos(2 * Math.random() - 1);
        const rad = 1.32 + Math.random() * 1.15;
        sparklePositions[i * 3] = Math.sin(phi) * Math.cos(theta) * rad;
        sparklePositions[i * 3 + 1] = Math.cos(phi) * rad * 0.82;
        sparklePositions[i * 3 + 2] = Math.sin(phi) * Math.sin(theta) * rad;

        const sc = sparklePalette[i % sparklePalette.length];
        sparkleColors[i * 3] = sc.r;
        sparkleColors[i * 3 + 1] = sc.g;
        sparkleColors[i * 3 + 2] = sc.b;

        sparkleSizes[i] = 8.0 + Math.random() * 14.0;
        sparklePhases[i] = Math.random() * Math.PI * 2;
      }
      const sparkleGeo = new THREE.BufferGeometry();
      sparkleGeo.setAttribute("position", new THREE.BufferAttribute(sparklePositions, 3));
      sparkleGeo.setAttribute("color", new THREE.BufferAttribute(sparkleColors, 3));
      sparkleGeo.setAttribute("aSize", new THREE.BufferAttribute(sparkleSizes, 1));
      sparkleGeo.setAttribute("aPhase", new THREE.BufferAttribute(sparklePhases, 1));

      const sparkleMat = new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        uniforms: {
          uTime: { value: 0 },
          uPixelRatio: { value: dpr },
          uBoost: { value: 0.78 }
        },
        vertexShader: `
          attribute vec3 color;
          attribute float aSize;
          attribute float aPhase;
          varying vec3 vColor;
          varying float vTwinkle;
          uniform float uTime;
          uniform float uPixelRatio;
          uniform float uBoost;
          void main() {
            vColor = color;
            float tw = 0.4 + 0.6 * sin(uTime * 3.8 + aPhase);
            vTwinkle = tw * uBoost;
            vec4 mv = modelViewMatrix * vec4(position, 1.0);
            gl_PointSize = aSize * uPixelRatio * (0.7 + 0.4 * tw) * (10.0 / max(1.0, -mv.z));
            gl_Position = projectionMatrix * mv;
          }
        `,
        fragmentShader: `
          varying vec3 vColor;
          varying float vTwinkle;
          void main() {
            vec2 uv = gl_PointCoord - vec2(0.5);
            float dist = length(uv);
            if (dist > 0.5) discard;
            float core = pow(clamp(1.0 - dist * 2.0, 0.0, 1.0), 2.8);
            float crossSpike = exp(-abs(uv.x) * 20.0) * exp(-abs(uv.y) * 6.0)
                             + exp(-abs(uv.y) * 20.0) * exp(-abs(uv.x) * 6.0);
            float alpha = clamp((core + crossSpike * 0.42) * vTwinkle, 0.0, 1.0);
            gl_FragColor = vec4(vColor * alpha, alpha);
          }
        `
      });
      const crystalSparkles = new THREE.Points(sparkleGeo, sparkleMat);
      crystalSparkles.renderOrder = 6;
      crystalGroup.add(crystalSparkles);

      const orbitHaloMat = new THREE.MeshBasicMaterial({
        color: 0x7dd3fc,
        transparent: true,
        opacity: 0.34,
        blending: THREE.AdditiveBlending
      });
      const orbitHalo = new THREE.Mesh(new THREE.TorusGeometry(1.74, 0.013, 8, 72), orbitHaloMat);
      orbitHalo.rotation.x = Math.PI * 0.38;
      crystalGroup.add(orbitHalo);

      // Secondary Counter-Tilted Precision Gyroscopic Ring orbiting the prismatic crystal core
      const orbitHalo2 = new THREE.Mesh(
        new THREE.TorusGeometry(1.52, 0.01, 8, 64),
        new THREE.MeshBasicMaterial({
          color: 0xc4b5fd,
          transparent: true,
          opacity: 0.28,
          blending: THREE.AdditiveBlending
        })
      );
      orbitHalo2.rotation.x = -Math.PI * 0.34;
      orbitHalo2.rotation.y = Math.PI * 0.25;
      crystalGroup.add(orbitHalo2);

      // 5C. Volumetric 2-Layer White Input Laser Beam (shooting from visible Overhead Emitter Nozzle -> Crystal Apex)
      const beamTopY = emitterNozzleY;
      const beamEndY = crystalY + 1.1;
      const beamLen = beamTopY - beamEndY;

      // Nozzle Emission Flare Sprite right at the overhead white-beam emitter lens (iconic bright emission point)
      const nozzleFlareMat = new THREE.SpriteMaterial({
        map: apexFlareTex,
        color: 0xffffff,
        transparent: true,
        opacity: 0.9,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
        depthTest: false
      });
      const nozzleFlare = new THREE.Sprite(nozzleFlareMat);
      nozzleFlare.position.set(0, beamTopY, 0);
      nozzleFlare.scale.set(1.05, 1.05, 1);
      nozzleFlare.renderOrder = 7;
      scene.add(nozzleFlare);

      // Inner Laser Core: razor-thin (radius 0.05) crisp blazing white calibrated for bloom threshold 0.45
      const whiteCoreMat = new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        side: THREE.DoubleSide,
        uniforms: {
          uIntensity: { value: 0.72 }
        },
        vertexShader: `
          varying vec3 vNormalView;
          varying vec3 vViewDir;
          varying vec2 vUv;
          void main() {
            vUv = uv;
            vec4 mv = modelViewMatrix * vec4(position, 1.0);
            vNormalView = normalize(normalMatrix * normal);
            vViewDir = normalize(-mv.xyz);
            gl_Position = projectionMatrix * mv;
          }
        `,
        fragmentShader: `
          varying vec3 vNormalView;
          varying vec3 vViewDir;
          varying vec2 vUv;
          uniform float uIntensity;
          void main() {
            float ndotv = abs(dot(normalize(vNormalView), normalize(vViewDir)));
            float softEdge = pow(clamp(ndotv, 0.0, 1.0), 1.4);
            float endFade = smoothstep(0.0, 0.04, vUv.y) * smoothstep(1.0, 0.94, vUv.y);
            float a = softEdge * endFade * uIntensity;
            gl_FragColor = vec4(vec3(0.95, 0.98, 1.04) * a, clamp(a, 0.0, 1.0));
          }
        `
      });
      const whiteCoreBeam = new THREE.Mesh(
        new THREE.CylinderGeometry(0.05, 0.05, beamLen, 20, 1, true),
        whiteCoreMat
      );
      whiteCoreBeam.position.y = beamEndY + beamLen * 0.5;
      scene.add(whiteCoreBeam);

      // Outer Volumetric Glow Aura (radius 0.25): Fresnel / View-Angle Falloff Shader — dissolves silkily into air
      const whiteHaloMat = new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        side: THREE.DoubleSide,
        uniforms: {
          uTime: { value: 0 },
          uIntensity: { value: 0.26 }
        },
        vertexShader: `
          varying vec3 vNormalView;
          varying vec3 vViewDir;
          varying vec2 vUv;
          void main() {
            vUv = uv;
            vec4 mv = modelViewMatrix * vec4(position, 1.0);
            vNormalView = normalize(normalMatrix * normal);
            vViewDir = normalize(-mv.xyz);
            gl_Position = projectionMatrix * mv;
          }
        `,
        fragmentShader: `
          varying vec3 vNormalView;
          varying vec3 vViewDir;
          varying vec2 vUv;
          uniform float uTime;
          uniform float uIntensity;
          void main() {
            float viewDot = clamp(abs(dot(normalize(vNormalView), normalize(vViewDir))), 0.0, 1.0);
            // Velvety volumetric view-angle falloff: zero hard tube edges
            float radialFalloff = pow(viewDot, 3.6);
            float endFade = smoothstep(0.0, 0.08, vUv.y) * smoothstep(1.0, 0.88, vUv.y);
            float plasmaFlow = 0.86 + 0.14 * sin(vUv.y * 30.0 + uTime * 7.5);
            float impactGradient = mix(1.22, 0.78, vUv.y);
            vec3 col = mix(vec3(0.28, 0.65, 1.0), vec3(0.92, 0.97, 1.0), pow(viewDot, 2.2));
            float alpha = radialFalloff * endFade * plasmaFlow * impactGradient * uIntensity;
            gl_FragColor = vec4(col * alpha, clamp(alpha, 0.0, 1.0));
          }
        `
      });
      const whiteHaloBeam = new THREE.Mesh(
        new THREE.CylinderGeometry(0.25, 0.26, beamLen, 32, 1, true),
        whiteHaloMat
      );
      whiteHaloBeam.position.y = beamEndY + beamLen * 0.5;
      scene.add(whiteHaloBeam);

      // Pinpoint Impact Flare Sprite right on the crystal apex (refined size so crystal facets stay crisp)
      const apexFlareMat = new THREE.SpriteMaterial({
        map: apexFlareTex,
        color: 0xe0f2fe,
        transparent: true,
        opacity: 0.72,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
        depthTest: false
      });
      const apexFlare = new THREE.Sprite(apexFlareMat);
      apexFlare.position.set(0, beamEndY, 0);
      apexFlare.scale.set(0.82, 0.82, 1);
      apexFlare.renderOrder = 7;
      scene.add(apexFlare);

      // Descending subtle white photon sprites gliding down the input laser core
      const whitePhotons = [];
      for (let i = 0; i < 5; i++) {
        const pm = new THREE.Sprite(
          new THREE.SpriteMaterial({
            map: softGlowTex,
            color: 0xe0f2fe,
            transparent: true,
            opacity: 0.65,
            blending: THREE.AdditiveBlending,
            depthWrite: false
          })
        );
        pm.scale.set(0.18, 0.28, 1);
        scene.add(pm);
        whitePhotons.push({ sprite: pm, phase: i / 5 });
      }

      // 6. Helper: Procedural Hologram Screen Texture per Agent
      function createHologramTexture(agent) {
        const c = document.createElement("canvas");
        c.width = 512;
        c.height = 256;
        const ctx = c.getContext("2d");

        ctx.clearRect(0, 0, 512, 256);

        // Translucent dark-tinted glass backing
        ctx.fillStyle = "rgba(6, 10, 22, 0.52)";
        ctx.fillRect(0, 0, 512, 256);

        // Horizontal HUD scanlines
        ctx.fillStyle = "rgba(255, 255, 255, 0.04)";
        for (let y = 0; y < 256; y += 6) {
          ctx.fillRect(0, y, 512, 1);
        }

        // Border frame
        ctx.strokeStyle = agent.color;
        ctx.lineWidth = 4;
        ctx.strokeRect(8, 8, 496, 240);

        // Header bar
        ctx.fillStyle = agent.color;
        ctx.globalAlpha = 0.28;
        ctx.fillRect(14, 14, 484, 42);
        ctx.globalAlpha = 1;

        ctx.fillStyle = "#ffffff";
        ctx.font = "bold 21px Outfit, sans-serif";
        ctx.fillText(agent.shortName.toUpperCase(), 26, 42);

        ctx.fillStyle = agent.colorLight || "#e2e8f0";
        ctx.font = "600 13px Outfit, sans-serif";
        ctx.textAlign = "right";
        ctx.fillText(agent.wavelength || "SPECTRUM CHANNEL", 482, 40);
        ctx.textAlign = "left";

        // Live telemetry waveform + bar graph
        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = 2.5;
        ctx.beginPath();
        for (let x = 28; x <= 320; x += 12) {
          const y = 132 + Math.sin(x * 0.045) * 26 + Math.cos(x * 0.11) * 10;
          if (x === 28) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();

        // Colored telemetry bars on right side
        for (let b = 0; b < 6; b++) {
          const bh = 28 + ((b * 19 + agent.id.length * 13) % 72);
          ctx.fillStyle = agent.color;
          ctx.globalAlpha = 0.72;
          ctx.fillRect(352 + b * 22, 198 - bh, 14, bh);
        }
        ctx.globalAlpha = 1;

        // Bottom telemetry strip
        ctx.fillStyle = "rgba(255,255,255,0.65)";
        ctx.font = "600 13px monospace";
        ctx.fillText("STATUS: READY   SYNC: 100%   MCP: ONLINE", 26, 224);

        const tex = new THREE.CanvasTexture(c);
        tex.colorSpace = THREE.SRGBColorSpace;
        return tex;
      }

      // 7. Helper: GLTFLoader + AnimationMixer OR Articulated Futuristic Sci-Fi Lab-Coat Scientist Avatar + 8 Role-Specific 3D Holograms
      const mixers = [];
      const gltfLoader = new GLTFLoader();

      // Shared anatomical & lab-coat geometries for crisp, performant articulated QA scientists across all 8 stations
      const sciHeadGeo = new THREE.SphereGeometry(0.125, 20, 20);
      const sciNeckGeo = new THREE.CylinderGeometry(0.048, 0.056, 0.09, 12);
      const sciVestGeo = new THREE.CylinderGeometry(0.155, 0.135, 0.44, 16);
      const sciShoulderGeo = new THREE.SphereGeometry(0.068, 12, 12);
      const sciUpperArmGeo = new THREE.CylinderGeometry(0.048, 0.04, 0.27, 10);
      const sciForearmGeo = new THREE.CylinderGeometry(0.039, 0.032, 0.25, 10);
      const sciHandGeo = new THREE.SphereGeometry(0.038, 10, 10);
      const sciLegGeo = new THREE.CylinderGeometry(0.058, 0.044, 0.66, 12);
      const sciBootGeo = new THREE.BoxGeometry(0.095, 0.09, 0.19);
      const sciCoatFlapGeo = new THREE.CylinderGeometry(0.18, 0.23, 0.56, 14, 1, true, -Math.PI * 0.85, Math.PI * 1.7);
      const sciCollarGeo = new THREE.TorusGeometry(0.108, 0.022, 8, 20, Math.PI * 1.45);
      const sciLapelGeo = new THREE.BoxGeometry(0.022, 0.36, 0.02);
      const sciBeltGeo = new THREE.CylinderGeometry(0.145, 0.148, 0.048, 16);
      const sciBadgeGeo = new THREE.PlaneGeometry(0.055, 0.035);

      function buildHologramScientistFallback(agent, index = 0) {
        const holoGroup = new THREE.Group();
        const col = new THREE.Color(agent?.color || "#38bdf8");

        // Sleek Futuristic Lab-Coat Hologram Shader (bright silver-cyan lab coat rim + vivid agent-color holographic sheen)
        const holoMat = new THREE.ShaderMaterial({
          transparent: true,
          depthWrite: false,
          blending: THREE.AdditiveBlending,
          side: THREE.DoubleSide,
          uniforms: {
            uColor: { value: col },
            uTime: { value: 0 },
            uBoost: { value: 1.0 }
          },
          vertexShader: `
            varying vec3 vNormalView;
            varying vec3 vViewDir;
            varying vec3 vLocalPos;
            void main() {
              vLocalPos = position;
              vec4 mv = modelViewMatrix * vec4(position, 1.0);
              vNormalView = normalize(normalMatrix * normal);
              vViewDir = normalize(-mv.xyz);
              gl_Position = projectionMatrix * mv;
            }
          `,
          fragmentShader: `
            varying vec3 vNormalView;
            varying vec3 vViewDir;
            varying vec3 vLocalPos;
            uniform vec3 uColor;
            uniform float uTime;
            uniform float uBoost;
            void main() {
              float ndotv = clamp(abs(dot(normalize(vNormalView), normalize(vViewDir))), 0.0, 1.0);
              float fresnel = pow(1.0 - ndotv, 1.65);
              float scan = 0.82 + 0.18 * sin(vLocalPos.y * 54.0 - uTime * 4.6);
              vec3 coatSilver = vec3(0.86, 0.94, 1.0);
              vec3 c = mix(uColor, coatSilver, 0.32 + fresnel * 0.52);
              float alpha = (0.2 + 0.68 * fresnel) * scan * uBoost;
              gl_FragColor = vec4(c * alpha, clamp(alpha, 0.0, 0.95));
            }
          `
        });

        // Darker translucent holographic tech undersuit (adds clear silhouette contrast under the bright sci-fi lab coat!)
        const suitMat = new THREE.MeshStandardMaterial({
          color: col.clone().multiplyScalar(0.32).lerp(new THREE.Color(0x162238), 0.55),
          emissive: col,
          emissiveIntensity: 0.42,
          roughness: 0.35,
          metalness: 0.55,
          transparent: true,
          opacity: 0.82
        });

        const coatTrimMat = new THREE.MeshBasicMaterial({
          color: col.clone().lerp(new THREE.Color(0xffffff), 0.35),
          transparent: true,
          opacity: 0.88,
          blending: THREE.AdditiveBlending
        });

        const visorMat = new THREE.MeshBasicMaterial({
          color: 0xffffff,
          transparent: true,
          opacity: 0.95,
          blending: THREE.AdditiveBlending
        });

        // Grounded Lower Body: Left & Right Legs + Futuristic Tech Boots
        for (const side of [-1, 1]) {
          const leg = new THREE.Mesh(sciLegGeo, suitMat);
          leg.position.set(side * 0.095, 0.41, -0.01);
          holoGroup.add(leg);

          const boot = new THREE.Mesh(sciBootGeo, holoMat);
          boot.position.set(side * 0.095, 0.055, 0.03);
          holoGroup.add(boot);
        }

        // Upper Torso & Futuristic High-Collar Sci-Fi Lab Coat Assembly
        const torsoGroup = new THREE.Group();
        torsoGroup.position.y = 0.72;
        holoGroup.add(torsoGroup);

        // Inner structured armored tech vest + utility belt
        const vest = new THREE.Mesh(sciVestGeo, suitMat);
        vest.position.y = 0.25;
        vest.scale.set(1.12, 1.0, 0.78);
        torsoGroup.add(vest);

        const belt = new THREE.Mesh(sciBeltGeo, coatTrimMat);
        belt.position.y = 0.06;
        belt.scale.set(1.12, 1.0, 0.82);
        torsoGroup.add(belt);

        // Open Draped Futuristic Lab Coat Skirt & Upper Jacket Shoulders
        const coatSkirt = new THREE.Mesh(sciCoatFlapGeo, holoMat);
        coatSkirt.position.y = -0.08;
        coatSkirt.rotation.y = Math.PI; // open split in front revealing tech undersuit
        torsoGroup.add(coatSkirt);

        const coatUpper = new THREE.Mesh(new THREE.CylinderGeometry(0.205, 0.168, 0.42, 16, 1, true, -Math.PI * 0.84, Math.PI * 1.68), holoMat);
        coatUpper.position.y = 0.26;
        coatUpper.rotation.y = Math.PI;
        coatUpper.scale.set(1.06, 1.0, 0.82);
        torsoGroup.add(coatUpper);

        // Sculpted High Stand-Up Lab Collar + Glowing Agent-Color Lapels & Chest QA Insignia
        const collar = new THREE.Mesh(sciCollarGeo, coatTrimMat);
        collar.rotation.x = Math.PI / 2;
        collar.rotation.z = Math.PI * 0.78;
        collar.position.set(0, 0.47, -0.01);
        torsoGroup.add(collar);

        for (const side of [-1, 1]) {
          const lapel = new THREE.Mesh(sciLapelGeo, coatTrimMat);
          lapel.position.set(side * 0.085, 0.27, 0.135);
          lapel.rotation.z = side * 0.14;
          torsoGroup.add(lapel);
        }

        const chestBadge = new THREE.Mesh(sciBadgeGeo, visorMat);
        chestBadge.position.set(0.095, 0.34, 0.142);
        torsoGroup.add(chestBadge);

        // Articulated Head + Neck + Distinct Hairstyle/Headset Silhouette + Luminous AR Visor Glasses
        const headGroup = new THREE.Group();
        headGroup.position.set(0, 0.56, 0.01);
        torsoGroup.add(headGroup);

        const neck = new THREE.Mesh(sciNeckGeo, suitMat);
        neck.position.y = -0.04;
        headGroup.add(neck);

        const headMesh = new THREE.Mesh(sciHeadGeo, holoMat);
        headMesh.position.y = 0.09;
        headMesh.scale.set(0.92, 1.08, 0.96);
        headGroup.add(headMesh);

        // Varied Futuristic Hair/Headset Crown across the 8 QA Specialists
        const styleIdx = index % 4;
        if (styleIdx === 0) {
          // Swept crest / technical comms crown
          const crest = new THREE.Mesh(new THREE.BoxGeometry(0.15, 0.065, 0.19), suitMat);
          crest.position.set(0, 0.205, -0.02);
          crest.rotation.x = -0.18;
          headGroup.add(crest);
        } else if (styleIdx === 1) {
          // Sleek back ponytail / bun silhouette
          const bun = new THREE.Mesh(new THREE.SphereGeometry(0.068, 12, 12), suitMat);
          bun.position.set(0, 0.15, -0.135);
          headGroup.add(bun);
        } else if (styleIdx === 2) {
          // Dual-ear holographic comms headset arc
          const headset = new THREE.Mesh(new THREE.TorusGeometry(0.135, 0.014, 8, 20, Math.PI), coatTrimMat);
          headset.position.set(0, 0.11, 0);
          headGroup.add(headset);
        } else {
          // Sculpted bob/visor helmet brow
          const brow = new THREE.Mesh(new THREE.SphereGeometry(0.132, 16, 12, 0, Math.PI * 2, 0, Math.PI * 0.48), suitMat);
          brow.position.set(0, 0.11, -0.01);
          headGroup.add(brow);
        }

        // Crisp curved glowing AR Smart-Visor across eyes
        const visorMesh = new THREE.Mesh(
          new THREE.TorusGeometry(0.118, 0.014, 8, 24, Math.PI * 0.82),
          visorMat
        );
        visorMesh.position.set(0, 0.105, 0.024);
        visorMesh.rotation.x = Math.PI / 2;
        visorMesh.rotation.z = -Math.PI * 0.41;
        headGroup.add(visorMesh);

        // Articulated Left & Right Arms (Shoulder Pauldron -> Upper Arm -> Forearm -> Glowing Hand)
        // Alternate poses across agents: even = typing/operating console, odd = left hand on desk + right hand gesturing at floating hologram!
        const isHoloGesturePose = index % 2 === 1;

        function buildArm(side) {
          const shoulderPivot = new THREE.Group();
          shoulderPivot.position.set(side * 0.225, 0.42, 0.0);

          const pauldron = new THREE.Mesh(sciShoulderGeo, coatTrimMat);
          shoulderPivot.add(pauldron);

          const upperArm = new THREE.Mesh(sciUpperArmGeo, holoMat);
          upperArm.position.set(0, -0.13, 0);
          shoulderPivot.add(upperArm);

          const elbowPivot = new THREE.Group();
          elbowPivot.position.set(0, -0.26, 0);
          shoulderPivot.add(elbowPivot);

          const forearm = new THREE.Mesh(sciForearmGeo, holoMat);
          forearm.position.set(0, -0.12, 0);
          elbowPivot.add(forearm);

          const cuffRing = new THREE.Mesh(new THREE.TorusGeometry(0.036, 0.008, 6, 12), coatTrimMat);
          cuffRing.rotation.x = Math.PI / 2;
          cuffRing.position.set(0, -0.22, 0);
          elbowPivot.add(cuffRing);

          const hand = new THREE.Mesh(sciHandGeo, visorMat);
          hand.position.set(0, -0.26, 0);
          elbowPivot.add(hand);

          // Natural active pose toward curved console or floating role hologram
          if (side === 1 && isHoloGesturePose) {
            shoulderPivot.rotation.set(-0.92, 0, 0.16);
            elbowPivot.rotation.set(-0.68, 0, -0.18);
          } else {
            shoulderPivot.rotation.set(-0.62, 0, side * 0.12);
            elbowPivot.rotation.set(-1.12, 0, -side * 0.22);
          }

          torsoGroup.add(shoulderPivot);
          return { shoulderPivot, elbowPivot, hand, baseShoulderX: shoulderPivot.rotation.x, baseElbowX: elbowPivot.rotation.x };
        }

        const leftArm = buildArm(-1);
        const rightArm = buildArm(1);

        // Emitter projection ring + soft upward holographic base cone
        const emitterRing = new THREE.Mesh(
          new THREE.TorusGeometry(0.32, 0.018, 10, 36),
          new THREE.MeshBasicMaterial({
            color: col,
            transparent: true,
            opacity: 0.85,
            blending: THREE.AdditiveBlending
          })
        );
        emitterRing.rotation.x = Math.PI / 2;
        emitterRing.position.y = 0.03;
        holoGroup.add(emitterRing);

        const coneGeo = new THREE.CylinderGeometry(0.38, 0.16, 0.34, 24, 1, true);
        const coneMat = new THREE.MeshBasicMaterial({
          color: col,
          transparent: true,
          opacity: 0.14,
          blending: THREE.AdditiveBlending,
          side: THREE.DoubleSide,
          depthWrite: false
        });
        const coneMesh = new THREE.Mesh(coneGeo, coneMat);
        coneMesh.position.y = 0.18;
        holoGroup.add(coneMesh);

        return {
          group: holoGroup,
          holoMat,
          torsoGroup,
          headGroup,
          leftArm,
          rightArm,
          isHoloGesturePose
        };
      }

      // 7B. Unique Role-Specific Floating 3D Hologram Artifact Factory (one signature 3D hologram per QA Specialist Agent!)
      function createRoleHologramArtifact(agent, col) {
        const artifact = new THREE.Group();
        const wireMat = new THREE.MeshBasicMaterial({
          color: col.clone().lerp(new THREE.Color(0xffffff), 0.35),
          transparent: true,
          opacity: 0.78,
          blending: THREE.AdditiveBlending,
          wireframe: true,
          depthWrite: false
        });
        const glassMat = new THREE.MeshBasicMaterial({
          color: col,
          transparent: true,
          opacity: 0.34,
          blending: THREE.AdditiveBlending,
          side: THREE.DoubleSide,
          depthWrite: false
        });
        const brightEdgeMat = new THREE.LineBasicMaterial({
          color: col.clone().lerp(new THREE.Color(0xffffff), 0.55),
          transparent: true,
          opacity: 0.9,
          blending: THREE.AdditiveBlending,
          depthWrite: false
        });

        const key = `${agent?.id || ""} ${agent?.shortName || ""}`.toLowerCase();

        if (key.includes("doc")) {
          // QA Document Creation: 3 floating translucent glowing document pages drifting gently (matching reference image!)
          const pageGeo = new THREE.PlaneGeometry(0.24, 0.32);
          const pageEdgeGeo = new THREE.EdgesGeometry(pageGeo);
          const pageLineGeo = new THREE.PlaneGeometry(0.16, 0.016);
          for (let p = 0; p < 3; p++) {
            const pageWrap = new THREE.Group();
            pageWrap.position.set((p - 1) * 0.2, (p % 2) * 0.11 - 0.04, (p - 1) * 0.07);
            pageWrap.rotation.set(0.08 * (p - 1), (p - 1) * -0.32, (p - 1) * 0.08);
            pageWrap.add(new THREE.Mesh(pageGeo, glassMat));
            pageWrap.add(new THREE.LineSegments(pageEdgeGeo, brightEdgeMat));
            for (let ln = 0; ln < 4; ln++) {
              const bar = new THREE.Mesh(pageLineGeo, wireMat);
              bar.position.set(0, 0.09 - ln * 0.055, 0.004);
              pageWrap.add(bar);
            }
            artifact.add(pageWrap);
          }
        } else if (key.includes("sec")) {
          // QA Security: Layered Glowing 3D Hexagonal Holographic Shield (echoing reference image front shield!)
          const outerHex = new THREE.CircleGeometry(0.32, 6);
          const innerHex = new THREE.CircleGeometry(0.2, 6);
          const shieldFill = new THREE.Mesh(outerHex, glassMat);
          const shieldRim = new THREE.LineSegments(new THREE.EdgesGeometry(outerHex), brightEdgeMat);
          const shieldInner = new THREE.LineSegments(new THREE.EdgesGeometry(innerHex), brightEdgeMat);
          shieldInner.position.z = 0.03;
          const shieldCore = new THREE.Mesh(new THREE.OctahedronGeometry(0.075, 0), wireMat);
          shieldCore.position.z = 0.05;
          artifact.add(shieldFill, shieldRim, shieldInner, shieldCore);
        } else if (key.includes("analysis") || key.includes("diagram")) {
          // QA Analysis Diagram: 3D Architecture Node-Graph Flowchart
          const nodePositions = [
            new THREE.Vector3(0, 0.18, 0),
            new THREE.Vector3(-0.22, 0.0, 0.06),
            new THREE.Vector3(0.22, 0.0, -0.06),
            new THREE.Vector3(-0.14, -0.18, -0.04),
            new THREE.Vector3(0.14, -0.18, 0.04)
          ];
          const nodeGeo = new THREE.BoxGeometry(0.11, 0.08, 0.06);
          const nodeEdge = new THREE.EdgesGeometry(nodeGeo);
          for (const np of nodePositions) {
            const m = new THREE.Mesh(nodeGeo, glassMat);
            m.position.copy(np);
            const e = new THREE.LineSegments(nodeEdge, brightEdgeMat);
            e.position.copy(np);
            artifact.add(m, e);
          }
          const linkPts = [
            nodePositions[0], nodePositions[1],
            nodePositions[0], nodePositions[2],
            nodePositions[1], nodePositions[3],
            nodePositions[2], nodePositions[4],
            nodePositions[1], nodePositions[2]
          ];
          const linkGeo = new THREE.BufferGeometry().setFromPoints(linkPts);
          artifact.add(new THREE.LineSegments(linkGeo, brightEdgeMat));
        } else if (key.includes("perf")) {
          // QA Performance: 3D Ascending Telemetry Bar Chart + Tachometer Speed Ring
          const heights = [0.12, 0.2, 0.29, 0.22, 0.34];
          heights.forEach((bh, bi) => {
            const bg = new THREE.BoxGeometry(0.055, bh, 0.055);
            const bar = new THREE.Mesh(bg, glassMat);
            bar.position.set((bi - 2) * 0.095, bh * 0.5 - 0.16, 0);
            const bEdge = new THREE.LineSegments(new THREE.EdgesGeometry(bg), brightEdgeMat);
            bEdge.position.copy(bar.position);
            artifact.add(bar, bEdge);
          });
          const tacho = new THREE.Mesh(new THREE.TorusGeometry(0.26, 0.012, 8, 28, Math.PI * 1.45), wireMat);
          tacho.rotation.z = -Math.PI * 0.22;
          artifact.add(tacho);
        } else if (key.includes("auto")) {
          // QA Test Automation: Interlocking Spinning Holographic Mechanical Gears
          for (const gCfg of [
            { x: -0.11, y: 0.05, r: 0.15, teeth: 8 },
            { x: 0.13, y: -0.07, r: 0.11, teeth: 6 }
          ]) {
            const gWrap = new THREE.Group();
            gWrap.position.set(gCfg.x, gCfg.y, 0);
            gWrap.add(new THREE.Mesh(new THREE.TorusGeometry(gCfg.r, 0.022, 6, 18), wireMat));
            const toothGeo = new THREE.BoxGeometry(0.04, 0.055, 0.024);
            for (let t = 0; t < gCfg.teeth; t++) {
              const ta = (t * Math.PI * 2) / gCfg.teeth;
              const tooth = new THREE.Mesh(toothGeo, glassMat);
              tooth.position.set(Math.cos(ta) * (gCfg.r + 0.032), Math.sin(ta) * (gCfg.r + 0.032), 0);
              tooth.rotation.z = ta;
              gWrap.add(tooth);
            }
            artifact.add(gWrap);
          }
        } else if (key.includes("research")) {
          // QA Research: 3D Atomic Knowledge Sphere + 3 Tilted Orbital Electron Rings
          artifact.add(new THREE.Mesh(new THREE.IcosahedronGeometry(0.11, 0), wireMat));
          for (let o = 0; o < 3; o++) {
            const orb = new THREE.Mesh(new THREE.TorusGeometry(0.25, 0.008, 6, 32), glassMat);
            orb.rotation.set(Math.PI * 0.35, (o * Math.PI) / 3, o * 0.6);
            artifact.add(orb);
          }
        } else if (key.includes("board")) {
          // QA Board Card: 3D 3-Column Holographic Kanban Board with Floating Task Cards
          const boardFrame = new THREE.LineSegments(
            new THREE.EdgesGeometry(new THREE.PlaneGeometry(0.56, 0.34)),
            brightEdgeMat
          );
          artifact.add(boardFrame);
          const cardGeo = new THREE.BoxGeometry(0.14, 0.07, 0.025);
          const cardEdge = new THREE.EdgesGeometry(cardGeo);
          for (let colIdx = 0; colIdx < 3; colIdx++) {
            const count = colIdx === 1 ? 3 : 2;
            for (let rowIdx = 0; rowIdx < count; rowIdx++) {
              const cx = (colIdx - 1) * 0.175;
              const cy = 0.09 - rowIdx * 0.095;
              const card = new THREE.Mesh(cardGeo, glassMat);
              card.position.set(cx, cy, 0.025 + (colIdx === 1 && rowIdx === 0 ? 0.03 : 0));
              const ce = new THREE.LineSegments(cardEdge, brightEdgeMat);
              ce.position.copy(card.position);
              artifact.add(card, ce);
            }
          }
        } else {
          // QA Consult: Floating Holographic Advisory Knowledge Prism Cube + Orbiting Insight Rings
          const cubeGeo = new THREE.BoxGeometry(0.24, 0.24, 0.24);
          artifact.add(new THREE.Mesh(cubeGeo, glassMat));
          artifact.add(new THREE.LineSegments(new THREE.EdgesGeometry(cubeGeo), brightEdgeMat));
          const ringA = new THREE.Mesh(new THREE.TorusGeometry(0.26, 0.01, 8, 32), wireMat);
          ringA.rotation.x = Math.PI * 0.38;
          const ringB = new THREE.Mesh(new THREE.TorusGeometry(0.2, 0.008, 8, 28), wireMat);
          ringB.rotation.y = Math.PI * 0.4;
          artifact.add(ringA, ringB);
        }

        return { group: artifact, glassMat, wireMat, brightEdgeMat };
      }

      async function loadAgentAvatar(agent, anchorGroup, fallbackObj) {
        // Only fetch optional GLB avatar when explicitly configured on agent.modelUrl (avoids 8 wasted 404 requests per mount)
        const modelUrl = agent?.modelUrl;
        if (!modelUrl || typeof modelUrl !== "string") return;
        try {
          const res = await fetch(modelUrl, { method: "GET", signal: glbAbortController.signal });
          const ctype = (res.headers.get("content-type") || "").toLowerCase();
          // Skip Vite index.html SPA fallback gracefully
          if (!res.ok || ctype.includes("text/html")) return;
          const buf = await res.arrayBuffer();
          if (disposed || !buf || buf.byteLength < 12) return;

          gltfLoader.parse(
            buf,
            "/models/agents/",
            (gltf) => {
              if (disposed) {
                disposeObject3D(gltf?.scene);
                return;
              }
              const model = gltf.scene;
              // Normalize height to ~1.72m and ground on station pad
              const box = new THREE.Box3().setFromObject(model);
              const size = box.getSize(new THREE.Vector3());
              const scale = size.y > 0.01 ? 1.72 / size.y : 1;
              model.scale.setScalar(scale);

              const scaledBox = new THREE.Box3().setFromObject(model);
              model.position.y = -scaledBox.min.y;
              anchorGroup.add(model);

              // Hide fallback hologram when real GLB succeeds
              fallbackObj.group.visible = false;

              if (gltf.animations && gltf.animations.length > 0) {
                const mixer = new THREE.AnimationMixer(model);
                const action = mixer.clipAction(gltf.animations[0]);
                action.play();
                mixers.push(mixer);
              }
            },
            () => {
              // Keep graceful hologram fallback on invalid binary
            }
          );
        } catch {
          // Network/missing/aborted asset -> retain Hologram Scientist Avatar fallback silently
        }
      }

      // 8. Build Specialist Agent Stations (Dynamic 8-Station Symmetric Octagon Ring @ 45° + Realistic Curved Workstations)
      const stationList = agents || [];
      const stationCount = Math.max(1, stationList.length);
      const stationRadius = stationCount >= 8 ? 5.85 : 5.6;
      const stationRecords = [];
      const raycastTargets = [];

      const pulseSphereGeo = new THREE.SphereGeometry(0.105, 10, 10);

      // Shared realistic workstation hardware geometries & materials (#1e293b metalness: 0.8, roughness: 0.3)
      const deskBodyMat = new THREE.MeshStandardMaterial({
        color: 0x1e293b,
        roughness: 0.3,
        metalness: 0.8,
        envMapIntensity: 1.75
      });
      const deskGlassSurfaceMat = new THREE.MeshStandardMaterial({
        color: 0x0b1222,
        roughness: 0.14,
        metalness: 0.86,
        envMapIntensity: 1.9
      });
      const deskMetalFrameMat = new THREE.MeshStandardMaterial({
        color: 0x52627a,
        roughness: 0.24,
        metalness: 0.88,
        envMapIntensity: 1.95
      });
      const chairLeatherMat = new THREE.MeshStandardMaterial({
        color: 0x151c2c,
        roughness: 0.58,
        metalness: 0.22,
        envMapIntensity: 1.0
      });

      function createCurvedDeskSlabGeometry(innerR, outerR, halfAngle, depth, bevel = true) {
        const startA = -Math.PI / 2 - halfAngle;
        const endA = -Math.PI / 2 + halfAngle;
        const shape = new THREE.Shape();
        shape.absarc(0, 0, outerR, startA, endA, false);
        shape.absarc(0, 0, innerR, endA, startA, true);
        shape.closePath();

        const geo = new THREE.ExtrudeGeometry(shape, {
          depth,
          curveSegments: 28,
          bevelEnabled: bevel,
          bevelThickness: bevel ? 0.014 : 0,
          bevelSize: bevel ? 0.015 : 0,
          bevelSegments: bevel ? 2 : 1
        });
        geo.rotateX(-Math.PI / 2);
        return geo;
      }

      const deskTabletopGeo = createCurvedDeskSlabGeometry(0.56, 1.12, Math.PI * 0.34, 0.06, true);
      const deskGlassInlayGeo = createCurvedDeskSlabGeometry(0.61, 1.06, Math.PI * 0.31, 0.012, false);
      const deskShroudGeo = new THREE.CylinderGeometry(1.03, 0.94, 0.42, 24, 1, true, -Math.PI * 0.24, Math.PI * 0.48);
      const deskCrossbarGeo = new THREE.TorusGeometry(0.85, 0.022, 8, 24, Math.PI * 0.56);
      const deskRailGeo = new THREE.TorusGeometry(0.98, 0.02, 8, 28, Math.PI * 0.58);
      const deskRimGeo = new THREE.TorusGeometry(1.135, 0.015, 8, 32, Math.PI * 0.66);
      const deskUnderGlowGeo = new THREE.TorusGeometry(1.04, 0.011, 8, 28, Math.PI * 0.58);
      const mainScreenGeo = new THREE.CylinderGeometry(0.95, 0.95, 0.6, 24, 1, true, -Math.PI * 0.16, Math.PI * 0.32);
      const wingScreenGeo = new THREE.PlaneGeometry(0.44, 0.5);

      function createKeyboardDeckTexture(agentColor) {
        const c = document.createElement("canvas");
        c.width = 256;
        c.height = 128;
        const ctx = c.getContext("2d");
        ctx.fillStyle = "#0a0f1d";
        ctx.fillRect(0, 0, 256, 128);
        ctx.strokeStyle = agentColor;
        ctx.lineWidth = 3;
        ctx.strokeRect(4, 4, 248, 120);

        // Glowing keycap matrix rows
        for (let r = 0; r < 5; r++) {
          const cols = r === 4 ? 7 : 12;
          for (let k = 0; k < cols; k++) {
            const kw = r === 4 && k === 3 ? 62 : 14;
            const kx = r === 4 ? 14 + (k > 3 ? 48 : 0) + k * 20 : 14 + k * 19;
            ctx.fillStyle = (r + k) % 5 === 0 ? agentColor : "#334155";
            ctx.globalAlpha = (r + k) % 5 === 0 ? 0.85 : 0.72;
            ctx.fillRect(kx, 16 + r * 20, kw, 13);
          }
        }
        ctx.globalAlpha = 1;
        const tex = new THREE.CanvasTexture(c);
        tex.colorSpace = THREE.SRGBColorSpace;
        return tex;
      }

      function createSideWingScreenTexture(agent, isLeft) {
        const c = document.createElement("canvas");
        c.width = 256;
        c.height = 256;
        const ctx = c.getContext("2d");
        ctx.fillStyle = "rgba(8, 14, 28, 0.72)";
        ctx.fillRect(0, 0, 256, 256);

        ctx.strokeStyle = agent.color;
        ctx.lineWidth = 3;
        ctx.strokeRect(8, 8, 240, 240);

        ctx.fillStyle = agent.color;
        ctx.globalAlpha = 0.25;
        ctx.fillRect(14, 14, 228, 30);
        ctx.globalAlpha = 1;

        ctx.fillStyle = "#e2e8f0";
        ctx.font = "bold 13px monospace";
        ctx.fillText(isLeft ? "TELEMETRY LOG" : "NODE METRICS", 24, 34);

        if (isLeft) {
          // Code / trace lines
          for (let i = 0; i < 8; i++) {
            const w = 70 + ((i * 37 + agent.id.length * 19) % 135);
            ctx.fillStyle = i % 3 === 0 ? agent.color : "#94a3b8";
            ctx.globalAlpha = i % 3 === 0 ? 0.8 : 0.48;
            ctx.fillRect(24, 62 + i * 21, w, 9);
          }
        } else {
          // Circular gauge + status indicators
          ctx.strokeStyle = agent.color;
          ctx.lineWidth = 6;
          ctx.beginPath();
          ctx.arc(128, 120, 44, -Math.PI / 2, Math.PI * 1.15);
          ctx.stroke();

          ctx.fillStyle = "#ffffff";
          ctx.font = "bold 20px Outfit, sans-serif";
          ctx.textAlign = "center";
          ctx.fillText("98%", 128, 128);
          ctx.textAlign = "left";

          for (let b = 0; b < 5; b++) {
            ctx.fillStyle = agent.color;
            ctx.globalAlpha = 0.65;
            ctx.fillRect(28 + b * 42, 196, 28, 18);
          }
        }
        ctx.globalAlpha = 1;
        const tex = new THREE.CanvasTexture(c);
        tex.colorSpace = THREE.SRGBColorSpace;
        return tex;
      }

      function buildErgonomicLabChair(accentMat) {
        const chair = new THREE.Group();

        // 5-Star Brushed Alloy Caster Base + Wheels
        const legGeo = new THREE.BoxGeometry(0.045, 0.032, 0.28);
        const wheelGeo = new THREE.CylinderGeometry(0.026, 0.026, 0.03, 10);
        for (let w = 0; w < 5; w++) {
          const wa = (w * Math.PI * 2) / 5;
          const leg = new THREE.Mesh(legGeo, deskMetalFrameMat);
          leg.position.set(Math.sin(wa) * 0.14, 0.045, Math.cos(wa) * 0.14);
          leg.rotation.y = wa;
          chair.add(leg);

          const wheel = new THREE.Mesh(wheelGeo, chairLeatherMat);
          wheel.rotation.z = Math.PI / 2;
          wheel.position.set(Math.sin(wa) * 0.27, 0.026, Math.cos(wa) * 0.27);
          chair.add(wheel);
        }

        // Hydraulic Pneumatic Gas-Lift Column
        const piston = new THREE.Mesh(new THREE.CylinderGeometry(0.036, 0.046, 0.34, 12), deskMetalFrameMat);
        piston.position.y = 0.21;
        chair.add(piston);

        // Contoured Seat Base + Cushion
        const seatShell = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.045, 0.44), deskBodyMat);
        seatShell.position.y = 0.39;
        chair.add(seatShell);

        const seatCushion = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.055, 0.4), chairLeatherMat);
        seatCushion.position.set(0, 0.435, 0.01);
        chair.add(seatCushion);

        // Sculpted Dual Armrests (Left & Right)
        for (const side of [-1, 1]) {
          const armPost = new THREE.Mesh(new THREE.BoxGeometry(0.035, 0.22, 0.055), deskMetalFrameMat);
          armPost.position.set(side * 0.24, 0.51, -0.02);
          chair.add(armPost);

          const armPad = new THREE.Mesh(new THREE.BoxGeometry(0.065, 0.03, 0.26), chairLeatherMat);
          armPad.position.set(side * 0.24, 0.625, 0.02);
          chair.add(armPad);
        }

        // Ergonomic High Backrest + Headrest + Rear Metallic Spine + Subtle Neon Accent
        const backSpine = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.68, 0.045), deskMetalFrameMat);
        backSpine.position.set(0, 0.74, -0.22);
        backSpine.rotation.x = -0.14;
        chair.add(backSpine);

        const backCushion = new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.5, 0.06), chairLeatherMat);
        backCushion.position.set(0, 0.74, -0.18);
        backCushion.rotation.x = -0.14;
        chair.add(backCushion);

        const headrest = new THREE.Mesh(new THREE.BoxGeometry(0.25, 0.14, 0.055), chairLeatherMat);
        headrest.position.set(0, 1.07, -0.225);
        headrest.rotation.x = -0.08;
        chair.add(headrest);

        const spineLed = new THREE.Mesh(new THREE.BoxGeometry(0.026, 0.44, 0.015), accentMat);
        spineLed.position.set(0, 0.74, -0.252);
        spineLed.rotation.x = -0.14;
        chair.add(spineLed);

        return chair;
      }

      stationList.forEach((agent, index) => {
        // Symmetric Octagon Half-Step angles: 22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5 deg
        // Keeps both front-center and rear-center visual corridors open toward crystal & overhead emitter rig!
        const angle = ((index + 0.5) * Math.PI * 2) / stationCount;
        const sx = Math.cos(angle) * stationRadius;
        const sz = Math.sin(angle) * stationRadius;
        const col = new THREE.Color(agent.color || "#38bdf8");

        const stationGroup = new THREE.Group();
        stationGroup.position.set(sx, 0, sz);
        stationGroup.lookAt(0, 0, 0);
        scene.add(stationGroup);

        // Floor radial primary spectrum conduit + 4 organic multi-colored braided power/data cables + steel floor cable bridge clamps
        const conduitStart = new THREE.Vector3(Math.cos(angle) * 2.32, 0.022, Math.sin(angle) * 2.32);
        const conduitEnd = new THREE.Vector3(Math.cos(angle) * (stationRadius - 1.48), 0.022, Math.sin(angle) * (stationRadius - 1.48));
        const conduitCurve = new THREE.LineCurve3(conduitStart, conduitEnd);
        const conduitGeo = new THREE.TubeGeometry(conduitCurve, 8, 0.042, 8, false);
        const conduitMat = new THREE.MeshBasicMaterial({
          color: col,
          transparent: true,
          opacity: 0.56,
          blending: THREE.AdditiveBlending
        });
        const conduitMesh = new THREE.Mesh(conduitGeo, conduitMat);
        scene.add(conduitMesh);

        const tangX = -Math.sin(angle);
        const tangZ = Math.cos(angle);
        const auxCableColors = [col, new THREE.Color(0x38bdf8), new THREE.Color(0xf59e0b), col.clone().lerp(new THREE.Color(0xffffff), 0.4)];
        const auxOffsets = [-0.24, -0.11, 0.11, 0.24];
        auxOffsets.forEach((off, oi) => {
          const wobble = (oi % 2 === 0 ? 1 : -1) * 0.09;
          const p0 = new THREE.Vector3(
            Math.cos(angle) * 2.38 + tangX * off * 0.72,
            0.015,
            Math.sin(angle) * 2.38 + tangZ * off * 0.72
          );
          const p1 = new THREE.Vector3(
            Math.cos(angle) * (stationRadius * 0.44) + tangX * (off + wobble),
            0.016,
            Math.sin(angle) * (stationRadius * 0.44) + tangZ * (off + wobble)
          );
          const p2 = new THREE.Vector3(
            Math.cos(angle) * (stationRadius * 0.64) + tangX * (off - wobble * 0.7),
            0.016,
            Math.sin(angle) * (stationRadius * 0.64) + tangZ * (off - wobble * 0.7)
          );
          const p3 = new THREE.Vector3(
            Math.cos(angle) * (stationRadius - 1.52) + tangX * off * 0.8,
            0.015,
            Math.sin(angle) * (stationRadius - 1.52) + tangZ * off * 0.8
          );
          const braidCurve = new THREE.CatmullRomCurve3([p0, p1, p2, p3]);
          const braidMat = oi === 0 || oi === 3 ? conduitMat : new THREE.MeshBasicMaterial({
            color: auxCableColors[oi],
            transparent: true,
            opacity: 0.46,
            blending: THREE.AdditiveBlending
          });
          const braidMesh = new THREE.Mesh(
            new THREE.TubeGeometry(braidCurve, 18, oi === 0 || oi === 3 ? 0.014 : 0.011, 6, false),
            braidMat
          );
          scene.add(braidMesh);
        });

        // Physical Steel Floor Cable Bridge Clamps straddling the cable bundle halfway between pedestal & station
        const clampR = (2.4 + (stationRadius - 1.5)) * 0.5;
        const floorCableClamp = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.048, 0.18), metalTrimMat);
        floorCableClamp.position.set(Math.cos(angle) * clampR, 0.026, Math.sin(angle) * clampR);
        floorCableClamp.rotation.y = -angle + Math.PI / 2;
        scene.add(floorCableClamp);

        // Heavy Armored Perimeter Floor Conduit Trunk running outward from station floor ring to the outer lab wall wainscot
        const outerTrunkLen = LAB_RADIUS - 1.2 - (stationRadius + 1.55);
        const outerTrunkR = (stationRadius + 1.55 + (LAB_RADIUS - 1.2)) * 0.5;
        const outerTrunk = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.045, outerTrunkLen), metalDarkMat);
        outerTrunk.position.set(Math.cos(angle) * outerTrunkR, 0.024, Math.sin(angle) * outerTrunkR);
        outerTrunk.rotation.y = -angle + Math.PI / 2;
        scene.add(outerTrunk);

        const outerTrunkGlow = new THREE.Mesh(new THREE.PlaneGeometry(0.055, outerTrunkLen - 0.3), conduitMat);
        outerTrunkGlow.rotation.x = -Math.PI / 2;
        outerTrunkGlow.rotation.z = -angle + Math.PI / 2;
        outerTrunkGlow.position.set(Math.cos(angle) * outerTrunkR, 0.05, Math.sin(angle) * outerTrunkR);
        scene.add(outerTrunkGlow);

        // Station Circular Platform, Dual Concentric Glowing Neon Rings & 4 Armored Floor Clamping Brackets
        const padMesh = new THREE.Mesh(
          new THREE.CylinderGeometry(1.42, 1.58, 0.14, 36),
          metalDarkMat
        );
        padMesh.position.y = 0.07;
        stationGroup.add(padMesh);

        const padStepBevel = new THREE.Mesh(
          new THREE.TorusGeometry(1.48, 0.036, 8, 48),
          metalTrimMat
        );
        padStepBevel.rotation.x = Math.PI / 2;
        padStepBevel.position.y = 0.11;
        stationGroup.add(padStepBevel);

        for (let cb = 0; cb < 4; cb++) {
          const ca = (cb * Math.PI) / 2 + Math.PI / 4;
          const lug = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.12, 0.28), deskMetalFrameMat);
          lug.position.set(Math.cos(ca) * 1.52, 0.06, Math.sin(ca) * 1.52);
          lug.rotation.y = -ca + Math.PI / 2;
          stationGroup.add(lug);
        }

        const padRingMat = new THREE.MeshBasicMaterial({
          color: col,
          transparent: true,
          opacity: 0.85,
          blending: THREE.AdditiveBlending
        });
        const padRing = new THREE.Mesh(new THREE.TorusGeometry(1.42, 0.03, 10, 48), padRingMat);
        padRing.rotation.x = Math.PI / 2;
        padRing.position.y = 0.145;
        stationGroup.add(padRing);

        const padOuterRing = new THREE.Mesh(new THREE.TorusGeometry(1.58, 0.014, 8, 48), padRingMat);
        padOuterRing.rotation.x = Math.PI / 2;
        padOuterRing.position.y = 0.025;
        stationGroup.add(padOuterRing);

        // Local station glow light (illuminates the realistic curved desk hardware + reflects rainbow pools across metal floor)
        const stationLight = new THREE.PointLight(col, 2.35, 8.6, 1.68);
        stationLight.position.set(0, 1.68, 0.65);
        stationGroup.add(stationLight);

        // ── REALISTIC SCULPTED SCI-FI CURVED WORKSTATION DESK ──
        const deskOriginZ = -0.22;
        const deskGroup = new THREE.Group();
        deskGroup.position.set(0, 0, deskOriginZ);
        stationGroup.add(deskGroup);

        // 1. Hollow Beveled C-Curved Tabletop + Inset Glossy Obsidian Glass Surface
        const deskTopMesh = new THREE.Mesh(deskTabletopGeo, deskBodyMat);
        deskTopMesh.position.y = 0.85;
        deskGroup.add(deskTopMesh);

        const deskGlassMesh = new THREE.Mesh(deskGlassInlayGeo, deskGlassSurfaceMat);
        deskGlassMesh.position.y = 0.916;
        deskGroup.add(deskGlassMesh);

        // Glowing Neon Front Rim + Subtle Under-Desk Glow Strip
        const deskRimMesh = new THREE.Mesh(deskRimGeo, padRingMat);
        deskRimMesh.rotation.x = Math.PI / 2;
        deskRimMesh.rotation.z = Math.PI * 0.17;
        deskRimMesh.position.y = 0.885;
        deskGroup.add(deskRimMesh);

        const deskUnderGlow = new THREE.Mesh(deskUnderGlowGeo, padRingMat);
        deskUnderGlow.rotation.x = Math.PI / 2;
        deskUnderGlow.rotation.z = Math.PI * 0.21;
        deskUnderGlow.position.y = 0.822;
        deskGroup.add(deskUnderGlow);

        // 2. Twin Angled Architectural Cantilever Legs + Bolted Footplates + Curved Crossbar + Front Modesty Shroud
        for (const legSide of [-1, 1]) {
          const la = legSide * Math.PI * 0.28;
          const legGroup = new THREE.Group();
          legGroup.position.set(Math.sin(la) * 0.86, 0, Math.cos(la) * 0.86);
          legGroup.rotation.y = la;

          const legPillar = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.72, 0.2), deskMetalFrameMat);
          legPillar.position.set(0, 0.49, 0.02);
          legPillar.rotation.x = -0.08;
          legGroup.add(legPillar);

          const legFoot = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.048, 0.4), deskBodyMat);
          legFoot.position.set(0, 0.164, 0.04);
          legGroup.add(legFoot);

          deskGroup.add(legGroup);
        }

        const deskCrossbar = new THREE.Mesh(deskCrossbarGeo, deskMetalFrameMat);
        deskCrossbar.rotation.x = Math.PI / 2;
        deskCrossbar.rotation.z = Math.PI * 0.22;
        deskCrossbar.position.y = 0.3;
        deskGroup.add(deskCrossbar);

        const deskShroudMat = new THREE.MeshStandardMaterial({
          color: 0x161f33,
          roughness: 0.36,
          metalness: 0.72,
          side: THREE.DoubleSide,
          envMapIntensity: 1.4
        });
        const deskShroud = new THREE.Mesh(deskShroudGeo, deskShroudMat);
        deskShroud.position.y = 0.63;
        deskGroup.add(deskShroud);

        // 3. Illuminated Backlit Keyboard & Trackpad Console flush on tabletop
        const kbTex = createKeyboardDeckTexture(agent.color || "#38bdf8");
        const kbBase = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.022, 0.165), deskBodyMat);
        kbBase.position.set(-0.04, 0.938, 0.74);
        kbBase.rotation.x = 0.1;
        deskGroup.add(kbBase);

        const kbFace = new THREE.Mesh(
          new THREE.PlaneGeometry(0.44, 0.15),
          new THREE.MeshBasicMaterial({ map: kbTex, transparent: true, opacity: 0.92 })
        );
        kbFace.position.set(-0.04, 0.951, 0.74);
        kbFace.rotation.x = -Math.PI / 2 + 0.1;
        deskGroup.add(kbFace);

        const trackpadBase = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.015, 0.14), deskMetalFrameMat);
        trackpadBase.position.set(0.29, 0.935, 0.7);
        trackpadBase.rotation.y = -0.26;
        deskGroup.add(trackpadBase);

        const trackpadGlow = new THREE.Mesh(new THREE.PlaneGeometry(0.11, 0.11), padRingMat);
        trackpadGlow.rotation.x = -Math.PI / 2;
        trackpadGlow.rotation.z = 0.26;
        trackpadGlow.position.set(0.29, 0.944, 0.7);
        deskGroup.add(trackpadGlow);

        // Slanted Holographic Field Tablet on left desk wing + Twin Corner Fiber-Optic Status Pylons + Under-Desk Power Hub
        const tabletStand = new THREE.Mesh(new THREE.BoxGeometry(0.19, 0.016, 0.13), deskMetalFrameMat);
        tabletStand.position.set(-0.42, 0.945, 0.64);
        tabletStand.rotation.set(0.32, 0.34, 0);
        deskGroup.add(tabletStand);

        const tabletScreen = new THREE.Mesh(new THREE.PlaneGeometry(0.165, 0.105), padRingMat);
        tabletScreen.position.set(-0.415, 0.955, 0.643);
        tabletScreen.rotation.set(-Math.PI / 2 + 0.32, 0.1, 0.34);
        deskGroup.add(tabletScreen);

        for (const pSide of [-1, 1]) {
          const pa = pSide * Math.PI * 0.31;
          const pylon = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.03, 0.14, 8), deskMetalFrameMat);
          pylon.position.set(Math.sin(pa) * 0.98, 0.99, Math.cos(pa) * 0.98);
          deskGroup.add(pylon);

          const pylonTip = new THREE.Mesh(new THREE.SphereGeometry(0.022, 8, 8), padRingMat);
          pylonTip.position.set(Math.sin(pa) * 0.98, 1.07, Math.cos(pa) * 0.98);
          deskGroup.add(pylonTip);
        }

        const powerHub = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.22, 0.24), metalDarkMat);
        powerHub.position.set(0, 0.25, 0.92);
        deskGroup.add(powerHub);

        const powerHubLed = new THREE.Mesh(new THREE.PlaneGeometry(0.22, 0.032), padRingMat);
        powerHubLed.position.set(0, 0.28, 1.045);
        deskGroup.add(powerHubLed);

        // 4. Articulated Metallic Monitor Riser Arms + Curved Projector Rail + 3-Panel Hologram Display Array
        for (const armAng of [-Math.PI * 0.22, 0, Math.PI * 0.22]) {
          const armPivot = new THREE.Group();
          armPivot.position.set(Math.sin(armAng) * 1.02, 0.925, Math.cos(armAng) * 1.02);
          armPivot.rotation.y = armAng;

          const clamp = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.04, 0.08), deskBodyMat);
          clamp.position.y = 0.02;
          armPivot.add(clamp);

          const riser = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.026, 0.24, 8), deskMetalFrameMat);
          riser.position.set(0, 0.13, -0.02);
          riser.rotation.x = -0.18;
          armPivot.add(riser);

          deskGroup.add(armPivot);
        }

        const monitorRail = new THREE.Mesh(deskRailGeo, deskMetalFrameMat);
        monitorRail.rotation.x = Math.PI / 2;
        monitorRail.rotation.z = Math.PI * 0.21;
        monitorRail.position.y = 1.13;
        deskGroup.add(monitorRail);

        // Center Primary Curved Hologram Screen + Left/Right Angled Side Wing Panels
        const holoTex = createHologramTexture(agent);
        const screenMat = new THREE.MeshBasicMaterial({
          map: holoTex,
          transparent: true,
          opacity: 0.82,
          blending: THREE.AdditiveBlending,
          side: THREE.DoubleSide,
          depthWrite: false
        });
        const screenMesh = new THREE.Mesh(mainScreenGeo, screenMat);
        screenMesh.position.set(0, 1.46, 0);
        deskGroup.add(screenMesh);

        const wingLeftTex = createSideWingScreenTexture(agent, true);
        const wingRightTex = createSideWingScreenTexture(agent, false);
        const wingLeftMat = new THREE.MeshBasicMaterial({
          map: wingLeftTex,
          transparent: true,
          opacity: 0.74,
          blending: THREE.AdditiveBlending,
          side: THREE.DoubleSide,
          depthWrite: false
        });
        const wingRightMat = new THREE.MeshBasicMaterial({
          map: wingRightTex,
          transparent: true,
          opacity: 0.74,
          blending: THREE.AdditiveBlending,
          side: THREE.DoubleSide,
          depthWrite: false
        });

        const wingAngle = Math.PI * 0.255;
        const wingLeftMesh = new THREE.Mesh(wingScreenGeo, wingLeftMat);
        wingLeftMesh.position.set(-Math.sin(wingAngle) * 0.96, 1.44, Math.cos(wingAngle) * 0.96);
        wingLeftMesh.rotation.y = Math.PI - wingAngle;
        deskGroup.add(wingLeftMesh);

        const wingRightMesh = new THREE.Mesh(wingScreenGeo, wingRightMat);
        wingRightMesh.position.set(Math.sin(wingAngle) * 0.96, 1.44, Math.cos(wingAngle) * 0.96);
        wingRightMesh.rotation.y = Math.PI + wingAngle;
        deskGroup.add(wingRightMesh);

        // 5. Sculpted Ergonomic Sci-Fi Lab Swivel Chair behind the Agent (grounded cleanly on station pad)
        const chairMesh = buildErgonomicLabChair(padRingMat);
        chairMesh.position.set(index % 2 === 0 ? 0.16 : -0.16, 0.14, -0.88);
        chairMesh.rotation.y = index % 2 === 0 ? -0.24 : 0.24;
        stationGroup.add(chairMesh);

        // Agent Avatar Anchor (articulated sci-fi lab-coat QA specialist standing smoothly inside curved workstation)
        const avatarAnchor = new THREE.Group();
        avatarAnchor.position.set(0, 0.14, -0.34);
        avatarAnchor.scale.setScalar(1.06);
        stationGroup.add(avatarAnchor);

        const holoFallback = buildHologramScientistFallback(agent, index);
        avatarAnchor.add(holoFallback.group);
        loadAgentAvatar(agent, avatarAnchor, holoFallback);

        // Role-Specific Floating 3D Hologram Artifact hovering beside/above workstation (e.g. Hex Shield, Floating Docs, Flowchart, Kanban)
        const roleArtifact = createRoleHologramArtifact(agent, col);
        roleArtifact.group.position.set(index % 2 === 0 ? 0.56 : -0.56, 1.62, 0.16);
        stationGroup.add(roleArtifact.group);

        // Invisible Hit Cylinder for effortless Raycasting click selection
        const hitMesh = new THREE.Mesh(
          new THREE.CylinderGeometry(1.5, 1.5, 2.5, 16),
          new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false })
        );
        hitMesh.position.y = 1.25;
        hitMesh.userData.agentId = agent.id;
        stationGroup.add(hitMesh);
        raycastTargets.push(hitMesh);

        // Spectrum Connecting Beam (TubeGeometry + AdditiveBlending) from outer crystal facet -> station + Crystal Exit Dispersion Flare
        const coreOut = new THREE.Vector3(Math.cos(angle) * 1.16, crystalY - 0.06, Math.sin(angle) * 1.16);
        const midArc = new THREE.Vector3(
          Math.cos(angle) * (stationRadius * 0.52),
          crystalY - 0.28,
          Math.sin(angle) * (stationRadius * 0.52)
        );
        const receiverPos = new THREE.Vector3(
          Math.cos(angle) * (stationRadius - 1.1),
          1.46,
          Math.sin(angle) * (stationRadius - 1.1)
        );
        const beamCurve = new THREE.CatmullRomCurve3([coreOut, midArc, receiverPos]);

        // Glowing dispersion hotspot flare right where this spectrum ray erupts from the crystal shell
        const exitFlareMat = new THREE.SpriteMaterial({
          map: softGlowTex,
          color: col.clone().lerp(new THREE.Color(0xffffff), 0.35),
          transparent: true,
          opacity: 0.72,
          blending: THREE.AdditiveBlending,
          depthWrite: false
        });
        const exitFlare = new THREE.Sprite(exitFlareMat);
        exitFlare.position.copy(coreOut);
        exitFlare.scale.set(0.46, 0.46, 1);
        scene.add(exitFlare);

        const tintedCoreColor = col.clone().lerp(new THREE.Color(0xffffff), 0.54);
        const beamCoreMat = new THREE.MeshBasicMaterial({
          color: tintedCoreColor,
          transparent: true,
          opacity: 0.52,
          blending: THREE.AdditiveBlending,
          depthWrite: false
        });
        const beamCoreMesh = new THREE.Mesh(
          new THREE.TubeGeometry(beamCurve, 32, 0.026, 8, false),
          beamCoreMat
        );
        scene.add(beamCoreMesh);

        const beamGlowMat = new THREE.MeshBasicMaterial({
          color: col,
          transparent: true,
          opacity: 0.34,
          blending: THREE.AdditiveBlending,
          depthWrite: false
        });
        const beamGlowMesh = new THREE.Mesh(
          new THREE.TubeGeometry(beamCurve, 32, 0.078, 8, false),
          beamGlowMat
        );
        scene.add(beamGlowMesh);

        // Energy Pulses traveling along the spectrum beam curve
        const pulses = [];
        for (let p = 0; p < 3; p++) {
          const pulseMat = new THREE.MeshBasicMaterial({
            color: p === 0 ? tintedCoreColor : col,
            transparent: true,
            opacity: 0.85,
            blending: THREE.AdditiveBlending,
            depthWrite: false
          });
          const pulseMesh = new THREE.Mesh(pulseSphereGeo, pulseMat);
          scene.add(pulseMesh);
          pulses.push({ mesh: pulseMesh, mat: pulseMat, offset: p / 3 });
        }

        // CSS2DRenderer Floating Scientist Badge + Per-Scientist Live Speech Bubble above station
        const labelWrap = document.createElement("div");
        labelWrap.className = "lab3d-station-anchor";

        const speechEl = document.createElement("div");
        speechEl.className = "lab3d-station-speech";
        speechEl.style.setProperty("--st-color", agent.color || "#38bdf8");
        speechEl.style.display = "none";
        labelWrap.appendChild(speechEl);

        const labelBtn = document.createElement("button");
        labelBtn.type = "button";
        labelBtn.className = "lab3d-station-badge";
        labelBtn.style.setProperty("--st-color", agent.color || "#38bdf8");
        labelBtn.title = `คลิกเพื่อโฟกัส ${agent.doctorName || agent.name} (${agent.name})`;
        const dotEl = document.createElement("span");
        dotEl.className = "lab3d-dot";
        const docNameEl = document.createElement("span");
        docNameEl.className = "lab3d-doc-name";
        docNameEl.textContent = agent.doctorShort || agent.shortName || "";
        const roleSubEl = document.createElement("span");
        roleSubEl.className = "lab3d-role-sub";
        roleSubEl.textContent = agent.shortName || "";
        const stateEl = document.createElement("span");
        stateEl.className = "lab3d-state";
        stateEl.textContent = "ACTIVE";
        labelBtn.append(dotEl, docNameEl, roleSubEl, stateEl);
        labelBtn.addEventListener("pointerdown", (ev) => {
          ev.stopPropagation();
        });
        labelBtn.addEventListener("click", (ev) => {
          ev.stopPropagation();
          selectStationById(agent.id, true);
        });
        labelWrap.appendChild(labelBtn);

        const labelObj = new CSS2DObject(labelWrap);
        // Spread rear pair outward & slightly higher so all 8 scientist badges stay zero-overlap in both Split-View and Fullscreen
        const isRearLeft = stationCount >= 8 ? index === 5 : index === 4;
        const isRearRight = stationCount >= 8 ? index === 6 : index === 5;
        const isMidRear = stationCount >= 8 && (index === 4 || index === 7);
        const isFrontPair = stationCount >= 8 && (index === 1 || index === 2);
        const spreadX = isRearLeft ? -1.52 : isRearRight ? 1.52 : 0;
        const labelY = isRearLeft || isRearRight ? 2.86 : isMidRear ? 2.42 : isFrontPair ? 2.38 : 2.52;
        labelObj.position.set(spreadX, labelY, 0);
        stationGroup.add(labelObj);

        stationRecords.push({
          agent,
          angle,
          worldPos: new THREE.Vector3(sx, 0, sz),
          stationGroup,
          padRingMat,
          conduitMat,
          stationLight,
          screenMat,
          wingLeftMat,
          wingRightMat,
          beamCoreMat,
          beamGlowMat,
          exitFlareMat,
          beamCurve,
          pulses,
          holoFallback,
          roleArtifact,
          labelWrap,
          speechEl,
          labelBtn,
          labelObj,
          overviewLabelX: spreadX,
          overviewLabelY: labelY
        });
      });

      setStationBubbleFn = (agentId, text) => {
        const clean = String(text || "").trim();
        for (const rec of stationRecords) {
          if (agentId && rec.agent.id === agentId && clean) {
            rec.speechEl.textContent = clean;
            rec.speechEl.style.display = "block";
          } else {
            rec.speechEl.textContent = "";
            rec.speechEl.style.display = "none";
          }
        }
      };

      // 4 Rainbow Spectrum Calibration Prism Strips inlaid along the outer circular floor walkway (echoing reference image!)
      const prismMarkerCanvas = document.createElement("canvas");
      prismMarkerCanvas.width = 256;
      prismMarkerCanvas.height = 32;
      const pmCtx = prismMarkerCanvas.getContext("2d");
      const pmGrad = pmCtx.createLinearGradient(0, 0, 256, 0);
      pmGrad.addColorStop(0.0, "#f43f5e");
      pmGrad.addColorStop(0.22, "#f59e0b");
      pmGrad.addColorStop(0.45, "#10b981");
      pmGrad.addColorStop(0.68, "#06b6d4");
      pmGrad.addColorStop(0.86, "#6366f1");
      pmGrad.addColorStop(1.0, "#d946ef");
      pmCtx.fillStyle = pmGrad;
      pmCtx.fillRect(0, 4, 256, 24);
      const prismMarkerTex = new THREE.CanvasTexture(prismMarkerCanvas);
      prismMarkerTex.colorSpace = THREE.SRGBColorSpace;
      const prismMarkerMat = new THREE.MeshBasicMaterial({
        map: prismMarkerTex,
        transparent: true,
        opacity: 0.85,
        blending: THREE.AdditiveBlending,
        depthWrite: false
      });
      for (const ma of [Math.PI * 0.25, Math.PI * 0.75, -Math.PI * 0.25, -Math.PI * 0.75]) {
        const marker = new THREE.Mesh(new THREE.PlaneGeometry(1.15, 0.14), prismMarkerMat);
        marker.rotation.x = -Math.PI / 2;
        marker.rotation.z = -ma;
        marker.position.set(Math.cos(ma) * 10.65, 0.012, Math.sin(ma) * 10.65);
        scene.add(marker);
      }

      // 8B. Autonomous Walking & Interactive Talking 3D Companion Robot (public/models/pixellabs-companion.glb)
      const PATROL_RADIUS = 8.45; // Wide completely clear circular promenade between 8 stations (7.43m) & outer track (10.65m)
      const companionRoot = new THREE.Group();
      let patrolAngle = Math.PI * 0.53; // Starts right in the open front-center promenade between QA Consult & Doc Creation!
      companionRoot.position.set(
        Math.cos(patrolAngle) * PATROL_RADIUS,
        0,
        Math.sin(patrolAngle) * PATROL_RADIUS
      );
      // Initial heading tangent along counter-clockwise patrol path
      let companionYaw = Math.atan2(-Math.sin(patrolAngle), Math.cos(patrolAngle));
      companionRoot.rotation.y = companionYaw;
      scene.add(companionRoot);

      const companionBodyPivot = new THREE.Group();
      companionRoot.add(companionBodyPivot);

      // Glowing amber-cyan locator ring & soft ground shadow disc beneath the walking robot
      const companionRingMat = new THREE.MeshBasicMaterial({
        color: 0xf59e0b,
        transparent: true,
        opacity: 0.72,
        blending: THREE.AdditiveBlending
      });
      const companionFloorRing = new THREE.Mesh(
        new THREE.TorusGeometry(0.46, 0.022, 8, 36),
        companionRingMat
      );
      companionFloorRing.rotation.x = Math.PI / 2;
      companionFloorRing.position.y = 0.022;
      companionRoot.add(companionFloorRing);

      const companionInnerRingMat = new THREE.MeshBasicMaterial({
        color: 0x38bdf8,
        transparent: true,
        opacity: 0.58,
        blending: THREE.AdditiveBlending
      });
      const companionInnerRing = new THREE.Mesh(
        new THREE.TorusGeometry(0.32, 0.014, 8, 32),
        companionInnerRingMat
      );
      companionInnerRing.rotation.x = Math.PI / 2;
      companionInnerRing.position.y = 0.018;
      companionRoot.add(companionInnerRing);

      // Local dedicated fill light following the robot so its yellow weathered armor & cyan visor eyes always pop cleanly
      const companionLight = new THREE.PointLight(0xfff3d6, 2.3, 4.4, 1.65);
      companionLight.position.set(0, 1.55, 0.95);
      companionRoot.add(companionLight);

      // Invisible generous raycast hit cylinder for effortless click-to-chat directly on the 3D robot
      const companionHitMesh = new THREE.Mesh(
        new THREE.CylinderGeometry(0.68, 0.68, 1.85, 16),
        new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false })
      );
      companionHitMesh.position.y = 0.92;
      companionHitMesh.userData.companionBot = true;
      companionRoot.add(companionHitMesh);
      raycastTargets.push(companionHitMesh);

      // Interactive CSS2D Floating Robot Tag + Live Speech Bubble above the walking robot's head
      const companionLabelWrap = document.createElement("div");
      companionLabelWrap.className = "lab3d-bot-anchor";

      const companionSpeechEl = document.createElement("div");
      companionSpeechEl.className = "lab3d-bot-speech";
      companionSpeechEl.style.display = "none";
      companionLabelWrap.appendChild(companionSpeechEl);

      const companionBadgeBtn = document.createElement("button");
      companionBadgeBtn.type = "button";
      companionBadgeBtn.className = "lab3d-bot-badge";
      companionBadgeBtn.title = "คลิกเพื่อพูดคุยกับ Spectra Bot";
      const botDotEl = document.createElement("span");
      botDotEl.className = "lab3d-bot-dot";
      const botNameEl = document.createElement("span");
      botNameEl.className = "lab3d-bot-name";
      botNameEl.textContent = "Spectra Bot";
      const botCtaEl = document.createElement("span");
      botCtaEl.className = "lab3d-bot-cta";
      botCtaEl.textContent = "คุยกัน";
      companionBadgeBtn.append(botDotEl, botNameEl, botCtaEl);
      companionBadgeBtn.addEventListener("pointerdown", (ev) => {
        ev.stopPropagation();
      });
      companionBadgeBtn.addEventListener("click", (ev) => {
        ev.stopPropagation();
        openCompanionChat();
      });
      companionLabelWrap.appendChild(companionBadgeBtn);

      const companionLabelObj = new CSS2DObject(companionLabelWrap);
      companionLabelObj.position.set(0, 1.88, 0);
      companionRoot.add(companionLabelObj);

      setCompanionBubbleFn = (text) => {
        const clean = String(text || "").trim();
        if (clean) {
          companionSpeechEl.textContent = clean;
          companionSpeechEl.style.display = "block";
        } else {
          companionSpeechEl.textContent = "";
          companionSpeechEl.style.display = "none";
        }
      };

      // Load optimized user-provided GLB robot model (/models/pixellabs-companion.glb)
      let companionWalkPhase = 0;
      let companionLastStepIndex = 0;
      let companionPauseTimer = 0;
      let companionPatrolCooldown = 7.5;
      let companionInspectYaw = 0;
      let companionManualPaused = false;

      async function loadCompanionRobotGLB() {
        try {
          const res = await fetch("/models/pixellabs-companion.glb", {
            method: "GET",
            signal: glbAbortController.signal
          });
          const ctype = (res.headers.get("content-type") || "").toLowerCase();
          if (!res.ok || ctype.includes("text/html")) return;
          const buf = await res.arrayBuffer();
          if (disposed || !buf || buf.byteLength < 12) return;

          gltfLoader.parse(
            buf,
            "/models/",
            (gltf) => {
              if (disposed) {
                disposeObject3D(gltf?.scene);
                return;
              }
              const botScene = gltf.scene;
              botScene.updateMatrixWorld(true);

              // Normalize height cleanly to 1.54m, center X/Z pivot at (0,0), and seat feet precisely at y = 0.0
              const rawBox = new THREE.Box3().setFromObject(botScene);
              const rawSize = rawBox.getSize(new THREE.Vector3());
              const targetHeight = 1.54;
              const s = rawSize.y > 0.01 ? targetHeight / rawSize.y : 1.5;
              botScene.scale.setScalar(s);
              botScene.updateMatrixWorld(true);

              const scaledBox = new THREE.Box3().setFromObject(botScene);
              const scaledCenter = scaledBox.getCenter(new THREE.Vector3());
              botScene.position.set(-scaledCenter.x, -scaledBox.min.y, -scaledCenter.z);

              // Tune PBR material reflections so weathered yellow armor & cyan visor glow look crisp under ACESFilmic
              botScene.traverse((child) => {
                if (child.isMesh && child.material) {
                  const mats = Array.isArray(child.material) ? child.material : [child.material];
                  for (const m of mats) {
                    m.envMapIntensity = 1.45;
                    if (m.specularColor && m.specularColor.r > 1.0) {
                      m.specularColor.setRGB(1.0, 1.0, 1.0);
                    }
                    m.needsUpdate = true;
                  }
                }
              });

              companionBodyPivot.add(botScene);
              companionLoaded = true;

              if (gltf.animations && gltf.animations.length > 0) {
                const botMixer = new THREE.AnimationMixer(botScene);
                botMixer.clipAction(gltf.animations[0]).play();
                mixers.push(botMixer);
              }
            },
            () => {
              // Ignore invalid GLB parse gracefully
            }
          );
        } catch {
          // Ignore network error gracefully
        }
      }
      loadCompanionRobotGLB();

      syncLabelsFn = (activeSet, firingFlag, selId) => {
        for (const rec of stationRecords) {
          const isAct = activeSet.has(rec.agent.id);
          const isSel = selId === rec.agent.id;
          rec.labelBtn.classList.toggle("is-active", isAct);
          rec.labelBtn.classList.toggle("is-firing", isAct && firingFlag);
          rec.labelBtn.classList.toggle("is-selected", isSel);
          // Center badge + live speech bubble cleanly right over the focused Doctor's 3D head during close-up!
          if (isSel) {
            rec.labelObj.position.set(0, 2.26, 0);
          } else {
            rec.labelObj.position.set(rec.overviewLabelX, rec.overviewLabelY, 0);
          }
          const stEl = rec.labelBtn.querySelector(".lab3d-state");
          if (stEl) {
            stEl.textContent = isAct ? (firingFlag ? "FIRING" : "ACTIVE") : "IDLE";
          }
        }
      };
      syncLabelsFn(liveActiveSet, liveIsFiring || liveIsLoading, selectedAgentId);

      // 9. Smooth Camera Transition Controller (Close-Up Station Focus, Companion Bot Chat Focus & Overview Reset)
      let camTransition = null;
      const desiredCamPos = new THREE.Vector3();
      const desiredTarget = new THREE.Vector3();

      focusStationFn = (agentId) => {
        const rec = stationRecords.find((r) => r.agent.id === agentId);
        if (!rec) return;

        // Compute true close-up 3/4 hero framing directly in FRONT of the selected Agent & workstation
        // Station is at r = 5.85 looking inward; camera sits at r ≈ 3.06 (crystal @ r = 1.15 is completely behind camera!)
        const radialDir = rec.worldPos.clone().normalize();
        const tangent = new THREE.Vector3(-radialDir.z, 0, radialDir.x);

        // Rule-of-thirds offset: shift target slightly camera-left (-tangent) so the Agent,
        // curved 3-panel desk & floating badge frame cleanly in the open right-center away from bottom-left focus card & top HUD!
        desiredTarget
          .copy(rec.worldPos)
          .addScaledVector(tangent, -0.78);
        desiredTarget.y = 1.48;

        desiredCamPos
          .copy(rec.worldPos)
          .addScaledVector(radialDir, -3.15)
          .addScaledVector(tangent, 1.05);
        desiredCamPos.y = 2.42;

        // Relax distance clamp smoothly during flight so OrbitControls never fights close-up zoom lerp
        controls.minDistance = 2.4;
        controls.maxDistance = 20.0;
        camTransition = { active: true, mode: "focus" };
      };

      focusCompanionFn = () => {
        companionManualPaused = true;
        const botPos = companionRoot.position.clone();
        const outwardDir = botPos.lengthSq() > 0.01
          ? botPos.clone().normalize()
          : new THREE.Vector3(0, 0, 1);
        // Looking INWARD from outer promenade toward the robot so the glowing Crystal + 8 Stations form an epic bokeh backdrop!
        // Camera right when looking inward (-outwardDir) is (outwardDir.z, 0, -outwardDir.x)
        const camRight = new THREE.Vector3(outwardDir.z, 0, -outwardDir.x);

        // Shift target camera-LEFT (-camRight) so the yellow robot sits cleanly in the right-center away from bottom-left chat drawer!
        desiredTarget
          .copy(botPos)
          .addScaledVector(camRight, -0.72);
        desiredTarget.y = 0.96;

        desiredCamPos
          .copy(botPos)
          .addScaledVector(outwardDir, 3.25)
          .addScaledVector(camRight, 0.35);
        desiredCamPos.y = 1.88;

        controls.minDistance = 2.0;
        controls.maxDistance = 20.0;
        camTransition = { active: true, mode: "companion" };
      };

      resumeCompanionWalkFn = () => {
        companionManualPaused = false;
        companionPauseTimer = 0;
      };

      resetCameraFn = () => {
        desiredCamPos.copy(overviewCamPos);
        desiredTarget.copy(overviewTarget);
        controls.minDistance = 2.4;
        controls.maxDistance = 20.0;
        camTransition = { active: true, mode: "overview" };
      };

      // Cancel auto-transition smoothly if user manually drags OrbitControls, applying safe room bounds
      function onControlsStart() {
        if (camTransition) {
          camTransition = null;
          controls.minDistance = selectedAgentId || companionChatOpen ? 2.2 : 5.5;
          controls.maxDistance = selectedAgentId || companionChatOpen ? 13.5 : 15.5;
        }
      }
      controls.addEventListener("start", onControlsStart);

      // 10. Pointer Raycasting (Drag-safe < 6px click detection for 8 Stations + Walking Companion Robot)
      const raycaster = new THREE.Raycaster();
      const pointerNDC = new THREE.Vector2();
      let downX = 0;
      let downY = 0;

      function onPointerDown(e) {
        downX = e.clientX;
        downY = e.clientY;
      }

      function onPointerUp(e) {
        const moved = Math.hypot(e.clientX - downX, e.clientY - downY);
        if (moved > 6) return;

        const rect = renderer.domElement.getBoundingClientRect();
        pointerNDC.x = ((e.clientX - rect.left) / Math.max(1, rect.width)) * 2 - 1;
        pointerNDC.y = -((e.clientY - rect.top) / Math.max(1, rect.height)) * 2 + 1;

        raycaster.setFromCamera(pointerNDC, camera);
        const hits = raycaster.intersectObjects(raycastTargets, false);
        if (hits.length > 0) {
          const hitData = hits[0].object?.userData;
          if (hitData?.companionBot) {
            openCompanionChat();
          } else if (hitData?.agentId) {
            selectStationById(hitData.agentId, true);
          }
        }
      }

      renderer.domElement.addEventListener("pointerdown", onPointerDown);
      renderer.domElement.addEventListener("pointerup", onPointerUp);

      // 11. Post-Processing: EffectComposer + UnrealBloomPass (Sci-Fi Glow Tuning) + OutputPass
      const composer = new EffectComposer(renderer);
      const renderPass = new RenderPass(scene, camera);
      const bloomPass = new UnrealBloomPass(
        new THREE.Vector2(width, height),
        0.55, // strength
        0.65, // radius
        0.45  // threshold
      );
      const outputPass = new OutputPass();
      composer.addPass(renderPass);
      composer.addPass(bloomPass);
      composer.addPass(outputPass);
      composer.setPixelRatio(dpr);
      composer.setSize(width, height);

      // 12. ResizeObserver for Split View <-> Fullscreen Seamless Adaptation
      function syncViewportSize() {
        if (disposed || !rootEl) return;
        const w = Math.max(320, rootEl.clientWidth);
        const h = Math.max(260, rootEl.clientHeight);
        if (w === width && h === height) return;
        width = w;
        height = h;
        dpr = Math.min(window.devicePixelRatio || 1, 2);

        camera.aspect = width / Math.max(1, height);
        camera.updateProjectionMatrix();
        renderer.setPixelRatio(dpr);
        renderer.setSize(width, height, false);
        composer.setPixelRatio(dpr);
        composer.setSize(width, height);
        bloomPass.resolution.set(width, height);
        sparkleMat.uniforms.uPixelRatio.value = dpr;
        labelRenderer.setSize(width, height);
      }

      const resizeObserver = new ResizeObserver(() => {
        syncViewportSize();
      });
      resizeObserver.observe(rootEl);

      // 13. Animation Loop
      const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
      let reducedMotion = mq.matches;
      let isHidden = document.hidden;
      let rafId = null;
      let lastMs = performance.now();
      const startMs = lastMs;
      const tmpPoint = new THREE.Vector3();

      function animate(nowMs) {
        if (disposed || isHidden) {
          rafId = null;
          return;
        }
        const dt = Math.min(0.05, Math.max(0.001, (nowMs - lastMs) * 0.001));
        lastMs = nowMs;
        const elapsed = Math.max(0, (nowMs - startMs) * 0.001);
        const burstActive = liveIsFiring || liveIsLoading || nowMs < burstUntilMs;

        // Update crystal & volumetric laser shader uniforms (crisp faceted diamond refraction without over-bloom washout)
        prismLatticeMat.uniforms.uTime.value = elapsed;
        prismLatticeMat.uniforms.uBoost.value = burstActive ? 0.88 : 0.6;
        innerCoreMat.uniforms.uTime.value = elapsed;
        innerCoreMat.uniforms.uBoost.value = burstActive ? 0.96 : 0.68;
        sparkleMat.uniforms.uTime.value = elapsed;
        sparkleMat.uniforms.uBoost.value = burstActive ? 1.05 : 0.78;
        whiteHaloMat.uniforms.uTime.value = elapsed;

        if (!reducedMotion) {
          // Central crystal slow levitation & multi-layer counter-rotation for dynamic jewel sparkle
          const hoverY = crystalY + Math.sin(elapsed * 1.35) * 0.08;
          crystalGroup.position.y = hoverY;
          crystalMesh.rotation.y = elapsed * 0.28;
          crystalMesh.rotation.x = Math.sin(elapsed * 0.55) * 0.09;

          prismLatticeMesh.rotation.y = -elapsed * 0.36;
          prismLatticeMesh.rotation.x = Math.cos(elapsed * 0.48) * 0.12;
          innerCoreMesh.rotation.y = -elapsed * 0.56;
          innerCoreMesh.rotation.z = elapsed * 0.26;
          refractiveHeart.rotation.y = -elapsed * 0.56;
          refractiveHeart.rotation.x = elapsed * 0.34;

          crystalSparkles.rotation.y = elapsed * 0.16;
          crystalSparkles.rotation.x = Math.sin(elapsed * 0.35) * 0.12;
          orbitHalo.rotation.z = elapsed * 0.42;
          orbitHalo2.rotation.z = -elapsed * 0.34;

          // Precision counter-rotating overhead optical iris rings & central pedestal reactor turbine
          emitterIrisOuter.rotation.y = elapsed * (burstActive ? 1.1 : 0.35);
          emitterIrisInner.rotation.y = -elapsed * (burstActive ? 1.6 : 0.52);
          pedTurbineRing.rotation.y = elapsed * (burstActive ? 0.95 : 0.28);
          pedCausticCore.rotation.z = -elapsed * 0.45;

          // Keep apex impact flare locked onto levitating crystal peak
          apexFlare.position.y = hoverY + 1.1;

          // Descending white photon sprites gliding inside volumetric laser
          for (const wp of whitePhotons) {
            const speed = burstActive ? 0.92 : 0.44;
            const t = (((wp.phase + elapsed * speed) % 1.0) + 1.0) % 1.0;
            wp.sprite.position.set(0, beamTopY - t * beamLen, 0);
            wp.sprite.visible = burstActive || t < 0.88;
            const s = burstActive ? 0.24 : 0.17;
            wp.sprite.scale.set(s, s * 1.5, 1);
          }

          // Smooth real-time articulated robotic arm kinematics (turret yaw, shoulder/elbow flex, wrist spin, claw grip)
          const armPace = burstActive ? 1.55 : 1.0;
          for (const arm of roboticArms) {
            const t = elapsed * arm.cfg.speed * armPace + arm.cfg.phase;
            arm.turretYaw.rotation.y = arm.cfg.baseYaw + Math.sin(t * 0.62) * 0.24;
            arm.shoulderPitch.rotation.x =
              arm.cfg.baseShoulder +
              Math.sin(t * 0.85) * 0.16 +
              (burstActive ? 0.08 : 0);
            arm.elbowPitch.rotation.x =
              arm.cfg.baseElbow +
              Math.cos(t * 1.08) * 0.22 +
              Math.sin(t * 2.15) * 0.05;
            arm.wristRoll.rotation.y = Math.sin(t * 1.45) * 0.75;
            const gripAngle = 0.08 + (0.5 + 0.5 * Math.sin(t * 1.9)) * 0.28;
            for (const jp of arm.jawPivots) {
              jp.rotation.x = gripAngle;
            }
            arm.sensorMat.opacity = burstActive
              ? 0.95
              : 0.55 + 0.35 * Math.sin(t * 3.0);
          }

          // Gentle cylindrical plasma flow inside rear glowing blue coolant containment tubes
          coolantTubeCores.forEach((cMat, idx) => {
            cMat.uniforms.uTime.value = elapsed + idx * 1.4;
            cMat.uniforms.uBoost.value = burstActive ? 1.0 : 0.78;
          });

          // Perimeter floor diagnostic scanner droids gently sweeping room perimeter
          for (const droid of perimeterDroids) {
            droid.headPivot.rotation.y = Math.sin(elapsed * 0.72 + droid.phase) * 0.48;
            droid.headPivot.rotation.x = Math.sin(elapsed * 1.15 + droid.phase) * 0.08;
            droid.eyeMat.opacity = burstActive ? 1.0 : 0.68 + 0.26 * Math.sin(elapsed * 3.2 + droid.phase);
          }

          for (const mixer of mixers) {
            mixer.update(dt);
          }
        }

        // Dynamic Volumetric White Input Laser, Nozzle Emission Flare & Crystal Apex Flare intensity
        whiteCoreMat.uniforms.uIntensity.value = burstActive ? 0.94 : 0.68;
        whiteHaloMat.uniforms.uIntensity.value = burstActive ? 0.38 : 0.22;
        nozzleFlareMat.opacity = burstActive ? 0.98 : 0.84;
        const nozzleScale = burstActive
          ? 1.38 + Math.sin(elapsed * 12.0) * 0.12
          : 1.02 + Math.sin(elapsed * 2.8) * 0.08;
        nozzleFlare.scale.set(nozzleScale, nozzleScale, 1);
        emitterRingMat.opacity = burstActive ? 1.0 : 0.78;
        apexFlareMat.opacity = burstActive ? 0.86 : 0.65;
        const flareScale = burstActive
          ? 1.05 + Math.sin(elapsed * 14.0) * 0.1
          : 0.78 + Math.sin(elapsed * 3.2) * 0.06;
        apexFlare.scale.set(flareScale, flareScale, 1);
        corePointLight.intensity = burstActive ? 3.6 : 2.5;
        refractiveHeartMat.emissiveIntensity = burstActive ? 1.85 : 1.32;

        // Per-station beam energy, pulses & hologram scientist idle animation
        for (let i = 0; i < stationRecords.length; i++) {
          const rec = stationRecords[i];
          const isAct = liveActiveSet.has(rec.agent.id);
          const isHigh = isAct && burstActive;
          const isSel = selectedAgentId === rec.agent.id;

          rec.padRingMat.opacity = isHigh ? 0.88 : isAct ? 0.72 : 0.22;
          rec.conduitMat.opacity = isHigh ? 0.76 : isAct ? 0.42 : 0.12;
          rec.stationLight.intensity = isHigh ? 3.2 : isAct ? 2.25 : 0.8;
          rec.screenMat.opacity = isAct ? 0.8 : 0.36;
          rec.wingLeftMat.opacity = isAct ? 0.72 : 0.28;
          rec.wingRightMat.opacity = isAct ? 0.72 : 0.28;
          rec.beamCoreMat.opacity = isHigh ? 0.68 : isAct ? 0.44 : 0.08;
          rec.beamGlowMat.opacity = isHigh ? 0.46 : isAct ? 0.28 : 0.05;
          if (rec.exitFlareMat) {
            rec.exitFlareMat.opacity = isHigh ? 0.92 : isAct ? 0.68 : 0.18;
          }

          // Real-time audio-reactive speech level sampled once per frame for whichever character (Bot or Dr.) is speaking
          if (i === 0) {
            if (companionIsSpeaking && botAnalyser && botAudioData) {
              botAnalyser.getByteTimeDomainData(botAudioData);
              let sumSq = 0;
              for (let k = 0; k < botAudioData.length; k++) {
                const v = (botAudioData[k] - 128) / 128;
                sumSq += v * v;
              }
              const rms = Math.min(1.0, Math.sqrt(sumSq / botAudioData.length) * 3.8);
              botVoiceLevel += (rms - botVoiceLevel) * Math.min(1, dt * 16);
            } else {
              botVoiceLevel *= Math.max(0, 1 - dt * 10);
            }
          }

          // Update articulated sci-fi lab-coat scientist idle & live audio-reactive gesturing animation
          const isDocSpeaking =
            companionIsSpeaking &&
            (speakingTargetId === rec.agent.id || speakingTargetId === `profile:${rec.agent.id}`);
          const hf = rec.holoFallback;
          hf.holoMat.uniforms.uTime.value = elapsed + i * 0.7;
          hf.holoMat.uniforms.uBoost.value = isDocSpeaking
            ? 1.35 + botVoiceLevel * 0.45
            : isHigh
              ? 1.48
              : isAct
                ? 1.18
                : 0.82;
          if (!reducedMotion && hf.group.visible) {
            const breathe = Math.sin(elapsed * 2.1 + i * 1.1) * 0.016 + (isDocSpeaking ? botVoiceLevel * 0.04 : 0);
            hf.torsoGroup.position.y = 0.72 + breathe;
            hf.headGroup.rotation.y = Math.sin(elapsed * (isDocSpeaking ? 2.4 : 0.95) + i * 1.7) * (isDocSpeaking ? 0.14 : 0.22);
            hf.headGroup.rotation.x = Math.sin(elapsed * 1.4 + i) * 0.06 - (isDocSpeaking ? botVoiceLevel * 0.12 : 0);
            const pace = isDocSpeaking ? 1.85 : isHigh ? 1.65 : 1.0;
            const talkAmp = isDocSpeaking ? 0.12 + botVoiceLevel * 0.14 : 0.07;
            hf.leftArm.shoulderPivot.rotation.x = hf.leftArm.baseShoulderX + Math.sin(elapsed * 2.8 * pace + i) * talkAmp;
            hf.leftArm.elbowPivot.rotation.x = hf.leftArm.baseElbowX + Math.cos(elapsed * 3.4 * pace + i) * (talkAmp * 1.2);
            hf.rightArm.shoulderPivot.rotation.x = hf.rightArm.baseShoulderX + Math.cos(elapsed * 2.4 * pace + i * 1.3) * (hf.isHoloGesturePose || isDocSpeaking ? talkAmp * 1.4 : 0.07);
            hf.rightArm.elbowPivot.rotation.x = hf.rightArm.baseElbowX + Math.sin(elapsed * 3.1 * pace + i) * (talkAmp * 1.2);
          }

          // Animate role-specific floating 3D hologram artifact (calibrated opacity for crisp sharp wireframe lines)
          if (rec.roleArtifact) {
            rec.roleArtifact.glassMat.opacity = isHigh ? 0.34 : isAct ? 0.22 : 0.1;
            rec.roleArtifact.wireMat.opacity = isHigh ? 0.78 : isAct ? 0.56 : 0.22;
            if (!reducedMotion) {
              rec.roleArtifact.group.position.y = 1.62 + Math.sin(elapsed * 2.2 + i * 0.9) * 0.065;
              rec.roleArtifact.group.rotation.y = elapsed * (isHigh ? 1.05 : 0.48) + i * 0.8;
            }
          }

          // Stream energy pulses along connecting TubeGeometry curves
          for (const pulse of rec.pulses) {
            pulse.mesh.visible = isAct && (isHigh || isSel || pulse.offset === 0);
            if (pulse.mesh.visible && !reducedMotion) {
              const speed = isHigh ? 0.72 : 0.28;
              const u = Math.min(0.9999, Math.max(0, (((pulse.offset + elapsed * speed) % 1.0) + 1.0) % 1.0));
              rec.beamCurve.getPointAt(u, tmpPoint);
              pulse.mesh.position.copy(tmpPoint);
              pulse.mesh.scale.setScalar(isHigh ? 1.25 : 0.8);
            }
          }
        }

        // Autonomous Walking Companion Robot (pixellabs-companion.glb): Waypoint Patrol, Station Inspection & Interactive Talking Kinematics
        const lerpAngle = (curr, target, alpha) => {
          let diff = ((target - curr + Math.PI) % (Math.PI * 2)) - Math.PI;
          if (diff < -Math.PI) diff += Math.PI * 2;
          return curr + diff * alpha;
        };

        const isBotChatting = companionChatOpen || companionManualPaused;
        const isBotTalking =
          (activeChatTarget === "bot" && companionIsThinking) ||
          (companionIsSpeaking && speakingTargetId === "bot") ||
          (activeChatTarget === "bot" && nowMs < companionSpeakUntilMs);
        const isBotGreeting = nowMs < companionGreetUntilMs;
        companionBadgeBtn.classList.toggle("is-chatting", isBotChatting);

        if (!reducedMotion) {
          if (isBotChatting) {
            // Stop walking and smoothly turn face (+Z) straight toward the user's camera!
            const faceCamYaw = Math.atan2(
              camera.position.x - companionRoot.position.x,
              camera.position.z - companionRoot.position.z
            );
            companionYaw = lerpAngle(companionYaw, faceCamYaw, 1 - Math.exp(-7.5 * dt));
            companionRoot.rotation.y = companionYaw;

            // Lively greeting hop / real-time audio-reactive talking bob / gentle idle breathing
            let hopY = 0;
            if (isBotGreeting) {
              const p = Math.max(0, (companionGreetUntilMs - nowMs) / 900);
              hopY = Math.sin(p * Math.PI) * 0.22;
            }
            const audioKick = speakingTargetId === "bot" ? botVoiceLevel * 0.095 : 0;
            const talkBob = isBotTalking
              ? audioKick + Math.abs(Math.sin(elapsed * 7.5)) * 0.025
              : Math.sin(elapsed * 2.6) * 0.018;
            companionBodyPivot.position.y = hopY + talkBob;
            companionBodyPivot.rotation.z = isBotTalking
              ? Math.sin(elapsed * 5.2) * (0.03 + (speakingTargetId === "bot" ? botVoiceLevel : 0.25) * 0.065)
              : Math.sin(elapsed * 1.4) * 0.02;
            companionBodyPivot.rotation.x = isBotTalking
              ? -0.03 - (speakingTargetId === "bot" ? botVoiceLevel : 0.2) * 0.06
              : 0;
            companionBodyPivot.rotation.y = isBotTalking
              ? Math.sin(elapsed * 3.8) * (0.04 + (speakingTargetId === "bot" ? botVoiceLevel : 0.2) * 0.09)
              : 0;
          } else {
            // Patrol smoothly around the unobstructed circular promenade (r = 8.45) with brief curious station stops
            if (companionPauseTimer > 0) {
              companionPauseTimer = Math.max(0, companionPauseTimer - dt);
              companionYaw = lerpAngle(companionYaw, companionInspectYaw, 1 - Math.exp(-4.5 * dt));
              companionRoot.rotation.y = companionYaw;
              companionBodyPivot.position.y = Math.sin(elapsed * 2.8) * 0.022;
              companionBodyPivot.rotation.z = Math.sin(elapsed * 1.9) * 0.055; // curious tilted head inspection
              companionBodyPivot.rotation.x = 0.02;
              companionBodyPivot.rotation.y = Math.sin(elapsed * 1.6) * 0.14;
            } else {
              const angularSpeed = 0.135; // ~1.14 m/s cheerful robot stride along circular promenade
              patrolAngle -= angularSpeed * dt;
              const nx = Math.cos(patrolAngle) * PATROL_RADIUS;
              const nz = Math.sin(patrolAngle) * PATROL_RADIUS;
              const dx = nx - companionRoot.position.x;
              const dz = nz - companionRoot.position.z;
              companionRoot.position.set(nx, 0, nz);

              if (dx * dx + dz * dz > 1e-8) {
                const walkHeading = Math.atan2(dx, dz);
                companionYaw = lerpAngle(companionYaw, walkHeading, 1 - Math.exp(-6.0 * dt));
                companionRoot.rotation.y = companionYaw;
              }

              // Procedural Pixar-style walking gait cycle (rhythmic double-step bounce + playful waddle roll + forward lean)
              companionWalkPhase += dt * 7.4;
              const currentStepIdx = Math.floor(companionWalkPhase / Math.PI);
              if (currentStepIdx !== companionLastStepIndex) {
                companionLastStepIndex = currentStepIdx;
                if (soundEnabled && audioCtx?.state === "running") {
                  playBotSfx("step");
                }
              }
              companionBodyPivot.position.y = Math.abs(Math.sin(companionWalkPhase)) * 0.085;
              companionBodyPivot.rotation.z = Math.sin(companionWalkPhase) * 0.072;
              companionBodyPivot.rotation.x = 0.065 + Math.abs(Math.cos(companionWalkPhase)) * 0.028;
              companionBodyPivot.rotation.y = Math.sin(companionWalkPhase) * 0.065;

              // Periodically pause briefly near a station to inspect it curiously
              companionPatrolCooldown -= dt;
              if (companionPatrolCooldown <= 0) {
                companionPauseTimer = 2.4;
                companionPatrolCooldown = 9.5;
                // Turn inward toward the nearest station / central crystal to inspect
                companionInspectYaw = Math.atan2(-nx, -nz);
              }
            }
          }

          // Pulsing floor locator ring under the walking robot
          companionRingMat.opacity = isBotTalking
            ? 0.92
            : isBotChatting
              ? 0.82
              : 0.56 + 0.18 * Math.sin(elapsed * 3.8);
          companionInnerRingMat.opacity = isBotTalking ? 0.95 : 0.48 + 0.2 * Math.cos(elapsed * 4.5);
          companionFloorRing.rotation.z = elapsed * (isBotTalking ? 1.8 : 0.65);
        }

        // Smooth camera interpolation toward selected station close-up, companion robot chat, or overview
        if (camTransition && camTransition.active) {
          const lerpAlpha = 1 - Math.exp(-6.5 * dt);
          camera.position.lerp(desiredCamPos, lerpAlpha);
          controls.target.lerp(desiredTarget, lerpAlpha);
          if (
            camera.position.distanceTo(desiredCamPos) < 0.03 &&
            controls.target.distanceTo(desiredTarget) < 0.03
          ) {
            camera.position.copy(desiredCamPos);
            controls.target.copy(desiredTarget);
            const finishedMode = camTransition.mode;
            camTransition = null;
            controls.minDistance = finishedMode === "overview" ? 5.5 : 2.2;
            controls.maxDistance = finishedMode === "overview" ? 15.5 : 13.5;
          }
        }

        controls.update();

        // Safety interior-bounds clamp: guarantee camera NEVER exits the LAB_RADIUS=22 / LAB_HEIGHT=13 chamber
        const horizDist = Math.hypot(camera.position.x, camera.position.z);
        const maxSafeR = LAB_RADIUS - 3.2;
        if (horizDist > maxSafeR) {
          const clampScale = maxSafeR / horizDist;
          camera.position.x *= clampScale;
          camera.position.z *= clampScale;
        }
        camera.position.y = Math.min(LAB_HEIGHT - 1.0, Math.max(0.65, camera.position.y));

        composer.render();
        labelRenderer.render(scene, camera);

        rafId = requestAnimationFrame(animate);
      }

      function onVisibilityChange() {
        isHidden = document.hidden;
        if (!isHidden && !rafId && !disposed) {
          lastMs = performance.now();
          rafId = requestAnimationFrame(animate);
        }
      }

      function onMqChange(e) {
        reducedMotion = e.matches;
      }

      document.addEventListener("visibilitychange", onVisibilityChange);
      mq.addEventListener?.("change", onMqChange);
      rafId = requestAnimationFrame(animate);

      disposeSceneFn = () => {
        if (rafId) cancelAnimationFrame(rafId);
        glbAbortController.abort();
        resizeObserver.disconnect();
        document.removeEventListener("visibilitychange", onVisibilityChange);
        mq.removeEventListener?.("change", onMqChange);
        controls.removeEventListener("start", onControlsStart);
        renderer.domElement.removeEventListener("pointerdown", onPointerDown);
        renderer.domElement.removeEventListener("pointerup", onPointerUp);
        renderer.domElement.removeEventListener("webglcontextlost", onWebglContextLost);
        renderer.domElement.removeEventListener("webglcontextrestored", onWebglContextRestored);

        for (const rec of stationRecords) {
          rec.labelWrap.remove();
        }
        companionLabelWrap.remove();
        if (labelRenderer.domElement.parentNode) {
          labelRenderer.domElement.parentNode.removeChild(labelRenderer.domElement);
        }

        disposeObject3D(scene);

        envRT.dispose();
        controls.dispose();
        bloomPass.dispose?.();
        composer.dispose?.();
        renderer.dispose();
      };
    }

    initLab3D().catch((err) => {
      webglError = err?.message || "ไม่สามารถเริ่มต้น WebGL 3D Lab ได้";
    });

    return () => {
      disposed = true;
      disposeSceneFn?.();
      disposeSceneFn = null;
    };
  });

  onDestroy(() => {
    isDestroyed = true;
    clearWalkAutoCloseTimer();
    abortCompanionRequest(null);
    if (companionSpeechTimer) {
      clearTimeout(companionSpeechTimer);
      companionSpeechTimer = null;
    }
    if (stationSpeechTimer) {
      clearTimeout(stationSpeechTimer);
      stationSpeechTimer = null;
    }
    stopBotSpeech();
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.removeEventListener?.("voiceschanged", pickBestBotVoice);
    }
    try { botAnalyser?.disconnect(); } catch {}
    try { botMasterOut?.disconnect(); } catch {}
    botAnalyser = null;
    botMasterOut = null;
    botAudioData = null;
    if (audioCtx) {
      audioCtx.close?.().catch(() => {});
      audioCtx = null;
    }
    disposeSceneFn?.();
    disposeSceneFn = null;
  });
</script>

<svelte:window on:keydown={handleKeydown} />

<div
  bind:this={rootEl}
  class="lab-3d-root"
  class:is-fullscreen={isFullscreen}
  class:command-blazing={isFiring || isLoading}
  role="region"
  aria-label="3D Sci-Fi Circular Prism Lab"
>
  <canvas bind:this={canvasEl} class="lab-3d-canvas"></canvas>
  <div bind:this={labelMountEl} class="lab-3d-labels"></div>

  {#if webglError}
    <div class="lab-3d-fallback">
      <p>⚠️ {webglError}</p>
    </div>
  {/if}

  <!-- Top-Left Compact Live Input Conduit Pill -->
  <div class="lab-hud-top-left">
    <div class="white-conduit-pill" class:active={isFiring || isLoading}>
      <span class="conduit-dot"></span>
      <span>WHITE BEAM • <strong>{inputSourceLabel}</strong></span>
    </div>
    {#if commandSummary && isFullscreen}
      <div class="fs-summary-pill">{commandSummary}</div>
    {/if}
  </div>

  <!-- Top-Right View Controls (Sound Toggle + Find Companion Bot + Reset Overview + Fullscreen Toggle) -->
  <div class="lab-hud-top-right">
    <button
      type="button"
      class="lab-hud-btn is-sound"
      class:is-sound-on={soundEnabled}
      aria-pressed={soundEnabled}
      on:click={handleToggleSound}
      title={soundEnabled ? "ปิดเสียงห้องแล็บและเสียงพูด Spectra Bot" : "เปิดเสียงห้องแล็บและเสียงพูด Spectra Bot"}
    >
      {#if soundEnabled}
        <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
          <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"></polygon>
          <path d="M15.54 8.46a5 5 0 0 1 0 7.07"></path>
          <path d="M19.07 4.93a10 10 0 0 1 0 14.14"></path>
        </svg>
        <span>เสียง: เปิด</span>
      {:else}
        <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
          <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"></polygon>
          <line x1="23" y1="9" x2="17" y2="15"></line>
          <line x1="17" y1="9" x2="23" y2="15"></line>
        </svg>
        <span>เสียง: ปิด</span>
      {/if}
    </button>

    <button
      type="button"
      class="lab-hud-btn is-bot"
      class:is-active={companionChatOpen}
      on:click={openCompanionChat}
      title="ซูมไปคุยกับหุ่นยนต์ Spectra Bot ที่กำลังเดินในห้องแล็บ"
    >
      <span class="hud-bot-dot" aria-hidden="true"></span>
      <span>คุยกับ Bot</span>
    </button>

    <button
      type="button"
      class="lab-hud-btn"
      on:click={handleResetView}
      title="รีเซ็ตมุมมองรวมห้องแล็บ"
    >
      <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
        <path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"></path>
        <path d="M3 3v5h5"></path>
      </svg>
      <span>มุมมองรวม</span>
    </button>

    <button
      type="button"
      class="lab-hud-btn is-accent"
      on:click={toggleFullscreen}
      title={isFullscreen ? "ออกจากโหมดเต็มจอ (ESC)" : "ขยายห้องแล็บเต็มจอ"}
    >
      {#if isFullscreen}
        <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
          <path d="M8 3v3a2 2 0 0 1-2 2H3"></path>
          <path d="M21 8h-3a2 2 0 0 1-2-2V3"></path>
          <path d="M3 16h3a2 2 0 0 1 2 2v3"></path>
          <path d="M16 21v-3a2 2 0 0 1 2-2h3"></path>
        </svg>
        <span>ออกจากเต็มจอ</span>
      {:else}
        <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
          <path d="M15 3h6v6"></path>
          <path d="M9 21H3v-6"></path>
          <path d="M21 3l-7 7"></path>
          <path d="M3 21l7-7"></path>
        </svg>
        <span>ขยายเต็มจอ</span>
      {/if}
    </button>
  </div>

  <!-- Compact Scientist Station Focus Card (Shown when clicking any of the 8 Doctors, hidden while chatting directly with them) -->
  {#if selectedAgent && !activeChatTarget}
    <div
      class="station-focus-card"
      style="--st-accent: {selectedAgent.color}; --st-light: {selectedAgent.colorLight};"
      role="dialog"
      aria-label="แผงควบคุมสถานี {selectedAgent.doctorName || selectedAgent.name}"
    >
      <div class="focus-card-header">
        <span class="focus-wave">{selectedAgent.badgeCode || "SPEC"} • {selectedAgent.wavelength}</span>
        <button
          type="button"
          class="focus-close-btn"
          aria-label="ปิดแผงสถานีและกลับมุมมองรวม"
          on:click={handleResetView}
        >
          ✕
        </button>
      </div>

      <div class="focus-doctor-row">
        {#if selectedAgent.portraitUrl}
          <img
            src={selectedAgent.portraitUrl}
            alt={selectedAgent.doctorName || selectedAgent.name}
            class="focus-portrait-thumb"
          />
        {/if}
        <div class="focus-doctor-meta">
          <h4 class="focus-title">{selectedAgent.doctorName || selectedAgent.name}</h4>
          <span class="focus-role-tag">{selectedAgent.name}</span>
          <p class="focus-desc">{selectedAgent.roleDesc}</p>
        </div>
      </div>

      <div class="focus-actions-grid">
        <button
          type="button"
          class="btn-focus-view"
          on:click={() => openProfileCard(selectedAgent)}
          title="ดูนามบัตร รูป 2 นิ้ว และฟังเสียงแนะนำตัว"
        >
          🪪 View นามบัตร
        </button>
        <button
          type="button"
          class="btn-focus-chat"
          on:click={() => openAgentChat(selectedAgent)}
          title="เปิดแชทพูดคุยกับ {selectedAgent.doctorName || selectedAgent.name}"
        >
          💬 คุยกับ {selectedAgent.doctorShort || "Agent"}
        </button>
        <button
          type="button"
          class="btn-focus-dispatch"
          on:click={handleCardDispatch}
          disabled={isLoading}
        >
          ⚡ สั่งงาน Agent
        </button>
        {#if isMenuAllowedForUser(selectedAgent.view, $authAllowedMenus, $authRole)}
          <button
            type="button"
            class="btn-focus-module"
            on:click={handleCardOpenModule}
          >
            เปิดโมดูล ↗
          </button>
        {/if}
      </div>
    </div>
  {/if}

  <!-- Holographic Scientist Profile ID Card Modal (นามบัตรนักวิทยาศาสตร์ + รูป 2 นิ้ว + ปุ่มกดฟังเสียงแนะนำตัว) -->
  {#if profileCardAgent}
    {@const isIntroSpeaking = companionIsSpeaking && speakingTargetId === `profile:${profileCardAgent.id}`}
    <div
      class="scientist-id-backdrop"
      role="presentation"
      on:click|self={closeProfileCard}
    >
      <div
        class="scientist-id-card"
        style="--st-accent: {profileCardAgent.color}; --st-light: {profileCardAgent.colorLight};"
        role="dialog"
        aria-modal="true"
        aria-label="นามบัตรนักวิทยาศาสตร์ {profileCardAgent.doctorName}"
      >
        <div class="id-card-top-strip">
          <div class="id-brand-left">
            <span class="id-dot"></span>
            <span class="id-org">SPECTRA QA LAB • OFFICIAL SCIENTIST ID</span>
          </div>
          <div class="id-brand-right">
            <span class="id-code">{profileCardAgent.badgeCode || "SPEC"}</span>
            <button
              type="button"
              class="focus-close-btn"
              aria-label="ปิดนามบัตร"
              on:click={closeProfileCard}
            >
              ✕
            </button>
          </div>
        </div>

        <div class="id-card-body">
          <!-- Classic 2-Inch Portrait Frame (4:5 ratio) -->
          <div class="id-photo-col">
            <div class="id-photo-frame">
              <img
                src={profileCardAgent.portraitUrl}
                alt="รูป 2 นิ้ว {profileCardAgent.doctorName}"
                class="id-photo-img"
              />
              <span class="id-photo-corner tl"></span>
              <span class="id-photo-corner tr"></span>
              <span class="id-photo-corner bl"></span>
              <span class="id-photo-corner br"></span>
            </div>
            <div class="id-verified-chip">
              <span>✓ VERIFIED • {profileCardAgent.wavelength}</span>
            </div>
          </div>

          <!-- Detailed Scientist Profile -->
          <div class="id-info-col">
            <h3 class="id-thai-name">{profileCardAgent.doctorName}</h3>
            <p class="id-en-name">{profileCardAgent.doctorEn || profileCardAgent.name}</p>
            <div class="id-role-pill">
              <span>{profileCardAgent.name}</span>
              {#if profileCardAgent.titleRole}
                <span class="id-role-sep">•</span>
                <span>{profileCardAgent.titleRole}</span>
              {/if}
            </div>

            <div class="id-meta-chips">
              <span class="id-meta-chip">
                {profileCardAgent.gender === "female" ? "เพศหญิง" : "เพศชาย"}
              </span>
              {#if profileCardAgent.age}
                <span class="id-meta-chip">อายุ {profileCardAgent.age} ปี</span>
              {/if}
              <span class="id-meta-chip is-online">● ประจำสถานี</span>
            </div>

            <div class="id-section">
              <span class="id-section-lbl">บุคลิกและลักษณะเฉพาะ (Profile)</span>
              <p class="id-appearance-text">{profileCardAgent.appearance}</p>
            </div>

            <div class="id-section">
              <span class="id-section-lbl">บทบาทและความเชี่ยวชาญ (Expertise)</span>
              <p class="id-role-desc">{profileCardAgent.roleDesc}</p>
              {#if profileCardAgent.expertise?.length}
                <div class="id-expertise-list">
                  {#each profileCardAgent.expertise as skill}
                    <span class="id-skill-tag">{skill}</span>
                  {/each}
                </div>
              {/if}
            </div>
          </div>
        </div>

        <div class="id-card-footer">
          <button
            type="button"
            class="btn-id-voice"
            class:is-speaking={isIntroSpeaking}
            on:click={() => toggleProfileIntroVoice(profileCardAgent)}
          >
            {#if isIntroSpeaking}
              <span class="bot-voice-wave" aria-hidden="true"><span></span><span></span><span></span></span>
              <span>⏹ หยุดเสียงแนะนำตัว</span>
            {:else}
              <span>🔊 ฟังเสียงแนะนำตัว</span>
            {/if}
          </button>

          <button
            type="button"
            class="btn-id-chat"
            on:click={() => openAgentChat(profileCardAgent)}
          >
            💬 พูดคุยกับ {profileCardAgent.doctorShort}
          </button>
        </div>
      </div>
    </div>
  {/if}

  <!-- Unified Interactive Voice Chat Drawer (Works seamlessly for BOTH Spectra Bot AND all 8 Dr. Scientists!) -->
  {#if activeChatTarget}
    {@const isBotMode = activeChatTarget === "bot"}
    {@const chatAccent = isBotMode ? "#f59e0b" : (activeChatAgent?.color || "#38bdf8")}
    {@const chatTitle = isBotMode ? "Spectra Bot" : (activeChatAgent?.doctorName || activeChatAgent?.name)}
    {@const chatPlaceholder = isBotMode ? "พิมพ์คุยกับ Spectra Bot ที่นี่..." : `พิมพ์คุยกับ ${activeChatAgent?.doctorShort || "นักวิทยาศาสตร์"} ที่นี่...`}
    <div
      class="companion-chat-drawer"
      class:is-doctor={!isBotMode}
      style="--chat-accent: {chatAccent};"
      role="dialog"
      aria-label="พูดคุยกับ {chatTitle}"
    >
      <div class="companion-chat-header">
        <div class="companion-id">
          {#if !isBotMode && activeChatAgent?.portraitUrl}
            <img
              src={activeChatAgent.portraitUrl}
              alt={chatTitle}
              class="companion-doctor-avatar"
            />
          {:else}
            <span class="companion-avatar-badge" aria-hidden="true">🤖</span>
          {/if}
          <div class="companion-id-text">
            <h4 class="companion-name">{chatTitle}</h4>
            <span class="companion-sub">
              {#if companionIsThinking}
                กำลังวิเคราะห์คำตอบ...
              {:else if companionIsSpeaking && speakingTargetId === activeChatTarget}
                <span class="bot-voice-wave" aria-hidden="true"><span></span><span></span><span></span></span>
                กำลังพูดออกเสียง...
              {:else if isBotMode}
                3D LAB COMPANION • {soundEnabled ? "VOICE ON" : "MUTED"}
              {:else}
                {activeChatAgent?.shortName} • {soundEnabled ? "VOICE ON" : "MUTED"}
              {/if}
            </span>
          </div>
        </div>

        <div class="companion-header-actions">
          {#if !isBotMode && activeChatAgent}
            <button
              type="button"
              class="companion-walk-btn is-id-btn"
              on:click={() => openProfileCard(activeChatAgent)}
              title="เปิดดูนามบัตรและประวัติ {activeChatAgent.doctorName}"
            >
              🪪 View
            </button>
          {/if}
          <button
            type="button"
            class="companion-sound-btn"
            class:is-on={soundEnabled}
            aria-pressed={soundEnabled}
            on:click={handleToggleSound}
            title={soundEnabled ? "ปิดเสียงพูด" : "เปิดเสียงพูด"}
            aria-label={soundEnabled ? "ปิดเสียงพูด" : "เปิดเสียงพูด"}
          >
            {#if soundEnabled}
              <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"></polygon>
                <path d="M15.54 8.46a5 5 0 0 1 0 7.07"></path>
              </svg>
            {:else}
              <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"></polygon>
                <line x1="23" y1="9" x2="17" y2="15"></line>
                <line x1="17" y1="9" x2="23" y2="15"></line>
              </svg>
            {/if}
          </button>
          {#if isBotMode}
            <button
              type="button"
              class="companion-walk-btn"
              on:click={() => closeActiveChat(true)}
              title="ปิดแชทและให้หุ่นเดินลาดตระเวนต่อ"
            >
              เดินต่อ 🚶
            </button>
          {/if}
          <button
            type="button"
            class="focus-close-btn"
            aria-label="ปิดกล่องแชท"
            on:click={() => closeActiveChat(isBotMode)}
          >
            ✕
          </button>
        </div>
      </div>

      <div bind:this={companionChatScrollEl} class="companion-chat-body">
        {#each activeChatMessages as msg, msgIdx}
          <div class="companion-msg" class:is-user={msg.role === "user"}>
            <div class="companion-msg-bubble">
              {@html renderBotMarkdown(msg.text)}
              {#if msg.fallbackNotice}
                <div class="companion-fallback-note" role="status">⚠️ {msg.fallbackNotice}</div>
              {/if}
            </div>
            <div class="companion-msg-meta">
              <span class="companion-msg-time">{msg.time}</span>
              {#if msg.role === "assistant"}
                <button
                  type="button"
                  class="companion-speak-btn"
                  class:is-speaking={companionIsSpeaking && speakingMsgIndex === msgIdx && speakingTargetId === activeChatTarget}
                  on:click={() => replayMessageVoice(msg.text, msgIdx)}
                  title={companionIsSpeaking && speakingMsgIndex === msgIdx && speakingTargetId === activeChatTarget ? "หยุดพูด" : "ฟังเสียง"}
                >
                  {#if companionIsSpeaking && speakingMsgIndex === msgIdx && speakingTargetId === activeChatTarget}
                    ⏹ หยุดพูด
                  {:else}
                    🔊 ฟังเสียง
                  {/if}
                </button>
              {/if}
            </div>
          </div>
        {/each}
        {#if companionIsThinking}
          <div class="companion-msg">
            <div class="companion-msg-bubble is-typing">
              <span class="bot-typing-dots"><span></span><span></span><span></span></span>
            </div>
          </div>
        {/if}
      </div>

      <div class="companion-quick-row">
        {#each activeChatQuickPrompts as qp}
          <button
            type="button"
            class="companion-quick-chip"
            disabled={companionIsThinking}
            on:click={() => sendCompanionMessage(qp.text)}
          >
            {qp.label}
          </button>
        {/each}
      </div>

      <form
        class="companion-chat-form"
        on:submit|preventDefault={() => sendCompanionMessage()}
      >
        <input
          bind:this={companionInputEl}
          bind:value={companionChatInput}
          type="text"
          class="companion-chat-input"
          placeholder={chatPlaceholder}
          disabled={companionIsThinking}
          on:keydown={handleCompanionInputKeydown}
        />
        <button
          type="submit"
          class="companion-send-btn"
          disabled={companionIsThinking || !companionChatInput.trim()}
          aria-label="ส่งข้อความถึง {chatTitle}"
        >
          ส่ง
        </button>
      </form>
    </div>
  {/if}

  <!-- Orbit Gesture Hint (Split Mode when no station or chat is active) -->
  {#if !selectedAgent && !activeChatTarget && !profileCardAgent && !isFullscreen}
    <div class="lab-orbit-hint" aria-hidden="true">
      ลากเพื่อหมุน 360° • เลื่อนลูกกลิ้งเพื่อซูม • คลิกชื่อ ดร. เพื่อโฟกัส/ดูนามบัตร/พูดคุย • คลิก Spectra Bot เพื่อคุย
    </div>
  {/if}

  <!-- Translucent Fullscreen Bottom Control Overlay -->
  {#if isFullscreen}
    <div class="fullscreen-bottom-dock">
      <div class="fs-agent-pills">
        {#each agents as ag}
          {@const isAct = (activeAgentIds || []).includes(ag.id)}
          <button
            type="button"
            class="fs-agent-pill"
            class:is-active={isAct}
            class:is-selected={selectedAgentId === ag.id}
            style="--pill-accent: {ag.color};"
            on:click={() => selectStationById(ag.id, true)}
            title="{ag.doctorName} — {ag.name}"
          >
            <span class="fs-pill-dot"></span>
            <span>{ag.doctorShort || ag.shortName}</span>
          </button>
        {/each}
      </div>

      <button
        type="button"
        class="fs-fire-btn"
        on:click={handleSimulateAll}
      >
        ⚡ ยิงลำแสง {agents.length} สเปกตรัม
      </button>
    </div>
  {/if}
</div>

<style>
  .lab-3d-root {
    position: relative;
    width: 100%;
    height: 100%;
    min-height: 260px;
    border-radius: 14px;
    overflow: hidden;
    background: #05070e;
    border: 1px solid rgba(148, 180, 255, 0.14);
    box-shadow: inset 0 0 40px rgba(0, 0, 0, 0.72);
  }

  .lab-3d-root.command-blazing {
    border-color: rgba(186, 230, 253, 0.48);
  }

  .lab-3d-root.is-fullscreen {
    position: fixed;
    inset: 0;
    z-index: 9990;
    border-radius: 0;
    border: none;
    min-height: 100vh;
  }

  .lab-3d-canvas {
    display: block;
    width: 100%;
    height: 100%;
    cursor: grab;
    outline: none;
  }

  .lab-3d-canvas:active {
    cursor: grabbing;
  }

  .lab-3d-labels {
    position: absolute;
    inset: 0;
    pointer-events: none;
    z-index: 4;
  }

  .lab-3d-fallback {
    position: absolute;
    inset: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #fca5a5;
    background: rgba(5, 7, 14, 0.92);
    z-index: 10;
    font-size: 13px;
  }

  /* Floating CSS2D Station Badges */
  :global(.lab3d-station-badge) {
    pointer-events: auto;
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 3px 8px;
    border-radius: 999px;
    background: rgba(7, 11, 24, 0.8);
    border: 1px solid color-mix(in srgb, var(--st-color, #38bdf8) 55%, rgba(255, 255, 255, 0.15));
    color: #f8fafc;
    font-family: var(--font-en, "Outfit", sans-serif);
    font-size: 10.5px;
    font-weight: 600;
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.55);
    cursor: pointer;
    white-space: nowrap;
    transition: transform 0.2s ease, border-color 0.2s ease, background-color 0.2s ease;
  }

  :global(.lab3d-station-badge:hover),
  :global(.lab3d-station-badge.is-selected) {
    transform: translateY(-2px) scale(1.04);
    border-color: #ffffff;
    background: rgba(13, 21, 44, 0.92);
  }

  :global(.lab3d-station-badge.is-firing) {
    border-color: #ffffff;
    box-shadow: 0 0 14px color-mix(in srgb, var(--st-color, #38bdf8) 65%, #ffffff);
  }

  :global(.lab3d-dot) {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--st-color, #38bdf8);
    box-shadow: 0 0 8px var(--st-color, #38bdf8);
    flex-shrink: 0;
  }

  :global(.lab3d-state) {
    font-size: 9px;
    font-weight: 700;
    letter-spacing: 0.05em;
    padding: 1px 5px;
    border-radius: 4px;
    background: rgba(255, 255, 255, 0.08);
    color: #cbd5e1;
  }

  :global(.lab3d-station-badge.is-active .lab3d-state) {
    background: color-mix(in srgb, var(--st-color, #38bdf8) 26%, transparent);
    color: #ffffff;
  }

  /* Top HUD Controls */
  .lab-hud-top-left {
    position: absolute;
    top: 12px;
    left: 12px;
    z-index: 8;
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    pointer-events: none;
  }

  .white-conduit-pill {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    padding: 5px 11px;
    border-radius: 999px;
    background: rgba(7, 11, 24, 0.78);
    border: 1px solid rgba(186, 230, 253, 0.3);
    color: #e2e8f0;
    font-family: var(--font-en, "Outfit", sans-serif);
    font-size: 11px;
    backdrop-filter: blur(10px);
  }

  .white-conduit-pill.active {
    border-color: #ffffff;
    color: #ffffff;
    background: rgba(255, 255, 255, 0.14);
  }

  .conduit-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #ffffff;
    box-shadow: 0 0 8px #ffffff;
  }

  .fs-summary-pill {
    padding: 5px 11px;
    border-radius: 999px;
    background: rgba(7, 11, 24, 0.78);
    border: 1px solid rgba(148, 180, 255, 0.2);
    color: #bae6fd;
    font-size: 11px;
    max-width: 420px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    backdrop-filter: blur(10px);
  }

  .lab-hud-top-right {
    position: absolute;
    top: 12px;
    right: 12px;
    z-index: 8;
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .lab-hud-btn {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    min-height: 34px;
    padding: 6px 12px;
    border-radius: 9px;
    background: rgba(7, 11, 24, 0.8);
    border: 1px solid rgba(148, 180, 255, 0.24);
    color: #e2e8f0;
    font-family: var(--font-th, "Prompt", sans-serif);
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    transition: border-color 0.2s ease, background-color 0.2s ease, transform 0.2s ease;
  }

  .lab-hud-btn:hover {
    border-color: #bae6fd;
    background: rgba(15, 23, 42, 0.94);
    color: #ffffff;
    transform: translateY(-1px);
  }

  .lab-hud-btn.is-accent {
    background: linear-gradient(135deg, rgba(30, 58, 138, 0.88), rgba(79, 70, 229, 0.88));
    border-color: rgba(165, 180, 252, 0.42);
    color: #ffffff;
  }

  /* Compact Station Focus Card (never clips inside split or fullscreen viewport) */
  .station-focus-card {
    position: absolute;
    left: 10px;
    bottom: 10px;
    z-index: 9;
    width: min(286px, calc(100% - 20px));
    padding: 10px 12px;
    border-radius: 12px;
    background: rgba(7, 11, 24, 0.88);
    border: 1px solid var(--st-accent, #38bdf8);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    box-shadow: 0 14px 32px rgba(0, 0, 0, 0.65);
  }

  .lab-3d-root.is-fullscreen .station-focus-card {
    left: 16px;
    bottom: 62px;
  }

  .focus-card-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 3px;
  }

  .focus-wave {
    font-family: var(--font-en, "Outfit", sans-serif);
    font-size: 9.5px;
    font-weight: 700;
    color: var(--st-light, #bae6fd);
    letter-spacing: 0.05em;
  }

  .focus-close-btn {
    width: 22px;
    height: 22px;
    border-radius: 6px;
    border: 1px solid rgba(255, 255, 255, 0.14);
    background: rgba(255, 255, 255, 0.06);
    color: #cbd5e1;
    font-size: 11px;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }

  .focus-close-btn:hover {
    color: #ffffff;
    background: rgba(255, 255, 255, 0.16);
  }

  .focus-title {
    margin: 0 0 3px 0;
    font-family: var(--font-en, "Outfit", sans-serif);
    font-size: 14px;
    font-weight: 700;
    color: #ffffff;
  }

  .focus-desc {
    margin: 0 0 9px 0;
    font-size: 11.5px;
    line-height: 1.4;
    color: #94a3b8;
  }

  .btn-focus-dispatch {
    flex: 1;
    min-height: 34px;
    padding: 6px 10px;
    border-radius: 8px;
    border: 1px solid var(--st-accent, #38bdf8);
    background: color-mix(in srgb, var(--st-accent, #38bdf8) 26%, rgba(15, 23, 42, 0.9));
    color: #ffffff;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    transition: background-color 0.2s ease, transform 0.2s ease;
  }

  .btn-focus-dispatch:hover:not(:disabled) {
    background: var(--st-accent, #38bdf8);
    color: #ffffff;
    transform: translateY(-1px);
  }

  .btn-focus-dispatch:disabled {
    opacity: 0.55;
    cursor: not-allowed;
  }

  .btn-focus-module {
    min-height: 34px;
    padding: 6px 10px;
    border-radius: 8px;
    border: 1px solid rgba(255, 255, 255, 0.16);
    background: rgba(255, 255, 255, 0.06);
    color: #e2e8f0;
    font-size: 11.5px;
    font-weight: 600;
    cursor: pointer;
  }

  .btn-focus-module:hover {
    background: rgba(255, 255, 255, 0.14);
    color: #ffffff;
  }

  .lab-orbit-hint {
    position: absolute;
    left: 50%;
    bottom: 6px;
    transform: translateX(-50%);
    z-index: 6;
    padding: 3px 10px;
    border-radius: 999px;
    background: rgba(5, 7, 14, 0.62);
    border: 1px solid rgba(148, 180, 255, 0.14);
    color: #94a3b8;
    font-size: 10.5px;
    white-space: nowrap;
    pointer-events: none;
  }

  /* Fullscreen Sleek Single-Row Translucent Bottom Bar (never obscures front 2 scientists) */
  .fullscreen-bottom-dock {
    position: absolute;
    left: 50%;
    bottom: 10px;
    transform: translateX(-50%);
    z-index: 10;
    max-width: calc(100vw - 24px);
    display: flex;
    align-items: center;
    flex-wrap: nowrap;
    justify-content: center;
    gap: 8px;
    padding: 6px 10px;
    border-radius: 13px;
    background: rgba(7, 11, 24, 0.78);
    border: 1px solid rgba(148, 180, 255, 0.22);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    box-shadow: 0 12px 28px rgba(0, 0, 0, 0.62);
    overflow-x: auto;
  }

  .fs-agent-pills {
    display: flex;
    align-items: center;
    flex-wrap: nowrap;
    justify-content: center;
    gap: 5px;
  }

  .fs-agent-pill {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    min-height: 28px;
    padding: 3px 8px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.14);
    color: #cbd5e1;
    font-family: var(--font-en, "Outfit", sans-serif);
    font-size: 10.5px;
    font-weight: 600;
    white-space: nowrap;
    cursor: pointer;
    transition: all 0.2s ease;
  }

  .fs-agent-pill.is-active {
    border-color: var(--pill-accent, #38bdf8);
    color: #f8fafc;
    background: color-mix(in srgb, var(--pill-accent, #38bdf8) 14%, transparent);
  }

  .fs-agent-pill.is-selected,
  .fs-agent-pill:hover {
    border-color: #ffffff;
    background: color-mix(in srgb, var(--pill-accent, #38bdf8) 26%, rgba(15, 23, 42, 0.9));
    color: #ffffff;
  }

  .fs-pill-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--pill-accent, #38bdf8);
    box-shadow: 0 0 8px var(--pill-accent, #38bdf8);
    flex-shrink: 0;
  }

  .fs-fire-btn {
    min-height: 28px;
    padding: 4px 11px;
    border-radius: 9px;
    border: 1px solid rgba(165, 180, 252, 0.5);
    background: linear-gradient(135deg, #1e3a8a, #4f46e5);
    color: #ffffff;
    font-size: 11px;
    font-weight: 700;
    white-space: nowrap;
    flex-shrink: 0;
    cursor: pointer;
    transition: transform 0.2s ease, border-color 0.2s ease;
  }

  .fs-fire-btn:hover {
    border-color: #ffffff;
    transform: translateY(-1px);
  }

  /* ── Walking 3D Companion Robot Badge, Live Speech Bubble & Interactive Chat Drawer ── */
  :global(.lab3d-bot-anchor) {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 6px;
    pointer-events: none;
  }

  :global(.lab3d-bot-speech) {
    max-width: 220px;
    padding: 6px 10px;
    border-radius: 11px;
    background: rgba(8, 13, 28, 0.92);
    border: 1px solid rgba(56, 189, 248, 0.55);
    color: #f0f9ff;
    font-family: var(--font-th, "Prompt", sans-serif);
    font-size: 10.5px;
    line-height: 1.38;
    text-align: center;
    box-shadow: 0 8px 22px rgba(0, 0, 0, 0.65);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    white-space: normal;
  }

  :global(.lab3d-bot-badge) {
    pointer-events: auto;
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 3px 9px;
    border-radius: 999px;
    background: rgba(12, 16, 30, 0.88);
    border: 1px solid rgba(245, 158, 11, 0.72);
    color: #fef3c7;
    font-family: var(--font-en, "Outfit", sans-serif);
    font-size: 10.5px;
    font-weight: 700;
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.62), 0 0 12px rgba(245, 158, 11, 0.25);
    cursor: pointer;
    white-space: nowrap;
    transition: transform 0.2s ease, border-color 0.2s ease, background-color 0.2s ease;
  }

  :global(.lab3d-bot-badge:hover),
  :global(.lab3d-bot-badge.is-chatting) {
    transform: translateY(-2px) scale(1.05);
    border-color: #38bdf8;
    background: rgba(15, 23, 44, 0.96);
    color: #ffffff;
  }

  :global(.lab3d-bot-dot) {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #fbbf24;
    box-shadow: 0 0 8px #fbbf24;
    flex-shrink: 0;
  }

  :global(.lab3d-bot-cta) {
    font-family: var(--font-th, "Prompt", sans-serif);
    font-size: 9.5px;
    font-weight: 700;
    padding: 1px 6px;
    border-radius: 999px;
    background: rgba(56, 189, 248, 0.22);
    color: #bae6fd;
  }

  .lab-hud-btn.is-sound {
    border-color: rgba(148, 163, 184, 0.28);
    color: #94a3b8;
  }

  .lab-hud-btn.is-sound.is-sound-on {
    border-color: rgba(56, 189, 248, 0.52);
    background: rgba(14, 116, 144, 0.28);
    color: #e0f2fe;
  }

  .lab-hud-btn.is-sound:hover {
    border-color: #7dd3fc;
    color: #ffffff;
  }

  .lab-hud-btn.is-bot {
    border-color: rgba(245, 158, 11, 0.45);
    color: #fef3c7;
  }

  .lab-hud-btn.is-bot:hover,
  .lab-hud-btn.is-bot.is-active {
    border-color: #fbbf24;
    background: rgba(245, 158, 11, 0.2);
    color: #ffffff;
  }

  .hud-bot-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #fbbf24;
    box-shadow: 0 0 8px #fbbf24;
    flex-shrink: 0;
  }

  .companion-chat-drawer {
    position: absolute;
    left: 12px;
    bottom: 12px;
    z-index: 12;
    width: min(392px, calc(100% - 24px));
    height: min(620px, calc(100% - 60px));
    max-height: calc(100% - 60px);
    display: flex;
    flex-direction: column;
    border-radius: 14px;
    background: rgba(7, 11, 24, 0.92);
    border: 1px solid rgba(245, 158, 11, 0.48);
    box-shadow: 0 18px 42px rgba(0, 0, 0, 0.72), 0 0 22px rgba(56, 189, 248, 0.14);
    backdrop-filter: blur(18px);
    -webkit-backdrop-filter: blur(18px);
    overflow: hidden;
  }

  .lab-3d-root.is-fullscreen .companion-chat-drawer {
    left: 16px;
    bottom: 62px;
    width: min(420px, calc(100vw - 32px));
    height: min(760px, calc(100vh - 128px));
    max-height: calc(100vh - 128px);
  }

  .companion-chat-header {
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 11px 14px;
    background: linear-gradient(135deg, rgba(245, 158, 11, 0.14), rgba(56, 189, 248, 0.1));
    border-bottom: 1px solid rgba(148, 180, 255, 0.16);
  }

  .companion-id {
    display: flex;
    align-items: center;
    gap: 9px;
    min-width: 0;
  }

  .companion-avatar-badge {
    width: 30px;
    height: 30px;
    border-radius: 9px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    background: rgba(245, 158, 11, 0.22);
    border: 1px solid rgba(251, 191, 36, 0.55);
    font-size: 16px;
    flex-shrink: 0;
  }

  .companion-id-text {
    display: flex;
    flex-direction: column;
    min-width: 0;
  }

  .companion-name {
    margin: 0;
    font-family: var(--font-en, "Outfit", sans-serif);
    font-size: 13.5px;
    font-weight: 700;
    color: #ffffff;
    line-height: 1.2;
  }

  .companion-sub {
    font-family: var(--font-en, "Outfit", sans-serif);
    font-size: 9.5px;
    font-weight: 600;
    letter-spacing: 0.05em;
    color: #7dd3fc;
  }

  .companion-header-actions {
    display: flex;
    align-items: center;
    gap: 6px;
  }

  .companion-sound-btn {
    width: 26px;
    height: 24px;
    border-radius: 7px;
    border: 1px solid rgba(148, 163, 184, 0.3);
    background: rgba(15, 23, 42, 0.65);
    color: #94a3b8;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    transition: all 0.2s ease;
  }

  .companion-sound-btn.is-on {
    border-color: rgba(56, 189, 248, 0.55);
    background: rgba(56, 189, 248, 0.16);
    color: #7dd3fc;
  }

  .companion-sound-btn:hover {
    border-color: #bae6fd;
    color: #ffffff;
  }

  .bot-voice-wave {
    display: inline-flex;
    align-items: flex-end;
    gap: 2px;
    height: 10px;
    margin-right: 4px;
    vertical-align: middle;
  }

  .bot-voice-wave span {
    width: 2.5px;
    height: 4px;
    border-radius: 2px;
    background: #38bdf8;
    animation: botVoiceBar 0.75s infinite ease-in-out;
  }

  .bot-voice-wave span:nth-child(2) {
    animation-delay: 0.15s;
  }

  .bot-voice-wave span:nth-child(3) {
    animation-delay: 0.3s;
  }

  @keyframes botVoiceBar {
    0%, 100% {
      height: 3px;
    }
    50% {
      height: 10px;
    }
  }

  .companion-fallback-note {
    margin-top: 6px;
    padding: 3px 7px;
    border-radius: 6px;
    background: rgba(245, 158, 11, 0.14);
    border: 1px solid rgba(245, 158, 11, 0.36);
    color: #fde68a;
    font-size: 10px;
    line-height: 1.35;
  }

  .companion-msg-meta {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 0 4px;
  }

  .companion-speak-btn {
    padding: 1px 7px;
    border-radius: 999px;
    border: 1px solid rgba(56, 189, 248, 0.28);
    background: rgba(56, 189, 248, 0.08);
    color: #7dd3fc;
    font-family: var(--font-th, "Prompt", sans-serif);
    font-size: 9.5px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.18s ease;
  }

  .companion-speak-btn:hover,
  .companion-speak-btn.is-speaking {
    border-color: #fbbf24;
    background: rgba(245, 158, 11, 0.2);
    color: #fef3c7;
  }

  .companion-walk-btn {
    padding: 4px 8px;
    border-radius: 7px;
    border: 1px solid rgba(251, 191, 36, 0.4);
    background: rgba(245, 158, 11, 0.14);
    color: #fef3c7;
    font-family: var(--font-th, "Prompt", sans-serif);
    font-size: 10.5px;
    font-weight: 600;
    cursor: pointer;
    white-space: nowrap;
  }

  .companion-walk-btn:hover {
    background: rgba(245, 158, 11, 0.28);
    color: #ffffff;
  }

  .companion-chat-body {
    flex: 1 1 auto;
    min-height: 220px;
    overflow-y: auto;
    padding: 14px 14px;
    display: flex;
    flex-direction: column;
    gap: 11px;
  }

  .companion-msg {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 3px;
  }

  .companion-msg.is-user {
    align-items: flex-end;
  }

  .companion-msg-bubble {
    max-width: 92%;
    padding: 10px 12px;
    border-radius: 12px;
    background: rgba(15, 23, 42, 0.88);
    border: 1px solid rgba(56, 189, 248, 0.28);
    color: #e2e8f0;
    font-family: var(--font-th, "Prompt", sans-serif);
    font-size: 12.5px;
    line-height: 1.56;
    word-break: break-word;
  }

  .companion-msg.is-user .companion-msg-bubble {
    background: linear-gradient(135deg, rgba(37, 99, 235, 0.85), rgba(99, 102, 241, 0.85));
    border-color: rgba(165, 180, 252, 0.45);
    color: #ffffff;
  }

  .companion-msg-time {
    font-size: 9px;
    color: #64748b;
    padding: 0 4px;
  }

  .bot-typing-dots {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    height: 14px;
  }

  .bot-typing-dots span {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #38bdf8;
    animation: botDotPulse 1s infinite ease-in-out;
  }

  .bot-typing-dots span:nth-child(2) {
    animation-delay: 0.18s;
  }

  .bot-typing-dots span:nth-child(3) {
    animation-delay: 0.36s;
  }

  @keyframes botDotPulse {
    0%, 80%, 100% {
      opacity: 0.25;
      transform: scale(0.75);
    }
    40% {
      opacity: 1;
      transform: scale(1.1);
    }
  }

  .companion-quick-row {
    flex-shrink: 0;
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    padding: 8px 12px;
    border-top: 1px solid rgba(148, 180, 255, 0.1);
    background: rgba(10, 15, 30, 0.72);
  }

  .companion-quick-chip {
    padding: 4px 10px;
    border-radius: 999px;
    border: 1px solid rgba(148, 180, 255, 0.24);
    background: rgba(30, 41, 59, 0.65);
    color: #cbd5e1;
    font-family: var(--font-th, "Prompt", sans-serif);
    font-size: 10.5px;
    font-weight: 500;
    cursor: pointer;
    transition: border-color 0.2s ease, background-color 0.2s ease, color 0.2s ease;
  }

  .companion-quick-chip:hover:not(:disabled) {
    border-color: #fbbf24;
    background: rgba(245, 158, 11, 0.2);
    color: #ffffff;
  }

  .companion-chat-form {
    flex-shrink: 0;
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 10px 12px;
    border-top: 1px solid rgba(148, 180, 255, 0.16);
    background: rgba(6, 10, 22, 0.92);
  }

  .companion-chat-input {
    flex: 1;
    min-width: 0;
    height: 38px;
    padding: 0 12px;
    border-radius: 9px;
    border: 1px solid rgba(148, 180, 255, 0.26);
    background: rgba(15, 23, 42, 0.85);
    color: #f8fafc;
    font-family: var(--font-th, "Prompt", sans-serif);
    font-size: 12.5px;
    outline: none;
  }

  .companion-chat-input:focus {
    border-color: #38bdf8;
  }

  .companion-send-btn {
    height: 38px;
    padding: 0 16px;
    border-radius: 9px;
    border: 1px solid rgba(251, 191, 36, 0.6);
    background: linear-gradient(135deg, #d97706, #f59e0b);
    color: #0b1120;
    font-family: var(--font-th, "Prompt", sans-serif);
    font-size: 12.5px;
    font-weight: 700;
    cursor: pointer;
    flex-shrink: 0;
    transition: transform 0.15s ease, opacity 0.2s ease;
  }

  .companion-send-btn:hover:not(:disabled) {
    transform: translateY(-1px);
  }

  .companion-send-btn:disabled {
    opacity: 0.45;
    cursor: not-allowed;
  }

  /* ── 8 Scientist 3D Station Anchors, Speech Bubbles, Enhanced Focus Card & Holographic 2-Inch ID Card Modal ── */
  :global(.lab3d-station-anchor) {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 5px;
    pointer-events: none;
  }

  :global(.lab3d-station-speech) {
    max-width: 220px;
    padding: 6px 10px;
    border-radius: 11px;
    background: rgba(7, 12, 26, 0.94);
    border: 1px solid color-mix(in srgb, var(--st-color, #38bdf8) 72%, #ffffff);
    color: #f8fafc;
    font-family: var(--font-th, "Prompt", sans-serif);
    font-size: 10.5px;
    line-height: 1.38;
    text-align: center;
    box-shadow: 0 8px 22px rgba(0, 0, 0, 0.65);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    white-space: normal;
  }

  :global(.lab3d-doc-name) {
    font-family: var(--font-th, "Prompt", sans-serif);
    font-size: 10.5px;
    font-weight: 700;
    color: #ffffff;
  }

  :global(.lab3d-role-sub) {
    font-family: var(--font-en, "Outfit", sans-serif);
    font-size: 9px;
    font-weight: 500;
    color: #94a3b8;
    padding-left: 4px;
    border-left: 1px solid rgba(255, 255, 255, 0.16);
  }

  .focus-doctor-row {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    margin-bottom: 10px;
  }

  .focus-portrait-thumb {
    width: 48px;
    height: 60px;
    object-fit: cover;
    border-radius: 8px;
    border: 1.5px solid var(--st-accent, #38bdf8);
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.55);
    flex-shrink: 0;
  }

  .focus-doctor-meta {
    min-width: 0;
    flex: 1;
  }

  .focus-role-tag {
    display: inline-block;
    font-family: var(--font-en, "Outfit", sans-serif);
    font-size: 10px;
    font-weight: 600;
    color: var(--st-light, #bae6fd);
    margin-bottom: 3px;
  }

  .focus-actions-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 6px;
  }

  .btn-focus-view,
  .btn-focus-chat {
    min-height: 33px;
    padding: 5px 8px;
    border-radius: 8px;
    font-family: var(--font-th, "Prompt", sans-serif);
    font-size: 11.5px;
    font-weight: 700;
    cursor: pointer;
    transition: all 0.18s ease;
    white-space: nowrap;
  }

  .btn-focus-view {
    border: 1px solid rgba(186, 230, 253, 0.5);
    background: linear-gradient(135deg, rgba(14, 116, 144, 0.4), rgba(37, 99, 235, 0.35));
    color: #f0f9ff;
  }

  .btn-focus-view:hover {
    border-color: #ffffff;
    background: linear-gradient(135deg, rgba(14, 116, 144, 0.72), rgba(37, 99, 235, 0.68));
    transform: translateY(-1px);
  }

  .btn-focus-chat {
    border: 1px solid var(--st-accent, #38bdf8);
    background: color-mix(in srgb, var(--st-accent, #38bdf8) 28%, rgba(15, 23, 42, 0.92));
    color: #ffffff;
  }

  .btn-focus-chat:hover {
    background: var(--st-accent, #38bdf8);
    color: #ffffff;
    transform: translateY(-1px);
  }

  .companion-chat-drawer.is-doctor {
    border-color: color-mix(in srgb, var(--chat-accent, #38bdf8) 65%, rgba(255, 255, 255, 0.2));
  }

  .companion-chat-drawer.is-doctor .companion-chat-header {
    background: linear-gradient(
      135deg,
      color-mix(in srgb, var(--chat-accent, #38bdf8) 22%, rgba(15, 23, 42, 0.9)),
      rgba(15, 23, 42, 0.85)
    );
  }

  .companion-chat-drawer.is-doctor .companion-send-btn {
    border-color: var(--chat-accent, #38bdf8);
    background: var(--chat-accent, #38bdf8);
    color: #ffffff;
  }

  .companion-doctor-avatar {
    width: 32px;
    height: 38px;
    object-fit: cover;
    border-radius: 8px;
    border: 1.5px solid var(--chat-accent, #38bdf8);
    flex-shrink: 0;
  }

  .companion-walk-btn.is-id-btn {
    border-color: rgba(125, 211, 252, 0.45);
    background: rgba(56, 189, 248, 0.14);
    color: #e0f2fe;
  }

  /* Holographic Scientist Profile ID Card Modal */
  .scientist-id-backdrop {
    position: absolute;
    inset: 0;
    z-index: 25;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 16px;
    background: rgba(4, 7, 16, 0.68);
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
  }

  .scientist-id-card {
    width: min(560px, 100%);
    max-height: calc(100% - 20px);
    overflow-y: auto;
    border-radius: 16px;
    background: linear-gradient(155deg, rgba(11, 17, 34, 0.97), rgba(7, 11, 24, 0.97));
    border: 1.5px solid var(--st-accent, #38bdf8);
    box-shadow:
      0 24px 60px rgba(0, 0, 0, 0.82),
      0 0 32px color-mix(in srgb, var(--st-accent, #38bdf8) 28%, transparent);
    color: #f8fafc;
  }

  .id-card-top-strip {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 10px 14px;
    background: linear-gradient(
      90deg,
      color-mix(in srgb, var(--st-accent, #38bdf8) 26%, rgba(15, 23, 42, 0.95)),
      rgba(15, 23, 42, 0.9)
    );
    border-bottom: 1px solid rgba(148, 180, 255, 0.18);
  }

  .id-brand-left,
  .id-brand-right {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .id-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--st-accent, #38bdf8);
    box-shadow: 0 0 10px var(--st-accent, #38bdf8);
  }

  .id-org {
    font-family: var(--font-en, "Outfit", sans-serif);
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.09em;
    color: #e2e8f0;
  }

  .id-code {
    font-family: monospace;
    font-size: 10.5px;
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 6px;
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid color-mix(in srgb, var(--st-accent, #38bdf8) 55%, transparent);
    color: var(--st-light, #bae6fd);
  }

  .id-card-body {
    display: grid;
    grid-template-columns: 152px minmax(0, 1fr);
    gap: 16px;
    padding: 16px;
    align-items: start;
  }

  .id-photo-col {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 8px;
  }

  .id-photo-frame {
    position: relative;
    width: 148px;
    height: 185px;
    border-radius: 10px;
    padding: 3px;
    background: linear-gradient(145deg, var(--st-accent, #38bdf8), rgba(15, 23, 42, 0.9));
    box-shadow: 0 10px 26px rgba(0, 0, 0, 0.65);
  }

  .id-photo-img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    border-radius: 8px;
    display: block;
  }

  .id-photo-corner {
    position: absolute;
    width: 10px;
    height: 10px;
    border-color: #ffffff;
    border-style: solid;
    pointer-events: none;
  }
  .id-photo-corner.tl { top: 6px; left: 6px; border-width: 2px 0 0 2px; border-radius: 2px 0 0 0; }
  .id-photo-corner.tr { top: 6px; right: 6px; border-width: 2px 2px 0 0; border-radius: 0 2px 0 0; }
  .id-photo-corner.bl { bottom: 6px; left: 6px; border-width: 0 0 2px 2px; border-radius: 0 0 0 2px; }
  .id-photo-corner.br { bottom: 6px; right: 6px; border-width: 0 2px 2px 0; border-radius: 0 0 2px 0; }

  .id-verified-chip {
    font-family: var(--font-en, "Outfit", sans-serif);
    font-size: 9px;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-align: center;
    padding: 3px 8px;
    border-radius: 999px;
    background: color-mix(in srgb, var(--st-accent, #38bdf8) 18%, rgba(15, 23, 42, 0.9));
    border: 1px solid color-mix(in srgb, var(--st-accent, #38bdf8) 45%, transparent);
    color: var(--st-light, #bae6fd);
    width: 100%;
  }

  .id-info-col {
    min-width: 0;
  }

  .id-thai-name {
    margin: 0 0 2px 0;
    font-family: var(--font-th, "Prompt", sans-serif);
    font-size: 19px;
    font-weight: 700;
    color: #ffffff;
    line-height: 1.25;
  }

  .id-en-name {
    margin: 0 0 7px 0;
    font-family: var(--font-en, "Outfit", sans-serif);
    font-size: 11.5px;
    font-weight: 500;
    color: #94a3b8;
  }

  .id-role-pill {
    display: inline-flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 5px;
    padding: 4px 10px;
    border-radius: 8px;
    background: color-mix(in srgb, var(--st-accent, #38bdf8) 18%, rgba(15, 23, 42, 0.85));
    border: 1px solid color-mix(in srgb, var(--st-accent, #38bdf8) 45%, transparent);
    font-family: var(--font-en, "Outfit", sans-serif);
    font-size: 11px;
    font-weight: 600;
    color: var(--st-light, #e0f2fe);
    margin-bottom: 8px;
  }

  .id-role-sep {
    opacity: 0.55;
  }

  .id-meta-chips {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-bottom: 10px;
  }

  .id-meta-chip {
    font-family: var(--font-th, "Prompt", sans-serif);
    font-size: 10.5px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 6px;
    background: rgba(30, 41, 59, 0.78);
    border: 1px solid rgba(148, 163, 184, 0.22);
    color: #cbd5e1;
  }

  .id-meta-chip.is-online {
    color: #6ee7b7;
    border-color: rgba(16, 185, 129, 0.35);
    background: rgba(16, 185, 129, 0.12);
  }

  .id-section {
    margin-bottom: 9px;
  }

  .id-section-lbl {
    display: block;
    font-family: var(--font-th, "Prompt", sans-serif);
    font-size: 10px;
    font-weight: 700;
    color: #7dd3fc;
    margin-bottom: 3px;
    letter-spacing: 0.02em;
  }

  .id-appearance-text,
  .id-role-desc {
    margin: 0;
    font-family: var(--font-th, "Prompt", sans-serif);
    font-size: 11.8px;
    line-height: 1.48;
    color: #e2e8f0;
  }

  .id-expertise-list {
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
    margin-top: 6px;
  }

  .id-skill-tag {
    font-family: var(--font-en, "Outfit", sans-serif);
    font-size: 10px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.14);
    color: #f1f5f9;
  }

  .id-card-footer {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 12px 16px;
    border-top: 1px solid rgba(148, 180, 255, 0.16);
    background: rgba(6, 10, 22, 0.78);
  }

  .btn-id-voice,
  .btn-id-chat {
    flex: 1;
    min-height: 38px;
    padding: 8px 12px;
    border-radius: 10px;
    font-family: var(--font-th, "Prompt", sans-serif);
    font-size: 12.5px;
    font-weight: 700;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    transition: all 0.2s ease;
  }

  .btn-id-voice {
    border: 1px solid rgba(56, 189, 248, 0.55);
    background: linear-gradient(135deg, rgba(14, 116, 144, 0.45), rgba(37, 99, 235, 0.42));
    color: #f0f9ff;
  }

  .btn-id-voice:hover,
  .btn-id-voice.is-speaking {
    border-color: #fbbf24;
    background: linear-gradient(135deg, rgba(217, 119, 6, 0.45), rgba(245, 158, 11, 0.35));
    color: #fef3c7;
    transform: translateY(-1px);
  }

  .btn-id-chat {
    border: 1px solid var(--st-accent, #38bdf8);
    background: var(--st-accent, #38bdf8);
    color: #ffffff;
  }

  .btn-id-chat:hover {
    filter: brightness(1.12);
    transform: translateY(-1px);
  }

  @media (max-width: 560px) {
    .id-card-body {
      grid-template-columns: 1fr;
      justify-items: center;
    }
    .id-info-col {
      text-align: left;
      width: 100%;
    }
  }

  @media (max-width: 720px) {
    .lab-orbit-hint {
      display: none;
    }
  }
</style>
