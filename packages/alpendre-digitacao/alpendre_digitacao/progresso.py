"""Progresso do aluno, guardado em ~/.local/share/alpendre-digitacao/progresso (chave=valor).
O formato é o mesmo da versão GTK do Alpendre Debian: o progresso continua de onde parou.
Quem quiser entra com a conta Google (classe Conta) e leva o progresso para outros computadores."""

import base64
import hashlib
import http.client
import http.server
import json
import os
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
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
        s = "# Alpendre Digitação\n"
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

    def juntar(self, outro):
        """Soma a este progresso o que veio de outro computador, ficando com o melhor dos dois.
        Repetir não muda nada. Os pontos ficam por conta da classe Conta (soma por computador), e
        as preferências (layout, sons, dificuldade...) continuam as deste computador."""
        for i, r in enumerate(outro.licoes):
            if (r.estrelas, r.ppm, r.precisao) > self._chave_licao(i):
                while len(self.licoes) <= i:
                    self.licoes.append(Resultado())
                self.licoes[i] = Resultado(r.estrelas, r.ppm, r.precisao)
        for modo in ("chuva", *outro.outros_jogos):
            for i, e in enumerate(outro._lista(modo)):
                if e > 0:
                    self.registrar_fase(i, e, modo)
        for modo in ("chuva", *outro.recordes):
            self.registrar_recorde(modo, outro.recorde(modo))
        for k, e in outro.teclas.items():
            # a medida deste computador vale mais; a do outro só completa o que falta aqui
            if self.teclas.get(k, [0])[0] < min(MINIMO_TECLA, e[0]):
                self.teclas[k] = list(e)
        tenho = Counter((t.data, t.ppm, t.precisao) for t in self.testes)
        for t in outro.testes:
            chave = (t.data, t.ppm, t.precisao)
            if tenho[chave] > 0:
                tenho[chave] -= 1
            else:
                self.testes.append(Teste(*chave))
        self.testes.sort(key=lambda t: t.data.split("/")[::-1])  # dia/mês/ano
        del self.testes[:-30]

    def _chave_licao(self, i):
        r = self.resultado(i)
        return r.estrelas, r.ppm, r.precisao

    @staticmethod
    def arquivo():
        base = os.environ.get("XDG_DATA_HOME") or os.path.join(os.path.expanduser("~"), ".local", "share")
        return os.path.join(base, "alpendre-digitacao", "progresso")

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


# ------------------------------------------------------------------------------- conta Google
# O progresso vai para a pasta reservada do programa no Google Drive da própria pessoa
# (appDataFolder): o Alpendre não tem servidor e não enxerga os outros arquivos do Drive.

PERMISSAO = "https://www.googleapis.com/auth/drive.appdata"
URL_ENTRAR = "https://accounts.google.com/o/oauth2/v2/auth"
URL_TOKEN = "https://oauth2.googleapis.com/token"
URL_DRIVE = "https://www.googleapis.com"
NOME_NUVEM = "progresso"
ESPERA_REDE = 15  # segundos
ESPERA_ENTRAR = 300


class ErroConta(Exception):
    """Falha ao falar com o Google; o texto é mostrado para a pessoa."""


class Desconectada(ErroConta):
    """O Google não aceita mais o acesso guardado: é preciso entrar de novo."""


def _pedir(url, dados=None, cabecalhos=None, metodo=None):
    pedido = urllib.request.Request(url, data=dados, headers=cabecalhos or {}, method=metodo)
    try:
        with urllib.request.urlopen(pedido, timeout=ESPERA_REDE) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        corpo = e.read().decode("utf-8", "replace")
        if "invalid_grant" in corpo or e.code == 401:
            raise Desconectada("O acesso à conta Google venceu. Entre de novo.") from e
        raise ErroConta(f"O Google recusou o pedido (erro {e.code}).") from e
    except (OSError, http.client.HTTPException) as e:
        raise ErroConta("Sem conexão com o Google. O progresso continua salvo neste computador.") from e


