"""
Teste de fumaca: todas as telas de cada perfil abrem (200) COM dados no banco.
Pega erros que um banco vazio esconde (por exemplo, relacao lida depois de fechar a sessao).

Testes automatizados (pytest), fora do MVC.
"""

import pytest

from tests.conftest import entrar

PAGINAS = {
    "gestor_email": [
        "/gestor",
        "/gestor/alertas",
        "/gestor/alertas/1",
        "/gestor/cameras",
        "/gestor/setores",
        "/gestor/relatorios",
        "/gestor/logs",
        "/perfil",
    ],
    "supervisor_email": [
        "/supervisor",
        "/supervisor/alertas",
        "/supervisor/alertas/1",
        "/supervisor/cameras",
        "/supervisor/relatorio-ia",
        "/perfil",
    ],
    "tecnico_email": [
        "/tecnico",
        "/tecnico/usuarios",
        "/tecnico/cameras",
        "/tecnico/logs",
        "/tecnico/auditoria",
        "/tecnico/configuracoes",
        "/perfil",
    ],
}


@pytest.mark.parametrize("perfil", list(PAGINAS))
def test_todas_as_telas_abrem_com_dados(app, usuarios_teste, dados_de_exemplo, perfil):
    with app.test_client() as c:
        entrar(c, usuarios_teste[perfil], usuarios_teste["senha"])
        for rota in PAGINAS[perfil]:
            r = c.get(rota)
            assert r.status_code == 200, f"{rota} devolveu {r.status_code}"


@pytest.mark.parametrize(
    "perfil,rota",
    [
        ("gestor_email", "/gestor/alertas"),
        ("supervisor_email", "/supervisor/alertas"),
    ],
)
def test_detalhe_do_incidente_usa_a_busca_compartilhada(app, usuarios_teste, dados_de_exemplo, perfil, rota):
    """Gestor e supervisor usam buscar_incidente_ou_404: existe = 200, nao existe = 404."""
    with app.test_client() as c:
        entrar(c, usuarios_teste[perfil], usuarios_teste["senha"])
        assert c.get(f"{rota}/1").status_code == 200
        assert c.get(f"{rota}/99999").status_code == 404


def test_buscar_incidente_ou_404(app, dados_de_exemplo):
    from werkzeug.exceptions import NotFound

    from app.rotas.comum import buscar_incidente_ou_404

    with app.test_request_context():
        assert buscar_incidente_ou_404(1).id_incidente == 1
        with pytest.raises(NotFound):
            buscar_incidente_ou_404(99999)


def test_todos_os_perfis_e_um_so():
    """A lista de cargos usada pelas rotas comuns vem de um lugar so."""
    from app.autenticacao import decoradores
    from app.notificacoes import rotas as notificacoes
    from app.perfil import rotas as perfil
    from app.relatorios import rotas as relatorios

    assert decoradores.TODOS_OS_PERFIS == ("Gestor", "Supervisor", "Tecnico")
    for modulo in (notificacoes, perfil, relatorios):
        assert modulo.TODOS_OS_PERFIS is decoradores.TODOS_OS_PERFIS
