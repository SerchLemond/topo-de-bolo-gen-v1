#!/usr/bin/env python3
"""Gera a folha A4 de um topo de bolo (Fase 1: linha de comando).

Exemplos:
    python gerar.py --listar-temas
    python gerar.py --listar-fontes
    python gerar.py --tema "Futebol (exemplo)" --nome "Maria" --idade 5
    python gerar.py --tema 2 --nome "Paulo André" --idade 25 --saudacao feliz --semente 7 --saida meu_topo.png
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from topo_bolo import config as C
from topo_bolo.fontes import escolher_fonte, listar_fontes
from topo_bolo.paths import pasta_fontes, pasta_temas, raiz_app
from topo_bolo.render import Compositor, Pedido
from topo_bolo.salvar import nome_do_arquivo, salvar_em_downloads, salvar_png
from topo_bolo.temas import achar_tema, carregar_temas


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Gerador de topos de bolo (A4, 300 dpi)")
    ap.add_argument("--listar-temas", action="store_true", help="mostra os temas encontrados na pasta 'temas'")
    ap.add_argument("--listar-fontes", action="store_true", help="mostra as fontes encontradas na pasta 'fontes'")
    ap.add_argument("--tema", help="nome (ou número) do tema")
    ap.add_argument("--nome", help="nome do aniversariante")
    ap.add_argument("--idade", help="idade (número) ou texto livre")
    ap.add_argument("--saudacao", choices=list(C.SAUDACOES), default="parabens",
                    help="texto da faixa menor (padrão: parabens)")
    ap.add_argument("--fonte", help="nome da fonte (veja --listar-fontes)")
    ap.add_argument("--semente", type=int, help="número do sorteio dos enfeites pequenos (muda o resultado)")
    ap.add_argument("--faixa-nome", help="cor da faixa do nome, ex.: #1F5FBF")
    ap.add_argument("--letra-nome", help="cor das letras da faixa do nome")
    ap.add_argument("--faixa-saudacao", help="cor da faixa da saudação")
    ap.add_argument("--letra-saudacao", help="cor das letras da faixa da saudação")
    ap.add_argument("--contorno-nome", help="liga o contorno das letras da faixa do nome e define a cor, ex.: #1B1B1B")
    ap.add_argument("--contorno-saudacao", help="liga o contorno das letras da faixa da saudação e define a cor")
    ap.add_argument("--dpi", type=int, default=C.DPI_PADRAO, help="resolução (padrão 300; use 100 para rascunho rápido)")
    ap.add_argument("--saida", help="arquivo .png ou pasta de destino (padrão: pasta Downloads)")
    args = ap.parse_args(argv)

    temas, avisos_temas = carregar_temas(pasta_temas())
    fontes, avisos_fontes = listar_fontes(pasta_fontes())

    if args.listar_temas or args.listar_fontes:
        if args.listar_temas:
            print("Temas:")
            for i, t in enumerate(temas, 1):
                print(f"  {i}. {t.nome}  ({len(t.grandes)} grandes, {len(t.pequenos)} pequenos)")
            for a in avisos_temas:
                print("  !", a)
        if args.listar_fontes:
            print("Fontes:")
            for f in fontes:
                print(f"  - {f.nome}" + ("" if f.suporta_acentos else f"   (faltam: {f.faltando})"))
            for a in avisos_fontes:
                print("  !", a)
        return 0

    if not (args.tema and args.nome and args.idade):
        ap.error("informe --tema, --nome e --idade (ou use --listar-temas / --listar-fontes)")

    try:
        tema = achar_tema(temas, args.tema)
        fonte = escolher_fonte(fontes, args.fonte, raiz_app() / "config.json")
    except (ValueError, RuntimeError) as exc:
        print("Erro:", exc, file=sys.stderr)
        return 2

    semente = args.semente if args.semente is not None else int(time.time()) % 100000
    pedido = Pedido(tema=tema, nome=args.nome, idade=args.idade, fonte=fonte.caminho, saudacao=args.saudacao,
                    faixa_nome=args.faixa_nome, letra_nome=args.letra_nome,
                    faixa_saudacao=args.faixa_saudacao, letra_saudacao=args.letra_saudacao,
                    contorno_nome=args.contorno_nome, contorno_saudacao=args.contorno_saudacao,
                    semente=semente, dpi=args.dpi)

    t0 = time.time()
    try:
        resultado = Compositor().gerar(pedido)
    except (ValueError, OSError) as exc:
        print("Erro:", exc, file=sys.stderr)
        return 2

    if args.saida:
        destino = Path(args.saida)
        if destino.suffix.lower() != ".png":
            destino = destino / nome_do_arquivo(args.nome, args.idade)
        caminho = salvar_png(resultado.imagem, destino, args.dpi)
    else:
        caminho = salvar_em_downloads(resultado.imagem, args.nome, args.idade, args.dpi)

    for a in resultado.avisos:
        print("Aviso:", a, file=sys.stderr)
    print(f"Salvo em: {caminho}  (semente {semente}, {time.time() - t0:.1f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
