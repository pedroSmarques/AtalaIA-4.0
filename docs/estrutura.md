# Estrutura do projeto

Como as pastas se encaixam no MVC: **Model** = `src/models/` (tabelas) e `src/dao/` (consultas);
**View** = `src/views/` (templates Jinja) e `static/` (CSS, JS, imagens); **Controller** = `app/` (rotas e as
regras que elas usam).

```
Atalaia 4.0/
├── app/                        # Controller: pacote Flask (criar_app, rotas e regras de negócio)
│   ├── autenticacao/           # login, logout, renovação do token e proteção das rotas por cargo
│   ├── manutencao/             # avisos de câmera com defeito/queda e comunicado em PDF
│   ├── notificacoes/           # Web Push: inscrição dos aparelhos e envio (pywebpush)
│   ├── perfil/                 # Meu perfil: nome, foto e senha
│   ├── relatorios/             # relatórios em PDF, análise com IA e envio por e-mail (simulado)
│   ├── rotas/                  # telas de cada perfil: gestor, supervisor, técnico (+ comum.py)
│   ├── seguranca/              # detecção de SQLi/XSS e registro dos eventos de segurança
│   ├── simulacao/              # "Simular incidente" para demonstrações
│   └── visao/                  # câmeras: fonte de vídeo, YOLO, regra de EPI, serviço em segundo plano
├── src/
│   ├── models/                 # Model: uma classe por tabela (SQLAlchemy)
│   ├── dao/                    # Model: consultas ao banco, uma classe por tabela
│   ├── migrations/             # script SQL do banco (AtalaIA.sql)
│   ├── views/                  # View: templates Jinja (base.html, login.html)
│   │   ├── componentes/        # peças reaproveitadas: avatar, formulários, modais, navegação
│   │   ├── erros/              # páginas 401, 403, 404 e 500
│   │   ├── gestor/             # telas do gestor
│   │   ├── login/              # primeiro acesso (troca da senha provisória)
│   │   ├── perfil/             # Meu perfil
│   │   ├── supervisor/         # telas do supervisor
│   │   └── tecnico/            # telas do técnico de TI
│   └── database.py             # conexão com o banco e colunas novas em bancos antigos
├── static/                     # View: arquivos servidos direto ao navegador
│   ├── css/                    # base (identidade), hud (visual), login, tecnico, toast
│   ├── js/                     # scripts das telas (ao vivo, câmeras, push, toasts...)
│   ├── img/                    # logo, fundo do login e ícones do app (pwa/)
│   ├── pwa/                    # sw.js: service worker (app instalável e notificações)
│   └── uploads/                # fotos de perfil e de incidentes (criada sozinha, fora do git)
├── visao_computacional/        # modelo YOLO, config_deteccao.yaml e ferramentas de câmera/treino
│   ├── dataset/                # fotos rotuladas do Roboflow (train/valid/test)
│   └── runs/                   # resultados do treino e pesos (best.pt fora do git)
├── scripts/                    # utilitários: chaves VAPID, chave da IA, ícones do app, túnel ngrok
├── tests/                      # testes automatizados (pytest, SQLite em memória)
├── docs/                       # documentação (esta pasta)
│   └── arquivo/                # documentos antigos guardados como histórico
├── guia-atalaia/               # site-guia do projeto (mapa, explicações, quiz)
├── run.py                      # inicia o servidor e os serviços das câmeras
├── criar_usuarios_teste.py     # cria as tabelas e os usuários de demonstração
├── criar_usuario_tecnico.py    # cria uma conta de técnico pelo terminal
├── iniciar.bat                 # dois cliques: prepara tudo e sobe o sistema
├── iniciar-celular.bat         # igual, com túnel https para o celular
├── resetar-usuarios.bat        # recria os usuários de demonstração
├── requirements.txt            # dependências do Python
├── pyproject.toml              # padrão do Python (ruff)
├── .prettierrc / .editorconfig # padrão do JS/CSS e do editor
└── .env.example                # modelo das variáveis de ambiente
```

## Manter o padrão

```cmd
.venv\Scripts\python.exe -m ruff format .
.venv\Scripts\python.exe -m ruff check .
npx prettier --write "static/**/*.{js,css}"
```

Templates Jinja não passam pelo prettier (ele quebra `{% %}`): indentação de 2 espaços, à mão.
