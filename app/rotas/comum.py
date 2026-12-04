"""
Controller (MVC): funcoes de apoio usadas por mais de um blueprint de app/rotas/.

Camada MVC: Controller (rotas).
"""

from flask import abort

from src.dao.incidente_dao import IncidenteDAO
from src.database import abrir_sessao


def buscar_incidente_ou_404(id_incidente: int):
    """
    Busca o incidente pelo id para a tela de detalhe (gestor e supervisor).
    Recebe o id da URL e devolve o Incidente; se nao existir, responde 404.
    """
    sessao = abrir_sessao()
    try:
        incidente = IncidenteDAO(sessao).buscar_por_id(id_incidente)
        if not incidente:
            abort(404)
        return incidente
    finally:
        sessao.close()
