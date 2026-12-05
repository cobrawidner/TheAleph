"""Glow layers for lit fixtures (review_2026-12-04, item 2.1/2.3).

For a prop X.png under art/game/world, writes art/concepts/glow/<same path>/X_glow.png:
same pixel size as X.png (whole strip for animated props), binary alpha, only the
emissive pixels (bulb, flame, screen, fluid), brightened. The engine draws it over
the prop, unshaded, while the fixture is lit.

Two kinds of rule:
  * pick: keep source pixels that pass an HSV test (optionally inside a box) and
    brighten them (own colour);
  * paint: the stand-in has no lit part worth keeping (a dark globe, unlit candles,
    dark orbs), so the lit part is painted over the source shape from a ramp.

  python tools/glow_masks.py            # writes all masks + out/glow_check.png
"""
import colorsys
import os

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
CONCEPTS = os.path.dirname(HERE)
GAME = os.path.join(os.path.dirname(CONCEPTS), "game")
OUT = os.path.join(CONCEPTS, "glow")


def load(rel):
    return np.asarray(Image.open(os.path.join(GAME, rel)).convert("RGBA")).astype(np.float32) / 255.0


def hsv(a):
    rgb = a[..., :3]
    mx = rgb.max(-1)
    mn = rgb.min(-1)
    d = mx - mn
    s = np.where(mx > 0, d / np.maximum(mx, 1e-6), 0)
    h = np.zeros_like(mx)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    m = d > 1e-6
    hr = ((g - b) / np.maximum(d, 1e-6)) % 6
    hg = (b - r) / np.maximum(d, 1e-6) + 2
    hb = (r - g) / np.maximum(d, 1e-6) + 4
    h = np.where(mx == r, hr, np.where(mx == g, hg, hb)) * 60
    h = np.where(m, h, 0)
    return h, s, mx


def brighten(rgb, gain=1.35, lift=0.04):
    return np.clip(rgb * gain + lift, 0, 1)


def ramp(stops, t):
    """stops: list of (t, (r,g,b)) 0..1, t array -> rgb."""
    t = np.clip(t, 0, 1)
    ts = np.array([s[0] for s in stops])
    cs = np.array([s[1] for s in stops], dtype=np.float32) / 255.0
    out = np.zeros(t.shape + (3,), np.float32)
    for c in range(3):
        out[..., c] = np.interp(t, ts, cs[:, c])
    return out


def save(rel, rgb, mask):
    h, w = mask.shape
    img = np.zeros((h, w, 4), np.uint8)
    img[..., :3] = (np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8)
    img[..., 3] = np.where(mask, 255, 0)
    img[~mask, :3] = 0
    dst = os.path.join(OUT, os.path.dirname(rel), os.path.basename(rel)[:-4] + "_glow.png")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    Image.fromarray(img, "RGBA").save(dst)
    return dst, int(mask.sum())


def box_mask(shape, box):
    m = np.zeros(shape, bool)
    if box is None:
        m[:] = True
    else:
        x0, y0, x1, y1 = box
        m[y0:y1, x0:x1] = True
    return m


def fill_holes(m):
    """Mask pixels not reachable from the border through non-mask pixels become mask (embers inside a flame)."""
    H, W = m.shape
    out = np.zeros_like(m)
    stack = [(y, x) for y in range(H) for x in (0, W - 1)] + [(y, x) for x in range(W) for y in (0, H - 1)]
    while stack:
        y, x = stack.pop()
        if 0 <= y < H and 0 <= x < W and not m[y, x] and not out[y, x]:
            out[y, x] = True
            stack += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
    return ~out


