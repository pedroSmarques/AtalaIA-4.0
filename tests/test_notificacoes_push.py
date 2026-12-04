"""Notificacoes Web Push: inscricao, envio ao criar incidente, camera offline, expiradas e volta ao incidente."""
import json
from types import SimpleNamespace

import numpy as np
import pytest
from pywebpush import WebPushException

from app.autenticacao.rotas import proxima_segura
from app.notificacoes import push
from app.visao.eventos import emitir_camera_offline
from app.visao.incidentes import salvar_incidente
from src.database import abrir_sessao
from src.models import Camera, InscricaoPush, NotificacaoPush, TipoInfracao, Usuario
from tests.conftest import entrar

FCM = "https://fcm.googleapis.com/fcm/send/"
APPLE = "https://web.push.apple.com/"


def _inscricao(endpoint):
    return {"endpoint": endpoint, "keys": {"p256dh": "B" * 87, "auth": "a" * 22}}


def _id_usuario(email):
    sessao = abrir_sessao()
    try:
        return sessao.query(Usuario).filter(Usuario.email == email).one().id_usuario
    finally:
        sessao.close()


def _inscricoes(endpoint_prefixo=""):
    sessao = abrir_sessao()
    try:
        return [(i.endpoint, i.fk_Usuarios_id_usuario)
                for i in sessao.query(InscricaoPush).filter(InscricaoPush.endpoint.startswith(endpoint_prefixo))]
    finally:
        sessao.close()


@pytest.fixture(autouse=True)
def limpar_inscricoes(app):
    yield
    sessao = abrir_sessao()
    try:
        sessao.query(InscricaoPush).delete()
        sessao.commit()
    finally:
        sessao.close()


@pytest.fixture
def push_ligado(monkeypatch):
    """Chaves falsas, envio na mesma thread (o SQLite em memoria nao e compartilhado) e webpush falso."""
    monkeypatch.setitem(push._config, "publica", "chave-publica-teste")
    monkeypatch.setitem(push._config, "privada", "chave-privada-teste")
    monkeypatch.setattr(push, "_agendar", lambda funcao, *args: funcao(*args))
    monkeypatch.setattr(push, "_ultimo_offline", {})
    enviados = []
    respostas = {}   # endpoint -> status HTTP de erro

    def webpush_falso(subscription_info, data, **kwargs):
        status = respostas.get(subscription_info["endpoint"])
        if status:
            raise WebPushException("recusado", response=SimpleNamespace(status_code=status))
        enviados.append({"endpoint": subscription_info["endpoint"], "dados": json.loads(data), **kwargs})

    monkeypatch.setattr(push, "webpush", webpush_falso)
    return SimpleNamespace(enviados=enviados, respostas=respostas)


def _inscrever(cliente, usuarios_teste, chave_email, endpoint):
    entrar(cliente, usuarios_teste[chave_email])
    r = cliente.post("/notificacoes/push/inscrever", json=_inscricao(endpoint))
    assert r.status_code == 201, r.get_data(as_text=True)
    cliente.post("/logout")


# ---------- inscricao ----------
def test_inscricao_exige_login(cliente):
    r = cliente.post("/notificacoes/push/inscrever", json=_inscricao(FCM + "sem-login"))
    assert r.status_code == 302 and "/login" in r.headers["Location"]
    assert cliente.post("/notificacoes/push/cancelar", json={"endpoint": FCM}).status_code == 302
    assert _inscricoes(FCM + "sem-login") == []


def test_inscrever_e_cancelar(cliente, usuarios_teste):
    entrar(cliente, usuarios_teste["supervisor_email"])
    r = cliente.post("/notificacoes/push/inscrever", json=_inscricao(FCM + "abc"))
    assert r.status_code == 201 and r.get_json() == {"ok": True, "aparelhos": 1}
    # mesmo aparelho de novo: nao duplica
    cliente.post("/notificacoes/push/inscrever", json=_inscricao(FCM + "abc"))
    assert _inscricoes(FCM + "abc") == [(FCM + "abc", _id_usuario(usuarios_teste["supervisor_email"]))]

    assert cliente.post("/notificacoes/push/cancelar", json={"endpoint": FCM + "abc"}).get_json() == {"ok": True}
    assert _inscricoes(FCM + "abc") == []


