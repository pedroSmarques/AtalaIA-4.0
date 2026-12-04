"""Campo "setor" dos formularios: carga inicial, "Outro (digitar)", validacao e escape.

Testes automatizados (pytest), fora do MVC.
"""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.setores import SETORES_PADRAO, chave_do_nome, garantir_setores_padrao
from src.models import Setor


@pytest.fixture
def banco_vazio():
    """Banco proprio so com a tabela de setores (nao mexe nos setores dos outros testes)."""
    motor = create_engine("sqlite:///:memory:")
    Setor.__table__.create(bind=motor)
    sessao = sessionmaker(bind=motor)()
    yield sessao
    sessao.close()


def test_carga_inicial_cria_os_setores_padrao(banco_vazio):
    assert garantir_setores_padrao(banco_vazio) == len(SETORES_PADRAO) == 11
    nomes = {s.nome_setor for s in banco_vazio.query(Setor).all()}
    assert {"Produção", "Soldagem", "Área Externa", "Controle de Qualidade"} <= nomes
    assert all(s.nivel_risco is not None for s in banco_vazio.query(Setor).all())


def test_carga_inicial_nao_duplica_ao_rodar_de_novo(banco_vazio):
    garantir_setores_padrao(banco_vazio)
    assert garantir_setores_padrao(banco_vazio) == 0
    assert banco_vazio.query(Setor).count() == len(SETORES_PADRAO)


def test_carga_inicial_respeita_setor_ja_cadastrado_sem_acento_ou_maiuscula(banco_vazio):
    banco_vazio.add(Setor(nome_setor="PRODUCAO", nivel_risco=SETORES_PADRAO[0][1]))
    banco_vazio.commit()
    assert garantir_setores_padrao(banco_vazio) == len(SETORES_PADRAO) - 1
    assert banco_vazio.query(Setor).count() == len(SETORES_PADRAO)


def test_chave_do_nome_ignora_acento_maiuscula_e_espaco():
    assert chave_do_nome("  Pátio ") == chave_do_nome("PATIO") == chave_do_nome("pátio")


# ------------------------------------------------------------------
# "Outro (digitar)": gestor e tecnico criam; supervisor so escolhe; nome ruim e recusado
# ------------------------------------------------------------------
from flask import render_template_string  # noqa: E402

from app.setores import ler_setor_do_form  # noqa: E402
from src.database import abrir_sessao  # noqa: E402
from src.models import Camera, CargoEnum, Usuario  # noqa: E402
from tests.conftest import entrar  # noqa: E402


def _logado(app, usuarios_teste, perfil):
    c = app.test_client()
    entrar(c, usuarios_teste[perfil], usuarios_teste["senha"])
    return c


def _setores_com_nome(nome):
    sessao = abrir_sessao()
    try:
        return [s.nome_setor for s in sessao.query(Setor).all() if chave_do_nome(s.nome_setor) == chave_do_nome(nome)]
    finally:
        sessao.close()


def _camera(codigo):
    sessao = abrir_sessao()
    try:
        cam = sessao.query(Camera).filter_by(codigo_identificador=codigo).first()
        return None if cam is None else (cam.codigo_identificador, cam.setor.nome_setor, cam.setor.nivel_risco.value)
    finally:
        sessao.close()


def _dados_camera(codigo, **extra):
    return {
        "codigo_identificador": codigo,
        "url_rtsp_stream": "rtsp://x/9",
        "fps_operacao": "15",
        "status": "ativa",
        **extra,
    }


def test_gestor_cria_setor_pelo_outro_ao_salvar_a_camera(app, usuarios_teste, dados_de_exemplo):
    c = _logado(app, usuarios_teste, "gestor_email")
    r = c.post("/gestor/cameras", data=_dados_camera("CAM-OUTRO", setor="__outro__", setor_novo="  Corte   a Laser "))
    assert r.status_code == 302
    assert _setores_com_nome("Corte a Laser") == ["Corte a Laser"]  # espacos sobrando saem
    assert _camera("CAM-OUTRO") == ("CAM-OUTRO", "Corte a Laser", "medio")  # ja ficou selecionado


def test_tecnico_cria_setor_pelo_outro_ao_salvar_a_conta(app, usuarios_teste):
    c = _logado(app, usuarios_teste, "tecnico_email")
    r = c.post(
        "/tecnico/usuarios",
        data={
            "nome": "Pessoa Nova",
            "email": "nova.setor@teste.com",
            "cpf": "123.456.789-09",
            "cargo": "Supervisor",
            "senha": "senha_provisoria_1",
            "setores_outro": "1",
            "setores_novo": "Estamparia",
        },
    )
    assert r.status_code == 302
    assert _setores_com_nome("Estamparia") == ["Estamparia"]
    sessao = abrir_sessao()
    try:
        u = sessao.query(Usuario).filter_by(email="nova.setor@teste.com").first()
        assert [s.nome_setor for s in u.setores] == ["Estamparia"]
    finally:
        sessao.close()


