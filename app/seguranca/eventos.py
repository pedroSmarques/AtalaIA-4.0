"""
Registro dos eventos de seguranca (tabela EventoSeguranca) e alerta ao tecnico.

    from app.seguranca.eventos import registrar_evento
    registrar_evento("CSRF_INVALIDO")                       # usa IP, rota e usuario da requisicao atual
    registrar_evento("UPLOAD_RECUSADO", trecho="foto.jpg: arquivo nao e imagem")

Registrar nunca derruba a requisicao: qualquer falha aqui so vai para o log do servidor.
Quando o mesmo IP passa de N eventos em 5 minutos (N configuravel na tela do tecnico),
os tecnicos recebem uma notificacao push (no maximo uma por IP a cada 5 minutos).

Camada MVC: Controller (seguranca e acesso das rotas).
"""

import logging
import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta

from flask import has_request_context, request

from app.seguranca.deteccao import limpar_trecho
from src.dao.configuracao_dao import ConfiguracaoDAO
from src.dao.evento_seguranca_dao import EventoSegurancaDAO
from src.database import abrir_sessao
from src.models import CargoEnum, GravidadeEventoEnum

log = logging.getLogger("atalaia.seguranca")

# tipo -> (gravidade, texto da tela)
TIPOS = {
    "SQL_INJECTION": (GravidadeEventoEnum.alta, "Padrão de SQL injection"),
    "XSS": (GravidadeEventoEnum.alta, "Padrão de XSS"),
    "RATE_LIMIT": (GravidadeEventoEnum.alta, "Limite de tentativas atingido"),
    "LOGIN_FALHO_REPETIDO": (GravidadeEventoEnum.media, "Login falho repetido"),
    "CSRF_INVALIDO": (GravidadeEventoEnum.media, "Token CSRF ausente ou inválido"),
    "JWT_INVALIDO": (GravidadeEventoEnum.media, "Token de sessão adulterado ou inválido"),
    "JWT_EXCESSO": (GravidadeEventoEnum.alta, "Tokens inválidos/expirados em excesso"),
    "SESSAO_REVOGADA": (GravidadeEventoEnum.media, "Sessão de conta desativada"),
    "ACESSO_NEGADO": (GravidadeEventoEnum.baixa, "Acesso negado (403)"),
    "UPLOAD_RECUSADO": (GravidadeEventoEnum.media, "Upload recusado"),
}

JANELA_IP = timedelta(minutes=5)  # janela do alerta "mesmo IP com muitos eventos"
ESPERA_ALERTA_IP = 300  # segundos entre dois alertas do mesmo IP
LOGIN_FALHO_A_PARTIR = 3  # registra "login falho repetido" a partir da 3a falha em 5 min
JWT_LIMITE = 5  # tokens rejeitados do mesmo IP em 5 min = "em excesso"
JWT_JANELA = 300

_ultimo_alerta: dict[str, float] = {}
_jwt_rejeitados: dict[str, deque] = defaultdict(deque)
_trava = threading.Lock()


def rotulo(tipo: str) -> str:
    return TIPOS.get(tipo, (None, tipo))[1]


def _ip() -> str:
    return (request.remote_addr or "desconhecido") if has_request_context() else "sistema"


def _id_usuario_da_requisicao() -> int | None:
    """Usuario do cookie de acesso, se houver (le sem exigir CSRF e aceitando token vencido)."""
    if not has_request_context():
        return None
    token = request.cookies.get("access_token_cookie")
    if not token:
        return None
    try:
        from flask_jwt_extended import decode_token

        return int(decode_token(token, allow_expired=True)["sub"])
    except Exception:
        return None


def registrar_evento(
    tipo: str, trecho: str | None = None, gravidade: GravidadeEventoEnum | None = None, id_usuario: int | None = None
) -> None:
    """
    Grava um evento de seguranca (IP, rota, usuario) e alerta o tecnico se o IP passar do limite.
    Nunca derruba a requisicao: falha no banco so vai para o log.
    """
    try:
        gravidade = gravidade or TIPOS.get(tipo, (GravidadeEventoEnum.media,))[0]
        ip = _ip()
        metodo = request.method if has_request_context() else None
        rota = request.path if has_request_context() else None
        if id_usuario is None:
            id_usuario = _id_usuario_da_requisicao()
        sessao = abrir_sessao()
        try:
            EventoSegurancaDAO(sessao).registrar(
                tipo,
                gravidade,
                ip,
                metodo=metodo,
                rota=rota,
                trecho=limpar_trecho(trecho) if trecho else None,
                id_usuario=id_usuario,
            )
            _conferir_alerta_ip(sessao, ip)
        finally:
            sessao.close()
        log.warning("evento de seguranca %s (%s) de %s em %s", tipo, gravidade.value, ip, rota)
    except Exception:
        log.exception("nao foi possivel registrar o evento de seguranca %s", tipo)


def _conferir_alerta_ip(sessao, ip: str) -> bool:
    """Push aos tecnicos se o IP passou de N eventos em 5 min. Devolve True se avisou agora."""
    if ip in ("sistema", "desconhecido"):
        return False
    limite = ConfiguracaoDAO(sessao).obter_int("alerta_ip_limite")
    total = EventoSegurancaDAO(sessao).contar_do_ip(ip, datetime.now() - JANELA_IP)
    if total <= limite:
        return False
    agora = time.monotonic()
    with _trava:
        anterior = _ultimo_alerta.get(ip)
        if anterior is not None and agora - anterior < ESPERA_ALERTA_IP:
            return False
        _ultimo_alerta[ip] = agora
    from app.manutencao.push_cargos import enviar_para_cargos

    enviar_para_cargos(
        [CargoEnum.Tecnico],
        {
            "titulo": "Alerta de segurança — ATALAIA",
            "corpo": f"O IP {ip} gerou {total} eventos de segurança em 5 min · {datetime.now():%H:%M}",
            "tag": f"seguranca-{ip}"[:60],
            "url": f"/tecnico/logs?ip={ip}",
        },
        topico=f"seg-{ip}".replace(".", "-").replace(":", "-"),
    )
    return True


def jwt_rejeitado(suspeito: bool, motivo: str = "") -> None:
    """
    Token de sessao recusado. `suspeito` (assinatura errada, token malformado) vira evento na hora;
    sessao vencida e normal, mas JWT_LIMITE recusas do mesmo IP em 5 min viram JWT_EXCESSO.
    """
    if not has_request_context():
        return
    if suspeito:
        registrar_evento("JWT_INVALIDO", trecho=motivo)
    ip = _ip()
    agora = time.monotonic()
    with _trava:
        fila = _jwt_rejeitados[ip]
        fila.append(agora)
        while fila and agora - fila[0] > JWT_JANELA:
            fila.popleft()
        excesso = len(fila) >= JWT_LIMITE
        if excesso:
            fila.clear()
    if excesso:
        registrar_evento("JWT_EXCESSO", trecho=f"{JWT_LIMITE} tokens recusados em 5 min ({motivo})")
