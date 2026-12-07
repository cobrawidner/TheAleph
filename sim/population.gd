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


## D1 THEME_LIBRARY: the level's archive rooms (levels.json "archives").
## Returns [{ room, shelf, lamps, consoles: [{ tile, seed, spent }], guards: [tile] }];
## empty on tiers without archives.
## `others` gets the themed rooms that didn't become archives (D1: a themed
## room gets one of the other themes); on a tier with no archives every themed
## room goes there.
static func plan_archives(layout: LevelLayout, tier_id: String, rng: GameRng, blocked: Dictionary,
		others: Array[Rect2i] = []) -> Array[Dictionary]:
	var cfg: Dictionary = GameData.table("levels")["archives"]
	var result: Array[Dictionary] = []
	var has_archives: bool = cfg["tiers"].has(tier_id)
	var t: Dictionary = cfg["tiers"].get(tier_id, {})
	var safe := int(_config()["safe_radius"])
	var candidates: Array[Rect2i] = []
	for room in layout.rooms:
		var floors := _room_floor(layout, room)
		if floors.size() < int(cfg["room_tiles_min"]) or floors.size() > int(cfg["room_tiles_max"]):
			continue
		if room.grow(1).has_point(layout.stairs_up) or room.grow(1).has_point(layout.stairs_down):
			continue
		if floors.any(func(f: Vector2i) -> bool: return blocked.has(f)):
			continue
		candidates.append(room)
	var themed := 0
	while not candidates.is_empty() and themed < int(cfg["themed_rooms_max"]):
		var room: Rect2i = candidates.pop_at(rng.range_int(0, candidates.size() - 1))
		themed += 1
		if not has_archives:
			others.append(room)
			continue
		if rng.range_int(0, int(cfg["theme_one_in"]) - 1) != 0:
			others.append(room)
			continue
		var taken := blocked.duplicate()
		var spots := _shelf_spots(layout, room, taken)
		if spots.is_empty():
			others.append(room)
			continue
		var spot: Array = spots[rng.range_int(0, spots.size() - 1)]
		var archive := { "room": room, "shelf": spot[0], "seed": rng.range_int(0, 1 << 30), "lamps": [spot[1], spot[2]],
			"consoles": [], "guards": [] }
		for p: Vector2i in spot:
			taken[p] = true
		var c := int(t["console_one_in"])
		for tile in _room_floor(layout, room):
			if _area_ok(layout, tile, taken, 1) and rng.range_int(0, c - 1) == 0:
				taken[tile] = true
				archive["consoles"].append({ "tile": tile, "seed": rng.range_int(0, 1 << 30),
					"spent": rng.range_int(0, 2 * c - 1) != 0 })
		var g := int(t["guard_one_in"])
		for tile in _room_floor(layout, room):
			if not taken.has(tile) and not _near_stairs(tile, layout, safe) and rng.range_int(0, g - 1) == 0:
				archive["guards"].append(tile)
		result.append(archive)
	return result


