# ATALAIA 4.0 — Centro de Inteligência Operacional

Sistema de vigilância com IA para detecção de infrações de EPI em ambientes industriais.

---

## O que é o projeto

O ATALAIA monitora câmeras de segurança em tempo real, detecta automaticamente situações de risco (capacete ausente, colete faltando, etc.) e alerta os responsáveis. Três perfis de acesso:

| Perfil | O que faz |
|---|---|
| **Gestor** | Visão completa: câmeras, alertas, usuários, setores, relatórios, logs. Cria/edita usuários, setores e câmeras e bloqueia contas |
| **Supervisor** | Monitora alertas e câmeras (leitura), atende incidentes (iniciar, resolver, falso positivo) e gera relatório de incidentes |
| **Técnico TI** | Gerencia câmeras (edita URL/FPS/status), consulta logs e gera relatório de câmeras |

---

## Funcionalidades

- **Meu perfil** (todos os perfis): clique no avatar (topo ou menu). Edite o nome de exibição, a **foto** e a **senha** (pede a senha atual).
  - Foto: JPG, PNG ou WebP até 2 MB. O arquivo é validado pelo **conteúdo** (não pela extensão), recortado em quadrado de 256 px e salvo em WebP com nome aleatório em `static/uploads/avatares/` (fora do git). Sem foto, aparecem as iniciais. A foto aparece no topo, no menu e nas listas de equipe.
  - Cada pessoa altera apenas o próprio perfil.
- **Relatórios em PDF**: todo botão "Gerar PDF" abre um modal com tipo, período e observações, e os botões **Baixar PDF** e **Enviar por e-mail**. O PDF é gerado no servidor (fpdf2) com cabeçalho (logo e nome do sistema), período, indicadores, tabela de incidentes/câmeras, observações e rodapé com data/hora e quem gerou. Cada perfil só gera os relatórios que pode ver.
  - > **Envio por e-mail é SIMULADO.** O sistema valida o destinatário, gera o relatório, mostra "Enviando..." e a confirmação, e registra a ação nos logs, mas **não envia e-mail de verdade**. O envio real (SMTP ou serviço de e-mail) é a próxima etapa; o ponto de troca está marcado em `app/relatorios/rotas.py`.
