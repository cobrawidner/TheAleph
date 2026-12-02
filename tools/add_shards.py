"""Adds the 35 shard items (7 types x 5 grades, data/shards.json) to data/items.json.

Each is a 1x1 item of family "shard" with its type and grade; ids match the icons in art/icons
(chipped_ember_shard, flawed_ember_shard, ember_shard, perfect_ember_shard, cosmic_ember_shard).
drop_weight is 0: shards drop through their own roll (ItemGen.roll_shard), not the base pool.
Rerunning replaces the shard entries and leaves everything else alone.

Usage: python tools/add_shards.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ITEMS = os.path.join(ROOT, "data", "items.json")
SHARDS = os.path.join(ROOT, "data", "shards.json")


def main():
    items = json.load(open(ITEMS, encoding="utf8"))
    shards = json.load(open(SHARDS, encoding="utf8"))
    for key in [k for k, v in items.items() if isinstance(v, dict) and v.get("family") == "shard"]:
        del items[key]
    for type_id, t in shards["types"].items():
        for grade_index, g in enumerate(shards["grades"]):
            name = ("%s %s Shard" % (g["name"], t["name"])).strip()
            items[g["prefix"] + type_id + "_shard"] = {
                "family": "shard", "name": name, "shard_type": type_id, "grade": grade_index,
                "quality_level": g["quality_level"], "drop_weight": 0, "value": g["value"], "size": [1, 1],
                "d1": "(none in D1; D2 %s gem)" % t["d2"].split(",")[0].split(" (")[0].split(" weapon")[0],
            }
    json.dump(items, open(ITEMS, "w", encoding="utf8"), indent="\t", ensure_ascii=False)
    print("added %d shards" % (len(shards["types"]) * len(shards["grades"])))


if __name__ == "__main__":
    main()
