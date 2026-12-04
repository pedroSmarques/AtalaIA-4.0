"""Acesso pelo celular: PWA (manifesto, service worker, icones) e rotulo do cargo.

Testes automatizados (pytest), fora do MVC.
"""

from app.contexto import rotulo_do_cargo
from src.models import CargoEnum
from tests.conftest import entrar


def test_manifesto_na_raiz(cliente):
    r = cliente.get("/manifest.webmanifest")
    assert r.status_code == 200
    assert r.mimetype == "application/manifest+json"
    m = r.get_json()
    assert m["name"] == "Atalaia 4.0"
    assert m["display"] == "standalone"
    assert m["theme_color"] == "#0e1426"
    tamanhos = {(i["sizes"], i["purpose"]) for i in m["icons"]}
    assert ("192x192", "any") in tamanhos and ("512x512", "any") in tamanhos and ("512x512", "maskable") in tamanhos
    for icone in m["icons"]:
        assert cliente.get(icone["src"]).status_code == 200


def test_service_worker_na_raiz(cliente):
    r = cliente.get("/sw.js")
    assert r.status_code == 200
    assert "javascript" in r.mimetype
    assert r.headers["Service-Worker-Allowed"] == "/"
    assert "no-cache" in r.headers["Cache-Control"]


def test_apple_touch_icon_existe(cliente):
    assert cliente.get("/static/img/pwa/apple-touch-icon.png").status_code == 200


def test_login_e_layout_tem_as_tags_de_app(cliente, usuarios_teste):
    pagina = cliente.get("/login").get_data(as_text=True)
    assert 'rel="manifest"' in pagina and 'rel="apple-touch-icon"' in pagina
    entrar(cliente, usuarios_teste["tecnico_email"])
    painel = cliente.get("/tecnico/").get_data(as_text=True)
    assert 'rel="manifest"' in painel
    assert 'name="apple-mobile-web-app-capable"' in painel
    assert "js/pwa.js" in painel


def test_rotulo_do_cargo():
    assert rotulo_do_cargo("Tecnico") == "Técnico de TI"
    assert rotulo_do_cargo(CargoEnum.Tecnico) == "Técnico de TI"
    assert rotulo_do_cargo("Gestor") == "Gestor"
    assert rotulo_do_cargo(None) == ""


def test_tecnico_ve_tecnico_de_ti_e_o_banco_nao_muda(cliente, usuarios_teste):
    entrar(cliente, usuarios_teste["tecnico_email"])
    assert "TÉCNICO DE TI" in cliente.get("/tecnico/").get_data(as_text=True)
    assert "Técnico de TI" in cliente.get("/perfil").get_data(as_text=True)
    assert CargoEnum.Tecnico.value == "Tecnico"
