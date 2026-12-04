"""
Tabela InscricaoPush: aparelhos que recebem notificacoes (um usuario pode ter varios).

Camada MVC: Model (tabela do banco).
"""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import relationship

from src.database import Base


class InscricaoPush(Base):
    """
    Um aparelho (navegador) que aceitou receber notificacoes push de um usuario.
    A mesma pessoa pode ter varias (celular, PC...). O endpoint e o endereco do servico de push
    do navegador; p256dh e auth sao as chaves para criptografar a mensagem para aquele aparelho.
    """

    __tablename__ = "InscricaoPush"

    id_inscricao = Column(Integer, primary_key=True, autoincrement=True)
    endpoint = Column(String(500), nullable=False, unique=True)
    chave_p256dh = Column(String(200), nullable=False)
    chave_auth = Column(String(100), nullable=False)
    navegador = Column(String(255), nullable=True)  # User-Agent, so para a pessoa reconhecer o aparelho
    data_criacao = Column(DateTime, server_default=func.now())
    fk_Usuarios_id_usuario = Column(Integer, ForeignKey("Usuarios.id_usuario", ondelete="CASCADE"), nullable=False)

    usuario = relationship("Usuario", back_populates="inscricoes_push")

    def como_subscription(self) -> dict:
        """Formato que o pywebpush espera (o mesmo do PushSubscription.toJSON() do navegador)."""
        return {"endpoint": self.endpoint, "keys": {"p256dh": self.chave_p256dh, "auth": self.chave_auth}}

    def __repr__(self):
        return f"<InscricaoPush(id={self.id_inscricao}, usuario={self.fk_Usuarios_id_usuario})>"
