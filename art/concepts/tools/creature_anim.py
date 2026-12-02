"""Whole-body creature animator for things the limb puppet cannot rig (quadrupeds, blobs, drones).

Input: a ChatGPT turnaround with five full-body views on black, left to right: front (S), front 3/4 (SW),
side facing left (W), back 3/4 (NW), back (N). Each view is cut, scaled to the figure height and animated with
whole-body moves: a trot (alternating shear of the leg band plus a bob), "hover" (drones), "glide" (robed casters drifting, hem sway), a lunge attack, a recoil, a collapse.
E-side views are mirrors, as in D1. Output matches puppet.py: <name>_<anim>.png (8 rows, D1 order) + <name>.json.

Usage: python creature_anim.py CONFIG.json
CONFIG: {"name", "turnaround", "out", "frame": [w, h], "anchor": [x, y], "height": px (tallest view),
         "legs": 0.45 (fraction of height that is the leg band), "anims": {...}, "brightness": 1.0}
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

SS = 4
VIEWS = ["S", "SW", "W", "NW", "N"]
DIRS = ["S", "SW", "W", "NW", "N", "NE", "E", "SE"]
MIRROR = {"NE": "NW", "E": "W", "SE": "SW"}
FWD = {"S": (0, 1), "SW": (-0.7, 0.5), "W": (-1, 0), "NW": (-0.7, -0.5), "N": (0, -1)}   # screen direction of travel


def grade(rgb):
    lum = rgb.mean(-1, keepdims=True)
    rgb = lum + (rgb - lum) * 0.88
    rgb = np.clip((rgb - 0.015) / 0.95, 0, 1)
    return rgb ** 1.08


def cut_views(path):
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.float32) / 255
    fg = ndi.binary_closing(ndi.binary_opening(a.max(-1) > 0.05, iterations=1), iterations=5)
    lab, n = ndi.label(fg)
    sizes = ndi.sum(fg, lab, range(1, n + 1))
    objs = ndi.find_objects(lab)
    big = sorted([i + 1 for i in range(n) if sizes[i] > sizes.max() * 0.15], key=lambda i: objs[i - 1][1].start)
    small = [i + 1 for i in range(n) if sizes[i] <= sizes.max() * 0.15 and sizes[i] > 20]
    for s in small:   # glowing lures, claws: give them to the nearest view
        cx = (objs[s - 1][1].start + objs[s - 1][1].stop) / 2
        b = min(big, key=lambda i: abs((objs[i - 1][1].start + objs[i - 1][1].stop) / 2 - cx))
        lab[lab == s] = b
    if len(big) != 5:
        raise SystemExit(f"{len(big)} views found, expected 5")
    out = {}
    for v, i in zip(VIEWS, big):
        m = lab == i
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        out[v] = np.dstack([a[y0:y1, x0:x1], m[y0:y1, x0:x1].astype(np.float32)])
    return out


def place(rgba, s, frame, anchor, P, legs, fwd):
    """Draw the view at scale s (px per source px) into a 4x canvas with the anim params P."""
    fw, fh = frame
    H, W = rgba.shape[:2]
    h4, w4 = max(1, int(H * s * SS * P["sy"])), max(1, int(W * s * SS))
    im = Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), "RGBA").resize((w4, h4), Image.LANCZOS)
    arr = np.asarray(im).astype(np.float32)
    if P["shear"]:   # trot: the two halves of the leg band swing opposite ways, more toward the feet
        band = int(h4 * (1 - legs))
        out = arr.copy()
        out[band:] = 0
        for y in range(band, h4):
            k = (y - band) / max(1, h4 - band)
            for half, sg in ((slice(0, w4 // 2), 1), (slice(w4 // 2, w4), -1)):
                dx = int(round(P["shear"] * sg * k * SS))
                seg = arr[y, half]
                xs = np.arange(half.start, half.stop) + dx
                ok = (xs >= 0) & (xs < w4)
                put = seg[ok]
                mix = put[:, 3:4] / 255
                out[y, xs[ok]] = put * mix + out[y, xs[ok]] * (1 - mix)
        arr = out
    im = Image.fromarray(arr.astype(np.uint8), "RGBA")
    if P["rot"]:
        im = im.rotate(P["rot"], resample=Image.BICUBIC, expand=True)
    canvas = Image.new("RGBA", (fw * SS, fh * SS), (0, 0, 0, 0))
    ox = anchor[0] * SS - im.size[0] / 2 + P["dx"] * fwd[0] * SS
    oy = anchor[1] * SS - im.size[1] + (P["dx"] * fwd[1] * 0.5 + P["dy"]) * SS
    canvas.alpha_composite(im, (int(ox), int(oy)))
    return canvas


def shrink(canvas, brightness):
    a = np.asarray(canvas).astype(np.float32) / 255
    al = a[..., 3]
    H4, W4 = al.shape
    h, w = H4 // SS, W4 // SS
    m = al.reshape(h, SS, w, SS)
    cov = m.mean((1, 3))
    col = (a[..., :3] * al[..., None]).reshape(h, SS, w, SS, 3).sum((1, 3)) / np.maximum(m.sum((1, 3)), 1e-6)[..., None]
    col = grade(np.clip(col * brightness, 0, 1))
    return Image.fromarray(np.dstack([(col * 255).astype(np.uint8), ((cov >= 0.5) * 255).astype(np.uint8)]), "RGBA")


def params(anim, f, n, style="trot"):
    p = 2 * math.pi * f / n
    t = f / max(1, n - 1)
    P = dict(shear=0.0, dx=0.0, dy=0.0, rot=0.0, sy=1.0)
    if style == "hover":                           # drones: float, bob, tip forward when moving, recoil when firing
        P["dy"] = -6 - 1.2 * math.sin(p)          # hovering above its tile
        if anim == "walk":
            P["rot"] = 0.0; P["dx"] = 0.6 * math.sin(p)
        elif anim == "attack":
            k = math.exp(-((t - 0.35) / 0.12) ** 2); P["dx"] = -2.0 * k
        elif anim == "hit":
            k = math.sin(math.pi * min(1.0, t * 1.3)); P["dx"] = -2.5 * k; P["dy"] -= 1.5 * k
        elif anim == "death":
            k = min(1.0, t * 1.15); P["dy"] = -6 * (1 - k ** 2); P["rot"] = 25 * k; P["sy"] = 1 - 0.25 * max(0.0, k - 0.8) * 5
        return P
    if style == "glide":                           # robed casters (D1 Counselor): drift just above the floor, hem sways
        P["dy"] = -2 - 1.0 * math.sin(p)
        if anim == "walk":
            P["shear"] = 1.2 * math.sin(p); P["dy"] = -2 - 0.6 * math.sin(2 * p)
        elif anim in ("attack", "cast"):
            k = math.exp(-((t - 0.45) / 0.18) ** 2); P["dy"] = -2 - 3 * k; P["sy"] = 1 + 0.05 * k; P["dx"] = 1.5 * k
        elif anim == "hit":
            k = math.sin(math.pi * min(1.0, t * 1.3)); P["dx"] = -2.5 * k
        elif anim == "death":
            k = min(1.0, t * 1.15); P["dy"] = -2 * (1 - k); P["sy"] = 1 - 0.6 * k ** 1.3; P["rot"] = 12 * k
        return P
    if anim == "idle":
        P["sy"] = 1 - 0.03 * (1 - math.cos(p)) / 2
    elif anim == "walk":
        P["shear"] = 2.2 * math.sin(p); P["dy"] = -0.8 * abs(math.cos(p))
    elif anim == "attack":
        k = math.sin(math.pi * min(1.0, t / 0.6)) if t < 0.6 else 0.0
        P["dx"] = 5 * k; P["sy"] = 1 - 0.08 * k; P["shear"] = -1.2 * k
    elif anim == "talk":                           # townsfolk: weight shift and a nod while speaking
        P["dx"] = 0.6 * math.sin(p); P["sy"] = 1 - 0.025 * (1 - math.cos(2 * p)) / 2; P["shear"] = -0.4 * math.sin(p)
    elif anim == "cast":                           # rear up and swell (a boss's special: hold, then release)
        k = math.sin(math.pi * t) ** 0.7
        P["sy"] = 1 + 0.07 * k; P["dy"] = -2 * k; P["shear"] = 0.6 * math.sin(6 * math.pi * t) * k
    elif anim == "hit":
        k = math.sin(math.pi * min(1.0, t * 1.3)); P["dx"] = -2.5 * k; P["sy"] = 1 - 0.05 * k
    elif anim == "death":
        k = min(1.0, t * 1.2)
        P["rot"] = 70 * k ** 1.5; P["sy"] = 1 - 0.35 * k; P["dy"] = 1.5 * k
    return P


def main():
    cfg = json.load(open(sys.argv[1]))
    base = os.path.dirname(os.path.abspath(sys.argv[1]))
    rel = lambda p: p if os.path.isabs(p) else os.path.normpath(os.path.join(base, p))
    views = cut_views(rel(cfg["turnaround"]))
    out = rel(cfg["out"]); os.makedirs(out, exist_ok=True)
    fw, fh = cfg["frame"]; anchor = cfg["anchor"]
    s = cfg["height"] / max(v.shape[0] for v in views.values())   # one scale for all views
    anims = cfg.get("anims", {"idle": 6, "walk": 8, "attack": 10, "hit": 4, "death": 10})
    meta = {"name": cfg["name"], "frame": [fw, fh], "anchor": anchor, "dirs": DIRS, "anims": {}}
    for anim, n in anims.items():
        sheet = Image.new("RGBA", (fw * n, fh * 8), (0, 0, 0, 0))
        for r, d in enumerate(DIRS):
            v = MIRROR.get(d, d)
            for f in range(n):
                P = params(anim, f, n, cfg.get("style", "trot"))
                an = (fw - anchor[0], anchor[1]) if d in MIRROR else anchor
                fr = shrink(place(views[v], s, (fw, fh), an, P, cfg.get("legs", 0.45), FWD[v]), cfg.get("brightness", 1.0))
                if d in MIRROR:
                    fr = fr.transpose(Image.FLIP_LEFT_RIGHT)
                sheet.alpha_composite(fr, (f * fw, r * fh))
        p = os.path.join(out, f"{cfg['name']}_{anim}.png")
        sheet.save(p)
        meta["anims"][anim] = {"file": os.path.basename(p), "frames": n}
    json.dump(meta, open(os.path.join(out, cfg["name"] + ".json"), "w"), indent=1)
    print("wrote", out)


if __name__ == "__main__":
    main()
