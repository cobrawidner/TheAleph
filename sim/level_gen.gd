class_name LevelGen
extends RefCounted
## Room-and-corridor generator for the Workings (D1's Cathedral role).
## Rooms grow outward from a central hall on a 40 x 40 cell grid; each cell
## becomes 2 x 2 tiles, as D1's mega-tiles do. Walls are the tiles bordering
## floor; everything else is solid void. SUBSTRATA's own algorithm.

const SIDES: Array[Vector2i] = [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]


## Like D1, a level that comes out too small is thrown away and regenerated.
static func generate(tier: Dictionary, rng: GameRng) -> LevelLayout:
	while true:
		var layout := _generate_once(tier, rng)
		if layout.floor_tiles().size() >= int(tier["min_floor_tiles"]):
			return layout
	return null


static func _generate_once(tier: Dictionary, rng: GameRng) -> LevelLayout:
	var cells := int(tier["cells"])
	var scale := int(tier["cell_tiles"])
	var floor_cells := {}
	var rooms: Array[Rect2i] = []
	var doors: Array[Dictionary] = []  # { cell: Vector2i, axis: Vector2i }

	var first := _random_size(tier["first_room"], rng)
	var first_room := Rect2i((Vector2i(cells, cells) - first) / 2, first)
	_carve(floor_cells, first_room)
	rooms.append(first_room)

	# Grow from random existing rooms until the level is full or attempts run out.
	for attempt in int(tier["growth_attempts"]):
		if rooms.size() >= int(tier["max_rooms"]):
			break
		var room: Rect2i = rooms[rng.range_int(0, rooms.size() - 1)]
		_try_branch(room, SIDES[rng.range_int(0, 3)], tier, cells, rooms, floor_cells, doors, rng)

	var layout := LevelLayout.new(Vector2i(cells, cells) * scale)
	for cell: Vector2i in floor_cells:
		for dy in scale:
			for dx in scale:
				layout.set_tile(cell * scale + Vector2i(dx, dy), LevelLayout.Tile.FLOOR)
	for room in rooms:
		layout.rooms.append(Rect2i(room.position * scale, room.size * scale))
		if mini(room.size.x, room.size.y) >= int(tier["pillar_room_min"]) and rng.range_int(0, 99) < int(tier["pillar_chance"]):
			_add_pillars(layout, layout.rooms[-1])
	for door in doors:
		_add_door(layout, door, scale)
	_add_walls(layout)
	_place_stairs(layout, rng)
	return layout


static func _random_size(range_data: Dictionary, rng: GameRng) -> Vector2i:
	return Vector2i(rng.range_int(int(range_data["min"]), int(range_data["max"])),
		rng.range_int(int(range_data["min"]), int(range_data["max"])))


## Tries to attach a room to `room` on `side` through a straight corridor.
## Returns the new room, or an empty Rect2i if it doesn't fit.
static func _try_branch(room: Rect2i, side: Vector2i, tier: Dictionary, cells: int, rooms: Array[Rect2i],
		floor_cells: Dictionary, doors: Array[Dictionary], rng: GameRng) -> Rect2i:
	var size := _random_size(tier["room"], rng)
	var length := rng.range_int(int(tier["corridor"]["min"]), int(tier["corridor"]["max"]))
	var corridor: Array[Vector2i] = []
	var new_room: Rect2i
	if side.x != 0:
		var y := rng.range_int(room.position.y, room.end.y - 1)
		var start_x := room.end.x if side.x > 0 else room.position.x - 1
		for i in length:
			corridor.append(Vector2i(start_x + side.x * i, y))
		var room_x := start_x + side.x * length if side.x > 0 else start_x - length - size.x + 1
		new_room = Rect2i(room_x, y - rng.range_int(0, size.y - 1), size.x, size.y)
	else:
		var x := rng.range_int(room.position.x, room.end.x - 1)
		var start_y := room.end.y if side.y > 0 else room.position.y - 1
		for i in length:
			corridor.append(Vector2i(x, start_y + side.y * i))
		var room_y := start_y + side.y * length if side.y > 0 else start_y - length - size.y + 1
		new_room = Rect2i(x - rng.range_int(0, size.x - 1), room_y, size.x, size.y)
	# Keep a ring of cells free at the map edge so walls fit.
	if not Rect2i(1, 1, cells - 2, cells - 2).encloses(new_room):
		return Rect2i()
	for other in rooms:
		if other.grow(1).intersects(new_room):
			return Rect2i()
	for cell in corridor:
		for other in rooms:
			if other != room and other.grow(1).has_point(cell):
				return Rect2i()
	_carve(floor_cells, new_room)
	for cell in corridor:
		floor_cells[cell] = true
	if rng.range_int(0, 99) < int(tier["door_chance"]):
		doors.append({ "cell": corridor[0], "axis": side })
	elif arch_here(corridor[0], tier):
		doors.append({ "cell": corridor[0], "axis": side, "arch": true })
	rooms.append(new_room)
	return new_room


