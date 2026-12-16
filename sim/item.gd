class_name Item
extends RefCounted
## One item instance: a base from items.json plus what was rolled for it.

enum Quality { NORMAL, MAGIC, RELIC, SET }

const WEAPON_FAMILIES := ["blade", "cutter", "breaker", "firearm", "psi_staff"]
## Powers whose effect is a fixed damage range rather than one rolled number.
const RANGE_POWERS := ["thermal_damage", "arc_damage", "thermal_shots", "arc_shots", "thorns", "void_thorns"]
# D2's item-name colours: white normal, grey socketed, blue magic, yellow rare,
# gold/tan unique (and runewords), green set.
const NAME_WHITE := Color8(255, 255, 255)
const NAME_GREY := Color8(105, 105, 105)
const NAME_BLUE := Color8(105, 105, 255)
const NAME_YELLOW := Color8(255, 255, 100)
const NAME_GOLD := Color8(199, 179, 119)
const NAME_GREEN := Color8(0, 252, 0)

var base_id: String
var quality := Quality.NORMAL
var ilvl := 1
var identified := true
var prefix_id := ""
var suffix_id := ""
## Rolled affix values by affix kind: { "prefix": { value, to_hit }, "suffix": {...} }
var rolls: Dictionary = {}
var armor := 0
var durability := 0
var max_durability := 0
var indestructible := false
var quantity := 1
## Which of the base's art looks this item has (rings and amulets roll one of three).
var look := 0
## The psionic pattern a psi-staff holds charges of, or a data-core teaches.
var pattern := ""
var charges := 0
var max_charges := 0
## The relic this item is (relics.json), or "".
var relic_id := ""
## The set piece this item is (sets.json piece id), or "".
var set_piece := ""
## Value added when made: a staff's charges or a data-core's pattern (D1 _ivalue additions).
var extra_value := 0
## Max damage gained or lost from monoliths (D1 Weird and Gloomy shrines change _iMaxDam).
var damage_bonus := 0
## D2 sockets: how many the item has, and the shard base ids filling them in order.
var sockets := 0
var socketed: Array[String] = []
## The Hronir (D2 runeword) this item has become, or "".
var hronir_id := ""
## An inscribed data-core: the Hronir reading it teaches, or "".
var teaches_hronir := ""
## Communion (the Zahir): offered once; the extra property it gained, { power, value }, or {}.
var communed := false
var communion: Dictionary = {}
## The Zahir's own 3 x 4 box (null for every other item).
var box: Inventory

const NAME_COMMUNED := Color(0.62, 0.4, 0.85)


static func create(new_base_id: String) -> Item:
	var item := Item.new()
	item.base_id = new_base_id
	return item


func base() -> Dictionary:
	return GameData.item_base(base_id)


func family() -> String:
	return base()["family"]


func slot() -> String:
	return base().get("slot", "")


func size() -> Vector2i:
	var s: Array = base()["size"]
	return Vector2i(int(s[0]), int(s[1]))


func is_gold() -> bool:
	return family() == "gold"


func is_usable() -> bool:
	return family() == "usable"


func is_data_core() -> bool:
	return family() == "data_core"


func is_scroll() -> bool:
	return is_usable() and base()["use"] == "scroll"


## The pattern this item casts or teaches, if any (scans and beacons are scrolls of Analyze and Recall).
func pattern_id() -> String:
	if pattern != "":
		return pattern
	if is_usable():
		match base()["use"]:
			"scroll": return base()["pattern"]
			"identify": return "analyze"
			"portal": return "recall"
	return ""


## The base value plus what the pattern added; affix multipliers apply to this.
func base_value() -> int:
	return int(base().get("value", 0)) + extra_value


func is_equipment() -> bool:
	return slot() != ""


func is_shard() -> bool:
	return family() == "shard"


func is_glyph() -> bool:
	return family() == "glyph"


## The Zahir can't be let go (GDD): not dropped, sold, stashed or destroyed.
func is_bound() -> bool:
	return base().get("bound", false)


