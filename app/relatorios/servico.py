"""
Relatorios: quais tipos existem, quem pode gerar cada um, validacao do periodo
e coleta dos dados que vao para o PDF.

Camada MVC: Controller (servico com as regras usadas pelas rotas).
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta

from sqlalchemy.orm import joinedload

from app.relatorios.ia import LIMITE_ANALISE, PROVEDOR_AUTOMATICO, PROVEDOR_GEMINI, limpar_texto
from app.validacao import email_valido
from src.models import Camera, Incidente, StatusAtendimentoEnum, StatusCameraEnum

# tipo -> rotulo, descricao e perfis que podem gerar (a permissao e checada no servidor)
TIPOS = {
    "incidentes": {
        "rotulo": "Relatório de Incidentes",
        "descricao": "Ocorrências detectadas pela IA no período.",
        "perfis": ("Gestor", "Supervisor"),
    },
    "cameras": {
        "rotulo": "Relatório de Câmeras",
        "descricao": "Disponibilidade e status das câmeras.",
        "perfis": ("Gestor", "Tecnico"),
    },
}

DIAS_PADRAO = 30
DIAS_MAXIMOS = 366
LIMITE_LINHAS = 1000
LIMITE_OBSERVACOES = 1000


class ErroRelatorio(ValueError):
    """Erro de validacao com mensagem para o usuario e o campo afetado."""

    def __init__(self, mensagem: str, campo: str = ""):
        super().__init__(mensagem)
        self.campo = campo


def tipos_do_perfil(cargo: str) -> list[dict]:
    """Tipos de relatorio que o cargo informado pode gerar (para montar o modal)."""
    return [{"id": id_tipo, **dados} for id_tipo, dados in TIPOS.items() if cargo in dados["perfis"]]


def periodo_padrao() -> tuple[str, str]:
    """Ultimos 30 dias, em ISO (valor inicial dos campos de data)."""
    hoje = date.today()
    return (hoje - timedelta(days=DIAS_PADRAO)).isoformat(), hoje.isoformat()


@dataclass
class Pedido:
    """Pedido de relatorio ja validado: tipo, periodo, observacoes e analise."""

    tipo: str
    inicio: date
    fim: date
    observacoes: str
    analise: str = ""  # texto da analise (da IA ou do resumo automatico), ja revisado pela pessoa
    provedor_ia: str = ""  # "gemini", "automatico" ou "" (sem analise): so para o log
    incluir_simulacoes: bool = False  # incidentes simulados ficam fora, salvo se a pessoa marcar


def validar_pedido(form, cargo: str) -> Pedido:
    """Le e valida os campos do formulario. Levanta ErroRelatorio (400) ou PermissionError (403)."""
    tipo = (form.get("tipo") or "").strip()
    if tipo not in TIPOS:
        raise ErroRelatorio("Escolha um tipo de relatório.", "tipo")
    if cargo not in TIPOS[tipo]["perfis"]:
        raise PermissionError("Seu perfil não tem permissão para este relatório.")

    try:
        inicio = date.fromisoformat((form.get("inicio") or "").strip())
    except ValueError:
        raise ErroRelatorio("Informe a data inicial.", "inicio")
    try:
        fim = date.fromisoformat((form.get("fim") or "").strip())
    except ValueError:
        raise ErroRelatorio("Informe a data final.", "fim")
    if fim < inicio:
        raise ErroRelatorio("A data final deve ser igual ou depois da inicial.", "fim")
    if (fim - inicio).days > DIAS_MAXIMOS:
        raise ErroRelatorio("O período pode ter no máximo 1 ano.", "fim")

    observacoes = (form.get("observacoes") or "").strip()
    if len(observacoes) > LIMITE_OBSERVACOES:
        raise ErroRelatorio(f"Use no máximo {LIMITE_OBSERVACOES} caracteres nas observações.", "observacoes")

    analise = limpar_texto(form.get("analise") or "")
    if len((form.get("analise") or "").strip()) > LIMITE_ANALISE:
        raise ErroRelatorio(f"Use no máximo {LIMITE_ANALISE} caracteres na análise.", "analise")
    provedor = (form.get("provedor_ia") or "").strip()
    if not analise:
        provedor = ""
    elif provedor not in (PROVEDOR_GEMINI, PROVEDOR_AUTOMATICO):
        provedor = "manual"

    return Pedido(tipo, inicio, fim, observacoes, analise, provedor, form.get("incluir_simulacoes") == "1")


def validar_destinatario(texto: str) -> str:
    """Confere o e-mail do destinatario. Devolve o e-mail limpo ou levanta ErroRelatorio."""
    texto = (texto or "").strip()
    if not texto:
        raise ErroRelatorio("Informe o e-mail do destinatário.", "destinatario")
    if not email_valido(texto):
        raise ErroRelatorio("Informe um e-mail válido, como nome@empresa.com.", "destinatario")
    return texto


def nome_do_arquivo(pedido: Pedido) -> str:
    """Nome do PDF baixado, com o tipo e o periodo."""
    return f"atalaia-relatorio-{pedido.tipo}-{pedido.inicio.isoformat()}_a_{pedido.fim.isoformat()}.pdf"


def _pct(valor: float) -> str:
    return f"{valor:.0f}%"


def _oficiais(pedido: Pedido) -> list:
    """Filtro das estatisticas oficiais: sem os incidentes simulados."""
    return [] if pedido.incluir_simulacoes else [Incidente.simulado.is_(False)]


def coletar_dados(sessao, pedido: Pedido) -> dict:
    """
    Devolve tudo que o PDF precisa, ja em texto:
    {titulo, indicadores: [(rotulo, valor)], colunas: [(titulo, largura, alinhamento)], linhas, aviso}
    """
    de = datetime.combine(pedido.inicio, datetime.min.time())
    ate = datetime.combine(pedido.fim + timedelta(days=1), datetime.min.time())

    incidentes = (
        sessao.query(Incidente)
        .options(joinedload(Incidente.camera).joinedload(Camera.setor), joinedload(Incidente.tipo_infracao))
        .filter(Incidente.data_hora_deteccao >= de, Incidente.data_hora_deteccao < ate, *_oficiais(pedido))
        .order_by(Incidente.data_hora_deteccao.desc())
        .all()
    )

    dados = _dados_incidentes(incidentes) if pedido.tipo == "incidentes" else _dados_cameras(sessao, incidentes)
    if any(i.simulado for i in incidentes):
        dados["aviso"] = f"{dados['aviso']} Inclui incidentes simulados.".strip()
    return dados


def _dados_incidentes(incidentes: list) -> dict:
    total = len(incidentes)
    por_status = {s: 0 for s in StatusAtendimentoEnum}
    for i in incidentes:
        por_status[i.status_atendimento] += 1
    confianca = (sum(i.confianca_ia for i in incidentes) / total * 100) if total else 0

    indicadores = [
        ("Total de incidentes", str(total)),
        ("Pendentes", str(por_status[StatusAtendimentoEnum.pendente])),
        ("Em atendimento", str(por_status[StatusAtendimentoEnum.em_atendimento])),
        ("Resolvidos", str(por_status[StatusAtendimentoEnum.resolvido])),
        ("Falsos positivos", str(por_status[StatusAtendimentoEnum.falso_positivo])),
        ("Confiança média da IA", _pct(confianca) if total else "-"),
    ]
    colunas = [
        ("Registro", 17, "L"),
        ("Data e hora", 30, "L"),
        ("Infração", 46, "L"),
        ("Câmera / setor", 48, "L"),
        ("Conf.", 14, "R"),
        ("Status", 25, "L"),
    ]
    linhas = []
    for i in incidentes[:LIMITE_LINHAS]:
        cam = i.camera
        local = f"{cam.codigo_identificador} / {cam.setor.nome_setor}" if cam and cam.setor else "-"
        linhas.append(
            [
                f"#A-{i.id_incidente}",
                i.data_hora_deteccao.strftime("%d/%m/%Y %H:%M"),
                i.tipo_infracao.nome if i.tipo_infracao else "-",
                local,
                _pct(i.confianca_ia * 100),
                i.status_atendimento.value.capitalize(),
            ]
        )
    aviso = f"Exibindo os {LIMITE_LINHAS} incidentes mais recentes de {total}." if total > LIMITE_LINHAS else ""
    return {
        "titulo": "Relatório de Incidentes",
        "indicadores": indicadores,
        "colunas": colunas,
        "linhas": linhas,
        "aviso": aviso,
        "vazio": "Nenhum incidente registrado no período.",
    }


def _dados_cameras(sessao, incidentes: list) -> dict:
    cameras = sessao.query(Camera).options(joinedload(Camera.setor)).order_by(Camera.codigo_identificador).all()
    total = len(cameras)
    ativas = sum(1 for c in cameras if c.status == StatusCameraEnum.ativa)
    inativas = sum(1 for c in cameras if c.status == StatusCameraEnum.inativa)
    manutencao = total - ativas - inativas

    por_camera: dict[int, int] = {}
    for i in incidentes:
        por_camera[i.fk_Camera_id_camera] = por_camera.get(i.fk_Camera_id_camera, 0) + 1

    indicadores = [
        ("Câmeras cadastradas", str(total)),
        ("Ativas", str(ativas)),
        ("Inativas", str(inativas)),
        ("Em manutenção", str(manutencao)),
        ("Disponibilidade", _pct(ativas / total * 100) if total else "-"),
        ("Incidentes no período", str(len(incidentes))),
    ]
    colunas = [
        ("Código", 32, "L"),
        ("Setor", 60, "L"),
        ("Status", 38, "L"),
        ("FPS", 20, "R"),
        ("Incidentes", 30, "R"),
    ]
    linhas = [
        [
            c.codigo_identificador,
            c.setor.nome_setor if c.setor else "-",
            c.status.value.capitalize(),
            str(c.fps_operacao),
            str(por_camera.get(c.id_camera, 0)),
        ]
        for c in cameras[:LIMITE_LINHAS]
    ]
    return {
        "titulo": "Relatório de Câmeras",
        "indicadores": indicadores,
        "colunas": colunas,
        "linhas": linhas,
        "aviso": "",
        "vazio": "Nenhuma câmera cadastrada.",
    }


# ------------------------------------------------------------------
# Dados agregados para a analise com IA (NUNCA pessoas, fotos ou e-mails)
# ------------------------------------------------------------------

FAIXAS_HORARIO = (
    ("madrugada (0h-5h)", 0, 6),
    ("manhã (6h-11h)", 6, 12),
    ("tarde (12h-17h)", 12, 18),
    ("noite (18h-23h)", 18, 24),
)


def _ranking(contagem: dict, limite: int = 8) -> list[dict]:
    ordenado = sorted(contagem.items(), key=lambda par: (-par[1], par[0]))
    return [{"nome": nome, "total": total} for nome, total in ordenado[:limite]]


def _eventos_seguranca(sessao, de: datetime, ate: datetime) -> dict:
    """
    Eventos de seguranca (logs de acesso) do periodo, para o perfil Tecnico.
    PENDENCIA: a leitura segue docs/logs-seguranca.md, escrito pelo outro agente. Enquanto o
    documento nao existir, a analise usa so as cameras e informa que nao ha dados de seguranca.
    """
    return {"disponivel": False, "motivo": "dados de eventos de segurança ainda não disponíveis"}


def montar_dados_ia(sessao, pedido: Pedido, cargo: str) -> dict:
    """
    So agregados: contagens, setores, tipos de infracao, faixas de horario e status de cameras,
    mais as observacoes que a pessoa digitou. O conteudo depende do perfil (cargo).
    """
    de = datetime.combine(pedido.inicio, datetime.min.time())
    ate = datetime.combine(pedido.fim + timedelta(days=1), datetime.min.time())
    dias = (pedido.fim - pedido.inicio).days + 1

    incidentes = (
        sessao.query(Incidente)
        .options(joinedload(Incidente.camera).joinedload(Camera.setor), joinedload(Incidente.tipo_infracao))
        .filter(Incidente.data_hora_deteccao >= de, Incidente.data_hora_deteccao < ate, *_oficiais(pedido))
        .all()
    )
    cameras = sessao.query(Camera).options(joinedload(Camera.setor)).order_by(Camera.codigo_identificador).all()

    por_status = {s.value: 0 for s in StatusAtendimentoEnum}
    por_tipo: dict[str, int] = {}
    por_setor: dict[str, int] = {}
    faixas = {nome: 0 for nome, _, _ in FAIXAS_HORARIO}
    for i in incidentes:
        por_status[i.status_atendimento.value] += 1
        nome_tipo = i.tipo_infracao.nome if i.tipo_infracao else "sem tipo"
        por_tipo[nome_tipo] = por_tipo.get(nome_tipo, 0) + 1
        setor = i.camera.setor.nome_setor if i.camera and i.camera.setor else "sem setor"
        por_setor[setor] = por_setor.get(setor, 0) + 1
        for nome, h0, h1 in FAIXAS_HORARIO:
            if h0 <= i.data_hora_deteccao.hour < h1:
                faixas[nome] += 1
    total = len(incidentes)
    confianca = round(sum(i.confianca_ia for i in incidentes) / total * 100) if total else None

    status_cam = {s.value: 0 for s in StatusCameraEnum}
    cameras_setor: dict[str, dict] = {}
    fps_ativas = []
    com_problema = []
    for c in cameras:
        status_cam[c.status.value] += 1
        nome_setor = c.setor.nome_setor if c.setor else "sem setor"
        linha = cameras_setor.setdefault(nome_setor, {s.value: 0 for s in StatusCameraEnum})
        linha[c.status.value] += 1
        if c.status == StatusCameraEnum.ativa:
            fps_ativas.append(c.fps_operacao)
        else:
            com_problema.append({"codigo": c.codigo_identificador, "setor": nome_setor, "status": c.status.value})

    dados = {
        "perfil": cargo,
        "periodo": {"inicio": pedido.inicio.isoformat(), "fim": pedido.fim.isoformat(), "dias": dias},
        "incidentes": {
            "total": total,
            "por_status": por_status,
            "por_tipo_infracao": _ranking(por_tipo),
            "por_setor": _ranking(por_setor),
            "por_faixa_horario": [{"nome": n, "total": t} for n, t in faixas.items()],
            "confianca_media_ia_pct": confianca,
        },
        "cameras": {
            "total": len(cameras),
            "por_status": status_cam,
            "fps_medio_ativas": round(sum(fps_ativas) / len(fps_ativas), 1) if fps_ativas else None,
        },
        "observacoes_usuario": pedido.observacoes,
    }

    if cargo == "Gestor":
        anterior_de, anterior_ate = de - timedelta(days=dias), de
        anterior = (
            sessao.query(Incidente)
            .filter(
                Incidente.data_hora_deteccao >= anterior_de,
                Incidente.data_hora_deteccao < anterior_ate,
                *_oficiais(pedido),
            )
            .count()
        )
        reais = total - por_status[StatusAtendimentoEnum.falso_positivo.value]
        resolvidos = por_status[StatusAtendimentoEnum.resolvido.value]
        niveis = {}
        for c in cameras:
            if c.setor:
                niveis[c.setor.nome_setor] = c.setor.nivel_risco.value
        dados["tendencia"] = {
            "periodo_anterior_total": anterior,
            "variacao_pct": round((total - anterior) / anterior * 100) if anterior else None,
        }
        dados["conformidade_pct"] = round(resolvidos / reais * 100) if reais else None
        dados["setores_criticos"] = [
            {**item, "nivel_risco": niveis.get(item["nome"], "não informado")} for item in _ranking(por_setor, 5)
        ]
    elif cargo == "Supervisor":
        dados["incidentes_abertos"] = (
            por_status[StatusAtendimentoEnum.pendente.value] + por_status[StatusAtendimentoEnum.em_atendimento.value]
        )
        dados["incidentes_resolvidos"] = por_status[StatusAtendimentoEnum.resolvido.value]
        dados["cameras_por_setor"] = [{"setor": nome, **cont} for nome, cont in sorted(cameras_setor.items())]
        dados["cameras_com_problema"] = com_problema[:20]
    elif cargo == "Tecnico":
        dados["cameras_com_problema"] = com_problema[:20]
        dados["cameras_por_setor"] = [{"setor": nome, **cont} for nome, cont in sorted(cameras_setor.items())]
        dados["eventos_seguranca"] = _eventos_seguranca(sessao, de, ate)
    return dados
