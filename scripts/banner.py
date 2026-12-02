"""A README banner shared by all of Fozzy3's projects: dark card, bold name, one-line tagline, the project's colour.

Usage: python banner.py OUT.svg --name Stegora --tagline "Provenance marks inside the pixels" --accent "#8B5CF6" \
           [--label "platanus-hack / team-12"] [--tags "Python · FastAPI · Docker"]
Stdlib only. The fonts are embedded, so the banner looks the same on GitHub in both themes.
"""
import argparse
from base64 import b64encode
from pathlib import Path
from xml.sax.saxutils import escape

FONTS = Path(__file__).parent / "fonts"
W, H = 1280, 320


def dots(accent: str) -> str:
    """A dot grid on the right that fades toward the text."""
    out = []
    for gx in range(30):
        for gy in range(13):
            x, y = 760 + gx * 18, 34 + gy * 22
            t = gx / 29
            if (gx * 7 + gy * 3) % 11 == 0:  # ponytail: a fixed scatter of larger dots, no randomness
                out.append(f'<circle cx="{x}" cy="{y}" r="3.2" fill="{accent}" opacity="{0.25 + 0.6 * t:.2f}"/>')
            else:
                out.append(f'<circle cx="{x}" cy="{y}" r="1.4" fill="{accent}" opacity="{0.06 + 0.3 * t:.2f}"/>')
    return "".join(out)


def banner(name: str, tagline: str, accent: str, label: str = "", tags: str = "") -> str:
    bold = b64encode((FONTS / "jetbrainsmono-bold.woff2").read_bytes()).decode()
    regular = b64encode((FONTS / "jetbrainsmono-regular.woff2").read_bytes()).decode()
    size = 76 if len(name) <= 14 else 60
    return "".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        f'aria-label="{escape(name)}: {escape(tagline)}">',
        f'<style>@font-face{{font-family:B;src:url(data:font/woff2;base64,{bold})}}'
        f'@font-face{{font-family:R;src:url(data:font/woff2;base64,{regular})}}'
        '.b{font-family:B,ui-monospace,monospace}.r{font-family:R,ui-monospace,monospace}</style>',
        f'<defs><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="#0D1117"/>'
        f'<stop offset="1" stop-color="{accent}" stop-opacity=".16"/></linearGradient>'
        f'<clipPath id="c"><rect width="{W}" height="{H}" rx="16"/></clipPath></defs>',
        f'<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="#0D1117"/>'
        f'<rect width="{W}" height="{H}" fill="url(#g)"/>{dots(accent)}</g>',
        f'<rect x="64" y="70" width="44" height="6" rx="3" fill="{accent}"/>',
        f'<text class="r" x="124" y="79" font-size="18" fill="#7D8590">{escape(label)}</text>' if label else "",
        f'<text class="b" x="64" y="{150 + size // 3}" font-size="{size}" fill="#F0F6FC">{escape(name)}</text>',
        f'<text class="r" x="66" y="{214 + size // 6}" font-size="24" fill="#C9D1D9">{escape(tagline)}</text>',
        f'<text class="r" x="66" y="{262 + size // 6}" font-size="17" fill="{accent}">{escape(tags)}</text>' if tags else "",
        "</svg>"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out")
    p.add_argument("--name", required=True)
    p.add_argument("--tagline", required=True)
    p.add_argument("--accent", required=True)
    p.add_argument("--label", default="")
    p.add_argument("--tags", default="")
    a = p.parse_args()
    Path(a.out).write_text(banner(a.name, a.tagline, a.accent, a.label, a.tags))
