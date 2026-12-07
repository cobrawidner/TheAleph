"""Workings stairs built in code: an SDF ray-marcher on the exact engine projection, textured with the Workings sheets.

Projection (engine: ortho camera, rotation (60, 0, 45)): world units are tiles; u = tile x, v = tile y, z = up.
  screen 1x:  X = 32 (u - v),   Y = 16 (u + v) - 39.19 z        (56 px wall = 1.43 tiles; camera elevation 30 deg)
Shading matches tools/tile_project.py's wall blocks and floors: one key light from the upper left fitted so a floor
gets 1.0, a down-left face (W->S, normal +v) 0.92 and a down-right face (S->E, normal +u) 0.55; SS = 4, box filter,
tile_project.grade, binary alpha.  Textures are the Workings ChatGPT sheets, triplanar-mapped at the floor scale.

  python tools/stairs_build.py [workings|labs|caves|flesh] up|down [--out DIR]   (default DIR world/<tier>/stairs)
The Workings pair (tier omitted or "workings") is unchanged; the other tiers use the same renderer with their own sheets.
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CONCEPTS = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from tile_project import grade, load_tex, sample  # noqa: E402

SS = 4
KV = 39.19                                   # px per world unit vertically
VIEW = np.array([0.6124, 0.6124, 0.5])       # towards the camera
LG = np.array([0.55, 0.92, 1.0])             # face gains: +u face, +v face, floor
LDIR = LG / np.linalg.norm(LG)
GAIN = 1.0 / LDIR[2]                         # floor = 1.0
TEXEL = 627.0                                # texels per tile edge (tile_project floor scale 0.5 of a 1254 sheet)

# materials
STEEL, BONE, RESIN, CHITIN, SINEW, VOID, LAMP, FLOOR = range(8)


# ---------------------------------------------------------------- SDF primitives (P: (n, 3))
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def sd_rbox(P, c, half, r):
    q = np.abs(P - c) - (np.asarray(half) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r


def sd_tube(P, pts, rad):
    """Polyline tube with per-point radius (a chain of tapered capsules)."""
    best = np.full(len(P), 1e9)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        ba = b - a
        pa = P - a
        h = np.clip(pa @ ba / (ba @ ba), 0, 1)
        d = np.linalg.norm(pa - h[:, None] * ba, axis=1) - (rad[i] + (rad[i + 1] - rad[i]) * h)
        best = np.minimum(best, d)
    return best


def sd_cyl_z(P, c, r, z0, z1, round_=0.02):
    d2 = np.hypot(P[:, 0] - c[0], P[:, 1] - c[1]) - (r - round_)
    dz = np.maximum(z0 + round_ - P[:, 2], P[:, 2] - (z1 - round_))
    return np.hypot(np.maximum(d2, 0), np.maximum(dz, 0)) + np.minimum(np.maximum(d2, dz), 0) - round_


def sd_rrect2(u, v, u0, u1, v0, v1, r):
    """2D signed distance to a rounded rectangle (positive outside)."""
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    qu = np.abs(u - cu) - ((u1 - u0) / 2 - r)
    qv = np.abs(v - cv) - ((v1 - v0) / 2 - r)
    return np.hypot(np.maximum(qu, 0), np.maximum(qv, 0)) + np.minimum(np.maximum(qu, qv), 0) - r


class Group:
    """An SDF piece with a bounding box; far points get the (lower-bound) box distance."""
    def __init__(self, lo, hi, fn, mat):
        self.lo, self.hi, self.fn, self.mat = np.array(lo, float), np.array(hi, float), fn, mat

    def eval(self, P, near=0.08):
        q = np.maximum(self.lo - P, 0) + np.maximum(P - self.hi, 0)
        d = np.linalg.norm(q, axis=1)
        sel = d < near
        if sel.any():
            d = d.copy()
            d[sel] = self.fn(P[sel])
        return d


class Scene:
    def __init__(self):
        self.groups = []

    def add(self, lo, hi, fn, mat):
        self.groups.append(Group(lo, hi, fn, mat))

    def sdf(self, P, with_mat=False):
        D = np.stack([g.eval(P) for g in self.groups], 1)
        i = D.argmin(1)
        d = D[np.arange(len(P)), i]
        if with_mat:
            return d, np.array([g.mat for g in self.groups])[i], i
        return d


# ---------------------------------------------------------------- rendering
def render(scene, X0, X1, Y0, Y1, zmax, zmin, shade_fn, steps=220):
    W, H = int((X1 - X0) * SS), int((Y1 - Y0) * SS)
    gy, gx = np.mgrid[0:H, 0:W].astype(np.float64)
    X = X0 + (gx.ravel() + 0.5) / SS
    Y = Y0 + (gy.ravel() + 0.5) / SS
    # start on the plane z = zmax, march along -VIEW
    s = X / 32.0
    t = (Y + KV * zmax) / 16.0
    P = np.stack([(t + s) / 2, (t - s) / 2, np.full_like(X, zmax)], 1)
    rd = -VIEW / np.linalg.norm(VIEW)
    tmax = (zmax - zmin) / -rd[2]
    T = np.zeros(len(X))
    hit = np.zeros(len(X), bool)
    act = np.ones(len(X), bool)
    for _ in range(steps):
        idx = np.nonzero(act)[0]
        if len(idx) == 0:
            break
        Q = P[idx] + T[idx, None] * rd
        d = scene.sdf(Q)
        done = d < 0.0025
        hit[idx[done]] = True
        T[idx] += np.maximum(d, 0.0015) * 0.85
        out = T[idx] > tmax
        act[idx[done | out]] = False
    Ph = P + T[:, None] * rd
    col = np.zeros((len(X), 3))
    alpha = np.zeros(len(X))
    hi = np.nonzero(hit)[0]
    if len(hi):
        Q = Ph[hi]
        d, mat, gi = scene.sdf(Q, with_mat=True)
        e = 0.0025
        n = np.stack([scene.sdf(Q + [e, 0, 0]) - scene.sdf(Q - [e, 0, 0]),
                      scene.sdf(Q + [0, e, 0]) - scene.sdf(Q - [0, e, 0]),
                      scene.sdf(Q + [0, 0, e]) - scene.sdf(Q - [0, 0, e])], 1)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        # ambient occlusion (5 taps along the normal)
        ao = np.ones(len(Q))
        for k in range(1, 6):
            hk = 0.035 * k
            ao -= (hk - scene.sdf(Q + n * hk)) * (0.5 ** k) * 9
        ao = np.clip(ao, 0.35, 1)
        # soft shadow towards the key light
        sh = np.ones(len(Q))
        tt = np.full(len(Q), 0.03)
        for _ in range(28):
            dd = scene.sdf(Q + n * 0.006 + tt[:, None] * LDIR)
            sh = np.minimum(sh, np.clip(10 * dd / tt, 0, 1))
            tt += np.clip(dd, 0.02, 0.25)
        sh = 0.55 + 0.45 * sh
        c, a = shade_fn(Q, n, mat, gi, ao, sh)
        col[hi] = c
        alpha[hi] = a
    col = col.reshape(H, W, 3)
    alpha = alpha.reshape(H, W)
    h, w = H // SS, W // SS
    m = alpha[:h * SS, :w * SS].reshape(h, SS, w, SS)
    cov = m.mean((1, 3))
    c1 = (col[:h * SS, :w * SS] * alpha[:h * SS, :w * SS, None]).reshape(h, SS, w, SS, 3).sum((1, 3)) \
        / np.maximum(m.sum((1, 3)), 1e-6)[..., None]
    return grade(np.clip(c1, 0, 1)), cov >= 0.5


# ---------------------------------------------------------------- materials
class Tex:
    def __init__(self):
        sh = os.path.join(CONCEPTS, "chatgpt", "sheets")
        self.steel = load_tex(os.path.join(sh, "w_floor_plate.png"))
        self.panel = load_tex(os.path.join(sh, "w_wall_panel.png"))
        bone = load_tex(os.path.join(sh, "aleph_tex_boneplate.png"))
        lum = bone.mean(-1, keepdims=True)
        # Workings bone: darker and greyer than the Labs bone plate, so it sits with the monoliths
        self.bone = (lum + (bone - lum) * 0.55) * np.array([0.60, 0.53, 0.47])
        rock = load_tex(os.path.join(sh, "w_wall_rock.png"))
        self.chitin = rock * np.array([0.62, 0.56, 0.52])
        self.rock = rock
        sinew = load_tex(os.path.join(sh, "f_wall.png"))
        lum = sinew.mean(-1, keepdims=True)
        self.sinew = (lum + (sinew - lum) * 0.35) * np.array([0.78, 0.60, 0.52])

    def tri(self, tex, Q, n, scale=TEXEL):
        """Triplanar sample."""
        w = np.abs(n) ** 4
        w /= w.sum(1, keepdims=True)
        cx = sample(tex, Q[:, 1] * scale, -Q[:, 2] * scale)
        cy = sample(tex, Q[:, 0] * scale + 311, -Q[:, 2] * scale)
        cz = sample(tex, Q[:, 0] * scale, Q[:, 1] * scale)
        return cx * w[:, :1] + cy * w[:, 1:2] + cz * w[:, 2:]


def lambert(n):
    return GAIN * np.clip(n @ LDIR, 0, None) + 0.03


def base_shade(T, Q, n, mat, ao, sh, steel_mask=None, fog=None, lamp=None):
    alb = np.zeros((len(Q), 3))
    for m, tex, sc in ((BONE, T.bone, 520), (CHITIN, T.chitin, 700), (SINEW, T.sinew, 900), (STEEL, T.steel, TEXEL)):
        s = mat == m
        if s.any():
            alb[s] = T.tri(tex, Q[s], n[s], sc)
    s = mat == RESIN
    if s.any():   # resin seam: dark amber, slightly mottled with the rock
        alb[s] = T.tri(T.chitin, Q[s], n[s], 900) * np.array([0.9, 0.62, 0.32]) * 0.9
    light = lambert(n) * sh * ao
    if lamp is not None:   # sodium lamp: warm point light (tier accent), no shadow
        lp, lr, lc = lamp
        dv = lp - Q
        dist = np.linalg.norm(dv, axis=1)
        ndl = np.clip((n * dv).sum(1) / np.maximum(dist, 1e-6), 0, 1)
        light = light[:, None] + (np.clip(1 - dist / lr, 0, 1) ** 2 * ndl)[:, None] * np.array(lc) * ao[:, None]
    else:
        light = light[:, None]
    col = alb * light
    if fog is not None:
        col *= fog[:, None]
    s = mat == VOID
    col[s] = 0.012
    s = mat == LAMP
    col[s] = np.array([1.0, 0.72, 0.30])
    return col


# ---------------------------------------------------------------- helpers for organic parts
def rib_curve(p0, p1, lift, n=12, bend=0.0, side=None):
    """Quadratic-ish arc from p0 up and over to p1, peaking `lift` above the chord."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    t = np.linspace(0, 1, n)
    pts = p0[None] * (1 - t)[:, None] + p1[None] * t[:, None]
    pts[:, 2] += lift * np.sin(np.pi * t) ** 0.85
    if side is not None:
        pts += np.array(side)[None] * (bend * np.sin(np.pi * t))[:, None]
    return pts


