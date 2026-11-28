"""Modelo de dados do formato .vzl (Vozual Living Subtitles).

Um documento .vzl é a fonte da verdade do projeto: dele saem o .srt plano,
o .ass para queimar no vídeo e o que o player web renderiza.

Todas as medidas prosódicas são RELATIVAS ao falante (baseline), nunca
absolutas, para que uma voz naturalmente alta não apareça gritando sempre.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Optional

VZL_VERSION = "0.1"


@dataclass
class Word:
    """Uma palavra falada e suas características prosódicas relativas."""

    text: str
    start: float
    end: float
    loudness: float = 0.0  # -1 (sussurro) .. 0 (normal) .. 1 (grito)
    pitch: float = 0.0  # -1 (uma oitava abaixo) .. 0 .. 1 (uma oitava acima)
    tremor: float = 0.0  # 0 (voz firme) .. 1 (voz muito trêmula)
    rate: float = 0.0  # -1 (arrastado) .. 0 .. 1 (acelerado)
    confidence: float = 1.0

    @property
    def duration(self) -> float:
        return max(0.0, self.end - self.start)


@dataclass
class Cue:
    """Um bloco de legenda (equivalente a uma entrada do .srt)."""

    id: int
    start: float
    end: float
    words: list[Word] = field(default_factory=list)
    speaker: Optional[str] = None
    emotion: str = "neutral"
    arousal: float = 0.0  # 0 (calmo) .. 1 (muito ativado)
    valence: float = 0.0  # -1 (negativo) .. 0 .. 1 (positivo)
    emotion_confidence: float = 0.0
    # Evidências semânticas e multimodais opcionais; preserva compatibilidade.
    context: dict[str, Any] = field(default_factory=dict)

    @property
    def text(self) -> str:
        return " ".join(w.text for w in self.words).strip()

    @property
    def duration(self) -> float:
        return max(0.0, self.end - self.start)


@dataclass
class SoundEvent:
    """Som ambiental ou efeito sonoro não verbal."""

    start: float
    end: float
    label: str  # identificador estável, ex.: "door_slam", "applause", "music"
    description: str  # texto exibido, ex.: "porta batendo"
    confidence: float = 0.0
    intensity: float = 0.5  # 0..1, relativo ao programa


@dataclass
class Speaker:
    id: str
    name: Optional[str] = None
    baseline: dict[str, float] = field(default_factory=dict)
    # baseline guarda, por exemplo: loudness_db_median, loudness_db_p95,
    # loudness_db_p10, pitch_hz_median, chars_per_second_median


@dataclass
class Document:
    media: dict[str, Any] = field(default_factory=dict)
    language: Optional[str] = None
    speakers: list[Speaker] = field(default_factory=list)
    cues: list[Cue] = field(default_factory=list)
    events: list[SoundEvent] = field(default_factory=list)
    generator: dict[str, Any] = field(default_factory=dict)
    version: str = VZL_VERSION

    # ------------------------------------------------------------------ io
    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        for cue, raw in zip(self.cues, d["cues"]):
            raw["text"] = cue.text  # redundante, mas facilita leitura humana
        return d

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)

    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.write_text(self.to_json(), encoding="utf-8")
        return path

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Document":
        cues = []
        for c in d.get("cues", []):
            words = [Word(**_pick(w, Word)) for w in c.get("words", [])]
            cue_kwargs = _pick(c, Cue)
            cue_kwargs["words"] = words
            cues.append(Cue(**cue_kwargs))
        return cls(
            media=d.get("media", {}),
            language=d.get("language"),
            speakers=[Speaker(**_pick(s, Speaker)) for s in d.get("speakers", [])],
            cues=cues,
            events=[SoundEvent(**_pick(e, SoundEvent)) for e in d.get("events", [])],
            generator=d.get("generator", {}),
            version=d.get("version", VZL_VERSION),
        )

    @classmethod
    def load(cls, path: str | Path) -> "Document":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


def _pick(raw: dict[str, Any], cls: type) -> dict[str, Any]:
    """Mantém só as chaves que a dataclass aceita (ignora campos extras)."""
    allowed = set(cls.__dataclass_fields__)  # type: ignore[attr-defined]
    return {k: v for k, v in raw.items() if k in allowed}
