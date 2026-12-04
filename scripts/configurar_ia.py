r"""
Grava a chave do Gemini no .env sem aparecer na tela nem no historico do terminal.
Uso:  .venv\Scripts\python.exe scripts\configurar_ia.py

Ferramenta de linha de comando, fora do MVC.
"""

import getpass
import os
import re

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARQUIVO = os.path.join(RAIZ, ".env")


def gravar(nome: str, valor: str, texto: str) -> str:
    linha = f"{nome}={valor}"
    padrao = re.compile(rf"^{nome}=.*$", re.MULTILINE)
    if padrao.search(texto):
        return padrao.sub(lambda _: linha, texto)
    return texto.rstrip("\n") + f"\n{linha}\n"


def main():
    chave = getpass.getpass("Cole a chave do Gemini (nao aparece enquanto voce cola) e tecle Enter: ").strip()
    if not chave:
        print("Nenhuma chave informada. Nada foi alterado.")
        return
    texto = open(ARQUIVO, encoding="utf-8").read() if os.path.exists(ARQUIVO) else ""
    texto = gravar("IA_PROVEDOR", "gemini", texto)
    texto = gravar("IA_CHAVE", chave, texto)
    if not re.search(r"^IA_MODELO=\S", texto, re.MULTILINE):
        texto = gravar("IA_MODELO", "gemini-2.5-flash", texto)
    open(ARQUIVO, "w", encoding="utf-8").write(texto)
    print("Pronto. Chave gravada no .env. Reinicie o servidor para valer.")


if __name__ == "__main__":
    main()
