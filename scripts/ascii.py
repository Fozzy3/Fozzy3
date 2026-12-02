"""Tux and a fox playing beach volleyball at sunset, in dense colored ASCII, beside an about card.

Usage: uv run --with pillow python ascii.py OUT_DIR   ->  OUT_DIR/ascii.svg
Each frame is painted as a picture first, then turned into characters; the picture, shrunk to one pixel
per character, is the fill that colors that frame's text.
"""
import random
import sys
from base64 import b64encode
from io import BytesIO
from math import cos, pi, radians, sin
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageChops, ImageDraw, ImageFilter

W, H = 1180, 600
FS, CW, LH = 7, 4.2, 7.4  # scene text: size, cell width (0.6 em), line height
COLS, ROWS = 128, 66  # 538 x 488 px
SX, SY = 40, 50  # scene origin: left edge, baseline of the first row
PW, PH = 800, 740  # the painting
CROP = (115, 195, 685, 195 + round(570 * ROWS * LH / (COLS * CW)))  # camera: close on the players, same aspect as the grid
BG, INK, ORANGE, KEY = "#0B0B0C", "#E8E2D6", "#FF8A1F", "#C9853F"
SPARSE = " .,:;-~=+*"  # backdrop glyphs: light, so the figures stand out
RAMP = " .'`^,:;Il!i~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"
NBSP = " "
N, DT = 24, 0.08  # frames per rally, seconds per frame

HORIZON, SHORE, GROUND = 430, 520, 655
TUX_X, FOX_X, NET_X, SUN_X = 215, 548, 375, 260
HIT_TUX, HIT_FOX = (TUX_X + 10, 300), (FOX_X - 70, 292)  # just above each hopping head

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


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def oval(cx, cy, rx, ry, angle=0, n=48):
    """An ellipse as a polygon, so it can be rotated."""
    a = radians(angle)
    return [(cx + rx * cos(t) * cos(a) - ry * sin(t) * sin(a), cy + rx * cos(t) * sin(a) + ry * sin(t) * cos(a))
            for t in (2 * pi * i / n for i in range(n))]


def backdrop(i) -> Image.Image:
    """Sky, setting sun, sea with moving swell, sand."""
    img = Image.new("RGB", (PW, PH))
    d = ImageDraw.Draw(img)
    top, low = (10, 16, 30), (58, 74, 104)
    for y in range(HORIZON):
        d.line([(0, y), (PW, y)], fill=mix(top, low, (y / HORIZON) ** 1.6))
    for k in range(8, 0, -1):  # a small setting sun with its glow, behind Tux so his dark shape reads
        r = 44 + k * 9
        d.ellipse([SUN_X - r, HORIZON - r + 20, SUN_X + r, HORIZON + r + 20],
                  fill=mix((255, 200, 110), mix(top, low, .9), k / 8))
    d.ellipse([SUN_X - 44, HORIZON - 24, SUN_X + 44, HORIZON + 64], fill=(255, 222, 140))
    rnd = random.Random(5)
    for _ in range(40):
        x, y = rnd.randrange(PW), rnd.randrange(HORIZON - 120)
        if (x + i * 7) % 5:  # twinkle
            d.ellipse([x - 3, y - 4, x + 3, y + 4], fill=(230, 230, 255))
    d.rectangle([0, HORIZON, PW, SHORE], fill=(22, 58, 82))
    for y in range(HORIZON + 10, SHORE, 16):
        for x in range(-80, PW, 80):
            x0 = x + (i * 6 + y * 3) % 80
            d.line([(x0, y), (x0 + 34, y)], fill=(90, 150, 180), width=4)
    d.rectangle([0, SHORE, PW, PH], fill=(122, 94, 60))  # dark sand: fine grain, the players stay on top
    for x in range(-60, PW, 60):  # foam
        x0 = x + (i * 4) % 60
        d.line([(x0, SHORE + 4), (x0 + 30, SHORE + 4)], fill=(240, 236, 220), width=6)
    for _ in range(900):
        x, y = rnd.randrange(PW), rnd.randrange(SHORE + 10, PH)
        d.point((x, y), fill=(190, 150, 98))
    return img


