"""
Regra de EPI: junta o que o YOLO viu (pessoas, capacetes, oculos) e decide quem esta sem o que.

O modelo treinado (best.pt) so enxerga o EPI PRESENTE. Para saber quem NAO esta usando, o detector
tambem acha as pessoas (yolov8n.pt, classe "person") e aqui cada EPI e ligado a pessoa em cujo
rosto/cabeca ele aparece. Pessoa sem o EPI = falta.

Camada MVC: Controller (servico de visao computacional usado pelas rotas).
"""

from dataclasses import dataclass, field

from app.visao.detector import CLASSE_PESSOA, Deteccao

EPIS = ("CAPACETE", "OCULOS")

# Classes "sinteticas": nao saem do modelo, saem desta regra. Entram no mapa_classes como as demais.
SEM_CAPACETE = "SEM_CAPACETE"
SEM_OCULOS = "SEM_OCULOS"
SEM_AMBOS = "SEM_CAPACETE_E_OCULOS"
CLASSES_DE_FALTA = (SEM_CAPACETE, SEM_OCULOS, SEM_AMBOS)

# Nome do tipo de infracao criado no banco para cada falta.
NOMES_DOS_TIPOS = {
    SEM_CAPACETE: "Sem capacete",
    SEM_OCULOS: "Sem óculos",
    SEM_AMBOS: "Sem capacete e óculos",
}
GRAVIDADES = {"leve", "media", "grave", "critica"}
ALIAS_GRAVIDADE = {"alta": "grave", "média": "media", "crítica": "critica"}

PADRAO_EPI = {
    "ligado": True,
    "modelo_pessoas": "visao_computacional/yolov8n.pt",
    "confianca_pessoa": 0.5,  # pessoa detectada com menos que isso nao conta
    "confianca_epi": 0.25,  # EPI com menos que isso nao conta como "usando" (baixo = menos falso alarme)
    "confianca_por_classe": {"CAPACETE": 0.5, "OCULOS": 0.25},  # vale no lugar de confianca_epi
    "altura_minima": 0.12,  # pessoa menor que isso (fracao da altura do quadro) esta longe demais para julgar
    "exigidos": list(EPIS),  # quais EPIs sao obrigatorios
    "gravidade_um_epi": "media",  # falta de um so
    "gravidade_ambos": "grave",  # falta dos dois ("alta")
}


def normalizar_gravidade(valor, padrao: str) -> str:
    texto = str(valor).strip().lower()
    texto = ALIAS_GRAVIDADE.get(texto, texto)
    return texto if texto in GRAVIDADES else padrao


@dataclass
class PessoaEpi:
    """Uma pessoa vista pela camera e se esta usando cada EPI exigido."""

    caixa: tuple
    confianca: float
    # {"CAPACETE": True, "OCULOS": False}, so os exigidos; None = a suavizacao ainda esta analisando
    usando: dict = field(default_factory=dict)

    @property
    def faltando(self) -> list[str]:
        return [epi for epi, ok in self.usando.items() if ok is False]

    @property
    def conforme(self) -> bool:
        return all(self.usando.values())

    @property
    def classe_de_falta(self) -> str | None:
        falta = set(self.faltando)
        if not falta:
            return None
        if falta == {"CAPACETE"}:
            return SEM_CAPACETE
        if falta == {"OCULOS"}:
            return SEM_OCULOS
        return SEM_AMBOS


def _usa(epi: Deteccao, pessoa: Deteccao) -> bool:
    """O EPI esta na cabeca da pessoa: centro dentro da largura e na metade de cima da caixa."""
    x1, y1, x2, y2 = pessoa.caixa
    altura = y2 - y1
    cx = (epi.caixa[0] + epi.caixa[2]) / 2
    cy = (epi.caixa[1] + epi.caixa[3]) / 2
    return x1 <= cx <= x2 and y1 - 0.15 * altura <= cy <= y1 + 0.5 * altura


def analisar(deteccoes: list[Deteccao], config_epi: dict, altura_quadro: int | None = None) -> list[PessoaEpi]:
    """Uma PessoaEpi por pessoa grande e confiavel o bastante, com o que cada uma esta usando."""
    exigidos = [e for e in config_epi.get("exigidos", EPIS) if e in EPIS]
    minimo = config_epi.get("altura_minima", 0) * (altura_quadro or 0)
    confianca_epi = config_epi.get("confianca_epi", 0)
    por_classe = config_epi.get("confianca_por_classe") or {}
    confianca_pessoa = config_epi.get("confianca_pessoa", 0)
    epis = [d for d in deteccoes if d.classe in EPIS and d.confianca >= por_classe.get(d.classe, confianca_epi)]
    resultado = []
    for pessoa in deteccoes:
        if pessoa.classe != CLASSE_PESSOA or pessoa.confianca < confianca_pessoa:
            continue
        if pessoa.caixa[3] - pessoa.caixa[1] < minimo:
            continue
        usando = {e: any(d.classe == e and _usa(d, pessoa) for d in epis) for e in exigidos}
        resultado.append(PessoaEpi(pessoa.caixa, pessoa.confianca, usando))
    return resultado


def faltas_como_deteccoes(pessoas: list[PessoaEpi]) -> list[Deteccao]:
    """Cada pessoa com falta vira uma Deteccao SEM_* (confianca = a da pessoa), pronta para o mapa de classes."""
    return [Deteccao(p.classe_de_falta, p.confianca, p.caixa) for p in pessoas if p.classe_de_falta]


def estado_dos_epis(pessoas: list[PessoaEpi], exigidos) -> dict:
    """Resumo por EPI: "usando" (todos usam), "ausente" (alguem nao usa), "analisando" ou "sem_pessoa"."""
    estado = {}
    for epi in EPIS:
        if epi not in exigidos:
            estado[epi] = "nao_exigido"
        elif not pessoas:
            estado[epi] = "sem_pessoa"
        else:
            leituras = [p.usando.get(epi) for p in pessoas]
            estado[epi] = "ausente" if False in leituras else "analisando" if None in leituras else "usando"
    return estado
