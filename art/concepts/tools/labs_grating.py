"""Labs second floor (review_2026-12-04 item 7.5, art_needs item 13): open steel floor grating.

Same method as deck_plate.py: a procedural seamless top-down texture per tile (one grating
panel per tile, a solid steel rim on the tile edges), projected with tile_project.floor_tile,
then each tile's mean pulled onto one target so variants never patchwork.

Reads as a different floor from the pale Labs tile by value and pattern, not hue: darker
overall (the void under the bars is near-black), the same cold Labs grey, bold bars at a
4-px pitch so the pattern survives 1x. Under the bars: pipes and cable trays, dimly seen.

  python tools/labs_grating.py [--out ../world/labs/floor_grating]

6 plain (straight, crosswise, drain, access plate, cable run, bent bar) + 2 worn (chemical
seep under the grate, missing bars).
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import deck_plate as dp  # noqa: E402
import tile_project as tp  # noqa: E402

N = dp.N
XX, YY = dp.XX, dp.YY
TARGET = np.array([50, 56, 57], np.float32) / 255     # after grade: darker and a touch colder than floor_tile (75,82,75)
STEEL = np.array([0.58, 0.62, 0.63], np.float32)
VOID = np.array([0.035, 0.04, 0.045], np.float32)
PIPE = np.array([0.20, 0.22, 0.22], np.float32)
CHEM = np.array([0.19, 0.20, 0.07], np.float32)        # the Labs chem olive (#303112 family)
PITCH = 28                                             # texels: 256 / 36 px per tile edge ~ 7 texels per px -> 4 px
BAR = 13


def bars(axis, offset=0.0):
    t = (XX if axis == 0 else YY) + offset
    return (t % PITCH) < BAR


def build(kind, seed):
    rng = np.random.default_rng(seed)
    n1 = dp.fbm(rng)
    # the space under the grating: void with pipes / trays running across, dim
    under = np.broadcast_to(VOID, (N, N, 3)).copy()
    for _ in range(int(rng.integers(1, 3))):
        y = rng.uniform(30, 226); w = rng.uniform(14, 26)
        p = np.abs(YY - y) < w / 2
        shade = 0.7 + 0.5 * (1 - np.abs(YY - y) / (w / 2))
        under[p] = (PIPE * shade[..., None])[p]
    if kind == "cables":
        for k in range(4):
            y = 96 + k * 16 + rng.uniform(-3, 3)
            c = np.abs(YY - y - 6 * np.sin(XX / 40 + k)) < 4
            under[c] = np.array([0.16, 0.12, 0.08]) if k % 2 else np.array([0.10, 0.12, 0.14])
    if kind == "worn_chem":
        cx, cy = rng.uniform(70, 186, 2)
        on = dp.fbm(rng, ((4, 0.5), (8, 0.3), (32, 0.2)))
        blob = np.clip(1.3 - np.hypot(XX - cx, YY - cy) / 80 + (on - 0.5) * 1.2, 0, 1)
        under = under * (1 - blob[..., None]) + CHEM * blob[..., None] * (0.7 + 0.6 * on[..., None])
    # bars: main bars along one axis, thin cross rods every 2 pitches along the other
    axis = 1 if kind == "cross" else 0
    main = bars(axis)
    t2 = (YY if axis == 0 else XX)
    rods = (t2 % (PITCH * 2)) < 5
    grate = main | rods
    # bar lighting: upper-left edge of each bar lit, far edge dark (light from the upper left)
    tb = ((XX if axis == 0 else YY) % PITCH)
    bar_shade = np.where(tb < 3, 1.25, np.where(tb > BAR - 3, 0.62, 1.0))
    face = STEEL * (0.82 + 0.25 * (n1[..., None] - 0.5))
    top = face * np.where(main, bar_shade, 0.9)[..., None]
    rgb = np.where(grate[..., None], top, under)
    # cast shadow of bars on what lies beneath (offset down-right)
    sh = np.roll(np.roll(grate, 6, 0), 6, 1) & ~grate
    rgb[sh] *= 0.45
    if kind == "bent":
        # one bar bowed down into the void: break it and darken
        b0 = PITCH * int(rng.integers(3, 6))
        seg = (XX >= b0) & (XX < b0 + BAR) & (np.abs(YY - 128) < 46)
        rgb[seg] = (rgb[seg] * 0.45 + under[seg] * 0.3)
    if kind == "worn_missing":
        for b in rng.choice(np.arange(2, 7), 2, replace=False):
            b0 = PITCH * int(b)
            y0 = rng.uniform(60, 120); y1 = y0 + rng.uniform(50, 90)
            seg = (XX >= b0 - 1) & (XX < b0 + BAR + 1) & (YY > y0) & (YY < y1) & ~rods
            rgb[seg] = VOID * 0.6
    if kind in ("drain", "access"):
        # a solid plate set into the grate (centre)
        if kind == "drain":
            d = np.hypot(XX - 128, YY - 128)
            plate = d < 58
            rgb[plate] = (STEEL * (0.78 + 0.2 * (n1[..., None] - 0.5)))[plate]
            ring = (d >= 58) & (d < 64)
            rgb[ring] *= 0.35
            holes = (d < 40) & ((np.round((XX - 128) / 12) * 12 - (XX - 128)) ** 2 + (np.round((YY - 128) / 12) * 12 - (YY - 128)) ** 2 < 12)
            rgb[holes] = VOID
        else:
            a, b = 70, 186
            plate = (XX > a) & (XX < b) & (YY > a + 20) & (YY < b - 20)
            rgb[plate] = (STEEL * (0.8 + 0.2 * (n1[..., None] - 0.5)))[plate]
            edge = plate & ~((XX > a + 5) & (XX < b - 5) & (YY > a + 25) & (YY < b - 25))
            rgb[edge & ((XX < a + 5) | (YY < a + 25))] *= 1.2
            rgb[edge & ((XX > b - 5) | (YY > b - 25))] *= 0.6
            for cx, cy in ((a + 12, a + 32), (b - 12, a + 32), (a + 12, b - 32), (b - 12, b - 32)):
                dp.bolt(rgb, np.zeros((N, N), np.float32), cx, cy, 6)
    # solid rim on the tile edge: a steel frame 22 texels wide (~3 px), seam groove at the very edge
    ed, _, _ = dp.edge_dist()
    rim = ed < 22
    rgb[rim] = (STEEL * (0.74 + 0.2 * (n1[..., None] - 0.5)))[rim]
    rgb[ed < 5] *= 0.3
    rgb[((XX >= 5) & (XX < 9)) | ((YY >= 5) & (YY < 9))] *= 1.15
    rgb[(((N - XX) >= 18) & ((N - XX) < 22)) | (((N - YY) >= 18) & ((N - YY) < 22))] *= 0.7
    for cx, cy in ((13, 13), (N - 13, 13), (13, N - 13), (N - 13, N - 13)):
        dp.bolt(rgb, np.zeros((N, N), np.float32), cx, cy, 5)
    # grime and scuffs on the steel only
    gn = dp.fbm(rng, ((8, 0.5), (16, 0.3), (32, 0.2)))
    g = np.clip((gn - 0.58) * 1.4, 0, 0.25)
    rgb = rgb * (1 - g[..., None]) + np.array([0.08, 0.08, 0.08]) * g[..., None]
    return np.clip(rgb, 0, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(HERE), "world", "labs", "floor_grating"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    plain = ["straight", "cross", "drain", "access", "cables", "bent"]
    worn = ["worn_chem", "worn_missing"]
    tiles = []
    for i, k in enumerate(plain + worn):
        tex = build(k, 300 + i)
        rgb, alpha = tp.floor_tile(tex, None, cell=(0, 0))
        tgt = TARGET * (0.975 if k.startswith("worn") else 1.0)
        rgb = dp.match_mean(rgb, alpha, tgt)
        name = f"floor_grating_{i:02d}.png" if i < len(plain) else f"floor_grating_wear_{i - len(plain):02d}.png"
        tp.to_png(rgb, alpha).save(os.path.join(a.out, name))
        tiles.append({"file": name, "weight": 10 if i < len(plain) else 4, "kind": "plain" if i < len(plain) else "worn", "look": k})
    meta = {"w": 64, "h": 32, "anchor": [32, 16], "tier": "labs",
            "_note": "Labs second floor (art director 2026-12-05, review 7.5): open steel grating over a dark service void, one panel per tile with a solid rim on the tile edges. Plain weight 10, worn 4. files[] kept for the old loader.",
            "tiles": tiles, "files": [t["file"] for t in tiles]}
    json.dump(meta, open(os.path.join(a.out, "floor_grating.json"), "w"), indent=1)
    print("wrote", len(tiles), "tiles to", a.out)


if __name__ == "__main__":
    main()
