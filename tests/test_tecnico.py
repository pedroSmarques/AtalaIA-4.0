"""
Perfil Tecnico de TI: gestao de contas, sessao derrubada na hora, logs de seguranca
(SQLi/XSS, CSRF, JWT, 403, rate limit, upload), manutencao de cameras e menor privilegio.

Testes automatizados (pytest), fora do MVC.
"""

import io
import itertools
import json
from types import SimpleNamespace

import bcrypt
import pytest

from app.notificacoes import push
from app.seguranca import eventos as seg
from src.dao.configuracao_dao import ConfiguracaoDAO
from src.database import abrir_sessao
from src.models import (
    Camera,
    CargoEnum,
    EventoSeguranca,
    HistoricoConta,
    InscricaoPush,
    Log,
    NivelRiscoEnum,
    Setor,
    StatusCameraEnum,
    StatusContaEnum,
    Usuario,
)
from tests.conftest import entrar

FCM = "https://fcm.googleapis.com/fcm/send/"
SENHA = "Provisoria@123"
_cpfs = itertools.count(1)


# ---------------------------------------------------------------- ajudantes
def _logado(app, usuarios_teste, perfil, ip=None):
    c = app.test_client()
    if ip:
        c.environ_base["REMOTE_ADDR"] = ip
    entrar(c, usuarios_teste[perfil], usuarios_teste["senha"])
    return c


def _usuario(email):
    sessao = abrir_sessao()
    try:
        u = sessao.query(Usuario).filter(Usuario.email == email).first()
        if u is not None:
            sessao.expunge(u)
        return u
    finally:
        sessao.close()


def _criar_conta(email, cargo=CargoEnum.Gestor, troca=False, cpf=None):
    sessao = abrir_sessao()
    try:
        u = Usuario(
            cpf=cpf or f"700.000.{next(_cpfs):03d}-00",
            nome="Conta Teste",
            email=email,
            senha_hash=bcrypt.hashpw(SENHA.encode(), bcrypt.gensalt()).decode(),
            cargo=cargo,
            status_conta=StatusContaEnum.ativo,
            troca_senha_obrigatoria=troca,
        )
        sessao.add(u)
        sessao.commit()
        return u.id_usuario
    finally:
        sessao.close()


def _eventos(tipo=None, ip=None):
    sessao = abrir_sessao()
    try:
        q = sessao.query(EventoSeguranca)
        if tipo:
            q = q.filter(EventoSeguranca.tipo == tipo)
        if ip:
            q = q.filter(EventoSeguranca.ip_origem == ip)
        itens = q.order_by(EventoSeguranca.id_evento).all()
        for e in itens:
            sessao.expunge(e)
        return itens
    finally:
        sessao.close()


def _acoes_de_log():
    sessao = abrir_sessao()
    try:
        return [l.acao_realizada for l in sessao.query(Log).all()]
    finally:
        sessao.close()


@pytest.fixture
def push_ligado(monkeypatch):
    monkeypatch.setitem(push._config, "publica", "chave-publica-teste")
    monkeypatch.setitem(push._config, "privada", "chave-privada-teste")
    monkeypatch.setattr(push, "_agendar", lambda funcao, *args: funcao(*args))
    monkeypatch.setattr(seg, "_ultimo_alerta", {})
    enviados = []
    monkeypatch.setattr(
        push,
        "webpush",
        lambda subscription_info, data, **kw: enviados.append(
            {"endpoint": subscription_info["endpoint"], "dados": json.loads(data)}
        ),
    )
    yield SimpleNamespace(enviados=enviados)
    sessao = abrir_sessao()
    try:
        sessao.query(InscricaoPush).delete()
        sessao.commit()
    finally:
        sessao.close()


def _inscrever(cliente, endpoint):
    r = cliente.post(
        "/notificacoes/push/inscrever", json={"endpoint": endpoint, "keys": {"p256dh": "B" * 87, "auth": "a" * 22}}
    )
    assert r.status_code == 201


NOVA_CONTA = {
    "nome": "Bruna Nova",
    "email": "bruna.nova@teste.com",
    "cpf": "222.333.444-55",
    "cargo": "Supervisor",
    "senha": SENHA,
}


