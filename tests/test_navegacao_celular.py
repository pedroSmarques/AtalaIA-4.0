"""Navegacao pelo celular: http no IP da rede local e https pelo tunel (X-Forwarded-Proto).

Testes automatizados (pytest), fora do MVC.
"""

import os

import pytest

from app.config import Config
from tests.conftest import entrar

IP_LOCAL = "192.168.10.25:5000"
TUNEL = "exemplo.ngrok-free.dev"
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PERFIS = {"gestor": "/gestor", "supervisor": "/supervisor", "tecnico": "/tecnico"}


class _Aparelho:
    """Cliente de teste preso a um endereco: toda requisicao sai com o mesmo Host."""

    def __init__(self, cliente, host):
        self.cliente, self.base = cliente, f"http://{host}"  # atras do tunel o Flask tambem recebe http

    def get(self, url, **kw):
        return self.cliente.get(url, base_url=self.base, **kw)

    def post(self, url, **kw):
        return self.cliente.post(url, base_url=self.base, **kw)

    def get_cookie(self, nome):
        return self.cliente.get_cookie(nome, domain=self.base.split("//")[1].split(":")[0])


def _cliente(app, https: bool, origem: str | None = None):
    cliente = app.test_client()
    # O agente do tunel conecta a partir do proprio PC; o celular em http vem da rede
    cliente.environ_base["REMOTE_ADDR"] = origem or ("127.0.0.1" if https else "192.168.10.30")
    if https:
        cliente.environ_base["HTTP_X_FORWARDED_PROTO"] = "https"
    return _Aparelho(cliente, TUNEL if https else IP_LOCAL)


def _conferir_cookies(resposta, https: bool):
    for cookie in resposta.headers.getlist("Set-Cookie"):
        atributos = [p.strip() for p in cookie.split(";")[1:]]
        nome = cookie.split("=")[0]
        assert ("Secure" in atributos) is https, f"{nome}: Secure errado para https={https}"
        assert "SameSite=Lax" in atributos, nome
        if not nome.startswith("csrf_"):  # o CSRF precisa ser lido pelo JavaScript
            assert "HttpOnly" in atributos, nome


def _telas(app, prefixo: str, ids: dict) -> list[str]:
    """Todas as telas GET do perfil (e o Meu perfil), descobertas nas rotas do app."""
    telas = []
    montar = app.url_map.bind("localhost")
    for regra in app.url_map.iter_rules():
        if "GET" not in regra.methods or not (regra.rule.startswith(prefixo) or regra.rule == "/perfil"):
            continue
        telas.append(montar.build(regra.endpoint, {a: ids[a] for a in regra.arguments}, method="GET"))
    return sorted(set(telas))


@pytest.fixture
def ids(app, dados_de_exemplo):
    from app.seguranca.eventos import registrar_evento
    from src.database import abrir_sessao
    from src.models import Camera, EventoSeguranca, Incidente

    with app.test_request_context("/"):
        registrar_evento("ACESSO_NEGADO", trecho="teste de navegacao")
    sessao = abrir_sessao()
    try:
        evento = sessao.query(EventoSeguranca).order_by(EventoSeguranca.id_evento.desc()).first()
        valores = {
            "id_incidente": sessao.query(Incidente).first().id_incidente,
            "id_camera": sessao.query(Camera).first().id_camera,
            "id_evento": evento.id_evento,
        }
    finally:
        sessao.close()
    yield valores
    sessao = abrir_sessao()
    try:
        sessao.query(EventoSeguranca).filter_by(id_evento=valores["id_evento"]).delete()
        sessao.commit()
    finally:
        sessao.close()


@pytest.mark.parametrize("https", [False, True], ids=["http-ip-local", "https-tunel"])
@pytest.mark.parametrize("perfil", list(PERFIS))
def test_login_navegacao_e_logout(app, usuarios_teste, ids, csrf_ligado, perfil, https):
    cliente = _cliente(app, https)
    r = entrar(cliente, usuarios_teste[f"{perfil}_email"])
    _conferir_cookies(r, https)
    nomes = {c.split("=")[0] for c in r.headers.getlist("Set-Cookie")}
    assert {
        "access_token_cookie",
        "refresh_token_cookie",
        "csrf_access_token",
        "csrf_refresh_token",
        "session",
    } <= nomes
    assert not r.headers["Location"].startswith("http")  # redirecionamento relativo: mantem o esquema

    telas = _telas(app, PERFIS[perfil], ids)
    assert len(telas) >= 3
    for tela in telas:
        r = cliente.get(tela)
        assert r.status_code in (200, 302, 308), f"{tela}: {r.status_code}"
        assert "/login" not in r.headers.get("Location", ""), f"{tela} voltou para o login"
        _conferir_cookies(r, https)

    csrf = cliente.get_cookie("csrf_access_token").value
    r = cliente.post("/logout", data={"csrf_token": csrf})
    assert r.status_code == 302
    _conferir_cookies(r, https)
    for nome in ("access_token_cookie", "refresh_token_cookie", "csrf_access_token", "csrf_refresh_token"):
        assert cliente.get_cookie(nome) is None, f"{nome} ficou depois do logout"
    assert "/login" in cliente.get(PERFIS[perfil] + "/").headers["Location"]


def test_aparelho_da_rede_nao_forja_https(app, usuarios_teste):
    cliente = _cliente(app, https=True, origem="192.168.10.30")
    _conferir_cookies(entrar(cliente, usuarios_teste["gestor_email"]), https=False)


def test_secure_nao_depende_de_variavel_de_ambiente():
    assert Config.JWT_COOKIE_SECURE is False and not hasattr(Config, "ATRAS_DE_TUNEL")


def test_service_worker_so_registra_em_contexto_seguro_e_ha_aviso(app, usuarios_teste):
    cliente = _cliente(app, https=False)
    assert cliente.get("/sw.js").status_code == 200
    assert "window.isSecureContext" in cliente.get("/static/js/pwa.js").get_data(as_text=True)
    entrar(cliente, usuarios_teste["gestor_email"])
    assert "Notificações exigem o endereço https" in cliente.get("/perfil").get_data(as_text=True)


def test_manifesto_e_pedido_com_cookie(cliente):
    # Sem isto o ngrok entrega a pagina de aviso no lugar do manifesto e o app nao instala
    assert 'crossorigin="use-credentials"' in cliente.get("/login").get_data(as_text=True)


def test_bats_usam_fim_de_linha_do_windows():
    for nome in ("iniciar.bat", "iniciar-celular.bat"):
        with open(os.path.join(RAIZ, nome), "rb") as f:
            conteudo = f.read()
        assert conteudo.count(b"\r\n") == conteudo.count(b"\n"), nome


def test_bat_do_celular_chama_um_script_que_existe():
    with open(os.path.join(RAIZ, "iniciar-celular.bat"), encoding="utf-8") as f:
        bat = f.read()
    assert "scripts\\tunel_ngrok.py" in bat and "ATALAIA_TUNEL" not in bat
    assert os.path.exists(os.path.join(RAIZ, "scripts", "tunel_ngrok.py"))
