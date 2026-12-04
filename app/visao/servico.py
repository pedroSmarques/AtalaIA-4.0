"""
Servicos de camera em segundo plano: uma thread por camera ativa, fora das requisicoes do Flask.
Cada uma le os quadros, roda o YOLO a cada N quadros, grava incidentes e reconecta sozinha.

Camada MVC: Controller (servico de visao computacional usado pelas rotas).
"""

import atexit
import logging
import threading
import time
from datetime import datetime

import cv2

from app.visao import epi, filtros
from app.visao.config import carregar_config
from app.visao.detector import CLASSE_PESSOA, MedidorFps, desenhar, obter_detector
from app.visao.eventos import emitir_camera_offline
from app.visao.fonte import Captura, dica_de_conexao
from app.visao.incidentes import garantir_tipos_epi, registrar_evento, resolver_mapa, salvar_incidente
from app.visao.suavizacao import Suavizador

log = logging.getLogger("atalaia.cameras")

ESPERA_MINIMA = 2  # segundos ate a primeira nova tentativa de conexao
ESPERA_MAXIMA = 30  # dobra a cada falha ate este limite
ESPECTADOR_SEGUNDOS = 5  # so gera o JPEG do video ao vivo se alguem pediu nos ultimos 5 s
CONTAGEM_SEGUNDOS = 1  # a conformidade conta cada pessoa no maximo uma vez por segundo
GRAVAR_CONTAGEM_SEGUNDOS = 10  # e soma as contagens no banco a cada 10 s


class ControleEspera:
    """Evita alertas repetidos: no maximo um por camera + tipo a cada `segundos`."""

    def __init__(self, segundos: float):
        self.segundos = segundos
        self._ultimo = {}
        self._trava = threading.Lock()

    def liberar(self, id_camera: int, id_tipo: int, agora: float | None = None) -> bool:
        agora = time.monotonic() if agora is None else agora
        with self._trava:
            anterior = self._ultimo.get((id_camera, id_tipo))
            if anterior is not None and agora - anterior < self.segundos:
                return False
            self._ultimo[(id_camera, id_tipo)] = agora
            return True


