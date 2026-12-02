class_name Combat
extends RefCounted
## D1 combat resolution. Every rule reads its constants from data/combat.json.


static func player_melee_hit_chance(stats: CharacterStats, monster_ac: int) -> int:
	var c := GameData.combat()
	# A Zhae glyph in the weapon ignores the target's armour.
	if stats.b("ignore_armor") > 0:
		monster_ac = 0
	return clampi(stats.melee_to_hit() - monster_ac,
		int(c["player_hit_chance_min"]), int(c["player_hit_chance_max"]))


## Returns { hit: bool, damage: int, critical: bool }. Elemental damage from
## items is added unless the monster is immune to that element.
static func roll_player_melee(stats: CharacterStats, monster_ac: int, rng: GameRng, immunities: Array = []) -> Dictionary:
	var result := { "hit": false, "damage": 0, "critical": false }
	if rng.percent() >= player_melee_hit_chance(stats, monster_ac):
		return result
	var damage := rng.range_int(stats.weapon_min_damage, stats.weapon_max_damage)
	damage += damage * stats.b("damage_percent") / 100
	damage += stats.b("damage_flat")
	damage += stats.damage_mod()
	if stats.has_critical_strike() and rng.percent() < stats.clvl:
		damage *= 2
		result["critical"] = true
	damage = maxi(damage, 1)
	for element in ["thermal", "arc", "void"]:
		var hi := stats.b(element + "_damage_max")
		if hi > 0 and not (element in immunities):
			damage += rng.range_int(stats.b(element + "_damage_min"), hi)
	result["hit"] = true
	result["damage"] = damage
	return result


## D1 has no upper cap here: a value of 100 or more always hits.
static func monster_hit_chance(monster_to_hit: int, monster_level: int, clvl: int, player_ac: int, dlvl: int) -> int:
	var c := GameData.combat()
	var chance := monster_to_hit + int(c["monster_hit_base"]) \
		+ int(c["monster_hit_level_factor"]) * (monster_level - clvl) - player_ac
	return maxi(chance, monster_min_hit(dlvl))


static func monster_min_hit(dlvl: int) -> int:
	var c := GameData.combat()
	var by_level: Dictionary = c["monster_min_hit_by_dlvl"]
	return int(by_level.get(str(dlvl), c["monster_min_hit_default"]))


## Returns { hit: bool, blocked: bool, damage: float }.
static func roll_monster_melee(monster: Dictionary, stats: CharacterStats, dlvl: int, can_block: bool, rng: GameRng) -> Dictionary:
	var result := { "hit": false, "blocked": false, "damage": 0.0 }
	var level := int(monster["level"])
	var chance := monster_hit_chance(int(monster["to_hit"]), level, stats.clvl, stats.armor_class(), dlvl)
	if rng.percent() >= chance:
		return result
	if can_block and stats.has_shield and rng.percent() < stats.block_chance(level):
		result["blocked"] = true
		return result
	result["hit"] = true
	result["damage"] = maxf(rng.range_float(monster["min_damage"], monster["max_damage"]), 1.0)
	return result


static func monster_is_hard_hit(damage: float, monster_level: int) -> bool:
	return damage >= monster_level + int(GameData.combat()["monster_hard_hit_level_bonus"])


static func player_is_hard_hit(damage: float, clvl: int) -> bool:
	return damage >= clvl


static func roll_monster_life(monster: Dictionary, rng: GameRng) -> float:
	var life := float(rng.range_int(int(monster["life_min"]), int(monster["life_max"])))
	return maxf(life / float(GameData.combat()["single_player_monster_life_divisor"]), 1.0)


static func xp_award(base_xp: int, monster_level: int, clvl: int) -> int:
	var factor: float = GameData.combat()["xp_level_delta_factor"]
	return maxi(int(base_xp * (1.0 + (monster_level - clvl) * factor)), 0)


## D1 PlayerMHit for a monster's arrow: no upper cap, distance lowers it.
static func monster_missile_hit_chance(monster_to_hit: int, monster_level: int, clvl: int, player_ac: int, distance: int, dlvl: int) -> int:
	var c := GameData.combat()
	var chance := monster_to_hit + int(c["monster_hit_level_factor"]) * (monster_level - clvl) 		+ int(c["monster_missile_hit_base"]) - int(c["monster_missile_distance_factor"]) * distance - player_ac
	var by_level: Dictionary = c["monster_missile_min_hit_by_dlvl"]
	return maxi(chance, int(by_level.get(str(dlvl), c["monster_missile_min_hit_default"])))


