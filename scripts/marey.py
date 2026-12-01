"""Draw the hero: name, line, and an animated Marey chart where an alarm fires before two buses bunch.

Usage: python marey.py OUT_DIR   ->  OUT_DIR/hero.svg
"""
import sys
from pathlib import Path

from now import ACCENT, INK, PAPER, fonts

W, H, X0, X1, Y0, Y1 = 1200, 675, 72, 1128, 600, 400  # poster, then chart box (distance grows upward)
DUR = 12  # seconds per loop

# (time 0-100, distance 0-10) vertices. B is held at a station; C catches it; the alarm fires
# at t=30, before the gap closes; C is held back and the headway recovers.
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


def svg() -> str:
    path = lambda pts: "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in (px(*p) for p in pts))  # noqa: E731
    text = lambda x, y, s, size, font="T": (  # noqa: E731
        f'<text x="{x}" y="{y}" font-family="{font},sans-serif" font-size="{size}" fill="{INK}">{s}</text>')
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
         'aria-label="Carlos Mora. Buses arrive in pairs. I build the models that see it coming.">', fonts(),
         f'<defs><clipPath id="past"><rect x="{X0 - 4}" y="0" width="0" height="{H}">'
         f'<animate attributeName="width" from="0" to="{X1 - X0 + 8}" dur="{DUR}s" repeatCount="indefinite"/>'
         '</rect></clipPath></defs>',
         f'<rect width="{W}" height="{H}" fill="{ACCENT}"/>',
         text(62, 226, "Carlos Mora", 228, "D"),
         text(72, 290, "Buses arrive in pairs.", 40),
         text(72, 338, "I build the models that see it coming.", 40)]
    for i, trip in enumerate(TRIPS):  # the timetable as a ghost, then the past drawn by the moving clock
        hot = i in (2, 3)
        d = path(clip(trip))
        o.append(f'<path d="{d}" fill="none" stroke="{INK}" stroke-opacity=".16" stroke-width="3"/>')
        o.append(f'<path d="{d}" fill="none" stroke="{PAPER if hot else INK}" stroke-width="{5 if hot else 3}" '
                 'stroke-linecap="round" stroke-linejoin="round" clip-path="url(#past)"/>')
    cx, _ = px(ALARM_T, 0)
    cy = (px(0, at(TRIPS[2], ALARM_T))[1] + px(0, at(TRIPS[3], ALARM_T))[1]) / 2
    k0, k1 = ALARM_T / 100, (ALARM_T + 16) / 100  # the alarm's window, as loop fractions
    show = f'values="0;1;0" keyTimes="0;{k0};{k1}" calcMode="discrete" dur="{DUR}s" repeatCount="indefinite"'
    o.append(f'<g opacity="0"><animate attributeName="opacity" {show}/>'
             f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="10" fill="none" stroke="{PAPER}" stroke-width="4">'
             '<animate attributeName="r" values="10;44" dur="1.2s" repeatCount="indefinite"/>'
             '<animate attributeName="opacity" values="1;0" dur="1.2s" repeatCount="indefinite"/></circle>'
             f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="8" fill="{PAPER}"/></g>')
    o.append(f'<line x1="{X0}" x2="{X0}" y1="{Y1 - 12}" y2="{Y0 + 12}" stroke="{INK}" stroke-width="2">'
             f'<animate attributeName="x1" from="{X0}" to="{X1}" dur="{DUR}s" repeatCount="indefinite"/>'
             f'<animate attributeName="x2" from="{X0}" to="{X1}" dur="{DUR}s" repeatCount="indefinite"/></line>')
    o.append(text(72, 650, "Bus trajectories over time. The white pair is about to bunch; the alarm fires first.", 20))
    return "\n".join(o + ["</svg>"])


if __name__ == "__main__":
    (Path(sys.argv[1]) / "hero.svg").write_text(svg())
