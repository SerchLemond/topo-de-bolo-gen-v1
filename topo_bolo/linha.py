"""Linha tracejada de corte, desenhada ao longo do contorno de cada peça."""
from __future__ import annotations

import math
from typing import Iterator, List, Sequence, Tuple

from PIL import Image, ImageDraw

from . import config as C

LANCZOS = getattr(Image, "Resampling", Image).LANCZOS
SS = 2
PAD = 4   # px extras em volta da célula, para a linha não ser cortada na borda


def _tracos(pts: Sequence[Tuple[float, float]], traco: float, vazio: float) -> Iterator[List[Tuple[float, float]]]:
    """Divide uma polilinha em traços de comprimento `traco` separados por `vazio`."""
    atual = [pts[0]]
    ligado, restante = True, traco
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        seg = math.hypot(x2 - x1, y2 - y1)
        if seg == 0:
            continue
        ux, uy = (x2 - x1) / seg, (y2 - y1) / seg
        pos = 0.0
        while pos < seg - 1e-9:
            passo = min(restante, seg - pos)
            novo = (x1 + ux * (pos + passo), y1 + uy * (pos + passo))
            if ligado:
                atual.append(novo)
            pos += passo
            restante -= passo
            if restante <= 1e-9:
                if ligado:
                    yield atual
                ligado = not ligado
                restante = traco if ligado else vazio
                atual = [novo]
    if ligado and len(atual) > 1:
        yield atual


def desenhar_linha(canvas: Image.Image, contornos: Sequence, origem_px: Tuple[int, int],
                   tamanho_px: Tuple[int, int], px_mm: float) -> None:
    """Desenha, sobre `canvas`, o tracejado dos contornos (em pixels locais da célula)."""
    cw, ch = tamanho_px
    camada = Image.new("RGBA", ((cw + 2 * PAD) * SS, (ch + 2 * PAD) * SS), C.COR_LINHA + (0,))
    d = ImageDraw.Draw(camada)
    traco, vazio = C.TRACO_MM * px_mm * SS, C.VAZIO_MM * px_mm * SS
    largura = max(1, round(C.ESPESSURA_LINHA_MM * px_mm * SS))
    for cont in contornos:
        pts = [((float(x) + PAD) * SS, (float(y) + PAD) * SS) for x, y in cont]
        pts.append(pts[0])
        for t in _tracos(pts, traco, vazio):
            if len(t) >= 2:
                d.line(t, fill=C.COR_LINHA + (255,), width=largura, joint="curve")
    camada = camada.resize((cw + 2 * PAD, ch + 2 * PAD), LANCZOS)
    canvas.paste(camada.convert("RGB"), (origem_px[0] - PAD, origem_px[1] - PAD), camada.getchannel("A"))
