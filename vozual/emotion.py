"""Emoção da fala: um backend heurístico (sempre disponível) e um backend
opcional com emotion2vec (modelo de Speech Emotion Recognition).

Rótulos canônicos do .vzl:
  neutral, shouting, whispering, trembling,
  angry, happy, sad, fearful, surprised, disgusted
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Protocol

import numpy as np

from .model import Cue

LABELS = ["neutral", "shouting", "whispering", "trembling", "angry", "happy", "sad", "fearful", "surprised", "disgusted"]


@dataclass
class EmotionResult:
    label: str
    arousal: float
    valence: float
    confidence: float


class EmotionBackend(Protocol):
    name: str

    def predict(self, cue: Cue, y: Optional[np.ndarray], sr: int) -> EmotionResult: ...


class HeuristicEmotion:
    """Deduz a emoção só da prosódia já extraída. Não sabe valência
    (positivo/negativo), mas acerta bem arousal e os três estados mais
    visíveis para a legenda: grito, sussurro e voz trêmula."""

    name = "heuristic"

    def predict(self, cue: Cue, y: Optional[np.ndarray] = None, sr: int = 16000) -> EmotionResult:
        if not cue.words:
            return EmotionResult("neutral", 0.3, 0.0, 0.2)
        loud = float(np.mean([w.loudness for w in cue.words]))
        peak = float(np.max([w.loudness for w in cue.words]))
        pitch = float(np.mean([w.pitch for w in cue.words]))
        tremor = float(np.percentile([w.tremor for w in cue.words], 75))
        rate = float(np.mean([w.rate for w in cue.words]))

        arousal = float(np.clip(0.45 + 0.35 * loud + 0.15 * max(pitch, 0) + 0.10 * rate + 0.20 * tremor, 0.0, 1.0))

        if peak > 0.6 and loud > 0.3:
            return EmotionResult("shouting", max(arousal, 0.8), 0.0, min(1.0, 0.5 + loud / 2))
        if loud < -0.45:
            return EmotionResult("whispering", min(arousal, 0.35), 0.0, min(1.0, 0.5 - loud / 2))
        if tremor > 0.45:
            return EmotionResult("trembling", arousal, -0.3, min(1.0, tremor))
        return EmotionResult("neutral", arousal, 0.0, 0.5)


class Emotion2VecEmotion:
    """Backend com emotion2vec+ via FunASR. Requer ``pip install vozual[emotion]``.
    Mapeia as 9 classes do modelo para os rótulos canônicos."""

    name = "emotion2vec"
    _MAP = {
        "angry": ("angry", 0.85, -0.7), "disgusted": ("disgusted", 0.55, -0.6), "fearful": ("fearful", 0.75, -0.6),
        "happy": ("happy", 0.65, 0.8), "neutral": ("neutral", 0.35, 0.0), "other": ("neutral", 0.4, 0.0),
        "sad": ("sad", 0.25, -0.7), "surprised": ("surprised", 0.8, 0.3), "unknown": ("neutral", 0.4, 0.0),
    }

    def __init__(self, model: str = "iic/emotion2vec_plus_base"):
        try:
            from funasr import AutoModel
        except ImportError as e:  # pragma: no cover
            raise RuntimeError("funasr não instalado. Rode `pip install 'vozual[emotion]'`.") from e
        self._model = AutoModel(model=model, disable_update=True)
        self._fallback = HeuristicEmotion()

    def predict(self, cue: Cue, y: Optional[np.ndarray], sr: int) -> EmotionResult:
        if y is None or cue.duration < 0.3:
            return self._fallback.predict(cue, y, sr)
        seg = y[int(cue.start * sr): int(cue.end * sr)]
        res = self._model.generate(seg, granularity="utterance", extract_embedding=False, fs=sr)
        if not res:
            return self._fallback.predict(cue, y, sr)
        labels, scores = res[0]["labels"], res[0]["scores"]
        i = int(np.argmax(scores))
        raw = str(labels[i]).split("/")[-1].strip().lower()
        label, arousal, valence = self._MAP.get(raw, ("neutral", 0.4, 0.0))
        heur = self._fallback.predict(cue, y, sr)
        # Grito e sussurro são acústicos, não semânticos: a heurística manda neles.
        if heur.label in ("shouting", "whispering") and heur.confidence > 0.7:
            label = heur.label
        return EmotionResult(label, float(0.5 * arousal + 0.5 * heur.arousal), valence, float(scores[i]))


def get_backend(name: str) -> EmotionBackend:
    if name == "heuristic":
        return HeuristicEmotion()
    if name == "emotion2vec":
        return Emotion2VecEmotion()
    raise ValueError(f"backend de emoção desconhecido: {name}")
