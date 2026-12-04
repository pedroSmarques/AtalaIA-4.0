"""Notificacoes Web Push: inscricao dos aparelhos, envio e rotas.

Camada MVC: Controller (servico com as regras usadas pelas rotas).
"""


def registrar_notificacoes(app) -> None:
    """Carrega as chaves VAPID e liga o envio aos eventos de novo incidente e camera offline."""
    from app.notificacoes import push
    from app.visao.eventos import ao_camera_offline, ao_novo_incidente

    push.configurar(app)
    ao_novo_incidente(push.notificar_incidente)
    ao_camera_offline(push.notificar_camera_offline)
