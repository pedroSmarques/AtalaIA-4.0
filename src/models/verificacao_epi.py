"""
Tabela VerificacaoEpi: total diario de pessoas conferidas e conformes por camera.

Camada MVC: Model (tabela do banco).
"""

from sqlalchemy import Column, Date, ForeignKey, Integer, UniqueConstraint

from src.database import Base


class VerificacaoEpi(Base):
    """
    Quantas pessoas a camera conferiu num dia (uma conferencia por pessoa por segundo) e quantas
    estavam com todo o EPI exigido. Base do indicador de conformidade do painel.
    """

    __tablename__ = "VerificacaoEpi"
    __table_args__ = (UniqueConstraint("dia", "fk_Camera_id_camera", name="uq_verificacao_dia_camera"),)

    id_verificacao = Column(Integer, primary_key=True, autoincrement=True)
    dia = Column(Date, nullable=False)
    pessoas_verificadas = Column(Integer, nullable=False, default=0)
    pessoas_conformes = Column(Integer, nullable=False, default=0)
    fk_Camera_id_camera = Column(Integer, ForeignKey("Camera.id_camera"), nullable=False)

    def __repr__(self):
        return f"<VerificacaoEpi(dia={self.dia}, camera={self.fk_Camera_id_camera}, {self.pessoas_conformes}/{self.pessoas_verificadas})>"
