"""Door / arch review: every style of a tier, closed and open, plus the arches, set into real wall runs of the tier
(L along x, R along y) on its floor, C1-quantized like copy_art, the marine for scale, two touchstones beside; 1x on
top, 3x below. Plus a grid check: each sprite at 4x with its tile diamond and the 56 px wall-block wireframe.
  python out/doors/door_review.py <tier>  -> out/doors/<tier>_doors_review.png, <tier>_doors_grid.png"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
C = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(C, "tools"))
import ramp_palette as v1, ramp_palette_v2 as v2
T = {"workings": ("floor_plate", "wall_panel", ("decor/drill_head_db7", "containers/locker")),
     "labs": ("floor_tile", "wall_lab", ("props/specimen_tank", "props/cryo_pod_row")),
     "caves": ("floor_cave", "wall_cave", ("props/tablet_spiral", "props/pillar")),
     "flesh": ("floor_flesh", "wall_flesh", ("props/rib_spine", "props/growth_vat"))}
tier = sys.argv[1]
fl_n, wl_n, touch = T[tier]
OUT = os.path.join(C, "out", "doors"); TMP = os.path.join(OUT, "_q"); os.makedirs(TMP, exist_ok=True)
W = os.path.join(C, "world", tier); G = os.path.join(os.path.dirname(os.path.dirname(C)), "art", "game", "world", tier)
meta = json.load(open(os.path.join(W, "door.json")))
pal = v2.load_palettes()[v1.TIER_OF[tier]]
def q(f):
    o = os.path.join(TMP, tier + "_" + f); v2.quantize(os.path.join(W, f), o, pal, "bayer"); return Image.open(o).convert("RGBA")
items = []
for st in meta["doors"] + [meta["locked"]]:
    for s in ("closed", "open"):
        items.append(("%s_%s" % (st, s), {k: q(meta["files"]["%s_%s_%s" % (st, s, k)]) for k in "LR"}))
for a in meta["arches"]:
    items.append(("arch_" + a, {k: q(meta["files"]["arch_%s_%s" % (a, k)]) for k in "LR"}))
floors = [Image.open(os.path.join(G, "%s_0%d.png" % (fl_n, i))).convert("RGBA") for i in range(6)]
walls = [Image.open(os.path.join(G, "%s_0%d.png" % (wl_n, i))).convert("RGBA") for i in range(6)]
mj = json.load(open(os.path.join(C, "actors", "marine", "marine.json")))
mar = Image.open(os.path.join(os.path.dirname(G), "..", "actors", "marine", "marine_idle.png")).convert("RGBA").crop((0, 0, *mj["frame"]))
run = [None]
for it in items:
    run += [it, None]
N = len(run) + 1
Wd, Hd = 64 * N + 40, 32 * N + 120
o = Image.new("RGBA", (Wd, Hd), (8, 8, 9, 255))
ox, oy = Wd // 2, 100
scr = lambda tx, ty: (ox + 32 * (tx - ty), oy + 16 * (tx + ty) + 16)    # tile centre
D = 4                                                                     # floor depth shown in front of the runs
cells = {}
for i, it in enumerate(run):
    cells[(i + 1, 0)] = ("L", it)
    cells[(0, i + 1)] = ("R", it)
cells[(0, 0)] = ("W", None)
for ty in range(0, N):
    for tx in range(0, N):
        if (tx > D and ty > D) or (tx, ty) in cells and cells[(tx, ty)][1] is None:
            continue
        x, y = scr(tx, ty); o.alpha_composite(floors[(tx * 7 + ty * 3) % 6], (x - 32, y - 16))
for (tx, ty) in sorted(cells, key=lambda c: c[0] + c[1]):
    side, it = cells[(tx, ty)]
    x, y = scr(tx, ty)
    spr = walls[(tx * 5 + ty) % 6] if it is None else it[1]["L" if side == "L" else "R"]
    o.alpha_composite(spr, (x - 32, y - 72))
    if it is not None and (tx, ty) == (3, 0) or (tx, ty) == (0, 3):
        mx, my = scr(tx, ty + 1) if side == "L" else scr(tx + 1, ty)
        o.alpha_composite(mar, (mx - mj["anchor"][0], my - mj["anchor"][1] + 6))
ts = [Image.open(os.path.join(G, t + ".png")).convert("RGBA") for t in touch]
one = Image.new("RGBA", (Wd + sum(t.width for t in ts) + 30, Hd), (8, 8, 9, 255)); one.paste(o, (0, 0))
x = Wd + 10
for t in ts:
    one.alpha_composite(t, (x, 140 - t.height)); x += t.width + 10
three = one.resize((one.width * 3, one.height * 3), Image.NEAREST)
sheet = Image.new("RGB", (three.width, one.height + 10 + three.height), (20, 20, 22))
sheet.paste(one.convert("RGB"), (0, 0)); sheet.paste(three.convert("RGB"), (0, one.height + 10))
p = os.path.join(OUT, tier + "_doors_review.png"); sheet.save(p); print(p, sheet.size)
# grid check
K = 4
tiles = []
for name, d in items:
    for k in "LR":
        spr = Image.open(os.path.join(W, meta["files"]["%s_%s" % (name, k)])).convert("RGBA")
        im = Image.new("RGB", (64 * K, 88 * K), (24, 26, 34))
        big = spr.resize((64 * K, 88 * K), Image.NEAREST); im.paste(big, (0, 0), big)
        dr = ImageDraw.Draw(im)
        P = lambda u, v, h: ((32 + 32 * (u - v)) * K, (56 + 16 * (u + v) - h) * K)
        for a, b in (((0, 0), (1, 0)), ((1, 0), (1, 1)), ((1, 1), (0, 1)), ((0, 1), (0, 0))):
            for h in (0, 56):
                dr.line([P(*a, h), P(*b, h)], fill=(255, 220, 0) if h == 0 else (255, 60, 200), width=2)
        for c in ((0, 0), (1, 0), (1, 1), (0, 1)):
            dr.line([P(*c, 0), P(*c, 56)], fill=(255, 60, 200), width=1)
        dr.text((6, 6), "%s_%s" % (name, k), fill=(200, 200, 200))
        tiles.append(im)
cols = 8
rows = (len(tiles) + cols - 1) // cols
g = Image.new("RGB", (cols * 64 * K, rows * 88 * K), (0, 0, 0))
for i, im in enumerate(tiles):
    g.paste(im, ((i % cols) * 64 * K, (i // cols) * 88 * K))
p = os.path.join(OUT, tier + "_doors_grid.png"); g.save(p); print(p, g.size)
