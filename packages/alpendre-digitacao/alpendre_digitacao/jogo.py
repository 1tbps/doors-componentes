"""Jogos de digitação. Só a lógica (testável); o desenho fica em ui/jogo_tela.py.

- Chuva de palavras: as palavras caem; digite antes que cheguem ao chão.
- Fatiar palavras: as palavras são lançadas para o alto; digite para cortá-las no ar.
- Corrida contra o relógio: o atleta corre enquanto você digita; chegue antes do tempo.
"""

from dataclasses import dataclass, replace

from . import teclado, textos
from .licoes import Sorteio, frases

CHUVA, FATIAR, CORRIDA = "chuva", "fatiar", "corrida"

SEM, COM, TANTO = "sem", "com", "tanto"


@dataclass(frozen=True)
class Tipo:
    letras: str = ""  # letras soltas deste conjunto (se vazio, palavras)
    min: int = 2
    max: int = 30
    acentos: str = SEM
    maiusculas: bool = False
    frases: bool = False  # corrida: frases inteiras
    frases_de: str = ""  # corrida: "curtas", "simples" ou "acentos" (frases mais fáceis)


@dataclass(frozen=True)
class Fase:
    nome: str
    descricao: str
    tipo: Tipo
    velocidade: float  # chuva: fração da altura por segundo; fatiar: segundos no ar; corrida: PPM da meta
    intervalo: float  # segundos entre uma palavra e outra (corrida: tamanho do percurso em caracteres)
    max_tela: int
    meta: int  # quantas acertar para passar


FASES = {
    CHUVA: [
        Fase("Aquecimento", "Letras da fileira do meio", Tipo(letras="asdfghjklç"), 0.055, 2.0, 3, 15),
        Fase("Alfabeto", "Todas as letras", Tipo(letras="abcdefghijklmnopqrstuvwxyz"), 0.065, 1.7, 4, 20),
        Fase("Primeiras palavras", "Palavras de 2 a 4 letras", Tipo(min=2, max=4), 0.050, 2.6, 3, 12),
        Fase("Palavras médias", "Palavras de 4 a 6 letras", Tipo(min=4, max=6), 0.050, 2.6, 4, 15),
        Fase("Acelerando", "Mais rápido, de 3 a 6 letras", Tipo(min=3, max=6), 0.070, 2.0, 5, 18),
        Fase("Acentos e ç", "Palavras com acento e cedilha", Tipo(min=2, max=9, acentos=COM), 0.050, 2.8, 4, 15),
        Fase("Palavras longas", "7 letras ou mais", Tipo(min=7, acentos=TANTO), 0.045, 3.2, 4, 12),
        Fase("Maiúsculas", "Começando com maiúscula (Shift)", Tipo(min=3, max=8, acentos=TANTO, maiusculas=True), 0.055, 2.5, 4, 15),
        Fase("Tempestade", "Muitas palavras ao mesmo tempo", Tipo(min=3, max=8, acentos=TANTO), 0.075, 1.4, 7, 25),
        Fase("Mestre", "Tudo junto, bem rápido", Tipo(min=3, acentos=TANTO, maiusculas=True), 0.090, 1.5, 7, 30),
    ],
    FATIAR: [
        Fase("Primeiro corte", "Letras soltas, bem devagar", Tipo(letras="asdfghjklç"), 5.0, 1.9, 3, 15),
        Fase("Palavrinhas", "Palavras de 2 a 4 letras", Tipo(min=2, max=4), 5.2, 2.3, 3, 12),
        Fase("Pomar", "Palavras de 4 a 6 letras", Tipo(min=4, max=6), 5.0, 2.2, 4, 15),
        Fase("Acentos no ar", "Palavras com acento e ç", Tipo(min=2, max=9, acentos=COM), 5.2, 2.4, 4, 15),
        Fase("Combo", "Várias de uma vez", Tipo(min=3, max=7, acentos=TANTO), 4.4, 1.5, 6, 22),
        Fase("Mestre da lâmina", "Rápidas, longas e com maiúscula", Tipo(min=3, acentos=TANTO, maiusculas=True), 4.0, 1.4, 6, 28),
    ],
    CORRIDA: [
        Fase("Trilha do parque", "Frases curtas", Tipo(min=2, max=6, frases_de="curtas"), 10, 110, 1, 0),
        Fase("Beira-rio", "Frases simples", Tipo(min=2, max=10, frases_de="simples"), 14, 150, 1, 0),
        Fase("Centro da cidade", "Frases com acentos e ç", Tipo(min=2, max=12, acentos=TANTO, frases_de="acentos"), 16, 170, 1, 0),
        Fase("Subida da serra", "Frases", Tipo(frases=True), 20, 200, 1, 0),
        Fase("Estrada longa", "Frases", Tipo(frases=True), 25, 260, 1, 0),
        Fase("Sprint final", "Frases", Tipo(frases=True), 32, 320, 1, 0),
    ],
}

