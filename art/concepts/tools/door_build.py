"""Doors and arches for every tier, built in code from the tier's own sheets (TIERS.md rule 4), on the stairs renderer.

Frame = a wall block's box: 64x88, anchor (32, 72) = the floor-diamond centre; tile [0,1]^2, screen X = 32(u-v),
Y = 16(u+v) - 39.19z, so frame pixel (x, y) = (X + 32, Y + 56). Light, SS 4, box filter, grade and binary alpha are
stairs_build's, fitted to the wall faces (L face 0.92, R face 0.55).
  L = a door in a wall running along x: the block's left face, the plane v = 1 (facing +v).
  R = a wall running along y: the right face, the plane u = 1. R is the L scene with u and v swapped.
Doors match the existing tile_project door kind: a panel in the face plane, 50 px tall, its opening black.
Arches are a whole wall block (56 px, the walls' cap) with a passage cut through along the corridor; the passage floor
is left transparent, so the floor and whatever stands beyond show through.

  python tools/door_build.py <tier> [--only NAME ...]     (tier: workings, labs, caves, flesh)
  python tools/door_build.py calib                        (plain block vs the game's wall tiles)
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stairs_build as sb  # noqa: E402
from stairs_build import (CONCEPTS, H_WALL, KV, TBONE, TFLOOR, TTISSUE, TWALL, VOID, Scene, TierTex, load_tex,  # noqa: E402
                          render, sd_rbox, sd_rrect2, shade_tier, smax, smin)

DOOR_H = 50 / KV                      # existing doors: 50 px panels
WALL_IMG = {"workings": "wall_panel", "labs": "wall_lab", "caves": "wall_cave", "flesh": "wall_flesh"}
SHEETS = os.path.join(CONCEPTS, "chatgpt", "sheets")
# Workings: the stairs used the raw sheets; the game's Workings walls are brighter than the sheet (tile_project --shade),
# so doors and arches, which stand in the wall line, take the walls' level (calib).
sb.TIERS.setdefault("workings", dict(wall="w_wall_panel", floor="w_floor_plate", top="w_floor_plate", shaft="w_wall_rock",
                                     wall_gain=1.0, floor_gain=1.0))
GAIN = {"workings": dict(wall=1.0, rock=1.25, floor=1.0), "labs": {}, "caves": {}, "flesh": {}}


def tex_for(tier):
    T = TierTex(tier)
    if tier == "workings":
        g = GAIN["workings"]
        T.wall = load_tex(os.path.join(SHEETS, "w_wall_panel.png")) * g["wall"]
        T.rock = load_tex(os.path.join(SHEETS, "w_wall_rock.png")) * g["rock"]
        T.floor = load_tex(os.path.join(SHEETS, "w_floor_plate.png")) * g["floor"]
        T.top = np.ones((4, 4, 3)) * sb.CAP           # the Workings walls' dark cap
    return T


# ---------------------------------------------------------------- scene helpers (L orientation)
def swap_uv(S):
    """The same scene for the R face: u and v swapped."""
    R = Scene()
    if hasattr(S, "hole"):
        R.hole = S.hole
    for g in S.groups:
        lo, hi = g.lo[[1, 0, 2]], g.hi[[1, 0, 2]]
        R.add(lo, hi, (lambda fn: (lambda P: fn(P[:, [1, 0, 2]])))(g.fn), g.mat)
    return R


def rect_hole(u0, u1, top, r=0.0):
    """2D (u, z) SDF of an opening from below the floor up to `top`."""
    return lambda P: sd_rrect2(P[:, 0], P[:, 2], u0, u1, -1.0, top, r)


def panel(S, hole, mat=TWALL, v0=0.9, v1=1.0, top=DOOR_H):
    """The door panel in the face plane with the opening cut out (reveals come for free)."""
    def f(P):
        p = sd_rbox(P, (0.5, (v0 + v1) / 2, top / 2), (0.5, (v1 - v0) / 2, top / 2), 0.003)
        return np.maximum(p, -hole(P))
    S.add((0, v0 - 0.01, 0), (1, v1 + 0.01, top), f, mat)


def void(S, u0, u1, top, v=0.88):
    S.add((u0, v - 0.02, -0.05), (u1, v, top), lambda P: sd_rbox(P, ((u0 + u1) / 2, v - 0.01, top / 2), ((u1 - u0) / 2, 0.01, top / 2 + 0.05), 0.0), VOID)


def box(S, c, h, mat, r=0.004):
    c, h = np.array(c, float), np.array(h, float)
    S.add(c - h - 0.01, c + h + 0.01, lambda P: sd_rbox(P, c, h, r), mat)


REVEAL = 0.16          # arches: depth of the opening's reveal that is drawn; past it the passage is see-through


def block(S, hole, mat=TWALL, extra=None):
    """A whole wall block with a passage cut through along v (arches). S.hole remembers the cut: past a short reveal the
    passage's own walls are left transparent, so the opening shows the floor and whatever stands beyond it, as an open
    door does (a one-tile-deep passage would otherwise show only its side wall at this camera)."""
    S.hole = hole
    def f(P):
        d = sd_rbox(P, (0.5, 0.5, H_WALL / 2), (0.5, 0.5, H_WALL / 2), 0.002)
        return np.maximum(d, -hole(P))
    S.add((0, 0, 0), (1, 1, H_WALL), f, mat)


def spiral2(a_, b_, c, R, pitch, w):
    """Distance to the tablets' spiral groove in a 2D plane (a_, b_), centred c, radius R."""
    da, db = a_ - c[0], b_ - c[1]
    rho, phi = np.hypot(da, db), np.arctan2(db, da)
    arm = np.abs(np.mod(rho - pitch / (2 * np.pi) * phi + pitch / 2, pitch) - pitch / 2)
    return np.maximum(arm - w / 2, rho - R)


