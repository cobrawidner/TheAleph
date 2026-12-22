"""Cut-out puppet: ChatGPT body-part sheets -> 8-direction animated sprite sheets at 640x480 fidelity.

Input: one parts sheet per view (S, SW, W, NW, N), each the character's parts laid out on pure black in 3 rows
(plus an optional 4th row with a held item):
   row 1: head, torso-with-hips
   row 2: upper arm A, forearm+hand A, upper arm B, forearm+hand B
   row 3: thigh A, shin+foot A, thigh B, shin+foot B
   row 4 (optional): item held in hand B, drawn hanging straight down from the grip at its top
A = the limb on the left of the picture (in side views the far one), B = the right / near one.
Every part is drawn upright, hanging straight down, as it looks in that view.

The tool fits each part to a fixed skeleton (so every frame is consistent by construction), animates the skeleton
(idle, walk, attack, hit, death), mirrors the W-side views for the E side (D1 did this too), renders at 4x and
shrinks to the frame with binary alpha and the icon grade.

Usage: python puppet.py CONFIG.json
CONFIG: {"name": "husk", "views": {"S": "sheets/x.png", ...}, "out": "dir", "frame": [64, 80], "anchor": [32, 72],
         "height": 46, "style": "shamble" | "heavy" | "normal", "anims": {"idle": 6, "walk": 8, "attack": 10, "hit": 4, "death": 12},
         "item_len": 0.9, "brightness": 1.0,
         "grip": 50 (a hilt held across the fist: degrees forward of the forearm)}
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

SS = 4
VIEWS = ["S", "SW", "W", "NW", "N"]
DIRS = ["S", "SW", "W", "NW", "N", "NE", "E", "SE"]       # D1 order
MIRROR = {"NE": "NW", "E": "W", "SE": "SW"}
# view factors: how much a forward swing shows as rotation, and how much as foreshortening
KROT = {"S": 0.0, "SW": 0.7, "W": 1.0, "NW": 0.7, "N": 0.0}
KFS = {"S": 1.0, "SW": 0.55, "W": 0.0, "NW": 0.55, "N": 1.0}
# skeleton in px for a 46 px figure, feet at (0, 0), y up is negative
SHOULDER_X = {"S": 7.0, "SW": 5.0, "W": 1.2, "NW": 5.0, "N": 7.0}
HIP_X = {"S": 3.8, "SW": 2.8, "W": 0.8, "NW": 2.8, "N": 3.8}
# A forearm shield: its long axis is always at right angles to the forearm. At rest the elbow is bent and the
# forearm angles forward and down, so the shield leans top-forward at his side; raised to block, the forearm
# comes level and the shield stands upright in front of him.
SHIELD_REST = {"S": 0.6, "SW": 0.75, "W": 0.9, "NW": 0.75, "N": 0.6}      # how wide its face shows, by view
SHIELD_BLOCK = {"S": 1.0, "SW": 0.85, "W": 0.5, "NW": 0.85, "N": 1.0}
SHIELD_REST_FA = 40.0      # extra elbow bend on the shield arm: the forearm rests about 45 degrees forward
SPLAY = 25.0                        # degrees a held blade angles out from the leg in front/back views


def grade(rgb):
    lum = rgb.mean(-1, keepdims=True)
    rgb = lum + (rgb - lum) * 0.88
    rgb = np.clip((rgb - 0.015) / 0.95, 0, 1)
    return rgb ** 1.08


# ---------------------------------------------------------------- parts ----
def cut_parts(path, want_item):
    """Segment the sheet into parts; returns dict name -> RGBA image (cropped)."""
    im = Image.open(path).convert("RGB")
    a = np.asarray(im).astype(np.float32) / 255
    fg = a.max(-1) > 0.06
    fg = ndi.binary_opening(fg, iterations=1)
    fg = ndi.binary_closing(fg, iterations=3)
    lab, n = ndi.label(fg)
    sizes = ndi.sum(fg, lab, range(1, n + 1))
    big = sorted([i + 1 for i in range(n)], key=lambda i: -sizes[i - 1])
    n_items = int(want_item)
    need = 10 + n_items
    keep = [i for i in big if sizes[i - 1] > sizes[big[0] - 1] * 0.012][: need + 8]
    objs = ndi.find_objects(lab)
    comps = []
    for i in keep:
        sl = objs[i - 1]
        cy = (sl[0].start + sl[0].stop) / 2; cx = (sl[1].start + sl[1].stop) / 2
        comps.append({"i": i, "sl": sl, "cx": cx, "cy": cy, "size": sizes[i - 1], "h": sl[0].stop - sl[0].start})
    # merge small fragments into the nearest large part
    comps.sort(key=lambda c: -c["size"])
    main, frags = comps[:need], comps[need:]
    for f in frags:
        best = min(main, key=lambda c: (c["cx"] - f["cx"]) ** 2 + (c["cy"] - f["cy"]) ** 2)
        lab[lab == f["i"]] = best["i"]
    # rows: cluster by y centre
    main.sort(key=lambda c: c["cy"])
    # rows: a part joins the current row when its vertical extent overlaps the row's (parts in a row differ in height)
    rows, cur = [], [main[0]]
    r0, r1 = main[0]["sl"][0].start, main[0]["sl"][0].stop
    for c in main[1:]:
        y0, y1 = c["sl"][0].start, c["sl"][0].stop
        ov = min(r1, y1) - max(r0, y0)
        if ov > 0.3 * min(y1 - y0, r1 - r0):
            cur.append(c); r0, r1 = min(r0, y0), max(r1, y1)
        else:
            rows.append(cur); cur = [c]; r0, r1 = y0, y1
    rows.append(cur)
    sizes_ok = [len(r) for r in rows]
    exp = [2, 4, 4] + ([n_items] if n_items else [])
    if sizes_ok != exp:
        raise ValueError(f"{os.path.basename(path)}: rows {sizes_ok}, expected {exp}")
    for r in rows:
        r.sort(key=lambda c: c["cx"])
    names = [["head", "torso"], ["uarmA", "farmA", "uarmB", "farmB"], ["thighA", "shinA", "thighB", "shinB"], ["item", "shield"]]
    out = {}
    for r, nm in zip(rows, names):
        for c, name in zip(r, nm):
            mask = ndi.binary_fill_holes(lab == c["i"])
            ys, xs = np.nonzero(mask)
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            rgb = (a[y0:y1, x0:x1] * 255).astype(np.uint8)
            al = (mask[y0:y1, x0:x1] * 255).astype(np.uint8)
            out[name] = Image.fromarray(np.dstack([rgb, al]), "RGBA")
    return out


def cut_row_item(path, row, col, per_row):
    """Return the col-th object (left to right) of the row-th row of a sheet of separate objects on black."""
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.float32) / 255
    fg = ndi.binary_closing(ndi.binary_opening(a.max(-1) > 0.06, iterations=1), iterations=3)
    lab, n = ndi.label(fg)
    sizes = ndi.sum(fg, lab, range(1, n + 1))
    keep = [i + 1 for i in range(n) if sizes[i] > sizes.max() * 0.08]
    objs = ndi.find_objects(lab)
    cs = [(i, (objs[i - 1][0].start + objs[i - 1][0].stop) / 2, (objs[i - 1][1].start + objs[i - 1][1].stop) / 2) for i in keep]
    cs.sort(key=lambda c: c[1])
    rows, cur = [], [cs[0]]
    for c in cs[1:]:
        if c[1] - cur[-1][1] > 80:
            rows.append(cur); cur = [c]
        else:
            cur.append(c)
    rows.append(cur)
    r = sorted(rows[row], key=lambda c: c[2])
    if len(r) != per_row:
        raise ValueError(f"{os.path.basename(path)} row {row}: {len(r)} objects, expected {per_row}")
    i = r[col][0]
    mask = ndi.binary_fill_holes(lab == i)
    ys, xs = np.nonzero(mask)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return Image.fromarray(np.dstack([(a[y0:y1, x0:x1] * 255).astype(np.uint8), (mask[y0:y1, x0:x1] * 255).astype(np.uint8)]), "RGBA")


def cut_columns(path, n):
    """n objects side by side that may each be in pieces (a pair of wings): split at the n-1 widest empty
    column gaps; each slot cropped to its content, background keyed out."""
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.float32) / 255
    fg = ndi.binary_opening(a.max(-1) > 0.06, iterations=1)
    occ = fg.any(0)
    gaps, x = [], 0
    while x < len(occ):
        if not occ[x]:
            x0 = x
            while x < len(occ) and not occ[x]:
                x += 1
            if x0 > 0 and x < len(occ):
                gaps.append((x - x0, (x0 + x) // 2))
        x += 1
    cuts = sorted(c for _, c in sorted(gaps, reverse=True)[: n - 1])
    edges = [0] + cuts + [a.shape[1]]
    out = []
    for x0, x1 in zip(edges, edges[1:]):
        m = fg[:, x0:x1]
        lab, k = ndi.label(m)
        if k:
            sz = ndi.sum(m, lab, range(1, k + 1))
            m = np.isin(lab, [i + 1 for i in range(k) if sz[i] > sz.max() * 0.02])
        m = ndi.binary_fill_holes(ndi.binary_closing(m, iterations=2))
        ys, xs = np.nonzero(m)
        sl = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
        rgb = (a[:, x0:x1][sl] * 255).astype(np.uint8)
        out.append(Image.fromarray(np.dstack([rgb, (m[sl] * 255).astype(np.uint8)]), "RGBA"))
    return out


# ------------------------------------------------------------- skeleton ----
# Hand-posed walk (tests/walk_editor.tscn): 4 keyframes for the first half of the stride, in pose_curve's terms
# (A = the shield / off arm, B = the weapon arm; legs A and B). The second half is the first with A and B swapped.
WALK_KEYS = None
WALK_FIELDS = ("thA", "shA", "thB", "shB", "uaA", "faA", "uaB", "faB", "lean", "dy", "dx", "head")
WALK_SWAP = {"thA": "thB", "thB": "thA", "shA": "shB", "shB": "shA", "uaA": "uaB", "uaB": "uaA", "faA": "faB", "faB": "faA"}


def walk_from_keys(keys, f, n):
    """The walk's joint angles at frame f of n, between the hand-posed keys (8 per cycle, 4 posed + 4 mirrored)."""
    def key(i):
        i %= 8
        k = keys[i % 4]
        if i < 4:
            return k
        return {fld: k[WALK_SWAP.get(fld, fld)] for fld in WALK_FIELDS}
    x = 8.0 * f / n
    i = int(math.floor(x)); w = x - i
    a, b = key(i), key(i + 1)
    return {fld: a[fld] * (1 - w) + b[fld] * w for fld in WALK_FIELDS}


# D1's dungeon stance (its town and dungeon sets of stand and walk frames): out of town the hero stands and walks
# ready to fight, in a stance for what they hold. ready_<stance> stands, advance_<stance> walks. A = the shield /
# off arm, B = the weapon arm; arms absolute, lean added, legs bent by "crouch" degrees at the knee.
#   cock: how far the weapon's hand placement goes from rest toward the top of the wind-up (gear editor "windup").
#   aim: the rifle's rest -> shouldered placement (firearm only).
STANCE_FAMILIES = {"shield": ["blade", "breaker", "cutter", "shield"], "onehand": ["blade", "breaker", "cutter"],
                   "twohand": ["cutter", "breaker", "blade"], "firearm": ["firearm"], "staff": ["psi_staff"]}
