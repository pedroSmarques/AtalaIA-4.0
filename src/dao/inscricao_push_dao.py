"""
Consultas da tabela InscricaoPush (aparelhos inscritos para receber notificacoes).

Camada MVC: Model (DAO: consultas ao banco).
"""

from sqlalchemy.orm import Session

from src.models import CargoEnum, InscricaoPush, StatusContaEnum, Usuario


class InscricaoPushDAO:
    """Inscricoes de push por aparelho. Recebe a sessao do banco."""

    def __init__(self, db: Session):
        self.db = db

    def salvar(
        self, id_usuario: int, endpoint: str, p256dh: str, auth: str, navegador: str | None = None
    ) -> InscricaoPush:
        """Cria a inscricao ou, se o aparelho ja estava inscrito (mesmo endpoint), passa para este usuario."""
        inscricao = self.db.query(InscricaoPush).filter(InscricaoPush.endpoint == endpoint).first()
        if inscricao is None:
            inscricao = InscricaoPush(endpoint=endpoint)
            self.db.add(inscricao)
        inscricao.chave_p256dh = p256dh
        inscricao.chave_auth = auth
        inscricao.navegador = (navegador or "")[:255] or None
        inscricao.fk_Usuarios_id_usuario = id_usuario
        self.db.commit()
        self.db.refresh(inscricao)
        return inscricao

    def remover(self, id_usuario: int, endpoint: str) -> bool:
        """Cancela a inscricao do aparelho, so se ela for deste usuario."""
        apagadas = (
            self.db.query(InscricaoPush)
            .filter(InscricaoPush.endpoint == endpoint, InscricaoPush.fk_Usuarios_id_usuario == id_usuario)
            .delete()
        )
        self.db.commit()
        return apagadas > 0

    def remover_por_endpoint(self, endpoint: str) -> None:
        """Usado quando o servico de push avisa que a inscricao expirou (404/410)."""
        self.db.query(InscricaoPush).filter(InscricaoPush.endpoint == endpoint).delete()
        self.db.commit()

    def listar_por_usuario(self, id_usuario: int) -> list[InscricaoPush]:
        """Aparelhos inscritos de um usuario."""
        return self.db.query(InscricaoPush).filter(InscricaoPush.fk_Usuarios_id_usuario == id_usuario).all()

    def contar_por_usuario(self, id_usuario: int) -> int:
        """Quantos aparelhos o usuario tem inscritos."""
        return self.db.query(InscricaoPush).filter(InscricaoPush.fk_Usuarios_id_usuario == id_usuario).count()

    def listar_por_cargos(self, cargos: list[CargoEnum]) -> list[tuple[InscricaoPush, Usuario]]:
        """Inscricoes de usuarios ativos com um destes cargos."""
        return (
            self.db.query(InscricaoPush, Usuario)
            .join(Usuario, Usuario.id_usuario == InscricaoPush.fk_Usuarios_id_usuario)
            .filter(Usuario.cargo.in_(cargos), Usuario.status_conta == StatusContaEnum.ativo)
            .all()
        )
