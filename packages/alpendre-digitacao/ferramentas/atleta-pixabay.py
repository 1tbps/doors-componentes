"""Gera data/atleta/ a partir do GIF "American flag man running" (Pixabay, DEZYNE_3D,
https://pixabay.com/pt/gifs/americano-bandeira-eua-n%C3%B3s-esporte-4438/, Licença de
Conteúdo do Pixabay: uso livre, inclusive modificado, sem exigir crédito).

O que muda em relação ao original: usamos 25 quadros (o ciclo completo, dois passos,
quadros 174 a 198 do GIF, contando do zero; o 199 repete o 174), viramos para a direita, trocamos a roupa da bandeira por uma
cor lisa (o app pinta com a cor de destaque do KDE) e pomos um contorno escuro fino.
No segundo passo a câmera do GIF esconde o braço que vai para trás; desenhamos esse
braço (mais escuro), balançando no sentido oposto ao da frente.

Entrada: uma pasta com branco-0.png/preto-0.png (quadros 1 a 12), branco-1.png/
preto-1.png (13 a 24) e branco-2.png/preto-2.png (só o 25, no canto): 6 colunas x 2 linhas de 204x250 px, recortados na caixa
x 154-357, y 21-270 do GIF, sobre fundo branco e sobre fundo preto; a diferença entre
os dois dá a transparência.

Uso: python3 ferramentas/atleta-pixabay.py PASTA data/atleta
Precisa de numpy, scipy e Pillow (só para quem desenvolve; o app não usa).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

src, dst = sys.argv[1], sys.argv[2]
W, H, COLS, N = 204, 250, 6, 25
# as páginas, uma embaixo da outra: vira uma grade de 6 x 6 (a última só com o quadro 25)
B = np.concatenate([np.asarray(Image.open(os.path.join(src, f"branco-{i}.png")).convert("RGB"))[:2 * H]
                    for i in (0, 1, 2)]).astype(float)
P = np.concatenate([np.asarray(Image.open(os.path.join(src, f"preto-{i}.png")).convert("RGB"))[:2 * H]
                    for i in (0, 1, 2)]).astype(float)
alfa = (1 - np.clip((B - P).mean(2) / 255, 0, 1)) > 0.5
L = P.mean(2)
# sombreamento sem as listras da bandeira: desfoque que só considera o corpo
s = 6.0
som = nd.gaussian_filter(L * alfa, s) / (nd.gaussian_filter(alfa.astype(float), s) + 1e-6)
v = som[alfa]
som = np.clip((som - v.min()) / (np.percentile(v, 99) - v.min()), 0, 1)
cinza = 70 + 185 * som
# contorno escuro fino em volta do corpo
borda = alfa & ~nd.binary_erosion(alfa, iterations=1)
def balanco_do_braco(mascaras):
    """Altura do punho da frente em cada quadro (0 a 1), suavizada e circular."""
    angs = []
    for a in mascaras:
        ys, xs = np.nonzero(a)
        topo = ys.min()
        yo = topo + 46
        xo = np.nonzero(a[yo])[0].min() + 15
        reg = a[topo + 45:topo + 120]  # abaixo do queixo, para não pegar o rosto
        yy, xx = np.nonzero(reg)
        i = np.argmax(xx)
        angs.append(np.arctan2(xx[i] - xo, yy[i] + topo + 45 - yo))
    angs = np.array(angs)
    ext = np.concatenate([angs[-1:], angs, angs[:1]])
    angs = (ext[:-2] + 2 * ext[1:-1] + ext[2:]) / 4
    return angs


def braco_de_tras(a, k):
    """Braço de trás (já virado para a direita), desenhado em 4x e reduzido (bordas suaves).
    Devolve a máscara do braço e a do contorno dele."""
    ys, xs = np.nonzero(a)
    topo = ys.min()
    yo = topo + 46
    xo = np.nonzero(a[yo])[0].min() + 15  # ombro: um pouco para dentro das costas
    # acompanha o braço da frente, no sentido oposto: quanto mais o punho da frente sobe,
    # mais o de trás vai para trás (v = 0: punho da frente baixo; 1: lá em cima)
    v = BALANCO[k]
    ang = -0.3 - 1.0 * v  # 0 = para baixo, + = para a frente
    cot = 1.25 + 0.45 * v  # cotovelo dobrado
    S = 4
    cot_xy = (xo + np.sin(ang) * 44, yo + np.cos(ang) * 44)
    mao = (cot_xy[0] + np.sin(ang + cot) * 40, cot_xy[1] + np.cos(ang + cot) * 40)
    m = Image.new("L", (W * S, H * S), 0)
    d = ImageDraw.Draw(m)
    def seg(p, q, r0, r1):
        n = 12
        for i in range(n + 1):
            t = i / n
            x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            r = r0 + (r1 - r0) * t
            d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=255)
    seg((xo, yo), cot_xy, 8, 6)
    seg(cot_xy, mao, 6, 5)
    d.ellipse([(mao[0] - 8) * S, (mao[1] - 8) * S, (mao[0] + 8) * S, (mao[1] + 8) * S], fill=255)
    m = np.asarray(m.resize((W, H), Image.LANCZOS)) > 127
    return m, m & ~nd.binary_erosion(m, iterations=1)


BALANCO = balanco_do_braco([alfa[(k // COLS) * H:(k // COLS) * H + H, (k % COLS) * W:(k % COLS) * W + W][:, ::-1]
                            for k in range(N)])
# normaliza no segundo passo, o único em que o braço de trás é desenhado
seg = BALANCO[N // 2:]
BALANCO = np.clip((BALANCO - seg.min()) / (seg.max() - seg.min()), 0, 1)
print("balanço do braço", np.round(BALANCO, 2))
quadros, roupas = [], []
for k in range(N):
    x0, y0 = (k % COLS) * W, (k // COLS) * H
    a = alfa[y0:y0 + H, x0:x0 + W]
    g = cinza[y0:y0 + H, x0:x0 + W].copy()
    b = borda[y0:y0 + H, x0:x0 + W]
    # versão "roupa" (vai ser pintada): tudo menos o contorno
    r = np.dstack([g, g, g, (a & ~b) * 255.0])
    g[b] = 35
    q = np.dstack([g, g, g, a * 255.0])
    q = np.ascontiguousarray(q[:, ::-1])  # virado para a direita
    r = np.ascontiguousarray(r[:, ::-1])
    if k >= N // 2:  # no segundo passo o outro braço some atrás do corpo: desenhamos
        ab = a[:, ::-1]
        mb, cb = braco_de_tras(ab, k)
        atras = mb & ~ab  # só a parte que aparece por trás do corpo
        contorno_corpo = ab & ~nd.binary_erosion(ab, iterations=1)
        for img, tom_braco, tom_cont in ((q, 120, 35), (r, 120, None)):
            img[atras, :3] = tom_braco
            img[atras, 3] = 255
            if tom_cont is not None:
                img[cb & ~ab, :3] = tom_cont
        r[cb & ~ab, 3] = 0
        # o contorno do corpo continua por cima do braço
        q[contorno_corpo & nd.binary_dilation(mb, iterations=1), :3] = 35
    quadros.append(q.astype(np.uint8))
    roupas.append(r.astype(np.uint8))
# No primeiro passo o boneco do GIF afunda a cabeça nos ombros e ela fica menor (pescoço mais curto que
# no segundo passo), o que dá um tranco no laço. Levantamos a cabeça desses quadros até a
# altura do mesmo ponto do segundo passo, esticando o pescoço (deformação suave).
def topo(img):
    return np.nonzero(img[..., 3] > 127)[0].min()


def levantar_cabeca(img, d):
    a = img[..., 3] > 127
    t = topo(img)
    xs_cab = np.nonzero(a[t:t + 14].any(0))[0]  # só a cabeça, acima do punho
    x0, x1 = xs_cab.min() - 4, xs_cab.max() + 4
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    wy = np.clip((t + 34 - yy) / 16, 0, 1)  # 1 até o queixo, 0 no ombro
    wx = np.clip(1 - np.maximum(x0 - xx, xx - x1) / 8, 0, 1)
    dy = d * wy * wx
    return np.dstack([nd.map_coordinates(img[..., c], [yy + dy, xx], order=1, mode="constant")
                      for c in range(4)])


def largura_cabeca(img):
    a = img[..., 3] > 127
    t = topo(img)
    return a[t + 6:t + 16].sum(1).mean()


def aumentar_cabeca(img, f):
    a = img[..., 3] > 127
    t = topo(img)
    xs_cab = np.nonzero(a[t:t + 14].any(0))[0]
    x0, x1 = xs_cab.min() - 4, xs_cab.max() + 4
    cx, cy = (xs_cab.min() + xs_cab.max()) / 2, t + 13
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    wy = np.clip((t + 34 - yy) / 12, 0, 1)
    wx = np.clip(1 - np.maximum(x0 - xx, xx - x1) / 8, 0, 1)
    w = wy * wx
    sx = xx + w * ((xx - cx) / f - (xx - cx))
    sy = yy + w * ((yy - cy) / f - (yy - cy))
    return np.dstack([nd.map_coordinates(img[..., c], [sy, sx], order=1, mode="constant")
                      for c in range(4)])


METADE = N // 2
# a cabeça também fica um pouco menor no primeiro passo: igualamos o tamanho
esc = np.array([largura_cabeca(quadros[k + METADE]) / largura_cabeca(quadros[k]) for k in range(METADE)])
esc = np.maximum(np.convolve(np.concatenate([esc[:1], esc, esc[-1:]]), [0.25, 0.5, 0.25], "valid"), 1)
print("cabeça aumentada", np.round(esc, 3))
for k in range(METADE):
    if esc[k] > 1.005:
        quadros[k] = np.clip(aumentar_cabeca(quadros[k].astype(float), esc[k]), 0, 255).astype(np.uint8)
        roupas[k] = np.clip(aumentar_cabeca(roupas[k].astype(float), esc[k]), 0, 255).astype(np.uint8)
alt = np.array([topo(quadros[k]) - topo(quadros[k + METADE]) for k in range(METADE)], float)
alt = np.maximum(np.convolve(np.concatenate([alt[:1], alt, alt[-1:]]), [0.25, 0.5, 0.25], "valid"), 0)
print("cabeça levantada (px)", np.round(alt, 1))
for k in range(METADE):
    if alt[k] > 0.5:
        quadros[k] = np.clip(levantar_cabeca(quadros[k].astype(float), alt[k]), 0, 255).astype(np.uint8)
        roupas[k] = np.clip(levantar_cabeca(roupas[k].astype(float), alt[k]), 0, 255).astype(np.uint8)
# a deformação borra o contorno: refazemos o contorno nítido nos quadros mexidos
for k in range(METADE):
    if esc[k] > 1.005 or alt[k] > 0.5:
        q, r = quadros[k], roupas[k]
        m = q[..., 3] > 127
        b = m & ~nd.binary_erosion(m, iterations=1)
        q[..., :3] = r[..., :3]
        q[b, :3] = 35
        q[..., 3] = m * 255
        r[..., 3] = (m & ~b) * 255
# chão = pé mais baixo de todos os quadros; cabeça = média do topo
chao = max(np.nonzero(q[..., 3] > 0)[0].max() for q in quadros)
cab = np.mean([np.nonzero(q[..., 3] > 0)[1][np.nonzero(q[..., 3] > 0)[0] < np.nonzero(q[..., 3] > 0)[0].min() + 20].mean() for q in quadros])
for velho in os.listdir(dst):
    os.remove(os.path.join(dst, velho))
for k in range(N):
    Image.fromarray(quadros[k]).save(os.path.join(dst, f"correndo-{k + 1}.png"))
    Image.fromarray(roupas[k]).save(os.path.join(dst, f"roupa-{k + 1}.png"))
with open(os.path.join(dst, "ancora"), "w") as f:
    # posição da cabeça e do chão no quadro; passos = quantos passos os quadros cobrem
    f.write(f"cabeca_x={cab:.1f}\nchao_y={chao + 1}\npassos=2\n")
print("quadros", N, "chão", chao + 1, "cabeça", round(cab, 1))
