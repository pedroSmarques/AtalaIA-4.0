/*
 * DADOS DO JOGO — pode editar à vontade (é só texto).
 *
 * FASES       título e resumo de cada fase.
 * QUIZ        5 perguntas por fase. A PRIMEIRA opção é a certa (a tela embaralha).
 * CAMINHOS    animações da fase "Siga a requisição". "ficha" é o id em conteudo.js.
 * BANCA       perguntas de professor com resposta modelo.
 * GLOSSARIO   termos e explicações.
 */
window.FASES = [
  { n: 1, titulo: "Visão geral e MVC", resumo: "O que é o Atalaia, como as pastas se dividem e como ele liga.", medalha: "Arquiteto", icone: "mapa" },
  { n: 2, titulo: "Models e banco", resumo: "Fichas (models), arquivistas (DAO), conexão e roteiro SQL.", medalha: "Arquivista", icone: "banco" },
  { n: 3, titulo: "Rotas, login, cookies e JWT", resumo: "A recepção do sistema: quem entra e o que pode fazer.", medalha: "Porteiro", icone: "chave" },
  { n: 4, titulo: "Views, CSS e JS", resumo: "A vitrine: telas, estilo e o que acontece no navegador.", medalha: "Vitrinista", icone: "tela" },
  { n: 5, titulo: "Visão computacional", resumo: "Câmera, YOLO, regra de EPI e nascimento de um incidente.", medalha: "Olho vivo", icone: "camera" },
  { n: 6, titulo: "Notificações e celular", resumo: "App instalável, push e o túnel https.", medalha: "Mensageiro", icone: "sino" },
  { n: 7, titulo: "Segurança e logs", resumo: "O que o sistema registra e como se protege.", medalha: "Guardião", icone: "escudo" },
  { n: 8, titulo: "Siga a requisição", resumo: "Acompanhe, passo a passo, um pedido atravessando o sistema.", medalha: "Rastreador", icone: "rota" }
];

