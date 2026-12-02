# Adds D1's random uniques to data/relics.json as SUBSTRATA relics.
# Numbers only come from DevilutionX unique_itemdat.tsv; names and flavor are SUBSTRATA's own.
# Usage: python tools/add_random_relics.py <dir with unique_itemdat.tsv> data/relics.json
import csv, json, sys
dvx, out = sys.argv[1], sys.argv[2]

# D1 unique base type -> SUBSTRATA base (the nearest base where D1's is missing).
BASE = {
 "SHORTBOW": "flare_pistol", "HUNTBOW": "service_pistol", "LONGBOW": "carbine", "COMPBOW": "scatter_rifle",
 "BATTLEBOW": "rail_rifle", "WARBOW": "gauss_repeater",
 "DAGGER": "utility_knife", "SABRE": "vibro_sabre", "FALCHION": "machete", "SCIMITAR": "machete",
 "BROADSWR": "mono_edge", "LONGSWR": "mono_edge", "CLAYMORE": "mono_edge",
 "BASTARDSWR": "phase_blade", "TWOHANDSWR": "phase_blade", "GREATSWR": "phase_blade",
 "SMALLAXE": "hatchet", "LARGEAXE": "pneumatic_axe", "BROADAXE": "plasma_cutter",
 "BATTLEAXE": "breach_cleaver", "GREATAXE": "rift_cleaver",
 "MACE": "riot_mace", "MORNSTAR": "piston_hammer", "FLAIL": "piston_hammer", "SPIKCLUB": "shock_baton",
 "WARHAMMER": "pile_driver", "MAUL": "seismic_maul",
 "SHORTSTAFF": "focus_rod", "LONGSTAFF": "conduit_staff", "COMPSTAFF": "neural_staff",
 "QUARSTAFF": "resonance_spire", "WARSTAFF": "choir_staff",
 "SKULLCAP": "mining_helmet", "HELM": "visor", "GREATHELM": "sealed_helm", "CROWN": "command_helm",
 "RAGS": "work_coveralls", "CLOAK": "work_coveralls", "CAPE": "work_coveralls",
 "ROBE": "padded_jumpsuit", "LEATHARMOR": "padded_jumpsuit", "STUDARMOR": "flak_vest",
 "CHAINMAIL": "hardsuit", "BREASTPLATE": "riot_armor", "PLATEMAIL": "assault_exoframe", "FULLPLATE": "void_plate",
 "BUCKLER": "riot_shield", "SMALLSHIELD": "blast_plate", "LARGESHIELD": "deflector_plate",
 "KITESHIELD": "ballistic_shield", "GOTHSHIELD": "kinetic_barrier",
 "RING": "neural_ring_1",
}

# D1 spell id (SPELL power) -> pattern.
SPELL = {2: "mend", 3: "conduit", 10: "slip", 13: "sentinel_drone", 21: "exo_golem", 23: "fold"}

