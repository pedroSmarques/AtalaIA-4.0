"""
Consultas da tabela VerificacaoEpi (pessoas conferidas por dia, base da % de conformidade).

Camada MVC: Model (DAO: consultas ao banco).
"""

from datetime import date

from sqlalchemy import func
from sqlalchemy.orm import Session

from src.models import VerificacaoEpi


class VerificacaoEpiDAO:
    """Contagens diarias de conferencia de EPI. Recebe a sessao do banco."""

    def __init__(self, db: Session):
        self.db = db

    def somar(self, id_camera: int, verificadas: int, conformes: int, dia: date | None = None) -> None:
        """Soma as contagens ao total do dia da camera (cria a linha do dia se ainda nao existe)."""
        dia = dia or date.today()
        linha = self.db.query(VerificacaoEpi).filter_by(dia=dia, fk_Camera_id_camera=id_camera).first()
        if linha is None:
            linha = VerificacaoEpi(dia=dia, fk_Camera_id_camera=id_camera, pessoas_verificadas=0, pessoas_conformes=0)
            self.db.add(linha)
        linha.pessoas_verificadas += verificadas
        linha.pessoas_conformes += conformes
        self.db.commit()

    def conformidade(self, dia: date | None = None) -> float | None:
        """% de pessoas conformes no dia (todas as cameras). None se nada foi verificado ainda."""
        dia = dia or date.today()
        verificadas, conformes = (
            self.db.query(
                func.coalesce(func.sum(VerificacaoEpi.pessoas_verificadas), 0),
                func.coalesce(func.sum(VerificacaoEpi.pessoas_conformes), 0),
            )
            .filter(VerificacaoEpi.dia == dia)
            .one()
        )
        if not verificadas:
            return None
        return round(100 * conformes / verificadas, 1)
