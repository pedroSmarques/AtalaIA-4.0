"""
Cria um usuario com perfil Tecnico (exibido como "Tecnico de TI" nas telas).

Uso:
  python criar_usuario_tecnico.py
      pede nome, e-mail e CPF no terminal. Na senha, a digitacao fica INVISIVEL
      (e normal); pressione Enter sem digitar para gerar uma senha forte, que
      sera mostrada em destaque.

  Opcional, para nao digitar:  --nome "Fulano" --email fulano@x.com --cpf 123.456.789-09 [--gerar-senha]

Ferramenta de linha de comando, fora do MVC.
"""

import argparse
import getpass
import secrets
import string
import sys

import bcrypt
from dotenv import load_dotenv

load_dotenv()

from app.config import Config
from app.validacao import cpf_valido_formato, email_valido, erro_de_senha, limpar_texto
from src.database import Base, abrir_sessao, garantir_colunas_novas, inicializar_banco, obter_engine
from src.models import CargoEnum, StatusContaEnum, Usuario
from src.models import (  # noqa: F401  (registra as tabelas)
    Camera,
    Incidente,
    Log,
    NotificacaoPush,
    Setor,
    TipoInfracao,
)


def gerar_senha(tamanho: int = 16) -> str:
    letras = string.ascii_letters + string.digits + "!@#$%"
    while True:
        senha = "".join(secrets.choice(letras) for _ in range(tamanho))
        if any(c.islower() for c in senha) and any(c.isupper() for c in senha) and any(c.isdigit() for c in senha):
            return senha


def perguntar(rotulo: str, valor: str | None, validar, mensagem_erro: str) -> str:
    """Usa o valor ja informado (argumento) ou pergunta ate ficar valido."""
    while True:
        texto = limpar_texto(valor if valor is not None else input(f"{rotulo}: "))
        if validar(texto):
            return texto
        print(f"  {mensagem_erro}")
        if valor is not None:
            sys.exit(1)


def pedir_senha(forcar_geracao: bool) -> tuple[str, bool]:
    """Devolve (senha, foi_gerada)."""
    if forcar_geracao:
        return gerar_senha(), True
    print("\nA digitacao da senha fica INVISIVEL (e normal). Enter sem digitar = gerar uma senha forte.")
    while True:
        senha = getpass.getpass("Senha: ")
        if not senha:
            return gerar_senha(), True
        erro = erro_de_senha(senha)
        if erro:
            print(f"  {erro}")
            continue
        if getpass.getpass("Repita a senha: ") != senha:
            print("  As senhas nao conferem. Tente de novo.")
            continue
        return senha, False


def main():
    p = argparse.ArgumentParser(description="Cria um usuario Tecnico (Tecnico de TI).")
    p.add_argument("--nome")
    p.add_argument("--email")
    p.add_argument("--cpf")
    p.add_argument("--gerar-senha", action="store_true", help="gera a senha sem perguntar")
    args = p.parse_args()

    try:
        inicializar_banco(Config.DATABASE_URL)
        Base.metadata.create_all(bind=obter_engine())
        garantir_colunas_novas()
    except Exception as exc:
        print(f"[ERRO] Nao foi possivel conectar ao banco: {exc}")
        print("       No XAMPP, confira se o MySQL esta ligado (Start).")
        sys.exit(1)

    print("=== Novo usuario Tecnico de TI - ATALAIA 4.0 ===\n")
    nome = perguntar("Nome completo", args.nome, lambda t: 2 <= len(t) <= 100, "Informe um nome de 2 a 100 caracteres.")
    email = perguntar("E-mail", args.email, email_valido, "E-mail invalido.").lower()
    cpf = perguntar("CPF (000.000.000-00)", args.cpf, cpf_valido_formato, "Use o formato 000.000.000-00.")

    sessao = abrir_sessao()
    try:
        if sessao.query(Usuario).filter(Usuario.email == email).first():
            print(f"[ERRO] Ja existe um usuario com o e-mail {email}.")
            sys.exit(1)
        if sessao.query(Usuario).filter(Usuario.cpf == cpf).first():
            print(f"[ERRO] Ja existe um usuario com o CPF {cpf}.")
            sys.exit(1)

        senha, gerada = pedir_senha(args.gerar_senha)
        sessao.add(
            Usuario(
                cpf=cpf,
                nome=nome,
                email=email,
                senha_hash=bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt()).decode("utf-8"),
                cargo=CargoEnum.Tecnico,
                status_conta=StatusContaEnum.ativo,
            )
        )
        sessao.commit()
    finally:
        sessao.close()

    print()
    print("=" * 62)
    print(f"   Usuario criado: {nome} <{email}> - Tecnico de TI")
    if gerada:
        print()
        print(f"   >>>  SENHA GERADA:  {senha}  <<<")
        print("   Anote agora: ela nao sera mostrada de novo.")
    print("=" * 62)


if __name__ == "__main__":
    main()