def segmented(r0, r1, n, amp=0.22):
    """Radii tapering r0 -> r1 with alternating swell (vertebral / rib segmentation)."""
    r = np.linspace(r0, r1, n)
    return r * (1 + amp * (np.arange(n) % 2 * 2 - 1) * 0.5)


def bbox(pts, rad):
    pts = np.asarray(pts)
    m = np.max(rad) + 0.02
    return pts.min(0) - m, pts.max(0) + m


# ---------------------------------------------------------------- Workings tile materials
# PANEL = the wall_panel sheet on vertical faces (texture bottom on the face's base, like tile_project's walls and
# low cutaways) with the walls' dark top cap; PLATE = the floor_plate sheet (decks and treads, floor scale);
# ROCK = the wall_rock sheet (cut shaft walls), darkening into the black below.
PANEL, PLATE, ROCK, GROUND = 10, 11, 12, 13
FACE_TX = 1254 / 1.4289            # texels per world unit vertically (56 px wall = one sheet height)
FACE_TW = 1254 * 35.8 / 56         # texels per tile edge along a wall face (tile_project face_w)
CAP = np.array([0.06, 0.05, 0.045])


def shade_tiles(T, Q, n, mat, ao, sh, fog):
    col = np.zeros((len(Q), 3))
    vert = np.abs(n[:, 2]) < 0.6
    along = np.where(np.abs(n[:, 0]) > np.abs(n[:, 1]), Q[:, 1], Q[:, 0])     # horizontal coordinate on the face
    light = (lambert(n) * sh * ao)[:, None]
    s = (mat == PANEL) & vert
    if s.any():
        c = sample(T.panel, along[s] * FACE_TW + 97, T.panel.shape[0] - 1 - (Q[s, 2] - T.zb(Q[s])) * FACE_TX)
        col[s] = c * light[s]
    s = (mat == PANEL) & ~vert
    col[s] = CAP
    s = mat == PLATE
    if s.any():
        top = n[s, 2] > 0.6
        c = np.where(top[:, None], sample(T.steel, Q[s, 0] * TEXEL + 40, Q[s, 1] * TEXEL + 40),
                     sample(T.steel, along[s] * TEXEL + 40, -Q[s, 2] * TEXEL))
        col[s] = c * light[s]
    s = (mat == ROCK) | (mat == GROUND)
    if s.any():
        c = sample(T.rock, along[s] * FACE_TW + 400, 60 + (-Q[s, 2] * FACE_TX * 0.55) % 560)
        col[s] = c * light[s]
    s = mat == VOID
    col[s] = 0.012
    return col * fog[:, None]


