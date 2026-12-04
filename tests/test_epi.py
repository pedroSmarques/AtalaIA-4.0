"""
Deteccao de EPI de ponta a ponta: video -> deteccao -> regra (confianca e espera) -> incidente no banco
-> dashboard e alertas. Sem camera nem modelo, usa um detector falso; o teste com o YOLO de verdade
so roda se os pesos estiverem na maquina.

Testes automatizados (pytest), fora do MVC.
"""

import glob
import os
import re
from datetime import date

import cv2
import numpy as np
import pytest

from app.visao import epi
from app.visao.config import carregar_config
from app.visao.detector import Deteccao
from app.visao.eventos import ao_novo_incidente, remover_ouvinte
from app.visao.incidentes import garantir_tipos_epi, salvar_incidente
from app.visao.servico import ControleEspera, ServicoCamera
from src.dao.verificacao_epi_dao import VerificacaoEpiDAO
from src.database import abrir_sessao
from src.models import Camera, Incidente, Setor, StatusAtendimentoEnum, StatusCameraEnum, TipoInfracao, VerificacaoEpi
from tests.conftest import entrar

PESSOA = Deteccao("PESSOA", 0.9, (100, 50, 200, 250))
CAPACETE = Deteccao("CAPACETE", 0.8, (120, 40, 180, 80))  # na cabeca da PESSOA
OCULOS = Deteccao("OCULOS", 0.7, (130, 70, 170, 85))  # no rosto da PESSOA
CAPACETE_NO_CHAO = Deteccao("CAPACETE", 0.9, (110, 220, 190, 245))
CONFIG_EPI = carregar_config()["epi"]
PASTA_IMAGENS = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "visao_computacional", "dataset", "valid", "images"
)


# ---------- a regra ----------


@pytest.mark.parametrize(
    "deteccoes,falta",
    [
        ([PESSOA, CAPACETE, OCULOS], None),
        ([PESSOA, OCULOS], epi.SEM_CAPACETE),
        ([PESSOA, CAPACETE], epi.SEM_OCULOS),
        ([PESSOA], epi.SEM_AMBOS),
        ([PESSOA, CAPACETE_NO_CHAO, OCULOS], epi.SEM_CAPACETE),  # capacete fora da cabeca nao vale
    ],
)
def test_regra_de_epi_por_pessoa(deteccoes, falta):
    (pessoa,) = epi.analisar(deteccoes, CONFIG_EPI, altura_quadro=300)
    assert pessoa.classe_de_falta == falta
    assert [d.classe for d in epi.faltas_como_deteccoes([pessoa])] == ([falta] if falta else [])


def test_cada_pessoa_e_julgada_sozinha():
    outra = Deteccao("PESSOA", 0.8, (220, 50, 310, 250))
    pessoas = epi.analisar([PESSOA, CAPACETE, OCULOS, outra], CONFIG_EPI, altura_quadro=300)
    assert [p.classe_de_falta for p in pessoas] == [None, epi.SEM_AMBOS]
    assert epi.estado_dos_epis(pessoas, CONFIG_EPI["exigidos"]) == {"CAPACETE": "ausente", "OCULOS": "ausente"}


def test_pessoa_longe_ou_incerta_nao_e_julgada():
    longe = Deteccao("PESSOA", 0.9, (10, 10, 30, 40))  # 30 px de 300: abaixo de altura_minima
    incerta = Deteccao("PESSOA", 0.3, (100, 50, 200, 250))  # abaixo de confianca_pessoa
    assert epi.analisar([longe, incerta], CONFIG_EPI, altura_quadro=300) == []


def test_epi_nao_exigido_nao_gera_falta():
    config = {**CONFIG_EPI, "exigidos": ["CAPACETE"]}
    (pessoa,) = epi.analisar([PESSOA, CAPACETE], config, altura_quadro=300)
    assert pessoa.conforme and set(pessoa.usando) == {"CAPACETE"}
    assert epi.estado_dos_epis([pessoa], config["exigidos"]) == {"CAPACETE": "usando", "OCULOS": "nao_exigido"}


