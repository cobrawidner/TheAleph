"""Batch 3: jewelry looks, shards (7 types x 5 grades), glyph tablets.

blender --background --python small.py -- [category|slug ...]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bpy  # noqa: E402
from lib import *  # noqa: F401,F403
from lib import item, run, ITEMS, NB
from mats import *  # noqa: F401,F403

R = math.radians


# ================================================================== JEWELRY ==
# Rings lie flat (axis Z) with their setting on the front of the band (-Y); the view tilts them toward us.
RV = dict(yaw=-8, elev=10, tilt=-58, fill=0.86)


def band(R, r, m, maj=64, mn=16, flat=1.0):
    o = torus(R, r, m=m, maj=maj, mn=mn)
    o.scale = (1, 1, flat); apply_scale(o)
    return o


@item("jewelry/neural_ring_a", (1, 1), **RV)
def ring_a():
    cu = copper(0.45, stain=0.25)
    band(0.42, 0.075, cu, flat=1.3)
    # the implant port: a raised collar on the band with a dark socket and an ember-lit pin
    cyl(0.11, 0.1, loc=(0, -0.47, 0.0), rot=(R(90), 0, 0), m=cu, v=24)
    torus(0.085, 0.02, loc=(0, -0.53, 0.0), rot=(R(90), 0, 0), m=iron(0.4))
    cyl(0.055, 0.04, loc=(0, -0.535, 0.0), rot=(R(90), 0, 0), m=M("port", (0.01, 0.01, 0.01), rough=0.3), v=16)
    cyl(0.018, 0.05, loc=(0, -0.54, 0.0), rot=(R(90), 0, 0), m=glow((0.9, 0.35, 0.1), 1.6), v=8)
    for a in (-25, 25):
        ball(0.022, loc=(math.sin(R(a)) * 0.45, -math.cos(R(a)) * 0.45, 0.06), m=iron(0.4))


@item("jewelry/neural_ring_b", (1, 1), **RV)
def ring_b():
    sv = silver(0.35)
    band(0.42, 0.065, sv, flat=1.6)
    # a curved circuit plate following the band, traces raised on it
    plate = box(0.34, 0.06, 0.16, loc=(0, -0.475, 0.0), m=sv, bev=0.02)
    md = plate.modifiers.new("bend", "SIMPLE_DEFORM"); md.deform_method = "BEND"; md.angle = R(40); md.deform_axis = "Z"
    tr = brass(0.15)
    for (x0, x1, z) in ((-0.13, 0.02, 0.045), (-0.04, 0.13, 0.0), (-0.12, -0.02, -0.045)):
        box(x1 - x0, 0.02, 0.014, loc=((x0 + x1) / 2, -0.51, z), m=tr)
    ball(0.02, loc=(0.06, -0.515, 0.045), m=glow((0.2, 0.7, 0.8), 2.0))
    box(0.06, 0.03, 0.05, loc=(-0.08, -0.51, 0.0), m=M("die", (0.03, 0.03, 0.03), rough=0.3))


@item("jewelry/neural_ring_c", (1, 1), **RV)
def ring_c():
    ob = M("obsidian", (0.06, 0.058, 0.07), rough=0.08, bump=0.3, coat=1.0, grime=0.2, edge=1.0, edgecol=(0.35, 0.33, 0.4), dirt=0.0)
    o = band(0.42, 0.05, ob, maj=14, mn=6, flat=1.5)   # slim, cut in facets
    for p in o.data.polygons:
        p.use_smooth = False
    torus(0.42, 0.006, loc=(0, 0, 0.0), m=glow((0.55, 0.25, 0.8), 1.8), maj=64, mn=4)   # a hairline seam of light
    for a in range(0, 360, 45):  # implant pins on the inner face, crusted
        x, y = math.cos(R(a)) * 0.37, math.sin(R(a)) * 0.37
        o2 = cyl(0.012, 0.07, loc=(x * 0.93, y * 0.93, 0), m=steel(0.4, stain=0.8), v=8)
        o2.rotation_euler = (R(90), 0, R(a + 90))


@item("jewelry/bio_sigil", (1, 1), yaw=-10)
def bio_sigil():
    o = ball(0.35, loc=(0, 0, -0.1), scale=(1, 0.8, 1.2), m=flesh(stain=0.2))
    displace(o, 0.08, 0.25, seed=3)
    for a in (-40, 10, 70, 130):
        tube([(0.0, -0.3, -0.1), (math.cos(R(a)) * 0.25, -0.32, -0.1 + math.sin(R(a)) * 0.3),
              (math.cos(R(a)) * 0.38, -0.2, -0.1 + math.sin(R(a)) * 0.45)], 0.018, m=M("vein", (0.15, 0.02, 0.06), rough=0.3))
    ball(0.09, loc=(0, -0.26, -0.05), m=glow((0.8, 0.12, 0.08), 1.6))
    tube([(-0.25, 0, 0.3), (-0.15, 0, 0.6), (0.15, 0, 0.62), (0.25, 0, 0.32)], 0.03, m=sinew())


@item("jewelry/glyph_sigil", (1, 1), yaw=-12)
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


@item("jewelry/choir_sigil", (1, 1), yaw=-15)
def choir_sigil():
    pts = [(0, 0.45), (0.16, 0.3), (0.32, 0.32), (0.24, 0.1), (0.3, -0.1), (0.12, -0.18), (0.06, -0.5), (-0.06, -0.5),
           (-0.12, -0.18), (-0.3, -0.1), (-0.24, 0.1), (-0.32, 0.32), (-0.16, 0.3)]
    o = prism(pts, 0.14, m=bone(stain=0.35), bev=0.05, segs=3, angle=60)
    for z in (0.1, -0.15):
        boolean(o, cyl(0.045, 0.3, loc=(0, 0, z), rot=(R(90), 0, 0)))
    tube([(-0.15, 0.0, 0.45), (-0.08, 0.0, 0.7), (0.08, 0.0, 0.7), (0.15, 0.0, 0.45)], 0.02, m=M("cord", (0.12, 0.08, 0.05), rough=0.8))
    for x in (-0.18, 0.18):
        tube([(x, -0.08, 0.2), (x * 0.6, -0.09, 0.0), (x * 0.5, -0.08, -0.25)], 0.012, m=M("scrim", (0.06, 0.01, 0.01), rough=0.4))


# =================================================================== SHARDS ==
# Two gem shapes. CUT: faceted brilliants (ember, static, lens, nova). CAB: smooth or rough cabochons
# (umbral, marrow, lotus): the iridescent lotus and light-swallowing umbral read best on a dome.
GRADES = ["chipped", "flawed", "normal", "perfect", "cosmic"]
FILL = [0.40, 0.52, 0.63, 0.73, 0.86]   # stone size steps up every grade; cosmic's halo sits outside the fit
SHARDS = {
    "ember":  dict(shape="cut", dark=(0.10, 0.008, 0.004), lite=(0.85, 0.22, 0.05), glow=(1.0, 0.3, 0.06)),
    "static": dict(shape="cut", dark=(0.005, 0.02, 0.10), lite=(0.25, 0.5, 0.95), glow=(0.3, 0.6, 1.0)),
    "lens":   dict(shape="cut", dark=(0.10, 0.11, 0.12), lite=(0.95, 0.97, 1.0), glow=(0.8, 0.9, 1.0)),
    "nova":   dict(shape="cut", dark=(0.14, 0.07, 0.0), lite=(1.0, 0.78, 0.2), glow=(1.0, 0.7, 0.15)),
    "umbral": dict(shape="cab", dark=(0.004, 0.0, 0.008), lite=(0.45, 0.15, 0.7), glow=(0.35, 0.1, 0.55)),
    "marrow": dict(shape="cab", dark=(0.25, 0.21, 0.16), lite=(0.80, 0.74, 0.62), glow=None),
    "lotus":  dict(shape="cab", dark=(0.0, 0.08, 0.03), lite=(0.3, 0.75, 0.35), glow=(0.2, 0.7, 0.4)),
}


def M_irid(name, cols, estr):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes.get("Principled BSDF"); g = NB(nt)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    f = g.math("ADD", lw.outputs["Facing"], g.math("MULTIPLY", g.noise(geo.outputs["Position"], 3, 3), 0.6))
    cr = nt.nodes.new("ShaderNodeValToRGB"); els = cr.color_ramp.elements
    els[0].position = 0.0; els[0].color = (*cols[0], 1)
    els[1].position = 1.0; els[1].color = (*cols[-1], 1)
    for i, c in enumerate(cols[1:-1], 1):
        els.new(i / (len(cols) - 1)).color = (*c, 1)
    g.L(g.math("FRACT", g.math("MULTIPLY", f, 1.5)), cr.inputs["Fac"])
    g.L(cr.outputs["Color"], b.inputs["Base Color"]); g.L(cr.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = estr
    b.inputs["Roughness"].default_value = 0.08
    b.inputs["Coat Weight"].default_value = 1.0
    return m


def cab_mat(name, p, gi):
    """Polished dome: dark body, light only at the rim (fresnel) and in the coat highlight."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes.get("Principled BSDF"); g = NB(nt)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.25
    rim = g.math("POWER", lw.outputs["Fresnel"], 1.5)
    c = g.mix(rim, p["dark"], p["lite"])
    g.L(c, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = [0.4, 0.25, 0.1, 0.05, 0.03][gi]
    b.inputs["Coat Weight"].default_value = 1.0
    if p["glow"]:
        b.inputs["Emission Color"].default_value = (*p["glow"], 1)
        g.L(g.math("MULTIPLY", rim, [0.3, 0.5, 0.8, 1.1, 1.5][gi]), b.inputs["Emission Strength"])
    return m


def gem_mat(name, p, gi):
    """Per-facet sparkle: noise of the (flat) normal gives each facet its own value."""
    bright = [0.45, 0.65, 1.0, 1.3, 1.7][gi]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes.get("Principled BSDF"); g = NB(nt)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    nf = g.maprange(g.noise(geo.outputs["Normal"], 2.5 + gi * 0.5, 1, 0.3), 0.3, 0.7)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.4
    face = g.math("SUBTRACT", 1.0, lw.outputs["Facing"])
    f = g.math("MULTIPLY", g.math("ADD", g.math("MULTIPLY", g.math("POWER", nf, 1.6), 0.7), g.math("MULTIPLY", face, 0.25)), bright)
    cr = nt.nodes.new("ShaderNodeValToRGB"); els = cr.color_ramp.elements
    els[0].position = 0.25; els[0].color = (*p["dark"], 1)
    els[1].position = 1.0; els[1].color = (*[min(1, c * 1.15 + 0.05) for c in p["lite"]], 1)
    e = els.new(0.7); e.color = (*p["lite"], 1)
    g.L(f, cr.inputs["Fac"])
    g.L(cr.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = [0.45, 0.3, 0.06, 0.03, 0.02][gi]
    b.inputs["Coat Weight"].default_value = [0.0, 0.3, 1.0, 1.0, 1.0][gi]
    b.inputs["Specular IOR Level"].default_value = [0.15, 0.3, 0.5, 0.5, 0.5][gi]
    if p["glow"]:
        b.inputs["Emission Color"].default_value = (*p["glow"], 1)
        g.L(g.math("MULTIPLY", g.math("POWER", nf, 3.0), 0.5 * bright), b.inputs["Emission Strength"])
    return m


def brilliant(n, m, table=0.55, crown=0.32, pav=0.85):
    import bmesh as bm_
    me = bpy.data.meshes.new("gem"); bm = bm_.new()
    gir = [bm.verts.new((math.cos(i * 6.2832 / n), math.sin(i * 6.2832 / n), 0)) for i in range(n)]
    top = [bm.verts.new((math.cos((i + 0.5) * 6.2832 / n) * table, math.sin((i + 0.5) * 6.2832 / n) * table, crown)) for i in range(n)]
    cul = bm.verts.new((0, 0, -pav))
    bm.faces.new(top)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((gir[i], gir[j], top[i]))          # star / bezel facets
        bm.faces.new((gir[j], top[j], top[i]))
        bm.faces.new((gir[j], gir[i], cul))             # pavilion
    bm_.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("gem", me); link(o)
    o.data.materials.append(m)
    bevel(o, 0.01, 1, 15)
    return o


def shard(kind, grade):
    p = SHARDS[kind]
    gi = GRADES.index(grade)
    rng = random.Random(kind + grade)
    if kind == "lotus":
        m = M_irid(kind, [(0.01, 0.12, 0.05), (0.06, 0.35, 0.18), (0.03, 0.2, 0.25), (0.25, 0.4, 0.06), (0.01, 0.12, 0.05)],
                   [0.06, 0.1, 0.18, 0.26, 0.38][gi])
    elif kind == "marrow":
        m = M("marrow", (0.52, 0.47, 0.38), rough=[0.8, 0.6, 0.4, 0.3, 0.2][gi], bump=1.2, bscale=40, var=0.4, coat=0.2 * gi, grime=0.8)
    elif p["shape"] == "cab":
        m = cab_mat(kind, p, gi)
    else:
        m = gem_mat(kind, p, gi)
    if p["shape"] == "cut":
        n = [7, 8, 8, 12, 16][gi]
        o = brilliant(n, m, table=0.55, crown=0.34, pav=0.9)
        o.rotation_euler = (R(58), 0, R(rng.uniform(-10, 10)))    # table toward the viewer, crown up
        if gi == 0:   # chipped: a corner of the stone broken away, and the table scuffed
            boolean(o, box(0.8, 0.8, 0.8, loc=(0.85, -0.3, 0.45), rot=(R(30), R(20), R(40))))
            boolean(o, box(0.5, 0.5, 0.5, loc=(-0.75, 0.2, -0.5), rot=(R(10), R(45), 0)))
        elif gi == 1:  # flawed: one nick and a dark inclusion
            boolean(o, box(0.35, 0.35, 0.35, loc=(0.9, 0.0, 0.1), rot=(R(30), R(20), R(40))))
            box(0.5, 0.015, 0.03, loc=(-0.1, -0.2, 0.1), rot=(R(58), R(20), 0), m=M("incl", (0.02, 0.02, 0.02), rough=0.6, grime=0, dirt=0))
    else:
        dome = ball(1.0, scale=(1.0, 0.78, 0.5), m=m, seg=48)
        boolean(dome, box(3, 3, 2, loc=(0, 0, -1.0)))
        bpy.ops.object.select_all(action="DESELECT"); dome.select_set(True); bpy.context.view_layer.objects.active = dome
        bpy.ops.object.modifier_apply(modifier="bool")
        dome.rotation_euler = (R(62), 0, 0)
        if kind == "marrow" or gi == 0:   # rough: lumpy, pitted nodule
            displace(dome, [0.18, 0.1, 0.05, 0.03, 0.02][gi] + (0.06 if kind == "marrow" else 0), 0.35, seed=gi + 3, sub=2)
        if gi == 1:
            box(1.3, 0.04, 0.012, loc=(0.1, -0.3, 0.2), rot=(R(62), R(25), 0), m=M("crack", (0.03, 0.02, 0.02), rough=0.6, grime=0, dirt=0))
        if kind == "umbral":  # a rim of violet light where the black stone meets the air
            torus(0.98, 0.02, rot=(R(62), 0, 0), loc=(0, 0.0, 0.0), m=glow(p["glow"], [0.3, 0.5, 0.8, 1.2, 1.6][gi]), maj=64, mn=4)
            dome.scale = (1, 1, 1)
        if kind == "marrow":  # pores and a faint vein for the higher grades
            if gi >= 3:
                tube([(-0.6, -0.4, 0.1), (-0.1, -0.5, 0.3), (0.5, -0.42, 0.05)], 0.02, m=glow((0.85, 0.75, 0.55), 0.6 + gi * 0.4))
    if gi == 4:   # cosmic: a starfield caught inside, rays of light at the girdle, and a halo past the stone
        for k in range(22):
            ball(0.022, loc=(rng.uniform(-0.5, 0.5), rng.uniform(-0.6, -0.4), rng.uniform(-0.35, 0.45)), m=glow((1.0, 0.95, 0.85), 7))
        col = p["glow"] or (0.95, 0.9, 0.8)
        h = torus(1.12, 0.022, rot=(R(80), 0, R(12)), m=glow(col, 2.4), maj=96, mn=6)
        h.name = "nofit_halo"
        for k in range(8):
            a = k * 45 + 22
            r = cyl(0.012, 0.22, loc=(math.cos(R(a)) * 1.08, -0.2, math.sin(R(a)) * 1.08), rot=(0, R(90 - a), 0), r2=0.0, m=glow(col, 2.0), v=6)
            r.name = f"nofit_ray{k}"


for _k in SHARDS:
    for _gi, _g in enumerate(GRADES):
        ITEMS[f"shards/{_k}_{_g}"] = ((1, 1), (lambda k, g: (lambda: shard(k, g)))(_k, _g), dict(yaw=-12, elev=16, fill=FILL[_gi]))


# =================================================================== GLYPHS ==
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
    st = stone((0.035, 0.035, 0.04) if rare else (0.21, 0.21, 0.18), grime=0.9)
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
    # part of an endless set: an incised frame, an index row (a different count on every tablet),
    # and one rough, sheared edge where it was cut from a longer inscribed wall
    idx = list(GLYPHS).index(name)
    for (sx, sz, x, z) in ((0.6, 0.02, 0, 0.4), (0.6, 0.02, 0, -0.33), (0.02, 0.73, -0.3, 0.035), (0.02, 0.73, 0.3, 0.035)):
        cutters.append(box(sx, dep * 1.2, sz, loc=(x, y0 + 0.03, z)))
    for k in range(idx + 1):
        col, row = k % 6, k // 6
        cutters.append(cyl(0.012, dep * 2, loc=(-0.2 + col * 0.08, y0, -0.39 - row * 0.035), rot=(R(90), 0, 0), v=8))
    cut = join(cutters)
    shear = prism([(0.36, 0.5), (0.5, 0.5), (0.5, -0.5), (0.34, -0.5), (0.37, -0.2), (0.33, 0.05), (0.38, 0.3)], 0.5)
    boolean(tab, shear)
    if rare:
        fill = cut.copy(); fill.data = cut.data.copy(); link(fill)
        fill.location = (0, 0.045, 0)
        fill.data.materials.clear(); fill.data.materials.append(glow((0.25, 0.75, 0.6), 1.6))
    boolean(tab, cut)


for _g in GLYPHS:
    ITEMS[f"glyphs/{_g}"] = ((1, 1), (lambda g: (lambda: glyph(g)))(_g), dict(yaw=-16, elev=12))

run()
