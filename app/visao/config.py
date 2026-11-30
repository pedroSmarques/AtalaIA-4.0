"""Leitura do arquivo visao_computacional/config_deteccao.yaml (com valores padrao)."""
import os

import yaml

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ARQUIVO_CONFIG = os.path.join(RAIZ, "visao_computacional", "config_deteccao.yaml")
PASTA_INCIDENTES = os.path.join(RAIZ, "static", "uploads", "incidentes")

PADRAO = {
    "ligado": True,
    "modelo": "visao_computacional/runs/detect/train/weights/best.pt",
    "dispositivo": "cpu",
    "imgsz": 640,
    "analisar_a_cada": 3,
    "confianca_minima": 0.5,
    "espera_segundos": 30,
    "qualidade_jpeg": 70,
    "mapa_classes": {},
}


def caminho_do_projeto(caminho: str) -> str:
    """Caminho relativo -> absoluto a partir da pasta do projeto."""
    return caminho if os.path.isabs(caminho) else os.path.join(RAIZ, caminho)


def carregar_config(caminho: str = ARQUIVO_CONFIG) -> dict:
    config = dict(PADRAO)
    if os.path.exists(caminho):
        with open(caminho, encoding="utf-8") as arquivo:
            config.update(yaml.safe_load(arquivo) or {})
    config["mapa_classes"] = dict(config.get("mapa_classes") or {})
    config["imgsz"] = int(config["imgsz"])
    config["analisar_a_cada"] = max(1, int(config["analisar_a_cada"]))
    config["confianca_minima"] = float(config["confianca_minima"])
    config["espera_segundos"] = float(config["espera_segundos"])
    config["qualidade_jpeg"] = min(100, max(1, int(config["qualidade_jpeg"])))
    config["modelo"] = caminho_do_projeto(str(config["modelo"]))
    return config
