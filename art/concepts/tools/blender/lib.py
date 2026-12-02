"""Blender helpers for SUBSTRATA item icons (run inside Blender 5.x).

Models are built in the XZ plane facing the camera at -Y (Z up). render_item()
normalizes the model to a 2-unit box, applies the D2-style 3/4 tilt, fits an
orthographic camera to the inventory cell aspect and renders at 4x (116 px/cell).
"""
import math
import os
import random
import bmesh
import bpy
from mathutils import Vector, Euler

CELL4 = 29 * 4


# ------------------------------------------------------------------ scene --
def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.textures, bpy.data.lights, bpy.data.cameras):
        for x in list(coll):
            if x.users == 0:
                coll.remove(x)


def setup_render(samples=48):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    # GPU only: OPTIX on the RTX card (CUDA as fallback). Never silently fall back to the CPU.
    prefs = bpy.context.preferences.addons["cycles"].preferences
    used = []
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        (prefs.refresh_devices if hasattr(prefs, "refresh_devices") else prefs.get_devices)()
        for d in prefs.devices:
            d.use = d.type == kind
        used = [f"{d.name} ({d.type})" for d in prefs.devices if d.use]
        if used:
            break
    if not used:
        raise RuntimeError("No Cycles GPU backend available (OPTIX/CUDA); refusing to render on the CPU")
    sc.cycles.device = "GPU"
    print("RENDER DEVICE:", prefs.compute_device_type, "->", ", ".join(used), flush=True)
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.transmission_bounces = 4
    sc.cycles.filter_width = 1.0
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    w = bpy.data.worlds.get("W") or bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.020, 0.020, 0.026, 1)
    bg.inputs["Strength"].default_value = 1.0


def sun(direction, strength, color, angle=4.0):
    ld = bpy.data.lights.new("sun", "SUN")
    ld.energy = strength
    ld.color = color
    ld.angle = math.radians(angle)
    o = bpy.data.objects.new("sun", ld)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
    return o


def link(o):
    bpy.context.scene.collection.objects.link(o)
    return o


def active():
    return bpy.context.view_layer.objects.active


# -------------------------------------------------------------- materials --
def _sock(node, name, kind=None, out=False):
    socks = node.outputs if out else node.inputs
    for s in socks:
        if s.name == name and (kind is None or s.type == kind):
            return s
    raise KeyError(f"{node.bl_idname}.{name}")


class NB:
    """Tiny node-graph builder."""
    def __init__(self, nt):
        self.nt = nt; self.N = nt.nodes

    def L(self, a, b):
        self.nt.links.new(a, b)

    def val(self, x):
        n = self.N.new("ShaderNodeValue"); n.outputs[0].default_value = x
        return n.outputs[0]

    def rgb(self, c):
        n = self.N.new("ShaderNodeRGB"); n.outputs[0].default_value = (*c, 1)
        return n.outputs[0]

    def math(self, op, a, b=0.0, clamp=False):
        n = self.N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, x in enumerate((a, b)):
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                self.L(x, n.inputs[i])
        return n.outputs[0]

    def maprange(self, x, a, b, c=0.0, d=1.0):
        n = self.N.new("ShaderNodeMapRange"); n.clamp = True
        self.L(x, n.inputs["Value"])
        n.inputs["From Min"].default_value = a; n.inputs["From Max"].default_value = b
        n.inputs["To Min"].default_value = c; n.inputs["To Max"].default_value = d
        return n.outputs["Result"]

    def mix(self, f, a, b):
        n = self.N.new("ShaderNodeMix"); n.data_type = "RGBA"
        fs = _sock(n, "Factor", "VALUE")
        if isinstance(f, (int, float)): fs.default_value = f
        else: self.L(f, fs)
        for nm, x in (("A", a), ("B", b)):
            s = _sock(n, nm, "RGBA")
            if isinstance(x, tuple): s.default_value = (*x, 1)
            else: self.L(x, s)
        return _sock(n, "Result", "RGBA", out=True)

    def mixf(self, f, a, b):
        return self.math("ADD", self.math("MULTIPLY", a, self.math("SUBTRACT", 1.0, f)), self.math("MULTIPLY", b, f))

    def noise(self, vec, scale, detail=6, rough=0.55, dist=0.0):
        n = self.N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        try: n.inputs["Distortion"].default_value = dist
        except KeyError: pass
        self.L(vec, n.inputs["Vector"])
        return n.outputs["Fac"]

    def voronoi(self, vec, scale):
        n = self.N.new("ShaderNodeTexVoronoi"); n.feature = "F1"
        n.inputs["Scale"].default_value = scale
        self.L(vec, n.inputs["Vector"])
        return n.outputs["Distance"]