# D1 name -> (id, name, flavor). Shadowhawk is already The Hymnal's Edge (a quest relic).
RELICS = {
 "The Rift Bow": ("stutter_flare", "The Stutter", "It fires when it remembers to."),
 "The Needler": ("the_seamstress", "The Seamstress", "Small stitches. Many of them."),
 "The Celestial Bow": ("weightless_carbine", "The Weightless Carbine", "Machined in orbit. It forgot what heavy means."),
 "Deadly Hunter": ("exorcists_rifle", "The Exorcist's Rifle", "Blessed by no one. It works anyway."),
 "Bow of the Dead": ("coroners_long_gun", "Coroner's Long Gun", "Tagged and bagged before it fires."),
 "The Blackoak Bow": ("blackwater_carbine", "Blackwater Carbine", "The stock is grown from something that drowned."),
 "Flamedart": ("the_kindler", "The Kindler", "Every round leaves a small sun behind."),
 "Fleshstinger": ("hide_needle", "Hide Needle", "It prefers to go in where it's warm."),
 "Windforce": ("the_gale", "The Gale", "Built to clear a tunnel. It cleared the crew as well."),
 "Eaglehorn": ("far_witness", "Far Witness", "It has seen the bottom of the shaft. It will not say what is there."),
 "Gonnagal's Dirk": ("quickshiv", "Quickshiv", "Made in the hold, from the hold."),
 "The Defender": ("wardens_sabre", "Warden's Sabre", "Drawn more often than it cuts."),
 "Gryphon's Claw": ("fourth_shift_talon", "Talon of the Fourth Shift", "There were only ever three shifts."),
 "Black Razor": ("black_scalpel", "Black Scalpel", "The surgeon's hand was steady. The surgeon was not."),
 "Gibbous Moon": ("the_waning_edge", "The Waning Edge", "It sharpens as the moon above it thins."),
 "Ice Shank": ("cold_storage", "Cold Storage", "Found in a freezer with nothing else in it."),
 "The Executioner's Blade": ("severance_notice", "Severance Notice", "Effective immediately."),
 "The Bonesaw": ("the_bonesetter", "The Bonesetter", "It sets bones. Not where they were."),
 "Wizardspike": ("cantors_pin", "The Cantor's Pin", "Pinned through the program of a choir that never stopped singing."),
 "Lightsabre": ("the_live_wire", "The Live Wire", "Don't hold it by the blade. Don't hold it by the grip either."),
 "The Falcon's Talon": ("flicker", "Flicker", "Fast enough to miss twice."),
 "Inferno": ("furnace_tongue", "Furnace Tongue", "Cut from the smelter's lining while it was still lit."),
 "Doombringer": ("the_last_bell", "The Last Bell", "Rung once at the end of every world that held it."),
 "The Grizzly": ("rockfall", "Rockfall", "Not a swing. A collapse."),
 "The Grandfather": ("the_ancestor", "The Ancestor", "It was old when the moon was young. It remembers being smaller."),
 "The Mangler": ("the_mulcher", "The Mulcher", "Rated for timber. Used on what replaced the timber."),
 "Sharp Beak": ("the_corvid", "The Corvid", "It brings you small bright things. Don't ask from where."),
 "Bloodslayer": ("consecrated_cutter", "Consecrated Cutter", "A chaplain wired it. The chaplain is still inside."),
 "The Celestial Axe": ("free_fall_cleaver", "Free-Fall Cleaver", "Lift it and it does the rest."),
 "Wicked Axe": ("the_grudge", "The Grudge", "It keeps a list. You are on it."),
 "Stonecleaver": ("core_sampler", "Core Sampler", "It took a sample of everything."),
 "Aguinara's Hatchet": ("hermits_hatchet", "The Hermit's Hatchet", "She cut a door in the wall of the world and went through."),
 "Hellslayer": ("the_fire_marshal", "The Fire Marshal", "Kept the exits clear. All of them."),
 "Messerschmidt's Reaver": ("harvest_engine", "Harvest Engine", "Every swing a season."),
 "Crackrust": ("never_rust", "Never-Rust", "Everything else down here corrodes. This waits."),
 "Hammer of Jholm": ("the_foundation", "The Foundation", "They poured the first shaft around it."),
 "Civerb's Cudgel": ("the_censer", "The Censer", "Swung along the old procession route. The smoke comes from inside."),
 "The Celestial Star": ("satellite", "Satellite", "It falls toward whatever it is aimed at."),
 "Baranar's Star": ("the_metronome", "The Metronome", "It keeps time. It breaks it too."),
 "Gnarled Root": ("taproot", "Taproot", "It grew out of a body in the lower farms."),
 "The Cranium Basher": ("the_last_argument", "The Last Argument", "It ends all of them."),
 "Schaefer's Hammer": ("lightning_rod", "The Lightning Rod", "Hold it up in the storm and wait."),
 "Dreamflange": ("somnambulist", "Somnambulist", "It dreams the swing before you make it."),
 "Staff of Shadows": ("lightless_conduit", "The Lightless Conduit", "It drinks the lamp to see by."),
 "Immolator": ("the_pyre", "The Pyre", "Light it once. It never asks again."),
 "Storm Spire": ("thunderhead", "Thunderhead", "The weather down here comes from it."),
 "Gleamsong": ("the_stammer", "The Stammer", "Speak through it and you arrive mid-sentence somewhere else."),
 "Thundercall": ("storm_choir", "Storm Choir", "Every charge is a voice. They agree on one word."),
 "The Protector": ("the_custodian", "The Custodian", "The last one out locks the door. It is always the last one out."),
 "Naj's Puzzler": ("the_labyrinth", "The Labyrinth", "Every path through it ends where you already were."),
 "Mindcry": ("the_tinnitus", "The Tinnitus", "You will hear it after you put it down. For years."),
 "Rod of Onan": ("the_demiurge", "The Demiurge", "It made something once. It is waiting for it to come back."),
 "Helm of Spirits": ("the_communicant", "The Communicant", "It takes a little from everyone it meets."),
 "Thinking Cap": ("cortex_cap", "Cortex Cap", "Wired straight in. Don't take it off quickly."),
 "OverLord's Helm": ("the_supervisor", "The Supervisor", "Quotas are met. Thoughts are not."),
 "Fool's Crest": ("martyrs_visor", "The Martyr's Visor", "It lets the pain in so you can watch it leave."),
 "Gotterdamerung": ("the_last_light", "The Last Light", "Every god that wore it went out."),
 "Royal Circlet": ("directors_crown", "The Director's Crown", "The board met. The board was eaten. The crown stayed."),
 "Torn Flesh of Souls": ("second_skin", "Second Skin", "Not yours. It fits better than yours."),
 "The Gladiator's Bane": ("pit_vest", "Pit Vest", "Worn for the fights in the lower mess. Never washed."),
 "The Rainbow Cloak": ("prism_coveralls", "Prism Coveralls", "It is every colour, depending on who is looking."),
 "Leather of Aut": ("the_stitched_thing", "The Stitched Thing", "No one remembers sewing it. It does not wear out."),
 "Wisdom's Wrap": ("archivists_wrap", "The Archivist's Wrap", "Pages are sewn into the lining. They update."),
 "Sparking Mail": ("live_hardsuit", "Live Hardsuit", "Shorted in the flood. Still drawing current."),
 "Scavenger Carapace": ("the_molt", "The Molt", "Something larger left this behind."),
 "Nightscape": ("third_shift_coveralls", "Third-Shift Coveralls", "Woven for the hours when no one is watching."),
 "Naj's Light Plate": ("featherframe", "Featherframe", "Built for the gravity of a world that isn't this one."),
 "Demonspike Coat": ("the_reliquary", "The Reliquary", "Something holy is kept inside. You are what's kept."),
 "The Deflector": ("ricochet", "Ricochet", "It turns the shot. Not always away from you."),
 "Split Skull Shield": ("cracked_faceplate", "The Cracked Faceplate", "It took the blow meant for its owner. Once."),
 "Dragon's Breach": ("furnace_door", "Furnace Door", "Pried off the smelter. Still warm on the inside."),
 "Blackoak Shield": ("drowned_plate", "Drowned Plate", "It came up from the flooded levels on its own."),
 "Holy Defender": ("the_chapel_door", "The Chapel Door", "Nothing gets in. That was never the problem."),
 "Stormshield": ("the_breakwater", "The Breakwater", "The sea it holds back is the dark itself."),
 "Bramble": ("barbwire_loop", "Barbwire Loop", "It's tight. It's meant to be."),
 "Ring of Regha": ("scholars_band", "The Scholar's Band", "It made someone clever and frail, and they thanked it."),
 "The Bleeder": ("the_tap", "The Tap", "A little out, a little in. Mostly out."),
 "Constricting Ring": ("ouroboros", "Ouroboros", "It is eating itself. It is eating you to do it."),
 "Ring of Engagement": ("the_vow", "The Vow", "For better, for worse, for whatever comes up the shaft."),
}

