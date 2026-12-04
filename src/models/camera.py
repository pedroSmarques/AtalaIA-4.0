"""
Tabela Camera: cameras, fonte do video, FPS, setor e status.

Camada MVC: Model (tabela do banco).
"""

import enum

from sqlalchemy import Column, DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from src.database import Base


class StatusCameraEnum(str, enum.Enum):
    """Status da camera; so as 'ativa' rodam o YOLO."""

    ativa = "ativa"
    inativa = "inativa"
    manutencao = "manutenção"
    defeito = "defeito"


class Camera(Base):
    """Camera cadastrada. url_rtsp_stream aceita URL, numero da webcam ou arquivo de video."""

    __tablename__ = "Camera"

    id_camera = Column(Integer, primary_key=True, autoincrement=True)
    codigo_identificador = Column(String(50), nullable=False)
    url_rtsp_stream = Column(String(512), nullable=False)
    status = Column(Enum(StatusCameraEnum, values_callable=lambda obj: [e.value for e in obj]), nullable=False)
    fps_operacao = Column(Integer, nullable=False)
    fk_Setor_id_setor = Column(Integer, ForeignKey("Setor.id_setor"), nullable=False)
    # Manutencao/defeito: o que o tecnico descreveu e desde quando a camera esta assim
    descricao_status = Column(String(500), nullable=True)
    status_desde = Column(DateTime, nullable=True)

    # Relacionamentos
    setor = relationship("Setor", back_populates="cameras", lazy="joined")  # lido pelos templates apos fechar a sessao
    incidentes = relationship("Incidente", back_populates="camera")

    def __repr__(self):
        return f"<Camera(id={self.id_camera}, codigo='{self.codigo_identificador}')>"
