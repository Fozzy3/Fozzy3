"""The profile as a neofetch: a penguin in dense colored ASCII beside the owner's "system info".

Usage: uv run --with pillow --with numpy python ascii.py OUT_DIR   ->  OUT_DIR/ascii.svg
The penguin is ray-marched in 3D here in code (penguin3d.py). The letters are plain text; their colors come
from the picture itself, shrunk to one pixel per character and used as the text's fill.
"""
import random
import sys
from base64 import b64encode
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from math import cos, pi, sin

from PIL import Image, ImageEnhance

from penguin3d import render

HERE = Path(__file__).parent
W, H = 1180, 650
FS, CW, LH = 7, 4.2, 7.35  # Tux text: size, cell width (0.6 em), line height
COLS, ROWS = 100, 80  # 420 x 588 px
TX, TY = 90, 44  # Tux origin: left edge, baseline of the first row
BG, INK, ORANGE, DIM = "#0B0B0C", "#E8E2D6", "#FF8A1F", "#77716A"
RAMP = ".,-~:;=!*#$@"  # the spinning-donut ramp: light to dense, reads as volume
NOISE = "01<>/\\|=+*#%&$@?!"
NBSP = " "
DT = 0.07  # seconds per decode frame

INFO = [  # neofetch-style "system info" about the owner
    ("Name", "Carlos Mora"),
    ("Role", "Software developer · AI & data · Researcher"),
    ("Now", "AI lead @ Internet Inteligente Distrital"),
    ("Study", "MSc Information & Communication Sciences"),
    ("Work", "Software contractor @ IGAC"),
    ("Stack", "Python · TypeScript · SQL · PyTorch · React"),
    ("OS", "Fedora Linux"),
    ("Shell", "zsh"),
    ("Editor", "LazyVim"),
    ("Mux", "tmux · zellij"),
    ("Base", "Bogotá, Colombia"),
]
PALETTE = ["#1D1F21", "#CC342B", "#198844", "#FBA922", "#3971ED", "#A36AC7", "#3971ED", "#C5C8C6",
           "#969896", "#FF5F56", "#5FD068", "#FFD54F", "#6CA0FF", "#C792EA", "#5FD7D7", "#FFFFFF"]


N, FT = 24, 0.11  # turntable frames, seconds each


def frame(i) -> tuple[list[list[str]], str]:
    """One turntable frame: the penguin turned, rocked and flapping, as glyphs and as a colour pattern."""
    ph = 2 * pi * i / N
    rgb, cov = render(COLS * 3, round(COLS * 3 * ROWS * LH / (COLS * CW)),
                      yaw=38 * sin(ph), roll=4 * cos(ph), flap=10 * max(0.0, sin(2 * ph)))
    img = Image.fromarray((rgb * 255).astype("uint8")).resize((COLS, ROWS), Image.BOX)
    on = Image.fromarray((cov * 255).astype("uint8")).resize((COLS, ROWS), Image.BOX)
    rows = []
    for r in range(ROWS):
        row = []
        for c in range(COLS):
            red, green, blue = img.getpixel((c, r))
            lum = (0.2126 * red + 0.7152 * green + 0.0722 * blue) / 255
            row.append(RAMP[min(len(RAMP) - 1, round(lum ** 1.1 * len(RAMP)))] if on.getpixel((c, r)) > 90 else " ")
        rows.append(row)
    return rows, fill(img, f"p{i}")


def fill(img, pid) -> str:
    """The colours as a pattern, one pixel per character, a little brighter so text reads on the dark ground."""
    buf = BytesIO()
    ImageEnhance.Color(Image.eval(img, lambda v: min(255, round(v * 1.2 + 30)))).enhance(1.5).quantize(96).save(buf, "PNG", optimize=True)
    w, h = COLS * CW, ROWS * LH
    return (f'<pattern id="{pid}" patternUnits="userSpaceOnUse" x="{TX}" y="{TY - LH * .8:.1f}" width="{w}" '
            f'height="{h:.1f}"><image width="{w}" height="{h:.1f}" preserveAspectRatio="none" '
            f'style="image-rendering:pixelated" href="data:image/png;base64,{b64encode(buf.getvalue()).decode()}"/>'
            '</pattern>')


def decode_frames(final, n, band=0.3, seed=3):
    """A wave of noise runs down the picture and leaves Tux behind it."""
    rnd = random.Random(seed)
    order = [[0.75 * r / ROWS + 0.25 * rnd.random() for _ in range(COLS)] for r in range(ROWS)]
    frames = []
    for k in range(n):
        p = k / (n - 1) * (1 + band)
        frames.append([[final[r][c] if order[r][c] <= p - band else
                        rnd.choice(NOISE) if order[r][c] <= p and final[r][c] != " " else " "
                        for c in range(COLS)] for r in range(ROWS)])
    return frames


def text_block(rows, pid) -> str:
    lines = "".join(f'<tspan x="{TX}" y="{TY + i * LH:.1f}">{escape("".join(r).rstrip()).replace(" ", NBSP)}</tspan>'
                    for i, r in enumerate(rows) if "".join(r).strip())
    return f'<text font-size="{FS}" fill="url(#{pid})">{lines}</text>'


