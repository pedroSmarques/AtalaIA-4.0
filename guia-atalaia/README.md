# Guia interativo do ATALAIA 4.0

Site de estudo em formato de jogo. Para abrir: **dois cliques em `index.html`** (não precisa de servidor nem internet).

## Atualizar o mapa

Criou, renomeou ou apagou arquivos no projeto? Na pasta do projeto, rode:

    python guia-atalaia/gerar_mapa.py

Depois recarregue a página. O script só lê **nomes** de arquivos e reescreve `dados/mapa.js`.
Ficam de fora: `.env`, `.venv`, `__pycache__`, `.git`, datasets, pesos de modelo, vídeos e `uploads`.

Arquivo novo sem explicação aparece como **"a explicar"** (no mapa da fase 1 e na busca).

## Editar os textos

| Arquivo | O que tem |
|---|---|
| `dados/conteudo.js` | as fichas (flashcards). As instruções estão no topo do arquivo |
| `dados/jogo.js` | fases, quiz, "Siga a requisição", modo banca e glossário |
| `dados/mapa.js` | gerado pelo script: não editar |

Salve e recarregue a página. Se a tela ficar vazia, quase sempre é uma vírgula ou aspas faltando
(o console do navegador, tecla F12, mostra a linha).

**Nunca** escreva no guia: senhas, chaves, tokens, e-mails, o endereço do túnel, nomes ou fotos de pessoas.

## Usar no celular

Copie a pasta `guia-atalaia` inteira para o celular ou publique-a num lugar que o grupo acesse.
O progresso fica salvo no navegador de cada aparelho (botão "Reiniciar progresso" na tela inicial).

As fontes (Manrope, JetBrains Mono e Barlow Condensed, licença SIL OFL) estão embutidas em `css/fontes.css`.
