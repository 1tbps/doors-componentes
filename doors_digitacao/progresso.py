"""Progresso do aluno, guardado em ~/.local/share/doors-digitacao/progresso (chave=valor).
O formato é o mesmo da versão GTK do Doors Debian: o progresso continua de onde parou."""

import os
from dataclasses import dataclass, field


@dataclass
class Resultado:
    estrelas: int = 0
    ppm: int = 0
    precisao: int = 0


@dataclass
class TeclaDificil:
    tecla: str
    erro: float  # fração das vezes em que errou (0 a 1)
    demora: float  # tempo médio até acertar, em segundos (0 = sem medida)
    lenta: bool  # bem mais lenta que a média das outras teclas
    peso: float  # quanto precisa de treino (para ordenar)


# Só as tentativas mais recentes contam: passando deste número, os totais da tecla caem pela
# metade (quem melhorou vê a tecla sair da lista).
JANELA_TECLA = 300
MINIMO_TECLA = 20  # vezes que a tecla precisa aparecer para entrar na conta


@dataclass
class Teste:
    data: str
    ppm: int
    precisao: int


def _int(v, padrao=0):
    try:
        return int(v.strip())
    except ValueError:
        return padrao


@dataclass
class Progresso:
    licoes: list = field(default_factory=list)  # melhor resultado de cada lição
    pontos: int = 0
    testes: list = field(default_factory=list)
    recorde_jogo: int = 0
    layout: str = ""  # escolhido à mão ("" = automático)
    texto_modo: str = ""  # "fixa" (linha atual no meio) ou "rolagem"
    erro_modo: str = ""  # "parar" ou "seguir"
    sons_desligados: bool = False
    musica_desligada: bool = False
    dificuldade: str = "normal"  # dos jogos: "muito-facil", "facil", "normal", "dificil" ou "muito-dificil"
    fases: list = field(default_factory=list)  # estrelas de cada fase da chuva de palavras
    outros_jogos: dict = field(default_factory=dict)  # "fatiar"/"corrida" -> estrelas de cada fase
    recordes: dict = field(default_factory=dict)  # recorde do modo sem fim de cada jogo (além da chuva)
    teclas: dict = field(default_factory=dict)  # tecla -> [vezes, erros, milissegundos, vezes com tempo]

    @staticmethod
    def de_texto(t):
        p = Progresso()
        for linha in t.splitlines():
            if "=" not in linha:
                continue
            k, v = linha.split("=", 1)
            nums = []
            for n in v.split(","):
                try:
                    nums.append(int(n.strip()))
                except ValueError:
                    pass
            if k.startswith("fase."):
                i = _int(k[5:], -1)
                if 0 <= i < 100 and len(nums) == 1:
                    while len(p.fases) <= i:
                        p.fases.append(0)
                    p.fases[i] = min(nums[0], 3)
                continue
            jogo, _, num = k.partition(".")
            if jogo in ("fatiar", "corrida") and num.isdigit() and len(nums) == 1:
                lista = p.outros_jogos.setdefault(jogo, [])
                i = int(num)
                if i < 100:
                    while len(lista) <= i:
                        lista.append(0)
                    lista[i] = min(nums[0], 3)
                continue
            if k.startswith("tecla."):
                cod = _int(k[6:], -1)
                if 32 < cod < 0x110000 and len(nums) == 4 and min(nums) >= 0:
                    p.teclas[chr(cod)] = nums
                continue
            if k.startswith("recorde.") and len(nums) == 1:
                p.recordes[k[8:]] = nums[0]
                continue
            if k.startswith("licao."):
                i = _int(k[6:], -1)
                if 0 <= i < 200 and len(nums) == 3:
                    while len(p.licoes) <= i:
                        p.licoes.append(Resultado())
                    p.licoes[i] = Resultado(min(nums[0], 3), nums[1], nums[2])
                continue
            v = v.strip()
            if k == "pontos":
                p.pontos = _int(v)
            elif k == "jogo":
                p.recorde_jogo = _int(v)
            elif k == "layout":
                p.layout = v
            elif k == "texto":
                p.texto_modo = v
            elif k == "erro":
                p.erro_modo = v
            elif k == "sons":
                p.sons_desligados = v == "nao"
            elif k == "musica":
                p.musica_desligada = v == "nao"
            elif k == "dificuldade":
                if v in ("muito-facil", "facil", "normal", "dificil", "muito-dificil"):
                    p.dificuldade = v
            elif k == "teste":
                partes = v.split(",")
                if len(partes) == 3:
                    a, b = _int(partes[1], -1), _int(partes[2], -1)
                    if a >= 0 and b >= 0:
                        p.testes.append(Teste(partes[0].strip(), a, b))
        return p

    def para_texto(self):
        s = "# Doors Digitação\n"
        s += (f"pontos={self.pontos}\njogo={self.recorde_jogo}\nlayout={self.layout}\n"
              f"texto={self.texto_modo}\nerro={self.erro_modo}\n"
              f"sons={'nao' if self.sons_desligados else 'sim'}\n"
              f"musica={'nao' if self.musica_desligada else 'sim'}\n"
              f"dificuldade={self.dificuldade}\n")
        for i, e in enumerate(self.fases):
            if e > 0:
                s += f"fase.{i}={e}\n"
        for jogo, lista in sorted(self.outros_jogos.items()):
            for i, e in enumerate(lista):
                if e > 0:
                    s += f"{jogo}.{i}={e}\n"
        for jogo, r in sorted(self.recordes.items()):
            s += f"recorde.{jogo}={r}\n"
        for i, r in enumerate(self.licoes):
            if r.estrelas > 0 or r.ppm > 0:
                s += f"licao.{i}={r.estrelas},{r.ppm},{r.precisao}\n"
        for k, e in sorted(self.teclas.items()):
            s += f"tecla.{ord(k)}={e[0]},{e[1]},{e[2]},{e[3]}\n"
        for t in self.testes:
            s += f"teste={t.data.replace(',', ' ')},{t.ppm},{t.precisao}\n"
        return s

    def resultado(self, i):
        return self.licoes[i] if i < len(self.licoes) else Resultado()

    def registrar_licao(self, i, r, caracteres):
        """Guarda o resultado se for melhor. Devolve os pontos ganhos."""
        while len(self.licoes) <= i:
            self.licoes.append(Resultado())
        atual = self.licoes[i]
        if (r.estrelas, r.ppm) > (atual.estrelas, atual.ppm):
            self.licoes[i] = r
        ganho = caracteres * (1 + r.estrelas)
        self.pontos += ganho
        return ganho

    def registrar_teste(self, t, caracteres):
        self.testes.append(t)
        if len(self.testes) > 30:
            del self.testes[: len(self.testes) - 30]
        ganho = caracteres * 2
        self.pontos += ganho
        return ganho

    def registrar_reforco(self, caracteres):
        """Treino das teclas difíceis: pontos como num teste. Devolve os pontos ganhos."""
        ganho = caracteres * 2
        self.pontos += ganho
        return ganho

    def registrar_teclas(self, por_tecla):
        """Soma as estatísticas de uma sessão (motor.Sessao.por_tecla)."""
        for k, (vezes, erros, segundos, n) in por_tecla.items():
            e = self.teclas.setdefault(k, [0, 0, 0, 0])
            e[0] += vezes
            e[1] += erros
            e[2] += round(segundos * 1000)
            e[3] += n
            if e[0] > JANELA_TECLA:
                e[:] = [x // 2 for x in e]

    def taxa_erro(self, tecla):
        e = self.teclas.get(tecla)
        return e[1] / e[0] if e and e[0] else 0.0

    def teclas_dificeis(self, n=6):
        """As teclas que mais precisam de treino: as que mais erra e as que demora mais
        para achar (comparadas com as outras teclas da mesma pessoa)."""
        tempos = sorted(e[2] / e[3] for e in self.teclas.values() if e[3] >= 10)
        mediana = tempos[len(tempos) // 2] if len(tempos) >= 5 else 0
        v = []
        for k, (vezes, erros, ms, nt) in self.teclas.items():
            if vezes < MINIMO_TECLA:
                continue
            erro = erros / vezes
            demora = ms / nt / 1000 if nt >= 10 else 0.0
            ritmo = demora * 1000 / mediana if mediana and demora else 1.0
            lenta = ritmo >= 1.4
            peso = erro * 100 + max(0.0, ritmo - 1) * 15
            if erro >= 0.04 or lenta:
                v.append(TeclaDificil(k, erro, demora, lenta, peso))
        v.sort(key=lambda d: (-d.peso, d.tecla))
        return v[:n]

    def liberada(self, i):
        """A primeira sempre; as outras depois de ao menos 1 estrela na anterior."""
        return i == 0 or self.resultado(i - 1).estrelas > 0

    def _lista(self, modo):
        return self.fases if modo == "chuva" else self.outros_jogos.setdefault(modo, [])

    def fase(self, i, modo="chuva"):
        lista = self._lista(modo)
        return lista[i] if i < len(lista) else 0

    def registrar_fase(self, i, estrelas, modo="chuva"):
        lista = self._lista(modo)
        while len(lista) <= i:
            lista.append(0)
        lista[i] = max(lista[i], min(estrelas, 3))

    def fase_liberada(self, i, modo="chuva"):
        return i == 0 or self.fase(i - 1, modo) > 0

    def recorde(self, modo="chuva"):
        return self.recorde_jogo if modo == "chuva" else self.recordes.get(modo, 0)

    def registrar_recorde(self, modo, pontos):
        """Guarda o recorde do modo sem fim. Devolve True se é novo recorde."""
        if pontos <= self.recorde(modo):
            return False
        if modo == "chuva":
            self.recorde_jogo = pontos
        else:
            self.recordes[modo] = pontos
        return True

    def estrelas_total(self):
        return sum(r.estrelas for r in self.licoes)

    def licoes_feitas(self):
        return sum(1 for r in self.licoes if r.estrelas > 0)

    def nivel(self):
        """Nível: cresce cada vez mais devagar (100, 300, 600, 1000... pontos).
        Devolve (nível, pontos no nível, pontos para o próximo)."""
        nivel, base = 1, 0
        while True:
            prox = base + 100 * nivel
            if self.pontos < prox:
                return nivel, self.pontos - base, prox - base
            base = prox
            nivel += 1

    def melhor_ppm_teste(self):
        return max((t.ppm for t in self.testes), default=0)

    @staticmethod
    def arquivo():
        base = os.environ.get("XDG_DATA_HOME") or os.path.join(os.path.expanduser("~"), ".local", "share")
        return os.path.join(base, "doors-digitacao", "progresso")

    @classmethod
    def carregar(cls):
        try:
            with open(cls.arquivo(), encoding="utf-8") as f:
                return cls.de_texto(f.read())
        except OSError:
            return cls()

    def salvar(self):
        f = self.arquivo()
        try:
            os.makedirs(os.path.dirname(f), exist_ok=True)
            with open(f, "w", encoding="utf-8") as arq:
                arq.write(self.para_texto())
        except OSError:
            pass
