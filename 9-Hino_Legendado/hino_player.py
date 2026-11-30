#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hino Nacional Brasileiro - player de GIF com letra sincronizada (.lrc)

- Exibe o GIF em 1920x1080 (letterbox em telas menores/maiores)
- Legenda o GIF usando o arquivo .lrc
- Toca o .mp3 (se existir) mantendo a letra sincronizada pelo relogio do audio

Teclas: ESC sair | ESPACO pausar/continuar | F tela cheia | R reiniciar
"""

from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import os
import re
import sys
import time
import traceback
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageSequence, ImageTk

APP_TITLE = "Hino Nacional Brasileiro"

DEFAULT_GIF = "Bandeira_Do_Brasil.gif"
DEFAULT_LRC = "Hino_Nacional_BR.lrc"
DEFAULT_AUDIO = "Hino_Nacional_Brasileiro.mp3"

AUDIO_EXTS = (".mp3", ".wav", ".ogg", ".m4a", ".wma", ".flac", ".aac")

GOLD = (255, 215, 94)
TEXT_MAIN = (255, 249, 231, 255)
TEXT_SUB = (176, 190, 206, 236)
TEXT_HUD = (255, 255, 255, 155)

FONT_BOLD_FILES = (
    r"C:\Windows\Fonts\segoeuib.ttf",
    r"C:\Windows\Fonts\seguisb.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\calibrib.ttf",
)
FONT_REGULAR_FILES = (
    r"C:\Windows\Fonts\segoeui.ttf",
    r"C:\Windows\Fonts\arial.ttf",
)


# --------------------------------------------------------------------------- #
# Localizacao dos arquivos (funciona no .py e no .exe do PyInstaller)
# --------------------------------------------------------------------------- #
def log_exception() -> None:
    """Escreve o traceback sem quebrar no .exe sem console (stderr = None)."""
    try:
        stream = sys.stderr
        if stream is not None:
            traceback.print_exc(file=stream)
    except Exception:
        pass


def app_dir() -> Path:
    """Pasta do .exe (quando congelado) ou do script."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def bundle_dir() -> Path:
    """Pasta temporaria onde o PyInstaller extrai os arquivos embutidos."""
    return Path(getattr(sys, "_MEIPASS", app_dir()))


def _search_dirs() -> list[Path]:
    seen: list[Path] = []
    for d in (app_dir(), Path.cwd(), bundle_dir()):
        if d not in seen:
            seen.append(d)
    return seen


def find_asset(name: str | None, extensions: tuple[str, ...]) -> Path | None:
    """Acha o arquivo: nome explicito ou o primeiro com a extensao dada."""
    if name:
        p = Path(name).expanduser()
        if p.is_file():
            return p.resolve()
        for base in _search_dirs():
            cand = base / name
            if cand.is_file():
                return cand.resolve()
        return None

    for base in _search_dirs():
        if not base.is_dir():
            continue
        for ext in extensions:
            for cand in sorted(base.glob(f"*{ext}")):
                if cand.is_file() and cand.name.lower() != Path(sys.argv[0]).name.lower():
                    return cand.resolve()
            for cand in sorted(base.glob(f"*{ext.upper()}")):
                if cand.is_file():
                    return cand.resolve()
    return None


# --------------------------------------------------------------------------- #
# Leitura e parser do .lrc
# --------------------------------------------------------------------------- #
def read_text(path: Path) -> str:
    data = path.read_bytes()
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", "replace")


_TIMESTAMP = re.compile(r"\[(\d{1,3}):(\d{1,2}(?:[.,:]\d{1,3})?)\]")
_TAG = re.compile(r"\[([a-zA-Z]+):([^\]]*)\]")
_INLINE_TIME = re.compile(r"<\d{1,3}:\d{1,2}(?:[.,:]\d{1,3})?>")


@dataclass
class Lyric:
    time: float
    text: str


