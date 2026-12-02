"""Seamless ChatGPT textures -> exact SUBSTRATA iso tiles (640x480 fidelity).

Geometry matches the engine (world/iso.gd, world/dungeon/wall_block.gd):
  floor tile = 64x32 diamond, anchor at its centre (32, 16)
  wall block = 64x88: left face W->S and right face S->E, 56 px tall, top diamond on top;
               anchor = the floor diamond centre under the block, (32, 72)

Usage (from art/concepts/tools):
  python tile_project.py floor TEXTURE.png OUT_PREFIX [--variants 8] [--seed 1] [--shade 1.0]
  python tile_project.py wall FACE.png OUT_PREFIX [--top TOP.png] [--variants 6] [--seed 1] [--shade 1.0]

Each variant is a different crop, rotation and flip of the tiled texture, so one good texture gives a set.
Everything is drawn at 4x, box-filtered to 1x, graded like the icons (post_v3 grade) and cut with binary alpha.
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

SS = 4
TW, TH = 64, 32
WALL_H = 56


def grade(rgb):
    lum = rgb.mean(-1, keepdims=True)
    rgb = lum + (rgb - lum) * 0.88
    rgb = np.clip((rgb - 0.015) / 0.95, 0, 1)
    return rgb ** 1.08


def load_tex(path):
    im = Image.open(path).convert("RGB")
    a = np.asarray(im).astype(np.float32) / 255
    return a


def sample(tex, u, v):
    """Bilinear sample with wrap-around (textures are seamless). u, v in texels."""
    h, w, _ = tex.shape
    u = np.mod(u, w); v = np.mod(v, h)
    x0 = np.floor(u).astype(int); y0 = np.floor(v).astype(int)
    fx = (u - x0)[..., None]; fy = (v - y0)[..., None]
    x1 = (x0 + 1) % w; y1 = (y0 + 1) % h
    x0 %= w; y0 %= h
    c00 = tex[y0, x0]; c10 = tex[y0, x1]; c01 = tex[y1, x0]; c11 = tex[y1, x1]
    return (c00 * (1 - fx) + c10 * fx) * (1 - fy) + (c01 * (1 - fx) + c11 * fx) * fy


def variant_tex(tex, rng):
    """Rotate/flip the texture for a variant (keeps it seamless)."""
    t = np.rot90(tex, int(rng.integers(0, 4)))
    if rng.integers(0, 2):
        t = t[:, ::-1]
    return np.ascontiguousarray(t)


def shrink(rgb4, mask4):
    """4x -> 1x box filter on colour weighted by coverage, binary alpha."""
    H, W = mask4.shape
    h, w = H // SS, W // SS
    m = mask4.reshape(h, SS, w, SS)
    cov = m.mean((1, 3))
    col = (rgb4 * mask4[..., None]).reshape(h, SS, w, SS, 3).sum((1, 3)) / np.maximum(m.sum((1, 3)), 1e-6)[..., None]
    return grade(np.clip(col, 0, 1)), cov >= 0.5


def to_png(rgb, alpha):
    a = (alpha * 255).astype(np.uint8)
    return Image.fromarray(np.dstack([(rgb * 255).astype(np.uint8), a]), "RGBA")


def floor_tile(tex, rng, shade=1.0, scale=1.0, snap=False, cell=None):
    """One 64x32 diamond. The texture square maps onto the diamond (u along N->E, v along N->W)."""
    t = tex if cell is not None else variant_tex(tex, rng)
    S = t.shape[0] * scale                       # texels per tile edge
    if cell is not None:   # continuous set: tile (i, j) continues its neighbours when placed at (x mod n, y mod n)
        ou, ov = S * cell[0], S * cell[1]
    elif snap:   # keep plate seams on the tile edges: offsets on whole tile steps only
        ou, ov = S * rng.integers(0, 4), S * rng.integers(0, 4)
    else:
        ou, ov = rng.uniform(0, t.shape[1]), rng.uniform(0, t.shape[0])
    W4, H4 = TW * SS, TH * SS
    Y, X = np.mgrid[0:H4, 0:W4].astype(np.float32) + 0.5
    dx = (X - W4 / 2) / (W4 / 2); dy = (Y - H4 / 2) / (H4 / 2)
    u = (dx + dy + 1) / 2; v = (dy - dx + 1) / 2
    rgb = sample(t, ou + u * S, ov + v * S) * shade
    # 1 px overdraw past the edge (at 1x) so neighbouring tiles never show a seam
    inside = (np.abs(dx) + np.abs(dy)) <= 1.0 + 1.5 / (TW / 2)
    return shrink(rgb, inside.astype(np.float32))


def wall_block(face, rng, top=None, shade=1.0, wall_h=None):
    """64x88 block: left face lit (key light upper left), right face darker, dark top cap."""
    t = np.ascontiguousarray(face[:, ::-1]) if rng.integers(0, 2) else face   # flip only, never rotate a wall face
    WH = wall_h or WALL_H                         # a low "cutaway" block (D1 wall transparency stand-in) uses 16
    lift = WALL_H - WH                            # everything sits lower by this much in the same 64x88 frame
    if wall_h:
        t = t[int(t.shape[0] * (1 - WH / WALL_H)):]   # keep the bottom of the face texture
    th, tw, _ = t.shape
    face_w = th * (35.8 / WALL_H)                 # world aspect of one tile face (edge length : wall height)
    W4, H4 = 64 * SS, 88 * SS
    Y, X = np.mgrid[0:H4, 0:W4].astype(np.float32) + 0.5
    x = X / SS; y = Y / SS
    out = np.zeros((H4, W4, 3), np.float32); mask = np.zeros((H4, W4), np.float32)
    off = rng.uniform(0, tw)
    # left face: x = 32u, y = 16 + 16u + 56v
    u = x / 32; v = (y - 16 - lift - 16 * u) / WH
    m = (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1)
    col = sample(t, off + u * face_w, v * t.shape[0])
    ao = 1 - 0.35 * np.clip((v - 0.86) / 0.14, 0, 1) - 0.2 * np.clip((u - 0.9) / 0.1, 0, 1)
    out[m] = (col * (0.92 * shade) * ao[..., None])[m]; mask[m] = 1
    # right face: x = 32 + 32u, y = 32 - 16u + 56v
    u = (x - 32) / 32; v = (y - 32 - lift + 16 * u) / WH
    m2 = (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1)
    col = sample(t, off + face_w + u * face_w, v * t.shape[0])
    ao = 1 - 0.35 * np.clip((v - 0.86) / 0.14, 0, 1) - 0.25 * np.clip((0.1 - u) / 0.1, 0, 1)
    out[m2] = (col * (0.55 * shade) * ao[..., None])[m2]; mask[m2] = 1
    # top cap: diamond centred at (32, 16)
    dx = (x - 32) / 32; dy = (y - 16 - lift) / 16
    mt = (np.abs(dx) + np.abs(dy)) <= 1.0
    if top is not None:
        uu = (dx + dy + 1) / 2; vv = (dy - dx + 1) / 2
        capc = sample(top, uu * top.shape[1], vv * top.shape[0]) * 0.32 * shade
    else:
        capc = np.zeros_like(out) + np.array([0.06, 0.05, 0.045])
    out[mt] = capc[mt]; mask[mt] = 1
    return shrink(out, mask)


def cut_objects(path):
    """Separate objects on black -> list of (rgb float, alpha float) crops, reading order."""
    from scipy import ndimage as ndi
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.float32) / 255
    fg = a.max(-1) > 0.05
    fg = ndi.binary_closing(ndi.binary_opening(fg, iterations=2), iterations=6)
    lab, n = ndi.label(fg)
    sizes = ndi.sum(fg, lab, range(1, n + 1))
    objs = ndi.find_objects(lab)
    keep = [i + 1 for i in range(n) if sizes[i] > sizes.max() * 0.08]
    items = sorted(keep, key=lambda i: ((objs[i - 1][0].start + objs[i - 1][0].stop) / 2 // (a.shape[0] / 6), objs[i - 1][1].start))
    out = []
    for i in items:
        sl = objs[i - 1]
        m = ndi.binary_fill_holes(lab[sl] == i).astype(np.float32)
        lum = a[sl].max(-1)
        soft = np.clip((lum - 0.03) / 0.12, 0, 1) * m       # ragged edges fade into the floor
        out.append((a[sl], soft))
    return out


def decal_tile(rgb, al, shade=1.0, fill=0.9):
    """Project a top-down decal onto the 64x32 diamond (square -> diamond like the floor), alpha kept."""
    h, w = al.shape
    S = max(h, w) / fill
    W4, H4 = TW * SS, TH * SS
    Y, X = np.mgrid[0:H4, 0:W4].astype(np.float32) + 0.5
    dx = (X - W4 / 2) / (W4 / 2); dy = (Y - H4 / 2) / (H4 / 2)
    u = (dx + dy + 1) / 2 * S - (S - w) / 2; v = (dy - dx + 1) / 2 * S - (S - h) / 2
    inside = (u >= 0) & (u < w - 1) & (v >= 0) & (v < h - 1)
    uu = np.clip(u, 0, w - 1.001); vv = np.clip(v, 0, h - 1.001)
    x0 = uu.astype(int); y0 = vv.astype(int); fx = (uu - x0)[..., None]; fy = (vv - y0)[..., None]
    def bil(img):
        img = img if img.ndim == 3 else img[..., None]
        c = (img[y0, x0] * (1 - fx) + img[y0, x0 + 1] * fx) * (1 - fy) + (img[y0 + 1, x0] * (1 - fx) + img[y0 + 1, x0 + 1] * fx) * fy
        return c
    col = bil(rgb) * shade; m = bil(al)[..., 0] * inside
    rgb1, a1 = shrink(col, m)
    return rgb1, a1


def wall_face_door(tex, side, shade=1.0, height=50):
    """A door (front elevation, square, frame included) on one wall face: side 'L' (W->S face) or 'R' (S->E)."""
    th, tw, _ = tex.shape
    W4, H4 = 64 * SS, 88 * SS
    Y, X = np.mgrid[0:H4, 0:W4].astype(np.float32) + 0.5
    x = X / SS; y = Y / SS
    out = np.zeros((H4, W4, 3), np.float32); mask = np.zeros((H4, W4), np.float32)
    base = 72 - 16   # the face's top edge sits WALL_H above the floor line; doors are shorter
    if side == "L":
        u = x / 32; v = (y - (72 - height) + 16 - 16 * u - 16) / height
        k = 0.92
    else:
        u = (x - 32) / 32; v = (y - (72 - height) - 16 + 16 * u) / height
        k = 0.62
    m = (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1)
    col = sample(tex, u * (tw - 1), v * (th - 1)) * k * shade
    out[m] = col[m]; mask[m] = 1
    return shrink(out, mask)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["floor", "wall", "decal", "door"])
    ap.add_argument("texture")
    ap.add_argument("out_prefix")
    ap.add_argument("--top")
    ap.add_argument("--variants", type=int, default=6)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--shade", type=float, default=1.0)
    ap.add_argument("--grid", type=int, default=0, help="floors: cut an N x N continuous set (scale = 1/N); place tile (x mod N, y mod N)")
    ap.add_argument("--snap", action="store_true", help="plate textures: offsets on whole tiles so seams follow tile edges")
    ap.add_argument("--scale", type=float, default=0.5, help="fraction of the texture that spans one floor tile edge")
    ap.add_argument("--wall-height", type=int, default=0, help="walls: face height (16 = cutaway); default 56")
    ap.add_argument("--names", help="decal/door: comma-separated names for the objects in reading order")
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    if a.kind in ("decal", "door"):
        objs = cut_objects(a.texture)
        names = a.names.split(",")
        if len(objs) != len(names):
            raise SystemExit(f"{len(objs)} objects found, {len(names)} names")
        os.makedirs(os.path.dirname(os.path.abspath(a.out_prefix)), exist_ok=True)
        meta = {"files": {}}
        for (rgb, al), nm in zip(objs, names):
            if a.kind == "decal":
                r1, a1 = decal_tile(rgb, al, a.shade)
                p = f"{a.out_prefix}_{nm}.png"
                Image.fromarray(np.dstack([(r1 * 255).astype(np.uint8), (a1 * 255).astype(np.uint8)]), "RGBA").save(p)
                meta["files"][nm] = os.path.basename(p); meta.update(w=TW, h=TH, anchor=[32, 16])
            else:
                for side in ("L", "R"):
                    r1, a1 = wall_face_door(rgb, side, a.shade)
                    p = f"{a.out_prefix}_{nm}_{side}.png"
                    to_png(r1, a1).save(p)
                    meta["files"][f"{nm}_{side}"] = os.path.basename(p)
                meta.update(w=64, h=88, anchor=[32, 72], note="L = door in a wall running W->S (left face), R = S->E (right face)")
        json.dump(meta, open(a.out_prefix + ".json", "w"), indent=1)
        print(a.kind, list(meta["files"]))
        return
    tex = load_tex(a.texture)
    os.makedirs(os.path.dirname(os.path.abspath(a.out_prefix)), exist_ok=True)
    files = []
    if a.kind == "floor" and a.grid:
        for j in range(a.grid):
            for i in range(a.grid):
                rgb, al = floor_tile(tex, rng, a.shade, 1.0 / a.grid, False, (i, j))
                p = f"{a.out_prefix}_g{i}{j}.png"
                to_png(rgb, al).save(p); files.append(os.path.basename(p))
        json.dump({"w": TW, "h": TH, "anchor": [32, 16], "grid": a.grid, "files": files,
                   "place": "tile file = _g{x mod grid}{y mod grid}"}, open(a.out_prefix + ".json", "w"), indent=1)
        print("floor grid", a.grid, "->", a.out_prefix)
        return
    for i in range(a.variants):
        if a.kind == "floor":
            rgb, al = floor_tile(tex, rng, a.shade, a.scale, a.snap)
            meta = {"w": TW, "h": TH, "anchor": [32, 16]}
        else:
            top = load_tex(a.top) if a.top else None
            rgb, al = wall_block(tex, rng, top, a.shade, a.wall_height or None)
            meta = {"w": 64, "h": 88, "anchor": [32, 72]}
        p = f"{a.out_prefix}_{i:02d}.png"
        to_png(rgb, al).save(p); files.append(os.path.basename(p))
    meta["files"] = files
    json.dump(meta, open(a.out_prefix + ".json", "w"), indent=1)
    print(a.kind, len(files), "->", a.out_prefix)


if __name__ == "__main__":
    main()