static func _carve(floor_cells: Dictionary, rect: Rect2i) -> void:
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			floor_cells[Vector2i(x, y)] = true


## A corridor mouth with no door takes an arch `arch_chance` percent of the
## time (levels.json, 0 if absent). Decided by a hash of the cell, not the RNG,
## so turning arches on doesn't reshuffle the rest of the level.
static func arch_here(cell: Vector2i, tier: Dictionary) -> bool:
	var chance := int(tier.get("arch_chance", 0))
	return chance > 0 and posmod(cell.x * 73856093 ^ cell.y * 19349663, 100) < chance


## A door (or arch) narrows the corridor's first cell to one tile: door on one
## half, wall on the other.
static func _add_door(layout: LevelLayout, door: Dictionary, scale: int) -> void:
	var base: Vector2i = door["cell"] * scale
	var axis: Vector2i = door["axis"]
	var column := base + (Vector2i(scale - 1, 0) if axis.x < 0 else Vector2i.ZERO) if axis.x != 0 \
		else base + (Vector2i(0, scale - 1) if axis.y < 0 else Vector2i.ZERO)
	var across := Vector2i(0, 1) if axis.x != 0 else Vector2i(1, 0)
	layout.set_tile(column, LevelLayout.Tile.ARCH if door.get("arch", false) else LevelLayout.Tile.DOOR)
	for i in range(1, scale):
		layout.set_tile(column + across * i, LevelLayout.Tile.WALL)


static func _add_pillars(layout: LevelLayout, room: Rect2i) -> void:
	for y in range(room.position.y + 2, room.end.y - 2, 4):
		for x in range(room.position.x + 2, room.end.x - 2, 4):
			layout.set_tile(Vector2i(x, y), LevelLayout.Tile.WALL)


static func _add_walls(layout: LevelLayout) -> void:
	var walls: Array[Vector2i] = []
	for y in layout.size.y:
		for x in layout.size.x:
			var t := Vector2i(x, y)
			if layout.get_tile(t) != LevelLayout.Tile.VOID:
				continue
			for dy in [-1, 0, 1]:
				for dx in [-1, 0, 1]:
					if layout.is_walkable(t + Vector2i(dx, dy)):
						walls.append(t)
	for t in walls:
		layout.set_tile(t, LevelLayout.Tile.WALL)


## Up stairs in a random room, against its back wall; down stairs in the room
## farthest from them, a 2 x 2 stairwell.
static func _place_stairs(layout: LevelLayout, rng: GameRng) -> void:
	var up_room := layout.rooms[rng.range_int(0, layout.rooms.size() - 1)]
	place_up_stairs(layout, up_room)
	var dist := layout.reachable_from(layout.stairs_up)
	var best := up_room
	var best_dist := -1
	for room in layout.rooms:
		var spot := _stairs_spot(layout, room)
		if dist.get(spot, -1) > best_dist:
			best_dist = dist[spot]
			best = room
	place_down_stairs(layout, best)


