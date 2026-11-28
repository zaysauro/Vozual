# Mapeamento prosódia → aparência

Implementado em `vozual/mapping.py` (Python, usado pelo `.ass`) e em `player/vozual-player.js` (JavaScript, usado pelo player). **Os dois devem ser mudados juntos.**

`intensity` é o controle do usuário (padrão 1.0). Tudo que o usuário vê pode ser desligado dimensão a dimensão. Isso não é opcional: estudos com pessoas surdas sobre legendas emotivas e tipografia cinética mostram boa recepção, mas também fadiga quando o efeito é exagerado ou não controlável.

| dimensão da voz | sinal do `.vzl` | efeito visual | regra |
|---|---|---|---|
| volume alto | `loudness > 0` | fonte cresce, fica mais pesada | `scale = 1 + 0.7·loud` (máx. 2.05×); `weight = 400 + 300·loud` |
| volume baixo | `loudness < 0` | fonte encolhe, fica mais leve | `scale = 1 + 0.4·loud` (mín. 0.6×); `weight = 400 − 100·|loud|` |
| voz trêmula | `tremor` | a palavra treme (translação + rotação leve, ~11 Hz) | `amp_px = 5·tremor` (a 1080p); abaixo de 1.2 px não anima |
| fala arrastada | `rate < 0` | letras mais espaçadas | `letter_spacing = 0.12em·|rate|` |
| emoção do bloco | `emotion` | cor do texto; grito ganha um "pop" de entrada | tabela `EMOTION_COLORS` |
| som ambiente | `events[]` | aviso no canto superior esquerdo com 🔊, tamanho ∝ `intensity` | |

## Decisões de design

1. **O bloco inteiro aparece de uma vez**, com cada palavra já no seu estilo. Revelar palavra por palavra prejudica a leitura; pessoas surdas leem adiante.
2. **Normalização por falante**, nunca absoluta.
3. **Suavização** entre palavras vizinhas (`prosody.smooth_words`) para a legenda não pulsar.
4. **Poucas dimensões simultâneas.** Tamanho, tremor e cor carregam quase toda a informação; peso e espaçamento são refinamentos.
5. **`prefers-reduced-motion`** reduz o tremor e remove as animações de entrada.
6. O **modo plano** (tecla P no player) mostra a legenda tradicional para comparação e para quem preferir.

## Cores por emoção

| emoção | cor | | emoção | cor |
|---|---|---|---|---|
| neutral | `#FFFFFF` | | angry | `#FF4D4D` |
| shouting | `#FF5A3C` | | happy | `#FFD54A` |
| whispering | `#A9C4FF` | | sad | `#7FA7FF` |
| trembling | `#C9A6FF` | | fearful | `#B388FF` |
| surprised | `#FFA940` | | disgusted | `#8BC34A` |

A cor é a dimensão mais arbitrária e a que mais merece co-design com usuários surdos. Trate a tabela como ponto de partida.