# ---------------------------------------------------------------- Workings (new: shutter; arches frame, bore)
def wk_shutter(T, state):
    """A roll-up steel shutter in the panel wall: the plate ribbed across. Open: rolled up, its last ribs under the head."""
    S = Scene()
    u0, u1, top = 0.2, 0.8, 1.0
    panel(S, rect_hole(u0, u1, top))
    void(S, u0, u1, top)
    z0 = 0.0 if state == "closed" else top - 0.16
    def leaf(P, z0=z0):
        d = sd_rbox(P, ((u0 + u1) / 2, 0.93, (z0 + top) / 2), ((u1 - u0) / 2, 0.015, (top - z0) / 2), 0.002)
        return d - 0.009 * (0.5 + 0.5 * np.sin(P[:, 2] * 2 * np.pi / 0.075))
    S.add((u0, 0.9, z0 - 0.01), (u1, 0.96, top), leaf, TFLOOR)
    return S


def wk_arch_frame(T):
    """A squared opening through the panel wall, framed by two steel posts and a head beam of plate."""
    S = Scene()
    u0, u1, top = 0.2, 0.8, 1.02
    block(S, rect_hole(u0, u1, top))
    for a in (u0 - 0.03, u1 + 0.03):
        box(S, (a, 0.93, top / 2), (0.035, 0.07, top / 2), TFLOOR)
    box(S, (0.5, 0.93, top + 0.04), (u1 - 0.5 + 0.065, 0.07, 0.04), TFLOOR)
    return S


def wk_arch_bore(T):
    """A raw bore through the rock wall: the round-topped mouth of a drilled tunnel, no frame."""
    S = Scene()
    block(S, rect_hole(0.18, 0.82, 1.08, 0.3))
    return S


