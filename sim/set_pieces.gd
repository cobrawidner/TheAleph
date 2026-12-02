class_name SetPieces
extends RefCounted
## Where each quest's set piece sits on a generated level. D1 stamps
## hand-made maps; for now SUBSTRATA claims one of the generated rooms per
## quest (the GDD's authored set-piece maps come later) and decides what goes
## in it. Returns plain data; the room spawns it. Doors are cut into the
## layout here, before the room is built.
##
## A plan entry: { quest, room: Rect2i, monsters: [{ id, tile }], items: [{ base, tile }],
## relics: [{ id, tile }], cores: [{ pattern, tile }], terminals: [{ log, tile }],
## scatter: [{ base, tile }] (items lying elsewhere on the level), decor: [{ kind, tile }],
## tint: bool, lock: { line, key_quest } (its doors start sealed), open: bool (a log
## or other small piece that doesn't keep random monsters out of its room).
## Monster id "@husk", "@scuttler", "@drone", "@cryo" or "@level" means "a type
## of that family living on this level", filled in by the room.
## Ids that aren't quests: "sigma" (SIGMA's lair, every game on level 6),
## "choirmaster" (level 11), "gold_seal" (the Last Marine's serum, level 15) and
## "log:<id>" (a terminal from logs.json).


static func plan(layout: LevelLayout, quests: Array[String], rng: GameRng) -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	var used: Array[Rect2i] = []
	for id in quests:
		var spec := _spec(id)
		if spec.is_empty():
			continue
		var room := _pick_room(layout, spec["want"], used, rng)
		if room == Rect2i():
			continue
		used.append(room)
		var entry := { "quest": id, "room": room, "monsters": [], "items": [], "decor": [], "tint": spec.get("tint", false),
			"relics": [], "cores": [], "terminals": [], "scatter": [], "open": spec.get("open", false) }
		if spec.get("doors", false) or spec.has("lock"):
			_door_entrances(layout, room)
		if spec.has("lock"):
			entry["lock"] = spec["lock"]
		var free := _inner_tiles(layout, room)
		var center := _closest(free, room.get_center())
		var taken := {}
		if spec.has("boss"):
			entry["monsters"].append({ "id": spec["boss"], "tile": center })
			taken[center] = true
		for i in int(spec.get("followers", 0)):
			var t := _random_free(free, taken, rng)
			if t != Vector2i(-1, -1):
				entry["monsters"].append({ "id": spec["follower"], "tile": t })
				taken[t] = true
		for guard: String in spec.get("guards", []):
			var t := _random_free(free, taken, rng)
			if t != Vector2i(-1, -1):
				entry["monsters"].append({ "id": guard, "tile": t })
				taken[t] = true
		if spec.has("item_center"):
			var spot := center if not taken.has(center) else _random_free(free, taken, rng)
			entry["items"].append({ "base": spec["item_center"], "tile": spot })
			taken[spot] = true
			# The dead lie in a ring around it, facing outward (The Fold).
			for i in int(spec.get("ring", 0)):
				var angle := TAU * i / float(spec["ring"])
				var t := spot + Vector2i(roundi(cos(angle) * 2.5), roundi(sin(angle) * 2.5))
				if t in free and not taken.has(t):
					entry["decor"].append({ "kind": "corpse", "tile": t })
					taken[t] = true
		if spec.has("terminal"):
			var spot := center if not taken.has(center) else _random_free(free, taken, rng)
			entry["terminals"].append({ "log": spec["terminal"], "tile": spot })
			taken[spot] = true
		for key in ["item", "relic", "core"]:
			if spec.has(key):
				# The prize lies in the corner farthest from the way in.
				var far := _farthest_from_entrance(layout, room, free, taken)
				match key:
					"item": entry["items"].append({ "base": spec["item"], "tile": far })
					"relic": entry["relics"].append({ "id": spec["relic"], "tile": far })
					"core": entry["cores"].append({ "pattern": spec["core"], "tile": far })
				taken[far] = true
		for i in int(spec.get("gold", 0)):
			var t := _random_free(free, taken, rng)
			if t != Vector2i(-1, -1):
				entry["items"].append({ "base": "gold", "tile": t })
				taken[t] = true
		if spec.has("scatter"):
			for i in int(spec["scatter"]["count"]):
				var t := _elsewhere(layout, room, used, rng)
				if t != Vector2i(-1, -1):
					entry["scatter"].append({ "base": spec["scatter"]["base"], "tile": t })
		for i in int(spec.get("kneeling", 0)):
			var t := _random_free(free, taken, rng)
			if t != Vector2i(-1, -1):
				entry["decor"].append({ "kind": "kneeling", "tile": t })
				taken[t] = true
		for i in int(spec.get("corpses", 0)):
			var t := _random_free(free, taken, rng)
			if t != Vector2i(-1, -1):
				entry["decor"].append({ "kind": "corpse", "tile": t })
				taken[t] = true
		result.append(entry)
	return result