STANCE_DEFAULTS = {"sway_ready": 1.5, "sway_advance": 4.0, "lead_foot": 10, "breath": 1.5}


def load_stances(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "classes", "stances.json")):
    """The stance poses (classes/stances.json, editable by hand) with the families each one shows."""
    doc = json.load(open(path))
    return {s: dict(STANCE_DEFAULTS, families=fams, **doc[s]) for s, fams in STANCE_FAMILIES.items()}


STANCES = load_stances()
STANCE_FRAMES = {"ready": 16, "advance": 8}   # standing: one slow breath


def stance_of(anim):
    """("ready" | "advance", stance) for a stance animation, else None."""
    kind, _, s = anim.partition("_")
    return (kind, s) if kind in STANCE_FRAMES and s in STANCES else None


def stance_pose(P, kind, s, f, n):
    st = STANCES[s]
    p = 2 * math.pi * f / n
    if kind == "advance":
        if WALK_KEYS:
            P.update(walk_from_keys(WALK_KEYS, f, n))
        else:
            P["thA"] = 24 * math.sin(p); P["thB"] = -24 * math.sin(p)
            P["shA"] = -22 * max(0.0, -math.cos(p)) - 6; P["shB"] = -22 * max(0.0, math.cos(p)) - 6
            P["dy"] = -1.2 * abs(math.cos(p))
        sway = st["sway_advance"] * math.sin(p)    # the guard rides the stride a little
    else:
        sway = st["sway_ready"] * math.sin(p)
        P["thA"] += st["lead_foot"]; P["thB"] -= st["lead_foot"] * 0.8   # lead foot forward
    # A slow, heavy breath while standing (0 at frame 0, full at mid-cycle): the knees ease up so the body
    # rises with the feet planted, the chest tips back, the guard and the head lift.
    b = st["breath"] * (1 - math.cos(p)) / 2 if kind == "ready" else 0.0
    c = st["crouch"] - 4.0 * b                     # knees bent: thighs forward, shins back, body lower
    P["thA"] += c * 0.5; P["thB"] += c * 0.5; P["shA"] -= c; P["shB"] -= c
    P["dy"] += c / 22.0 * 1.4
    P["uaA"] = st["uaA"] - sway + 3.0 * b; P["faA"] = st["faA"]
    P["uaB"] = st["uaB"] + sway + 3.0 * b; P["faB"] = st["faB"]
    P["lean"] += st["lean"] - 2.0 * b
    P["head"] -= st["lean"] * 0.5 + 3.0 * b        # eyes stay on the enemy
    if "aim" in st:
        P["aim"] = st["aim"]
    else:
        P["cock"] = st["cock"]
    return P


def pose_curve(anim, f, n, style):
    """Joint angles in degrees (positive = forward swing) and body offsets for frame f of n."""
    p = 2 * math.pi * f / n
    t = f / max(1, n - 1)
    P = dict(thrown=0, aim=0, thA=0, shA=0, thB=0, shB=0, uaA=0, faA=8, uaB=0, faB=8, lean=0, dx=0, dy=0, head=0, fall=0, squash=1.0, item=0, wrist=0)
    if stance_of(anim):
        P = stance_pose(P, *stance_of(anim), f, n)
        P["anim"] = anim; P["t"] = t
        return P
    shamble = style == "shamble"
    skitter = style == "skitter"
    quad = style == "quad"                         # on all fours: body pitched forward, forelimbs walk with the legs
    if quad:
        P.update(lean=0, head=0, uaA=0, uaB=0, faA=0, faB=0)
    if skitter:
        P.update(lean=22, faA=20, faB=20, uaA=18, uaB=18, head=-14)
    heavy = style == "heavy"
    if shamble:
        P.update(lean=9, faA=28, faB=22, uaA=12, uaB=6, head=6)
    if heavy:
        P.update(lean=4, faA=12, faB=18)
    if anim == "idle":
        P["dy"] = -0.6 * (1 - math.cos(p)) / 2
        P["uaA"] += 3 * math.sin(p); P["uaB"] -= 3 * math.sin(p)
        P["head"] += 2 * math.sin(p)
    elif anim == "walk" and WALK_KEYS:
        P.update(walk_from_keys(WALK_KEYS, f, n))
    elif anim == "walk":
        amp = 16 if shamble else (20 if heavy else (30 if skitter else 26))
        P["thA"] = amp * math.sin(p); P["thB"] = -amp * math.sin(p)
        P["shA"] = -22 * max(0.0, -math.cos(p)) - 6; P["shB"] = -22 * max(0.0, math.cos(p)) - 6
        arm = 8 if shamble else (26 if quad else 18)
        if quad:   # trot: each forelimb moves with the opposite hind leg, so A moves against thigh A
            P["uaA"] += arm * math.sin(p); P["uaB"] -= arm * math.sin(p)
            P["faA"] = -14 * max(0.0, math.cos(p)); P["faB"] = -14 * max(0.0, -math.cos(p))
        else:
            P["uaA"] += -arm * math.sin(p); P["uaB"] += arm * math.sin(p)
        P["dy"] = -1.2 * abs(math.cos(p))
        if shamble:
            P["dx"] = 0.6 * math.sin(p)
    elif anim == "attack" and style == "rifle":     # shoulder the rifle, fire with a kick, lower
        up = min(1.0, t / 0.3) if t < 0.8 else max(0.0, 1 - (t - 0.8) / 0.2)
        kick = math.exp(-((t - 0.45) / 0.06) ** 2)
        P["uaB"] = 80 * up; P["faB"] = 5 * up + 8 * (1 - up); P["uaA"] = 70 * up; P["faA"] = 30 * up + 8 * (1 - up)
        P["lean"] -= 8 * kick; P["dx"] = 1.5 * kick; P["head"] -= 3 * kick
        P["item"] = 0; P["aim"] = up; P["kick"] = kick
    elif anim == "attack":
        if t < 0.45:
            k = t / 0.45
            P["uaB"] = P["uaB"] + (150 - P["uaB"]) * k; P["faB"] = 30 * k + 8; P["lean"] -= 6 * k
            P["uaA"] += 20 * k
            P["wrist"] = 50 * k                    # the blade cocks back over the shoulder
        elif t < 0.65:
            k = (t - 0.45) / 0.2
            P["uaB"] = 150 - 170 * k; P["faB"] = 30 - 25 * k; P["lean"] += 16 * k - 6; P["dx"] = -2 * k
            P["wrist"] = 50 - 70 * k               # and whips through ahead of the arm
        else:
            k = (t - 0.65) / 0.35
            P["uaB"] = -20 + (20 + P["uaB"]) * k; P["lean"] += 10 * (1 - k); P["dx"] = -2 * (1 - k)
            P["wrist"] = -20 * (1 - k)
        P["item"] = 1
    elif anim == "block":                          # shield arm (A before any lead swap) comes up and across
        k = math.sin(math.pi * min(1.0, t * 1.4))
        P["uaA"] = 65 * k + P["uaA"] * (1 - k); P["faA"] = 50 * k + P["faA"] * (1 - k); P["lean"] -= 4 * k; P["dx"] = 1.0 * k
    elif anim == "cast":                           # both hands thrust forward and up, hold, return
        k = math.sin(math.pi * min(1.0, t * 1.15)) if t < 0.87 else 0.0
        P["uaA"] = 95 * k + P["uaA"] * (1 - k); P["uaB"] = 95 * k + P["uaB"] * (1 - k)
        P["faA"] = 15 * k + P["faA"] * (1 - k); P["faB"] = 15 * k + P["faB"] * (1 - k); P["lean"] -= 5 * k; P["head"] -= 4 * k
    elif anim in ("cower", "talk"):                # D1 Gharbad: crouch, arms up before the face, trembling
        k = min(1.0, t * 3) if anim == "cower" else 0.6 + 0.4 * math.sin(p)
        P["lean"] += 12 * k; P["dy"] = 3 * k; P["uaA"] = 70 * k; P["uaB"] = 70 * k; P["faA"] = 95 * k; P["faB"] = 95 * k
        P["head"] += 12 * k; P["dx"] = 0.5 * math.sin(4 * p)
        P["thA"] = P["thB"] = 18 * k; P["shA"] = P["shB"] = -30 * k
    elif anim == "raise":                          # Foreman raising the dead: both arms up and out, hold, slam down
        k = math.sin(math.pi * min(1.0, t / 0.8)) if t < 0.8 else 0.0
        P["uaA"] = 120 * k; P["uaB"] = 120 * k; P["faA"] = 20 * k; P["faB"] = 20 * k; P["lean"] -= 8 * k; P["head"] -= 10 * k
    elif anim == "throw":                          # overhand throw with the item hand
        if t < 0.5:
            k = t / 0.5; P["uaB"] = -40 * k; P["faB"] = 60 * k; P["lean"] -= 6 * k
        else:
            k = min(1.0, (t - 0.5) / 0.2); P["uaB"] = -40 + 170 * k; P["faB"] = 60 - 55 * k; P["lean"] += 12 * k - 6
        P["item"] = 1 if t < 0.62 else 0; P["thrown"] = 1
    elif anim == "hit":
        k = math.sin(math.pi * min(1.0, t * 1.3))
        P["lean"] -= 14 * k; P["dx"] = 2.0 * k; P["head"] -= 10 * k; P["uaA"] -= 15 * k; P["uaB"] -= 15 * k
    elif anim == "death":
        if t < 0.4:
            k = t / 0.4
            P["thA"] = P["thB"] = 35 * k; P["shA"] = P["shB"] = -70 * k; P["dy"] = 7 * k; P["lean"] += 15 * k
            P["uaA"] -= 20 * k; P["uaB"] -= 25 * k; P["head"] += 15 * k
        else:
            k = (t - 0.4) / 0.6
            P.update(thA=35, thB=35, shA=-70, shB=-70, dy=7, lean=P["lean"] + 15, head=P["head"] + 15)
            P["fall"] = 82 * (k ** 1.6); P["squash"] = 1.0 - 0.22 * k; P["dx"] = 6 * k
    P["anim"] = anim; P["t"] = t
    return P


def apply_pose(P, anim, f, n, offs):
    """Config "pose": per-actor joint offsets on top of the style (a deeper hunch, arms carried forward, a crouch).
    They fade out over the first 40% of a death (the body still ends flat); the striking arm (B) keeps its own
    curve in an attack or throw, and both arms in a cast."""
    if not offs:
        return P
    t = f / max(1, n - 1)
    w = max(0.0, 1.0 - t / 0.4) if anim == "death" else 1.0
    skip = {"uaB", "faB", "wrist"} if anim in ("attack", "throw") else ({"uaA", "faA", "uaB", "faB"} if anim == "cast" else set())
    P = dict(P)
    for k, v in offs.items():
        if k not in skip and k in P:
            P[k] = P[k] + v * w
    return P


