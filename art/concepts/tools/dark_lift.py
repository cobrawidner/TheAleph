"""Lift the darkest values of the recolour variants that vanish at shade 3 (silhouette_check.py, art_log
2026-12-05 Phase 4: under half their pixels visible). Below a knee the luma is remapped by a power curve
(hue kept: RGB scaled by new/old luma), so the shape survives the dark while the variant stays darker than its
parent. Applies to every sheet of the actor, stone frames included. Run once per regenerated sheet set; the
re-render tools fit their colour maps from these lifted sheets, so a later re-render keeps the lift.

  python tools/dark_lift.py [actor ...]     (default: the nine flagged variants)
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ACTORS = os.path.join(os.path.dirname(HERE), "actors")
FLAGGED = ["black_husk", "shadow_eater", "watch_drone", "null_wraith", "the_last_corner", "hierophant_mute",
           "hierophant_advocate", "soul_eater_spawn", "sister_shut_eye", "humcrawler"]
KNEE, POWER = 0.22, 0.35


def lift(a):
    rgb = a[..., :3].astype(np.float32) / 255
    lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    new = np.where(lum < KNEE, KNEE * np.power(np.clip(lum / KNEE, 1e-4, 1), POWER), lum)
    k = new / np.maximum(lum, 1e-3)
    out = np.clip(rgb * k[..., None], 0, 1)
    flat = lum < 1e-3                             # pure black: a neutral dark grey
    out[flat] = new[flat, None]
    a = a.copy()
    m = a[..., 3] > 0
    a[..., :3][m] = (out[m] * 255 + 0.5).astype(np.uint8)
    return a


def main():
    for n in sys.argv[1:] or FLAGGED:
        d = os.path.join(ACTORS, n)
        meta = json.load(open(os.path.join(d, n + ".json")))
        for e in meta["anims"].values():
            p = os.path.join(d, e["file"])
            Image.fromarray(lift(np.asarray(Image.open(p).convert("RGBA"))), "RGBA").save(p)
        print("lifted", n)


if __name__ == "__main__":
    main()
