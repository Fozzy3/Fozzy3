"""The avatar as animated colored ASCII, beside a terminal that introduces its owner.

Usage: uv run --with pillow python ascii.py AVATAR OUT_DIR   ->  OUT_DIR/ascii.svg
The letters are plain text; their colors come from the avatar itself, used as the text's fill.
"""
import random
from bisect import bisect
import sys
from base64 import b64encode
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageEnhance

W, H = 1180, 668
FS, CW, LH = 9, 5.4, 9.6
BLH = 15 * 1.32  # banner line height: the font's full ascent + descent, so box glyphs join  # avatar text: size, cell width (0.6 em), line height
COLS, ROWS = 110, 62  # 594 x 595 px, square like the avatar
AX, AY = 40, 48
BG, INK, DIM, ORANGE = "#0B0B0C", "#E8E2D6", "#77716A", "#FF8A1F"
RAMP = " .'`^,:;Il!i~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"
NOISE = "01<>/\\|=+*#%&$@?!"
NBSP = " "
T, DT = 10.0, 0.07  # loop length, seconds per decode frame
BANNER = """\
███████╗ ██████╗ ███████╗███████╗██╗   ██╗██████╗
██╔════╝██╔═══██╗╚══███╔╝╚══███╔╝╚██╗ ██╔╝╚════██╗
█████╗  ██║   ██║  ███╔╝   ███╔╝  ╚████╔╝  █████╔╝
██╔══╝  ██║   ██║ ███╔╝   ███╔╝    ╚██╔╝   ╚═══██╗
██║     ╚██████╔╝███████╗███████╗   ██║   ██████╔╝
╚═╝      ╚═════╝ ╚══════╝╚══════╝   ╚═╝   ╚═════╝""".splitlines()
TERMINAL = [  # (is a command, text)
    (True, "whoami"),
    (False, "carlos mora"),
    (False, "software developer · ai & data · researcher"),
    (True, "cat now.txt"),
    (False, "ai lead @ internet inteligente distrital"),
    (False, "msc @ universidad distrital"),
    (True, "pwd"),
    (False, "bogotá, colombia"),
]


def grid(avatar: Image.Image) -> list[list[str]]:
    """One character per cell: background removed, brighter pixels drawn with denser glyphs."""
    small = avatar.convert("RGB").resize((COLS, ROWS), Image.LANCZOS)
    bg = avatar.convert("RGB").getpixel((6, 6))
    px = [[small.getpixel((c, r)) for c in range(COLS)] for r in range(ROWS)]
    is_bg = lambda p: sum((a - b) ** 2 for a, b in zip(p, bg)) < 75 ** 2  # noqa: E731
    lum = [[0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2] for p in row] for row in px]
    fig = sorted(lum[r][c] for r in range(ROWS) for c in range(COLS) if not is_bg(px[r][c]))
    rank = lambda v: bisect(fig, v) / len(fig)  # noqa: E731  equalized: every glyph density gets used
    out = []
    for r in range(ROWS):
        row = []
        for c in range(COLS):
            if is_bg(px[r][c]):  # the avatar's orange field, as a sparse grid of dots
                row.append("." if (r + c) % 2 == 0 else " ")
            else:
                row.append(RAMP[max(1, round(rank(lum[r][c]) * (len(RAMP) - 1)))])
        out.append(row)
    return out


def decode_frames(final, n, band=0.3, seed=3):
    """A wave of noise runs down the picture and leaves the avatar behind it."""
    rnd = random.Random(seed)
    order = [[0.75 * r / ROWS + 0.25 * rnd.random() for _ in range(COLS)] for r in range(ROWS)]
    frames = []
    for k in range(n):
        p = k / (n - 1) * (1 + band)
        frames.append([[final[r][c] if order[r][c] <= p - band else
                        rnd.choice(NOISE) if order[r][c] <= p else " "
                        for c in range(COLS)] for r in range(ROWS)])
    return frames


def glitch(final, seed):
    """Bands of rows torn sideways, with a few cells corrupted."""
    rnd = random.Random(seed)
    g = [row[:] for row in final]
    for _ in range(9):
        r0, shift = rnd.randrange(ROWS - 4), rnd.choice([-14, -9, -5, 5, 9, 14])
        for r in range(r0, r0 + rnd.randint(1, 4)):
            g[r] = g[r][-shift:] + g[r][:-shift]  # rotate the row
            g[r] = [rnd.choice(NOISE) if ch != " " and rnd.random() < .3 else ch for ch in g[r]]
    return g


def visible(windows) -> str:
    """A discrete SMIL opacity animation that shows an element only inside the given windows."""
    times, values = [0.0], ["0"]
    for t0, t1 in windows:
        for t, v in ((t0, "1"), (t1, "0")):
            if t == times[-1]:
                values[-1] = v
            else:
                times.append(t)
                values.append(v)
    kt = ";".join(f"{t / T:.4f}" for t in times)
    return (f'<animate attributeName="opacity" values="{";".join(values)}" keyTimes="{kt}" '
            f'calcMode="discrete" dur="{T}s" repeatCount="indefinite"/>')


def text_block(rows, x, y, cls, lh=LH) -> str:
    lines = "".join(f'<tspan x="{x}" y="{y + i * lh:.1f}">{escape("".join(r)).replace(" ", NBSP)}</tspan>'
                    for i, r in enumerate(rows))
    return f'<text class="{cls}">{lines}</text>'


