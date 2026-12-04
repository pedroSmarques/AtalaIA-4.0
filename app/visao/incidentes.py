"""Grava no banco o que os servicos de camera detectam (incidentes e logs).

Camada MVC: Controller (servico de visao computacional usado pelas rotas).
"""

import logging
import os
from datetime import datetime

import cv2

from app.visao.config import PASTA_INCIDENTES
from app.visao.epi import NOMES_DOS_TIPOS, SEM_AMBOS
from app.visao.eventos import NovoIncidente, emitir_novo_incidente
from src.dao.incidente_dao import IncidenteDAO
from src.dao.log_dao import LogDAO
from src.dao.tipo_infracao_dao import TipoInfracaoDAO
from src.database import abrir_sessao
from src.models import Camera, GravidadeEnum, TipoInfracao

log = logging.getLogger("atalaia.cameras")
ORIGEM = "servico-cameras"  # vai no campo IP do log: o registro nao vem de uma requisicao


def resolver_mapa(mapa_classes: dict, sessao) -> dict:
    """{classe do modelo: id ou nome do tipo} -> {classe: id_tipo_infracao}. Ignora tipos que nao existem."""
    tipos = TipoInfracaoDAO(sessao).listar_todos()
    por_id = {t.id_tipo_infracao: t for t in tipos}
    por_nome = {t.nome.strip().lower(): t for t in tipos}
    resolvido = {}
    for classe, alvo in mapa_classes.items():
        tipo = por_id.get(alvo) if isinstance(alvo, int) else por_nome.get(str(alvo).strip().lower())
        if tipo is None:
            log.warning(
                "mapa_classes: tipo de infracao '%s' (classe %s) nao existe no banco; classe ignorada", alvo, classe
            )
            continue
        resolvido[str(classe)] = tipo.id_tipo_infracao
    return resolvido


def garantir_tipos_epi(config_epi: dict, sessao) -> dict:
    """
    Cria (ou acerta a gravidade de) os tipos "Sem capacete", "Sem óculos" e "Sem capacete e óculos".
    Devolve {classe de falta: id_tipo_infracao}, pronto para entrar no mapa de classes.
    """
    if not config_epi.get("ligado"):
        return {}
    tipos = {}
    for classe, nome in NOMES_DOS_TIPOS.items():
        gravidade = GravidadeEnum(config_epi["gravidade_ambos" if classe == SEM_AMBOS else "gravidade_um_epi"])
        tipo = sessao.query(TipoInfracao).filter(TipoInfracao.nome == nome).first()
        if tipo is None:
            tipo = TipoInfracao(nome=nome, gravidade=gravidade, norma_relacionada="NR-6")
            sessao.add(tipo)
        elif tipo.gravidade != gravidade:
            tipo.gravidade = gravidade
        tipos[classe] = tipo
    sessao.commit()
    return {classe: tipo.id_tipo_infracao for classe, tipo in tipos.items()}


def salvar_foto(quadro, nome_arquivo: str, qualidade: int = 85, pasta: str = PASTA_INCIDENTES) -> str:
    """Salva o JPEG e devolve o caminho relativo a static/ (o que vai no banco)."""
    os.makedirs(pasta, exist_ok=True)
    ok, dados = cv2.imencode(".jpg", quadro, [cv2.IMWRITE_JPEG_QUALITY, qualidade])
    if not ok:
        raise ValueError("nao foi possivel gerar o JPEG")
    with open(os.path.join(pasta, nome_arquivo), "wb") as arquivo:  # imwrite falha com acentos no caminho
        arquivo.write(dados.tobytes())
    return f"uploads/incidentes/{nome_arquivo}"


def salvar_incidente(
    id_camera: int,
    codigo_camera: str,
    id_tipo: int,
    confianca: float,
    quadro,
    qualidade: int = 85,
    pasta: str = PASTA_INCIDENTES,
    sessao=None,
    simulado: bool = False,
    gravidade: str | None = None,
) -> int | None:
    """
    Foto + incidente + log + aviso aos ouvintes. Devolve o id do incidente (ou None se o tipo nao existe).
    simulado=True (demonstracao): segue o mesmo caminho, mas sem o log de deteccao; quem simulou
    e registrado por app/simulacao. gravidade: troca a do tipo so neste incidente.
    """
    propria = sessao is None
    sessao = sessao or abrir_sessao()
    try:
        tipo = TipoInfracaoDAO(sessao).buscar_por_id(id_tipo)
        if tipo is None:
            log.warning("tipo de infracao %s nao existe; incidente nao gravado", id_tipo)
            return None
        agora = datetime.now()
        nome = f"cam{id_camera}_{agora:%Y%m%d_%H%M%S_%f}_t{id_tipo}.jpg"
        caminho = salvar_foto(quadro, nome, qualidade, pasta)
        incidente = IncidenteDAO(sessao).criar(
            agora, caminho, round(confianca, 4), id_camera, id_tipo, simulado=simulado, gravidade_informada=gravidade
        )
        gravidade = incidente.gravidade
        if not simulado:
            LogDAO(sessao).registrar_log(
                "INCIDENTE_DETECTADO",
                ORIGEM,
                tabela="Incidente",
                id_registro=incidente.id_incidente,
                detalhes=f"{codigo_camera}: {tipo.nome} (gravidade {gravidade}, confianca {confianca:.0%})",
            )
        log.info("incidente #%s: %s em %s (%.0f%%)", incidente.id_incidente, tipo.nome, codigo_camera, confianca * 100)
        camera = sessao.get(Camera, id_camera)
        setor = camera.setor if camera is not None else None
        emitir_novo_incidente(
            NovoIncidente(
                id_incidente=incidente.id_incidente,
                id_camera=id_camera,
                codigo_camera=codigo_camera,
                id_setor=setor.id_setor if setor else None,
                nome_setor=setor.nome_setor if setor else None,
                id_tipo=id_tipo,
                tipo=tipo.nome,
                gravidade=gravidade,
                confianca=float(incidente.confianca_ia),
                data_hora=agora,
                foto=caminho,
            )
        )
        return incidente.id_incidente
    finally:
        if propria:
            sessao.close()


def registrar_evento(acao: str, detalhes: str, id_camera: int) -> None:
    """Log de camera online/offline. Falha no banco nao derruba o servico."""
    try:
        sessao = abrir_sessao()
        try:
            LogDAO(sessao).registrar_log(acao, ORIGEM, tabela="Camera", id_registro=id_camera, detalhes=detalhes[:500])
        finally:
            sessao.close()
    except Exception as erro:
        log.warning("nao foi possivel gravar o log '%s': %s", acao, erro)
