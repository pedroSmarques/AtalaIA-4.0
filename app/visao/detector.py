"""Modelo YOLO carregado uma unica vez e compartilhado pelas cameras.

Camada MVC: Controller (servico de visao computacional usado pelas rotas).
"""

import threading
import time
from collections import deque
from dataclasses import dataclass

import cv2

COR_ALERTA = (60, 60, 235)  # BGR: vermelho para classes que geram incidente
COR_NORMAL = (214, 180, 59)  # BGR: ciano do painel


CLASSE_PESSOA = "PESSOA"  # nome dado a classe "person" do modelo de pessoas (COCO)


@dataclass
class Deteccao:
    """Uma caixa encontrada pelo YOLO: classe, confianca e posicao."""

    classe: str
    confianca: float
    caixa: tuple  # (x1, y1, x2, y2) em pixels
    id_classe: int = -1  # indice da classe no modelo


class Detector:
    """O modelo de EPI (best.pt) e, se informado, o de pessoas (yolov8n.pt): juntos dizem quem esta sem EPI."""

    def __init__(
        self,
        caminho_modelo: str,
        dispositivo: str = "cpu",
        imgsz: int = 640,
        confianca: float = 0.5,
        modelo_pessoas: str | None = None,
        confianca_pessoa: float = 0.5,
        predicao: dict | None = None,
    ):
        from ultralytics import YOLO  # importado aqui: carregar o torch e lento

        self.modelo = YOLO(caminho_modelo)
        self.nomes = dict(self.modelo.names)
        self.modelo_pessoas = YOLO(modelo_pessoas) if modelo_pessoas else None
        self.confianca_pessoa = confianca_pessoa
        self.dispositivo = dispositivo
        self.imgsz = imgsz
        self.confianca = confianca
        # agnostic_nms=False: classes diferentes (capacete e oculos) podem ocupar a mesma regiao
        self.predicao = {"agnostic_nms": False, "iou": 0.7, "classes": None, **(predicao or {})}
        self._trava = threading.Lock()  # o mesmo modelo atende varias cameras: uma inferencia por vez

    def detectar(self, quadro) -> list[Deteccao]:
        """Roda o YOLO no quadro. Recebe a imagem (OpenCV) e devolve a lista de Deteccao."""
        with self._trava:
            resultado = self.modelo.predict(
                quadro,
                imgsz=self.imgsz,
                conf=self.confianca,
                device=self.dispositivo,
                verbose=False,
                **self.predicao,
            )[0]
            pessoas = None
            if self.modelo_pessoas is not None:
                pessoas = self.modelo_pessoas.predict(
                    quadro,
                    imgsz=self.imgsz,
                    conf=self.confianca_pessoa,
                    classes=[0],  # 0 = person
                    device=self.dispositivo,
                    verbose=False,
                )[0]
        deteccoes = self._converter(resultado, self.nomes)
        if pessoas is not None:
            deteccoes += self._converter(pessoas, {0: CLASSE_PESSOA})
        return deteccoes

    @staticmethod
    def _converter(resultado, nomes) -> list[Deteccao]:
        deteccoes = []
        for caixa in resultado.boxes:
            x1, y1, x2, y2 = (int(v) for v in caixa.xyxy[0].tolist())
            deteccoes.append(Deteccao(nomes[int(caixa.cls)], float(caixa.conf), (x1, y1, x2, y2), int(caixa.cls)))
        return deteccoes


class MedidorFps:
    """FPS real: quadros contados nos ultimos `janela` segundos."""

    def __init__(self, janela: float = 2.0):
        self.janela = janela
        self._tempos = deque()

    def marcar(self, agora: float | None = None) -> float:
        agora = time.monotonic() if agora is None else agora
        self._tempos.append(agora)
        while self._tempos and agora - self._tempos[0] > self.janela:
            self._tempos.popleft()
        return self.valor

    @property
    def valor(self) -> float:
        if len(self._tempos) < 2:
            return 0.0
        return (len(self._tempos) - 1) / max(self._tempos[-1] - self._tempos[0], 1e-3)

    def zerar(self):
        self._tempos.clear()


