# -*- mode: python ; coding: utf-8 -*-
"""
Receita do PyInstaller (modo --onefile --noconsole).

Objetivo: gerar um .exe o menor possivel sem perder funcionalidade.
As economias vem de tres frentes:

1. `excludes` abaixo: tira do pacote modulos que o programa nunca importa.
   O maior deles e o plugin AVIF do Pillow (~4 MB) que, de quebra, arrasta
   junto o libcrypto/libssl do OpenSSL (~2,5 MB).
2. Midias otimizadas: se existir a pasta `assets/` (gerada por
   tools/optimize_assets.py), ela tem prioridade sobre os arquivos originais.
   O .mp3 de 320 kbps vira 128 kbps (~5 MB a menos) sem diferenca audivel.
3. UPX: testado e **descartado** - o .exe ja e um arquivo comprimido (deflate),
   entao comprimir as DLLs antes do empacotamento da ganho zero (~20,19 MiB
   com e sem UPX) e ainda aumenta a chance de falso-positivo de antivirus.
   Por isso `upx=False`.
"""

import os

# --- midias: usa assets/ quando o build otimizado ja foi gerado ------------
def _pick(name: str) -> str:
    otimizado = os.path.join("assets", name)
    return otimizado if os.path.exists(otimizado) else name


a = Analysis(
    ["hino_player.py"],
    pathex=[],
    binaries=[],
    datas=[
        (_pick("Bandeira_Do_Brasil.gif"), "."),
        (_pick("Hino_Nacional_BR.lrc"), "."),
        (_pick("Hino_Nacional_Brasileiro.mp3"), "."),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # ---- Pillow: plugins que este app nao usa -------------------------
        "PIL._avif",              # ~4,1 MB  (AVIF nao e usado)
        "PIL.AvifImagePlugin",
        "PIL._webp",              # WebP animado nao e usado
        "PIL.WebPImagePlugin",
        "PIL.ImageCms",           # perfis ICC
        "PIL._imagingcms",
        "PIL.ImageQt",
        "PIL.ImageShow",
        # ATENCAO: NAO excluir "PIL._imagingtk". Ele registra o comando Tcl
        # "PyImagingPhoto", usado por ImageTk.PhotoImage.paste() para pintar o
        # quadro no Canvas. Sem ele a janela fica PRETA (so o audio toca) e o
        # --snapshot nao detecta, porque ele nao passa pelo Tk.
        # ---- rede / cripto ------------------------------- -----------------
        "ssl", "_ssl",            # leva junto libssl/libcrypto (~2,5 MB)
        "hashlib", "_hashlib",
        # ---- ferramentas de desenvolvimento -------------------------------
        "unittest", "doctest", "pydoc", "pdb", "lib2to3",
        "distutils", "setuptools", "pkg_resources", "pip",
        # ---- stdlib nao usada por este programa ---------------------------
        "email", "http", "urllib", "xml", "pyexpat", "_elementtree",
        "sqlite3", "_sqlite3",
        "bz2", "_bz2", "lzma", "_lzma",
        "decimal", "_decimal",
        "_zstd", "compression.zstd",
        "multiprocessing", "_multiprocessing",
        "test", "tkinter.test",
    ],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="HinoNacionalBrasileiro",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