class ServicoCamera(threading.Thread):
    """
    Thread de uma camera: le o video, roda o YOLO, aplica a regra de EPI e grava os incidentes.
    Reconecta sozinha se a camera cair.
    """

    def __init__(
        self,
        id_camera: int,
        codigo: str,
        fonte: str,
        fps_maximo: int,
        config: dict,
        espera: ControleEspera,
        mapa: dict | None = None,
        fabrica_detector=obter_detector,
        ao_detectar=None,
    ):
        super().__init__(daemon=True, name=f"camera-{codigo}")
        self.id_camera = id_camera
        self.codigo = codigo
        self.fonte = fonte
        self.fps_maximo = max(1, int(fps_maximo or 30))
        self.config = config
        self.espera = espera
        self.mapa = dict(mapa or {})  # classe do modelo -> id do tipo de infracao
        self._fabrica_detector = fabrica_detector
        self._ao_detectar = ao_detectar or self._salvar_incidente

        self.status = "conectando"  # conectando | online | offline
        self.mensagem = ""
        self.fps = 0.0
        self.ultimo_quadro = None  # datetime do ultimo quadro recebido da fonte (tela do tecnico)
        self.erro_modelo = None

        self._parar = threading.Event()
        self._detector = None
        self._deteccoes = []  # o que passou pelos filtros: EPIs e pessoas
        self.analise = None  # (quadro, aceitas, recusadas) do ultimo quadro, para o diagnostico
        self.vistos = {}  # classe -> ultima confianca aceita (painel da camera)
        self.relogio = time.monotonic  # trocado nos testes
        self._suavizador = Suavizador(config.get("suavizacao"))
        self._faltas = []  # pessoas sem EPI (SEM_CAPACETE, SEM_OCULOS, SEM_CAPACETE_E_OCULOS)
        self.ultima_deteccao = None  # ultima leitura de EPI da camera (dict; ver _registrar_leitura)
        self._contador = 0
        self._contagem = [0, 0]  # [pessoas conferidas, conformes] ainda nao gravadas
        self._ultima_contagem = 0.0
        self._ultima_gravacao = time.monotonic()
        self._medidor = MedidorFps()
        self._condicao = threading.Condition()
        self._jpeg = None
        self._num_jpeg = 0
        self._espectador_ate = 0.0

    # ---------- ciclo de vida ----------
    def parar(self):
        self._parar.set()
        with self._condicao:
            self._condicao.notify_all()

    @property
    def parado(self) -> bool:
        return self._parar.is_set()

    def run(self):
        espera = ESPERA_MINIMA
        while not self._parar.is_set():
            captura = Captura(self.fonte)
            try:
                if not captura.abrir():
                    self._mudar_status("offline", dica_de_conexao(self.fonte))
                else:
                    self._mudar_status("online", "")
                    espera = ESPERA_MINIMA
                    self._ler_quadros(captura)
            except Exception as erro:  # nada aqui pode derrubar o servidor
                log.exception("camera %s: erro inesperado", self.codigo)
                self._mudar_status("offline", f"Erro inesperado: {erro}")
            finally:
                captura.fechar()
                self._gravar_contagem(forcar=True)
            self._parar.wait(espera)
            espera = min(espera * 2, ESPERA_MAXIMA)

    def _ler_quadros(self, captura: Captura):
        intervalo = 1 / self.fps_maximo
        ultimo = 0.0
        while not self._parar.is_set():
            quadro = captura.ler()
            if quadro is None:
                self._mudar_status("offline", "A câmera parou de enviar imagens. Tentando reconectar...")
                return
            self.ultimo_quadro = datetime.now()
            agora = time.monotonic()
            if agora - ultimo < intervalo * 0.9:  # respeita o FPS cadastrado na camera
                continue
            ultimo = agora
            self.processar(quadro)

    def _mudar_status(self, status: str, mensagem: str):
        anterior = self.status
        self.status, self.mensagem = status, mensagem
        if status != "online":
            self.fps = 0.0
            self._medidor.zerar()
            with self._condicao:
                self._condicao.notify_all()
        if status == anterior:
            return
        if status == "offline":
            log.warning("camera %s offline: %s", self.codigo, mensagem)
            registrar_evento("CAMERA_OFFLINE", f"{self.codigo}: {mensagem}", self.id_camera)
            if anterior == "online":  # caiu depois de funcionar (nao avisa a cada tentativa ao ligar o sistema)
                emitir_camera_offline(self.id_camera, self.codigo)
        elif status == "online":
            log.info("camera %s online (%s)", self.codigo, self.fonte)
            if anterior == "offline":
                registrar_evento("CAMERA_ONLINE", f"{self.codigo} reconectada", self.id_camera)

    # ---------- deteccao ----------
    def detector(self):
        """Carrega o modelo na primeira vez (compartilhado entre as cameras). Sem modelo, so transmite."""
        if self._detector is None and self.erro_modelo is None:
            try:
                self._detector = self._fabrica_detector(self.config)
                desconhecidas = set(self.mapa) - set(self._detector.nomes.values()) - set(epi.CLASSES_DE_FALTA)
                if desconhecidas:
                    log.warning("mapa_classes cita classes que o modelo nao tem: %s", ", ".join(sorted(desconhecidas)))
            except Exception as erro:
                self.erro_modelo = str(erro)
                log.error("nao foi possivel carregar o modelo YOLO: %s", erro)
        return self._detector

    def processar(self, quadro) -> list[int]:
        """Trata um quadro: YOLO a cada N, alertas, FPS e JPEG do ao vivo. Devolve os incidentes criados."""
        novos = []
        anotado = None
        self._contador += 1
        detector = self.detector()
        if detector is not None and (self._contador - 1) % self.config["analisar_a_cada"] == 0:
            try:
                brutas, recusadas = detector.detectar(quadro), []
                self._deteccoes, recusadas = filtros.filtrar(brutas, self.config, quadro.shape[:2])
                self.analise = (quadro, self._deteccoes, recusadas)
                self.vistos.update({d.classe: d.confianca for d in self._deteccoes})
            except Exception as erro:
                log.warning("camera %s: falha na deteccao: %s", self.codigo, erro)
                self._deteccoes = []
            self._avaliar_epi(quadro)
            alertas = self._alertas_liberados()
            if alertas:
                anotado = self._anotar(quadro)
                for id_tipo, deteccao in alertas:
                    try:
                        id_incidente = self._ao_detectar(self, id_tipo, deteccao, anotado)
                        if id_incidente:
                            novos.append(id_incidente)
                    except Exception as erro:
                        log.error("camera %s: nao foi possivel gravar o incidente: %s", self.codigo, erro)
        self._medir_fps()
        if time.monotonic() < self._espectador_ate:
            self._publicar(anotado if anotado is not None else self._anotar(quadro))
        return novos

    def _alertas_liberados(self) -> list:
        """Melhor deteccao de cada tipo mapeado, acima da confianca minima e fora do tempo de espera.
        (As faltas ja chegam suavizadas: so depois de alguns segundos continuos sem o EPI.)"""
        melhores = {}
        for d in self._deteccoes + self._faltas:
            id_tipo = self.mapa.get(d.classe)
            if id_tipo is None or d.confianca < self.config["confianca_minima"]:
                continue
            if id_tipo not in melhores or d.confianca > melhores[id_tipo].confianca:
                melhores[id_tipo] = d
        return [(t, d) for t, d in melhores.items() if self.espera.liberar(self.id_camera, t)]

    def _avaliar_epi(self, quadro):
        """Quem esta sem o que: atualiza as faltas, a ultima leitura da camera e a contagem de conformidade."""
        config_epi = self.config["epi"]
        pessoas = epi.analisar(self._deteccoes, config_epi, quadro.shape[0]) if config_epi["ligado"] else []
        pessoas, em_falta = self._suavizador.atualizar(pessoas, self.relogio())
        self._faltas = epi.faltas_como_deteccoes(em_falta)
        self._registrar_leitura(pessoas, config_epi)
        agora = time.monotonic()
        pessoas = [p for p in pessoas if None not in p.usando.values()]  # so conta o que ja esta decidido
        if pessoas and agora - self._ultima_contagem >= CONTAGEM_SEGUNDOS:
            self._ultima_contagem = agora
            self._contagem[0] += len(pessoas)
            self._contagem[1] += sum(1 for p in pessoas if p.conforme)
        self._gravar_contagem()

    def _registrar_leitura(self, pessoas, config_epi):
        """Guarda a ultima deteccao: estado de cada EPI + o que o modelo viu (o painel da camera le isto)."""
        self.ultima_deteccao = {
            "id_camera": self.id_camera,
            "camera": self.codigo,
            "hora": datetime.now().isoformat(timespec="seconds"),
            "pessoas": len(pessoas),
            "epis": epi.estado_dos_epis(pessoas, config_epi["exigidos"] if config_epi["ligado"] else []),
            "detalhes": [
                {
                    "caixa": list(p.caixa),
                    "confianca": round(p.confianca, 2),
                    "conforme": p.conforme,
                    "usando": dict(p.usando),
                    "faltando": p.faltando,
                }
                for p in pessoas
            ],
            "deteccoes": [
                {"classe": d.classe, "confianca": round(d.confianca, 2), "caixa": list(d.caixa)}
                for d in self._deteccoes
            ],
        }

    def _gravar_contagem(self, forcar: bool = False):
        """Soma no banco as pessoas conferidas desde a ultima vez (a cada 10 s, ou ao parar)."""
        agora = time.monotonic()
        if not self._contagem[0] or not (forcar or agora - self._ultima_gravacao >= GRAVAR_CONTAGEM_SEGUNDOS):
            return
        verificadas, conformes = self._contagem
        self._contagem = [0, 0]
        self._ultima_gravacao = agora
        try:
            from src.dao.verificacao_epi_dao import VerificacaoEpiDAO
            from src.database import abrir_sessao

            sessao = abrir_sessao()
            try:
                VerificacaoEpiDAO(sessao).somar(self.id_camera, verificadas, conformes)
            finally:
                sessao.close()
        except Exception as erro:
            self._contagem[0] += verificadas  # tenta de novo na proxima
            self._contagem[1] += conformes
            log.warning("camera %s: nao foi possivel gravar a conformidade: %s", self.codigo, erro)

    def _salvar_incidente(self, servico, id_tipo, deteccao, quadro_anotado):
        return salvar_incidente(
            self.id_camera, self.codigo, id_tipo, deteccao.confianca, quadro_anotado, self.config["qualidade_jpeg"]
        )

    def _anotar(self, quadro):
        aviso = "SEM MODELO" if self.erro_modelo else None
        com_falta = {d.caixa for d in self._faltas}
        visiveis = [d for d in self._deteccoes if not (d.classe == CLASSE_PESSOA and d.caixa in com_falta)]
        return desenhar(quadro, visiveis + self._faltas, set(self.mapa), self.fps or None, aviso)

    def _medir_fps(self):
        self.fps = self._medidor.marcar()

    # ---------- video ao vivo ----------
    def _publicar(self, imagem):
        ok, dados = cv2.imencode(".jpg", imagem, [cv2.IMWRITE_JPEG_QUALITY, self.config["qualidade_jpeg"]])
        if ok:
            with self._condicao:
                self._jpeg = dados.tobytes()
                self._num_jpeg += 1
                self._condicao.notify_all()

    def esperar_quadro(self, ultimo: int, tempo_limite: float = 1.0) -> tuple[int, bytes | None]:
        """Para a rota MJPEG: espera um JPEG mais novo que `ultimo`. Devolve (numero, jpeg)."""
        self._espectador_ate = time.monotonic() + ESPECTADOR_SEGUNDOS
        with self._condicao:
            self._condicao.wait_for(
                lambda: self._num_jpeg != ultimo or self.status != "online" or self._parar.is_set(),
                timeout=tempo_limite,
            )
            return self._num_jpeg, self._jpeg

    def situacao(self) -> dict:
        return {
            "codigo": self.codigo,
            "status": self.status,
            "fps": round(self.fps, 1),
            "mensagem": self.mensagem,
            "modelo": self.erro_modelo is None,
            "ultimo_quadro": self.ultimo_quadro.isoformat(timespec="seconds") if self.ultimo_quadro else None,
            "deteccao": self.ultima_deteccao,
        }


