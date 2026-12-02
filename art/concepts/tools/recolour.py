"""D1-style family variants: recolour a base actor's sheets toward each variant's colour from data/monsters.json.

Usage: python recolour.py BASE_ACTOR_DIR BASE_ID VARIANT_ID [VARIANT_ID ...] [--strength 0.7] [--out-root ../actors]
Writes <out-root>/<variant_id>/ with the same file layout (files renamed <variant_id>_<anim>.png and a json).
Tints toward the variant colour (blend --strength between the original and luminance x variant hue) and scales brightness by (variant/base)^0.6, keeping the alpha exact.
"""
import argparse
import json
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
MONSTERS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "data", "monsters.json"))


def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("base_dir"); ap.add_argument("base_id"); ap.add_argument("variants", nargs="+")
    ap.add_argument("--strength", type=float, default=0.5)
    ap.add_argument("--out-root", default=os.path.join(HERE, "..", "actors"))
    ap.add_argument("--color", action="append", default=[], help="override: id=#rrggbb")
    a = ap.parse_args()
    mons = json.load(open(MONSTERS))
    over = dict(c.split("=") for c in a.color)
    col = lambda i: hexrgb(over.get(i) or mons[i]["color"])
    import glob
    meta = json.load(open(sorted(glob.glob(os.path.join(a.base_dir, "*.json")))[0]))
    base = col(a.base_id)
    for vid in a.variants:
        tgt = col(vid)
        tcol = tgt / max(tgt.mean(), 0.05)                     # hue of the variant, mean 1
        bright = (tgt.mean() / max(base.mean(), 0.05)) ** 0.6   # lighter / darker, damped
        out = os.path.join(a.out_root, vid); os.makedirs(out, exist_ok=True)
        m2 = dict(meta); m2["name"] = vid; m2["anims"] = {}; m2["recolour_of"] = meta["name"]
        for anim, info in meta["anims"].items():
            im = np.asarray(Image.open(os.path.join(a.base_dir, info["file"])).convert("RGBA")).astype(np.float32)
            rgb = im[..., :3]
            lum = rgb.mean(-1, keepdims=True)
            rgb = (rgb * (1 - a.strength) + lum * tcol * a.strength) * bright
            im[..., :3] = np.clip(rgb, 0, 255)
            fn = f"{vid}_{anim}.png"
            Image.fromarray(im.astype(np.uint8), "RGBA").save(os.path.join(out, fn))
            m2["anims"][anim] = dict(info, file=fn)
        json.dump(m2, open(os.path.join(out, vid + ".json"), "w"), indent=1)
        print(vid, "tint", np.round(tcol, 2), "bright", round(bright, 2))


if __name__ == "__main__":
    main()
