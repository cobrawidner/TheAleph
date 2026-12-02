class_name Patterns
extends RefCounted
## Psionic patterns (D1's spells) and the class skills: mana cost, data-core
## requirements, damage rolls, Field Repair and Recharge. Numbers live in
## data/patterns.json; the formulas follow D1 (DevilutionX, numbers only).


static func cfg() -> Dictionary:
	return GameData.table("patterns")


static func ids() -> Array[String]:
	var result: Array[String] = []
	for key: String in cfg()["patterns"]:
		result.append(key)
	return result


static func is_skill(id: String) -> bool:
	return cfg()["skills"].has(id)


static func exists(id: String) -> bool:
	return cfg()["patterns"].has(id) or is_skill(id)


static func data(id: String) -> Dictionary:
	if is_skill(id):
		return cfg()["skills"][id]
	return cfg()["patterns"][id]


static func display_name(id: String) -> String:
	return data(id)["name"]


static func effects() -> Dictionary:
	return cfg()["effects"]


static func max_level() -> int:
	return int(cfg()["max_level"])


## D1 GetManaAmount: the base cost, less mana_adj per level above 1 (halved for
## Ember Lance), Mend adds twice the character level, times the class factor,
## never below the pattern's minimum. Skills cost nothing.
static func mana_cost(id: String, level: int, stats: CharacterStats) -> int:
	if is_skill(id):
		return 0
	var p := data(id)
	var adj := maxi(level - 1, 0) * int(p["mana_adj"])
	if id == "ember_lance":
		adj /= 2
	var whole := int(p["mana"]) - adj
	if p["kind"] == "heal":
		whole += 2 * stats.clvl
	var amount := int(maxi(whole, 0) * float(GameData.character_class(stats.class_id)["mana_cost"]))
	return maxi(amount, int(p["min_mana"]))


## D1: a data-core needs the pattern's Magic, plus 20% (compounded) for every
## level already known, capped at 255.
static func data_core_requirement(id: String, known_level: int) -> int:
	var req := int(data(id)["req_mag"])
	var growth := int(cfg()["book_req_growth_percent"])
	for i in known_level:
		req += growth * req / 100
		if req + growth * req / 100 > 255:
			return 255
	return req


## D1 ScaleSpellEffect: +1/8 per pattern level, compounded.
static func scale(base: int, level: int) -> int:
	for i in level:
		base += base / 8
	return base


## D1 GenerateRnd(n): 0..n-1 (0 when n <= 0).
static func rnd(rng: GameRng, n: int) -> int:
	return rng.range_int(0, n - 1) if n > 0 else 0


## D1 GenerateRndSum: `count` rolls of rnd(range) added up.
static func rnd_sum(rng: GameRng, range_size: int, count: int) -> int:
	var total := 0
	for i in count:
		total += rnd(rng, range_size)
	return total


## D1 Firebolt damage, rolled when the lance is made.
static func ember_damage(stats: CharacterStats, level: int, rng: GameRng) -> int:
	return rnd(rng, 10) + stats.magic() / 8 + level + 1


## D1 Charged Bolt damage per spark.
static func spark_damage(stats: CharacterStats, rng: GameRng) -> int:
	return rnd(rng, stats.magic() / 4) + 1


static func spark_count(level: int) -> int:
	return level / 2 + int(effects()["sparks_base"])


## D1 Lightning: damage each tick a monster stands in a segment.
static func conduit_damage(stats: CharacterStats, rng: GameRng) -> int:
	return rnd(rng, 2) + rnd(rng, stats.clvl) + 2


## D1 Fire Wall: damage per tick, in 1/64 life.
static func threshold_damage_64(stats: CharacterStats, rng: GameRng) -> int:
	return (rnd_sum(rng, 10, 2) + 2 + stats.clvl) * 8


