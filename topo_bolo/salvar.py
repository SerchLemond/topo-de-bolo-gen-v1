"""Salvar o PNG final."""
from __future__ import annotations

import re
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Union

from PIL import Image

from .paths import pasta_downloads


def _slug(texto: str, limite: int = 30) -> str:
    s = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")
    return s[:limite] or "topo"


def nome_do_arquivo(nome: str, idade: Union[int, str]) -> str:
    """Nome único: topo_Maria_5_2026-10-25_1346.png (não sobrescreve pedidos anteriores)."""
    agora = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    return f"topo_{_slug(nome)}_{_slug(str(idade), 10)}_{agora}.png"


def salvar_png(imagem: Image.Image, destino: Path, dpi: int = 300) -> Path:
    """Salva em `destino` (arquivo .png ou pasta). Devolve o caminho final."""
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True) if destino.suffix else destino.mkdir(parents=True, exist_ok=True)
    imagem.save(destino, dpi=(dpi, dpi))
    return destino


def salvar_em_downloads(imagem: Image.Image, nome: str, idade: Union[int, str], dpi: int = 300) -> Path:
    pasta = pasta_downloads()
    pasta.mkdir(parents=True, exist_ok=True)
    caminho = pasta / nome_do_arquivo(nome, idade)
    imagem.save(caminho, dpi=(dpi, dpi))
    return caminho
