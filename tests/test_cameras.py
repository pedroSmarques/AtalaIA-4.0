"""
Camera + YOLO sem camera real: um video curto gerado no teste e um detector falso
(o teste com o modelo de verdade so roda se os pesos estiverem na maquina).

Testes automatizados (pytest), fora do MVC.
"""

import os
import time

import cv2
import numpy as np
import pytest

from app.rotas.gestor import ler_dados_da_camera
from app.visao.config import carregar_config
from app.visao.detector import Deteccao
from app.visao.fonte import Captura, dica_de_conexao, interpretar_fonte, tipo_da_fonte
from app.visao.incidentes import resolver_mapa, salvar_incidente
from app.visao.servico import ControleEspera, GerenciadorCameras, ServicoCamera
from src.database import abrir_sessao
from src.models import Camera, Incidente, Log, StatusCameraEnum, TipoInfracao
from tests.conftest import entrar

# ---------- apoio ----------


@pytest.fixture
def video_curto(tmp_path):
    """Video de 1 s (10 quadros) com um retangulo andando."""
    caminho = str(tmp_path / "demo.avi")
    escritor = cv2.VideoWriter(caminho, cv2.VideoWriter_fourcc(*"MJPG"), 10, (320, 240))
    for i in range(10):
        q = np.zeros((240, 320, 3), dtype=np.uint8)
        cv2.rectangle(q, (20 + i * 20, 80), (80 + i * 20, 160), (255, 255, 255), -1)
        escritor.write(q)
    escritor.release()
    return caminho


class DetectorFalso:
    """Sempre 've' a classe pedida, como se fosse o YOLO."""

    nomes = {0: "SEM_CAPACETE", 1: "OCULOS"}

    def __init__(self, classe="SEM_CAPACETE", confianca=0.9):
        self.classe, self.confianca, self.chamadas = classe, confianca, 0

    def detectar(self, quadro):
        self.chamadas += 1
        return [Deteccao(self.classe, self.confianca, (10, 10, 60, 60))]


def _config(**mudancas):
    config = carregar_config()
    config.update({"analisar_a_cada": 1, "confianca_minima": 0.5, "espera_segundos": 30, **mudancas})
    return config


def _ids(app, dados_de_exemplo):
    """Camera propria destes testes (CAM-IA, ativa, video inexistente) e o tipo "Capacete ausente"."""
    with app.app_context():
        s = abrir_sessao()
        try:
            cam = s.query(Camera).filter_by(codigo_identificador="CAM-IA").first()
            if cam is None:
                setor = s.query(Camera).first().fk_Setor_id_setor
                cam = Camera(
                    codigo_identificador="CAM-IA",
                    url_rtsp_stream="videos/nao_existe.mp4",
                    status=StatusCameraEnum.ativa,
                    fps_operacao=15,
                    fk_Setor_id_setor=setor,
                )
                s.add(cam)
                s.commit()
            tipo = s.query(TipoInfracao).filter_by(nome="Capacete ausente").one()
            return cam.id_camera, tipo.id_tipo_infracao
        finally:
            s.close()


def _servico(app, dados_de_exemplo, tmp_path, detector, **config):
    """Servico ligado ao banco de teste (grava na mesma thread do teste) e a uma pasta temporaria."""
    id_cam, id_tipo = _ids(app, dados_de_exemplo)

    def gravar(servico, tipo, deteccao, quadro):
        return salvar_incidente(id_cam, "CAM-IA", tipo, deteccao.confianca, quadro, pasta=str(tmp_path / "incidentes"))

    servico = ServicoCamera(
        id_cam,
        "CAM-IA",
        "videos/demo.mp4",
        30,
        _config(**config),
        ControleEspera(30),
        {"SEM_CAPACETE": id_tipo},
        fabrica_detector=lambda c: detector,
        ao_detectar=gravar,
    )
    return servico, id_cam, id_tipo


def _contar(modelo, **filtro):
    s = abrir_sessao()
    try:
        return s.query(modelo).filter_by(**filtro).count()
    finally:
        s.close()


def _quadros(caminho, n):
    cap = Captura(caminho)
    assert cap.abrir()
    try:
        return [cap.ler() for _ in range(n)]
    finally:
        cap.fechar()


# ---------- fonte da camera ----------


@pytest.mark.parametrize(
    "texto,tipo",
    [
        ("http://192.168.0.15:4747/video", "url"),
        ("rtsp://10.0.0.2/s", "url"),
        ("0", "webcam"),
        ("1", "webcam"),
        ("videos/demo.mp4", "arquivo"),
        ("ftp://x", None),
        ("", None),
        ("camera", None),
        ("123", None),
    ],
)
def test_tipo_da_fonte(texto, tipo):
    assert tipo_da_fonte(texto) == tipo


