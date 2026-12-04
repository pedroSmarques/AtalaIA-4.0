"""
Diagnostico da deteccao: confere classes e parametros e salva imagens com TODAS as caixas
(classe, id e confianca; em laranja as que os filtros recusam, com o motivo).

Uso (na pasta do projeto, com o ambiente virtual; feche o servidor se a camera for DroidCam):
    .venv\\Scripts\\python.exe visao_computacional\\avaliar_modelo.py
    .venv\\Scripts\\python.exe visao_computacional\\avaliar_modelo.py http://192.168.0.15:4747/video --amostras 40
    .venv\\Scripts\\python.exe visao_computacional\\avaliar_modelo.py videos\\demo.mp4 --imgsz 960

Sem fonte, usa fonte_teste do config_deteccao.yaml (ou a 1a camera ativa do banco, ou a webcam 0).
As imagens vao para visao_computacional/diagnostico/<data_hora>/ (fora do Git).

Ferramenta de linha de comando, fora do MVC.
"""

import argparse
import csv
import os
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2  # noqa: E402
import yaml  # noqa: E402

from app.visao import filtros  # noqa: E402
from app.visao.config import RAIZ, carregar_config  # noqa: E402
from app.visao.detector import CLASSE_PESSOA, Detector, desenhar_diagnostico  # noqa: E402
from app.visao.epi import CLASSES_DE_FALTA, EPIS  # noqa: E402
from app.visao.fonte import Captura, dica_de_conexao, fonte_configurada, tipo_da_fonte  # noqa: E402

PASTA = os.path.join(RAIZ, "visao_computacional", "diagnostico")
DATA_YAML = os.path.join(RAIZ, "visao_computacional", "dataset", "data.yaml")


def conferir_classes(nomes: dict, config: dict):
    print(f"model.names: {nomes}")
    modelo = [nomes[i] for i in sorted(nomes)]
    if os.path.exists(DATA_YAML):
        with open(DATA_YAML, encoding="utf-8") as arquivo:
            do_dataset = list(yaml.safe_load(arquivo)["names"])
        print(f"data.yaml:   {do_dataset} -> {'mesma ordem' if do_dataset == modelo else 'ORDEM DIFERENTE!'}")
    faltam = [e for e in EPIS if e not in modelo]
    print(
        "Regra de EPI (liga pelo NOME): " + (f"o modelo NAO tem {faltam}" if faltam else "CAPACETE e OCULOS presentes")
    )
    estranhas = [c for c in config["mapa_classes"] if c not in modelo and c not in CLASSES_DE_FALTA]
    print(
        f"mapa_classes: {config['mapa_classes'] or 'vazio'}"
        + (f" (classes inexistentes: {estranhas})" if estranhas else "")
    )


def principal():
    config = carregar_config()
    p = argparse.ArgumentParser(description="Salva imagens com as caixas do modelo para diagnostico.")
    p.add_argument("fonte", nargs="?", help="URL, numero da webcam ou arquivo de video")
    p.add_argument("--amostras", type=int, default=20, help="quantas imagens salvar (padrao %(default)s)")
    p.add_argument("--intervalo", type=float, default=1.0, help="segundos entre amostras (padrao %(default)s)")
    p.add_argument("--conf", type=float, default=0.05, help="confianca minima pedida ao YOLO (padrao %(default)s)")
    p.add_argument("--imgsz", type=int, default=config["imgsz"])
    p.add_argument("--saida", default=os.path.join(PASTA, f"{datetime.now():%Y%m%d_%H%M%S}"))
    args = p.parse_args()

    fonte = args.fonte or fonte_configurada(config)
    if tipo_da_fonte(fonte) is None:
        print(dica_de_conexao(fonte))
        return 2
    epi = config["epi"]
    detector = Detector(
        config["modelo"],
        str(config["dispositivo"]),
        args.imgsz,
        args.conf,
        epi["modelo_pessoas"],
        epi["confianca_pessoa"],
        config["predicao"],
    )
    conferir_classes(detector.nomes, config)
    print(f"predict: imgsz={args.imgsz} conf={args.conf} {detector.predicao}")
    print(f"limiares por classe: {epi['confianca_por_classe']}")

    captura = Captura(fonte)
    if not captura.abrir():
        print(dica_de_conexao(fonte))
        return 1
    os.makedirs(args.saida, exist_ok=True)
    linhas, tempos, proxima = [], [], 0.0
    try:
        while len(tempos) < args.amostras:
            quadro = captura.ler()
            if quadro is None:
                print("A fonte parou de enviar imagens.")
                break
            if time.monotonic() < proxima:
                continue
            proxima = time.monotonic() + args.intervalo
            inicio = time.perf_counter()
            deteccoes = detector.detectar(quadro)
            tempos.append(time.perf_counter() - inicio)
            aceitas, recusadas = filtros.filtrar(deteccoes, config, quadro.shape[:2])
            nome = f"amostra_{len(tempos):03d}.jpg"
            ok, dados = cv2.imencode(".jpg", desenhar_diagnostico(quadro, aceitas, recusadas))
            if ok:
                with open(os.path.join(args.saida, nome), "wb") as arquivo:  # imwrite falha com acentos no caminho
                    arquivo.write(dados.tobytes())
            for d, motivo in [(d, "") for d in aceitas] + recusadas:
                x1, y1, x2, y2 = d.caixa
                linhas.append([nome, d.classe, d.id_classe, f"{d.confianca:.2f}", x2 - x1, y2 - y1, motivo])
            vistos = ", ".join(
                f"{d.classe}(id {d.id_classe}) {d.confianca:.0%}" for d in deteccoes if d.classe != CLASSE_PESSOA
            )
            print(f"{nome}: {vistos or 'nenhum EPI'} | recusadas: {len(recusadas)}")
    except KeyboardInterrupt:
        pass
    finally:
        captura.fechar()

    with open(os.path.join(args.saida, "deteccoes.csv"), "w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo, delimiter=";")
        escritor.writerow(["imagem", "classe", "id", "confianca", "largura", "altura", "motivo_da_recusa"])
        escritor.writerows(linhas)
    for classe in EPIS:
        todas = [linha for linha in linhas if linha[1] == classe]
        aceitas = [float(linha[3]) for linha in todas if not linha[6]]
        faixa = f", confianca {min(aceitas):.2f} a {max(aceitas):.2f}" if aceitas else ""
        print(f"{classe}: {len(todas)} caixa(s), {len(aceitas)} aceita(s){faixa}")
    if tempos:
        ms = 1000 * sum(tempos[1:] or tempos) / len(tempos[1:] or tempos)  # a 1a inclui o aquecimento
        print(f"YOLO (EPI + pessoas): {ms:.0f} ms = {1000 / ms:.1f} FPS")
    print(f"Imagens e deteccoes.csv em: {args.saida}")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
