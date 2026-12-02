"""Batch 2 (v2 rebuild): armour as modelled objects (suits, helmets, shields).

blender --background --python armor.py -- [category|slug ...]
Forms are lathed profiles (rolled brims, contoured torsos and limbs), partial-lathe shells for plates
that follow the body, flattened ribbons for straps, square-ring buckles, rivet rows, stretched
displacement for cloth folds, booleans for slits, gouges and impacts. Front faces -Y.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from lib import *  # noqa: F401,F403
from lib import item, run, link
from mats import *  # noqa: F401,F403

R = math.radians
VS = dict(yaw=-14, elev=8)
VH = dict(yaw=-26, elev=16)
VSH = dict(yaw=-22, elev=8)


# =============================================================== toolkit ===
def lathe(profile, m=None, segs=40, a0=0.0, a1=360.0, sy=1.0, loc=(0, 0, 0), rot=(0, 0, 0), solid=0.0, smooth=True, name="lathe"):
    """Spin a (r, z) profile round Z. a0/a1 in degrees (front of the body is 270). sy squashes depth."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    ca, sa = math.cos(R(a0)), math.sin(R(a0))
    vs = [bm.verts.new((r * ca, r * sa, z)) for r, z in profile]
    es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
    full = abs(a1 - a0) >= 359.9
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=R(a1 - a0), steps=segs, use_duplicate=False)
    if full:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for v in bm.verts:
        v.co.y *= sy
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); link(o)
    o.location = loc; o.rotation_euler = rot
    if m is not None:
        o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = smooth
    if solid:
        md = o.modifiers.new("sol", "SOLIDIFY"); md.thickness = solid; md.offset = 1.0
        md2 = o.modifiers.new("bev", "BEVEL"); md2.width = solid * 0.4; md2.segments = 2; md2.limit_method = "ANGLE"
    return o


def orient(o, p0, p1):
    a, b = Vector(p0), Vector(p1)
    o.location = a
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()


def limb(p0, p1, radii, m, segs=24, sy=1.0):
    """Lathed limb from p0 to p1; radii sampled evenly along it (shoulder ... cuff)."""
    L = (Vector(p1) - Vector(p0)).length
    n = len(radii) - 1
    prof = [(0.0, 0.0)] + [(r, L * i / n) for i, r in enumerate(radii)] + [(0.0, L)]
    o = lathe(prof, m, segs=segs, sy=sy, name="limb")
    orient(o, p0, p1)
    return o


def folds(o, strength=0.02, seed=0, vert=0.25, size=0.12, sub=2):
    """Cloth folds: displacement noise stretched along Z."""
    if sub:
        subsurf(o, sub)
    t = bpy.data.textures.new(f"f{random.random()}", "CLOUDS"); t.noise_scale = size; t.noise_depth = 2
    md = o.modifiers.new("fold", "DISPLACE"); md.texture = t; md.strength = strength; md.texture_coords = "OBJECT"
    e = bpy.data.objects.new(f"fe{random.random()}", None); link(e)
    e.location = (seed * 1.3, seed * 0.7, 0); e.scale = (1, 1, 1 / vert)
    md.texture_coords_object = e
    return o


def strap(pts, w, m, t=0.25):
    """A flat ribbon following pts (lying roughly in XZ, facing -Y)."""
    o = tube(pts, w, m=m, res=6)
    o.scale = (1, t, 1)
    return o


def buckle(loc, s, m, rot=(R(90), 0, 0)):
    o = torus(s, s * 0.22, loc=loc, rot=rot, m=m, maj=4, mn=6)
    o.rotation_euler = (rot[0], rot[1] + R(45), rot[2])
    return o


def rivets(pts, r, m):
    for p in pts:
        ball(r, loc=p, scale=(1, 0.6, 1), m=m, seg=12)


# ------------------------------------------------------------- the body ----
TORSO = [(0.0, 1.02), (0.17, 1.02), (0.22, 0.96), (0.42, 0.9), (0.5, 0.8), (0.5, 0.62), (0.44, 0.42), (0.39, 0.25),
         (0.41, 0.08), (0.44, -0.05), (0.40, -0.14), (0.0, -0.16)]
SY = 0.58


