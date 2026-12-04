"""
Tecnico de TI: administrador da plataforma.
Gerencia contas de gestor/supervisor, acompanha os logs de seguranca e faz a manutencao das cameras.
Nao ve alertas, incidentes nem fotos de infracoes (menor privilegio).

Camada MVC: Controller (rotas).
"""

import re
from datetime import date, datetime, timedelta

import bcrypt
from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_jwt_extended import get_jwt_identity

from app.auditoria import registrar_acao
from app.autenticacao.decoradores import perfil_requerido
from app.contexto import contexto_usuario as _contexto_usuario
from app.manutencao.pdf import gerar_pdf_comunicado
from app.manutencao.servico import avisar_problema
from app.rotas.gestor import ler_dados_da_camera
from app.seguranca.eventos import TIPOS as TIPOS_DE_EVENTO
from app.setores import ler_setores_do_form
from app.validacao import cpf_valido_formato, email_valido, erro_de_senha, limpar_texto
from src.dao.camera_dao import CameraDAO
from src.dao.configuracao_dao import ConfiguracaoDAO
from src.dao.evento_seguranca_dao import EventoSegurancaDAO
from src.dao.historico_conta_dao import HistoricoContaDAO
from src.dao.setor_dao import SetorDAO
from src.dao.usuario_dao import UsuarioDAO
from src.database import abrir_sessao
from src.models import CargoEnum, GravidadeEventoEnum, Log, StatusCameraEnum, StatusContaEnum

tecnico_bp = Blueprint("tecnico", __name__, url_prefix="/tecnico")

# O tecnico gerencia so estas contas (as de tecnico ficam fora da tela)
CARGOS_GERENCIADOS = (CargoEnum.Gestor, CargoEnum.Supervisor)
ROTULO_STATUS_CAMERA = {"ativa": "Ativa", "inativa": "Inativa", "manutenção": "Em manutenção", "defeito": "Com defeito"}
STATUS_COM_DESCRICAO = (StatusCameraEnum.manutencao, StatusCameraEnum.defeito)
_RE_IP = re.compile(r"^[0-9A-Fa-f:.]{1,100}$")


def _voltar(endpoint: str, **valores):
    return redirect(url_for(endpoint, **valores))


def _erro(mensagem: str, endpoint: str):
    flash(mensagem, "erro")
    return _voltar(endpoint)


def _situacoes_ao_vivo() -> dict:
    """{id_camera: situacao do servico} (online/offline, fps, ultimo quadro). Vazio sem servico de cameras."""
    gerenciador = current_app.extensions.get("cameras")
    if gerenciador is None:
        return {}
    return {int(i): s for i, s in gerenciador.situacao().items()}


# =====================================================================
# Dashboard
# =====================================================================


@tecnico_bp.route("/")
@tecnico_bp.route("")
@perfil_requerido("Tecnico")
def dashboard():
    """Painel do tecnico: cameras por status, situacao ao vivo e resumo de seguranca."""
    ctx = _contexto_usuario()
    sessao = abrir_sessao()
    try:
        cameras = CameraDAO(sessao).listar_todas()
        ao_vivo = _situacoes_ao_vivo()
        por_status = {s.value: 0 for s in StatusCameraEnum}
        for c in cameras:
            por_status[c.status.value] += 1
        ativas = [c for c in cameras if c.status == StatusCameraEnum.ativa]
        online = sum(1 for c in ativas if ao_vivo.get(c.id_camera, {}).get("status") == "online")
        ctx.update(
            {
                "contas": UsuarioDAO(sessao).contar_por_status(),
                "cameras": cameras,
                "cameras_total": len(cameras),
                "cameras_por_status": por_status,
                "cameras_online": online,
                "cameras_offline": len(ativas) - online,
                "servico_cameras": bool(current_app.extensions.get("cameras")),
                "seguranca_24h": EventoSegurancaDAO(sessao).ultimas_24h(),
                "rotulo_evento": {t: r for t, (_, r) in TIPOS_DE_EVENTO.items()},
                "rotulo_status_camera": ROTULO_STATUS_CAMERA,
            }
        )
    finally:
        sessao.close()
    return render_template("tecnico/dashboard.html", **ctx)


# =====================================================================
# Gestao de usuarios (so o tecnico): cadastrar, editar, desativar e reativar
# =====================================================================


