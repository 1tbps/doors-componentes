"""Cores e desenhos comuns. Tudo vem da paleta do KDE (Doors Claro/Escuro):
a cor de destaque das Configurações do KDE é a cor principal do app."""

import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QPainter, QPainterPath, QPalette, QPen
from PyQt6.QtWidgets import QApplication

# cores fixas do Breeze (positivo, negativo, neutro) e o dourado das estrelas
POSITIVO = QColor("#27ae60")
NEGATIVO = QColor("#da4453")
NEUTRO = QColor("#f67400")
OURO = QColor("#f5b82e")

# cores dos dedos (mínimo, anelar, médio, indicador, indicador, médio, anelar, mínimo, polegar)
CORES_DEDOS = ["#e86a8a", "#f2994a", "#f2c94c", "#6fcf97", "#56ccf2", "#f2c94c", "#f2994a", "#e86a8a", "#bb8fe0"]


def mix(a, b, t):
    """Mistura a cor a com b (t = 0 só a, 1 só b)."""
    a, b = QColor(a), QColor(b)
    return QColor.fromRgbF(
        a.redF() + (b.redF() - a.redF()) * t,
        a.greenF() + (b.greenF() - a.greenF()) * t,
        a.blueF() + (b.blueF() - a.blueF()) * t,
        a.alphaF() + (b.alphaF() - a.alphaF()) * t,
    )


def alfa(c, a):
    c = QColor(c)
    c.setAlphaF(max(0.0, min(1.0, a)))
    return c


class Cores:
    """Cores do momento (lidas da paleta a cada desenho: trocar o tema do KDE muda o app na hora)."""

    def __init__(self, widget=None):
        pal = widget.palette() if widget is not None else QApplication.palette()
        self.destaque = pal.color(QPalette.ColorRole.Highlight)
        self.sobre_destaque = pal.color(QPalette.ColorRole.HighlightedText)
        self.texto = pal.color(QPalette.ColorRole.WindowText)
        self.fundo = pal.color(QPalette.ColorRole.Window)
        self.base = pal.color(QPalette.ColorRole.Base)
        self.escuro = self.fundo.lightness() < 128
        self.cartao = mix(self.fundo, QColor("white"), 0.045) if self.escuro else self.base
        self.borda = mix(self.fundo, self.texto, 0.13 if self.escuro else 0.11)
        self.suave = mix(self.texto, self.fundo, 0.42)
        self.trilho = mix(self.fundo, self.texto, 0.09)
        self.positivo = POSITIVO.lighter(118) if self.escuro else POSITIVO
        self.negativo = NEGATIVO.lighter(112) if self.escuro else NEGATIVO
        self.ouro = OURO

    def dedo(self, d, forte=0.5):
        """Cor do dedo, suavizada para combinar com o fundo."""
        return mix(self.cartao, QColor(CORES_DEDOS[d]), forte if not self.escuro else forte * 0.8)


def fonte(tamanho=None, peso=None, base=None):
    f = QFont(base if base is not None else QApplication.font())
    if tamanho:
        f.setPointSizeF(tamanho)
    if peso:
        f.setWeight(peso)
    return f


def fonte_mono(tamanho):
    f = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
    f.setPointSizeF(tamanho)
    return f


def caixa(r, raio):
    p = QPainterPath()
    p.addRoundedRect(QRectF(r), raio, raio)
    return p


def pintor(widget):
    p = QPainter(widget)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    return p


def estrela(p, centro, raio, cheia, cores, contorno=True):
    """Estrela de 5 pontas. cheia: 0..1 (escala da animação de entrada)."""
    pts = []
    for k in range(10):
        r = raio if k % 2 == 0 else raio * 0.45
        a = -math.pi / 2 + k * math.pi / 5
        pts.append(QPointF(centro.x() + r * math.cos(a), centro.y() + r * math.sin(a)))
    cam = QPainterPath()
    cam.moveTo(pts[0])
    for q in pts[1:]:
        cam.lineTo(q)
    cam.closeSubpath()
    p.save()
    if cheia > 0:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(cores.trilho)
        p.drawPath(cam)
        p.translate(centro)
        p.scale(cheia, cheia)
        p.translate(-centro)
        p.setBrush(cores.ouro)
        if contorno:
            p.setPen(QPen(cores.ouro.darker(118), max(1.0, raio * 0.08)))
        p.drawPath(cam)
    else:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(cores.trilho)
        p.drawPath(cam)
    p.restore()


def estrelas(p, x, y, n, raio, cores, espaco=None, total=3):
    espaco = espaco or raio * 2.3
    for i in range(total):
        estrela(p, QPointF(x + raio + i * espaco, y + raio), raio, 1.0 if i < n else 0.0, cores)


