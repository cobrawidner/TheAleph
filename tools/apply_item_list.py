# Rebuilds data/items.json from the user's item list (Substrata items.docx, approved 2026-11-13):
# its names, families and base set, each carrying the numbers of the D1 base it names.
# Usage: python apply_item_list.py <substrata/data>
import json, sys
data_dir = sys.argv[1]
old = json.load(open(f"{data_dir}/items.json", encoding="utf8"))
by_d1 = {v["d1"]: v for k, v in old.items() if not k.startswith("_") and v.get("d1")}

# (id, name, family, D1 base, late_variant)
GEAR = [
 ("utility_knife", "Utility knife", "blade", "Dagger", False),
 ("combat_knife", "Combat knife", "blade", "Short Sword", False),
 ("machete", "Machete", "blade", "Falchion", False),
 ("vibro_sabre", "Vibro-sabre", "blade", "Sabre", False),
 ("mono_edge", "Mono-edge", "blade", "Long Sword", False),
 ("phase_blade", "Phase blade", "blade", "Bastard Sword", False),
 ("hatchet", "Hatchet", "cutter", "Small Axe", False),
 ("fire_axe", "Fire axe", "cutter", "Axe", False),
 ("pneumatic_axe", "Pneumatic axe", "cutter", "Large Axe", False),
 ("plasma_cutter", "Plasma cutter", "cutter", "Broad Axe", False),
 ("breach_cleaver", "Breach cleaver", "cutter", "Battle Axe", False),
 ("rift_cleaver", "Rift cleaver", "cutter", "Great Axe", False),
 ("wrench", "Wrench", "breaker", "Club", False),
 ("shock_baton", "Shock baton", "breaker", "Spiked Club", False),
 ("riot_mace", "Riot mace", "breaker", "Mace", False),
 ("piston_hammer", "Piston hammer", "breaker", "Morning Star", False),
 ("pile_driver", "Pile driver", "breaker", "War Hammer", False),
 ("seismic_maul", "Seismic maul", "breaker", "Maul", False),
 ("flare_pistol", "Flare pistol", "firearm", "Short Bow", False),
 ("service_pistol", "Service pistol", "firearm", "Hunter's Bow", False),
 ("carbine", "Carbine", "firearm", "Long Bow", False),
 ("scatter_rifle", "Scatter rifle", "firearm", "Composite Bow", False),
 ("rail_rifle", "Rail rifle", "firearm", "Long Battle Bow", False),
 ("gauss_repeater", "Gauss repeater", "firearm", "Long War Bow", False),
 ("focus_rod", "Focus rod", "psi_staff", "Short Staff", False),
 ("conduit_staff", "Conduit staff", "psi_staff", "Long Staff", False),
 ("neural_staff", "Neural staff", "psi_staff", "Composite Staff", False),
 ("resonance_spire", "Resonance spire", "psi_staff", "Quarter Staff", False),
 ("choir_staff", "Choir staff", "psi_staff", "War Staff", False),
 ("work_coveralls", "Work coveralls", "suit", "Quilted Armor", False),
 ("padded_jumpsuit", "Padded jumpsuit", "suit", "Leather Armor", False),
 ("flak_vest", "Flak vest", "suit", "Studded Leather Armor", False),
 ("survey_suit", "Survey suit", "suit", "Ring Mail", False),
 ("hardsuit", "Hardsuit", "suit", "Chain Mail", False),
 ("riot_armor", "Riot armor", "suit", "Breast Plate", False),
 ("assault_exoframe", "Assault exoframe", "suit", "Field Plate", False),
 ("void_plate", "Void-plate", "suit", "Full Plate Mail", False),
 ("hard_hat", "Hard hat", "helmet", "Cap", False),
 ("mining_helmet", "Mining helmet", "helmet", "Skull Cap", False),
 ("visor", "Visor", "helmet", "Helm", False),
 ("combat_helmet", "Combat helmet", "helmet", "Full Helm", False),
 ("sealed_helm", "Sealed helm", "helmet", "Great Helm", False),
 ("exo_helm", "Exo helm", "helmet", "Great Helm", True),
 ("command_helm", "Command helm", "helmet", "Crown", False),
 ("riot_shield", "Riot shield", "shield", "Buckler", False),
 ("blast_plate", "Blast plate", "shield", "Small Shield", False),
 ("deflector_plate", "Deflector plate", "shield", "Large Shield", False),
 ("ballistic_shield", "Ballistic shield", "shield", "Kite Shield", False),
 ("kinetic_barrier", "Kinetic barrier", "shield", "Gothic Shield", False),
 ("tower_ward", "Tower ward", "shield", "Tower Shield", False),
 ("aegis_frame", "Aegis frame", "shield", "Gothic Shield", True),
]
SLOT = {"blade": "hand", "cutter": "hand", "breaker": "hand", "firearm": "hand", "psi_staff": "hand",
        "shield": "hand", "suit": "body", "helmet": "head", "ring": "ring", "amulet": "amulet"}
# Late variants (the list's "late variant" of a D1 base) have no D1 numbers; these offsets are SUBSTRATA's.
LATE = {"quality_level": 5, "min_armor": 4, "max_armor": 4, "req_str": 10, "durability": 15}

