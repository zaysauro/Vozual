"""Sons ambientais e efeitos sonoros (não verbais).

Backends:
  none   : não detecta nada.
  energy : heurístico. Marca trechos com energia fora da fala como "som".
  panns  : classificador AudioSet (PANNs). Requer ``pip install vozual[events]``.
"""

from __future__ import annotations

from typing import Optional, Protocol

import numpy as np

from .model import Cue, SoundEvent
from .prosody import FrameFeatures

# Rótulos AudioSet mais úteis para legendas, com descrição em português.
AUDIOSET_PT = {
    "Music": ("music", "música"), "Applause": ("applause", "aplausos"), "Laughter": ("laughter", "risos"),
    "Crying, sobbing": ("crying", "choro"), "Scream": ("scream", "grito"), "Door": ("door", "porta"),
    "Slam": ("door_slam", "porta batendo"), "Knock": ("knock", "batidas"), "Gunshot, gunfire": ("gunshot", "tiro"),
    "Explosion": ("explosion", "explosão"), "Siren": ("siren", "sirene"), "Alarm": ("alarm", "alarme"),
    "Telephone bell ringing": ("phone", "telefone tocando"), "Dog": ("dog", "cachorro latindo"),
    "Thunder": ("thunder", "trovão"), "Rain": ("rain", "chuva"), "Wind": ("wind", "vento"),
    "Vehicle": ("vehicle", "veículo"), "Car": ("car", "carro"), "Engine": ("engine", "motor"),
    "Glass": ("glass", "vidro quebrando"), "Footsteps": ("footsteps", "passos"), "Crowd": ("crowd", "multidão"),
    "Cheering": ("cheering", "torcida"), "Bell": ("bell", "sino"), "Water": ("water", "água"),
    "Breathing": ("breathing", "respiração"), "Gasp": ("gasp", "suspiro"), "Sigh": ("sigh", "suspiro"),
}


class EventBackend(Protocol):
    name: str

    def detect(self, y: np.ndarray, sr: int, frames: FrameFeatures, cues: list[Cue]) -> list[SoundEvent]: ...


class NoEvents:
    name = "none"

    def detect(self, y, sr, frames, cues):
        return []


class EnergyEvents:
    """Encontra trechos fora das legendas com energia comparável à fala.
    Não sabe O QUE é o som, só que existe: descreve como "som"."""

    name = "energy"

    def __init__(self, min_duration: float = 0.06, margin_db: float = 8.0, display_min: float = 0.8):
        self.min_duration = min_duration  # sons impulsivos (porta, tiro) duram pouco
        self.margin_db = margin_db
        self.display_min = display_min  # mas o aviso precisa ficar legível na tela

    def detect(self, y, sr, frames: FrameFeatures, cues: list[Cue]) -> list[SoundEvent]:
        speech = np.zeros(len(frames.times), dtype=bool)
        for c in cues:
            speech[frames.index_range(c.start - 0.1, c.end + 0.1)] = True
        if speech.any():
            ref = float(np.median(frames.rms_db[speech & frames.voiced])) if (speech & frames.voiced).any() else float(np.median(frames.rms_db[speech]))
        else:
            ref = float(np.percentile(frames.rms_db, 90))
        floor = float(np.percentile(frames.rms_db, 10))
        thr = max(ref - self.margin_db, floor + 12.0)
        active = (~speech) & (frames.rms_db > thr)

        events: list[SoundEvent] = []
        i, n = 0, len(active)
        while i < n:
            if not active[i]:
                i += 1
                continue
            j = i
            while j < n and (active[j] or (j + 15 < n and active[j + 1: j + 15].any())):
                j += 1
            start, end = float(frames.times[i]), float(frames.times[min(j, n - 1)])
            if end - start >= self.min_duration:
                peak = float(np.max(frames.rms_db[i:j]))
                intensity = float(np.clip((peak - thr) / 20.0 + 0.4, 0.1, 1.0))
                shown_end = max(end, start + self.display_min)
                events.append(SoundEvent(start=round(start, 3), end=round(shown_end, 3), label="sound", description="som", confidence=0.4, intensity=round(intensity, 3)))
            i = j + 1
        return events


class PannsEvents:
    """Classificação com PANNs (Cnn14, AudioSet). Janela de 1 s, passo 0.5 s."""

    name = "panns"

    def __init__(self, threshold: float = 0.35):
        try:
            from panns_inference import AudioTagging, labels
        except ImportError as e:  # pragma: no cover
            raise RuntimeError("panns-inference não instalado. Rode `pip install 'vozual[events]'`.") from e
        self._at = AudioTagging(checkpoint_path=None, device="cpu")
        self._labels = labels
        self.threshold = threshold

    def detect(self, y, sr, frames, cues) -> list[SoundEvent]:
        import librosa

        y32 = librosa.resample(y, orig_sr=sr, target_sr=32000) if sr != 32000 else y
        win, hop = 32000, 16000
        raw: list[tuple[float, float, str, float]] = []
        for off in range(0, max(1, len(y32) - win + 1), hop):
            clip = y32[off: off + win][None, :]
            probs, _ = self._at.inference(clip)
            probs = probs[0]
            for idx in np.argsort(probs)[::-1][:3]:
                name = self._labels[idx]
                if name in AUDIOSET_PT and probs[idx] >= self.threshold:
                    raw.append((off / 32000.0, (off + win) / 32000.0, name, float(probs[idx])))
        return _merge(raw)


def _merge(raw: list[tuple[float, float, str, float]]) -> list[SoundEvent]:
    raw.sort(key=lambda r: (r[2], r[0]))
    out: list[SoundEvent] = []
    for s, e, name, p in raw:
        label, desc = AUDIOSET_PT[name]
        if out and out[-1].label == label and s <= out[-1].end + 0.05:
            out[-1].end = max(out[-1].end, e)
            out[-1].confidence = max(out[-1].confidence, p)
        else:
            out.append(SoundEvent(start=round(s, 3), end=round(e, 3), label=label, description=desc, confidence=round(p, 3), intensity=round(min(1.0, p), 3)))
    out.sort(key=lambda ev: ev.start)
    return out


def get_backend(name: str) -> EventBackend:
    return {"none": NoEvents, "energy": EnergyEvents, "panns": PannsEvents}[name]()
