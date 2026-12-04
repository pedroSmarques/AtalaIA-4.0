# Acesso pelo celular

O ATALAIA abre no Android e no iPhone como um app (PWA). Há dois jeitos de chegar lá.

| Quero | Endereço | Como ligar |
|---|---|---|
| **Navegar** pelo sistema, no mesmo Wi-Fi | `http://IP-DO-PC:5000` | `iniciar.bat` (ou `iniciar-celular.bat`) |
| **Notificações** e instalar o app | `https://cortex-scribble-husked.ngrok-free.dev` | `iniciar-celular.bat` |

Com o `iniciar-celular.bat` aberto os dois endereços funcionam ao mesmo tempo. Cada endereço tem o seu próprio login. Os cookies acompanham a conexão: no https saem protegidos (`Secure`), no http da rede local não, senão o celular os descarta e volta para o login.

## 1. Na mesma rede Wi-Fi (http): para navegar
1. No PC, abra o `iniciar.bat`. No terminal aparece `No celular: http://IP-DO-PC:5000`.
2. No celular (mesmo Wi-Fi), abra esse endereço e entre normalmente.

Por ser `http`, o navegador **não instala o app nem recebe notificações**; a tela avisa "Notificações exigem o endereço https". O tráfego não é cifrado: use só em rede de confiança.

**Firewall:** se o celular não abrir o endereço, o Windows está bloqueando a porta 5000. Libere uma vez, num PowerShell **como administrador**:
`New-NetFirewallRule -DisplayName "ATALAIA 5000" -Direction Inbound -Protocol TCP -LocalPort 5000 -Action Allow -Profile Private`
(rede Wi-Fi marcada como "Pública" não é liberada por esse comando de propósito.) Para desfazer: `Remove-NetFirewallRule -DisplayName "ATALAIA 5000"`.

## 2. Com https e URL fixa: para instalar e receber notificações
O endereço é sempre o mesmo: **https://cortex-scribble-husked.ngrok-free.dev** (ngrok, domínio fixo).

**Uma vez por computador:**
1. `winget install ngrok.ngrok`
2. `ngrok config add-authtoken SEU_TOKEN` (o token fica na configuração do ngrok, nunca no projeto). Em **outro computador**, rode esse comando antes de tudo.
3. No `.env`: `NGROK_DOMINIO=cortex-scribble-husked.ngrok-free.dev` e `PORTA=5000` (modelo no `.env.example`). A `PORTA` é a mesma em que o Flask roda.

**Todo dia:** abra o **`iniciar-celular.bat`**. Uma janela mostra o endereço fixo em destaque. O túnel só existe enquanto o `.bat` estiver aberto.

- **Página de aviso do ngrok (plano grátis):** na primeira visita aparece "You are about to visit...". Toque em **Visit Site** uma vez; depois não aparece mais naquele aparelho.
- Como o endereço não muda, **instale o app no iPhone/Android uma única vez** (veja abaixo). Não precisa reinstalar.
- Se o `.bat` avisar que falta o authtoken, rode o comando do passo 2.
- Alternativa sem conta: `cloudflared` (`winget install --id Cloudflare.cloudflared`, `cloudflared tunnel --url http://localhost:5000`), mas o endereço `trycloudflare.com` muda a cada vez e o app instalado deixa de abrir.

Quem tiver o link vê a tela de login: não compartilhe fora da equipe.

## Instalar no Android (Chrome)
1. Abra o endereço https no **Chrome** e faça login.
2. Menu ⋮ → **Instalar app** (ou "Adicionar à tela inicial").
3. Abra pelo ícone **Atalaia** na tela inicial.

## Instalar no iPhone (Safari)
1. Abra o endereço https no **Safari** (outro navegador não instala).
2. Toque em **Compartilhar** (quadrado com seta) → **Adicionar à Tela de Início** → **Adicionar**.
3. Abra pelo ícone **Atalaia** na Tela de Início.

> **Push no iPhone:** só funciona com o app **adicionado à Tela de Início** (não vale abrir pelo Safari) e com **iOS 16.4 ou superior**. Em Android, o push funciona no Chrome com https.

## Ativar as notificações no celular (https)
1. Abra o endereço https (no iPhone, pelo ícone na Tela de Início) e entre.
2. Toque no avatar → **Meu perfil** → **Notificações** → **Ativar notificações** → **Permitir**.
3. Como gestor, toque em **Enviar notificação de teste**. O aviso chega em poucos segundos.

A janela do sistema mostra o resultado de cada envio: `push enviado com sucesso`, `push: inscricao expirada` (é apagada; ative de novo no aparelho), `push: erro de rede` ou `push recusado pelo servico`.

## Já tinha o app antigo instalado?
Vale para o ícone criado com outro endereço (por exemplo `trycloudflare.com` ou o IP do PC) ou para um app que fica voltando ao login:
1. Apague o ícone **Atalaia** (Android: segure → **Desinstalar**; iPhone: segure → **Remover App**).
2. Limpe os dados do endereço antigo (Android: Chrome → **Configurações** → **Configurações do site** → **Todos os sites**; iPhone: **Ajustes** → **Safari** → **Avançado** → **Dados dos Sites**).
3. Abra o endereço https, entre, instale de novo e ative as notificações.

Se o app já era do endereço https atual, basta fechá-lo por completo e abrir de novo.
