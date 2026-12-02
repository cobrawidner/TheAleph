# Builds SUBSTRATA data/items.json and data/affixes.json from D1's numbers (DevilutionX TSVs).
# Only numbers are taken; every name is SUBSTRATA's own.
import csv, json, sys
dvx, out = sys.argv[1], sys.argv[2]

# D1 name -> (id, SUBSTRATA name, family, size w x h, max_sockets)
BASES = {
 "Cap": ("hard_hat", "Hard hat", "helmet", (2,2), 2),
 "Skull Cap": ("riot_visor", "Riot visor", "helmet", (2,2), 2),
 "Helm": ("combat_helmet", "Combat helmet", "helmet", (2,2), 2),
 "Full Helm": ("sealed_helm", "Sealed helm", "helmet", (2,2), 2),
 "Crown": ("command_helm", "Command helm", "helmet", (2,2), 3),
 "Great Helm": ("bulwark_helm", "Bulwark helm", "helmet", (2,2), 3),
 "Cape": ("poncho", "Rain poncho", "suit", (2,3), 1),
 "Rags": ("tattered_jumpsuit", "Tattered jumpsuit", "suit", (2,3), 1),
 "Cloak": ("thermal_cloak", "Thermal cloak", "suit", (2,3), 1),
 "Robe": ("lab_coat", "Lab coat", "suit", (2,3), 1),
 "Quilted Armor": ("work_coveralls", "Work coveralls", "suit", (2,3), 2),
 "Leather Armor": ("padded_vest", "Padded vest", "suit", (2,3), 2),
 "Hard Leather Armor": ("flak_vest", "Flak vest", "suit", (2,3), 2),
 "Studded Leather Armor": ("plated_vest", "Plated vest", "suit", (2,3), 2),
 "Ring Mail": ("mesh_armor", "Mesh armor", "suit", (2,3), 3),
 "Chain Mail": ("ballistic_weave", "Ballistic weave", "suit", (2,3), 2),
 "Scale Mail": ("scale_carapace", "Scale carapace", "suit", (2,3), 2),
 "Breast Plate": ("cuirass", "Cuirass", "suit", (2,3), 3),
 "Splint Mail": ("hardsuit", "Hardsuit", "suit", (2,3), 2),
 "Plate Mail": ("assault_exoframe", "Assault exoframe", "suit", (2,3), 4),
 "Field Plate": ("field_exoframe", "Field exoframe", "suit", (2,3), 4),
 "Gothic Plate": ("siege_exoframe", "Siege exoframe", "suit", (2,3), 4),
 "Full Plate Mail": ("void_plate", "Void-plate", "suit", (2,3), 4),
 "Buckler": ("arm_guard", "Arm guard", "shield", (2,2), 1),
 "Small Shield": ("riot_shield", "Riot shield", "shield", (2,2), 2),
 "Large Shield": ("deflector_plate", "Deflector plate", "shield", (2,3), 3),
 "Kite Shield": ("kinetic_barrier", "Kinetic barrier", "shield", (2,3), 3),
 "Tower Shield": ("tower_ward", "Tower ward", "shield", (2,3), 3),
 "Gothic Shield": ("bastion_ward", "Bastion ward", "shield", (2,3), 4),
 "Dagger": ("utility_knife", "Utility knife", "blade", (1,2), 1),
 "Short Sword": ("machete", "Machete", "blade", (1,3), 2),
 "Falchion": ("bolo", "Bolo", "blade", (1,3), 2),
 "Scimitar": ("kukri", "Kukri", "blade", (1,3), 2),
 "Claymore": ("survey_blade", "Survey blade", "blade", (1,3), 3),
 "Blade": ("combat_blade", "Combat blade", "blade", (1,3), 2),
 "Sabre": ("officers_sabre", "Officer's sabre", "blade", (1,3), 2),
 "Long Sword": ("vibro_sabre", "Vibro-sabre", "blade", (1,3), 4),
 "Broad Sword": ("vibro_broadsword", "Vibro-broadsword", "blade", (2,3), 4),
 "Bastard Sword": ("mono_edge", "Mono-edge", "blade", (2,3), 4),
 "Two-Handed Sword": ("mono_greatsword", "Mono-greatsword", "blade", (2,3), 3),
 "Great Sword": ("phase_blade", "Phase blade", "blade", (2,3), 6),
 "Small Axe": ("hatchet", "Hatchet", "cutter", (2,2), 2),
 "Axe": ("fire_axe", "Fire axe", "cutter", (2,3), 4),
 "Large Axe": ("pneumatic_axe", "Pneumatic axe", "cutter", (2,3), 4),
 "Broad Axe": ("breaching_axe", "Breaching axe", "cutter", (2,3), 5),
 "Battle Axe": ("plasma_cutter", "Plasma cutter", "cutter", (2,3), 5),
 "Great Axe": ("rift_cleaver", "Rift cleaver", "cutter", (2,3), 6),
 "Club": ("pipe", "Length of pipe", "breaker", (1,3), 2),
 "Mace": ("wrench", "Wrench", "breaker", (1,3), 2),
 "Morning Star": ("shock_baton", "Shock baton", "breaker", (1,3), 3),
 "Spiked Club": ("spiked_pipe", "Spiked pipe", "breaker", (1,3), 2),
 "War Hammer": ("piston_hammer", "Piston hammer", "breaker", (2,3), 4),
 "Flail": ("cable_flail", "Cable flail", "breaker", (2,3), 5),
 "Maul": ("seismic_maul", "Seismic maul", "breaker", (2,3), 6),
 "Short Bow": ("flare_pistol", "Flare pistol", "firearm", (2,2), 3),
 "Hunter's Bow": ("service_pistol", "Service pistol", "firearm", (2,2), 4),
 "Long Bow": ("carbine", "Carbine", "firearm", (2,3), 5),
 "Composite Bow": ("hunting_rifle", "Hunting rifle", "firearm", (2,3), 4),
 "Short Battle Bow": ("assault_carbine", "Assault carbine", "firearm", (2,3), 5),
 "Long Battle Bow": ("rail_rifle", "Rail rifle", "firearm", (2,3), 6),
 "Short War Bow": ("gauss_carbine", "Gauss carbine", "firearm", (2,3), 5),
 "Long War Bow": ("gauss_repeater", "Gauss repeater", "firearm", (2,3), 6),
 "Short Staff": ("focus_rod", "Focus rod", "psi_staff", (1,3), 2),
 "Long Staff": ("neural_staff", "Neural staff", "psi_staff", (1,3), 3),
 "Composite Staff": ("lattice_staff", "Lattice staff", "psi_staff", (1,3), 4),
 "Quarter Staff": ("resonance_staff", "Resonance staff", "psi_staff", (1,3), 4),
 "War Staff": ("resonance_spire", "Resonance spire", "psi_staff", (2,3), 6),
}
USABLES = {
 "Potion of Healing": ("healing_injector", "Healing injector", "heal"),
 "Potion of Full Healing": ("full_healing_injector", "Full healing injector", "full_heal"),
 "Potion of Mana": ("psi_injector", "Psi injector", "mana"),
 "Potion of Full Mana": ("full_psi_injector", "Full psi injector", "full_mana"),
 "Potion of Rejuvenation": ("rejuvenation_injector", "Rejuvenation injector", "rejuv"),
 "Potion of Full Rejuvenation": ("full_rejuvenation_injector", "Full rejuvenation injector", "full_rejuv"),
 "Scroll of Identify": ("analysis_scan", "Analysis scan", "identify"),
}
SLOT = {"helmet": "head", "suit": "body", "shield": "hand", "blade": "hand", "cutter": "hand",
        "breaker": "hand", "firearm": "hand", "psi_staff": "hand", "neural_ring": "ring", "bio_sigil": "amulet"}
