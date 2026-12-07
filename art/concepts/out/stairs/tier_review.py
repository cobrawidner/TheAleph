"""Tier review sheet for the code-built stairs: the sprite C1-quantized like copy_art (tier palette, Bayer), among the
tier's real game tiles (floor; the back wall row for stairs up), the marine for scale, normal + mirrored, with two of
the tier's TIERS.md touchstones beside it at the same scale; 1x on top, 3x below.

  python out/stairs/tier_review.py labs|caves|flesh|workings stairs_up|stairs_down  -> out/stairs/tiers/<tier>_<name>_review.png
"""
import json, os, sys
import numpy as np
from PIL import Image
C = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(C, "tools"))
import ramp_palette as v1, ramp_palette_v2 as v2
TIERS = {
    "workings": ("floor_plate", "wall_panel", ("decor/drill_head_db7", "containers/locker")),
    "labs": ("floor_tile", "wall_lab", ("props/specimen_tank", "props/cryo_pod_row")),
    "caves": ("floor_cave", "wall_cave", ("props/tablet_spiral", "props/pillar")),
    "flesh": ("floor_flesh", "wall_flesh", ("props/rib_spine", "props/growth_vat")),
}
tier, name = sys.argv[1], sys.argv[2]
floor_n, wall_n, touch = TIERS[tier]
S = os.path.join(C, "out", "stairs", "tiers")
os.makedirs(S, exist_ok=True)
src = os.path.join(C, "world", tier, "stairs")
tmp = os.path.join(S, "_q_%s_%s.png" % (tier, name))
v2.quantize(os.path.join(src, name + ".png"), tmp, v2.load_palettes()[v1.TIER_OF[tier]], "bayer")
spr = Image.open(tmp).convert("RGBA")
ax, ay = json.load(open(os.path.join(src, "props.json")))[name]["anchor"]
G = os.path.join(os.path.dirname(os.path.dirname(C)), "art", "game")
W = os.path.join(G, "world", tier)
floors = [Image.open(os.path.join(W, "%s_0%d.png" % (floor_n, i))).convert("RGBA") for i in range(6)]
wall = Image.open(os.path.join(W, wall_n + "_00.png")).convert("RGBA")
mj = json.load(open(os.path.join(C, "actors", "marine", "marine.json")))
mar = Image.open(os.path.join(G, "actors", "marine", "marine_idle.png")).convert("RGBA").crop((0, 0, *mj["frame"]))
mx, my = mj["anchor"]
N = 6


def scene(sp, mirror):
    Wd, Hd = 32 * 2 * N + 40, 16 * 2 * N + 140
    o = Image.new("RGBA", (Wd, Hd), (8, 8, 9, 255))
    ox, oy = Wd // 2, 110
    scr = lambda tx, ty: (ox + 32 * (tx - ty), oy + 16 * (tx + ty))
    for tx in range(N):
        for ty in range(N):
            x, y = scr(tx, ty)
            o.alpha_composite(floors[(tx * 7 + ty * 3) % 6], (x - 32, y))
    if name == "stairs_up":
        cells = [(1, ty) for ty in range(N)] if mirror else [(tx, 1) for tx in range(N)]
        for tx, ty in sorted(cells, key=lambda c: c[0] + c[1]):
            x, y = scr(tx, ty)
            o.alpha_composite(wall, (x - 32, y + 32 - wall.height))
    cx, cy = 3, 3
    sx, sy = ox + 32 * (cx - cy), oy + 16 * (cx + cy)
    s = sp.transpose(Image.FLIP_LEFT_RIGHT) if mirror else sp
    a = (s.width - 1 - ax, ay) if mirror else (ax, ay)
    if name == "stairs_up":
        mt = (4, 4)
    else:
        mt = (4, 3) if mirror else (3, 4)
    mxs, mys = ox + 32 * (mt[0] - mt[1]), oy + 16 * (mt[0] + mt[1] + 1)
    o.alpha_composite(s, (int(sx - a[0]), int(sy - a[1])))
    o.alpha_composite(mar, (int(mxs - mx), int(mys - my)))
    return o


a, b = scene(spr, False), scene(spr, True)
ts = [Image.open(os.path.join(W, t + ".png")).convert("RGBA") for t in touch]
tw = sum(t.width for t in ts) + 30
one = Image.new("RGBA", (a.width * 2 + 10 + tw, a.height), (8, 8, 9, 255))
one.paste(a, (0, 0)); one.paste(b, (a.width + 10, 0))
x = a.width * 2 + 20
for t in ts:
    one.alpha_composite(t, (x, a.height - 70 - t.height)); x += t.width + 10
three = one.resize((one.width * 3, one.height * 3), Image.NEAREST)
sheet = Image.new("RGB", (three.width, one.height + 10 + three.height), (20, 20, 22))
sheet.paste(one.convert("RGB"), (0, 0)); sheet.paste(three.convert("RGB"), (0, one.height + 10))
p = os.path.join(S, "%s_%s_review.png" % (tier, name)); sheet.save(p); print(p, sheet.size)
