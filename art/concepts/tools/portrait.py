"""ChatGPT bust portrait -> class-select portrait at 640x480 fidelity (default 200x260).

Usage: python portrait.py IN.png OUT.png [W H]
Crops to the target aspect (keeping the top, where the head is), box-shrinks and applies the icon grade.
"""
import sys

import numpy as np
from PIL import Image


def grade(rgb):
    lum = rgb.mean(-1, keepdims=True)
    rgb = lum + (rgb - lum) * 0.88
    rgb = np.clip((rgb - 0.015) / 0.95, 0, 1)
    return rgb ** 1.08


def main():
    src, out = sys.argv[1], sys.argv[2]
    W, H = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (200, 260)
    im = Image.open(src).convert("RGB")
    w, h = im.size
    if w / h > W / H:                     # too wide: crop the sides evenly
        nw = int(h * W / H); x0 = (w - nw) // 2
        im = im.crop((x0, 0, x0 + nw, h))
    else:                                 # too tall: crop from the bottom (keep the head)
        nh = int(w * H / W); y0 = min((h - nh) // 4, h - nh)
        im = im.crop((0, y0, w, y0 + nh))
    im = im.resize((W, H), Image.BOX)
    a = grade(np.asarray(im).astype(np.float32) / 255)
    Image.fromarray((a * 255).astype(np.uint8)).save(out)
    print("wrote", out, (W, H))


if __name__ == "__main__":
    main()
