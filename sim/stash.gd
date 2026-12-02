class_name Stash
extends RefCounted
## The bunk locker (GDD; D1 had no stash): a grid per character and one shared
## tab of the same size that every character on this machine sees. Gold piles
## store like any other item. The Zahir can't be stashed.

## This character's own locker.
var personal: Inventory
## The tab shared between characters (saved apart from the hero).
var shared: Inventory


func _init() -> void:
	personal = new_grid()
	shared = new_grid()


## An empty locker grid (town.json "stash"), with no belt or equipment.
static func new_grid() -> Inventory:
	var grid := Inventory.new()
	var cfg: Dictionary = GameData.table("town")["stash"]
	grid.columns = int(cfg["columns"])
	grid.rows = int(cfg["rows"])
	grid.belt.clear()
	return grid


## Whether `item` may go in the locker (the Zahir won't let go: GDD).
static func accepts(item: Item) -> bool:
	return not item.is_bound()


## Moves every credit `carried` holds into `tab`, as far as there's room.
## Returns how much moved.
static func deposit_gold(carried: Inventory, tab: Inventory) -> int:
	var amount := carried.gold()
	var moved := amount - tab.add_gold(amount)
	if moved > 0:
		carried.spend_gold(moved)
	return moved


static func grid_to_list(grid: Inventory) -> Array:
	return grid.grid.map(func(e: Dictionary) -> Dictionary:
		return { "item": e["item"].to_dict(), "cell": [e["cell"].x, e["cell"].y] })


static func grid_from_list(list: Array) -> Inventory:
	var grid := new_grid()
	for e: Dictionary in list:
		grid.grid.append({ "item": Item.from_dict(e["item"]), "cell": Vector2i(int(e["cell"][0]), int(e["cell"][1])) })
	return grid
