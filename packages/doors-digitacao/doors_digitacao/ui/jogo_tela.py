"""Desenho e tela dos jogos: Chuva de palavras, Fatiar palavras e Corrida contra o relógio."""

import math
import time

from PyQt6.QtCore import QElapsedTimer, QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QFontMetricsF, QIcon, QLinearGradient, QPainterPath, QPen, QRadialGradient
from PyQt6.QtWidgets import QHBoxLayout, QPushButton, QSizePolicy, QToolButton, QVBoxLayout, QWidget

from .. import jogo, teclado
from ..som import CALMA, CONCLUSAO, ERRO, ESPACO, JOGO, PALAVRA, TECLA, VIDA
from .componentes import rotulo, selo_acento, tecla_morta
from .atleta import atleta
from .estilo import OURO, Cores, alfa, estrela, fonte, fonte_mono, mix, pintor

SONS = {jogo.TECLA: TECLA, jogo.ESPACO: ESPACO, jogo.ERRO: ERRO, jogo.PALAVRA: PALAVRA, jogo.VIDA: VIDA,
        jogo.PERDEU: VIDA, jogo.VENCEU: CONCLUSAO, jogo.BRINDE: PALAVRA}

VERDE = QColor("#6ee7a0")
AMARELO = QColor("#ffd257")
VERMELHO = QColor("#ff6b6b")
BRANCO = QColor("#f6f7fb")
# cores das "frutas" do Fatiar
FRUTAS = ["#ff6b6b", "#ffa94d", "#ffd43b", "#69db7c", "#4dabf7", "#b197fc", "#f783ac"]

# Cenários da Corrida, um por fase (na ordem de jogo.FASES[CORRIDA]): céu (topo, meio, horizonte),
# astro, nuvens (opacidade, 0 = sem), cores de grama/pista/faixa, das marcas de distância, do "+N s"
# (brinde) e do "−N s" (multa por erro).
CENARIOS = (
    dict(fundo="parque", ceu=("#7cc6ff", "#d7f0ff", "#f2fbff"), astro=("sol", "#fff3b0"), nuvens=0.9,
         grama="#5aa864", pista="#d9825b", linha="#f6f7fb", rotulo="#2a4d2e", bonus="#1f7a3a", multa="#c92a2a"),
    dict(fundo="rio", ceu=("#58aee8", "#b8e2fb", "#e6f6ff"), astro=("sol", "#fff7c8"), nuvens=0.75,
         grama="#6fb86a", pista="#c97b55", linha="#f6f7fb", rotulo="#24463a", bonus="#1f7a3a", multa="#c92a2a"),
    dict(fundo="cidade", ceu=("#8fc4ec", "#d6e8f5", "#f1f5f9"), astro=("sol", "#fffbe0"), nuvens=0.55,
         grama="#a3aab2", pista="#4a4f57", linha="#ffd257", rotulo="#1d2330", bonus="#14532d", multa="#c92a2a"),
    dict(fundo="serra", ceu=("#3f78bd", "#9fc3e6", "#e2edf6"), astro=("sol", "#fffbe8"), nuvens=0.95,
         grama="#4e8a4a", pista="#a8785a", linha="#f6f7fb", rotulo="#1b301a", bonus="#14532d", multa="#c92a2a"),
    dict(fundo="estrada", ceu=("#3a2a63", "#d95f7a", "#ffc27a"), astro=("poente", "#ffe2a0"), nuvens=0.0,
         grama="#c99a5b", pista="#3d3a3f", linha="#ffd257", rotulo="#4a2a14", bonus="#7a2d00", multa="#a61e1e"),
    dict(fundo="estadio", ceu=("#070b1a", "#141d45", "#262c66"), astro=("lua", "#fdf3d0"), nuvens=0.0,
         grama="#2f7d3c", pista="#b4553a", linha="#f6f7fb", rotulo="#e8f1ff", bonus="#a6f4c5", multa="#ff8787"),
)


def _h(k, s=0):
    """Número pseudoaleatório estável em [0, 1) para o k-ésimo elemento de um cenário."""
    v = math.sin(k * 12.9898 + s * 78.233) * 43758.5453
    return v - math.floor(v)


def _repetir(W, cam, fator, passo, margem=80.0):
    """(índice estável, x na tela) de elementos a cada `passo` px do mundo, com paralaxe `fator`."""
    desloc = cam * fator
    k = math.floor((desloc - margem) / passo)
    while True:
        x = k * passo - desloc
        if x > W + margem:
            return
        yield k, x
        k += 1


def coracao(p, centro, tam, cheio):
    cam = QPainterPath()
    x, y, s = centro.x(), centro.y(), tam
    cam.moveTo(x, y + s * 0.35)
    cam.cubicTo(x - s * 0.9, y - s * 0.25, x - s * 0.45, y - s * 0.95, x, y - s * 0.4)
    cam.cubicTo(x + s * 0.45, y - s * 0.95, x + s * 0.9, y - s * 0.25, x, y + s * 0.35)
    p.setPen(QPen(alfa(BRANCO, 0.8), 1.5))
    p.setBrush(VERMELHO if cheio else alfa(BRANCO, 0.12))
    p.drawPath(cam)


