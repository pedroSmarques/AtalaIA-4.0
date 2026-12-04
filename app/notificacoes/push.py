"""
Envio de notificacoes Web Push (VAPID + pywebpush).

- Novo incidente -> gestores e supervisores. Camera que fica offline -> tecnicos.
- O envio roda numa thread propria (`_agendar`), nunca na thread da camera: o video e a deteccao nao travam.
- Inscricao que o servico de push diz nao existir mais (HTTP 404/410) e apagada do banco.
- A notificacao nao leva foto nem nome de pessoa: so setor, EPI, camera, gravidade e hora.
"""
import json
import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from urllib.parse import urlparse

from pywebpush import WebPushException, webpush
from requests.exceptions import RequestException

from app.visao.eventos import NovoIncidente
from src.dao.inscricao_push_dao import InscricaoPushDAO
from src.dao.notificacao_push_dao import NotificacaoPushDAO
from src.database import abrir_sessao
from src.models import Camera, CargoEnum, StatusEnvioEnum

log = logging.getLogger("atalaia.push")

TEMPO_LIMITE = 10            # segundos esperando o servico de push responder
VALIDADE_SEGUNDOS = 3600     # se o celular estiver desligado, o aviso espera ate 1 h; depois perde o sentido
ESPERA_OFFLINE = 600         # no maximo um aviso de "camera offline" por camera a cada 10 min
ICONE = "/static/img/pwa/icone-192.png"

# Texto da gravidade na notificacao (no banco: leve | media | grave | critica)
ROTULO_GRAVIDADE = {"leve": "baixa", "media": "média", "grave": "alta", "critica": "crítica"}

_config = {"publica": "", "privada": "", "contato": "mailto:seguranca@atalaia.com"}
_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="push")
_ultimo_offline: dict[int, float] = {}
_trava_offline = threading.Lock()


def configurar(app) -> None:
    """Guarda as chaves do app (a thread de envio nao tem acesso ao current_app)."""
    _config["publica"] = app.config.get("VAPID_PUBLIC_KEY", "") or ""
    _config["privada"] = app.config.get("VAPID_PRIVATE_KEY", "") or ""
    _config["contato"] = app.config.get("VAPID_CONTATO", "") or _config["contato"]


def configurado() -> bool:
    return bool(_config["publica"] and _config["privada"])


def chave_publica() -> str:
    return _config["publica"]


def _agendar(funcao, *args) -> None:
    """Roda `funcao` fora da thread de quem chamou. Os testes trocam por uma chamada direta."""
    _executor.submit(_protegido, funcao, *args)


def _protegido(funcao, *args):
    try:
        funcao(*args)
    except Exception:
        log.exception("falha no envio de push")


# ---------- envio ----------
def enviar_para(inscricao, dados: dict, topico: str | None = None) -> str:
    """Envia uma notificacao para um aparelho. Devolve 'enviado', 'expirada' ou 'falha'."""
    cabecalhos = {"Urgency": "high"}
    if topico:
        cabecalhos["Topic"] = topico[:32]   # o servico de push troca o aviso pendente do mesmo topico pelo novo
    # No log vai so o servico de push: o endereco completo da inscricao e secreto
    aparelho = f"aparelho {getattr(inscricao, 'id_inscricao', '?')} ({urlparse(inscricao.endpoint).hostname})"
    try:
        resposta = webpush(
            subscription_info=inscricao.como_subscription(),
            data=json.dumps(dados, ensure_ascii=False),
            vapid_private_key=_config["privada"],
            vapid_claims={"sub": _config["contato"]},
            ttl=VALIDADE_SEGUNDOS,
            headers=cabecalhos,
            timeout=TEMPO_LIMITE,
        )
        log.info("push enviado com sucesso: %s, HTTP %s", aparelho, getattr(resposta, "status_code", "?"))
        return "enviado"
    except WebPushException as erro:
        status = getattr(erro.response, "status_code", None)
        if status in (404, 410):
            log.info("push: inscricao expirada: %s, HTTP %s", aparelho, status)
            return "expirada"
        log.warning("push recusado pelo servico: %s, HTTP %s", aparelho, status)
        return "falha"
    except RequestException as erro:   # rede fora do ar, tempo esgotado...
        log.warning("push: erro de rede: %s, %s", aparelho, type(erro).__name__)
        return "falha"
    except Exception as erro:
        log.warning("push nao enviado: %s, %s", aparelho, type(erro).__name__)
        return "falha"


