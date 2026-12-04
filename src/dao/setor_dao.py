"""
Consultas da tabela Setor.

Camada MVC: Model (DAO: consultas ao banco).
"""

from sqlalchemy.orm import Session

from src.models import NivelRiscoEnum, Setor


class SetorDAO:
    """Consultas de setores. Recebe a sessao do banco."""

    def __init__(self, db: Session):
        self.db = db

    def listar_todos(self) -> list[Setor]:
        """Todos os setores, em ordem alfabetica (sem diferenciar maiuscula nem acento)."""
        from app.setores import chave_do_nome

        return sorted(self.db.query(Setor).all(), key=lambda s: chave_do_nome(s.nome_setor))

    def buscar_por_id(self, id_setor: int) -> Setor | None:
        """Devolve o Setor ou None."""
        return self.db.query(Setor).filter(Setor.id_setor == id_setor).first()

    def atualizar(
        self, id_setor: int, nome_setor: str, nivel_risco: NivelRiscoEnum, descricao: str = None
    ) -> Setor | None:
        """Muda nome, nivel de risco e descricao. Devolve o Setor ou None."""
        setor = self.buscar_por_id(id_setor)
        if not setor:
            return None
        setor.nome_setor, setor.nivel_risco, setor.descricao = nome_setor, nivel_risco, descricao
        self.db.commit()
        self.db.refresh(setor)
        return setor

    def criar(self, nome_setor: str, nivel_risco: NivelRiscoEnum, descricao: str = None) -> Setor:
        """Grava um setor novo. Devolve o Setor com o id."""
        novo = Setor(nome_setor=nome_setor, nivel_risco=nivel_risco, descricao=descricao)
        self.db.add(novo)
        self.db.commit()
        self.db.refresh(novo)
        return novo
