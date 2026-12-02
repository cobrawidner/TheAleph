"""Shore (bank) tiles for a fluid that sits in a floor, D1-cave style.

Usage: python brine_banks.py FLOOR_SET.json OUT_DIR [--variants 2] [--name brine_bank]

A bank tile is an OVERLAY for a floor cell that is land but touches fluid. The engine draws the fluid tile
(e.g. fluid_anim_gXY) on that cell first, then the bank overlay on top: the overlay is transparent where the fluid
reaches into the cell and opaque elsewhere (wet slime lip, crusted mineral rim with salt rings, a darker damp band,
then plain floor), so the animated fluid sits inside the shore cleanly.

Grid convention (same as mock_scene / the engine): screen = ((x-y)*32, (x+y)*16).
Neighbour names: SE = (x+1, y), SW = (x, y+1), NW = (x-1, y), NE = (x, y-1),
                 S = (x+1, y+1), E = (x+1, y-1), N = (x-1, y-1), W = (x-1, y+1).
Every 8-neighbour combination is generated in its reduced "blob" form (a diagonal only counts when both edges
beside it are land), 47 cases, each with --variants versions. The shoreline is irregular inside a tile but meets
the tile boundary at a fixed depth, so any variant joins any neighbour.
bank.json lists: bits (mask bit per neighbour), by_mask {reduced mask: [files]}, and named pieces for the
12 classic cases: edge_SE/SW/NW/NE, outer_S/E/N/W (only that diagonal is fluid), inner_S/E/N/W (two edges).
"""
import argparse
import json
import os

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

SS = 4
TW, TH = 64, 32
NB = {"SE": (1, 0), "SW": (0, 1), "NW": (-1, 0), "NE": (0, -1), "S": (1, 1), "E": (1, -1), "N": (-1, -1), "W": (-1, 1)}
ORDER = ["NE", "E", "SE", "S", "SW", "W", "NW", "N"]          # bit i = ORDER[i]
DIAG_EDGES = {"S": ("SE", "SW"), "E": ("SE", "NE"), "N": ("NW", "NE"), "W": ("NW", "SW")}


def reduce_mask(m):
    s = {k for i, k in enumerate(ORDER) if m >> i & 1}
    for d, (a, b) in DIAG_EDGES.items():
        if d in s and (a in s or b in s):
            s.discard(d)                          # covered by the edge band already
    return sum(1 << ORDER.index(k) for k in s)


def noise(shape, rng, cells, octaves=3):
    out = np.zeros(shape, np.float32); amp = 1.0; tot = 0
    for o in range(octaves):
        n = cells * 2 ** o
        g = rng.standard_normal((n + 3, n + 3)).astype(np.float32)
        z = ndi.zoom(g, (shape[0] / n, shape[1] / n), order=3)[:shape[0], :shape[1]]
        out += z * amp; tot += amp; amp *= 0.5
    return out / tot


def uv_grid():
    Y, X = np.mgrid[0:TH * SS, 0:TW * SS].astype(np.float32) + 0.5
    dx = (X - TW * SS / 2) / (TW * SS / 2); dy = (Y - TH * SS / 2) / (TH * SS / 2)
    u = (dx + dy + 1) / 2; v = (dy - dx + 1) / 2
    inside = (np.abs(dx) + np.abs(dy)) <= 1.0
    return u, v, inside


def dist_to_cell(u, v, cx, cy):
    """Distance in tile units from (u, v) to the unit square of neighbour cell (cx, cy)."""
    ddx = np.maximum(np.maximum(cx - u, 0), u - (cx + 1))
    ddy = np.maximum(np.maximum(cy - v, 0), v - (cy + 1))
    return np.sqrt(ddx ** 2 + ddy ** 2)