def _enviar_lote(sessao, destinos, montar_dados, topico=None) -> dict[int, bool]:
    """
    Envia para cada (inscricao, usuario) e apaga as expiradas.
    Devolve {id_usuario: True se chegou em pelo menos um aparelho}.
    """
    dao = InscricaoPushDAO(sessao)
    entregue: dict[int, bool] = {}
    for inscricao, usuario in destinos:
        resultado = enviar_para(inscricao, montar_dados(usuario), topico)
        if resultado == "expirada":
            log.info("inscricao push expirada removida (usuario %s)", usuario.id_usuario)
            dao.remover_por_endpoint(inscricao.endpoint)
        entregue[usuario.id_usuario] = entregue.get(usuario.id_usuario, False) or resultado == "enviado"
    return entregue


def _cargo(usuario) -> str:
    return getattr(usuario.cargo, "value", usuario.cargo)


# ---------- novo incidente ----------
def dados_do_incidente(incidente: NovoIncidente, cargo: str) -> dict:
    epi = incidente.tipo[4:] if incidente.tipo.lower().startswith("sem ") else incidente.tipo
    gravidade = ROTULO_GRAVIDADE.get(incidente.gravidade, incidente.gravidade)
    pasta = "gestor" if cargo == "Gestor" else "supervisor"
    return {
        "titulo": f"Infração de EPI — {incidente.nome_setor or 'setor não informado'}",
        "corpo": f"EPI ausente: {epi}\nCâmera {incidente.codigo_camera} · gravidade {gravidade} · "
                 f"{incidente.data_hora:%H:%M}",
        "tag": f"camera-{incidente.id_camera}",
        "url": f"/{pasta}/alertas/{incidente.id_incidente}",
    }


def notificar_incidente(incidente: NovoIncidente) -> None:
    """Ouvinte do ponto unico de "novo incidente" (app/visao/eventos.py). So agenda; nao espera a rede."""
    if configurado():
        _agendar(_enviar_incidente, incidente)


def _enviar_incidente(incidente: NovoIncidente) -> None:
    sessao = abrir_sessao()
    try:
        destinos = InscricaoPushDAO(sessao).listar_por_cargos([CargoEnum.Gestor, CargoEnum.Supervisor])
        if not destinos:
            return
        entregue = _enviar_lote(sessao, destinos, lambda u: dados_do_incidente(incidente, _cargo(u)),
                                topico=f"camera-{incidente.id_camera}")
        historico = NotificacaoPushDAO(sessao)
        for id_usuario, ok in entregue.items():
            historico.criar(id_usuario, incidente.id_incidente,
                            StatusEnvioEnum.enviado if ok else StatusEnvioEnum.falha)
    finally:
        sessao.close()


# ---------- camera offline ----------
def notificar_camera_offline(id_camera: int, codigo: str, quando: datetime | None = None) -> None:
    """Avisa os tecnicos que a camera caiu (no maximo uma vez a cada ESPERA_OFFLINE por camera)."""
    if not configurado():
        return
    agora = time.monotonic()
    with _trava_offline:
        anterior = _ultimo_offline.get(id_camera)
        if anterior is not None and agora - anterior < ESPERA_OFFLINE:
            return
        _ultimo_offline[id_camera] = agora
    _agendar(_enviar_camera_offline, id_camera, codigo, quando or datetime.now())


def _enviar_camera_offline(id_camera: int, codigo: str, quando: datetime) -> None:
    sessao = abrir_sessao()
    try:
        destinos = InscricaoPushDAO(sessao).listar_por_cargos([CargoEnum.Tecnico])
        if not destinos:
            return
        camera = sessao.get(Camera, id_camera)
        setor = camera.setor.nome_setor if camera is not None and camera.setor else "setor não informado"
        dados = {
            "titulo": f"Câmera offline — {setor}",
            "corpo": f"Câmera {codigo} parou de enviar imagens · {quando:%H:%M}",
            "tag": f"camera-offline-{id_camera}",
            "url": "/tecnico/cameras",
        }
        _enviar_lote(sessao, destinos, lambda u: dados)
    finally:
        sessao.close()


# ---------- teste (botao no perfil do gestor) ----------
def enviar_teste(id_usuario: int) -> tuple[int, int]:
    """Envia agora (na propria requisicao) para os aparelhos do usuario. Devolve (enviados, total)."""
    sessao = abrir_sessao()
    try:
        dao = InscricaoPushDAO(sessao)
        inscricoes = dao.listar_por_usuario(id_usuario)
        dados = {
            "titulo": "Notificação de teste — ATALAIA",
            "corpo": f"As notificações estão funcionando neste aparelho · {datetime.now():%H:%M}",
            "tag": "teste",
            "url": "/perfil",
        }
        enviados = 0
        for inscricao in inscricoes:
            resultado = enviar_para(inscricao, dados)
            if resultado == "expirada":
                dao.remover_por_endpoint(inscricao.endpoint)
            enviados += resultado == "enviado"
        return enviados, len(inscricoes)
    finally:
        sessao.close()