def _cargo_gerenciado(texto: str):
    try:
        cargo = CargoEnum(texto)
    except ValueError:
        return None
    return cargo if cargo in CARGOS_GERENCIADOS else None


def _conta_gerenciada(dao: UsuarioDAO, id_usuario: int):
    """A conta alvo existe e e de gestor/supervisor (o tecnico nao mexe em conta de tecnico)."""
    usuario = dao.buscar_por_id(id_usuario)
    if usuario is None:
        abort(404)
    if usuario.cargo not in CARGOS_GERENCIADOS:
        abort(403)
    return usuario


@tecnico_bp.route("/usuarios")
@perfil_requerido("Tecnico")
def usuarios():
    """Contas de gestores e supervisores, com o historico de desativacoes."""
    ctx = _contexto_usuario()
    sessao = abrir_sessao()
    try:
        lista = UsuarioDAO(sessao).listar_por_cargos(list(CARGOS_GERENCIADOS))
        ctx.update(
            {
                "usuarios": lista,
                "setores_do_usuario": {u.id_usuario: [s.id_setor for s in u.setores] for u in lista},
                "nomes_setores_do_usuario": {u.id_usuario: [s.nome_setor for s in u.setores] for u in lista},
                "setores": SetorDAO(sessao).listar_todos(),
                "historico": HistoricoContaDAO(sessao).listar_recentes(limite=15),
            }
        )
    finally:
        sessao.close()
    return render_template("tecnico/usuarios.html", **ctx)


@tecnico_bp.route("/usuarios", methods=["POST"])
@perfil_requerido("Tecnico")
def criar_usuario():
    """Cria uma conta com senha provisoria (a pessoa troca no primeiro acesso)."""
    nome = limpar_texto(request.form.get("nome"))
    email = (request.form.get("email") or "").strip().lower()
    cpf = (request.form.get("cpf") or "").strip()
    cargo = _cargo_gerenciado(request.form.get("cargo", ""))
    senha = request.form.get("senha", "")

    if not nome or len(nome) > 100:
        return _erro("Informe o nome completo (até 100 caracteres).", "tecnico.usuarios")
    if not email_valido(email):
        return _erro("Informe um e-mail válido, como nome@empresa.com.", "tecnico.usuarios")
    if not cpf_valido_formato(cpf):
        return _erro("Informe o CPF completo: 000.000.000-00.", "tecnico.usuarios")
    if cargo is None:
        return _erro("Escolha o cargo: Gestor ou Supervisor.", "tecnico.usuarios")
    mensagem = erro_de_senha(senha)
    if mensagem:
        return _erro(mensagem, "tecnico.usuarios")

    sessao = abrir_sessao()
    try:
        dao = UsuarioDAO(sessao)
        if dao.buscar_por_email(email):
            return _erro("Já existe um usuário com este e-mail.", "tecnico.usuarios")
        if dao.buscar_por_cpf(cpf):
            return _erro("Já existe um usuário com este CPF.", "tecnico.usuarios")
        ids_setores, erro_setor, _ = ler_setores_do_form(sessao, request.form, CargoEnum.Tecnico)
        if erro_setor:
            return _erro(erro_setor, "tecnico.usuarios")
        senha_hash = bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        novo = dao.criar(cpf, nome, email, senha_hash, cargo, StatusContaEnum.ativo)
        id_novo = novo.id_usuario
        dao.definir_troca_obrigatoria(id_novo, True)  # senha provisoria: troca no primeiro acesso
        dao.definir_setores(id_novo, ids_setores)
    finally:
        sessao.close()
    registrar_acao(
        "USUARIO_CRIADO", f"{email} ({cargo.value}), senha provisoria", tabela="Usuarios", id_registro=id_novo
    )
    flash(f"Conta de {nome} criada. A senha provisória deve ser trocada no primeiro acesso.", "sucesso")
    return _voltar("tecnico.usuarios")


