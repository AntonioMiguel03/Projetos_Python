#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gera a pasta `assets/` com as midias otimizadas para o build do .exe.

O que faz:
  * Hino_Nacional_Brasileiro.mp3  320 kbps -> 128 kbps   (~5 MB a menos)
  * Bandeira_Do_Brasil.gif        regravado com paleta otimizada
  * Hino_Nacional_BR.lrc          apenas copiado

Nada e sobrescrito: os originais ficam intactos e o .spec usa `assets/`
automaticamente quando ela existe. Para voltar ao build "puro", apague a pasta.

Uso:
    python tools/optimize_assets.py            # otimiza tudo que puder
    python tools/optimize_assets.py --mp3-bitrate 96
    python tools/optimize_assets.py --force    # refaz mesmo se ja existir
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

try:
    from PIL import Image, ImageSequence
except ImportError:  # pragma: no cover
    sys.exit("Pillow nao instalado. Rode: pip install -r requirements.txt")

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "assets"

MP3 = "Hino_Nacional_Brasileiro.mp3"
GIF = "Bandeira_Do_Brasil.gif"
LRC = "Hino_Nacional_BR.lrc"


def mb(n: int) -> str:
    return f"{n / 1048576:.2f} MiB"


def achar_ffmpeg() -> str | None:
    """Procura o ffmpeg no PATH e nas pastas padrao do winget."""
    for nome in ("ffmpeg.exe", "ffmpeg"):
        achado = shutil.which(nome)
        if achado:
            return achado

    bases = [
        Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/WinGet/Packages",
        Path(os.environ.get("PROGRAMFILES", "")),
        Path("C:/ffmpeg"),
    ]
    for base in bases:
        if not base.is_dir():
            continue
        for cand in base.rglob("ffmpeg.exe"):
            return str(cand)
    return None


def otimizar_mp3(bitrate: int, force: bool) -> None:
    destino = SAIDA / MP3
    if destino.exists() and not force:
        print(f"  mp3  ja existe ({mb(destino.stat().st_size)}), pulando")
        return

    ffmpeg = achar_ffmpeg()
    origem = RAIZ / MP3
    if not ffmpeg:
        print("  mp3  ffmpeg nao encontrado -> copiando o original")
        shutil.copy2(origem, destino)
        return

    subprocess.run(
        [
            ffmpeg, "-y", "-v", "error",
            "-i", str(origem),
            "-c:a", "libmp3lame", "-b:a", f"{bitrate}k",
            str(destino),
        ],
        check=True,
    )
    print(f"  mp3  {mb(origem.stat().st_size)} -> {mb(destino.stat().st_size)} ({bitrate} kbps)")


def otimizar_gif(colors: int, force: bool) -> None:
    """GIF e um formato ja comprimido (LZW): regravar quase nao ajuda.

    Medido neste projeto (10 quadros 1920x1080):
        original ............ 4,87 MiB
        256 cores + optimize . 4,87 MiB  (empata)
        128 cores + optimize . 4,75 MiB  (-2,5%, com perda de cor)
        64  cores + optimize . 4,25 MiB  (-13%, perda visivel)
    Por isso o padrao e apenas copiar. Use --gif-colors 64 se quiser abrir
    mao da qualidade em troca de ~0,6 MiB.
    """
    destino = SAIDA / GIF
    if destino.exists() and not force:
        print(f"  gif  ja existe ({mb(destino.stat().st_size)}), pulando")
        return

    origem = RAIZ / GIF
    if colors >= 256:
        shutil.copy2(origem, destino)
        print(f"  gif  copiado ({mb(destino.stat().st_size)}) - GIF ja e comprimido")
        return

    im = Image.open(origem)
    quadros, duracoes = [], []
    for frame in ImageSequence.Iterator(im):
        quadros.append(frame.convert("RGB"))
        duracoes.append(frame.info.get("duration", 100))

    paleta = [q.quantize(colors=colors, method=Image.MEDIANCUT) for q in quadros]
    paleta[0].save(
        destino,
        format="GIF",
        save_all=True,
        append_images=paleta[1:],
        duration=duracoes,
        loop=0,
        optimize=True,
        disposal=2,
    )
    print(f"  gif  {mb(origem.stat().st_size)} -> {mb(destino.stat().st_size)} ({colors} cores)")


def copiar_lrc() -> None:
    origem, destino = RAIZ / LRC, SAIDA / LRC
    if origem.exists():
        shutil.copy2(origem, destino)
        print(f"  lrc  copiado ({mb(destino.stat().st_size)})")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mp3-bitrate", type=int, default=128,
                    help="bitrate do mp3 de saida em kbps (padrao: 128)")
    ap.add_argument("--gif-colors", type=int, default=256,
                    help="cores do GIF (256 = copia sem perda; 64 economiza ~0,6 MiB)")
    ap.add_argument("--force", action="store_true",
                    help="refaz os arquivos mesmo que ja existam")
    args = ap.parse_args()

    SAIDA.mkdir(exist_ok=True)
    print(f"Gerando midias otimizadas em {SAIDA}")
    otimizar_mp3(args.mp3_bitrate, args.force)
    otimizar_gif(args.gif_colors, args.force)
    copiar_lrc()

    total = sum(p.stat().st_size for p in SAIDA.iterdir() if p.is_file())
    print(f"\nTotal em assets/: {mb(total)}")
    print("O HinoNacionalBrasileiro.spec usa essa pasta automaticamente.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
