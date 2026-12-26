#!/usr/bin/env python3
"""Gera o tema do GRUB do Alpendre OS (pacote alpendre-grub-tema): menu do pendrive e, com dual boot, do
sistema instalado.

Uso: python3 -I arte/gerar-grub.py <repo alpendre-componentes> <pasta de ícones do distro-grub-themes>
  ex.: python3 -I arte/gerar-grub.py . /caminho/distro-grub-themes/assets/icons
Precisa de PIL (python3-pil), grub-mkfont (grub-common) e das fontes Noto Sans, DejaVu Sans e
DejaVu Sans Mono.

Visual igual ao dos temas do Ventoy do Alpendre (arte/gerar-ventoy.py, combinado em 20/12/2026 e testado
no pendrive), com o fundo Túnel subterrâneo antigo: sem painel; uma sombra suave vem da esquerda e
some aos poucos, só para o texto ficar legível. Seleção em branco translúcido sem borda, com a fonte
um pouco maior (22 contra 20). Os ícones do distro-grub-themes (brancos) são tingidos com a cor de
cada marca; o do Alpendre é o próprio logo. Embaixo à esquerda, no lugar da linha de atalhos do Ventoy,
as teclas do GRUB (vão prontas no fundo: a Noto Sans não tem as setas).
Tudo é medido em 1920x1080 (o GRUB estica o fundo; as posições vão em %).
"""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

R = os.path.abspath(sys.argv[1])
ICONES = sys.argv[2]
EXTRAS = f"{R}/arte/fontes/icones-ventoy"
OUT = f"{R}/packages/alpendre-grub-tema/raiz/usr/share/grub/themes/alpendre"
FUNDO = f"{R}/packages/alpendre-papeis-de-parede/raiz/usr/share/wallpapers/AlpendreTunel/contents/images/5120x2880.jpg"
LOGO = f"{R}/arte/logos/logo-256.png"
NOTO = "/usr/share/fonts/truetype/noto"
DEJAVU = "/usr/share/fonts/truetype/dejavu"
W, H = 1920, 1080

# menu (px em 1920x1080), igual ao do Ventoy: 13 entradas visíveis. Só a largura é outra: os nomes são
# mais compridos ("Experimentar ou instalar o Alpendre OS 27.04 Brandemburgo dev 11") e a letra não
# encolhe nas telas menores; por isso ela é fixa em pixels, e não em %
MX, MY = 150, 270
ITEM_H, ESP, ICONE = 44, 4, 26
FONTE, FONTE_SEL, FONTE_CONTAGEM = 20, 22, 18
LARGURA = "820"
ITENS = 13
MENU_H = ITENS * ITEM_H + (ITENS - 1) * ESP
CONTAGEM_Y = MY + MENU_H + 24
ATALHOS_Y = 1022

# ícones por classe de entrada do GRUB (menuentry --class): os do distro-grub-themes (GPL-3.0),
# tingidos com a cor de cada marca (as mesmas do gerar-ventoy.py); os sem cor ficam brancos
CORES = {
    "ubuntu": "#E95420", "kubuntu": "#2A8BD8", "xubuntu": "#3D8FD1", "lubuntu": "#2F7FE0",
    "linuxmint": "#87CF3E", "pop-os": "#48B9C7", "pop": "#48B9C7", "zorin": "#15A6F0",
    "elementary": "#64BAFF", "neon": "#2BA4DB", "fedora": "#51A2DA", "endeavouros": "#8F7FFF",
    "archlinux": "#1793D1", "arch": "#1793D1", "manjaro": "#35BF5C", "debian": "#E0336B",
    "windows11": "#2AA7F0", "windows": "#2AA7F0", "recovery": "#F2B84B", "opensuse": "#73BA25",
}
CLASSES = ["windows", "windows11", "debian", "ubuntu", "kubuntu", "xubuntu", "linuxmint", "fedora",
           "arch", "archlinux", "manjaro", "opensuse", "pop-os", "pop", "zorin", "elementary",
           "endeavouros", "neon", "gnu-linux", "linux", "macosx", "efi", "memtest", "recovery",
           "unknown"]


def pct(v, total):
    # o GRUB só aceita percentual inteiro (+ pixels): exato em 1920x1080, proporcional nas outras
    p = v * 100 // total
    resto = v - p * total // 100
    return f"{p}%+{resto}" if resto else f"{p}%"


def tingir(src, cor):
    # branco vira a cor cheia; cinzas viram tons mais escuros dela; a transparência fica igual
    a = Image.open(src).convert("RGBA")
    rgb = Image.new("RGB", (1, 1), cor).getpixel((0, 0))
    lum = a.convert("L")
    canais = [lum.point(lambda v, c=c: round(c * v / 255)) for c in rgb]
    return Image.merge("RGBA", canais + [a.getchannel("A")])


os.makedirs(f"{OUT}/icons", exist_ok=True)
for f in os.listdir(OUT):   # tira as fontes e ícones da versão anterior
    if f.endswith(".pf2"):
        os.remove(f"{OUT}/{f}")
for f in os.listdir(f"{OUT}/icons"):
    os.remove(f"{OUT}/icons/{f}")

