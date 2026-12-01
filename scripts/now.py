"""Draw Bogotá's buses right now, with bunched pairs, from TransMilenio's open GTFS-Realtime feed.

Usage: python now.py OUT_DIR   ->  OUT_DIR/now-dark.svg, OUT_DIR/now-light.svg
"""
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from itertools import combinations
from math import asin, cos, radians, sin, sqrt
from pathlib import Path

from google.transit import gtfs_realtime_pb2 as rt

FEED = "https://gtfs.transmilenio.gov.co/positions.pb"
BOGOTA = timezone(timedelta(hours=-5))  # ponytail: Colombia has no DST, so no tzdata needed
LAT0, LAT1, LON0, LON1 = 4.47, 4.84, -74.23, -73.99  # city box, Soacha included
MAX_M, MOVE_M, STALE_S, GAP_S = 150, 50, 600, 90
W, H, MX, MY, MW, MH = 720, 380, 36, 24, 216, 332  # card, then map box
THEMES = {
    "dark": dict(bg="#0d1117", ink="#e6edf3", muted="#7d8590", line="#30363d", dot="#8b949e", signal="#ff6a3d"),
    "light": dict(bg="#ffffff", ink="#1f2328", muted="#59636e", line="#d1d9e0", dot="#6e7781", signal="#d9481c"),
}


def buses(m) -> dict:
    """vehicle id -> (route, next stop, lat, lon), for every vehicle inside the city box."""
    out = {}
    for e in m.entity:
        v = e.vehicle
        lat, lon = v.position.latitude, v.position.longitude
        if e.HasField("vehicle") and LAT0 < lat < LAT1 and LON0 < lon < LON1:
            out[v.vehicle.id] = (v.trip.route_id, v.stop_id, lat, lon)
    return out


def metres(a, b) -> float:
    (la1, lo1), (la2, lo2) = (map(radians, a), map(radians, b))
    return 2 * 6371000 * asin(sqrt(sin((la2 - la1) / 2) ** 2 + cos(la1) * cos(la2) * sin((lo2 - lo1) / 2) ** 2))


def bunched(now, before) -> list[tuple]:
    """Pairs of moving buses on the same route, heading to the same stop, within MAX_M metres.

    The feed has no direction_id: the shared next stop keeps opposite directions apart, and
    "moved MOVE_M since the earlier snapshot" drops buses queued at terminals.
    """
    moving = {k for k, (_, _, la, lo) in now.items() if k in before and metres((la, lo), before[k][2:]) >= MOVE_M}
    groups = {}
    for k in sorted(moving):
        groups.setdefault(now[k][:2], []).append(k)
    # ponytail: O(n²) per route and stop, groups hold a handful of buses
    return [(a, b) for g in groups.values() for a, b in combinations(g, 2) if metres(now[a][2:], now[b][2:]) <= MAX_M]


def xy(lat, lon) -> tuple[int, int]:
    return round(MX + (lon - LON0) / (LON1 - LON0) * MW), round(MY + (LAT1 - lat) / (LAT1 - LAT0) * MH)


def render(bs, pairs, header_ts, now_ts, theme="dark") -> str:
    c = THEMES[theme]
    paused = not bs or now_ts - header_ts > STALE_S
    sig = c["muted"] if paused else c["signal"]
    at = datetime.fromtimestamp(header_ts, BOGOTA).strftime("%H:%M")
    dots = "".join(f"M{x} {y}h0" for x, y in sorted({xy(la, lo) for _, _, la, lo in bs.values()}))
    hot = "".join(f"M{x} {y}h0" for x, y in sorted({xy(*bs[k][2:]) for pair in pairs for k in pair}))
    status = (f"feed paused since {at} · señal en pausa" if paused
              else f"updated {at} Bogotá · actualizado {at}")
    t = lambda x, y, s, size, fill, extra="": (  # noqa: E731
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{s}</text>')
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" role="img" '
        f'aria-label="{len(bs)} buses in Bogotá now, {len(pairs)} bunched pairs">',
        f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="10" fill="none" stroke="{c["line"]}"/>',
        f'<path d="{dots}" stroke="{c["dot"]}" stroke-opacity=".55" stroke-width="2.2" stroke-linecap="round"/>',
        f'<path d="{hot}" stroke="{sig}" stroke-opacity=".18" stroke-width="7" stroke-linecap="round"/>',
        f'<path d="{hot}" stroke="{sig}" stroke-width="2.8" stroke-linecap="round"/>',
        f'<line x1="{MX + MW + 28}" y1="{MY}" x2="{MX + MW + 28}" y2="{MY + MH}" stroke="{c["line"]}"/>',
        t(296, 52, "BOGOTÁ · NOW / AHORA", 13, c["muted"], 'letter-spacing="2"'),
        t(296, 120, f"{len(bs):,}", 56, c["ink"], 'font-weight="600"'),
        t(296, 146, "buses on the street · buses en la calle", 13, c["muted"]),
        t(296, 224, f"{len(pairs):,}", 56, sig, 'font-weight="600"'),
        t(296, 250, "bunched pairs · pares agrupados", 13, c["muted"]),
        t(296, 270, f"moving, same route and next stop, ≤{MAX_M} m", 13, c["muted"]),
        t(296, 288, f"en marcha, misma ruta y parada, a ≤{MAX_M} m", 13, c["muted"]),
        t(296, 340, status, 12, c["muted"]),
        t(296, 358, "source · fuente: TransMilenio open GTFS-Realtime", 12, c["muted"]),
        "</svg>"])


if __name__ == "__main__":
    out = Path(sys.argv[1])
    req = urllib.request.Request(FEED, headers={"User-Agent": "profile-card/1.0"})
    get = lambda: rt.FeedMessage.FromString(urllib.request.urlopen(req, timeout=60).read())  # noqa: E731
    before = buses(get())
    time.sleep(GAP_S)
    m = get()
    bs = buses(m)
    pairs = bunched(bs, before)
    now = datetime.now(timezone.utc).timestamp()
    for theme in THEMES:
        (out / f"now-{theme}.svg").write_text(render(bs, pairs, m.header.timestamp, now, theme))
    print(f"{len(bs)} buses, {len(pairs)} bunched pairs, feed at {m.header.timestamp}")