## D1's other themes (levels.json "themes") for the themed rooms archives
## didn't take. [{ kind, room, center, props, decals, lights (with tint),
## guards: [tile], prefer, chest: { tile, kind, seed } or {}, monolith: tile or
## (-1, -1), treasure: [{ tile, item, seed }], pit_item: { tile, seed } or {} }]
static func plan_themes(layout: LevelLayout, tier_id: String, dlvl: int, rooms: Array[Rect2i], rng: GameRng,
		blocked: Dictionary) -> Array[Dictionary]:
	var cfg: Dictionary = GameData.table("levels")["themes"]
	var result: Array[Dictionary] = []
	var used := {}
	var safe := int(_config()["safe_radius"])
	for room in rooms:
		var floors := _room_floor(layout, room)
		if floors.is_empty() or floors.any(func(f: Vector2i) -> bool: return blocked.has(f)):
			continue
		var options: Array[String] = []
		var weights: Array[int] = []
		for kind: String in cfg["kinds"]:
			var k: Dictionary = cfg["kinds"][kind]
			if not tier_id in k["tiers"] or dlvl < int(k.get("min_dlvl", 1)) or floors.size() < int(k.get("min_tiles", 9)):
				continue
			if k.get("one_per_level", false) and used.has(kind):
				continue
			options.append(kind)
			weights.append(int(k.get("weight", 1)))
		if options.is_empty():
			continue
		var total := 0
		for w in weights:
			total += w
		var pick := rng.range_int(0, total - 1)
		var kind := options[-1]
		for i in options.size():
			pick -= weights[i]
			if pick < 0:
				kind = options[i]
				break
		used[kind] = true
		var t: Dictionary = cfg["kinds"][kind].duplicate()
		t.merge(t.get("by_tier", {}).get(tier_id, {}), true)
		# cold: one in cold.one_in of these rooms takes cold's fields (the burnt-out pyre, no
		# light). Its own rng stream, so the level's other rolls stay where they were.
		if t.has("cold") and rng.derive("cold:%s" % room).range_int(0, int(t["cold"]["one_in"]) - 1) == 0:
			t.merge(t["cold"], true)
		var center := Lairs._middle(layout, room, floors)
		var theme := { "kind": kind, "room": room, "center": center, "prefer": t.get("prefer", ""),
			"chest": {}, "monolith": Vector2i(-1, -1), "treasure": [], "pit_item": {}, "guards": [] }
		var dressed := Lairs.dress(layout, room, floors, center, t, rng, blocked, [3, 0.7])
		var taken: Dictionary = dressed["taken"]
		theme.merge(dressed)
		var cp := center + Vector2i(-1, -1)
		var cp_ok := layout.get_tile(cp) == LevelLayout.Tile.FLOOR and not taken.has(cp) and not blocked.has(cp) 			and room.has_point(cp) and not _next_to_door(layout, cp)
		if t.has("chest") and cp_ok:
			theme["chest"] = { "tile": cp, "kind": t["chest"], "seed": rng.range_int(0, 1 << 30) }
			taken[cp] = true
		if t.get("monolith", false) and cp_ok:
			theme["monolith"] = cp
			taken[cp] = true
		if t.get("light") != null:
			theme["lights"].append([center, int(t.get("light_radius", cfg["light_radius"])), 1.0, Color(t["light"]),
				float(t.get("light_tint", cfg["light_tint"]))])
		if t.get("pit_item", false):
			theme["pit_item"] = { "tile": center, "seed": rng.range_int(0, 1 << 30) }
		if t.get("treasure", false):
			var one_in := int(cfg["treasure_one_in"].get(tier_id, 7))
			for f in floors:
				if not taken.has(f) and f != center and rng.range_int(0, one_in - 1) == 0:
					theme["treasure"].append({ "tile": f, "item": rng.range_int(0, int(cfg["treasure_item_one_in"]) - 1) == 0,
						"seed": rng.range_int(0, 1 << 30) })
		# D1 PlaceThemeMonsts, capped (art director review 2026-12-04: D1's 1 in 3
		# on the Antechamber buried the dressing under ~30 monsters). None next
		# to the centerpiece, so the room's composition reads.
		var g := int(t.get("guard_one_in", cfg["guard_one_in"].get(tier_id, 5)))
		for f in floors:
			if not taken.has(f) and maxi(absi(f.x - center.x), absi(f.y - center.y)) > 1 and not _near_stairs(f, layout, safe) and rng.range_int(0, g - 1) == 0:
				theme["guards"].append(f)
		var cap := int(t.get("max_guards", cfg["max_guards"]))
		while cap >= 0 and theme["guards"].size() > cap:
			theme["guards"].remove_at(rng.range_int(0, theme["guards"].size() - 1))
		theme.erase("taken")
		result.append(theme)
	return result