# --- fundo: Túnel um pouco escurecido, sombra da esquerda, logo, nome e teclas
img = ImageOps.fit(Image.open(FUNDO).convert("RGB"), (W, H), Image.LANCZOS)
img = ImageEnhance.Brightness(img).enhance(0.9).convert("RGBA")
sombra = Image.new("L", (W, 1))
for x in range(W):
    sombra.putpixel((x, 0), round(190 * (1 - min(1, x / 1100)) ** 1.5))
camada = Image.new("RGBA", (W, H), (6, 9, 15, 0))
camada.putalpha(sombra.resize((W, H)))
img = Image.alpha_composite(img, camada)
img.alpha_composite(Image.open(LOGO).convert("RGBA").resize((44, 44), Image.LANCZOS), (MX + 10, 160))
d = ImageDraw.Draw(img)
d.text((MX + 68, 182), "Alpendre OS", fill="#eef2f6", anchor="lm",
       font=ImageFont.truetype(f"{NOTO}/NotoSans-Regular.ttf", 30))
f_tec = ImageFont.truetype(f"{NOTO}/NotoSans-Regular.ttf", FONTE_CONTAGEM)
f_setas = ImageFont.truetype(f"{DEJAVU}/DejaVuSans.ttf", FONTE_CONTAGEM)
x = MX + 10
for texto, f in (("↑ ↓", f_setas), ("  escolhe    Enter  inicia    E  edita os comandos    C  linha de comando", f_tec)):
    d.text((x, ATALHOS_Y), texto, fill="#b8c2cc", anchor="lm", font=f)
    x += d.textlength(texto, font=f)
img.convert("RGB").save(f"{OUT}/background.jpg", quality=92, optimize=True)

# --- seleção: retângulo arredondado branco translúcido, sem borda (w | c | e)
CANTO = 10
sel = Image.new("RGBA", (CANTO * 2 + 1, ITEM_H), (0, 0, 0, 0))
ImageDraw.Draw(sel).rounded_rectangle((0, 0, sel.width - 1, ITEM_H - 1), 9, fill=(255, 255, 255, 34))
sel.crop((0, 0, CANTO, ITEM_H)).save(f"{OUT}/select_w.png")
sel.crop((CANTO, 0, CANTO + 1, ITEM_H)).save(f"{OUT}/select_c.png")
sel.crop((CANTO + 1, 0, sel.width, ITEM_H)).save(f"{OUT}/select_e.png")

# --- ícones: o Alpendre (classe "alpendre", que o GRUB tira do nome do sistema) + os do distro-grub-themes
Image.open(LOGO).convert("RGBA").resize((64, 64), Image.LANCZOS).save(f"{OUT}/icons/alpendre.png")
for c in CLASSES:
    o = next((p for p in (f"{EXTRAS}/{c}.png", f"{ICONES}/{c}.png") if os.path.exists(p)), None)
    if not o:
        print(f"AVISO: sem ícone {c}", file=sys.stderr)
        continue
    (tingir(o, CORES[c]) if c in CORES else Image.open(o)).save(f"{OUT}/icons/{c}.png")

# --- fontes do GRUB (.pf2): o 00_header (sistema instalado) e o grub.cfg do pendrive carregam todas
# as .pf2 da pasta do tema
for tam in (FONTE_SEL, FONTE, FONTE_CONTAGEM):
    subprocess.run(["grub-mkfont", "-s", str(tam), "-o", f"{OUT}/noto-sans-{tam}.pf2",
                    f"{NOTO}/NotoSans-Regular.ttf"], check=True)
subprocess.run(["grub-mkfont", "-s", "16", "-o", f"{OUT}/dejavu-sans-mono-16.pf2",
                f"{DEJAVU}/DejaVuSansMono.ttf"], check=True)

# --- theme.txt
tema = f"""# Alpendre OS: tema do GRUB (gerado por arte/gerar-grub.py; não edite à mão)
# Mesmo visual dos temas do Ventoy do Alpendre. Fundo: Túnel subterrâneo antigo (Alpendre OS Project).
# Ícones: distro-grub-themes (GPL-3.0), tingidos.
title-text: ""
desktop-image: "background.jpg"
desktop-color: "#0b0f16"
terminal-font: "DejaVu Sans Mono Regular 16"
terminal-left: "0"
terminal-top: "0"
terminal-width: "100%"
terminal-height: "100%"
terminal-border: "0"

+ boot_menu {{
  left = {pct(MX, W)}
  top = {pct(MY, H)}
  width = {LARGURA}
  height = {pct(MENU_H, H)}
  item_font = "Noto Sans Regular {FONTE}"
  item_color = "#aeb8c2"
  selected_item_color = "#ffffff"
  icon_width = {ICONE}
  icon_height = {ICONE}
  item_icon_space = 16
  item_height = {ITEM_H}
  item_padding = 10
  item_spacing = {ESP}
  selected_item_font = "Noto Sans Regular {FONTE_SEL}"
  selected_item_pixmap_style = "select_*.png"
  scrollbar = false
}}

+ label {{
  left = {pct(MX + 10, W)}
  top = {pct(CONTAGEM_Y, H)}
  width = {LARGURA}
  align = "left"
  id = "__timeout__"
  text = "Iniciando em %d s"
  color = "#9aa6b2"
  font = "Noto Sans Regular {FONTE_CONTAGEM}"
}}
"""
open(f"{OUT}/theme.txt", "w").write(tema)
print(OUT)
