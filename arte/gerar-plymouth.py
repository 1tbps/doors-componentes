#!/usr/bin/env python3
"""Gera as imagens da tela de inicialização (Plymouth, tema "doors").

Uso (na raiz do doors-componentes):  python3 arte/gerar-plymouth.py
  porta.png  a porta do logo (arte/logos/logo-256.png), em cima
  chave.png  a chave dourada que gira embaixo do nome (desenhada aqui, quadrada,
             centrada: o doors.script gira a imagem em volta do centro)
O nome (nome.png, "Doors OS" em Noto Sans Bold) e o ponto.png (bolinhas da senha) são fixos.
"""
import os
from PIL import Image, ImageDraw

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLY = f"{R}/packages/doors-plymouth/raiz/usr/share/plymouth/themes/doors"

# porta: só a parte desenhada do logo, 320 px de altura (o script reduz conforme a tela)
porta = Image.open(f"{R}/arte/logos/logo-256.png").convert("RGBA")
porta = porta.crop(porta.getbbox())
porta = porta.resize((round(porta.width * 320 / porta.height), 320), Image.LANCZOS)
porta.save(f"{PLY}/porta.png")

# chave: desenhada 4x maior e reduzida (bordas suaves)
S = 512; FINAL = 128
OURO = (255, 210, 122, 255); BORDA = (176, 122, 40, 255)
def chave(d, cor, g):
    c = S / 2
    # argola
    bx = S * 0.25
    d.ellipse((bx - S*0.17 - g, c - S*0.17 - g, bx + S*0.17 + g, c + S*0.17 + g), fill=cor)
    # haste
    d.rectangle((bx, c - S*0.035 - g, S*0.92 + g, c + S*0.035 + g), fill=cor)
    # anel da haste, perto da argola
    d.rectangle((S*0.44 - g, c - S*0.06 - g, S*0.48 + g, c + S*0.06 + g), fill=cor)
    # dentes
    d.rectangle((S*0.80 - g, c, S*0.85 + g, c + S*0.15 + g), fill=cor)
    d.rectangle((S*0.87 - g, c, S*0.92 + g, c + S*0.11 + g), fill=cor)
im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
chave(d, BORDA, S * 0.012)
chave(d, OURO, 0)
bx = S * 0.25   # furo da argola
d.ellipse((bx - S*0.075, S/2 - S*0.075, bx + S*0.075, S/2 + S*0.075), fill=BORDA)
d.ellipse((bx - S*0.063, S/2 - S*0.063, bx + S*0.063, S/2 + S*0.063), fill=(0, 0, 0, 0))
im.resize((FINAL, FINAL), Image.LANCZOS).save(f"{PLY}/chave.png")
print("ok:", PLY)
