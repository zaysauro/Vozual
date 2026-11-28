"""Fusão conservadora de evidências acústicas e linguísticas."""
from __future__ import annotations
from .context import analyze_text
from .emotion import EmotionResult
from .model import Cue

ACOUSTIC_PRIORITY = {"shouting", "whispering", "trembling"}


def fuse_emotion(cue: Cue, acoustic: EmotionResult, language: str | None = None) -> EmotionResult:
    """Combina acústica e texto sem deixar léxico substituir sinais físicos."""
    semantic = analyze_text(cue.text, language)
    cue.context = {
        "semantic_label": semantic.label,
        "semantic_confidence": round(semantic.confidence, 3),
        "semantic_evidence": semantic.evidence,
        "sarcasm_candidate": semantic.sarcasm_candidate,
        "fusion": "acoustic_priority",
    }
    if acoustic.label in ACOUSTIC_PRIORITY and acoustic.confidence >= 0.65:
        return acoustic
    if semantic.label == "neutral" or semantic.confidence < 0.35:
        return acoustic
    valence = 0.65 * acoustic.valence + 0.35 * semantic.valence
    # A pista lexical pode complementar acústica neutra mesmo com confiança
    # conservadora (0.37 para uma única palavra); não deve dominar a acústica.
    if acoustic.label == "neutral" and semantic.confidence >= 0.35:
        return EmotionResult(semantic.label, acoustic.arousal, valence, min(0.6, semantic.confidence))
    if acoustic.label == semantic.label:
        return EmotionResult(acoustic.label, acoustic.arousal, valence,
                             min(0.95, max(acoustic.confidence, semantic.confidence)))
    cue.context["fusion"] = "conflicting_evidence"
    return EmotionResult(acoustic.label, acoustic.arousal, valence, min(acoustic.confidence, 0.55))
