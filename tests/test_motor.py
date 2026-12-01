#!/usr/bin/env python3
"""Testes do motor. Uso:  python tests/test_motor.py   (precisa de `shapely` só para os testes)."""
from __future__ import annotations

import random
import sys
import tempfile
from itertools import combinations
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from shapely.geometry import Polygon
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from topo_bolo import config as C  # noqa: E402
from topo_bolo.fontes import escolher_fonte, listar_fontes  # noqa: E402
from topo_bolo.layout import calcular_layout  # noqa: E402
from topo_bolo.paths import pasta_fontes, pasta_temas  # noqa: E402
from topo_bolo.render import Compositor, Pedido, sortear_pequenos  # noqa: E402
from topo_bolo.temas import carregar_temas  # noqa: E402

TEMAS, AVISOS_TEMAS = carregar_temas(pasta_temas())
FONTES, _ = listar_fontes(pasta_fontes())
FONTE = escolher_fonte(FONTES)
COMP = Compositor()
PX_MM = C.DPI_PADRAO / 25.4
resultados = []


def teste(f):
    try:
        f()
        resultados.append((f.__name__, True, ""))
        print(f"  ok   {f.__name__}")
    except AssertionError as exc:
        resultados.append((f.__name__, False, str(exc)))
        print(f"  FALHA {f.__name__}: {exc}")
    return f


def pedido(tema, nome="Maria", idade=5, **kw):
    return Pedido(tema=tema, nome=nome, idade=idade, fonte=FONTE.caminho, **kw)


def poligonos(res):
    """Um polígono (união dos contornos) por célula, em mm da folha."""
    return {cid: unary_union([Polygon(c) for c in conts if len(c) >= 3]) for cid, conts in res.contornos_mm.items()}


@teste
def temas_carregados():
    assert len(TEMAS) == 4, f"esperava 4 temas, achei {len(TEMAS)}: {AVISOS_TEMAS}"
    assert all(len(t.grandes) == 2 for t in TEMAS)
    assert TEMAS[0].nome == "Futebol (exemplo)", TEMAS[0].nome   # prefixo "01 - " removido


@teste
def folha_tem_tamanho_e_dpi_certos():
    for t in TEMAS:
        res = COMP.gerar(pedido(t, semente=1))
        assert res.imagem.size == (2480, 3508), res.imagem.size
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.png"
            res.imagem.save(p, dpi=(300, 300))
            dpi = Image.open(p).info.get("dpi")
            assert dpi and abs(dpi[0] - 300) < 0.01, dpi


@teste
def distancia_minima_entre_contornos_e_margens():
    for t in TEMAS:
        for semente in (1, 2, 3):
            res = COMP.gerar(pedido(t, nome="Paulo André", idade=25, saudacao="feliz", semente=semente))
            polys = poligonos(res)
            assert len(polys) == 12, len(polys)
            for (a, pa), (b, pb) in combinations(polys.items(), 2):
                dist = pa.distance(pb)
                assert dist >= C.GAP_PEQUENOS_MM - 0.05, f"{t.nome}/{semente}: {a} x {b} a {dist:.2f} mm"
            x1, y1, x2, y2 = unary_union(list(polys.values())).bounds
            m = C.MARGEM_MM - 0.05
            assert x1 >= m and y1 >= m and x2 <= C.A4_W_MM - m and y2 <= C.A4_H_MM - m, (t.nome, (x1, y1, x2, y2))