def add_step(S, u0, u1, vback, vf, z, zbot, mat_top=None, oh=0.035, th=0.03):
    """A step whose tread overhangs the riser by oh: the shadow under the nosing marks every step."""
    mat_top = PLATE if mat_top is None else mat_top
    S.add((u0, vback - 0.01, zbot), (u1, vf - oh + 0.01, z - th + 0.01),
          lambda P: sd_rbox(P, ((u0 + u1) / 2, (vback + vf - oh) / 2, (zbot + z - th) / 2), ((u1 - u0) / 2, (vf - oh - vback) / 2, (z - th - zbot) / 2), 0.004), PLATE)
    S.add((u0, vback - 0.01, z - th - 0.01), (u1, vf + 0.01, z + 0.01),
          lambda P: sd_rbox(P, ((u0 + u1) / 2, (vback + vf) / 2, z - th / 2), ((u1 - u0) / 2, (vf - vback) / 2, th / 2), 0.006), mat_top)


# ---------------------------------------------------------------- stairs up
# The portal the user picked, in Workings materials: two steel posts on the wall line flanking an open cut through the wall (no lintel), a straight flight between two
# low panel parapets, two curved fan steps at the foot, and a black passage beyond.
RISE_U, GO_U = 0.085, 0.19


def scene_up():
    S = Scene()
    r, d = RISE_U, GO_U
    # fan: two curved steps (circles in plan)
    for rad, zt in ((0.62, r), (0.5, 2 * r)):
        c = (1.0, 1.38)
        S.add((c[0] - rad, c[1] - rad, -0.05), (c[0] + rad, c[1] + rad, zt),
              lambda P, c=c, rad=rad, zt=zt: sd_cyl_z(P, c, rad - 0.035, -0.05, zt - 0.03, 0.004), PLATE)
        S.add((c[0] - rad, c[1] - rad, zt - 0.05), (c[0] + rad, c[1] + rad, zt),
              lambda P, c=c, rad=rad, zt=zt: sd_cyl_z(P, c, rad, zt - 0.03, zt, 0.006), PLATE)
    # flight: six steps, then the landing that runs on into the passage
    z = 2 * r
    tops = []
    for k in range(7):
        z += r
        vf = 1.2 - k * d
        if k == 6:
            vf, back = 0.06, -0.12
        else:
            back = vf - d - 0.02
        add_step(S, 0.27, 1.73, back, vf, z, -0.05)
        tops.append((vf, z))
    zl = z
    step_h = lambda v: np.clip(2 * r + (1.2 - v) / d * r + r, 2 * r, zl)
    # parapets: low panel walls whose top follows the flight
    for u0, u1 in ((0.07, 0.27), (1.73, 1.93)):
        def parapet(P, u0=u0, u1=u1):
            box = sd_rbox(P, ((u0 + u1) / 2, 0.66, 0.6), ((u1 - u0) / 2, 0.58, 0.62), 0.006)
            return np.maximum(box, P[:, 2] - (step_h(P[:, 1]) + 0.19))
        S.add((u0, 0.08, -0.05), (u1, 1.24, zl + 0.21), parapet, PANEL)
    # frame: two square posts and a lintel standing on the wall line; black passage behind
    H = 1.4289                 # posts finish flush with the wall top; no lintel (user: no overhead beam)
    for u0 in (0.05, 1.73):
        S.add((u0, -0.06, -0.05), (u0 + 0.22, 0.17, H),
              lambda P, u0=u0: sd_rbox(P, (u0 + 0.11, 0.055, H / 2), (0.11, 0.115, H / 2), 0.006), PANEL)
    for u0 in (0.27, 1.68):           # passage side walls (fog takes them to black)
        S.add((u0, -0.45, -0.05), (u0 + 0.05, -0.05, 1.43),
              lambda P, u0=u0: sd_rbox(P, (u0 + 0.025, -0.25, 0.715), (0.025, 0.2, 0.715), 0.0), ROCK)
    S.add((0.2, -0.45, -0.2), (1.8, -0.35, 1.5), lambda P: sd_rbox(P, (1.0, -0.4, 0.6), (0.8, 0.02, 0.9), 0.0), VOID)
    return S, None


def shade_up(T):
    T.zb = lambda Q: np.zeros(len(Q))
    def fn(Q, n, mat, gi, ao, sh):
        fog = np.exp(-np.maximum(0.1 - Q[:, 1], 0) * 7.0)
        # a point inside the wall (v < 0) is seen only if the sight line crosses the wall face inside the opening
        t = np.maximum(-Q[:, 1], 0) / VIEW[1]
        cu, cz = Q[:, 0] + t * VIEW[0], Q[:, 2] + t * VIEW[2]
        seen = (Q[:, 1] > -0.005) | ((cu > 0.27) & (cu < 1.73) & (cz < 1.4289))
        return shade_tiles(T, Q, n, mat, ao, sh, fog), seen.astype(float)
    return fn


# ---------------------------------------------------------------- stairs down
# The pit the user approved (ST-D), in Workings materials: low panel walls on all four sides, a gap in the down-left
# wall of the front tile, a plate ledge from the gap to the back, then the flight drops towards the viewer through
# cut rock into the black under the near wall.
T_W = 0.1


def scene_down():
    S = Scene()
    hb, hn = 0.5, 0.33             # back / near wall heights (20 px / 13 px)
    walls = [((0.0, 0.0), (T_W, 2.0), hb), ((T_W, 0.0), (2.0, T_W), hb),         # back-left, back-right
             ((2.0 - T_W, T_W), (2.0, 2.0), hn),                                   # near-right (u = 2)
             ((T_W, 2.0 - T_W), (1.08, 2.0), hn)]                                  # near-left segment, gap beyond it
    for (u0, v0), (u1, v1), h in walls:
        S.add((u0, v0, -0.05), (u1, v1, h),
              lambda P, u0=u0, v0=v0, u1=u1, v1=v1, h=h: sd_rbox(P, ((u0 + u1) / 2, (v0 + v1) / 2, h / 2 - 0.02), ((u1 - u0) / 2, (v1 - v0) / 2, h / 2 + 0.02), 0.006), PANEL)
    # the ground round the pit (transparent) and the shaft walls below it
    def ground(P):
        inside = np.maximum.reduce([T_W - P[:, 0], P[:, 0] - (2 - T_W), T_W - P[:, 1], P[:, 1] - (2 - T_W)])
        return np.maximum(-inside, P[:, 2])
    S.add((-3.0, -3.0, -3.0), (5.0, 5.0, 0.0), ground, GROUND)
    # ledge (gap -> back) and back landing at floor level, plate on top, cut rock below
    S.add((1.12, T_W, -3.0), (2 - T_W, 2.0, 0.0),
          lambda P: sd_rbox(P, ((1.12 + 2 - T_W) / 2, (T_W + 2.0) / 2, -1.5), ((2 - T_W - 1.12) / 2, (2.0 - T_W) / 2, 1.5), 0.006), PLATE)
    S.add((T_W, T_W, -3.0), (1.12, 0.46, 0.0),
          lambda P: sd_rbox(P, ((T_W + 1.12) / 2, (T_W + 0.46) / 2, -1.5), ((1.12 - T_W) / 2, (0.46 - T_W) / 2, 1.5), 0.006), PLATE)
    r, d = 0.12, 0.2
    for k in range(1, 9):
        vf, z = 0.46 + k * d, -k * r
        add_step(S, T_W, 1.12, vf - d, vf, z, -3.0)
    return S, None


