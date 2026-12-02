"""Batch 5: unique (Relic) and set art, two variants per base weapon / armour piece.

blender --background --python uniques.py -- [category|slug ...]

Each unique starts from its base model and is transformed:
  _1  "Choir relic": the base reworked by the cult. Blackened metal with gold edges, faintly
      glowing etched script, oxblood lacquer, prayer strips and bone charms hanging from it.
  _2  "Strata": the same object, but as if it already existed before anyone made it: dug out of
      rock older than the colony, mineral-crusted, crystals grown through it, and a faint twin
      of it that doesn't quite line up.
"""
import math
import zlib
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
import lib  # noqa: E402
from lib import *  # noqa: F401,F403
from lib import ITEMS, run, link
import weapons  # noqa: F401  (registers base items)
import armor    # noqa: F401
from mats import *  # noqa: F401,F403
from armor import folds, strap  # noqa: E402

R = math.radians
BASES = {k: v for k, v in ITEMS.items()}
ITEMS.clear()

METAL = {"steel", "darksteel", "iron", "mono", "riftmetal", "alien", "cmd", "silver", "copper", "brass", "chit", "heat", "weld"}
SOFT = {"wood", "leather", "rubber", "tape", "cord", "cloth", "strap", "insul", "sling", "fur", "harness", "collar", "seam", "patch", "pocket"}
HARD = {"paint", "plastic", "blackpoly", "case", "shell", "plate", "hazard", "stripe", "blk", "hz", "ceramic", "polycarb", "visor", "faceplate"}
ORGANIC = {"bone", "sinew", "flesh", "chitin", "membrane", "tissue", "nerve"}
SURFACE_EMIT = {"field", "membrane", "ghost", "cocoon", "fluid"}   # large emissive surfaces: keep dim


def is_accent(m):
    r = role(m)
    return r.startswith("glow") or (bool(m.get("emit")) and r not in SURFACE_EMIT)


def role(m):
    return m.name.split(".")[0]


def mesh_objects():
    return [o for o in bpy.data.objects if o.type in ("MESH", "CURVE", "FONT") and not o.hide_render]


def remap(fn, field_col=(0.5, 0.12, 0.05)):
    cache = {}
    for o in mesh_objects():
        if o.name.startswith("field"):
            o.data.materials.clear(); o.data.materials.append(glow(field_col, 0.45))
            continue
        mats = o.data.materials
        for i, m in enumerate(mats):
            if m is None:
                continue
            if m.name not in cache:
                cache[m.name] = fn(m)
            if cache[m.name] is not None:
                mats[i] = cache[m.name]


def bounds():
    """World-space bounds of the base model before normalization (scene is at identity)."""
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in mesh_objects():
        ev = o.evaluated_get(dg)
        try:
            me = ev.to_mesh()
        except RuntimeError:
            continue
        pts += [(ev.matrix_world @ v.co, ev.matrix_world.to_3x3() @ v.normal) for v in me.vertices]
        ev.to_mesh_clear()
    return pts


# ------------------------------------------------------------ variant 1 ----
RUNE = ((0.85, 0.25, 0.08), 1.6)
GOLD = (0.62, 0.42, 0.12)


def relic_mat(m):
    r = role(m)
    if r in ("field", "ghost"):
        return M("relicfield", (0.03, 0.006, 0.004), rough=0.4, emit=(0.5, 0.1, 0.04), estr=0.12, grime=0, dirt=0)
    if is_accent(m):
        return glow((0.85, 0.22, 0.06), 2.0)
    if r in METAL:
        return M("relicmetal", (0.05, 0.045, 0.04), metal=1, rough=0.3, edge=0.9, edgecol=GOLD, runes=RUNE, stain=0.25, scratch=0.3)
    if r in HARD:
        return M("lacquer", (0.07, 0.01, 0.008), rough=0.3, coat=0.8, wear=0.3, wearcol=GOLD, runes=RUNE, stain=0.2)
    if r in SOFT:
        return M("relicwrap", (0.06, 0.035, 0.025), rough=0.75, bump=1.0, bscale=55, stain=0.35)
    if r in ORGANIC:
        return None
    if r in ("glass", "fluid", "crys", "field"):
        return M("darkglass", (0.08, 0.02, 0.02), rough=0.05, trans=0.8, emit=(0.5, 0.08, 0.04), estr=0.25, grime=0, dirt=0)
    return None