def test_nao_cancela_inscricao_de_outra_pessoa(cliente, usuarios_teste):
    _inscrever(cliente, usuarios_teste, "gestor_email", FCM + "do-gestor")
    entrar(cliente, usuarios_teste["supervisor_email"])
    cliente.post("/notificacoes/push/cancelar", json={"endpoint": FCM + "do-gestor"})
    assert len(_inscricoes(FCM + "do-gestor")) == 1


@pytest.mark.parametrize("endpoint", [
    "http://fcm.googleapis.com/x",             # sem https
    "https://exemplo.com/fcm.googleapis.com",  # outro site
    "https://fcm.googleapis.com.exemplo.com/x",
    "https://127.0.0.1/push",
    None,
])
def test_recusa_endpoint_que_nao_e_servico_de_push(cliente, usuarios_teste, endpoint):
    entrar(cliente, usuarios_teste["gestor_email"])
    r = cliente.post("/notificacoes/push/inscrever", json={"endpoint": endpoint, "keys": {"p256dh": "x", "auth": "y"}})
    assert r.status_code == 400 and r.get_json()["ok"] is False


def test_inscricao_exige_csrf(app, usuarios_teste, csrf_ligado):
    with app.test_client() as c:
        entrar(c, usuarios_teste["gestor_email"])
        assert c.post("/notificacoes/push/inscrever", json=_inscricao(APPLE + "x")).status_code == 403
        token = c.get_cookie("csrf_access_token").value
        r = c.post("/notificacoes/push/inscrever", json=_inscricao(APPLE + "x"), headers={"X-CSRF-TOKEN": token})
        assert r.status_code == 201


# ---------- envio ao criar incidente ----------
@pytest.fixture
def camera_e_tipo(app, dados_de_exemplo):
    sessao = abrir_sessao()
    try:
        camera = sessao.query(Camera).filter(Camera.codigo_identificador == "CAM-01").one()
        tipo = sessao.query(TipoInfracao).filter(TipoInfracao.nome == "Capacete ausente").one()
        return camera.id_camera, tipo.id_tipo_infracao
    finally:
        sessao.close()


def test_novo_incidente_envia_para_gestor_e_supervisor(cliente, usuarios_teste, camera_e_tipo, push_ligado, tmp_path):
    for chave, endpoint in [("gestor_email", FCM + "g"), ("supervisor_email", APPLE + "s"), ("tecnico_email", FCM + "t")]:
        _inscrever(cliente, usuarios_teste, chave, endpoint)
    id_camera, id_tipo = camera_e_tipo

    id_inc = salvar_incidente(id_camera, "CAM-01", id_tipo, 0.91, np.zeros((48, 64, 3), np.uint8), pasta=str(tmp_path))

    por_endpoint = {e["endpoint"]: e for e in push_ligado.enviados}
    assert set(por_endpoint) == {FCM + "g", APPLE + "s"}   # tecnico nao recebe infracao
    dados = por_endpoint[FCM + "g"]["dados"]
    assert dados["titulo"] == "Infração de EPI — Linha de Montagem"
    assert "Capacete ausente" in dados["corpo"] and "CAM-01" in dados["corpo"] and "gravidade alta" in dados["corpo"]
    assert dados["tag"] == f"camera-{id_camera}"
    assert dados["url"] == f"/gestor/alertas/{id_inc}"
    assert por_endpoint[APPLE + "s"]["dados"]["url"] == f"/supervisor/alertas/{id_inc}"
    # sem foto e sem nome de pessoa
    texto = json.dumps(dados, ensure_ascii=False)
    assert ".jpg" not in texto and "foto" not in dados
    assert "Ana Teste" not in texto and "Rafael Teste" not in texto
    assert por_endpoint[FCM + "g"]["headers"]["Topic"] == f"camera-{id_camera}"

    sessao = abrir_sessao()
    try:
        historico = sessao.query(NotificacaoPush).filter(NotificacaoPush.fk_Incidente_id_incidente == id_inc).all()
        assert len(historico) == 2 and all(n.status_envio.value == "enviado" for n in historico)
    finally:
        sessao.close()


