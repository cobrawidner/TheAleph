class_name Population
extends RefCounted
## Decides what lives on a level and where, following D1: monster types by
## dungeon level and sprite budget, one monster per 30 floor tiles in packs,
## nothing in sight of the stairs; then chests, crate clusters and body bags.
## Returns plain data; the room turns it into nodes.


static func _config() -> Dictionary:
	return GameData.table("levels")["population"]


## D1 InitLevelMonsters: random types allowed on this level until their
## image cost would exceed the budget.
static func choose_monster_types(dlvl: int, rng: GameRng) -> Array[String]:
	var cfg := _config()
	var pool: Array[String] = []
	for id in GameData.ids("monsters"):
		var m := GameData.monster(id)
		if dlvl >= int(m["min_dlvl"]) and dlvl <= int(m["max_dlvl"]):
			pool.append(id)
	var chosen: Array[String] = []
	var budget := int(cfg["image_budget"])
	while not pool.is_empty() and chosen.size() < int(cfg["max_types"]):
		pool = pool.filter(func(id: String) -> bool: return int(GameData.monster(id)["image"]) <= budget)
		if pool.is_empty():
			break
		var pick: String = pool.pop_at(rng.range_int(0, pool.size() - 1))
		chosen.append(pick)
		budget -= int(GameData.monster(pick)["image"])
	return chosen


## Returns [{ id, tile }]. `blocked` holds tiles nothing may start on.
static func plan_monsters(layout: LevelLayout, dlvl: int, types: Array[String], rng: GameRng, blocked: Dictionary) -> Array[Dictionary]:
	var cfg := _config()
	var floors := layout.floor_tiles()
	var total := floors.size() / int(cfg["floor_tiles_per_monster"])
	var safe := int(cfg["safe_radius"])
	var taken := {}
	var result: Array[Dictionary] = []
	if types.is_empty():
		return result
	var tries := 0
	while result.size() < total and tries < total * 50:
		tries += 1
		var id: String = types[rng.range_int(0, types.size() - 1)]
		var pack := 1
		if dlvl == 1 or rng.range_int(0, 1) == 0:
			pack = 1
		elif dlvl == 2:
			pack = rng.range_int(2, 3)
		else:
			pack = rng.range_int(3, 5)
		pack = mini(pack, total - result.size())
		var leader: Vector2i = floors[rng.range_int(0, floors.size() - 1)]
		if not _can_place(leader, layout, taken, blocked) or _near_stairs(leader, layout, safe):
			continue
		var spot := leader
		var placed := 0
		for attempt in 100:
			if placed >= pack:
				break
			if _can_place(spot, layout, taken, blocked) and not _near_stairs(spot, layout, safe) \
					and maxi(absi(spot.x - leader.x), absi(spot.y - leader.y)) < 4 and _clear_line(layout, leader, spot):
				taken[spot] = true
				result.append({ "id": id, "tile": spot })
				placed += 1
			spot += Iso.DIRECTIONS[rng.range_int(0, 7)]
	return result


## Returns [{ kind, tile, seed }].
static func plan_containers(layout: LevelLayout, rng: GameRng, blocked: Dictionary) -> Array[Dictionary]:
	var cfg: Dictionary = GameData.table("levels")["containers"]
	var floors := layout.floor_tiles()
	var taken := blocked.duplicate()
	var result: Array[Dictionary] = []
	var add := func(kind: String, tile: Vector2i) -> void:
		taken[tile] = true
		result.append({ "kind": kind, "tile": tile, "seed": rng.range_int(0, 1 << 30) })
	for kind in ["locker", "supply_cabinet", "strongbox", "body_bag"]:
		var count := rng.range_int(int(cfg[kind]["count_min"]), int(cfg[kind]["count_max"]))
		for i in count:
			var tile := _open_spot(layout, floors, taken, rng)
			if tile != Vector2i(-1, -1):
				add.call(kind, tile)
	# D1 InitRndBarrels: clusters that keep growing with shrinking odds.
	var crate: Dictionary = cfg["cargo_crate"]
	for group in rng.range_int(int(crate["groups_min"]), int(crate["groups_max"])):
		var tile := _open_spot(layout, floors, taken, rng)
		if tile == Vector2i(-1, -1):
			continue
		add.call("fuel_drum" if rng.range_int(0, int(crate["explosive_one_in_first"]) - 1) == 0 else "cargo_crate", tile)
		var count := 1
		var stop_odds := 0
		while stop_odds == 0 or rng.range_int(0, stop_odds - 1) == 0:
			var next := Vector2i(-1, -1)
			for t in 3:
				var candidate: Vector2i = tile + Iso.DIRECTIONS[rng.range_int(0, 7)]
				if _area_ok(layout, candidate, taken, 0):
					next = candidate
					break
			if next == Vector2i(-1, -1):
				break
			tile = next
			add.call("fuel_drum" if rng.range_int(0, int(crate["explosive_one_in_rest"]) - 1) == 0 else "cargo_crate", tile)
			count += 1
			stop_odds = count / 2
	return result


## D1 PreSpawnSkeleton: a thrall type that already lives on this level, or any allowed here.
static func thrall_type(level_types: Array[String], dlvl: int, rng: GameRng) -> String:
	var options := level_types.filter(func(id: String) -> bool: return GameData.monster(id)["family"] == "drill_thralls")
	if options.is_empty():
		for id in GameData.ids("monsters"):
			var m := GameData.monster(id)
			if m["family"] == "drill_thralls" and dlvl >= int(m["min_dlvl"]) and dlvl <= int(m["max_dlvl"]):
				options.append(id)
	return "" if options.is_empty() else options[rng.range_int(0, options.size() - 1)]


static func _can_place(tile: Vector2i, layout: LevelLayout, taken: Dictionary, blocked: Dictionary) -> bool:
	return layout.get_tile(tile) == LevelLayout.Tile.FLOOR and not taken.has(tile) and not blocked.has(tile)


static func _near_stairs(tile: Vector2i, layout: LevelLayout, radius: int) -> bool:
	for stairs in [layout.stairs_up, layout.stairs_down]:
		if maxi(absi(tile.x - stairs.x), absi(tile.y - stairs.y)) <= radius:
			return true
	return false


static func _clear_line(layout: LevelLayout, a: Vector2i, b: Vector2i) -> bool:
	for t in Iso.line_between(a, b):
		if not layout.is_walkable(t):
			return false
	return true


## A floor tile whose 3 x 3 surroundings are open floor (D1 IsAreaOk).
static func _open_spot(layout: LevelLayout, floors: Array[Vector2i], taken: Dictionary, rng: GameRng) -> Vector2i:
	for attempt in 200:
		var tile: Vector2i = floors[rng.range_int(0, floors.size() - 1)]
		if _area_ok(layout, tile, taken, 1) and not _near_stairs(tile, layout, 2):
			return tile
	return Vector2i(-1, -1)


static func _area_ok(layout: LevelLayout, tile: Vector2i, taken: Dictionary, margin: int) -> bool:
	for dy in range(-margin, margin + 1):
		for dx in range(-margin, margin + 1):
			var t := tile + Vector2i(dx, dy)
			if layout.get_tile(t) != LevelLayout.Tile.FLOOR or taken.has(t):
				return false
	return not _next_to_door(layout, tile)


static func _next_to_door(layout: LevelLayout, tile: Vector2i) -> bool:
	for d in Iso.DIRECTIONS:
		if layout.get_tile(tile + d) == LevelLayout.Tile.DOOR:
			return true
	return false
