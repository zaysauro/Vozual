# Vozual Live — extensão Chrome (módulo YouTube)

Primeiro adaptador de navegador do Vozual. Esta versão experimental lê as legendas
que o próprio YouTube já renderiza, mantém a sincronização nativa e desenha uma
camada visual Vozual sobre o player.

## O que esta versão faz

- Funciona em páginas `youtube.com` com legendas/CC ativadas pelo usuário.
- Observa segmentos de legenda no DOM e acompanha alterações, navegação SPA e fullscreen.
- Recria o overlay quando o player é substituído durante navegação interna.
- Mostra o texto original e, quando uma regra lexical conservadora corresponde,
  uma etiqueta como `POSSÍVEL SURPRESA`.
- Popup informa se o player foi encontrado, se CC está ativo e se o Vozual está ligado.
- Preferências ficam em `chrome.storage.local`, somente neste perfil do navegador.
- Executa a análise no navegador; não envia texto, áudio ou histórico para servidor.

## Instalação local (modo desenvolvedor)

1. Abra `chrome://extensions`.
2. Ative **Modo do desenvolvedor**.
3. Clique em **Carregar sem compactação** e selecione a pasta `extension/`.
4. Abra um vídeo do YouTube, ative CC e recarregue a página.

Após atualizar os arquivos da extensão, clique em **Recarregar** no cartão do Vozual
em `chrome://extensions` e atualize a aba do YouTube.

## Testes

Na raiz do repositório:

```bash
node --test extension/tests/*.test.js
```

## Limitações

- Não captura nem analisa áudio; não detecta gritos, sussurros, tremor ou eventos sonoros.
- As etiquetas são pistas lexicais, não afirmações sobre o estado emocional real.
- Exige que o usuário ative uma faixa CC; não gera transcrição.
- Depende dos seletores DOM atuais do YouTube.
- Netflix e Prime Video não fazem parte deste módulo.

## Próxima etapa

Validar o adaptador em diferentes tipos de legenda, fullscreen e navegação SPA.
Depois, desenvolver uma ponte local opt-in para análise acústica; a ponte de áudio
não faz parte desta versão.
