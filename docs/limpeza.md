# Limpeza do projeto (branch `limpeza-projeto`)

Objetivo: tirar o que não é usado e deixar o código mais fácil de ler, **sem mudar o comportamento**.
Só os itens **CERTEZA** foram removidos. **PROVÁVEL** e **DUVIDOSO** ficam aqui para o grupo decidir.

Ferramentas: `vulture` (código Python sem uso), `ruff` (imports sem uso e formatação), `jscpd` (trechos repetidos),
hash MD5 (arquivos idênticos) e busca por texto (`render_template`, `url_for`, caminhos em HTML/CSS/JS, `.bat`,
`.env.example`, docs). Não foram tocados: `.env`, `.git`, `.venv`, banco, pesos do modelo (`.pt`), datasets,
`runs/`, uploads e `guia-atalaia/`.

Como cada grupo foi conferido: `pytest` completo + o `run.py` de verdade (MySQL) abrindo login, painel, câmeras,
alertas, relatórios, logs e perfil dos 3 perfis (gestor, supervisor e técnico), além do CSS/JS principal,
do manifesto e do `sw.js`.

## Lista de proteção (citados na docs, README, .bat, .env.example, manifest, sw.js ou configuração)

`iniciar.bat`, `iniciar-celular.bat`, `resetar-usuarios.bat`, `run.py`, `criar_usuarios_teste.py`,
`requirements.txt`, `.env.example`, `scripts/gerar_chaves_vapid.py`, `scripts/configurar_ia.py`,
`scripts/tunel_ngrok.py`, `visao_computacional/` (`config_deteccao.yaml`, `testar_camera.py`, `treinar.py`,
`avaliar_modelo.py`, `coletar_dataset.py`, `runs/detect/train/weights/best.pt`, `yolov8n.pt`),
`app/visao/*` (epi, filtros, suavizacao, eventos), `app/notificacoes/push.py`, `app/relatorios/rotas.py`,
`app/seguranca/*`, `src/models/evento_seguranca.py`, `src/dao/evento_seguranca_dao.py`,
`src/migrations/AtalaIA.sql`, `static/pwa/sw.js`, `static/img/pwa/*` (manifesto e sw.js),
`static/img/logo-atalaia.svg`, `static/css/*`, `static/js/*`, `static/uploads/`,
`docs/arquivo/autenticacao-e-autorizacao.md` (citado por `autenticacao.md` e `autorizacao.md`),
`tests/test_notificacoes_push.py`, `tests/test_simulacao.py`.

## Achados

