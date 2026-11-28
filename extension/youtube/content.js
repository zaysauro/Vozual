(function () {
  "use strict";

  const DEFAULTS = {
    enabled: true,
    showContext: true,
    coloredCaptions: false,
    coloredEmotions: true,
    emotionalAnimations: true,
    shoutHighlight: true,
    animationIntensity: "soft",
    shoutScale: 1.6,
    captionBackground: true,
    emotionDetection: true,
    emotionColors: {
      fear: "#65b9ff", anger: "#ff6262", sadness: "#91a8c8",
      joy: "#ffd65a", surprise: "#c49aff", tension: "#ff9b54",
      neutral: "#ffffff"
    }
  };

  const PLAYER_SELECTOR = ".html5-video-player";
  let settings = { ...DEFAULTS };
  let player = null;
  let captionRoot = null;
  let observedRoot = null;
  let playerObserver = null;
  let captionObserver = null;
  let overlayHost = null;
  let overlay = null;
  let scheduled = false;
  let lastVisualState = "";
  let lastStatus = "Iniciando o Vozual Live…";
  let activeAudioEvent = null;

  function reportStatus(message) {
    lastStatus = message;
    document.documentElement.dataset.vozualStatus = message;
  }

  function restoreNative() {
    if (captionRoot) captionRoot.style.removeProperty("opacity");
  }

  function mergeSettings(stored) {
    return {
      ...DEFAULTS,
      ...(stored || {}),
      emotionColors: { ...DEFAULTS.emotionColors, ...((stored && stored.emotionColors) || {}) }
    };
  }

  function readSettings() {
    chrome.storage.local.get(DEFAULTS, stored => {
      if (chrome.runtime.lastError) {
        reportStatus("Falha ao ler preferências; legendas originais preservadas.");
        return;
      }
      settings = mergeSettings(stored);
      lastVisualState = "";
      render();
    });
  }

  function cleanupOverlay() {
    restoreNative();
    if (playerObserver) playerObserver.disconnect();
    if (captionObserver) captionObserver.disconnect();
    playerObserver = null;
    captionObserver = null;
    observedRoot = null;
    captionRoot = null;
    if (overlayHost) overlayHost.remove();
    overlayHost = null;
    overlay = null;
    player = null;
    lastVisualState = "";
  }

  function ensureOverlay() {
    const nextPlayer = document.querySelector(PLAYER_SELECTOR);
    if (!nextPlayer) return false;
    if (player === nextPlayer && overlayHost && overlayHost.isConnected && overlay) return true;

    cleanupOverlay();
    player = nextPlayer;

    overlayHost = document.createElement("div");
    overlayHost.id = "vozual-live-host";
    overlayHost.style.cssText = [
      "position:absolute",
      "inset:0",
      "z-index:2147483000",
      "display:block",
      "visibility:visible",
      "pointer-events:none",
      "overflow:visible"
    ].join(";");

    const shadow = overlayHost.attachShadow({ mode: "open" });
    const style = document.createElement("style");
    style.textContent = `
      :host { all: initial; }
      .stage {
        position:absolute; inset:0; display:flex; align-items:flex-end;
        justify-content:center; box-sizing:border-box; padding:0 4% 9%;
        pointer-events:none; overflow:visible;
      }
      .caption {
        display:flex; flex-wrap:wrap; justify-content:center; align-items:baseline;
        gap:.08em .24em; max-width:94%; color:#fff; text-align:center;
        font:700 clamp(18px,2.2vw,30px)/1.38 Arial,Helvetica,sans-serif;
        white-space:pre-wrap; overflow-wrap:anywhere;
        text-shadow:0 2px 4px #000,1px 1px 2px #000,-1px -1px 2px #000;
      }
      .word { display:inline-block; position:relative; padding:1px 2px; border-radius:3px; }
      .word.bg { background:rgb(0 0 0 / 78%); box-shadow:0 0 0 2px rgb(0 0 0 / 78%); }
      .word.emotion-colored {
        color:var(--emotion-color);
        text-shadow:0 1px 4px #000,0 0 9px color-mix(in srgb,var(--emotion-color),transparent 48%);
      }
      .word.emotion-fear { animation:fear-shake .34s ease-in-out 1; }
      .word.emotion-anger { animation:anger-pulse .48s ease-out 1; }
      .word.emotion-sadness { animation:sadness-fade .65s ease-out 1; }
      .word.emotion-joy { animation:joy-expand .42s ease-out 1; }
      .word.emotion-surprise { animation:surprise-pop .32s cubic-bezier(.2,.8,.2,1) 1; }
      .caption.intensity-medium .emotion-fear { animation-duration:.48s; }
      .caption.intensity-medium .emotion-anger { animation-duration:.62s; }
      .caption.intensity-strong .emotion-fear { animation-name:fear-shake-strong; animation-duration:.5s; }
      .caption.intensity-strong .emotion-anger { animation-duration:.72s; }
      .word.shout {
        font-size:calc(1em * var(--shout-scale)); font-weight:900; z-index:2;
        animation:shout-impact .38s cubic-bezier(.2,.8,.2,1) 1;
      }
      .hint {
        flex-basis:100%; text-align:center; margin-top:5px; padding:2px 7px;
        border:1px solid rgb(255 220 120 / 75%); border-radius:999px;
        background:rgb(24 20 12 / 94%); color:#ffdf8a;
        font:700 10px/1.5 Arial,sans-serif; letter-spacing:.06em;
      }
      @keyframes fear-shake {
        0%,100%{transform:translate(0)}20%{transform:translate(-1px,1px)}
        45%{transform:translate(1px,-1px)}70%{transform:translate(-.7px,0)}
      }
      @keyframes fear-shake-strong {
        0%,100%{transform:translate(0)}20%{transform:translate(-2px,1px)}
        45%{transform:translate(2px,-1px)}70%{transform:translate(-1.5px,0)}
      }
      @keyframes anger-pulse { 0%{transform:scale(1)}45%{transform:scale(1.055)}100%{transform:scale(1)} }
      @keyframes sadness-fade { 0%{opacity:.55;transform:translateY(2px)}100%{opacity:1;transform:translateY(0)} }
      @keyframes joy-expand { 0%{transform:scale(1)}55%{transform:scale(1.07)}100%{transform:scale(1)} }
      @keyframes surprise-pop { 0%{transform:scale(.92)}65%{transform:scale(1.09)}100%{transform:scale(1)} }
      @keyframes shout-impact { 0%{transform:scale(.82)}65%{transform:scale(1.08)}100%{transform:scale(1)} }
      @media(prefers-reduced-motion:reduce) { .word { animation:none!important; } }
    `;
    shadow.appendChild(style);

    const stage = document.createElement("div");
    stage.className = "stage";
    overlay = document.createElement("div");
    overlay.className = "caption";
    overlay.setAttribute("role", "status");
    overlay.setAttribute("aria-live", "off");
    stage.appendChild(overlay);
    shadow.appendChild(stage);
    player.appendChild(overlayHost);

    playerObserver = new MutationObserver(scheduleRender);
    playerObserver.observe(player, { childList: true, subtree: true });
    reportStatus("Player encontrado. Aguardando legendas CC…");
    return true;
  }

  function bindCaptionObserver(root) {
    if (root === observedRoot) return;
    if (captionObserver) captionObserver.disconnect();
    captionObserver = null;
    observedRoot = root;
    if (root) {
      captionObserver = new MutationObserver(scheduleRender);
      captionObserver.observe(root, { subtree: true, childList: true, characterData: true });
    }
  }

  function getEmotion(text) {
    if (!settings.emotionDetection || !settings.showContext || !window.VozualHeuristics) return null;
    return window.VozualHeuristics.analyzeText(text);
  }

  function normalizeWord(value) {
    return String(value || "").toLocaleLowerCase()
      .normalize("NFD").replace(/[\\u0300-\\u036f]/g, "")
      .replace(/[^\\p{L}\\p{N}]/gu, "");
  }

  function isShoutedToken(token, event) {
    const target = normalizeWord(token);
    const transcriptWords = String((event && event.transcript) || "")
      .split(/\\s+/).map(normalizeWord).filter(Boolean);
    return Boolean(target && transcriptWords.includes(target));
  }

  function isInAudioWindow(event) {
    const video = document.querySelector("video");
    if (!video || !Number.isFinite(event.startTime) || !Number.isFinite(event.endTime)) return false;
    return video.currentTime >= event.startTime && video.currentTime <= event.endTime;
  }

  function renderWords(text) {
    const fragment = document.createDocumentFragment();
    const emotion = getEmotion(text);
    const tokens = text.match(/\\s+|[^\\s]+/gu) || [];

    for (const token of tokens) {
      if (/^\\s+$/u.test(token)) {
        fragment.appendChild(document.createTextNode(token));
        continue;
      }

      const word = document.createElement("span");
      word.className = "word";
      word.textContent = token;

      if (settings.captionBackground) word.classList.add("bg");

      if (emotion && emotion.emotion) {
        word.dataset.emotion = emotion.emotion;
        word.style.setProperty("--emotion-color", settings.emotionColors[emotion.emotion] || "#ffffff");
        if (settings.coloredEmotions) word.classList.add("emotion-colored");
        if (settings.emotionalAnimations) word.classList.add("emotion-" + emotion.emotion);
      } else if (settings.coloredCaptions) {
        word.style.color = settings.emotionColors.neutral || "#ffffff";
      }

      if (settings.shoutHighlight && activeAudioEvent &&
          activeAudioEvent.type === "SHOUT_DETECTED" &&
          isInAudioWindow(activeAudioEvent) &&
          isShoutedToken(token, activeAudioEvent)) {
        word.classList.add("shout");
        word.style.setProperty("--shout-scale", String(Number(settings.shoutScale) || 1.6));
      }
      fragment.appendChild(word);
    }

    if (emotion && settings.showContext) {
      const hint = document.createElement("span");
      hint.className = "hint";
      hint.textContent = emotion.label + " · pista textual";
      hint.title = emotion.disclaimer + " · confiança " + emotion.confidence.toFixed(2);
      fragment.appendChild(hint);
    }
    return fragment;
  }

  function render() {
    if (!settings.enabled) {
      restoreNative();
      if (overlay) overlay.replaceChildren();
      lastVisualState = "";
      reportStatus("Vozual desligado. Legendas nativas restauradas.");
      return;
    }

    if (!ensureOverlay()) {
      restoreNative();
      reportStatus("Player não encontrado. Legendas nativas preservadas.");
      return;
    }

    const snapshot = window.VozualCaptions
      ? window.VozualCaptions.readCaptionSnapshot(document)
      : { root: null, text: "" };

    if (captionRoot && captionRoot !== snapshot.root) restoreNative();
    captionRoot = snapshot.root;
    bindCaptionObserver(snapshot.root);

    if (!snapshot.root || !snapshot.text) {
      restoreNative();
      overlay.replaceChildren();
      lastVisualState = "";
      reportStatus(snapshot.root ? "CC ativo; aguardando legenda…" : "Player pronto. Ative CC no YouTube.");
      return;
    }

    const shoutActive = Boolean(
      settings.shoutHighlight && activeAudioEvent &&
      activeAudioEvent.type === "SHOUT_DETECTED" && isInAudioWindow(activeAudioEvent)
    );
    const emotion = getEmotion(snapshot.text);
    const visualState = [
      snapshot.text, shoutActive, emotion ? emotion.emotion : "none",
      settings.captionBackground, settings.coloredCaptions, settings.coloredEmotions,
      settings.emotionalAnimations, settings.animationIntensity, settings.shoutScale
    ].join("|");

    if (visualState !== lastVisualState) {
      overlay.className = "caption intensity-" + settings.animationIntensity;
      overlay.replaceChildren(renderWords(snapshot.text));
      lastVisualState = visualState;
    }

    const playerRect = player.getBoundingClientRect();
    const hostRect = overlayHost.getBoundingClientRect();
    const ready = overlayHost.isConnected && playerRect.width > 0 && playerRect.height > 0 &&
      hostRect.width > 0 && hostRect.height > 0 && overlay.textContent.includes(snapshot.text);

    if (!ready) {
      restoreNative();
      reportStatus("Overlay indisponível. Legendas nativas mantidas.");
      return;
    }

    captionRoot.style.setProperty("opacity", "0", "important");
    reportStatus("Vozual 0.3.1 ativo · legendas contextuais renderizadas.");
  }

  function scheduleRender() {
    if (scheduled) return;
    scheduled = true;
    requestAnimationFrame(() => {
      scheduled = false;
      render();
    });
  }

  function refreshPlayer() {
    const current = document.querySelector(PLAYER_SELECTOR);
    if (!current && player) {
      cleanupOverlay();
      reportStatus("Aguardando o player do YouTube…");
      return;
    }
    if (current && current !== player) ensureOverlay();
    render();
  }

  chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
    if (message && message.type === "VOZUAL_SET_SETTINGS") {
      settings = mergeSettings(message.settings || {});
      lastVisualState = "";
      render();
      if (sendResponse) sendResponse({ ok: true, status: lastStatus });
      return true;
    }
    if (message && message.type === "VOZUAL_GET_STATUS") {
      if (sendResponse) sendResponse({ ok: true, status: lastStatus });
      return true;
    }
    if (message && message.type === "VOZUAL_AUDIO_EVENT") {
      activeAudioEvent = message.event || null;
      lastVisualState = "";
      render();
      if (sendResponse) sendResponse({ ok: true });
      return true;
    }
    return false;
  });

  window.addEventListener("vozual:audio-event", event => {
    activeAudioEvent = event.detail || null;
    lastVisualState = "";
    render();
  });

  chrome.storage.onChanged.addListener((changes, area) => {
    if (area !== "local") return;
    if (Object.keys(changes).some(key => Object.prototype.hasOwnProperty.call(DEFAULTS, key))) {
      chrome.storage.local.get(DEFAULTS, stored => {
        settings = mergeSettings(stored);
        lastVisualState = "";
        render();
      });
    }
  });

  document.addEventListener("yt-navigate-finish", refreshPlayer);
  document.addEventListener("yt-page-data-updated", refreshPlayer);
  document.addEventListener("fullscreenchange", scheduleRender);
  window.addEventListener("pageshow", refreshPlayer);
  window.addEventListener("pagehide", cleanupOverlay);

  readSettings();
  refreshPlayer();
  window.setInterval(refreshPlayer, 1000);
})();