"""Run: python scripts/test_now.py  (needs gtfs-realtime-bindings)."""
from google.transit import gtfs_realtime_pb2 as rt

from now import bunched, buses, render

T = 1_764_600_000  # a fixed feed time
D = 0.0009  # ~100 m of latitude


def feed(header_ts, vehicles):
    m = rt.FeedMessage()
    m.header.gtfs_realtime_version = "2.0"
    m.header.timestamp = header_ts
    for vid, route, stop, lat in vehicles:
        v = m.entity.add(id=vid).vehicle
        v.vehicle.id, v.trip.route_id, v.stop_id = vid, route, stop
        v.position.latitude, v.position.longitude = lat, -74.10
    return m


# (id, route, next stop, latitude); "now" is 90 s after "before"
before = feed(T - 90, [("a", "A", "s1", 4.600), ("b", "A", "s1", 4.600 + D),
                       ("c", "B", "s2", 4.650), ("d", "C", "s2", 4.650 + D),
                       ("e", "A", "s3", 4.700), ("f", "A", "s3", 4.700 + D),
                       ("g", "A", "s4", 4.750), ("h", "A", "s5", 4.750 + D)])
now = feed(T, [("a", "A", "s1", 4.605), ("b", "A", "s1", 4.605 + D),    # moving together: bunched
               ("c", "B", "s2", 4.655), ("d", "C", "s2", 4.655 + D),    # different routes
               ("e", "A", "s3", 4.700), ("f", "A", "s3", 4.700 + D),    # parked at a terminal
               ("g", "A", "s4", 4.755), ("h", "A", "s5", 4.755 + D)])   # opposite ways, next stops differ
b = buses(now)
assert len(b) == 8
assert bunched(b, buses(before)) == [("a", "b")], bunched(b, buses(before))

svg = render(b, [("a", "b")], header_ts=T, now_ts=T + 60)
assert svg.startswith("<svg") and "8 buses" in svg and "1 bunched" in svg and "paused" not in svg

assert "paused" in render(b, [], header_ts=T, now_ts=T + 11 * 60)  # stale feed
assert "paused" in render({}, [], header_ts=T, now_ts=T + 60)  # empty feed
print("ok")