def torso_r(z):
    pts = sorted(((zz, r) for r, zz in TORSO if r > 0))
    for (z0, r0), (z1, r1) in zip(pts, pts[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return pts[0][1] if z < pts[0][0] else pts[-1][1]


def plate_on_body(z0, z1, a0, a1, m, off=0.04, thick=0.035, n=6, segs=24, flare=0.0):
    """A plate that follows the torso between heights z0 (top) and z1 and angles a0..a1."""
    prof = [(torso_r(z0 - (z0 - z1) * i / (n - 1)) + off + flare * (i / (n - 1)), z0 - (z0 - z1) * i / (n - 1)) for i in range(n)]
    return lathe(prof, m, segs=segs, a0=a0, a1=a1, sy=SY, solid=thick)


def figure(body, arms=True, legs=True, sleeves=None, legm=None, arm_r=None, leg_r=None, fold=0.018, seed=1):
    o = lathe(TORSO, body, segs=36, sy=SY, name="torso")
    if fold:
        folds(o, fold, seed)
    else:
        subsurf(o, 1)
    parts = {"torso": o}
    for s in (-1, 1):
        if arms:
            sh, el, wr = (s * 0.5, 0, 0.86), (s * 0.66, 0.02, 0.4), (s * 0.74, -0.04, -0.04)
            a = limb(sh, el, arm_r or [0.17, 0.16, 0.14, 0.13], sleeves or body)
            b = limb(el, wr, [0.13, 0.12, 0.11, 0.115], sleeves or body)
            ball(0.165, loc=sh, scale=(1, 0.85, 0.9), m=sleeves or body)
            if fold:
                folds(a, fold, seed + s); folds(b, fold, seed + 2 * s)
            parts[f"arm{s}"] = (sh, el, wr)
        if legs:
            hp, kn, an = (s * 0.21, 0, -0.08), (s * 0.24, -0.02, -0.68), (s * 0.25, 0.0, -1.22)
            a = limb(hp, kn, leg_r or [0.2, 0.19, 0.17, 0.155], legm or body)
            b = limb(kn, an, [0.155, 0.15, 0.13, 0.12], legm or body)
            if fold:
                folds(a, fold, seed + 5 * s); folds(b, fold, seed + 7 * s)
            parts[f"leg{s}"] = (hp, kn, an)
    return parts


def pauldron(s, m, n=3, size=1.0, loc=(0.55, -0.02, 0.95)):
    """Layered shoulder lames: domed caps cascading down and out over the arm."""
    for k in range(n):
        f = size * (1 - 0.1 * k)
        lathe([(0.0, 0.13 * f), (0.13 * f, 0.12 * f), (0.21 * f, 0.07 * f), (0.25 * f, 0.0), (0.26 * f, -0.03 * f)], m, segs=28, sy=0.92,
              loc=(s * (loc[0] + k * 0.06 * size), loc[1], loc[2] - k * 0.11 * size), rot=(0, R(s * (28 + k * 14)), 0), solid=0.03)


def boot(an, m, s):
    o = lathe([(0.0, 0.12), (0.13, 0.12), (0.14, 0.02), (0.15, -0.08), (0.0, -0.08)], m, segs=20, loc=(an[0], an[1] - 0.04, an[2]))
    o.scale = (1.0, 1.5, 1.0)
    box(0.26, 0.42, 0.06, loc=(an[0], an[1] - 0.1, an[2] - 0.1), m=m, bev=0.025)


def glove(wr, m):
    ball(0.1, loc=(wr[0], wr[1], wr[2] - 0.08), scale=(0.85, 0.65, 1.2), m=m)


# ================================================================== SUITS ==
@item("suits/work_coveralls", (2, 3), **VS)
def work_coveralls():
    cv = cloth((0.20, 0.16, 0.10), stain=0.45, staincol=(0.05, 0.02, 0.01))
    P = figure(cv, seed=1)
    ref = M("reflect", (0.42, 0.42, 0.38), rough=0.35, grime=0.9, stain=0.3, var=0.4)
    plate_on_body(0.33, 0.27, 0, 360, ref, off=0.02, thick=0.01, n=2, segs=36)            # reflective band
    for s in (-1, 1):
        hp, kn, an = P[f"leg{s}"]
        sh, el, wr = P[f"arm{s}"]
        lathe([(0.17, 0.03), (0.17, -0.03)], ref, segs=24, loc=(kn[0], kn[1], kn[2] - 0.25))
        lathe([(0.145, 0.02), (0.145, -0.02)], ref, segs=24, loc=(wr[0], wr[1], wr[2] + 0.18))
        torus(0.12, 0.03, loc=(wr[0], wr[1], wr[2] + 0.04), m=cv)                         # rolled cuff
        boot(an, rubber(stain=0.3), s)
        glove(wr, M("glove", (0.12, 0.09, 0.05), rough=0.8, stain=0.4, bump=1.2))
        box(0.2, 0.06, 0.2, loc=(kn[0], kn[1] - 0.14, kn[2]), m=cv, bev=0.03)             # knee patch
        box(0.2, 0.08, 0.2, loc=(s * 0.2, -0.27, 0.6), m=cv, bev=0.025)                   # chest pocket
        box(0.22, 0.09, 0.07, loc=(s * 0.2, -0.29, 0.69), m=cv, bev=0.02)                 # flap
        ball(0.018, loc=(s * 0.2, -0.33, 0.67), m=steel(0.4))
    tube([(0, -0.29, 0.95), (0.0, -0.3, 0.6), (0.0, -0.27, 0.1)], 0.012, m=steel(0.5))     # zip
    strap([(-0.3, -0.25, 0.02), (0, -0.27, 0.0), (0.3, -0.25, 0.02)], 0.05, M("belt", (0.07, 0.05, 0.03), rough=0.7))
    buckle((0, -0.3, 0.01), 0.05, steel(0.4))
    lathe([(0.19, 0.95), (0.26, 1.0), (0.3, 1.06)], cv, segs=24, a0=200, a1=340, sy=SY, solid=0.02)   # collar
    box(0.16, 0.03, 0.08, loc=(0.2, -0.31, 0.8), m=M("patch", (0.35, 0.33, 0.27), rough=0.9, stain=0.4))


@item("suits/padded_jumpsuit", (2, 3), **VS)
def padded_jumpsuit():
    od = cloth((0.12, 0.13, 0.08), stain=0.3, bump=1.4)
    P = figure(od, seed=2, fold=0.03, arm_r=[0.18, 0.17, 0.15, 0.14], leg_r=[0.21, 0.2, 0.18, 0.16])
    seam = M("seam", (0.035, 0.04, 0.025), rough=0.9)
    for z in (0.75, 0.55, 0.35, 0.15):   # sewn quilt lines across the chest and belly
        plate_on_body(z + 0.006, z - 0.006, 200, 340, seam, off=0.035, thick=0.004, n=2)
    for s_ in (-1, 1):
        sh, el, wr = P[f"arm{s_}"]; hp, kn, an = P[f"leg{s_}"]
        torus(0.13, 0.035, loc=(wr[0], wr[1], wr[2] + 0.03), m=rubber())                    # elastic cuff
        boot(an, M("boot", (0.05, 0.045, 0.035), rough=0.6, stain=0.2), s_)
        glove(wr, leather())
        box(0.2, 0.08, 0.26, loc=(s_ * 0.3, -0.16, -0.42), m=od, bev=0.03, segs=3)            # thigh pocket
        box(0.21, 0.09, 0.07, loc=(s_ * 0.3, -0.17, -0.28), m=od, bev=0.02)
    torus(0.24, 0.07, loc=(0, 0, 0.98), m=M("fur", (0.17, 0.14, 0.10), rough=1.0, bump=2.0, bscale=90, grime=0.9))
    hn = M("harness", (0.06, 0.055, 0.04), rough=0.75, stain=0.2)
    for s_ in (-1, 1):
        strap([(s_ * 0.3, -0.28, 0.85), (s_ * 0.18, -0.32, 0.45), (s_ * 0.12, -0.3, 0.05)], 0.05, hn)
        strap([(s_ * 0.12, -0.3, 0.05), (s_ * 0.2, -0.2, -0.12), (s_ * 0.32, -0.05, -0.2)], 0.045, hn)
    buckle((0, -0.34, 0.4), 0.07, steel(0.4))
    tube([(0.05, -0.3, 0.98), (0.06, -0.31, 0.6), (0.05, -0.28, -0.05)], 0.012, m=steel(0.5))
    box(0.16, 0.03, 0.1, loc=(-0.25, -0.31, 0.72), m=M("flag", (0.32, 0.08, 0.04), rough=0.8, wear=0.5))
    box(0.15, 0.06, 0.14, loc=(0.24, -0.3, 0.58), m=od, bev=0.02)


@item("suits/flak_vest", (2, 3), yaw=-16, elev=10, fill=0.82)
def flak_vest():
    vest = cloth((0.15, 0.16, 0.11), stain=0.35, bump=1.2)
    o = lathe([(0.0, 0.98), (0.24, 0.96), (0.46, 0.86), (0.52, 0.7), (0.5, 0.45), (0.46, 0.2), (0.47, 0.0), (0.0, -0.02)], vest, segs=36, sy=0.62)
    folds(o, 0.012, 3, sub=2)
    boolean(o, prism([(-0.16, 1.1), (0.16, 1.1), (0.0, 0.62)], 2.0))                             # V neck
    for s in (-1, 1):
        boolean(o, ball(0.22, loc=(s * 0.52, 0, 0.74), scale=(0.8, 2, 1.1)))                    # arm holes
    pl = M("plate", (0.12, 0.13, 0.09), rough=0.6, wear=0.4, wearcol=(0.28, 0.28, 0.26), stain=0.3)
    plate_on_body(0.66, 0.28, 235, 305, pl, off=0.07, thick=0.06, n=5)                          # trauma plate pocket
    web = M("web", (0.07, 0.07, 0.05), rough=0.8)
    for z in (0.22, 0.14, 0.06):                                                                 # MOLLE rows
        plate_on_body(z + 0.02, z - 0.02, 215, 325, web, off=0.065, thick=0.012, n=2)
    for x in (-0.27, 0.0, 0.27):                                                                 # magazine pouches
        box(0.2, 0.12, 0.26, loc=(x, -0.33, 0.03), m=vest, bev=0.035, segs=3)
        box(0.22, 0.13, 0.07, loc=(x, -0.34, 0.15), m=vest, bev=0.025)
        ball(0.02, loc=(x, -0.41, 0.14), m=M("snap", (0.04, 0.04, 0.04), rough=0.4))
    for s in (-1, 1):
        lathe([(0.2, 0.0), (0.24, 0.06), (0.2, 0.12)], vest, segs=16, a0=0, a1=180, loc=(s * 0.32, 0, 0.9), rot=(0, 0, R(90)), solid=0.04)
        strap([(s * 0.47, -0.2, 0.35), (s * 0.5, -0.1, 0.2), (s * 0.48, 0.0, 0.05)], 0.045, web)
        buckle((s * 0.49, -0.17, 0.27), 0.05, M("clip", (0.03, 0.03, 0.03), rough=0.4))
    for (x, z) in ((0.12, 0.55), (-0.1, 0.4)):  # rounds stopped in the plate
        cyl(0.025, 0.05, loc=(x, -0.37, z), rot=(R(90), 0, 0), m=steel(0.2, edge=1.0), v=10)
        torus(0.04, 0.012, loc=(x, -0.36, z), rot=(R(90), 0, 0), m=pl)
    box(0.24, 0.02, 0.06, loc=(0.0, -0.37, 0.5), m=M("stencil", (0.4, 0.38, 0.3), rough=0.7, wear=0.6))


@item("suits/survey_suit", (2, 3), **VS)
def survey_suit():
    su = cloth((0.28, 0.25, 0.18), stain=0.35)
    P = figure(su, seed=5)
    hn = M("harness", (0.065, 0.06, 0.045), rough=0.75, stain=0.2)
    for s in (-1, 1):
        strap([(s * 0.25, -0.28, 0.95), (s * 0.2, -0.31, 0.5), (s * 0.18, -0.28, 0.05)], 0.045, hn)
        hp, kn, an = P[f"leg{s}"]; sh, el, wr = P[f"arm{s}"]
        for z in (0.0, -0.3):
            box(0.17, 0.12, 0.2, loc=(s * 0.4, -0.2, z), m=su, bev=0.03, segs=3)
            box(0.18, 0.13, 0.06, loc=(s * 0.4, -0.21, z + 0.1), m=su, bev=0.02)
        lathe([(0.19, 0.12), (0.21, 0.05), (0.21, -0.05), (0.19, -0.12)], rubber(stain=0.3), segs=20, a0=200, a1=340, loc=kn, solid=0.03)
        boot(an, rubber(stain=0.25), s)
        glove(wr, rubber())
    strap([(-0.42, -0.26, 0.0), (0, -0.28, -0.02), (0.42, -0.26, 0.0)], 0.06, hn)
    buckle((0, -0.31, -0.02), 0.06, steel(0.35))
    box(0.32, 0.14, 0.22, loc=(0, -0.34, 0.55), m=plastic((0.30, 0.28, 0.2), stain=0.3), bev=0.04, segs=3)   # chest unit
    box(0.14, 0.02, 0.06, loc=(-0.05, -0.42, 0.58), m=glow((0.9, 0.55, 0.1), 1.0))
    torus(0.24, 0.05, loc=(0, 0, 0.99), m=steel(0.4))
    lathe([(0.2, 0.98), (0.26, 1.05), (0.24, 1.15)], su, segs=24, sy=SY, solid=0.02)                          # hood collar
    tube([(0.12, -0.38, 0.48), (0.35, -0.3, 0.35), (0.48, -0.15, 0.1), (0.45, 0.05, -0.1)], 0.025, m=rubber(stain=0.3))
    tube([(-0.1, -0.3, 0.9), (-0.32, -0.2, 0.85), (-0.45, 0.0, 0.7)], 0.02, m=rubber())


@item("suits/hardsuit", (2, 3), **VS)
def hardsuit():
    sh = M("shell", (0.40, 0.39, 0.34), rough=0.45, wear=0.4, wearcol=(0.17, 0.17, 0.16), stain=0.35, grime=0.95)
    bel = rubber(stain=0.2)
    t = lathe([(0.0, 1.0), (0.26, 0.98), (0.5, 0.86), (0.55, 0.65), (0.5, 0.4), (0.44, 0.2), (0.0, 0.18)], sh, segs=40, sy=0.66)
    subsurf(t, 1)
    boolean(t, box(0.025, 0.5, 0.36, loc=(0.22, -0.32, 0.36), rot=(0, R(22), 0)))                  # a long gouge across the shell
    lathe([(0.0, 0.2), (0.41, 0.2), (0.43, 0.13), (0.41, 0.06), (0.43, -0.01), (0.41, -0.08), (0.0, -0.08)], bel, segs=32, sy=0.66)
    lathe([(0.0, -0.06), (0.44, -0.06), (0.46, -0.16), (0.0, -0.2)], sh, segs=32, sy=0.66)

    def bellows(p0, p1, r, n=5):
        L = (Vector(p1) - Vector(p0)).length
        prof = [(0, 0)] + [(r * (1.0 if i % 2 else 0.86), L * i / (n * 2)) for i in range(n * 2 + 1)] + [(0, L)]
        o = lathe(prof, bel, segs=20, name="bellows"); orient(o, p0, p1)
    for s in (-1, 1):
        lathe([(0.0, 0.2), (0.22, 0.15), (0.26, 0.0), (0.22, -0.12), (0.0, -0.14)], sh, segs=24, loc=(s * 0.55, 0, 0.82))
        bellows((s * 0.6, 0, 0.7), (s * 0.68, 0.02, 0.42), 0.15)
        limb((s * 0.68, 0.02, 0.42), (s * 0.73, -0.02, 0.15), [0.15, 0.16, 0.15], sh)
        bellows((s * 0.73, -0.02, 0.15), (s * 0.76, -0.04, -0.02), 0.13, 3)
        ball(0.12, loc=(s * 0.77, -0.05, -0.12), scale=(0.9, 0.75, 1.1), m=sh)
        limb((s * 0.21, 0, -0.15), (s * 0.24, -0.02, -0.5), [0.21, 0.22, 0.2], sh)
        bellows((s * 0.24, -0.02, -0.5), (s * 0.25, -0.02, -0.78), 0.18, 4)
        limb((s * 0.25, -0.02, -0.78), (s * 0.26, 0, -1.16), [0.18, 0.19, 0.17], sh)
        boot((s * 0.26, 0, -1.22), sh, s)
    torus(0.3, 0.07, loc=(0, 0, 0.99), m=steel(0.4))
    lathe([(0.28, 1.0), (0.33, 1.06), (0.3, 1.1)], steel(0.4), segs=32)
    box(0.42, 0.16, 0.28, loc=(0, -0.36, 0.55), m=plastic((0.12, 0.12, 0.11), stain=0.2), bev=0.05, segs=3)
    for i, c in enumerate(((0.8, 0.1, 0.05), (0.9, 0.6, 0.1), (0.1, 0.3, 0.1))):
        box(0.05, 0.02, 0.05, loc=(-0.1 + i * 0.1, -0.45, 0.6), m=glow(c, 1.2))
    for s in (-1, 1):
        tube([(s * 0.18, -0.4, 0.45), (s * 0.4, -0.36, 0.3), (s * 0.44, -0.3, 0.05)], 0.03, m=rubber(stain=0.3))
    rivets([(x, -0.4, z) for x in (-0.32, 0.32) for z in (0.3, 0.75)], 0.025, steel(0.3))


@item("suits/riot_armor", (2, 3), **VS)
def riot_armor():
    pl = polymer_black(stain=0.3)
    sh = cloth((0.045, 0.045, 0.045), bump=1.0)
    P = figure(sh, seed=7, fold=0.012)
    plate_on_body(0.9, 0.48, 205, 335, pl, off=0.07, thick=0.06, n=6)                      # chest plate
    tube([(0, -0.37, 0.88), (0, -0.39, 0.7), (0, -0.37, 0.5)], 0.02, m=pl)                # its ridge
    for i in range(4):                                                                        # overlapping abdominal lames
        z = 0.44 - i * 0.12
        plate_on_body(z, z - 0.15, 215 - i * 2, 325 + i * 2, pl, off=0.06 + 0.012 * (3 - i), thick=0.035, n=3)
    st = M("strap", (0.05, 0.045, 0.04), rough=0.75)
    for s in (-1, 1):
        sh_, el, wr = P[f"arm{s}"]; hp, kn, an = P[f"leg{s}"]
        pauldron(s, pl, 3, 1.0)
        o = lathe([(0.15, 0.0), (0.16, 0.18), (0.15, 0.36)], pl, segs=20, a0=190, a1=350, solid=0.03); orient(o, wr, el)  # vambrace
        o = lathe([(0.21, 0.0), (0.23, 0.22), (0.21, 0.44)], pl, segs=20, a0=200, a1=340, solid=0.035); orient(o, kn, hp)  # thigh
        o = lathe([(0.17, 0.0), (0.18, 0.26), (0.16, 0.48)], pl, segs=20, a0=195, a1=345, solid=0.035); orient(o, an, kn)  # shin
        ball(0.12, loc=(kn[0], kn[1] - 0.12, kn[2]), scale=(1, 0.7, 1), m=pl)
        boot(an, pl, s)
        glove(wr, pl)
        strap([(s * 0.5, -0.1, 0.55), (s * 0.48, -0.22, 0.45)], 0.03, st)
        buckle((s * 0.48, -0.25, 0.47), 0.035, steel(0.3))
    box(0.36, 0.02, 0.06, loc=(0, -0.43, 0.72), m=M("stencil", (0.42, 0.40, 0.33), rough=0.7, wear=0.6))
    for (x, z) in ((0.2, 0.62), (-0.24, 0.78), (0.06, 0.3)):
        ball(0.035, loc=(x, -0.43, z), scale=(1, 0.3, 1), m=M("splat", (0.06, 0.008, 0.006), rough=0.3))


@item("suits/assault_exoframe", (2, 3), **VS)
def assault_exoframe():
    sh = cloth((0.06, 0.06, 0.05), stain=0.3)
    P = figure(sh, seed=8, fold=0.012, arm_r=[0.14, 0.13, 0.12, 0.11], leg_r=[0.17, 0.16, 0.15, 0.14])
    fr = darksteel(0.4, stain=0.3)
    pl = paint((0.15, 0.16, 0.12), 0.5, stain=0.35)
    plate_on_body(0.92, 0.4, 210, 330, pl, off=0.07, thick=0.06, n=6)

    def piston(p0, p1, r):
        a, b = Vector(p0), Vector(p1); mid = a.lerp(b, 0.55)
        o = cyl(r, (mid - a).length, m=fr, v=14)
        o.location = a.lerp(mid, 0.5); o.rotation_euler = (mid - a).to_track_quat("Z", "Y").to_euler()
        o2 = cyl(r * 0.55, (b - mid).length + 0.05, m=steel(0.15, edge=0.9), v=10)
        o2.location = mid.lerp(b, 0.5); o2.rotation_euler = (b - mid).to_track_quat("Z", "Y").to_euler()

    def joint(p, r):
        lathe([(0, 0.05), (r, 0.05), (r * 1.1, 0.0), (r, -0.05), (0, -0.05)], fr, segs=20, loc=p, rot=(0, R(90), 0))
    for s in (-1, 1):
        sh_, el, wr = P[f"arm{s}"]; hp, kn, an = P[f"leg{s}"]
        off = Vector((s * 0.1, -0.12, 0))
        piston(Vector(sh_) + off, Vector(el) + off, 0.045); piston(Vector(el) + off, Vector(wr) + off, 0.04)
        piston(Vector(hp) + off, Vector(kn) + off, 0.055); piston(Vector(kn) + off, Vector(an) + off, 0.05)
        for p, r in ((sh_, 0.11), (el, 0.08), (hp, 0.1), (kn, 0.09)):
            joint(Vector(p) + off, r)
        pauldron(s, pl, 2, 1.1)
        boot(an, fr, s)
        glove(wr, fr)
        tube([Vector(sh_) + off + Vector((0, 0, -0.05)), Vector((s * 0.4, -0.35, 0.5)), Vector((s * 0.25, -0.38, 0.2))], 0.02, m=rubber())
    box(0.24, 0.12, 0.2, loc=(0, -0.42, 0.32), m=fr, bev=0.04)
    ball(0.035, loc=(0, -0.49, 0.33), m=glow((0.9, 0.3, 0.1), 1.2))
    fl = flesh(stain=0.3)  # something has started to grow in the joints
    for p in ((-0.34, -0.17, -0.1), (0.78, -0.14, 0.4), (0.33, -0.16, -0.68)):
        for k in range(4):
            ball(0.03 + k * 0.008, loc=(p[0] + math.sin(k * 2) * 0.04, p[1], p[2] + math.cos(k * 2) * 0.04), m=fl)


@item("suits/void_plate", (2, 3), **VS)
def void_plate():
    un = flesh(stain=0.2)
    P = figure(un, seed=9, fold=0.02)
    al = alien((0.03, 0.028, 0.035), stain=0.15)
    seam = glow((0.45, 0.2, 0.7), 0.4)
    rng = random.Random(9)
    for i in range(7):  # irregular overlapping carapace lames; they do not quite agree on a centre
        z = 0.92 - i * 0.14
        a0 = 205 + rng.uniform(-8, 8); a1 = 335 + rng.uniform(-8, 8)
        o = plate_on_body(z, z - 0.19, a0, a1, al, off=0.05 + 0.01 * (i % 2), thick=0.04, n=4, flare=0.03)
        displace(o, 0.015, 0.15, seed=i, sub=1)
        plate_on_body(z - 0.16, z - 0.175, a0 + 6, a1 - 6, seam, off=0.045, thick=0.005, n=2)
    for s in (-1, 1):
        sh_, el, wr = P[f"arm{s}"]; hp, kn, an = P[f"leg{s}"]
        big = 1.25 if s < 0 else 1.0   # one pauldron grown larger than the other
        pauldron(s, al, 4, big)
        for (a, b, r) in ((el, wr, 0.15), (hp, kn, 0.22), (kn, an, 0.18)):
            for k in range(3):
                o = lathe([(r, 0.0), (r * 1.08, 0.08), (r, 0.16)], al, segs=20, a0=190, a1=350, solid=0.03)
                orient(o, Vector(b).lerp(Vector(a), k / 3), a)
        if s < 0:
            for k in range(3):
                cyl(0.025, 0.2, loc=(s * (0.6 + k * 0.08), -0.05, 1.08 + k * 0.03), rot=(0, R(-30 - k * 10), 0), r2=0.0, m=bone(), v=8)
        boot(an, al, s)
    for x in (-0.1, 0.1):
        tube([(x, -0.38, 0.98), (x * 1.6, -0.42, 0.6), (x * 1.2, -0.42, 0.2)], 0.018, m=bone())


# ================================================================ HELMETS ==
def hard_shell(m):
    prof = [(0.0, 0.64), (0.2, 0.62), (0.38, 0.55), (0.5, 0.42), (0.57, 0.26), (0.6, 0.1), (0.62, 0.03), (0.7, 0.0),
            (0.84, -0.03), (0.88, -0.01), (0.86, 0.02), (0.72, 0.04), (0.6, 0.05)]
    o = lathe(prof, m, segs=48, sy=1.12)
    o.modifiers.new("sol", "SOLIDIFY").thickness = 0.025
    for v in o.data.vertices:  # long peak at the front, short brim behind
        r = math.hypot(v.co.x, v.co.y)
        if r > 0.62:
            k = (r - 0.62) / 0.26
            if v.co.y < 0:
                v.co.y *= 1 + 0.55 * k * (-v.co.y / r)
            else:
                v.co.y *= 1 - 0.35 * k * (v.co.y / r)
    subsurf(o, 1)
    for x in (-0.16, 0.0, 0.16):  # moulded crown ribs
        tube([(x * 0.6, -0.55, 0.38), (x, -0.25, 0.6), (x, 0.25, 0.6), (x * 0.6, 0.55, 0.38)], 0.035 if x == 0 else 0.022, m=m)
    return o


def chin_strap(m):
    return strap([(-0.6, -0.1, 0.02), (-0.42, -0.4, -0.3), (0, -0.48, -0.42), (0.42, -0.4, -0.3), (0.6, -0.1, 0.02)], 0.03, m, t=0.5)


@item("helmets/hard_hat", (2, 2), **VH)
def hard_hat():
    y = paint((0.52, 0.36, 0.04), 0.4, under=(0.12, 0.12, 0.11), stain=0.35, grime=0.95)
    o = hard_shell(y)
    dent(o, (0.32, -0.38, 0.42), 0.22, 0.07, sub=1)
    boolean(o, prism([(-0.04, 0.6), (0.02, 0.42), (-0.02, 0.3), (0.03, 0.15), (0.05, 0.15), (0.0, 0.3), (0.04, 0.42), (-0.02, 0.6)], 2.0, loc=(-0.28, 0, 0)))
    chin_strap(M("strap", (0.06, 0.05, 0.04), rough=0.8, stain=0.3))
    buckle((0.32, -0.45, -0.34), 0.04, plastic((0.05, 0.05, 0.05)))
    box(0.12, 0.05, 0.08, loc=(0, -0.62, 0.3), rot=(R(-30), 0, 0), m=plastic((0.05, 0.05, 0.05)), bev=0.015)  # empty lamp clip


@item("helmets/mining_helmet", (2, 2), **VH)
def mining_helmet():
    y = paint((0.36, 0.34, 0.28), 0.45, under=(0.12, 0.12, 0.11), stain=0.4, grime=0.95)
    o = hard_shell(y)
    dent(o, (-0.35, -0.3, 0.38), 0.2, 0.06, sub=1)
    box(0.18, 0.08, 0.16, loc=(0, -0.62, 0.3), rot=(R(-30), 0, 0), m=steel(0.4), bev=0.02)
    lathe([(0.0, 0.0), (0.08, 0.0), (0.15, 0.06), (0.17, 0.16), (0.16, 0.18)], steel(0.45), segs=28, loc=(0, -0.7, 0.33), rot=(R(78), 0, 0), solid=0.015)
    cyl(0.14, 0.02, loc=(0, -0.86, 0.35), rot=(R(78), 0, 0), m=glass(rough=0.25), v=28)
    cyl(0.1, 0.02, loc=(0, -0.85, 0.35), rot=(R(78), 0, 0), m=glow((1.0, 0.75, 0.4), 1.6), v=20)
    tube([(0.1, -0.62, 0.22), (0.45, -0.45, 0.15), (0.66, 0.0, 0.1), (0.72, 0.4, -0.2)], 0.025, m=rubber(stain=0.3))
    box(0.36, 0.14, 0.24, loc=(0.48, 0.58, -0.22), rot=(0, 0, R(-30)), m=paint((0.15, 0.13, 0.05), 0.5), bev=0.03)
    chin_strap(M("strap", (0.06, 0.05, 0.04), rough=0.8))


def open_helm(m, lower=-0.05):
    o = lathe([(0.0, 0.66), (0.24, 0.63), (0.44, 0.52), (0.56, 0.32), (0.6, 0.1), (0.6, lower), (0.62, lower - 0.03)], m, segs=48, sy=1.1)
    o.modifiers.new("sol", "SOLIDIFY").thickness = 0.035
    subsurf(o, 1)
    return o


@item("helmets/visor", (2, 2), **VH)
def visor():
    sh = M("shell", (0.23, 0.24, 0.22), rough=0.5, wear=0.4, wearcol=(0.38, 0.38, 0.36), stain=0.3)
    o = open_helm(sh, lower=-0.3)
    fc = box(0.98, 0.9, 0.62, loc=(0, -0.58, -0.08), m=None, bev=0.12, segs=3)                         # wide faceplate opening, brow to jaw
    boolean(o, fc)
    lathe([(0.0, 0.24), (0.5, 0.22), (0.56, 0.0), (0.5, -0.28), (0.0, -0.3)], M("liner", (0.03, 0.025, 0.02), rough=0.9, bump=1.2),
          segs=24, a0=200, a1=340, sy=1.0, loc=(0, 0.06, 0))                                            # dark padded interior seen through it
    torus(0.6, 0.035, loc=(0, 0, -0.32), m=M("trim", (0.04, 0.04, 0.04), rough=0.6), maj=48, mn=8).scale = (1, 1.1, 1)
    lathe([(0.0, 0.64), (0.3, 0.6), (0.52, 0.45), (0.64, 0.25), (0.67, 0.05)], M("visor", (0.05, 0.04, 0.025), rough=0.06, metal=0.6, coat=1, stain=0.25, grime=0.4),
          segs=24, a0=222, a1=318, sy=1.12, solid=0.025, rot=(R(-22), 0, 0), loc=(0, 0.02, 0.1))
    for s in (-1, 1):
        lathe([(0, 0.04), (0.08, 0.04), (0.09, 0), (0.08, -0.04), (0, -0.04)], steel(0.4), segs=20, loc=(s * 0.62, -0.05, 0.22), rot=(0, R(90), 0))
    torus(0.52, 0.06, loc=(0, -0.03, -0.24), m=leather(stain=0.3), maj=40, mn=10).scale = (1, 1.12, 0.8)
    strap([(-0.6, -0.05, -0.2), (-0.36, -0.36, -0.55), (0, -0.44, -0.66), (0.36, -0.36, -0.55), (0.6, -0.05, -0.2)], 0.03, leather(), t=0.5)
    buckle((-0.36, -0.4, -0.56), 0.04, steel(0.4))


@item("helmets/combat_helmet", (2, 2), **VH)
def combat_helmet():
    sh = polymer_black(stain=0.3)
    o = lathe([(0.0, 0.64), (0.25, 0.61), (0.45, 0.5), (0.57, 0.3), (0.62, 0.05), (0.66, -0.2), (0.68, -0.32)], sh, segs=48, sy=1.08)
    o.modifiers.new("sol", "SOLIDIFY").thickness = 0.04
    subsurf(o, 1)
    boolean(o, ball(0.48, loc=(0, -0.62, -0.18), scale=(1.0, 1.0, 0.75)))
    torus(0.67, 0.03, loc=(0, 0, -0.32), m=rubber(), maj=48, mn=8).scale = (1, 1.08, 1)
    st = darksteel(0.3)
    for x in (-0.26, -0.09, 0.09, 0.26):  # face cage bars, bent to the face
        tube([(x * 1.5, -0.5, 0.12), (x * 1.1, -0.72, -0.06), (x * 0.85, -0.7, -0.3), (x * 0.7, -0.55, -0.45)], 0.022, m=st)
    for z, w in ((0.0, 0.5), (-0.28, 0.42)):
        tube([(-w, -0.45, z + 0.05), (-w * 0.5, -0.7, z), (w * 0.5, -0.7, z), (w, -0.45, z + 0.05)], 0.022, m=st)
    for s in (-1, 1):
        lathe([(0, 0.05), (0.07, 0.05), (0.08, 0), (0.07, -0.05), (0, -0.05)], st, segs=16, loc=(s * 0.62, -0.32, 0.02), rot=(0, R(90), 0))
        box(0.06, 0.3, 0.08, loc=(s * 0.64, 0.0, 0.12), m=st, bev=0.015)                                   # accessory rail
    box(0.28, 0.02, 0.07, loc=(0, -0.64, 0.4), rot=(R(-42), 0, 0), m=M("stencil", (0.45, 0.42, 0.35), rough=0.7, wear=0.5))
    boolean(o, box(0.02, 0.5, 0.3, loc=(-0.3, -0.35, 0.42), rot=(R(30), R(25), 0)))                        # a gouge through the shell


@item("helmets/sealed_helm", (2, 2), **VH)
def sealed_helm():
    sh = M("shell", (0.38, 0.37, 0.33), rough=0.45, wear=0.45, wearcol=(0.17, 0.17, 0.16), stain=0.3, grime=0.95)
    o = lathe([(0.0, 0.66), (0.28, 0.62), (0.5, 0.48), (0.62, 0.25), (0.64, 0.0), (0.6, -0.25), (0.52, -0.42), (0.5, -0.5)], sh, segs=48)
    o.modifiers.new("sol", "SOLIDIFY").thickness = 0.04
    subsurf(o, 1)
    boolean(o, ball(0.5, loc=(0, -0.55, 0.02), scale=(0.95, 1.0, 0.8)))
    lathe([(0.0, 0.62), (0.28, 0.58), (0.5, 0.44), (0.6, 0.22), (0.62, 0.0), (0.58, -0.22)],
          M("faceplate", (0.03, 0.035, 0.03), rough=0.05, metal=0.4, coat=1.0, grime=0.3, stain=0.35, staincol=(0.12, 0.02, 0.015)),
          segs=24, a0=222, a1=318, solid=0.01, loc=(0, 0.02, 0.02))
    torus(0.42, 0.035, loc=(0, -0.5, 0.03), rot=(R(90), 0, 0), m=steel(0.35), maj=48, mn=8).scale = (1.0, 1.0, 0.84)
    for k in range(3):
        lathe([(0.5 + k * 0.01, -0.48 - k * 0.06), (0.52 + k * 0.01, -0.51 - k * 0.06)], steel(0.4), segs=40)
    lathe([(0.0, -0.66), (0.52, -0.66), (0.54, -0.68), (0.0, -0.7)], steel(0.45), segs=40)
    for s in (-1, 1):
        lathe([(0, 0.06), (0.1, 0.06), (0.11, 0), (0.1, -0.06), (0, -0.06)], darksteel(0.3), segs=20, loc=(s * 0.64, 0.0, -0.1), rot=(0, R(90), 0))
        ball(0.04, loc=(s * 0.42, -0.48, 0.42), m=glow((0.9, 0.6, 0.2), 0.8))
    tube([(0.6, 0.05, -0.25), (0.75, 0.2, -0.45), (0.6, 0.45, -0.6)], 0.035, m=rubber(stain=0.3))
    ink = M("crack", (0.55, 0.57, 0.55), rough=0.3)
    for pts in ([(-0.05, -0.62, 0.25), (0.05, -0.64, 0.1), (0.0, -0.64, -0.05), (0.12, -0.62, -0.18)], [(0.05, -0.64, 0.1), (0.2, -0.6, 0.15)]):
        tube(pts, 0.006, m=ink)


@item("helmets/exo_helm", (2, 2), **VH)
def exo_helm():
    pl = paint((0.15, 0.16, 0.12), 0.5, stain=0.35)
    o = lathe([(0.0, 0.62), (0.3, 0.6), (0.5, 0.48), (0.58, 0.25), (0.6, 0.0), (0.55, -0.25), (0.45, -0.42)], pl, segs=12, sy=1.1, smooth=False)
    o.modifiers.new("sol", "SOLIDIFY").thickness = 0.05
    bevel(o, 0.02, 2, 25)
    boolean(o, box(0.75, 0.6, 0.09, loc=(0, -0.55, 0.12)))                                         # eye slit
    box(0.62, 0.05, 0.04, loc=(0, -0.48, 0.12), m=glow((0.9, 0.25, 0.08), 0.9))
    box(0.7, 0.3, 0.08, loc=(0, -0.45, 0.04), m=M("slit", (0.01, 0.01, 0.01), rough=0.4))
    for s in (-1, 1):  # jaw plates, hinged, overlapping
        lathe([(0.5, -0.05), (0.52, -0.2), (0.48, -0.38), (0.4, -0.5)], pl, segs=8, a0=250 if s < 0 else 290, a1=200 if s < 0 else 340,
              solid=0.04, smooth=False, sy=1.12)
        lathe([(0, 0.06), (0.1, 0.06), (0.11, 0), (0.1, -0.06), (0, -0.06)], darksteel(0.4), segs=16, loc=(s * 0.6, 0.0, -0.02), rot=(0, R(90), 0))
        tube([(s * 0.35, -0.42, -0.42), (s * 0.55, -0.25, -0.62), (s * 0.5, 0.25, -0.65)], 0.03, m=rubber())
        for k in range(4):
            box(0.12, 0.03, 0.015, loc=(s * 0.2, -0.58, -0.18 - k * 0.05), m=M("vent", (0.01, 0.01, 0.01), rough=0.5))
    tube([(0, -0.55, 0.4), (0, -0.2, 0.66), (0, 0.3, 0.62), (0, 0.55, 0.35)], 0.04, m=darksteel(0.4))
    rivets([(x, -0.56, z) for x in (-0.4, 0.4) for z in (0.3, -0.05)], 0.022, steel(0.3))


@item("helmets/command_helm", (2, 2), **VH)
def command_helm():
    sh = M("cmd", (0.07, 0.06, 0.055), metal=1, rough=0.3, edge=0.8, stain=0.2, scratch=0.5)
    o = lathe([(0.0, 0.62), (0.26, 0.6), (0.46, 0.5), (0.56, 0.3), (0.58, 0.05), (0.6, -0.18), (0.66, -0.26)], sh, segs=48, sy=1.08)
    o.modifiers.new("sol", "SOLIDIFY").thickness = 0.04
    subsurf(o, 1)
    boolean(o, ball(0.42, loc=(0, -0.6, -0.15), scale=(0.9, 1.0, 0.7)))
    br = brass(0.4)
    torus(0.58, 0.03, loc=(0, 0, 0.06), m=br, maj=48, mn=8).scale = (1, 1.08, 1)
    torus(0.65, 0.025, loc=(0, 0, -0.26), m=br, maj=48, mn=8).scale = (1, 1.08, 1)
    lathe([(0, 0.06), (0.06, 0.05), (0.07, 0), (0.06, -0.05), (0, -0.06)], br, segs=8, loc=(0, -0.6, 0.25), rot=(R(80), 0, 0), smooth=False)
    rng = random.Random(4)
    for i in range(9):  # an antenna crest that has grown out like coral and bone
        x = -0.32 + i * 0.08
        h = 0.45 + rng.uniform(0, 0.35) - abs(x) * 0.6
        pts = [(x * 0.5, 0.0, 0.58), (x * 0.8 + rng.uniform(-0.05, 0.05), 0.04, 0.58 + h * 0.5), (x * 1.1 + rng.uniform(-0.1, 0.1), 0.08, 0.58 + h)]
        tube(pts, 0.022 - 0.001 * abs(i - 4), m=bone(stain=0.2) if i % 2 else steel(0.4))
        if i % 3 == 0:
            ball(0.028, loc=pts[-1], m=glow((0.8, 0.2, 0.1), 1.2))
            tube([pts[1], (pts[1][0] + 0.12, pts[1][1], pts[1][2] + 0.1)], 0.01, m=bone())
    for s in (-1, 1):
        lathe([(0.0, 0.15), (0.14, 0.12), (0.16, 0.0), (0.14, -0.14), (0.0, -0.16)], sh, segs=16, loc=(s * 0.6, -0.05, -0.12), rot=(0, R(90), 0))


# ================================================================ SHIELDS ==
def curved_panel(outline, m, radius=2.0, thick=0.06, bev=0.02):
    """Outline (x, z) extruded then bent round a vertical axis so the face bows toward the viewer."""
    o = prism(outline, thick, m=m, bev=bev, segs=2, angle=30)
    md = o.modifiers.new("sub", "SUBSURF"); md.levels = 2; md.subdivision_type = "SIMPLE"
    b = o.modifiers.new("bend", "SIMPLE_DEFORM"); b.deform_method = "BEND"; b.deform_axis = "Z"
    w = max(x for x, _ in outline) - min(x for x, _ in outline)
    b.angle = -w / radius
    return o


def rim(outline, r, m, y=0.0, closed=True):
    pts = [(x, y, z) for x, z in outline] + ([(outline[0][0], y, outline[0][1])] if closed else [])
    return tube(pts, r, m=m, res=4)


def impact(o, x, z, r, y=-0.05):
    boolean(o, ball(r, loc=(x, y - r * 0.6, z), scale=(1, 0.7, 1)))


@item("shields/riot_shield", (2, 2), **VSH)
def riot_shield():
    sm = M("polycarb", (0.16, 0.19, 0.2), rough=0.12, trans=0.35, coat=1.0, grime=0.6, stain=0.3, scratch=1.2, dirt=0.4, edge=0.6, edgecol=(0.5, 0.55, 0.55))
    ol = [(-0.5, -0.55), (0.5, -0.55), (0.55, -0.48), (0.55, 0.48), (0.5, 0.55), (-0.5, 0.55), (-0.55, 0.48), (-0.55, -0.48)]
    curved_panel(ol, sm, radius=0.6, thick=0.035)
    rim(ol, 0.045, rubber(), y=0.0)
    tube([(0.0, 0.05, 0.3), (0.0, 0.15, 0.25), (0.0, 0.15, -0.25), (0.0, 0.05, -0.3)], 0.045, m=polymer_black())   # grip, seen through
    box(0.5, 0.06, 0.08, loc=(0, 0.08, 0.1), m=polymer_black(), bev=0.02)
    box(0.62, 0.02, 0.1, loc=(0, -0.06, 0.32), m=M("stencil", (0.5, 0.48, 0.4), rough=0.7, wear=0.5))
    ink = M("crk", (0.6, 0.62, 0.6), rough=0.4)
    for pts in ([(0.1, -0.05, -0.15), (0.22, -0.05, -0.05), (0.18, -0.05, 0.1), (0.3, -0.05, 0.2)], [(0.22, -0.05, -0.05), (0.38, -0.05, -0.12)],
                [(0.22, -0.05, -0.05), (0.12, -0.05, 0.05)]):
        tube(pts, 0.008, m=ink)
    torus(0.04, 0.012, loc=(0.22, -0.05, -0.05), rot=(R(90), 0, 0), m=ink)


@item("shields/blast_plate", (2, 2), **VSH)
def blast_plate():
    st = M("plate", (0.28, 0.28, 0.27), metal=1, rough=0.45, rust=0.22, stain=0.3, scratch=0.35, bump=0.3, var=0.25, edge=0.6)
    ol = [(-0.5, -0.5), (-0.1, -0.54), (0.45, -0.52), (0.53, -0.1), (0.5, 0.5), (0.05, 0.53), (-0.46, 0.53), (-0.54, 0.05)]
    o = curved_panel(ol, st, radius=2.5, thick=0.07, bev=0.012)
    displace(o, 0.035, 0.4, seed=2, sub=0)
    tube([(-0.32, -0.04, -0.05), (-0.3, -0.16, 0.0), (0.3, -0.16, 0.0), (0.32, -0.04, -0.05)], 0.04, m=iron(0.5))   # welded grip bar
    for x in (-0.32, 0.32):
        for k in range(4):
            ball(0.028, loc=(x + math.cos(k * 1.6) * 0.04, -0.05, -0.05 + math.sin(k * 1.6) * 0.04), scale=(1, 0.8, 1), m=M("weld2", (0.2, 0.18, 0.16), metal=1, rough=0.6, rust=0.4, bump=2.0, bscale=60))
    wb = M("weld", (0.2, 0.18, 0.16), metal=1, rough=0.6, rust=0.4, bump=2.0, bscale=60)
    for s in (-1, 1):  # handle tabs folded over the top edge, welded on
        box(0.12, 0.16, 0.08, loc=(s * 0.25, 0.04, 0.55), m=iron(0.6), bev=0.015)
        for k in range(5):
            ball(0.025, loc=(s * 0.25 - 0.05 + k * 0.025, -0.045, 0.49), scale=(1, 0.8, 1.3), m=wb)
    rivets([(x, -0.05, z) for (x, z) in ((-0.4, 0.42), (0.4, 0.42), (-0.42, -0.42), (0.38, -0.42))], 0.035, iron(0.6))
    for (x, z, r) in ((0.15, 0.2, 0.06), (-0.2, -0.1, 0.05), (0.12, -0.3, 0.04)):
        impact(o, x, z, r)


@item("shields/deflector_plate", (2, 3), **VSH)
def deflector_plate():
    pl = paint((0.16, 0.17, 0.14), 0.45, stain=0.3)
    for s in (-1, 1):  # two angled faces meeting at a raised spine
        ol = [(0, 0.9), (s * 0.52, 0.7), (s * 0.56, -0.25), (0, -0.98)]
        o = prism(ol if s > 0 else ol[::-1], 0.06, m=pl, bev=0.02, segs=2)
        o.rotation_euler = (0, 0, R(s * 20))
        rm = darksteel(0.4); rm.name = "rim"     # own name so unique remaps leave it plain
        r = rim(ol, 0.025, rm)
        r.rotation_euler = (0, 0, R(s * 20))
    tube([(0, -0.1, 0.92), (0, -0.14, 0.0), (0, -0.1, -0.98)], 0.035, m=darksteel(0.4))
    for s in (-1, 1):
        for z in (0.55, 0.15, -0.25):
            ball(0.028, loc=(s * 0.4, -0.04 - 0.4 * math.sin(R(20)), z), scale=(1, 0.6, 1), m=iron(0.5), seg=12)
    for (x, z) in ((0.25, 0.25), (-0.3, -0.2)):
        box(0.24, 0.3, 0.02, loc=(x, -0.12, z), rot=(0, R(35), 0), m=M("gouge", (0.35, 0.34, 0.32), metal=1, rough=0.3, edge=0.8))


@item("shields/ballistic_shield", (2, 3), **VSH)
def ballistic_shield():
    pl = polymer_black(stain=0.3)
    ol = [(-0.5, -0.95), (0.5, -0.95), (0.52, -0.9), (0.52, 0.88), (0.45, 0.96), (-0.45, 0.96), (-0.52, 0.88), (-0.52, -0.9)]
    o = curved_panel(ol, pl, radius=1.6, thick=0.08)
    boolean(o, box(0.5, 0.6, 0.14, loc=(0, 0, 0.62)))
    box(0.52, 0.04, 0.16, loc=(0, 0.0, 0.62), m=glass(tint=(0.35, 0.4, 0.38), rough=0.2, stain=0.2))
    rim([(-0.27, 0.54), (0.27, 0.54), (0.27, 0.7), (-0.27, 0.7)], 0.02, darksteel(0.3), y=-0.06)
    rim(ol, 0.03, rubber(), y=0.0)
    box(0.7, 0.02, 0.12, loc=(0, -0.08, 0.25), m=M("stencil", (0.45, 0.42, 0.36), rough=0.7, wear=0.6))
    box(0.14, 0.12, 0.16, loc=(0.4, -0.1, 0.78), m=darksteel(0.3), bev=0.03)                  # light mount
    cyl(0.05, 0.04, loc=(0.4, -0.17, 0.78), rot=(R(90), 0, 0), m=glass(rough=0.3), v=16)
    for (x, z) in ((0.25, 0.0), (-0.3, -0.35), (0.1, -0.6), (-0.15, 0.35), (0.35, -0.8)):  # rounds in the face
        impact(o, x, z, 0.045, y=-0.07)
        torus(0.05, 0.014, loc=(x, -0.09, z), rot=(R(90), 0, 0), m=steel(0.2, edge=1.0), maj=12, mn=6)


@item("shields/kinetic_barrier", (2, 3), **VSH)
def kinetic_barrier():
    fr = darksteel(0.35, stain=0.25)
    lathe([(0.0, 0.3), (0.12, 0.28), (0.14, 0.0), (0.12, -0.28), (0.0, -0.3)], fr, segs=16, sy=0.8)                 # emitter body
    for s in (-1, 1):  # curved arms that hold the field open
        tube([(0, 0, s * 0.25), (s * 0.12, -0.04, s * 0.6), (0.0, -0.06, s * 0.95)], 0.035, m=fr)
        lathe([(0.0, 0.05), (0.05, 0.05), (0.06, 0.0), (0.05, -0.05), (0.0, -0.05)], fr, segs=12, loc=(0, -0.06, s * 0.97))
        ball(0.035, loc=(0, -0.1, s * 0.97), m=glow((0.3, 0.7, 0.9), 2.0))
    # the field itself: a faint lattice, no surface
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0, location=(0, 0.35, 0))
    f = bpy.context.view_layer.objects.active
    f.scale = (0.6, 0.35, 1.05); apply_scale(f)
    boolean(f, box(3, 2, 3, loc=(0, 1.3, 0)))
    w = f.modifiers.new("wire", "WIREFRAME"); w.thickness = 0.02
    f.data.materials.append(glow((0.3, 0.7, 0.9), 1.2))
    f.name = "field"
    ball(0.06, loc=(0, -0.12, 0), m=glow((0.4, 0.8, 1.0), 1.6))
    tube([(0.1, 0.0, -0.2), (0.25, 0.05, -0.35), (0.2, 0.1, -0.55)], 0.02, m=rubber())


@item("shields/tower_ward", (2, 3), **VSH)
def tower_ward():
    st = paint((0.14, 0.15, 0.11), 0.5, stain=0.35, rust=0.2)
    ol = [(-0.5, -1.0), (0.5, -1.0), (0.5, 0.9), (0.4, 1.0), (-0.4, 1.0), (-0.5, 0.9)]
    o = curved_panel(ol, st, radius=1.8, thick=0.12, bev=0.025)
    boolean(o, box(0.42, 0.5, 0.06, loc=(0, 0, 0.72)))
    box(0.46, 0.06, 0.1, loc=(0, -0.08, 0.76), m=iron(0.6), bev=0.015)                           # slit shutter, half open
    hz = M("hz", (0.40, 0.29, 0.03), rough=0.6, wear=0.6, wearcol=(0.3, 0.3, 0.28), stain=0.3)
    for i in range(4):
        box(0.1, 0.02, 0.55, loc=(-0.32 + i * 0.22, -0.11, -0.68), rot=(0, R(30), 0), m=hz)
    for z in (0.9, 0.0, -0.92):
        box(1.0, 0.1, 0.07, loc=(0, -0.09, z), m=iron(0.6), bev=0.02)
    rivets([(x, -0.15, z) for x in (-0.42, -0.14, 0.14, 0.42) for z in (0.9, 0.0, -0.92)], 0.022, iron(0.5))
    for x in (-0.36, 0.36):
        lathe([(0.0, 0.05), (0.1, 0.05), (0.11, 0.0), (0.1, -0.05), (0.0, -0.05)], rubber(), segs=20, loc=(x, 0.05, -1.06), rot=(0, R(90), 0))
    for (x, z) in ((0.2, 0.3), (-0.25, -0.15), (0.3, -0.4)):
        box(0.3, 0.3, 0.025, loc=(x, -0.1, z), rot=(0, R(-30), 0), m=M("gouge", (0.34, 0.33, 0.31), metal=1, rough=0.3, edge=0.9))


@item("shields/aegis_frame", (2, 3), **VSH)
def aegis_frame():
    al = alien((0.04, 0.04, 0.05), stain=0.1)
    mem = M("membrane", (0.11, 0.025, 0.045), rough=0.3, coat=0.8, emit=(0.22, 0.03, 0.07), estr=0.18, bump=0.8, bscale=12)
    sh = ball(0.55, scale=(1, 0.16, 1.7), m=mem, seg=48)
    displace(sh, 0.025, 0.15, seed=3, sub=1)
    rim([(math.sin(R(a)) * 0.56, math.cos(R(a)) * 0.95) for a in range(0, 360, 12)], 0.04, al, y=-0.02)
    rng = random.Random(7)
    for i in range(9):  # alloy ribs that follow an unhuman curvature, unevenly spaced
        a = R(-80 + i * 20 + rng.uniform(-5, 5))
        tube([(0, -0.08, -0.9), (math.sin(a) * 0.6, -0.12, math.cos(a) * 0.35 - 0.1), (math.sin(a) * 0.45, -0.1, math.cos(a) * 0.95)], 0.032, m=al)
    tube([(0, -0.1, -0.95), (0, -0.15, 0.0), (0, -0.1, 0.95)], 0.05, m=al)
    for z in (0.5, -0.3):
        tube([(-0.5, -0.11, z), (0, -0.16, z + 0.05), (0.5, -0.11, z)], 0.028, m=bone())
    lathe([(0.0, 0.1), (0.1, 0.08), (0.13, 0.0), (0.1, -0.06), (0.0, -0.07)], al, segs=20, loc=(0, -0.15, 0.05), rot=(R(90), 0, 0))
    ball(0.045, loc=(0, -0.27, 0.05), m=glow((0.8, 0.15, 0.25), 1.4))


if __name__ == "__main__":
    run()
