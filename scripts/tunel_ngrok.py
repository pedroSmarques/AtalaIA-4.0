"""
Liga o tunel https fixo do ngrok para o ATALAIA e mostra o endereco em destaque.

Chamado pelo iniciar-celular.bat. Espera o sistema responder na porta local e so entao
abre o tunel no dominio fixo. Le NGROK_DOMINIO e PORTA do .env. Nao le nem grava o
authtoken: ele fica na configuracao do proprio ngrok (ngrok config add-authtoken ...).
Para encerrar o tunel: Ctrl+C ou feche esta janela. Usa so a biblioteca padrao do Python.

Ferramenta de linha de comando, fora do MVC.
"""

import os
import shutil
import socket
import subprocess
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ler_env() -> dict:
    valores = {}
    try:
        with open(os.path.join(RAIZ, ".env"), encoding="utf-8") as f:
            for linha in f:
                linha = linha.strip()
                if linha and not linha.startswith("#") and "=" in linha:
                    chave, _, valor = linha.partition("=")
                    valores[chave.strip()] = valor.strip().strip('"').strip("'")
    except OSError:
        pass
    return valores


ENV = ler_env()
PORTA = int(os.environ.get("PORTA") or ENV.get("PORTA") or os.environ.get("ATALAIA_PORTA") or "5000")
DOMINIO = (os.environ.get("NGROK_DOMINIO") or ENV.get("NGROK_DOMINIO") or "").strip()
DOMINIO = DOMINIO.removeprefix("https://").removeprefix("http://").rstrip("/")


def sistema_no_ar() -> bool:
    try:
        with socket.create_connection(("127.0.0.1", PORTA), timeout=1):
            return True
    except OSError:
        return False


def mostrar_url(url: str):
    linha = "=" * 62
    print()
    print(linha)
    print("   ENDERECO FIXO PARA O CELULAR (vale ate fechar esta janela):")
    print()
    print(f"   {url}")
    print()
    print("   iPhone: abra no Safari > Compartilhar > Adicionar a Tela de Inicio.")
    print("   Android: abra no Chrome > menu > Instalar app.")
    print("   Se aparecer a pagina de aviso do ngrok, toque em 'Visit Site' (so na 1a vez).")
    print("   Atencao: quem tiver este link consegue ver a tela de login.")
    print(linha)
    print()


def main() -> int:
    exe = shutil.which("ngrok")
    if not exe:
        print("[ERRO] O ngrok nao esta instalado. Instale com:  winget install ngrok.ngrok")
        return 1
    if not DOMINIO:
        print("[ERRO] Falta NGROK_DOMINIO no .env (veja o .env.example).")
        return 1

    print(f"Aguardando o ATALAIA ligar na porta {PORTA}...")
    inicio = time.time()
    while not sistema_no_ar():
        if time.time() - inicio > 900:
            print("[ERRO] O sistema nao respondeu em 15 minutos. Veja a outra janela.")
            return 1
        time.sleep(1)

    print("Sistema no ar. Abrindo o tunel...")
    processo = subprocess.Popen(
        [exe, "http", f"--url=https://{DOMINIO}", str(PORTA), "--log=stdout", "--log-format=logfmt"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    mostrou = False
    try:
        for linha in processo.stdout:
            if not mostrou and "started tunnel" in linha:
                mostrar_url(f"https://{DOMINIO}")
                mostrou = True
            elif "ERR_NGROK_4018" in linha or "authtoken" in linha.lower() and "err" in linha.lower():
                print("[ERRO] O ngrok ainda nao tem o authtoken. Rode uma vez:  ngrok config add-authtoken SEU_TOKEN")
            elif "lvl=eror" in linha or "lvl=crit" in linha or "ERR_NGROK" in linha:
                print(linha.rstrip())
        return processo.wait()
    except KeyboardInterrupt:
        return 0
    finally:
        if processo.poll() is None:
            processo.terminate()


if __name__ == "__main__":
    sys.exit(main())