def bank_tile(base4, alpha4, fluid_set, rng, depth=0.30, style="brine"):
    u, v, inside = uv_grid()
    H, W = u.shape
    if not fluid_set:
        return None
    d = np.full(u.shape, 9.0, np.float32)
    for k in fluid_set:
        d = np.minimum(d, dist_to_cell(u, v, *NB[k]))
    win = np.clip(np.sin(np.pi * np.clip(u, 0, 1)) * np.sin(np.pi * np.clip(v, 0, 1)), 0, 1) ** 0.6
    n1 = noise((H, W), rng, 3); n2 = noise((H, W), rng, 7, 2)
    shore = depth + win * (0.14 * n1 + 0.04 * n2)              # irregular, but exact `depth` on the tile boundary
    t = d - shore                                              # <0 fluid, >0 land; tile units
    fluid = t < 0
    rgb = base4.copy()
    if style == "void":                           # a crumbling edge over the void: no water, just a broken rock lip
        dn = 0.5 + 0.5 * noise((H, W), rng, 9, 2)
        near = np.clip(1 - t / 0.18, 0, 1) ** 1.3
        rgb *= (1 - 0.55 * near * (0.7 + 0.3 * dn))[..., None]                 # loose dark rubble toward the drop
        gy, gx = np.gradient(t)
        lit = np.clip(-(gx * 0.5 + gy) * 60, -1, 1)
        lip = np.clip(1 - np.abs(t - 0.02) / 0.025, 0, 1)
        rgb *= (1 + 0.5 * lip * lit)[..., None]
        b, _ = (noise((H, W), rng, 25, 1) > 1.0), None                           # a few stones at the very edge
        rgb = np.where((b & (t > 0) & (t < 0.08))[..., None], rgb * 1.5 + 0.05, rgb)
        alpha = alpha4 * (~fluid)
        return np.clip(rgb, 0, 1), alpha
    # damp band: darker floor near the water
    damp = np.clip(1 - t / 0.26, 0, 1) ** 1.2
    dn = 0.5 + 0.5 * noise((H, W), rng, 9, 2)
    rgb *= (1 - 0.6 * damp * (0.7 + 0.3 * dn))[..., None]
    # crusted mineral rim: a broken, mottled band of pale salt with faint concentric rings (old water levels)
    mott = noise((H, W), rng, 13, 2)
    band = np.clip(1 - np.abs(t - 0.09) / 0.08, 0, 1)
    crust = band * np.clip(0.55 + 1.6 * mott, 0, 1)
    rings = 0.5 + 0.5 * np.sin(t * 150 + 4 * n2)
    crust_col = np.array([0.42, 0.43, 0.38]) * (0.7 + 0.45 * rings)[..., None] * (0.85 + 0.3 * dn)[..., None]
    rgb = rgb * (1 - crust[..., None] * 0.8) + crust_col * (crust[..., None] * 0.8)
    # eroded rock lip: light on the side facing the upper-left key light, dark under it
    gy, gx = np.gradient(t)
    lit = np.clip(-(gx * 0.5 + gy) * 60, -1, 1)
    lip = np.clip(1 - np.abs(t - 0.025) / 0.03, 0, 1)
    rgb *= (1 + 0.35 * lip * lit)[..., None]
    # slime where the brine laps: dark green-teal, flecked, faint glow at the waterline
    slime = np.clip(1 - t / 0.06, 0, 1) ** 0.7 * (t >= 0)
    fleck = noise((H, W), rng, 21, 1) > 0.6
    slime_col = np.where(fleck[..., None], [0.16, 0.36, 0.27], [0.06, 0.16, 0.11])
    glow = np.clip(1 - t / 0.012, 0, 1)[..., None] * np.array([0.10, 0.35, 0.24])
    rgb = rgb * (1 - slime[..., None]) + (slime_col + glow) * slime[..., None]
    # murky shallows: a thin opaque strip of scummed water just inside the shoreline (static scum on moving brine)
    shallow = (t < 0) & (t > -0.045 - 0.02 * n2)
    scum = np.where((noise((H, W), rng, 17, 1) > 0.3)[..., None], [0.10, 0.24, 0.17], [0.03, 0.10, 0.07])
    rgb = np.where(shallow[..., None], scum, rgb)
    alpha = alpha4 * (~fluid | shallow)
    return np.clip(rgb, 0, 1), alpha


