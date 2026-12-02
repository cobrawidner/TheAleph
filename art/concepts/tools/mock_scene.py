"""Compose a SUBSTRATA room at true 640x480 from projected tiles and sprite frames, to judge art in context.

Matches the engine: iso tile 64x32, screen = ((x-y)*32, (x+y)*16), walls are 64x88 blocks anchored at (32,72),
lighting per tile (D1-style radius falloff in steps), anything on an unlit tile hidden.

Usage: python mock_scene.py SCENE.json OUT.png        (also writes OUT_2x.png, nearest-neighbour)
SCENE.json:
  {"size": [w, h], "floor": ["dir/prefix", ...], "patch": {"prefix": "...", "rect": [x0,y0,x1,y1]},
   "walls": "dir/prefix", "light": [x, y, radius], "sprites": [{"png": "...", "anchor": [ax, ay], "tile": [x, y]}],
   "placeholder": false,
   "floor_set": "dir/x_set.json"   (optional: weighted tiles + 2x2 features from floor_wear.py; replaces "floor"),
   "fluid": {"cells": [[x, y], ...], "anim": "dir/fluid_anim.json", "banks": "dir/brine_bank.json", "frame": 0}}
"placeholder": true draws the game's current primitive look instead (for before/after comparisons).
"""
import json
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw

W, H = 640, 480


def iso(x, y):
    return (x - y) * 32, (x + y) * 16


def load_set(prefix):
    meta = json.load(open(prefix + ".json"))
    d = os.path.dirname(prefix)
    return [Image.open(os.path.join(d, f)).convert("RGBA") for f in meta["files"]], meta


def light_at(x, y, L):
    lx, ly, r = L
    d = max(abs(x - lx), abs(y - ly)) * 0.5 + min(abs(x - lx), abs(y - ly)) * 0.5 + ((x - lx) ** 2 + (y - ly) ** 2) ** 0.5 * 0.5
    d = ((x - lx) ** 2 + (y - ly) ** 2) ** 0.5
    if d >= r:
        return 0.0
    v = 1.0 - d / r
    return round(min(1.0, v * 1.6) * 8) / 8          # D1-ish banded falloff


