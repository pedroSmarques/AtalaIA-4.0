"""
Consultas da tabela TipoInfracao (sem capacete, sem oculos...).

Camada MVC: Model (DAO: consultas ao banco).
"""

from sqlalchemy.orm import Session

from src.models import GravidadeEnum, TipoInfracao


class TipoInfracaoDAO:
    """Consultas de tipos de infracao. Recebe a sessao do banco."""

    def __init__(self, db: Session):
        self.db = db

    def criar(self, nome: str, gravidade: GravidadeEnum, norma_relacionada: str = None) -> TipoInfracao:
        """Grava um tipo novo. Devolve o TipoInfracao com o id."""
        nova_infracao = TipoInfracao(nome=nome, gravidade=gravidade, norma_relacionada=norma_relacionada)
        self.db.add(nova_infracao)
        self.db.commit()
        self.db.refresh(nova_infracao)
        return nova_infracao

    def buscar_por_id(self, id_tipo_infracao: int) -> TipoInfracao | None:
        """Devolve o TipoInfracao ou None."""
        return self.db.query(TipoInfracao).filter(TipoInfracao.id_tipo_infracao == id_tipo_infracao).first()

    def listar_todos(self) -> list[TipoInfracao]:
        """Todos os tipos de infracao."""
        return self.db.query(TipoInfracao).all()

    def deletar(self, id_tipo_infracao: int) -> bool:
        """Apaga o tipo. Devolve True se apagou."""
        infracao = self.buscar_por_id(id_tipo_infracao)
        if infracao:
            self.db.delete(infracao)
            self.db.commit()
            return True
        return False
