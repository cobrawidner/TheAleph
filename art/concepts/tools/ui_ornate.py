"""Ornate SUBSTRATA interface frames: D1 carved panels x Giger biomechanics x Borges labyrinths, at exact engine geometry.

Usage: python ui_ornate.py OUT_DIR
Material from chatgpt/sheets: uix_border (vertebra-and-tube moulding), uix_corner (bone-and-steel corner boss with a
labyrinth roundel), uix_housing (biomechanical vial cradle), uix_glass (etched smoked glass), uix_vellum (dark vellum),
ui_steel (gunmetal field). Engraved hexagonal-gallery and meander marginalia are drawn procedurally, 1 px crisp, so they
read at 640x480 instead of turning to mush.

Geometry (from the game code): inventory 296x304 (SLOT_RECTS, grid 10x4 of 29 px at (3,184)); character, quest,
store and pattern book 300x304 (text from x=10, title baseline ~y=18-20, store credits at y=296); HUD: belt 8x29 at
screen (204,426), readied-pattern button (440,426,150,29), info line at y~470, vials' 24x92 glass at (16,368) and
(600,368). Title bars are left blank for the new font.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "chatgpt", "sheets")
CELL = 29
SLOT_RECTS = {"head": (119, 8, 58, 58), "amulet": (186, 22, 29, 29), "left_hand": (14, 52, 58, 87),
              "right_hand": (224, 52, 58, 87), "body": (119, 74, 58, 87), "left_ring": (43, 146, 29, 29),
              "right_ring": (224, 146, 29, 29)}
SS = 4
CREDITS = (98, 164, 100, 14)
TITLE_TEXT = (14, 8, 200, 17)


def load(name):
    return Image.open(os.path.join(SRC, name + ".png")).convert("RGB")


def arr(im):
    return np.asarray(im).astype(np.float32) / 255


def grade(a):
    l = a.mean(-1, keepdims=True)
    a = l + (a - l) * 0.9
    return np.clip((a - 0.012) / 0.96, 0, 1) ** 1.05


def fgmask(im, t=0.06):
    a = arr(im)
    return a.max(-1) > t


def shrink_rgba(im, mask, size):
    """Supersampled resize with a binary alpha from coverage (D1-hard edges)."""
    w, h = size
    big = im.resize((w * SS, h * SS), Image.LANCZOS)
    mk = Image.fromarray((mask * 255).astype(np.uint8)).resize((w * SS, h * SS), Image.LANCZOS)
    c = arr(big); m = np.asarray(mk).astype(np.float32) / 255
    m4 = m.reshape(h, SS, w, SS); cov = m4.mean((1, 3))
    col = (c * m[..., None]).reshape(h, SS, w, SS, 3).sum((1, 3)) / np.maximum(m4.sum((1, 3)), 1e-6)[..., None]
    col = np.clip(col * 1.12, 0, 1)                                 # a touch of lift so bone reads on dark steel
    return col, cov >= 0.5


def paste(dst, rgb, al, x, y):
    h, w = al.shape
    H, W, _ = dst.shape
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + w), min(H, y + h)
    if x0 >= x1 or y0 >= y1:
        return
    sub = al[y0 - y:y1 - y, x0 - x:x1 - x]
    dst[y0:y1, x0:x1][sub] = rgb[y0 - y:y1 - y, x0 - x:x1 - x][sub]


# ------------------------------------------------------------------ materials
class Kit:
    def __init__(self):
        b = load("uix_border"); bm = fgmask(b, 0.05)
        rows = np.where(bm.mean(1) > 0.5)[0]
        self.border = b.crop((0, rows.min(), b.width, rows.max() + 1))
        self.border_m = bm[rows.min():rows.max() + 1]
        c = load("uix_corner"); self.corner = c; self.corner_m = fgmask(c, 0.05)
        hs = load("uix_housing"); self.housing = hs; self.housing_m = fgmask(hs, 0.05)
        steel = load("ui_steel"); self.steel = arr(steel.resize((steel.width * 10 // 22, steel.height * 10 // 22), Image.LANCZOS))
        g = load("uix_glass"); self.glass = arr(g.resize((g.width // 2, g.height // 2), Image.LANCZOS))
        v = load("uix_vellum"); self.vellum = arr(v.resize((v.width // 2, v.height // 2), Image.LANCZOS)) * 0.55

    def tile(self, t, w, h, ox, oy):
        H, W, _ = t.shape
        ys = (np.arange(h) + oy) % H; xs = (np.arange(w) + ox) % W
        return t[ys][:, xs].copy()

    def strip(self, length, thick, vertical=False, flip=False):
        """The moulding at `thick` px, tiled to `length` px."""
        bw = max(1, int(self.border.width * thick / self.border.height))
        rgb, al = shrink_rgba(self.border, self.border_m, (bw, thick))
        reps = int(np.ceil(length / bw)) + 1
        rgb = np.concatenate([rgb] * reps, 1)[:, :length]; al = np.concatenate([al] * reps, 1)[:, :length]
        if flip:
            rgb, al = rgb[::-1], al[::-1]
        if vertical:
            rgb, al = np.transpose(rgb, (1, 0, 2))[:, ::-1], al.T[:, ::-1]
        return rgb, al

    def piece(self, box, size, rot=0, fx=False):
        """A crop of the corner boss (box = fractions x0,y0,x1,y1), e.g. its vertebral spine arm, resized to `size`."""
        W, H = self.corner.size
        b = (int(box[0] * W), int(box[1] * H), int(box[2] * W), int(box[3] * H))
        im = self.corner.crop(b); m = self.corner_m[b[1]:b[3], b[0]:b[2]]
        if rot:
            im = im.rotate(rot, expand=True); m = np.rot90(m, rot // 90)
        if fx:
            im = im.transpose(Image.FLIP_LEFT_RIGHT); m = m[:, ::-1]
        return shrink_rgba(im, m, size)

    def boss(self, size, fx=False, fy=False):
        rgb, al = shrink_rgba(self.corner, self.corner_m, (size, size))
        if fx:
            rgb, al = rgb[:, ::-1], al[:, ::-1]
        if fy:
            rgb, al = rgb[::-1], al[::-1]
        return rgb, al


# ------------------------------------------------------------------ engraving (Borges marginalia), 1 px crisp
def engrave_hex(a, x, y, w, h, r=7, k=0.06, seed=0):
    """Faint engraved hexagonal galleries: dark groove with a light lower lip."""
    im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
    dx = r * 1.732; rng = np.random.default_rng(seed)
    for j in range(-1, int(h / (r * 1.5)) + 2):
        for i in range(-1, int(w / dx) + 2):
            cx = i * dx + (dx / 2 if j % 2 else 0); cy = j * r * 1.5
            pts = [(cx + r * np.cos(np.pi / 6 + q * np.pi / 3), cy + r * np.sin(np.pi / 6 + q * np.pi / 3)) for q in range(7)]
            if rng.random() < 0.85:
                d.line(pts, fill=255, width=1)
    g = np.asarray(im).astype(np.float32) / 255
    lip = np.roll(g, 1, 0) * (1 - g)
    a[y:y + h, x:x + w] *= (1 - k * g)[..., None]
    a[y:y + h, x:x + w] += (k * 0.6 * lip)[..., None] * 0.5


def meander(a, x, y, length, vertical=False, k=0.10, step=4):
    """A Greek-key labyrinth line, engraved, along an edge."""
    pts = []; px = 0
    while px < length:
        pts += [(px, 0), (px + step, 0), (px + step, step), (px + step // 2, step), (px + step // 2, step // 2), (px + step * 1.5, step // 2)]
        px += step * 2
    im = Image.new("L", (length + 8, step + 2), 0); ImageDraw.Draw(im).line(pts, fill=255, width=1)
    g = np.asarray(im).astype(np.float32)[:, :length] / 255
    if vertical:
        g = g.T
    h, w = g.shape
    a[y:y + h, x:x + w] *= (1 - k * g)[..., None]
    a[y + 1:y + h + 1, x:x + w] += (k * 0.5 * g)[..., None] * 0.4


# ------------------------------------------------------------------ wells
def cell(a, kit, x, y, w, h, rng):
    """A pack cell: smoked glass sunk into the plate, separated by dark carved grooves (no bright outline)."""
    g = kit.tile(kit.glass, w, h, rng.integers(0, 500), rng.integers(0, 500))
    a[y:y + h, x:x + w] = np.minimum(g * 0.85, 0.14 + 0.1 * g)
    a[y, x:x + w] *= 0.4; a[y:y + h, x] *= 0.4
    a[y + h - 1, x + 1:x + w] = a[y + h - 1, x + 1:x + w] * 0.6 + np.array([0.20, 0.17, 0.12])
    a[y + 1:y + h, x + w - 1] = a[y + 1:y + h, x + w - 1] * 0.6 + np.array([0.20, 0.17, 0.12])


def well(a, kit, x, y, w, h, rng, rivets=True):
    g = kit.tile(kit.glass, w, h, rng.integers(0, 500), rng.integers(0, 500))
    a[y:y + h, x:x + w] = np.minimum(g * 0.85, 0.15 + 0.1 * g)
    # carved lip: raised steel outside (light top-left, dark bottom-right), deep shadow just inside the top/left
    bronze = np.array([0.30, 0.25, 0.17])
    a[y - 2, x - 2:x + w + 2] = a[y - 2, x - 2:x + w + 2] * 0.5 + bronze
    a[y - 2:y + h + 2, x - 2] = a[y - 2:y + h + 2, x - 2] * 0.5 + bronze
    a[y + h + 1, x - 2:x + w + 2] *= 0.35; a[y - 2:y + h + 2, x + w + 1] *= 0.35
    a[y - 1, x - 1:x + w + 1] *= 0.25; a[y - 1:y + h + 1, x - 1] *= 0.25
    a[y, x:x + w] *= 0.45; a[y:y + h, x] *= 0.45
    a[y + h, x - 1:x + w + 1] = a[y + h, x - 1:x + w + 1] * 0.6 + bronze * 0.7
    a[y - 1:y + h + 1, x + w] = a[y - 1:y + h + 1, x + w] * 0.6 + bronze * 0.7
    if rivets:
        bone = np.array([0.62, 0.55, 0.40])
        for (px, py) in ((x - 3, y - 3), (x + w + 1, y - 3), (x - 3, y + h + 1), (x + w + 1, y + h + 1)):
            a[py:py + 3, px:px + 3] = bone * 0.8
            a[py, px:px + 2] = bone * 1.25; a[py + 2, px + 1:px + 3] = bone * 0.4


def plate(a, kit, x, y, w, h, rng):
    """A raised steel button plate (D1's CHAR / QUESTS buttons): brighter than the
    band, lit top-left and shadowed bottom-right, with a thin bronze rim."""
    g = kit.tile(kit.steel, w, h, rng.integers(0, 300), rng.integers(0, 300))
    a[y:y + h, x:x + w] = 0.10 + g * 0.55
    bronze = np.array([0.30, 0.25, 0.17])
    a[y - 1, x - 1:x + w + 1] = a[y - 1, x - 1:x + w + 1] * 0.3 + bronze * 0.9
    a[y - 1:y + h + 1, x - 1] = a[y - 1:y + h + 1, x - 1] * 0.3 + bronze * 0.9
    a[y + h, x - 1:x + w + 1] *= 0.2; a[y - 1:y + h + 1, x + w] *= 0.2
    a[y, x:x + w] = a[y, x:x + w] * 0.6 + 0.22; a[y:y + h, x] = a[y:y + h, x] * 0.6 + 0.18
    a[y + h - 1, x:x + w] *= 0.45; a[y:y + h, x + w - 1] *= 0.45


# ------------------------------------------------------------------ frames (one family: same moulding, bosses, bevel)
M = 8            # moulding width on every edge of every panel
BEV = 2          # inner bevel just inside the moulding
C = 22           # corner boss size on every corner of every panel
LIP = 3          # wells' carved lip + clearance outside each rect


def base_field(kit, w, h, rng):
    a = kit.tile(kit.steel, w, h, rng.integers(0, 300), rng.integers(0, 300)) * 0.95
    Y, X = np.mgrid[0:h, 0:w]
    vig = 1 - 0.28 * (np.maximum(np.abs(X - w / 2) / (w / 2), np.abs(Y - h / 2) / (h / 2)) ** 3)
    a *= vig[..., None]
    engrave_hex(a, 0, 0, w, h, r=9, k=0.16, seed=int(rng.integers(1e6)))
    return a


class Canvas:
    """Panel pixels + a mask of every ornament pixel, so rects can be checked against ornament."""
    def __init__(self, a):
        self.a = a; self.orn = np.zeros(a.shape[:2], bool)

    def put(self, rgb, al, x, y, dim=1.0):
        h, w = al.shape; H, W = self.orn.shape
        x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + w), min(H, y + h)
        if x0 >= x1 or y0 >= y1:
            return
        sub = al[y0 - y:y1 - y, x0 - x:x1 - x]
        self.a[y0:y1, x0:x1][sub] = (rgb[y0 - y:y1 - y, x0 - x:x1 - x] * dim)[sub]
        self.orn[y0:y1, x0:x1] |= sub


def frame(cv, kit, rng):
    """Continuous moulding round the whole panel, the same corner boss on all four corners, a 2 px inner bevel."""
    a = cv.a; h, w, _ = a.shape
    r, al = kit.strip(w, M); cv.put(r, al, 0, 0)
    r, al = kit.strip(w, M, flip=True); cv.put(r, al, 0, h - M)
    r, al = kit.strip(h, M, vertical=True); cv.put(r, al, 0, 0)
    r, al = kit.strip(h, M, vertical=True); cv.put(r[:, ::-1], al[:, ::-1], w - M, 0)
    a[M:M + BEV, M:w - M] *= 0.35; a[M:h - M, M:M + BEV] *= 0.35
    a[h - M - BEV:h - M, M:w - M] = np.minimum(a[h - M - BEV:h - M, M:w - M] * 1.5 + 0.03, 1)
    a[M:h - M, w - M - BEV:w - M] = np.minimum(a[M:h - M, w - M - BEV:w - M] * 1.5 + 0.03, 1)
    cv.orn[:M + BEV, :] = True; cv.orn[h - M - BEV:, :] = True; cv.orn[:, :M + BEV] = True; cv.orn[:, w - M - BEV:] = True
    for fx in (False, True):
        for fy in (False, True):
            r, al = kit.boss(C, fx, fy); cv.put(r, al, w - C if fx else 0, h - C if fy else 0)


def rib(cv, kit, x, y, length, t=4, flip=False):
    r, al = kit.strip(length, t, flip=flip); cv.put(r, al, x, y)


def save(a, path, alpha=None):
    rgb = (grade(np.clip(a, 0, 1)) * 255).astype(np.uint8)
    im = Image.fromarray(rgb, "RGB")
    if alpha is not None:
        im.putalpha(Image.fromarray((alpha > 0).astype(np.uint8) * 255, "L"))
    im.save(path)


def page(a, kit, x, y, w, h, material, rng):
    src = kit.glass if material == "glass" else kit.vellum
    p = kit.tile(src, w, h, rng.integers(0, 400), rng.integers(0, 400))
    p = np.minimum(p * (0.75 if material == "glass" else 1.0), 0.17)
    a[y:y + h, x:x + w] = p
    engrave_hex(a, x, y, w, h, r=12, k=0.09 if material == "glass" else 0.06, seed=int(rng.integers(1e6)))
    a[y, x:x + w] *= 0.3; a[y:y + h, x] *= 0.3
    a[y + h - 1, x:x + w] = np.minimum(a[y + h - 1, x:x + w] * 1.5 + 0.04, 1)
    a[y:y + h, x + w - 1] = np.minimum(a[y:y + h, x + w - 1] * 1.5 + 0.04, 1)
    meander(a, x + 3, y + 3, w - 6, k=0.14); meander(a, x + 3, y + h - 8, w - 6, k=0.14)


# ---- text panels: 300x304
TP_W, TP_H = 300, 304


def text_panel(kit, rng, material):
    w, h = TP_W, TP_H
    cv = Canvas(base_field(kit, w, h, rng)); a = cv.a
    frame(cv, kit, rng)
    arm_w = 0
    ty = M + BEV + 1; th = 17
    title = (C + 2, ty, w - C - arm_w - 3 - (C + 2), th)
    rib_y = ty + th + 1
    rib(cv, kit, M + BEV, rib_y, w - 2 * (M + BEV), 3, flip=True)
    py = rib_y + 3 + 2; ph = h - C - 2 - py
    pg = (M + BEV + 2, py, w - 2 * (M + BEV + 2), ph)
    page(a, kit, *pg, material, rng)
    return cv, {"title_text": list(title), "page": list(pg)}


# ---- inventory: 316x336, equipment + credits + pack inside one frame
INV_W, INV_H = 316, 336
INV_POS = (318, 8)
SLOTS = {"head": (129, 13, 58, 58), "amulet": (194, 13, 29, 29), "left_hand": (50, 48, 58, 87),
         "right_hand": (208, 48, 58, 87), "body": (129, 82, 58, 87), "left_ring": (65, 150, 29, 29),
         "right_ring": (222, 150, 29, 29)}
CREDITS = (108, 176, 100, 14)
GRID = (13, 196)
FIG_SCALE = 0.1364          # uix_figure4: helmet top -> y 15, mid-thigh (image bottom) -> y 186; hands at x 79 / 237
FIG_TOP = 15                # helmet top in panel px
FIG_CX = 619                # source x midway between the hands


def figure(a, kit):
    """ChatGPT's bas-relief marine (uix_figure4: a human colony marine, arms down in an A-pose, cropped at mid-thigh) sunk into the plate behind the paper-doll: graded to the panel's dark
    gunmetal, low contrast, 4x box-filtered with a hard edge so it stays crisp at 1x; cropped above the pack divider."""
    im = load("uix_figure4"); m = fgmask(im, 0.07)
    W, H = int(round(im.width * FIG_SCALE)), int(round(im.height * FIG_SCALE))
    rgb, al = shrink_rgba(im, m, (W, H))
    lum = rgb.mean(-1, keepdims=True)
    rgb = lum + (rgb - lum) * 0.6                                   # toward the plate's neutral gunmetal
    rgb = 0.04 + rgb * 0.9                                          # dark, low contrast: items must read on top
    x0 = int(round(158 - FIG_CX * FIG_SCALE)); y0 = FIG_TOP
    h, w = al.shape
    ys, xs = slice(max(0, y0), min(184, y0 + h)), slice(max(0, x0), min(a.shape[1], x0 + w))
    sub_al = al[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]
    sub = rgb[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]
    region = a[ys, xs]
    region[sub_al] = region[sub_al] * 0.15 + sub[sub_al] * 0.85
    # a thin cut line round the figure so it reads as carved into the plate
    from scipy import ndimage as ndi
    full = np.zeros(a.shape[:2], bool); full[ys, xs] = sub_al
    ring = ndi.binary_dilation(full) & ~full
    a[ring] *= 0.45


def inventory(kit, rng):
    w, h = INV_W, INV_H
    cv = Canvas(base_field(kit, w, h, rng)); a = cv.a
    frame(cv, kit, rng)
    figure(a, kit)
    # divider between paper-doll and pack, broken around the credits plate
    cx, cy, cw, ch = CREDITS
    rib(cv, kit, M + BEV, 186, cx - 6 - (M + BEV), 4)
    rib(cv, kit, cx + cw + 6, 186, w - (M + BEV) - (cx + cw + 6), 4)
    for k_, (x, y, ww, hh) in SLOTS.items():
        well(a, kit, x, y, ww, hh, rng, rivets=False)
    cx, cy, cw, ch = CREDITS
    well(a, kit, cx, cy, cw, ch, rng, rivets=False); a[cy:cy + ch, cx:cx + cw] *= 0.8
    gx, gy = GRID
    for j in range(4):
        for i in range(10):
            cell(a, kit, gx + i * CELL, gy + j * CELL, CELL, CELL, rng)
    gw, gh = 10 * CELL, 4 * CELL
    a[gy - 2, gx - 2:gx + gw + 2] *= 0.3; a[gy - 2:gy + gh + 2, gx - 2] *= 0.3
    edge = np.array([0.28, 0.23, 0.16])
    a[gy + gh + 1, gx - 2:gx + gw + 2] = a[gy + gh + 1, gx - 2:gx + gw + 2] * 0.6 + edge
    a[gy - 2:gy + gh + 2, gx + gw + 1] = a[gy - 2:gy + gh + 2, gx + gw + 1] * 0.6 + edge
    return cv


# ---- HUD: 640x130 at screen y=350
HUD_Y0 = 310
# D1's control panel: the belt along the top of the band, the item description
# window under it, between the vials.
# D1's control panel. Three buttons a side (CHAR QUESTS MAP | INV PATTERNS
# CODEX); between them the belt, flanked by two squares (MENU on the left,
# the readied pattern on the right, both to become symbols), and the item
# description window under them.
BAND_Y = 360
BELT = (204, 374)
SQ = 36
DESC = (158, 420, 324, 52)
BTN_W, BTN_H, BTN_STEP = 72, 30, 34
BTN_LX, BTN_RX, BTN_Y = 78, 490, 374
BUTTONS = {k: (BTN_LX, BTN_Y + i * BTN_STEP, BTN_W, BTN_H) for i, k in enumerate(["char", "quests", "map"])}
BUTTONS.update({k: (BTN_RX, BTN_Y + i * BTN_STEP, BTN_W, BTN_H) for i, k in enumerate(["inv", "patterns", "codex"])})
BUTTONS["menu"] = (BELT[0] - 6 - SQ, BTN_Y, SQ, SQ)
READIED = (BELT[0] + 8 * CELL + 6, BTN_Y, SQ, SQ)


def hud(kit, rng):
    from scipy import ndimage as ndi
    W, H, Y0 = 640, 170, HUD_Y0
    a = np.zeros((H, W, 3), np.float32); alpha = np.zeros((H, W), bool)
    cv = Canvas(a)
    band_top = BAND_Y - Y0
    hs, hm = kit.housing, np.asarray(kit.housing_m)
    hx0, hx1 = np.where(hm.any(0))[0][[0, -1]]; hy0, hy1 = np.where(hm.any(1))[0][[0, -1]]
    crop = hs.crop((hx0, hy0, hx1 + 1, hy1 + 1)); cm = hm[hy0:hy1 + 1, hx0:hx1 + 1]
    holes = ndi.binary_fill_holes(cm) & ~cm
    lab, n = ndi.label(holes); sizes = ndi.sum(holes, lab, range(1, n + 1)); win = lab == (1 + int(np.argmax(sizes)))
    wy, wx = np.where(win)
    # scale so the window holds the 24x92 glass with a little clearance (28x98), feet on the bar's floor
    kx = 28 / (wx.max() + 1 - wx.min()); ky = 98 / (wy.max() + 1 - wy.min())
    hw, hh = int(round(crop.width * kx)), int(round(crop.height * ky))
    rgb, m = shrink_rgba(crop, cm, (hw, hh))
    wx0, wy0, wx1, wy1 = wx.min() * kx, wy.min() * ky, (wx.max() + 1) * kx, (wy.max() + 1) * ky
    ytop = H - hh
    vials = {}
    for side, x in (("life", 4), ("psi", W - 4 - hw)):
        gx = int(round(x + (wx0 + wx1) / 2 - 12)); gy = int(round(Y0 + ytop + (wy0 + wy1) / 2 - 46))
        vials[side] = {"housing": [x, Y0 + ytop, hw, hh], "glass_screen": [gx, gy, 24, 92],
                       "window_screen": [int(np.ceil(x + wx0)), int(np.ceil(Y0 + ytop + wy0)), int(wx1 - wx0), int(wy1 - wy0)]}
    xl = 4 + hw - 6; xr = W - 4 - hw + 6
    b = base_field(kit, xr - xl, H - band_top, rng)
    a[band_top:, xl:xr] = b; alpha[band_top:, xl:xr] = True
    r, al = kit.strip(xr - xl, M); cv.put(r, al, xl, band_top)
    r, al = kit.strip(xr - xl, 3, flip=True); cv.put(r, al, xl, H - 3)
    a[band_top + M:band_top + M + BEV, xl:xr] *= 0.35
    cv.orn[band_top:band_top + M + BEV, xl:xr] = True; cv.orn[H - 3:, xl:xr] = True
    by = BELT[1] - Y0
    for i in range(8):
        cell(a, kit, BELT[0] + i * CELL, by, CELL, CELL, rng)
    rx, ry, rw, rh = READIED
    well(a, kit, rx, ry - Y0, rw, rh, rng, rivets=True)
    for (bx_, by_, bw_, bh_) in BUTTONS.values():
        plate(a, kit, bx_, by_ - Y0, bw_, bh_, rng)
    dx, dy, dw, dh = DESC
    well(a, kit, dx, dy - Y0, dw, dh, rng, rivets=True)
    for side in ("life", "psi"):
        x = vials[side]["housing"][0]
        cv.put(rgb, m, x, ytop); alpha[ytop:, x:x + hw] |= m
    return cv, alpha, vials


def outline(im, rects, scale, col=(255, 0, 255)):
    big = im.resize((im.width * scale, im.height * scale), Image.NEAREST).convert("RGB")
    d = ImageDraw.Draw(big)
    for (x, y, w, h) in rects:
        d.rectangle((x * scale, y * scale, (x + w) * scale - 1, (y + h) * scale - 1), outline=col, width=1)
    return big


def check(cv, rects, name, pad=LIP):
    bad = []
    for (x, y, w, h) in rects:
        x0, y0 = max(0, x - pad), max(0, y - pad)
        if cv.orn[y0:y + h + pad, x0:x + w + pad].any():
            bad.append((x, y, w, h))
    print(name, "rects crossing ornament:", bad if bad else "none")
    return bad


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "ui")
    os.makedirs(out, exist_ok=True)
    chk = os.path.join(out, "check"); os.makedirs(chk, exist_ok=True)
    kit = Kit(); rng = np.random.default_rng(9)
    mp = os.path.join(out, "ui.json"); meta = json.load(open(mp)) if os.path.exists(mp) else {}
    allbad = 0
    cv = inventory(kit, rng); save(cv.a, os.path.join(out, "inventory_panel.png"))
    cells = [(GRID[0] + i * CELL, GRID[1] + j * CELL, CELL, CELL) for j in range(4) for i in range(10)]
    allbad += len(check(cv, list(SLOTS.values()) + [CREDITS] + [(GRID[0], GRID[1], 10 * CELL, 4 * CELL)], "inventory_panel"))
    im = Image.open(os.path.join(out, "inventory_panel.png"))
    for s_ in (1, 3):
        outline(im, list(SLOTS.values()) + [CREDITS] + cells, s_).save(os.path.join(chk, f"inventory_panel_rects_{s_}x.png"))
    meta["inventory_panel"] = {"size": [INV_W, INV_H], "screen_pos": list(INV_POS), "slots": {k: list(v) for k, v in SLOTS.items()},
                               "grid_origin": list(GRID), "grid": [10, 4], "cell": CELL, "credits": list(CREDITS)}
    for n, mat in (("character_panel", "glass"), ("patterns_panel", "vellum"), ("quest_panel", "vellum"), ("store_panel", "glass")):
        cv, rr = text_panel(kit, rng, mat); save(cv.a, os.path.join(out, n + ".png"))
        allbad += len(check(cv, [tuple(rr["title_text"]), tuple(rr["page"])], n, pad=0))
        im = Image.open(os.path.join(out, n + ".png"))
        for s_ in (1, 3):
            outline(im, [tuple(rr["title_text"]), tuple(rr["page"])], s_).save(os.path.join(chk, f"{n}_rects_{s_}x.png"))
        meta[n] = {"size": [TP_W, TP_H], "screen_pos": [10, 16], **rr}
    cv, alpha, vials = hud(kit, rng); save(cv.a, os.path.join(out, "hud_bar.png"), alpha)
    hr = [(BELT[0] + i * CELL, BELT[1] - HUD_Y0, CELL, CELL) for i in range(8)] + [(DESC[0], DESC[1] - HUD_Y0, DESC[2], DESC[3])] \
        + [(READIED[0], READIED[1] - HUD_Y0, READIED[2], READIED[3])]
    br = [(x, y - HUD_Y0, w, h) for (x, y, w, h) in BUTTONS.values()]
    allbad += len(check(cv, [(BELT[0], BELT[1] - HUD_Y0, 8 * CELL, CELL), hr[-2], hr[-1]] + br, "hud_bar"))
    hr += br
    vr = [(v["glass_screen"][0], v["glass_screen"][1] - HUD_Y0, 24, 92) for v in vials.values()]
    for side, v in vials.items():
        gx, gy, _, _ = v["glass_screen"]; wx, wy, ww, wh = v["window_screen"]
        ok = wx <= gx and gx + 24 <= wx + ww and wy <= gy and gy + 92 <= wy + wh
        print("vial", side, "glass", v["glass_screen"], "window", v["window_screen"], "inside" if ok else "NOT INSIDE")
    im = Image.open(os.path.join(out, "hud_bar.png")).convert("RGBA"); bg = Image.new("RGBA", im.size, (0, 0, 0, 255)); bg.alpha_composite(im)
    for s_ in (1, 3):
        outline(bg, hr + vr, s_).save(os.path.join(chk, f"hud_bar_rects_{s_}x.png"))
    vm = meta.get("vial", {})
    g0 = vm.get("glass", [0, 0, 24, 92])
    vm.update({"glass_screen_life": vials["life"]["glass_screen"], "glass_screen_psi": vials["psi"]["glass_screen"],
               "screen_life": [vials["life"]["glass_screen"][0] - g0[0], vials["life"]["glass_screen"][1] - g0[1]],
               "screen_psi": [vials["psi"]["glass_screen"][0] - g0[0], vials["psi"]["glass_screen"][1] - g0[1]]})
    meta["vial"] = vm
    meta["hud_bar"] = {"size": [640, 170], "screen_pos": [0, HUD_Y0], "band_screen_y": BAND_Y, "belt_screen": list(BELT),
                       "description_screen": list(DESC),
                       "buttons_screen": {k: list(v) for k, v in BUTTONS.items()},
                       "readied_button_screen": list(READIED),
                       "housings_screen": {k: v["housing"] for k, v in vials.items()},
                       "note": "transparent above the band except the two vial housings"}
    json.dump(meta, open(mp, "w"), indent=1)
    print("ornate ui ->", out, "| crossings:", allbad)


if __name__ == "__main__":
    main()
