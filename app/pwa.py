"""
PWA: manifesto e service worker.

Os dois ficam na raiz do site (/manifest.webmanifest e /sw.js) para que o
service worker controle o site inteiro. Pasta static/ so serviria /static/sw.js.

Camada MVC: Controller (rotas).
"""

from flask import Blueprint, current_app, jsonify, make_response, send_from_directory

pwa_bp = Blueprint("pwa", __name__)

# Mesmas cores do tema do sistema (static/css/base.css)
COR_FUNDO = "#0e1426"
COR_DESTAQUE = "#3bb4d6"


@pwa_bp.route("/manifest.webmanifest")
def manifesto():
    """Manifesto do app instalavel (nome, cores, icones). Devolve JSON."""
    dados = {
        "id": "/",
        "name": "Atalaia 4.0",
        "short_name": "Atalaia",
        "description": "Centro de inteligencia operacional: cameras, incidentes e alertas.",
        "lang": "pt-BR",
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "orientation": "any",
        "background_color": COR_FUNDO,
        "theme_color": COR_FUNDO,
        "icons": [
            {"src": "/static/img/pwa/icone-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "/static/img/pwa/icone-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {
                "src": "/static/img/pwa/icone-maskable-512.png",
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "maskable",
            },
        ],
    }
    resposta = make_response(jsonify(dados))
    resposta.mimetype = "application/manifest+json"
    resposta.headers["Cache-Control"] = "no-cache"
    return resposta


@pwa_bp.route("/sw.js")
def service_worker():
    """Entrega o static/pwa/sw.js na raiz do site, para ele controlar todas as telas."""
    resposta = make_response(send_from_directory(current_app.static_folder, "pwa/sw.js", mimetype="text/javascript"))
    # O navegador sempre confere se o service worker mudou
    resposta.headers["Cache-Control"] = "no-cache"
    resposta.headers["Service-Worker-Allowed"] = "/"
    return resposta
