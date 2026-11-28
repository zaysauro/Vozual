"""Carregamento de áudio: qualquer mídia que o ffmpeg leia vira mono float32."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

TARGET_SR = 16000


def load_audio(path: str | Path, sr: int = TARGET_SR) -> tuple[np.ndarray, int]:
    """Retorna (sinal mono float32 em -1..1, taxa de amostragem).

    Arquivos WAV/FLAC/OGG são lidos direto; qualquer outra coisa (mp4, mkv,
    mp3, ...) passa pelo ffmpeg, que precisa estar no PATH.
    """
    path = Path(path)
    if path.suffix.lower() in {".wav", ".flac", ".ogg"}:
        y, file_sr = sf.read(path, dtype="float32", always_2d=True)
        y = y.mean(axis=1)
        if file_sr != sr:
            import librosa

            y = librosa.resample(y, orig_sr=file_sr, target_sr=sr)
        return y.astype(np.float32), sr

    if shutil.which("ffmpeg") is None:
        raise RuntimeError(
            f"ffmpeg não encontrado no PATH; necessário para ler {path.suffix}. "
            "Instale com `brew install ffmpeg` ou converta para .wav antes."
        )
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "audio.wav"
        cmd = [
            "ffmpeg", "-nostdin", "-loglevel", "error", "-y",
            "-i", str(path), "-vn", "-ac", "1", "-ar", str(sr),
            "-f", "wav", str(wav),
        ]
        subprocess.run(cmd, check=True)
        y, _ = sf.read(wav, dtype="float32", always_2d=True)
        return y.mean(axis=1).astype(np.float32), sr


def media_duration(y: np.ndarray, sr: int) -> float:
    return float(len(y)) / float(sr)
