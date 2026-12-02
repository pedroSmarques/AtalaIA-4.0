"""
Liga um tunel https (Cloudflare "quick tunnel") para o ATALAIA e mostra o endereco em destaque.

Chamado pelo iniciar-celular.bat. Espera o sistema responder na porta local e so entao
abre o tunel. Para encerrar o tunel: Ctrl+C ou feche esta janela.
Usa so a biblioteca padrao do Python.
"""
import glob
import os
import re
import shutil
import socket
import subprocess
import sys
import time

PORTA = int(os.environ.get("ATALAIA_PORTA", "5000"))
PADRAO_URL = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")


def achar_cloudflared() -> str | None:
    caminho = shutil.which("cloudflared")
    if caminho:
        return caminho
    # O winget instala aqui; a janela do .bat pode ainda nao enxergar o PATH novo
    candidatos = [
        os.path.join(os.environ.get("ProgramFiles(x86)", ""), "cloudflared", "cloudflared.exe"),
        os.path.join(os.environ.get("ProgramFiles", ""), "cloudflared", "cloudflared.exe"),
    ]
    candidatos += glob.glob(os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet", "Packages", "Cloudflare.cloudflared*", "cloudflared.exe"))
    return next((c for c in candidatos if os.path.isfile(c)), None)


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
    print("   ENDERECO HTTPS PARA O CELULAR (vale ate fechar esta janela):")
    print()
    print(f"   {url}")
    print()
    print("   iPhone: abra no Safari > Compartilhar > Adicionar a Tela de Inicio.")
    print("   Android: abra no Chrome > menu > Instalar app.")
    print("   Atencao: quem tiver este link consegue ver a tela de login.")
    print(linha)
    print()


def main() -> int:
    exe = achar_cloudflared()
    if not exe:
        print("[ERRO] O cloudflared nao esta instalado.")
        print("       Instale com:  winget install --id Cloudflare.cloudflared")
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
        [exe, "tunnel", "--no-autoupdate", "--url", f"http://localhost:{PORTA}"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
    )
    mostrou = False
    try:
        for linha in processo.stdout:
            if not mostrou:
                achado = PADRAO_URL.search(linha)
                if achado:
                    mostrar_url(achado.group(0))
                    mostrou = True
            elif " ERR " in linha:
                print(linha.rstrip())
        return processo.wait()
    except KeyboardInterrupt:
        return 0
    finally:
        if processo.poll() is None:
            processo.terminate()


if __name__ == "__main__":
    sys.exit(main())
