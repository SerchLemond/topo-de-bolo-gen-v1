"""Ajuste automático do tamanho da letra para caber na faixa."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List, Sequence

from PIL import ImageFont


@dataclass
class AjusteTexto:
    linhas: List[str]
    em_px: int              # tamanho da fonte em pixels (na escala usada no ajuste)
    altura_linha_px: float
    em_mm: float


def _cabe(fonte: ImageFont.FreeTypeFont, linhas: Sequence[str], w_px: float, h_px: float) -> bool:
    asc, desc = fonte.getmetrics()
    return all(fonte.getlength(t) <= w_px for t in linhas) and len(linhas) * (asc + desc) <= h_px


def maior_fonte_px(caminho: Path, linhas: Sequence[str], w_px: float, h_px: float,
                   minimo: int = 5, maximo: int = 4000) -> int:
    """Maior tamanho de fonte (px) em que todas as linhas cabem na largura e empilhadas na altura."""
    lo, hi = minimo, maximo
    while hi - lo > 1:
        meio = (lo + hi) // 2
        if _cabe(ImageFont.truetype(str(caminho), meio), linhas, w_px, h_px):
            lo = meio
        else:
            hi = meio
    return lo


def ajustar_texto(opcoes: Sequence[Sequence[str]], caminho: Path, w_mm: float, h_mm: float,
                  px_mm: float) -> AjusteTexto:
    """Testa cada forma de quebrar o texto e fica com a que permite a maior letra.
    Em caso de empate vence a primeira opção (normalmente "tudo em uma linha")."""
    melhor = None
    for linhas in opcoes:
        linhas = list(linhas)
        px = maior_fonte_px(caminho, linhas, w_mm * px_mm, h_mm * px_mm)
        if melhor is None or px > melhor[0]:
            melhor = (px, linhas)
    px, linhas = melhor  # type: ignore[misc]
    asc, desc = ImageFont.truetype(str(caminho), px).getmetrics()
    return AjusteTexto(linhas, px, float(asc + desc), px / px_mm)
