"""C2 saturation budget (d1_art_research.md): saturated colour belongs to light sources, psionics,
blood, fluids and accents only. Measures, per tier, the share of saturated pixels in every floor set,
wall set, prop and decal, and flags anything over budget that is not exempt.

Measured on the shipped pixels (the C1-quantized game copies in art/game/world; the art/concepts source
when no copy exists), unlit, opaque pixels only (alpha > 0.5).

Saturated: Oklab chroma C > 0.10 and lightness L > 0.30.
  * Not HSV S (the brief's example, S > 0.45 and V > 0.25): HSV S is relative to the brightest
    channel, so every dark warm brown scores high. Rust brown (110,70,40) is S 0.64, and the first run
    flagged 34 Workings props for their rust highlights. In Oklab, which the C1 ramps are built in, the
    tinted neutrals sit at C 0.04-0.07 (rust 0.054-0.070, plate floor 0.037, bone 0.048, lit flesh
    0.099); colours that read as colour sit at C 0.11-0.20 (blood 0.154, dark blood 0.107, orange
    paint 0.149, Labs cyan 0.125, moss 0.131, warning yellow 0.142, psionic violet 0.196).
  * L > 0.30: below that the hue is lost once the 15-step light takes it down (shade 6 = 0.45x), and
    the deliberately dark-but-chromatic floors (flesh base L 0.21) don't count against the budget.
Budget (share of opaque pixels): floors and walls 4% (they fill the screen), props and decals 12%
(a prop may carry a small painted accent: a warning stripe, a label). D1's tilesets sit near 0-2%.

Exempt (listed, not flagged): pixels under the asset's own _glow.png (alpha > 0.1) are the light
source and are left out of every count; assets whose name marks them as light, psionic, blood, fluid or
accent (keyword lists below) are reported but never flagged.

  python tools/saturation_check.py
writes out/saturation_report.md and out/saturation_offenders.png
"""
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
CONCEPTS = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(CONCEPTS))
SRC = os.path.join(CONCEPTS, "world")
GAME = os.path.join(ROOT, "art", "game", "world")
OUT = os.path.join(CONCEPTS, "out")
sys.path.insert(0, HERE)
import ramp_palette as v1  # noqa: E402  (rgb_to_oklab)

C_MIN, L_MIN = 0.10, 0.30
BUDGET = {"floor": 0.04, "wall": 0.04, "prop": 0.12, "decal": 0.12}
TIERS = (("workings", "workings"), ("halcyon", "labs"), ("antechamber", "caves"), ("dreaming_flesh", "flesh"))
EXEMPT = {
    "light": r"lamp|light|torch|candle|brazier|fire|flame|burn|ember|lantern|beacon|glow|spark|furnace",
    "psionic": r"crystal|psi|nerve|monolith|void|rift|glyph|aleph|geode|lens",
    "blood": r"blood|gore|stain|viscera|meat|offal",
    "fluid": r"pool|ooze|brine|chem|acid|fluid|slime|water|tank|leak|spill|vat|bile|puddle",
    "accent": r"sigil|banner|warning|hazard|biohazard",
}


PROP_DIRS = {"props", "decor", "containers", "monoliths", "pools", "banks"}


def kind_of(rel):
    b = os.path.basename(rel)
    if set(rel.replace("\\", "/").split("/")[:-1]) & PROP_DIRS:
        return "decal" if b.startswith("decal_") else "prop"
    if b.startswith("floor_") or "/floor_" in rel.replace("\\", "/"):
        return "floor"
    if b.startswith("wall_"):
        return "wall"
    if b.startswith("decal_"):
        return "decal"
    return "prop"


def group_of(rel, kind):
    """Floor and wall tiles group into their set (floor_cave_03 -> floor_cave); props drop state and
    mirror suffixes are kept apart only by file (a _r mirror is skipped as a duplicate)."""
    b = os.path.splitext(os.path.basename(rel))[0]
    if kind in ("floor", "wall"):
        b = re.sub(r"_(wear|feat\d+|low|face)?_?(g\d\d|\d\d|[LR])$", "", b)
        b = re.sub(r"_(wear|low|face)$", "", b)
        return os.path.join(os.path.dirname(rel), b)
    return os.path.splitext(rel)[0]


def exempt_of(name):
    for why, pat in EXEMPT.items():
        if re.search(pat, name):
            return why
    return ""


def load(rel, source=False):
    g = os.path.join(GAME, rel)
    p = g if os.path.exists(g) and not source else os.path.join(SRC, rel)
    return np.asarray(Image.open(p).convert("RGBA"), np.float32) / 255


def sat_mask(px):
    h, w = px.shape[:2]
    lab = v1.rgb_to_oklab(px[..., :3].reshape(-1, 3).astype(np.float64)).reshape(h, w, 3)
    return (np.hypot(lab[..., 1], lab[..., 2]) > C_MIN) & (lab[..., 0] > L_MIN)