def test_estado_sem_pessoa():
    assert epi.estado_dos_epis([], ["CAPACETE", "OCULOS"]) == {"CAPACETE": "sem_pessoa", "OCULOS": "sem_pessoa"}


def test_config_aceita_alta_como_gravidade(tmp_path):
    arquivo = tmp_path / "c.yaml"
    arquivo.write_text(
        "epi:\n  gravidade_ambos: alta\n  gravidade_um_epi: 'média'\n  exigidos: [capacete]\n", encoding="utf-8"
    )
    config = carregar_config(str(arquivo))["epi"]
    assert (config["gravidade_ambos"], config["gravidade_um_epi"], config["exigidos"]) == (
        "grave",
        "media",
        ["CAPACETE"],
    )


def test_tipos_de_infracao_nascem_com_a_gravidade_da_config(app, dados_de_exemplo):
    with app.app_context():
        s = abrir_sessao()
        try:
            ids = garantir_tipos_epi(CONFIG_EPI, s)
            assert set(ids) == set(epi.CLASSES_DE_FALTA)
            gravidade = {c: s.get(TipoInfracao, i).gravidade.value for c, i in ids.items()}
            assert gravidade == {epi.SEM_CAPACETE: "media", epi.SEM_OCULOS: "media", epi.SEM_AMBOS: "grave"}
            # configuravel: muda no yaml, o tipo acompanha e nao duplica
            ids2 = garantir_tipos_epi({**CONFIG_EPI, "gravidade_um_epi": "leve", "gravidade_ambos": "critica"}, s)
            assert ids2 == ids
            assert s.get(TipoInfracao, ids[epi.SEM_OCULOS]).gravidade.value == "leve"
            assert s.get(TipoInfracao, ids[epi.SEM_AMBOS]).gravidade.value == "critica"
            garantir_tipos_epi(CONFIG_EPI, s)
        finally:
            s.close()


# ---------- a cadeia: quadro -> deteccao -> regra -> banco ----------


class DetectorFalso:
    nomes = {0: "CAPACETE", 1: "OCULOS"}

    def __init__(self, *deteccoes):
        self.deteccoes = list(deteccoes)

    def detectar(self, quadro):
        return list(self.deteccoes)


@pytest.fixture
def quadros(tmp_path):
    """Video de 10 quadros 320x240 gravado e lido de volta (como a camera entrega)."""
    caminho = str(tmp_path / "linha.avi")
    escritor = cv2.VideoWriter(caminho, cv2.VideoWriter_fourcc(*"MJPG"), 10, (320, 240))
    for i in range(10):
        escritor.write(np.full((240, 320, 3), 40 + i, dtype=np.uint8))
    escritor.release()
    captura = cv2.VideoCapture(caminho)
    lidos = [captura.read()[1] for _ in range(10)]
    captura.release()
    return lidos


@pytest.fixture
def camera_epi(app, dados_de_exemplo):
    with app.app_context():
        s = abrir_sessao()
        try:
            cam = s.query(Camera).filter_by(codigo_identificador="CAM-EPI").first()
            if cam is None:
                setor = s.query(Setor).first()
                cam = Camera(
                    codigo_identificador="CAM-EPI",
                    url_rtsp_stream="videos/nao_existe.mp4",
                    status=StatusCameraEnum.ativa,
                    fps_operacao=15,
                    fk_Setor_id_setor=setor.id_setor,
                )
                s.add(cam)
                s.commit()
            return cam.id_camera, cam.setor.nome_setor
        finally:
            s.close()


