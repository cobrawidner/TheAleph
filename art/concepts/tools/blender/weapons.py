"""Batch 1: base weapons (blades, cutters, breakers, firearms, psi-staves).

blender --background --python weapons.py -- [category|slug ...]
Melee weapons are modelled vertically (tip +Z), guns along +X. The look drifts
from colony tools (low qlvl) to foreign, out-of-time, grown things (endgame).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
from lib import *  # noqa: F401,F403
from lib import item, run
from mats import *  # noqa: F401,F403

R = math.radians
V1x3 = dict(diag=8, yaw=-32, elev=14)
V1x2 = dict(diag=10, yaw=-32, elev=14)
V2x3 = dict(diag=36, yaw=-26, elev=15)
V2x2G = dict(diag=-12, yaw=-24, elev=14)
V2x3G = dict(diag=-52, yaw=-20, elev=14)


def helix(r, z0, z1, turns, wr, m, x=0.0, y=0.0, phase=0.0):
    n = max(8, int(turns * 16))
    pts = [(x + math.cos(phase + t / n * turns * 6.283) * r, y + math.sin(phase + t / n * turns * 6.283) * r,
            z0 + (z1 - z0) * t / n) for t in range(n + 1)]
    return tube(pts, wr, m=m, res=3)


def wrap(r, z0, z1, m, pitch=0.035, wr=None):
    """Tape / cord wrap: a tight helix over a grip."""
    return helix(r, z0, z1, abs(z1 - z0) / pitch, wr or pitch * 0.55, m)


def rivet(loc, r=0.025, m=None, axis="y"):
    rot = (R(90), 0, 0) if axis == "y" else (0, 0, 0)
    return cyl(r, 0.06, loc=loc, rot=rot, m=m, v=10)


def curve_pts(f, n=12):
    return [f(i / n) for i in range(n + 1)]


# =================================================================== BLADES ==
@item("blades/utility_knife", (1, 2), **V1x2)
def utility_knife():
    st = steel(0.35, stain=0.35)
    scale = plastic((0.42, 0.33, 0.08), wear=0.5, wearcol=(0.25, 0.25, 0.24), stain=0.25)
    prism([(-0.1, -0.55), (0.1, -0.55), (0.12, 0.02), (-0.12, 0.02)], 0.09, m=scale, bev=0.025, segs=2)
    prism([(-0.105, -0.5), (0.105, -0.5), (0.115, 0.0), (-0.115, 0.0)], 0.06, m=steel(0.4), loc=(0, 0, 0))
    blade = prism([(-0.07, -0.02), (0.08, -0.02), (0.09, 0.42), (-0.02, 0.62), (-0.08, 0.5)], 0.03, m=st, bev=0.013, angle=30)
    boolean(blade, cyl(0.025, 0.2, loc=(0.09, 0, 0.25), rot=(R(90), 0, 0), v=10))
    rivet((0, -0.05, -0.02), 0.035, steel(0.3)); rivet((0, -0.05, -0.47), 0.03, steel(0.3))
    for z in (-0.15, -0.3):
        box(0.24, 0.1, 0.035, loc=(0, 0, z), m=tape((0.08, 0.075, 0.06), stain=0.3))


@item("blades/combat_knife", (1, 3), **V1x3)
def combat_knife():
    bl = darksteel(0.25, stain=0.4, wear=0.4, wearcol=(0.4, 0.4, 0.39))
    blade = prism([(-0.1, 0.0), (0.1, 0.0), (0.11, 0.62), (0.02, 0.98), (-0.04, 0.82), (-0.02, 0.7), (-0.1, 0.62)], 0.045, m=bl, bev=0.018, angle=28)
    box(0.012, 0.05, 0.55, loc=(-0.02, -0.02, 0.32), m=darksteel(0.1))
    for z in (0.05, 0.12, 0.19):  # spine serrations
        boolean(blade, cyl(0.018, 0.2, loc=(-0.105, 0, z), rot=(R(90), 0, 0), v=8))
    box(0.36, 0.1, 0.05, loc=(0, 0, -0.02), m=darksteel(0.3), bev=0.012)
    cyl(0.07, 0.62, loc=(0, 0, -0.36), m=rubber(), v=16)
    wrap(0.075, -0.64, -0.08, tape((0.07, 0.08, 0.06), stain=0.35), pitch=0.04)
    cyl(0.085, 0.07, loc=(0, 0, -0.7), m=darksteel(0.4), v=16)
    tube([(0, 0, -0.73), (0.05, -0.02, -0.82), (-0.05, -0.02, -0.88), (0.03, 0, -0.95)], 0.012, m=M("cord", (0.10, 0.09, 0.06), rough=0.9))


@item("blades/machete", (1, 3), **V1x3)
def machete():
    st = steel(0.45, stain=0.45)
    blade = prism([(-0.13, -0.42), (0.11, -0.42), (0.2, 0.7), (0.17, 1.15), (0.02, 1.3), (-0.13, 1.05)], 0.035, m=st, bev=0.016, angle=30)
    for z, r in ((0.05, 0.03), (0.42, 0.025), (0.8, 0.035), (1.02, 0.02)):
        boolean(blade, cyl(r, 0.2, loc=(0.135 + z * 0.06, 0, z), rot=(R(90), 0, 0), v=10))
    wm = wood(stain=0.3, grime=0.9)
    for y in (-0.03, 0.03):
        box(0.2, 0.035, 0.6, loc=(-0.01, y, -0.75), m=wm, bev=0.025, segs=2)
    box(0.18, 0.026, 0.62, loc=(-0.01, 0, -0.74), m=st)
    for z in (-0.55, -0.8, -1.0):
        rivet((-0.01, 0, z), 0.03, brass(0.3))
    box(0.3, 0.08, 0.05, loc=(0, 0, -0.43), m=iron(0.6), bev=0.01)
    tube([(-0.01, 0, -1.03), (-0.1, -0.03, -1.2), (0.05, -0.04, -1.32), (0.12, 0, -1.18)], 0.016, m=M("cord", (0.14, 0.1, 0.06), rough=0.9, stain=0.3))


@item("blades/vibro_sabre", (1, 3), **V1x3)
def vibro_sabre():
    st = steel(0.25, stain=0.3)
    f = lambda t: (0.22 * t * t, -0.05 + t * 1.55)
    edge = [(f(t)[0] + 0.08 * (1 - t) + 0.01, f(t)[1]) for t in [i / 12 for i in range(13)]]
    back = [(f(t)[0] - 0.07 * (1 - t ** 1.5), f(t)[1]) for t in [i / 12 for i in range(12, -1, -1)]]
    prism(edge + back, 0.03, m=st, bev=0.014, angle=28)
    box(0.02, 0.04, 1.0, loc=(0.05, -0.016, 0.45), rot=(0, R(-6), 0), m=M("emitter", (0.05, 0.05, 0.05), rough=0.3, emit=(0.3, 0.8, 0.9), estr=0.6))
    cyl(0.085, 0.36, loc=(0, 0, -0.26), m=polymer_black(stain=0.3), v=20)
    cyl(0.07, 0.2, loc=(0, -0.01, -0.26), m=glass(rough=0.2), v=16)  # power core window
    core = cyl(0.045, 0.2, loc=(0, -0.01, -0.26), m=glow((0.25, 0.75, 0.85), 2.2), v=12)
    for z in (-0.13, -0.39):
        torus(0.09, 0.016, loc=(0, 0, z), m=steel(0.3))
    tube([(0.07, 0, -0.45), (0.2, -0.02, -0.3), (0.22, -0.02, -0.08), (0.08, 0, -0.04)], 0.022, m=steel(0.35))  # knuckle guard
    cyl(0.08, 0.32, loc=(0, 0, -0.62), m=leather(stain=0.3), v=16)
    wrap(0.083, -0.78, -0.46, M("cord", (0.09, 0.06, 0.04), rough=0.9))
    ball(0.09, loc=(0, 0, -0.82), m=steel(0.35))


@item("blades/mono_edge", (1, 3), **V1x3)
def mono_edge():
    # impossibly thin: a hairline blade, edge picked out by light; antique hilt it was fitted to
    prism([(-0.035, 0.0), (0.03, 0.0), (0.012, 1.9), (0.0, 2.0), (-0.012, 1.9)], 0.012, m=M("mono", (0.75, 0.76, 0.78), metal=1, rough=0.08, grime=0.1, dirt=0.0, edge=0.8), bev=0.005)
    box(0.004, 0.02, 1.85, loc=(0.03, -0.007, 0.93), m=glow((0.75, 0.85, 1.0), 1.5))
    cyl(0.06, 0.12, loc=(0, 0, -0.04), m=brass(0.45), v=16)
    for z in (-0.12, -0.06):
        torus(0.07, 0.012, loc=(0, 0, z), m=brass(0.4))
    cyl(0.06, 0.48, loc=(0, 0, -0.36), m=leather(stain=0.25), v=16)
    wrap(0.062, -0.58, -0.14, silver(0.4), pitch=0.03, wr=0.01)
    cyl(0.065, 0.08, loc=(0, 0, -0.63), r2=0.03, m=brass(0.5), v=16)
    box(0.42, 0.06, 0.04, loc=(0, 0, 0.0), m=brass(0.45), bev=0.015)


@item("blades/phase_blade", (2, 3), **V2x3)
def phase_blade():
    al = alien(stain=0.2)
    # hilt: ribbed black alien metal grown round a vertebral core
    for i in range(7):
        cyl(0.11 - 0.006 * i, 0.07, loc=(0, 0, -0.95 + i * 0.09), m=al, v=10, smooth=False)
        cyl(0.08, 0.03, loc=(0, 0, -0.91 + i * 0.09), m=bone(), v=12)
    prism([(-0.42, 0.0), (-0.1, -0.12), (0.1, -0.12), (0.42, 0.0), (0.12, 0.08), (-0.12, 0.08)], 0.12, m=al, loc=(0, 0, -0.28), bev=0.03)
    vio = glow((0.55, 0.25, 0.85), 1.6)
    ghost = M("ghost", (0.06, 0.03, 0.09), rough=0.2, emit=(0.35, 0.12, 0.6), estr=0.35, grime=0, dirt=0)
    # the blade exists only in pieces: segments with gaps, some displaced sideways, each with a ghost echo
    z = -0.2
    rng = random.Random(7)
    while z < 1.9:
        L = rng.uniform(0.12, 0.3)
        w = 0.16 * (1 - (z + 0.2) / 2.3) + 0.04
        dx = rng.uniform(-0.03, 0.03) if rng.random() < 0.5 else 0
        prism([(-w + dx, z), (w + dx, z), (w * 0.95 + dx, z + L), (-w * 0.95 + dx, z + L)], 0.04, m=darksteel(0.1, edge=0.8), bev=0.016, angle=25)
        box(0.004, 0.045, L * 0.8, loc=(w + dx + 0.003, 0, z + L / 2), m=vio)
        if rng.random() < 0.6:
            g = prism([(-w, z), (w, z), (w, z + L), (-w, z + L)], 0.01, m=ghost, loc=(rng.choice((-1, 1)) * 0.07, 0.06, 0.02))
        z += L + rng.uniform(0.03, 0.08)
    prism([(-0.05, 1.9), (0.05, 1.9), (0.0, 2.1)], 0.04, m=darksteel(0.1), bev=0.012)


# ================================================================== CUTTERS ==
def axe_head(paintm, edge_m, h=1.0, w=0.45, height=0.42, thick=0.1, spike=True):
    prism([(-0.1, h - 0.03), (0.1, h - 0.03), (0.12, h + height * 0.7), (-0.1, h + height * 0.7)], thick * 1.6, m=paintm, bev=0.02)
    prism([(-0.1, h), (-w, h - height * 0.3), (-w - 0.06, h + height * 0.35), (-w, h + height), (-0.1, h + height * 0.62)], thick, m=paintm, bev=0.035, angle=25)
    prism([(-w + 0.06, h - height * 0.28), (-w, h - height * 0.3), (-w - 0.07, h + height * 0.35), (-w, h + height * 1.01), (-w + 0.06, h + height * 0.98), (-w, h + height * 0.35)],
          thick * 0.5, m=edge_m, bev=0.02, angle=25)
    if spike:
        prism([(0.1, h + 0.05), (0.4, h + 0.17), (0.1, h + 0.28)], thick * 0.85, m=paintm, bev=0.03, angle=25)


@item("cutters/hatchet", (2, 2), diag=38, yaw=-26, elev=15)
def hatchet():
    cyl(0.055, 1.3, loc=(0, 0, 0), m=wood(stain=0.25), v=16)
    wrap(0.058, -0.62, -0.25, tape((0.05, 0.05, 0.05), stain=0.3))
    axe_head(steel(0.5, stain=0.35), steel(0.25, edge=0.9), h=0.5, w=0.36, height=0.33, thick=0.09, spike=False)
    rivet((0, -0.07, 0.62), 0.025, iron(0.5))


@item("cutters/fire_axe", (2, 3), **V2x3)
def fire_axe():
    red = paint((0.40, 0.035, 0.025), 0.45, under=(0.22, 0.13, 0.07), stain=0.3, grime=0.9)
    cyl(0.055, 2.4, m=red, v=20)
    cyl(0.065, 0.55, loc=(0, 0, -0.95), m=rubber(stain=0.2), v=20)
    hp = paint((0.38, 0.035, 0.025), 0.55, stain=0.35)
    axe_head(hp, steel(0.2, stain=0.6, edge=0.9))
    for z in (0.35, 0.42):
        torus(0.06, 0.008, loc=(0, 0, z), m=steel(0.4))
    box(0.2, 0.012, 0.1, loc=(0, -0.06, 0.1), m=M("label", (0.5, 0.45, 0.32), rough=0.9, stain=0.4))


@item("cutters/pneumatic_axe", (2, 3), **V2x3)
def pneumatic_axe():
    cyl(0.06, 2.2, m=steel(0.4), v=16)
    cyl(0.07, 0.5, loc=(0, 0, -0.85), m=rubber(stain=0.25), v=16)
    axe_head(darksteel(0.4, stain=0.4), steel(0.25, edge=0.9), h=0.85, w=0.42, height=0.38, spike=False)
    cyl(0.085, 0.42, loc=(0.24, 0, 1.03), rot=(0, R(90), 0), m=steel(0.4), v=20)       # piston cylinder
    cyl(0.04, 0.2, loc=(0.48, 0, 1.03), rot=(0, R(90), 0), m=steel(0.2, edge=0.9), v=12)
    cyl(0.1, 0.06, loc=(0.46, 0, 1.03), rot=(0, R(90), 0), m=iron(0.5), v=20)
    tube([(0.3, 0, 0.95), (0.25, -0.05, 0.6), (0.12, -0.08, 0.2), (0.1, -0.08, -0.3), (0.1, -0.05, -0.7)], 0.03, m=rubber(stain=0.3), res=8)
    cyl(0.07, 0.04, loc=(0.06, -0.08, -0.2), rot=(R(90), 0, 0), m=steel(0.3), v=20)     # pressure gauge
    cyl(0.055, 0.02, loc=(0.06, -0.1, -0.2), rot=(R(90), 0, 0), m=M("dial", (0.45, 0.42, 0.33), rough=0.6, stain=0.3), v=20)
    for z in (-0.6, 0.0, 0.5):
        torus(0.065, 0.012, loc=(0, 0, z), m=iron(0.5))


@item("cutters/plasma_cutter", (2, 3), **V2x3)
def plasma_cutter():
    body = paint((0.22, 0.20, 0.05), 0.5, stain=0.3)
    cyl(0.07, 1.9, loc=(0, 0, 0), m=steel(0.4), v=16)
    box(0.24, 0.2, 0.6, loc=(0, 0, 0.75), m=body, bev=0.04)
    box(0.04, 0.24, 0.5, loc=(-0.13, 0, 0.75), m=M("hazard", (0.02, 0.02, 0.02), rough=0.6, wear=0.4))
    # crescent nozzle head with a glowing cutting lip
    prism([(-0.1, 1.05), (-0.5, 1.05), (-0.62, 1.3), (-0.5, 1.55), (-0.1, 1.38)], 0.16, m=darksteel(0.35, stain=0.3), bev=0.04)
    prism([(-0.52, 1.07), (-0.6, 1.08), (-0.69, 1.3), (-0.6, 1.53), (-0.52, 1.52), (-0.6, 1.3)], 0.08, m=glow((1.0, 0.42, 0.1), 1.6), bev=0.01)
    prism([(-0.5, 1.1), (-0.53, 1.1), (-0.6, 1.3), (-0.53, 1.5), (-0.5, 1.49), (-0.57, 1.3)], 0.14, m=M("heat", (0.18, 0.08, 0.05), metal=1, rough=0.3, emit=(0.6, 0.2, 0.05), estr=0.6))
    cyl(0.08, 0.5, loc=(0, 0, -0.75), m=rubber(), v=16)
    box(0.06, 0.12, 0.4, loc=(0.16, 0, 0.1), m=rubber(), bev=0.02)                       # fore grip
    tube([(0.1, 0, 0.5), (0.25, -0.05, 0.2), (0.22, -0.06, -0.4), (0.12, -0.04, -1.0)], 0.035, m=rubber(stain=0.25))


@item("cutters/breach_cleaver", (2, 3), **V2x3)
def breach_cleaver():
    cyl(0.07, 2.2, m=darksteel(0.4), v=16)
    cyl(0.08, 0.7, loc=(0, 0, -0.75), m=rubber(stain=0.3), v=16)
    blade = prism([(-0.08, 0.7), (-0.58, 0.62), (-0.62, 1.15), (-0.58, 1.38), (-0.08, 1.35)], 0.13, m=steel(0.45, stain=0.45), bev=0.05, segs=1, angle=25)
    prism([(0.08, 1.0), (0.3, 1.18), (0.42, 1.12), (0.32, 1.02), (0.08, 0.86)], 0.1, m=darksteel(0.5), bev=0.02)  # breach hook
    hz = M("stripe", (0.40, 0.30, 0.04), rough=0.6, wear=0.6, wearcol=(0.3, 0.3, 0.3), stain=0.3)
    for x0 in (-0.22, -0.42):
        prism([(x0, 0.7), (x0 - 0.08, 0.68), (x0 - 0.12, 1.33), (x0 - 0.04, 1.35)], 0.135, m=hz)
    for (x, z) in ((-0.25, 0.85), (-0.45, 1.25), (-0.15, 1.25)):
        rivet((x, -0.07, z), 0.03, iron(0.5))
    boolean(blade, cyl(0.05, 0.4, loc=(-0.6, 0, 0.8), rot=(R(90), 0, 0), v=10))


@item("cutters/rift_cleaver", (2, 3), **V2x3)
def rift_cleaver():
    al = alien(stain=0.15)
    for i in range(14):   # vertebral haft
        z = -1.05 + i * 0.13
        cyl(0.065, 0.085, loc=(0, 0, z), m=al, v=9, smooth=False)
        cyl(0.05, 0.05, loc=(0, 0, z + 0.065), m=sinew(), v=12)
    pts = [(-0.06, 0.6), (-0.42, 0.52), (-0.66, 0.68), (-0.78, 0.98), (-0.7, 1.3), (-0.5, 1.5), (-0.3, 1.42),
           (-0.36, 1.3), (-0.2, 1.36), (-0.06, 1.25)]
    bm = M("riftmetal", (0.05, 0.045, 0.05), metal=1, rough=0.22, edge=1.0, scratch=0.7, stain=0.25, bump=0.6)
    blade = prism(pts, 0.08, m=bm, bev=0.045, segs=1, angle=25)
    for (x, z, r) in ((-0.42, 0.95, 0.07), (-0.55, 1.18, 0.05), (-0.3, 0.75, 0.04)):
        boolean(blade, cyl(r, 0.3, loc=(x, 0, z), rot=(R(90), 0, 0), v=12))
    for k in range(4):
        prism([(0.06, 0.8 + k * 0.14), (0.2, 0.86 + k * 0.14), (0.06, 0.9 + k * 0.14)], 0.05, m=al, bev=0.01)
    crack = M("riftglow", (0.1, 0.02, 0.02), rough=0.3, emit=(0.8, 0.12, 0.06), estr=1.2)
    for (x0, z0, x1, z1) in ((-0.2, 0.7, -0.36, 0.9), (-0.48, 1.03, -0.62, 1.25), (-0.15, 1.05, -0.28, 1.2)):
        L = math.hypot(x1 - x0, z1 - z0)
        box(L, 0.1, 0.012, loc=((x0 + x1) / 2, 0, (z0 + z1) / 2), rot=(0, -math.atan2(z1 - z0, x1 - x0), 0), m=crack)
    cyl(0.1, 0.25, loc=(0, 0, 0.8), m=al, v=7, smooth=False)


# ================================================================= BREAKERS ==
@item("breakers/wrench", (1, 3), **V1x3)
def wrench():
    st = iron(0.6, stain=0.3)
    prism([(-0.06, -1.0), (0.06, -1.0), (0.07, 0.55), (-0.07, 0.55)], 0.11, m=st, bev=0.02)
    box(0.03, 0.12, 1.3, loc=(0, 0, -0.3), m=iron(0.5))
    prism([(-0.08, 0.5), (0.25, 0.5), (0.27, 0.62), (0.05, 0.66), (0.05, 0.95), (-0.08, 0.95)], 0.16, m=st, bev=0.02)  # fixed jaw
    prism([(-0.02, 0.98), (0.3, 1.0), (0.32, 1.12), (-0.02, 1.15)], 0.15, m=st, bev=0.02)                              # hook jaw
    for i in range(5):
        box(0.24, 0.17, 0.015, loc=(0.13, 0, 0.67 + i * 0.03), m=iron(0.7))
    cyl(0.09, 0.16, loc=(0.0, 0, 0.82), m=steel(0.5), v=12)                                                             # adjusting nut
    for z in (0.76, 0.8, 0.84, 0.88):
        torus(0.09, 0.008, loc=(0, 0, z), m=iron(0.6))
    box(0.15, 0.14, 0.45, loc=(0, 0, -0.75), m=paint((0.30, 0.05, 0.03), 0.6, stain=0.3), bev=0.03)


@item("breakers/shock_baton", (1, 3), **V1x3)
def shock_baton():
    body = polymer_black(stain=0.3)
    cyl(0.07, 1.5, loc=(0, 0, 0.1), m=body, v=16)
    cyl(0.08, 0.55, loc=(0, 0, -0.55), m=rubber(stain=0.3), v=16)
    for z in (-0.8, -0.3):
        torus(0.082, 0.012, loc=(0, 0, z), m=steel(0.3))
    box(0.1, 0.12, 0.14, loc=(0.06, -0.04, -0.2), m=M("switch", (0.3, 0.06, 0.03), rough=0.5, wear=0.5))
    cyl(0.09, 0.12, loc=(0, 0, 0.88), m=steel(0.3), v=16)
    for x in (-0.05, 0.05):
        cyl(0.015, 0.2, loc=(x, 0, 1.03), m=steel(0.2, edge=0.9), v=8)
    tube([(-0.05, 0, 1.12), (-0.02, -0.02, 1.15), (0.0, 0.0, 1.1), (0.03, -0.01, 1.16), (0.05, 0, 1.12)], 0.006, m=glow((0.4, 0.7, 1.0), 6))
    box(0.03, 0.01, 0.5, loc=(0, -0.07, 0.4), m=M("ident", (0.4, 0.38, 0.3), rough=0.8, wear=0.6))
    cyl(0.07, 0.06, loc=(0, 0, -0.85), m=steel(0.4), v=16)


@item("breakers/riot_mace", (1, 3), **V1x3)
def riot_mace():
    cyl(0.05, 1.7, loc=(0, 0, -0.1), m=darksteel(0.35), v=16)
    cyl(0.065, 0.55, loc=(0, 0, -0.7), m=rubber(stain=0.25), v=16)
    cyl(0.09, 0.4, loc=(0, 0, 0.85), m=darksteel(0.4, stain=0.45), v=16)
    for a in range(0, 360, 60):  # flanges
        o = prism([(0.0, 0.62), (0.2, 0.7), (0.24, 0.9), (0.18, 1.08), (0.0, 1.1)], 0.04, m=steel(0.45, stain=0.5), bev=0.012)
        o.rotation_euler = (0, 0, R(a))
    cyl(0.07, 0.08, loc=(0, 0, 1.12), m=darksteel(0.4), v=16)
    cyl(0.07, 0.08, loc=(0, 0, -0.98), m=darksteel(0.4), v=16)


@item("breakers/piston_hammer", (1, 3), **V1x3)
def piston_hammer():
    cyl(0.055, 1.8, loc=(0, 0, -0.1), m=steel(0.45), v=16)
    cyl(0.065, 0.55, loc=(0, 0, -0.75), m=rubber(stain=0.3), v=16)
    box(0.42, 0.2, 0.24, loc=(-0.05, 0, 0.88), m=darksteel(0.45, stain=0.4), bev=0.03)
    cyl(0.13, 0.1, loc=(-0.3, 0, 0.88), rot=(0, R(90), 0), m=steel(0.4, edge=0.9), v=20)   # striking face
    cyl(0.08, 0.3, loc=(0.3, 0, 0.88), rot=(0, R(90), 0), m=steel(0.3), v=16)            # recoil piston behind
    cyl(0.045, 0.18, loc=(0.5, 0, 0.88), rot=(0, R(90), 0), m=steel(0.15, edge=0.9), v=12)
    for x in (0.2, 0.28, 0.36):
        torus(0.085, 0.01, loc=(x, 0, 0.88), rot=(0, R(90), 0), m=iron(0.6))
    tube([(0.25, 0, 0.78), (0.15, -0.05, 0.5), (0.06, -0.06, 0.1)], 0.02, m=rubber())


@item("breakers/pile_driver", (2, 3), **V2x3)
def pile_driver():
    cyl(0.07, 2.4, m=steel(0.5), v=16)
    cyl(0.08, 0.7, loc=(0, 0, -0.85), m=rubber(stain=0.3), v=16)
    head = cyl(0.28, 0.75, loc=(0, 0, 1.1), rot=(0, R(90), 0), m=paint((0.40, 0.28, 0.03), 0.55, stain=0.3), v=24)
    for x in (-0.33, 0.33):
        cyl(0.3, 0.08, loc=(x, 0, 1.1), rot=(0, R(90), 0), m=iron(0.6, stain=0.3), v=24)
    for x in (-0.2, 0.0, 0.2):
        cyl(0.285, 0.08, loc=(x, 0, 1.1), rot=(0, R(90), 0), m=M("blk", (0.02, 0.02, 0.02), rough=0.6, wear=0.5, stain=0.2), v=24)
    box(0.2, 0.18, 0.25, loc=(0, 0, 0.78), m=iron(0.6), bev=0.02)


@item("breakers/seismic_maul", (2, 3), **V2x3)
def seismic_maul():
    for i in range(10):
        cyl(0.075, 0.18, loc=(0, 0, -1.0 + i * 0.2), m=alien(stain=0.1), v=8, smooth=False)
        cyl(0.06, 0.05, loc=(0, 0, -0.9 + i * 0.2), m=sinew(), v=12)
    head = box(0.85, 0.4, 0.45, loc=(0, 0, 1.15), m=stone((0.05, 0.05, 0.055), stain=0.0), bev=0.06, segs=3)
    displace(head, 0.04, 0.2, seed=4, sub=3)
    core = ball(0.12, loc=(0, -0.15, 1.15), m=glow((0.9, 0.3, 0.08), 1.6))
    crack = M("crack", (0.12, 0.03, 0.02), rough=0.3, emit=(0.9, 0.3, 0.06), estr=1.3)
    rng = random.Random(3)
    for k in range(7):
        a = rng.uniform(0, 6.28); L = rng.uniform(0.15, 0.32)
        box(L, 0.42, 0.012, loc=(math.cos(a) * L / 2, 0, 1.15 + math.sin(a) * L / 2 * 0.7), rot=(0, -a, 0), m=crack)
    for x in (-0.44, 0.44):
        box(0.06, 0.44, 0.5, loc=(x, 0, 1.15), m=alien(), bev=0.02)


# ================================================================= FIREARMS ==
@item("firearms/flare_pistol", (2, 2), **V2x2G)
def flare_pistol():
    orange = plastic((0.48, 0.15, 0.02), wear=0.35, wearcol=(0.2, 0.18, 0.15), stain=0.2)
    cyl(0.16, 0.85, loc=(0.25, 0, 0.1), rot=(0, R(90), 0), m=orange, v=24)
    cyl(0.12, 0.05, loc=(0.68, 0, 0.1), rot=(0, R(90), 0), m=M("bore", (0.01, 0.01, 0.01), rough=0.6), v=20)
    torus(0.15, 0.02, loc=(0.66, 0, 0.1), rot=(0, R(90), 0), m=orange)
    prism([(-0.25, 0.0), (0.05, 0.0), (0.0, -0.55), (-0.3, -0.5)], 0.18, m=orange, bev=0.04)
    tube([(0.05, 0, -0.05), (0.15, 0, -0.18), (0.05, 0, -0.28), (-0.05, 0, -0.2)], 0.02, m=orange)
    cyl(0.025, 0.12, loc=(0.0, 0, -0.12), rot=(0, R(30), 0), m=polymer_black(), v=8)
    cyl(0.05, 0.12, loc=(-0.22, 0, 0.17), rot=(0, R(60), 0), m=polymer_black(), v=12)
    box(0.2, 0.012, 0.08, loc=(0.25, -0.16, 0.1), m=M("label", (0.5, 0.48, 0.38), rough=0.9, stain=0.5))


@item("firearms/service_pistol", (2, 2), **V2x2G)
def service_pistol():
    sl = darksteel(0.3, wear=0.35, wearcol=(0.35, 0.35, 0.34))
    box(0.9, 0.16, 0.2, loc=(0.18, 0, 0.12), m=sl, bev=0.02)
    for i in range(7):
        box(0.015, 0.17, 0.12, loc=(-0.15 + i * 0.035, 0, 0.15), m=darksteel(0.2))
    box(0.5, 0.15, 0.1, loc=(0.2, 0, -0.02), m=polymer_black(stain=0.2), bev=0.015)
    prism([(-0.25, 0.0), (0.02, 0.0), (-0.03, -0.55), (-0.32, -0.5)], 0.15, m=polymer_black(stain=0.3), bev=0.03)
    tube([(0.02, 0, -0.04), (0.14, 0, -0.16), (0.02, 0, -0.22), (-0.06, 0, -0.14)], 0.018, m=darksteel(0.3))
    box(0.14, 0.12, 0.3, loc=(-0.18, 0, -0.62), m=darksteel(0.3), bev=0.01)        # mag base
    cyl(0.025, 0.1, loc=(0.64, 0, 0.12), rot=(0, R(90), 0), m=M("bore", (0.01, 0.01, 0.01), rough=0.6), v=12)
    box(0.12, 0.17, 0.08, loc=(0.45, 0, -0.08), m=M("light", (0.05, 0.05, 0.05), rough=0.4))


def rifle_body(stock_m, body_m, length=1.6):
    prism([(-0.95, -0.05), (-0.45, 0.05), (-0.45, -0.18), (-0.9, -0.32)], 0.14, m=stock_m, bev=0.03)
    box(0.7, 0.16, 0.22, loc=(-0.1, 0, 0.05), m=body_m, bev=0.025)
    prism([(-0.25, -0.05), (-0.12, -0.05), (-0.18, -0.38), (-0.3, -0.36)], 0.12, m=stock_m, bev=0.02)


@item("firearms/carbine", (2, 3), **V2x3G)
def carbine():
    st = paint((0.20, 0.19, 0.14), 0.45, stain=0.25)
    rifle_body(st, darksteel(0.35))
    cyl(0.035, 0.75, loc=(0.6, 0, 0.08), rot=(0, R(90), 0), m=darksteel(0.4), v=12)
    box(0.42, 0.14, 0.12, loc=(0.42, 0, 0.0), m=st, bev=0.02)
    box(0.12, 0.1, 0.32, loc=(0.0, 0, -0.18), rot=(0, R(-10), 0), m=darksteel(0.3), bev=0.01)
    cyl(0.045, 0.32, loc=(-0.05, 0, 0.23), rot=(0, R(90), 0), m=darksteel(0.3), v=12)   # scope
    cyl(0.05, 0.03, loc=(0.11, 0, 0.23), rot=(0, R(90), 0), m=glass(rough=0.3), v=12)
    tube([(-0.9, 0, -0.1), (-0.6, -0.1, -0.35), (-0.2, -0.1, -0.3), (0.2, -0.09, -0.05)], 0.012, m=M("sling", (0.12, 0.1, 0.07), rough=0.9, stain=0.3))


@item("firearms/scatter_rifle", (2, 3), **V2x3G)
def scatter_rifle():
    wd = wood(stain=0.25)
    rifle_body(wd, iron(0.5))
    cyl(0.055, 0.85, loc=(0.6, 0, 0.12), rot=(0, R(90), 0), m=iron(0.5), v=16)
    cyl(0.045, 0.75, loc=(0.55, 0, -0.01), rot=(0, R(90), 0), m=iron(0.5), v=16)        # tube magazine
    pump = cyl(0.075, 0.3, loc=(0.45, 0, 0.0), rot=(0, R(90), 0), m=wd, v=16, r2=None)
    for x in (0.34, 0.4, 0.46, 0.52, 0.58):
        torus(0.076, 0.01, loc=(x, 0, 0.0), rot=(0, R(90), 0), m=wood())
    cyl(0.06, 0.05, loc=(1.03, 0, 0.12), rot=(0, R(90), 0), m=M("bore", (0.01, 0.01, 0.01)), v=16)
    for i in range(4):
        cyl(0.03, 0.09, loc=(-0.65 + i * 0.07, -0.08, -0.08), m=paint((0.35, 0.05, 0.03), 0.4), v=10)   # shells on the stock


@item("firearms/rail_rifle", (2, 3), **V2x3G)
def rail_rifle():
    rifle_body(polymer_black(stain=0.2), darksteel(0.3))
    for z in (0.16, -0.02):
        box(1.15, 0.05, 0.05, loc=(0.75, 0, z), m=copper(0.35), bev=0.01)
    for x in [0.3 + i * 0.12 for i in range(9)]:
        torus(0.12, 0.022, loc=(x, 0, 0.07), rot=(0, R(90), 0), m=copper(0.4, edge=0.6))
    box(1.1, 0.02, 0.012, loc=(0.75, -0.01, 0.07), m=glow((0.4, 0.75, 1.0), 2.0))
    box(0.25, 0.22, 0.2, loc=(-0.15, 0, 0.27), m=darksteel(0.3), bev=0.02)              # capacitor
    tube([(-0.1, -0.1, 0.25), (0.1, -0.15, 0.25), (0.35, -0.13, 0.15)], 0.02, m=rubber())
    tube([(-0.2, 0.1, 0.25), (0.05, 0.14, 0.3), (0.3, 0.12, 0.2)], 0.02, m=rubber())


@item("firearms/gauss_repeater", (2, 3), **V2x3G)
def gauss_repeater():
    # endgame: a heavy repeater that has been partly overgrown and rebuilt by something
    rifle_body(chitin(), alien())
    cyl(0.07, 1.0, loc=(0.65, 0, 0.08), rot=(0, R(90), 0), m=alien(), v=10, smooth=False)
    for i, x in enumerate([0.3 + i * 0.1 for i in range(9)]):
        torus(0.11 + 0.01 * (i % 2), 0.025, loc=(x, 0, 0.08), rot=(0, R(90), 0), m=bone() if i % 3 == 1 else alien())
    drum = cyl(0.24, 0.16, loc=(-0.1, 0, -0.18), rot=(R(90), 0, 0), m=alien(stain=0.1), v=24)
    for a in range(0, 360, 30):
        ball(0.035, loc=(-0.1 + math.cos(R(a)) * 0.2, -0.09, -0.18 + math.sin(R(a)) * 0.2), m=bone())
    tube([(-0.5, -0.06, 0.15), (-0.2, -0.12, 0.3), (0.2, -0.12, 0.22), (0.5, -0.1, 0.12)], 0.025, m=sinew())
    tube([(-0.6, 0.06, -0.05), (-0.35, 0.12, -0.3), (-0.2, 0.1, -0.35)], 0.022, m=flesh())
    ball(0.035, loc=(1.15, 0, 0.08), m=glow((0.85, 0.25, 0.4), 3))


# =============================================================== PSI-STAVES ==
@item("psi_staves/focus_rod", (1, 3), **V1x3)
def focus_rod():
    cyl(0.045, 2.0, m=steel(0.4), v=16)
    for (z0, z1, ph, col) in ((-0.8, 0.7, 0.0, (0.35, 0.05, 0.03)), (-0.7, 0.8, 2.0, (0.05, 0.12, 0.3)), (-0.5, 0.6, 4.0, (0.3, 0.28, 0.1))):
        helix(0.055, z0, z1, 7, 0.012, M("wire", col, rough=0.4, stain=0.2), phase=ph)
    cyl(0.07, 0.1, loc=(0, 0, 1.0), m=copper(0.5), v=16)
    ball(0.05, loc=(0, 0, 1.08), m=glow((0.6, 0.4, 0.9), 1.5))
    cyl(0.06, 0.4, loc=(0, 0, -0.85), m=tape((0.05, 0.05, 0.05), stain=0.3), v=16)


@item("psi_staves/conduit_staff", (1, 3), **V1x3)
def conduit_staff():
    cyl(0.05, 2.6, m=M("insul", (0.12, 0.10, 0.07), rough=0.7, stain=0.25, grime=0.9), v=16)
    cer = M("ceramic", (0.45, 0.40, 0.32), rough=0.3, coat=0.6, wear=0.3, wearcol=(0.2, 0.18, 0.15), stain=0.2)
    for z in (0.55, 0.75, 0.95, 1.1):
        cyl(0.12 - (z - 0.55) * 0.08, 0.06, loc=(0, 0, z), m=cer, v=24)
        torus(0.12 - (z - 0.55) * 0.08, 0.02, loc=(0, 0, z), m=cer)
    helix(0.085, 0.3, 0.5, 6, 0.012, copper(0.5))
    cyl(0.02, 0.3, loc=(0, 0, 1.35), m=copper(0.5), v=8)
    cyl(0.07, 0.5, loc=(0, 0, -0.9), m=rubber(stain=0.3), v=16)


@item("psi_staves/neural_staff", (1, 3), **V1x3)
def neural_staff():
    cyl(0.05, 2.3, m=plastic((0.45, 0.44, 0.40), stain=0.3), v=16)
    cyl(0.07, 0.15, loc=(0, 0, 0.95), m=steel(0.3), v=16)
    cyl(0.18, 0.42, loc=(0, 0, 1.25), m=glass(rough=0.12, stain=0.3, staincol=(0.2, 0.18, 0.08)), v=32)
    cyl(0.165, 0.3, loc=(0, 0, 1.2), m=M("fluid", (0.25, 0.30, 0.12), rough=0.1, trans=0.6, emit=(0.3, 0.4, 0.15), estr=0.25, grime=0, dirt=0), v=32)
    brain = ball(0.12, loc=(0, 0, 1.25), scale=(1.0, 0.9, 0.8), m=M("tissue", (0.45, 0.33, 0.30), rough=0.35, bump=1.0, bscale=30, coat=0.4, stain=0.3))
    displace(brain, 0.02, 0.04, kind="CLOUDS", seed=2)
    for z in (1.02, 1.48):
        cyl(0.2, 0.06, loc=(0, 0, z), m=steel(0.35), v=32)
    for a in (0, 120, 240):
        cyl(0.012, 0.44, loc=(math.cos(R(a)) * 0.19, math.sin(R(a)) * 0.19, 1.25), m=steel(0.3), v=8)
    tube([(0, 0, 1.12), (0.03, 0, 1.18), (0, 0, 1.22)], 0.01, m=M("nerve", (0.4, 0.3, 0.25), rough=0.4))
    cyl(0.065, 0.45, loc=(0, 0, -0.9), m=polymer_black(), v=16)


@item("psi_staves/resonance_spire", (1, 3), **V1x3)
def resonance_spire():
    cyl(0.045, 2.8, m=darksteel(0.3), v=16)
    for z in (-0.5, 0.0, 0.5):
        torus(0.06, 0.015, loc=(0, 0, z), m=brass(0.45))
    for a in (0, 120, 240):  # prongs holding the crystal
        tube([(0, 0, 1.3), (math.cos(R(a)) * 0.13, math.sin(R(a)) * 0.13, 1.42), (math.cos(R(a)) * 0.1, math.sin(R(a)) * 0.1, 1.62)], 0.018, m=brass(0.4))
    m = M("crys", (0.35, 0.55, 0.65), rough=0.05, trans=0.7, emit=(0.4, 0.7, 0.85), estr=0.8, grime=0.2, dirt=0)
    c = cyl(0.08, 0.3, loc=(0, 0, 1.5), m=m, v=6, smooth=False)
    cyl(0.08, 0.14, loc=(0, 0, 1.72), r2=0.0, m=m, v=6, smooth=False)
    cyl(0.0, 0.08, loc=(0, 0, 1.31), r2=0.08, m=m, v=6, smooth=False)
    for k in (0.1, 0.16):  # vibration ghosting
        torus(0.13 + k, 0.004, loc=(0, 0, 1.5), m=glow((0.4, 0.7, 0.85), 1.0))
    cyl(0.06, 0.5, loc=(0, 0, -1.1), m=leather(stain=0.3), v=16)


@item("psi_staves/choir_staff", (2, 3), **V2x3)
def choir_staff():
    for i in range(16):  # stacked vertebrae bound with iron
        z = -1.2 + i * 0.13
        o = cyl(0.07, 0.09, loc=(0, 0, z), m=bone(stain=0.25), v=12)
        prism([(-0.13, z - 0.02), (0.13, z - 0.02), (0.05, z + 0.04), (-0.05, z + 0.04)], 0.05, m=bone(), loc=(0, 0.04, 0))
        if i % 4 == 0:
            torus(0.075, 0.018, loc=(0, 0, z + 0.06), m=iron(0.6))
    rng = random.Random(5)
    for k in range(7):  # crown of finger bones, uneven and too many joints
        a = R(-70 + k * 23)
        x1, z1 = math.sin(a) * 0.22, 0.95 + math.cos(a) * 0.3
        x2, z2 = math.sin(a) * 0.3 + rng.uniform(-0.05, 0.05), 1.0 + math.cos(a) * 0.55 + rng.uniform(0, 0.1)
        tube([(0, 0, 0.85), (x1, 0, z1), (x2, 0, z2)], 0.03, m=bone(stain=0.3))
        ball(0.035, loc=(x1, 0, z1), m=bone())
    ball(0.11, loc=(0, -0.02, 1.15), m=glow((0.75, 0.15, 0.1), 2.0))
    tube([(-0.25, 0, 1.25), (-0.1, -0.05, 1.32), (0.1, -0.05, 1.3), (0.28, 0, 1.22)], 0.012, m=sinew())
    for z in (0.8, 0.88):
        torus(0.1, 0.022, loc=(0, 0, z), m=iron(0.6))


if __name__ == "__main__":
    run()
