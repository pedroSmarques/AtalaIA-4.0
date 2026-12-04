# Notificações Web Push

O ATALAIA avisa no celular (mesmo com o app fechado):

| Quando | Quem recebe | Título | Corpo | Ao tocar |
|---|---|---|---|---|
| Novo incidente | Gestores e supervisores | `Infração de EPI — {setor}` | EPI ausente, câmera, gravidade e horário | detalhe do incidente |
| Câmera ficou offline (estava online) | Técnicos | `Câmera offline — {setor}` | câmera e horário | Central de câmeras do técnico |
| **Simular incidente** (gestor e técnico) | gestores e supervisores | igual ao de uma infração real | igual ao real | o incidente |

A notificação **não leva foto nem nome de pessoa**. Avisos da mesma câmera usam a mesma `tag`
(`camera-{id}`): o novo substitui o anterior na bandeja em vez de empilhar.

## Como funciona

```
YOLO → salvar_incidente → app/visao/eventos.py (ponto único de "novo incidente")
     → app/notificacoes/push.py: agenda o envio numa thread própria (a câmera não espera a rede)
     → pywebpush → serviço de push do navegador (Google / Apple / Mozilla) → celular
     → static/pwa/sw.js: evento "push" mostra a notificação; "notificationclick" abre o incidente
```

- **Chaves VAPID** ficam só no `.env` (`VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_CONTATO`). O `iniciar.bat`
  gera na primeira vez (`scripts/gerar_chaves_vapid.py`). Não troque as chaves: todas as inscrições deixam de valer.
  Sem chaves o sistema funciona normalmente, só não envia push.
- **Inscrições**: tabela `InscricaoPush` (um usuário pode ter vários aparelhos). Rotas `POST /notificacoes/push/inscrever`
  e `/notificacoes/push/cancelar`, com login (JWT) e CSRF (cabeçalho `X-CSRF-TOKEN`). Só aceita endereços dos
  serviços de push dos navegadores.
- **Expiradas**: se o serviço responde 404 ou 410 (app desinstalado, permissão retirada), a inscrição é apagada.
- **Histórico**: cada envio de incidente grava em `notificacoesPush` (`enviado` ou `falha`) por usuário.
- **Sessão expirada**: ao tocar, o login abre e, depois de entrar, volta direto ao incidente (`?proxima=`).
- **Camera offline**: só avisa quando a câmera estava online e caiu, no máximo uma vez a cada 10 min por câmera.

## Onde ativar

- **Gestor e supervisor**: aparece o aviso **"Ativar notificações"** no canto da tela. A permissão do navegador só é
  pedida ao tocar em **Ativar** (nunca ao abrir a página). "Agora não" esconde o aviso até fechar o app.
- **Todos**: **Meu perfil → Notificações** mostra o estado deste aparelho (ativas, desativadas, bloqueadas) e os
  botões **Ativar** / **Desativar neste aparelho**. Gestor e técnico têm também **Simular incidente** e **Limpar simulações**.

## Teste no Android (Chrome)

1. No PC, abra o **`iniciar-celular.bat`** (push exige https; veja [acesso-celular.md](acesso-celular.md)).
2. No celular, abra o endereço `https://cortex-scribble-husked.ngrok-free.dev` no **Chrome** e entre como **gestor**.
3. (Recomendado) Menu ⋮ → **Instalar app** e abra pelo ícone **Atalaia**.
4. Toque em **Ativar** no aviso "Ativar notificações" (ou em Meu perfil → Notificações) → **Permitir**.
5. Em **Meu perfil**, toque em **Simular incidente** → **Simular agora**. Bloqueie a tela: o aviso deve chegar em segundos.
6. Teste real: deixe a câmera ligada e passe na frente dela sem capacete. Chega "Infração de EPI — {setor}";
   tocar abre o detalhe do incidente.

## Teste no iPhone (Safari, iOS 16.4 ou superior)

1. No PC, abra o **`iniciar-celular.bat`**.
2. No iPhone, abra o endereço https no **Safari**.
3. Toque em **Compartilhar** → **Adicionar à Tela de Início** → **Adicionar**.
   Sem isso o iPhone **não** recebe push (o sistema mostra essa explicação no lugar do botão).
4. Abra o ATALAIA **pelo ícone** da Tela de Início, entre como gestor e toque em **Ativar** → **Permitir**.
5. Meu perfil → **Simular incidente** → **Simular agora**.

> O endereço do túnel muda a cada vez que o `iniciar-celular.bat` é aberto. Como o app instalado fica preso ao
> endereço antigo, depois de reabrir o túnel é preciso abrir o endereço novo, reinstalar e ativar de novo.

## Problemas comuns

| Sintoma | Causa / solução |
|---|---|
| "Precisa do endereço https" | Abriu por `http://IP:5000`. Use o link do `iniciar-celular.bat`. |
| "Bloqueadas pelo navegador" | Permissão negada. Android: cadeado → Permissões → Notificações. iPhone: Ajustes → Notificações → Atalaia. |
| "Servidor sem as chaves" | Falta `VAPID_*` no `.env`. Rode `.venv\Scripts\python.exe scripts\gerar_chaves_vapid.py` e reinicie. |
| Simulação não chega no celular | Ative as notificações no celular com uma conta de gestor ou supervisor (o técnico não recebe infrações). |
| Não chega com o celular em economia de bateria | O Android pode atrasar; tire o Chrome da otimização de bateria. |

## Testes automáticos

`tests/test_notificacoes_push.py`: inscrição exige login e CSRF, endpoint fora dos serviços de push é recusado,
envio chamado ao criar incidente (gestor e supervisor, sem foto/nome), envio fora da thread da câmera, inscrições
expiradas (404/410) removidas, câmera offline só para técnicos, simulação (tests/test_simulacao.py) e volta ao incidente
depois do login.

## Simular incidente (demonstração)

Em **Meu perfil** (gestor ou técnico): escolha câmera, EPI ausente e gravidade e toque em **Simular agora**.
O incidente é gravado pelo mesmo caminho da detecção (push, painel, contadores e alertas ao vivo), com a
foto atual da câmera ou uma imagem de exemplo. Fica marcado como **Simulação** nas telas, não entra nos
relatórios (há a opção **Incluir simulações**, desligada) e **Limpar simulações** remove só os simulados.
Há um limite de uma simulação a cada 10 s por usuário, e os logs registram quem simulou e quando.
