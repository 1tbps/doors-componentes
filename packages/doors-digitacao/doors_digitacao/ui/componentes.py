"""Peças visuais reaproveitadas pelas páginas: cartões, números, botões de navegação."""

import math

from PyQt6.QtCore import QEasingCurve, QPointF, QRect, QRectF, QSize, Qt, QVariantAnimation
from PyQt6.QtGui import QFont, QIcon, QPen
from PyQt6.QtWidgets import QAbstractButton, QHBoxLayout, QLabel, QLayout, QSizePolicy, QVBoxLayout, QWidget

from .. import teclado
from .estilo import Cores, alfa, cadeado, caixa, estrela, fonte, mix, pintor

# Teclas mortas: o sinal que cada uma mostra e o acento (como em teclado.Tecla.morta_*).
TECLAS_MORTAS = {
    Qt.Key.Key_Dead_Acute.value: ("´", teclado.AGUDO),
    Qt.Key.Key_Dead_Grave.value: ("`", teclado.GRAVE),
    Qt.Key.Key_Dead_Tilde.value: ("~", teclado.TIL),
    Qt.Key.Key_Dead_Circumflex.value: ("^", teclado.CIRCUNFLEXO),
    Qt.Key.Key_Dead_Diaeresis.value: ("¨", teclado.TREMA),
}


def tecla_morta(e):
    """(sinal, acento) se o evento é de uma tecla morta (sem repetição), senão None.
    A letra acentuada só chega na tecla seguinte; este aviso serve para a tela mostrar já
    que o acento foi aceito. No Wayland só chega a tecla solta (a apertada fica com a
    composição dos acentos); no X11 pode chegar a apertada."""
    if e.isAutoRepeat():
        return None
    return TECLAS_MORTAS.get(e.key())


def selo_acento(p, cel, sinal, c, escala=1.0):
    """Selo dourado com o acento já apertado, no canto de cima à direita do caractere `cel`."""
    d = max(20.0, cel.height() * 0.62) * escala
    selo = QRectF(cel.right() - d * 0.3, cel.top() - d * 0.6, d, d)
    p.save()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(c.ouro)
    p.drawEllipse(selo)
    p.setPen(c.texto if not c.escuro else c.fundo)
    f = fonte(10, QFont.Weight.Black)
    f.setPixelSize(max(12, int(d * 0.95)))
    p.setFont(f)
    # os sinais ficam no alto da caixa da fonte: desce um pouco para centralizar
    p.drawText(selo.adjusted(0, d * 0.28, 0, d * 0.28), Qt.AlignmentFlag.AlignCenter, sinal)
    p.restore()


def rotulo(texto="", tamanho=None, peso=None, suave=False, quebra=True):
    l = QLabel(texto)
    l.setWordWrap(quebra)
    if tamanho or peso:
        l.setFont(fonte(tamanho, peso))
    if suave:
        l.setProperty("suave", True)
        l.setStyleSheet("color: palette(placeholder-text);")
    return l


def titulo_pagina(texto, sub=""):
    caixa_ = QVBoxLayout()
    caixa_.setSpacing(2)
    t = rotulo(texto, 20, QFont.Weight.DemiBold)
    caixa_.addWidget(t)
    if sub:
        caixa_.addWidget(rotulo(sub, suave=True))
    return caixa_


class Cartao(QWidget):
    """Retângulo arredondado na cor dos cartões do tema, com borda fina (sem sombra)."""

    def __init__(self, parent=None, raio=14, margens=18):
        super().__init__(parent)
        self.raio = raio
        self.destaque_borda = False
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        if margens is not None:
            self.lay = QVBoxLayout(self)
            self.lay.setContentsMargins(margens, margens, margens, margens)
            self.lay.setSpacing(10)

    def paintEvent(self, e):
        p = pintor(self)
        c = Cores(self)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(QPen(c.destaque if self.destaque_borda else c.borda, 1.5 if self.destaque_borda else 1))
        p.setBrush(c.cartao)
        p.drawPath(caixa(r, self.raio))


