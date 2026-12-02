"""Tux and a fox playing beach volleyball in ASCII, beside a terminal that introduces the profile's owner.

Usage: python ascii.py OUT_DIR   ->  OUT_DIR/ascii.svg
"""
import sys
from base64 import b64encode
from pathlib import Path
from xml.sax.saxutils import escape

W, H = 1180, 600
FS, CW, LH = 18, 10.8, 21.6  # scene text: size, cell width (0.6 em), line height
COLS, ROWS = 48, 24
SX, SY = 40, 70  # scene origin (baseline of the first row)
BG, INK, DIM, ORANGE, KEY = "#0B0B0C", "#E8E2D6", "#77716A", "#FF8A1F", "#C9853F"
COLOURS = {"c": INK, "d": "#4A4743", "o": ORANGE, "y": "#F2C230", "r": "#FF4D3D", "w": "#FFF4E0", "t": "#9C3A2C"}
NBSP = " "
DT = 0.08  # seconds per frame

TUX = [
    r"    .--.    ",
    r"   |o_o |   ",
    r"   |:_/ |   ",
    r"  //   \ \  ",
    r" (|     | ) ",
    r"/'\_   _/`\ ",
    r"\___)=(___/ ",
]
TUX_BLINK = r"   |-_- |   "
FOX = [
    r" /\   /\          ",
    r"//\\_//\\     ___ ",
    r"\_     _/    /  / ",
    r" / o o \    /  /  ",
    r" \_\v/_/   /  /   ",
    r"  /   \___/  /    ",
    r" |  |  \_   /     ",
    r" |__|__|  \/      ",
]
GROUND = 21
TUX_AT, FOX_AT = (3, GROUND - len(TUX)), (29, GROUND - len(FOX))
HIT_TUX, HIT_FOX = (TUX_AT[0] + 5, TUX_AT[1] - 2), (FOX_AT[0] + 4, FOX_AT[1] - 2)  # above the hopping head
STARS = [(2, 1), (9, 4), (16, 0), (27, 3), (38, 1), (45, 5), (21, 8), (42, 9)]

BANNER = """\
███████╗ ██████╗ ███████╗███████╗██╗   ██╗██████╗
██╔════╝██╔═══██╗╚══███╔╝╚══███╔╝╚██╗ ██╔╝╚════██╗
█████╗  ██║   ██║  ███╔╝   ███╔╝  ╚████╔╝  █████╔╝
██╔══╝  ██║   ██║ ███╔╝   ███╔╝    ╚██╔╝   ╚═══██╗
██║     ╚██████╔╝███████╗███████╗   ██║   ██████╔╝
╚═╝      ╚═════╝ ╚══════╝╚══════╝   ╚═╝   ╚═════╝""".splitlines()
BLH = 15 * 1.32  # banner line height: the font's full ascent + descent, so box glyphs join
ABOUT = [
    ("name", "Carlos Mora"),
    ("role", "Software developer · AI & data · Researcher"),
    ("now", "AI lead @ Internet Inteligente Distrital"),
    ("study", "MSc Information & Communication Sciences"),
    ("work", "Software contractor @ IGAC"),
    ("stack", "Python · TypeScript · SQL · PyTorch · React"),
    ("base", "Bogotá, Colombia"),
]


def stamp(grid, sprite, x, y, colour, accents=None):
    """Draw a sprite; spaces stay transparent. accents maps (row, col) inside the sprite to a colour."""
    for r, line in enumerate(sprite):
        for c, ch in enumerate(line):
            if ch != " " and 0 <= y + r < ROWS and 0 <= x + c < COLS:
                grid[y + r][x + c] = (ch, (accents or {}).get((r, c), colour))


def ball_at(t):
    """The ball's cell on its arc from Tux (t=0) to the fox (t=1)."""
    (x0, y0), (x1, y1) = HIT_TUX, HIT_FOX
    return round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t - 26 * t * (1 - t))


