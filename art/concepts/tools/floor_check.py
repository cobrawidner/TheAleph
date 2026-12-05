"""Floor set check (review_2026-12-04 item 7.4).

For each floor set JSON (floor_rock_set.json style "tiles" or plain "files"):
  * per-tile mean colour, lightness (Rec.601 luma, 0-255) and saturation;
  * flags plain tiles whose mean lightness is more than --tol (default 3%) off the median of the
    plain tiles, and worn/busy tiles more than --worn-tol (default 6%) off it;
  * flags duplicate tiles (pixel-identical or mean abs diff < 1.0);
  * prints the contrast between sets (mean colour distance, lightness and saturation gaps),
    so a "second floor" can be checked to really differ from the base.
Optionally writes a preview: base set as corridor, second set as a room, at three light levels.

  python tools/floor_check.py SET.json [SET2.json ...] [--tol 3] [--preview out/floor_preview.png]
Exit status 1 if any set fails.
"""
import argparse
import itertools
import json
import os
import sys

import numpy as np
from PIL import Image


def load_set(path):
    d = json.load(open(path))
    base = os.path.dirname(path)
    if "tiles" in d:
        items = [(t["file"], t.get("kind", "plain"), t.get("weight", 1)) for t in d["tiles"]]
    else:
        items = [(f, "plain", 1) for f in d["files"]]
    out = []
    for f, k, w in items:
        a = np.asarray(Image.open(os.path.join(base, f)).convert("RGBA")).astype(np.float32)
        out.append({"file": f, "kind": k, "weight": w, "px": a})
    return out


def stats(a):
    m = a[..., 3] > 0
    rgb = a[..., :3][m]
    mean = rgb.mean(0)
    L = float((rgb @ np.array([0.299, 0.587, 0.114])).mean())
    mx, mn = mean.max(), mean.min()
    sat = float((mx - mn) / mx) if mx > 0 else 0.0
    return mean, L, sat


def check(path, tol, worn_tol):
    tiles = load_set(path)
    ok = True
    print(f"\n== {os.path.relpath(path)}  ({len(tiles)} tiles)")
    Ls = []
    for t in tiles:
        t["mean"], t["L"], t["sat"] = stats(t["px"])
        Ls.append(t["L"])
    med = float(np.median([t["L"] for t in tiles if t["kind"] == "plain"] or Ls))
    for t in tiles:
        dev = 100 * (t["L"] - med) / med
        bad = abs(dev) > (tol if t["kind"] == "plain" else worn_tol)
        ok &= not bad
        print(f"  {t['file']:28s} {t['kind']:5s} L {t['L']:5.1f} ({dev:+5.1f}%)  rgb {np.round(t['mean']).astype(int)}  sat {t['sat']:.2f}{'   <-- off by more than %g%%' % (tol if t['kind'] == 'plain' else worn_tol) if bad else ''}")
    for a, b in itertools.combinations(tiles, 2):
        if a["px"].shape == b["px"].shape:
            d = float(np.abs(a["px"] - b["px"]).mean())
            if d < 1.0:
                ok = False
                print(f"  DUPLICATE: {a['file']} == {b['file']} (mean abs diff {d:.2f})")
    spread = max(Ls) - min(Ls)
    print(f"  median L {med:.1f}, spread {spread:.1f} ({100 * spread / med:.1f}%)  -> {'PASS' if ok else 'FAIL'}")
    setmean = np.mean([t["mean"] for t in tiles], 0)
    return ok, {"mean": setmean, "L": med, "sat": float(np.mean([t["sat"] for t in tiles])), "tiles": tiles}


def preview(sets, path, seed=1):
    """sets[0] corridor/base, sets[1] room: a 12x12 iso patch, the room in the middle 6x6, at shade 1.0 / 0.6 / 0.3,
    tinted by the Workings lamp (#ffdba8). The picker skips a tile used within 2 tiles (A2 rule)."""
    rng = np.random.default_rng(seed)
    lamp = np.array([1.0, 0.86, 0.66])
    n = 12
    W, H = n * 64 + 64, n * 32 + 32
    panels = []
    for shade in (1.0, 0.6, 0.3):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        grid = {}
        for y in range(n):
            for x in range(n):
                tiles = sets[1]["tiles"] if 3 <= x < 9 and 3 <= y < 9 else sets[0]["tiles"]
                near = {grid.get((x + i, y + j)) for i in range(-2, 3) for j in range(-2, 3)}
                pool = [t for t in tiles if t["file"] not in near] or tiles
                w = np.array([t["weight"] for t in pool], float)
                t = pool[rng.choice(len(pool), p=w / w.sum())]
                grid[(x, y)] = t["file"]
                a = t["px"].copy()
                a[..., :3] = np.clip(a[..., :3] * lamp * shade * 1.12, 0, 255)
                sx, sy = (x - y) * 32 + W // 2 - 32, (x + y) * 16
                tile = Image.fromarray(a.astype(np.uint8), "RGBA")
                img.alpha_composite(tile, (sx, sy))
        panels.append(img.resize((W * 2, H * 2), Image.NEAREST))
    out = Image.new("RGB", (W * 2 * 3 + 20, H * 2), (0, 0, 0))
    for i, p in enumerate(panels):
        out.paste(p, (i * (W * 2 + 10), 0))
    out.save(path)
    print("preview:", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sets", nargs="+")
    ap.add_argument("--tol", type=float, default=3.0)
    ap.add_argument("--worn-tol", type=float, default=6.0, help="tolerance for worn/busy tiles (deliberately a little darker)")
    ap.add_argument("--preview")
    a = ap.parse_args()
    allok = True
    res = []
    for s in a.sets:
        ok, r = check(s, a.tol, a.worn_tol)
        allok &= ok
        res.append((s, r))
    if len(res) > 1:
        print("\n== contrast between sets")
        for (sa, ra), (sb, rb) in itertools.combinations(res, 2):
            d = float(np.linalg.norm(ra["mean"] - rb["mean"]))
            print(f"  {os.path.basename(os.path.dirname(sa)) + '/' + os.path.basename(sa)} vs {os.path.basename(os.path.dirname(sb)) + '/' + os.path.basename(sb)}: "
                  f"colour distance {d:.1f}, L {ra['L']:.1f} vs {rb['L']:.1f}, sat {ra['sat']:.2f} vs {rb['sat']:.2f}")
    if a.preview and len(res) >= 2:
        preview([res[0][1], res[1][1]], a.preview)
    sys.exit(0 if allok else 1)


if __name__ == "__main__":
    main()
