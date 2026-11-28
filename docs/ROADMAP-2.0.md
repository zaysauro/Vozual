# Vozual 2.0 — plano de evolução

Esta branch adiciona a primeira camada de inteligência contextual sem quebrar
o pipeline 0.1. As etapas seguintes devem ser entregues separadamente e com
testes de qualidade e acessibilidade.

| Etapa | Entrega | Critério de aceite |
|---|---|---|
| 1 | Fusão acústica + linguística (esta branch) | Evidências auditáveis; acústica prioritária; testes offline |
| 2 | Diarização opcional | IDs estáveis por sessão; avaliação de sobreposição; fallback sem modelo |
| 3 | Alinhamento de palavras | Erro temporal medido em corpus anotado; SRT não tratado como alinhado |
| 4 | Classificação de eventos | Precisão/recall por classe; limiar configurável; sem rótulos inventados |
| 5 | Contexto visual | Amostragem de frames; sincronização; proveniência e controles |
| 6 | Player/presets acessíveis | Preferências persistentes; reduced motion; teste com pessoas surdas |
| 7 | Streaming | Latência p50/p95 documentada; revisões de hipótese sem saltos |

## Não objetivos desta etapa

- Não baixar modelos pesados automaticamente.
- Não exigir conta, API paga ou conexão com a internet.
- Não identificar pessoas reais.
- Não afirmar sarcasmo ou emoção como certeza.
- Não mudar main, nem remover o pipeline anterior.
