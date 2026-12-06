"""Pull floor tiles back inside floor_check's tolerance (review_2026-12-04 item 7.4).

A tile whose mean lightness is off the plain tiles' median by more than its limit gets one
uniform gain on RGB (contrast and stains keep their shape), landing just inside the limit
(plain: --plain, default 2.5%; worn/busy: --worn, default 5%). Tiles already inside are not
touched. Originals are backed up to out/regrade_backup/<set dir>/ (outside world/, so
copy_art never ships them). --only limits the regrade to named files.

  python tools/floor_regrade.py world/workings/floor_rock_set.json [--only a.png b.png] [--dry]
"""
import argparse
import json
import os
import shutil

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CONCEPTS = os.path.dirname(HERE)
W = np.array([0.299, 0.587, 0.114])


def luma(a):
    m = a[..., 3] > 0
    return float((a[..., :3][m] @ W).mean())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("set")
    ap.add_argument("--plain", type=float, default=2.5)
    ap.add_argument("--worn", type=float, default=5.0)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    d = json.load(open(a.set))
    base = os.path.dirname(os.path.abspath(a.set))
    tiles = [(t["file"], t.get("kind", "plain")) for t in d["tiles"]] if "tiles" in d else [(f, "plain") for f in d["files"]]
    px = {f: np.asarray(Image.open(os.path.join(base, f)).convert("RGBA")).astype(np.float32) for f, _ in tiles}
    med = float(np.median([luma(px[f]) for f, k in tiles if k == "plain"]))
    backup = os.path.join(CONCEPTS, "out", "regrade_backup", os.path.relpath(base, CONCEPTS))
    for f, k in tiles:
        if a.only and f not in a.only:
            continue
        L = luma(px[f])
        lim = (a.plain if k == "plain" else a.worn) / 100
        lo, hi = med * (1 - lim), med * (1 + lim)
        if lo <= L <= hi:
            continue
        target = min(max(L, lo + 0.3), hi - 0.3)   # a little inside, so 8-bit rounding cannot push it back out
        gain = target / L
        out = px[f].copy()
        m = out[..., 3] > 0
        out[..., :3][m] = np.clip(out[..., :3][m] * gain, 0, 255)
        print(f"{f:28s} {k:5s} L {L:5.1f} -> {luma(np.round(out)):5.1f}  (gain {gain:.3f})")
        if not a.dry:
            os.makedirs(backup, exist_ok=True)
            if not os.path.exists(os.path.join(backup, f)):
                shutil.copy2(os.path.join(base, f), os.path.join(backup, f))
            Image.fromarray(np.round(out).astype(np.uint8), "RGBA").save(os.path.join(base, f))
    print(f"median plain L {med:.1f}; backups in {os.path.relpath(backup, CONCEPTS)}")


if __name__ == "__main__":
    main()