def hang(p, length, m, sway=0.06, r=0.012):
    pts = [p]
    for k in range(1, 5):
        pts.append((p[0] + math.sin(k) * sway * 0.5, p[1] - 0.02 * k, p[2] - length * k / 4))
    return tube(pts, r, m=m), pts[-1]


def relic_extras(pts, seed):
    rng = random.Random(seed)
    zs = [p.z for p, _ in pts]; xs = [p.x for p, _ in pts]; ys = [p.y for p, _ in pts]
    H = max(zs) - min(zs); W = max(xs) - min(xs)
    size = max(H, W)
    strip = M("prayer", (0.26, 0.03, 0.02), rough=0.9, bump=0.8, bscale=60, stain=0.3, grime=0.9)
    cord = M("cord", (0.08, 0.06, 0.04), rough=0.9)
    # attach to a point a third of the way up, on the front
    front = min(pts, key=lambda pn: abs(pn[0].z - (min(zs) + H * 0.33)) + pn[0].y * 0.5)[0]
    for k in range(2):
        a = Vector((front.x + (k - 0.5) * size * 0.04, front.y - 0.02, front.z))
        hang(a, size * rng.uniform(0.18, 0.28), strip, r=size * 0.008)
    t, end = hang(Vector((front.x + size * 0.03, front.y - 0.03, front.z)), size * 0.14, cord, r=size * 0.004)
    ball(size * 0.022, loc=end, scale=(0.8, 0.7, 1.3), m=bone(stain=0.3))          # finger-bone charm
    t, end = hang(Vector((front.x - size * 0.04, front.y - 0.03, front.z - size * 0.02)), size * 0.1, cord, r=size * 0.004)
    cyl(size * 0.012, size * 0.05, loc=end, m=bone(), v=8)                           # a tooth


# ------------------------------------------------------------ variant 2 ----
def strata_mat(m):
    r = role(m)
    if r in ("field", "ghost"):
        return M("stratafield", (0.02, 0.03, 0.028), rough=0.5, emit=(0.2, 0.45, 0.38), estr=0.1, grime=0, dirt=0, crust=0.3)
    if is_accent(m):
        return glow((0.35, 0.8, 0.65), 1.2)
    base = tuple(m.get("base", (0.2, 0.2, 0.2)))
    lum = sum(base) / 3
    col = tuple(0.55 * x + 0.45 * lum for x in base)    # leached of colour
    if r in ("glass", "fluid", "crys", "field", "polycarb", "visor", "faceplate"):
        return M("fossilglass", (0.25, 0.32, 0.30), rough=0.2, trans=0.4, crust=0.45, grime=0.6)
    return M("fossil", col, metal=0.6 * float(m.get("metal", 0)), rough=0.6, crust=0.42, crustcol=(0.30, 0.29, 0.25),
             grime=0.95, bump=0.8, stain=0.0, dirt=0.5)


def strata_extras(pts, seed, crystals=True):
    rng = random.Random(seed)
    size = max(max(p.x for p, _ in pts) - min(p.x for p, _ in pts), max(p.z for p, _ in pts) - min(p.z for p, _ in pts))
    cm = M("strata_crys", (0.10, 0.20, 0.18), rough=0.05, trans=0.5, emit=(0.3, 0.75, 0.6), estr=0.35, grime=0.2, dirt=0, coat=1, edge=0.4)
    picks = rng.sample(pts, min(len(pts), 400))
    picks = [pn for pn in picks if pn[1].y < 0.3][:9] if crystals else []   # surfaces that face the viewer
    for p, n in picks:
        h = size * rng.uniform(0.04, 0.09)
        o = cyl(h * 0.22, h, loc=p + n * h * 0.4, r2=0.0, m=cm, v=6, smooth=False)
        o.rotation_euler = (n + Vector((rng.uniform(-0.4, 0.4), 0, rng.uniform(-0.4, 0.4)))).to_track_quat("Z", "Y").to_euler()
    # the twin: a faint copy that doesn't quite line up
    twin = M("twin", (0.0, 0.0, 0.0), rough=1.0, emit=(0.16, 0.2, 0.18), estr=0.08, grime=0, dirt=0, var=0, bump=0)
    twin.node_tree.nodes.get("Principled BSDF").inputs["Specular IOR Level"].default_value = 0.0
    off = Vector((size * 0.025, size * 0.06, size * 0.02))
    for o in list(mesh_objects()):
        if o.name.startswith("Cone") and o.data.materials and o.data.materials[0] is cm:
            continue
        d = o.copy(); d.data = o.data.copy(); bpy.context.scene.collection.objects.link(d)
        d.data.materials.clear(); d.data.materials.append(twin)
        d.location = o.location + off
        d.rotation_euler = (o.rotation_euler[0], o.rotation_euler[1] + R(1.5), o.rotation_euler[2])