def pick(rel, test, box=None, gain=1.35, lift=0.04, frames=1, grow=0, holes=False):
    a = load(rel)
    h, s, v = hsv(a)
    solid = a[..., 3] > 0.5
    fw = a.shape[1] // frames
    region = np.zeros(solid.shape, bool)
    for f in range(frames):
        bm = box_mask((a.shape[0], fw), box)
        region[:, f * fw:(f + 1) * fw] = bm
    m = solid & region & test(h, s, v)
    for _ in range(grow):  # take in the 4-neighbours that are also fairly bright (soft edges of a flame)
        n = m.copy()
        n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]
        m = n & solid & region & (v > 0.35)
    if holes:
        fw = m.shape[1] // frames
        for f in range(frames):
            sl = m[:, f * fw:(f + 1) * fw]
            m[:, f * fw:(f + 1) * fw] = fill_holes(sl) & solid[:, f * fw:(f + 1) * fw]
    return save(rel, brighten(a[..., :3], gain, lift), m)


def disk_glow(rel, discs, stops, texture=0.35):
    """Paint discs (cx, cy, r, hot_dx, hot_dy) over solid pixels with a ramp by distance from the hot spot."""
    a = load(rel)
    solid = a[..., 3] > 0.5
    H, W = solid.shape
    yy, xx = np.mgrid[:H, :W].astype(np.float32)
    rgb = np.zeros((H, W, 3), np.float32)
    m = np.zeros((H, W), bool)
    lum = a[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32)
    for cx, cy, r, hdx, hdy in discs:
        inside = ((xx - cx) ** 2 + (yy - cy) ** 2 <= r * r) & solid
        hx, hy = cx + hdx, cy + hdy
        d = np.sqrt((xx - hx) ** 2 + (yy - hy) ** 2) / (r + np.hypot(hdx, hdy))
        c = ramp(stops, 1.0 - d)
        tex = (1 - texture) + texture * np.clip(lum / max(lum[inside].max(), 1e-3), 0, 1)[..., None] if inside.any() else 1
        c = c * tex
        rgb = np.where(inside[..., None], c, rgb)
        m |= inside
    return save(rel, rgb, m)


def candles(rel, tips):
    """Unlit candle cluster: a small flame on each wick (cx, top), wax tip warmed."""
    a = load(rel)
    H, W = a.shape[:2]
    rgb = np.zeros((H, W, 3), np.float32)
    m = np.zeros((H, W), bool)
    hot = np.array([255, 244, 200]) / 255
    mid = np.array([255, 196, 92]) / 255
    out = np.array([232, 122, 40]) / 255
    wax = np.array([214, 160, 100]) / 255

    def put(x, y, c):
        if 0 <= x < W and 0 <= y < H:
            rgb[y, x] = c
            m[y, x] = True
    for cx, top in tips:
        # flame stands above the wick: core, body, tip; where there's no room it overlaps the wax
        base = max(top - 1, 2)
        put(cx, base, hot)
        put(cx, base - 1, mid)
        put(cx, base - 2, out)
        put(cx - 1, base, out)
        put(cx + 1, base, out) if top >= 6 else None
        put(cx, base + 1, wax)
    return save(rel, rgb, m)


SODIUM = [(0.0, (90, 40, 10)), (0.35, (200, 96, 24)), (0.7, (255, 170, 70)), (0.9, (255, 226, 150)), (1.0, (255, 246, 214))]
FLESH = [(0.0, (110, 26, 40)), (0.45, (200, 70, 86)), (0.8, (240, 140, 150)), (1.0, (255, 214, 220))]


