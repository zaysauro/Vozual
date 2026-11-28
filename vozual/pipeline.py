"""Orquestra a análise completa: mídia -> Document (.vzl)."""
from __future__ import annotations
import time
from pathlib import Path
from typing import Optional

from . import __version__
from .alignment import align_srt
from .audio import load_audio, media_duration
from .diarization import diarize
from .emotion import get_backend as emotion_backend
from .events import get_backend as event_backend
from .fusion import fuse_emotion
from .model import Cue, Document, Speaker
from .prosody import compute_baseline, extract_frames, smooth_words, word_prosody
from .transcribe import load_srt, transcribe_whisper


def analyze(
    media: str | Path,
    srt: Optional[str | Path] = None,
    whisper_model: str = "base",
    language: Optional[str] = None,
    emotion: str = "heuristic",
    events: str = "energy",
    diarization: str = "none",
    smooth: bool = True,
    log=print,
    alignment: str = "none",
) -> Document:
    t0 = time.time()
    media = Path(media)
    log(f"[vozual] lendo áudio de {media.name}")
    y, sr = load_audio(media)
    duration = media_duration(y, sr)

    if srt:
        log(f"[vozual] usando transcrição de {Path(srt).name}")
        cues = load_srt(srt)
        detected = language
    else:
        log(f"[vozual] transcrevendo com Whisper ({whisper_model})")
        cues, detected = transcribe_whisper(media, model_size=whisper_model, language=language)
    log(f"[vozual] {len(cues)} blocos, {sum(len(c.words) for c in cues)} palavras")

    if alignment != "none":
        if alignment != "whisperx":
            raise ValueError(f"backend de alinhamento desconhecido: {alignment}")
        if not srt:
            log("[vozual] alinhamento ignorado: a transcrição Whisper já fornece timestamps por palavra")
        else:
            log("[vozual] alinhando palavras com WhisperX")
            aligned_count = align_srt(cues, media, detected or language or "", device="cpu")
            log(f"[vozual] {aligned_count} palavras alinhadas")

    if diarization != "none":
        log(f"[vozual] diarização: {diarization}")
        diarize(cues, y, sr, backend=diarization)

    log("[vozual] extraindo prosódia (volume, pitch, tremor)")
    frames = extract_frames(y, sr)
    speakers = _assign_prosody(cues, frames)

    hybrid = emotion == "hybrid"
    acoustic_name = "heuristic" if hybrid else emotion
    log(f"[vozual] emoção: {emotion}" + (" (fusão acústica + texto)" if hybrid else ""))
    emo = emotion_backend(acoustic_name)
    for cue in cues:
        r = emo.predict(cue, y, sr)
        if hybrid:
            r = fuse_emotion(cue, r, detected or language)
        cue.emotion = r.label
        cue.arousal = round(r.arousal, 3)
        cue.valence = round(r.valence, 3)
        cue.emotion_confidence = round(r.confidence, 3)

    log(f"[vozual] eventos sonoros: {events}")
    evs = event_backend(events).detect(y, sr, frames, cues)

    if smooth:
        for cue in cues:
            if len(cue.words) >= 3:
                for attr in ("loudness", "tremor"):
                    vals = smooth_words([getattr(w, attr) for w in cue.words])
                    for w, v in zip(cue.words, vals):
                        setattr(w, attr, v)

    doc = Document(
        media={"path": media.name, "duration": round(duration, 3), "sample_rate": sr},
        language=detected, speakers=speakers, cues=cues, events=evs,
        generator={
            "name": "vozual", "version": __version__,
            "transcription": "srt" if srt else f"faster-whisper:{whisper_model}",
            "emotion": emo.name if not hybrid else "hybrid(heuristic+lexicon)",
            "events": events, "diarization": diarization, "alignment": alignment,
            "elapsed_s": round(time.time() - t0, 2),
        },
    )
    log(f"[vozual] pronto em {time.time() - t0:.1f}s")
    return doc


def _assign_prosody(cues: list[Cue], frames) -> list[Speaker]:
    by_speaker: dict[str, list[Cue]] = {}
    for c in cues:
        by_speaker.setdefault(c.speaker or "S1", []).append(c)
    speakers: list[Speaker] = []
    for sid, scues in by_speaker.items():
        spans = [(c.start, c.end) for c in scues]
        cps = [len(w.text) / max(w.duration, 0.04) for c in scues for w in c.words]
        base = compute_baseline(frames, spans, cps)
        for c in scues:
            for w in c.words:
                p = word_prosody(frames, w.start, w.end, len(w.text), base)
                w.loudness, w.pitch, w.tremor, w.rate = p.loudness, p.pitch, p.tremor, p.rate
        speakers.append(Speaker(id=sid, name=None if sid == "S1" else sid, baseline=base.as_dict()))
    return speakers
