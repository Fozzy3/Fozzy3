"""Draw the profile as the back of a flight jacket covered in embroidered mission patches.

Usage: python jacket.py OUT_DIR   ->  OUT_DIR/jacket.svg
"""
import sys
from base64 import b64encode
from math import cos, pi, radians, sin
from pathlib import Path

W, H = 1200, 1060
OLIVE, ORANGE, CREAM = "#5B5233", "#FF8A1F", "#EFE6D2"
BLACK, RED, YELLOW, STEEL, NAVY = "#17150F", "#C3342B", "#E9C33B", "#A3B6C2", "#24405C"
FONTS = Path(__file__).parent / "fonts"


def fonts() -> str:
    """Archivo (OFL, fonts/OFL.txt) embedded, since an SVG shown as an image cannot fetch fonts."""
    face = lambda n: (  # noqa: E731
        f"@font-face{{font-family:{n[0].upper()};src:url(data:font/woff2;base64,"
        f"{b64encode((FONTS / f'archivo-{n}.woff2').read_bytes()).decode()})}}")
    return f"<style>{face('display')}{face('text')}</style>"


DEFS = """<defs>
<pattern id="satin" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="rotate(38)">
  <line x1="0" y1="0" x2="0" y2="4" stroke="#000" stroke-opacity=".2" stroke-width="1.3"/></pattern>
<pattern id="twill" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)">
  <line x1="0" y1="0" x2="0" y2="6" stroke="#000" stroke-opacity=".12" stroke-width="2"/></pattern>
<filter id="grain"><feTurbulence type="fractalNoise" baseFrequency="1.2" numOctaves="2" seed="7"/>
  <feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .32 0"/></filter>
<filter id="lift" x="-20%" y="-20%" width="140%" height="150%">
  <feDropShadow dx="0" dy="7" stdDeviation="6" flood-color="#000" flood-opacity=".5"/></filter>
<clipPath id="visor"><ellipse cx="0" cy="0" rx="58" ry="46"/></clipPath>
</defs>"""


def text(x, y, s, size, fill, font="D", extra=""):
    return (f'<text x="{x}" y="{y}" font-family="{font},sans-serif" font-size="{size}" fill="{fill}" '
            f'text-anchor="middle" {extra}>{s}</text>')


def patch(shape, fill, edge, inside="", rot=0, cx=0, cy=0):
    """One embroidered patch: lifted off the fabric, satin-stitched fill, overlocked (merrowed) edge."""
    return (f'<g transform="rotate({rot} {cx} {cy})"><g filter="url(#lift)">{shape.format(f'fill="{fill}"')}</g>'
            f'{shape.format('fill="url(#satin)"')}'
            f'{shape.format(f'fill="none" stroke="{edge}" stroke-width="11"')}'
            f'{shape.format('fill="none" stroke="#000" stroke-opacity=".35" stroke-width="11" stroke-dasharray="1.4 2.6"')}'
            f'{inside}</g>')


def star(x, y, r, fill, twinkle=None):
    pts = " ".join(f"{x + (r if i % 2 == 0 else r * .42) * sin(i * pi / 5):.1f},"
                   f"{y - (r if i % 2 == 0 else r * .42) * cos(i * pi / 5):.1f}" for i in range(10))
    anim = (f'<animate attributeName="opacity" values="1;.25;1" dur="{twinkle}s" repeatCount="indefinite"/>'
            if twinkle else "")
    return f'<polygon points="{pts}" fill="{fill}">{anim}</polygon>'


