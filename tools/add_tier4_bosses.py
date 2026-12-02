"""Adds the Tier 4 bosses to data/monsters.json: Dr. Ilse Varga (D1 Lazarus), her two Spawn
(D1 Red Vex and Black Jade) and the Sleeper's Avatar (D1 Diablo).

Numbers from DevilutionX monstdat.tsv / unique_monstdat.tsv (numbers only):
  - a unique with mlevel 0 (Lazarus and his succubi) gets the base type's level + 5 and twice its
    experience (PrepareUniqueMonst); its own life, intelligence, damage and resistances;
  - Diablo is a plain monster type (MT_DIABLO), not a unique: his row as it stands.
The GDD has Varga cast void patterns, so her bolt is the Counselor intelligence-3 spell (D1 Fireball)
in the void element. The Avatar's "void beam" is D1's Diablo Apocalypse: 40 damage at the player's
tile when it has a clear line, unblockable.

Usage: python tools/add_tier4_bosses.py <folder with monstdat.tsv>
"""
import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "monsters.json")


def ticks(r, i):
    return int(r["frames[6]"].split(",")[i]) * int(r["rate[6]"].split(",")[i])


def base_entry(r):
    return {
        "family": "bosses", "monster_class": "demon", "min_dlvl": 0, "max_dlvl": 0,
        "armor_class": int(r["armorClass"]), "to_hit": int(r["toHit"]), "image": 0,
        "stand_ticks": ticks(r, 0), "walk_ticks": ticks(r, 1), "attack_ticks": ticks(r, 2),
        "attack_action_tick": int(r["animFrameNum"]), "hit_recovery_ticks": ticks(r, 3),
        "death_ticks": ticks(r, 4), "opens_doors": True, "unique": True,
    }


def main():
    d1 = {r["_monster_id"]: r for r in csv.DictReader(open(os.path.join(sys.argv[1], "monstdat.tsv"), encoding="utf8"), delimiter="\t")}
    doc = json.load(open(OUT, encoding="utf8"))
    adv, spawn, diablo = d1["MT_ADVOCATE"], d1["MT_HLSPWN"], d1["MT_DIABLO"]

    varga = base_entry(adv)
    varga.update({
        "name": "Dr. Ilse Varga", "ai": "counselor", "level": int(adv["level"]) + 5, "xp": 2 * int(adv["exp"]),
        "life_min": 600, "life_max": 600, "min_damage": 30, "max_damage": 50, "intelligence": 3,
        "immunities": ["void"], "resistances": ["thermal", "arc"],
        "missile": {"speed": 16, "range": 20, "color": "#a040ff", "element": "void", "magic": True, "splash": 1},
        "color": "#d8d0c8", "body_scale": 1.05, "line_seen": "varga_seen",
        "d1": "Arch-Bishop Lazarus (unique Advocate, Lazarus AI = Counselor once he has spoken)",
    })
    doc["varga"] = varga
    for key, name, imm, res, color in (
            ("sister_open_eye", "Sister of the Open Eye", ["void"], ["thermal"], "#c02848"),
            ("sister_shut_eye", "Sister of the Shut Eye", ["void"], ["arc"], "#20302a")):
        e = base_entry(spawn)
        e.update({
            "name": name, "ai": "goat_ranged", "level": int(spawn["level"]) + 5, "xp": 2 * int(spawn["exp"]),
            "life_min": 400, "life_max": 400, "min_damage": 30, "max_damage": 50, "intelligence": 3,
            "immunities": imm, "resistances": res,
            "missile": {"speed": 16, "range": 20, "color": "#ff4060", "element": "void", "magic": True},
            "color": color, "body_scale": 1.1,
            "d1": "Red Vex / Black Jade (unique Hell Spawn, LazarusSuccubus AI = AiRanged)",
        })
        doc[key] = e

    avatar = base_entry(diablo)
    avatar.update({
        "name": "The Sleeper's Avatar", "ai": "ranged_avoidance", "level": int(diablo["level"]), "xp": int(diablo["exp"]),
        "life_min": int(diablo["hitPointsMinimum"]), "life_max": int(diablo["hitPointsMaximum"]),
        "min_damage": int(diablo["minDamage"]), "max_damage": int(diablo["maxDamage"]),
        "intelligence": int(diablo["intelligence"]),
        "immunities": ["void"], "resistances": ["thermal", "arc"],
        "special_ticks": ticks(diablo, 5), "void_beam": 40, "knockback": True, "stasis_immune": True,
        "color": "#6a1830", "body_scale": 1.9,
        "d1": "The Dark Lord (MT_DIABLO): AiRangedAvoidance with DiabloApocalypse (40), knockback",
    })
    doc["avatar"] = avatar
    json.dump(doc, open(OUT, "w", encoding="utf8"), indent="\t", ensure_ascii=False)
    print("added the Tier 4 bosses")


if __name__ == "__main__":
    main()
