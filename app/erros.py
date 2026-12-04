"""
Paginas de erro (401, 403, 404, 413, 500). Acesso negado e upload grande tambem viram evento de seguranca.

Camada MVC: Controller (rotas).
"""

from flask import render_template
from flask_jwt_extended.exceptions import NoAuthorizationError


def registrar_handlers_erro(app):
    """Liga as paginas de erro ao app. Recebe o app Flask."""

    @app.errorhandler(401)
    def nao_autorizado(e):
        return render_template("erros/401.html"), 401

    @app.errorhandler(403)
    def acesso_negado(e):
        from flask import request

        from app.seguranca.eventos import registrar_evento

        if not request.environ.get("atalaia.evento_403_registrado"):  # CSRF invalido ja foi registrado como tal
            registrar_evento("ACESSO_NEGADO", trecho=f"{request.method} {request.path}")
        return render_template("erros/403.html"), 403

    @app.errorhandler(413)
    def arquivo_grande(e):
        from flask import flash, redirect, request, url_for

        from app.seguranca.eventos import registrar_evento

        registrar_evento(
            "UPLOAD_RECUSADO", trecho=f"grande demais: {request.content_length or '?'} bytes em {request.path}"
        )
        flash("O arquivo enviado é grande demais. A foto deve ter no máximo 2 MB.", "erro")
        return redirect(url_for("perfil.meu_perfil"))

    @app.errorhandler(404)
    def nao_encontrado(e):
        return render_template("erros/404.html"), 404

    @app.errorhandler(500)
    def erro_interno(e):
        return render_template("erros/500.html"), 500

    @app.errorhandler(NoAuthorizationError)
    def sem_autorizacao_jwt(e):
        from flask import redirect, url_for

        return redirect(url_for("autenticacao.login"))
