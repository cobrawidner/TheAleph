# Builds SUBSTRATA data/monsters.json from D1's monster numbers (DevilutionX monstdat.tsv).
# Only numbers are taken; names, families and colors are SUBSTRATA's.
# Usage: python make_monsters.py <folder with monstdat.tsv> <substrata/data>
import csv, json, sys
dvx, out = sys.argv[1], sys.argv[2]

# D1 id -> (SUBSTRATA id, name, family, color, body scale)
MONSTERS = {
 "MT_NZOMBIE": ("husk", "Husk", "husks", "#7d8a6a", 1.0),
 "MT_BZOMBIE": ("gaunt_husk", "Gaunt Husk", "husks", "#8a8070", 1.0),
 "MT_GZOMBIE": ("swollen_husk", "Swollen Husk", "husks", "#6f8a55", 1.1),
 "MT_YZOMBIE": ("black_husk", "Black Husk", "husks", "#4a4a46", 1.05),
 "MT_RFALLSP": ("scuttler", "Scuttler", "scuttlers", "#9a5a3a", 0.7),
 "MT_DFALLSP": ("brood_scuttler", "Brood Scuttler", "scuttlers", "#7a6a4a", 0.7),
 "MT_YFALLSP": ("red_scuttler", "Red Scuttler", "scuttlers", "#a83a2a", 0.72),
 "MT_BFALLSP": ("dark_scuttler", "Dark Scuttler", "scuttlers", "#3e3a4a", 0.74),
 "MT_RFALLSD": ("snapper", "Snapper", "scuttlers", "#a06a3a", 0.75),
 "MT_DFALLSD": ("brood_snapper", "Brood Snapper", "scuttlers", "#80704a", 0.75),
 "MT_YFALLSD": ("red_snapper", "Red Snapper", "scuttlers", "#b0402a", 0.77),
 "MT_BFALLSD": ("dark_snapper", "Dark Snapper", "scuttlers", "#423e50", 0.78),
 "MT_WSKELAX": ("drill_thrall", "Drill-Thrall", "drill_thralls", "#c8c0a8", 0.95),
 "MT_TSKELAX": ("corpse_thrall", "Corpse Thrall", "drill_thralls", "#a89a80", 0.95),
 "MT_RSKELAX": ("scorched_thrall", "Scorched Thrall", "drill_thralls", "#c88a50", 0.95),
 "MT_XSKELAX": ("dread_thrall", "Dread Thrall", "drill_thralls", "#8a7aa8", 0.97),
 "MT_WSKELBW": ("charge_thrall", "Charge-Thrall", "drill_thralls", "#c0c8b0", 0.92),
 "MT_TSKELBW": ("corpse_charger", "Corpse Charger", "drill_thralls", "#a0a088", 0.92),
 "MT_RSKELBW": ("scorched_charger", "Scorched Charger", "drill_thralls", "#c09058", 0.92),
 "MT_XSKELBW": ("dread_charger", "Dread Charger", "drill_thralls", "#8a80a0", 0.94),
 "MT_WSKELSD": ("thrall_overseer", "Thrall Overseer", "drill_thralls", "#d0c8b0", 1.05),
 "MT_TSKELSD": ("corpse_overseer", "Corpse Overseer", "drill_thralls", "#b0a288", 1.05),
 "MT_RSKELSD": ("scorched_overseer", "Scorched Overseer", "drill_thralls", "#d09858", 1.05),
 "MT_XSKELSD": ("dread_overseer", "Dread Overseer", "drill_thralls", "#9488b0", 1.08),
}
AI = {"Zombie": "zombie", "Fallen": "fallen", "SkeletonMelee": "skeleton", "SkeletonRanged": "skeleton_ranged"}
CLASS = {"Undead": "undead", "Animal": "animal", "Demon": "demon"}

def elements(flags):
    imm, res = [], []
    for f in filter(None, flags.split(",")):
        kind, element = f.split("_", 1)
        name = {"MAGIC": "void", "FIRE": "thermal", "LIGHTNING": "arc"}[element]
        (imm if kind == "IMMUNE" else res).append(name)
    return imm, res

doc = {"_source": "D1 monster numbers via DevilutionX (2026-11-13); names are SUBSTRATA's. Ticks are D1 animation frames x rate at 20 Hz. intelligence drives D1's AI odds. image is D1's sprite budget cost (a level holds types up to 4000)."}
seen = set()
for r in csv.DictReader(open(f"{dvx}/monstdat.tsv", encoding="utf8"), delimiter="\t"):
    mid = r["_monster_id"]
    if mid not in MONSTERS or mid in seen:
        continue
    seen.add(mid)
    key, name, family, color, scale = MONSTERS[mid]
    frames = [int(x) for x in r["frames[6]"].split(",")]
    rates = [int(x) for x in r["rate[6]"].split(",")]
    imm, res = elements(r["resistance"])
    e = {
        "name": name, "family": family, "ai": AI[r["ai"]], "monster_class": CLASS[r["monsterClass"]],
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
    if e["ai"] == "skeleton_ranged":
        e["missile"] = {"speed": 16, "range": 20, "color": "#e8c060"}
    doc[key] = e
json.dump(doc, open(f"{out}/monsters.json", "w", encoding="utf8"), indent="\t", ensure_ascii=False)
print(len(doc) - 1, "monsters")