# ---------------------------------------------------------------- Labs (new: flush; arch frame)
def lb_flush(T, state):
    """Built to hide: the leaf is the wall panel itself, flush, only its seam showing. Open: slid away into the wall."""
    S = Scene()
    u0, u1, top = 0.22, 0.78, 1.02
    panel(S, rect_hole(u0, u1, top))
    void(S, u0, u1, top)
    if state == "closed":
        g = 0.016                                        # the seam: a hairline of black round the leaf
        box(S, (0.5, 0.95, (top - g) / 2), ((u1 - u0) / 2 - g, 0.05, (top - g) / 2), TWALL, 0.001)
    return S


def lb_arch_frame(T):
    """A squared institutional opening: the panel wall simply returns into the passage, its stripe running in."""
    S = Scene()
    block(S, rect_hole(0.22, 0.78, 1.02))
    return S


# ---------------------------------------------------------------- Antechamber: stone, wrong scale
CU0, CU1, CTOP = 0.3, 0.7, 1.2


def cv_frame(S):
    panel(S, rect_hole(CU0, CU1, CTOP))
    for a in (CU0 - 0.04, CU1 + 0.04):                   # carved stone jambs, planar, too tall for the opening's width
        box(S, (a, 0.955, CTOP / 2 + 0.02), (0.04, 0.05, CTOP / 2 + 0.02), TFLOOR, 0.003)
    void(S, CU0, CU1, CTOP)


def cv_slab(T, state, seal=False):
    """A single stone slab that rises out of the floor to close the slot (closed: a dark gap under the lintel shows it
    came up from below). Open: sunk, only its top at the threshold. seal: the tablet spiral cut large in its face."""
    S = Scene()
    cv_frame(S)
    zt = CTOP - 0.07 if state == "closed" else 0.05
    if seal and state == "closed":
        zt = CTOP
        def f(P):
            d = sd_rbox(P, (0.5, 0.95, zt / 2), ((CU1 - CU0) / 2, 0.03, zt / 2), 0.004)
            g = np.maximum(spiral2(P[:, 0], P[:, 2], (0.5, 0.66), 0.17, 0.085, 0.03), 0.965 - P[:, 1])
            return np.maximum(d, -g)
        S.add((CU0, 0.91, -0.01), (CU1, 0.99, zt + 0.01), f, TFLOOR)
    else:
        box(S, (0.5, 0.95, zt / 2), ((CU1 - CU0) / 2, 0.03, zt / 2), TFLOOR)
    return S


def cv_pivot(T, state):
    """A monolith pivoting on its centre line. Closed: proud of the wall, dark slits both sides where it turns.
    Open: turned edge-on in the middle of the slot, black either side of it."""
    S = Scene()
    cv_frame(S)
    w = (CU1 - CU0) / 2 - 0.03
    if state == "closed":
        box(S, (0.5, 0.985, CTOP / 2), (w, 0.03, CTOP / 2), TFLOOR)
    else:
        box(S, (0.5, 0.94, CTOP / 2), (0.03, w, CTOP / 2), TFLOOR)
    return S


def cv_arch_slot(T):
    """The slot through the wall, carried right up through its top: an opening taller than the wall can hold, lined
    with planar cut stone."""
    S = Scene()
    u0, u1 = 0.29, 0.71
    block(S, rect_hole(u0, u1, 9.0))
    for a in (u0 - 0.02, u1 + 0.02):                     # stone liners, their inner faces on the cut
        box(S, (a, 0.5, H_WALL / 2), (0.02, 0.5, H_WALL / 2), TFLOOR, 0.002)
    return S


def cv_arch_corbel(T):
    """A corbelled opening: the stone steps inward overhead in three giant courses, the stairs' steps turned upside down."""
    S = Scene()
    steps = ((0.2, 0.8, 0.72), (0.27, 0.73, 0.94), (0.34, 0.66, 1.16))
    hole = lambda P: np.minimum.reduce([sd_rrect2(P[:, 0], P[:, 2], a, b, -1.0, t, 0.0) for a, b, t in steps])
    block(S, hole)
    def face(P):                                         # a skin of carved stone round the stepped mouth
        d = sd_rbox(P, (0.5, 0.95, H_WALL / 2), (0.36, 0.06, H_WALL / 2), 0.003)
        d = np.maximum(d, P[:, 2] - 1.3)
        return np.maximum(d, -hole(P))
    S.add((0.13, 0.88, 0), (0.87, 1.01, 1.31), face, TFLOOR)
    return S


