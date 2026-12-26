"""Cores e desenhos comuns. Tudo vem da paleta do KDE (Alpendre Claro/Escuro):
a cor de destaque das Configurações do KDE é a cor principal do app."""

import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QPainter, QPainterPath, QPalette, QPen, QRadialGradient, QTransform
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


_MONO = []  # família escolhida (procurada uma vez só: fonte_mono é chamada a cada quadro)


def fonte_mono(tamanho):
    """Noto Sans Mono (dependência do pacote: fonts-noto-mono), para o texto ser igual em todas as
    máquinas e combinar com a Noto Sans; sem ela, a de largura fixa do sistema."""
    if not _MONO:
        _MONO.append("Noto Sans Mono" if "Noto Sans Mono" in QFontDatabase.families() else None)
    if _MONO[0]:
        f = QFont(_MONO[0])
        f.setStyleHint(QFont.StyleHint.Monospace)
        f.setFixedPitch(True)
    else:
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


def _entre(a, b, t, desloc=0.0, normal=(0, 0)):
    return QPointF(a.x() + (b.x() - a.x()) * t + normal[0] * desloc, a.y() + (b.y() - a.y()) * t + normal[1] * desloc)


def _normal(a, b):
    dx, dy = b.x() - a.x(), b.y() - a.y()
    n = math.hypot(dx, dy) or 1.0
    return -dy / n, dx / n


def _curva(cam, pts, fechar_em=None):
    """Liga os pontos com curvas suaves (Catmull-Rom), a partir do ponto atual do caminho."""
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i > 0 else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = QPointF(p1.x() + (p2.x() - p0.x()) / 6, p1.y() + (p2.y() - p0.y()) / 6)
        c2 = QPointF(p2.x() - (p3.x() - p1.x()) / 6, p2.y() - (p3.y() - p1.y()) / 6)
        cam.cubicTo(c1, c2, p2)


def _liso(pontos, perfil):
    """Braço ou perna inteiro com contorno liso. pontos = articulações; perfil = lista de
    (segmento, t, largura de um lado, largura do outro). O lado "+" é o de trás quando o
    membro aponta para baixo. Devolve o caminho e as normais de cada segmento."""
    normais = [_normal(pontos[i], pontos[i + 1]) for i in range(len(pontos) - 1)]
    mais, menos = [], []
    for seg, t, wm, wn in perfil:
        a, b = pontos[seg], pontos[seg + 1]
        nx, ny = normais[seg]
        if t <= 0 and seg > 0 or t >= 1 and seg + 1 < len(normais):
            outro = normais[seg - 1] if t <= 0 else normais[seg + 1]
            nx, ny = nx + outro[0], ny + outro[1]
            n = math.hypot(nx, ny) or 1.0
            nx, ny = nx / n, ny / n
        c = _entre(a, b, t)
        mais.append(QPointF(c.x() + nx * wm, c.y() + ny * wm))
        menos.append(QPointF(c.x() - nx * wn, c.y() - ny * wn))
    cam = QPainterPath()
    cam.moveTo(mais[0])
    _curva(cam, mais)
    # ponta arredondada
    a, b = pontos[-2], pontos[-1]
    dx, dy = b.x() - a.x(), b.y() - a.y()
    n = math.hypot(dx, dy) or 1.0
    w = (perfil[-1][2] + perfil[-1][3]) * 0.7
    fim_m, fim_n = mais[-1], menos[-1]
    cam.cubicTo(QPointF(fim_m.x() + dx / n * w, fim_m.y() + dy / n * w),
                QPointF(fim_n.x() + dx / n * w, fim_n.y() + dy / n * w), fim_n)
    _curva(cam, menos[::-1])
    a, b = pontos[0], pontos[1]
    dx, dy = b.x() - a.x(), b.y() - a.y()
    n = math.hypot(dx, dy) or 1.0
    w = (perfil[0][2] + perfil[0][3]) * 0.6
    cam.cubicTo(QPointF(menos[0].x() - dx / n * w, menos[0].y() - dy / n * w),
                QPointF(mais[0].x() - dx / n * w, mais[0].y() - dy / n * w), mais[0])
    cam.closeSubpath()
    cam.setFillRule(Qt.FillRule.WindingFill)
    return cam.simplified(), normais


