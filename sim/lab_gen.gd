class_name LabGen
extends RefCounted
## Halcyon Labs generator (D1's Catacombs role): a grid of rooms joined by
## long straight halls, most of them sealed by doors, with cryo rows (pillar
## lines) in some of the larger rooms. Same 40 x 40 cell map as the Workings,
## each cell 2 x 2 tiles. SUBSTRATA's own algorithm.
##
## The map is split into blocks; most blocks hold one room. Neighbouring rooms
## (right and down) are candidate links; a random spanning tree keeps the level
## connected and a share of the remaining links adds loops, as the Catacombs'
## halls do.


static func generate(tier: Dictionary, rng: GameRng) -> LevelLayout:
	while true:
		var layout := _generate_once(tier, rng)
		if layout != null and layout.floor_tiles().size() >= int(tier["min_floor_tiles"]):
			return layout
	return null


static func _generate_once(tier: Dictionary, rng: GameRng) -> LevelLayout:
	var cells := int(tier["cells"])
	var scale := int(tier["cell_tiles"])
	var blocks := int(tier["blocks"])
	var block_size := (cells - 2) / blocks
	var floor_cells := {}
	var room_cells := {}
	var grid := {}  # Vector2i block -> Rect2i room (cells)
	var rooms: Array[Rect2i] = []
	for by in blocks:
		for bx in blocks:
			if rng.range_int(0, 99) >= int(tier["room_chance"]):
				continue
			var size := Vector2i(rng.range_int(int(tier["room"]["min"]), mini(int(tier["room"]["max"]), block_size - 2)),
				rng.range_int(int(tier["room"]["min"]), mini(int(tier["room"]["max"]), block_size - 2)))
			var origin := Vector2i(1 + bx * block_size, 1 + by * block_size)
			var pos := origin + Vector2i(rng.range_int(1, block_size - size.x - 1), rng.range_int(1, block_size - size.y - 1))
			var rect := Rect2i(pos, size)
			grid[Vector2i(bx, by)] = rect
			rooms.append(rect)
			_carve(floor_cells, rect)
			_carve(room_cells, rect)
	if rooms.size() < 4:
		return null

	# Candidate links: each room to the next room right and the next room down.
	var links: Array = []
	for key: Vector2i in grid:
		for dir in [Vector2i(1, 0), Vector2i(0, 1)]:
			var other: Vector2i = key + dir
			while other.x < blocks and other.y < blocks and not grid.has(other):
				other += dir
			if grid.has(other):
				links.append([key, other])
	# Random spanning tree (Kruskal over a shuffled list), then extra loops.
	for i in range(links.size() - 1, 0, -1):
		var j := rng.range_int(0, i)
		var tmp = links[i]
		links[i] = links[j]
		links[j] = tmp
	var parent := {}
	for key in grid:
		parent[key] = key
	var doors: Array[Dictionary] = []
	for link in links:
		var a: Vector2i = _find(parent, link[0])
		var b: Vector2i = _find(parent, link[1])
		var joins := a != b
		if joins:
			parent[a] = b
		elif rng.range_int(0, 99) >= int(tier["loop_chance"]):
			continue
		_hall(grid[link[0]], grid[link[1]], floor_cells, room_cells, doors, tier, rng)
	# The tree must reach every room; a block grid with gaps can leave islands.
	var root: Vector2i = _find(parent, grid.keys()[0])
	for key in grid:
		if _find(parent, key) != root:
			return null

	var layout := LevelLayout.new(Vector2i(cells, cells) * scale)
	for cell: Vector2i in floor_cells:
		for dy in scale:
			for dx in scale:
				layout.set_tile(cell * scale + Vector2i(dx, dy), LevelLayout.Tile.FLOOR)
	for room in rooms:
		var tiles := Rect2i(room.position * scale, room.size * scale)
		layout.rooms.append(tiles)
		if mini(room.size.x, room.size.y) >= int(tier["cryo_room_min"]) and rng.range_int(0, 99) < int(tier["cryo_chance"]):
			_add_cryo_rows(layout, tiles)
	for door in doors:
		LevelGen._add_door(layout, door, scale)
	LevelGen._add_walls(layout)
	LevelGen._place_stairs(layout, rng)
	return layout


static func _find(parent: Dictionary, key: Vector2i) -> Vector2i:
	while parent[key] != key:
		key = parent[key]
	return key