def test_envio_roda_fora_da_thread_da_camera(monkeypatch):
    """O ouvinte so agenda o envio: nada de rede na thread da deteccao."""
    monkeypatch.setitem(push._config, "publica", "x")
    monkeypatch.setitem(push._config, "privada", "y")
    agendados = []
    monkeypatch.setattr(push, "_agendar", lambda funcao, *args: agendados.append(funcao))
    monkeypatch.setattr(push, "webpush", lambda **kw: pytest.fail("enviou na thread da camera"))
    push.notificar_incidente(SimpleNamespace(id_camera=1))
    assert agendados == [push._enviar_incidente]


def test_sem_chaves_nao_envia(monkeypatch):
    monkeypatch.setitem(push._config, "privada", "")
    monkeypatch.setattr(push, "_agendar", lambda *a: pytest.fail("agendou sem chaves"))
    push.notificar_incidente(SimpleNamespace(id_camera=1))


def test_inscricao_expirada_e_removida(cliente, usuarios_teste, camera_e_tipo, push_ligado, tmp_path):
    _inscrever(cliente, usuarios_teste, "gestor_email", FCM + "vale")
    _inscrever(cliente, usuarios_teste, "gestor_email", FCM + "expirou")
    _inscrever(cliente, usuarios_teste, "supervisor_email", APPLE + "sumiu")
    _inscrever(cliente, usuarios_teste, "supervisor_email", APPLE + "instavel")
    push_ligado.respostas.update({FCM + "expirou": 410, APPLE + "sumiu": 404, APPLE + "instavel": 500})

    id_camera, id_tipo = camera_e_tipo
    salvar_incidente(id_camera, "CAM-01", id_tipo, 0.8, np.zeros((48, 64, 3), np.uint8), pasta=str(tmp_path))

    restantes = {e for e, _ in _inscricoes()}
    assert restantes == {FCM + "vale", APPLE + "instavel"}   # erro 500 e temporario: fica


# ---------- camera offline ----------
def test_camera_offline_avisa_tecnico_e_gestor_uma_vez(cliente, usuarios_teste, camera_e_tipo, push_ligado, monkeypatch):
    from app.manutencao import servico as manutencao
    monkeypatch.setattr(manutencao, "_ultima_queda", {})
    _inscrever(cliente, usuarios_teste, "tecnico_email", FCM + "tec")
    _inscrever(cliente, usuarios_teste, "gestor_email", FCM + "ges")
    id_camera, _ = camera_e_tipo

    emitir_camera_offline(id_camera, "CAM-01")
    emitir_camera_offline(id_camera, "CAM-01")   # repetido logo em seguida: nao manda de novo

    por_aparelho = {e["endpoint"]: e["dados"] for e in push_ligado.enviados}
    assert len(push_ligado.enviados) == 2 and set(por_aparelho) == {FCM + "tec", FCM + "ges"}
    dados = por_aparelho[FCM + "tec"]
    assert dados["titulo"] == "Câmera offline — Linha de Montagem"
    assert "CAM-01" in dados["corpo"] and dados["url"] == "/tecnico/cameras"
    # gestor/supervisor do setor tambem sabem que a camera caiu (sem dado de incidente)
    assert por_aparelho[FCM + "ges"]["titulo"] == "Câmera fora do ar — Linha de Montagem"
    assert por_aparelho[FCM + "ges"]["url"] == "/gestor/cameras"


# ---------- notificacao de teste ----------
def test_botao_de_teste_so_no_perfil_do_gestor(cliente, usuarios_teste):
    entrar(cliente, usuarios_teste["gestor_email"])
    pagina = cliente.get("/perfil").get_data(as_text=True)
    assert "Enviar notificação de teste" in pagina and "data-push-card" in pagina
    cliente.post("/logout")
    entrar(cliente, usuarios_teste["supervisor_email"])
    pagina = cliente.get("/perfil").get_data(as_text=True)
    assert "Enviar notificação de teste" not in pagina and "data-push-card" in pagina
    assert cliente.post("/notificacoes/push/teste").status_code == 403


