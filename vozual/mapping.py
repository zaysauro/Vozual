"""Mapeamento prosódia -> aparência. Esta é a parte "de design" do Vozual.

O player web (player/vozual-player.js) implementa EXATAMENTE as mesmas
regras em JavaScript; mude os dois juntos. Veja docs/MAPPING.md.
"""

from __future__ import annotations

from dataclasses import dataclass

from .model import Word

EMOTION_COLORS = {
    "neutral": "#FFFFFF",
    "shouting": "#FF5A3C",
    "whispering": "#A9C4FF",
    "trembling": "#C9A6FF",
    "angry": "#FF4D4D",
    "happy": "#FFD54A",
    "sad": "#7FA7FF",
    "fearful": "#B388FF",
    "surprised": "#FFA940",
    "disgusted": "#8BC34A",
}


@dataclass
class Visual:
    scale: float  # multiplicador de tamanho da fonte
    weight: int  # peso tipográfico 300..900
    tremor_px: float  # amplitude do tremor em px (a 1080p)
    letter_spacing_em: float  # espaçamento entre letras
    color: str  # cor hex


def visual_for(word: Word, emotion: str = "neutral", intensity: float = 1.0) -> Visual:
    """intensity = 1.0 é o padrão; o usuário pode baixar (0.3) ou subir (2.0)."""
    loud = word.loudness * intensity
    if loud >= 0:
        scale = 1.0 + 0.7 * min(loud, 1.5)  # grito -> até 2.05x
    else:
        scale = 1.0 + 0.4 * max(loud, -1.0)  # sussurro -> até 0.6x
    weight = int(round(400 + 300 * max(min(loud, 1.0), 0.0) - 100 * max(-loud, 0.0)))
    weight = max(300, min(900, weight))
    tremor_px = round(5.0 * min(word.tremor * intensity, 1.0), 2)
    letter_spacing_em = round(0.12 * max(-word.rate, 0.0) * intensity, 3)  # fala arrastada abre as letras
    color = EMOTION_COLORS.get(emotion, "#FFFFFF")
    return Visual(round(scale, 3), weight, tremor_px, letter_spacing_em, color)
