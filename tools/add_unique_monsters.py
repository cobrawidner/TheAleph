"""Adds D1's random unique monsters (the named ones with packs) to data/monsters.json.

D1 rules (DevilutionX PlaceUniqueMonsters / PrepareUniqueMonst / Monster::level, exp):
  - each unique lives on one dungeon level (its mlevel) and only appears if its base monster type
    was picked for that level;
  - its own life, AI, intelligence, damage and resistances; custom to-hit and armour if set;
  - level = 2 x mlevel, experience = 2 x the base type's;
  - a pack of 8 of its base type around it if it has one ("leashed" packs stay within 4 tiles and
    wake together), each minion with double life and the leader's intelligence;
  - always drops an item (see ItemGen.roll_unique_drop).
Only numbers come from D1. Names are SUBSTRATA's. Uniques whose base family isn't in the game yet
(bats, gargoyles, acid beasts, overlords, magma demons, storm demons...) wait for later tiers.
D1 AIs we don't have yet (Bat, Storm) fall back to the base type's AI.

Usage: python tools/add_unique_monsters.py <folder with unique_monstdat.tsv>
"""
import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "monsters.json")

BASE = {
    "MT_NZOMBIE": "husk", "MT_BZOMBIE": "gaunt_husk", "MT_GZOMBIE": "swollen_husk", "MT_YZOMBIE": "black_husk",
    "MT_RFALLSP": "scuttler", "MT_DFALLSP": "brood_scuttler", "MT_YFALLSP": "red_scuttler", "MT_BFALLSP": "dark_scuttler",
    "MT_RFALLSD": "snapper", "MT_DFALLSD": "brood_snapper", "MT_YFALLSD": "red_snapper", "MT_BFALLSD": "dark_snapper",
    "MT_WSKELAX": "drill_thrall", "MT_TSKELAX": "corpse_thrall", "MT_RSKELAX": "scorched_thrall", "MT_XSKELAX": "dread_thrall",
    "MT_WSKELBW": "charge_thrall", "MT_TSKELBW": "corpse_charger", "MT_RSKELBW": "scorched_charger", "MT_XSKELBW": "dread_charger",
    "MT_WSKELSD": "thrall_overseer", "MT_TSKELSD": "corpse_overseer", "MT_RSKELSD": "scorched_overseer", "MT_XSKELSD": "dread_overseer",
    "MT_NSCAV": "lamp_eater", "MT_BSCAV": "wick_gnawer", "MT_WSCAV": "shadow_eater", "MT_YSCAV": "bone_grinder",
    "MT_SNEAK": "cryo_revenant", "MT_STALKER": "frost_stalker", "MT_UNSEEN": "unseen", "MT_ILLWEAV": "rime_weaver",
    "MT_NGOATMC": "specimen", "MT_BGOATMC": "grafted_specimen", "MT_RGOATMC": "burnt_specimen", "MT_GGOATMC": "night_specimen",
    "MT_WINGED": "choir_acolyte", "MT_GARGOYLE": "choir_penitent", "MT_BLOODCLW": "blood_penitent", "MT_DEATHW": "choir_elder",
    "MT_NMAGMA": "choir_chanter", "MT_YMAGMA": "ember_chanter", "MT_BMAGMA": "ash_chanter", "MT_WMAGMA": "high_chanter",
    "MT_NACID": "deep_one", "MT_RACID": "deep_spitter", "MT_BACID": "deep_matriarch",
    "MT_HORNED": "geometry_wraith", "MT_MUDRUN": "angle_wraith", "MT_FROSTC": "fractal_wraith", "MT_OBLORD": "null_wraith",
    "MT_NBLACK": "dream_knight", "MT_RTBLACK": "dread_knight", "MT_BTBLACK": "steel_dreamer", "MT_RBLACK": "blood_dreamer",
    "MT_COUNSLR": "outer_hierophant", "MT_MAGISTR": "hierophant_magistrate", "MT_CABALIST": "hierophant_cabalist", "MT_ADVOCATE": "hierophant_advocate",
    "MT_SUCCUBUS": "spawn_of_the_sleeper", "MT_SNOWWICH": "pale_spawn", "MT_HLSPWN": "deep_spawn", "MT_SOLBRNR": "soul_eater_spawn",
    "MT_NGOATBW": "spine_specimen", "MT_BGOATBW": "grafted_spitter", "MT_RGOATBW": "burnt_spitter", "MT_GGOATBW": "night_spitter",
}
# D1 unique -> (SUBSTRATA id, name, colour)
NAMES = {
    "Bonehead Keenaxe": ("pickhead_varro", "Pickhead Varro", "#e0d0a0"),
    "Bladeskin the Slasher": ("snipjaw", "Snipjaw", "#d08050"),
    "Soulpus": ("weepsore", "Weepsore", "#90a070"),
    "Pukerat the Unclean": ("rustlung", "Rustlung the Filthy", "#a07040"),
    "Boneripper": ("drillbit", "Drillbit", "#f0e0c0"),
    "Rotfeast the Hungry": ("patchwork_pell", "Patchwork Pell", "#b0a080"),
    "Gutshank the Quick": ("quickgut", "Quickgut", "#c09060"),
    "Brokenhead Bangshield": ("shift_boss_krell", "Shift Boss Krell", "#d8c890"),
    "Bongo": ("big_clatter", "Big Clatter", "#c04030"),
    "Rotcarnage": ("graveshift", "Graveshift", "#8a8a70"),
    "Shadowbite": ("wickbiter", "Wickbiter", "#a09060"),
    "Deadeye": ("fuse", "Fuse", "#f0d070"),
    "Madeye the Dead": ("scorchface", "Scorchface", "#e09050"),
    "El Chupacabras": ("the_shaft_drinker", "The Shaft Drinker", "#90a050"),
    "Skullfire": ("blastcap", "Blastcap", "#f0a040"),
    "Warpskull": ("frostblink", "Frostblink", "#c0e0f0"),
    "Goretongue": ("bloatmouth", "Bloatmouth", "#80a060"),
    "Pulsecrawler": ("humcrawler", "Humcrawler", "#6a6080"),
    "Spineeater": ("spinegrinder", "Spinegrinder", "#d0c080"),
    "Blackash the Burning": ("cinder_mallory", "Cinder Mallory", "#e07030"),
    "Shadowcrow": ("quietclaw", "Quietclaw", "#505070"),
    "Bloodskin Darkbow": ("subject_fourteen", "Subject Fourteen", "#d0b0a0"),
    "Shadowdrinker": ("overseer_null", "Overseer Null", "#a098c0"),
    "Hazeshifter": ("the_thawed_man", "The Thawed Man", "#e0f0ff"),
    "Bloodgutter": ("subject_thirty_one", "Subject Thirty-One", "#c06040"),
    "Deathshade Fleshmaul": ("the_fleshmason", "The Fleshmason", "#a0a088"),
    "Blightfire": ("specimen_ignis", "Specimen Ignis", "#f08040"),
    "Gorestone": ("thornspitter", "Thornspitter", "#607060"),
    "Blighthorn Steelmace": ("steelgraft", "Steelgraft", "#8090a0"),
    "Nightwing the Cold": ("the_cold_choir", "The Cold Choir", "#a0b0c8"),
    "Bronzefist Firestone": ("cantor_brass", "Cantor Brass", "#c09040"),
    "Firewound the Grim": ("the_burning_hymn", "The Burning Hymn", "#e06030"),
    "Deathspit": ("brine_mother", "Brine Mother", "#5a8a6a"),
    "Chaoshowler": ("the_drowned_voice", "The Drowned Voice", "#80a070"),
    "Breakspine": ("the_obtuse_angle", "The Obtuse Angle", "#8a80a0"),
    "Goldblight of the Flame": ("gilded_penitent", "The Gilded Penitent", "#d0a040"),
    "Blackstorm": ("the_last_corner", "The Last Corner", "#28202e"),
    "Plaguewrath": ("the_tide_that_waits", "The Tide That Waits", "#5a7a50"),
    "Bluehorn": ("the_cold_vertex", "The Cold Vertex", "#a0c0e0"),
    "Viletouch": ("elder_ossian", "Elder Ossian", "#d0c8b8"),
    # Tier 4 (D1's Hell uniques; the level-12 ones live at the bottom of the Antechamber, as in D1).
    "Lionskull the Bent": ("the_bent_knight", "The Bent Knight", "#6a5a4a"),
    "Blacktongue": ("hierophant_mute", "The Mute Hierophant", "#2a2028"),
    "Witchfire the Unholy": ("the_unkind_dream", "The Unkind Dream", "#e06090"),
    "Rustweaver": ("rustweaver_kade", "Kade, Who Rusted", "#8a5030"),
    "Witchmoon": ("the_pale_mother", "The Pale Mother", "#d0d8f0"),
    "Graywar the Slayer": ("graywake", "Graywake", "#7a7a80"),
    "Dreadjudge": ("the_last_judge", "The Last Judge", "#a06070"),
    "Stareye the Witch": ("starve_eye", "Starve-Eye", "#ff5070"),
    "Steelskull the Hunter": ("the_hunting_shell", "The Hunting Shell", "#90a0b0"),
    "Sir Gorash": ("sir_ossuary", "Sir Ossuary", "#901820"),
    "The Vizier": ("the_vizier_of_salt", "The Vizier of Salt", "#c0c090"),
    "Bloodlust": ("want", "Want", "#b02040"),
    "Webwidow": ("the_nerve_widow", "The Nerve Widow", "#c0a0b0"),
    "Fleshdancer": ("fleshdancer", "The Flesh That Dances", "#ffb080"),
}
COUNSELOR_SPELLS = [
    {"speed": 16, "range": 20, "color": "#ff8030", "element": "thermal", "magic": True},
    {"speed": 8, "range": 20, "color": "#a0c8ff", "element": "arc", "magic": True},
    {"speed": 32, "range": 20, "color": "#d0e0ff", "element": "arc", "magic": True},
    {"speed": 16, "range": 20, "color": "#ff6020", "element": "thermal", "magic": True, "splash": 1},
]
AI = {"Zombie": "zombie", "Fallen": "fallen", "SkeletonMelee": "skeleton", "SkeletonRanged": "skeleton_ranged",
      "Scavenger": "scavenger", "GoatMelee": "goat_melee", "GoatRanged": "goat_ranged", "Sneak": "sneak",
      "Gargoyle": "gargoyle", "Magma": "ranged_avoidance", "Acid": "ranged_avoidance", "AcidUnique": "ranged_avoidance",
      "Rhino": "rhino", "Counselor": "counselor", "Succubus": "goat_ranged"}


