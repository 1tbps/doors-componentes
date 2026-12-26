#!/usr/bin/env python3
"""Gera os sons do Alpendre Digitação (erro, acertos e músicas de fundo).

Tudo é sintetizado aqui, do zero (sem amostras de terceiros), e liberado em
domínio público (CC0 1.0). Requer python3-numpy e ffmpeg (com libvorbis).

    python3 sons/gerar-sons.py            # grava os .ogg em data/sons/

Efeitos em WAV (curtos, tocam na hora com pw-play/paplay/aplay); músicas em OGG.
O resultado é determinístico (sementes fixas): rodar de novo gera os mesmos sons.
"""

import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

TAXA = 44100
SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "sons")


# ------------------------------------------------------------------ peças básicas

def t_de(dur):
    return np.arange(int(dur * TAXA)) / TAXA


def freq(nota):
    """nota MIDI -> Hz"""
    return 440.0 * 2 ** ((nota - 69) / 12)


def passa_baixa(x, corte):
    """filtro passa-baixa de 1 polo (simples e suficiente aqui)"""
    a = np.exp(-2 * np.pi * corte / TAXA)
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc = (1 - a) * v + a * acc
        y[i] = acc
    return y


def passa_alta(x, corte):
    return x - passa_baixa(x, corte)


def ruido(n, semente):
    return np.random.default_rng(semente).uniform(-1, 1, n)


def env(n, ataque, queda):
    """envelope: ataque linear e queda exponencial (em segundos)"""
    t = np.arange(n) / TAXA
    e = np.exp(-t / max(queda, 1e-4))
    a = int(ataque * TAXA)
    if a > 0:
        e[:a] *= np.linspace(0, 1, a)
    return e


def epiano(nota, dur, vel=1.0, brilho=1.0):
    """piano elétrico por FM: ataque suave e brilho que some com o tempo"""
    t = t_de(dur)
    f = freq(nota)
    indice = 1.6 * brilho * np.exp(-t / 0.35)
    x = np.sin(2 * np.pi * f * t + indice * np.sin(2 * np.pi * f * t))
    x += 0.25 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.3)
    return vel * x * env(len(t), 0.004, dur / 3.5) * np.minimum(1, (dur - t) * 30)


def pad(notas, dur):
    """acorde de fundo: senos levemente desafinados, ataque e saída lentos"""
    t = t_de(dur)
    x = np.zeros_like(t)
    for n in notas:
        f = freq(n)
        for desv, g in ((-0.12, 1.0), (0.12, 1.0), (0.0, 0.5)):
            ff = f * 2 ** (desv / 12)
            x += g * (np.sin(2 * np.pi * ff * t) + 0.18 * np.sin(2 * np.pi * 2 * ff * t))
    lado = min(int(0.6 * TAXA), len(t) // 2)
    e = np.ones_like(t)
    e[:lado] = np.linspace(0, 1, lado)
    e[-lado:] = np.linspace(1, 0, lado)
    return x * e / (len(notas) * 2.5)


def baixo(nota, dur, vel=1.0):
    t = t_de(dur)
    f = freq(nota)
    x = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t) + 0.1 * np.sin(2 * np.pi * 3 * f * t)
    return vel * x * env(len(t), 0.005, dur * 0.8) * np.minimum(1, (dur - t) * 40)


def pulso(nota, dur, vel=1.0):
    """arpejo do jogo: onda quadrada suavizada"""
    t = t_de(dur)
    f = freq(nota)
    x = np.tanh(3 * np.sin(2 * np.pi * f * t)) * 0.6
    return vel * x * env(len(t), 0.002, dur * 0.45)


def bumbo(vel=1.0):
    t = t_de(0.32)
    f = 48 + 110 * np.exp(-t / 0.035)
    fase = 2 * np.pi * np.cumsum(f) / TAXA
    return vel * np.sin(fase) * env(len(t), 0.001, 0.12)


def chimbal(vel=1.0, semente=0):
    n = int(0.06 * TAXA)
    return vel * passa_alta(ruido(n, semente), 6000) * env(n, 0.0005, 0.018)