# ================================================================ contas
def test_tecnico_cadastra_conta_com_senha_provisoria(app, usuarios_teste):
    c = _logado(app, usuarios_teste, "tecnico_email")
    r = c.post("/tecnico/usuarios", data=NOVA_CONTA)
    assert r.status_code == 302
    u = _usuario("bruna.nova@teste.com")
    assert u.cargo == CargoEnum.Supervisor and u.status_conta == StatusContaEnum.ativo
    assert u.troca_senha_obrigatoria is True
    assert "USUARIO_CRIADO" in _acoes_de_log()

    # primeiro acesso: so abre a troca de senha
    novo = app.test_client()
    r = novo.post("/login", data={"email": "bruna.nova@teste.com", "senha_hash": SENHA})
    assert r.status_code == 302 and r.headers["Location"].endswith("/primeiro-acesso")
    assert novo.get("/supervisor").headers["Location"].endswith("/primeiro-acesso")
    # repetir a senha provisoria nao vale
    r = novo.post("/primeiro-acesso", data={"nova_senha": SENHA, "confirmar_senha": SENHA})
    assert r.status_code == 400 and "diferente da provisória" in r.get_data(as_text=True)
    r = novo.post("/primeiro-acesso", data={"nova_senha": "MinhaSenha#2026", "confirmar_senha": "MinhaSenha#2026"})
    assert r.status_code == 302 and r.headers["Location"].endswith("/supervisor")
    assert novo.get("/supervisor").status_code == 200
    assert _usuario("bruna.nova@teste.com").troca_senha_obrigatoria is False


def test_tecnico_so_cria_gestor_ou_supervisor(app, usuarios_teste):
    c = _logado(app, usuarios_teste, "tecnico_email")
    c.post(
        "/tecnico/usuarios",
        data={**NOVA_CONTA, "email": "outro.tec@teste.com", "cpf": "999.888.777-66", "cargo": "Tecnico"},
    )
    assert _usuario("outro.tec@teste.com") is None
    # e nao mexe em conta de tecnico
    eu = _usuario(usuarios_teste["tecnico_email"])
    r = c.post(f"/tecnico/usuarios/{eu.id_usuario}/desativar", data={"motivo": "x", "solicitado_por": "y"})
    assert r.status_code == 403


@pytest.mark.parametrize("perfil", ["gestor_email", "supervisor_email"])
def test_gestor_e_supervisor_nao_gerenciam_contas(app, usuarios_teste, perfil):
    alvo = _criar_conta(f"alvo.{perfil}@teste.com", CargoEnum.Supervisor)
    c = _logado(app, usuarios_teste, perfil)
    assert c.get("/tecnico/usuarios").status_code == 403
    assert (
        c.post(
            "/tecnico/usuarios", data={**NOVA_CONTA, "email": f"x.{perfil}@teste.com", "cpf": "111.222.333-44"}
        ).status_code
        == 403
    )
    assert c.post(f"/tecnico/usuarios/{alvo}/desativar", data={"motivo": "m", "solicitado_por": "s"}).status_code == 403
    assert (
        c.post(
            f"/tecnico/usuarios/{alvo}/editar", data={"nome": "Hack", "email": "h@x.com", "cargo": "Gestor"}
        ).status_code
        == 403
    )
    assert _usuario(f"x.{perfil}@teste.com") is None
    assert _usuario(f"alvo.{perfil}@teste.com").status_conta == StatusContaEnum.ativo


def test_desativar_exige_motivo_e_quem_pediu(app, usuarios_teste):
    alvo = _criar_conta("sem.motivo@teste.com")
    c = _logado(app, usuarios_teste, "tecnico_email")
    c.post(f"/tecnico/usuarios/{alvo}/desativar", data={"motivo": "", "solicitado_por": "Ana, RH"})
    c.post(f"/tecnico/usuarios/{alvo}/desativar", data={"motivo": "Desligamento", "solicitado_por": "  "})
    assert _usuario("sem.motivo@teste.com").status_conta == StatusContaEnum.ativo


