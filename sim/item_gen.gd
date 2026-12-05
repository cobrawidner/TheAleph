class_name ItemGen
extends RefCounted
## D1 item generation: monster drop odds, base choice by level, the magic
## roll, prefix/suffix selection, durability. Constants live in combat.json "loot".


## What a normal monster leaves behind, or null. D1: 41% something; of that,
## 74% credits, the rest an item whose base is allowed at the monster's level.
static func roll_monster_drop(monster_level: int, dlvl: int, rng: GameRng) -> Item:
	var loot := GameData.loot()
	if rng.percent() > int(loot["drop_roll_max"]):
		return null
	if rng.percent() > int(loot["gold_roll_max"]):
		return make_gold(roll_gold_amount(dlvl, rng))
	var shard := roll_shard(monster_level, rng)
	if shard != null:
		return shard
	var glyph := roll_glyph(monster_level, rng)
	if glyph != null:
		return glyph
	var base_id := pick_base(monster_level, rng)
	if base_id == "":
		return null
	return generate(base_id, monster_level, rng)


## D1 SpawnItem for a unique monster: always an item, never credits or a
## consumable (data-cores allowed), from bases up to the unique's level, with
## affixes rolled at the base type's level + 4 and only good ones (D1 uper 15).
static func roll_unique_drop(unique_level: int, base_level: int, rng: GameRng) -> Item:
	for attempt in 50:
		var base_id := pick_base(unique_level, rng)
		if base_id == "":
			continue
		var family: String = GameData.item_base(base_id)["family"]
		if family in ["gold", "usable", "quest"]:
			continue
		return generate(base_id, base_level + int(GameData.loot()["unique_drop_level_bonus"]), rng, true)
	return null


## D1 CreateRndItem for chests and crates: credits 74% of the time, otherwise
## an item allowed at twice the dungeon level.
static func roll_container_item(dlvl: int, rng: GameRng) -> Item:
	if rng.percent() > int(GameData.loot()["gold_roll_max"]):
		return make_gold(roll_gold_amount(dlvl, rng))
	var level := dlvl * 2
	var shard := roll_shard(level, rng)
	if shard != null:
		return shard
	var glyph := roll_glyph(level, rng)
	if glyph != null:
		return glyph
	return generate(pick_base(level, rng), level, rng)




## Sometimes an item drop is a glyph (glyphs.json "drops"). Two gates (GDD):
## the glyph's minimum item level, and the difficulty's highest glyph, which
## always wins. Rarer the higher the glyph.
static func roll_glyph(level: int, rng: GameRng) -> Item:
	var cfg: Dictionary = GameData.table("glyphs")
	if rng.percent() >= int(cfg["drops"]["glyph_chance_percent"]):
		return null
	var cap := int(cfg["drops"]["difficulty_caps"][GameData.difficulty])
	var allowed: Array[int] = []
	var weights: Array[int] = []
	var total := 0
	var glyphs: Array = cfg["glyphs"]
	for i in mini(cap, glyphs.size()):
		if int(glyphs[i]["min_level"]) <= level:
			var w := maxi(roundi(float(cfg["weight_first"]) * pow(float(cfg["weight_ratio"]), i)), 1)
			allowed.append(i)
			weights.append(w)
			total += w
	if allowed.is_empty():
		return null
	var pick := rng.range_int(0, total - 1)
	for k in allowed.size():
		pick -= weights[k]
		if pick < 0:
			var item := Item.create(str(glyphs[allowed[k]]["id"]) + "_glyph")
			item.ilvl = level
			return item
	return null


## Sometimes an item drop is a shard instead (shards.json "drops"): a type by
## weight (Nova rarest), then a grade allowed at this level, lower grades likelier.
static func roll_shard(level: int, rng: GameRng) -> Item:
	var cfg: Dictionary = GameData.table("shards")
	if rng.percent() >= int(cfg["drops"]["shard_chance_percent"]):
		return null
	var types: Array = cfg["types"].keys()
	var total := 0
	for t: String in types:
		total += int(cfg["types"][t]["weight"])
	var pick := rng.range_int(0, total - 1)
	var type_id: String = types[0]
	for t: String in types:
		pick -= int(cfg["types"][t]["weight"])
		if pick < 0:
			type_id = t
			break
	var grades: Array = cfg["grades"]
	var allowed: Array[int] = []
	var grade_total := 0
	# GDD: the best grades drop only from Stirring on.
	for i in mini(grades.size(), int(cfg["drops"]["difficulty_caps"][GameData.difficulty])):
		if int(grades[i]["quality_level"]) <= level:
			allowed.append(i)
			grade_total += int(grades[i]["weight"])
	if allowed.is_empty():
		return null
	var g := rng.range_int(0, grade_total - 1)
	var grade := allowed[0]
	for i in allowed:
		g -= int(grades[i]["weight"])
		if g < 0:
			grade = i
			break
	var item := Item.create(str(grades[grade]["prefix"]) + type_id + "_shard")
	item.ilvl = level
	return item