def shade(img, f):
    a = np.asarray(img).astype(np.float32)
    a[..., :3] *= f
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def main():
    sc = json.load(open(sys.argv[1]))
    out = sys.argv[2]
    base = os.path.dirname(os.path.abspath(sys.argv[1]))
    rel = lambda p: p if os.path.isabs(p) else os.path.join(base, p)
    w, h = sc["size"]
    L = sc["light"]
    rnd = random.Random(sc.get("seed", 3))
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(canvas)
    # camera: centre the light tile on screen
    cx, cy = iso(L[0], L[1])
    ox, oy = W // 2 - cx, H // 2 + 20 - cy
    ph = sc.get("placeholder", False)
    floors = [load_set(rel(p)) for p in sc["floor"]] if not ph else None
    patch = sc.get("patch")
    ptiles = load_set(rel(patch["prefix"]))[0] if (patch and not ph) else None
    walls = load_set(rel(sc["walls"]))[0] if not ph else None
    # weighted floor set with 2x2 features
    fset = None
    if sc.get("floor_set") and not ph:
        fp = rel(sc["floor_set"]); fdir = os.path.dirname(fp); fj = json.load(open(fp))
        ld = lambda f: Image.open(os.path.join(fdir, f)).convert("RGBA")
        tiles = [(ld(t["file"]), t["weight"]) for t in fj["tiles"]]
        feats = [({k: ld(v) for k, v in ft["files"].items()}, ft["weight"]) for ft in fj["features"]]
        fset = {}
        for by in range(0, h, 2):
            for bx in range(0, w, 2):
                if feats and rnd.random() * 100 < fj.get("feature_chance", 6) * 2:
                    ft = rnd.choices([f for f, _ in feats], [wt for _, wt in feats])[0]
                    for i in range(2):
                        for j in range(2):
                            fset[(bx + i, by + j)] = ft[f"g{i}{j}"]
        for y in range(-1, h):
            for x in range(-1, w):
                if (x, y) not in fset:
                    fset[(x, y)] = rnd.choices([t for t, _ in tiles], [wt for _, wt in tiles])[0]
    # fluid cells with bank overlays on the land around them
    fluid = sc.get("fluid") if not ph else None
    fcells, fanim, banks = set(), None, None
    if fluid:
        fcells = {tuple(c) for c in fluid["cells"]}
        fj = json.load(open(rel(fluid["anim"]))); fdir = os.path.dirname(rel(fluid["anim"])); fr = fluid.get("frame", 0)
        fanim = {k: Image.open(os.path.join(fdir, v)).convert("RGBA").crop((fr * 64, 0, fr * 64 + 64, 32)) for k, v in fj["files"].items()}
        bj = json.load(open(rel(fluid["banks"]))); bdir = os.path.dirname(rel(fluid["banks"]))
        order = ["NE", "E", "SE", "S", "SW", "W", "NW", "N"]
        nb = {k: tuple(v) for k, v in bj["neighbours"].items()}
        diag = {"S": ("SE", "SW"), "E": ("SE", "NE"), "N": ("NW", "NE"), "W": ("NW", "SW")}
        def bank_for(x, y):
            s_ = {k for k in order if (x + nb[k][0], y + nb[k][1]) in fcells}
            for d_, (a_, b_) in diag.items():
                if d_ in s_ and (a_ in s_ or b_ in s_):
                    s_.discard(d_)
            m = sum(1 << order.index(k) for k in s_)
            if not m:
                return None
            fl = bj["by_mask"][str(m)]
            return Image.open(os.path.join(bdir, fl[(x * 5 + y * 3) % len(fl)])).convert("RGBA")
        banks = bank_for
    wall_cells = set()
    for x in range(-1, w):
        wall_cells.add((x, -1))
    for y in range(-1, h):
        wall_cells.add((-1, y))
    for xy in sc.get("pillars", []):
        wall_cells.add(tuple(xy))
    sprites = sc.get("sprites", [])
    # draw back to front by x+y, floors first
    for s in range(-2, w + h):
        for x in range(-1, w):
            y = s - x
            if y < -1 or y >= h:
                continue
            f = light_at(x, y, L)
            if f <= 0 or (x, y) in wall_cells:
                continue
            sx, sy = iso(x, y)
            px, py = sx + ox, sy + oy
            if ph:
                c = tuple(int(v * f) for v in (0x5c, 0x4a, 0x38))
                d.polygon([(px, py - 16), (px + 32, py), (px, py + 16), (px - 32, py)], fill=c + (255,))
            else:
                if fanim and (x, y) in fcells:
                    canvas.alpha_composite(shade(fanim[f"g{x % 2}{y % 2}"], max(f, 0.55)), (px - 32, py - 16))
                    continue
                if fanim:
                    bk = banks(x, y)
                    if bk is not None:
                        canvas.alpha_composite(shade(fanim[f"g{x % 2}{y % 2}"], max(f, 0.55)), (px - 32, py - 16))
                        canvas.alpha_composite(shade(bk, f), (px - 32, py - 16))
                        continue
                if ptiles and patch["rect"][0] <= x <= patch["rect"][2] and patch["rect"][1] <= y <= patch["rect"][3]:
                    t = ptiles[rnd.randrange(len(ptiles))]
                elif fset is not None:
                    t = fset[(x, y)]
                else:
                    fs, fm = floors[0]
                    if fm.get("grid"):
                        g = fm["grid"]; t = fs[(y % g) * g + (x % g)]
                    else:
                        t = fs[rnd.randrange(len(fs))]
                canvas.alpha_composite(shade(t, f), (px - 32, py - 16))
    items = []
    for (x, y) in wall_cells:
        items.append((x + y, 0, "wall", x, y, None))
    for sp in sprites:
        x, y = sp["tile"]
        items.append((x + y, 1, "sprite", x, y, sp))
    for _, _, kind, x, y, sp in sorted(items, key=lambda t: (t[0], t[1])):
        f = max(light_at(x, y, L), light_at(x + 1, y + 1, L) * 0.85) if kind == "wall" else light_at(x, y, L)
        if f <= 0:
            continue
        sx, sy = iso(x, y)
        px, py = sx + ox, sy + oy
        if kind == "wall":
            if ph:
                up = 56
                cols = [(0x78, 0x60, 0x50), (0x56, 0x44, 0x3a), (0x3c, 0x30, 0x28)]
                cols = [tuple(int(v * f) for v in c) + (255,) for c in cols]
                n, e, s_, wv = (px, py - 16), (px + 32, py), (px, py + 16), (px - 32, py)
                d.polygon([wv, s_, (s_[0], s_[1] - up), (wv[0], wv[1] - up)], fill=cols[1])
                d.polygon([s_, e, (e[0], e[1] - up), (s_[0], s_[1] - up)], fill=cols[2])
                d.polygon([(n[0], n[1] - up), (e[0], e[1] - up), (s_[0], s_[1] - up), (wv[0], wv[1] - up)], fill=cols[0])
            else:
                t = walls[(x * 7 + y * 13) % len(walls)]
                canvas.alpha_composite(shade(t, f), (px - 32, py - 72))
        else:
            if ph:
                sc_ = sp.get("scale", 1.0)
                hgt = int(34 * sc_); hw = int(8 * sc_)
                col = tuple(int(v * f) for v in sp.get("color", (150, 140, 120)))
                d.ellipse([px - 12, py - 5, px + 12, py + 5], fill=(0, 0, 0, 255))
                d.rectangle([px - hw, py - hgt + 6, px + hw, py], fill=col + (255,))
                r = int(6.5 * sc_)
                d.ellipse([px - r, py - hgt - r, px + r, py - hgt + r], fill=tuple(min(255, int(c * 1.1)) for c in col) + (255,))
            else:
                im = Image.open(rel(sp["png"])).convert("RGBA")
                ax, ay = sp["anchor"]
                canvas.alpha_composite(shade(im, f), (px - ax, py - ay))
    canvas = canvas.convert("RGB")
    canvas.save(out)
    canvas.resize((W * 2, H * 2), Image.NEAREST).save(out.replace(".png", "_2x.png"))
    print("wrote", out)


if __name__ == "__main__":
    main()