def cadeado(p, r, cor):
    """Cadeado simples dentro de r."""
    p.save()
    w = r.width()
    corpo = QRectF(r.x() + w * 0.18, r.y() + r.height() * 0.45, w * 0.64, r.height() * 0.5)
    p.setPen(QPen(cor, max(1.5, w * 0.1)))
    p.setBrush(Qt.BrushStyle.NoBrush)
    arco = QRectF(r.x() + w * 0.3, r.y() + r.height() * 0.1, w * 0.4, r.height() * 0.6)
    p.drawArc(arco, 0, 180 * 16)
    p.drawLine(QPointF(arco.left(), arco.center().y()), QPointF(arco.left(), corpo.top()))
    p.drawLine(QPointF(arco.right(), arco.center().y()), QPointF(arco.right(), corpo.top()))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(cor)
    p.drawRoundedRect(corpo, w * 0.08, w * 0.08)
    p.restore()


def porti(p, centro, altura, cor, passada=0.0, correndo=True, tropeco=0.0, feliz=True):
    """O Porti, mascote do Doors: uma portinha com olhos e pernas.
    centro = ponto no chão entre os pés; passada = fase da corrida (radianos)."""
    p.save()
    h = altura
    w = h * 0.58
    pe_y = centro.y()
    pulo = abs(math.sin(passada)) * h * 0.06 if correndo else 0.0
    base = pe_y - h * 0.22 - pulo
    p.translate(centro.x(), base)
    inclina = (8 if correndo else 0) - 18 * tropeco
    # pernas (atrás da porta)
    perna = QPen(cor.darker(160), h * 0.055, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    for lado, fase in ((-1, 0.0), (1, math.pi)):
        a = math.sin(passada + fase) * (0.75 if correndo else 0.0)
        quadril = QPointF(lado * w * 0.18, 0)
        joelho = QPointF(quadril.x() + math.sin(a) * h * 0.11, h * 0.11)
        pe = QPointF(joelho.x() + math.sin(a - 0.5 * abs(a)) * h * 0.1, h * 0.22 + pulo - max(0.0, -math.cos(passada + fase)) * h * 0.04 * (1 if correndo else 0))
        p.setPen(perna)
        p.drawLine(quadril, joelho)
        p.drawLine(joelho, pe)
        # tênis
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#f4f4f4"))
        p.drawRoundedRect(QRectF(pe.x() - h * 0.035, pe.y() - h * 0.03, h * 0.1, h * 0.05), h * 0.02, h * 0.02)
        p.setBrush(NEGATIVO)
        p.drawRect(QRectF(pe.x() - h * 0.035, pe.y() + h * 0.005, h * 0.1, h * 0.015))
    p.rotate(inclina)
    # corpo: porta com arco em cima
    corpo = QPainterPath()
    topo = -h * 0.78
    corpo.moveTo(-w / 2, 0)
    corpo.lineTo(-w / 2, topo + w / 2)
    corpo.arcTo(QRectF(-w / 2, topo, w, w), 180, -180)
    corpo.lineTo(w / 2, 0)
    corpo.closeSubpath()
    p.setPen(QPen(cor.darker(140), h * 0.025))
    p.setBrush(cor)
    p.drawPath(corpo)
    # almofadas da porta
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(alfa(QColor("white"), 0.16))
    p.drawRoundedRect(QRectF(-w * 0.32, -h * 0.36, w * 0.64, h * 0.3), h * 0.03, h * 0.03)
    # maçaneta
    p.setBrush(OURO)
    p.drawEllipse(QPointF(w * 0.3, -h * 0.4), h * 0.035, h * 0.035)
    # olhos
    oy = topo + w * 0.55
    for lado in (-1, 1):
        p.setBrush(QColor("white"))
        p.drawEllipse(QPointF(lado * w * 0.17, oy), h * 0.065, h * 0.08)
        p.setBrush(QColor("#1d2330"))
        olhar = h * 0.022
        p.drawEllipse(QPointF(lado * w * 0.17 + olhar, oy + h * 0.01), h * 0.035, h * 0.045)
        p.setBrush(QColor("white"))
        p.drawEllipse(QPointF(lado * w * 0.17 + olhar + h * 0.012, oy - h * 0.012), h * 0.012, h * 0.012)
    # boca
    p.setPen(QPen(QColor("#1d2330"), h * 0.02, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.setBrush(Qt.BrushStyle.NoBrush)
    boca = QRectF(-w * 0.12, oy + h * 0.06, w * 0.24, h * 0.08)
    if tropeco > 0.3 or not feliz:
        p.drawArc(boca.translated(0, h * 0.05), 20 * 16, 140 * 16)
    else:
        p.drawArc(boca, 200 * 16, 140 * 16)
    # braços
    braco = QPen(cor.darker(160), h * 0.045, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    p.setPen(braco)
    for lado, fase in ((-1, math.pi), (1, 0.0)):
        a = math.sin(passada + fase) * (0.9 if correndo else 0.2)
        ombro = QPointF(lado * w * 0.5, -h * 0.4)
        mao = QPointF(ombro.x() + lado * h * 0.05 + math.sin(a) * h * 0.12, ombro.y() + h * 0.14 - abs(math.sin(a)) * h * 0.04)
        p.drawLine(ombro, mao)
    p.restore()