NOMES_MODOS = {CHUVA: "Chuva de palavras", FATIAR: "Fatiar palavras", CORRIDA: "Corrida contra o relógio"}

DESCRICOES_MODOS = {
    CHUVA: "As palavras caem do céu. Digite sempre a mais baixa. As douradas param a queda por uns segundos.",
    FATIAR: "As palavras são lançadas para o alto. Digite para cortá-las antes que caiam de volta.",
    CORRIDA: "O atleta corre enquanto você digita. Chegue à bandeira antes que o relógio zere. "
             "Palavras-brinde valem segundos extras se você digitar sem errar; cada erro custa segundos.",
}

# níveis de dificuldade, escolhidos antes de jogar (valem para todas as fases)
# "Muito fácil" é o ritmo original de cada fase (ex.: corrida da fase 1 a 10 PPM)
MUITO_FACIL, FACIL, NORMAL, DIFICIL, MUITO_DIFICIL = "muito-facil", "facil", "normal", "dificil", "muito-dificil"
DIFICULDADES = (MUITO_FACIL, FACIL, NORMAL, DIFICIL, MUITO_DIFICIL)
NOMES_DIFICULDADES = {MUITO_FACIL: "Muito fácil", FACIL: "Fácil", NORMAL: "Normal", DIFICIL: "Difícil",
                      MUITO_DIFICIL: "Muito difícil"}


@dataclass(frozen=True)
class Ajuste:
    rapidez: float  # multiplica a velocidade das palavras (chuva/fatiar)
    ppm: float  # multiplica o PPM da meta (corrida)
    espaco: float  # multiplica o intervalo entre palavras
    a_mais: int  # palavras a mais (ou a menos) na tela ao mesmo tempo
    folga: float  # corrida: tempo além do ritmo da meta


AJUSTES = {
    MUITO_FACIL: Ajuste(1.0, 1.0, 1.0, 0, 1.25),
    FACIL: Ajuste(1.15, 1.25, 0.9, 0, 1.2),
    NORMAL: Ajuste(1.3, 1.5, 0.8, 1, 1.15),
    DIFICIL: Ajuste(1.5, 1.8, 0.7, 1, 1.1),
    MUITO_DIFICIL: Ajuste(1.75, 2.2, 0.6, 2, 1.05),
}


# corrida: segundos perdidos a cada erro (em qualquer dificuldade)
MULTA_ERRO = 5
# chuva: mínimo de palavras entre um bônus e o seguinte
ENTRE_BONUS = 5
# chuva: o bônus é sorteado entre as palavras mais difíceis: até 20, ou o quarto de cima se forem poucas
DIFICEIS = 20


def ajuste(dificuldade):
    return AJUSTES.get(dificuldade, AJUSTES[NORMAL])


def meta_corrida(fase, dificuldade=NORMAL):
    """PPM da meta de uma fase da corrida no nível escolhido."""
    return max(5, round(FASES[CORRIDA][fase].velocidade * ajuste(dificuldade).ppm))


# eventos (para tocar o som certo)
TECLA, ESPACO, ERRO, PALAVRA, VIDA, VENCEU, PERDEU, BRINDE = (
    "tecla", "espaco", "erro", "palavra", "vida", "venceu", "perdeu", "brinde")
# estados
ABERTURA_E, JOGANDO, VENCEU_E, PERDEU_E = "abertura", "jogando", "venceu", "perdeu"

ABERTURA = 1.8
SEM_FIM_TIPO = Tipo(min=3, acentos=TANTO)


def _maiuscula(p):
    return p[:1].upper() + p[1:]