# ---------------------------------------------------------------- Dreaming Flesh: grown, fused in
FU0, FU1, FTOP, FR = 0.22, 0.78, 1.04, 0.2


def fl_hole2(P):
    return sd_rrect2(P[:, 0], P[:, 2], FU0, FU1, -1.0, FTOP, FR)


def fl_frame(S, lip=0.045):
    """Tissue wall panel with a rounded lip swelling round the opening (one smooth body)."""
    def f(P):
        p = sd_rbox(P, (0.5, 0.95, DOOR_H / 2), (0.5, 0.05, DOOR_H / 2), 0.003)
        h = fl_hole2(P)
        p = np.maximum(p, -h)
        rim = np.hypot(np.maximum(h, -0.2) + 0.0, P[:, 1] - 0.975) - lip
        rim = np.maximum(rim, -P[:, 2])
        return smin(p, rim, 0.03)
    S.add((0, 0.85, -0.01), (1, 1.04, DOOR_H), f, TTISSUE)
    void(S, FU0, FU1, FTOP)


def fl_membrane(T, state):
    """A membrane of tissue drawn taut across the opening, bellied slightly towards you. Open: drawn back into a thick lip."""
    S = Scene()
    fl_frame(S, 0.045 if state == "closed" else 0.075)
    if state == "closed":
        def f(P):
            uu = (P[:, 0] - 0.5) / ((FU1 - FU0) / 2)
            zz = np.clip(P[:, 2] / FTOP, 0, 1)
            belly = 0.035 * np.clip(1 - uu ** 2, 0, 1) * np.sin(np.pi * zz)
            d = np.abs(P[:, 1] - (0.94 + belly)) - 0.012
            return np.maximum(d, fl_hole2(P) + 0.01)
        S.add((FU0, 0.9, -0.01), (FU1, 1.0, FTOP), f, TTISSUE)
    return S


def fl_ribgate(T, state):
    """Bone ribs grown across the opening like bars, bowed towards you, rooted in the lip. Open: bowed apart into the
    jambs, the opening clear between them."""
    S = Scene()
    fl_frame(S)
    us = (0.33, 0.44, 0.56, 0.67) if state == "closed" else (0.255, 0.745)
    for u in us:
        def f(P, u=u):
            zz = np.clip(P[:, 2] / FTOP, 0, 1)
            bow = np.sin(np.pi * zz)
            out = 0.0 if state == "closed" else np.sign(u - 0.5) * 0.04 * bow
            du = P[:, 0] - (u + out)
            dv = P[:, 1] - (0.95 + 0.04 * bow)
            r = 0.03 * (1 - 0.3 * bow)
            return np.maximum(np.hypot(du, dv) - r, np.maximum(-P[:, 2], P[:, 2] - (FTOP - 0.05 - 0.12 * abs(u - 0.5))))
        S.add((u - 0.1, 0.88, -0.01), (u + 0.1, 1.04, FTOP), f, TBONE)
    return S


def fl_fused(T, state):
    """Sealed: the opening grown shut, the tissue swelling out of it, a bone plate fused in at its centre.
    Open (unlocked): torn back to a thick ragged lip."""
    S = Scene()
    if state == "open":
        fl_frame(S, 0.085)
        return S
    fl_frame(S)
    def f(P):
        uu = (P[:, 0] - 0.5) / ((FU1 - FU0) / 2)
        zz = np.clip(P[:, 2] / FTOP, 0, 1)
        swell = 0.05 * np.clip(1 - uu ** 2, 0, 1) * np.sin(np.pi * zz) ** 0.7
        d = P[:, 1] - (0.97 + swell)
        return np.maximum(np.maximum(d, 0.9 - P[:, 1]), fl_hole2(P))
    S.add((FU0, 0.88, -0.01), (FU1, 1.04, FTOP), f, TTISSUE)
    box(S, (0.5, 1.005, 0.56), (0.11, 0.025, 0.17), TBONE, 0.02)
    return S