## Returns { hit, blocked, damage } for a monster missile reaching the player.
static func roll_monster_missile(monster: Dictionary, stats: CharacterStats, distance: int, dlvl: int, can_block: bool, rng: GameRng) -> Dictionary:
	var result := { "hit": false, "blocked": false, "damage": 0.0 }
	var level := int(monster["level"])
	if rng.percent() >= monster_missile_hit_chance(int(monster["to_hit"]), level, stats.clvl, stats.armor_class(), distance, dlvl):
		return result
	if can_block and stats.has_shield and rng.percent() < stats.ranged_block_chance(level):
		result["blocked"] = true
		return result
	result["hit"] = true
	result["damage"] = maxf(rng.range_float(monster["min_damage"], monster["max_damage"]), 1.0)
	return result


## D1 MonsterMHit for a pattern: Magic plus the class base, less twice the
## monster's level and the distance, clamped 5-95.
static func psionic_hit_chance(stats: CharacterStats, monster_level: int, distance: int) -> int:
	var c := GameData.combat()
	return clampi(stats.magic_to_hit() - 2 * monster_level - distance,
		int(c["player_hit_chance_min"]), int(c["player_hit_chance_max"]))


## D1 MonsterMHit for a player's shot: ranged to-hit less the monster's armor
## and half the distance squared.
static func player_ranged_hit_chance(stats: CharacterStats, monster_ac: int, distance: int) -> int:
	var c := GameData.combat()
	if stats.b("ignore_armor") > 0:
		monster_ac = 0
	return clampi(stats.ranged_to_hit() - monster_ac - distance * distance / 2,
		int(c["player_hit_chance_min"]), int(c["player_hit_chance_max"]))


## Returns { hit: bool, damage: int } for a player's shot. D1: weapon damage,
## +% and flat item damage, then the character bonus (in full for the Scout,
## half for the others). Elemental shot damage is added unless immune.
static func roll_player_ranged(stats: CharacterStats, monster_ac: int, distance: int, rng: GameRng, immunities: Array = []) -> Dictionary:
	var result := { "hit": false, "damage": 0 }
	if rng.percent() >= player_ranged_hit_chance(stats, monster_ac, distance):
		return result
	var damage := rng.range_int(stats.weapon_min_damage, stats.weapon_max_damage)
	damage += damage * stats.b("damage_percent") / 100 + stats.b("damage_flat")
	damage += stats.damage_mod() / int(GameData.character_class(stats.class_id)["ranged_damage_mod_divisor"])
	damage = maxi(damage, 1)
	for element in ["thermal", "arc", "void"]:
		var hi := stats.b(element + "_shots_max")
		if hi > 0 and not (element in immunities):
			damage += rng.range_int(stats.b(element + "_shots_min"), hi)
	result["hit"] = true
	result["damage"] = damage
	return result

## D1 PlayerMHit for a monster spell (Pale Researchers' bolts, SIGMA's arcs):
## 40 + twice the level gap - twice the distance, with the missile floor. Only a
## character with no resistance to the element can block it, and the damage
## is cut by that resistance. `element` is thermal, arc or void.
static func roll_monster_spell(monster: Dictionary, element: String, stats: CharacterStats, distance: int, dlvl: int, can_block: bool, rng: GameRng) -> Dictionary:
	var c := GameData.combat()
	var result := { "hit": false, "blocked": false, "damage": 0.0 }
	var level := int(monster["level"])
	var chance := int(c["monster_spell_hit_base"]) + 2 * (level - stats.clvl) - 2 * distance
	var by_level: Dictionary = c["monster_missile_min_hit_by_dlvl"]
	chance = maxi(chance, int(by_level.get(str(dlvl), c["monster_missile_min_hit_default"])))
	if rng.percent() >= chance:
		return result
	var resist := 0 if element == "" or element == "none" else stats.resistance(element)
	if resist <= 0 and can_block and stats.has_shield and rng.percent() < stats.ranged_block_chance(level):
		result["blocked"] = true
		return result
	result["hit"] = true
	var damage := rng.range_float(monster["min_damage"], monster["max_damage"])
	result["damage"] = maxf(damage - damage * resist / 100.0, 1.0)
	return result


## Elemental damage after the character's resistance (D1: a straight percent cut).
static func resisted(damage: float, element: String, stats: CharacterStats) -> float:
	if element == "" or element == "none":
		return damage
	return maxf(damage - damage * stats.resistance(element) / 100.0, 1.0)
