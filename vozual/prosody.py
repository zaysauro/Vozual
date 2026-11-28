"""Extração de prosódia: volume, pitch e tremor por quadro e por palavra.

Resolução temporal: um quadro a cada 10 ms. Tudo é depois normalizado pelo
baseline do falante (mediana e percentis do que ele mesmo falou), porque o
que importa para a legenda viva é o DESVIO em relação ao jeito normal de
falar daquela pessoa, não o valor absoluto.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import signal

HOP_S = 0.010
WIN_S = 0.025
F0_MIN = 60.0
F0_MAX = 500.0

# Faixa de modulação em que a voz humana "treme" (tremor/vibrato patológico
# ou emocional): entre 3 e 12 Hz. Entonação normal fica abaixo de 3 Hz.
TREMOR_BAND_HZ = (3.0, 12.0)
TREMOR_WINDOW_S = 0.25


@dataclass
class FrameFeatures:
    times: np.ndarray  # s
    rms_db: np.ndarray  # dBFS por quadro
    f0: np.ndarray  # Hz, NaN onde não há voz
    voiced: np.ndarray  # bool
    tremor: np.ndarray  # 0..1 por quadro
    hop_s: float = HOP_S

    def index_range(self, start: float, end: float) -> slice:
        i0 = int(np.searchsorted(self.times, start, side="left"))
        i1 = int(np.searchsorted(self.times, end, side="right"))
        return slice(max(0, i0), max(i0 + 1, i1))


def extract_frames(y: np.ndarray, sr: int) -> FrameFeatures:
    import librosa

    hop = int(round(sr * HOP_S))
    win = int(round(sr * WIN_S))

    rms = librosa.feature.rms(y=y, frame_length=win, hop_length=hop, center=True)[0]
    rms_db = 20.0 * np.log10(rms + 1e-8)

    f0, voiced_flag, _ = librosa.pyin(
        y, fmin=F0_MIN, fmax=F0_MAX, sr=sr, frame_length=1024, hop_length=hop, center=True
    )
    n = min(len(rms_db), len(f0))
    rms_db, f0, voiced = rms_db[:n], f0[:n], voiced_flag[:n].astype(bool)
    f0 = np.where(voiced, f0, np.nan)
    times = librosa.frames_to_time(np.arange(n), sr=sr, hop_length=hop)

    tremor = compute_tremor(f0, rms_db, voiced, HOP_S)
    return FrameFeatures(times=times, rms_db=rms_db, f0=f0, voiced=voiced, tremor=tremor)


# ------------------------------------------------------------------ tremor
def _bandpass(x: np.ndarray, fs: float, band: tuple[float, float]) -> np.ndarray:
    nyq = fs / 2.0
    lo, hi = band[0] / nyq, min(band[1] / nyq, 0.99)
    sos = signal.butter(2, [lo, hi], btype="band", output="sos")
    return signal.sosfiltfilt(sos, x)


def _moving_rms(x: np.ndarray, win: int) -> np.ndarray:
    win = max(1, win)
    kernel = np.ones(win) / win
    return np.sqrt(np.convolve(x * x, kernel, mode="same"))


def _interp_nan(x: np.ndarray) -> np.ndarray:
    x = x.copy()
    ok = ~np.isnan(x)
    if ok.sum() < 2:
        return np.nan_to_num(x, nan=float(np.nanmean(x)) if ok.any() else 0.0)
    idx = np.arange(len(x))
    x[~ok] = np.interp(idx[~ok], idx[ok], x[ok])
    return x


def _voiced_runs(voiced: np.ndarray, min_len: int):
    n = len(voiced)
    i = 0
    while i < n:
        if not voiced[i]:
            i += 1
            continue
        j = i
        while j < n and voiced[j]:
            j += 1
        if j - i >= min_len:
            yield i, j
        i = j


def _modulation_score(x: np.ndarray, fs: float, band: tuple[float, float], floor: float, full: float) -> float:
    """Quão tremida é a série x (já sem bordas).

    Tremor é uma oscilação QUASE SENOIDAL e sustentada: no espectro de
    modulação aparece como um pico estreito entre 3 e 12 Hz. O ritmo das
    sílabas também cai nessa faixa, mas é irregular e espalhado, então o
    critério é a razão entre o pico e a energia total de modulação (1-20 Hz),
    ponderada pela amplitude da oscilação (abaixo de `floor` não conta,
    acima de `full` conta inteira).
    """
    n = len(x)
    if n < 8:
        return 0.0
    t = np.arange(n)
    x = x - np.polyval(np.polyfit(t, x, 1), t)  # tira a tendência (entonação lenta)
    w = np.hanning(n)
    spec = np.abs(np.fft.rfft(x * w, n=max(256, n))) ** 2
    freqs = np.fft.rfftfreq(max(256, n), d=1.0 / fs)
    band_mask = (freqs >= band[0]) & (freqs <= band[1])
    total_mask = (freqs >= 1.0) & (freqs <= 20.0)
    total = spec[total_mask].sum()
    if total <= 1e-12:
        return 0.0
    peak_i = int(np.argmax(np.where(band_mask, spec, 0.0)))
    # Energia do lobo principal da janela de Hann em torno do pico
    # (meia largura = 2·fs/n), comparada com toda a modulação de 1 a 20 Hz.
    half = 2.0 * fs / n
    lobe = (np.abs(freqs - freqs[peak_i]) <= half) & band_mask
    # Só o que está dentro da faixa de tremor conta a favor; a entonação
    # lenta (1-3 Hz) e o que passa de 12 Hz contam contra.
    ratio = spec[lobe].sum() / total
    rms = float(np.sqrt(np.mean(x * x)))
    amp_w = float(np.clip((rms - floor) / max(full - floor, 1e-6), 0.0, 1.0))
    peak_w = float(np.clip((ratio - 0.55) / 0.3, 0.0, 1.0))
    return peak_w * amp_w


def compute_tremor(f0: np.ndarray, rms_db: np.ndarray, voiced: np.ndarray, hop_s: float) -> np.ndarray:
    """Tremor 0..1 por quadro.

    Olha, dentro de cada trecho sonoro contínuo, janelas de 0,4 s do contorno
    de pitch (em semitons) e da envoltória de volume (em dB) e mede se há uma
    oscilação periódica sustentada entre 3 e 12 Hz. Voz firme não tem; voz
    trêmula (medo, choro, frio, raiva contida) tem com clareza.

    Trechos sonoros curtos (< 0,4 s) não recebem tremor: não dá para
    distinguir tremor de ritmo silábico em tão pouco tempo.
    """
    n = len(f0)
    tremor = np.zeros(n)
    fs = 1.0 / hop_s
    min_win = int(0.40 * fs)
    max_win = int(0.80 * fs)
    hop = max(1, int(0.05 * fs))
    edge = int(0.04 * fs)

    for i, j in _voiced_runs(voiced, min_win + 2 * edge):
        # Janela o mais longa possível (melhor resolução em frequência).
        win = int(min(max_win, (j - i) - 2 * edge))
        seg_f0 = _interp_nan(f0[i:j])
        st = 12.0 * np.log2(np.clip(seg_f0, F0_MIN, F0_MAX) / 100.0)
        st = np.clip(st, np.median(st) - 12.0, np.median(st) + 12.0)
        db = rms_db[i:j]
        db = np.clip(db, np.median(db) - 15.0, None)
        db = np.convolve(db, np.ones(3) / 3.0, mode="same")  # tira o batimento janela/período

        acc = np.zeros(j - i)
        cnt = np.zeros(j - i)
        for k in range(edge, (j - i) - edge - win + 1, hop):
            sp = _modulation_score(st[k:k + win], fs, TREMOR_BAND_HZ, floor=0.10, full=0.45)
            sa = _modulation_score(db[k:k + win], fs, TREMOR_BAND_HZ, floor=0.8, full=3.0)
            # O volume oscila muito com as sílabas; só reforça o que o pitch já indica.
            score = sp * (0.7 + 0.3 * sa) if sp > 0 else 0.25 * sa
            acc[k:k + win] += score
            cnt[k:k + win] += 1
        seg = np.where(cnt > 0, acc / np.maximum(cnt, 1), 0.0)
        tremor[i:j] = seg
    return tremor


# ------------------------------------------------------------------ baseline
@dataclass
class Baseline:
    loudness_db_median: float
    loudness_db_p95: float
    loudness_db_p10: float
    pitch_hz_median: float
    chars_per_second_median: float

    def as_dict(self) -> dict[str, float]:
        return {k: round(float(v), 4) for k, v in self.__dict__.items()}


def compute_baseline(frames: FrameFeatures, spans: list[tuple[float, float]], cps_values: list[float]) -> Baseline:
    """Baseline do falante a partir dos trechos em que ele fala."""
    mask = np.zeros(len(frames.times), dtype=bool)
    for s, e in spans:
        mask[frames.index_range(s, e)] = True
    voiced = mask & frames.voiced
    if voiced.sum() < 5:
        voiced = mask if mask.any() else np.ones_like(mask)

    db = frames.rms_db[voiced]
    f0 = frames.f0[voiced]
    f0 = f0[~np.isnan(f0)]
    cps = np.array([c for c in cps_values if c > 0]) if cps_values else np.array([])
    return Baseline(
        loudness_db_median=float(np.median(db)),
        loudness_db_p95=float(np.percentile(db, 95)),
        loudness_db_p10=float(np.percentile(db, 10)),
        pitch_hz_median=float(np.median(f0)) if len(f0) else 150.0,
        chars_per_second_median=float(np.median(cps)) if len(cps) else 12.0,
    )


# ------------------------------------------------------------------ per word
@dataclass
class WordProsody:
    loudness: float
    pitch: float
    tremor: float
    rate: float


def word_prosody(frames: FrameFeatures, start: float, end: float, n_chars: int, base: Baseline) -> WordProsody:
    sl = frames.index_range(start, end)
    db = frames.rms_db[sl]
    f0 = frames.f0[sl]
    tr = frames.tremor[sl]
    voiced = frames.voiced[sl]

    # Volume: pico (p90) do trecho, relativo ao baseline do falante.
    peak_db = float(np.percentile(db, 90)) if len(db) else base.loudness_db_median
    up = max(base.loudness_db_p95 - base.loudness_db_median, 3.0)
    down = max(base.loudness_db_median - base.loudness_db_p10, 3.0)
    delta = peak_db - base.loudness_db_median
    loudness = delta / up if delta >= 0 else delta / down
    loudness = float(np.clip(loudness, -1.0, 1.0))

    # Pitch: média em semitons relativa à mediana do falante; ±12 st = ±1.
    f0v = f0[~np.isnan(f0)]
    if len(f0v):
        st = 12.0 * np.log2(float(np.mean(f0v)) / base.pitch_hz_median)
        pitch = float(np.clip(st / 12.0, -1.0, 1.0))
    else:
        pitch = 0.0

    # Tremor: p75 dos quadros sonoros da palavra.
    trv = tr[voiced] if voiced.any() else tr
    tremor = float(np.percentile(trv, 75)) if len(trv) else 0.0

    # Velocidade: caracteres por segundo relativos à mediana do falante.
    dur = max(end - start, 0.04)
    cps = n_chars / dur
    rate = float(np.clip((cps - base.chars_per_second_median) / max(base.chars_per_second_median, 1.0), -1.0, 1.0))

    return WordProsody(loudness=round(loudness, 3), pitch=round(pitch, 3), tremor=round(tremor, 3), rate=round(rate, 3))


def smooth_words(values: list[float], alpha: float = 0.35) -> list[float]:
    """Suavização leve entre palavras vizinhas, para a legenda não pulsar."""
    if len(values) < 3:
        return values
    out = list(values)
    for i in range(1, len(values) - 1):
        out[i] = round((1 - alpha) * values[i] + alpha * 0.5 * (values[i - 1] + values[i + 1]), 3)
    return out
