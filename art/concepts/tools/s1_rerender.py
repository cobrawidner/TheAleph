"""S1 (d1_art_research.md): longer deaths and hits, same short walks. Re-renders attack / hit / death of every
monster base rig with D1-length strips and carries the change down to every recolour variant.

Lengths: attack 12, hit 6, death 16 (standard), 20 (big: frame >= 72 wide or >= 104 tall), 24 (quest bosses);
each capped by the family's shortest attack_ticks / hit_recovery_ticks / death_ticks in data/monsters.json, so
the game (which maps state ticks onto frames proportionally) never skips a frame.

Variants: recolour.py strengths and colour overrides were never recorded, so each variant's colour map is fitted
from its parent's OLD sheets to its OLD sheets (same pixels, alpha exact) and applied to the parent's NEW sheets
(nearest fitted colour for colours the old sheets never had). Done parent-first down each recolour_of chain.

Only attack / hit / death files change; idle, walk, cast, stone and the rest are untouched. Rig configs get the
new lengths written back so a later re-render agrees.

  python tools/s1_rerender.py [--dry] [--only base1,base2]
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
CONCEPTS = os.path.dirname(HERE)
ACTORS = os.path.join(CONCEPTS, "actors")
MONSTERS = os.path.normpath(os.path.join(CONCEPTS, "..", "..", "data", "monsters.json"))
BUILD = os.path.join(CONCEPTS, "out", "s1_build")
ANIMS = ("attack", "hit", "death")
BOSSES = {"foreman", "quartermaster", "sigma", "mad_archivist", "last_marine", "choirmaster", "varga", "avatar"}


def load_actors():
    acts = {}
    for f in glob.glob(os.path.join(ACTORS, "*", "*.json")):
        d = json.load(open(f))
        if "name" in d and "anims" in d:
            acts[d["name"]] = d
    return acts


def parent(acts, n):
    p = acts[n].get("recolour_of")
    return p if p and p != n and p in acts else None


def root(acts, n):
    while parent(acts, n):
        n = parent(acts, n)
    return n


def rig_configs():
    cfgs = {}
    for c in glob.glob(os.path.join(CONCEPTS, "**", "*_puppet.json"), recursive=True) + \
             glob.glob(os.path.join(CONCEPTS, "**", "*_anim.json"), recursive=True):
        if "before_" in c or os.sep + "out" + os.sep in c or "classes" in c or os.sep + "town" + os.sep in c:
            continue
        d = json.load(open(c))
        if "name" not in d or "anims" not in d:
            continue
        out = os.path.normpath(os.path.join(os.path.dirname(c), d["out"]))
        cfgs[out] = (c, d)
    return cfgs


def family_ticks(acts):
    mons = json.load(open(MONSTERS))
    fam = {}
    for k, v in mons.items():
        if not isinstance(v, dict):
            continue
        spr = v.get("sprite", k)
        if spr not in acts:
            continue
        f = fam.setdefault(root(acts, spr), {"attack": 99, "hit": 99, "death": 99})
        f["attack"] = min(f["attack"], int(v.get("attack_ticks", 99)))
        f["hit"] = min(f["hit"], int(v.get("hit_recovery_ticks", 99)))
        f["death"] = min(f["death"], int(v.get("death_ticks", 99)))
    return fam


def targets(name, frame, ticks):
    big = frame[0] >= 72 or frame[1] >= 104
    death = 24 if name in BOSSES else 20 if big else 16
    return {"attack": min(12, ticks["attack"]), "hit": min(6, ticks["hit"]), "death": min(death, ticks["death"])}


def render(cfg_path, cfg, anims, out):
    cfg = dict(cfg)
    cfg["anims"] = dict(cfg["anims"], **anims)
    cfg["out"] = os.path.abspath(out)
    tool = "creature_anim.py" if cfg_path.endswith("_anim.json") else "puppet.py"
    tmp = os.path.join(os.path.dirname(cfg_path), "_s1tmp_%s.json" % cfg["name"])
    json.dump(cfg, open(tmp, "w"))
    try:
        r = subprocess.run([sys.executable, os.path.join(HERE, tool), tmp], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(r.stderr[-1500:])
    finally:
        os.remove(tmp)


def rgba(p):
    return np.asarray(Image.open(p).convert("RGBA"))


def fit_map(par_files, var_files):
    """Colour map parent RGB -> variant RGB from aligned old sheets (most common variant colour per parent colour)."""
    src, dst = [], []
    for pf, vf in zip(par_files, var_files):
        a, b = rgba(pf), rgba(vf)
        if a.shape != b.shape:
            return None
        m = (a[..., 3] > 0) & (b[..., 3] > 0)
        src.append(a[..., :3][m]); dst.append(b[..., :3][m])
    src = np.concatenate(src).astype(np.int64); dst = np.concatenate(dst).astype(np.int64)
    ks = (src[:, 0] << 16) | (src[:, 1] << 8) | src[:, 2]
    kd = (dst[:, 0] << 16) | (dst[:, 1] << 8) | dst[:, 2]
    order = np.lexsort((kd, ks))
    ks, kd = ks[order], kd[order]
    pair = (ks << 24) | kd
    up, cnt = np.unique(pair, return_counts=True)
    pk, pv = up >> 24, up & 0xFFFFFF
    best = {}
    for k, v, c in zip(pk.tolist(), pv.tolist(), cnt.tolist()):
        if c > best.get(k, (0, 0))[0]:
            best[k] = (c, v)
    keys = np.array(list(best.keys()), np.int64)
    vals = np.array([best[k][1] for k in keys.tolist()], np.int64)
    return keys, vals


def apply_map(cmap, img):
    keys, vals = cmap
    a = img.copy()
    m = a[..., 3] > 0
    px = a[..., :3][m].astype(np.int64)
    k = (px[:, 0] << 16) | (px[:, 1] << 8) | px[:, 2]
    idx = np.searchsorted(keys, k)
    idx = np.clip(idx, 0, len(keys) - 1)
    hit = keys[idx] == k
    out = np.where(hit, vals[idx], 0)
    if (~hit).any():
        kr = np.stack([keys >> 16, (keys >> 8) & 255, keys & 255], 1)
        miss = px[~hit]
        _, j = cKDTree(kr).query(miss)
        out[~hit] = vals[j]
    a[..., :3][m] = np.stack([out >> 16, (out >> 8) & 255, out & 255], 1).astype(np.uint8)
    return a


def map_error(cmap, par_file, var_file):
    a, b = rgba(par_file), rgba(var_file)
    c = apply_map(cmap, a)
    m = b[..., 3] > 0
    return float((np.abs(c[..., :3].astype(int) - b[..., :3].astype(int)).max(-1)[m] > 12).mean())


def files(dirpath, name, anims):
    return [os.path.join(dirpath, "%s_%s.png" % (name, a)) for a in anims]


def main():
    dry = "--dry" in sys.argv
    only = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else None
    acts = load_actors()
    cfgs = rig_configs()
    fam = family_ticks(acts)

    # Rigs: configs writing into actors/<name> (bases) or into a _build intermediate (e.g. the tall spawn the
    # sisters are recoloured from).
    rigs = {}
    for out, (cp, cfg) in cfgs.items():
        rigs[out] = {"cfg_path": cp, "cfg": cfg, "dir": out, "name": cfg["name"]}

    def rig_for(var):
        """The rig dir whose old sheets align with this variant's parent chain (same frame size)."""
        p = parent(acts, var)
        pd = os.path.join(ACTORS, p)
        if acts[p]["frame"] == acts[var]["frame"]:
            return pd, p
        for out, r in rigs.items():
            j = os.path.join(out, r["name"] + ".json")
            if os.path.exists(j) and json.load(open(j))["frame"] == acts[var]["frame"] and r["name"] == root(acts, var):
                return out, r["name"]
        return None, None

    plan = {}
    for out, r in rigs.items():
        base = r["name"]
        if base not in fam or (only and base not in only):
            continue
        meta = json.load(open(os.path.join(out, base + ".json")))
        cur = {a: meta["anims"][a]["frames"] for a in ANIMS}
        t = targets(base, meta["frame"], fam[base])
        t = {a: max(t[a], cur[a]) for a in ANIMS}          # never shorter than today (the Avatar's death is 20)
        plan[out] = t
        print("rig %-22s %s -> %s  (%s)" % (base, cur, t, os.path.relpath(out, CONCEPTS)))

    # 1. Fit every variant's colour map from the OLD sheets before anything is overwritten.
    maps = {}
    variants = [n for n in acts if parent(acts, n) and (not only or root(acts, n) in only)]
    for v in sorted(variants):
        pd, pn = rig_for(v)
        if pd is None:
            print("  ! %s: no aligned parent sheets, skipped" % v); continue
        vd = os.path.join(ACTORS, v)
        have = [a for a in ("idle", "walk") + ANIMS
                if os.path.exists(os.path.join(pd, "%s_%s.png" % (pn, a))) and os.path.exists(os.path.join(vd, "%s_%s.png" % (v, a)))]
        cmap = fit_map(files(pd, pn, have), files(vd, v, have))
        if cmap is None:
            print("  ! %s: sheet sizes differ from %s, skipped" % (v, pn)); continue
        err = map_error(cmap, files(pd, pn, ["idle"])[0], files(vd, v, ["idle"])[0])
        maps[v] = (pd, pn, cmap)
        print("  map %-22s <- %-22s %d colours, idle error %.4f" % (v, pn, len(cmap[0]), err))
    if dry:
        return

    # 2. Re-render the rigs into out/s1_build and copy attack / hit / death in.
    new_dirs = {}
    for out, t in plan.items():
        r = rigs[out]
        b = os.path.join(BUILD, os.path.relpath(out, CONCEPTS).replace(os.sep, "__"))
        render(r["cfg_path"], r["cfg"], t, b)
        new_dirs[out] = b
        meta_p = os.path.join(out, r["name"] + ".json")
        meta = json.load(open(meta_p))
        for a in ANIMS:
            shutil.copy(os.path.join(b, "%s_%s.png" % (r["name"], a)), os.path.join(out, "%s_%s.png" % (r["name"], a)))
            meta["anims"][a]["frames"] = t[a]
        json.dump(meta, open(meta_p, "w"), indent=1)
        # write the lengths back into the rig config (keeps its own formatting otherwise)
        txt = open(r["cfg_path"]).read()
        new_anims = dict(json.loads(txt)["anims"], **t)
        txt, n = re.subn(r'"anims"\s*:\s*\{[^}]*\}', lambda _m: '"anims": ' + json.dumps(new_anims), txt, count=1)
        assert n == 1, r["cfg_path"]
        open(r["cfg_path"], "w").write(txt)
        print("rendered", r["name"], t)

    # 3. Variants, parents first (a variant of a variant waits for its parent's new sheets).
    done = set(os.path.join(ACTORS, n) for n in acts) - set(os.path.join(ACTORS, v) for v in maps)
    pending = dict(maps)
    while pending:
        progress = False
        for v, (pd, pn, cmap) in list(pending.items()):
            if os.path.join(ACTORS, pn) == pd and pn in pending:
                continue                      # parent still waiting
            meta_p = os.path.join(pd, pn + ".json")
            pmeta = json.load(open(meta_p))
            vd = os.path.join(ACTORS, v)
            vmeta_p = os.path.join(vd, v + ".json")
            vmeta = json.load(open(vmeta_p))
            for a in ANIMS:
                im = apply_map(cmap, rgba(os.path.join(pd, "%s_%s.png" % (pn, a))))
                Image.fromarray(im, "RGBA").save(os.path.join(vd, "%s_%s.png" % (v, a)))
                vmeta["anims"][a]["frames"] = pmeta["anims"][a]["frames"]
            json.dump(vmeta, open(vmeta_p, "w"), indent=1)
            del pending[v]
            progress = True
        if not progress:
            print("stuck:", list(pending)); break
    print("variants updated:", len(maps))


if __name__ == "__main__":
    main()
