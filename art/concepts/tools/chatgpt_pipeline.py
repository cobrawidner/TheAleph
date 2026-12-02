"""ChatGPT item sheets -> 640x480-fidelity inventory icons, plus comparison sheets against the Blender renders.

Usage (from art/concepts/tools):
  python chatgpt_pipeline.py                 # process every sheet in ../chatgpt/sheets/
  python chatgpt_pipeline.py sheet_35 ...    # only these sheets
  python chatgpt_pipeline.py --sheets-dir DIR --out-dir DIR   # e.g. for tests

Per sheet (one row of 1-5 objects on pure black, listed in ../chatgpt/sheets.json):
  1. segment: threshold, remove specks, split into column runs, merge runs split by tiny gaps;
     if the object count does not match the slug count the sheet is REPORTED and skipped.
  2. each object: mask with holes filled (dark parts of an object stay opaque), crop, fit into the
     item's cell box (CELL_PX per cell) keeping aspect, centred, rendered at 4x then box-filtered to 1x
     with binary alpha and the same grade as post_v3.py (the 640x480 filter).
  3. writes ../chatgpt/out/<category>/<slug>.png and <slug>_4x.png, a report, and per-category
     comparison sheets (ChatGPT next to the Blender render where one exists).
"""
import argparse
import json
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
CONCEPTS = os.path.normpath(os.path.join(HERE, ".."))
CG = os.path.join(CONCEPTS, "chatgpt")
V3 = os.path.join(CONCEPTS, "out", "v3")
CELL_PX = 29          # matches InventoryPanel.CELL and the Blender icons in out/v3
SS = 4                # supersample factor for the 4x preview / shrink
FILL = 0.92           # object fills this much of its cell box (longest side)

CATEGORY = {"blades": "blades", "cutters": "cutters", "breakers": "breakers", "firearms": "firearms",
            "psi-staves": "psi_staves", "suits": "suits", "helmets": "helmets", "shields": "shields",
            "jewelry": "jewelry", "shards": "shards", "glyphs": "glyphs", "consumables": "consumables",
            "miscellaneous": "misc"}


# ------------------------------------------------------------- metadata ----
def sheet_categories():
    """Category per sheet id, from the '### sheet_NN (Group: Name (n), WxH)' headings in brief.md."""
    cats = {}
    path = os.path.join(CG, "brief.md")
    if not os.path.exists(path):
        return cats
    for m in re.finditer(r"^### (sheet_\d+) \(([^)]*)", open(path, encoding="utf-8").read(), re.M):
        head = m.group(2).lower()
        name = head.split(":")[-1].strip()
        for key, folder in CATEGORY.items():
            if name.startswith(key) or key in head:
                cats[m.group(1)] = folder
                break
    return cats


def blender_equivalent(slug, cat):
    """Map a ChatGPT slug to the Blender icon path in out/v3, or None."""
    s = slug
    m = re.match(r"(chipped|flawed|perfect|cosmic)_(\w+)_shard$", s)
    if m:
        return os.path.join(V3, "shards", f"{m.group(2)}_{m.group(1)}.png")
    m = re.match(r"(\w+)_shard$", s)
    if m:
        return os.path.join(V3, "shards", f"{m.group(1)}_normal.png")
    m = re.match(r"(\w+)_glyph$", s)
    if m:
        return os.path.join(V3, "glyphs", f"{m.group(1)}.png")
    alias = {"neural_ring_look_a": ("jewelry", "neural_ring_a"), "neural_ring_look_b": ("jewelry", "neural_ring_b"),
             "neural_ring_look_c": ("jewelry", "neural_ring_c"), "healing_injector": ("consumables", "healing_injector_normal"),
             "mana_injector": ("consumables", "mana_injector_normal"), "stat_serum": ("consumables", "stat_serum_str"),
             "gold_small_pile": ("misc", "credits_small"), "gold_medium_pile": ("misc", "credits_medium"),
             "gold_large_pile": ("misc", "credits_large"), "tesseract": ("misc", "zahir"), "mags_s_canteen_sign": ("misc", "canteen_sign"),
             "living_fungal_sample": ("misc", "fungal_sample"), "mad_archivist_s_data_core": ("misc", "archivist_datacore")}
    if s in alias:
        c, n = alias[s]
        return os.path.join(V3, c, n + ".png")
    m = re.match(r"data_core_(\w+)$", s)
    if m:
        return os.path.join(V3, "consumables", f"datacore_{m.group(1)}.png")
    m = re.match(r"unique_(\w+?)_?(2)?$", s)
    if m and s.startswith("unique_"):
        base, two = m.group(1), m.group(2)
        n = f"unique_{base}_{'2' if two else '1'}"
        for c in ([cat] if cat else []) + list(CATEGORY.values()):
            p = os.path.join(V3, c, n + ".png")
            if os.path.exists(p):
                return p
    for c in ([cat] if cat else []) + list(CATEGORY.values()) + ["misc", "consumables"]:
        p = os.path.join(V3, c, s + ".png")
        if os.path.exists(p):
            return p
    return None