## D1 Flash: damage per tick to each neighbouring tile, in 1/64 life.
static func pulse_damage_64(stats: CharacterStats, level: int, rng: GameRng) -> int:
	var dmg := scale(rnd_sum(rng, 20, stats.clvl + 1) + stats.clvl + 1, level)
	return dmg + dmg / 2


## D1 Healing: life restored, times the class's spell restore factor.
static func mend_amount(stats: CharacterStats, level: int, rng: GameRng) -> float:
	var hp := rnd(rng, 10) + 1
	hp += rnd_sum(rng, 4, stats.clvl) + stats.clvl
	hp += rnd_sum(rng, 6, level) + level
	return hp * float(GameData.character_class(stats.class_id)["restore_life"])


## D1 Firebolt speed: faster with level.
static func bolt_speed(level: int) -> float:
	var e := effects()
	return float(e["bolt_speed_base"]) + mini(level * int(e["bolt_speed_per_level"]), int(e["bolt_speed_level_cap"]))


## How long each Threshold tile burns, in ticks (D1 Fire Wall).
static func wall_ticks(level: int) -> int:
	var e := effects()
	var ticks := int(e["wall_base_ticks"])
	if level > 0:
		ticks *= level + 1
	return ticks * int(e["wall_tick_scale"])


## Damage range a pattern shows in the pattern book ([min, max], or [] if none).
static func damage_range(id: String, level: int, stats: CharacterStats) -> Array[int]:
	match id:
		"ember_lance":
			var lo := stats.magic() / 8 + level + 1
			return [lo, lo + 9]
		"arc_spark":
			return [1, 1 + stats.magic() / 4]
		"conduit":
			return [2, 2 + stats.clvl]
		"threshold":
			var lo := 2 * stats.clvl + 4
			return [lo, lo + 36]
		"pulse":
			var lo := scale(stats.clvl, level)
			lo += lo / 2
			return [lo, lo * 2]
		"mend":
			var f := float(GameData.character_class(stats.class_id)["restore_life"])
			return [int((stats.clvl + level + 1) * f), int((4 * stats.clvl + 6 * level + 10) * f)]
		"nova_shell":
			return [scale(2 * stats.clvl + 4, level), scale(2 * (stats.clvl + 18) + 4, level)]
		"sentinel_drone":
			return [scale(stats.clvl / 2 + 1, level), scale(stats.clvl / 2 + 10, level)]
		"chain_arc":
			return [2, 2 + stats.clvl]
		"thermal_wave":
			return [stats.clvl + 1, stats.clvl + 10]
		"resonance_ring":
			return [scale((stats.clvl + 5) / 2, level), scale((stats.clvl + 30) / 2, level)]
		"unmaking":
			return [stats.clvl, 6 * stats.clvl]
	return []


## D1 Fireball (Nova Shell): 2 x (clvl + 2d10 from 0) + 4, scaled by level.
static func fireball_damage(stats: CharacterStats, level: int, rng: GameRng) -> int:
	return scale(2 * (stats.clvl + rnd_sum(rng, 10, 2)) + 4, level)


static func fireball_speed(level: int) -> float:
	var e := effects()
	return float(int(e["fireball_speed_base"]) + mini(level * 2, int(e["fireball_speed_cap"])))


## D1 Guardian (Sentinel Drone): how long it stands, and each firebolt's damage.
static func sentinel_ticks(stats: CharacterStats, level: int) -> int:
	var e := effects()
	var t := mini(level + stats.clvl / 2, int(e["guardian_cap"])) * int(e["guardian_tick_scale"])
	return maxi(t, int(e["guardian_min_ticks"]))


static func sentinel_damage(stats: CharacterStats, level: int, rng: GameRng) -> int:
	return scale(rnd(rng, 10) + stats.clvl / 2 + 1, level)


## D1 Chain Lightning: bolts to every monster within this many tiles.
static func chain_radius(level: int) -> int:
	var e := effects()
	return mini(level + int(e["chain_radius_base"]), int(e["chain_radius_cap"]))


