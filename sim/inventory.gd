class_name Inventory
extends RefCounted
## D1 inventory: a 10 x 4 grid, seven equipment slots and an 8-slot belt.
## Credits stack up to 5,000 per cell.

const SLOTS: Array[String] = ["head", "body", "left_hand", "right_hand", "amulet", "left_ring", "right_ring"]

var columns: int
var rows: int
var grid: Array[Dictionary] = []  # { item: Item, cell: Vector2i }
var equipped: Dictionary = {}     # slot -> Item
var belt: Array = []              # Item or null


func _init() -> void:
	var loot := GameData.loot()
	columns = int(loot["inventory_columns"])
	rows = int(loot["inventory_rows"])
	belt.resize(int(loot["belt_slots"]))


# --- grid -------------------------------------------------------------------

func entry_at(cell: Vector2i) -> Dictionary:
	for entry in grid:
		if Rect2i(entry["cell"], entry["item"].size()).has_point(cell):
			return entry
	return {}


## Items overlapping the area `item` would cover at `cell`, except `ignore`.
func overlapping(item: Item, cell: Vector2i, ignore: Item = null) -> Array[Item]:
	var area := Rect2i(cell, item.size())
	var result: Array[Item] = []
	for entry in grid:
		if entry["item"] != ignore and area.intersects(Rect2i(entry["cell"], entry["item"].size())):
			result.append(entry["item"])
	return result


func in_grid(item: Item, cell: Vector2i) -> bool:
	return Rect2i(Vector2i.ZERO, Vector2i(columns, rows)).encloses(Rect2i(cell, item.size()))


func fits(item: Item, cell: Vector2i) -> bool:
	return in_grid(item, cell) and overlapping(item, cell).is_empty()


func place(item: Item, cell: Vector2i) -> bool:
	if not fits(item, cell):
		return false
	grid.append({ "item": item, "cell": cell })
	return true


## D1 cursor drop: place `item` at `cell`, picking up the single item it covers.
## Returns { ok, picked } where picked is the item now on the cursor (or null).
func place_or_swap(item: Item, cell: Vector2i) -> Dictionary:
	if not in_grid(item, cell):
		return { "ok": false, "picked": null }
	var covered := overlapping(item, cell)
	if covered.size() > 1:
		return { "ok": false, "picked": null }
	var picked: Item = null
	if covered.size() == 1:
		picked = covered[0]
		if picked.is_gold() and item.is_gold():
			return _merge_gold(item, picked)
		remove(picked)
	grid.append({ "item": item, "cell": cell })
	return { "ok": true, "picked": picked }


func remove(item: Item) -> void:
	for i in grid.size():
		if grid[i]["item"] == item:
			grid.remove_at(i)
			return
	for slot: String in equipped.keys():
		if equipped[slot] == item:
			equipped.erase(slot)
			return
	var index := belt.find(item)
	if index >= 0:
		belt[index] = null


## Puts an item anywhere it fits: credits into stacks, injectors into the belt
## first. Returns false (and changes nothing) when there is no room.
func auto_place(item: Item) -> bool:
	if item.is_gold():
		var leftover := add_gold(item.quantity)
		item.quantity = leftover
		return leftover == 0
	if item.is_usable() and belt_add(item):
		return true
	for y in rows:
		for x in columns:
			if place(item, Vector2i(x, y)):
				return true
	return false


# --- credits ----------------------------------------------------------------

func gold() -> int:
	var total := 0
	for entry in grid:
		if entry["item"].is_gold():
			total += entry["item"].quantity
	return total


## Adds credits to existing stacks, then to empty cells. Returns what didn't fit.
## Takes credits from the stacks (smallest first). False if there isn't enough.
func spend_gold(amount: int) -> bool:
	if gold() < amount:
		return false
	var stacks: Array[Item] = []
	for entry in grid:
		if entry["item"].is_gold():
			stacks.append(entry["item"])
	stacks.sort_custom(func(a: Item, b: Item) -> bool: return a.quantity < b.quantity)
	for stack in stacks:
		var taken := mini(stack.quantity, amount)
		stack.quantity -= taken
		amount -= taken
		if stack.quantity == 0:
			remove(stack)
		if amount == 0:
			break
	return true


