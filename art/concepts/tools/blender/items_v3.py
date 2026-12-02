"""SUBSTRATA v3 item icons, built and rendered in Blender (headless).

  blender --background --python items_v3.py -- [id ...]
Writes raw 4x renders to art/concepts/out/v3/4x/<id>.png. post_v3.py (system
Python) turns them into 1x icons. Items follow the user's item art list.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bpy  # noqa: E402
from lib import *  # noqa: E402,F401,F403
import lib  # noqa: E402

HERE = os.path.dirname(__file__)
OUT4 = os.path.normpath(os.path.join(HERE, "..", "..", "out", "v3", "4x"))
R = math.radians
ITEMS = {}


def item(id_, size, **view):
    def deco(fn):
        ITEMS[id_] = (size, fn, view)
        return fn
    return deco


# =========================================================== materials ====
def steel(rust=0.25, stain=0.0, **k):
    return M("steel", (0.42, 0.42, 0.41), metal=1, rough=0.38, rust=rust, stain=stain, **k)


def iron(rust=0.5, **k):
    return M("iron", (0.22, 0.21, 0.20), metal=1, rough=0.55, rust=rust, **k)


def brass(rust=0.35, **k):
    return M("brass", (0.50, 0.36, 0.14), metal=1, rough=0.35, rust=rust, rustcol=(0.10, 0.22, 0.17), **k)


def copper(rust=0.4, **k):
    return M("copper", (0.55, 0.26, 0.15), metal=1, rough=0.32, rust=rust, rustcol=(0.10, 0.24, 0.19), **k)


def silver(rust=0.3, **k):
    return M("silver", (0.62, 0.62, 0.64), metal=1, rough=0.25, rust=rust, rustcol=(0.05, 0.05, 0.05), **k)


def plastic(col=(0.50, 0.48, 0.40), **k):
    k.setdefault("grime", 0.85)
    return M("plastic", col, rough=0.45, bump=0.12, **k)


def rubber(**k):
    return M("rubber", (0.035, 0.033, 0.03), rough=0.7, bump=0.4, **k)


def glass(tint=(0.85, 0.9, 0.9), rough=0.05, **k):
    return M("glass", tint, rough=rough, trans=1.0, ior=1.5, grime=0.0, bump=0.02, var=0.0, **k)


def stone(col=(0.20, 0.21, 0.19), **k):
    k.setdefault("bump", 0.6); k.setdefault("bscale", 18)
    return M("stone", col, rough=0.85, var=0.45, **k)


def bone(**k):
    k.setdefault("grime", 0.8)
    return M("bone", (0.55, 0.48, 0.37), rough=0.6, bump=0.45, bscale=40, var=0.35, **k)


def flesh(**k):
    return M("flesh", (0.30, 0.06, 0.06), rough=0.25, bump=0.5, bscale=14, var=0.4, coat=0.6, **k)


def glow(col, s=3.0):
    return M("glow", tuple(c * 0.3 for c in col), rough=0.3, emit=col, estr=s, grime=0, var=0.1)


def paint(col, wear=0.4, under=None, **k):
    return M("paint", col, rough=0.55, wear=wear, wearcol=under, **k)


def wood(**k):
    return M("wood", (0.22, 0.12, 0.06), rough=0.6, stripe=(2, 40, 0.5), var=0.3, **k)


# ============================================================ jewelry =====
@item("ring_copper", (1, 1), yaw=0, elev=30)
def ring_copper():
    torus(0.5, 0.11, rot=(R(72), 0, 0), m=copper(0.45, stain=0.3))
    box(0.2, 0.16, 0.16, loc=(0, -0.02, 0.17), rot=(R(-18), 0, 0), m=iron(0.3), bev=0.03)
    cyl(0.05, 0.1, loc=(0, -0.12, 0.17), rot=(R(72), 0, 0), m=M("port", (0.01, 0.01, 0.01), rough=0.2))
    cyl(0.025, 0.12, loc=(0, -0.13, 0.17), rot=(R(72), 0, 0), m=glow((0.9, 0.35, 0.1), 2))


@item("ring_silver", (1, 1), yaw=0, elev=30)
def ring_silver():
    torus(0.5, 0.1, rot=(R(72), 0, 0), m=silver(0.35))
    box(0.42, 0.12, 0.24, loc=(0, -0.05, 0.16), rot=(R(-18), 0, 0), m=silver(0.3), bev=0.04)
    for i, (x0, x1, z) in enumerate(((-0.15, 0.05, 0.22), (-0.05, 0.16, 0.13), (-0.16, -0.04, 0.08))):
        box(x1 - x0, 0.03, 0.018, loc=((x0 + x1) / 2, -0.12, z), rot=(R(-18), 0, 0), m=brass(0.1))
    ball(0.025, loc=(0.1, -0.13, 0.2), m=glow((0.2, 0.7, 0.8), 2.5))


@item("ring_blackstone", (1, 1), yaw=0, elev=30)
def ring_blackstone():
    o = torus(0.47, 0.14, rot=(R(72), 0, 0), m=M("obsidian", (0.02, 0.02, 0.025), rough=0.12, bump=0.3, coat=1.0, grime=0.3), maj=10, mn=6)
    for o.data.polygons_ in []: pass
    for p in o.data.polygons: p.use_smooth = False
    for a in range(0, 360, 60):  # implant pins on the inner face, crusted
        x, z = math.cos(R(a)) * 0.33, math.sin(R(a)) * 0.33 * 0.31
        cyl(0.018, 0.12, loc=(x * 0.9, -0.05 + math.sin(R(a)) * 0.1, z), rot=(R(90), 0, math.atan2(x, -1)), m=steel(0.4, stain=0.6))


@item("bio_sigil", (1, 1), yaw=-10)
def bio_sigil():
    o = ball(0.35, loc=(0, 0, -0.1), scale=(1, 0.8, 1.2), m=flesh(stain=0.2))
    displace(o, 0.08, 0.25, seed=3)
    for a in (-40, 10, 70, 130):
        tube([(0.0, -0.3, -0.1), (math.cos(R(a)) * 0.25, -0.32, -0.1 + math.sin(R(a)) * 0.3),
              (math.cos(R(a)) * 0.38, -0.2, -0.1 + math.sin(R(a)) * 0.45)], 0.018, m=M("vein", (0.15, 0.02, 0.06), rough=0.3))
    ball(0.09, loc=(0, -0.26, -0.05), m=glow((0.8, 0.12, 0.08), 1.6))
    tube([(-0.25, 0, 0.3), (-0.15, 0, 0.6), (0.15, 0, 0.62), (0.25, 0, 0.32)], 0.03, m=M("sinew", (0.35, 0.2, 0.15), rough=0.4))


@item("glyph_sigil", (1, 1), yaw=-12)
def glyph_sigil():
    disc = cyl(0.42, 0.07, rot=(R(90), 0, 0), m=brass(0.5, stain=0.15), v=48)
    cut = []
    for (x0, z0, x1, z1) in ((-0.2, 0.2, 0.2, 0.2), (0, 0.2, 0, -0.25), (-0.18, -0.05, 0.12, -0.25), (0.22, 0.05, 0.1, -0.1)):
        L = math.hypot(x1 - x0, z1 - z0)
        cut.append(box(L, 0.05, 0.035, loc=((x0 + x1) / 2, -0.04, (z0 + z1) / 2), rot=(0, -math.atan2(z1 - z0, x1 - x0), 0)))
    boolean(disc, join(cut))
    torus(0.38, 0.025, rot=(R(90), 0, 0), loc=(0, -0.035, 0), m=brass(0.4))
    torus(0.08, 0.025, loc=(0, 0, 0.5), rot=(0, R(90), 0), m=iron(0.5))
    torus(0.07, 0.02, loc=(0, 0, 0.64), rot=(R(90), 0, 0), m=iron(0.5))


@item("choir_sigil", (1, 1), yaw=-15)
def choir_sigil():
    pts = [(0, 0.45), (0.16, 0.3), (0.32, 0.32), (0.24, 0.1), (0.3, -0.1), (0.12, -0.18), (0.06, -0.5), (-0.06, -0.5),
           (-0.12, -0.18), (-0.3, -0.1), (-0.24, 0.1), (-0.32, 0.32), (-0.16, 0.3)]
    o = prism(pts, 0.14, m=bone(stain=0.35), bev=0.05, segs=3, angle=60)
    for z in (0.1, -0.15):
        h = cyl(0.045, 0.3, loc=(0, 0, z), rot=(R(90), 0, 0))
        boolean(o, h)
    tube([(-0.15, 0.0, 0.45), (-0.08, 0.0, 0.7), (0.08, 0.0, 0.7), (0.15, 0.0, 0.45)], 0.02, m=M("cord", (0.12, 0.08, 0.05), rough=0.8))
    for x in (-0.18, 0.18):
        tube([(x, -0.08, 0.2), (x * 0.6, -0.09, 0.0), (x * 0.5, -0.08, -0.25)], 0.012, m=M("scrim", (0.06, 0.01, 0.01), rough=0.4))


# ============================================================= shards =====
def crystal(h, r, loc, rot, m, sides=6, tip=0.35):
    body = cyl(r, h, loc=(0, 0, 0), m=None, v=sides, smooth=False)
    top = cyl(r, h * tip, loc=(0, 0, h / 2 + h * tip / 2), r2=0.0, v=sides, smooth=False)
    bot = cyl(r * 0.01, h * tip * 0.6, loc=(0, 0, -h / 2 - h * tip * 0.3), r2=r, v=sides, smooth=False)
    o = join([body, top, bot])
    o.location = loc; o.rotation_euler = rot
    o.data.materials.append(m)
    bevel(o, 0.008, 1, 20)
    return o


SHARDS = {
    "ember": dict(col=(0.55, 0.10, 0.03), emit=(1.0, 0.35, 0.08), estr=1.6, rough=0.15),
    "static": dict(col=(0.06, 0.15, 0.45), emit=(0.25, 0.55, 1.0), estr=1.3, rough=0.1),
    "umbral": dict(col=(0.04, 0.01, 0.06), emit=(0.35, 0.1, 0.55), estr=0.35, rough=0.05),
    "marrow": dict(col=(0.62, 0.56, 0.46), emit=None, estr=0, rough=0.55),
    "lens": dict(col=(0.85, 0.9, 0.92), emit=(0.8, 0.9, 1.0), estr=0.12, rough=0.02, trans=1.0),
    "prism": None,
}


def shard(kind):
    p = SHARDS[kind]
    if p is None:
        m = M_iridescent("prism")
    else:
        m = M(kind, p["col"], rough=p["rough"], emit=p["emit"], estr=p["estr"], trans=p.get("trans", 0.0),
              grime=0.25 if kind != "marrow" else 0.7, bump=0.15 if kind != "marrow" else 0.6, var=0.3, coat=0.5)
    rng = random.Random(kind)
    sides = {"umbral": 5, "marrow": 7, "lens": 6}.get(kind, 6)
    crystal(1.0, 0.2, (0, 0, 0), (0, R(rng.uniform(-14, 14)), 0), m, sides)
    for i in range(3 if kind in ("ember", "prism", "marrow") else 1):
        a = rng.uniform(-60, 60)
        crystal(rng.uniform(0.35, 0.55), rng.uniform(0.08, 0.12),
                (math.sin(R(a)) * 0.22, rng.uniform(-0.05, 0.08), -0.32 + rng.uniform(-0.05, 0.05)), (0, R(a), 0), m, sides)
    if kind == "static":  # crackling arc wrapped round the crystal
        pts = [(math.cos(t) * 0.22, math.sin(t) * 0.22 - 0.05, -0.4 + t * 0.12 + rng.uniform(-0.04, 0.04)) for t in [i * 0.7 for i in range(10)]]
        tube(pts, 0.008, m=glow((0.5, 0.8, 1.0), 6))
    if kind == "umbral":  # flatter, broken shard
        bpy.context.view_layer.update()
    rock = ball(0.22, loc=(0, 0.05, -0.55), scale=(1.4, 1.0, 0.55), m=stone((0.08, 0.08, 0.08)))
    displace(rock, 0.06, 0.12, seed=2)


for _k in SHARDS:
    ITEMS[f"shard_{_k}"] = ((1, 1), (lambda k: (lambda: shard(k)))(_k), dict(yaw=-18, elev=14))

# ============================================================= glyphs =====
GLYPHS = {
    "aen":  [("l", 0, -0.8, 0, 0.55), ("l", 0, 0.55, -0.42, 0.85), ("l", 0, 0.55, 0.42, 0.85), ("d", 0, -0.2)],
    "vor":  [("o", 0, 0.25, 0.42), ("l", 0, -0.17, 0, -0.85), ("l", -0.38, -0.6, 0.38, -0.6)],
    "kesh": [("l", -0.5, 0.8, 0.5, -0.8), ("l", 0.5, 0.8, 0.5, 0.15), ("l", -0.5, -0.8, -0.5, -0.15), ("d", -0.35, 0.45)],
    "ruul": [("l", -0.5, 0.8, -0.5, -0.8), ("l", 0.5, 0.8, 0.5, -0.8), ("l", -0.5, 0.4, 0.5, 0.0), ("l", 0.5, 0.0, -0.5, -0.4)],
    "siva": [("o", 0, 0.38, 0.28), ("o", 0, -0.4, 0.28), ("l", 0, 0.1, 0, -0.12), ("d", 0.55, 0.0)],
    "drex": [("l", 0, 0.8, -0.62, -0.5), ("l", -0.62, -0.5, 0.62, -0.5), ("l", 0.62, -0.5, 0, 0.8), ("d", 0, -0.05)],
    "nul":  [("o", 0, 0, 0.55), ("l", -0.72, -0.72, 0.72, 0.72)],
    "qath": [("l", -0.6, 0.7, 0.6, 0.7), ("l", 0, 0.7, 0, -0.75), ("l", -0.55, -0.15, 0.55, -0.15), ("l", 0, -0.75, -0.4, -0.55)],
    "ymm":  [("l", -0.5, 0.5, -0.5, -0.6), ("l", 0, 0.82, 0, -0.6), ("l", 0.5, 0.5, 0.5, -0.6), ("l", -0.5, -0.6, 0.5, -0.6)],
    "oruk": [("o", 0, 0, 0.45), ("d", 0, 0), ("l", -0.82, 0, -0.45, 0), ("l", 0.45, 0, 0.82, 0), ("l", 0, 0.45, 0, 0.82)],
    "xyth": [("l", 0, 0, 0.3, 0), ("l", 0.3, 0, 0.3, 0.38), ("l", 0.3, 0.38, -0.4, 0.38), ("l", -0.4, 0.38, -0.4, -0.5),
             ("l", -0.4, -0.5, 0.6, -0.5), ("l", 0.6, -0.5, 0.6, 0.75)],
    "zhae": [("l", 0, 0.8, 0, -0.8), ("l", -0.7, 0.4, 0.7, -0.4), ("l", -0.7, -0.4, 0.7, 0.4), ("o", 0, 0, 0.25)],
}
RARE = {"oruk", "xyth", "zhae"}


def glyph(name):
    rare = name in RARE
    st = stone((0.035, 0.035, 0.04) if rare else (0.21, 0.21, 0.18), grime=0.9, stain=0.0)
    tab = box(0.72, 0.2, 0.95, m=st, bev=0.06, segs=3)
    displace(tab, 0.025, 0.18, seed=len(name), sub=3)
    cutters = []
    S, y0, w, dep = 0.27, -0.1, 0.055, 0.07
    for g in GLYPHS[name]:
        if g[0] == "l":
            _, x0, z0, x1, z1 = g
            L = math.hypot(x1 - x0, z1 - z0) * S + w
            cutters.append(box(L, dep * 2, w, loc=((x0 + x1) / 2 * S, y0, (z0 + z1) / 2 * S), rot=(0, -math.atan2(z1 - z0, x1 - x0), 0)))
        elif g[0] == "o":
            _, x, z, r = g
            cutters.append(torus(r * S, w / 2, loc=(x * S, y0, z * S), rot=(R(90), 0, 0), maj=32, mn=6))
        else:
            _, x, z = g
            cutters.append(cyl(w * 0.8, dep * 2, loc=(x * S, y0, z * S), rot=(R(90), 0, 0), v=12))
    cut = join(cutters)
    if rare:
        fill = cut.copy(); fill.data = cut.data.copy(); link(fill)
        fill.location = (0, 0.045, 0)
        fill.data.materials.clear(); fill.data.materials.append(glow((0.25, 0.75, 0.6), 1.4))
    boolean(tab, cut)


for _g in GLYPHS:
    ITEMS[f"glyph_{_g}"] = ((1, 1), (lambda g: (lambda: glyph(g)))(_g), dict(yaw=-16, elev=12))


# ========================================================= consumables ====
def injector(fluid):
    body = plastic((0.40, 0.40, 0.36), stain=0.25)
    cyl(0.13, 1.0, m=body, v=32)
    win = cyl(0.115, 0.42, loc=(0, -0.03, 0.05), m=glass(rough=0.15), v=32)
    cyl(0.1, 0.4, loc=(0, -0.02, 0.05), m=M("fluid", fluid, rough=0.1, emit=fluid, estr=0.9, grime=0), v=24)
    cyl(0.15, 0.22, loc=(0, 0, 0.6), m=paint(tuple(c * 0.7 for c in fluid), 0.35), v=32)   # trigger cap
    cyl(0.1, 0.18, loc=(0, 0, -0.58), r2=0.06, m=steel(0.3), v=24)                       # needle shroud
    cyl(0.012, 0.12, loc=(0, 0, -0.73), m=steel(0.1), v=8)
    box(0.27, 0.02, 0.2, loc=(0, -0.13, -0.3), m=M("label", (0.55, 0.52, 0.42), rough=0.9, stain=0.5, grime=0.9))
    for z in (0.3, -0.18):
        torus(0.13, 0.012, loc=(0, 0, z), m=rubber())


ITEMS["injector_healing"] = ((1, 1), lambda: injector((0.60, 0.04, 0.03)), dict(diag=-38, yaw=-15))
ITEMS["injector_mana"] = ((1, 1), lambda: injector((0.05, 0.15, 0.65)), dict(diag=-38, yaw=-15))
ITEMS["injector_full_restore"] = ((1, 1), lambda: injector((0.40, 0.08, 0.60)), dict(diag=-38, yaw=-15))

SERUMS = {"str": (0.75, 0.25, 0.05), "mag": (0.15, 0.10, 0.70), "dex": (0.45, 0.65, 0.08), "vit": (0.75, 0.65, 0.55)}


def serum(col):
    cyl(0.2, 0.62, m=glass(rough=0.1), v=32)
    cyl(0.17, 0.48, loc=(0, 0, -0.06), m=M("liq", col, rough=0.1, emit=col, estr=0.7, grime=0, var=0.3), v=32)
    cyl(0.09, 0.2, loc=(0, 0, 0.4), m=glass(rough=0.1), v=24)
    cyl(0.1, 0.12, loc=(0, 0, 0.53), m=rubber(stain=0.3), v=24)
    torus(0.095, 0.014, loc=(0, 0, 0.47), m=iron(0.6))
    tube([(0.09, -0.02, 0.45), (0.2, -0.1, 0.3), (0.22, -0.12, 0.12)], 0.008, m=iron(0.5))
    box(0.16, 0.01, 0.12, loc=(0.24, -0.13, 0.05), rot=(0, R(10), 0), m=M("tag", (0.5, 0.45, 0.33), rough=0.9, stain=0.4))


for _s, _c in SERUMS.items():
    ITEMS[f"serum_{_s}"] = ((1, 1), (lambda c: (lambda: serum(c)))(_c), dict(yaw=-14, elev=16))


@item("analysis_scan", (1, 1), yaw=-20, elev=25)
def analysis_scan():
    b = box(0.85, 0.07, 0.6, m=plastic((0.08, 0.10, 0.09), stain=0.2), bev=0.04)
    for i in range(6):
        box(0.07, 0.02, 0.12, loc=(-0.3 + i * 0.12, -0.04, -0.22), m=brass(0.2))
    box(0.42, 0.02, 0.26, loc=(0.1, -0.04, 0.1), m=M("screen", (0.02, 0.04, 0.03), rough=0.1, emit=(0.15, 0.45, 0.25), estr=0.5, coat=1))
    box(0.2, 0.02, 0.2, loc=(-0.25, -0.04, 0.1), m=M("die", (0.05, 0.05, 0.05), rough=0.3))
    crack = box(0.02, 0.2, 0.7, loc=(0.32, 0, 0.0), rot=(0, R(18), 0))
    boolean(b, crack)


@item("recall_beacon", (1, 1), yaw=-25, elev=18)
def recall_beacon():
    cyl(0.16, 0.7, m=paint((0.35, 0.30, 0.10), 0.5, stain=0.15), v=8, smooth=False)
    for a in (0, 120, 240):
        o = box(0.03, 0.26, 0.55, loc=(math.cos(R(a)) * 0.22, math.sin(R(a)) * 0.22, -0.12), rot=(0, 0, R(a)), m=iron(0.5), bev=0.01)
        o.rotation_euler = (R(12) * math.cos(R(a)), R(12) * math.sin(R(a)), R(a + 90))
    cyl(0.12, 0.16, loc=(0, 0, 0.43), m=glass(), v=16)
    cyl(0.08, 0.12, loc=(0, 0, 0.43), m=glow((1.0, 0.45, 0.1), 2.5), v=12)
    cyl(0.14, 0.05, loc=(0, 0, 0.53), m=iron(0.4), v=16)
    for z in (0.15, -0.2):
        torus(0.165, 0.015, loc=(0, 0, z), m=rubber())


@item("pattern_scroll", (1, 1), yaw=-10, elev=22)
def pattern_scroll():
    pap = M("paper", (0.52, 0.47, 0.34), rough=0.95, stain=0.45, staincol=(0.18, 0.09, 0.03), grime=0.9, bump=0.5)
    sheet = box(0.7, 0.01, 0.8, loc=(0, 0, -0.1), m=pap)
    subsurf(sheet, 3)
    md = sheet.modifiers.new("bend", "SIMPLE_DEFORM"); md.deform_method = "BEND"; md.angle = R(25); md.deform_axis = "X"
    cyl(0.07, 0.74, loc=(0, 0.06, 0.32), rot=(0, R(90), 0), m=pap)
    ink = M("ink", (0.03, 0.02, 0.02), rough=0.6, grime=0)
    rng = random.Random(4)
    for row in range(6):
        x = -0.28
        while x < 0.26:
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
    if cracked:
        c = prism([(0.1, 0.5), (0.18, 0.15), (0.05, 0.0), (0.2, -0.2), (0.1, -0.5), (0.16, -0.5), (0.27, -0.2), (0.12, 0.0), (0.25, 0.15), (0.17, 0.5)], 0.6)
        boolean(body, c)
        tapem = M("tape", (0.45, 0.42, 0.33), rough=0.7, stain=0.4, grime=0.8)
        for z in (0.2, -0.15):
            box(0.4, 0.25, 0.09, loc=(0.18, 0, z), rot=(0, R(8), 0), m=tapem)
        ink = M("ink", (0.04, 0.03, 0.03), rough=0.7, grime=0)
        tube([(-0.3, -0.13, 0.15), (-0.22, -0.13, 0.2), (-0.15, -0.13, 0.1), (-0.05, -0.13, 0.18), (0.0, -0.13, 0.08)], 0.012, m=ink)
        tube([(-0.3, -0.13, 0.0), (-0.2, -0.13, 0.04), (-0.1, -0.13, -0.02), (-0.04, -0.13, 0.03)], 0.012, m=ink)
        ball(0.08, loc=(-0.2, -0.12, -0.15), scale=(1.4, 0.2, 0.9), m=M("blood", (0.07, 0.01, 0.01), rough=0.3, grime=0))


for _n, _c in (("thermal", (0.32, 0.05, 0.03)), ("arc", (0.05, 0.12, 0.32)), ("void", (0.025, 0.022, 0.03)), ("utility", (0.25, 0.25, 0.24))):
    ITEMS[f"datacore_{_n}"] = ((2, 2), (lambda c: (lambda: datacore(c)))(_c), dict(yaw=-24, elev=22))
ITEMS["archivist_datacore"] = ((2, 2), lambda: datacore((0.18, 0.17, 0.15), cracked=True), dict(yaw=-24, elev=22))


# ===================================================== credits & quest ====
def chit(loc, rot, m):
    o = box(0.34, 0.05, 0.22, loc=loc, rot=rot, m=m, bev=0.03, segs=3)
    h = cyl(0.04, 0.3, loc=loc, rot=(rot[0] + R(90), rot[1], rot[2]), v=12)
    boolean(o, h)
    return o


def credits(n_loose, stack, ingots):
    m = M("chit", (0.45, 0.32, 0.10), metal=1, rough=0.35, rust=0.3, rustcol=(0.08, 0.07, 0.05), grime=0.9)
    rng = random.Random(n_loose * 7 + stack)
    for i in range(stack):
        chit((0.05 + rng.uniform(-0.02, 0.02), 0.0, -0.3 + i * 0.055), (R(90), 0, R(rng.uniform(-8, 8))), m)
    for i in range(n_loose):
        chit((rng.uniform(-0.5, 0.5), rng.uniform(-0.2, 0.2), -0.35 + rng.uniform(-0.05, 0.1)),
             (R(rng.uniform(60, 120)), R(rng.uniform(-30, 30)), R(rng.uniform(0, 180))), m)
    gm = M("gold", (0.62, 0.42, 0.12), metal=1, rough=0.25, grime=0.8, rust=0.15, rustcol=(0.05, 0.04, 0.03))
    for i in range(ingots):
        prism([(-0.3, -0.07), (0.3, -0.07), (0.24, 0.07), (-0.24, 0.07)], 0.16, m=gm,
              loc=(-0.25 + i * 0.32, 0.12, -0.28 + i * 0.12), rot=(0, R(-8 + i * 14), R(10)), bev=0.01)


ITEMS["credits_small"] = ((1, 1), lambda: credits(3, 0, 0), dict(yaw=-10, elev=35))
ITEMS["credits_medium"] = ((1, 1), lambda: credits(4, 8, 0), dict(yaw=-10, elev=30))
ITEMS["credits_large"] = ((1, 1), lambda: credits(9, 10, 2), dict(yaw=-10, elev=30))


@item("tesseract", (2, 2), yaw=-28, elev=24)
def tesseract():
    am = M("alien", (0.05, 0.05, 0.055), metal=1, rough=0.3, bump=0.4, grime=0.7, var=0.3)
    def frame(s, rot, r):
        import itertools
        from mathutils import Euler, Vector
        e = Euler(rot)
        cs = [Vector((x, y, z)) * s for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        for v in cs: v.rotate(e)
        for i, j in itertools.combinations(range(8), 2):
            if sum(a != b for a, b in zip(format(i, "03b"), format(j, "03b"))) == 1:
                tube([cs[i], (cs[i] + cs[j]) / 2 + Vector((0, 0, 0.02 * s)), cs[j]], r, m=am)
        return cs
    outer = frame(0.7, (0, 0, 0), 0.045)
    inner = frame(0.33, (R(25), R(35), R(10)), 0.03)
    from mathutils import Vector
    for a, b in zip(outer, inner):  # struts that bend instead of running straight
        mid = (a + b) / 2 + Vector((0.08, -0.05, 0.06))
        tube([a, mid, b], 0.018, m=am)
    ball(0.12, m=glow((0.5, 0.75, 0.6), 1.2))


@item("dormant_cocoon", (2, 2), yaw=-10, elev=15, diag=-25)
def dormant_cocoon():
    c = ball(0.45, scale=(1.0, 0.85, 1.6), m=M("cocoon", (0.55, 0.52, 0.42), rough=0.35, emit=(0.75, 0.70, 0.45), estr=0.35,
                                                  bump=0.5, bscale=12, coat=0.6, grime=0.6, stain=0.2, staincol=(0.25, 0.20, 0.08)))
    displace(c, 0.06, 0.2, seed=5)
    vm = M("vein", (0.20, 0.10, 0.06), rough=0.35)
    rng = random.Random(9)
    for i in range(7):
        a = rng.uniform(0, 6.28)
        pts = [(math.cos(a + t * 0.4) * 0.47, math.sin(a + t * 0.4) * 0.4 - 0.05, -0.7 + t * 0.23) for t in range(7)]
        tube(pts, 0.012, m=vm)
    for z, s in ((0.75, 1), (-0.75, -1)):
        for k in range(4):
            tube([(0, 0, z), (rng.uniform(-0.2, 0.2), rng.uniform(-0.1, 0.1), z + s * 0.15), (rng.uniform(-0.35, 0.35), 0, z + s * 0.25)], 0.01, m=vm)


@item("found_log", (2, 2), yaw=-22, elev=20)
def found_log():
    case = plastic((0.16, 0.16, 0.15), stain=0.35, wear=0.3, wearcol=(0.4, 0.4, 0.38))
    body = box(0.7, 0.24, 1.0, m=case, bev=0.06, segs=3)
    box(0.5, 0.04, 0.3, loc=(0, -0.12, 0.15), m=glass(rough=0.2))
    for x in (-0.12, 0.12):
        cyl(0.08, 0.05, loc=(x, -0.09, 0.15), rot=(R(90), 0, 0), m=M("reel", (0.05, 0.04, 0.035), rough=0.5), v=16)
        cyl(0.025, 0.07, loc=(x, -0.1, 0.15), rot=(R(90), 0, 0), m=plastic((0.5, 0.5, 0.45)), v=8)
    for i in range(5):
        for j in range(3):
            h = cyl(0.025, 0.1, loc=(-0.2 + i * 0.1, -0.12, -0.18 - j * 0.08), rot=(R(90), 0, 0), v=8)
            boolean(body, h)
    for i, c in enumerate(((0.3, 0.03, 0.02), (0.2, 0.2, 0.2), (0.2, 0.2, 0.2), (0.2, 0.2, 0.2))):
        box(0.11, 0.1, 0.06, loc=(-0.24 + i * 0.16, 0, 0.52), m=paint(c, 0.4), bev=0.015)
    tube([(0.35, 0, -0.35), (0.55, -0.05, -0.55), (0.45, -0.05, -0.75), (0.2, 0, -0.62)], 0.025, m=M("strap", (0.1, 0.07, 0.05), rough=0.8))
    ball(0.12, loc=(0.18, -0.12, -0.35), scale=(1.2, 0.15, 0.8), m=M("blood", (0.08, 0.012, 0.01), rough=0.35, grime=0))


@item("canteen_sign", (2, 2), yaw=-14, elev=10)
def canteen_sign():
    plate = box(1.4, 0.05, 0.85, m=paint((0.12, 0.20, 0.17), 0.55, under=(0.22, 0.09, 0.03), rust=0.35, grime=0.9), bev=0.02)
    for (x, z) in ((0.35, 0.18), (-0.45, -0.25), (0.52, -0.3)):
        h = cyl(0.03, 0.2, loc=(x, 0, z), rot=(R(90), 0, 0), v=10)
        boolean(plate, h)
    pm = paint((0.55, 0.45, 0.25), 0.5, under=(0.15, 0.1, 0.05), grime=0.7)
    text("MAGS'", 0.36, loc=(0, -0.04, 0.12), m=pm, depth=0.01)
    text("CANTEEN", 0.2, loc=(0, -0.04, -0.2), m=pm, depth=0.01)
    box(1.32, 0.02, 0.025, loc=(0, -0.03, 0.36), m=pm); box(1.32, 0.02, 0.025, loc=(0, -0.03, -0.36), m=pm)
    im = iron(0.6)
    for x in (-0.6, 0.6):
        for k in range(3):
            torus(0.05, 0.014, loc=(x, 0, 0.47 + k * 0.08), rot=(0, R(90) if k % 2 else 0, R(90)), m=im)


@item("pure_crystal", (1, 1), yaw=-20, elev=14)
def pure_crystal():
    m = M("pure", (0.82, 0.88, 0.90), rough=0.02, trans=1.0, emit=(0.7, 0.85, 1.0), estr=0.18, grime=0.1, var=0.0, bump=0.05)
    crystal(1.1, 0.26, (0, 0, 0.05), (0, R(6), 0), m, 6, 0.4)
    rock = ball(0.32, loc=(0, 0.05, -0.55), scale=(1.4, 1.0, 0.5), m=stone((0.10, 0.09, 0.08)))
    displace(rock, 0.08, 0.15, seed=7)


@item("fungal_sample", (1, 1), yaw=-14, elev=16)
def fungal_sample():
    cyl(0.32, 0.75, m=glass(rough=0.12, stain=0.2, staincol=(0.15, 0.2, 0.1)), v=32)
    cyl(0.34, 0.1, loc=(0, 0, 0.42), m=iron(0.5), v=32)
    for a in (R(30), R(210)):
        tube([(math.cos(a) * 0.35, math.sin(a) * 0.35, 0.47), (math.cos(a) * 0.37, math.sin(a) * 0.37, 0.25), (math.cos(a) * 0.34, math.sin(a) * 0.34, 0.1)], 0.015, m=iron(0.5))
    fm = M("fungus", (0.20, 0.35, 0.22), rough=0.4, emit=(0.35, 0.85, 0.55), estr=0.9, bump=0.6, bscale=20, var=0.5)
    rng = random.Random(3)
    for i in range(9):
        b = ball(rng.uniform(0.07, 0.14), loc=(rng.uniform(-0.15, 0.15), rng.uniform(-0.12, 0.12), -0.3 + rng.uniform(0, 0.45)), m=fm)
        displace(b, 0.03, 0.05, seed=i, sub=1)
    box(0.4, 0.02, 0.15, loc=(0, -0.33, -0.05), m=M("tape", (0.5, 0.45, 0.32), rough=0.85, stain=0.4))


@item("alien_coil", (2, 2), yaw=-25, elev=20, diag=-30)
def alien_coil():
    am = M("alien", (0.06, 0.05, 0.05), metal=1, rough=0.32, bump=0.5, grime=0.7, var=0.4, rust=0.2, rustcol=(0.15, 0.03, 0.02))
    pts = []
    for i in range(80):
        t = i / 79
        a = t * 6.28 * 5
        r = 0.32 + 0.05 * math.sin(t * 17)
        pts.append((math.cos(a) * r, math.sin(a) * r, -0.7 + t * 1.4))
    tube(pts, 0.06, m=am, res=4)
    cyl(0.16, 1.5, m=glow((1.0, 0.35, 0.08), 1.2), v=24)
    tube([(0.32, 0, 0.7), (0.4, -0.1, 0.9), (0.15, -0.15, 1.05), (-0.1, 0, 1.0)], 0.05, m=am)
    tube([(0.32, 0, -0.7), (0.5, 0.1, -0.85), (0.6, -0.1, -1.0)], 0.05, m=am)


@item("choir_reliquary", (1, 3), yaw=-20, elev=14)
def choir_reliquary():
    wm = M("ebony", (0.06, 0.035, 0.025), rough=0.5, stripe=(2, 60, 0.4), grime=0.9, stain=0.2)
    body = box(0.5, 0.4, 1.4, m=wm, bev=0.03)
    win = box(0.32, 0.6, 0.9, loc=(0, -0.05, 0.05))
    boolean(body, win)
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


# ======================================================= weapon/armor PoC ==
@item("machete", (1, 3), yaw=-28, elev=16, tilt=0)
def machete():
    st = steel(0.45, stain=0.45)
    blade = prism([(-0.13, -0.42), (0.11, -0.42), (0.2, 0.7), (0.17, 1.15), (0.02, 1.3), (-0.13, 1.05)], 0.035, m=st, bev=0.016, segs=1, angle=30)
    for z, r in ((0.05, 0.03), (0.42, 0.025), (0.8, 0.035)):
        boolean(blade, cyl(r, 0.2, loc=(0.135 + z * 0.06, 0, z), rot=(R(90), 0, 0), v=10))
    wm = wood(stain=0.3, grime=0.9)
    for y in (-0.03, 0.03):
        box(0.2, 0.035, 0.6, loc=(-0.01, y, -0.75), m=wm, bev=0.025, segs=2)
    box(0.18, 0.026, 0.62, loc=(-0.01, 0, -0.74), m=st)
    for z in (-0.55, -0.8, -1.0):
        cyl(0.03, 0.11, loc=(-0.01, 0, z), rot=(R(90), 0, 0), m=brass(0.3), v=12)
    box(0.3, 0.08, 0.05, loc=(0, 0, -0.43), m=iron(0.6), bev=0.01)
    tube([(-0.01, 0, -1.03), (-0.1, -0.03, -1.2), (0.05, -0.04, -1.32), (0.12, 0, -1.18)], 0.016, m=M("cord", (0.14, 0.1, 0.06), rough=0.9, stain=0.3))


@item("fire_axe", (2, 3), diag=38, yaw=-24, elev=16)
def fire_axe():
    red = paint((0.42, 0.04, 0.03), 0.4, under=(0.22, 0.13, 0.07), stain=0.25, grime=0.9)
    cyl(0.055, 2.4, m=red, v=20)
    cyl(0.065, 0.55, loc=(0, 0, -0.95), m=rubber(stain=0.2), v=20)
    head_paint = paint((0.40, 0.04, 0.03), 0.55, under=(0.3, 0.3, 0.29), stain=0.3)
    head = prism([(-0.1, 0.95), (0.1, 0.95), (0.12, 1.25), (-0.1, 1.25)], 0.16, m=head_paint, bev=0.02)
    blade = prism([(-0.1, 0.98), (-0.55, 0.85), (-0.62, 1.15), (-0.55, 1.42), (-0.1, 1.24)], 0.09, m=head_paint, bev=0.035, segs=1, angle=25)
    edge = prism([(-0.5, 0.86), (-0.56, 0.85), (-0.63, 1.15), (-0.56, 1.43), (-0.5, 1.4), (-0.56, 1.15)], 0.05, m=steel(0.2, stain=0.6), bev=0.02, segs=1, angle=25)
    spike = prism([(0.1, 1.0), (0.48, 1.12), (0.1, 1.22)], 0.08, m=head_paint, bev=0.03, segs=1, angle=25)
    boolean(blade, cyl(0.04, 0.3, loc=(-0.6, 0, 1.0), rot=(R(90), 0, 0), v=10))
    for z in (0.35, 0.42):
        torus(0.06, 0.008, loc=(0, 0, z), m=steel(0.4))


@item("hard_hat", (2, 2), yaw=-20, elev=24)
def hard_hat():
    y = paint((0.55, 0.38, 0.04), 0.4, under=(0.12, 0.12, 0.11), stain=0.35, grime=0.95)
    shell = ball(0.6, scale=(1.0, 1.1, 0.85), m=y, seg=48)
    cut = box(2, 2, 1, loc=(0, 0, -0.5))
    boolean(shell, cut)
    sol = shell.modifiers.new("sol", "SOLIDIFY"); sol.thickness = 0.03
    brim = cyl(0.78, 0.04, loc=(0, -0.08, 0.0), m=y, v=48)
    brim.scale = (1.0, 1.15, 1.0)
    for x in (-0.18, 0, 0.18):
        box(0.07, 1.2, 0.08, loc=(x, 0, 0.47 - abs(x) * 0.5), m=y, bev=0.03)
    cyl(0.12, 0.08, loc=(0, -0.62, 0.22), rot=(R(80), 0, 0), m=iron(0.5), v=24)
    cyl(0.085, 0.05, loc=(0, -0.66, 0.23), rot=(R(80), 0, 0), m=glass(rough=0.4, stain=0.3), v=24)
    dent(shell, (0.35, -0.3, 0.35), 0.22, 0.07, sub=2)
    crack = prism([(-0.05, 0.55), (0.02, 0.3), (-0.03, 0.2), (0.04, 0.05), (0.06, 0.05), (0.0, 0.2), (0.05, 0.3), (-0.02, 0.55)], 2.0, rot=(0, 0, R(8)), loc=(-0.3, 0, 0))
    boolean(shell, crack)
    tube([(-0.55, -0.1, 0.02), (-0.4, -0.35, -0.3), (0, -0.45, -0.42), (0.4, -0.35, -0.3), (0.55, -0.1, 0.02)], 0.022,
         m=M("strap", (0.06, 0.05, 0.04), rough=0.8, stain=0.3))


@item("work_coveralls", (2, 3), yaw=-8, elev=8)
def work_coveralls():
    cv = M("canvas", (0.24, 0.19, 0.12), rough=0.95, bump=0.7, bscale=60, var=0.45, stain=0.45, staincol=(0.06, 0.02, 0.01), grime=0.95)
    torso = box(0.9, 0.22, 1.05, loc=(0, 0, 0.45), m=cv, bev=0.08, segs=3)
    displace(torso, 0.03, 0.12, seed=1)
    for s in (-1, 1):
        sl = cyl(0.15, 1.0, loc=(s * 0.62, 0, 0.35), rot=(0, R(s * 16), 0), r2=0.12, m=cv, v=16)
        displace(sl, 0.025, 0.1, seed=s + 3)
        lg = cyl(0.2, 1.25, loc=(s * 0.24, 0, -0.68), rot=(0, R(s * 3), 0), r2=0.17, m=cv, v=16)
        displace(lg, 0.03, 0.12, seed=s + 7)
        ball(0.11, loc=(s * 0.77, 0, -0.17), scale=(0.9, 0.7, 1.0), m=rubber(stain=0.3))
        box(0.42, 0.3, 0.2, loc=(s * 0.25, 0.02, -1.35), m=rubber(stain=0.2), bev=0.05)
        ref = M("reflect", (0.42, 0.42, 0.38), rough=0.35, grime=0.9, stain=0.3, var=0.4)
        box(0.38, 0.04, 0.05, loc=(s * 0.24, -0.19, -0.95), m=ref)
        box(0.26, 0.04, 0.05, loc=(s * 0.63, -0.1, 0.1), rot=(0, R(s * 16), 0), m=ref)
    box(0.92, 0.04, 0.06, loc=(0, -0.12, 0.2), m=M("reflect", (0.42, 0.42, 0.38), rough=0.35, grime=0.9, stain=0.4, var=0.4))
    box(0.025, 0.03, 1.0, loc=(0.0, -0.12, 0.4), m=steel(0.5))
    box(0.2, 0.03, 0.18, loc=(-0.22, -0.12, 0.62), m=cv, bev=0.01)
    box(0.18, 0.02, 0.1, loc=(0.22, -0.12, 0.66), m=M("patch", (0.35, 0.33, 0.27), rough=0.9, stain=0.4))
    prism([(-0.22, 0.98), (0.0, 0.75), (0.22, 0.98)], 0.26, m=M("collar", (0.03, 0.03, 0.03), rough=0.9), loc=(0, 0, 0))


# =============================================================== main =====
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ids = argv or list(ITEMS)
    os.makedirs(OUT4, exist_ok=True)
    setup_render()
    for i in ids:
        size, fn, view = ITEMS[i]
        clear()
        random.seed(i)
        fn()
        lib.render_item(os.path.join(OUT4, i + ".png"), *size, **view)
        print("RENDERED", i, flush=True)


main()