func is_zahir() -> bool:
	return base_id == "zahir"


## The Zahir's box, made on first use.
func zahir_box() -> Inventory:
	if box == null:
		box = Zahir.new_box()
	return box


## Shards and glyphs both go into sockets.
func is_socketable() -> bool:
	return is_shard() or is_glyph()


func free_sockets() -> int:
	return sockets - socketed.size()


## Which column of a shard's table applies in this item (D2 gems: weapon,
## helm and body armour, shield). Rings and amulets have no sockets.
func socket_slot() -> String:
	if is_weapon():
		return "weapon"
	if is_shield():
		return "shield"
	return "armor"


## A shard's powers in an item of `slot` ("weapon", "armor", "shield"), as
## affix-shaped [{ data, roll }]: data has power (and min/max for damage).
## Elemental weapon damage becomes "<element>_damage", or "_shots" in a firearm.
static func shard_powers(shard_id: String, slot: String, firearm := false) -> Array[Dictionary]:
	var b := GameData.item_base(shard_id)
	var t: Dictionary = GameData.table("shards")["types"][b["shard_type"]]
	var g := int(b["grade"])
	var result: Array[Dictionary] = []
	for power: String in t[slot]:
		var v: Variant = t[slot][power][g]
		if v is Array:
			var name := power
			if power.ends_with("_hit"):
				name = power.trim_suffix("_hit") + ("_shots" if firearm else "_damage")
			result.append({ "data": { "power": name, "min": int(v[0]), "max": int(v[1]) }, "roll": { "value": int(v[1]) } })
		else:
			result.append({ "data": { "power": power }, "roll": { "value": int(v) } })
	return result


## A glyph's powers in a weapon or in armour (shields count as armour), affix-shaped.
static func glyph_powers(glyph_item_id: String, slot: String, firearm := false) -> Array[Dictionary]:
	var g: Dictionary = GameData.table("glyphs")["glyphs"][int(GameData.item_base(glyph_item_id)["glyph_index"])]
	return Item.power_list(g["weapon" if slot == "weapon" else "armor"], firearm)


## A { power: value or [min, max] } table as affix-shaped entries ("<el>_hit"
## becomes "_damage", or "_shots" in a firearm).
static func power_list(table: Dictionary, firearm := false) -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	for power: String in table:
		var v: Variant = table[power]
		if v is Array:
			var name := power
			if power.ends_with("_hit"):
				name = power.trim_suffix("_hit") + ("_shots" if firearm else "_damage")
			result.append({ "data": { "power": name, "min": int(v[0]), "max": int(v[1]) }, "roll": { "value": int(v[1]) } })
		else:
			result.append({ "data": { "power": power }, "roll": { "value": int(v) } })
	return result


## Everything the sockets give (shards and glyphs), then the Hronir's own
## bonuses if the glyphs formed one, as affix-shaped entries.
func socket_powers() -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	var firearm := family() == "firearm"
	for id in socketed:
		if GameData.item_base(id)["family"] == "glyph":
			result.append_array(Item.glyph_powers(id, socket_slot(), firearm))
		else:
			result.append_array(Item.shard_powers(id, socket_slot(), firearm))
	if hronir_id != "":
		result.append_array(Item.power_list(Hronir.data(hronir_id)["powers"], firearm))
	if not communion.is_empty():
		result.append({ "data": { "power": communion["power"] }, "roll": { "value": int(communion["value"]) } })
	return result


## D2 socketing: a shard or glyph goes into the next free socket, for good.
func can_socket(gem: Item) -> bool:
	return gem != null and gem.is_socketable() and is_equipment() and free_sockets() > 0


func add_shard(gem: Item) -> bool:
	if not can_socket(gem):
		return false
	socketed.append(gem.base_id)
	return true


func is_weapon() -> bool:
	return family() in WEAPON_FAMILIES


func is_shield() -> bool:
	return family() == "shield"


func is_two_handed() -> bool:
	return base().get("two_handed", false) and not has_power("one_handed")


