"""SUBSTRATA v2 item icons: D2-fidelity pre-render look, grim cosmic horror.

Ordered by quality level: colony gear -> Halcyon -> era-collected antiques ->
alien / grown. Run: python sprites_v2.py  (writes ../out/v2/*.png)
"""
import math
import os
import sys
import numpy as np
from render25d import Scene, local, CELL

OUT = os.path.join(os.path.dirname(__file__), "..", "out", "v2")


def diag(w=58, h=87):
    """2x3 diagonal frame: a=0 at the lower-left hilt, ~86 px toward upper right."""
    return local((8, h - 8), (w - 15, -(h - 15)), 1.0)


def vert(w=29, h=87):
    return local((w / 2, h - 3), (0, -1), 1.0)


# ===================================================== colony (qlvl 1-4) ==
def machete():  # qlvl 1, 1x3
    S = Scene(29, 87, seed=101); T = vert()
    S.tube(T(0), T(19), 2.6, 2.8, "wood")
    for a in (3.5, 9.5, 15.5):
        S.blob(*T(a, 0), 0.9, 0.9, 0.8, "steel", z=2.4)            # rivets
    S.path([T(1, -2.8), T(6, 3), T(11, -3), T(16, 3), T(19, -2.5)], 0.6, "canvas", z=1.6)  # frayed cord wrap
    S.tube(T(19.5, -4), T(19.5, 4), 1.1, mat="iron", z=0.5)
    S.slab([T(20, -3.2), T(20, 3.2), T(62, 5.4), T(74, 4), T(81, -0.5), T(72, -3.6)], "steel", z=0.5, thick=1.4, bevel=1.6)
    S.groove(T(22, -1.6), T(70, -2.2), 0.5, 0.5)
    for a, d in ((34, 1.0), (47, 0.8), (58, 1.3), (66, 0.7)):       # nicks in the edge
        S.cut(*T(a, 5.2 + (a - 20) * 0.02), d)
    S.rust(0.55, seed=3); S.scratches(["steel"], 25, 4)
    S.blood([(T(56, 3)[0], T(56, 3)[1], 2.2), (T(40, 2)[0], T(40, 2)[1], 1.4)], drip=True, seed=8)
    S.grime(0.7)
    return S.render()


def fire_axe():  # qlvl 4, 2x3
    S = Scene(58, 87, seed=102); T = diag()
    S.tube(T(0), T(80), 2.2, 2.0, "paint")
    S.tube(T(0), T(22), 2.6, mat="rubber", ribs=(1.6, 0.25))
    S.path([T(34, -2.4), T(36, 2.4), T(38, -2.4), T(40, 2.4), T(42, -2.4)], 0.55, "steel", z=1.4)  # wire splint
    S.groove(T(30, -0.5), T(44, 0.8), 0.4, 0.8)                     # split haft
    h = 70
    S.slab([T(h - 6, -1), T(h + 6, -1), T(h + 12, -15.5), T(h + 1, -18), T(h - 11, -15.5)], "paint", z=1, thick=2.2, bevel=2.5)
    S.slab([T(h + 10, -12), T(h + 12, -15.5), T(h + 1, -18), T(h - 11, -15.5), T(h - 9.5, -12)], "steel", z=1, thick=1.6, bevel=2.4, ridge=True)
    S.slab([T(h - 4, 1), T(h + 4, 1), T(h + 1, 13)], "iron", z=1, thick=2, bevel=2.5, ridge=True)
    S.tube(T(h - 6), T(h + 6), 3.0, mat="iron", z=0.5)
    S.cut(*T(h + 4, -18.2), 1.3); S.cut(*T(h - 6, -16.5), 0.9)
    S.chips("paint", "iron", 0.55, seed=5)
    S.rust(0.5, seed=6); S.scratches(["steel", "iron"], 30, 9)
    S.blood([(*T(h + 1, -14), 3.0), (*T(h - 3, -4), 1.6), (*T(58, 0), 1.2)], drip=True, seed=12)
    S.grime(0.8)
    return S.render()


