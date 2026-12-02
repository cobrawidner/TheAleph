"""D1-style grime and breakup for a projected floor set: worn variants, 2x2 feature pieces, rarity weights.

Usage: python floor_wear.py FLOOR.json OUT_PREFIX --tier workings|labs|caves|flesh [--wear 8] [--features 3] [--seed 1]

Takes the plain 64x32 floor tiles listed in FLOOR.json as the common base and paints wear onto copies at 4x in
ground (u, v) space, so marks lie flat on the floor: cracks, chips, stains, grit, puddles, scuffed paths, plus per-tier
damage (Labs: missing/broken ceramic tiles, grime in the grout, water damage; Workings: oil, rust bloom, gravel;
caves: uneven rock, pebbles, damp patches; flesh: veins and wet sheen). Feature pieces are 2x2 cells painted as one
mark across four tiles (place g{i}{j} at (x+i, y+j)).
Writes OUT_PREFIX_wear_NN.png, OUT_PREFIX_feat{k}_g{i}{j}.png and OUT_PREFIX_set.json:
  {"tiles": [{"file", "weight"}], "features": [{"size": [2, 2], "files": {"g00": ...}, "weight"}]}
Weights: each plain tile 10, each worn tile 4 (busier ones 2); a feature is tried per 2x2 block with its weight in
"feature_chance" units (per 100 blocks).
"""
import argparse
import json
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

SS = 4
TW, TH = 64, 32
S = 192                                  # uv canvas pixels per tile unit


def noise(shape, rng, cells, octaves=3):
    out = np.zeros(shape, np.float32); amp = 1.0; tot = 0
    for o in range(octaves):
        n = max(1, int(cells * 2 ** o))
        g = rng.standard_normal((n + 3, n + 3)).astype(np.float32)
        z = ndi.zoom(g, ((shape[0]) / n, (shape[1]) / n), order=3)[:shape[0], :shape[1]]
        out += z * amp; tot += amp; amp *= 0.5
    return out / tot


class UV:
    """A ground-space canvas covering n x n cells; effects are drawn here and sampled into each tile."""
    def __init__(self, n, rng):
        self.n = n; self.rng = rng; self.N = n * S
        self.shape = (self.N, self.N)

    def nz(self, cells, octaves=3):
        return noise(self.shape, self.rng, cells * self.n, octaves)

    def img(self):
        return Image.new("L", (self.N, self.N), 0)


def to_arr(im):
    return np.asarray(im).astype(np.float32) / 255


def draw_cracks(uv, count, width=2, length=(0.4, 1.1), branch=0.35):
    im = uv.img(); d = ImageDraw.Draw(im); rng = uv.rng
    for _ in range(count):
        x, y = rng.uniform(0.1, uv.n - 0.1) * S, rng.uniform(0.1, uv.n - 0.1) * S
        ang = rng.uniform(0, 2 * np.pi); L = rng.uniform(*length) * S
        pts = [(x, y)]; step = S * 0.05
        for i in range(int(L / step)):
            ang += rng.normal(0, 0.45); x += np.cos(ang) * step; y += np.sin(ang) * step
            pts.append((x, y))
            if rng.random() < branch * 0.08:
                a2 = ang + rng.choice([-1, 1]) * rng.uniform(0.6, 1.2); bx, by = x, y; bp = [(bx, by)]
                for _ in range(int(rng.integers(3, 9))):
                    a2 += rng.normal(0, 0.4); bx += np.cos(a2) * step; by += np.sin(a2) * step; bp.append((bx, by))
                d.line(bp, fill=170, width=max(1, width - 1))
        d.line(pts, fill=255, width=width)
    return to_arr(im)


