"""Stairs sprite on the exact 2:1 game grid: tile lines through the footprint, the footprint diamond, and a wireframe
of the control file's intended 3D edges ("wire": [[[u,v,h], [u,v,h]], ...]).  Left half: sprite + grid; right half:
the same with the wireframe.  Shown at 4x, plus the mirrored version below (the game flips it).

  python out/stairs/grid_overlay.py NAME          -> out/stairs/NAME_grid.png
  python out/stairs/grid_overlay.py NAME TIER     -> out/stairs/tiers/TIER_NAME_grid.png  (world/TIER/stairs)
"""
import json
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
CONCEPTS = os.path.dirname(os.path.dirname(HERE))
K = 4


def ev(x, P):
    return float(eval(x, {}, dict(P))) if isinstance(x, str) else float(x)


def panel(spr, anchor, tiles, wire, P, mirror, with_wire):
    ta, tb = tiles
    w, h = spr.size
    M = 40
    W, H = (w + 2 * M) * K, (h + 2 * M) * K
    im = Image.new("RGB", (W, H), (24, 26, 34))
    ax, ay = (M + anchor[0]) * K, (M + anchor[1]) * K
    s = -1 if mirror else 1
    # back corner in canvas px (1x screen from the footprint centre: centre = proj(ta/2, tb/2, 0))
    def pr(u, v, hh):
        x = 32 * (u - v) - 32 * (ta / 2 - tb / 2)
        y = 16 * (u + v) - hh - 16 * (ta / 2 + tb / 2)
        return ax + s * x * K, ay + y * K
    d = ImageDraw.Draw(im)
    for i in range(-3, max(ta, tb) + 4):           # floor tile lines
        d.line([pr(i, -3, 0), pr(i, tb + 3, 0)], fill=(52, 58, 72), width=1)
        d.line([pr(-3, i, 0), pr(ta + 3, i, 0)], fill=(52, 58, 72), width=1)
    sp = spr.transpose(Image.FLIP_LEFT_RIGHT) if mirror else spr
    sx = ax - (w - anchor[0] if mirror else anchor[0]) * K
    im.paste(sp.resize((w * K, h * K), Image.NEAREST), (int(sx), int(ay - anchor[1] * K)), sp.resize((w * K, h * K), Image.NEAREST))
    d = ImageDraw.Draw(im)
    for i in range(-3, max(ta, tb) + 4):           # grid again, faint, over the sprite
        for a, b in (((i, -3, 0), (i, tb + 3, 0)), ((-3, i, 0), (ta + 3, i, 0))):
            d.line([pr(*a), pr(*b)], fill=(70, 160, 200), width=1)
    fp = [pr(0, 0, 0), pr(ta, 0, 0), pr(ta, tb, 0), pr(0, tb, 0), pr(0, 0, 0)]
    d.line(fp, fill=(255, 220, 0), width=2)
    if with_wire:
        for a, b in wire:
            d.line([pr(*(ev(t, P) for t in a)), pr(*(ev(t, P) for t in b))], fill=(255, 60, 200), width=2)
    d.ellipse([ax - 5, ay - 5, ax + 5, ay + 5], outline=(255, 220, 0), width=2)
    return im


def main():
    name = sys.argv[1]
    tier = sys.argv[2] if len(sys.argv) > 2 else "workings"
    sd = os.path.join(CONCEPTS, "world", tier, "stairs")
    meta = json.load(open(os.path.join(sd, "props.json")))[name]
    spr = Image.open(os.path.join(sd, meta["file"])).convert("RGBA")
    cp = os.path.join(CONCEPTS, "tools", "stairs_ctrl", name + ".json")
    C = json.load(open(cp)) if os.path.exists(cp) and tier == "workings" else {}
    wire, P = C.get("wire", []), C.get("params", {})
    rows = []
    for mirror in (False, True):
        a = panel(spr, meta["anchor"], meta["tiles"], wire, P, mirror, False)
        b = panel(spr, meta["anchor"], meta["tiles"], wire, P, mirror, True)
        r = Image.new("RGB", (a.width * 2 + 8, a.height))
        r.paste(a, (0, 0))
        r.paste(b, (a.width + 8, 0))
        rows.append(r)
    out = Image.new("RGB", (rows[0].width, rows[0].height * 2 + 8))
    out.paste(rows[0], (0, 0))
    out.paste(rows[1], (0, rows[0].height + 8))
    p = os.path.join(HERE, name + "_grid.png") if tier == "workings" else os.path.join(HERE, "tiers", "%s_%s_grid.png" % (tier, name))
    out.save(p)
    print(p, out.size)


if __name__ == "__main__":
    main()
