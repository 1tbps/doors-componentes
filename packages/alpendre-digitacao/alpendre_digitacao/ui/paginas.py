"""Páginas do app: Início, Lições, Teste de velocidade, Jogos, Progresso e Configurações."""

import datetime
import math

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainterPath, QPen
from PyQt6.QtWidgets import (QButtonGroup, QCheckBox, QComboBox, QFrame, QHBoxLayout, QPushButton, QRadioButton,
                             QScrollArea, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget)

from .. import jogo, licoes, teclado
from ..licoes import LICOES
from ..progresso import Conta
from .componentes import Anel, Barra, Cartao, CartaoClicavel, ChipTecla, Fluxo, Numero, rotulo, titulo_pagina
from .atleta import atleta
from .estilo import Cores, alfa, cadeado, caixa, estrela, estrelas, fonte, mix, pintor
from .jogo_tela import FRUTAS, TelaJogo
from .teclado_tela import TecladoTela
from .treino import DURACOES, TelaTreino, nome_tecla


def rolavel(conteudo):
    s = QScrollArea()
    s.setWidgetResizable(True)
    s.setFrameShape(QFrame.Shape.NoFrame)
    s.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    s.setWidget(conteudo)
    s.viewport().setAutoFillBackground(False)
    conteudo.setAutoFillBackground(False)
    return s


class Pagina(QWidget):
    """Página com rolagem e margens padrão. Subclasses preenchem self.corpo em montar()."""

    def __init__(self, app):
        super().__init__()
        self.app = app
        self.pilha = QStackedWidget()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.pilha)
        self.lista = None

    def refazer(self):
        conteudo = QWidget()
        self.corpo = QVBoxLayout(conteudo)
        self.corpo.setContentsMargins(32, 28, 32, 28)
        self.corpo.setSpacing(18)
        self.montar()
        self.corpo.addStretch(1)
        nova = rolavel(conteudo)
        if self.lista is not None:
            self.pilha.removeWidget(self.lista)
            self.lista.deleteLater()
        self.lista = nova
        self.pilha.insertWidget(0, nova)
        self.pilha.setCurrentIndex(0)

    def montar(self):
        pass

    def ao_mostrar(self):
        if self.pilha.currentIndex() == 0:
            self.refazer()

    def ao_esconder(self):
        pass


# ---------------------------------------------------------------------------------------- início

class Boas(QWidget):
    """Faixa de boas-vindas: degradê na cor de destaque com o atleta correndo."""

    def __init__(self, titulo, texto, parent=None):
        super().__init__(parent)
        self.titulo, self.texto = titulo, texto
        self.setMinimumHeight(190)
        self.fase = 0.0
        self.t = QTimer(self, interval=33)
        self.t.timeout.connect(self._anda)
        self.t.start()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(30, 26, 30, 26)
        col = QVBoxLayout()
        col.setSpacing(6)
        self.l_t = rotulo(titulo, 22, QFont.Weight.Bold)
        self.l_s = rotulo(texto)
        self.l_t.setStyleSheet("color: white;")
        self.l_s.setStyleSheet("color: rgba(255,255,255,0.88);")
        col.addWidget(self.l_t)
        col.addWidget(self.l_s)
        col.addSpacing(8)
        self.botoes = QHBoxLayout()
        col.addLayout(self.botoes)
        col.addStretch(1)
        lay.addLayout(col, 3)
        lay.addStretch(2)

    def _anda(self):
        if self.isVisible():
            self.fase += 0.06
            self.update()

    def paintEvent(self, e):
        p = pintor(self)
        c = Cores(self)
        r = QRectF(self.rect())
        g = QLinearGradient(0, 0, r.width(), r.height())
        g.setColorAt(0, c.destaque.darker(125))
        g.setColorAt(1, mix(c.destaque, QColor("#ffffff"), 0.18))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(g)
        p.drawPath(caixa(r, 18))
        # bolhas decorativas
        p.setBrush(alfa(QColor("white"), 0.08))
        p.drawEllipse(QPointF(r.width() * 0.78, -20), 140, 140)
        p.drawEllipse(QPointF(r.width() * 0.95, r.height() + 10), 110, 110)
        # teclinhas flutuando
        p.setFont(fonte(13, QFont.Weight.Bold))
        for k, ch in enumerate("ASDFJK"):
            x = r.width() * (0.58 + 0.042 * k)
            y = r.height() * 0.28 + math.sin(self.fase + k * 0.8) * 8 + (k % 2) * 30
            q = QRectF(x, y, 28, 28)
            p.setBrush(alfa(QColor("white"), 0.18))
            p.drawRoundedRect(q, 7, 7)
            p.setPen(alfa(QColor("white"), 0.85))
            p.drawText(q, Qt.AlignmentFlag.AlignCenter, ch)
            p.setPen(Qt.PenStyle.NoPen)
        # o atleta correndo no lugar, com uma pista embaixo
        p.setBrush(alfa(QColor("white"), 0.16))
        p.drawRoundedRect(QRectF(r.width() * 0.8, r.height() - 26, r.width() * 0.17, 6), 3, 3)
        atleta(p, QPointF(r.width() * 0.885, r.height() - 22), r.height() * 0.8, c.destaque, self.fase * 2.4)


def teclas_dificeis(app):
    """Teclas difíceis do aluno que dá para digitar no layout em uso."""
    l = app.layout()
    return [d for d in app.progresso.teclas_dificeis() if teclado.digitavel(l, d.tecla)]


def lista_teclas(dificeis):
    """Chips das teclas difíceis, cada um com o erro (e "lenta", se demora para achar)."""
    h = QHBoxLayout()
    h.setSpacing(14)
    for d in dificeis:
        col = QVBoxLayout()
        col.setSpacing(2)
        col.addWidget(ChipTecla(nome_tecla(d.tecla), tamanho=34), 0, Qt.AlignmentFlag.AlignHCenter)
        t = f"{d.erro * 100:.0f}% de erro"
        if d.lenta:
            t += "\nlenta"
        legenda = rotulo(t, 9, suave=True, quebra=False)
        legenda.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        col.addWidget(legenda)
        h.addLayout(col)
    h.addStretch(1)
    return h


def botao_treinar(dificeis, acao):
    b = QPushButton(QIcon.fromTheme("media-playback-start"), "Treinar estas teclas")
    b.setMinimumHeight(34)
    teclas = tuple(d.tecla for d in dificeis)
    b.clicked.connect(lambda: acao(("reforco", teclas)))
    return b


