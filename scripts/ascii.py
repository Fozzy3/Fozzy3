"""The profile as a neofetch: a penguin in dense colored ASCII beside the owner's "system info".

Usage: uv run --with pillow python ascii.py OUT_DIR   ->  OUT_DIR/ascii.svg
The penguin is painted here in code. The letters are plain text; their colors come
from the picture itself, shrunk to one pixel per character and used as the text's fill.
"""
import random
import sys
from base64 import b64encode
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from math import cos, pi, radians, sin

from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = Path(__file__).parent
W, H = 1180, 650
FS, CW, LH = 8, 4.8, 8.4  # Tux text: size, cell width (0.6 em), line height
COLS, ROWS = 100, 68  # 480 x 571 px, Tux's own aspect
TX, TY = 56, 50  # Tux origin: left edge, baseline of the first row
BG, INK, ORANGE, DIM = "#0B0B0C", "#E8E2D6", "#FF8A1F", "#77716A"
RAMP = " .'`^,:;Il!i~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"
NOISE = "01<>/\\|=+*#%&$@?!"
NBSP = " "
T, DT = 10.0, 0.07  # loop length, seconds per decode frame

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


PW, PH, SS = 860, 1020, 2  # the penguin painting, drawn at SS x and shrunk for smooth edges


def oval(cx, cy, rx, ry, angle=0, n=64):
    a = radians(angle)
    return [(cx + rx * cos(t) * cos(a) - ry * sin(t) * sin(a), cy + rx * cos(t) * sin(a) + ry * sin(t) * cos(a))
            for t in (2 * pi * k / n for k in range(n))]


def flipper(bx, by, tilt, length=170):
    """A flipper hanging from (bx, by), tilted `tilt` degrees from straight down (negative: raised)."""
    a = radians(tilt)
    return oval(bx + length * sin(a), by + length * cos(a), 52, length, -tilt)


