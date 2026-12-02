class_name Zahir
extends RefCounted
## The Zahir (GDD; D2's Horadric Cube, Borges's object that cannot be
## forgotten): a 2 x 2 item that opens to a 3 x 4 grid. Transmute checks
## what's inside against the recipes (data/recipes.json) and replaces the
## inputs with the result. The box's contents live on the Zahir item.


## A fresh, empty box (an Inventory sized 3 x 4).
static func new_box() -> Inventory:
	var box := Inventory.new()
	var size: Dictionary = GameData.table("recipes")["box"]
	box.columns = int(size["columns"])
	box.rows = int(size["rows"])
	return box


## Puts an item in the first free spot of the box's grid (never a belt). False if it doesn't fit.
static func put(box: Inventory, item: Item) -> bool:
	for y in box.rows:
		for x in box.columns:
			if box.place(item, Vector2i(x, y)):
				return true
	return false


static func _items(box: Inventory) -> Array[Item]:
	var result: Array[Item] = []
	for entry in box.grid:
		result.append(entry["item"])
	return result


static func _is(item: Item, family: String) -> bool:
	return item.family() == family


static func _grade(item: Item) -> int:
	return int(item.base().get("grade", -1))


static func _type(item: Item) -> String:
	return str(item.base().get("shard_type", ""))


## Runs the first recipe the contents match. Returns what to tell the player
## ("" if nothing happened). Outputs replace the inputs inside the box.
static func transmute(box: Inventory, rng: GameRng) -> String:
	var items := _items(box)
	var shards := items.filter(func(i: Item) -> bool: return i.is_shard())
	var glyphs := items.filter(func(i: Item) -> bool: return i.is_glyph())
	var gear := items.filter(func(i: Item) -> bool: return i.is_equipment())
	var result: Array[Item] = []
	var message := ""
	var used := ""

	# Refine shard: 3 of one shard, below cosmic -> the next grade.
	if items.size() == 3 and shards.size() == 3 and shards.all(func(s: Item) -> bool: return s.base_id == shards[0].base_id) \
			and _grade(shards[0]) < 4:
		result.append(_shard(_type(shards[0]), _grade(shards[0]) + 1))
		message = "The shards fuse."
		used = "refine_shard"
	# Upgrade glyph: 3 of glyph n -> n + 1; from glyph 7 up a perfect or cosmic shard too.
	elif glyphs.size() == 3 and glyphs.all(func(g: Item) -> bool: return g.base_id == glyphs[0].base_id):
		var cfg := _recipe("upgrade_glyph")
		var index := int(glyphs[0].base()["glyph_index"])
		var needs_shard := index + 1 >= int(cfg["shard_from_glyph"])
		var shard_ok := shards.size() == 1 and _grade(shards[0]) >= int(cfg["shard_min_grade"])
		if index < int(cfg["last_input_glyph"]) and items.size() == (4 if needs_shard else 3) and (shard_ok if needs_shard else shards.is_empty()):
			result.append(Item.create(str(GameData.table("glyphs")["glyphs"][index + 1]["id"]) + "_glyph"))
			message = "The script rewrites itself."
			used = "upgrade_glyph"
	# Reroll anomaly: 1 Anomalous item + 3 cosmic shards.
	elif Codex.recipe_known("reroll_anomaly") and items.size() == 4 and gear.size() == 1 and gear[0].quality == Item.Quality.MAGIC \
			and shards.size() == 3 and shards.all(func(s: Item) -> bool: return _grade(s) == 4):
		var item: Item = gear[0]
		item.prefix_id = ""
		item.suffix_id = ""
		item.rolls = {}
		var min_level := mini(item.ilvl / 2, int(GameData.loot()["affix_min_level_cap"]))
		ItemGen.roll_affixes(item, min_level, item.ilvl, false, rng)
		result.append(item)
		message = "Its properties dissolve and set again."
		used = "reroll_anomaly"
	# Open sockets: 1 Standard item without sockets + 1 Nova + 1 perfect Lens.
	elif Codex.recipe_known("open_sockets") and items.size() == 3 and gear.size() == 1 and gear[0].quality == Item.Quality.NORMAL and gear[0].sockets == 0 \
			and shards.size() == 2 and shards.any(func(s: Item) -> bool: return _type(s) == "nova") \
			and shards.any(func(s: Item) -> bool: return s.base_id == "perfect_lens_shard"):
		var item: Item = gear[0]
		var cap := ItemGen.socket_cap(item, item.ilvl)
		if cap > 0:
			item.sockets = cap
			result.append(item)
			message = "Hollows open in it."
			used = "open_sockets"
	# Extract: 1 socketed item + 1 plain Umbral: empty sockets, contents destroyed.
	elif items.size() == 2 and gear.size() == 1 and not gear[0].socketed.is_empty() \
			and shards.size() == 1 and shards[0].base_id == "umbral_shard":
		var item: Item = gear[0]
		item.socketed.clear()
		if item.hronir_id != "":
			if Hronir.data(item.hronir_id).has("charges"):
				item.pattern = ""
				item.charges = 0
				item.max_charges = 0
			item.hronir_id = ""
		result.append(item)
		message = "Whatever filled it is gone."
		used = "extract"
	# Field repair: 1 damaged item + 1 Ember shard (any grade).
	elif items.size() == 2 and gear.size() == 1 and gear[0].max_durability > 0 and not gear[0].indestructible \
			and gear[0].durability < gear[0].max_durability and shards.size() == 1 and _type(shards[0]) == "ember":
		var item: Item = gear[0]
		item.durability = item.max_durability
		result.append(item)
		message = "It is whole again."
		used = "field_repair"
	# Concentrate: 3 healing injectors -> 1 full-restore injector.
	elif items.size() == 3 and items.all(func(i: Item) -> bool: return i.is_usable() and i.base()["use"] in ["heal", "full_heal"]):
		result.append(Item.create("full_restore_injector"))
		message = "The fluids thicken into one."
		used = "concentrate"
	# Communion: 1 Anomalous or set item + 1 cosmic Umbral.
	elif Codex.recipe_known("communion") and items.size() == 2 and gear.size() == 1 and gear[0].quality in [Item.Quality.MAGIC, Item.Quality.SET] and not gear[0].communed \
			and shards.size() == 1 and shards[0].base_id == "cosmic_umbral_shard":
		var item: Item = gear[0]
		var outcome := commune(item, rng)
		if outcome != "consumed":
			result.append(item)
		message = { "power": "Something answers. The item is changed.",
			"curse": "Something answers. You wish it hadn't.",
			"consumed": "Something answers, and takes it." }[outcome]
		used = "communion"

	if message == "":
		return ""
	Codex.record("recipes", used)  # recorded when first used (GDD)
	box.grid.clear()
	for item in result:
		put(box, item)
	return message


