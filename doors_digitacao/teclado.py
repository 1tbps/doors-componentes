"""Layouts de teclado: posição das teclas, dedo de cada tecla, como digitar cada
caractere (inclusive acentos por teclas mortas) e detecção do layout em uso."""

import os
import subprocess
from dataclasses import dataclass
from functools import lru_cache

ABNT2 = "abnt2"
US_INTL = "us-intl"
US = "us"
TODOS = (ABNT2, US_INTL, US)

NOMES = {
    ABNT2: "Português (Brasil, ABNT2)",
    US_INTL: "Inglês (EUA) internacional, com teclas mortas",
    US: "Inglês (EUA), sem acentos",
}

# Acentos digitados com tecla morta.
AGUDO, GRAVE, TIL, CIRCUNFLEXO, TREMA = "agudo", "grave", "til", "circunflexo", "trema"

# Dedos: 0..3 mão esquerda (mínimo, anelar, médio, indicador), 4..7 mão direita
# (indicador, médio, anelar, mínimo), 8 polegar.
NOMES_DEDOS = [
    "mínimo esquerdo", "anelar esquerdo", "médio esquerdo", "indicador esquerdo",
    "indicador direito", "médio direito", "anelar direito", "mínimo direito", "polegar",
]


@dataclass(frozen=True)
class Tecla:
    normal: str
    shift: str
    dedo: int
    morta_normal: str | None = None
    morta_shift: str | None = None


@dataclass(frozen=True)
class Passo:
    """Um passo para digitar um caractere: tecla (fileira, coluna) com ou sem Shift.
    fileira 4 = barra de espaço."""
    fileira: int
    coluna: int
    shift: bool


ESPACO = Passo(4, 0, False)


def _t(n, s, d):
    return Tecla(n, s, d)


@lru_cache(maxsize=None)
def fileiras(l):
    """Fileiras de teclas (0 = números, 1 = de cima, 2 = do meio, 3 = de baixo)."""
    def numeros(grave_til, trema6):
        if grave_til:
            v = [Tecla("`", "~", 0, GRAVE, TIL)]
        elif l == ABNT2:
            v = [_t("'", '"', 0)]
        else:
            v = [_t("`", "~", 0)]
        pares = "1!2@3#4$5%6^7&8*9(0)-_=+"
        dedos = [0, 1, 2, 3, 3, 4, 4, 5, 6, 7, 7, 7]
        for i in range(12):
            a, b = pares[2 * i], pares[2 * i + 1]
            k = _t(a, b, dedos[i])
            if a == "6":
                if trema6:
                    k = Tecla("6", "¨", dedos[i], None, TREMA)
                elif l == US_INTL:
                    k = Tecla("6", "^", dedos[i], None, CIRCUNFLEXO)
            v.append(k)
        return v

    def letras(s, dedos):
        return [_t(c, c.upper(), d) for c, d in zip(s, dedos)]

    if l == ABNT2:
        cima = letras("qwertyuiop", [0, 1, 2, 3, 3, 4, 4, 5, 6, 7])
        cima += [Tecla("´", "`", 7, AGUDO, GRAVE), _t("[", "{", 7)]
        meio = letras("asdfghjkl", [0, 1, 2, 3, 3, 4, 4, 5, 6])
        meio += [_t("ç", "Ç", 7), Tecla("~", "^", 7, TIL, CIRCUNFLEXO), _t("]", "}", 7)]
        baixo = [_t("\\", "|", 0)] + letras("zxcvbnm", [0, 1, 2, 3, 3, 4, 4])
        baixo += [_t(",", "<", 5), _t(".", ">", 6), _t(";", ":", 7), _t("/", "?", 7)]
        return (tuple(numeros(False, True)), tuple(cima), tuple(meio), tuple(baixo))
    intl = l == US_INTL
    cima = letras("qwertyuiop", [0, 1, 2, 3, 3, 4, 4, 5, 6, 7])
    cima += [_t("[", "{", 7), _t("]", "}", 7), _t("\\", "|", 7)]
    meio = letras("asdfghjkl", [0, 1, 2, 3, 3, 4, 4, 5, 6])
    meio.append(_t(";", ":", 7))
    meio.append(Tecla("'", '"', 7, AGUDO, TREMA) if intl else _t("'", '"', 7))
    baixo = letras("zxcvbnm", [0, 1, 2, 3, 3, 4, 4])
    baixo += [_t(",", "<", 5), _t(".", ">", 6), _t("/", "?", 7)]
    return (tuple(numeros(intl, False)), tuple(cima), tuple(meio), tuple(baixo))


_DECOMPOR = {
    "á": ("a", AGUDO), "é": ("e", AGUDO), "í": ("i", AGUDO), "ó": ("o", AGUDO), "ú": ("u", AGUDO),
    "Á": ("A", AGUDO), "É": ("E", AGUDO), "Í": ("I", AGUDO), "Ó": ("O", AGUDO), "Ú": ("U", AGUDO),
    "à": ("a", GRAVE), "À": ("A", GRAVE),
    "ã": ("a", TIL), "õ": ("o", TIL), "Ã": ("A", TIL), "Õ": ("O", TIL),
    "â": ("a", CIRCUNFLEXO), "ê": ("e", CIRCUNFLEXO), "ô": ("o", CIRCUNFLEXO),
    "Â": ("A", CIRCUNFLEXO), "Ê": ("E", CIRCUNFLEXO), "Ô": ("O", CIRCUNFLEXO),
    "ü": ("u", TREMA), "Ü": ("U", TREMA),
}


def decompor(c):
    """Letra base e acento de um caractere acentuado (á -> (a, agudo))."""
    return _DECOMPOR.get(c)


