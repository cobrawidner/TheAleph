"""Workings stairs down (art director, 2026-12-06), modelled because ChatGPT never kept the geometry.

The idea (user's structural reference): a squat, square, walled enclosure standing on the floor, waist
high on the marine, corner pillars, open at the top; a doorway in the front-left face; inside, steps
that really go DOWN below the floor and out of sight.

Why a U-turn and not a straight flight away from the doorway: the game camera looks down at 30 degrees,
so a flight running away from the camera at a walkable 37-40 degrees hides behind the shaft's front edge
(the sightline in that plane is 39 degrees); it reads as a flat ramp or nothing (the first renders of
this file did exactly that). A flight coming TOWARD the camera shows every riser face-on to the key
light. So: the doorway (in the Stairs tile's half of the down-left face) opens onto a grated catwalk
along the right wall, it reaches a landing across the back, and the flight drops from there toward the
front along the left half, passes under the front wall with full headroom (~1.35 units, the marine is
1.18) and carries on under the floor, out of sight. A guard rail runs along the catwalk's open edge
(a real drop, so the rail makes sense). Walls on all four sides.

Style: Workings rusted, riveted colony steel; worn hazard band; yellow nosings; a caged sodium lamp
on the back wall over the head of the flight; materials darken with depth so the flight fades to black.

Rendered with the game camera (orthographic, rotation (60, 0, 45), a tile edge projects to (32, 16) at
1x) at 4x; tools/stairs_cut.py shrinks it to the 1x sprite (props.py grade, binary alpha).

  blender --background --factory-startup --python stairs_down.py -- OUT_DIR      (STAIRS_DEBUG=1: flight only)

Units: 1 Blender unit = one tile edge; height 1 unit = 39 px at 1x (marine 46 px = 1.18 units).
Game tile x = Blender +X, game tile y = Blender -Y: footprint X 0..2, Y -2..0; its front corner (the
Stairs tile's down corner) is (2, -2, 0). Doorway in the -Y face (screen down-left), X 1.26..1.80.
The canvas centre (320, 320 at 4x) is the footprint centre (1, -1, 0), so the 1x anchor is exact.
"""
import math
import os
import sys

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402
import mats  # noqa: E402

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.dirname(os.path.abspath(__file__))
PX = 45.2548 * 4          # px per unit at 4x
W, H = 640, 640           # 4x canvas, footprint centre at its centre

WALL_H = 0.50             # wall plate top (coping +0.05, posts +0.16): waist-high on the marine
T = 0.16                  # wall thickness
POST = 0.26               # corner pillar
X0, X1, Y0, Y1 = 0.0, 2.0, -2.0, 0.0
IX0, IX1, IY0, IY1 = X0 + T, X1 - T, Y0 + T, Y1 - T     # inside the walls
SPLIT = 1.28              # catwalk (right, X SPLIT..IX1) | flight pit (left, X IX0..SPLIT)
DOOR = (1.26, 1.80)       # doorway in the front (-Y) wall, on the Stairs tile, onto the catwalk
BACK = -0.48              # back landing: Y BACK..IY1, full width, floor level
RISE, RUN = 0.16, 0.21    # 37 degrees
STEPS = 14
DECK = 0.05               # catwalk / landing plate thickness


def holdout(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    h = nt.nodes.new("ShaderNodeHoldout")
    nt.links.new(h.outputs[0], out.inputs[0])
    return m


def B(x0, x1, y0, y1, z0, z1, m, bev=0.0):
    """Axis-aligned box from its extents."""
    return lib.box(x1 - x0, y1 - y0, z1 - z0, loc=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), m=m, bev=bev)


def rivets(p0, p1, n, m, r=0.016):
    for i in range(n):
        t = (i + 0.5) / n
        lib.ball(r, loc=tuple(a + (b - a) * t for a, b in zip(p0, p1)), m=m, seg=8)


def hazard(x0, x1, y0, y1, z0, z1, along, n, yel, blk):
    """A row of alternating yellow / black blocks splitting the box along 'x' or 'y'."""
    for i in range(n):
        if along == "x":
            a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            B(a, b, y0, y1, z0, z1, yel if i % 2 == 0 else blk)
        else:
            a, b = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
            B(x0, x1, a, b, z0, z1, yel if i % 2 == 0 else blk)


_deep = {}


