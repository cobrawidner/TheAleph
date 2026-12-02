# Difficulty data (GDD: Descent, Stirring, Awakening = D1 Normal, Nightmare,
# Hell). Writes into data/combat.json, data/monsters.json and data/shards.json:
#  - D1 gold on Nightmare/Hell: rolled as if the level were 16 / 32 deeper
#    (DevilutionX GetItemAttrs).
#  - No player resistance penalty: D1's rule (user ruling 2026-12-01; the GDD's
#    -20% / -50% is D2's). resist_penalty stays in data at 0.
#  - D1 Hell resistances: DevilutionX monstdat.tsv resistanceHell, applied to
#    each monster type as the change from its D1 counterpart's normal
#    resistances (so a family whose numbers came from another D1 monster keeps
#    its own resistances and gets that monster's Hell shift). Uniques keep
#    theirs, as D1's unique monsters do.
#  - The GDD's shard grade caps (Descent: up to the plain grade).
# Run: python tools/apply_difficulties.py
import json

def load(p):
    raw = open(p, encoding="utf8", newline="").read()
    return json.loads(raw), ("\r\n" if "\r\n" in raw else "\n")

def save(p, doc, nl):
    open(p, "w", encoding="utf8", newline="").write(json.dumps(doc, indent="\t", ensure_ascii=False).replace("\n", nl) + nl)

# D1 normal and Hell resistances (M = magic/void, F = fire/thermal, L = lightning/arc;
# lower case = resist, upper case = immune). DevilutionX monstdat.tsv, checked 2026-12-01.
D1 = {
    "Zombie": ("M", "M"), "Ghoul": ("M", "M"), "Rotting Carcass": ("M", "Mf"), "Black Death": ("M", "Ml"),
    "Fallen One": ("", ""), "Carver": ("", ""), "Devil Kin": ("", "f"), "Dark One": ("", "l"),
    "Skeleton": ("M", "M"), "Corpse Axe": ("M", "M"), "Burning Dead": ("Mf", "MF"), "Horror": ("Ml", "Ml"),
    "Scavenger": ("", "f"), "Plague Eater": ("", "l"), "Shadow Beast": ("", "f"), "Bone Gasher": ("m", "l"),
    "Skeleton Captain": ("M", "M"), "Corpse Captain": ("M", "M"), "Burning Dead Captain": ("Mf", "MF"),
    "Horror Captain": ("Ml", "Ml"), "Corpse Bow": ("M", "M"), "Hidden": ("", ""), "Stalker": ("", ""),
    "Unseen": ("m", "M"), "Illusion Weaver": ("mf", "Mf"), "Flesh Clan": ("", ""), "Stone Clan": ("m", "M"),
    "Fire Clan": ("f", "F"), "Night Clan": ("m", "M"), "Winged-Demon": ("Mf", "MF"), "Gargoyle": ("Ml", "ML"),
    "Blood Claw": ("MF", "MFl"), "Death Wing": ("ML", "MfL"), "Mud Runner": ("", "f"), "Frost Charger": ("Ml", "Ml"),
    "Obsidian Lord": ("Ml", "MFL"), "Acid Beast": ("", "M"), "Poison Spitter": ("", "M"), "Pit Beast": ("m", "Ml"),
    "Lava Lord": ("MF", "MF"), "Magma Demon": ("Mf", "MF"), "Blood Stone": ("MF", "MF"), "Hell Stone": ("MF", "MF"),
    "Horned Demon": ("", "f"), "Succubus": ("m", "Mf"), "Snow Witch": ("l", "Ml"), "Hell Spawn": ("mL", "MFl"),
    "Soul Burner": ("mFl", "MFL"), "Counselor": ("mfl", "mfl"), "Magistrate": ("mFl", "MFl"),
    "Cabalist": ("mfL", "MfL"), "Advocate": ("MfL", "MFL"), "Black Knight": ("ml", "mL"), "Doom Guard": ("mf", "mF"),
    "Steel Lord": ("mFl", "MFl"), "Blood Knight": ("MfL", "MfL"),
}
ELEMENT = {"m": "void", "f": "thermal", "l": "arc"}

def level(code, ch):
    return 2 if ch.upper() in code else (1 if ch in code else 0)

combat, cnl = load("data/combat.json")
diffs = combat["difficulties"]
for key, gold, pen, unlock in (("descent", 0, 0, ""), ("stirring", 16, 0, "descent"), ("awakening", 32, 0, "stirring")):
    diffs[key]["gold_level_add"] = gold
    diffs[key]["resist_penalty"] = pen
    diffs[key]["unlocked_by"] = unlock
combat["_difficulty_note"] = (
    "D1 single-player scaling (user ruling 2026-11-13: match D1, not the GDD table), checked against DevilutionX "
    "InitMonster 2026-12-01: life = life * life_mult + life_add; damage (and special damage) = damage * damage_mult + "
    "damage_add; armour + armor_add; to-hit + to_hit_add; level + monster_level_add (so item levels rise); "
    "xp = (xp + xp_add) * xp_mult. Awakening (D1 Hell) swaps in each type's hell_immunities / hell_resistances. "
    "gold_level_add: D1 rolls gold as if 16 / 32 levels deeper. resist_penalty: 0, D1's rule (user ruling 2026-12-01; the GDD's "
    "-20/-50 is D2's). unlocked_by: killing the Avatar on that difficulty (GDD).")
save("data/combat.json", combat, cnl)

monsters, mnl = load("data/monsters.json")
changed = 0
for mid, m in monsters.items():
    if not isinstance(m, dict) or m.get("unique") or m.get("ally") or m.get("d1") not in D1:
        continue
    normal, hell = D1[m["d1"]]
    imm, res = list(m.get("immunities", [])), list(m.get("resistances", []))
    for ch, el in ELEMENT.items():
        ours = 2 if el in imm else (1 if el in res else 0)
        new = max(0, min(2, ours + level(hell, ch) - level(normal, ch)))
        if el in imm: imm.remove(el)
        if el in res: res.remove(el)
        if new == 2: imm.append(el)
        elif new == 1: res.append(el)
    m.pop("hell_immunities", None)
    m.pop("hell_resistances", None)
    if sorted(imm) != sorted(m.get("immunities", [])) or sorted(res) != sorted(m.get("resistances", [])):
        m["hell_immunities"] = imm
        m["hell_resistances"] = res
        changed += 1
save("data/monsters.json", monsters, mnl)

shards, snl = load("data/shards.json")
shards["drops"]["difficulty_caps"] = {"descent": 3, "stirring": 5, "awakening": 5}
shards["drops"]["_difficulty_caps"] = "GDD: Descent drops shards up to the plain grade; Perfect and Cosmic from Stirring on. Refining in the Zahir isn't capped."
save("data/shards.json", shards, snl)
print("hell resistances changed on", changed, "monster types")
