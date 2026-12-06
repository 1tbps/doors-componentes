"""Sons das teclas, do erro e dos acertos, e música de fundo.

Efeitos (WAV): tocados por pw-play, paplay ou aplay, um processo por som (nenhum
toque se perde digitando rápido). Música (OGG, em loop): QtMultimedia.
Se faltar algo, o programa segue em silêncio. Os arquivos ficam em
/usr/share/doors-digitacao/sons (gerados por sons/gerar-sons.py, domínio público).
"""

import os
import shutil
import subprocess

TECLA, ESPACO, ERRO, PALAVRA, VIDA, CONCLUSAO = "tecla", "espaco", "erro", "palavra", "vida", "conclusao"
CALMA, JOGO = "calma", "jogo"


def _achar_pasta():
    aqui = os.path.dirname(os.path.abspath(__file__))
    candidatas = [
        os.environ.get("DOORS_DIGITACAO_SONS", ""),
        "/usr/share/doors-digitacao/sons",
        os.path.join(aqui, "..", "data", "sons"),  # desenvolvimento
    ]
    for p in candidatas:
        if p and os.path.isfile(os.path.join(p, "tecla1.wav")):
            return os.path.abspath(p)
    return None


def _achar_tocador():
    for nome, args in (("pw-play", []), ("paplay", []), ("aplay", ["-q"])):
        caminho = shutil.which(nome)
        if caminho:
            return [caminho] + args
    return None


class Sons:
    def __init__(self, efeitos_ligados=True, musica_ligada=True):
        self.pasta = _achar_pasta()
        self.tocador = _achar_tocador()
        self.proxima_tecla = 0
        self.efeitos_ligados = efeitos_ligados
        self.musica_ligada = musica_ligada
        self.atual = CALMA
        self.ativo = True
        self.processos = []
        self.musicas = {}

    def ligar_efeitos(self, sim):
        self.efeitos_ligados = sim

    def ligar_musica(self, sim):
        self.musica_ligada = sim
        self._aplicar_musica()

    def tocar(self, efeito):
        if not (self.efeitos_ligados and self.pasta and self.tocador):
            return
        self.processos = [p for p in self.processos if p.poll() is None]
        if len(self.processos) >= 32:
            return
        nome = efeito
        if efeito == TECLA:
            nome = f"tecla{self.proxima_tecla + 1}"
            self.proxima_tecla = (self.proxima_tecla + 1) % 6
        try:
            self.processos.append(subprocess.Popen(
                self.tocador + [os.path.join(self.pasta, nome + ".wav")],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        except OSError:
            pass

    def tecla(self, c, certo):
        self.tocar(ERRO if not certo else ESPACO if c == " " else TECLA)

    def musica(self, m):
        if self.atual != m:
            self.atual = m
            self._aplicar_musica()

    def janela_ativa(self, sim):
        self.ativo = sim
        self._aplicar_musica()

    def _player(self, m):
        if m in self.musicas:
            return self.musicas[m]
        if not self.pasta:
            return None
        try:
            from PyQt6.QtCore import QUrl
            from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer
        except ImportError:
            self.musicas[m] = None
            return None
        saida = QAudioOutput()
        # as duas ficam perto de -30 LUFS: baixinho, mas dá para perceber que tem música
        saida.setVolume(0.30 if m == CALMA else 0.45)
        p = QMediaPlayer()
        p.setAudioOutput(saida)
        p.setLoops(QMediaPlayer.Loops.Infinite)
        p.setSource(QUrl.fromLocalFile(os.path.join(self.pasta, f"musica-{m}.ogg")))
        p._saida = saida  # mantém a saída viva
        self.musicas[m] = p
        return p

    def _aplicar_musica(self):
        tocar = self.musica_ligada and self.ativo
        for m, p in self.musicas.items():
            if p and (m != self.atual or not tocar):
                p.pause()
        if tocar:
            p = self._player(self.atual)
            if p:
                p.play()