## The up stairs climb into a back wall (the up-right or up-left one, which the
## camera sees): a 2 x 2 footprint against it, stairs_up its front corner (the
## tile you step on). Tries `room` first, then the other rooms; with no free
## wall run anywhere they stand in the open near the room's centre.
## `candidates` limits the other rooms tried (the Flesh keeps its middle chamber clear).
static func place_up_stairs(layout: LevelLayout, room: Rect2i, candidates: Array = []) -> void:
	var order: Array[Rect2i] = [room]
	for r: Rect2i in (candidates if not candidates.is_empty() else layout.rooms):
		if r != room:
			order.append(r)
	for r in order:
		var best := {}
		var best_d := INF
		var centre := Vector2(r.get_center())
		for y in range(r.position.y, r.end.y + 1):
			for x in range(r.position.x, r.end.x + 1):
				var c := Vector2i(x, y)
				for wall: Vector2i in [Vector2i(0, -1), Vector2i(-1, 0)]:
					if _wall_run_ok(layout, c, wall):
						var d := Vector2(c).distance_to(centre)
						if d < best_d:
							best_d = d
							best = { "tile": c, "wall": wall }
		if not best.is_empty():
			layout.stairs_up = best["tile"]
			layout.stairs_up_wall = best["wall"]
			return
	layout.stairs_up = _stairs_spot(layout, room)
	layout.stairs_up_wall = Vector2i.ZERO


## A 2 x 2 footprint with front corner `c`: all floor, wall right behind its back
## row along `wall`, and floor in front of its front row (the way onto it).
static func _wall_run_ok(layout: LevelLayout, c: Vector2i, wall: Vector2i) -> bool:
	var along := Vector2i(1, 0) if wall == Vector2i(0, -1) else Vector2i(0, 1)
	for i in 2:
		var front := c - along * i
		var back := front + wall
		if layout.get_tile(front) != LevelLayout.Tile.FLOOR or layout.get_tile(back) != LevelLayout.Tile.FLOOR 				or layout.get_tile(back + wall) != LevelLayout.Tile.WALL or layout.get_tile(front - wall) != LevelLayout.Tile.FLOOR:
			return false
	return true


## The down stairs: a 2 x 2 walled stairwell head near the room's centre with
## open floor all round it, so it never plugs a passage; its doorway faces
## down-left, or down-right (art mirrored) on alternate tiles. Else one tile.
static func place_down_stairs(layout: LevelLayout, room: Rect2i) -> void:
	var centre := Vector2(room.get_center())
	var size := Vector2i(2, 2)
	var best := Vector2i(-1, -1)
	var best_d := INF
	for y in range(room.position.y, room.end.y + 1):
		for x in range(room.position.x, room.end.x + 1):
			var c := Vector2i(x, y)
			if _clear_box(layout, c - size, size + Vector2i(2, 2)):
				var d := Vector2(c).distance_to(centre)
				if d < best_d:
					best_d = d
					best = c
	if best != Vector2i(-1, -1):
		layout.stairs_down = best
		layout.stairs_down_size = size
		layout.stairs_down_flip = (best.x + best.y) % 2 == 1
	else:
		layout.stairs_down = _stairs_spot(layout, room)
		layout.stairs_down_size = Vector2i.ONE
		layout.stairs_down_flip = false


static func _clear_box(layout: LevelLayout, from: Vector2i, size: Vector2i) -> bool:
	for y in range(from.y, from.y + size.y):
		for x in range(from.x, from.x + size.x):
			if layout.get_tile(Vector2i(x, y)) != LevelLayout.Tile.FLOOR:
				return false
	return true


## A floor tile near the room's center that isn't a pillar.
static func _stairs_spot(layout: LevelLayout, room: Rect2i) -> Vector2i:
	var center := room.get_center()
	for radius in 3:
		for y in range(center.y - radius, center.y + radius + 1):
			for x in range(center.x - radius, center.x + radius + 1):
				if layout.get_tile(Vector2i(x, y)) == LevelLayout.Tile.FLOOR:
					return Vector2i(x, y)
	return room.position
