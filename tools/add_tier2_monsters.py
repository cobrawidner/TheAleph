"""Adds the Lamp-Eaters (Tier 1) and the Tier 2, 3 and 4 families to data/monsters.json.

Numbers come from DevilutionX monstdat.tsv (numbers only; names, families and colours are
SUBSTRATA's). monsters.json is hand-edited now, so this only adds or replaces the entries it
owns and leaves everything else alone. Rerunnable.

Two Tier 2 families copy D1 monsters that live at other depths in D1 (user ruling 2026-11-15,
"borrow same-depth D1"): the D1 behaviour is kept, the numbers come from the D1 monster living at
levels 4-9.
  - Security Drones: skeleton-archer AI, numbers from the goat archer line (Flesh to Night Clan
    bows), shots are arc.
  - Pale Researchers: Counselor AI (teleport, spells by intelligence, a flash when cornered),
    numbers from the goat melee line, so their spells hit for goat-melee damage.

Usage: python tools/add_tier2_monsters.py <folder with monstdat.tsv>
"""
import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "monsters.json")

# (D1 row, SUBSTRATA id, name, family, AI, colour, body scale, extras)
SPINE = {"speed": 16, "range": 20, "color": "#d8c8a0"}
DRONE = {"speed": 16, "range": 20, "color": "#80b0ff", "element": "arc"}
# D1 CounselorAi picks its missile by intelligence: Firebolt, Charged Bolt, Lightning, Fireball.
SPELLS = [
    {"speed": 16, "range": 20, "color": "#ff8030", "element": "thermal", "magic": True},
    {"speed": 8, "range": 20, "color": "#a0c8ff", "element": "arc", "magic": True},
    {"speed": 32, "range": 20, "color": "#d0e0ff", "element": "arc", "magic": True},
    {"speed": 16, "range": 20, "color": "#ff6020", "element": "thermal", "magic": True, "splash": 1},
]
ROWS = [
    ("MT_NSCAV", "lamp_eater", "Lamp-Eater", "lamp_eaters", "scavenger", "#8a7a58", 0.8, {}),
    ("MT_BSCAV", "wick_gnawer", "Wick Gnawer", "lamp_eaters", "scavenger", "#7a8a50", 0.82, {}),
    ("MT_WSCAV", "shadow_eater", "Shadow Eater", "lamp_eaters", "scavenger", "#4a4652", 0.84, {}),
    ("MT_YSCAV", "bone_grinder", "Bone Grinder", "lamp_eaters", "scavenger", "#b0a070", 0.86, {}),
    ("MT_SNEAK", "cryo_revenant", "Cryo-Revenant", "cryo_revenants", "sneak", "#a8c8d8", 1.0, {}),
    ("MT_STALKER", "frost_stalker", "Frost Stalker", "cryo_revenants", "sneak", "#88b0c8", 1.0, {}),
    ("MT_UNSEEN", "unseen", "Unseen", "cryo_revenants", "sneak", "#c8d8e0", 1.02, {}),
    ("MT_ILLWEAV", "rime_weaver", "Rime Weaver", "cryo_revenants", "sneak", "#e0e8f0", 1.04, {}),
    ("MT_NGOATMC", "specimen", "Specimen", "specimens", "goat_melee", "#b89a88", 1.05, {}),
    ("MT_BGOATMC", "grafted_specimen", "Grafted Specimen", "specimens", "goat_melee", "#8a8e78", 1.07, {}),
    ("MT_RGOATMC", "burnt_specimen", "Burnt Specimen", "specimens", "goat_melee", "#a85a3a", 1.08, {}),
    ("MT_GGOATMC", "night_specimen", "Night Specimen", "specimens", "goat_melee", "#3e4a40", 1.1, {}),
    ("MT_NGOATBW", "spine_specimen", "Spine Specimen", "specimens", "goat_ranged", "#c0a890", 1.0, {"missile": SPINE}),
    ("MT_BGOATBW", "grafted_spitter", "Grafted Spitter", "specimens", "goat_ranged", "#90967e", 1.0, {"missile": SPINE}),
    ("MT_RGOATBW", "burnt_spitter", "Burnt Spitter", "specimens", "goat_ranged", "#b06440", 1.02, {"missile": SPINE}),
    ("MT_GGOATBW", "night_spitter", "Night Spitter", "specimens", "goat_ranged", "#465248", 1.04, {"missile": SPINE}),
    ("MT_NGOATBW", "security_drone", "Security Drone", "security_drones", "skeleton_ranged", "#b8c0c8", 0.75, {"missile": DRONE, "d1_ai": "SkeletonRanged"}),
    ("MT_BGOATBW", "sentry_drone", "Sentry Drone", "security_drones", "skeleton_ranged", "#98a8b8", 0.77, {"missile": DRONE, "d1_ai": "SkeletonRanged"}),
    ("MT_RGOATBW", "riot_drone", "Riot Drone", "security_drones", "skeleton_ranged", "#c0a070", 0.79, {"missile": DRONE, "d1_ai": "SkeletonRanged"}),
    ("MT_GGOATBW", "watch_drone", "Night-Watch Drone", "security_drones", "skeleton_ranged", "#505868", 0.81, {"missile": DRONE, "d1_ai": "SkeletonRanged"}),
    ("MT_NGOATMC", "pale_researcher", "Pale Researcher", "pale_researchers", "counselor", "#e0dcd0", 0.95, {"d1_ai": "Counselor"}),
    ("MT_BGOATMC", "pale_analyst", "Pale Analyst", "pale_researchers", "counselor", "#d0d8d8", 0.95, {"d1_ai": "Counselor"}),
    ("MT_RGOATMC", "pale_doctor", "Pale Doctor", "pale_researchers", "counselor", "#e8d0c0", 0.97, {"d1_ai": "Counselor"}),
    ("MT_GGOATMC", "pale_director", "Pale Director", "pale_researchers", "counselor", "#c8c0d8", 0.99, {"d1_ai": "Counselor"}),
]
# Tier 3 (the Antechamber). These D1 monsters live at exactly these depths in D1, so their
# numbers need no borrowing.
MAGMA = {"speed": 16, "range": 20, "color": "#ff7030", "element": "thermal", "magic": True}
ACID = {"speed": 16, "range": 20, "color": "#90e040", "element": "void", "magic": True}
ROWS += [
    ("MT_WINGED", "choir_acolyte", "Choir Acolyte", "choir_acolytes", "gargoyle", "#8a8078", 1.05, {}),
    ("MT_GARGOYLE", "choir_penitent", "Choir Penitent", "choir_acolytes", "gargoyle", "#706a76", 1.08, {}),
    ("MT_BLOODCLW", "blood_penitent", "Blood Penitent", "choir_acolytes", "gargoyle", "#8a4a44", 1.1, {}),
    ("MT_DEATHW", "choir_elder", "Choir Elder", "choir_acolytes", "gargoyle", "#c0b8a8", 1.12, {}),
    ("MT_NMAGMA", "choir_chanter", "Choir Chanter", "choir_acolytes", "ranged_avoidance", "#a06048", 1.1, {"missile": MAGMA}),
    ("MT_YMAGMA", "ember_chanter", "Ember Chanter", "choir_acolytes", "ranged_avoidance", "#c07040", 1.1, {"missile": MAGMA}),
    ("MT_BMAGMA", "ash_chanter", "Ash Chanter", "choir_acolytes", "ranged_avoidance", "#605a5a", 1.12, {"missile": MAGMA}),
    ("MT_WMAGMA", "high_chanter", "High Chanter", "choir_acolytes", "ranged_avoidance", "#d0a070", 1.14, {"missile": MAGMA}),
    ("MT_NACID", "deep_one", "Deep One", "deep_ones", "ranged_avoidance", "#4a7a6a", 1.0, {"missile": ACID, "less_missiles": True}),
    ("MT_RACID", "deep_spitter", "Deep Spitter", "deep_ones", "ranged_avoidance", "#6a8a4a", 1.02, {"missile": ACID, "less_missiles": True}),
    ("MT_BACID", "deep_matriarch", "Deep Matriarch", "deep_ones", "ranged_avoidance", "#3a4a5a", 1.06, {"missile": ACID, "less_missiles": True}),
    ("MT_HORNED", "geometry_wraith", "Geometry Wraith", "geometry_wraiths", "rhino", "#9a90b0", 1.1, {}),
    ("MT_MUDRUN", "angle_wraith", "Angle Wraith", "geometry_wraiths", "rhino", "#7a7090", 1.12, {}),
    ("MT_FROSTC", "fractal_wraith", "Fractal Wraith", "geometry_wraiths", "rhino", "#b0c8e0", 1.14, {}),
    ("MT_OBLORD", "null_wraith", "Null Wraith", "geometry_wraiths", "rhino", "#30283a", 1.16, {}),
]
# Tier 4 (the Dreaming Flesh): D1's Hell monsters, at their own depths.
# D1 SuccubusAi is AiRanged with the BloodStar (a magic missile): the GDD's "ranged void projectiles".
BLOODSTAR = {"speed": 16, "range": 20, "color": "#c040ff", "element": "void", "magic": True}
ROWS += [
    ("MT_NBLACK", "dream_knight", "Dream Knight", "dream_knights", "skeleton", "#3a2a3e", 1.2, {}),
    ("MT_RTBLACK", "dread_knight", "Dread Knight", "dream_knights", "skeleton", "#5a2028", 1.22, {}),
    ("MT_BTBLACK", "steel_dreamer", "Steel Dreamer", "dream_knights", "skeleton", "#4a5a6a", 1.24, {}),
    ("MT_RBLACK", "blood_dreamer", "Blood Dreamer", "dream_knights", "skeleton", "#7a1820", 1.26, {}),
    ("MT_COUNSLR", "outer_hierophant", "Outer Hierophant", "outer_hierophants", "counselor", "#b8a0c8", 1.0, {"d1_ai": "Counselor"}),
    ("MT_MAGISTR", "hierophant_magistrate", "Hierophant Magistrate", "outer_hierophants", "counselor", "#a07898", 1.02, {"d1_ai": "Counselor"}),
    ("MT_CABALIST", "hierophant_cabalist", "Hierophant Cabalist", "outer_hierophants", "counselor", "#8a8a5a", 1.04, {"d1_ai": "Counselor"}),
    ("MT_ADVOCATE", "hierophant_advocate", "Hierophant Advocate", "outer_hierophants", "counselor", "#3a2e40", 1.06, {"d1_ai": "Counselor"}),
    ("MT_SUCCUBUS", "spawn_of_the_sleeper", "Spawn of the Sleeper", "sleeper_spawn", "goat_ranged", "#c07890", 1.0, {"missile": BLOODSTAR, "d1_ai": "Succubus (AiRanged)"}),
    ("MT_SNOWWICH", "pale_spawn", "Pale Spawn", "sleeper_spawn", "goat_ranged", "#c8d0e8", 1.0, {"missile": dict(BLOODSTAR, color="#80a0ff"), "d1_ai": "Succubus (AiRanged)"}),
    ("MT_HLSPWN", "deep_spawn", "Deep Spawn", "sleeper_spawn", "goat_ranged", "#8a3048", 1.02, {"missile": dict(BLOODSTAR, color="#ff4060"), "d1_ai": "Succubus (AiRanged)"}),
    ("MT_SOLBRNR", "soul_eater_spawn", "Soul-Eater Spawn", "sleeper_spawn", "goat_ranged", "#2a1a30", 1.04, {"missile": dict(BLOODSTAR, color="#ffd040"), "d1_ai": "Succubus (AiRanged)"}),
]
CLASS = {"Undead": "undead", "Animal": "animal", "Demon": "demon"}