out = {"_source": "Base items from the user's item list (Substrata items.docx, approved 2026-11-13): names, families and base set are the list's; numbers are those of the D1 base each entry names (via DevilutionX). Late variants add +5 quality level, +4 armor, +10 Str required, +15 durability and 1.5x value (SUBSTRATA's choice; D1 has none). max_sockets follows D2 counterparts; verify before Milestone 7."}
for key, name, fam, d1, late in GEAR:
    src = dict(by_d1[d1])
    e = {k: src[k] for k in ("two_handed", "quality_level", "drop_weight", "size", "value", "durability", "min_damage",
                             "max_damage", "min_armor", "max_armor", "req_str", "req_mag", "req_dex", "max_sockets", "affix_group")}
    e = {"name": name, "family": fam, "slot": SLOT[fam], **e, "d1": d1}
    if fam == "psi_staff":
        e["always_magic"] = True
    if late:
        for k, v in LATE.items():
            e[k] += v
        e["value"] = int(e["value"] * 1.5)
        e["d1"] = d1 + " (late variant)"
    out[key] = e

# Jewelry: D1's drop entries stay (rings at qlvl 5/10/15, amulets at 8/16); each item rolls one of three looks.
for k, v in old.items():
    if k.startswith("neural_ring_"):
        out[k] = {**v, "family": "ring", "name": "Neural ring", "looks": ["Copper implant ring", "Silver implant ring", "Black stone implant ring"]}
for k, v in old.items():
    if k.startswith("ganglion_") or k.startswith("sigil_"):  # ganglion_ is the pre-list id; reruns see sigil_
        nk = k.replace("ganglion_", "sigil_")
        out[nk] = {**v, "family": "amulet", "name": "Sigil", "looks": ["Bio-sigil", "Glyph-sigil", "Choir sigil"], "look_names": True}

# Consumables: injectors in four sizes. Regular and full are D1's potions; minor and lesser are
# SUBSTRATA's (half and three-quarters of the regular restore, earlier and cheaper).
def injector(key, name, use, potency, qlvl, value, d1):
    out[key] = {"name": name, "family": "usable", "use": use, "potency": potency, "quality_level": qlvl,
                "drop_weight": 1, "size": [1, 1], "value": value, "d1": d1}
for kind, word, d1n, d1f in [("heal", "Healing", "Potion of Healing", "Potion of Full Healing"), ("mana", "Mana", "Potion of Mana", "Potion of Full Mana")]:
    base = word.lower()
    injector(f"minor_{base}_injector", f"Minor {base} injector", kind, 0.5, 1, 20, "(none; smaller " + d1n + ")")
    injector(f"lesser_{base}_injector", f"Lesser {base} injector", kind, 0.75, 1, 35, "(none; smaller " + d1n + ")")
    injector(f"{base}_injector", f"{word} injector", kind, 1.0, 1, 50, d1n)
    injector(f"full_{base}_injector", f"Full {base} injector", "full_" + kind, 1.0, 1, 150, d1f)
injector("full_restore_injector", "Full-restore injector", "full_rejuv", 1.0, 7, 600, "Potion of Full Rejuvenation")
for stat, name, qlvl in [("str", "Stat serum (Strength)", 15), ("mag", "Stat serum (Magic)", 15), ("dex", "Stat serum (Dexterity)", 15), ("vit", "Stat serum (Vitality)", 20)]:
    out[f"serum_{stat}"] = {"name": name, "family": "usable", "use": "serum", "stat": stat, "quality_level": qlvl,
                            "drop_weight": 1, "size": [1, 1], "value": 5000, "d1": "Elixir"}
# Pattern scrolls: D1's scrolls of the first eight patterns (Analyze and Recall are the scan and beacon below).
for pattern, d1n, qlvl, mag, value in [("mend", "Scroll of Healing", 1, 0, 50), ("conduit", "Scroll of Lightning", 4, 0, 150),
                                       ("threshold", "Scroll of Fire Wall", 4, 17, 400), ("pulse", "Scroll of Flash", 6, 21, 500)]:
    out[f"scroll_{pattern}"] = {"name": "Pattern scroll", "family": "usable", "use": "scroll", "pattern": pattern,
                                "quality_level": qlvl, "drop_weight": 1, "size": [1, 1], "value": value, "req_mag": mag, "d1": d1n}
# Data-cores: D1's four book entries (dropped from monster level 2, 8, 14, 20); the pattern is rolled when made.
for i, qlvl in enumerate([2, 8, 14, 20], start=1):
    out[f"data_core_{i}"] = {"name": "Data-core", "family": "data_core", "quality_level": qlvl, "drop_weight": 1,
                             "size": [2, 2], "value": 0, "d1": "Book"}
# Quest items: never dropped at random, never sold.
out["canteen_sign"] = {"name": "Mags's canteen sign", "family": "quest", "quality_level": 0, "drop_weight": 0,
                       "size": [2, 2], "value": 0, "d1": "Tavern Sign (Ogden's Sign)"}
out["analysis_scan"] = old["analysis_scan"]
out["recall_beacon"] = old["recall_beacon"]
out["gold"] = old["gold"]
json.dump(out, open(f"{data_dir}/items.json", "w", encoding="utf8"), indent="\t", ensure_ascii=False)
print(len(out) - 1, "items")
