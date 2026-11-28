# Vozual Live — arquitetura da extensão

## Escopo do primeiro módulo

O primeiro módulo é deliberadamente restrito ao YouTube. A extensão consome os
segmentos de legenda que o player já disponibiliza no DOM; não intercepta
requisições privadas, não baixa vídeos e não tenta contornar DRM.

```
YouTube CC / DOM
      |
      v
YouTube content script
      |
      +--> texto original + atualização do player
      |
      v
heurísticas lexicais locais (opcionais)
      |
      v
overlay sincronizado no player
```

## Contratos

- O texto apresentado é sempre o texto recebido do player; a extensão não o
  reescreve nem o traduz.
- A camada contextual é opcional e independente da legenda.
- A ausência de correspondência lexical não significa ausência de emoção.
- A etiqueta é explicitamente apresentada como hipótese textual.
- Nenhum áudio é capturado nesta etapa.
- Nenhum dado sai do navegador.

## Roadmap por módulos

1. YouTube: captura DOM, overlay, controles e testes unitários (este módulo).
2. Robustez: testes em diferentes layouts, fullscreen, captions multilinha,
   navegação SPA e idiomas.
3. Ponte local opt-in: protocolo documentado entre extensão e serviço local Vozual.
4. Análise acústica sincronizada, com latência e consumo medidos.
5. Adaptadores separados para cada serviço adicional; nunca presumir que um
   seletor ou mecanismo do YouTube funcione em Netflix/Prime Video.
