"""Draw Bogotá's buses right now, with bunched pairs, from TransMilenio's open GTFS-Realtime feed.

Usage: python now.py OUT_DIR   ->  OUT_DIR/now.svg
"""
import sys
import time
import urllib.request
from base64 import b64encode
from datetime import datetime, timedelta, timezone
from itertools import combinations
from math import asin, cos, radians, sin, sqrt
from pathlib import Path

from google.transit import gtfs_realtime_pb2 as rt

FEED = "https://gtfs.transmilenio.gov.co/positions.pb"
BOGOTA = timezone(timedelta(hours=-5))  # ponytail: Colombia has no DST, so no tzdata needed
LAT0, LAT1, LON0, LON1 = 4.47, 4.84, -74.23, -73.99  # city box, Soacha included
MAX_M, MOVE_M, STALE_S, GAP_S = 150, 50, 600, 90
W, H, MX, MY, MW, MH = 1200, 720, 730, 50, 403, 620  # card, then map box (keeps Bogotá's aspect)
INK, PAPER, MUTED, ACCENT = "#141414", "#F4EFE6", "#9A958D", "#FF5B2E"
FONTS = Path(__file__).parent / "fonts"


def fonts() -> str:
    """Archivo (OFL, fonts/OFL.txt) embedded, since an SVG shown as an image cannot fetch fonts."""
    face = lambda n: (  # noqa: E731
        f"@font-face{{font-family:{n[0].upper()};src:url(data:font/woff2;base64,"
        f"{b64encode((FONTS / f'archivo-{n}.woff2').read_bytes()).decode()})}}")
    return f"<style>{face('display')}{face('text')}</style>"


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


def render(bs, pairs, header_ts, now_ts) -> str:
    paused = not bs or now_ts - header_ts > STALE_S
    at = datetime.fromtimestamp(header_ts, BOGOTA).strftime("%H:%M")
    dots = "".join(f"M{x} {y}h0" for x, y in sorted({xy(la, lo) for _, _, la, lo in bs.values()}))
    hot = "".join(f"M{x} {y}h0" for x, y in sorted({xy(*bs[k][2:]) for pair in pairs for k in pair}))
    note = (f"The feed has been paused since {at}." if paused
            else f"Updated {at} Bogotá time from TransMilenio\u2019s open feed.")
    t = lambda x, y, s, size, fill, font="T": (  # noqa: E731
        f'<text x="{x}" y="{y}" font-family="{font},sans-serif" font-size="{size}" fill="{fill}">{s}</text>')
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        f'aria-label="{len(bs)} buses in Bogotá now, {len(pairs)} bunched pairs">', fonts(),
        f'<rect width="{W}" height="{H}" fill="{INK}"/>',
        f'<path d="{dots}" stroke="{PAPER}" stroke-opacity=".34" stroke-width="3" stroke-linecap="round"/>',
        f'<path d="{hot}" stroke="{ACCENT}" stroke-opacity=".22" stroke-width="11" stroke-linecap="round"/>',
        f'<path d="{hot}" stroke="{ACCENT}" stroke-width="4" stroke-linecap="round"/>',
        t(72, 118, "Bogotá, right now", 44, PAPER),
        t(64, 420, f"{len(pairs):,}", 300, MUTED if paused else ACCENT, "D"),
        t(72, 484, "pairs of buses bunched", 34, PAPER),
        t(72, 526, f"out of {len(bs):,} on the street", 34, MUTED),
        t(72, 650, note, 20, MUTED),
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
    (out / "now.svg").write_text(render(bs, pairs, m.header.timestamp, now))
    print(f"{len(bs)} buses, {len(pairs)} bunched pairs, feed at {m.header.timestamp}")