def test_envio_de_teste(cliente, usuarios_teste, push_ligado):
    entrar(cliente, usuarios_teste["gestor_email"])
    r = cliente.post("/notificacoes/push/teste", follow_redirects=True)
    assert "Nenhum aparelho seu" in r.get_data(as_text=True)

    cliente.post("/notificacoes/push/inscrever", json=_inscricao(FCM + "meu"))
    r = cliente.post("/notificacoes/push/teste", follow_redirects=True)
    assert "enviada para 1 de 1" in r.get_data(as_text=True)
    assert push_ligado.enviados[-1]["dados"]["titulo"] == "Notificação de teste — ATALAIA"


def test_aviso_de_ativar_so_para_gestor_e_supervisor(cliente, usuarios_teste):
    for chave, painel, tem in [("gestor_email", "/gestor/", True), ("supervisor_email", "/supervisor/", True),
                               ("tecnico_email", "/tecnico/", False)]:
        entrar(cliente, usuarios_teste[chave])
        pagina = cliente.get(painel).get_data(as_text=True)
        assert ("data-push-banner" in pagina) is tem
        assert "js/push.js" in pagina
        cliente.post("/logout")


# ---------- toque na notificacao -> incidente (com login no meio) ----------
def test_sem_sessao_volta_ao_incidente_depois_do_login(cliente, usuarios_teste):
    r = cliente.get("/gestor/alertas/1")
    assert r.status_code == 302 and "proxima=/gestor/alertas/1" in r.headers["Location"]

    tela = cliente.get(r.headers["Location"]).get_data(as_text=True)
    assert 'name="proxima" value="/gestor/alertas/1"' in tela

    r = cliente.post("/login", data={"email": usuarios_teste["gestor_email"], "senha_hash": usuarios_teste["senha"],
                                     "proxima": "/gestor/alertas/1"})
    assert r.status_code == 302 and r.headers["Location"].endswith("/gestor/alertas/1")


@pytest.mark.parametrize("valor,esperado", [
    ("/gestor/alertas/5", "/gestor/alertas/5"),
    ("//malicioso.com", None),
    ("https://malicioso.com", None),
    ("/\\malicioso.com", None),
    ("", None),
])
def test_proxima_so_aceita_caminho_interno(valor, esperado):
    assert proxima_segura(valor) == esperado


def test_service_worker_trata_push_e_clique(cliente):
    sw = cliente.get("/sw.js").get_data(as_text=True)
    assert "addEventListener('push'" in sw and "addEventListener('notificationclick'" in sw
    assert "showNotification" in sw and "openWindow" in sw


# ---------- log de cada envio ----------
@pytest.mark.parametrize("status,erro,resultado,trecho", [
    (201, None, "enviado", "enviado com sucesso"),
    (410, "recusa", "expirada", "inscricao expirada"),
    (None, "rede", "falha", "erro de rede"),
])
def test_log_mostra_o_resultado_de_cada_envio(monkeypatch, caplog, status, erro, resultado, trecho):
    import logging
    from types import SimpleNamespace
    from requests.exceptions import ConnectionError as SemRede
    from pywebpush import WebPushException
    from app.notificacoes import push

    def falso(**_):
        if erro == "recusa":
            raise WebPushException("gone", response=SimpleNamespace(status_code=status))
        if erro == "rede":
            raise SemRede("sem rede /segredo")
        return SimpleNamespace(status_code=status)

    monkeypatch.setattr(push, "webpush", falso)
    inscricao = SimpleNamespace(id_inscricao=7, endpoint=FCM + "segredo", como_subscription=lambda: {})
    with caplog.at_level(logging.INFO, logger="atalaia.push"):
        assert push.enviar_para(inscricao, {}) == resultado
    assert trecho in caplog.text and "aparelho 7" in caplog.text
    assert "segredo" not in caplog.text