def draw_dots(uv, count, rmin, rmax):
    """Pebbles / grit: returns (body, light, dark) masks; light on the upper-left (ground -u,-v), dark on the lower right."""
    body, lit, drk = uv.img(), uv.img(), uv.img()
    db, dl, dd = ImageDraw.Draw(body), ImageDraw.Draw(lit), ImageDraw.Draw(drk); rng = uv.rng
    for _ in range(count):
        x, y = rng.uniform(0, uv.n * S, 2); r = rng.uniform(rmin, rmax) * S; e = rng.uniform(0.6, 1.0)
        dd.ellipse((x - r + r * 0.35, y - r * e + r * 0.35, x + r + r * 0.35, y + r * e + r * 0.35), fill=255)
        db.ellipse((x - r, y - r * e, x + r, y + r * e), fill=255)
        dl.ellipse((x - r * 0.7, y - r * e * 0.7, x + r * 0.2, y + r * e * 0.2), fill=255)
    b, l, k = to_arr(body), to_arr(lit), to_arr(drk)
    return b, l * b, np.clip(k - b, 0, 1)


def blobs(uv, cells, thresh, soft=0.15):
    n = uv.nz(cells, 3)
    return np.clip((n - thresh) / soft, 0, 1)


def band(uv, width=0.35):
    """A scuffed path across the canvas: soft band along a random direction."""
    rng = uv.rng
    Y, X = np.mgrid[0:uv.N, 0:uv.N].astype(np.float32) / S
    a = rng.uniform(0, np.pi); c = rng.uniform(0.3, uv.n - 0.3)
    dist = np.abs((X - uv.n / 2) * np.sin(a) - (Y - uv.n / 2) * np.cos(a) - (c - uv.n / 2))
    wob = noise(X.shape, rng, 3 * uv.n, 2) * 0.12
    return np.clip(1 - (dist + wob) / width, 0, 1) ** 1.5