def mission(cx, cy):
    """The big patch: the helmet from the avatar, the callsign around the ring."""
    r = 232
    ring = f'M{cx - r + 44},{cy} a{r - 44},{r - 44} 0 1,1 {2 * (r - 44)},0 a{r - 44},{r - 44} 0 1,1 {-2 * (r - 44)},0'
    hx, hy = cx, cy - 8
    helmet = (f'<circle cx="{hx}" cy="{hy}" r="84" fill="{STEEL}"/><circle cx="{hx}" cy="{hy}" r="84" fill="url(#satin)"/>'
              f'<rect x="{hx - 62}" y="{hy + 66}" width="124" height="30" rx="10" fill="{CREAM}"/>'
              f'<rect x="{hx - 62}" y="{hy + 66}" width="124" height="30" rx="10" fill="url(#satin)"/>'
              f'<g transform="translate({hx + 14} {hy + 2}) rotate(-14)">'
              f'<ellipse rx="58" ry="46" fill="{BLACK}"/>'
              f'<g clip-path="url(#visor)"><rect x="-90" y="-60" width="18" height="120" fill="{CREAM}" opacity=".55" '
              'transform="skewX(-20)"><animate attributeName="x" values="-90;-90;90" keyTimes="0;.8;1" dur="6s" '
              'repeatCount="indefinite"/></rect></g>'
              f'<path d="M-40,-22 q18,-20 46,-22" fill="none" stroke="{CREAM}" stroke-width="5" stroke-linecap="round" opacity=".8"/></g>'
              f'<circle cx="{hx - 66}" cy="{hy + 14}" r="10" fill="{RED}"/>'
              f'<rect x="{hx - 58}" y="{hy - 66}" width="26" height="38" rx="3" fill="{YELLOW}" '
              f'transform="rotate(-32 {hx - 45} {hy - 47})"/>')
    stars = (star(cx - 118, cy - 70, 14, CREAM, 2.2) + star(cx + 122, cy - 84, 10, CREAM, 3.1)
             + star(cx + 112, cy + 66, 12, CREAM, 2.7) + star(cx - 104, cy + 80, 8, CREAM, 3.6))
    inside = (f'<circle cx="{cx}" cy="{cy}" r="{r - 72}" fill="{ORANGE}"/>'
              f'<circle cx="{cx}" cy="{cy}" r="{r - 72}" fill="url(#satin)"/>'
              f'<path id="ring" d="{ring}" fill="none"/>'
              f'<text font-family="D,sans-serif" font-size="34" fill="{CREAM}" letter-spacing="3">'
              f'<textPath href="#ring" textLength="{2 * pi * (r - 44) * .985:.0f}" lengthAdjust="spacing">'
              'FOZZY3 · SOFTWARE · AI &amp; DATA · RESEARCH · BOGOTÁ ·</textPath></text>'
              + stars + helmet + text(cx, cy + 136, "4.6°N 74.1°W", 20, BLACK, "T"))
    return patch(f'<circle cx="{cx}" cy="{cy}" r="{r}" {{}}/>', BLACK, BLACK, inside, -4, cx, cy)


def tape(x, y, w, h, fill, label, color, size, rot=0, font="D"):
    shape = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" {{}}/>'
    return patch(shape, fill, fill, text(x + w / 2, y + h / 2 + size * .36, label, size, color, font), rot,
                 x + w / 2, y + h / 2)


def shield(cx, cy):
    """AI lead: a small network sewn on a shield."""
    s = f'<path d="M{cx - 110},{cy - 120} h220 v120 q0,110 -110,150 q-110,-40 -110,-150 z" {{}}/>'
    nodes = [(-60, -70), (0, -90), (60, -70), (-35, -10), (35, -10), (0, 45)]
    links = [(0, 3), (1, 3), (1, 4), (2, 4), (3, 5), (4, 5), (3, 4), (0, 1), (1, 2)]
    net = "".join(f'<line x1="{cx + nodes[a][0]}" y1="{cy + nodes[a][1]}" x2="{cx + nodes[b][0]}" '
                  f'y2="{cy + nodes[b][1]}" stroke="{CREAM}" stroke-width="5"/>' for a, b in links)
    net += "".join(f'<circle cx="{cx + x}" cy="{cy + y}" r="11" fill="{ORANGE}"/>' for x, y in nodes)
    return patch(s, NAVY, CREAM, net + text(cx, cy + 108, "AI LEAD", 40, CREAM), -7, cx, cy)


def hexagon(cx, cy):
    """Builder: the web and the apps."""
    r = 140
    pts = " ".join(f"{cx + r * cos(radians(60 * i)):.1f},{cy + r * sin(radians(60 * i)):.1f}" for i in range(6))
    inside = text(cx, cy + 22, "&lt;/&gt;", 92, CREAM) + text(cx, cy + 80, "BUILDER", 30, YELLOW)
    return patch(f'<polygon points="{pts}" {{}}/>', RED, BLACK, inside, 6, cx, cy)


def caution(cx, cy):
    """Data: the avatar's trefoil, redrawn as a warning about data."""
    s = f'<path d="M{cx},{cy - 150} L{cx + 160},{cy + 120} L{cx - 160},{cy + 120} z" stroke-linejoin="round" {{}}/>'
    blades = "".join(
        f'<path d="M{cx},{cy + 10} L{cx + 70 * cos(radians(a - 30)):.1f},{cy + 10 + 70 * sin(radians(a - 30)):.1f} '
        f'A70,70 0 0,1 {cx + 70 * cos(radians(a + 30)):.1f},{cy + 10 + 70 * sin(radians(a + 30)):.1f} z" fill="{BLACK}"/>'
        for a in (-90, 30, 150))
    inside = (blades + f'<circle cx="{cx}" cy="{cy + 10}" r="16" fill="{YELLOW}"/>'
              f'<circle cx="{cx}" cy="{cy + 10}" r="10" fill="{BLACK}"/>' + text(cx, cy + 106, "DATA", 34, BLACK))
    return patch(s, YELLOW, BLACK, inside, -3, cx, cy)