window.QUIZ = {
  1: [
    { p: "No MVC, qual é o papel da View?", opcoes: ["Mostrar a informação para a pessoa", "Gravar no banco de dados", "Ligar o servidor", "Treinar o modelo de IA"], porque: "A View é a vitrine: só apresenta o que recebeu." },
    { p: "Neste projeto, quem faz o papel de Controller?", opcoes: ["As rotas dentro de app/", "A pasta src/controllers", "O arquivo base.css", "O banco MySQL"], porque: "src/controllers está vazia; os blueprints em app/ recebem os pedidos." },
    { p: "Qual arquivo liga o servidor e os serviços de câmera?", opcoes: ["run.py", "app/erros.py", "requirements.txt", ".gitignore"], porque: "run.py cria o app, chama iniciar_servicos e roda o servidor." },
    { p: "Onde ficam os segredos, como a chave do login?", opcoes: ["No arquivo .env, fora do Git", "No README.md", "Dentro das telas HTML", "No requirements.txt"], porque: "O .env fica só no computador; o .env.example mostra os campos em branco." },
    { p: "Para que servem os testes em tests/?", opcoes: ["Avisar se uma mudança quebrou algo", "Deixar o site mais bonito", "Guardar as fotos dos incidentes", "Enviar notificações"], porque: "Eles conferem o comportamento sem precisar de MySQL nem de câmera real." }
  ],
  2: [
    { p: "O que é um Model?", opcoes: ["A descrição de uma tabela do banco em forma de classe", "Uma tela do sistema", "O arquivo de estilos", "Um tipo de câmera"], porque: "É a ficha de cadastro em branco: define os campos." },
    { p: "Qual é a função de um DAO?", opcoes: ["Buscar e gravar dados no banco", "Desenhar botões", "Detectar capacetes", "Criptografar o vídeo"], porque: "O DAO é o arquivista: concentra o acesso ao banco." },
    { p: "O que faz o ORM (SQLAlchemy)?", opcoes: ["Traduz classes e comandos Python para o banco", "Envia notificações", "Abre a webcam", "Gera ícones"], porque: "ORM é o tradutor entre Python e SQL." },
    { p: "Um setor pode ter vários usuários e vice-versa. Como isso é guardado?", opcoes: ["Em uma tabela de ligação (setor_usuario)", "Copiando o usuário várias vezes", "Em um arquivo de texto", "No cookie do navegador"], porque: "Relações muitos para muitos usam uma tabela só com os pares." },
    { p: "Um banco antigo não tem uma coluna nova. O que o sistema faz?", opcoes: ["Acrescenta a coluna sozinho, sem apagar dados", "Apaga o banco e cria outro", "Ignora para sempre", "Pede para reinstalar o Windows"], porque: "garantir_colunas_novas() em src/database.py cuida disso na partida." }
  ],
  3: [
    { p: "Onde o JWT fica guardado no navegador?", opcoes: ["Em cookies HttpOnly", "No endereço da página", "Em um campo de texto visível", "No arquivo base.css"], porque: "HttpOnly impede que JavaScript da página leia o token." },
    { p: "Quanto dura o token de acesso e o de renovação?", opcoes: ["15 minutos e 7 dias", "7 dias e 15 minutos", "1 hora e 1 ano", "Para sempre"], porque: "O curto limita o estrago se vazar; o longo evita pedir senha toda hora." },
    { p: "O que o decorador perfil_requerido faz?", opcoes: ["Confere login, conta ativa e cargo antes da rota", "Cria o banco", "Pinta a tela", "Treina o modelo"], porque: "É a catraca: sem token vai ao login; cargo errado recebe 403." },
    { p: "Como as senhas são guardadas?", opcoes: ["Como hash bcrypt, nunca em texto puro", "Em texto puro", "Dentro do cookie", "No nome do arquivo da foto"], porque: "O bcrypt permite conferir sem saber a senha original." },
    { p: "Uma conta é desativada com a pessoa logada. O que acontece?", opcoes: ["A sessão cai no próximo pedido", "Ela continua por 7 dias", "O servidor desliga", "Nada, nunca"], porque: "A cada pedido protegido o sistema confere a situação e a versão da sessão no banco." }
  ],
  4: [
    { p: "Para que serve o base.html?", opcoes: ["Ser a moldura comum das telas internas", "Guardar senhas", "Rodar o YOLO", "Criar tabelas"], porque: "As telas estendem a moldura e preenchem só o conteúdo." },
    { p: "O que significa {{ ... }} em uma tela Jinja?", opcoes: ["Um espaço que o servidor preenche com um dado", "Um comentário do CSS", "Um erro de digitação", "Um comando do Git"], porque: "O Jinja troca o espaço pelo valor e escapa o texto, o que ajuda contra XSS." },
    { p: "Onde está a paleta de cores do sistema?", opcoes: ["No começo de static/css/base.css", "Em run.py", "No banco de dados", "Em requirements.txt"], porque: "As variáveis em :root são os “tokens” de cor." },
    { p: "Como um alerta novo aparece sem recarregar a página?", opcoes: ["ao_vivo.js pergunta ao servidor a cada 5 segundos", "O navegador adivinha", "A pessoa recebe um e-mail real", "O CSS busca no banco"], porque: "Esse perguntar de tempos em tempos se chama polling." },
    { p: "Esconder um botão com JavaScript basta para proteger uma ação?", opcoes: ["Não: o servidor confere a permissão de novo", "Sim, é suficiente", "Sim, se o botão for pequeno", "Só no celular"], porque: "Quem manda é o servidor; a tela só facilita." }
  ],
  5: [
    { p: "Por que são usados dois modelos YOLO?", opcoes: ["Um acha o EPI presente e o outro acha pessoas", "Um é reserva caso o outro canse", "Um faz o PDF", "Um funciona de dia e outro de noite"], porque: "Pessoa sem o EPI ligado à cabeça significa falta." },
    { p: "O que a suavização evita?", opcoes: ["Que um quadro ruim gere alerta", "Que o vídeo fique colorido", "Que alguém faça login", "Que o banco cresça"], porque: "O estado só muda após 5 análises seguidas e a falta precisa durar 3 segundos." },
    { p: "Qual o intervalo mínimo entre dois alertas iguais da mesma câmera (padrão)?", opcoes: ["30 segundos", "1 segundo", "1 dia", "Não existe limite"], porque: "ControleEspera usa espera_segundos por câmera e tipo." },
    { p: "A câmera para de enviar imagens. O que o serviço faz?", opcoes: ["Marca offline, avisa e tenta reconectar com espera crescente", "Desliga o computador", "Apaga os incidentes", "Fica parado para sempre"], porque: "A espera começa em 2 s e dobra até 30 s." },
    { p: "Quais classes o modelo treinado reconhece?", opcoes: ["Capacete e óculos", "Luva e bota", "Rosto e nome", "Carro e placa"], porque: "O dataset tem as classes CAPACETE e OCULOS; as pessoas vêm do segundo modelo." }
  ],
  6: [
    { p: "O que é um service worker?", opcoes: ["Um ajudante do navegador que recebe push mesmo com o app fechado", "Um funcionário da fábrica", "Uma tabela do banco", "Um cabo de rede"], porque: "O sw.js mostra a notificação e abre a tela certa ao toque." },
    { p: "Por que as notificações exigem https?", opcoes: ["O navegador só libera push em conexão segura", "Porque http é pago", "Para o vídeo ficar maior", "Não exigem"], porque: "Por isso existe o iniciar-celular.bat com o túnel." },
    { p: "O que a notificação de incidente NÃO leva?", opcoes: ["Foto e nome de pessoa", "O setor", "A câmera", "A hora"], porque: "Privacidade: só dados do fato." },
    { p: "Por que o envio do push roda em outra thread?", opcoes: ["Para a câmera não ficar esperando a internet", "Para gastar mais memória", "Porque o celular pede", "Para duplicar o aviso"], porque: "Detecção e vídeo não podem travar por causa da rede." },
    { p: "Quem recebe o aviso de infração de EPI?", opcoes: ["Gestores e supervisores", "Só o técnico", "Qualquer pessoa com o link", "Ninguém"], porque: "O técnico recebe avisos de câmera offline e de segurança, não incidentes." }
  ],
  7: [
    { p: "A detecção de SQL injection bloqueia o ataque sozinha?", opcoes: ["Não: registra; quem protege são os parâmetros do SQLAlchemy", "Sim, apaga o atacante", "Sim, desliga o servidor", "Não há proteção nenhuma"], porque: "Detectar e proteger são camadas diferentes." },
    { p: "O que acontece após 5 senhas erradas do mesmo IP em 5 minutos?", opcoes: ["O login é bloqueado por um tempo e vira evento", "A conta é apagada", "Nada", "O banco é reiniciado"], porque: "É o limite de tentativas (rate limit)." },
    { p: "Qual campo nunca vai para o log de segurança?", opcoes: ["Senhas e tokens", "IP de origem", "Rota pedida", "Data e hora"], porque: "Campos sensíveis nem são lidos pelo detector." },
    { p: "Uma conta desativada é apagada do banco?", opcoes: ["Não: fica inativa, com motivo e responsável no histórico", "Sim, na hora", "Sim, depois de 7 dias", "Só se o técnico reiniciar"], porque: "HistoricoConta guarda a trilha." },
    { p: "O Técnico de TI vê as fotos dos incidentes?", opcoes: ["Não: é o princípio do menor privilégio", "Sim, todas", "Só à noite", "Só pelo celular"], porque: "Cada perfil vê apenas o que precisa para o seu trabalho." }
  ],
  8: [
    { p: "No login, o que acontece antes de criar os cookies?", opcoes: ["O e-mail é buscado e a senha conferida com bcrypt", "O YOLO analisa o rosto", "O PDF é gerado", "O push é enviado"], porque: "Só quem passa na conferência recebe o crachá." },
    { p: "Por onde o vídeo ao vivo chega à tela?", opcoes: ["Pela rota /visao/cameras/<número>/video, em sequência de JPEGs", "Por e-mail", "Pelo banco de dados", "Pelo arquivo base.css"], porque: "A técnica se chama MJPEG." },
    { p: "Na criação de um incidente, o que vem primeiro?", opcoes: ["Salvar a foto e gravar no banco", "Mostrar a notificação no celular", "O gestor resolver o alerta", "Gerar o relatório"], porque: "Primeiro registra; depois avisa." },
    { p: "Qual arquivo é a “campainha” entre a detecção e as notificações?", opcoes: ["app/visao/eventos.py", "app/config.py", "static/css/hud.css", "run.py"], porque: "É o ponto único de novo incidente." },
    { p: "Quem mostra o aviso no aparelho?", opcoes: ["static/pwa/sw.js", "src/database.py", "app/setores.py", "visao_computacional/treinar.py"], porque: "O service worker recebe o push e chama a notificação." }
  ]
};