class Tela(QWidget):
    """Área do jogo: desenha a partida e recebe as teclas."""

    def __init__(self, ao_digitar, ao_acento, parent=None):
        super().__init__(parent)
        self.ao_digitar = ao_digitar
        self.ao_acento = ao_acento
        self.acento = ""  # sinal da tecla morta já apertada, esperando a letra
        self.partida = None
        self.pausado = False
        self.motivo_pausa = ""
        self.pausa_pedida = False  # pausa pelo Esc: só sai com Esc ou clique
        self.recorde = 0
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_InputMethodEnabled)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumHeight(420)

    def _digitar(self, ch):
        self.acento = ""
        self.ao_digitar(ch)

    def _morta(self, e):
        """Tecla morta (acento): avisa a tela do jogo (ver componentes.tecla_morta)."""
        m = tecla_morta(e)
        if m is None:
            return False
        if self.acento != m[0]:
            self.ao_acento(*m)
        return True

    def event(self, e):
        # durante a partida o Tab não faz nada: ele levaria o teclado para o botão "Fases" e pausaria o jogo
        if (e.type() == e.Type.KeyPress and e.key() in (Qt.Key.Key_Tab, Qt.Key.Key_Backtab)
                and self.partida is not None and self.partida.ativa()):
            e.accept()
            return True
        return super().event(e)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Escape and self.partida is not None and self.partida.estado == jogo.JOGANDO:
            if not e.isAutoRepeat():
                self.pausa_pedida = not self.pausa_pedida
            return
        if self._morta(e):
            return
        t = e.text()
        if t and t.isprintable() and not (e.modifiers() & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)):
            for ch in t:
                self._digitar(ch)
            return
        super().keyPressEvent(e)

    def keyReleaseEvent(self, e):
        if not self._morta(e):
            super().keyReleaseEvent(e)

    def inputMethodEvent(self, e):
        for ch in e.commitString():
            if ch.isprintable():
                self._digitar(ch)
        e.accept()

    def inputMethodQuery(self, q):
        if q == Qt.InputMethodQuery.ImEnabled:
            return True
        return super().inputMethodQuery(q)

    def mousePressEvent(self, e):
        self.pausa_pedida = False
        self.setFocus()

    # ------------------------------------------------------------------ desenho
    def paintEvent(self, e):
        p = pintor(self)
        j = self.partida
        W, H = float(self.width()), float(self.height())
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(0, 0, W, H), 18, 18)
        p.fillRect(self.rect(), Cores(self).fundo)
        p.setClipPath(clip)
        if j is None:
            return
        if j.modo == jogo.CORRIDA:
            self._corrida(p, W, H, j)
        else:
            if j.modo == jogo.CHUVA:
                self._ceu_noite(p, W, H, j)
            else:
                self._ceu_tarde(p, W, H, j)
            self._palavras(p, W, H, j)
            self._hud(p, W, H, j)
        if j.flash_erro > 0:
            p.fillRect(QRectF(0, 0, W, H), alfa(VERMELHO, 0.18 * j.flash_erro))
        self._paineis(p, W, H, j)

    def _ceu_noite(self, p, W, H, j):
        c = Cores(self)
        g = QLinearGradient(0, 0, 0, H)
        g.setColorAt(0, QColor("#0b1020"))
        g.setColorAt(0.7, mix(QColor("#121a33"), c.destaque, 0.18))
        g.setColorAt(1, mix(QColor("#1b2747"), c.destaque, 0.3))
        p.fillRect(QRectF(0, 0, W, H), g)
        # estrelas que piscam
        p.setPen(Qt.PenStyle.NoPen)
        for k in range(70):
            sx = ((k * 7919) % 1000) / 1000 * W
            sy = ((k * 104729) % 1000) / 1000 * H * 0.75
            brilho = 0.25 + 0.35 * (0.5 + 0.5 * math.sin(j.tempo * (1 + k % 5) + k))
            p.setBrush(alfa(BRANCO, brilho))
            raio = 1.6 if k % 7 == 0 else 1.0
            p.drawEllipse(QPointF(sx, sy), raio, raio)
        # lua
        lua = QRadialGradient(QPointF(W * 0.86, H * 0.14), 70)
        lua.setColorAt(0, alfa(QColor("#fff6d8"), 0.35))
        lua.setColorAt(1, alfa(QColor("#fff6d8"), 0.0))
        p.setBrush(lua)
        p.drawEllipse(QPointF(W * 0.86, H * 0.14), 70, 70)
        p.setBrush(QColor("#fdf3d0"))
        p.drawEllipse(QPointF(W * 0.86, H * 0.14), 22, 22)
        # prédios no horizonte
        p.setBrush(QColor("#0a0f1d"))
        x = 0.0
        k = 0
        while x < W:
            larg = 34 + (k * 37) % 50
            alt = 40 + (k * 53) % 90
            p.drawRect(QRectF(x, H - 10 - alt, larg - 3, alt))
            # janelas acesas
            p.setBrush(alfa(QColor("#ffd257"), 0.45))
            for jx in range(int(larg // 10)):
                for jy in range(int(alt // 14)):
                    if (k * 31 + jx * 7 + jy * 13) % 5 == 0:
                        p.drawRect(QRectF(x + 5 + jx * 10, H - alt + 2 + jy * 14, 4, 6))
            p.setBrush(QColor("#0a0f1d"))
            x += larg
            k += 1
        # chão (fica vermelho quando uma palavra cai)
        p.setBrush(mix(c.destaque, VERMELHO, j.flash_chao))
        p.drawRect(QRectF(0, H - 10, W, 10))
        if j.flash_chao > 0:
            gc = QLinearGradient(0, H - 120, 0, H)
            gc.setColorAt(0, alfa(VERMELHO, 0))
            gc.setColorAt(1, alfa(VERMELHO, 0.5 * j.flash_chao))
            p.fillRect(QRectF(0, H - 120, W, 120), gc)

    def _ceu_tarde(self, p, W, H, j):
        g = QLinearGradient(0, 0, 0, H)
        g.setColorAt(0, QColor("#2b1d4e"))
        g.setColorAt(0.55, QColor("#c2456b"))
        g.setColorAt(1, QColor("#ffb26b"))
        p.fillRect(QRectF(0, 0, W, H), g)
        sol = QRadialGradient(QPointF(W * 0.5, H * 0.92), H * 0.5)
        sol.setColorAt(0, alfa(QColor("#ffe29a"), 0.9))
        sol.setColorAt(0.25, alfa(QColor("#ffcf7a"), 0.5))
        sol.setColorAt(1, alfa(QColor("#ffcf7a"), 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(sol)
        p.drawEllipse(QPointF(W * 0.5, H * 0.92), H * 0.5, H * 0.5)
        # morros
        for camada, (cor, alt, fase) in enumerate((("#7a2d5a", 0.22, 0.3), ("#4b1f45", 0.14, 1.7))):
            cam = QPainterPath()
            cam.moveTo(0, H)
            for i in range(0, 41):
                x = W * i / 40
                y = H - H * alt * (0.6 + 0.4 * math.sin(i * 0.45 + fase) * math.cos(i * 0.17))
                cam.lineTo(x, y)
            cam.lineTo(W, H)
            cam.closeSubpath()
            p.setBrush(QColor(cor))
            p.drawPath(cam)
        if j.flash_chao > 0:
            gc = QLinearGradient(0, H - 120, 0, H)
            gc.setColorAt(0, alfa(VERMELHO, 0))
            gc.setColorAt(1, alfa(VERMELHO, 0.55 * j.flash_chao))
            p.fillRect(QRectF(0, H - 120, W, 120), gc)
        # traços da lâmina
        for cte in j.cortes:
            cx, cy = 30 + cte.x * (W - 60), 70 + cte.y * (H - 110)
            meio = cte.largura * W * 0.9
            dx, dy = math.cos(cte.angulo) * meio, math.sin(cte.angulo) * meio
            for larg, a in ((14, 0.18), (6, 0.5), (2.5, 1.0)):
                p.setPen(QPen(alfa(BRANCO, a * cte.vida), larg * cte.vida + 0.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawLine(QPointF(cx - dx, cy - dy), QPointF(cx + dx, cy + dy))

    def _fonte_palavras(self, j):
        letras = j.fase is not None and bool(j.info().tipo.letras)
        return fonte(26 if letras else 18, QFont.Weight.Bold)

    def _palavras(self, p, W, H, j):
        f = self._fonte_palavras(j)
        fm = QFontMetricsF(f)
        p.setFont(f)
        th = fm.height()
        fatiar = j.modo == jogo.FATIAR
        c = Cores(self)
        if not fatiar and j.parado > 0:  # atrás das palavras, para não cobrir nenhuma
            self._queda_parada(p, W, H, j)
            p.setFont(f)
        for w in j.palavras:
            larg = fm.horizontalAdvance(w.texto)
            if fatiar:
                cx = 30 + w.x * (W - 60)
                x = cx - larg / 2
                y = 70 + w.y * (H - 110)
            else:
                x = 24 + w.x * max(1.0, W - 48 - larg)
                y = 70 + w.y * (H - 100)
            if w.tremor > 0:
                x += math.sin(j.tempo * 70) * 7 * w.tremor
            e_alvo = w.id == j.alvo
            perigo = 0.0 if fatiar else max(0.0, min(1.0, (w.y - 0.65) / 0.35))
            if fatiar:
                perigo = max(0.0, min(1.0, (w.y - 0.7) / 0.3)) if w.vy > 0 else 0.0
            a = w.surgir
            pill = QRectF(x - 14, y - th * 0.85, larg + 28, th * 1.35)
            p.save()
            if fatiar:
                p.translate(pill.center())
                p.rotate(math.degrees(w.giro) * (0.4 + 0.6 * math.sin(j.tempo * 2 + w.id)))
                p.translate(-pill.center())
            if fatiar:
                cor = QColor(FRUTAS[w.id % len(FRUTAS)])
                p.setPen(QPen(alfa(cor.darker(150), a), 2))
                g = QLinearGradient(0, pill.top(), 0, pill.bottom())
                g.setColorAt(0, alfa(cor.lighter(125), a))
                g.setColorAt(1, alfa(cor, a))
                p.setBrush(g)
                p.drawRoundedRect(pill, pill.height() / 2, pill.height() / 2)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(alfa(BRANCO, 0.35 * a))
                p.drawRoundedRect(QRectF(pill.left() + 10, pill.top() + 4, pill.width() - 20, pill.height() * 0.28), 6, 6)
                if e_alvo:
                    p.setPen(QPen(BRANCO, 3))
                    p.setBrush(Qt.BrushStyle.NoBrush)
                    p.drawRoundedRect(pill.adjusted(-4, -4, 4, 4), pill.height() / 2 + 4, pill.height() / 2 + 4)
            else:
                if w.bonus:
                    p.setPen(QPen(alfa(OURO, (1.0 if e_alvo else 0.75) * a), 3 if e_alvo else 1.5))
                    p.setBrush(alfa(OURO, (0.42 if e_alvo else 0.22) * a))
                elif e_alvo:
                    p.setPen(QPen(alfa(c.destaque.lighter(150), 0.95), 2))
                    p.setBrush(alfa(c.destaque, 0.55))
                elif perigo > 0:
                    p.setPen(QPen(alfa(VERMELHO, 0.6 * perigo), 1.5))
                    p.setBrush(alfa(VERMELHO, 0.22 * perigo))
                else:
                    p.setPen(QPen(alfa(BRANCO, 0.18 * a), 1))
                    p.setBrush(alfa(BRANCO, 0.07 * a))
                p.drawRoundedRect(pill, pill.height() / 2, pill.height() / 2)
                if w.bonus:
                    # o relógio fica do lado que tem espaço
                    lado = pill.left() - 18 if pill.left() > 44 else pill.right() + 18
                    self._relogio_brinde(p, QPointF(lado, pill.center().y()), 10, False, w.bonus, OURO)
                    p.setFont(f)
            feitos = j.digitados if e_alvo else 0
            cx = x
            for k, ch in enumerate(w.texto):
                adv = fm.horizontalAdvance(ch)
                p.save()
                if k < feitos:
                    p.setPen(alfa(BRANCO if fatiar else VERDE, a))
                    if k + 1 == feitos and j.pop > 0:
                        esc = 1 + 0.5 * j.pop
                        p.translate(cx + adv / 2, y - th * 0.3 - 6 * j.pop)
                        p.scale(esc, esc)
                        p.translate(-(cx + adv / 2), -(y - th * 0.3))
                elif e_alvo and k == feitos:
                    p.setPen(AMARELO if not fatiar else QColor("#1d1030"))
                else:
                    base = QColor("#1d1030") if fatiar else BRANCO
                    p.setPen(alfa(mix(base, VERMELHO, perigo * (0 if fatiar else 0.6)), a * (0.6 if (fatiar and k < feitos) else 1)))
                if fatiar and k < feitos:
                    p.setPen(alfa(BRANCO, a))
                p.drawText(QPointF(cx, y), ch)
                p.restore()
                if e_alvo and k == feitos:
                    p.fillRect(QRectF(cx, y + 5, adv, 3), AMARELO if not fatiar else QColor("#1d1030"))
                    if self.acento:
                        selo_acento(p, QRectF(cx, y - th * 0.8, adv, th), self.acento, c)
                cx += adv
            p.restore()
        # pedaços voando
        for q in j.particulas:
            if fatiar and q.lado != 0:
                larg = fm.horizontalAdvance(q.c)
                px, py = 30 + q.x * (W - 60), 70 + q.y * (H - 110)
                pill = QRectF(-larg / 2 - 14, -th * 0.85, larg + 28, th * 1.35)
                p.save()
                p.translate(px, py)
                p.rotate(math.degrees(q.giro * (1 - q.vida)))
                clip = QRectF(pill.left() - 4, pill.top() - 4 if q.lado < 0 else pill.center().y(), pill.width() + 8, pill.height() / 2 + 4)
                p.setClipRect(clip)
                p.translate(0, q.lado * 6 * (1 - q.vida))
                cor = QColor(FRUTAS[hash(q.c) % len(FRUTAS)])
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(alfa(cor, q.vida))
                p.drawRoundedRect(pill, pill.height() / 2, pill.height() / 2)
                p.setPen(alfa(BRANCO, q.vida))
                p.drawText(QPointF(-larg / 2, 0), q.c)
                p.restore()
                # respingos
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(alfa(cor, 0.6 * q.vida))
                for k in range(5):
                    ang = k * 1.3 + q.giro
                    d = (1 - q.vida) * 60 + k * 4
                    p.drawEllipse(QPointF(px + math.cos(ang) * d, py + math.sin(ang) * d * 0.6), 3.5 * q.vida, 3.5 * q.vida)
            else:
                px, py = 40 + q.x * (W - 60), 70 + q.y * (H - 100)
                p.save()
                p.translate(px, py)
                p.rotate(math.degrees(q.giro * (1 - q.vida)))
                p.setPen(alfa(mix(VERDE, AMARELO, 1 - q.vida), max(0.0, q.vida)))
                p.drawText(QPointF(-8, 8), q.c)
                p.restore()
        p.setFont(fonte(16, QFont.Weight.Bold))
        for fl in j.flutuantes:
            p.setPen(alfa(AMARELO, max(0.0, fl.vida)))
            p.drawText(QPointF(40 + fl.x * (W - 100), 50 + fl.y * (H - 100)), fl.texto)

    def _queda_parada(self, p, W, H, j):
        """Aviso do bônus da Chuva: quanto falta para as palavras voltarem a cair."""
        selo = QRectF(W / 2 - 120, H - 62, 240, 36)
        p.setPen(QPen(alfa(OURO, 0.9), 1.5))
        p.setBrush(alfa(QColor("#1b1405"), 0.8))
        p.drawRoundedRect(selo, 18, 18)
        p.setFont(fonte(12, QFont.Weight.Bold))
        p.setPen(OURO)
        p.drawText(selo.adjusted(0, 0, 0, -6), Qt.AlignmentFlag.AlignCenter, f"Queda parada: {math.ceil(j.parado)} s")
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(OURO)
        larg = (selo.width() - 48) * j.parado / max(j.parado_total, 0.001)
        p.drawRoundedRect(QRectF(selo.left() + 24, selo.bottom() - 9, larg, 4), 2, 2)

    def _hud(self, p, W, H, j):
        c = Cores(self)
        barra = QRectF(14, 12, W - 28, 44)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(alfa(QColor("#000000"), 0.32))
        p.drawRoundedRect(barra, 14, 14)
        for i in range(3):
            coracao(p, QPointF(40 + i * 30, 36), 13, i < j.vidas)
        p.setFont(fonte(13, QFont.Weight.Bold))
        p.setPen(BRANCO)
        p.drawText(QRectF(barra.right() - 220, barra.top(), 204, barra.height()),
                   Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, f"{j.pontos} pontos")
        meio = QRectF(W / 2 - 160, 24, 320, 8)
        meta = j.meta()
        if meta:
            p.setBrush(alfa(BRANCO, 0.18))
            p.drawRoundedRect(meio, 4, 4)
            p.setBrush(c.destaque.lighter(130))
            p.drawRoundedRect(QRectF(meio.left(), meio.top(), max(8, meio.width() * min(1, j.feitas / meta)), 8), 4, 4)
            p.setFont(fonte(9, QFont.Weight.DemiBold))
            p.setPen(alfa(BRANCO, 0.85))
            p.drawText(QRectF(meio.left(), meio.bottom() + 1, meio.width(), 16), Qt.AlignmentFlag.AlignCenter,
                       f"{min(j.feitas, meta)} de {meta} palavras")
        else:
            p.setFont(fonte(11, QFont.Weight.DemiBold))
            p.setPen(alfa(BRANCO, 0.9))
            p.drawText(QRectF(meio.left(), 12, meio.width(), 44), Qt.AlignmentFlag.AlignCenter,
                       f"Nível {j.nivel()}   ·   recorde {self.recorde}")
        if j.sequencia >= 3:
            p.setFont(fonte(12, QFont.Weight.Black))
            p.setPen(AMARELO)
            p.drawText(QRectF(130, barra.top(), 140, barra.height()), Qt.AlignmentFlag.AlignVCenter, f"combo ×{j.sequencia}")

    # ------------------------------------------------------------------ corrida
    def _corrida(self, p, W, H, j):
        c = Cores(self)
        cen = CENARIOS[getattr(j, "cenario", 0) % len(CENARIOS)]
        chao_y = H * 0.66
        g = QLinearGradient(0, 0, 0, chao_y)
        for pos, cor in zip((0.0, 0.65, 1.0), cen["ceu"]):
            g.setColorAt(pos, QColor(cor))
        p.fillRect(QRectF(0, 0, W, H), g)
        # a câmera segue o atleta: o mundo inteiro tem 4 telas de largura
        mundo = W * 4
        cam = j.mostrado * (mundo - W * 0.7)
        p.setPen(Qt.PenStyle.NoPen)
        self._astro(p, W, H, chao_y, cen["astro"], j)
        # nuvens (bem devagar)
        if cen["nuvens"]:
            p.setBrush(alfa(BRANCO, cen["nuvens"]))
            for k in range(6):
                nx = ((k * 331 - cam * 0.1) % (W + 240)) - 120
                ny = H * (0.2 + 0.06 * (k % 3))
                for dx, dy, r in ((0, 0, 22), (22, -10, 26), (48, 0, 20)):
                    p.drawEllipse(QPointF(nx + dx, ny + dy), r, r * 0.8)
        # o fundo de cada cenário (camadas com paralaxe)
        getattr(self, "_fundo_" + cen["fundo"])(p, W, H, chao_y, cam, j)
        # pista
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(cen["grama"]))
        p.drawRect(QRectF(0, chao_y, W, H - chao_y))
        p.setBrush(QColor(cen["pista"]))
        pista = QRectF(0, chao_y + 8, W, 46)
        p.drawRect(pista)
        p.setPen(QPen(alfa(QColor(cen["linha"]), 0.85), 2, Qt.PenStyle.DashLine))
        p.drawLine(QPointF(0, pista.center().y()), QPointF(W, pista.center().y()))
        p.setPen(Qt.PenStyle.NoPen)
        x_de = lambda frac: W * 0.26 + frac * (mundo - W * 0.7) - cam  # noqa: E731
        # marcas de distância
        p.setFont(fonte(8, QFont.Weight.Bold))
        for k in range(0, 11):
            mx = x_de(k / 10)
            if -20 < mx < W + 20:
                p.setBrush(alfa(BRANCO, 0.9))
                p.drawRect(QRectF(mx - 1.5, pista.top(), 3, pista.height()))
                p.setPen(alfa(QColor(cen["rotulo"]), 0.9))
                p.drawText(QRectF(mx - 20, pista.bottom() + 4, 40, 14), Qt.AlignmentFlag.AlignCenter, f"{k * 10}%")
                p.setPen(Qt.PenStyle.NoPen)
        # brindes de tempo no caminho
        n = len(j.texto)
        for b in j.brindes:
            bx = x_de(b[0] / n)
            if b[3] is True or not (-40 < bx < W + 40):
                continue
            by = chao_y - 34 + math.sin(j.tempo * 3 + b[0]) * 4
            self._relogio_brinde(p, QPointF(bx, by), 15, b[3] is False, b[2])
        # bandeira de chegada
        fx = x_de(1.0)
        if fx < W + 60:
            p.setBrush(QColor("#555"))
            p.drawRect(QRectF(fx - 2, chao_y - 80, 4, 80 + 54))
            for i in range(4):
                for k in range(3):
                    p.setBrush(QColor("#222") if (i + k) % 2 else BRANCO)
                    p.drawRect(QRectF(fx + 2 + i * 10, chao_y - 80 + k * 10, 10, 10))
        # fantasma (ritmo da meta)
        gx = x_de(j.fantasma())
        p.setOpacity(0.28)
        atleta(p, QPointF(gx, pista.center().y() - 2), H * 0.26, QColor("#8090a8"), j.tempo * 8, j.estado == jogo.JOGANDO,
               fantasma=True)
        p.setOpacity(1.0)
        # o atleta
        px = x_de(j.mostrado)
        venceu = j.estado == jogo.VENCEU_E
        atleta(p, QPointF(px, pista.center().y() + 8), H * 0.34, c.destaque, j.passada,
                 correndo=j.estado == jogo.JOGANDO or venceu, tropeco=j.tropeco)
        # poeira
        if j.estado == jogo.JOGANDO and abs(j.progresso() - j.mostrado) > 0.001:
            p.setPen(Qt.PenStyle.NoPen)
            for k in range(4):
                a = (j.tempo * 4 + k * 0.25) % 1
                p.setBrush(alfa(QColor("#e9d6c2"), 0.6 * (1 - a)))
                p.drawEllipse(QPointF(px - 20 - a * 40, pista.center().y() + 10 - a * 8), 4 + a * 8, 3 + a * 5)
        # "+N s" (brinde) e "−N s" (multa) sobem ao lado do atleta, num selo que se lê em qualquer cenário
        f = fonte(18, QFont.Weight.Black)
        fm = QFontMetricsF(f)
        p.setFont(f)
        noite = cen["fundo"] == "estadio"
        for fl in j.flutuantes:
            multa = fl.texto.startswith("−")  # a multa fica um pouco abaixo, para não cobrir um brinde
            a = max(0.0, min(1.0, fl.vida))
            larg = fm.horizontalAdvance(fl.texto)
            caixa_ = QRectF(px + H * 0.1, chao_y - H * (0.17 if multa else 0.27) - (1 - a) * 40 - fm.height(),
                            larg + 20, fm.height() + 6)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(alfa(QColor("#0b1020"), 0.92 * a) if noite else alfa(BRANCO, 0.78 * a))
            p.drawRoundedRect(caixa_, caixa_.height() / 2, caixa_.height() / 2)
            p.setPen(alfa(QColor(cen["multa" if multa else "bonus"]), a))
            p.drawText(caixa_, Qt.AlignmentFlag.AlignCenter, fl.texto)
        self._hud_corrida(p, W, H, j, c)
        self._faixa_texto(p, W, H, j, c, H * 0.66 + 70)

    # ------------------------------------------------------------------ cenários da corrida
    def _astro(self, p, W, H, chao_y, astro, j):
        tipo, cor = astro
        cor = QColor(cor)
        if tipo == "sol":
            p.setBrush(alfa(cor, 0.9))
            p.drawEllipse(QPointF(W * 0.82, H * 0.3), 34, 34)
        elif tipo == "poente":  # sol grande e baixo, atrás das mesas
            centro, r = QPointF(W * 0.72, chao_y - H * 0.1), H * 0.5
            halo = QRadialGradient(centro, r)
            halo.setColorAt(0, alfa(cor, 0.75))
            halo.setColorAt(0.3, alfa(cor, 0.25))
            halo.setColorAt(1, alfa(cor, 0.0))
            p.setBrush(halo)
            p.drawEllipse(centro, r, r)
            p.setBrush(cor)
            p.drawEllipse(centro, 48, 48)
        else:  # lua e estrelas
            for k in range(60):
                brilho = 0.3 + 0.4 * (0.5 + 0.5 * math.sin(j.tempo * (1 + k % 4) + k))
                p.setBrush(alfa(BRANCO, brilho))
                r = 1.5 if k % 6 == 0 else 0.9
                p.drawEllipse(QPointF(_h(k, 1) * W, _h(k, 2) * chao_y * 0.55), r, r)
            p.setBrush(alfa(cor, 0.25))
            p.drawEllipse(QPointF(W * 0.16, H * 0.17), 40, 40)
            p.setBrush(cor)
            p.drawEllipse(QPointF(W * 0.16, H * 0.17), 20, 20)

    @staticmethod
    def _morros(p, W, H, base, cam, cor, fator, alt, fase, freq=5.0):
        path = QPainterPath()
        path.moveTo(0, base)
        for i in range(0, 61):
            x = W * i / 60
            wx = (x + cam * fator) / W
            path.lineTo(x, base - H * alt * (0.55 + 0.45 * math.sin(wx * freq + fase) * math.cos(wx * 2.3)))
        path.lineTo(W, base)
        path.closeSubpath()
        p.setBrush(QColor(cor))
        p.drawPath(path)

    @staticmethod
    def _montanhas(p, W, H, base, cam, cor, fator, alt, semente, neve=None):
        passo = W * 0.3
        for k, x in _repetir(W, cam, fator, passo, passo):
            h = H * alt * (0.55 + 0.45 * _h(k, semente))
            meia = passo * (0.6 + 0.35 * _h(k, semente + 1))
            topo = QPointF(x + passo * (0.3 + 0.4 * _h(k, semente + 2)), base - h)
            esq, dir_ = QPointF(topo.x() - meia, base), QPointF(topo.x() + meia, base)
            p.setBrush(QColor(cor))
            p.drawPolygon([topo, dir_, esq])
            if neve:
                f = 0.28
                a = topo + (esq - topo) * f
                b = topo + (dir_ - topo) * f
                p.setBrush(QColor(neve))
                p.drawPolygon([topo, b, QPointF((topo.x() + b.x()) / 2, b.y() - h * 0.05), QPointF(topo.x(), a.y() + h * 0.02),
                               QPointF((topo.x() + a.x()) / 2, a.y() - h * 0.06), a])

    @staticmethod
    def _arvore(p, x, base, tam, copa, tronco="#7a5236"):
        p.setBrush(QColor(tronco))
        p.drawRect(QRectF(x - tam * 0.06, base - tam * 0.45, tam * 0.12, tam * 0.45))
        p.setBrush(QColor(copa))
        p.drawEllipse(QPointF(x, base - tam * 0.62), tam * 0.3, tam * 0.3)
        p.drawEllipse(QPointF(x - tam * 0.18, base - tam * 0.48), tam * 0.2, tam * 0.2)
        p.drawEllipse(QPointF(x + tam * 0.18, base - tam * 0.5), tam * 0.22, tam * 0.22)

    @staticmethod
    def _pinheiro(p, x, base, tam, cor):
        p.setBrush(QColor("#4a3626"))
        p.drawRect(QRectF(x - tam * 0.04, base - tam * 0.15, tam * 0.08, tam * 0.15))
        p.setBrush(QColor(cor))
        for i in range(3):
            y = base - tam * (0.12 + i * 0.26)
            larg = tam * (0.34 - i * 0.08)
            p.drawPolygon([QPointF(x - larg, y), QPointF(x + larg, y), QPointF(x, y - tam * 0.42)])

    def _fundo_parque(self, p, W, H, chao_y, cam, j):
        self._morros(p, W, H, chao_y, cam, "#a8d8a0", 0.25, 0.22, 0.0)
        self._morros(p, W, H, chao_y, cam, "#7cc57a", 0.5, 0.14, 2.0)
        for k, x in _repetir(W, cam, 0.8, W * 0.11, 60):
            if _h(k, 3) < 0.35:
                continue
            tam = H * (0.13 + 0.07 * _h(k, 4))
            self._arvore(p, x + _h(k, 5) * W * 0.05, chao_y + 2, tam, ("#3f9a4f", "#4fae5a", "#2f8a45")[k % 3])

    def _fundo_rio(self, p, W, H, chao_y, cam, j):
        margem = chao_y - H * 0.11
        self._morros(p, W, H, margem, cam, "#9fd0b8", 0.15, 0.16, 1.0, 3.5)
        # mata da outra margem
        for k, x in _repetir(W, cam, 0.3, W * 0.05, 40):
            self._arvore(p, x, margem + 2, H * (0.06 + 0.04 * _h(k, 7)), ("#4f9d6a", "#5fae76")[k % 2], "#5c4632")
        # a água, com reflexos que brilham
        g = QLinearGradient(0, margem, 0, chao_y)
        g.setColorAt(0, QColor("#3d8fd0"))
        g.setColorAt(1, QColor("#68b8ec"))
        p.setBrush(g)
        p.drawRect(QRectF(0, margem, W, chao_y - margem))
        for k, x in _repetir(W, cam, 0.6, 46, 40):
            y = margem + 6 + _h(k, 8) * (chao_y - margem - 20)
            a = 0.25 + 0.5 * (0.5 + 0.5 * math.sin(j.tempo * 2.5 + k))
            p.setBrush(alfa(BRANCO, a))
            p.drawRoundedRect(QRectF(x, y, 10 + _h(k, 9) * 14, 2), 1, 1)
        # barquinhos a vela
        for k, x in _repetir(W, cam, 0.45, W * 0.7, 120):
            if _h(k, 10) < 0.3:
                continue
            y = margem + (chao_y - margem) * 0.45 + math.sin(j.tempo * 1.6 + k) * 2
            p.setBrush(QColor("#7a3e2a"))
            p.drawPolygon([QPointF(x - 26, y), QPointF(x + 26, y), QPointF(x + 18, y + 9), QPointF(x - 18, y + 9)])
            p.setBrush(QColor(FRUTAS[k % len(FRUTAS)]))
            p.drawPolygon([QPointF(x - 2, y - 2), QPointF(x - 2, y - 46), QPointF(x - 26, y - 2)])
            p.setBrush(BRANCO)
            p.drawPolygon([QPointF(x + 2, y - 2), QPointF(x + 2, y - 40), QPointF(x + 22, y - 2)])
        # mureta da orla
        p.setBrush(QColor("#d8d2c4"))
        p.drawRect(QRectF(0, chao_y - 16, W, 4))
        for k, x in _repetir(W, cam, 1.0, 36, 20):
            p.drawRect(QRectF(x, chao_y - 16, 4, 16))

    def _fundo_cidade(self, p, W, H, chao_y, cam, j):
        # prédios distantes (silhueta)
        p.setBrush(QColor("#b9c8d8"))
        for k, x in _repetir(W, cam, 0.15, 70, 80):
            alt = H * (0.18 + 0.25 * _h(k, 11))
            p.drawRect(QRectF(x, chao_y - alt, 64, alt))
        # prédios da frente, com janelas
        cores = ("#e07a5f", "#3d5a80", "#f2cc8f", "#81b29a", "#6d6875", "#98c1d9")
        for k, x in _repetir(W, cam, 0.5, 120, 140):
            larg = 84 + _h(k, 12) * 30
            alt = H * (0.2 + 0.3 * _h(k, 13))
            r = QRectF(x, chao_y - alt, larg, alt)
            p.setBrush(QColor(cores[k % len(cores)]))
            p.drawRect(r)
            p.setBrush(alfa(QColor("#1d2330"), 0.25))
            p.drawRect(QRectF(r.left(), r.top(), larg, 5))
            p.setBrush(alfa(QColor("#e9f5ff"), 0.85))
            for jx in range(int((larg - 12) // 18)):
                for jy in range(int((alt - 30) // 22)):
                    p.drawRect(QRectF(r.left() + 10 + jx * 18, r.top() + 14 + jy * 22, 9, 12))
        # calçada e postes
        p.setBrush(QColor("#c4c9ce"))
        p.drawRect(QRectF(0, chao_y - 6, W, 6))
        for k, x in _repetir(W, cam, 1.0, 220, 40):
            p.setBrush(QColor("#3b4048"))
            p.drawRect(QRectF(x, chao_y - H * 0.2, 4, H * 0.2))
            p.drawRect(QRectF(x, chao_y - H * 0.2, 22, 4))
            p.setBrush(QColor("#fff1b8"))
            p.drawEllipse(QPointF(x + 22, chao_y - H * 0.2 + 6), 5, 4)

    def _fundo_serra(self, p, W, H, chao_y, cam, j):
        self._montanhas(p, W, H, chao_y, cam, "#8aa7c9", 0.12, 0.5, 20, neve="#f4f8fc")
        self._montanhas(p, W, H, chao_y, cam, "#5d7f9e", 0.25, 0.34, 30)
        self._morros(p, W, H, chao_y, cam, "#5f9a5a", 0.45, 0.12, 0.7)
        for k, x in _repetir(W, cam, 0.75, 34, 40):
            if _h(k, 14) < 0.25:
                continue
            self._pinheiro(p, x, chao_y + 2, H * (0.1 + 0.1 * _h(k, 15)), ("#2f5d3a", "#3a6e45", "#264d30")[k % 3])

    def _fundo_estrada(self, p, W, H, chao_y, cam, j):
        # mesas (morros de topo chato) contra o poente
        for k, x in _repetir(W, cam, 0.15, W * 0.35, W * 0.4):
            if _h(k, 16) < 0.3:
                continue
            alt = H * (0.12 + 0.14 * _h(k, 17))
            larg = W * (0.12 + 0.12 * _h(k, 18))
            p.setBrush(QColor("#7d3f56"))
            p.drawPolygon([QPointF(x, chao_y), QPointF(x + larg * 0.2, chao_y - alt), QPointF(x + larg * 0.8, chao_y - alt),
                           QPointF(x + larg, chao_y)])
        self._morros(p, W, H, chao_y, cam, "#b5704a", 0.35, 0.06, 0.4, 3.0)
        # cactos
        p.setBrush(QColor("#4f7a3c"))
        for k, x in _repetir(W, cam, 0.7, W * 0.16, 40):
            if _h(k, 19) < 0.4:
                continue
            t = H * (0.07 + 0.06 * _h(k, 20))
            p.drawRoundedRect(QRectF(x - t * 0.09, chao_y - t, t * 0.18, t), t * 0.09, t * 0.09)
            p.drawRoundedRect(QRectF(x - t * 0.4, chao_y - t * 0.7, t * 0.14, t * 0.35), t * 0.07, t * 0.07)
            p.drawRect(QRectF(x - t * 0.4, chao_y - t * 0.42, t * 0.35, t * 0.1))
            p.drawRoundedRect(QRectF(x + t * 0.26, chao_y - t * 0.8, t * 0.14, t * 0.4), t * 0.07, t * 0.07)
            p.drawRect(QRectF(x + t * 0.05, chao_y - t * 0.5, t * 0.35, t * 0.1))
        # postes com fios
        passo, alt = 260.0, H * 0.26
        postes = list(_repetir(W, cam, 1.0, passo, passo))
        p.setPen(QPen(QColor("#2a1d24"), 1.4))
        p.setBrush(Qt.BrushStyle.NoBrush)
        for (_, x0), (_, x1) in zip(postes, postes[1:]):
            fio = QPainterPath(QPointF(x0, chao_y - alt + 6))
            fio.quadTo(QPointF((x0 + x1) / 2, chao_y - alt + 34), QPointF(x1, chao_y - alt + 6))
            p.drawPath(fio)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#3a2630"))
        for _, x in postes:
            p.drawRect(QRectF(x - 2.5, chao_y - alt, 5, alt))
            p.drawRect(QRectF(x - 14, chao_y - alt + 4, 28, 4))

    def _fundo_estadio(self, p, W, H, chao_y, cam, j):
        topo = chao_y - H * 0.3
        # torres de luz
        for k, x in _repetir(W, cam, 0.3, W * 0.55, 120):
            luz = QPointF(x, topo - H * 0.12)
            halo = QRadialGradient(luz, H * 0.22)
            halo.setColorAt(0, alfa(QColor("#fff8dc"), 0.45))
            halo.setColorAt(1, alfa(QColor("#fff8dc"), 0.0))
            p.setBrush(halo)
            p.drawEllipse(luz, H * 0.22, H * 0.22)
            p.setBrush(QColor("#1a1f38"))
            p.drawRect(QRectF(x - 3, luz.y(), 6, chao_y - luz.y()))
            p.setBrush(QColor("#fffbe8"))
            p.drawRoundedRect(QRectF(x - 22, luz.y() - 12, 44, 16), 3, 3)
        # arquibancada com a torcida (que pula)
        p.setBrush(QColor("#1b2140"))
        p.drawRect(QRectF(0, topo, W, chao_y - topo))
        filas = 7
        alt_fila = (chao_y - 22 - topo) / filas
        torcida = [[] for _ in FRUTAS]  # agrupada por cor: um drawRects por cor
        p.setBrush(alfa(QColor("#2b3463"), 0.9))
        for f in range(filas):
            y = topo + 6 + f * alt_fila
            p.drawRect(QRectF(0, y + alt_fila - 3, W, 3))
            for k, x in _repetir(W, cam, 0.3, 11, 12):
                hk = _h(k, 30 + f)
                if hk < 0.18:
                    continue
                pulo = max(0.0, math.sin(j.tempo * 6 + hk * 40)) * 3 if hk > 0.7 else 0.0
                torcida[int(hk * 97) % len(FRUTAS)].append(QRectF(x, y + alt_fila - 12 - pulo, 6, 8))
        for cor, rets in zip(FRUTAS, torcida):
            p.setBrush(QColor(cor))
            p.drawRects(rets)
        # placas de publicidade na beira da pista
        c = Cores(self)
        for k, x in _repetir(W, cam, 1.0, 140, 20):
            p.setBrush(c.destaque if k % 2 else QColor("#f6f7fb"))
            p.drawRect(QRectF(x, chao_y - 18, 138, 16))

    def _relogio_brinde(self, p, centro, r, perdido, segundos, cor="#7a4f00"):
        p.save()
        p.setOpacity(0.35 if perdido else 1.0)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(alfa(OURO, 0.35))
        p.drawEllipse(centro, r * 1.5, r * 1.5)
        p.setBrush(OURO)
        p.setPen(QPen(OURO.darker(140), 2))
        p.drawEllipse(centro, r, r)
        p.setBrush(BRANCO)
        p.drawEllipse(centro, r * 0.72, r * 0.72)
        p.setPen(QPen(QColor("#333"), 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(centro, centro + QPointF(0, -r * 0.5))
        p.drawLine(centro, centro + QPointF(r * 0.38, 0))
        p.setFont(fonte(8, QFont.Weight.Black))
        p.setPen(QColor(cor))
        p.drawText(QRectF(centro.x() - 20, centro.y() - r * 2.6, 40, 14), Qt.AlignmentFlag.AlignCenter, f"+{segundos}s")
        p.restore()

    def _hud_corrida(self, p, W, H, j, c):
        barra = QRectF(14, 12, W - 28, 50)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(alfa(QColor("#0b2235"), 0.55))
        p.drawRoundedRect(barra, 14, 14)
        rest = j.restante()
        seg = math.ceil(rest)
        urgente = rest <= 10 and j.estado == jogo.JOGANDO
        p.setFont(fonte(20, QFont.Weight.Black))
        p.setPen(VERMELHO if urgente else BRANCO)
        p.drawText(QRectF(barra.left() + 16, barra.top(), 110, barra.height()), Qt.AlignmentFlag.AlignVCenter,
                   f"{seg // 60}:{seg % 60:02d}")
        # mapa do percurso
        mapa = QRectF(barra.left() + 130, barra.center().y() - 4, barra.width() - 300, 8)
        p.setBrush(alfa(BRANCO, 0.2))
        p.drawRoundedRect(mapa, 4, 4)
        p.setBrush(c.destaque.lighter(140))
        p.drawRoundedRect(QRectF(mapa.left(), mapa.top(), max(8, mapa.width() * j.mostrado), 8), 4, 4)
        n = len(j.texto)
        for b in j.brindes:
            if b[3] is not True:
                p.setBrush(OURO if b[3] is None else alfa(BRANCO, 0.3))
                p.drawEllipse(QPointF(mapa.left() + mapa.width() * b[0] / n, mapa.center().y()), 4, 4)
        p.setBrush(alfa(BRANCO, 0.6))
        p.drawEllipse(QPointF(mapa.left() + mapa.width() * j.fantasma(), mapa.center().y()), 4, 4)
        p.setBrush(BRANCO)
        p.setPen(QPen(c.destaque, 2))
        p.drawEllipse(QPointF(mapa.left() + mapa.width() * j.mostrado, mapa.center().y()), 7, 7)
        p.setPen(alfa(BRANCO, 0.8))
        p.setFont(fonte(8))
        p.drawText(QRectF(mapa.left(), mapa.bottom() + 2, mapa.width(), 14), Qt.AlignmentFlag.AlignCenter,
                   "você   ·   ponto claro = ritmo da meta   ·   dourado = brinde de tempo")
        p.setFont(fonte(12, QFont.Weight.Bold))
        p.setPen(BRANCO)
        p.drawText(QRectF(barra.right() - 160, barra.top(), 146, barra.height()), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                   f"{j.ppm():.0f} PPM  ·  {j.precisao():.0f}%")

    def _faixa_texto(self, p, W, H, j, c, y0):
        faixa = QRectF(24, y0, W - 48, H - y0 - 20)
        p.setPen(QPen(alfa(QColor("#000"), 0.08), 1))
        p.setBrush(alfa(BRANCO, 0.94))
        p.drawRoundedRect(faixa, 16, 16)
        # monoespaçada: todo caractere (inclusive o espaço) tem a mesma largura, e o
        # destaque do caractere atual encaixa certinho, como no treino
        f = fonte_mono(21)
        f.setWeight(QFont.Weight.DemiBold)
        fm = QFontMetricsF(f)
        cw = fm.horizontalAdvance("M")
        p.setFont(f)
        # o caractere atual fica fixo um pouco à esquerda do meio; o texto anda
        base_x = faixa.left() + faixa.width() * 0.38
        y = faixa.center().y() + fm.ascent() * 0.35
        p.save()
        p.setClipRect(faixa.adjusted(12, 0, -12, 0))
        x = base_x
        texto = j.texto
        tinta = QColor("#1d2330")
        # para trás
        xs = {}
        for i in range(j.pos - 1, max(-1, j.pos - 60), -1):
            x -= cw
            xs[i] = x
        x = base_x
        for i in range(j.pos, min(len(texto), j.pos + 80)):
            xs[i] = x
            x += cw
        for b in j.brindes:
            if b[0] in xs or b[1] - 1 in xs:
                a = xs.get(b[0], faixa.left())
                z = xs.get(b[1] - 1, faixa.right())
                z += cw if (b[1] - 1) in xs else 0
                r = QRectF(a - 6, y - fm.ascent() - 4, z - a + 12, fm.height() + 8)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(alfa(OURO, 0.28 if b[3] is not False else 0.08))
                p.drawRoundedRect(r, 8, 8)
                self._relogio_brinde(p, QPointF(a - 2, r.top() + 2), 7, b[3] is False, b[2]) if b[3] is None else None
        for i, x in xs.items():
            ch = texto[i]
            if i < j.pos:
                p.setPen(alfa(tinta, 0.3))
                p.drawText(QPointF(x, y), ch)
            elif i == j.pos:
                r = QRectF(x - 1, y - fm.ascent() - 2, cw + 2, fm.height() + 4)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(VERMELHO if j.tropeco > 0.5 else c.destaque)
                p.drawRoundedRect(r, 6, 6)
                if self.acento:
                    selo_acento(p, r, self.acento, c)
                p.setPen(BRANCO)
                if ch != " ":
                    p.drawText(QPointF(x, y), ch)
                else:
                    # o "␣" das fontes vem de outra fonte e transborda: desenhamos o nosso
                    m = cw * 0.22
                    yb = y + 1
                    p.setPen(QPen(BRANCO, 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                    p.drawPolyline([QPointF(x + m, yb - 6), QPointF(x + m, yb), QPointF(x + cw - m, yb), QPointF(x + cw - m, yb - 6)])
            else:
                p.setPen(QColor("#7a4f00") if j.brinde_em(i) and j.brinde_em(i)[3] is None else tinta)
                p.drawText(QPointF(x, y), ch)
        p.restore()

    # ------------------------------------------------------------------ painéis
    def _painel(self, p, W, H, linhas, alfa_=1.0, estrelas_=None):
        r = QRectF(W / 2 - 250, H / 2 - 100, 500, 200 if estrelas_ is None else 240)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(alfa(QColor("#080b16"), 0.78 * alfa_))
        p.drawRoundedRect(r, 22, 22)
        y = r.top() + 34
        if estrelas_ is not None:
            c = Cores(self)
            for i in range(3):
                estrela(p, QPointF(W / 2 - 52 + i * 52, y + 14), 22, 1.0 if i < estrelas_ else 0.0, c)
            y += 56
        for t, tam, peso in linhas:
            p.setFont(fonte(tam, peso))
            p.setPen(alfa(BRANCO, alfa_))
            fm = QFontMetricsF(p.font())
            p.drawText(QRectF(r.left() + 10, y, r.width() - 20, fm.height()), Qt.AlignmentFlag.AlignCenter, t)
            y += fm.height() * 1.25

    def _paineis(self, p, W, H, j):
        B, N = QFont.Weight.Black, QFont.Weight.Normal
        if j.estado == jogo.ABERTURA_E:
            a = max(0.0, min(1.0, 1 - max(0.0, j.tempo - 1.3) / 0.5))
            if j.fase is not None:
                f = j.info()
                dif = jogo.NOMES_DIFICULDADES[j.dificuldade]
                extra = f"acerte {f.meta} palavras" if j.meta() else f"meta {j.meta_ppm} PPM  ·  chegue em até {j.limite:.0f} s"
                self._painel(p, W, H, [(f"Fase {j.fase + 1}", 26, B), (f"{f.nome}  ·  {dif}", 17, QFont.Weight.DemiBold),
                                       (f"{f.descricao}  ·  {extra}", 11, N)], a)
            else:
                self._painel(p, W, H, [("Sem fim", 26, B), (f"Até onde você chega?  ·  {jogo.NOMES_DIFICULDADES[j.dificuldade]}", 16, N)], a)
        elif j.estado == jogo.VENCEU_E:
            if j.modo == jogo.CORRIDA:
                extra = f"Sobraram {j.restante():.0f} s  ·  {j.ppm():.0f} PPM  ·  {j.precisao():.0f}% de precisão"
            else:
                extra = f"{j.pontos} pontos"
            self._painel(p, W, H, [("Fase concluída!", 24, B), (extra, 12, N)], 1.0, j.estrelas())
        elif j.estado == jogo.PERDEU_E:
            if j.modo == jogo.CORRIDA:
                self._painel(p, W, H, [("O tempo acabou", 24, B), (f"Você chegou a {j.progresso() * 100:.0f}% do percurso", 13, N),
                                       ("Tente de novo!", 12, N)])
            else:
                self._painel(p, W, H, [("Fim de jogo", 24, B), (f"{j.pontos} pontos  ·  {j.feitas} palavras", 13, N),
                                       ("Tente de novo!", 12, N)])
        elif self.pausado:
            self._painel(p, W, H, [("Pausado", 24, B), (self.motivo_pausa, 12, N)])


class TelaJogo(QWidget):
    """Uma partida: barra de cima, área do jogo e botões do fim."""

    def __init__(self, app, voltar, parent=None):
        super().__init__(parent)
        self.app = app
        self.voltar = voltar
        self.modo, self.fase = jogo.CHUVA, None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 20, 28, 20)
        lay.setSpacing(12)
        topo = QHBoxLayout()
        self.b_voltar = QToolButton()
        self.b_voltar.setIcon(QIcon.fromTheme("go-previous"))
        self.b_voltar.setText("Fases")
        self.b_voltar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.b_voltar.setAutoRaise(True)
        self.b_voltar.clicked.connect(self._sair)
        topo.addWidget(self.b_voltar)
        topo.addSpacing(6)
        self.titulo = rotulo("", 17, QFont.Weight.DemiBold)
        topo.addWidget(self.titulo, 1)
        self.b_recomecar = QPushButton(QIcon.fromTheme("view-refresh"), "Recomeçar")
        self.b_recomecar.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.b_recomecar.clicked.connect(lambda: self.abrir(self.modo, self.fase))
        topo.addWidget(self.b_recomecar)
        lay.addLayout(topo)
        self.tela = Tela(self._digitar, self._acento)
        lay.addWidget(self.tela, 1)
        self.fim = QHBoxLayout()
        lay.addLayout(self.fim)
        self.relogio = QTimer(self, interval=16)
        self.relogio.timeout.connect(self._quadro)
        self.cronometro = QElapsedTimer()

    def _sair(self):
        self.parar()
        self.voltar()

    def abrir(self, modo, fase):
        self.modo, self.fase = modo, fase
        layout = self.app.layout()
        semente = int(time.time() * 1000)
        classe = {jogo.CHUVA: jogo.Chuva, jogo.FATIAR: jogo.Fatiar, jogo.CORRIDA: jogo.Corrida}[modo]
        dif = self.app.progresso.dificuldade
        self.partida = classe(fase, layout, semente, dif)
        self.tela.partida = self.partida
        self.tela.acento = ""
        self.tela.recorde = self.app.progresso.recorde(modo)
        nome = jogo.NOMES_MODOS[modo]
        self.titulo.setText(f"{nome}  ·  " + (f"Fase {fase + 1}: {jogo.FASES[modo][fase].nome}" if fase is not None else "Sem fim")
                            + f"  ·  {jogo.NOMES_DIFICULDADES[self.partida.dificuldade]}")
        self._limpar_fim()
        self.cronometro.start()
        self.relogio.start()
        self.app.sons.musica(JOGO)
        self.tela.pausa_pedida = False
        self.tela.setFocus()

    def _limpar_fim(self):
        while self.fim.count():
            it = self.fim.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

    def parar(self):
        self.relogio.stop()
        self.app.sons.musica(CALMA)

    def _tocar(self, eventos):
        for e in eventos:
            self.app.sons.tocar(SONS[e])

    def _digitar(self, ch):
        if not self.relogio.isActive() or self.tela.pausado:
            return
        ev = self.partida.digitar(ch)
        self._tocar(ev)
        if jogo.VENCEU in ev or jogo.PERDEU in ev:  # na corrida, um erro pode zerar o relógio
            self._terminar()
        self.tela.update()

    def _acento(self, sinal, nome):
        """Tecla morta apertada: se é o acento que a próxima letra pede, mostra que foi
        aceito (som e selo na letra). Senão nada: a letra composta é que conta."""
        j = self.partida
        if j is None or not self.relogio.isActive() or self.tela.pausado:
            return
        if j.modo == jogo.CORRIDA:
            proximas = [j.texto[j.pos]] if j.pos < len(j.texto) else []
        else:
            w = next((w for w in j.palavras if w.id == j.alvo), None)
            if w is not None:
                proximas = [w.texto[j.digitados]] if j.digitados < len(w.texto) else []
            else:  # nenhuma palavra começada: vale qualquer uma que comece com esse acento
                proximas = [w.texto[0] for w in j.palavras if w.texto]
        layout = self.app.layout()
        if not any(teclado.pede_acento(layout, ch, nome) for ch in proximas):
            return
        self.tela.acento = sinal
        self.app.sons.tocar(TECLA)
        self.tela.update()

    def _quadro(self):
        dt = min(0.1, self.cronometro.restart() / 1000.0)
        janela = self.window()
        ativa = self.partida.ativa()
        pausar = ativa and (self.tela.pausa_pedida or not self.isVisible() or not janela.isActiveWindow() or not self.tela.hasFocus())
        self.tela.pausado = pausar and self.partida.estado == jogo.JOGANDO
        self.tela.motivo_pausa = ("Aperte Esc ou clique aqui para continuar" if self.tela.pausa_pedida else
                                  "Clique aqui para continuar" if janela.isActiveWindow() else
                                  "Você saiu desta janela. Clique aqui para continuar")
        if pausar:
            self.tela.update()
            return
        ev = self.partida.passo(dt)
        if ev:
            self._tocar(ev)
            if jogo.PERDEU in ev:
                self._terminar()
        if not ativa and not self.partida.particulas and not getattr(self.partida, "cortes", []) and self.partida.modo != jogo.CORRIDA:
            self.relogio.stop()
        self.tela.update()

    def _terminar(self):
        j = self.partida
        pr = self.app.progresso
        venceu = j.estado == jogo.VENCEU_E
        if self.fase is not None and venceu:
            pr.registrar_fase(self.fase, j.estrelas(), self.modo)
        elif self.fase is None:
            pr.registrar_recorde(self.modo, j.pontos)
        pr.pontos += j.pontos // 10
        pr.salvar()
        self.app.progresso_mudou()
        self.app.sons.musica(CALMA)
        self._limpar_fim()
        self.fim.addStretch(1)
        de_novo = QPushButton(QIcon.fromTheme("view-refresh"), "Jogar de novo")
        de_novo.clicked.connect(lambda: self.abrir(self.modo, self.fase))
        self.fim.addWidget(de_novo)
        foco = de_novo
        fases = jogo.FASES[self.modo]
        if self.fase is not None and venceu and self.fase + 1 < len(fases):
            prox = QPushButton(QIcon.fromTheme("go-next"), "Próxima fase")
            prox.setDefault(True)
            prox.clicked.connect(lambda: self.abrir(self.modo, self.fase + 1))
            self.fim.addWidget(prox)
            foco = prox
        lista = QPushButton(QIcon.fromTheme("go-previous"), "Voltar às fases")
        lista.clicked.connect(self._sair)
        self.fim.addWidget(lista)
        self.fim.addStretch(1)
        for b in (de_novo, lista):
            b.setMinimumHeight(34)
        foco.setFocus()
