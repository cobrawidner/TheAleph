"""Fit each look's arm bones to human proportions (the user, 2026-12-16: the arms looked too long, the elbow
the likely culprit). Measured from the S view with the arm hanging: the elbow at ELBOW and the bottom of the
fist at FIST, both as a fraction of the neck's height above the ground (a person: elbow about 0.77, fist about
0.52; we keep D1's slightly long reach). Writes limb_scale uarm/farm into the class config, base and each look,
keeping any other limb_scale keys. Usage: python tools/fit_arms.py classes/scout_puppet.json [...]"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
argv, sys.argv = sys.argv, sys.argv[:1]
import puppet

ELBOW, FIST = 0.76, 0.48


def fit(c, rel, want_item):
    c = dict(c)
    ls = {k: v for k, v in (c.get("limb_scale") or {}).items() if k not in ("uarm", "farm")}
    c["limb_scale"] = ls
    r = puppet.build_rigs(c, rel, want_item)["S"]
    L = r.L
    neck = L["thigh"] + L["shin"] + L["torso"]
    sh = neck - r.shoulder_y * L["torso"]
    ls["uarm"] = round((sh - ELBOW * neck) / L["uarm"], 3)
    ls["farm"] = round((ELBOW - FIST) * neck / L["farm"], 3)
    return ls


for path in argv[1:]:
    cfg = json.load(open(path))
    base = os.path.dirname(os.path.abspath(path))
    rel = lambda p: p if os.path.isabs(p) else os.path.normpath(os.path.join(base, p))
    cfg["limb_scale"] = fit(cfg, rel, cfg.get("item", False))
    print(path, "base", cfg["limb_scale"])
    for look, lc in cfg.get("looks", {}).items():
        sub = dict(cfg); sub.update(lc)
        try:
            lc["limb_scale"] = fit(sub, rel, lc.get("item", False))
            print(path, look, lc["limb_scale"])
        except FileNotFoundError:
            print(path, look, "no sheets yet, skipped")
    json.dump(cfg, open(path, "w"), indent="\t")
