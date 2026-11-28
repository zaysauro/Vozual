# Vozual Live — extensão Chrome (módulo YouTube)

Adaptador experimental para legendas que o próprio YouTube já renderiza.

## Instalação / atualização

1. Abra `chrome://extensions`.
2. Ative **Modo do desenvolvedor**.
3. Carregue a pasta `extension/` ou clique em **Recarregar** após atualizar os arquivos.
4. Atualize a aba do YouTube, ative CC e abra o popup para consultar o estado.

## Segurança de exibição

A extensão agora monta o overlay diretamente no elemento raiz do player e verifica
se ele está conectado e tem dimensões antes de ocultar a pintura nativa. Se não
conseguir montar ou desenhar a substituição, restaura e mantém as legendas do YouTube.
Desativar o Vozual também restaura imediatamente a legenda original.

## Funcionalidade

- Lê apenas legendas já renderizadas pelo YouTube.
- Mostra o texto original e pistas lexicais opcionais, conservadoras.
- Preferências em `chrome.storage.local`; nenhum texto, áudio ou histórico é enviado.
- O popup informa quando o script está ativo ou quando é necessário recarregar a aba.

## Limitações

- Não captura nem analisa áudio; não detecta gritos, sussurros, tremor ou sons.
- As etiquetas são hipóteses textuais, não afirmações sobre o estado emocional.
- Exige CC ativado; não gera transcrição.
- Depende da estrutura DOM atual do YouTube. Netflix e Prime Video não estão incluídos.

## Testes

Na raiz do repositório:

```bash
node --test extension/tests/*.test.js
```