def shrink(rgb4, a4):
    h, w = a4.shape[0] // SS, a4.shape[1] // SS
    m = a4.reshape(h, SS, w, SS); cov = m.mean((1, 3))
    col = (rgb4 * a4[..., None]).reshape(h, SS, w, SS, 3).sum((1, 3)) / np.maximum(m.sum((1, 3)), 1e-6)[..., None]
    return Image.fromarray(np.dstack([(np.clip(col, 0, 1) * 255).astype(np.uint8), ((cov >= 0.5) * 255).astype(np.uint8)]), "RGBA")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("floor_json"); ap.add_argument("out_dir")
    ap.add_argument("--variants", type=int, default=2); ap.add_argument("--name", default="brine_bank")
    ap.add_argument("--depth", type=float, default=0.30); ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--style", default="brine", choices=["brine", "void"])
    a = ap.parse_args()
    fdir = os.path.dirname(os.path.abspath(a.floor_json))
    fm = json.load(open(a.floor_json))
    files = fm["files"] if isinstance(fm["files"][0], str) else [f["file"] for f in fm["files"]]
    ims = [Image.open(os.path.join(fdir, f)).convert("RGBA").resize((TW * SS, TH * SS), Image.NEAREST) for f in files]
    bases = [np.asarray(im).astype(np.float32)[..., :3] / 255 for im in ims]
    alphas = [(np.asarray(im)[..., 3] > 127).astype(np.float32) for im in ims]
    os.makedirs(a.out_dir, exist_ok=True)
    rng = np.random.default_rng(a.seed)
    by_mask = {}
    masks = sorted({reduce_mask(m) for m in range(256)})
    for m in masks:
        if m == 0:
            continue
        s = {k for i, k in enumerate(ORDER) if m >> i & 1}
        out = []
        for vi in range(a.variants):
            bi = (m * 3 + vi) % len(bases)
            rgb, al = bank_tile(bases[bi], alphas[bi], s, rng, a.depth, a.style)
            fn = f"{a.name}_{m:03d}_{vi}.png"
            shrink(rgb, al).save(os.path.join(a.out_dir, fn)); out.append(fn)
        by_mask[str(m)] = out
    named = {}
    for e in ["SE", "SW", "NW", "NE"]:
        named["edge_" + e] = {"fluid": [e], "mask": 1 << ORDER.index(e)}
    for dgl in ["S", "E", "N", "W"]:
        named["outer_" + dgl] = {"fluid": [dgl], "mask": 1 << ORDER.index(dgl)}
        a1, b1 = DIAG_EDGES[dgl]
        named["inner_" + dgl] = {"fluid": [a1, b1], "mask": (1 << ORDER.index(a1)) | (1 << ORDER.index(b1))}
    for k, v in named.items():
        v["files"] = by_mask[str(v["mask"])]
    meta = {"w": TW, "h": TH, "anchor": [32, 16], "kind": "bank_overlay",
            "use": "on a LAND cell with any fluid neighbour: draw the fluid tile first, then by_mask[reduce(mask)] on top",
            "bits": {k: 1 << i for i, k in enumerate(ORDER)},
            "neighbours": {k: list(v) for k, v in NB.items()},
            "reduce": "drop a diagonal bit (S/E/N/W) when either edge bit beside it is set: S<-SE,SW  E<-SE,NE  N<-NW,NE  W<-NW,SW",
            "named": named, "by_mask": by_mask}
    json.dump(meta, open(os.path.join(a.out_dir, a.name + ".json"), "w"), indent=1)
    print(len(by_mask), "masks x", a.variants, "->", a.out_dir)


if __name__ == "__main__":
    main()