## What each quest needs. want: "small", "large" or "medium" room.
static func _spec(id: String) -> Dictionary:
	if id.begins_with("log:"):
		return { "want": "medium", "terminal": id.substr(4), "open": true }
	match id:
		"sigma":
			# Warden-Unit SIGMA holds the biggest lab with a few drones (always, as D1's Warlord).
			return { "want": "large", "boss": "sigma", "followers": 3, "follower": "@drone" }
		"sigmas_vault":
			# D1's Chamber of Bone: a sealed vault, guarded, with a pattern inside.
			return { "want": "small", "lock": { "line": "vault_locked", "key_quest": "" }, "followers": 3, "follower": "@drone", "core": "void_bolt" }
		"the_fold":
			# The research team dead in a circle around the Zahir, facing outward.
			return { "want": "medium", "doors": true, "item_center": "zahir", "ring": 8 }
		"core_sample":
			# D1's Magic Rock: the crystal on its stand, a few of the level's monsters about.
			return { "want": "small", "item": "pure_crystal", "followers": 3, "follower": "@level" }
		"dunns_squad":
			# D1's Valor: a sealed room opened by three things found around the level.
			return { "want": "small", "lock": { "line": "recorders_locked", "key_quest": "dunns_squad" }, "relic": "dunns_plate",
				"corpses": 1, "scatter": { "base": "squad_recorder", "count": 3 } }
		"blind_wing":
			# D1's Halls of the Blind: a dark wing of invisible things, the prize at the end.
			return { "want": "large", "followers": 7, "follower": "@cryo", "relic": "night_lens" }
		"mad_archivist":
			# D1's Zhar: alone in his library.
			return { "want": "medium", "doors": true, "boss": "mad_archivist" }
		"last_marine":
			# D1's Lachdanan: a dying guard who can't die.
			return { "want": "small", "boss": "last_marine" }
		"choirmaster":
			# The Choirmaster on his throne with his guard (every game, as D1's Warlord).
			return { "want": "large", "boss": "choirmaster", "followers": 6, "follower": "@acolyte" }
		"choirmasters_hall":
			# D1's Warlord of Blood quest: the hall full of the kneeling, the reward in it.
			return { "want": "large", "doors": true, "boss": "choirmaster", "followers": 12, "follower": "@acolyte",
				"relic": "hymnal_edge", "gold": 3 }
		"cranes_request":
			# D1's Black Mushroom: a patch of the living fungus, glowing.
			return { "want": "small", "tint": true, "item": "fungal_sample", "followers": 3, "follower": "@level" }
		"forge_coil":
			# D1's Anvil of Fury: the coil where the survey team left it, guarded.
			return { "want": "medium", "item": "power_coil", "followers": 5, "follower": "@level" }
		"vargas_ritual":
			# D1's Lazarus: Varga in her ritual chamber with her two Spawn, the Choir kneeling.
			return { "want": "large", "boss": "varga", "guards": ["sister_open_eye", "sister_shut_eye"],
				"followers": 4, "follower": "@level", "kneeling": 8 }
		"sleepers_avatar":
			# D1's Diablo: the middle chamber, sealed until the three nerve clusters are torn out.
			return { "want": "middle", "lock": { "line": "avatar_sealed", "key_quest": "sleepers_avatar" }, "boss": "avatar",
				"followers": 4, "follower": "@level" }
		"gold_seal":
			# D1's Golden Elixir: lying where the medical stores came down.
			return { "want": "small", "item": "gold_seal", "open": true }
		"quartermaster":
			# D1's Butcher: a closed room full of the dead, the Butcher in the middle.
			return { "want": "small", "doors": true, "boss": "quartermaster", "corpses": 8 }
		"foreman":
			# D1's Skeleton King: a big hall with his guard.
			return { "want": "large", "boss": "foreman", "followers": 6, "follower": "@husk" }
		"feed_line":
			# D1's Poisoned Water: a fouled area full of monsters; clear it all.
			return { "want": "medium", "tint": true, "followers": 7, "follower": "@level" }
		"canteen_sign":
			# D1's Ogden's Sign: Snotspill's gang guarding the banner.
			return { "want": "medium", "boss": "scuttler_chief", "followers": 5, "follower": "@scuttler", "item": "canteen_sign" }
		"weak_one":
			return { "want": "small", "doors": true, "boss": "weak_one" }
	return {}