## D2 sockets on dropped gear: a chance by quality, then 1 to the cap for the
## item's type at its item level (D2 MaxSockets by ilvl band), never above the
## base's own max_sockets. Anomalous items get at most magic_max.
## The most sockets `item` can have at item level `level`: D2's cap for its
## type in that ilvl band, never above the base's own max_sockets (0 for
## types without sockets). The Zahir's Open Sockets obeys it too.
static func socket_cap(item: Item, level: int) -> int:
	var cfg: Dictionary = GameData.table("shards")["sockets"]
	var key: String = item.family()
	if item.is_weapon() and key != "psi_staff":
		key = "weapon"
	if not cfg["caps"].has(key):
		return 0
	var band := 0
	for threshold in cfg["level_thresholds"]:
		if level > int(threshold):
			band += 1
	return mini(int(cfg["caps"][key][band]), int(item.base().get("max_sockets", 0)))


static func roll_sockets(item: Item, level: int, rng: GameRng) -> void:
	var cfg: Dictionary = GameData.table("shards")["sockets"]
	var cap := socket_cap(item, level)
	var chance := int(cfg["normal_chance_percent"])
	if item.quality == Item.Quality.MAGIC:
		chance = int(cfg["magic_chance_percent"])
		cap = mini(cap, int(cfg["magic_max"]))
	elif item.quality != Item.Quality.NORMAL:
		return
	if cap <= 0 or rng.percent() >= chance:
		return
	item.sockets = rng.range_int(1, cap)


## D1 CreateRndUseful: a healing or psi injector, or below level 1 a recall
## beacon a third of the time.
static func roll_useful(dlvl: int, rng: GameRng) -> Item:
	var id := "healing_injector" if rng.range_int(0, 1) == 0 else "mana_injector"
	if dlvl > 1 and rng.range_int(0, 2) == 0:
		id = "recall_beacon"
	var item := make_plain(id, rng)
	item.ilvl = dlvl
	return item


## D1 CreateTypeItem for a library's book stand or bookcase: a random data-core
## ("core") or consumable scroll ("scroll") among bases allowed at twice the
## dungeon level, made at that level.
static func roll_archive_item(kind: String, dlvl: int, rng: GameRng) -> Item:
	var level := dlvl * 2
	var pool: Array[String] = []
	for id in GameData.ids("items"):
		var b := GameData.item_base(id)
		if int(b.get("drop_weight", 0)) <= 0 or int(b["quality_level"]) > level:
			continue
		if kind == "core" and b["family"] == "data_core":
			pool.append(id)
		elif kind == "scroll" and b["family"] == "usable" and b.get("use", "") in ["scroll", "identify", "portal"]:
			pool.append(id)
	if pool.is_empty():
		return null
	return generate(pool[rng.range_int(0, pool.size() - 1)], level, rng)


static func roll_gold_amount(dlvl: int, rng: GameRng) -> int:
	var loot := GameData.loot()
	# D1: on Nightmare and Hell gold rolls as if 16 / 32 levels deeper.
	dlvl += int(GameData.difficulty_data()["gold_level_add"])
	var lo := int(loot["gold_per_dlvl_min"]) * dlvl
	return lo + rng.range_int(0, int(loot["gold_per_dlvl_range"]) * dlvl - 1)


static func make_gold(amount: int) -> Item:
	var gold := Item.create("gold")
	gold.quantity = amount
	return gold


## Weighted pick among bases whose quality level is at most `max_level`.
static func pick_base(max_level: int, rng: GameRng) -> String:
	var pool: Array[String] = []
	var weights: Array[int] = []
	var total := 0
	for id in GameData.ids("items"):
		var b := GameData.item_base(id)
		var weight := int(b.get("drop_weight", 0))
		if weight > 0 and int(b["quality_level"]) <= max_level:
			pool.append(id)
			weights.append(weight)
			total += weight
	if total == 0:
		return ""
	var pick := rng.range_int(0, total - 1)
	for i in pool.size():
		pick -= weights[i]
		if pick < 0:
			return pool[i]
	return pool[-1]