# D1 power -> (SUBSTRATA power, sign). Range powers keep min/max.
SIMPLE = {
 "STR": "strength", "MAG": "magic", "DEX": "dexterity", "VIT": "vitality", "ATTRIBS": "all_stats",
 "LIFE": "life", "MANA": "mana", "LIGHT": "light_radius",
 "FIRERES": "resist_thermal", "LIGHTRES": "resist_arc", "MAGICRES": "resist_void", "ALLRES": "resist_all",
 "TOHIT": "to_hit", "DAMP": "damage_percent", "DAMMOD": "damage_flat", "ACP": "armor_percent",
 "DUR": "durability_percent", "SPLLVLADD": "pattern_levels", "STEALLIFE": "life_steal",
 "FASTATTACK": "attack_speed", "FASTRECOVER": "hit_recovery", "FASTBLOCK": "block_speed", "TARGAC": "armor_pierce",
}
RANGE = {"FIREDAM": "thermal_damage", "LIGHTDAM": "arc_damage", "FIRE_ARROWS": "thermal_shots", "THORNS": "thorns"}
FLAG = {"INDESTRUCTIBLE": "indestructible", "KNOCKBACK": "knockback", "NOMINSTR": "no_str_req",
        "3XDAMVDEM": "triple_vs_demons", "ONEHAND": "one_handed", "DRAINLIFE": "life_drain", "ALLRESZERO": "no_resist"}
