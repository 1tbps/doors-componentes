#!/usr/bin/env python3
"""Gera os temas do Ventoy do Alpendre OS (um por papel de parede: themes/alpendre-<papel>).

Uso: python3 -I arte/gerar-ventoy.py <repo alpendre-componentes> <pasta de saída> <pasta de ícones do distro-grub-themes>
  ex.: python3 -I arte/gerar-ventoy.py . /media/.../Ventoy/ventoy/themes /caminho/distro-grub-themes/assets/icons
Os ícones que faltam no distro-grub-themes (bazzite, cachyos, proxmox, tuxedo) ficam, brancos,
em arte/fontes/icones-ventoy e têm prioridade.
Precisa de PIL (python3-pil), grub-mkfont (grub-common) e da fonte Noto Sans.

Visual combinado em 20/12/2026 (testado no pendrive): sem painel; uma sombra suave vem da
esquerda e some aos poucos, só para o texto ficar legível em qualquer papel. Seleção em branco
translúcido sem borda, com a fonte um pouco maior (22 contra 20); o GRUB não tem tamanho de ícone
só para o item selecionado, por isso o aumento é discreto. Os ícones do distro-grub-themes
(brancos) são tingidos com a cor de cada marca; o do Alpendre é o próprio logo. Embaixo à esquerda,
como no tema original do Ventoy: a linha de teclas de atalho (o Ventoy preenche @VTOY_HOTKEY_TIP@
no idioma escolhido) e os avisos de modo ligado (Memdisk, ISO raw, GRUB2, WIMBOOT).

As fontes vão para <saída>/alpendre-comum e o ventoy.json precisa listá-las (o Ventoy não carrega
as .pf2 da pasta do tema), além de apontar os theme.txt:
  "theme": {"file": ["/ventoy/themes/alpendre-aurora/theme.txt", ...], "gfxmode": "max",
            "fonts": ["/ventoy/themes/alpendre-comum/noto-sans-22.pf2",
                      "/ventoy/themes/alpendre-comum/noto-sans-20.pf2",
                      "/ventoy/themes/alpendre-comum/noto-sans-18.pf2",
                      "/ventoy/themes/alpendre-comum/dejavu-sans-mono-16.pf2"]}
  (o mesmo em "theme_uefi")
"""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

R, SAIDA, ICONES = (os.path.abspath(a) for a in sys.argv[1:4])
EXTRAS = f"{R}/arte/fontes/icones-ventoy"
PAPEIS = f"{R}/packages/alpendre-papeis-de-parede/raiz/usr/share/wallpapers"
LOGO = f"{R}/arte/logos/logo-256.png"
NOTO = "/usr/share/fonts/truetype/noto"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
W, H = 1920, 1080

TEMAS = ["aurora", "bibliotecadia", "bibliotecanoite", "cidadefuturista", "cidadegotica", "colina",
         "dunas", "greenline", "ilhaflutuante", "oceano", "orla", "portaencantada", "portalinferno", "tunel"]

# menu (px em 1920x1080): 13 entradas visíveis
MX, MY, MW = 150, 270, 620
ITEM_H, ESP, ICONE = 44, 4, 26
FONTE, FONTE_SEL, FONTE_CONTAGEM = 20, 22, 18
ITENS = 13
MENU_H = ITENS * ITEM_H + (ITENS - 1) * ESP
CONTAGEM_Y = MY + MENU_H + 24
ATALHOS_Y, MODOS_Y = 1022, 986      # linha de atalhos e avisos de modo, perto do rodapé

# cor de cada marca para tingir os ícones brancos (os sem cor aqui ficam brancos)
CORES = {
    "ubuntu": "#E95420", "kubuntu": "#2A8BD8", "xubuntu": "#3D8FD1", "lubuntu": "#2F7FE0",
    "linuxmint": "#87CF3E", "pop-os": "#48B9C7", "pop": "#48B9C7", "zorin": "#15A6F0",
    "elementary": "#64BAFF", "neon": "#2BA4DB", "mx-linux": "#B8C2CC", "fedora": "#51A2DA",
    "bazzite": "#9B6BFF", "endeavouros": "#8F7FFF", "cachyos": "#1DC7B5", "archlinux": "#1793D1",
    "arch": "#1793D1", "manjaro": "#35BF5C", "void": "#5DA36F", "proxmox": "#E57000",
    "debian": "#E0336B", "windows11": "#2AA7F0", "windows": "#2AA7F0", "recovery": "#F2B84B",
    "driver": "#A5B1BD", "tuxedo": "#D0D6DC", "opensuse": "#73BA25", "nixos": "#7EBAE4",
    "nix": "#7EBAE4", "garuda": "#C15CFF", "kali": "#367BF0", "freebsd": "#E0383C",
    "gentoo": "#9D93D6", "centos": "#9CCD2A", "rocky": "#10B981", "alma": "#F2A03D",
    "solus": "#5294E2", "deepin": "#2CA7F8", "nobara": "#B5B5FF", "steamos": "#5DA9E9",
    "vanillaos": "#F5C211",
}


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