# ------------------------------------------------------------ segmentation ----
def segment(img, expected, thresh=14):
    """Return a list of (x0, x1) column ranges and the full-image object mask, or raise ValueError."""
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    lum = a.max(-1)                                    # max channel: catches dark-but-coloured glows
    fg = lum > thresh
    fg = ndi.binary_closing(fg, iterations=2)
    lab, n = ndi.label(fg)
    if n == 0:
        raise ValueError("no objects found")
    areas = ndi.sum(fg, lab, range(1, n + 1))
    keep = areas >= max(40, fg.size * 0.0004)          # specks are dropped here, re-attached below
    big = np.isin(lab, np.nonzero(keep)[0] + 1)
    cols = big.any(0)
    runs, x = [], 0
    W = img.width
    while x < W:
        if cols[x]:
            s = x
            while x < W and cols[x]:
                x += 1
            runs.append([s, x])
        x += 1
    # merge runs separated by a tiny gap (one object with a thin break, e.g. a hilt and a blade)
    gap_min = max(6, int(W * 0.012))
    merged = []
    for r in runs:
        if merged and r[0] - merged[-1][1] < gap_min:
            merged[-1][1] = r[1]
        else:
            merged.append(r)
    # drop runs that are mere slivers relative to the others (stray glow streaks)
    if merged:
        widths = [r[1] - r[0] for r in merged]
        merged = [r for r in merged if (r[1] - r[0]) >= 0.08 * max(widths)]
    if len(merged) != expected:
        # diagonal layouts overlap in column space: fall back to connected components
        comp = component_objects(fg, lab, areas, expected, W, img.height)
        if comp is not None:
            return [[0, W]] * expected, comp
        raise ValueError(f"found {len(merged)} objects, expected {expected} (runs {merged})")
    # each object = the big components in its run, plus specks only if they sit close to that object's box
    obj = np.zeros(lum.shape, np.int16)
    H = img.height
    mx, my = int(W * 0.03), int(H * 0.04)
    for i, r in enumerate(merged):
        core = big.copy(); core[:, :max(0, r[0])] = False; core[:, r[1]:] = False
        ys, xs = np.nonzero(core)
        if len(ys) == 0:
            continue
        y0, y1, x0, x1 = ys.min() - my, ys.max() + my, xs.min() - mx, xs.max() + mx
        win = np.zeros_like(fg); win[max(0, y0):y1 + 1, max(0, x0):x1 + 1] = True
        sel = fg & win & (obj == 0)
        obj[sel] = i + 1
    return merged, obj


