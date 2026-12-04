"""
Telas do Gestor: painel, alertas, cameras, setores, relatorios e logs, com o cadastro de setores e
cameras. Templates em src/views/gestor/.

Camada MVC: Controller (rotas).
"""

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from app.auditoria import registrar_acao
from app.autenticacao.decoradores import perfil_requerido
from app.contexto import contexto_usuario as _contexto_usuario
from app.rotas.comum import buscar_incidente_ou_404
from app.setores import ler_setor_do_form, nome_livre, validar_nome
from app.validacao import limpar_texto
from app.visao.fonte import fonte_valida
from src.dao.camera_dao import CameraDAO
from src.dao.incidente_dao import IncidenteDAO
from src.dao.log_dao import LogDAO
from src.dao.setor_dao import SetorDAO
from src.dao.verificacao_epi_dao import VerificacaoEpiDAO
from src.database import abrir_sessao
from src.models import (
    CargoEnum,
    NivelRiscoEnum,
    StatusCameraEnum,
)

gestor_bp = Blueprint("gestor", __name__, url_prefix="/gestor")


@gestor_bp.route("/")
@gestor_bp.route("")
@perfil_requerido("Gestor")
def inicio():
    """Painel do gestor: cameras, alertas de hoje, em aberto e conformidade."""
    ctx = _contexto_usuario()
    sessao = abrir_sessao()
    try:
        cam_dao = CameraDAO(sessao)
        inc_dao = IncidenteDAO(sessao)

        todas_cameras = cam_dao.listar_todas()
        cameras_ativas = sum(1 for c in todas_cameras if c.status == StatusCameraEnum.ativa)
        cameras_total = len(todas_cameras)

        incidentes_abertos = inc_dao.contar_abertos()  # pendentes + em atendimento
        incidentes_hoje = inc_dao.contar_hoje()
        incidentes_recentes = inc_dao.listar_recentes(limite=5)

        ctx.update(
            {
                "cameras_ativas": cameras_ativas,
                "cameras_total": cameras_total,
                "incidentes_hoje": incidentes_hoje,
                "incidentes_abertos": incidentes_abertos,
                "incidentes_recentes": incidentes_recentes,
                "conformidade_pct": VerificacaoEpiDAO(sessao).conformidade(),  # None ate a camera conferir alguem hoje
            }
        )
    finally:
        sessao.close()
    return render_template("gestor/inicio.html", **ctx)


@gestor_bp.route("/alertas")
@perfil_requerido("Gestor")
def alertas():
    """Lista de todos os incidentes."""
    ctx = _contexto_usuario()
    sessao = abrir_sessao()
    try:
        inc_dao = IncidenteDAO(sessao)
        lista_incidentes = inc_dao.listar_todos()
        ctx["incidentes"] = lista_incidentes
    finally:
        sessao.close()
    return render_template("gestor/alertas.html", **ctx)


@gestor_bp.route("/alertas/<int:id_incidente>")
@perfil_requerido("Gestor")
def detalhe_alerta(id_incidente: int):
    """Detalhe de um incidente (404 se nao existe)."""
    ctx = _contexto_usuario()
    ctx["incidente"] = buscar_incidente_ou_404(id_incidente)
    return render_template("gestor/detalhe_alerta.html", **ctx)


@gestor_bp.route("/cameras")
@perfil_requerido("Gestor")
def cameras():
    """Central de cameras com contadores por status e o cadastro."""
    ctx = _contexto_usuario()
    sessao = abrir_sessao()
    try:
        cam_dao = CameraDAO(sessao)
        lista = cam_dao.listar_todas()
        ativas = sum(1 for c in lista if c.status == StatusCameraEnum.ativa)
        inativas = sum(1 for c in lista if c.status == StatusCameraEnum.inativa)
        manutencao = sum(1 for c in lista if c.status.value == "manutenção")
        ctx.update(
            {
                "cameras": lista,
                "cameras_ativas": ativas,
                "cameras_inativas": inativas,
                "cameras_manutencao": manutencao,
                "setores": SetorDAO(sessao).listar_todos(),
            }
        )
    finally:
        sessao.close()
    return render_template("gestor/cameras.html", **ctx)


