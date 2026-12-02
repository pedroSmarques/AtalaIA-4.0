"""Campo "setor" dos formularios: carga inicial, "Outro (digitar)", validacao e escape."""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.setores import SETORES_PADRAO, chave_do_nome, garantir_setores_padrao
from src.models import Setor


@pytest.fixture
def banco_vazio():
    """Banco proprio so com a tabela de setores (nao mexe nos setores dos outros testes)."""
    motor = create_engine("sqlite:///:memory:")
    Setor.__table__.create(bind=motor)
    sessao = sessionmaker(bind=motor)()
    yield sessao
    sessao.close()


def test_carga_inicial_cria_os_setores_padrao(banco_vazio):
    assert garantir_setores_padrao(banco_vazio) == len(SETORES_PADRAO) == 11
    nomes = {s.nome_setor for s in banco_vazio.query(Setor).all()}
    assert {"Produção", "Soldagem", "Área Externa", "Controle de Qualidade"} <= nomes
    assert all(s.nivel_risco is not None for s in banco_vazio.query(Setor).all())


def test_carga_inicial_nao_duplica_ao_rodar_de_novo(banco_vazio):
    garantir_setores_padrao(banco_vazio)
    assert garantir_setores_padrao(banco_vazio) == 0
    assert banco_vazio.query(Setor).count() == len(SETORES_PADRAO)


def test_carga_inicial_respeita_setor_ja_cadastrado_sem_acento_ou_maiuscula(banco_vazio):
    banco_vazio.add(Setor(nome_setor="PRODUCAO", nivel_risco=SETORES_PADRAO[0][1]))
    banco_vazio.commit()
    assert garantir_setores_padrao(banco_vazio) == len(SETORES_PADRAO) - 1
    assert banco_vazio.query(Setor).count() == len(SETORES_PADRAO)


def test_chave_do_nome_ignora_acento_maiuscula_e_espaco():
    assert chave_do_nome("  Pátio ") == chave_do_nome("PATIO") == chave_do_nome("pátio")