def hard_hat():  # qlvl 1, 2x2
    S = Scene(58, 58, seed=103)
    S.blob(29, 34, 20, 17, 13, "paint")
    S.cut_poly([(0, 38), (58, 38), (58, 58), (0, 58)])
    S.slab([(4, 36), (54, 36), (56, 42), (2, 42)], "paint", z=0, thick=2.0, bevel=1.5)
    S.tube((29, 17), (29, 37), 2.0, mat="paint", z=10)               # crown rib
    S.path([(9, 41), (14, 48), (29, 51), (44, 48), (49, 41)], 1.2, "leather", ribs=(2.0, 0.2))  # sagging chin strap
    S.blob(29, 33, 5.5, 4.5, 3.5, "iron", z=11)                       # lamp housing
    S.blob(29, 33, 3.5, 3, 2.2, "glass", z=13)
    S.crack((28, 32), 4, 0.6, 3, 0.8); S.crack((30, 33), 3, 2.6, 4, 0.8)
    S.crack((16, 26), 9, 0.4, 11, 0.9)                                # split shell
    S.dent(40, 25, 4.5, 1.4)                                           # dent
    S.chips("paint", "composite", 0.25, seed=7)
    S.blood([(42, 30, 2.5), (14, 34, 1.5)], drip=True, seed=13)
    S.grime(0.9)
    return S.render()


# ==================================================== Halcyon (qlvl 5-9) ==
def autopsy_saw():  # qlvl 6, 2x3 (hewer). Fix: big, unmistakable toothed disc
    S = Scene(58, 87, seed=104); T = diag()
    S.tube(T(0), T(46), 2.3, 2.6, "polymer")
    S.tube(T(0), T(16), 2.8, mat="composite", ribs=(1.8, 0.2))
    S.tube(T(44), T(58), 4.4, 4.0, "polymer")                         # motor housing
    S.tube(T(50), T(51), 4.6, mat="composite")
    c = T(66, -2); R = 14
    S.blob(c[0], c[1], R, R, 1.2, "steel", z=1.5)                     # disc
    for i in range(22):                                               # teeth: cut gullets around the rim
        a = i * 2 * math.pi / 22
        S.cut(c[0] + math.cos(a) * (R + 0.2), c[1] + math.sin(a) * (R + 0.2), 1.25)
    S.blob(c[0], c[1], 3.2, 3.2, 1.5, "composite", z=2.5)             # arbor
    S.slab([T(54, 2), T(64, 5), T(74, 6), T(80, 4), T(72, 0), T(60, -1)], "polymer", z=3.5, thick=1.4, bevel=1.2)  # blade guard
    S.blob(*T(57, 3.8), 0.9, 0.9, 0.6, "glow_cyan", z=5)
    S.path([T(2, 2), T(-1, 8), T(4, 12), T(10, 11)], 0.9, "rubber")   # cut power cord
    S.growth(c[0] - 6, c[1] - 6, 3.0, 9, 21, (0.7, 1.6), "flesh")     # tissue caught in the teeth
    S.growth(c[0] + 9, c[1] - 7, 1.8, 5, 22, (0.6, 1.2), "sinew")
    S.crack(T(30, 0), 8, -0.8, 31, 0.6)
    S.blood([(c[0] - 4, c[1] - 4, 4), (c[0] + 6, c[1] + 6, 3), (*T(52, 0), 2)], wet=False, drip=True, seed=14)
    S.scratches(["steel"], 30, 15); S.grime(1.0)
    return S.render()


