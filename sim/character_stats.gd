class_name CharacterStats
extends RefCounted
## A character's numbers: stats, level, XP, life and mana, plus the derived
## values combat needs. Equipment bonuses arrive through apply_equipment().
## No scene dependencies.

var class_id: String
var clvl := 1
var xp := 0
var unspent_points := 0

# Points the character owns (allocation and serums). Items add on top.
var base_str: int
var base_mag: int
var base_dex: int
var base_vit: int

var life: float
var mana: float

## Summed powers from equipped items whose requirements are met.
var bonus: Dictionary = {}
var weapon_min_damage := 1
var weapon_max_damage := 1
var item_armor := 0
var has_shield := false
## Equipped items currently giving their bonuses.
var active_items: Array[Item] = []
## Learned pattern levels (data-cores raise them, up to 15): id -> level.
var patterns: Dictionary = {}
## What right-click casts: { type: "pattern" | "skill" | "scroll" | "staff", id }.
var selected: Dictionary = {}
## Max psi lost for good (monoliths that teach a pattern take a tenth, D1 Fascinating).
var max_mana_penalty := 0
## F5-F8 pattern hotkeys, same shape as `selected` (empty when unassigned).
var hotkeys: Array = [{}, {}, {}, {}]
## Hronir this character has learned (from logs and inscribed data-cores); only these can form.
var hronir_known: Array[String] = []
## The hardest difficulty this character may play (an index into
## GameData.DIFFICULTIES): killing the Avatar unlocks the next (GDD).
var difficulty_unlocked := 0
## The hero's name (D1); "" for one saved before names existed.
var hero_name := ""


func _init(new_class_id: String) -> void:
	class_id = new_class_id
	var base: Dictionary = _class()["base"]
	base_str = int(base["str"])
	base_mag = int(base["mag"])
	base_dex = int(base["dex"])
	base_vit = int(base["vit"])
	for id: String in _class()["start_patterns"]:
		patterns[id] = int(_class()["start_patterns"][id])
	# D1: a class that starts with a spell has it readied, otherwise its skill.
	if not patterns.is_empty():
		selected = { "type": "pattern", "id": patterns.keys()[0] }
	else:
		selected = { "type": "skill", "id": skill() }
	apply_equipment([])
	life = max_life()
	mana = max_mana()


func _class() -> Dictionary:
	return GameData.character_class(class_id)


func b(power: String) -> int:
	return int(bonus.get(power, 0))


func strength() -> int:
	return base_str + b("strength") + b("all_stats")


func magic() -> int:
	return base_mag + b("magic") + b("all_stats")


func dexterity() -> int:
	return base_dex + b("dexterity") + b("all_stats")


func vitality() -> int:
	return base_vit + b("vitality") + b("all_stats")


## D1: base Vitality and Vitality from items give life at different rates.
func max_life() -> float:
	var c := _class()
	var item_vit := b("vitality") + b("all_stats")
	return maxf(c["adj_life"] + c["lvl_life"] * clvl + c["chr_life"] * base_vit
		+ c["itm_life"] * item_vit + b("life"), 1.0)


func max_mana() -> float:
	var c := _class()
	if b("no_mana") > 0:
		return 0.0
	var item_mag := b("magic") + b("all_stats")
	return maxf(c["adj_mana"] + c["lvl_mana"] * clvl + c["chr_mana"] * base_mag
		+ c["itm_mana"] * item_mag + b("mana") - max_mana_penalty, 0.0)


func is_dead() -> bool:
	return life <= 0.0


func armor_class() -> int:
	return item_armor + dexterity() / int(GameData.combat()["armor_dex_divisor"])


## D1 GetRangedToHit (armor piercing counted once, as for melee).
func ranged_to_hit() -> int:
	return int(_class()["base_ranged_to_hit"]) + clvl + dexterity() + b("to_hit") + b("armor_pierce")