def penguin(blink=False, wave=False) -> Image.Image:
    """An original penguin, lit from the top left: dark coat with a rim light, white belly, orange beak and feet."""
    size = (PW * SS, PH * SS)
    img = Image.new("RGBA", size, (0, 0, 0, 0))

    def lit(cx, cy, r, near, far):  # a colour field: `near` at (cx, cy) fading to `far` at radius r
        field = Image.new("L", size, 255)
        field.paste(Image.radial_gradient("L").resize((2 * r * SS, 2 * r * SS)), ((cx - r) * SS, (cy - r) * SS))
        return Image.composite(Image.new("RGB", size, far), Image.new("RGB", size, near), field)

    def layer(shapes, colour):
        m = Image.new("L", size)
        d = ImageDraw.Draw(m)
        for s in shapes:
            if len(s) == 4 and not isinstance(s[0], tuple):
                d.ellipse([v * SS for v in s], fill=255)
            else:
                d.polygon([(x * SS, y * SS) for x, y in s], fill=255)
        img.paste(colour if isinstance(colour, Image.Image) else Image.new("RGB", size, colour), mask=m)
        return m

    coat = lit(330, 240, 620, (86, 96, 118), (10, 11, 16))
    layer([flipper(238, 470, -140 if wave else -18)], lit(200, 300, 260, (78, 88, 110), (12, 13, 18)))
    body = layer([(255, 40, 605, 420), (165, 240, 695, 975)], coat)
    rim = ImageChops.subtract(body, ImageChops.offset(body, -22 * SS, 10 * SS)).filter(ImageFilter.GaussianBlur(6 * SS))
    img.paste(Image.new("RGB", size, (120, 146, 190)), mask=rim.point(lambda v: v * 3 // 4))
    layer([flipper(640, 470, 18)], lit(620, 480, 300, (64, 72, 92), (8, 9, 13)))
    layer([(255, 400, 605, 940)], lit(380, 520, 470, (255, 255, 252), (150, 156, 174)))
    d = ImageDraw.Draw(img)
    for x0 in (300, 440):  # eyes, big so they survive the shrink to letters
        box = (x0, 150, x0 + 120, 300)
        if blink:
            d.arc([v * SS for v in (x0 + 10, 200, x0 + 110, 270)], 20, 160, fill=(210, 214, 224), width=7 * SS)
            continue
        layer([box], lit(x0 + 45, 200, 110, (255, 255, 255), (196, 202, 216)))
        layer([(x0 + 56, 190, x0 + 112, 262)], (12, 12, 16))  # pupil, looking toward the text
        layer([(x0 + 70, 200, x0 + 88, 218)], (255, 255, 255))
    layer([(372, 335, 488, 405)], lit(420, 345, 70, (226, 132, 22), (158, 82, 8)))  # lower beak
    layer([(345, 285, 515, 362)], lit(400, 300, 110, (255, 220, 96), (224, 136, 18)))  # upper beak
    feet = lit(400, 900, 260, (255, 204, 84), (196, 104, 8))
    layer([(255, 915, 425, 1005), (435, 915, 605, 1005)], feet)
    for x in (312, 368, 492, 548):  # toes
        d.line([(x * SS, 950 * SS), (x * SS, 1004 * SS)], fill=(170, 86, 6), width=5 * SS)
    return img.resize((PW, PH), Image.LANCZOS)


def cells(tux: Image.Image):
    """Shrink Tux to one pixel per character: the colors, and which cells belong to him."""
    small = tux.resize((COLS, ROWS), Image.BOX)
    rgb = Image.new("RGB", small.size, (0, 0, 0))
    rgb.paste(small, mask=small.getchannel("A"))
    on = [[small.getpixel((c, r))[3] > 110 for c in range(COLS)] for r in range(ROWS)]
    return rgb, on


def glyphs(rgb, on) -> list[list[str]]:
    """Dense glyphs over Tux, denser where brighter, never sparse enough to lose his black body."""
    out = []
    for r in range(ROWS):
        row = []
        for c in range(COLS):
            if not on[r][c]:
                row.append(" ")
                continue
            red, green, blue = rgb.getpixel((c, r))
            lum = (0.2126 * red + 0.7152 * green + 0.0722 * blue) / 255
            row.append(RAMP[24 + round(lum * (len(RAMP) - 25))])
        out.append(row)
    return out


def fill(rgb, pid) -> str:
    """The colors as a pattern; black is lifted to a blue-grey so his body shows on a dark ground."""
    lift = Image.eval(rgb, lambda v: v)  # copy
    px = lift.load()
    for y in range(ROWS):
        for x in range(COLS):
            p = px[x, y]
            px[x, y] = tuple(round(v + (1 - v / 255) * a) for v, a in zip(p, (78, 90, 112)))
    buf = BytesIO()
    lift.save(buf, "PNG", optimize=True)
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


def glitch(final, seed):
    """Bands of rows torn sideways, with a few cells corrupted."""
    rnd = random.Random(seed)
    g = [row[:] for row in final]
    for _ in range(8):
        r0, shift = rnd.randrange(ROWS - 4), rnd.choice([-12, -7, -4, 4, 7, 12])
        for r in range(r0, r0 + rnd.randint(1, 4)):
            g[r] = g[r][-shift:] + g[r][:-shift]  # rotate the row
            g[r] = [rnd.choice(NOISE) if ch != " " and rnd.random() < .25 else ch for ch in g[r]]
    return g


def visible(windows) -> str:
    """A discrete SMIL opacity animation that shows an element only inside the given windows."""
    times, values = [0.0], ["0"]
    for t0, t1 in sorted(windows):
        for t, v in ((t0, "1"), (t1, "0")):
            if t == times[-1]:
                values[-1] = v
            else:
                times.append(t)
                values.append(v)
    kt = ";".join(f"{t / T:.4f}" for t in times)
    return (f'<animate attributeName="opacity" values="{";".join(values)}" keyTimes="{kt}" '
            f'calcMode="discrete" dur="{T}s" repeatCount="indefinite"/>')


def text_block(rows, pid) -> str:
    lines = "".join(f'<tspan x="{TX}" y="{TY + i * LH:.1f}">{escape("".join(r)).replace(" ", NBSP)}</tspan>'
                    for i, r in enumerate(rows))
    return f'<text font-size="{FS}" fill="url(#{pid})">{lines}</text>'


def tux_layer() -> tuple[str, str]:
    """The penguin decodes from noise, waves, blinks, glitches once, dissolves, and starts again."""
    pics = {"pf": penguin(), "pb": penguin(blink=True), "pw": penguin(wave=True)}
    cols = {k: cells(v) for k, v in pics.items()}
    final, shut, waving = (glyphs(*cols[k]) for k in ("pf", "pb", "pw"))
    dec = decode_frames(final, 12)
    t_in = len(dec) * DT
    frames = [(f, "pf") for f in dec[:-1]] + [(final, "pf"), (shut, "pb"), (glitch(final, 1), "pf"),
                                              (glitch(final, 2), "pf"), (waving, "pw")]
    fin, sh, gA, gB, wv = range(len(dec) - 1, len(dec) + 4)
    hi = [(1.5, 1.8), (2.1, 2.4), (2.7, 3.0)]  # waving: three swings of the raised flipper
    win = {i: [(i * DT, (i + 1) * DT)] for i in range(len(dec) - 1)}
    win[wv] = hi
    win[fin] = [(t_in - DT, 1.5), (1.8, 2.1), (2.4, 2.7), (3.0, 4.6), (4.76, 6.4), (6.55, 8.9)]
    win[sh] = [(6.4, 6.55)]
    win[gA], win[gB] = [(4.6, 4.68)], [(4.68, 4.76)]
    for j, i in enumerate(range(len(dec) - 2, -1, -2)):  # dissolve: the decode played back, twice as fast
        win[i].append((8.9 + j * DT, 8.9 + (j + 1) * DT))
    groups = "".join(f'<g opacity="0">{visible(win[i])}{text_block(frames[i][0], frames[i][1])}</g>'
                     for i in sorted(win))
    scan = (f'<rect x="{TX}" y="{TY}" width="{COLS * CW}" height="14" fill="{INK}" opacity=".05">'
            f'<animate attributeName="y" from="{TY - 14}" to="{TY + ROWS * LH}" dur="2.6s" repeatCount="indefinite"/>'
            '</rect>')
    return "".join(fill(cols[k][0], k) for k in pics), groups + scan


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
