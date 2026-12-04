from sqlalchemy import func
from sqlalchemy.orm import Session

from src.models import CargoEnum, Setor, StatusContaEnum, Usuario

# Valor especial: "nao mexer neste campo" (diferente de None, que limpa o campo)
_SEM_MUDANCA = object()


class UsuarioDAO:
    def __init__(self, db: Session):
        self.db = db

    def criar(
        self, cpf: str, nome: str, email: str, senha_hash: str, cargo: CargoEnum, status_conta: StatusContaEnum
    ) -> Usuario:
        novo_usuario = Usuario(
            cpf=cpf, nome=nome, email=email, senha_hash=senha_hash, cargo=cargo, status_conta=status_conta
        )
        self.db.add(novo_usuario)
        self.db.commit()
        self.db.refresh(novo_usuario)
        return novo_usuario

    def buscar_por_id(self, id_usuario: int) -> Usuario | None:
        return self.db.query(Usuario).filter(Usuario.id_usuario == id_usuario).first()

    def buscar_por_cpf(self, cpf: str) -> Usuario | None:
        return self.db.query(Usuario).filter(Usuario.cpf == cpf).first()

    def buscar_por_email(self, email: str) -> Usuario | None:
        return self.db.query(Usuario).filter(Usuario.email == email).first()

    def listar_todos(self) -> list[Usuario]:
        return self.db.query(Usuario).all()

    def atualizar_perfil(self, id_usuario: int, nome: str | None = None, foto_perfil=_SEM_MUDANCA) -> Usuario | None:
        """Atualiza nome e/ou foto. foto_perfil=None remove a foto; omitido mantem a atual."""
        usuario = self.buscar_por_id(id_usuario)
        if not usuario:
            return None
        if nome is not None:
            usuario.nome = nome
        if foto_perfil is not _SEM_MUDANCA:
            usuario.foto_perfil = foto_perfil
        self.db.commit()
        self.db.refresh(usuario)
        return usuario

    def atualizar(
        self, id_usuario: int, nome: str, email: str, cargo: CargoEnum, status_conta: StatusContaEnum
    ) -> Usuario | None:
        usuario = self.buscar_por_id(id_usuario)
        if not usuario:
            return None
        usuario.nome, usuario.email = nome, email
        usuario.cargo, usuario.status_conta = cargo, status_conta
        self.db.commit()
        self.db.refresh(usuario)
        return usuario

    def atualizar_senha(self, id_usuario: int, nova_senha_hash: str) -> bool:
        usuario = self.buscar_por_id(id_usuario)
        if not usuario:
            return False
        usuario.senha_hash = nova_senha_hash
        self.db.commit()
        return True

    def atualizar_status(self, id_usuario: int, novo_status: StatusContaEnum) -> Usuario | None:
        usuario = self.buscar_por_id(id_usuario)
        if usuario:
            usuario.status_conta = novo_status
            self.db.commit()
            self.db.refresh(usuario)
        return usuario

    def deletar(self, id_usuario: int) -> bool:
        usuario = self.buscar_por_id(id_usuario)
        if usuario:
            self.db.delete(usuario)
            self.db.commit()
            return True
        return False

    # ---------- gestao de contas pelo tecnico ----------
    def listar_por_cargos(self, cargos: list[CargoEnum]) -> list[Usuario]:
        return self.db.query(Usuario).filter(Usuario.cargo.in_(cargos)).order_by(Usuario.nome).all()

    def contar_por_status(self) -> dict[str, int]:
        """{'ativo': 3, 'inativo': 1, 'bloqueado': 0} (todas as contas)."""
        contagem = {s.value: 0 for s in StatusContaEnum}
        for status, total in self.db.query(Usuario.status_conta, func.count()).group_by(Usuario.status_conta):
            contagem[getattr(status, "value", status)] = total
        return contagem

    def definir_setores(self, id_usuario: int, ids_setores: list[int]) -> None:
        """Setores que a pessoa acompanha (recebe os avisos de camera desses setores). Vazio = todos."""
        usuario = self.buscar_por_id(id_usuario)
        if not usuario:
            return
        usuario.setores = self.db.query(Setor).filter(Setor.id_setor.in_(ids_setores)).all() if ids_setores else []
        self.db.commit()

    def ids_setores(self, id_usuario: int) -> list[int]:
        usuario = self.buscar_por_id(id_usuario)
        return [s.id_setor for s in usuario.setores] if usuario else []

    def mudar_situacao(self, id_usuario: int, ativo: bool) -> Usuario | None:
        """
        Desativa (inativo) ou reativa a conta. Desativar sobe a versao da sessao:
        todo token JWT ja emitido para a pessoa deixa de valer na proxima requisicao.
        """
        usuario = self.buscar_por_id(id_usuario)
        if not usuario:
            return None
        usuario.status_conta = StatusContaEnum.ativo if ativo else StatusContaEnum.inativo
        if not ativo:
            usuario.versao_sessao = (usuario.versao_sessao or 0) + 1
        self.db.commit()
        self.db.refresh(usuario)
        return usuario

    def definir_troca_obrigatoria(self, id_usuario: int, obrigatoria: bool) -> None:
        usuario = self.buscar_por_id(id_usuario)
        if usuario:
            usuario.troca_senha_obrigatoria = obrigatoria
            self.db.commit()
