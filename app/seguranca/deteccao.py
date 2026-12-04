"""
Deteccao de padroes de SQL injection e XSS em parametros e formularios.

So DETECTA e registra (app/seguranca/eventos.py). A protecao continua a de sempre:
o SQLAlchemy usa parametros (nada vira SQL) e o Jinja escapa tudo o que vai para a tela.

Camada MVC: Controller (seguranca e acesso das rotas).
"""

import html
import re
from urllib.parse import unquote_plus

TAMANHO_TRECHO = 200

# Campos que nunca sao lidos nem copiados para o log (senhas e tokens)
_CAMPOS_SENSIVEIS = ("senha", "password", "csrf", "token", "secret", "chave", "auth")

_SQLI = [
    r"\bunion\b(\s+all)?\s+select\b",
    r"'\s*(or|and)\s+['\"\w]+\s*(=|like|<|>)",  # ' or '1'='1   ' and 1=1
    r"\b(or|and)\s+\d+\s*=\s*\d+",  # or 1=1
    r"'\s*(--|#|/\*)",  # ' --   '#   '/*
    r";\s*(drop|delete|insert|update|alter|truncate|create|exec|shutdown)\b",
    r"\b(drop|truncate)\s+table\b",
    r"\bselect\b[^\n]{0,80}\bfrom\b",
    r"\binsert\s+into\b",
    r"\bdelete\s+from\b",
    r"\b(sleep|benchmark|pg_sleep)\s*\(",
    r"\bwaitfor\s+delay\b",
    r"\binformation_schema\b",
    r"\bxp_cmdshell\b",
    r"\b(load_file|into\s+outfile)\b",
]
_XSS = [
    r"<\s*/?\s*script\b",
    r"<\s*(iframe|object|embed|svg|img|body|style|link|meta|base|form|math|video|audio)\b[^>]*",
    r"\bon(error|load|click|mouseover|mouseenter|focus|blur|submit|change|input|keydown|keyup|toggle|begin|animationstart|pointerover)\s*=",
    r"(java|vb)script\s*:",
    r"data\s*:\s*text/html",
    r"document\s*\.\s*(cookie|domain|write)",
    r"\b(alert|prompt|confirm|eval)\s*\(",
    r"expression\s*\(",
    r"\bsrcdoc\s*=",
]
_RE_SQLI = re.compile("|".join(f"(?:{p})" for p in _SQLI), re.IGNORECASE)
_RE_XSS = re.compile("|".join(f"(?:{p})" for p in _XSS), re.IGNORECASE)

# Coisas que parecem token/segredo dentro de um valor: nunca vao para o log
_RE_JWT = re.compile(r"eyJ[\w-]{5,}\.[\w-]{5,}\.[\w-]*")
_RE_BEARER = re.compile(r"(bearer|token|senha|password|pwd|secret)\s*[:=]\s*\S+", re.IGNORECASE)


def campo_sensivel(nome: str) -> bool:
    nome = (nome or "").lower()
    return any(s in nome for s in _CAMPOS_SENSIVEIS)


def normalizar(valor: str) -> str:
    """Desfaz codificacoes comuns (%3C, &lt;, duplo encoding) para enxergar a carga real."""
    texto = str(valor)
    for _ in range(2):
        texto = unquote_plus(texto)
        texto = html.unescape(texto)
    texto = texto.replace("\x00", "")
    return " ".join(texto.split())


def classificar(valor: str) -> set[str]:
    """{'SQL_INJECTION', 'XSS'}, so um deles ou vazio."""
    if not valor or len(valor) < 4:
        return set()
    texto = normalizar(valor[:5000])
    tipos = set()
    if _RE_SQLI.search(texto):
        tipos.add("SQL_INJECTION")
    if _RE_XSS.search(texto):
        tipos.add("XSS")
    return tipos


def limpar_trecho(texto: str) -> str:
    """Tira tokens/senhas e corta em 200 caracteres. O texto e guardado CRU: quem escapa e a tela."""
    texto = _RE_JWT.sub("[token removido]", str(texto))
    texto = _RE_BEARER.sub(lambda m: m.group(1) + "=[removido]", texto)
    texto = texto.replace("\x00", "").replace("\r", " ").replace("\n", " ")
    return texto[:TAMANHO_TRECHO]


def inspecionar(args, form) -> dict[str, str]:
    """
    Olha query string e formulario. Devolve {tipo: trecho} com a primeira ocorrencia de cada tipo.
    Campos de senha/token sao pulados (nem lidos).
    """
    achados: dict[str, str] = {}
    for origem in (args, form):
        for nome, valor in origem.items(multi=True):
            if campo_sensivel(nome) or not isinstance(valor, str):
                continue
            for tipo in classificar(valor) | classificar(nome):
                achados.setdefault(tipo, limpar_trecho(f"{nome}={valor}"))
    return achados
