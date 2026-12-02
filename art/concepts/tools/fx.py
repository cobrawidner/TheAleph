"""Procedural spell / missile / impact effects at 640x480 fidelity (D1-style: additive-looking glow on black, binary alpha).

Usage: python fx.py OUT_DIR
Every effect is rendered at 4x with soft particles, then box-shrunk; alpha is binary (coverage >= 0.5 of a
brightness threshold) so the sprites match the rest of the art. Colours are premultiplied-looking (bright core,
saturated rim, dark outer pixels dropped). Writes <name>.png strips plus fx.json (frame size, frames, dirs, anchor).
Directional missiles: rows = 16 directions starting at S and turning clockwise (S, SSW, SW, ... like D1's 16-dir
missiles); frames = loop then impact in a separate strip.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

SS = 4
rng = np.random.default_rng(5)


def canvas(w, h):
    return np.zeros((h * SS, w * SS, 3), np.float32)


def blob(c, x, y, r, col, k=1.0):
    """Additive soft particle at (x, y) in 1x px."""
    H, W, _ = c.shape
    x, y, r = x * SS, y * SS, max(0.5, r) * SS
    x0, x1 = int(max(0, x - 3 * r)), int(min(W, x + 3 * r + 1))
    y0, y1 = int(max(0, y - 3 * r)), int(min(H, y + 3 * r + 1))
    if x0 >= x1 or y0 >= y1:
        return
    Y, X = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    g = np.exp(-(((X - x) ** 2 + (Y - y) ** 2) / (r * r)))
    c[y0:y1, x0:x1] += g[..., None] * np.array(col) * k


def line(c, x0, y0, x1, y1, r, col, k=1.0, step=0.5):
    n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
    for i in range(n + 1):
        t = i / n
        blob(c, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, col, k / max(1, n ** 0.5) * 2)


def finish(c, thresh=0.10):
    """Tone-map the additive buffer, shrink 4x, binary alpha where the effect is visible."""
    v = 1 - np.exp(-c * 1.6)                                  # soft clip, keeps the hot core white
    H, W = v.shape[0] // SS, v.shape[1] // SS
    small = v.reshape(H, SS, W, SS, 3).mean((1, 3))
    lum = small.max(-1)
    a = (lum > thresh)
    rgb = np.clip(small * 1.15, 0, 1)
    return Image.fromarray(np.dstack([(rgb * 255).astype(np.uint8), (a * 255).astype(np.uint8)]), "RGBA")


def strip(frames):
    w, h = frames[0].size
    out = Image.new("RGBA", (w * len(frames), h))
    for i, f in enumerate(frames):
        out.paste(f, (i * w, 0))
    return out


def grid(rows):
    w, h = rows[0][0].size
    out = Image.new("RGBA", (w * len(rows[0]), h * len(rows)))
    for r, fr in enumerate(rows):
        for i, f in enumerate(fr):
            out.paste(f, (i * w, r * h))
    return out


DIR16 = [(math.sin(-a), math.cos(a)) for a in [i * 2 * math.pi / 16 for i in range(16)]]   # screen dirs from S, clockwise


def iso_dir(i):
    a = i * 2 * math.pi / 16
    dx, dy = -math.sin(a), math.cos(a)
    return dx, dy * 0.5                                      # ground-plane direction squashed for iso


PAL = {
    "ember": [(1.6, 1.2, 0.6), (1.4, 0.45, 0.08), (0.5, 0.08, 0.02)],      # core, mid, rim
    "arc": [(1.4, 1.5, 1.8), (0.45, 0.65, 1.6), (0.10, 0.18, 0.6)],
    "conduit": [(1.4, 1.6, 1.4), (0.35, 1.2, 0.8), (0.05, 0.4, 0.25)],
    "void": [(1.5, 1.2, 1.8), (0.9, 0.3, 1.5), (0.3, 0.05, 0.5)],
    "mend": [(1.4, 1.5, 1.2), (0.6, 1.1, 0.5), (0.15, 0.35, 0.1)],
    "analyze": [(1.3, 1.4, 1.6), (0.5, 0.7, 1.2), (0.1, 0.2, 0.5)],
}


def bolt_frames(pal, n=6, size=32, kind="ember"):
    core, mid, rim = PAL[pal]
    rows = []
    for d in range(16):
        dx, dy = iso_dir(d); L = math.hypot(dx, dy); dx, dy = dx / L, dy / L
        fr = []
        for f in range(n):
            c = canvas(size, size); cx, cy = size / 2, size / 2
            ph = f / n * 2 * math.pi
            if kind == "ember":                               # a lance of fire with a flickering tail
                for i in range(14):
                    t = i / 13
                    jx, jy = rng.normal(0, 0.8 * t), rng.normal(0, 0.8 * t)
                    blob(c, cx - dx * t * 11 + jx, cy - dy * t * 11 + jy, 2.6 - 1.6 * t, mid, 0.9 - 0.5 * t)
                blob(c, cx, cy, 3.2, rim, 0.8); blob(c, cx + dx, cy + dy, 1.8, core, 1.2)
            elif kind == "arc":                               # a crackling spark with forks
                blob(c, cx, cy, 2.2, core, 1.3); blob(c, cx, cy, 4.5, rim, 0.6)
                for k in range(3):
                    a = rng.uniform(0, 2 * math.pi); px, py = cx, cy
                    for s in range(4):
                        a += rng.normal(0, 0.7); nx, ny = px + math.cos(a) * 2.4, py + math.sin(a) * 1.6
                        line(c, px, py, nx, ny, 0.45, mid, 0.9); px, py = nx, ny
            elif kind == "conduit":                           # a slim streak with an orbiting mote
                line(c, cx - dx * 10, cy - dy * 10, cx, cy, 0.9, mid, 1.0)
                blob(c, cx, cy, 2.0, core, 1.2); blob(c, cx, cy, 4.0, rim, 0.5)
                ox, oy = math.cos(ph) * 3, math.sin(ph) * 1.5
                blob(c, cx + ox, cy + oy, 1.0, core, 0.8)
            elif kind == "void":
                blob(c, cx, cy, 3.5, rim, 0.9); blob(c, cx, cy, 2.0, mid, 1.0); blob(c, cx, cy, 1.0, core, 0.9)
                for k in range(5):
                    a = ph + k * 1.26; blob(c, cx + math.cos(a) * 4, cy + math.sin(a) * 2.5, 0.8, mid, 0.7)
                for i in range(6):
                    t = i / 5; blob(c, cx - dx * t * 9, cy - dy * t * 9, 1.6 * (1 - t) + 0.4, rim, 0.5)
            fr.append(finish(c))
        rows.append(fr)
    return grid(rows)


def impact_frames(pal, n=6, size=32):
    core, mid, rim = PAL[pal]; fr = []
    parts = [(rng.uniform(0, 2 * math.pi), rng.uniform(4, 13)) for _ in range(18)]
    for f in range(n):
        t = f / (n - 1); c = canvas(size, size); cx, cy = size / 2, size / 2 + 2
        blob(c, cx, cy, 2 + 6 * t, rim, 1.2 * (1 - t)); blob(c, cx, cy, 1.5 + 3 * t, mid, 1.3 * (1 - t) ** 1.5)
        blob(c, cx, cy, 1.5, core, 1.5 * (1 - t) ** 2)
        for a, sp in parts:
            r = sp * (0.2 + t); blob(c, cx + math.cos(a) * r, cy + math.sin(a) * r * 0.55 - 3 * t, 0.7, mid, 0.9 * (1 - t))
        fr.append(finish(c))
    return strip(fr)


def ring_frames(pal, n=10, w=96, h=48):
    core, mid, rim = PAL[pal]; fr = []
    for f in range(n):
        t = f / (n - 1); c = canvas(w, h); cx, cy = w / 2, h / 2
        R = 4 + 40 * t ** 0.8
        for k in range(64):
            a = k / 64 * 2 * math.pi; jitter = rng.normal(0, 1.2)
            blob(c, cx + math.cos(a) * (R + jitter), cy + math.sin(a) * (R + jitter) * 0.5, 1.6, mid, 0.55 * (1 - t))
            blob(c, cx + math.cos(a) * R * 0.9, cy + math.sin(a) * R * 0.45, 2.2, rim, 0.3 * (1 - t))
        blob(c, cx, cy, 3 + 4 * (1 - t), core, 0.8 * (1 - t) ** 2)
        fr.append(finish(c))
    return strip(fr)


def wall_frames(pal, w=64, h=88):
    """Threshold: a burning wall segment on one tile; rise 6, loop 6, fade 6. Dense overlapping tongues along the tile."""
    core, mid, rim = PAL[pal]; out = []
    flames = [(x_, rng.uniform(0, 2 * math.pi), rng.uniform(0.6, 1.25), rng.uniform(-0.7, 0.7)) for x_ in [6 + 52 * (i + rng.uniform(-0.3, 0.3)) / 21 for i in range(22)]]
    for phase, n in (("rise", 6), ("loop", 6), ("fade", 6)):
        for f in range(n):
            t = f / n; c = canvas(w, h)
            amp = (f + 1) / n if phase == "rise" else (1 - (f + 1) / n if phase == "fade" else 1.0)
            for x, p, s, jy in sorted(flames, key=lambda q: q[3]):
                base_y = 72 + jy * (16 - abs(x - 32) / 2)            # spread over the tile diamond, back to front
                ht = (22 + 12 * math.sin(p + t * 2 * math.pi * 2)) * s * (0.25 + 0.75 * amp)
                for i in range(14):
                    q = i / 13
                    sway = math.sin(p + q * 3 + t * 12.57) * 2.2 * q
                    col = core if q < 0.06 else (mid if q < 0.6 else rim)
                    blob(c, x + sway, base_y - q * ht, (3.0 * (1 - q) + 0.9) * (0.6 + 0.4 * amp), col, 0.17)
            blob(c, 32, 70, 18, rim, 0.12 * amp)                     # glow on the floor under it
            out.append(finish(c))
    return strip(out)


def portal_frames(pal, n=10, w=64, h=96):
    core, mid, rim = PAL[pal]; fr = []
    for f in range(n):
        ph = f / n * 2 * math.pi; c = canvas(w, h); cx, cy = w / 2, 52
        for k in range(48):
            a = k / 48 * 2 * math.pi + ph * 0.5
            rx, ry = 16 + math.sin(a * 3 + ph) * 1.2, 34
            blob(c, cx + math.cos(a) * rx, cy + math.sin(a) * ry, 1.8, mid, 0.5)
            blob(c, cx + math.cos(a) * rx * 1.15, cy + math.sin(a) * ry * 1.08, 2.4, rim, 0.25)
        for k in range(10):
            a = rng.uniform(0, 2 * math.pi); r = rng.uniform(0, 1) ** 0.5
            blob(c, cx + math.cos(a) * 13 * r, cy + math.sin(a) * 30 * r, 1.4, core, 0.25)
        for k in range(14):                                          # dark swirling fill
            a = k / 14 * 2 * math.pi + ph; r = 0.55 + 0.25 * math.sin(k * 1.7 + ph * 2)
            blob(c, cx + math.cos(a) * 14 * r, cy + math.sin(a) * 30 * r, 5, rim, 0.18)
        fr.append(finish(c))
    return strip(fr)


def overlay_frames(pal, n=8, w=48, h=64):
    """Mend / analyze: motes rising around a body."""
    core, mid, rim = PAL[pal]; fr = []
    motes = [(rng.uniform(6, 42), rng.uniform(0, 1), rng.uniform(0.6, 1.4)) for _ in range(22)]
    for f in range(n):
        t = f / n; c = canvas(w, h)
        for x, o, s in motes:
            y = 60 - ((o + t) % 1) * 56
            k = math.sin(math.pi * ((o + t) % 1))
            blob(c, x, y, 1.1 * s, mid, 0.9 * k); blob(c, x, y, 0.5, core, 0.8 * k)
        fr.append(finish(c))
    return strip(fr)


def muzzle_frames():
    fr = []
    for f in range(3):
        c = canvas(16, 16); k = [1.0, 0.7, 0.3][f]
        blob(c, 8, 8, 2.5, (1.6, 1.3, 0.6), 1.3 * k)
        for a in range(5):
            ang = a * 1.256 + f
            line(c, 8, 8, 8 + math.cos(ang) * 6 * k, 8 + math.sin(ang) * 4 * k, 0.6, (1.4, 0.7, 0.2), 0.8 * k)
        fr.append(finish(c))
    return strip(fr)


def tracer_frames():
    rows = []
    for d in range(16):
        dx, dy = iso_dir(d); L = math.hypot(dx, dy); dx, dy = dx / L, dy / L
        c = canvas(32, 32)
        line(c, 16 - dx * 12, 16 - dy * 12, 16 + dx * 3, 16 + dy * 3, 0.5, (1.5, 1.2, 0.6), 1.0)
        rows.append([finish(c)])
    return grid(rows)


def charge_frames():
    """Thrown charge: a small canister tumbling with a blinking red light (4 frames)."""
    fr = []
    for f in range(4):
        c = canvas(16, 16); a = f * math.pi / 2
        x0, y0 = 8 - math.cos(a) * 3, 8 - math.sin(a) * 3; x1, y1 = 8 + math.cos(a) * 3, 8 + math.sin(a) * 3
        line(c, x0, y0, x1, y1, 1.3, (0.16, 0.15, 0.13), 1.0)
        if f % 2 == 0:
            blob(c, x1, y1, 1.2, (1.6, 0.2, 0.1), 1.2)
        fr.append(finish(c, 0.06))
    return strip(fr)


def explosion_frames(n=10, size=64):
    fr = []
    puffs = [(rng.uniform(0, 2 * math.pi), rng.uniform(0.2, 1.0), rng.uniform(0.7, 1.3)) for _ in range(26)]
    for f in range(n):
        t = f / (n - 1); c = canvas(size, size); cx, cy = size / 2, size / 2 + 8
        for a, r, s in puffs:
            R = (6 + 20 * r) * (0.3 + t ** 0.6)
            x, y = cx + math.cos(a) * R, cy + math.sin(a) * R * 0.55 - 10 * t * r
            hot = max(0.0, 1 - t * 1.6)
            col = (1.5 * hot + 0.16, 0.9 * hot ** 1.5 + 0.13, 0.3 * hot ** 2 + 0.11)    # fire cooling to smoke
            blob(c, x, y, (3 + 4 * t) * s, col, 0.55 * (1 - t ** 3))
        blob(c, cx, cy, 6 * (1 - t), (1.8, 1.5, 0.9), 1.5 * (1 - t) ** 2)
        fr.append(finish(c, 0.12))
    return strip(fr)


def sparks_frames(col, n=5, size=24):
    fr = []; parts = [(rng.uniform(0, 2 * math.pi), rng.uniform(3, 10)) for _ in range(10)]
    for f in range(n):
        t = f / (n - 1); c = canvas(size, size)
        for a, sp in parts:
            r = sp * (0.25 + t); x, y = 12 + math.cos(a) * r, 12 + math.sin(a) * r * 0.6 + 4 * t * t
            line(c, x - math.cos(a) * 1.5, y - math.sin(a) * 0.9, x, y, 0.4, col, 0.9 * (1 - t))
        blob(c, 12, 12, 2, col, 0.8 * (1 - t) ** 2)
        fr.append(finish(c))
    return strip(fr)


def blood_frames(col, n=6, size=32):
    """Spray: opaque droplets (not glowing) arcing out and falling."""
    fr = []; drops = [(rng.uniform(-2.8, -0.3), rng.uniform(5, 15), rng.uniform(0.8, 1.8)) for _ in range(24)]
    base = np.array(col)
    for f in range(n):
        t = f / (n - 1); im = Image.new("RGBA", (size, size)); px = im.load()
        for a, sp, s in drops:
            x = 16 + math.cos(a) * sp * t * 1.2; y = 14 + math.sin(a) * sp * t * 0.8 + 18 * t * t
            r = max(1, int(round(1.5 * s * (1 - 0.35 * t))))
            shade = base * (0.7 + 0.3 * s)
            for oy in range(-r + 1, r):
                for ox in range(-r + 1, r):
                    X, Y = int(x + ox), int(y + oy)
                    if 0 <= X < size and 0 <= Y < size and ox * ox + oy * oy < r * r:
                        px[X, Y] = tuple(int(v) for v in shade) + (255,)
        fr.append(im)
    return strip(fr)


def splat(col, size=32, seed=0):
    r = np.random.default_rng(seed); im = Image.new("RGBA", (size, size // 2 + 4)); px = im.load()
    base = np.array(col)
    blobs = [(r.normal(16, 4), r.normal(10, 2), r.uniform(1.5, 4.5)) for _ in range(9)]
    for y in range(im.size[1]):
        for x in range(size):
            inside = any(((x - bx) ** 2 + ((y - by) * 2) ** 2) < br * br * 2.2 for bx, by, br in blobs)
            if inside:
                k = 0.55 + 0.25 * r.random()
                px[x, y] = tuple(int(v * k) for v in base) + (255,)
    return im


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "../fx"
    os.makedirs(out, exist_ok=True)
    meta = {}
    def save(name, im, **kw):
        im.save(os.path.join(out, name + ".png")); meta[name] = dict(file=name + ".png", **kw)
    for nm, kind in (("ember_lance", "ember"), ("arc_spark", "arc"), ("conduit_bolt", "conduit"), ("void_bolt", "void")):
        pal = {"ember": "ember", "arc": "arc", "conduit": "conduit", "void": "void"}[kind]
        save(nm, bolt_frames(pal, 6, 32, kind), frame=[32, 32], frames=6, dirs=16, anchor=[16, 16], loop=True,
             note="rows = 16 dirs from S clockwise")
        save(nm + "_impact", impact_frames(pal), frame=[32, 32], frames=6, anchor=[16, 18])
    save("pulse_burst", ring_frames("arc"), frame=[96, 48], frames=10, anchor=[48, 24])
    save("threshold", wall_frames("ember"), frame=[64, 88], frames=18, anchor=[32, 72],
         note="frames 0-5 rise, 6-11 loop, 12-17 fade; one tile segment, same anchor as wall blocks")
    save("recall_portal", portal_frames("analyze"), frame=[64, 96], frames=10, anchor=[32, 88], loop=True)
    save("mend", overlay_frames("mend"), frame=[48, 64], frames=8, anchor=[24, 60], loop=True)
    save("analyze", overlay_frames("analyze"), frame=[48, 64], frames=8, anchor=[24, 60], loop=True)
    save("muzzle_flash", muzzle_frames(), frame=[16, 16], frames=3, anchor=[8, 8])
    save("tracer", tracer_frames(), frame=[32, 32], frames=1, dirs=16, anchor=[16, 16])
    save("thrown_charge", charge_frames(), frame=[16, 16], frames=4, anchor=[8, 8], loop=True)
    save("explosion", explosion_frames(), frame=[64, 64], frames=10, anchor=[32, 48])
    save("hit_sparks", sparks_frames((1.5, 1.2, 0.6)), frame=[24, 24], frames=5, anchor=[12, 12])
    save("hit_sparks_psi", sparks_frames((0.8, 0.5, 1.6)), frame=[24, 24], frames=5, anchor=[12, 12])
    # blood per monster family colour (dark, opaque) + floor splats
    fam = {"red": (120, 18, 16), "ichor": (70, 90, 30), "void": (70, 30, 90), "brine": (30, 80, 60), "oil": (30, 28, 26), "pale": (150, 140, 120)}
    for k, col in fam.items():
        save(f"blood_{k}", blood_frames(col), frame=[32, 32], frames=6, anchor=[16, 14])
        sp = Image.new("RGBA", (32 * 3, 20))
        for i in range(3):
            sp.paste(splat(col, 32, i * 7 + len(k)), (i * 32, 0))
        save(f"splat_{k}", sp, frame=[32, 20], frames=3, anchor=[16, 10], note="3 variants, floor decals under corpses")
    meta["_blood_families"] = {"red": "husks, colonists, thralls, knights, spawn", "ichor": "snappers, scuttlers, specimens",
                               "void": "wraiths, hierophants, avatar", "brine": "deep ones", "oil": "drones, drill thralls",
                               "pale": "revenants, choir"}
    json.dump(meta, open(os.path.join(out, "fx.json"), "w"), indent=1)
    print(len(meta) - 1, "effects ->", out)


if __name__ == "__main__":
    main()