AFFIX_GROUP = {"helmet": "armor", "suit": "armor", "shield": "shield", "blade": "weapon", "cutter": "weapon",
        "breaker": "weapon", "firearm": "firearm", "psi_staff": "psi_staff", "neural_ring": "jewelry", "bio_sigil": "jewelry"}

items = {}
ring_n = amulet_n = 0
for r in csv.DictReader(open(f"{dvx}/itemdat.tsv", encoding="utf8"), delimiter="\t"):
    if not r["dropRate"] or int(r["dropRate"]) <= 0 or not r["minMonsterLevel"]:
        continue
    name = r["name"]
    if r["itemType"] == "Ring":
        ring_n += 1; key, nm, fam, size, socks = f"neural_ring_{ring_n}", "Neural ring", "neural_ring", (1,1), 0
    elif r["itemType"] == "Amulet":
        amulet_n += 1; key, nm, fam, size, socks = f"bio_sigil_{amulet_n}", "Bio-sigil", "bio_sigil", (1,1), 0
    elif name in BASES:
        key, nm, fam, size, socks = BASES[name]
    elif name in USABLES:
        key, nm, use = USABLES[name]
        items[key] = {"name": nm, "family": "usable", "use": use, "quality_level": int(r["minMonsterLevel"]),
                      "drop_weight": int(r["dropRate"]), "size": [1, 1], "value": int(r["value"]), "d1": name}
        continue
    else:
        continue  # other scrolls, books, oils, elixirs, runes: added with their systems
    e = {"name": nm, "family": fam, "slot": SLOT[fam], "affix_group": AFFIX_GROUP[fam],
         "two_handed": r["equipType"] == "Two-handed", "quality_level": int(r["minMonsterLevel"]),
         "drop_weight": int(r["dropRate"]), "size": list(size), "value": int(r["value"]),
         "durability": int(r["durability"]), "min_damage": int(r["minDamage"]), "max_damage": int(r["maxDamage"]),
         "min_armor": int(r["minArmor"]), "max_armor": int(r["maxArmor"]),
         "req_str": int(r["minStrength"]), "req_mag": int(r["minMagic"]), "req_dex": int(r["minDexterity"]),
         "max_sockets": socks, "d1": name}
    if fam in ("neural_ring", "bio_sigil", "psi_staff"):
        e["always_magic"] = True  # D1 jewelry and staves always roll (staff charges arrive in Milestone 5)
    if key == "phase_blade":
        e["_name_pending"] = "Real D2 item name; rename once the storyboard settles it."
    items[key] = e
