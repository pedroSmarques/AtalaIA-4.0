from sqlalchemy.orm import Session

from src.models import ConfiguracaoSistema

# Valores usados enquanto o tecnico nao muda nada na tela
PADROES = {
    "email_responsavel_ti": "coordenacao.ti@atalaia.com",   # cargo superior do tecnico (comunicado de camera)
    "cargo_responsavel_ti": "Coordenação de TI",
    "alerta_ip_limite": "10",                                # push ao tecnico: mesmo IP com mais de N eventos em 5 min
}


class ConfiguracaoDAO:
    def __init__(self, db: Session):
        self.db = db

    def obter(self, chave: str) -> str:
        item = self.db.get(ConfiguracaoSistema, chave)
        return item.valor if item is not None else PADROES.get(chave, "")

    def obter_int(self, chave: str) -> int:
        try:
            return int(self.obter(chave))
        except ValueError:
            return int(PADROES[chave])

    def todas(self) -> dict[str, str]:
        return {chave: self.obter(chave) for chave in PADROES}

    def definir(self, chave: str, valor: str) -> None:
        item = self.db.get(ConfiguracaoSistema, chave)
        if item is None:
            self.db.add(ConfiguracaoSistema(chave=chave, valor=valor))
        else:
            item.valor = valor
        self.db.commit()
