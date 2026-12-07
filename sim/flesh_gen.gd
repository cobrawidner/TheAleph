class_name FleshGen
extends RefCounted
## The Dreaming Flesh (D1's Hell role). D1 builds one 20 x 20 quarter of a
## Hell level and mirrors it both ways, so every Hell level is symmetrical.
## SUBSTRATA does the same: rooms grow (LevelGen's corridor-and-room branching)
## off a first room set in the quarter's inner corner, then the quarter is
## mirrored left-right and top-bottom. The four copies of the first room meet
## as one great chamber in the middle of the level; on the last level that is
## the Sleeper's Avatar's, sealed until three nerve clusters (D1's levers)
## elsewhere on the level are torn out, and there is no way further down.
## layout.rooms[0] is always the middle chamber.

const NO_TILE := Vector2i(-1, -1)


static func generate(tier: Dictionary, dlvl: int, rng: GameRng) -> LevelLayout:
	while true:
		var layout := _generate_once(tier, dlvl, rng)
		if layout.floor_tiles().size() >= int(tier["min_floor_tiles"]):
			return layout
	return null


static func _generate_once(tier: Dictionary, dlvl: int, rng: GameRng) -> LevelLayout:
	var cells := int(tier["cells"])
	var q := cells / 2
	var scale := int(tier["cell_tiles"])
	var floor_cells := {}
	var rooms: Array[Rect2i] = []
	var doors: Array[Dictionary] = []

	var first := LevelGen._random_size(tier["first_room"], rng)
	var first_room := Rect2i(Vector2i(q, q) - first, first)
	LevelGen._carve(floor_cells, first_room)
	rooms.append(first_room)
	# LevelGen keeps rooms inside Rect2i(1, 1, cells - 2, cells - 2): passing q + 1 lets a
	# quarter's rooms reach its inner edges, where they join their mirror copies.
	for attempt in int(tier["growth_attempts"]):
		if rooms.size() >= int(tier["max_rooms"]):
			break
		var room: Rect2i = rooms[rng.range_int(0, rooms.size() - 1)]
		LevelGen._try_branch(room, LevelGen.SIDES[rng.range_int(0, 3)], tier, q + 1, rooms, floor_cells, doors, rng)

	# Build the quarter tile by tile (floor, then doors), then copy it into the other three
	# quarters mirrored, so doors and their wall halves mirror exactly too.
	var layout := LevelLayout.new(Vector2i(cells, cells) * scale)
	for cell: Vector2i in floor_cells:
		for dy in scale:
			for dx in scale:
				layout.set_tile(cell * scale + Vector2i(dx, dy), LevelLayout.Tile.FLOOR)
	for door in doors:
		LevelGen._add_door(layout, door, scale)
	var half := q * scale
	var full := cells * scale
	for y in half:
		for x in half:
			var v := layout.get_tile(Vector2i(x, y))
			layout.set_tile(Vector2i(full - 1 - x, y), v)
			layout.set_tile(Vector2i(x, full - 1 - y), v)
			layout.set_tile(Vector2i(full - 1 - x, full - 1 - y), v)
	var middle := Rect2i(first_room.position, first_room.size * 2)
	layout.rooms.append(Rect2i(middle.position * scale, middle.size * scale))
	for i in range(1, rooms.size()):
		for r in _mirror_rects(rooms[i], cells):
			layout.rooms.append(Rect2i(r.position * scale, r.size * scale))
	LevelGen._add_walls(layout)
	_place_stairs(layout, dlvl == int(tier["last_dlvl"]), rng)
	_dress(layout, tier, dlvl, rng)
	return layout


static func _mirror_rects(r: Rect2i, cells: int) -> Array[Rect2i]:
	var fx := cells - r.end.x
	var fy := cells - r.end.y
	return [r, Rect2i(fx, r.position.y, r.size.x, r.size.y), Rect2i(r.position.x, fy, r.size.x, r.size.y), Rect2i(fx, fy, r.size.x, r.size.y)]


