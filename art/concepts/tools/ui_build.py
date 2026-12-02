"""Build SUBSTRATA's UI art from ChatGPT material textures at the engine's exact geometry (ui/inventory/inventory_panel.gd,
ui/hud/hud.gd, ui/hud/belt_bar.gd).

Usage: python ui_build.py OUT_DIR
Inputs (chatgpt/sheets): ui_steel (worn gunmetal), ui_glass (smoked glass), ui_vial (caged flask), ui_hand (gauntlet),
ui_title / ui_death / ui_loading / ui_classbg (paintings). Outputs, all at 1x:
  inventory_panel.png 296x304 (equipment wells at SLOT_RECTS, 10x4 grid at (3,184), 29 px cells)
  character_panel.png, patterns_panel.png, quest_panel.png, store_panel.png  (296x304, same frame family)
  hud_bar.png 640x60 (sits at y=420; 8 belt wells of 29 px at x=204, y=6 -> screen (204, 426))
  vial_frame.png / vial_empty.png / vial_fill_mask.png / vial_highlight.png / fill_biogel.png / fill_psi.png
  cursor_hand.png, cursor_hand_held.png, cursor_target.png (32x32, binary alpha, hotspot in ui.json)
  title.png, death.png, loading.png, class_select_bg.png (640x480, graded)
  ui.json (rects and hotspots)
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "chatgpt", "sheets")
CELL = 29
SLOT_RECTS = {"head": (119, 8, 58, 58), "amulet": (186, 22, 29, 29), "left_hand": (14, 52, 58, 87),
              "right_hand": (224, 52, 58, 87), "body": (119, 74, 58, 87), "left_ring": (43, 146, 29, 29),
              "right_ring": (224, 146, 29, 29)}


def grade(a):
    l = a.mean(-1, keepdims=True)
    a = l + (a - l) * 0.85
    return np.clip((a - 0.015) / 0.95, 0, 1) ** 1.08


def tex(name, px_per_unit):
    """Material texture resampled so `px_per_unit` source pixels become one screen pixel (keeps detail small)."""
    im = Image.open(os.path.join(SRC, name + ".png")).convert("RGB")
    w = int(im.width / px_per_unit)
    return np.asarray(im.resize((w, w), Image.LANCZOS)).astype(np.float32) / 255


def crop(t, x, y, w, h):
    H, W, _ = t.shape
    ys = (np.arange(h) + y) % H; xs = (np.arange(w) + x) % W
    return t[ys][:, xs]


def bevel(a, x, y, w, h, out=True, k=0.35, width=2):
    """Raised (out) or recessed edge: light on top/left, dark on bottom/right (reversed when recessed)."""
    hi, lo = (1 + k, 1 - k) if out else (1 - k, 1 + k * 0.6)
    for i in range(width):
        a[y + i, x + i:x + w - i] *= hi; a[y + i:y + h - i, x + i] *= hi
        a[y + h - 1 - i, x + i:x + w - i] *= lo; a[y + i:y + h - i, x + w - 1 - i] *= lo


def rivet(a, x, y):
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if abs(dx) + abs(dy) < 2:
                a[y + dy, x + dx] = a[y + dy, x + dx] * 0.5 + np.array([0.55, 0.52, 0.47]) * 0.5
    a[y - 1, x - 1] = np.minimum(a[y - 1, x - 1] * 1.8, 1); a[y + 1, x + 1] *= 0.4


def well(a, glass, x, y, w, h, rng):
    """A recessed slot of smoked glass with a thin dark rim."""
    g = crop(glass, rng.integers(0, glass.shape[1]), rng.integers(0, glass.shape[0]), w, h)
    a[y:y + h, x:x + w] = np.minimum(g * 0.9, 0.16 + 0.1 * g)          # keep reflections from blowing out
    a[y, x:x + w] *= 0.35; a[y:y + h, x] *= 0.35                      # shadow under the top/left lip
    a[y + h - 1, x:x + w] = np.minimum(a[y + h - 1, x:x + w] * 1.9 + 0.03, 1)
    a[y:y + h, x + w - 1] = np.minimum(a[y:y + h, x + w - 1] * 1.9 + 0.03, 1)


def frame_panel(steel, w, h, rng, title_bar=True):
    a = crop(steel, rng.integers(0, 400), rng.integers(0, 400), w, h).copy() * 1.05
    # vignette toward the edges, a worn plate seam
    Y, X = np.mgrid[0:h, 0:w]
    vig = 1 - 0.25 * (np.maximum(np.abs(X - w / 2) / (w / 2), np.abs(Y - h / 2) / (h / 2)) ** 3)
    a *= vig[..., None]
    bevel(a, 0, 0, w, h, True, 0.45, 3)
    a[4, 4:w - 4] *= 0.5; a[h - 5, 4:w - 4] *= 1.25; a[4:h - 4, 4] *= 0.5; a[4:h - 4, w - 5] *= 1.25
    for (x, y) in [(7, 7), (w - 8, 7), (7, h - 8), (w - 8, h - 8)]:
        rivet(a, x, y)
    if title_bar:
        a[24, 6:w - 6] *= 0.45; a[25, 6:w - 6] = np.minimum(a[25, 6:w - 6] * 1.4, 1)
    return a


def save(a, path, alpha=None):
    rgb = (grade(np.clip(a, 0, 1)) * 255).astype(np.uint8)
    im = Image.fromarray(rgb, "RGB")
    if alpha is not None:
        im.putalpha(Image.fromarray((alpha > 0.5).astype(np.uint8) * 255, "L"))
    im.save(path)


def painting(name, out):
    im = Image.open(os.path.join(SRC, name + ".png")).convert("RGB")
    w, h = im.size
    if w / h > 4 / 3:
        nw = int(h * 4 / 3); im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = int(w * 3 / 4); im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    a = np.asarray(im.resize((640, 480), Image.LANCZOS)).astype(np.float32) / 255
    save(a, out)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "ui")
    os.makedirs(out, exist_ok=True)
    rng = np.random.default_rng(4)
    steel = tex("ui_steel", 2.2); glass = tex("ui_glass", 2.0)
    meta = {"cell": CELL}
    # inventory
    a = frame_panel(steel, 296, 304, rng, title_bar=False)
    for k, (x, y, w, h) in SLOT_RECTS.items():
        bevel(a, x - 2, y - 2, w + 4, h + 4, True, 0.3, 2)
        well(a, glass, x, y, w, h, rng)
    gx, gy = 3, 184
    bevel(a, gx - 1, gy - 2, CELL * 10 + 2, CELL * 4 + 3, False, 0.3, 1)
    for j in range(4):
        for i in range(10):
            well(a, glass, gx + i * CELL, gy + j * CELL, CELL, CELL, rng)
    save(a, os.path.join(out, "inventory_panel.png"))
    meta["inventory_panel"] = {"size": [296, 304], "slots": SLOT_RECTS, "grid_origin": [gx, gy], "grid": [10, 4],
                               "text": "Credits drawn by the engine at (8, 18)"}
    # the other panels: same frame, a title bar, one recessed glass page
    for name in ("character_panel", "patterns_panel", "quest_panel", "store_panel"):
        a = frame_panel(steel, 296, 304, rng)
        x, y, w, h = 10, 32, 276, 262
        bevel(a, x - 2, y - 2, w + 4, h + 4, True, 0.25, 2)
        pg = crop(glass, rng.integers(0, 300), rng.integers(0, 300), w, h) * 0.75
        a[y:y + h, x:x + w] = pg
        bevel(a, x, y, w, h, False, 0.4, 1)
        if name == "store_panel":                                   # a divider for the item list vs the dialogue
            a[y + 150, x + 4:x + w - 4] *= 0.4; a[y + 151, x + 4:x + w - 4] = np.minimum(a[y + 151, x + 4:x + w - 4] * 1.5, 1)
        save(a, os.path.join(out, name + ".png"))
        meta[name] = {"size": [296, 304], "title_bar": [6, 6, 284, 18], "page": [x, y, w, h]}
    # HUD bar with belt wells
    a = frame_panel(steel, 640, 60, rng, title_bar=False)
    bx = (640 - CELL * 8) // 2
    bevel(a, bx - 3, 4, CELL * 8 + 6, CELL + 4, True, 0.3, 2)
    for i in range(8):
        well(a, glass, bx + i * CELL, 6, CELL, CELL, rng)
    for x in (12, 640 - 44):                                        # sockets behind the vials' feet
        bevel(a, x, 8, 32, 44, False, 0.35, 2)
    save(a, os.path.join(out, "hud_bar.png"))
    meta["hud_bar"] = {"size": [640, 60], "screen_pos": [0, 420], "belt_origin": [bx, 6], "belt_screen": [bx, 426]}
    # vials
    v = Image.open(os.path.join(SRC, "ui_vial.png")).convert("RGB")
    va = np.asarray(v).astype(np.float32) / 255
    fg = va.max(-1) > 0.08
    ys, xs = np.where(fg); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    k = 112 / (y1 - y0 + 1); W = int(round((x1 - x0 + 1) * k)); H = 112
    small = np.asarray(v.crop((x0, y0, x1 + 1, y1 + 1)).resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
    m = np.asarray(Image.fromarray(fg[y0:y1 + 1, x0:x1 + 1].astype(np.uint8) * 255).resize((W, H), Image.LANCZOS)) > 127
    # glass interior: the 24x92 window centred on the flask, as the engine expects
    gx0 = (W - 24) // 2; gy0 = (H - 92) // 2
    gm = np.zeros((H, W), bool); gm[gy0:gy0 + 92, gx0:gx0 + 24] = True
    save(small, os.path.join(out, "vial_empty.png"), m.astype(np.float32))
    frame_alpha = m & ~gm
    save(small, os.path.join(out, "vial_frame.png"), frame_alpha.astype(np.float32))
    Image.fromarray((gm * 255).astype(np.uint8), "L").save(os.path.join(out, "vial_fill_mask.png"))
    hl = np.zeros((H, W, 4), np.uint8)
    hl[gy0 + 4:gy0 + 88, gx0 + 3:gx0 + 6] = (255, 255, 255, 40)
    hl[gy0 + 6:gy0 + 60, gx0 + 18:gx0 + 19] = (255, 255, 255, 22)
    Image.fromarray(hl, "RGBA").save(os.path.join(out, "vial_highlight.png"))
    for nm, col in (("fill_biogel", (0.62, 0.06, 0.05)), ("fill_psi", (0.12, 0.22, 0.68))):
        f = np.zeros((92, 24, 3), np.float32) + np.array(col)
        n = np.asarray(Image.effect_noise((24, 92), 40).filter(ImageFilter.GaussianBlur(2))).astype(np.float32) / 255
        f *= (0.75 + 0.5 * n)[..., None]
        X = np.arange(24)[None, :]; f *= (0.7 + 0.3 * np.sin(np.pi * (X + 0.5) / 24))[..., None]    # rounder in the middle
        for _ in range(14):                                         # bubbles
            bx_, by_ = rng.integers(2, 22), rng.integers(2, 90)
            f[by_, bx_] = np.minimum(f[by_, bx_] * 1.8 + 0.1, 1)
        save(f, os.path.join(out, nm + ".png"))
    meta["vial"] = {"size": [W, H], "glass": [int(gx0), int(gy0), 24, 92], "screen_life": [16 - gx0, 368 - gy0],
                    "screen_psi": [600 - gx0, 368 - gy0],
                    "draw": "vial_empty (or nothing), then the fill texture clipped by vial_fill_mask from the bottom to the level, then vial_frame, then vial_highlight"}
    # cursors
    hpath = os.path.join(SRC, "ui_hand.png")
    if os.path.exists(hpath):
        h = Image.open(hpath).convert("RGB"); ha = np.asarray(h).astype(np.float32) / 255
        fgm = ha.max(-1) > 0.07
        ys, xs = np.where(fgm); hb = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        s = 30 / max(hb[2] - hb[0], hb[3] - hb[1])
        hw, hh = max(1, int((hb[2] - hb[0]) * s)), max(1, int((hb[3] - hb[1]) * s))
        im = h.crop(hb).resize((hw, hh), Image.LANCZOS)
        mk = Image.fromarray(fgm[hb[1]:hb[3], hb[0]:hb[2]].astype(np.uint8) * 255).resize((hw, hh), Image.LANCZOS)
        c = Image.new("RGBA", (32, 32)); c.paste(im, (1, 1), mk.point(lambda p: 255 if p > 127 else 0))
        ca = np.asarray(c).astype(np.float32); al = ca[..., 3] > 0
        rgb = grade(ca[..., :3] / 255) * 1.15
        # 1 px dark outline so the cursor reads on any floor
        ol = np.asarray(Image.fromarray(al.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3))) > 0
        outc = np.zeros((32, 32, 4), np.uint8); outc[ol & ~al] = (8, 7, 6, 255)
        outc[al, :3] = (np.clip(rgb[al], 0, 1) * 255).astype(np.uint8); outc[al, 3] = 255
        Image.fromarray(outc, "RGBA").save(os.path.join(out, "cursor_hand.png"))
        held = Image.fromarray(outc, "RGBA").rotate(-18, resample=Image.NEAREST, center=(4, 4))
        held.save(os.path.join(out, "cursor_hand_held.png"))
        ys, xs = np.where(al); tip = (int(xs.min()), int(ys[xs.argmin()]))
        top = (int(xs[ys.argmin()]), int(ys.min()))
        meta["cursor_hand"] = {"size": [32, 32], "hotspot": list(top if top[0] < 16 else tip)}
    t = Image.new("RGBA", (32, 32)); d = ImageDraw.Draw(t)
    for r, col in ((10, (20, 18, 16, 255)), (9, (170, 150, 110, 255))):
        d.ellipse((16 - r, 16 - r, 16 + r, 16 + r), outline=col, width=1 if r == 9 else 3)
    for (x0_, y0_, x1_, y1_) in ((16, 2, 16, 9), (16, 23, 16, 30), (2, 16, 9, 16), (23, 16, 30, 16)):
        d.line((x0_, y0_, x1_, y1_), fill=(20, 18, 16, 255), width=3); d.line((x0_, y0_, x1_, y1_), fill=(190, 60, 40, 255), width=1)
    t.save(os.path.join(out, "cursor_target.png")); meta["cursor_target"] = {"size": [32, 32], "hotspot": [16, 16]}
    # screens
    for src, dst in (("ui_title", "title"), ("ui_death", "death"), ("ui_loading", "loading"), ("ui_classbg", "class_select_bg")):
        if os.path.exists(os.path.join(SRC, src + ".png")):
            painting(src, os.path.join(out, dst + ".png")); meta[dst] = {"size": [640, 480]}
    json.dump(meta, open(os.path.join(out, "ui.json"), "w"), indent=1)
    print("ui ->", out, sorted(k for k in meta))


if __name__ == "__main__":
    main()
