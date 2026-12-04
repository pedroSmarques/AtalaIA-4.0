"""Logs de seguranca: deteccao de SQLi/XSS em toda requisicao e registro dos eventos.

Camada MVC: Controller (seguranca e acesso das rotas).
"""

from flask import request
from werkzeug.datastructures import MultiDict

_TIPOS_DE_FORMULARIO = ("application/x-www-form-urlencoded", "multipart/form-data")


def registrar_seguranca(app) -> None:
    """Liga ao app a procura de SQLi/XSS em toda requisicao. Recebe o app Flask."""
    from app.seguranca.deteccao import inspecionar
    from app.seguranca.eventos import registrar_evento

    @app.before_request
    def procurar_ataques():
        if request.endpoint == "static":
            return None
        try:
            form = request.form if request.mimetype in _TIPOS_DE_FORMULARIO else MultiDict()
            achados = inspecionar(request.args, form)
        except Exception:
            return None  # corpo invalido: o Flask trata depois
        for tipo, trecho in achados.items():
            registrar_evento(tipo, trecho=trecho)
        return None  # so registra: a requisicao segue e a protecao normal faz o resto
