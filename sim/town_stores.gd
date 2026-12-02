class_name TownStores
extends RefCounted
## What each townsperson has for sale. Basic stock refreshes on every return
## from the dungeon; the Fabricator's premium items move on when the
## character levels up (D1).

var fabricator_basic: Array[Item] = []
var fabricator_premium: Array[Item] = []
var premium_level := 0
var medic: Array[Item] = []
var crane: Array[Item] = []
## Pinned items never sell out (D1's first entries in Pepin's and Adria's lists).
var pinned: Dictionary = {}


func refresh_basic(deepest_dlvl: int, rng: GameRng) -> void:
	var level := Pricing.stock_level(deepest_dlvl)
	fabricator_basic = Vendors.fabricator_basic(level, rng)
	medic = Vendors.medic(level, rng)
	crane = Vendors.crane(level, rng)
	pinned.clear()
	var cfg := GameData.table("vendors")
	for i in cfg["medic"]["pinned"].size():
		pinned[medic[i]] = true
	for i in cfg["crane"]["pinned"].size():
		pinned[crane[i]] = true


## Brings premium stock up to the character's level, one D1 shift per level.
func update_premium(clvl: int, rng: GameRng) -> void:
	if fabricator_premium.is_empty():
		premium_level = clvl
		fabricator_premium = Vendors.fabricator_premium(premium_level, rng)
		return
	while premium_level < clvl:
		premium_level += 1
		Vendors.advance_premium(fabricator_premium, premium_level, rng)


func list_for(role: String, premium: bool) -> Array[Item]:
	match role:
		"fabricator": return fabricator_premium if premium else fabricator_basic
		"medic": return medic
		"crane": return crane
	return []


## Removes a bought item from its list, unless it is pinned (then a copy was sold).
func take(list: Array[Item], item: Item) -> Item:
	if pinned.has(item):
		var copy := Item.from_dict(item.to_dict())
		return copy
	list.erase(item)
	return item


func to_dict() -> Dictionary:
	return {
		"premium_level": premium_level,
		"premium": fabricator_premium.map(func(i: Item) -> Dictionary: return i.to_dict()),
	}


func load_dict(d: Dictionary) -> void:
	premium_level = int(d.get("premium_level", 0))
	fabricator_premium.clear()
	for item_data: Dictionary in d.get("premium", []):
		fabricator_premium.append(Item.from_dict(item_data))
