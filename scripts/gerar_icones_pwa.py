"""
Gera os icones do app instalavel (PWA) a partir do desenho de static/img/logo-atalaia.svg.

Uso:  python scripts/gerar_icones_pwa.py
Saida em static/img/pwa/: icone-192.png, icone-512.png, icone-maskable-512.png, apple-touch-icon.png

Ferramenta de linha de comando, fora do MVC.
"""

import os

from PIL import Image, ImageDraw

DESTAQUE = (59, 180, 214, 255)  # #3bb4d6
ESCURO = (16, 23, 43, 255)  # #10172b
PASTA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "img", "pwa")
AMOSTRAS = 4  # desenha em tamanho maior e reduz, para as bordas ficarem suaves


def _bezier(p0, p1, p2, p3, passos=24):
    pontos = []
    for i in range(passos + 1):
        t = i / passos
        u = 1 - t
        pontos.append(
            (
                u**3 * p0[0] + 3 * u**2 * t * p1[0] + 3 * u * t**2 * p2[0] + t**3 * p3[0],
                u**3 * p0[1] + 3 * u**2 * t * p1[1] + 3 * u * t**2 * p2[1] + t**3 * p3[1],
            )
        )
    return pontos


# Escudo e "visto" do logo (grade 24x24): M12 3 L19 6 V11 C19 16 16 19 12 21 C8 19 5 16 5 11 V6 Z
ESCUDO = (
    [(12, 3), (19, 6), (19, 11)]
    + _bezier((19, 11), (19, 16), (16, 19), (12, 21))[1:]
    + _bezier((12, 21), (8, 19), (5, 16), (5, 11))[1:]
    + [(5, 6)]
)
VISTO = [(9, 12), (11, 14), (15, 10)]


def desenhar(tamanho, cantos_arredondados, escala_logo):
    """Icone quadrado. escala_logo = quanto da largura o escudo ocupa (0..1)."""
    t = tamanho * AMOSTRAS
    img = Image.new("RGBA", (t, t), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if cantos_arredondados:
        d.rounded_rectangle((0, 0, t - 1, t - 1), radius=int(t * 20 / 96), fill=DESTAQUE)
    else:
        d.rectangle((0, 0, t, t), fill=DESTAQUE)

    # O escudo ocupa de x=5..19 e y=3..21 na grade; centraliza e escala
    lado = t * escala_logo / 18  # pixels por unidade da grade (18 = altura do escudo)
    desloc_x = t / 2 - 12 * lado
    desloc_y = t / 2 - 12 * lado

    def mapear(pontos):
        return [(desloc_x + x * lado, desloc_y + y * lado) for x, y in pontos]

    espessura = max(2, int(2 * lado))
    contorno = mapear(ESCUDO + [ESCUDO[0]])
    d.line(contorno, fill=ESCURO, width=espessura, joint="curve")
    for x, y in contorno:  # pontas arredondadas
        d.ellipse((x - espessura / 2, y - espessura / 2, x + espessura / 2, y + espessura / 2), fill=ESCURO)
    visto = mapear(VISTO)
    d.line(visto, fill=ESCURO, width=espessura, joint="curve")
    for x, y in visto:
        d.ellipse((x - espessura / 2, y - espessura / 2, x + espessura / 2, y + espessura / 2), fill=ESCURO)
    return img.resize((tamanho, tamanho), Image.LANCZOS)


def main():
    os.makedirs(PASTA, exist_ok=True)
    # "any": cantos arredondados como no logo. Maskable: fundo cheio e logo dentro da zona segura (60%).
    # iPhone: fundo cheio sem transparencia (o iOS arredonda sozinho).
    icones = {
        "icone-192.png": (192, True, 0.62),
        "icone-512.png": (512, True, 0.62),
        "icone-maskable-512.png": (512, False, 0.52),
        "apple-touch-icon.png": (180, False, 0.62),
    }
    for nome, (tamanho, arredondado, escala) in icones.items():
        desenhar(tamanho, arredondado, escala).save(os.path.join(PASTA, nome), optimize=True)
        print("gerado", nome)


if __name__ == "__main__":
    main()
