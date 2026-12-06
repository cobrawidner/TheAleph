"""S2 silhouette gate (d1_art_research.md): can each monster family be told apart by outline alone
at the edge of the hero's light?

For every tier: each monster that can appear there (min..max dlvl, placed_dlvl, or its quest level),
grouped by family, plus the hero (marine) for reference. Per monster: S, W and N idle (frame 0) and
the SW attack strike frame (SW: a S-facing strike comes at the viewer and barely changes the outline) (attack_action_tick / attack_ticks of the way through), at shade 15, 6 and 3
over black. The frames are the C1 actor-quantized game copies (art/game/actors, written by
tools/copy_art.py); a source newer than its game copy is quantized here into out/silhouette_cache.

Light model, as world/dungeon/room.gd + actor.gd draw it: modulate = lamp_tint * shade/15 *
art_light_gain (combat.json, 1.12); sprites are scaled by sprite_scale = body_scale / root body_scale.

Visible at shade 3: lit Rec.601 luma >= 6/255. Below that a pixel is indistinguishable from the black
floor on a normal monitor (and the unlit floor around a monster at shade 3 is itself ~10-14/255, so
this is generous). The script prints, per tier, the family pairs whose shade-3 visible masks overlap
most (IoU aligned on the floor anchor, mean of the 4 poses, best-matching members): the candidates for
"can't be told apart". The verdicts in the art log are made by eye from the sheets.

  python tools/silhouette_check.py [--tiers workings ...] [--iou 0.70]
writes out/silhouette_<tier>.png
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
CONCEPTS = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(CONCEPTS))
GAME_ACTORS = os.path.join(ROOT, "art", "game", "actors")
OUT = os.path.join(CONCEPTS, "out")
CACHE = os.path.join(OUT, "silhouette_cache")
sys.path.insert(0, HERE)

SHADES = (15, 6, 3)
POSES = (("idle", "S"), ("idle", "W"), ("idle", "N"), ("attack", "SW"))
VIS = 6.0 / 255
DIR_ROW = {d: i for i, d in enumerate(["S", "SW", "W", "NW", "N", "NE", "E", "SE"])}
HERO = "marine"
# uniques with no dlvl in monsters.json and no quest of their own name (quests.json levels / D1 depth)
EXTRA_LEVEL = {"scuttler_chief": 4, "sigma": 6, "choirmaster": 11, "varga": 15,
               "sister_open_eye": 15, "sister_shut_eye": 15, "avatar": 16}


def load_json(p):
    return json.load(open(p, encoding="utf-8"))


def monster_levels(m, quests):
    if m.get("placed_dlvl"):
        return {int(m["placed_dlvl"])}
    if m.get("min_dlvl"):
        return set(range(int(m["min_dlvl"]), int(m["max_dlvl"]) + 1))
    return set()


def sheet_path(actor, fname):
    src = os.path.join(CONCEPTS, "actors", actor, fname)
    dst = os.path.join(GAME_ACTORS, actor, fname)
    if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
        return dst
    import ramp_palette_v2 as v2
    c = os.path.join(CACHE, actor, fname)
    if not (os.path.exists(c) and os.path.getmtime(c) >= os.path.getmtime(src)):
        v2.quantize(src, c, v2.load_actor_palette(), "bayer")
    return c


_sheets = {}


def frame(actor, meta, anim, d, fi):
    a = meta["anims"].get(anim) or meta["anims"]["idle"]
    key = (actor, a["file"])
    if key not in _sheets:
        _sheets[key] = np.asarray(Image.open(sheet_path(actor, a["file"])).convert("RGBA"), np.float32) / 255
    fw, fh = meta["frame"]
    r = DIR_ROW[d] if len(meta["dirs"]) > 1 else 0
    fi = min(fi, a["frames"] - 1)
    return _sheets[key][r * fh:(r + 1) * fh, fi * fw:(fi + 1) * fw]


def attack_frame(meta, mon):
    a = meta["anims"].get("attack")
    if not a:
        return 0
    t, at = mon.get("attack_ticks"), mon.get("attack_action_tick")
    if t and at:
        return int(round(at / t * (a["frames"] - 1)))
    return a["frames"] // 2


def scaled(fr, anchor, s):
    if abs(s - 1) < 0.01:
        return fr, anchor
    h, w = fr.shape[:2]
    im = Image.fromarray((fr * 255 + 0.5).astype(np.uint8), "RGBA")
    nw, nh = max(1, round(w * s)), max(1, round(h * s))
    im = im.resize((nw, nh), Image.NEAREST)
    return np.asarray(im, np.float32) / 255, (round(anchor[0] * s), round(anchor[1] * s))


def lit(fr, tint, shade, gain):
    rgb = fr[..., :3] * np.array(tint, np.float32) * (shade / 15.0) * gain
    a = fr[..., 3:4] > 0.5
    return np.clip(rgb, 0, 1) * a, a[..., 0]


def hexrgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tiers", nargs="*")
    ap.add_argument("--iou", type=float, default=0.70)
    ap.add_argument("--families", action="store_true",
                    help="also write out/silhouette_<tier>_families.png: the lowest member of each family, 3x")
    a = ap.parse_args()
    mons = {k: v for k, v in load_json(os.path.join(ROOT, "data", "monsters.json")).items() if not k.startswith("_")}
    quests = load_json(os.path.join(ROOT, "data", "quests.json"))["quests"]
    tiers = load_json(os.path.join(ROOT, "data", "levels.json"))["tiers"]
    gain = float(load_json(os.path.join(ROOT, "data", "combat.json")).get("art_light_gain", 1.12))
    metas = {}
    for k in list(mons) + [HERO]:
        p = os.path.join(CONCEPTS, "actors", k, k + ".json")
        sid = k
        if not os.path.exists(p) and k in mons and mons[k].get("base"):
            sid = mons[k]["base"]; p = os.path.join(CONCEPTS, "actors", sid, sid + ".json")
        if os.path.exists(p):
            metas[k] = (sid, load_json(p))

    def sprite_scale(k):
        if k not in mons:
            return 1.0
        sid, meta = metas[k]
        root = sid
        for _ in range(4):
            par = metas.get(root, (None, {}))[1].get("recolour_of") if root in metas else None
            if not par or par not in metas:
                break
            root = par
        rs = float(mons.get(root, {}).get("body_scale", 1.0))
        return float(mons[k].get("body_scale", 1.0)) / max(rs, 0.1)

    os.makedirs(OUT, exist_ok=True)
    for tname, t in tiers.items():
        if a.tiers and tname not in a.tiers:
            continue
        dl = set(t["dlvls"])
        tint = hexrgb(t.get("lamp_tint", "#ffdba8"))
        members = []
        for k, m in mons.items():
            lv = monster_levels(m, quests) or ({int(quests[k]["level"])} if k in quests else set()) \
                or ({EXTRA_LEVEL[k]} if k in EXTRA_LEVEL else set())
            if lv & dl and k in metas:
                members.append(k)
        fams = {}
        for k in members:
            fams.setdefault(mons[k]["family"], []).append(k)
        order = sorted(fams, key=lambda f: (f == "bosses", f))
        rows = [(f, k) for f in order for k in sorted(fams[f], key=lambda k: mons[k]["level"])]
        rows.append(("hero (reference)", HERO))
        # poses, scaled; a common cell from the largest frame about the anchor
        poses = {}
        up = left = right = down = 0
        for _, k in rows:
            sid, meta = metas[k]
            mon = mons.get(k, {"attack_ticks": 12, "attack_action_tick": 7})
            s = sprite_scale(k)
            ps = []
            for anim, d in POSES:
                fi = attack_frame(meta, mon) if anim == "attack" else 0
                fr, anc = scaled(frame(sid, meta, anim, d, fi), meta["anchor"], s)
                al = fr[..., 3] > 0.5
                ys, xs = np.nonzero(al)
                if len(xs):
                    fr = fr[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
                    anc = (anc[0] - xs.min(), anc[1] - ys.min())
                ps.append((fr, anc))
                up = max(up, anc[1] + 2); down = max(down, fr.shape[0] - anc[1] + 2)
                left = max(left, anc[0] + 2); right = max(right, fr.shape[1] - anc[0] + 2)
            poses[k] = ps
        CW, CH = left + right, up + down
        LABEL = 150
        W = LABEL + len(SHADES) * (len(POSES) * CW + 12)
        H = 18 + len(rows) * (CH + 2)
        sheet = Image.new("RGB", (W, H), (0, 0, 0))
        dr = ImageDraw.Draw(sheet)
        for si, sh in enumerate(SHADES):
            dr.text((LABEL + si * (len(POSES) * CW + 12) + 4, 3), f"shade {sh}  (S/W/N idle, SW attack)", fill=(150, 150, 150))
        masks = {}
        prev = None
        for ri, (fam, k) in enumerate(rows):
            y0 = 18 + ri * (CH + 2)
            if fam != prev:
                dr.line([(0, y0 - 1), (W, y0 - 1)], fill=(60, 60, 70))
                dr.text((4, y0 + 2), fam, fill=(200, 170, 110))
                prev = fam
            dr.text((4, y0 + 16), k, fill=(150, 150, 150))
            for si, sh in enumerate(SHADES):
                for pi, (fr, anc) in enumerate(poses[k]):
                    rgb, al = lit(fr, tint, sh, gain)
                    x0 = LABEL + si * (len(POSES) * CW + 12) + pi * CW + left - anc[0]
                    yy = y0 + up - anc[1]
                    im = Image.fromarray((rgb * 255 + 0.5).astype(np.uint8), "RGB")
                    sheet.paste(im, (x0, yy), Image.fromarray(al.astype(np.uint8) * 255))
                    if sh == 3:
                        luma = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
                        m = np.zeros((CH, CW), bool)
                        vis = (luma >= VIS) & al
                        m[up - anc[1]:up - anc[1] + fr.shape[0], left - anc[0]:left - anc[0] + fr.shape[1]] = vis
                        masks.setdefault(k, []).append((m, al.sum()))
        p = os.path.join(OUT, f"silhouette_{tname}.png")
        sheet.save(p)
        if a.families:
            firsts, seen = [], set()
            for ri, (fam, k) in enumerate(rows):
                if fam not in seen:
                    seen.add(fam); firsts.append(ri)
            strips = [sheet.crop((0, 18 + ri * (CH + 2) - 1, W, 18 + ri * (CH + 2) + CH)) for ri in firsts]
            fs = Image.new("RGB", (W, 18 + sum(x.height for x in strips)))
            fs.paste(sheet.crop((0, 0, W, 18)), (0, 0))
            y = 18
            for x in strips:
                fs.paste(x, (0, y)); y += x.height
            fs.resize((W * 3, fs.height * 3), Image.NEAREST).save(os.path.join(OUT, f"silhouette_{tname}_families.png"))
        print(f"== {tname}: {len(members)} monsters, {len(fams)} families -> {os.path.relpath(p, CONCEPTS)}")

        def iou(k1, k2):
            v = []
            for (m1, _), (m2, _) in zip(masks[k1], masks[k2]):
                u = (m1 | m2).sum()
                v.append((m1 & m2).sum() / u if u else 1.0)
            return float(np.mean(v))
        for k in members:
            vis = sum(m.sum() for m, _ in masks[k]) / max(1, sum(n for _, n in masks[k]))
            if vis < 0.5:
                print(f"  dark: {k} keeps only {100 * vis:.0f}% of its pixels visible at shade 3")
        fl = list(order)
        pairs = []
        for i in range(len(fl)):
            for j in range(i + 1, len(fl)):
                best = max(((iou(x, y), x, y) for x in fams[fl[i]] for y in fams[fl[j]]))
                pairs.append((best[0], fl[i], fl[j], best[1], best[2]))
        for v, f1, f2, x, y in sorted(pairs, reverse=True):
            if v >= a.iou:
                print(f"  CLOSE  {f1} / {f2}: IoU {v:.2f} ({x} vs {y})")
        top = sorted(pairs, reverse=True)[:3]
        print("  closest pairs:", "; ".join(f"{f1}/{f2} {v:.2f}" for v, f1, f2, _, _ in top))


if __name__ == "__main__":
    main()