## Whether one of this item's own powers (affixes, relic or set) is `power`.
func has_power(power: String) -> bool:
	for a in affixes():
		if a["data"]["power"] == power:
			return true
	return false


func relic() -> Dictionary:
	return GameData.table("relics")[relic_id] if relic_id != "" else {}


## Set pieces by piece id: { set_id, data } (built once from sets.json).
static var _pieces: Dictionary = {}


static func set_pieces() -> Dictionary:
	if _pieces.is_empty():
		var sets: Dictionary = GameData.table("sets")["sets"]
		for set_id: String in sets:
			for piece_id: String in sets[set_id]["pieces"]:
				_pieces[piece_id] = { "set_id": set_id, "data": sets[set_id]["pieces"][piece_id] }
	return _pieces


## This item's set piece data, or {}.
func set_piece_data() -> Dictionary:
	return set_pieces()[set_piece]["data"] if set_piece != "" else {}


## The set this item belongs to, or "".
func set_id() -> String:
	return set_pieces()[set_piece]["set_id"] if set_piece != "" else ""


func set_data() -> Dictionary:
	return GameData.table("sets")["sets"][set_id()] if set_piece != "" else {}


func min_damage() -> int:
	if relic().has("set_damage"):
		return int(relic()["set_damage"][0])
	return int(base().get("min_damage", 0))


func max_damage() -> int:
	var hi := int(base().get("max_damage", 0))
	if relic().has("set_damage"):
		hi = int(relic()["set_damage"][1])
	return maxi(hi + damage_bonus, min_damage())


## Magic and relic items hide their powers until identified.
func needs_identify() -> bool:
	return quality != Quality.NORMAL and not identified


## Stats needed to use the item. A data-core needs more Magic the better the
## reader already knows its pattern, so it takes the reader's stats.
func requirements(stats: CharacterStats = null) -> Dictionary:
	var b := base()
	var mag := int(b.get("req_mag", 0))
	if is_data_core() and pattern != "":
		mag = Patterns.data_core_requirement(pattern, stats.pattern_base(pattern) if stats != null else 0)
	elif is_weapon() and pattern != "":
		mag = maxi(mag, int(Patterns.data(pattern)["req_mag"]))  # D1: a staff needs its pattern's Magic
	var strength := 0 if has_power("no_str_req") else int(b.get("req_str", 0))  # D1 NOMINSTR
	return { "str": strength, "mag": mag, "dex": int(b.get("req_dex", 0)) }


## The base's name; amulets take the name of their look (Bio-sigil, Glyph-sigil, Choir sigil).
func base_name() -> String:
	var b := base()
	if b.get("look_names", false):
		return b["looks"][look]
	return b["name"]


func display_name() -> String:
	if is_gold():
		return "%d credits" % quantity
	if is_data_core() and teaches_hronir != "":
		return "Inscribed data-core"
	if is_data_core() and pattern != "":
		return "Data-core: %s" % Patterns.display_name(pattern)
	if hronir_id != "":
		return Hronir.data(hronir_id)["name"]
	if is_scroll():
		return "Pattern scroll: %s" % Patterns.display_name(pattern_id())
	if quality == Quality.RELIC and identified:
		return relic()["name"]
	if quality == Quality.SET and identified:
		return set_piece_data()["name"]
	if quality == Quality.MAGIC and identified:
		var name: String = base_name()
		if pattern != "":
			name = "%s of %s" % [name, Patterns.display_name(pattern)]
		if prefix_id != "":
			name = "%s %s" % [GameData.affix(prefix_id)["name"], name]
		if suffix_id != "":
			name = "%s of %s" % [name, GameData.affix(suffix_id)["name"]]
		return name
	if pattern != "":
		return "%s of %s" % [base_name(), Patterns.display_name(pattern)]  # D1 shows a staff's pattern before identification
	return base_name()


func name_color() -> Color:
	if hronir_id != "":
		return NAME_GOLD  # D2 shows runewords in gold
	match quality:
		Quality.MAGIC: return NAME_BLUE
		Quality.RELIC: return NAME_GOLD
		Quality.SET: return NAME_GREEN
	if sockets > 0:
		return NAME_GREY  # D2 shows a socketed normal item in grey
	return NAME_WHITE


