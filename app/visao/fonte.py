"""
Fonte de video de uma camera. O campo de URL da camera aceita:
  - URL de stream:   http://192.168.0.15:4747/video (DroidCam), rtsp://...
  - numero de webcam: "0", "1"
  - arquivo de video: videos/demo.mp4 (relativo a pasta do projeto) ou caminho completo

Camada MVC: Controller (servico de visao computacional usado pelas rotas).
"""

import os
import sys
import threading
import time

import cv2

from app.visao.config import caminho_do_projeto

ESQUEMAS_URL = ("rtsp://", "rtsps://", "http://", "https://")
EXTENSOES_VIDEO = (".mp4", ".avi", ".mkv", ".mov", ".webm", ".m4v")
TEMPO_LIMITE_MS = 5000  # para abrir e para ler da rede; sem isso o OpenCV pode travar ~30 s


def tipo_da_fonte(texto: str) -> str | None:
    """'url', 'webcam', 'arquivo' ou None se o texto nao for uma fonte aceita."""
    texto = (texto or "").strip()
    if texto.lower().startswith(ESQUEMAS_URL):
        return "url"
    if texto.isdigit() and len(texto) <= 2:
        return "webcam"
    if "://" not in texto and texto.lower().endswith(EXTENSOES_VIDEO):
        return "arquivo"
    return None


def fonte_valida(texto: str) -> bool:
    """True se o texto e uma fonte aceita (numero da webcam, URL ou arquivo de video)."""
    return tipo_da_fonte(texto) is not None


def interpretar_fonte(texto: str) -> int | str:
    """Converte o texto para o que o OpenCV espera (numero da webcam, URL ou caminho completo)."""
    texto = texto.strip()
    tipo = tipo_da_fonte(texto)
    if tipo == "webcam":
        return int(texto)
    if tipo == "arquivo":
        return caminho_do_projeto(texto)
    return texto


def fonte_configurada(config: dict) -> str:
    """Fonte dos scripts: fonte_teste do arquivo de configuracao; sem ela, a 1a camera ativa do banco; senao a webcam 0."""
    if config.get("fonte_teste"):
        return config["fonte_teste"]
    try:
        from app.config import Config
        from src.dao.camera_dao import CameraDAO
        from src.database import abrir_sessao, inicializar_banco
        from src.models import StatusCameraEnum

        inicializar_banco(Config.DATABASE_URL)
        sessao = abrir_sessao()
        try:
            for camera in CameraDAO(sessao).listar_todas():
                if camera.status == StatusCameraEnum.ativa:
                    return camera.url_rtsp_stream.strip()
        finally:
            sessao.close()
    except Exception as erro:
        print(f"Nao foi possivel ler as cameras do banco ({type(erro).__name__}); usando a webcam 0.")
    return "0"


def droidcam_ocupado(url: str) -> bool:
    """O DroidCam responde uma pagina 'DroidCam is Busy' quando outro programa ja esta com o video."""
    from urllib.request import urlopen

    try:
        with urlopen(url, timeout=2) as resposta:
            if "text/html" not in resposta.headers.get("Content-Type", ""):
                return False
            return b"busy" in resposta.read(4096).lower()
    except Exception:
        return False


def dica_de_conexao(texto: str) -> str:
    """Mensagem para quando a fonte nao abre."""
    tipo = tipo_da_fonte(texto)
    if tipo == "url":
        if ":4747" in texto:
            if droidcam_ocupado(texto):
                return (
                    "O DroidCam esta ocupado (aceita um programa por vez). Feche a aba do navegador "
                    "ou o outro programa que esta usando a camera e tente de novo."
                )
            return (
                "Nao foi possivel conectar ao DroidCam. Abra o app DroidCam no iPhone, "
                "confira se o iPhone e o PC estao na mesma rede e teste a URL no navegador."
            )
        return (
            "Nao foi possivel conectar a camera. Confira se a camera e o PC estao na mesma rede e se a URL esta certa."
        )
    if tipo == "webcam":
        return (
            f"Webcam {texto} nao encontrada. Feche outros programas que usam a camera; "
            "se for o DroidCam por USB, abra o cliente DroidCam no PC e clique em Start."
        )
    if tipo == "arquivo":
        caminho = interpretar_fonte(texto)
        if not os.path.exists(caminho):
            return f"Arquivo de video nao encontrado: {caminho}"
        return f"Nao foi possivel ler o arquivo de video: {caminho}"
    return "Fonte invalida. Use uma URL (http://, rtsp://), o numero da webcam (0, 1) ou um arquivo de video (.mp4)."


