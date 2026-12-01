#!/usr/bin/env python3
"""Confere as pastas de temas e fontes e explica o que precisa ser corrigido.

    python verificar.py
"""
import sys

from topo_bolo.paths import pasta_fontes, pasta_temas
from topo_bolo.verificador import relatorio_em_texto, verificar_biblioteca


def main() -> int:
    print("Conferindo temas e fontes... (pode levar alguns segundos)\n")
    rel = verificar_biblioteca(pasta_temas(), pasta_fontes())
    try:
        print(relatorio_em_texto(rel))
    except UnicodeEncodeError:                       # console antigo do Windows
        print(relatorio_em_texto(rel).encode("ascii", "replace").decode("ascii"))
    return 1 if rel.erros else 0


if __name__ == "__main__":
    sys.exit(main())
