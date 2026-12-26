"""Gera capturas de tela do app sem abrir janela (QT_QPA_PLATFORM=offscreen), com as
paletas Breeze claro e escuro, para revisar o visual sem montar a ISO.

    python3 ferramentas/capturas.py pasta-de-saida
"""

import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["XDG_DATA_HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from PyQt6.QtCore import QCoreApplication, QEventLoop, QTimer  # noqa: E402
from PyQt6.QtGui import QColor, QFont, QIcon, QPalette  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

TEMAS = {
    "claro": dict(Window="#eff0f1", WindowText="#232629", Base="#fcfcfc", AlternateBase="#eff0f1", Button="#fcfcfc",
                  ButtonText="#232629", Text="#232629", Highlight="#3daee9", HighlightedText="#fcfcfc",
                  PlaceholderText="#707d8a", ToolTipBase="#f7f7f7", ToolTipText="#232629"),
    "escuro": dict(Window="#202326", WindowText="#fcfcfc", Base="#141618", AlternateBase="#1d1f22", Button="#292c30",
                   ButtonText="#fcfcfc", Text="#fcfcfc", Highlight="#3daee9", HighlightedText="#fcfcfc",
                   PlaceholderText="#a1a9b1", ToolTipBase="#292c30", ToolTipText="#fcfcfc"),
}


def paleta(cores, destaque=None):
    p = QPalette()
    for papel, cor in cores.items():
        if papel == "Highlight" and destaque:
            cor = destaque
        p.setColor(getattr(QPalette.ColorRole, papel), QColor(cor))
    p.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, QColor(cores["PlaceholderText"]))
    p.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor(cores["PlaceholderText"]))
    return p