def rot(v, deg):
    r = math.radians(deg)
    return (v[0] * math.cos(r) - v[1] * math.sin(r), v[0] * math.sin(r) + v[1] * math.cos(r))


class Rig:
    SX = {"S": 0.40, "SW": 0.30, "W": 0.06, "NW": 0.30, "N": 0.40}     # shoulder offset, fraction of torso width
    HX = {"S": 0.19, "SW": 0.14, "W": 0.03, "NW": 0.14, "N": 0.19}     # hip offset

    def __init__(self, parts, view, height, item_len, widen=None, k=None):
        """One uniform scale per view, so the parts keep the proportions they were drawn with."""
        self.p = parts; self.v = view; self.h = height; self.item_len = item_len
        self.shield_pose = None                    # {"rest": {...}, "block": {...}} placed by hand (tools/shield_editor)
        self.hide_shield = False                   # the shield editor's body frames are drawn without it
        self.kb = 0.0                              # how far into a block this frame is
        self.shield_info = None                    # where the shield went this frame, relative to its forearm
        self.weapon_pose = None                    # {"rest", "windup", "strike"} placed by hand, like the shield
        self.hide_item = False
        self.weapon_info = None
        self.item_behind = None
        self.widen = widen or {}                   # thicken limbs so they survive 1x ({"arm": 1.4, "leg": 1.15})
        self.squash = 1.0
        self.limb_scale = {}                       # lengthen limbs ({"uarm": 1.15, "farm": 1.35}): set_limb_scale
        self.head_scale = 1.0
        self.attach = []                           # rigid pieces pinned to the torso (wings, a tank): see main()
        self.hem = None                            # a coat flaring below the hips, cut from the torso's own hem
        self.extra_arm = None                      # a third arm (off side, lower on the torso), copies the off arm
        H = lambda k: parts[k].size[1]
        legs = lambda a, b: (H(a) + H(b)) / 2
        thigh, shin = legs("thighA", "thighB"), legs("shinA", "shinB")
        uarm, farm = legs("uarmA", "uarmB"), legs("farmA", "farmB")
        # visible fractions (the rest overlaps at the joints)
        self.k = {"head": 0.80, "torso": 0.74, "thigh": 0.84, "shin": 0.94, "uarm": 0.86, "farm": 0.95}
        self.k.update(k or {})
        self.lead = "B"
        self.anatomical = False                    # parts labelled A = his right, B = his left in every view
        self.item_grip = None                      # where the hand holds the item, fraction from its top (None: at the top)
        self.grip = None                           # degrees the item stands forward of the forearm (a fist holds a hilt
                                                   # across the forearm, not in line with it); None: in line (claws, tools)
        self.hunch = 1.0                           # front-view torso height factor for hunched creatures
        self.shoulder_y = 0.07                     # shoulder joint below the neck, fraction of the torso length                     # e.g. {"torso": 0.66} when an apron or coat hangs below the hips
        src = H("head") * self.k["head"] + H("torso") * self.k["torso"] + thigh * self.k["thigh"] + shin * self.k["shin"]
        self.s = height / src                      # figure px per source px
        self.u = height / 46.0
        self.L = {"head": H("head") * self.s * self.k["head"], "torso": H("torso") * self.s * self.k["torso"],
                  "thigh": thigh * self.s * self.k["thigh"], "shin": shin * self.s * self.k["shin"],
                  "uarm": uarm * self.s * self.k["uarm"], "farm": farm * self.s * self.k["farm"]}
        self.hip_y = -(self.L["thigh"] + self.L["shin"])
        self.neck = self.hip_y - self.L["torso"]
        tw = parts["torso"].size[0] * self.s
        self.sx = tw * self.SX[view]; self.hx = tw * self.HX[view]

    def set_limb_scale(self, d):
        self.limb_scale = dict(d or {})
        for k, f in self.limb_scale.items():
            self.L[k] *= f
        self.hip_y = -(self.L["thigh"] + self.L["shin"])
        self.neck = self.hip_y - self.L["torso"]

    def src_part(self, name):
        """A part image at this view's scale, 4x the frame's pixels (what shield and weapon quads warp)."""
        cache = self.__dict__.setdefault("_src", {})
        if name not in cache:
            if name == "shield_back":          # the look's drawn back if it has one, else made from its front
                im = self.p["shield_back"] if self.p.get("shield_back") is not None else shield_back(self.p["shield"])
            else:
                im = self.p[name]
            k = self.s * SS
            cache[name] = im.resize((max(1, int(im.size[0] * k)), max(1, int(im.size[1] * k))), Image.LANCZOS)
        return cache[name]

    def bone(self, start, ang_world, length, fs):
        """Bone from start; ang_world = forward swing in degrees (forward is -x on screen).
        Returns the end point, the image rotation for PIL (counter-clockwise positive) and the length scale
        (foreshortening; always positive now)."""
        kr = KROT[self.v]; kf = KFS[self.v]
        if kf > 0 and abs(ang_world) > 90:
            # raised past horizontal in a front/back/diagonal view: blend from the 90 degree pose toward straight up,
            # so the limb keeps pointing forward on screen (the old flip sent diagonal limbs backward)
            sg = 1 if ang_world > 0 else -1
            r9 = math.radians(90 * kr) * sg
            s9 = 1.0 - kf * 0.28
            v9 = (-math.sin(r9) * s9, math.cos(r9) * s9)
            t = min(1.0, (abs(ang_world) - 90) / 90)
            v = (v9[0] * (1 - t), v9[1] * (1 - t) - t)
            scale = max(0.3, math.hypot(*v))
            a = math.degrees(math.atan2(-v[0], v[1]))
            end = (start[0] + v[0] / math.hypot(*v) * length * scale, start[1] + v[1] / math.hypot(*v) * length * scale)
            return end, -a, scale
        a = ang_world * kr
        scale = 1.0 - kf * 0.28 * (1 - math.cos(math.radians(ang_world)))
        r = math.radians(a)
        d = (-math.sin(r), math.cos(r))
        end = (start[0] + d[0] * length * scale, start[1] + d[1] * length * scale)
        return end, -a, scale

    def placed(self, name, start, a, length, scale_y):
        """Image of a part at the view's uniform scale; returns (image, pivot in image, angle).
        scale_y foreshortens (negative = raised past horizontal, drawn flipped with the pivot at the bottom)."""
        im = self.p[name]
        w, h = im.size
        s = self.s * SS
        kind = "arm" if "arm" in name else ("leg" if ("thigh" in name or "shin" in name) else name)
        ls = self.limb_scale.get(name.rstrip("AB"), 1.0)
        if ls < 1.0:                               # a shortened bone: the piece overlaps its neighbour instead of
            ls = 1.0 - (1.0 - ls) * self.squash    # squashing (squash 0 keeps it whole, 1 squashes it fully)
        ww, hh = max(1, int(w * s * self.widen.get(kind, 1.0))), max(1, int(h * s * ls * max(0.3, abs(scale_y))))
        im = im.resize((ww, hh), Image.LANCZOS)
        top = (1 - self.k.get(name.rstrip("AB"), 0.9)) * 0.5 * hh   # the joint cap overlaps the parent
        if scale_y < 0:
            im = im.transpose(Image.FLIP_TOP_BOTTOM)
            return im, (ww / 2, hh - top), a
        return im, (ww / 2, top), a

    def frame(self, P):
        """List of draw ops (image, pivot-in-image, pivot-in-figure, angle) in back-to-front order."""
        u = self.u; v = self.v
        self.shield_info = self.weapon_info = None
        if self.lead == "A":                       # the held item and the attack belong to the A arm in this view
            P = dict(P)
            P["uaA"], P["uaB"], P["faA"], P["faB"] = P["uaB"], P["uaA"], P["faB"], P["faA"]
        if "shield" in self.p and self.grip is not None:
            g = "B" if self.lead == "A" else "A"
            P = dict(P)
            kb = min(1.0, max(0.0, P["ua" + g] / 65.0))      # how far into a block (its upper arm reaches 65)
            P["fa" + g] += SHIELD_REST_FA * (1 - kb) - 20.0 * kb   # blocking: forearm level, shield upright
            self.kb = kb
        sx, hx = self.sx, self.hx
        lean = P["lean"] * KROT[v]
        base = (P["dx"] * u, P["dy"] * u)
        hipc = (base[0], base[1] + self.hip_y)
        tsy = 1 - KFS[v] * (1 - self.hunch)        # a hunched body seen from the front or back looks shorter
        neck = (hipc[0] + rot((0, (self.neck - self.hip_y) * tsy), -lean)[0], hipc[1] + rot((0, (self.neck - self.hip_y) * tsy), -lean)[1])
        side = 1 if v in ("SW", "W", "NW") else 0
        ops = {}
        flip = -1 if (self.anatomical and v in ("NW", "N")) else 1   # his right is on the picture's right from behind
        for limb, (jx, jy, up, low, lo_name, up_name) in {
            "A": (-1, 0, "thA", "shA", "shinA", "thighA"), "B": (1, 0, "thB", "shB", "shinB", "thighB")}.items():
            hipj = (hipc[0] + flip * jx * hx, hipc[1])
            knee, a1, s1 = self.bone(hipj, P[up], self.L["thigh"], 1)
            ankle, a2, s2 = self.bone(knee, P[up] + P[low], self.L["shin"], 1)
            ops["thigh" + limb] = self.placed(up_name, hipj, a1, self.L["thigh"], s1) + (hipj,)
            ops["shin" + limb] = self.placed(lo_name, knee, a2, self.L["shin"], s2) + (knee,)
        for limb, jx, upk, lok in (("A", -1, "uaA", "faA"), ("B", 1, "uaB", "faB")):
            sh = (neck[0] + flip * jx * sx, neck[1] + self.shoulder_y * self.L["torso"])
            elbow, a1, s1 = self.bone(sh, P[upk], self.L["uarm"], 1)
            wrist, a2, s2 = self.bone(elbow, P[upk] + P[lok], self.L["farm"], 1)
            ops["uarm" + limb] = self.placed("uarm" + limb, sh, a1, self.L["uarm"], s1) + (sh,)
            ops["farm" + limb] = self.placed("farm" + limb, elbow, a2, self.L["farm"], s2) + (elbow,)
            if limb == self.lead and "item" in self.p and not (P.get("thrown") and not P["item"]):
                if self.grip is not None:
                    ia = P[upk] + P[lok] + self.grip + P["wrist"]
                    ia = (ia + 180) % 360 - 180
                else:
                    ia = P[upk] + P[lok] + (25 if P["item"] else 0)
                end, a3, s3 = self.bone(wrist, ia, self.L["farm"] * self.item_len * 2.2, 1)
                im3, piv3, ang3 = self.placed("item", wrist, a3, self.L["farm"] * self.item_len * 2.2, s3)
                if self.item_grip is not None:
                    gy = self.item_grip * im3.size[1]
                    piv3 = (piv3[0], im3.size[1] - gy if s3 < 0 else gy)
                if self.grip is not None:          # a hilt held out from the hip, not along the leg, in front views
                    ang3 -= SPLAY * KFS[v] * (1 if wrist[0] < neck[0] else -1)
                fdx, fdy = wrist[0] - elbow[0], wrist[1] - elbow[1]
                flen = max(1e-6, math.hypot(fdx, fdy)); fa_ang = math.atan2(fdy, fdx)
                self.weapon_info = {"along": 1.0, "across": 0.0, "rel": -math.radians(ang3) - fa_ang, "sx": 1.0,
                                    "sy": max(0.3, abs(s3)), "elbow": elbow, "wrist": wrist}
                self.item_behind = None
                if self.weapon_pose:
                    q, near = weapon_blend(self.weapon_pose, P)
                    self.item_behind = bool(near.get("behind", v in ("N", "NW")))
                    px, py = -fdy / flen, fdx / flen
                    gp = (elbow[0] + fdx * q["along"] + px * q["across"], elbow[1] + fdy * q["along"] + py * q["across"])
                    itm = self.p["item"]; ss = self.s * SS
                    src = itm.resize((max(1, int(itm.size[0] * ss)), max(1, int(itm.size[1] * ss))), Image.LANCZOS)
                    quad = shield_quad(src.size[0], src.size[1], q["sx"], q["sy"], q["yaw"], q["pitch"],
                                       bool(near.get("flip", False)), fa_ang + q["rel"], (0.5, self.item_grip or 0.0))
                    im3, piv3 = warp_quad(src, quad)
                    ang3 = 0.0; wrist_at = gp
                else:
                    wrist_at = wrist
                if not self.hide_item:
                    ops["item"] = (im3, piv3, ang3, wrist_at)
            if limb != self.lead and "shield" in self.p:
                # Long axis at right angles to the forearm, in the plane the arm swings in: the forearm points
                # (forward sin fw, down cos fw), so the shield's top points (forward cos fw, up sin fw).
                fw = P[upk] + P[lok]
                mid = (elbow[0] + (wrist[0] - elbow[0]) * 0.6, elbow[1] + (wrist[1] - elbow[1]) * 0.6)
                sim = self.p["shield"]; ss = self.s * SS
                r = math.radians(fw)
                lx, ly = -math.cos(r) * KROT[v], -math.sin(r)            # on screen: forward is -x, up is -y
                tall = max(0.45, math.hypot(lx, ly * (1 - 0.28 * KFS[v] * abs(math.cos(r)))))
                ang = math.degrees(math.atan2(-lx, -ly))                 # PIL turns counter-clockwise
                k = min(1.0, max(0.0, (fw - 45) / 60.0))
                w = SHIELD_REST[v] * (1 - k) + SHIELD_BLOCK[v] * k
                # The same placement relative to the forearm: along it (0 elbow, 1 wrist), across it (px, to the
                # forearm's clockwise side), turned `rel` radians from it (clockwise), width and height factors.
                fdx, fdy = wrist[0] - elbow[0], wrist[1] - elbow[1]
                flen = max(1e-6, math.hypot(fdx, fdy)); fa_ang = math.atan2(fdy, fdx)
                self.shield_info = {"along": 0.6, "across": 0.0, "rel": -math.radians(ang) - fa_ang, "sx": w, "sy": tall,
                                    "elbow": elbow, "wrist": wrist}
                self.shield_behind = None
                if self.shield_pose:
                    q, near = blend_place(self.shield_pose["rest"], self.shield_pose["block"], self.kb)
                    self.shield_behind = bool(near.get("behind", v == "NW"))
                    px, py = -fdy / flen, fdx / flen
                    mid = (elbow[0] + fdx * q["along"] + px * q["across"], elbow[1] + fdy * q["along"] + py * q["across"])
                    if self.shield_behind:         # on the far side of the body: we see its back
                        sim = self.p["shield_back"] if self.p.get("shield_back") is not None else shield_back(sim)
                    src = sim.resize((max(1, int(sim.size[0] * ss)), max(1, int(sim.size[1] * ss))), Image.LANCZOS)
                    quad = shield_quad(src.size[0], src.size[1], q["sx"], q["sy"], q["yaw"], q["pitch"],
                                       bool(near.get("flip", False)), fa_ang + q["rel"])
                    img, piv = warp_quad(src, quad)
                    if q["yaw"]:                       # turned away from the light, its face shows darker
                        arr = np.asarray(img).astype(np.float32)
                        arr[..., :3] *= 0.7 + 0.3 * abs(math.cos(q["yaw"]))
                        img = Image.fromarray(arr.astype(np.uint8), "RGBA")
                    if not self.hide_shield:
                        ops["shield"] = (img, piv, 0.0, mid)
                    continue
                sim = sim.resize((max(1, int(sim.size[0] * ss * w)), max(1, int(sim.size[1] * ss * tall))), Image.LANCZOS)
                if w < 1.0:                        # the face turned away from the light shows darker
                    arr = np.asarray(sim).astype(np.float32)
                    arr[..., :3] *= 0.7 + 0.3 * w
                    sim = Image.fromarray(arr.astype(np.uint8), "RGBA")
                if not self.hide_shield:
                    ops["shield"] = (sim, (sim.size[0] / 2, sim.size[1] / 2), ang, mid)
        # torso: top pinned at the neck, length to the hips
        tim, tpiv, _ = self.placed("torso", neck, lean, 0, tsy)
        ops["torso"] = (tim, (tpiv[0], tpiv[1] * 0.4), lean, neck)
        im = self.p["head"]; w, h = im.size
        s = self.s * SS
        him = im.resize((max(1, int(w * s * self.head_scale)), max(1, int(h * s * self.head_scale))), Image.LANCZOS)
        ops["head"] = (him, (him.size[0] / 2, him.size[1] * 0.93), lean * 0.6 + P["head"] * KROT[v], (neck[0], neck[1] + 0.06 * self.L["torso"]))
        extra_back, extra_front, hem_op = [], [], None
        for i, at in enumerate(self.attach):
            im = at["ims"][v]; k = at["k"] * SS
            aim = im.resize((max(1, int(im.size[0] * k)), max(1, int(im.size[1] * k))), Image.LANCZOS)
            dx = at.get("dx", {}).get(v, 0.0) * u
            root = rot((dx * flip, at["y"] * self.L["torso"] * tsy), -lean)
            pv = at["pivot"][v] if isinstance(at["pivot"], dict) else at["pivot"]
            ops["attach%d" % i] = (aim, (aim.size[0] * pv[0], aim.size[1] * pv[1]), lean,
                                   (neck[0] + root[0], neck[1] + root[1]))
            (extra_front if v in at.get("front", ()) else extra_back).append("attach%d" % i)
        if self.hem:
            tor = self.p["torso"]; tw_, th_ = tor.size
            fr, flare, stretch = self.hem["from"], self.hem.get("flare", 1.5), self.hem.get("stretch", 1.0)
            sl = np.asarray(tor)[int(fr * th_):]
            hs = max(1, int(sl.shape[0] * stretch))
            hem = np.zeros((hs, int(tw_ * flare) + 2, 4), np.uint8)
            for r in range(hs):
                row = sl[min(sl.shape[0] - 1, int(r / stretch))]
                wf = 1 + (flare - 1) * (r / max(1, hs - 1)) ** 0.8
                nw = max(1, int(tw_ * wf))
                rr = np.asarray(Image.fromarray(row[None]).resize((nw, 1), Image.LANCZOS))[0]
                x0 = (hem.shape[1] - nw) // 2
                hem[r, x0:x0 + nw] = rr
            him_ = Image.fromarray(hem, "RGBA")
            k = self.s * SS
            him_ = him_.resize((max(1, int(him_.size[0] * k)), max(1, int(him_.size[1] * k * tsy))), Image.LANCZOS)
            hh_ = th_ * k * tsy
            top_ = (1 - self.k["torso"]) * 0.5 * hh_
            dist = (fr * hh_ - top_ * 0.4) / SS
            o = rot((0, dist), -lean)
            ops["hem"] = (him_, (him_.size[0] / 2, 0), lean, (neck[0] + o[0], neck[1] + o[1]))
        if self.extra_arm:
            xa = self.extra_arm
            L_ = "B" if self.lead == "A" else "A"; jx = -1 if L_ == "A" else 1
            sh = (neck[0] + flip * jx * sx * xa.get("x", 0.8), neck[1] + xa.get("y", 0.35) * self.L["torso"] * tsy)
            ua = xa.get("ua", 40) + (xa.get("strike", 50) * math.sin(math.pi * P.get("t", 0)) if P.get("anim") == "attack" else 0)
            fa = xa.get("fa", 40)
            sp = xa.get("splay", 35) * KFS[v] * (-jx) * flip

            def turned(start, end):
                d = rot((end[0] - start[0], end[1] - start[1]), sp)
                return (start[0] + d[0], start[1] + d[1])
            elbow, a1, s1 = self.bone(sh, ua, self.L["uarm"], 1); elbow = turned(sh, elbow); a1 -= sp
            wrist, a2, s2 = self.bone(elbow, ua + fa, self.L["farm"], 1); wrist = turned(elbow, wrist); a2 -= sp
            ops["xuarm"] = self.placed("uarm" + L_, sh, a1, self.L["uarm"], s1) + (sh,)
            ops["xfarm"] = self.placed("farm" + L_, elbow, a2, self.L["farm"], s2) + (elbow,)
            if xa.get("item") and "item" in self.p:
                ln = self.L["farm"] * self.item_len * 2.2
                end, a3, s3 = self.bone(wrist, ua + fa + 15, ln, 1); a3 -= sp
                im3, piv3, ang3 = self.placed("item", wrist, a3, ln, s3)
                if self.item_grip is not None:
                    gy = self.item_grip * im3.size[1]
                    piv3 = (piv3[0], im3.size[1] - gy if s3 < 0 else gy)
                ops["xitem"] = (im3, piv3, ang3, wrist)
        if side:
            order = ["uarmA", "farmA", "thighA", "shinA", "torso", "thighB", "shinB", "head", "uarmB", "farmB", "item"]
            if v == "NW":
                order = ["item", "uarmB", "farmB", "uarmA", "farmA", "thighA", "shinA", "thighB", "shinB", "torso", "head"]
        else:
            order = ["thighA", "thighB", "shinA", "shinB", "torso", "uarmA", "uarmB", "farmA", "farmB", "head", "item"]
            if v == "N":
                order = ["item", "farmA", "farmB", "thighA", "thighB", "shinA", "shinB", "torso", "head", "uarmA", "uarmB"]
        if "shield" in ops and self.shield_pose:
            fa = "farm" + ("A" if self.lead == "B" else "B")
            if self.shield_behind:
                order = ["shield"] + order
            else:
                order.insert(order.index(fa) + 1, "shield")
        elif "shield" in ops:
            fa = "farm" + ("A" if self.lead == "B" else "B")
            if v == "NW":
                order = ["shield"] + order
            elif v == "N":
                order.insert(order.index(fa), "shield")
            else:
                order.insert(order.index(fa) + 1, "shield")
        if "shield" in order and str(P.get("anim", "")).endswith("_shield") and v != "NW":
            # On guard the shield is held out across the front: it covers the tucked sword arm.
            order.remove("shield")
            order.insert(max(order.index("farmA"), order.index("farmB")) + 1, "shield")
        if "item" in ops and self.weapon_pose:
            order = [k for k in order if k != "item"]
            order = ["item"] + order if self.item_behind else order + ["item"]
        if "hem" in ops:
            last = max(order.index(k) for k in ("thighA", "thighB", "shinA", "shinB", "torso") if k in order)
            order.insert(last + 1, "hem")
        if extra_front:
            hi = order.index("head") if "head" in order else len(order)
            order[hi:hi] = extra_front
        order = extra_back + ["xitem", "xuarm", "xfarm"] + order
        return [ops[k] for k in order if k in ops], P


