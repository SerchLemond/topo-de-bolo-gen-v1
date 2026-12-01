"""Verificador de biblioteca: confere as pastas de temas e de fontes e explica, em português
simples, o que está errado e o que fazer.

Níveis:
  ERRO   - o tema (ou a fonte) não pode ser usado até corrigir.
  AVISO  - funciona, mas o resultado pode sair feio ou diferente do esperado.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, List, Optional

import cv2
import numpy as np
from PIL import Image

from . import config as C
from .cores import parse_cor
from .fontes import listar_fontes
from .silhueta import _dilatar, remover_fragmentos
from .temas import _CHAVES_COR, nome_de_exibicao

ERRO, AVISO = "erro", "aviso"
OUTRAS_IMAGENS = {".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff"}
PESADO_MB = 15
MIN_PEQUENOS_SEM_REPETIR = 4        # abaixo disso o sorteio repete muito


@dataclass
class Achado:
    nivel: str                      # ERRO ou AVISO
    mensagem: str                   # o que aconteceu
    solucao: str = ""               # o que fazer
    arquivo: str = ""               # arquivo envolvido (se houver)


@dataclass
class RelatorioTema:
    nome: str                       # nome da pasta
    achados: List[Achado] = field(default_factory=list)
    n_grandes: int = 0
    n_pequenos: int = 0

    @property
    def erros(self) -> int:
        return sum(a.nivel == ERRO for a in self.achados)

    @property
    def avisos(self) -> int:
        return sum(a.nivel == AVISO for a in self.achados)


@dataclass
class Relatorio:
    temas: List[RelatorioTema] = field(default_factory=list)
    fontes: RelatorioTema = field(default_factory=lambda: RelatorioTema("Fontes"))
    geral: List[Achado] = field(default_factory=list)

    @property
    def erros(self) -> int:
        return sum(t.erros for t in self.temas) + self.fontes.erros + sum(a.nivel == ERRO for a in self.geral)

    @property
    def avisos(self) -> int:
        return sum(t.avisos for t in self.temas) + self.fontes.avisos + sum(a.nivel == AVISO for a in self.geral)


# ---------------------------------------------------------------- imagens
def _pixels_necessarios(grande: bool) -> int:
    lado = C.LADO_GRANDE_MM if grande else C.LADO_PEQUENO_MM
    return round(lado / 25.4 * C.DPI_PADRAO)


def verificar_imagem(caminho: Path, grande: bool) -> List[Achado]:
    """Confere um PNG: abre, transparência, resolução, pedaços soltos e peso do arquivo."""
    nome = caminho.name
    achados: List[Achado] = []
    try:
        with Image.open(caminho) as im:
            im.load()
            rgba = im.convert("RGBA")
    except Exception:
        return [Achado(ERRO, "Não consegui abrir esta imagem. O arquivo pode estar danificado, ou não ser um PNG de verdade "
                             "(por exemplo, um .jpg que só teve o nome trocado).",
                       "Abra a imagem no editor e salve de novo como PNG.", nome)]

    alfa = np.array(rgba)[:, :, 3]
    visivel = alfa > C.LIMIAR_ALFA
    if not visivel.any():
        return [Achado(ERRO, "A imagem está vazia: todos os pontos dela são transparentes.",
                       "Confira se é o arquivo certo e se o desenho não foi apagado ao remover o fundo.", nome)]

    if caminho.stat().st_size > PESADO_MB * 1024 * 1024:
        achados.append(Achado(AVISO, f"O arquivo é muito pesado ({caminho.stat().st_size / 1024 / 1024:.0f} MB) e deixa a prévia lenta.",
                              "Reduza a imagem no editor; não precisa passar do tamanho indicado para a resolução.", nome))

    if not (alfa <= C.LIMIAR_ALFA).any():
        achados.append(Achado(AVISO, "A imagem não tem fundo transparente (o fundo é uma cor sólida). "
                                     "A linha de corte vai ficar como um retângulo em volta da imagem, e não em volta do desenho.",
                              "Remova o fundo no editor e salve como PNG com transparência.", nome))

    # resolução: usa o tamanho da parte visível (a transparência em volta não conta)
    ys, xs = np.where(visivel)
    lado_px = int(max(xs.max() - xs.min() + 1, ys.max() - ys.min() + 1))
    ideal = _pixels_necessarios(grande)
    if lado_px < ideal * 0.5:
        achados.append(Achado(AVISO, f"Resolução muito baixa: o desenho tem {lado_px} pixels no lado maior e o ideal é pelo menos {ideal}. "
                                     "Vai sair bem pixelado na impressão.",
                              "Procure uma versão maior da imagem.", nome))
    elif lado_px < ideal * 0.85:
        achados.append(Achado(AVISO, f"Resolução um pouco baixa: o desenho tem {lado_px} pixels no lado maior e o ideal é pelo menos {ideal}. "
                                     "Pode sair levemente pixelado.",
                              "Se puder, use uma versão maior da imagem.", nome))

    # pedaços soltos: partes mais distantes que ~8 mm viram contornos de corte separados
    escala = min(1.0, 400 / max(visivel.shape))               # trabalha numa imagem menor, para ser rápido
    peq = visivel
    if escala < 1:
        peq = cv2.resize(visivel.astype(np.uint8), None, fx=escala, fy=escala, interpolation=cv2.INTER_AREA) > 0
    lado_mm = C.LADO_GRANDE_MM if grande else C.LADO_PEQUENO_MM
    mm_por_px = lado_mm / max(1.0, lado_px * escala)           # tamanho real de cada ponto na folha
    peq = remover_fragmentos(peq, max(4.0, C.AREA_MIN_FRAGMENTO_MM2 / (mm_por_px ** 2)))
    raio_px = (C.BORDA_MM + C.RAIO_FECHAR_MM) / mm_por_px
    if peq.any():
        n, _ = cv2.connectedComponents(_dilatar(peq, raio_px).astype(np.uint8), connectivity=8)
        if n - 1 > 1:
            achados.append(Achado(AVISO, f"A imagem tem {n - 1} partes separadas (distantes umas das outras). "
                                         "Cada parte vai ganhar sua própria linha de corte, e fica difícil de recortar.",
                                  "Se foi sem querer, junte as partes numa figura só; se é de propósito, pode ignorar este aviso.", nome))
    return achados


# ---------------------------------------------------------------- temas
def _verificar_json(pasta: Path, rel: RelatorioTema) -> None:
    arq = pasta / "tema.json"
    if not arq.is_file():
        return
    try:
        dados = json.loads(arq.read_text(encoding="utf-8"))
        if not isinstance(dados, dict):
            raise ValueError("não é uma lista de chaves")
    except (OSError, ValueError):
        rel.achados.append(Achado(AVISO, "O arquivo tema.json não pôde ser lido, então o tema usa as cores padrão.",
                                  "Confira se ele tem a forma { \"faixa_nome\": \"#1F5FBF\", ... } (aspas, vírgulas e chaves certas).",
                                  "tema.json"))
        return
    for chave, valor in dados.items():
        if chave not in _CHAVES_COR:
            rel.achados.append(Achado(AVISO, f"No tema.json, “{chave}” não é um nome conhecido e foi ignorado.",
                                      "Os nomes aceitos são: " + ", ".join(_CHAVES_COR) + ".", "tema.json"))
            continue
        try:
            parse_cor(valor)
        except ValueError:
            rel.achados.append(Achado(AVISO, f"No tema.json, a cor de “{chave}” ({valor!r}) não é válida e foi ignorada.",
                                      "Escreva a cor no formato #RRGGBB, por exemplo #1F5FBF.", "tema.json"))


def verificar_tema(pasta: Path, progresso: Optional[Callable[[str], None]] = None) -> RelatorioTema:
    rel = RelatorioTema(nome_de_exibicao(pasta.name))
    arquivos = sorted((p for p in pasta.iterdir() if p.is_file()), key=lambda p: p.name.lower())
    pngs = [p for p in arquivos if p.suffix.lower() == ".png"]
    for p in arquivos:
        if p.suffix.lower() in OUTRAS_IMAGENS:
            rel.achados.append(Achado(AVISO, "Este arquivo não é PNG e o programa não o usa.",
                                      "Abra no editor, remova o fundo e salve como PNG com transparência.", p.name))
    grandes = [p for p in pngs if "grande" in p.stem.lower()]
    pequenos = [p for p in pngs if "grande" not in p.stem.lower()]
    rel.n_grandes, rel.n_pequenos = len(grandes), len(pequenos)

    if not pngs:
        rel.achados.append(Achado(ERRO, "A pasta não tem nenhuma imagem PNG.",
                                  "Coloque aqui 2 imagens grandes (com “grande” no nome, como grande_1.png) e várias pequenas."))
    else:
        if len(grandes) < 2:
            rel.achados.append(Achado(ERRO, f"Faltam imagens grandes: o tema precisa de 2 e tem {len(grandes)}.",
                                      "Escolha as imagens de destaque e coloque “grande” no nome do arquivo (por exemplo, grande_1.png e grande_2.png)."))
        elif len(grandes) > 2:
            usadas = ", ".join(p.name for p in grandes[:2])
            rel.achados.append(Achado(AVISO, f"Tem {len(grandes)} imagens com “grande” no nome, mas só 2 são usadas: {usadas} (as duas primeiras em ordem alfabética).",
                                      "Se quiser outras, troque os nomes. Tire “grande” do nome das que não devem ser destaque."))
        if not pequenos:
            rel.achados.append(Achado(ERRO, "Não há imagens pequenas: todas têm “grande” no nome.",
                                      "Coloque também as imagens dos enfeites pequenos (sem “grande” no nome). Dá para usar de 4 a 10."))
        elif len(pequenos) < MIN_PEQUENOS_SEM_REPETIR:
            rel.achados.append(Achado(AVISO, ("Só há 1 imagem pequena." if len(pequenos) == 1 else f"Só há {len(pequenos)} imagens pequenas.") + " Os 8 enfeites pequenos vão se repetir bastante.",
                                      "Com 4 ou mais imagens pequenas a folha fica mais variada."))

    _verificar_json(pasta, rel)

    for p in pngs:
        if progresso:
            progresso(f"{rel.nome}: {p.name}")
        for a in verificar_imagem(p, "grande" in p.stem.lower()):
            rel.achados.append(a)

    # teste final: monta uma folha de verdade com este tema (só se não há erro até aqui)
    if rel.erros == 0:
        rel.achados.extend(_testar_montagem(pasta, rel.nome))
    return rel


def _testar_montagem(pasta: Path, nome: str) -> List[Achado]:
    from .fontes import listar_fontes as _lf
    from .paths import pasta_fontes
    from .render import Compositor, Pedido
    from .temas import carregar_temas

    fontes, _ = _lf(pasta_fontes())
    if not fontes:
        return []                                   # o problema das fontes é relatado à parte
    temas, _ = carregar_temas(pasta.parent)
    tema = next((t for t in temas if t.pasta == pasta), None)
    if tema is None:
        return [Achado(ERRO, "O programa não conseguiu carregar este tema.", "Confira as mensagens acima.")]
    try:
        Compositor().gerar(Pedido(tema=tema, nome="Teste", idade=5, fonte=fontes[0].caminho, dpi=100))
    except Exception as exc:
        return [Achado(ERRO, f"Ao montar uma folha de teste com este tema deu problema: {exc}",
                       "Veja se alguma imagem está estranha (muito pequena, quase toda transparente) e tente trocá-la.")]
    return []


# ---------------------------------------------------------------- fontes e geral
def verificar_fontes(pasta: Path) -> RelatorioTema:
    rel = RelatorioTema("Fontes")
    if not pasta.is_dir():
        rel.achados.append(Achado(ERRO, "A pasta “fontes” não existe.", "Crie a pasta “fontes” ao lado do programa e coloque nela arquivos .ttf."))
        return rel
    fontes, avisos = listar_fontes(pasta)
    if not fontes:
        rel.achados.append(Achado(ERRO, "Não há nenhuma fonte na pasta “fontes”, então não dá para escrever o nome.",
                                  "Copie para lá um arquivo .ttf ou .otf (veja a pasta fontes_sugeridas)."))
    for f in fontes:
        if f.faltando:
            rel.achados.append(Achado(AVISO, f"A fonte “{f.nome}” não tem estas letras: {f.faltando}. Nomes com elas vão sair com falhas.",
                                      "Prefira outra fonte, ou use esta só se os nomes não tiverem essas letras.", f.caminho.name))
    for a in avisos:
        if a.startswith("Fonte ignorada"):
            rel.achados.append(Achado(AVISO, "Uma fonte não pôde ser aberta e foi ignorada: " + a.split("): ", 1)[0].replace("Fonte ignorada (", "").rstrip(")") + ".",
                                      "O arquivo pode estar danificado. Baixe a fonte de novo."))
    return rel


def verificar_biblioteca(pasta_temas: Path, pasta_fontes: Path,
                         progresso: Optional[Callable[[str], None]] = None) -> Relatorio:
    rel = Relatorio()
    rel.fontes = verificar_fontes(pasta_fontes)
    if not pasta_temas.is_dir():
        rel.geral.append(Achado(ERRO, "A pasta “temas” não existe.", "Crie a pasta “temas” ao lado do programa e coloque uma pasta para cada tema."))
        return rel
    subs = sorted((p for p in pasta_temas.iterdir() if p.is_dir()), key=lambda p: p.name.lower())
    if not subs:
        rel.geral.append(Achado(ERRO, "A pasta “temas” está vazia.", "Crie uma pasta para cada tema (por exemplo, “Flamengo”) e coloque as imagens dentro."))
    for sub in subs:
        rel.temas.append(verificar_tema(sub, progresso))
    return rel


# ---------------------------------------------------------------- texto
def _qtd(n: int, sing: str, plural: str) -> str:
    return f"{n} {sing if n == 1 else plural}"


def _bloco(a: Achado) -> List[str]:
    marca = "ERRO " if a.nivel == ERRO else "AVISO"
    arq = f"[{a.arquivo}] " if a.arquivo else ""
    linhas = [f"   {marca}  {arq}{a.mensagem}"]
    if a.solucao:
        linhas.append(f"            O que fazer: {a.solucao}")
    return linhas


def relatorio_em_texto(rel: Relatorio) -> str:
    L: List[str] = []
    for a in rel.geral:
        L += _bloco(a)
    for t in rel.temas:
        if t.erros:
            situ = "NÃO FUNCIONA"
        elif t.avisos:
            situ = "funciona, com avisos"
        else:
            situ = "tudo certo"
        L.append(f"\n{t.nome}  ({_qtd(t.n_grandes, 'grande', 'grandes')}, {_qtd(t.n_pequenos, 'pequena', 'pequenas')}) — {situ}")
        for a in sorted(t.achados, key=lambda a: a.nivel != ERRO):
            L += _bloco(a)
    L.append("\nFontes — " + ("NÃO FUNCIONA" if rel.fontes.erros else "funciona, com avisos" if rel.fontes.avisos else "tudo certo"))
    for a in sorted(rel.fontes.achados, key=lambda a: a.nivel != ERRO):
        L += _bloco(a)
    L.append("")
    if rel.erros:
        L.append(f"Resultado: {rel.erros} problema(s) para corrigir e {rel.avisos} aviso(s).")
    elif rel.avisos:
        L.append(f"Resultado: nada impede o uso, mas há {rel.avisos} aviso(s) para olhar.")
    else:
        L.append("Resultado: tudo certo! Pode usar a biblioteca.")
    return "\n".join(L).lstrip("\n")
