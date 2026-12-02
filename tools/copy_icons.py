"""Copies the finished inventory icons into the game.

Source: art/concepts/chatgpt/out/<category>/<slug>.png, the ChatGPT sheets after the art
agent's 640x480 pipeline (art/concepts/tools/chatgpt_pipeline.py), already sized at 29 px per
inventory cell with hard alpha. Destination: art/icons/<slug>.png, loaded by ui/item_icons.gd.

The stat serum is one drawing recoloured four ways (the item list), so this also writes
stat_serum_str/mag/dex/vit by rotating the hue of the liquid.

Rerun after the art agent regenerates anything:  python tools/copy_icons.py
"""
import colorsys
import os
import shutil

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "art", "concepts", "chatgpt", "out")
DST = os.path.join(ROOT, "art", "icons")

# Hue (0-1) of each serum's liquid: Strength red, Magic blue, Dexterity green, Vitality amber (D1's elixir colours).
SERUM_HUES = {"str": 0.0, "mag": 0.62, "dex": 0.33, "vit": 0.11}


def serum_variants(path):
    src = Image.open(path).convert("RGBA")
    for stat, hue in SERUM_HUES.items():
        out = src.copy()
        px = out.load()
        for y in range(out.height):
            for x in range(out.width):
                r, g, b, a = px[x, y]
                if a == 0:
                    continue
                h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
                if s > 0.25:  # coloured liquid; leave glass and metal greys alone
                    r2, g2, b2 = colorsys.hsv_to_rgb(hue, s, v)
                    px[x, y] = (int(r2 * 255), int(g2 * 255), int(b2 * 255), a)
        out.save(os.path.join(DST, "stat_serum_%s.png" % stat))


def main():
    os.makedirs(DST, exist_ok=True)
    count = 0
    for cat in sorted(os.listdir(SRC)):
        folder = os.path.join(SRC, cat)
        if not os.path.isdir(folder):
            continue
        for name in sorted(os.listdir(folder)):
            if name.endswith(".png") and not name.endswith("_4x.png"):
                shutil.copyfile(os.path.join(folder, name), os.path.join(DST, name))
                count += 1
    serum_variants(os.path.join(DST, "stat_serum.png"))
    print("copied %d icons to %s (+4 serum colours)" % (count, DST))


if __name__ == "__main__":
    main()
