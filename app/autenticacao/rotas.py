"""
Rotas de login, logout, renovacao do token e primeiro acesso (troca da senha provisoria).

Camada MVC: Controller (rotas).
"""

import bcrypt
from flask import (
    Blueprint,
    flash,
    make_response,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    get_jwt,
    get_jwt_identity,
    set_access_cookies,
    set_refresh_cookies,
    unset_jwt_cookies,
    verify_jwt_in_request,
)

from app.autenticacao.decoradores import claims_da_conta, conferir_conta, perfil_requerido
from app.autenticacao.servico import (
    autenticar_usuario,
    contar_tentativas,
    limpar_tentativas,
    registrar_falha,
    verificar_bloqueio,
)
from app.seguranca.eventos import LOGIN_FALHO_A_PARTIR, registrar_evento

autenticacao_bp = Blueprint("autenticacao", __name__)

# Rota de destino apos login por cargo
_DESTINO_POR_CARGO = {
    "Gestor": "gestor.inicio",
    "Supervisor": "supervisor.dashboard",
    "Tecnico": "tecnico.dashboard",
}


def proxima_segura(valor: str | None) -> str | None:
    """
    Tela para onde voltar depois do login (ex.: incidente aberto pela notificacao).
    So aceita caminho interno ("/gestor/alertas/5"): nada de outro site ("//x.com", "https://...").
    """
    if not valor or not valor.startswith("/") or valor.startswith("//") or "\\" in valor:
        return None
    return valor


@autenticacao_bp.route("/login", methods=["GET", "POST"])
def login():
    """
    Tela de login (GET) e entrada (POST com e-mail e senha). Devolve o redirecionamento para o
    painel do cargo, ou a tela de novo com a mensagem de erro.
    """
    proxima = proxima_segura(request.values.get("proxima"))

    # Se ja tem token valido, redireciona direto para o dashboard (ou para a tela pedida)
    try:
        verify_jwt_in_request(locations=["cookies"], optional=True)
        claims = get_jwt()
        if claims and claims.get("cargo") in _DESTINO_POR_CARGO:
            return redirect(proxima or url_for(_DESTINO_POR_CARGO[claims["cargo"]]))
    except Exception:
        pass

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha_hash", "")
        ip = request.remote_addr or "desconhecido"

        if verificar_bloqueio(ip):
            registrar_evento("RATE_LIMIT", trecho=f"login bloqueado; e-mail tentado: {email}")
            flash("Muitas tentativas. Aguarde alguns minutos.", "erro")
            return render_template("login.html"), 429

        usuario = autenticar_usuario(email, senha)

        if not usuario:
            registrar_falha(ip)
            falhas = contar_tentativas(ip)
            if falhas >= LOGIN_FALHO_A_PARTIR:
                registrar_evento("LOGIN_FALHO_REPETIDO", trecho=f"{falhas} falhas em 5 min; e-mail tentado: {email}")
            flash("E-mail ou senha incorretos.", "erro")
            return render_template("login.html"), 401

        limpar_tentativas(ip)

        identidade = str(usuario.id_usuario)
        claims_extras = claims_da_conta(usuario)

        token_acesso = create_access_token(identity=identidade, additional_claims=claims_extras)
        token_renovacao = create_refresh_token(identity=identidade, additional_claims=claims_extras)

        destino = _DESTINO_POR_CARGO.get(usuario.cargo.value, "autenticacao.login")
        if usuario.troca_senha_obrigatoria:  # senha provisoria: troca antes de usar o sistema
            resposta = make_response(redirect(url_for("autenticacao.primeiro_acesso")))
        else:
            resposta = make_response(redirect(proxima or url_for(destino)))
        set_access_cookies(resposta, token_acesso)
        set_refresh_cookies(resposta, token_renovacao)

        primeiro_nome = usuario.nome.split()[0]
        flash(f"Bem-vindo, {primeiro_nome}. Acesso autorizado.", "sucesso")
        return resposta

    return render_template("login.html")


