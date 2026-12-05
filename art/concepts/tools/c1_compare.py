"""C1 comparison sheets from tile/prop composites (review_2026-12-04 section 4).

Builds the same small iso scene (rock corridor, plate room, a run of back walls, props)
from several art roots and shows them side by side at 2x, lit at shade 1.0 and 0.5 by the
tier lamp, plus 4x close-ups of a wall top and the floor.

  python tools/c1_compare.py --tier workings
  python tools/c1_compare.py --tier labs       (quantizes a few Labs tiles on the fly into out/c1v2_labs_tmp)
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
CONCEPTS = os.path.dirname(HERE)
ART = os.path.dirname(CONCEPTS)

SCENES = {
    "workings": {"lamp": (1.0, 0.86, 0.66), "dir": "world/workings",
                 "corridor": ["floor_rock_0%d.png" % i for i in range(8)],
                 "room": ["floor_plate_0%d.png" % i for i in range(6)],
                 "wall": ["wall_panel_0%d.png" % i for i in range(6)],
                 "props": [("decor/lamp_post.png", (3, 3)), ("decor/storeroom_shelves.png", (5, 3)), ("decor/ration_crates.png", (7, 5)),
                           ("decor/corpse_2.png", (5, 6)), ("decor/ore_cart.png", (8, 7))]},
    "labs": {"lamp": (0.89, 0.93, 1.0), "dir": "world/labs",
             "corridor": None, "room": None, "wall": None, "props": []},
}


def roots_for(tier):
    if tier == "workings":
        return [("current (plate v2)", None), ("C1 v1 (old plate)", os.path.join(ART, "game_c1")),
                ("C1 v2 Bayer", os.path.join(CONCEPTS, "out", "game_c1_bayer")), ("C1 v2 error diffusion", os.path.join(CONCEPTS, "out", "game_c1_ed"))]
    return [("current", None), ("C1 v1", os.path.join(ART, "game_c1")),
            ("C1 v2 Bayer", os.path.join(CONCEPTS, "out", "c1v2_labs_tmp", "bayer")), ("C1 v2 error diffusion", os.path.join(CONCEPTS, "out", "c1v2_labs_tmp", "ed"))]


def load(root, rel, tier):
    cands = []
    if root:
        cands.append(os.path.join(root, rel))
    if tier == "workings" and "floor_plate" in rel and root is None:
        cands.append(os.path.join(CONCEPTS, "world", "workings", "floor_plate_v2", os.path.basename(rel)))
    cands.append(os.path.join(ART, "game", rel))
    for c in cands:
        if os.path.exists(c):
            return Image.open(c).convert("RGBA")
    raise FileNotFoundError(rel)


def lit(im, lamp, shade):
    a = np.asarray(im).astype(np.float32)
    a[..., :3] = np.clip(a[..., :3] * np.array(lamp) * shade * 1.12, 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def scene(root, sc, tier, shade, seed=3):
    rng = np.random.default_rng(seed)
    n = 10
    W, H = n * 64 + 64, n * 32 + 120
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    ox, oy = W // 2 - 32, 88
    d = sc["dir"]
    # back walls along y = 0 (x 0..n-1) and x = 0
    floor = {}
    for y in range(1, n):
        for x in range(1, n):
            names = sc["room"] if 3 <= x < 8 and 2 <= y < 7 else sc["corridor"]
            floor[(x, y)] = names[int(rng.integers(len(names)))]
    for (x, y), f in sorted(floor.items(), key=lambda k: k[0][0] + k[0][1]):
        img.alpha_composite(lit(load(root, f"{d}/{f}", tier), sc["lamp"], shade), ((x - y) * 32 + ox, (x + y) * 16 + oy))
    walls = [(x, 0) for x in range(0, n)] + [(0, y) for y in range(1, n)]
    for (x, y) in sorted(walls, key=lambda k: k[0] + k[1]):
        wim = load(root, f"{d}/{sc['wall'][(x * 7 + y * 3) % len(sc['wall'])]}", tier)
        img.alpha_composite(lit(wim, sc["lamp"], shade), ((x - y) * 32 + ox, (x + y) * 16 + oy + 16 - 72))
    for rel, (x, y) in sorted(sc["props"], key=lambda p: p[1][0] + p[1][1]):
        pj = json.load(open(os.path.join(ART, "game", d, os.path.dirname(rel), "props.json")))
        key = os.path.basename(rel)[:-4]
        anc = pj[key]["anchor"] if key in pj else [0, 0]
        pim = load(root, f"{d}/{rel}", tier)
        img.alpha_composite(lit(pim, sc["lamp"], shade), ((x - y) * 32 + ox + 32 - anc[0], (x + y) * 16 + oy + 16 - anc[1]))
    return img


def labs_tmp():
    import ramp_palette_v2 as r
    pals = dict(np.load(os.path.join(CONCEPTS, "out", "c1v2_palette.npz")))
    src = os.path.join(ART, "game", "world", "labs")
    for mode in ("bayer", "ed"):
        for f in os.listdir(src):
            if f.endswith(".png") and (f.startswith("floor_tile_") or f.startswith("wall_lab_0")):
                r.quantize(os.path.join(src, f), os.path.join(CONCEPTS, "out", "c1v2_labs_tmp", mode, "world", "labs", f), pals["halcyon"], mode)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", default="workings", choices=list(SCENES))
    a = ap.parse_args()
    sc = dict(SCENES[a.tier])
    if a.tier == "labs":
        labs_tmp()
        src = os.path.join(ART, "game", "world", "labs")
        fl = sorted(f for f in os.listdir(src) if f.startswith("floor_tile_") and f.endswith(".png") and "_g" not in f)[:6]
        sc.update(corridor=fl, room=fl, wall=sorted(f for f in os.listdir(src) if f.startswith("wall_lab_0") and f.endswith(".png")))
    cols = []
    for label, root in roots_for(a.tier):
        try:
            panels = [scene(root, sc, a.tier, s) for s in (1.0, 0.5)]
        except FileNotFoundError as e:
            print("skip", label, e)
            continue
        cols.append((label, panels))
    W, H = cols[0][1][0].size
    S = 2
    sheet = Image.new("RGB", (len(cols) * (W * S + 8), 2 * (H * S + 18)), (0, 0, 0))
    dr = ImageDraw.Draw(sheet)
    for i, (label, panels) in enumerate(cols):
        for j, p in enumerate(panels):
            x, y = i * (W * S + 8), j * (H * S + 18)
            sheet.paste(p.resize((W * S, H * S), Image.NEAREST), (x, y + 16))
            dr.text((x + 4, y + 2), f"{label}   shade {1.0 if j == 0 else 0.5}", fill=(255, 255, 0))
    out = os.path.join(CONCEPTS, "out", f"c1v2_compare_{a.tier}.png")
    sheet.save(out)
    # close-ups: wall top + floor, 4x, shade 1.0
    crops = []
    for label, panels in cols:
        p = panels[0]
        crops.append((label, p.crop((W // 2 - 150, 40, W // 2 + 150, 240)).resize((1200, 800), Image.NEAREST)))
    cs = Image.new("RGB", (2 * 1208, 2 * 818), (0, 0, 0))
    dr = ImageDraw.Draw(cs)
    for i, (label, c) in enumerate(crops):
        x, y = (i % 2) * 1208, (i // 2) * 818
        cs.paste(c, (x, y + 18)); dr.text((x + 4, y + 2), label + "  (4x)", fill=(255, 255, 0))
    out2 = os.path.join(CONCEPTS, "out", f"c1v2_closeup_{a.tier}.png")
    cs.save(out2)
    print(out, out2)


if __name__ == "__main__":
    main()
