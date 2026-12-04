"""
Ponto unico de "novo incidente": quem precisa reagir (notificacao push, e-mail, WhatsApp...) se registra aqui.

    from app.visao.eventos import ao_novo_incidente

    @ao_novo_incidente
    def notificar(incidente):      # incidente: NovoIncidente
        ...

`emitir_novo_incidente` e chamada por `salvar_incidente` logo depois de gravar o incidente no banco.
Os ouvintes rodam na thread da camera, um depois do outro: tem que ser rapido (para algo lento, abra uma thread).
Se um ouvinte falhar, o erro e registrado no log e os demais continuam; a deteccao nunca para por causa deles.

Camada MVC: Controller (servico de visao computacional usado pelas rotas).
"""

import logging
from dataclasses import asdict, dataclass
from datetime import datetime

log = logging.getLogger("atalaia.cameras")


@dataclass(frozen=True)
class NovoIncidente:
    """Dados de um incidente recem-gravado, entregues aos ouvintes (push, avisos)."""

    id_incidente: int
    id_camera: int
    codigo_camera: str
    id_setor: int | None
    nome_setor: str | None
    id_tipo: int
    tipo: str  # "Sem capacete" | "Sem óculos" | "Sem capacete e óculos"
    gravidade: str  # leve | media | grave | critica
    confianca: float  # 0 a 1
    data_hora: datetime
    foto: str  # caminho relativo a static/ (ex.: uploads/incidentes/cam1_....jpg)

    def como_dict(self) -> dict:
        dados = asdict(self)
        dados["data_hora"] = self.data_hora.isoformat(timespec="seconds")
        return dados


_ouvintes: list = []


def ao_novo_incidente(funcao):
    """Registra `funcao(incidente)` como ouvinte (serve como decorador). Devolve a propria funcao."""
    if funcao not in _ouvintes:
        _ouvintes.append(funcao)
    return funcao


def remover_ouvinte(funcao) -> None:
    """Desliga um ouvinte de novo incidente (usado pelos testes)."""
    if funcao in _ouvintes:
        _ouvintes.remove(funcao)


def emitir_novo_incidente(incidente: NovoIncidente) -> None:
    """Avisa todos os ouvintes. Erro de um ouvinte vai para o log e nao para a deteccao."""
    for ouvinte in list(_ouvintes):
        try:
            ouvinte(incidente)
        except Exception as erro:
            log.error("ouvinte de novo incidente %s falhou: %s", getattr(ouvinte, "__name__", ouvinte), erro)


# ---------- camera offline ----------
# Mesmo esquema: `funcao(id_camera, codigo, quando)` e chamada quando uma camera que estava online cai.
_ouvintes_offline: list = []


def ao_camera_offline(funcao):
    """Registra `funcao(id_camera, codigo, quando)` como ouvinte. Devolve a propria funcao."""
    if funcao not in _ouvintes_offline:
        _ouvintes_offline.append(funcao)
    return funcao


def emitir_camera_offline(id_camera: int, codigo: str, quando: datetime | None = None) -> None:
    """Avisa os ouvintes que uma camera online caiu."""
    quando = quando or datetime.now()
    for ouvinte in list(_ouvintes_offline):
        try:
            ouvinte(id_camera, codigo, quando)
        except Exception as erro:
            log.error("ouvinte de camera offline %s falhou: %s", getattr(ouvinte, "__name__", ouvinte), erro)