def test_cadastro_aceita_webcam_e_video():
    base = {"fps_operacao": "15", "status": "ativa"}
    for fonte in ("0", "videos/demo.mp4", "http://192.168.0.15:4747/video"):
        dados, erro = ler_dados_da_camera({**base, "url_rtsp_stream": fonte}, completo=False)
        assert erro is None and dados["url_rtsp_stream"] == fonte
    _, erro = ler_dados_da_camera({**base, "url_rtsp_stream": "ftp://x"}, completo=False)
    assert erro


def test_interpretar_fonte_e_dicas(monkeypatch):
    import app.visao.fonte as fonte

    assert interpretar_fonte("1") == 1
    assert os.path.isabs(interpretar_fonte("videos/demo.mp4"))
    monkeypatch.setattr(fonte, "droidcam_ocupado", lambda url: False)
    assert "mesma rede" in dica_de_conexao("http://192.168.0.15:4747/video")
    monkeypatch.setattr(fonte, "droidcam_ocupado", lambda url: True)
    assert "ocupado" in dica_de_conexao("http://192.168.0.15:4747/video")
    assert "cliente DroidCam" in dica_de_conexao("0")


def test_video_e_lido_e_recomeca_no_fim(video_curto):
    quadros = _quadros(video_curto, 15)  # 10 quadros no arquivo: os 5 ultimos vem do recomeco
    assert all(q is not None and q.shape == (240, 320, 3) for q in quadros)


# ---------- fonte invalida nao derruba o servidor ----------


@pytest.mark.parametrize("fonte", ["videos/nao_existe.mp4", "isto nao e fonte"])
def test_fonte_invalida_nao_derruba_o_servidor(cliente, fonte):
    servico = ServicoCamera(
        99, "CAM-X", fonte, 15, _config(), ControleEspera(30), fabrica_detector=lambda c: DetectorFalso()
    )
    servico.start()
    try:
        limite = time.monotonic() + 5
        while servico.status != "offline" and time.monotonic() < limite:
            time.sleep(0.05)
        assert servico.status == "offline"
        assert servico.mensagem  # explica o que conferir
        assert servico.is_alive()  # continua tentando reconectar
        assert cliente.get("/login").status_code == 200  # o Flask segue atendendo
    finally:
        servico.parar()
        servico.join(timeout=5)
    assert not servico.is_alive()


def test_gerenciador_sobe_so_cameras_ativas_e_para(app, dados_de_exemplo):
    _ids(app, dados_de_exemplo)
    with app.app_context():
        g = GerenciadorCameras(_config(), fabrica_detector=lambda c: DetectorFalso())
        s = abrir_sessao()
        try:
            ativas = {c.codigo_identificador for c in s.query(Camera).filter_by(status=StatusCameraEnum.ativa)}
            g.sincronizar(sessao=s)  # nenhuma fonte de teste conecta: os servicos ficam tentando
        finally:
            s.close()
        try:
            assert "CAM-IA" in ativas and "CAM-02" not in ativas  # CAM-02 esta em manutencao
            assert {v["codigo"] for v in g.situacao().values()} == ativas
        finally:
            g.parar(tempo_limite=8)
        assert g.situacao() == {}


# ---------- deteccao gera incidente ----------


def test_deteccao_gera_incidente_com_foto_e_log(app, dados_de_exemplo, tmp_path, video_curto):
    with app.app_context():
        servico, id_cam, id_tipo = _servico(app, dados_de_exemplo, tmp_path, DetectorFalso())
        antes = _contar(Incidente)
        novos = servico.processar(_quadros(video_curto, 1)[0])
        assert len(novos) == 1
        assert _contar(Incidente) == antes + 1
        s = abrir_sessao()
        try:
            inc = s.get(Incidente, novos[0])
            assert inc.fk_Camera_id_camera == id_cam and inc.fk_TipoInfracao_id_tipo_infracao == id_tipo
            assert inc.confianca_ia == pytest.approx(0.9)
            assert inc.caminho_snapshot.startswith("uploads/incidentes/")
            assert inc.data_hora_deteccao is not None
            foto = tmp_path / "incidentes" / os.path.basename(inc.caminho_snapshot)
            assert foto.exists() and foto.stat().st_size > 0
            assert (
                s.query(Log)
                .filter_by(acao_realizada="INCIDENTE_DETECTADO", id_registro_afetado=inc.id_incidente)
                .count()
                == 1
            )
        finally:
            s.close()


def test_confianca_baixa_ou_classe_sem_mapa_nao_gera_incidente(app, dados_de_exemplo, tmp_path, video_curto):
    with app.app_context():
        quadro = _quadros(video_curto, 1)[0]
        for detector in (DetectorFalso(confianca=0.3), DetectorFalso(classe="OCULOS")):
            servico, _, _ = _servico(app, dados_de_exemplo, tmp_path, detector)
            assert servico.processar(quadro) == []


def test_yolo_roda_a_cada_n_quadros(app, dados_de_exemplo, tmp_path, video_curto):
    with app.app_context():
        detector = DetectorFalso(confianca=0.1)
        servico, _, _ = _servico(app, dados_de_exemplo, tmp_path, detector, analisar_a_cada=3)
        for q in _quadros(video_curto, 9):
            servico.processar(q)
        assert detector.chamadas == 3


