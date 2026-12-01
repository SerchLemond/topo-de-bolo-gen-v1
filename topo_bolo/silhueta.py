"""Contorno de corte que segue a silhueta da imagem (a partir da transparência).

Etapas: remove poeira -> alarga a silhueta em 4 mm (a borda branca) -> fecha reentrâncias
estreitas -> arredonda pontas -> preenche buracos internos -> extrai o contorno externo.
Todas as operações usam distância euclidiana, então as bordas ficam realmente arredondadas.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List

import cv2
import numpy as np

from . import config as C


@dataclass
class Silhueta:
    mascara: np.ndarray          # bool, do tamanho da célula: região que será recortada
    contornos: List[np.ndarray]  # arrays (N, 2) float32 em pixels da célula (contornos externos)


def _dilatar(m: np.ndarray, r: float) -> np.ndarray:
    if r <= 0:
        return m.copy()
    inv = np.where(m, 0, 255).astype(np.uint8)
    dist = cv2.distanceTransform(inv, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
    return dist <= r


def _erodir(m: np.ndarray, r: float) -> np.ndarray:
    if r <= 0:
        return m.copy()
    return ~_dilatar(~m, r)


def remover_fragmentos(m: np.ndarray, area_min_px: float) -> np.ndarray:
    """Remove pedaços soltos menores que `area_min_px` (poeira, pixels perdidos)."""
    n, rotulos, stats, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
    if n <= 1:
        return m
    manter = [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= area_min_px]
    if not manter:
        return np.zeros_like(m)
    return np.isin(rotulos, manter)


def calcular_silhueta(mascara_fonte: np.ndarray, dpi: float) -> Silhueta:
    px_mm = dpi / 25.4
    m = remover_fragmentos(mascara_fonte, max(1.0, C.AREA_MIN_FRAGMENTO_MM2 * px_mm ** 2))
    if not m.any():
        raise ValueError("a imagem não tem pixels visíveis suficientes (toda transparente?)")

    r_borda = C.BORDA_MM * px_mm
    r_fecha = C.RAIO_FECHAR_MM * px_mm
    r_arred = C.RAIO_ARREDONDAR_MM * px_mm
    pad = int(np.ceil(r_fecha + r_arred)) + 4

    mp = np.pad(m, pad)                       # margem de fundo para as operações não "encostarem" na borda
    d = _dilatar(mp, r_borda)                 # borda branca de 4 mm
    d = _erodir(_dilatar(d, r_fecha), r_fecha)    # fecha reentrâncias estreitas
    d = _dilatar(_erodir(d, r_arred), r_arred)    # arredonda pontas
    d = (d | mp)[pad:-pad, pad:-pad]          # a imagem nunca fica de fora; volta ao tamanho da célula

    contornos_cv, _ = cv2.findContours(d.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cheio = np.zeros(d.shape, np.uint8)
    cv2.drawContours(cheio, contornos_cv, -1, 1, thickness=-1)   # preenche buracos internos

    eps = max(0.5, dpi / 400.0)
    contornos: List[np.ndarray] = []
    for c in contornos_cv:
        if len(c) < 3:
            continue
        aprox = cv2.approxPolyDP(c, eps, True).reshape(-1, 2).astype(np.float32)
        if len(aprox) >= 3:
            contornos.append(aprox)
    return Silhueta(cheio.astype(bool), contornos)