## D1 GetMagicToHit: Magic plus the class base. Distance and monster level come off in Combat.
func magic_to_hit() -> int:
	return int(_class()["base_psionic_to_hit"]) + magic()


func melee_to_hit() -> int:
	return int(_class()["base_melee_to_hit"]) + clvl + dexterity() / 2 + b("to_hit") + b("armor_pierce")


## Character damage bonus added to every hit (D1's _pDamageMod), melee or ranged.
func damage_mod() -> int:
	var m: Dictionary = _class()["damage_mod"]
	return clvl * (strength() * int(m["str"]) + dexterity() * int(m["dex"])) / int(m["divisor"])


func block_chance(monster_level: int) -> int:
	var c := GameData.combat()
	var chance := dexterity() + int(_class()["block_bonus"]) \
		+ int(c["block_level_factor"]) * clvl \
		- int(c["block_monster_level_factor"]) * monster_level
	return clampi(chance, 0, 100)


## D1 GetBlockChance(false) against missiles: no level bonus, and the
## monster's level above yours counts against you.
func ranged_block_chance(monster_level: int) -> int:
	var chance := dexterity() + int(_class()["block_bonus"]) - 2 * (monster_level - clvl)
	return clampi(chance, 0, 100)


func resistance(element: String) -> int:
	if b("no_resist") > 0:
		return 0  # D1 ALLRESZERO (The Last Light)
	# A penalty per difficulty (data: 0, D1's rule; the GDD's -20/-50 is D2's).
	var penalty := int(GameData.difficulty_data()["resist_penalty"])
	return clampi(b("resist_" + element) + b("resist_all") - penalty, 0, int(GameData.combat()["resistance_cap"]))


func light_radius() -> int:
	var r := int(GameData.combat()["player_light_radius"]) + b("light_radius")
	return maxi(r + r * b("light_radius_percent") / 100, 1)  # Starless halves it


func has_critical_strike() -> bool:
	return _class()["critical_strike"]


func meets_requirements(item: Item) -> bool:
	var req := item.requirements(self)
	return strength() >= req["str"] and magic() >= req["mag"] and dexterity() >= req["dex"]


## Recomputes every item bonus. D1: an item whose requirements aren't met
## gives nothing, judged against stats that include all equipped items.
func apply_equipment(items: Array) -> void:
	_sum_items(items)
	var active: Array[Item] = []
	for item: Item in items:
		if meets_requirements(item):
			active.append(item)
	_sum_items(active)
	active_items = active
	life = minf(life, max_life())
	mana = minf(mana, max_mana())


func _sum_items(items: Array) -> void:
	bonus = {}
	var loot := GameData.loot()
	weapon_min_damage = int(loot["unarmed_min_damage"])
	weapon_max_damage = int(loot["unarmed_max_damage"])
	item_armor = 0
	has_shield = false
	var worn := _sets_worn(items)
	for item: Item in items:
		if item.is_weapon():
			weapon_min_damage = item.min_damage()
			weapon_max_damage = item.max_damage()
		if item.is_shield():
			has_shield = true
		item_armor += item.effective_armor()
		# The Sleeper's Tithe: its pieces' curses halve at 2 pieces and lift when whole.
		var curse_scale := 1.0
		if item.set_piece != "" and item.set_data().get("curse_scale", false):
			var n: int = worn[item.set_id()].size()
			curse_scale = 0.0 if n >= item.set_data()["pieces"].size() else (0.5 if n >= 2 else 1.0)
		# Affixes, relic and set powers, then whatever the item's sockets hold.
		for a in item.affixes() + item.socket_powers():
			var roll: Dictionary = a["roll"]
			var v := int(roll.get("value", 0))
			if curse_scale < 1.0 and (v < 0 or (a["data"]["power"] == "damage_taken" and v > 0)):
				roll = { "value": int(int(roll["value"]) * curse_scale) }
			_apply_power(a["data"], roll)
	# D2 set bonuses: each step whose piece count is reached, and the full set on top.
	var set_armor := 0
	for set_id: String in worn:
		var data: Dictionary = GameData.table("sets")["sets"][set_id]
		var powers: Array = []
		for count: String in data["bonuses"]:
			if worn[set_id].size() >= int(count):
				powers.append_array(data["bonuses"][count])
		if worn[set_id].size() >= data["pieces"].size():
			powers.append_array(data["full"])
		for power: Dictionary in powers:
			if power["power"] == "armor_percent":
				set_armor += int(power["value"])
			else:
				_apply_power(power, { "value": int(power.get("value", 0)) })
	item_armor += item_armor * set_armor / 100


