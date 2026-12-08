class_name Lairs
extends RefCounted
## Where each named monster lives (data/lairs.json): a room of its own,
## dressed for its family (props, a ring or a centerpiece, floor decals and a
## light in its colour) so a unique reads as being at home, not in any room.
## Returns plain data; the room turns it into nodes.


static func _config() -> Dictionary:
	return GameData.table("lairs")


## Every dressing prop stands in the way (playtest 2026-12-07: "I can walk right
## through any prop") except flat floor clutter you'd step over (lairs.json "flat").
static func is_flat(prop: String) -> bool:
	return _config().get("flat", []).has(prop)


## A unique's theme: its family's, with that tier's and its own changes on top.
static func theme(unique_id: String, tier_id: String) -> Dictionary:
	var cfg := _config()
	var family := str(GameData.monster(GameData.monster(unique_id)["base"])["family"])
	if not cfg["families"].has(family):
		return {}
	var t: Dictionary = cfg["families"][family].duplicate()
	t.merge(t.get("by_tier", {}).get(tier_id, {}), true)
	# Art research L5: a lair is lit in its tier's accent, not its family's
	# hue; a unique's own light (the burning ones) still wins. Decals capped.
	if t.get("light") != null and cfg.get("tier_light", {}).has(tier_id):
		t["light"] = cfg["tier_light"][tier_id]
	t["decal_percent"] = mini(int(t.get("decal_percent", 40)), int(cfg.get("max_decal_percent", 100)))
	t.merge(cfg["uniques"].get(unique_id, {}), true)
	return t


## One lair per unique in `uniques`, each in its own room. Returns
## [{ id, room, center, props: [{ tile, prop, solid }], decals: { tile: "folder:name" },
## lights: [[tile, radius, strength, color]] }]. A unique with no room left gets none.
static func plan(layout: LevelLayout, tier_id: String, generator: String, uniques: Array[String],
		rng: GameRng, blocked: Dictionary) -> Array[Dictionary]:
	var cfg := _config()
	var result: Array[Dictionary] = []
	var used := {}
	for id in uniques:
		var t := theme(id, tier_id)
		if t.is_empty():
			continue
		var room := _pick_room(layout, generator, rng, blocked, used)
		if room == Rect2i():
			continue
		var floors := Population._room_floor(layout, room)
		for f in floors:
			used[f] = true
		var center := _middle(layout, room, floors)
		var lair := { "id": id, "room": room, "center": center }
		lair.merge(dress(layout, room, floors, center, t, rng, blocked,
			[int(cfg["flank_light_radius"]), float(cfg["flank_light_strength"])]))
		if t.get("light") != null:
			lair["lights"].append([center, int(cfg["light_radius"]), float(cfg["light_strength"]), Color(t["light"])])
		result.append(lair)
	return result