def abrir_captura(fonte: int | str) -> cv2.VideoCapture:
    """Abre a fonte no OpenCV. Recebe o numero da webcam, URL ou caminho; devolve o VideoCapture."""
    if isinstance(fonte, int):
        # No Windows o DirectShow abre a webcam bem mais rapido que o padrao (MSMF)
        api = cv2.CAP_DSHOW if sys.platform == "win32" else cv2.CAP_ANY
        return cv2.VideoCapture(fonte, api)
    if fonte.lower().startswith(ESQUEMAS_URL):
        return cv2.VideoCapture(
            fonte,
            cv2.CAP_FFMPEG,
            [
                cv2.CAP_PROP_OPEN_TIMEOUT_MSEC,
                TEMPO_LIMITE_MS,
                cv2.CAP_PROP_READ_TIMEOUT_MSEC,
                TEMPO_LIMITE_MS,
            ],
        )
    return cv2.VideoCapture(fonte)


class Captura:
    """
    Le quadros de uma fonte.
    - Ao vivo (URL/webcam): uma thread le sem parar e guarda so o quadro mais recente,
      assim o atraso nao cresce quando o YOLO demora mais que o intervalo entre quadros.
    - Arquivo: le em sequencia, no ritmo do FPS do video, e volta ao inicio no fim (demonstracao).
    """

    def __init__(self, texto: str, tempo_limite: float = TEMPO_LIMITE_MS / 1000):
        self.texto = texto.strip()
        self.tipo = tipo_da_fonte(self.texto)
        self.tempo_limite = tempo_limite
        self._cap = None
        self._condicao = threading.Condition()
        self._quadro = None
        self._numero = 0
        self._visto = 0
        self._falhou = False
        self._parar = threading.Event()
        self._leitor = None
        self._intervalo = 1 / 30
        self._proximo = 0.0

    def abrir(self) -> bool:
        if self.tipo is None:
            return False
        cap = abrir_captura(interpretar_fonte(self.texto))
        if not cap.isOpened():
            cap.release()
            return False
        self._cap = cap
        if self.tipo == "arquivo":
            fps = cap.get(cv2.CAP_PROP_FPS)
            self._intervalo = 1 / fps if 1 <= fps <= 120 else 1 / 30
            self._proximo = time.monotonic()
        else:
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            self._leitor = threading.Thread(target=self._ler_sem_parar, daemon=True, name=f"leitor-{self.texto}")
            self._leitor.start()
        return True

    def _ler_sem_parar(self):
        while not self._parar.is_set():
            ok, quadro = self._cap.read()
            with self._condicao:
                if not ok:
                    self._falhou = True
                    self._condicao.notify_all()
                    return
                self._quadro = quadro
                self._numero += 1
                self._condicao.notify_all()

    def ler(self):
        """Proximo quadro (BGR) ou None se a fonte caiu / nada chegou dentro do tempo limite."""
        if self._cap is None:
            return None
        if self.tipo == "arquivo":
            espera = self._proximo - time.monotonic()
            if espera > 0:
                time.sleep(espera)
            self._proximo = max(self._proximo + self._intervalo, time.monotonic())  # atrasou: nao le em rajada
            ok, quadro = self._cap.read()
            if not ok:  # fim do video: recomeca
                self._cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ok, quadro = self._cap.read()
            return quadro if ok else None
        with self._condicao:
            self._condicao.wait_for(
                lambda: self._numero != self._visto or self._falhou or self._parar.is_set(),
                timeout=self.tempo_limite,
            )
            if self._numero == self._visto:
                return None
            self._visto = self._numero
            return self._quadro

    def fechar(self):
        self._parar.set()
        with self._condicao:
            self._condicao.notify_all()
        if self._leitor is not None:
            self._leitor.join(timeout=self.tempo_limite + 1)
        if self._cap is not None:
            self._cap.release()
            self._cap = None
