"""Monta a folha A4 completa: enfeites, fitas e linha de corte."""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Union

import numpy as np
from PIL import Image

from . import config as C
from .cores import contraste, parse_cor
from .fita import desenhar_fita, mascara_fita
from .fontes import faltam_glifos
from .imagens import ImagemPreparada, preparar_imagem
from .layout import Celula, calcular_layout, dims_fita
from .linha import desenhar_linha
from .silhueta import Silhueta, calcular_silhueta
from .temas import Tema


def texto_idade(idade: Union[int, str]) -> str:
    s = str(idade).strip()
    if s.isdigit():
        n = int(s)
        return f"{n} ano" if n == 1 else f"{n} anos"
    return s  # texto livre, por exemplo "5 aninhos"


def sortear_pequenos(pool: List[Path], quantidade: int, rng: random.Random) -> List[Path]:
    """Sorteia as imagens pequenas: usa todas antes de repetir e evita a mesma imagem em sequência."""
    sequencia: List[Path] = []
    while len(sequencia) < quantidade:
        bloco = pool[:]
        rng.shuffle(bloco)
        if sequencia and len(bloco) > 1 and bloco[0] == sequencia[-1]:
            bloco[0], bloco[-1] = bloco[-1], bloco[0]
        sequencia.extend(bloco)
    return sequencia[:quantidade]


@dataclass
class Pedido:
    tema: Tema
    nome: str
    idade: Union[int, str]
    fonte: Path
    saudacao: str = "parabens"                  # "parabens" ou "feliz"
    faixa_nome: Optional[str] = None            # cores em "#RRGGBB"; None = cor do tema/padrão
    letra_nome: Optional[str] = None
    faixa_saudacao: Optional[str] = None
    letra_saudacao: Optional[str] = None
    semente: int = 0                            # muda o sorteio dos enfeites pequenos
    dpi: int = C.DPI_PADRAO
    contorno_nome: Optional[str] = None         # contorno das letras da faixa do nome (None = sem contorno)
    contorno_saudacao: Optional[str] = None     # idem, faixa da saudação


@dataclass
class Resultado:
    imagem: Image.Image
    avisos: List[str] = field(default_factory=list)
    contornos_mm: Dict[str, List[np.ndarray]] = field(default_factory=dict)   # por célula, em mm da folha
    escolhas: Dict[str, str] = field(default_factory=dict)                   # célula -> arquivo usado


@dataclass
class _Peca:
    imagem: ImagemPreparada
    posicao: tuple
    silhueta: Silhueta


