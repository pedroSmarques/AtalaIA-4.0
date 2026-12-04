"""
DAOs: uma classe por tabela com as consultas ao banco (criar, buscar, listar, atualizar).

Camada MVC: Model (DAO: consultas ao banco).
"""

from .camera_dao import CameraDAO
from .incidente_dao import IncidenteDAO
from .inscricao_push_dao import InscricaoPushDAO
from .log_dao import LogDAO
from .notificacao_push_dao import NotificacaoPushDAO
from .setor_dao import SetorDAO
from .tipo_infracao_dao import TipoInfracaoDAO
from .usuario_dao import UsuarioDAO
from .verificacao_epi_dao import VerificacaoEpiDAO