def shade_down(T, _):
    T.zb = lambda Q: np.zeros(len(Q))
    def fn(Q, n, mat, gi, ao, sh):
        fog = np.exp(-np.maximum(-Q[:, 2], 0) * 1.6)
        col = shade_tiles(T, Q, n, mat, ao, sh, fog)
        floor = (mat == GROUND) & (Q[:, 2] > -0.004)
        return col, np.where(floor, 0.0, 1.0)
    return fn


# ================================================================ the other tiers (labs, caves, flesh)
# Same renderer, projection, light and step rule as the Workings pair. Every surface comes from the ChatGPT sheets that
# built that tier's tileset (art_log batches 3-5): walls l_wall / c_wall / f_wall, floors l_floor / c_floor / f_floor,
# wall caps = the floor sheet x 0.32 (tile_project wall_block --top), bone = aleph_tex_boneplate (floor_boneplate).
# The gains bring each sheet to the level of the game tiles it built (measured: tile_project / floor_regrade output vs
# world/<tier> tiles), so the stairs sit in the tileset's own values.
TWALL, TBAL, TFLOOR, TSHAFT, TBONE, TTISSUE = range(20, 26)
TIER_DIR = {"workings": "workings", "labs": "labs", "halcyon": "labs", "caves": "caves", "antechamber": "caves",
            "flesh": "flesh", "dreaming_flesh": "flesh"}
TIERS = {
    "labs": dict(wall="l_wall", floor="l_floor", top="l_floor", shaft="l_wall", wall_gain=1.0, floor_gain=0.875),
    "caves": dict(wall="c_wall", floor="c_floor", top="c_floor", shaft="c_floor", wall_gain=1.34, floor_gain=1.0,
                  stone=(0.20, 0.165, 0.14)),   # carved pieces: c_floor's detail in the tablets' / pillar's warm stone
    "flesh": dict(wall="f_wall", floor="f_floor", top="f_floor", shaft="f_wall", bone="aleph_tex_boneplate",
                  wall_gain=1.14, floor_gain=1.0, bone_gain=0.8),
}
H_WALL = 1.4289                    # 56 px: nothing rises above it
GROUT = 313.5                      # l_floor: 4 x 4 ceramic tiles per sheet, grout on multiples of 313.5 texels
BONE_TX = 461.0                    # bone plate texels per world unit: one plate (627 texels) spans a tread (1.36)


def smax(a, b, k):
    return -smin(-a, -b, k)


class TierTex:
    def __init__(self, tier):
        c = TIERS[tier]
        sh = os.path.join(CONCEPTS, "chatgpt", "sheets")
        ld = lambda n: load_tex(os.path.join(sh, n + ".png"))
        self.wall = ld(c["wall"]) * c["wall_gain"]
        self.shaft = ld(c["shaft"]) * (c["wall_gain"] if c["shaft"] == c["wall"] else c["floor_gain"])
        self.floor = ld(c["floor"]) * c["floor_gain"]
        if "stone" in c:      # the stairs are carved like the tablets: keep the sheet's detail, take the props' stone colour
            lum = self.floor.mean(-1, keepdims=True)
            self.floor = lum / lum.mean() * np.array(c["stone"])
            self.shaft = self.floor
        self.top = ld(c["top"]) * 0.32
        self.bone = ld(c["bone"]) * c["bone_gain"] if "bone" in c else None
        self.zb = lambda Q: np.zeros(len(Q))
        self.bal_top, self.bal_r0 = None, 0.0
        self.goff = {}             # group index -> (ou, ov): per-step texture placement
        self.ground = set()        # group indices whose floor-level top is transparent
        self.fog_k = 1.6           # stairs down: darkening per world unit of depth
        self.glow = None           # optional extra light: fn(Q, n) -> (n, 3), added after the fog


def shade_tier(T, Q, n, mat, gi, ao, sh, fog):
    col = np.zeros((len(Q), 3))
    vert = np.abs(n[:, 2]) < 0.6
    along = np.where(np.abs(n[:, 0]) > np.abs(n[:, 1]), Q[:, 1], Q[:, 0])
    light = (lambert(n) * sh * ao)[:, None]
    if T.glow is not None:     # a light that the depth fog does not dim (divided here, multiplied back below)
        light = light + T.glow(Q, n) * ao[:, None] / np.maximum(fog, 1e-4)[:, None]
    H = T.wall.shape[0]
    ng = int(gi.max()) + 1 if len(gi) else 1
    OU, OV = np.full(ng, 40.0), np.full(ng, 40.0)
    for g, (a, b) in T.goff.items():
        if g < ng:
            OU[g], OV[g] = a, b
    ou, ov = OU[gi], OV[gi]
    s = np.isin(mat, (TWALL, TBAL)) & ~vert             # wall caps, unlit like the tiles' caps
    if s.any():
        col[s] = sample(T.top, Q[s, 0] * 1254, Q[s, 1] * 1254)
    s = (mat == TWALL) & vert                           # texture bottom on the face's base, like the walls
    if s.any():
        col[s] = sample(T.wall, along[s] * FACE_TW + 97, H - 1 - (Q[s, 2] - T.zb(Q[s])) * FACE_TX) * light[s]
    s = (mat == TBAL) & vert                            # texture hung from a sloping top (balustrades)
    if s.any():
        col[s] = sample(T.wall, along[s] * FACE_TW + 97, T.bal_r0 + (T.bal_top(Q[s]) - Q[s, 2]) * FACE_TX) * light[s]
    s = mat == TSHAFT                                   # shaft linings: the sheet continues down from the floor
    if s.any():
        col[s] = sample(T.shaft, along[s] * FACE_TW + 400, 60 - Q[s, 2] * FACE_TX) * light[s]
    for m, tex, sc in ((TFLOOR, T.floor, TEXEL), (TBONE, T.bone, BONE_TX)):
        s = mat == m
        if s.any():
            top = n[s, 2] > 0.6
            c = np.where(top[:, None], sample(tex, Q[s, 0] * sc + ou[s], Q[s, 1] * sc + ov[s]),
                         sample(tex, along[s] * sc + ou[s], -Q[s, 2] * sc + ov[s]))
            col[s] = c * light[s]
    s = mat == TTISSUE                                  # grown forms: triplanar, wall sheet on the sides, floor on top
    if s.any():
        w = np.abs(n[s]) ** 4
        w /= w.sum(1, keepdims=True)
        q = Q[s]
        cx = sample(T.wall, q[:, 1] * FACE_TW, -q[:, 2] * FACE_TX)
        cy = sample(T.wall, q[:, 0] * FACE_TW + 311, -q[:, 2] * FACE_TX)
        cz = sample(T.floor, q[:, 0] * TEXEL, q[:, 1] * TEXEL)
        col[s] = (cx * w[:, :1] + cy * w[:, 1:2] + cz * w[:, 2:]) * light[s]
    col[mat == VOID] = 0.012
    return col * fog[:, None]


