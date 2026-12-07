"""Cut a ChatGPT stairs sheet (one object on black) to a game sprite whose footprint sits exactly on the tile grid.

ChatGPT's isometric camera is never exactly 2:1. The three visible base corners of the footprint (left, front and
right: the lowest points at the far left, the bottom and the far right of the object) are measured on the mask,
and x and y are scaled separately so the footprint becomes exactly W tiles x D tiles of 64x32 diamond. Separate
axis scales keep verticals vertical (an affine fit would tilt them). Then props.py's grade and binary alpha.

  python tools/stairs_sheet_cut.py SHEET NAME --tiles 2x2 [--out world/workings/stairs]

--tiles AxB: A tiles along the left-to-front edge (down-left face), B along the front-to-right edge (down-right face).
Anchor = the footprint centre. Writes NAME.png and the props.json entry, prints size / anchor / measured corners.
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
CONCEPTS = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import props  # noqa: E402


def mask_of(rgb, thr=0.05):
    m = rgb.max(-1) > thr
    m = ndi.binary_closing(m, iterations=3)
    lab, n = ndi.label(m)
    if n > 1:
        sizes = ndi.sum(m, lab, range(1, n + 1))
        m = lab == (1 + int(np.argmax(sizes)))
    return ndi.binary_fill_holes(m)


def corners(m, band=0.015):
    ys, xs = np.nonzero(m)
    x0, x1 = xs.min(), xs.max()
    w = x1 - x0
    sel = xs <= x0 + band * w
    left = (float(x0), float(ys[sel].max()))
    sel = xs >= x1 - band * w
    right = (float(x1 + 1), float(ys[sel].max()))
    yb = ys.max()
    sel = ys >= yb - 2
    front = (float(xs[sel].mean()), float(yb))
    return left, front, right


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet")
    ap.add_argument("name")
    ap.add_argument("--tiles", default="2x2")
    ap.add_argument("--out", default=os.path.join(CONCEPTS, "world", "workings", "stairs"))
    ap.add_argument("--note", default="")
    ap.add_argument("--thr", type=float, default=0.05)
    a = ap.parse_args()
    ta, tb = (int(v) for v in a.tiles.split("x"))
    rgb = np.asarray(Image.open(a.sheet).convert("RGB"), np.float32) / 255
    m = mask_of(rgb, a.thr)
    L, F, R = corners(m)
    # target diamond: left corner -> front: ta tiles of (+32, +16); front -> right: tb tiles of (+32, -16)
    sx = 32 * (ta + tb) / (R[0] - L[0])
    dyl, dyr = F[1] - L[1], F[1] - R[1]
    sy = (16 * ta + 16 * tb) / (dyl + dyr)
    ys, xs = np.nonzero(m)
    bx0, bx1, by0, by1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    crop = rgb[by0:by1, bx0:bx1] * m[by0:by1, bx0:bx1, None]
    mk = m[by0:by1, bx0:bx1].astype(np.float32)
    W1 = int(round((bx1 - bx0) * sx))
    H1 = int(round((by1 - by0) * sy))
    big = (W1 * 4, H1 * 4)
    im = Image.fromarray((crop * 255).astype(np.uint8)).resize(big, Image.LANCZOS)
    mm = Image.fromarray((mk * 255).astype(np.uint8)).resize(big, Image.LANCZOS)
    c = np.asarray(im, np.float32) / 255
    k = np.asarray(mm, np.float32) / 255
    k4 = k.reshape(H1, 4, W1, 4)
    cov = k4.mean((1, 3))
    col = (c * k[..., None]).reshape(H1, 4, W1, 4, 3).sum((1, 3)) / np.maximum(k4.sum((1, 3)), 1e-6)[..., None]
    col = props.grade(np.clip(col, 0, 1))
    out = Image.fromarray(np.dstack([(col * 255 + 0.5).astype(np.uint8), ((cov >= 0.5) * 255).astype(np.uint8)]), "RGBA")
    # footprint centre: from the front corner, back up the diamond (ta - tb) * 16 px sideways, (ta + tb) * 8 up
    fx = (F[0] - bx0) * sx
    fy = (F[1] - by0 + 1) * sy
    anchor = [int(round(fx - 16 * (ta - tb))), int(round(fy - 8 * (ta + tb)))]
    os.makedirs(a.out, exist_ok=True)
    out.save(os.path.join(a.out, a.name + ".png"))
    pj = os.path.join(a.out, "props.json")
    meta = json.load(open(pj)) if os.path.exists(pj) else {}
    ent = {"file": a.name + ".png", "size": list(out.size), "anchor": anchor, "tiles": [ta, tb]}
    if a.note:
        ent["_note"] = a.note
    meta[a.name] = ent
    json.dump(meta, open(pj, "w"), indent=1)
    print(f"{a.name}: size {out.size} anchor {anchor} tiles {ta}x{tb}; sheet corners L{L} F{F} R{R}; "
          f"scale x {sx:.4f} y {sy:.4f} (y/x {sy / sx:.3f}; 1.0 = ChatGPT drew exact 2:1)")


if __name__ == "__main__":
    main()
