"""
Acesso por http (rede local) ou https (tunel): tudo decidido a cada requisicao.

- Os cabecalhos X-Forwarded-* so valem quando a conexao vem do proprio PC (o agente do
  tunel roda aqui). Um aparelho da rede nao consegue forjar https nem outro IP.
- O flag Secure dos cookies (acesso, renovacao, CSRF e sessao) segue a conexao: em https
  sempre, em http nunca (o navegador do celular descarta cookie Secure vindo por http).

Camada MVC: Controller (seguranca e acesso das rotas).
"""

from werkzeug.middleware.proxy_fix import ProxyFix

_PROXY_LOCAL = ("127.0.0.1", "::1")


def _com_secure(cookie: str, https: bool) -> str:
    partes = [p for p in cookie.split(";") if p.strip().lower() != "secure"]
    if https:
        partes.append(" Secure")
    return ";".join(partes)


class CookiesPorConexao:
    """Ajusta todos os Set-Cookie na saida, inclusive o da sessao do Flask e os do logout."""

    def __init__(self, app):
        self.app = app

    def __call__(self, environ, start_response):
        def responder(status, cabecalhos, exc_info=None):
            https = environ.get("wsgi.url_scheme") == "https"
            cabecalhos = [
                (nome, _com_secure(valor, https) if nome.lower() == "set-cookie" else valor)
                for nome, valor in cabecalhos
            ]
            return start_response(status, cabecalhos, exc_info)

        return self.app(environ, responder)


class ProxyLocal:
    """ProxyFix (um unico proxy) somente para quem se conecta a partir do proprio PC."""

    def __init__(self, app):
        self.direto = app
        self.via_proxy = ProxyFix(app, x_for=1, x_proto=1, x_host=1)

    def __call__(self, environ, start_response):
        app = self.via_proxy if environ.get("REMOTE_ADDR") in _PROXY_LOCAL else self.direto
        return app(environ, start_response)


def aplicar_acesso(app) -> None:
    """Envolve o app para tratar http (rede local) e https (tunel) a cada requisicao."""
    app.wsgi_app = ProxyLocal(CookiesPorConexao(app.wsgi_app))
