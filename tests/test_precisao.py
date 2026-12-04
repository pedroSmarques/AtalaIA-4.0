"""Precisao da deteccao: limiar por classe, filtro geometrico, suavizacao no tempo e modo diagnostico."""
import numpy as np

from app.visao import epi, filtros
from app.visao.config import carregar_config
from app.visao.detector import Deteccao
from app.visao.servico import ControleEspera, ServicoCamera
from app.visao.suavizacao import Suavizador
from tests.conftest import entrar

CONFIG = carregar_config()
PESSOA = Deteccao("PESSOA", 0.9, (100, 100, 300, 500))          # 200 x 400
CAPACETE = Deteccao("CAPACETE", 0.8, (160, 100, 240, 150))      # 80 x 50, no topo
OCULOS = Deteccao("OCULOS", 0.6, (170, 160, 230, 182))          # 60 x 22, no rosto
FALSO_CAPACETE = Deteccao("CAPACETE", 0.9, OCULOS.caixa)        # o oculos lido como capacete
TAMANHO = (600, 800)


def _filtrar(*deteccoes, config=CONFIG):
    aceitas, recusadas = filtros.filtrar(list(deteccoes), config, TAMANHO)
    return [d for d in aceitas if d.classe != "PESSOA"], recusadas


def test_caixas_plausiveis_passam():
    aceitas, recusadas = _filtrar(PESSOA, CAPACETE, OCULOS)
    assert {d.classe for d in aceitas} == {"CAPACETE", "OCULOS"} and recusadas == []


def test_caixa_com_perfil_de_oculos_nunca_e_capacete():
    aceitas, recusadas = _filtrar(PESSOA, FALSO_CAPACETE)          # mesmo sem o modelo ter visto o oculos
    assert aceitas == [] and recusadas == [(FALSO_CAPACETE, "perfil de oculos")]
    aceitas, _ = _filtrar(PESSOA, FALSO_CAPACETE, OCULOS)          # as duas classes na mesma regiao
    assert aceitas == [OCULOS]
    (pessoa,) = epi.analisar([PESSOA, *aceitas], CONFIG["epi"], TAMANHO[0])
    assert pessoa.classe_de_falta == epi.SEM_CAPACETE


def test_capacete_quase_na_mesma_caixa_de_um_oculos_e_recusado():
    grande = Deteccao("OCULOS", 0.5, (150, 150, 250, 200))         # oculos de perto
    mesmo = Deteccao("CAPACETE", 0.9, (150, 148, 250, 200))
    aceitas, recusadas = _filtrar(PESSOA, mesmo, grande)
    assert aceitas == [grande] and recusadas == [(mesmo, "mesma caixa de um oculos")]


def test_capacete_fora_do_lugar_ou_pequeno_e_oculos_implausivel_sao_recusados():
    na_cintura = Deteccao("CAPACETE", 0.9, (160, 300, 240, 350))
    minusculo = Deteccao("CAPACETE", 0.9, (190, 100, 210, 118))
    em_pe = Deteccao("OCULOS", 0.9, (190, 150, 205, 200))
    enorme = Deteccao("OCULOS", 0.9, (100, 100, 300, 220))
    assert _filtrar(PESSOA, na_cintura, minusculo, em_pe, enorme)[0] == []


def test_limiar_por_classe_e_respeitado():
    assert filtros.limiar("CAPACETE", CONFIG) > filtros.limiar("OCULOS", CONFIG)
    fraco_capacete = Deteccao("CAPACETE", 0.35, CAPACETE.caixa)
    fraco_oculos = Deteccao("OCULOS", 0.35, OCULOS.caixa)
    assert _filtrar(PESSOA, fraco_capacete, fraco_oculos)[0] == [fraco_oculos]
    config = {**CONFIG, "epi": {**CONFIG["epi"], "confianca_por_classe": {"CAPACETE": 0.3, "OCULOS": 0.4}}}
    assert _filtrar(PESSOA, fraco_capacete, fraco_oculos, config=config)[0] == [fraco_capacete]


def test_arquivo_de_configuracao_ajusta_so_o_que_cita(tmp_path):
    arquivo = tmp_path / "c.yaml"
    arquivo.write_text("filtros:\n  capacete:\n    area_minima: 0.5\nepi:\n  confianca_por_classe:\n    oculos: 0.1\n",
                       encoding="utf-8")
    config = carregar_config(str(arquivo))
    assert config["filtros"]["capacete"]["area_minima"] == 0.5
    assert config["filtros"]["capacete"]["proporcao_maxima"] == 3.2
    assert config["epi"]["confianca_por_classe"] == {"CAPACETE": 0.5, "OCULOS": 0.1}
    assert config["predicao"]["agnostic_nms"] is False


# ---------- suavizacao ----------

