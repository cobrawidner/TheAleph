"""ART-003 r2: the ballistic shield's back, from Codex's r1 crops (chatgpt/out/shields/back_r1/), made darker than
the front, with a raised rim round the outline (Travis, 2026-12-21). The rim is lit like everything else: warm key
from the upper left, shadow on the lower right, and it throws a shadow onto the recessed plate inside it.

  python tools/shield_back_grade.py      writes classes/gear/shield_back_{NW,N}.png
"""
import os

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "chatgpt", "out", "shields", "back_r1")
DST = os.path.join(HERE, "..", "classes", "gear")
PLATE = 0.5         # the recessed plate's brightness, of r1's
RIM = 13            # px of ~300: a bit over one pixel in the game
SHADOW = 12         # px the rim's shadow falls inward


def main():
    for v in ("NW", "N"):
        a = np.asarray(Image.open(os.path.join(SRC, f"shield_back_{v}.png")).convert("RGBA")).astype(np.float32)
        solid = np.pad(ndi.binary_fill_holes(a[..., 3] > 127), 1)          # the visor slot gets no rim
        d = ndi.distance_transform_edt(solid)
        gy, gx = np.gradient(ndi.gaussian_filter(d, 2.0))
        d, gx, gy = (m[1:-1, 1:-1] for m in (d, gx, gy))
        n = np.maximum(np.hypot(gx, gy), 1e-3)
        facing = (gx + gy) / n / np.sqrt(2)                                # +1 on the upper-left edges, -1 lower-right
        rim = d <= RIM
        k = np.full(d.shape, PLATE, np.float32)
        inner = (d > RIM) & (d <= RIM + SHADOW)
        k[inner] *= 0.45 + 0.55 * (d[inner] - RIM) / SHADOW
        k[rim] = 0.95 + 0.3 * facing[rim]
        a[..., :3] = np.clip(a[..., :3] * k[..., None], 0, 255)
        Image.fromarray(a.astype(np.uint8), "RGBA").save(os.path.join(DST, f"shield_back_{v}.png"))


if __name__ == "__main__":
    main()