@gestor_bp.route("/setores")
@perfil_requerido("Gestor")
def setores():
    """Lista de setores com o cadastro."""
    ctx = _contexto_usuario()
    sessao = abrir_sessao()
    try:
        dao = SetorDAO(sessao)
        ctx["setores"] = dao.listar_todos()
    finally:
        sessao.close()
    return render_template("gestor/setores.html", **ctx)


@gestor_bp.route("/relatorios")
@perfil_requerido("Gestor")
def relatorios():
    """Tela de relatorios (o PDF e gerado pelo modal, em app/relatorios/)."""
    ctx = _contexto_usuario()
    return render_template("gestor/relatorios.html", **ctx)


@gestor_bp.route("/logs")
@perfil_requerido("Gestor")
def logs():
    """Ultimos 100 registros de auditoria."""
    ctx = _contexto_usuario()
    sessao = abrir_sessao()
    try:
        dao = LogDAO(sessao)
        ctx["logs"] = dao.listar_ultimos_logs(limite=100)
    finally:
        sessao.close()
    return render_template("gestor/logs.html", **ctx)


# =====================================================================
# Cadastros: usuarios, setores e cameras (POST -> grava -> redireciona com aviso)
# =====================================================================


def _voltar(endpoint: str):
    return redirect(url_for(endpoint))


def _erro(mensagem: str, endpoint: str):
    flash(mensagem, "erro")
    return _voltar(endpoint)


def _valor_enum(enum_cls, texto: str):
    """Converte o texto do formulario para o enum, ou None se nao existir."""
    try:
        return enum_cls(texto)
    except ValueError:
        return None


# ---------- Usuarios ----------
# Contas de gestor e supervisor sao geridas so pelo Tecnico de TI (app/rotas/tecnico.py).

# ---------- Setores ----------


def _ler_setor():
    nome, erro_nome = validar_nome(request.form.get("nome_setor"))
    descricao = (request.form.get("descricao") or "").strip() or None
    nivel = _valor_enum(NivelRiscoEnum, request.form.get("nivel_risco", ""))
    if erro_nome:
        return None, erro_nome
    if nivel is None:
        return None, "Escolha o nível de risco."
    if descricao and len(descricao) > 1000:
        return None, "A descrição pode ter no máximo 1000 caracteres."
    return (nome, nivel, descricao), None


@gestor_bp.route("/setores", methods=["POST"])
@perfil_requerido("Gestor")
def criar_setor():
    """Cadastra um setor (nome nao pode repetir outro). Volta para a lista com o aviso."""
    dados, erro = _ler_setor()
    if erro:
        return _erro(erro, "gestor.setores")
    nome, nivel, descricao = dados
    sessao = abrir_sessao()
    try:
        _, erro = nome_livre(sessao, nome)  # nao repete outro setor (ignora acento e maiuscula)
        if erro:
            return _erro(erro, "gestor.setores")
        novo = SetorDAO(sessao).criar(nome, nivel, descricao)
        id_novo = novo.id_setor
    finally:
        sessao.close()
    registrar_acao("SETOR_CRIADO", nome, tabela="Setor", id_registro=id_novo)
    flash(f"Setor {nome} criado.", "sucesso")
    return _voltar("gestor.setores")


@gestor_bp.route("/setores/<int:id_setor>/editar", methods=["POST"])
@perfil_requerido("Gestor")
def editar_setor(id_setor: int):
    """Edita um setor existente. Volta para a lista com o aviso."""
    dados, erro = _ler_setor()
    if erro:
        return _erro(erro, "gestor.setores")
    nome, nivel, descricao = dados
    sessao = abrir_sessao()
    try:
        if SetorDAO(sessao).buscar_por_id(id_setor) is None:
            abort(404)
        _, erro = nome_livre(sessao, nome, ignorar_id=id_setor)
        if erro:
            return _erro(erro, "gestor.setores")
        if not SetorDAO(sessao).atualizar(id_setor, nome, nivel, descricao):
            abort(404)
    finally:
        sessao.close()
    registrar_acao("SETOR_EDITADO", nome, tabela="Setor", id_registro=id_setor)
    flash("Setor atualizado.", "sucesso")
    return _voltar("gestor.setores")


