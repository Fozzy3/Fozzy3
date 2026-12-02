"""The profile card: a pixel-art fox and penguin playing on top, the owner's info neofetch-style below.

Usage: python profile.py OUT_DIR   ->  OUT_DIR/dark.svg, OUT_DIR/light.svg (stdlib only)
"""
import sys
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
        ("Now", "AI lead @ Internet Inteligente Distrital"), ("Study", "MSc Information & Communication Sciences"),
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
        'researcher; AI lead at Internet Inteligente Distrital; MSc in Information and Communication Sciences; '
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


if __name__ == "__main__":
    art = frames()
    for theme in THEMES:
        (Path(sys.argv[1]) / f"{theme}.svg").write_text(svg(theme, art))
