"""
Gera guia-atalaia/dados/mapa.js: a lista de pastas e arquivos do projeto.

Uso (na pasta do projeto):  python guia-atalaia/gerar_mapa.py

So le os NOMES dos arquivos (nunca o conteudo) e so escreve dentro de guia-atalaia/.
As explicacoes ficam em dados/conteudo.js, que este script nao altera.
"""
import fnmatch
import json
import os

PASTA_DO_GUIA = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(PASTA_DO_GUIA)
SAIDA = os.path.join(PASTA_DO_GUIA, "dados", "mapa.js")

# Pastas que nao entram no mapa (ambiente, cache, dados de treino, fotos enviadas e o proprio guia)
PASTAS_IGNORADAS = {
    ".git", ".venv", "venv", "env", "__pycache__", ".pytest_cache", ".vscode", ".idea", ".claude",
    "node_modules", "dataset", "datasets", "dataset_coleta", "diagnostico", "uploads", "weights",
    "recordings", "captures", "referencias-guia", os.path.basename(PASTA_DO_GUIA),
}

# Arquivos que nao entram no mapa (segredos, pesos de modelo, videos, bancos e sobras do sistema)
ARQUIVOS_IGNORADOS = (
    ".env", ".env.*", "*.pem", "*.key", "*.pt", "*.h5", "*.onnx", "*.pb", "*.weights",
    "*.mp4", "*.avi", "*.mkv", "*.pyc", "*.db", "*.sqlite", "*.log", "*.cache",
    ".DS_Store", "Thumbs.db", "desktop.ini",
)
LIBERADOS = (".env.example",)   # modelo sem segredos: aparece no mapa


def arquivo_ignorado(nome: str) -> bool:
    if nome in LIBERADOS:
        return False
    return any(fnmatch.fnmatch(nome.lower(), padrao.lower()) for padrao in ARQUIVOS_IGNORADOS)


def listar() -> list[dict]:
    itens = []
    for atual, pastas, arquivos in os.walk(RAIZ):
        pastas[:] = sorted(p for p in pastas if p not in PASTAS_IGNORADAS)
        relativo = os.path.relpath(atual, RAIZ).replace(os.sep, "/")
        prefixo = "" if relativo == "." else relativo + "/"
        itens += [{"caminho": prefixo + p + "/", "pasta": True} for p in pastas]
        itens += [{"caminho": prefixo + a, "pasta": False} for a in sorted(arquivos) if not arquivo_ignorado(a)]
    return sorted(itens, key=lambda item: item["caminho"].lower())


def principal():
    itens = listar()
    os.makedirs(os.path.dirname(SAIDA), exist_ok=True)
    linhas = ",\n".join("  " + json.dumps(item, ensure_ascii=False) for item in itens)
    with open(SAIDA, "w", encoding="utf-8", newline="\n") as arquivo:
        arquivo.write("// Gerado por gerar_mapa.py. Nao edite: rode o script de novo.\n")
        arquivo.write("window.MAPA = [\n" + linhas + "\n];\n")
    total_pastas = sum(item["pasta"] for item in itens)
    print(f"Mapa gerado: {total_pastas} pastas e {len(itens) - total_pastas} arquivos em {SAIDA}")


if __name__ == "__main__":
    principal()