| Item | Tipo | Classificação | Motivo | Ação |
|---|---|---|---|---|
| `__pycache__/` (raiz, app, src, scripts, tests, visao_computacional) | sobra | CERTEZA | cache do Python, recriado sozinho, já no `.gitignore` | apagado do disco (não estava no git) |
| `.pytest_cache/` | sobra | CERTEZA | cache do pytest, recriado sozinho | apagado do disco (não estava no git) |
| `src/controllers/` | pasta vazia | CERTEZA | vazia e fora do git; o projeto usa `app/rotas/` como controllers | apagada do disco |
| `src/views/gestor/img/sino.html` + `sino_files/` (43 arquivos, 1,4 MB) | página salva do site Flaticon | CERTEZA | página da web baixada pelo navegador (com scripts de anúncio); nenhum template, CSS ou JS aponta para ela; o sino da tela é SVG em `base.html` | removido |
| `src/views/gestor/estilo.css` | CSS vazio | CERTEZA | arquivo de 0 bytes, sem referência; e fica na pasta de templates (o Flask não serve CSS dali) | removido |
| `src/views/login/index.html` | template antigo | CERTEZA | nenhum `render_template` usa; a tela de login é `src/views/login.html` | removido |
| `src/views/login/login.css` | CSS antigo duplicado | CERTEZA | cópia antiga de `static/css/login.css` (jscpd: 480 linhas iguais), aponta para uma imagem que não existe (`views/assets/...`), nenhum template carrega | removido |
| `src/views/supervisor/alertas.css` e `alertas.js` | CSS/JS sem uso | CERTEZA | ninguém referencia; ficam na pasta de templates, que o Flask não serve como arquivo estático | removidos |
| `src/factory/conexao.py` | script de teste de conexão | CERTEZA | usa `mysql.connector`, que nem está no `requirements.txt`; nada importa; o banco é aberto por `src/database.py` | removido |
| imports sem uso: `flask.g` (`app/autenticacao/rotas.py`), `StatusAtendimentoEnum` e `date` (`app/rotas/gestor.py`) | código morto | CERTEZA | ruff F401 e busca por texto: o nome não aparece no arquivo | removidos |
| imports sem uso nos testes (`pytest`, `decode_token`, `bcrypt`, `StatusContaEnum`, `datetime`, `inicializar_banco`) | código morto | CERTEZA | ruff F401 | removidos |
| `app/database.py` | reexporta `src/database.py` | PROVÁVEL | só `src/models/setor.py` e `usuario.py` importam dele; dá para trocar esses 2 imports para `src.database` e apagar | mantido (grupo decide) |
| `criar_usuario_tecnico.py` | script de terminal | DUVIDOSO | não aparece na docs nem nos `.bat`, mas é uma ferramenta útil (cria técnico com senha invisível) | mantido; sugestão: citar no README |
| `scripts/gerar_icones_pwa.py` | script de uso único | DUVIDOSO | já gerou os ícones de `static/img/pwa/`, mas serve para gerar de novo se o logo mudar | mantido |
| métodos de DAO sem chamada: `CameraDAO.listar_por_setor/atualizar_status/deletar`, `UsuarioDAO.atualizar_status/deletar`, `TipoInfracaoDAO.deletar`, `HistoricoContaDAO.listar_do_usuario`, `InscricaoPushDAO.listar_por_usuario`, `NotificacaoPushDAO.listar_por_usuario` | código sem uso | PROVÁVEL | vulture: nenhuma chamada; mas fazem parte do CRUD de cada DAO (padrão da `docs/dao.md`) | mantidos |
| `ICONE` em `app/notificacoes/push.py`, `COR_DESTAQUE` em `app/pwa.py` | constantes sem uso | PROVÁVEL | o ícone de fato vem do `sw.js`; a cor não entra no manifesto | mantidas |
| `f"..."` sem variável em `run.py` (2 linhas) | estilo | PROVÁVEL | inofensivo; corrigir muda a árvore de sintaxe (regra da etapa 6) | mantido |
| rotas, handlers de erro, configs do Flask e colunas/enums dos models apontados pelo vulture | falso positivo | — | usados pelo Flask (decorators), pelo SQLAlchemy ou pelo banco | mantidos |
| `docs/autenticacao.md` | doc desatualizada | — | descreve login com `session[...]` e `app.py`; hoje é JWT em cookie (`docs/como-funciona-o-login.md` está certa) | só relatado |
| `docs/classes.md` e `docs/dao.md` | doc desatualizada | — | importam `from src.factory.database import Base`, que não existe; o certo é `src.database` | só relatado |
| `docs/notificacoes-web-push.md` (nota final do iPhone) | doc desatualizada | — | diz que o endereço do túnel muda a cada vez; hoje é fixo (ngrok, `docs/acesso-celular.md`) | só relatado |
| README, seção "Estrutura de pastas" | doc incompleta | — | não lista `manutencao/`, `seguranca/`, `simulacao/`, `scripts/`; a árvore completa está em `docs/estrutura.md` | só relatado |

## Código repetido