def caixa(vel=1.0, semente=0):
    n = int(0.2 * TAXA)
    t = np.arange(n) / TAXA
    corpo = np.sin(2 * np.pi * 190 * t) * env(n, 0.001, 0.05)
    esteira = passa_alta(ruido(n, semente), 1800) * env(n, 0.001, 0.07)
    return vel * (0.5 * corpo + 0.6 * esteira)


def colocar(buf, som, inicio, circular=True):
    """mistura `som` em `buf` a partir de `inicio` (dá a volta no fim: loop sem emenda)"""
    i = int(inicio * TAXA)
    n = len(som)
    if circular:
        idx = (np.arange(n) + i) % len(buf)
        np.add.at(buf, idx, som)
    else:
        fim = min(len(buf), i + n)
        buf[i:fim] += som[: fim - i]


def reverb(x, dur=1.6, mistura=0.25, semente=7):
    """reverb por convolução circular com ruído decaindo (o loop continua sem emenda)"""
    n = int(dur * TAXA)
    ir = ruido(n, semente) * np.exp(-np.arange(n) / TAXA / (dur / 5))
    ir = passa_baixa(ir, 5000)
    ir /= np.sqrt(np.sum(ir ** 2))
    tam = len(x)
    irp = np.zeros(tam)
    irp[: min(n, tam)] = ir[: min(n, tam)]
    molhado = np.real(np.fft.ifft(np.fft.fft(x) * np.fft.fft(irp)))
    return (1 - mistura) * x + mistura * molhado * 0.5


def normalizar(x, pico_db):
    return x / np.max(np.abs(x)) * 10 ** (pico_db / 20)


# ------------------------------------------------------------------ efeitos

def alto(x, pico_db=-1.0, drive=2.5):
    """deixa o efeito forte e "presente": saturação suave e pico perto do máximo"""
    x = x / np.max(np.abs(x))
    return normalizar(np.tanh(drive * x), pico_db)


def anel(n, freqs, quedas, amps):
    t = np.arange(n) / TAXA
    x = np.zeros(n)
    for f, q, a in zip(freqs, quedas, amps):
        x += a * np.sin(2 * np.pi * f * t) * np.exp(-t / q)
    return x


def tecla(semente, tom=1.0):
    """tecla de máquina de escrever: a haste bate no rolo ("clac"), o metal
    ressoa e o carro anda um passo ("tic" do escape)"""
    n = int(0.16 * TAXA)
    t = np.arange(n) / TAXA
    x = np.zeros(n)
    # dedo apertando a tecla: estalo leve
    x[: int(0.004 * TAXA)] += 0.35 * passa_alta(ruido(int(0.004 * TAXA), semente), 2500) * env(int(0.004 * TAXA), 0.0002, 0.0012)
    # haste batendo no rolo, ~9 ms depois: o "clac" forte
    i = int((0.008 + 0.002 * tom) * TAXA)
    m = n - i
    golpe = passa_alta(ruido(m, semente + 1), 1200) * env(m, 0.0001, 0.0035)
    corpo = passa_baixa(ruido(m, semente + 2), 1500) * env(m, 0.0003, 0.012)
    batida = np.sin(2 * np.pi * 210 * tom * t[:m]) * env(m, 0.0005, 0.018)
    metal = anel(m, [2380 * tom, 3470 * tom, 4930 * tom, 6260 * tom], [0.030, 0.022, 0.016, 0.010], [0.30, 0.22, 0.15, 0.10])
    x[i:] += 1.0 * golpe + 0.6 * corpo + 0.45 * batida + metal
    # escape do carro, ~55 ms depois
    k = int(0.055 * TAXA)
    m2 = int(0.02 * TAXA)
    x[k : k + m2] += 0.28 * passa_alta(ruido(m2, semente + 3), 3000) * env(m2, 0.0002, 0.002)
    x[k : k + m2] += 0.12 * anel(m2, [5200 * tom], [0.004], [1.0])
    return alto(x, -1.0, 2.2)