def paste_ops(fig, ops, ax, ay):
    for im, piv, ang, at in ops:
        # rotate around the pivot: pad the image so the pivot is its centre
        pw, ph = im.size
        cx, cy = piv
        R = int(math.hypot(max(cx, pw - cx), max(cy, ph - cy))) + 2
        pad = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
        pad.paste(im, (int(R - cx), int(R - cy)))
        pad = pad.rotate(ang, resample=Image.BICUBIC)
        fig.alpha_composite(pad, (int(ax + at[0] * SS - R), int(ay + at[1] * SS - R)))


def piece_op(src, pivot, elbow, wrist, q, flip):
    """A shield or weapon placed by hand relative to its forearm: a draw op (image, pivot, 0, where)."""
    fdx, fdy = wrist[0] - elbow[0], wrist[1] - elbow[1]
    flen = max(1e-6, math.hypot(fdx, fdy)); fa_ang = math.atan2(fdy, fdx)
    px, py = -fdy / flen, fdx / flen
    at = (elbow[0] + fdx * q["along"] + px * q["across"], elbow[1] + fdy * q["along"] + py * q["across"])
    img, piv = warp_quad(src, shield_quad(src.size[0], src.size[1], q["sx"], q["sy"], q["yaw"], q["pitch"], flip,
                                          fa_ang + q["rel"], pivot))
    if q["yaw"]:                                   # turned away from the light, its face shows darker
        arr = np.asarray(img).astype(np.float32)
        arr[..., :3] *= 0.7 + 0.3 * abs(math.cos(q["yaw"]))
        img = Image.fromarray(arr.astype(np.uint8), "RGBA")
    return (img, piv, 0.0, at)


