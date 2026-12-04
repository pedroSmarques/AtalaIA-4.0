"""
Consultas da tabela HistoricoConta (desativacoes e reativacoes de contas).

Camada MVC: Model (DAO: consultas ao banco).
"""

from datetime import datetime

from sqlalchemy.orm import Session

from src.models import HistoricoConta


class HistoricoContaDAO:
    """Grava e lista o historico de contas. Recebe a sessao do banco."""

    def __init__(self, db: Session):
        self.db = db

    def registrar(
        self, id_usuario: int, acao: str, motivo: str, solicitado_por: str, id_tecnico: int | None
    ) -> HistoricoConta:
        """Grava uma desativacao/reativacao. Devolve o registro."""
        item = HistoricoConta(
            fk_Usuarios_id_usuario=id_usuario,
            acao=acao,
            motivo=motivo[:500],
            solicitado_por=solicitado_por[:150],
            fk_Usuarios_id_tecnico=id_tecnico,
            data_hora=datetime.now(),
        )
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return item

    def listar_recentes(self, limite: int = 20) -> list[HistoricoConta]:
        """Ultimos registros, do mais novo para o mais antigo."""
        return (
            self.db.query(HistoricoConta)
            .order_by(HistoricoConta.data_hora.desc(), HistoricoConta.id_historico.desc())
            .limit(limite)
            .all()
        )

    def listar_do_usuario(self, id_usuario: int) -> list[HistoricoConta]:
        """Historico de uma conta, do mais novo para o mais antigo."""
        return (
            self.db.query(HistoricoConta)
            .filter(HistoricoConta.fk_Usuarios_id_usuario == id_usuario)
            .order_by(HistoricoConta.data_hora.desc())
            .all()
        )
