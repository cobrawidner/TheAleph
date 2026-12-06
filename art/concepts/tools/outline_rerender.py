"""S2 outline fixes (art_log 2026-12-05 Phase 4): re-render whole rigs whose config changed (pose offsets, wings,
tank, coat hem, third arm...) and carry every recolour variant over, the same way s1_rerender.py does: each
variant's colour map is fitted from the parent's OLD sheets to its OLD sheets, then applied to the parent's NEW
sheets (every anim the parent has; variant-only anims are left alone). Stone frames (stone_anim.py) are rebuilt
from the new idle wherever an actor had them.

  python tools/outline_rerender.py husk drill_thrall ...
"""
import json
import os
import subprocess
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import s1_rerender as s1  # noqa: E402


def main():
    bases = sys.argv[1:]
    acts = s1.load_actors()
    cfgs = s1.rig_configs()
    rig_dir = {cfg["name"]: out for out, (cp, cfg) in cfgs.items()
               if os.path.normpath(out) == os.path.normpath(os.path.join(s1.ACTORS, cfg["name"]))}
    order, maps = [], {}

    def walk(p):                                  # variants parent-first
        for v in sorted(n for n in acts if s1.parent(acts, n) == p):
            order.append(v); walk(v)
    for b in bases:
        walk(b)
    stone = {n: acts[n]["anims"]["stone"]["frames"] for n in [*bases, *order] if "stone" in acts[n]["anims"]}
    for v in order:
        p = s1.parent(acts, v)
        pd, vd = os.path.join(s1.ACTORS, p), os.path.join(s1.ACTORS, v)
        have = [a for a in acts[v]["anims"] if a in acts[p]["anims"] and a != "stone"]
        maps[v] = s1.fit_map(s1.files(pd, p, have), s1.files(vd, v, have))
        assert maps[v] is not None, v
        print("map", v, "<-", p, len(maps[v][0]), "colours")
    for b in bases:
        cp, cfg = cfgs[rig_dir[b]]
        s1.render(cp, cfg, {}, rig_dir[b])
        print("rendered", b)
    for v in order:
        p = s1.parent(acts, v)
        pd, vd = os.path.join(s1.ACTORS, p), os.path.join(s1.ACTORS, v)
        pmeta = json.load(open(os.path.join(pd, p + ".json")))
        vmeta_p = os.path.join(vd, v + ".json")
        vmeta = json.load(open(vmeta_p))
        for a, e in pmeta["anims"].items():
            if a == "stone" or a not in vmeta["anims"]:
                continue
            im = s1.apply_map(maps[v], s1.rgba(os.path.join(pd, e["file"])))
            Image.fromarray(im, "RGBA").save(os.path.join(vd, vmeta["anims"][a]["file"]))
            vmeta["anims"][a]["frames"] = e["frames"]
        json.dump(vmeta, open(vmeta_p, "w"), indent=1)
        print("variant", v)
    for n, k in stone.items():
        subprocess.run([sys.executable, os.path.join(HERE, "stone_anim.py"), os.path.join(s1.ACTORS, n), "--frames", str(k)], check=True)
        print("stone", n, k)


if __name__ == "__main__":
    main()