## Dresses one room around `center` from a theme (a lair's or a themed
## room's): centerpiece one tile behind with a flank each side, a ring of
## props, scatter about the room, wall props against the back walls, floor
## decals. Returns { props: [{ tile, prop, solid }], decals: { tile: "folder:name" },
## lights: [[tile, radius, strength, color]] } (flank lights only; the caller
## adds its own). `flank_light` is [radius, strength].
static func dress(layout: LevelLayout, room: Rect2i, floors: Array[Vector2i], center: Vector2i, t: Dictionary,
		rng: GameRng, blocked: Dictionary, flank_light: Array) -> Dictionary:
	var out := { "props": [], "decals": {}, "lights": [] }
	var taken := { center: true }
	var add := func(tile: Vector2i, prop: String, solid: bool) -> bool:
		if layout.get_tile(tile) != LevelLayout.Tile.FLOOR or taken.has(tile) or blocked.has(tile)  or not room.has_point(tile) or Population._next_to_door(layout, tile):
			return false
		taken[tile] = true
		out["props"].append({ "tile": tile, "prop": prop, "solid": solid })
		return true
	var lit: bool = t.get("flank_light", false)
	if t.get("centerpiece", "") != "":
		var cp := center + Vector2i(-1, -1)
		if add.call(cp, t["centerpiece"], not is_flat(t["centerpiece"])) and t.get("flank", "") != "":
			for side: Vector2i in [Vector2i(1, -1), Vector2i(-1, 1)]:
				if add.call(cp + side, t["flank"], not is_flat(t["flank"])) and lit and t.get("light") != null:
					out["lights"].append([cp + side, int(flank_light[0]), float(flank_light[1]), Color(t["light"])])
	if t.has("ring"):
		var ring: Dictionary = t["ring"]
		var r := float(ring["radius"])
		# jitter: one seat left empty and the rest nudged, so it reads abandoned, not arranged.
		var skip := rng.range_int(0, int(ring["count"]) - 1) if ring.get("jitter", false) else -1
		for k in int(ring["count"]):
			if k == skip:
				continue
			var a := TAU * k / float(ring["count"]) + PI / 4.0
			if ring.get("jitter", false):
				a += rng.range_float(-0.3, 0.3)
			# props: alternate round the ring (else the one prop).
			var ring_prop: String = ring["props"][k % ring["props"].size()] if ring.has("props") else ring["prop"]
			add.call(center + Vector2i(roundi(cos(a) * r), roundi(sin(a) * r)), ring_prop, not is_flat(ring_prop))
	var scatter: Array = t.get("scatter", [])
	if not scatter.is_empty():
		var span: Array = t.get("scatter_count", [3, 5])
		var want := rng.range_int(int(span[0]), int(span[1]))
		var placed := 0
		for attempt in want * 20:
			if placed >= want:
				break
			var tile: Vector2i = floors[rng.range_int(0, floors.size() - 1)]
			if maxi(absi(tile.x - center.x), absi(tile.y - center.y)) <= 1:
				continue
			var prop: String = scatter[rng.range_int(0, scatter.size() - 1)]
			var solid := not is_flat(prop)
			if solid and not _clear_around(layout, tile, taken):
				continue
			if add.call(tile, prop, solid):
				placed += 1
	var decals: Array = t.get("decals", [])
	if not decals.is_empty():
		# Densest at the middle, thinning to the walls (half to one and a half
		# times decal_percent), so stains gather where things happened.
		var percent := float(t.get("decal_percent", 40))
		var far := 1.0
		for f in floors:
			far = maxf(far, Vector2(f - center).length())
		for f in floors:
			if rng.range_int(0, 99) < percent * (1.5 - Vector2(f - center).length() / far):
				out["decals"][f] = decals[rng.range_int(0, decals.size() - 1)]
	if t.has("wall_props"):
		# Along the back walls: a row of the dead, racks. Art faces the north-west wall; on
		# the north-east wall a prop takes its mirror (wall_props.mirror_suffix), as level lamps do.
		var wp: Dictionary = t["wall_props"]
		var mirror: String = wp.get("mirror_suffix", "")
		var spots: Array[Vector2i] = []
		for f in floors:
			if layout.get_tile(f + Vector2i(0, -1)) == LevelLayout.Tile.WALL or layout.get_tile(f + Vector2i(-1, 0)) == LevelLayout.Tile.WALL:
				spots.append(f)
		var span: Array = wp.get("count", [3, 5])
		var want := rng.range_int(int(span[0]), int(span[1]))
		var props: Array = wp["props"]
		while want > 0 and not spots.is_empty():
			var tile: Vector2i = spots.pop_at(rng.range_int(0, spots.size() - 1))
			var prop: String = props[rng.range_int(0, props.size() - 1)]
			if layout.get_tile(tile + Vector2i(-1, 0)) != LevelLayout.Tile.WALL:
				prop += mirror
			if add.call(tile, prop, not is_flat(prop)):
				want -= 1
	out["taken"] = taken
	return out


## A random room among the larger half of those big enough, with no stairs,
## set piece or other lair in it. The Flesh's middle chamber is the Avatar's.
static func _pick_room(layout: LevelLayout, generator: String, rng: GameRng, blocked: Dictionary, used: Dictionary) -> Rect2i:
	var options: Array[Array] = []
	for i in layout.rooms.size():
		if generator == "flesh" and i == 0:
			continue
		var room := layout.rooms[i]
		if room.grow(1).has_point(layout.stairs_up) or room.grow(1).has_point(layout.stairs_down):
			continue
		var floors := Population._room_floor(layout, room)
		if floors.size() < int(_config()["room_tiles_min"]):
			continue
		if floors.any(func(f: Vector2i) -> bool: return blocked.has(f) or used.has(f)):
			continue
		options.append([floors.size(), room])
	if options.is_empty():
		return Rect2i()
	options.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	var top := maxi(1, options.size() / 2)
	return options[rng.range_int(0, top - 1)][1]


## The floor tile nearest the room's middle.
static func _middle(layout: LevelLayout, room: Rect2i, floors: Array[Vector2i]) -> Vector2i:
	var mid := room.get_center()
	var best := floors[0]
	for f in floors:
		if (f - mid).length_squared() < (best - mid).length_squared():
			best = f
	return best


## A solid prop needs open floor all round, so it never closes a way through.
static func _clear_around(layout: LevelLayout, tile: Vector2i, taken: Dictionary) -> bool:
	for d in Iso.DIRECTIONS:
		if layout.get_tile(tile + d) != LevelLayout.Tile.FLOOR or taken.has(tile + d):
			return false
	return true