def parse_lrc(path: Path) -> list[Lyric]:
    offset = 0.0
    entries: list[tuple[float, str]] = []

    for raw in read_text(path).splitlines():
        tag = _TAG.search(raw)
        if tag and tag.group(1).strip().lower() == "offset":
            try:
                offset = -float(tag.group(2).strip().replace(",", ".")) / 1000.0
            except ValueError:
                pass

        stamps = list(_TIMESTAMP.finditer(raw))
        if not stamps:
            continue

        body = raw[stamps[-1].end():]
        body = _INLINE_TIME.sub("", body).strip()

        for stamp in stamps:
            minutes = int(stamp.group(1))
            seconds = float(stamp.group(2).replace(":", ".").replace(",", "."))
            entries.append((max(0.0, minutes * 60 + seconds + offset), body))

    entries.sort(key=lambda e: e[0])

    lyrics: list[Lyric] = []
    for moment, text in entries:
        if lyrics and abs(lyrics[-1].time - moment) < 1e-6 and lyrics[-1].text == text:
            continue
        lyrics.append(Lyric(moment, text))
    return lyrics


def lyric_state(
    lyrics: list[Lyric], t: float, hold: float = 10.0
) -> tuple[int, str | None, str | None]:
    """Retorna (indice da linha atual, texto atual, proximo texto).

    `hold` e quanto tempo a ultima linha continua na tela depois do fim da letra.
    """
    idx = -1
    for i, lyric in enumerate(lyrics):
        if lyric.time <= t:
            idx = i
        else:
            break

    if lyrics and t > lyrics[-1].time + hold:
        return idx, None, None

    current = lyrics[idx].text if idx >= 0 else None
    if current is not None and not current.strip():
        current = None

    nxt = None
    j = idx + 1
    while j < len(lyrics):
        if lyrics[j].text.strip():
            nxt = lyrics[j].text
            break
        j += 1
    return idx, current, nxt


# --------------------------------------------------------------------------- #
# Animacao do GIF
# --------------------------------------------------------------------------- #
@dataclass
class AnimFrame:
    image: Image.Image
    duration: float


class Animation:
    def __init__(self, frames: list[AnimFrame]):
        self.frames = frames
        self.total = sum(f.duration for f in frames) or 1.0

    def index_at(self, t: float) -> int:
        pos = t % self.total
        acc = 0.0
        for i, frame in enumerate(self.frames):
            acc += frame.duration
            if pos < acc:
                return i
        return 0

    def __getitem__(self, i: int) -> AnimFrame:
        return self.frames[i % len(self.frames)]


def load_animation(gif_path: Path, size: tuple[int, int], bake) -> Animation:
    frames: list[AnimFrame] = []
    with Image.open(gif_path) as gif:
        default_duration = int(gif.info.get("duration") or 100)
        for page in ImageSequence.Iterator(gif):
            duration = page.info.get("duration") or default_duration or 100
            image = page.convert("RGB")
            if image.size != size:
                image = ImageOps.fit(
                    image, size, method=Image.Resampling.LANCZOS, centering=(0.5, 0.5)
                )
            frames.append(AnimFrame(bake(image), max(20, int(duration)) / 1000.0))
    if not frames:
        raise ValueError(f"Nenhum quadro encontrado no GIF: {gif_path}")
    return Animation(frames)