| Trecho | Classificação | Ação |
|---|---|---|
| `TODOS_OS_PERFIS = ("Gestor", "Supervisor", "Tecnico")` em 3 arquivos (`notificacoes/rotas.py`, `perfil/rotas.py`, `relatorios/rotas.py`) | simples | unificado em `app/autenticacao/decoradores.py` (o nome continua o mesmo nos 3 arquivos) |
| detalhe do incidente igual no gestor e no supervisor (`gestor.detalhe_alerta` e `supervisor.detalhe`: busca, 404 se não existe) | simples | unificado em `buscar_incidente_ou_404()` (`app/rotas/comum.py`), com teste |
| validação do pedido de relatório repetida 3 vezes em `app/relatorios/rotas.py` (try/except igual) | simples | unificada em `_validar_pedido()`, coberta pelos testes de relatório |
| `_voltar()`/`_erro()` em `app/rotas/gestor.py` e `app/rotas/tecnico.py` | simples, mas 2 linhas cada e assinaturas diferentes | só relatado |
| `desativar_usuario` e `reativar_usuario` (`app/rotas/tecnico.py`) | média (mensagens e regras diferentes) | só relatado |
| telas de erro `401/403/404/500.html` quase iguais | média (Jinja) | só relatado: dá para ter um `erros/base_erro.html` |
| `login.html` e `login/primeiro_acesso.html` (54 linhas iguais de cabeçalho/estrutura) | média (Jinja) | só relatado |
| `gestor/alertas.html` × `supervisor/alertas.html`, `gestor/detalhe_alerta.html` × `supervisor/detalhe.html`, `gestor/cameras.html` × `supervisor/cameras.html`, `gestor/inicio.html` × `supervisor/dashboard.html` | complexa (permissões e botões diferentes por perfil) | só relatado: candidato a componentes em `componentes/` |
| funções de apoio repetidas em `tests/test_relatorios.py` e `tests/test_relatorios_ia.py` | simples (testes) | só relatado: dá para mover para `conftest.py` |

## Formatação e comentários

- **Python** (`ruff format` + `ruff check --fix` só com ordem de imports e espaços): 109 arquivos. A árvore de sintaxe
  de cada arquivo foi comparada antes e depois; em 3 arquivos (`app/__init__.py`, `criar_usuarios_teste.py`,
  `criar_usuario_tecnico.py`) a ordem dos imports mudaria a árvore, então lá só a formatação foi aplicada e o
  `pyproject.toml` deixa a ordem como está.
- **JS e CSS** (`prettier`, 2 espaços, aspas simples): 17 arquivos, árvore de sintaxe igual (no CSS, só zeros: `.5` → `0.5`, `0.10` → `0.1`).
- **Templates Jinja**: já estavam sem tabs, sem espaços sobrando e com recuo consistente; não foram reformatados.
- **Comentários**: todo arquivo `.py`, template, JS e CSS diz o que é e a camada do MVC; models, DAOs e rotas ganharam
  docstring. Conferido que o código sem docstrings ficou igual e que o HTML gerado das 26 telas testadas é idêntico.
  Não havia código comentado sem uso nem menções a IA/prompt (a "IA" que aparece é o recurso de relatório com Gemini).

## Resultado

- **Removidos:** 49 arquivos do git (43 da página salva do Flaticon) e as pastas `src/views/gestor/img/`,
  `src/factory/`, `src/controllers/` (vazia), todos os `__pycache__/` e `.pytest_cache/`.
- **Linhas eliminadas:** 15.643 em arquivos removidos (14.462 eram a página salva; 1.180 de código/CSS/JS do
  projeto) + 9 imports sem uso.
- **Duplicações unificadas:** 3 (lista de cargos, detalhe do incidente, validação do relatório), com 5 testes novos.
- **Para o grupo decidir:** 6 itens PROVÁVEL/DUVIDOSO, 4 docs desatualizadas e 6 duplicações maiores (tabelas acima).
- **Testes:** 281 passando (276 antes + 5 novos). Depois de cada grupo, o `run.py` com o MySQL real abriu todas as
  telas dos 3 perfis com status 200.
