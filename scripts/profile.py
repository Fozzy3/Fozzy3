"""The profile card: a pixel-art fox and penguin playing on top, the owner's info neofetch-style below.

Usage: python profile.py OUT_DIR   ->  OUT_DIR/dark.svg, OUT_DIR/light.svg (stdlib only)
"""
import sys
import textwrap
from base64 import b64encode
from pathlib import Path
from xml.sax.saxutils import escape

import sprites as sp

HERE = Path(__file__).parent
FS, CW, LH = 16, 9.6, 20  # info text: font size, cell width (0.6 em), line height
COLS, PAD, GAP = 52, 24, 40  # characters per info column, card padding, gap between columns
PX, GW, GH = 6, 181, 34  # pixel size, scene width and height in pixels
SKY = "#7FC4B8"
N, FT = 8, 0.14  # frames, seconds each
THEMES = {  # card, accent (keys), dots, values
    "dark": ("#161B22", "#FF8A1F", "#484F58", "#E6EDF3"),
    "light": ("#F6F8FA", "#C2560C", "#AFB8C1", "#1F2328"),
}
LEFT = [("@", "carlos@fozzy3"), ("Name", "Carlos Mora"), ("Role", "Software developer · AI & data · Researcher"),
        ("Now", "AI engineer @ UD Doctorate in Engineering"), ("Study", "MSc Information & Communication Sciences"),
        ("Work", "Software contractor @ IGAC"), ("Base", "Bogotá, Colombia")]
RIGHT = [(None, "Stack"), ("Languages.Code", "Python, TypeScript, SQL"), ("Languages.Real", "Spanish, English"),
         ("Libraries", "PyTorch, React"), ("OS", "Fedora Linux"), ("Shell", "zsh"), ("Editor", "LazyVim"),
         ("Multiplexer", "tmux, zellij")]
HOP = [0, 0, -2, -4, -5, -4, -2, 0]  # the penguin's jump, frame by frame
TAIL = [0, 1, 2, 1, 0, 1, 2, 1]


