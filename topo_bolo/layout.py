"""Posições fixas das peças na folha A4.

Cada peça ocupa uma "célula": a caixa que contém a peça mais a borda branca de corte.
As células nunca se sobrepõem e ficam sempre a, no mínimo, GAP mm uma da outra.
Como o contorno de corte de cada peça cabe dentro da sua célula, a distância mínima entre
contornos é garantida qualquer que seja o formato da imagem.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List

from . import config as C


@dataclass(frozen=True)
class Celula:
    id: str
    tipo: str          # "grande", "pequeno", "fita_nome" ou "fita_saudacao"
    x: float           # mm, canto superior esquerdo da célula
    y: float
    w: float
    h: float
    indice: int = 0    # posição entre as peças do mesmo tipo
    caixa: float = 0.0  # lado (mm) da caixa onde a imagem é encaixada; 0 = não se aplica


def _dims_celula_fita(dims):
    total, _corpo, altura = dims
    w = total + 2 * C.BORDA_MM
    h = C.BORDA_MM + altura + C.FITA_DESLOC_PONTAS_MM + C.BORDA_MM
    return w, h


def calcular_layout() -> List[Celula]:
    b = C.BORDA_MM
    celulas: List[Celula] = []
    y = C.MARGEM_MM

    # fileira dos 2 enfeites grandes
    lado = C.LADO_GRANDE_MM + 2 * b
    x0 = (C.A4_W_MM - (2 * lado + C.GAP_GRANDES_MM)) / 2
    for i in range(2):
        celulas.append(Celula(f"grande{i + 1}", "grande", x0 + i * (lado + C.GAP_GRANDES_MM), y,
                              lado, lado, i, C.LADO_GRANDE_MM))
    y += lado + C.GAP_VERTICAL_MM

    # fita da saudação e fita do nome
    for cid, dims in (("fita_saudacao", C.FITA_SAUDACAO), ("fita_nome", C.FITA_NOME)):
        w, h = _dims_celula_fita(dims)
        celulas.append(Celula(cid, cid, (C.A4_W_MM - w) / 2, y, w, h))
        y += h + C.GAP_VERTICAL_MM

    # 8 enfeites pequenos: 2 fileiras de 4
    lado_p = C.LADO_PEQUENO_MM + 2 * b
    x0 = (C.A4_W_MM - (4 * lado_p + 3 * C.GAP_PEQUENOS_MM)) / 2
    for r in range(2):
        for k in range(4):
            n = r * 4 + k
            celulas.append(Celula(f"p{n + 1}", "pequeno",
                                  x0 + k * (lado_p + C.GAP_PEQUENOS_MM),
                                  y + r * (lado_p + C.GAP_PEQUENOS_MM),
                                  lado_p, lado_p, n, C.LADO_PEQUENO_MM))
    return celulas


def dims_fita(tipo: str):
    return C.FITA_NOME if tipo == "fita_nome" else C.FITA_SAUDACAO
