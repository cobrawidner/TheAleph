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
         "item_len": 0.9, "brightness": 1.0}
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


# ------------------------------------------------------------- skeleton ----
def pose_curve(anim, f, n, style):
    """Joint angles in degrees (positive = forward swing) and body offsets for frame f of n."""
    p = 2 * math.pi * f / n
    t = f / max(1, n - 1)
    P = dict(thrown=0, aim=0, thA=0, shA=0, thB=0, shB=0, uaA=0, faA=8, uaB=0, faB=8, lean=0, dx=0, dy=0, head=0, fall=0, squash=1.0, item=0)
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
        P["item"] = 0; P["aim"] = up
    elif anim == "attack":
        if t < 0.45:
            k = t / 0.45
            P["uaB"] = P["uaB"] + (150 - P["uaB"]) * k; P["faB"] = 30 * k + 8; P["lean"] -= 6 * k
            P["uaA"] += 20 * k
        elif t < 0.65:
            k = (t - 0.45) / 0.2
            P["uaB"] = 150 - 170 * k; P["faB"] = 30 - 25 * k; P["lean"] += 16 * k - 6; P["dx"] = -2 * k
        else:
            k = (t - 0.65) / 0.35
            P["uaB"] = -20 + (20 + P["uaB"]) * k; P["lean"] += 10 * (1 - k); P["dx"] = -2 * (1 - k)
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
        self.widen = widen or {}                   # thicken limbs so they survive 1x ({"arm": 1.4, "leg": 1.15})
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
        ww, hh = max(1, int(w * s * self.widen.get(kind, 1.0))), max(1, int(h * s * max(0.3, abs(scale_y))))
        im = im.resize((ww, hh), Image.LANCZOS)
        top = (1 - self.k.get(name.rstrip("AB"), 0.9)) * 0.5 * hh   # the joint cap overlaps the parent
        if scale_y < 0:
            im = im.transpose(Image.FLIP_TOP_BOTTOM)
            return im, (ww / 2, hh - top), a
        return im, (ww / 2, top), a

    def frame(self, P):
        """List of draw ops (image, pivot-in-image, pivot-in-figure, angle) in back-to-front order."""
        u = self.u; v = self.v
        if self.lead == "A":                       # the held item and the attack belong to the A arm in this view
            P = dict(P)
            P["uaA"], P["uaB"], P["faA"], P["faB"] = P["uaB"], P["uaA"], P["faB"], P["faA"]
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
                ia = P[upk] + P[lok] + (25 if P["item"] else 0)
                end, a3, s3 = self.bone(wrist, ia, self.L["farm"] * self.item_len * 2.2, 1)
                im3, piv3, ang3 = self.placed("item", wrist, a3, self.L["farm"] * self.item_len * 2.2, s3)
                if self.item_grip is not None:
                    gy = self.item_grip * im3.size[1]
                    piv3 = (piv3[0], im3.size[1] - gy if s3 < 0 else gy)
                ops["item"] = (im3, piv3, ang3, wrist)
            if limb != self.lead and "shield" in self.p:     # strapped to the forearm, stays upright
                mid = ((elbow[0] + wrist[0]) / 2, (elbow[1] + wrist[1]) / 2)
                sim = self.p["shield"]; ss = self.s * SS
                sim = sim.resize((max(1, int(sim.size[0] * ss)), max(1, int(sim.size[1] * ss))), Image.LANCZOS)
                ops["shield"] = (sim, (sim.size[0] / 2, sim.size[1] / 2), 0.0, mid)
        # torso: top pinned at the neck, length to the hips
        tim, tpiv, _ = self.placed("torso", neck, lean, 0, tsy)
        ops["torso"] = (tim, (tpiv[0], tpiv[1] * 0.4), lean, neck)
        im = self.p["head"]; w, h = im.size
        s = self.s * SS
        him = im.resize((max(1, int(w * s)), max(1, int(h * s))), Image.LANCZOS)
        ops["head"] = (him, (him.size[0] / 2, him.size[1] * 0.93), lean * 0.6 + P["head"] * KROT[v], (neck[0], neck[1] + 0.06 * self.L["torso"]))
        if side:
            order = ["uarmA", "farmA", "thighA", "shinA", "torso", "thighB", "shinB", "head", "uarmB", "farmB", "item"]
            if v == "NW":
                order = ["item", "uarmB", "farmB", "uarmA", "farmA", "thighA", "shinA", "thighB", "shinB", "torso", "head"]
        else:
            order = ["thighA", "thighB", "shinA", "shinB", "torso", "uarmA", "uarmB", "farmA", "farmB", "head", "item"]
            if v == "N":
                order = ["item", "farmA", "farmB", "thighA", "thighB", "shinA", "shinB", "torso", "head", "uarmA", "uarmB"]
        if "shield" in ops:
            fa = "farm" + ("A" if self.lead == "B" else "B")
            if v == "NW":
                order = ["shield"] + order
            elif v == "N":
                order.insert(order.index(fa), "shield")
            else:
                order.insert(order.index(fa) + 1, "shield")
        return [ops[k] for k in order if k in ops], P