## Up stairs in a random side room; down stairs in the side room farthest from
## them, or none on the last level. Never in the middle chamber.
static func _place_stairs(layout: LevelLayout, last: bool, rng: GameRng) -> void:
	var sides := layout.rooms.slice(1)
	var up_room: Rect2i = sides[rng.range_int(0, sides.size() - 1)]
	LevelGen.place_up_stairs(layout, up_room, sides)
	layout.stairs_down = NO_TILE
	if last:
		return
	var dist := layout.reachable_from(layout.stairs_up)
	var best_dist := -1
	var best_room := Rect2i()
	for room: Rect2i in sides:
		var spot := LevelGen._stairs_spot(layout, room)
		if dist.get(spot, -1) > best_dist:
			best_dist = dist[spot]
			best_room = room
	if best_dist >= 0:
		LevelGen.place_down_stairs(layout, best_room)


## Faces in the walls and half-swallowed Halcyon wrecks (GDD levels 13-14),
## and on the last level the three nerve clusters, as far apart as the side
## rooms allow.
static func _dress(layout: LevelLayout, tier: Dictionary, dlvl: int, rng: GameRng) -> void:
	var taken := {}
	# Both stairs' whole footprints (2 x 2 when they fit), with a tile around them.
	for stairs: Vector2i in [layout.stairs_up, layout.stairs_down]:
		for y in range(-2, 2):
			for x in range(-2, 2):
				taken[stairs + Vector2i(x, y)] = true
	if tier["face_dlvls"].any(func(d: Variant) -> bool: return int(d) == dlvl):
		var by_wall := _floor_by_wall(layout)
		for i in rng.range_int(int(tier["faces"]["min"]), int(tier["faces"]["max"])):
			_put(layout, "face", by_wall, taken, rng)
		var open := layout.floor_tiles()
		for i in rng.range_int(int(tier["swallowed"]["min"]), int(tier["swallowed"]["max"])):
			_put(layout, "swallowed", open, taken, rng)
	if dlvl == int(tier["last_dlvl"]):
		var spots: Array[Vector2i] = []
		var middle := layout.rooms[0].get_center()
		var sides := layout.rooms.slice(1)
		# One per mirror quarter but the up stairs' quarter: three corners of the level, far from the middle.
		var up_quarter := _quarter(layout.stairs_up, layout.size)
		for quarter in 4:
			if quarter == up_quarter or spots.size() >= int(tier["nerves"]):
				continue
			var best := NO_TILE
			for room: Rect2i in sides:
				var c := LevelGen._stairs_spot(layout, room)
				if _quarter(c, layout.size) == quarter and not taken.has(c) \
						and (best == NO_TILE or (c - middle).length_squared() > (best - middle).length_squared()):
					best = c
			if best != NO_TILE:
				spots.append(best)
				taken[best] = true
		for t in spots:
			layout.decor.append({ "kind": "nerve", "tile": t })


static func _quarter(t: Vector2i, size: Vector2i) -> int:
	return (1 if t.x >= size.x / 2 else 0) + (2 if t.y >= size.y / 2 else 0)


static func _floor_by_wall(layout: LevelLayout) -> Array[Vector2i]:
	var result: Array[Vector2i] = []
	for t in layout.floor_tiles():
		for d in LevelGen.SIDES:
			if layout.get_tile(t + d) == LevelLayout.Tile.WALL:
				result.append(t)
				break
	return result


static func _put(layout: LevelLayout, kind: String, options: Array[Vector2i], taken: Dictionary, rng: GameRng) -> void:
	for attempt in 50:
		var t: Vector2i = options[rng.range_int(0, options.size() - 1)]
		if not taken.has(t) and layout.get_tile(t) == LevelLayout.Tile.FLOOR:
			layout.decor.append({ "kind": kind, "tile": t })
			taken[t] = true
			return