def test_conta_desativada_perde_o_acesso_na_hora_e_reativar_fica_registrado(app, usuarios_teste):
    _criar_conta("vai.sair@teste.com", CargoEnum.Gestor)
    pessoa = app.test_client()
    entrar(pessoa, "vai.sair@teste.com", SENHA)
    assert pessoa.get("/gestor").status_code == 200

    tec = _logado(app, usuarios_teste, "tecnico_email")
    alvo = _usuario("vai.sair@teste.com")
    r = tec.post(
        f"/tecnico/usuarios/{alvo.id_usuario}/desativar",
        data={"motivo": "Desligamento da empresa", "solicitado_por": "Ana Souza, Gerente de RH"},
    )
    assert r.status_code == 302
    depois = _usuario("vai.sair@teste.com")
    assert depois.status_conta == StatusContaEnum.inativo  # inativa, nunca apagada
    assert depois.versao_sessao == alvo.versao_sessao + 1

    # a sessao que ja estava aberta cai na proxima requisicao (o token ainda nao venceu)
    r = pessoa.get("/gestor")
    assert r.status_code == 302 and "/login" in r.headers["Location"]
    assert pessoa.get_cookie("access_token_cookie") is None
    assert pessoa.post("/token/renovar").headers["Location"].endswith("/login")
    assert (
        app.test_client().post("/login", data={"email": "vai.sair@teste.com", "senha_hash": SENHA}).status_code == 401
    )
    assert any(e.trecho_entrada == f"usuario {alvo.id_usuario}" for e in _eventos("SESSAO_REVOGADA"))

    # reativar: volta a entrar e fica no historico (com motivo e quem pediu)
    tec.post(
        f"/tecnico/usuarios/{alvo.id_usuario}/reativar",
        data={"motivo": "Recontratado", "solicitado_por": "Ana Souza, Gerente de RH"},
    )
    assert _usuario("vai.sair@teste.com").status_conta == StatusContaEnum.ativo
    sessao = abrir_sessao()
    try:
        hist = [
            (h.acao, h.motivo, h.solicitado_por)
            for h in sessao.query(HistoricoConta)
            .filter(HistoricoConta.fk_Usuarios_id_usuario == alvo.id_usuario)
            .order_by(HistoricoConta.id_historico)
        ]
    finally:
        sessao.close()
    assert hist == [
        ("desativada", "Desligamento da empresa", "Ana Souza, Gerente de RH"),
        ("reativada", "Recontratado", "Ana Souza, Gerente de RH"),
    ]
    assert {"USUARIO_DESATIVADO", "USUARIO_REATIVADO"} <= set(_acoes_de_log())
    html = tec.get("/tecnico/usuarios").get_data(as_text=True)
    assert "Desligamento da empresa" in html and "Recontratado" in html
    entrar(app.test_client(), "vai.sair@teste.com", SENHA)


# ================================================================ menor privilegio
def test_tecnico_recebe_403_nos_incidentes(app, usuarios_teste, dados_de_exemplo):
    c = _logado(app, usuarios_teste, "tecnico_email", ip="10.40.3.1")
    for rota in (
        "/gestor/alertas",
        "/gestor/alertas/1",
        "/supervisor/alertas",
        "/supervisor/alertas/1",
        "/visao/novidades",
        "/avisos/cameras",
    ):
        assert c.get(rota).status_code == 403, rota
    assert len(_eventos("ACESSO_NEGADO", ip="10.40.3.1")) == 6
    html = c.get("/tecnico").get_data(as_text=True)
    assert "data-novidades" not in html and "/gestor/alertas" not in html and ">Alertas<" not in html


# ================================================================ SQLi / XSS
def test_sql_injection_no_login_gera_evento_e_nao_executa(app, usuarios_teste):
    sessao = abrir_sessao()
    antes = sessao.query(Usuario).count()
    sessao.close()
    c = app.test_client()
    c.environ_base["REMOTE_ADDR"] = "10.50.0.1"
    r = c.post("/login", data={"email": "admin@x.com' OR '1'='1' --", "senha_hash": "qualquercoisa"})
    assert r.status_code == 401  # nao entrou
    ev = _eventos("SQL_INJECTION", ip="10.50.0.1")
    assert len(ev) == 1 and "OR '1'='1'" in ev[0].trecho_entrada and ev[0].rota == "/login"
    assert "qualquercoisa" not in (ev[0].trecho_entrada or "")  # senha nunca vai para o log
    sessao = abrir_sessao()
    assert sessao.query(Usuario).count() == antes  # nada foi apagado/alterado
    sessao.close()
    from app.autenticacao.servico import limpar_tentativas

    limpar_tentativas("10.50.0.1")