SKIPPED = {"RNDARROWVEL"}  # D1's random arrow speed: no equivalent here

items = json.load(open("data/items.json", encoding="utf8"))
relics = json.load(open(out, encoding="utf8"))
for k, v in relics.items():
    if not k.startswith("_") and "quest" not in v:
        v["quest"] = True  # the ten hand-placed relics never roll at random

added = 0
for r in csv.DictReader(open(f"{dvx}/unique_itemdat.tsv", encoding="utf8"), delimiter="\t"):
    if r["name"] not in RELICS:
        continue
    rid, name, flavor = RELICS[r["name"]]
    base = BASE[r["uniqueBaseItem"]]
    relic = {"name": name, "base": base,
             "quality_level": max(int(r["minLevel"]), int(items[base]["quality_level"])),
             "value": int(r["value"]), "d1": r["name"], "flavor": flavor, "powers": []}
    if r["uniqueBaseItem"] == "RING":
        relic["base_family"] = "ring"
    for i in range(6):
        p = r[f"power{i}"]
        if not p:
            continue
        a = int(r[f"power{i}.value1"] or 0)
        b = int(r[f"power{i}.value2"] or 0)
        if p in SKIPPED:
            continue
        if p == "SETAC": relic["set_armor"] = a
        elif p == "SETDAM": relic["set_damage"] = [a, b]
        elif p == "SETDUR": relic["set_durability"] = a
        elif p == "AC_CURSE": relic["add_armor"] = -a
        elif p == "SPELL":
            relic["pattern"] = SPELL[a]
            relic["charges"] = b
        elif p in RANGE: relic["powers"].append({"power": RANGE[p], "min": a, "max": b})
        elif p in FLAG: relic["powers"].append({"power": FLAG[p], "value": 1})
        elif p in ("GETHIT", "GETHIT_CURSE"):
            sign = -1 if p == "GETHIT" else 1
            entry = {"power": "damage_taken", "value": sign * a}
            if a != b:
                entry = {"power": "damage_taken", "min": sign * a, "max": sign * b}
            relic["powers"].append(entry)
        else:
            curse = p.endswith("_CURSE")
            key = p[:-6] if curse else p
            power = SIMPLE[key]
            sign = -1 if curse else 1
            if a != b:
                relic["powers"].append({"power": power, "min": sign * a, "max": sign * b})
            else:
                relic["powers"].append({"power": power, "value": sign * a})
    relics[rid] = relic
    added += 1

assert added == len(RELICS), (added, len(RELICS))
json.dump(relics, open(out, "w", encoding="utf8", newline="\n"), indent="\t", ensure_ascii=False)
print("added", added, "relics")