class CartaoClicavel(QAbstractButton):
    """Cartão que é um botão: borda na cor de destaque ao passar o mouse e no foco do teclado."""

    def __init__(self, parent=None, raio=14):
        super().__init__(parent)
        self.raio = raio
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._sobre = 0.0
        self._anim = QVariantAnimation(self, duration=160, startValue=0.0, endValue=1.0)
        self._anim.valueChanged.connect(self._mudou)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)

    def _mudou(self, v):
        self._sobre = v
        self.update()

    def enterEvent(self, e):
        if self.isEnabled():
            self._anim.setDirection(QVariantAnimation.Direction.Forward)
            self._anim.start()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._anim.setDirection(QVariantAnimation.Direction.Backward)
        self._anim.start()
        super().leaveEvent(e)

    def fundo(self, p, c):
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        s = self._sobre if self.isEnabled() else 0.0
        fundo = mix(c.cartao, c.destaque, 0.06 * s)
        if not self.isEnabled():
            fundo = mix(c.cartao, c.fundo, 0.6)
        borda = mix(c.borda, c.destaque, s)
        if self.hasFocus():
            borda = c.destaque
        p.setPen(QPen(borda, 1.5 if (s > 0.5 or self.hasFocus()) else 1))
        p.setBrush(fundo)
        p.drawPath(caixa(r, self.raio))
        return r

    def paintEvent(self, e):
        p = pintor(self)
        self.fundo(p, Cores(self))


class Numero(QWidget):
    """Número grande com legenda e um ícone pequeno (PPM, precisão, tempo...)."""

    def __init__(self, legenda, icone=None, parent=None):
        super().__init__(parent)
        self.legenda = legenda
        self.icone = QIcon.fromTheme(icone) if icone else None
        self.valor = "—"
        self.cor = None
        self.setMinimumHeight(78)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def definir(self, valor, cor=None):
        if valor != self.valor or cor != self.cor:
            self.valor, self.cor = valor, cor
            self.update()

    def sizeHint(self):
        return QSize(150, 78)

    def paintEvent(self, e):
        p = pintor(self)
        c = Cores(self)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(QPen(c.borda, 1))
        p.setBrush(c.cartao)
        p.drawPath(caixa(r, 12))
        x = 16
        if self.icone and not self.icone.isNull():
            bolha = QRectF(14, r.center().y() - 18, 36, 36)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(alfa(c.destaque, 0.14))
            p.drawEllipse(bolha)
            self.icone.paint(p, bolha.adjusted(9, 9, -9, -9).toRect())
            x = 62
        p.setPen(self.cor or c.texto)
        p.setFont(fonte(20, QFont.Weight.Bold))
        p.drawText(QRectF(x, 10, r.width() - x - 8, 34), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.valor)
        p.setPen(c.suave)
        p.setFont(fonte(9))
        p.drawText(QRectF(x, 44, r.width() - x - 8, 22), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.legenda)


class Barra(QWidget):
    """Barra de progresso fina e arredondada na cor de destaque (anima ao mudar)."""

    def __init__(self, parent=None, altura=8):
        super().__init__(parent)
        self.valor = 0.0
        self._mostrado = 0.0
        self.cor = None
        self.setFixedHeight(altura)
        self._anim = QVariantAnimation(self, duration=350, easingCurve=QEasingCurve(QEasingCurve.Type.OutCubic))
        self._anim.valueChanged.connect(self._mudou)

    def _mudou(self, v):
        self._mostrado = v
        self.update()

    def definir(self, v, animar=True):
        v = max(0.0, min(1.0, v))
        if abs(v - self.valor) < 1e-4:
            return
        self.valor = v
        if animar:
            self._anim.stop()
            self._anim.setStartValue(self._mostrado)
            self._anim.setEndValue(v)
            self._anim.start()
        else:
            self._mudou(v)

    def paintEvent(self, e):
        p = pintor(self)
        c = Cores(self)
        r = QRectF(self.rect())
        h = r.height()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c.trilho)
        p.drawRoundedRect(r, h / 2, h / 2)
        if self._mostrado > 0:
            p.setBrush(self.cor or c.destaque)
            p.drawRoundedRect(QRectF(0, 0, max(h, r.width() * self._mostrado), h), h / 2, h / 2)