def _pintar(p, cam, cor, sombra, luz, traco):
    """Preenche com contorno grosso e sombra (cel shading) no lado oposto à luz (vetor `luz`)."""
    caneta = QPen(CONTORNO, traco, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(cor)
    p.drawPath(cam)
    if sombra is not None:
        p.setBrush(sombra)
        p.drawPath(cam.subtracted(cam.translated(luz[0], luz[1])))
    p.setPen(caneta)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(cam)


def _risco(p, cor, larg, *pts):
    """Traço curvo (brilho, dobra do músculo, dedos)."""
    cam = QPainterPath()
    cam.moveTo(pts[0])
    if len(pts) == 3:
        cam.quadTo(pts[1], pts[2])
    else:
        cam.lineTo(pts[1])
    p.setPen(QPen(cor, larg, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(cam)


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


def pose_perna(f):
    """Corrida realista (sem exageros): ângulo da coxa (0 = para baixo, + = para a frente)
    e dobra do joelho para a fase f. Passada curta, pé pousando embaixo do corpo e o
    calcanhar subindo perto do bumbum logo depois de sair do chão."""
    f = math.fmod(f, 2 * math.pi)
    if f < 0:
        f += 2 * math.pi
    a_coxa = 0.42 * math.sin(f) + 0.06
    if f < math.pi / 2 or f > 3 * math.pi / 2:
        # balanço: a perna vem de trás para a frente, dobrando muito no começo
        u = (math.fmod(f + math.pi / 2, 2 * math.pi)) / math.pi
        dobra = 0.18 + 1.95 * math.sin(math.pi * u ** 0.6)
    else:
        # apoio: joelho quase esticado, amortecendo um pouco no meio
        v = (f - math.pi / 2) / math.pi
        dobra = 0.18 + 0.28 * math.sin(math.pi * v)
    return a_coxa, dobra


def pose_braco(f):
    """Braço oposto à perna do mesmo lado, dobrado perto de 90°, junto do corpo."""
    a = -0.5 * math.sin(f) + 0.05
    return a, 1.55 + 0.25 * math.sin(f)


def corredor(p, chao, altura, cor, passada=0.0, correndo=True, tropeco=0.0, acenando=False):
    """Atleta de perfil (virado para a direita), estilo desenho animado: contorno grosso,
    sombra e brilho. Regata branca, calção com faixa e tênis na cor de destaque.
    chao = ponto no chão sob o quadril; passada = fase da corrida (radianos)."""
    h = altura
    tr = max(1.0, h * 0.006)  # espessura do contorno (fino, como na referência)
    coxa, canela = h * 0.24, h * 0.245
    tronco = h * 0.255
    braco, antebraco = h * 0.15, h * 0.135
    k = h * 0.09  # raio da cabeça
    regata = QColor("#f8f6ee")
    regata_sombra = QColor("#cfe3ee")
    luz = (h * 0.03, -h * 0.014)  # luz vindo da frente e de cima
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    if correndo:
        # o pé mais baixo sempre no chão; o corpo sobe um pouco quando as pernas se abrem
        alt = 0.0
        for fs in (passada, passada + math.pi):
            a_c, d = pose_perna(fs)
            alt = max(alt, math.cos(a_c) * coxa + math.cos(a_c - d) * canela)
        balanco = math.sin(passada) ** 2 * h * 0.014
        inclina = 0.1 - 0.4 * tropeco  # quase reto
        quadril = QPointF(chao.x(), chao.y() - alt - h * 0.035 - balanco)
    else:
        balanco, inclina = 0.0, 0.0
        quadril = QPointF(chao.x(), chao.y() - (coxa + canela) * 0.99)
    ombro = _ponta(quadril, math.pi - inclina, tronco)
    subida = balanco / (h * 0.03) if correndo else 0.0
    sombra_chao(p, QPointF(chao.x() + h * 0.03, chao.y() + h * 0.004), h * (0.42 - 0.06 * subida), 1.0 - 0.3 * subida)

    def pele_de(longe):
        return (PELE.darker(112), PELE_SOMBRA.darker(112)) if longe else (PELE, PELE_SOMBRA)

    def perna(fase, perto):
        if correndo:
            a_coxa, dobra = pose_perna(fase)
        else:
            a_coxa, dobra = (0.04, 0.04) if perto else (-0.04, 0.02)
        joelho = _ponta(quadril, a_coxa, coxa)
        tornozelo = _ponta(joelho, a_coxa - dobra, canela)
        return joelho, tornozelo, a_coxa - dobra

    def tenis(tornozelo, ang, longe):
        p.save()
        p.translate(tornozelo)
        p.rotate(-math.degrees(ang) * 0.75)
        p.scale(h * 1.25, h * 1.25)
        t = tr / (h * 1.25)
        corpo = cor.darker(135) if longe else cor
        caneta = QPen(CONTORNO, t, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        cabedal = QPainterPath()
        cabedal.moveTo(-0.036, 0.018)
        cabedal.cubicTo(-0.048, -0.025, -0.035, -0.05, -0.01, -0.05)
        cabedal.cubicTo(0.005, -0.03, 0.02, -0.024, 0.05, -0.016)
        cabedal.cubicTo(0.09, -0.006, 0.1, 0.008, 0.097, 0.022)
        cabedal.closeSubpath()
        sola = QPainterPath()
        sola.moveTo(-0.04, 0.012)
        sola.lineTo(0.098, 0.014)
        sola.cubicTo(0.104, 0.024, 0.1, 0.036, 0.085, 0.036)
        sola.lineTo(-0.03, 0.036)
        sola.cubicTo(-0.045, 0.036, -0.048, 0.02, -0.04, 0.012)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(corpo)
        p.drawPath(cabedal)
        p.setBrush(corpo.darker(125))
        p.drawPath(cabedal.subtracted(cabedal.translated(0.008, -0.006)))
        p.setPen(caneta)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(cabedal)
        p.setBrush(QColor("#e8e4d8") if longe else QColor("#fbf8ef"))
        p.drawPath(sola)
        # cadarço e detalhe lateral
        _risco(p, CONTORNO, t * 0.8, QPointF(0.006, -0.034), QPointF(0.034, -0.018))
        _risco(p, CONTORNO, t * 0.7, QPointF(0.008, -0.031), QPointF(0.014, -0.019))
        _risco(p, CONTORNO, t * 0.7, QPointF(0.02, -0.026), QPointF(0.026, -0.014))
        _risco(p, corpo.lighter(160), t * 1.1, QPointF(-0.025, 0.002), QPointF(0.02, -0.003), QPointF(0.06, 0.006))
        p.restore()

    def desenhar_perna(fase, longe):
        joelho, tornozelo, ang = perna(fase, not longe)
        pele, sombra = pele_de(longe)
        # lado "+" = trás da perna (posterior da coxa, panturrilha); "-" = frente (coxa, canela)
        cam, (n1, n2) = _liso((quadril, joelho, tornozelo), (
            (0, 0.0, h * 0.06, h * 0.062),
            (0, 0.45, h * 0.05, h * 0.07),
            (0, 0.85, h * 0.04, h * 0.05),
            (1, 0.0, h * 0.038, h * 0.042),
            (1, 0.3, h * 0.05, h * 0.036),
            (1, 0.7, h * 0.03, h * 0.03),
            (1, 1.0, h * 0.023, h * 0.025)))
        _pintar(p, cam, pele, sombra, luz, tr)
        tenis(tornozelo, ang, longe)  # por cima: o tornozelo fica dentro do tênis
        if not longe:
            _risco(p, PELE_BRILHO, tr * 1.3, _entre(joelho, tornozelo, 0.25, -h * 0.018, n2),
                   _entre(joelho, tornozelo, 0.45, -h * 0.022, n2), _entre(joelho, tornozelo, 0.65, -h * 0.016, n2))
            _risco(p, PELE_BRILHO, tr * 1.3, _entre(quadril, joelho, 0.6, -h * 0.045, n1),
                   _entre(quadril, joelho, 0.78, -h * 0.042, n1), _entre(quadril, joelho, 0.92, -h * 0.03, n1))
        # perna do calção
        fim = _entre(quadril, joelho, 0.55)
        s_cam, (s_n,) = _liso((quadril, fim), ((0, 0.0, h * 0.062, h * 0.062), (0, 1.0, h * 0.056, h * 0.068)))
        _pintar(p, s_cam, CALCAO.darker(118) if longe else CALCAO, CALCAO.darker(145), luz, tr)
        if not longe:
            # faixa curva na cor de destaque, como a da referência
            # (começa no meio da coxa, longe da mão que passa pelo quadril)
            _risco(p, cor, h * 0.018, _entre(quadril, fim, 0.45, h * 0.045, s_n),
                   _entre(quadril, fim, 0.8, h * 0.0, s_n), _entre(quadril, fim, 0.95, -h * 0.045, s_n))
            p.setPen(QPen(CONTORNO, tr, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(s_cam)

    def transf_mao(mao, cotovelo):
        """Sistema da mão: x ao longo do antebraço, polegar sempre para o lado de cima."""
        ang = math.degrees(math.atan2(mao.y() - cotovelo.y(), mao.x() - cotovelo.x()))
        m = QTransform()
        m.translate(mao.x(), mao.y())
        m.rotate(ang)
        if math.cos(math.radians(ang)) < 0:
            m.scale(1, -1)
        m.scale(h, h)
        return m

    def costas_mao():
        cam = QPainterPath()
        cam.addRoundedRect(QRectF(-0.03, -0.027, 0.054, 0.056), 0.012, 0.012)
        return cam

    def punho(mao, cotovelo, pele, sombra, longe):
        """Dedos e polegar da mão fechada (a mão em si já foi pintada junto com o braço)."""
        p.save()
        p.setTransform(transf_mao(mao, cotovelo), True)
        t = tr / h
        caneta = QPen(CONTORNO, t, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        if longe:
            # mão esquerda (atrás do corpo): vemos a palma, com as pontas dos quatro dedos
            # dobrados e o polegar atravessando por cima deles
            for i in range(4):
                dedo = QPainterPath()
                dedo.addRoundedRect(QRectF(0.01, -0.026 + i * 0.0138, 0.03, 0.0148), 0.0072, 0.0072)
                _pintar(p, dedo, pele, sombra, (0.0, -0.005), t * 0.85)
            pol = QPainterPath()
            pol.moveTo(-0.016, -0.03)
            pol.cubicTo(0.0, -0.036, 0.022, -0.03, 0.03, -0.018)
            pol.cubicTo(0.034, -0.01, 0.026, -0.006, 0.018, -0.01)
            pol.cubicTo(0.008, -0.014, -0.004, -0.016, -0.014, -0.014)
            pol.closeSubpath()
            p.setPen(caneta)
            p.setBrush(pele)
            p.drawPath(pol)
            p.setPen(QPen(CONTORNO, t * 0.6))
            p.setBrush(PELE_BRILHO)
            p.drawEllipse(QPointF(0.024, -0.017), 0.005, 0.004)
        else:
            # mão direita (do nosso lado): vemos as costas da mão, com os nós dos dedos
            # na frente e só a lateral do polegar aparecendo em cima
            nos = QPainterPath()
            nos.moveTo(0.02, -0.028)
            for i in range(4):
                y0 = -0.028 + i * 0.0142
                nos.cubicTo(0.04, y0 - 0.002, 0.04, y0 + 0.0162, 0.028, y0 + 0.0142)
            nos.lineTo(0.004, 0.03)
            nos.lineTo(0.004, -0.028)
            nos.closeSubpath()
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(pele)
            p.drawPath(nos)
            p.setPen(caneta)
            p.setBrush(Qt.BrushStyle.NoBrush)
            cont = QPainterPath()
            cont.moveTo(0.02, -0.028)
            for i in range(4):
                y0 = -0.028 + i * 0.0142
                cont.cubicTo(0.04, y0 - 0.002, 0.04, y0 + 0.0162, 0.028, y0 + 0.0142)
            p.drawPath(cont)
            # dobras entre os dedos
            for i in range(1, 4):
                y = -0.028 + i * 0.0142
                _risco(p, CONTORNO, t * 0.6, QPointF(0.026, y), QPointF(0.031, y))
            pol = QPainterPath()
            pol.moveTo(-0.02, -0.026)
            pol.cubicTo(-0.008, -0.038, 0.014, -0.038, 0.02, -0.03)
            pol.cubicTo(0.012, -0.026, -0.004, -0.024, -0.02, -0.026)
            pol.closeSubpath()
            p.setPen(caneta)
            p.setBrush(pele)
            p.drawPath(pol)
            _risco(p, PELE_BRILHO, t, QPointF(-0.02, -0.016), QPointF(0.0, -0.019))
        p.restore()

    def desenhar_braco(fase, longe):
        if correndo:
            a, cot = pose_braco(fase)
        elif acenando and not longe:
            a = math.pi * 0.82
            cot = -0.4 + 0.45 * math.sin(passada * 3)
        else:
            a, cot = 0.02, 0.1
        cotovelo = _ponta(ombro, a, braco)
        mao = _ponta(cotovelo, a + cot, antebraco)
        pele, sombra = pele_de(longe)
        cam, (n1, n2) = _liso((ombro, cotovelo, mao), (
            (0, 0.0, h * 0.046, h * 0.046),
            (0, 0.4, h * 0.042, h * 0.044),
            (0, 0.85, h * 0.032, h * 0.034),
            (1, 0.0, h * 0.03, h * 0.031),
            (1, 0.35, h * 0.034, h * 0.036),
            (1, 1.0, h * 0.024, h * 0.024)))
        # a mão faz parte do mesmo contorno do braço: sem risco no pulso
        cam = cam.united(transf_mao(mao, cotovelo).map(costas_mao())).simplified()
        _pintar(p, cam, pele, sombra, luz, tr)
        if not longe:
            _risco(p, PELE_BRILHO, tr * 1.3, _entre(ombro, cotovelo, 0.15, -h * 0.03, n1),
                   _entre(ombro, cotovelo, 0.4, -h * 0.034, n1), _entre(ombro, cotovelo, 0.7, -h * 0.026, n1))
        punho(mao, cotovelo, pele, sombra, longe)

    desenhar_braco(passada + math.pi, True)
    desenhar_perna(passada + math.pi, True)

    # tronco: regata branca com sombra azulada embaixo, inclinado para a frente
    p.save()
    p.translate(quadril)
    p.rotate(math.degrees(inclina))
    corpo = QPainterPath()
    corpo.moveTo(-h * 0.072, h * 0.02)
    corpo.cubicTo(-h * 0.09, -tronco * 0.4, -h * 0.1, -tronco * 0.8, -h * 0.06, -tronco - h * 0.02)
    corpo.lineTo(-h * 0.03, -tronco - h * 0.03)
    corpo.cubicTo(-h * 0.01, -tronco * 0.9, h * 0.025, -tronco * 0.9, h * 0.04, -tronco - h * 0.025)
    corpo.lineTo(h * 0.06, -tronco - h * 0.012)
    corpo.cubicTo(h * 0.12, -tronco * 0.75, h * 0.105, -tronco * 0.35, h * 0.078, h * 0.02)
    corpo.closeSubpath()
    _pintar(p, corpo, regata, regata_sombra, (h * 0.025, -h * 0.04), tr)
    # gola na cor de destaque
    _risco(p, cor, h * 0.01, QPointF(-h * 0.026, -tronco - h * 0.022),
           QPointF(h * 0.008, -tronco * 0.88), QPointF(h * 0.038, -tronco - h * 0.018))
    # cós do calção e quadril
    cos = QPainterPath()
    cos.addRoundedRect(QRectF(-h * 0.08, -h * 0.03, h * 0.16, h * 0.07), h * 0.03, h * 0.03)
    _pintar(p, cos, CALCAO, CALCAO.darker(145), (h * 0.02, -h * 0.02), tr)
    p.setPen(QPen(cor.lighter(115), h * 0.012, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawLine(QPointF(-h * 0.07, -h * 0.022), QPointF(h * 0.07, -h * 0.022))
    p.restore()

    # pescoço e cabeça
    nuca = _ponta(quadril, math.pi - inclina * 0.9, tronco + h * 0.05)
    centro = _ponta(quadril, math.pi - inclina * 0.8, tronco + h * 0.055 + k * 0.95)
    pesc, _ = _liso((_ponta(ombro, math.pi - inclina, -h * 0.01), nuca),
                    ((0, 0.0, h * 0.034, h * 0.034), (0, 1.0, h * 0.032, h * 0.03)))
    _pintar(p, pesc, PELE, PELE_SOMBRA, luz, tr)
    p.save()
    p.translate(centro)
    p.rotate(math.degrees(inclina) * 0.3)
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
        p.drawArc(QRectF(k * 0.52, k * 0.2, k * 0.3, k * 0.2), 200 * 16, 120 * 16)
    p.restore()
    desenhar_perna(passada, False)
    desenhar_braco(passada, False)
    p.restore()