## D1's armour stand and weapon rack: a magic-or-better item of one of these
## families, its base weighted by drop_weight up to `level`.
static func roll_family_item(families: Array, level: int, rng: GameRng) -> Item:
	var pool: Array[String] = []
	var weights: Array[int] = []
	var total := 0
	for id in GameData.ids("items"):
		var b := GameData.item_base(id)
		var weight := int(b.get("drop_weight", 0))
		if weight > 0 and b["family"] in families and int(b["quality_level"]) <= level:
			pool.append(id)
			weights.append(weight)
			total += weight
	if total == 0:
		return null
	var pick := rng.range_int(0, total - 1)
	for i in pool.size():
		pick -= weights[i]
		if pick < 0:
			return generate(pool[i], level, rng, true)
	return generate(pool[-1], level, rng, true)


## A normal item with full durability and no affixes (starting gear, vendors).
static func make_plain(base_id: String, rng: GameRng) -> Item:
	var item := Item.create(base_id)
	var b := item.base()
	if b.has("looks"):
		item.look = rng.range_int(0, b["looks"].size() - 1)
	if item.is_equipment():
		item.armor = rng.range_int(int(b["min_armor"]), int(b["max_armor"]))
		item.max_durability = int(b["durability"])
		item.durability = item.max_durability
	return item


static func generate(base_id: String, level: int, rng: GameRng, only_good := false) -> Item:
	var item := make_plain(base_id, rng)
	item.ilvl = level
	if item.is_data_core():
		set_data_core_pattern(item, level, rng)
		maybe_inscribe(item, level, rng)
	if not item.is_equipment():
		return item
	var loot := GameData.loot()
	# D1 GetItemBLevel: a chance at affixes, better at higher levels.
	var magic: bool = rng.percent() <= int(loot["magic_roll_max"]) or rng.percent() <= level \
		or only_good or item.base().get("always_magic", false)
	# GDD: Relic first (D1 CheckUnique, only when the item rolled quality), then Set, then Anomalous.
	if magic and roll_relic(item, level, only_good, rng):
		return item
	if roll_set(item, level, rng):
		return item
	if magic:
		var min_level := mini(level / 2, int(loot["affix_min_level_cap"]))
		if item.family() == "psi_staff":
			roll_staff(item, min_level, level, only_good, rng)
		else:
			roll_affixes(item, min_level, level, only_good, rng)
	roll_sockets(item, level, rng)
	_apply_durability_affixes(item)
	if item.max_durability > 0 and not item.indestructible:
		# D1 ItemRndDur: dropped gear is worn.
		var half := item.max_durability / 2
		item.durability = (rng.range_int(0, half - 1) if half > 0 else 0) + item.max_durability / 4 + 1
	return item


## D2 set roll (itemratio Set row): chance = (ratio - (ilvl - qlvl) / divisor) * 128,
## never below the rarity floor; a set if rand(chance) < 128. Only bases with a
## set piece allowed at this level roll; otherwise the item goes on to Anomalous.
static func roll_set(item: Item, level: int, rng: GameRng) -> bool:
	var eligible: Array[String] = []
	var pieces := Item.set_pieces()
	for piece_id: String in pieces:
		var data: Dictionary = pieces[piece_id]["data"]
		if data["base"] == item.base_id and int(data["quality_level"]) <= level:
			eligible.append(piece_id)
	if eligible.is_empty():
		return false
	var cfg: Dictionary = GameData.table("sets")["drop"]
	var qlvl := int(item.base()["quality_level"])
	var chance := maxi((int(cfg["ratio"]) - (level - qlvl) / int(cfg["divisor"])) * 128, int(cfg["rarity"]))
	if rng.range_int(0, chance - 1) >= 128:
		return false
	make_set_piece(item, eligible[rng.range_int(0, eligible.size() - 1)])
	if item.family() == "psi_staff":
		# A set staff still holds charges of a pattern; its charges power multiplies them.
		set_staff_pattern(item, Patterns.roll_staff_pattern(level, rng), -1, rng)
		for a in item.affixes():
			if a["data"]["power"] == "charges_multiplier":
				item.charges *= int(a["roll"]["value"])
				item.max_charges = item.charges
	return true