def add_step_t(S, u0, u1, vback, vf, z, zbot, m_riser, m_top, oh=0.035, th=0.03, rr=0.004, rt=0.006, inset=0.0):
    """add_step with tier materials; returns (riser group, tread group). inset narrows the riser body."""
    S.add((u0 + inset, vback - 0.01, zbot), (u1 - inset, vf - oh + 0.01, z - th + 0.01),
          lambda P: sd_rbox(P, ((u0 + u1) / 2, (vback + vf - oh) / 2, (zbot + z - th) / 2),
                            ((u1 - u0) / 2 - inset, (vf - oh - vback) / 2, (z - th - zbot) / 2), rr), m_riser)
    S.add((u0, vback - 0.01, z - th - 0.01), (u1, vf + 0.01, z + 0.01),
          lambda P: sd_rbox(P, ((u0 + u1) / 2, (vback + vf) / 2, z - th / 2), ((u1 - u0) / 2, (vf - vback) / 2, th / 2), rt), m_top)
    return len(S.groups) - 2, len(S.groups) - 1


def passage(S, cu0, cu1, mat):
    """The black passage beyond a cut in the back wall (fog takes its side walls to black)."""
    for u0 in (cu0 - 0.05, cu1):
        S.add((u0, -0.45, -0.05), (u0 + 0.05, -0.05, H_WALL),
              lambda P, u0=u0: sd_rbox(P, (u0 + 0.025, -0.25, H_WALL / 2), (0.025, 0.2, H_WALL / 2), 0.0), mat)
    S.add((cu0 - 0.1, -0.45, -0.2), (cu1 + 0.1, -0.35, 1.5),
          lambda P: sd_rbox(P, ((cu0 + cu1) / 2, -0.4, 0.6), ((cu1 - cu0) / 2 + 0.1, 0.02, 0.9), 0.0), VOID)


# ---------------------------------------------------------------- Halcyon Labs: the institution's own stair
# One idea: the stair is built of the wall. Squared, solid and plain: the off-white wall panel returns to frame the
# cut, the balustrades are the same panel cut down along the flight, with the wall's grey stripe running down the
# flight; treads are the floor tile, grout on every nosing. No fan, no posts, nothing curved.
def scene_up_labs(T):
    S = Scene()
    n, r, v_top, v_bot = 9, 0.085, 0.06, 1.92
    d = (v_bot - v_top) / (n - 1)
    for k in range(n):
        vf = v_bot - k * d
        back = -0.3 if k == n - 1 else vf - d - 0.02
        _, gt = add_step_t(S, 0.27, 1.73, back, vf, (k + 1) * r, -0.05, TFLOOR, TFLOOR)
        T.goff[gt] = (-0.27 * TEXEL, GROUT - vf * TEXEL)       # grout on the flight's edges and on each nosing
        T.goff[gt - 1] = (-0.27 * TEXEL, GROUT - vf * TEXEL)
    zl = n * r
    step_h = lambda v: np.clip(r * (1 + (v_bot - v) / d), r, zl)
    T.bal_top = lambda Q: step_h(Q[:, 1]) + 0.19
    T.bal_r0 = 715 - 0.06 * FACE_TX                         # the stripe 0.06 under the balustrade's top
    for u0, u1 in ((0.07, 0.27), (1.73, 1.93)):
        def bal(P, u0=u0, u1=u1):
            box = sd_rbox(P, ((u0 + u1) / 2, 1.06, 0.6), ((u1 - u0) / 2, 0.9, 0.62), 0.006)
            return np.maximum(box, P[:, 2] - (step_h(P[:, 1]) + 0.19))
        S.add((u0, 0.15, -0.05), (u1, 1.97, zl + 0.21), bal, TBAL)
    for u0 in (0.03, 1.73):                                 # the wall returning to frame the cut, flush with its top
        S.add((u0, -0.06, -0.05), (u0 + 0.24, 0.17, H_WALL),
              lambda P, u0=u0: sd_rbox(P, (u0 + 0.12, 0.055, H_WALL / 2), (0.12, 0.115, H_WALL / 2), 0.004), TWALL)
    passage(S, 0.27, 1.73, TWALL)
    return S, (0.27, 1.73)


def scene_down_labs(T):
    """The Workings plan (walls on four sides, gap in the front tile's down-left wall, ledge to a back landing, a flight
    down towards the viewer), built of the Labs: the low walls are wall_lab cut down like its cutaway walls, the
    shaft is lined with the same panel all the way down, treads are floor tile."""
    S = Scene()
    hb, hn = 0.5, 0.33
    walls = [((0.0, 0.0), (T_W, 2.0), hb), ((T_W, 0.0), (2.0, T_W), hb),
             ((2.0 - T_W, T_W), (2.0, 2.0), hn), ((T_W, 2.0 - T_W), (1.08, 2.0), hn)]
    for (u0, v0), (u1, v1), h in walls:
        S.add((u0, v0, -0.05), (u1, v1, h),
              lambda P, u0=u0, v0=v0, u1=u1, v1=v1, h=h: sd_rbox(P, ((u0 + u1) / 2, (v0 + v1) / 2, h / 2 - 0.02), ((u1 - u0) / 2, (v1 - v0) / 2, h / 2 + 0.02), 0.004), TWALL)
    def ground(P):
        inside = np.maximum.reduce([T_W - P[:, 0], P[:, 0] - (2 - T_W), T_W - P[:, 1], P[:, 1] - (2 - T_W)])
        return np.maximum(-inside, P[:, 2])
    S.add((-3.0, -3.0, -3.0), (5.0, 5.0, 0.0), ground, TSHAFT)
    T.ground.add(len(S.groups) - 1)
    S.add((1.12, T_W, -3.0), (2 - T_W, 2.0, 0.0),
          lambda P: sd_rbox(P, ((1.12 + 2 - T_W) / 2, (T_W + 2.0) / 2, -1.5), ((2 - T_W - 1.12) / 2, (2.0 - T_W) / 2, 1.5), 0.004), TFLOOR)
    T.goff[len(S.groups) - 1] = (-1.12 * TEXEL, 0.0)
    S.add((T_W, T_W, -3.0), (1.12, 0.46, 0.0),
          lambda P: sd_rbox(P, ((T_W + 1.12) / 2, (T_W + 0.46) / 2, -1.5), ((1.12 - T_W) / 2, (0.46 - T_W) / 2, 1.5), 0.004), TFLOOR)
    T.goff[len(S.groups) - 1] = (-T_W * TEXEL, GROUT - 0.46 * TEXEL)
    r, d = 0.12, 0.2
    for k in range(1, 9):
        vf, z = 0.46 + k * d, -k * r
        gr, gt = add_step_t(S, T_W, 1.12, vf - d, vf, z, -3.0, TFLOOR, TFLOOR)
        T.goff[gt] = T.goff[gr] = (-T_W * TEXEL, GROUT - vf * TEXEL)
    return S


