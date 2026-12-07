"""Cut the Blender stairs renders (tools/blender/stairs_down.py, stairs_up.py) to 1x game sprites.

The 4x render's anchor is known exactly (the *_points4x.txt the Blender script writes: the footprint
centre and corners), so the 1x sprite is cropped on a 4-px grid around it: the 4x->1x box filter then
puts the tile corners on whole pixels. props.py's grade and binary alpha (coverage >= 0.5), like every
other prop. Writes world/workings/stairs/<name>.png and its props.json entry.

  python tools/stairs_cut.py stairs_down [--src out/stairs]
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CONCEPTS = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import props  # noqa: E402

NOTES = {
    "stairs_down": "2x2 walled stairwell head (art director, Blender: tools/blender/stairs_down.py). Doorway in the "
                   "down-left wall on the Stairs tile (max x, max y) onto a catwalk; the flight drops from a back "
                   "landing toward the front, under the front wall, out of sight. Mirrored for a down-right doorway. "
                   "Anchor = the footprint centre (32 px above the front corner).",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--src", default=os.path.join(CONCEPTS, "out", "stairs"))
    ap.add_argument("--out", default=os.path.join(CONCEPTS, "world", "workings", "stairs"))
    ap.add_argument("--note", default=None)
    a = ap.parse_args()
    im = np.asarray(Image.open(os.path.join(a.src, a.name + "_4x.png")).convert("RGBA"), np.float32) / 255
    pts = {}
    for line in open(os.path.join(a.src, a.name + "_points4x.txt")):
        k, x, y = line.split()
        pts[k] = (float(x), float(y))
    cx, cy = pts["centre"]
    assert abs(cx / 4 - round(cx / 4)) < 0.01 and abs(cy / 4 - round(cy / 4)) < 0.01, "anchor off the 4 px grid"
    H, W = im.shape[:2]
    h1, w1 = H // 4, W // 4
    rgb = im[..., :3].reshape(h1, 4, w1, 4, 3)
    al = im[..., 3].reshape(h1, 4, w1, 4)
    cov = al.mean((1, 3))
    col = (rgb * al[..., None]).sum((1, 3)) / np.maximum(al.sum((1, 3)), 1e-6)[..., None]
    col = props.grade(np.clip(col, 0, 1))
    mask = cov >= 0.5
    ys, xs = np.nonzero(mask)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    out = np.dstack([(col * 255 + 0.5).astype(np.uint8), (mask * 255).astype(np.uint8)])[y0:y1, x0:x1]
    sprite = Image.fromarray(out, "RGBA")
    anchor = [int(round(cx / 4)) - int(x0), int(round(cy / 4)) - int(y0)]
    os.makedirs(a.out, exist_ok=True)
    sprite.save(os.path.join(a.out, a.name + ".png"))
    pj = os.path.join(a.out, "props.json")
    meta = json.load(open(pj)) if os.path.exists(pj) else {}
    ent = meta.get(a.name, {})
    ent.update({"file": a.name + ".png", "size": list(sprite.size), "anchor": anchor})
    if a.note or a.name in NOTES:
        ent["_note"] = a.note or NOTES[a.name]
    meta[a.name] = ent
    json.dump(meta, open(pj, "w"), indent=1)
    corners = {k: (round(v[0] / 4) - int(x0), round(v[1] / 4) - int(y0)) for k, v in pts.items()}
    print(a.name, "size", sprite.size, "anchor", anchor, "corners", corners)


if __name__ == "__main__":
    main()