@autenticacao_bp.route("/logout", methods=["POST"])
def logout():
    """
    Encerra a sessao: apaga os cookies de acesso e de renovacao e volta ao login.
    Nao exige token valido: quem esta com a sessao vencida tambem precisa conseguir sair.
    (Sair a forca so desconecta a pessoa, nao da acesso a nada.)
    """
    resposta = make_response(redirect(url_for("autenticacao.login")))
    unset_jwt_cookies(resposta)
    flash("Você saiu do sistema", "sucesso")
    return resposta


@autenticacao_bp.route("/token/renovar", methods=["POST"])
def renovar_token():
    """Usa o refresh token para gerar um novo token de acesso."""
    try:
        verify_jwt_in_request(locations=["cookies"], refresh=True)
        claims = get_jwt()
        identidade = get_jwt_identity()
        if conferir_conta(claims) == "revogada":  # conta desativada: nao renova
            raise PermissionError("sessao revogada")

        novo_token = create_access_token(
            identity=identidade,
            additional_claims={"cargo": claims.get("cargo"), "sv": claims.get("sv", 0)},
        )
        # Volta para a pagina anterior ou para o login
        pagina_anterior = request.form.get("proxima") or request.referrer or url_for("autenticacao.login")
        resposta = make_response(redirect(pagina_anterior))
        set_access_cookies(resposta, novo_token)
        return resposta
    except Exception:
        resposta = make_response(redirect(url_for("autenticacao.login")))
        unset_jwt_cookies(resposta)
        flash("Sua sessao expirou. Faca login novamente.", "aviso")
        return resposta


@autenticacao_bp.route("/primeiro-acesso", methods=["GET", "POST"])
@perfil_requerido("Gestor", "Supervisor", "Tecnico")
def primeiro_acesso():
    """Troca obrigatoria da senha provisoria (conta criada pelo tecnico)."""
    from app.auditoria import registrar_acao
    from app.validacao import erro_de_senha
    from src.dao.usuario_dao import UsuarioDAO
    from src.database import abrir_sessao

    id_usuario = int(get_jwt_identity())
    cargo = get_jwt().get("cargo", "")
    sessao = abrir_sessao()
    try:
        dao = UsuarioDAO(sessao)
        usuario = dao.buscar_por_id(id_usuario)
        if not usuario.troca_senha_obrigatoria:
            return redirect(url_for(_DESTINO_POR_CARGO.get(cargo, "autenticacao.login")))
        nome = usuario.nome.split()[0]
        erros = {}
        if request.method == "POST":
            nova = request.form.get("nova_senha", "")
            confirmacao = request.form.get("confirmar_senha", "")
            mensagem = erro_de_senha(nova)
            hash_atual = usuario.senha_hash.encode("utf-8")
            if mensagem:
                erros["nova_senha"] = mensagem
            elif bcrypt.checkpw(nova.encode("utf-8"), hash_atual):
                erros["nova_senha"] = "Escolha uma senha diferente da provisória."
            elif nova != confirmacao:
                erros["confirmar_senha"] = "A confirmação não é igual à nova senha."
            if not erros:
                novo_hash = bcrypt.hashpw(nova.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
                dao.atualizar_senha(id_usuario, novo_hash)
                dao.definir_troca_obrigatoria(id_usuario, False)
                registrar_acao(
                    "SENHA_DEFINIDA",
                    "Senha provisoria trocada no primeiro acesso",
                    tabela="Usuarios",
                    id_registro=id_usuario,
                )
                flash("Senha definida. Bem-vindo ao ATALAIA.", "sucesso")
                return redirect(url_for(_DESTINO_POR_CARGO.get(cargo, "autenticacao.login")))
    finally:
        sessao.close()
    status = 400 if erros else 200
    return render_template("login/primeiro_acesso.html", primeiro_nome=nome, erros=erros), status