def test_supervisor_nao_cria_setor(app, usuarios_teste):
    sessao = abrir_sessao()
    try:
        id_setor, erro, criado = ler_setor_do_form(
            sessao, {"setor": "__outro__", "setor_novo": "Setor do Supervisor"}, CargoEnum.Supervisor
        )
        sessao.rollback()
    finally:
        sessao.close()
    assert id_setor is None and criado is None and "já cadastrados" in erro
    # e nenhuma tela de gestor aceita o POST dele
    c = _logado(app, usuarios_teste, "supervisor_email")
    assert (
        c.post(
            "/gestor/cameras", data=_dados_camera("CAM-SUP", setor="__outro__", setor_novo="Setor do Supervisor")
        ).status_code
        == 403
    )
    assert (
        c.post("/gestor/setores", data={"nome_setor": "Setor do Supervisor", "nivel_risco": "baixo"}).status_code == 403
    )
    assert _setores_com_nome("Setor do Supervisor") == [] and _camera("CAM-SUP") is None


@pytest.mark.parametrize(
    "texto", ["", "   ", "A", "x" * 61, "Linha de Montagem", "LINHA DE MONTAGEM", "  linha  de montagem "]
)
def test_nome_vazio_curto_longo_ou_repetido_e_recusado(app, usuarios_teste, dados_de_exemplo, texto):
    c = _logado(app, usuarios_teste, "gestor_email")
    codigo = f"CAM-RUIM-{abs(hash(texto)) % 10000}"
    r = c.post(
        "/gestor/cameras", data=_dados_camera(codigo, setor="__outro__", setor_novo=texto), follow_redirects=True
    )
    assert r.status_code == 200
    assert _camera(codigo) is None  # a camera nao foi criada
    assert len(_setores_com_nome("Linha de Montagem")) == 1  # nem setor repetido
    assert _setores_com_nome("x" * 61) == [] and _setores_com_nome("A") == []


def test_acento_e_maiuscula_contam_como_nome_repetido(app, usuarios_teste, dados_de_exemplo):
    c = _logado(app, usuarios_teste, "gestor_email")
    c.post("/gestor/setores", data={"nome_setor": "Inspeção", "nivel_risco": "baixo"})
    c.post("/gestor/setores", data={"nome_setor": "INSPECAO", "nivel_risco": "baixo"})
    c.post("/gestor/cameras", data=_dados_camera("CAM-INSP", setor="__outro__", setor_novo="inspeçao"))
    assert _setores_com_nome("Inspeção") == ["Inspeção"] and _camera("CAM-INSP") is None


def test_setor_com_html_aparece_escapado(app, usuarios_teste, dados_de_exemplo):
    c = _logado(app, usuarios_teste, "gestor_email")
    perigoso = "<script>alert(1)</script>"
    c.post("/gestor/cameras", data=_dados_camera("CAM-XSS", setor="__outro__", setor_novo=perigoso))
    assert _setores_com_nome(perigoso) == [perigoso]
    for rota in ("/gestor/cameras", "/gestor/setores"):
        corpo = c.get(rota).get_data(as_text=True)
        assert perigoso not in corpo, rota
        assert "&lt;script&gt;alert(1)&lt;/script&gt;" in corpo, rota
    c2 = _logado(app, usuarios_teste, "tecnico_email")
    corpo = c2.get("/tecnico/usuarios").get_data(as_text=True)
    assert perigoso not in corpo and "&lt;script&gt;" in corpo


def test_campo_mostra_setores_do_banco_em_ordem_e_a_opcao_outro_conforme_o_perfil(
    app, usuarios_teste, dados_de_exemplo
):
    macro = "{% from 'componentes/formulario.html' import campo_setor with context %}{{ campo_setor('x') }}"
    with app.test_request_context():
        html_gestor = render_template_string(macro, setores=_setores_ordenados(), usuario_cargo="Gestor", csrf_token="")
        html_supervisor = render_template_string(
            macro, setores=_setores_ordenados(), usuario_cargo="Supervisor", csrf_token=""
        )
    assert (
        "Selecione o setor" in html_gestor and "Outro (digitar)" in html_gestor and 'name="setor_novo"' in html_gestor
    )
    assert "Selecione o setor" in html_supervisor
    assert "Outro (digitar)" not in html_supervisor and "setor_novo" not in html_supervisor
    nomes = [s for s in _setores_ordenados()]
    assert [n.nome_setor for n in nomes] == sorted((n.nome_setor for n in nomes), key=chave_do_nome)
    assert (
        html_gestor.index(">Selecione o setor<")
        < html_gestor.index(">Linha de Montagem</option>")
        < html_gestor.index(">Outro (digitar)<")
    )


def _setores_ordenados():
    from src.dao.setor_dao import SetorDAO

    sessao = abrir_sessao()
    try:
        lista = SetorDAO(sessao).listar_todos()
        sessao.expunge_all()
        return lista
    finally:
        sessao.close()
