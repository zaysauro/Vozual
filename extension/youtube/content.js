(function () {
  "use strict";

  const DEFAULTS = { enabled: true, showContext: true };
  const POLL_INTERVAL_MS = 750;
  let settings = { ...DEFAULTS };
  let player = null;
  let captionRoot = null;
  let observedCaptionRoot = null;
  let playerObserver = null;
  let overlayHost = null;
  let overlay = null;
  let captionObserver = null;
  let scheduled = false;
  let lastText = "";
  let lastStatus = "Aguardando o player do YouTube…";

  function reportStatus(status) {
    lastStatus = status;
    document.documentElement.dataset.vozualStatus = status;
  }

  function readSettings() {
    chrome.storage.local.get(DEFAULTS, (stored) => {
      settings = { ...DEFAULTS, ...stored };
      lastText = "";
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

    playerObserver = new MutationObserver(scheduleRender);
    playerObserver.observe(player, { childList: true, subtree: true });
    reportStatus("Player encontrado. Ative CC para usar o Vozual.");
    return true;
  }

  function cleanupOverlay() {
    if (captionObserver) captionObserver.disconnect();
    if (playerObserver) playerObserver.disconnect();
    captionObserver = null;
    playerObserver = null;
    observedCaptionRoot = null;
    if (captionRoot) captionRoot.style.removeProperty("opacity");
    captionRoot = null;
    if (overlayHost) overlayHost.remove();
    overlayHost = null;
    overlay = null;
    player = null;
    lastText = "";
  }

  function bindCaptionObserver(root) {
    if (root === observedCaptionRoot) return;
    if (captionObserver) captionObserver.disconnect();
    captionObserver = null;
    observedCaptionRoot = root;

    if (root) {
      captionObserver = new MutationObserver(scheduleRender);
      captionObserver.observe(root, { subtree: true, childList: true, characterData: true });
    }
  }

  function render() {
    if (!settings.enabled) {
      if (captionRoot) captionRoot.style.removeProperty("opacity");
      if (overlay) overlay.replaceChildren();
      lastText = "";
      reportStatus("Vozual Live desativado. Legendas nativas restauradas.");
      return;
    }
    if (!ensureOverlay()) {
      reportStatus("Aguardando o player do YouTube…");
      return;
    }

    const snapshot = window.VozualCaptions
      ? window.VozualCaptions.readCaptionSnapshot(document)
      : { root: null, text: "" };

    if (captionRoot && captionRoot !== snapshot.root) captionRoot.style.removeProperty("opacity");
    captionRoot = snapshot.root;
    bindCaptionObserver(snapshot.root);

    if (!snapshot.text) {
      if (captionRoot) captionRoot.style.removeProperty("opacity");
      overlay.replaceChildren();
      lastText = "";
      reportStatus("Player pronto. Ative CC para exibir as legendas Vozual.");
      return;
    }

    captionRoot.style.setProperty("opacity", "0", "important");
    if (snapshot.text === lastText) {
      reportStatus("Legendas Vozual ativas.");
      return;
    }
    lastText = snapshot.text;

    const fragment = document.createDocumentFragment();
    const cue = document.createElement("span");
    cue.className = "vozual-caption-text";
    cue.textContent = snapshot.text;
    fragment.appendChild(cue);

    const hint = settings.showContext && window.VozualHeuristics
      ? window.VozualHeuristics.analyzeText(snapshot.text)
      : null;
    if (hint) {
      const badge = document.createElement("span");
      badge.className = "vozual-caption-hint";
      badge.textContent = hint.label;
      badge.title = hint.disclaimer + " · confiança " + hint.confidence.toFixed(2);
      fragment.appendChild(badge);
    }
    overlay.replaceChildren(fragment);
    reportStatus("Legendas Vozual ativas.");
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
    const currentPlayer = document.querySelector(".html5-video-player .html5-video-container");
    if (!currentPlayer && player) {
      cleanupOverlay();
      reportStatus("Player não encontrado. Aguardando navegação do YouTube…");
      return;
    }
    if (currentPlayer !== player) {
      if (currentPlayer) ensureOverlay();
      else reportStatus("Aguardando o player do YouTube…");
    }
    render();
  }

  chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
    if (message?.type === "VOZUAL_SET_ENABLED") {
      settings.enabled = Boolean(message.enabled);
      if (typeof message.showContext === "boolean") settings.showContext = message.showContext;
      lastText = "";
      render();
      sendResponse?.({ ok: true, status: lastStatus });
      return true;
    }
    if (message?.type === "VOZUAL_GET_STATUS") {
      sendResponse?.({ ok: true, status: lastStatus });
      return true;
    }
    return false;
  });

  chrome.storage.onChanged.addListener((changes, area) => {
    if (area !== "local") return;
    let changed = false;
    for (const key of Object.keys(DEFAULTS)) {
      if (changes[key]) {
        settings[key] = changes[key].newValue;
        changed = true;
      }
    }
    if (changed) {
      // Rebuild the current cue even when its text has not changed.
      lastText = "";
      render();
    }
  });

  document.addEventListener("yt-navigate-finish", refreshPlayer);
  document.addEventListener("yt-page-data-updated", refreshPlayer);
  document.addEventListener("fullscreenchange", scheduleRender);
  window.addEventListener("pageshow", refreshPlayer);
  window.addEventListener("pagehide", cleanupOverlay);

  readSettings();
  refreshPlayer();
  window.setInterval(refreshPlayer, POLL_INTERVAL_MS);
})();