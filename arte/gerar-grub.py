#!/usr/bin/env python3
"""Gera o tema do GRUB do Doors OS (pacote doors-grub-tema).

Uso: python3 -I arte/gerar-grub.py <repo doors-componentes> <pasta de ícones do distro-grub-themes>
  ex.: python3 -I arte/gerar-grub.py . /caminho/distro-grub-themes/assets/icons
Precisa de PIL (python3-pil), grub-mkfont (grub-common) e das fontes Noto Sans e DejaVu Sans Mono.

Visual combinado em 12/12/2026 (prévia no Claude): fundo Túnel subterrâneo antigo, menu à esquerda
num painel escuro translúcido com desfoque, seleção em âmbar, textos em português.
O GRUB não desfoca nem desenha painéis: o fundo, o painel, o logo, o título e o rodapé vão
prontos no background.jpg; o GRUB desenha por cima as entradas, a seleção e a contagem.
Tudo é medido em 1920x1080 (o GRUB estica o fundo; as distribuições pedem 1920x1080 primeiro).
"""
import os, shutil, subprocess, sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

R = os.path.abspath(sys.argv[1])
ICONES = sys.argv[2]
OUT = f"{R}/packages/doors-grub-tema/raiz/usr/share/grub/themes/doors"
FUNDO = f"{R}/packages/doors-papeis-de-parede/raiz/usr/share/wallpapers/DoorsTunel/contents/images/2560x1440.jpg"
LOGO = f"{R}/arte/logos/logo-256.png"
NOTO = "/usr/share/fonts/truetype/noto"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
W, H = 1920, 1080

AMBAR, AMBAR_CLARO = (255, 184, 76), "#ffd27a"
# painel do menu (px em 1920x1080)
PX, PY, PW = 160, 290, 880
PAD_TOPO, PAD_LADO, PAD_BAIXO = 36, 32, 28
TITULO_H = 56                       # título + espaço até a primeira entrada
ITEM_H, ITEM_ESP, ITENS = 54, 8, 7   # 7 entradas em 1080p; em 720p cabem 4 (o GRUB não diminui a fonte)
FONTE_ITEM, FONTE_CONTAGEM, ICONE = 24, 22, 34
MENU_Y = PY + PAD_TOPO + TITULO_H
MENU_H = ITENS * ITEM_H + (ITENS - 1) * ITEM_ESP
PH = PAD_TOPO + TITULO_H + MENU_H + PAD_BAIXO
CONTAGEM_Y = PY + PH + 26

# ícones por classe de entrada do GRUB (menuentry --class): os do distro-grub-themes (GPL-3.0)
CLASSES = ["windows", "windows11", "debian", "ubuntu", "kubuntu", "xubuntu", "linuxmint", "fedora",
           "arch", "archlinux", "manjaro", "opensuse", "pop-os", "zorin", "elementary", "gnu-linux",
           "linux", "macosx", "efi", "memtest", "recovery", "unknown"]


def fonte(nome, tam):
    return ImageFont.truetype(f"{NOTO}/{nome}", tam)


def pct(v, total):
    # o GRUB só aceita percentual inteiro (+ pixels): exato em 1920x1080, proporcional nas outras
    p = v * 100 // total
    resto = v - p * total // 100
    return f"{p}%+{resto}" if resto else f"{p}%"


os.makedirs(f"{OUT}/icons", exist_ok=True)

# --- fundo: Túnel um pouco escurecido, painel com desfoque, logo, título e rodapé
base = ImageOps.fit(Image.open(FUNDO).convert("RGB"), (W, H), Image.LANCZOS)
base = ImageEnhance.Brightness(base).enhance(0.75)
caixa = (PX, PY, PX + PW, PY + PH)
mascara = Image.new("L", (W, H), 0)
ImageDraw.Draw(mascara).rounded_rectangle(caixa, 22, fill=255)
base.paste(base.filter(ImageFilter.GaussianBlur(16)), (0, 0), mascara)
camada = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(camada)
d.rounded_rectangle(caixa, 22, fill=(10, 14, 22, 148))
# rodapé numa pílula escura (legível sobre qualquer parte do fundo)
# as setas vêm da DejaVu Sans (a Noto Sans não tem ↑ ↓)
setas, rodape = "↑ ↓", "  escolhe   ·   Enter inicia   ·   E edita os comandos   ·   C abre a linha de comando"
f_rod = fonte("NotoSans-Regular.ttf", 21)
f_setas = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 21)
sw = d.textlength(setas, font=f_setas)
rw = sw + d.textlength(rodape, font=f_rod)
rx, ry = (W - rw) / 2, H - 48 - 44
d.rounded_rectangle((rx - 28, ry, rx + rw + 28, ry + 44), 22, fill=(10, 14, 22, 153))
img = Image.alpha_composite(base.convert("RGBA"), camada)
d = ImageDraw.Draw(img)
d.text((rx, ry + 22), setas, font=f_setas, fill="#e3e9f0", anchor="lm")
d.text((rx + sw, ry + 22), rodape, font=f_rod, fill="#e3e9f0", anchor="lm")
logo = Image.open(LOGO).convert("RGBA").resize((72, 72), Image.LANCZOS)
img.alpha_composite(logo, (PX, 110))
d.text((PX + 92, 146), "Doors OS", font=fonte("NotoSans-Bold.ttf", 46), fill="#f0f4f8", anchor="lm")
d.text((PX + PAD_LADO + 8, PY + PAD_TOPO), "Escolha o sistema para iniciar",
       font=fonte("NotoSans-Bold.ttf", 28), fill="#f0f4f8")