def banco(tipo, l):
    """Palavras (ou letras) do tipo, já adaptadas ao layout."""
    if tipo.letras:
        v = [c for c in tipo.letras if teclado.digitavel(l, c)]
        if len(v) < 5:
            v = list("asdfjkl")
        return v
    v = []
    for k, p in enumerate(textos.PALAVRAS):
        n = len(p)
        if n < tipo.min or n > tipo.max:
            continue
        ac = any(ord(c) > 127 for c in p)
        if (tipo.acentos == SEM and ac) or (tipo.acentos == COM and not ac):
            continue
        # com maiúsculas, mais ou menos metade com maiúscula
        if tipo.maiusculas and k % 2 == 0:
            p = _maiuscula(p)
        a = teclado.adaptar(l, p)
        if a and a not in v:
            v.append(a)
    return v or ["casa"]


def esforco(p, l):
    """Teclas apertadas para digitar `p`: conta também as dos acentos e o Shift."""
    return sum(1 + passo.shift for c in p for passo in teclado.passos(l, c))


def banco_bonus(tipo, l):
    """Palavras do bônus: as que dão mais trabalho entre as da fase e as um pouco mais
    compridas (sem acento nem maiúscula se a fase não tem). Letras soltas não têm bônus."""
    if tipo.letras:
        return []
    v = banco(replace(tipo, max=tipo.max + 2), l)
    return sorted(v, key=lambda p: -esforco(p, l))[:min(DIFICEIS, max(1, len(v) // 4))]


@dataclass
class Voando:
    """Uma palavra na tela (caindo ou lançada)."""
    id: int
    texto: str
    x: float  # 0..1
    y: float  # 0..1 (1 = chão)
    vx: float = 0.0
    vy: float = 0.0
    tremor: float = 0.0  # treme depois de um erro (1 -> 0)
    surgir: float = 0.0  # anima a entrada (0 -> 1)
    giro: float = 0.0  # inclinação (fatiar)
    bonus: int = 0  # chuva: segundos de queda parada para quem digitar sem errar (0 = palavra comum)


@dataclass
class Particula:
    c: str
    x: float
    y: float
    vx: float
    vy: float
    giro: float
    vida: float = 1.0  # 1 -> 0
    lado: int = 0  # fatiar: -1 metade de cima, 1 metade de baixo, 0 letra inteira


@dataclass
class Flutuante:
    texto: str
    x: float
    y: float
    vida: float = 1.0


@dataclass
class Corte:
    """Traço da lâmina ao cortar uma palavra (fatiar)."""
    x: float
    y: float
    angulo: float
    largura: float
    vida: float = 1.0


class _Base:
    modo = CHUVA

    def __init__(self, fase, l, semente, dificuldade=NORMAL):
        self.fase = fase  # None = modo sem fim
        self.dificuldade = dificuldade if dificuldade in AJUSTES else NORMAL
        self.ajuste = ajuste(dificuldade)
        self.estado = ABERTURA_E
        self.pontos = 0
        self.vidas = 3
        self.feitas = 0
        self.sequencia = 0
        self.tempo = 0.0
        self.pop = 0.0
        self.flash_erro = 0.0
        self.flash_chao = 0.0
        self.particulas = []
        self.flutuantes = []
        self.sorteio = Sorteio(semente)

    def info(self):
        return FASES[self.modo][self.fase] if self.fase is not None else None

    def ativa(self):
        return self.estado in (ABERTURA_E, JOGANDO)

    def meta(self):
        return self.info().meta if self.fase is not None else None

    def nivel(self):
        return 1 if self.fase is not None else 1 + self.pontos // 300

    def estrelas(self):
        return min(self.vidas, 3) if self.estado == VENCEU_E else 0

    def aleatorio(self):
        return self.sorteio.ate(10_000) / 10_000.0

    def _animar(self, dt, gravidade=1.6):
        self.pop = max(0.0, self.pop - dt * 6.0)
        self.flash_erro = max(0.0, self.flash_erro - dt * 4.0)
        self.flash_chao = max(0.0, self.flash_chao - dt * 2.5)
        for p in self.particulas:
            p.x += p.vx * dt * 0.35
            p.y += p.vy * dt
            p.vy += gravidade * dt
            p.vida -= dt * 1.2
        self.particulas = [p for p in self.particulas if p.vida > 0]
        for f in self.flutuantes:
            f.y -= dt * 0.15
            f.vida -= dt * 1.1
        self.flutuantes = [f for f in self.flutuantes if f.vida > 0]

    def _abrir(self, dt):
        """Conta o tempo da abertura. Devolve True se já pode jogar."""
        if not self.ativa():
            return False
        self.tempo += dt
        if self.estado == ABERTURA_E:
            if self.tempo >= ABERTURA:
                self.estado = JOGANDO
            else:
                return False
        return True


class Chuva(_Base):
    """Chuva de palavras: fases com dificuldade crescente e modo sem fim."""
    modo = CHUVA
    em_ordem = True  # só vale a palavra mais baixa; depois dela, a de cima

    def __init__(self, fase, l, semente, dificuldade=NORMAL):
        super().__init__(fase, l, semente, dificuldade)
        self.palavras = []
        self.alvo = None  # id da palavra sendo digitada
        self.digitados = 0
        self.prox = ABERTURA
        self.contador = 0
        self.parado = 0.0  # segundos que faltam de queda parada (bônus)
        self.parado_total = 0.0  # duração da parada atual (para a barra na tela)
        self.ultimo_bonus = 0  # id da última palavra bônus
        tipo = self.info().tipo if fase is not None else SEM_FIM_TIPO
        self.banco = banco(tipo, l)
        self.banco_bonus = banco_bonus(tipo, l)

    def parametros(self):
        a = self.ajuste
        if self.fase is not None:
            f = self.info()
            vel, intervalo, max_tela = f.velocidade, f.intervalo, f.max_tela
        else:
            n = self.nivel()
            vel, intervalo, max_tela = min(0.045 + 0.008 * n, 0.13), max(2.6 / (1.0 + 0.18 * n), 0.8), min(3 + n, 8)
        return vel * a.rapidez, intervalo * a.espaco, max(2, max_tela + a.a_mais)

    def palavra_alvo(self):
        return next((p for p in self.palavras if p.id == self.alvo), None)

    def _escolher(self, banco=None):
        banco = banco or self.banco
        # evita repetir a primeira letra de quem já está na tela (fica claro qual palavra você começou)
        escolha = self.sorteio.ate(len(banco))
        for _ in range(12):
            c0 = banco[escolha][0]
            if not any(p.texto[0] == c0 for p in self.palavras):
                break
            escolha = self.sorteio.ate(len(banco))
        return banco[escolha]

    def soltar(self):
        x = self.aleatorio()
        for _ in range(8):
            if not any(abs(p.x - x) < 0.18 and p.y < 0.25 for p in self.palavras):
                break
            x = self.aleatorio()
        self.contador += 1
        # de vez em quando vem uma palavra bônus, mais difícil que as outras (nunca com a queda
        # parada, para não emendar uma na outra)
        premiada = (self.banco_bonus and self.parado <= 0 and self.contador - self.ultimo_bonus >= ENTRE_BONUS
                    and self.sorteio.ate(3) == 0)
        p = Voando(self.contador, self._escolher(self.banco_bonus if premiada else None), x, -0.02)
        if premiada:
            p.bonus = 3 + len(p.texto) // 3  # a mesma conta dos brindes da corrida
            self.ultimo_bonus = self.contador
        self.palavras.append(p)

    def explodir(self, k, pontos):
        p = self.palavras.pop(k)
        n = len(p.texto)
        for i, c in enumerate(p.texto):
            desvio = (i - (n - 1) / 2.0) / max(n, 1)
            r, g = self.aleatorio(), self.aleatorio()
            self.particulas.append(Particula(c, p.x + i * 0.018, p.y, desvio * 2.0 + (r - 0.5) * 0.8,
                                             -0.45 - g * 0.35, (r - 0.5) * 10.0))
        if pontos:
            self.flutuantes.append(Flutuante(f"+{pontos}", p.x, p.y))
        return p

    def _mais_urgente(self, candidatas):
        return max(candidatas, key=lambda p: p.y)

    def _mirar(self):
        """Nos jogos em ordem, a palavra da vez é sempre a mais baixa."""
        if self.em_ordem and self.palavras and self.palavra_alvo() is None:
            self.alvo, self.digitados = self._mais_urgente(self.palavras).id, 0

    def digitar(self, c):
        if self.estado != JOGANDO:
            return []
        if c in (" ", "\n", "\r"):
            # espaço larga a palavra atual (para trocar de alvo); em ordem não há o que trocar
            if not self.em_ordem:
                self.alvo, self.digitados = None, 0
            return [ESPACO]
        if self.palavra_alvo() is None:
            candidatas = [p for p in self.palavras if p.texto[0] == c]
            if not candidatas:
                self.flash_erro, self.sequencia = 1.0, 0
                return [ERRO]
            self.alvo, self.digitados = self._mais_urgente(candidatas).id, 0
        k = next(i for i, p in enumerate(self.palavras) if p.id == self.alvo)
        alvo = self.palavras[k]
        if self.digitados >= len(alvo.texto) or alvo.texto[self.digitados] != c:
            alvo.tremor, self.flash_erro, self.sequencia = 1.0, 1.0, 0
            alvo.bonus = 0  # errou no bônus: vira palavra comum
            return [ERRO]
        self.digitados += 1
        self.pop = 1.0
        if self.digitados < len(alvo.texto):
            return [TECLA]
        # palavra completa: pontos por letra, bônus por sequência sem erro
        self.sequencia += 1
        ganho = len(alvo.texto) * 10 + (min(self.sequencia, 10) - 1) * 2
        self.pontos += ganho
        self.feitas += 1
        self.explodir(k, ganho)
        self.alvo, self.digitados = None, 0
        ev = [PALAVRA]
        if alvo.bonus:
            self.parado += alvo.bonus
            self.parado_total = self.parado
            ev = [BRINDE]
        if self.meta() is not None and self.feitas >= self.meta():
            self.estado = VENCEU_E
            while self.palavras:  # as que sobraram explodem também, de festa
                self.explodir(0, 0)
            ev.append(VENCEU)
        self._mirar()
        return ev

    def passo(self, dt):
        ev = []
        self._animar(dt)
        if not self._abrir(dt):
            return ev
        vel, intervalo, max_tela = self.parametros()
        if self.parado > 0:  # bônus: nada cai nem aparece palavra nova, a não ser que a tela esvazie
            self.parado = max(0.0, self.parado - dt)
            self.prox += dt
            vel = 0.0
        if (self.tempo >= self.prox and len(self.palavras) < max_tela) or not self.palavras:
            self.soltar()
            self.prox = self.tempo + intervalo
        for p in self.palavras:
            p.y += vel * dt
            p.tremor = max(0.0, p.tremor - dt * 3.0)
            p.surgir = min(1.0, p.surgir + dt * 4.0)
        ev += self._perdas(lambda p: p.y >= 1.0)
        self._mirar()
        return ev

    def _perdas(self, caiu):
        antes = len(self.palavras)
        if any(caiu(p) and p.id == self.alvo for p in self.palavras):
            self.alvo, self.digitados = None, 0
        self.palavras = [p for p in self.palavras if not caiu(p)]
        perdidas = antes - len(self.palavras)
        if not perdidas:
            return []
        self.vidas = max(0, self.vidas - perdidas)
        self.flash_chao, self.sequencia = 1.0, 0
        if self.vidas == 0:
            self.estado = PERDEU_E
            return [VIDA, PERDEU]
        return [VIDA]


class Fatiar(Chuva):
    """Fatiar palavras: elas sobem e descem em arco; digite para cortar no ar."""
    modo = FATIAR
    em_ordem = False  # vale qualquer palavra: a primeira letra escolhe qual

    def __init__(self, fase, l, semente, dificuldade=NORMAL):
        super().__init__(fase, l, semente, dificuldade)
        self.cortes = []

    def parametros(self):
        a = self.ajuste
        if self.fase is not None:
            f = self.info()
            no_ar, intervalo, max_tela = f.velocidade, f.intervalo, f.max_tela
        else:
            n = self.nivel()
            no_ar, intervalo, max_tela = max(5.2 - 0.25 * n, 3.0), max(2.4 / (1.0 + 0.15 * n), 0.7), min(3 + n, 8)
        # aqui a "velocidade" é o tempo no ar: mais rápido = menos tempo
        return no_ar / a.rapidez, intervalo * a.espaco, max(2, max_tela + a.a_mais)

    def soltar(self):
        no_ar, _, _ = self.parametros()
        # sobe até 15-35% da altura e volta: tempo total = no_ar segundos
        x = 0.12 + 0.76 * self.aleatorio()
        for _ in range(8):
            if not any(abs(p.x - x) < 0.16 and p.y > 0.6 for p in self.palavras):
                break
            x = 0.12 + 0.76 * self.aleatorio()
        topo = 0.15 + 0.2 * self.aleatorio()
        subida = 1.05 - topo
        t = no_ar / 2.0
        g = 2 * subida / (t * t)
        vy = -g * t
        alvo_x = 0.2 + 0.6 * self.aleatorio()
        vx = (alvo_x - x) / no_ar
        self.contador += 1
        p = Voando(self.contador, self._escolher(), x, 1.05, vx, vy, giro=(self.aleatorio() - 0.5) * 0.5)
        p.g = g
        self.palavras.append(p)

    def _mais_urgente(self, candidatas):
        # a que está mais perto de cair de volta: descendo e mais baixa
        return max(candidatas, key=lambda p: (p.vy > 0, p.y))

    def explodir(self, k, pontos):
        p = self.palavras.pop(k)
        n = len(p.texto)
        if pontos:
            # metades da palavra voam para lados opostos
            ang = -0.35 + 0.7 * self.aleatorio()
            self.cortes.append(Corte(p.x, p.y, ang, 0.06 + 0.022 * n))
            for lado in (-1, 1):
                self.particulas.append(Particula(p.texto, p.x, p.y, -lado * (0.5 + self.aleatorio() * 0.4),
                                                 p.vy * 0.3 - 0.25 + 0.15 * lado, lado * (1.5 + self.aleatorio()), 1.0, lado))
            self.flutuantes.append(Flutuante(f"+{pontos}", p.x, p.y))
        else:
            for i, c in enumerate(p.texto):
                r = self.aleatorio()
                self.particulas.append(Particula(c, p.x + i * 0.018, p.y, (r - 0.5) * 1.5, -0.5 - r * 0.3, (r - 0.5) * 8))
        return p

    def passo(self, dt):
        self._animar(dt, gravidade=1.1)
        for c in self.cortes:
            c.vida -= dt * 2.5
        self.cortes = [c for c in self.cortes if c.vida > 0]
        if not self._abrir(dt):
            return []
        _, intervalo, max_tela = self.parametros()
        if (self.tempo >= self.prox and len(self.palavras) < max_tela) or not self.palavras:
            self.soltar()
            # às vezes duas de uma vez (combo)
            if self.fase is None or self.info().max_tela >= 5:
                if self.aleatorio() < 0.3 and len(self.palavras) < max_tela:
                    self.soltar()
            self.prox = self.tempo + intervalo
        for p in self.palavras:
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.vy += p.g * dt
            p.tremor = max(0.0, p.tremor - dt * 3.0)
            p.surgir = min(1.0, p.surgir + dt * 4.0)
        return self._perdas(lambda p: p.vy > 0 and p.y > 1.08)


class Corrida(_Base):
    """Corrida contra o relógio: cada caractere certo faz o atleta correr; chegue antes do tempo.
    O fantasma mostra o ritmo da meta."""
    modo = CORRIDA

    def __init__(self, fase, l, semente, dificuldade=NORMAL):
        super().__init__(fase, l, semente, dificuldade)
        sem_fim = fase is None
        if fase is None:
            fase = 0
            self.fase = 0
        f = self.info()
        # sempre frases com sentido: curtas e sem acento nas primeiras fases, completas depois
        lista = {"curtas": textos.FRASES_CURTAS, "simples": textos.FRASES_SIMPLES,
                 "acentos": textos.FRASES_ACENTOS}.get(f.tipo.frases_de, textos.FRASES)
        if lista is not textos.FRASES:  # começa com maiúscula e termina com ponto, para separar as frases
            lista = [_maiuscula(x) + "." for x in lista]
        texto = frases(l, semente, int(f.intervalo), lista)
        # brindes de tempo: as palavras mais longas do percurso; quem digitar sem errar ganha segundos
        palavras, k = [], 0
        for w in texto.split(" "):
            nucleo = w.rstrip(".,:;!?")
            palavras.append((k, k + len(nucleo)))
            k += len(w) + 1
        candidatas = [i for i in range(2, len(palavras)) if palavras[i][1] - palavras[i][0] >= 5]
        candidatas.sort(key=lambda i: palavras[i][0] - palavras[i][1])
        escolhidas = []
        for i in candidatas[:8]:
            if all(abs(i - j) > 3 for j in escolhidas) and len(escolhidas) < 2 + self.sorteio.ate(2):
                escolhidas.append(i)
        # brindes: [início, fim, segundos, estado] (estado: None, True, False)
        self.brindes = []
        for i in sorted(escolhidas):
            a, b = palavras[i]
            self.brindes.append([a, b, 3 + (b - a) // 3, None])
        self.texto = texto
        self.pos = 0
        self.erros = 0
        self.teclas = 0
        self.meta_ppm = meta_corrida(self.fase, self.dificuldade)
        # tempo para chegar: no ritmo da meta, com folga (de 25% no muito fácil a 5% no muito difícil)
        self.limite = len(texto) / (self.meta_ppm * 5 / 60) * self.ajuste.folga
        self.bonus = 0.0  # segundos ganhos nos brindes
        self.multa = 0.0  # segundos perdidos nos erros
        self.corrido = 0.0  # tempo de corrida (sem a abertura)
        self.mostrado = 0.0  # posição desenhada (anda suave atrás de pos)
        self.tropeco = 0.0
        self.passada = 0.0  # fase da animação das pernas
        # cenário da pista: um por fase (parque, rio, cidade, serra, estrada, estádio); no sem fim, sorteado
        self.cenario = self.sorteio.ate(len(FASES[CORRIDA])) if sem_fim else fase

    def meta(self):
        return None

    def progresso(self):
        return self.pos / len(self.texto) if self.texto else 1.0

    def fantasma(self):
        """Onde estaria quem digita exatamente na meta."""
        return min(1.0, self.corrido / (self.limite / self.ajuste.folga))

    def restante(self):
        return max(0.0, self.limite + self.bonus - self.multa - self.corrido)

    def brinde_em(self, pos):
        return next((b for b in self.brindes if b[0] <= pos < b[1]), None)

    def ppm(self):
        return 0.0 if self.corrido < 1 else self.pos / 5 / (self.corrido / 60)

    def precisao(self):
        return 100.0 if self.teclas == 0 else min(100.0, self.pos * 100 / self.teclas)

    def estrelas(self):
        if self.estado != VENCEU_E:
            return 0
        folga = self.restante() / (self.limite + self.bonus)
        return 3 if folga >= 0.2 and self.precisao() >= 95 else 2 if folga >= 0.08 else 1

    def digitar(self, c):
        if self.estado != JOGANDO:
            return []
        self.teclas += 1
        brinde = self.brinde_em(self.pos)
        if c == self.texto[self.pos]:
            self.pos += 1
            self.pop = 1.0
            ev = []
            if brinde and brinde[3] is None and self.pos == brinde[1]:
                brinde[3] = True
                self.bonus += brinde[2]
                self.flutuantes.append(Flutuante(f"+{brinde[2]} s", self.progresso(), 0.5))
                ev.append(BRINDE)
            if self.pos >= len(self.texto):
                self.estado = VENCEU_E
                self.pontos = int(self.pos * 2 + self.restante() * 10)
                return ev + [VENCEU]
            return ev + [ESPACO if c == " " else TECLA]
        if brinde and brinde[3] is None:
            brinde[3] = False  # errou no brinde: perde o bônus
        self.erros += 1
        self.tropeco = 1.0
        self.flash_erro = 1.0
        # cada erro custa MULTA_ERRO segundos; o relógio pode zerar aqui
        self.multa += MULTA_ERRO
        self.flutuantes.append(Flutuante(f"−{MULTA_ERRO} s", self.progresso(), 0.5))
        if self.restante() <= 0:
            self.estado = PERDEU_E
            self.vidas = 0
            return [ERRO, PERDEU]
        return [ERRO]

    def passo(self, dt):
        self._animar(dt)
        self.tropeco = max(0.0, self.tropeco - dt * 2.5)
        alvo = self.progresso()
        self.mostrado += (alvo - self.mostrado) * min(1.0, dt * 6)
        vel = abs(alvo - self.mostrado)
        self.passada += dt * (2 + min(vel * 400, 14)) if self.estado in (JOGANDO, VENCEU_E) else 0
        if not self._abrir(dt):
            return []
        self.corrido += dt
        if self.restante() <= 0:
            self.estado = PERDEU_E
            self.vidas = 0
            return [PERDEU]
        return []
