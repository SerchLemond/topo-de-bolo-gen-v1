"""Leitura dos temas: cada subpasta de `temas/` é um tema.

Regras:
  * o nome da pasta vira o nome do tema (um prefixo numérico como "01 - " só serve para ordenar);
  * arquivos .png cujo nome contém "grande" são os enfeites grandes (o programa usa os 2 primeiros,
    em ordem alfabética); os demais .png são os enfeites pequenos;
  * `tema.json` (opcional) define as cores iniciais das faixas e das letras.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Tuple

from .cores import parse_cor

_PREFIXO = re.compile(r"^\s*\d+\s*[-_.)]\s*")
_CHAVES_COR = ("faixa_nome", "letra_nome", "faixa_saudacao", "letra_saudacao",
               "contorno_nome", "contorno_saudacao")


@dataclass
class Tema:
    nome: str
    pasta: Path
    grandes: List[Path]
    pequenos: List[Path]
    cores: Dict[str, str] = field(default_factory=dict)


def _natural(p: Path):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", p.name)]


def nome_de_exibicao(nome_pasta: str) -> str:
    limpo = _PREFIXO.sub("", nome_pasta).strip()
    return limpo or nome_pasta


def _ler_cores(pasta: Path, avisos: List[str]) -> Dict[str, str]:
    arq = pasta / "tema.json"
    if not arq.is_file():
        return {}
    try:
        dados = json.loads(arq.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        avisos.append(f"{pasta.name}: tema.json ilegível ({exc}); usando cores padrão")
        return {}
    cores: Dict[str, str] = {}
    for k, v in dados.items():
        if k not in _CHAVES_COR:
            continue
        try:
            parse_cor(v)
        except ValueError:
            avisos.append(f"{pasta.name}: a cor de '{k}' no tema.json ({v!r}) não é válida; usando a cor padrão")
            continue
        cores[k] = str(v)
    return cores


def carregar_temas(pasta: Path) -> Tuple[List[Tema], List[str]]:
    """Devolve (temas válidos, avisos sobre pastas com problema)."""
    temas: List[Tema] = []
    avisos: List[str] = []
    if not pasta.is_dir():
        return temas, [f"Pasta de temas não encontrada: {pasta}"]
    for sub in sorted((p for p in pasta.iterdir() if p.is_dir()), key=_natural):
        pngs = sorted((p for p in sub.iterdir() if p.is_file() and p.suffix.lower() == ".png"), key=_natural)
        grandes = [p for p in pngs if "grande" in p.stem.lower()]
        pequenos = [p for p in pngs if "grande" not in p.stem.lower()]
        if len(grandes) < 2:
            avisos.append(f"Tema '{sub.name}' ignorado: precisa de 2 imagens com 'grande' no nome "
                          f"(encontradas: {len(grandes)})")
            continue
        if not pequenos:
            avisos.append(f"Tema '{sub.name}' ignorado: nenhuma imagem pequena (.png sem 'grande' no nome)")
            continue
        temas.append(Tema(nome_de_exibicao(sub.name), sub, grandes[:2], pequenos, _ler_cores(sub, avisos)))
    return temas, avisos


def achar_tema(temas: List[Tema], pedido: str) -> Tema:
    alvo = pedido.strip().lower()
    for t in temas:
        if t.nome.lower() == alvo or t.pasta.name.lower() == alvo:
            return t
    if alvo.isdigit() and 1 <= int(alvo) <= len(temas):
        return temas[int(alvo) - 1]
    parecidos = [t for t in temas if alvo in t.nome.lower()]
    if len(parecidos) == 1:
        return parecidos[0]
    raise ValueError(f"Tema '{pedido}' não encontrado. Disponíveis: " + ", ".join(t.nome for t in temas))