class Login:
    """Uma tentativa de entrar: a pessoa autoriza no navegador, e o Google devolve a resposta
    para um endereço que só existe neste computador (127.0.0.1)."""

    def __init__(self, cliente):
        self.cliente = cliente
        self.estado = secrets.token_urlsafe(24)
        self.segredo = secrets.token_urlsafe(48)  # PKCE: só quem começou o login consegue terminar
        self.resposta = None
        self.fim = threading.Event()
        login = self

        class Pagina(http.server.BaseHTTPRequestHandler):
            timeout = 10

            def do_GET(self):
                q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.path).query))
                if q.get("state") != login.estado or not ("code" in q or "error" in q):
                    self.send_error(404)
                    return
                ok = "code" in q
                corpo = ("<!doctype html><html lang='pt-BR'><meta charset='utf-8'><title>Alpendre Digitação</title>"
                         "<body style='font-family:sans-serif;text-align:center;margin-top:20vh'><h1>"
                         + ("Tudo certo!" if ok else "A entrada foi cancelada")
                         + "</h1><p>Pode fechar esta página e voltar ao Alpendre Digitação.</p>").encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(corpo)))
                self.end_headers()
                self.wfile.write(corpo)
                login.resposta = q
                login.fim.set()

            def log_message(self, *a):
                pass

        self.servidor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Pagina)
        self.servidor.daemon_threads = True
        self.volta = f"http://127.0.0.1:{self.servidor.server_port}"
        resumo = base64.urlsafe_b64encode(hashlib.sha256(self.segredo.encode()).digest()).rstrip(b"=").decode()
        self.url = URL_ENTRAR + "?" + urllib.parse.urlencode({
            "client_id": cliente["client_id"], "redirect_uri": self.volta, "response_type": "code",
            "scope": PERMISSAO, "state": self.estado, "code_challenge": resumo, "code_challenge_method": "S256",
            "access_type": "offline", "prompt": "consent", "hl": "pt-BR"})

    def cancelar(self):
        self.fim.set()

    def esperar(self):
        """Espera a pessoa autorizar. Devolve a resposta do Google com os acessos, ou None se cancelou."""
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()
        try:
            chegou = self.fim.wait(ESPERA_ENTRAR)
        finally:
            self.servidor.shutdown()
            self.servidor.server_close()
        if not chegou:
            raise ErroConta("O tempo para entrar acabou. Tente de novo.")
        if not self.resposta or "code" not in self.resposta:
            return None
        t = json.loads(_pedir(URL_TOKEN, urllib.parse.urlencode({
            **self.cliente, "code": self.resposta["code"], "code_verifier": self.segredo,
            "grant_type": "authorization_code", "redirect_uri": self.volta}).encode()))
        if PERMISSAO not in t.get("scope", "").split() or "refresh_token" not in t:
            raise ErroConta("Faltou permitir que o Alpendre Digitação guarde os dados dele no Google Drive. "
                            "Entre de novo e marque essa opção.")
        return t