## A room without stairs in or near it, by size wanted; ties broken at random.
static func _pick_room(layout: LevelLayout, want: String, used: Array[Rect2i], rng: GameRng) -> Rect2i:
	if want == "middle":
		# The Dreaming Flesh's middle chamber (FleshGen puts it first).
		return layout.rooms[0] if not layout.rooms.is_empty() and not layout.rooms[0] in used else Rect2i()
	var options: Array[Rect2i] = []
	for room in layout.rooms:
		if room in used or room.grow(2).has_point(layout.stairs_up) or room.grow(2).has_point(layout.stairs_down):
			continue
		if mini(room.size.x, room.size.y) < 6:
			continue
		options.append(room)
	if options.is_empty():
		return Rect2i()
	# Seeded order (Array.shuffle would use the global RNG and break replays).
	var keyed: Array = []
	for room in options:
		keyed.append([room, rng.range_int(0, 1 << 20)])
	keyed.sort_custom(func(a: Array, b: Array) -> bool: return a[1] < b[1])
	options.clear()
	for k in keyed:
		options.append(k[0])
	var area := func(r: Rect2i) -> int: return r.size.x * r.size.y
	match want:
		"small":
			options.sort_custom(func(a: Rect2i, b: Rect2i) -> bool: return area.call(a) < area.call(b))
		"large":
			options.sort_custom(func(a: Rect2i, b: Rect2i) -> bool: return area.call(a) > area.call(b))
		"medium":
			options.sort_custom(func(a: Rect2i, b: Rect2i) -> bool: return absi(area.call(a) - 120) < absi(area.call(b) - 120))
	return options[0]


## Floor tiles inside the room, a tile in from its edge, not pillars.
static func _inner_tiles(layout: LevelLayout, room: Rect2i) -> Array[Vector2i]:
	var result: Array[Vector2i] = []
	for y in range(room.position.y + 1, room.end.y - 1):
		for x in range(room.position.x + 1, room.end.x - 1):
			if layout.get_tile(Vector2i(x, y)) == LevelLayout.Tile.FLOOR:
				result.append(Vector2i(x, y))
	return result


## A free floor tile in some other room, away from the set piece rooms.
static func _elsewhere(layout: LevelLayout, room: Rect2i, used: Array[Rect2i], rng: GameRng) -> Vector2i:
	for attempt in 200:
		var other: Rect2i = layout.rooms[rng.range_int(0, layout.rooms.size() - 1)]
		if other == room or other in used:
			continue
		var inner := _inner_tiles(layout, other)
		if not inner.is_empty():
			return inner[rng.range_int(0, inner.size() - 1)]
	return Vector2i(-1, -1)


static func _closest(tiles: Array[Vector2i], to: Vector2i) -> Vector2i:
	var best := tiles[0]
	for t in tiles:
		if (t - to).length_squared() < (best - to).length_squared():
			best = t
	return best


static func _random_free(tiles: Array[Vector2i], taken: Dictionary, rng: GameRng) -> Vector2i:
	for attempt in 100:
		var t: Vector2i = tiles[rng.range_int(0, tiles.size() - 1)]
		if not taken.has(t):
			return t
	return Vector2i(-1, -1)


## Walkable tiles just outside the room: where corridors come in.
static func entrances(layout: LevelLayout, room: Rect2i) -> Array[Vector2i]:
	var result: Array[Vector2i] = []
	var ring := room.grow(1)
	for y in range(ring.position.y, ring.end.y):
		for x in range(ring.position.x, ring.end.x):
			var t := Vector2i(x, y)
			if room.has_point(t):
				continue
			var corner := (x == ring.position.x or x == ring.end.x - 1) and (y == ring.position.y or y == ring.end.y - 1)
			if not corner and layout.is_walkable(t):
				result.append(t)
	return result


## Narrows every corridor into the room to a one-tile door, as D1's set
## pieces have, so closing it shuts the room (tier-1 monsters can't open doors).
static func _door_entrances(layout: LevelLayout, room: Rect2i) -> void:
	var tiles := entrances(layout, room)
	var done := {}
	for t in tiles:
		if done.has(t):
			continue
		# Gather the run of entrance tiles this one belongs to.
		var run: Array[Vector2i] = [t]
		var i := 0
		while i < run.size():
			for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				var n: Vector2i = run[i] + d
				if n in tiles and not n in run:
					run.append(n)
			i += 1
		for r in run:
			done[r] = true
		if run.any(func(r: Vector2i) -> bool: return layout.get_tile(r) == LevelLayout.Tile.DOOR):
			continue
		run.sort()
		layout.set_tile(run[0], LevelLayout.Tile.DOOR)
		for k in range(1, run.size()):
			layout.set_tile(run[k], LevelLayout.Tile.WALL)


static func _farthest_from_entrance(layout: LevelLayout, room: Rect2i, free: Array[Vector2i], taken: Dictionary) -> Vector2i:
	var ins := entrances(layout, room)
	var way_in := ins[0] if not ins.is_empty() else room.position
	var best := Vector2i(-1, -1)
	for t in free:
		if taken.has(t):
			continue
		if best == Vector2i(-1, -1) or (t - way_in).length_squared() > (best - way_in).length_squared():
			best = t
	return best