class PaginaInicio(Pagina):
    def __init__(self, app, ir):
        super().__init__(app)
        self.ir = ir

    def montar(self):
        pr = self.app.progresso
        hora = datetime.datetime.now().hour
        saud = "Bom dia" if 5 <= hora < 12 else "Boa tarde" if 12 <= hora < 18 else "Boa noite"
        prox = next((i for i in range(len(LICOES)) if pr.resultado(i).estrelas == 0 and pr.liberada(i)), None)
        if pr.licoes_feitas() == 0:
            texto = "Vamos aprender a digitar sem olhar para o teclado. Comece pela primeira lição: leva só alguns minutos."
            botao = "Começar a 1ª lição"
        elif prox is not None:
            texto = f"Você já concluiu {pr.licoes_feitas()} de {len(LICOES)} lições. A próxima é a lição {prox + 1}: {LICOES[prox].titulo}."
            botao = "Continuar"
        else:
            prox = None
            texto = "Você concluiu todas as lições! Que tal um teste de velocidade ou uma partida?"
            botao = "Fazer um teste"
        boas = Boas(f"{saud}!", texto)
        b = QPushButton(botao)
        b.setMinimumHeight(38)
        b.setStyleSheet("QPushButton { background: white; color: #1d2330; border: none; border-radius: 8px; padding: 6px 18px; font-weight: 600; }"
                        "QPushButton:hover { background: #f1f3f7; }")
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        if prox is not None:
            b.clicked.connect(lambda: self.ir("licoes", ("licao", prox)))
        else:
            b.clicked.connect(lambda: self.ir("teste", None))
        boas.botoes.addWidget(b)
        boas.botoes.addStretch(1)
        self.corpo.addWidget(boas)

        nivel, atual, falta = pr.nivel()
        numeros = QHBoxLayout()
        numeros.setSpacing(12)
        cart = Cartao(margens=16)
        cart.lay.setDirection(QVBoxLayout.Direction.LeftToRight)
        anel = Anel(tamanho=74)
        anel.definir(atual / falta, str(nivel), "nível")
        cart.lay.addWidget(anel)
        col = QVBoxLayout()
        col.addStretch(1)
        col.addWidget(rotulo(f"Nível {nivel}", 13, QFont.Weight.DemiBold))
        col.addWidget(rotulo(f"{falta - atual} pontos para o próximo", suave=True))
        col.addStretch(1)
        cart.lay.addLayout(col, 1)
        numeros.addWidget(cart, 3)
        for legenda, valor, icone in (
            ("estrelas nas lições", f"{pr.estrelas_total()} de {len(LICOES) * 3}", "rating"),
            ("recorde no teste (PPM)", str(pr.melhor_ppm_teste() or "—"), "chronometer"),
            ("pontos no total", str(pr.pontos), "games-highscores"),
        ):
            n = Numero(legenda, icone)
            n.definir(valor)
            n.setMinimumHeight(106)
            numeros.addWidget(n, 2)
        self.corpo.addLayout(numeros)

        self.corpo.addWidget(rotulo("Para praticar", 14, QFont.Weight.DemiBold))
        atalhos = QHBoxLayout()
        atalhos.setSpacing(12)
        for titulo, sub, icone, destino in (
            ("Teste de velocidade", "Textos em português, com acentos. Quantas palavras por minuto você digita?", "chronometer", "teste"),
            ("Jogos", "Chuva de palavras, Fatiar palavras e a Corrida contra o relógio.", "applications-games", "jogos"),
            ("Seu progresso", "Estrelas, níveis e a evolução da sua velocidade.", "office-chart-line", "progresso"),
        ):
            atalhos.addWidget(Atalho(titulo, sub, icone, lambda d=destino: self.ir(d, None)), 1)
        self.corpo.addLayout(atalhos)


class Atalho(CartaoClicavel):
    def __init__(self, titulo, sub, icone, acao):
        super().__init__()
        self.titulo, self.sub, self.icone = titulo, sub, QIcon.fromTheme(icone)
        self.clicked.connect(acao)
        self.setMinimumHeight(128)

    def sizeHint(self):
        return QSize(240, 128)

    def paintEvent(self, e):
        p = pintor(self)
        c = Cores(self)
        r = self.fundo(p, c)
        bolha = QRectF(r.left() + 18, r.top() + 18, 40, 40)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(alfa(c.destaque, 0.15))
        p.drawRoundedRect(bolha, 11, 11)
        self.icone.paint(p, bolha.adjusted(9, 9, -9, -9).toRect())
        p.setPen(c.texto)
        p.setFont(fonte(12, QFont.Weight.DemiBold))
        p.drawText(QRectF(r.left() + 72, r.top() + 18, r.width() - 90, 40), Qt.AlignmentFlag.AlignVCenter, self.titulo)
        p.setPen(c.suave)
        p.setFont(fonte(9.5))
        p.drawText(QRectF(r.left() + 18, r.top() + 66, r.width() - 36, r.height() - 76), Qt.TextFlag.TextWordWrap, self.sub)


# ---------------------------------------------------------------------------------------- lições