def espaco():
    """barra de espaço: batida mais grave e o carro andando, sem a haste"""
    n = int(0.14 * TAXA)
    t = np.arange(n) / TAXA
    x = 0.8 * passa_baixa(ruido(n, 31), 1200) * env(n, 0.0005, 0.016)
    x += 0.7 * np.sin(2 * np.pi * 120 * t) * env(n, 0.001, 0.03)
    x += 0.35 * passa_alta(ruido(n, 32), 2000) * env(n, 0.0002, 0.003)
    k = int(0.04 * TAXA)
    m2 = int(0.02 * TAXA)
    x[k : k + m2] += 0.35 * passa_alta(ruido(m2, 33), 3000) * env(m2, 0.0002, 0.002)
    return alto(x, -1.5, 2.0)


def sino(dur=0.9, f=2150.0):
    """campainha da máquina de escrever (parciais inarmônicos)"""
    n = int(dur * TAXA)
    x = anel(n, [f, f * 2.76, f * 5.40, f * 0.5], [0.45, 0.20, 0.09, 0.30], [1.0, 0.45, 0.2, 0.15])
    x[: int(0.003 * TAXA)] += 0.4 * passa_alta(ruido(int(0.003 * TAXA), 41), 3000)
    return x


def erro():
    """"bup-bup" grave e curto: avisa sem assustar"""
    partes = []
    for nota, dur in ((50, 0.09), (45, 0.16)):
        t = t_de(dur)
        f = freq(nota)
        x = np.tanh(2.2 * np.sin(2 * np.pi * f * t)) + 0.4 * np.sin(2 * np.pi * f * 0.5 * t)
        partes.append(x * env(len(t), 0.003, dur * 0.6) * np.minimum(1, (dur - t) * 60))
        partes.append(np.zeros(int(0.02 * TAXA)))
    return alto(passa_baixa(np.concatenate(partes), 2200), -1.0, 1.5)


def palavra():
    """acerto de palavra no jogo: a campainha da máquina de escrever"""
    return alto(sino(0.8), -1.5, 1.2)


def vida():
    """perdeu uma vida: três notas descendo"""
    x = np.zeros(int(0.7 * TAXA))
    for k, nota in enumerate((67, 63, 60)):
        colocar(x, pulso(nota, 0.25, 1.0), k * 0.12, False)
    return alto(passa_baixa(x, 2500), -1.0, 1.5)


def conclusao():
    """lição/teste/fase concluídos: campainha e o carro voltando (catraca)"""
    x = np.zeros(int(1.4 * TAXA))
    colocar(x, sino(1.2), 0.0, False)
    # catraca do retorno do carro: cliques cada vez mais rápidos
    quando = 0.25
    passo = 0.045
    for k in range(14):
        m = int(0.012 * TAXA)
        clique = passa_alta(ruido(m, 60 + k), 2500) * env(m, 0.0002, 0.0018)
        colocar(x, 0.5 * clique, quando, False)
        quando += passo
        passo *= 0.9
    colocar(x, 0.9 * tecla(70, 0.8), quando + 0.02, False)
    return alto(x, -1.0, 1.3)


# ------------------------------------------------------------------ músicas (loops sem emenda)

def musica_calma():
    """lições e testes: piano elétrico tranquilo, 80 bpm, Fá maior, ~48 s"""
    bpm = 80
    tempo = 60 / bpm
    compasso = 4 * tempo
    # Fmaj7  Dm7  Bbmaj7  C(sus4->C), 2 compassos cada, duas voltas
    acordes = [(53, [65, 69, 72, 76]), (50, [62, 65, 69, 72]), (46, [62, 65, 69, 70]), (48, [60, 65, 67, 72])]
    escala = [65, 67, 69, 72, 74, 77, 79, 81]  # pentatônica de Fá
    total = 16 * compasso
    buf = np.zeros(int(total * TAXA))
    rng = np.random.default_rng(2026)
    for volta in range(2):
        for k, (raiz, notas) in enumerate(acordes):
            ini = (volta * 8 + k * 2) * compasso
            colocar(buf, pad(notas, 2 * compasso + 0.6), ini)
            for c in range(2):
                for b in range(4):
                    colocar(buf, baixo(raiz - 12 + (7 if b == 2 else 0), tempo * 0.9, 0.55), ini + c * compasso + b * tempo)
            # melodia: colcheias com pausas, notas do acorde nos tempos fortes
            for passo in range(16):
                quando = ini + passo * tempo / 2
                if rng.random() < (0.35 if passo % 2 else 0.6):
                    if passo % 4 == 0:
                        nota = int(rng.choice([n + 12 for n in notas if n + 12 <= 84] or notas))
                    else:
                        nota = int(rng.choice(escala)) + 12
                    colocar(buf, epiano(nota, 0.9, 0.45 + 0.2 * rng.random(), 0.7), quando)
    buf = reverb(buf, 2.2, 0.35)
    return normalizar(buf, -6)


