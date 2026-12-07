"""Warp a ChatGPT isometric sheet onto the exact game projection from hand-measured control points, then cut it like a prop.

ChatGPT sheets are not one consistent projection (pillars of different heights, wall tops at 0.41 / 0.5 / 0.6), so no
single affine fixes them. Instead every structural corner is measured on the sheet and given its true 3D position
(u along tile x, v along tile y, both in tiles from the footprint's back corner; h in 1x screen px above the floor).
Target = exact game projection  X = 32(u - v),  Y = 16(u + v) - h.  A thin-plate spline through the pairs maps
every output pixel back to the sheet (sampled at 4x, coverage >= 0.5 alpha, props.grade, light unsharp at 1x).

Control file (JSON): {"tiles": [A, B], "params": {name: value}, "points": [[sx, sy, u, v, h], ...],
"edges": [[sx0, sy0, sx1, sy1, [u, v, h], [u, v, h], n], ...],
"interior": {"poly": [[x, y], ...], "base": [ax, bx, ay, by], "step": 24, "margin": 15}}
"base": [ax, bx, cx, ay, by, cy] (X = ax x + bx y + cx, Y = ay x + by y + cy) with "grid": {"step", "exclude"},
"lines": [[x0, y0, x1, y1, slope, n]], "arcs": [[[x, y], ...]]  (lines keep their base-mapped midpoint and x-extent
but get an exact slope; arcs are fitted to an axis-aligned 2:1 ellipse = a circle in plan)
(edges: n evenly spaced interior points too; interior: a grid inside the sheet polygon, eroded by margin px, mapped
by X = ax*x + bx, Y = ay*y + by -- for regions ChatGPT drew consistently, e.g. a pit interior with its rails)
u, v, h may be numbers or expressions in the params (e.g. "2-p", "Hp").  The anchor is the footprint centre
(A/2, B/2, 0).  "clip": optional list of 3D polygons [[u, v, h], ...]; if present, alpha is limited to their union
(exact straight silhouette edges).

  python tools/stairs_sheet_warp.py SHEET CTRL.json NAME [--grid PNG]
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi
from scipy.interpolate import RBFInterpolator

HERE = os.path.dirname(os.path.abspath(__file__))
CONCEPTS = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import props  # noqa: E402
from stairs_sheet_cut import mask_of  # noqa: E402


def proj(u, v, h):
    return 32.0 * (u - v), 16.0 * (u + v) - h


def ev(x, P):
    return float(eval(x, {}, dict(P))) if isinstance(x, str) else float(x)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet")
    ap.add_argument("ctrl")
    ap.add_argument("name")
    ap.add_argument("--out", default=os.path.join(CONCEPTS, "world", "workings", "stairs"))
    ap.add_argument("--note", default="")
    ap.add_argument("--thr", type=float, default=0.05)
    ap.add_argument("--sharpen", type=int, default=50, help="unsharp percent at 1x (0 = off)")
    ap.add_argument("--debug", default="", help="write the sheet with control points marked")
    a = ap.parse_args()
    C = json.load(open(a.ctrl))
    P = C.get("params", {})
    ta, tb = C["tiles"]
    rgb = np.asarray(Image.open(a.sheet).convert("RGB"), np.float32) / 255
    src, dst = [], []
    for row in C["points"]:
        sx, sy = float(row[0]), float(row[1])
        u, v, h = (ev(t, P) for t in row[2:5])
        src.append((sx, sy))
        dst.append(proj(u, v, h))
    for e in C.get("edges", []):                     # straight sheet edge -> straight 3D edge, n interior points
        (x0, y0, x1, y1), A, B, n = e[0:4], e[4], e[5], e[6]
        A = [ev(t, P) for t in A]
        B = [ev(t, P) for t in B]
        for k in range(n + 2):
            f = k / (n + 1)
            src.append((x0 + f * (x1 - x0), y0 + f * (y1 - y0)))
            dst.append(proj(*(A[i] + f * (B[i] - A[i]) for i in range(3))))
    if C.get("base"):                               # global affine for regions ChatGPT drew consistently
        a6 = C["base"]
        base = lambda x, y: (a6[0] * x + a6[1] * y + a6[2], a6[3] * x + a6[4] * y + a6[5])
        for x0, y0, x1, y1, slope, n in C.get("lines", []):   # straight sheet edge -> exact slope, same midpoint / x-extent
            (X0, Y0), (X1, Y1) = base(x0, y0), base(x1, y1)
            Xm, Ym, hw = (X0 + X1) / 2, (Y0 + Y1) / 2, (X1 - X0) / 2
            for k in range(n + 2):
                f = k / (n + 1)
                src.append((x0 + f * (x1 - x0), y0 + f * (y1 - y0)))
                dst.append((Xm + (2 * f - 1) * hw, Ym + (2 * f - 1) * hw * slope))
        arcs = C.get("arcs", [])
        if arcs:                                     # curved step edges -> concentric plan circles (2:1 screen ellipses)
            from scipy.optimize import least_squares
            P_ = [np.array([base(x, y) for x, y in arc]) for arc in arcs]
            def resid(q):
                return np.concatenate([np.hypot((p_[:, 0] - q[0]) / q[2 + 2 * i], 2 * (p_[:, 1] - q[1 + 2 * i]) / q[2 + 2 * i]) - 1
                                       for i, p_ in enumerate(P_)])
            q0 = [np.mean([p_[:, 0].mean() for p_ in P_])]
            for p_ in P_:
                w0 = p_[:, 0].max() - p_[:, 0].min()
                q0 += [p_[:, 1].max() - w0 / 2, w0]
            q = least_squares(resid, q0).x
            for i, (arc, p_) in enumerate(zip(arcs, P_)):
                Xc, Yc, A_ = q[0], q[1 + 2 * i], q[2 + 2 * i]
                mv = 0
                for (x, y), (X, Y) in zip(arc, p_):
                    dx, dy = (X - Xc) / A_, 2 * (Y - Yc) / A_
                    r = np.hypot(dx, dy)
                    src.append((x, y))
                    dst.append((Xc + A_ * dx / r, Yc + A_ * dy / r / 2))
                    mv = max(mv, np.hypot(*(np.array(dst[-1]) - (X, Y))))
                print(f"arc {i}: centre ({Xc:.1f}, {Yc:.1f}) half-width {A_:.1f} (plan radius {A_ / 45.25:.2f} tiles); moved up to {mv:.1f} px")
        if C.get("grid"):
            G = C["grid"]
            st = int(G.get("step", 24))
            ex = Image.new("L", (rgb.shape[1], rgb.shape[0]), 0)
            for pg in G.get("exclude", []):
                ImageDraw.Draw(ex).polygon([tuple(q) for q in pg], fill=255)
            ex = np.asarray(ex) > 0
            mk = ndi.binary_dilation(mask_of(rgb, a.thr), iterations=st)
            pinned = np.array(src) if src else np.zeros((1, 2)) - 1e9
            for yy in range(st // 2, rgb.shape[0], st):
                for xx in range(st // 2, rgb.shape[1], st):
                    if mk[yy, xx] and not ex[yy, xx] and np.min(np.hypot(*(pinned - (xx, yy)).T)) > st * 0.9:
                        src.append((xx, yy))
                        dst.append(base(xx, yy))
    if C.get("interior"):                            # fill a sheet polygon with points that follow a plain axis scale
        I = C["interior"]
        ax_, bx_, ay_, by_ = I["base"]
        poly = Image.new("L", (4000, 4000), 0)
        ImageDraw.Draw(poly).polygon([tuple(q) for q in I["poly"]], fill=255)
        pm = ndi.binary_erosion(np.asarray(poly) > 0, iterations=int(I.get("margin", 15)))
        st = int(I.get("step", 24))
        pinned = np.array(src)
        for yy in range(0, 4000, st):
            for xx in range(0, 4000, st):
                if pm[yy, xx] and np.min(np.hypot(*(pinned - (xx, yy)).T)) > st * 0.9:
                    src.append((xx, yy))
                    dst.append((ax_ * xx + bx_, ay_ * yy + by_))
    src, dst = np.array(src), np.array(dst)
    m = mask_of(rgb, a.thr)
    # output -> sheet map
    f = RBFInterpolator(dst, src, kernel="thin_plate_spline", smoothing=0.0)
    # canvas: map the sheet mask's bbox through the forward spline to size it
    g = RBFInterpolator(src, dst, kernel="thin_plate_spline", smoothing=0.0)
    ys, xs = np.nonzero(m[::8, ::8])
    fw = g(np.c_[xs * 8, ys * 8])
    ox, oy = np.floor(fw[:, 0].min()) - 3, np.floor(fw[:, 1].min()) - 3
    w1, h1 = int(np.ceil(fw[:, 0].max() - ox)) + 6, int(np.ceil(fw[:, 1].max() - oy)) + 6
    S = 4
    gy, gx = np.mgrid[0:h1 * S, 0:w1 * S].astype(np.float64)
    X = (gx + 0.5) / S + ox
    Y = (gy + 0.5) / S + oy
    sxy = f(np.c_[X.ravel(), Y.ravel()])
    coords = [sxy[:, 1].reshape(X.shape) - 0.5, sxy[:, 0].reshape(X.shape) - 0.5]
    col = np.stack([ndi.map_coordinates(rgb[..., k] * m, coords, order=1, mode="constant") for k in range(3)], -1)
    cov = ndi.map_coordinates(m.astype(np.float32), coords, order=1, mode="constant")
    if C.get("clip"):
        poly = Image.new("L", (w1 * S, h1 * S), 0)
        d = ImageDraw.Draw(poly)
        for pg in C["clip"]:
            pts = [proj(*(ev(t, P) for t in q)) for q in pg]
            d.polygon([((x - ox) * S, (y - oy) * S) for x, y in pts], fill=255)
        cov = cov * (np.asarray(poly, np.float32) / 255)
    k4 = cov.reshape(h1, S, w1, S)
    c1 = (col * cov[..., None]).reshape(h1, S, w1, S, 3).sum((1, 3)) / np.maximum(k4.sum((1, 3)), 1e-6)[..., None]
    a1 = k4.mean((1, 3)) >= 0.5
    c1 = np.clip(c1, 0, 1)
    if a.sharpen:
        # unsharp inside the sprite only (edge-extend colour first so the black outside does not halo)
        idx = ndi.distance_transform_edt(~a1, return_distances=False, return_indices=True)
        ext = c1[idx[0], idx[1]]
        im = Image.fromarray((ext * 255 + 0.5).astype(np.uint8))
        im = im.filter(ImageFilter.UnsharpMask(radius=1.0, percent=a.sharpen, threshold=0))
        c1 = np.asarray(im, np.float32) / 255
    c1 = props.grade(c1)
    img = np.dstack([(c1 * 255 + 0.5).astype(np.uint8), (a1 * 255).astype(np.uint8)])
    ys2, xs2 = np.nonzero(a1)
    x0, x1, y0, y1 = xs2.min(), xs2.max() + 1, ys2.min(), ys2.max() + 1
    out = Image.fromarray(img[y0:y1, x0:x1], "RGBA")
    cx, cy = proj(ta / 2, tb / 2, 0)
    anchor = [int(round(cx - ox - x0)), int(round(cy - oy - y0))]
    os.makedirs(a.out, exist_ok=True)
    out.save(os.path.join(a.out, a.name + ".png"))
    pj = os.path.join(a.out, "props.json")
    meta = json.load(open(pj)) if os.path.exists(pj) else {}
    ent = {"file": a.name + ".png", "size": list(out.size), "anchor": anchor, "tiles": [ta, tb]}
    if a.note:
        ent["_note"] = a.note
    meta[a.name] = ent
    json.dump(meta, open(pj, "w"), indent=1)
    res = np.abs(g(src) - dst).max()
    print(f"{a.name}: size {out.size} anchor {anchor} footprint {ta}x{tb}; {len(src)} control points (fit {res:.2e})")
    if a.debug:
        dbg = Image.open(a.sheet).convert("RGB")
        d = ImageDraw.Draw(dbg)
        for i, (x, y) in enumerate(src):
            d.ellipse([x - 5, y - 5, x + 5, y + 5], outline=(0, 255, 0), width=2)
            d.text((x + 6, y - 6), str(i), fill=(0, 255, 0))
        dbg.save(a.debug)


if __name__ == "__main__":
    main()