## The affixes on this item as [{ data, roll }]. They apply whether or not the
## item is identified; identification only reveals them.
func affixes() -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	if quality == Quality.RELIC:
		var powers: Array = relic().get("powers", [])
		for i in powers.size():
			# A relic power with a range that isn't a range power rolled once when made.
			var roll: Dictionary = rolls.get("relic%d" % i, { "value": int(powers[i].get("value", 0)) })
			result.append({ "data": powers[i], "roll": roll })
		return result
	if quality == Quality.SET:
		for power: Dictionary in set_piece_data().get("powers", []):
			result.append({ "data": power, "roll": { "value": int(power.get("value", 0)) } })
		return result
	for kind in ["prefix", "suffix"]:
		var id: String = prefix_id if kind == "prefix" else suffix_id
		if id != "":
			result.append({ "data": GameData.affix(id), "roll": rolls[kind] })
	return result


## Armor after this item's own +% armor, plus flat armor from shards.
func effective_armor() -> int:
	var percent := 0
	for a in affixes():
		if a["data"]["power"] == "armor_percent":
			percent += int(a["roll"]["value"])
	var flat := 0
	for a in socket_powers():
		match a["data"]["power"]:
			"armor_flat": flat += int(a["roll"]["value"])
			"armor_percent": percent += int(a["roll"]["value"])  # Kesh and Oruk glyphs, Bulkhead
	return maxi(armor + armor * percent / 100 + flat, 0)


