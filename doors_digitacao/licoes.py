"""Lições em sequência e geração dos textos de cada uma (adaptados ao layout)."""

from dataclasses import dataclass

from .teclado import ABNT2, adaptar, digitavel
from .textos import FRASES, PALAVRAS

TECLAS, MAIUSCULAS, ACENTOS, NUMEROS, FRASES_T = "teclas", "maiusculas", "acentos", "numeros", "frases"


@dataclass(frozen=True)
class Licao:
    titulo: str
    descricao: str
    novas: str  # teclas apresentadas nesta lição (no ABNT2; adaptadas para outros layouts)
    meta_ppm: int  # meta de velocidade (palavras por minuto) para 3 estrelas
    tipo: str
    grupo: str  # parte do curso, para agrupar na tela


LICOES = [
    Licao("F e J", "Os indicadores nas teclas com relevo. É daqui que tudo começa.", "fj", 10, TECLAS, "Fileira do meio"),
    Licao("D e K", "Dedos médios na fileira do meio.", "dk", 10, TECLAS, "Fileira do meio"),
    Licao("S e L", "Agora os anelares.", "sl", 11, TECLAS, "Fileira do meio"),
    Licao("A e Ç", "Os mínimos completam a fileira do meio.", "aç", 11, TECLAS, "Fileira do meio"),
    Licao("G e H", "Os indicadores se esticam para o centro.", "gh", 12, TECLAS, "Fileira do meio"),
    Licao("E e I", "Primeira subida para a fileira de cima.", "ei", 12, TECLAS, "Fileira de cima"),
    Licao("R e U", "Indicadores na fileira de cima.", "ru", 13, TECLAS, "Fileira de cima"),
    Licao("T e O", "Mais duas teclas muito usadas no português.", "to", 13, TECLAS, "Fileira de cima"),
    Licao("Q, W, Y e P", "Completa a fileira de cima.", "qwyp", 14, TECLAS, "Fileira de cima"),
    Licao("C e M", "Descendo para a fileira de baixo.", "cm", 14, TECLAS, "Fileira de baixo"),
    Licao("V e N", "Indicadores na fileira de baixo.", "vn", 15, TECLAS, "Fileira de baixo"),
    Licao("B, X e Z", "As últimas letras.", "bxz", 15, TECLAS, "Fileira de baixo"),
    Licao("Vírgula e ponto", "Pontuação básica com médio e anelar direitos.", ",.", 16, TECLAS, "Fileira de baixo"),
    Licao("Maiúsculas", "Shift com o mínimo da mão oposta à da letra.", "", 16, MAIUSCULAS, "Português de verdade"),
    Licao("Acentos", "Teclas mortas: primeiro o acento, depois a letra.", "áéíóúãõâêô", 16, ACENTOS, "Português de verdade"),
    Licao("Ç e -ção", "Palavras com cedilha, tão comuns no português.", "ç", 17, ACENTOS, "Português de verdade"),
    Licao("Números", "A fileira dos números, sem tirar os dedos do lugar.", "0123456789", 14, NUMEROS, "Português de verdade"),
    Licao("Frases", "Textos completos, com tudo o que você aprendeu.", "", 20, FRASES_T, "Português de verdade"),
]

_M64 = (1 << 64) - 1


class Sorteio:
    """Gerador de números pseudoaleatórios simples (determinístico por semente)."""

    def __init__(self, semente):
        self.s = ((semente * 6364136223846793005 + 1442695040888963407) & _M64) | 1

    def proximo(self):
        s = self.s
        s ^= (s << 13) & _M64
        s ^= s >> 7
        s ^= (s << 17) & _M64
        self.s = s
        return s

    def ate(self, n):
        return 0 if n == 0 else self.proximo() % n