def research(cx, cy):
    """Research: an orbit around the degree."""
    inside = (f'<ellipse cx="{cx}" cy="{cy}" rx="104" ry="38" fill="none" stroke="{ORANGE}" stroke-width="6" '
              f'transform="rotate(-20 {cx} {cy})"/>'
              f'<circle cx="{cx + 92}" cy="{cy - 42}" r="12" fill="{RED}"/>'
              + text(cx, cy + 18, "MSc", 64, BLACK) + text(cx, cy + 66, "RESEARCH", 22, BLACK, "T", 'letter-spacing="2"'))
    return patch(f'<circle cx="{cx}" cy="{cy}" r="128" {{}}/>', CREAM, BLACK, inside, 9, cx, cy)


def flag(x, y):
    """Colombia: yellow half, blue, red."""
    stripes = (f'<rect x="{x}" y="{y + 48}" width="150" height="24" fill="#2B4FA2"/>'
               f'<rect x="{x}" y="{y + 72}" width="150" height="24" fill="{RED}"/>')
    return patch(f'<rect x="{x}" y="{y}" width="150" height="96" rx="4" {{}}/>', YELLOW, BLACK, stripes, -5,
                 x + 75, y + 48)


def spade(cx, cy):
    """The ace from the avatar's helmet."""
    s = (f'<path d="M{cx},{cy - 34} C{cx + 10},{cy - 14} {cx + 38},{cy - 4} {cx + 30},{cy + 14} '
         f'C{cx + 24},{cy + 28} {cx + 8},{cy + 26} {cx + 4},{cy + 16} L{cx + 12},{cy + 36} L{cx - 12},{cy + 36} '
         f'L{cx - 4},{cy + 16} C{cx - 8},{cy + 26} {cx - 24},{cy + 28} {cx - 30},{cy + 14} '
         f'C{cx - 38},{cy - 4} {cx - 10},{cy - 14} {cx},{cy - 34} z" fill="{BLACK}"/>')
    return patch(f'<circle cx="{cx}" cy="{cy}" r="58" {{}}/>', CREAM, BLACK, s, 12, cx, cy)


def svg() -> str:
    tools = ["PYTHON", "TYPESCRIPT", "SQL", "PYTORCH", "ASTRO", "DOCKER"]
    widths = [150, 200, 90, 160, 130, 150]
    x, tabs = 70, []
    for i, (t, w) in enumerate(zip(tools, widths)):
        tabs.append(tape(x, 960, w, 50, BLACK, t, CREAM if i % 2 else ORANGE, 22, (-2, 1.5, -1, 2, -1.5, 1)[i], "T"))
        x += w + 22
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        'aria-label="Carlos Mora, Fozzy3: software developer, AI and data, researcher, Bogotá. A flight jacket '
        'covered in embroidered patches.">', fonts(), DEFS,
        f'<rect width="{W}" height="{H}" fill="{OLIVE}"/><rect width="{W}" height="{H}" fill="url(#twill)"/>',
        f'<rect width="{W}" height="{H}" filter="url(#grain)"/>',
        f'<rect x="22" y="22" width="{W - 44}" height="{H - 44}" rx="18" fill="none" stroke="{CREAM}" '
        'stroke-opacity=".35" stroke-width="2.5" stroke-dasharray="10 8"/>',
        tape(70, 84, 560, 124, BLACK, "CARLOS MORA", ORANGE, 80),
        tape(70, 234, 300, 78, ORANGE, "FOZZY3", BLACK, 56, -1.5),
        tape(70, 338, 560, 62, CREAM, "SOFTWARE · AI &amp; DATA · RESEARCH", BLACK, 27, 1, "T"),
        flag(84, 448), spade(330, 500),
        mission(888, 316),
        shield(190, 760), hexagon(480, 770), caution(770, 766), research(1040, 742),
        *tabs,
        "</svg>"])


if __name__ == "__main__":
    (Path(sys.argv[1]) / "jacket.svg").write_text(svg())
