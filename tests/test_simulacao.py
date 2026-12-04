"""Simular incidente: permissao, push no formato real, selo, relatorios, limpeza e limite de 10 s.

Testes automatizados (pytest), fora do MVC.
"""

from datetime import date
from types import SimpleNamespace

import pytest

from app.relatorios.servico import Pedido, coletar_dados, montar_dados_ia
from app.simulacao import servico
from app.visao.epi import NOMES_DOS_TIPOS
from src.database import abrir_sessao
from src.models import Camera, Incidente, Log, NotificacaoPush, TipoInfracao
from tests.conftest import entrar
from tests.test_notificacoes_push import FCM, _inscrever, limpar_inscricoes, push_ligado  # noqa: F401


@pytest.fixture(autouse=True)
def ambiente(app, dados_de_exemplo, tmp_path, monkeypatch):
    """Fotos em pasta temporaria, limite zerado e nada deixado no banco compartilhado."""
    monkeypatch.setitem(app.config, "PASTA_INCIDENTES", str(tmp_path))
    monkeypatch.setattr(servico, "_ultimas", {})
    sessao = abrir_sessao()
    tipos_antes = {t.id_tipo_infracao for t in sessao.query(TipoInfracao)}
    sessao.close()
    yield tmp_path
    servico.limpar_simulacoes(str(tmp_path))
    sessao = abrir_sessao()
    for tipo in sessao.query(TipoInfracao).filter(TipoInfracao.nome.in_(NOMES_DOS_TIPOS.values())):
        if tipo.id_tipo_infracao not in tipos_antes:
            sessao.delete(tipo)
    sessao.commit()
    sessao.close()


def _id_camera():
    sessao = abrir_sessao()
    try:
        return sessao.query(Camera).filter(Camera.codigo_identificador == "CAM-01").one().id_camera
    finally:
        sessao.close()


def _simular(cliente, epi="capacete", gravidade=""):
    return cliente.post("/simulacao/incidente", data={"camera": _id_camera(), "epi": epi, "gravidade": gravidade})


def _total(simulado):
    sessao = abrir_sessao()
    try:
        return sessao.query(Incidente).filter(Incidente.simulado.is_(simulado)).count()
    finally:
        sessao.close()


def test_supervisor_e_recusado(cliente, usuarios_teste):
    entrar(cliente, usuarios_teste["supervisor_email"])
    pagina = cliente.get("/perfil").get_data(as_text=True)
    assert "Simular incidente" not in pagina and "Limpar simulações" not in pagina
    assert _simular(cliente).status_code == 403
    assert cliente.post("/simulacao/limpar").status_code == 403
    assert _total(True) == 0


@pytest.mark.parametrize("perfil", ["gestor_email", "tecnico_email"])
def test_gestor_e_tecnico_veem_os_botoes(cliente, usuarios_teste, perfil):
    entrar(cliente, usuarios_teste[perfil])
    pagina = cliente.get("/perfil").get_data(as_text=True)
    assert "Simular incidente" in pagina and "Simular agora" in pagina and "Limpar simulações" in pagina
    assert "CAM-01" in pagina and "Enviar notificação de teste" not in pagina


def test_exige_csrf(app, usuarios_teste, csrf_ligado):
    with app.test_client() as c:
        entrar(c, usuarios_teste["gestor_email"])
        assert _simular(c).status_code == 403
        assert c.post("/simulacao/limpar").status_code == 403
        token = c.get_cookie("csrf_access_token").value
        r = c.post("/simulacao/incidente", data={"camera": _id_camera(), "epi": "oculos", "csrf_token": token})
        assert r.status_code == 201