@lru_cache(maxsize=None)
def passos(l, c):
    """Passos para digitar `c` no layout `l` (vazio = não dá para digitar)."""
    if c == " ":
        return (ESPACO,)
    f = fileiras(l)

    def achar(alvo):
        for fi, linha in enumerate(f):
            for co, k in enumerate(linha):
                if k.normal == alvo and k.morta_normal is None:
                    return Passo(fi, co, False)
                if k.shift == alvo and k.morta_shift is None:
                    return Passo(fi, co, True)
        return None

    def morta_de(ac):
        for fi, linha in enumerate(f):
            for co, k in enumerate(linha):
                if k.morta_normal == ac:
                    return Passo(fi, co, False)
                if k.morta_shift == ac:
                    return Passo(fi, co, True)
        return None

    p = achar(c)
    if p:
        return (p,)
    # ç no internacional: ' (agudo) + c
    if l == US_INTL and c in ("ç", "Ç"):
        m, b = morta_de(AGUDO), achar("c" if c == "ç" else "C")
        if m and b:
            return (m, b)
    d = decompor(c)
    if d:
        m, b = morta_de(d[1]), achar(d[0])
        if m and b:
            return (m, b)
    # o próprio sinal da tecla morta: acento + espaço (ex. ' no internacional, ~ no ABNT2)
    for fi, linha in enumerate(f):
        for co, k in enumerate(linha):
            if k.normal == c and k.morta_normal is not None:
                return (Passo(fi, co, False), ESPACO)
            if k.shift == c and k.morta_shift is not None:
                return (Passo(fi, co, True), ESPACO)
    return ()


def pede_acento(l, c, acento):
    """True se `c` se digita com a tecla morta `acento` seguida de outra tecla."""
    ps = passos(l, c)
    if len(ps) != 2 or ps[0].fileira == 4:
        return False
    k = fileiras(l)[ps[0].fileira][ps[0].coluna]
    return (k.morta_shift if ps[0].shift else k.morta_normal) == acento


def digitavel(l, c):
    return bool(passos(l, c))


def adaptar(l, texto):
    """Texto adaptado ao layout: no inglês sem acentos, tira acentos e troca ç por c."""
    out = []
    for c in texto:
        if not digitavel(l, c):
            if c == "ç":
                c = "c"
            elif c == "Ç":
                c = "C"
            elif decompor(c):
                c = decompor(c)[0]
        if digitavel(l, c):
            out.append(c)
    return "".join(out)


def dedo_de(l, p):
    if p.fileira == 4:
        return 8
    return fileiras(l)[p.fileira][p.coluna].dedo


def nome_passo(l, p):
    if p.fileira == 4:
        return "espaço"
    k = fileiras(l)[p.fileira][p.coluna]
    s = k.shift if p.shift else k.normal
    if p.shift and s.isalpha():
        return f"Shift + {k.normal}"
    if p.shift:
        return f"Shift + tecla {k.normal}"
    return s


def dica(l, c):
    """Explicação curta de como digitar `c` (ex. "´ e depois e", "Shift + a")."""
    ps = passos(l, c)
    if not ps:
        return ""
    if len(ps) == 1:
        return f"{nome_passo(l, ps[0])}  ·  dedo {NOMES_DEDOS[dedo_de(l, ps[0])]}"
    return f"{nome_passo(l, ps[0])} e depois {nome_passo(l, ps[1])}"


# ------------------------------------------------------------------ detecção

def de_xkb(layout, variante):
    layout = layout.split(",")[0].strip()
    variante = variante.split(",")[0].strip()
    if layout == "br":
        return ABNT2
    if layout == "us":
        return US_INTL if "intl" in variante else US
    return None


def de_setxkbmap(saida):
    def campo(nome):
        for linha in saida.splitlines():
            if linha.startswith(nome):
                return linha[len(nome):].lstrip(":").strip()
        return None
    lay = campo("layout")
    if lay is None:
        return None
    return de_xkb(lay, campo("variant") or "")


def de_config(texto, chave_layout, chave_variante):
    """Conteúdo de ~/.config/kxkbrc (KDE) ou /etc/default/keyboard."""
    def valor(k):
        for linha in texto.splitlines():
            if "=" in linha:
                a, b = linha.split("=", 1)
                if a.strip() == k:
                    return b.strip().strip('"')
        return None
    lay = valor(chave_layout)
    if lay is None:
        return None
    return de_xkb(lay, valor(chave_variante) or "")


def detectar():
    """Detecta o layout em uso (KDE, X11 ou configuração do sistema). Padrão: ABNT2.
    Devolve (layout, achou)."""
    home = os.path.expanduser("~")

    def ler(caminho):
        try:
            with open(caminho, encoding="utf-8") as f:
                return f.read()
        except OSError:
            return None

    def kde():
        t = ler(os.path.join(home, ".config", "kxkbrc")) or ler("/etc/xdg/kxkbrc")
        return de_config(t, "LayoutList", "VariantList") if t else None

    def x11():
        try:
            r = subprocess.run(["setxkbmap", "-query"], capture_output=True, text=True, timeout=2)
            return de_setxkbmap(r.stdout) if r.returncode == 0 else None
        except (OSError, subprocess.SubprocessError):
            return None

    def sistema():
        t = ler("/etc/default/keyboard")
        return de_config(t, "XKBLAYOUT", "XKBVARIANT") if t else None

    # no Wayland o setxkbmap mostra o layout do XWayland, que pode não ser o do KDE
    for f in (kde, x11, sistema):
        l = f()
        if l:
            return l, True
    return ABNT2, False