func tooltip_lines(stats: CharacterStats) -> Array[Dictionary]:
	var lines: Array[Dictionary] = []
	var dim := Color(0.75, 0.72, 0.66)
	if is_glyph():
		for pair in [["weapon", "In a weapon:"], ["armor", "In armour or a shield:"]]:
			lines.append({ "text": pair[1], "color": dim })
			for a in Item.glyph_powers(base_id, pair[0]):
				for text in Item.effect_text(a["data"], a["roll"]):
					lines.append({ "text": "  " + text, "color": NAME_BLUE })
		lines.append({ "text": "Place on an item with an empty socket", "color": Color(0.6, 0.57, 0.5) })
		return lines
	if is_shard():
		# D2 gem tooltip: what it gives in each kind of item.
		for pair in [["weapon", "In a weapon:"], ["armor", "In a helm or suit:"], ["shield", "In a shield:"]]:
			lines.append({ "text": pair[1], "color": dim })
			for a in Item.shard_powers(base_id, pair[0]):
				for text in Item.effect_text(a["data"], a["roll"]):
					lines.append({ "text": "  " + text, "color": NAME_BLUE })
		lines.append({ "text": "Place on an item with an empty socket", "color": Color(0.6, 0.57, 0.5) })
		return lines
	if is_gold() or is_usable() or is_data_core():
		if is_usable():
			lines.append({ "text": _usable_text(), "color": dim })
		if is_data_core() and teaches_hronir != "":
			lines.append({ "text": "Script you almost understand. Right-click to read it", "color": dim })
			return lines
		if is_data_core():
			lines.append({ "text": "Right-click to learn %s" % Patterns.display_name(pattern), "color": dim })
			if stats != null and stats.pattern_base(pattern) > 0:
				lines.append({ "text": "Known at level %d" % stats.pattern_base(pattern), "color": dim })
		var need: int = requirements(stats)["mag"]
		if need > 0:
			var ok := stats == null or stats.magic() >= need
			lines.append({ "text": "Requires %d Mag" % need, "color": dim if ok else Color(0.9, 0.25, 0.2) })
		return lines
	if hronir_id != "":
		# D2 runewords: the base's name under the word, then the glyphs in their order.
		lines.append({ "text": base_name(), "color": dim })
		var names: Array[String] = []
		for id in socketed:
			names.append(str(GameData.item_base(id)["name"]).trim_suffix(" Glyph"))
		lines.append({ "text": "'%s'" % " ".join(names), "color": NAME_GOLD })
	if is_weapon():
		lines.append({ "text": "Damage: %d-%d" % [min_damage(), max_damage()], "color": dim })
	if armor > 0:
		lines.append({ "text": "Armor: %d" % effective_armor(), "color": dim })
	if pattern != "":
		lines.append({ "text": "%s: %d/%d charges" % [Patterns.display_name(pattern), charges, max_charges], "color": dim })
	if indestructible:
		lines.append({ "text": "Indestructible", "color": dim })
	elif max_durability > 0:
		lines.append({ "text": "Durability: %d/%d" % [durability, max_durability], "color": dim })
	if quality != Quality.NORMAL:
		if identified:
			var color := NAME_BLUE
			match quality:
				Quality.RELIC: color = NAME_GOLD
				Quality.SET: color = NAME_GREEN
			for a in affixes():
				for text in Item.effect_text(a["data"], a["roll"]):
					lines.append({ "text": text, "color": color })
			if quality == Quality.RELIC and relic().has("flavor"):
				lines.append({ "text": relic()["flavor"], "color": Color(0.6, 0.55, 0.45) })
			if quality == Quality.SET:
				lines.append_array(_set_lines(stats))
		else:
			lines.append({ "text": "Not identified", "color": Color(0.85, 0.3, 0.25) })
	if not communion.is_empty():
		for text in Item.effect_text({ "power": communion["power"] }, { "value": int(communion["value"]) }):
			lines.append({ "text": text, "color": NAME_COMMUNED })
	if communed:
		lines.append({ "text": "Communed", "color": NAME_COMMUNED })
	if sockets > 0:
		# D2 lists what the sockets hold, then "Socketed (n)".
		for a in socket_powers():
			for text in Item.effect_text(a["data"], a["roll"]):
				lines.append({ "text": text, "color": NAME_BLUE })
		lines.append({ "text": "Socketed (%d)" % sockets + ("" if free_sockets() == 0 else ", %d empty" % free_sockets()), "color": dim })
		# A Hronir's powers show in gold.
		if hronir_id != "":
			for l in lines:
				if l["color"] == NAME_BLUE:
					l["color"] = NAME_GOLD
	var req := requirements(stats)
	var parts: Array[String] = []
	for key in ["str", "mag", "dex"]:
		if req[key] > 0:
			parts.append("%d %s" % [req[key], { "str": "Str", "mag": "Mag", "dex": "Dex" }[key]])
	if not parts.is_empty():
		var met := stats == null or stats.meets_requirements(self)
		lines.append({ "text": "Requires " + ", ".join(parts), "color": dim if met else Color(0.9, 0.25, 0.2) })
	return lines


## D2 set tooltip: the set's name, its pieces (green when worn), then each
## bonus, green once enough pieces are worn and greyed out until then.
func _set_lines(stats: CharacterStats) -> Array[Dictionary]:
	var lines: Array[Dictionary] = []
	var data := set_data()
	var worn: Array[String] = stats.set_pieces_worn(set_id()) if stats != null else []
	var grey := Color(0.42, 0.41, 0.39)
	lines.append({ "text": data["name"], "color": NAME_GOLD })
	for piece_id: String in data["pieces"]:
		lines.append({ "text": data["pieces"][piece_id]["name"], "color": NAME_GREEN if piece_id in worn else grey })
	var total: int = data["pieces"].size()
	var steps: Array = []
	for count: String in data["bonuses"]:
		steps.append([int(count), data["bonuses"][count], "%s pieces:" % count])
	steps.sort_custom(func(x: Array, y: Array) -> bool: return x[0] < y[0])
	steps.append([total, data["full"], "Full set:"])
	for step: Array in steps:
		var on: bool = worn.size() >= int(step[0])
		lines.append({ "text": step[2], "color": NAME_GREEN if on else grey })
		for power: Dictionary in step[1]:
			for text in Item.effect_text(power, { "value": int(power.get("value", 0)) }):
				lines.append({ "text": "  " + text, "color": NAME_GREEN if on else grey })
	if data.get("curse_scale", false):
		lines.append({ "text": "Curses halve at 2 pieces, lift when whole", "color": NAME_GREEN if worn.size() >= 2 else grey })
	return lines


