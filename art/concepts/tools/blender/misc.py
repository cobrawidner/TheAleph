"""Batch 4: consumables, credits piles, misc and quest items.

blender --background --python misc.py -- [category|slug ...]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bpy  # noqa: E402
from lib import *  # noqa: F401,F403
from lib import item, run, ITEMS
from mats import *  # noqa: F401,F403

R = math.radians


# ============================================================== INJECTORS ==
SIZES = ["minor", "lesser", "normal", "full"]


def injector(fluid, size="normal"):
    si = SIZES.index(size)
    L = [0.7, 0.85, 1.0, 1.15][si]
    r = [0.10, 0.115, 0.13, 0.15][si]
    body = plastic((0.40, 0.40, 0.36), stain=0.25)
    cyl(r, L, m=body, v=32)
    win = L * [0.3, 0.38, 0.42, 0.55][si]
    cyl(r * 0.88, win, loc=(0, -0.03, 0.05), m=glass(rough=0.15), v=32)
    cyl(r * 0.77, win * 0.95, loc=(0, -0.02, 0.05), m=M("fluid", fluid, rough=0.1, emit=fluid, estr=0.6, grime=0, dirt=0), v=24)
    cyl(r * 1.15, 0.22, loc=(0, 0, L / 2 + 0.1), m=paint(tuple(c * 0.7 for c in fluid), 0.35), v=32)
    cyl(r * 0.77, 0.18, loc=(0, 0, -L / 2 - 0.08), r2=r * 0.46, m=steel(0.3), v=24)
    cyl(0.012, 0.12, loc=(0, 0, -L / 2 - 0.23), m=steel(0.1), v=8)
    box(r * 2.1, 0.02, 0.2, loc=(0, -r, -L * 0.3), m=M("label", (0.55, 0.52, 0.42), rough=0.9, stain=0.5, grime=0.9))
    for k in range(si + 1):  # dose bands: one per size step
        torus(r, 0.012, loc=(0, 0, L * 0.3 - k * 0.07), m=rubber() if k == 0 else paint(tuple(c * 0.8 for c in fluid), 0.3))
    if size == "full":
        cyl(r * 1.25, 0.06, loc=(0, 0, L / 2 - 0.02), m=steel(0.3), v=32)


for _s in SIZES:
    ITEMS[f"consumables/healing_injector_{_s}"] = ((1, 1), (lambda s: (lambda: injector((0.60, 0.04, 0.03), s)))(_s), dict(diag=-38, yaw=-15, fill=[0.72, 0.8, 0.88, 0.95][SIZES.index(_s)]))
    ITEMS[f"consumables/mana_injector_{_s}"] = ((1, 1), (lambda s: (lambda: injector((0.05, 0.15, 0.65), s)))(_s), dict(diag=-38, yaw=-15, fill=[0.72, 0.8, 0.88, 0.95][SIZES.index(_s)]))
ITEMS["consumables/full_restore_injector"] = ((1, 1), lambda: injector((0.40, 0.08, 0.60), "full"), dict(diag=-38, yaw=-15, fill=0.95))

SERUMS = {"str": (0.75, 0.25, 0.05), "mag": (0.15, 0.10, 0.70), "dex": (0.45, 0.65, 0.08), "vit": (0.75, 0.65, 0.55)}


def serum(col):
    cyl(0.2, 0.62, m=glass(rough=0.1), v=32)
    cyl(0.17, 0.48, loc=(0, 0, -0.06), m=M("liq", tuple(c * 0.6 for c in col), rough=0.1, emit=col, estr=0.12, grime=0, dirt=0, var=0.3, coat=1.0), v=32)
    cyl(0.09, 0.2, loc=(0, 0, 0.4), m=glass(rough=0.1), v=24)
    cyl(0.1, 0.12, loc=(0, 0, 0.53), m=rubber(stain=0.3), v=24)
    torus(0.095, 0.014, loc=(0, 0, 0.47), m=iron(0.6))
    tube([(0.09, -0.02, 0.45), (0.2, -0.1, 0.3), (0.22, -0.12, 0.12)], 0.008, m=iron(0.5))
    box(0.16, 0.01, 0.12, loc=(0.24, -0.13, 0.05), rot=(0, R(10), 0), m=M("tag", (0.5, 0.45, 0.33), rough=0.9, stain=0.4))


for _s, _c in SERUMS.items():
    ITEMS[f"consumables/stat_serum_{_s}"] = ((1, 1), (lambda c: (lambda: serum(c)))(_c), dict(yaw=-14, elev=16))


@item("consumables/analysis_scan", (1, 1), yaw=-20, elev=25)
def analysis_scan():
    b = box(0.85, 0.07, 0.6, m=plastic((0.08, 0.10, 0.09), stain=0.2), bev=0.04)
    for i in range(6):
        box(0.07, 0.02, 0.12, loc=(-0.3 + i * 0.12, -0.04, -0.22), m=brass(0.2))
    box(0.42, 0.02, 0.26, loc=(0.1, -0.04, 0.1), m=M("screen", (0.02, 0.04, 0.03), rough=0.1, emit=(0.15, 0.45, 0.25), estr=0.5, coat=1))
    box(0.2, 0.02, 0.2, loc=(-0.25, -0.04, 0.1), m=M("die", (0.05, 0.05, 0.05), rough=0.3))
    boolean(b, box(0.02, 0.2, 0.7, loc=(0.32, 0, 0.0), rot=(0, R(18), 0)))


@item("consumables/recall_beacon", (1, 1), yaw=-25, elev=18)
def recall_beacon():
    cyl(0.16, 0.7, m=paint((0.35, 0.30, 0.10), 0.5, stain=0.15), v=8, smooth=False)
    for a in (0, 120, 240):
        o = box(0.03, 0.26, 0.55, loc=(math.cos(R(a)) * 0.22, math.sin(R(a)) * 0.22, -0.12), m=iron(0.5), bev=0.01)
        o.rotation_euler = (R(12) * math.cos(R(a)), R(12) * math.sin(R(a)), R(a + 90))
    cyl(0.12, 0.16, loc=(0, 0, 0.43), m=glass(), v=16)
    cyl(0.08, 0.12, loc=(0, 0, 0.43), m=glow((1.0, 0.45, 0.1), 2.5), v=12)
    cyl(0.14, 0.05, loc=(0, 0, 0.53), m=iron(0.4), v=16)
    for z in (0.15, -0.2):
        torus(0.165, 0.015, loc=(0, 0, z), m=rubber())


@item("consumables/pattern_scroll", (1, 1), yaw=-10, elev=22)
def pattern_scroll():
    pap = M("paper", (0.52, 0.47, 0.34), rough=0.95, stain=0.45, staincol=(0.18, 0.09, 0.03), grime=0.9, bump=0.5)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=24, y_subdivisions=24, size=1, location=(0, 0, -0.1), rotation=(R(90), 0, 0))
    sheet = bpy.context.view_layer.objects.active
    sheet.scale = (0.7, 0.8, 1); apply_scale(sheet)
    sheet.data.materials.append(pap)
    sheet.modifiers.new("sol", "SOLIDIFY").thickness = 0.008
    md = sheet.modifiers.new("bend", "SIMPLE_DEFORM"); md.deform_method = "BEND"; md.angle = R(20); md.deform_axis = "Z"
    cyl(0.07, 0.74, loc=(0, 0.06, 0.32), rot=(0, R(90), 0), m=pap)
    ink = M("ink", (0.03, 0.02, 0.02), rough=0.6, grime=0, dirt=0)
    rng = random.Random(4)
    for row in range(6):   # the script runs right off the sheet's edge, as if it continues elsewhere
        x = -0.3
        while x < 0.36:
            w = rng.uniform(0.02, 0.08)
            box(w, 0.012, rng.uniform(0.02, 0.05), loc=(x + w / 2, -0.012, 0.18 - row * 0.1), m=ink)
            x += w + rng.uniform(0.02, 0.05)


def datacore(col, cracked=False):
    case = M("case", col, rough=0.5, wear=0.35, wearcol=(0.3, 0.3, 0.3), stain=0.2, grime=0.9)
    body = box(1.0, 0.22, 0.8, m=case, bev=0.05, segs=3)
    box(0.7, 0.03, 0.42, loc=(0, -0.11, 0.08), m=M("label", (0.55, 0.50, 0.38), rough=0.9, stain=0.35, grime=0.8))
    for i in range(10):
        box(0.05, 0.05, 0.08, loc=(-0.36 + i * 0.08, -0.06, -0.39), m=brass(0.3))
    box(0.2, 0.04, 0.06, loc=(0.32, -0.11, -0.25), m=M("led", (0.02, 0.02, 0.02), rough=0.3))
    for x in (-0.45, 0.45):
        cyl(0.03, 0.05, loc=(x, -0.11, 0.33), rot=(R(90), 0, 0), m=steel(0.4))
    ink = M("ink", (0.04, 0.03, 0.03), rough=0.7, grime=0, dirt=0)
    if cracked:
        c = prism([(0.1, 0.5), (0.18, 0.15), (0.05, 0.0), (0.2, -0.2), (0.1, -0.5), (0.16, -0.5), (0.27, -0.2), (0.12, 0.0), (0.25, 0.15), (0.17, 0.5)], 0.6)
        boolean(body, c)
        tapem = M("tape", (0.45, 0.42, 0.33), rough=0.7, stain=0.4, grime=0.8)
        for z in (0.2, -0.15):
            box(0.4, 0.25, 0.09, loc=(0.18, 0, z), rot=(0, R(8), 0), m=tapem)
        # a hand-written label, crammed and repeated until it runs out of room
        for k in range(4):
            z = 0.22 - k * 0.09
            tube([(-0.32, -0.13, z), (-0.25, -0.13, z + 0.03), (-0.18, -0.13, z - 0.02), (-0.1, -0.13, z + 0.02), (-0.03, -0.13, z - 0.01)], 0.009, m=ink)
        ball(0.08, loc=(-0.2, -0.12, -0.25), scale=(1.4, 0.2, 0.9), m=M("blood", (0.07, 0.01, 0.01), rough=0.3, grime=0, dirt=0))
    else:
        tube([(-0.25, -0.13, 0.12), (-0.1, -0.13, 0.15), (0.1, -0.13, 0.1)], 0.01, m=ink)


for _n, _c in (("thermal", (0.32, 0.05, 0.03)), ("arc", (0.05, 0.12, 0.32)), ("void", (0.025, 0.022, 0.03)), ("utility", (0.25, 0.25, 0.24))):
    ITEMS[f"consumables/datacore_{_n}"] = ((2, 2), (lambda c: (lambda: datacore(c)))(_c), dict(yaw=-24, elev=22))


# ================================================================== MISC ===
def chit(loc, rot, m):
    o = box(0.34, 0.05, 0.22, loc=loc, rot=rot, m=m, bev=0.03, segs=3)
    boolean(o, cyl(0.04, 0.3, loc=loc, rot=(rot[0] + R(90), rot[1], rot[2]), v=12))
    return o


def credits(n_loose, stack, ingots):
    m = M("chit", (0.45, 0.32, 0.10), metal=1, rough=0.35, rust=0.3, rustcol=(0.08, 0.07, 0.05), grime=0.9)
    rng = random.Random(n_loose * 7 + stack)
    for i in range(stack):
        chit((0.05 + rng.uniform(-0.02, 0.02), 0.0, -0.3 + i * 0.055), (R(90), 0, R(rng.uniform(-8, 8))), m)
    for i in range(n_loose):
        chit((rng.uniform(-0.5, 0.5), rng.uniform(-0.2, 0.2), -0.35 + rng.uniform(-0.05, 0.1)),
             (R(90 + rng.uniform(-20, 20)), R(rng.uniform(-15, 15)), R(rng.uniform(0, 180))), m)
    gm = M("gold", (0.62, 0.42, 0.12), metal=1, rough=0.25, grime=0.8, rust=0.15, rustcol=(0.05, 0.04, 0.03))
    for i in range(ingots):
        prism([(-0.3, -0.07), (0.3, -0.07), (0.24, 0.07), (-0.24, 0.07)], 0.16, m=gm,
              loc=(-0.25 + i * 0.32, 0.12, -0.28 + i * 0.12), rot=(0, R(-8 + i * 14), R(10)), bev=0.01)


ITEMS["misc/credits_small"] = ((1, 1), lambda: credits(3, 0, 0), dict(yaw=-10, elev=55, fill=0.7))
ITEMS["misc/credits_medium"] = ((1, 1), lambda: credits(4, 8, 0), dict(yaw=-10, elev=50, fill=0.82))
ITEMS["misc/credits_large"] = ((1, 1), lambda: credits(9, 10, 2), dict(yaw=-10, elev=45, fill=0.95))


@item("misc/zahir", (2, 2), yaw=-30, elev=24)
def zahir():
    # A small box that is larger inside than out: frames recede further than the box is deep.
    # One facet is a mirror that reflects something that isn't there; one edge fails to meet.
    am = alien((0.05, 0.048, 0.055), stain=0.1)
    s = 0.5
    for (sx, sy, sz, x, y, z) in ((0.08, 1.0, 0.08, -s, 0, s), (0.08, 1.0, 0.08, s, 0, s), (0.08, 1.0, 0.08, -s, 0, -s), (0.08, 1.0, 0.08, s, 0, -s),
                                  (1.0, 0.08, 0.08, 0, s, s), (1.0, 0.08, 0.08, 0, s, -s), (0.08, 0.08, 1.0, -s, s, 0), (0.08, 0.08, 1.0, s, s, 0),
                                  (0.08, 0.08, 1.0, -s, -s, 0), (1.0, 0.08, 0.08, 0, -s, -s)):
        box(sx, sy, sz, loc=(x, y, z), m=am, bev=0.015)
    box(0.08, 0.08, 0.46, loc=(s, -s, -0.27), m=am, bev=0.015)       # the edge that does not meet:
    box(0.08, 0.08, 0.42, loc=(s + 0.03, -s - 0.02, 0.29), m=am, bev=0.015)   # its halves miss each other
    box(0.45, 0.08, 0.08, loc=(-0.27, -s, s), m=am, bev=0.015)
    box(0.45, 0.08, 0.08, loc=(0.29, -s + 0.025, s + 0.02), m=am, bev=0.015)
    # side walls (back, top, bottom, left); the right wall is a mirror
    box(1.0, 0.02, 1.0, loc=(0, s, 0), m=am)
    box(1.0, 1.0, 0.02, loc=(0, 0, s), m=am)
    box(1.0, 1.0, 0.02, loc=(0, 0, -s), m=am)
    box(0.02, 1.0, 1.0, loc=(-s, 0, 0), m=am)
    box(0.02, 1.0, 1.0, loc=(s, 0, 0), m=M("mirror", (0.6, 0.62, 0.62), metal=1, rough=0.03, grime=0.3, dirt=0.2, edge=0))
    ghost = M("reflection", (0.01, 0.01, 0.01), rough=0.3, emit=(0.55, 0.5, 0.42), estr=0.35, grime=0, dirt=0)
    box(0.005, 0.14, 0.34, loc=(s - 0.012, 0.05, -0.05), m=ghost)    # a doorway on the mirror, lit from nowhere
    ball(0.035, loc=(s - 0.012, 0.05, 0.16), m=ghost)
    # the open front face: frames receding, each a little smaller and rotated, deeper than the box
    for k in range(9):
        f = 0.86 ** (k + 1)
        y = -s + 0.06 + k * 0.05
        rot = (0, R(k * 3), 0)
        for (sx, sz, x, z) in ((f, 0.03, 0, f / 2), (f, 0.03, 0, -f / 2), (0.03, f, f / 2, 0), (0.03, f, -f / 2, 0)):
            o = box(sx * 0.9, 0.02, sz * 0.9, loc=(x * 0.9, y, z * 0.9), rot=rot, m=am)
    ball(0.025, loc=(0, -s + 0.55, 0), m=glow((0.85, 0.8, 0.65), 1.2))


@item("misc/dormant_cocoon", (2, 2), yaw=-10, elev=15, diag=-25)
def dormant_cocoon():
    c = ball(0.45, scale=(1.0, 0.85, 1.6), m=M("cocoon", (0.55, 0.52, 0.42), rough=0.35, emit=(0.75, 0.70, 0.45), estr=0.3,
                                                  bump=0.8, bscale=12, coat=0.6, grime=0.6, stain=0.2, staincol=(0.25, 0.20, 0.08)))
    displace(c, 0.06, 0.2, seed=5)
    vm = M("vein", (0.20, 0.10, 0.06), rough=0.35)
    rng = random.Random(9)
    for i in range(7):
        a = rng.uniform(0, 6.28)
        pts = [(math.cos(a + t * 0.4) * 0.47, math.sin(a + t * 0.4) * 0.4 - 0.05, -0.7 + t * 0.23) for t in range(7)]
        tube(pts, 0.012, m=vm)
    for z, sgn in ((0.75, 1), (-0.75, -1)):
        for k in range(4):
            tube([(0, 0, z), (rng.uniform(-0.2, 0.2), rng.uniform(-0.1, 0.1), z + sgn * 0.15), (rng.uniform(-0.35, 0.35), 0, z + sgn * 0.25)], 0.01, m=vm)


@item("misc/found_log", (2, 2), yaw=-22, elev=20)
def found_log():
    case = plastic((0.16, 0.16, 0.15), stain=0.35, wear=0.3, wearcol=(0.4, 0.4, 0.38))
    body = box(0.7, 0.24, 1.0, m=case, bev=0.06, segs=3)
    box(0.5, 0.04, 0.3, loc=(0, -0.12, 0.15), m=glass(rough=0.2))
    for x in (-0.12, 0.12):
        cyl(0.08, 0.05, loc=(x, -0.09, 0.15), rot=(R(90), 0, 0), m=M("reel", (0.05, 0.04, 0.035), rough=0.5), v=16)
        cyl(0.025, 0.07, loc=(x, -0.1, 0.15), rot=(R(90), 0, 0), m=plastic((0.5, 0.5, 0.45)), v=8)
    holes = [cyl(0.025, 0.1, loc=(-0.2 + i * 0.1, -0.12, -0.18 - j * 0.08), rot=(R(90), 0, 0), v=8) for i in range(5) for j in range(3)]
    boolean(body, join(holes))
    for i, c in enumerate(((0.3, 0.03, 0.02), (0.2, 0.2, 0.2), (0.2, 0.2, 0.2), (0.2, 0.2, 0.2))):
        box(0.11, 0.1, 0.06, loc=(-0.24 + i * 0.16, 0, 0.52), m=paint(c, 0.4), bev=0.015)
    tube([(0.35, 0, -0.35), (0.55, -0.05, -0.55), (0.45, -0.05, -0.75), (0.2, 0, -0.62)], 0.025, m=M("strap", (0.1, 0.07, 0.05), rough=0.8))
    ball(0.12, loc=(0.18, -0.12, -0.35), scale=(1.2, 0.15, 0.8), m=M("blood", (0.08, 0.012, 0.01), rough=0.35, grime=0, dirt=0))
    # the tape is wound far too full for its reels
    torus(0.115, 0.03, loc=(-0.12, -0.08, 0.15), rot=(R(90), 0, 0), m=M("tapewind", (0.07, 0.05, 0.04), rough=0.4))


@item("misc/canteen_sign", (2, 2), yaw=-14, elev=10)
def canteen_sign():
    plate = box(1.4, 0.05, 0.85, m=paint((0.12, 0.20, 0.17), 0.55, under=(0.22, 0.09, 0.03), rust=0.35, grime=0.9), bev=0.02)
    boolean(plate, join([cyl(0.03, 0.2, loc=(x, 0, z), rot=(R(90), 0, 0), v=10) for (x, z) in ((0.35, 0.18), (-0.45, -0.25), (0.52, -0.3))]))
    pm = paint((0.55, 0.45, 0.25), 0.5, under=(0.15, 0.1, 0.05), grime=0.7)
    text("MAGS'", 0.36, loc=(0, -0.04, 0.12), m=pm, depth=0.01)
    text("CANTEEN", 0.2, loc=(0, -0.04, -0.2), m=pm, depth=0.01)
    box(1.32, 0.02, 0.025, loc=(0, -0.03, 0.36), m=pm); box(1.32, 0.02, 0.025, loc=(0, -0.03, -0.36), m=pm)
    im = iron(0.6)
    for x in (-0.6, 0.6):
        for k in range(3):
            torus(0.05, 0.014, loc=(x, 0, 0.47 + k * 0.08), rot=(0, R(90) if k % 2 else 0, R(90)), m=im)


def crystal(h, r, loc, rot, m, sides=6, tip=0.35):
    body = cyl(r, h, m=None, v=sides, smooth=False)
    top = cyl(r, h * tip, loc=(0, 0, h / 2 + h * tip / 2), r2=0.0, v=sides, smooth=False)
    bot = cyl(r * 0.01, h * tip * 0.6, loc=(0, 0, -h / 2 - h * tip * 0.3), r2=r, v=sides, smooth=False)
    o = join([body, top, bot]); o.location = loc; o.rotation_euler = rot
    o.data.materials.append(m)
    bevel(o, 0.008, 1, 20)
    return o


@item("misc/pure_crystal", (1, 1), yaw=-20, elev=14)
def pure_crystal():
    m = M("pure", (0.82, 0.88, 0.90), rough=0.02, trans=1.0, emit=(0.7, 0.85, 1.0), estr=0.12, grime=0.1, dirt=0, var=0.0, bump=0.05, edge=0.5)
    crystal(1.1, 0.26, (0, 0, 0.05), (0, R(6), 0), m, 6, 0.4)
    rock = ball(0.32, loc=(0, 0.05, -0.55), scale=(1.4, 1.0, 0.5), m=stone((0.10, 0.09, 0.08)))
    displace(rock, 0.08, 0.15, seed=7)


@item("misc/fungal_sample", (1, 1), yaw=-14, elev=16)
def fungal_sample():
    cyl(0.32, 0.75, m=glass(rough=0.12, stain=0.2, staincol=(0.15, 0.2, 0.1)), v=32)
    cyl(0.34, 0.1, loc=(0, 0, 0.42), m=iron(0.5), v=32)
    for a in (R(30), R(210)):
        tube([(math.cos(a) * 0.35, math.sin(a) * 0.35, 0.47), (math.cos(a) * 0.37, math.sin(a) * 0.37, 0.25), (math.cos(a) * 0.34, math.sin(a) * 0.34, 0.1)], 0.015, m=iron(0.5))
    fm = M("fungus", (0.20, 0.35, 0.22), rough=0.4, emit=(0.35, 0.85, 0.55), estr=0.6, bump=0.8, bscale=20, var=0.5)
    rng = random.Random(3)
    for i in range(9):
        b = ball(rng.uniform(0.07, 0.14), loc=(rng.uniform(-0.15, 0.15), rng.uniform(-0.12, 0.12), -0.3 + rng.uniform(0, 0.45)), m=fm)
        displace(b, 0.03, 0.05, seed=i, sub=1)
    box(0.4, 0.02, 0.15, loc=(0, -0.33, -0.05), m=M("tape", (0.5, 0.45, 0.32), rough=0.85, stain=0.4))


@item("misc/alien_power_coil", (2, 2), yaw=-25, elev=20, diag=-30)
def alien_coil():
    am = alien((0.06, 0.05, 0.05), rust=0.2, rustcol=(0.15, 0.03, 0.02))
    pts = []
    for i in range(80):
        t = i / 79
        a = t * 6.28 * 5
        r = 0.32 + 0.05 * math.sin(t * 17)
        pts.append((math.cos(a) * r, math.sin(a) * r, -0.7 + t * 1.4))
    tube(pts, 0.06, m=am, res=4)
    cyl(0.16, 1.5, m=glow((0.8, 0.25, 0.05), 0.55), v=24)
    tube([(0.32, 0, 0.7), (0.4, -0.1, 0.9), (0.15, -0.15, 1.05), (-0.1, 0, 1.0)], 0.05, m=am)
    tube([(0.32, 0, -0.7), (0.5, 0.1, -0.85), (0.6, -0.1, -1.0)], 0.05, m=am)


ITEMS["misc/archivist_datacore"] = ((2, 2), lambda: datacore((0.18, 0.17, 0.15), cracked=True), dict(yaw=-24, elev=22))


@item("misc/choir_reliquary", (1, 3), yaw=-20, elev=14)
def choir_reliquary():
    wm = M("ebony", (0.06, 0.035, 0.025), rough=0.5, stripe=(2, 60, 0.4), grime=0.9, stain=0.2)
    body = box(0.5, 0.4, 1.4, m=wm, bev=0.03)
    boolean(body, box(0.32, 0.6, 0.9, loc=(0, -0.05, 0.05)))
    box(0.33, 0.02, 0.92, loc=(0, -0.17, 0.05), m=glass(rough=0.25, stain=0.25, staincol=(0.1, 0.08, 0.04)))
    bm = bone(stain=0.3)
    for i, (z, rot) in enumerate(((0.35, 20), (0.15, -35), (-0.1, 60), (-0.3, 10))):
        cyl(0.025, 0.2, loc=(-0.02 + (i % 2) * 0.05, -0.02, z), rot=(0, R(rot), 0), m=bm, v=10)
        ball(0.03, loc=(-0.02 + (i % 2) * 0.05 + math.sin(R(rot)) * 0.1, -0.02, z + math.cos(R(rot)) * 0.1), m=bm)
    ball(0.05, loc=(0.04, -0.03, -0.25), scale=(0.7, 0.6, 1.2), m=bm)
    im = brass(0.5)
    for z in (0.62, -0.62):
        box(0.56, 0.46, 0.06, loc=(0, 0, z), m=im, bev=0.01)
    for x in (-0.25, 0.25):
        box(0.05, 0.44, 1.3, loc=(x, 0, 0), m=im, bev=0.01)
    cyl(0.12, 0.35, loc=(0, 0, 0.83), r2=0.01, m=bm, v=7, smooth=False)
    for a in (-30, 30):
        cyl(0.03, 0.22, loc=(math.sin(R(a)) * 0.1, 0, 0.78), rot=(0, R(a), 0), r2=0.0, m=bm, v=6)
    ball(0.1, loc=(0, 0, -0.75), scale=(1.5, 1.4, 0.5), m=im)


run()