window.CAMINHOS = [
  {
    id: "login", titulo: "Fazer login", resumo: "Do botão Entrar até o painel do gestor.",
    passos: [
      { ficha: "v-login", arquivo: "src/views/login.html", titulo: "A pessoa envia o formulário", texto: "E-mail e senha saem do navegador em um POST para /login." },
      { ficha: "seg-init", arquivo: "app/seguranca/__init__.py", titulo: "Inspeção na entrada", texto: "Antes da rota, os campos são examinados em busca de ataques. O campo de senha é pulado." },
      { ficha: "aut-rotas", arquivo: "app/autenticacao/rotas.py", titulo: "A rota recebe o pedido", texto: "A função login lê os campos e pergunta se esse IP está bloqueado." },
      { ficha: "aut-servico", arquivo: "app/autenticacao/servico.py", titulo: "Regras de conferência", texto: "Conta o número de falhas, rejeita conta inativa e compara a senha com bcrypt." },
      { ficha: "d-usuario", arquivo: "src/dao/usuario_dao.py", titulo: "O arquivista procura", texto: "buscar_por_email consulta a tabela de usuários." },
      { ficha: "m-usuario", arquivo: "src/models/usuario.py", titulo: "A ficha volta preenchida", texto: "O resultado vira um objeto Usuario com hash, cargo e situação." },
      { ficha: "app-config", arquivo: "app/config.py", titulo: "Crachás criados", texto: "A rota cria o token de acesso (15 min) e o de renovação (7 dias), em cookies, com as regras daqui." },
      { ficha: "aut-decoradores", arquivo: "app/autenticacao/decoradores.py", titulo: "Passagem pela catraca", texto: "O navegador é redirecionado e a catraca confere token, conta e cargo." },
      { ficha: "r-gestor", arquivo: "app/rotas/gestor.py", titulo: "O painel é montado", texto: "A rota pede os números aos DAOs." },
      { ficha: "v-gestor", arquivo: "src/views/gestor/inicio.html", titulo: "A vitrine aparece", texto: "A tela, dentro de base.html, é preenchida e devolvida ao navegador." }
    ]
  },
  {
    id: "camera", titulo: "Abrir uma câmera", resumo: "Do menu Câmeras até o vídeo ao vivo na tela.",
    passos: [
      { ficha: "run", arquivo: "run.py", titulo: "Antes de tudo", texto: "Ao ligar o servidor, run.py inicia os serviços das câmeras ativas." },
      { ficha: "r-gestor", arquivo: "app/rotas/gestor.py", titulo: "Pedido da tela", texto: "O gestor clica em Câmeras e a rota /gestor/cameras é chamada." },
      { ficha: "d-camera", arquivo: "src/dao/camera_dao.py", titulo: "Lista de câmeras", texto: "O arquivista devolve todas as câmeras e seus setores." },
      { ficha: "v-form", arquivo: "src/views/componentes/camera_card.html", titulo: "Cartões desenhados", texto: "Cada câmera ativa ganha um cartão com uma imagem apontando para a rota de vídeo." },
      { ficha: "vi-rotas", arquivo: "app/visao/rotas.py", titulo: "Rota do vídeo", texto: "O navegador pede o vídeo; a rota confere o login e procura o serviço daquela câmera." },
      { ficha: "vi-servico", arquivo: "app/visao/servico.py", titulo: "O vigia da câmera", texto: "A thread dessa câmera gera um JPEG quando alguém está assistindo." },
      { ficha: "vi-fonte", arquivo: "app/visao/fonte.py", titulo: "De onde vem a imagem", texto: "A fonte lê da rede, da webcam ou de um arquivo, guardando o quadro mais novo." },
      { ficha: "vi-detector", arquivo: "app/visao/detector.py", titulo: "Caixas desenhadas", texto: "O YOLO analisa e as caixas são pintadas sobre a imagem." },
      { ficha: "s-cameras-js", arquivo: "static/js/cameras.js", titulo: "Luz de status", texto: "A cada 5 s o navegador atualiza online/offline e FPS." }
    ]
  },
  {
    id: "incidente", titulo: "Incidente vira notificação", resumo: "Alguém sem capacete até o aviso no celular.",
    passos: [
      { ficha: "vi-fonte", arquivo: "app/visao/fonte.py", titulo: "Chega um quadro", texto: "A câmera entrega uma imagem." },
      { ficha: "vi-detector", arquivo: "app/visao/detector.py", titulo: "O YOLO olha", texto: "Um modelo acha pessoas e o outro acha capacete e óculos." },
      { ficha: "vi-filtros", arquivo: "app/visao/filtros.py", titulo: "Peneira", texto: "Caixas impossíveis ou com pouca confiança são descartadas." },
      { ficha: "vi-epi", arquivo: "app/visao/epi.py", titulo: "Regra de EPI", texto: "Cada equipamento é ligado a uma cabeça; quem ficou sem está em falta." },
      { ficha: "vi-filtros", arquivo: "app/visao/suavizacao.py", titulo: "Confirmação no tempo", texto: "Só vale a falta confirmada várias vezes e contínua por 3 segundos." },
      { ficha: "vi-servico", arquivo: "app/visao/servico.py", titulo: "Sem repetição", texto: "ControleEspera barra o mesmo alerta da mesma câmera por 30 segundos." },
      { ficha: "vi-incidentes", arquivo: "app/visao/incidentes.py", titulo: "Registro", texto: "A foto é salva e o incidente é gravado." },
      { ficha: "d-incidente", arquivo: "src/dao/incidente_dao.py", titulo: "No banco", texto: "O arquivista salva o boletim, que nasce como pendente." },
      { ficha: "vi-eventos", arquivo: "app/visao/eventos.py", titulo: "Toca a campainha", texto: "Todos os inscritos em “novo incidente” são avisados." },
      { ficha: "n-push", arquivo: "app/notificacoes/push.py", titulo: "Envio do push", texto: "Em outra thread, a mensagem é enviada para gestores e supervisores, sem foto nem nome." },
      { ficha: "sw", arquivo: "static/pwa/sw.js", titulo: "Aviso no celular", texto: "O service worker mostra a notificação; ao tocar, abre o detalhe do incidente." },
      { ficha: "s-vivo", arquivo: "static/js/ao_vivo.js", titulo: "Aviso na tela aberta", texto: "Quem está com o painel aberto também vê um toast em até 5 segundos." }
    ]
  }
];

