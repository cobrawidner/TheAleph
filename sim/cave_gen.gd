class_name CaveGen
extends RefCounted
## The Antechamber generator (D1's Caves role): cellular-automata caverns,
## carved chambers, galleries that repeat (one gallery shape stamped more than
## once, pillared and lined with inscribed tablets) and rivers of glowing
## fluid that can only be crossed where they leave a gap. Same 40 x 40 cell
## map as the other tiers, each cell 2 x 2 tiles. SUBSTRATA's own algorithm.

const N8: Array[Vector2i] = [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1),
	Vector2i(1, 1), Vector2i(-1, 1), Vector2i(1, -1), Vector2i(-1, -1)]
const N4: Array[Vector2i] = [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]


static func generate(tier: Dictionary, rng: GameRng) -> LevelLayout:
	while true:
		var layout := _generate_once(tier, rng)
		if layout != null and layout.floor_tiles().size() >= int(tier["min_floor_tiles"]):
			return layout
	return null


static func _generate_once(tier: Dictionary, rng: GameRng) -> LevelLayout:
	var n := int(tier["cells"])
	var scale := int(tier["cell_tiles"])
	# 0 rock, 1 floor, 2 fluid
	var cells := PackedByteArray()
	cells.resize(n * n)
	for y in range(1, n - 1):
		for x in range(1, n - 1):
			cells[y * n + x] = 1 if rng.range_int(0, 99) < int(tier["cave_fill"]) else 0
	for i in int(tier["cave_smoothing"]):
		cells = _smooth(cells, n)

	# Chambers and galleries: the places quests and stairs can use.
	var rooms: Array[Rect2i] = []
	for i in rng.range_int(int(tier["chambers"]["min"]), int(tier["chambers"]["max"])):
		var size := Vector2i(rng.range_int(4, 7), rng.range_int(4, 7))
		var rect := Rect2i(Vector2i(rng.range_int(2, n - size.x - 2), rng.range_int(2, n - size.y - 2)), size)
		if rooms.any(func(r: Rect2i) -> bool: return r.grow(1).intersects(rect)):
			continue
		_fill(cells, n, rect, 1)
		rooms.append(rect)
	var galleries: Array[Rect2i] = []
	var gallery_size := Vector2i(rng.range_int(9, 13), 4)
	if rng.range_int(0, 1) == 0:
		gallery_size = Vector2i(gallery_size.y, gallery_size.x)
	for i in int(tier["gallery_copies"]):
		for attempt in 30:
			var rect := Rect2i(Vector2i(rng.range_int(2, n - gallery_size.x - 2), rng.range_int(2, n - gallery_size.y - 2)), gallery_size)
			if rooms.any(func(r: Rect2i) -> bool: return r.grow(1).intersects(rect)):
				continue
			_fill(cells, n, rect, 1)
			rooms.append(rect)
			galleries.append(rect)
			break
	if rooms.size() < 4:
		return null

	# Tunnels chain every chamber and gallery to the next, so all of them connect.
	for i in range(1, rooms.size()):
		_tunnel(cells, n, rooms[i - 1].get_center(), rooms[i].get_center(), rng)
	# Keep only the cave connected to the first chamber.
	var keep := _component(cells, n, rooms[0].get_center())
	for y in n:
		for x in n:
			if cells[y * n + x] == 1 and not keep.has(Vector2i(x, y)):
				cells[y * n + x] = 0

	# Rivers of glowing fluid, kept out of chambers and galleries, then bridged
	# wherever they cut the cave in two.
	for r in rng.range_int(int(tier["rivers"]["min"]), int(tier["rivers"]["max"])):
		_river(cells, n, rooms, rng)
	_bridge(cells, n, rooms[0].get_center())

	var layout := LevelLayout.new(Vector2i(n, n) * scale)
	for y in n:
		for x in n:
			var v := cells[y * n + x]
			if v == 0:
				continue
			for dy in scale:
				for dx in scale:
					layout.set_tile(Vector2i(x, y) * scale + Vector2i(dx, dy),
						LevelLayout.Tile.FLOOR if v == 1 else LevelLayout.Tile.FLUID)
	for room in rooms:
		layout.rooms.append(Rect2i(room.position * scale, room.size * scale))
	for g in galleries:
		var tiles := Rect2i(g.position * scale, g.size * scale)
		_gallery_dressing(layout, tiles)
	LevelGen._add_walls(layout)
	_wall_in_fluid(layout)
	LevelGen._place_stairs(layout, rng)
	# Anything a river or a pillar cut off for good is filled in with rock.
	var reach := layout.reachable_from(layout.stairs_up)
	for t in layout.floor_tiles():
		if not reach.has(t):
			layout.set_tile(t, LevelLayout.Tile.WALL)
	return layout


