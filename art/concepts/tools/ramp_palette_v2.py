"""C1 v2 (review_2026-12-04 section 4): shared ramps with protected tier accents,
chroma-weighted matching and texture-aware dither, Bayer or error diffusion.

Changes from ramp_palette.py (v1):
  * accents are hand-seeded from the style bible, 4 ramps per tier, instead of
    k-means over the loudest pixels (v1 drained the Labs cyan and Workings rust);
  * nearest colour uses a weighted Oklab distance, dL^2 + CHROMA_W * (da^2 + db^2),
    so a coloured pixel can't fall onto a grey ramp (and a grey one onto a coloured);
  * dither strength follows local contrast (3x3 lightness std): DITHER_HI on
    textured areas, none on flat ones (no Bayer grid on flat wall tops);
  * ramp steps packed toward the dark end (gamma 1.45), where most of the art lives;
  * --mode ed: serpentine Floyd-Steinberg on lightness only (hue error is not
    spread, so colours don't crawl), with the error scaled by the same texture
    factor and clamped;
  * quantizes from the untouched sources in art/game (never re-quantizes), plus
    any override folder (--extra SRC=REL, e.g. the floor_plate v2 set).

The base ramps are v1's (k-means over every world and actor pixel), so v1 and v2
differ only in the accents, the matching and the dither.

  python tools/ramp_palette_v2.py --mode bayer --out out/game_c1_bayer --folders workings town ground_items
  python tools/ramp_palette_v2.py --mode ed    --out out/game_c1_ed    --folders workings town ground_items
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ramp_palette as v1  # noqa: E402

CONCEPTS = v1.CONCEPTS
GAME = v1.GAME

CHROMA_W = 2.5
DITHER_HI = 0.03
DITHER_LO = 0.0
ED_GAIN = 0.85
ED_CLAMP = 0.05

# Style bible accents (light and set dressing only), 4 ramps per tier (Halcyon 5: chem yellow-green added 2026-12-05).
ACCENTS = {
    "workings": ["#f09a18", "#7a3a18", "#a8582a", "#5c6064"],        # sodium, rust, hot rust, cold deck steel (floor_plate v2)
    "halcyon": ["#4fe6f2", "#5b7c92", "#6e7c72", "#c8ccc4", "#303112"],  # sterile cyan, cold steel-teal, Labs floor cast (green-grey, measured), dirty white, chem olive (decal_chemical's own colour #30311a, chroma x1.3; a bright #b8c84a ramp was never picked by its low-chroma pixels)
    "antechamber": ["#6ae04e", "#4a6a3a", "#c89a5a", "#43514c"],     # bio green, moss, wax amber, cave rock cast (measured #202322, chroma x4; was violet-grey #5a4e5c, which let the near-grey floor fall onto a warm base ramp and go brown)
    "dreaming_flesh": ["#7c1828", "#58247a", "#b06060", "#8a7a3a"],  # deep red, violet, flesh pink, bile
    "town": ["#f09a18", "#7a3a18", "#5b7c92", "#5c6064"],            # sodium, rust, Ficciones steel blue, cold steel
}

# Characters (2026-12-05): the colours the shared base ramps lost on them (measured over every
# actor's sheet: pixels whose chroma fell by 40%+), so glows and skins keep their hue.
ACTOR_ACCENTS = ["#c8883a", "#a8582a", "#e04848", "#5e9a48", "#6a8a4e", "#7a4ad0"]
# brass/gold, hot rust (specimen ignis), hot red, sea green (shaft drinker), moss green
# (drowned voice), psionic violet (avatar chest, geometry wraith core)


def hex_lab(h):
    rgb = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float64) / 255
    return v1.rgb_to_oklab(rgb[None])[0]


def ramp(centre, steps=16, gamma=1.45):
    """v1's ramp with its steps packed toward the dark end (most of the art sits in L 0.1-0.4)."""
    L, a, b = centre
    chroma = np.hypot(a, b)
    hue = np.arctan2(b, a)
    out = []
    for i in range(steps):
        li = 0.04 + 0.90 * (i / (steps - 1)) ** gamma
        f = min(li / max(L, 1e-3), (1 - li) / max(1 - L, 1e-3), 1.0) ** 0.6
        c = chroma * f
        out.append([li, c * np.cos(hue), c * np.sin(hue)])
    return np.array(out)


