"""Diarização opcional: agrupa trechos de voz por identidade acústica na sessão.

Os IDs S1, S2... são locais ao arquivo e não identificam pessoas reais.
O backend pyannote só é carregado quando o usuário ativa explicitamente
a opção --diarization pyannote.
"""
from __future__ import annotations

import os
import inspect
from collections import defaultdict

from .model import Cue


def assign_speakers(cues: list[Cue], tracks: list[tuple[float, float, str]], min_coverage: float = 0.15) -> None:
    """Atribui a cada cue o falante com maior sobreposição temporal.

    IDs do modelo são renomeados deterministicamente pela primeira aparição.
    Rótulos já presentes na transcrição são preservados.
    """
    ordered = sorted(tracks, key=lambda item: (item[0], item[1], item[2]))
    labels: dict[str, str] = {}
    for start, end, raw_label in ordered:
        if raw_label not in labels:
            labels[raw_label] = f"S{len(labels) + 1}"

    for cue in cues:
        if cue.speaker:
            continue
        duration = max(cue.end - cue.start, 1e-6)
        overlaps: dict[str, float] = defaultdict(float)
        for start, end, raw_label in tracks:
            overlap = max(0.0, min(cue.end, end) - max(cue.start, start))
            if overlap > 0:
                overlaps[raw_label] += overlap
        if not overlaps:
            continue
        raw_label, overlap = max(overlaps.items(), key=lambda item: (item[1], labels[item[0]]))
        coverage = min(1.0, overlap / duration)
        if coverage >= min_coverage:
            cue.speaker = labels[raw_label]
            cue.context["diarization"] = {"backend": "pyannote", "cluster": raw_label, "coverage": round(coverage, 3)}
        else:
            cue.context["diarization"] = {"backend": "pyannote", "status": "insufficient_overlap", "coverage": round(coverage, 3)}


def diarize(cues: list[Cue], waveform, sample_rate: int, backend: str = "pyannote") -> None:
    """Executa diarização e aplica os clusters às legendas."""
    if backend != "pyannote":
        raise ValueError(f"backend de diarização desconhecido: {backend}")
    token = os.environ.get("HF_TOKEN")
    if not token:
        raise RuntimeError("Diarização pyannote requer HF_TOKEN. Configure um token Hugging Face com acesso ao modelo pyannote/speaker-diarization-3.1.")
    try:
        import torch
        from pyannote.audio import Pipeline
    except ImportError as exc:  # pragma: no cover - depende do extra opcional
        raise RuntimeError("pyannote.audio não instalado. Rode pip install vozual[diarization].") from exc

    try:
        loader_kwargs = {"token": token} if "token" in inspect.signature(Pipeline.from_pretrained).parameters else {"use_auth_token": token}
        pipeline = Pipeline.from_pretrained("pyannote/speaker-diarization-3.1", **loader_kwargs)
        output = pipeline({"waveform": torch.as_tensor(waveform, dtype=torch.float32).unsqueeze(0), "sample_rate": sample_rate})
    except Exception as exc:
        raise RuntimeError("Falha ao carregar/executar pyannote. Verifique o HF_TOKEN e aceite as condições de acesso ao modelo no Hugging Face.") from exc

    annotation = getattr(output, "speaker_diarization", output)
    tracks = [(float(segment.start), float(segment.end), str(label)) for segment, _, label in annotation.itertracks(yield_label=True)]
    assign_speakers(cues, tracks)