def deep(name, f):
    """Dark steel that gets darker with depth (f = 1 at the floor -> 0.1): the light from above dies
    off, so the flight fades out of sight instead of stopping."""
    f = round(max(0.1, min(1.0, f)), 2)
    k = (name, f)
    if k not in _deep:
        lit = name in ("tread", "riser")      # painted service steel: catches the light, not the dark world
        c = (0.30, 0.28, 0.25) if lit else (0.11, 0.105, 0.10)
        _deep[k] = lib.M(f"{name}{f:.2f}", tuple(x * f for x in c), metal=0.25 if lit else 1, rough=0.7 if lit else 0.5,
                         rust=0.35, rustcol=(0.17 * f, 0.06 * f, 0.02 * f), edge=0.5 * f)
    return _deep[k]


def fz(z):
    return 1.0 + z / 1.3


def build():
    # matte-ish painted plate: a full metal goes black against the dark world and reads as a hole at 1x;
    # these values sit with the Workings wall_panel tiles
    plate = lib.M("plate_out", (0.30, 0.285, 0.26), metal=0.35, rough=0.62, rust=0.5, edge=0.5)
    steel = lib.M("steel_trim", (0.38, 0.37, 0.35), metal=0.5, rough=0.5, rust=0.4, edge=0.6)
    dark = lib.M("post", (0.17, 0.16, 0.15), metal=0.45, rough=0.55, rust=0.45, edge=0.5)
    grate = mats.darksteel(rust=0.3)
    hz_y = mats.paint((0.62, 0.42, 0.06), wear=0.55)
    hz_k = mats.paint((0.035, 0.03, 0.03), wear=0.3)

    # ---- walls, floor to plate top, all four sides; the doorway in the front wall
    B(X0, IX0, Y0, Y1, 0, WALL_H, plate)
    B(IX1, X1, Y0, Y1, 0, WALL_H, plate)
    B(IX0, IX1, IY1, Y1, 0, WALL_H, plate)
    B(IX0, DOOR[0], Y0, IY0, 0, WALL_H, plate)
    B(DOOR[1], IX1, Y0, IY0, 0, WALL_H, plate)

    # dark liner on the inner faces the camera sees (left and back walls), so the eye goes to the flight
    liner = lib.M("liner", (0.07, 0.065, 0.06), metal=1, rough=0.6, rust=0.35, rustcol=(0.09, 0.04, 0.02), edge=0.3)
    B(IX0, IX0 + 0.008, IY0, IY1, 0.0, WALL_H, liner)
    B(IX0, IX1, IY1 - 0.008, IY1, 0.0, WALL_H, liner)
    for k in range(1, 4):                          # liner seams / stiffeners
        y = IY0 + (IY1 - IY0) * k / 4
        B(IX0, IX0 + 0.03, y - 0.02, y + 0.02, 0.0, WALL_H, dark)
        x = IX0 + (IX1 - IX0) * k / 4
        B(x - 0.02, x + 0.02, IY1 - 0.03, IY1, 0.0, WALL_H, dark)

    # ---- below the floor: the pit under the flight (left half), dark and darker down; the passage
    # runs on under the front wall and out under the room floor (hidden by the holdout)
    zs = [-0.004, -0.3, -0.6, -0.9, -1.2, -1.6, -2.4, -3.2]
    for za, zb in zip(zs[1:], zs[:-1]):
        m = deep("pit", fz((za + zb) / 2))
        B(X0, IX0, Y0 - 3.0, Y1, za, zb, m)                 # left wall, on out under the floor
        B(SPLIT, SPLIT + 0.12, Y0 - 3.0, BACK, za, zb, m)    # the catwalk's under-structure
        B(IX0, SPLIT + 0.12, IY1, Y1, za, zb, m)             # back wall
    B(IX0, SPLIT + 0.12, Y0 - 3.0, Y0, -0.12, -0.004, deep("pit", 0.9))   # floor slab over the passage

    # ---- catwalk (right) and back landing at floor level: grated plate, hazard edge on the drop
    B(SPLIT, IX1, IY0, BACK, -DECK, 0.0, grate, bev=0.004)
    B(IX0, IX1, BACK, IY1, -DECK, 0.0, grate, bev=0.004)
    for k in range(1, 8):                                    # grating bars read as fine ribs
        y = IY0 + (BACK - IY0) * k / 8
        B(SPLIT + 0.03, IX1 - 0.03, y - 0.008, y + 0.008, 0.0, 0.006, dark)
    hazard(SPLIT, SPLIT + 0.05, IY0, BACK, -DECK, 0.004, "y", 9, hz_y, hz_k)
    hazard(IX0, SPLIT, BACK, BACK + 0.05, -DECK, 0.004, "x", 5, hz_y, hz_k)   # head of the flight
    # catwalk deck's side plate down into the pit (seen edge-on, holds it up)
    B(SPLIT, SPLIT + 0.02, IY0, BACK, -0.30, -DECK, dark)

    # ---- guard rail along the catwalk's open edge: posts, top and mid rails; open at the head of the flight
    rx = SPLIT + 0.03
    posts = [IY0 + 0.06, (IY0 + BACK) / 2, BACK - 0.04]
    for py in posts:
        B(rx - 0.02, rx + 0.02, py - 0.02, py + 0.02, 0.0, 0.42, steel)
    for z in (0.42, 0.22):
        lib.tube([(rx, IY0 + 0.06, z), (rx, BACK - 0.04, z)], 0.016, m=steel)

    # ---- the flight: from the back landing down toward the front, under the front wall and beyond
    y = BACK
    for i in range(1, STEPS + 1):
        top = -i * RISE
        f = fz(top)
        y0 = y - RUN
        B(IX0 + 0.01, SPLIT - 0.005, y0 - 0.02, y, top - 0.04, top, deep("tread", f), bev=0.004)          # tread
        B(IX0 + 0.01, SPLIT - 0.005, y - 0.012, y, top, top + RISE, deep("riser", f))                 # riser (faces -Y, lit)
        nf = max(f, 0.06)
        nm = mats.paint((0.70 * nf, 0.48 * nf, 0.07 * nf), wear=0.25)
        B(IX0 + 0.01, SPLIT - 0.005, y0 - 0.022, y0 + 0.03, top - 0.04, top + 0.006, nm)               # nosing
        y = y0
    # wall-side handrail down the flight, on brackets
    p0 = (IX0 + 0.05, BACK - 0.05, 0.40)
    p1 = (IX0 + 0.05, BACK - STEPS * RUN, 0.40 - STEPS * RISE)
    lib.tube([p0, p1], 0.016, m=steel)
    for kk in range(0, STEPS, 3):
        t = kk / STEPS
        q = tuple(a + (b - a) * t for a, b in zip(p0, p1))
        B(IX0, q[0], q[1] - 0.012, q[1] + 0.012, q[2] - 0.012, q[2] + 0.012, deep("brk", fz(q[2] - 0.4)))

    # ---- coping: a flat cap on every wall top, inside the footprint
    CZ, cap = WALL_H, 0.05
    B(X0, X1, Y1 - T - 0.01, Y1, CZ, CZ + cap, steel, bev=0.008)
    B(X0, X0 + T + 0.01, Y0, Y1, CZ, CZ + cap, steel, bev=0.008)
    B(X1 - T - 0.01, X1, Y0, Y1, CZ, CZ + cap, steel, bev=0.008)
    B(X0, DOOR[0], Y0, Y0 + T + 0.01, CZ, CZ + cap, steel, bev=0.008)
    B(DOOR[1], X1, Y0, Y0 + T + 0.01, CZ, CZ + cap, steel, bev=0.008)

    # ---- the two faces the camera sees: stiffeners, hazard band, rivet rows, kick plate
    for a in (0.70,):
        B(a - 0.025, a + 0.025, Y0 - 0.025, Y0, 0.06, WALL_H - 0.02, plate)
    for i in range(1, 4):
        a = Y0 + POST + (Y1 - Y0 - 2 * POST) * i / 4
        B(X1, X1 + 0.025, a - 0.025, a + 0.025, 0.06, WALL_H - 0.02, plate)
    hazard(X0 + POST, DOOR[0] - 0.035, Y0 - 0.012, Y0, WALL_H - 0.12, WALL_H - 0.04, "x", 7, hz_y, hz_k)
    hazard(X1, X1 + 0.012, Y0 + POST, Y1 - POST, WALL_H - 0.12, WALL_H - 0.04, "y", 13, hz_y, hz_k)
    for z in (0.11, WALL_H - 0.17):
        rivets((X0 + POST, Y0 - 0.008, z), (DOOR[0] - 0.05, Y0 - 0.008, z), 6, steel)
        rivets((X1 + 0.008, Y0 + POST, z), (X1 + 0.008, Y1 - POST, z), 9, steel)
    B(X0 + POST, DOOR[0], Y0 - 0.018, Y0, 0, 0.06, dark)
    B(X1, X1 + 0.018, Y0 + POST, Y1 - POST, 0, 0.06, dark)

    # ---- corner pillars, standing proud of the coping, capped and riveted
    PH = WALL_H + 0.16
    for cx, cy in ((X0, Y0), (X1, Y0), (X0, Y1), (X1, Y1)):
        px0 = X0 if cx == X0 else X1 - POST
        py0 = Y0 if cy == Y0 else Y1 - POST
        B(px0, px0 + POST, py0, py0 + POST, 0, PH, dark, bev=0.015)
        B(px0 + 0.02, px0 + POST - 0.02, py0 + 0.02, py0 + POST - 0.02, PH, PH + 0.04, steel, bev=0.01)
        for z in (0.12, PH - 0.12):
            if cy == Y0:
                rivets((px0 + 0.05, py0 - 0.004, z), (px0 + POST - 0.05, py0 - 0.004, z), 2, steel, r=0.02)
            if cx == X1:
                rivets((px0 + POST + 0.004, py0 + 0.05, z), (px0 + POST + 0.004, py0 + POST - 0.05, z), 2, steel, r=0.02)

    # ---- doorway: channel jambs and a hazard-striped threshold onto the catwalk
    for jx in DOOR:
        B(jx - 0.035, jx + 0.035, Y0 - 0.02, IY0 + 0.01, 0, WALL_H + cap, steel, bev=0.006)
    hazard(DOOR[0] + 0.035, DOOR[1] - 0.035, Y0, IY0, -0.03, 0.006, "x", 6, hz_y, hz_k)

    # ---- caged sodium lamp on the back wall over the head of the flight
    lx, ly, lz = (IX0 + SPLIT) / 2, IY1 - 0.07, 0.40
    B(lx - 0.07, lx + 0.07, IY1 - 0.02, IY1, lz - 0.07, lz + 0.07, dark)
    lib.ball(0.04, loc=(lx, ly, lz), m=mats.glow((1.0, 0.55, 0.16), s=8.0))
    for kk in range(3):
        cx = lx - 0.05 + 0.05 * kk
        B(cx - 0.005, cx + 0.005, ly - 0.06, ly - 0.05, lz - 0.05, lz + 0.05, dark)
    pl = bpy.data.lights.new("lamp", "POINT")
    pl.energy = 6
    pl.color = (1.0, 0.62, 0.30)
    pl.shadow_soft_size = 0.04
    o = bpy.data.objects.new("lamp", pl)
    o.location = (lx, ly - 0.09, lz)
    lib.link(o)

    # ---- the room floor around it: holdout, so nothing below floor level shows outside the footprint
    hm = holdout("floor_holdout")
    for (xa, xb, ya, yb) in ((-6, 8, -8, Y0), (-6, 8, Y1, 6), (-6, X0, Y0, Y1), (X1, 8, Y0, Y1)):
        B(xa, xb, ya, yb, -0.0012, -0.0002, hm)