def cautery_blade():  # qlvl 8, 2x3
    S = Scene(58, 87, seed=105); T = diag()
    S.tube(T(-2), T(0.5), 3.0, mat="polymer")
    S.tube(T(0), T(17), 2.5, mat="composite", ribs=(2.2, 0.25))
    S.tube(T(17.5, -6.5), T(17.5, 6.5), 2.0, mat="polymer")
    S.slab([T(19, -4), T(19, 4), T(74, 2.6), T(83, 0), T(74, -3)], "steel", z=0.5, thick=1.6, bevel=1.8)
    S.slab([T(20, 2.2), T(20, 4), T(74, 2.6), T(81, 0.4), T(74, 1.4)], "composite", z=1.2, thick=0.6, bevel=0.6)  # emitter rail
    for a0, a1 in ((22, 34), (40, 46), (60, 70)):                      # only some segments still lit
        S.tube(T(a0, 3), T(a1, 2.4 - (a1 - 20) * 0.01), 0.5, mat="glow_cyan", z=1.8)
    S.groove(T(22, -1), T(66, -1.2), 0.45, 0.5)
    S.crack(T(17.5, -4), 5, 1.7, 41, 0.6)
    S.growth(*T(70, 3), 1.6, 6, 42, (0.5, 1.1), "flesh")               # charred tissue near the edge
    S.rust(0.25, mats=("steel",), seed=43)
    S.blood([(*T(68, 2), 2.0), (*T(5, 2), 1.5)], seed=44)
    S.scratches(["polymer", "steel"], 30, 45); S.grime(0.9)
    return S.render()


def lodestone_rifle():  # qlvl 11, 2x3 (driver). Fix: one clean stock, two stone tusks
    S = Scene(58, 87, seed=106); T = diag()
    S.slab([T(0, -3), T(18, -3.5), T(22, 3.5), T(4, 6)], "darkwood", z=0, thick=2.2, bevel=1.6)
    S.slab([T(18, -4), T(38, -4), T(38, 4), T(21, 4)], "iron", z=0.4, thick=2.4, bevel=1.4)
    S.tube(T(26, 4), T(24, 11), 1.8, mat="darkwood")
    S.path([T(36, -2.5), T(52, -6.5), T(70, -6), T(85, -2.5)], 2.8, "stone", r_end=1.0)     # upper tusk
    S.path([T(36, 2.5), T(52, 6.5), T(70, 6), T(84, 2.5)], 2.8, "stone", r_end=1.0)         # lower tusk
    rng = np.random.default_rng(3)
    pts = [T(44 + i * 4, rng.uniform(-2.0, 2.0)) for i in range(10)]
    S.path(pts, 0.45, "glow_green", z=3)                                                   # arc
    S.tube(T(33), T(38), 4.6, mat="stone", ribs=(1.6, 0.25))                              # stone clamp
    S.growth(*T(28, -1), 2.5, 10, 7, (0.8, 1.6), "stone")                                   # crust spreading back
    S.blob(*T(35, 0), 1.4, 1.4, 1.2, "glow_green", z=4)
    S.rust(0.55, seed=8); S.grime(0.9); S.scratches(["iron"], 20, 9)
    return S.render()


# ============================================ era-collected (qlvl 7-23) ===
def drowned_greatsword():  # qlvl 14, 2x3, 2H
    S = Scene(58, 87, seed=107); T = diag()
    S.blob(*T(-1), 3.4, 3.4, 2.5, "iron")                               # wheel pommel
    S.tube(T(0), T(17), 2.4, mat="leather", ribs=(1.5, 0.3))
    S.tube(T(18, -9), T(18, 9), 1.5, mat="iron", z=0.5)                 # crossguard
    S.slab([T(19, -3.6), T(19, 3.6), T(80, 1.2), T(85, 0), T(80, -1.2)], "steel", z=0.5, thick=1.6, bevel=3.0, ridge=True)
    for a, b, r in ((24, -3.8, 1.0), (52, 2.2, 1.4), (70, -1.5, 0.9)):   # corroded bites out of the edges
        S.cut(*T(a, b), r)
    S.barnacles(*T(20, -3), 3.5, 16, 51, (1.3, 2.6))
    S.barnacles(*T(46, 1), 2.0, 6, 52, (0.7, 1.4))
    S.path([T(18, -8), T(24, -12), T(32, -10), T(36, -13), T(44, -11)], 1.0, "kelp", z=1)      # weed trailing off the guard
    S.path([T(18, 7), T(20, 13), T(16, 18), T(18, 24)], 0.9, "kelp", z=1)
    S.rust(0.65, seed=53, scale=3.0); S.grime(1.0); S.scratches(["steel"], 15, 54)
    return S.render()