def liberadas(i, l):
    """Letras (minúsculas) liberadas até a lição `i`, no layout dado.
    No inglês, o "ç" da 4ª lição vira ";" (a tecla que fica no lugar dele)."""
    v = []
    for li in LICOES[: i + 1]:
        if li.tipo == TECLAS:
            for c in li.novas:
                if c == "ç" and l != ABNT2:
                    c = ";"
                if c not in v:
                    v.append(c)
    return v


def novas(i, l):
    """Teclas novas da lição, já adaptadas ao layout."""
    li = LICOES[i]
    s = "".join(";" if (c == "ç" and li.tipo == TECLAS and l != ABNT2) else c for c in li.novas)
    return adaptar(l, s)


def _palavras_com(permitidas, l):
    v = {adaptar(l, p) for p in PALAVRAS if all(c in permitidas for c in p)}
    v.discard("")
    return sorted(v)


def _capitalizar(p):
    return p[:1].upper() + p[1:]


def texto(i, l, semente, tamanho):
    """Texto do exercício da lição `i` (cerca de `tamanho` caracteres)."""
    li = LICOES[i]
    r = Sorteio(semente ^ (i * 7919))
    partes = []

    def total():
        return sum(len(s) + 1 for s in partes)

    if li.tipo == TECLAS:
        lib = liberadas(i, l)
        nov = list(novas(i, l))
        # 1) treino das teclas novas (ex. "fff jjj fj jf")
        for c in nov:
            partes.append(c * 3)
        for _ in range(4):
            partes.append("".join(nov[r.ate(len(nov))] for _ in range(2 + r.ate(3))))
        # 2) palavras com as letras liberadas (ou combinações, se ainda houver poucas)
        ws = _palavras_com(lib, l)
        while total() < tamanho:
            if len(ws) >= 4 and r.ate(3) > 0:
                partes.append(ws[r.ate(len(ws))])
            else:
                n = 2 + r.ate(4)
                s = ""
                for k in range(n):
                    if k == 0 and r.ate(2) == 0:
                        s += nov[r.ate(len(nov))]
                    else:
                        s += lib[r.ate(len(lib))]
                partes.append(s)
    elif li.tipo == MAIUSCULAS:
        ws = _palavras_com(liberadas(i, l) + ["ç"], l)
        while total() < tamanho:
            w = ws[r.ate(len(ws))]
            partes.append(_capitalizar(w) if r.ate(2) == 0 else w)
    elif li.tipo == ACENTOS:
        marcas = set(li.novas)
        ws = [adaptar(l, p) for p in PALAVRAS if any(c in marcas for c in p)]
        if not ws:
            ws = _palavras_com(liberadas(i, l), l)
        while total() < tamanho:
            partes.append(ws[r.ate(len(ws))])
    elif li.tipo == NUMEROS:
        ws = _palavras_com(liberadas(i, l), l)
        while total() < tamanho:
            if r.ate(2) == 0:
                n = 1 + r.ate(4)
                partes.append("".join(chr(ord("0") + r.ate(10)) for _ in range(n)))
            else:
                partes.append(ws[r.ate(len(ws))])
    else:
        return frases(l, semente, tamanho)
    s = " ".join(partes)
    # vírgula e ponto: espalha nas palavras a partir da lição deles
    if li.tipo == TECLAS and "," in liberadas(i, l):
        palavras = s.split(" ")
        for k in range(3, len(palavras), 4):
            palavras[k] += "," if r.ate(2) == 0 else "."
        s = " ".join(palavras)
    return "".join(c for c in s if digitavel(l, c)).strip()


def frases(l, semente, tamanho):
    """Frases sorteadas (testes de velocidade e última lição)."""
    r = Sorteio(semente)
    v, usadas = [], []
    while sum(len(s) + 1 for s in v) < tamanho and len(usadas) < len(FRASES):
        k = r.ate(len(FRASES))
        if k in usadas:
            continue
        usadas.append(k)
        v.append(adaptar(l, FRASES[k]))
    return " ".join(v)