def tux(d, m, x, lift, flap):
    """Tux facing the net: body, belly, eyes, beak, flippers (raised when he strikes), feet."""
    g = GROUND - lift
    char, white, yellow = (64, 70, 82), (244, 242, 236), (245, 180, 30)
    for layer, col in ((d, None), (m, 255)):
        paint = lambda shape, c, layer=layer, col=col: layer.polygon(shape, fill=col or c)  # noqa: E731
        paint(oval(x - 70, g - 150, 24, 72, 25 - flap), char)
        paint(oval(x + 72, g - 150, 24, 72, -25 + flap), char)
        paint(oval(x, g - 120, 88, 122), char)
        paint(oval(x + 4, g - 245, 64, 60), char)
        paint(oval(x + 14, g - 100, 62, 94), white)
        paint(oval(x - 32, g - 6, 44, 16), yellow)
        paint(oval(x + 50, g - 6, 44, 16), yellow)
        paint(oval(x - 10, g - 258, 15, 22), white)
        paint(oval(x + 26, g - 258, 15, 22), white)
        paint(oval(x - 6, g - 254, 6, 9), (20, 20, 24))
        paint(oval(x + 30, g - 254, 6, 9), (20, 20, 24))
        paint(oval(x + 14, g - 222, 34, 14), yellow)


def fox(d, m, x, lift, wag):
    """The fox facing the net: tail with a white tip, body, white chest, dark socks, head, ears."""
    g = GROUND - lift
    orange, dark, white, cream = (236, 112, 38), (46, 28, 20), (246, 240, 228), (255, 200, 150)
    for layer, col in ((d, None), (m, 255)):
        paint = lambda shape, c, layer=layer, col=col: layer.polygon(shape, fill=col or c)  # noqa: E731
        a, cx, cy = 12 + wag, x + 95, g - 150  # tail up over the back
        paint(oval(cx, cy, 44, 104, a), orange)
        paint(oval(cx + 78 * sin(radians(a)), cy - 78 * cos(radians(a)), 34, 34, a), white)  # tip, at the tail's end
        paint(oval(x + 30, g - 100, 100, 58), orange)
        for lx in (x - 40, x - 8, x + 80, x + 108):
            paint([(lx - 11, g - 70), (lx + 11, g - 70), (lx + 11, g), (lx - 11, g)], orange)
            paint([(lx - 11, g - 34), (lx + 11, g - 34), (lx + 11, g), (lx - 11, g)], dark)
        paint(oval(x - 42, g - 118, 38, 50), white)
        paint(oval(x - 48, g - 170, 40, 46, 20), orange)
        paint(oval(x - 70, g - 205, 52, 48), orange)
        paint([(x - 104, g - 218), (x - 165, g - 186), (x - 104, g - 172)], orange)
        paint([(x - 112, g - 196), (x - 165, g - 186), (x - 104, g - 172), (x - 60, g - 180)], white)
        paint(oval(x - 163, g - 188, 9, 9), dark)
        for ex, tilt in ((x - 96, -12), (x - 44, 10)):
            paint([(ex - 22, g - 236), (ex + 22, g - 236), (ex + tilt, g - 310)], orange)
            paint([(ex - 10, g - 240), (ex + 10, g - 240), (ex + tilt * .9, g - 290)], cream)
            paint([(ex + tilt - 8, g - 292), (ex + tilt + 8, g - 292), (ex + tilt, g - 310)], dark)
        paint(oval(x - 92, g - 212, 7, 10), dark)


def net(d, m):
    for layer, col in ((d, None), (m, 255)):
        layer.rectangle([NET_X - 5, 330, NET_X + 5, GROUND], fill=col or (200, 196, 186))
        layer.rectangle([NET_X - 60, 330, NET_X + 60, 342], fill=col or (246, 244, 236))
    for y in range(350, 440, 14):
        d.line([(NET_X - 58, y), (NET_X + 58, y)], fill=(170, 170, 160), width=2)
    for x in range(NET_X - 56, NET_X + 60, 14):
        d.line([(x, 342), (x, 436)], fill=(170, 170, 160), width=2)
    m.rectangle([NET_X - 58, 342, NET_X + 58, 436], fill=255)


