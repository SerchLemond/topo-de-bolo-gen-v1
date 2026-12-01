"""Janela principal (PySide6). Usa o mesmo motor da linha de comando."""
from __future__ import annotations

import random
import sys
import traceback
from pathlib import Path
from typing import Dict, List, Optional

from PIL import Image
from PySide6.QtCore import QObject, QRunnable, QSize, Qt, QThreadPool, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QIcon, QImage, QPainter, QPixmap, QTextDocument
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QColorDialog, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QDialog, QLineEdit, QListView, QListWidget, QListWidgetItem, QMenu, QPushButton, QSizePolicy, QSpinBox,
    QTextBrowser, QToolButton, QVBoxLayout, QWidget, QWidgetAction,
)

from . import config as C
from .cores import PALETA
from .fontes import Fonte, escolher_fonte, listar_fontes
from .paths import pasta_downloads, pasta_fontes, pasta_temas, raiz_app
from .render import Compositor, Pedido
from .salvar import salvar_em_downloads
from .temas import Tema, carregar_temas
from .verificador import relatorio_em_texto, verificar_biblioteca

AZUL = "#2563C9"
ESTILO = f"""
QWidget {{ font-size: 14px; color: #1F2328; }}
#esq, #dir {{ background: #FAFAFB; }}
#meio {{ background: #D9DDE3; }}
QLabel#titulo {{ font-size: 15px; font-weight: 600; }}
QLabel#num {{ background: {AZUL}; color: white; border-radius: 11px; font-weight: 700; font-size: 13px; }}
QLabel#sub {{ font-size: 13px; font-weight: 600; color: #374151; }}
QLabel#dica {{ font-size: 12.5px; color: #4B5563; }}
QLabel#cap {{ font-size: 12.5px; color: #374151; }}
QLineEdit {{ min-height: 36px; border: 1px solid #7A818C; border-radius: 4px; background: white; padding: 0 8px; font-size: 15px; }}
QSpinBox, QComboBox {{ min-height: 36px; font-size: 15px; }}
QComboBox {{ font-weight: 700; }}
QScrollBar:vertical {{ background: #ECEEF1; width: 12px; margin: 0; }}
QScrollBar::handle:vertical {{ background: #B8BEC8; border-radius: 5px; min-height: 30px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
QPushButton, QToolButton {{ min-height: 38px; border: 1px solid #7A818C; border-radius: 4px; background: white; padding: 0 8px; }}
QPushButton:hover, QToolButton:hover {{ background: #F0F4FB; }}
QPushButton:disabled {{ color: #9AA1AC; background: #ECEEF1; }}
QPushButton#seg {{ border-radius: 0; min-height: 38px; }}
QPushButton#seg:checked {{ background: {AZUL}; border-color: {AZUL}; color: white; font-weight: 600; }}
QPushButton#principal {{ min-height: 50px; background: {AZUL}; border-color: #1D4FA8; color: white; font-weight: 700; font-size: 16px; }}
QPushButton#principal:disabled {{ background: #9DB6E3; border-color: #9DB6E3; color: white; }}
QPushButton#link {{ border: 0; background: none; color: #1D4FA8; text-decoration: underline; min-height: 24px; padding: 0; font-size: 13px; }}
QToolButton::menu-indicator {{ image: none; }}
QListWidget {{ border: 0; background: transparent; outline: 0; }}
QListWidget::item {{ border: 1px solid #B8BEC8; border-radius: 6px; background: white; margin: 3px; }}
QListWidget::item:selected {{ border: 2px solid {AZUL}; background: #EAF1FD; color: #1F2328; }}
QLabel#estado {{ border: 1px solid; border-radius: 6px; padding: 10px 12px; font-size: 13.5px; }}
"""
ESTADOS = {
    "ok": "background:#EAF6EE; border-color:#8CC9A3; color:#14532D;",
    "aviso": "background:#FFF4D6; border-color:#E5C15C; color:#6B4E00;",
    "erro": "background:#FDECEC; border-color:#E39A9A; color:#7A1C1C;",
    "info": "background:#EEF1F5; border-color:#B8BEC8; color:#374151;",
}