def render(rig, P, frame_wh, anchor, brightness, mirrored=None):
    """One frame. `mirrored` (for NE/E/SE): {"shield": pose, "weapon": pose} - the body is the W-side view
    flipped, but a piece with a hand placement for this direction is drawn onto the flipped body from it (so
    the shield stays on the same arm); "hide" leaves it out; None keeps it in the flipped body."""
    fw, fh = frame_wh
    W4, H4 = fw * SS, fh * SS
    ax, ay = anchor[0] * SS, anchor[1] * SS
    fig = Image.new("RGBA", (W4, H4), (0, 0, 0, 0))
    fall_sign = 1
    if mirrored is None:
        ops, P = rig.frame(P)
        paste_ops(fig, ops, ax, ay)
    else:
        rig.hide_shield = mirrored.get("shield") is not None
        rig.hide_item = mirrored.get("weapon") is not None
        ops, P = rig.frame(P)
        rig.hide_shield = rig.hide_item = False
        body = Image.new("RGBA", (W4, H4), (0, 0, 0, 0))
        paste_ops(body, ops, (fw - anchor[0]) * SS, ay)
        body = body.transpose(Image.FLIP_LEFT_RIGHT)
        mir = lambda p: (-p[0], p[1])
        behind, front = [], []
        sp, wp = mirrored.get("shield"), mirrored.get("weapon")
        if isinstance(sp, dict) and rig.shield_info:
            q, near = blend_place(sp["rest"], sp["block"], rig.kb)
            op = piece_op(rig.src_part("shield_back" if near.get("behind") else "shield"), (0.5, 0.5), mir(rig.shield_info["elbow"]), mir(rig.shield_info["wrist"]),
                          q, bool(near.get("flip", False)))
            (behind if near.get("behind") else front).append(op)
        if isinstance(wp, dict) and rig.weapon_info:
            q, near = weapon_blend(wp, P)
            op = piece_op(rig.src_part("item"), (0.5, rig.item_grip or 0.0), mir(rig.weapon_info["elbow"]),
                          mir(rig.weapon_info["wrist"]), q, bool(near.get("flip", False)))
            (behind if near.get("behind") else front).append(op)
        paste_ops(fig, behind, ax, ay)
        fig.alpha_composite(body)
        paste_ops(fig, front, ax, ay)
        fall_sign = -1                             # the fall happens after the flip here, so it mirrors too
    if P["fall"] or P["squash"] != 1.0:
        # fall over backwards around the feet, then squash toward the floor (lying in iso)
        pad = fig.rotate(-P["fall"] * fall_sign, resample=Image.BICUBIC, center=(ax, ay),
                         translate=(-0.45 * rig.h * SS * math.sin(math.radians(P["fall"])) * fall_sign, 0))
        sq = pad.resize((W4, max(1, int(H4 * P["squash"]))), Image.LANCZOS)
        fig = Image.new("RGBA", (W4, H4), (0, 0, 0, 0))
        fig.alpha_composite(sq, (0, int(ay - ay * P["squash"])))
    a = np.asarray(fig).astype(np.float32) / 255
    al = a[..., 3]
    h, w = H4 // SS, W4 // SS
    m = al.reshape(h, SS, w, SS)
    cov = m.mean((1, 3))
    col = (a[..., :3] * al[..., None]).reshape(h, SS, w, SS, 3).sum((1, 3)) / np.maximum(m.sum((1, 3)), 1e-6)[..., None]
    col = grade(np.clip(col * brightness, 0, 1))
    solid = cov >= 0.5
    return Image.fromarray(np.dstack([(col * 255).astype(np.uint8), (solid * 255).astype(np.uint8)]), "RGBA")


def shield_back(im):
    """The shield's back face from its front art: the silhouette mirrored (seen from behind), plain dark plate
    with a lighter rim, two arm straps and a grip. Shown whenever the shield is on the far side of the body."""
    a = np.asarray(im.convert("RGBA")).astype(np.float32)
    al = a[..., 3] > 8
    if not al.any():
        return im
    rgb = a[..., :3]
    base = rgb[al].mean(0)
    grey = base.mean()
    plate = (0.55 * base + 0.45 * grey) * 0.8                      # duller and darker than the painted face
    lum = rgb.mean(-1, keepdims=True) / max(grey, 1.0)
    out = np.zeros_like(a)
    out[..., :3] = plate * (0.8 + 0.2 * np.clip(lum, 0.4, 1.6))      # a little of the metal's grain shows through
    h, w = al.shape
    t = max(2, int(round(min(h, w) * 0.05)))
    inner = ndi.binary_erosion(al, iterations=t)
    rim = al & ~inner
    out[rim, :3] = np.clip(plate * 1.45, 0, 255)
    ys, xs = np.nonzero(inner)
    if len(ys):
        y0, y1 = ys.min(), ys.max(); x0, x1 = xs.min(), xs.max()
        sh = max(2, int((y1 - y0) * 0.07))
        strap = np.array([62, 44, 30], np.float32)
        for fy in (0.36, 0.62):                                      # arm straps across the inside
            yc = int(y0 + (y1 - y0) * fy)
            band = np.zeros_like(al); band[yc - sh // 2: yc + sh // 2 + 1, x0:x1 + 1] = True
            out[band & inner, :3] = strap
        gy = int(y0 + (y1 - y0) * 0.49); gx = (x0 + x1) // 2; gw = max(2, int((x1 - x0) * 0.08))
        grip = np.zeros_like(al); grip[gy - sh: gy + sh + 1, gx - gw: gx + gw + 1] = True
        out[grip & inner, :3] = strap * 0.75
    out[..., 3] = a[..., 3]
    return Image.fromarray(out.astype(np.uint8), "RGBA").transpose(Image.FLIP_LEFT_RIGHT)


def swap_hands(rig, on):
    """NE/E/SE are the W-side views flipped, and a flip turns his right hand into his left. So those are drawn
    with the weapon and shield on the other arms before the flip: sword in the right hand, shield on the left."""
    if not hasattr(rig, "_lead"):
        rig._lead = rig.lead
    rig.lead = ({"A": "B", "B": "A"}[rig._lead]) if on else rig._lead


def mirror_place(q, elbow, wrist):
    """A placement relative to a forearm, as it is in the mirror image (relative to the mirrored forearm)."""
    dx, dy = wrist[0] - elbow[0], wrist[1] - elbow[1]
    n = max(1e-6, math.hypot(dx, dy))
    c = (elbow[0] + dx * q["along"] - dy / n * q["across"], elbow[1] + dy * q["along"] + dx / n * q["across"])
    rot = math.atan2(dy, dx) + q["rel"]
    e2, c2, rot2 = (-elbow[0], elbow[1]), (-c[0], c[1]), -rot
    d2 = (-dx, dy)
    off = (c2[0] - e2[0], c2[1] - e2[1])
    out = dict(q)
    out["along"] = (off[0] * d2[0] + off[1] * d2[1]) / (n * n)
    out["across"] = off[0] * (-d2[1] / n) + off[1] * (d2[0] / n)
    out["rel"] = rot2 - math.atan2(d2[1], d2[0])
    out["flip"] = not bool(q.get("flip", False))
    return out


def blend_place(a, b, k):
    """Between two hand placements: numbers blend (angles the short way), on/off choices switch halfway."""
    q = {key: a.get(key, 0.0) * (1 - k) + b.get(key, 0.0) * k for key in ("along", "across", "sx", "sy", "yaw", "pitch")}
    q["rel"] = a["rel"] + ((b["rel"] - a["rel"] + math.pi) % (2 * math.pi) - math.pi) * k
    return q, (a if k < 0.5 else b)


def weapon_blend(pose, P):
    """The weapon's placement this frame: rest, or through the swing rest -> windup -> strike -> rest
    (the attack curve's own phases)."""
    t = P.get("t", 0.0)
    if "cock" in P:     # a stance: held part way to the top of the wind-up
        q, src = blend_place(pose["rest"], pose["windup"], P["cock"])
        return q, src
    if "aim" in P:      # rifle: rest -> shouldered ("windup") as it comes up, -> recoil ("strike") with the kick
        q, src = blend_place(pose["rest"], pose["windup"], P["aim"])
        base = dict(src); base.update(q)
        return blend_place(base, pose["strike"], P.get("kick", 0.0))
    if P.get("anim") != "attack":
        return blend_place(pose["rest"], pose["rest"], 0.0)
    if t < 0.45:
        return blend_place(pose["rest"], pose["windup"], t / 0.45)
    if t < 0.65:
        return blend_place(pose["windup"], pose["strike"], (t - 0.45) / 0.2)
    return blend_place(pose["strike"], pose["rest"], (t - 0.65) / 0.35)


def shield_quad(w, h, sx, sy, yaw, pitch, flip, rot, pivot=(0.5, 0.5)):
    """Corners (TL, TR, BR, BL) of a w x h shield (or weapon) around its pivot (fractions of w, h): turned in depth (yaw about its long axis,
    pitch tipping its top toward you), seen in mild perspective, scaled, mirrored, then turned `rot` radians
    clockwise on screen. tests/shield_editor.gd draws it with the same sums."""
    D = 2.5 * max(w, h)
    out = []
    l, r, top, bot = -pivot[0] * w, (1 - pivot[0]) * w, -pivot[1] * h, (1 - pivot[1]) * h
    for u, t in ((l, top), (r, top), (r, bot), (l, bot)):
        x = u * math.cos(yaw); z = u * math.sin(yaw)
        y = t * math.cos(pitch); z -= t * math.sin(pitch)
        f = D / (D - z)
        x *= f * sx; y *= f * sy
        if flip:
            x = -x
        out.append((x * math.cos(rot) - y * math.sin(rot), x * math.sin(rot) + y * math.cos(rot)))
    return out


def warp_quad(src, quad):
    """src stretched onto quad (corners relative to the centre); returns the image and the centre within it."""
    xs = [p[0] for p in quad]; ys = [p[1] for p in quad]
    x0, y0 = math.floor(min(xs)), math.floor(min(ys))
    W, H = max(1, math.ceil(max(xs)) - x0), max(1, math.ceil(max(ys)) - y0)
    dst = [(p[0] - x0, p[1] - y0) for p in quad]
    sw, sh = src.size
    srcp = [(0, 0), (sw, 0), (sw, sh), (0, sh)]
    A, B = [], []
    for (x, y), (u, t) in zip(dst, srcp):        # output pixel -> source pixel (PIL's PERSPECTIVE)
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); B.append(u)
        A.append([0, 0, 0, x, y, 1, -t * x, -t * y]); B.append(t)
    c = np.linalg.solve(np.array(A, dtype=float), np.array(B, dtype=float))
    img = src.transform((W, H), Image.PERSPECTIVE, tuple(c), resample=Image.BICUBIC)
    return img, (-x0, -y0)


