<div align="center">

# 🗣️ Vozual

### Living captions: subtitles that show *how* something was said, not just *what*.

Vozual turns transcription, prosody and vocal emotion into **animated typography**, so Deaf and hard-of-hearing viewers get the shout, the whisper, the trembling voice and the door slamming in the background.

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](pyproject.toml)
[![Whisper](https://img.shields.io/badge/faster--whisper-optional-412991?style=for-the-badge)](https://github.com/SYSTRAN/faster-whisper)
[![License: MIT](https://img.shields.io/badge/License-MIT-22C55E?style=for-the-badge)](LICENSE)
[![Status](https://img.shields.io/badge/status-MVP_v0.1-F59E0B?style=for-the-badge)](#-known-limitations-v01)

</div>

---

## The idea

Regular subtitles flatten speech. *"Get out."* reads the same whether it was whispered or screamed.

Vozual's captions **grow when someone yells, shrink when someone whispers, shake with a trembling voice, change color with emotion, and flag non-speech sounds** like a door banging off-screen.

> **Status: MVP (v0.1).** Loudness, pitch, tremor, shout/whisper detection and non-speech sounds work today. Semantic emotion (anger, joy…) and sound classification are pluggable and optional.

## ⚙️ How it works

```
media ──► 16 kHz audio ──► transcription (Whisper or .srt) ──► per-word prosody ──► emotion ──► sounds ──► .vzl.json
                                                                                                         ├──► .srt (plain)
                                                                                                         ├──► .ass (animated, burn into video)
                                                                                                         └──► web player (living captions)
```

1. **Transcription** with word-level timing via [faster-whisper](https://github.com/SYSTRAN/faster-whisper), or from an existing `.srt`.
2. **Prosody** (`vozual/prosody.py`): loudness, pitch and tremor every 10 ms, aggregated per word and **normalized to each speaker's baseline**.
3. **Emotion** (`vozual/emotion.py`): acoustic heuristics (shout, whisper, shaky voice, arousal) or emotion2vec+ (optional).
4. **Sounds** (`vozual/events.py`): off-speech energy detector, or PANNs/AudioSet (optional).
5. **The `.vzl` format** ([docs/FORMAT.md](docs/FORMAT.md)) is the source of truth. `.srt`, `.ass` and the player are all generated from it.
6. **Visual mapping** ([docs/MAPPING.md](docs/MAPPING.md)): the same rules implemented in Python (`.ass`) and JavaScript (player).

## 🚀 Quick start

```bash
git clone https://github.com/zaysauro/Vozual && cd Vozual
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"            # core (numpy, librosa, scipy)
pip install -e ".[whisper]"        # optional: automatic transcription
brew install ffmpeg                # to read mp4/mkv/mp3
```

### Usage

```bash
# Automatic transcription (Whisper)
vozual analyze video.mp4 --language pt

# Use a .srt you already have
vozual analyze video.mp4 --srt video.srt

# Open the local web player with living captions
vozual play video.vzl.json --media video.mp4

# Convert .vzl to another format
vozual export video.vzl.json --format ass -o video.ass
```

`analyze` writes `name.vzl.json`, `name.srt` and `name.ass`.

### 🎬 Try it without a video

On macOS, generate a synthetic scene with the system voice (normal speech, shout, whisper, shaky voice, door slam):

```bash
python examples/make_demo.py
vozual analyze examples/demo.wav --srt examples/demo.transcript.srt
vozual play examples/demo.vzl.json
```

In the player: press **P** to toggle plain mode and compare; the **Intensity** slider goes from 0 to 2; every dimension (size, tremor, color, spacing, sounds) can be switched off.

## 🎨 Design principles

- **Relative to the speaker.** Nothing is absolute: `loudness = 1` means "the loudest *this person* speaks".
- **The whole block appears at once**, already styled. Word-by-word reveal hurts readability.
- **Few dimensions at a time**, smoothed, and everything user-adjustable. Research on emotive captions with Deaf viewers shows good reception, but also fatigue when effects are overdone. Co-design with Deaf users is part of the roadmap, not an extra.

## ⚠️ Known limitations (v0.1)

- **Tremor** is detected by periodicity (3–12 Hz) over continuous voiced stretches of at least 0.4 s. It's tuned not to fire on normal speech, at the cost of missing mild tremor or very choppy speech.
- The heuristic emotion backend doesn't estimate valence (positive/negative). Use `--emotion emotion2vec` for that.
- The `energy` detector knows a sound *exists*, not *what* it is. Use `--events panns` for labels.
- With `--srt`, word timing is estimated proportionally inside each block. Use Whisper for real word timing.
- No real-time (streaming) mode yet.

## 🗺️ Roadmap

- [ ] Real word timing from `.srt` too (forced alignment with the audio)
- [ ] Speaker diarization
- [ ] Vision layer: facial expression and scene cuts to disambiguate emotion
- [ ] Study with Deaf users to calibrate mappings and colors
- [ ] Streaming mode (< 500 ms latency)

## 🧪 Development

```bash
pytest -q
```

## 🤝 Contributing

Accessibility researchers, Deaf and hard-of-hearing users, audio/ML folks and typographers are all very welcome. [Open an issue](https://github.com/zaysauro/Vozual/issues) with feedback, ideas or a sample that breaks the pipeline.

<div align="center">

**If you believe captions can carry more than words, give Vozual a ⭐ and share it.**

MIT License

</div>
