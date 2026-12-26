"""Teclado na tela (com a próxima tecla em destaque e as cores dos dedos) e as mãos."""

import math

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, QTimer
from PyQt6.QtGui import QFont, QPen
from PyQt6.QtWidgets import QSizePolicy, QWidget

from .. import teclado
from .estilo import Cores, alfa, fonte, mix, pintor

# fileira -> (largura da tecla da esquerda, largura da tecla da direita, rótulos)
_MODS = {
    0: (None, "⌫"),
    1: ("Tab", "Enter"),
    2: ("Caps", None),
    3: ("Shift", "Shift"),
}


def _geometria(layout):
    """Lista de (fileira, coluna, x, largura) em unidades de tecla; coluna None = tecla de função."""
    fil = teclado.fileiras(layout)
    abnt = layout == teclado.ABNT2
    esquerda = [0.0, 1.5, 1.8, 1.3 if abnt else 2.3]
    teclas = []
    for f, linha in enumerate(fil):
        x = 0.0
        if esquerda[f]:
            teclas.append((f, None, 0.0, esquerda[f], _MODS[f][0], "esq"))
            x = esquerda[f]
        for c, _ in enumerate(linha):
            teclas.append((f, c, x, 1.0, None, None))
            x += 1.0
        resto = 15.0 - x
        if resto > 0.05:
            rot = _MODS[f][1] or ("" if abnt else "Enter")
            teclas.append((f, None, x, resto, rot, "dir"))
    # fileira de baixo
    x = 0.0
    for larg, rot in ((1.5, "Ctrl"), (1.25, "❖"), (1.25, "Alt")):
        teclas.append((4, None, x, larg, rot, "mod"))
        x += larg
    teclas.append((4, 0, x, 7.0, "", None))
    x += 7.0
    for larg, rot in ((1.25, "AltGr"), (1.25, "☰"), (1.5, "Ctrl")):
        teclas.append((4, None, x, larg, rot, "mod"))
        x += larg
    return teclas