# The poses the gear editor shows: standing, the peak of a block, the top of the wind-up, the end of the strike.
EDITOR_POSES = {"rest": ("idle", 0, 8), "block": ("block", 1, 4), "windup": ("attack", 5, 12), "strike": ("attack", 7, 12)}
# A rifle has no swing: "windup" is shouldered and aimed, "strike" the recoil of the shot.
RIFLE_EDITOR_POSES = {"rest": ("idle", 0, 8), "block": ("block", 1, 4), "windup": ("attack", 4, 12), "strike": ("attack", 5, 12)}


def editor_poses(cfg):
    return RIFLE_EDITOR_POSES if cfg.get("style") == "rifle" else EDITOR_POSES
SHIELD_POSES = ("rest", "block")
WEAPON_POSES = ("rest", "windup", "strike")


def export_shield_editor(rigs, cfg, frame_wh, anchor, out, pose_path, weapon_path=None):
    """Writes what tests/shield_editor.tscn needs: per view and pose, the frame without shield or weapon, where
    each one's forearm runs (frame px), and their placements now (hand-placed where there is a pose file)."""
    os.makedirs(out, exist_ok=True)
    poses = json.load(open(pose_path)) if pose_path and os.path.exists(pose_path) else {}
    wposes = json.load(open(weapon_path)) if weapon_path and os.path.exists(weapon_path) else {}
    meta = {"name": cfg["name"], "frame": list(frame_wh), "anchor": anchor, "save_to": pose_path,
            "weapon_save_to": weapon_path, "item_grip": cfg.get("item_grip", 0.0), "views": {}}
    ax, ay = anchor
    pt = lambda p: [ax + p[0], ay + p[1]]
    keys = ("along", "across", "rel", "sx", "sy")
    figs = {}
    for v in VIEWS:
        rig = rigs[v]
        rig.shield_pose = poses.get(v); rig.weapon_pose = wposes.get(v)
        meta["views"][v] = {}
        for pose, (anim, f, n) in editor_poses(cfg).items():
            P = pose_curve(anim, f, n, cfg.get("style", "normal"))
            rig.hide_shield = rig.hide_item = True
            im = render(rig, P, frame_wh, anchor, cfg.get("brightness", 1.0))
            rig.hide_shield = rig.hide_item = False
            name = f"{v}_{pose}.png"
            im.save(os.path.join(out, name))
            e = {"body": name}
            si, wi = rig.shield_info, rig.weapon_info
            if si:
                e["shield_arm"] = [pt(si["elbow"]), pt(si["wrist"])]
                e["shield"] = {k: si[k] for k in keys}
                if rig.shield_pose and pose in SHIELD_POSES:
                    e["shield"] = dict(rig.shield_pose[pose])
            if wi:
                e["weapon_arm"] = [pt(wi["elbow"]), pt(wi["wrist"])]
                e["weapon"] = {k: wi[k] for k in keys}
                if rig.weapon_pose and pose in WEAPON_POSES:
                    e["weapon"] = dict(rig.weapon_pose[pose])
            meta["views"][v][pose] = e
            figs[(v, pose)] = (si, wi, e)
    # NE/E/SE: the W-side body flipped; each piece starts as the mirror image of its W-side placement.
    for d, v in MIRROR.items():
        rig = rigs[v]
        meta["views"][d] = {}
        for pose, (anim, f, n) in editor_poses(cfg).items():
            P = pose_curve(anim, f, n, cfg.get("style", "normal"))
            swap_hands(rig, True)
            im = render(rig, P, frame_wh, anchor, cfg.get("brightness", 1.0), mirrored={"shield": "hide", "weapon": "hide"})
            si, wi = rig.shield_info, rig.weapon_info
            swap_hands(rig, False)
            name = f"{d}_{pose}.png"
            im.save(os.path.join(out, name))
            ssi, swi, src = figs[(v, pose)]
            e = {"body": name}
            for part, info, sinfo, file_poses, allowed in (("shield", si, ssi, poses, SHIELD_POSES),
                                                           ("weapon", wi, swi, wposes, WEAPON_POSES)):
                if not info:
                    continue
                el, wr = info["elbow"], info["wrist"]
                e[part + "_arm"] = [pt((-el[0], el[1])), pt((-wr[0], wr[1]))]
                if d in file_poses and pose in allowed:
                    e[part] = dict(file_poses[d][pose])
                else:
                    # Start from the W-side placement, mirrored, on this view's arm for that piece (the other arm
                    # than in the W-side frame, which is the far one here: the shield starts behind him).
                    e[part] = mirror_place(src[part], sinfo["elbow"], sinfo["wrist"]) if sinfo else dict(src[part])
                    if part == "shield":
                        e[part]["behind"] = not bool(src[part].get("behind", False))
            meta["views"][d][pose] = e
    for part in ("shield", "item"):
        if part in rigs["S"].p:
            im = rigs["S"].p[part]; k = rigs["S"].s * SS
            im.resize((max(1, int(im.size[0] * k)), max(1, int(im.size[1] * k))), Image.LANCZOS).save(os.path.join(out, part + ".png"))
    meta["part_scale"] = 1.0 / SS                   # shield.png / item.png are drawn at 4x the frame's pixels
    json.dump(meta, open(os.path.join(out, "editor.json"), "w"), indent=1)
    print("wrote", out)


def export_walk_editor(rigs, cfg, frame_wh, anchor, out, walk_path, pose_path, weapon_path):
    """Writes what tests/walk_editor.tscn needs to draw the puppet live: every view's parts and skeleton numbers,
    the shield and weapon placements, and the walk keys (hand-posed if there is a walk file)."""
    os.makedirs(out, exist_ok=True)
    keys = json.load(open(walk_path)) if walk_path and os.path.exists(walk_path) else None
    if not keys:
        global WALK_KEYS
        saved, WALK_KEYS = WALK_KEYS, None
        keys = [{fld: pose_curve("walk", f, 8, cfg.get("style", "normal"))[fld] for fld in WALK_FIELDS} for f in range(4)]
        WALK_KEYS = saved
    load = lambda p: json.load(open(p)) if p and os.path.exists(p) else {}
    meta = {"name": cfg["name"], "frame": list(frame_wh), "anchor": anchor, "save_to": walk_path, "keys": keys,
            "KROT": KROT, "KFS": KFS, "SS": SS, "shield_rest_fa": SHIELD_REST_FA, "splay": SPLAY,
            "shield_pose": load(pose_path), "weapon_pose": load(weapon_path), "mirror": MIRROR, "views": {}}
    for v in VIEWS:
        rig = rigs[v]
        parts = {}
        for name, im in rig.p.items():
            fn = f"{v}_{name}.png"
            im.save(os.path.join(out, fn))
            parts[name] = fn
        meta["views"][v] = {"parts": parts, "s": rig.s, "u": rig.u, "L": rig.L, "hip_y": rig.hip_y, "neck": rig.neck,
            "sx": rig.sx, "hx": rig.hx, "shoulder_y": rig.shoulder_y, "hunch": rig.hunch, "k": rig.k, "widen": rig.widen,
            "lead": getattr(rig, "_lead", rig.lead), "anatomical": rig.anatomical, "item_grip": rig.item_grip or 0.0,
            "grip": rig.grip, "item_len": rig.item_len}
    json.dump(meta, open(os.path.join(out, "walk.json"), "w"), indent=1)
    print("wrote", out)


def split_mast(parts, m):
    """A torso piece drawn with something rising off the shoulders (a spine mast, a frame yoke): cut it at the
    shoulder line (the first row from the top at least m["at"] of the piece's widest row) and return the top part;
    the torso keeps the rest."""
    tor = parts["torso"]
    a = np.asarray(tor)[..., 3] > 16
    widths = a.sum(1)
    row = int(np.argmax(widths >= widths.max() * m.get("at", 0.6)))
    row = max(1, row - int(m.get("overlap", 0.02) * tor.size[1]))
    parts["torso"] = tor.crop((0, row, tor.size[0], tor.size[1]))
    top = tor.crop((0, 0, tor.size[0], row + int(0.04 * tor.size[1])))
    return top.crop(top.getbbox()) if top.getbbox() else None