def render(rig, P, frame_wh, anchor, brightness):
    fw, fh = frame_wh
    W4, H4 = fw * SS, fh * SS
    canvas = Image.new("RGBA", (W4, H4), (0, 0, 0, 0))
    ops, P = rig.frame(P)
    ax, ay = anchor[0] * SS, anchor[1] * SS
    fig = Image.new("RGBA", (W4, H4), (0, 0, 0, 0))
    for im, piv, ang, at in ops:
        # rotate around the pivot: pad the image so the pivot is its centre
        pw, ph = im.size
        cx, cy = piv
        R = int(math.hypot(max(cx, pw - cx), max(cy, ph - cy))) + 2
        pad = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
        pad.paste(im, (int(R - cx), int(R - cy)))
        pad = pad.rotate(ang, resample=Image.BICUBIC)
        fig.alpha_composite(pad, (int(ax + at[0] * SS - R), int(ay + at[1] * SS - R)))
    if P["fall"] or P["squash"] != 1.0:
        # fall over backwards around the feet, then squash toward the floor (lying in iso)
        pad = fig.rotate(-P["fall"], resample=Image.BICUBIC, center=(ax, ay),
                         translate=(-0.45 * rig.h * SS * math.sin(math.radians(P["fall"])), 0))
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


def main():
    cfg = json.load(open(sys.argv[1]))
    base = os.path.dirname(os.path.abspath(sys.argv[1]))
    rel = lambda p: p if os.path.isabs(p) else os.path.normpath(os.path.join(base, p))
    out = rel(cfg["out"]); os.makedirs(out, exist_ok=True)
    fw, fh = cfg.get("frame", [64, 80]); anchor = cfg.get("anchor", [32, 72])
    anims = cfg.get("anims", {"idle": 6, "walk": 8, "attack": 10, "hit": 4, "death": 12})
    want_item = cfg.get("item", False)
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
        if v in cfg.get("swap_arms", []):      # the sheet drew the arms on the wrong sides for this view
            parts["uarmA"], parts["uarmB"] = parts["uarmB"], parts["uarmA"]
            parts["farmA"], parts["farmB"] = parts["farmB"], parts["farmA"]
        rig = rigs[v] = Rig(parts, v, cfg.get("height", 46), cfg.get("item_len", 0.9), cfg.get("widen"), cfg.get("visible"))
        sh = cfg.get("shoulder", {})
        rig.shoulder_y = sh.get("y", rig.shoulder_y); rig.sx *= sh.get("x", 1.0)
        rig.hunch = cfg.get("hunch", 1.0)
        rig.anatomical = cfg.get("anatomical", False); rig.item_grip = cfg.get("item_grip", rig.item_grip)
        if v in cfg.get("lead_A", []):
            rig.lead = "A"
    meta = {"name": cfg["name"], "frame": [fw, fh], "anchor": anchor, "dirs": DIRS, "anims": {}}
    for anim, n in anims.items():
        sheet = Image.new("RGBA", (fw * n, fh * 8), (0, 0, 0, 0))
        for r, d in enumerate(DIRS):
            v = MIRROR.get(d, d)
            for f in range(n):
                P = pose_curve(anim, f, n, cfg.get("style", "normal"))
                fr = render(rigs[v], P, (fw, fh), (fw - anchor[0], anchor[1]) if d in MIRROR else anchor, cfg.get("brightness", 1.0))
                if d in MIRROR:
                    fr = fr.transpose(Image.FLIP_LEFT_RIGHT)
                sheet.alpha_composite(fr, (f * fw, r * fh))
        p = os.path.join(out, f"{cfg['name']}_{anim}.png")
        sheet.save(p)
        meta["anims"][anim] = {"file": os.path.basename(p), "frames": n}
    json.dump(meta, open(os.path.join(out, cfg["name"] + ".json"), "w"), indent=1)
    print("wrote", out)


if __name__ == "__main__":
    main()