# ---------------------------------------------------------------- the Antechamber: steps not made for people
# Both are carved from the tablets' stone (c_floor's detail in the props' warm colour), at a scale no hand made.
SPIRAL_PITCH, SPIRAL_W, SPIRAL_D = 0.16, 0.046, 0.06


def spiral_cut(P, c, R, ztop):
    """The tablets' incised spiral as a groove cut down into a horizontal surface at height ztop (SDF of the cut)."""
    du, dv = P[:, 0] - c[0], P[:, 1] - c[1]
    rho = np.hypot(du, dv)
    phi = np.arctan2(dv, du)
    a = SPIRAL_PITCH / (2 * np.pi)
    arm = np.abs(np.mod(rho - a * phi + SPIRAL_PITCH / 2, SPIRAL_PITCH) - SPIRAL_PITCH / 2)   # distance to the nearest turn
    d2 = np.maximum(arm - SPIRAL_W / 2, rho - R)
    return np.maximum(d2, ztop - SPIRAL_D - P[:, 2])


# Stairs up, one idea: the tablets' carving at a giant's scale. Three black-stone steps, each riser about three human
# risers, each tread deep enough to lie down on, and the tablet spiral cut deep into every tread, the same spiral
# three times over (the tier's repetition), climbing to a narrow full-height slot. No parapet, no rail.
def scene_up_caves(T):
    S = Scene()
    r, oh, th = 0.27, 0.07, 0.07
    fronts = (1.92, 1.30, 0.68)
    for k, vf in enumerate(fronts):
        back = -0.45 if k == len(fronts) - 1 else vf - 0.64
        z = (k + 1) * r
        S.add((0.04, back - 0.01, -0.05), (1.96, vf - oh + 0.01, z - th + 0.01),
              lambda P, vf=vf, back=back, z=z: sd_rbox(P, (1.0, (back + vf - oh) / 2, (z - th - 0.05) / 2), (0.96, (vf - oh - back) / 2, (z - th + 0.05) / 2), 0.004), TFLOOR)
        T.goff[len(S.groups) - 1] = (97.0 + 211 * k, 40.0 + 157 * k)
        vis0 = max(back, 0.0) if k == len(fronts) - 1 else back
        cv = (vis0 + vf) / 2                      # spiral centred on the visible tread
        R = min(0.29, (vf - vis0) / 2 - 0.05)
        def tread(P, vf=vf, back=back, z=z, cv=cv, R=R):
            box = sd_rbox(P, (1.0, (back + vf) / 2, z - th / 2), (0.96, (vf - back) / 2, th / 2), 0.006)
            return np.maximum(box, -spiral_cut(P, (1.0, cv), R, z))
        S.add((0.04, back - 0.01, z - th - 0.01), (1.96, vf + 0.01, z + 0.01), tread, TFLOOR)
        T.goff[len(S.groups) - 1] = (97.0 + 211 * k, 40.0 + 157 * k)
    cu0, cu1 = 0.66, 1.34
    for u0 in (cu0 - 0.13, cu1):                            # the slot's jambs: planar cut stone, flush with the wall top
        S.add((u0, -0.05, -0.05), (u0 + 0.13, 0.07, H_WALL),
              lambda P, u0=u0: sd_rbox(P, (u0 + 0.065, 0.01, H_WALL / 2), (0.065, 0.06, H_WALL / 2), 0.003), TFLOOR)
    passage(S, cu0, cu1, TWALL)
    return S, (cu0, cu1)


# Stairs down, one idea: light from the deep. A plain opening filling the footprint, no kerb; giant steps of the same
# carved stone drop towards the viewer, and the tier's bioluminescent green (#6ae04e, the fluid rivers' light) comes up
# from below: it catches the risers that face the bottom of the flight and fades out towards the floor. The room's
# own light dims with depth as for every stairwell; only the green remains down there.
GLOW_RGB = np.array([0.416, 0.878, 0.306])
GLOW_DIR = np.array([0.12, 1.0, -0.55]) / np.linalg.norm([0.12, 1.0, -0.55])   # towards the source: down the flight


def glow_caves(Q, n):
    depth = np.clip(-Q[:, 2], 0, None)
    inten = 1.3 * np.clip((depth + 0.04) / 0.6, 0, 1)        # reaches up to the rim, strongest where the steps vanish
    ndl = np.clip(n @ GLOW_DIR, 0, None) * 0.7 + 0.3
    return (inten * ndl)[:, None] * GLOW_RGB


def scene_down_caves(T):
    """A plain rectangular opening filling the footprint, no wall or kerb round it; from its back edge giant steps
    (risers 0.3, treads 0.45) drop towards the viewer, lit green from the deep."""
    S = Scene()
    hu0, hu1, hv0, hv1 = 0.08, 1.92, 0.30, 1.92
    T.fog_k = 1.6
    T.glow = glow_caves
    def ground(P):
        inside = np.maximum.reduce([hu0 - P[:, 0], P[:, 0] - hu1, hv0 - P[:, 1], P[:, 1] - hv1])
        return np.maximum(-inside, P[:, 2])
    S.add((-3.0, -3.0, -3.0), (5.0, 5.0, 0.0), ground, TSHAFT)
    T.ground.add(len(S.groups) - 1)
    r, d = 0.3, 0.45
    for k in range(1, 5):
        vf, z = hv0 + k * d, -k * r
        gr, gt = add_step_t(S, hu0, hu1, vf - d - 0.02, vf, z, -3.0, TFLOOR, TFLOOR, oh=0.07, th=0.07)
        T.goff[gr] = T.goff[gt] = (97.0 + 211 * k, 40.0 + 157 * k)
    return S