func _usable_text() -> String:
	match base()["use"]:
		"heal": return "Restores some life"
		"full_heal": return "Restores all life"
		"mana": return "Restores some psi"
		"full_mana": return "Restores all psi"
		"rejuv": return "Restores some life and psi"
		"full_rejuv": return "Restores all life and psi"
		"identify": return "Right-click, then click an item to analyze it"
		"spectral": return "Permanently raises every attribute by 3"
		"serum": return "Permanently raises %s by 1" % { "str": "Strength", "mag": "Magic", "dex": "Dexterity", "vit": "Vitality" }[base()["stat"]]
		"portal": return "Opens a way back to the colony"
		"scroll": return "Casts %s once" % Patterns.display_name(pattern_id())
	return ""


static func effect_text(data: Dictionary, roll: Dictionary) -> Array[String]:
	var v := int(roll.get("value", 0))
	match data["power"]:
		"to_hit": return ["%+d to hit" % v]
		"damage_percent": return ["%+d%% damage" % v]
		"to_hit_damage": return ["%+d to hit" % int(roll["to_hit"]), "%+d%% damage" % v]
		"armor_percent": return ["%+d%% armor" % v]
		"resist_thermal": return ["Resist thermal %+d%%" % v]
		"resist_arc": return ["Resist arc %+d%%" % v]
		"resist_void": return ["Resist void %+d%%" % v]
		"resist_all": return ["Resist all %+d%%" % v]
		"mana": return ["%+d psi" % v]
		"life": return ["%+d life" % v]
		"strength": return ["%+d strength" % v]
		"magic": return ["%+d magic" % v]
		"dexterity": return ["%+d dexterity" % v]
		"vitality": return ["%+d vitality" % v]
		"all_stats": return ["%+d to all stats" % v]
		"damage_taken": return ["%+d damage from enemies" % v]
		"damage_flat": return ["%+d damage" % v]
		"durability_percent": return ["%+d%% durability" % v]
		"indestructible": return ["Indestructible"]
		"light_radius": return ["%+d light radius" % v]
		"thermal_damage": return ["Hits deal %d-%d thermal damage" % [data["min"], data["max"]]]
		"arc_damage": return ["Hits deal %d-%d arc damage" % [data["min"], data["max"]]]
		"thermal_shots": return ["Shots deal %d-%d thermal damage" % [data["min"], data["max"]]]
		"arc_shots": return ["Shots deal %d-%d arc damage" % [data["min"], data["max"]]]
		"thorns":
			if int(data["min"]) == int(data["max"]):
				return ["Attackers take %d damage" % data["max"]]
			return ["Attackers take %d-%d damage" % [data["min"], data["max"]]]
		"pattern_levels": return ["%+d to pattern levels" % v]
		"charges_multiplier": return ["x%d charges" % v]
		"no_mana": return ["All psi drained"]
		"half_trap_damage": return ["Half damage from traps"]
		"knockback": return ["Knocks targets back"]
		"mana_steal": return ["Hits steal %d%% psi" % v]
		"life_steal": return ["Hits steal %d%% life" % v]
		"armor_pierce": return ["Ignores %d target armor" % v]
		"attack_speed": return [["Quick", "Fast", "Faster", "Fastest"][clampi(v, 1, 4) - 1] + " attack"]
		"hit_recovery": return [["Fast", "Faster", "Fastest"][clampi(v, 1, 3) - 1] + " hit recovery"]
		"block_speed": return ["Fast block"]
		"void_damage": return ["Hits deal %d-%d void damage" % [data["min"], data["max"]]]
		"void_shots": return ["Shots deal %d-%d void damage" % [data["min"], data["max"]]]
		"pattern_damage": return ["%+d%% pattern damage" % v]
		"life_regen": return ["Replenish life %+d" % v]
		"mana_regen_percent": return ["Regenerate psi %d%%" % v]
		"damage_vs_unnatural": return ["%+d%% damage vs. the dead and the Sleeper's Spawn" % v]
		"armor_flat": return ["%+d armor" % v]
		"damage_vs_spawn": return ["%+d%% damage vs. the Sleeper's Spawn" % v]
		"ignore_armor": return ["Ignores target's armor"]
		"dark_sight": return ["Permanent Dark Sight"]
		"pierce": return ["Shots pierce one target"]
		"no_knockback": return ["Cannot be knocked back"]
		"cast_speed": return ["Faster casting"]
		"ring_on_hit": return ["%d%% chance on hit to cast Resonance Ring" % v]
		"null_shell": return ["Null Shell always active"]
		"light_radius_percent": return ["%+d%% light radius" % v]
		"void_thorns": return ["Attackers take %d-%d void damage" % [data["min"], data["max"]]]
		"sure_disarm": return ["Disarm never fails"]
		"mana_shield": return ["%d%% of damage taken drawn from psi" % v]
		"no_str_req": return ["No strength requirement"]
		"triple_vs_demons": return ["Triple damage vs. what the Sleeper has changed"]
		"one_handed": return ["Wielded in one hand"]
		"life_drain": return ["Slowly drains your life"]
		"no_resist": return ["All resistances zero"]
	return ["(unknown power %s)" % data["power"]]