def colour_fill(avatar) -> str:
    """The avatar, brightened for a dark ground, as the pattern the ASCII is painted with."""
    img = ImageEnhance.Brightness(ImageEnhance.Color(avatar.convert("RGB")).enhance(1.5)).enhance(1.8)
    buf = BytesIO()
    img.resize((192, 192), Image.LANCZOS).save(buf, "JPEG", quality=85)
    w, h = COLS * CW, ROWS * LH
    return (f'<pattern id="av" patternUnits="userSpaceOnUse" x="{AX}" y="{AY - LH * .8:.1f}" width="{w}" height="{h}">'
            f'<image width="{w}" height="{h}" preserveAspectRatio="none" '
            f'href="data:image/jpeg;base64,{b64encode(buf.getvalue()).decode()}"/></pattern>')


def terminal(x, y) -> str:
    """Commands typed one character at a time; their output appears whole, as in a shell."""
    fs, cw, lh = 16, 9.6, 26
    o, t, clips, yy = [], 1.4, [], y - lh
    for i, (cmd, s) in enumerate(TERMINAL):
        yy += lh + (12 if cmd and i else 0)  # a breath before each new command
        label = escape(s)
        if cmd:
            n = len(s) + 2
            steps = ";".join(f"{k * cw:.1f}" for k in range(n + 1))
            clips.append(f'<clipPath id="c{i}"><rect x="{x}" y="{yy - fs}" height="{lh}" width="0">'
                         f'<animate attributeName="width" values="{steps}" calcMode="discrete" begin="{t:.2f}s" '
                         f'dur="{n * .06:.2f}s" fill="freeze"/></rect></clipPath>')
            o.append(f'<text x="{x}" y="{yy}" font-size="{fs}" clip-path="url(#c{i})">'
                     f'<tspan fill="{ORANGE}">$ </tspan><tspan fill="{INK}">{label}</tspan></text>')
            t += n * .06 + .25
        else:
            o.append(f'<text x="{x}" y="{yy}" font-size="{fs}" fill="{DIM if i % 3 == 2 else INK}" opacity="0">'
                     f'{label}<set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/></text>')
            t += .12
    yy += lh + 12
    o.append(f'<text x="{x}" y="{yy}" font-size="{fs}" fill="{ORANGE}" opacity="0">$ '
             f'<set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/>'
             f'<tspan fill="{INK}">█<animate attributeName="opacity" values="1;0" calcMode="discrete" dur="1s" '
             f'begin="{t:.2f}s" repeatCount="indefinite"/></tspan></text>')
    return "".join(clips), "".join(o)


def svg(avatar) -> str:
    final = grid(avatar)
    dec = decode_frames(final, 14)
    frames = dec + [glitch(final, 1), glitch(final, 2), final]
    gA, gB, fin = len(dec), len(dec) + 1, len(dec) + 2
    win = {i: [(i * DT, (i + 1) * DT)] for i in range(len(dec) - 1)}
    t_in = len(dec) * DT
    win[fin] = [(t_in - DT, 4.2), (4.36, 7.0), (7.12, 8.8)]
    win[gA] = [(4.2, 4.28), (7.06, 7.12)]
    win[gB] = [(4.28, 4.36), (7.0, 7.06)]
    for j, i in enumerate(range(len(dec) - 1, -1, -2)):  # dissolve: the decode played back, twice as fast
        win.setdefault(i, []).append((8.8 + j * DT, 8.8 + (j + 1) * DT))
    groups = "".join(f'<g opacity="0">{visible(sorted(w))}{text_block(frames[i], AX, AY, "a")}</g>'
                     for i, w in sorted(win.items()))
    bx, by = 680, 118
    solid = [[ch if ch == "█" else " " for ch in r] for r in BANNER]  # two tones: blocks, then their shadow
    shade = [[" " if ch == "█" else ch for ch in r] for r in BANNER]
    banner = text_block(shade, bx, by, "s", BLH) + text_block(solid, bx, by, "b", BLH)
    clips, term = terminal(bx, by + 6 * BLH + 60)
    font = b64encode((Path(__file__).parent / "fonts" / "jetbrainsmono.woff2").read_bytes()).decode()
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        'aria-label="Carlos Mora, Fozzy3. An ASCII portrait of an astronaut materializes from noise beside a '
        'terminal: software developer, AI and data, researcher, Bogotá.">',
        f'<style>@font-face{{font-family:J;src:url(data:font/woff2;base64,{font})}}'
        f'text{{font-family:J,ui-monospace,monospace;white-space:pre}}'
        f'.a{{font-size:{FS}px;fill:url(#av)}}.b{{font-size:15px;fill:{ORANGE}}}.s{{font-size:15px;fill:#6E3B12}}</style>',
        f'<defs>{colour_fill(avatar)}{clips}'
        '<pattern id="crt" width="4" height="4" patternUnits="userSpaceOnUse">'
        '<rect width="4" height="2" fill="#000" opacity=".1"/></pattern>'
        f'<clipPath id="bn"><rect x="{bx}" y="{by - 20}" height="140" width="0">'
        '<animate attributeName="width" from="0" to="470" begin=".2s" dur=".9s" fill="freeze"/></rect></clipPath>'
        '</defs>',
        f'<rect width="{W}" height="{H}" rx="14" fill="{BG}"/>',
        groups,
        f'<rect x="{AX}" y="{AY}" width="{COLS * CW}" height="16" fill="{INK}" opacity=".05">'
        f'<animate attributeName="y" from="{AY - 16}" to="{AY + ROWS * LH}" dur="2.6s" repeatCount="indefinite"/></rect>',
        f'<g clip-path="url(#bn)">{banner}</g>',
        term,
        f'<rect width="{W}" height="{H}" rx="14" fill="url(#crt)"/>',
        "</svg>"])


if __name__ == "__main__":
    (Path(sys.argv[2]) / "ascii.svg").write_text(svg(Image.open(sys.argv[1])))