def texture(d, mask, i, tux_up):
    """Fur strokes on the fox and a sheen on Tux, so a flat colour turns into varied glyphs."""
    rnd = random.Random(11)
    for _ in range(420):
        x, y = rnd.randrange(FOX_X - 190, FOX_X + 200), rnd.randrange(GROUND - 320, GROUND)
        if mask.getpixel((x, y)) and d.im.getpixel((x, y))[0] > 200 and d.im.getpixel((x, y))[2] < 90:
            dx, dy = rnd.choice([(10, 4), (12, -3), (8, 6)])
            d.line([(x, y), (x + dx, y + dy)], fill=rnd.choice([(200, 84, 24), (255, 150, 70)]), width=3)
    for k in range(8 * (not tux_up), 0, -1):  # sheen on the crown of Tux's head (not while he hops)
        r = k * 3
        d.ellipse([TUX_X - 26 - r, GROUND - 282 - r * .7, TUX_X - 26 + r, GROUND - 282 + r * .7],
                  fill=mix((64, 70, 82), (150, 160, 178), 1 - k / 8))


def ball_at(t):
    (x0, y0), (x1, y1) = HIT_TUX, HIT_FOX
    return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t - 380 * t * (1 - t)


def paint(i) -> tuple[Image.Image, Image.Image]:
    """Frame i of the rally: the ball flies to the fox and back; whoever strikes it hops."""
    half = N // 2
    t = i / (half - 1) if i < half else 1 - (i - half) / (half - 1)
    img, mask = backdrop(i), Image.new("L", (PW, PH))
    d, m = ImageDraw.Draw(img), ImageDraw.Draw(mask)
    net(d, m)
    strike_t, strike_f = t < .1, t > .9
    tux(d, m, TUX_X, 26 if strike_t else 0, 60 if strike_t else 0)
    fox(d, m, FOX_X, 26 if strike_f else 0, 14 * sin(2 * pi * i / 8))
    for back, alpha in ((2, .35), (1, .6)):  # trail
        j = i - back
        if j >= 0 and (j < half) == (i < half):
            tj = j / (half - 1) if j < half else 1 - (j - half) / (half - 1)
            bx, by = ball_at(tj)
            d.ellipse([bx - 10, by - 10, bx + 10, by + 10], fill=mix((40, 40, 60), (255, 120, 80), alpha))
    texture(d, mask, i, strike_t)
    bx, by = ball_at(t)
    for layer, col in ((d, (255, 92, 60)), (m, 255)):
        layer.ellipse([bx - 20, by - 20, bx + 20, by + 20], fill=col)
    d.ellipse([bx - 8, by - 14, bx + 4, by - 4], fill=(255, 236, 220))
    return img, mask


