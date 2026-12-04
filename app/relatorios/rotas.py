"""Relatorios em PDF: baixar e enviar por e-mail (envio SIMULADO).

Camada MVC: Controller (rotas).
"""

from flask import Blueprint, Response, jsonify, request
from flask_jwt_extended import get_jwt

from app.auditoria import registrar_acao
from app.autenticacao.decoradores import TODOS_OS_PERFIS, perfil_requerido
from app.contexto import contexto_usuario
from app.relatorios.ia import gerar_analise
from app.relatorios.pdf import gerar_pdf
from app.relatorios.servico import (
    ErroRelatorio,
    coletar_dados,
    montar_dados_ia,
    nome_do_arquivo,
    validar_destinatario,
    validar_pedido,
)
from src.database import abrir_sessao

relatorios_bp = Blueprint("relatorios", __name__, url_prefix="/relatorios")


def _erro_json(mensagem: str, campo: str = "", status: int = 400):
    return jsonify({"ok": False, "mensagem": mensagem, "campo": campo}), status


def _validar_pedido(cargo: str):
    """
    Confere o formulario do relatorio (tipo, periodo, observacoes) para o cargo logado.
    Devolve (pedido, None) se estiver tudo certo, ou (None, resposta JSON de erro).
    Tipo que o cargo nao pode gerar responde 403.
    """
    try:
        return validar_pedido(request.form, cargo), None
    except ErroRelatorio as e:
        return None, _erro_json(str(e), e.campo)
    except PermissionError as e:
        return None, _erro_json(str(e), "tipo", 403)


def _descricao(pedido) -> str:
    texto = f"{pedido.tipo} de {pedido.inicio.isoformat()} a {pedido.fim.isoformat()}"
    if pedido.incluir_simulacoes:
        texto += " (com simulações)"
    # quem gerou fica no proprio log (usuario); aqui vai com qual provedor a analise foi feita
    return f"{texto}; análise: {pedido.provedor_ia}" if pedido.provedor_ia else texto


@relatorios_bp.route("/analise", methods=["POST"])
@perfil_requerido(*TODOS_OS_PERFIS)
def analisar():
    """
    Gera a analise do relatorio (IA ou, se falhar, resumo automatico) e devolve o texto para
    a pessoa revisar antes do PDF. A IA recebe so dados agregados (ver servico.montar_dados_ia).
    """
    cargo = get_jwt().get("cargo", "")
    pedido, erro = _validar_pedido(cargo)
    if erro:
        return erro

    sessao = abrir_sessao()
    try:
        dados = montar_dados_ia(sessao, pedido, cargo)
    finally:
        sessao.close()

    resultado = gerar_analise(dados)
    motivo = f" ({resultado.aviso})" if resultado.aviso else ""
    registrar_acao(
        "RELATORIO_ANALISE_IA",
        f"{_descricao(pedido)}; provedor: {resultado.provedor}{motivo}",
        tabela="Relatorio",
    )
    return jsonify(
        {
            "ok": True,
            "texto": resultado.texto,
            "provedor": resultado.provedor,
            "usou_ia": resultado.usou_ia,
            "aviso": resultado.aviso,
        }
    )


@relatorios_bp.route("/pdf", methods=["POST"])
@perfil_requerido(*TODOS_OS_PERFIS)
def baixar():
    """Gera o PDF no servidor e devolve como application/pdf."""
    cargo = get_jwt().get("cargo", "")
    pedido, erro = _validar_pedido(cargo)
    if erro:
        return erro

    ctx = contexto_usuario()
    sessao = abrir_sessao()
    try:
        dados = coletar_dados(sessao, pedido)
        registrar_acao("RELATORIO_GERADO", _descricao(pedido), tabela="Relatorio")
    finally:
        sessao.close()

    conteudo = gerar_pdf(dados, pedido, gerado_por=ctx["usuario_nome"], cargo=cargo)
    resposta = Response(conteudo, mimetype="application/pdf")
    resposta.headers["Content-Disposition"] = f'attachment; filename="{nome_do_arquivo(pedido)}"'
    resposta.headers["Cache-Control"] = "no-store"
    return resposta


@relatorios_bp.route("/email", methods=["POST"])
@perfil_requerido(*TODOS_OS_PERFIS)
def enviar_por_email():
    """
    ENVIO SIMULADO: valida o pedido e o destinatario, gera o relatorio e registra a acao nos
    logs, mas NAO envia e-mail de verdade. O envio real (SMTP ou servico de e-mail) e a
    proxima etapa: troque o bloco marcado abaixo por uma chamada ao servico de envio,
    anexando `conteudo` (o PDF) a mensagem.
    """
    cargo = get_jwt().get("cargo", "")
    pedido, erro = _validar_pedido(cargo)
    if erro:
        return erro
    try:
        destinatario = validar_destinatario(request.form.get("destinatario"))
    except ErroRelatorio as e:
        return _erro_json(str(e), e.campo)

    ctx = contexto_usuario()
    sessao = abrir_sessao()
    try:
        dados = coletar_dados(sessao, pedido)
        conteudo = gerar_pdf(dados, pedido, gerado_por=ctx["usuario_nome"], cargo=cargo)

        # --- SIMULACAO: aqui entraria o envio real (proxima etapa) ---
        # enviar_email(destinatario, assunto=dados["titulo"], anexo=conteudo)
        _ = conteudo
        # -------------------------------------------------------------

        registrar_acao(
            "RELATORIO_EMAIL_SIMULADO", f"{_descricao(pedido)} para {destinatario} (simulado)", tabela="Relatorio"
        )
    finally:
        sessao.close()

    return jsonify(
        {
            "ok": True,
            "simulado": True,
            "mensagem": f"Relatório enviado para {destinatario}",
        }
    )