def build_rigs(cfg, rel, want_item):
    """One rig per source view from a config's parts sheets (and its head sheet, item sheet and attachments)."""
    rigs = {}
    for v in VIEWS:
        parts = cut_parts(rel(cfg["views"][v]), want_item)
        if cfg.get("head_sheet"):                 # a separate sheet of 5 heads per row (S, SW, W, NW, N)
            nh = cut_row_item(rel(cfg["head_sheet"]), cfg.get("head_row", 0), VIEWS.index(v), 5)
            k = parts["head"].size[1] * cfg.get("head_scale", 1.0) / nh.size[1]   # match the body sheet's scale
            parts["head"] = nh.resize((max(1, int(nh.size[0] * k)), max(1, int(nh.size[1] * k))), Image.LANCZOS)
        if cfg.get("item_sheet"):                 # one item drawn alone, used in every view
            it = cut_row_item(rel(cfg["item_sheet"]), 0, 0, 1)
            k = parts["farmB"].size[1] * cfg.get("item_to_forearm", 0.6) / it.size[1]
            parts["item"] = it.resize((max(1, int(it.size[0] * k)), max(1, int(it.size[1] * k))), Image.LANCZOS)
        for name in cfg.get("mirror_parts", []):    # the sheet drew both arms as the same side: flip one
            parts[name] = parts[name].transpose(Image.FLIP_LEFT_RIGHT)
        if v in cfg.get("swap_arms", []):      # the sheet drew the arms on the wrong sides for this view
            parts["uarmA"], parts["uarmB"] = parts["uarmB"], parts["uarmA"]
            parts["farmA"], parts["farmB"] = parts["farmB"], parts["farmA"]
        mast = split_mast(parts, cfg["mast"]) if cfg.get("mast") else None
        rig = rigs[v] = Rig(parts, v, cfg.get("height", 46), cfg.get("item_len", 0.9), cfg.get("widen"), cfg.get("visible"))
        if mast is not None:                    # the piece rising above the shoulders, pinned behind the neck
            m = cfg["mast"]
            rig.attach.append({"ims": {v: mast}, "k": rig.s * (cfg.get("widen") or {}).get("torso", 1.0) * m.get("scale", 1.0),
                               "pivot": [0.5, 1.0], "y": m.get("y", 0.08), "front": m.get("front", ["N", "NW"])})
        sh = cfg.get("shoulder", {})
        rig.shoulder_y = sh.get("y", rig.shoulder_y); rig.sx *= sh.get("x", 1.0)
        rig.hunch = cfg.get("hunch", 1.0)
        rig.anatomical = cfg.get("anatomical", False); rig.item_grip = cfg.get("item_grip", rig.item_grip)
        rig.grip = cfg.get("grip", rig.grip)
        if v in cfg.get("lead_A", []):
            rig.lead = "A"
        rig.set_limb_scale(cfg.get("limb_scale"))
        rig.squash = cfg.get("limb_squash", 1.0)
        rig.hx *= cfg.get("stance", 1.0)
        rig.head_scale = cfg.get("head_scale_all", 1.0)
        rig.hem = cfg.get("hem")
        rig.extra_arm = cfg.get("extra_arm")
    for at in cfg.get("attach", []):              # one sheet: the piece in the 5 views S SW W NW N, one scale for all
        ims = dict(zip(VIEWS, cut_columns(rel(at["sheet"]), 5)))
        ref = ims[at.get("ref_view", "N")]
        for v in VIEWS:
            rigs[v].attach.append(dict(at, ims=ims, k=at["height"] * rigs[v].u / ref.size[1]))
    return rigs


def gear_pose(anim, f, n, cfg):
    """A body pose for the gear sheets: "shoot" is the rifle's shoulder-and-fire; "attack" is always a swing."""
    style = cfg.get("style", "normal")
    if anim == "shoot":
        return apply_pose(pose_curve("attack", f, n, "rifle"), "attack", f, n, cfg.get("pose"))
    if style == "rifle":
        style = "normal"
    return apply_pose(pose_curve(anim, f, n, style), anim, f, n, cfg.get("pose"))


GEAR_ONLY = next((a.split("=", 1)[1].split(",") for a in sys.argv if a.startswith("--gear=")), [])


