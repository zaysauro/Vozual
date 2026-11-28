# Vozual Live — extensão Chrome (módulo YouTube)

Primeiro adaptador de navegador do Vozual. Esta versão experimental lê as legendas
que o próprio YouTube já renderiza, mantém a sincronização nativa e desenha uma
camada visual Vozual sobre o player.

## O que esta versão faz

- Funciona em páginas `youtube.com` com legendas/CC ativadas pelo usuário.
- Observa os segmentos de legenda do player e acompanha suas atualizações.
- Oculta apenas a pintura da legenda nativa enquanto a camada Vozual está ativa.
- Mostra o texto original e, quando uma regra lexical conservadora corresponde,
  uma etiqueta como `POSSÍVEL SURPRESA`.
- Permite ativar/desativar a camada e as pistas contextuais pelo popup.
- Executa a análise no navegador; não envia texto, áudio ou histórico para servidor.

## Limitações explícitas

- Não captura nem analisa o áudio.
- Não detecta gritos, sussurros, tremor, emoção acústica ou eventos sonoros.
- As etiquetas são pistas baseadas somente no texto, com confiança limitada; não
  são afirmações sobre o estado emocional real do personagem.
- Exige que o usuário ative uma faixa de legenda no YouTube. Não gera transcrição.
- A estrutura interna do YouTube pode mudar; o adaptador depende dos seletores
  atuais do player e precisa de testes recorrentes.
- Este módulo não promete compatibilidade com YouTube Music, embeds ou outros sites.

## Instalação local (modo desenvolvedor)

1. Baixe/clone o repositório.
2. Abra `chrome://extensions`.
3. Ative **Modo do desenvolvedor**.
4. Clique em **Carregar sem compactação**.
5. Selecione a pasta `extension/`.
6. Abra um vídeo no YouTube, ative CC e recarregue a página.

Para desligar, use o popup da extensão ou desative a extensão em `chrome://extensions`.

## Testes

Na pasta raiz do repositório, execute:

```bash
node --test extension/tests/*.test.js
```

## Próxima etapa

Adicionar um adaptador de captura de legendas com testes de integração do player,
depois investigar a análise acústica em tempo real por uma ponte local opt-in.
A ponte de áudio não faz parte deste MVP.