## Distinct set pieces among `items`, by set: { set_id: [piece ids] }. Two
## copies of the same piece count once, as in D2.
func _sets_worn(items: Array) -> Dictionary:
	var worn := {}
	for item: Item in items:
		if item.set_piece == "":
			continue
		if not worn.has(item.set_id()):
			worn[item.set_id()] = []
		if not item.set_piece in worn[item.set_id()]:
			worn[item.set_id()].append(item.set_piece)
	return worn


## The pieces of `set_id` giving their bonuses now (for the tooltip).
func set_pieces_worn(set_id: String) -> Array[String]:
	var result: Array[String] = []
	result.assign(_sets_worn(active_items).get(set_id, []))
	return result


func _apply_power(data: Dictionary, roll: Dictionary) -> void:
	var power: String = data["power"]
	match power:
		"to_hit_damage":
			_add("damage_percent", int(roll["value"]))
			_add("to_hit", int(roll["to_hit"]))
		"armor_percent", "armor_flat":
			pass  # already in effective_armor()
		"thermal_damage", "arc_damage", "void_damage", "thermal_shots", "arc_shots", "void_shots", "thorns", "void_thorns":
			_add(power + "_min", int(data["min"]))
			_add(power + "_max", int(data["max"]))
		"attack_speed", "hit_recovery", "life_steal", "mana_steal", "block_speed", "ring_on_hit":
			# D1 flags: the strongest one wins, they don't stack.
			bonus[power] = maxi(b(power), int(roll["value"]))
		"indestructible", "no_mana", "half_trap_damage", "knockback", 				"dark_sight", "pierce", "no_knockback", "cast_speed", "ignore_armor", "null_shell", "sure_disarm", 				"no_str_req", "triple_vs_demons", "one_handed", "life_drain", "no_resist":
			bonus[power] = 1
		_:
			_add(power, int(roll.get("value", 0)))


func _add(power: String, amount: int) -> void:
	bonus[power] = b(power) + amount


func xp_for_next_level() -> int:
	var table := GameData.xp_thresholds()
	return int(table[mini(clvl - 1, table.size() - 1)])


## Adds already-scaled XP. Returns the number of levels gained.
func add_xp(amount: int) -> int:
	var cap := int(GameData.combat()["level_cap"])
	if clvl >= cap:
		return 0
	xp = mini(xp + amount, int(GameData.xp_thresholds()[cap - 2]))
	var gained := 0
	while clvl < cap and xp >= xp_for_next_level():
		clvl += 1
		gained += 1
		unspent_points += int(GameData.combat()["stat_points_per_level"])
	if gained > 0:
		# D1 refills life and mana on level-up.
		life = max_life()
		mana = max_mana()
	return gained


## Applies a hit after the item "damage from enemies" modifier (minimum 1).
func take_damage(amount: float) -> float:
	var final := maxf(amount + b("damage_taken"), 1.0)
	# Varga's Vestments: part of each hit is paid from psi while there is psi.
	if b("mana_shield") > 0 and mana > 0.0:
		var drawn := minf(mana, final * b("mana_shield") / 100.0)
		mana -= drawn
		final -= drawn
	life = maxf(life - final, 0.0)
	return final