_detectores: dict = {}
_trava_carga = threading.Lock()


def obter_detector(config: dict) -> Detector:
    """Devolve o detector ja carregado para esta configuracao (carrega na primeira chamada)."""
    epi = config.get("epi") or {}
    modelo_pessoas = epi.get("modelo_pessoas") if epi.get("ligado") else None
    limiares = [config["confianca_minima"], *(epi.get("confianca_por_classe") or {}).values()]
    if epi.get("ligado"):
        limiares.append(epi["confianca_epi"])
    confianca = min(limiares)  # o YOLO devolve a partir do menor; o corte por classe e feito em filtros.py
    predicao = config.get("predicao") or {}
    chave = (
        config["modelo"],
        str(config["dispositivo"]),
        config["imgsz"],
        confianca,
        modelo_pessoas,
        epi.get("confianca_pessoa"),
        repr(sorted(predicao.items())),
    )
    with _trava_carga:
        if chave not in _detectores:
            _detectores[chave] = Detector(
                config["modelo"],
                str(config["dispositivo"]),
                config["imgsz"],
                confianca,
                modelo_pessoas,
                epi.get("confianca_pessoa", 0.5),
                predicao,
            )
        return _detectores[chave]


def desenhar(quadro, deteccoes: list[Deteccao], classes_alerta=(), fps: float | None = None, aviso: str | None = None):
    """Copia do quadro com as caixas, o FPS e um aviso opcional."""
    img = quadro.copy()
    for d in deteccoes:
        cor = COR_ALERTA if d.classe in classes_alerta else COR_NORMAL
        x1, y1, x2, y2 = d.caixa
        cv2.rectangle(img, (x1, y1), (x2, y2), cor, 2)
        rotulo = f"{d.classe} {d.confianca:.0%}"
        (larg, alt), _ = cv2.getTextSize(rotulo, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
        topo = max(y1, alt + 6)
        cv2.rectangle(img, (x1, topo - alt - 6), (x1 + larg + 6, topo), cor, -1)
        cv2.putText(img, rotulo, (x1 + 3, topo - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    linhas = []
    if fps is not None:
        linhas.append(f"{fps:.1f} FPS")
    if aviso:
        linhas.append(aviso)
    for i, texto in enumerate(linhas):
        pos = (10, 24 + 22 * i)
        cv2.putText(img, texto, pos, cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(img, texto, pos, cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
    return img


def desenhar_diagnostico(quadro, aceitas: list[Deteccao], recusadas: list):
    """Todas as caixas com id, classe e confianca: verdes as aceitas, laranja as recusadas (com o motivo)."""
    img = quadro.copy()
    itens = [(d, None) for d in aceitas] + list(recusadas)
    for d, motivo in itens:
        cor = (30, 130, 240) if motivo else (90, 190, 40)
        x1, y1, x2, y2 = d.caixa
        cv2.rectangle(img, (x1, y1), (x2, y2), cor, 1 if motivo else 2)
        rotulo = f"{d.classe} id{d.id_classe} {d.confianca:.0%}" + (f" x {motivo}" if motivo else "")
        # pessoa: rotulo no pe da caixa, para nao cobrir o do capacete
        pos = (x1 + 2, y2 - 6 if d.classe == CLASSE_PESSOA else y2 + 14 if motivo else max(14, y1 - 5))
        cv2.putText(img, rotulo, pos, cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(img, rotulo, pos, cv2.FONT_HERSHEY_SIMPLEX, 0.45, cor, 1, cv2.LINE_AA)
    return img


def quadro_sem_sinal(texto: str = "SEM SINAL", largura: int = 640, altura: int = 360):
    import numpy as np

    img = np.full((altura, largura, 3), (32, 16, 10), dtype="uint8")
    (larg, alt), _ = cv2.getTextSize(texto, cv2.FONT_HERSHEY_SIMPLEX, 1, 2)
    cv2.putText(
        img,
        texto,
        ((largura - larg) // 2, (altura + alt) // 2),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (189, 166, 154),
        2,
        cv2.LINE_AA,
    )
    return img
