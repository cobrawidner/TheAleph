"""Workings stairs down, modelled (ChatGPT could not keep the geometry straight): a 2x2-tile walled
stairwell head with a doorway in the down-left wall and a real flight dropping more than a storey
inside, under the back wall. Rendered with the game's camera (true 2:1 isometric, orthographic) at 4x,
then box-filtered to 1x with binary alpha; writes the sprite and its anchor (the footprint centre).

  blender --background --factory-startup --python stairs_down.py -- OUT_DIR

Units: 1 Blender unit = one tile edge. Game tile x = Blender +X, game tile y = Blender -Y, so the
footprint is X 0..2, Y -2..0 and its front corner (the Stairs tile's down corner) is (2, -2, 0).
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
PX = 45.2548 * 4          # px per unit at 4x (a tile edge projects to (32, 16) at 1x)
W, H = 640, 520           # 4x canvas

WALL_H = 0.80             # chest height on a 1.2-unit (46 px) marine
SIDE_T = 0.42             # the side walls are thick so the flight sits in a narrow shaft
BACK_T = 0.16
FRONT_T = 0.16
DEPTH = 3.2               # how far the shaft goes down
STEPS = 16
RISE = 0.17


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


def build():
    steel = mats.steel(rust=0.55)
    dark = mats.darksteel(rust=0.45)
    plate = mats.iron(rust=0.6)
    hazard = mats.paint((0.55, 0.38, 0.05), wear=0.6)
    x0, x1, y0, y1 = 0.0, 2.0, -2.0, 0.0
    ix0, ix1 = x0 + SIDE_T, x1 - SIDE_T          # the shaft between the side walls
    iy0, iy1 = y0 + FRONT_T, y1 - BACK_T
    zb = -DEPTH
    # Side walls (left = low X, right = high X), floor to cap, and down the shaft inside.
    for xa, xb in ((x0, ix0), (ix1, x1)):
        lib.box(xb - xa, y1 - y0, WALL_H - zb, loc=((xa + xb) / 2, (y0 + y1) / 2, (WALL_H + zb) / 2), m=plate, bev=0.01)
    # Back wall (high Y side), full width, down the shaft too: the flight runs on under it.
    lib.box(ix1 - ix0, BACK_T, WALL_H, loc=((ix0 + ix1) / 2, iy1 + BACK_T / 2, WALL_H / 2), m=plate, bev=0.01)
    lib.box(ix1 - ix0, 0.6, 0.12, loc=((ix0 + ix1) / 2, iy1 + 0.3, -0.06), m=dark)          # the floor slab over the flight's foot
    # Front wall stubs either side of the doorway, and a lintel-less doorway framed by posts.
    door0, door1 = ix0, ix1
    # Caps: a thick flat rim along the top of every wall.
    cap_h, cap_o = 0.08, 0.04
    lib.box(x1 - x0 + 2 * cap_o, BACK_T + 2 * cap_o, cap_h, loc=(1.0, iy1 + BACK_T / 2, WALL_H + cap_h / 2), m=steel, bev=0.012)
    for xa, xb in ((x0, ix0), (ix1, x1)):
        lib.box(xb - xa + 2 * cap_o, y1 - y0 + 2 * cap_o, cap_h, loc=((xa + xb) / 2, (y0 + y1) / 2, WALL_H + cap_h / 2), m=steel, bev=0.012)
        # hazard band just under the cap on the outside faces
        lib.box(xb - xa + 0.01, y1 - y0 + 0.01, 0.07, loc=((xa + xb) / 2, (y0 + y1) / 2, WALL_H - 0.06), m=hazard)
    # Corner posts, a little taller than the walls.
    for cx, cy in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        px = min(max(cx, x0 + 0.13), x1 - 0.13)
        py = min(max(cy, y0 + 0.13), y1 - 0.13)
        lib.box(0.26, 0.26, WALL_H + 0.18, loc=(px, py, (WALL_H + 0.18) / 2), m=dark, bev=0.02)
        lib.box(0.32, 0.32, 0.05, loc=(px, py, WALL_H + 0.18), m=steel, bev=0.01)
    # Doorway jambs: vertical channels on the inner edges of the side walls at the front.
    for jx in (door0, door1):
        lib.box(0.06, 0.10, WALL_H, loc=(jx, y0 + 0.05, WALL_H / 2), m=steel, bev=0.008)
    # Threshold plate at floor level in the doorway.
    lib.box(door1 - door0, 0.22, 0.03, loc=((door0 + door1) / 2, y0 + 0.11, 0.015), m=hazard)
    # The flight: treads from the doorway down along +Y, each RISE lower, carrying on under the back wall.
    run = (iy1 - iy0 + 0.6) / (STEPS - 4)
    for i in range(STEPS):
        top = -i * RISE - 0.03
        y = y0 + 0.22 + i * run
        lib.box(ix1 - ix0 - 0.02, run + 0.02, 0.05, loc=((ix0 + ix1) / 2, y + run / 2, top - 0.025), m=dark, bev=0.006)
        lib.box(ix1 - ix0 - 0.02, 0.03, RISE, loc=((ix0 + ix1) / 2, y + 0.015, top - RISE / 2 + 0.0), m=steel)
    # Stringer rails on both sides of the flight.
    ang = math.atan2(RISE, run)
    length = math.hypot(STEPS * run, STEPS * RISE)
    for sx in (ix0 + 0.03, ix1 - 0.03):
        lib.box(0.05, length, 0.12, loc=(sx, y0 + 0.22 + STEPS * run / 2, -STEPS * RISE / 2 - 0.05),
                rot=(-ang, 0, 0), m=steel)
    # Caged sodium lamp on the back-right post (high X, high Y = the far corner on screen).
    lx, ly, lz = x1 - 0.13, y1 - 0.13, WALL_H + 0.30
    lib.ball(0.07, loc=(lx, ly, lz), m=mats.glow((1.0, 0.55, 0.15), s=6.0))
    for k in range(4):
        a = k * math.pi / 2
        lib.box(0.012, 0.012, 0.18, loc=(lx + 0.08 * math.cos(a), ly + 0.08 * math.sin(a), lz), m=dark)
    pl = bpy.data.lights.new("lamp", "POINT")
    pl.energy = 18
    pl.color = (1.0, 0.6, 0.25)
    pl.shadow_soft_size = 0.05
    o = bpy.data.objects.new("lamp", pl)
    o.location = (lx, ly, lz)
    lib.link(o)
    # The floor around it: a holdout plane with the shaft cut out, so nothing below the floor shows
    # outside the shaft (and the render stays transparent where the game's floor is).
    hm = holdout("floor_holdout")
    for (xa, xb, ya, yb) in ((-4, 6, -6, y0), (-4, 6, y1, 4), (-4, x0, y0, y1), (x1, 6, y0, y1),
                             (x0, ix0, y0, y1), (ix1, x1, y0, y1), (ix0, ix1, iy1, y1)):
        lib.box(xb - xa, yb - ya, 0.001, loc=((xa + xb) / 2, (ya + yb) / 2, -0.0006), m=hm)


def camera():
    cd = bpy.data.cameras.new("cam")
    cd.type = "ORTHO"
    cd.ortho_scale = max(W, H) / PX
    cam = bpy.data.objects.new("cam", cd)
    lib.link(cam)
    cam.rotation_euler = (math.radians(60), 0, math.radians(45))
    view = cam.rotation_euler.to_matrix() @ Vector((0, 0, -1))
    target = Vector((1.0, -1.0, 0.35))
    cam.location = target - view * 20
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = W, H
    return cam


def main():
    lib.clear()
    lib.setup_render(samples=96)
    sc = bpy.context.scene
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
    build()
    cam = camera()
    # One warm key from the upper left of the screen, a faint cool rim from behind right.
    lib.sun((0.10, 0.60, -0.78), 3.2, (1.0, 0.86, 0.70))
    lib.sun((-0.35, -0.75, -0.55), 0.9, (0.55, 0.65, 0.85))
    path4 = os.path.join(OUT, "stairs_down_4x.png")
    sc.render.filepath = path4
    bpy.ops.render.render(write_still=True)
    a = world_to_camera_view(sc, cam, Vector((1.0, -1.0, 0.0)))
    with open(os.path.join(OUT, "stairs_down_anchor4x.txt"), "w") as f:
        f.write("%f %f\n" % (a.x * W, (1 - a.y) * H))
    print("RENDERED", path4, flush=True)


main()
