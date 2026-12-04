"""
Tabela TipoInfracao: tipos de infracao (sem capacete, sem oculos...) e a gravidade.

Camada MVC: Model (tabela do banco).
"""

import enum

from sqlalchemy import Column, Enum, Integer, String
from sqlalchemy.orm import relationship

from src.database import Base


class GravidadeEnum(str, enum.Enum):
    """Gravidade padrao do tipo de infracao."""

    leve = "leve"
    media = "media"
    grave = "grave"
    critica = "critica"


class TipoInfracao(Base):
    """Tipo de infracao (ex.: Sem capacete), criado sozinho pela regra de EPI."""

    __tablename__ = "TipoInfracao"

    id_tipo_infracao = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String(100), nullable=False)
    gravidade = Column(Enum(GravidadeEnum), nullable=False)
    norma_relacionada = Column(String(30), nullable=True)

    # Relacionamentos
    incidentes = relationship("Incidente", back_populates="tipo_infracao")

    def __repr__(self):
        return f"<TipoInfracao(id={self.id_tipo_infracao}, nome='{self.nome}')>"