def _servico(app, camera_epi, tmp_path, detector, **config):
    id_cam, _ = camera_epi
    configuracao = carregar_config()
    sem_suavizacao = {"quadros_para_mudar": 1, "segundos_de_ausencia": 0}  # a suavizacao tem teste proprio
    configuracao.update(
        {"analisar_a_cada": 1, "confianca_minima": 0.5, "espera_segundos": 30, "suavizacao": sem_suavizacao, **config}
    )
    s = abrir_sessao()
    try:
        mapa = garantir_tipos_epi(configuracao["epi"], s)
    finally:
        s.close()

    def gravar(servico, id_tipo, deteccao, quadro):
        return salvar_incidente(id_cam, "CAM-EPI", id_tipo, deteccao.confianca, quadro, pasta=str(tmp_path / "fotos"))

    return ServicoCamera(
        id_cam,
        "CAM-EPI",
        "videos/nao_existe.mp4",
        30,
        configuracao,
        ControleEspera(30),
        mapa,
        fabrica_detector=lambda c: detector,
        ao_detectar=gravar,
    )


def _incidente(id_incidente):
    s = abrir_sessao()
    try:
        inc = s.get(Incidente, id_incidente)
        return inc, inc.tipo_infracao.nome, inc.tipo_infracao.gravidade.value
    finally:
        s.close()


@pytest.mark.parametrize(
    "deteccoes,tipo,gravidade",
    [
        ([PESSOA, OCULOS], "Sem capacete", "media"),
        ([PESSOA, CAPACETE], "Sem óculos", "media"),
        ([PESSOA], "Sem capacete e óculos", "grave"),
    ],
)
def test_pessoa_sem_epi_vira_incidente_com_tudo_preenchido(
    app, camera_epi, tmp_path, quadros, deteccoes, tipo, gravidade
):
    recebidos = []
    ouvinte = ao_novo_incidente(recebidos.append)
    try:
        with app.app_context():
            servico = _servico(app, camera_epi, tmp_path, DetectorFalso(*deteccoes))
            novos = [i for q in quadros for i in servico.processar(q)]  # 10 quadros seguidos, 1 so incidente
            assert len(novos) == 1
            inc, nome, grav = _incidente(novos[0])
            assert (nome, grav) == (tipo, gravidade)
            assert inc.fk_Camera_id_camera == camera_epi[0]
            assert inc.confianca_ia == pytest.approx(0.9)  # confianca da pessoa detectada
            assert inc.data_hora_deteccao is not None
            assert inc.caminho_snapshot.startswith("uploads/incidentes/")
            assert (tmp_path / "fotos" / os.path.basename(inc.caminho_snapshot)).stat().st_size > 0
            assert inc.status_atendimento == StatusAtendimentoEnum.pendente
    finally:
        remover_ouvinte(ouvinte)
    # ponto unico de "novo incidente": um evento com camera, setor, tipo, gravidade, confianca, hora e foto
    assert len(recebidos) == 1
    evento = recebidos[0]
    assert (evento.id_incidente, evento.codigo_camera, evento.nome_setor) == (novos[0], "CAM-EPI", camera_epi[1])
    assert (evento.tipo, evento.gravidade) == (tipo, gravidade)
    assert evento.foto == inc.caminho_snapshot and evento.confianca == pytest.approx(0.9)
    assert set(evento.como_dict()) >= {
        "id_incidente",
        "codigo_camera",
        "nome_setor",
        "tipo",
        "gravidade",
        "confianca",
        "data_hora",
        "foto",
    }


def test_pessoa_com_epi_completo_nao_gera_incidente(app, camera_epi, tmp_path, quadros):
    with app.app_context():
        servico = _servico(app, camera_epi, tmp_path, DetectorFalso(PESSOA, CAPACETE, OCULOS))
        assert [i for q in quadros for i in servico.processar(q)] == []


def test_confianca_baixa_da_pessoa_nao_gera_incidente(app, camera_epi, tmp_path, quadros):
    with app.app_context():
        servico = _servico(app, camera_epi, tmp_path, DetectorFalso(Deteccao("PESSOA", 0.4, PESSOA.caixa)))
        assert servico.processar(quadros[0]) == []


