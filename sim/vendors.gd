class_name Vendors
extends RefCounted
## D1 store stock: the Fabricator's basic and premium lists (Griswold), the
## Medic's injectors (Pepin) and Crane's psi supplies (Adria).


static func _cfg() -> Dictionary:
	return GameData.table("vendors")


## D1 SpawnSmith: 10-19 plain, identified items whose base fits the stock level.
static func fabricator_basic(level: int, rng: GameRng) -> Array[Item]:
	var c: Dictionary = _cfg()["fabricator"]
	var families: Array = c["sells_families"]
	var stock: Array[Item] = []
	for i in rng.range_int(int(c["basic_min"]), int(c["basic_max"])):
		var item: Item
		for attempt in 50:
			item = ItemGen.make_plain(_pick(level, 0, families, true, rng), rng)
			if Pricing.buy_price(item) <= int(_cfg()["max_item_value"]):
				break
		item.ilvl = level
		stock.append(item)
	stock.sort_custom(func(a: Item, b: Item) -> bool: return a.base_id < b.base_id)
	return stock


## D1 SpawnOnePremium: a magic item (good affixes only) at character level + offset.
static func premium_item(slot_index: int, premium_level: int, rng: GameRng) -> Item:
	var c: Dictionary = _cfg()["fabricator"]
	var level := clampi(premium_level + int(c["premium_level_offsets"][slot_index]), 1, int(c["premium_level_max"]))
	var families: Array = c["sells_families"] + ["ring", "amulet"]
	for attempt in 50:
		var item := ItemGen.make_plain(_pick(level, level / 4, families, false, rng), rng)
		item.ilvl = level
		ItemGen.roll_affixes(item, level / 2, level, true, rng)
		item.identified = true
		if Pricing.buy_price(item) <= int(_cfg()["max_item_value"]):
			return item
	return ItemGen.make_plain("combat_knife", rng)


static func fabricator_premium(premium_level: int, rng: GameRng) -> Array[Item]:
	var stock: Array[Item] = []
	for i in int(_cfg()["fabricator"]["premium_count"]):
		stock.append(premium_item(i, premium_level, rng))
	return stock


## D1 SpawnPremium on level-up: slots 2-4 move down to 0-2, 5 moves to 4,
## and slots 3 and 5 are made fresh at the new level.
static func advance_premium(stock: Array[Item], premium_level: int, rng: GameRng) -> void:
	stock[0] = stock[2]
	stock[1] = stock[3]
	stock[2] = stock[4]
	stock[4] = stock[5]
	stock[3] = premium_item(3, premium_level, rng)
	stock[5] = premium_item(5, premium_level, rng)


## D1 SpawnHealer: pinned injectors, then random restoratives up to 10-17 entries.
static func medic(level: int, rng: GameRng) -> Array[Item]:
	var c: Dictionary = _cfg()["medic"]
	var stock: Array[Item] = []
	for id: String in c["pinned"]:
		stock.append(ItemGen.make_plain(id, rng))
	var options: Array[String] = []
	for id in GameData.ids("items"):
		var b := GameData.item_base(id)
		var allowed: bool = b.get("use", "") in c["random_uses"] or id in c.get("random_ids", [])
		if b["family"] == "usable" and allowed and int(b["quality_level"]) <= level:
			options.append(id)
	var count := rng.range_int(int(c["count_min"]), int(c["count_max"]))
	while stock.size() < count and not options.is_empty():
		stock.append(ItemGen.make_plain(options[rng.range_int(0, options.size() - 1)], rng))
	return stock


## D1 SpawnWitch: pinned items, then picks spread evenly over every allowed
## base (not weighted by drop rate). Data-cores roll a pattern for the stock
## level; staves are made at twice it, good affixes only. All identified.
static func crane(level: int, rng: GameRng) -> Array[Item]:
	var c: Dictionary = _cfg()["crane"]
	var stock: Array[Item] = []
	for id: String in c["pinned"]:
		stock.append(ItemGen.make_plain(id, rng))
	var options: Array[String] = []
	for id in GameData.ids("items"):
		var b := GameData.item_base(id)
		if b["family"] in c["random_families"] and int(b.get("drop_weight", 0)) > 0 				and int(b["quality_level"]) <= level and not (b.get("use", "") in c["excluded_uses"]):
			options.append(id)
	var count := rng.range_int(int(c["count_min"]), int(c["count_max"]))
	while stock.size() < count and not options.is_empty():
		var item: Item
		for attempt in 50:
			item = ItemGen.make_plain(options[rng.range_int(0, options.size() - 1)], rng)
			item.ilvl = level
			if item.is_data_core():
				ItemGen.set_data_core_pattern(item, level, rng)
			elif item.family() == "psi_staff":
				ItemGen.roll_staff(item, level, level * 2, true, rng)
				item.identified = true
			if Pricing.buy_price(item) <= int(_cfg()["max_item_value"]):
				break
		stock.append(item)
	return stock


## Who buys what: the Fabricator takes gear, Crane takes conduits and consumables.
static func buys(role: String, item: Item) -> bool:
	if item.is_gold():
		return false
	match role:
		"fabricator": return item.family() in _cfg()["fabricator"]["buys_families"]
		"crane": return item.family() in _cfg()["crane"]["buys_families"]
	return false


## Weighted base pick by drop weight (or evenly) with quality level in range.
static func _pick(max_level: int, min_level: int, families: Array, weighted: bool, rng: GameRng) -> String:
	var pool: Array[String] = []
	var weights: Array[int] = []
	var total := 0
	for id in GameData.ids("items"):
		var b := GameData.item_base(id)
		var q := int(b.get("quality_level", 99))
		if not (b["family"] in families) or q > max_level or q < min_level or int(b.get("drop_weight", 0)) <= 0:
			continue
		var w := int(b["drop_weight"]) if weighted else 1
		pool.append(id)
		weights.append(w)
		total += w
	var pick := rng.range_int(0, total - 1)
	for i in pool.size():
		pick -= weights[i]
		if pick < 0:
			return pool[i]
	return pool[-1]