# --------------------------------------------------------------------------- #
# Audio via MCI (winmm) - toca mp3/wav sem bibliotecas externas
# --------------------------------------------------------------------------- #
class MciAudio:
    def __init__(self, path: Path):
        self.ok = False
        self.length_ms: int | None = None
        self._winmm = None
        self.alias = f"hino{os.getpid()}{int(time.time()) % 100000}"
        self.path = path
        try:
            self._winmm = ctypes.WinDLL("winmm")
            self._winmm.mciSendStringW.argtypes = [
                wt.LPCWSTR, wt.LPWSTR, wt.UINT, wt.HANDLE
            ]
            self._winmm.mciSendStringW.restype = wt.UINT
            self._open()
        except Exception:
            self.ok = False
            self._try_close()

    # -- comandos ----------------------------------------------------------- #
    def _send(self, command: str) -> str:
        buf = ctypes.create_unicode_buffer(512)
        code = self._winmm.mciSendStringW(command, buf, 511, None)
        if code:
            err = ctypes.create_unicode_buffer(512)
            self._winmm.mciGetErrorStringW(code, err, 511)
            raise OSError(f"MCI[{command}]: {err.value}")
        return buf.value

    def _open(self) -> None:
        self._try_close()
        self._send(f'open "{self.path}" type mpegvideo alias {self.alias}')
        self._send(f"set {self.alias} time format milliseconds")
        self.ok = True
        try:
            self.length_ms = int(float(self._send(f"status {self.alias} length")))
        except (OSError, ValueError):
            self.length_ms = None

    def start(self) -> None:
        if not self.ok:
            return
        try:
            self._send(f"play {self.alias}")
        except OSError:
            self.ok = False

    def _try_close(self) -> None:
        if self._winmm is None:
            return
        try:
            self._winmm.mciSendStringW(f"stop {self.alias}", None, 0, None)
            self._winmm.mciSendStringW(f"close {self.alias}", None, 0, None)
        except Exception:
            pass

    # -- API ---------------------------------------------------------------- #
    def position(self) -> float | None:
        if not self.ok:
            return None
        try:
            return float(self._send(f"status {self.alias} position"))
        except (OSError, ValueError):
            return None

    def pause(self) -> None:
        if self.ok:
            try:
                self._send(f"pause {self.alias}")
            except OSError:
                pass

    def resume(self) -> None:
        if self.ok:
            try:
                self._send(f"play {self.alias}")
            except OSError:
                pass

    def restart(self) -> bool:
        if not self.ok:
            return False
        try:
            self._send(f"seek {self.alias} to 0")
            self._send(f"play {self.alias}")
            return True
        except OSError:
            try:
                self._open()
                self._send(f"play {self.alias}")
                return True
            except Exception:
                self.ok = False
                return False

    def close(self) -> None:
        self._try_close()
        self.ok = False


class PlaybackClock:
    """Relogio mestre: usa a posicao do audio quando disponivel."""

    def __init__(self, audio: MciAudio | None):
        self.audio = audio
        self.paused = False
        self._origin = time.perf_counter()
        self._offset = 0.0

    def now(self) -> float:
        if self.audio and self.audio.ok:
            pos = self.audio.position()
            if pos is not None:
                return pos / 1000.0
        if self.paused:
            return self._offset
        return self._offset + (time.perf_counter() - self._origin)

    def pause(self) -> None:
        if self.paused:
            return
        self._offset = self.now()
        self._origin = time.perf_counter()
        self.paused = True
        if self.audio:
            self.audio.pause()

    def resume(self) -> None:
        if not self.paused:
            return
        self._origin = time.perf_counter()
        self.paused = False
        if self.audio:
            self.audio.resume()

    def restart(self) -> None:
        self._offset = 0.0
        self._origin = time.perf_counter()
        if self.audio and self.audio.ok:
            self.audio.restart()
        self.paused = False


# --------------------------------------------------------------------------- #
# Composicao visual (Pillow)
# --------------------------------------------------------------------------- #
class Layout:
    def __init__(self, width: int, height: int):
        self.w = width
        self.h = height
        margin_x = int(width * 0.055)
        self.panel = (
            margin_x,
            int(height * 0.715),
            width - margin_x,
            int(height * 0.952),
        )
        self.panel_radius = int(height * 0.022)
        self.current_y = int(height * 0.807)
        self.next_y = int(height * 0.898)
        self.max_text_w = int(width * 0.86)


