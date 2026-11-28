"""Gera uma demo sintética com a voz do macOS (`say`) para testar o Vozual.

Cria examples/demo.wav e examples/demo.transcript.srt com uma fala normal,
um grito, um sussurro, uma voz trêmula e uma porta batendo. Depois rode:

    vozual analyze examples/demo.wav --srt examples/demo.transcript.srt
    vozual play examples/demo.vzl.json
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 16000
VOICE = "Luciana"
HERE = Path(__file__).resolve().parent

# (texto, ganho, efeito)
SCRIPT = [
    ("Oi, tudo bem? Que bom te ver por aqui.", 1.0, None),
    ("Sai daqui agora! Eu já falei!", 4.0, "shout"),
    ("não... por favor, não faz isso", 0.12, None),
    ("eu... eu estou com muito medo", 1.0, "tremor"),
    ("__door__", 1.0, "door"),
    ("Ufa. Passou. Tá tudo bem agora.", 1.0, None),
]


def say(text: str, tmp: Path) -> np.ndarray:
    out = tmp / "p.aiff"
    subprocess.run(["say", "-v", VOICE, "-o", str(out), text], check=True)
    y, sr = sf.read(out, dtype="float32", always_2d=True)
    y = y.mean(axis=1)
    if sr != SR:
        import librosa

        y = librosa.resample(y, orig_sr=sr, target_sr=SR)
    return y.astype(np.float32)


def tremor(y: np.ndarray, hz: float = 6.0, depth: float = 0.07) -> np.ndarray:
    """Modula pitch e andamento em ~6 Hz reamostrando com velocidade variável,
    e o volume em ±5 dB. Aproxima uma voz trêmula."""
    n = len(y)
    t = np.arange(n) / SR
    rate = 1.0 + depth * np.sin(2 * np.pi * hz * t)
    pos = np.cumsum(rate)
    pos = pos / pos[-1] * (n - 1)
    out = np.interp(pos, np.arange(n), y)
    amp = 10 ** ((4.0 * np.sin(2 * np.pi * hz * t + 1.0)) / 20)
    return (out * amp).astype(np.float32)


def door_slam() -> np.ndarray:
    rng = np.random.default_rng(7)
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    noise = rng.normal(size=n)
    # ressonância grave + ruído com decaimento rápido
    body = np.sin(2 * np.pi * 85 * t) * np.exp(-t * 18)
    hit = noise * np.exp(-t * 35)
    y = 0.9 * (0.6 * hit + 0.8 * body)
    return (y / np.max(np.abs(y)) * 0.95).astype(np.float32)


def srt_time(t: float) -> str:
    h, rem = divmod(int(t), 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d},{int(round((t - int(t)) * 1000)):03d}"


def main() -> int:
    if shutil.which("say") is None:
        print("Este gerador usa o comando `say` do macOS.", file=sys.stderr)
        return 1
    parts: list[np.ndarray] = [np.zeros(int(0.5 * SR), dtype=np.float32)]
    cues: list[tuple[float, float, str]] = []
    t = 0.5
    with tempfile.TemporaryDirectory() as tmpd:
        tmp = Path(tmpd)
        for text, gain, fx in SCRIPT:
            if fx == "door":
                y = door_slam()
            else:
                y = say(text, tmp)
                if fx == "tremor":
                    y = tremor(y)
                if fx == "shout":
                    y = np.tanh(y * gain * 1.5) * 0.98  # saturação leve, como um grito
                else:
                    y = y * gain
                dur = len(y) / SR
                cues.append((t, t + dur, text))
            parts.append(y.astype(np.float32))
            t += len(y) / SR
            gap = np.zeros(int(0.45 * SR), dtype=np.float32)
            parts.append(gap)
            t += len(gap) / SR

    y = np.concatenate(parts)
    y = y / max(1.0, np.max(np.abs(y)))
    sf.write(HERE / "demo.wav", y, SR, subtype="PCM_16")
    srt = "\n".join(f"{i}\n{srt_time(s)} --> {srt_time(e)}\n{text}\n" for i, (s, e, text) in enumerate(cues, 1))
    (HERE / "demo.transcript.srt").write_text(srt, encoding="utf-8")
    print(f"gerado: {HERE / 'demo.wav'} ({len(y) / SR:.1f}s) e demo.transcript.srt ({len(cues)} blocos)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
