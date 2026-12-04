"""
Tabela ConfiguracaoSistema: ajustes do sistema em pares chave/valor.

Camada MVC: Model (tabela do banco).
"""

from sqlalchemy import Column, String

from src.database import Base


class ConfiguracaoSistema(Base):
    """Ajustes que o tecnico muda pela tela (chave -> valor). Os padroes ficam em src/dao/configuracao_dao.py."""

    __tablename__ = "ConfiguracaoSistema"

    chave = Column(String(50), primary_key=True)
    valor = Column(String(255), nullable=False)

    def __repr__(self):
        return f"<ConfiguracaoSistema({self.chave}={self.valor!r})>"
