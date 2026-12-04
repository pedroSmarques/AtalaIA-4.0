"""
Models: reune as classes das tabelas para importar de um lugar so (from src.models import Usuario).

Camada MVC: Model (tabela do banco).
"""

from .associacoes import setor_usuario
from .camera import Camera, StatusCameraEnum
from .configuracao import ConfiguracaoSistema
from .evento_seguranca import EventoSeguranca, GravidadeEventoEnum
from .historico_conta import HistoricoConta
from .incidente import Incidente, StatusAtendimentoEnum
from .inscricao_push import InscricaoPush
from .log import Log
from .notificacao_push import NotificacaoPush, StatusEnvioEnum
from .setor import NivelRiscoEnum, Setor
from .tipo_infracao import GravidadeEnum, TipoInfracao
from .usuario import CargoEnum, StatusContaEnum, Usuario
from .verificacao_epi import VerificacaoEpi