def ceremonial_labrys():  # qlvl 12, 2x3, 2H
    S = Scene(58, 87, seed=108); T = diag()
    S.tube(T(0), T(78), 1.8, 1.9, "darkwood")
    S.tube(T(2), T(14), 2.2, mat="leather", ribs=(1.4, 0.2))
    h = 66
    # two crescents; the far one has grown too large and ribbed (wrongness)
    S.slab([T(h - 4, -1), T(h + 4, -1), T(h + 13, -10), T(h + 10, -15), T(h, -13), T(h - 10, -15), T(h - 13, -10)], "bronze", z=0.8, thick=1.8, bevel=3, ridge=True)
    S.slab([T(h - 4, 1), T(h + 4, 1), T(h + 17, 12), T(h + 13, 20), T(h, 17), T(h - 13, 20), T(h - 17, 12)], "bronze", z=0.8, thick=1.8, bevel=3.5, ridge=True)
    for k in range(5):
        S.groove(T(h - 8 + k * 4, 4), T(h - 10 + k * 5, 17), 0.5, 0.7)    # bony ridges on the big blade
    S.tube(T(h - 7), T(h + 7), 3.4, mat="bronze", z=1.0, ribs=(1.6, 0.3))
    S.path([T(h - 6, 0), T(h - 12, -4), T(h - 20, -2), T(h - 26, -5)], 0.8, "hair")       # tied hank of hair
    S.path([T(h - 6, 1), T(h - 14, 3), T(h - 22, 1)], 0.7, "hair")
    S.verdigris(0.3, seed=61); S.grime(0.9)
    S.blood([(*T(h + 8, 15), 2.5)], seed=62)
    return S.render()


def wheellock_arquebus():  # qlvl 15, 2x3, 2H
    S = Scene(58, 87, seed=109); T = diag()
    S.slab([T(0, -3), T(14, -2.5), T(30, -2), T(48, -1.8), T(48, 2.5), T(30, 3), T(16, 5), T(2, 7)], "darkwood", z=0, thick=2.6, bevel=1.8)
    S.tube(T(36, -0.5), T(86, -0.5), 1.6, 1.4, "iron", z=1.5)            # barrel
    S.tube(T(84.5, -0.5), T(86, -0.5), 2.1, mat="iron", z=1.5)
    for a in (44, 58, 72):
        S.tube(T(a, -0.5), T(a + 1, -0.5), 2.0, mat="brass", z=1.5)      # barrel bands
    S.blob(*T(30, 2), 4.2, 4.2, 1.6, "brass", z=2.5)                     # wheel lock
    S.blob(*T(30, 2), 1.4, 1.4, 1.0, "iron", z=4)
    S.tube(T(24, 4), T(26, 10), 1.0, mat="iron")                          # trigger
    # tissue erupting through the lock plate and threading along the barrel
    S.growth(*T(28, 0), 3.2, 22, 71, (1.1, 2.4), "flesh")
    S.path([T(32, -1.5), T(40, -2.6), T(50, -1.8), T(60, -2.6), T(68, -2)], 0.55, "sinew", z=2.5)
    S.growth(*T(40, -2.2), 1.0, 4, 72, (0.5, 1.0), "flesh")
    S.rust(0.55, seed=73); S.verdigris(0.4, seed=74); S.grime(1.0)
    return S.render()


