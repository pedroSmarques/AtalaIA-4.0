"""
Consultas da tabela notificacoesPush (historico de cada envio de push).

Camada MVC: Model (DAO: consultas ao banco).
"""

from datetime import datetime

from sqlalchemy.orm import Session

from src.models import NotificacaoPush, StatusEnvioEnum


class NotificacaoPushDAO:
    """Historico de envios de push. Recebe a sessao do banco."""

    def __init__(self, db: Session):
        self.db = db

    def criar(self, id_usuario: int, id_incidente: int, status_envio: StatusEnvioEnum) -> NotificacaoPush:
        """Grava o resultado de um envio. Devolve a NotificacaoPush."""
        nova_notificacao = NotificacaoPush(
            data_hora_envio=datetime.now(),
            status_envio=status_envio,
            fk_Usuarios_id_usuario=id_usuario,
            fk_Incidente_id_incidente=id_incidente,
        )
        self.db.add(nova_notificacao)
        self.db.commit()
        self.db.refresh(nova_notificacao)
        return nova_notificacao

    def listar_por_usuario(self, id_usuario: int) -> list[NotificacaoPush]:
        """Envios feitos para um usuario."""
        return self.db.query(NotificacaoPush).filter(NotificacaoPush.fk_Usuarios_id_usuario == id_usuario).all()
