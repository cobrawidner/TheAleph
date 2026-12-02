"""Add a "stone" animation to an actor (D1 gargoyle: turns to stone to rest and heal, wakes from stone).

Usage: python stone_anim.py ACTOR_DIR [--frames 8] [--from idle]
Takes frame 0 of the source animation in each direction and blends it to weathered grey stone over the frames
(desaturate, flatten toward a cool grey, pitted speckle), so the last frame is the statue. Play it forwards to
turn to stone, backwards to wake. Writes <name>_stone.png and adds it to <name>.json.
"""
import argparse
import glob
import json
import os

import numpy as np
from PIL import Image


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("actor_dir"); ap.add_argument("--frames", type=int, default=8); ap.add_argument("--src", default="idle")
    a = ap.parse_args()
    mp = sorted(glob.glob(os.path.join(a.actor_dir, "*.json")))[0]
    meta = json.load(open(mp))
    W, H = meta["frame"]
    src = np.asarray(Image.open(os.path.join(a.actor_dir, meta["anims"][a.src]["file"])).convert("RGBA")).astype(np.float32)
    n = a.frames
    rng = np.random.default_rng(7)
    out = np.zeros((H * 8, W * n, 4), np.float32)
    stone_tint = np.array([0.95, 0.97, 1.0])
    for r in range(8):
        fr = src[r * H:(r + 1) * H, 0:W]
        rgb, al = fr[..., :3], fr[..., 3:]
        lum = rgb.mean(-1, keepdims=True)
        lum = 70 + (lum - lum[al[..., 0] > 0].mean()) * 0.7 if (al > 0).any() else lum
        speck = rng.normal(0, 10, lum.shape)
        stone = np.clip((lum + speck) * stone_tint, 0, 255)
        for f in range(n):
            k = (f / (n - 1)) ** 1.3
            mix = rgb * (1 - k) + stone * k
            out[r * H:(r + 1) * H, f * W:(f + 1) * W] = np.concatenate([mix, al], -1)
    name = meta["name"]
    fn = f"{name}_stone.png"
    Image.fromarray(out.astype(np.uint8), "RGBA").save(os.path.join(a.actor_dir, fn))
    meta["anims"]["stone"] = {"file": fn, "frames": n, "note": "forwards = turn to stone, last frame = statue, backwards = wake"}
    json.dump(meta, open(mp, "w"), indent=1)
    print("stone ->", fn)


if __name__ == "__main__":
    main()
