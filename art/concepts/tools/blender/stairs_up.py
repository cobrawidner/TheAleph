"""Workings stairs up (art director, 2026-12-06): a flight built INTO the back wall, not stuck on its face.

The idea (user's structural reference): a substantial flight climbing toward the upper right into the
back-wall mass, a solid wall on its far side, an opening high in the wall it disappears into, and a fan
of curved steps spreading onto the floor at its foot, so the bottom reads as an inviting entrance.

Geometry (1 unit = one tile edge; 1 unit of height = 39 px at 1x; marine 1.18 units):
  * Footprint 2 tiles along the wall x 2 deep, in front of an up-right wall (the wall tiles at tile y-1
    are Blender Y 0..1). The sprite also paints the two wall tiles behind: a riveted steel portal
    housing, taller than the room walls, because the opening needs headroom over the step at the wall
    (flight top 0.80 + 1.30 clearance), and that can't fit in a 1.43-unit wall.
  * Climbing away from the camera, every riser faces the key light: the steps read at 1x.
  * Two curved fan steps at the foot, then a straight flight between a full-height buttress (far side,
    screen left) and a low parapet with a pipe rail (near side, so the camera sees the flight), into a
    dark passage that keeps climbing through the wall; warm light spills from the top (the floor above).
  * Mirrored by the game for up-left walls.

  blender --background --factory-startup --python stairs_up.py -- OUT_DIR

Footprint X 0..2, Y -2..0 (game tile x = +X, tile y = -Y); wall tiles X 0..2, Y 0..1.
The canvas centre is the footprint centre (1, -1, 0), so the 1x anchor is exact.
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402
import mats  # noqa: E402
import stairs_down as sd  # noqa: E402  (B, hazard, rivets, holdout, deep, camera, lights, render)

B, hazard, rivets = sd.B, sd.hazard, sd.rivets
OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.dirname(os.path.abspath(__file__))
sd.OUT = OUT
sd.W, sd.H = 896, 1216

RISE, RUN = 0.16, 0.22
FAN = 2                  # curved steps at the foot
FLIGHT = 3               # straight steps in front of the wall
FX0, FX1 = 0.30, 1.62    # the flight between the buttress and the parapet
WALL_TOP = 1.43          # the game's wall face height
HOUSE_H = 2.30           # portal housing top
LINTEL = (FAN + FLIGHT) * RISE + 1.30


def build():
    plate = lib.M("plate_out", (0.30, 0.285, 0.26), metal=0.35, rough=0.62, rust=0.5, edge=0.5)
    steel = lib.M("steel_trim", (0.38, 0.37, 0.35), metal=0.5, rough=0.5, rust=0.4, edge=0.6)
    dark = lib.M("post", (0.17, 0.16, 0.15), metal=0.45, rough=0.55, rust=0.45, edge=0.5)
    step = lib.M("step", (0.30, 0.28, 0.25), metal=0.25, rough=0.7, rust=0.35, edge=0.5)
    nose = mats.paint((0.70, 0.48, 0.07), wear=0.3)
    hz_y = mats.paint((0.62, 0.42, 0.06), wear=0.55)
    hz_k = mats.paint((0.035, 0.03, 0.03), wear=0.3)
    cx = (FX0 + FX1) / 2
    top_fl = (FAN + FLIGHT) * RISE

    # ---- fan: curved steps spreading onto the floor (each a cylinder slice clipped to the footprint)
    y_foot = -FLIGHT * RUN                       # where the straight flight starts
    for i in range(FAN):
        r = (FX1 - FX0) / 2 + 0.04 + (FAN - 1 - i) * 0.26        # outermost 0.96: inside the footprint
        z1 = (i + 1) * RISE
        o = lib.cyl(r, z1, loc=(cx, y_foot, z1 / 2), m=step, v=48, smooth=False)
        cut = B(cx - 3, cx + 3, y_foot, y_foot + 3, -1, 3, None)          # keep the front half only
        lib.boolean(o, cut)
        bpy.data.objects.remove(cut, do_unlink=True)
        n = lib.torus(r - 0.02, 0.018, loc=(cx, y_foot, z1 - 0.012), m=nose, maj=48, mn=6)
        cut = B(cx - 3, cx + 3, y_foot, y_foot + 3, -1, 3, None)
        lib.boolean(n, cut)
        bpy.data.objects.remove(cut, do_unlink=True)
    # ---- straight flight up to the wall face and on into the passage through the wall
    for i in range(FLIGHT + 4):
        z1 = (FAN + i + 1) * RISE
        y0 = y_foot + i * RUN
        f = 1.0 if i < FLIGHT else max(0.15, 1.0 - (i - FLIGHT + 1) * 0.17)    # dimmer inside the wall
        m = step if f == 1.0 else lib.M(f"stepin{i}", (0.30 * f, 0.28 * f, 0.25 * f), metal=0.25, rough=0.7, rust=0.35)
        B(FX0, FX1, y0, y0 + RUN + 0.02, 0, z1, m, bev=0.004)
        B(FX0, FX1, y0 - 0.005, y0 + 0.035, z1 - 0.03, z1 + 0.004, nose if f == 1.0 else m)

    # ---- far side: a full-height buttress along the flight, tied into the housing
    B(0.0, FX0, y_foot - 0.05, 0.0, 0, WALL_TOP, plate)
    B(-0.01, FX0 + 0.01, y_foot - 0.07, 0.0, WALL_TOP, WALL_TOP + 0.06, steel, bev=0.006)
    B(0.0, FX0, y_foot - 0.07, y_foot + 0.20, 0, WALL_TOP + 0.10, dark, bev=0.012)       # its end post
    rivets((FX0 + 0.004, y_foot + 0.25, 0.12), (FX0 + 0.004, -0.05, 0.12), 4, steel)
    # ---- near side: a low parapet riding the flight, with a pipe handrail
    pz = lambda y: (FAN + (y - y_foot) / RUN + 1) * RISE                              # noqa: E731
    for i in range(FLIGHT):
        y0 = y_foot + i * RUN
        B(FX1, FX1 + 0.14, y0, y0 + RUN, 0, (FAN + i + 1) * RISE + 0.28, plate)
    B(FX1, FX1 + 0.14, y_foot - 0.06, y_foot + 0.08, 0, FAN * RISE + 0.55, dark, bev=0.01)  # newel post
    lib.tube([(FX1 + 0.07, y_foot, FAN * RISE + 0.62), (FX1 + 0.07, 0.0, pz(0.0) + 0.5)], 0.018, m=steel)
    hazard(FX1 + 0.14, FX1 + 0.152, y_foot + 0.02, 0.0, 0.04, 0.12, "y", 5, hz_y, hz_k)

    # ---- the portal housing over the two wall tiles behind: riveted plate box, girder lintel, the
    # passage cut through it
    hx0, hx1 = 0.0, 2.0
    # front face pieces around the opening
    B(hx0, FX0, 0.0, 1.0, 0, HOUSE_H, plate)                    # left of the opening
    B(FX1, hx1, 0.0, 1.0, 0, HOUSE_H, plate)                    # right of the opening
    B(FX0, FX1, 0.0, 1.0, LINTEL, HOUSE_H, plate)               # over it
    # passage walls inside (dark), its ceiling climbing with the steps
    inner = lib.M("passage", (0.05, 0.048, 0.045), metal=0.3, rough=0.7, rust=0.3)
    top_in = HOUSE_H - 0.05                    # everything stays inside the housing
    B(FX0 - 0.01, FX0, 0.0, 0.98, 0, top_in, inner)
    B(FX1, FX1 + 0.01, 0.0, 0.98, 0, top_in, inner)
    B(FX0, FX1, 0.2, 0.98, LINTEL + 0.25, top_in, inner)
    B(FX0, FX1, 0.96, 0.98, 0, top_in, inner)   # the passage turns out of sight at the back
    # the frame: channel jambs and a riveted girder lintel with a hazard band
    for jx in (FX0, FX1):
        B(jx - 0.05, jx + 0.05, -0.06, 0.02, 0, LINTEL, steel, bev=0.008)
    B(FX0 - 0.10, FX1 + 0.10, -0.08, 0.02, LINTEL, LINTEL + 0.20, dark, bev=0.01)
    hazard(FX0 - 0.06, FX1 + 0.06, -0.088, -0.08, LINTEL + 0.05, LINTEL + 0.14, "x", 11, hz_y, hz_k)
    rivets((FX0 - 0.06, -0.09, LINTEL + 0.17), (FX1 + 0.06, -0.09, LINTEL + 0.17), 10, steel)
    # housing skin: vertical stiffeners and rivet rows on the two faces the camera sees, a capping rim
    for x in (0.16, 1.82):
        B(x - 0.03, x + 0.03, -0.03, 0.0, 0.05, HOUSE_H - 0.06, dark)
    for y in (0.33, 0.66):
        B(hx1, hx1 + 0.03, y - 0.03, y + 0.03, 0.05, HOUSE_H - 0.06, dark)
    for z in (0.15, WALL_TOP, HOUSE_H - 0.15):
        rivets((0.04, -0.008, z), (FX0 - 0.08, -0.008, z), 2, steel)
        rivets((FX1 + 0.08, -0.008, z), (hx1 - 0.04, -0.008, z), 3, steel)
        rivets((hx1 + 0.008, 0.05, z), (hx1 + 0.008, 0.95, z), 5, steel)
    B(hx0, hx1, 0.0, 1.0, HOUSE_H, HOUSE_H + 0.06, steel, bev=0.01)
    B(hx0 + 0.08, hx1 - 0.08, 0.08, 0.92, HOUSE_H + 0.06, HOUSE_H + 0.09, dark)   # roof hatch plate
    # corner posts of the housing (front two)
    for px in (hx0, hx1 - 0.22):
        B(px, px + 0.22, -0.04, 0.18, 0, HOUSE_H + 0.12, dark, bev=0.015)
        B(px + 0.02, px + 0.20, -0.02, 0.16, HOUSE_H + 0.12, HOUSE_H + 0.16, steel, bev=0.01)
    # a stencilled level marker plate beside the opening (an accent, small)
    B(FX1 + 0.12, FX1 + 0.30, -0.012, 0.0, 1.05, 1.25, hz_y)

    # ---- warm light spilling down the passage from the level above
    pl = bpy.data.lights.new("upstairs", "POINT")
    pl.energy = 14
    pl.color = (1.0, 0.70, 0.40)
    pl.shadow_soft_size = 0.2
    o = bpy.data.objects.new("upstairs", pl)
    o.location = (cx, 0.85, LINTEL + 0.1)
    lib.link(o)

    # ---- the room floor: holdout outside the footprint + housing, nothing painted below floor level
    hm = sd.holdout("floor_holdout")
    B(-6, 8, -8, 8, -0.0012, -0.0002, hm)
    # the game's own wall blocks either side of the housing stand in front of its side faces: hold
    # them out so the sprite never paints over a neighbour (only the housing above wall height shows)
    B(2.0, 3.0, 0.0, 1.0, 0.0, WALL_TOP, hm)
    B(-1.0, 0.0, 0.0, 1.0, 0.0, WALL_TOP, hm)


def main():
    lib.clear()
    lib.setup_render(samples=128)
    bpy.context.scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.25
    build()
    cam = sd.camera()
    sd.lights()
    sd.render("stairs_up", cam, {"centre": (1, -1, 0), "front": (2, -2, 0), "left": (0, -2, 0), "right": (2, 0, 0),
                                 "back": (0, 0, 0), "wall_right": (2, 1, 0), "wall_back": (0, 1, 0)})


if __name__ == "__main__":
    main()
