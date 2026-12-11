#!/usr/bin/env python3
"""Converte as músicas de fundo das lições (MP3 da coleção Open Lo-Fi, CC0) para
data/sons/musica-calma-*.ogg: volume nivelado em -19,6 LUFS (o mesmo da musica-calma.ogg;
o programa toca a 30%), pico até -1,5 dBFS, entrada de 2 s e saída de 4 s suaves.

    python3 sons/converter-musicas.py pasta-com-os-mp3

Os MP3 vêm de https://github.com/btahir/open-lofi (espelho com arquivos avulsos:
https://github.com/MdShahnawazSheikh/thaxas-lofi, pasta audio/). Requer ffmpeg (com libvorbis).
"""

import json
import os
import subprocess
import sys

# arquivo de origem -> nome no pacote (data/sons/musica-calma-<nome>.ogg)
MUSICAS = {
    "hour-between-clicks.mp3": "hour-between-clicks",
    "first-coffee-thoughts.mp3": "first-coffee-thoughts",
    "morning-pages.mp3": "morning-pages",
    "graphite-mornings.mp3": "graphite-mornings",
    "chapter-by-lamplight.mp3": "chapter-by-lamplight",
    "dust-on-the-morning-keys.mp3": "dust-on-the-morning-keys",
    "cafe-da-tarde.mp3": "cafe-da-tarde",
}
ALVO = "I=-19.6:TP=-1.5:LRA=11"
ENTRADA, SAIDA = 2.0, 4.0


def duracao(caminho):
    r = subprocess.run(["ffmpeg", "-i", caminho], capture_output=True, text=True)
    for linha in r.stderr.splitlines():
        if "Duration:" in linha:
            h, m, s = linha.split("Duration:")[1].split(",")[0].strip().split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    raise RuntimeError(f"sem duração: {caminho}")


def medir(caminho):
    """1ª passada do loudnorm: as medidas para a 2ª (nivelamento linear, sem compressão)."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", caminho,
                        "-af", f"loudnorm={ALVO}:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True, check=True)
    texto = r.stderr
    return json.loads(texto[texto.rindex("{"): texto.rindex("}") + 1])


def converter(origem, destino):
    m = medir(origem)
    fim = duracao(origem)
    filtro = (f"loudnorm={ALVO}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
              f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
              f"offset={m['target_offset']}:linear=true,"
              f"afade=t=in:d={ENTRADA},afade=t=out:st={fim - SAIDA:.2f}:d={SAIDA},"
              "aresample=44100")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", origem, "-af", filtro,
                    "-map_metadata", "-1", "-c:a", "libvorbis", "-q:a", "3", destino], check=True)


def main():
    pasta = sys.argv[1] if len(sys.argv) > 1 else "."
    saida = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "sons")
    for arquivo, nome in MUSICAS.items():
        destino = os.path.join(saida, f"musica-calma-{nome}.ogg")
        converter(os.path.join(pasta, arquivo), destino)
        print(os.path.normpath(destino))


if __name__ == "__main__":
    main()
