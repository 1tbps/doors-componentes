#!/usr/bin/env python3
"""Corta os toques de tecla de uma gravação de máquina de escrever.

    python3 sons/cortar-teclas.py exemplo.mp3

Grava data/sons/tecla1..N.wav (toques isolados, volume igualado) e
data/sons/espaco.wav (um toque mais grave). Requer numpy e ffmpeg.
"""

import os
import subprocess
import sys
import wave

import numpy as np

TAXA = 44100
SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "sons")
# pico de cada toque (o exemplo original fica por volta de 0,35)
PICO = 0.25
DURACAO = 0.12


def ler(caminho):
    raw = subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-i", caminho, "-ac", "1", "-ar", str(TAXA), "-f", "s16le", "-"],
        check=True, capture_output=True,
    ).stdout
    return np.frombuffer(raw, "<i2") / 32768


def gravar(nome, x):
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    destino = os.path.join(SAIDA, nome + ".wav")
    with wave.open(destino, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAXA)
        w.writeframes(pcm.tobytes())
    print(f"{nome}.wav  pico {np.abs(x).max():.2f}", file=sys.stderr)


def toques(x):
    """ataques isolados: nada forte nos 100 ms antes nem nos 120 ms depois"""
    w = int(0.002 * TAXA)
    env = np.convolve(np.abs(x), np.ones(w) / w, "same")
    lim = 0.12 * np.abs(x).max()
    on = np.where((env[1:] > lim) & (env[:-1] <= lim))[0]
    bons = []
    ultimo = -TAXA
    for s in on:
        if s - ultimo < 0.12 * TAXA:
            ultimo = s
            continue
        a = s - int(0.003 * TAXA)
        b = a + int(DURACAO * TAXA)
        antes = np.abs(x[max(0, a - int(0.1 * TAXA)) : a]).max(initial=0)
        depois = np.abs(x[b : b + int(0.12 * TAXA)]).max(initial=0)
        p = np.abs(x[a:b]).max()
        if a > 0 and b + int(0.12 * TAXA) < len(x) and antes < 0.2 * p and depois < 0.2 * p:
            bons.append(x[a:b].copy())
        ultimo = s
    return bons


def acabamento(seg):
    n = len(seg)
    e = np.ones(n)
    e[: int(0.001 * TAXA)] = np.linspace(0, 1, int(0.001 * TAXA))
    cauda = int(0.04 * TAXA)
    e[-cauda:] = np.linspace(1, 0, cauda) ** 2
    seg = seg * e
    return seg / np.abs(seg).max() * PICO


def main():
    os.makedirs(SAIDA, exist_ok=True)
    x = ler(sys.argv[1])
    bons = toques(x)
    if len(bons) < 4:
        sys.exit("poucos toques isolados no arquivo")
    # os 6 mais "secos" (energia concentrada no começo)
    def secura(s):
        e = s ** 2
        return e[: int(0.03 * TAXA)].sum() / e.sum()
    bons.sort(key=secura, reverse=True)
    escolhidos = bons[:6]
    for k, s in enumerate(escolhidos):
        gravar(f"tecla{k + 1}", acabamento(s))
    # espaço: um toque tocado 25% mais devagar (mais grave)
    s = escolhidos[0]
    t = np.arange(0, len(s) - 1, 0.75)
    grave = np.interp(t, np.arange(len(s)), s)
    gravar("espaco", acabamento(grave) * 0.9)


if __name__ == "__main__":
    main()
