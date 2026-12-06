"""Gera data/atleta/ a partir do GIF "American flag man running" (Pixabay, DEZYNE_3D,
https://pixabay.com/pt/gifs/americano-bandeira-eua-n%C3%B3s-esporte-4438/, Licença de
Conteúdo do Pixabay: uso livre, inclusive modificado, sem exigir crédito).

O que muda em relação ao original: usamos 12 quadros (um passo, quadros 186 a 197 do
GIF), viramos para a direita, trocamos a roupa da bandeira por uma cor lisa (o app
pinta com a cor de destaque do KDE) e pomos um contorno escuro fino.

Entrada: uma pasta com branco.png e preto.png, os 12 quadros lado a lado (6 colunas x
2 linhas de 204x250 px, recortados na caixa x 154-357, y 21-270 do GIF) sobre fundo
branco e sobre fundo preto; a diferença entre os dois dá a transparência.

Uso: python3 ferramentas/atleta-pixabay.py PASTA data/atleta
Precisa de numpy, scipy e Pillow (só para quem desenvolve; o app não usa).
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd

src, dst = sys.argv[1], sys.argv[2]
W, H, COLS, N = 204, 250, 6, 12
B = np.asarray(Image.open(os.path.join(src, "branco.png")).convert("RGB")).astype(float)
P = np.asarray(Image.open(os.path.join(src, "preto.png")).convert("RGB")).astype(float)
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
    quadros.append(np.ascontiguousarray(q[:, ::-1]).astype(np.uint8))  # virado para a direita
    roupas.append(np.ascontiguousarray(r[:, ::-1]).astype(np.uint8))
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
    f.write(f"cabeca_x={cab:.1f}\nchao_y={chao + 1}\npassos=1\n")
print("quadros", N, "chão", chao + 1, "cabeça", round(cab, 1))