def test_sqli_no_filtro_do_log_nao_quebra_a_consulta(app, usuarios_teste):
    c = _logado(app, usuarios_teste, "tecnico_email", ip="10.50.0.2")
    r = c.get("/tecnico/logs", query_string={"ip": "1' UNION SELECT senha_hash FROM Usuarios --"})
    assert (
        r.status_code == 200 and "senha_hash" not in r.get_data(as_text=True).split("<main")[1].split("Eventos</h2>")[0]
    )
    assert len(_eventos("SQL_INJECTION", ip="10.50.0.2")) == 1


def test_xss_armazenado_aparece_escapado(app, usuarios_teste):
    c = _logado(app, usuarios_teste, "tecnico_email", ip="10.50.0.3")
    carga = "<script>alert('xss')</script>"
    c.post(
        "/tecnico/usuarios", data={**NOVA_CONTA, "nome": carga, "email": "xss.nome@teste.com", "cpf": "555.666.777-88"}
    )
    c.get("/tecnico/logs", query_string={"tipo": carga})
    eventos = _eventos("XSS", ip="10.50.0.3")
    assert len(eventos) == 2 and all("<script>" in e.trecho_entrada for e in eventos)  # guardado cru...

    escapado = "&lt;script&gt;alert(&#39;xss&#39;)&lt;/script&gt;"
    for pagina in ("/tecnico/logs", f"/tecnico/logs/{eventos[0].id_evento}", "/tecnico/usuarios"):
        html = c.get(pagina).get_data(as_text=True)
        assert carga not in html, pagina  # ...e mostrado so como texto
        assert escapado in html, pagina


def test_trecho_tira_tokens_e_corta_em_200(app):
    from werkzeug.datastructures import MultiDict

    from app.seguranca.deteccao import inspecionar, limpar_trecho

    achados = inspecionar(
        MultiDict({"busca": "x' or 1=1 -- " + "a" * 500}), MultiDict({"senha": "<script>", "csrf_token": "' or 1=1"})
    )
    assert set(achados) == {"SQL_INJECTION"} and len(achados["SQL_INJECTION"]) == 200
    assert "[token removido]" in limpar_trecho("<img src=x> eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.assinatura")
    assert (
        inspecionar(MultiDict({"nome": "Maria D'Ávila", "descricao": "Lente suja; trocar amanhã"}), MultiDict()) == {}
    )


# ================================================================ outros eventos
def test_csrf_invalido_gera_evento(app, usuarios_teste, csrf_ligado):
    c = _logado(app, usuarios_teste, "tecnico_email", ip="10.60.0.1")
    assert c.post("/tecnico/configuracoes", data={"alerta_ip_limite": "1"}).status_code == 403
    assert len(_eventos("CSRF_INVALIDO", ip="10.60.0.1")) == 1
    assert _eventos("ACESSO_NEGADO", ip="10.60.0.1") == []  # nao conta duas vezes


def test_jwt_adulterado_gera_evento(app):
    c = app.test_client()
    c.environ_base["REMOTE_ADDR"] = "10.60.0.2"
    c.set_cookie("access_token_cookie", "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.falsa")
    assert "/login" in c.get("/tecnico").headers["Location"]
    ev = _eventos("JWT_INVALIDO", ip="10.60.0.2")
    assert len(ev) == 1 and "eyJ" not in (ev[0].trecho_entrada or "")
    for _ in range(seg.JWT_LIMITE - 1):
        c.get("/tecnico")
    assert len(_eventos("JWT_EXCESSO", ip="10.60.0.2")) == 1