def main():
    made = []
    # --- level lamps -------------------------------------------------------
    # Workings: the dark sodium globe painted lit (hot spot upper left, the key light side).
    made.append(disk_glow("world/workings/decor/lamp_post.png", [(7.5, 15.5, 6.6, -1.0, -3.0)], SODIUM, texture=0.25))
    # Halcyon: the floodlight heads' pale faces.
    made.append(pick("world/town/props/floodlight.png",
                     lambda h, s, v: (v > 0.55) & (s < 0.75), box=(0, 0, 22, 14), gain=1.25))
    # Antechamber: candle cluster gets flames.
    made.append(candles("world/caves/props/candles.png",
                        [(18, 0), (9, 3), (26, 4), (3, 9), (31, 11), (9, 17), (22, 17)]))
    # Flesh: the orbs on the stalks lit from inside.
    made.append(disk_glow("world/flesh/props/orb_stalks.png",
                          [(18.5, 3.5, 3.4, -0.5, -0.8), (11.5, 13.5, 3.4, -0.8, -0.6), (27.5, 11.5, 2.8, -0.5, -0.5),
                           (23.5, 19.5, 2.6, -0.4, -0.5), (31.5, 25.5, 2.3, -0.3, -0.4), (23.0, 30.0, 2.0, 0, -0.3)],
                          FLESH, texture=0.3))
    # --- themes and archives -----------------------------------------------
    made.append(pick("world/town/props/burn_barrel.png",
                     lambda h, s, v: (v > 0.5) & ((h < 70) | (h > 340)) & (s > 0.25), box=(0, 0, 21, 16), frames=3, grow=1, holes=True))
    made.append(pick("world/town/props/lamp_post.png",
                     lambda h, s, v: (v > 0.6) & ((h < 60) | (h > 340)), box=(16, 0, 33, 25), gain=1.25))
    made.append(pick("world/labs/props/archive_desk.png",
                     lambda h, s, v: (h > 90) & (h < 170) & (s > 0.35) & (v > 0.3), gain=1.3))
    # --- lair lights whose source is visible -------------------------------
    made.append(pick("world/labs/props/cryo_pod_open.png",
                     lambda h, s, v: (h > 170) & (h < 230) & (s > 0.12) & (v > 0.4), box=(0, 0, 39, 15), gain=1.35))
    made.append(pick("world/labs/props/cryo_pod_broken.png",
                     lambda h, s, v: (h > 170) & (h < 230) & (s > 0.12) & (v > 0.4), box=(0, 0, 37, 15), gain=1.35))
    made.append(pick("world/caves/props/crystals.png",
                     lambda h, s, v: (h > 255) & (h < 320) & (v > 0.3) & (s > 0.12), gain=1.55))
    made.append(pick("world/labs/props/checkpoint_desk.png",
                     lambda h, s, v: (v > 0.22) & (s < 0.35) & (h > 60) & (h < 200), box=(8, 2, 32, 14), gain=1.6, lift=0.06))
    # Flesh lamp alternative used by L2 notes: the nerve cluster's pulsing nodes, all 8 frames.
    made.append(pick("world/flesh/props/nerve_cluster_pulse.png",
                     lambda h, s, v: (h > 260) & (h < 335) & (v > 0.45) & (s > 0.2), frames=8, gain=1.25))
    for dst, n in made:
        print(f"{n:4d} px  {os.path.relpath(dst, CONCEPTS)}")
    check(made)


def check(made):
    """Contact sheet: prop / glow alone / prop at shade 0.35 with glow on top, 4x, on dark grey."""
    S = 4
    tiles = []
    for dst, _ in made:
        rel = os.path.relpath(dst, OUT).replace("_glow.png", ".png")
        src = Image.open(os.path.join(GAME, rel)).convert("RGBA")
        g = Image.open(dst).convert("RGBA")
        bg = (24, 24, 24, 255)
        a = Image.new("RGBA", src.size, bg); a.alpha_composite(src)
        b = Image.new("RGBA", src.size, bg); b.alpha_composite(g)
        dark = np.asarray(src).astype(np.float32); dark[..., :3] *= 0.35
        c = Image.new("RGBA", src.size, bg); c.alpha_composite(Image.fromarray(dark.astype(np.uint8), "RGBA")); c.alpha_composite(g)
        row = [im.resize((im.width * S, im.height * S), Image.NEAREST) for im in (a, b, c)]
        tiles.append((os.path.basename(rel), row))
    W = max(sum(r.width + 8 for r in row) for _, row in tiles)
    H = sum(row[0].height + 16 for _, row in tiles)
    sheet = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(sheet)
    y = 0
    for name, row in tiles:
        d.text((2, y), name + "   (prop | glow | prop at shade 0.35 + glow)", fill=(255, 255, 0))
        x = 0
        for im in row:
            sheet.paste(im, (x, y + 14)); x += im.width + 8
        y += row[0].height + 16
    p = os.path.join(CONCEPTS, "out", "glow_check.png")
    sheet.save(p)
    print("check:", os.path.relpath(p, CONCEPTS))


if __name__ == "__main__":
    main()
