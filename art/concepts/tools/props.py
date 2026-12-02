"""Sheets of separate isometric props (ChatGPT, on black) -> game sprites at 640x480 fidelity.

Usage: python props.py SHEET.png OUT_DIR name1:h1 name2:h2 ...   (reading order: rows top to bottom, left to right)
  h = target height in px at 1x (e.g. a locker 40, a corpse 16). Use "-" as a name to skip an object.
  --rows R1,R2,... optional expected objects per row (checked)
  --close N  closing iterations (default 4); raise to merge clustered pieces such as a ring of candles
Each prop is cut with its own mask, box-shrunk from 4x, graded like the icons, binary alpha, and saved as
OUT_DIR/<name>.png with OUT_DIR/props.json listing size and anchor (bottom centre of the footprint = the floor point).
"""
import argparse
import json
import os

import numpy as np
from PIL import Image
from scipy import ndimage as ndi


def grade(rgb):
    lum = rgb.mean(-1, keepdims=True)
    rgb = lum + (rgb - lum) * 0.88
    rgb = np.clip((rgb - 0.015) / 0.95, 0, 1)
    return rgb ** 1.08


def cut(path, min_frac=0.01, close=4):
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.float32) / 255
    fg = a.max(-1) > 0.05
    fg = ndi.binary_closing(ndi.binary_opening(fg, iterations=1), iterations=close)
    lab, n = ndi.label(fg)
    sizes = ndi.sum(fg, lab, range(1, n + 1))
    objs = ndi.find_objects(lab)
    big = [i + 1 for i in range(n) if sizes[i] >= sizes.max() * min_frac]
    small = [i + 1 for i in range(n) if sizes[i] < sizes.max() * min_frac and sizes[i] > 30]
    cen = lambda i: ((objs[i - 1][0].start + objs[i - 1][0].stop) / 2, (objs[i - 1][1].start + objs[i - 1][1].stop) / 2)
    for s in small:   # merge specks into the nearest big object
        cy, cx = cen(s)
        b = min(big, key=lambda i: (cen(i)[0] - cy) ** 2 + (cen(i)[1] - cx) ** 2)
        lab[lab == s] = b
    items = [(i, objs[i - 1]) for i in big]
    # rows by vertical overlap of bounding boxes
    items.sort(key=lambda t: (t[1][0].start + t[1][0].stop) / 2)
    rows = []
    for it in items:
        cy = (it[1][0].start + it[1][0].stop) / 2
        for r in rows:
            if r["y0"] <= cy <= r["y1"]:
                r["items"].append(it); r["y0"] = min(r["y0"], it[1][0].start); r["y1"] = max(r["y1"], it[1][0].stop); break
        else:
            rows.append({"y0": it[1][0].start, "y1": it[1][0].stop, "items": [it]})
    out = []
    for r in rows:
        for i, sl in sorted(r["items"], key=lambda t: t[1][1].start):
            mask = ndi.binary_fill_holes(lab[sl] == i)
            out.append((a[sl], mask))
    return out, [len(r["items"]) for r in rows]


def shrink_to(rgb, mask, h):
    H, W = mask.shape
    s = h / H
    w = max(1, round(W * s))
    big = (int(w * 4), int(h * 4))
    im = Image.fromarray((rgb * 255).astype(np.uint8)).resize(big, Image.LANCZOS)
    mk = Image.fromarray((mask * 255).astype(np.uint8)).resize(big, Image.LANCZOS)
    c = np.asarray(im).astype(np.float32) / 255; m = np.asarray(mk).astype(np.float32) / 255
    m4 = m.reshape(h, 4, w, 4); cov = m4.mean((1, 3))
    col = (c * m[..., None]).reshape(h, 4, w, 4, 3).sum((1, 3)) / np.maximum(m4.sum((1, 3)), 1e-6)[..., None]
    col = grade(np.clip(col, 0, 1))
    return Image.fromarray(np.dstack([(col * 255).astype(np.uint8), ((cov >= 0.5) * 255).astype(np.uint8)]), "RGBA")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet"); ap.add_argument("out_dir"); ap.add_argument("specs", nargs="+")
    ap.add_argument("--rows"); ap.add_argument("--min-frac", type=float, default=0.01)
    ap.add_argument("--close", type=int, default=4, help="closing iterations: raise to merge clustered pieces (e.g. a ring of candles)")
    a = ap.parse_args()
    objs, rows = cut(a.sheet, a.min_frac, a.close)
    print("rows found:", rows)
    if a.rows and [int(x) for x in a.rows.split(",")] != rows:
        raise SystemExit(f"rows {rows} != expected {a.rows}")
    if len(objs) != len(a.specs):
        raise SystemExit(f"{len(objs)} objects, {len(a.specs)} names")
    os.makedirs(a.out_dir, exist_ok=True)
    mp = os.path.join(a.out_dir, "props.json")
    meta = json.load(open(mp)) if os.path.exists(mp) else {}
    for (rgb, mask), spec in zip(objs, a.specs):
        name, h = spec.split(":") if ":" in spec else (spec, "0")
        if name == "-":
            continue
        im = shrink_to(rgb, mask, int(h))
        im.save(os.path.join(a.out_dir, name + ".png"))
        # anchor: bottom centre of the opaque pixels, nudged up a quarter of the width (iso footprint centre)
        al = np.asarray(im)[..., 3] > 0
        ys, xs = np.nonzero(al)
        ax = int(round((xs.min() + xs.max()) / 2)); ay = int(ys.max() - (xs.max() - xs.min()) * 0.25)
        meta[name] = {"file": name + ".png", "size": list(im.size), "anchor": [ax, ay]}
        print(name, im.size)
    json.dump(meta, open(mp, "w"), indent=1)


if __name__ == "__main__":
    main()