# ---------- Cameras ----------


def ler_dados_da_camera(form, completo: bool = True):
    """
    Valida os campos de camera. completo=True inclui o codigo (gestor; o setor e lido a parte,
    em app/setores.py, porque pode criar um setor novo); completo=False so URL, FPS e status
    (tecnico). Devolve (dict, erro).
    """
    url = (form.get("url_rtsp_stream") or "").strip()
    status = _valor_enum(StatusCameraEnum, form.get("status", ""))
    try:
        fps = int(form.get("fps_operacao", ""))
    except ValueError:
        fps = 0
    if not url or len(url) > 512 or not fonte_valida(url):
        return None, (
            "Informe a fonte da câmera: uma URL (rtsp://, http://...), "
            "o número da webcam (0, 1) ou um arquivo de vídeo (.mp4, .avi)."
        )
    if not 1 <= fps <= 60:
        return None, "O FPS deve ser um número entre 1 e 60."
    if status is None:
        return None, "Escolha o status da câmera."
    dados = {"url_rtsp_stream": url, "fps_operacao": fps, "status": status}
    if completo:
        codigo = limpar_texto(form.get("codigo_identificador"))
        if not codigo or len(codigo) > 50:
            return None, "Informe o código da câmera (até 50 caracteres)."
        dados["codigo_identificador"] = codigo
    return dados, None


@gestor_bp.route("/cameras", methods=["POST"])
@perfil_requerido("Gestor")
def criar_camera():
    """Cadastra uma camera (aceita setor novo pelo 'Outro (digitar)'). Volta para a central."""
    dados, erro = ler_dados_da_camera(request.form)
    if erro:
        return _erro(erro, "gestor.cameras")
    sessao = abrir_sessao()
    try:
        # setor existente ou "Outro (digitar)": o novo so grava junto com a camera (o erro desfaz)
        dados["fk_Setor_id_setor"], erro, _ = ler_setor_do_form(sessao, request.form, CargoEnum.Gestor)
        if erro:
            return _erro(erro, "gestor.cameras")
        if CameraDAO(sessao).buscar_por_codigo(dados["codigo_identificador"]):
            return _erro("Já existe uma câmera com este código.", "gestor.cameras")
        nova = CameraDAO(sessao).criar(
            dados["codigo_identificador"],
            dados["url_rtsp_stream"],
            dados["status"],
            dados["fps_operacao"],
            dados["fk_Setor_id_setor"],
        )
        id_nova = nova.id_camera
    finally:
        sessao.close()
    registrar_acao("CAMERA_CRIADA", dados["codigo_identificador"], tabela="Camera", id_registro=id_nova)
    flash(f"Câmera {dados['codigo_identificador']} criada.", "sucesso")
    return _voltar("gestor.cameras")


@gestor_bp.route("/cameras/<int:id_camera>/editar", methods=["POST"])
@perfil_requerido("Gestor")
def editar_camera(id_camera: int):
    """Edita uma camera existente. Volta para a central com o aviso."""
    dados, erro = ler_dados_da_camera(request.form)
    if erro:
        return _erro(erro, "gestor.cameras")
    sessao = abrir_sessao()
    try:
        dao = CameraDAO(sessao)
        if not dao.buscar_por_id(id_camera):
            abort(404)
        dados["fk_Setor_id_setor"], erro, _ = ler_setor_do_form(sessao, request.form, CargoEnum.Gestor)
        if erro:
            return _erro(erro, "gestor.cameras")
        outra = dao.buscar_por_codigo(dados["codigo_identificador"])
        if outra and outra.id_camera != id_camera:
            return _erro("Já existe uma câmera com este código.", "gestor.cameras")
        dao.atualizar(id_camera, **dados)
    finally:
        sessao.close()
    registrar_acao("CAMERA_EDITADA", dados["codigo_identificador"], tabela="Camera", id_registro=id_camera)
    flash("Câmera atualizada.", "sucesso")
    return _voltar("gestor.cameras")
