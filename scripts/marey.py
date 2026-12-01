"""Draw the static assets: the animated Marey chart and the station headers.

Usage: python marey.py OUT_DIR   ->  marey-{theme}.svg, stop-{n}-{theme}.svg
"""
import sys
from pathlib import Path

from now import THEMES

FONT = 'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"'
W, H, X0, X1, Y0, Y1 = 720, 280, 96, 692, 236, 52  # card, then plot box (y grows upward in data)
DUR = 12  # seconds per loop
STOPS = ["south · sur", "", "", "", "", "", "north · norte"]

# (time 0-100, distance 0-10) vertices. B is held at a station; C catches it; the alarm fires
# at t=30, before the gap closes; C is held back at t=52 and the headway recovers.
TRIPS = [
    [(-45, 0), (5, 10)],
    [(-20, 0), (30, 10)],
    [(0, 0), (18, 3.6), (40, 5.2), (64, 10)],             # B: long dwell
    [(20, 0), (46, 5.2), (54, 5.6), (62, 6.4), (80, 10)],  # C: catches B, then held
    [(40, 0), (90, 10)],
    [(60, 0), (110, 10)],
    [(80, 0), (130, 10)],
]
ALARM_T = 30


def px(t, d):
    return X0 + (X1 - X0) * t / 100, Y0 - (Y0 - Y1) * d / 10


def clip(trip):
    """Cut a trip to the visible window 0 <= t <= 100."""
    out = []
    for (t1, d1), (t2, d2) in zip(trip, trip[1:]):
        for t in (t1, max(t1, 0), min(t2, 100), t2):
            if 0 <= t <= 100 and t1 <= t <= t2:
                out.append((t, d1 + (d2 - d1) * (t - t1) / (t2 - t1)))
    return sorted(set(out))


def at(trip, t):
    for (t1, d1), (t2, d2) in zip(trip, trip[1:]):
        if t1 <= t <= t2:
            return d1 + (d2 - d1) * (t - t1) / (t2 - t1)


def svg(theme) -> str:
    c = THEMES[theme]
    path = lambda pts: "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in (px(*p) for p in pts))  # noqa: E731
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" {FONT} '
         'role="img" aria-label="Marey chart: two buses close in, an alarm fires before they bunch, the gap recovers">',
         f'<defs><clipPath id="past"><rect x="{X0}" y="0" width="0" height="{H}">'
         f'<animate attributeName="width" from="0" to="{X1 - X0}" dur="{DUR}s" repeatCount="indefinite"/>'
         '</rect></clipPath></defs>',
         f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="10" fill="none" stroke="{c["line"]}"/>',
         f'<text x="{X0}" y="28" font-size="12" fill="{c["muted"]}" letter-spacing="1.5">'
         'BUS BUNCHING, SEEN BEFORE IT HAPPENS · AGRUPAMIENTO ANTICIPADO</text>']
    for i, name in enumerate(STOPS):  # station rows
        y = px(0, i * 10 / (len(STOPS) - 1))[1]
        o.append(f'<line x1="{X0}" x2="{X1}" y1="{y:.1f}" y2="{y:.1f}" stroke="{c["line"]}" stroke-dasharray="2 4"/>')
        o.append(f'<text x="{X0 - 8}" y="{y + 3:.1f}" font-size="9" fill="{c["muted"]}" text-anchor="end">'
                 f'{name}</text>')
    o.append(f'<text x="{X1}" y="{H - 14}" font-size="10" fill="{c["muted"]}" text-anchor="end">'
             'time · tiempo →</text>')
    for i, trip in enumerate(TRIPS):  # schedule ghost, then the past drawn by the moving clock
        hot = i in (2, 3)
        d = path(clip(trip))
        o.append(f'<path d="{d}" fill="none" stroke="{c["dot"]}" stroke-opacity=".22" stroke-width="1.5"/>')
        o.append(f'<path d="{d}" fill="none" stroke="{c["signal"] if hot else c["ink"]}" '
                 f'stroke-width="{2.4 if hot else 1.6}" clip-path="url(#past)"/>')
    cx, _ = px(ALARM_T, 0)
    cy = (px(0, at(TRIPS[2], ALARM_T))[1] + px(0, at(TRIPS[3], ALARM_T))[1]) / 2
    k0, k1 = ALARM_T / 100, (ALARM_T + 14) / 100  # visible window of the alarm, as loop fractions
    show = f'values="0;1;0" keyTimes="0;{k0};{k1}" calcMode="discrete" dur="{DUR}s" repeatCount="indefinite"'
    o.append(f'<g opacity="0"><animate attributeName="opacity" {show}/>'
             f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="6" fill="none" stroke="{c["signal"]}" stroke-width="2">'
             '<animate attributeName="r" values="6;22" dur="1.2s" repeatCount="indefinite"/>'
             '<animate attributeName="opacity" values="1;0" dur="1.2s" repeatCount="indefinite"/></circle>'
             f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.5" fill="{c["signal"]}"/>'
             f'<text x="{cx + 14:.1f}" y="{cy - 22:.1f}" font-size="11" fill="{c["signal"]}" font-weight="600">'
             'ALARM · ALARMA</text>'
             f'<text x="{cx + 14:.1f}" y="{cy - 9:.1f}" font-size="10" fill="{c["muted"]}">'
             'gap closing · la brecha se cierra</text></g>')
    o.append(f'<line x1="{X0}" x2="{X0}" y1="{Y1 - 8}" y2="{Y0 + 6}" stroke="{c["ink"]}" stroke-opacity=".5">'
             f'<animate attributeName="x1" from="{X0}" to="{X1}" dur="{DUR}s" repeatCount="indefinite"/>'
             f'<animate attributeName="x2" from="{X0}" to="{X1}" dur="{DUR}s" repeatCount="indefinite"/></line>')
    return "\n".join(o + ["</svg>"])


def stop(n, en, es, theme, last=False) -> str:
    c, w, h, y = THEMES[theme], 720, 44, 22
    end = (f'<line x1="{w - 9}" x2="{w - 9}" y1="{y - 8}" y2="{y + 8}" stroke="{c["ink"]}" stroke-width="3"/>'
           if last else "")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" {FONT} '
            f'role="img" aria-label="{en}">'
            f'<line x1="8" x2="{w - 8}" y1="{y}" y2="{y}" stroke="{c["line"]}" stroke-width="3"/>'
            f'<rect x="8" y="{y - 12}" width="{64 + 9.2 * len(f"{en} · {es}")}" height="24" fill="{c["bg"]}"/>'
            f'<circle cx="18" cy="{y}" r="7" fill="{c["bg"]}" stroke="{c["ink"]}" stroke-width="3"/>'
            f'<text x="36" y="{y + 5}" font-size="15" fill="{c["muted"]}">{n:02d}</text>'
            f'<text x="62" y="{y + 5}" font-size="15" fill="{c["ink"]}" font-weight="600">{en}'
            f'<tspan fill="{c["muted"]}" font-weight="400"> · {es}</tspan></text>{end}</svg>')


SECTIONS = [("About", "Sobre mí"), ("Work", "Trabajo"), ("Stack", "Herramientas"), ("Contact", "Contacto")]

if __name__ == "__main__":
    out = Path(sys.argv[1])
    for theme in THEMES:
        (out / f"marey-{theme}.svg").write_text(svg(theme))
        for n, (en, es) in enumerate(SECTIONS, 1):
            (out / f"stop-{n}-{theme}.svg").write_text(stop(n, en, es, theme, last=n == len(SECTIONS)))
