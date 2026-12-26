"""Lições em sequência e geração dos textos de cada uma (adaptados ao layout)."""

from dataclasses import dataclass
from functools import lru_cache

from .teclado import ABNT2, adaptar, digitavel, passos
from .textos import FRASES, FRASES_ACENTOS, FRASES_CURTAS, FRASES_NUMEROS, FRASES_SIMPLES, PALAVRAS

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


def _cabem(lista, permitidas, l):
    """Frases da lista que só usam letras permitidas (já adaptadas ao layout)."""
    v = []
    for f in lista:
        a = adaptar(l, f)
        if a and all(c == " " or c.lower() in permitidas or c.isdigit() for c in a) and a not in v:
            v.append(a)
    return v


def _sortear(lista, r, tamanho, inicio=0):
    """Frases sorteadas sem repetir (repete só quando acabam), até somar `tamanho` caracteres."""
    v, usadas = [], set()
    total = inicio
    while total < tamanho and lista:
        if len(usadas) == len(lista):
            usadas.clear()
        k = r.ate(len(lista))
        if k in usadas:
            continue
        usadas.add(k)
        v.append(lista[k])
        total += len(lista[k]) + 1
    return v


def acentos_ate(i):
    """Acentos e ç ensinados até a lição `i`."""
    return "".join(li.novas for li in LICOES[: i + 1] if li.tipo == ACENTOS)


def texto(i, l, semente, tamanho):
    """Texto do exercício da lição `i` (cerca de `tamanho` caracteres)."""
    li = LICOES[i]
    r = Sorteio(semente ^ (i * 7919))
    partes = []
    com_frases = False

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
        # 2) frases com sentido, quando as letras liberadas já dão para escrever algumas
        fs = _cabem(FRASES_CURTAS + FRASES_SIMPLES, lib, l)
        com_frases = len(fs) >= 6
        if com_frases:
            pont = "," in lib
            for k, f in enumerate(_sortear(fs, r, tamanho, total())):
                partes.append(f + (("." if k % 2 else ",") if pont else ""))
        # 3) senão, palavras com as letras liberadas (ou combinações, se ainda houver poucas)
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
        # frases começando com maiúscula e terminando com ponto
        fs = _cabem(FRASES_CURTAS + FRASES_SIMPLES, liberadas(i, l), l)
        partes += [_capitalizar(f) + "." for f in _sortear(fs, r, tamanho)]
    elif li.tipo == ACENTOS:
        # frases com os acentos (ou o ç) desta lição, usando só o que já foi ensinado
        marcas = set(adaptar(l, li.novas))
        perm = set(liberadas(i, l)) | set(acentos_ate(i)) | {"ç"}
        fs = [f for f in _cabem(FRASES_ACENTOS, perm, l) if not marcas or any(c in marcas for c in f)]
        if len(fs) < 4:  # layout sem acentos: as frases viram texto sem acento
            fs = _cabem(FRASES_ACENTOS, perm | set("áéíóúãõâêôàç"), l)
        partes += [_capitalizar(f) + "." for f in _sortear(fs, r, tamanho)]
    elif li.tipo == NUMEROS:
        fs = _cabem(FRASES_NUMEROS, set(liberadas(i, l)) | set(acentos_ate(i)) | set("çà"), l)
        partes += [_capitalizar(f) + "." for f in _sortear(fs, r, tamanho)]
    else:
        return frases(l, semente, tamanho)
    s = " ".join(partes)
    # vírgula e ponto: espalha nas palavras a partir da lição deles
    if li.tipo == TECLAS and "," in liberadas(i, l) and not com_frases:
        palavras = s.split(" ")
        for k in range(3, len(palavras), 4):
            palavras[k] += "," if r.ate(2) == 0 else "."
        s = " ".join(palavras)
    return "".join(c for c in s if digitavel(l, c)).strip()


def frases(l, semente, tamanho, lista=FRASES):
    """Frases sorteadas (testes de velocidade, última lição e corrida)."""
    return " ".join(_sortear([adaptar(l, f) for f in lista], Sorteio(semente), tamanho))


@lru_cache(maxsize=None)
def _vocabulario():
    """Todas as palavras do conteúdo (lista de palavras e palavras das frases), em minúsculas."""
    ws = set(PALAVRAS)
    for lista in (FRASES, FRASES_CURTAS, FRASES_SIMPLES, FRASES_ACENTOS):
        for f in lista:
            for w in f.lower().split():
                w = w.strip(".,;:!?")
                if w.isalpha():
                    ws.add(w)
    return tuple(sorted(ws))


def reforco(teclas, l, semente, tamanho=150):
    """Treino das teclas difíceis (`teclas`, da que mais precisa de treino para a que menos):
    aquecimento com cada tecla e depois palavras que as usam, com as primeiras aparecendo mais.
    Números viram grupos de algarismos; pontuação vai no fim das palavras."""
    alvo = [c for c in dict.fromkeys(adaptar(l, "".join(teclas))) if not c.isspace()]
    if not alvo:
        return frases(l, semente, tamanho)
    r = Sorteio(semente ^ 0x5EED)
    simples = [c for c in alvo if c.isalpha() and len(passos(l, c)) == 1]  # letras sem tecla morta
    base = "asdfjkl"
    digitos = [c for c in alvo if c.isdigit()]
    pont = [c for c in alvo if not c.isalnum()]
    letras = [c for c in alvo if c.isalpha()]
    palavras = {c: [] for c in letras}
    for w in _vocabulario():
        a = adaptar(l, w)
        if a and len(a) == len(w):
            for c in letras:
                if c in a:
                    palavras[c].append(a)
    partes = []

    def total():
        return sum(len(x) + 1 for x in partes)

    # 1) aquecimento: cada tecla três vezes e com as teclas da posição de descanso
    for c in alvo:
        partes.append(c * 3)
    for _ in range(min(4, 2 * len(simples)) if simples else 0):
        c = simples[r.ate(len(simples))]
        partes.append(c + base[r.ate(len(base))] + c)

    # 2) palavras, números e pontuação, sorteando mais vezes as primeiras teclas
    def sortear_tecla(lista):
        return lista[min(r.ate(len(lista)), r.ate(len(lista)))]

    seguidas = 0
    while total() < tamanho:
        c = sortear_tecla(alvo)
        if c.isdigit():  # grupo de algarismos, metade deles a tecla treinada
            partes.append("".join(c if r.ate(2) else str(r.ate(10)) for _ in range(3 + r.ate(3))))
        elif c in palavras and palavras[c]:
            w = palavras[c][r.ate(len(palavras[c]))]
            if pont and r.ate(3) == 0:
                w += pont[r.ate(len(pont))]
            partes.append(w)
        elif c in pont:
            outras = [w for ws in palavras.values() for w in ws] or [x for x in _vocabulario() if adaptar(l, x) == x]
            w = outras[r.ate(len(outras))]
            # hífen entre duas palavras (como em guarda-chuva); o resto no fim da palavra
            partes.append(w + c + outras[r.ate(len(outras))] if c == "-" else w + c)
        else:  # letra sem palavra no conteúdo: combinação com a posição de descanso
            partes.append("".join(c if k % 2 == 0 else base[r.ate(len(base))] for k in range(3 + r.ate(2))))
        seguidas += 1
        if seguidas > 500:
            break
    return "".join(ch for ch in " ".join(partes) if digitavel(l, ch)).strip()
