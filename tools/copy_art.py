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

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "art", "concepts")
DST = os.path.join(ROOT, "art", "game")
SKIP = ("mock_screen", "fx_contact", "_preview", "portraits_sheet", "check_", "_old")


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
        for anim in doc["anims"].values():
            n += copy(os.path.join(actors, actor, anim["file"]), os.path.join(DST, "actors", actor, anim["file"]))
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
