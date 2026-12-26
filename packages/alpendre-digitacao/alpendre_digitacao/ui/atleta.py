"""O atleta da Corrida contra o relógio: quadros de corrida em data/atleta.

Hoje: 12 quadros (um passo) do GIF "American flag man running" do Pixabay (Licença de
Conteúdo do Pixabay), virados para a direita e sem a bandeira, gerados por
ferramentas/atleta-pixabay.py. As partes em roupa-N.png são pintadas com a cor de
destaque do KDE. O arquivo `ancora` diz onde ficam a cabeça e o chão no quadro e
quantos passos os quadros cobrem."""

import math
import os

from PyQt6.QtCore import QPointF, QRectF
from PyQt6.QtGui import QImage, QPainter

from .estilo import corredor as _vetor
from .estilo import sombra_chao

_PASTAS = [
    "/usr/share/alpendre-digitacao/atleta",
    os.path.join(os.path.dirname(__file__), "..", "..", "data", "atleta"),  # desenvolvimento
]
_imagens = None
_ancora = {"cabeca_x": 250.0, "chao_y": 400.0, "passos": 2.0}
_cache = {}


def _carregar():
    global _imagens
    if _imagens is None:
        _imagens = []
        for pasta in _PASTAS:
            if os.path.exists(os.path.join(pasta, "correndo-1.png")):
                i = 1
                while os.path.exists(os.path.join(pasta, f"correndo-{i}.png")):
                    _imagens.append((QImage(os.path.join(pasta, f"correndo-{i}.png")),
                                     QImage(os.path.join(pasta, f"roupa-{i}.png"))))
                    i += 1
                arq = os.path.join(pasta, "ancora")
                if os.path.exists(arq):
                    with open(arq) as f:
                        for linha in f:
                            k, _, v = linha.strip().partition("=")
                            if k in _ancora:
                                _ancora[k] = float(v)
                break
    return _imagens


def disponivel():
    return bool(_carregar())


def _quadro(i, cor, fantasma):
    """Quadro i com a roupa na cor pedida (guardado em cache por cor)."""
    chave = (i, cor.rgb(), fantasma)
    if chave not in _cache:
        base, roupa = _carregar()[i]
        img = base.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
        tinta = roupa.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
        p = QPainter(tinta)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Multiply)
        p.fillRect(tinta.rect(), cor)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
        p.drawImage(0, 0, roupa)
        p.end()
        p = QPainter(img)
        p.drawImage(0, 0, tinta)
        if fantasma:
            # o adversário-fantasma: tudo num tom só, da cor dada
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceAtop)
            p.fillRect(img.rect(), cor)
        p.end()
        _cache[chave] = img
    return _cache[chave]


def desenhar(p, chao, altura, cor, passada=0.0, correndo=True, tropeco=0.0, fantasma=False, opacidade=1.0):
    """Desenha o atleta com os pés em `chao` (x = linha da cabeça), `altura` px de altura.
    passada = fase da corrida em radianos (2π = um ciclo completo, dois passos)."""
    imgs = _carregar()
    if not imgs:
        return False
    if correndo:
        n = len(imgs)
        i = int(math.floor(passada / (2 * math.pi) * (2 / _ancora["passos"]) * n)) % n
    else:
        i = 0
    img = _quadro(i, cor, fantasma)
    esc = altura / img.height()
    w, h = img.width() * esc, img.height() * esc
    p.save()
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    if not fantasma:
        sombra_chao(p, QPointF(chao.x() - w * 0.08, chao.y()), w * 0.62)
    p.setOpacity(p.opacity() * opacidade)
    p.translate(chao)
    if tropeco > 0:
        p.rotate(tropeco * 14)  # tropeçou: tomba para a frente
    p.drawImage(QRectF(-_ancora["cabeca_x"] * esc + w * 0.08, -_ancora["chao_y"] * esc, w, h), img)
    p.restore()
    return True


def atleta(p, chao, altura, cor, passada=0.0, correndo=True, tropeco=0.0, fantasma=False):
    """Atleta desenhado; se os quadros não estiverem instalados, usa o desenho em vetor."""
    if not desenhar(p, chao, altura, cor, passada, correndo, tropeco, fantasma):
        _vetor(p, chao, altura, cor, passada, correndo, tropeco)