def censer_flail():  # qlvl 7, 2x3 (breaker)
    S = Scene(58, 87, seed=113); T = diag()
    S.tube(T(0), T(30), 2.0, mat="darkwood")
    S.tube(T(0), T(10), 2.4, mat="leather", ribs=(1.4, 0.25))
    S.tube(T(30), T(32), 2.6, mat="brass")
    pts = [T(32), T(38, 2), T(44, 5), T(50, 6), T(56, 5.5)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):                        # chain links
        for k in range(3):
            t = k / 3
            S.blob(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, 1.6, 1.2, 1.2, "iron", z=0.5)
    c = T(66, 6)
    S.blob(c[0], c[1], 9, 10, 7, "brass")                                # censer bowl
    for k in range(-2, 3):
        S.groove((c[0] + k * 3.5 - 1, c[1] - 8), (c[0] + k * 3.5, c[1] + 8), 0.55, 1.4)  # pierced slots
    S.blob(c[0], c[1] - 8.5, 4, 2.2, 2, "brass", z=3)
    for k in (-1, 1):
        S.blob(c[0] + k * 3.5 - 0.5, c[1] + 1, 0.6, 2.5, 1, "glow_red", z=7.4)  # embers through the slots
    S.growth(c[0] - 4, c[1] + 6, 2.5, 8, 81, (0.6, 1.3), "bone")         # teeth fused into the rim
    S.verdigris(0.5, seed=82); S.rust(0.5, seed=83); S.grime(1.0)
    return S.render()


def brass_diving_helmet():  # qlvl 12, 2x2
    S = Scene(58, 58, seed=110)
    S.slab([(6, 40), (52, 40), (55, 54), (3, 54)], "brass", z=0, thick=2.5, bevel=2.5)     # corselet
    for x in (9, 18, 40, 49):
        S.blob(x, 48, 1.3, 1.3, 1.1, "iron", z=2.6)
    S.blob(29, 26, 19, 19, 14, "brass")                                                     # bonnet
    S.tube((10, 40), (48, 40), 2.0, mat="brass", z=2)
    S.blob(29, 28, 8.2, 8.2, 2.0, "brass", z=13)                                            # front port rim
    S.blob(29, 28, 6.4, 6.4, 1.0, "glass", z=14)
    # something pale and wet pressed against the glass from inside
    S.growth(28, 29, 2.6, 12, 91, (1.2, 2.6), "flesh")
    S.blob(27, 27, 2.2, 1.6, 0.6, "bone", z=14.6)
    S.crack((26, 24), 6, 0.9, 92, 0.6); S.crack((32, 31), 5, 2.4, 93, 0.6)
    for x, y in ((11, 22), (47, 22)):                                                       # side ports, dark
        S.blob(x, y, 4.0, 4.6, 1.5, "brass", z=9)
        S.blob(x, y, 2.8, 3.4, 0.8, "glass", z=10)
    S.tube((24, 37), (34, 37), 1.2, mat="iron", z=9)                                        # grille stub
    S.barnacles(40, 34, 3, 10, 94, (0.8, 1.7))
    S.verdigris(0.55, seed=95); S.grime(1.0)
    return S.render()


def rusted_hauberk():  # qlvl 11, 2x3
    S = Scene(58, 87, seed=111)
    outline = [(15, 8), (43, 8), (52, 14), (55, 40), (47, 42), (45, 26), (45, 78), (40, 76), (36, 80), (30, 76), (24, 81), (19, 76), (13, 78), (13, 26), (11, 42), (3, 40), (6, 14)]
    S.slab(outline, "iron", z=0, thick=2.5, bevel=4)
    S.cut_poly([(23, 7), (35, 7), (29, 15)])                           # neck
    # chain links: displace with a ring lattice
    h = S.hgt; m = S.mat >= 0
    yy, xx = S.Y, S.X
    row = np.floor(yy / 2.0)
    cx = (xx + (row % 2) * 1.0) % 2.0 - 1.0
    cy = yy % 2.0 - 1.0
    d = np.hypot(cx, cy * 1.2)
    ring = np.exp(-((d - 0.72) / 0.22) ** 2)
    h[m] += ring[m] * 0.7 - 0.35
    S.groove((14, 30), (44, 32), 0.8, 0.8)                              # belt line sag
    S.cut_poly([(36, 60), (42, 58), (40, 70)])                          # torn rent
    S.blood([(31, 34, 5.0), (22, 50, 2.0)], drip=True, seed=101)
    S.rust(0.85, seed=102, scale=3.0); S.grime(1.0)
    return S.render()


