# Formato `.vzl` (Vozual Living Subtitles)

Um arquivo `.vzl.json` é um JSON UTF-8. Ele é a **fonte da verdade** do Vozual: o `.srt`, o `.ass` e o player web são todos derivados dele.

Princípio central: toda medida prosódica é **relativa ao falante**. `loudness = 1.0` não significa "90 dB"; significa "tão alto quanto os 5% mais altos do que essa pessoa falou". Isso evita que uma voz naturalmente forte apareça gritando o tempo todo.

```jsonc
{
  "version": "0.1",
  "media": { "path": "demo.wav", "duration": 18.3, "sample_rate": 16000 },
  "language": "pt",
  "speakers": [
    { "id": "S1", "name": null,
      "baseline": { "loudness_db_median": -22.1, "loudness_db_p95": -14.0, "loudness_db_p10": -31.5,
                    "pitch_hz_median": 182.4, "chars_per_second_median": 13.2 } }
  ],
  "cues": [
    {
      "id": 2, "start": 3.86, "end": 6.12, "speaker": "S1",
      "emotion": "shouting", "arousal": 0.91, "valence": 0.0, "emotion_confidence": 0.8,
      "text": "Sai daqui agora!",
      "words": [
        { "text": "Sai",    "start": 3.86, "end": 4.32, "loudness": 0.95, "pitch": 0.31, "tremor": 0.02, "rate": 0.10, "confidence": 0.98 },
        { "text": "daqui",  "start": 4.32, "end": 4.90, "loudness": 1.00, "pitch": 0.40, "tremor": 0.00, "rate": 0.05, "confidence": 0.99 },
        { "text": "agora!", "start": 4.90, "end": 5.70, "loudness": 0.88, "pitch": 0.22, "tremor": 0.04, "rate": -0.1, "confidence": 0.97 }
      ]
    }
  ],
  "events": [
    { "start": 11.2, "end": 11.7, "label": "door_slam", "description": "porta batendo", "confidence": 0.62, "intensity": 0.9 }
  ],
  "generator": { "name": "vozual", "version": "0.1.0", "transcription": "faster-whisper:base", "emotion": "heuristic", "events": "energy" }
}
```

## Campos de `words[]`

| campo | faixa | significado |
|---|---|---|
| `loudness` | -1 .. 1 | 0 = volume normal do falante; +1 = percentil 95 ou mais (grito); -1 = percentil 10 ou menos (sussurro) |
| `pitch` | -1 .. 1 | semitons em relação à mediana do falante, dividido por 12 (±1 = uma oitava) |
| `tremor` | 0 .. 1 | energia de modulação em 3 a 12 Hz no pitch e no volume; 0 = voz firme |
| `rate` | -1 .. 1 | caracteres por segundo em relação à mediana do falante; negativo = fala arrastada |
| `confidence` | 0 .. 1 | confiança da transcrição naquela palavra |

## Campos de `cues[]`

- `emotion`: um de `neutral, shouting, whispering, trembling, angry, happy, sad, fearful, surprised, disgusted`.
- `arousal` (0..1): nível de ativação. `valence` (-1..1): negativo/positivo. O backend heurístico não estima valência (deixa 0).
- `text` é redundante (junção de `words[].text`) e existe só para leitura humana.

## `context` (opcional)\n\nObjeto opcional por cue para registrar evidências semânticas/multimodais, por\nexemplo `semantic_label`, `semantic_confidence`, `semantic_evidence` e\n`sarcasm_candidate`. Hipóteses não são fatos emocionais. Leitores devem ignorar\nchaves desconhecidas.\n\n## `events[]`

Sons não verbais. `label` é um identificador estável (ver `vozual/events.py`, tabela `AUDIOSET_PT`), `description` é o que aparece na tela. `intensity` controla o tamanho do aviso.

## Compatibilidade

Leitores devem ignorar campos desconhecidos. Mudanças incompatíveis incrementam a parte inteira de `version`.
