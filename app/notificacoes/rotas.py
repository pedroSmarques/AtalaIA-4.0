"""
Rotas das notificacoes push. Todas exigem login (JWT) e, por serem POST, o token CSRF
(cabecalho X-CSRF-TOKEN no fetch).

Camada MVC: Controller (rotas).
"""

from urllib.parse import urlparse

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity

from app.auditoria import registrar_acao
from app.autenticacao.decoradores import TODOS_OS_PERFIS, perfil_requerido  # o tecnico recebe o aviso de camera offline
from src.dao.inscricao_push_dao import InscricaoPushDAO
from src.database import abrir_sessao

notificacoes_bp = Blueprint("notificacoes", __name__, url_prefix="/notificacoes")

# O servidor faz um POST para o endpoint que o navegador informou. Para nao virar uma porta
# para chamar qualquer endereco, so aceita os servicos de push dos navegadores.
SERVICOS_DE_PUSH = (
    "fcm.googleapis.com",  # Chrome, Edge e Android
    "android.googleapis.com",
    "push.apple.com",  # Safari / iPhone (web.push.apple.com)
    "push.services.mozilla.com",  # Firefox
    "notify.windows.com",  # Edge antigo no Windows
)


def endpoint_aceito(endpoint) -> bool:
    """True se o endereco de push e https de um servico de push conhecido."""
    if not isinstance(endpoint, str) or len(endpoint) > 500:
        return False
    url = urlparse(endpoint)
    host = (url.hostname or "").lower()
    return url.scheme == "https" and any(host == s or host.endswith("." + s) for s in SERVICOS_DE_PUSH)


def _erro(mensagem: str, status: int = 400):
    return jsonify({"ok": False, "erro": mensagem}), status


@notificacoes_bp.route("/push/inscrever", methods=["POST"])
@perfil_requerido(*TODOS_OS_PERFIS)
def inscrever():
    """Inscreve este aparelho para receber push. Recebe o JSON da inscricao do navegador."""
    dados = request.get_json(silent=True) or {}
    endpoint = dados.get("endpoint")
    chaves = dados.get("keys") or {}
    p256dh, auth = chaves.get("p256dh"), chaves.get("auth")
    if not endpoint_aceito(endpoint):
        return _erro("Endereço de notificação inválido.")
    if (
        not isinstance(p256dh, str)
        or not isinstance(auth, str)
        or not (0 < len(p256dh) <= 200)
        or not (0 < len(auth) <= 100)
    ):
        return _erro("Chaves de notificação inválidas.")

    id_usuario = int(get_jwt_identity())
    sessao = abrir_sessao()
    try:
        dao = InscricaoPushDAO(sessao)
        inscricao = dao.salvar(id_usuario, endpoint, p256dh, auth, request.headers.get("User-Agent"))
        id_inscricao, aparelhos = inscricao.id_inscricao, dao.contar_por_usuario(id_usuario)
    finally:
        sessao.close()
    registrar_acao(
        "PUSH_ATIVADO", "Notificacoes ativadas neste aparelho", tabela="InscricaoPush", id_registro=id_inscricao
    )
    return jsonify({"ok": True, "aparelhos": aparelhos}), 201


@notificacoes_bp.route("/push/cancelar", methods=["POST"])
@perfil_requerido(*TODOS_OS_PERFIS)
def cancelar():
    """Cancela o push deste aparelho. Recebe o endpoint em JSON."""
    endpoint = (request.get_json(silent=True) or {}).get("endpoint")
    if not isinstance(endpoint, str) or not endpoint:
        return _erro("Informe o aparelho.")
    id_usuario = int(get_jwt_identity())
    sessao = abrir_sessao()
    try:
        removida = InscricaoPushDAO(sessao).remover(id_usuario, endpoint)
    finally:
        sessao.close()
    if removida:
        registrar_acao("PUSH_DESATIVADO", "Notificacoes desativadas neste aparelho", tabela="InscricaoPush")
    return jsonify({"ok": True})