static func _carve(cells: Dictionary, rect: Rect2i) -> void:
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			cells[Vector2i(x, y)] = true


## A one-cell hall from room `a` to room `b` (b is right of or below a):
## straight where their sides overlap, otherwise one bend. A door sits in the
## first hall cell outside each room, most of the time.
static func _hall(a: Rect2i, b: Rect2i, floor_cells: Dictionary, room_cells: Dictionary,
		doors: Array[Dictionary], tier: Dictionary, rng: GameRng) -> void:
	var horizontal := b.position.x >= a.end.x
	var path: Array[Vector2i] = []
	if horizontal:
		var lo := maxi(a.position.y, b.position.y)
		var hi := mini(a.end.y, b.end.y) - 1
		var start := Vector2i(a.end.x, rng.range_int(a.position.y, a.end.y - 1))
		var finish := Vector2i(b.position.x - 1, rng.range_int(b.position.y, b.end.y - 1))
		if lo <= hi:
			start.y = rng.range_int(lo, hi)
			finish.y = start.y
		# Bend inside the hall, never on its first or last cell, where the doors go.
		var room_for_doors := start.y == finish.y or finish.x - start.x >= 2
		var bend := start.x if finish.x - start.x < 2 else rng.range_int(start.x + 1, finish.x - 1)
		for x in range(start.x, bend + 1):
			path.append(Vector2i(x, start.y))
		for y in range(mini(start.y, finish.y), maxi(start.y, finish.y) + 1):
			path.append(Vector2i(bend, y))
		for x in range(bend, finish.x + 1):
			path.append(Vector2i(x, finish.y))
		if room_for_doors:
			_door_at(Vector2i(a.end.x, start.y), Vector2i(1, 0), room_cells, doors, tier, rng)
			_door_at(Vector2i(b.position.x - 1, finish.y), Vector2i(-1, 0), room_cells, doors, tier, rng)
	else:
		var lo := maxi(a.position.x, b.position.x)
		var hi := mini(a.end.x, b.end.x) - 1
		var start := Vector2i(rng.range_int(a.position.x, a.end.x - 1), a.end.y)
		var finish := Vector2i(rng.range_int(b.position.x, b.end.x - 1), b.position.y - 1)
		if lo <= hi:
			start.x = rng.range_int(lo, hi)
			finish.x = start.x
		var room_for_doors := start.x == finish.x or finish.y - start.y >= 2
		var bend := start.y if finish.y - start.y < 2 else rng.range_int(start.y + 1, finish.y - 1)
		for y in range(start.y, bend + 1):
			path.append(Vector2i(start.x, y))
		for x in range(mini(start.x, finish.x), maxi(start.x, finish.x) + 1):
			path.append(Vector2i(x, bend))
		for y in range(bend, finish.y + 1):
			path.append(Vector2i(finish.x, y))
		if room_for_doors:
			_door_at(Vector2i(start.x, a.end.y), Vector2i(0, 1), room_cells, doors, tier, rng)
			_door_at(Vector2i(finish.x, b.position.y - 1), Vector2i(0, -1), room_cells, doors, tier, rng)
	for cell in path:
		floor_cells[cell] = true


static func _door_at(cell: Vector2i, axis: Vector2i, room_cells: Dictionary, doors: Array[Dictionary],
		tier: Dictionary, rng: GameRng) -> void:
	if room_cells.has(cell):
		return
	var arch := false
	if rng.range_int(0, 99) >= int(tier["door_chance"]):
		if not LevelGen.arch_here(cell, tier):
			return
		arch = true
	for d in doors:
		if d["cell"] == cell:
			return
	doors.append({ "cell": cell, "axis": axis, "arch": arch })


## Cryo rows: lines of pods (solid tiles) down the long side of a room, with
## an aisle between them, like the GDD's "cryo rows".
static func _add_cryo_rows(layout: LevelLayout, room: Rect2i) -> void:
	var along_x := room.size.x >= room.size.y
	if along_x:
		for y in range(room.position.y + 2, room.end.y - 2, 3):
			for x in range(room.position.x + 2, room.end.x - 2, 2):
				layout.set_tile(Vector2i(x, y), LevelLayout.Tile.WALL)
	else:
		for x in range(room.position.x + 2, room.end.x - 2, 3):
			for y in range(room.position.y + 2, room.end.y - 2, 2):
				layout.set_tile(Vector2i(x, y), LevelLayout.Tile.WALL)
