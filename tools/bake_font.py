"""Step 2 of baking a font for the 640x480 look (step 1: tools/font_bake.gd renders the glyphs at 4x).

Each glyph goes through the same filter as the art (art/concepts/tools/chatgpt_pipeline.py): a 4x -> 1x
coverage box filter with binary alpha (a pixel is ink at INK_AT coverage). Glyphs are baked
white with a 1 px dark drop shadow (D1's lettering), so the game tints them with the draw colour.
Writes art/fonts/baked/<id>_<size>.fnt (BMFont text) + .png, which Godot imports as a bitmap font.

Usage: python tools/bake_font.py            # every art/fonts/bake/*_4x.json
       python tools/bake_font.py --density 2   # twice the pixels (a 1280x960 interface layer): <id>_<size>_2x.fnt
"""
import glob
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "art", "fonts", "bake")
DST = os.path.join(ROOT, "art", "fonts", "baked")
SHADOW = (8, 6, 6, 255)
# Lower than the art filter's 0.5: thin letter strokes at 11-13 px vanish at half coverage.
INK_AT = 0.34


def shrink(a4, ss):
    h, w = a4.shape[0] // ss, a4.shape[1] // ss
    cov = a4[:h * ss, :w * ss].reshape(h, ss, w, ss).mean((1, 3))
    return cov >= INK_AT


def bake(meta_path, density=1):
    meta = json.load(open(meta_path, encoding="utf8"))
    ss = meta["ss"] // density  # 4x renders shrink by 4 at 1x density, by 2 at 2x
    sheet = np.asarray(Image.open(meta_path.replace(".json", ".png")).convert("RGBA")).astype(np.float32) / 255
    alpha = sheet[..., 3]
    cw, ch = meta["cell"]
    cols = meta["cols"]
    ox, oy = meta["origin"]
    base = round((oy + meta["ascent"]) / ss)  # baseline row inside a 1x cell
    glyphs = []
    for i, g in enumerate(meta["glyphs"]):
        cx, cy = (i % cols) * cw, (i // cols) * ch
        ink = shrink(alpha[cy:cy + ch, cx:cx + cw], ss)
        ys, xs = np.nonzero(ink)
        adv = max(1, round(g["advance"] / ss))
        if len(xs) == 0:
            glyphs.append({"code": g["code"], "img": None, "adv": adv})
            continue
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        mask = ink[y0:y1, x0:x1]
        # Glyph plus its 1 px shadow down-right.
        h, w = mask.shape
        img = np.zeros((h + 1, w + 1, 4), np.uint8)
        img[1:, 1:][mask] = SHADOW
        img[:h, :w][mask] = (255, 255, 255, 255)
        glyphs.append({"code": g["code"], "img": img, "adv": adv,
                       "xoff": int(x0 - round(ox / ss)), "yoff": int(y0)})
    # Pack in rows.
    W = 256
    x = y = row_h = 0
    for g in glyphs:
        if g["img"] is None:
            continue
        h, w = g["img"].shape[:2]
        if x + w + 1 > W:
            x, y, row_h = 0, y + row_h + 1, 0
        g["x"], g["y"] = x, y
        x += w + 1
        row_h = max(row_h, h)
    H = 1
    while H < y + row_h + 1:
        H *= 2
    atlas = np.zeros((H, W, 4), np.uint8)
    for g in glyphs:
        if g["img"] is not None:
            h, w = g["img"].shape[:2]
            atlas[g["y"]:g["y"] + h, g["x"]:g["x"] + w] = g["img"]
    name = "%s_%d" % (meta["id"], meta["size"]) + ("_%dx" % density if density > 1 else "")
    os.makedirs(DST, exist_ok=True)
    Image.fromarray(atlas, "RGBA").save(os.path.join(DST, name + ".png"))
    line_h = round((meta["ascent"] + meta["descent"]) / ss) + 1
    out = ['info face="%s" size=%d bold=0 italic=0 charset="" unicode=1 stretchH=100 smooth=0 aa=1 padding=0,0,0,0 spacing=1,1' % (name, meta["size"] * density),
           "common lineHeight=%d base=%d scaleW=%d scaleH=%d pages=1 packed=0" % (line_h, base, W, H),
           'page id=0 file="%s.png"' % name,
           "chars count=%d" % len(glyphs)]
    for g in glyphs:
        if g["img"] is None:
            out.append("char id=%d x=0 y=0 width=0 height=0 xoffset=0 yoffset=0 xadvance=%d page=0 chnl=15" % (g["code"], g["adv"]))
        else:
            h, w = g["img"].shape[:2]
            out.append("char id=%d x=%d y=%d width=%d height=%d xoffset=%d yoffset=%d xadvance=%d page=0 chnl=15" % (
                g["code"], g["x"], g["y"], w, h, g["xoff"], g["yoff"], g["adv"]))
    kern = [(a, b, round(k / ss)) for a, b, k in meta["kerning"] if round(k / ss) != 0]
    out.append("kernings count=%d" % len(kern))
    out += ["kerning first=%d second=%d amount=%d" % k for k in kern]
    open(os.path.join(DST, name + ".fnt"), "w", encoding="utf8").write("\n".join(out) + "\n")
    print("baked", name, "%dx%d" % (W, H), len(kern), "kerning pairs")


def main():
    density = int(sys.argv[sys.argv.index("--density") + 1]) if "--density" in sys.argv else 1
    for p in sorted(glob.glob(os.path.join(SRC, "*_4x.json"))):
        bake(p, density)


if __name__ == "__main__":
    main()
