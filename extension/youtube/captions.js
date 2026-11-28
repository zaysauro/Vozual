(function (root) {
  "use strict";

  const CAPTION_ROOT_SELECTOR = ".ytp-caption-window-container";
  const CAPTION_SEGMENT_SELECTOR = ".ytp-caption-segment";

  function normalizeCaptionSegments(values) {
    const segments = Array.from(values || [])
      .map((value) => String(value ?? "").replace(/\s+/g, " ").trim())
      .filter(Boolean);

    // Preserve caption order while removing adjacent duplicates occasionally
    // emitted by overlapping YouTube caption spans.
    const unique = segments.filter((value, index) => index === 0 || value !== segments[index - 1]);
    return unique.join(" ").replace(/\s+/g, " ").trim();
  }

  function readCaptionSnapshot(doc) {
    const captionRoot = doc?.querySelector?.(CAPTION_ROOT_SELECTOR) || null;
    if (!captionRoot) return { root: null, text: "" };

    const segments = captionRoot.querySelectorAll(CAPTION_SEGMENT_SELECTOR);
    const text = normalizeCaptionSegments(Array.from(segments || [], (node) => node.textContent));
    return { root: captionRoot, text };
  }

  const api = Object.freeze({ normalizeCaptionSegments, readCaptionSnapshot });
  root.VozualCaptions = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof globalThis !== "undefined" ? globalThis : window);