class Compositor:
    """Gera folhas. Guarda em cache o que é caro de calcular (silhuetas das imagens), então
    "embaralhar" e trocar nome/cores é rápido depois da primeira folha de um tema."""

    def __init__(self) -> None:
        self._pecas: Dict[tuple, _Peca] = {}
        self._sil_fitas: Dict[tuple, Silhueta] = {}

    # --- enfeites ---------------------------------------------------------
    def _peca(self, caminho: Path, cel: Celula, dpi: int) -> _Peca:
        chave = (str(caminho), caminho.stat().st_mtime_ns, cel.tipo, dpi)
        if chave in self._pecas:
            return self._pecas[chave]
        px_mm = dpi / 25.4
        cw, ch = round(cel.w * px_mm), round(cel.h * px_mm)
        caixa = round(cel.caixa * px_mm)
        prep = preparar_imagem(caminho, caixa, dpi)
        ox, oy = (cw - prep.imagem.width) // 2, (ch - prep.imagem.height) // 2
        mascara = np.zeros((ch, cw), bool)
        alfa = np.asarray(prep.imagem.getchannel("A")) > C.LIMIAR_ALFA
        mascara[oy:oy + alfa.shape[0], ox:ox + alfa.shape[1]] = alfa
        try:
            sil = calcular_silhueta(mascara, dpi)
        except ValueError as exc:
            raise ValueError(f"{caminho.name}: {exc}") from None
        peca = _Peca(prep, (ox, oy), sil)
        self._pecas[chave] = peca
        return peca

    # --- fitas ------------------------------------------------------------
    def _silhueta_fita(self, cel: Celula, dpi: int) -> Silhueta:
        chave = (cel.tipo, dpi)
        if chave not in self._sil_fitas:
            px_mm = dpi / 25.4
            cw, ch = round(cel.w * px_mm), round(cel.h * px_mm)
            self._sil_fitas[chave] = calcular_silhueta(mascara_fita(dims_fita(cel.tipo), cw, ch, px_mm), dpi)
        return self._sil_fitas[chave]

    # --- folha ------------------------------------------------------------
    def gerar(self, pedido: Pedido) -> Resultado:
        dpi = pedido.dpi
        px_mm = dpi / 25.4
        W, H = round(C.A4_W_MM * px_mm), round(C.A4_H_MM * px_mm)
        canvas = Image.new("RGB", (W, H), "white")
        res = Resultado(canvas)

        nome = " ".join(pedido.nome.split())
        idade_txt = texto_idade(pedido.idade)
        saudacao = C.SAUDACOES.get(pedido.saudacao)
        if saudacao is None:
            raise ValueError(f"saudação inválida: {pedido.saudacao!r} (use: {', '.join(C.SAUDACOES)})")

        def cor(chave: str):
            valor = getattr(pedido, chave) or pedido.tema.cores.get(chave) or C.CORES_PADRAO[chave]
            return parse_cor(valor)

        def cor_contorno(chave: str):
            valor = getattr(pedido, chave)
            if valor is None:                       # não definido no pedido: vale o tema (ou nenhum)
                valor = pedido.tema.cores.get(chave)
            return parse_cor(valor) if valor else None   # "" = "sem contorno", mesmo que o tema tenha

        cores = {k: cor(k) for k in C.CORES_PADRAO}
        for faixa, letra, rotulo in (("faixa_nome", "letra_nome", "nome"),
                                     ("faixa_saudacao", "letra_saudacao", "saudação")):
            if contraste(cores[faixa], cores[letra]) < 3.0:
                res.avisos.append(f"Faixa do {rotulo}: a cor da letra é parecida com a da faixa (difícil de ler)")

        # glifos que a fonte não tem
        faltam = faltam_glifos(pedido.fonte, f"{nome}{idade_txt}{saudacao}")
        if faltam:
            res.avisos.append(f"A fonte escolhida não tem estes caracteres: {faltam}")

        rng = random.Random(pedido.semente)
        pequenos = sortear_pequenos(pedido.tema.pequenos, C.N_PEQUENOS, rng)

        for cel in calcular_layout():
            cx, cy = round(cel.x * px_mm), round(cel.y * px_mm)
            cw, ch = round(cel.w * px_mm), round(cel.h * px_mm)

            if cel.tipo in ("grande", "pequeno"):
                caminho = pedido.tema.grandes[cel.indice] if cel.tipo == "grande" else pequenos[cel.indice]
                peca = self._peca(caminho, cel, dpi)
                ox, oy = peca.posicao
                rgba = peca.imagem.imagem
                canvas.paste(rgba.convert("RGB"), (cx + ox, cy + oy), rgba.getchannel("A"))
                sil = peca.silhueta
                res.escolhas[cel.id] = caminho.name
                if peca.imagem.aviso and peca.imagem.aviso not in res.avisos:
                    res.avisos.append(peca.imagem.aviso)
            else:
                sil = self._silhueta_fita(cel, dpi)
                if cel.tipo == "fita_nome":
                    opcoes = [[f"{nome} - {idade_txt}" if nome else idade_txt]]
                    if nome:
                        opcoes.append([nome, idade_txt])
                    faixa, letra = cores["faixa_nome"], cores["letra_nome"]
                    contorno = cor_contorno("contorno_nome")
                else:
                    opcoes = [[saudacao]]
                    faixa, letra = cores["faixa_saudacao"], cores["letra_saudacao"]
                    contorno = cor_contorno("contorno_saudacao")
                camada, ajuste = desenhar_fita(dims_fita(cel.tipo), cw, ch, px_mm, opcoes, pedido.fonte, faixa, letra,
                                               contorno)
                canvas.paste(camada.convert("RGB"), (cx, cy), camada.getchannel("A"))
                if cel.tipo == "fita_nome" and ajuste.em_mm < C.FONTE_MIN_MM:
                    res.avisos.append(f"Faixa de nome e idade: texto longo demais, a letra ficou pequena "
                                      f"({ajuste.em_mm:.1f} mm). Considere abreviar.")
                elif cel.tipo == "fita_saudacao" and ajuste.em_mm < C.FONTE_MIN_SAUDACAO_MM:
                    res.avisos.append(f"Faixa de saudação: esta fonte deixa \"{ajuste.linhas[0]}\" pequeno "
                                      f"({ajuste.em_mm:.1f} mm). Tente uma fonte mais estreita.")
                res.escolhas[cel.id] = " / ".join(ajuste.linhas)

            desenhar_linha(canvas, sil.contornos, (cx, cy), (cw, ch), px_mm)   # a linha de corte é sempre desenhada
            res.contornos_mm[cel.id] = [c / px_mm + np.array([cel.x, cel.y], dtype=np.float32)
                                        for c in sil.contornos]
        return res
