"""Avisos de camera (defeito/queda) para o toast das telas de gestor e supervisor.

Camada MVC: Controller (rotas).
"""

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity

from app.autenticacao.decoradores import perfil_requerido
from app.manutencao.servico import avisos_depois
from src.dao.usuario_dao import UsuarioDAO
from src.database import abrir_sessao

avisos_bp = Blueprint("avisos", __name__, url_prefix="/avisos")


@avisos_bp.route("/cameras")
@perfil_requerido("Gestor", "Supervisor")
def cameras():
    """Avisos de camera com defeito/queda depois do id `depois`, so dos setores do usuario. Devolve JSON."""
    depois = request.args.get("depois", type=int)
    sessao = abrir_sessao()
    try:
        ids_setores = UsuarioDAO(sessao).ids_setores(int(get_jwt_identity()))
        ultimo, novos = avisos_depois(sessao, depois, ids_setores)
    finally:
        sessao.close()
    resposta = jsonify({"ultimo_id": ultimo, "novos": novos})
    resposta.headers["Cache-Control"] = "no-store"
    return resposta