def tux_layer() -> tuple[str, str]:
    """The penguin decodes out of noise once, then turns and waddles on a loop."""
    frames = [frame(i) for i in range(N)]
    dec = decode_frames(frames[0][0], 12)
    t_in = (len(dec) - 1) * DT
    out = [f'<g opacity="0"><set attributeName="opacity" to="1" begin="{k * DT:.2f}s" dur="{DT}s"/>'
           f'{text_block(f, "p0")}</g>' for k, f in enumerate(dec[:-1])]
    for i, (rows, _) in enumerate(frames):
        a, b = i / N, (i + 1) / N
        vals, kt = (("1;0", f"0;{b:.4f}") if i == 0 else ("0;1", f"0;{a:.4f}") if i == N - 1
                    else ("0;1;0", f"0;{a:.4f};{b:.4f}"))
        out.append(f'<g opacity="0"><animate attributeName="opacity" values="{vals}" keyTimes="{kt}" '
                   f'calcMode="discrete" dur="{N * FT:.2f}s" begin="{t_in:.2f}s" repeatCount="indefinite"/>'
                   f'{text_block(rows, f"p{i}")}</g>')
    scan = (f'<rect x="{TX}" y="{TY}" width="{COLS * CW}" height="14" fill="{INK}" opacity=".03">'
            f'<animate attributeName="y" from="{TY - 14}" to="{TY + ROWS * LH}" dur="2.6s" repeatCount="indefinite"/>'
            '</rect>')
    return "".join(f[1] for f in frames), "".join(out) + scan


def neofetch(x, y) -> tuple[str, str]:
    """`neofetch` typed, then its output a line at a time: title, rule, keys and values, colour blocks."""
    fs, cw, lh = 16, 9.6, 25
    o, t = [], 0.9
    n = len("neofetch") + 2
    steps = ";".join(f"{k * cw:.1f}" for k in range(n + 1))
    clip = (f'<clipPath id="cmd"><rect x="{x}" y="{y - fs}" height="{lh}" width="0">'
            f'<animate attributeName="width" values="{steps}" calcMode="discrete" begin="{t:.2f}s" '
            f'dur="{n * .07:.2f}s" fill="freeze"/></rect></clipPath>')
    o.append(f'<text x="{x}" y="{y}" font-size="{fs}" clip-path="url(#cmd)">'
             f'<tspan fill="{ORANGE}">$ </tspan><tspan fill="{INK}">neofetch</tspan></text>')
    t += n * .07 + .3

    def line(yy, body, size=fs):
        nonlocal t
        o.append(f'<text x="{x}" y="{yy:.1f}" font-size="{size}" opacity="0">{body}'
                 f'<set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/></text>')
        t += .06

    yy = y + lh * 1.6
    line(yy, f'<tspan fill="{ORANGE}">carlos</tspan><tspan fill="{INK}">@</tspan><tspan fill="{ORANGE}">fozzy3</tspan>')
    yy += lh
    line(yy, f'<tspan fill="{DIM}">{"-" * 13}</tspan>')
    for key, value in INFO:
        yy += lh
        line(yy, f'<tspan fill="{ORANGE}">{key}</tspan><tspan fill="{INK}">: {escape(value)}</tspan>')
    yy += lh * 1.5
    for row in (PALETTE[:8], PALETTE[8:]):
        line(yy, "".join(f'<tspan fill="{c}">███</tspan>' for c in row))
        yy += 19
    yy += lh * .9
    o.append(f'<text x="{x}" y="{yy:.1f}" font-size="{fs}" fill="{ORANGE}" opacity="0">$ '
             f'<set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/>'
             f'<tspan fill="{INK}">█<animate attributeName="opacity" values="1;0" calcMode="discrete" dur="1s" '
             f'begin="{t:.2f}s" repeatCount="indefinite"/></tspan></text>')
    return clip, "".join(o)


def svg() -> str:
    patterns, tux = tux_layer()
    clip, info = neofetch(616, 76)
    font = b64encode((HERE / "fonts" / "jetbrainsmono.woff2").read_bytes()).decode()
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        'aria-label="neofetch for Carlos Mora (carlos@fozzy3): a penguin in ASCII beside the info: software developer, '
        'AI and data, researcher; AI lead at Internet Inteligente Distrital; MSc in Information and Communication '
        'Sciences; software contractor at IGAC; Python, TypeScript, SQL, PyTorch, React; Fedora Linux, zsh, LazyVim, '
        'tmux and zellij; Bogotá, Colombia.">',
        f'<style>@font-face{{font-family:J;src:url(data:font/woff2;base64,{font})}}'
        'text{font-family:J,ui-monospace,monospace;white-space:pre}</style>',
        f'<defs>{patterns}{clip}<pattern id="crt" width="4" height="4" patternUnits="userSpaceOnUse">'
        '<rect width="4" height="2" fill="#000" opacity=".1"/></pattern></defs>',
        f'<rect width="{W}" height="{H}" rx="14" fill="{BG}"/>',
        tux, info,
        f'<rect width="{W}" height="{H}" rx="14" fill="url(#crt)"/>',
        "</svg>"])


if __name__ == "__main__":
    (Path(sys.argv[1]) / "ascii.svg").write_text(svg())