def test_login_falho_repetido_e_rate_limit(app, usuarios_teste):
    c = app.test_client()
    c.environ_base["REMOTE_ADDR"] = "10.60.0.3"
    for _ in range(5):
        c.post("/login", data={"email": usuarios_teste["gestor_email"], "senha_hash": "errada123"})
    assert (
        c.post("/login", data={"email": usuarios_teste["gestor_email"], "senha_hash": "errada123"}).status_code == 429
    )
    assert len(_eventos("LOGIN_FALHO_REPETIDO", ip="10.60.0.3")) == 3
    assert len(_eventos("RATE_LIMIT", ip="10.60.0.3")) == 1
    from app.autenticacao.servico import limpar_tentativas

    limpar_tentativas("10.60.0.3")


def test_upload_falso_gera_evento(app, usuarios_teste):
    c = _logado(app, usuarios_teste, "supervisor_email", ip="10.60.0.4")
    falso = (io.BytesIO(b"<?php system($_GET['c']); ?>"), "foto.jpg")
    c.post("/perfil/dados", data={"nome": "Rafael Teste", "foto": falso}, content_type="multipart/form-data")
    ev = _eventos("UPLOAD_RECUSADO", ip="10.60.0.4")
    assert len(ev) == 1 and "foto.jpg" in ev[0].trecho_entrada


def test_push_ao_tecnico_quando_ip_passa_do_limite(app, usuarios_teste, push_ligado):
    tec = _logado(app, usuarios_teste, "tecnico_email")
    _inscrever(tec, FCM + "tecnico-seg")
    sessao = abrir_sessao()
    ConfiguracaoDAO(sessao).definir("alerta_ip_limite", "2")
    sessao.close()
    try:
        atacante = app.test_client()
        atacante.environ_base["REMOTE_ADDR"] = "10.70.0.1"
        for _ in range(4):
            atacante.get("/login", query_string={"q": "<script>alert(1)</script>"})
    finally:
        sessao = abrir_sessao()
        ConfiguracaoDAO(sessao).definir("alerta_ip_limite", "10")
        sessao.close()
    alertas = [e for e in push_ligado.enviados if e["dados"]["titulo"].startswith("Alerta de segurança")]
    assert len(alertas) == 1  # 3o evento passou de 2; o 4o nao repete
    assert "10.70.0.1" in alertas[0]["dados"]["corpo"] and alertas[0]["endpoint"] == FCM + "tecnico-seg"


def test_tela_de_logs_filtra_e_mostra_contadores(app, usuarios_teste):
    c = _logado(app, usuarios_teste, "tecnico_email")
    c.environ_base["REMOTE_ADDR"] = "10.80.0.1"
    c.get("/tecnico/logs", query_string={"q": "1 union select 1"})
    c.environ_base["REMOTE_ADDR"] = "127.0.0.1"
    html = c.get(
        "/tecnico/logs",
        query_string={
            "ip": "10.80.0.1",
            "tipo": "SQL_INJECTION",
            "gravidade": "alta",
            "de": "2020-01-01",
            "ate": "2099-12-31",
        },
    ).get_data(as_text=True)
    assert "1 evento no filtro atual" in html and "10.80.0.1" in html
    html = c.get("/tecnico/logs", query_string={"ip": "10.80.0.1", "tipo": "XSS"}).get_data(as_text=True)
    assert "Nenhum evento de segurança encontrado" in html


# ================================================================ cameras
@pytest.fixture
def camera_patio(app):
    sessao = abrir_sessao()
    try:
        setor = Setor(nome_setor="Pátio", descricao="", nivel_risco=NivelRiscoEnum.medio)
        sessao.add(setor)
        sessao.flush()
        cam = Camera(
            codigo_identificador="CAM-PATIO",
            url_rtsp_stream="rtsp://patio/1",
            status=StatusCameraEnum.ativa,
            fps_operacao=10,
            fk_Setor_id_setor=setor.id_setor,
        )
        sessao.add(cam)
        sessao.commit()
        return SimpleNamespace(id=cam.id_camera, id_setor=setor.id_setor)
    finally:
        sessao.close()


