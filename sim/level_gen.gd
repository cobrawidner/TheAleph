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
	rooms.append(new_room)
	return new_room


static func _carve(floor_cells: Dictionary, rect: Rect2i) -> void:
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			floor_cells[Vector2i(x, y)] = true


## A door narrows the corridor's first cell to one tile: door on one half,
## wall on the other.
static func _add_door(layout: LevelLayout, door: Dictionary, scale: int) -> void:
	var base: Vector2i = door["cell"] * scale
	var axis: Vector2i = door["axis"]
	var column := base + (Vector2i(scale - 1, 0) if axis.x < 0 else Vector2i.ZERO) if axis.x != 0 \
		else base + (Vector2i(0, scale - 1) if axis.y < 0 else Vector2i.ZERO)
	var across := Vector2i(0, 1) if axis.x != 0 else Vector2i(1, 0)
	layout.set_tile(column, LevelLayout.Tile.DOOR)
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


## Up stairs in a random room; down stairs in the room farthest from it.
static func _place_stairs(layout: LevelLayout, rng: GameRng) -> void:
	var up_room := layout.rooms[rng.range_int(0, layout.rooms.size() - 1)]
	layout.stairs_up = _stairs_spot(layout, up_room)
	var dist := layout.reachable_from(layout.stairs_up)
	var best := up_room
	var best_dist := -1
	for room in layout.rooms:
		var spot := _stairs_spot(layout, room)
		if dist.get(spot, -1) > best_dist:
			best_dist = dist[spot]
			best = room
	layout.stairs_down = _stairs_spot(layout, best)


## A floor tile near the room's center that isn't a pillar.
static func _stairs_spot(layout: LevelLayout, room: Rect2i) -> Vector2i:
	var center := room.get_center()
	for radius in 3:
		for y in range(center.y - radius, center.y + radius + 1):
			for x in range(center.x - radius, center.x + radius + 1):
				if layout.get_tile(Vector2i(x, y)) == LevelLayout.Tile.FLOOR:
					return Vector2i(x, y)
	return room.position
