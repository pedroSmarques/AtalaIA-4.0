"""Rotas do ao vivo: video MJPEG por camera, situacao das cameras e novidades de incidentes.

Camada MVC: Controller (rotas).
"""

import time
import unicodedata
from datetime import datetime

from flask import Blueprint, Response, abort, current_app, jsonify, request, stream_with_context
from sqlalchemy import func

from app.autenticacao.decoradores import perfil_requerido
from app.visao.detector import desenhar_diagnostico, quadro_sem_sinal
from src.database import abrir_sessao
from src.models import Incidente, StatusAtendimentoEnum

visao_bp = Blueprint("visao", __name__, url_prefix="/visao")
TODOS = ("Gestor", "Supervisor", "Tecnico")
LIMITE = b"quadro"

_sem_sinal_cache: dict[str, bytes] = {}


def _jpeg_sem_sinal(texto: str) -> bytes:
    if texto not in _sem_sinal_cache:
        import cv2

        _, dados = cv2.imencode(".jpg", quadro_sem_sinal(texto), [cv2.IMWRITE_JPEG_QUALITY, 70])
        _sem_sinal_cache[texto] = dados.tobytes()
    return _sem_sinal_cache[texto]


def _parte(jpeg: bytes) -> bytes:
    return (
        b"--"
        + LIMITE
        + b"\r\nContent-Type: image/jpeg\r\nContent-Length: "
        + str(len(jpeg)).encode()
        + b"\r\n\r\n"
        + jpeg
        + b"\r\n"
    )


def _gerenciador():
    return current_app.extensions.get("cameras")


@visao_bp.route("/cameras/<int:id_camera>/video")
@perfil_requerido(*TODOS)
def video(id_camera: int):
    """Video ao vivo da camera em MJPEG (com as caixas do YOLO). 404 se a camera nao tem servico."""
    gerenciador = _gerenciador()
    if gerenciador is None or gerenciador.servico(id_camera) is None:
        abort(404)

    def gerar():
        ultimo = -1
        while not gerenciador.parado:
            servico = gerenciador.servico(id_camera)  # busca de novo: o servico pode ter sido reiniciado
            if servico is None:
                yield _parte(_jpeg_sem_sinal("CAMERA DESATIVADA"))
                return
            numero, jpeg = servico.esperar_quadro(ultimo, tempo_limite=1.0)
            if servico.status != "online" or jpeg is None:
                texto = "CONECTANDO..." if servico.status == "conectando" else "SEM SINAL"
                yield _parte(_jpeg_sem_sinal(texto))
                ultimo = -1
                time.sleep(1)  # sem sinal: um quadro por segundo basta
            elif numero != ultimo:
                ultimo = numero
                yield _parte(jpeg)

    resposta = Response(stream_with_context(gerar()), mimetype=f"multipart/x-mixed-replace; boundary={LIMITE.decode()}")
    resposta.headers["Cache-Control"] = "no-store"
    resposta.headers["X-Accel-Buffering"] = "no"
    return resposta


@visao_bp.route("/cameras/situacao")
@perfil_requerido(*TODOS)
def situacao():
    """Situacao de cada camera (online/offline, FPS, ultima deteccao). Devolve JSON."""
    gerenciador = _gerenciador()
    return jsonify(gerenciador.situacao() if gerenciador else {})


# EPIs mostrados no painel de detalhe: nome -> classes do modelo que o indicam presente / ausente
EPIS = {
    "Capacete": {"presente": {"CAPACETE"}, "ausente": {"SEM_CAPACETE"}},
    "Óculos": {"presente": {"OCULOS"}, "ausente": {"SEM_OCULOS"}},
}
CLASSES_PESSOA = {"PESSOA", "PERSON"}
_ultima_leitura: dict[int, dict] = {}  # id da camera -> ultima leitura online (mostrada quando cai)


def _normalizar(classe: str) -> str:
    sem_acento = unicodedata.normalize("NFD", str(classe)).encode("ascii", "ignore").decode()
    return sem_acento.strip().upper().replace(" ", "_")


ESTADOS = {"usando": "detectado", "ausente": "ausente", "analisando": "analisando", "sem_pessoa": "sem_pessoa"}


def _ler_epis(deteccoes, suavizado: dict | None = None, vistos: dict | None = None) -> list[dict]:
    """
    Estado, classe lida e confianca de cada EPI. Sem `suavizado`, o estado sai do proprio quadro; com ele
    (a leitura da camera: {"CAPACETE": "usando", ...}) vale o estado suavizado no tempo.
    """
    melhores: dict[str, float] = {}
    for d in list(deteccoes):
        classe = _normalizar(d.classe)
        melhores[classe] = max(melhores.get(classe, 0.0), float(d.confianca))
    ha_pessoa = any(c in melhores for c in CLASSES_PESSOA)
    epis = []
    for nome, classes in EPIS.items():
        presente = max((melhores[c] for c in classes["presente"] if c in melhores), default=None)
        ausente = max((melhores[c] for c in classes["ausente"] if c in melhores), default=None)
        if presente is not None:
            estado, confianca = "detectado", presente
        elif ausente is not None or ha_pessoa:
            estado, confianca = "ausente", ausente
        else:
            estado, confianca = "sem_pessoa", None
        lida = next((c for c in (*classes["presente"], *classes["ausente"]) if c in melhores), None)
        chave = next(iter(classes["presente"]))
        estavel = ESTADOS.get((suavizado or {}).get(chave))
        if estavel:
            estado = estavel
            if estado == "detectado" and lida is None and chave in (vistos or {}):
                lida, confianca = chave, vistos[chave]  # o quadro piscou: mostra a ultima leitura
        epis.append(
            {
                "nome": nome,
                "estado": estado,
                "classe": lida,
                "confianca": None if confianca is None else round(confianca * 100),
            }
        )
    return epis