static func recipe_name(id: String) -> String:
	return str(_recipe(id).get("name", id))


static func _recipe(id: String) -> Dictionary:
	for r: Dictionary in GameData.table("recipes")["recipes"]:
		if r["id"] == id:
			return r
	return {}


static func _shard(type_id: String, grade: int) -> Item:
	var g: Dictionary = GameData.table("shards")["grades"][grade]
	return Item.create(str(g["prefix"]) + type_id + "_shard")


## Communion (GDD): an offering to the Sleeper. Odds in recipes.json: an extra
## powerful property, a cursed one, or the item is consumed. A communed item
## can't be offered again. Returns "power", "curse" or "consumed".
static func commune(item: Item, rng: GameRng) -> String:
	var cfg: Dictionary = GameData.table("recipes")["communion"]
	var odds: Dictionary = cfg["odds"]
	var roll := rng.range_int(0, int(odds["power"]) + int(odds["curse"]) + int(odds["consumed"]) - 1)
	var outcome := "consumed"
	if roll < int(odds["power"]):
		outcome = "power"
	elif roll < int(odds["power"]) + int(odds["curse"]):
		outcome = "curse"
	item.communed = true
	if outcome != "consumed":
		var pool: Array = cfg["powers" if outcome == "power" else "curses"]
		var p: Dictionary = pool[rng.range_int(0, pool.size() - 1)]
		item.communion = { "power": p["power"], "value": rng.range_int(int(p["min"]), int(p["max"])) }
	return outcome
