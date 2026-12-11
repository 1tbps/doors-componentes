"""Janela principal: barra lateral com as páginas e a área de conteúdo."""

import os

from PyQt6.QtGui import QFont, QIcon, QPen
from PyQt6.QtWidgets import QButtonGroup, QHBoxLayout, QLabel, QMainWindow, QStackedWidget, QVBoxLayout, QWidget

from .. import teclado
from ..progresso import Progresso
from ..som import Sons
from .componentes import Barra, BotaoNav, rotulo
from .estilo import Cores, mix, pintor
from .paginas import PaginaConfig, PaginaInicio, PaginaJogos, PaginaLicoes, PaginaProgresso, PaginaTeste

PAGINAS = [
    ("inicio", "Início", "go-home"),
    ("licoes", "Lições", "input-keyboard"),
    ("teste", "Teste de velocidade", "chronometer"),
    ("jogos", "Jogos", "applications-games"),
    ("progresso", "Progresso", "office-chart-line"),
    ("config", "Configurações", "configure"),
]


def icone_app():
    i = QIcon.fromTheme("org.doors.Digitacao")
    if i.isNull():  # rodando do código-fonte, sem instalar
        i = QIcon(os.path.join(os.path.dirname(__file__), "..", "..", "data", "org.doors.Digitacao.svg"))
    return i


class App:
    """Estado do programa compartilhado pelas páginas."""

    def __init__(self):
        self.progresso = Progresso.carregar()
        self.detectado = teclado.detectar()
        self.sons = Sons(not self.progresso.sons_desligados, not self.progresso.musica_desligada)
        self.ao_mudar = []

    def layout(self):
        return self.progresso.layout if self.progresso.layout in teclado.TODOS else self.detectado[0]

    def progresso_mudou(self):
        for f in self.ao_mudar:
            f()


class Lateral(QWidget):
    """Fundo da barra lateral: um tom acima do fundo da janela, com uma linha à direita."""

    def paintEvent(self, e):
        p = pintor(self)
        c = Cores(self)
        p.fillRect(self.rect(), mix(c.fundo, c.texto, 0.035) if not c.escuro else mix(c.fundo, c.texto, 0.025))
        p.setPen(QPen(c.borda, 1))
        p.drawLine(self.width() - 1, 0, self.width() - 1, self.height())


class Janela(QMainWindow):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.setWindowTitle("Doors Digitação")
        self.setWindowIcon(icone_app())
        self.resize(1180, 800)
        self.setMinimumSize(940, 680)
        raiz = QWidget()
        h = QHBoxLayout(raiz)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)

        lateral = Lateral()
        lateral.setFixedWidth(232)
        lv = QVBoxLayout(lateral)
        lv.setContentsMargins(12, 18, 12, 16)
        lv.setSpacing(4)
        marca = QHBoxLayout()
        marca.setContentsMargins(8, 0, 0, 12)
        icone = QLabel()
        icone.setPixmap(icone_app().pixmap(40, 40))
        marca.addWidget(icone)
        nome = QVBoxLayout()
        nome.setSpacing(0)
        nome.addWidget(rotulo("Digitação", 14, QFont.Weight.Bold, quebra=False))
        nome.addWidget(rotulo("Doors OS", suave=True, quebra=False))
        marca.addLayout(nome, 1)
        lv.addLayout(marca)
        self.grupo = QButtonGroup(self)
        self.botoes = {}
        for chave, texto, ic in PAGINAS:
            b = BotaoNav(texto, ic)
            b.clicked.connect(lambda _=False, k=chave: self.ir(k))
            self.grupo.addButton(b)
            self.botoes[chave] = b
            lv.addWidget(b)
        lv.addStretch(1)
        # nível no rodapé da barra
        self.l_nivel = rotulo("", 10, QFont.Weight.DemiBold, quebra=False)
        self.l_pontos = rotulo("", suave=True, quebra=False)
        self.b_nivel = Barra(altura=6)
        rodape = QVBoxLayout()
        rodape.setContentsMargins(10, 0, 10, 0)
        rodape.setSpacing(4)
        rodape.addWidget(self.l_nivel)
        rodape.addWidget(self.b_nivel)
        rodape.addWidget(self.l_pontos)
        lv.addLayout(rodape)
        h.addWidget(lateral)

        self.pilha = QStackedWidget()
        self.paginas = {
            "inicio": PaginaInicio(app, self.ir),
            "licoes": PaginaLicoes(app),
            "teste": PaginaTeste(app),
            "jogos": PaginaJogos(app),
            "progresso": PaginaProgresso(app),
            "config": PaginaConfig(app, self._layout_mudou),
        }
        for pg in self.paginas.values():
            self.pilha.addWidget(pg)
        h.addWidget(self.pilha, 1)
        self.setCentralWidget(raiz)
        app.ao_mudar.append(self._rodape)
        self._rodape()
        self.atual = None
        self.ir("inicio")

    def _layout_mudou(self):
        pass  # as páginas são refeitas ao serem abertas

    def _rodape(self):
        nivel, atual, falta = self.app.progresso.nivel()
        self.l_nivel.setText(f"Nível {nivel}")
        self.l_pontos.setText(f"{atual} de {falta} pontos")
        self.b_nivel.definir(atual / falta)

    def ir(self, chave, abrir=None):
        if self.atual and self.atual != chave:
            self.paginas[self.atual].ao_esconder()
        self.atual = chave
        self.botoes[chave].setChecked(True)
        pg = self.paginas[chave]
        if abrir is not None and hasattr(pg, "abrir_modo"):
            pg.refazer()
            pg.abrir_modo(abrir)
        else:
            pg.pilha.setCurrentIndex(0)
            pg.refazer()
        self.pilha.setCurrentWidget(pg)

    def changeEvent(self, e):
        if e.type() == e.Type.ActivationChange:
            self.app.sons.janela_ativa(self.isActiveWindow())
        super().changeEvent(e)