ARMOR = {"suits", "helmets", "shields"}


def extents(pts):
    xs = [p.x for p, _ in pts]; ys = [p.y for p, _ in pts]; zs = [p.z for p, _ in pts]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


def relic_armor(cat, pts):
    """Silhouette-changing cult additions so a unique reads as rarer than its base at a glance."""
    x0, x1, y0, y1, z0, z1 = extents(pts)
    W, H = x1 - x0, z1 - z0; cx = (x0 + x1) / 2
    im = M("cultiron", (0.05, 0.045, 0.04), metal=1, rough=0.35, edge=0.9, edgecol=(0.62, 0.42, 0.12), rust=0.3)
    bn = bone(stain=0.35)
    if cat == "helmets":   # a crown of iron and finger-bone spikes, raked back
        for i in range(7):
            t = (i - 3) / 3
            x = cx + t * W * 0.32; h = H * (0.62 - 0.22 * abs(t))
            o = cyl(W * 0.035, h, loc=(x, (y0 + y1) / 2 + 0.02, z1 + h * 0.3 - abs(t) * H * 0.12), r2=0.0, m=bn if i % 2 else im, v=8)
            o.rotation_euler = (R(-12), R(t * 25), 0)
    elif cat == "suits":   # a torn red tabard hanging from the waist, and a chain of bones across the chest
        tb = M("tabard", (0.16, 0.02, 0.015), rough=0.9, bump=1.2, bscale=50, stain=0.35, grime=0.9)
        z = z0 + H * 0.52
        t = box(W * 0.24, 0.01, H * 0.36, loc=(cx, y0 - 0.02, z - H * 0.18), m=tb)
        subsurf(t, 3)
        md = t.modifiers.new("d", "DISPLACE"); tx = bpy.data.textures.new("tbd", "CLOUDS"); tx.noise_scale = 0.08
        md.texture = tx; md.strength = W * 0.02
        for k in range(3):  # ragged hem
            boolean(t, prism([(-0.05, 0), (0.05, 0), (0.0, 0.12)], 0.4, loc=(cx - W * 0.08 + k * W * 0.08, y0, z - H * 0.36 - 0.01)))
        pts_c = [(cx - W * 0.22, y0 - 0.03, z0 + H * 0.82), (cx, y0 - 0.06, z0 + H * 0.7), (cx + W * 0.22, y0 - 0.03, z0 + H * 0.82)]
        tube(pts_c, W * 0.006, m=im)
        for k in range(7):
            p = Vector(pts_c[0]).lerp(Vector(pts_c[2]), k / 6); p.z -= math.sin(k / 6 * math.pi) * H * 0.12; p.y -= 0.03
            ball(W * 0.018, loc=p, scale=(0.7, 0.7, 1.3), m=bn)
    elif cat == "shields":  # a spiked iron boss and chains hanging from the foot
        c = Vector((cx, y0 - 0.02, (z0 + z1) / 2))
        torus(W * 0.2, W * 0.045, loc=c, rot=(R(90), 0, 0), m=im)
        cyl(W * 0.17, W * 0.05, loc=c, rot=(R(90), 0, 0), m=im, v=24)
        o = cyl(W * 0.1, W * 0.32, loc=c + Vector((0, -W * 0.16, 0)), r2=0.0, m=im, v=8); o.rotation_euler = (R(90), 0, 0)
        for k in range(8):
            a = k * math.pi / 4
            ball(W * 0.028, loc=c + Vector((math.cos(a) * W * 0.2, -W * 0.05, math.sin(a) * W * 0.2)), m=bn)
        for s in (-1, 1):
            for k in range(4):   # chunky links that survive at 1x
                torus(W * 0.04, W * 0.013, loc=(cx + s * W * 0.25, y0 - 0.02, z0 + W * 0.06 - k * W * 0.065), rot=(0, R(90 * (k % 2)), 0), m=im, maj=12, mn=6)
            ball(W * 0.045, loc=(cx + s * W * 0.25, y0 - 0.02, z0 + W * 0.06 - 4 * W * 0.065), scale=(0.8, 0.8, 1.2), m=bn)


