# Vozual

**Legendas vivas.** Transcrição, prosódia e emoção da voz traduzidas em tipografia animada, para que pessoas surdas recebam não só *o que* foi dito, mas *como* foi dito.

Legendas que crescem quando alguém grita, encolhem quando alguém sussurra, tremem com a voz trêmula, mudam de cor com a emoção e avisam quando uma porta bate ao fundo.

> Status: MVP (v0.1). Volume, pitch, tremor, grito/sussurro e sons fora da fala funcionam. Emoção semântica (raiva, alegria...) e classificação de sons são plugáveis e opcionais. Veja "Limitações".

## Como funciona

```
mídia ──► áudio 16 kHz ──► transcrição (Whisper ou .srt) ──► prosódia por palavra ──► emoção ──► sons ──► .vzl.json
                                                                                                           ├──► .srt (plano)
                                                                                                           ├──► .ass (animado, p/ queimar no vídeo)
                                                                                                           └──► player web (legenda viva)
```

1. **Transcrição** com tempo por palavra: [faster-whisper](https://github.com/SYSTRAN/faster-whisper), ou um `.srt` já existente.
2. **Prosódia** (`vozual/prosody.py`): volume, pitch e tremor a cada 10 ms, agregados por palavra e **normalizados pelo baseline do falante**.
3. **Emoção** (`vozual/emotion.py`): heurística acústica (grito, sussurro, voz trêmula, arousal) ou emotion2vec+ (opcional).
4. **Sons** (`vozual/events.py`): detector de energia fora da fala, ou PANNs/AudioSet (opcional).
5. **Formato `.vzl`** ([docs/FORMAT.md](docs/FORMAT.md)): a fonte da verdade, da qual saem `.srt`, `.ass` e o player.
6. **Mapeamento visual** ([docs/MAPPING.md](docs/MAPPING.md)): regras iguais em Python (`.ass`) e JavaScript (player).

## Instalação

```bash
git clone https://github.com/zaysauro/Vozual && cd Vozual
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"            # núcleo (numpy, librosa, scipy)
pip install -e ".[whisper]"        # opcional: transcrição automática
pip install -e ".[alignment]"      # opcional: alinhamento forçado WhisperX
brew install ffmpeg                # para ler mp4/mkv/mp3
```

## Uso

```bash
# Com transcrição automática (Whisper)
vozual analyze video.mp4 --language pt

# Com um .srt que você já tem
vozual analyze video.mp4 --srt video.srt

# Alinhamento de palavras de um SRT com o áudio (WhisperX; idioma obrigatório)
pip install -e ".[alignment]"
vozual analyze video.mp4 --srt video.srt --language pt --align whisperx

# Diarização opcional de falantes (requer acesso ao modelo Hugging Face)
pip install -e ".[diarization]"
export HF_TOKEN="seu_token_hugging_face"
vozual analyze video.mp4 --language pt --diarization pyannote

# Abre o player web local com legendas vivas
vozual play video.vzl.json --media video.mp4

# Converte o .vzl para outro formato
vozual export video.vzl.json --format ass -o video.ass
```

Saídas de `analyze`: `nome.vzl.json`, `nome.srt` e `nome.ass`.

## Vozual Live — extensão Chrome experimental

O primeiro adaptador de navegador é para YouTube. Ele reaproveita as legendas
que o próprio player já exibe e adiciona uma camada contextual opcional.
A extensão não captura áudio nesta etapa; as etiquetas são hipóteses lexicais,
não análise emocional acústica.

Veja [extension/README.md](extension/README.md) para instalação local e
[docs/BROWSER-EXTENSION.md](docs/BROWSER-EXTENSION.md) para arquitetura e roadmap.

## Demo sem vídeo

No macOS, gera uma cena sintética com a voz do sistema (fala normal, grito, sussurro, voz trêmula, porta batendo):

```bash
python examples/make_demo.py
vozual analyze examples/demo.wav --srt examples/demo.transcript.srt
vozual play examples/demo.vzl.json
```

No player: tecla **P** alterna o modo plano para comparar; o controle **Intensidade** vai de 0 a 2; cada dimensão (tamanho, tremor, cor, espaçamento, sons) pode ser desligada.

## Princípios de design

- **Relativo ao falante.** Nada é absoluto; `loudness = 1` significa "o mais alto que *essa pessoa* fala".
- **O bloco inteiro aparece de uma vez**, já estilizado. Revelar palavra por palavra prejudica a leitura.
- **Poucas dimensões ao mesmo tempo**, suavizadas, e tudo ajustável pelo usuário. Pesquisas com pessoas surdas sobre legendas emotivas mostram boa recepção e também fadiga quando o efeito é exagerado. Co-design com usuários surdos é parte do roadmap, não um extra.

## Limitações conhecidas (v0.1)

- **Tremor** é detectado por periodicidade (3 a 12 Hz) em trechos sonoros contínuos de pelo menos 0,4 s. Foi calibrado para não disparar em fala normal; o preço é perder tremores leves ou em fala muito picotada. A frase trêmula da demo sintética, por exemplo, ainda não dispara com a voz do macOS.
- O backend heurístico de emoção não estima valência (positivo/negativo); para isso use `--emotion emotion2vec`.
- O detector `energy` sabe que *existe* um som, não *qual*; para rótulos use `--events panns`.
- Com `--srt`, o tempo de cada palavra é estimado proporcionalmente dentro do bloco. Use `--align whisperx` para tentar alinhar as palavras ao áudio; o backend é opcional e a qualidade depende do idioma, áudio e modelo. O alinhamento não reescreve o texto.
- Ainda não há modo em tempo real (streaming).

## Inteligência contextual (experimental)

O backend opcional `--emotion hybrid` combina sinais acústicos com pistas
linguísticas auditáveis em português e inglês. Registra evidências e possíveis
conflitos no campo `context` de cada legenda. Sarcasmo é apenas uma hipótese;
o léxico tem confiança limitada e não substitui modelos emocionais calibrados.
Veja [docs/INTELLIGENCE.md](docs/INTELLIGENCE.md) e
[docs/ROADMAP-2.0.md](docs/ROADMAP-2.0.md).

## Roadmap

1. Avaliação do alinhamento forçado em corpus anotado e suporte a mais idiomas.
2. Diarização de falantes.
3. Camada de imagem: eventos visuais e cortes de cena, com controles explícitos.
4. Estudo com usuários surdos para calibrar os mapeamentos e as cores.
5. Modo streaming (< 500 ms de latência).

## Desenvolvimento

```bash
pytest -q
node --test extension/tests/*.test.js
```

Licença MIT.
