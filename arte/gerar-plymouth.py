#!/usr/bin/env python3
"""Gera as imagens da tela de inicialização (Plymouth, tema "doors").

Uso (na raiz do doors-componentes):  python3 arte/gerar-plymouth.py
  porta.png  a porta do logo (arte/logos/logo-256.png), em cima
  nome-00..24.png  o nome com o brilho passando (00 = parado), feitos a partir do nome.png
O nome.png ("Doors OS" em Noto Sans Bold, branco) e o ponto.png (bolinhas da senha) são fixos.
"""
import os
from PIL import Image

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLY = f"{R}/packages/doors-plymouth/raiz/usr/share/plymouth/themes/doors"

# porta: só a parte desenhada do logo, 320 px de altura (o script reduz conforme a tela)
porta = Image.open(f"{R}/arte/logos/logo-256.png").convert("RGBA")
porta = porta.crop(porta.getbbox())
porta = porta.resize((round(porta.width * 320 / porta.height), 320), Image.LANCZOS)
porta.save(f"{PLY}/porta.png")

# brilho: quadros do nome com uma faixa de luz inclinada passando da esquerda para a direita.
# O nome fica um pouco apagado (cinza claro) e a faixa o deixa branco; o doors.script troca
# os quadros e espera um pouco entre uma passada e outra.
QUADROS = 24
BASE = (176, 184, 194); LUZ = (255, 255, 255)
nome = Image.open(f"{PLY}/nome.png").convert("RGBA")
alfa = nome.getchannel("A")
w, h = nome.size
faixa = 70                      # largura da faixa de luz, em pixels
inclina = 0.35                  # quanto a faixa deita (x anda isso por pixel de altura)
for q in range(QUADROS + 1):    # o quadro 0 é o nome parado, sem brilho
    im = Image.new("RGBA", (w, h))
    px = im.load(); a = alfa.load()
    centro = -faixa + (w + 2 * faixa + h * inclina) * (q - 1) / (QUADROS - 1) if q else -10**6
    for y in range(h):
        for x in range(w):
            if not a[x, y]:
                continue
            d = abs((x + (h - y) * inclina) - centro) / (faixa / 2)
            k = max(0.0, 1 - d * d)      # 1 no meio da faixa, some nas bordas
            cor = tuple(round(BASE[i] + (LUZ[i] - BASE[i]) * k) for i in range(3))
            px[x, y] = cor + (a[x, y],)
    im.save(f"{PLY}/nome-{q:02d}.png", optimize=True)

print("ok:", PLY)