GRAFT = {  # one outline change per strata piece, hand-assigned so neighbours differ
    "work_coveralls": "iron", "padded_jumpsuit": "bronze", "flak_vest": "eyes", "survey_suit": "spiral", "hardsuit": "bronze",
    "riot_armor": "eyes", "assault_exoframe": "iron", "void_plate": "spiral",
    "hard_hat": "bronze", "mining_helmet": "iron", "visor": "bronze", "combat_helmet": "bronze", "sealed_helm": "eyes",
    "exo_helm": "iron", "command_helm": "eyes",
    "riot_shield": "spiral", "blast_plate": "bronze", "deflector_plate": "bronze", "ballistic_shield": "eyes",
    "kinetic_barrier": "bronze", "tower_ward": "iron", "aegis_frame": "eyes",
}


def front_point(pts, fx, fz, ext):
    """Front-facing surface point nearest the fractional position (fx, fz) of the bounds."""
    x0, x1, y0, y1, z0, z1 = ext
    tx, tz = x0 + (x1 - x0) * fx, z0 + (z1 - z0) * fz
    cands = [pn for pn in pts if pn[1].y < -0.3] or pts
    return min(cands, key=lambda pn: (pn[0].x - tx) ** 2 + (pn[0].z - tz) ** 2 + 0.3 * (pn[0].y - y0) ** 2)


def graft_growth(cat, pts, ext, W, rng):
    """Tissue that has grown over the piece: tapering sinew roots hugging the surface, dark nodes, fused vertebrae."""
    x0, x1, y0, y1, z0, z1 = ext
    sw = sinew(stain=0.35); bn = bone(stain=0.6)
    node = M("node", (0.14, 0.03, 0.03), rough=0.25, coat=0.6, bump=0.8, bscale=14, var=0.4)
    side = rng.choice((-1, 1))
    root = front_point(pts, 0.5 + side * 0.28, 0.4, ext)[0]
    for k in range(5):
        # each root follows the surface (sampled front points), then curls past the edge
        fx = 0.5 + side * (0.28 + 0.12 * (k % 3)); fz = 0.4 + (k - 2) * 0.12
        a1 = front_point(pts, min(0.98, max(0.02, fx + side * 0.12)), fz + 0.05, ext)[0]
        a2 = front_point(pts, min(0.98, max(0.02, fx + side * 0.22)), fz + 0.1, ext)[0]
        tip = a2 + Vector((side * W * rng.uniform(0.1, 0.2), -W * 0.03, W * rng.uniform(-0.08, 0.12)))
        path = [root, a1 + Vector((0, -W * 0.02, 0)), a2 + Vector((0, -W * 0.025, 0)), tip]
        for i in range(3):  # tapering segments
            tube([path[i], path[i + 1]], W * (0.034 - 0.009 * i) * (1 - 0.12 * k), m=sw)
        ball(W * (0.03 - 0.004 * k), loc=a1 + Vector((0, -W * 0.03, 0)), scale=(1.2, 0.8, 1.0), m=node)
    ball(W * 0.07, loc=root + Vector((0, -W * 0.03, 0)), scale=(1.3, 0.8, 1.1), m=node)
    spine = [front_point(pts, 0.5 - side * 0.25, 0.78, ext)[0], front_point(pts, 0.5, 0.6, ext)[0], root]
    for j in range(8):  # vertebrae fused into the surface
        t = j / 7
        q = spine[0].lerp(spine[1], t * 2) if t < 0.5 else spine[1].lerp(spine[2], t * 2 - 1)
        ball(W * 0.045, loc=q + Vector((0, -W * 0.03, 0)), scale=(1.4, 0.8, 0.8), m=bn)
        cyl(W * 0.014, W * 0.1, loc=q + Vector((side * W * 0.04, -W * 0.05, W * 0.02)), rot=(R(90), R(side * 30), 0), r2=0.0, m=bn, v=6)