## Every carried and equipped item, for store screens.
func all_items() -> Array[Item]:
	var result: Array[Item] = equipped_items()
	for entry in grid:
		result.append(entry["item"])
	for item in belt:
		if item != null:
			result.append(item)
	return result


func add_gold(amount: int) -> int:
	var stack_max := int(GameData.loot()["gold_stack_max"])
	for entry in grid:
		var stack: Item = entry["item"]
		if amount > 0 and stack.is_gold() and stack.quantity < stack_max:
			var moved := mini(stack_max - stack.quantity, amount)
			stack.quantity += moved
			amount -= moved
	while amount > 0:
		var stack := ItemGen.make_gold(mini(amount, stack_max))
		if not _place_anywhere(stack):
			break
		amount -= stack.quantity
	return amount


func _merge_gold(onto_cursor: Item, in_grid_stack: Item) -> Dictionary:
	var stack_max := int(GameData.loot()["gold_stack_max"])
	var moved := mini(stack_max - in_grid_stack.quantity, onto_cursor.quantity)
	in_grid_stack.quantity += moved
	onto_cursor.quantity -= moved
	return { "ok": true, "picked": onto_cursor if onto_cursor.quantity > 0 else null }


func _place_anywhere(item: Item) -> bool:
	for y in rows:
		for x in columns:
			if place(item, Vector2i(x, y)):
				return true
	return false


# --- belt -------------------------------------------------------------------

func belt_add(item: Item) -> bool:
	if not item.is_usable():
		return false
	var index := belt.find(null)
	if index < 0:
		return false
	belt[index] = item
	return true


# --- equipment --------------------------------------------------------------

func slot_accepts(slot: String, item: Item) -> bool:
	match item.slot():
		"hand": return slot == "left_hand" or slot == "right_hand"
		"ring": return slot == "left_ring" or slot == "right_ring"
		"": return false
	return slot == item.slot()


## Equips `item` into `slot` and returns whatever it pushed out. D1 rules: one
## weapon and one shield at most; a two-handed weapon needs both hands.
func equip(item: Item, slot: String) -> Array[Item]:
	var displaced: Array[Item] = []
	if item.slot() == "hand":
		# A new weapon replaces the old weapon wherever it is; same for shields.
		for hand in ["left_hand", "right_hand"]:
			var held: Item = equipped.get(hand)
			if held == null:
				continue
			var same_kind := held.is_weapon() == item.is_weapon()
			if same_kind or item.is_two_handed() or held.is_two_handed():
				displaced.append(held)
				equipped.erase(hand)
				if same_kind and not item.is_two_handed():
					slot = hand
		if item.is_two_handed():
			slot = "left_hand"
		elif equipped.has(slot):
			# The chosen hand holds the other kind (weapon vs shield): use the free hand.
			var other := "right_hand" if slot == "left_hand" else "left_hand"
			if not equipped.has(other):
				slot = other
			else:
				displaced.append(equipped[slot])
	elif equipped.has(slot):
		displaced.append(equipped[slot])
	equipped[slot] = item
	return displaced


func unequip(slot: String) -> Item:
	var item: Item = equipped.get(slot)
	equipped.erase(slot)
	return item


func equipped_items() -> Array[Item]:
	var result: Array[Item] = []
	for slot in SLOTS:
		if equipped.has(slot):
			result.append(equipped[slot])
	return result


## Which slot holds `item`, or "" if it isn't equipped.
func slot_of(item: Item) -> String:
	for slot: String in equipped:
		if equipped[slot] == item:
			return slot
	return ""