def scene(i) -> dict:
    """Frame i: the penguin hops and sings, the fox bows and wags, the flowers sway."""
    cv, sway = {}, (i // 4) % 2
    sp.draw(cv, sp.FLOWER[sway], 48, 22)
    sp.draw(cv, sp.SPROUT[1 - sway], 136, 25)
    sp.draw(cv, sp.PENGUIN_UP if HOP[i] <= -2 else sp.PENGUIN, 66, 16 + HOP[i])
    for k in (0, 4):  # two notes rising and leaving, half a loop apart
        t = (i + k) % N
        if t < 6:
            sp.draw(cv, sp.NOTE, 80 + t // 2, 9 - t, outline=False)
    sp.draw(cv, sp.TAILS[TAIL[i]], 113, 6)
    sp.draw(cv, sp.FOX, 90, 15)
    if i % 4 < 2:  # excitement over the fox's head
        for k in range(3):
            sp.draw(cv, sp.TICK, 94 + 4 * k, 9 - (k == 1) - (i % 2), outline=False)
    return cv


def paths(cv) -> str:
    """The pixels as one path per colour, each horizontal run a single rectangle."""
    runs: dict[str, list[str]] = {}
    for y in range(GH):
        x = 0
        while x < GW:
            c = cv.get((x, y))
            if c is None:
                x += 1
                continue
            x0 = x
            while x < GW and cv.get((x, y)) == c:
                x += 1
            runs.setdefault(c, []).append(f"M{x0} {y}h{x - x0}v1h{x0 - x}z")
    return "".join(f'<path fill="{c}" d="{"".join(d)}"/>' for c, d in runs.items())


def frames() -> str:
    out = []
    for i in range(N):
        a, b = i / N, (i + 1) / N
        vals, kt = (("1;0", f"0;{b}") if i == 0 else ("0;1", f"0;{a}") if i == N - 1 else ("0;1;0", f"0;{a};{b}"))
        out.append(f'<g opacity="{int(i == 0)}"><animate attributeName="opacity" values="{vals}" keyTimes="{kt}" '
                   f'calcMode="discrete" dur="{N * FT:.2f}s" repeatCount="indefinite"/>{paths(scene(i))}</g>')
    return "".join(out)


def column(lines, x, y, accent, dots, value) -> str:
    """neofetch lines: key, a leader of dots, the value flush right; a title and section rules in box dashes."""
    out = []
    for i, (key, val) in enumerate(lines):
        if key in ("@", None):
            head = val if key == "@" else f"- {val}"
            body = (f'<tspan fill="{accent if key == "@" else value}">{head}</tspan>'
                    f'<tspan fill="{dots}"> {"─" * (COLS - len(head) - 1)}</tspan>')
        else:
            lead = COLS - len(key) - len(val) - 5
            body = (f'<tspan fill="{dots}">. </tspan><tspan fill="{accent}">{key}</tspan><tspan fill="{dots}">:'
                    f' {"." * lead} </tspan><tspan fill="{value}">{escape(val)}</tspan>')
        out.append(f'<text x="{x}" y="{y + i * LH}">{body}</text>')
    return "".join(out)


def svg(theme: str, art: str) -> str:
    card, accent, dots, value = THEMES[theme]
    w = round(2 * PAD + 2 * COLS * CW + GAP)
    sh = GH * PX
    iy = sh + PAD + 22
    h = round(iy + max(len(LEFT), len(RIGHT)) * LH + PAD - 6)
    font = b64encode((HERE / "fonts" / "jetbrainsmono-regular.woff2").read_bytes()).decode()
    return "".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
        'aria-label="A pixel-art fox and penguin play above the info of Carlos Mora: software developer, AI and data, '
        'researcher; AI engineer for the Doctorate in Engineering at Universidad Distrital; MSc in Information and Communication Sciences; '
        'software contractor at IGAC; Bogotá, Colombia.">',
        f'<style>@font-face{{font-family:J;src:url(data:font/woff2;base64,{font})}}'
        f'text{{font-family:J,ui-monospace,SFMono-Regular,Consolas,monospace;font-size:{FS}px;white-space:pre;'
        'font-variant-ligatures:none}</style>',
        f'<clipPath id="c"><rect width="{w}" height="{h}" rx="12"/></clipPath><g clip-path="url(#c)">',
        f'<rect width="{w}" height="{h}" fill="{card}"/><rect width="{w}" height="{sh}" fill="{SKY}"/>',
        f'<g transform="translate({(w - GW * PX) / 2:.0f} 0) scale({PX})" shape-rendering="crispEdges">{art}</g>',
        column(LEFT, PAD, iy, accent, dots, value),
        column(RIGHT, PAD + COLS * CW + GAP, iy, accent, dots, value),
        "</g></svg>"])


BIO = ("Software developer from Bogotá, working where AI meets public data. I study how live transit feeds can "
       "warn of trouble before it happens, build AI for a doctorate program, and write software for Colombia's "
       "geographic and cadastral institute.")
PATHS = [
    ("Research", ["MSc thesis: a low-cost digital twin that warns of bus bunching before it happens",
                  "Open GTFS and GTFS-Realtime feeds from San Francisco, New York and Bogotá",
                  "Two journal papers on early-warning signals, in preparation",
                  "An open archive of TransMilenio's live feed"]),
    ("Academic", ["MSc in Information and Communication Sciences, Universidad Distrital, since 2026",
                  "Undergrad at Universidad Distrital",
                  "Sites for GLUD, the university's free-software group: SLUD 2024, GNUBIES"]),
    ("Work", ["AI engineer, Doctorate in Engineering, Universidad Distrital (Internet Inteligente Distrital)",
              "Software contractor at IGAC",
              "Client apps since 2021: web, mobile, AR and data",
              "Hackathons: Platanus Hack 26, PNUD 2026, Credicorp Value Finders, RENATA 2026"]),
]
SHELVES = [  # prefix, label, colour (the README banners use the same colours), link query
    ("pp-", "papers", "#F2CC60", "pp-"), ("rs-", "research", "#2BB3A3", "rs-"),
    ("mcic-", "master's", "#A371F7", "mcic-"), ("ud-", "undergrad", "#4C8DF6", "ud-"),
    ("hack-", "hackathons", "#F778BA", "hack-"), ("work-", "clients", "#E0823D", "work-"),
    ("lab-", "practice", "#3FB950", "lab-"), ("named", "products", "#D29922", ""),
]
FOLDER = """
ooo......
ooooooooo
o.......o
o.......o
o.......o
ooooooooo
"""


