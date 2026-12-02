class_name GameData
extends RefCounted
## Loads the JSON tables in res://data once and serves them read-only.
## Static so headless tests can use it without autoloads.

static var _cache: Dictionary = {}


static func table(table_name: String) -> Dictionary:
	if not _cache.has(table_name):
		var path := "res://data/%s.json" % table_name
		var text := FileAccess.get_file_as_string(path)
		var parsed: Variant = JSON.parse_string(text)
		assert(parsed is Dictionary, "Could not parse %s" % path)
		_cache[table_name] = parsed
	return _cache[table_name]


static func combat() -> Dictionary:
	return table("combat")


static func character_class(class_id: String) -> Dictionary:
	return table("classes")[class_id]


## The difficulty being played (GDD: Descent, Stirring, Awakening; D1's
## Normal, Nightmare, Hell). Monsters, gold, shard and glyph drops and the
## player's resistances follow it.
static var difficulty := "descent"
static var _scaled := {}

const DIFFICULTIES: Array[String] = ["descent", "stirring", "awakening"]


static func difficulty_data(id := "") -> Dictionary:
	return combat()["difficulties"][difficulty if id == "" else id]


## A monster type's numbers on the current difficulty (D1 InitMonster). The
## golem and other allies keep theirs.
static func monster(monster_id: String) -> Dictionary:
	var base: Dictionary = table("monsters")[monster_id]
	if difficulty == "descent" or base.get("ally", false):
		return base
	var key := difficulty + ":" + monster_id
	if not _scaled.has(key):
		_scaled[key] = scale_monster(base, difficulty_data())
	return _scaled[key]


static func scale_monster(base: Dictionary, d: Dictionary) -> Dictionary:
	var m := base.duplicate(true)
	m["life_min"] = int(base["life_min"]) * int(d["life_mult"]) + int(d["life_add"])
	m["life_max"] = int(base["life_max"]) * int(d["life_mult"]) + int(d["life_add"])
	m["min_damage"] = _scale_damage(base["min_damage"], d)
	m["max_damage"] = _scale_damage(base["max_damage"], d)
	# Special attacks scale the same way; one that deals no damage stays harmless.
	if base.get("special") is Dictionary and float(base["special"].get("max_damage", 0)) > 0:
		m["special"]["min_damage"] = _scale_damage(base["special"]["min_damage"], d)
		m["special"]["max_damage"] = _scale_damage(base["special"]["max_damage"], d)
	if base.get("special") is Dictionary and base["special"].has("to_hit"):
		m["special"]["to_hit"] = int(base["special"]["to_hit"]) + int(d["to_hit_add"])
	if base.has("void_beam"):
		m["void_beam"] = _scale_damage(base["void_beam"], d)
	m["armor_class"] = int(base["armor_class"]) + int(d["armor_add"])
	m["to_hit"] = int(base["to_hit"]) + int(d["to_hit_add"])
	m["level"] = int(base["level"]) + int(d["monster_level_add"])
	m["xp"] = (int(base["xp"]) + int(d["xp_add"])) * int(d["xp_mult"])
	if d == difficulty_data("awakening") and base.has("hell_immunities"):
		m["immunities"] = base["hell_immunities"].duplicate()
		m["resistances"] = base["hell_resistances"].duplicate()
	return m


static func _scale_damage(value: Variant, d: Dictionary) -> int:
	return int(value) * int(d["damage_mult"]) + int(d["damage_add"])


static func xp_thresholds() -> Array:
	return table("xp_table")["thresholds"]


static func loot() -> Dictionary:
	return combat()["loot"]


static func item_base(base_id: String) -> Dictionary:
	return table("items")[base_id]


static func affix(affix_id: String) -> Dictionary:
	return table("affixes")[affix_id]


## Ids of a table's entries, skipping "_note"-style keys.
static func ids(table_name: String) -> Array[String]:
	var result: Array[String] = []
	for key: String in table(table_name):
		if not key.begins_with("_"):
			result.append(key)
	return result


## The levels.json tier id holding dungeon level `dlvl` ("workings", "halcyon", ...).
static func tier_id(dlvl: int) -> String:
	var tiers: Dictionary = table("levels")["tiers"]
	for id: String in tiers:
		for d in tiers[id]["dlvls"]:
			if int(d) == dlvl:
				return id
	return ""


static func tier(dlvl: int) -> Dictionary:
	return table("levels")["tiers"].get(tier_id(dlvl), {})
