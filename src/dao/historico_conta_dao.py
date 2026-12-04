from datetime import datetime

from sqlalchemy.orm import Session

from src.models import HistoricoConta


class HistoricoContaDAO:
    def __init__(self, db: Session):
        self.db = db

    def registrar(
        self, id_usuario: int, acao: str, motivo: str, solicitado_por: str, id_tecnico: int | None
    ) -> HistoricoConta:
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
        return (
            self.db.query(HistoricoConta)
            .order_by(HistoricoConta.data_hora.desc(), HistoricoConta.id_historico.desc())
            .limit(limite)
            .all()
        )

    def listar_do_usuario(self, id_usuario: int) -> list[HistoricoConta]:
        return (
            self.db.query(HistoricoConta)
            .filter(HistoricoConta.fk_Usuarios_id_usuario == id_usuario)
            .order_by(HistoricoConta.data_hora.desc())
            .all()
        )
