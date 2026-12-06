"""Recorta a folha de quadros do atleta (desenho do Fernando, gerado no Gemini) em
data/atleta/: correndo-N.png (quadro com fundo transparente, na ordem do ciclo da
corrida, cabeça alinhada e chão na base) e roupa-N.png (só as partes vermelhas, em
cinza, para o app pintar com a cor de destaque do KDE).

Uso: python3 ferramentas/recortar-atleta.py ferramentas/atleta-folha.jpg data/atleta
Precisa de numpy, scipy e Pillow (só para quem desenvolve; o app não usa).
"""
import os, sys, numpy as np
from PIL import Image
from scipy import ndimage as nd
src, dst = sys.argv[1], sys.argv[2]
im = np.asarray(Image.open(src).convert("RGB")).astype(float)
mx, mn = im.max(2), im.min(2)
cand = (mn > 95) & (mx - mn < 35)
lab, n = nd.label(cand)
borda = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
bg = np.isin(lab, list(borda))
# bolsões brancos fechados (entre braço e corpo) também são fundo
branco = (mn > 232) & ~bg
lb, nb = nd.label(branco)
areas = nd.sum(branco, lb, range(1, nb + 1))
for i, a in enumerate(areas, 1):
    if a > 400:
        bg |= lb == i
sombra = bg & (mx < 200)
fig = ~bg
lf, nf = nd.label(fig)
areas = nd.sum(fig, lf, range(1, nf + 1))
grandes = [i + 1 for i, a in enumerate(areas) if a > 3000]
print("figuras", len(grandes))
objs = nd.find_objects(lf)
quadros = []
for i in grandes:
    sl = objs[i - 1]
    y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
    # junta pedacinhos soltos dentro da caixa
    m = np.zeros_like(fig)
    m[y0:y1, x0:x1] = fig[y0:y1, x0:x1]
    m = nd.binary_dilation(lf == i, iterations=2) & fig | (m & (lf != 0) & np.isin(lf, [j for j in range(1, nf + 1) if areas[j - 1] < 3000]))
    # sombra do quadro: logo abaixo dos pés
    s = np.zeros_like(sombra)
    s[y1 - 40:min(y1 + 60, im.shape[0]), max(0, x0 - 60):x1 + 60] = sombra[y1 - 40:min(y1 + 60, im.shape[0]), max(0, x0 - 60):x1 + 60]
    ys, xs = np.nonzero(s)
    cx, cy = xs.mean(), ys.mean()
    quadros.append((y0 // 300, x0, m, cx, cy))
quadros.sort(key=lambda q: (q[0] > 1, q[1]))
# alfa nas bordas (desfaz a mistura com o branco)
L = im.mean(2)
borda_bg = nd.binary_dilation(bg, iterations=1)
saida = []
for k, (_, _, m, cx, cy) in enumerate(quadros):
    a = m.astype(float)
    e = m & borda_bg
    a[e] = np.clip((255 - L[e]) / 180, 0, 1)
    rgb = im.copy()
    aa = np.maximum(a, 1e-3)[..., None]
    rgb = np.clip((rgb - (1 - aa) * 255) / aa, 0, 255)
    rgba = np.dstack([rgb, a * 255]).astype(np.uint8)
    ys, xs = np.nonzero(m)
    saida.append((rgba, xs.min(), xs.max(), ys.min(), ys.max(), cx, cy))
# tela comum com a âncora (centro da sombra) no mesmo ponto
esq = max(cx - x0 for _, x0, _, _, _, cx, _ in saida)
dir_ = max(x1 - cx for _, _, x1, _, _, cx, _ in saida)
cima = max(cy - y0 for _, _, _, y0, _, _, cy in saida)
baixo = max(y1 - cy for _, _, _, _, y1, _, cy in saida)
W, H = int(esq + dir_) + 4, int(cima + baixo) + 4
print("tela", W, H, "chão em y =", int(cima) + 2)
# A folha tem 8 quadros, mas os braços ficam iguais em todos (só as pernas trocam),
# então o ciclo usa UM passo, que se repete: pé chega à frente (1), amortece (3),
# perna de apoio embaixo do corpo (5), empurra o chão com o outro joelho subindo (8)
# e voo (7). Quadros numerados como na folha, da esquerda para a direita, linha a linha.
ORDEM = [int(n) for n in os.environ.get("ORDEM", "1,3,5,8,7").split(",")]
CABECA_X = 250  # cabeça sempre na mesma coluna: o corpo não "anda" no lugar


def vermelho(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    v = np.clip((np.minimum(r - g, r - b) / (r + 1e-3) - 0.5) / 0.2, 0, 1)
    v[r < 90] = 0
    return v * (a[..., 3] / 255)


for velho in os.listdir(dst):
    if velho.endswith(".png"):
        os.remove(os.path.join(dst, velho))
for k, i in enumerate(ORDEM):
    rgba, x0, x1, y0, y1, cx, cy = saida[i - 1]
    img = Image.fromarray(rgba).crop((x0, y0, x1 + 1, y1 + 1))
    t = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    t.paste(img, (int(round(esq + 2 - (cx - x0))), int(round(cima + 2 - (cy - y0)))))
    a = np.asarray(t).astype(float)
    # alinha pela cabeça (a parte que menos mexe na corrida)
    ys, xs = np.nonzero(a[..., 3] > 128)
    hx = xs[ys < ys.min() + 60].mean()
    t2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    t2.paste(t, (int(round(CABECA_X - hx)), 0), t)
    t2.save(f"{dst}/correndo-{k + 1}.png")
    # partes vermelhas (regata, faixas, detalhes do tênis) em tons de cinza
    a = np.asarray(t2).astype(float)
    v = np.clip(a[..., 0] / 215 * 255, 0, 255)
    roupa = np.dstack([v, v, v, vermelho(a) * 255]).astype(np.uint8)
    Image.fromarray(roupa).save(f"{dst}/roupa-{k + 1}.png")