def main():
    rows, offenders, near = [], [], []
    for tier, d in TIERS:
        base = os.path.join(SRC, d)
        groups = {}
        for dp, _, fs in os.walk(base):
            for f in sorted(fs):
                if not f.endswith(".png") or f.endswith("_glow.png") or re.search(r"_r\.png$|_r_", f):
                    continue
                rel = os.path.relpath(os.path.join(dp, f), SRC)
                k = kind_of(rel)
                groups.setdefault((k, group_of(rel, k)), []).append(rel)
        for (k, g), files in sorted(groups.items()):
            n_op = n_sat = n_glow = n_src = 0
            worst = None
            for rel in files:
                px = load(rel)
                op = px[..., 3] > 0.5
                gp = os.path.join(SRC, rel[:-4] + "_glow.png")
                if not os.path.exists(gp):   # glow_masks.py layers live in glow/world/
                    gp = os.path.join(CONCEPTS, "glow", "world", rel[:-4] + "_glow.png")
                if os.path.exists(gp):
                    gl = np.asarray(Image.open(gp).convert("RGBA"), np.float32)[..., 3] / 255 > 0.1
                    if gl.shape == op.shape:
                        n_glow += int((op & gl).sum()); op = op & ~gl
                sm = sat_mask(px) & op
                n_src += int((sat_mask(load(rel, True)) & op).sum())
                n_op += int(op.sum()); n_sat += int(sm.sum())
                share = sm.sum() / max(1, op.sum())
                if worst is None or share > worst[0]:
                    worst = (share, rel, px, sm)
            share = n_sat / max(1, n_op)
            name = g.replace("\\", "/")
            why = exempt_of(os.path.basename(name))
            over = share > BUDGET[k]
            flag = "OVER" if over and not why else ("over, exempt" if over else "")
            rows.append((tier, k, name, len(files), share, BUDGET[k], why, flag, n_src / max(1, n_op)))
            if over and not why:
                offenders.append((tier, k, name, share, worst))
            elif not why:
                near.append((share / BUDGET[k], tier, k, name, share, worst))
    os.makedirs(OUT, exist_ok=True)
    L = ["# C2 saturation budget", "",
         f"Saturated = Oklab chroma > {C_MIN} and L > {L_MIN} (HSV S > 0.45 was rejected: it counts dark rust browns as saturated), unlit, opaque pixels of the shipped (C1-quantized) game copies; "
         "pixels under an asset's own _glow mask are the light source and are left out. "
         "Budget: floors and walls 4% of opaque pixels, props and decals 12%. "
         "Exempt by name: light, psionic, blood, fluid, accent (see tools/saturation_check.py). "
         "Written by tools/saturation_check.py.", ""]
    for tier, _ in TIERS:
        tr = [r for r in rows if r[0] == tier]
        nover = sum(1 for r in tr if r[7] == "OVER")
        L += [f"## {tier}  ({len(tr)} assets, {nover} over budget)", "",
              "| kind | asset | files | saturated (shipped) | source | budget | exempt | flag |", "|---|---|---:|---:|---:|---:|---|---|"]
        for _, k, name, nf, share, bud, why, flag, src in sorted(tr, key=lambda r: (r[7] != "OVER", r[1], -r[4])):
            L.append(f"| {k} | {name} | {nf} | {100 * share:.1f}% | {100 * src:.1f}% | {100 * bud:.0f}% | {why} | {'**OVER**' if flag == 'OVER' else flag} |")
        L.append("")
    L += ["## Offenders", ""] + ([f"- {t} {k} `{n}`: {100 * s:.1f}%" for t, k, n, s, _ in offenders]
                                 or ["None over budget. out/saturation_offenders.png shows the 8 non-exempt assets nearest their budget instead (magenta = counted pixels)."])
    open(os.path.join(OUT, "saturation_report.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    # strip: each offender's worst file at 2x, then the same with saturated pixels in magenta
    strip = offenders or [x[1:] for x in sorted(near, key=lambda x: x[0], reverse=True)[:8]]
    if strip:
        cells = []
        for t, k, n, s, (ws, rel, px, sm) in strip:
            im = Image.fromarray((px * 255 + 0.5).astype(np.uint8), "RGBA")
            hl = px.copy(); hl[sm, :3] = (1, 0, 1)
            hm = Image.fromarray((hl * 255 + 0.5).astype(np.uint8), "RGBA")
            cells.append((f"{'' if offenders else 'near: '}{t}/{os.path.basename(n)} {100 * s:.1f}%", im, hm))
        cw = max(max(c[1].width for c in cells) * 2 * 2 + 12, 180)
        ch = max(c[1].height for c in cells) * 2 + 16
        cols = 4
        sheet = Image.new("RGB", (cols * cw, ((len(cells) + cols - 1) // cols) * ch), (20, 20, 22))
        dr = ImageDraw.Draw(sheet)
        for i, (lab, im, hm) in enumerate(cells):
            x, y = (i % cols) * cw, (i // cols) * ch
            for j, m in enumerate((im, hm)):
                m2 = m.resize((m.width * 2, m.height * 2), Image.NEAREST)
                sheet.paste(m2, (x + j * (m2.width + 4), y + 14), m2)
            dr.text((x + 2, y + 1), lab, fill=(220, 200, 150))
        sheet.save(os.path.join(OUT, "saturation_offenders.png"))
    for t, k, n, s, _ in offenders:
        print(f"OVER  {t:15s} {k:5s} {n}  {100 * s:.1f}%")
    print(f"{len(rows)} assets, {len(offenders)} over budget -> out/saturation_report.md")


if __name__ == "__main__":
    main()