def barnacled_aspis():  # qlvl 20, 2x3
    S = Scene(58, 87, seed=112)
    S.blob(29, 44, 26, 30, 7, "bronze")
    ang = np.linspace(0, 2 * math.pi, 49)
    rim = [(29 + math.cos(a) * 25, 44 + math.sin(a) * 29) for a in ang]
    S.path(rim, 1.6, "bronze", z=0.5)
    S.cut_poly([(44, 8), (56, 14), (55, 24), (49, 20), (46, 14)])          # bitten rim
    S.barnacles(17, 60, 6, 22, 121, (1.6, 3.2))
    S.barnacles(40, 30, 3, 10, 122, (0.7, 1.5))
    S.path([(10, 50), (6, 60), (9, 70), (6, 80)], 0.8, "kelp")
    S.path([(16, 70), (14, 78), (18, 84)], 0.7, "kelp")
    S.blob(29, 44, 6, 7, 3, "bronze", z=6)                                 # boss
    for k in range(8):
        a = k * math.pi / 4 + 0.2
        S.groove((29 + 7 * math.cos(a), 44 + 8 * math.sin(a)), (29 + 22 * math.cos(a), 44 + 26 * math.sin(a)), 0.6, 0.9)
    S.crack((30, 40), 12, 1.2, 123, 0.8)
    S.verdigris(0.4, seed=124); S.grime(1.0)
    return S.render()


# ============================================ alien / grown (qlvl 16-25) ==
def choir_crown():  # qlvl 16, 2x2. Fix: a real crown silhouette, bone grown from an iron band
    S = Scene(58, 58, seed=114)
    S.tube((7, 42), (51, 42), 3.0, mat="iron", flat=0.8)                  # band, seen front-on
    S.tube((9, 47), (49, 47), 2.0, mat="iron", flat=0.8)
    rng = np.random.default_rng(141)
    xs = [10, 16, 21, 26, 31, 36, 41, 47]
    for i, x in enumerate(xs):
        hgt = [14, 22, 17, 31, 26, 19, 24, 12][i]
        lean = rng.uniform(-4, 4) + (x - 29) * 0.25
        mid = (x + lean * 0.4 + rng.uniform(-1.5, 1.5), 40 - hgt * 0.5)
        tip = (x + lean, 40 - hgt)
        S.path([(x, 41), mid, tip], 1.9, "bone", z=1, ribs=(2.2, 0.25), r_end=0.6)
        if i in (3, 6):                                                    # a spur that splits (too many joints)
            S.path([mid, (mid[0] + 5, mid[1] - 6), (mid[0] + 7, mid[1] - 11)], 1.0, "bone", z=1.5, r_end=0.4)
    S.slab([(26, 22), (31, 14), (36, 21), (31, 30)], "membrane", z=0.2, thick=0.6, bevel=1)   # webbing between spurs
    for x in (12, 22, 33, 44):
        S.blob(x, 42, 1.4, 1.4, 1.2, "iron", z=2.6)                       # rivets
    S.blood([(18, 46, 1.8), (35, 46, 2.2), (44, 45, 1.2)], drip=True, seed=142)
    S.rust(0.6, seed=143); S.grime(0.9)
    return S.render()


