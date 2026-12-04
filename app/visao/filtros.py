"""
Filtros sobre o que o YOLO devolve, antes da regra de EPI:
  1. limiar de confianca por classe (oculos mais baixo, capacete mais alto);
  2. geometria: capacete e grande o bastante, de proporcao plausivel e no alto da pessoa;
     oculos e uma caixa pequena e larga na regiao da cabeca;
  3. caixa com perfil de oculos nunca conta como capacete.

Medidas "na pessoa": area = area do EPI / area da caixa da pessoa; altura = posicao do centro do EPI
(0 = topo da pessoa, 1 = pes). Os limites ficam em config_deteccao.yaml.

Camada MVC: Controller (servico de visao computacional usado pelas rotas).
"""

from app.visao.detector import CLASSE_PESSOA, Deteccao

CAPACETE, OCULOS = "CAPACETE", "OCULOS"

PADRAO_FILTROS = {
    "ligado": True,
    "capacete": {
        "proporcao_minima": 0.8,  # largura / altura
        "proporcao_maxima": 3.2,
        "area_minima": 0.02,  # fracao da caixa da pessoa
        "area_minima_quadro": 0.0008,  # fracao do quadro (usada quando nao ha pessoa)
        "altura_maxima": 0.35,  # centro ate 35% do topo da pessoa
    },
    "oculos": {
        "proporcao_minima": 1.0,
        "proporcao_maxima": 7.0,
        "area_maxima": 0.12,
        "area_maxima_quadro": 0.05,
        "altura_maxima": 0.5,
    },
    "perfil_oculos": {
        "proporcao_minima": 1.5,  # larga...
        "area_maxima": 0.03,  # ...e pequena em relacao a pessoa
        "sobreposicao": 0.6,  # ou quase a mesma caixa de um oculos aceito
    },
}


def juntar_filtros(valores) -> dict:
    """Padrao + o que veio do arquivo, secao por secao."""
    valores = valores or {}
    juntos = {"ligado": bool(valores.get("ligado", True))}
    for secao in ("capacete", "oculos", "perfil_oculos"):
        juntos[secao] = {**PADRAO_FILTROS[secao], **(valores.get(secao) or {})}
    return juntos


def limiar(classe: str, config: dict) -> float:
    """Confianca minima desta classe."""
    config_epi = config.get("epi") or {}
    por_classe = config_epi.get("confianca_por_classe") or {}
    if classe in por_classe:
        return float(por_classe[classe])
    if classe in (CAPACETE, OCULOS) and config_epi.get("ligado"):
        return float(config_epi.get("confianca_epi", config["confianca_minima"]))
    return float(config["confianca_minima"])


def sobreposicao(a: tuple, b: tuple) -> float:
    """Intersecao sobre uniao (IoU) de duas caixas."""
    largura = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    altura = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = largura * altura
    uniao = _area(a) + _area(b) - inter
    return inter / uniao if uniao else 0.0


def _area(caixa) -> float:
    return max(0, caixa[2] - caixa[0]) * max(0, caixa[3] - caixa[1])


def _proporcao(caixa) -> float:
    return (caixa[2] - caixa[0]) / max(1, caixa[3] - caixa[1])


def _centro(caixa) -> tuple:
    return (caixa[0] + caixa[2]) / 2, (caixa[1] + caixa[3]) / 2


def _pessoas_perto(caixa, pessoas) -> list:
    """Pessoas em cuja metade de cima (com folga) esta o centro da caixa."""
    cx, cy = _centro(caixa)
    return [
        p
        for p in pessoas
        if p.caixa[0] <= cx <= p.caixa[2]
        and p.caixa[1] - 0.15 * (p.caixa[3] - p.caixa[1]) <= cy <= p.caixa[1] + 0.6 * (p.caixa[3] - p.caixa[1])
    ]


def tem_perfil_de_oculos(caixa, pessoa_caixa, regra: dict) -> bool:
    """Caixa pequena e larga em relacao a pessoa."""
    area = _area(caixa) / max(1, _area(pessoa_caixa))
    return _proporcao(caixa) >= regra["proporcao_minima"] and area <= regra["area_maxima"]


def _motivo_na_pessoa(d: Deteccao, pessoa: Deteccao, filtros: dict) -> str | None:
    regra = filtros[d.classe.lower()]
    topo, base = pessoa.caixa[1], pessoa.caixa[3]
    altura = (_centro(d.caixa)[1] - topo) / max(1, base - topo)
    area = _area(d.caixa) / max(1, _area(pessoa.caixa))
    if d.classe == CAPACETE:
        if tem_perfil_de_oculos(d.caixa, pessoa.caixa, filtros["perfil_oculos"]):
            return "perfil de oculos"
        if area < regra["area_minima"]:
            return "capacete pequeno demais"
    elif area > regra["area_maxima"]:
        return "oculos grande demais"
    if altura > regra["altura_maxima"]:
        return "abaixo da cabeca"
    return None


def motivo_de_recusa(d: Deteccao, pessoas: list, filtros: dict, tamanho: tuple) -> str | None:
    """Por que a caixa de CAPACETE/OCULOS nao e plausivel (None = plausivel). tamanho = (altura, largura)."""
    regra = filtros[d.classe.lower()]
    proporcao = _proporcao(d.caixa)
    if not regra["proporcao_minima"] <= proporcao <= regra["proporcao_maxima"]:
        return f"proporcao {proporcao:.1f} fora do esperado"
    if not pessoas:  # sem pessoa nao da para julgar posicao: so o tamanho no quadro
        area = _area(d.caixa) / max(1, tamanho[0] * tamanho[1])
        if d.classe == CAPACETE and area < regra["area_minima_quadro"]:
            return "capacete pequeno demais"
        if d.classe == OCULOS and area > regra["area_maxima_quadro"]:
            return "oculos grande demais"
        return None
    perto = _pessoas_perto(d.caixa, pessoas)
    if not perto:
        return "fora da cabeca de qualquer pessoa"
    motivos = [_motivo_na_pessoa(d, p, filtros) for p in perto]
    return None if None in motivos else motivos[0]


def filtrar(deteccoes: list[Deteccao], config: dict, tamanho: tuple) -> tuple[list, list]:
    """Separa em (aceitas, recusadas). Cada recusada e um par (Deteccao, motivo)."""
    filtros = config.get("filtros") or PADRAO_FILTROS
    aceitas, recusadas, candidatas = [], [], []
    for d in deteccoes:
        if d.classe == CLASSE_PESSOA:
            aceitas.append(d)
        elif d.confianca < limiar(d.classe, config):
            recusadas.append((d, f"confianca abaixo de {limiar(d.classe, config):.0%}"))
        else:
            candidatas.append(d)
    if not filtros["ligado"]:
        return aceitas + candidatas, recusadas
    pessoas = [d for d in aceitas if d.classe == CLASSE_PESSOA]
    # os oculos primeiro: um capacete que e quase a mesma caixa de um oculos aceito e recusado
    candidatas.sort(key=lambda d: d.classe != OCULOS)
    oculos = []
    for d in candidatas:
        motivo = motivo_de_recusa(d, pessoas, filtros, tamanho) if d.classe in (CAPACETE, OCULOS) else None
        if motivo is None and d.classe == CAPACETE:
            perfil = filtros["perfil_oculos"]
            if any(sobreposicao(d.caixa, o.caixa) >= perfil["sobreposicao"] for o in oculos):
                motivo = "mesma caixa de um oculos"
        if motivo:
            recusadas.append((d, motivo))
            continue
        aceitas.append(d)
        if d.classe == OCULOS:
            oculos.append(d)
    return aceitas, recusadas
