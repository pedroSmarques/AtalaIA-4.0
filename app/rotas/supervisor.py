"""
Telas do Supervisor: painel, alertas (atender, resolver, falso positivo), cameras (so leitura) e
relatorio. Templates em src/views/supervisor/.

Camada MVC: Controller (rotas).
"""

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_jwt_extended import get_jwt_identity

from app.auditoria import registrar_acao
from app.autenticacao.decoradores import perfil_requerido
from app.contexto import contexto_usuario as _contexto_usuario
from app.rotas.comum import buscar_incidente_ou_404
from src.dao.camera_dao import CameraDAO
from src.dao.incidente_dao import IncidenteDAO
from src.database import abrir_sessao
from src.models import StatusAtendimentoEnum, StatusCameraEnum

supervisor_bp = Blueprint("supervisor", __name__, url_prefix="/supervisor")


@supervisor_bp.route("/")
@supervisor_bp.route("")
@perfil_requerido("Supervisor")
def dashboard():
    """Painel do supervisor: cameras ativas, alertas de hoje, pendentes e conformidade."""
    ctx = _contexto_usuario()
    sessao = abrir_sessao()
    try:
        cam_dao = CameraDAO(sessao)
        inc_dao = IncidenteDAO(sessao)

        todas_cameras = cam_dao.listar_todas()
        cameras_ativas = sum(1 for c in todas_cameras if c.status == StatusCameraEnum.ativa)

        pendentes = inc_dao.listar_pendentes()
        em_atendimento = inc_dao.listar_por_status(StatusAtendimentoEnum.em_atendimento)
        resolvidos_hoje = inc_dao.contar_resolvidos_hoje()

        ctx.update(
            {
                "cameras_ativas": cameras_ativas,
                "cameras_total": len(todas_cameras),
                "incidentes_pendentes": pendentes,
                "incidentes_pendentes_count": len(pendentes),
                "incidentes_em_atendimento": len(em_atendimento),
                "incidentes_resolvidos_hoje": resolvidos_hoje,
            }
        )
    finally:
        sessao.close()
    return render_template("supervisor/dashboard.html", **ctx)


@supervisor_bp.route("/alertas")
@perfil_requerido("Supervisor")
def alertas():
    """Lista de incidentes com o total de pendentes."""
    ctx = _contexto_usuario()
    sessao = abrir_sessao()
    try:
        inc_dao = IncidenteDAO(sessao)
        lista = inc_dao.listar_todos()
        pendentes_count = sum(1 for i in lista if i.status_atendimento == StatusAtendimentoEnum.pendente)
        ctx.update(
            {
                "incidentes": lista,
                "incidentes_pendentes_count": pendentes_count,
            }
        )
    finally:
        sessao.close()
    return render_template("supervisor/alertas.html", **ctx)


@supervisor_bp.route("/alertas/<int:id_incidente>")
@perfil_requerido("Supervisor")
def detalhe(id_incidente: int):
    """Detalhe de um incidente, com o formulario de atendimento (404 se nao existe)."""
    ctx = _contexto_usuario()
    ctx["incidente"] = buscar_incidente_ou_404(id_incidente)
    return render_template("supervisor/detalhe.html", **ctx)


@supervisor_bp.route("/cameras")
@perfil_requerido("Supervisor")
def cameras():
    """Cameras em modo leitura."""
    ctx = _contexto_usuario()
    sessao = abrir_sessao()
    try:
        cam_dao = CameraDAO(sessao)
        lista = cam_dao.listar_todas()
        ctx.update(
            {
                "cameras": lista,
                "cameras_ativas": sum(1 for c in lista if c.status == StatusCameraEnum.ativa),
                "cameras_total": len(lista),
            }
        )
    finally:
        sessao.close()
    return render_template("supervisor/cameras.html", **ctx)


@supervisor_bp.route("/relatorio-ia")
@perfil_requerido("Supervisor")
def relatorio_ia():
    """Tela do relatorio de incidentes (sem os simulados)."""
    ctx = _contexto_usuario()
    sessao = abrir_sessao()
    try:
        inc_dao = IncidenteDAO(sessao)
        ctx["incidentes"] = [i for i in inc_dao.listar_todos() if not i.simulado]  # resumo oficial
    finally:
        sessao.close()
    return render_template("supervisor/relatorio_ia.html", **ctx)


# Do que cada status pode ir (nao reabre incidente ja encerrado)
_TRANSICOES = {
    StatusAtendimentoEnum.pendente: {
        StatusAtendimentoEnum.em_atendimento,
        StatusAtendimentoEnum.resolvido,
        StatusAtendimentoEnum.falso_positivo,
    },
    StatusAtendimentoEnum.em_atendimento: {
        StatusAtendimentoEnum.resolvido,
        StatusAtendimentoEnum.falso_positivo,
    },
}


@supervisor_bp.route("/alertas/<int:id_incidente>/atendimento", methods=["POST"])
@perfil_requerido("Supervisor")
def atender(id_incidente: int):
    """
    Muda o status do atendimento do incidente (em atendimento, resolvido, falso positivo).
    Recebe status e observacao do formulario; volta para o detalhe.
    """
    try:
        novo = StatusAtendimentoEnum(request.form.get("status", ""))
    except ValueError:
        abort(400)
    observacao = (request.form.get("observacao") or "").strip() or None
    if observacao and len(observacao) > 1000:
        flash("A observação pode ter no máximo 1000 caracteres.", "erro")
        return redirect(url_for("supervisor.detalhe", id_incidente=id_incidente))

    sessao = abrir_sessao()
    try:
        dao = IncidenteDAO(sessao)
        incidente = dao.buscar_por_id(id_incidente)
        if not incidente:
            abort(404)
        if novo not in _TRANSICOES.get(incidente.status_atendimento, set()):
            flash("Este incidente não pode mudar para esse status.", "erro")
            return redirect(url_for("supervisor.detalhe", id_incidente=id_incidente))
        dao.atualizar_atendimento(id_incidente, novo, int(get_jwt_identity()), observacao)
    finally:
        sessao.close()
    registrar_acao(
        "INCIDENTE_ATENDIDO", f"#A-{id_incidente} -> {novo.value}", tabela="Incidente", id_registro=id_incidente
    )
    flash(f"Incidente #A-{id_incidente}: {novo.value}.", "sucesso")
    if novo == StatusAtendimentoEnum.em_atendimento:
        return redirect(url_for("supervisor.detalhe", id_incidente=id_incidente))  # ainda falta encerrar
    return redirect(url_for("supervisor.alertas"))