def M(name, color, metal=0.0, rough=0.5, rust=0.0, rustcol=None, grime=0.6, bump=0.5, bscale=28.0,
      var=0.35, stain=0.0, staincol=(0.045, 0.006, 0.005), emit=None, estr=0.0, trans=0.0, ior=1.45,
      coat=0.0, wear=0.0, wearcol=None, seed=0.0, stripe=None, edge=None, dirt=0.35, scratch=None,
      edgecol=None, runes=None, crust=0.0, crustcol=(0.30, 0.29, 0.25)):
    """Weathered PBR material. rust/stain/wear/dirt are 0..1 coverage.
    Texture space is world space after normalization (items are ~2 units across).
    edge: brightening of convex edges (defaults on for metals); scratch: bright streaks."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    m["base"] = tuple(color); m["metal"] = metal; m["emit"] = tuple(emit) if emit else ()
    nt = m.node_tree; b = nt.nodes.get("Principled BSDF"); g = NB(nt)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    pos = geo.outputs["Position"]
    if seed:
        vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = "ADD"
        g.L(pos, vm.inputs[0]); vm.inputs[1].default_value = (seed * 3.1, seed * 1.7, seed * 2.3); pos = vm.outputs[0]
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 0.10; ao.samples = 8
    cav = g.math("SUBTRACT", 1.0, _sock(ao, "AO", out=True))
    aoi = nt.nodes.new("ShaderNodeAmbientOcclusion"); aoi.inputs["Distance"].default_value = 0.025; aoi.samples = 8
    aoi.inside = True
    convex = g.maprange(g.math("SUBTRACT", 1.0, _sock(aoi, "AO", out=True)), 0.15, 0.5)
    C = lambda n: g.maprange(n, 0.36, 0.64)           # stretch Blender noise to 0..1
    nfine = C(g.noise(pos, bscale, 10))
    nmid = C(g.noise(pos, 5.0, 8, 0.6))
    nbig = C(g.noise(pos, 1.6, 4))
    def mask(v, amount, soft=0.12):                   # v roughly 0..2
        t = 1.75 - 1.5 * amount
        return g.maprange(v, t, t + soft)
    c = g.mix(g.math("MULTIPLY", nmid, var), color, tuple(x * 0.4 for x in color))
    if stripe:  # (axis_index, freq, strength) wood grain / brushed lines
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); g.L(pos, sep.inputs[0])
        sinv = g.math("SINE", g.math("ADD", g.math("MULTIPLY", sep.outputs[stripe[0]], stripe[1]), g.math("MULTIPLY", nmid, 5.0)))
        c = g.mix(g.maprange(sinv, -1, 1, 0, stripe[2]), c, tuple(x * 0.45 for x in color))
    rough_s = g.math("ADD", rough, g.math("MULTIPLY", g.math("SUBTRACT", nmid, 0.5), 0.25))
    metal_s = g.val(metal)
    height = g.math("MULTIPLY", nfine, 0.6)
    if wear:  # chipped paint revealing wearcol (bare metal by default) on edges and in patches
        wm = mask(g.math("ADD", g.math("ADD", g.math("MULTIPLY", nmid, 0.7), g.math("MULTIPLY", nfine, 0.5)), g.math("MULTIPLY", convex, 1.2)), wear)
        c = g.mix(wm, c, wearcol or (0.32, 0.31, 0.30))
        rough_s = g.mixf(wm, rough_s, 0.45); metal_s = g.mixf(wm, metal_s, 0.0 if wearcol else 1.0)
        height = g.math("SUBTRACT", height, g.math("MULTIPLY", wm, 0.5))
    if rust:
        rm = mask(g.math("ADD", g.math("ADD", g.math("MULTIPLY", nmid, 0.8), g.math("MULTIPLY", cav, 1.4)), g.math("MULTIPLY", nfine, 0.4)), rust)
        rc = rustcol or (0.17, 0.06, 0.02)
        rcol = g.mix(nfine, rc, tuple(min(1, x * 2.0) for x in rc))
        c = g.mix(rm, c, rcol)
        rough_s = g.mixf(rm, rough_s, 0.92); metal_s = g.mixf(rm, metal_s, 0.0)
        height = g.math("ADD", height, g.math("MULTIPLY", rm, g.math("MULTIPLY", nfine, 1.2)))
    if edge is None:
        edge = 0.5 if metal > 0.5 else 0.0
    if edge:
        c = g.mix(g.math("MULTIPLY", convex, edge), c, edgecol or tuple(min(1, x * 1.9 + 0.08) for x in color))
    if crust:  # mineral crust: the item has been inside rock far longer than it has existed
        cm = mask(g.math("ADD", g.math("ADD", g.math("MULTIPLY", nmid, 0.9), g.math("MULTIPLY", cav, 1.2)), g.math("MULTIPLY", nfine, 0.5)), crust, 0.2)
        c = g.mix(cm, c, g.mix(nfine, crustcol, tuple(x * 0.5 for x in crustcol)))
        rough_s = g.mixf(cm, rough_s, 0.95); metal_s = g.mixf(cm, metal_s, 0.0)
        height = g.math("ADD", height, g.math("MULTIPLY", cm, 1.5))
    if scratch:
        vm2 = nt.nodes.new("ShaderNodeVectorMath"); vm2.operation = "MULTIPLY"
        g.L(pos, vm2.inputs[0]); vm2.inputs[1].default_value = (1.0, 1.0, 22.0)
        sc_ = g.maprange(g.noise(vm2.outputs[0], 30, 2), 0.62, 0.66)
        c = g.mix(g.math("MULTIPLY", sc_, scratch), c, tuple(min(1, x * 2.2 + 0.1) for x in color))
    if dirt:
        c = g.mix(g.math("MULTIPLY", g.maprange(g.math("ADD", nbig, g.math("MULTIPLY", nmid, 0.5)), 0.5, 1.3), dirt), c, (0.04, 0.035, 0.03))
    if stain:  # dried blood / fluid: blotches plus runs
        vm3 = nt.nodes.new("ShaderNodeVectorMath"); vm3.operation = "MULTIPLY"
        g.L(pos, vm3.inputs[0]); vm3.inputs[1].default_value = (4.0, 4.0, 0.6)
        runs = C(g.noise(vm3.outputs[0], 3, 3))
        sm = g.maprange(g.math("ADD", g.math("ADD", nbig, g.math("MULTIPLY", runs, 0.6)), g.math("MULTIPLY", nfine, 0.3)),
                        2.05 - 1.2 * stain, 2.11 - 1.2 * stain)
        c = g.mix(sm, c, staincol)
        rough_s = g.mixf(sm, rough_s, 0.3); metal_s = g.mixf(sm, metal_s, 0.0)
    if grime:
        c = g.mix(g.math("MULTIPLY", g.math("POWER", g.maprange(cav, 0.0, 0.7), 0.8), grime), c, (0.01, 0.009, 0.008))
    g.L(c, b.inputs["Base Color"])
    g.L(rough_s, b.inputs["Roughness"]); g.L(metal_s, b.inputs["Metallic"])
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value = bump
    bmp.inputs["Distance"].default_value = 0.02
    g.L(height, bmp.inputs["Height"]); g.L(bmp.outputs["Normal"], b.inputs["Normal"])
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = estr
    elif runes:  # etched script that glows faintly: iso-lines of a noise field, broken into strokes
        rcol, rstr = runes
        vm4 = nt.nodes.new("ShaderNodeVectorMath"); vm4.operation = "MULTIPLY"
        g.L(pos, vm4.inputs[0]); vm4.inputs[1].default_value = (1.0, 1.0, 2.5)
        iso = g.math("ABSOLUTE", g.math("SUBTRACT", g.noise(vm4.outputs[0], 4, 1, 0.3), 0.5))
        line = g.maprange(iso, 0.006, 0.002)
        segs = g.maprange(g.noise(pos, 6, 1), 0.53, 0.56)
        b.inputs["Emission Color"].default_value = (*rcol, 1)
        g.L(g.math("MULTIPLY", g.math("MULTIPLY", line, segs), rstr), b.inputs["Emission Strength"])
        c = g.mix(g.math("MULTIPLY", line, segs), c, (0.02, 0.01, 0.01))
    if trans:
        b.inputs["Transmission Weight"].default_value = trans
        b.inputs["IOR"].default_value = ior
    if coat:
        b.inputs["Coat Weight"].default_value = coat
    return m


def M_iridescent(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes.get("Principled BSDF"); g = NB(nt)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    f = g.math("ADD", lw.outputs["Facing"], g.math("MULTIPLY", g.noise(geo.outputs["Position"], 3, 3), 0.6))
    cr = nt.nodes.new("ShaderNodeValToRGB")
    els = cr.color_ramp.elements
    cols = [(0.6, 0.1, 0.5), (0.1, 0.3, 0.7), (0.1, 0.6, 0.5), (0.7, 0.6, 0.15), (0.7, 0.15, 0.25)]
    els[0].position = 0.0; els[0].color = (*cols[0], 1)
    els[1].position = 1.0; els[1].color = (*cols[-1], 1)
    for i, c in enumerate(cols[1:-1], 1):
        e = els.new(i / 4); e.color = (*c, 1)
    g.L(g.math("FRACT", g.math("MULTIPLY", f, 1.5)), cr.inputs["Fac"])
    g.L(cr.outputs["Color"], b.inputs["Base Color"])
    g.L(cr.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 0.6
    b.inputs["Roughness"].default_value = 0.08
    b.inputs["Coat Weight"].default_value = 1.0
    return m


# ------------------------------------------------------------- geometry ----
def _fin(o, m, smooth):
    if m is not None:
        o.data.materials.append(m)
    if smooth and o.type == "MESH":
        for p in o.data.polygons:
            p.use_smooth = True
    return o


def apply_scale(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)


def bevel(o, w, segs=2, angle=40):
    md = o.modifiers.new("bev", "BEVEL"); md.width = w; md.segments = segs
    md.limit_method = "ANGLE"; md.angle_limit = math.radians(angle)
    return o


def subsurf(o, lv=2):
    md = o.modifiers.new("sub", "SUBSURF"); md.levels = lv; md.render_levels = lv
    return o


def displace(o, strength, size=0.3, kind="CLOUDS", seed=0, sub=2):
    if sub:
        subsurf(o, sub)
    t = bpy.data.textures.new(f"d{random.random()}", kind)
    if kind == "CLOUDS":
        t.noise_scale = size; t.noise_depth = 2
    elif kind == "VORONOI":
        t.noise_scale = size
    md = o.modifiers.new("disp", "DISPLACE"); md.texture = t; md.strength = strength
    md.texture_coords = "OBJECT"
    e = bpy.data.objects.new(f"dc{random.random()}", None); link(e)
    e.location = (seed * 1.37, seed * 2.11, seed * 0.73)
    md.texture_coords_object = e
    return o


def cyl(r, h, loc=(0, 0, 0), rot=(0, 0, 0), m=None, v=24, r2=None, smooth=True):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=h, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, radius2=r2, depth=h, location=loc, rotation=rot)
    return _fin(active(), m, smooth)


def box(sx, sy, sz, loc=(0, 0, 0), rot=(0, 0, 0), m=None, bev=0.0, segs=2):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = active(); o.scale = (sx, sy, sz); apply_scale(o)
    if bev:
        bevel(o, bev, segs)
    return _fin(o, m, False)


def ball(r, loc=(0, 0, 0), scale=(1, 1, 1), m=None, rot=(0, 0, 0), seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc, rotation=rot)
    o = active(); o.scale = scale; apply_scale(o)
    return _fin(o, m, True)


def torus(R, r, loc=(0, 0, 0), rot=(0, 0, 0), m=None, maj=48, mn=12):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=maj, minor_segments=mn,
                                     location=loc, rotation=rot)
    return _fin(active(), m, True)


def tube(pts, r, m=None, closed=False, taper=None, res=6):
    cu = bpy.data.curves.new(f"c{random.random()}", "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True
    sp = cu.splines.new("NURBS"); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        q = tuple(q) + (0,) * (3 - len(q))
        p.co = (*q, 1)
    sp.use_endpoint_u = True; sp.order_u = min(4, len(pts)); sp.resolution_u = res
    sp.use_cyclic_u = closed
    o = bpy.data.objects.new(f"t{random.random()}", cu); link(o)
    if m: o.data.materials.append(m)
    return o


def prism(pts, depth, m=None, loc=(0, 0, 0), rot=(0, 0, 0), bev=0.0, segs=1, angle=30):
    """Extrude a 2D outline (x, z) along Y. Bevel gives blade edges / chamfers."""
    me = bpy.data.meshes.new("p"); bm = bmesh.new()
    vs = [bm.verts.new((x, -depth / 2, z)) for x, z in pts]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    moved = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, depth, 0), verts=moved)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("p", me); link(o)
    o.location = loc; o.rotation_euler = rot
    if bev:
        bevel(o, bev, segs, angle)
    return _fin(o, m, False)


def text(s, size, loc=(0, 0, 0), m=None, depth=0.02, rot=(math.pi / 2, 0, 0)):
    cu = bpy.data.curves.new("txt", "FONT"); cu.body = s; cu.size = size; cu.extrude = depth
    cu.align_x = "CENTER"; cu.align_y = "CENTER"
    o = bpy.data.objects.new("txt", cu); link(o)
    o.location = loc; o.rotation_euler = rot
    if m: o.data.materials.append(m)
    return o


def boolean(o, cutter, op="DIFFERENCE"):
    md = o.modifiers.new("bool", "BOOLEAN"); md.object = cutter; md.operation = op
    try:
        md.solver = "EXACT"
        md.use_self = True
        md.use_hole_tolerant = True
    except (TypeError, AttributeError):
        pass
    cutter.hide_render = True; cutter.display_type = "WIRE"
    return o


def join(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    return active()


def dent(o, point, radius, depth, sub=3):
    """Push vertices in (needs geometry: applies a subdivision first)."""
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    md = o.modifiers.new("s", "SUBSURF"); md.levels = sub
    bpy.ops.object.modifier_apply(modifier=md.name)
    p = Vector(point)
    for v in o.data.vertices:
        d = (v.co - p).length
        if d < radius:
            v.co -= v.normal * depth * (1 - (d / radius) ** 2)
    return o


# --------------------------------------------------------------- render ----
def render_item(path, cw, ch, diag=0.0, yaw=-22.0, tilt=0.0, elev=18.0, fill=0.9, key=4.2, rim=2.6):
    """diag: in-plane rotation (deg) for diagonal weapons. yaw/elev give the 3/4 view."""
    objs = [o for o in bpy.data.objects if o.type in ("MESH", "CURVE", "FONT") and not o.hide_render
            and not o.name.startswith("nofit")]   # e.g. a halo that may extend past the fitted object
    root = bpy.data.objects.new("root", None); link(root)
    for o in bpy.data.objects:
        if o is not root and o.parent is None and o.type != "LIGHT":
            o.parent = root
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()

    def world_pts():
        pts = []
        for o in objs:
            ev = o.evaluated_get(dg)
            try:
                me = ev.to_mesh()
            except RuntimeError:
                continue
            mw = ev.matrix_world
            pts += [mw @ v.co for v in me.vertices]
            ev.to_mesh_clear()
        return pts

    pts = world_pts()
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    s = 2.0 / max(hi - lo)
    root.location = -(lo + hi) / 2 * s
    root.scale = (s, s, s)
    bpy.context.view_layer.update()
    # rotate about the centre: put root under a pivot
    piv = bpy.data.objects.new("pivot", None); link(piv)
    root.parent = piv
    piv.rotation_euler = Euler((math.radians(tilt), math.radians(diag), math.radians(yaw)), "XYZ")
    bpy.context.view_layer.update()

    cam_d = bpy.data.cameras.new("cam"); cam_d.type = "ORTHO"
    cam = bpy.data.objects.new("cam", cam_d); link(cam)
    bpy.context.scene.camera = cam
    cam.rotation_euler = Euler((math.radians(90 - elev), 0, 0), "XYZ")
    bpy.context.view_layer.update()
    R = cam.matrix_world.to_3x3()
    right, up, fwd = R.col[0], R.col[1], -R.col[2]
    dg = bpy.context.evaluated_depsgraph_get()
    pts = world_pts()
    xs = [p.dot(right) for p in pts]; ys = [p.dot(up) for p in pts]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    bw, bh = max(xs) - min(xs), max(ys) - min(ys)
    W, H = cw * CELL4, ch * CELL4
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = W, H
    need = max(bw, bh * W / H) if W >= H else max(bh, bw * H / W)
    cam_d.ortho_scale = need / fill
    cam.location = right * cx + up * cy - fwd * 20
    cam_d.clip_end = 100
    sun((1.0, 1.15, -1.25), key, (1.0, 0.92, 0.80), 6)
    sun((-1.2, -0.6, -0.5), rim, (0.55, 0.66, 0.85), 3)
    sun((0.3, 1.0, 0.6), 0.35, (0.6, 0.5, 0.45), 20)   # faint bounce from below-front
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------- runner ----
ITEMS = {}  # key "cat/slug" -> (size, fn, view)
OUT_ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..", "out", "v3"))


def item(key, size, **view):
    def deco(fn):
        ITEMS[key] = (size, fn, view)
        return fn
    return deco


def run():
    import sys
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    keys = [k for k in ITEMS if not argv or k in argv or k.split("/")[0] in argv or k.split("/")[1] in argv]
    setup_render()
    for k in keys:
        size, fn, view = ITEMS[k]
        cat, slug = k.split("/")
        os.makedirs(os.path.join(OUT_ROOT, cat), exist_ok=True)
        clear()
        random.seed(k)
        fn()
        render_item(os.path.join(OUT_ROOT, cat, slug + "_4x.png"), *size, **view)
        print("RENDERED", k, flush=True)