window.BANCA = [
  { tema: "Login", p: "Por que JWT em cookie?", r: "O cookie HttpOnly não pode ser lido por JavaScript, o que dificulta o roubo por XSS. O navegador o envia sozinho em cada pedido, sem código extra na tela. Como cookie automático permite CSRF, ligamos a proteção por token CSRF." },
  { tema: "Login", p: "Por que dois tokens?", r: "O de acesso dura 15 minutos: se vazar, vale pouco tempo. O de renovação dura 7 dias e só serve para gerar um novo acesso. Assim há segurança sem pedir a senha toda hora." },
  { tema: "Login", p: "Se o JWT não é consultado no banco, como derrubam uma conta desativada?", r: "No nosso caso consultamos: a cada rota protegida conferimos situação da conta, cargo e versão da sessão. Ao desativar, a versão sobe e o token antigo deixa de valer. Trocamos um pouco de desempenho por controle imediato." },
  { tema: "Segurança", p: "Como protegem contra CSRF?", r: "Os pedidos que alteram dados exigem um token CSRF, no campo oculto do formulário ou no cabeçalho do fetch. O servidor compara com o do JWT. Um site de fora não consegue ler o token para forjar o pedido." },
  { tema: "Segurança", p: "Como as senhas são protegidas?", r: "Guardamos apenas o hash bcrypt, que inclui um tempero aleatório e é lento de propósito. A conferência compara a senha digitada com o hash. Nem quem acessa o banco enxerga a senha." },
  { tema: "Segurança", p: "E SQL injection e XSS?", r: "O SQLAlchemy envia valores como parâmetros, então texto não vira comando. O Jinja escapa o que vai para a tela. Além disso, detectamos padrões suspeitos e registramos para o técnico." },
  { tema: "Arquitetura", p: "Onde está o MVC no projeto? E a pasta controllers vazia?", r: "Model: src/models, com o acesso ao banco nos DAOs. View: src/views e static. Controller: as rotas (blueprints) em app/. A pasta src/controllers ficou vazia porque organizamos os controllers por assunto dentro de app/." },
  { tema: "Arquitetura", p: "Por que separar DAO de Model?", r: "O Model descreve os dados; o DAO sabe buscar e gravar. Se uma consulta mudar, mexemos em um só lugar e as rotas ficam limpas. Também facilita testar." },
  { tema: "Visão", p: "Como evitam alerta duplicado?", r: "A falta precisa ser confirmada em várias análises e durar 3 segundos. Depois, no máximo um alerta por câmera e tipo a cada 30 segundos. No celular, avisos da mesma câmera usam a mesma marca e um substitui o outro." },
  { tema: "Visão", p: "O que acontece se a câmera cair?", r: "O serviço marca offline, grava no log e tenta reconectar, esperando de 2 até 30 segundos. Se estava online, avisa técnicos por push e gestores e supervisores do setor. Há limite de um aviso a cada 10 minutos por câmera." },
  { tema: "Visão", p: "A IA erra? Como lidam com isso?", r: "Sim: o modelo foi treinado com poucas fotos (cerca de 30). Reduzimos erros com limiar por classe, filtros de formato e posição e suavização no tempo. O supervisor pode marcar falso positivo, e o próximo passo é retreinar com mais fotos." },
  { tema: "Visão", p: "Por que o YOLO não roda em todos os quadros?", r: "Rodamos a cada 3 quadros para caber no processador do notebook. Os outros repetem as últimas caixas. Assim o vídeo segue fluido com custo menor." },
  { tema: "Celular", p: "Por que PWA em vez de aplicativo nativo?", r: "Usamos o mesmo site para PC, Android e iPhone, sem loja de aplicativos. Ele pode ser instalado e receber push. No iPhone é preciso adicionar à Tela de Início (iOS 16.4 ou mais novo)." },
  { tema: "Celular", p: "Para que serve o ngrok?", r: "Instalar o app e receber push exigem https. O ngrok cria um túnel com endereço https até o nosso PC. É uma solução de demonstração; em produção usaríamos um servidor com domínio e certificado." },
  { tema: "Privacidade", p: "Que dados pessoais saem do sistema?", r: "A notificação leva setor, câmera, EPI, gravidade e hora, sem foto nem nome. A IA dos relatórios recebe só números somados e as observações digitadas. Fotos e segredos ficam fora do Git." },
  { tema: "Robustez", p: "E se a IA do relatório ficar fora do ar?", r: "O relatório sai do mesmo jeito, com um resumo automático feito dos mesmos dados e o aviso “Resumo gerado sem IA”. Isso vale para falta de chave, de internet ou resposta vazia." },
  { tema: "Honestidade", p: "O que ainda é simulado ou limitado?", r: "O envio por e-mail (relatório e comunicado de câmera) é simulado. O bloqueio de tentativas fica na memória e zera ao reiniciar. O modelo precisa de mais fotos para ficar confiável." },
  { tema: "Qualidade", p: "Como testam sem câmera nem MySQL?", r: "Os testes usam um banco SQLite na memória, um vídeo curto gerado na hora e um detector falso. Assim conferimos regras, permissões e notificações em qualquer computador." }
];