@tecnico_bp.route("/usuarios/<int:id_usuario>/editar", methods=["POST"])
@perfil_requerido("Tecnico")
def editar_usuario(id_usuario: int):
    """Edita nome, e-mail, cargo e setores de uma conta."""
    nome = limpar_texto(request.form.get("nome"))
    email = (request.form.get("email") or "").strip().lower()
    cargo = _cargo_gerenciado(request.form.get("cargo", ""))
    if not nome or len(nome) > 100:
        return _erro("Informe o nome completo (até 100 caracteres).", "tecnico.usuarios")
    if not email_valido(email):
        return _erro("Informe um e-mail válido, como nome@empresa.com.", "tecnico.usuarios")
    if cargo is None:
        return _erro("Escolha o cargo: Gestor ou Supervisor.", "tecnico.usuarios")

    sessao = abrir_sessao()
    try:
        dao = UsuarioDAO(sessao)
        atual = _conta_gerenciada(dao, id_usuario)
        outro = dao.buscar_por_email(email)
        if outro and outro.id_usuario != id_usuario:
            return _erro("Já existe um usuário com este e-mail.", "tecnico.usuarios")
        ids_setores, erro_setor, _ = ler_setores_do_form(sessao, request.form, CargoEnum.Tecnico)
        if erro_setor:
            return _erro(erro_setor, "tecnico.usuarios")
        # o status nao muda aqui: desativar/reativar tem tela propria (motivo + quem pediu)
        dao.atualizar(id_usuario, nome, email, cargo, atual.status_conta)
        dao.definir_setores(id_usuario, ids_setores)
    finally:
        sessao.close()
    registrar_acao("USUARIO_EDITADO", f"{email} ({cargo.value})", tabela="Usuarios", id_registro=id_usuario)
    flash("Usuário atualizado.", "sucesso")
    return _voltar("tecnico.usuarios")


def _motivo_e_solicitante():
    motivo = " ".join((request.form.get("motivo") or "").split())
    solicitado_por = limpar_texto(request.form.get("solicitado_por"))
    if not motivo or len(motivo) > 500:
        return None, "Informe o motivo (até 500 caracteres)."
    if not solicitado_por or len(solicitado_por) > 150:
        return None, "Informe quem solicitou: nome e cargo (até 150 caracteres)."
    return (motivo, solicitado_por), None


@tecnico_bp.route("/usuarios/<int:id_usuario>/desativar", methods=["POST"])
@perfil_requerido("Tecnico")
def desativar_usuario(id_usuario: int):
    """Conta inativa (nunca apagada). As sessoes abertas caem na hora: a versao da sessao sobe."""
    dados, erro = _motivo_e_solicitante()
    if erro:
        return _erro(erro, "tecnico.usuarios")
    motivo, solicitado_por = dados
    sessao = abrir_sessao()
    try:
        dao = UsuarioDAO(sessao)
        alvo = _conta_gerenciada(dao, id_usuario)
        if alvo.status_conta == StatusContaEnum.inativo:
            return _erro(f"A conta de {alvo.nome} já está desativada.", "tecnico.usuarios")
        nome = alvo.nome
        dao.mudar_situacao(id_usuario, ativo=False)
        HistoricoContaDAO(sessao).registrar(id_usuario, "desativada", motivo, solicitado_por, int(get_jwt_identity()))
    finally:
        sessao.close()
    registrar_acao(
        "USUARIO_DESATIVADO",
        f"{nome}; motivo: {motivo}; solicitado por: {solicitado_por}"[:1000],
        tabela="Usuarios",
        id_registro=id_usuario,
    )
    flash(f"Conta de {nome} desativada. As sessões abertas foram encerradas.", "sucesso")
    return _voltar("tecnico.usuarios")


@tecnico_bp.route("/usuarios/<int:id_usuario>/reativar", methods=["POST"])
@perfil_requerido("Tecnico")
def reativar_usuario(id_usuario: int):
    """Reativa uma conta desativada (pede motivo e quem solicitou)."""
    dados, erro = _motivo_e_solicitante()
    if erro:
        return _erro(erro, "tecnico.usuarios")
    motivo, solicitado_por = dados
    sessao = abrir_sessao()
    try:
        dao = UsuarioDAO(sessao)
        alvo = _conta_gerenciada(dao, id_usuario)
        if alvo.status_conta == StatusContaEnum.ativo:
            return _erro(f"A conta de {alvo.nome} já está ativa.", "tecnico.usuarios")
        nome = alvo.nome
        dao.mudar_situacao(id_usuario, ativo=True)
        HistoricoContaDAO(sessao).registrar(id_usuario, "reativada", motivo, solicitado_por, int(get_jwt_identity()))
    finally:
        sessao.close()
    registrar_acao(
        "USUARIO_REATIVADO",
        f"{nome}; motivo: {motivo}; solicitado por: {solicitado_por}"[:1000],
        tabela="Usuarios",
        id_registro=id_usuario,
    )
    flash(f"Conta de {nome} reativada.", "sucesso")
    return _voltar("tecnico.usuarios")


