"""
Regras do campo "setor" compartilhadas pelos formularios dos tres perfis:
carga inicial de setores, validacao do nome e leitura do campo (existente ou "Outro").

Camada MVC: Controller (servico com as regras usadas pelas rotas).
"""

import unicodedata

from app.validacao import limpar_texto
from src.models import CargoEnum, NivelRiscoEnum, Setor

NOME_MINIMO = 2
NOME_MAXIMO = 60
VALOR_OUTRO = "__outro__"  # valor do <option> "Outro (digitar)"; o texto vem em <campo>_novo
NIVEL_PADRAO_NOVO = NivelRiscoEnum.medio  # setor criado pelo "Outro" ate alguem ajustar em Setores

# Quem pode criar setor novo pelo "Outro (digitar)"
CARGOS_QUE_CRIAM = (CargoEnum.Gestor, CargoEnum.Tecnico)

# (nome, nivel de risco, descricao)
SETORES_PADRAO = [
    ("Produção", NivelRiscoEnum.alto, "Área principal de fabricação."),
    ("Linha de Montagem", NivelRiscoEnum.alto, "Montagem de peças e conjuntos."),
    ("Almoxarifado", NivelRiscoEnum.medio, "Estoque de materiais e peças."),
    ("Expedição", NivelRiscoEnum.medio, "Carga, descarga e saída de produtos."),
    ("Manutenção", NivelRiscoEnum.alto, "Oficina e reparo de máquinas."),
    ("Soldagem", NivelRiscoEnum.critico, "Solda, faíscas e risco de queimadura."),
    ("Pintura", NivelRiscoEnum.alto, "Tintas, solventes e cabines de pintura."),
    ("Usinagem", NivelRiscoEnum.alto, "Tornos, fresas e corte de metal."),
    ("Controle de Qualidade", NivelRiscoEnum.baixo, "Inspeção e testes dos produtos."),
    ("Pátio", NivelRiscoEnum.medio, "Circulação de veículos e empilhadeiras."),
    ("Área Externa", NivelRiscoEnum.baixo, "Entrada, estacionamento e áreas abertas."),
]


def chave_do_nome(nome: str) -> str:
    """Forma de comparar nomes: sem espacos sobrando, sem acento e sem diferenca de maiuscula."""
    sem_acento = unicodedata.normalize("NFKD", limpar_texto(nome)).encode("ascii", "ignore").decode("ascii")
    return sem_acento.casefold()


def validar_nome(texto: str | None) -> tuple[str, str | None]:
    """(nome limpo, erro). Texto sem espacos sobrando, de 2 a 60 caracteres."""
    nome = limpar_texto(texto)
    if not nome:
        return nome, "Informe o nome do setor."
    if len(nome) < NOME_MINIMO:
        return nome, f"O nome do setor precisa de pelo menos {NOME_MINIMO} caracteres."
    if len(nome) > NOME_MAXIMO:
        return nome, f"O nome do setor pode ter no máximo {NOME_MAXIMO} caracteres."
    return nome, None


def buscar_por_nome(sessao, nome: str, ignorar_id: int | None = None) -> Setor | None:
    """Setor com este nome (ignora maiusculas, minusculas e acentos), ou None."""
    chave = chave_do_nome(nome)
    for setor in sessao.query(Setor).all():
        if setor.id_setor != ignorar_id and chave_do_nome(setor.nome_setor) == chave:
            return setor
    return None


def nome_livre(sessao, texto: str | None, ignorar_id: int | None = None) -> tuple[str, str | None]:
    """Valida o nome e confere que nenhum outro setor ja usa. Devolve (nome limpo, erro)."""
    nome, erro = validar_nome(texto)
    if erro:
        return nome, erro
    if buscar_por_nome(sessao, nome, ignorar_id):
        return nome, "Já existe um setor com este nome."
    return nome, None


def criar_setor_novo(sessao, nome: str, cargo) -> tuple[Setor | None, str | None]:
    """Cria o setor digitado em "Outro". O supervisor so escolhe entre os existentes."""
    if cargo not in CARGOS_QUE_CRIAM:
        return None, "Seu perfil só pode escolher entre os setores já cadastrados."
    nome, erro = nome_livre(sessao, nome)
    if erro:
        return None, erro
    novo = Setor(nome_setor=nome, descricao=None, nivel_risco=NIVEL_PADRAO_NOVO)
    sessao.add(novo)
    sessao.flush()  # ja tem id, mas o commit fica com quem chamou (tudo grava junto ou nada)
    return novo, None


def ler_setor_do_form(sessao, form, cargo, campo: str = "setor", obrigatorio: bool = True):
    """
    Le o campo de setor (select + "Outro"). Devolve (id_setor | None, erro, criado).
    `criado` e o Setor novo, quando o formulario trouxe "Outro"; o chamador faz o commit.
    """
    valor = (form.get(campo) or "").strip()
    if valor == VALOR_OUTRO:
        novo, erro = criar_setor_novo(sessao, form.get(f"{campo}_novo"), cargo)
        return (novo.id_setor if novo else None), erro, novo
    if not valor:
        return None, ("Escolha o setor." if obrigatorio else None), None
    try:
        id_setor = int(valor)
    except ValueError:
        return None, "Escolha o setor.", None
    if sessao.get(Setor, id_setor) is None:
        return None, "O setor escolhido não existe.", None
    return id_setor, None, None


def ler_setores_do_form(sessao, form, cargo, campo: str = "setores"):
    """Varios setores (caixas de marcar + "Outro"). Devolve (ids, erro, criado)."""
    ids = []
    for valor in form.getlist(campo):
        try:
            id_setor = int(valor)
        except ValueError:
            continue
        if id_setor not in ids and sessao.get(Setor, id_setor) is not None:
            ids.append(id_setor)
    if form.get(f"{campo}_outro"):
        novo, erro = criar_setor_novo(sessao, form.get(f"{campo}_novo"), cargo)
        if erro:
            return ids, erro, None
        ids.append(novo.id_setor)
        return ids, None, novo
    return ids, None, None


def garantir_setores_padrao(sessao) -> int:
    """
    Carga inicial: cria os setores industriais comuns que ainda nao existem.
    Idempotente (rodar de novo nao duplica; ignora maiusculas e acentos). Devolve quantos criou.
    """
    existentes = {chave_do_nome(s.nome_setor) for s in sessao.query(Setor).all()}
    criados = 0
    for nome, nivel, descricao in SETORES_PADRAO:
        if chave_do_nome(nome) in existentes:
            continue
        sessao.add(Setor(nome_setor=nome, nivel_risco=nivel, descricao=descricao))
        existentes.add(chave_do_nome(nome))
        criados += 1
    if criados:
        sessao.commit()
    return criados


def semear_setores_padrao() -> int:
    """Roda a carga inicial pelo banco do app. Sem tabela/banco ainda: nao faz nada."""
    from sqlalchemy import inspect

    from src.database import abrir_sessao, obter_engine

    if not any(t.lower() == "setor" for t in inspect(obter_engine()).get_table_names()):
        return 0
    sessao = abrir_sessao()
    try:
        return garantir_setores_padrao(sessao)
    finally:
        sessao.close()