def test_push_no_formato_do_real(cliente, usuarios_teste, push_ligado, ambiente):
    _inscrever(cliente, usuarios_teste, "gestor_email", FCM + "sim")
    entrar(cliente, usuarios_teste["tecnico_email"])
    r = _simular(cliente, epi="capacete", gravidade="critica")
    assert r.status_code == 201
    id_inc = r.get_json()["id"]

    dados = push_ligado.enviados[-1]["dados"]
    assert dados["titulo"] == "Infração de EPI — Linha de Montagem"
    epi, resto = dados["corpo"].split("\n")
    assert epi == "EPI ausente: capacete"
    assert resto.startswith("Câmera CAM-01 · gravidade crítica · ") and len(resto.split(" · ")[-1]) == 5
    assert dados["url"] == f"/gestor/alertas/{id_inc}"
    texto = f"{dados['titulo']} {dados['corpo']}".lower()
    assert "teste" not in texto and "simula" not in texto

    sessao = abrir_sessao()
    try:
        incidente = sessao.get(Incidente, id_inc)
        assert incidente.simulado and incidente.gravidade == "critica"
        assert (ambiente / incidente.caminho_snapshot.split("/")[-1]).stat().st_size > 0  # imagem de exemplo
        log = (
            sessao.query(Log)
            .filter(Log.acao_realizada == "SIMULACAO_INCIDENTE", Log.id_registro_afetado == id_inc)
            .order_by(Log.id_log.desc())
            .first()
        )
        assert log.usuario.email == usuarios_teste["tecnico_email"] and log.data_hora is not None
        assert sessao.query(NotificacaoPush).filter(NotificacaoPush.fk_Incidente_id_incidente == id_inc).count() == 1
    finally:
        sessao.close()


def test_gravidade_padrao_segue_a_regra_de_epi(cliente, usuarios_teste):
    entrar(cliente, usuarios_teste["gestor_email"])
    id_inc = _simular(cliente, epi="ambos").get_json()["id"]
    sessao = abrir_sessao()
    try:
        incidente = sessao.get(Incidente, id_inc)
        assert incidente.tipo_infracao.nome == "Sem capacete e óculos" and incidente.gravidade == "grave"
    finally:
        sessao.close()


def test_aparece_ao_vivo_com_selo_e_fica_fora_do_relatorio(cliente, usuarios_teste):
    hoje = date.today()
    pedido = Pedido("incidentes", date(hoje.year - 1, hoje.month, 1), hoje, "")
    com = Pedido("incidentes", pedido.inicio, hoje, "", incluir_simulacoes=True)

    def relatorio(p):
        sessao = abrir_sessao()
        try:
            return (
                [linha[0] for linha in coletar_dados(sessao, p)["linhas"]],
                montar_dados_ia(sessao, p, "Gestor")["incidentes"]["total"],
            )
        finally:
            sessao.close()

    antes_linhas, antes_ia = relatorio(pedido)
    entrar(cliente, usuarios_teste["gestor_email"])
    ultimo = cliente.get("/visao/novidades").get_json()["ultimo_id"]
    id_inc = _simular(cliente).get_json()["id"]

    novos = cliente.get(f"/visao/novidades?depois={ultimo}").get_json()["novos"]
    assert [n["id"] for n in novos] == [id_inc]  # toast e lista ao vivo
    for url in ("/gestor/", "/gestor/alertas", f"/gestor/alertas/{id_inc}"):
        pagina = cliente.get(url).get_data(as_text=True)
        assert "Sem capacete" in pagina and "selo-simulacao" in pagina

    assert relatorio(pedido) == (antes_linhas, antes_ia)  # oficial: sem a simulacao
    linhas, total_ia = relatorio(com)
    assert f"#A-{id_inc}" in linhas and total_ia == antes_ia + 1  # opcao de incluir


def test_limpar_nao_apaga_incidentes_reais(cliente, usuarios_teste, ambiente):
    reais = _total(False)
    entrar(cliente, usuarios_teste["gestor_email"])
    assert _simular(cliente).status_code == 201
    assert _total(True) == 1
    r = cliente.post("/simulacao/limpar", follow_redirects=True)
    assert "1 simulação(ões) removida(s)" in r.get_data(as_text=True)
    assert _total(True) == 0 and _total(False) == reais
    assert list(ambiente.glob("*.jpg")) == []


def test_limite_de_10_segundos_por_usuario(cliente, usuarios_teste, monkeypatch):
    relogio = SimpleNamespace(agora=1000.0)
    monkeypatch.setattr(servico, "time", SimpleNamespace(monotonic=lambda: relogio.agora))
    entrar(cliente, usuarios_teste["gestor_email"])
    assert _simular(cliente).status_code == 201
    relogio.agora += 9
    r = _simular(cliente)
    assert r.status_code == 429 and "Aguarde" in r.get_json()["mensagem"]
    assert _total(True) == 1
    cliente.post("/logout")
    entrar(cliente, usuarios_teste["tecnico_email"])  # o limite e de cada usuario
    assert _simular(cliente).status_code == 201
    cliente.post("/logout")
    entrar(cliente, usuarios_teste["gestor_email"])
    relogio.agora += 2
    assert _simular(cliente).status_code == 201
