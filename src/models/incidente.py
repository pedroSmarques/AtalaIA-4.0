"""
Tabela Incidente: infracao de EPI detectada pela camera e o atendimento dela.

Camada MVC: Model (tabela do banco).
"""

import enum

from sqlalchemy import Boolean, Column, DateTime, Enum, Float, ForeignKey, Integer, String, Text, false
from sqlalchemy.orm import relationship

from src.database import Base


class StatusAtendimentoEnum(str, enum.Enum):
    """Andamento do incidente; 'pendente' e 'em atendimento' contam como em aberto."""

    pendente = "pendente"
    em_atendimento = "em atendimento"
    resolvido = "resolvido"
    falso_positivo = "falso positivo"


class Incidente(Base):
    """Infracao de EPI detectada: foto, confianca, camera, tipo e atendimento."""

    __tablename__ = "Incidente"

    id_incidente = Column(Integer, primary_key=True, autoincrement=True)
    data_hora_deteccao = Column(DateTime, nullable=False)
    caminho_snapshot = Column(String(255), nullable=False)
    confianca_ia = Column(Float, nullable=False)
    status_atendimento = Column(
        Enum(StatusAtendimentoEnum, values_callable=lambda obj: [e.value for e in obj]),
        default=StatusAtendimentoEnum.pendente,
        nullable=False,
    )
    observacao_atendimento = Column(Text, nullable=True)
    data_hora_resolucao = Column(DateTime, nullable=True)
    # Incidente criado pelo botao "Simular incidente": fica fora dos relatorios (app/simulacao)
    simulado = Column(Boolean, nullable=False, default=False, server_default=false())
    gravidade_informada = Column(String(10), nullable=True)  # so quando a simulacao escolhe a gravidade

    fk_Camera_id_camera = Column(Integer, ForeignKey("Camera.id_camera"), nullable=False)
    fk_TipoInfracao_id_tipo_infracao = Column(Integer, ForeignKey("TipoInfracao.id_tipo_infracao"), nullable=False)
    fk_Usuarios_id_usuario = Column(Integer, ForeignKey("Usuarios.id_usuario"), nullable=True)

    # Relacionamentos
    # lazy="joined": os templates leem estas relacoes depois que a sessao ja foi fechada
    camera = relationship("Camera", back_populates="incidentes", lazy="joined")
    tipo_infracao = relationship("TipoInfracao", back_populates="incidentes", lazy="joined")
    responsavel = relationship("Usuario", back_populates="incidentes_atendidos", lazy="joined")
    notificacoes = relationship("NotificacaoPush", back_populates="incidente", cascade="all, delete-orphan")

    @property
    def gravidade(self) -> str:
        """leve | media | grave | critica: a do tipo, salvo quando a simulacao informou outra."""
        return self.gravidade_informada or getattr(self.tipo_infracao.gravidade, "value", self.tipo_infracao.gravidade)

    def __repr__(self):
        return f"<Incidente(id={self.id_incidente}, status='{self.status_atendimento.value}')>"
