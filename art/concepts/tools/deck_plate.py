"""floor_plate v2 (review_2026-12-04 item 7.1, art_needs R2): cold grey oiled deck steel.

Procedural seamless top-down plate textures (one plate per tile, seams on the tile
edges), projected onto exact 64x32 diamonds with tile_project.floor_tile (same
geometry, 4x supersample, box filter, grade, binary alpha as every floor set), then
every tile's mean is pulled onto one target so variants never patchwork.

  python tools/deck_plate.py [--out ../world/workings/floor_plate_v2]

6 plain variants (plain plate, split plate, hatch, tread, welded patch, quartered)
and 2 worn (oil and scuffed path; rust bloom and dent). Rust only in seams and
round bolts (sodium-era corrosion), nothing saturated on the plate face.
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tile_project as tp  # noqa: E402

N = 256                       # texels per tile edge
TARGET = np.array([60, 60, 58], np.float32) / 255   # mean colour after grade (spec)
STEEL = np.array([0.50, 0.51, 0.52], np.float32)
RUST = np.array([0.48, 0.24, 0.10], np.float32)
OIL = np.array([0.10, 0.10, 0.11], np.float32)


def vnoise(rng, cells, n=N):
    """Seamless value noise: random grid of cells x cells, bicubic-ish (smoothstep) upsampled with wrap."""
    g = rng.random((cells, cells)).astype(np.float32)
    t = (np.arange(n, dtype=np.float32) + 0.5) * cells / n
    i0 = np.floor(t).astype(int) % cells
    i1 = (i0 + 1) % cells
    f = t - np.floor(t)
    f = f * f * (3 - 2 * f)
    a = g[i0][:, i0] * (1 - f)[None, :] + g[i0][:, i1] * f[None, :]
    b = g[i1][:, i0] * (1 - f)[None, :] + g[i1][:, i1] * f[None, :]
    return a * (1 - f)[:, None] + b * f[:, None]


def fbm(rng, octaves=((4, 0.5), (8, 0.25), (16, 0.15), (32, 0.1))):
    out = np.zeros((N, N), np.float32)
    for c, w in octaves:
        out += vnoise(rng, c) * w
    return out / sum(w for _, w in octaves)


YY, XX = np.mgrid[0:N, 0:N].astype(np.float32) + 0.5


def line_dist_h(y, x0=0, x1=N):
    d = np.abs(YY - y)
    return np.where((XX >= x0) & (XX <= x1), d, 1e9)


def line_dist_v(x, y0=0, y1=N):
    d = np.abs(XX - x)
    return np.where((YY >= y0) & (YY <= y1), d, 1e9)


def edge_dist():
    """Distance to the tile edge with wrap (seams are shared by neighbours: half on each tile)."""
    dx = np.minimum(XX, N - XX)
    dy = np.minimum(YY, N - YY)
    return np.minimum(dx, dy), dx, dy


def bolt(rgb, h, cx, cy, r=8.0):
    d = np.hypot(XX - cx, YY - cy)
    head = d <= r
    # dome: lit from upper left (texture col 0 = screen NW edge, row 0 = NE edge; upper-left light ~ -x)
    lx = (XX - cx) / r; ly = (YY - cy) / r
    shade = np.clip(0.55 - 0.45 * lx - 0.15 * ly, 0.1, 1.0)
    rgb[head] = (STEEL * (0.55 + 0.75 * shade[..., None]))[head]
    ring = (d > r) & (d <= r + 3)
    rgb[ring] *= 0.45
    h[(d <= r + 6)] = np.maximum(h[(d <= r + 6)], 0.6)   # rust-prone zone


def make(kind, seed):
    rng = np.random.default_rng(seed)
    n1 = fbm(rng)
    n2 = fbm(rng, ((16, 0.5), (32, 0.3), (64, 0.2)))
    face = STEEL[None, None, :] * (0.86 + 0.22 * (n1[..., None] - 0.5) + 0.10 * (n2[..., None] - 0.5))
    rgb = np.broadcast_to(face, (N, N, 3)).copy()
    rustzone = np.zeros((N, N), np.float32)

    # faint scratches, mostly along one axis (deck traffic), lighter
    for _ in range(int(rng.integers(10, 22))):
        y = rng.uniform(0, N); x = rng.uniform(0, N); L = rng.uniform(20, 90); ang = rng.normal(0, 0.25) + (0 if rng.random() < 0.7 else np.pi / 2)
        t = np.linspace(0, L, int(L * 2))
        px = (x + np.cos(ang) * t).astype(int) % N; py = (y + np.sin(ang) * t).astype(int) % N
        rgb[py, px] = np.minimum(rgb[py, px] * 1.12, 1)

    grooves = []   # (mask distance arrays) interior seams
    if kind == "split":
        grooves.append(line_dist_v(N / 2))
    if kind == "quartered":
        grooves += [line_dist_v(N / 2), line_dist_h(N / 2)]
    if kind == "hatch":
        a, b = 78, 178
        grooves += [line_dist_h(a, a, b), line_dist_h(b, a, b), line_dist_v(a, a, b), line_dist_v(b, a, b)]
        inner = (XX > a + 4) & (XX < b - 4) & (YY > a + 4) & (YY < b - 4)
        rgb[inner] *= 0.93
        for cx, cy in ((a + 12, a + 12), (b - 12, a + 12), (a + 12, b - 12), (b - 12, b - 12)):
            bolt(rgb, rustzone, cx, cy, 6)
        # recessed handle
        hd = (np.abs(XX - 128) < 22) & (np.abs(YY - 128) < 5)
        rgb[hd] *= 0.5
    if kind == "tread":
        # raised diamond tread nubs: short bars alternating 45 deg, lit edge on the upper-left
        p = 32
        u = (XX % p) - p / 2; v = (YY % p) - p / 2
        alt = ((XX // p + YY // p) % 2).astype(bool)
        a1 = np.abs(u + v) < 3.2; a2 = np.abs(u - v) < 3.2
        nub = np.where(alt, a1, a2) & (np.abs(u) < 9) & (np.abs(v) < 9)
        rgb[nub] *= 1.35
        sh = np.roll(np.roll(nub, 3, 0), 3, 1) & ~nub
        rgb[sh] *= 0.6
    if kind == "patch":
        # welded repair patch, slightly darker steel with a bead seam (lighter, beaded)
        a0, a1_, b0, b1 = 60, 160, 110, 200
        inner = (XX > a0) & (XX < a1_) & (YY > b0) & (YY < b1)
        rgb[inner] *= 0.86
        bead = (np.minimum(np.minimum(np.abs(XX - a0), np.abs(XX - a1_)) * ((YY > b0 - 3) & (YY < b1 + 3)) + 1e9 * ~((YY > b0 - 3) & (YY < b1 + 3)),
                           np.minimum(np.abs(YY - b0), np.abs(YY - b1)) * ((XX > a0 - 3) & (XX < a1_ + 3)) + 1e9 * ~((XX > a0 - 3) & (XX < a1_ + 3))) < 4)
        beadn = vnoise(rng, 64)
        rgb[bead] = (rgb[bead] * (0.75 + 0.6 * beadn[bead][:, None]))
        rustzone[bead] = 0.5
    for gd in grooves:
        gw = gd < 4
        rgb[gw] *= 0.32
        lit = (gd >= 4) & (gd < 7)
        rgb[lit] *= 1.0
        rustzone[gd < 9] = np.maximum(rustzone[gd < 9], 0.8)

    # tile-edge seams: a 2 px (14 texel) groove shared with the neighbour, bevel lit on the NW/NE edges
    ed, dx, dy = edge_dist()
    seam = ed < 7
    rgb[seam] *= 0.28
    bevel_hi = ((XX >= 7) & (XX < 13)) | ((YY >= 7) & (YY < 13))
    bevel_lo = ((N - XX >= 7) & (N - XX < 13)) | ((N - YY >= 7) & (N - YY < 13))
    rgb[bevel_hi & ~seam] *= 1.18
    rgb[bevel_lo & ~seam & ~bevel_hi] *= 0.74
    rustzone[ed < 14] = np.maximum(rustzone[ed < 14], 1.0)

    # corner bolts, inset on the plate's own face
    if kind not in ("hatch",):
        ins = 30
        for cx, cy in ((ins, ins), (N - ins, ins), (ins, N - ins), (N - ins, N - ins)):
            if rng.random() < 0.92:
                bolt(rgb, rustzone, cx, cy)
        if kind in ("split", "quartered"):
            for cx, cy in ((N / 2 + 14, ins), (N / 2 - 14, N - ins)):
                bolt(rgb, rustzone, cx, cy, 7)

    # rust: only where rustzone, broken up by noise; nothing on the open face
    rn = fbm(rng, ((8, 0.4), (16, 0.35), (64, 0.25)))
    rmask = np.clip((rustzone * (rn * 1.6) - 0.55) * 3, 0, 1)
    rgb = rgb * (1 - rmask[..., None] * 0.7) + RUST * rmask[..., None] * 0.7 * (0.5 + rn[..., None])

    # oily grime: soft darkening patches
    gn = fbm(rng, ((8, 0.45), (16, 0.35), (32, 0.2)))
    grime = np.clip((gn - 0.58) * 1.5, 0, 0.28)
    rgb = rgb * (1 - grime[..., None]) + OIL * grime[..., None]

    if kind == "worn_oil":
        on = fbm(rng, ((4, 0.5), (8, 0.3), (32, 0.2)))
        cx, cy = rng.uniform(70, 186, 2)
        blob = np.clip(1.4 - np.hypot(XX - cx, YY - cy) / 70 + (on - 0.5) * 1.2, 0, 1)
        rgb = rgb * (1 - 0.75 * blob[..., None]) + OIL * 0.75 * blob[..., None]
        # sheen: a few cold highlights on the oil
        sheen = (blob > 0.6) & (vnoise(rng, 32) > 0.72)
        rgb[sheen] = rgb[sheen] * 0.6 + np.array([0.30, 0.32, 0.36]) * 0.4
        # scuffed bright traffic path across the plate
        path = np.abs((XX - YY) / np.sqrt(2) - rng.uniform(-30, 30)) < 26
        rgb[path] *= 1.0 + 0.16 * vnoise(rng, 64)[path][:, None]
    if kind == "worn_rust":
        rn2 = fbm(rng, ((4, 0.5), (16, 0.3), (64, 0.2)))
        cx, cy = rng.uniform(60, 196, 2)
        bloom = np.clip(1.2 - np.hypot(XX - cx, YY - cy) / 60 + (rn2 - 0.5) * 1.5, 0, 1) ** 1.5
        rgb = rgb * (1 - 0.6 * bloom[..., None]) + RUST * 0.55 * bloom[..., None] * (0.6 + rn2[..., None])
        # dent: lit on the upper-left rim, dark on the lower-right
        dx_, dy_ = XX - (cx + 40) % N, YY - (cy - 30) % N
        d = np.hypot(dx_, dy_) / 30
        dent = d < 1
        rgb[dent] *= (1.0 + 0.35 * np.clip((dx_ + dy_)[dent] / 40, -1, 1))[:, None]
    return np.clip(rgb, 0, 1)


def to_tile(tex):
    rgb, alpha = tp.floor_tile(tex, None, cell=(0, 0))
    return rgb, alpha


def match_mean(rgb, alpha, target):
    m = alpha > 0
    cur = rgb[m].mean(0)
    k = target / np.maximum(cur, 1e-4)
    k = np.clip(k, 0.6, 1.6)
    out = rgb.copy()
    out[m] = np.clip(rgb[m] * k, 0, 1)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(HERE), "world", "workings", "floor_plate_v2"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    plain = ["plain", "split", "hatch", "tread", "patch", "quartered"]
    worn = ["worn_oil", "worn_rust"]
    tiles = []
    for i, k in enumerate(plain + worn):
        tex = make(k, 100 + i)
        rgb, alpha = to_tile(tex)
        # worn tiles sit a touch darker (oil), still inside the +/-3% check
        tgt = TARGET * (0.975 if k.startswith("worn") else 1.0)
        rgb = match_mean(rgb, alpha, tgt)
        name = f"floor_plate_{i:02d}.png" if i < len(plain) else f"floor_plate_wear_{i - len(plain):02d}.png"
        tp.to_png(rgb, alpha).save(os.path.join(a.out, name))
        tiles.append({"file": name, "weight": 10 if i < len(plain) else 4, "kind": "plain" if i < len(plain) else "worn", "look": k})
    meta = {"w": 64, "h": 32, "anchor": [32, 16], "tier": "workings",
            "_note": "floor_plate v2 (art director 2026-12-04, review 7.1): cold grey deck steel, one plate per tile, seams on the tile edges. Plain tiles weight 10, worn 4 (as floor_rock_set). files[] kept for the old loader.",
            "tiles": tiles, "files": [t["file"] for t in tiles]}
    with open(os.path.join(a.out, "floor_plate.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print("wrote", len(tiles), "tiles to", a.out)


if __name__ == "__main__":
    main()