def test_tempo_de_espera_libera_de_novo_depois(app, camera_epi, tmp_path, quadros):
    with app.app_context():
        servico = _servico(app, camera_epi, tmp_path, DetectorFalso(PESSOA), espera_segundos=30)
        assert len(servico.processar(quadros[0])) == 1
        assert servico.processar(quadros[1]) == []
        servico.espera.segundos = 0  # passou o tempo de espera
        assert len(servico.processar(quadros[2])) == 1


def test_ouvinte_com_erro_nao_derruba_a_deteccao(app, camera_epi, tmp_path, quadros):
    def quebrado(incidente):
        raise RuntimeError("falhou")

    ao_novo_incidente(quebrado)
    try:
        with app.app_context():
            servico = _servico(app, camera_epi, tmp_path, DetectorFalso(PESSOA))
            assert len(servico.processar(quadros[0])) == 1
    finally:
        remover_ouvinte(quebrado)


def test_ultima_deteccao_guarda_o_estado_de_cada_epi(app, camera_epi, tmp_path, quadros):
    with app.app_context():
        servico = _servico(app, camera_epi, tmp_path, DetectorFalso(PESSOA, CAPACETE))
        assert servico.ultima_deteccao is None
        servico.processar(quadros[0])
        ultima = servico.ultima_deteccao
        assert ultima["camera"] == "CAM-EPI" and ultima["pessoas"] == 1 and ultima["hora"]
        assert ultima["epis"] == {"CAPACETE": "usando", "OCULOS": "ausente"}
        assert ultima["detalhes"][0]["faltando"] == ["OCULOS"]
        assert {d["classe"] for d in ultima["deteccoes"]} == {"PESSOA", "CAPACETE"}
        assert servico.situacao()["deteccao"] == ultima  # o painel da camera le pela situacao

        servico._fabrica_detector = lambda c: DetectorFalso()  # a pessoa saiu de cena
        servico._detector = None
        servico.processar(quadros[1])
        assert servico.ultima_deteccao["epis"] == {"CAPACETE": "sem_pessoa", "OCULOS": "sem_pessoa"}


# ---------- dashboard e alertas com dados reais ----------


def _cartoes(html):
    """{rotulo do cartao: valor} da pagina inicial do gestor."""
    return dict(re.findall(r'card-rotulo">([^<]+)</p>\s*<p class="card-valor">([^<]+)</p>', html))


def test_dashboard_e_alertas_mostram_o_incidente_novo(app, cliente, usuarios_teste, camera_epi, tmp_path, quadros):
    entrar(cliente, usuarios_teste["gestor_email"])
    antes = _cartoes(cliente.get("/gestor/").get_data(as_text=True))
    with app.app_context():
        servico = _servico(app, camera_epi, tmp_path, DetectorFalso(PESSOA, OCULOS))
        (id_incidente,) = servico.processar(quadros[0])
    depois = _cartoes(cliente.get("/gestor/").get_data(as_text=True))
    assert int(depois["ALERTAS HOJE"]) == int(antes["ALERTAS HOJE"]) + 1
    assert int(depois["ALERTAS EM ABERTO"]) == int(antes["ALERTAS EM ABERTO"]) + 1

    html = cliente.get("/gestor/alertas").get_data(as_text=True)
    assert "CAM-EPI" in html and "Sem capacete" in html
    assert cliente.get(f"/gestor/alertas/{id_incidente}").status_code == 200
    novos = cliente.get(f"/visao/novidades?depois={id_incidente - 1}").get_json()["novos"]
    assert novos[-1]["tipo"] == "Sem capacete" and novos[-1]["gravidade"] == "media"


def test_contadores_batem_com_o_banco(app, cliente, usuarios_teste, dados_de_exemplo):
    from src.dao.incidente_dao import IncidenteDAO

    entrar(cliente, usuarios_teste["gestor_email"])
    cartoes = _cartoes(cliente.get("/gestor/").get_data(as_text=True))
    with app.app_context():
        s = abrir_sessao()
        try:
            dao = IncidenteDAO(s)
            abertos = sum(
                1
                for i in dao.listar_todos()
                if i.status_atendimento in (StatusAtendimentoEnum.pendente, StatusAtendimentoEnum.em_atendimento)
            )
            assert int(cartoes["ALERTAS EM ABERTO"]) == dao.contar_abertos() == abertos
            assert int(cartoes["ALERTAS HOJE"]) == dao.contar_hoje()
        finally:
            s.close()