static func _room_floor(layout: LevelLayout, room: Rect2i) -> Array[Vector2i]:
	var floors: Array[Vector2i] = []
	for y in range(room.position.y, room.end.y):
		for x in range(room.position.x, room.end.x):
			if layout.get_tile(Vector2i(x, y)) == LevelLayout.Tile.FLOOR:
				floors.append(Vector2i(x, y))
	return floors


## Where the shelf can stand (D1 TFit_Shrine): against a back wall, open floor
## in front, room for a lamp on each side. [[shelf, lamp, lamp], ...]
static func _shelf_spots(layout: LevelLayout, room: Rect2i, taken: Dictionary) -> Array[Array]:
	var spots: Array[Array] = []
	var open := func(p: Vector2i) -> bool:
		return layout.get_tile(p) == LevelLayout.Tile.FLOOR and not taken.has(p) and not _next_to_door(layout, p)
	for tile in _room_floor(layout, room):
		for side: Vector2i in [Vector2i(0, -1), Vector2i(-1, 0)]:
			var along := Vector2i(side.y, side.x).abs()
			if layout.get_tile(tile + side) == LevelLayout.Tile.WALL and open.call(tile) and open.call(tile - side) 					and open.call(tile + along) and open.call(tile - along) 					and open.call(tile + along - side) and open.call(tile - along - side):
				spots.append([tile, tile - along, tile + along])
	return spots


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


## Fixed tier lamps (levels.json "level_lamps"): [{ tile, lit }]. A lamp stands
## on room floor with a straight back wall behind it (north-west), open floor
## everywhere else around it, apart from `taken` and from the other lamps.
static func plan_level_lamps(layout: LevelLayout, tier_id: String, rng: GameRng, taken: Dictionary) -> Array[Dictionary]:
	var cfg: Dictionary = GameData.table("levels")["level_lamps"]
	var result: Array[Dictionary] = []
	if not cfg["tiers"].has(tier_id):
		return result
	var spots: Array[Vector2i] = []
	var backs := {}
	var seen := {}
	for room in layout.rooms:
		for f in _room_floor(layout, room):
			if seen.has(f):
				continue
			seen[f] = true
			if taken.has(f) or _next_to_door(layout, f):
				continue
			for back: Vector2i in [Vector2i(0, -1), Vector2i(-1, 0)]:
				if _lamp_fits(layout, f, back, taken):
					spots.append(f)
					backs[f] = back
					break
	var span: Array = cfg["count"]
	var want := rng.range_int(int(span[0]), int(span[1]))
	var spacing := int(cfg["spacing"])
	var placed: Array[Vector2i] = []
	while not spots.is_empty() and placed.size() < want:
		var tile: Vector2i = spots.pop_at(rng.range_int(0, spots.size() - 1))
		if placed.any(func(p: Vector2i) -> bool: return maxi(absi(p.x - tile.x), absi(p.y - tile.y)) < spacing):
			continue
		placed.append(tile)
		result.append({ "tile": tile, "lit": rng.range_int(0, 99) >= int(cfg["dead_percent"]), "back": backs[tile] })
	return result


## Wall behind (`back`) and along both sides of it; open, untaken floor on
## the other five tiles round it, so a solid lamp never narrows a way through.
static func _lamp_fits(layout: LevelLayout, tile: Vector2i, back: Vector2i, taken: Dictionary) -> bool:
	var side := Vector2i(back.y, back.x)
	for w in [tile + back, tile + back + side, tile + back - side]:
		if layout.get_tile(w) != LevelLayout.Tile.WALL:
			return false
	for t in [tile + side, tile - side, tile - back, tile - back + side, tile - back - side]:
		if layout.get_tile(t) != LevelLayout.Tile.FLOOR or taken.has(t):
			return false
	return true


static func _next_to_door(layout: LevelLayout, tile: Vector2i) -> bool:
	for d in Iso.DIRECTIONS:
		var v := layout.get_tile(tile + d)
		if v == LevelLayout.Tile.DOOR or v == LevelLayout.Tile.ARCH:
			return true
	return false