- **Cadastros**: usuários (criar, editar, bloquear/desbloquear), setores e câmeras (criar, editar). Toda ação fica registrada em **Logs do sistema**.
- **Câmeras ao vivo com IA**: cada câmera ativa roda em segundo plano com o YOLO; a Central de Câmeras mostra o vídeo com as caixas, status online/offline e FPS. Incidentes detectados são gravados com foto e aparecem sozinhos no dashboard e nos alertas (toast). Veja a seção [Câmera](#câmera).
- **Notificações push no celular**: gestores e supervisores recebem cada nova infração de EPI (setor, EPI ausente, câmera, gravidade e hora; sem foto nem nome) e técnicos recebem câmera offline. Tocar abre o incidente. Ative em **Meu perfil → Notificações**; gestor e técnico têm o botão **Simular incidente** para demonstrações. Veja [docs/notificacoes-web-push.md](docs/notificacoes-web-push.md).
- **Visual HUD**: transições entre telas (View Transitions), vidro em cabeçalho/menus/modais/avisos, brilho de borda nos cards, avisos (toasts) com barra de tempo. Respeita `prefers-reduced-motion`, `prefers-reduced-transparency` e `prefers-contrast`.

---

## Tecnologia

- **Back-end:** Python 3.11, Flask 3.1, SQLAlchemy 2.0
- **Autenticação:** JWT em cookie HttpOnly via flask-jwt-extended, senhas com bcrypt
- **Banco:** MySQL (configurável via `.env`)
- **Visão Computacional:** YOLOv8 (ultralytics) + OpenCV, rodando em CPU

---

## Estrutura de pastas

```
Atalaia 4.0/
├── app/                    # Pacote Flask (factory, blueprints, auth)
│   ├── __init__.py         # criar_app() — ponto de entrada
│   ├── config.py           # Configuração via .env
│   ├── contexto.py         # Dados do usuário logado para os templates
│   ├── auditoria.py        # Registro de ações nos logs
│   ├── validacao.py        # Validações de formulário (e-mail, CPF, senha)
│   ├── autenticacao/       # Login, logout, decoradores, serviço
│   ├── perfil/             # Meu perfil: nome, foto (Pillow) e senha
│   ├── relatorios/         # Relatórios em PDF (fpdf2) e envio simulado
│   ├── visao/              # Câmeras: fonte, YOLO, serviço em segundo plano, rota do vídeo
│   ├── notificacoes/       # Web Push: inscrição dos aparelhos e envio (pywebpush)
│   └── rotas/              # Blueprints: gestor, supervisor, tecnico
├── src/
│   ├── database.py         # Engine e sessão SQLAlchemy
│   ├── models/             # Tabelas do banco (Usuario, Camera, Incidente...)
│   ├── dao/                # Consultas ao banco por entidade
│   ├── migrations/         # Script SQL do banco
│   └── views/              # HTML Jinja2 (login, gestor, supervisor, tecnico, perfil, componentes)
├── static/                 # Arquivos servidos pelo Flask
│   ├── css/                # base.css (identidade), hud.css (visual HUD), toast.css, login.css
│   ├── js/                 # base.js, toast.js, ao_vivo.js (alertas a cada 5 s), cameras.js, push.js
│   ├── pwa/                # sw.js (service worker: app instalável e notificações push)
│   ├── img/                # logo e imagens
│   └── uploads/            # avatares/ e incidentes/ (criadas sozinhas, ignoradas pelo git)
├── visao_computacional/    # Modelo treinado, config_deteccao.yaml, testar_camera.py, treinar.py
├── tests/                  # Testes automatizados (pytest)
├── docs/                   # Documentação do projeto (veja "Documentação" abaixo)
├── criar_usuarios_teste.py # Script para criar contas iniciais
├── run.py                  # Inicia o servidor
├── requirements.txt
├── .env.example            # Modelo de variáveis de ambiente
└── .gitignore
```

---

## Como executar no Windows

### 1. Pré-requisitos

- Python 3.11 ou superior (marque **"Add Python to PATH"** na instalação)
- MySQL rodando (se usar XAMPP: abra o painel e clique em **Start** ao lado de MySQL)
- Banco de dados chamado `atalaia` criado no MySQL (via phpMyAdmin ou linha de comando)

### 2. Dois cliques e pronto

Dê dois cliques em **`iniciar.bat`**.

O script vai:
- criar o ambiente virtual automaticamente,
- instalar as dependências,
- gerar o `.env` com chave secreta (só na primeira vez),
- criar as tabelas e os usuários de teste,
- abrir o navegador em **http://localhost:5000**.

Ao final aparece um quadro com os acessos de demonstração, por exemplo:

```
==============================================================
   ACESSOS DE DEMONSTRACAO — ATALAIA 4.0
==============================================================
   Perfil       E-mail                         Senha
   ---------------------------------------------------------
   Gestor       gestor@atalaia.com             Gestor@2024
   Supervisor   supervisor@atalaia.com         Superv@2024

   Tecnico      tecnico@atalaia.com            Tecnico@2024
==============================================================
```

> Para alterar e-mails ou senhas dos usuários de teste, edite as variáveis
> `USUARIO_TESTE_*` no arquivo `.env` e execute **`resetar-usuarios.bat`**.

### 3. Rodar os testes

```cmd
pytest tests/ -v
```

Os testes usam SQLite em memória — não é necessário o MySQL para rodá-los. Cobrem login/logout (com CSRF ligado), perfil e foto, relatórios em PDF, permissões por perfil, cadastros, a abertura de todas as telas com dados e as câmeras (com um vídeo gerado no próprio teste, sem câmera real).

> **Banco já existente:** a coluna nova `usuarios.foto_perfil` é criada sozinha ao iniciar o app (ou ao rodar `criar_usuarios_teste.py`). O comando equivalente também está no fim de `src/migrations/AtalaIA.sql`.

### 4. Conferir as telas no navegador (opcional)

Para gerar prints e checar a responsividade (360, 390, 768, 1024, 1366 e 1920 px), instale o Playwright:

```cmd
pip install playwright
python -m playwright install chromium
```

---

## Câmera

O `iniciar.bat` sobe o servidor **e** um serviço para cada câmera com status **ativa**. O serviço lê o vídeo, roda o YOLO, grava os incidentes e reconecta sozinho se a câmera cair. Ele confere o banco a cada 15 s: câmera nova, ativada ou com fonte alterada entra sem reiniciar o servidor.

### Fonte da câmera

No cadastro da câmera (Gestor ou Técnico → Câmeras), o campo **Fonte do vídeo** aceita:

| Fonte | Exemplo |
|---|---|
| URL do celular/câmera IP | `http://192.168.0.15:4747/video` (DroidCam), `rtsp://...` |
| Webcam ou DroidCam por USB | `0`, `1` |
| Arquivo de vídeo | `videos/demo.mp4` (a partir da pasta do projeto) ou caminho completo |

**Para usar um vídeo no lugar da câmera:** crie a pasta `videos/`, coloque o `.mp4` nela e troque a fonte da câmera para `videos/demo.mp4`. O vídeo toca em loop. Vídeos ficam fora do git.

### DroidCam no iPhone, passo a passo

1. Instale o **DroidCam** no iPhone (App Store) e o **cliente DroidCam** no PC (dev47apps.com), só necessário para USB.
2. **Wi-Fi:** iPhone e PC na **mesma rede**. Abra o app; ele mostra o IP, por exemplo `192.168.0.15` e a porta `4747`.
3. **Teste no navegador** do PC: `http://192.168.0.15:4747/video`. Se a imagem aparecer, essa é a fonte. Se não abrir, confira a rede e o firewall do Windows (permita o Python em redes privadas).
4. **Hotspot do iPhone** (sem roteador): ligue o Acesso Pessoal no iPhone, conecte o PC nele e use o IP que o app mostrar (normalmente `172.20.10.1`).
5. **USB:** conecte o cabo, abra o cliente DroidCam no PC, escolha **USB** e clique em **Start**. A câmera vira uma webcam: use a fonte `0` (ou `1`, se o notebook já tiver webcam).
6. O app DroidCam aceita **um programa por vez**: feche a aba do navegador antes de ligar o sistema.

### Testar a câmera sem o servidor

```cmd
.venv\Scripts\python.exe visao_computacional\testar_camera.py http://192.168.0.15:4747/video
.venv\Scripts\python.exe visao_computacional\testar_camera.py 0
.venv\Scripts\python.exe visao_computacional\testar_camera.py videos\demo.mp4 --imgsz 480
```

Abre uma janela com as caixas e o FPS (feche com **Q**). Se não conectar, ele explica o que conferir. Opções: `--imgsz`, `--conf`, `--cada`, `--sem-janela`, `--segundos`.

### Ajustes (`visao_computacional/config_deteccao.yaml`)

- `imgsz` (640): menor = mais rápido. `analisar_a_cada` (3): roda o YOLO a cada N quadros.
- `confianca_minima` (0.5) e `espera_segundos` (30, por câmera + tipo): evitam alertas falsos e repetidos.
- `mapa_classes`: qual classe do modelo vira qual tipo de infração (id ou nome do cadastro). **Começa vazio**: o modelo atual detecta `CAPACETE` e `OCULOS`, ou seja, o EPI **presente**. Para alertar a falta do EPI, treine classes como `SEM_CAPACETE` e mapeie-as.
- `ligado: false` sobe o servidor sem os serviços de câmera.

Cada incidente é salvo com a foto do momento em `static/uploads/incidentes/` e registrado nos logs (`INCIDENTE_DETECTADO`); quedas e retornos de câmera também (`CAMERA_OFFLINE` / `CAMERA_ONLINE`).

**Desempenho (Ryzen 5 4600G, só CPU, 640 px):** cerca de 28 inferências por segundo; o vídeo fica em 30 FPS com o YOLO a cada 3 quadros e em ~23 FPS com o YOLO em todo quadro.

---

## Execução manual (avançado)

Se preferir executar passo a passo sem usar o `iniciar.bat`:

```cmd
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Edite o `.env` e ajuste `JWT_SECRET_KEY` e `DATABASE_URL`, depois:

```cmd
python criar_usuarios_teste.py
python run.py
```

Acesse: **http://localhost:5000**

---

## Variáveis de ambiente

| Variável | Descrição | Exemplo |
|---|---|---|
| `JWT_SECRET_KEY` | Chave secreta para assinar os tokens | string aleatória de 64+ chars |
| `DATABASE_URL` | URL de conexão com o banco | `mysql+pymysql://root:@localhost/atalaia` |
| `FLASK_ENV` | Ambiente (`development` ou `production`) | `development` |
| `FLASK_DEBUG` | Modo debug (`1` = ativo) | `1` |
| `VAPID_PUBLIC_KEY` / `VAPID_PRIVATE_KEY` | Chaves das notificações push (geradas pelo `iniciar.bat`) | `scripts/gerar_chaves_vapid.py` |
| `VAPID_CONTATO` | Contato enviado aos serviços de push | `mailto:seguranca@atalaia.com` |

Em produção, defina `FLASK_ENV=production` para ativar os cookies Secure (HTTPS obrigatório).

---

## Documentação

- [Detecção de EPI](docs/deteccao.md): fluxo câmera → YOLO → incidente, regra de EPI e ponto único de "novo incidente".
- [Acesso pelo celular](docs/acesso-celular.md): mesma rede Wi-Fi, túnel https e instalação como app no Android e no iPhone.
- [Notificações Web Push](docs/notificacoes-web-push.md): o que é enviado, para quem, e o passo a passo do teste no Android e no iPhone.