## Rock beside a river shows as wall too, so the fluid sits in a channel.
static func _wall_in_fluid(layout: LevelLayout) -> void:
	var walls: Array[Vector2i] = []
	for y in layout.size.y:
		for x in layout.size.x:
			var t := Vector2i(x, y)
			if layout.get_tile(t) != LevelLayout.Tile.VOID:
				continue
			for d in N8:
				if layout.get_tile(t + d) == LevelLayout.Tile.FLUID:
					walls.append(t)
					break
	for t in walls:
		layout.set_tile(t, LevelLayout.Tile.WALL)


## 4-5 rule: rock with 5+ rock neighbours stays rock, floor with 5+ becomes rock.
static func _smooth(cells: PackedByteArray, n: int) -> PackedByteArray:
	var out := cells.duplicate()
	for y in range(1, n - 1):
		for x in range(1, n - 1):
			var rock := 0
			for d in N8:
				if cells[(y + d.y) * n + x + d.x] == 0:
					rock += 1
			out[y * n + x] = 0 if rock >= 5 else 1
	return out


static func _fill(cells: PackedByteArray, n: int, rect: Rect2i, value: int) -> void:
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			cells[y * n + x] = value


## An L-shaped one-cell tunnel between two points, bending at random.
static func _tunnel(cells: PackedByteArray, n: int, a: Vector2i, b: Vector2i, rng: GameRng) -> void:
	var corner := Vector2i(b.x, a.y) if rng.range_int(0, 1) == 0 else Vector2i(a.x, b.y)
	for leg in [[a, corner], [corner, b]]:
		var p: Vector2i = leg[0]
		var q: Vector2i = leg[1]
		var step := Vector2i(signi(q.x - p.x), signi(q.y - p.y))
		while true:
			if p.x > 0 and p.y > 0 and p.x < n - 1 and p.y < n - 1:
				cells[p.y * n + p.x] = 1
			if p == q:
				break
			p += step


static func _component(cells: PackedByteArray, n: int, start: Vector2i) -> Dictionary:
	var seen := { start: true }
	var queue: Array[Vector2i] = [start]
	var head := 0
	while head < queue.size():
		var c := queue[head]
		head += 1
		for d in N4:
			var m: Vector2i = c + d
			if m.x < 0 or m.y < 0 or m.x >= n or m.y >= n or seen.has(m) or cells[m.y * n + m.x] != 1:
				continue
			seen[m] = true
			queue.append(m)
	return seen


## A river wanders from one map edge toward the other, turning floor into fluid
## (never inside a chamber or gallery, never touching rock edges it can't flow through).
static func _river(cells: PackedByteArray, n: int, rooms: Array[Rect2i], rng: GameRng) -> void:
	var across := rng.range_int(0, 1) == 0
	var p := Vector2i(1, rng.range_int(4, n - 5)) if across else Vector2i(rng.range_int(4, n - 5), 1)
	var main := Vector2i(1, 0) if across else Vector2i(0, 1)
	for step in n * 2:
		if p.x <= 0 or p.y <= 0 or p.x >= n - 1 or p.y >= n - 1:
			break
		var in_room := rooms.any(func(r: Rect2i) -> bool: return r.grow(1).has_point(p))
		if cells[p.y * n + p.x] == 1 and not in_room:
			cells[p.y * n + p.x] = 2
		var roll := rng.range_int(0, 9)
		if roll < 6:
			p += main
		elif roll < 8:
			p += Vector2i(main.y, main.x)
		else:
			p -= Vector2i(main.y, main.x)


## Wherever fluid has cut floor off from the main cave, the river leaves a gap:
## a fluid cell between reached and unreached floor turns back into floor.
static func _bridge(cells: PackedByteArray, n: int, start: Vector2i) -> void:
	for pass_count in 200:
		var reached := _component(cells, n, start)
		var bridged := false
		for y in range(1, n - 1):
			for x in range(1, n - 1):
				if cells[y * n + x] != 2:
					continue
				var c := Vector2i(x, y)
				var touches_reached := false
				var touches_other := false
				for d in N4:
					var m: Vector2i = c + d
					if cells[m.y * n + m.x] == 1:
						if reached.has(m):
							touches_reached = true
						else:
							touches_other = true
				if touches_reached and touches_other:
					cells[y * n + x] = 1
					bridged = true
					break
			if bridged:
				break
		if not bridged:
			return


## Galleries: pillars down both long sides and tablets set against them.
static func _gallery_dressing(layout: LevelLayout, rect: Rect2i) -> void:
	var long_x := rect.size.x >= rect.size.y
	var length := rect.size.x if long_x else rect.size.y
	for i in range(2, length - 2, 3):
		for side in [1, (rect.size.y if long_x else rect.size.x) - 2]:
			var t := rect.position + (Vector2i(i, side) if long_x else Vector2i(side, i))
			layout.set_tile(t, LevelLayout.Tile.WALL)
			var tablet := t + (Vector2i(1, 0) if long_x else Vector2i(0, 1))
			if layout.get_tile(tablet) == LevelLayout.Tile.FLOOR:
				layout.decor.append({ "kind": "tablet", "tile": tablet })
