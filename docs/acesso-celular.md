# Acesso pelo celular

O ATALAIA abre no Android e no iPhone como um app (PWA). Há dois jeitos de chegar lá.

## 1. Na mesma rede Wi-Fi (http)
1. No PC, abra o `iniciar.bat`. No terminal aparece `No celular: http://IP-DO-PC:5000`.
2. No celular (mesmo Wi-Fi), abra esse endereço e entre normalmente.

Por ser `http`, o navegador **não deixa instalar o app** nem receber push. Serve para testar a tela.

**Firewall:** se o celular não abrir o endereço, o Windows está bloqueando a porta 5000. Libere uma vez, num PowerShell **como administrador**:
`New-NetFirewallRule -DisplayName "ATALAIA 5000" -Direction Inbound -Protocol TCP -LocalPort 5000 -Action Allow -Profile Private`
(rede Wi-Fi marcada como "Pública" não é liberada por esse comando de propósito.) Para desfazer: `Remove-NetFirewallRule -DisplayName "ATALAIA 5000"`.

## 2. Com https (necessário para instalar e para push)
1. Uma vez só: `winget install --id Cloudflare.cloudflared`.
2. No PC, abra o **`iniciar-celular.bat`**. Numa janela aparece o endereço `https://….trycloudflare.com` em destaque.
3. Abra esse endereço no celular. O túnel só existe enquanto o `.bat` estiver aberto, e o endereço **muda a cada vez**.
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
