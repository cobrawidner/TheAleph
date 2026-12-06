"""Phase 3 art (art director 2026-12-05): cuts the ChatGPT sheets for prompts P3-A..E in
chatgpt/proof_prompts.md ("2026-12-05 Phase 3"). Groups whose sheets aren't there yet are
skipped with a note, so it can run after each group lands.

Expected sheets in art/concepts/chatgpt/sheets/ (each: objects on pure black, left to right):
  P3-A  aleph_armoury_cave_intact.png, aleph_armoury_cave_looted.png,
        aleph_armoury_flesh_intact.png, aleph_armoury_flesh_looted.png
        (2 objects each: suit rack, weapon locker; edits of aleph_armoury_intact/looted)
  P3-B  aleph_labslamp_dead.png, aleph_labslamp_lit.png    (1 object: emergency strip lamp)
  P3-C  aleph_fleshlamp_dead.png, aleph_fleshlamp_lit.png  (1 object: lantern growth)
  P3-D  aleph_tex_silt.png, aleph_tex_boneplate.png        (one seamless square texture each)
  P3-E  aleph_vivisection.png                              (2 objects: restraint frame, instrument tray)

Writes under art/concepts/world/ (then run tools/copy_art.py):
  workings/containers  suit_rack_cave(_open), weapon_locker_cave(_open), suit_rack_flesh(_open), weapon_locker_flesh(_open)
  labs/props           labs_wall_lamp(_dead), _r mirrors, labs_wall_lamp_glow / _r_glow
  flesh/props          flesh_wall_lamp(_dead), _r mirrors, flesh_wall_lamp_glow / _r_glow
  caves/floor_silt     floor_silt_00..05, floor_silt_wear_00..01, floor_silt.json
  flesh/floor_boneplate floor_boneplate_00..05, floor_boneplate_wear_00..01, floor_boneplate.json
  labs/props           restraint_frame, instrument_tray

Glows follow the hand rule (soft alpha from the lit sprite, hot core fading out; theme_props.glow_of).
Floors are mean-matched like deck_plate / labs_grating and must pass tools/floor_check.py.

  python tools/theme_props_2.py [--only A B C D E]
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import deck_plate as dp  # noqa: E402
import props  # noqa: E402
import theme_props as tp1  # noqa: E402
import tile_project as tpj  # noqa: E402

WORLD = tp1.WORLD


def have(*names):
    missing = [n for n in names if not os.path.exists(tp1.sheet(n))]
    if missing:
        print("  skip: missing", ", ".join("aleph_%s.png" % m for m in missing))
    return not missing


def shrink_fit(obj, h, max_w):
    rgb, mask = obj
    H, W = mask.shape
    h = min(h, max(1, round(max_w * H / W)))
    return props.shrink_to(rgb, mask, h)


def wall_prop(folder, name, sheet_dead, sheet_lit, h, max_w, glow_args, drop=30):
    """Dead and lit states of a wall-mounted lamp, laid out like theme_props' wall_lamp: the floor
    anchor sits 16 px right of and `drop` px below the mounting plate, so the lamp hangs on the
    north-west wall face of the tile; _r mirrors hang on the north-east wall."""
    for state, sheet_name, out in (("dead", sheet_dead, name + "_dead"), ("lit", sheet_lit, name)):
        (obj,) = tp1.objects(sheet_name, close=6)
        im = shrink_fit(obj, h, max_w)
        al = np.asarray(im)[..., 3] > 0
        cols = np.nonzero(al.any(0))[0]
        rows = np.nonzero(al.any(1))[0]
        plate_left, plate_bottom = int(cols.min()), int(rows.max())
        anchor = (plate_left + 16, plate_bottom + drop)
        w, hh = im.size
        c = Image.new("RGBA", (w + 16, max(hh, anchor[1] + 1)))
        c.paste(im, (0, 0))
        tp1.meta_add(folder, out, c, anchor=anchor, extra={"note": "hangs on the wall to its north-west (tile - (1,0)); _r for tile - (0,1)"})
        tp1.meta_add(folder, out + "_r", c.transpose(Image.FLIP_LEFT_RIGHT), anchor=(c.size[0] - 1 - anchor[0], anchor[1]))
        if state == "lit":
            g = tp1.glow_of(c, *glow_args)
            g.save(os.path.join(folder, name + "_glow.png"))
            g.transpose(Image.FLIP_LEFT_RIGHT).save(os.path.join(folder, name + "_r_glow.png"))
            print("  glow:", name + "_glow.png", name + "_r_glow.png")


def suture_rim(rgb, al, dark, tint):
    """Darken the diamond rim so plate seams on the tile edges read at 1x (the texture's own seam
    is under half a pixel after projection). Neighbours overdraw 1 px, so rims meet as one line."""
    H, W = al.shape
    yy, xx = np.mgrid[:H, :W].astype(np.float32) + 0.5
    e = np.abs(xx - W / 2) / (W / 2) + np.abs(yy - H / 2) / (H / 2)   # 1.0 on the diamond edge
    k = np.clip((e - (1 - 2.2 / (H / 2))) / (2.2 / (H / 2)), 0, 1)[..., None] ** 1.5
    return rgb * (1 - dark * k) + np.array(tint, np.float32) * dark * k


def hairline_crack(rgb, al, rng):
    """A short dark crack across the plate (random walk), 1 px at 1x, over a soft low-frequency
    mottle (+-16%), so a reused plate is a new tile."""
    H, W = al.shape
    yy, xx = np.mgrid[:H, :W].astype(np.float32)
    mot = sum(np.sin(xx * rng.uniform(0.08, 0.18) + yy * rng.uniform(-0.3, 0.3) + rng.uniform(0, 6.3)) for _ in range(3)) / 3
    rgb = rgb * (1 + 0.16 * mot[..., None])
    x, y = rng.uniform(22, 30), rng.uniform(10, 14)
    ang = rng.uniform(-0.5, 0.5) + (0 if rng.integers(0, 2) else np.pi)
    for _ in range(26):
        xi, yi = int(x), int(y)
        if 0 <= yi < H and 0 <= xi < W and al[yi, xi] > 0.99:
            rgb[yi, xi] *= 0.55
        ang += rng.uniform(-0.45, 0.45)
        x += np.cos(ang); y += 0.5 * np.sin(ang)
    return rgb


def floor_from_texture(sheet_name, out_dir, prefix, tier, target, scale, snap, stain, seed=11,
                       fixed=False, suture=None):
    """6 plain variants (crops / rotations of the seamless texture) + 2 worn (a stain overlay),
    projected to 64x32 diamonds and mean-matched (plain on target, worn 2.5% darker).
    fixed: one orientation, offsets on whole tile steps only (no rot90/flip, so a domed plate's
    highlight stays put and the floor doesn't checker). suture: (dark, tint) rim darkening."""
    tex = tpj.load_tex(tp1.sheet(sheet_name))
    rng = np.random.default_rng(seed)
    os.makedirs(out_dir, exist_ok=True)
    tiles = []
    for i in range(8):
        worn = i >= 6
        if fixed:
            # the texture holds 2x2 plates and scale 0.5 puts one per tile: only 4 distinct cells
            # exist without rotating, so cycle them and crack plains 4-5 to keep 6 distinct
            cell = ((0, 0), (1, 0), (0, 1), (1, 1))[(i + (1 if worn else 0)) % 4]
            rgb, al = tpj.floor_tile(tex, rng, 1.0, scale, cell=cell)
            if i in (4, 5):
                rgb = hairline_crack(rgb, al, rng)
        else:
            rgb, al = tpj.floor_tile(tex, rng, 1.0, scale, snap)
        if suture:
            rgb = suture_rim(rgb, al, *suture)
        if worn:
            H, W = al.shape
            yy, xx = np.mgrid[:H, :W].astype(np.float32)
            cx, cy = rng.uniform(18, 46), rng.uniform(9, 23)
            nz = rng.random((H, W)).astype(np.float32)
            blob = np.clip(1.2 - np.hypot((xx - cx) / 2, yy - cy) / 9 + (nz - 0.5) * 0.6, 0, 1)
            rgb = rgb * (1 - 0.6 * blob[..., None]) + np.array(stain, np.float32) * 0.6 * blob[..., None]
        rgb = dp.match_mean(rgb, al, np.array(target, np.float32) / 255 * (0.975 if worn else 1.0))
        name = f"{prefix}_{i:02d}.png" if not worn else f"{prefix}_wear_{i - 6:02d}.png"
        tpj.to_png(rgb, al).save(os.path.join(out_dir, name))
        tiles.append({"file": name, "weight": 4 if worn else 10, "kind": "worn" if worn else "plain"})
    meta = {"w": 64, "h": 32, "anchor": [32, 16], "tier": tier,
            "_note": f"Second floor for {tier} (art director, phase 3): from ChatGPT sheet aleph_{sheet_name}.png via tile_project, mean-matched. Plain weight 10, worn 4.",
            "tiles": tiles, "files": [t["file"] for t in tiles]}
    json.dump(meta, open(os.path.join(out_dir, prefix + ".json"), "w"), indent=1)
    print("  floor:", os.path.relpath(out_dir, WORLD), len(tiles), "tiles")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=list("ABCDE"))
    a = ap.parse_args()
    cont = os.path.join(WORLD, "workings", "containers")
    labs = os.path.join(WORLD, "labs", "props")
    flesh = os.path.join(WORLD, "flesh", "props")

    if "A" in a.only:
        print("P3-A overgrown armoury")
        for look in ("cave", "flesh"):
            if not have(f"armoury_{look}_intact", f"armoury_{look}_looted"):
                continue
            for state, suffix in (("intact", ""), ("looted", "_open")):
                objs = tp1.objects(f"armoury_{look}_{state}")
                if len(objs) != 2:
                    print("  WARNING: expected 2 objects (suit, locker), got", len(objs)); continue
                suit, locker = objs
                # same heights as the colony set (56 / 50), so the overgrowth doesn't change the footprint
                tp1.meta_add(cont, f"suit_rack_{look}{suffix}", props.shrink_to(*suit, 56))
                tp1.meta_add(cont, f"weapon_locker_{look}{suffix}", props.shrink_to(*locker, 50))

    if "B" in a.only:
        print("P3-B Labs emergency strip lamp")
        if have("labslamp_dead", "labslamp_lit"):
            # ~24x16 (art_needs); cold white tube: glow test not warm
            wall_prop(labs, "labs_wall_lamp", "labslamp_dead", "labslamp_lit", 16, 26, (0.55, 0.95, False), drop=32)

    if "C" in a.only:
        print("P3-C Flesh lantern growth")
        if have("fleshlamp_dead", "fleshlamp_lit"):
            # ~24x32 (art_needs); pink-red fluid glow
            wall_prop(flesh, "flesh_wall_lamp", "fleshlamp_dead", "fleshlamp_lit", 30, 26, (0.38, 0.85, "pink"), drop=24)

    if "D" in a.only:
        print("P3-D second floors (Antechamber silt, Flesh bone plate)")
        if have("tex_silt"):
            # cave rock is (33,37,36); silt reads lighter and warmer, still dark
            floor_from_texture("tex_silt", os.path.join(WORLD, "caves", "floor_silt"), "floor_silt", "antechamber",
                               (46, 44, 38), 0.5, False, (0.10, 0.09, 0.07))
        if have("tex_boneplate"):
            # flesh floor is (39,16,17); bone plate is pale bone, kept dark; one plate per tile, fixed
            # orientation (rotations checkered the dome highlight), dark red-black sutures on the rim
            floor_from_texture("tex_boneplate", os.path.join(WORLD, "flesh", "floor_boneplate"), "floor_boneplate", "dreaming_flesh",
                               (46, 37, 33), 0.5, True, (0.22, 0.05, 0.06),
                               fixed=True, suture=(0.7, (0.10, 0.02, 0.02)))

    if "E" in a.only:
        print("P3-E vivisection restraint frame and instrument tray")
        if have("vivisection"):
            objs = tp1.objects("vivisection")
            if len(objs) != 2:
                print("  WARNING: expected 2 objects (frame, tray), got", len(objs))
            else:
                frame, tray = objs
                tp1.meta_add(labs, "restraint_frame", shrink_fit(frame, 52, 48))
                tp1.meta_add(labs, "instrument_tray", shrink_fit(tray, 30, 34))


if __name__ == "__main__":
    main()