def fl_arch_rib(T):
    """A rib arch: the passage through the tissue wall carried on bone ribs, one at each face and one between,
    fused into the wall."""
    S = Scene()
    hole = lambda P: sd_rrect2(P[:, 0], P[:, 2], 0.2, 0.8, -1.0, 1.1, 0.28)
    block(S, hole)
    for vc in (0.95, 0.52, 0.09):
        def f(P, vc=vc):
            h = hole(P)
            return np.maximum(np.hypot(h - 0.0, P[:, 1] - vc) - 0.05, -P[:, 2])
        S.add((0.1, vc - 0.07, -0.01), (0.9, vc + 0.07, 1.2), f, TBONE)
    return S


# ---------------------------------------------------------------- tiers
TIERS_D = {
    "workings": dict(doors={"shutter": wk_shutter}, arches={"frame": wk_arch_frame, "bore": wk_arch_bore},
                     keep_doors=["bulkhead"], locked="minegate"),
    "labs": dict(doors={"flush": lb_flush}, arches={"frame": lb_arch_frame}, keep_doors=["lab"], locked="security"),
    "caves": dict(doors={"slab": cv_slab, "pivot": cv_pivot, "seal": lambda T, s: cv_slab(T, s, seal=True)},
                  arches={"slot": cv_arch_slot, "corbel": cv_arch_corbel}, keep_doors=[], locked="seal"),
    "flesh": dict(doors={"membrane": fl_membrane, "ribgate": fl_ribgate, "fused": fl_fused},
                  arches={"rib": fl_arch_rib}, keep_doors=[], locked="fused"),
}
NOTES = {
    "workings": "shutter: a roll-up steel shutter (floor_plate, ribbed) in the panel wall, rolled up when open. "
                "arch frame: squared opening, two plate posts and a head beam. arch bore: a round-topped tunnel mouth through wall_rock.",
    "labs": "flush: the leaf is wall_lab itself, flush, only its seam showing (built to hide); slid away when open. "
            "arch frame: a squared opening, the panel and its stripe returning into the passage.",
    "caves": "slab: one stone slab risen out of the floor to close a narrow, too-tall slot (sunk when open). pivot: a "
             "monolith turning on its centre line (edge-on when open). seal (locked): the slab with the tablet spiral cut "
             "large in its face. arch slot: the slot carried up through the wall's top, lined with cut stone. arch corbel: "
             "the opening steps inward overhead in three giant courses.",
    "flesh": "membrane: tissue drawn taut across the opening, drawn back into a thick lip when open. ribgate: bone ribs "
             "grown across the opening, bowed apart when open. fused (locked): the opening grown shut round a bone plate, "
             "torn back when opened. arch rib: the passage carried on three bone ribs fused into the tissue wall.",
}


def render_frame(S, T, side="L"):
    hole = getattr(S, "hole", None)
    def fn(Q, n, mat, gi, ao, sh):
        col = shade_tier(T, Q, n, mat, gi, ao, sh, np.ones(len(Q)))
        a = np.ones(len(Q))
        if hole is not None:
            PL = Q if side == "L" else Q[:, [1, 0, 2]]
            cut = np.abs(hole(PL)) < 0.012                   # on the passage's own walls
            a[cut & (PL[:, 1] < 1 - REVEAL) & (mat != TBONE)] = 0.0
            dark = np.clip(0.55 + 0.45 * (PL[:, 1] - (1 - REVEAL)) / REVEAL, 0.55, 1)
            col[cut] *= dark[cut, None]
        return col, a
    return render(S, -32, 32, -56, 32, 1.75, -0.12, fn)