def marrow_greatsword():  # qlvl 17, 2x3, 2H
    S = Scene(58, 87, seed=115); T = diag()
    S.blob(*T(-2), 3.0, 3.0, 2.5, "bone")
    S.tube(T(0), T(17), 2.4, mat="sinew", ribs=(1.3, 0.35))
    S.path([T(-1, 2.5), T(4, 6.5), T(12, 6.5), T(17.5, 3.5)], 0.9, "flesh", z=1)
    S.blob(*T(18.5), 4.6, 4.6, 3.0, "bone")
    pts_l, pts_r = [], []
    for i in range(14):
        a = 20 + i * 5
        bend = -0.0012 * (a - 20) ** 2
        w = 4.8 * (1 - (i / 14) ** 1.6) + 0.5
        pts_l.append(T(a, bend - w)); pts_r.append(T(a, bend + w * 0.75))
    S.slab(pts_l + [T(88, -5.5)] + pts_r[::-1], "bone", z=0.5, thick=1.8, bevel=2.6, ridge=True)
    for i in range(1, 13):                                                 # vertebrae break the spine edge
        a = 20 + i * 5
        bend = -0.0012 * (a - 20) ** 2
        w = 4.8 * (1 - (i / 14) ** 1.6) + 0.5
        S.blob(*T(a, bend - w - 0.4), 2.1, 1.7, 1.8, "bone", z=1.2)
    S.groove(T(22, 1.0), T(80, -4.5), 0.6, 0.9)                           # marrow channel
    S.tube(T(24, 0.6), T(70, -2.8), 0.35, mat="flesh", z=1.4)
    for k, a in enumerate((30, 45, 58, 71)):
        S.crack(T(a, 2), 4, 1.2 + k * 0.3, 151 + k, 0.5)
    S.growth(*T(20, 2), 1.8, 6, 152, (0.6, 1.2), "flesh")
    S.blood([(*T(22, 3), 2.5)], wet=True, drip=True, seed=153)
    S.grime(0.6)
    return S.render()


def sinew_exoframe():  # qlvl 19, 2x3
    S = Scene(58, 87, seed=116)
    S.slab([(17, 12), (41, 12), (43, 56), (15, 56)], "membrane", z=0, thick=1.5, bevel=2)   # wet underlayer
    for x0, x1 in ((15, 7), (43, 51)):                                                       # arms: corroded strut + tendon bundle
        S.tube((x0, 15), (x1, 50), 1.2, mat="iron", z=1)
        S.path([(x0 + (1 if x0 < 29 else -1), 14), ((x0 + x1) / 2, 32), (x1, 50)], 2.6, "sinew", z=0.5, ribs=(1.2, 0.3))
    for x0, x1 in ((22, 21), (36, 37)):
        S.tube((x0, 56), (x1, 82), 1.2, mat="iron", z=1)
        S.path([(x0, 56), (x1 + (0.5 if x0 < 29 else -0.5), 70), (x1, 82)], 3.6, "sinew", z=0.2, ribs=(1.4, 0.3))
        S.blob(x1, 69, 3.6, 3.2, 3.2, "chitin", z=2)                                         # knee caps
    S.path([(29, 6), (29, 30), (29, 56)], 2.8, "bone", z=1.5, ribs=(2.4, 0.4))              # keel
    rng = np.random.default_rng(161)
    for k, y in enumerate(range(16, 54, 5)):                                                 # ribs, irregular count per side
        for side in (-1, 1):
            if side == 1 and k == 4:
                continue                                                                     # a missing rib (wrongness)
            S.path([(29, y), (29 + side * 8, y + 1.2), (29 + side * 13, y + 4.5 + rng.uniform(-1, 1))], 1.3, "bone", z=2, r_end=0.7)
    S.blob(16, 12, 7, 5.5, 4, "chitin", z=1); S.blob(42, 12, 7, 5.5, 4, "chitin", z=1)      # pauldrons
    S.path([(18, 8), (23, 3), (29, 4), (35, 3), (40, 8)], 1.1, "sinew", z=4)
    S.blob(29, 34, 2.2, 2.2, 1.6, "glow_red", z=3)
    S.blood([(29, 30, 3), (20, 54, 2)], wet=True, seed=162)
    S.rust(0.6, seed=163); S.grime(0.8)
    return S.render()


