"""Cores e desenhos comuns. Tudo vem da paleta do KDE (Doors Claro/Escuro):
a cor de destaque das Configurações do KDE é a cor principal do app."""

import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QPainter, QPainterPath, QPalette, QPen, QRadialGradient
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


PELE = QColor("#f2b07e")
PELE_SOMBRA = QColor("#d98757")
PELE_BRILHO = QColor("#ffd7b5")
CABELO = QColor("#8a4b22")
CABELO_SOMBRA = QColor("#5e3014")
CALCAO = QColor("#34495e")
CONTORNO = QColor("#2a1d17")


def _ponta(origem, ang, comp):
    """Ponto a `comp` de `origem`, no ângulo `ang` (0 = para baixo, positivo = para a frente)."""
    return QPointF(origem.x() + math.sin(ang) * comp, origem.y() + math.cos(ang) * comp)


def _forma(a, b, ra, rb, bojo=None):
    """Membro afinando de a (raio ra) até b (raio rb). bojo = (posição 0..1, lado ±1, raio):
    um músculo (panturrilha, coxa, bíceps) saindo para um dos lados."""
    dx, dy = b.x() - a.x(), b.y() - a.y()
    n = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / n, dx / n
    cam = QPainterPath()
    cam.moveTo(a.x() + nx * ra, a.y() + ny * ra)
    cam.lineTo(b.x() + nx * rb, b.y() + ny * rb)
    cam.lineTo(b.x() - nx * rb, b.y() - ny * rb)
    cam.lineTo(a.x() - nx * ra, a.y() - ny * ra)
    cam.closeSubpath()
    for c, r in ((a, ra), (b, rb)):
        bola = QPainterPath()
        bola.addEllipse(c, r, r)
        cam = cam.united(bola)
    if bojo:
        t, lado, r = bojo
        cx = a.x() + dx * t + nx * lado * (ra + (rb - ra) * t) * 0.45
        cy = a.y() + dy * t + ny * lado * (ra + (rb - ra) * t) * 0.45
        m = QPainterPath()
        m.addEllipse(QPointF(cx, cy), r, r)
        cam = cam.united(m)
    return cam.simplified(), (nx, ny)