class Anel(QWidget):
    """Anel de progresso com texto no meio (nível)."""

    def __init__(self, parent=None, tamanho=96):
        super().__init__(parent)
        self.valor, self.texto, self.sub = 0.0, "", ""
        self.setFixedSize(tamanho, tamanho)

    def definir(self, valor, texto, sub=""):
        self.valor, self.texto, self.sub = valor, texto, sub
        self.update()

    def paintEvent(self, e):
        p = pintor(self)
        c = Cores(self)
        lw = self.width() * 0.09
        r = QRectF(self.rect()).adjusted(lw / 2 + 1, lw / 2 + 1, -lw / 2 - 1, -lw / 2 - 1)
        p.setPen(QPen(c.trilho, lw, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawEllipse(r)
        p.setPen(QPen(c.destaque, lw, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(r, 90 * 16, -int(360 * 16 * max(0.0, min(1.0, self.valor))))
        p.setPen(c.texto)
        p.setFont(fonte(self.width() * 0.2, QFont.Weight.Bold))
        p.drawText(QRectF(0, self.height() * 0.18, self.width(), self.height() * 0.45), Qt.AlignmentFlag.AlignCenter, self.texto)
        if self.sub:
            p.setPen(c.suave)
            p.setFont(fonte(max(7.0, self.width() * 0.085)))
            p.drawText(QRectF(0, self.height() * 0.56, self.width(), self.height() * 0.2), Qt.AlignmentFlag.AlignCenter, self.sub)


class Estrelas(QWidget):
    """Três estrelas; com animar() elas entram uma a uma, com um pulo."""

    def __init__(self, raio=10, parent=None):
        super().__init__(parent)
        self.raio = raio
        self.n = 0
        self.escalas = [0.0, 0.0, 0.0]
        self.setFixedSize(int(raio * 2.3 * 2 + raio * 2 + 4), int(raio * 2 + 4))
        self._anim = QVariantAnimation(self, duration=1100, startValue=0.0, endValue=1.0)
        self._anim.valueChanged.connect(self._passo)

    def definir(self, n):
        self.n = n
        self.escalas = [1.0 if i < n else 0.0 for i in range(3)]
        self.update()

    def animar(self, n):
        self.n = n
        self.escalas = [0.0] * 3
        self._anim.start()

    def _passo(self, t):
        for i in range(3):
            if i < self.n:
                u = max(0.0, min(1.0, (t - i * 0.25) / 0.35))
                # passa um pouco do tamanho e volta (pulo)
                self.escalas[i] = 0.0 if u <= 0 else (u + 0.45 * math.sin(u * math.pi)) if u < 1 else 1.0
        self.update()

    def paintEvent(self, e):
        p = pintor(self)
        c = Cores(self)
        for i in range(3):
            centro = QPointF(self.raio + 2 + i * self.raio * 2.3, self.raio + 2)
            estrela(p, centro, self.raio, self.escalas[i], c)


class ChipTecla(QWidget):
    """Tecla em miniatura (para mostrar as teclas novas de uma lição)."""

    def __init__(self, texto, parent=None, tamanho=26):
        super().__init__(parent)
        self.texto = texto
        self.setFixedSize(max(tamanho, int(tamanho * 0.55 * len(texto) + 12)), tamanho + 3)

    def paintEvent(self, e):
        p = pintor(self)
        c = Cores(self)
        r = QRectF(0.5, 0.5, self.width() - 1, self.height() - 4)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(mix(c.borda, c.texto, 0.15))
        p.drawRoundedRect(r.translated(0, 3), 6, 6)
        p.setBrush(mix(c.cartao, c.destaque, 0.10))
        p.setPen(QPen(mix(c.borda, c.destaque, 0.4), 1))
        p.drawRoundedRect(r, 6, 6)
        p.setPen(c.texto)
        p.setFont(fonte(10.5, QFont.Weight.Bold))
        p.drawText(r, Qt.AlignmentFlag.AlignCenter, self.texto)


class BotaoNav(QAbstractButton):
    """Item da barra lateral: ícone + texto; o selecionado fica com fundo na cor de destaque."""

    def __init__(self, texto, icone, parent=None):
        super().__init__(parent)
        self.setText(texto)
        self.icone = QIcon.fromTheme(icone)
        self.setCheckable(True)
        self.setAutoExclusive(True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(40)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)

    def sizeHint(self):
        return QSize(190, 40)

    def paintEvent(self, e):
        p = pintor(self)
        c = Cores(self)
        r = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        sobre = self.underMouse()
        if self.isChecked():
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(alfa(c.destaque, 0.20 if not c.escuro else 0.30))
            p.drawRoundedRect(r, 8, 8)
            p.setBrush(c.destaque)
            p.drawRoundedRect(QRectF(r.left() + 1, r.top() + 9, 3.5, r.height() - 18), 2, 2)
        elif sobre:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(alfa(c.texto, 0.06))
            p.drawRoundedRect(r, 8, 8)
        if not self.icone.isNull():
            self.icone.paint(p, QRectF(r.left() + 14, r.center().y() - 11, 22, 22).toRect())
        p.setPen(c.texto)
        p.setFont(fonte(None, QFont.Weight.DemiBold if self.isChecked() else QFont.Weight.Normal))
        p.drawText(QRectF(r.left() + 46, r.top(), r.width() - 50, r.height()), Qt.AlignmentFlag.AlignVCenter, self.text())


class Selo(QWidget):
    """Número da lição num círculo: cheio (feita), contorno (liberada) ou cadeado."""

    def __init__(self, numero, estado, parent=None, tamanho=40):
        super().__init__(parent)
        self.numero, self.estado = numero, estado  # estado: "feita", "livre", "bloqueada", "proxima"
        self.setFixedSize(tamanho, tamanho)

    def paintEvent(self, e):
        p = pintor(self)
        c = Cores(self)
        r = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        if self.estado == "bloqueada":
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(c.trilho)
            p.drawEllipse(r)
            cadeado(p, r.adjusted(r.width() * 0.28, r.height() * 0.24, -r.width() * 0.28, -r.height() * 0.28), c.suave)
            return
        if self.estado == "feita":
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(c.destaque)
            p.drawEllipse(r)
            p.setPen(c.sobre_destaque)
        elif self.estado == "proxima":
            p.setPen(QPen(c.destaque, 2.5))
            p.setBrush(alfa(c.destaque, 0.15))
            p.drawEllipse(r)
            p.setPen(c.destaque)
        else:
            p.setPen(QPen(mix(c.borda, c.destaque, 0.5), 2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(r)
            p.setPen(c.texto)
        p.setFont(fonte(12, QFont.Weight.Bold))
        p.drawText(r, Qt.AlignmentFlag.AlignCenter, str(self.numero))


class Fluxo(QLayout):
    """Layout que distribui cartões em colunas de largura igual (quebra conforme a largura)."""

    def __init__(self, parent=None, largura_min=230, espaco=12):
        super().__init__(parent)
        self.itens = []
        self.largura_min = largura_min
        self.espaco = espaco

    def addItem(self, item):
        self.itens.append(item)

    def count(self):
        return len(self.itens)

    def itemAt(self, i):
        return self.itens[i] if 0 <= i < len(self.itens) else None

    def takeAt(self, i):
        return self.itens.pop(i) if 0 <= i < len(self.itens) else None

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, w):
        return self._arrumar(QRectF(0, 0, w, 0), False)

    def setGeometry(self, r):
        super().setGeometry(r)
        self._arrumar(QRectF(r), True)

    def sizeHint(self):
        return QSize(self.largura_min * 2, 200)

    def minimumSize(self):
        return QSize(self.largura_min, 100)

    def _arrumar(self, r, aplicar):
        if not self.itens:
            return 0
        cols = max(1, int((r.width() + self.espaco) // (self.largura_min + self.espaco)))
        larg = (r.width() - self.espaco * (cols - 1)) / cols
        y = r.y()
        for i in range(0, len(self.itens), cols):
            linha = self.itens[i:i + cols]
            alt = max(it.widget().heightForWidth(int(larg)) if it.widget().hasHeightForWidth() else it.sizeHint().height() for it in linha)
            if aplicar:
                for k, it in enumerate(linha):
                    it.widget().setGeometry(QRect(int(r.x() + k * (larg + self.espaco)), int(y), int(larg), int(alt)))
            y += alt + self.espaco
        return int(y - r.y() - self.espaco)


def linha(*widgets, espaco=10, esticar=None):
    h = QHBoxLayout()
    h.setSpacing(espaco)
    for w in widgets:
        if w is None:
            h.addStretch(1)
        elif isinstance(w, QLayout):
            h.addLayout(w)
        else:
            h.addWidget(w)
    return h
