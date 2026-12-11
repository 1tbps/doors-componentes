"""Tela de treino: uma lição ou um teste de velocidade."""

import datetime
import math
import time

from PyQt6.QtCore import QEasingCurve, QPointF, QRectF, QSize, Qt, QTimer, QVariantAnimation
from PyQt6.QtGui import QFont, QFontMetricsF, QIcon, QPen
from PyQt6.QtWidgets import (QHBoxLayout, QPushButton, QSizePolicy, QToolButton, QVBoxLayout,
                             QWidget)

from .. import licoes, motor, teclado
from ..licoes import LICOES
from ..progresso import Resultado, Teste
from ..som import CONCLUSAO
from .componentes import Barra, Cartao, ChipTecla, Estrelas, Numero, rotulo
from .estilo import Cores, alfa, caixa, fonte, fonte_mono, mix, pintor
from .teclado_tela import Maos, TecladoTela

LARGURA_LINHA = 52


def nome_tecla(ch):
    """Como mostrar uma tecla num chip ou numa frase (letras em maiúscula)."""
    return ch.upper() if ch.isalpha() else ch

LINHAS = 3
DURACOES = [(30, "30 segundos"), (60, "1 minuto"), (120, "2 minutos")]

# Teclas mortas: o sinal que cada uma mostra e o acento (como em teclado.Tecla.morta_*).
TECLAS_MORTAS = {
    Qt.Key.Key_Dead_Acute.value: ("´", teclado.AGUDO),
    Qt.Key.Key_Dead_Grave.value: ("`", teclado.GRAVE),
    Qt.Key.Key_Dead_Tilde.value: ("~", teclado.TIL),
    Qt.Key.Key_Dead_Circumflex.value: ("^", teclado.CIRCUNFLEXO),
    Qt.Key.Key_Dead_Diaeresis.value: ("¨", teclado.TREMA),
}


