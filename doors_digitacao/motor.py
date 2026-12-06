"""Sessão de digitação: posição, erros, velocidade (PPM) e precisão. Sem interface (testável)."""

import time

CERTO, ERRADO, FIM = "certo", "errado", "fim"


class Sessao:
    def __init__(self, texto, limite=None, relogio=time.monotonic):
        self.alvo = list(texto)
        self.pos = 0
        self.erros = 0
        self.teclas = 0
        self.errou = [False] * len(self.alvo)  # caracteres em que houve erro
        self.inicio = None
        self.fim = None
        self.limite = limite  # segundos (testes de velocidade)
        self.seguir_no_erro = False  # True: o erro fica marcado e o cursor avança
        self.errou_agora = False  # a última tecla foi um erro
        self.relogio = relogio

    def terminou(self):
        return self.fim is not None

    def comecou(self):
        return self.inicio is not None

    def esperado(self):
        return self.alvo[self.pos] if self.pos < len(self.alvo) else None

    def digitar(self, c):
        """Parar no erro: o cursor só avança com o caractere certo. Seguir no erro: o erro
        fica marcado e o cursor avança. Nos dois casos cada erro conta na precisão."""
        if self.terminou():
            return FIM
        agora = self.relogio()
        if self.inicio is None:
            self.inicio = agora
        if self._esgotado(agora):
            self.fim = agora
            return FIM
        self.teclas += 1
        if c == self.esperado():
            self.errou_agora = False
            self.pos += 1
            if self.pos >= len(self.alvo):
                self.fim = agora
                return FIM
            return CERTO
        self.erros += 1
        if self.pos < len(self.errou):
            self.errou[self.pos] = True
        self.errou_agora = True
        if self.seguir_no_erro:
            self.pos += 1
            if self.pos >= len(self.alvo):
                self.fim = agora
                return FIM
        return ERRADO

    def _esgotado(self, agora):
        return self.limite is not None and self.inicio is not None and agora - self.inicio >= self.limite

    def verificar_tempo(self):
        """Chamado pelo relógio da tela. Devolve True se o tempo acabou agora."""
        agora = self.relogio()
        if not self.terminou() and self._esgotado(agora):
            self.fim = agora
            return True
        return False

    def segundos(self):
        if self.inicio is None:
            return 0.0
        f = self.fim if self.fim is not None else self.relogio()
        d = f - self.inicio
        return min(d, self.limite) if self.limite is not None else d

    def ppm(self):
        return calcular_ppm(self.pos, self.segundos())

    def precisao(self):
        return calcular_precisao(self.pos, self.teclas)

    def restante(self):
        if self.limite is None:
            return None
        return max(0.0, self.limite - self.segundos())

    def fracao(self):
        """Quanto do texto (ou do tempo, nos testes) já foi."""
        if self.limite:
            return min(1.0, self.segundos() / self.limite)
        return self.pos / len(self.alvo) if self.alvo else 1.0


def quebrar(alvo, largura):
    """Quebra o texto em linhas de até `largura` caracteres sem cortar palavras: devolve
    (início, fim) de cada linha; o espaço que separa fica no fim da linha."""
    linhas, ini, n = [], 0, len(alvo)
    while ini < n:
        fim = min(ini + largura, n)
        if fim < n:
            for k in range(fim - 1, ini - 1, -1):
                if alvo[k] == " ":
                    fim = k + 1
                    break
        linhas.append((ini, fim))
        ini = fim
    return linhas


def linha_de(linhas, pos):
    """Linha onde está a posição `pos` (a última, se estiver no fim)."""
    for i, (a, b) in enumerate(linhas):
        if a <= pos < b:
            return i
    return max(0, len(linhas) - 1)


def calcular_ppm(certos, segundos):
    return 0.0 if segundos < 1.0 else certos / 5.0 / (segundos / 60.0)


def calcular_precisao(certos, teclas):
    return 100.0 if teclas == 0 else min(100.0, certos * 100.0 / teclas)


def estrelas(ppm, precisao, meta_ppm):
    """Estrelas de uma lição: precisão primeiro, depois a velocidade."""
    if precisao < 90.0:
        return 0
    if precisao >= 97.0 and ppm >= meta_ppm:
        return 3
    if precisao >= 94.0 and ppm >= meta_ppm * 0.7:
        return 2
    return 1