def elements(flags):
    imm, res = [], []
    for f in filter(None, flags.split(",")):
        kind, element = f.split("_", 1)
        name = {"MAGIC": "void", "FIRE": "thermal", "LIGHTNING": "arc", "ACID": "acid"}[element]
        (imm if kind == "IMMUNE" else res).append(name)
    return imm, res


def main():
    dvx = sys.argv[1]
    d1 = {r["_monster_id"]: r for r in csv.DictReader(open(os.path.join(dvx, "monstdat.tsv"), encoding="utf8"), delimiter="\t")}
    doc = json.load(open(OUT, encoding="utf8"))
    for d1_id, key, name, family, ai, color, scale, extras in ROWS:
        r = d1[d1_id]
        frames = [int(x) for x in r["frames[6]"].split(",")]
        rates = [int(x) for x in r["rate[6]"].split(",")]
        imm, res = elements(r["resistance"])
        flags = [f for f in r["abilityFlags"].split(",") if f]
        e = {
            "name": name, "family": family, "ai": ai, "monster_class": CLASS[r["monsterClass"]],
            "min_dlvl": int(r["minDunLvl"]), "max_dlvl": int(r["maxDunLvl"]), "level": int(r["level"]),
            "life_min": int(r["hitPointsMinimum"]), "life_max": int(r["hitPointsMaximum"]),
            "armor_class": int(r["armorClass"]), "to_hit": int(r["toHit"]),
            "min_damage": int(r["minDamage"]), "max_damage": int(r["maxDamage"]),
            "xp": int(r["exp"]), "intelligence": int(r["intelligence"]), "image": int(r["image"]),
            "stand_ticks": frames[0] * rates[0], "walk_ticks": frames[1] * rates[1],
            "attack_ticks": frames[2] * rates[2], "attack_action_tick": int(r["animFrameNum"]),
            "hit_recovery_ticks": frames[3] * rates[3], "death_ticks": frames[4] * rates[4],
            "immunities": imm, "resistances": res, "color": color, "body_scale": scale, "d1": r["name"],
        }
        if int(r["toHitSpecial"]) > 0:
            e["special"] = {"to_hit": int(r["toHitSpecial"]), "min_damage": int(r["minDamageSpecial"]),
                            "max_damage": int(r["maxDamageSpecial"]), "ticks": frames[5] * rates[5]}
        if "CAN_OPEN_DOOR" in flags:
            e["opens_doors"] = True
        if "HIDDEN" in flags:
            e["hidden"] = True
        if ai == "counselor":
            e["missile"] = dict(SPELLS[min(e["intelligence"], 3)])
        e.update(extras)
        doc[key] = e
    json.dump(doc, open(OUT, "w", encoding="utf8"), indent="\t", ensure_ascii=False)
    print("added %d monsters" % len(ROWS))


if __name__ == "__main__":
    main()
