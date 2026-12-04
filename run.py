"""
Inicia o servidor do ATALAIA (chamado pelo iniciar.bat) e os servicos das cameras ativas.

Ponto de entrada do sistema, fora do MVC.
"""

import logging
import os
import socket

from flask.helpers import get_debug_flag

from app import criar_app

app = criar_app()

PORTA = int(os.environ.get("PORTA") or os.environ.get("ATALAIA_PORTA") or "5000")


def ip_da_rede() -> str | None:
    """IP deste PC na rede local (o que o celular usa). None se nao houver rede."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))  # nao envia nada: so descobre qual placa de rede seria usada
            ip = s.getsockname()[0]
        return None if ip.startswith("127.") else ip
    except OSError:
        return None


def mostrar_enderecos():
    """Mostra no terminal os enderecos para abrir no PC e no celular."""
    ip = ip_da_rede()
    print()
    print(f"  Neste PC:   http://localhost:{PORTA}")
    if ip:
        print(f"  No celular: http://{ip}:{PORTA}   (Android/iPhone na mesma rede Wi-Fi)")
        print(f"  Se o celular nao abrir, o firewall do Windows pode estar bloqueando:")
        print(f"  veja docs/acesso-celular.md (secao 'Firewall').")
    else:
        print("  Sem rede detectada: conecte o PC ao Wi-Fi para usar no celular.")
    print()


if __name__ == "__main__":
    # Mostra no terminal os avisos do sistema, inclusive o resultado de cada envio de push
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(message)s")
    # Com FLASK_DEBUG=1 o Flask roda dois processos (um so vigia os arquivos).
    # Os servicos de camera sobem apenas no processo que atende as requisicoes,
    # e os enderecos aparecem uma vez so (no processo que vigia).
    if os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        mostrar_enderecos()
    if not get_debug_flag() or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        from app.visao.servico import iniciar_servicos

        iniciar_servicos(app)
    app.run(host="0.0.0.0", port=PORTA, threaded=True)
