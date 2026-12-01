"""Desenho das fitas (faixa de nome e faixa de saudação)."""
from __future__ import annotations

from pathlib import Path
from typing import Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import config as C
from .cores import Cor, escurecer
from .texto import AjusteTexto, ajustar_texto

LANCZOS = getattr(Image, "Resampling", Image).LANCZOS
SS = 2   # supersampling para bordas e letras suaves


def geometria(dims):
    """Polígonos da fita em mm, relativos ao canto da célula (que inclui a borda de corte)."""
    total, corpo_w, corpo_h = dims
    b = C.BORDA_MM
    ponta_w = (total - corpo_w) / 2
    bx, by = b + ponta_w, b
    ty = by + C.FITA_DESLOC_PONTAS_MM
    sob = C.FITA_PONTA_SOB_CORPO_MM
    v = C.FITA_RECORTE_V_MM
    corpo = [(bx, by), (bx + corpo_w, by), (bx + corpo_w, by + corpo_h), (bx, by + corpo_h)]
    esq = [(b, ty), (bx + sob, ty), (bx + sob, ty + corpo_h), (b, ty + corpo_h), (b + v, ty + corpo_h / 2)]
    dir_ = [(b + total, ty), (bx + corpo_w - sob, ty), (bx + corpo_w - sob, ty + corpo_h),
            (b + total, ty + corpo_h), (b + total - v, ty + corpo_h / 2)]
    area_texto = (bx + C.TEXTO_PAD_X_MM, by + C.TEXTO_PAD_Y_MM,
                  corpo_w - 2 * C.TEXTO_PAD_X_MM, corpo_h - 2 * C.TEXTO_PAD_Y_MM)
    return corpo, [esq, dir_], area_texto


def mascara_fita(dims, w_px: int, h_px: int, px_mm: float) -> np.ndarray:
    corpo, pontas, _ = geometria(dims)
    m = Image.new("L", (w_px, h_px), 0)
    d = ImageDraw.Draw(m)
    for poly in [corpo] + pontas:
        d.polygon([(x * px_mm, y * px_mm) for x, y in poly], fill=255)
    return np.asarray(m) > 127


def desenhar_fita(dims, w_px: int, h_px: int, px_mm: float, opcoes_texto: Sequence[Sequence[str]],
                  caminho_fonte: Path, cor_faixa: Cor, cor_letra: Cor,
                  cor_contorno: Optional[Cor] = None) -> Tuple[Image.Image, AjusteTexto]:
    """Desenha a fita (RGBA, do tamanho da célula) com o texto ajustado para caber.

    Com `cor_contorno`, as letras ganham um contorno de espessura fixa (C.CONTORNO_LETRA_MM) por
    fora; o ajuste do tamanho da letra já desconta o contorno, então tudo continua cabendo."""
    s = px_mm * SS
    corpo, pontas, (ax, ay, aw, ah) = geometria(dims)
    camada = Image.new("RGBA", (w_px * SS, h_px * SS), cor_faixa + (0,))
    d = ImageDraw.Draw(camada)

    for ponta in pontas:
        d.polygon([(x * s, y * s) for x, y in ponta], fill=escurecer(cor_faixa, C.ESCURECER_PONTAS) + (255,))
    d.polygon([(x * s, y * s) for x, y in corpo], fill=cor_faixa + (255,))

    folga = C.CONTORNO_LETRA_MM if cor_contorno else 0.0     # o contorno ocupa espaço dos dois lados
    ajuste = ajustar_texto(opcoes_texto, caminho_fonte, aw - 2 * folga, ah - 2 * folga, s)
    fonte = ImageFont.truetype(str(caminho_fonte), ajuste.em_px)
    cx, cy = (ax + aw / 2) * s, (ay + ah / 2) * s
    n = len(ajuste.linhas)
    extra = {}
    if cor_contorno:
        extra = dict(stroke_width=max(1, round(folga * s)), stroke_fill=cor_contorno + (255,))
    for i, linha in enumerate(ajuste.linhas):
        d.text((cx, cy + (i - (n - 1) / 2) * ajuste.altura_linha_px), linha, font=fonte,
               fill=cor_letra + (255,), anchor="mm", **extra)

    return camada.resize((w_px, h_px), LANCZOS), ajuste