def test_defeito_avisa_gestor_e_supervisor_do_setor(app, usuarios_teste, camera_patio, push_ligado):
    gestor = _logado(app, usuarios_teste, "gestor_email")
    _inscrever(gestor, FCM + "gestor-cam")
    # supervisor de outro setor nao recebe
    _criar_conta("sup.outro@teste.com", CargoEnum.Supervisor)
    sessao = abrir_sessao()
    from src.dao.usuario_dao import UsuarioDAO

    outro_setor = sessao.query(Setor).filter(Setor.id_setor != camera_patio.id_setor).first().id_setor
    UsuarioDAO(sessao).definir_setores(_usuario("sup.outro@teste.com").id_usuario, [outro_setor])
    sessao.close()
    sup = app.test_client()
    entrar(sup, "sup.outro@teste.com", SENHA)
    _inscrever(sup, FCM + "sup-outro")

    ultimo = gestor.get("/avisos/cameras").get_json()["ultimo_id"]
    tec = _logado(app, usuarios_teste, "tecnico_email")
    base = {"url_rtsp_stream": "rtsp://patio/1", "fps_operacao": "10"}
    tec.post(f"/tecnico/cameras/{camera_patio.id}/editar", data={**base, "status": "defeito", "descricao_status": ""})
    assert _camera(camera_patio.id).status == StatusCameraEnum.ativa  # sem descricao: recusado

    tec.post(
        f"/tecnico/cameras/{camera_patio.id}/editar",
        data={**base, "status": "defeito", "descricao_status": "Lente trincada"},
    )
    cam = _camera(camera_patio.id)
    assert cam.status == StatusCameraEnum.defeito and cam.descricao_status == "Lente trincada" and cam.status_desde
    assert "CAMERA_DEFEITO" in _acoes_de_log()

    destinos = {e["endpoint"]: e["dados"] for e in push_ligado.enviados}
    assert FCM + "gestor-cam" in destinos and FCM + "sup-outro" not in destinos
    assert destinos[FCM + "gestor-cam"]["titulo"] == "Câmera com defeito — Pátio"

    novos = gestor.get(f"/avisos/cameras?depois={ultimo}").get_json()["novos"]
    assert len(novos) == 1 and "CAM-PATIO" in novos[0]["texto"] and novos[0]["tipo"] == "defeito"
    assert sup.get(f"/avisos/cameras?depois={ultimo}").get_json()["novos"] == []  # outro setor

    # volta para ativa: a descricao some
    tec.post(f"/tecnico/cameras/{camera_patio.id}/editar", data={**base, "status": "ativa", "descricao_status": "x"})
    assert _camera(camera_patio.id).descricao_status is None


def _camera(id_camera):
    sessao = abrir_sessao()
    try:
        cam = sessao.get(Camera, id_camera)
        sessao.expunge(cam)
        return cam
    finally:
        sessao.close()


def test_comunicar_responsavel_gera_pdf_e_simula_envio(app, usuarios_teste, camera_patio):
    tec = _logado(app, usuarios_teste, "tecnico_email")
    tec.post(
        "/tecnico/configuracoes",
        data={
            "email_responsavel_ti": "chefe.ti@atalaia.com",
            "cargo_responsavel_ti": "Coordenador de TI",
            "alerta_ip_limite": "10",
        },
    )
    pdf = tec.get(f"/tecnico/cameras/{camera_patio.id}/comunicado.pdf")
    assert pdf.status_code == 200 and pdf.mimetype == "application/pdf" and pdf.data.startswith(b"%PDF")
    r = tec.post(f"/tecnico/cameras/{camera_patio.id}/comunicar", follow_redirects=True)
    html = r.get_data(as_text=True)
    assert "chefe.ti@atalaia.com" in html and "Envio simulado" in html
    sessao = abrir_sessao()
    try:
        log = sessao.query(Log).filter(Log.acao_realizada == "COMUNICADO_SIMULADO").order_by(Log.id_log.desc()).first()
        assert "chefe.ti@atalaia.com" in log.detalhes
    finally:
        sessao.close()
    assert (
        _logado(app, usuarios_teste, "gestor_email").post(f"/tecnico/cameras/{camera_patio.id}/comunicar").status_code
        == 403
    )


def test_dashboard_do_tecnico(app, usuarios_teste, dados_de_exemplo):
    c = _logado(app, usuarios_teste, "tecnico_email")
    html = c.get("/tecnico").get_data(as_text=True)
    for texto in ("CONTAS ATIVAS", "CONTAS INATIVAS", "Câmeras por situação", "EVENTOS DE SEGURANÇA", "Com defeito"):
        assert texto in html