## Turns `item` (a plain item of the piece's base) into that set piece, unidentified.
static func make_set_piece(item: Item, piece_id: String) -> Item:
	item.set_piece = piece_id
	item.quality = Item.Quality.SET
	item.identified = false
	item.ilvl = maxi(item.ilvl, int(item.set_piece_data()["quality_level"]))
	return item


## Random relics already found this game. D1 single player: each unique drops
## once (UniqueItemFlags). main saves it; a new game clears it.
static var relics_found: Array[String] = []


## D1 CheckUnique: an item that rolled quality becomes a relic if rand(100) <=
## uper (1, or 15 from unique monsters) and a random relic of its base allowed
## at this level hasn't dropped yet. D1 always picked the last such unique (a
## known bug); here it's one of them at random.
static func roll_relic(item: Item, level: int, from_unique: bool, rng: GameRng) -> bool:
	var uper := int(GameData.loot()["relic_chance_unique" if from_unique else "relic_chance"])
	if rng.range_int(0, 99) > uper:
		return false
	var eligible: Array[String] = []
	var relics: Dictionary = GameData.table("relics")
	for id: String in relics:
		if id.begins_with("_") or relics[id].get("quest", false) or id in relics_found:
			continue
		var r: Dictionary = relics[id]
		var fits: bool = r["base"] == item.base_id or (r.has("base_family") and item.family() == r["base_family"])
		if fits and int(r["quality_level"]) <= level:
			eligible.append(id)
	if eligible.is_empty():
		return false
	var id := eligible[rng.range_int(0, eligible.size() - 1)]
	apply_relic(item, id, rng)
	relics_found.append(id)
	return true


## A relic (D1 unique): its base with the relic's fixed powers, unidentified.
static func make_relic(relic_id: String, rng: GameRng) -> Item:
	var r: Dictionary = GameData.table("relics")[relic_id]
	return apply_relic(make_plain(r["base"], rng), relic_id, rng)


## Turns `item` (a plain item of the relic's base) into the relic.
static func apply_relic(item: Item, relic_id: String, rng: GameRng) -> Item:
	var r: Dictionary = GameData.table("relics")[relic_id]
	item.relic_id = relic_id
	item.quality = Item.Quality.RELIC
	item.identified = false
	item.ilvl = maxi(item.ilvl, int(r["quality_level"]))
	if r.has("set_armor"):
		item.armor = int(r["set_armor"])
	if r.has("add_armor"):
		item.armor += int(r["add_armor"])  # D1 AC_CURSE
	if r.has("set_durability"):
		item.max_durability = int(r["set_durability"])
		item.durability = item.max_durability
	if r.has("pattern"):
		item.pattern = r["pattern"]  # D1 SPELL: fixed charges of a pattern
		item.charges = int(r["charges"])
		item.max_charges = item.charges
	var powers: Array = r["powers"]
	for i in powers.size():
		var p: Dictionary = powers[i]
		if p.has("min") and not p["power"] in Item.RANGE_POWERS:
			var lo := mini(int(p["min"]), int(p["max"]))
			var hi := maxi(int(p["min"]), int(p["max"]))
			item.rolls["relic%d" % i] = { "value": rng.range_int(lo, hi) }
	_apply_durability_affixes(item)
	return item


## D1 GetStaffSpell: one staff in four rolls ordinary affixes; the rest hold
## charges of a pattern, and one in ten of those also gets a staff prefix.
static func roll_staff(item: Item, min_level: int, max_level: int, only_good: bool, rng: GameRng) -> void:
	if rng.range_int(0, 3) == 0:
		roll_affixes(item, min_level, max_level, only_good, rng)
		return
	set_staff_pattern(item, Patterns.roll_staff_pattern(max_level, rng), -1, rng)
	if only_good or rng.range_int(0, 9) == 0:
		item.prefix_id = select_affix("prefix", item.base()["affix_group"], 0, max_level, only_good, "any", rng)
		if item.prefix_id != "":
			item.rolls["prefix"] = roll_affix(GameData.affix(item.prefix_id), rng)
			item.quality = Item.Quality.MAGIC
			item.identified = false


## Gives a staff charges of `pattern` (`charges` < 0: D1's random count) and
## adds a fifth of the pattern's staff value per charge to its worth.
static func set_staff_pattern(item: Item, pattern: String, charges: int, rng: GameRng) -> void:
	var p := Patterns.data(pattern)
	if charges < 0:
		charges = rng.range_int(int(p["staff_min"]), int(p["staff_max"]))
	item.pattern = pattern
	item.charges = charges
	item.max_charges = charges
	item.extra_value = charges * int(p["staff_value"]) / 5


