"""
Conexao com o banco (SQLAlchemy): Base dos models, engine, sessoes e as colunas novas que bancos
antigos ganham sozinhos ao iniciar.

Camada MVC: Model (conexao com o banco).
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


# Base compartilhada por todos os models — todos precisam importar daqui
class Base(DeclarativeBase):
    """Classe mae de todos os models (cada subclasse vira uma tabela)."""

    pass


_engine = None
_SessaoLocal = None


def inicializar_banco(url_banco: str):
    """Cria o engine e a fabrica de sessoes. Deve ser chamado uma vez ao iniciar o app."""
    global _engine, _SessaoLocal
    _engine = create_engine(url_banco, pool_pre_ping=True)
    _SessaoLocal = sessionmaker(bind=_engine, autocommit=False, autoflush=False)


def obter_engine():
    """Devolve o engine do banco (erro se inicializar_banco ainda nao foi chamado)."""
    if _engine is None:
        raise RuntimeError("Banco nao inicializado. Chame inicializar_banco() primeiro.")
    return _engine


def abrir_sessao():
    """Retorna uma sessao SQLAlchemy. Lembre de fechar com sessao.close()."""
    if _SessaoLocal is None:
        raise RuntimeError("Banco nao inicializado. Chame inicializar_banco() primeiro.")
    return _SessaoLocal()


# Colunas adicionadas depois da primeira versao do banco: (tabela, coluna, definicao SQL)
_COLUNAS_NOVAS = [
    ("Usuarios", "foto_perfil", "VARCHAR(100) NULL"),
    ("Usuarios", "troca_senha_obrigatoria", "BOOLEAN NOT NULL DEFAULT 0"),
    ("Usuarios", "versao_sessao", "INTEGER NOT NULL DEFAULT 0"),
    ("Camera", "descricao_status", "VARCHAR(500) NULL"),
    ("Camera", "status_desde", "DATETIME NULL"),
    ("Incidente", "simulado", "BOOLEAN NOT NULL DEFAULT 0"),
    ("Incidente", "gravidade_informada", "VARCHAR(10) NULL"),
]

# Valores de ENUM do MySQL acrescentados depois: (tabela, coluna, lista completa de valores)
_ENUMS_NOVOS = [
    ("Camera", "status", ["ativa", "inativa", "manutenção", "defeito"]),
]


# Colunas que ficaram pequenas e foram alargadas: (tabela, coluna, tamanho novo, definicao SQL completa)
_COLUNAS_ALARGADAS = [
    ("Setor", "nome_setor", 60, "VARCHAR(60) NOT NULL"),
]


def garantir_colunas_novas():
    """
    Adiciona ao banco ja existente as colunas criadas depois da primeira versao.
    Idempotente: se a coluna ja existe (ou a tabela ainda nao existe), nao faz nada.
    O create_all() do SQLAlchemy cria tabelas novas, mas nao altera tabelas existentes.
    """
    from sqlalchemy import inspect, text

    from src.models import ConfiguracaoSistema, EventoSeguranca, HistoricoConta, InscricaoPush, VerificacaoEpi

    engine = obter_engine()
    # tabelas criadas depois da primeira versao
    for modelo in (VerificacaoEpi, InscricaoPush, EventoSeguranca, HistoricoConta, ConfiguracaoSistema):
        modelo.__table__.create(bind=engine, checkfirst=True)
    inspetor = inspect(engine)
    for tabela, coluna, definicao in _COLUNAS_NOVAS:
        nome_real = next((t for t in inspetor.get_table_names() if t.lower() == tabela.lower()), None)
        if nome_real is None:
            continue
        existentes = {c["name"].lower() for c in inspetor.get_columns(nome_real)}
        if coluna.lower() in existentes:
            continue
        with engine.begin() as conexao:
            conexao.execute(text(f"ALTER TABLE {nome_real} ADD COLUMN {coluna} {definicao}"))
    _garantir_enums_novos(engine)
    _garantir_colunas_alargadas(engine)


def _garantir_colunas_alargadas(engine):
    """MySQL: alarga colunas VARCHAR que ficaram curtas (ex.: nome do setor, 50 -> 60). No SQLite o tamanho nao vale."""
    if engine.dialect.name != "mysql":
        return
    from sqlalchemy import inspect, text

    inspetor = inspect(engine)
    for tabela, coluna, tamanho, definicao in _COLUNAS_ALARGADAS:
        nome_real = next((t for t in inspetor.get_table_names() if t.lower() == tabela.lower()), None)
        if nome_real is None:
            continue
        info = next((c for c in inspetor.get_columns(nome_real) if c["name"].lower() == coluna.lower()), None)
        if info is None or (getattr(info["type"], "length", None) or 0) >= tamanho:
            continue
        with engine.begin() as conexao:
            conexao.execute(text(f"ALTER TABLE {nome_real} MODIFY COLUMN {coluna} {definicao}"))


def _garantir_enums_novos(engine):
    """MySQL: acrescenta valores novos aos ENUMs (ex.: camera 'defeito'). No SQLite o enum e texto livre."""
    if engine.dialect.name != "mysql":
        return
    from sqlalchemy import inspect, text

    inspetor = inspect(engine)
    for tabela, coluna, valores in _ENUMS_NOVOS:
        nome_real = next((t for t in inspetor.get_table_names() if t.lower() == tabela.lower()), None)
        if nome_real is None:
            continue
        info = next((c for c in inspetor.get_columns(nome_real) if c["name"].lower() == coluna.lower()), None)
        atuais = set(getattr(info["type"], "enums", []) or []) if info else set()
        if info is None or set(valores) <= atuais:
            continue
        lista = ", ".join("'" + v.replace("'", "''") + "'" for v in valores)
        with engine.begin() as conexao:
            conexao.execute(text(f"ALTER TABLE {nome_real} MODIFY COLUMN {coluna} ENUM({lista}) NOT NULL"))
