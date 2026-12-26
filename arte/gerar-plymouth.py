#!/usr/bin/env python3
"""Gera as imagens da tela de inicialização (Plymouth, tema "alpendre", módulo two-step).

Uso (na raiz do alpendre-componentes):  python3 -I arte/gerar-plymouth.py

Como a tela funciona (alpendre.plymouth):
  - no centro fica o logo do fabricante que a placa-mãe guarda (tabela BGRT do UEFI: Dell, Lenovo,
    HP...), no mesmo lugar em que a BIOS o desenhou, então a tela não pisca;
  - sem esse logo (VM, PC montado, BIOS antiga) aparece a porta do Alpendre no lugar (bgrt-fallback.png);
  - embaixo, a porta do Alpendre ao lado do nome "Alpendre OS", com um brilho passando pelas letras
    (throbber-0001..0048.png), como o Zorin põe o logo dele embaixo do da Dell;
  - na verificação do pendrive (Ubuntu) o nome dá lugar à barra de progresso e ao texto.

Arquivos gerados em packages/alpendre-plymouth/raiz/usr/share/plymouth/themes/alpendre:
  bgrt-fallback.png  a porta do logo (arte/logos/logo-256.png)
  throbber-NNNN.png  a porta pequena e o nome com o brilho; o Plymouth toca os quadros em 2 s, em volta:
                     metade com a faixa de luz andando, metade com o nome parado (pausa)
  entry.png, lock.png, bullet.png  campo, cadeado e bolinhas da senha do disco criptografado
O nome.png ("Alpendre OS" em Noto Sans Bold, branco) e o ponto.png (bolinha da senha) são fixos.
"""
import os
import shutil
from PIL import Image, ImageDraw

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLY = f"{R}/packages/alpendre-plymouth/raiz/usr/share/plymouth/themes/alpendre"

# limpa os quadros antigos (o Plymouth lê todos os throbber-*.png da pasta)
for f in os.listdir(PLY):
    if f.startswith(("throbber-", "nome-")) or f in ("porta.png", "alpendre.script"):
        os.remove(f"{PLY}/{f}")

# porta: só a parte desenhada do logo, 220 px de altura (tamanho de um logo de BIOS numa tela 1080p)
porta = Image.open(f"{R}/arte/logos/logo-256.png").convert("RGBA")
porta = porta.crop(porta.getbbox())
porta = porta.resize((round(porta.width * 220 / porta.height), 220), Image.LANCZOS)
porta.save(f"{PLY}/bgrt-fallback.png")

# brilho: o nome um pouco apagado (cinza claro) e uma faixa de luz inclinada que o deixa branco
QUADROS = 24                   # quadros com a faixa andando (~1 s)
PAUSA = 24                     # quadros com o nome parado (~1 s)
BASE = (176, 184, 194); LUZ = (255, 255, 255)
nome = Image.open(f"{PLY}/nome.png").convert("RGBA")
alfa = nome.getchannel("A")
w, h = nome.size
faixa = 70                     # largura da faixa de luz, em pixels
inclina = 0.35                 # quanto a faixa deita (x anda isso por pixel de altura)


def quadro(centro):
    im = Image.new("RGBA", (w, h))
    px = im.load(); a = alfa.load()
    for y in range(h):
        for x in range(w):
            if not a[x, y]:
                continue
            d = abs((x + (h - y) * inclina) - centro) / (faixa / 2)
            k = max(0.0, 1 - d * d)          # 1 no meio da faixa, some nas bordas
            cor = tuple(round(BASE[i] + (LUZ[i] - BASE[i]) * k) for i in range(3))
            px[x, y] = cor + (a[x, y],)
    return im


# porta pequena à esquerda do nome (o brilho passa só pelas letras)
PORTA_ALT, VAO = 64, 18
portinha = porta.resize((round(porta.width * PORTA_ALT / porta.height), PORTA_ALT), Image.LANCZOS)
LW = portinha.width + VAO + w
LH = max(PORTA_ALT, h)


def com_porta(nome_img):
    im = Image.new("RGBA", (LW, LH))
    im.alpha_composite(portinha, (0, (LH - PORTA_ALT) // 2))
    im.alpha_composite(nome_img, (portinha.width + VAO, (LH - h) // 2))
    return im


n = 1
for q in range(QUADROS):
    centro = -faixa + (w + 2 * faixa + h * inclina) * q / (QUADROS - 1)
    com_porta(quadro(centro)).save(f"{PLY}/throbber-{n:04d}.png", optimize=True); n += 1
parado = com_porta(quadro(-10**6))
for _ in range(PAUSA):
    parado.save(f"{PLY}/throbber-{n:04d}.png", optimize=True); n += 1

# senha do disco: campo arredondado translúcido, cadeado e bolinhas
E = 4  # desenha 4x maior e reduz, para as bordas ficarem lisas
cw, ch = 320, 40
im = Image.new("RGBA", (cw * E, ch * E))
d = ImageDraw.Draw(im)
d.rounded_rectangle((0, 0, cw * E - 1, ch * E - 1), radius=10 * E, fill=(255, 255, 255, 28),
                    outline=(255, 255, 255, 110), width=2 * E)
im.resize((cw, ch), Image.LANCZOS).save(f"{PLY}/entry.png", optimize=True)

lw, lh = 24, 30
im = Image.new("RGBA", (lw * E, lh * E))
d = ImageDraw.Draw(im)
d.rounded_rectangle((5 * E, 1 * E, 19 * E, 19 * E), radius=7 * E, outline=(240, 244, 248, 255), width=3 * E)
d.rounded_rectangle((1 * E, 12 * E, 23 * E, 29 * E), radius=3 * E, fill=(240, 244, 248, 255))
d.ellipse((10 * E, 17 * E, 14 * E, 21 * E), fill=(0, 0, 0, 0))
im.resize((lw, lh), Image.LANCZOS).save(f"{PLY}/lock.png", optimize=True)

shutil.copyfile(f"{PLY}/ponto.png", f"{PLY}/bullet.png")

print("ok:", PLY, f"({n - 1} quadros)")