def rib_bulwark():  # qlvl 23, 2x3
    S = Scene(58, 87, seed=117)
    S.blob(29, 44, 24, 40, 5, "membrane")
    S.path([(29 + 24 * math.cos(a), 44 + 40 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 41)], 1.8, "chitin", z=1)
    for y in range(12, 80, 7):                                                               # rib arcs
        w = 22 * math.sqrt(max(0, 1 - ((y - 44) / 40) ** 2))
        S.path([(29 - w, y + 5), (29 - w * 0.6, y + 0.8), (29, y), (29 + w * 0.6, y + 0.8), (29 + w, y + 5)], 1.4, "bone", z=4.5)
    S.path([(29, 5), (29, 44), (29, 83)], 2.4, "bone", z=5.2, ribs=(2.6, 0.4))
    for k in range(6):                                                                       # veins in the membrane
        a = k * 1.05 + 0.3
        S.path([(29, 44), (29 + 9 * math.cos(a), 44 + 15 * math.sin(a)), (29 + 18 * math.cos(a + 0.3), 44 + 30 * math.sin(a + 0.3))], 0.45, "flesh", z=5.0)
    S.blob(29, 44, 5, 5, 4, "chitin", z=5.5)
    S.blob(29, 44, 2.4, 2.4, 1.5, "glow_red", z=9)
    S.blood([(36, 56, 3), (20, 30, 2)], wet=True, seed=171)
    S.grime(0.7)
    return S.render()


# ================================================================ CATALOG ==
# id, name, qlvl, size, fn, old v1 file (for before/after) or None
CATALOG = [
    ("machete", "Machete", 1, (1, 3), machete, "t1_machete.png"),
    ("hard_hat", "Hard hat", 1, (2, 2), hard_hat, "t1_hard_hat.png"),
    ("fire_axe", "Fire axe", 4, (2, 3), fire_axe, "t1_fire_axe.png"),
    ("autopsy_saw", "Autopsy saw", 6, (2, 3), autopsy_saw, "t2_autopsy_saw.png"),
    ("censer_flail", "Censer flail", 7, (2, 3), censer_flail, None),
    ("cautery_blade", "Cautery blade", 8, (2, 3), cautery_blade, "t2_cautery_blade.png"),
    ("lodestone_rifle", "Lodestone rifle", 11, (2, 3), lodestone_rifle, "t3_lodestone_rifle.png"),
    ("rusted_hauberk", "Rusted hauberk", 11, (2, 3), rusted_hauberk, None),
    ("ceremonial_labrys", "Ceremonial labrys", 12, (2, 3), ceremonial_labrys, None),
    ("brass_diving_helmet", "Brass diving helmet", 12, (2, 2), brass_diving_helmet, None),
    ("drowned_greatsword", "Drowned greatsword", 14, (2, 3), drowned_greatsword, None),
    ("wheellock_arquebus", "Wheellock arquebus", 15, (2, 3), wheellock_arquebus, None),
    ("choir_crown", "Choir crown", 16, (2, 2), choir_crown, "t4_choir_crown.png"),
    ("marrow_greatsword", "Marrow greatsword", 17, (2, 3), marrow_greatsword, "t4_marrow_greatsword.png"),
    ("sinew_exoframe", "Sinew exoframe", 19, (2, 3), sinew_exoframe, "t4_sinew_exoframe.png"),
    ("barnacled_aspis", "Barnacled aspis", 20, (2, 3), barnacled_aspis, None),
    ("rib_bulwark", "Rib bulwark", 23, (2, 3), rib_bulwark, "t4_rib_bulwark.png"),
]

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    only = set(sys.argv[1:])
    for e in CATALOG:
        if only and e[0] not in only:
            continue
        e[4]().save(os.path.join(OUT, e[0] + ".png"))
        print("ok", e[0])
