"""
Tabela Usuarios: contas, cargo, situacao da conta e setores acompanhados.

Camada MVC: Model (tabela do banco).
"""

import enum

from sqlalchemy import Boolean, Column, DateTime, Enum, Integer, String, func
from sqlalchemy.orm import relationship

from app.database import Base
from src.models.associacoes import setor_usuario


class CargoEnum(str, enum.Enum):
    """Os tres perfis do sistema. Use exatamente estes valores em perfil_requerido()."""

    Gestor = "Gestor"
    Supervisor = "Supervisor"
    Tecnico = "Tecnico"


class StatusContaEnum(str, enum.Enum):
    """Situacao da conta; so 'ativo' consegue entrar."""

    ativo = "ativo"
    inativo = "inativo"
    bloqueado = "bloqueado"


class Usuario(Base):
    """Conta de acesso. A senha fica so como hash bcrypt."""

    __tablename__ = "Usuarios"

    id_usuario = Column(Integer, primary_key=True, autoincrement=True)
    cpf = Column(String(14), unique=True, nullable=False)
    nome = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    senha_hash = Column(String(255), nullable=False)
    cargo = Column(Enum(CargoEnum), nullable=False)
    status_conta = Column(Enum(StatusContaEnum), nullable=False)
    token_push = Column(String(255), nullable=True)
    foto_perfil = Column(String(100), nullable=True)  # nome do arquivo em static/uploads/avatares/
    data_criacao = Column(DateTime, server_default=func.now())
    # Senha provisoria (cadastro feito pelo tecnico): a pessoa troca no primeiro acesso
    troca_senha_obrigatoria = Column(Boolean, nullable=False, default=False, server_default="0")
    # Sobe a cada desativacao: tokens JWT emitidos antes deixam de valer (claim "sv")
    versao_sessao = Column(Integer, nullable=False, default=0, server_default="0")

    # Relacionamentos
    setores = relationship("Setor", secondary=setor_usuario, back_populates="usuarios")
    incidentes_atendidos = relationship("Incidente", back_populates="responsavel")
    notificacoes = relationship("NotificacaoPush", back_populates="usuario")
    inscricoes_push = relationship(
        "InscricaoPush", back_populates="usuario", cascade="all, delete-orphan", passive_deletes=True
    )
    logs = relationship("Log", back_populates="usuario")

    def __repr__(self):
        return f"<Usuario(id={self.id_usuario}, nome='{self.nome}', cargo='{self.cargo.value}')>"