# ---------------------------------------------------------------- the Dreaming Flesh: a stair grown as a spine
# One idea: the stair is a spine. Each tread is one bone plate (the floor_boneplate sheet), fused into a single
# swelling of tissue (the wall_flesh sheet) that carries the flight, rises as the sides and stands as the jambs of the
# cut. Nothing is attached: one smooth body, bone emerging from it. No ribs overhead, no eyes, no tendrils.
def scene_up_flesh(T):
    S = Scene()
    n, r, v_top, v_bot = 7, 0.11, 0.06, 1.90
    d = (v_bot - v_top) / (n - 1)
    zl = n * r
    step_h = lambda v: np.clip(r * (1 + (v_bot - v) / d), r, zl)
    def body(P):
        u, v, z = P[:, 0], P[:, 1], P[:, 2]
        # stepped core under the treads (sawtooth), smoothed into the side swellings and the jambs
        k = np.clip(np.floor((v_bot - v) / d), 0, n - 1)
        core = sd_rbox(P, (1.0, 0.98, 0.3), (0.72, 0.94, 0.4), 0.02)
        core = np.maximum(core, z - ((k + 1) * r - 0.03))
        core = np.maximum(core, v - (v_bot - 0.04))
        sides = []
        for u0, u1 in ((0.04, 0.36), (1.64, 1.96)):
            box = sd_rbox(P, ((u0 + u1) / 2, 1.0, 0.6), ((u1 - u0) / 2, 0.95, 0.65), 0.09)
            sides.append(smax(box, z - (step_h(v) + 0.17), 0.07))
        jambs = [sd_rbox(P, (c, 0.06, H_WALL / 2 - 0.03), (0.14, 0.13, H_WALL / 2 + 0.02), 0.08) for c in (0.17, 1.83)]
        dd = core
        for s_ in sides + jambs:
            dd = smin(dd, s_, 0.06)
        return dd
    S.add((0.0, -0.1, -0.06), (2.0, 1.97, H_WALL), body, TTISSUE)
    for k in range(n):                                      # bone treads, their ends buried in the side swellings
        vf = v_bot - k * d
        back = -0.3 if k == n - 1 else vf - d + 0.05      # a strip of tissue between plates
        z = (k + 1) * r
        S.add((0.26, back - 0.01, z - 0.06), (1.74, vf + 0.01, z + 0.01),
              lambda P, vf=vf, back=back, z=z: sd_rbox(P, (1.0, (back + vf) / 2, z - 0.025), (0.74, (vf - back) / 2, 0.025), 0.018), TBONE)
        T.goff[len(S.groups) - 1] = (-0.26 * BONE_TX + 120, 313 - ((back + vf) / 2) * BONE_TX)
    passage(S, 0.31, 1.69, TTISSUE)
    return S, (0.31, 1.69)


def scene_down_flesh(T):
    """The Workings plan, grown: a low rounded lip of tissue on four sides (gap in the front tile's down-left side)
    swelling out of the floor, the opening's edge rounded down into a tissue throat, and bone-plate treads fused
    into it, dropping towards the viewer."""
    S = Scene()
    hu0, hu1, hv0, hv1 = T_W + 0.04, 1.12, 0.46, 2 - T_W - 0.04
    hb, hn = 0.28, 0.18
    lips = [((0.0, 0.0), (0.18, 2.0), hb), ((0.0, 0.0), (2.0, 0.18), hb),
            ((1.82, 0.0), (2.0, 2.0), hn), ((0.0, 1.82), (1.08, 2.0), hn)]
    def ground(P):
        u, v, z = P[:, 0], P[:, 1], P[:, 2]
        hole = sd_rrect2(u, v, hu0, hu1, hv0, hv1, 0.06)
        g = smax(-hole, z, 0.07)
        for (u0, v0), (u1, v1), h in lips:
            g = smin(g, sd_rbox(P, ((u0 + u1) / 2, (v0 + v1) / 2, h / 2 - 0.04), ((u1 - u0) / 2, (v1 - v0) / 2, h / 2 + 0.04), 0.08), 0.05)
        return g
    S.add((-3.0, -3.0, -3.0), (5.0, 5.0, hb + 0.01), ground, TTISSUE)
    T.ground.add(len(S.groups) - 1)
    r, d = 0.12, 0.2
    for k in range(1, 9):
        vf, z = hv0 + k * d, -k * r
        S.add((hu0, vf - d - 0.01, -3.0), (hu1, vf - 0.03, z - 0.02),
              lambda P, vf=vf, z=z: sd_rbox(P, ((hu0 + hu1) / 2, vf - d / 2 - 0.02, (z - 3.0) / 2), ((hu1 - hu0) / 2 + 0.03, d / 2 - 0.01, (3.0 + z) / 2), 0.02), TTISSUE)
        S.add((hu0 + 0.02, vf - d + 0.03, z - 0.06), (hu1 - 0.02, vf + 0.01, z + 0.01),
              lambda P, vf=vf, z=z: sd_rbox(P, ((hu0 + hu1) / 2, vf - d / 2 + 0.02, z - 0.025), ((hu1 - hu0) / 2 - 0.03, d / 2 - 0.02, 0.025), 0.018), TBONE)
        T.goff[len(S.groups) - 1] = (-hu0 * BONE_TX, 313 - (vf - d / 2) * BONE_TX)
    return S


SCENES_T = {"labs": (scene_up_labs, scene_down_labs), "caves": (scene_up_caves, scene_down_caves),
            "flesh": (scene_up_flesh, scene_down_flesh)}
NOTES_T = {
    ("labs", "up"): "Stairs up, built in code (tools/stairs_build.py labs up) from the Labs sheets (l_wall, l_floor) with the walls' "
                    "shading: the stair is built of the wall. The off-white panel returns to frame an open cut through the wall; a straight "
                    "flight of floor-tile treads between two panel balustrades carrying the wall's grey stripe down the flight; black "
                    "passage beyond. Footprint 2 along the up-right wall x 2 deep. Mirrored for up-left walls. Anchor = footprint centre.",
    ("labs", "down"): "Stairs down, built in code (tools/stairs_build.py labs down) from the Labs sheets: low wall_lab walls on four "
                      "sides cut down like the cutaway walls, a gap in the down-left wall of the front tile, a tiled ledge to the back, "
                      "then a flight dropping towards the viewer down a shaft lined with the same panel. Footprint 2x2; anchor = footprint centre.",
    ("caves", "up"): "Stairs up, built in code (tools/stairs_build.py caves up) from the Antechamber sheets (c_floor detail in the "
                     "tablets' stone colour, c_wall): the tablets' carving at a giant's scale. Three steps, each riser about three human "
                     "risers, the full width of the footprint, the tablet spiral cut deep into every tread, climbing to a narrow "
                     "full-height slot in the wall. No parapet or rail. Footprint 2 along the up-right wall x 2 deep. Mirrored for "
                     "up-left walls. Anchor = footprint centre.",
    ("caves", "down"): "Stairs down, built in code (tools/stairs_build.py caves down) from the Antechamber sheets: a plain rectangular "
                       "opening filling the footprint, no wall or kerb; giant carved-stone steps drop towards the viewer, lit faintly green "
                       "(the fluid's #6ae04e) from the deep, the light catching the risers. "
                       "Footprint 2x2; anchor = footprint centre.",
    ("flesh", "up"): "Stairs up, built in code (tools/stairs_build.py flesh up) from the Flesh sheets (f_wall, f_floor, "
                     "aleph_tex_boneplate): a stair grown as a spine. Bone-plate treads fused into one swelling of tissue that carries "
                     "the flight, rises as its sides and stands as the jambs of the cut through the wall. Footprint 2 along the "
                     "up-right wall x 2 deep. Mirrored for up-left walls. Anchor = footprint centre.",
    ("flesh", "down"): "Stairs down, built in code (tools/stairs_build.py flesh down) from the Flesh sheets: a low rounded lip of "
                       "tissue swelling out of the floor on four sides (gap on the front tile's down-left side), the opening rounded "
                       "down into a tissue throat, bone-plate treads fused into it dropping towards the viewer. Footprint 2x2; anchor = footprint centre.",
}


