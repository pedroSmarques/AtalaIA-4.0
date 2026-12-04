"""
Cria incidentes simulados (marca `simulado`) pelo ponto unico `salvar_incidente`, o mesmo da deteccao:
banco, aviso aos ouvintes (push) e telas ao vivo funcionam como num incidente real.

Camada MVC: Controller (servico com as regras usadas pelas rotas).
"""

import logging
import os
import threading
import time

import cv2
import numpy as np

from app.visao.config import PASTA_INCIDENTES, carregar_config
from app.visao.detector import quadro_sem_sinal
from app.visao.epi import SEM_AMBOS, SEM_CAPACETE, SEM_OCULOS
from app.visao.incidentes import garantir_tipos_epi, salvar_incidente
from src.database import abrir_sessao
from src.models import Camera, Incidente

log = logging.getLogger("atalaia.simulacao")

INTERVALO_SEGUNDOS = 10  # no maximo uma simulacao neste intervalo, por usuario
CONFIANCA = 0.93
# valor do formulario -> (rotulo, classe de falta, chave da gravidade na regra de EPI)
EPIS = {
    "capacete": ("Capacete", SEM_CAPACETE, "gravidade_um_epi"),
    "oculos": ("Óculos", SEM_OCULOS, "gravidade_um_epi"),
    "ambos": ("Ambos", SEM_AMBOS, "gravidade_ambos"),
}
GRAVIDADES = (("leve", "Baixa"), ("media", "Média"), ("grave", "Alta"), ("critica", "Crítica"))

_ultimas: dict[int, float] = {}
_trava = threading.Lock()


def opcoes_do_formulario() -> dict:
    """O que o modal precisa: cameras do banco, EPIs (com a gravidade padrao de cada um) e gravidades."""
    regra = carregar_config()["epi"]
    sessao = abrir_sessao()
    try:
        cameras = [
            (c.id_camera, f"{c.codigo_identificador} — {c.setor.nome_setor if c.setor else 'sem setor'}")
            for c in sessao.query(Camera).order_by(Camera.codigo_identificador)
        ]
    finally:
        sessao.close()
    epis = [(valor, rotulo, regra[chave]) for valor, (rotulo, _, chave) in EPIS.items()]
    return {"cameras": cameras, "epis": epis, "gravidades": GRAVIDADES}


def segundos_de_espera(id_usuario: int) -> int:
    """Reserva a vez do usuario. Devolve 0 se pode simular agora, senao quantos segundos faltam."""
    agora = time.monotonic()
    with _trava:
        anterior = _ultimas.get(id_usuario)
        if anterior is not None and agora - anterior < INTERVALO_SEGUNDOS:
            return int(INTERVALO_SEGUNDOS - (agora - anterior)) + 1
        _ultimas[id_usuario] = agora
    return 0


def _quadro_da_camera(gerenciador, id_camera: int):
    """Quadro atual da camera, ou a imagem de exemplo se ela nao estiver transmitindo."""
    servico = gerenciador.servico(id_camera) if gerenciador else None
    if servico is not None and servico.status == "online":
        numero, _ = servico.esperar_quadro(-1, tempo_limite=0)  # avisa que ha alguem olhando
        novo, jpeg = servico.esperar_quadro(numero, tempo_limite=1.0)
        if jpeg and novo != numero:
            quadro = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
            if quadro is not None:
                return quadro
    return quadro_sem_sinal("IMAGEM DE EXEMPLO")


def simular(id_camera: int, epi: str, gravidade: str, gerenciador=None, pasta: str = PASTA_INCIDENTES):
    """
    Cria o incidente simulado. `gravidade` vazia = a da regra de EPI.
    Devolve (id_incidente, descricao). ValueError com mensagem para o usuario se os dados forem invalidos.
    """
    if epi not in EPIS:
        raise ValueError("Escolha o EPI ausente.")
    if gravidade and gravidade not in dict(GRAVIDADES):
        raise ValueError("Escolha a gravidade.")
    config = carregar_config()
    sessao = abrir_sessao()
    try:
        camera = sessao.get(Camera, id_camera) if id_camera else None
        if camera is None:
            raise ValueError("Escolha uma câmera.")
        codigo = camera.codigo_identificador
        # os mesmos tipos da deteccao ("Sem capacete"...), criados se ainda nao existirem
        tipos = garantir_tipos_epi({**config["epi"], "ligado": True}, sessao)
        rotulo, classe, _ = EPIS[epi]
        id_incidente = salvar_incidente(
            id_camera,
            codigo,
            tipos[classe],
            CONFIANCA,
            _quadro_da_camera(gerenciador, id_camera),
            config["qualidade_jpeg"],
            pasta,
            sessao=sessao,
            simulado=True,
            gravidade=gravidade or None,
        )
    finally:
        sessao.close()
    return id_incidente, f"#A-{id_incidente}: câmera {codigo}, EPI ausente: {rotulo}"


def limpar_simulacoes(pasta: str = PASTA_INCIDENTES) -> int:
    """Apaga so os incidentes simulados (e as fotos deles). Devolve quantos."""
    sessao = abrir_sessao()
    try:
        simulados = sessao.query(Incidente).filter(Incidente.simulado.is_(True)).all()
        fotos = [os.path.join(pasta, os.path.basename(i.caminho_snapshot)) for i in simulados]
        for incidente in simulados:
            sessao.delete(incidente)  # pelo ORM: leva junto o historico de notificacoes
        sessao.commit()
    finally:
        sessao.close()
    for foto in fotos:
        try:
            os.remove(foto)
        except OSError as erro:
            log.warning("foto de simulacao nao apagada: %s", erro)
    return len(fotos)