class CartaoLicao(CartaoClicavel):
    def __init__(self, i, app, acao):
        super().__init__()
        self.i = i
        pr = app.progresso
        self.r = pr.resultado(i)
        self.livre = pr.liberada(i)
        self.feita = self.r.estrelas > 0
        self.proxima = self.livre and not self.feita
        self.li = LICOES[i]
        self.novas = licoes.novas(i, app.layout())
        self.setEnabled(self.livre)
        self.clicked.connect(lambda: acao(i))
        self.setToolTip(self.li.descricao)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, w):
        return 132

    def sizeHint(self):
        return QSize(240, 132)

    def paintEvent(self, e):
        p = pintor(self)
        c = Cores(self)
        r = self.fundo(p, c)
        if self.proxima:
            p.setPen(QPen(c.destaque, 2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(caixa(r.adjusted(1, 1, -1, -1), self.raio - 1))
        # selo com o número
        s = QRectF(r.left() + 16, r.top() + 16, 38, 38)
        p.setPen(Qt.PenStyle.NoPen)
        if not self.livre:
            p.setBrush(c.trilho)
            p.drawEllipse(s)
            cadeado(p, s.adjusted(11, 9, -11, -11), c.suave)
        elif self.feita:
            p.setBrush(c.destaque)
            p.drawEllipse(s)
            p.setPen(c.sobre_destaque)
        else:
            p.setPen(QPen(c.destaque, 2))
            p.setBrush(alfa(c.destaque, 0.12))
            p.drawEllipse(s.adjusted(1, 1, -1, -1))
            p.setPen(c.destaque)
        if self.livre:
            p.setFont(fonte(12, QFont.Weight.Bold))
            p.drawText(s, Qt.AlignmentFlag.AlignCenter, str(self.i + 1))
        p.setPen(c.texto if self.livre else c.suave)
        p.setFont(fonte(12, QFont.Weight.DemiBold))
        p.drawText(QRectF(s.right() + 12, s.top() - 1, r.width() - 90, 22), Qt.AlignmentFlag.AlignVCenter, self.li.titulo)
        p.setFont(fonte(9))
        p.setPen(c.suave)
        if self.r.ppm:
            sub = f"melhor: {self.r.ppm} PPM · {self.r.precisao}%"
        elif self.proxima:
            sub = "próxima lição"
        elif self.livre:
            sub = "ainda não feita"
        else:
            sub = "conclua a anterior"
        p.drawText(QRectF(s.right() + 12, s.top() + 20, r.width() - 90, 20), Qt.AlignmentFlag.AlignVCenter, sub)
        # teclas novas em miniatura
        x = r.left() + 16
        y = r.bottom() - 44
        for ch in self.novas[:6]:
            k = QRectF(x, y, 26, 24)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(mix(c.borda, c.texto, 0.12))
            p.drawRoundedRect(k.translated(0, 2.5), 5, 5)
            p.setBrush(mix(c.cartao, c.destaque, 0.10 if self.livre else 0.0))
            p.setPen(QPen(mix(c.borda, c.destaque, 0.35 if self.livre else 0), 1))
            p.drawRoundedRect(k, 5, 5)
            p.setPen(c.texto if self.livre else c.suave)
            p.setFont(fonte(9.5, QFont.Weight.Bold))
            p.drawText(k, Qt.AlignmentFlag.AlignCenter, ch.upper() if ch.isalpha() else ch)
            x += 30
        if not self.novas:
            p.setPen(c.suave)
            p.setFont(fonte(9))
            p.drawText(QRectF(x, y, r.width() - 120, 24), Qt.AlignmentFlag.AlignVCenter,
                       {"maiusculas": "Shift + letra", "frases": "textos completos"}.get(self.li.tipo, ""))
        # estrelas
        estrelas(p, r.right() - 16 - 3 * 2.3 * 9 + 2, r.bottom() - 40, self.r.estrelas, 9, c)


class PaginaLicoes(Pagina):
    def __init__(self, app):
        super().__init__(app)
        self.treino = TelaTreino(app, self.voltar)
        self.pilha.addWidget(self.treino)

    def montar(self):
        pr = self.app.progresso
        cab = QHBoxLayout()
        cab.addLayout(titulo_pagina("Lições", f"Siga na ordem: cada lição libera a próxima. Teclado: {teclado.NOMES[self.app.layout()]}."), 1)
        feitas = pr.licoes_feitas()
        resumo = QVBoxLayout()
        resumo.addWidget(rotulo(f"{feitas} de {len(LICOES)} concluídas", 10, QFont.Weight.DemiBold))
        b = Barra(altura=8)
        b.setFixedWidth(220)
        b.definir(feitas / len(LICOES), animar=False)
        resumo.addWidget(b)
        cab.addLayout(resumo)
        self.corpo.addLayout(cab)
        dif = teclas_dificeis(self.app)
        if dif:
            cart = Cartao(margens=16)
            cart.lay.setDirection(QVBoxLayout.Direction.LeftToRight)
            col = QVBoxLayout()
            col.addWidget(rotulo("Teclas que precisam de atenção", 12, QFont.Weight.DemiBold))
            col.addWidget(rotulo("Um treino curto com elas ajuda a errar menos nas lições.", suave=True))
            cart.lay.addLayout(col, 1)
            cart.lay.addLayout(lista_teclas(dif[:4]))
            cart.lay.addWidget(botao_treinar(dif, self.abrir_modo), 0, Qt.AlignmentFlag.AlignVCenter)
            self.corpo.addWidget(cart)
        grupos = []
        for i, li in enumerate(LICOES):
            if not grupos or grupos[-1][0] != li.grupo:
                grupos.append((li.grupo, []))
            grupos[-1][1].append(i)
        for nome, idx in grupos:
            est = sum(pr.resultado(i).estrelas for i in idx)
            h = QHBoxLayout()
            h.addWidget(rotulo(nome, 13, QFont.Weight.DemiBold, quebra=False))
            h.addStretch(1)
            h.addWidget(rotulo(f"★ {est} de {len(idx) * 3}", suave=True, quebra=False))
            self.corpo.addSpacing(4)
            self.corpo.addLayout(h)
            grade = QWidget()
            f = Fluxo(grade, largura_min=250)
            for i in idx:
                f.addWidget(CartaoLicao(i, self.app, self.abrir))
            self.corpo.addWidget(grade)

    def abrir(self, i):
        self.abrir_modo(("licao", i))

    def abrir_modo(self, modo):
        self.pilha.setCurrentWidget(self.treino)
        self.treino.abrir(modo)

    def voltar(self):
        self.treino.parar()
        self.refazer()

    def ao_esconder(self):
        self.treino.parar()


# ---------------------------------------------------------------------------------------- teste

class CartaoDuracao(CartaoClicavel):
    def __init__(self, seg, nome, recomendado, acao):
        super().__init__()
        self.seg, self.nome, self.recomendado = seg, nome, recomendado
        self.clicked.connect(lambda: acao(seg))
        self.setMinimumHeight(150)

    def sizeHint(self):
        return QSize(220, 150)

    def paintEvent(self, e):
        p = pintor(self)
        c = Cores(self)
        r = self.fundo(p, c)
        # mostrador de relógio com a fatia do tempo
        centro = QPointF(r.center().x(), r.top() + 58)
        raio = 32
        p.setPen(QPen(c.trilho, 7))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(centro, raio, raio)
        p.setPen(QPen(c.destaque, 7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(QRectF(centro.x() - raio, centro.y() - raio, raio * 2, raio * 2), 90 * 16, -int(360 * 16 * self.seg / 120))
        p.setPen(c.texto)
        p.setFont(fonte(11, QFont.Weight.Bold))
        p.drawText(QRectF(centro.x() - raio, centro.y() - raio, raio * 2, raio * 2), Qt.AlignmentFlag.AlignCenter,
                   f"{self.seg}s" if self.seg < 60 else f"{self.seg // 60}min")
        p.setFont(fonte(12, QFont.Weight.DemiBold))
        p.drawText(QRectF(r.left(), r.top() + 100, r.width(), 22), Qt.AlignmentFlag.AlignCenter, self.nome)
        if self.recomendado:
            p.setFont(fonte(8, QFont.Weight.Bold))
            selo = QRectF(r.right() - 104, r.top() + 10, 94, 20)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(c.destaque)
            p.drawRoundedRect(selo, 10, 10)
            p.setPen(c.sobre_destaque)
            p.drawText(selo, Qt.AlignmentFlag.AlignCenter, "RECOMENDADO")


class Grafico(QWidget):
    """Evolução do PPM nos testes: linha com área preenchida na cor de destaque."""

    def __init__(self, testes, parent=None):
        super().__init__(parent)
        self.testes = testes
        self.setMinimumHeight(210)

    def paintEvent(self, e):
        p = pintor(self)
        c = Cores(self)
        r = QRectF(self.rect()).adjusted(44, 14, -16, -30)
        dados = [t.ppm for t in self.testes]
        topo = max(10, max(dados)) * 1.2
        topo = math.ceil(topo / 10) * 10
        p.setFont(fonte(8))
        for k in range(5):
            y = r.bottom() - r.height() * k / 4
            p.setPen(QPen(c.trilho, 1))
            p.drawLine(QPointF(r.left(), y), QPointF(r.right(), y))
            p.setPen(c.suave)
            p.drawText(QRectF(0, y - 8, r.left() - 8, 16), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, f"{topo * k / 4:.0f}")
        n = len(dados)
        pts = [QPointF(r.left() + (r.width() * i / max(1, n - 1) if n > 1 else r.width() / 2), r.bottom() - r.height() * v / topo)
               for i, v in enumerate(dados)]
        if n > 1:
            area = QPainterPath()
            area.moveTo(pts[0].x(), r.bottom())
            for q in pts:
                area.lineTo(q)
            area.lineTo(pts[-1].x(), r.bottom())
            area.closeSubpath()
            g = QLinearGradient(0, r.top(), 0, r.bottom())
            g.setColorAt(0, alfa(c.destaque, 0.35))
            g.setColorAt(1, alfa(c.destaque, 0.02))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(g)
            p.drawPath(area)
            linha = QPainterPath()
            linha.moveTo(pts[0])
            for q in pts[1:]:
                linha.lineTo(q)
            p.setPen(QPen(c.destaque, 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(linha)
        melhor = max(range(n), key=lambda i: dados[i])
        for i, q in enumerate(pts):
            p.setPen(QPen(c.cartao, 2))
            p.setBrush(c.ouro if i == melhor else c.destaque)
            p.drawEllipse(q, 5 if i == melhor else 4, 5 if i == melhor else 4)
        p.setPen(c.suave)
        p.setFont(fonte(8))
        for i in (0, n - 1) if n > 1 else (0,):
            p.drawText(QRectF(pts[i].x() - 40, r.bottom() + 8, 80, 16), Qt.AlignmentFlag.AlignCenter, self.testes[i].data)


class PaginaTeste(Pagina):
    def __init__(self, app):
        super().__init__(app)
        self.treino = TelaTreino(app, self.voltar)
        self.pilha.addWidget(self.treino)

    def montar(self):
        pr = self.app.progresso
        self.corpo.addLayout(titulo_pagina("Teste de velocidade", "Textos em português, com acentos e pontuação. O tempo começa na primeira tecla."))
        h = QHBoxLayout()
        h.setSpacing(12)
        for seg, nome in DURACOES:
            h.addWidget(CartaoDuracao(seg, nome, seg == 60, self.abrir), 1)
        self.corpo.addLayout(h)
        if pr.testes:
            numeros = QHBoxLayout()
            ult = pr.testes[-1]
            media = sum(t.ppm for t in pr.testes[-5:]) / len(pr.testes[-5:])
            for legenda, valor, icone in (("recorde (PPM)", str(pr.melhor_ppm_teste()), "games-highscores"),
                                          ("último teste (PPM)", str(ult.ppm), "chronometer"),
                                          ("média dos últimos 5", f"{media:.0f}", "office-chart-line"),
                                          ("precisão do último", f"{ult.precisao}%", "games-hint")):
                n = Numero(legenda, icone)
                n.definir(valor)
                numeros.addWidget(n)
            self.corpo.addLayout(numeros)
            cart = Cartao()
            cart.lay.addWidget(rotulo("Sua evolução", 13, QFont.Weight.DemiBold))
            cart.lay.addWidget(Grafico(pr.testes))
            self.corpo.addWidget(cart)
        else:
            cart = Cartao()
            cart.lay.addWidget(rotulo("Faça seu primeiro teste: o resultado e a sua evolução aparecem aqui.", suave=True))
            self.corpo.addWidget(cart)

    def abrir(self, seg):
        self.abrir_modo(("teste", seg))

    def abrir_modo(self, modo):
        self.pilha.setCurrentWidget(self.treino)
        self.treino.abrir(modo)

    def voltar(self):
        self.treino.parar()
        self.refazer()

    def ao_esconder(self):
        self.treino.parar()


# ---------------------------------------------------------------------------------------- jogos

def desenhar_capa(p, r, modo, c, fase):
    """Ilustração de cada jogo (cartões da página Jogos)."""
    p.save()
    p.setClipPath(caixa(r, 14))
    p.setPen(Qt.PenStyle.NoPen)
    if modo == jogo.CHUVA:
        g = QLinearGradient(0, r.top(), 0, r.bottom())
        g.setColorAt(0, QColor("#0b1020"))
        g.setColorAt(1, mix(QColor("#1b2747"), c.destaque, 0.35))
        p.fillRect(r, g)
        p.setBrush(alfa(QColor("white"), 0.5))
        for k in range(26):
            p.drawEllipse(QPointF(r.left() + ((k * 7919) % 1000) / 1000 * r.width(), r.top() + ((k * 104729) % 1000) / 1000 * r.height() * 0.7), 1, 1)
        p.setFont(fonte(12, QFont.Weight.Bold))
        for k, (w, fx, fy) in enumerate((("casa", 0.15, 0.25), ("teclado", 0.5, 0.45), ("sol", 0.78, 0.2), ("lição", 0.3, 0.68))):
            y = r.top() + r.height() * fy + math.sin(fase + k) * 4
            x = r.left() + r.width() * fx
            p.setBrush(alfa(c.destaque, 0.6) if k == 1 else alfa(QColor("white"), 0.1))
            p.drawRoundedRect(QRectF(x - 8, y - 18, 16 + len(w) * 9.5, 26), 13, 13)
            p.setPen(QColor("#ffd257") if k == 1 else QColor("white"))
            p.drawText(QPointF(x, y), w)
            p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c.destaque)
        p.drawRect(QRectF(r.left(), r.bottom() - 6, r.width(), 6))
    elif modo == jogo.FATIAR:
        g = QLinearGradient(0, r.top(), 0, r.bottom())
        g.setColorAt(0, QColor("#2b1d4e"))
        g.setColorAt(0.6, QColor("#c2456b"))
        g.setColorAt(1, QColor("#ffb26b"))
        p.fillRect(r, g)
        p.setFont(fonte(12, QFont.Weight.Bold))
        for k, (w, fx, fy, ang) in enumerate((("maçã", 0.2, 0.55, -12), ("uva", 0.52, 0.3, 8), ("pera", 0.78, 0.6, -5))):
            cor = QColor(FRUTAS[(k * 2) % len(FRUTAS)])
            p.save()
            p.translate(r.left() + r.width() * fx, r.top() + r.height() * fy + math.sin(fase + k) * 5)
            p.rotate(ang)
            p.setBrush(cor)
            pill = QRectF(-34, -16, 68, 30)
            p.drawRoundedRect(pill, 15, 15)
            p.setPen(QColor("#1d1030"))
            p.drawText(pill, Qt.AlignmentFlag.AlignCenter, w)
            p.restore()
            p.setPen(Qt.PenStyle.NoPen)
        p.setPen(QPen(alfa(QColor("white"), 0.9), 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(r.left() + r.width() * 0.38, r.top() + r.height() * 0.15), QPointF(r.left() + r.width() * 0.66, r.top() + r.height() * 0.48))
    else:
        g = QLinearGradient(0, r.top(), 0, r.bottom())
        g.setColorAt(0, QColor("#7cc6ff"))
        g.setColorAt(1, QColor("#e4f6ff"))
        p.fillRect(r, g)
        chao = r.top() + r.height() * 0.72
        p.setBrush(QColor("#7cc57a"))
        cam = QPainterPath()
        cam.moveTo(r.left(), chao)
        for i in range(21):
            x = r.left() + r.width() * i / 20
            cam.lineTo(x, chao - 18 - 14 * math.sin(i * 0.7))
        cam.lineTo(r.right(), chao)
        cam.closeSubpath()
        p.drawPath(cam)
        p.setBrush(QColor("#d9825b"))
        p.drawRect(QRectF(r.left(), chao, r.width(), r.height()))
        # bandeira
        fx = r.right() - 34
        p.setBrush(QColor("#555"))
        p.drawRect(QRectF(fx, chao - 50, 3, 50))
        for i in range(3):
            for k in range(2):
                p.setBrush(QColor("#222") if (i + k) % 2 else QColor("white"))
                p.drawRect(QRectF(fx + 3 + i * 7, chao - 50 + k * 7, 7, 7))
        atleta(p, QPointF(r.left() + r.width() * 0.35, chao + 18), r.height() * 0.66, c.destaque, fase * 3)
    p.restore()


class CartaoModo(CartaoClicavel):
    def __init__(self, modo, app, acao):
        super().__init__(raio=16)
        self.modo = modo
        pr = app.progresso
        fases = jogo.FASES[modo]
        self.est = sum(pr.fase(i, modo) for i in range(len(fases)))
        self.total = len(fases) * 3
        self.fase = 0.0
        self.clicked.connect(lambda: acao(modo))
        self.setMinimumHeight(270)
        t = QTimer(self, interval=40)
        t.timeout.connect(self._anda)
        t.start()

    def _anda(self):
        if self.isVisible():
            self.fase += 0.08
            self.update()

    def sizeHint(self):
        return QSize(260, 270)

    def paintEvent(self, e):
        p = pintor(self)
        c = Cores(self)
        r = self.fundo(p, c)
        capa = QRectF(r.left() + 8, r.top() + 8, r.width() - 16, 140)
        desenhar_capa(p, capa, self.modo, c, self.fase)
        p.setPen(c.texto)
        p.setFont(fonte(13, QFont.Weight.Bold))
        p.drawText(QRectF(r.left() + 18, capa.bottom() + 10, r.width() - 36, 24), Qt.AlignmentFlag.AlignVCenter, jogo.NOMES_MODOS[self.modo])
        p.setPen(c.suave)
        p.setFont(fonte(9))
        p.drawText(QRectF(r.left() + 18, capa.bottom() + 36, r.width() - 36, 48), Qt.TextFlag.TextWordWrap, jogo.DESCRICOES_MODOS[self.modo])
        p.setPen(c.texto)
        p.setFont(fonte(9, QFont.Weight.DemiBold))
        p.drawText(QRectF(r.left() + 18, r.bottom() - 30, 200, 20), Qt.AlignmentFlag.AlignVCenter, f"★ {self.est} de {self.total} estrelas")


class CartaoFase(CartaoClicavel):
    def __init__(self, modo, i, app, acao):
        super().__init__()
        self.modo, self.i = modo, i
        pr = app.progresso
        if i is None:
            self.titulo, self.sub = "Sem fim", f"Fica cada vez mais rápido · recorde: {pr.recorde(modo)}"
            self.livre, self.est = True, None
        else:
            f = jogo.FASES[modo][i]
            self.titulo = f"{i + 1}. {f.nome}"
            self.livre = pr.fase_liberada(i, modo)
            if f.meta:
                meta = f"acerte {f.meta}"
            elif modo == jogo.CORRIDA:
                meta = f"meta {jogo.meta_corrida(i, pr.dificuldade)} PPM"
            else:
                meta = ""
            self.sub = f"{f.descricao}" + (f" · {meta}" if meta else "") if self.livre else "passe a fase anterior"
            self.est = pr.fase(i, modo)
        self.setEnabled(self.livre)
        self.clicked.connect(lambda: acao(modo, i))

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, w):
        return 104

    def sizeHint(self):
        return QSize(220, 104)

    def paintEvent(self, e):
        p = pintor(self)
        c = Cores(self)
        r = self.fundo(p, c)
        p.setPen(c.texto if self.livre else c.suave)
        p.setFont(fonte(12, QFont.Weight.DemiBold))
        p.drawText(QRectF(r.left() + 16, r.top() + 12, r.width() - 50, 24), Qt.AlignmentFlag.AlignVCenter, self.titulo)
        if not self.livre:
            cadeado(p, QRectF(r.right() - 34, r.top() + 14, 18, 20), c.suave)
        p.setPen(c.suave)
        p.setFont(fonte(9))
        p.drawText(QRectF(r.left() + 16, r.top() + 36, r.width() - 32, 34), Qt.TextFlag.TextWordWrap, self.sub)
        if self.est is not None:
            estrelas(p, r.left() + 16, r.bottom() - 30, self.est, 9, c)
        else:
            p.setPen(c.destaque)
            p.setFont(fonte(18, QFont.Weight.Bold))
            p.drawText(QRectF(r.left() + 16, r.bottom() - 36, 40, 28), Qt.AlignmentFlag.AlignVCenter, "∞")


class PaginaJogos(Pagina):
    def __init__(self, app):
        super().__init__(app)
        self.modo = None
        self.tela = TelaJogo(app, self.voltar)
        self.pilha.addWidget(self.tela)

    def montar(self):
        if self.modo is None:
            self.corpo.addLayout(titulo_pagina("Jogos", "Treine brincando. Cada jogo tem fases que ficam mais difíceis; passe uma para liberar a próxima."))
            h = QHBoxLayout()
            h.setSpacing(14)
            for m in (jogo.CHUVA, jogo.FATIAR, jogo.CORRIDA):
                h.addWidget(CartaoModo(m, self.app, self.escolher), 1)
            self.corpo.addLayout(h)
            return
        topo = QHBoxLayout()
        from PyQt6.QtWidgets import QToolButton
        b = QToolButton()
        b.setIcon(QIcon.fromTheme("go-previous"))
        b.setText("Jogos")
        b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        b.setAutoRaise(True)
        b.clicked.connect(lambda: self.escolher(None))
        topo.addWidget(b)
        topo.addLayout(titulo_pagina(jogo.NOMES_MODOS[self.modo], jogo.DESCRICOES_MODOS[self.modo]), 1)
        self.corpo.addLayout(topo)
        modo = self.modo

        class Capa(QWidget):
            def __init__(s):
                super().__init__()
                s.f = 0.0
                s.t = QTimer(s, interval=40)
                s.t.timeout.connect(s.anda)
                s.t.start()

            def anda(s):
                if s.isVisible():
                    s.f += 0.08
                    s.update()

            def paintEvent(s, e):
                p = pintor(s)
                desenhar_capa(p, QRectF(s.rect()), modo, Cores(s), s.f)
        cp = Capa()
        cp.setFixedHeight(150)
        self.corpo.addWidget(cp)
        self.corpo.addLayout(self._escolha_dificuldade())
        grade = QWidget()
        f = Fluxo(grade, largura_min=220)
        for i in range(len(jogo.FASES[self.modo])):
            f.addWidget(CartaoFase(self.modo, i, self.app, self.jogar))
        if self.modo != jogo.CORRIDA:
            f.addWidget(CartaoFase(self.modo, None, self.app, self.jogar))
        self.corpo.addWidget(grade)

    def _escolha_dificuldade(self):
        """Fácil / Normal / Difícil, antes de escolher a fase; fica guardado para a próxima vez."""
        h = QHBoxLayout()
        h.setSpacing(6)
        h.addWidget(rotulo("Dificuldade:", 11, QFont.Weight.DemiBold))
        h.addSpacing(4)
        if getattr(self, "_grupo_dif", None) is not None:
            self._grupo_dif.deleteLater()  # a página é refeita a cada troca
        grupo = self._grupo_dif = QButtonGroup(self)
        grupo.setExclusive(True)
        dicas = {jogo.MUITO_FACIL: "Bem devagar, para quem está começando",
                 jogo.FACIL: "Um pouco mais rápido",
                 jogo.NORMAL: "Ritmo de quem já digita sem olhar o teclado",
                 jogo.DIFICIL: "Rápido, com mais palavras ao mesmo tempo",
                 jogo.MUITO_DIFICIL: "Para quem digita muito rápido"}
        atual = self.app.progresso.dificuldade
        for d in jogo.DIFICULDADES:
            b = QPushButton(jogo.NOMES_DIFICULDADES[d])
            b.setCheckable(True)
            b.setChecked(d == atual)
            b.setToolTip(dicas[d])
            b.setMinimumWidth(96)
            b.setMinimumHeight(30)
            # o escolhido fica na cor de destaque, para não ter dúvida
            b.setStyleSheet("QPushButton { border: 1px solid palette(mid); border-radius: 8px; padding: 4px 14px;"
                            " background: palette(button); }"
                            "QPushButton:hover { border-color: palette(highlight); }"
                            "QPushButton:checked { background: palette(highlight); color: palette(highlighted-text);"
                            " border-color: palette(highlight); font-weight: 600; }")
            b.clicked.connect(lambda _=False, d=d: self._mudar_dificuldade(d))
            grupo.addButton(b)
            h.addWidget(b)
        h.addStretch(1)
        return h

    def _mudar_dificuldade(self, d):
        pr = self.app.progresso
        if pr.dificuldade == d:
            return
        pr.dificuldade = d
        pr.salvar()
        self.refazer()

    def escolher(self, modo):
        self.modo = modo
        self.refazer()

    def jogar(self, modo, fase):
        self.pilha.setCurrentWidget(self.tela)
        self.tela.abrir(modo, fase)

    def voltar(self):
        self.tela.parar()
        self.refazer()

    def ao_esconder(self):
        self.tela.parar()


# ---------------------------------------------------------------------------------------- progresso

class MapaEstrelas(QWidget):
    """Uma bolinha por lição, com as estrelas ganhas."""

    def __init__(self, app, parent=None):
        super().__init__(parent)
        self.app = app
        self.setMinimumHeight(110)

    def paintEvent(self, e):
        p = pintor(self)
        c = Cores(self)
        pr = self.app.progresso
        n = len(LICOES)
        larg = self.width() / n
        for i in range(n):
            cx = larg * (i + 0.5)
            est = pr.resultado(i).estrelas
            raio = min(16.0, larg * 0.36)
            if i > 0:
                p.setPen(QPen(c.destaque if est else c.trilho, 3))
                p.drawLine(QPointF(cx - larg + raio, 30), QPointF(cx - raio, 30))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(c.destaque if est else c.trilho)
            p.drawEllipse(QPointF(cx, 30), raio, raio)
            p.setPen(c.sobre_destaque if est else c.suave)
            p.setFont(fonte(8.5, QFont.Weight.Bold))
            p.drawText(QRectF(cx - raio, 30 - raio, raio * 2, raio * 2), Qt.AlignmentFlag.AlignCenter, str(i + 1))
            for k in range(3):
                estrela(p, QPointF(cx, 62 + k * 13), 5, 1.0 if k < est else 0.0, c, contorno=False)


class PaginaProgresso(Pagina):
    def __init__(self, app):
        super().__init__(app)
        self.treino = TelaTreino(app, self.voltar)
        self.pilha.addWidget(self.treino)

    def abrir_modo(self, modo):
        self.pilha.setCurrentWidget(self.treino)
        self.treino.abrir(modo)

    def voltar(self):
        self.treino.parar()
        self.refazer()

    def ao_esconder(self):
        self.treino.parar()

    def _cartao_teclas(self):
        pr = self.app.progresso
        l = self.app.layout()
        cart = Cartao()
        cart.lay.addWidget(rotulo("Teclas que precisam de atenção", 13, QFont.Weight.DemiBold))
        dif = teclas_dificeis(self.app)
        if not pr.teclas:
            cart.lay.addWidget(rotulo("Faça algumas lições ou testes: aqui vão aparecer as teclas em que você mais erra, "
                                      "com exercícios para cada uma.", suave=True))
            return cart
        if dif:
            cart.lay.addWidget(rotulo("As teclas em que você mais erra ou demora para achar, contando só as tentativas "
                                      "mais recentes. Treine e veja a lista mudar.", suave=True))
            h = QHBoxLayout()
            h.addLayout(lista_teclas(dif), 1)
            h.addWidget(botao_treinar(dif, self.abrir_modo), 0, Qt.AlignmentFlag.AlignVCenter)
            cart.lay.addLayout(h)
        else:
            cart.lay.addWidget(rotulo("Nenhuma tecla está dando trabalho: você erra pouco em todas. Continue assim!", suave=True))
        # mapa do teclado: erro de cada tecla física (acentos contam na tecla do acento e na da letra)
        soma = {}
        for k, (vezes, erros, _, _) in pr.teclas.items():
            for ps in teclado.passos(l, k):
                if ps.fileira < 4:
                    v = soma.setdefault((ps.fileira, ps.coluna), [0, 0])
                    v[0] += vezes
                    v[1] += erros
        # cor a partir de 3% de erro; vermelho forte com 15% ou mais
        calor = {pos: min(1.0, (e / v - 0.03) / 0.12) for pos, (v, e) in soma.items() if v >= 10 and e / v >= 0.03}
        mapa = TecladoTela()
        mapa.definir_calor(l, calor)
        cart.lay.addWidget(mapa)
        cart.lay.addWidget(rotulo("Quanto mais vermelha a tecla, mais erros (vermelho forte: 15% ou mais). "
                                  "Sem cor: menos de 3% de erro ou ainda pouco usada.", suave=True))
        return cart

    def montar(self):
        pr = self.app.progresso
        self.corpo.addLayout(titulo_pagina("Progresso", "Tudo fica guardado só neste computador, para cada usuário."))
        nivel, atual, falta = pr.nivel()
        h = QHBoxLayout()
        h.setSpacing(12)
        cart = Cartao(margens=20)
        cart.lay.setDirection(QVBoxLayout.Direction.LeftToRight)
        anel = Anel(tamanho=110)
        anel.definir(atual / falta, str(nivel), "nível")
        cart.lay.addWidget(anel)
        col = QVBoxLayout()
        col.addStretch(1)
        col.addWidget(rotulo(f"Nível {nivel}", 16, QFont.Weight.Bold))
        col.addWidget(rotulo(f"{atual} de {falta} pontos para o nível {nivel + 1}", suave=True))
        b = Barra()
        b.definir(atual / falta, animar=False)
        col.addWidget(b)
        col.addWidget(rotulo(f"{pr.pontos} pontos no total", suave=True))
        col.addStretch(1)
        cart.lay.addLayout(col, 1)
        h.addWidget(cart, 2)
        g = QVBoxLayout()
        g.setSpacing(12)
        linha1 = QHBoxLayout()
        linha2 = QHBoxLayout()
        fases = sum(pr.fase(i, m) > 0 for m in jogo.FASES for i in range(len(jogo.FASES[m])))
        total_fases = sum(len(v) for v in jogo.FASES.values())
        for lay, (legenda, valor, icone) in zip(
                (linha1, linha1, linha2, linha2),
                (("lições concluídas", f"{pr.licoes_feitas()} de {len(LICOES)}", "dialog-ok-apply"),
                 ("estrelas", f"{pr.estrelas_total()} de {len(LICOES) * 3}", "rating"),
                 ("melhor teste (PPM)", str(pr.melhor_ppm_teste() or "—"), "chronometer"),
                 ("fases dos jogos", f"{fases} de {total_fases}", "applications-games"))):
            n = Numero(legenda, icone)
            n.definir(valor)
            lay.addWidget(n)
        g.addLayout(linha1)
        g.addLayout(linha2)
        h.addLayout(g, 3)
        self.corpo.addLayout(h)
        cart = Cartao()
        cart.lay.addWidget(rotulo("Caminho das lições", 13, QFont.Weight.DemiBold))
        cart.lay.addWidget(MapaEstrelas(self.app))
        self.corpo.addWidget(cart)
        self.corpo.addWidget(self._cartao_teclas())
        cart = Cartao()
        cart.lay.addWidget(rotulo("Testes de velocidade", 13, QFont.Weight.DemiBold))
        if pr.testes:
            cart.lay.addWidget(Grafico(pr.testes))
            for t in reversed(pr.testes[-5:]):
                cart.lay.addWidget(rotulo(f"{t.data}   ·   {t.ppm} palavras por minuto   ·   {t.precisao}% de precisão", suave=True))
        else:
            cart.lay.addWidget(rotulo("Nenhum teste ainda. Faça um na página Teste de velocidade.", suave=True))
        self.corpo.addWidget(cart)


# ---------------------------------------------------------------------------------------- configurações

class PaginaConfig(Pagina):
    def __init__(self, app, ao_mudar_layout):
        super().__init__(app)
        self.ao_mudar_layout = ao_mudar_layout
        self.atualizar_conta = lambda: None
        app.ao_mudar_conta.append(lambda: self.atualizar_conta())

    def _secao(self, titulo, sub=""):
        cart = Cartao(margens=20)
        cart.lay.addWidget(rotulo(titulo, 13, QFont.Weight.DemiBold))
        if sub:
            cart.lay.addWidget(rotulo(sub, suave=True))
        self.corpo.addWidget(cart)
        return cart.lay

    def _conta(self):
        app = self.app
        lay = self._secao("Conta Google", "Entre para guardar seu progresso no seu Google Drive e continuar em outro computador. "
                                          "O programa só enxerga os dados dele mesmo, não os seus arquivos.")
        estado = rotulo("")
        aviso = rotulo("", suave=True)
        entrar = QPushButton("Entrar com o Google")
        cancelar = QPushButton("Cancelar")
        agora = QPushButton("Sincronizar agora")
        sair = QPushButton("Sair da conta")
        for b, f in ((entrar, app.entrar), (cancelar, app.cancelar_entrada), (agora, app.sincronizar), (sair, app.sair)):
            b.clicked.connect(lambda _, f=f: f())
        linha = QHBoxLayout()
        for b in (entrar, cancelar, agora, sair):
            linha.addWidget(b)
        linha.addStretch(1)
        lay.addWidget(estado)
        lay.addWidget(aviso)
        lay.addLayout(linha)

        def atualizar():
            ligada, entrando = app.conta.ligada(), app.login is not None
            estado.setText(f"Conectado como {app.conta.email}" if app.conta.email else "Conectado")
            estado.setVisible(ligada)
            aviso.setText(app.conta_aviso)
            aviso.setVisible(bool(app.conta_aviso))
            entrar.setVisible(not ligada and not entrando)
            cancelar.setVisible(entrando)
            agora.setVisible(ligada)
            sair.setVisible(ligada)
        self.atualizar_conta = atualizar
        atualizar()

    def montar(self):
        app, pr = self.app, self.app.progresso
        self.corpo.addLayout(titulo_pagina("Configurações", "A aparência (claro, escuro e a cor de destaque) segue as Configurações do sistema."))
        if Conta.cliente():
            self._conta()
        lay = self._secao("Sons e música")
        sons = QCheckBox("Sons das teclas, dos erros e dos acertos")
        sons.setChecked(app.sons.efeitos_ligados)
        musica = QCheckBox("Música de fundo (baixinha; pausa quando a janela sai da frente)")
        musica.setChecked(app.sons.musica_ligada)

        def m_sons(v):
            app.sons.ligar_efeitos(v)
            pr.sons_desligados = not v
            pr.salvar()
            if v:
                app.sons.tocar("palavra")

        def m_musica(v):
            app.sons.ligar_musica(v)
            pr.musica_desligada = not v
            pr.salvar()
        sons.toggled.connect(m_sons)
        musica.toggled.connect(m_musica)
        lay.addWidget(sons)
        lay.addWidget(musica)

        lay = self._secao("Teclado", "As lições e o teclado na tela seguem o layout do seu teclado. O Alpendre detecta sozinho, "
                                     "mas você pode escolher outro, por exemplo para treinar para o teclado do trabalho.")
        det, achou = app.detectado
        combo = QComboBox()
        combo.addItem(f"Automático: {teclado.NOMES[det]}" + ("" if achou else " (não detectado; padrão)"), "")
        for l in teclado.TODOS:
            combo.addItem(teclado.NOMES[l], l)
        combo.setCurrentIndex(max(0, combo.findData(pr.layout)))
        combo.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        lay.addWidget(combo)
        dica = rotulo("", suave=True)
        tecl = TecladoTela()
        tecl.setMinimumHeight(230)

        def atualizar():
            l = app.layout()
            tecl.definir(l, ())
            dica.setText({
                teclado.ABNT2: "No ABNT2 o ç tem tecla própria. Acentos: ´ ~ ^ ` antes da letra.",
                teclado.US_INTL: "No internacional: ' + c = ç, ' + e = é, ~ + a = ã (Shift + `), ^ + o = ô (Shift + 6). Para um apóstrofo, ' e depois espaço.",
                teclado.US: "Sem teclas mortas: as lições usam palavras sem acento e sem ç.",
            }[l])

        def mudou(_):
            pr.layout = combo.currentData()
            pr.salvar()
            atualizar()
            self.ao_mudar_layout()
        combo.currentIndexChanged.connect(mudou)
        atualizar()
        lay.addWidget(dica)
        lay.addWidget(tecl)

        def opcoes(titulo, atributo, itens):
            lay = self._secao(titulo)
            grupo = QButtonGroup(self)
            atual = getattr(pr, atributo)
            for k, (valor, texto) in enumerate(itens):
                b = QRadioButton(texto)
                b.setChecked(atual == valor or (k == 0 and atual not in [v for v, _ in itens]))
                b.toggled.connect(lambda on, v=valor: on and (setattr(pr, atributo, v), pr.salvar()))
                grupo.addButton(b)
                lay.addWidget(b)
        opcoes("Texto das lições", "texto_modo", [
            ("fixa", "Linha fixa: a linha que você está digitando fica sempre no meio"),
            ("rolagem", "Rolagem: o texto sobe quando você chega ao fim da área")])
        opcoes("Quando errar", "erro_modo", [
            ("parar", "Parar no erro: o caractere fica vermelho até você digitar o certo"),
            ("seguir", "Seguir no erro: o erro fica marcado em vermelho e o texto continua")])