def about(theme: str) -> str:
    """A second card in the same dress: a prompt, a short bio, then three columns of paths."""
    card, accent, dots, value = THEMES[theme]
    w = round(2 * PAD + 2 * COLS * CW + GAP)
    per = int((w - 2 * PAD - 2 * GAP) / 3 / CW)  # characters per column
    bio = textwrap.wrap(BIO, int((w - 2 * PAD) / CW))
    y = PAD + 22
    out = [f'<text x="{PAD}" y="{y}"><tspan fill="{accent}">carlos@fozzy3</tspan><tspan fill="{dots}">:</tspan>'
           f'<tspan fill="{value}">~$ cat about.md</tspan></text>']
    out += [f'<text x="{PAD}" y="{y + (i + 2) * LH}" fill="{value}">{escape(t)}</text>' for i, t in enumerate(bio)]
    top, rows = y + (len(bio) + 3) * LH, 0
    for c, (title, items) in enumerate(PATHS):
        x, r = PAD + c * (per * CW + GAP), 0
        out.append(f'<text x="{x}" y="{top}"><tspan fill="{value}">- {title}</tspan>'
                   f'<tspan fill="{dots}"> {"─" * (per - len(title) - 3)}</tspan></text>')
        for item in items:
            for k, line in enumerate(textwrap.wrap(item, per - 2)):
                r += 1
                mark = f'<tspan fill="{dots}">. </tspan>' if k == 0 else "  "
                out.append(f'<text x="{x}" y="{top + r * LH}">{mark}<tspan fill="{value}">{escape(line)}</tspan></text>')
        rows = max(rows, r)
    h = round(top + rows * LH + PAD + 6)
    font = b64encode((HERE / "fonts" / "jetbrainsmono-regular.woff2").read_bytes()).decode()
    return "".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
        f'aria-label="About Carlos Mora. {escape(BIO)}">',
        f'<style>@font-face{{font-family:J;src:url(data:font/woff2;base64,{font})}}'
        f'text{{font-family:J,ui-monospace,SFMono-Regular,Consolas,monospace;font-size:{FS}px;white-space:pre;'
        'font-variant-ligatures:none}</style>',
        f'<rect width="{w}" height="{h}" rx="12" fill="{card}"/>', *out, "</svg>"])


def shelf(prefix: str, label: str, colour: str) -> str:
    """A small clickable tile per repo prefix: pixel folder, prefix, what it holds. Same on both themes."""
    ink = "#0D1117"
    bold = b64encode((HERE / "fonts" / "jetbrainsmono-bold.woff2").read_bytes()).decode()
    cells = "".join(f'<rect x="{x}" y="{y}" width="1" height="1"/>'
                    for y, row in enumerate(sp.grid(FOLDER)) for x, ch in enumerate(row) if ch == "o")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="124" height="44" viewBox="0 0 124 44" role="img" '
            f'aria-label="{escape(prefix)} {escape(label)}"><style>@font-face{{font-family:B;'
            f'src:url(data:font/woff2;base64,{bold})}}text{{font-family:B,ui-monospace,monospace}}</style>'
            f'<rect width="124" height="44" rx="8" fill="{colour}"/>'
            f'<g transform="translate(12 13) scale(3)" fill="{ink}" shape-rendering="crispEdges">{cells}</g>'
            f'<text x="48" y="21" font-size="15" fill="{ink}">{escape(prefix)}</text>'
            f'<text x="48" y="35" font-size="10" fill="{ink}" opacity=".72">{escape(label)}</text></svg>')


if __name__ == "__main__":
    out = Path(sys.argv[1])
    art = frames()
    for theme in THEMES:
        (out / f"{theme}.svg").write_text(svg(theme, art))
        (out / f"about-{theme}.svg").write_text(about(theme))
    for prefix, label, colour, _ in SHELVES:
        (out / f"shelf-{label.replace(chr(39), '')}.svg").write_text(shelf(prefix, label, colour))
