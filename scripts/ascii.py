"""The profile as a neofetch: a king penguin in ASCII beside the owner's info, in a dark and a light version.

Usage: uv run --with pillow --with numpy python ascii.py OUT_DIR   ->  OUT_DIR/dark.svg, OUT_DIR/light.svg
The penguin is "King Penguin portrait" by Mark Dickson, CC BY-SA 2.0 (PHOTO-CREDIT.txt).
"""
import sys
from base64 import b64encode
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).parent
FS, CW, LH = 16, 9.6, 20  # info text: font size, cell width (0.6 em), line height
AFS, ACW, ALH = 9, 5.4, 10.8  # the penguin, finer
ART_COLS, PAD = 84, 24
RAMP = " .'`^\",:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"
INFO_COLS = 56
THEMES = {  # background, ascii, accent (keys and the penguin's gold), dots, values
    "dark": ("#161B22", "#C9D1D9", "#FF8A1F", "#484F58", "#E6EDF3"),
    "light": ("#F6F8FA", "#24292F", "#C2560C", "#AFB8C1", "#1F2328"),
}
LINES = [  # (key, value); key "@" = title, None = section rule, "" = blank
    ("@", "carlos@fozzy3"),
    ("Name", "Carlos Mora"),
    ("Role", "Software developer · AI & data · Researcher"),
    ("Now", "AI lead @ Internet Inteligente Distrital"),
    ("Study", "MSc Information & Communication Sciences"),
    ("Work", "Software contractor @ IGAC"),
    ("Base", "Bogotá, Colombia"),
    ("", ""),
    ("Languages.Code", "Python, TypeScript, SQL"),
    ("Languages.Real", "Spanish, English"),
    ("Libraries", "PyTorch, React"),
    ("", ""),
    ("OS", "Fedora Linux"),
    ("Shell", "zsh"),
    ("Editor", "LazyVim"),
    ("Multiplexer", "tmux, zellij"),
    ("", ""),
    (None, "Contact"),
    ("LinkedIn", "carlos-mora-592a421a7"),
    ("Telegram", "@Fozzy3"),
    ("GitHub", "Fozzy3"),
]


def art():
    """Each cell of the penguin as (ink 0..1, is gold); None where the grey background shows."""
    photo = Image.open(HERE / "penguin.jpg").convert("RGB").crop((0, 150, 1087, 1100))
    a = np.asarray(photo).astype(int)
    chroma = a.max(-1) - a.min(-1)
    lum = a @ [0.2126, 0.7152, 0.0722]
    bird = Image.fromarray(((chroma > 12) | (lum < 70)).astype("uint8") * 255)  # the background was desaturated
    bird = bird.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(4))
    rows = round(ART_COLS * photo.height / photo.width * ACW / ALH)
    size = (ART_COLS, rows)
    small = np.asarray(photo.resize(size, Image.BOX)).astype(int)
    on = np.asarray(bird.resize(size, Image.BOX)) > 128
    lum = small @ [0.2126, 0.7152, 0.0722]
    gold = (small[..., 0] > 150) & (small[..., 0] - small[..., 2] > 90)
    ink = (1 - lum / 255) ** 0.8  # how much ink a cell takes: black feathers dense, pale chest light
    ink = np.where(gold, 0.5 + 0.45 * ink / max(ink[gold].max(), 1e-6), ink) if gold.any() else ink
    return [[(ink[r, c], gold[r, c]) if on[r, c] else None for c in range(ART_COLS)] for r in range(rows)]


def art_text(cells, x, y, ink, accent) -> str:
    """One <text> per row; runs of gold cells get the accent colour. Dense glyphs are dark feathers, in both themes,
    so the black head reads as a solid shape; gold cells stay dense so the colour shows."""
    out = []
    for i, row in enumerate(cells):
        runs, prev = [], None
        for cell in row:
            if cell is None:
                ch, colour = " ", prev or ink
            else:
                v = cell[0]
                ch, colour = RAMP[1 + round(v * (len(RAMP) - 2))], accent if cell[1] else ink
            if runs and runs[-1][0] == colour:
                runs[-1][1].append(ch)
            else:
                runs.append((colour, [ch]))
            prev = colour
        spans = "".join(f'<tspan fill="{c}">{escape("".join(chs))}</tspan>' for c, chs in runs)
        out.append(f'<text x="{x}" y="{y + i * ALH:.1f}" class="a">{spans}</text>')
    return "".join(out)


def info_text(x, y, accent, dots, value) -> str:
    """neofetch lines: key, a leader of dots, the value flush right; section rules in dashes."""
    out = []
    for i, (key, val) in enumerate(LINES):
        if key == "@":
            body = (f'<tspan fill="{accent}">{val}</tspan>'
                    f'<tspan fill="{dots}"> {"─" * (INFO_COLS - len(val) - 1)}</tspan>')
        elif key is None:
            body = (f'<tspan fill="{value}">- {val}</tspan>'
                    f'<tspan fill="{dots}"> {"─" * (INFO_COLS - len(val) - 3)}</tspan>')
        elif key:
            lead = INFO_COLS - len(key) - len(val) - 5
            body = (f'<tspan fill="{dots}">. </tspan><tspan fill="{accent}">{key}</tspan><tspan fill="{dots}">:'
                    f' {"." * lead} </tspan><tspan fill="{value}">{escape(val)}</tspan>')
        else:
            continue
        out.append(f'<text x="{x}" y="{y + i * LH}">{body}</text>')
    return "".join(out)


def svg(theme: str, cells) -> str:
    bg, ink, accent, dots, value = THEMES[theme]
    ix = PAD + ART_COLS * ACW + 36
    art_h, info_h = len(cells) * ALH, len(LINES) * LH
    w, h = round(ix + INFO_COLS * CW + PAD), round(max(art_h, info_h) + 2 * PAD)
    ay, iy = PAD + 9 + max(0, info_h - art_h) / 2, PAD + 15 + max(0, art_h - info_h) / 2
    font = b64encode((HERE / "fonts" / "jetbrainsmono-regular.woff2").read_bytes()).decode()
    return "".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
        'aria-label="neofetch for Carlos Mora: a king penguin in ASCII beside the info: software developer, AI and '
        'data, researcher; AI lead at Internet Inteligente Distrital; MSc in Information and Communication Sciences; '
        'software contractor at IGAC; Bogotá, Colombia.">',
        f'<style>@font-face{{font-family:J;src:url(data:font/woff2;base64,{font})}}'
        f'text{{font-family:J,ui-monospace,SFMono-Regular,Consolas,monospace;font-size:{FS}px;white-space:pre;font-variant-ligatures:none;font-feature-settings:"liga" 0,"calt" 0}}.a{{font-size:{AFS}px}}</style>',
        f'<rect width="{w}" height="{h}" rx="12" fill="{bg}"/>',
        art_text(cells, PAD, ay, ink, accent),
        info_text(ix, iy, accent, dots, value),
        "</svg>"])


if __name__ == "__main__":
    cells = art()
    for theme in THEMES:
        (Path(sys.argv[1]) / f"{theme}.svg").write_text(svg(theme, cells))