def component_objects(fg, lab, areas, expected, W, H):
    """Objects = the `expected` largest blobs (after a stronger closing joins parts of one object), ordered left to right;
    smaller blobs attach to the nearest big one if close. Returns a label image or None if the split is ambiguous."""
    fg2 = ndi.binary_closing(fg, iterations=6)
    lab2, n2 = ndi.label(fg2)
    if n2 < expected:
        return None
    a2 = ndi.sum(fg2, lab2, range(1, n2 + 1))
    order = np.argsort(a2)[::-1]
    big = order[:expected]
    if expected < n2 and a2[order[expected]] > 0.25 * a2[big[-1]]:
        return None                                    # a further blob almost as big: ambiguous, report instead
    cents = ndi.center_of_mass(fg2, lab2, [i + 1 for i in big])
    big = [b for _, b in sorted(zip([c[1] for c in cents], big))]
    obj = np.zeros(fg.shape, np.int16)
    boxes = ndi.find_objects(lab2)
    for k, b in enumerate(big):
        obj[(lab2 == b + 1) & fg] = k + 1
    mx, my = int(W * 0.03), int(H * 0.04)
    for i in range(n2):
        if i in big:
            continue
        sl = boxes[i]
        cy, cx = (sl[0].start + sl[0].stop) / 2, (sl[1].start + sl[1].stop) / 2
        best, bd = None, 1e9
        for k, b in enumerate(big):
            bs = boxes[b]
            dx = max(bs[1].start - mx - cx, 0, cx - bs[1].stop - mx)
            dy = max(bs[0].start - my - cy, 0, cy - bs[0].stop - my)
            d = dx + dy
            if d < bd:
                best, bd = k, d
        if bd == 0:
            obj[(lab2 == i + 1) & fg] = best + 1
    return obj


# --------------------------------------------------------- 640x480 filter ----
def grade(rgb):
    lum = rgb.mean(-1, keepdims=True)
    rgb = lum + (rgb - lum) * 0.88
    rgb = np.clip((rgb - 0.015) / 0.95, 0, 1)
    return rgb ** 1.08


MIN_SPECK = 4         # 1x opaque islands smaller than this many pixels are dropped (stray marks from the cut)
SHARD_FLOOR = 0.45    # smallest shard grade is drawn at this fraction of the largest grade's size


def to_icon(img, mask, cells, scale_ref=None, scale_mul=1.0):
    """Crop the object, fit it in its cell box at 4x, shrink to 1x with binary alpha. Returns (icon_1x, preview_4x)."""
    cw, ch = cells
    ys, xs = np.nonzero(mask)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    m = ndi.binary_fill_holes(ndi.binary_closing(mask[y0:y1, x0:x1], iterations=3))
    rgb = np.asarray(img.convert("RGB"))[y0:y1, x0:x1].astype(np.float32) / 255
    W4, H4 = cw * CELL_PX * SS, ch * CELL_PX * SS
    ref = scale_ref or m.shape
    s = min(W4 * FILL / ref[1], H4 * FILL / ref[0]) * scale_mul
    nw, nh = max(1, round(m.shape[1] * s)), max(1, round(m.shape[0] * s))
    prem = Image.fromarray((rgb * m[..., None] * 255).astype(np.uint8)).resize((nw, nh), Image.LANCZOS)
    al = Image.fromarray((m * 255).astype(np.uint8)).resize((nw, nh), Image.LANCZOS)
    canvas = np.zeros((H4, W4, 3), np.float32); alpha = np.zeros((H4, W4), np.float32)
    ox, oy = (W4 - nw) // 2, (H4 - nh) // 2
    canvas[oy:oy + nh, ox:ox + nw] = np.asarray(prem).astype(np.float32) / 255
    alpha[oy:oy + nh, ox:ox + nw] = np.asarray(al).astype(np.float32) / 255
    # 4x preview (graded, straight alpha)
    straight = np.where(alpha[..., None] > 0.01, canvas / np.maximum(alpha[..., None], 0.01), 0)
    p4 = np.dstack([grade(np.clip(straight, 0, 1)) * 255, (alpha > 0.5) * 255]).astype(np.uint8)
    # shrink 4x -> 1x: coverage-weighted box filter, binary alpha (same as post_v3)
    h, w = H4 // SS, W4 // SS
    a4 = alpha.reshape(h, SS, w, SS)
    cov = a4.mean((1, 3))
    col = canvas.reshape(h, SS, w, SS, 3).sum((1, 3)) / np.maximum(a4.sum((1, 3)), 1e-6)[..., None]
    col = grade(np.clip(col, 0, 1))
    out = Image.fromarray((col * 255).astype(np.uint8), "RGB").filter(ImageFilter.UnsharpMask(radius=1.0, percent=45, threshold=2))
    solid = cov >= 0.5
    lab, n = ndi.label(solid, structure=np.ones((3, 3)))
    if n > 1:   # drop tiny detached islands (1-3 px specks left by the cut)
        sizes = ndi.sum(solid, lab, range(1, n + 1))
        for k, sz in enumerate(sizes, 1):
            # specks, or small slivers of a neighbouring object caught in the crop
            if sz < MIN_SPECK or sz < 0.03 * sizes.max():
                solid[lab == k] = False
    out.putalpha(Image.fromarray((solid * 255).astype(np.uint8), "L"))
    return out, Image.fromarray(p4, "RGBA")


