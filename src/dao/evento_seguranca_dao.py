"""
Consultas da tabela EventoSeguranca (logs de seguranca), com filtros e contagens para a tela do tecnico.

Camada MVC: Model (DAO: consultas ao banco).
"""

from datetime import datetime, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from src.models import EventoSeguranca, GravidadeEventoEnum


class EventoSegurancaDAO:
    """Grava e consulta eventos de seguranca. Recebe a sessao do banco."""

    def __init__(self, db: Session):
        self.db = db

    def registrar(
        self,
        tipo: str,
        gravidade: GravidadeEventoEnum,
        ip_origem: str,
        metodo: str | None = None,
        rota: str | None = None,
        trecho: str | None = None,
        id_usuario: int | None = None,
        data_hora: datetime | None = None,
    ) -> EventoSeguranca:
        """Grava um evento (corta os textos no tamanho das colunas). Devolve o evento."""
        evento = EventoSeguranca(
            tipo=tipo[:30],
            gravidade=gravidade,
            ip_origem=(ip_origem or "desconhecido")[:100],
            metodo=(metodo or None) and metodo[:10],
            rota=(rota or None) and rota[:255],
            trecho_entrada=(trecho or None) and trecho[:200],
            fk_Usuarios_id_usuario=id_usuario,
            data_hora=data_hora or datetime.now(),
        )
        self.db.add(evento)
        self.db.commit()
        self.db.refresh(evento)
        return evento

    def buscar_por_id(self, id_evento: int) -> EventoSeguranca | None:
        """Devolve o EventoSeguranca ou None."""
        return self.db.query(EventoSeguranca).filter(EventoSeguranca.id_evento == id_evento).first()

    def contar_do_ip(self, ip: str, desde: datetime) -> int:
        """Quantos eventos o IP gerou desde `desde`."""
        return (
            self.db.query(func.count(EventoSeguranca.id_evento))
            .filter(EventoSeguranca.ip_origem == ip, EventoSeguranca.data_hora >= desde)
            .scalar()
            or 0
        )

    # ---------- tela do tecnico ----------
    def _filtrar(self, consulta, tipo=None, gravidade=None, ip=None, de=None, ate=None):
        if tipo:
            consulta = consulta.filter(EventoSeguranca.tipo == tipo)
        if gravidade:
            consulta = consulta.filter(EventoSeguranca.gravidade == gravidade)
        if ip:
            consulta = consulta.filter(EventoSeguranca.ip_origem == ip)
        if de:
            consulta = consulta.filter(EventoSeguranca.data_hora >= de)
        if ate:
            consulta = consulta.filter(EventoSeguranca.data_hora < ate)
        return consulta

    def listar(self, limite: int = 200, **filtros) -> list[EventoSeguranca]:
        """Eventos mais recentes primeiro, com os filtros (tipo, gravidade, ip, de, ate)."""
        consulta = self._filtrar(self.db.query(EventoSeguranca), **filtros)
        return consulta.order_by(EventoSeguranca.data_hora.desc(), EventoSeguranca.id_evento.desc()).limit(limite).all()

    def contar(self, **filtros) -> int:
        """Total de eventos com os filtros."""
        return self._filtrar(self.db.query(func.count(EventoSeguranca.id_evento)), **filtros).scalar() or 0

    def contar_por_tipo(self, **filtros) -> dict[str, int]:
        """{tipo: total} com os filtros."""
        consulta = self._filtrar(self.db.query(EventoSeguranca.tipo, func.count()), **filtros)
        return dict(consulta.group_by(EventoSeguranca.tipo).all())

    def contar_por_gravidade(self, **filtros) -> dict[str, int]:
        """{gravidade: total} com os filtros."""
        consulta = self._filtrar(self.db.query(EventoSeguranca.gravidade, func.count()), **filtros)
        return {getattr(g, "value", g): n for g, n in consulta.group_by(EventoSeguranca.gravidade).all()}

    def ips_mais_frequentes(self, limite: int = 5, **filtros) -> list[tuple[str, int]]:
        """Lista de (ip, total), do IP com mais eventos para o com menos."""
        total = func.count(EventoSeguranca.id_evento)
        consulta = self._filtrar(self.db.query(EventoSeguranca.ip_origem, total), **filtros)
        return [(ip, n) for ip, n in consulta.group_by(EventoSeguranca.ip_origem).order_by(total.desc()).limit(limite)]

    def ultimas_24h(self) -> dict:
        """Resumo das ultimas 24 h para o painel do tecnico."""
        desde = datetime.now() - timedelta(hours=24)
        return {
            "total": self.contar(de=desde),
            "por_tipo": self.contar_por_tipo(de=desde),
            "por_gravidade": self.contar_por_gravidade(de=desde),
            "recentes": self.listar(limite=5, de=desde),
        }
