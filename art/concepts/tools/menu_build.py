"""Front-end menu art (D1-style flow) -> art/concepts/ui/menu/.

Usage: python menu_build.py
Sources (chatgpt/sheets): m_title (black sky, far headframe), m_menu (dark smoke over rock strata), m_sigil (the
Sleeper's sign), <class>_portrait (the class-select busts). Frames reuse ui_ornate's kit (moulding, bone-and-steel bosses,
bronze-lipped wells, etched glass), so the menus match the HUD and panels. The logo is held until its wording is final.
Writes title_bg, menu_bg, select_bg (640x480), sigil (12 frames of 30x30), button / button_hot (100x30),
hero_<class> (180x100) and menu.json (size, frames, rects).
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ui_ornate as uo                                     # noqa: E402
from props import cut                                      # noqa: E402

SRC = os.path.join(HERE, "..", "chatgpt", "sheets")
OUT = os.path.join(HERE, "..", "ui", "menu")
SS = 4


def arr(im):
    return np.asarray(im.convert("RGB")).astype(np.float32) / 255


def grade(a):
    l = a.mean(-1, keepdims=True)
    a = l + (a - l) * 0.88
    return np.clip((a - 0.012) / 0.96, 0, 1) ** 1.06


def screen(name, dark=1.0, vignette=0.0):
    im = Image.open(os.path.join(SRC, name + ".png")).convert("RGB")
    w, h = im.size
    if w / h > 4 / 3:
        nw = int(h * 4 / 3); im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = int(w * 3 / 4); im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    a = arr(im.resize((640, 480), Image.LANCZOS)) * dark
    if vignette:
        Y, X = np.mgrid[0:480, 0:640].astype(np.float32)
        r = np.sqrt(((X - 320) / 320) ** 2 + ((Y - 300) / 240) ** 2)
        a *= (1 - vignette * np.clip(1 - r, 0, 1) ** 1.5)[..., None]         # darker in the middle, where text goes
    return a


def save(a, path, alpha=None):
    rgb = (grade(np.clip(a, 0, 1)) * 255).astype(np.uint8)
    im = Image.fromarray(rgb, "RGB")
    if alpha is not None:
        im.putalpha(Image.fromarray((alpha > 0).astype(np.uint8) * 255, "L"))
    im.save(path)


def framed(cv, kit, rect, rng, material="glass", M=8):
    """Moulding just OUTSIDE rect (x0, y0, x1, y1), bosses outside the corners, a dark etched page inside."""
    x0, y0, x1, y1 = rect
    a = cv.a
    w, h = x1 - x0, y1 - y0
    r, al = kit.strip(w + 2 * M, M); cv.put(r, al, x0 - M, y0 - M)
    r, al = kit.strip(w + 2 * M, M, flip=True); cv.put(r, al, x0 - M, y1)
    r, al = kit.strip(h, M, vertical=True); cv.put(r, al, x0 - M, y0)
    r, al = kit.strip(h, M, vertical=True); cv.put(r[:, ::-1], al[:, ::-1], x1, y0)
    page = kit.tile(kit.glass if material == "glass" else kit.vellum, w, h, rng.integers(0, 400), rng.integers(0, 400))
    a[y0:y1, x0:x1] = np.minimum(page * 0.6, 0.11)
    a[y0:y0 + 2, x0:x1] *= 0.3; a[y0:y1, x0:x0 + 2] *= 0.3                  # inner shadow under the moulding
    C = 18
    for fx in (False, True):
        for fy in (False, True):
            rr, aa = kit.boss(C, fx, fy)
            cv.put(rr, aa, (x1 + M - C + 4) if fx else (x0 - M - 4), (y1 + M - C + 4) if fy else (y0 - M - 4))


def select_bg(kit, rng, base):
    cv = uo.Canvas(base * 0.55)
    rects = {"title_band": (24, 18, 616, 58), "left_panel": (24, 82, 244, 412), "right_panel": (266, 82, 616, 412),
             "button_strip": (266, 420, 616, 466)}
    framed(cv, kit, rects["title_band"], rng, "vellum")
    framed(cv, kit, rects["left_panel"], rng)
    framed(cv, kit, rects["right_panel"], rng)
    # the button strip shares the right panel's lower moulding as its top edge
    x0, y0, x1, y1 = rects["button_strip"]
    a = cv.a
    a[y0:y1, x0:x1] = np.minimum(kit.tile(kit.glass, x1 - x0, y1 - y0, 7, 9) * 0.5, 0.09)
    r, al = kit.strip(x1 - x0 + 16, 8, flip=True); cv.put(r, al, x0 - 8, y1)
    r, al = kit.strip(y1 - y0, 8, vertical=True); cv.put(r, al, x0 - 8, y0); cv.put(r[:, ::-1], al[:, ::-1], x1, y0)
    # portrait window: a bronze-lipped well inside the left panel
    px0, py0, px1, py1 = 44, 98, 224, 198
    uo.well(a, kit, px0, py0, px1 - px0, py1 - py0, rng, rivets=True)
    a[py0:py1, px0:px1] *= 0.6
    rects["portrait"] = (px0, py0, px1, py1); rects["stats"] = (44, 214, 224, 400)
    return cv.a, rects


def sigil():
    objs, _ = cut(os.path.join(SRC, "m_sigil.png"), 0.01, 4)
    rgb, mask = max(objs, key=lambda o: o[1].sum())
    h, w = mask.shape; s = max(h, w)
    big = np.zeros((s, s, 3), np.float32); bm = np.zeros((s, s), np.float32)
    big[(s - h) // 2:(s - h) // 2 + h, (s - w) // 2:(s - w) // 2 + w] = rgb
    bm[(s - h) // 2:(s - h) // 2 + h, (s - w) // 2:(s - w) // 2 + w] = mask
    src = Image.fromarray((big * 255).astype(np.uint8)); srcm = Image.fromarray((bm * 255).astype(np.uint8))
    N, F = 12, 30
    strip = Image.new("RGBA", (F * N, F))
    for i in range(N):
        ang = -120 * i / N                                                  # 3-fold sign: a 120-degree turn loops seamlessly
        r = src.rotate(ang, Image.BICUBIC).resize((F * SS, F * SS), Image.LANCZOS)
        m = srcm.rotate(ang, Image.BICUBIC).resize((F * SS, F * SS), Image.LANCZOS)
        c = np.asarray(r).astype(np.float32) / 255; al = np.asarray(m).astype(np.float32) / 255
        a4 = al.reshape(F, SS, F, SS); cov = a4.mean((1, 3))
        col = (c * al[..., None]).reshape(F, SS, F, SS, 3).sum((1, 3)) / np.maximum(a4.sum((1, 3)), 1e-6)[..., None]
        col = grade(np.clip(col * 0.85, 0, 1))                              # dull, tarnished gold
        strip.paste(Image.fromarray(np.dstack([(col * 255).astype(np.uint8), ((cov >= 0.5) * 255).astype(np.uint8)]), "RGBA"), (i * F, 0))
    return strip


def button(kit, rng, hot):
    w, h = 100, 30
    a = kit.tile(kit.steel, w, h, 40, 60) * 0.8
    a[0:2, :] = a[0:2, :] * 0.5 + 0.18; a[:, 0:2] = a[:, 0:2] * 0.5 + 0.18      # raised lip, lit upper left
    a[h - 2:, :] *= 0.35; a[:, w - 2:] *= 0.35
    a[4:h - 4, 4:w - 4] = np.minimum(kit.tile(kit.glass, w - 8, h - 8, 3, 5) * (0.9 if hot else 0.6), 0.16 if hot else 0.1)
    bronze = np.array([0.42, 0.33, 0.18]) if hot else np.array([0.26, 0.21, 0.14])
    a[3, 3:w - 3] = bronze; a[3:h - 3, 3] = bronze; a[h - 4, 3:w - 3] = bronze * 0.7; a[3:h - 3, w - 4] = bronze * 0.7
    if hot:                                                                 # a faint ember warmth inside the plate
        Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
        g = np.exp(-(((X - w / 2) / (w * 0.45)) ** 2 + ((Y - h / 2) / (h * 0.5)) ** 2))
        a += (g * 0.08)[..., None] * np.array([1.0, 0.55, 0.2])
    for (x, y) in ((6, 6), (w - 7, 6), (6, h - 7), (w - 7, h - 7)):
        a[y - 1:y + 1, x - 1:x + 1] = np.array([0.55, 0.5, 0.4])
    return a


def hero(cls):
    """Head and shoulders: the bust's top ~52% padded out sideways with its own black ground to the 1.8:1 window."""
    im = Image.open(os.path.join(SRC, cls + "_portrait.png")).convert("RGB")
    w, h = im.size
    ch = int(h * 0.52); cw = int(ch * 1.8)
    canvas = Image.new("RGB", (cw, ch), (0, 0, 0))
    canvas.paste(im.crop((0, 0, w, ch)), ((cw - w) // 2, 0))
    return arr(canvas.resize((180, 100), Image.LANCZOS))


def main():
    os.makedirs(OUT, exist_ok=True)
    rng = np.random.default_rng(12)
    kit = uo.Kit()
    meta = {}
    save(screen("m_title", 1.0), os.path.join(OUT, "title_bg.png")); meta["title_bg.png"] = {"size": [640, 480], "frames": 1,
        "note": "logo centred y 140-250, 'Press any key' at y ~400"}
    mb = screen("m_menu", 0.85, 0.45)
    save(mb, os.path.join(OUT, "menu_bg.png")); meta["menu_bg.png"] = {"size": [640, 480], "frames": 1,
        "note": "logo y 20-75, menu text centred y 200-400"}
    sb, rects = select_bg(kit, rng, mb)
    save(sb, os.path.join(OUT, "select_bg.png")); meta["select_bg.png"] = {"size": [640, 480], "frames": 1,
        "rects": {k: list(v) for k, v in rects.items()}, "note": "rects are x0, y0, x1, y1; all clear and dark inside"}
    sigil().save(os.path.join(OUT, "sigil.png")); meta["sigil.png"] = {"size": [360, 30], "frame": [30, 30], "frames": 12,
        "fps": 12, "note": "horizontal strip; one 120-degree turn of the 3-fold sign, loops seamlessly"}
    for hot in (False, True):
        n = "button_hot.png" if hot else "button.png"
        save(button(kit, rng, hot), os.path.join(OUT, n)); meta[n] = {"size": [100, 30], "frames": 1}
    for c in ("marine", "scout", "psion"):
        save(hero(c), os.path.join(OUT, f"hero_{c}.png")); meta[f"hero_{c}.png"] = {"size": [180, 100], "frames": 1}
    meta["logo.png"] = {"status": "held: wording not final (source chatgpt/sheets/m_logo.png reads ALEPH)"}
    json.dump(meta, open(os.path.join(OUT, "menu.json"), "w"), indent=1)
    print("menu ->", OUT)


if __name__ == "__main__":
    main()