@visao_bp.route("/cameras/<int:id_camera>/detalhe")
@perfil_requerido(*TODOS)
def detalhe(id_camera: int):
    """Ultima leitura de EPI da camera (so leitura): estado, FPS e o que o YOLO viu no ultimo quadro analisado."""
    gerenciador = _gerenciador()
    servico = gerenciador.servico(id_camera) if gerenciador else None
    if servico is None:
        abort(404)
    if servico.status == "online":
        leitura_epi = getattr(servico, "ultima_deteccao", None) or {}
        _ultima_leitura[id_camera] = {
            "horario": datetime.now().isoformat(timespec="seconds"),
            "epis": _ler_epis(servico._deteccoes, leitura_epi.get("epis"), getattr(servico, "vistos", None)),
        }
    leitura = _ultima_leitura.get(id_camera) or {"horario": None, "epis": _ler_epis([])}
    resposta = jsonify(
        {
            "camera": servico.codigo,
            "status": servico.status,
            "fps": round(servico.fps, 1),
            "mensagem": servico.mensagem,
            "modelo": servico.erro_modelo is None,
            "horario": leitura["horario"],
            "epis": leitura["epis"],
        }
    )
    resposta.headers["Cache-Control"] = "no-store"
    return resposta


def _analise(id_camera: int):
    gerenciador = _gerenciador()
    servico = gerenciador.servico(id_camera) if gerenciador else None
    analise = getattr(servico, "analise", None)
    if analise is None or servico.status != "online":
        abort(404)
    return servico, analise


@visao_bp.route("/cameras/<int:id_camera>/diagnostico")
@perfil_requerido("Tecnico")
def diagnostico(id_camera: int):
    """Tudo o que o YOLO viu no ultimo quadro analisado, com o motivo do que foi recusado."""
    servico, (_, aceitas, recusadas) = _analise(id_camera)
    resposta = jsonify(
        {
            "imgsz": servico.config.get("imgsz"),
            "deteccoes": [
                {
                    "classe": d.classe,
                    "id": d.id_classe,
                    "confianca": round(d.confianca * 100),
                    "caixa": list(d.caixa),
                    "aceita": motivo is None,
                    "motivo": motivo,
                }
                for d, motivo in [(d, None) for d in aceitas] + list(recusadas)
            ],
        }
    )
    resposta.headers["Cache-Control"] = "no-store"
    return resposta


@visao_bp.route("/cameras/<int:id_camera>/diagnostico.jpg")
@perfil_requerido("Tecnico")
def diagnostico_imagem(id_camera: int):
    """O ultimo quadro analisado com todas as caixas e os nomes das classes."""
    import cv2

    _, (quadro, aceitas, recusadas) = _analise(id_camera)
    _, dados = cv2.imencode(".jpg", desenhar_diagnostico(quadro, aceitas, recusadas), [cv2.IMWRITE_JPEG_QUALITY, 80])
    return Response(dados.tobytes(), mimetype="image/jpeg", headers={"Cache-Control": "no-store"})


@visao_bp.route("/novidades")
@perfil_requerido("Gestor", "Supervisor")  # incidentes: o tecnico de TI nao ve (menor privilegio)
def novidades():
    """
    Incidentes novos depois do id `depois` (para o toast) e uma assinatura que muda quando
    qualquer incidente entra ou muda de status (para a tela recarregar os numeros).
    """
    depois = request.args.get("depois", type=int)
    sessao = abrir_sessao()
    try:
        ultimo_id = sessao.query(func.max(Incidente.id_incidente)).scalar() or 0
        contagem = dict(
            sessao.query(Incidente.status_atendimento, func.count()).group_by(Incidente.status_atendimento).all()
        )
        novos = []
        if depois is not None and ultimo_id > depois:
            for inc in (
                sessao.query(Incidente)
                .filter(Incidente.id_incidente > depois)
                .order_by(Incidente.id_incidente)
                .limit(10)
            ):
                novos.append(
                    {
                        "id": inc.id_incidente,
                        "camera": inc.camera.codigo_identificador,
                        "tipo": inc.tipo_infracao.nome,
                        "gravidade": inc.gravidade,
                        "confianca": inc.confianca_ia,
                        "hora": inc.data_hora_deteccao.strftime("%H:%M:%S"),
                    }
                )
    finally:
        sessao.close()
    assinatura = f"{ultimo_id}:" + ",".join(str(contagem.get(s, 0)) for s in StatusAtendimentoEnum)
    return jsonify({"ultimo_id": ultimo_id, "novos": novos, "assinatura": assinatura})
