"""
Tabela Setor: areas da fabrica e o nivel de risco de cada uma.

Camada MVC: Model (tabela do banco).
"""

import enum

from sqlalchemy import Column, Enum, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base
from src.models.associacoes import setor_usuario


class NivelRiscoEnum(str, enum.Enum):
    """Nivel de risco do setor."""

    baixo = "baixo"
    medio = "medio"
    alto = "alto"
    critico = "critico"


class Setor(Base):
    """Setor da fabrica, com as cameras e os usuarios que o acompanham."""

    __tablename__ = "Setor"

    id_setor = Column(Integer, primary_key=True, autoincrement=True)
    nome_setor = Column(String(60), nullable=False)
    descricao = Column(Text, nullable=True)
    nivel_risco = Column(Enum(NivelRiscoEnum), nullable=False)

    # Relacionamentos
    usuarios = relationship("Usuario", secondary=setor_usuario, back_populates="setores")
    cameras = relationship("Camera", back_populates="setor")

    def __repr__(self):
        return f"<Setor(id={self.id_setor}, nome='{self.nome_setor}')>"
