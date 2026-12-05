"""C1 (d1_art_research.md): one shared set of colour ramps, D1-style, and an
ordered-dither quantizer that maps the game's world and actor art onto it.

D1's coherence comes from one 256-colour palette of 16-step ramps; its grain
from dithering. This builds:
  * BASE ramps shared by everything: k-means over all world and actor pixels
    (in Oklab), each centre stretched into a 16-step ramp from near-black to
    near-white with chroma falling off at both ends;
  * ACCENT ramps per tier: the tier's own most saturated colours (2 ramps).
Then every PNG under art/game/world and art/game/actors is quantized to
"base + its tier's accents" with a light 4x4 Bayer dither, and written to an
output folder with the same layout (a preview; the game reads it with
ALEPH_ART_ROOT=res://art/game_c1/).

  python tools/ramp_palette.py [--out ../game_c1] [--base 12] [--accents 2] [--dither 0.03]

Writes palette swatches to out/c1_palette_<tier>.png.
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CONCEPTS = os.path.dirname(HERE)
GAME = os.path.join(os.path.dirname(CONCEPTS), "game")

# World folders and the tier whose accents they get; actors and ground items
# get the base ramps only (they appear on every tier).
TIER_OF = {"workings": "workings", "labs": "halcyon", "caves": "antechamber",
           "flesh": "dreaming_flesh", "town": "town", "ground_items": None}

BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], dtype=np.float32) / 16.0 - 0.5


# --- Oklab -------------------------------------------------------------------

def srgb_to_linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def rgb_to_oklab(rgb):
    lin = srgb_to_linear(rgb)
    m1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
                   [0.2119034982, 0.6806995451, 0.1073969566],
                   [0.0883024619, 0.2817188376, 0.6299787005]])
    lms = np.cbrt(lin @ m1.T)
    m2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
                   [1.9779984951, -2.4285922050, 0.4505937099],
                   [0.0259040371, 0.7827717662, -0.8086757660]])
    return lms @ m2.T


def oklab_to_rgb(lab):
    m2i = np.array([[1.0, 0.3963377774, 0.2158037573],
                    [1.0, -0.1055613458, -0.0638541728],
                    [1.0, -0.0894841775, -1.2914855480]])
    lms = (lab @ m2i.T) ** 3
    m1i = np.array([[4.0767416621, -3.3077115913, 0.2309699292],
                    [-1.2684380046, 2.6097574011, -0.3413193965],
                    [-0.0041960863, -0.7034186147, 1.7076147010]])
    return linear_to_srgb(lms @ m1i.T)


# --- palette -------------------------------------------------------------------

def kmeans(x, k, iters=30, seed=1):
    rng = np.random.default_rng(seed)
    centres = x[rng.choice(len(x), k, replace=False)]
    for _ in range(iters):
        d = ((x[:, None, :] - centres[None, :, :]) ** 2).sum(-1)
        lab = d.argmin(1)
        for j in range(k):
            pts = x[lab == j]
            if len(pts):
                centres[j] = pts.mean(0)
    return centres


def ramp(centre, steps=16):
    """A 16-step ramp through `centre`'s hue: lightness from near-black to
    near-white, chroma full near the centre's own lightness, less at the ends."""
    L, a, b = centre
    chroma = np.hypot(a, b)
    hue = np.arctan2(b, a)
    out = []
    for i in range(steps):
        li = 0.06 + 0.88 * i / (steps - 1)
        f = min(li / max(L, 1e-3), (1 - li) / max(1 - L, 1e-3), 1.0) ** 0.6
        c = chroma * f
        out.append([li, c * np.cos(hue), c * np.sin(hue)])
    return np.array(out)


def pixels(paths, cap=400000, seed=2):
    """Opaque pixels of these images in Oklab, thinned to at most `cap`."""
    chunks = []
    for p in paths:
        im = np.asarray(Image.open(p).convert("RGBA"), dtype=np.float32) / 255.0
        px = im.reshape(-1, 4)
        px = px[px[:, 3] > 0.5, :3]
        if len(px) > 4000:
            px = px[np.random.default_rng(len(px)).choice(len(px), 4000, replace=False)]
        chunks.append(px)
    allpx = np.concatenate(chunks) if chunks else np.zeros((0, 3))
    if len(allpx) > cap:
        allpx = allpx[np.random.default_rng(seed).choice(len(allpx), cap, replace=False)]
    return rgb_to_oklab(allpx)