class Compositor:
    def __init__(self, size: tuple[int, int]):
        self.size = size
        self.layout = Layout(*size)
        self.bold_path = self._first_existing(FONT_BOLD_FILES)
        self.regular_path = self._first_existing(FONT_REGULAR_FILES)
        self._fonts: dict[tuple[int, bool], ImageFont.FreeTypeFont] = {}
        self.chrome = self._make_chrome()

    @staticmethod
    def _first_existing(paths: tuple[str, ...]) -> str | None:
        for p in paths:
            if os.path.isfile(p):
                return p
        return None

    def font(self, px: int, bold: bool = True) -> ImageFont.FreeTypeFont:
        px = max(8, int(px))
        key = (px, bold)
        cached = self._fonts.get(key)
        if cached is not None:
            return cached
        path = self.bold_path if bold else (self.regular_path or self.bold_path)
        try:
            f = ImageFont.truetype(path, px) if path else ImageFont.load_default(px)
        except Exception:
            f = ImageFont.load_default(px)
        self._fonts[key] = f
        return f

    # -- camada fixa (gradiente, painel, cabecalho) -------------------------- #
    def _make_chrome(self) -> Image.Image:
        w, h = self.size
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)

        top_end = int(h * 0.17)
        for y in range(top_end):
            alpha = int(105 * (1.0 - y / top_end) ** 1.5)
            if alpha:
                d.line([(0, y), (w, y)], fill=(3, 7, 12, alpha))

        grad_start = int(h * 0.56)
        for y in range(grad_start, h):
            norm = (y - grad_start) / max(1, h - grad_start)
            alpha = int(178 * norm ** 1.55)
            if alpha:
                d.line([(0, y), (w, y)], fill=(3, 7, 12, alpha))

        x0, y0, x1, y1 = self.layout.panel
        d.rounded_rectangle(
            [x0, y0, x1, y1],
            radius=self.layout.panel_radius,
            fill=(7, 12, 20, 112),
            outline=(255, 215, 94, 62),
            width=max(1, int(h * 0.0016)),
        )

        title_font = self.font(int(h * 0.0205))
        title = "HINO NACIONAL BRASILEIRO"
        tracking = int(h * 0.0072)
        total = sum(title_font.getlength(ch) + tracking for ch in title) - tracking
        x = (w - total) / 2
        y = int(h * 0.040)
        for ch in title:
            d.text((x, y), ch, font=title_font, fill=(255, 224, 130, 218))
            x += title_font.getlength(ch) + tracking

        line_w = int(w * 0.13)
        line_y = int(h * 0.081)
        d.rectangle(
            [(w - line_w) // 2, line_y, (w + line_w) // 2, line_y + max(1, int(h * 0.0012))],
            fill=(255, 215, 94, 120),
        )
        return layer

    def prepare(self, image: Image.Image) -> Image.Image:
        """Aplica a moldura fixa num quadro do GIF."""
        return Image.alpha_composite(image.convert("RGBA"), self.chrome).convert("RGB")

    # -- texto -------------------------------------------------------------- #
    def _fit(self, text: str, max_px: int, min_px: int) -> ImageFont.FreeTypeFont:
        size = max_px
        limit = self.layout.max_text_w
        font = self.font(size)
        while size > min_px and font.getlength(text) > limit:
            size -= 2
            font = self.font(size)
        return font

    @staticmethod
    def _draw_text(
        draw: ImageDraw.ImageDraw,
        xy: tuple[float, float],
        text: str,
        font,
        fill,
        anchor: str = "mm",
        shadow: bool = True,
    ) -> None:
        x, y = xy
        if shadow:
            off = max(2, int(font.size * 0.06)) if hasattr(font, "size") else 2
            draw.text((x + off, y + off), text, font=font, fill=(0, 0, 0, 165), anchor=anchor)
        draw.text((x, y), text, font=font, fill=fill, anchor=anchor)

    def render(
        self,
        background: Image.Image,
        current: str | None,
        upcoming: str | None,
        hud: str | None = None,
    ) -> Image.Image:
        img = background.copy()
        d = ImageDraw.Draw(img, "RGBA")
        lay = self.layout

        if current:
            font = self._fit(current, int(lay.h * 0.050), int(lay.h * 0.026))
            self._draw_text(d, (lay.w / 2, lay.current_y), current, font, TEXT_MAIN)

        if upcoming:
            font = self._fit(upcoming, int(lay.h * 0.033), int(lay.h * 0.019))
            self._draw_text(d, (lay.w / 2, lay.next_y), upcoming, font, TEXT_SUB)

        if hud:
            font = self.font(int(lay.h * 0.019))
            self._draw_text(
                d,
                (lay.w - int(lay.w * 0.055), int(lay.h * 0.108)),
                hud,
                font,
                TEXT_HUD,
                anchor="rm",
                shadow=False,
            )
        return img


# --------------------------------------------------------------------------- #
# Aplicativo
# --------------------------------------------------------------------------- #
class HinoApp:
    def __init__(self, args: argparse.Namespace):
        self.args = args
        self.closing = False
        self._key = None
        self._photo = None
        self._cursor_job = None

        gif = find_asset(args.gif, (".gif",))
        lrc = find_asset(args.lrc, (".lrc",))
        if gif is None:
            raise FileNotFoundError("Nao encontrei nenhum arquivo .gif nesta pasta.")
        if lrc is None:
            raise FileNotFoundError("Nao encontrei nenhum arquivo .lrc nesta pasta.")
        self.gif_path = gif
        self.lrc_path = lrc
        audio_path = None if args.no_audio else find_asset(args.audio, AUDIO_EXTS)

        self.lyrics = parse_lrc(lrc)

        import tkinter as tk

        self.root = tk.Tk()
        self.root.title(APP_TITLE)
        self.root.configure(bg="black")
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.fullscreen = not args.windowed
        self.screen_w = self.root.winfo_screenwidth()
        self.screen_h = self.root.winfo_screenheight()

        if self.fullscreen:
            self.root.attributes("-fullscreen", True)
            self.root.update_idletasks()
            self.win_w = max(640, self.root.winfo_width())
            self.win_h = max(360, self.root.winfo_height())
        else:
            self.win_w = max(640, min(1920, self.screen_w))
            self.win_h = max(360, min(1080, self.screen_h - 80))
            self._center_window()
            self.root.resizable(False, False)

        self.content = self._content_size(self.win_w, self.win_h)

        self.canvas = tk.Canvas(
            self.root,
            bg="black",
            highlightthickness=0,
            bd=0,
            width=self.win_w,
            height=self.win_h,
        )
        self.canvas.pack(fill="both", expand=True)
        self._loading_id = self.canvas.create_text(
            self.win_w // 2,
            self.win_h // 2,
            text="Carregando...",
            fill="#ffd75e",
            font=("Segoe UI", max(14, int(self.win_h * 0.022))),
        )

        self.compositor = Compositor(self.content)
        self._img_item = None

        self.audio = MciAudio(audio_path) if audio_path else None
        self.clock = PlaybackClock(self.audio)

        if self.audio and self.audio.ok and self.audio.length_ms:
            self.total = self.audio.length_ms / 1000.0
        else:
            last = self.lyrics[-1].time if self.lyrics else 0.0
            self.total = last + 12.0

        self.frames: Animation | None = None
        self.progress_bg = None
        self.progress_fg = None
        self.bar_h = max(4, int(self.content[1] * 0.005))

        self._bind_keys()
        self.root.after(40, self._load_media)
        self.root.after(1200, self._arm_cursor_hide)

    # -- janela ------------------------------------------------------------- #
    def _center_window(self) -> None:
        x = max(0, (self.screen_w - self.win_w) // 2)
        y = max(0, (self.screen_h - self.win_h) // 2 - 20)
        self.root.geometry(f"{self.win_w}x{self.win_h}+{x}+{y}")

    @staticmethod
    def _content_size(win_w: int, win_h: int) -> tuple[int, int]:
        """Conteudo 16:9, no maximo 1920x1080 (o pedido '1080p')."""
        height = min(1080, win_h, int(win_w * 9 / 16))
        height -= height % 2
        width = int(height * 16 / 9)
        width += width % 2
        return max(320, width), max(180, height)

    def _bind_keys(self) -> None:
        self.root.bind("<Escape>", lambda e: self.close())
        self.root.bind("<space>", lambda e: self.toggle_pause())
        self.root.bind("<KeyPress-f>", lambda e: self.toggle_fullscreen())
        self.root.bind("<KeyPress-F>", lambda e: self.toggle_fullscreen())
        self.root.bind("<KeyPress-r>", lambda e: self.restart())
        self.root.bind("<KeyPress-R>", lambda e: self.restart())
        self.root.bind("<Double-Button-1>", lambda e: self.toggle_fullscreen())
        self.canvas.bind("<Motion>", self._on_motion)
        self.canvas.bind("<Button-1>", self._on_motion)
        self.root.bind("<Configure>", self._on_configure)

    # -- midia -------------------------------------------------------------- #
    def _load_media(self) -> None:
        self.frames = load_animation(
            self.gif_path, self.content, self.compositor.prepare
        )
        self.canvas.delete("all")

        self._img_item = self.canvas.create_image(
            self.win_w // 2, self.win_h // 2, anchor="center"
        )

        self.progress_bg = self.canvas.create_rectangle(
            0, 0, 0, 0, fill="#1b2430", outline=""
        )
        self.progress_fg = self.canvas.create_rectangle(
            0, 0, 0, 0, fill="#ffd75e", outline=""
        )
        self._layout_items()
        self.clock.restart()
        self._key = None
        self._tick()

    def _layout_items(self) -> None:
        if self._img_item is None:
            return
        cw, ch = self.content
        self.canvas.coords(self._img_item, self.win_w // 2, self.win_h // 2)
        left = (self.win_w - cw) // 2
        top = (self.win_h - ch) // 2
        bottom = top + ch
        self.canvas.coords(self.progress_bg, left, bottom - self.bar_h, left + cw, bottom)
        self._bar_origin = (left, bottom - self.bar_h, left + cw)
        self._update_progress(self.clock.now())
        self.canvas.tag_raise(self.progress_fg)
        self.canvas.tag_raise(self.progress_bg)
        self.canvas.tag_raise(self.progress_fg)

    def _update_progress(self, t: float) -> None:
        if self._img_item is None or self.progress_fg is None:
            return
        left, top, right = self._bar_origin
        frac = 0.0 if self.total <= 0 else max(0.0, min(1.0, t / self.total))
        x = left + (right - left) * frac
        self.canvas.coords(self.progress_fg, left, top, x, top + self.bar_h)

    # -- loop --------------------------------------------------------------- #
    def _hint(self, t: float) -> str | None:
        if self.clock.paused:
            return "PAUSADO  •  ESPAÇO para continuar"
        if t < 15.0:
            return "ESC sair  •  ESPAÇO pausar  •  F tela cheia"
        return None

    def _tick(self) -> None:
        if self.closing:
            return
        try:
            t = self.clock.now()
            if self.total and t > self.total + 1.5:
                self.clock.restart()
                t = 0.0

            idx, current, upcoming = lyric_state(self.lyrics, t)
            if idx < 0:
                current = "Hino Nacional Brasileiro"
            hint = self._hint(t)
            frame_index = self.frames.index_at(t)

            key = (frame_index, idx, current, upcoming, hint)
            if key != self._key:
                self._key = key
                frame = self.frames[frame_index]
                composed = self.compositor.render(
                    frame.image, current, upcoming, hint
                )
                self._photo = ImageTk.PhotoImage(composed)
                self.canvas.itemconfigure(self._img_item, image=self._photo)

            self._update_progress(t)
        except Exception:
            log_exception()
        finally:
            if not self.closing:
                self.root.after(self.args.interval, self._tick)

    # -- acoes -------------------------------------------------------------- #
    def toggle_pause(self) -> None:
        if self.clock.paused:
            self.clock.resume()
        else:
            self.clock.pause()
        self._key = None

    def restart(self) -> None:
        self.clock.restart()
        self._key = None

    def toggle_fullscreen(self) -> None:
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)
        self.root.update_idletasks()
        self.win_w = max(640, self.root.winfo_width())
        self.win_h = max(360, self.root.winfo_height())
        self._layout_items()

    def _on_configure(self, event) -> None:
        if event.widget is not self.root:
            return
        if self.win_w == event.width and self.win_h == event.height:
            return
        self.win_w = max(640, event.width)
        self.win_h = max(360, event.height)
        self._layout_items()

    def _arm_cursor_hide(self) -> None:
        self._on_motion(None)

    def _on_motion(self, _event) -> None:
        try:
            if self._cursor_job is not None:
                self.root.after_cancel(self._cursor_job)
        except Exception:
            pass
        try:
            self.canvas.configure(cursor="")
        except Exception:
            pass
        self._cursor_job = self.root.after(2500, self._hide_cursor)

    def _hide_cursor(self) -> None:
        try:
            self.canvas.configure(cursor="none")
        except Exception:
            pass

    def close(self) -> None:
        self.closing = True
        if self.audio:
            self.audio.close()
        try:
            self.root.destroy()
        except Exception:
            pass

    def run(self) -> None:
        self.root.mainloop()


# --------------------------------------------------------------------------- #
# Modo snapshot (gera um PNG sem abrir janela - util para conferir o layout)
# --------------------------------------------------------------------------- #
def run_snapshot(args: argparse.Namespace) -> int:
    gif = find_asset(args.gif, (".gif",))
    lrc = find_asset(args.lrc, (".lrc",))
    if gif is None or lrc is None:
        raise FileNotFoundError("GIF ou LRC nao encontrado.")

    size = (1920, 1080)
    if args.size:
        w, h = args.size.lower().split("x")
        size = (int(w), int(h))

    comp = Compositor(size)
    anim = load_animation(gif, size, comp.prepare)
    lyrics = parse_lrc(lrc)

    t = args.at
    idx, current, upcoming = lyric_state(lyrics, t)
    if idx < 0:
        current = "Hino Nacional Brasileiro"
    hud = "ESC sair  •  ESPAÇO pausar  •  F tela cheia" if t < 15 else None
    img = comp.render(anim[anim.index_at(t)].image, current, upcoming, hud)
    out = Path(args.snapshot)
    img.save(out)
    return 0


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Player do Hino Nacional Brasileiro (GIF + LRC)."
    )
    parser.add_argument("--gif", help="caminho do .gif")
    parser.add_argument("--lrc", help="caminho do .lrc")
    parser.add_argument("--audio", help="caminho do audio (mp3/wav/...)")
    parser.add_argument("--no-audio", action="store_true", help="nao tocar audio")
    parser.add_argument(
        "--windowed", action="store_true", help="abrir em janela (padrao: tela cheia)"
    )
    parser.add_argument(
        "--fps", type=float, default=20.0, help="quadros por segundo da interface"
    )
    parser.add_argument("--snapshot", help="salva um quadro em PNG e sai")
    parser.add_argument("--at", type=float, default=25.0, help="tempo do snapshot (s)")
    parser.add_argument("--size", help="tamanho do snapshot, ex: 1920x1080")
    args = parser.parse_args(argv)
    args.fps = max(5.0, min(60.0, args.fps))
    args.interval = int(1000 / args.fps)
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        if args.snapshot:
            return run_snapshot(args)
        HinoApp(args).run()
        return 0
    except Exception as exc:
        details = traceback.format_exc()
        try:
            import tkinter as tk
            from tkinter import messagebox

            root = tk.Tk()
            root.withdraw()
            messagebox.showerror(APP_TITLE, f"{exc}\n\n{details[-1200:]}")
            root.destroy()
        except Exception:
            pass
        return 1


if __name__ == "__main__":
    sys.exit(main())