def _pintar(p, cam, cor, sombra, luz, traco, brilho=None):
    """Preenche com contorno grosso e sombra (cel shading) no lado oposto à luz (vetor `luz`)."""
    caneta = QPen(CONTORNO, traco, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(caneta)
    p.setBrush(cor)
    p.drawPath(cam)
    if sombra is not None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(sombra)
        p.drawPath(cam.subtracted(cam.translated(luz[0], luz[1])))
        p.setPen(caneta)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(cam)
    if brilho is not None:
        a, b, cor_b = brilho
        p.setPen(QPen(cor_b, traco * 1.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(a, b)


def _membro(pontos, raios, bojos=()):
    """Braço ou perna inteiro numa forma só (sem emenda no joelho/cotovelo)."""
    cam = QPainterPath()
    normais = []
    for i in range(len(pontos) - 1):
        seg, n = _forma(pontos[i], pontos[i + 1], raios[i], raios[i + 1], bojos[i] if i < len(bojos) else None)
        cam = cam.united(seg)
        normais.append(n)
    return cam.simplified(), normais


def sombra_chao(p, chao, largura, forca=1.0):
    """Sombra suave e achatada no chão."""
    p.save()
    p.setPen(Qt.PenStyle.NoPen)
    g = QRadialGradient(chao, largura / 2)
    g.setColorAt(0.0, QColor(0, 0, 0, int(85 * forca)))
    g.setColorAt(0.6, QColor(0, 0, 0, int(45 * forca)))
    g.setColorAt(1.0, QColor(0, 0, 0, 0))
    p.setBrush(g)
    p.translate(chao)
    p.scale(1.0, 0.16)
    p.translate(-chao)
    p.drawEllipse(chao, largura / 2, largura / 2)
    p.restore()


def _entre(a, b, t, desloc=0.0, normal=(0, 0)):
    return QPointF(a.x() + (b.x() - a.x()) * t + normal[0] * desloc, a.y() + (b.y() - a.y()) * t + normal[1] * desloc)


def corredor(p, chao, altura, cor, passada=0.0, correndo=True, tropeco=0.0, acenando=False):
    """Atleta de perfil (virado para a direita), estilo desenho animado: contorno grosso,
    músculos, sombra e brilho. Regata branca, calção e tênis com a cor de destaque.
    chao = ponto no chão sob o quadril; passada = fase da corrida (radianos)."""
    h = altura
    tr = max(1.4, h * 0.011)  # espessura do contorno
    coxa, canela = h * 0.235, h * 0.24
    tronco = h * 0.27
    braco, antebraco = h * 0.15, h * 0.14
    k = h * 0.085  # raio da cabeça
    regata = QColor("#f7f9fb")
    regata_sombra = mix(QColor("#cfdbe6"), cor, 0.25)
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    if correndo:
        balanco = (1 - abs(math.sin(passada))) * h * 0.03
        inclina = 0.22 - 0.4 * tropeco
    else:
        balanco, inclina = 0.0, 0.03
    quadril = QPointF(chao.x(), chao.y() - (coxa + canela) * (0.92 if correndo else 0.99) - balanco)
    ombro = _ponta(quadril, math.pi + inclina, tronco)
    # sombra no chão: encolhe e clareia quando ele sobe na passada
    subida = balanco / (h * 0.03) if correndo else 0.0
    sombra_chao(p, QPointF(chao.x() + h * 0.03, chao.y() + h * 0.004), h * (0.42 - 0.06 * subida), 1.0 - 0.3 * subida)

    def perna(fase, perto):
        if correndo:
            a_coxa = 0.66 * math.sin(fase) + 0.12
            dobra = 0.3 + 1.55 * max(0.0, math.cos(fase - 0.35)) ** 2 + 0.25 * max(0.0, -math.sin(fase))
        else:
            a_coxa, dobra = (0.06, 0.08) if perto else (-0.05, 0.04)
        joelho = _ponta(quadril, a_coxa, coxa)
        tornozelo = _ponta(joelho, a_coxa - dobra, canela)
        return joelho, tornozelo, a_coxa - dobra

    def tenis(tornozelo, ang, longe):
        p.save()
        p.translate(tornozelo)
        p.rotate(-math.degrees(ang) * 0.75)
        corpo = cor.darker(130) if longe else cor
        sola = QPainterPath()
        sola.addRoundedRect(QRectF(-h * 0.04, h * 0.012, h * 0.13, h * 0.028), h * 0.014, h * 0.014)
        cabedal = QPainterPath()
        cabedal.moveTo(-h * 0.035, h * 0.02)
        cabedal.cubicTo(-h * 0.045, -h * 0.03, h * 0.0, -h * 0.04, h * 0.03, -h * 0.01)
        cabedal.cubicTo(h * 0.06, h * 0.0, h * 0.09, h * 0.0, h * 0.088, h * 0.02)
        cabedal.closeSubpath()
        p.setPen(QPen(CONTORNO, tr, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.setBrush(QColor("#e9edf2") if longe else QColor("#ffffff"))
        p.drawPath(sola)
        p.setBrush(corpo)
        p.drawPath(cabedal)
        # cadarço e listra
        p.setPen(QPen(QColor("#ffffff"), max(1.0, tr * 0.7), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for i in range(3):
            x = h * (0.005 + 0.014 * i)
            p.drawLine(QPointF(x, -h * 0.022 + i * h * 0.004), QPointF(x + h * 0.008, -h * 0.012 + i * h * 0.004))
        p.setPen(QPen(corpo.lighter(150), max(1.0, tr * 0.8), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(-h * 0.02, h * 0.008), QPointF(h * 0.05, h * 0.005))
        p.restore()

    luz = (h * 0.028, -h * 0.012)  # luz vindo da frente e de cima

    def desenhar_perna(fase, longe):
        joelho, tornozelo, ang = perna(fase, not longe)
        pele = PELE.darker(112) if longe else PELE
        sombra = PELE_SOMBRA.darker(112) if longe else PELE_SOMBRA
        cam, (n1, n2) = _membro((quadril, joelho, tornozelo), (h * 0.058, h * 0.04, h * 0.026),
                                ((0.45, 1, h * 0.05), (0.12, -1, h * 0.04)))
        tenis(tornozelo, ang, longe)
        _pintar(p, cam, pele, sombra, luz, tr, None if longe else
                (_entre(joelho, tornozelo, 0.2, h * 0.022, n2), _entre(joelho, tornozelo, 0.55, h * 0.016, n2), PELE_BRILHO))
        # perna do calção, com a listra na cor de destaque
        fim = _entre(quadril, joelho, 0.55)
        s_cam, s_n = _forma(quadril, fim, h * 0.072, h * 0.064)
        _pintar(p, s_cam, CALCAO.darker(118) if longe else CALCAO, CALCAO.darker(140), luz, tr)
        if not longe:
            p.setPen(QPen(cor, h * 0.018, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
            p.drawLine(_entre(quadril, fim, 0.1, h * 0.045, s_n), _entre(quadril, fim, 0.97, h * 0.035, s_n))
            p.setPen(QPen(CONTORNO, tr, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(s_cam)

    def desenhar_braco(fase, longe):
        if correndo:
            a = -0.85 * math.sin(fase) + 0.05
            cot = 1.75
        elif acenando and not longe:
            a = math.pi * 0.82
            cot = -0.4 + 0.45 * math.sin(passada * 3)
        else:
            a, cot = 0.04, 0.12
        cotovelo = _ponta(ombro, a, braco)
        mao = _ponta(cotovelo, a + cot, antebraco)
        pele = PELE.darker(112) if longe else PELE
        sombra = PELE_SOMBRA.darker(112) if longe else PELE_SOMBRA
        cam, (n1, n2) = _membro((ombro, cotovelo, mao), (h * 0.05, h * 0.034, h * 0.03),
                                ((0.45, -1, h * 0.04), (0.3, 1, h * 0.032)))
        punho = QPainterPath()
        punho.addEllipse(mao, h * 0.04, h * 0.037)
        cam = cam.united(punho).simplified()
        _pintar(p, cam, pele, sombra, luz, tr, None if longe else
                (_entre(ombro, cotovelo, 0.2, -h * 0.026, n1), _entre(ombro, cotovelo, 0.6, -h * 0.022, n1), PELE_BRILHO))
        # dedos do punho fechado
        p.setPen(QPen(CONTORNO, max(1.0, tr * 0.6), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(mao.x() + h * 0.006, mao.y() - h * 0.016), QPointF(mao.x() + h * 0.026, mao.y() - h * 0.004))

    desenhar_braco(passada + math.pi, True)
    desenhar_perna(passada + math.pi, True)

    # tronco: regata branca com sombra
    p.save()
    p.translate(quadril)
    p.rotate(-math.degrees(inclina))
    corpo = QPainterPath()
    corpo.moveTo(-h * 0.07, h * 0.01)
    corpo.cubicTo(-h * 0.095, -tronco * 0.45, -h * 0.105, -tronco * 0.85, -h * 0.06, -tronco - h * 0.03)
    corpo.lineTo(-h * 0.012, -tronco - h * 0.035)
    corpo.cubicTo(h * 0.01, -tronco * 0.86, h * 0.045, -tronco * 0.86, h * 0.06, -tronco - h * 0.025)
    corpo.cubicTo(h * 0.125, -tronco * 0.72, h * 0.1, -tronco * 0.3, h * 0.075, h * 0.01)
    corpo.closeSubpath()
    p.setPen(QPen(CONTORNO, tr, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(regata)
    p.drawPath(corpo)
    sombra = corpo.subtracted(corpo.translated(h * 0.03, -h * 0.01))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(regata_sombra)
    p.drawPath(sombra)
    p.setPen(QPen(CONTORNO, tr, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(corpo)
    # gola e cava em cor de destaque
    p.setPen(QPen(cor, h * 0.012, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawArc(QRectF(-h * 0.012, -tronco - h * 0.06, h * 0.06, h * 0.06), 200 * 16, 150 * 16)
    # cós do calção
    cos = QPainterPath()
    cos.addRoundedRect(QRectF(-h * 0.08, -h * 0.03, h * 0.16, h * 0.06), h * 0.02, h * 0.02)
    p.setPen(QPen(CONTORNO, tr))
    p.setBrush(CALCAO)
    p.drawPath(cos)
    p.setPen(QPen(cor, h * 0.012))
    p.drawLine(QPointF(-h * 0.07, -h * 0.018), QPointF(h * 0.07, -h * 0.018))
    p.restore()

    # cabeça
    nuca = _ponta(quadril, math.pi + inclina, tronco + h * 0.02)
    centro = _ponta(quadril, math.pi + inclina * 0.6, tronco + h * 0.035 + k * 0.95)
    pesc, _ = _forma(_ponta(ombro, 0, -h * 0.005), nuca, h * 0.036, h * 0.033)
    _pintar(p, pesc, PELE, PELE_SOMBRA, luz, tr)
    p.save()
    p.translate(centro)
    p.rotate(math.degrees(inclina) * 0.4)
    cab = QPainterPath()
    cab.addEllipse(QPointF(0, 0), k * 0.9, k)
    queixo = QPainterPath()
    queixo.moveTo(-k * 0.2, k * 0.6)
    queixo.cubicTo(k * 0.2, k * 1.15, k * 0.75, k * 0.95, k * 0.85, k * 0.45)
    queixo.lineTo(k * 0.5, -k * 0.2)
    queixo.closeSubpath()
    nariz = QPainterPath()
    nariz.moveTo(k * 0.82, -k * 0.12)
    nariz.cubicTo(k * 1.12, k * 0.12, k * 1.05, k * 0.25, k * 0.84, k * 0.24)
    nariz.closeSubpath()
    cab = cab.united(queixo).united(nariz).simplified()
    p.setPen(QPen(CONTORNO, tr, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(PELE)
    p.drawPath(cab)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(PELE_SOMBRA)
    p.drawPath(cab.subtracted(cab.translated(k * 0.18, -k * 0.05)))
    # cabelo com topete
    cabelo = QPainterPath()
    cabelo.moveTo(-k * 0.92, k * 0.25)
    cabelo.cubicTo(-k * 1.05, -k * 0.6, -k * 0.6, -k * 1.15, k * 0.1, -k * 1.12)
    cabelo.cubicTo(k * 0.55, -k * 1.25, k * 0.95, -k * 1.0, k * 0.95, -k * 0.62)
    cabelo.cubicTo(k * 0.7, -k * 0.78, k * 0.45, -k * 0.7, k * 0.25, -k * 0.62)
    cabelo.cubicTo(k * 0.05, -k * 0.55, -k * 0.15, -k * 0.35, -k * 0.3, -k * 0.05)
    cabelo.cubicTo(-k * 0.45, k * 0.15, -k * 0.6, k * 0.3, -k * 0.92, k * 0.25)
    cabelo.closeSubpath()
    p.setPen(QPen(CONTORNO, tr, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(CABELO)
    p.drawPath(cabelo)
    p.setPen(QPen(CABELO_SOMBRA, tr * 0.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawArc(QRectF(-k * 0.7, -k * 0.95, k * 1.0, k * 0.9), 100 * 16, 80 * 16)
    p.setPen(QPen(QColor("#c07a45"), tr * 0.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawArc(QRectF(-k * 0.1, -k * 1.05, k * 0.8, k * 0.6), 40 * 16, 80 * 16)
    # orelha
    p.setPen(QPen(CONTORNO, tr))
    p.setBrush(PELE)
    p.drawEllipse(QPointF(-k * 0.12, k * 0.12), k * 0.17, k * 0.24)
    p.setPen(QPen(PELE_SOMBRA, tr * 0.8))
    p.drawArc(QRectF(-k * 0.2, k * 0.0, k * 0.16, k * 0.24), 90 * 16, 180 * 16)
    # olho determinado, sobrancelha, boca
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#ffffff"))
    olho = QRectF(k * 0.42, -k * 0.2, k * 0.3, k * 0.2)
    p.drawEllipse(olho)
    p.setBrush(CONTORNO)
    p.drawEllipse(QPointF(k * 0.64, -k * 0.1), k * 0.08, k * 0.09)
    p.setPen(QPen(CONTORNO, tr, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawArc(olho, 20 * 16, 150 * 16)
    if tropeco > 0.3:
        p.drawLine(QPointF(k * 0.38, -k * 0.4), QPointF(k * 0.78, -k * 0.3))
        p.drawArc(QRectF(k * 0.45, k * 0.42, k * 0.34, k * 0.2), 20 * 16, 140 * 16)
    else:
        p.drawLine(QPointF(k * 0.38, -k * 0.3), QPointF(k * 0.8, -k * 0.38))
        p.drawArc(QRectF(k * 0.42, k * 0.22, k * 0.4, k * 0.3), 200 * 16, 110 * 16)
    p.restore()
    desenhar_perna(passada, False)
    desenhar_braco(passada, False)
    p.restore()
