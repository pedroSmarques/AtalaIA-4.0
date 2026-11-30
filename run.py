import os

from flask.helpers import get_debug_flag

from app import criar_app

app = criar_app()

if __name__ == "__main__":
    # Com FLASK_DEBUG=1 o Flask roda dois processos (um so vigia os arquivos).
    # Os servicos de camera sobem apenas no processo que atende as requisicoes.
    if not get_debug_flag() or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        from app.visao.servico import iniciar_servicos
        iniciar_servicos(app)
    app.run(host="0.0.0.0", port=5000, threaded=True)
