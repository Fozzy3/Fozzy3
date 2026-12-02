"""A penguin as signed distance fields, ray-marched and lit, so its shading turns into rich ASCII."""
import numpy as np


def ellipsoid(p, c, r):
    q = (p - c) / r
    k0 = np.linalg.norm(q, axis=-1)
    k1 = np.linalg.norm(q / r, axis=-1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def rot(p, axis, deg):
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    if axis == "y":
        return np.stack([c * x + s * z, y, -s * x + c * z], -1)
    return np.stack([c * x - s * y, s * x + c * y, z], -1)  # about z


def parts(p, flap=0.0):
    """Distance to each part: coat (body, head, tail), flippers, feet, beak, eyes."""
    coat = smin(ellipsoid(p, (0, -0.05, 0), (0.60, 0.82, 0.54)), ellipsoid(p, (0, 0.88, 0.04), (0.38, 0.37, 0.37)), 0.28)
    coat = smin(coat, ellipsoid(p, (0, -0.72, -0.46), (0.16, 0.08, 0.22)), 0.1)  # tail
    fl = np.inf
    for s in (-1, 1):
        q = rot(p - np.array([s * 0.55, 0.22, -0.02]), "z", s * (14 + flap)) - np.array([0, -0.38, 0])
        fl = np.minimum(fl, ellipsoid(q, (0, 0, 0), (0.08, 0.44, 0.2)))
    feet = np.minimum(ellipsoid(p, (-0.22, -0.86, 0.22), (0.17, 0.06, 0.26)),
                      ellipsoid(p, (0.22, -0.86, 0.22), (0.17, 0.06, 0.26)))
    beak = ellipsoid(rot(p - np.array([0, 0.83, 0.38]), "z", 0), (0, 0, 0.08), (0.075, 0.06, 0.2))
    eyes = np.minimum(np.linalg.norm(p - np.array([-0.16, 0.98, 0.335]), axis=-1) - 0.062,
                      np.linalg.norm(p - np.array([0.16, 0.98, 0.335]), axis=-1) - 0.062)
    return coat, fl, feet, beak, eyes


def scene(p, flap=0.0):
    coat, fl, feet, beak, eyes = parts(p, flap)
    d = smin(coat, fl, 0.07)
    d = smin(d, feet, 0.05)
    d = smin(d, beak, 0.04)
    return np.minimum(d, eyes)


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def albedo(q, which):
    """Emperor-style markings: dark coat, white belly warming to gold at the chest, orange patches by the ears."""
    coat = np.array([0.055, 0.065, 0.085])
    x, y, z = q[..., 0], q[..., 1], q[..., 2]
    belly = smooth(1.0, 0.8, (x / 0.44) ** 2 + ((y + 0.08) / 0.78) ** 2) * smooth(0.05, 0.2, z)
    white = np.array([0.95, 0.95, 0.93]) * (1 - smooth(0.25, 0.62, y))[..., None] + \
        np.array([1.0, 0.78, 0.38]) * smooth(0.25, 0.62, y)[..., None]
    col = coat * (1 - belly[..., None]) + white * belly[..., None]
    ear = smooth(1.0, 0.45, ((np.abs(x) - 0.31) / 0.09) ** 2 + ((y - 0.7) / 0.16) ** 2 + ((z + 0.02) / 0.22) ** 2)
    col = col * (1 - ear[..., None]) + np.array([1.0, 0.5, 0.08]) * ear[..., None]
    ring = smooth(0.125, 0.1, np.minimum(np.hypot(x - 0.16, y - 0.98), np.hypot(x + 0.16, y - 0.98))) * smooth(0.1, 0.2, z)
    col = col * (1 - ring[..., None]) + np.array([0.97, 0.97, 0.95]) * ring[..., None]  # white eye rings
    out = np.where((which == 0)[..., None] | (which == 1)[..., None], col, coat)
    beak = np.where((z > 0.6)[..., None], np.array([0.25, 0.12, 0.06]), np.array([1.0, 0.52, 0.16]))  # orange, darker tip
    out = np.where((which == 1)[..., None], coat, out)
    out = np.where((which == 2)[..., None], np.array([0.95, 0.5, 0.12]), out)
    out = np.where((which == 3)[..., None], beak, out)
    return np.where((which == 4)[..., None], np.array([0.01, 0.01, 0.012]), out)


def render(w, h, yaw=0.0, roll=0.0, flap=0.0, scale=0.3):
    """RGB in 0..1 and coverage, for the penguin turned `yaw` degrees and rocked `roll` degrees on its feet."""
    ys, xs = np.mgrid[0:h, 0:w]
    u = (xs + 0.5) / w * 2 - 1
    v = 1 - (ys + 0.5) / h * 2
    ro = np.array([0.0, 0.22, 4.6])
    rd = np.stack([u * (w / h) * scale, v * scale, -np.ones_like(u)], -1)
    rd /= np.linalg.norm(rd, axis=-1, keepdims=True)
    pivot = np.array([0, -0.9, 0])

    def obj(p):
        return rot(rot(p - pivot, "z", -roll), "y", -yaw) + pivot

    t = np.full(u.shape, 3.0)
    hit = np.zeros(u.shape, bool)
    for _ in range(110):
        live = ~hit & (t < 6.5)
        if not live.any():
            break
        p = ro + rd[live] * t[live][..., None]
        d = scene(obj(p), flap)
        t[live] += d * 0.85
        idx = np.flatnonzero(live)
        hit.flat[idx[d < 1e-3]] = True
    rgb = np.zeros(u.shape + (3,))
    p = ro + rd[hit] * t[hit][..., None]
    q = obj(p)
    e = 1e-3
    n = np.stack([scene(obj(p + dv), flap) - scene(obj(p - dv), flap)
                  for dv in (np.array([e, 0, 0]), np.array([0, e, 0]), np.array([0, 0, e]))], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    which = np.argmin(np.stack(parts(q, flap), -1), -1)
    alb = albedo(q, which)
    view = -rd[hit]
    key, fill = unit(np.array([-0.55, 0.75, 0.65])), unit(np.array([0.85, 0.05, 0.4]))
    ao = np.ones(len(p))
    for k in range(1, 6):
        hk = 0.06 * k
        ao -= (hk - scene(obj(p + n * hk), flap)) * (0.5 ** k) * 3
    ao = np.clip(ao, 0.25, 1)[..., None]
    dk = np.clip(n @ key, 0, 1)[..., None]
    df = np.clip(n @ fill, 0, 1)[..., None]
    sky = (0.5 + 0.5 * n[..., 1:2])
    half = unit(key + view)
    gloss = np.where(which == 4, 120, 36)[..., None]
    spec = np.clip((n * half).sum(-1, keepdims=True), 0, 1) ** gloss * np.where(which == 4, 1.2, 0.35)[..., None]
    rim = (1 - np.clip((n * view).sum(-1, keepdims=True), 0, 1)) ** 3
    col = alb * (dk * np.array([1.15, 1.05, 0.95]) + df * np.array([0.25, 0.35, 0.6]) + sky * 0.22 * ao) \
        + spec * dk + rim * np.array([0.35, 0.5, 0.85]) * 0.9
    rgb[hit] = np.clip(col * ao, 0, 1) ** (1 / 2.2)
    return rgb, hit.astype(float)


if __name__ == "__main__":
    import sys
    from PIL import Image
    for i, yaw in enumerate((0, 35, -50)):
        rgb, cov = render(600, 714, yaw=yaw, roll=4 * (i - 1))
        Image.fromarray((rgb * 255).astype(np.uint8)).save(f"{sys.argv[1]}/p{i}.png")