def test_conformidade_vem_das_pessoas_conferidas(app, cliente, usuarios_teste, camera_epi, tmp_path, quadros):
    entrar(cliente, usuarios_teste["gestor_email"])
    with app.app_context():
        s = abrir_sessao()
        try:
            s.query(VerificacaoEpi).filter(VerificacaoEpi.dia == date.today()).delete()
            s.commit()
        finally:
            s.close()
    assert _cartoes(cliente.get("/gestor/").get_data(as_text=True))["CONFORMIDADE"] == "—"  # nada conferido ainda

    outra = Deteccao("PESSOA", 0.8, (220, 50, 310, 250))  # uma pessoa de EPI completo e outra sem nada
    with app.app_context():
        servico = _servico(app, camera_epi, tmp_path, DetectorFalso(PESSOA, CAPACETE, OCULOS, outra))
        servico.processar(quadros[0])
        servico.processar(quadros[1])  # dentro do mesmo segundo: nao conta de novo
        servico._gravar_contagem(forcar=True)
    assert _cartoes(cliente.get("/gestor/").get_data(as_text=True))["CONFORMIDADE"] == "50%"


def test_conformidade_do_dao(app):
    with app.app_context():
        s = abrir_sessao()
        try:
            cam = s.query(Camera).first().id_camera
            dia = date(2020, 1, 1)
            dao = VerificacaoEpiDAO(s)
            assert dao.conformidade(dia) is None
            dao.somar(cam, 10, 7, dia)
            dao.somar(cam, 10, 10, dia)
            assert dao.conformidade(dia) == 85.0
        finally:
            s.close()


# ---------- com o modelo de verdade (opcional) ----------


def _imagem(prefixo):
    achadas = glob.glob(os.path.join(PASTA_IMAGENS, f"*{prefixo}*.jpg"))
    assert achadas, prefixo
    return cv2.imdecode(np.fromfile(achadas[0], dtype=np.uint8), cv2.IMREAD_COLOR)


def _video_de(tmp_path, imagem, nome="teste.avi", quadros=6):
    caminho = str(tmp_path / nome)
    escritor = cv2.VideoWriter(caminho, cv2.VideoWriter_fourcc(*"MJPG"), 10, (imagem.shape[1], imagem.shape[0]))
    for _ in range(quadros):
        escritor.write(imagem)
    escritor.release()
    return caminho


@pytest.mark.parametrize(
    "imagem,esperado",
    [
        ("17__1__", "Sem capacete"),  # pessoa de oculos e sem capacete
        ("21__2__", "Sem óculos"),  # pessoa de capacete e sem oculos
    ],
)
def test_video_com_o_modelo_real(app, camera_epi, tmp_path, imagem, esperado):
    config = carregar_config()
    if not (os.path.exists(config["modelo"]) and os.path.exists(config["epi"]["modelo_pessoas"])):
        pytest.skip("pesos dos modelos nao estao nesta maquina")
    pytest.importorskip("ultralytics")
    from app.visao.detector import obter_detector
    from app.visao.fonte import Captura

    video = _video_de(tmp_path, _imagem(imagem))
    with app.app_context():
        servico = _servico(app, camera_epi, tmp_path, None)
        servico._fabrica_detector = obter_detector
        captura = Captura(video)
        assert captura.abrir()
        novos = []
        for _ in range(6):  # o video de arquivo recomeca no fim: le so os 6 quadros
            novos += servico.processar(captura.ler())
        captura.fechar()
        tipos = {_incidente(i)[1] for i in novos}
        assert esperado in tipos
        assert servico.ultima_deteccao["pessoas"] >= 1
