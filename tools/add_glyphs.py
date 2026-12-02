"""Adds the 12 glyph items (data/glyphs.json) to data/items.json: 1x1, family "glyph", ids matching
the icons in art/icons (aen_glyph ... zhae_glyph). drop_weight 0: glyphs drop through ItemGen.roll_glyph.
Rerunning replaces the glyph entries.

Usage: python tools/add_glyphs.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ITEMS = os.path.join(ROOT, "data", "items.json")
GLYPHS = os.path.join(ROOT, "data", "glyphs.json")


def main():
    items = json.load(open(ITEMS, encoding="utf8"))
    doc = json.load(open(GLYPHS, encoding="utf8"))
    for key in [k for k, v in items.items() if isinstance(v, dict) and v.get("family") == "glyph"]:
        del items[key]
    for i, g in enumerate(doc["glyphs"]):
        items[g["id"] + "_glyph"] = {
            "family": "glyph", "name": "%s Glyph" % g["name"], "glyph": g["id"], "glyph_index": i,
            "quality_level": g["min_level"], "drop_weight": 0, "value": 100 * (i + 1) * (i + 1), "size": [1, 1],
            "d1": "(none in D1; D2 rune)",
        }
    json.dump(items, open(ITEMS, "w", encoding="utf8"), indent="	", ensure_ascii=False)
    print("added %d glyphs" % len(doc["glyphs"]))


if __name__ == "__main__":
    main()
