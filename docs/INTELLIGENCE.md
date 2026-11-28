# Inteligência contextual e multimodal — Vozual 2.0

## Princípio

O Vozual registra evidências observáveis, não declara conhecer o estado interno
de uma pessoa. Volume alto não equivale a raiva; uma expressão facial não prova
uma emoção; uma frase positiva pode ser irônica.

## Primeira entrega: fusão acústica + linguística

O backend hybrid combina sinais acústicos existentes, pistas lexicais
auditáveis em português e inglês e um candidato a sarcasmo, sempre apresentado
como hipótese.

A acústica mantém prioridade para grito, sussurro e tremor com confiança alta.
O léxico tem confiança máxima de 0,55 e não substitui modelos calibrados.
Evidências e divergências ficam no campo context de cada cue do arquivo .vzl.

Uso:

    vozual analyze video.mp4 --language pt --emotion hybrid

O backend não faz chamadas de rede e não adiciona dependências.

## Próximas integrações (não habilitadas implicitamente)

1. Diarização: integrar pyannote/WhisperX como adaptadores opcionais. Exigem
   avaliação de licença, download de modelos e, em alguns casos, token/licença
   Hugging Face. Usar IDs anônimos S1, S2 etc., nunca identidade civil.
2. Alinhamento forçado: alinhar transcrições SRT com áudio para substituir
   distribuição proporcional aproximada por tempos reais por palavra.
3. Vídeo: amostrar frames em mudanças de cena e em janelas sincronizadas.
   Atributos visuais devem ser pistas opcionais, com confiança e proveniência;
   não inferir emoção como fato a partir de rosto.
4. Streaming: pipeline incremental com buffers, timestamps monotônicos,
   política de revisão de hipóteses e limite de latência mensurável.
5. Renderização: presets acessíveis, redução de movimento, contraste e
   controle independente de cada canal visual.

## Compatibilidade

context é um campo opcional em cada cue. Leitores antigos ignoram campos
desconhecidos e arquivos .vzl anteriores continuam válidos.
A versão permanece 0.1 porque a alteração é aditiva e retrocompatível.
hybrid é opt-in; o comportamento padrão heuristic não muda.
