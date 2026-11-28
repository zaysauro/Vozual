"""Testes com sinais sintéticos: não dependem de Whisper nem de ffmpeg."""

import numpy as np

from vozual.model import Cue, Document, Word
from vozual.prosody import compute_baseline, extract_frames, word_prosody
from vozual.transcribe import load_srt, spread_words
from vozual.export import to_ass, to_srt
from vozual.emotion import HeuristicEmotion

SR = 16000


def _voice(dur, f0=140.0, amp=0.2, tremor_hz=0.0, tremor_depth=0.0):
    """Tom harmônico parecido com uma vogal, com tremor opcional no pitch e no volume."""
    t = np.arange(int(dur * SR)) / SR
    mod = np.sin(2 * np.pi * tremor_hz * t) if tremor_hz else np.zeros_like(t)
    inst_f0 = f0 * (1 + tremor_depth * mod)
    phase = 2 * np.pi * np.cumsum(inst_f0) / SR
    y = sum((1.0 / k) * np.sin(k * phase) for k in range(1, 6))
    env = 1 + (0.5 * tremor_depth * 6) * mod if tremor_hz else 1.0
    y = y / np.max(np.abs(y)) * amp * env
    fade = int(0.02 * SR)
    y[:fade] *= np.linspace(0, 1, fade)
    y[-fade:] *= np.linspace(1, 0, fade)
    return y.astype(np.float32)


def _silence(dur):
    return np.zeros(int(dur * SR), dtype=np.float32)


def test_loudness_pitch_and_tremor_are_relative_to_baseline():
    # normal, normal, GRITO, sussurro, trêmulo
    parts = [_voice(0.6), _voice(0.6), _voice(0.6, f0=200, amp=0.9), _voice(0.6, amp=0.03), _voice(0.6, tremor_hz=6, tremor_depth=0.08)]
    y = np.concatenate([_silence(0.3)] + sum([[p, _silence(0.3)] for p in parts], []))
    frames = extract_frames(y, SR)

    spans, t = [], 0.3
    for _ in parts:
        spans.append((t, t + 0.6))
        t += 0.9
    base = compute_baseline(frames, spans, [8.0] * len(spans))
    res = [word_prosody(frames, s, e, 5, base) for s, e in spans]

    assert res[2].loudness > 0.6, res[2]  # grito
    assert res[3].loudness < -0.6, res[3]  # sussurro
    assert abs(res[0].loudness) < 0.4 and abs(res[1].loudness) < 0.4
    assert res[2].pitch > 0.3  # 200 Hz vs 140 Hz ≈ +6 st
    assert res[4].tremor > 0.4, res[4]  # trêmulo
    assert max(res[0].tremor, res[1].tremor, res[2].tremor) < 0.25


def test_heuristic_emotion_labels():
    def cue(**kw):
        c = Cue(id=1, start=0, end=1, words=[Word("a", 0, 0.5, **kw), Word("b", 0.5, 1, **kw)])
        return HeuristicEmotion().predict(c, None, SR).label

    assert cue(loudness=0.9) == "shouting"
    assert cue(loudness=-0.7) == "whispering"
    assert cue(tremor=0.7) == "trembling"
    assert cue() == "neutral"


def test_srt_roundtrip_and_exports(tmp_path):
    srt = "1\n00:00:00,500 --> 00:00:02,000\nMARIA: Sai daqui agora!\n\n2\n00:00:02,500 --> 00:00:04,000\nnão... por favor\n"
    p = tmp_path / "x.srt"
    p.write_text(srt, encoding="utf-8")
    cues = load_srt(p)
    assert len(cues) == 2
    assert cues[0].speaker == "MARIA"
    assert [w.text for w in cues[0].words] == ["Sai", "daqui", "agora!"]
    assert cues[0].words[0].start == 0.5 and abs(cues[0].words[-1].end - 2.0) < 1e-6

    cues[0].words[2].loudness = 0.9
    cues[0].emotion = "shouting"
    cues[1].words[0].tremor = 0.8
    doc = Document(cues=cues)
    out = to_srt(doc)
    assert "(gritando) MARIA: Sai daqui agora!" in out
    ass = to_ass(doc)
    assert "\\fscx163\\fscy163" in ass  # 1 + 0.7*0.9 = 1.63
    assert ass.count("Dialogue:") > 2  # bloco trêmulo foi fatiado

    # JSON roundtrip
    doc2 = Document.from_dict(doc.to_dict())
    assert doc2.cues[0].words[2].loudness == 0.9
    assert doc2.cues[1].words[0].tremor == 0.8


def test_spread_words_covers_span():
    words = spread_words("um dois três", 10.0, 12.0)
    assert words[0].start == 10.0
    assert abs(words[-1].end - 12.0) < 1e-6
    assert all(a.end <= b.start + 1e-9 for a, b in zip(words, words[1:]))
