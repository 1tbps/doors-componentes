"""Janela principal: barra lateral com as páginas e a área de conteúdo."""

import copy
import os
import threading
import time

from PyQt6.QtCore import QObject, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices, QFont, QIcon, QPen
from PyQt6.QtWidgets import QButtonGroup, QHBoxLayout, QLabel, QMainWindow, QStackedWidget, QVBoxLayout, QWidget

from .. import teclado
from ..progresso import Conta, Desconectada, ErroConta, Login, Progresso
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
    i = QIcon.fromTheme("org.alpendre.Digitacao")
    if i.isNull():  # rodando do código-fonte, sem instalar
        i = QIcon(os.path.join(os.path.dirname(__file__), "..", "..", "data", "org.alpendre.Digitacao.svg"))
    return i


class Ponte(QObject):
    """Traz para a tela o que terminou em outra thread (a conversa com o Google)."""

    chegou = pyqtSignal(object)

    def __init__(self):
        super().__init__()
        self.chegou.connect(lambda f: f())


class App:
    """Estado do programa compartilhado pelas páginas."""

    def __init__(self):
        self.progresso = Progresso.carregar()
        self.detectado = teclado.detectar()
        self.sons = Sons(not self.progresso.sons_desligados, not self.progresso.musica_desligada)
        self.ao_mudar = []
        self.conta = Conta()
        self.conta_aviso = ""  # o que mostrar em Configurações
        self.ao_mudar_conta = []
        self.login = None
        self._trocando = self._trocar_de_novo = False
        self._ponte = Ponte()
        self._espera = QTimer()
        self._espera.setSingleShot(True)
        self._espera.setInterval(3000)
        self._espera.timeout.connect(self.sincronizar)

    def layout(self):
        return self.progresso.layout if self.progresso.layout in teclado.TODOS else self.detectado[0]

    def progresso_mudou(self):
        for f in self.ao_mudar:
            f()
        if self.conta.ligada():
            self._espera.start()

    # conta Google: a conversa com a internet fica em outra thread, para não travar a tela

    def _conta_mudou(self, aviso):
        self.conta_aviso = aviso
        for f in self.ao_mudar_conta:
            f()

    def _fora_da_tela(self, tarefa, ao_terminar, daemon):
        def rodar():
            try:
                r, erro = tarefa(), None
            except ErroConta as e:
                r, erro = None, e
            except Exception as e:  # resposta inesperada: avisa, sem derrubar o programa
                r, erro = None, ErroConta(f"Resposta inesperada do Google ({type(e).__name__}).")
            try:
                self._ponte.chegou.emit(lambda: ao_terminar(r, erro))
            except RuntimeError:
                pass  # a janela já fechou
        threading.Thread(target=rodar, daemon=daemon).start()

    def entrar(self):
        cliente = Conta.cliente()
        if self.login or not cliente:
            return
        login = self.login = Login(cliente)

        def terminou(t, erro):
            if self.login is not login:
                return  # cancelada
            self.login = None
            if t:
                self.conta.entrou(t)
                self.sincronizar()
            else:
                self._conta_mudou(str(erro) if erro else "A entrada foi cancelada.")
        self._fora_da_tela(login.esperar, terminou, daemon=True)
        QDesktopServices.openUrl(QUrl(login.url))
        self._conta_mudou("Continue no navegador que se abriu.")

    def cancelar_entrada(self):
        if self.login:
            self.login.cancelar()
            self.login = None
            self._conta_mudou("")

    def sair(self):
        self._espera.stop()
        self.conta.sair()
        self._conta_mudou("")

    def sincronizar(self):
        self._espera.stop()
        if not self.conta.ligada():
            return
        if self._trocando:
            self._trocar_de_novo = True
            return
        self._trocando = True
        conta, texto = self.conta, self.conta.para_nuvem(self.progresso)
        copia = copy.copy(conta)  # a pessoa pode sair ou trocar de conta no meio da conversa

        def terminou(r, erro):
            self._trocando = False
            de_novo, self._trocar_de_novo = self._trocar_de_novo, False
            if conta.acesso != copia.acesso:  # saiu (ou trocou de conta) enquanto sincronizava
                if de_novo:
                    self.sincronizar()
                return
            if erro:
                if isinstance(erro, Desconectada):
                    conta.sair()
                self._conta_mudou(str(erro))
                return
            baixados, conta.email = r
            conta.usar_token_de(copia)
            antes = self.progresso.para_texto()
            for t in baixados:
                conta.receber(self.progresso, t)
            conta.salvar()
            if self.progresso.para_texto() != antes:
                self.progresso.salvar()
                for f in self.ao_mudar:
                    f()
            self._conta_mudou("Progresso guardado às " + time.strftime("%H:%M") + ".")
            if de_novo:
                self.sincronizar()
        # não é daemon: ao fechar o programa, o envio em andamento termina
        self._fora_da_tela(lambda: copia.trocar(texto), terminou, daemon=False)
        self._conta_mudou("Sincronizando...")

    def fechar(self):
        if self._espera.isActive():
            self.sincronizar()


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
        self.setWindowTitle("Alpendre Digitação")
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
        nome.addWidget(rotulo("Alpendre OS", suave=True, quebra=False))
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
        app.ao_mudar.append(self._refazer_atual)
        app.sincronizar()

    def _layout_mudou(self):
        pass  # as páginas são refeitas ao serem abertas

    def _refazer_atual(self):
        """Mostra o progresso novo na página aberta, sem interromper uma lição ou jogo."""
        pg = self.paginas[self.atual]
        if self.atual != "config" and pg.pilha.currentIndex() == 0:
            pg.refazer()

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

    def closeEvent(self, e):
        self.app.fechar()
        super().closeEvent(e)

    def changeEvent(self, e):
        if e.type() == e.Type.ActivationChange:
            self.app.sons.janela_ativa(self.isActiveWindow())
        super().changeEvent(e)
