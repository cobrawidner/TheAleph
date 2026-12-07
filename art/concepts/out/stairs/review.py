"""Review sheet for the stairs sprites: C1-quantized like copy_art, on Workings floor_plate tiles, beside the
marine idle frame, normal + mirrored, at 1x and 3x.  python out/stairs/review.py stairs_down [WxD]"""
import json, os, sys
import numpy as np
from PIL import Image
C = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(C, "tools"))
import ramp_palette as v1, ramp_palette_v2 as v2
name = sys.argv[1]
S = os.path.join(C, "out", "stairs")
tmp = os.path.join(S, "_q_" + name + ".png")
v2.quantize(os.path.join(C, "world", "workings", "stairs", name + ".png"), tmp, v2.load_palettes()[v1.TIER_OF["workings"]], "bayer")
spr = Image.open(tmp).convert("RGBA")
meta = json.load(open(os.path.join(C, "world", "workings", "stairs", "props.json")))[name]
ax, ay = meta["anchor"]
fw, fd = (int(v) for v in (sys.argv[2].split("x") if len(sys.argv) > 2 else ("2", "2")))
G = os.path.join(os.path.dirname(os.path.dirname(C)), "art", "game")
floors = [Image.open(os.path.join(G, "world", "workings", f"floor_plate_0{i}.png")).convert("RGBA") for i in range(6)]
wall = Image.open(os.path.join(G, "world", "workings", "wall_panel_00.png")).convert("RGBA")
mj = json.load(open(os.path.join(C, "actors", "marine", "marine.json")))
mar = Image.open(os.path.join(G, "actors", "marine", "marine_idle.png")).convert("RGBA").crop((0, 0, *mj["frame"]))
mx, my = mj["anchor"]
N = 6
def scene(sp, mirror):
    Wd, Hd = 32 * 2 * N + 40, 16 * 2 * N + 140
    o = Image.new("RGBA", (Wd, Hd), (8, 8, 9, 255))
    ox, oy = Wd // 2, 110
    def scr(tx, ty):  # tile corner (tx, ty) -> screen top corner of that tile
        return ox + 32 * (tx - ty), oy + 16 * (tx + ty)
    walls = []
    for tx in range(N):
        for ty in range(N):
            x, y = scr(tx, ty)
            f = floors[(tx * 7 + ty * 3) % 6]
            o.alpha_composite(f, (x - 32, y))
    if name.startswith("stairs_up"):     # the room's back wall the stairs are built into (game wall blocks)
        cells = [(tx, 1) for tx in range(0, N)] if not mirror else [(1, ty) for ty in range(N - 1, 1, -1)]
        if mirror:
            cells = [(1, ty) for ty in range(0, N)]
        for (tx, ty) in sorted(cells, key=lambda c: c[0] + c[1]):
            x, y = scr(tx, ty)
            o.alpha_composite(wall, (x - 32, y + 32 - wall.height))
    # stairs footprint: tiles 2..2+fw, 2..2+fd ; centre in tile space
    cx, cy = 2 + fw / 2, 2 + fd / 2
    sx, sy = ox + 32 * (cx - cy), oy + 16 * (cx + cy)
    s = sp.transpose(Image.FLIP_LEFT_RIGHT) if mirror else sp
    a = (s.width - 1 - ax, ay) if mirror else (ax, ay)
    # marine: in front of the doorway (stairs down: the tile in front of the Stairs tile's down-left face)
    if name.startswith("stairs_up"):
        mt = (2 + fw, 2 + fd) if not mirror else (2 + fw, 2 + fd)
    elif mirror:
        mt = (2 + fw, 2 + fd - 1)      # down-right face
    else:
        mt = (2 + fw - 1, 2 + fd)
    mxs, mys = ox + 32 * (mt[0] + 0.5 - mt[1] - 0.5), oy + 16 * (mt[0] + mt[1] + 1)
    o.alpha_composite(s, (int(sx - a[0]), int(sy - a[1])))
    o.alpha_composite(mar, (int(mxs - mx), int(mys - my)))
    return o
a, b = scene(spr, False), scene(spr, True)
one = Image.new("RGBA", (a.width * 2 + 10, a.height), (8, 8, 9, 255)); one.paste(a, (0, 0)); one.paste(b, (a.width + 10, 0))
three = one.resize((one.width * 3, one.height * 3), Image.NEAREST)
sheet = Image.new("RGB", (three.width, one.height + 10 + three.height), (20, 20, 22))
sheet.paste(one.convert("RGB"), (0, 0)); sheet.paste(three.convert("RGB"), (0, one.height + 10))
p = os.path.join(S, name + "_review.png"); sheet.save(p); print(p, sheet.size)
