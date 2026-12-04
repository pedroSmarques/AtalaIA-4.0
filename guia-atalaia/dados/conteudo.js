/*
 * FICHAS DO GUIA — pode editar à vontade (é só texto).
 *
 * Cada ficha explica um arquivo, uma pasta ou um grupo de arquivos parecidos:
 *   id        nome interno, sem repetir
 *   nome      título da ficha
 *   caminhos  quais itens do mapa ela explica:
 *             "run.py"          um arquivo
 *             "app/visao/"      só a pasta
 *             "static/img/**"   a pasta e tudo o que há dentro
 *   fase      em qual fase aparece (1 a 7)
 *   camada    parte do MVC ou do sistema
 *   pergunta  frente do flashcard
 *   oque      o que é, em uma frase
 *   analogia  comparação do dia a dia
 *   entra     quem chama / de onde vem a informação
 *   sai       para onde vai
 *   trecho    pedaço real do código (até 10 linhas); comentários simples podem ser acrescentados
 *   apagar    o que acontece se apagar
 *
 * Nunca escreva aqui senhas, chaves, tokens, e-mails ou nomes de pessoas.
 */
window.CONTEUDO = [

/* ==================================================================== FASE 1 */
{
  id: "pasta-app", nome: "Pasta app/", caminhos: ["app/"], fase: 1, camada: "Controller e regras",
  pergunta: "Onde fica o “cérebro” que recebe os cliques e decide o que fazer?",
  oque: "É onde ficam as rotas e as regras do sistema: o papel de Controller do MVC.",
  analogia: "A recepção e a gerência de um prédio: recebem o pedido, decidem quem resolve e devolvem a resposta.",
  entra: "Pedidos do navegador e do celular; quadros das câmeras.",
  sai: "Chama os DAOs (src/dao) e entrega telas (src/views).",
  trecho: { arquivo: "app/__init__.py", codigo: String.raw`# cada "blueprint" é um grupo de rotas (uma ala do prédio)
app.register_blueprint(autenticacao_bp)
app.register_blueprint(gestor_bp)
app.register_blueprint(supervisor_bp)
app.register_blueprint(tecnico_bp)` },
  apagar: "O sistema não liga: não sobra nenhuma rota nem regra."
},
{
  id: "pasta-src", nome: "Pasta src/", caminhos: ["src/"], fase: 1, camada: "Model e View",
  pergunta: "Onde moram os dados e as telas?",
  oque: "Guarda os Models, os DAOs, a ligação com o banco e as Views (telas).",
  analogia: "O arquivo da empresa (fichas e arquivistas) junto com a vitrine que o público vê.",
  entra: "Pedidos vindos de app/.",
  sai: "Consultas ao banco MySQL e páginas HTML prontas.",
  trecho: { arquivo: "app/__init__.py", codigo: String.raw`app = Flask(
    __name__,
    template_folder=os.path.join(raiz, "src", "views"),   # onde estão as telas
    static_folder=os.path.join(raiz, "static"),           # CSS, JS e imagens
)` },
  apagar: "Sem Models e sem telas: nada funciona."
},
{
  id: "pasta-controllers", nome: "src/controllers/ (vazia)", caminhos: ["src/controllers/**"], fase: 1, camada: "Controller (reservada)",
  pergunta: "Se o projeto é MVC, onde estão os controllers?",
  oque: "Pasta vazia: neste projeto o papel de Controller é feito pelas rotas dentro de app/.",
  analogia: "Uma sala com a placa na porta, mas a equipe trabalha no andar de cima.",
  entra: "Ninguém.",
  sai: "Nada.",
  trecho: { arquivo: "app/rotas/gestor.py", codigo: String.raw`# um "controller" de verdade mora em app/: recebe o pedido e responde
@gestor_bp.route("/setores", methods=["POST"])
@perfil_requerido("Gestor")
def criar_setor():` },
  apagar: "Nada muda: o Git nem guarda pastas vazias."
},
{
  id: "pasta-static", nome: "Pasta static/", caminhos: ["static/"], fase: 1, camada: "View (arquivos prontos)",
  pergunta: "De onde vêm as cores, os ícones e os botões que respondem ao toque?",
  oque: "Arquivos que o navegador baixa do jeito que estão: CSS, JavaScript, imagens e o service worker.",
  analogia: "A tinta, os móveis e os interruptores da vitrine.",
  entra: "As telas (base.html e login.html) pedem esses arquivos.",
  sai: "Rodam dentro do navegador de quem usa.",
  trecho: { arquivo: "src/views/base.html", codigo: String.raw`<link rel="stylesheet" href="{{ url_for('static', filename='css/base.css') }}">
<link rel="stylesheet" href="{{ url_for('static', filename='css/hud.css') }}">
<link rel="stylesheet" href="{{ url_for('static', filename='css/toast.css') }}">
<script src="{{ url_for('static', filename='js/toast.js') }}" defer></script>` },
  apagar: "As páginas abrem sem estilo e sem atualização automática, notificação ou modais."
},
{
  id: "pasta-docs", nome: "Documentação (docs/ e README)", caminhos: ["docs/**", "README.md"], fase: 1, camada: "Documentação",
  pergunta: "Onde o grupo anota como o sistema funciona?",
  oque: "Textos explicando login, banco, detecção, notificações, celular, logs e treino do modelo.",
  analogia: "O manual do proprietário.",
  entra: "Escrito pelo grupo.",
  sai: "Lido por quem vai estudar ou mexer no projeto.",
  trecho: { arquivo: "docs/deteccao.md", codigo: String.raw`**Fluxo:** câmera → quadro → YOLO (EPI + pessoas) → regra → incidente no banco → painel/alertas.` },
  apagar: "O sistema continua funcionando, mas o grupo perde o manual. Atenção: alguns textos antigos (login com session) já não batem com o código, que usa JWT."
},
{
  id: "pasta-tests", nome: "Testes (tests/)", caminhos: ["tests/**"], fase: 1, camada: "Testes",
  pergunta: "Como saber se uma mudança não quebrou nada?",
  oque: "Testes automáticos de login, cadastros, câmeras, EPI, notificações, relatórios e segurança.",
  analogia: "O controle de qualidade da fábrica: testa cada peça antes de entregar.",
  entra: "Comando pytest.",
  sai: "Aprovado ou reprovado, com o motivo. Usam um banco temporário na memória, sem MySQL e sem câmera real.",
  trecho: { arquivo: "tests/conftest.py", codigo: String.raw`class ConfigTeste(Config):
    TESTING = True
    DATABASE_URL = "sqlite:///:memory:"   # banco de mentira, só na memória
    JWT_COOKIE_SECURE = False` },
  apagar: "O sistema roda igual, mas erros passam a ser descobertos só por quem usa."
},
{
  id: "pasta-scripts", nome: "Pasta scripts/", caminhos: ["scripts/"], fase: 1, camada: "Ferramentas",
  pergunta: "Onde ficam os pequenos programas de preparação?",
  oque: "Ferramentas rodadas à mão (ou pelos .bat): chaves de notificação, ícones, chave da IA e túnel https.",
  analogia: "A caixa de ferramentas do zelador.",
  entra: "Você ou os arquivos .bat.",
  sai: "Gravam configurações no .env, geram ícones ou abrem o túnel.",
  trecho: { arquivo: "scripts/gerar_chaves_vapid.py", codigo: String.raw`RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARQUIVO_ENV = os.path.join(RAIZ, ".env")   # as chaves ficam só neste arquivo local` },
  apagar: "O sistema roda, mas configurar notificações e celular vira trabalho manual."
},
{
  id: "run", nome: "run.py", caminhos: ["run.py"], fase: 1, camada: "Inicialização",
  pergunta: "Qual arquivo liga o servidor?",
  oque: "Cria o aplicativo, liga os serviços de câmera e coloca o servidor no ar.",
  analogia: "A chave geral que acende o prédio.",
  entra: "iniciar.bat (ou o comando python run.py).",
  sai: "app/__init__.py (monta o app) e app/visao/servico.py (liga as câmeras).",
  trecho: { arquivo: "run.py", codigo: String.raw`app = criar_app()   # monta o sistema

if not get_debug_flag() or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
    from app.visao.servico import iniciar_servicos
    iniciar_servicos(app)   # liga uma "vigia" para cada câmera ativa
app.run(host="0.0.0.0", port=PORTA, threaded=True)   # aceita celular na mesma rede` },
  apagar: "Não há como ligar o sistema."
},
{
  id: "app-init", nome: "app/__init__.py", caminhos: ["app/__init__.py"], fase: 1, camada: "Montagem do app",
  pergunta: "Onde todas as peças são encaixadas?",
  oque: "A função criar_app() configura o Flask, o banco, o login e registra todas as rotas.",
  analogia: "A planta de montagem: diz onde cada peça encaixa.",
  entra: "run.py, os testes e os scripts.",
  sai: "Configuração, banco, rotas, segurança, notificações e páginas de erro.",
  trecho: { arquivo: "app/__init__.py", codigo: String.raw`app.config.from_object(config_class)

# http na rede local ou https pelo tunel
aplicar_acesso(app)

# Inicializa o banco de dados
inicializar_banco(app.config["DATABASE_URL"])` },
  apagar: "criar_app deixa de existir e nada inicia."
},
{
  id: "app-config", nome: "app/config.py", caminhos: ["app/config.py"], fase: 1, camada: "Configuração",
  pergunta: "Onde se define quanto tempo o login dura?",
  oque: "Reúne os ajustes do sistema, lendo os segredos do arquivo .env.",
  analogia: "O quadro de regras na parede.",
  entra: "Arquivo .env (que não vai para o Git).",
  sai: "app/__init__.py usa esses valores.",
  trecho: { arquivo: "app/config.py", codigo: String.raw`JWT_TOKEN_LOCATION = ["cookies"]                    # o crachá viaja em cookie
JWT_COOKIE_SAMESITE = "Lax"
JWT_COOKIE_HTTPONLY = True                          # JavaScript não lê o cookie
JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=15)    # crachá curto
JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=7)       # renovação
JWT_COOKIE_CSRF_PROTECT = True                      # exige a segunda conferência` },
  apagar: "O app não inicia: ninguém sabe a chave do login nem o endereço do banco."
},
{
  id: "iniciar-bat", nome: "iniciar.bat", caminhos: ["iniciar.bat"], fase: 1, camada: "Inicialização (Windows)",
  pergunta: "O que acontece ao dar dois cliques para ligar?",
  oque: "Confere o Python, cria o ambiente, instala dependências, prepara o banco e inicia o servidor.",
  analogia: "O checklist de abertura da loja.",
  entra: "Dois cliques de quem vai usar.",
  sai: "requirements.txt, criar_usuarios_teste.py e run.py.",
  trecho: { arquivo: "iniciar.bat", codigo: String.raw`echo [6/6] Iniciando servidor e os servicos das cameras ativas...
.venv\Scripts\python.exe run.py` },
  apagar: "Dá para ligar pelo terminal, mas cada passo teria de ser feito à mão."
},
{
  id: "requirements", nome: "requirements.txt", caminhos: ["requirements.txt"], fase: 1, camada: "Configuração",
  pergunta: "Como o computador sabe o que precisa instalar?",
  oque: "Lista das bibliotecas usadas: Flask, SQLAlchemy, JWT, bcrypt, YOLO, push, PDF e IA.",
  analogia: "A lista de compras da receita.",
  entra: "iniciar.bat roda a instalação.",
  sai: "Bibliotecas instaladas na pasta .venv.",
  trecho: { arquivo: "requirements.txt", codigo: String.raw`flask==3.1.0                 # servidor web
sqlalchemy==2.0.36           # conversa com o banco
flask-jwt-extended==4.7.1    # login com JWT
bcrypt==4.2.1                # protege senhas
ultralytics>=8.3.0           # YOLO
pywebpush>=2.0               # notificações` },
  apagar: "Num computador novo ninguém sabe o que instalar."
},
{
  id: "env-example", nome: ".env.example", caminhos: [".env.example"], fase: 1, camada: "Configuração",
  pergunta: "Por que existe um “modelo” de arquivo de segredos?",
  oque: "Mostra quais configurações o .env precisa ter, sem os valores reais.",
  analogia: "Um formulário em branco: mostra os campos, não as respostas.",
  entra: "Copiado para virar o .env em cada computador.",
  sai: "O .env real (fora do Git) é lido por app/config.py.",
  trecho: { arquivo: ".env.example", codigo: String.raw`# Copie este arquivo para .env e preencha os valores reais` },
  apagar: "Nada quebra na hora, mas quem instalar o projeto não saberá o que preencher."
},
{
  id: "git", nome: ".gitignore e .gitattributes", caminhos: [".gitignore", ".gitattributes"], fase: 1, camada: "Configuração do Git",
  pergunta: "Como evitar que segredos e fotos vão para o GitHub?",
  oque: "Dizem ao Git o que ignorar (segredos, pesos, fotos) e como tratar os arquivos.",
  analogia: "A lista do que nunca sai de casa.",
  entra: "O Git lê antes de salvar uma versão.",
  sai: "Arquivos sensíveis ficam só no computador.",
  trecho: { arquivo: ".gitignore", codigo: String.raw`# Variáveis de ambiente / segredos
.env
.env.*
!.env.example

# Fotos de perfil enviadas pelos usuarios
static/uploads/` },
  apagar: "Risco de enviar por engano o .env, fotos de pessoas e arquivos enormes."
},
{
  id: "erros", nome: "app/erros.py", caminhos: ["app/erros.py"], fase: 1, camada: "Controller",
  pergunta: "Quem mostra a tela de “acesso negado”?",
  oque: "Define o que acontece em cada erro: 401, 403, 404, arquivo grande e erro interno.",
  analogia: "A plaquinha “em manutenção” ou “proibido entrar” certa para cada porta.",
  entra: "O Flask, quando algo dá errado.",
  sai: "Telas em src/views/erros e registro de segurança no caso de 403.",
  trecho: { arquivo: "app/erros.py", codigo: String.raw`@app.errorhandler(404)
def nao_encontrado(e):
    return render_template("erros/404.html"), 404

@app.errorhandler(500)
def erro_interno(e):
    return render_template("erros/500.html"), 500` },
  apagar: "O app não inicia (ele importa este arquivo); sem ele os erros apareceriam crus."
},

/* ==================================================================== FASE 2 */
{
  id: "pasta-models", nome: "src/models/", caminhos: ["src/models/", "src/models/__init__.py"], fase: 2, camada: "Model",
  pergunta: "O que é um Model?",
  oque: "Cada arquivo descreve uma tabela do banco como uma classe; o __init__.py é o índice da pasta.",
  analogia: "A ficha de cadastro em branco: diz quais campos existem.",
  entra: "DAOs e rotas importam daqui.",
  sai: "O SQLAlchemy transforma em tabelas do MySQL.",
  trecho: { arquivo: "src/models/__init__.py", codigo: String.raw`# índice: um import só para pegar qualquer ficha
from .setor import Setor, NivelRiscoEnum
from .usuario import Usuario, CargoEnum, StatusContaEnum
from .camera import Camera, StatusCameraEnum
from .incidente import Incidente, StatusAtendimentoEnum` },
  apagar: "Ninguém consegue ler nem gravar dados: o sistema não inicia."
},
{
  id: "m-usuario", nome: "models/usuario.py", caminhos: ["src/models/usuario.py"], fase: 2, camada: "Model",
  pergunta: "Quais dados formam a ficha de um usuário?",
  oque: "Tabela Usuarios: nome, e-mail, senha embaralhada (hash), cargo, situação da conta e foto.",
  analogia: "A ficha funcional de cada empregado.",
  entra: "UsuarioDAO cria e busca.",
  sai: "Usado no login, na autorização e nas telas.",
  trecho: { arquivo: "src/models/usuario.py", codigo: String.raw`class Usuario(Base):
    __tablename__ = "Usuarios"

    id_usuario = Column(Integer, primary_key=True, autoincrement=True)
    senha_hash = Column(String(255), nullable=False)    # nunca a senha pura
    cargo = Column(Enum(CargoEnum), nullable=False)     # Gestor, Supervisor ou Tecnico
    status_conta = Column(Enum(StatusContaEnum), nullable=False)
    # sobe a cada desativação: derruba os logins antigos
    versao_sessao = Column(Integer, nullable=False, default=0, server_default="0")` },
  apagar: "Ninguém consegue entrar no sistema."
},
{
  id: "m-setor", nome: "models/setor.py e associacoes.py", caminhos: ["src/models/setor.py", "src/models/associacoes.py"], fase: 2, camada: "Model",
  pergunta: "Como uma pessoa pode acompanhar vários setores?",
  oque: "Setor da fábrica e a tabela de ligação entre setores e usuários (muitos para muitos).",
  analogia: "Uma lista de presença: quem trabalha em qual sala.",
  entra: "SetorDAO e os formulários de setor.",
  sai: "Câmeras pertencem a um setor; avisos de câmera respeitam os setores da pessoa.",
  trecho: { arquivo: "src/models/associacoes.py", codigo: String.raw`# tabela só de ligação: guarda pares (setor, usuário)
setor_usuario = Table(
    "setor_usuario",
    Base.metadata,
    Column("fk_Setor_id_setor", Integer, ForeignKey("Setor.id_setor", ondelete="CASCADE"), primary_key=True),` },
  apagar: "Câmeras ficam sem setor e o sistema não inicia."
},
{
  id: "m-camera", nome: "models/camera.py e tipo_infracao.py", caminhos: ["src/models/camera.py", "src/models/tipo_infracao.py"], fase: 2, camada: "Model",
  pergunta: "O que o banco sabe sobre cada câmera?",
  oque: "Câmera (código, endereço do vídeo, status, FPS, setor) e tipo de infração (nome e gravidade).",
  analogia: "A ficha de cada vigia e o catálogo de multas.",
  entra: "CameraDAO e TipoInfracaoDAO.",
  sai: "O serviço de câmeras lê para saber quais ligar; o incidente aponta para os dois.",
  trecho: { arquivo: "src/models/camera.py", codigo: String.raw`codigo_identificador = Column(String(50), nullable=False)
url_rtsp_stream = Column(String(512), nullable=False)   # de onde vem o vídeo
fps_operacao = Column(Integer, nullable=False)          # quadros por segundo
fk_Setor_id_setor = Column(Integer, ForeignKey("Setor.id_setor"), nullable=False)` },
  apagar: "Não há como cadastrar câmeras nem classificar infrações."
},
{
  id: "m-incidente", nome: "models/incidente.py", caminhos: ["src/models/incidente.py"], fase: 2, camada: "Model",
  pergunta: "O que é guardado quando alguém está sem capacete?",
  oque: "Tabela de incidentes: data, foto, confiança da IA, situação do atendimento, câmera e tipo.",
  analogia: "O boletim de ocorrência.",
  entra: "IncidenteDAO grava o que a câmera detecta (ou uma simulação).",
  sai: "Painéis, alertas, relatórios e notificações.",
  trecho: { arquivo: "src/models/incidente.py", codigo: String.raw`class StatusAtendimentoEnum(str, enum.Enum):
    pendente = "pendente"
    em_atendimento = "em atendimento"
    resolvido = "resolvido"
    falso_positivo = "falso positivo"   # a IA se enganou` },
  apagar: "A detecção não tem onde gravar: o coração do sistema para."
},
{
  id: "m-historico", nome: "models/log.py e historico_conta.py", caminhos: ["src/models/log.py", "src/models/historico_conta.py"], fase: 2, camada: "Model",
  pergunta: "Como saber quem fez o quê?",
  oque: "Registro geral de ações (logs) e histórico de contas desativadas ou reativadas.",
  analogia: "O livro de ocorrências da portaria.",
  entra: "LogDAO e HistoricoContaDAO.",
  sai: "Telas de logs e auditoria.",
  trecho: { arquivo: "src/models/historico_conta.py", codigo: String.raw`acao = Column(String(20), nullable=False)             # desativada | reativada
motivo = Column(String(500), nullable=False)
solicitado_por = Column(String(150), nullable=False)
data_hora = Column(DateTime, nullable=False, server_default=func.now())` },
  apagar: "Perde-se a prova de quem alterou o quê, e várias ações quebram ao tentar registrar."
},
{
  id: "m-contagem", nome: "models/verificacao_epi.py e configuracao.py", caminhos: ["src/models/verificacao_epi.py", "src/models/configuracao.py"], fase: 2, camada: "Model",
  pergunta: "De onde vem o percentual de conformidade?",
  oque: "Contagem diária de pessoas conferidas e conformes, e os ajustes que o técnico muda pela tela.",
  analogia: "O contador de catraca e o painel de ajustes.",
  entra: "Serviço de câmeras (contagem) e tela de configurações.",
  sai: "Indicador de conformidade e limite de alerta de segurança.",
  trecho: { arquivo: "src/models/verificacao_epi.py", codigo: String.raw`dia = Column(Date, nullable=False)
pessoas_verificadas = Column(Integer, nullable=False, default=0)
pessoas_conformes = Column(Integer, nullable=False, default=0)   # com todo o EPI` },
  apagar: "O painel perde a conformidade e o técnico perde os ajustes."
},
{
  id: "pasta-dao", nome: "src/dao/", caminhos: ["src/dao/", "src/dao/__init__.py"], fase: 2, camada: "DAO (acesso ao banco)",
  pergunta: "O que significa DAO?",
  oque: "Data Access Object: as classes que buscam, gravam, alteram e apagam dados.",
  analogia: "O arquivista: só ele abre a gaveta; os outros pedem a ele.",
  entra: "Rotas e serviços em app/.",
  sai: "Usa os Models e conversa com o banco.",
  trecho: { arquivo: "src/dao/__init__.py", codigo: String.raw`from .setor_dao import SetorDAO
from .usuario_dao import UsuarioDAO
from .tipo_infracao_dao import TipoInfracaoDAO
from .camera_dao import CameraDAO
from .incidente_dao import IncidenteDAO` },
  apagar: "Nada lê nem grava no banco."
},
{
  id: "d-usuario", nome: "dao/usuario_dao.py", caminhos: ["src/dao/usuario_dao.py"], fase: 2, camada: "DAO (acesso ao banco)",
  pergunta: "Quem procura o usuário na hora do login?",
  oque: "Cria, busca e atualiza usuários (perfil, senha, setores e situação).",
  analogia: "O arquivista do RH.",
  entra: "Login, perfil e telas do técnico.",
  sai: "Tabela Usuarios.",
  trecho: { arquivo: "src/dao/usuario_dao.py", codigo: String.raw`def buscar_por_email(self, email: str) -> Usuario | None:
    # procura a primeira ficha com este e-mail (ou nada)
    return self.db.query(Usuario).filter(Usuario.email == email).first()` },
  apagar: "Login, perfil e gestão de contas param."
},
{
  id: "d-incidente", nome: "dao/incidente_dao.py", caminhos: ["src/dao/incidente_dao.py"], fase: 2, camada: "DAO (acesso ao banco)",
  pergunta: "Quem grava e conta os alertas?",
  oque: "Cria incidentes, lista, conta os de hoje e em aberto e registra o atendimento.",
  analogia: "O escrivão dos boletins de ocorrência.",
  entra: "app/visao/incidentes.py e as rotas de painel e alertas.",
  sai: "Tabela Incidente.",
  trecho: { arquivo: "src/dao/incidente_dao.py", codigo: String.raw`self.db.add(novo_incidente)       # coloca na fila
self.db.commit()                  # salva de verdade
self.db.refresh(novo_incidente)   # volta com o número gerado
return novo_incidente` },
  apagar: "Nenhum alerta é salvo e os painéis quebram."
},
{
  id: "d-camera", nome: "dao: camera, setor e tipo de infração", caminhos: ["src/dao/camera_dao.py", "src/dao/setor_dao.py", "src/dao/tipo_infracao_dao.py"], fase: 2, camada: "DAO (acesso ao banco)",
  pergunta: "Quem cuida das gavetas de câmeras e setores?",
  oque: "Três arquivistas parecidos: cadastram, listam e editam câmeras, setores e tipos de infração.",
  analogia: "Três gaveteiros com o mesmo jeito de organizar.",
  entra: "Telas do gestor e do técnico; serviço de câmeras.",
  sai: "Tabelas Camera, Setor e TipoInfracao.",
  trecho: { arquivo: "src/dao/camera_dao.py", codigo: String.raw`def listar_todas(self) -> list[Camera]:
    return self.db.query(Camera).all()

def buscar_por_codigo(self, codigo: str) -> Camera | None:
    # usado para não cadastrar o mesmo código duas vezes
    return self.db.query(Camera).filter(Camera.codigo_identificador == codigo).first()` },
  apagar: "Telas de câmeras e setores quebram e as câmeras não são ligadas."
},
{
  id: "d-apoio", nome: "dao: logs, histórico, ajustes e conformidade", caminhos: ["src/dao/log_dao.py", "src/dao/historico_conta_dao.py", "src/dao/configuracao_dao.py", "src/dao/verificacao_epi_dao.py"], fase: 2, camada: "DAO (acesso ao banco)",
  pergunta: "Quem soma a conformidade do dia?",
  oque: "Arquivistas de apoio: gravam logs e histórico, leem ajustes e somam as pessoas conferidas.",
  analogia: "A equipe de apoio do arquivo.",
  entra: "Rotas, auditoria e serviço de câmeras.",
  sai: "Tabelas logs, HistoricoConta, ConfiguracaoSistema e VerificacaoEpi.",
  trecho: { arquivo: "src/dao/verificacao_epi_dao.py", codigo: String.raw`linha.pessoas_verificadas += verificadas   # soma no total do dia
linha.pessoas_conformes += conformes
self.db.commit()` },
  apagar: "Ações não são registradas e o indicador de conformidade some."
},
{
  id: "database", nome: "src/database.py", caminhos: ["src/database.py"], fase: 2, camada: "Banco de dados",
  pergunta: "Como o sistema abre uma conversa com o banco?",
  oque: "Cria a conexão, entrega “sessões” e acrescenta colunas novas em bancos antigos sem apagar dados.",
  analogia: "A central telefônica entre o sistema e o arquivo.",
  entra: "app/__init__.py inicia; rotas e serviços pedem sessões.",
  sai: "MySQL (ou SQLite nos testes).",
  trecho: { arquivo: "src/database.py", codigo: String.raw`def abrir_sessao():
    """Retorna uma sessao SQLAlchemy. Lembre de fechar com sessao.close()."""
    if _SessaoLocal is None:
        raise RuntimeError("Banco nao inicializado. Chame inicializar_banco() primeiro.")
    return _SessaoLocal()` },
  apagar: "Nenhuma parte do sistema alcança o banco: nada inicia."
},
{
  id: "app-database", nome: "app/database.py", caminhos: ["app/database.py"], fase: 2, camada: "Banco de dados",
  pergunta: "Por que existem dois database.py?",
  oque: "Só repassa o conteúdo de src/database.py, para os Models antigos que importam por este caminho.",
  analogia: "Um redirecionamento de correio: o endereço antigo ainda funciona.",
  entra: "models/usuario.py e models/setor.py.",
  sai: "src/database.py.",
  trecho: { arquivo: "app/database.py", codigo: String.raw`# Re-exporta Base de src.database para manter compatibilidade com todos os models.
from src.database import Base, inicializar_banco, abrir_sessao, obter_engine` },
  apagar: "Os Models de usuário e setor falham ao importar e o sistema não inicia."
},
{
  id: "factory", nome: "src/factory/ (conexao.py)", caminhos: ["src/factory/**"], fase: 2, camada: "Banco de dados",
  pergunta: "Como testar rapidamente se o MySQL está ligado?",
  oque: "Script simples e separado que tenta conectar no MySQL e avisa se deu certo.",
  analogia: "Dizer “alô, está ouvindo?” antes da ligação de verdade.",
  entra: "Rodado à mão.",
  sai: "Mensagem no terminal. O sistema em si usa src/database.py.",
  trecho: { arquivo: "src/factory/conexao.py", codigo: String.raw`if conexao.is_connected():
    print("Conectado ao MySQL com sucesso!")
    conexao.close()` },
  apagar: "O sistema continua funcionando; só se perde o teste rápido."
},
{
  id: "migrations", nome: "src/migrations/ (AtalaIA.sql)", caminhos: ["src/migrations/**"], fase: 2, camada: "Banco de dados",
  pergunta: "Como o banco é criado do zero?",
  oque: "Roteiro em SQL que cria o banco atalaia e todas as tabelas.",
  analogia: "A planta de construção do arquivo: quantas gavetas e quais divisórias.",
  entra: "Executado no MySQL (por exemplo, pelo phpMyAdmin).",
  sai: "Tabelas prontas para os Models.",
  trecho: { arquivo: "src/migrations/AtalaIA.sql", codigo: String.raw`CREATE TABLE setor (
    id_setor INT AUTO_INCREMENT PRIMARY KEY,
    nome_setor VARCHAR(60) NOT NULL,
    descricao TEXT,
    nivel_risco ENUM('baixo', 'medio', 'alto', 'critico') NOT NULL
);` },
  apagar: "O banco atual continua, mas perde-se a receita oficial para recriar."
},
{
  id: "setores", nome: "app/setores.py", caminhos: ["app/setores.py"], fase: 2, camada: "Regra de negócio",
  pergunta: "Como evitar dois setores iguais, como “Producao” e “Produção”?",
  oque: "Regras do campo setor: lista inicial, validação do nome e opção “Outro”.",
  analogia: "O funcionário que confere se a pasta já existe antes de criar outra.",
  entra: "Formulários de gestor e técnico; app/__init__.py na partida.",
  sai: "Tabela Setor.",
  trecho: { arquivo: "app/setores.py", codigo: String.raw`def chave_do_nome(nome: str) -> str:
    # compara sem acento e sem diferença de maiúscula
    sem_acento = unicodedata.normalize("NFKD", limpar_texto(nome)).encode("ascii", "ignore").decode("ascii")
    return sem_acento.casefold()` },
  apagar: "Cadastros de câmera e usuário quebram."
},
{
  id: "usuarios-scripts", nome: "Criação de usuários", caminhos: ["criar_usuarios_teste.py", "criar_usuario_tecnico.py", "resetar-usuarios.bat"], fase: 2, camada: "Ferramentas",
  pergunta: "Como nasce a primeira conta, se ainda não há ninguém?",
  oque: "Scripts que preparam o banco e criam usuários de demonstração ou um técnico de TI.",
  analogia: "O chaveiro que faz a primeira chave do prédio.",
  entra: "iniciar.bat, resetar-usuarios.bat ou o terminal.",
  sai: "Usuários gravados no banco com a senha em hash.",
  trecho: { arquivo: "criar_usuario_tecnico.py", codigo: String.raw`def gerar_senha(tamanho: int = 16) -> str:
    letras = string.ascii_letters + string.digits + "!@#$%"
    while True:
        # sorteio seguro, letra por letra
        senha = "".join(secrets.choice(letras) for _ in range(tamanho))` },
  apagar: "O sistema roda, mas um banco novo fica sem nenhuma conta e o iniciar.bat acusa erro."
},

/* ==================================================================== FASE 3 */
{
  id: "pasta-aut", nome: "app/autenticacao/", caminhos: ["app/autenticacao/", "app/autenticacao/__init__.py"], fase: 3, camada: "Controller (login)",
  pergunta: "Quais as duas perguntas que o login responde?",
  oque: "Tudo sobre entrar e sair: quem é você (autenticação) e o que pode ver (autorização).",
  analogia: "A portaria: confere o documento e entrega o crachá.",
  entra: "Tela de login e todas as rotas protegidas.",
  sai: "Cookies com JWT e redirecionamento para o painel do cargo.",
  trecho: { arquivo: "app/autenticacao/rotas.py", codigo: String.raw`# Rota de destino apos login por cargo
_DESTINO_POR_CARGO = {
    "Gestor": "gestor.inicio",
    "Supervisor": "supervisor.dashboard",
    "Tecnico": "tecnico.dashboard",
}` },
  apagar: "Ninguém entra e o app não inicia."
},
{
  id: "aut-rotas", nome: "autenticacao/rotas.py", caminhos: ["app/autenticacao/rotas.py"], fase: 3, camada: "Controller (rota)",
  pergunta: "Qual é a porta que recebe e-mail e senha?",
  oque: "Rotas /login, /logout, renovação do token e troca de senha no primeiro acesso.",
  analogia: "A porta da recepção.",
  entra: "Formulário de login.html.",
  sai: "autenticacao/servico.py confere; a resposta leva os cookies.",
  trecho: { arquivo: "app/autenticacao/rotas.py", codigo: String.raw`token_acesso = create_access_token(identity=identidade, additional_claims=claims_extras)
token_renovacao = create_refresh_token(identity=identidade, additional_claims=claims_extras)

set_access_cookies(resposta, token_acesso)       # crachá de 15 minutos
set_refresh_cookies(resposta, token_renovacao)   # renovação de 7 dias` },
  apagar: "Não existe tela de login nem saída."
},
{
  id: "aut-servico", nome: "autenticacao/servico.py", caminhos: ["app/autenticacao/servico.py"], fase: 3, camada: "Serviço (regra)",
  pergunta: "Quantas vezes dá para errar a senha?",
  oque: "Confere e-mail e senha (bcrypt) e bloqueia o IP após 5 erros em 5 minutos.",
  analogia: "O porteiro que, depois de cinco tentativas erradas, manda esperar.",
  entra: "A rota de login.",
  sai: "UsuarioDAO; devolve o usuário ou nada.",
  trecho: { arquivo: "app/autenticacao/servico.py", codigo: String.raw`if usuario.status_conta.value in ("bloqueado", "inativo"):
    return None
# compara a senha digitada com o hash guardado
if not bcrypt.checkpw(senha_bytes, hash_bytes):
    return None
return usuario` },
  apagar: "O login não consegue conferir ninguém."
},
{
  id: "aut-decoradores", nome: "autenticacao/decoradores.py", caminhos: ["app/autenticacao/decoradores.py"], fase: 3, camada: "Controller (proteção)",
  pergunta: "O que impede um supervisor de abrir a tela do gestor?",
  oque: "O decorador perfil_requerido confere token, conta ativa e cargo antes de qualquer rota protegida.",
  analogia: "A catraca na frente de cada sala.",
  entra: "Cada rota com @perfil_requerido.",
  sai: "Libera, manda para o login ou responde 403 (acesso negado).",
  trecho: { arquivo: "app/autenticacao/decoradores.py", codigo: String.raw`situacao = conferir_conta(claims) if claims is not None else "revogada"
if situacao == "revogada":        # conta desativada: cai na hora
    registrar_evento("SESSAO_REVOGADA", trecho=f"usuario {claims.get('sub') if claims else '?'}")
    return derrubar_sessao()

if claims.get("cargo") not in perfis:
    abort(403)                    # cargo errado` },
  apagar: "As rotas não iniciam; sem essa catraca qualquer um veria tudo."
},
{
  id: "acesso", nome: "app/acesso.py", caminhos: ["app/acesso.py"], fase: 3, camada: "Controller (cookies)",
  pergunta: "Por que o login funciona tanto em http quanto em https?",
  oque: "Ajusta os cookies conforme a conexão: com proteção Secure no https, sem ela no http da rede local.",
  analogia: "Um carteiro que usa envelope lacrado na rua e bilhete simples dentro de casa.",
  entra: "app/__init__.py liga em toda requisição.",
  sai: "Cookies corrigidos na resposta.",
  trecho: { arquivo: "app/acesso.py", codigo: String.raw`def _com_secure(cookie: str, https: bool) -> str:
    partes = [p for p in cookie.split(";") if p.strip().lower() != "secure"]
    if https:
        partes.append(" Secure")   # só viaja por conexão cifrada
    return ";".join(partes)` },
  apagar: "O app não inicia; sem o ajuste, o celular no http voltaria sempre ao login."
},
{
  id: "pasta-rotas", nome: "app/rotas/", caminhos: ["app/rotas/", "app/rotas/__init__.py"], fase: 3, camada: "Controller (rotas)",
  pergunta: "Como as telas de cada cargo são separadas?",
  oque: "Um arquivo de rotas para cada perfil: gestor, supervisor e técnico.",
  analogia: "Três recepções, uma para cada tipo de visitante.",
  entra: "Cliques no menu.",
  sai: "DAOs e telas do perfil.",
  trecho: { arquivo: "app/rotas/gestor.py", codigo: String.raw`# todas as rotas deste arquivo começam com /gestor
gestor_bp = Blueprint("gestor", __name__, url_prefix="/gestor")` },
  apagar: "Os três painéis desaparecem."
},
{
  id: "r-gestor", nome: "rotas/gestor.py", caminhos: ["app/rotas/gestor.py"], fase: 3, camada: "Controller (rota)",
  pergunta: "Quem monta o painel do gestor?",
  oque: "Painel, alertas, câmeras (criar e editar), setores, relatórios e logs do gestor.",
  analogia: "A recepção da diretoria.",
  entra: "Navegador do gestor.",
  sai: "DAOs e telas em src/views/gestor.",
  trecho: { arquivo: "app/rotas/gestor.py", codigo: String.raw`@gestor_bp.route("/cameras")
@perfil_requerido("Gestor")      # só o gestor passa
def cameras():
    ctx = _contexto_usuario()
    sessao = abrir_sessao()` },
  apagar: "O gestor fica sem painel; o técnico também quebra, pois reaproveita uma função daqui."
},
{
  id: "r-supervisor", nome: "rotas/supervisor.py", caminhos: ["app/rotas/supervisor.py"], fase: 3, camada: "Controller (rota)",
  pergunta: "Um incidente resolvido pode ser reaberto?",
  oque: "Painel, alertas, câmeras em modo leitura, relatório com IA e atendimento de incidentes.",
  analogia: "A mesa do chefe de turno.",
  entra: "Navegador do supervisor.",
  sai: "IncidenteDAO, logs e telas em src/views/supervisor.",
  trecho: { arquivo: "app/rotas/supervisor.py", codigo: String.raw`# Do que cada status pode ir (nao reabre incidente ja encerrado)
_TRANSICOES = {
    StatusAtendimentoEnum.pendente: {
        StatusAtendimentoEnum.em_atendimento, StatusAtendimentoEnum.resolvido, StatusAtendimentoEnum.falso_positivo,
    },` },
  apagar: "Ninguém consegue atender os alertas."
},
{
  id: "r-tecnico", nome: "rotas/tecnico.py", caminhos: ["app/rotas/tecnico.py"], fase: 3, camada: "Controller (rota)",
  pergunta: "Quem cria as contas de gestor e supervisor?",
  oque: "Área do Técnico de TI: contas, câmeras, segurança, auditoria e configurações. Não vê incidentes.",
  analogia: "A sala de TI: mexe na estrutura, não nas ocorrências.",
  entra: "Navegador do técnico.",
  sai: "DAOs e telas em src/views/tecnico.",
  trecho: { arquivo: "app/rotas/tecnico.py", codigo: String.raw`senha_hash = bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
novo = dao.criar(cpf, nome, email, senha_hash, cargo, StatusContaEnum.ativo)
id_novo = novo.id_usuario
dao.definir_troca_obrigatoria(id_novo, True)   # senha provisoria: troca no primeiro acesso` },
  apagar: "Não há como criar ou desativar contas pela tela."
},
{
  id: "perfil", nome: "app/perfil/ (meu perfil e foto)", caminhos: ["app/perfil/**"], fase: 3, camada: "Controller e serviço",
  pergunta: "Como o sistema sabe que o arquivo enviado é mesmo uma foto?",
  oque: "Cada pessoa edita o próprio nome, foto e senha; a foto é validada pelo conteúdo.",
  analogia: "O guichê onde você atualiza só o seu próprio crachá.",
  entra: "Tela Meu perfil.",
  sai: "UsuarioDAO e uma imagem quadrada com nome sorteado.",
  trecho: { arquivo: "app/perfil/fotos.py", codigo: String.raw`conteudo = processar_foto(arquivo)         # abre e confere a imagem
os.makedirs(pasta, exist_ok=True)
nome = f"{secrets.token_hex(16)}.webp"     # nome sorteado
with open(os.path.join(pasta, nome), "wb") as f:
    f.write(conteudo)` },
  apagar: "A tela Meu perfil deixa de existir e o app não inicia."
},
{
  id: "rel-rotas", nome: "relatorios: rotas e serviço", caminhos: ["app/relatorios/", "app/relatorios/__init__.py", "app/relatorios/rotas.py", "app/relatorios/servico.py"], fase: 3, camada: "Controller e serviço",
  pergunta: "O e-mail do relatório é enviado de verdade?",
  oque: "Valida o pedido, junta os dados do período e entrega o PDF; o envio por e-mail é simulado.",
  analogia: "O balcão de pedidos de relatório.",
  entra: "Janela “Gerar relatório”.",
  sai: "ia.py (texto) e pdf.py (arquivo).",
  trecho: { arquivo: "app/relatorios/rotas.py", codigo: String.raw`# --- SIMULACAO: aqui entraria o envio real (proxima etapa) ---
# enviar_email(destinatario, assunto=dados["titulo"], anexo=conteudo)
_ = conteudo` },
  apagar: "Os botões de PDF e e-mail param e o app não inicia."
},
{
  id: "rel-ia", nome: "relatorios: ia.py e pdf.py", caminhos: ["app/relatorios/ia.py", "app/relatorios/pdf.py"], fase: 3, camada: "Serviço",
  pergunta: "E se a inteligência artificial não responder?",
  oque: "A IA (Gemini) escreve a análise só com números somados; se falhar, sai um resumo automático. O pdf.py desenha o PDF.",
  analogia: "Um redator convidado, com um redator reserva sempre pronto.",
  entra: "Dados agregados de servico.py, sem fotos nem nomes.",
  sai: "Texto da análise e arquivo PDF.",
  trecho: { arquivo: "app/relatorios/ia.py", codigo: String.raw`try:
    texto = limpar_texto(PROVEDORES[provedor](chave, modelo, montar_pedido_ia(dados)))
except ErroIA as e:
    return plano_b("a IA não respondeu", str(e))   # resumo sem IA
if not texto:
    return plano_b("a IA devolveu uma resposta vazia")` },
  apagar: "Relatórios deixam de ser gerados."
},
{
  id: "contexto", nome: "app/contexto.py e validacao.py", caminhos: ["app/contexto.py", "app/validacao.py"], fase: 3, camada: "Apoio",
  pergunta: "De onde vêm as iniciais no avatar?",
  oque: "contexto.py entrega nome, cargo e foto às telas; validacao.py confere e-mail, CPF e senha.",
  analogia: "O crachá que vai preenchido e o fiscal de formulários.",
  entra: "Quase todas as rotas.",
  sai: "Templates e mensagens de erro.",
  trecho: { arquivo: "app/contexto.py", codigo: String.raw`def iniciais_do_nome(nome: str) -> str:
    """'Maria da Silva' -> 'MD' (primeiras letras das duas primeiras palavras)."""
    partes = (nome or "").split()[:2]
    return "".join(p[0].upper() for p in partes) or "??"` },
  apagar: "Todas as telas com cabeçalho e os formulários quebram."
},

/* ==================================================================== FASE 4 */
{
  id: "pasta-views", nome: "src/views/", caminhos: ["src/views/", "src/views/componentes/", "src/views/gestor/", "src/views/supervisor/", "src/views/tecnico/", "src/views/perfil/", "src/views/login/"], fase: 4, camada: "View",
  pergunta: "O que é uma View neste projeto?",
  oque: "Modelos de página em HTML com espaços que o servidor preenche (Jinja).",
  analogia: "A vitrine: mostra o que a loja separou, sem mexer no estoque.",
  entra: "As rotas enviam os dados.",
  sai: "HTML pronto para o navegador.",
  trecho: { arquivo: "src/views/gestor/inicio.html", codigo: String.raw`{% extends 'base.html' %}                  {# usa a moldura comum #}
{% block titulo %}Dashboard{% endblock %}

{% block conteudo %}
<div class="pag-header">` },
  apagar: "As rotas funcionam, mas não há o que mostrar."
},
{
  id: "v-base", nome: "views/base.html", caminhos: ["src/views/base.html"], fase: 4, camada: "View",
  pergunta: "Por que o cabeçalho é igual em todas as telas?",
  oque: "A moldura comum: cabeçalho, menu, avisos e os arquivos de CSS e JavaScript.",
  analogia: "A moldura de um quadro: muda só a pintura de dentro.",
  entra: "As outras telas “estendem” este arquivo.",
  sai: "Carrega static/css e static/js.",
  trecho: { arquivo: "src/views/base.html", codigo: String.raw`<main class="conteudo">
  {% block conteudo %}{% endblock %}   {# cada tela encaixa aqui #}
</main>` },
  apagar: "Todas as telas internas dão erro."
},
{
  id: "v-login", nome: "views/login.html e primeiro_acesso.html", caminhos: ["src/views/login.html", "src/views/login/primeiro_acesso.html"], fase: 4, camada: "View",
  pergunta: "Qual tela envia o e-mail e a senha?",
  oque: "A tela de entrada e a de troca obrigatória da senha provisória.",
  analogia: "O balcão com o livro de assinatura.",
  entra: "Rota /login e /primeiro-acesso.",
  sai: "Formulário enviado por POST.",
  trecho: { arquivo: "src/views/login.html", codigo: String.raw`<form action="{{ url_for('autenticacao.login') }}" method="post">` },
  apagar: "A rota de login responde erro: ninguém entra."
},
{
  id: "v-antigo", nome: "Protótipos antigos de tela", caminhos: ["src/views/login/index.html", "src/views/login/login.css", "src/views/supervisor/alertas.css", "src/views/supervisor/alertas.js", "src/views/gestor/estilo.css", "src/views/assets/"], fase: 4, camada: "View (sobra)",
  pergunta: "Todo arquivo do projeto está sendo usado?",
  oque: "Primeiras versões de telas e estilos; o sistema atual usa views/login.html e static/ (estilo.css e a pasta assets estão vazios).",
  analogia: "Rascunhos guardados na gaveta.",
  entra: "Nenhuma rota atual os chama.",
  sai: "Nada.",
  trecho: { arquivo: "src/views/supervisor/alertas.js", codigo: String.raw`// Data de hoje no cabeçalho
const hoje = new Date();` },
  apagar: "Nada muda nas telas atuais. Antes de apagar, o grupo deve confirmar."
},
{
  id: "v-sino", nome: "views/gestor/img/ (página salva)", caminhos: ["src/views/gestor/img/**"], fase: 4, camada: "View (sobra)",
  pergunta: "Por que há tantas imagens numeradas aqui?",
  oque: "Uma página de ícones salva da internet pelo navegador; nenhuma tela do sistema usa.",
  analogia: "Um folheto de catálogo esquecido dentro da pasta.",
  entra: "Ninguém.",
  sai: "Nada.",
  trecho: { arquivo: "src/views/gestor/img/sino.html", codigo: String.raw`<!DOCTYPE html>` },
  apagar: "Nada muda no sistema; o projeto só fica mais limpo (o grupo deve confirmar antes)."
},
{
  id: "v-nav", nome: "componentes: navegacao e mensagens", caminhos: ["src/views/componentes/navegacao.html", "src/views/componentes/mensagens.html"], fase: 4, camada: "View (componente)",
  pergunta: "Como o menu muda conforme o cargo?",
  oque: "O menu único (lateral no computador, barra embaixo no celular) e os avisos do servidor.",
  analogia: "O mapa do shopping, que muda conforme o seu passe.",
  entra: "base.html inclui.",
  sai: "Links para as rotas permitidas.",
  trecho: { arquivo: "src/views/componentes/mensagens.html", codigo: String.raw`{% with mensagens = get_flashed_messages(with_categories=true) %}
{% if mensagens %}
<div class="toasts" id="toasts">
  {% for categoria, mensagem in mensagens %}` },
  apagar: "As telas dão erro, porque base.html os inclui."
},
{
  id: "v-form", nome: "componentes: formulario, avatar e câmera", caminhos: ["src/views/componentes/formulario.html", "src/views/componentes/avatar.html", "src/views/componentes/camera_card.html"], fase: 4, camada: "View (componente)",
  pergunta: "Como reaproveitar a mesma peça em várias telas?",
  oque: "Peças prontas: janelas e campos de formulário, avatar com foto ou iniciais e o cartão de câmera.",
  analogia: "Blocos de montar usados em vários brinquedos.",
  entra: "Telas importam as peças.",
  sai: "HTML repetido sem copiar e colar.",
  trecho: { arquivo: "src/views/gestor/cameras.html", codigo: String.raw`{% from 'componentes/camera_card.html' import camera_card %}
{% from 'componentes/formulario.html' import modal, campo, campo_select, campo_setor with context %}` },
  apagar: "Telas de câmeras, perfil e cadastros quebram."
},
{
  id: "v-modais", nome: "componentes: relatorio_modal e simulacao", caminhos: ["src/views/componentes/relatorio_modal.html", "src/views/componentes/simulacao.html"], fase: 4, camada: "View (componente)",
  pergunta: "De onde aparece a janela “Gerar relatório”?",
  oque: "As janelas de gerar relatório e de simular ou limpar incidentes.",
  analogia: "Formulários prontos que saltam do balcão.",
  entra: "base.html e a tela Meu perfil.",
  sai: "Rotas de relatórios e de simulação.",
  trecho: { arquivo: "src/views/componentes/simulacao.html", codigo: String.raw`<form class="modal-form" id="formSimular" method="post" action="{{ url_for('simulacao.simular') }}">
  <input type="hidden" name="csrf_token" value="{{ csrf_token }}">  {# selo anti-falsificação #}` },
  apagar: "Os botões de relatório e simulação deixam de abrir, ou a tela dá erro."
},
{
  id: "v-erros", nome: "views/erros/", caminhos: ["src/views/erros/**"], fase: 4, camada: "View",
  pergunta: "O que a pessoa vê quando algo dá errado?",
  oque: "Páginas 401, 403, 404 e 500.",
  analogia: "Placas de “proibido” e “fora de serviço”.",
  entra: "app/erros.py.",
  sai: "Aviso claro com botão para voltar.",
  trecho: { arquivo: "src/views/erros/403.html", codigo: String.raw`<title>Acesso negado · ATALAIA</title>` },
  apagar: "No lugar do aviso aparece um erro técnico."
},
{
  id: "v-gestor", nome: "Telas do gestor", caminhos: ["src/views/gestor/inicio.html", "src/views/gestor/alertas.html", "src/views/gestor/detalhe_alerta.html", "src/views/gestor/cameras.html", "src/views/gestor/setores.html", "src/views/gestor/relatorios.html", "src/views/gestor/logs.html"], fase: 4, camada: "View",
  pergunta: "Quais telas o gestor vê?",
  oque: "Painel, alertas, detalhe do alerta, câmeras, setores, relatórios e logs.",
  analogia: "As janelas da sala da diretoria.",
  entra: "rotas/gestor.py.",
  sai: "Navegador do gestor.",
  trecho: { arquivo: "src/views/gestor/alertas.html", codigo: String.raw`<p class="pag-rotulo">MONITORAMENTO</p>
<h1 class="pag-titulo">Central de Alertas</h1>` },
  apagar: "A tela correspondente passa a dar erro."
},
{
  id: "v-supervisor", nome: "Telas do supervisor", caminhos: ["src/views/supervisor/dashboard.html", "src/views/supervisor/alertas.html", "src/views/supervisor/detalhe.html", "src/views/supervisor/cameras.html", "src/views/supervisor/relatorio_ia.html"], fase: 4, camada: "View",
  pergunta: "Onde o supervisor atende um alerta?",
  oque: "Painel, lista de alertas, detalhe com atendimento, câmeras e relatório com IA.",
  analogia: "O quadro do chefe de turno.",
  entra: "rotas/supervisor.py.",
  sai: "Formulário de atendimento enviado de volta.",
  trecho: { arquivo: "src/views/supervisor/cameras.html", codigo: String.raw`<div class="cam-grade">
{% for cam in cameras %}{{ camera_card(cam) }}{% endfor %}` },
  apagar: "A tela correspondente passa a dar erro."
},
{
  id: "v-tecnico", nome: "Telas do técnico e Meu perfil", caminhos: ["src/views/tecnico/**", "src/views/perfil/**"], fase: 4, camada: "View",
  pergunta: "Onde se vê quem tentou atacar o sistema?",
  oque: "Painel, usuários, câmeras, segurança, evento, auditoria, configurações e Meu perfil (de todos).",
  analogia: "A sala de máquinas e o seu armário pessoal.",
  entra: "rotas/tecnico.py e perfil/rotas.py.",
  sai: "Navegador.",
  trecho: { arquivo: "src/views/tecnico/logs.html", codigo: String.raw`<p class="pag-rotulo">LOGS DE SEGURANÇA</p>
<h1 class="pag-titulo">Eventos de segurança</h1>` },
  apagar: "A tela correspondente passa a dar erro."
},
{
  id: "s-css", nome: "static/css: base e hud", caminhos: ["static/css/", "static/css/base.css", "static/css/hud.css"], fase: 4, camada: "View (estilo)",
  pergunta: "Onde está a paleta de cores do Atalaia?",
  oque: "base.css define cores, fontes e componentes; hud.css acrescenta o visual futurista.",
  analogia: "O guarda-roupa e os acessórios do sistema.",
  entra: "base.html carrega.",
  sai: "Aparência de todas as telas.",
  trecho: { arquivo: "static/css/base.css", codigo: String.raw`:root {
  --fundo:   #0e1426;   /* azul quase preto */
  --card:    #1a2338;
  --texto:   #e8edf5;
  --ciano:   #3bb4d6;   /* destaque */
  --laranja: #f97316;
  --verde:   #2dd4a0;
}` },
  apagar: "As telas ficam como texto cru, sem cor nem organização."
},
{
  id: "s-css2", nome: "static/css: login, toast e técnico", caminhos: ["static/css/login.css", "static/css/toast.css", "static/css/tecnico.css"], fase: 4, camada: "View (estilo)",
  pergunta: "Quem pinta os avisos que aparecem no canto?",
  oque: "Estilos específicos: tela de login, avisos rápidos (toasts) e telas do técnico.",
  analogia: "Uniformes especiais para áreas especiais.",
  entra: "login.html, base.html e telas do técnico.",
  sai: "Aparência dessas partes.",
  trecho: { arquivo: "static/css/tecnico.css", codigo: String.raw`/* situação da câmera e gravidade do evento */
.status.defeito, .status.critica { background: var(--bg-vermelho); color: var(--vermelho); }` },
  apagar: "A parte correspondente perde o visual."
},
{
  id: "s-img", nome: "static/img/ (logo e ícones)", caminhos: ["static/img/**"], fase: 4, camada: "View (imagens)",
  pergunta: "De onde vem o ícone do app no celular?",
  oque: "Logotipo, fundo do login e ícones do aplicativo instalável.",
  analogia: "A placa e o brasão na fachada.",
  entra: "Telas e manifesto do PWA.",
  sai: "Navegador e tela inicial do celular.",
  trecho: { arquivo: "app/pwa.py", codigo: String.raw`{"src": "/static/img/pwa/icone-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},` },
  apagar: "Ficam imagens quebradas e a instalação no celular pode falhar."
},
{
  id: "s-base-js", nome: "static/js/base.js e toast.js", caminhos: ["static/js/", "static/js/base.js", "static/js/toast.js"], fase: 4, camada: "View (comportamento)",
  pergunta: "Quem abre as janelas e valida os formulários na tela?",
  oque: "base.js cuida de menus, modais, formulários e relatórios; toast.js mostra avisos rápidos.",
  analogia: "Os interruptores e as campainhas da casa.",
  entra: "base.html carrega em todas as telas.",
  sai: "Reage a cliques e chama o servidor quando preciso.",
  trecho: { arquivo: "static/js/base.js", codigo: String.raw`function atualizarData() {
  const el = document.getElementById('dataAtual');
  if (!el) return;
  const hoje = new Date();` },
  apagar: "Botões, menus e janelas param de responder."
},
{
  id: "s-vivo", nome: "static/js: ao_vivo e avisos_camera", caminhos: ["static/js/ao_vivo.js", "static/js/avisos_camera.js"], fase: 4, camada: "View (comportamento)",
  pergunta: "Como o alerta aparece sem recarregar a página?",
  oque: "Perguntam ao servidor de tempos em tempos (5 s e 10 s) se há incidente ou problema de câmera.",
  analogia: "Alguém que olha a caixa de correio a cada poucos segundos.",
  entra: "Telas de gestor e supervisor.",
  sai: "Rotas /visao/novidades e /avisos/cameras; mostram toast.",
  trecho: { arquivo: "static/js/ao_vivo.js", codigo: String.raw`window.verificarNovidades = verificar;
verificar();
setInterval(verificar, 5000);   // repete a cada 5 segundos` },
  apagar: "Só se vê alerta novo recarregando a página."
},
{
  id: "s-forms-js", nome: "static/js: campo_setor, tecnico e simulacao", caminhos: ["static/js/campo_setor.js", "static/js/tecnico.js", "static/js/simulacao.js"], fase: 4, camada: "View (comportamento)",
  pergunta: "Por que validar na tela e também no servidor?",
  oque: "Pequenos ajudantes: opção “Outro” de setor, detalhes das telas do técnico e envio da simulação.",
  analogia: "Um assistente que avisa o erro antes de entregar o formulário.",
  entra: "Formulários das telas.",
  sai: "Servidor, que confere tudo de novo.",
  trecho: { arquivo: "static/js/simulacao.js", codigo: String.raw`// a gravidade acompanha a regra de EPI; a pessoa pode trocar depois
epi.addEventListener('change', () => { gravidade.value = epi.selectedOptions[0].dataset.gravidade; });` },
  apagar: "Os formulários ficam menos práticos; a simulação perde o aviso sem recarregar."
},

/* ==================================================================== FASE 5 */
{
  id: "pasta-visao", nome: "app/visao/", caminhos: ["app/visao/", "app/visao/__init__.py"], fase: 5, camada: "Visão computacional",
  pergunta: "Qual é o caminho de uma imagem até virar alerta?",
  oque: "Lê as câmeras, roda o YOLO, aplica a regra de EPI e grava incidentes.",
  analogia: "A sala de monitoramento com vigias que nunca piscam.",
  entra: "Vídeo das câmeras e o arquivo config_deteccao.yaml.",
  sai: "Incidentes no banco, vídeo ao vivo e notificações.",
  trecho: { arquivo: "app/visao/servico.py", codigo: String.raw`"""
Servicos de camera em segundo plano: uma thread por camera ativa, fora das requisicoes do Flask.
Cada uma le os quadros, roda o YOLO a cada N quadros, grava incidentes e reconecta sozinha.
"""` },
  apagar: "O sistema deixa de enxergar: sem vídeo e sem detecção."
},
{
  id: "vi-servico", nome: "visao/servico.py", caminhos: ["app/visao/servico.py"], fase: 5, camada: "Visão (maestro)",
  pergunta: "Quem cuida de cada câmera e reconecta quando ela cai?",
  oque: "Uma linha de trabalho (thread) por câmera: lê, analisa, evita alerta repetido e tenta reconectar.",
  analogia: "O chefe dos vigias: um para cada câmera, e chama de novo quem sumiu.",
  entra: "run.py liga; o banco diz quais câmeras estão ativas.",
  sai: "fonte, detector, filtros, epi, suavizacao e incidentes.",
  trecho: { arquivo: "app/visao/servico.py", codigo: String.raw`with self._trava:
    anterior = self._ultimo.get((id_camera, id_tipo))
    if anterior is not None and agora - anterior < self.segundos:
        return False        # mesmo alerta há pouco tempo: ignora
    self._ultimo[(id_camera, id_tipo)] = agora
    return True` },
  apagar: "Nenhuma câmera é monitorada."
},
{
  id: "vi-fonte", nome: "visao/fonte.py", caminhos: ["app/visao/fonte.py"], fase: 5, camada: "Visão (entrada)",
  pergunta: "Que tipos de câmera o sistema aceita?",
  oque: "Abre o vídeo de um endereço de rede, de uma webcam ou de um arquivo, guardando o quadro mais novo.",
  analogia: "O cabo que traz a imagem, qualquer que seja a tomada.",
  entra: "O endereço cadastrado na câmera.",
  sai: "Quadros (fotos) para o serviço.",
  trecho: { arquivo: "app/visao/fonte.py", codigo: String.raw`if texto.lower().startswith(ESQUEMAS_URL):
    return "url"                     # câmera pela rede
if texto.isdigit() and len(texto) <= 2:
    return "webcam"                  # 0, 1...
if "://" not in texto and texto.lower().endswith(EXTENSOES_VIDEO):
    return "arquivo"                 # vídeo gravado` },
  apagar: "Nenhum vídeo é aberto."
},
{
  id: "vi-detector", nome: "visao/detector.py", caminhos: ["app/visao/detector.py"], fase: 5, camada: "Visão (IA)",
  pergunta: "Por que usar dois modelos YOLO?",
  oque: "Usa um modelo treinado para achar capacete e óculos e outro para achar pessoas; desenha as caixas.",
  analogia: "Dois olhos especialistas: um procura gente, o outro procura equipamento.",
  entra: "Um quadro da câmera.",
  sai: "Lista de caixas com nome e confiança.",
  trecho: { arquivo: "app/visao/detector.py", codigo: String.raw`self.modelo = YOLO(caminho_modelo)        # acha capacete e óculos
self.nomes = dict(self.modelo.names)
self.modelo_pessoas = YOLO(modelo_pessoas) if modelo_pessoas else None   # acha pessoas` },
  apagar: "O vídeo pode até abrir, mas nada é reconhecido e o app falha ao importar."
},
{
  id: "vi-epi", nome: "visao/epi.py", caminhos: ["app/visao/epi.py"], fase: 5, camada: "Visão (regra)",
  pergunta: "Se o modelo só vê o EPI presente, como sabe quem está sem?",
  oque: "Liga cada capacete ou óculos à cabeça de uma pessoa; pessoa sem o item exigido está em falta.",
  analogia: "O fiscal que confere cabeça por cabeça.",
  entra: "Caixas filtradas.",
  sai: "Faltas: sem capacete, sem óculos ou sem os dois.",
  trecho: { arquivo: "app/visao/epi.py", codigo: String.raw`# o EPI está na metade de cima da caixa da pessoa?
x1, y1, x2, y2 = pessoa.caixa
altura = y2 - y1
cx = (epi.caixa[0] + epi.caixa[2]) / 2
cy = (epi.caixa[1] + epi.caixa[3]) / 2
return x1 <= cx <= x2 and y1 - 0.15 * altura <= cy <= y1 + 0.5 * altura` },
  apagar: "Não há como decidir quem está sem proteção."
},
{
  id: "vi-filtros", nome: "visao/filtros.py e suavizacao.py", caminhos: ["app/visao/filtros.py", "app/visao/suavizacao.py"], fase: 5, camada: "Visão (precisão)",
  pergunta: "Como um quadro ruim não vira alerta falso?",
  oque: "Filtros descartam caixas impossíveis; a suavização exige a mesma leitura várias vezes seguidas.",
  analogia: "Um juiz que revê o lance várias vezes antes de apitar.",
  entra: "Caixas do detector e leitura de EPI.",
  sai: "Somente faltas confiáveis e contínuas.",
  trecho: { arquivo: "app/visao/suavizacao.py", codigo: String.raw`PADRAO_SUAVIZACAO = {
    "quadros_para_mudar": 5,     # quadros analisados seguidos para o estado de um EPI mudar
    "segundos_de_ausencia": 3,   # ausencia continua antes de gerar incidente
    "segundos_sem_ver": 2,       # pessoa sumida por mais que isso e esquecida
}` },
  apagar: "O sistema não inicia; sem essas regras choveriam alarmes falsos."
},
{
  id: "vi-incidentes", nome: "visao/incidentes.py", caminhos: ["app/visao/incidentes.py"], fase: 5, camada: "Serviço",
  pergunta: "O que acontece no instante em que um incidente nasce?",
  oque: "Salva a foto, grava o incidente e o log e avisa quem está esperando.",
  analogia: "O escrivão que tira a foto, anota e toca o sino.",
  entra: "Serviço de câmeras ou simulação.",
  sai: "IncidenteDAO, LogDAO e eventos.py.",
  trecho: { arquivo: "app/visao/incidentes.py", codigo: String.raw`agora = datetime.now()
nome = f"cam{id_camera}_{agora:%Y%m%d_%H%M%S_%f}_t{id_tipo}.jpg"
caminho = salvar_foto(quadro, nome, qualidade, pasta)           # 1. foto
# 2. banco
incidente = IncidenteDAO(sessao).criar(agora, caminho, round(confianca, 4), id_camera, id_tipo,
    simulado=simulado, gravidade_informada=gravidade)` },
  apagar: "A câmera até vê a falta, mas nada é registrado."
},
{
  id: "vi-eventos", nome: "visao/eventos.py", caminhos: ["app/visao/eventos.py"], fase: 5, camada: "Serviço (avisos)",
  pergunta: "Como a notificação fica sabendo de um incidente novo?",
  oque: "Ponto único de aviso: quem quer saber se inscreve; um erro em um ouvinte não para os outros.",
  analogia: "Uma campainha ligada a vários cômodos.",
  entra: "incidentes.py e servico.py disparam.",
  sai: "Notificações push e avisos de manutenção.",
  trecho: { arquivo: "app/visao/eventos.py", codigo: String.raw`def emitir_novo_incidente(incidente: NovoIncidente) -> None:
    for ouvinte in list(_ouvintes):      # toca em cada inscrito
        try:
            ouvinte(incidente)
        except Exception as erro:        # um falhar não para os outros
            log.error("ouvinte de novo incidente %s falhou: %s", getattr(ouvinte, "__name__", ouvinte), erro)` },
  apagar: "A detecção quebra e ninguém é avisado."
},
{
  id: "vi-rotas", nome: "visao/rotas.py", caminhos: ["app/visao/rotas.py"], fase: 5, camada: "Controller (rota)",
  pergunta: "Como o vídeo ao vivo chega ao navegador?",
  oque: "Entrega o vídeo (sequência de fotos JPEG), a situação das câmeras, o diagnóstico e as novidades.",
  analogia: "A janela por onde se assiste à sala de monitoramento.",
  entra: "Cartões de câmera e scripts da tela.",
  sai: "Imagens e dados em JSON.",
  trecho: { arquivo: "app/visao/rotas.py", codigo: String.raw`@visao_bp.route("/cameras/<int:id_camera>/video")
@perfil_requerido(*TODOS)               # precisa estar logado
def video(id_camera: int):
    gerenciador = _gerenciador()
    if gerenciador is None or gerenciador.servico(id_camera) is None:
        abort(404)` },
  apagar: "Sem vídeo na tela e o app não inicia."
},
{
  id: "vi-config", nome: "Configuração da detecção", caminhos: ["app/visao/config.py", "visao_computacional/config_deteccao.yaml"], fase: 5, camada: "Configuração",
  pergunta: "Onde se muda a confiança mínima ou o intervalo entre alertas?",
  oque: "O arquivo .yaml guarda os ajustes; config.py lê e completa com valores padrão.",
  analogia: "Os botões de sensibilidade do alarme.",
  entra: "Editado pelo grupo; lido ao ligar o servidor.",
  sai: "Serviço de câmeras e detector.",
  trecho: { arquivo: "visao_computacional/config_deteccao.yaml", codigo: String.raw`analisar_a_cada: 3             # roda o YOLO a cada N quadros (os outros so repetem as caixas)
confianca_minima: 0.5          # pessoa em falta (e classes do mapa_classes) abaixo disso nao geram incidente
espera_segundos: 30            # tempo minimo entre dois alertas iguais (mesma camera + mesmo tipo)` },
  apagar: "Sem o .yaml valem os padrões do código; sem o config.py nada inicia."
},
{
  id: "pasta-vc", nome: "visao_computacional/", caminhos: ["visao_computacional/"], fase: 5, camada: "Visão computacional",
  pergunta: "Onde fica o “aprendizado” da inteligência artificial?",
  oque: "Treino do modelo, ferramentas de teste e ajustes. Fotos de treino e pesos ficam fora deste guia.",
  analogia: "A escola onde o vigia aprendeu a reconhecer capacetes.",
  entra: "Fotos rotuladas.",
  sai: "O modelo usado por app/visao.",
  trecho: { arquivo: "visao_computacional/config_deteccao.yaml", codigo: String.raw`modelo: visao_computacional/runs/detect/train/weights/best.pt` },
  apagar: "O sistema perde o modelo treinado e os ajustes de detecção."
},
{
  id: "vc-treinar", nome: "treinar.py", caminhos: ["visao_computacional/treinar.py"], fase: 5, camada: "Visão (treino)",
  pergunta: "Como o modelo aprende o que é um capacete?",
  oque: "Treina o YOLO a partir de um modelo base, usando as fotos rotuladas.",
  analogia: "A aula com cartões: olha a foto, tenta, corrige e repete.",
  entra: "Dataset exportado do Roboflow.",
  sai: "Pesos treinados dentro de runs/.",
  trecho: { arquivo: "visao_computacional/treinar.py", codigo: String.raw`model = YOLO("yolov8n.pt")       # começa de um modelo leve já pronto
model.train(
    data="dataset/data.yaml",    # onde estão as fotos rotuladas
    epochs=100,                  # passa 100 vezes pelo material
    imgsz=640,` },
  apagar: "O modelo atual continua; só não dá para treinar de novo por este script."
},
{
  id: "vc-ferramentas", nome: "Testar, avaliar e coletar", caminhos: ["visao_computacional/testar_camera.py", "visao_computacional/avaliar_modelo.py", "visao_computacional/coletar_dataset.py"], fase: 5, camada: "Ferramentas",
  pergunta: "Como descobrir por que a câmera não detectou?",
  oque: "Testa uma câmera sem o servidor, salva imagens com todas as caixas e coleta fotos novas.",
  analogia: "O kit de exame do oftalmologista do vigia.",
  entra: "Rodados no terminal.",
  sai: "Janela com caixas, imagens de diagnóstico e fotos para treino (fora do Git).",
  trecho: { arquivo: "visao_computacional/coletar_dataset.py", codigo: String.raw`PASTA = os.path.join(RAIZ, "visao_computacional", "dataset_coleta")
INTERVALO_AUTOMATICO = 1.0   # uma foto por segundo no modo automático` },
  apagar: "A detecção continua; fica mais difícil ajustar e melhorar."
},
{
  id: "vc-runs", nome: "runs/ (resultado do treino)", caminhos: ["visao_computacional/runs/**"], fase: 5, camada: "Visão (treino)",
  pergunta: "Como saber se o treino foi bom?",
  oque: "Gráficos, tabela de resultados e parâmetros gerados pelo treino; os pesos ficam fora do Git.",
  analogia: "O boletim escolar do modelo.",
  entra: "Gerado pelo treino.",
  sai: "O servidor usa o arquivo de pesos apontado no .yaml.",
  trecho: { arquivo: "visao_computacional/config_deteccao.yaml", codigo: String.raw`modelo: visao_computacional/runs/detect/train/weights/best.pt` },
  apagar: "Apagar os pesos desliga a detecção (a câmera só transmite vídeo)."
},
{
  id: "s-cameras-js", nome: "static/js: cameras e camera_detalhe", caminhos: ["static/js/cameras.js", "static/js/camera_detalhe.js"], fase: 5, camada: "View (comportamento)",
  pergunta: "Como o cartão sabe que a câmera ficou offline?",
  oque: "Atualizam status e FPS a cada 5 s e abrem o painel de detalhe com os EPIs.",
  analogia: "As luzinhas verde e vermelha do painel.",
  entra: "Telas de câmeras.",
  sai: "Rotas de visao/rotas.py.",
  trecho: { arquivo: "static/js/cameras.js", codigo: String.raw`const r = await fetch(URL_SITUACAO, { credentials: 'same-origin', cache: 'no-store' });
if (!r.ok || r.redirected) return;
const dados = await r.json();
cartoes().forEach(c => aplicar(c, dados[c.dataset.camera]));` },
  apagar: "O status dos cartões não atualiza e o detalhe não abre."
},
{
  id: "simulacao", nome: "app/simulacao/", caminhos: ["app/simulacao/**"], fase: 5, camada: "Controller e serviço",
  pergunta: "Como demonstrar um incidente sem tirar o capacete?",
  oque: "Cria um incidente de mentira, marcado como simulação, passando pelo mesmo caminho do real.",
  analogia: "O treinamento de incêndio: alarme de verdade, fogo de mentira.",
  entra: "Botão “Simular incidente” (gestor e técnico).",
  sai: "salvar_incidente; fica fora dos relatórios e pode ser limpo.",
  trecho: { arquivo: "app/simulacao/servico.py", codigo: String.raw`id_incidente = salvar_incidente(
    id_camera, codigo, tipos[classe], CONFIANCA, _quadro_da_camera(gerenciador, id_camera),
    config["qualidade_jpeg"], pasta, sessao=sessao, simulado=True, gravidade=gravidade or None,
)` },
  apagar: "Perde-se a demonstração e o app não inicia."
},

/* ==================================================================== FASE 6 */
{
  id: "n-push", nome: "notificacoes/push.py", caminhos: ["app/notificacoes/", "app/notificacoes/push.py"], fase: 6, camada: "Serviço (celular)",
  pergunta: "Como o aviso chega ao celular com o app fechado?",
  oque: "Envia notificações Web Push em uma linha de trabalho separada e apaga aparelhos expirados.",
  analogia: "O motoboy: leva o aviso enquanto o vigia continua olhando.",
  entra: "Novo incidente ou câmera offline.",
  sai: "Serviço de push do navegador e histórico no banco.",
  trecho: { arquivo: "app/notificacoes/push.py", codigo: String.raw`return {
    "titulo": f"Infração de EPI — {incidente.nome_setor or 'setor não informado'}",
    "corpo": f"EPI ausente: {epi}\nCâmera {incidente.codigo_camera} · gravidade {gravidade} · "
             f"{incidente.data_hora:%H:%M}",
    "tag": f"camera-{incidente.id_camera}",   # substitui o aviso anterior da câmera
    "url": f"/{pasta}/alertas/{incidente.id_incidente}",
}` },
  apagar: "O celular não recebe mais nada e o app não inicia."
},
{
  id: "n-rotas", nome: "notificacoes: rotas e ligação", caminhos: ["app/notificacoes/__init__.py", "app/notificacoes/rotas.py"], fase: 6, camada: "Controller (rota)",
  pergunta: "Como o servidor sabe para qual aparelho enviar?",
  oque: "Rotas para inscrever e cancelar aparelhos; o __init__ liga o envio aos eventos.",
  analogia: "O cadastro na lista de transmissão.",
  entra: "static/js/push.js.",
  sai: "InscricaoPushDAO.",
  trecho: { arquivo: "app/notificacoes/__init__.py", codigo: String.raw`push.configurar(app)
ao_novo_incidente(push.notificar_incidente)        # incidente -> celular
ao_camera_offline(push.notificar_camera_offline)   # câmera caiu -> técnico` },
  apagar: "Ninguém ativa notificações e o app não inicia."
},
{
  id: "n-dados", nome: "Dados das notificações", caminhos: ["src/models/inscricao_push.py", "src/models/notificacao_push.py", "src/dao/inscricao_push_dao.py", "src/dao/notificacao_push_dao.py"], fase: 6, camada: "Model e DAO",
  pergunta: "Uma pessoa pode receber em dois aparelhos?",
  oque: "Guardam os aparelhos inscritos e o histórico de cada envio.",
  analogia: "A agenda de contatos e o comprovante de entrega.",
  entra: "Rotas e envio de push.",
  sai: "Tabelas InscricaoPush e notificacoesPush.",
  trecho: { arquivo: "src/dao/inscricao_push_dao.py", codigo: String.raw`def remover_por_endpoint(self, endpoint: str) -> None:
    """Usado quando o servico de push avisa que a inscricao expirou (404/410)."""
    self.db.query(InscricaoPush).filter(InscricaoPush.endpoint == endpoint).delete()
    self.db.commit()` },
  apagar: "Não há para quem enviar e o sistema não inicia."
},
{
  id: "manutencao", nome: "app/manutencao/", caminhos: ["app/manutencao/**"], fase: 6, camada: "Serviço e rota",
  pergunta: "Quem avisa o gestor quando uma câmera quebra?",
  oque: "Avisa gestores e supervisores do setor sobre câmera com defeito ou caída e gera o comunicado em PDF.",
  analogia: "O chamado de manutenção.",
  entra: "Técnico marca defeito, ou a câmera cai.",
  sai: "Log, aviso na tela, push e PDF.",
  trecho: { arquivo: "app/manutencao/push_cargos.py", codigo: String.raw`def acompanha_setor(usuario, id_setor: int | None) -> bool:
    """Quem nao tem setor vinculado acompanha todos; quem tem, so os seus."""
    if id_setor is None or not usuario.setores:
        return True
    return any(s.id_setor == id_setor for s in usuario.setores)` },
  apagar: "Ninguém é avisado de câmera com problema e o app não inicia."
},
{
  id: "pwa", nome: "PWA: o app instalável", caminhos: ["app/pwa.py", "static/js/pwa.js", "src/views/componentes/pwa_head.html"], fase: 6, camada: "PWA / celular",
  pergunta: "Como um site vira ícone na tela do celular?",
  oque: "Entregam o manifesto (nome e ícones) e registram o service worker.",
  analogia: "O RG que faz o celular tratar o site como aplicativo.",
  entra: "O navegador pede o manifesto.",
  sai: "Botão “Instalar app” e service worker ativo.",
  trecho: { arquivo: "static/js/pwa.js", codigo: String.raw`if (window.isSecureContext && 'serviceWorker' in navigator) {   // só em https ou no próprio PC
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js', { scope: '/' }).catch(() => {});
  });
}` },
  apagar: "O site funciona no navegador, mas não instala nem recebe push."
},
{
  id: "sw", nome: "static/pwa/sw.js", caminhos: ["static/pwa/**"], fase: 6, camada: "PWA / celular",
  pergunta: "Quem mostra a notificação quando o app está fechado?",
  oque: "Service worker: um ajudante do navegador que recebe o push, abre o incidente ao toque e avisa falta de internet.",
  analogia: "O porteiro que recebe encomendas mesmo quando você não está.",
  entra: "Mensagem do serviço de push.",
  sai: "Notificação na bandeja e abertura da tela certa.",
  trecho: { arquivo: "static/pwa/sw.js", codigo: String.raw`evento.waitUntil(self.registration.showNotification(dados.titulo || 'ATALAIA', {
  body: dados.corpo || '',
  icon: ICONE,
  lang: 'pt-BR',
  tag: dados.tag || undefined,       // mesma camera: o aviso novo substitui o anterior` },
  apagar: "As notificações não aparecem."
},
{
  id: "push-js", nome: "static/js/push.js", caminhos: ["static/js/push.js"], fase: 6, camada: "View (comportamento)",
  pergunta: "Quando o navegador pede permissão para notificar?",
  oque: "Mostra o estado do aparelho e só pede permissão quando a pessoa toca em Ativar.",
  analogia: "O atendente que pergunta antes de colocar você na lista.",
  entra: "Toque em Ativar.",
  sai: "Rotas /notificacoes/push.",
  trecho: { arquivo: "static/js/push.js", codigo: String.raw`const permissao = await Notification.requestPermission();   // aqui, e só aqui, o navegador pergunta
if (permissao !== 'granted') return permissao === 'denied' ? 'negado' : 'inativo';` },
  apagar: "Não há como ativar notificações."
},
{
  id: "celular", nome: "Acesso pelo celular (https)", caminhos: ["iniciar-celular.bat", "scripts/tunel_ngrok.py"], fase: 6, camada: "Ferramentas / celular",
  pergunta: "Por que é preciso um túnel https?",
  oque: "Ligam o sistema e abrem um endereço https (ngrok), exigido para instalar o app e receber push.",
  analogia: "Um corredor blindado entre o seu PC e o celular.",
  entra: "Dois cliques em iniciar-celular.bat.",
  sai: "Janela do túnel e iniciar.bat.",
  trecho: { arquivo: "iniciar-celular.bat", codigo: String.raw`set FLASK_DEBUG=0
start "ATALAIA - Tunel https" cmd /k python scripts\tunel_ngrok.py
call "%~dp0iniciar.bat"` },
  apagar: "O celular só navega pela rede local, sem instalar nem notificar."
},
{
  id: "chaves", nome: "Scripts de chaves e ícones", caminhos: ["scripts/gerar_chaves_vapid.py", "scripts/gerar_icones_pwa.py", "scripts/configurar_ia.py"], fase: 6, camada: "Ferramentas",
  pergunta: "Como configurar uma chave sem escrevê-la no código?",
  oque: "Geram as chaves de notificação, desenham os ícones e guardam a chave da IA no .env.",
  analogia: "O cofre: guarda a chave sem mostrar a ninguém.",
  entra: "iniciar.bat ou o terminal.",
  sai: "Arquivo .env local e ícones em static/img/pwa.",
  trecho: { arquivo: "scripts/configurar_ia.py", codigo: String.raw`# getpass: o que for colado não aparece na tela
chave = getpass.getpass("Cole a chave do Gemini (nao aparece enquanto voce cola) e tecle Enter: ").strip()` },
  apagar: "O iniciar.bat deixa de gerar as chaves; sem elas não há push."
},

/* ==================================================================== FASE 7 */
{
  id: "seg-init", nome: "app/seguranca/", caminhos: ["app/seguranca/", "app/seguranca/__init__.py"], fase: 7, camada: "Segurança",
  pergunta: "Quando cada pedido é inspecionado?",
  oque: "Antes de cada requisição, procura sinais de ataque nos campos enviados e registra.",
  analogia: "A câmera de segurança da própria portaria.",
  entra: "Todo pedido que chega (menos arquivos estáticos).",
  sai: "Eventos de segurança. Quem bloqueia são as proteções normais.",
  trecho: { arquivo: "app/seguranca/__init__.py", codigo: String.raw`@app.before_request                    # roda antes de qualquer rota
def procurar_ataques():
    if request.endpoint == "static":
        return None` },
  apagar: "O app não inicia; sem ela os ataques passariam sem registro."
},
{
  id: "seg-deteccao", nome: "seguranca/deteccao.py", caminhos: ["app/seguranca/deteccao.py"], fase: 7, camada: "Segurança",
  pergunta: "Como reconhecer uma tentativa de SQL injection?",
  oque: "Procura padrões de SQL injection e XSS, sem nunca ler campos de senha ou token.",
  analogia: "O detector de metais.",
  entra: "Parâmetros da URL e campos de formulário.",
  sai: "Tipo do ataque e um trecho limpo.",
  trecho: { arquivo: "app/seguranca/deteccao.py", codigo: String.raw`# Campos que nunca sao lidos nem copiados para o log (senhas e tokens)
_CAMPOS_SENSIVEIS = ("senha", "password", "csrf", "token", "secret", "chave", "auth")` },
  apagar: "A detecção de ataques para."
},
{
  id: "seg-eventos", nome: "seguranca/eventos.py", caminhos: ["app/seguranca/eventos.py"], fase: 7, camada: "Segurança",
  pergunta: "Quando o técnico recebe um alerta de ataque?",
  oque: "Grava cada evento com gravidade e IP e avisa o técnico quando um IP passa do limite em 5 minutos.",
  analogia: "O livro da guarda com sirene.",
  entra: "Login, catraca, erros e detector.",
  sai: "EventoSegurancaDAO e push aos técnicos.",
  trecho: { arquivo: "app/seguranca/eventos.py", codigo: String.raw`limite = ConfiguracaoDAO(sessao).obter_int("alerta_ip_limite")
total = EventoSegurancaDAO(sessao).contar_do_ip(ip, datetime.now() - JANELA_IP)
if total <= limite:
    return False        # ainda dentro do normal` },
  apagar: "Várias partes deixam de iniciar, pois todas registram por aqui."
},
{
  id: "auditoria", nome: "app/auditoria.py", caminhos: ["app/auditoria.py"], fase: 7, camada: "Segurança",
  pergunta: "Como saber quem desativou uma conta?",
  oque: "Uma função que grava quem fez cada ação, de qual IP e sobre qual registro.",
  analogia: "A assinatura no livro de presença.",
  entra: "Rotas, depois de uma ação importante.",
  sai: "LogDAO.",
  trecho: { arquivo: "app/auditoria.py", codigo: String.raw`LogDAO(sessao).registrar_log(
    acao, request.remote_addr or "desconhecido",
    tabela=tabela, id_registro=id_registro, detalhes=detalhes,
    id_usuario=int(get_jwt_identity()),   # quem fez
)` },
  apagar: "O app não inicia; perde-se a trilha de auditoria."
},
{
  id: "seg-dados", nome: "Dados de segurança", caminhos: ["src/models/evento_seguranca.py", "src/dao/evento_seguranca_dao.py"], fase: 7, camada: "Model e DAO",
  pergunta: "O que é guardado de um evento suspeito?",
  oque: "Tabela e arquivista dos eventos: tipo, gravidade, IP, rota, trecho limpo e usuário.",
  analogia: "A ficha e a gaveta das ocorrências de segurança.",
  entra: "seguranca/eventos.py.",
  sai: "Tela Segurança do técnico, com filtros e contagens.",
  trecho: { arquivo: "src/models/evento_seguranca.py", codigo: String.raw`ip_origem = Column(String(100), nullable=False)
metodo = Column(String(10), nullable=True)            # GET, POST...
rota = Column(String(255), nullable=True)             # caminho pedido (sem a query string)
trecho_entrada = Column(String(200), nullable=True)   # ate 200 caracteres, sem senhas/tokens` },
  apagar: "Nada de segurança é guardado e o sistema não inicia."
}

];
