# Vozual Live — arquitetura da extensão

## Módulo YouTube

O adaptador consome somente os segmentos de legenda que o player já renderiza.
Não intercepta requisições privadas, não baixa vídeos e não tenta contornar DRM.

```
YouTube CC / DOM
      |
      v
YouTube content script
      |
      +--> snapshot de texto normalizado
      |
      v
heurísticas lexicais locais (opcionais)
      |
      v
overlay sincronizado no player
```

## Robustez implementada

- Adaptador de DOM isolado em `youtube/captions.js`, com testes unitários.
- Observador focado no player e no contêiner de legendas.
- Eventos de navegação SPA do YouTube e fullscreen.
- Polling leve como fallback para reconstrução do player.
- Preferências persistidas apenas em `chrome.storage.local`.
- O popup consulta o estado corrente do adaptador.

## Contratos

- O texto apresentado é sempre o texto recebido do player; não traduz nem reescreve.
- A camada contextual é opcional e independente da legenda.
- A ausência de correspondência lexical não significa ausência de emoção.
- As etiquetas são hipóteses textuais, não afirmações sobre estado emocional.
- Nenhum áudio é capturado nesta etapa.
- Nenhum dado sai do navegador.

## Próximos módulos

1. Validar YouTube em CC manual/automática, fullscreen e navegação SPA.
2. Projetar uma ponte local opt-in para análise acústica, com autenticação local,
   protocolo versionado, limites de latência e desligamento explícito.
3. Medir a latência e a carga antes de ativar inferência em tempo real.
4. Criar adaptadores separados para Netflix e Prime Video, sem presumir que os
   seletores ou mecanismos do YouTube sejam reutilizáveis.