def render_gear(cfg, rigs, rel, out, frame_wh, anchor, anims):
    """The hero as layers: <name>_<anim>.png is the body with empty hands, and gear_<family>_<anim>.png holds
    only the pixels that one family's held item changes (behind the body it's hidden, so only what shows). Drawn
    body first and the layers over it, the frame is the same as rendering the item into the body.
    Families and their hand placements: cfg "gear" (classes/gear.json).

    Armour (D1's light / medium / heavy looks): cfg "looks" {look: {"views": {S..N: parts sheet}, ...}} renders
    each body look the same way, as <name>_<look>_<anim>.png with its own gear layers (gear_<look>_<family>_...).
    Helmets: cfg "helmets" {helm: {"head_sheet": 5 heads S..N, "head_scale", "head_row"}} add a layer per look
    holding what the helmeted head changes, as gear family "helm_<helm>"."""
    fw, fh = frame_wh
    gpath = rel(cfg["gear"])
    gbase = os.path.dirname(gpath)
    gear = {k: v for k, v in json.load(open(gpath)).items() if not k.startswith("_")}
    sizes = json.load(open(os.path.join(gbase, "gear", "sizes.json")))
    for fam, g in gear.items():
        g["img"] = {v: Image.open(os.path.join(gbase, g["image"].format(view=g.get("views", {}).get(v, v)))).convert("RGBA")
                    for v in VIEWS}
        g["fig_h"] = sizes[fam]
        # "back": {direction: view} - drawn back art shown when the shield is on the far side of the body
        g["back_img"] = {d: Image.open(os.path.join(gbase, g["image"].format(view=bv))).convert("RGBA")
                         for d, bv in g.get("back", {}).items()}
        g["poses"] = json.load(open(os.path.join(gbase, g["pose"])))
    shield = next(k for k, g in gear.items() if g["kind"] == "shield")
    first_weapon = next(k for k, g in gear.items() if g["kind"] == "weapon")
    helm_src = {h: {v: cut_row_item(rel(hc["head_sheet"]), hc.get("head_row", 0), VIEWS.index(v), 5) for v in VIEWS}
                for h, hc in cfg.get("helmets", {}).items()}

    def sized(g, rig):
        """This view's gear image at this class sheet's scale, its figure height kept (the class it was cut from
        gets it back unchanged)."""
        im = g["img"][rig.v]
        k = g["fig_h"][rig.v] / rig.s / im.size[1]
        size = (max(1, round(im.size[0] * k)), max(1, round(im.size[1] * k)))
        return im if size == im.size else im.resize(size, Image.LANCZOS)

    def prepare(rigs):
        """Every body holds its arms as if armed: a weapon in the lead hand, a shield on the other forearm."""
        held = {}
        for v, rig in rigs.items():
            rig.p["shield"] = sized(gear[shield], rig)
            rig.shield_pose = gear[shield]["poses"].get(v)
            rig.__dict__.pop("_src", None)
            held[v] = {fam: sized(g, rig) for fam, g in gear.items() if g["kind"] in ("weapon", "shield")}
            for h, src in helm_src.items():          # the helmeted head at this look's head scale
                nh = src[v]
                k = rig.p["head"].size[1] * cfg["helmets"][h].get("head_scale", 1.0) / nh.size[1]
                held[v]["helm_" + h] = nh.resize((max(1, int(nh.size[0] * k)), max(1, int(nh.size[1] * k))), Image.LANCZOS)
        return held

    def frame(rigs, held, d, P, mode):
        v = MIRROR.get(d, d)
        rig = rigs[v]
        kind, fam = mode
        g = gear[fam if kind == "weapon" else first_weapon]
        rig.p["item"] = held[v][fam if kind == "weapon" else first_weapon]
        rig.item_grip = g["grip"]
        rig.weapon_pose = g["poses"].get(v)
        head, worn = rig.p["head"], rig.p["shield"]
        if kind == "helm":
            rig.p["head"] = held[v][fam]
        if kind == "shield":                       # this shield look on the arm
            rig.p["shield"] = held[v][fam]
            rig.shield_pose = gear[fam]["poses"].get(v)
            bk = gear[fam]["back_img"].get(d)
            if bk is not None:
                bv = gear[fam]["back"][d]
                k = gear[fam]["fig_h"][bv.replace("back_", "")] / rig.s / bk.size[1]
                rig.p["shield_back"] = bk.resize((max(1, round(bk.size[0] * k)), max(1, round(bk.size[1] * k))), Image.LANCZOS)
        rig.__dict__.pop("_src", None)
        swap_hands(rig, d in MIRROR)
        try:
            if d in MIRROR:
                mp = {"shield": gear[fam]["poses"].get(d, "hide") if kind == "shield" else "hide",
                      "weapon": g["poses"].get(d, "hide") if kind == "weapon" else "hide"}
                return render(rig, P, frame_wh, anchor, cfg.get("brightness", 1.0), mirrored=mp)
            rig.hide_item = kind != "weapon"
            rig.hide_shield = kind != "shield"
            return render(rig, P, frame_wh, anchor, cfg.get("brightness", 1.0))
        finally:
            rig.hide_item = rig.hide_shield = False
            rig.p["head"], rig.p["shield"] = head, worn
            rig.p.pop("shield_back", None)
            rig.shield_pose = gear[shield]["poses"].get(v)
            swap_hands(rig, False)

    def shows(fam, anim):
        """Whether family fam gets a layer in anim: a stance only shows what it's for (helmets always)."""
        st = stance_of(anim)
        if st and fam in gear:
            return ("shield" if gear[fam]["kind"] == "shield" else fam) in STANCES[st[1]]["families"]
        return anim not in gear.get(fam, {}).get("skip", [])

    if "--stance-editor" in sys.argv:
        # What tests/stance_editor.tscn draws live: the walk editor's data plus every held family's image,
        # grip and hand placements, the shield, the walk keys and where stances.json is.
        dst = rel(sys.argv[sys.argv.index("--stance-editor") + 1])
        os.makedirs(dst, exist_ok=True)
        held = prepare(rigs)
        wp = rel(cfg["walk_keys"]) if cfg.get("walk_keys") else None
        keys = json.load(open(wp)) if wp and os.path.exists(wp) else None
        if not keys:
            saved = globals()["WALK_KEYS"]; globals()["WALK_KEYS"] = None
            keys = [{fld: pose_curve("walk", f, 8, "normal")[fld] for fld in WALK_FIELDS} for f in range(4)]
            globals()["WALK_KEYS"] = saved
        weapons = [k for k, g in gear.items() if g["kind"] == "weapon"]
        meta = {"name": cfg["name"], "frame": [fw, fh], "anchor": anchor, "keys": keys, "KROT": KROT, "KFS": KFS, "SS": SS,
                "shield_rest_fa": SHIELD_REST_FA, "splay": SPLAY, "mirror": MIRROR, "views": {},
                "shield_pose": gear[shield]["poses"], "weapon_pose": gear[first_weapon]["poses"],
                "families": {k: {"grip": gear[k]["grip"], "pose": gear[k]["poses"]} for k in weapons},
                "stance_families": STANCE_FAMILIES, "stance_defaults": STANCE_DEFAULTS,
                "stances_path": os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "classes", "stances.json"))}
        for v in VIEWS:
            rig = rigs[v]
            parts = {}
            for name in ("head", "torso", "uarmA", "farmA", "uarmB", "farmB", "thighA", "shinA", "thighB", "shinB", "shield"):
                fn = f"{v}_{name}.png"
                rig.p[name].save(os.path.join(dst, fn)); parts[name] = fn
            for k in weapons:
                fn = f"{v}_item_{k}.png"
                held[v][k].save(os.path.join(dst, fn)); parts["item_" + k] = fn
            meta["views"][v] = {"parts": parts, "s": rig.s, "u": rig.u, "L": rig.L, "hip_y": rig.hip_y, "neck": rig.neck,
                "sx": rig.sx, "hx": rig.hx, "shoulder_y": rig.shoulder_y, "hunch": rig.hunch, "k": rig.k, "widen": rig.widen,
                "lead": getattr(rig, "_lead", rig.lead), "anatomical": rig.anatomical, "item_grip": gear[first_weapon]["grip"],
                "grip": rig.grip, "item_len": rig.item_len}
        json.dump(meta, open(os.path.join(dst, "stance.json"), "w"), indent=1)
        print("wrote", dst)
        return

    def as_game(rigs, held, d, P, fams):
        """The frame as the game draws it: the body, then each family's layer (only the pixels it changes)."""
        body = frame(rigs, held, d, P, ("body", None))
        bb = np.asarray(body)
        out = body.copy()
        for fam in fams:
            a = np.asarray(frame(rigs, held, d, P, (gear[fam]["kind"], fam)))
            lay = np.zeros_like(a)
            diff = (a != bb).any(-1)
            lay[diff] = a[diff]
            out.alpha_composite(Image.fromarray(lay, "RGBA"))
        return out

    if "--stance-anim" in sys.argv:
        # Every frame of each stance for an animated review: per direction a block of rows (one per stance),
        # columns = the ready loop then the advance loop, at frame size (no scaling).
        show = {"shield": ["shield", "blade"], "onehand": ["blade"], "twohand": ["cutter"], "firearm": ["firearm"],
                "staff": ["psi_staff"]}
        show["shield"][0] = next((x.split("=", 1)[1] for x in sys.argv if x.startswith("--shield=")), "shield")
        dirs = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--dirs=")), "SW,W").split(",")
        frames = [("ready_%s", f, STANCE_FRAMES["ready"]) for f in range(STANCE_FRAMES["ready"])] + \
                 [("advance_%s", f, STANCE_FRAMES["advance"]) for f in range(STANCE_FRAMES["advance"])]
        look = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--look=")), "")
        prig = rigs
        if look:
            sub = dict(cfg); sub.update(cfg["looks"][look]); prig = build_rigs(sub, rel, cfg["looks"][look].get("item", False))
        held = prepare(prig)
        sheet = Image.new("RGBA", (fw * len(frames), fh * len(STANCES) * len(dirs)), (0, 0, 0, 0))
        for di, d in enumerate(dirs):
            for si, s in enumerate(STANCES):
                for fi, (a, f, n) in enumerate(frames):
                    P = gear_pose(a % s, f, n, cfg)
                    fr = as_game(prig, held, d, P, show[s])
                    sheet.alpha_composite(fr, (fi * fw, (di * len(STANCES) + si) * fh))
        p = sys.argv[sys.argv.index("--stance-anim") + 1]
        sheet.save(p)
        print("wrote", p)
        return

    if "--stance-preview" in sys.argv:
        # One review sheet: every stance standing and mid-stride in six directions, with its typical gear.
        show = {"shield": ["shield", "blade"], "onehand": ["blade"], "twohand": ["cutter"], "firearm": ["firearm"],
                "staff": ["psi_staff"]}
        show["shield"][0] = next((x.split("=", 1)[1] for x in sys.argv if x.startswith("--shield=")), "shield")
        dirs = ["S", "SW", "W", "NW", "N", "E"]
        frames = [("idle", 0, 8)] + [("ready_%s", 0, 8), ("advance_%s", 1, 8), ("advance_%s", 3, 8),
                                     ("advance_%s", 5, 8), ("advance_%s", 7, 8)]
        look = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--look=")), "")
        prig = rigs
        if look:
            sub = dict(cfg); sub.update(cfg["looks"][look]); prig = build_rigs(sub, rel, cfg["looks"][look].get("item", False))
        held = prepare(prig)
        sc = 2
        sheet = Image.new("RGBA", (fw * sc * len(frames) * len(dirs) // 2, fh * sc * len(STANCES) * 2), (24, 22, 26, 255))
        for si, s in enumerate(STANCES):
            for di, d in enumerate(dirs):
                for fi, (a, f, n) in enumerate(frames):
                    anim = a % s if "%" in a else a
                    P = gear_pose(anim, f, n, cfg)
                    fr = as_game(prig, held, d, P, show[s])
                    fr = fr.resize((fw * sc, fh * sc), Image.NEAREST)
                    col = (di % 3) * len(frames) + fi
                    row = si * 2 + di // 3
                    sheet.alpha_composite(fr, (col * fw * sc, row * fh * sc))
        p = sys.argv[sys.argv.index("--stance-preview") + 1]
        sheet.save(p)
        print("wrote", p)
        return

    def render_look(rigs, prefix, meta):
        held = prepare(rigs)
        modes = {fam: (g["kind"], fam) for fam, g in gear.items()}
        modes.update({"helm_" + h: ("helm", "helm_" + h) for h in helm_src})
        for anim, n in anims.items():
            body = Image.new("RGBA", (fw * n, fh * 8), (0, 0, 0, 0))
            layers = {fam: Image.new("RGBA", (fw * n, fh * 8), (0, 0, 0, 0)) for fam in modes
                      if shows(fam, anim) and (not GEAR_ONLY or fam in GEAR_ONLY)}
            for r, d in enumerate(DIRS):
                for f in range(n):
                    P = gear_pose(anim, f, n, cfg)
                    b = frame(rigs, held, d, P, ("body", None))
                    body.alpha_composite(b, (f * fw, r * fh))
                    bb = np.asarray(b)
                    for fam, sheet in layers.items():
                        a = np.asarray(frame(rigs, held, d, P, modes[fam]))
                        diff = (a != bb).any(-1)
                        lay = np.zeros_like(a)
                        lay[diff] = a[diff]
                        sheet.alpha_composite(Image.fromarray(lay, "RGBA"), (f * fw, r * fh))
            p = os.path.join(out, f"{cfg['name']}{prefix}_{anim}.png")
            if not GEAR_ONLY:                      # --gear=: only those families' layers; the body is unchanged
                body.save(p)
            meta["anims"][anim] = {"file": os.path.basename(p), "frames": n}
            for fam, sheet in layers.items():
                gp = os.path.join(out, f"gear{prefix}_{fam}_{anim}.png")
                sheet.save(gp)
                meta["gear"].setdefault(fam, {})[anim] = os.path.basename(gp)
            print(cfg["name"], prefix or "base", anim, "done")

    meta = {"name": cfg["name"], "frame": [fw, fh], "anchor": anchor, "dirs": DIRS, "anims": {}, "gear": {}}
    render_look(rigs, "", meta)
    only = [a.split("=", 1)[1] for a in sys.argv if a.startswith("--look=")]
    old = {}
    meta_path = os.path.join(out, cfg["name"] + ".json")
    if os.path.exists(meta_path):
        old = json.load(open(meta_path)).get("looks", {})
    for look, lc in cfg.get("looks", {}).items():
        if only and look not in only:
            if look in old:
                meta.setdefault("looks", {})[look] = old[look]
            continue
        sub = dict(cfg)
        sub.update(lc)
        try:
            lrigs = build_rigs(sub, rel, lc.get("item", False))
        except FileNotFoundError as e:             # its sheets are being redrawn: keep what was rendered before
            print("skip", look, e)
            if look in old:
                meta.setdefault("looks", {})[look] = old[look]
            continue
        lmeta = {"anims": {}, "gear": {}}
        render_look(lrigs, "_" + look, lmeta)
        meta.setdefault("looks", {})[look] = lmeta
    if GEAR_ONLY and os.path.exists(meta_path):  # merge the re-rendered layers into the existing metadata
        full = json.load(open(meta_path))
        full["gear"].update({f: m for f, m in meta["gear"].items() if f in GEAR_ONLY})
        for look, lm in meta.get("looks", {}).items():
            if look in full.get("looks", {}):
                full["looks"][look]["gear"].update({f: m for f, m in lm["gear"].items() if f in GEAR_ONLY})
        meta = full
    json.dump(meta, open(meta_path, "w"), indent=1)
    print("wrote", out)


def main():
    cfg = json.load(open(sys.argv[1]))
    base = os.path.dirname(os.path.abspath(sys.argv[1]))
    rel = lambda p: p if os.path.isabs(p) else os.path.normpath(os.path.join(base, p))
    out = rel(cfg["out"]); os.makedirs(out, exist_ok=True)
    fw, fh = cfg.get("frame", [64, 80]); anchor = cfg.get("anchor", [32, 72])
    anims = cfg.get("anims", {"idle": 6, "walk": 8, "attack": 10, "hit": 4, "death": 12})
    want_item = cfg.get("item", False)
    rigs = build_rigs(cfg, rel, want_item)
    pose_path = rel(cfg["shield_pose"]) if cfg.get("shield_pose") else None
    weapon_path = rel(cfg["weapon_pose"]) if cfg.get("weapon_pose") else None
    walk_path = rel(cfg["walk_keys"]) if cfg.get("walk_keys") else None
    global WALK_KEYS
    if walk_path and os.path.exists(walk_path):
        WALK_KEYS = json.load(open(walk_path))
    if "--walk-editor" in sys.argv:
        export_walk_editor(rigs, cfg, (fw, fh), anchor, rel(sys.argv[sys.argv.index("--walk-editor") + 1]), walk_path, pose_path, weapon_path)
        return
    if "--shield-editor" in sys.argv:
        export_shield_editor(rigs, cfg, (fw, fh), anchor, rel(sys.argv[sys.argv.index("--shield-editor") + 1]), pose_path, weapon_path)
        return
    hand_poses = {}                                # NE/E/SE: {"shield": pose, "weapon": pose} placed by hand
    for path, attr, part in ((pose_path, "shield_pose", "shield"), (weapon_path, "weapon_pose", "weapon")):
        if path and os.path.exists(path):
            poses = json.load(open(path))
            for v in VIEWS:
                if v in poses:
                    setattr(rigs[v], attr, poses[v])
            for d in MIRROR:
                if d in poses:
                    hand_poses.setdefault(d, {})[part] = poses[d]
    if cfg.get("gear"):
        render_gear(cfg, rigs, rel, out, (fw, fh), anchor, anims)
        return
    meta = {"name": cfg["name"], "frame": [fw, fh], "anchor": anchor, "dirs": DIRS, "anims": {}}
    for anim, n in anims.items():
        sheet = Image.new("RGBA", (fw * n, fh * 8), (0, 0, 0, 0))
        for r, d in enumerate(DIRS):
            v = MIRROR.get(d, d)
            for f in range(n):
                P = apply_pose(pose_curve(anim, f, n, cfg.get("style", "normal")), anim, f, n, cfg.get("pose"))
                mp = hand_poses.get(d)
                swap_hands(rigs[v], d in MIRROR)
                if d in MIRROR and mp:
                    fr = render(rigs[v], P, (fw, fh), anchor, cfg.get("brightness", 1.0), mirrored=mp)
                else:
                    fr = render(rigs[v], P, (fw, fh), (fw - anchor[0], anchor[1]) if d in MIRROR else anchor, cfg.get("brightness", 1.0))
                    if d in MIRROR:
                        fr = fr.transpose(Image.FLIP_LEFT_RIGHT)
                swap_hands(rigs[v], False)
                sheet.alpha_composite(fr, (f * fw, r * fh))
        p = os.path.join(out, f"{cfg['name']}_{anim}.png")
        sheet.save(p)
        meta["anims"][anim] = {"file": os.path.basename(p), "frames": n}
    json.dump(meta, open(os.path.join(out, cfg["name"] + ".json"), "w"), indent=1)
    print("wrote", out)


if __name__ == "__main__":
    main()