items["gold"] = {"name": "Credits", "family": "gold", "size": [1, 1], "stack_max": 5000, "drop_weight": 0, "quality_level": 1, "value": 1}

PRE = {
 "Tin": "Warped", "Brass": "Misaligned", "Bronze": "Calibrated", "Iron": "Aligned", "Steel": "Precise",
 "Silver": "Tuned", "Gold": "Targeted", "Platinum": "Guided", "Mithril": "Predictive", "Meteoric": "Prescient",
 "Weird": "Unerring", "Strange": "Foreseeing",
 "Useless": "Inert", "Bent": "Fractured", "Weak": "Faulty",
 "Jagged": "Honed", "Deadly": "Serrated", "Heavy": "Weighted", "Vicious": "Overclocked", "Brutal": "Rending",
 "Massive": "Lethal", "Savage": "Annihilating", "Ruthless": "Obliterating", "Merciless": "Cataclysmic",
 "Clumsy": "Misfiring", "Dull": "Jammed",
 "Sharp": "Tempered", "Fine/TOHIT_DAMP": "Refined", "Warrior's": "Trooper's", "Soldier's": "Sergeant's",
 "Lord's": "Lieutenant's", "Knight's": "Captain's", "Master's": "Commander's", "Champion's": "Marshal's", "King's": "Admiral's",
 "Vulnerable": "Breached", "Rusted": "Corroded",
 "Fine/ACP": "Reinforced", "Strong": "Plated", "Grand": "Hardened", "Valiant": "Laminated", "Glorious": "Adamant",
 "Blessed": "Impervious", "Saintly": "Unyielding", "Awesome": "Inviolate", "Holy": "Monolithic", "Godly": "Eternal",
 "Red": "Insulated", "Crimson/10": "Heat-sinked", "Crimson/16": "Ceramic", "Garnet": "Refractory", "Ruby": "Ablative",
 "Blue": "Grounded", "Azure": "Shunted", "Lapis": "Dielectric", "Cobalt": "Faraday", "Sapphire": "Null-field",
 "White": "Warded", "Pearl": "Sealed", "Ivory": "Hermetic", "Crystal": "Anchored", "Diamond": "Abjured",
 "Topaz": "Shielded", "Amber": "Prismatic", "Jade": "Spectral", "Obsidian": "Hardlight", "Emerald": "Absolute",
 "Hyena's": "Draining", "Frog's": "Leaking",
 "Spider's": "Focused", "Raven's": "Attuned", "Snake's": "Resonant", "Serpent's": "Harmonic", "Drake's": "Psychic",
 "Dragon's": "Lucid", "Wyrm's": "Transcendent", "Hydra's": "Boundless",
 "Angel's": "Psionic", "Arch-Angel's": "Ascendant", "Plentiful": "Capacitive", "Bountiful": "Overcharged",
 "Flaming": "Searing", "Lightning": "Arcing",
}
SUF = {
 "quality": "Mass", "maiming": "Momentum", "slaying": "Ruin", "gore": "Gore", "carnage": "Carnage", "slaughter": "Extinction",
 "pain": "Agony", "tears": "Exposure", "health": "Padding", "protection": "Dampening", "absorption": "Absorption",
 "deflection": "Deflection", "osmosis": "Diffusion",
 "frailty": "Frailty", "weakness": "Weakness", "strength": "Brawn", "might": "Might", "power": "Hydraulics",
 "giants": "the Exosuit", "titans": "the Titan",
 "paralysis": "Paralysis", "atrophy": "Tremors", "dexterity": "Reflex", "skill": "Agility", "accuracy": "Accuracy",
 "precision": "Precision", "perfection": "Precognition",
 "the fool": "Delirium", "dyslexia": "Confusion", "magic": "Insight", "the mind": "the Mind", "brilliance": "Clarity",
 "sorcery": "Revelation", "wizardry": "the Oracle",
 "illness": "Contagion", "disease": "Sickness", "vitality": "Endurance", "zest": "Resilience", "vim": "Vigor",
 "vigor": "Regeneration", "life": "the Undying",
 "trouble": "Entropy", "the pit": "the Abyss", "the sky": "the Signal", "the moon": "the Beacon", "the stars": "the Pulsar",
 "the heavens": "the Quasar", "the zodiac": "the Singularity",
 "the vulture": "Withering", "the jackal": "Wasting", "the fox": "Biogel", "the jaguar": "Stimulants", "the eagle": "Adrenaline",
 "the wolf": "Grafting", "the tiger": "Regrowth", "the lion": "Symbiosis", "the mammoth": "the Hive", "the whale": "the Leviathan",
 "fragility": "Fragility", "brittleness": "Decay", "sturdiness": "Maintenance", "craftsmanship": "Engineering",
 "structure": "Redundancy", "the ages": "Permanence",
 "the dark": "the Dark", "the night": "Dimming", "light": "the Lamp", "radiance": "the Floodlight",
 "flame": "Incendiaries", "fire": "Thermite", "burning": "Plasma", "shock": "Charge", "lightning": "Discharge", "thunder": "the Storm",
 "many": "Spares", "plenty": "Surplus", "thorns": "Barbs", "corruption": "Emptiness", "thieves": "the Scavenger",
 "the bear": "Recoil", "the bat": "Siphoning", "vampires": "the Parasite", "the leech": "Leeching", "blood": "Exsanguination",
 "piercing": "Penetration", "puncturing": "Breaching", "bashing": "Sundering",
 "readiness": "Readiness", "swiftness": "Haste", "speed": "Celerity", "haste": "Overdrive",
 "balance": "Composure", "stability": "Stability", "harmony": "Equilibrium", "blocking": "Interception",
}
POWER = {
 "TOHIT": ("to_hit", 1), "TOHIT_CURSE": ("to_hit", -1), "DAMP": ("damage_percent", 1), "DAMP_CURSE": ("damage_percent", -1),
 "TOHIT_DAMP": ("to_hit_damage", 1), "TOHIT_DAMP_CURSE": ("to_hit_damage", -1),
 "ACP": ("armor_percent", 1), "ACP_CURSE": ("armor_percent", -1),
 "FIRERES": ("resist_thermal", 1), "LIGHTRES": ("resist_arc", 1), "MAGICRES": ("resist_void", 1), "ALLRES": ("resist_all", 1),
 "MANA": ("mana", 1), "MANA_CURSE": ("mana", -1), "SPLLVLADD": ("pattern_levels", 1), "CHARGES": ("charges_multiplier", 1),
 "FIREDAM": ("thermal_damage", 1), "LIGHTDAM": ("arc_damage", 1),
 "DAMMOD": ("damage_flat", 1), "GETHIT": ("damage_taken", -1), "GETHIT_CURSE": ("damage_taken", 1),
 "STR": ("strength", 1), "STR_CURSE": ("strength", -1), "DEX": ("dexterity", 1), "DEX_CURSE": ("dexterity", -1),
 "MAG": ("magic", 1), "MAG_CURSE": ("magic", -1), "VIT": ("vitality", 1), "VIT_CURSE": ("vitality", -1),
 "ATTRIBS": ("all_stats", 1), "ATTRIBS_CURSE": ("all_stats", -1), "LIFE": ("life", 1), "LIFE_CURSE": ("life", -1),
 "DUR": ("durability_percent", 1), "DUR_CURSE": ("durability_percent", -1), "INDESTRUCTIBLE": ("indestructible", 1),
 "LIGHT": ("light_radius", 1), "LIGHT_CURSE": ("light_radius", -1),
 "FIRE_ARROWS": ("thermal_shots", 1), "LIGHT_ARROWS": ("arc_shots", 1), "THORNS": ("thorns", 1), "NOMANA": ("no_mana", 1),
 "ABSHALFTRAP": ("half_trap_damage", 1), "KNOCKBACK": ("knockback", 1), "STEALMANA": ("mana_steal", 1),
 "STEALLIFE": ("life_steal", 1), "TARGAC": ("armor_pierce", 1), "FASTATTACK": ("attack_speed", 1),
 "FASTRECOVER": ("hit_recovery", 1), "FASTBLOCK": ("block_speed", 1),
}
GROUPS = {"Weapon": "weapon", "Bow": "firearm", "Staff": "psi_staff", "Armor": "armor", "Shield": "shield", "Misc": "jewelry"}
# D1 CalculateToHitBonus: damage roll minimum -> to-hit range
TOHIT_FOR = {20: (1,5), 36: (6,10), 51: (11,15), 66: (16,20), 81: (21,30), 96: (31,40), 111: (41,50), 126: (51,75), 151: (76,100),
             25: (1,5), 50: (6,10)}