def graft_bronze(cat, pts, ext, W, rng):
    """Parts from another era grafted on: hammered bronze with spiral work."""
    x0, x1, y0, y1, z0, z1 = ext
    bz = M("antique_bronze", (0.42, 0.28, 0.11), metal=1, rough=0.35, rust=0.28, rustcol=(0.09, 0.2, 0.15), edge=0.6, grime=0.9)
    cx = (x0 + x1) / 2
    if cat == "helmets":   # a tall crest fin running front to back, with a dark plume
        prism([(-W * 0.45, 0), (-W * 0.3, W * 0.28), (W * 0.2, W * 0.34), (W * 0.45, 0.0)], W * 0.04, m=bz,
              loc=(cx, (y0 + y1) / 2, z1 - W * 0.04), rot=(0, 0, R(90)), bev=W * 0.01)
        pl = M("plume", (0.05, 0.02, 0.015), rough=0.9)
        for k in range(9):
            t = k / 8
            yy = y0 + (y1 - y0) * t
            tube([(cx, yy, z1 + W * 0.25), (cx + W * 0.04, yy + W * 0.1, z1 + W * 0.18), (cx + W * 0.06, yy + W * 0.25, z1 - W * 0.05)], W * 0.012, m=pl)
    elif cat == "suits":   # a bronze pectoral disc with spirals, and pteruges strips at the hips
        c = front_point(pts, 0.5, 0.72, ext)[0] + Vector((0, -W * 0.03, 0))
        cyl(W * 0.16, W * 0.03, loc=c, rot=(R(90), 0, 0), m=bz, v=32)
        for k in range(3):
            torus(W * (0.05 + k * 0.04), W * 0.008, loc=c + Vector((0, -W * 0.02, 0)), rot=(R(90), 0, 0), m=bz, maj=24, mn=4)
        for k in range(7):
            x = cx + (k - 3) * W * 0.07
            box(W * 0.06, W * 0.02, W * 0.22, loc=(x, y0 - W * 0.02, z0 + (z1 - z0) * 0.36), rot=(0, R((k - 3) * 4), 0), m=bz, bev=W * 0.008)
    else:                  # shields: a hammered bronze boss and a bronze rim fragment riveted over the edge
        c = front_point(pts, 0.5, 0.55, ext)[0] + Vector((0, -W * 0.04, 0))
        ball(W * 0.2, loc=c, scale=(1, 0.45, 1), m=bz)
        for k in range(3):
            torus(W * (0.08 + k * 0.055), W * 0.01, loc=c + Vector((0, -W * 0.05, 0)), rot=(R(90), 0, 0), m=bz, maj=28, mn=4)
        tube([(x0 - W * 0.02, y0, z0 + (z1 - z0) * 0.7), (x0 + W * 0.08, y0 - W * 0.04, z1 + W * 0.02), (cx, y0 - W * 0.02, z1 + W * 0.04)], W * 0.035, m=bz)


def graft_spiral(cat, pts, ext, W, rng):
    """A whorl inlaid into the armour: every point of the spiral is snapped onto the surface, so it follows the plate."""
    inlay = M("inlay", (0.55, 0.47, 0.32), metal=1, rough=0.25, edge=1.0, stain=0.15, bump=0.3)
    groove = M("groove", (0.02, 0.018, 0.016), rough=0.7)
    front = [pn for pn in pts if pn[1].y < -0.25] or pts
    def snap(x, z):
        q, n = min(front, key=lambda pn: (pn[0].x - x) ** 2 + (pn[0].z - z) ** 2)
        return q + n * W * 0.004
    x0, x1, y0, y1, z0, z1 = ext
    side = rng.choice((-1, 1))
    cx, cz = x0 + (x1 - x0) * (0.5 + side * 0.12), z0 + (z1 - z0) * 0.58
    turns, rmax = 2.4, min(x1 - x0, z1 - z0) * 0.3
    path = []
    for i in range(70):
        t = i / 69
        a = t * turns * 6.283 * side
        r = rmax * (0.08 + 0.92 * t)
        path.append(snap(cx + math.cos(a) * r, cz + math.sin(a) * r))
    tube(path, W * 0.02, m=groove)                                    # the cut channel
    tube([q + Vector((0, -W * 0.006, 0)) for q in path], W * 0.012, m=inlay)   # the inlaid wire in it