def build_palettes(base_k=12):
    world = os.path.join(GAME, "world")
    every = [p for folder in v1.TIER_OF for p in v1.pngs(os.path.join(world, folder))] + list(v1.pngs(os.path.join(GAME, "actors")))
    px = v1.pixels(every)
    hs = px.copy(); hs[:, 0] *= 0.35
    centres = v1.kmeans(hs, base_k); centres[:, 0] /= 0.35
    base = np.concatenate([ramp(c) for c in centres])
    pals = {"base": base}
    for tier, hexes in ACCENTS.items():
        pals[tier] = np.concatenate([base] + [ramp(hex_lab(h)) for h in hexes])
    return pals


PALETTE_JSON = os.path.join(HERE, "c1_palette.json")


def load_palettes():
    """The frozen palettes (c1_palette.json). Built once from art/game; never rebuilt from
    art that has already been quantized (the game copy of a rolled-out tier is)."""
    if os.path.exists(PALETTE_JSON):
        doc = json.load(open(PALETTE_JSON))
        return {k: np.array(v, np.float64) for k, v in doc.items() if not k.startswith("_")}
    pals = build_palettes()
    json.dump({k: np.round(v, 6).tolist() for k, v in pals.items()}, open(PALETTE_JSON, "w"))
    return pals


ACTOR_PALETTE_JSON = os.path.join(HERE, "c1_palette_actors.json")


def load_actor_palette():
    """Characters: the frozen base ramps + ACTOR_ACCENTS. Its own file (c1_palette_actors.json),
    so changing it requantizes only the actors. Delete the file after editing ACTOR_ACCENTS."""
    if os.path.exists(ACTOR_PALETTE_JSON):
        return np.array(json.load(open(ACTOR_PALETTE_JSON))["actors"], np.float64)
    pal = np.concatenate([load_palettes()["base"]] + [ramp(hex_lab(h)) for h in ACTOR_ACCENTS])
    json.dump({"_note": "C1 actor palette in Oklab: c1_palette.json base + ramp_palette_v2.ACTOR_ACCENTS.",
               "actors": np.round(pal, 6).tolist()}, open(ACTOR_PALETTE_JSON, "w"))
    return pal


def local_std(L, alpha):
    """3x3 std of lightness over opaque pixels."""
    H, W = L.shape
    pad = np.pad(L, 1, mode="edge"); pa = np.pad(alpha, 1)
    s = np.zeros_like(L); s2 = np.zeros_like(L); n = np.zeros_like(L)
    for dy in range(3):
        for dx in range(3):
            v = pad[dy:dy + H, dx:dx + W]; a = pa[dy:dy + H, dx:dx + W]
            s += v * a; s2 += v * v * a; n += a
    n = np.maximum(n, 1)
    m = s / n
    return np.sqrt(np.maximum(s2 / n - m * m, 0))


def nearest(lab, pal):
    d = (lab[:, None, 0] - pal[None, :, 0]) ** 2 + CHROMA_W * ((lab[:, None, 1] - pal[None, :, 1]) ** 2 + (lab[:, None, 2] - pal[None, :, 2]) ** 2)
    return d.argmin(1)