window.GLOSSARIO = [
  { t: "MVC", d: "Model, View, Controller: separar dados, telas e quem coordena os dois." },
  { t: "Model", d: "Classe que descreve uma tabela do banco: a ficha de cadastro." },
  { t: "View", d: "A tela que a pessoa vê." },
  { t: "Controller", d: "Quem recebe o pedido, decide o que fazer e escolhe a resposta." },
  { t: "DAO", d: "Data Access Object: a classe que busca e grava no banco." },
  { t: "ORM", d: "Tradutor entre classes Python e tabelas do banco (aqui, SQLAlchemy)." },
  { t: "Flask", d: "Biblioteca Python que recebe pedidos da web e responde." },
  { t: "Rota", d: "Um endereço do sistema ligado a uma função: a porta da recepção." },
  { t: "Blueprint", d: "Grupo de rotas do Flask sobre o mesmo assunto." },
  { t: "Decorador", d: "O @nome em cima de uma função: acrescenta uma regra antes dela, como uma catraca." },
  { t: "GET e POST", d: "GET pede para ver; POST envia dados para mudar algo." },
  { t: "Cookie", d: "Bilhete que o navegador guarda e devolve a cada pedido." },
  { t: "HttpOnly", d: "Marca que impede o JavaScript da página de ler o cookie." },
  { t: "JWT", d: "Crachá digital assinado pelo servidor, com quem você é e o seu cargo." },
  { t: "CSRF", d: "Golpe em que outro site faz seu navegador enviar um pedido sem você querer." },
  { t: "XSS", d: "Golpe que tenta fazer a página executar código escrito pelo atacante." },
  { t: "SQL injection", d: "Golpe que tenta transformar um texto digitado em comando do banco." },
  { t: "Hash", d: "Embaralhamento sem volta: dá para conferir, não para recuperar o original." },
  { t: "bcrypt", d: "Método de hash feito para senhas, lento de propósito." },
  { t: "Autenticação", d: "Responder “quem é você?”." },
  { t: "Autorização", d: "Responder “o que você pode fazer?”." },
  { t: "Jinja", d: "Sistema de modelos que preenche o HTML no servidor." },
  { t: "JSON", d: "Formato simples de texto para trocar dados entre navegador e servidor." },
  { t: "YOLO", d: "Modelo de IA que localiza objetos em uma imagem de uma só vez." },
  { t: "Confiança", d: "Número de 0 a 100% que diz o quanto o modelo acredita na detecção." },
  { t: "Falso positivo", d: "Alerta de algo que não aconteceu." },
  { t: "Dataset", d: "Conjunto de fotos rotuladas usado para treinar e avaliar o modelo." },
  { t: "FPS", d: "Quadros (fotos) por segundo de um vídeo." },
  { t: "MJPEG", d: "Vídeo enviado como uma sequência de fotos JPEG." },
  { t: "RTSP", d: "Protocolo comum de câmeras de rede para enviar vídeo." },
  { t: "Thread", d: "Linha de trabalho que roda ao mesmo tempo que as outras." },
  { t: "EPI", d: "Equipamento de Proteção Individual, como capacete e óculos." },
  { t: "NR-6", d: "Norma brasileira sobre Equipamentos de Proteção Individual." },
  { t: "PWA", d: "Site que pode ser instalado no celular como aplicativo." },
  { t: "Service worker", d: "Script do navegador que trabalha em segundo plano e recebe push." },
  { t: "Web Push", d: "Notificação enviada pelo servidor ao navegador, mesmo com o site fechado." },
  { t: "VAPID", d: "Par de chaves que identifica o servidor que envia o push." },
  { t: "https", d: "Conexão cifrada entre o navegador e o servidor." },
  { t: "Túnel (ngrok)", d: "Endereço público https que leva até um programa no seu computador." },
  { t: "Log", d: "Registro do que aconteceu, com data e hora." },
  { t: "Rate limit", d: "Limite de tentativas em um intervalo." },
  { t: "Menor privilégio", d: "Cada perfil acessa só o necessário para o seu trabalho." },
  { t: ".env", d: "Arquivo local com configurações secretas, fora do Git." },
  { t: "Git", d: "Programa que guarda o histórico de versões do projeto." },
  { t: "SQL", d: "Linguagem dos bancos de dados relacionais." },
  { t: "pytest", d: "Ferramenta que roda os testes automáticos." }
];
