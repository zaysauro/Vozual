(function () {
  "use strict";

  const DEFAULTS = { enabled: true, showContext: true };
  const POLL_INTERVAL_MS = 1000;
  const PLAYER_SELECTOR = ".html5-video-player";
  const CAPTION_SELECTOR = ".ytp-caption-window-container";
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
  let lastStatus = "Iniciando o Vozual Live…";

  function reportStatus(status) {
    lastStatus = status;
    document.documentElement.dataset.vozualStatus = status;
  }

  function restoreNativeCaptions() {
    if (captionRoot) captionRoot.style.removeProperty("opacity");
  }

  function readSettings() {
    chrome.storage.local.get(DEFAULTS, (stored) => {
      if (chrome.runtime.lastError) {
        reportStatus("Não foi possível ler as configurações. Legendas originais preservadas.");
        return;
      }
      settings = { ...DEFAULTS, ...stored };
      lastText = "";
      render();
    });
  }

  function ensureOverlay() {
    // Mount on the player root, not .html5-video-container: YouTube can clip or
    // stack that inner container below its own caption layer.
    const nextPlayer = document.querySelector(PLAYER_SELECTOR);
    if (!nextPlayer) return false;
    if (player === nextPlayer && overlayHost?.isConnected && overlay) return true;

    cleanupOverlay();
    player = nextPlayer;
    overlayHost = document.createElement("div");
    overlayHost.id = "vozual-live-host";
    overlayHost.setAttribute("aria-label", "Legendas Vozual Live");
    overlayHost.style.cssText = [
      "position:absolute !important",
      "inset:0 !important",
      "z-index:2147483000 !important",
      "display:block !important",
      "visibility:visible !important",
      "pointer-events:none !important",
      "overflow:visible !important"
    ].join(";");

    const shadow = overlayHost.attachShadow({ mode: "open" });
    const style = document.createElement("style");
    style.textContent = `
      :host { all: initial; }
      .vozual-stage {
        position: absolute; inset: 0; display: flex; align-items: flex-end;
        justify-content: center; box-sizing: border-box; padding: 0 4% 9%;
        pointer-events: none; overflow: visible;
      }
      .vozual-caption {
        display: inline-flex; flex-direction: column; align-items: center;
        gap: 5px; max-width: 92%; color: #fff; text-align: center;
        text-shadow: 0 2px 4px #000, 1px 1px 2px #000, -1px -1px 2px #000;
        font: 700 clamp(18px, 2.2vw, 30px)/1.35 Arial, Helvetica, sans-serif;
        white-space: pre-wrap; overflow-wrap: anywhere;
      }
      .vozual-caption-text {
        padding: 2px 8px; background: rgb(0 0 0 / 78%); border-radius: 4px;
      }
      .vozual-caption-hint {
        padding: 2px 7px; border: 1px solid rgb(255 220 120 / 75%);
        border-radius: 999px; background: rgb(24 20 12 / 94%);
        color: #ffdf8a; font: 700 11px/1.5 Arial, Helvetica, sans-serif;
        letter-spacing: .07em;
      }`;
    shadow.appendChild(style);

    const stage = document.createElement("div");
    stage.className = "vozual-stage";
    overlay = document.createElement("div");
    overlay.className = "vozual-caption";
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

  function cleanupOverlay() {
    restoreNativeCaptions();
    if (captionObserver) captionObserver.disconnect();
    if (playerObserver) playerObserver.disconnect();
    captionObserver = null;
    playerObserver = null;
    observedCaptionRoot = null;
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

  function buildCaption(text) {
    const fragment = document.createDocumentFragment();
    const cue = document.createElement("span");
    cue.className = "vozual-caption-text";
    cue.textContent = text;
    fragment.appendChild(cue);

    const hint = settings.showContext && window.VozualHeuristics
      ? window.VozualHeuristics.analyzeText(text)
      : null;
    if (hint) {
      const badge = document.createElement("span");
      badge.className = "vozual-caption-hint";
      badge.textContent = hint.label;
      badge.title = hint.disclaimer + " · confiança " + hint.confidence.toFixed(2);
      fragment.appendChild(badge);
    }
    return fragment;
  }

  function render() {
    if (!settings.enabled) {
      restoreNativeCaptions();
      if (overlay) overlay.replaceChildren();
      lastText = "";
      reportStatus("Vozual desligado. Legendas nativas restauradas.");
      return;
    }

    if (!ensureOverlay()) {
      restoreNativeCaptions();
      reportStatus("Player do YouTube não encontrado. Legendas nativas preservadas.");
      return;
    }

    const snapshot = window.VozualCaptions
      ? window.VozualCaptions.readCaptionSnapshot(document)
      : { root: null, text: "" };

    if (captionRoot && captionRoot !== snapshot.root) restoreNativeCaptions();
    captionRoot = snapshot.root;
    bindCaptionObserver(snapshot.root);

    if (!snapshot.root || !snapshot.text) {
      restoreNativeCaptions();
      overlay.replaceChildren();
      lastText = "";
      reportStatus(snapshot.root
        ? "CC ativo, mas aguardando o próximo trecho de legenda…"
        : "Player pronto. Ative CC no YouTube. Legendas originais preservadas.");
      return;
    }

    if (snapshot.text !== lastText) {
      // Paint the replacement first. Never hide YouTube's own caption unless
      // our overlay is mounted, populated and has a measurable player box.
      overlay.replaceChildren(buildCaption(snapshot.text));
      lastText = snapshot.text;
    }

    const playerRect = player.getBoundingClientRect();
    const overlayRect = overlayHost.getBoundingClientRect();
    const replacementReady = overlayHost.isConnected &&
      playerRect.width > 0 && playerRect.height > 0 &&
      overlayRect.width > 0 && overlayRect.height > 0 &&
      overlay.textContent.trim() === snapshot.text ||
      (overlayHost.isConnected && playerRect.width > 0 && playerRect.height > 0 &&
        overlayRect.width > 0 && overlayRect.height > 0 &&
        overlay.textContent.includes(snapshot.text));

    if (!replacementReady) {
      restoreNativeCaptions();
      reportStatus("Vozual não conseguiu desenhar o overlay. Legendas nativas mantidas.");
      return;
    }

    captionRoot.style.setProperty("opacity", "0", "important");
    reportStatus("Vozual ativo · legendas substituídas no player.");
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
    const currentPlayer = document.querySelector(PLAYER_SELECTOR);
    if (!currentPlayer && player) {
      cleanupOverlay();
      reportStatus("Player saiu da página. Aguardando o YouTube…");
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