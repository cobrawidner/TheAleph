"""Fit a ChatGPT isometric sheet onto the game's 2:1 grid with a vertical-shear affine, then cut it like a prop.

ChatGPT rarely draws exact 2:1. Measure on the sheet the screen slope (dy/dx, image y down) of a horizontal edge
along tile x (m1, e.g. a lintel or a step nosing running down-right) and of one along tile y (m2, e.g. a wall top
running down-left), plus one known floor point and a span. The map  x' = a*x,  y' = b*x + c*y  keeps verticals
vertical and sends those two directions to the game's +0.5 / -0.5:
    c = a / (m1 - m2),   b = a * (0.5 - m1 / (m1 - m2))
a comes from --span PX TILES: PX sheet pixels of horizontal extent along tile x are TILES tiles (32 px each).
--ref X,Y TX,TY: the sheet pixel (X, Y) is the floor point at footprint tile coords (TX, TY), measured from the
footprint's back corner (tile x right-down, tile y left-down). The anchor is the footprint centre.

  python tools/stairs_sheet_fit.py SHEET NAME --m1 0.25 --m2 -0.71 --span 715 2 --ref 505,569 0,0 --tiles 2x2
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CONCEPTS = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import props  # noqa: E402
from stairs_sheet_cut import mask_of  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet")
    ap.add_argument("name")
    ap.add_argument("--m1", type=float, required=True)
    ap.add_argument("--m2", type=float, required=True)
    ap.add_argument("--span", type=float, nargs=2, required=True)
    ap.add_argument("--ref", nargs=2, required=True)
    ap.add_argument("--tiles", default="2x2", help="footprint: tiles along tile x (the wall) x tiles along tile y")
    ap.add_argument("--out", default=os.path.join(CONCEPTS, "world", "workings", "stairs"))
    ap.add_argument("--note", default="")
    ap.add_argument("--thr", type=float, default=0.05)
    a = ap.parse_args()
    tx, ty = (int(v) for v in a.tiles.split("x"))
    rgb = np.asarray(Image.open(a.sheet).convert("RGB"), np.float32) / 255
    m = mask_of(rgb, a.thr)
    A = 32 * a.span[1] / a.span[0]
    C = A / (a.m1 - a.m2)
    Bv = A * (0.5 - a.m1 / (a.m1 - a.m2))
    rx, ry = (float(v) for v in a.ref[0].split(","))
    rtx, rty = (float(v) for v in a.ref[1].split(","))
    H, W = m.shape
    # output canvas (1x) from the transformed bbox of the mask
    ys, xs = np.nonzero(m)
    X1, Y1 = A * xs, Bv * xs + C * ys
    ox, oy = np.floor(X1.min()) - 1, np.floor(Y1.min()) - 1
    w1, h1 = int(np.ceil(X1.max() - ox)) + 2, int(np.ceil(Y1.max() - oy)) + 2
    # sample at 4x: inverse map each 4x output pixel centre back to the sheet
    S = 4
    gy, gx = np.mgrid[0:h1 * S, 0:w1 * S].astype(np.float32)
    X = (gx + 0.5) / S + ox
    Y = (gy + 0.5) / S + oy
    sx = X / A
    sy = (Y - Bv * sx) / C
    from scipy import ndimage as ndi
    coords = [sy - 0.5, sx - 0.5]
    col = np.stack([ndi.map_coordinates(rgb[..., k] * m, coords, order=1, mode="constant") for k in range(3)], -1)
    cov = ndi.map_coordinates(m.astype(np.float32), coords, order=1, mode="constant")
    k4 = cov.reshape(h1, S, w1, S)
    c1 = (col * cov[..., None]).reshape(h1, S, w1, S, 3).sum((1, 3)) / np.maximum(k4.sum((1, 3)), 1e-6)[..., None]
    a1 = k4.mean((1, 3)) >= 0.5
    c1 = props.grade(np.clip(c1, 0, 1))
    img = np.dstack([(c1 * 255 + 0.5).astype(np.uint8), (a1 * 255).astype(np.uint8)])
    ys2, xs2 = np.nonzero(a1)
    x0, x1, y0, y1 = xs2.min(), xs2.max() + 1, ys2.min(), ys2.max() + 1
    out = Image.fromarray(img[y0:y1, x0:x1], "RGBA")
    # the reference floor point, and from it the footprint centre (tile coords from the back corner)
    pX, pY = A * rx - ox - x0, Bv * rx + C * ry - oy - y0
    def scr(u, v):                                   # tile offset -> screen offset
        return 32 * (u - v), 16 * (u + v)
    bx, by = pX - scr(rtx, rty)[0], pY - scr(rtx, rty)[1]          # back corner
    cxs, cys = scr(tx / 2, ty / 2)
    anchor = [int(round(bx + cxs)), int(round(by + cys))]
    os.makedirs(a.out, exist_ok=True)
    out.save(os.path.join(a.out, a.name + ".png"))
    pj = os.path.join(a.out, "props.json")
    meta = json.load(open(pj)) if os.path.exists(pj) else {}
    ent = {"file": a.name + ".png", "size": list(out.size), "anchor": anchor, "tiles": [tx, ty]}
    if a.note:
        ent["_note"] = a.note
    meta[a.name] = ent
    json.dump(meta, open(pj, "w"), indent=1)
    print(f"{a.name}: size {out.size} anchor {anchor} footprint {tx}x{ty}; back corner at ({bx:.1f}, {by:.1f}); "
          f"a {A:.4f} b {Bv:.4f} c {C:.4f}")


if __name__ == "__main__":
    main()