class Conta:
    """A conta Google ligada a este computador, guardada em ~/.local/share/alpendre-digitacao/conta.

    Cada computador só aumenta a própria parcela de pontos ("maquina"); o total é a soma de todas.
    Assim, sincronizar de novo, ou dois computadores ao mesmo tempo, nunca conta pontos em dobro."""

    def __init__(self):
        self.acesso = ""  # chave que renova a entrada (refresh token)
        self.email = ""
        self.maquina = ""
        self.outros = {}  # computador -> pontos feitos nele
        self._token, self._vence = "", 0.0
        try:
            with open(self.arquivo(), encoding="utf-8") as f:
                d = json.load(f)
            self.acesso, self.email, self.maquina = str(d["acesso"]), str(d["email"]), str(d["maquina"])
            self.outros = {str(k): int(v) for k, v in d["outros"].items()}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
        self.maquina = self.maquina or secrets.token_hex(8)

    @staticmethod
    def arquivo():
        return os.path.join(os.path.dirname(Progresso.arquivo()), "conta")

    @staticmethod
    def cliente():
        """O cadastro do programa no Google (o arquivo JSON baixado do Google Cloud), ou None."""
        config = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
        for f in (os.path.join(config, "alpendre-digitacao", "google.json"),
                  os.path.join(os.path.dirname(__file__), "..", "data", "google.json"),  # do código-fonte
                  "/usr/share/alpendre-digitacao/google.json"):
            try:
                with open(f, encoding="utf-8") as arq:
                    d = json.load(arq)["installed"]
                return {k: d[k] for k in ("client_id", "client_secret") if d.get(k) or k == "client_id"}
            except (OSError, ValueError, KeyError, TypeError):
                pass
        return None

    def salvar(self):
        f = self.arquivo()
        try:
            os.makedirs(os.path.dirname(f), exist_ok=True)
            # só o dono pode ler: quem tem a chave de acesso mexe no progresso guardado
            with open(os.open(f + ".novo", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as arq:
                json.dump({"acesso": self.acesso, "email": self.email, "maquina": self.maquina,
                           "outros": self.outros}, arq)
            os.replace(f + ".novo", f)
        except OSError:
            pass

    def ligada(self):
        return bool(self.acesso)

    def entrou(self, t):
        self.acesso = t["refresh_token"]
        self.email = ""
        self._token, self._vence = t["access_token"], time.monotonic() + int(t.get("expires_in", 0)) - 60
        self.salvar()

    def sair(self):
        """Desliga só este computador. O progresso continua aqui e no Drive."""
        self.acesso = self.email = self._token = ""
        self.salvar()

    def usar_token_de(self, copia):
        self._token, self._vence = copia._token, copia._vence

    def meus_pontos(self, progresso):
        return max(0, progresso.pontos - sum(self.outros.values()))

    def para_nuvem(self, progresso):
        pontos = {**self.outros, self.maquina: self.meus_pontos(progresso)}
        return progresso.para_texto() + "".join(f"pontos_de.{k}={v}\n" for k, v in sorted(pontos.items()))

    def receber(self, progresso, texto):
        """Junta ao progresso daqui o texto que veio do Drive."""
        progresso.juntar(Progresso.de_texto(texto))
        meus = self.meus_pontos(progresso)
        for linha in texto.splitlines():
            k, _, v = linha.partition("=")
            if k.startswith("pontos_de."):
                k = k[10:]
                if k == self.maquina:
                    meus = max(meus, _int(v))
                else:
                    self.outros[k] = max(self.outros.get(k, 0), _int(v))
        progresso.pontos = meus + sum(self.outros.values())

    def _drive(self, caminho, dados=None, tipo=None, metodo=None):
        if not self._token or time.monotonic() >= self._vence:
            cliente = self.cliente()
            if not cliente:
                raise ErroConta("Falta o cadastro do Alpendre Digitação no Google neste computador.")
            t = json.loads(_pedir(URL_TOKEN, urllib.parse.urlencode({
                **cliente, "refresh_token": self.acesso, "grant_type": "refresh_token"}).encode()))
            self._token, self._vence = t["access_token"], time.monotonic() + int(t.get("expires_in", 0)) - 60
        cab = {"Authorization": "Bearer " + self._token}
        if tipo:
            cab["Content-Type"] = tipo
        return _pedir(URL_DRIVE + caminho, dados, cab, metodo)

    def trocar(self, texto_daqui):
        """Baixa o que está no Drive, junta com o daqui e envia o resultado. Roda fora da tela e
        não mexe no progresso em uso: devolve os textos baixados, para receber() juntar depois."""
        q = urllib.parse.urlencode({"spaces": "appDataFolder", "q": f"name = '{NOME_NUVEM}' and trashed = false",
                                    "orderBy": "createdTime", "fields": "files(id)"})
        ids = [a["id"] for a in json.loads(self._drive("/drive/v3/files?" + q))["files"]]
        # mais de um só se dois computadores entraram pela primeira vez no mesmo instante
        baixados = [self._drive(f"/drive/v3/files/{i}?alt=media").decode("utf-8", "replace") for i in ids]
        junto = Progresso.de_texto(texto_daqui)
        conta = Conta.__new__(Conta)
        conta.maquina, conta.outros = "", {}
        junto.pontos = 0
        for t in (texto_daqui, *baixados):
            conta.receber(junto, t)
        final = junto.para_texto() + "".join(f"pontos_de.{k}={v}\n" for k, v in sorted(conta.outros.items()))
        if not ids:
            meta = json.dumps({"name": NOME_NUVEM, "parents": ["appDataFolder"]})
            divisa = secrets.token_hex(16)
            corpo = (f"--{divisa}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{meta}\r\n"
                     f"--{divisa}\r\nContent-Type: text/plain; charset=UTF-8\r\n\r\n{final}\r\n--{divisa}--\r\n")
            self._drive("/upload/drive/v3/files?uploadType=multipart", corpo.encode(),
                        f"multipart/related; boundary={divisa}", "POST")
        elif final != baixados[0]:
            self._drive(f"/upload/drive/v3/files/{ids[0]}?uploadType=media", final.encode(),
                        "text/plain; charset=UTF-8", "PATCH")
        email = self.email
        if not email:
            try:
                email = json.loads(self._drive("/drive/v3/about?fields=user(emailAddress)"))["user"]["emailAddress"]
            except (ErroConta, ValueError, KeyError):
                pass  # é só para mostrar na tela
        return baixados, email
