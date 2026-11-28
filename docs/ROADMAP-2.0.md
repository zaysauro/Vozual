# Vozual 2.0 — plano de evolução

Esta branch adiciona inteligência contextual, diarização opcional e a primeira
integração opcional de alinhamento forçado de palavras. As etapas seguintes devem ser
entregues separadamente e com testes de qualidade e acessibilidade.

| Etapa | Entrega | Critério de aceite |
|---|---|---|
| 1 | Fusão acústica + linguística | Evidências auditáveis; acústica prioritária; testes offline |
| 2 | Diarização opcional (implementação inicial) | IDs estáveis por sessão; atribuição por sobreposição temporal; fallback sem modelo |
| 3 | Alinhamento de palavras (WhisperX opcional) | Timestamps por palavra e evidência no .vzl; erro ainda precisa ser medido em corpus anotado |
| 4 | Classificação de eventos | Precisão/recall por classe; limiar configurável; sem rótulos inventados |
| 5 | Contexto visual | Amostragem de frames; sincronização; proveniência e controles |
| 6 | Player/presets acessíveis | Preferências persistentes; reduced motion; teste com pessoas surdas |
| 7 | Streaming | Latência p50/p95 documentada; revisões de hipótese sem saltos |

## Diarização: limites

O backend pyannote é explicitamente opcional e requer instalação separada,
token Hugging Face e aceite das condições de acesso ao modelo. O Vozual não
armazena o token, não o envia a terceiros além do carregamento do modelo e não
baixa pesos sem o usuário ativar `--diarization pyannote`. Rótulos representam
clusters acústicos da sessão, não identidades reais. Falas sobrepostas podem
ser atribuídas ao falante dominante no bloco; não se deve interpretar isso
como separação perfeita.

## Não objetivos

- Não baixar modelos pesados automaticamente.
- Não exigir conta, API paga ou conexão com a internet para o modo padrão.
- Não identificar pessoas reais.
- Não afirmar sarcasmo ou emoção como certeza.
- Não mudar `main`, nem remover o pipeline anterior.
\n## Alinhamento forçado\n\nO comando `--align whisperx` atua apenas quando um SRT é fornecido. O texto\noriginal não é reescrito: o WhisperX estima os tempos das palavras no áudio.\nO backend é opcional, requer `vozual[alignment]` e `--language`; se não houver\nresultado válido, o tempo original do SRT é preservado. A precisão ainda precisa\nser avaliada em corpus anotado antes de ser tratada como alinhamento confiável.\n