def graft_eyes(cat, pts, ext, W, rng):
    """Eyes grown into the armour: small, uneven, sunk into the surface and half-lidded. Never a face."""
    lid = M("lid", (0.16, 0.08, 0.07), rough=0.4, bump=1.6, bscale=60, var=0.5, coat=0.3, stain=0.3, staincol=(0.08, 0.02, 0.02))
    sclera = M("sclera", (0.44, 0.37, 0.2), rough=0.22, coat=0.6, grime=0.3, dirt=0, var=0.5, stain=0.5, staincol=(0.25, 0.03, 0.02))
    iris = M("iris", (0.14, 0.09, 0.03), rough=0.2, coat=0.8, grime=0, dirt=0, var=0.4)
    pupil = M("pupil", (0.0, 0.0, 0.0), rough=0.1, grime=0, dirt=0)
    main = (rng.uniform(0.55, 0.7), rng.uniform(0.5, 0.62), 0.16 if cat != "helmets" else 0.17)
    spots = [main, (main[0] - rng.uniform(0.22, 0.3), main[1] - rng.uniform(0.12, 0.2), 0.07)]
    if cat != "helmets":
        spots.append((spots[1][0] + 0.07, spots[1][1] - 0.08, 0.05))
    for (fx, fz, s) in spots:
        p, n = front_point(pts, fx, fz, ext)
        r = W * s * 0.5
        c = p + Vector((0, r * 0.15, 0))                                  # sunk: only part of it breaks the surface
        ball(r, loc=c, scale=(1.0, 0.8, 0.62), m=sclera)
        rot = rng.uniform(-25, 25)
        o = cyl(r * 0.42, r * 0.2, loc=c + Vector((r * 0.15, -r * 0.72, -r * 0.05)), rot=(R(90), 0, 0), m=iris, v=16)
        sl = box(r * 0.12, r * 0.2, r * 0.6, loc=c + Vector((r * 0.15, -r * 0.8, -r * 0.05)), m=pupil)   # slit pupil
        sl.rotation_euler = (0, R(rot * 0.3), 0)
        # heavy wrinkled lids: the upper one hangs low, the lower one bags
        up = ball(r * 1.15, loc=c + Vector((0, -r * 0.2, r * 0.6)), scale=(1.15, 0.75, 0.55), m=lid)
        up.rotation_euler = (0, R(rot), 0)
        displace(up, r * 0.08, 0.05, seed=int(fx * 100), sub=1)
        lo = ball(r * 1.05, loc=c + Vector((0, -r * 0.15, -r * 0.72)), scale=(1.1, 0.7, 0.4), m=lid)
        lo.rotation_euler = (0, R(rot), 0)
        displace(lo, r * 0.07, 0.05, seed=int(fz * 100), sub=1)
def graft_warp(cat, pts, ext, W, rng):
    """Wrong geometry: the whole piece twisted about its own vertical axis, as if folded through somewhere else."""
    x0, x1, y0, y1, z0, z1 = ext
    c = bpy.data.objects.new("warp_origin", None); link(c)
    c.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    ang = R(rng.choice((-1, 1)) * (38 if cat != "shields" else 28))
    for o in list(mesh_objects()):
        if o.type == "MESH" and len(o.data.vertices) < 400:
            md = o.modifiers.new("warp_sub", "SUBSURF"); md.subdivision_type = "SIMPLE"; md.levels = 2
        try:
            md = o.modifiers.new("warp", "SIMPLE_DEFORM")
        except (RuntimeError, TypeError):
            continue
        md.deform_method = "TWIST"; md.deform_axis = "Z"; md.angle = ang; md.origin = c


