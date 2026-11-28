(function (root) {
  "use strict";

  // Pistas lexicais conservadoras. Não representam análise acústica nem
  // permitem afirmar o estado emocional real de quem está falando.
  const RULES = [
    { label: "POSSÍVEL RAIVA", confidence: 0.52, patterns: [
      /\b(cale a boca|sai daqui|que inferno|estou furioso|estou furiosa|eu te odeio|não aguento mais)\b/i,
      /\b(shut up|get out|i hate you|damn it|i'm furious|i am furious)\b/i
    ]},
    { label: "POSSÍVEL TRISTEZA", confidence: 0.48, patterns: [
      /\b(não aguento|estou sozinho|estou sozinha|sinto sua falta|me desculpa|perdi tudo)\b/i,
      /\b(i miss you|i'm alone|i am alone|i'm sorry|i lost everything)\b/i
    ]},
    { label: "POSSÍVEL SURPRESA", confidence: 0.50, patterns: [
      /\b(não acredito|o que|meu deus|não pode ser|sério mesmo)\b/i,
      /\b(no way|i can't believe|what the hell|oh my god|are you serious)\b/i
    ]},
    { label: "POSSÍVEL ALEGRIA", confidence: 0.46, patterns: [
      /\b(conseguimos|eu te amo|que maravilha|estou feliz|isso é incrível)\b/i,
      /\b(we did it|i love you|that's amazing|i'm so happy|i am so happy)\b/i
    ]},
    { label: "POSSÍVEL MEDO", confidence: 0.50, patterns: [
      /\b(tem alguém|estou com medo|me ajuda|cuidado|ele está aqui|ela está aqui)\b/i,
      /\b(someone is here|i'm scared|i am scared|help me|be careful|he's here|she's here)\b/i
    ]}
  ];

  function analyzeText(value) {
    const text = String(value || "").replace(/\s+/g, " ").trim();
    if (!text) return null;

    for (const rule of RULES) {
      if (rule.patterns.some((pattern) => pattern.test(text))) {
        return {
          label: rule.label,
          confidence: rule.confidence,
          source: "lexical",
          disclaimer: "pista textual experimental"
        };
      }
    }
    return null;
  }

  const api = Object.freeze({ analyzeText });
  root.VozualHeuristics = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof globalThis !== "undefined" ? globalThis : window);
