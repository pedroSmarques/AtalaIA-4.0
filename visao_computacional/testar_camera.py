"""
Testa uma fonte de video com o modelo, sem precisar do servidor nem do banco.

Uso (na pasta do projeto, com o ambiente virtual):
    .venv\\Scripts\\python.exe visao_computacional\\testar_camera.py http://192.168.0.15:4747/video
    .venv\\Scripts\\python.exe visao_computacional\\testar_camera.py 0
    .venv\\Scripts\\python.exe visao_computacional\\testar_camera.py videos\\demo.mp4 --imgsz 480

Abre uma janela com as caixas e o FPS. Feche com Q ou ESC.

Ferramenta de linha de comando, fora do MVC.
"""

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2  # noqa: E402

from app.visao.config import carregar_config  # noqa: E402
from app.visao.detector import Detector, MedidorFps, desenhar  # noqa: E402
from app.visao.fonte import Captura, dica_de_conexao, tipo_da_fonte  # noqa: E402


def principal():
    config = carregar_config()
    p = argparse.ArgumentParser(description="Abre uma camera ou video e roda o YOLO.")
    p.add_argument("fonte", help="URL (http://192.168.10.99:4747/video), numero da webcam (0, 1) ou arquivo de video")
    p.add_argument(
        "--imgsz", type=int, default=config["imgsz"], help=f"tamanho da imagem do modelo (padrao {config['imgsz']})"
    )
    p.add_argument(
        "--conf", type=float, default=config["confianca_minima"], help="confianca minima (padrao %(default)s)"
    )
    p.add_argument(
        "--cada", type=int, default=config["analisar_a_cada"], help="roda o YOLO a cada N quadros (padrao %(default)s)"
    )
    p.add_argument("--modelo", default=config["modelo"], help="arquivo do modelo (.pt ou pasta _openvino_model)")
    p.add_argument("--dispositivo", default=str(config["dispositivo"]), help="cpu ou 0 (placa NVIDIA)")
    p.add_argument("--sem-janela", action="store_true", help="nao abre janela; so mostra o FPS no terminal")
    p.add_argument("--segundos", type=float, default=0, help="encerra depois de N segundos (0 = ate fechar)")
    args = p.parse_args()

    if tipo_da_fonte(args.fonte) is None:
        print(dica_de_conexao(args.fonte))
        return 2

    print(f"Carregando o modelo {args.modelo} ...")
    detector = Detector(args.modelo, args.dispositivo, args.imgsz, args.conf)
    print(f"Classes do modelo: {', '.join(detector.nomes.values())}")

    print(f"Abrindo a fonte {args.fonte} ...")
    captura = Captura(args.fonte)
    if not captura.abrir():
        print(dica_de_conexao(args.fonte))
        return 1
    print("Conectado. Feche a janela com Q ou ESC.")

    deteccoes, n, fps = [], 0, 0.0
    medidor = MedidorFps()
    tempos_yolo = []
    inicio = time.monotonic()
    ultimo_print = inicio
    try:
        while True:
            quadro = captura.ler()
            if quadro is None:
                print("A camera parou de enviar imagens. " + dica_de_conexao(args.fonte))
                return 1
            if n % max(1, args.cada) == 0:
                t0 = time.perf_counter()
                deteccoes = detector.detectar(quadro)
                tempos_yolo.append(time.perf_counter() - t0)
            n += 1
            agora = time.monotonic()
            fps = medidor.marcar(agora)

            if agora - ultimo_print >= 2:
                ms = 1000 * sum(tempos_yolo[-20:]) / len(tempos_yolo[-20:])
                print(f"{fps:5.1f} FPS | YOLO {ms:.0f} ms | {len(deteccoes)} deteccao(oes)")
                ultimo_print = agora
            if args.segundos and agora - inicio >= args.segundos:
                break
            if not args.sem_janela:
                cv2.imshow("ATALAIA - teste de camera (Q para sair)", desenhar(quadro, deteccoes, fps=fps))
                if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                    break
    except KeyboardInterrupt:
        pass
    finally:
        captura.fechar()
        cv2.destroyAllWindows()
    if tempos_yolo:
        ms = 1000 * sum(tempos_yolo) / len(tempos_yolo)
        print(f"Resumo: {n} quadros, {fps:.1f} FPS no fim, YOLO medio {ms:.0f} ms ({1000 / ms:.1f} inferencias/s).")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