# =====================================================================
# Cameras: manutencao
# =====================================================================


@tecnico_bp.route("/cameras")
@perfil_requerido("Tecnico")
def cameras():
    """Manutencao de cameras: situacao ao vivo, status e comunicado do problema."""
    ctx = _contexto_usuario()
    sessao = abrir_sessao()
    try:
        config = ConfiguracaoDAO(sessao)
        ctx.update(
            {
                "cameras": CameraDAO(sessao).listar_todas(),
                "ao_vivo": _situacoes_ao_vivo(),
                "servico_cameras": bool(current_app.extensions.get("cameras")),
                "rotulo_status_camera": ROTULO_STATUS_CAMERA,
                "email_responsavel": config.obter("email_responsavel_ti"),
                "cargo_responsavel": config.obter("cargo_responsavel_ti"),
            }
        )
    finally:
        sessao.close()
    return render_template("tecnico/cameras.html", **ctx)


@tecnico_bp.route("/cameras/<int:id_camera>/editar", methods=["POST"])
@perfil_requerido("Tecnico")
def editar_camera(id_camera: int):
    """O tecnico ajusta fonte, FPS e situacao (ativa, inativa, em manutencao, com defeito + descricao)."""
    dados, erro = ler_dados_da_camera(request.form, completo=False)
    if erro:
        return _erro(erro, "tecnico.cameras")
    descricao = " ".join((request.form.get("descricao_status") or "").split())
    if len(descricao) > 500:
        return _erro("A descrição pode ter no máximo 500 caracteres.", "tecnico.cameras")
    if dados["status"] in STATUS_COM_DESCRICAO and not descricao:
        return _erro("Descreva o problema ao marcar a câmera em manutenção ou com defeito.", "tecnico.cameras")
    if dados["status"] not in STATUS_COM_DESCRICAO:
        descricao = ""

    sessao = abrir_sessao()
    try:
        dao = CameraDAO(sessao)
        camera = dao.buscar_por_id(id_camera)
        if not camera:
            abort(404)
        anterior = camera.status
        dados["descricao_status"] = descricao or None
        if dados["status"] != anterior:
            dados["status_desde"] = datetime.now()
        camera = dao.atualizar(id_camera, **dados)
        codigo = camera.codigo_identificador
    finally:
        sessao.close()

    novo = dados["status"]
    registrar_acao("CAMERA_EDITADA", f"{codigo} (ajuste tecnico: {novo.value})", tabela="Camera", id_registro=id_camera)
    if novo == StatusCameraEnum.defeito and anterior != StatusCameraEnum.defeito:
        avisar_problema(
            id_camera,
            "defeito",
            descricao,
            ip=request.remote_addr or "desconhecido",
            id_usuario=int(get_jwt_identity()),
        )
        flash(f"Câmera {codigo} marcada com defeito. Gestores e supervisores do setor foram avisados.", "sucesso")
    elif novo == StatusCameraEnum.manutencao and anterior != novo:
        registrar_acao("CAMERA_MANUTENCAO", f"{codigo}: {descricao}"[:500], tabela="Camera", id_registro=id_camera)
        flash(f"Câmera {codigo} em manutenção.", "sucesso")
    else:
        flash(f"Câmera {codigo} atualizada.", "sucesso")
    return _voltar("tecnico.cameras")