def fundo(nome):
    pasta = next(p for p in os.listdir(PAPEIS) if p.lower() == f"alpendre{nome}")
    img = ImageOps.fit(Image.open(f"{PAPEIS}/{pasta}/contents/images/5120x2880.jpg").convert("RGB"),
                       (W, H), Image.LANCZOS)
    img = ImageEnhance.Brightness(img).enhance(0.9).convert("RGBA")
    # sombra da esquerda, sem caixa: forte atrás do texto, some até 1100 px
    sombra = Image.new("L", (W, 1))
    for x in range(W):
        sombra.putpixel((x, 0), round(190 * (1 - min(1, x / 1100)) ** 1.5))
    camada = Image.new("RGBA", (W, H), (6, 9, 15, 0))
    camada.putalpha(sombra.resize((W, H)))
    img = Image.alpha_composite(img, camada)
    img.alpha_composite(Image.open(LOGO).convert("RGBA").resize((44, 44), Image.LANCZOS), (MX + 10, 160))
    ImageDraw.Draw(img).text((MX + 68, 182), "Alpendre OS", fill="#eef2f6", anchor="lm",
                             font=ImageFont.truetype(f"{NOTO}/NotoSans-Regular.ttf", 30))
    return img.convert("RGB")


TEMA = f"""# Alpendre OS para o Ventoy (gerado por arte/gerar-ventoy.py; não edite à mão)
# Fontes em ../alpendre-comum, carregadas pelo ventoy.json. Ícones: distro-grub-themes (GPL-3.0), tingidos.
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
  width = {pct(MW, W)}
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
  width = {pct(MW, W)}
  align = "left"
  id = "__timeout__"
  text = "Iniciando em %d s"
  color = "#9aa6b2"
  font = "Noto Sans Regular {FONTE_CONTAGEM}"
}}

+ label {{
  left = {pct(MX + 10, W)}
  top = {pct(ATALHOS_Y, H)}
  width = {pct(W - MX - 20, W)}
  align = "left"
  text = "@VTOY_HOTKEY_TIP@"
  color = "#b8c2cc"
  font = "Noto Sans Regular {FONTE_CONTAGEM}"
}}
""" + "".join(f"""
+ label {{
  left = {pct(MX + 10 + col * 260, W)}
  top = {pct(MODOS_Y - lin * 30, H)}
  width = {pct(250, W)}
  align = "left"
  text = "@{var}@"
  color = "#ffd27a"
  font = "Noto Sans Regular {FONTE_CONTAGEM}"
}}
""" for col, lin, var in ((0, 0, "VTOY_MEM_DISK"), (0, 1, "VTOY_ISO_RAW"),
                          (1, 0, "VTOY_WIMBOOT_MODE"), (1, 1, "VTOY_GRUB2_MODE"),
                          (2, 0, "VTOY_ISO_UEFI_DRV")))

# seleção: retângulo arredondado branco translúcido, sem borda (w | c | e)
CANTO = 10
sel = Image.new("RGBA", (CANTO * 2 + 1, ITEM_H), (0, 0, 0, 0))
ImageDraw.Draw(sel).rounded_rectangle((0, 0, sel.width - 1, ITEM_H - 1), 9, fill=(255, 255, 255, 34))

icones = {}
for pasta in (ICONES, EXTRAS):
    for arq in sorted(os.listdir(pasta)):
        if arq.endswith(".png"):
            c = arq[:-4]
            icones[arq] = tingir(f"{pasta}/{arq}", CORES[c]) if c in CORES else Image.open(f"{pasta}/{arq}")
icones["alpendre.png"] = Image.open(LOGO).convert("RGBA").resize((64, 64), Image.LANCZOS)

for t in TEMAS:
    o = f"{SAIDA}/alpendre-{t}"
    os.makedirs(f"{o}/icons", exist_ok=True)
    fundo(t).save(f"{o}/background.jpg", quality=92, optimize=True)
    sel.crop((0, 0, CANTO, ITEM_H)).save(f"{o}/select_w.png")
    sel.crop((CANTO, 0, CANTO + 1, ITEM_H)).save(f"{o}/select_c.png")
    sel.crop((CANTO + 1, 0, sel.width, ITEM_H)).save(f"{o}/select_e.png")
    for arq, im in icones.items():
        im.save(f"{o}/icons/{arq}")
    open(f"{o}/theme.txt", "w").write(TEMA)

os.makedirs(f"{SAIDA}/alpendre-comum", exist_ok=True)
for tam in (FONTE_SEL, FONTE, FONTE_CONTAGEM):
    subprocess.run(["grub-mkfont", "-s", str(tam), "-o", f"{SAIDA}/alpendre-comum/noto-sans-{tam}.pf2",
                    f"{NOTO}/NotoSans-Regular.ttf"], check=True)
subprocess.run(["grub-mkfont", "-s", "16", "-o", f"{SAIDA}/alpendre-comum/dejavu-sans-mono-16.pf2", MONO], check=True)
print(SAIDA)
