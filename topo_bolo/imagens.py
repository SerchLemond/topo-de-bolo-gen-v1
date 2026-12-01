"""Preparação das imagens dos temas: limpa a transparência, corta o vazio e encaixa na caixa."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import cv2
import numpy as np
from PIL import Image

from . import config as C
from .silhueta import remover_fragmentos

LANCZOS = getattr(Image, "Resampling", Image).LANCZOS


@dataclass
class ImagemPreparada:
    imagem: Image.Image     # RGBA já no tamanho final (px)
    escala: float           # > 1 significa que a imagem original foi ampliada (baixa resolução)
    aviso: Optional[str] = None


def preparar_imagem(caminho: Path, caixa_px: int, dpi: float) -> ImagemPreparada:
    """Abre o PNG, remove poeira/sombras fracas, corta a transparência vazia e encaixa
    (mantendo a proporção) numa caixa quadrada de `caixa_px` pixels."""
    px_mm = dpi / 25.4
    img = Image.open(caminho).convert("RGBA")
    arr = np.array(img)                     # cópia editável
    alfa = arr[:, :, 3]
    mascara = alfa > C.LIMIAR_ALFA
    if not mascara.any():
        raise ValueError(f"{caminho.name}: a imagem não tem pixels visíveis (sem transparência útil?)")

    # remove poeira: pedaços minúsculos soltos (a área mínima é medida na escala final da folha)
    ys, xs = np.where(mascara)
    maior_lado = max(xs.max() - xs.min() + 1, ys.max() - ys.min() + 1)
    escala_prev = caixa_px / float(maior_lado)
    area_min_src = max(4.0, C.AREA_MIN_FRAGMENTO_MM2 * px_mm ** 2 / (escala_prev ** 2))
    limpa = remover_fragmentos(mascara, area_min_src)
    if not limpa.any():
        raise ValueError(f"{caminho.name}: a imagem é pequena demais ou só tem poeira")

    # mantém um respiro de 3 px (a suavização da borda) e zera o resto: tira poeira e sombras fracas
    manter = cv2.dilate(limpa.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=3) > 0
    arr[:, :, 3] = np.where(manter, alfa, 0)

    ys, xs = np.where(limpa)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    recorte = Image.fromarray(arr).crop((int(x0), int(y0), int(x1), int(y1)))

    escala = min(caixa_px / recorte.width, caixa_px / recorte.height)
    novo = (max(1, round(recorte.width * escala)), max(1, round(recorte.height * escala)))
    final = recorte.resize(novo, LANCZOS)

    avisos = []
    if not (alfa <= C.LIMIAR_ALFA).any():
        avisos.append(f"{caminho.name}: a imagem não tem fundo transparente; o contorno de corte "
                      f"vai ser um retângulo")
    if escala > 1.05:
        avisos.append(f"{caminho.name}: resolução baixa (ampliada {escala:.1f}x para caber); "
                      f"vai sair um pouco pixelada na impressão")
    return ImagemPreparada(final, escala, " | ".join(avisos) or None)
