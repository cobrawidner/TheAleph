"""Re-project a ChatGPT iso sprite onto exact 2:1 isometry using its base corners.

Usage: python iso_fix.py SRC.png OUT.png --left x,y --front x,y --right x,y --base-width 128
ChatGPT's "isometric" cameras are often rotated off 45 degrees (one side foreshortened more than the other, floor edges
shallower than 1:2). Given the three visible base corners (left, front, right) this warps the image so the base becomes
an exact 2:1 diamond BASE_WIDTH wide: each side of the front corner gets its own horizontal scale (vertical lines stay
vertical) and a matching vertical shear, so both floor edges run exactly 2 px across per 1 px down. Rendered at 4x,
box-filtered to 1x with binary alpha and the prop grade. Prints size and the base corners in the output.
"""
import argparse
import json
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, __import__("os").path.dirname(__file__))
from props import cut, grade

SS = 4


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--left", required=True); ap.add_argument("--front", required=True); ap.add_argument("--right", required=True)
    ap.add_argument("--base-width", type=int, default=128); ap.add_argument("--close", type=int, default=6)
    a = ap.parse_args()
    L, B, R = [tuple(map(float, s.split(","))) for s in (a.left, a.front, a.right)]
    objs, _ = cut(a.src, 0.01, a.close)
    rgb_crop, m_crop = max(objs, key=lambda o: o[1].sum())
    # cut() returns crops; rebuild full-frame mask to keep coordinates
    src = np.asarray(Image.open(a.src).convert("RGB")).astype(np.float32) / 255
    fg = src.max(-1) > 0.05
    fg = ndi.binary_closing(ndi.binary_opening(fg, iterations=1), iterations=a.close)
    lab, n = ndi.label(fg); sizes = ndi.sum(fg, lab, range(1, n + 1)); mask = ndi.binary_fill_holes(lab == 1 + int(np.argmax(sizes)))
    BW = a.base_width * SS; half = BW / 2; dh = BW / 4                     # diamond: width BW, height BW/2
    sxL = half / (B[0] - L[0]); sxR = half / (R[0] - B[0])
    e = (sxL + sxR) / 2                                                   # vertical scale: mean of the two sides
    gL = (-dh - e * (L[1] - B[1])) / (L[0] - B[0]) if False else ((dh * 2 - dh * 2) - dh - e * (L[1] - B[1])) / (L[0] - B[0])
    # target: L' = (0, dh), B' = (half, 2*dh), R' = (BW, dh) in base coordinates (y down)
    gL = ((dh - 2 * dh) - e * (L[1] - B[1])) / (L[0] - B[0])
    gR = ((dh - 2 * dh) - e * (R[1] - B[1])) / (R[0] - B[0])
    def fwd(x, y):
        xs = np.where(x < B[0], half + (x - B[0]) * sxL, half + (x - B[0]) * sxR)
        g = np.where(x < B[0], gL, gR)
        ys = 2 * dh + e * (y - B[1]) + g * (x - B[0])
        return xs, ys
    yy, xx = np.nonzero(mask)
    fx_, fy_ = fwd(xx.astype(np.float32), yy.astype(np.float32))
    x0, x1 = int(np.floor(fx_.min())) - 2 * SS, int(np.ceil(fx_.max())) + 2 * SS
    y0, y1 = int(np.floor(fy_.min())) - 2 * SS, int(np.ceil(fy_.max())) + 2 * SS
    x0 -= x0 % SS; y0 -= y0 % SS                                          # base corners land on whole pixels
    W4 = ((x1 - x0) // SS + 1) * SS; H4 = ((y1 - y0) // SS + 1) * SS
    Y, X = np.mgrid[0:H4, 0:W4].astype(np.float32) + 0.5
    xo = X + x0; yo = Y + y0
    xs = np.where(xo < half, B[0] + (xo - half) / sxL, B[0] + (xo - half) / sxR)
    g = np.where(xo < half, gL, gR)
    ys = B[1] + (yo - 2 * dh - g * (xs - B[0])) / e
    coords = [ys.ravel(), xs.ravel()]
    out = np.dstack([ndi.map_coordinates(src[..., c], coords, order=1, mode="constant").reshape(H4, W4) for c in range(3)])
    al = ndi.map_coordinates(mask.astype(np.float32), coords, order=1, mode="constant").reshape(H4, W4)
    h, w = H4 // SS, W4 // SS
    a4 = al.reshape(h, SS, w, SS); cov = a4.mean((1, 3))
    col = (out * al[..., None]).reshape(h, SS, w, SS, 3).sum((1, 3)) / np.maximum(a4.sum((1, 3)), 1e-6)[..., None]
    col = grade(np.clip(col, 0, 1))
    Image.fromarray(np.dstack([(col * 255).astype(np.uint8), ((cov >= 0.5) * 255).astype(np.uint8)]), "RGBA").save(a.out)
    base = {k: [round((v[0] - x0) / SS, 2), round((v[1] - y0) / SS, 2)] for k, v in
            {"left": (0, dh), "front": (half, 2 * dh), "right": (BW, dh), "back": (half, 0)}.items()}
    print(json.dumps({"size": [w, h], "base": base}))


if __name__ == "__main__":
    main()
