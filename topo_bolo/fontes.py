"""Descoberta das fontes da pasta `fontes/` e verificação de acentos."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from fontTools.ttLib import TTFont

EXTENSOES = {".ttf", ".otf"}
# Letras que o português usa e que algumas fontes decorativas não têm.
CARACTERES_PT = "ÁÀÂÃÉÊÍÓÔÕÚÜÇáàâãéêíóôõúüç"

_cache_cmap: Dict[str, set] = {}


@dataclass
class Fonte:
    nome: str
    caminho: Path
    faltando: str          # caracteres do português que a fonte não tem ("" = completa)

    @property
    def suporta_acentos(self) -> bool:
        return not self.faltando


def _cmap(caminho: Path) -> set:
    chave = str(caminho)
    if chave not in _cache_cmap:
        f = TTFont(chave, lazy=True)
        try:
            _cache_cmap[chave] = set((f.getBestCmap() or {}).keys())
        finally:
            f.close()
    return _cache_cmap[chave]


def _nome_da_fonte(caminho: Path) -> str:
    f = TTFont(str(caminho), lazy=True)
    try:
        tabela = f["name"]
        try:
            familia, estilo = tabela.getBestFamilyName(), tabela.getBestSubFamilyName()
        except AttributeError:  # fontTools mais antigo
            familia, estilo = tabela.getDebugName(1), tabela.getDebugName(2)
    finally:
        f.close()
    familia = (familia or caminho.stem).strip()
    estilo = (estilo or "").strip()
    if estilo and estilo.lower() not in ("regular", "normal", "book"):
        return f"{familia} {estilo}"
    return familia


def faltam_glifos(caminho: Path, texto: str) -> str:
    """Devolve os caracteres de `texto` que a fonte não possui."""
    cmap = _cmap(caminho)
    return "".join(sorted({ch for ch in texto if not ch.isspace() and ord(ch) not in cmap}))


def listar_fontes(pasta: Path) -> Tuple[List[Fonte], List[str]]:
    """Lista as fontes da pasta. Devolve (fontes, avisos)."""
    fontes: List[Fonte] = []
    avisos: List[str] = []
    if not pasta.is_dir():
        return fontes, [f"Pasta de fontes não encontrada: {pasta}"]
    for p in sorted(pasta.iterdir(), key=lambda q: q.name.lower()):
        if p.suffix.lower() not in EXTENSOES:
            continue
        try:
            nome = _nome_da_fonte(p)
            faltando = faltam_glifos(p, CARACTERES_PT)
        except Exception as exc:  # arquivo corrompido ou formato inesperado
            avisos.append(f"Fonte ignorada ({p.name}): {exc}")
            continue
        fontes.append(Fonte(nome, p, faltando))
        if faltando:
            avisos.append(f"A fonte '{nome}' não tem estes caracteres: {faltando} (acentos podem sair errados)")
    return fontes, avisos


def escolher_fonte(fontes: List[Fonte], pedida: Optional[str] = None, config_json: Optional[Path] = None) -> Fonte:
    """Escolhe a fonte pelo nome pedido; senão pela configuração; senão a primeira da lista."""
    if not fontes:
        raise RuntimeError("Nenhuma fonte (.ttf/.otf) encontrada na pasta 'fontes'.")
    nome = pedida
    if not nome and config_json and config_json.is_file():
        try:
            nome = json.loads(config_json.read_text(encoding="utf-8")).get("fonte_padrao")
        except (OSError, ValueError):
            nome = None
    if nome:
        alvo = nome.strip().lower()
        for f in fontes:
            if f.nome.lower() == alvo or f.caminho.stem.lower() == alvo:
                return f
        for f in fontes:
            if alvo in f.nome.lower():
                return f
        if pedida:
            raise ValueError(f"Fonte '{pedida}' não encontrada. Disponíveis: " + ", ".join(f.nome for f in fontes))
    return fontes[0]