def save(rgb, al, path):
    Image.fromarray(np.dstack([(rgb * 255 + 0.5).astype(np.uint8), (al * 255).astype(np.uint8)]), "RGBA").save(path)


def build(tier, only=None):
    cfg = TIERS_D[tier]
    T = tex_for(tier)
    out = os.path.join(CONCEPTS, "world", tier)
    pj = os.path.join(out, "door.json")
    meta = json.load(open(pj)) if os.path.exists(pj) else {"files": {}, "w": 64, "h": 88, "anchor": [32, 72],
                                                             "note": "L = door in a wall running W->S (left face), R = S->E (right face)"}
    jobs = []
    for name, fn in cfg["doors"].items():
        for state in ("closed", "open"):
            jobs.append(("%s_%s" % (name, state), "door_%s_%s" % (name, state), (lambda fn=fn, state=state: fn(T, state))))
    for name, fn in cfg["arches"].items():
        jobs.append(("arch_" + name, "arch_" + name, (lambda fn=fn: fn(T))))
    for key, fname, mk in jobs:
        if only and not any(o in key for o in only):
            continue
        S = mk()
        for side, sc in (("L", S), ("R", swap_uv(S))):
            if tier == "workings" and key == "arch_bore":
                T.wall, keep = T.rock, T.wall
            rgb, al = render_frame(sc, T, side)
            if tier == "workings" and key == "arch_bore":
                T.wall = keep
            f = "%s_%s.png" % (fname, side)
            save(rgb, al, os.path.join(out, f))
            meta["files"]["%s_%s" % (key, side)] = f
            print(tier, key, side)
    meta["doors"] = cfg["keep_doors"] + [n for n in cfg["doors"] if n != cfg["locked"]]
    meta["locked"] = cfg["locked"]
    meta["arches"] = list(cfg["arches"])
    meta["_note_styles"] = NOTES[tier] + " Built in code: tools/door_build.py " + tier + "."
    json.dump(meta, open(pj, "w"), indent=1)


def calib():
    """Plain wall block through this renderer vs the game's wall tiles (face means, before C1)."""
    lum = lambda c: c @ np.array([0.299, 0.587, 0.114])
    for tier, img in WALL_IMG.items():
        T = tex_for(tier)
        S = Scene()
        block(S, lambda P: np.full(len(P), 1.0))
        rgb, al = render_frame(S, T)
        real = [np.asarray(Image.open(os.path.join(CONCEPTS, "world", tier, "%s_0%d.png" % (img, i))).convert("RGB")) / 255.0 for i in range(6)]
        rl = np.mean([lum(r[40:68, 6:26].reshape(-1, 3)).mean() for r in real])
        rr = np.mean([lum(r[40:68, 38:58].reshape(-1, 3)).mean() for r in real])
        ml, mr = lum(rgb[40:68, 6:26].reshape(-1, 3)).mean(), lum(rgb[40:68, 38:58].reshape(-1, 3)).mean()
        print(tier, "L real %.3f ours %.3f (x%.2f)   R real %.3f ours %.3f (x%.2f)" % (rl, ml, rl / ml, rr, mr, rr / mr))
        if tier == "workings":
            rk = [np.asarray(Image.open(os.path.join(CONCEPTS, "world", "workings", "wall_rock_low_0%d.png" % i)).convert("RGB")) / 255.0 for i in range(6)]
            T.wall = T.rock
            rgb, al = render_frame(S, T)
            print("  rock low-wall L real %.3f ours(bottom band) %.3f" % (np.mean([lum(r[60:70, 6:26].reshape(-1, 3)).mean() for r in rk]), lum(rgb[60:70, 6:26].reshape(-1, 3)).mean()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tier")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    if a.tier == "calib":
        return calib()
    build(a.tier, a.only)


if __name__ == "__main__":
    main()
