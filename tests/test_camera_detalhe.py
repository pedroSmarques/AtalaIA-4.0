"""Painel de detalhe da camera: rota de leitura dos EPIs e cartoes clicaveis.

Testes automatizados (pytest), fora do MVC.
"""

from app.visao.detector import Deteccao
from app.visao.rotas import _ler_epis
from tests.conftest import entrar
from tests.test_cameras import _ids


class _Servico:
    codigo, fps, mensagem, erro_modelo = "CAM-IA", 12.34, "", None

    def __init__(self, status="online", deteccoes=()):
        self.status, self._deteccoes = status, list(deteccoes)


class _Gerenciador:
    def __init__(self, id_camera, servico):
        self.id_camera, self.alvo = id_camera, servico

    def servico(self, id_camera):
        return self.alvo if id_camera == self.id_camera else None


def _d(classe, confianca):
    return Deteccao(classe, confianca, (0, 0, 1, 1))


def test_estados_dos_epis():
    por_nome = lambda lista: {e["nome"]: e for e in lista}
    vazio = por_nome(_ler_epis([]))
    assert vazio["Capacete"]["estado"] == "sem_pessoa" and vazio["Capacete"]["confianca"] is None
    achou = por_nome(_ler_epis([_d("CAPACETE", 0.874)]))
    assert achou["Capacete"] == {"nome": "Capacete", "estado": "detectado", "classe": "CAPACETE", "confianca": 87}
    assert achou["Óculos"]["estado"] == "sem_pessoa"
    falta = por_nome(_ler_epis([_d("SEM_OCULOS", 0.7), _d("CAPACETE", 0.9)]))
    assert falta["Óculos"]["estado"] == "ausente" and falta["Capacete"]["estado"] == "detectado"
    assert por_nome(_ler_epis([_d("PERSON", 0.9)]))["Capacete"]["estado"] == "ausente"


def test_rota_de_detalhe_exige_login_e_perfil(cliente):
    assert cliente.get("/visao/cameras/1/detalhe").status_code == 302


def test_rota_de_detalhe_devolve_epis_e_guarda_a_ultima_leitura(app, cliente, usuarios_teste, dados_de_exemplo):
    id_cam, _ = _ids(app, dados_de_exemplo)
    entrar(cliente, usuarios_teste["tecnico_email"])
    assert cliente.get(f"/visao/cameras/{id_cam}/detalhe").status_code == 404  # servico desligado
    servico = _Servico(deteccoes=[_d("CAPACETE", 0.91)])
    app.extensions["cameras"] = _Gerenciador(id_cam, servico)
    try:
        dados = cliente.get(f"/visao/cameras/{id_cam}/detalhe").get_json()
        assert dados["camera"] == "CAM-IA" and dados["status"] == "online" and dados["fps"] == 12.3
        assert dados["horario"] and {e["nome"]: e["estado"] for e in dados["epis"]} == {
            "Capacete": "detectado",
            "Óculos": "sem_pessoa",
        }
        servico.status = "offline"
        servico._deteccoes = []
        offline = cliente.get(f"/visao/cameras/{id_cam}/detalhe").get_json()
        assert offline["status"] == "offline" and offline["horario"] == dados["horario"]
        assert offline["epis"][0]["estado"] == "detectado"  # mostra a ultima leitura conhecida
    finally:
        app.extensions.pop("cameras", None)


def test_cartoes_das_tres_telas_abrem_o_detalhe(app, usuarios_teste, dados_de_exemplo):
    id_cam, _ = _ids(app, dados_de_exemplo)
    for perfil in ("gestor", "supervisor", "tecnico"):
        cliente = app.test_client()
        entrar(cliente, usuarios_teste[f"{perfil}_email"])
        html = cliente.get(f"/{perfil}/cameras").get_data(as_text=True)
        assert f"/visao/cameras/{id_cam}/detalhe" in html and "camera_detalhe.js" in html
