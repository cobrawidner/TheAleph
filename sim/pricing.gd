class_name Pricing
extends RefCounted
## D1 item values and store prices. Constants live in data/vendors.json.


static func _cfg() -> Dictionary:
	return GameData.table("vendors")


## D1 CalcItemValue: a magic item's value from its affixes. Each affix adds a
## value interpolated by where its roll fell in its range, and multiplies the
## base value by its multiplier (curses divide it).
static func magic_value(item: Item) -> int:
	var base := item.base_value()
	if item.quality == Item.Quality.RELIC:
		return int(item.relic()["value"])
	if item.quality == Item.Quality.SET:
		# No D1 number exists: the base plus 250 per quality level of the piece.
		return base + 250 * int(item.set_piece_data()["quality_level"])
	if item.quality != Item.Quality.MAGIC:
		return base
	var add := 0
	var mult := 0
	for a in item.affixes():
		var data: Dictionary = a["data"]
		add += _affix_add(data, a["roll"])
		mult += int(data["value_mult"])
	var v := 0
	if mult > 0:
		v = mult * base
	elif mult < 0:
		v = base / mult
	return maxi(add + v, 1)


static func _affix_add(data: Dictionary, roll: Dictionary) -> int:
	var lo := int(data["value_min"])
	var hi := int(data["value_max"])
	var p1 := absi(int(data["min"]))
	var p2 := absi(int(data["max"]))
	if lo == hi or p1 == p2 or not roll.has("value"):
		return lo
	var r := absi(int(roll["value"]))
	return lo + (hi - lo) * (100 * (r - mini(p1, p2)) / absi(p2 - p1)) / 100


## What the player pays. Unidentified magic items are never sold by vendors.
static func buy_price(item: Item) -> int:
	if item.is_gold():
		return item.quantity
	return magic_value(item) if item.identified else item.base_value()


## What a vendor pays: a quarter of the value (magic value only once identified).
static func sell_price(item: Item) -> int:
	var value := magic_value(item) if (item.quality != Item.Quality.NORMAL and item.identified) else item.base_value()
	return maxi(value / int(_cfg()["sell_divisor"]), 1)


## D1 AddStoreHoldRepair. 0 means nothing to repair.
static func repair_cost(item: Item) -> int:
	if item.max_durability <= 0 or item.indestructible or item.durability >= item.max_durability:
		return 0
	var missing := item.max_durability - item.durability
	if item.quality != Item.Quality.NORMAL and item.identified:
		return maxi(30 * magic_value(item) * missing / (item.max_durability * 100 * 2), 1)
	return maxi(item.base_value() * missing / (item.max_durability * 2), 1)


## D1 AddStoreHoldRecharge: Crane refills a staff for its value plus one
## charge's worth, scaled by the share of charges missing, halved.
static func recharge_cost(item: Item) -> int:
	if item.pattern == "" or not item.is_weapon() or item.charges >= item.max_charges:
		return 0
	var value := item.base_value() + int(Patterns.data(item.pattern)["staff_value"])
	return maxi(value * (item.max_charges - item.charges) / (item.max_charges * 2), 1)


static func identify_cost() -> int:
	return int(_cfg()["identify_cost"])


## D1 single player: stores stock for the deepest level reached + 2, clamped 6-16.
static func stock_level(deepest_dlvl: int) -> int:
	var c := _cfg()
	return clampi(deepest_dlvl + int(c["stock_level_add"]), int(c["stock_level_min"]), int(c["stock_level_max"]))
