"""Conversão e manipulação de cores."""
from __future__ import annotations

from typing import Tuple

Cor = Tuple[int, int, int]

# Paleta fixa para a interface (Fase 2): quadradinhos clicáveis, sem seletor de cores complicado.
PALETA = [
    ("Branco", "#FFFFFF"), ("Preto", "#1B1B1B"), ("Vermelho", "#D62839"), ("Rosa", "#F25C9A"),
    ("Laranja", "#F28C28"), ("Amarelo", "#F2B705"), ("Verde-claro", "#7CC242"), ("Verde", "#1E8C50"),
    ("Azul-claro", "#4DB3E6"), ("Azul", "#1F5FBF"), ("Azul-marinho", "#14306B"), ("Roxo", "#7B4BB8"),
    ("Lilás", "#C9A7E8"), ("Marrom", "#7A4A2B"), ("Dourado", "#C9A227"), ("Cinza", "#8C8C8C"),
]


def parse_cor(valor) -> Cor:
    """Aceita '#RRGGBB', 'RRGGBB', '#RGB' ou uma tupla (r, g, b)."""
    if isinstance(valor, (tuple, list)) and len(valor) >= 3:
        return (int(valor[0]), int(valor[1]), int(valor[2]))
    s = str(valor).strip().lstrip("#")
    if len(s) == 3:
        s = "".join(ch * 2 for ch in s)
    if len(s) != 6:
        raise ValueError(f"cor inválida: {valor!r} (use o formato #RRGGBB)")
    try:
        return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
    except ValueError:
        raise ValueError(f"cor inválida: {valor!r} (use o formato #RRGGBB)") from None


def escurecer(cor: Cor, fator: float) -> Cor:
    return tuple(max(0, min(255, int(c * fator))) for c in cor)  # type: ignore[return-value]


def luminancia(cor: Cor) -> float:
    def lin(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (lin(c) for c in cor)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a: Cor, b: Cor) -> float:
    """Razão de contraste (1 a 21). Abaixo de ~3 o texto fica difícil de ler."""
    la, lb = luminancia(a), luminancia(b)
    claro, escuro = max(la, lb), min(la, lb)
    return (claro + 0.05) / (escuro + 0.05)
