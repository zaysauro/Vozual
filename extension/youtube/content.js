(function () {
  "use strict";

  const DEFAULTS = { enabled: true, showContext: true };
  let settings = { ...DEFAULTS };
  let player = null;
  let captionRoot = null;
  let observedCaptionRoot = null;
  let overlayHost = null;
  let overlay = null;
  let observer = null;
  let scheduled = false;
  let lastText = "";

  function readSettings() {
    chrome.storage.local.get(DEFAULTS, (stored) => {
      settings = { ...DEFAULTS, ...stored };
      render();
    });
  }

  function ensureOverlay() {
    const nextPlayer = document.querySelector(".html5-video-player .html5-video-container");
    if (!nextPlayer) return false;
    if (player === nextPlayer && overlayHost?.isConnected) return true;

    cleanupOverlay();
    player = nextPlayer;
    overlayHost = document.createElement("div");
    overlayHost.id = "vozual-live-host";
    overlayHost.setAttribute("aria-label", "Legendas Vozual Live");
    const shadow = overlayHost.attachShadow({ mode: "open" });
    const style = document.createElement("style");
    style.textContent = `
      .vozual-caption {
        display: inline-flex; flex-direction: column; align-items: center;
        gap: 5px; max-width: 92%; padding: 0; color: #fff;
        text-shadow: 0 2px 4px #000, 1px 1px 2px #000, -1px -1px 2px #000;
        font: 700 clamp(18px, 2.2vw, 30px)/1.35 Arial, Helvetica, sans-serif;
        white-space: pre-wrap; overflow-wrap: anywhere; text-align: center;
      }
      .vozual-caption-text {
        padding: 2px 8px; background: rgb(0 0 0 / 66%); border-radius: 4px;
      }
      .vozual-caption-hint {
        padding: 2px 7px; border: 1px solid rgb(255 220 120 / 75%);
        border-radius: 999px; background: rgb(24 20 12 / 88%);
        color: #ffdf8a; font: 700 11px/1.5 Arial, Helvetica, sans-serif;
        letter-spacing: .07em;
      }`;
    shadow.appendChild(style);
    overlay = document.createElement("div");
    overlay.className = "vozual-caption";
    overlay.setAttribute("role", "status");
    overlay.setAttribute("aria-live", "polite");
    shadow.appendChild(overlay);
    player.appendChild(overlayHost);
    return true;
  }

  function cleanupOverlay() {
    if (observer) observer.disconnect();
    observer = null;
    observedCaptionRoot = null;
    if (captionRoot) captionRoot.style.removeProperty("opacity");
    captionRoot = null;
    if (overlayHost) overlayHost.remove();
    overlayHost = null;
    overlay = null;
    player = null;
    lastText = "";
  }

  function getCaptionText() {
    const root = document.querySelector(".ytp-caption-window-container");
    if (!root) return { root: null, text: "" };
    const segments = Array.from(root.querySelectorAll(".ytp-caption-segment"));
    const text = segments.map((node) => node.textContent.trim()).filter(Boolean).join(" ");
    return { root, text: text.replace(/\s+/g, " ").trim() };
  }

  function render() {
    if (!settings.enabled) {
      if (captionRoot) captionRoot.style.removeProperty("opacity");
      if (overlay) overlay.replaceChildren();
      lastText = "";
      return;
    }
    if (!ensureOverlay()) return;

    const current = getCaptionText();
    if (captionRoot && captionRoot !== current.root) captionRoot.style.removeProperty("opacity");
    captionRoot = current.root;

    if (!current.text) {
      if (captionRoot) captionRoot.style.removeProperty("opacity");
      overlay.replaceChildren();
      lastText = "";
      return;
    }

    // Oculta apenas a pintura nativa; mantém os nós e a sincronização do YouTube.
    captionRoot.style.setProperty("opacity", "0", "important");
    if (current.text === lastText) return;
    lastText = current.text;

    const fragment = document.createDocumentFragment();
    const cue = document.createElement("span");
    cue.className = "vozual-caption-text";
    cue.textContent = current.text;
    fragment.appendChild(cue);

    const hint = settings.showContext && window.VozualHeuristics
      ? window.VozualHeuristics.analyzeText(current.text)
      : null;
    if (hint) {
      const badge = document.createElement("span");
      badge.className = "vozual-caption-hint";
      badge.textContent = hint.label;
      badge.title = hint.disclaimer + " · confiança " + hint.confidence.toFixed(2);
      fragment.appendChild(badge);
    }
    overlay.replaceChildren(fragment);
  }

  function scheduleRender() {
    if (scheduled) return;
    scheduled = true;
    requestAnimationFrame(() => {
      scheduled = false;
      render();
    });
  }

  function watchCaptions() {
    const root = document.querySelector(".ytp-caption-window-container");
    if (root !== observedCaptionRoot) {
      if (observer) observer.disconnect();
      observer = null;
      observedCaptionRoot = root;
      if (root) {
        observer = new MutationObserver(scheduleRender);
        observer.observe(root, { subtree: true, childList: true, characterData: true });
      }
    }
    render();
  }

  const pageObserver = new MutationObserver(() => {
    if (!document.querySelector(".html5-video-player")) {
      cleanupOverlay();
      return;
    }
    watchCaptions();
  });

  pageObserver.observe(document.documentElement, { childList: true, subtree: true });

  chrome.runtime.onMessage.addListener((message) => {
    if (message?.type === "VOZUAL_SET_ENABLED") {
      settings.enabled = Boolean(message.enabled);
      if (typeof message.showContext === "boolean") settings.showContext = message.showContext;
      render();
    }
  });

  chrome.storage.onChanged.addListener((changes, area) => {
    if (area !== "local") return;
    for (const key of Object.keys(DEFAULTS)) {
      if (changes[key]) settings[key] = changes[key].newValue;
    }
    render();
  });

  readSettings();
  window.setInterval(watchCaptions, 1000);
})();