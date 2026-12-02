"""Material presets for SUBSTRATA v3 (call inside Blender)."""
from lib import M, M_iridescent


def steel(rust=0.3, stain=0.0, **k):
    k.setdefault("scratch", 0.5)
    return M("steel", (0.40, 0.40, 0.39), metal=1, rough=0.38, rust=rust, stain=stain, **k)


def darksteel(rust=0.2, **k):
    k.setdefault("scratch", 0.6)
    return M("darksteel", (0.10, 0.10, 0.11), metal=1, rough=0.45, rust=rust, **k)


def iron(rust=0.55, **k):
    return M("iron", (0.20, 0.19, 0.18), metal=1, rough=0.55, rust=rust, **k)


def brass(rust=0.35, **k):
    return M("brass", (0.48, 0.34, 0.13), metal=1, rough=0.35, rust=rust, rustcol=(0.09, 0.20, 0.15), **k)


def copper(rust=0.4, **k):
    return M("copper", (0.52, 0.24, 0.14), metal=1, rough=0.32, rust=rust, rustcol=(0.09, 0.22, 0.17), **k)


def silver(rust=0.3, **k):
    return M("silver", (0.60, 0.60, 0.62), metal=1, rough=0.25, rust=rust, rustcol=(0.04, 0.04, 0.04), **k)


def plastic(col=(0.48, 0.46, 0.38), **k):
    k.setdefault("grime", 0.85); k.setdefault("bump", 0.25)
    return M("plastic", col, rough=0.45, **k)


def polymer_black(**k):
    k.setdefault("wear", 0.25); k.setdefault("wearcol", (0.18, 0.18, 0.17))
    return M("blackpoly", (0.03, 0.03, 0.032), rough=0.55, **k)


def rubber(**k):
    return M("rubber", (0.03, 0.028, 0.026), rough=0.75, bump=0.8, **k)


def tape(col=(0.06, 0.06, 0.06), **k):
    return M("tape", col, rough=0.8, bump=1.0, bscale=60, **k)


def leather(**k):
    return M("leather", (0.13, 0.08, 0.05), rough=0.7, bump=0.9, bscale=50, var=0.5, **k)


def glass(tint=(0.85, 0.9, 0.9), rough=0.05, **k):
    k.setdefault("grime", 0.0); k.setdefault("dirt", 0.0)
    return M("glass", tint, rough=rough, trans=1.0, ior=1.5, bump=0.02, var=0.0, **k)


def stone(col=(0.20, 0.21, 0.19), **k):
    k.setdefault("bump", 1.0); k.setdefault("bscale", 18)
    return M("stone", col, rough=0.85, var=0.5, **k)


def bone(**k):
    k.setdefault("grime", 0.8)
    return M("bone", (0.52, 0.45, 0.34), rough=0.6, bump=0.9, bscale=40, var=0.45, **k)


def flesh(**k):
    return M("flesh", (0.28, 0.05, 0.05), rough=0.25, bump=0.8, bscale=14, var=0.5, coat=0.6, dirt=0.2, **k)


def sinew(**k):
    return M("sinew", (0.32, 0.17, 0.12), rough=0.35, bump=1.0, bscale=40, var=0.4, coat=0.4, **k)


def chitin(**k):
    return M("chitin", (0.025, 0.02, 0.028), rough=0.15, bump=0.6, bscale=20, coat=1.0, var=0.4, edge=0.4, **k)


def alien(col=(0.035, 0.035, 0.04), **k):
    k.setdefault("bump", 0.7)
    return M("alien", col, metal=1, rough=0.3, var=0.5, edge=0.35, **k)


def glow(col, s=3.0):
    """Emissive accent. Kept dim (D1 rule: quiet effects); strength is halved here."""
    return M("glow", tuple(c * 0.3 for c in col), rough=0.3, emit=col, estr=s * 0.5, grime=0, var=0.1, dirt=0, edge=0)


def paint(col, wear=0.45, under=None, **k):
    return M("paint", col, rough=0.55, wear=wear, wearcol=under, **k)


def wood(col=(0.20, 0.11, 0.055), **k):
    return M("wood", col, rough=0.6, stripe=(2, 40, 0.6), var=0.35, **k)


def cloth(col, **k):
    k.setdefault("bump", 1.0); k.setdefault("bscale", 70); k.setdefault("grime", 0.95)
    return M("cloth", col, rough=0.95, var=0.5, **k)
