"""
Tabela HistoricoConta: quem desativou ou reativou uma conta, quando e por que.

Camada MVC: Model (tabela do banco).
"""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import relationship

from src.database import Base


class HistoricoConta(Base):
    """
    Desativacoes e reativacoes de contas. A conta nunca e apagada: fica inativa, com o motivo
    e quem pediu (nome/cargo de quem deu a ordem) e o tecnico que executou.
    """

    __tablename__ = "HistoricoConta"

    id_historico = Column(Integer, primary_key=True, autoincrement=True)
    acao = Column(String(20), nullable=False)  # desativada | reativada
    motivo = Column(String(500), nullable=False)
    solicitado_por = Column(String(150), nullable=False)
    data_hora = Column(DateTime, nullable=False, server_default=func.now())
    fk_Usuarios_id_usuario = Column(Integer, ForeignKey("Usuarios.id_usuario"), nullable=False)  # conta alterada
    fk_Usuarios_id_tecnico = Column(Integer, ForeignKey("Usuarios.id_usuario"), nullable=True)  # quem executou

    usuario = relationship("Usuario", foreign_keys=[fk_Usuarios_id_usuario], lazy="joined")
    tecnico = relationship("Usuario", foreign_keys=[fk_Usuarios_id_tecnico], lazy="joined")

    def __repr__(self):
        return f"<HistoricoConta(id={self.id_historico}, acao='{self.acao}', usuario={self.fk_Usuarios_id_usuario})>"
