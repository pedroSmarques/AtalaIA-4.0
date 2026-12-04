"""Leitura do arquivo visao_computacional/config_deteccao.yaml (com valores padrao).

Camada MVC: Controller (servico de visao computacional usado pelas rotas).
"""

import os

import yaml

from app.visao.epi import PADRAO_EPI, normalizar_gravidade
from app.visao.filtros import juntar_filtros
from app.visao.suavizacao import PADRAO_SUAVIZACAO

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
    "fonte_teste": "",
    "predicao": {"agnostic_nms": False, "iou": 0.7, "classes": None},
    "mapa_classes": {},
    "epi": PADRAO_EPI,
    "filtros": None,
    "suavizacao": PADRAO_SUAVIZACAO,
}


def caminho_do_projeto(caminho: str) -> str:
    """Caminho relativo -> absoluto a partir da pasta do projeto."""
    return caminho if os.path.isabs(caminho) else os.path.join(RAIZ, caminho)


def carregar_config(caminho: str = ARQUIVO_CONFIG) -> dict:
    """Le o config_deteccao.yaml por cima dos valores padrao. Devolve o dicionario de ajustes."""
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
    config["epi"] = _config_epi(config.get("epi"))
    config["fonte_teste"] = str(config.get("fonte_teste") or "").strip()
    config["predicao"] = {**PADRAO["predicao"], **(config.get("predicao") or {})}
    config["filtros"] = juntar_filtros(config.get("filtros"))
    config["suavizacao"] = {**PADRAO_SUAVIZACAO, **(config.get("suavizacao") or {})}
    return config


def _config_epi(valores) -> dict:
    epi = {**PADRAO_EPI, **(valores or {})}
    epi["ligado"] = bool(epi["ligado"])
    epi["modelo_pessoas"] = caminho_do_projeto(str(epi["modelo_pessoas"]))
    for chave in ("confianca_pessoa", "confianca_epi", "altura_minima"):
        epi[chave] = float(epi[chave])
    por_classe = {**PADRAO_EPI["confianca_por_classe"], **(epi.get("confianca_por_classe") or {})}
    epi["confianca_por_classe"] = {str(c).strip().upper(): float(v) for c, v in por_classe.items()}
    epi["exigidos"] = [str(e).strip().upper() for e in (epi["exigidos"] or [])]
    epi["gravidade_um_epi"] = normalizar_gravidade(epi["gravidade_um_epi"], "media")
    epi["gravidade_ambos"] = normalizar_gravidade(epi["gravidade_ambos"], "grave")
    return epi