def _leitura(capacete: bool, oculos: bool = True):
    return [epi.PessoaEpi(PESSOA.caixa, 0.9, {"CAPACETE": capacete, "OCULOS": oculos})]


def _suavizador():
    return Suavizador({"quadros_para_mudar": 3, "segundos_de_ausencia": 2, "segundos_sem_ver": 2})


def test_um_quadro_sem_o_epi_nao_gera_alerta():
    s = _suavizador()
    for i, usa in enumerate([True, True, True, False, True, True, True, True]):
        (pessoa,), em_falta = s.atualizar(_leitura(usa), i * 0.5)
        assert em_falta == []
    assert pessoa.usando == {"CAPACETE": True, "OCULOS": True}


def test_falta_continua_vira_alerta_so_depois_do_prazo():
    s = _suavizador()
    tempos = [i * 0.5 for i in range(8)]                     # 0 a 3,5 s sem capacete
    saidas = [s.atualizar(_leitura(False), t) for t in tempos]
    assert saidas[1][0][0].usando["CAPACETE"] is None        # ainda analisando
    assert saidas[2][0][0].usando["CAPACETE"] is False       # 3o quadro: o estado muda
    assert [bool(f) for _, f in saidas] == [t >= 2 for t in tempos]
    assert saidas[-1][1][0].classe_de_falta == epi.SEM_CAPACETE
    (_, em_falta) = s.atualizar(_leitura(True), 4.0)         # um quadro "com" nao desfaz a falta
    assert em_falta
    s.atualizar(_leitura(True), 4.5)
    assert s.atualizar(_leitura(True), 5.0)[1] == []


def test_pessoa_sumida_e_esquecida():
    s = _suavizador()
    for i in range(3):
        s.atualizar(_leitura(False), i * 0.5)
    (pessoa,), em_falta = s.atualizar(_leitura(False), 10.0)
    assert pessoa.usando["CAPACETE"] is None and em_falta == []


class _Detector:
    nomes = {0: "CAPACETE", 1: "OCULOS"}

    def __init__(self):
        self.deteccoes = []

    def detectar(self, quadro):
        return list(self.deteccoes)


def test_servico_so_alerta_apos_ausencia_continua(app):
    config = {**carregar_config(), "analisar_a_cada": 1,
              "suavizacao": {"quadros_para_mudar": 3, "segundos_de_ausencia": 2}}
    detector, relogio, alertas = _Detector(), [0.0], []
    servico = ServicoCamera(98, "CAM-S", "videos/nao_existe.mp4", 30, config, ControleEspera(30),
                            {epi.SEM_CAPACETE: 1}, fabrica_detector=lambda c: detector,
                            ao_detectar=lambda *a: alertas.append(a[2].classe) or 1)
    servico.relogio = lambda: relogio[0]
    servico._gravar_contagem = lambda forcar=False: None
    quadro = np.zeros((600, 800, 3), dtype=np.uint8)

    def passar(deteccoes, vezes):
        for _ in range(vezes):
            detector.deteccoes = deteccoes
            servico.processar(quadro)
            relogio[0] += 0.5

    passar([PESSOA, CAPACETE, OCULOS], 4)
    passar([PESSOA, OCULOS], 1)                                   # piscou
    passar([PESSOA, CAPACETE, OCULOS], 3)
    assert alertas == []
    passar([PESSOA, FALSO_CAPACETE, OCULOS], 8)                   # o "capacete" e o oculos
    assert alertas == [epi.SEM_CAPACETE]


# ---------- modo diagnostico ----------

def test_diagnostico_e_so_do_tecnico(app, usuarios_teste, dados_de_exemplo):
    class Servico:
        status, config = "online", {"imgsz": 640}
        analise = (np.zeros((600, 800, 3), dtype=np.uint8), [OCULOS], [(FALSO_CAPACETE, "perfil de oculos")])

    class Gerenciador:
        def situacao(self):
            return {}

        def servico(self, id_camera):
            return Servico()

    app.extensions["cameras"] = Gerenciador()
    try:
        for perfil, esperado in (("gestor", 403), ("supervisor", 403), ("tecnico", 200)):
            cliente = app.test_client()
            entrar(cliente, usuarios_teste[f"{perfil}_email"])
            assert cliente.get("/visao/cameras/1/diagnostico").status_code == esperado
            assert cliente.get("/visao/cameras/1/diagnostico.jpg").status_code == esperado
        dados = cliente.get("/visao/cameras/1/diagnostico").get_json()
        assert [(d["classe"], d["aceita"], d["motivo"]) for d in dados["deteccoes"]] == [
            ("OCULOS", True, None), ("CAPACETE", False, "perfil de oculos")]
        assert cliente.get("/visao/cameras/1/diagnostico.jpg").mimetype == "image/jpeg"
        assert "data-modo-diagnostico" in cliente.get("/tecnico/cameras").get_data(as_text=True)
    finally:
        app.extensions.pop("cameras", None)
