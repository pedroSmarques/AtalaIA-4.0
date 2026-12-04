"""
Coleta de fotos para treinar o modelo.

Uso (na pasta do projeto, com o ambiente virtual; feche o servidor se a camera for DroidCam):
    .venv\\Scripts\\python.exe visao_computacional\\coletar_dataset.py
    .venv\\Scripts\\python.exe visao_computacional\\coletar_dataset.py http://192.168.0.15:4747/video

Teclas: ESPACO salva o quadro | A liga/desliga a captura automatica (1 por segundo) | Q sai.
As fotos vao para visao_computacional/dataset_coleta/ (fora do Git: sao imagens de pessoas).

Ferramenta de linha de comando, fora do MVC.
"""

import argparse
import os
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2  # noqa: E402

from app.visao.config import RAIZ, carregar_config  # noqa: E402
from app.visao.fonte import Captura, dica_de_conexao, fonte_configurada, tipo_da_fonte  # noqa: E402

PASTA = os.path.join(RAIZ, "visao_computacional", "dataset_coleta")
INTERVALO_AUTOMATICO = 1.0

LISTA = """
O QUE FOTOGRAFAR (varie a distancia: perto, 2 m, 4 m; o angulo: frente, lado, 3/4, cabeca baixa;
e a luz: janela, lampada, contraluz, pouca luz; mude tambem o fundo e a pessoa):
  [ ] com capacete (sem oculos)
  [ ] sem capacete
  [ ] com oculos industrial transparente (sem capacete)
  [ ] sem oculos
  [ ] com os dois (capacete e oculos)
  [ ] negativos: oculos comum de grau/sol, estojo dos oculos, oculos na mesa ou na mao,
      bone, touca, capuz, balde, tigela e outros objetos parecidos
Meta: pelo menos 50 fotos de cada item. Fotos quase iguais ajudam pouco: mexa-se entre uma e outra.
"""


def salvar(quadro, pasta: str = PASTA) -> str:
    os.makedirs(pasta, exist_ok=True)
    caminho = os.path.join(pasta, f"coleta_{datetime.now():%Y%m%d_%H%M%S_%f}.jpg")
    ok, dados = cv2.imencode(".jpg", quadro, [cv2.IMWRITE_JPEG_QUALITY, 95])
    if not ok:
        raise ValueError("nao foi possivel gerar o JPEG")
    with open(caminho, "wb") as arquivo:  # imwrite falha com acentos no caminho
        arquivo.write(dados.tobytes())
    return caminho


def com_legenda(quadro, total: int, automatico: bool):
    """Copia do quadro com o contador e as teclas (a foto salva vai limpa)."""
    img = quadro.copy()
    linhas = [
        f"Fotos salvas: {total}" + ("   [AUTOMATICO]" if automatico else ""),
        "ESPACO salva | A automatico | Q sai",
    ]
    for i, texto in enumerate(linhas):
        pos = (10, 28 + 26 * i)
        cv2.putText(img, texto, pos, cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 4, cv2.LINE_AA)
        cv2.putText(img, texto, pos, cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 1, cv2.LINE_AA)
    return img


def principal():
    p = argparse.ArgumentParser(description="Coleta fotos da camera para o dataset.")
    p.add_argument("fonte", nargs="?", help="URL, numero da webcam ou arquivo de video")
    args = p.parse_args()
    print(LISTA)

    fonte = args.fonte or fonte_configurada(carregar_config())
    if tipo_da_fonte(fonte) is None:
        print(dica_de_conexao(fonte))
        return 2
    captura = Captura(fonte)
    if not captura.abrir():
        print(dica_de_conexao(fonte))
        return 1
    ja_havia = len([n for n in os.listdir(PASTA) if n.endswith(".jpg")]) if os.path.isdir(PASTA) else 0
    print(f"Fonte: {fonte} | pasta: {PASTA} ({ja_havia} foto(s) ja salvas)")
    total, automatico, ultima = ja_havia, False, 0.0
    try:
        while True:
            quadro = captura.ler()
            if quadro is None:
                print("A camera parou de enviar imagens. " + dica_de_conexao(fonte))
                return 1
            cv2.imshow("ATALAIA - coleta (Q para sair)", com_legenda(quadro, total, automatico))
            tecla = cv2.waitKey(1) & 0xFF
            if tecla in (ord("q"), ord("Q"), 27):
                break
            if tecla in (ord("a"), ord("A")):
                automatico, ultima = not automatico, 0.0
            if tecla == ord(" ") or (automatico and time.monotonic() - ultima >= INTERVALO_AUTOMATICO):
                ultima = time.monotonic()
                salvar(quadro)
                total += 1
    except KeyboardInterrupt:
        pass
    finally:
        captura.fechar()
        cv2.destroyAllWindows()
    print(f"{total - ja_havia} foto(s) nova(s); {total} no total em {PASTA}")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
