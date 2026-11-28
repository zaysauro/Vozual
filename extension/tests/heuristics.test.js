const test = require("node:test");
const assert = require("node:assert/strict");
const { analyzeText } = require("../youtube/heuristics.js");

test("detects a conservative Portuguese surprise cue", () => {
  const result = analyzeText("Eu não acredito no que estou vendo!");
  assert.equal(result.label, "POSSÍVEL SURPRESA");
  assert.equal(result.source, "lexical");
  assert.ok(result.confidence <= 0.55);
});

test("detects English fear cue", () => {
  assert.equal(analyzeText("I'm scared, help me!").label, "POSSÍVEL MEDO");
});

test("does not invent a cue for neutral text", () => {
  assert.equal(analyzeText("A reunião começa às oito da manhã."), null);
});

test("handles empty input", () => {
  assert.equal(analyzeText("   "), null);
});