def camera(target=(1.0, -1.0, 0.0)):
    cd = bpy.data.cameras.new("cam")
    cd.type = "ORTHO"
    cd.ortho_scale = max(W, H) / PX
    cd.clip_end = 100
    cam = bpy.data.objects.new("cam", cd)
    lib.link(cam)
    cam.rotation_euler = (math.radians(60), 0, math.radians(45))
    view = cam.rotation_euler.to_matrix() @ Vector((0, 0, -1))
    cam.location = Vector(target) - view * 30
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = W, H
    return cam


def lights():
    # key from the screen's upper left onto the left (doorway) face, D1-style; dim cool fill on the right
    lib.sun((0.22, 0.62, -0.75), 4.2, (1.0, 0.88, 0.74))
    lib.sun((-0.70, 0.15, -0.70), 0.7, (0.62, 0.70, 0.85))


def render(name, cam, pts):
    sc = bpy.context.scene
    path4 = os.path.join(OUT, name + "_4x.png")
    sc.render.filepath = path4
    bpy.ops.render.render(write_still=True)
    with open(os.path.join(OUT, name + "_points4x.txt"), "w") as f:
        for k, p in pts.items():
            a = world_to_camera_view(sc, cam, Vector(p))
            f.write("%s %f %f\n" % (k, a.x * W, (1 - a.y) * H))
    print("RENDERED", path4, flush=True)


def debug_hide():
    """STAIRS_DEBUG=1: drop the walls, coping and pillars to check what is inside."""
    for o in list(bpy.data.objects):
        if o.type == "MESH" and min((o.matrix_world @ Vector(c)).z for c in o.bound_box) > 0.05:
            bpy.data.objects.remove(o, do_unlink=True)
        elif o.type == "MESH" and max((o.matrix_world @ Vector(c)).z for c in o.bound_box) > WALL_H - 0.05:
            bpy.data.objects.remove(o, do_unlink=True)


def main():
    lib.clear()
    lib.setup_render(samples=128)
    bpy.context.scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.25
    build()
    if os.environ.get("STAIRS_DEBUG"):
        debug_hide()
    cam = camera()
    lights()
    render("stairs_down", cam, {"centre": (1, -1, 0), "front": (2, -2, 0), "left": (0, -2, 0), "right": (2, 0, 0), "back": (0, 0, 0)})


if __name__ == "__main__":
    main()