def quantize(src, dst, pal, mode):
    im = np.asarray(Image.open(src).convert("RGBA"), dtype=np.float32) / 255.0
    h, w = im.shape[:2]
    alpha = im[..., 3] > 0.5
    lab = v1.rgb_to_oklab(im[..., :3].reshape(-1, 3)).reshape(h, w, 3)
    tex = np.clip(local_std(lab[..., 0], alpha.astype(np.float32)) / 0.04, 0, 1)
    amp = DITHER_LO + (DITHER_HI - DITHER_LO) * tex
    pal_rgb = v1.oklab_to_rgb(pal)
    out_idx = np.zeros((h, w), np.int32)
    if mode == "bayer":
        lab2 = lab.copy()
        lab2[..., 0] += np.tile(v1.BAYER4, (h // 4 + 1, w // 4 + 1))[:h, :w] * amp * 2.0   # BAYER4 spans +-0.5
        flat = lab2.reshape(-1, 3)
        sel = np.nonzero(alpha.reshape(-1))[0]
        idx = np.zeros(h * w, np.int32)
        for s in range(0, len(sel), 32768):
            part = sel[s:s + 32768]
            idx[part] = nearest(flat[part], pal)
        out_idx = idx.reshape(h, w)
    else:
        L = lab[..., 0].copy()
        gain = ED_GAIN * tex                        # flat areas spread no error (no crawl on flat wall tops)
        palL, pala, palb = pal[:, 0], pal[:, 1], pal[:, 2]
        for y in range(h):
            xs = range(w) if y % 2 == 0 else range(w - 1, -1, -1)
            step = 1 if y % 2 == 0 else -1
            for x in xs:
                if not alpha[y, x]:
                    continue
                l, a, b = L[y, x], lab[y, x, 1], lab[y, x, 2]
                d = (l - palL) ** 2 + CHROMA_W * ((a - pala) ** 2 + (b - palb) ** 2)
                k = int(d.argmin())
                out_idx[y, x] = k
                err = float(np.clip((l - palL[k]) * gain[y, x], -ED_CLAMP, ED_CLAMP))
                xn = x + step
                if 0 <= xn < w and alpha[y, xn]:
                    L[y, xn] += err * 7 / 16
                if y + 1 < h:
                    xb = x - step
                    if 0 <= xb < w and alpha[y + 1, xb]:
                        L[y + 1, xb] += err * 3 / 16
                    if alpha[y + 1, x]:
                        L[y + 1, x] += err * 5 / 16
                    if 0 <= xn < w and alpha[y + 1, xn]:
                        L[y + 1, xn] += err * 1 / 16
    out = np.zeros((h, w, 4), np.float32)
    out[..., :3] = pal_rgb[out_idx]
    out[..., 3] = im[..., 3]
    out[~alpha, :3] = im[~alpha, :3]
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(dst)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["bayer", "ed"], required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--folders", nargs="+", default=["workings", "town", "ground_items"])
    ap.add_argument("--extra", nargs="*", default=[], help="SRC_DIR=REL_DIR: quantize SRC_DIR's PNGs into REL_DIR (overrides), copy its JSON")
    ap.add_argument("--actors", action="store_true", help="also quantize art/game/actors (base ramps)")
    a = ap.parse_args()
    pals = load_palettes()
    for k, p in pals.items():
        v1.swatch(p, os.path.join(CONCEPTS, "out", "c1v2_palette_%s.png" % k))
    jobs = []
    for folder in a.folders:
        tier = v1.TIER_OF.get(folder)
        pal = pals[tier] if tier else pals["base"]
        for p in v1.pngs(os.path.join(GAME, "world", folder)):
            jobs.append((p, os.path.join(a.out, os.path.relpath(p, GAME)), pal))
    for spec in a.extra:
        src, rel = spec.split("=")
        tier = v1.TIER_OF.get(rel.replace("\\", "/").split("/")[1]) if rel.startswith("world") else None
        pal = pals[tier] if tier else pals["base"]
        for f in os.listdir(src):
            if f.endswith(".png") and not f.startswith("_"):
                jobs.append((os.path.join(src, f), os.path.join(a.out, rel, f), pal))
            elif f.endswith(".json"):
                os.makedirs(os.path.join(a.out, rel), exist_ok=True)
                with open(os.path.join(src, f)) as fi, open(os.path.join(a.out, rel, f), "w") as fo:
                    fo.write(fi.read())
    if a.actors:
        for p in v1.pngs(os.path.join(GAME, "actors")):
            jobs.append((p, os.path.join(a.out, os.path.relpath(p, GAME)), pals["base"]))
    for i, (src, dst, pal) in enumerate(jobs):
        quantize(src, dst, pal, a.mode)
        if i % 50 == 0:
            print("%d / %d  %s" % (i, len(jobs), os.path.relpath(src, os.path.dirname(GAME))), flush=True)
    print("wrote %d images to %s" % (len(jobs), a.out))


if __name__ == "__main__":
    main()