def _dados_do_comunicado(sessao, id_camera: int) -> dict:
    camera = CameraDAO(sessao).buscar_por_id(id_camera)
    if camera is None:
        abort(404)
    config = ConfiguracaoDAO(sessao)
    tecnico = UsuarioDAO(sessao).buscar_por_id(int(get_jwt_identity()))
    vivo = _situacoes_ao_vivo().get(id_camera)
    if vivo:
        conexao = {"online": "Online", "offline": "Offline", "conectando": "Conectando"}.get(
            vivo["status"], vivo["status"]
        )
        fps = f"{vivo['fps']:.1f} de {camera.fps_operacao} configurados"
        ultimo = vivo.get("ultimo_quadro")
        ultimo = datetime.fromisoformat(ultimo).strftime("%d/%m/%Y %H:%M:%S") if ultimo else "nenhum"
    else:
        conexao, fps, ultimo = (
            "Sem serviço de vídeo ligado para esta câmera",
            f"- (config.: {camera.fps_operacao})",
            "-",
        )
    return {
        "codigo": camera.codigo_identificador,
        "setor": camera.setor.nome_setor if camera.setor else "-",
        "status": ROTULO_STATUS_CAMERA.get(camera.status.value, camera.status.value),
        "descricao": camera.descricao_status or (vivo or {}).get("mensagem") or "",
        "desde": camera.status_desde.strftime("%d/%m/%Y %H:%M") if camera.status_desde else "-",
        "conexao": conexao,
        "fps": fps,
        "ultimo_quadro": ultimo,
        "tecnico": tecnico.nome if tecnico else "-",
        "destinatario": config.obter("email_responsavel_ti"),
        "cargo_destinatario": config.obter("cargo_responsavel_ti"),
        "gerado_em": datetime.now(),
    }


@tecnico_bp.route("/cameras/<int:id_camera>/comunicado.pdf")
@perfil_requerido("Tecnico")
def comunicado_pdf(id_camera: int):
    """PDF de uma pagina com o problema da camera, para enviar ao responsavel."""
    sessao = abrir_sessao()
    try:
        dados = _dados_do_comunicado(sessao, id_camera)
    finally:
        sessao.close()
    nome = re.sub(r"[^A-Za-z0-9_-]", "_", dados["codigo"])
    return Response(
        gerar_pdf_comunicado(dados),
        mimetype="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="comunicado_{nome}.pdf"'},
    )


@tecnico_bp.route("/cameras/<int:id_camera>/comunicar", methods=["POST"])
@perfil_requerido("Tecnico")
def comunicar_responsavel(id_camera: int):
    """
    ENVIO SIMULADO: gera o PDF do problema e registra o envio ao e-mail do cargo superior
    (Configuracoes), mas NAO manda e-mail de verdade. Para o envio real, troque o bloco marcado.
    """
    sessao = abrir_sessao()
    try:
        dados = _dados_do_comunicado(sessao, id_camera)
    finally:
        sessao.close()
    conteudo = gerar_pdf_comunicado(dados)
    # ---- envio real de e-mail entra aqui (anexar `conteudo`) ----
    _ = conteudo
    # -------------------------------------------------------------
    registrar_acao(
        "COMUNICADO_SIMULADO",
        f"{dados['codigo']}: PDF ({len(conteudo)} bytes) para {dados['destinatario']} (simulado)",
        tabela="Camera",
        id_registro=id_camera,
    )
    flash(
        f"Comunicado da câmera {dados['codigo']} enviado para {dados['cargo_destinatario']} "
        f"({dados['destinatario']}). Envio simulado: nenhum e-mail real saiu.",
        "sucesso",
    )
    return _voltar("tecnico.cameras")


# =====================================================================
# Logs de seguranca
# =====================================================================


def _ler_data(texto: str | None) -> date | None:
    try:
        return date.fromisoformat(texto) if texto else None
    except ValueError:
        return None


def _filtros_de_seguranca() -> tuple[dict, dict]:
    """(filtros para o DAO, valores para devolver ao formulario). Valor invalido e ignorado."""
    tipo = request.args.get("tipo") or ""
    gravidade = request.args.get("gravidade") or ""
    ip = (request.args.get("ip") or "").strip()
    de, ate = _ler_data(request.args.get("de")), _ler_data(request.args.get("ate"))
    filtros = {}
    if tipo in TIPOS_DE_EVENTO:
        filtros["tipo"] = tipo
    try:
        filtros["gravidade"] = GravidadeEventoEnum(gravidade) if gravidade else None
    except ValueError:
        filtros["gravidade"] = None
    if ip and _RE_IP.match(ip):
        filtros["ip"] = ip
    if de:
        filtros["de"] = datetime.combine(de, datetime.min.time())
    if ate:
        filtros["ate"] = datetime.combine(ate + timedelta(days=1), datetime.min.time())  # dia inteiro
    valores = {
        "tipo": filtros.get("tipo", ""),
        "gravidade": filtros["gravidade"].value if filtros.get("gravidade") else "",
        "ip": filtros.get("ip", ""),
        "de": de.isoformat() if de else "",
        "ate": ate.isoformat() if ate else "",
    }
    return {k: v for k, v in filtros.items() if v}, valores


