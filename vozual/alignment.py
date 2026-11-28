"""Alinhamento forçado opcional de palavras com WhisperX.

Não transcreve nem reescreve o texto: ajusta os tempos de palavras já existentes
no SRT usando o áudio. O backend só é carregado quando solicitado.
"""
from __future__ import annotations

from pathlib import Path

from .model import Cue, Word


def apply_aligned_words(cues: list[Cue], aligned_segments: list[dict]) -> int:
    """Aplica timestamps retornados pelo alinhador, preservando cues/texto.

    Retorna a quantidade de palavras que receberam timestamps reais.
    """
    updated = 0
    for cue, segment in zip(cues, aligned_segments):
        aligned = segment.get("words") or []
        if not aligned:
            cue.context["alignment"] = {"status": "no_word_timestamps", "backend": "whisperx"}
            continue
        words = []
        for item in aligned:
            token = str(item.get("word", "")).strip()
            start, end = item.get("start"), item.get("end")
            if not token or start is None or end is None or float(end) <= float(start):
                continue
            score = item.get("score")
            confidence = max(0.0, min(1.0, float(score))) if score is not None else 0.0
            words.append(Word(text=token, start=float(start), end=float(end), confidence=confidence))
        if words:
            cue.words = words
            cue.context["alignment"] = {
                "status": "aligned", "backend": "whisperx",
                "word_count": len(words),
                "mean_score": round(sum(w.confidence for w in words) / len(words), 3),
            }
            updated += len(words)
        else:
            cue.context["alignment"] = {"status": "no_valid_word_timestamps", "backend": "whisperx"}
    return updated


def align_srt(cues: list[Cue], media_path: str | Path, language: str, device: str = "cpu") -> int:
    """Alinha palavras de cues existentes; requer o extra opcional whisperx."""
    if not language:
        raise ValueError("Informe --language para alinhar um SRT com WhisperX.")
    try:
        import whisperx
    except ImportError as exc:  # pragma: no cover - extra opcional
        raise RuntimeError("WhisperX não instalado. Rode pip install vozual[alignment].") from exc

    try:
        audio = whisperx.load_audio(str(media_path))
        model_a, metadata = whisperx.load_align_model(language_code=language.split("-")[0], device=device)
        segments = [{"start": cue.start, "end": cue.end, "text": cue.text} for cue in cues]
        result = whisperx.align(segments, model_a, metadata, audio, device, return_char_alignments=False)
    except Exception as exc:
        raise RuntimeError(f"Falha no alinhamento WhisperX: {exc}") from exc
    return apply_aligned_words(cues, result.get("segments", []))