class AreaTexto(QWidget):
    """Mostra o texto a digitar e recebe as teclas (inclusive acentos compostos por teclas mortas)."""

    def __init__(self, ao_digitar, ao_acento, parent=None):
        super().__init__(parent)
        self.ao_digitar = ao_digitar
        self.ao_acento = ao_acento
        self.acento = ""  # sinal da tecla morta já apertada, esperando a letra
        self.sessao = None
        self.rolagem = False
        self.topo = 0
        self.linhas = []
        self.largura_linhas = 0
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_InputMethodEnabled)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.fonte = fonte_mono(23)
        fm = QFontMetricsF(self.fonte)
        self.cw = fm.horizontalAdvance("M")
        self.lh = fm.height() * 1.55
        self.setFixedHeight(int(self.lh * LINHAS + 40))
        self.cursor = QPointF(-1, -1)
        self._anim = QVariantAnimation(self, duration=90, easingCurve=QEasingCurve(QEasingCurve.Type.OutCubic))
        self._anim.valueChanged.connect(self._mover)
        self.tremor = 0.0
        self._tremor = QVariantAnimation(self, duration=260, startValue=1.0, endValue=0.0)
        self._tremor.valueChanged.connect(self._tremer)
        self.piscar = True
        self._piscar = QTimer(self, interval=530)
        self._piscar.timeout.connect(self._pisca)
        self._piscar.start()

    def _mover(self, v):
        self.cursor = v
        self.update()

    def _tremer(self, v):
        self.tremor = v
        self.update()

    def _pisca(self):
        self.piscar = not self.piscar
        self.update()

    def definir(self, sessao, rolagem):
        self.sessao, self.rolagem, self.topo = sessao, rolagem, 0
        self.acento = ""
        self.largura_linhas = 0
        self.cursor = QPointF(-1, -1)
        self.update()

    def errou(self):
        self._tremor.start()

    # --- entrada de texto
    def _digitar(self, ch):
        self.acento = ""
        self.ao_digitar(ch)

    def _morta(self, e):
        """Tecla morta (acento): a letra acentuada só chega na tecla seguinte, então avisa já
        para a tela mostrar que o acento foi aceito. No Wayland só chega a tecla solta (a
        apertada fica com a composição dos acentos); no X11 pode chegar a apertada."""
        m = TECLAS_MORTAS.get(e.key())
        if m is None or e.isAutoRepeat():
            return False
        if self.acento != m[0]:
            self.ao_acento(*m)
        return True

    def keyPressEvent(self, e):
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
        if q == Qt.InputMethodQuery.ImCursorRectangle:
            return QRectF(self.cursor, QSize(int(self.cw), int(self.lh))).toRect()
        return super().inputMethodQuery(q)

    def focusInEvent(self, e):
        self.update()
        super().focusInEvent(e)

    def focusOutEvent(self, e):
        self.update()
        super().focusOutEvent(e)

    def mousePressEvent(self, e):
        self.setFocus()

    # --- desenho
    def _calcular_linhas(self, largura_util):
        n = max(20, min(LARGURA_LINHA, int(largura_util // self.cw)))
        if n != self.largura_linhas:
            self.largura_linhas = n
            self.linhas = motor.quebrar(self.sessao.alvo, n)
        return n

    def paintEvent(self, e):
        p = pintor(self)
        c = Cores(self)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        foco = self.hasFocus()
        p.setPen(QPen(c.destaque if foco else c.borda, 1.5 if foco else 1))
        p.setBrush(c.cartao)
        p.drawPath(caixa(r, 16))
        s = self.sessao
        if s is None:
            return
        n = self._calcular_linhas(r.width() - 56)
        largura_texto = n * self.cw
        x0 = r.left() + (r.width() - largura_texto) / 2
        y0 = r.top() + 20
        atual = motor.linha_de(self.linhas, s.pos)
        if self.rolagem:
            if atual < self.topo:
                self.topo = atual
            if atual > self.topo + LINHAS - 2:
                self.topo = atual - (LINHAS - 2)
            primeira = self.topo
        else:
            # linha atual no meio (no começo do texto, a partir do topo)
            primeira = max(0, atual - LINHAS // 2)
        p.setFont(self.fonte)
        alvo_cursor = None
        dx = math.sin(self.tremor * 20) * 6 * self.tremor
        for li in range(LINHAS):
            k = primeira + li
            if k < 0 or k >= len(self.linhas):
                continue
            a, b = self.linhas[k]
            y = y0 + li * self.lh
            longe = abs(k - atual)
            opac = 1.0 if longe == 0 else 0.5
            for i in range(a, b):
                ch = s.alvo[i]
                x = x0 + (i - a) * self.cw
                cel = QRectF(x, y, self.cw, self.lh)
                if i == s.pos and not s.terminou():
                    alvo_cursor = QPointF(x, y)
                    continue
                if i < s.pos:
                    if s.errou[i]:
                        p.setPen(alfa(c.negativo, opac))
                        p.drawText(cel, Qt.AlignmentFlag.AlignCenter, ch if ch != " " else "·")
                        p.setPen(QPen(alfa(c.negativo, 0.8 * opac), 2))
                        p.drawLine(QPointF(x + 2, y + self.lh * 0.82), QPointF(x + self.cw - 2, y + self.lh * 0.82))
                    else:
                        p.setPen(alfa(mix(c.suave, c.positivo, 0.35), opac))
                        p.drawText(cel, Qt.AlignmentFlag.AlignCenter, ch)
                else:
                    p.setPen(alfa(c.texto, opac))
                    p.drawText(cel, Qt.AlignmentFlag.AlignCenter, ch)
        if alvo_cursor is not None:
            if self.cursor.x() < 0 or abs(self.cursor.y() - alvo_cursor.y()) > 1:
                self._anim.stop()
                self.cursor = alvo_cursor
            elif self.cursor != alvo_cursor and (self._anim.endValue() != alvo_cursor or self._anim.state() != QVariantAnimation.State.Running):
                self._anim.stop()
                self._anim.setStartValue(self.cursor)
                self._anim.setEndValue(alvo_cursor)
                self._anim.start()
            ch = s.alvo[s.pos]
            cel = QRectF(self.cursor.x() + dx, self.cursor.y() + self.lh * 0.12, self.cw, self.lh * 0.76)
            cor = c.negativo if s.errou_agora else c.destaque
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(cor if foco else alfa(cor, 0.35))
            p.drawRoundedRect(cel.adjusted(-2, 0, 2, 0), 5, 5)
            p.setPen(c.sobre_destaque if foco else c.texto)
            p.drawText(QRectF(cel.x(), self.cursor.y(), self.cw, self.lh), Qt.AlignmentFlag.AlignCenter, ch if ch != " " else "␣")
            if foco and self.piscar:
                p.setPen(QPen(cor, 2))
                p.drawLine(QPointF(cel.left() - 1, cel.bottom() + 3), QPointF(cel.right() + 1, cel.bottom() + 3))
            if self.acento:
                # acento já apertado: selo dourado com o sinal, como os passos 1 e 2 do teclado
                d = self.cw * 0.62
                selo = QRectF(cel.right() - d * 0.35, cel.top() - d * 0.55, d, d)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(c.ouro)
                p.drawEllipse(selo)
                p.setPen(c.texto if not c.escuro else c.fundo)
                p.setFont(fonte(max(8.0, d * 0.5), QFont.Weight.Bold))
                p.drawText(selo.adjusted(0, d * 0.12, 0, 0), Qt.AlignmentFlag.AlignCenter, self.acento)
                p.setFont(self.fonte)
        if not foco and not s.terminou():
            # aviso para clicar
            aviso = QRectF(r.center().x() - 150, r.bottom() - 34, 300, 24)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(alfa(c.texto, 0.75))
            p.drawRoundedRect(aviso, 12, 12)
            p.setPen(c.fundo)
            p.setFont(fonte(9, QFont.Weight.DemiBold))
            p.drawText(aviso, Qt.AlignmentFlag.AlignCenter, "Clique aqui para continuar digitando")


class PainelResultado(QWidget):
    """Resultado por cima da tela de treino: estrelas, números e próximos passos."""

    def __init__(self, parent):
        super().__init__(parent)
        self.hide()
        self.cartao = Cartao(self, raio=20, margens=28)
        self.cartao.setFixedWidth(540)
        lay = self.cartao.lay
        lay.setSpacing(12)
        self.estrelas = Estrelas(24)
        lay.addWidget(self.estrelas, 0, Qt.AlignmentFlag.AlignHCenter)
        self.titulo = rotulo("", 18, QFont.Weight.Bold)
        self.titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.titulo)
        self.msg = rotulo("", suave=True)
        self.msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.msg)
        g = QHBoxLayout()
        self.n_ppm = Numero("PPM", "chronometer")
        self.n_prec = Numero("precisão", "games-hint")
        self.n_pontos = Numero("pontos", "rating")
        for w in (self.n_ppm, self.n_prec, self.n_pontos):
            g.addWidget(w)
        lay.addLayout(g)
        self.botoes = QHBoxLayout()
        self.botoes.addStretch(1)
        lay.addSpacing(4)
        lay.addLayout(self.botoes)

    def mostrar(self, estrelas, titulo, msg, ppm, prec, pontos, botoes):
        if estrelas is None:
            self.estrelas.hide()
        else:
            self.estrelas.show()
            self.estrelas.animar(estrelas)
        self.titulo.setText(titulo)
        self.msg.setText(msg)
        self.n_ppm.definir(f"{ppm:.0f}")
        self.n_prec.definir(f"{prec:.0f}%")
        self.n_pontos.definir(f"+{pontos}")
        while self.botoes.count() > 1:
            w = self.botoes.takeAt(1).widget()
            if w:
                w.deleteLater()
        primeiro = None
        for texto, icone, acao, principal in botoes:
            b = QPushButton(QIcon.fromTheme(icone), texto)
            b.setMinimumHeight(34)
            b.clicked.connect(acao)
            if principal:
                b.setDefault(True)
                primeiro = b
            self.botoes.addWidget(b)
        self.botoes.addStretch(1)
        self.setGeometry(self.parentWidget().rect())
        self.raise_()
        self.show()
        self._posicionar()
        (primeiro or self.botoes.itemAt(1).widget()).setFocus()

    def _posicionar(self):
        self.cartao.adjustSize()
        self.cartao.move(int((self.width() - self.cartao.width()) / 2), int(max(20, (self.height() - self.cartao.height()) / 2)))

    def resizeEvent(self, e):
        self._posicionar()

    def paintEvent(self, e):
        p = pintor(self)
        c = Cores(self)
        p.fillRect(self.rect(), alfa(c.fundo, 0.82))


class TelaTreino(QWidget):
    def __init__(self, app, voltar, parent=None):
        super().__init__(parent)
        self.app = app
        self.voltar = voltar
        self.modo = None
        self.sessao = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 20, 28, 20)
        lay.setSpacing(14)

        topo = QHBoxLayout()
        self.b_voltar = QToolButton()
        self.b_voltar.setIcon(QIcon.fromTheme("go-previous"))
        self.b_voltar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.b_voltar.setAutoRaise(True)
        self.b_voltar.clicked.connect(lambda: self.voltar())
        topo.addWidget(self.b_voltar)
        topo.addSpacing(6)
        tit = QVBoxLayout()
        tit.setSpacing(0)
        self.titulo = rotulo("", 17, QFont.Weight.DemiBold)
        self.sub = rotulo("", suave=True)
        tit.addWidget(self.titulo)
        tit.addWidget(self.sub)
        topo.addLayout(tit, 1)
        self.novas = QHBoxLayout()
        self.novas.setSpacing(4)
        topo.addLayout(self.novas)
        topo.addSpacing(12)
        self.b_recomecar = QPushButton(QIcon.fromTheme("view-refresh"), "Recomeçar")
        self.b_recomecar.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.b_recomecar.clicked.connect(lambda: self.abrir(self.modo))
        topo.addWidget(self.b_recomecar)
        lay.addLayout(topo)

        self.barra = Barra(altura=6)
        lay.addWidget(self.barra)

        self.area = AreaTexto(self._digitar, self._acento)
        lay.addWidget(self.area)

        meio = QHBoxLayout()
        meio.setSpacing(12)
        self.n_ppm = Numero("palavras por minuto", "chronometer")
        self.n_prec = Numero("precisão", "games-hint")
        self.n_tempo = Numero("tempo", "clock")
        for w in (self.n_ppm, self.n_prec, self.n_tempo):
            meio.addWidget(w, 1)
        self.dica = Cartao(margens=None)
        self.dica.setMinimumHeight(78)
        dl = QHBoxLayout(self.dica)
        dl.setContentsMargins(14, 4, 16, 4)
        self.maos = Maos()
        dl.addWidget(self.maos)
        dt = QVBoxLayout()
        dt.setSpacing(0)
        dt.addStretch(1)
        self.dica_t = rotulo("", 12, QFont.Weight.DemiBold, quebra=False)
        self.dica_s = rotulo("", suave=True, quebra=False)
        dt.addWidget(self.dica_t)
        dt.addWidget(self.dica_s)
        dt.addStretch(1)
        dl.addLayout(dt, 1)
        meio.addWidget(self.dica, 2)
        lay.addLayout(meio)

        self.teclado = TecladoTela()
        lay.addWidget(self.teclado, 1)

        self.resultado = PainelResultado(self)
        self.relogio = QTimer(self, interval=200)
        self.relogio.timeout.connect(self._tic)

    def resizeEvent(self, e):
        if self.resultado.isVisible():
            self.resultado.setGeometry(self.rect())
        super().resizeEvent(e)

    # modo: ("licao", i), ("teste", segundos) ou ("reforco", teclas)
    def abrir(self, modo):
        self.modo = modo
        self.resultado.hide()
        layout = self.app.layout()
        semente = int(time.time() * 1000)
        tipo, val = modo
        while self.novas.count():
            w = self.novas.takeAt(0).widget()
            if w:
                w.deleteLater()
        if tipo == "licao":
            li = LICOES[val]
            self.b_voltar.setText("Lições")
            self.titulo.setText(f"Lição {val + 1}  ·  {li.titulo}")
            self.sub.setText(li.descricao)
            texto, limite = licoes.texto(val, layout, semente, 110), None
            novas = licoes.novas(val, layout)
            if novas and len(novas) <= 6:
                self.novas.addWidget(rotulo("Teclas novas", suave=True, quebra=False))
                for ch in novas:
                    self.novas.addWidget(ChipTecla(ch.upper() if ch.isalpha() else ch))
        elif tipo == "reforco":
            self.b_voltar.setText("Voltar")
            self.titulo.setText("Treino das teclas difíceis")
            self.sub.setText("Exercícios com as teclas em que você mais erra ou demora. Vá com calma: acertar é o que importa.")
            self.antes = {k: self.app.progresso.taxa_erro(k) for k in val}
            texto, limite = licoes.reforco(val, layout, semente, 160), None
            self.novas.addWidget(rotulo("Teclas do treino", suave=True, quebra=False))
            for ch in val[:6]:
                self.novas.addWidget(ChipTecla(nome_tecla(ch)))
        else:
            nome = dict(DURACOES).get(val, "")
            self.b_voltar.setText("Testes")
            self.titulo.setText(f"Teste de velocidade  ·  {nome}")
            seguir = self.app.progresso.erro_modo == "seguir"
            self.sub.setText("O tempo começa na primeira tecla. " + (
                "Os erros ficam marcados em vermelho e o texto segue." if seguir else
                "Quando errar, o caractere fica vermelho até você digitar o certo."))
            texto, limite = licoes.frases(layout, semente, 1500), val
        self.sessao = motor.Sessao(texto, limite)
        self.sessao.seguir_no_erro = self.app.progresso.erro_modo == "seguir"
        self.n_tempo.legenda = "restante" if limite else "tempo"
        self.area.definir(self.sessao, self.app.progresso.texto_modo == "rolagem")
        self.barra.definir(0, animar=False)
        self.relogio.start()
        self._atualizar()
        self.area.setFocus()

    def _digitar(self, ch):
        s = self.sessao
        if s is None or s.terminou() or self.resultado.isVisible():
            return
        r = s.digitar(ch)
        if r == motor.ERRADO:
            self.area.errou()
        if r != motor.FIM:
            self.app.sons.tecla(ch, r == motor.CERTO)
        self._atualizar()
        if r == motor.FIM:
            self._concluir()

    def _acento(self, sinal, nome):
        """Tecla morta apertada: se é o acento que o próximo caractere pede, mostra que foi
        aceito (som, selo no cursor, teclado já na letra). Senão não faz nada: o caractere
        composto que vier depois é que conta como certo ou errado."""
        s = self.sessao
        if s is None or s.terminou() or self.resultado.isVisible() or s.esperado() is None:
            return
        layout = self.app.layout()
        ps = teclado.passos(layout, s.esperado())
        if len(ps) != 2 or ps[0].fileira == 4:
            return
        k = teclado.fileiras(layout)[ps[0].fileira][ps[0].coluna]
        if (k.morta_shift if ps[0].shift else k.morta_normal) != nome:
            return
        self.area.acento = sinal
        s.passo_extra()
        self.app.sons.tecla(sinal, True)
        self._atualizar()

    def _tic(self):
        s = self.sessao
        if s is None:
            return
        if s.verificar_tempo():
            self._atualizar()
            self._concluir()
        elif s.comecou() and not s.terminou():
            self._atualizar()

    def _atualizar(self):
        s = self.sessao
        c = Cores(self)
        layout = self.app.layout()
        if s.comecou():
            self.n_ppm.definir(f"{s.ppm():.0f}")
            prec = s.precisao()
            self.n_prec.definir(f"{prec:.0f}%", c.negativo if prec < 90 else None)
        else:
            self.n_ppm.definir("—")
            self.n_prec.definir("—")
        rest = s.restante()
        if rest is not None:
            seg = math.ceil(rest)
            self.n_tempo.definir(f"{seg // 60}:{seg % 60:02d}", c.negativo if rest <= 10 and s.comecou() else None)
        else:
            seg = int(s.segundos())
            self.n_tempo.definir(f"{seg // 60}:{seg % 60:02d}")
        self.barra.definir(s.fracao())
        ch = s.esperado()
        if ch is None or s.terminou():
            self.teclado.definir(layout, ())
            self.maos.definir(())
            self.dica_t.setText("")
            self.dica_s.setText("")
        else:
            ps = teclado.passos(layout, ch)
            if self.area.acento and len(ps) == 2:
                ps = ps[1:]  # o acento já foi: falta a letra
            self.teclado.definir(layout, ps)
            dedos = {teclado.dedo_de(layout, x) for x in ps}
            fil = teclado.fileiras(layout)
            for x in ps:
                if x.shift and x.fileira < 4:
                    dedos.add(7 if fil[x.fileira][x.coluna].dedo <= 3 else 0)
            self.maos.definir(dedos)
            if ch == " ":
                self.dica_t.setText("Próximo: espaço")
                self.dica_s.setText("polegar")
            elif self.area.acento:
                self.dica_t.setText(f"Próximo:  {ch}")
                self.dica_s.setText(f"acento {self.area.acento} certo, agora {teclado.nome_passo(layout, ps[0])}")
            else:
                self.dica_t.setText(f"Próximo:  {ch}")
                if len(ps) > 1:
                    self.dica_s.setText(teclado.dica(layout, ch))
                else:
                    self.dica_s.setText(("Shift + " if ps and ps[0].shift else "") + "dedo " + teclado.NOMES_DEDOS[teclado.dedo_de(layout, ps[0])] if ps else "")
        self.area.update()

    def _concluir(self):
        self.relogio.stop()
        s = self.sessao
        ppm, prec, n = s.ppm(), s.precisao(), s.pos
        pr = self.app.progresso
        tipo, val = self.modo
        pr.registrar_teclas(s.por_tecla)
        botoes = [("Tentar de novo", "view-refresh", lambda: self.abrir(self.modo), False)]
        if tipo == "reforco":
            st = None
            ganho = pr.registrar_reforco(n)
            titulo, msg = self._comparar(s, val)
            novas = tuple(d.tecla for d in pr.teclas_dificeis() if teclado.digitavel(self.app.layout(), d.tecla))
            if novas and novas != tuple(val):
                botoes.append(("Treinar as difíceis de agora", "go-next", lambda: self.abrir(("reforco", novas)), True))
            else:
                botoes[0] = botoes[0][:3] + (True,)
        elif tipo == "licao":
            st = motor.estrelas(ppm, prec, LICOES[val].meta_ppm)
            ganho = pr.registrar_licao(val, Resultado(st, round(ppm), round(prec)), n)
            if st == 0:
                titulo, msg = "Quase lá!", "Para passar, a precisão precisa chegar a 90%. Vá com calma: primeiro acerte, depois acelere."
            elif st == 3:
                titulo, msg = "Excelente!", "Três estrelas. Você domina esta lição."
            else:
                titulo, msg = "Muito bem!", f"Para 3 estrelas: 97% de precisão e {LICOES[val].meta_ppm} palavras por minuto."
            if val + 1 < len(LICOES) and pr.liberada(val + 1):
                botoes.append(("Próxima lição", "go-next", lambda: self.abrir(("licao", val + 1)), True))
            else:
                botoes[0] = botoes[0][:3] + (True,)
        else:
            st = None
            anterior = pr.melhor_ppm_teste()
            ganho = pr.registrar_teste(Teste(datetime.date.today().strftime("%d/%m/%Y"), round(ppm), round(prec)), n)
            if round(ppm) > anterior:
                titulo, msg = "Novo recorde pessoal!", f"Seu melhor resultado até agora. O anterior era {anterior} PPM." if anterior else "Seu primeiro teste. Agora é só melhorar!"
            else:
                titulo, msg = "Teste concluído", f"Seu recorde é {anterior} palavras por minuto."
            botoes[0] = botoes[0][:3] + (True,)
        piores = s.piores()
        if piores and tipo != "reforco":
            msg += "\nMais erros nesta rodada: " + ", ".join(nome_tecla(k) for k in piores) + "."
        pr.salvar()
        nivel = pr.nivel()[0]
        botoes.append(("Voltar", "go-previous", lambda: self.voltar(), False))
        self.app.sons.tocar(CONCLUSAO)
        self.app.progresso_mudou()
        self.resultado.mostrar(st, titulo, msg + f"\nVocê está no nível {nivel}.", ppm, prec, ganho, botoes)

    def _comparar(self, s, teclas):
        """Título e mensagem do fim do treino: o erro de cada tecla agora e antes."""
        partes, melhorou, piorou = [], 0, 0
        for k in teclas:
            e = s.por_tecla.get(k)
            if not e or not e[0]:
                continue
            agora, antes = e[1] / e[0], self.antes.get(k, 0.0)
            partes.append(f"{nome_tecla(k)}: {agora * 100:.0f}% (antes {antes * 100:.0f}%)")
            melhorou += agora < antes
            piorou += agora > antes
        if not partes:
            return "Treino concluído", "Continue praticando."
        titulo = "Melhorou!" if melhorou > piorou else "Treino concluído"
        linhas = ["   ·   ".join(partes[k:k + 3]) for k in range(0, min(len(partes), 6), 3)]
        return titulo, "Erros em cada tecla nesta rodada:\n" + "\n".join(linhas)

    def parar(self):
        self.relogio.stop()