def build_tier(tier, which, out):
    T = TierTex(tier)
    up_fn, down_fn = SCENES_T[tier]
    if which == "up":
        S, (cu0, cu1) = up_fn(T)
        def fn(Q, n, mat, gi, ao, sh):
            fog = np.exp(-np.maximum(0.1 - Q[:, 1], 0) * 7.0)
            t = np.maximum(-Q[:, 1], 0) / VIEW[1]
            cu, cz = Q[:, 0] + t * VIEW[0], Q[:, 2] + t * VIEW[2]
            seen = (Q[:, 1] > -0.005) | ((cu > cu0) & (cu < cu1) & (cz < H_WALL))
            return shade_tier(T, Q, n, mat, gi, ao, sh, fog), seen.astype(float)
        X0, X1, Y0, Y1, zmax, zmin = -72, 72, -64, 72, 1.7, -0.1
    else:
        S = down_fn(T)
        gset = np.array(sorted(T.ground))
        def fn(Q, n, mat, gi, ao, sh):
            fog = np.exp(-np.maximum(-Q[:, 2], 0) * T.fog_k)
            col = shade_tier(T, Q, n, mat, gi, ao, sh, fog)
            floor = np.isin(gi, gset) & (np.abs(Q[:, 2]) < 0.004) & (n[:, 2] > 0.95)
            return col, np.where(floor, 0.0, 1.0)
        X0, X1, Y0, Y1, zmax, zmin = -70, 70, -30, 70, 0.6, -2.5
    rgb, al = render(S, X0, X1, Y0, Y1, zmax, zmin, fn)
    return save_sprite(rgb, al, X0, Y0, which, out, NOTES_T[(tier, which)])


def save_sprite(rgb, al, X0, Y0, which, out, note):
    ys, xs = np.nonzero(al)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    img = np.dstack([(rgb * 255 + 0.5).astype(np.uint8), (al * 255).astype(np.uint8)])[y0:y1, x0:x1]
    name = "stairs_" + which
    os.makedirs(out, exist_ok=True)
    Image.fromarray(img, "RGBA").save(os.path.join(out, name + ".png"))
    anchor = [int(round(0 - X0 - x0)), int(round(32 - Y0 - y0))]
    pj = os.path.join(out, "props.json")
    meta = json.load(open(pj)) if os.path.exists(pj) else {}
    meta[name] = {"file": name + ".png", "size": [int(x1 - x0), int(y1 - y0)], "anchor": anchor, "tiles": [2, 2], "_note": note}
    json.dump(meta, open(pj, "w"), indent=1)
    print(name, meta[name]["size"], "anchor", anchor, "->", out)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("args", nargs="+", help="[tier] up|down   (tier: workings (default), labs, caves, flesh)")
    ap.add_argument("--out")
    a = ap.parse_args()
    if len(a.args) == 1:
        tier, which = "workings", a.args[0]
    else:
        tier, which = TIER_DIR.get(a.args[0], a.args[0]), a.args[1]
    if which not in ("up", "down") or tier not in TIER_DIR.values():
        ap.error("usage: stairs_build.py [workings|labs|caves|flesh] up|down")
    out = a.out or os.path.join(CONCEPTS, "world", tier, "stairs")
    if tier != "workings":
        return build_tier(tier, which, out)
    a.which, a.out = which, out
    T = Tex()
    if a.which == "up":
        S, _ = scene_up()
        X0, X1, Y0, Y1, zmax, zmin = -72, 72, -64, 72, 1.7, -0.1
        rgb, al = render(S, X0, X1, Y0, Y1, zmax, zmin, shade_up(T))
    else:
        S, _ = scene_down()
        X0, X1, Y0, Y1, zmax, zmin = -70, 70, -30, 70, 0.6, -2.5
        rgb, al = render(S, X0, X1, Y0, Y1, zmax, zmin, shade_down(T, None))
    ys, xs = np.nonzero(al)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    img = np.dstack([(rgb * 255 + 0.5).astype(np.uint8), (al * 255).astype(np.uint8)])[y0:y1, x0:x1]
    name = "stairs_" + a.which
    os.makedirs(a.out, exist_ok=True)
    Image.fromarray(img, "RGBA").save(os.path.join(a.out, name + ".png"))
    # anchor = footprint centre (1, 1, 0) -> screen (0, 32)
    anchor = [int(round(0 - X0 - x0)), int(round(32 - Y0 - y0))]
    pj = os.path.join(a.out, "props.json")
    meta = json.load(open(pj)) if os.path.exists(pj) else {}
    notes = {
        "up": "Stairs up, built in code (tools/stairs_build.py up) from the Workings sheets (wall_panel, floor_plate, wall_rock) with the walls' "
              "shading: two steel posts on the wall line flanking an open cut through the wall (no lintel), a straight flight between two low panel parapets, two curved fan steps, a black passage "
              "beyond. Footprint 2 along the up-right wall x 2 deep; the posts stand on the wall line. Mirrored for up-left walls. Anchor = footprint centre.",
        "down": "Stairs down, built in code (tools/stairs_build.py down) from the Workings sheets: low panel walls on all four sides, a gap in the "
                "down-left wall of the front tile, a plate ledge to the back, then a flight dropping towards the viewer through cut rock into the "
                "black under the near wall. Footprint 2x2; anchor = footprint centre.",
    }
    meta[name] = {"file": name + ".png", "size": [int(x1 - x0), int(y1 - y0)], "anchor": anchor, "tiles": [2, 2], "_note": notes[a.which]}
    json.dump(meta, open(pj, "w"), indent=1)
    print(name, meta[name]["size"], "anchor", anchor)


if __name__ == "__main__":
    main()
