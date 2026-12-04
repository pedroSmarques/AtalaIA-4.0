"""PDF curto (uma pagina) com o problema de uma camera, para o tecnico comunicar o responsavel.

Camada MVC: Controller (servico com as regras usadas pelas rotas).
"""

from datetime import datetime

from fpdf import FPDF

AZUL = (14, 20, 38)
CINZA = (90, 98, 115)


def _latin1(texto) -> str:
    """As fontes padrao do PDF so tem latin-1: troca o que nao cabe (travessao, aspas curvas...)."""
    texto = str(texto if texto is not None else "-")
    for de, para in (("—", "-"), ("–", "-"), ("“", '"'), ("”", '"'), ("‘", "'"), ("’", "'"), ("·", "-")):
        texto = texto.replace(de, para)
    return texto.encode("latin-1", "replace").decode("latin-1")


def gerar_pdf_comunicado(dados: dict) -> bytes:
    """
    dados: codigo, setor, status, descricao, desde, conexao, fps, ultimo_quadro,
           tecnico, destinatario, cargo_destinatario, gerado_em
    """
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(True, margin=18)
    pdf.add_page()
    pdf.set_title(_latin1(f"Comunicado - camera {dados.get('codigo')}"))
    pdf.set_author("ATALAIA 4.0")

    pdf.set_fill_color(*AZUL)
    pdf.rect(0, 0, 210, 28, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_xy(15, 8)
    pdf.cell(0, 8, _latin1("ATALAIA 4.0 - Comunicado de problema em câmera"))
    pdf.set_font("Helvetica", "", 9)
    pdf.set_xy(15, 17)
    gerado = dados.get("gerado_em") or datetime.now()
    pdf.cell(0, 6, _latin1(f"Gerado em {gerado:%d/%m/%Y %H:%M} pelo Técnico de TI"))

    pdf.set_text_color(0, 0, 0)
    pdf.set_xy(15, 38)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(
        0,
        5,
        _latin1(
            f"Para: {dados.get('cargo_destinatario')} <{dados.get('destinatario')}>\n"
            f"De: {dados.get('tecnico')} (Técnico de TI)"
        ),
    )
    pdf.ln(4)

    linhas = [
        ("Câmera", dados.get("codigo")),
        ("Setor", dados.get("setor")),
        ("Situação cadastrada", dados.get("status")),
        ("Desde", dados.get("desde")),
        ("Conexão agora", dados.get("conexao")),
        ("FPS medido", dados.get("fps")),
        ("Último quadro recebido", dados.get("ultimo_quadro")),
    ]
    for rotulo, valor in linhas:
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(*CINZA)
        pdf.cell(55, 7, _latin1(rotulo))
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(0, 0, 0)
        pdf.cell(0, 7, _latin1(valor), new_x="LMARGIN", new_y="NEXT")

    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, _latin1("Descrição do problema"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5, _latin1(dados.get("descricao") or "Sem descrição informada."))

    pdf.ln(6)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(*CINZA)
    pdf.multi_cell(
        0,
        4,
        _latin1(
            "Documento gerado automaticamente pelo ATALAIA. Não contém imagens nem dados de pessoas; "
            "trata apenas do equipamento."
        ),
    )
    return bytes(pdf.output())
