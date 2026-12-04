"""
Tabela EventoSeguranca: tentativas suspeitas e defesas acionadas (ver docs/logs-seguranca.md).

Camada MVC: Model (tabela do banco).
"""

import enum

from sqlalchemy import Column, DateTime, Enum, ForeignKey, Index, Integer, String, func
from sqlalchemy.orm import relationship

from src.database import Base


class GravidadeEventoEnum(str, enum.Enum):
    """Gravidade do evento de seguranca, definida pelo tipo."""

    baixa = "baixa"
    media = "media"
    alta = "alta"
    critica = "critica"


class EventoSeguranca(Base):
    """
    Evento suspeito ou de defesa (SQL injection, XSS, CSRF, JWT invalido, 403, rate limit...).
    So registra: quem protege continua sendo o codigo de sempre (ORM, escape do Jinja, CSRF do JWT).
    Documentacao dos campos: docs/logs-seguranca.md
    """

    __tablename__ = "EventoSeguranca"
    __table_args__ = (
        Index("ix_evento_data", "data_hora"),
        Index("ix_evento_ip_data", "ip_origem", "data_hora"),
    )

    id_evento = Column(Integer, primary_key=True, autoincrement=True)
    tipo = Column(String(30), nullable=False)  # ver app/seguranca/eventos.py (TIPOS)
    gravidade = Column(Enum(GravidadeEventoEnum), nullable=False)
    ip_origem = Column(String(100), nullable=False)
    metodo = Column(String(10), nullable=True)  # GET, POST...
    rota = Column(String(255), nullable=True)  # caminho pedido (sem a query string)
    trecho_entrada = Column(String(200), nullable=True)  # ate 200 caracteres, sem senhas/tokens
    data_hora = Column(DateTime, nullable=False, server_default=func.now())
    fk_Usuarios_id_usuario = Column(Integer, ForeignKey("Usuarios.id_usuario", ondelete="SET NULL"), nullable=True)

    usuario = relationship("Usuario", lazy="joined")  # lido pelos templates apos fechar a sessao

    def __repr__(self):
        return f"<EventoSeguranca(id={self.id_evento}, tipo='{self.tipo}', ip='{self.ip_origem}')>"