@teste
def borda_branca_de_4mm_em_volta_de_cada_imagem():
    """A imagem visível nunca chega a menos de 4 mm da linha de corte."""
    for t in TEMAS:
        for cel in calcular_layout():
            if cel.tipo not in ("grande", "pequeno"):
                continue
            caminho = t.grandes[cel.indice] if cel.tipo == "grande" else t.pequenos[0]
            peca = COMP._peca(caminho, cel, C.DPI_PADRAO)
            ox, oy = peca.posicao
            alfa = np.asarray(peca.imagem.imagem.getchannel("A")) > C.LIMIAR_ALFA
            sil = peca.silhueta.mascara
            assert sil.any()
            dist = cv2.distanceTransform(sil.astype(np.uint8), cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
            sub = dist[oy:oy + alfa.shape[0], ox:ox + alfa.shape[1]]
            menor = sub[alfa].min() / PX_MM
            assert menor >= C.BORDA_MM - 0.15, f"{t.nome}/{caminho.name}: borda de só {menor:.2f} mm"


@teste
def contorno_segue_a_silhueta_e_nao_um_quadrado():
    t = TEMAS[0]
    res = COMP.gerar(pedido(t, semente=1))
    polys = poligonos(res)
    for cel in calcular_layout():
        if cel.tipo == "pequeno":
            area_celula = cel.w * cel.h
            ocupacao = polys[cel.id].area / area_celula
            assert ocupacao < 0.97, f"{cel.id} ocupa {ocupacao:.0%} da célula (parece um retângulo)"
    # a estrela e o raio têm de deixar bastante espaço vazio dentro da célula
    for cel in calcular_layout():
        if cel.id == "p2":
            assert polys[cel.id].area / (cel.w * cel.h) < 0.85


@teste
def poeira_e_sombra_fraca_sao_ignoradas():
    t = TEMAS[1]   # escudo.png tem 2 pontinhos soltos; estrela.png tem sombra com alfa 18
    for nome in ("escudo.png", "estrela.png"):
        caminho = next(p for p in t.pequenos if p.name == nome)
        cel = next(c for c in calcular_layout() if c.tipo == "pequeno")
        peca = COMP._peca(caminho, cel, C.DPI_PADRAO)
        n_contornos = len(peca.silhueta.contornos)
        assert n_contornos == 1, f"{nome}: {n_contornos} contornos (esperava 1)"
        # imagem final não pode ter pixel visível longe do desenho principal
        alfa = np.asarray(peca.imagem.imagem.getchannel("A"))
        assert (alfa > 0).sum() > 0
    # no escudo sem poeira o recorte encosta nas bordas do desenho: largura ~ proporção do escudo
    img = COMP._peca(next(p for p in t.pequenos if p.name == "escudo.png"), cel, C.DPI_PADRAO).imagem.imagem
    assert img.width / img.height < 0.95, "poeira nos cantos não foi removida (recorte ficou largo demais)"


@teste
def buracos_internos_sao_preenchidos():
    t = TEMAS[0]
    cel = next(c for c in calcular_layout() if c.id == "grande2")        # troféu: alças com buraco
    peca = COMP._peca(t.grandes[1], cel, C.DPI_PADRAO)
    sil = peca.silhueta.mascara
    n, rotulos = cv2.connectedComponents((~sil).astype(np.uint8))
    borda = np.unique(np.concatenate([rotulos[0], rotulos[-1], rotulos[:, 0], rotulos[:, -1]]))
    buracos = [i for i in range(1, n) if i not in borda]      # região vazia que não toca a borda = buraco
    assert not buracos, f"a máscara de corte tem {len(buracos)} buraco(s) interno(s)"
    assert len(peca.silhueta.contornos) == 1
    # a imagem original tem mesmo buracos (espaço dentro das alças), então o teste é significativo
    alfa = np.asarray(peca.imagem.imagem.getchannel("A")) > C.LIMIAR_ALFA
    n2, rot2 = cv2.connectedComponents((~alfa).astype(np.uint8))
    b2 = np.unique(np.concatenate([rot2[0], rot2[-1], rot2[:, 0], rot2[:, -1]]))
    assert [i for i in range(1, n2) if i not in b2], "a imagem de exemplo deveria ter buracos"


@teste
def sorteio_reprodutivel_e_sem_repeticao_seguida():
    pool = [Path(f"{i}.png") for i in range(5)]
    a = sortear_pequenos(pool, 8, random.Random(5))
    b = sortear_pequenos(pool, 8, random.Random(5))
    assert a == b
    assert len(set(a[:5])) == 5, "as 5 imagens deveriam aparecer antes de qualquer repetição"
    assert all(x != y for x, y in zip(a, a[1:])), "mesma imagem em sequência"
    assert sortear_pequenos([pool[0]], 8, random.Random(1)) == [pool[0]] * 8   # 1 imagem só: repete
    r1 = COMP.gerar(pedido(TEMAS[0], semente=1)).escolhas
    r2 = COMP.gerar(pedido(TEMAS[0], semente=2)).escolhas
    assert r1 != r2, "sementes diferentes deveriam dar sorteios diferentes"


@teste
def quebra_de_linha_e_avisos_de_texto():
    t = TEMAS[0]
    curto = COMP.gerar(pedido(t, nome="Maria", idade=5))
    assert curto.escolhas["fita_nome"] == "Maria - 5 anos", curto.escolhas["fita_nome"]
    medio = COMP.gerar(pedido(t, nome="Paulo André", idade=25))
    assert medio.escolhas["fita_nome"] == "Paulo André / 25 anos", medio.escolhas["fita_nome"]
    assert not [a for a in medio.avisos if "Faixa de" in a], medio.avisos
    longo = COMP.gerar(pedido(t, nome="Maria Eduarda Santos Oliveira", idade=10))
    assert any("texto longo demais" in a for a in longo.avisos), longo.avisos
    um = COMP.gerar(pedido(t, nome="Ana", idade=1))
    assert um.escolhas["fita_nome"] == "Ana - 1 ano", um.escolhas["fita_nome"]


@teste
def aviso_de_contraste():
    res = COMP.gerar(pedido(TEMAS[0], faixa_nome="#FFFFFF", letra_nome="#F5F5F5"))
    assert any("parecida" in a for a in res.avisos), res.avisos
    res = COMP.gerar(pedido(TEMAS[0]))
    assert not any("parecida" in a for a in res.avisos), res.avisos


@teste
def cores_do_usuario_valem_mais_que_as_do_tema():
    t = TEMAS[0]
    padrao = COMP.gerar(pedido(t, semente=1)).imagem
    outra = COMP.gerar(pedido(t, semente=1, faixa_nome="#D62839")).imagem
    cel = next(c for c in calcular_layout() if c.id == "fita_nome")
    x, y = round((cel.x + cel.w / 2) * PX_MM), round((cel.y + 6) * PX_MM)
    a, b = padrao.getpixel((x, y)), outra.getpixel((x, y))
    assert a == (11, 110, 79), a            # #0B6E4F do tema.json
    assert b == (214, 40, 57), b


@teste
def linha_de_corte_sempre_desenhada_ao_longo_do_contorno():
    """Em cada uma das 12 peças há traços cinza ao longo do contorno (padrão traço/vazio ~60%)."""
    from shapely.geometry import LineString
    for t in TEMAS:
        res = COMP.gerar(pedido(t, semente=2))
        arr = np.asarray(res.imagem, dtype=np.int16)
        for cid, conts in res.contornos_mm.items():
            total = com_linha = 0
            for cont in conts:
                linha = LineString(list(map(tuple, cont)) + [tuple(cont[0])])
                for d in np.arange(0, linha.length, 1.0):
                    p = linha.interpolate(d)
                    x, y = round(p.x * PX_MM), round(p.y * PX_MM)
                    viz = arr[max(0, y - 2):y + 3, max(0, x - 2):x + 3]
                    total += 1
                    if (np.abs(viz - np.array(C.COR_LINHA)).sum(axis=2) < 150).any():
                        com_linha += 1
            frac = com_linha / max(1, total)
            assert 0.40 <= frac <= 0.90, f"{t.nome}/{cid}: {frac:.0%} do contorno tem linha (esperado ~60%)"


@teste
def contorno_das_letras_fica_dentro_da_area_do_texto():
    from topo_bolo.fita import geometria
    from topo_bolo.layout import dims_fita
    t = TEMAS[0]
    sem = np.asarray(COMP.gerar(pedido(t, nome="Maria", idade=5, semente=1)).imagem, dtype=int)
    com = np.asarray(COMP.gerar(pedido(t, nome="Maria", idade=5, semente=1, contorno_nome="#FF0000",
                                       contorno_saudacao="#00FF00")).imagem, dtype=int)
    vermelho = (com[:, :, 0] > 235) & (com[:, :, 1] < 30) & (com[:, :, 2] < 30)
    verde = (com[:, :, 1] > 235) & (com[:, :, 0] < 30) & (com[:, :, 2] < 30)
    assert ((sem[:, :, 0] > 235) & (sem[:, :, 1] < 30)).sum() < 50, "sem contorno não deveria haver vermelho puro"
    assert vermelho.sum() > 800 and verde.sum() > 400, (int(vermelho.sum()), int(verde.sum()))
    for cid, mascara in (("fita_nome", vermelho), ("fita_saudacao", verde)):
        cel = next(c for c in calcular_layout() if c.id == cid)
        _, _, (ax, ay, aw, ah) = geometria(dims_fita(cid))
        ys, xs = np.where(mascara)
        x0, x1, y0, y1 = xs.min() / PX_MM, xs.max() / PX_MM, ys.min() / PX_MM, ys.max() / PX_MM
        tol = 0.4
        assert x0 >= cel.x + ax - tol and x1 <= cel.x + ax + aw + tol, f"{cid}: contorno passa da área do texto (x)"
        assert y0 >= cel.y + ay - tol and y1 <= cel.y + ay + ah + tol, f"{cid}: contorno passa da área do texto (y)"
    # a letra continua legível por cima do contorno: pixels brancos da letra do nome ainda existem
    assert ((com[:, :, 0] > 245) & (com[:, :, 1] > 245) & (com[:, :, 2] > 245)).sum() > ((sem[:, :, 0] > 245) & (sem[:, :, 1] > 245) & (sem[:, :, 2] > 245)).sum() * 0.5


@teste
def contorno_pode_vir_do_tema_json():
    from dataclasses import replace
    t = replace(TEMAS[0], cores={**TEMAS[0].cores, "contorno_nome": "#FF0000"})
    com = np.asarray(COMP.gerar(pedido(t, semente=1)).imagem, dtype=int)
    assert ((com[:, :, 0] > 235) & (com[:, :, 1] < 30) & (com[:, :, 2] < 30)).sum() > 800


@teste
def imagem_sem_transparencia_gera_aviso_e_vazia_gera_erro():
    from topo_bolo.imagens import preparar_imagem
    with tempfile.TemporaryDirectory() as d:
        opaca = Path(d) / "opaca.png"
        Image.new("RGBA", (400, 400), (200, 30, 30, 255)).save(opaca)
        prep = preparar_imagem(opaca, 425, 300)
        assert prep.aviso and "fundo transparente" in prep.aviso, prep.aviso
        vazia = Path(d) / "vazia.png"
        Image.new("RGBA", (400, 400), (0, 0, 0, 0)).save(vazia)
        try:
            preparar_imagem(vazia, 425, 300)
        except ValueError:
            pass
        else:
            raise AssertionError("imagem totalmente transparente deveria dar erro")


@teste
def fontes_com_acentos():
    assert FONTES and all(f.suporta_acentos for f in FONTES), [f.faltando for f in FONTES]


@teste
def tema_incompleto_e_ignorado_com_aviso():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        (base / "Sem grandes").mkdir()
        Image.new("RGBA", (50, 50), (255, 0, 0, 255)).save(base / "Sem grandes" / "a.png")
        (base / "Ok").mkdir()
        for n in ("grande1.png", "GRANDE2.png", "x.png"):
            Image.new("RGBA", (50, 50), (255, 0, 0, 255)).save(base / "Ok" / n)
        temas, avisos = carregar_temas(base)
        assert [t.nome for t in temas] == ["Ok"], temas
        assert len(avisos) == 1 and "Sem grandes" in avisos[0], avisos


@teste
def verificador_biblioteca_de_exemplo_esta_ok():
    from topo_bolo.verificador import verificar_biblioteca
    rel = verificar_biblioteca(pasta_temas(), pasta_fontes())
    assert rel.erros == 0 and rel.avisos == 0, [(t.nome, [a.mensagem for a in t.achados]) for t in rel.temas]


@teste
def verificador_explica_cada_problema_em_portugues():
    import json
    from topo_bolo.verificador import ERRO, relatorio_em_texto, verificar_biblioteca
    with tempfile.TemporaryDirectory() as d:
        T, F = Path(d) / "temas", Path(d) / "fontes"
        T.mkdir()
        F.mkdir()
        a = T / "Ruim"
        a.mkdir()
        Image.new("RGBA", (300, 300), (255, 255, 255, 255)).save(a / "grande_1.png")    # sem fundo transparente, baixa resolução
        Image.new("RGBA", (400, 400), (0, 0, 0, 0)).save(a / "vazia.png")
        (a / "quebrada.png").write_bytes(b"nao sou png")
        (a / "foto.jpg").write_bytes(b"x")
        (a / "tema.json").write_text(json.dumps({"faixa_nome": "azul"}))
        (T / "Vazio").mkdir()
        rel = verificar_biblioteca(T, F)
        texto = relatorio_em_texto(rel)
        for trecho in ("Faltam imagens grandes", "não tem fundo transparente", "Resolução muito baixa", "A imagem está vazia",
                       "Não consegui abrir esta imagem", "não é PNG", "não é válida", "nenhuma imagem PNG",
                       "Não há nenhuma fonte", "O que fazer"):
            assert trecho in texto, f"faltou: {trecho}\n{texto}"
        assert rel.erros >= 4 and all(a.solucao for t in rel.temas for a in t.achados if a.nivel == ERRO)
        # cor inválida no tema.json não derruba o programa: é ignorada
        b = T / "Ok"
        b.mkdir()
        for n in ("grande_1.png", "grande_2.png", "p.png"):
            Image.new("RGBA", (50, 50), (255, 0, 0, 255)).save(b / n)
        (b / "tema.json").write_text(json.dumps({"faixa_nome": "azul", "letra_nome": "#FFFFFF"}))
        temas, avisos = carregar_temas(T)
        assert [t.nome for t in temas] == ["Ok"] and temas[0].cores == {"letra_nome": "#FFFFFF"}, temas
        assert any("não é válida" in x for x in avisos), avisos


@teste
def verificador_acusa_partes_separadas():
    from topo_bolo.verificador import verificar_imagem
    from PIL import ImageDraw
    with tempfile.TemporaryDirectory() as d:
        im = Image.new("RGBA", (1000, 1000), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        dr.ellipse((50, 50, 400, 400), fill=(200, 30, 30, 255))
        dr.ellipse((700, 700, 950, 950), fill=(30, 30, 200, 255))
        im.save(Path(d) / "duas.png")
        textos = [a.mensagem for a in verificar_imagem(Path(d) / "duas.png", grande=True)]
        assert any("partes separadas" in t for t in textos), textos
        um = Image.new("RGBA", (1000, 1000), (0, 0, 0, 0))
        ImageDraw.Draw(um).ellipse((50, 50, 950, 950), fill=(200, 30, 30, 255))
        um.save(Path(d) / "uma.png")
        assert verificar_imagem(Path(d) / "uma.png", grande=True) == []


print("\nResumo:", sum(1 for _, ok, _ in resultados if ok), "de", len(resultados), "testes passaram")
sys.exit(0 if all(ok for _, ok, _ in resultados) else 1)
