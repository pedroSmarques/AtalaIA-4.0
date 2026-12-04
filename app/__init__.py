"""
Fabrica do app Flask (criar_app): registra blueprints, extensoes, filtros de template e handlers
de erro. E o que o run.py e os testes chamam para montar o sistema.

Camada MVC: Controller (rotas).
"""

import os
from flask import Flask, g, request
from flask_jwt_extended import JWTManager, set_access_cookies, get_csrf_token
from app.acesso import aplicar_acesso
from app.config import Config
from src.database import inicializar_banco, garantir_colunas_novas

jwt = JWTManager()


def criar_app(config_class=Config):
    """Monta o app Flask. Recebe a classe de configuracao (os testes passam a deles) e devolve o app pronto."""
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    app = Flask(
        __name__,
        template_folder=os.path.join(raiz, "src", "views"),
        static_folder=os.path.join(raiz, "static"),
    )
    app.config.from_object(config_class)

    # http na rede local ou https pelo tunel: protocolo e cookies decididos a cada requisicao
    aplicar_acesso(app)

    # Inicializa o banco de dados
    inicializar_banco(app.config["DATABASE_URL"])
    try:
        garantir_colunas_novas()  # bancos antigos ganham as colunas novas sozinhos
        from app.setores import semear_setores_padrao

        semear_setores_padrao()  # setores industriais comuns (nao duplica ao rodar de novo)
    except Exception:
        pass  # banco fora do ar: o erro aparece na primeira consulta

    # Inicializa extensoes
    jwt.init_app(app)

    # Registra Blueprints
    from app.autenticacao.rotas import autenticacao_bp
    from app.rotas.gestor import gestor_bp
    from app.rotas.supervisor import supervisor_bp
    from app.rotas.tecnico import tecnico_bp
    from app.perfil.rotas import perfil_bp
    from app.relatorios.rotas import relatorios_bp
    from app.visao.rotas import visao_bp
    from app.pwa import pwa_bp
    from app.notificacoes.rotas import notificacoes_bp
    from app.manutencao.rotas import avisos_bp
    from app.simulacao.rotas import simulacao_bp

    app.register_blueprint(autenticacao_bp)
    app.register_blueprint(gestor_bp)
    app.register_blueprint(supervisor_bp)
    app.register_blueprint(tecnico_bp)
    app.register_blueprint(perfil_bp)
    app.register_blueprint(relatorios_bp)
    app.register_blueprint(visao_bp)
    app.register_blueprint(pwa_bp)
    app.register_blueprint(notificacoes_bp)
    app.register_blueprint(avisos_bp)
    app.register_blueprint(simulacao_bp)

    # Logs de seguranca (SQLi/XSS em parametros e formularios) e avisos de camera com problema
    from app.seguranca import registrar_seguranca
    from app.manutencao import registrar_manutencao

    registrar_seguranca(app)
    registrar_manutencao(app)

    # Notificacoes push: chaves VAPID e envio ao surgir incidente / camera offline
    from app.notificacoes import registrar_notificacoes
    from app.notificacoes import push

    registrar_notificacoes(app)
    app.jinja_env.globals["push_configurado"] = push.configurado
    app.jinja_env.globals["push_chave_publica"] = push.chave_publica

    # Filtros de template para avatares
    from app.contexto import iniciais_do_nome, url_da_foto, rotulo_do_cargo

    app.jinja_env.filters["iniciais"] = iniciais_do_nome
    app.jinja_env.filters["url_foto"] = url_da_foto
    app.jinja_env.filters["rotulo_cargo"] = rotulo_do_cargo

    # Modal "Simular incidente" (perfil do gestor e do tecnico)
    from app.simulacao.servico import opcoes_do_formulario

    app.jinja_env.globals["opcoes_simulacao"] = opcoes_do_formulario

    # Modal de relatorio: quais tipos o cargo pode gerar e o periodo inicial dos campos
    from app.relatorios.servico import tipos_do_perfil, periodo_padrao

    app.jinja_env.globals["tipos_relatorio"] = tipos_do_perfil
    app.jinja_env.globals["periodo_padrao_relatorio"] = periodo_padrao

    # Rota raiz -> redireciona para login
    @app.route("/")
    def raiz():
        """Endereco raiz: manda para a tela de login."""
        from flask import redirect, url_for

        return redirect(url_for("autenticacao.login"))

    # Registra handlers de erro
    from app.erros import registrar_handlers_erro

    registrar_handlers_erro(app)

    # Injeta o token CSRF do cookie nos templates para uso em formularios POST
    @app.context_processor
    def injetar_csrf():
        """Entrega o token CSRF aos templates (campo oculto dos formularios POST)."""
        # Se o token de acesso foi renovado nesta requisicao, o CSRF valido e o do token novo
        novo = getattr(g, "_novo_token_acesso", None)
        if novo:
            return {"csrf_token": get_csrf_token(novo)}
        return {"csrf_token": request.cookies.get("csrf_access_token", "")}

    # Aplica novo token de acesso na resposta quando o decorator o tiver renovado
    @app.after_request
    def aplicar_novo_token(resposta):
        """Grava o token renovado no cookie e impede cache das telas autenticadas."""
        novo = getattr(g, "_novo_token_acesso", None)
        if novo:
            set_access_cookies(resposta, novo)
        # Telas autenticadas nunca ficam em cache: o botao "voltar" depois do logout
        # nao pode reabrir o painel a partir do cache do navegador.
        if request.blueprint in (
            "gestor",
            "supervisor",
            "tecnico",
            "autenticacao",
            "perfil",
            "relatorios",
            "visao",
            "notificacoes",
            "avisos",
            "simulacao",
        ):
            resposta.headers["Cache-Control"] = "no-store, max-age=0"
            resposta.headers["Pragma"] = "no-cache"
        return resposta

    return app