def to_ascii(img, mask) -> tuple[list[str], Image.Image]:
    """Figures in the full dense ramp, shaded rounder toward their middle; the backdrop in light glyphs only."""
    edges = img.convert("L").filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 40 else 0)
    ink = Image.composite(Image.new("RGB", img.size, (12, 12, 14)), img, ImageChops.multiply(edges, mask))
    lit = ImageChops.multiply(ink, Image.merge("RGB", [mask.filter(ImageFilter.GaussianBlur(22)).point(
        lambda v: 150 + v * 105 // 255)] * 3))
    img = Image.composite(lit, img, mask)
    img, mask = img.crop(CROP), mask.crop(CROP)
    small, sm = img.resize((COLS, ROWS), Image.BOX), mask.resize((COLS, ROWS), Image.BOX)
    rows = []
    for r in range(ROWS):
        line = ""
        for c in range(COLS):
            red, green, blue = small.getpixel((c, r))
            lum = (0.2126 * red + 0.7152 * green + 0.0722 * blue) / 255
            if sm.getpixel((c, r)) > 128:  # figures: the whole ramp, so linework reads as light glyphs
                line += RAMP[max(6, round(lum ** .85 * (len(RAMP) - 1)))]
            else:
                line += SPARSE[round(lum ** 2 * (len(SPARSE) - 1))]
        rows.append(line)
    return rows, small


def frame_svg(i, rows, colours) -> tuple[str, str]:
    buf = BytesIO()
    lift = colours.point(lambda v: min(255, round(v * 1.25 + 18)))  # characters cover part of a cell: brighten
    lift.quantize(96).save(buf, "PNG", optimize=True)
    w, h = COLS * CW, ROWS * LH
    pattern = (f'<pattern id="p{i}" patternUnits="userSpaceOnUse" x="{SX}" y="{SY - LH * .8:.1f}" width="{w}" '
               f'height="{h:.1f}"><image width="{w}" height="{h:.1f}" preserveAspectRatio="none" '
               f'style="image-rendering:pixelated" href="data:image/png;base64,{b64encode(buf.getvalue()).decode()}"/>'
               '</pattern>')
    text = "".join(f'<tspan x="{SX}" y="{SY + r * LH:.1f}">{escape(line).replace(" ", NBSP)}</tspan>'
                   for r, line in enumerate(rows))
    return pattern, f'<text font-size="{FS}" fill="url(#p{i})">{text}</text>'


def scene() -> tuple[str, str]:
    T, defs, groups = N * DT, [], []
    for i in range(N):
        pattern, text = frame_svg(i, *to_ascii(*paint(i)))
        defs.append(pattern)
        kt = f"0;{i / N:.4f};{(i + 1) / N:.4f}" if i else f"0;{1 / N:.4f}"
        vals = "0;1;0" if i else "1;0"
        groups.append(f'<g opacity="0"><animate attributeName="opacity" values="{vals}" keyTimes="{kt}" '
                      f'calcMode="discrete" dur="{T:.2f}s" repeatCount="indefinite"/>{text}</g>')
    return "".join(defs), "".join(groups)


def terminal(x, y) -> tuple[str, str]:
    """The about card: the command typed one character at a time, its output shown line by line."""
    fs, cw, lh = 16, 9.6, 27
    clips, o, t = [], [], 1.2
    s = "cat about.txt"
    n = len(s) + 2
    steps = ";".join(f"{k * cw:.1f}" for k in range(n + 1))
    clips.append(f'<clipPath id="c0"><rect x="{x}" y="{y - fs}" height="{lh}" width="0">'
                 f'<animate attributeName="width" values="{steps}" calcMode="discrete" begin="{t:.2f}s" '
                 f'dur="{n * .06:.2f}s" fill="freeze"/></rect></clipPath>')
    o.append(f'<text x="{x}" y="{y}" font-size="{fs}" clip-path="url(#c0)">'
             f'<tspan fill="{ORANGE}">$ </tspan><tspan fill="{INK}">{s}</tspan></text>')
    t += n * .06 + .2
    for k, (key, value) in enumerate(ABOUT):
        o.append(f'<text x="{x}" y="{y + (k + 1) * lh}" font-size="{fs}" opacity="0">'
                 f'<tspan fill="{KEY}">{key.ljust(7).replace(" ", NBSP)}</tspan>'
                 f'<tspan fill="{INK}">{escape(value)}</tspan>'
                 f'<set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/></text>')
        t += .1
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
    bx, by = 624, 92
    clips, term = terminal(bx, by + 6 * BLH + 52)
    patterns, frames = scene()
    font = b64encode((Path(__file__).parent / "fonts" / "jetbrainsmono.woff2").read_bytes()).decode()
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        'aria-label="Fozzy3. Tux the Linux penguin and a fox play beach volleyball at sunset in ASCII, beside a '
        'terminal: Carlos Mora, software developer, AI and data, researcher; AI lead at Internet Inteligente '
        'Distrital; MSc in Information and Communication Sciences; software contractor at IGAC; Bogotá, Colombia.">',
        f'<style>@font-face{{font-family:J;src:url(data:font/woff2;base64,{font})}}'
        f'text{{font-family:J,ui-monospace,monospace;white-space:pre}}'
        f'.b{{font-size:15px;fill:{ORANGE}}}.s{{font-size:15px;fill:#6E3B12}}</style>',
        f'<defs>{patterns}{clips}<pattern id="crt" width="4" height="4" patternUnits="userSpaceOnUse">'
        '<rect width="4" height="2" fill="#000" opacity=".1"/></pattern>'
        f'<clipPath id="bn"><rect x="{bx}" y="{by - 20}" height="140" width="0">'
        '<animate attributeName="width" from="0" to="480" begin=".2s" dur=".9s" fill="freeze"/></rect></clipPath>'
        '</defs>',
        f'<rect width="{W}" height="{H}" rx="14" fill="{BG}"/>',
        frames,
        f'<g clip-path="url(#bn)">{banner(bx, by)}</g>',
        term,
        f'<rect width="{W}" height="{H}" rx="14" fill="url(#crt)"/>',
        "</svg>"])


if __name__ == "__main__":
    (Path(sys.argv[1]) / "ascii.svg").write_text(svg())
