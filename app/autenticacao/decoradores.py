"""
Protecao das rotas: confere o token JWT do cookie, a situacao da conta e o cargo antes de abrir
cada tela (decorador perfil_requerido).

Camada MVC: Controller (seguranca e acesso das rotas).
"""

from functools import wraps

from flask import abort, flash, g, make_response, redirect, request, url_for
from flask_jwt_extended import (
    create_access_token,
    get_jwt,
    get_jwt_identity,
    unset_jwt_cookies,
    verify_jwt_in_request,
)
from flask_jwt_extended.exceptions import CSRFError, NoAuthorizationError
from jwt.exceptions import ExpiredSignatureError

# Os tres cargos do sistema, para rotas que valem para todos (perfil, push, relatorios)
TODOS_OS_PERFIS = ("Gestor", "Supervisor", "Tecnico")

# Telas que abrem mesmo com a troca de senha pendente (a propria tela de troca)
_LIVRES_DA_TROCA = {"autenticacao.primeiro_acesso"}


def _ir_para_login():
    """
    Manda para o login lembrando a tela pedida (ex.: o incidente aberto por uma notificacao),
    para voltar a ela depois de entrar. So vale para GET: um POST nao pode ser repetido assim.
    """
    if request.method == "GET":
        destino = request.path + (f"?{request.query_string.decode()}" if request.query_string else "")
        return redirect(url_for("autenticacao.login", proxima=destino))
    return redirect(url_for("autenticacao.login"))


def claims_da_conta(usuario) -> dict:
    """Claims extras de todo token: cargo e versao da sessao (sobe quando a conta e desativada)."""
    return {"cargo": usuario.cargo.value, "sv": usuario.versao_sessao or 0}


def conferir_conta(claims) -> str:
    """
    Confere no banco, a cada requisicao, se o token ainda vale:
    'revogada' (conta inativa/bloqueada/apagada, cargo mudou ou sessao derrubada),
    'trocar_senha' (senha provisoria) ou 'ok'.
    """
    from src.dao.usuario_dao import UsuarioDAO
    from src.database import abrir_sessao
    from src.models import StatusContaEnum

    try:
        id_usuario = int(claims.get("sub"))
    except (TypeError, ValueError):
        return "revogada"
    sessao = abrir_sessao()
    try:
        usuario = UsuarioDAO(sessao).buscar_por_id(id_usuario)
        if (
            usuario is None
            or usuario.status_conta != StatusContaEnum.ativo
            or usuario.cargo.value != claims.get("cargo")
            or (usuario.versao_sessao or 0) != int(claims.get("sv", 0) or 0)
        ):
            return "revogada"
        return "trocar_senha" if usuario.troca_senha_obrigatoria else "ok"
    finally:
        sessao.close()


def derrubar_sessao():
    """Apaga os cookies e manda para o login (conta desativada ou sessao revogada)."""
    g._novo_token_acesso = None
    flash("Sua sessão foi encerrada. Entre novamente.", "aviso")
    resposta = make_response(redirect(url_for("autenticacao.login")))
    unset_jwt_cookies(resposta)
    return resposta


def perfil_requerido(*perfis):
    """
    Decorator que exige login e verifica o cargo do usuario.
    Uso: @perfil_requerido("Gestor") ou @perfil_requerido("Gestor", "Supervisor")
    Sem token valido -> redireciona para /login.
    Conta desativada / sessao derrubada -> apaga os cookies e vai para /login (na hora).
    Senha provisoria -> so abre a tela de troca de senha.
    Cargo errado -> HTTP 403.
    Token de acesso expirado -> tenta renovar com o refresh token.
    """

    def decorador(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            from app.seguranca.eventos import jwt_rejeitado, registrar_evento

            claims = None

            try:
                verify_jwt_in_request(locations=["cookies"])
                claims = get_jwt()
            except ExpiredSignatureError:
                # Tenta renovar o token de acesso usando o refresh token
                try:
                    verify_jwt_in_request(locations=["cookies"], refresh=True)
                    refresh_claims = get_jwt()
                    identidade = get_jwt_identity()
                    novo_token = create_access_token(
                        identity=identidade,
                        additional_claims={"cargo": refresh_claims.get("cargo"), "sv": refresh_claims.get("sv", 0)},
                    )
                    # Salva na requisicao para aplicar na resposta via after_request
                    g._novo_token_acesso = novo_token
                    claims = refresh_claims
                except NoAuthorizationError:
                    flash("Sua sessao expirou. Faca login novamente.", "aviso")
                    return _ir_para_login()
                except Exception as erro:
                    jwt_rejeitado(suspeito=not isinstance(erro, ExpiredSignatureError), motivo=type(erro).__name__)
                    flash("Sua sessao expirou. Faca login novamente.", "aviso")
                    return _ir_para_login()
            except CSRFError:
                # Token CSRF ausente ou invalido: recusa o POST (nao e falta de login)
                registrar_evento("CSRF_INVALIDO", trecho=f"{request.method} {request.path}")
                request.environ["atalaia.evento_403_registrado"] = True  # o handler de 403 nao conta de novo
                abort(403)
            except NoAuthorizationError:
                return _ir_para_login()  # sem cookie: so nao entrou ainda
            except Exception as erro:
                jwt_rejeitado(suspeito=True, motivo=type(erro).__name__)  # token adulterado ou malformado
                return _ir_para_login()

            situacao = conferir_conta(claims) if claims is not None else "revogada"
            if situacao == "revogada":
                registrar_evento("SESSAO_REVOGADA", trecho=f"usuario {claims.get('sub') if claims else '?'}")
                return derrubar_sessao()
            if situacao == "trocar_senha" and request.endpoint not in _LIVRES_DA_TROCA:
                return redirect(url_for("autenticacao.primeiro_acesso"))

            if claims.get("cargo") not in perfis:
                abort(403)

            return f(*args, **kwargs)

        return wrapper

    return decorador