@tecnico_bp.route("/logs")
@perfil_requerido("Tecnico")
def logs():
    """Logs de seguranca com filtros (tipo, gravidade, IP, periodo)."""
    ctx = _contexto_usuario()
    filtros, valores = _filtros_de_seguranca()
    sessao = abrir_sessao()
    try:
        dao = EventoSegurancaDAO(sessao)
        ctx.update(
            {
                "eventos": dao.listar(limite=200, **filtros),
                "total": dao.contar(**filtros),
                "por_tipo": dao.contar_por_tipo(**filtros),
                "por_gravidade": dao.contar_por_gravidade(**filtros),
                "ips": dao.ips_mais_frequentes(limite=5, **filtros),
                "filtros": valores,
                "tipos": TIPOS_DE_EVENTO,
                "gravidades": [g.value for g in GravidadeEventoEnum],
                "limite_ip": ConfiguracaoDAO(sessao).obter_int("alerta_ip_limite"),
            }
        )
    finally:
        sessao.close()
    return render_template("tecnico/logs.html", **ctx)


@tecnico_bp.route("/logs/<int:id_evento>")
@perfil_requerido("Tecnico")
def detalhe_evento(id_evento: int):
    """Detalhe de um evento de seguranca (404 se nao existe)."""
    ctx = _contexto_usuario()
    sessao = abrir_sessao()
    try:
        dao = EventoSegurancaDAO(sessao)
        evento = dao.buscar_por_id(id_evento)
        if evento is None:
            abort(404)
        ctx.update(
            {
                "evento": evento,
                "rotulo": TIPOS_DE_EVENTO.get(evento.tipo, (None, evento.tipo))[1],
                "do_mesmo_ip": dao.contar(ip=evento.ip_origem, de=datetime.now() - timedelta(hours=24)),
            }
        )
    finally:
        sessao.close()
    return render_template("tecnico/evento.html", **ctx)


@tecnico_bp.route("/auditoria")
@perfil_requerido("Tecnico")
def auditoria():
    """Acoes no sistema (cadastros, cameras, logins de servico). Registros de incidente ficam de fora."""
    ctx = _contexto_usuario()
    sessao = abrir_sessao()
    try:
        ctx["logs"] = (
            sessao.query(Log)
            .filter(~Log.acao_realizada.like("INCIDENTE%"))
            .order_by(Log.data_hora.desc(), Log.id_log.desc())
            .limit(150)
            .all()
        )
    finally:
        sessao.close()
    return render_template("tecnico/auditoria.html", **ctx)


# =====================================================================
# Configuracoes do sistema
# =====================================================================


@tecnico_bp.route("/configuracoes", methods=["GET", "POST"])
@perfil_requerido("Tecnico")
def configuracoes():
    """Ajustes do sistema (responsavel de TI, limite de alerta por IP). GET mostra, POST salva."""
    sessao = abrir_sessao()
    try:
        dao = ConfiguracaoDAO(sessao)
        if request.method == "POST":
            email = (request.form.get("email_responsavel_ti") or "").strip().lower()
            cargo = limpar_texto(request.form.get("cargo_responsavel_ti"))
            try:
                limite = int(request.form.get("alerta_ip_limite", ""))
            except ValueError:
                limite = 0
            if not email_valido(email):
                return _erro("Informe um e-mail válido para o responsável.", "tecnico.configuracoes")
            if not cargo or len(cargo) > 100:
                return _erro("Informe o cargo do responsável (até 100 caracteres).", "tecnico.configuracoes")
            if not 1 <= limite <= 1000:
                return _erro("O limite de eventos por IP deve ficar entre 1 e 1000.", "tecnico.configuracoes")
            dao.definir("email_responsavel_ti", email)
            dao.definir("cargo_responsavel_ti", cargo)
            dao.definir("alerta_ip_limite", str(limite))
            registrar_acao(
                "CONFIG_ALTERADA",
                f"responsavel={email} ({cargo}); alerta IP > {limite}/5min",
                tabela="ConfiguracaoSistema",
            )
            flash("Configurações salvas.", "sucesso")
            return _voltar("tecnico.configuracoes")
        valores = dao.todas()
    finally:
        sessao.close()
    ctx = _contexto_usuario()
    ctx["config"] = valores
    return render_template("tecnico/configuracoes.html", **ctx)