## D1 elixir: +1 to a base stat, up to the class maximum. False if already maxed.
func use_serum(stat: String) -> bool:
	return _raise(stat)


func base_stat(stat: String) -> int:
	match stat:
		"str": return base_str
		"mag": return base_mag
		"dex": return base_dex
		"vit": return base_vit
	return 0


func can_raise(stat: String) -> bool:
	return base_stat(stat) < int(_class()["max"][stat])


## Spends one of the points from levelling on a stat (D1 allocation). False
## if there is none to spend or the stat is at the class maximum.
func spend_point(stat: String) -> bool:
	if unspent_points <= 0 or not _raise(stat):
		return false
	unspent_points -= 1
	return true


## Moves a base stat by `delta`, kept between 0 and the class maximum
## (monoliths and pools, D1 ModifyPlrStr and friends).
func adjust_base(stat: String, delta: int) -> void:
	var step := 1 if delta > 0 else -1
	for i in absi(delta):
		if step > 0:
			_raise(stat)
		elif base_stat(stat) > 0:
			var life_before := max_life()
			var mana_before := max_mana()
			match stat:
				"str": base_str -= 1
				"mag": base_mag -= 1
				"dex": base_dex -= 1
				"vit": base_vit -= 1
			life = maxf(life + max_life() - life_before, 1.0)
			mana = maxf(mana + max_mana() - mana_before, 0.0)


## +1 to a base stat. D1 ModifyPlrVit / ModifyPlrMag: current life or mana
## rise with the maximum.
func _raise(stat: String) -> bool:
	if not can_raise(stat):
		return false
	var life_before := max_life()
	var mana_before := max_mana()
	match stat:
		"str": base_str += 1
		"mag": base_mag += 1
		"dex": base_dex += 1
		"vit": base_vit += 1
	life += max_life() - life_before
	mana += max_mana() - mana_before
	return true


# --- patterns ----------------------------------------------------------------

func skill() -> String:
	return _class()["skill"]


## The level learned from data-cores (0 if unknown).
func pattern_base(id: String) -> int:
	return int(patterns.get(id, 0))


func knows(id: String) -> bool:
	return pattern_base(id) > 0


## D1 GetSpellLevel: learned level plus item bonuses, never below 0. Casting
## an unknown pattern from a scroll or staff uses the bonuses alone.
func pattern_level(id: String) -> int:
	return maxi(pattern_base(id) + b("pattern_levels"), 0)


## Reading a data-core: +1 level, up to the maximum. False at the maximum.
func learn(id: String) -> bool:
	if pattern_base(id) >= Patterns.max_level():
		return false
	patterns[id] = pattern_base(id) + 1
	return true


func heal(amount: float) -> void:
	life = minf(life + amount, max_life())


func restore_mana(amount: float) -> void:
	mana = minf(mana + amount, max_mana())


## D1 RestorePartialLife / Mana, then the full versions. `potency` scales a
## partial restore for the smaller injectors (minor 0.5, lesser 0.75).
func use_injector(use: String, rng: GameRng, potency := 1.0) -> void:
	var c := _class()
	var partial_life := func() -> float:
		var whole := int(max_life())
		return (whole / 8 + (rng.range_int(0, whole / 4 - 1) if whole >= 8 else 0)) * float(c["restore_life"]) * potency
	var partial_mana := func() -> float:
		var whole := int(max_mana())
		return (whole / 8 + (rng.range_int(0, whole / 4 - 1) if whole >= 8 else 0)) * float(c["restore_mana"]) * potency
	match use:
		"heal": heal(partial_life.call())
		"full_heal": heal(max_life())
		"mana": restore_mana(partial_mana.call())
		"full_mana": restore_mana(max_mana())
		"rejuv":
			heal(partial_life.call())
			restore_mana(partial_mana.call())
		"full_rejuv":
			heal(max_life())
			restore_mana(max_mana())
