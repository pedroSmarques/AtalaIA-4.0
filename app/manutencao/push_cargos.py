"""
Push para um ou mais cargos (opcionalmente so quem acompanha um setor), usando o envio que
ja existe em app/notificacoes/push.py (mesma thread de envio, mesmo tratamento de inscricao expirada).

Camada MVC: Controller (servico com as regras usadas pelas rotas).
"""

from app.notificacoes import push
from src.dao.inscricao_push_dao import InscricaoPushDAO
from src.database import abrir_sessao


def acompanha_setor(usuario, id_setor: int | None) -> bool:
    """Quem nao tem setor vinculado acompanha todos; quem tem, so os seus."""
    if id_setor is None or not usuario.setores:
        return True
    return any(s.id_setor == id_setor for s in usuario.setores)


def enviar_para_cargos(cargos, dados, topico: str | None = None, id_setor: int | None = None) -> bool:
    """
    `dados`: dict pronto ({titulo, corpo, tag, url}) ou funcao(usuario) -> dict (ex.: URL por cargo).
    So agenda (nao espera a rede). Devolve False se o push nao esta configurado.
    """
    if not push.configurado():
        return False
    push._agendar(_enviar, list(cargos), dados, topico, id_setor)
    return True


def _enviar(cargos, dados, topico, id_setor):
    sessao = abrir_sessao()
    try:
        destinos = [
            (i, u) for i, u in InscricaoPushDAO(sessao).listar_por_cargos(cargos) if acompanha_setor(u, id_setor)
        ]
        if destinos:
            montar = dados if callable(dados) else (lambda _u: dados)
            push._enviar_lote(sessao, destinos, montar, topico)
    finally:
        sessao.close()