def elements(flags):
    imm, res = [], []
    for f in filter(None, flags.split(",")):
        kind, element = f.split("_", 1)
        name = {"MAGIC": "void", "FIRE": "thermal", "LIGHTNING": "arc", "ACID": "acid"}[element]
        (imm if kind == "IMMUNE" else res).append(name)
    return imm, res


def main():
    dvx = sys.argv[1]
    doc = json.load(open(OUT, encoding="utf8"))
    added = 0
    for r in csv.DictReader(open(os.path.join(dvx, "unique_monstdat.tsv"), encoding="utf8"), delimiter="\t"):
        if r["name"] not in NAMES:
            continue
        key, name, color = NAMES[r["name"]]
        base_id = BASE[r["type"]]
        base = doc[base_id]
        imm, res = elements(r["resistance"])
        mlevel = int(r["level"])
        e = dict(base)
        e.pop("special", None)
        if "special" in base:
            # D1 PrepareUniqueMonst: the special attack hits for the unique's own damage.
            e["special"] = dict(base["special"], min_damage=int(r["minDamage"]), max_damage=int(r["maxDamage"]))
        e.update({
            "name": name, "unique": True, "random_unique": True, "base": base_id,
            "placed_dlvl": mlevel, "min_dlvl": 0, "max_dlvl": 0, "image": 0,
            "ai": AI.get(r["ai"], base["ai"]), "intelligence": int(r["intelligence"]),
            "level": 2 * mlevel, "xp": 2 * int(base["xp"]),
            "life_min": int(r["maxHp"]), "life_max": int(r["maxHp"]),
            "min_damage": int(r["minDamage"]), "max_damage": int(r["maxDamage"]),
            "immunities": imm, "resistances": res,
            "pack": r["monsterPack"].lower(),
            "color": color, "body_scale": round(float(base.get("body_scale", 1.0)) * 1.12, 2),
            "d1": "%s (unique %s)" % (r["name"], r["type"]),
        })
        if int(r["customToHit"]):
            e["to_hit"] = int(r["customToHit"])
        if int(r["customArmorClass"]):
            e["armor_class"] = int(r["customArmorClass"])
        if e["ai"] == "counselor":
            # D1 CounselorAi picks its bolt by the monster's own intelligence.
            e["missile"] = dict(COUNSELOR_SPELLS[min(e["intelligence"], 3)])
        if r["ai"] not in AI:
            e["d1_ai"] = r["ai"] + " (not built yet; uses the base type's AI)"
        doc[key] = e
        added += 1
    json.dump(doc, open(OUT, "w", encoding="utf8"), indent="\t", ensure_ascii=False)
    print("added %d unique monsters" % added)


if __name__ == "__main__":
    main()