img.convert("RGB").save(f"{OUT}/background.jpg", quality=92, optimize=True)

# --- seleção: cantos arredondados com borda âmbar e fundo âmbar translúcido (w | c | e)
CANTO = 14
sel = Image.new("RGBA", (CANTO * 2 + 1, ITEM_H), (0, 0, 0, 0))
ImageDraw.Draw(sel).rounded_rectangle((0, 0, sel.width - 1, ITEM_H - 1), 12,
                                      fill=AMBAR + (51,), outline=AMBAR + (255,), width=2)  # altura = ITEM_H
sel.crop((0, 0, CANTO, ITEM_H)).save(f"{OUT}/select_w.png")
sel.crop((CANTO, 0, CANTO + 1, ITEM_H)).save(f"{OUT}/select_c.png")
sel.crop((CANTO + 1, 0, sel.width, ITEM_H)).save(f"{OUT}/select_e.png")

# --- ícones: o Doors (classe "doors", que o GRUB tira do nome do sistema) + os do distro-grub-themes
Image.open(LOGO).convert("RGBA").resize((64, 64), Image.LANCZOS).save(f"{OUT}/icons/doors.png")
for c in CLASSES:
    o = f"{ICONES}/{c}.png"
    if os.path.exists(o):
        shutil.copyfile(o, f"{OUT}/icons/{c}.png")
    else:
        print(f"AVISO: sem ícone {c}", file=sys.stderr)

# --- fontes do GRUB (.pf2): o 00_header carrega todas as .pf2 da pasta do tema
for arq, tam, nome in (("NotoSans-Regular.ttf", FONTE_ITEM, f"noto-sans-{FONTE_ITEM}"), ("NotoSans-Regular.ttf", FONTE_CONTAGEM, f"noto-sans-{FONTE_CONTAGEM}")):
    subprocess.run(["grub-mkfont", "-s", str(tam), "-o", f"{OUT}/{nome}.pf2", f"{NOTO}/{arq}"], check=True)
subprocess.run(["grub-mkfont", "-s", "16", "-o", f"{OUT}/dejavu-sans-mono-16.pf2", MONO], check=True)

# --- theme.txt (posições em %, para acompanhar o fundo esticado em outras resoluções)
LX = PX + PAD_LADO
tema = f"""# Doors OS: tema do GRUB (gerado por arte/gerar-grub.py; não edite à mão)
# Fundo: Túnel subterrâneo antigo (Doors OS Project). Ícones: distro-grub-themes (GPL-3.0).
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
  left = {pct(LX, W)}
  top = {pct(MENU_Y, H)}
  width = {pct(PW - 2 * PAD_LADO, W)}
  height = {pct(MENU_H, H)}
  item_font = "Noto Sans Regular {FONTE_ITEM}"
  item_color = "#d5dde6"
  selected_item_color = "#ffffff"
  icon_width = {ICONE}
  icon_height = {ICONE}
  item_icon_space = 22
  item_height = {ITEM_H}
  item_padding = 12
  item_spacing = {ITEM_ESP}
  selected_item_pixmap_style = "select_*.png"
  scrollbar = false
}}

+ label {{
  left = {pct(LX, W)}
  top = {pct(CONTAGEM_Y, H)}
  width = {pct(PW, W)}
  align = "left"
  id = "__timeout__"
  text = "Iniciando em %d s"
  color = "{AMBAR_CLARO}"
  font = "Noto Sans Regular {FONTE_CONTAGEM}"
}}
"""
open(f"{OUT}/theme.txt", "w").write(tema)
print(OUT)