## D1 GetBookSpell: a data-core teaches a pattern its item level allows.
## Some dropped data-cores are inscribed instead (GDD: Hronir are learned from
## logs and data-cores): one teaches a Hronir allowed at this level.
static func maybe_inscribe(item: Item, level: int, rng: GameRng) -> void:
	if rng.percent() >= int(GameData.table("glyphs")["drops"]["inscribed_core_percent"]):
		return
	var options: Array[String] = []
	for id: String in Hronir.all():
		if int(Hronir.data(id)["min_level"]) <= level:
			options.append(id)
	if options.is_empty():
		return
	item.teaches_hronir = options[rng.range_int(0, options.size() - 1)]
	item.pattern = ""


static func set_data_core_pattern(item: Item, level: int, rng: GameRng) -> void:
	item.pattern = Patterns.roll_book_pattern(level, rng)
	item.extra_value = int(Patterns.data(item.pattern)["book_value"])


## A data-core of one given pattern (quest rewards: SIGMA's vault holds Void Bolt).
static func make_data_core(pattern: String, rng: GameRng) -> Item:
	var item := make_plain("data_core_3", rng)
	item.pattern = pattern
	item.extra_value = int(Patterns.data(pattern)["book_value"])
	return item


static func roll_affixes(item: Item, min_level: int, max_level: int, only_good: bool, rng: GameRng) -> void:
	var loot := GameData.loot()
	var want_prefix := rng.range_int(0, int(loot["prefix_one_in"]) - 1) == 0
	var want_suffix := rng.range_int(0, int(loot["suffix_skip_one_in"]) - 1) != 0
	if not want_prefix and not want_suffix:
		if rng.range_int(0, 1) == 0:
			want_prefix = true
		else:
			want_suffix = true
	if not only_good and rng.range_int(0, int(loot["curses_allowed_one_in"]) - 1) != 0:
		only_good = true
	var group: String = item.base()["affix_group"]
	var alignment := "any"
	if want_prefix:
		item.prefix_id = select_affix("prefix", group, min_level, max_level, only_good, alignment, rng)
		if item.prefix_id != "":
			alignment = GameData.affix(item.prefix_id)["alignment"]
			item.rolls["prefix"] = roll_affix(GameData.affix(item.prefix_id), rng)
	if want_suffix:
		item.suffix_id = select_affix("suffix", group, min_level, max_level, only_good, alignment, rng)
		if item.suffix_id != "":
			item.rolls["suffix"] = roll_affix(GameData.affix(item.suffix_id), rng)
	if item.prefix_id != "" or item.suffix_id != "":
		item.quality = Item.Quality.MAGIC
		item.identified = false


## D1 SelectAffix: every eligible affix appears `weight` times in the draw.
static func select_affix(kind: String, group: String, min_level: int, max_level: int,
		only_good: bool, alignment: String, rng: GameRng) -> String:
	var pool: Array[String] = []
	for id in GameData.ids("affixes"):
		var a := GameData.affix(id)
		if a["kind"] != kind or not (group in a["groups"]):
			continue
		var level := int(a["level"])
		if level < min_level or level > max_level:
			continue
		if only_good and not a["good"]:
			continue
		if (alignment == "good" and a["alignment"] == "evil") or (alignment == "evil" and a["alignment"] == "good"):
			continue
		for i in int(a["weight"]):
			pool.append(id)
	if pool.is_empty():
		return ""
	return pool[rng.range_int(0, pool.size() - 1)]


static func roll_affix(data: Dictionary, rng: GameRng) -> Dictionary:
	if data["power"] in Item.RANGE_POWERS:
		return {}
	var roll := { "value": rng.range_int(int(data["min"]), int(data["max"])) }
	if data.has("to_hit_min"):
		roll["to_hit"] = rng.range_int(int(data["to_hit_min"]), int(data["to_hit_max"]))
	return roll


static func _apply_durability_affixes(item: Item) -> void:
	for a in item.affixes():
		match a["data"]["power"]:
			"durability_percent":
				var v := int(a["roll"]["value"])
				item.max_durability = maxi(item.max_durability + item.max_durability * v / 100, 1)
				item.durability = item.max_durability
			"indestructible":
				item.indestructible = true