def pngs(root):
    for dirpath, _, files in os.walk(root):
        for f in files:
            if f.lower().endswith(".png"):
                yield os.path.join(dirpath, f)


def build(base_k, accent_k):
    world = os.path.join(GAME, "world")
    by_tier = {t: list(pngs(os.path.join(world, folder))) for folder, t in TIER_OF.items() if t}
    every = [p for ps in by_tier.values() for p in ps] + list(pngs(os.path.join(world, "ground_items"))) \
        + list(pngs(os.path.join(GAME, "actors")))
    print("sampling %d images for the base ramps" % len(every))
    base_px = pixels(every)
    # Cluster on colour, not lightness: the ramps supply every lightness.
    hue_space = base_px.copy()
    hue_space[:, 0] *= 0.35
    centres = kmeans(hue_space, base_k)
    centres[:, 0] /= 0.35
    base = np.concatenate([ramp(c) for c in centres])
    palettes = {"base": base}
    for tier, paths in by_tier.items():
        px = pixels(paths, cap=150000)
        # The tier's colour cast, not its few loudest pixels: cluster the more
        # coloured half of its pixels by hue (the ramps supply the lightness).
        chroma = np.hypot(px[:, 1], px[:, 2])
        tinted = px[chroma > np.percentile(chroma, 50)].copy()
        tinted[:, 0] *= 0.35
        acc = kmeans(tinted, accent_k, seed=3)
        acc[:, 0] /= 0.35
        # Push each accent's chroma up a little so its ramp outweighs the
        # nearby base ramps for the pixels that carry the cast.
        acc[:, 1:] *= 1.25
        palettes[tier] = np.concatenate([base] + [ramp(c) for c in acc])
    return palettes


def swatch(pal, path):
    rows = len(pal) // 16
    rgb = (oklab_to_rgb(pal).reshape(rows, 16, 3) * 255).astype(np.uint8)
    Image.fromarray(rgb).resize((16 * 16, rows * 16), Image.NEAREST).save(path)


# --- quantize ------------------------------------------------------------------

def quantize(src, dst, pal_lab, dither):
    im = np.asarray(Image.open(src).convert("RGBA"), dtype=np.float32) / 255.0
    h, w = im.shape[:2]
    lab = rgb_to_oklab(im[..., :3].reshape(-1, 3)).reshape(h, w, 3)
    # A light ordered dither on lightness only: grain, not noise.
    lab[..., 0] += np.tile(BAYER4, (h // 4 + 1, w // 4 + 1))[:h, :w] * dither
    flat = lab.reshape(-1, 3)
    alpha = im[..., 3].reshape(-1)
    idx = np.zeros(len(flat), dtype=np.int32)
    solid = np.nonzero(alpha > 0.0)[0]
    pal_rgb = oklab_to_rgb(pal_lab)
    for s in range(0, len(solid), 65536):
        part = solid[s:s + 65536]
        d = ((flat[part, None, :] - pal_lab[None, :, :]) ** 2).sum(-1)
        idx[part] = d.argmin(1)
    out = np.concatenate([pal_rgb[idx], alpha[:, None]], 1).reshape(h, w, 4)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(dst)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(CONCEPTS), "game_c1"))
    ap.add_argument("--base", type=int, default=12)
    ap.add_argument("--accents", type=int, default=2)
    ap.add_argument("--dither", type=float, default=0.03)
    args = ap.parse_args()
    palettes = build(args.base, args.accents)
    os.makedirs(os.path.join(CONCEPTS, "out"), exist_ok=True)
    for name, pal in palettes.items():
        swatch(pal, os.path.join(CONCEPTS, "out", "c1_palette_%s.png" % name))
    with open(os.path.join(CONCEPTS, "out", "c1_palette.json"), "w") as f:
        json.dump({k: (oklab_to_rgb(v) * 255).round().astype(int).tolist() for k, v in palettes.items()}, f)
    jobs = []
    for folder, tier in TIER_OF.items():
        for p in pngs(os.path.join(GAME, "world", folder)):
            jobs.append((p, palettes[tier] if tier else palettes["base"]))
    for p in pngs(os.path.join(GAME, "actors")):
        jobs.append((p, palettes["base"]))
    for i, (p, pal) in enumerate(jobs):
        rel = os.path.relpath(p, GAME)
        quantize(p, os.path.join(args.out, rel), pal, args.dither)
        if i % 100 == 0:
            print("%d / %d  %s" % (i, len(jobs), rel), flush=True)
    print("wrote %d images to %s" % (len(jobs), args.out))


if __name__ == "__main__":
    sys.exit(main())