def test_mapa_aceita_nome_ou_id(app, dados_de_exemplo):
    _, id_tipo = _ids(app, dados_de_exemplo)
    s = abrir_sessao()
    try:
        assert resolver_mapa({"A": "capacete AUSENTE", "B": id_tipo, "C": "nao existe"}, s) == {
            "A": id_tipo,
            "B": id_tipo,
        }
    finally:
        s.close()


# ---------- tempo de espera evita duplicados ----------


def test_tempo_de_espera_por_camera_e_tipo():
    espera = ControleEspera(30)
    assert espera.liberar(1, 1, agora=0)
    assert not espera.liberar(1, 1, agora=10)  # mesma camera + tipo dentro de 30 s
    assert espera.liberar(2, 1, agora=10)  # outra camera
    assert espera.liberar(1, 2, agora=10)  # outro tipo
    assert espera.liberar(1, 1, agora=31)  # passou o tempo


def test_varios_quadros_seguidos_geram_um_so_incidente(app, dados_de_exemplo, tmp_path, video_curto):
    with app.app_context():
        servico, _, _ = _servico(app, dados_de_exemplo, tmp_path, DetectorFalso())
        antes = _contar(Incidente)
        criados = [i for q in _quadros(video_curto, 10) for i in servico.processar(q)]
        assert len(criados) == 1
        assert _contar(Incidente) == antes + 1


# ---------- rotas ----------


class _ServicoFalso:
    status = "online"

    def __init__(self):
        self.n = 0

    def esperar_quadro(self, ultimo, tempo_limite=1.0):
        self.n += 1
        return self.n, b"\xff\xd8JPEG-FALSO\xff\xd9"


class _GerenciadorFalso:
    parado = False

    def __init__(self, id_camera):
        self.id_camera, self.falso = id_camera, _ServicoFalso()

    def servico(self, id_camera):
        return self.falso if id_camera == self.id_camera else None

    def situacao(self):
        return {
            str(self.id_camera): {"codigo": "CAM-IA", "status": "online", "fps": 12.5, "mensagem": "", "modelo": True}
        }


def test_rota_do_video_exige_login(cliente):
    r = cliente.get("/visao/cameras/1/video")
    assert r.status_code == 302 and "/login" in r.headers["Location"]
    for url in ("/visao/cameras/situacao", "/visao/novidades"):
        assert cliente.get(url).status_code == 302


def test_rota_do_video_entrega_mjpeg(app, cliente, usuarios_teste, dados_de_exemplo):
    id_cam, _ = _ids(app, dados_de_exemplo)
    entrar(cliente, usuarios_teste["supervisor_email"])
    assert cliente.get(f"/visao/cameras/{id_cam}/video").status_code == 404  # servico de cameras desligado
    app.extensions["cameras"] = _GerenciadorFalso(id_cam)
    try:
        r = cliente.get(f"/visao/cameras/{id_cam}/video")
        assert r.status_code == 200 and r.mimetype == "multipart/x-mixed-replace"
        primeiro = next(iter(r.response))
        r.close()
        assert primeiro.startswith(b"--quadro\r\nContent-Type: image/jpeg") and b"JPEG-FALSO" in primeiro
        assert cliente.get("/visao/cameras/situacao").get_json()[str(id_cam)]["fps"] == 12.5
    finally:
        app.extensions.pop("cameras", None)


def test_novidades_traz_incidentes_novos(app, cliente, usuarios_teste, dados_de_exemplo, tmp_path, video_curto):
    entrar(cliente, usuarios_teste["supervisor_email"])
    antes = cliente.get("/visao/novidades").get_json()
    with app.app_context():
        servico, _, _ = _servico(app, dados_de_exemplo, tmp_path, DetectorFalso())
        servico.processar(_quadros(video_curto, 1)[0])
    depois = cliente.get(f"/visao/novidades?depois={antes['ultimo_id']}").get_json()
    assert len(depois["novos"]) == 1 and depois["novos"][0]["camera"] == "CAM-IA"
    assert depois["assinatura"] != antes["assinatura"]


def test_central_de_cameras_mostra_o_video(app, cliente, usuarios_teste, dados_de_exemplo):
    _ids(app, dados_de_exemplo)
    entrar(cliente, usuarios_teste["gestor_email"])
    html = cliente.get("/gestor/cameras").get_data(as_text=True)
    assert "/visao/cameras/" in html and "/video" in html and "data-conexao" in html


# ---------- modelo de verdade (opcional) ----------


def test_modelo_real_roda_no_video(video_curto):
    config = carregar_config()
    if not os.path.exists(config["modelo"]):
        pytest.skip("pesos do modelo nao estao nesta maquina")
    pytest.importorskip("ultralytics")
    from app.visao.detector import Detector

    detector = Detector(config["modelo"], "cpu", 320, 0.5)
    assert set(detector.nomes.values()) >= {"CAPACETE", "OCULOS"}
    assert isinstance(detector.detectar(_quadros(video_curto, 1)[0]), list)