# ---------------------------------------------------------------- tier recipes (masks in uv, applied in screen)
def recipe(tier, uv, busy, feature=False):
    """Returns a list of (mask, op, colour/amount)."""
    rng = uv.rng; L = []
    k = 2.2 if feature else 1.0
    def add(m, op, c): L.append((m, op, c))
    # common wear
    if rng.random() < 0.7 or busy:
        add(draw_cracks(uv, int(rng.integers(1, 3) * k), width=2), "dark", 0.55)
    if rng.random() < 0.6:
        add(blobs(uv, 2.5, 0.55 if not busy else 0.35), "dark", 0.35)                 # stains
    g = uv.nz(40, 1)
    add(np.clip((g - 1.6) / 0.3, 0, 1), "light", 0.25); add(np.clip((-g - 1.6) / 0.3, 0, 1), "dark", 0.4)  # grit
    if rng.random() < 0.35 or feature:
        add(band(uv, 0.3 * k), "scuff", 0.22)
    if tier == "labs":
        cells = [(i, j) for i in range(2 * uv.n) for j in range(2 * uv.n)]
        # grime in the grout (seams every half tile)
        Y, X = np.mgrid[0:uv.N, 0:uv.N].astype(np.float32) / S
        sd = np.minimum(np.abs((X * 2) - np.round(X * 2)), np.abs((Y * 2) - np.round(Y * 2))) / 2
        grout = np.clip(1 - sd / 0.022, 0, 1) * (0.6 + 0.4 * (uv.nz(6, 2) > 0))
        add(grout, "tint", (0.10, 0.09, 0.06, 0.65))
        nmiss = (int(rng.integers(2, 4)) if feature else (1 if busy else 0))
        for (i, j) in [cells[q] for q in rng.choice(len(cells), nmiss, replace=False)] if nmiss else []:
            m = ((X >= i / 2) & (X < (i + 1) / 2) & (Y >= j / 2) & (Y < (j + 1) / 2)).astype(np.float32)
            m = ndi.binary_erosion(m, iterations=3).astype(np.float32)
            sub = 0.6 + 0.4 * uv.nz(12, 2)
            add(m, "replace", ("subfloor", sub))
            # inner shadow on the near-light (NW, NE) edges of the hole, lit lip on the far edges
            sh = m * np.clip(1 - np.minimum(X - i / 2, Y - j / 2) / 0.06, 0, 1)
            add(sh, "dark", 0.6)
            ring = ndi.binary_dilation(m > 0, iterations=6) & (m == 0)
            add(ring.astype(np.float32) * (uv.nz(30, 1) > 0.2), "dark", 0.45)    # chipped edges
        if busy or feature:
            add(draw_cracks(uv, 2, width=1, length=(0.2, 0.5)), "dark", 0.5)     # broken tiles
            wd = blobs(uv, 1.6, 0.6, 0.25)
            edge = np.clip(wd * (1 - wd) * 4, 0, 1)
            add(wd, "tint", (0.30, 0.22, 0.12, 0.35)); add(edge, "tint", (0.22, 0.15, 0.08, 0.5))   # water damage
    elif tier == "workings":
        if busy or feature or rng.random() < 0.5:
            oil = blobs(uv, 2.0, 0.75 if not feature else 0.45, 0.1)
            add(oil, "tint", (0.03, 0.03, 0.035, 0.8))
            sheen = oil * np.clip((uv.nz(10, 1) - 0.8) / 0.3, 0, 1)
            add(sheen, "tint", (0.22, 0.24, 0.30, 0.5))
        if rng.random() < 0.6 or feature:
            add(blobs(uv, 3.0, 0.7, 0.2), "tint", (0.40, 0.20, 0.08, 0.45))      # rust bloom
        b, l, dk = draw_dots(uv, int(rng.integers(6, 18) * k), 0.01, 0.028)       # gravel
        add(dk, "dark", 0.5); add(b, "tint", (0.32, 0.29, 0.25, 0.8)); add(l, "light", 0.3)
    elif tier == "caves":
        add(np.clip(uv.nz(1.5, 3), -1, 1) * 0 + np.clip(0.5 + 0.5 * uv.nz(1.5, 3), 0, 1), "relief", 0.35)   # uneven rock
        if busy or feature or rng.random() < 0.5:
            add(blobs(uv, 1.8, 0.4 if feature else 0.55, 0.3), "dark", 0.55)     # damp patches
        b, l, dk = draw_dots(uv, int(rng.integers(5, 14) * k), 0.012, 0.035)      # pebbles
        add(dk, "dark", 0.6); add(b, "tint", (0.20, 0.21, 0.22, 0.8)); add(l, "light", 0.35)
        if feature:
            add(draw_cracks(uv, 2, width=5, length=(1.2, 1.8), branch=0.8), "dark", 0.75)   # fissure
    elif tier == "flesh":
        vn = draw_cracks(uv, int(rng.integers(2, 4) * k), width=3, length=(0.6, 1.4), branch=0.9)
        add(ndi.gaussian_filter(vn, 2), "tint", (0.08, 0.01, 0.03, 0.9))          # veins
        add(np.roll(ndi.gaussian_filter(vn, 2), (-3, -3), (0, 1)) * (1 - vn), "light", 0.18)
        ridge = 1 - np.abs(uv.nz(4, 2)) * 3
        add(np.clip((ridge - 0.75) / 0.2, 0, 1) * (0.5 + 0.5 * (uv.nz(2, 1) > 0)), "sheen", 0.45)   # wet sheen
        if feature:
            add(blobs(uv, 1.2, 0.3, 0.3), "tint", (0.25, 0.04, 0.08, 0.35))
    return L


def apply(rgb, masks, sample):
    for m, op, c in masks:
        a = sample(m)[..., None]
        if op == "dark":
            rgb = rgb * (1 - c * a)
        elif op == "light":
            rgb = rgb + (1 - rgb) * c * a
        elif op == "scuff":
            lum = rgb.mean(-1, keepdims=True)
            rgb = rgb * (1 - a * c) + (lum * 1.25) * (a * c)
        elif op == "relief":
            rgb = rgb * (1 + c * (a - 0.5))
        elif op == "sheen":
            rgb = rgb + (np.array([0.55, 0.40, 0.42]) - rgb).clip(0) * c * a
        elif op == "tint":
            col = np.array(c[:3]); s = c[3]
            rgb = rgb * (1 - a * s) + col * (a * s)
        elif op == "replace":
            sub = sample(c[1])[..., None]
            col = np.array([0.16, 0.15, 0.13]) * (0.7 + 0.5 * sub)
            rgb = rgb * (1 - a) + col * a
    return np.clip(rgb, 0, 1)


