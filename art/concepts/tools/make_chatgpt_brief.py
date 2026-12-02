# Builds the ChatGPT brief and per-sheet requests from ITEM_LIST.txt and data/items.json.
import json, re, sys, os
root = sys.argv[1]
art = os.path.join(root, "art", "concepts")
items = json.load(open(os.path.join(root, "data", "items.json"), encoding="utf8"))
by_name = {v["name"].lower(): tuple(v["size"]) for k, v in items.items() if not k.startswith("_") and "size" in v}

lines = open(os.path.join(art, "ITEM_LIST.txt"), encoding="utf8").read().splitlines()
groups = []  # (group title, [(name, desc)])
for line in lines[1:]:
    m = re.match(r"\s+\d+\.\s+(.*?)\s+-\s+(.*?)(\s+\[D1:.*\])?$", line)
    if m:
        groups[-1][1].append((m.group(1).strip(), m.group(2).strip()))
    elif line.strip() and not line.startswith(" ") and re.match(r"^[A-Z][^.]*\(\d+\)$", line.strip()):
        groups.append((line.strip(), []))

def size_of(name):
    n = name.lower()
    base = re.sub(r"^unique\s+", "", n)
    base = re.sub(r"\s*\d+$", "", base)
    for key in (n, base):
        if key in by_name:
            return by_name[key]
    if "data-core" in n:
        return (2, 2)
    return (1, 1)

def slug(name):
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")

def clean(desc):
    # Uniques: the list's note to the artist, said plainly.
    if desc.startswith("This gets assigned to a unique version"):
        return "unique version of the base item, with the same silhouette but stranger and more out of its time" + (" (a second, different take)" if "version 2" in desc else "")
    return desc

STYLE = ("Inventory icons for a dark sci-fi horror action RPG, in the style of late-1990s pre-rendered PC game inventory art "
         "(think the inventory icons of classic isometric ARPGs from 1996-2000). Each object is painterly but realistic, seen in a slight "
         "three-quarter view, lit from the upper left with a faint cool rim light, with believable worn materials (pitted metal, scuffed "
         "polymer, grimy cloth, rust, dried blood), a full range of values from deep black to small hard highlights, and a muted, "
         "desaturated palette. The mood is grim cosmic horror: gear from a doomed mining colony on a moon, slowly being changed by "
         "something ancient sleeping underground that has collected objects from many eras, so deeper, rarer items look stranger and "
         "less human or less of their time. Nothing cartoonish, cute or anime. No text, lettering, logos, borders, frames, UI or scenery.")

FORMAT = ("Format: every image is a sheet of several separate objects in one row, left to right in the order I list them, each object "
          "whole and centred in its own slot, with generous pure-black space between objects and around the edges, so each one can be cut "
          "out cleanly. Objects must not touch or overlap. The background is flat pure black (#000000) with no gradient, floor or shadow. "
          "Every object will be shrunk to a tiny inventory icon (29 pixels per inventory cell: a 1x1 item becomes 29x29 pixels, 1x3 becomes "
          "29x87, 2x2 becomes 58x58, 2x3 becomes 58x87), so each needs a bold, instantly readable silhouette and strong contrast, and should "
          "fill its slot in that exact width-to-height ratio. I will tell you the cell size of each sheet.")

out = ["# ChatGPT brief: SUBSTRATA inventory icons", "",
       "Message 1 sets up the style, the format and the full item list. Then send each sheet request in order.",
       "Save each sheet as `art/concepts/chatgpt/sheets/<sheet id>.png`; the art agent cuts it into `<slug>.png` in the order listed.", "",
       "## Message 1 (setup)", "", "> " + STYLE, ">", "> " + FORMAT, ">",
       "> Here is the full list of items I need icons for, so you know the whole set. Don't make any images yet; reply only \"ready\" and I'll ask for one sheet at a time.", ">"]
for title, entries in groups:
    out.append("> **%s**" % title)
    for name, desc in entries:
        w, h = size_of(name)
        out.append("> - %s (%dx%d cells): %s" % (name, w, h, clean(desc)))
out += ["", "## Sheet requests", ""]
plan = []
sheet_no = 0
GRADES = ["chipped", "flawed", "plain (no prefix)", "perfect", "cosmic"]
for title, entries in groups:
    if title.startswith("Shards"):
        # One sheet per shard: its five grades, rising in size, cut and brightness.
        for name, desc in entries:
            sheet_no += 1
            sid = "sheet_%02d" % sheet_no
            req = ("Sheet %d: 5 objects in one row, left to right, each square, 1x1 inventory cell: the five grades of the %s (%s), "
                   "from worst to best: %s. Each grade is clearly bigger, better cut and brighter than the one before; the chipped one is "
                   "small, broken and dull, the cosmic one is large, flawless and holds a tiny starfield inside. Same style and format as "
                   "before, pure black background, nothing touching.") % (sheet_no, name, desc, ", ".join(GRADES))
            base = slug(name)
            slugs = ["chipped_" + base, "flawed_" + base, base, "perfect_" + base, "cosmic_" + base]
            out += ["### %s (%s, 1x1)" % (sid, title), "", "> " + req, "", "Slugs, left to right: " + ", ".join("`%s`" % x for x in slugs), ""]
            plan.append({"sheet": sid, "cells": [1, 1], "slugs": slugs, "names": [name + " (" + g + ")" for g in GRADES]})
        continue
    by_size = {}
    for name, desc in entries:
        by_size.setdefault(size_of(name), []).append((name, desc))
    for size, members in by_size.items():
        per = 3 if size in ((2, 3), (1, 3)) and size == (2, 3) else 4
        for i in range(0, len(members), per):
            chunk = members[i:i + per]
            sheet_no += 1
            sid = "sheet_%02d" % sheet_no
            w, h = size
            shape = {(1, 1): "square", (2, 2): "square", (2, 3): "portrait (2 wide by 3 tall)", (1, 3): "tall and narrow (1 wide by 3 tall)", (1, 2): "tall (1 wide by 2 tall)"}.get(size, "%dx%d" % size)
            req = "Sheet %d: %d object%s in one row, left to right, each %s, %dx%d inventory cells: " % (sheet_no, len(chunk), "" if len(chunk) == 1 else "s", shape, w, h)
            req += "; ".join("(%d) %s, %s" % (j + 1, n, clean(d)) for j, (n, d) in enumerate(chunk)) + ". Same style and format as before, pure black background, nothing touching."
            out += ["### %s (%s, %dx%d)" % (sid, title, w, h), "", "> " + req, "", "Slugs, left to right: " + ", ".join("`%s`" % slug(n) for n, d in chunk), ""]
            plan.append({"sheet": sid, "cells": [w, h], "slugs": [slug(n) for n, d in chunk], "names": [n for n, d in chunk]})
os.makedirs(os.path.join(art, "chatgpt", "sheets"), exist_ok=True)
open(os.path.join(art, "chatgpt", "brief.md"), "w", encoding="utf8").write("\n".join(out) + "\n")
json.dump(plan, open(os.path.join(art, "chatgpt", "sheets.json"), "w", encoding="utf8"), indent=1)
print(sheet_no, "sheets,", sum(len(p["slugs"]) for p in plan), "items")
