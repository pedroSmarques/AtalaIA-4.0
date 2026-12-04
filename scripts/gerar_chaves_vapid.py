"""
Gera as chaves VAPID das notificacoes push e grava no .env (uma vez so).

    .venv\\Scripts\\python.exe scripts\\gerar_chaves_vapid.py

Se o .env ja tiver as chaves, nao faz nada: trocar as chaves invalida todas as
inscricoes (cada pessoa teria que ativar as notificacoes de novo).
A chave privada fica so no .env (fora do git). Nunca coloque no codigo.

Ferramenta de linha de comando, fora do MVC.
"""

import base64
import os
import sys

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARQUIVO_ENV = os.path.join(RAIZ, ".env")


def _b64url(dados: bytes) -> str:
    return base64.urlsafe_b64encode(dados).rstrip(b"=").decode()


def gerar_chaves() -> tuple[str, str]:
    """Devolve (publica, privada) em base64url: o formato que o navegador e o pywebpush aceitam."""
    chave = ec.generate_private_key(ec.SECP256R1())
    privada = chave.private_numbers().private_value.to_bytes(32, "big")
    publica = chave.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    return _b64url(publica), _b64url(privada)


def main() -> int:
    linhas = []
    if os.path.exists(ARQUIVO_ENV):
        with open(ARQUIVO_ENV, encoding="utf-8") as arquivo:
            linhas = arquivo.read().splitlines()
    if any(l.startswith("VAPID_PRIVATE_KEY=") and l.split("=", 1)[1].strip() for l in linhas):
        print("O .env ja tem as chaves VAPID. Nada foi alterado.")
        return 0

    publica, privada = gerar_chaves()
    linhas = [l for l in linhas if not l.startswith(("VAPID_PUBLIC_KEY=", "VAPID_PRIVATE_KEY="))]
    novas = [
        "",
        "# Notificacoes push (gerado por scripts/gerar_chaves_vapid.py)",
        f"VAPID_PUBLIC_KEY={publica}",
        f"VAPID_PRIVATE_KEY={privada}",
    ]
    if not any(l.startswith("VAPID_CONTATO=") for l in linhas):
        novas.append("VAPID_CONTATO=mailto:seguranca@atalaia.com")
    with open(ARQUIVO_ENV, "w", encoding="utf-8") as arquivo:
        arquivo.write("\n".join(linhas + novas) + "\n")
    print("Chaves VAPID gravadas no .env. Reinicie o servidor.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