class GerenciadorCameras:
    """Mantem um servico por camera ativa no banco; confere o banco a cada `intervalo` segundos."""

    def __init__(self, config: dict, fabrica_detector=obter_detector, intervalo: float = 15):
        self.config = config
        self.espera = ControleEspera(config["espera_segundos"])
        self.intervalo = intervalo
        self.servicos: dict[int, ServicoCamera] = {}
        self._fabrica_detector = fabrica_detector
        self._parar = threading.Event()
        self._trava = threading.Lock()
        self._thread = None

    def iniciar(self):
        self._thread = threading.Thread(target=self._laco, daemon=True, name="cameras-sincronia")
        self._thread.start()

    def _laco(self):
        while not self._parar.is_set():
            try:
                self.sincronizar()
            except Exception as erro:
                log.warning("nao foi possivel ler as cameras do banco: %s", erro)
            self._parar.wait(self.intervalo)

    def sincronizar(self, sessao=None):
        """Liga servicos de cameras novas/ativadas, desliga as removidas e reinicia as que mudaram de fonte."""
        from src.dao.camera_dao import CameraDAO
        from src.database import abrir_sessao
        from src.models import StatusCameraEnum

        propria = sessao is None
        sessao = sessao or abrir_sessao()
        try:
            cameras = {
                c.id_camera: (c.codigo_identificador, c.url_rtsp_stream.strip(), c.fps_operacao)
                for c in CameraDAO(sessao).listar_todas()
                if c.status == StatusCameraEnum.ativa
            }
            mapa = {
                **garantir_tipos_epi(self.config["epi"], sessao),
                **resolver_mapa(self.config["mapa_classes"], sessao),
            }
        finally:
            if propria:
                sessao.close()

        with self._trava:
            if self._parar.is_set():
                return
            for id_camera, servico in list(self.servicos.items()):
                dados = cameras.get(id_camera)
                if dados is None or dados != (servico.codigo, servico.fonte, servico.fps_maximo):
                    servico.parar()
                    del self.servicos[id_camera]
            for id_camera, (codigo, fonte, fps) in cameras.items():
                if id_camera not in self.servicos:
                    servico = ServicoCamera(
                        id_camera, codigo, fonte, fps, self.config, self.espera, mapa, self._fabrica_detector
                    )
                    self.servicos[id_camera] = servico
                    servico.start()
                    log.info("servico da camera %s iniciado (fonte: %s)", codigo, fonte)
                else:
                    self.servicos[id_camera].mapa = mapa

    def servico(self, id_camera: int) -> ServicoCamera | None:
        return self.servicos.get(id_camera)

    def ultima_deteccao(self, id_camera: int) -> dict | None:
        """Ultima leitura de EPI da camera (None se a camera nao tem servico ou ainda nao analisou nada)."""
        servico = self.servicos.get(id_camera)
        return servico.ultima_deteccao if servico else None

    def situacao(self) -> dict:
        return {str(i): s.situacao() for i, s in list(self.servicos.items())}

    @property
    def parado(self) -> bool:
        return self._parar.is_set()

    def parar(self, tempo_limite: float = 3.0):
        self._parar.set()
        with self._trava:
            servicos = list(self.servicos.values())
            self.servicos.clear()
        for servico in servicos:
            servico.parar()
        limite = time.monotonic() + tempo_limite
        for servico in servicos:
            servico.join(timeout=max(0.0, limite - time.monotonic()))


def iniciar_servicos(app) -> GerenciadorCameras | None:
    """Sobe os servicos das cameras ativas junto com o servidor (e os para quando ele fecha)."""
    config = carregar_config()
    if not config["ligado"]:
        log.info("servicos de camera desligados em config_deteccao.yaml")
        return None
    if not logging.getLogger().handlers:
        logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(message)s")
    gerenciador = GerenciadorCameras(config)
    app.extensions["cameras"] = gerenciador
    gerenciador.iniciar()
    atexit.register(gerenciador.parar)
    return gerenciador
