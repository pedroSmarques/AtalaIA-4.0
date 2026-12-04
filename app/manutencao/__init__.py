"""Manutencao de cameras: avisos de defeito/queda, comunicado em PDF e push por cargo/setor.

Camada MVC: Controller (servico com as regras usadas pelas rotas).
"""


def registrar_manutencao(app) -> None:
    """Liga o aviso de camera caida aos gestores e supervisores do setor."""
    from app.manutencao.servico import ao_camera_cair
    from app.visao.eventos import ao_camera_offline

    ao_camera_offline(ao_camera_cair)
