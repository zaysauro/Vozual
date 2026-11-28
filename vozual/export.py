"""Exportadores: .srt plano, .ass animado (para queimar no vídeo), .vtt."""

from __future__ import annotations

from .mapping import visual_for
from .model import Cue, Document

ASS_W, ASS_H = 1920, 1080
ASS_BASE_FONT = 64
TREMOR_SLICE_S = 0.08  # duração de cada "quadro" do tremor no ASS
TREMOR_MIN = 0.3


def _srt_time(t: float) -> str:
    t = max(0.0, t)
    h, rem = divmod(int(t), 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d},{int(round((t - int(t)) * 1000)):03d}"


def _ass_time(t: float) -> str:
    t = max(0.0, t)
    h, rem = divmod(int(t), 3600)
    m, s = divmod(rem, 60)
    return f"{h:d}:{m:02d}:{s:02d}.{int((t - int(t)) * 100):02d}"


def _hex_to_ass(color: str) -> str:
    r, g, b = color[1:3], color[3:5], color[5:7]
    return f"&H00{b}{g}{r}&".upper()


# ------------------------------------------------------------------ SRT
def to_srt(doc: Document, with_events: bool = True, speaker_labels: bool = True) -> str:
    items: list[tuple[float, float, str]] = []
    for cue in doc.cues:
        text = cue.text
        if speaker_labels and cue.speaker:
            text = f"{cue.speaker}: {text}"
        if cue.emotion not in ("neutral",):
            text = f"({_PT.get(cue.emotion, cue.emotion)}) {text}"
        items.append((cue.start, cue.end, text))
    if with_events:
        for ev in doc.events:
            items.append((ev.start, ev.end, f"[{ev.description}]"))
    items.sort(key=lambda x: x[0])
    out = []
    for i, (s, e, text) in enumerate(items, 1):
        out.append(f"{i}\n{_srt_time(s)} --> {_srt_time(e)}\n{text}\n")
    return "\n".join(out)


_PT = {
    "shouting": "gritando", "whispering": "sussurrando", "trembling": "voz trêmula", "angry": "com raiva",
    "happy": "alegre", "sad": "triste", "fearful": "com medo", "surprised": "surpreso", "disgusted": "com nojo",
}


# ------------------------------------------------------------------ VTT
def to_vtt(doc: Document) -> str:
    out = ["WEBVTT", ""]
    for cue in doc.cues:
        words = []
        for w in cue.words:
            v = visual_for(w, cue.emotion)
            cls = f"vz vz-s{int(round(v.scale * 10))} vz-t{int(round(v.tremor_px))}"
            words.append(f"<c.{cls.replace(' ', '.')}>{w.text}</c>")
        out.append(f"{_srt_time(cue.start).replace(',', '.')} --> {_srt_time(cue.end).replace(',', '.')}")
        out.append(" ".join(words))
        out.append("")
    return "\n".join(out)


# ------------------------------------------------------------------ ASS
ASS_HEADER = f"""[Script Info]
Title: Vozual living subtitles
ScriptType: v4.00+
PlayResX: {ASS_W}
PlayResY: {ASS_H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Vozual,Arial,{ASS_BASE_FONT},&H00FFFFFF,&H000000FF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,3,1,2,80,80,70,1
Style: VozualEvent,Arial,40,&H00DDDDDD,&H000000FF,&H00000000,&H80000000,0,1,0,0,100,100,0,0,1,2,0,7,60,60,50,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _cue_ass_text(cue: Cue, intensity: float) -> str:
    parts = []
    for w in cue.words:
        v = visual_for(w, cue.emotion, intensity)
        pct = int(round(v.scale * 100))
        bold = 1 if v.weight >= 600 else 0
        sp = int(round(v.letter_spacing_em * ASS_BASE_FONT))
        tag = f"{{\\fscx{pct}\\fscy{pct}\\b{bold}\\fsp{sp}\\c{_hex_to_ass(v.color)}}}"
        parts.append(tag + _escape(w.text))
    return " ".join(parts)


def _escape(s: str) -> str:
    return s.replace("{", "(").replace("}", ")").replace("\n", "\\N")


def to_ass(doc: Document, intensity: float = 1.0, max_tremor_slices: int = 200) -> str:
    lines = [ASS_HEADER]
    for cue in doc.cues:
        text = _cue_ass_text(cue, intensity)
        name = cue.speaker or ""
        tremor = max((w.tremor for w in cue.words), default=0.0) * intensity
        if tremor < TREMOR_MIN or cue.duration < TREMOR_SLICE_S * 2:
            if cue.emotion == "shouting":  # entrada com "pop" para gritos
                text = "{\\fscx130\\fscy130\\t(0,120,\\fscx100\\fscy100)}" + text
            lines.append(f"Dialogue: 0,{_ass_time(cue.start)},{_ass_time(cue.end)},Vozual,{name},0,0,0,,{text}")
            continue
        # Tremor: fatia o bloco em quadros curtos alternando rotação e deslocamento.
        amp_px = 5.0 * min(tremor, 1.0)
        n = min(max_tremor_slices, int(cue.duration / TREMOR_SLICE_S))
        step = cue.duration / n
        x0, y0 = ASS_W // 2, ASS_H - 70
        for i in range(n):
            s, e = cue.start + i * step, cue.start + (i + 1) * step
            dx = amp_px if i % 2 == 0 else -amp_px
            dy = (amp_px / 2) if i % 4 in (0, 1) else -(amp_px / 2)
            rz = 1.2 * (amp_px / 5.0) * (1 if i % 2 == 0 else -1)
            pos = f"{{\\an2\\pos({x0 + dx:.1f},{y0 + dy:.1f})\\frz{rz:.2f}}}"
            lines.append(f"Dialogue: 0,{_ass_time(s)},{_ass_time(e)},Vozual,{name},0,0,0,,{pos}{text}")
    for ev in doc.events:
        fs = int(40 + 24 * ev.intensity)
        lines.append(f"Dialogue: 1,{_ass_time(ev.start)},{_ass_time(ev.end)},VozualEvent,,0,0,0,,{{\\fs{fs}}}🔊 {_escape(ev.description)}")
    return "\n".join(lines) + "\n"