def build(path, table, kind):
    rows, seen = [], {}
    for r in csv.DictReader(open(path, encoding="utf8"), delimiter="\t"):
        d1 = r["name"]
        keys = [f"{d1}/{r['power']}", f"{d1}/{r['minLevel']}", d1]
        nm = next((table[k] for k in keys if k in table), None)
        assert nm, f"no name for {d1} {r['power']}"
        power, sign = POWER[r["power"]]
        v1, v2 = int(r["power.value1"] or 0), int(r["power.value2"] or 0)
        lo, hi = (v1, v2) if sign > 0 else (-v2, -v1)
        if power == "light_radius":  # D1 light units are 10%; 2 units = 1 tile of radius
            lo, hi = lo // 2, hi // 2
        a = {"name": nm, "kind": kind, "power": power, "min": lo, "max": hi, "level": int(r["minLevel"]),
             "groups": sorted({GROUPS[g] for g in r["itemTypes"].split(",")}), "alignment": r["alignment"].lower(),
             "weight": int(r["chance"]), "good": r["useful"] == "true",
             "value_min": int(r["minVal"]), "value_max": int(r["maxVal"]), "value_mult": int(r["multVal"]), "d1": d1}
        if power == "to_hit_damage":
            t = TOHIT_FOR[v1]
            a["to_hit_min"], a["to_hit_max"] = t if sign > 0 else (-t[1], -t[0])
        slug = nm.lower().replace("'", "").replace(" ", "_").replace("-", "_")
        base_id = f"{kind[:3]}_{slug}"
        n = seen.get(base_id, 0); seen[base_id] = n + 1
        rows.append((base_id if n == 0 else f"{base_id}_{n + 1}", a))
    return rows

aff = {"_source": "D1 affix numbers via DevilutionX (2026-11-13); names are SUBSTRATA's. Curses carry negative values. groups say which items can roll it; weight is D1's chance; good=false rows only roll when a drop allows curses."}
for k, v in build(f"{dvx}/pre.tsv", PRE, "prefix") + build(f"{dvx}/suf.tsv", SUF, "suffix"):
    aff[k] = v
doc = {"_source": "D1 base item numbers via DevilutionX (2026-11-13); names, families and sizes are SUBSTRATA's. max_sockets follows D2 counterparts (ruling 2026-11-13); verify before Milestone 7."}
doc.update(items)
json.dump(doc, open(f"{out}/items.json", "w", encoding="utf8"), indent="\t", ensure_ascii=False)
json.dump(aff, open(f"{out}/affixes.json", "w", encoding="utf8"), indent="\t", ensure_ascii=False)
print(len(items), "items,", len(aff) - 1, "affixes")
