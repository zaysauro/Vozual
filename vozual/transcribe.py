"""Fontes de transcrição: Whisper (com tempo por palavra) ou um .srt existente."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

from .model import Cue, Word

_TIME_RE = re.compile(r"(\d+):(\d\d):(\d\d)[,.](\d{1,3})")


def _parse_time(s: str) -> float:
    m = _TIME_RE.search(s)
    if not m:
        raise ValueError(f"tempo SRT inválido: {s!r}")
    h, mi, se, ms = m.groups()
    return int(h) * 3600 + int(mi) * 60 + int(se) + int(ms.ljust(3, "0")) / 1000.0


def load_srt(path: str | Path) -> list[Cue]:
    """Lê um .srt e espalha as palavras no tempo do bloco, proporcionalmente
    ao número de caracteres. É uma aproximação: para tempo real por palavra,
    use o Whisper (``transcribe_whisper``)."""
    text = Path(path).read_text(encoding="utf-8-sig")
    blocks = re.split(r"\n\s*\n", text.strip())
    cues: list[Cue] = []
    for block in blocks:
        lines = [l.rstrip() for l in block.splitlines() if l.strip()]
        if len(lines) < 2:
            continue
        if "-->" not in lines[0] and len(lines) >= 3 and "-->" in lines[1]:
            lines = lines[1:]
        if "-->" not in lines[0]:
            continue
        a, b = lines[0].split("-->")
        start, end = _parse_time(a), _parse_time(b)
        body = " ".join(lines[1:])
        body = re.sub(r"<[^>]+>", "", body)  # tira tags de formatação
        speaker = None
        m = re.match(r"^\s*[\[(]?([A-ZÁ-Ú][\w\s]{0,24}?)[\])]?:\s+(.*)$", body)
        if m:
            speaker, body = m.group(1).strip(), m.group(2)
        cues.append(Cue(id=len(cues) + 1, start=start, end=end, speaker=speaker, words=spread_words(body, start, end)))
    return cues


def spread_words(text: str, start: float, end: float) -> list[Word]:
    tokens = text.split()
    if not tokens:
        return []
    weights = [len(t) + 1 for t in tokens]  # +1 pelo espaço/pausa
    total = float(sum(weights))
    dur = max(end - start, 0.05)
    words, t = [], start
    for tok, w in zip(tokens, weights):
        d = dur * w / total
        words.append(Word(text=tok, start=round(t, 3), end=round(t + d, 3)))
        t += d
    return words


def transcribe_whisper(
    audio_path: str | Path,
    model_size: str = "base",
    language: Optional[str] = None,
    device: str = "auto",
    compute_type: str = "int8",
) -> tuple[list[Cue], Optional[str]]:
    """Transcreve com faster-whisper e tempo por palavra. Requer
    ``pip install vozual[whisper]``. Retorna (cues, idioma detectado)."""
    try:
        from faster_whisper import WhisperModel
    except ImportError as e:  # pragma: no cover
        raise RuntimeError(
            "faster-whisper não instalado. Rode `pip install 'vozual[whisper]'` "
            "ou passe um .srt existente com --srt."
        ) from e

    model = WhisperModel(model_size, device=device, compute_type=compute_type)
    segments, info = model.transcribe(str(audio_path), language=language, word_timestamps=True, vad_filter=True)
    cues: list[Cue] = []
    for seg in segments:
        words = [
            Word(text=w.word.strip(), start=float(w.start), end=float(w.end), confidence=float(w.probability or 1.0))
            for w in (seg.words or [])
            if w.word.strip()
        ]
        if not words:
            words = spread_words(seg.text.strip(), float(seg.start), float(seg.end))
        cues.append(Cue(id=len(cues) + 1, start=float(seg.start), end=float(seg.end), words=words))
    return cues, getattr(info, "language", language)