def graft_iron(cat, pts, ext, W, rng):
    """Another era grafted on: rusted ritual iron clamped round the outside of the piece and nailed through it."""
    x0, x1, y0, y1, z0, z1 = ext
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ri = M("ritual_iron", (0.16, 0.12, 0.09), metal=1, rough=0.45, rust=0.5, rustcol=(0.22, 0.08, 0.03), edge=1.0, grime=0.8)
    nail = M("nail", (0.35, 0.33, 0.3), metal=1, rough=0.3, rust=0.3, edge=1.0)
    def ring_at(z, xlim):
        sl = [pn[0] for pn in pts if abs(pn[0].z - z) < W * 0.03 and abs(pn[0].x - cx) < xlim]
        if not sl:
            return None
        return max(abs(q.x - cx) for q in sl) * 1.07, max(abs(q.y - cy) for q in sl) * 1.07
    if cat == "suits":     # bands clamped round the torso, outside it
        for fz in (0.8, 0.64, 0.48):
            z = z0 + (z1 - z0) * fz
            rr = ring_at(z, (x1 - x0) * 0.3)
            if not rr:
                continue
            o = torus(1.0, 0.05, loc=(cx, cy, z), m=ri, maj=40, mn=8)
            o.scale = (rr[0], rr[1], W * 0.7)
            for k in range(5):
                a = R(225 + k * 22.5)
                ball(W * 0.02, loc=(cx + math.cos(a) * rr[0], cy + math.sin(a) * rr[1] - W * 0.015, z), m=nail)
    elif cat == "helmets":  # a cage over the dome, sized to the shell so it sits outside it
        zc = z0 + (z1 - z0) * 0.45
        rr = ring_at(zc, (x1 - x0)) or ((x1 - x0) * 0.5, (y1 - y0) * 0.5)
        h = (z1 - zc) * 1.06
        for k in range(4):   # meridian straps, each a half-ellipse over the crown
            a = k * math.pi / 4
            ptsm = []
            for i in range(17):
                t = math.pi * i / 16
                ex, ey = math.cos(a) * math.cos(t) * rr[0], math.sin(a) * math.cos(t) * rr[1]
                ptsm.append((cx + ex, cy + ey, zc + math.sin(t) * h))
            tube(ptsm, W * 0.03, m=ri)
        o = torus(1.0, 0.04, loc=(cx, cy, zc), m=ri, maj=40, mn=8)
        o.scale = (rr[0], rr[1], W * 0.75)
        for k in range(7):
            a = R(200 + k * 23)
            ball(W * 0.024, loc=(cx + math.cos(a) * rr[0], cy + math.sin(a) * rr[1] - W * 0.01, zc), m=nail)
    else:                   # shields: two nailed straps across the face, bent over the edges
        for fz in (0.72, 0.3):
            z = z0 + (z1 - z0) * fz
            box((x1 - x0) * 1.04, W * 0.03, W * 0.07, loc=(cx, y0 - W * 0.02, z), m=ri, bev=W * 0.01)
            for k in range(6):
                ball(W * 0.022, loc=(x0 + (x1 - x0) * (0.08 + k * 0.168), y0 - W * 0.045, z), m=nail)
def strata_armor(key, pts):
    cat, slug = key.split("/")
    rng = random.Random(zlib.crc32(key.encode()))
    ext = extents(pts)
    W = max(ext[1] - ext[0], ext[5] - ext[4])
    {"growth": graft_growth, "bronze": graft_bronze, "spiral": graft_spiral, "eyes": graft_eyes, "warp": graft_warp, "iron": graft_iron}[GRAFT[slug]](cat, pts, ext, W, rng)


def make(key, variant):
    size, fn, view = BASES[key]
    cat = key.split("/")[0]

    def build():
        fn()
        bpy.context.view_layer.update()
        pts = bounds()
        if variant == 1:
            remap(relic_mat)
            relic_extras(pts, zlib.crc32(key.encode()) & 0xffff)
            if cat in ARMOR:
                relic_armor(cat, pts)
        else:
            remap(strata_mat, (0.2, 0.5, 0.42))
            strata_extras(pts, zlib.crc32(key.encode()) & 0xffff, crystals=cat not in ARMOR)
            if cat in ARMOR:
                strata_armor(key, pts)
    return size, build, view


for _k in BASES:
    _cat, _slug = _k.split("/")
    for _v in (1, 2):
        ITEMS[f"{_cat}/unique_{_slug}_{_v}"] = make(_k, _v)

run()
