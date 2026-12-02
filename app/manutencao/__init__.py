"""Manutencao de cameras: avisos de defeito/queda, comunicado em PDF e push por cargo/setor."""


def registrar_manutencao(app) -> None:
    from app.manutencao.servico import ao_camera_cair
    from app.visao.eventos import ao_camera_offline

    ao_camera_offline(ao_camera_cair)