def screen_uv():
    Y, X = np.mgrid[0:TH * SS, 0:TW * SS].astype(np.float32) + 0.5
    dx = (X - TW * SS / 2) / (TW * SS / 2); dy = (Y - TH * SS / 2) / (TH * SS / 2)
    return (dx + dy + 1) / 2, (dy - dx + 1) / 2


def sampler(ou, ov):
    u, v = screen_uv()
    U = np.clip((u + ou) * S, 0, None); V = np.clip((v + ov) * S, 0, None)
    def f(m):
        return ndi.map_coordinates(m, [V.ravel(), U.ravel()], order=1, mode="nearest").reshape(U.shape)
    return f


def shrink(rgb4, a4):
    h, w = a4.shape[0] // SS, a4.shape[1] // SS
    m = a4.reshape(h, SS, w, SS); cov = m.mean((1, 3))
    col = (rgb4 * a4[..., None]).reshape(h, SS, w, SS, 3).sum((1, 3)) / np.maximum(m.sum((1, 3)), 1e-6)[..., None]
    return Image.fromarray(np.dstack([(np.clip(col, 0, 1) * 255).astype(np.uint8), ((cov >= 0.5) * 255).astype(np.uint8)]), "RGBA")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("floor_json"); ap.add_argument("out_prefix")
    ap.add_argument("--tier", required=True, choices=["workings", "labs", "caves", "flesh"])
    ap.add_argument("--wear", type=int, default=8); ap.add_argument("--features", type=int, default=3)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    fdir = os.path.dirname(os.path.abspath(a.floor_json))
    fm = json.load(open(a.floor_json))
    files = [f for f in fm["files"] if "_g" not in f]
    if not files:                       # a continuous grid set: use the random variants beside it if there are any
        import glob
        pre = os.path.splitext(os.path.basename(a.floor_json))[0]
        files = sorted(os.path.basename(p) for p in glob.glob(os.path.join(fdir, pre + "_[0-9][0-9].png"))) or fm["files"]
    ims = [Image.open(os.path.join(fdir, f)).convert("RGBA").resize((TW * SS, TH * SS), Image.NEAREST) for f in files]
    bases = [np.asarray(im).astype(np.float32)[..., :3] / 255 for im in ims]
    alphas = [(np.asarray(im)[..., 3] > 127).astype(np.float32) for im in ims]
    odir = os.path.dirname(os.path.abspath(a.out_prefix)); stem = os.path.basename(a.out_prefix)
    tiles = [{"file": f, "weight": 10, "kind": "plain"} for f in files]
    for i in range(a.wear):
        busy = i >= a.wear - max(2, a.wear // 3)
        uv = UV(1, rng); bi = int(rng.integers(len(bases)))
        rgb = apply(bases[bi].copy(), recipe(a.tier, uv, busy), sampler(0, 0))
        fn = f"{stem}_wear_{i:02d}.png"; shrink(rgb, alphas[bi]).save(os.path.join(odir, fn))
        tiles.append({"file": fn, "weight": 2 if busy else 4, "kind": "busy" if busy else "worn"})
    feats = []
    for k in range(a.features):
        uv = UV(2, rng); masks = recipe(a.tier, uv, True, feature=True); fd = {}
        for i in range(2):
            for j in range(2):
                bi = int(rng.integers(len(bases)))
                rgb = apply(bases[bi].copy(), masks, sampler(i, j))
                fn = f"{stem}_feat{k}_g{i}{j}.png"; shrink(rgb, alphas[bi]).save(os.path.join(odir, fn)); fd[f"g{i}{j}"] = fn
        feats.append({"size": [2, 2], "files": fd, "weight": 1})
    meta = {"w": TW, "h": TH, "anchor": [32, 16], "tier": a.tier, "tiles": tiles, "features": feats,
            "feature_chance": 6,
            "place": "pick tiles by weight; per free 2x2 block, with probability feature_chance% place a feature "
                     "(g{i}{j} at (x+i, y+j)); decals still go on top",
            "files": [t["file"] for t in tiles]}
    json.dump(meta, open(a.out_prefix + "_set.json", "w"), indent=1)
    print(a.tier, len(tiles), "tiles,", len(feats), "features ->", a.out_prefix + "_set.json")


if __name__ == "__main__":
    main()
