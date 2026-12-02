# Acesso pelo celular

O ATALAIA abre no Android e no iPhone como um app (PWA). Há dois jeitos de chegar lá.

## 1. Na mesma rede Wi-Fi (http)
1. No PC, abra o `iniciar.bat`. No terminal aparece `No celular: http://IP-DO-PC:5000`.
2. No celular (mesmo Wi-Fi), abra esse endereço e entre normalmente.

Por ser `http`, o navegador **não deixa instalar o app** nem receber push. Serve para testar a tela.

**Firewall:** se o celular não abrir o endereço, o Windows está bloqueando a porta 5000. Libere uma vez, num PowerShell **como administrador**:
`New-NetFirewallRule -DisplayName "ATALAIA 5000" -Direction Inbound -Protocol TCP -LocalPort 5000 -Action Allow -Profile Private`
(rede Wi-Fi marcada como "Pública" não é liberada por esse comando de propósito.) Para desfazer: `Remove-NetFirewallRule -DisplayName "ATALAIA 5000"`.

## 2. Com https e URL fixa (necessário para instalar e para push)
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
