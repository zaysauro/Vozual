# Vozual Live 0.3.0 — Emotional Subtitles

## Instalação / atualização
1. Abra `chrome://extensions`.
2. Ative **Modo do desenvolvedor**.
3. Clique em **Recarregar** na extensão ou carregue a pasta `extension/`.
4. Atualize a página do YouTube e ative CC.

## Novidades
- Renderização por palavra/segmento, preservando pontuação e espaços.
- Cores de emoções independentes das cores gerais das legendas.
- Animações discretas para medo, raiva, tristeza, alegria e surpresa.
- Destaque visual para palavras associadas a eventos acústicos SHOUT_DETECTED.
- Popup com preferências persistentes e cores personalizáveis.
- Respeito a `prefers-reduced-motion`.
- Fallback das legendas nativas mantido quando o overlay não está pronto.

## Limitação acústica importante
Esta versão **não captura nem analisa áudio** e não detecta gritos por conta própria.
O destaque de grito está preparado para receber um evento por mensagem de extensão
ou pelo evento DOM `vozual:audio-event`. O evento deve conter `type`,
`startTime` e `endTime`, em segundos da linha do tempo do vídeo. Um analisador
acústico local, com permissões explícitas e sincronização temporal, é uma etapa futura.

As emoções atuais são inferências lexicais conservadoras, não leitura comprovada
do estado emocional de quem fala. O efeito emocional é aplicado à frase atual
como aproximação, pois o YouTube não fornece alinhamento temporal por palavra.

## Testes
Na raiz do repositório:
```bash
node --test extension/tests/*.test.js
```