def musica_jogo():
    """jogo: mais animada, 124 bpm, Lá menor, ~31 s"""
    bpm = 124
    tempo = 60 / bpm
    compasso = 4 * tempo
    acordes = [(45, [57, 60, 64]), (41, [57, 60, 65]), (48, [55, 60, 64]), (43, [55, 59, 62])]  # Am F C G
    total = 16 * compasso
    buf = np.zeros(int(total * TAXA))
    rng = np.random.default_rng(124)
    for c in range(16):
        raiz, notas = acordes[c % 4]
        ini = c * compasso
        colocar(buf, 0.6 * pad([n + 12 for n in notas], compasso + 0.3), ini)
        for b in range(8):  # baixo em colcheias
            colocar(buf, baixo(raiz - 12 + (12 if b % 4 == 3 else 0), tempo / 2 * 0.85, 0.7), ini + b * tempo / 2)
        arpejo = notas + [notas[0] + 12]
        for s in range(16):  # arpejo em semicolcheias
            nota = arpejo[[0, 1, 2, 3, 2, 1, 2, 3][s % 8]] + 12
            colocar(buf, pulso(nota, tempo / 4 * 1.6, 0.18 if s % 4 else 0.26), ini + s * tempo / 4)
        for b in range(4):  # bateria leve
            colocar(buf, bumbo(0.9), ini + b * tempo)
            colocar(buf, chimbal(0.35, c * 8 + b), ini + b * tempo + tempo / 2)
            if b in (1, 3):
                colocar(buf, caixa(0.45, c * 4 + b), ini + b * tempo)
        if c >= 8:  # segunda metade: melodia curta por cima
            for b in range(4):
                if rng.random() < 0.7:
                    nota = int(rng.choice(notas)) + 24
                    colocar(buf, 0.5 * epiano(nota, tempo * 1.2, 0.8, 0.9), ini + b * tempo)
    buf = reverb(buf, 1.2, 0.18)
    return normalizar(buf, -6)


# ------------------------------------------------------------------ gravação

def gravar_ogg(nome, x, qualidade):
    os.makedirs(SAIDA, exist_ok=True)
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "s.wav")
        with wave.open(wav, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(TAXA)
            w.writeframes(pcm.tobytes())
        destino = os.path.join(SAIDA, nome + ".ogg")
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-i", wav, "-c:a", "libvorbis", "-q:a", str(qualidade),
             "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", destino],
            check=True,
        )
    print(f"{nome}.ogg  {os.path.getsize(destino) // 1024} KB", file=sys.stderr)


def gravar_wav(nome, x):
    os.makedirs(SAIDA, exist_ok=True)
    destino = os.path.join(SAIDA, nome + ".wav")
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(destino, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAXA)
        w.writeframes(pcm.tobytes())
    print(f"{nome}.wav  {os.path.getsize(destino) // 1024} KB", file=sys.stderr)


def main():
    # as teclas e o espaço vêm de uma gravação de máquina de escrever: sons/cortar-teclas.py
    # efeitos com volume perto do das teclas (pico ~0,3)
    gravar_wav("erro", erro() * 0.35)
    gravar_wav("palavra", palavra() * 0.35)
    gravar_wav("vida", vida() * 0.35)
    gravar_wav("conclusao", conclusao() * 0.4)
    # a música das lições agora é "Coffee Ring Notebook" (Open Lo-Fi, CC0): ver data/sons/LEIA-ME
    gravar_ogg("musica-jogo", musica_jogo(), 1)


if __name__ == "__main__":
    main()