def esperar(ms=60):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def main():
    saida = sys.argv[1] if len(sys.argv) > 1 else "capturas"
    os.makedirs(saida, exist_ok=True)
    qapp = QApplication(sys.argv)
    qapp.setStyle("Fusion")
    QIcon.setThemeSearchPaths(QIcon.themeSearchPaths() + ["/usr/share/icons"])
    QIcon.setThemeName("breeze")
    qapp.setFont(QFont("Noto Sans", 10))
    from alpendre_digitacao import jogo
    from alpendre_digitacao.progresso import Resultado, Teste
    from alpendre_digitacao.ui.janela import App, Janela

    temas = sys.argv[2].split(",") if len(sys.argv) > 2 else ["claro", "escuro"]
    for tema in temas:
        destaque = None
        if ":" in tema:
            tema, destaque = tema.split(":")
        qapp.setPalette(paleta(TEMAS[tema], destaque))
        QIcon.setThemeName("breeze-dark" if tema == "escuro" else "breeze")
        app = App()
        app.sons.efeitos_ligados = app.sons.musica_ligada = False
        pr = app.progresso
        for i, (e, ppm) in enumerate([(3, 14), (3, 15), (2, 13), (3, 16), (1, 11), (2, 15)]):
            pr.registrar_licao(i, Resultado(e, ppm, 96), 110)
        for d, ppm, prec in [("10/11/2026", 18, 93), ("14/11/2026", 21, 95), ("18/11/2026", 20, 96), ("22/11/2026", 24, 96),
                             ("27/11/2026", 27, 97), ("01/12/2026", 26, 98), ("05/12/2026", 31, 97)]:
            pr.registrar_teste(Teste(d, ppm, prec), 100)
        # estatísticas das teclas: algumas difíceis, o "q" lento
        normais = {c: [120, 2, 26000, 115] for c in "asdfghjklertuoicmvn,."}
        normais.update({"ç": [80, 15, 30000, 60], "p": [90, 11, 25000, 75], "z": [40, 7, 16000, 30],
                        "q": [50, 1, 24000, 48], "á": [60, 6, 30000, 50], "b": [70, 4, 15000, 64]})
        pr.teclas = {k: list(v) for k, v in normais.items()}
        pr.registrar_fase(0, 3)
        pr.registrar_fase(1, 2)
        pr.registrar_fase(0, 3, jogo.FATIAR)
        pr.registrar_fase(0, 2, jogo.CORRIDA)
        app.progresso_mudou()
        j = Janela(app)
        j.resize(1240, 820)
        j.show()
        esperar(150)

        def foto(nome):
            esperar(80)
            j.grab().save(os.path.join(saida, f"{tema}{'-' + destaque.strip('#') if destaque else ''}-{nome}.png"))

        foto("1-inicio")
        j.ir("licoes")
        foto("2-licoes")
        j.ir("licoes", ("licao", 6))
        tr = j.paginas["licoes"].treino
        tr.area.setFocus()
        texto = "".join(tr.sessao.alvo)
        import time as _t
        t0 = _t.monotonic()
        tr.sessao.relogio = lambda: t0 + tr.sessao.teclas * 0.45
        for k, ch in enumerate(texto[:23]):
            if k == 9:
                tr._digitar("#")  # um erro, para mostrar como fica
            tr._digitar(ch)
        foto("3-licao")
        tr.sessao.pos = len(texto) - 1
        tr._digitar(texto[-1])
        esperar(1300)
        foto("4-resultado")
        j.ir("teste")
        foto("5-teste")
        j.ir("jogos")
        foto("6-jogos")
        pj = j.paginas["jogos"]
        pj.escolher(jogo.CORRIDA)
        foto("7-fases-corrida")
        for modo, fase, passos, nome in ((jogo.CHUVA, 3, 160, "8-chuva"), (jogo.FATIAR, 2, 75, "9-fatiar"), (jogo.CORRIDA, 1, 0, "10-corrida")):
            pj.jogar(modo, fase)
            tela = pj.tela
            tela.relogio.stop()
            par = tela.partida
            par.passo(jogo.ABERTURA + 0.01)
            for k in range(passos):
                par.passo(0.05)
                if modo != jogo.CORRIDA and k % 37 == 20 and par.palavras:
                    w = par.palavras[0]
                    for ch in w.texto:
                        par.digitar(ch)
            if modo == jogo.FATIAR:
                # corta uma palavra agora para mostrar o traço
                if par.palavras:
                    for ch in par.palavras[-1].texto:
                        par.digitar(ch)
                for _ in range(3):
                    par.passo(0.03)
            if modo != jogo.CORRIDA and par.palavras:
                alvo = max(par.palavras, key=lambda p: p.y)
                par.digitar(alvo.texto[0])
                if len(alvo.texto) > 2:
                    par.digitar(alvo.texto[1])
            if modo == jogo.CORRIDA:
                b = par.brindes[0]
                for ch in par.texto[:b[1]]:
                    par.digitar(ch)
                    par.passo(0.12)
                for ch in par.texto[par.pos:par.pos + 12]:
                    par.digitar(ch)
                    par.passo(0.12)
                for _ in range(10):
                    par.passo(0.03)
            tela.tela.setFocus()
            tela.tela.update()
            foto(nome)
            tela.parar()
        pj.voltar()
        j.ir("progresso")
        foto("11-progresso")
        pp = j.paginas["progresso"]
        barra = pp.lista.verticalScrollBar()
        barra.setValue(barra.maximum())
        foto("11b-progresso-teclas")
        dif = tuple(d.tecla for d in pr.teclas_dificeis())
        j.ir("progresso", ("reforco", dif))
        tr = pp.treino
        tr.area.setFocus()
        texto = "".join(tr.sessao.alvo)
        t0 = _t.monotonic()
        tr.sessao.relogio = lambda: t0 + tr.sessao.teclas * 0.4
        for k, ch in enumerate(texto[:20]):
            if k == 5:
                tr._digitar("#")
            tr._digitar(ch)
        foto("11c-reforco")
        tr.sessao.pos = len(texto) - 1
        tr._digitar(texto[-1])
        esperar(1300)
        foto("11d-reforco-resultado")
        tr.voltar()
        j.ir("config")
        foto("12-configuracoes")
        j.close()
        j.deleteLater()
        esperar(50)


if __name__ == "__main__":
    main()