def auto_flags(icon, cells):
    """Cheap 1x readability checks to point the human grader at likely problems."""
    a = np.asarray(icon).astype(np.float32)
    alpha = a[..., 3] > 0
    flags = []
    fill = alpha.mean()
    if fill < 0.18:
        flags.append(f"small ({fill:.0%} of cell)")
    if alpha.any():
        lum = a[..., :3].mean(-1)[alpha] / 255
        if lum.mean() < 0.12:
            flags.append(f"very dark (mean {lum.mean():.2f})")
        if lum.std() < 0.06:
            flags.append(f"flat contrast (sd {lum.std():.2f})")
        edge = alpha & ~ndi.binary_erosion(alpha)
        if edge.sum() > 0.65 * alpha.sum():
            flags.append("thin/stringy silhouette")
    else:
        flags.append("empty")
    return flags


# ------------------------------------------------------------- sheets ------
def font(sz):
    for f in ("consola.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            pass
    return ImageFont.load_default()


def grid(cw, ch, cell):
    im = Image.new("RGBA", (cw * cell, ch * cell), (22, 21, 24, 255))
    d = ImageDraw.Draw(im)
    for i in range(1, cw):
        d.line([(i * cell, 0), (i * cell, ch * cell)], (40, 38, 42))
    for j in range(1, ch):
        d.line([(0, j * cell), (cw * cell, j * cell)], (40, 38, 42))
    return im


def compare_sheet(cat, entries, out_dir, Z=3):
    """entries: [(slug, cells, chatgpt_icon_path, blender_icon_path|None, flags)]"""
    fT, fL, fS = font(18), font(13), font(11)
    colw = 4 * (2 * 29 * Z + 2 * 29) // 2 + 60
    rowh = 3 * 29 * Z + 46
    ncol = 3
    rows = (len(entries) + ncol - 1) // ncol
    W, H = 16 + ncol * colw, 50 + rows * rowh
    sheet = Image.new("RGB", (W, H), (10, 10, 12))
    d = ImageDraw.Draw(sheet)
    d.text((16, 12), f"ChatGPT vs Blender - {cat}   (left: ChatGPT through the 640x480 filter, right: Blender; each 3x then 1x)", fill=(214, 206, 190), font=fT)
    for i, (slug, cells, cg, bl, flags) in enumerate(entries):
        r, k = divmod(i, ncol)
        x, y = 16 + k * colw, 46 + r * rowh
        for j, path in enumerate((cg, bl)):
            if not path or not os.path.exists(path):
                d.text((x + j * (colw // 2), y + 40), "no Blender render" if j else "missing", fill=(120, 116, 110), font=fS)
                continue
            try:
                im = Image.open(path).convert("RGBA")
            except Exception:  # e.g. Windows reserved name nul.png
                d.text((x + j * (colw // 2), y + 40), "unreadable", fill=(120, 116, 110), font=fS)
                continue
            cell = CELL_PX
            cw, ch = round(im.width / cell), round(im.height / cell)
            g = grid(cw, ch, cell); g.alpha_composite(im, ((g.width - im.width) // 2, (g.height - im.height) // 2))
            big = g.resize((g.width * Z, g.height * Z), Image.NEAREST)
            sheet.paste(big, (x + j * (colw // 2), y))
            sheet.paste(g, (x + j * (colw // 2) + big.width + 4, y))
        d.text((x, y + 3 * 29 * Z + 4), slug, fill=(220, 214, 200), font=fL)
        if flags:
            d.text((x, y + 3 * 29 * Z + 21), "; ".join(flags), fill=(200, 110, 80), font=fS)
    path = os.path.join(out_dir, f"compare_{cat}.png")
    sheet.save(path)
    return path


# --------------------------------------------------------------- main ------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sheets", nargs="*")
    ap.add_argument("--sheets-dir", default=os.path.join(CG, "sheets"))
    ap.add_argument("--out-dir", default=os.path.join(CG, "out"))
    ap.add_argument("--manifest", default=os.path.join(CG, "sheets.json"))
    args = ap.parse_args()
    manifest = {s["sheet"]: s for s in json.load(open(args.manifest))}
    cats = sheet_categories()
    todo = args.sheets or sorted(k for k in manifest if os.path.exists(os.path.join(args.sheets_dir, k + ".png")))
    report, by_cat = [], {}
    for sid in todo:
        meta = manifest[sid]
        path = os.path.join(args.sheets_dir, sid + ".png")
        if not os.path.exists(path):
            report.append(f"- {sid}: MISSING sheet image")
            continue
        cat = meta.get("cat") or cats.get(sid, "misc")   # regen sheets (sheet_rNN) carry their own category
        img = Image.open(path)
        try:
            runs, obj = segment(img, len(meta["slugs"]))
        except ValueError as e:
            report.append(f"- {sid} ({cat}): REPORTED, not cut: {e}")
            continue
        os.makedirs(os.path.join(args.out_dir, cat), exist_ok=True)
        ref = None
        if cat == "shards" and len(meta["slugs"]) > 1:   # one scale for the whole grade row, set by the largest stone, so sizes step up as drawn
            boxes = []
            for i in range(len(meta["slugs"])):
                ys, xs = np.nonzero(obj == i + 1)
                boxes.append((ys.max() - ys.min() + 1, xs.max() - xs.min() + 1))
            ref = (max(b[0] for b in boxes), max(b[1] for b in boxes))
            # keep the drawn grade order but spread sizes linearly from SHARD_FLOOR (smallest) to 1.0 (largest),
            # so the chipped stone still reads at 1x instead of shrinking to a speck
            L = [max(b) for b in boxes]
            r = [l / max(L) for l in L]
            rmin = min(r)
            muls = [((SHARD_FLOOR + (1 - SHARD_FLOOR) * (ri - rmin) / (1 - rmin)) / ri) if rmin < 1 else 1.0 for ri in r]
        for i, slug in enumerate(meta["slugs"]):
            # a lone regen of one grade (e.g. a chipped shard) carries its size in the manifest as "scale"
            icon, prev = to_icon(img, obj == i + 1, meta["cells"], ref, muls[i] if ref else meta.get("scale", 1.0))
            ip = os.path.join(args.out_dir, cat, slug + ".png")
            icon.save(ip); prev.save(os.path.join(args.out_dir, cat, slug + "_4x.png"))
            flags = auto_flags(icon, meta["cells"])
            by_cat.setdefault(cat, []).append((slug, meta["cells"], ip, blender_equivalent(slug, cat), flags))
            report.append(f"- {sid} {slug} ({cat}, {meta['cells'][0]}x{meta['cells'][1]}): ok" + (f" | flags: {'; '.join(flags)}" if flags else ""))
    sheets = [compare_sheet(c, e, args.out_dir) for c, e in by_cat.items()]
    os.makedirs(args.out_dir, exist_ok=True)
    with open(os.path.join(args.out_dir, "report.md"), "w", encoding="utf-8") as f:
        f.write(f"# ChatGPT pipeline report\n\nCell size {CELL_PX} px. Auto-flags are hints for the 1x grading, not verdicts.\n\n")
        f.write("\n".join(report) + "\n\nComparison sheets:\n" + "\n".join(f"- {p}" for p in sheets) + "\n")
    print("\n".join(report))
    print("sheets:", *sheets, sep="\n  ")


if __name__ == "__main__":
    main()
