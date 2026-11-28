const test = require("node:test");
const assert = require("node:assert/strict");
const { normalizeCaptionSegments, readCaptionSnapshot } = require("../youtube/captions.js");

test("normalizes whitespace and preserves caption order", () => {
  assert.equal(normalizeCaptionSegments(["  Hello  ", "there\nfriend"]), "Hello there friend");
});

test("removes adjacent duplicate segments but keeps repeated words in different positions", () => {
  assert.equal(normalizeCaptionSegments(["Wait", "Wait", "for", "it", "Wait"]), "Wait for it Wait");
});

test("returns an empty snapshot when YouTube has no caption root", () => {
  assert.deepEqual(readCaptionSnapshot({ querySelector: () => null }), { root: null, text: "" });
});

test("reads caption segments from a YouTube-like DOM", () => {
  const root = {
    querySelectorAll: () => [{ textContent: "  This " }, { textContent: "is" }, { textContent: " a test " }]
  };
  const doc = { querySelector: (selector) => selector === ".ytp-caption-window-container" ? root : null };
  assert.deepEqual(readCaptionSnapshot(doc), { root, text: "This is a test" });
});
