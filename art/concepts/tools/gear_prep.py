"""Held gear art: one image per item family, for the hero's weapon and shield layers (puppet.py "gear").

Each image is drawn the way the puppet's held item is: upright, the grip end at the top, hanging straight down.
  blade      the marine's sword, one per view (his parts sheets, row 4)
  shield     the marine's shield, one per view (his parts sheets)
  psi_staff  the psion's staff, one per view
  firearm    the scout's rifle, one per view
  cutter     the fire axe's item art, turned upright, head down (one image for every view)
  breaker    the riot mace's item art, turned upright, head down
Writes art/concepts/classes/gear/<family>_<view>.png and gear/sizes.json: each image's height in figure pixels
(as its class drew it, so the class it came from renders exactly as before). Grips and placements: classes/gear.json.

  python tools/gear_prep.py
"""
import json
import math
import os

import numpy as np
from PIL import Image

import puppet

HERE = os.path.dirname(os.path.abspath(__file__))
CONCEPTS = os.path.dirname(HERE)
CLASSES = os.path.join(CONCEPTS, "classes")
OUT = os.path.join(CLASSES, "gear")


def from_sheets(cls, part):
    """{view: (image, height in figure px)} from a class's five parts sheets."""
    cfg = json.load(open(os.path.join(CLASSES, cls + "_puppet.json")))
    out = {}
    for v in puppet.VIEWS:
        sheet = os.path.normpath(os.path.join(CLASSES, cfg["views"][v]))
        parts = puppet.cut_parts(sheet, cfg.get("item", False))
        rig = puppet.Rig(parts, v, cfg.get("height", 46), cfg.get("item_len", 0.9), cfg.get("widen"), cfg.get("visible"))
        out[v] = (parts[part], parts[part].size[1] * rig.s)
    return out


def upright(path):
    """An item icon turned so its long axis stands vertical, the heavier end (the head) at the bottom."""
    im = Image.open(path).convert("RGBA")
    a = np.asarray(im)[..., 3] > 0
    ys, xs = np.nonzero(a)
    pts = np.stack([xs - xs.mean(), ys - ys.mean()], 1)
    w, v = np.linalg.eigh(pts.T @ pts)
    ax = v[:, np.argmax(w)]                        # long axis (x, y) in image coordinates
    ang = math.degrees(math.atan2(ax[0], ax[1]))   # degrees from straight down
    big = Image.new("RGBA", (im.size[0] * 2, im.size[1] * 2), (0, 0, 0, 0))
    big.paste(im, (im.size[0] // 2, im.size[1] // 2))
    big = big.rotate(-ang, resample=Image.BICUBIC)
    big = big.crop(big.getbbox())
    arr = np.asarray(big)[..., 3] > 0
    rows = arr.sum(1)
    half = len(rows) // 2
    if rows[:half].sum() > rows[half:].sum():      # the head is the wider end: put it at the bottom
        big = big.transpose(Image.FLIP_TOP_BOTTOM)
    return big


# Shield looks drawn as their own art (gear/shield_<look>_<view>.png): their height as a fraction of the
# ballistic shield's (its art is about 300 px tall: buckler 180, tower 390, aegis 330).
DRAWN_SHIELDS = {"shield_buckler": 0.6, "shield_tower": 1.3, "shield_aegis": 1.1}


def main():
    os.makedirs(OUT, exist_ok=True)
    # icon families: one image, its height in figure px (the sword is about 15, the staff 24)
    icons = {"cutter": ("chatgpt/out/cutters/fire_axe_4x.png", 19.0, True),     # mirrored: the blade leads the swing
             "breaker": ("chatgpt/out/breakers/riot_mace_4x.png", 17.0, False)}
    items = {"blade": from_sheets("marine", "item"), "shield": from_sheets("marine", "shield"),
             "psi_staff": from_sheets("psion", "item"), "firearm": from_sheets("scout", "item")}
    for fam, (path, h, mirror) in icons.items():
        im = upright(os.path.join(CONCEPTS, path))
        if mirror:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        items[fam] = {v: (im, h) for v in puppet.VIEWS}
    sizes = {}
    for fam, views in items.items():
        for v, (im, h) in views.items():
            im.save(os.path.join(OUT, "%s_%s.png" % (fam, v)))
            sizes.setdefault(fam, {})[v] = round(h, 4)
        print(fam, sizes[fam])
    # Drawn shield looks (ART-002, generated art already in gear/): sized against the ballistic shield.
    for fam, k in DRAWN_SHIELDS.items():
        sizes[fam] = {v: round(sizes["shield"][v] * k, 4) for v in puppet.VIEWS}
        print(fam, sizes[fam])
    json.dump(sizes, open(os.path.join(OUT, "sizes.json"), "w"), indent="	")


if __name__ == "__main__":
    main()
