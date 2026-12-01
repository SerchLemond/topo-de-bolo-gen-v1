#!/usr/bin/env python3
"""Cria temas de exemplo em `temas/` com formas genéricas (nenhum personagem ou marca protegidos).

Servem para testar o programa. Há de propósito formas difíceis para o contorno de corte:
pontas finas, buracos internos, partes separadas, poeira solta e sombra fraca.

Uso:  python tools/gerar_temas_exemplo.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

RAIZ = Path(__file__).resolve().parent.parent
SS = 3
LANCZOS = getattr(Image, "Resampling", Image).LANCZOS

CONTORNO = (40, 30, 60, 255)


# --- utilidades --------------------------------------------------------------
def tela(w, h):
    img = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def fim(img, w, h):
    return img.resize((w, h), LANCZOS)


def pts(lista, w, h):
    return [(x * w * SS, y * h * SS) for x, y in lista]


def poligono(d, lista, w, h, cor, borda=CONTORNO, esp=0.018):
    p = pts(lista, w, h)
    d.polygon(p, fill=cor)
    if borda:
        d.line(p + [p[0]], fill=borda, width=max(1, int(esp * min(w, h) * SS)), joint="curve")


def elipse(d, caixa, w, h, cor, borda=CONTORNO, esp=0.018):
    x0, y0, x1, y1 = caixa
    d.ellipse([x0 * w * SS, y0 * h * SS, x1 * w * SS, y1 * h * SS], fill=cor,
              outline=borda, width=max(1, int(esp * min(w, h) * SS)) if borda else 0)


def aro(d, caixa, w, h, cor, espessura):
    x0, y0, x1, y1 = caixa
    d.ellipse([x0 * w * SS, y0 * h * SS, x1 * w * SS, y1 * h * SS], outline=cor,
              width=int(espessura * min(w, h) * SS))


# --- formas --------------------------------------------------------------------
def estrela(w=600, h=600, cor=(255, 205, 40, 255), pontas=5, interno=0.2):
    img, d = tela(w, h)
    p = []
    for i in range(pontas * 2):
        ang = -math.pi / 2 + i * math.pi / pontas
        r = 0.48 if i % 2 == 0 else interno
        p.append((0.5 + r * math.cos(ang), 0.53 + r * math.sin(ang)))
    poligono(d, p, w, h, cor)
    return fim(img, w, h)


def coracao(w=600, h=560, cor=(230, 50, 90, 255)):
    img, d = tela(w, h)
    p = []
    for i in range(200):
        t = 2 * math.pi * i / 200
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        p.append((0.5 + x / 36, 0.46 - y / 34))
    poligono(d, p, w, h, cor)
    return fim(img, w, h)


def escudo(w=560, h=680, c1=(20, 120, 70, 255), c2=(255, 255, 255, 255)):
    img, d = tela(w, h)
    forma = [(0.08, 0.10), (0.5, 0.03), (0.92, 0.10), (0.92, 0.55), (0.5, 0.98), (0.08, 0.55)]
    mascara = Image.new("L", img.size, 0)
    ImageDraw.Draw(mascara).polygon(pts(forma, w, h), fill=255)
    listras = Image.new("RGBA", img.size, c1)
    dl = ImageDraw.Draw(listras)
    for i in range(1, 6, 2):
        dl.rectangle([i * w * SS / 6, 0, (i + 1) * w * SS / 6, h * SS], fill=c2)
    img.paste(listras, (0, 0), mascara)
    d.line(pts(forma, w, h) + [pts(forma, w, h)[0]], fill=CONTORNO, width=int(0.022 * w * SS), joint="curve")
    return fim(img, w, h)


def bola(w=600, h=600):
    img, d = tela(w, h)
    elipse(d, (0.04, 0.04, 0.96, 0.96), w, h, (255, 255, 255, 255), esp=0.022)
    pent = [(0.5 + 0.17 * math.cos(-math.pi / 2 + i * 2 * math.pi / 5),
             0.5 + 0.17 * math.sin(-math.pi / 2 + i * 2 * math.pi / 5)) for i in range(5)]
    poligono(d, pent, w, h, (40, 40, 50, 255), borda=None)
    for i in range(5):
        ang = -math.pi / 2 + i * 2 * math.pi / 5
        a = (0.5 + 0.17 * math.cos(ang), 0.5 + 0.17 * math.sin(ang))
        b = (0.5 + 0.34 * math.cos(ang), 0.5 + 0.34 * math.sin(ang))
        d.line(pts([a, b], w, h), fill=(40, 40, 50, 255), width=int(0.015 * w * SS))
        c = (0.5 + 0.40 * math.cos(ang), 0.5 + 0.40 * math.sin(ang))
        elipse(d, (c[0] - 0.07, c[1] - 0.07, c[0] + 0.07, c[1] + 0.07), w, h, (40, 40, 50, 255), borda=None)
    aro(d, (0.04, 0.04, 0.96, 0.96), w, h, CONTORNO, 0.022)
    return fim(img, w, h)


def coroa(w=640, h=520, cor=(255, 200, 40, 255)):
    img, d = tela(w, h)
    corpo = [(0.1, 0.9), (0.1, 0.3), (0.3, 0.55), (0.5, 0.15), (0.7, 0.55), (0.9, 0.3), (0.9, 0.9)]
    poligono(d, corpo, w, h, cor)
    for cx, cy in ((0.1, 0.27), (0.5, 0.11), (0.9, 0.27)):
        elipse(d, (cx - 0.05, cy - 0.06, cx + 0.05, cy + 0.06), w, h, (230, 50, 90, 255))
    for cx in (0.3, 0.5, 0.7):
        elipse(d, (cx - 0.04, 0.72, cx + 0.04, 0.82), w, h, (80, 160, 230, 255))
    return fim(img, w, h)


def raio(w=520, h=680, cor=(255, 220, 30, 255)):
    img, d = tela(w, h)
    poligono(d, [(0.58, 0.0), (0.12, 0.56), (0.45, 0.56), (0.28, 1.0), (0.88, 0.38), (0.55, 0.38), (0.80, 0.0)],
             w, h, cor)
    return fim(img, w, h)


def trofeu(w=640, h=760, cor=(235, 185, 40, 255)):
    img, d = tela(w, h)
    aro(d, (0.03, 0.14, 0.34, 0.46), w, h, cor, 0.05)       # alças: aros com buraco no meio
    aro(d, (0.66, 0.14, 0.97, 0.46), w, h, cor, 0.05)
    poligono(d, [(0.24, 0.06), (0.76, 0.06), (0.73, 0.42), (0.62, 0.62), (0.38, 0.62), (0.27, 0.42)], w, h, cor)
    poligono(d, [(0.44, 0.62), (0.56, 0.62), (0.56, 0.80), (0.44, 0.80)], w, h, cor)
    poligono(d, [(0.26, 0.80), (0.74, 0.80), (0.74, 0.94), (0.26, 0.94)], w, h, (150, 100, 30, 255))
    return fim(img, w, h)


def foguete(w=420, h=900):
    img, d = tela(w, h)
    poligono(d, [(0.22, 0.52), (0.0, 0.84), (0.24, 0.74)], w, h, (220, 60, 60, 255))
    poligono(d, [(0.78, 0.52), (1.0, 0.84), (0.76, 0.74)], w, h, (220, 60, 60, 255))
    poligono(d, [(0.32, 0.72), (0.5, 1.0), (0.68, 0.72)], w, h, (255, 150, 30, 255))
    poligono(d, [(0.5, 0.0), (0.78, 0.2), (0.78, 0.72), (0.22, 0.72), (0.22, 0.2)], w, h, (235, 235, 245, 255))
    elipse(d, (0.34, 0.26, 0.66, 0.42), w, h, (90, 170, 230, 255))
    return fim(img, w, h)


def lua(w=520, h=620, cor=(250, 225, 120, 255)):
    img = Image.new("L", (w * SS, h * SS), 0)
    d = ImageDraw.Draw(img)
    d.ellipse([0.08 * w * SS, 0.06 * h * SS, 0.92 * w * SS, 0.94 * h * SS], fill=255)
    d.ellipse([0.30 * w * SS, 0.02 * h * SS, 1.10 * w * SS, 0.86 * h * SS], fill=0)
    cheia = Image.new("RGBA", img.size, cor)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.paste(cheia, (0, 0), img)
    return fim(out, w, h)


def sol(w=700, h=700):
    img, d = tela(w, h)
    for i in range(14):                                  # raios finos e pontudos
        ang = i * 2 * math.pi / 14
        a1, a2 = ang - 0.09, ang + 0.09
        p = [(0.5 + 0.30 * math.cos(a1), 0.5 + 0.30 * math.sin(a1)),
             (0.5 + 0.49 * math.cos(ang), 0.5 + 0.49 * math.sin(ang)),
             (0.5 + 0.30 * math.cos(a2), 0.5 + 0.30 * math.sin(a2))]
        poligono(d, p, w, h, (255, 170, 30, 255), esp=0.012)
    elipse(d, (0.2, 0.2, 0.8, 0.8), w, h, (255, 215, 50, 255))
    return fim(img, w, h)


def flor(w=640, h=640):
    img, d = tela(w, h)
    for i in range(6):
        ang = i * math.pi / 3
        cx, cy = 0.5 + 0.26 * math.cos(ang), 0.5 + 0.26 * math.sin(ang)
        elipse(d, (cx - 0.17, cy - 0.17, cx + 0.17, cy + 0.17), w, h, (245, 120, 170, 255))
    elipse(d, (0.38, 0.38, 0.62, 0.62), w, h, (255, 210, 60, 255))
    return fim(img, w, h)


def folha(w=520, h=760, cor=(70, 170, 80, 255)):
    img, d = tela(w, h)
    esq = [(0.5 - 0.38 * math.sin(math.pi * t / 30), 0.04 + 0.86 * t / 30) for t in range(31)]
    dir_ = [(0.5 + 0.38 * math.sin(math.pi * t / 30), 0.04 + 0.86 * t / 30) for t in reversed(range(31))]
    poligono(d, esq + dir_, w, h, cor)
    poligono(d, [(0.485, 0.88), (0.515, 0.88), (0.515, 1.0), (0.485, 1.0)], w, h, (110, 75, 40, 255), esp=0.01)
    d.line(pts([(0.5, 0.1), (0.5, 0.9)], w, h), fill=(40, 110, 50, 255), width=int(0.015 * w * SS))
    return fim(img, w, h)


def pata(w=600, h=600, cor=(120, 80, 50, 255)):
    img, d = tela(w, h)
    elipse(d, (0.2, 0.5, 0.8, 0.94), w, h, cor)                 # almofada
    for caixa in ((0.02, 0.36, 0.24, 0.64), (0.22, 0.08, 0.44, 0.42),
                  (0.56, 0.08, 0.78, 0.42), (0.76, 0.36, 0.98, 0.64)):   # dedos separados da almofada
        elipse(d, caixa, w, h, cor)
    return fim(img, w, h)


def explosao(w=720, h=720, cor=(255, 225, 40, 255)):
    img, d = tela(w, h)
    p = []
    for i in range(32):
        ang = -math.pi / 2 + i * math.pi / 16
        r = 0.49 if i % 2 == 0 else 0.33
        p.append((0.5 + r * math.cos(ang), 0.5 + r * math.sin(ang)))
    poligono(d, p, w, h, (230, 60, 50, 255), esp=0.02)
    p2 = [(0.5 + 0.7 * (x - 0.5), 0.5 + 0.7 * (y - 0.5)) for x, y in p]
    poligono(d, p2, w, h, cor, borda=None)
    return fim(img, w, h)


def heroi(w=640, h=900):
    img, d = tela(w, h)
    poligono(d, [(0.38, 0.22), (0.62, 0.22), (0.92, 0.86), (0.08, 0.86)], w, h, (200, 40, 55, 255))   # capa
    poligono(d, [(0.62, 0.23), (0.99, 0.10), (1.0, 0.19), (0.60, 0.33)], w, h, (40, 90, 200, 255))      # braços finos
    poligono(d, [(0.38, 0.23), (0.01, 0.10), (0.0, 0.19), (0.40, 0.33)], w, h, (40, 90, 200, 255))
    poligono(d, [(0.40, 0.56), (0.28, 0.99), (0.40, 0.99), (0.52, 0.60)], w, h, (30, 60, 150, 255))     # pernas
    poligono(d, [(0.60, 0.56), (0.72, 0.99), (0.60, 0.99), (0.48, 0.60)], w, h, (30, 60, 150, 255))
    poligono(d, [(0.37, 0.21), (0.63, 0.21), (0.59, 0.60), (0.41, 0.60)], w, h, (40, 90, 200, 255))     # tronco
    elipse(d, (0.41, 0.01, 0.59, 0.2), w, h, (250, 210, 170, 255))                                        # cabeça
    elipse(d, (0.44, 0.31, 0.56, 0.41), w, h, (255, 220, 40, 255))                                         # emblema
    return fim(img, w, h)


def planeta(w=820, h=560):
    img, d = tela(w, h)
    elipse(d, (0.25, 0.1, 0.75, 0.9), w, h, (90, 150, 220, 255))
    d.ellipse([0.02 * w * SS, 0.36 * h * SS, 0.98 * w * SS, 0.64 * h * SS], outline=(250, 210, 120, 255),
              width=int(0.03 * h * SS))
    return fim(img, w, h)


def com_sombra(img, deslocamento=0.02, raio=0.015):
    """Acrescenta uma sombra bem fraca (alfa < limiar): o programa deve ignorá-la."""
    w, h = img.size
    sombra = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sombra.putalpha(img.getchannel("A").point(lambda v: 18 if v > 0 else 0))
    sombra = sombra.filter(ImageFilter.GaussianBlur(raio * w))
    base = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    base.alpha_composite(sombra, (int(deslocamento * w), int(deslocamento * h)))
    base.alpha_composite(img)
    return base


def com_poeira(img):
    """Acrescenta pontinhos soltos nos cantos: o programa deve tratá-los como poeira."""
    out = img.copy()
    d = ImageDraw.Draw(out)
    w, h = img.size
    d.ellipse([2, 2, 9, 9], fill=(60, 60, 60, 255))
    d.ellipse([w - 10, h - 10, w - 3, h - 3], fill=(60, 60, 60, 255))
    return out


# --- temas ---------------------------------------------------------------------
def salvar(pasta: Path, nome: str, img: Image.Image):
    pasta.mkdir(parents=True, exist_ok=True)
    img.save(pasta / nome)


def main() -> None:
    base = RAIZ / "temas"

    t = base / "01 - Futebol (exemplo)"
    salvar(t, "grande_1.png", escudo(w=840, h=1020, c1=(20, 120, 70, 255)))
    salvar(t, "grande_2.png", trofeu(w=900, h=1070))
    salvar(t, "bola.png", bola())
    salvar(t, "estrela.png", estrela())
    salvar(t, "coroa.png", coroa())
    salvar(t, "raio.png", raio())
    salvar(t, "escudo_pequeno.png", escudo(c1=(200, 40, 55, 255), c2=(255, 255, 255, 255)))
    (t / "tema.json").write_text(json.dumps({
        "faixa_nome": "#0B6E4F", "letra_nome": "#FFFFFF",
        "faixa_saudacao": "#F2C200", "letra_saudacao": "#1B1B1B"}, indent=2), encoding="utf-8")

    t = base / "02 - Super-heroi (exemplo)"
    salvar(t, "grande_1.png", heroi(w=720, h=1010))
    salvar(t, "grande_2.png", explosao(w=1100, h=1100))
    salvar(t, "raio.png", raio(cor=(255, 215, 40, 255)))
    salvar(t, "estrela.png", com_sombra(estrela(cor=(255, 210, 50, 255), pontas=5, interno=0.18)))
    salvar(t, "estrela_azul.png", estrela(cor=(90, 150, 240, 255)))
    salvar(t, "coracao.png", coracao())
    salvar(t, "explosao_pequena.png", explosao(w=500, h=500, cor=(255, 240, 120, 255)))
    salvar(t, "escudo.png", com_poeira(escudo(c1=(40, 90, 200, 255), c2=(220, 40, 55, 255))))
    (t / "tema.json").write_text(json.dumps({
        "faixa_nome": "#C42B3A", "letra_nome": "#FFFFFF",
        "faixa_saudacao": "#1F4FA8", "letra_saudacao": "#FFE14D"}, indent=2), encoding="utf-8")

    t = base / "03 - Espaco (exemplo)"
    salvar(t, "grande_1.png", foguete(w=450, h=960))
    salvar(t, "grande_2.png", planeta(w=1100, h=751))
    salvar(t, "lua.png", lua())
    salvar(t, "estrela.png", estrela(cor=(255, 230, 100, 255), pontas=6, interno=0.25))
    salvar(t, "sol.png", sol())
    salvar(t, "foguete_pequeno.png", foguete(w=252, h=540))
    salvar(t, "estrela_fina.png", estrela(cor=(150, 200, 255, 255), pontas=8, interno=0.12))

    t = base / "04 - Natureza (exemplo)"
    salvar(t, "grande_1.png", flor(w=1150, h=1150))
    salvar(t, "grande_2.png", sol(w=1150, h=1150))
    salvar(t, "folha.png", folha())
    salvar(t, "pata.png", pata())
    salvar(t, "flor_pequena.png", flor(w=540, h=540))
    salvar(t, "coracao.png", coracao(cor=(245, 120, 170, 255)))
    print("Temas de exemplo criados em", base)


if __name__ == "__main__":
    sys.exit(main())