class TecladoTela(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout_ = teclado.ABNT2
        self.destaque = ()
        self.calor = {}  # (fileira, coluna) -> 0..1: mapa das teclas em que mais erra
        self.pulso = 0.0
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setMinimumHeight(190)
        self._t = QTimer(self, interval=40)
        self._t.timeout.connect(self._pulsar)
        self._fase = 0.0

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, w):
        return int(min(w, 900) / 15.4 * 5.35)

    def sizeHint(self):
        return QSize(760, 270)

    def definir(self, layout, destaque=()):
        self.layout_ = layout
        self.destaque = tuple(destaque)
        if self.destaque and not self._t.isActive():
            self._t.start()
        elif not self.destaque:
            self._t.stop()
            self.pulso = 0.0
        self.update()

    def definir_calor(self, layout, calor):
        """Mostra o teclado como mapa: quanto mais vermelha a tecla, mais precisa de treino."""
        self.layout_ = layout
        self.calor = dict(calor)
        self.update()

    def _pulsar(self):
        self._fase += 0.12
        self.pulso = 0.5 + 0.5 * math.sin(self._fase)
        self.update()

    def paintEvent(self, e):
        p = pintor(self)
        c = Cores(self)
        W, H = self.width(), self.height()
        u = min((W - 24) / 15.0, (H - 20) / 5.15, 62)
        largura = u * 15
        x0 = (W - largura) / 2
        y0 = (H - u * 5) / 2
        # base do teclado
        base = QRectF(x0 - u * 0.22, y0 - u * 0.22, largura + u * 0.44, u * 5 + u * 0.44)
        p.setPen(QPen(c.borda, 1))
        p.setBrush(mix(c.cartao, c.texto, 0.05 if not c.escuro else 0.03))
        p.drawRoundedRect(base, u * 0.3, u * 0.3)

        fil = teclado.fileiras(self.layout_)
        marcados = {(d.fileira, d.coluna): i for i, d in enumerate(self.destaque)}
        dedos_ativos = {teclado.dedo_de(self.layout_, d) for d in self.destaque}
        shift_esq = any(d.shift and d.fileira < 4 and fil[d.fileira][d.coluna].dedo >= 4 for d in self.destaque)
        shift_dir = any(d.shift and d.fileira < 4 and fil[d.fileira][d.coluna].dedo <= 3 for d in self.destaque)
        if shift_esq:
            dedos_ativos.add(0)
        if shift_dir:
            dedos_ativos.add(7)
        gap = u * 0.07
        for f, col, x, larg, rot, lado in _geometria(self.layout_):
            r = QRectF(x0 + x * u + gap, y0 + f * u + gap, larg * u - 2 * gap, u - 2 * gap)
            marca = None
            dedo = None
            if col is not None:
                if f == 4:
                    dedo = 8
                else:
                    dedo = fil[f][col].dedo
                marca = marcados.get((f, col))
            elif f == 3 and ((lado == "esq" and shift_esq) or (lado == "dir" and shift_dir)):
                marca = 0
                dedo = 0 if lado == "esq" else 7
            elif f == 3:
                dedo = 0 if lado == "esq" else 7
            self._tecla(p, c, r, u, f, col, rot, dedo, marca, dedos_ativos)

    def _tecla(self, p, c, r, u, f, col, rot, dedo, marca, dedos_ativos):
        raio = u * 0.16
        profundidade = u * 0.06
        if marca is not None:
            topo = c.destaque
            # brilho pulsante em volta
            brilho = r.adjusted(-u * 0.08, -u * 0.08, u * 0.08, u * 0.08)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(alfa(c.destaque, 0.18 + 0.22 * self.pulso))
            p.drawRoundedRect(brilho, raio * 1.4, raio * 1.4)
        elif self.calor:
            v = self.calor.get((f, col), 0.0) if col is not None else 0.0
            neutra = mix(c.cartao, c.texto, 0.07)
            topo = mix(neutra, c.negativo, 0.18 + 0.62 * v) if v > 0 else neutra
        elif dedo is not None:
            forte = 0.42 if dedo in dedos_ativos and self.destaque else 0.24
            topo = c.dedo(dedo, forte)
        else:
            topo = mix(c.cartao, c.texto, 0.07)
        # lateral (dá volume à tecla)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(topo.darker(125 if not c.escuro else 150))
        p.drawRoundedRect(r, raio, raio)
        face = r.adjusted(0, 0, 0, -profundidade)
        p.setBrush(topo)
        p.setPen(QPen(alfa(c.texto, 0.10), 0.8))
        p.drawRoundedRect(face, raio, raio)
        # rótulos
        tinta = c.sobre_destaque if marca is not None else c.texto
        if col is not None and f < 4:
            k = teclado.fileiras(self.layout_)[f][col]
            principal = k.normal.upper() if k.normal.isalpha() else k.normal
            p.setPen(tinta)
            p.setFont(fonte(max(7.0, u * 0.25), QFont.Weight.DemiBold))
            if not k.normal.isalpha() and k.shift != k.normal:
                p.drawText(face.adjusted(u * 0.12, u * 0.36, 0, 0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, principal)
                p.setFont(fonte(max(6.0, u * 0.18)))
                p.setPen(alfa(tinta, 0.65))
                p.drawText(face.adjusted(u * 0.12, u * 0.06, 0, 0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, k.shift)
            else:
                p.drawText(face, Qt.AlignmentFlag.AlignCenter, principal)
            if (f, k.normal) in ((2, "f"), (2, "j")):
                # relevo do F e do J
                p.setPen(QPen(alfa(tinta, 0.6), max(1.5, u * 0.035), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                cx, by = face.center().x(), face.bottom() - u * 0.14
                p.drawLine(QPointF(cx - u * 0.12, by), QPointF(cx + u * 0.12, by))
        elif rot:
            p.setPen(alfa(tinta, 0.75 if marca is None else 1.0))
            p.setFont(fonte(max(6.0, u * 0.17)))
            p.drawText(face, Qt.AlignmentFlag.AlignCenter, rot)
        if marca is not None and len(self.destaque) > 1:
            # 1 e 2: ordem das teclas (acento antes da letra)
            b = QRectF(face.right() - u * 0.34, face.top() - u * 0.14, u * 0.4, u * 0.4)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(c.ouro)
            p.drawEllipse(b)
            p.setPen(QPen(c.cartao))
            p.setFont(fonte(max(6.0, u * 0.18), QFont.Weight.Bold))
            p.setPen(c.texto if not c.escuro else c.fundo)
            p.drawText(b, Qt.AlignmentFlag.AlignCenter, str(marca + 1))


def desenhar_maos(p, r, ativos, c):
    """Duas mãos esquemáticas, vistas de cima; os dedos em `ativos` (0..8) ficam na cor de destaque."""
    larg = r.width() * 0.47
    for mao in (0, 1):
        hx = r.left() if mao == 0 else r.right() - larg
        palma = QRectF(hx + larg * 0.06, r.top() + r.height() * 0.56, larg * 0.7, r.height() * 0.44)
        if mao == 1:
            palma.moveLeft(hx + larg * 0.24)
        acima = palma.top() - r.top()
        slot = palma.width() / 4
        # mínimo, anelar, médio, indicador (da esquerda para a direita na mão esquerda)
        tamanhos = [0.58, 0.84, 1.0, 0.88]
        for k in range(4):
            dedo = k if mao == 0 else 4 + k
            t = tamanhos[k] if mao == 0 else tamanhos[3 - k]
            fr = QRectF(palma.left() + k * slot + slot * 0.1, palma.top() - acima * t, slot * 0.8, acima * t + palma.height() * 0.4)
            ativo = dedo in ativos
            p.setPen(QPen(c.destaque.darker(125) if ativo else mix(c.borda, c.texto, 0.15), 1))
            p.setBrush(c.destaque if ativo else c.dedo(dedo, 0.38))
            p.drawRoundedRect(fr, slot * 0.4, slot * 0.4)
        # polegar, inclinado para a barra de espaço
        ativo = 8 in ativos
        p.save()
        if mao == 0:
            p.translate(palma.right() - slot * 0.2, palma.top() + palma.height() * 0.55)
            p.rotate(-50)
        else:
            p.translate(palma.left() + slot * 0.2, palma.top() + palma.height() * 0.55)
            p.rotate(50)
        comp = acima * 0.75 + palma.height() * 0.3
        p.setPen(QPen(c.destaque.darker(125) if ativo else mix(c.borda, c.texto, 0.15), 1))
        p.setBrush(c.destaque if ativo else c.dedo(8, 0.38))
        p.drawRoundedRect(QRectF(-slot * 0.42, -comp, slot * 0.84, comp), slot * 0.42, slot * 0.42)
        p.restore()
        p.setPen(QPen(mix(c.borda, c.texto, 0.15), 1))
        p.setBrush(mix(c.cartao, c.texto, 0.08))
        p.drawRoundedRect(palma, palma.width() * 0.25, palma.width() * 0.25)


class Maos(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.ativos = set()
        self.setFixedSize(176, 76)

    def definir(self, ativos):
        if set(ativos) != self.ativos:
            self.ativos = set(ativos)
            self.update()

    def paintEvent(self, e):
        p = pintor(self)
        desenhar_maos(p, QRectF(self.rect()).adjusted(2, 2, -2, -2), self.ativos, Cores(self))