# ---------------------------------------------------------------- utilidades
def pil_para_pixmap(img: Image.Image) -> QPixmap:
    img = img.convert("RGB")
    qimg = QImage(img.tobytes(), img.width, img.height, 3 * img.width, QImage.Format_RGB888).copy()
    return QPixmap.fromImage(qimg)


def quadrado(cor: Optional[str], tam: int = 22) -> QIcon:
    """Ícone quadrado com a cor (ou riscado, para 'sem contorno')."""
    pm = QPixmap(tam, tam)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QColor(0, 0, 0, 110))
    p.setBrush(QColor(cor) if cor else QColor("white"))
    p.drawRoundedRect(1, 1, tam - 2, tam - 2, 4, 4)
    if not cor:
        p.setPen(QColor("#C0392B"))
        p.drawLine(4, tam - 4, tam - 4, 4)
    p.end()
    return QIcon(pm)


# ---------------------------------------------------------------- botão de cor
class BotaoCor(QToolButton):
    """Botão que mostra a cor atual e abre uma grade de 16 cores (+ 'Outra cor…' e, opcional, 'Sem contorno')."""
    mudou = Signal()

    def __init__(self, rotulo: str, permite_nenhuma: bool = False, parent=None):
        super().__init__(parent)
        self._rotulo = rotulo
        self._cor: Optional[str] = None
        self.setPopupMode(QToolButton.InstantPopup)
        self.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.setIconSize(QSize(22, 22))
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setStyleSheet("text-align:left;")
        menu = QMenu(self)
        caixa = QWidget()
        lay = QVBoxLayout(caixa)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(8)
        if permite_nenhuma:
            b = QPushButton("  Sem contorno")
            b.setIcon(quadrado(None))
            b.setFlat(True)
            b.setStyleSheet("text-align:left; border:0; min-height:30px;")
            b.clicked.connect(lambda: self._escolher(None, True))
            lay.addWidget(b)
        grade = QGridLayout()
        grade.setSpacing(6)
        for i, (nome, hexa) in enumerate(PALETA):
            q = QPushButton()
            q.setToolTip(nome)
            q.setFixedSize(28, 28)
            q.setStyleSheet(f"QPushButton{{background:{hexa}; border:1px solid rgba(0,0,0,110); border-radius:4px; min-height:0;}}"
                            "QPushButton:hover{border:2px solid #2563C9;}")
            q.clicked.connect(lambda _=False, h=hexa: self._escolher(h, True))
            grade.addWidget(q, i // 8, i % 8)
        lay.addLayout(grade)
        mais = QPushButton("  Outra cor…")
        mais.setFlat(True)
        mais.setStyleSheet("text-align:left; border:0; min-height:30px;")
        mais.clicked.connect(self._outra)
        lay.addWidget(mais)
        acao = QWidgetAction(menu)
        acao.setDefaultWidget(caixa)
        menu.addAction(acao)
        self._menu = menu
        self.setMenu(menu)
        self._atualizar()

    def cor(self) -> Optional[str]:
        return self._cor

    def definir(self, cor: Optional[str]) -> None:
        self._cor = cor
        self._atualizar()

    def _atualizar(self) -> None:
        self.setIcon(quadrado(self._cor))
        if self._cor is None and self._rotulo.startswith("Contorno"):
            self.setText("  Sem contorno")
        else:
            self.setText("  " + self._rotulo)

    def _escolher(self, cor: Optional[str], fechar: bool) -> None:
        self._menu.hide()
        self.definir(cor)
        self.mudou.emit()

    def _outra(self) -> None:
        self._menu.hide()
        inicial = QColor(self._cor) if self._cor else QColor("white")
        c = QColorDialog.getColor(inicial, self, "Escolha uma cor")
        if c.isValid():
            self.definir(c.name().upper())
            self.mudou.emit()


# ---------------------------------------------------------------- trabalho em segundo plano
class _Sinais(QObject):
    pronto = Signal(int, object, object)    # id, Resultado | None, erro | None


class _Tarefa(QRunnable):
    def __init__(self, ident: int, compositor: Compositor, pedido: Pedido, salvar: Optional[tuple]):
        super().__init__()
        self.ident, self.compositor, self.pedido, self.salvar = ident, compositor, pedido, salvar
        self.sinais = _Sinais()

    def run(self) -> None:
        try:
            res = self.compositor.gerar(self.pedido)
            if self.salvar:
                nome, idade = self.salvar
                res.caminho = salvar_em_downloads(res.imagem, nome, idade, self.pedido.dpi)   # type: ignore[attr-defined]
            self.sinais.pronto.emit(self.ident, res, None)
        except Exception as exc:                                   # mostrado na janela, não fecha o programa
            traceback.print_exc()
            self.sinais.pronto.emit(self.ident, None, exc)



class _TarefaVerificar(QRunnable):
    def __init__(self):
        super().__init__()
        self.sinais = _Sinais()

    def run(self) -> None:
        try:
            rel = verificar_biblioteca(pasta_temas(), pasta_fontes())
            self.sinais.pronto.emit(0, rel, None)
        except Exception as exc:
            traceback.print_exc()
            self.sinais.pronto.emit(0, None, exc)


class JanelaVerificacao(QDialog):
    """Mostra o relatório do verificador de biblioteca (temas e fontes)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Verificar temas e fontes")
        self.resize(760, 560)
        lay = QVBoxLayout(self)
        self.texto = QTextBrowser()
        self.texto.setStyleSheet("font-family: Consolas, 'DejaVu Sans Mono', monospace; font-size: 13px;")
        self.texto.setPlainText("Conferindo temas e fontes… pode levar alguns segundos.")
        lay.addWidget(self.texto)
        fechar = QPushButton("Fechar")
        fechar.clicked.connect(self.accept)
        lay.addWidget(fechar)
        self._tarefa = _TarefaVerificar()
        self._tarefa.sinais.pronto.connect(self._pronto)
        QThreadPool.globalInstance().start(self._tarefa)

    def _pronto(self, _id, rel, erro) -> None:
        if erro is not None:
            self.texto.setPlainText(f"Não consegui fazer a verificação: {erro}")
        else:
            self.texto.setPlainText(relatorio_em_texto(rel))

# ---------------------------------------------------------------- janela
class Janela(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Topos de Bolo")
        self.setMinimumSize(1100, 680)
        self.resize(1120, 700)
        self.setStyleSheet(ESTILO)

        self.compositor = Compositor()
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)          # uma folha por vez; o cache do motor não é compartilhado
        self._ident = 0
        self._tarefas: Dict[int, _Tarefa] = {}
        self.temas: List[Tema] = []
        self.fontes: List[Fonte] = []
        self.semente = random.randint(0, 99999)
        self._pix: Optional[QPixmap] = None
        self._pasta_salvo: Optional[Path] = None
        self._salvando = False

        self._montar()
        self._timer = QTimer(self, singleShot=True, interval=250)
        self._timer.timeout.connect(self._gerar_previa)
        self.recarregar()

    # ----- construção
    def _titulo(self, n: int, texto: str) -> QHBoxLayout:
        h = QHBoxLayout()
        h.setSpacing(8)
        num = QLabel(str(n))
        num.setObjectName("num")
        num.setFixedSize(22, 22)
        num.setAlignment(Qt.AlignCenter)
        t = QLabel(texto)
        t.setObjectName("titulo")
        h.addWidget(num)
        h.addWidget(t)
        h.addStretch()
        return h

    def _rotulo(self, texto: str, nome: str = "sub") -> QLabel:
        l = QLabel(texto)
        l.setObjectName(nome)
        return l

    def _montar(self) -> None:
        raiz = QHBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(0)

        # --- esquerda
        esq = QWidget()
        esq.setObjectName("esq")
        esq.setFixedWidth(340)
        e = QVBoxLayout(esq)
        e.setContentsMargins(16, 16, 16, 16)
        e.setSpacing(10)
        e.addLayout(self._titulo(1, "Escolha o tema"))
        self.lista = QListWidget()
        self.lista.setViewMode(QListView.IconMode)
        self.lista.setIconSize(QSize(72, 72))
        self.lista.setGridSize(QSize(142, 128))
        self.lista.setResizeMode(QListView.Adjust)
        self.lista.setMovement(QListView.Static)
        self.lista.setWordWrap(True)
        self.lista.setSpacing(0)
        self.lista.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.lista.setFixedHeight(266)
        self.lista.currentRowChanged.connect(self._tema_mudou)
        e.addWidget(self.lista)
        links = QHBoxLayout()
        b1, b2, b3 = QPushButton("Abrir pasta"), QPushButton("Atualizar lista"), QPushButton("Verificar temas")
        for b in (b1, b2, b3):
            b.setObjectName("link")
            b.setCursor(Qt.PointingHandCursor)
        b1.clicked.connect(lambda: self._abrir(pasta_temas()))
        b2.clicked.connect(self.recarregar)
        b3.clicked.connect(lambda: JanelaVerificacao(self).exec())
        links.addWidget(b1)
        links.addStretch()
        links.addWidget(b3)
        links.addStretch()
        links.addWidget(b2)
        e.addLayout(links)
        e.addSpacing(8)
        e.addLayout(self._titulo(2, "Quem faz aniversário?"))
        e.addWidget(self._rotulo("Nome"))
        self.nome = QLineEdit("Maria")
        self.nome.setPlaceholderText("Ex.: Maria")
        self.nome.setMaxLength(60)
        self.nome.textChanged.connect(self._pedir_previa)
        e.addWidget(self.nome)
        e.addWidget(self._rotulo("Idade"))
        linha = QHBoxLayout()
        self.idade = QSpinBox()
        self.idade.setRange(0, 120)
        self.idade.setValue(5)
        self.idade.setFixedWidth(132)
        self.idade.valueChanged.connect(self._idade_mudou)
        linha.addWidget(self.idade)
        linha.addStretch()
        e.addLayout(linha)
        self._idade_mudou(5, previa=False)
        e.addWidget(self._rotulo("Frase da faixa menor"))
        seg = QHBoxLayout()
        seg.setSpacing(0)
        self.grupo = QButtonGroup(self)
        self.frases: Dict[str, QPushButton] = {}
        for chave, texto in (("parabens", C.SAUDACOES["parabens"]), ("feliz", C.SAUDACOES["feliz"])):
            b = QPushButton(texto)
            b.setObjectName("seg")
            b.setCheckable(True)
            self.grupo.addButton(b)
            self.frases[chave] = b
            seg.addWidget(b)
        self.frases["parabens"].setChecked(True)
        self.grupo.setExclusive(True)
        self.grupo.buttonClicked.connect(lambda *_: self._pedir_previa())
        e.addLayout(seg)
        e.addStretch()
        raiz.addWidget(esq)

        # --- meio
        meio = QWidget()
        meio.setObjectName("meio")
        m = QVBoxLayout(meio)
        m.setContentsMargins(20, 20, 20, 12)
        self.previa = QLabel()
        self.previa.setAlignment(Qt.AlignCenter)
        self.previa.setMinimumSize(200, 280)
        self.previa.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        m.addWidget(self.previa, 1)
        cap = self._rotulo("Prévia · folha A4 (210 × 297 mm)", "cap")
        cap.setAlignment(Qt.AlignCenter)
        m.addWidget(cap)
        raiz.addWidget(meio, 1)

        # --- direita
        dire = QWidget()
        dire.setObjectName("dir")
        dire.setFixedWidth(330)
        d = QVBoxLayout(dire)
        d.setContentsMargins(16, 16, 16, 16)
        d.setSpacing(8)
        d.addLayout(self._titulo(3, "Cores das faixas"))
        self.botoes: Dict[str, BotaoCor] = {}
        for sufixo, titulo in (("nome", "Faixa de nome e idade"), ("saudacao", "Faixa da saudação")):
            d.addWidget(self._rotulo(titulo))
            par = QHBoxLayout()
            par.setSpacing(10)
            for chave, rot in (("faixa", "Faixa"), ("letra", "Letra")):
                b = BotaoCor(rot)
                b.mudou.connect(self._pedir_previa)
                self.botoes[f"{chave}_{sufixo}"] = b
                par.addWidget(b)
            d.addLayout(par)
            c = BotaoCor("Contorno das letras", permite_nenhuma=True)
            c.mudou.connect(self._pedir_previa)
            self.botoes[f"contorno_{sufixo}"] = c
            d.addWidget(c)
        d.addSpacing(6)
        d.addLayout(self._titulo(4, "Fonte das letras"))
        self.fonte = QComboBox()
        self.fonte.currentIndexChanged.connect(self._pedir_previa)
        d.addWidget(self.fonte)
        d.addWidget(self._rotulo("O tamanho da letra se ajusta sozinho para caber na faixa.", "dica"))
        d.itemAt(d.count() - 1).widget().setWordWrap(True)
        d.addStretch()
        self.estado = QLabel()
        self.estado.setObjectName("estado")
        self.estado.setWordWrap(True)
        self.estado.setTextFormat(Qt.RichText)
        d.addWidget(self.estado)
        self.abrir = QPushButton("Abrir pasta")
        self.abrir.clicked.connect(lambda: self._abrir(self._pasta_salvo or pasta_downloads()))
        self.abrir.hide()
        d.addWidget(self.abrir)
        emb = QPushButton("Embaralhar enfeites")
        emb.clicked.connect(self._embaralhar)
        d.addWidget(emb)
        self.salvar = QPushButton("Salvar em Downloads")
        self.salvar.setObjectName("principal")
        self.salvar.clicked.connect(self._salvar)
        d.addWidget(self.salvar)
        d.addWidget(self._rotulo("Ao imprimir, escolha tamanho real (100%).", "dica"))
        raiz.addWidget(dire)

    # ----- dados
    def recarregar(self) -> None:
        """Lê de novo as pastas de temas e fontes."""
        antes = self.tema_atual().pasta.name if self.tema_atual() else None
        self.temas, avisos_t = carregar_temas(pasta_temas())
        self.fontes, avisos_f = listar_fontes(pasta_fontes())
        self.lista.blockSignals(True)
        self.lista.clear()
        for t in self.temas:
            it = QListWidgetItem(QIcon(QPixmap(str(t.grandes[0]))), t.nome)
            it.setSizeHint(QSize(136, 122))
            it.setTextAlignment(Qt.AlignHCenter)
            self.lista.addItem(it)
        self.lista.blockSignals(False)

        atual = self.fonte.currentData().nome if self.fonte.currentIndex() >= 0 else None
        self.fonte.blockSignals(True)
        self.fonte.clear()
        for f in self.fontes:
            self.fonte.addItem(f.nome + ("" if f.suporta_acentos else "  (sem acentos)"), f)
        if self.fontes:
            escolhida = next((f for f in self.fontes if f.nome == atual), None) \
                or escolher_fonte(self.fontes, None, raiz_app() / "config.json")
            self.fonte.setCurrentIndex(self.fontes.index(escolhida))
        self.fonte.blockSignals(False)
        self._avisos_pastas = avisos_t + avisos_f

        if self.temas:
            linha = next((i for i, t in enumerate(self.temas) if t.pasta.name == antes), 0)
            self.lista.setCurrentRow(linha)         # dispara _tema_mudou
        else:
            self._mostrar("erro", "<b>Nenhum tema encontrado.</b><br>Coloque pastas com imagens em “temas” "
                                  "e clique em “Atualizar lista”.")
            self.salvar.setEnabled(False)

    def tema_atual(self) -> Optional[Tema]:
        i = self.lista.currentRow() if hasattr(self, "lista") else -1
        return self.temas[i] if 0 <= i < len(self.temas) else None

    def _tema_mudou(self, _linha: int) -> None:
        t = self.tema_atual()
        if not t:
            return
        for chave in ("faixa_nome", "letra_nome", "faixa_saudacao", "letra_saudacao"):
            self.botoes[chave].definir((t.cores.get(chave) or C.CORES_PADRAO[chave]).upper())
        for chave in ("contorno_nome", "contorno_saudacao"):
            v = t.cores.get(chave)
            self.botoes[chave].definir(v.upper() if v else None)
        self._pedir_previa()

    def _idade_mudou(self, v: int, previa: bool = True) -> None:
        self.idade.setSuffix(" ano" if v == 1 else " anos")
        if previa:
            self._pedir_previa()

    def _embaralhar(self) -> None:
        self.semente = (self.semente + 1 + random.randint(0, 9999)) % 100000
        self._pedir_previa_ja()

    # ----- pedido
    def _pedido(self, dpi: int) -> Optional[Pedido]:
        t, nome = self.tema_atual(), " ".join(self.nome.text().split())
        if not t or not nome or self.fonte.currentIndex() < 0:
            return None
        b = self.botoes
        return Pedido(
            tema=t, nome=nome, idade=self.idade.value(), fonte=self.fonte.currentData().caminho,
            saudacao=next(k for k, v in self.frases.items() if v.isChecked()),
            faixa_nome=b["faixa_nome"].cor(), letra_nome=b["letra_nome"].cor(),
            faixa_saudacao=b["faixa_saudacao"].cor(), letra_saudacao=b["letra_saudacao"].cor(),
            contorno_nome=b["contorno_nome"].cor() or "", contorno_saudacao=b["contorno_saudacao"].cor() or "",
            semente=self.semente, dpi=dpi)

    def _pedir_previa(self, *_args) -> None:
        """Agenda a prévia (espera 250 ms sem novas mudanças, para não gerar a cada tecla)."""
        self._timer.start(250)

    def _pedir_previa_ja(self) -> None:
        self._timer.start(0)

    def _gerar_previa(self) -> None:
        if self._salvando:
            self._timer.start(300)
            return
        ped = self._pedido(100)
        if ped is None:
            self.salvar.setEnabled(False)
            if self.tema_atual():
                self._mostrar("info", "<b>Falta o nome</b><br>Digite o nome de quem faz aniversário.")
            return
        self._pasta_salvo = None
        self.abrir.hide()
        self._iniciar(ped, None)

    def _iniciar(self, ped: Pedido, salvar: Optional[tuple]) -> None:
        self._ident += 1
        tarefa = _Tarefa(self._ident, self.compositor, ped, salvar)
        tarefa.sinais.pronto.connect(self._terminou)
        self._tarefas[self._ident] = tarefa
        self.pool.start(tarefa)

    def _terminou(self, ident: int, res, erro) -> None:
        self._tarefas.pop(ident, None)
        salvou = bool(res is not None and hasattr(res, "caminho"))
        if ident != self._ident and not salvou:
            return                                      # resposta antiga: já existe um pedido mais novo
        if erro is not None:
            self._salvando = False
            self.salvar.setEnabled(True)
            self._mostrar("erro", f"<b>Não deu certo</b><br>{erro}")
            return
        if not salvou:
            self._pix = pil_para_pixmap(res.imagem)
            self._ajustar_previa()
        if salvou:
            self._salvando = False
            self.salvar.setEnabled(True)
            self._pasta_salvo = res.caminho.parent
            self._mostrar("ok", f"<b>Salvo em Downloads</b><br>{res.caminho.name.replace('_', '_\u200b')}")
            self.abrir.show()
            return
        self.salvar.setEnabled(True)
        if res.avisos:
            self._mostrar("aviso", "<b>Atenção</b><br>" + "<br>".join(res.avisos))
        else:
            self._mostrar("ok", "<b>Pronto para salvar</b><br>Confira a prévia ao lado.")

    def _salvar(self) -> None:
        ped = self._pedido(C.DPI_PADRAO)
        if ped is None:
            return
        self._salvando = True
        self.salvar.setEnabled(False)
        self._mostrar("info", "<b>Salvando…</b><br>Gerando a folha em alta qualidade.")
        self._iniciar(ped, (ped.nome, ped.idade))

    # ----- apresentação
    def _mostrar(self, tipo: str, html: str) -> None:
        self.estado.setStyleSheet(f"QLabel#estado{{{ESTADOS[tipo]}}}")
        self.estado.setText(html)
        # altura que o texto quebrado em linhas realmente ocupa (o QLabel não conta o preenchimento do estilo)
        doc = QTextDocument()
        doc.setDefaultFont(self.estado.font())
        doc.setHtml(html)
        doc.setTextWidth(298 - 26)
        self.estado.setMinimumHeight(int(doc.size().height()) + 24)

    def _ajustar_previa(self) -> None:
        if self._pix:
            alvo = self.previa.size()
            self.previa.setPixmap(self._pix.scaled(alvo, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, ev) -> None:
        super().resizeEvent(ev)
        self._ajustar_previa()

    def _abrir(self, pasta: Path) -> None:
        pasta.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(pasta)))


def _registrar_erros() -> None:
    """Sem janela preta (programa empacotado) os erros não aparecem em lugar nenhum: guarda num arquivo
    `registro_de_erros.txt` ao lado do programa e mostra uma mensagem simples."""
    import datetime
    from PySide6.QtWidgets import QMessageBox

    def gancho(tipo, valor, tb):
        texto = "".join(traceback.format_exception(tipo, valor, tb))
        try:
            with open(raiz_app() / "registro_de_erros.txt", "a", encoding="utf-8") as f:
                f.write(f"--- {datetime.datetime.now():%Y-%m-%d %H:%M:%S} ---\n{texto}\n")
        except OSError:
            pass
        try:
            QMessageBox.critical(None, "Topos de Bolo", "Algo deu errado dentro do programa.\n\n"
                                 "Os detalhes foram guardados em “registro_de_erros.txt”, na pasta do programa. "
                                 "Mostre esse arquivo para quem cuida do programa.")
        except Exception:
            pass

    sys.excepthook = gancho


def _autoteste(j: "Janela", app: QApplication) -> int:
    """`TopoDeBolo.exe --autoteste`: abre a janela, gera uma prévia, confere as pastas e escreve o resultado em
    `autoteste.txt` (para conferir uma instalação sem precisar clicar em nada)."""
    import time
    limite = time.time() + 120
    while time.time() < limite and (j._pix is None or j._tarefas or j._timer.isActive()):
        app.processEvents()
        time.sleep(0.02)
    ok = j._pix is not None
    linhas = [f"janela: {'ok' if ok else 'FALHOU'}", f"temas: {len(j.temas)}", f"fontes: {len(j.fontes)}",
              f"pasta do programa: {raiz_app()}", f"estado: {j.estado.text()}"]
    (raiz_app() / "autoteste.txt").write_text("\n".join(linhas), encoding="utf-8")
    return 0 if ok else 1


def main() -> int:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    _registrar_erros()
    j = Janela()
    if "--autoteste" in sys.argv:
        return _autoteste(j, app)
    j.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