def frames(n=12):
    """One rally: the ball goes to the fox and comes back; each player hops as it strikes."""
    ts = [k / (n - 1) for k in range(n)]
    path = ts + ts[::-1]
    out = []
    for i, t in enumerate(path):
        g = [[(" ", "c") for _ in range(COLS)] for _ in range(ROWS)]
        for x, y in STARS:
            g[y][x] = ("." if (x + i // 6) % 3 else "*", "d")
        g[GROUND] = [("─", "d")] * COLS
        g[GROUND + 1] = [("." if c % 4 == i % 4 else " ", "d") for c in range(COLS)]  # sand drifting
        for y in range(GROUND - 7, GROUND):  # the net
            g[y][23] = g[y][24] = ("|" if y == GROUND - 7 else "#", "d")
        tux = TUX[:]
        if i in (17, 18):
            tux[1] = TUX_BLINK
        hop_t, hop_f = int(t < .12), int(t > .88)
        stamp(g, tux, TUX_AT[0], TUX_AT[1] - hop_t, "c", {(1, 5): "y", (6, 4): "y", (6, 5): "y", (6, 6): "y"})
        stamp(g, FOX, FOX_AT[0], FOX_AT[1] - hop_f, "o",
              {(3, 3): "w", (3, 5): "w", (4, 4): "w", (1, 14): "w", (1, 15): "w", (1, 16): "w"})
        back = i >= n
        for k, ch in ((2, "."), (1, "·")):  # trail
            j = i - k
            if 0 <= j and (j >= n) == back:
                x, y = ball_at(path[j])
                g[y][x] = (ch, "t")
        x, y = ball_at(t)
        g[y][x] = ("●", "r")
        if t in (0, 1):  # spark on the strike
            for dx, ch in ((-2, "*"), (2, "*")):
                g[y][x + dx] = (ch, "y")
        out.append(g)
    return out


def rows_svg(g, x0, y0) -> str:
    """Each row as runs of one colour, so a frame stays a few kilobytes."""
    lines = []
    for r, row in enumerate(g):
        runs, cur, buf = [], None, ""
        for ch, col in row + [("", None)]:
            if col != cur and buf:
                runs.append(f'<tspan class="{cur}">{escape(buf).replace(" ", NBSP)}</tspan>')
                buf = ""
            cur, buf = col, buf + ch
        lines.append(f'<tspan x="{x0}" y="{y0 + r * LH:.1f}">{"".join(runs)}</tspan>')
    return f'<text font-size="{FS}">{"".join(lines)}</text>'


def scene() -> str:
    fs = frames()
    T = len(fs) * DT
    out = []
    for i, g in enumerate(fs):
        kt = f"0;{i / len(fs):.4f};{(i + 1) / len(fs):.4f}" if i else f"0;{1 / len(fs):.4f}"
        vals = "0;1;0" if i else "1;0"
        out.append(f'<g opacity="0"><animate attributeName="opacity" values="{vals}" keyTimes="{kt}" '
                   f'calcMode="discrete" dur="{T:.2f}s" repeatCount="indefinite"/>{rows_svg(g, SX, SY)}</g>')
    return "".join(out)


def terminal(x, y) -> tuple[str, str]:
    """The about card: the command typed one character at a time, its output shown line by line."""
    fs, cw, lh = 16, 9.6, 27
    clips, o, t = [], [], 1.2

    def command(i, s, yy):
        nonlocal t
        n = len(s) + 2
        steps = ";".join(f"{k * cw:.1f}" for k in range(n + 1))
        clips.append(f'<clipPath id="c{i}"><rect x="{x}" y="{yy - fs}" height="{lh}" width="0">'
                     f'<animate attributeName="width" values="{steps}" calcMode="discrete" begin="{t:.2f}s" '
                     f'dur="{n * .06:.2f}s" fill="freeze"/></rect></clipPath>')
        o.append(f'<text x="{x}" y="{yy}" font-size="{fs}" clip-path="url(#c{i})">'
                 f'<tspan fill="{ORANGE}">$ </tspan><tspan fill="{INK}">{escape(s)}</tspan></text>')
        t += n * .06 + .2

    def show(body, yy):
        nonlocal t
        o.append(f'<text x="{x}" y="{yy}" font-size="{fs}" opacity="0">{body}'
                 f'<set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/></text>')
        t += .1

    command(0, "cat about.txt", y)
    for k, (key, value) in enumerate(ABOUT):
        show(f'<tspan fill="{KEY}">{key.ljust(7).replace(" ", NBSP)}</tspan>'
             f'<tspan fill="{INK}">{escape(value)}</tspan>', y + (k + 1) * lh)
    yy = y + (len(ABOUT) + 1) * lh + 12
    o.append(f'<text x="{x}" y="{yy}" font-size="{fs}" fill="{ORANGE}" opacity="0">$ '
             f'<set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/>'
             f'<tspan fill="{INK}">█<animate attributeName="opacity" values="1;0" calcMode="discrete" dur="1s" '
             f'begin="{t:.2f}s" repeatCount="indefinite"/></tspan></text>')
    return "".join(clips), "".join(o)


def banner(x, y) -> str:
    solid = ["".join(ch if ch == "█" else " " for ch in r) for r in BANNER]  # two tones: blocks, then shadow
    shade = ["".join(" " if ch == "█" else ch for ch in r) for r in BANNER]
    block = lambda rows, cls: (  # noqa: E731
        f'<text class="{cls}">' + "".join(f'<tspan x="{x}" y="{y + i * BLH:.1f}">{r.replace(" ", NBSP)}</tspan>'
                                          for i, r in enumerate(rows)) + "</text>")
    return block(shade, "s") + block(solid, "b")


def svg() -> str:
    bx, by = 600, 92
    clips, term = terminal(bx, by + 6 * BLH + 52)
    font = b64encode((Path(__file__).parent / "fonts" / "jetbrainsmono.woff2").read_bytes()).decode()
    css = "".join(f".{k}{{fill:{v}}}" for k, v in COLOURS.items())
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        'aria-label="Fozzy3. Tux the Linux penguin and a fox play beach volleyball in ASCII, beside a terminal: '
        'Carlos Mora, software developer, AI and data, researcher; AI lead at Internet Inteligente Distrital; '
        'MSc in Information and Communication Sciences; software contractor at IGAC; Bogotá, Colombia.">',
        f'<style>@font-face{{font-family:J;src:url(data:font/woff2;base64,{font})}}'
        f'text{{font-family:J,ui-monospace,monospace;white-space:pre}}{css}'
        f'.b{{font-size:15px;fill:{ORANGE}}}.s{{font-size:15px;fill:#6E3B12}}</style>',
        f'<defs>{clips}<pattern id="crt" width="4" height="4" patternUnits="userSpaceOnUse">'
        '<rect width="4" height="2" fill="#000" opacity=".1"/></pattern>'
        f'<clipPath id="bn"><rect x="{bx}" y="{by - 20}" height="140" width="0">'
        '<animate attributeName="width" from="0" to="480" begin=".2s" dur=".9s" fill="freeze"/></rect></clipPath>'
        '</defs>',
        f'<rect width="{W}" height="{H}" rx="14" fill="{BG}"/>',
        scene(),
        f'<g clip-path="url(#bn)">{banner(bx, by)}</g>',
        term,
        f'<rect width="{W}" height="{H}" rx="14" fill="url(#crt)"/>',
        "</svg>"])


if __name__ == "__main__":
    (Path(sys.argv[1]) / "ascii.svg").write_text(svg())
