"""Copies the finished art from the art workspace (art/concepts, which Godot ignores) into
art/game, which the game loads. Rerun after the art director changes anything.

  actors/<id>/       sprite sheets and <id>.json (one row per direction, D1 order)
  world/<tier>/...   floors, walls, doors, decals, banks, props (with their json)
  ui/                panels, HUD bar, vials, cursors, screen paintings
  fx/                effect strips and fx.json
  portraits/         townsfolk (dialogue) and class-select portraits

Only .png and .json files are copied; previews, GIFs and mock scenes stay behind.

Usage: python tools/copy_art.py
"""
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "art", "concepts")
DST = os.path.join(ROOT, "art", "game")
SKIP = ("mock_screen", "fx_contact", "_preview", "portraits_sheet", "check_", "_old")

# C1 (art director review 2026-12-04 section 4; Bayer chosen 2026-12-05): world folders whose
# PNGs reach the game quantized to the shared ramps (art/concepts/tools/c1_palette.json) with the
# texture-aware Bayer dither, always from the untouched source here, never re-quantized. Rolled
# out a tier at a time; glow layers stay as they are (emissive, soft alpha). Actor sheets get
# their own palette (base + character accents, c1_palette_actors.json).
C1_FOLDERS = ("workings", "labs", "caves", "flesh", "town", "ground_items")
C1_MODE = "bayer"
_c1 = {}


def _c1_load():
    if not _c1:
        sys.path.insert(0, os.path.join(SRC, "tools"))
        import ramp_palette as v1
        import ramp_palette_v2 as v2
        _c1["v2"] = v2
        _c1["pals"] = v2.load_palettes()
        _c1["pals"]["actors"] = v2.load_actor_palette()
        _c1["tier_of"] = v1.TIER_OF
    return _c1


def c1_tier(rel):
    """The C1 palette for a world-relative path, or None if its folder isn't rolled out."""
    parts = rel.replace("\\", "/").split("/")
    if parts[0] not in C1_FOLDERS or not rel.endswith(".png") or rel.endswith("_glow.png"):
        return None
    _c1_load()
    tier = _c1["tier_of"].get(parts[0])
    return _c1["pals"][tier] if tier else _c1["pals"]["base"]


def copy_c1(src, dst, pal, pal_file="c1_palette.json"):
    # Requantize when the source or the palette changed since the game copy was written.
    pal_time = os.path.getmtime(os.path.join(SRC, "tools", pal_file))
    if os.path.exists(dst) and os.path.getmtime(dst) > max(os.path.getmtime(src), pal_time):   # copy2 keeps the source time; a quantized copy is newer
        return 0
    _c1["v2"].quantize(src, dst, pal, C1_MODE)
    return 1


def copy(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst) or os.path.getsize(src) != os.path.getsize(dst):
        shutil.copy2(src, dst)
        return 1
    return 0


def copy_tree(src, dst):
    n = 0
    for folder, _, files in os.walk(src):
        for f in files:
            if not f.endswith((".png", ".json")) or any(s in f for s in SKIP):
                continue
            rel = os.path.relpath(os.path.join(folder, f), src)
            pal = c1_tier(rel) if dst.endswith("world") else None
            if pal is not None:
                n += copy_c1(os.path.join(folder, f), os.path.join(dst, rel), pal)
            else:
                n += copy(os.path.join(folder, f), os.path.join(dst, rel))
    return n


def main():
    n = 0
    actors = os.path.join(SRC, "actors")
    for actor in sorted(os.listdir(actors)):
        meta = os.path.join(actors, actor, actor + ".json")
        if not os.path.exists(meta):
            continue
        doc = json.load(open(meta, encoding="utf8"))
        n += copy(meta, os.path.join(DST, "actors", actor, actor + ".json"))
        files = [anim["file"] for anim in doc["anims"].values()]
        files += [f for layer in doc.get("gear", {}).values() for f in layer.values()]   # the hero's held gear layers
        for look in doc.get("looks", {}).values():                                        # and armour looks
            files += [anim["file"] for anim in look["anims"].values()]
            files += [f for layer in look.get("gear", {}).values() for f in layer.values()]
        for f in files:
            n += copy_c1(os.path.join(actors, actor, f), os.path.join(DST, "actors", actor, f),
                         _c1_load()["pals"]["actors"], "c1_palette_actors.json")
    n += copy_tree(os.path.join(SRC, "world"), os.path.join(DST, "world"))
    n += copy_tree(os.path.join(SRC, "ui"), os.path.join(DST, "ui"))
    n += copy_tree(os.path.join(SRC, "fx"), os.path.join(DST, "fx"))
    n += copy_tree(os.path.join(SRC, "town", "portraits"), os.path.join(DST, "portraits"))
    for cls in ("marine", "scout", "psion"):
        n += copy(os.path.join(SRC, "classes", cls + "_portrait.png"), os.path.join(DST, "portraits", cls + "_class.png"))
    for icon in ("gold_seal", "tesseract"):
        n += copy(os.path.join(SRC, "icons", icon + ".png"), os.path.join(ROOT, "art", "icons", icon + ".png"))
    print("copied %d files into art/game" % n)


if __name__ == "__main__":
    main()
