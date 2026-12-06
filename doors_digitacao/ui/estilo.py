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


PELE = QColor("#e8b48a")
CABELO = QColor("#3b2618")
CALCAO = QColor("#26303f")
CONTORNO = QColor("#1b1f27")


def _ponta(origem, ang, comp):
    """Ponto a `comp` de `origem`, no ângulo `ang` (0 = para baixo, positivo = para a frente)."""
    return QPointF(origem.x() + math.sin(ang) * comp, origem.y() + math.cos(ang) * comp)


def _membros(p, segmentos):
    """Desenha segmentos arredondados ligados (coxa + canela, braço + antebraço):
    primeiro todos os contornos, depois os preenchimentos, para a junta não aparecer."""
    for a, b, larg, cor in segmentos:
        p.setPen(QPen(CONTORNO, larg + 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(a, b)
    for a, b, larg, cor in segmentos:
        p.setPen(QPen(cor, larg, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(a, b)


def corredor(p, chao, altura, cor, passada=0.0, correndo=True, tropeco=0.0, acenando=False):
    """Atleta de perfil (virado para a direita), com faixa e camiseta na cor de destaque.
    chao = ponto no chão sob o quadril; passada = fase da corrida (radianos)."""
    h = altura
    coxa, canela = h * 0.24, h * 0.25
    tronco = h * 0.27
    braco, antebraco = h * 0.15, h * 0.14
    cabeca = h * 0.08
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    if correndo:
        balanco = (1 - abs(math.sin(passada))) * h * 0.03
        inclina = 0.2 - 0.4 * tropeco
    else:
        balanco = 0.0
        inclina = 0.03
    quadril = QPointF(chao.x(), chao.y() - (coxa + canela) * (0.9 if correndo else 0.99) - balanco)
    ombro = _ponta(quadril, math.pi + inclina, tronco)

    def perna(fase, lado):
        if correndo:
            a_coxa = 0.62 * math.sin(fase) + 0.1
            dobra = 0.3 + 1.55 * max(0.0, math.cos(fase - 0.35)) ** 2 + 0.25 * max(0.0, -math.sin(fase))
        else:
            a_coxa, dobra = (0.06, 0.08) if lado else (-0.05, 0.04)
        joelho = _ponta(quadril, a_coxa, coxa)
        tornozelo = _ponta(joelho, a_coxa - dobra, canela)
        return joelho, tornozelo, a_coxa - dobra

    def tenis(tornozelo, ang, longe):
        p.save()
        p.translate(tornozelo)
        p.rotate(-math.degrees(ang) * 0.7)
        sola = QRectF(-h * 0.03, -h * 0.018, h * 0.105, h * 0.046)
        p.setPen(QPen(CONTORNO, 1.3))
        p.setBrush(QColor("#d5d9e0") if longe else QColor("#ffffff"))
        p.drawRoundedRect(sola, h * 0.02, h * 0.02)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(cor.darker(135) if longe else cor)
        p.drawRoundedRect(QRectF(sola.left() + h * 0.02, sola.top() + h * 0.008, h * 0.05, h * 0.013), 2, 2)
        p.setBrush(QColor("#8d96a3"))
        p.drawRect(QRectF(sola.left() + h * 0.005, sola.bottom() - h * 0.008, sola.width() - h * 0.01, h * 0.006))
        p.restore()

    def desenhar_perna(fase, longe):
        joelho, tornozelo, ang = perna(fase, not longe)
        pele = PELE.darker(112) if longe else PELE
        _membros(p, [(quadril, joelho, h * 0.082, pele), (joelho, tornozelo, h * 0.062, pele)])
        # meia
        meia = _ponta(tornozelo, math.pi + ang, h * 0.03)
        p.setPen(QPen(QColor("#dfe3e8") if longe else QColor("#ffffff"), h * 0.06, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
        p.drawLine(tornozelo, meia)
        tenis(tornozelo, ang, longe)
        # perna do calção
        fim = _ponta(quadril, ang + (math.atan2(joelho.x() - quadril.x(), joelho.y() - quadril.y()) - ang), coxa * 0.3)
        _membros(p, [(quadril, fim, h * 0.088, CALCAO.lighter(118) if longe else CALCAO)])

    def desenhar_braco(fase, longe):
        if correndo:
            a = -0.8 * math.sin(fase) + 0.05
            cot = 1.75
        elif acenando and not longe:
            a = math.pi * 0.82
            cot = -0.4 + 0.45 * math.sin(passada * 3)
        else:
            a, cot = 0.04, 0.12
        cotovelo = _ponta(ombro, a, braco)
        mao = _ponta(cotovelo, a + cot, antebraco)
        pele = PELE.darker(112) if longe else PELE
        _membros(p, [(ombro, cotovelo, h * 0.05, pele), (cotovelo, mao, h * 0.046, pele)])
        p.setPen(QPen(CONTORNO, 1.2))
        p.setBrush(pele)
        p.drawEllipse(mao, h * 0.027, h * 0.027)
        # manga da camiseta
        _membros(p, [(ombro, _ponta(ombro, a, braco * 0.35), h * 0.07, cor.darker(125) if longe else cor)])

    desenhar_braco(passada + math.pi, True)
    desenhar_perna(passada + math.pi, True)
    # tronco: camiseta em forma de trapézio
    p.save()
    p.translate(quadril)
    p.rotate(-math.degrees(inclina))
    corpo = QPainterPath()
    corpo.moveTo(-h * 0.06, 0)
    corpo.cubicTo(-h * 0.075, -tronco * 0.5, -h * 0.085, -tronco * 0.85, -h * 0.06, -tronco - h * 0.02)
    corpo.lineTo(h * 0.045, -tronco - h * 0.02)
    corpo.cubicTo(h * 0.085, -tronco * 0.75, h * 0.07, -tronco * 0.3, h * 0.065, 0)
    corpo.closeSubpath()
    p.setPen(QPen(CONTORNO, 1.4))
    p.setBrush(cor)
    p.drawPath(corpo)
    # faixa lateral e número
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(cor.lighter(125))
    p.drawRect(QRectF(-h * 0.012, -tronco, h * 0.014, tronco))
    p.setBrush(QColor("#ffffff"))
    num = QRectF(h * 0.012, -tronco * 0.68, h * 0.05, h * 0.06)
    p.drawRoundedRect(num, 2, 2)
    p.setPen(CONTORNO)
    p.setFont(fonte(max(5.0, h * 0.026), QFont.Weight.Bold))
    p.drawText(num, Qt.AlignmentFlag.AlignCenter, "7")
    # calção
    p.setPen(QPen(CONTORNO, 1.3))
    p.setBrush(CALCAO)
    p.drawRoundedRect(QRectF(-h * 0.065, -h * 0.03, h * 0.13, h * 0.06), h * 0.022, h * 0.022)
    p.restore()
    # pescoço e cabeça
    nuca = _ponta(quadril, math.pi + inclina, tronco + h * 0.03)
    centro = _ponta(quadril, math.pi + inclina * 0.7, tronco + h * 0.03 + cabeca * 0.95)
    _membros(p, [(ombro, nuca, h * 0.045, PELE)])
    p.save()
    p.translate(centro)
    p.rotate(math.degrees(inclina) * 0.5)
    k = cabeca
    rosto = QPainterPath()
    rosto.addEllipse(QPointF(0, 0), k * 0.92, k)
    nariz = QPainterPath()
    nariz.moveTo(k * 0.8, -k * 0.15)
    nariz.quadTo(k * 1.12, k * 0.12, k * 0.82, k * 0.22)
    nariz.closeSubpath()
    queixo = QPainterPath()
    queixo.addEllipse(QPointF(k * 0.35, k * 0.55), k * 0.5, k * 0.42)
    cab = rosto.united(nariz).united(queixo)
    p.setPen(QPen(CONTORNO, 1.4))
    p.setBrush(PELE)
    p.drawPath(cab)
    # cabelo
    cabelo = QPainterPath()
    cabelo.addEllipse(QPointF(-k * 0.12, -k * 0.28), k * 0.92, k * 0.8)
    corte = QPainterPath()
    corte.addRect(QRectF(k * 0.05, -k * 0.38, k * 1.2, k * 1.6))
    corte2 = QPainterPath()
    corte2.addRect(QRectF(-k * 0.3, k * 0.02, k * 1.6, k * 1.4))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(CABELO)
    p.drawPath(cabelo.subtracted(corte).subtracted(corte2).intersected(cab.united(cabelo)))
    p.drawPath(cabelo.intersected(QPainterPath(QPointF(0, 0))) if False else QPainterPath())
    # faixa na testa (com as pontas voando)
    p.setBrush(cor.lighter(110))
    p.setPen(QPen(CONTORNO, 1))
    vento = math.sin(passada * 2.2) * k * 0.18 if correndo else 0.0
    faixa = QPainterPath()
    faixa.addRoundedRect(QRectF(-k * 0.95, -k * 0.56, k * 1.85, k * 0.3), 2, 2)
    pontas = QPainterPath()
    pontas.moveTo(-k * 0.85, -k * 0.5)
    pontas.lineTo(-k * 1.75, -k * 0.62 + vento)
    pontas.lineTo(-k * 1.6, -k * 0.28 + vento * 1.3)
    pontas.lineTo(-k * 0.85, -k * 0.3)
    pontas.closeSubpath()
    p.drawPath(faixa.united(pontas).intersected(cab.united(pontas)))
    # orelha, olho, sobrancelha e boca
    p.setPen(QPen(CONTORNO, 1))
    p.setBrush(PELE.darker(108))
    p.drawEllipse(QPointF(-k * 0.12, k * 0.05), k * 0.16, k * 0.22)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(CONTORNO)
    p.drawEllipse(QPointF(k * 0.5, -k * 0.02), k * 0.09, k * 0.13)
    p.setPen(QPen(CONTORNO, max(1.0, h * 0.007), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.setBrush(Qt.BrushStyle.NoBrush)
    if tropeco > 0.3:
        p.drawLine(QPointF(k * 0.3, -k * 0.24), QPointF(k * 0.7, -k * 0.16))
        p.drawArc(QRectF(k * 0.42, k * 0.42, k * 0.36, k * 0.22), 20 * 16, 140 * 16)
    else:
        p.drawLine(QPointF(k * 0.32, -k * 0.22), QPointF(k * 0.68, -k * 0.24))
        p.drawArc(QRectF(k * 0.38, k * 0.22, k * 0.42, k * 0.32), 200 * 16, 120 * 16)
    p.restore()
    desenhar_perna(passada, False)
    desenhar_braco(passada, False)
    p.restore()
