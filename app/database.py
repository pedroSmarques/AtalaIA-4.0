"""
Atalho para src/database.py: alguns models importam a Base daqui; as duas apontam para a mesma Base.

Camada MVC: Model (conexao com o banco).
"""

from src.database import Base, abrir_sessao, inicializar_banco, obter_engine

__all__ = ["Base", "inicializar_banco", "abrir_sessao", "obter_engine"]
