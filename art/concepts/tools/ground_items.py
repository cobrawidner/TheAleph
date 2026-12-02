"""Item icons (art/icons) -> items lying on the floor at 640x480 fidelity (D1 ground items).

Usage: python ground_items.py [--out ../world/ground_items] [--max 32x24]
Each icon is laid down: rotated 60 degrees toward the iso floor direction, squashed to half height (lying in iso),
shrunk to fit the box, darkened a touch, binary alpha. Writes <name>.png and ground_items.json (size, anchor = centre).
"""
import argparse
import glob
import json
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))


def lay(im, mw, mh):
    im = im.convert("RGBA")
    w, h = im.size
    big = im.resize((w * 4, h * 4), Image.LANCZOS).rotate(60 if h > w else 20, resample=Image.BICUBIC, expand=True)
    big = big.resize((big.size[0], max(1, big.size[1] // 2)), Image.LANCZOS)        # lying flat in iso
    bb = big.getbbox()
    big = big.crop(bb)
    s = min(mw * 4 / big.size[0], mh * 4 / big.size[1], 1.0 / 2.2 * 4 / 4 * 4)
    tw, th = max(1, int(big.size[0] * s / 4)), max(1, int(big.size[1] * s / 4))
    sm = big.resize((tw * 4, th * 4), Image.LANCZOS)
    a = np.asarray(sm).astype(np.float32) / 255
    al = a[..., 3]
    m4 = al.reshape(th, 4, tw, 4)
    cov = m4.mean((1, 3))
    col = (a[..., :3] * al[..., None]).reshape(th, 4, tw, 4, 3).sum((1, 3)) / np.maximum(m4.sum((1, 3)), 1e-6)[..., None]
    col = np.clip(col * 0.9, 0, 1)
    return Image.fromarray(np.dstack([(col * 255).astype(np.uint8), ((cov >= 0.5) * 255).astype(np.uint8)]), "RGBA")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--icons", default=os.path.join(HERE, "..", "..", "icons"))
    ap.add_argument("--out", default=os.path.join(HERE, "..", "world", "ground_items"))
    ap.add_argument("--max", default="32x24")
    a = ap.parse_args()
    mw, mh = map(int, a.max.split("x"))
    os.makedirs(a.out, exist_ok=True)
    meta = {}
    for p in sorted(glob.glob(os.path.join(a.icons, "*.png"))):
        nm = os.path.splitext(os.path.basename(p))[0]
        g = lay(Image.open(p), mw, mh)
        g.save(os.path.join(a.out, nm + ".png"))
        meta[nm] = {"file": nm + ".png", "size": list(g.size), "anchor": [g.size[0] // 2, g.size[1] // 2]}
    json.dump(meta, open(os.path.join(a.out, "ground_items.json"), "w"), indent=1)
    print(len(meta), "ground items ->", a.out)


if __name__ == "__main__":
    main()
