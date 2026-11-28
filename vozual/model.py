"""Modelo de dados do formato .vzl (Vozual Living Subtitles).

Um documento .vzl é a fonte da verdade do projeto: dele saem o .srt plano,
o .ass para queimar no vídeo e o que o player web renderiza.
"""
from __future__ import annotations
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Optional

VZL_VERSION = "0.1"


@dataclass
class Word:
    text: str
    start: float
    end: float
    loudness: float = 0.0
    pitch: float = 0.0
    tremor: float = 0.0
    rate: float = 0.0
    confidence: float = 1.0

    @property
    def duration(self) -> float:
        return max(0.0, self.end - self.start)


@dataclass
class Cue:
    id: int
    start: float
    end: float
    words: list[Word] = field(default_factory=list)
    speaker: Optional[str] = None
    emotion: str = "neutral"
    arousal: float = 0.0
    valence: float = 0.0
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
    start: float
    end: float
    label: str
    description: str
    confidence: float = 0.0
    intensity: float = 0.5


@dataclass
class Speaker:
    id: str
    name: Optional[str] = None
    baseline: dict[str, float] = field(default_factory=dict)


@dataclass
class Document:
    media: dict[str, Any] = field(default_factory=dict)
    language: Optional[str] = None
    speakers: list[Speaker] = field(default_factory=list)
    cues: list[Cue] = field(default_factory=list)
    events: list[SoundEvent] = field(default_factory=list)
    generator: dict[str, Any] = field(default_factory=dict)
    version: str = VZL_VERSION

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        for cue, raw in zip(self.cues, d["cues"]):
            raw["text"] = cue.text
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
    allowed = set(cls.__dataclass_fields__)
    return {k: v for k, v in raw.items() if k in allowed}