## D1 Flame Wave (Thermal Wave): each segment burns for rnd(10) + clvl + 1.
static func wave_damage(stats: CharacterStats, rng: GameRng) -> int:
	return rnd(rng, 10) + stats.clvl + 1


static func wave_segments(level: int) -> int:
	return level / 2 + 2


## D1 Nova (Resonance Ring): (5d6 from 0 + clvl + 5) / 2, scaled.
static func ring_damage(stats: CharacterStats, level: int, rng: GameRng) -> int:
	return scale((rnd_sum(rng, 6, 5) + stats.clvl + 5) / 2, level)


## D1 Apocalypse (Unmaking): clvl x d6 (from 0) + clvl.
static func unmaking_damage(stats: CharacterStats, rng: GameRng) -> int:
	return rnd_sum(rng, 6, stats.clvl) + stats.clvl


## D1 Stone Curse (Stasis) and Infravision (Dark Sight) durations, in ticks.
static func stasis_ticks(level: int) -> int:
	var e := effects()
	return mini(level + int(e["stasis_base"]), int(e["stasis_cap"])) * int(e["stasis_tick_scale"])


static func dark_sight_ticks(level: int) -> int:
	return scale(int(effects()["dark_sight_base"]), level)


## D1 InitGolem: { life, armor, to_hit, min, max } for the Exo-Golem.
static func golem_stats(stats: CharacterStats, level: int) -> Dictionary:
	return { "life": 10.0 * level + 2.0 * stats.max_mana() / 3.0, "armor": int(effects()["golem_ac"]),
		"to_hit": 5 * (level + 8) + 2 * stats.clvl, "min": 2 * (level + 4), "max": 2 * (level + 8) }


## D1 RepairItem (the Marine's skill): restores durability but takes some of
## the maximum each pass. Returns false if the item fell apart.
static func field_repair(item: Item, clvl: int, rng: GameRng) -> bool:
	if item.indestructible or item.max_durability <= 0 or item.durability >= item.max_durability:
		return true
	var restored := 0
	while true:
		restored += clvl + rnd(rng, clvl)
		item.max_durability -= maxi(item.max_durability / (clvl + 9), 1)
		if item.max_durability <= 0:
			return false
		if restored + item.durability >= item.max_durability:
			break
	item.durability = mini(item.durability + restored, item.max_durability)
	return true


## D1 RechargeItem (the Psion's skill): refills charges, losing a maximum
## charge per pass. Returns false if the staff has nothing left to hold.
static func recharge(item: Item, clvl: int, rng: GameRng) -> bool:
	if item.pattern == "" or not item.is_weapon() or item.charges >= item.max_charges:
		return true
	var strength := rng.range_int(1, maxi(clvl / maxi(int(data(item.pattern)["staff_level"]), 1), 1))
	while true:
		item.max_charges -= 1
		if item.max_charges <= 0:
			item.charges = 0
			return false
		item.charges += strength
		if item.charges >= item.max_charges:
			break
	item.charges = mini(item.charges, item.max_charges)
	return true


## D1 GetStaffSpell's pick: a pattern a staff of this item level can carry.
static func roll_staff_pattern(item_level: int, rng: GameRng) -> String:
	var l := maxi(item_level / 2, 1)
	var pool: Array[String] = []
	for id in ids():
		var s := int(data(id)["staff_level"])
		if s != -1 and s <= l:
			pool.append(id)
	return pool[rnd(rng, pool.size())] if not pool.is_empty() else "ember_lance"


## D1 GetBookSpell's pick: a pattern a data-core of this item level can teach.
static func roll_book_pattern(item_level: int, rng: GameRng) -> String:
	var l := maxi(item_level, 1)
	var pool: Array[String] = []
	for id in ids():
		var s := int(data(id)["book_level"])
		if s != -1 and s <= l:
			pool.append(id)
	return pool[rnd(rng, pool.size())] if not pool.is_empty() else "ember_lance"
