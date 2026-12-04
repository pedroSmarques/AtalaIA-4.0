"""
Rotas da simulacao: so gestor e tecnico, com login (JWT) e token CSRF (sao POST).
Quem simulou ou limpou fica nos logs do sistema (usuario, IP e horario).

Camada MVC: Controller (rotas).
"""

from flask import Blueprint, current_app, flash, jsonify, redirect, request, url_for
from flask_jwt_extended import get_jwt_identity

from app.auditoria import registrar_acao
from app.autenticacao.decoradores import perfil_requerido
from app.simulacao import servico
from app.visao.config import PASTA_INCIDENTES

simulacao_bp = Blueprint("simulacao", __name__, url_prefix="/simulacao")

QUEM_SIMULA = ("Gestor", "Tecnico")


def _pasta() -> str:
    return current_app.config.get("PASTA_INCIDENTES", PASTA_INCIDENTES)  # os testes usam pasta temporaria


@simulacao_bp.route("/incidente", methods=["POST"])
@perfil_requerido(*QUEM_SIMULA)
def simular():
    """Cria um incidente simulado (camera, EPI e gravidade do formulario). Devolve JSON."""
    espera = servico.segundos_de_espera(int(get_jwt_identity()))
    if espera:
        return jsonify({"ok": False, "mensagem": f"Aguarde {espera} s para simular de novo."}), 429
    try:
        id_incidente, descricao = servico.simular(
            request.form.get("camera", type=int),
            request.form.get("epi", ""),
            request.form.get("gravidade", ""),
            gerenciador=current_app.extensions.get("cameras"),
            pasta=_pasta(),
        )
    except ValueError as erro:
        return jsonify({"ok": False, "mensagem": str(erro)}), 400
    registrar_acao("SIMULACAO_INCIDENTE", descricao, tabela="Incidente", id_registro=id_incidente)
    return jsonify({"ok": True, "id": id_incidente, "mensagem": "Incidente criado."}), 201


@simulacao_bp.route("/limpar", methods=["POST"])
@perfil_requerido(*QUEM_SIMULA)
def limpar():
    """Apaga todos os incidentes simulados e volta para Meu perfil."""
    total = servico.limpar_simulacoes(_pasta())
    registrar_acao("SIMULACOES_LIMPAS", f"{total} incidente(s) simulado(s) removido(s)", tabela="Incidente")
    flash(
        f"{total} simulação(ões) removida(s)." if total else "Não há simulações para remover.",
        "sucesso" if total else "aviso",
    )
    return redirect(url_for("perfil.meu_perfil"))