func to_dict() -> Dictionary:
	return {
		"base": base_id, "quality": quality, "ilvl": ilvl, "identified": identified,
		"prefix": prefix_id, "suffix": suffix_id, "rolls": rolls, "armor": armor,
		"durability": durability, "max_durability": max_durability,
		"indestructible": indestructible, "quantity": quantity, "look": look,
		"relic": relic_id, "set_piece": set_piece, "pattern": pattern, "charges": charges, "max_charges": max_charges, "extra_value": extra_value, "damage_bonus": damage_bonus,
		"sockets": sockets, "socketed": socketed, "hronir": hronir_id, "teaches_hronir": teaches_hronir,
		"communed": communed, "communion": communion,
		"box": SaveGame.inventory_to_dict(box) if box != null else null,
	}


static func from_dict(d: Dictionary) -> Item:
	var item := Item.create(d["base"])
	item.quality = int(d["quality"]) as Quality
	item.ilvl = int(d["ilvl"])
	item.identified = d["identified"]
	item.prefix_id = d["prefix"]
	item.suffix_id = d["suffix"]
	# JSON turns every number into a float; rolls are whole numbers.
	for kind: String in d["rolls"]:
		var roll := {}
		for key: String in d["rolls"][kind]:
			roll[key] = int(d["rolls"][kind][key])
		item.rolls[kind] = roll
	item.armor = int(d["armor"])
	item.durability = int(d["durability"])
	item.max_durability = int(d["max_durability"])
	item.indestructible = d["indestructible"]
	item.quantity = int(d["quantity"])
	item.look = int(d.get("look", 0))
	item.relic_id = d.get("relic", "")
	item.set_piece = d.get("set_piece", "")
	item.pattern = d.get("pattern", "")
	item.charges = int(d.get("charges", 0))
	item.max_charges = int(d.get("max_charges", 0))
	item.extra_value = int(d.get("extra_value", 0))
	item.damage_bonus = int(d.get("damage_bonus", 0))
	item.sockets = int(d.get("sockets", 0))
	for id in d.get("socketed", []):
		item.socketed.append(str(id))
	item.hronir_id = d.get("hronir", "")
	item.teaches_hronir = d.get("teaches_hronir", "")
	item.communed = d.get("communed", false)
	var c: Dictionary = d.get("communion", {})
	if not c.is_empty():
		item.communion = { "power": str(c["power"]), "value": int(c["value"]) }
	if d.get("box") != null:
		var saved := SaveGame.inventory_from_dict(d["box"])
		item.box = Zahir.new_box()
		item.box.grid = saved.grid
	return item
