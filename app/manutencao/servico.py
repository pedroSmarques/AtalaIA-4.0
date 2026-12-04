"""
Problemas de camera: aviso (push + toast) a gestores e supervisores do setor e registro no log.

- Tecnico marca a camera "com defeito"  -> avisar_problema(..., "defeito")   (na requisicao)
- Camera que estava online cai          -> ao_camera_cair(...)               (thread da camera)

O toast sai do proprio log: as telas de gestor/supervisor perguntam a /avisos/cameras
se ha registro novo CAMERA_DEFEITO / CAMERA_CAIU (static/js/avisos_camera.js).

Camada MVC: Controller (servico com as regras usadas pelas rotas).
"""

import logging
import threading
import time
from datetime import datetime

from app.manutencao.push_cargos import enviar_para_cargos
from src.dao.log_dao import LogDAO
from src.database import abrir_sessao
from src.models import Camera, CargoEnum

log = logging.getLogger("atalaia.cameras")

ACOES_DE_AVISO = ("CAMERA_DEFEITO", "CAMERA_CAIU")
ORIGEM = "servico-cameras"
ESPERA_QUEDA = 600  # no maximo um aviso de "camera caiu" por camera a cada 10 min

_ultima_queda: dict[int, float] = {}
_trava = threading.Lock()


def _dados_push(codigo: str, setor: str, problema: str, quando: datetime):
    titulo = f"Câmera com defeito — {setor}" if problema == "defeito" else f"Câmera fora do ar — {setor}"
    corpo = (
        f"Câmera {codigo} marcada com defeito pelo técnico · {quando:%H:%M}"
        if problema == "defeito"
        else f"Câmera {codigo} parou de enviar imagens · {quando:%H:%M}"
    )

    def montar(usuario):
        pasta = "gestor" if getattr(usuario.cargo, "value", usuario.cargo) == "Gestor" else "supervisor"
        return {"titulo": titulo, "corpo": corpo, "tag": f"camera-problema-{codigo}"[:60], "url": f"/{pasta}/cameras"}

    return montar


def avisar_problema(
    id_camera: int, problema: str, descricao: str = "", ip: str = ORIGEM, id_usuario: int | None = None
) -> None:
    """Grava o log (que vira toast) e manda push aos gestores/supervisores do setor da camera."""
    agora = datetime.now()
    sessao = abrir_sessao()
    try:
        camera = sessao.get(Camera, id_camera)
        if camera is None:
            return
        codigo = camera.codigo_identificador
        setor = camera.setor.nome_setor if camera.setor else "setor não informado"
        id_setor = camera.fk_Setor_id_setor
        acao = "CAMERA_DEFEITO" if problema == "defeito" else "CAMERA_CAIU"
        texto = f"{codigo} ({setor})" + (f": {descricao}" if descricao else "")
        LogDAO(sessao).registrar_log(
            acao, ip, tabela="Camera", id_registro=id_camera, detalhes=texto[:500], id_usuario=id_usuario
        )
    finally:
        sessao.close()
    enviar_para_cargos(
        [CargoEnum.Gestor, CargoEnum.Supervisor],
        _dados_push(codigo, setor, problema, agora),
        topico=f"camera-problema-{id_camera}",
        id_setor=id_setor,
    )


def ao_camera_cair(id_camera: int, codigo: str, quando: datetime | None = None) -> None:
    """Ouvinte de app/visao/eventos.py (camera online -> offline)."""
    agora = time.monotonic()
    with _trava:
        anterior = _ultima_queda.get(id_camera)
        if anterior is not None and agora - anterior < ESPERA_QUEDA:
            return
        _ultima_queda[id_camera] = agora
    try:
        avisar_problema(id_camera, "queda", "parou de enviar imagens")
    except Exception:
        log.exception("nao foi possivel avisar a queda da camera %s", codigo)


def avisos_depois(sessao, depois: int | None, ids_setores: list[int] | None) -> tuple[int, list[dict]]:
    """
    Para o toast: (ultimo id de aviso, avisos com id > depois) dos setores da pessoa
    (lista vazia/None = todos os setores). Sem `depois` so devolve o ultimo id.
    """
    from sqlalchemy import func

    from src.models import Log

    filtro = (Log.acao_realizada.in_(ACOES_DE_AVISO), Log.tabela_afetada == "Camera")
    ultimo = sessao.query(func.max(Log.id_log)).filter(*filtro).scalar() or 0
    if depois is None or ultimo <= depois:
        return ultimo, []
    novos = []
    consulta = sessao.query(Log).filter(*filtro, Log.id_log > depois).order_by(Log.id_log).limit(10)
    for item in consulta:
        camera = sessao.get(Camera, item.id_registro_afetado) if item.id_registro_afetado else None
        if camera is None or (ids_setores and camera.fk_Setor_id_setor not in ids_setores):
            continue
        defeito = item.acao_realizada == "CAMERA_DEFEITO"
        novos.append(
            {
                "id": item.id_log,
                "tipo": "defeito" if defeito else "queda",
                "texto": (
                    f"Câmera {camera.codigo_identificador} marcada com defeito"
                    if defeito
                    else f"Câmera {camera.codigo_identificador} caiu (sem imagem)"
                )
                + f" · {camera.setor.nome_setor if camera.setor else ''}",
                "hora": item.data_hora.strftime("%H:%M") if item.data_hora else "",
            }
        )
    return ultimo, novos
