class_name Room
extends Node2D
## One level built from a LevelLayout: walls, doors, stairs, containers,
## monsters, items on the floor, pathfinding, occupancy and D1-style per-tile
## lighting (no Light2D nodes). The town is a Room too, built from a hand-made
## map with ambient light. A level keeps its state while the player is
## elsewhere and can save what changed.

const SHADE_STEPS := 15.0

signal message(text: String)
signal talk(npc: Townsperson)
## The bunk locker was used (town only).
signal open_stash
## A found log was read for the first time (the quest director sets its story flag).
signal log_read(terminal: Terminal)
## Any monster died here (the quest director watches for Crane's gland).
signal monster_died(monster: Monster)

var dlvl := 1
var size: Vector2i
var layout: LevelLayout
var player: Player
var entities: Node2D
var monster_types: Array[String] = []
var stairs_up: Stairs
var stairs_down: Stairs
var loot_rng: GameRng
## Traps' rolls: their damage, to-hit and Disarm (D1 draws these as it goes).
var trap_rng := GameRng.new(1)
var is_town := false
## Named arrival tiles in hand-made maps ("lift", "portal").
var arrival_points: Dictionary = {}
var portal: Portal
## Light every tile gets regardless of the lamp (the town's dome lights).
var ambient := 0.0
## How many monsters populate() placed; later ones were spawned in play.
var planned_monsters := 0
## The game's quest log, for the monolith codex (null in tests).
var codex: QuestLog
## The dungeon tier this level belongs to (1 = the Workings).
var tier_number := 1
## Ticks left of a Black pool's Dark Sight.
var dark_sight_ticks := 0
## Quest set pieces placed here: quest id -> { room: Rect2i, monsters: Array[Monster] }.
var set_pieces: Dictionary = {}
## Asked when the player tries a sealed door: func(door, player) -> bool, true
## if the player had what opens it (set by the quest director).
var key_handler: Callable
## Kessler's Reach's transit lift (a shortcut to level 5 once reached).
var transit: Stairs
## Silent while being built or restored; main turns sound on once the level is shown.
var quiet := true
var _tint: Dictionary = {}  # Vector2i -> Color (the fouled reclamation works)
var _plate_tint: Dictionary = {}  # the room-floor stop-gap tint, kept when a set piece runs clean
var _next_spawn_index := 0
## Wall launchers by the tile of the door or chest they're wired to.
var _wall_traps: Dictionary = {}
## Triggers whose trap has been sprung or disarmed (saved: the seed re-traps them).
var _sprung: Dictionary = {}

var floor_color := Color(0.36, 0.29, 0.22)
var lamp_tint := Color(1.0, 0.86, 0.66)
var _wall_colors: PackedColorArray

var _walls: Dictionary = {}      # Vector2i -> WallBlock
var _fixtures: Dictionary = {}   # Vector2i -> Fixture
var _occupants: Dictionary = {}  # Vector2i -> Actor
var _ground: Dictionary = {}     # Vector2i -> GroundItem
var _shade: Dictionary = {}      # Vector2i -> 0..1, lit tiles only
## D1 BFLAG_EXPLORED: 1 for every tile the lamp has ever shown (the automap draws these).
var explored := PackedByteArray()
var fluid_color := Color(0.25, 0.8, 0.6)
## The Threshold (level 12): every light dims for a few seconds.
var dim_ticks := 0
var _light_center := Vector2i(-9999, -9999)
var _light_radius := 10
## The hero's light curve (combat.json player_light_falloff, or the tier's own).
var _falloff := float(GameData.combat().get("player_light_falloff", 1.0))
var _astar := AStarGrid2D.new()


func build(new_layout: LevelLayout, tier: Dictionary, new_dlvl: int, rng: GameRng) -> void:
	_build_grid(new_layout, tier, new_dlvl, rng)
	stairs_up = Stairs.new()
	stairs_up.kind = Stairs.Kind.UP
	stairs_up.label = "Lift to the colony" if dlvl == 1 else "Stairs up to level %d" % (dlvl - 1)
	add_fixture(stairs_up, layout.stairs_up)
	if layout.stairs_up_wall != Vector2i.ZERO:
		# 2 x 2 against the back wall; up-left walls take the art mirrored.
		_big_stairs(stairs_up, Vector2i(2, 2), "stairs_up", layout.stairs_up_wall == Vector2i(-1, 0))
	# The last level has no way down (D1's level 16).
	if layout.stairs_down != FleshGen.NO_TILE:
		stairs_down = Stairs.new()
		# Stairs down are sealed where the next level isn't built yet.
		var sealed := GameData.tier_id(dlvl + 1) == ""
		stairs_down.kind = Stairs.Kind.SEALED if sealed else Stairs.Kind.DOWN
		stairs_down.label = str(tier.get("sealed_label", "Sealed")) if sealed else "Stairs down to level %d" % (dlvl + 1)
		add_fixture(stairs_down, layout.stairs_down)
		if layout.stairs_down_size != Vector2i.ONE and not sealed:
			_big_stairs(stairs_down, layout.stairs_down_size, "stairs_down", layout.stairs_down_flip)
	for spec in layout.decor:
		if not _fixtures.has(spec["tile"]):
			match spec["kind"]:
				"face":
					var face := WallFace.new()
					add_fixture(face, spec["tile"])
					face.on_wall = _press_face_into_wall(spec["tile"])
				"nerve": add_fixture(NerveCluster.new(), spec["tile"])
				_:
					var decor := Decor.new()
					decor.kind = spec["kind"]
					add_fixture(decor, spec["tile"])


## Builds Kessler's Reach from data/town.json: # wall, . floor, ~ void,
## L the lift down, P and R arrival spots, letters for townsfolk.
func build_town(town: Dictionary, rng: GameRng) -> void:
	var rows: Array = town["map"]
	var town_layout := LevelLayout.new(Vector2i(rows[0].length(), rows.size()))
	var marks := {}
	var props: Dictionary = town.get("props", {})
	var prop_tiles: Array[Array] = []
	for y in rows.size():
		for x in rows[y].length():
			var c: String = rows[y][x]
			var t := Vector2i(x, y)
			match c:
				"~": town_layout.set_tile(t, LevelLayout.Tile.VOID)
				"#": town_layout.set_tile(t, LevelLayout.Tile.WALL)
				_:
					town_layout.set_tile(t, LevelLayout.Tile.FLOOR)
					if props.has(c):
						prop_tiles.append([props[c], t])
					elif c == "=":
						prop_tiles.append(["", t])
					elif c != ".":
						marks[c] = t
	is_town = true
	ambient = float(town["ambient"])
	_build_grid(town_layout, town, 0, rng)
	stairs_down = Stairs.new()
	stairs_down.kind = Stairs.Kind.DOWN
	stairs_down.label = "Lift down to the Workings"
	add_fixture(stairs_down, marks["L"])
	arrival_points["lift"] = marks["P"]
	if marks.has("T"):
		transit = Stairs.new()
		transit.kind = Stairs.Kind.DOWN
		transit.target_dlvl = int(town["transit"]["dlvls"][0])
		transit.label = "Transit lift"
		add_fixture(transit, marks["T"])
	arrival_points["portal"] = marks["R"]
	if marks.has("K"):
		add_fixture(Locker.new(), marks["K"])
	for letter: String in town["npcs"]:
		var npc := Townsperson.new()
		npc.data = town["npcs"][letter]
		add_fixture(npc, marks[letter])
	# Footprint fillers first, so a big prop on its front corner replaces its filler.
	prop_tiles.sort_custom(func(a: Array, b: Array) -> bool: return str(a[0]) == "" and str(b[0]) != "")
	for entry in prop_tiles:
		var prop := TownProp.new()
		var spec: Variant = entry[0]
		var at: Vector2i = entry[1]
		if spec is Dictionary:
			prop.id = str(spec["id"])
			prop.footprint = Vector2i(int(spec["footprint"][0]), int(spec["footprint"][1]))
			# The letter is on the footprint's first tile; the prop stands on its front corner.
			at += prop.footprint - Vector2i.ONE
			if fixture_at(at) is TownProp:
				fixture_at(at).queue_free()
		else:
			prop.id = str(spec)
		add_fixture(prop, at)
		if prop.footprint != Vector2i.ONE:
			TownProp.slice(self, at, prop.footprint, "world/town/props", prop.id, prop.centre_offset())
	# The lifts' frames: the headframe is 3 x 3, the transit cage 2 x 2.
	TownProp.slice(self, stairs_down.tile, Vector2i(3, 3), "world/town/props", "shaft_head", Iso.to_world(Vector2i(-1, -1)))
	if transit != null:
		TownProp.slice(self, transit.tile, Vector2i(2, 2), "world/town/props", "transit_lift", Vector2.ZERO)


func _build_grid(new_layout: LevelLayout, tier: Dictionary, new_dlvl: int, rng: GameRng) -> void:
	layout = new_layout
	dlvl = new_dlvl
	size = layout.size
	tier_number = int(tier.get("tier", 1))
	loot_rng = rng.derive("loot")
	trap_rng = rng.derive("trap_rolls")
	floor_color = Color(tier["floor_color"])
	fluid_color = Color(tier.get("fluid_color", "#40d0a0"))
	lamp_tint = Color(tier["lamp_tint"])
	_wall_colors = PackedColorArray([Color(tier["wall_top"]), Color(tier["wall_left"]), Color(tier["wall_right"])])
	_light_radius = int(GameData.combat()["player_light_radius"])
	_falloff = float(tier.get("player_light_falloff", GameData.combat().get("player_light_falloff", 1.0)))
	process_physics_priority = 1  # after the missiles move, so their lights keep up
	entities = Node2D.new()
	entities.y_sort_enabled = true
	add_child(entities)
	_astar.region = Rect2i(Vector2i.ZERO, size)
	_astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	_astar.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	_astar.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	_astar.update()
	_prepare_art(tier)
	for y in size.y:
		for x in size.x:
			var tile := Vector2i(x, y)
			match layout.get_tile(tile):
				LevelLayout.Tile.WALL:
					var wall := WallBlock.new()
					wall.colors = _wall_colors
					var v := _art_hash(tile, 3)
					wall.tex = _pick(_wall_tex, v)
					wall.tex_low = _pick(_wall_low_tex, v)
					wall.position = Iso.to_world(tile)
					wall.visible = false
					entities.add_child(wall)
					_walls[tile] = wall
				LevelLayout.Tile.DOOR:
					var door := Door.new()
					door.color = _wall_colors[0].darkened(0.1)
					var walls_x := layout.get_tile(tile + Vector2i(1, 0)) == LevelLayout.Tile.WALL
					door.wall_axis = Vector2i(1, 0) if walls_x else Vector2i(0, 1)
					add_fixture(door, tile)
				LevelLayout.Tile.ARCH:
					var arch := Arch.new()
					arch.color = _wall_colors[0].darkened(0.1)
					var arch_x := layout.get_tile(tile + Vector2i(1, 0)) == LevelLayout.Tile.WALL
					arch.wall_axis = Vector2i(1, 0) if arch_x else Vector2i(0, 1)
					add_fixture(arch, tile)
			# A door's tile is walkable in the layout but blocks while closed;
			# add_fixture already set it from the door, so don't overwrite that.
			if not _fixtures.has(tile):
				_astar.set_point_solid(tile, not layout.is_walkable(tile))


## Fills the level with D1-style monsters, containers, monoliths and pools,
## then the quest set pieces planned for it (SetPieces.plan). Nothing random
## starts inside a set piece's room.
func populate(rng: GameRng, pieces: Array[Dictionary] = []) -> void:
	var blocked := {}
	for stairs in [stairs_up, stairs_down]:
		if stairs == null:
			continue
		blocked[stairs.tile] = true
		blocked[arrival_tile(stairs)] = true
	for piece in pieces:
		if piece.get("open", false):
			continue
		var area: Rect2i = piece["room"].grow(1)
		for y in range(area.position.y, area.end.y):
			for x in range(area.position.x, area.end.x):
				blocked[Vector2i(x, y)] = true
	monster_types = Population.choose_monster_types(dlvl, rng.derive("types"))
	# Lairs first: each named monster's room is dressed for it and kept clear
	# of archives and containers (`reserved`); other monsters may still wander in.
	var reserved := blocked.duplicate()
	_lair_spots.clear()
	for lair in Lairs.plan(layout, GameData.tier_id(dlvl), str(GameData.tier(dlvl)["generator"]), _uniques_here(),
			rng.derive("lairs"), blocked):
		_build_lair(lair)
		for t in Population._room_floor(layout, lair["room"]):
			reserved[t] = true
		for p: Dictionary in lair["props"]:
			blocked[p["tile"]] = true
	var guard_tiles: Array[Vector2i] = []
	var other_rooms: Array[Rect2i] = []
	for archive in Population.plan_archives(layout, GameData.tier_id(dlvl), rng.derive("archives"), reserved, other_rooms):
		var shelf := LootContainer.new()
		shelf.kind = "archive_shelf"
		shelf.seed_value = archive["seed"]
		add_fixture(shelf, archive["shelf"])
		blocked[archive["shelf"]] = true
		reserved[archive["shelf"]] = true
		for lamp_tile: Vector2i in archive["lamps"]:
			var lamp := Decor.new()
			lamp.kind = "archive_lamp"
			add_fixture(lamp, lamp_tile)
			blocked[lamp_tile] = true
			reserved[lamp_tile] = true
		for c: Dictionary in archive["consoles"]:
			var console := LootContainer.new()
			console.kind = "reading_console"
			console.seed_value = c["seed"]
			console.opened = c["spent"]
			add_fixture(console, c["tile"])
			blocked[c["tile"]] = true
			reserved[c["tile"]] = true
		for g: Vector2i in archive["guards"]:
			guard_tiles.append(g)
			blocked[g] = true
			reserved[g] = true
	# D1's other themes in the themed rooms archives didn't take.
	var themes := Population.plan_themes(layout, GameData.tier_id(dlvl), dlvl, other_rooms, rng.derive("themes"), reserved)
	for theme in themes:
		_build_theme(theme, rng.derive("theme_loot:%d" % themes.find(theme)))
		for t in Population._room_floor(layout, theme["room"]):
			reserved[t] = true
		for p: Dictionary in theme["props"]:
			blocked[p["tile"]] = true
		for g: Vector2i in theme["guards"]:
			blocked[g] = true
		if not theme["chest"].is_empty():
			blocked[theme["chest"]["tile"]] = true
		if theme["monolith"] != Vector2i(-1, -1):
			blocked[theme["monolith"]] = true
	for spec in Population.plan_containers(layout, rng.derive("containers"), reserved):
		var box := LootContainer.new()
		box.kind = spec["kind"]
		box.seed_value = spec["seed"]
		add_fixture(box, spec["tile"])
		blocked[spec["tile"]] = true
	_place_traps(rng.derive("traps"))
	_place_monoliths(rng.derive("monoliths"), blocked)
	_place_uniques(rng.derive("uniques"), blocked)
	# D1 PlaceThemeMonsts: one monster type of the level guards each archive.
	if not guard_tiles.is_empty() and not monster_types.is_empty():
		var guard_rng := rng.derive("archive_guards")
		var guard_type: String = monster_types[guard_rng.range_int(0, monster_types.size() - 1)]
		for i in guard_tiles.size():
			var guard := Monster.new()
			guard.setup(guard_type, rng.derive("archive_guard:%d" % i))
			add_monster(guard, guard_tiles[i])
	# D1 PlaceThemeMonsts: one type of the level guards each themed room
	# (its preferred family when that lives here).
	for i in themes.size():
		var theme: Dictionary = themes[i]
		if theme["guards"].is_empty() or monster_types.is_empty():
			continue
		var trng := rng.derive("theme_guards:%d" % i)
		var kinds: Array[String] = monster_types.filter(func(id: String) -> bool:
			return str(GameData.monster(id)["family"]) == theme["prefer"])
		if kinds.is_empty():
			kinds = monster_types
		var guard_type: String = kinds[trng.range_int(0, kinds.size() - 1)]
		for j in theme["guards"].size():
			var guard := Monster.new()
			guard.setup(guard_type, rng.derive("theme_guard:%d:%d" % [i, j]))
			add_monster(guard, theme["guards"][j])
	var index := 0
	for spec in Population.plan_monsters(layout, dlvl, monster_types, rng.derive("monsters"), blocked):
		var monster := Monster.new()
		monster.setup(spec["id"], rng.derive("monster:%d" % index))
		add_monster(monster, spec["tile"])
		index += 1
	_spawn_set_pieces(pieces, rng.derive("set_pieces"))
	planned_monsters = _next_spawn_index
	_place_level_lamps(rng.derive("level_lamps"), reserved)


## Fixed tier lamps (levels.json "level_lamps"), last of all so they only
## take tiles nothing else wanted: half of them dead, the rest lights.
func _place_level_lamps(rng: GameRng, reserved: Dictionary) -> void:
	var cfg: Dictionary = GameData.table("levels")["level_lamps"]
	var tier: Dictionary = cfg["tiers"].get(GameData.tier_id(dlvl), {})
	if tier.is_empty():
		return
	var taken := reserved.duplicate()
	for t: Vector2i in _fixtures:
		taken[t] = true
	for a in entities.get_children():
		if a is Actor:
			taken[a.tile] = true
	for stairs in [stairs_up, stairs_down]:
		if stairs != null:
			for y in range(-2, 3):
				for x in range(-2, 3):
					taken[stairs.tile + Vector2i(x, y)] = true
	for lamp: Dictionary in Population.plan_level_lamps(layout, GameData.tier_id(dlvl), rng, taken):
		var decor := Decor.new()
		decor.kind = "level_lamp"
		decor.prop_ref = tier["prop"]
		decor.solid = tier.get("solid", true)
		decor.lit = lamp["lit"]
		if not decor.lit:
			decor.prop_ref = tier.get("dead_prop", tier["prop"])
			decor.dead_shade = float(cfg["dead_shade"]) if not tier.has("dead_prop") else 1.0
		# A wall-hung lamp's art faces the north-west wall; its mirror hangs on the north-east one.
		# The art faces the north-west wall unless the tier says art_wall "ne"; the
		# other wall takes the mirror.
		var mirror_back := Vector2i(-1, 0) if str(tier.get("art_wall", "nw")) == "ne" else Vector2i(0, -1)
		if tier.has("mirror_suffix") and lamp["back"] == mirror_back:
			decor.prop_ref += str(tier["mirror_suffix"])
		add_fixture(decor, lamp["tile"])


## D1 PlaceUniqueMonsters: each named unique whose level this is, if its base
## type lives here, on a roomy spot, with its pack of 8 (double life, the
## leader's intelligence; a leashed pack stays within 4 tiles and wakes with it).
func _place_uniques(rng: GameRng, blocked: Dictionary) -> void:
	var floors := layout.floor_tiles()
	var safe := int(GameData.table("levels")["population"]["safe_radius"])
	for id in _uniques_here():
		var data := GameData.monster(id)
		var spot: Vector2i = _lair_spots.get(id, Vector2i(-1, -1))
		if spot != Vector2i(-1, -1) and (blocked.has(spot) or occupant(spot) != null):
			spot = Vector2i(-1, -1)
		if spot == Vector2i(-1, -1):
			spot = _unique_spot(floors, blocked, safe, rng)
		if spot == Vector2i(-1, -1):
			continue
		var boss := Monster.new()
		boss.setup(id, rng.derive("unique:" + id))
		add_monster(boss, spot)
		blocked[spot] = true
		if data["pack"] != "none":
			_place_pack(boss, data, rng.derive("pack:" + id), blocked, safe)


## The named monsters D1 places on this level: those whose base type lives here.
func _uniques_here() -> Array[String]:
	var result: Array[String] = []
	for id in GameData.ids("monsters"):
		var data := GameData.monster(id)
		if data.get("random_unique", false) and int(data["placed_dlvl"]) == dlvl and data["base"] in monster_types:
			result.append(id)
	return result


## Where each named monster's lair is: id -> the tile it stands on.
var _lair_spots: Dictionary = {}
## Fixed lights the lairs add: [tile, radius, strength, color].
var _lair_lights: Array = []


## The themed rooms on this level (Population.plan_themes): kind, room, center.
var themed_rooms: Array[Dictionary] = []


## Builds a themed room: its dressing, its chest or monolith, and the loot
## lying in it (a treasure room's gold and items, a pit's one item).
func _build_theme(theme: Dictionary, rng: GameRng) -> void:
	themed_rooms.append({ "kind": theme["kind"], "room": theme["room"], "center": theme["center"],
		"guards": theme["guards"].size() })
	_build_dressing(theme)
	if not theme["chest"].is_empty():
		var chest := LootContainer.new()
		chest.kind = theme["chest"]["kind"]
		chest.seed_value = theme["chest"]["seed"]
		add_fixture(chest, theme["chest"]["tile"])
	if theme["monolith"] != Vector2i(-1, -1):
		var cfg := GameData.table("monoliths")
		var allowed: Array[String] = []
		for id: String in cfg["monoliths"]:
			var m: Dictionary = cfg["monoliths"][id]
			if m.get("built", true) and int(m["from_tier"]) <= tier_number:
				allowed.append(id)
		if not allowed.is_empty():
			var mono := Monolith.new()
			mono.id = allowed[rng.range_int(0, allowed.size() - 1)]
			var kind: Dictionary = GameData.table("levels")["themes"]["kinds"][theme["kind"]]
			mono.art_ref = str(kind.get("monolith_art", ""))
			mono.art_used_ref = str(kind.get("monolith_art_used", mono.art_ref))
			add_fixture(mono, theme["monolith"])
	for t: Dictionary in theme["treasure"]:
		var trng := GameRng.new(t["seed"])
		var item: Item = ItemGen.generate(ItemGen.pick_base(2 * dlvl, trng), 2 * dlvl, trng) if t["item"] else ItemGen.make_gold(ItemGen.roll_gold_amount(dlvl, trng))
		if item != null:
			drop_item(item, t["tile"])
	if not theme["pit_item"].is_empty():
		var prng := GameRng.new(theme["pit_item"]["seed"])
		var base := ItemGen.pick_base(2 * dlvl, prng)
		if base != "":
			drop_item(ItemGen.generate(base, 2 * dlvl, prng), theme["pit_item"]["tile"])


## Dresses a lair (Lairs.plan): its props, floor decals and lights.
func _build_lair(lair: Dictionary) -> void:
	_lair_spots[lair["id"]] = lair["center"]
	_build_dressing(lair)


## Props, floor decals and lights from Lairs.dress (lairs and themed rooms).
func _build_dressing(lair: Dictionary) -> void:
	for p: Dictionary in lair["props"]:
		var prop := Decor.new()
		prop.kind = "prop"
		prop.prop_ref = p["prop"]
		prop.solid = p["solid"]
		add_fixture(prop, p["tile"])
	var decal_files := {}
	for tile: Vector2i in lair["decals"]:
		var parts: PackedStringArray = str(lair["decals"][tile]).split(":")
		if not decal_files.has(parts[0]):
			var doc: Variant = Art.json("world/%s/decal.json" % parts[0])
			decal_files[parts[0]] = doc["files"] if doc is Dictionary else {}
		var file: String = decal_files[parts[0]].get(parts[1], "")
		var tex := Art.tex("world/%s/%s" % [parts[0], file]) if file != "" else null
		if tex != null:
			_decal_tex[tile] = tex
	for l: Array in lair["lights"]:
		_lair_lights.append(l)


## D1 GetUniqueMonstPosition: a random floor tile with at least 9 open tiles
## in the 6 x 6 around it (after 1000 tries, any open tile), away from the stairs.
func _unique_spot(floors: Array[Vector2i], blocked: Dictionary, safe: int, rng: GameRng) -> Vector2i:
	for attempt in 1200:
		var t: Vector2i = floors[rng.range_int(0, floors.size() - 1)]
		if blocked.has(t) or occupant(t) != null or Population._near_stairs(t, layout, safe):
			continue
		if attempt >= 1000:
			return t
		var open := 0
		for y in range(t.y - 3, t.y + 3):
			for x in range(t.x - 3, t.x + 3):
				var n := Vector2i(x, y)
				if layout.get_tile(n) == LevelLayout.Tile.FLOOR and not blocked.has(n) and occupant(n) == null:
					open += 1
		if open >= 9:
			return t
	return Vector2i(-1, -1)


## D1 PlaceGroup with a leader: wander out from a tile next to it, placing up
## to 8 of the base type on open floor (within 4 tiles of the start if leashed).
func _place_pack(boss: Monster, data: Dictionary, rng: GameRng, blocked: Dictionary, safe: int) -> void:
	var leashed: bool = data["pack"] == "leashed"
	var start := boss.tile + Iso.DIRECTIONS[rng.range_int(0, 7)]
	var spot := start
	var placed := 0
	for attempt in 100:
		if placed >= int(GameData.combat()["unique_pack_size"]):
			break
		var ok := layout.get_tile(spot) == LevelLayout.Tile.FLOOR and not blocked.has(spot) and occupant(spot) == null \
			and not Population._near_stairs(spot, layout, safe) \
			and (not leashed or (absi(spot.x - start.x) < 4 and absi(spot.y - start.y) < 4))
		if ok:
			var minion := Monster.new()
			minion.setup(data["base"], rng.derive("minion:%d" % placed))
			minion.max_life *= 2.0
			minion.life = minion.max_life
			if int(minion.data["intelligence"]) != int(data["intelligence"]):
				minion.data = minion.data.duplicate()
				minion.data["intelligence"] = data["intelligence"]
			if leashed:
				minion.leader = boss
				boss.pack.append(minion)
			add_monster(minion, spot)
			blocked[spot] = true
			placed += 1
		spot += Iso.DIRECTIONS[rng.range_int(0, 7)]


## D1 AddObjTraps then AddChestTraps. Each door, chest and body bag may get
## a wall launcher: a coin picks -x or -y, the search runs along open floor
## to the first wall, which must be more than a tile off and bare. Then a
## tenth of the chests (below the Workings) are trapped themselves.
func _place_traps(rng: GameRng) -> void:
	if is_town:
		return
	var triggers: Array = _fixtures.values().filter(func(f: Fixture) -> bool: return Traps.can_be_trapped(f))
	triggers.sort_custom(func(a: Fixture, b: Fixture) -> bool: return a.tile.y < b.tile.y or (a.tile.y == b.tile.y and a.tile.x < b.tile.x))
	if tier_number in Traps.WALL_TRAP_TIERS:
		var percent := Traps.wall_trap_percent(dlvl)
		for f: Fixture in triggers:
			if rng.percent() >= percent:
				continue
			var axis := Vector2i(-1, 0) if rng.range_int(0, 1) == 0 else Vector2i(0, -1)
			var p := f.tile + axis
			while in_bounds(p) and layout.is_walkable(p):
				p += axis
			if not in_bounds(p) or not is_wall(p) or (f.tile - p).length() <= 1.0 or _fixtures.has(p):
				continue
			var trap := WallTrap.new()
			trap.trigger = f.tile
			trap.kind = Traps.wall_trap_kind(dlvl, rng)
			trap.facing = -axis
			add_fixture(trap, p)
			_wall_traps[f.tile] = trap
			f.trapped = true
	if tier_number in Traps.CHEST_TRAP_TIERS:
		for f: Fixture in triggers:
			if Traps.is_chest(f) and rng.percent() < Traps.CHEST_TRAP_PERCENT:
				f.trapped = true
				f.trap_kind = Traps.chest_trap_kind(tier_number, rng)


func wall_trap_for(trigger: Fixture) -> WallTrap:
	return _wall_traps.get(trigger.tile)


## D1 OperateChest's trap and UpdateTrap: a trapped chest fires at the hero
## from itself; a wired wall launcher fires at a hero in the 3 x 3 around the
## trigger, else at the trigger. Either way it's done with.
func spring_trap(trigger: Fixture) -> void:
	var near_hero := player != null and player.is_alive() \
		and maxi(absi(player.tile.x - trigger.tile.x), absi(player.tile.y - trigger.tile.y)) <= 1
	if trigger.trap_kind != "":
		Sfx.play("sfx/trap_trigger", trigger.position)
		Missile.launch_trap(self, trigger.trap_kind, trigger.tile, player.tile if player != null else trigger.tile)
	var launcher := wall_trap_for(trigger)
	if launcher != null and not launcher.spent:
		launcher.fire(player.tile if near_hero else trigger.tile)
	if trigger.trapped or trigger.trap_kind != "":
		_sprung[trigger.tile] = true
	trigger.trapped = false
	trigger.trap_kind = ""


## D1 TryDisarm on the door or chest at (or next to) `at`: a success spends
## its launcher and clears the trap; a failure changes nothing. True on success.
func try_disarm(at: Vector2i, by: Player) -> bool:
	var target: Fixture = null
	for d in [Vector2i.ZERO, Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 1), Vector2i(-1, -1), Vector2i(1, -1), Vector2i(-1, 1)]:
		var f: Fixture = _fixtures.get(at + d)
		if f != null and Traps.can_be_trapped(f) and shade_at(f.tile) > 0.0:
			target = f
			break
	if target == null or not target.trapped:
		return false
	if not Traps.try_disarm(by.stats, dlvl, trap_rng):
		return false
	_disarm(target)
	Sfx.play("sfx/ui_place", target.position, -4.0)
	return true


func _disarm(trigger: Fixture) -> void:
	var launcher := wall_trap_for(trigger)
	if launcher != null:
		launcher.spent = true
		launcher.queue_redraw()
	trigger.trapped = false
	trigger.trap_kind = ""
	_sprung[trigger.tile] = true


## 1-3 monoliths of the types this tier allows (picked evenly, as D1 picks
## shrines), and sometimes a pool.
func _place_monoliths(rng: GameRng, blocked: Dictionary) -> void:
	var cfg := GameData.table("monoliths")
	var floors := layout.floor_tiles()
	var allowed: Array[String] = []
	for id: String in cfg["monoliths"]:
		var m: Dictionary = cfg["monoliths"][id]
		if m.get("built", true) and int(m["from_tier"]) <= tier_number:
			allowed.append(id)
	var places: Array[Dictionary] = []
	for i in rng.range_int(int(cfg["per_level_min"]), int(cfg["per_level_max"])):
		places.append({ "id": allowed[rng.range_int(0, allowed.size() - 1)], "pool": false })
	if rng.range_int(0, 99) < int(cfg["pool_chance_percent"]):
		var pools: Array = cfg["pools"].keys()
		places.append({ "id": pools[rng.range_int(0, pools.size() - 1)], "pool": true })
	for p in places:
		var tile := Population._open_spot(layout, floors, blocked, rng)
		if tile == Vector2i(-1, -1):
			continue
		var m := Monolith.new()
		m.id = p["id"]
		m.is_pool = p["pool"]
		add_fixture(m, tile)
		blocked[tile] = true


func _spawn_set_pieces(pieces: Array[Dictionary], rng: GameRng) -> void:
	for piece in pieces:
		var spawned: Array[Monster] = []
		for spec: Dictionary in piece["monsters"]:
			var id: String = spec["id"]
			if id.begins_with("@"):
				id = _family_type(id, rng)
				if id == "":
					continue
			var monster := Monster.new()
			monster.setup(id, rng.derive("set:%s:%d" % [piece["quest"], spawned.size()]))
			add_monster(monster, spec["tile"])
			spawned.append(monster)
		for spec: Dictionary in piece["items"]:
			# A pile of credits in a hoard is worth a level's worth (D1 Warlord's room).
			var item := ItemGen.make_gold(ItemGen.roll_gold_amount(dlvl, rng) * 4) if spec["base"] == "gold" else ItemGen.make_plain(spec["base"], rng)
			drop_item(item, spec["tile"])
		for spec: Dictionary in piece.get("relics", []):
			drop_item(ItemGen.make_relic(spec["id"], rng), spec["tile"])
		for spec: Dictionary in piece.get("cores", []):
			drop_item(ItemGen.make_data_core(spec["pattern"], rng), spec["tile"])
		for spec: Dictionary in piece.get("scatter", []):
			drop_item(ItemGen.make_plain(spec["base"], rng), spec["tile"])
		for spec: Dictionary in piece.get("terminals", []):
			var terminal := Terminal.new()
			terminal.log_id = spec["log"]
			terminal.read.connect(func(t: Terminal) -> void: log_read.emit(t))
			add_fixture(terminal, spec["tile"])
		for spec: Dictionary in piece["decor"]:
			var decor := Decor.new()
			decor.kind = spec["kind"]
			add_fixture(decor, spec["tile"])
		if piece.has("lock"):
			for t in SetPieces.entrances(layout, piece["room"]):
				var door := _fixtures.get(t) as Door
				if door != null:
					door.locked = true
					door.lock_line = piece["lock"]["line"]
					door.key_quest = piece["lock"]["key_quest"]
		if piece["tint"]:
			var r: Rect2i = piece["room"]
			for y in range(r.position.y, r.end.y):
				for x in range(r.position.x, r.end.x):
					_tint[Vector2i(x, y)] = Color(0.55, 0.9, 0.45)
		set_pieces[piece["quest"]] = { "room": piece["room"], "monsters": spawned }


## A monster type of a family for set pieces and raised minions: "@husk",
## "@scuttler" (from the level's own types if it has one) or "@level" (any type here).
func _family_type(tag: String, rng: GameRng) -> String:
	var family: String = { "@husk": "husks", "@scuttler": "scuttlers", "@drone": "security_drones",
		"@cryo": "cryo_revenants", "@acolyte": "choir_acolytes" }.get(tag, "")
	var options: Array[String] = []
	for id in monster_types:
		if family == "" or GameData.monster(id)["family"] == family:
			options.append(id)
	if options.is_empty():
		for id in GameData.ids("monsters"):
			var m := GameData.monster(id)
			if (family == "" or m["family"] == family) and dlvl >= int(m["min_dlvl"]) and dlvl <= int(m["max_dlvl"]):
				options.append(id)
	return "" if options.is_empty() else options[rng.range_int(0, options.size() - 1)]


## D1 Leoric's raise: a new, awake monster of a family on `at`. False if none fits.
func spawn_minion(tag: String, at: Vector2i, rng: GameRng) -> bool:
	var id := _family_type(tag, rng)
	if id == "" or not is_passable(at) or occupant(at) != null:
		return false
	var monster := Monster.new()
	monster.setup(id, rng.derive("minion:%d" % _next_spawn_index))
	monster.active = true
	add_monster(monster, at)
	return true


## The fouled floor of a set piece runs clean again.
func clear_tint() -> void:
	_tint = _plate_tint.duplicate()
	queue_redraw()


func is_tinted() -> bool:
	return _tint != _plate_tint


func add_fixture(fixture: Fixture, tile: Vector2i) -> void:
	fixture.tile = tile
	fixture.room = self
	fixture.position = Iso.to_world(tile)
	fixture.visible = false
	entities.add_child(fixture)
	_fixtures[tile] = fixture
	refresh_tile(tile)


func add_actor(actor: Actor, tile: Vector2i) -> void:
	entities.add_child(actor)
	actor.place(self, tile)


func add_monster(monster: Monster, tile: Vector2i) -> void:
	monster.spawn_index = _next_spawn_index
	_next_spawn_index += 1
	add_actor(monster, tile)
	monster.killed.connect(_on_monster_killed)
	monster.spoke.connect(func(_m: Monster, text: String) -> void: message.emit(text))


## Opens a recall portal on a free tile next to `near` (replacing any old one).
func open_portal(near: Vector2i, destination: String) -> Portal:
	close_portal()
	var spot := near
	for d in [Vector2i.ZERO] + Iso.DIRECTIONS:
		var t: Vector2i = near + d
		if layout.get_tile(t) == LevelLayout.Tile.FLOOR and not _fixtures.has(t) and not _occupants.has(t):
			spot = t
			break
	portal = Portal.new()
	portal.destination = destination
	add_fixture(portal, spot)
	relight()
	return portal


func close_portal() -> void:
	if portal != null:
		_fixtures.erase(portal.tile)
		refresh_tile(portal.tile)
		portal.queue_free()
		portal = null


func remove_actor(actor: Actor) -> void:
	vacate(actor, actor.tile)
	entities.remove_child(actor)


## Stairs bigger than a tile: solid fillers on the rest of the footprint (behind
## the stairs' own tile, its front corner) draw their strips of the tier's
## stairs art (<tier dir>/stairs/props.json), as the town's lifts do. Without
## the art the footprint stays one tile and the stairs draw as before.
func _big_stairs(stairs: Stairs, footprint: Vector2i, art_id: String, flip: bool) -> void:
	var folder := str(art.get("dir", "")) + "/stairs"
	if art.is_empty() or Art.prop(folder, art_id).is_empty():
		return
	stairs.art_folder = folder
	stairs.art_id = art_id
	stairs.footprint = footprint
	stairs.flip = flip
	for y in footprint.y:
		for x in footprint.x:
			var t := stairs.tile - Vector2i(x, y)
			if t == stairs.tile:
				continue
			var filler := TownProp.new()
			filler.part_of = stairs
			add_fixture(filler, t)
	TownProp.slice(self, stairs.tile, footprint, folder, art_id, stairs.art_at(), flip)


## A free floor tile next to a fixture (stairs, portal), where someone using it arrives.
func arrival_tile(stairs: Fixture) -> Vector2i:
	for d in Iso.DIRECTIONS:
		var t: Vector2i = stairs.tile + d
		if layout.get_tile(t) == LevelLayout.Tile.FLOOR and not _fixtures.has(t) and not _occupants.has(t):
			return t
	return stairs.tile


# --- tiles ------------------------------------------------------------------

func in_bounds(tile: Vector2i) -> bool:
	return tile.x >= 0 and tile.y >= 0 and tile.x < size.x and tile.y < size.y


func is_wall(tile: Vector2i) -> bool:
	var t := layout.get_tile(tile)
	return not layout.is_walkable(tile) and t != LevelLayout.Tile.DOOR and t != LevelLayout.Tile.FLUID


func is_fluid(tile: Vector2i) -> bool:
	return layout.get_tile(tile) == LevelLayout.Tile.FLUID


func is_opaque(tile: Vector2i) -> bool:
	if is_wall(tile):
		return true
	var fixture: Fixture = _fixtures.get(tile)
	return fixture != null and fixture.blocks_light()


## Re-reads whether a tile blocks movement (after a door or container changes).
func refresh_tile(tile: Vector2i) -> void:
	var fixture: Fixture = _fixtures.get(tile)
	if not _opaque.is_empty():
		_opaque[tile.y * size.x + tile.x] = 1 if is_opaque(tile) else 0
	_astar.set_point_solid(tile, is_wall(tile) or (fixture != null and fixture.is_solid()))
	if fixture is Door and player != null:
		relight()


func is_passable(tile: Vector2i) -> bool:
	return in_bounds(tile) and not _astar.is_point_solid(tile)


func fixture_at(tile: Vector2i) -> Fixture:
	return _fixtures.get(tile)


func fixtures() -> Array:
	return _fixtures.values()


func remove_fixture(fixture: Fixture) -> void:
	_fixtures.erase(fixture.tile)
	refresh_tile(fixture.tile)
	fixture.queue_free()


## The visible fixture under a screen point (doors, stairs, containers).
func fixture_at_point(point: Vector2) -> Fixture:
	var tile := Iso.to_tile(point)
	for t in [tile, tile + Vector2i(1, 1), tile + Vector2i(1, 0), tile + Vector2i(0, 1)]:
		var fixture: Fixture = _fixtures.get(t)
		if fixture is TownProp and fixture.part_of != null and fixture.visible:
			return fixture.part_of
		if fixture is Decor or fixture is WallTrap or fixture is Arch:
			continue
		if fixture != null and fixture.visible and not (fixture is Door and t != tile and fixture.open):
			if fixture is LootContainer and fixture.opened:
				continue
			if t == tile or Rect2(fixture.position + Vector2(-20, -40), Vector2(40, 48)).has_point(point):
				return fixture
	return null


# --- actors -----------------------------------------------------------------

func occupy(actor: Actor, tile: Vector2i) -> void:
	_occupants[tile] = actor


func vacate(actor: Actor, tile: Vector2i) -> void:
	if _occupants.get(tile) == actor:
		_occupants.erase(tile)


func occupant(tile: Vector2i) -> Actor:
	return _occupants.get(tile)


func monsters() -> Array[Monster]:
	var list: Array[Monster] = []
	for child in entities.get_children():
		if child is Monster:
			list.append(child)
	return list


## Next tile on a path from `from` toward `goal`, or `from` if there is no move.
## Other actors block. With stop_adjacent, never steps onto the goal itself.
func find_step(from: Vector2i, goal: Vector2i, stop_adjacent: bool) -> Vector2i:
	if not in_bounds(goal):
		return from
	var blocked: Array[Vector2i] = []
	for tile: Vector2i in _occupants:
		if tile != from and tile != goal and not _astar.is_point_solid(tile):
			_astar.set_point_solid(tile, true)
			blocked.append(tile)
	var path := _astar.get_id_path(from, goal, true)
	for tile in blocked:
		_astar.set_point_solid(tile, false)
	if path.size() < 2:
		return from
	var next: Vector2i = path[1]
	if (stop_adjacent and next == goal) or _occupants.has(next):
		return from
	return next


## The open tile next to `target` with the shortest walk from `from` (ignoring
## other actors), or (-1, -1) if none can be reached.
func nearest_beside(from: Vector2i, target: Vector2i) -> Vector2i:
	var best := Vector2i(-1, -1)
	var best_len := 1 << 30
	for d in Iso.DIRECTIONS:
		var t: Vector2i = target + d
		if not is_passable(t):
			continue
		if t == from:
			return t
		var path := _astar.get_id_path(from, t, false)
		if not path.is_empty() and path.size() < best_len:
			best_len = path.size()
			best = t
	return best


## The living, visible monster drawn under a screen point, frontmost first.
func monster_at_point(point: Vector2) -> Monster:
	var best: Monster = null
	for monster in monsters():
		if not monster.is_alive() or not monster.visible:
			continue
		if Rect2(monster.position + Vector2(-14, -46), Vector2(28, 52)).has_point(point):
			if best == null or monster.position.y > best.position.y:
				best = monster
	return best


func _on_monster_killed(monster: Monster) -> void:
	monster_died.emit(monster)
	# D1 M_FallenFear: nearby Scuttlers flee when one of them dies.
	var fear_radius := int(GameData.combat()["fallen_fear_radius"])
	for other in monsters():
		if other != monster and other.is_alive() and other.data["ai"] == "fallen" \
				and maxi(absi(other.tile.x - monster.tile.x), absi(other.tile.y - monster.tile.y)) <= fear_radius:
			other.start_retreat(monster.tile)
	# D1: a unique with its own treasure drops that and nothing else.
	if monster.data.get("ally", false):
		return
	var item: Item
	if monster.data.has("relic"):
		item = ItemGen.make_relic(monster.data["relic"], loot_rng)
	elif monster.data.get("random_unique", false):
		item = ItemGen.roll_unique_drop(monster.level(), int(GameData.monster(monster.data["base"])["level"]), loot_rng)
	elif monster.data.get("drops", "") == "data_core":
		# D1 Zhar the Mad drops a spellbook: a data-core of a pattern his level allows.
		item = ItemGen.make_plain("data_core_4", loot_rng)
		ItemGen.set_data_core_pattern(item, monster.level(), loot_rng)
	else:
		item = ItemGen.roll_monster_drop(monster.level(), dlvl, loot_rng)
	if item != null:
		drop_item(item, monster.tile)


# --- containers -------------------------------------------------------------

## D1 OperateChest / BreakBarrel / OperateSarcophagus, from the container's seed.
func open_container(box: LootContainer, opener: Player) -> void:
	var cfg: Dictionary = GameData.table("levels")["containers"]
	var c := box.data()
	var rng := GameRng.new(box.seed_value)
	match box.kind:
		"locker", "supply_cabinet", "strongbox":
			for i in rng.range_int(0, int(c["max_drops"])):
				var item: Item
				if rng.range_int(0, int(cfg["chest_item_one_in"]) - 1) != 0:
					item = ItemGen.roll_container_item(dlvl, rng)
				else:
					item = ItemGen.roll_useful(dlvl, rng)
				drop_item(item, box.tile)
		"reading_console", "archive_shelf":
			# D1 OperateBookStand / OperateBookcase.
			var arch: Dictionary = GameData.table("levels")["archives"]
			var kind := "core"
			if box.kind == "reading_console" and rng.range_int(0, int(arch["core_one_in"]) - 1) != 0:
				kind = "scroll"
			var found := ItemGen.roll_archive_item(kind, dlvl, rng)
			if found != null:
				drop_item(found, box.tile)
			if box.kind == "reading_console":
				reset_fixed_lights()
		"cargo_crate", "body_bag":
			var roll := rng.range_int(0, 9)
			if roll <= int(c["loot_roll_max"]):
				var useful: bool = box.kind == "cargo_crate" and rng.range_int(0, int(c["useful_one_in"]) - 1) == 0
				drop_item(ItemGen.roll_useful(dlvl, rng) if useful else ItemGen.roll_container_item(dlvl, rng), box.tile)
			if roll >= int(c["thrall_roll_min"]):
				_spawn_thrall(box.tile, rng)
		"fuel_drum":
			_explode(box, opener, rng)
		"suit_rack", "weapon_locker":
			# D1 OperateArmorStand / OperateWeaponRack: one good piece.
			var fams: Array = ["suit"] if box.kind == "suit_rack" else ["blade", "breaker", "cutter", "firearm"]
			var piece := ItemGen.roll_family_item(fams, 2 * dlvl, rng)
			if piece != null:
				drop_item(piece, box.tile)


func _spawn_thrall(near: Vector2i, rng: GameRng) -> void:
	var id := Population.thrall_type(monster_types, dlvl, rng)
	if id == "":
		return
	var spot := near if is_passable(near) and not _occupants.has(near) else Vector2i(-1, -1)
	if spot == Vector2i(-1, -1):
		for d in Iso.DIRECTIONS:
			if is_passable(near + d) and not _occupants.has(near + d):
				spot = near + d
				break
	if spot == Vector2i(-1, -1):
		return
	var monster := Monster.new()
	monster.setup(id, rng.derive("thrall"))
	monster.active = true
	add_monster(monster, spot)


## D1 explosive barrel: hurts everything adjacent and sets off neighbouring drums.
func _explode(drum: LootContainer, opener: Player, rng: GameRng) -> void:
	var c := drum.data()
	Sfx.play("sfx/explosion", drum.position)
	for dy in [-1, 0, 1]:
		for dx in [-1, 0, 1]:
			var t := drum.tile + Vector2i(dx, dy)
			var actor := occupant(t)
			if actor is Player:
				var p := actor as Player
				if rng.percent() < 40:
					var damage := rng.range_int(int(c["player_damage_min"]), int(c["player_damage_max"]))
					p.receive_damage(damage * (100 - p.stats.resistance(c["element"])) / 100.0)
			elif actor is Monster and not (c["element"] in actor.data.get("immunities", [])):
				actor.receive_damage(rng.range_int(int(c["monster_damage_min"]), int(c["monster_damage_max"])), opener)
			var other: Fixture = _fixtures.get(t)
			if other is LootContainer and other != drum and other.kind == "fuel_drum" and not other.opened:
				other.interact(opener)


# --- saving -----------------------------------------------------------------

## What changed since the level was generated: monsters, opened containers,
## open doors, items on the floor, the portal. Regenerate from the seed and
## apply this to get the level back.
func save_state() -> Dictionary:
	var monster_states: Array = []
	for monster in monsters():
		if monster.data.get("ally", false):
			continue  # the Exo-Golem doesn't stay behind
		monster_states.append({
			"index": monster.spawn_index, "id": monster.monster_id, "tile": [monster.tile.x, monster.tile.y],
			"life": monster.life, "dead": not monster.is_alive(), "active": monster.active,
			"talk": monster.talk_state, "talked": monster.talked,
		})
	var opened: Array = []
	var doors: Array = []
	var unlocked: Array = []
	for fixture: Fixture in _fixtures.values():
		if fixture is LootContainer and fixture.opened:
			opened.append([fixture.tile.x, fixture.tile.y])
		elif fixture is Door and fixture.open:
			doors.append([fixture.tile.x, fixture.tile.y])
		elif fixture is Monolith and fixture.used:
			opened.append([fixture.tile.x, fixture.tile.y])
		elif fixture is Terminal and fixture.was_read:
			opened.append([fixture.tile.x, fixture.tile.y])
		elif (fixture is NerveCluster and fixture.is_torn) or (fixture is WallFace and fixture.whispered):
			opened.append([fixture.tile.x, fixture.tile.y])
		if fixture is Door and fixture.lock_line != "" and not fixture.locked:
			unlocked.append([fixture.tile.x, fixture.tile.y])
	var sprung: Array = []
	for t: Vector2i in _sprung:
		sprung.append([t.x, t.y])
	var items: Array = []
	for node: GroundItem in _ground.values():
		if not node.is_queued_for_deletion():
			items.append({ "tile": [node.tile.x, node.tile.y], "item": node.item.to_dict() })
	return {
		"monsters": monster_states, "planned": planned_monsters, "opened": opened, "doors": doors, "unlocked": unlocked, "items": items, "sprung": sprung,
		"explored": Marshalls.raw_to_base64(explored.compress(FileAccess.COMPRESSION_DEFLATE)) if not explored.is_empty() else "",
		"portal": [portal.tile.x, portal.tile.y, portal.destination] if portal != null else null,
	}


## Applies save_state() output to a freshly built and populated level.
func load_state(state: Dictionary) -> void:
	var by_index := {}
	for monster in monsters():
		by_index[monster.spawn_index] = monster
	for m: Dictionary in state.get("monsters", []):
		var tile := Vector2i(int(m["tile"][0]), int(m["tile"][1]))
		var monster: Monster = by_index.get(int(m["index"]))
		if monster == null:
			monster = Monster.new()
			monster.setup(m["id"], loot_rng.derive("restored:%d" % int(m["index"])))
			add_monster(monster, tile)
			monster.spawn_index = int(m["index"])
		else:
			vacate(monster, monster.tile)
			monster.tile = tile
			monster.snap_position(Iso.to_world(tile))
			occupy(monster, tile)
		monster.life = float(m["life"])
		monster.active = m.get("active", false)
		monster.talk_state = int(m.get("talk", monster.talk_state))
		monster.talked = m.get("talked", false)
		if m["dead"]:
			monster.become_corpse()
	_next_spawn_index = maxi(_next_spawn_index, state.get("monsters", []).size())
	for t: Array in state.get("opened", []):
		var fixture: Fixture = _fixtures.get(Vector2i(int(t[0]), int(t[1])))
		if fixture is LootContainer:
			fixture.opened = true
			refresh_tile(fixture.tile)
		elif fixture is Monolith:
			fixture.used = true
		elif fixture is Terminal:
			fixture.was_read = true
		elif fixture is NerveCluster:
			fixture.is_torn = true
		elif fixture is WallFace:
			fixture.whispered = true
	for t: Array in state.get("sprung", []):
		var trigger: Fixture = _fixtures.get(Vector2i(int(t[0]), int(t[1])))
		if trigger != null:
			_disarm(trigger)
	if str(state.get("explored", "")) != "":
		var packed: PackedByteArray = Marshalls.base64_to_raw(state["explored"])
		explored = packed.decompress(size.x * size.y, FileAccess.COMPRESSION_DEFLATE)
	for t: Array in state.get("unlocked", []):
		var sealed := _fixtures.get(Vector2i(int(t[0]), int(t[1]))) as Door
		if sealed != null:
			sealed.locked = false
	for t: Array in state.get("doors", []):
		var door := _fixtures.get(Vector2i(int(t[0]), int(t[1]))) as Door
		if door != null:
			door.open = true
			refresh_tile(door.tile)
	# The save lists every item lying here, those generation dropped included
	# (set pieces, treasure rooms): clear those first so they aren't doubled.
	if state.has("items"):
		for node: GroundItem in _ground.values():
			remove_ground_item(node)
	for entry: Dictionary in state.get("items", []):
		var tile := Vector2i(int(entry["tile"][0]), int(entry["tile"][1]))
		drop_item(Item.from_dict(entry["item"]), tile)
	var p: Variant = state.get("portal")
	if p != null:
		open_portal(Vector2i(int(p[0]), int(p[1])), p[2])
	# Read consoles no longer glow.
	_ambient_cache.clear()
	_ambient_built = false
	_glow.clear()


# --- floor items ------------------------------------------------------------

## Drops an item on the nearest open floor tile around `near` with no item
## yet (D1's GetSuperItemSpace). Returns null if the level is full.
func drop_item(item: Item, near: Vector2i) -> GroundItem:
	for radius in maxi(size.x, size.y):
		for y in range(near.y - radius, near.y + radius + 1):
			for x in range(near.x - radius, near.x + radius + 1):
				var tile := Vector2i(x, y)
				if maxi(absi(x - near.x), absi(y - near.y)) != radius:
					continue
				if layout.get_tile(tile) == LevelLayout.Tile.FLOOR and not _ground.has(tile) and not _fixtures.has(tile):
					var node := GroundItem.new()
					node.item = item
					node.tile = tile
					node.position = Iso.to_world(tile)
					entities.add_child(node)
					_ground[tile] = node
					_light_ground_item(node)
					if not quiet:
						Sfx.drop(item, node.position)
					return node
	return null


func remove_ground_item(node: GroundItem) -> void:
	_ground.erase(node.tile)
	node.queue_free()


func ground_items() -> Array:
	return _ground.values()


func ground_item_at_tile(tile: Vector2i) -> GroundItem:
	return _ground.get(tile)


## The visible floor item under a screen point.
func ground_item_at_point(point: Vector2) -> GroundItem:
	var node: GroundItem = _ground.get(Iso.to_tile(point))
	if node != null and node.visible:
		return node
	var tile := Iso.to_tile(point)
	for t in [tile + Vector2i(1, 1), tile + Vector2i(1, 0), tile + Vector2i(0, 1)]:
		var other: GroundItem = _ground.get(t)
		if other != null and other.visible and Rect2(other.position + Vector2(-14, -22), Vector2(28, 26)).has_point(point):
			return other
	return null


# --- light ------------------------------------------------------------------

func is_explored(tile: Vector2i) -> bool:
	return in_bounds(tile) and explored.size() == size.x * size.y and explored[tile.y * size.x + tile.x] == 1


## D1 Secluded shrine (the Silent Monolith): the whole level appears on the map.
func reveal_map() -> void:
	explored.resize(size.x * size.y)
	explored.fill(1)


## Forces the light to be recomputed around the player (doors, arrival).
func relight() -> void:
	_light_center = Vector2i(-9999, -9999)
	if player != null:
		update_light(player.tile)


func lamp_radius() -> int:
	return _light_radius


func set_light_radius(radius: int) -> void:
	if radius != _light_radius:
		_light_radius = radius
		var center := _light_center
		_light_center = Vector2i(-9999, -9999)
		update_light(center)


func shade_at(tile: Vector2i) -> float:
	return _shade.get(tile, 0.0)


## The painted art is already dark (D1's palette); the lamp lifts it a little
## so the falloff reads instead of sinking into black (combat.json art_light_gain).
var _art_gain := -1.0


func light_color(shade: float) -> Color:
	if _art_gain < 0.0:
		_art_gain = float(GameData.combat().get("art_light_gain", 1.12))
	var s := shade * (0.2 if dim_ticks > 0 else 1.0) * (_art_gain if not art.is_empty() else 1.0)
	return Color(lamp_tint.r * s, lamp_tint.g * s, lamp_tint.b * s)


## Recomputes the lamp's light around `center`: linear falloff in 15 steps,
## blocked by walls and closed doors. Unlit tiles are black and anything on
## them is hidden. Only tiles near the old and new lamp position can change,
## so only walls, objects and items there are touched (a full pass after relight()).
func update_light(center: Vector2i, force := false, also: Array = []) -> void:
	if center == _light_center and not force:
		return
	var old_center := _light_center
	var full := old_center == Vector2i(-9999, -9999)
	_light_center = center
	if _opaque.is_empty():
		_rebuild_opacity()
	_shade = _ambient_shade().duplicate()
	_lamp_shade = {}
	var r := _light_radius
	var falloff := _falloff
	if explored.size() != size.x * size.y:
		explored.resize(size.x * size.y)
	for tile: Vector2i in _visible_from(center, r):
		if layout.get_tile(tile) == LevelLayout.Tile.VOID:
			continue
		explored[tile.y * size.x + tile.x] = 1
		var shade := pow(clampf(1.0 - Vector2(tile - center).length() / (r + 1.0), 0.0, 1.0), falloff)
		shade = floorf(shade * SHADE_STEPS) / SHADE_STEPS
		_lamp_shade[tile] = shade
		if shade > _shade.get(tile, 0.0):
			_shade[tile] = shade
	_sight_tiles = {}
	_add_unique_lights(center)
	_add_moving_lights(center)
	if full:
		for tile: Vector2i in _walls:
			_light_tile(tile, center)
		for tile: Vector2i in _fixtures:
			_light_tile(tile, center)
		for tile: Vector2i in _ground:
			_light_tile(tile, center)
	else:
		var seen := {}
		var spots: Array = [[old_center, r], [center, r]]
		for g: Variant in also:
			spots.append(g if g is Array else [g, int(GameData.combat()["unique_light_radius"]) + 1])
		for spot: Array in spots:
			var c: Vector2i = spot[0]
			var reach: int = spot[1]
			for y in range(maxi(c.y - reach, 0), mini(c.y + reach + 1, size.y)):
				for x in range(maxi(c.x - reach, 0), mini(c.x + reach + 1, size.x)):
					var tile := Vector2i(x, y)
					if not seen.has(tile):
						seen[tile] = true
						_light_tile(tile, center)
	queue_redraw()


## The hero's lamp alone on each tile it reaches (for glow_tint).
var _lamp_shade: Dictionary = {}


## Where each living unique's light was last drawn (D1 gives them a radius-3 light).
var _glow_tiles: Dictionary = {}  # Monster -> Vector2i


func _glowing_uniques() -> Array[Monster]:
	var result: Array[Monster] = []
	if is_town:
		return result
	for m in monsters():
		if m.is_unique() and m.is_alive() and not m.faded and not m.data.get("ally", false):
			result.append(m)
	return result


## D1 PlaceUniqueMonst's light: radius 3, full at the monster, through its own
## line of sight, on whatever of that the hero can see from the lamp.
func _add_unique_lights(center: Vector2i) -> void:
	var glowing := _glowing_uniques()
	_glow_tiles.clear()
	if glowing.is_empty():
		return
	var gr := int(GameData.combat()["unique_light_radius"])
	var sight_r := int(GameData.combat()["sight_radius"])
	for m in glowing:
		_glow_tiles[m] = m.tile
		if maxi(absi(m.tile.x - center.x), absi(m.tile.y - center.y)) > sight_r + gr:
			continue
		var sight := _sight(center)
		for tile: Vector2i in _visible_from(m.tile, gr):
			if not sight.has(tile) or layout.get_tile(tile) == LevelLayout.Tile.VOID:
				continue
			var shade := clampf(1.0 - Vector2(tile - m.tile).length() / (gr + 1.0), 0.0, 1.0)
			shade = floorf(shade * SHADE_STEPS) / SHADE_STEPS
			if shade > _shade.get(tile, 0.0):
				_shade[tile] = shade


## What the hero can see from the lamp (sight_radius), worked out once per relight.
var _sight_tiles: Dictionary = {}


func _sight(center: Vector2i) -> Dictionary:
	if _sight_tiles.is_empty():
		_sight_tiles = _visible_from(center, int(GameData.combat()["sight_radius"]))
	return _sight_tiles


## Lights that move (D1 missile lights): every node in the MOVING_LIGHT group
## under `entities` answers light_spots() -> [[tile, radius, color or null], ...].
const MOVING_LIGHT := "moving_light"
var _moving: Array = []  # the spots as last lit
var _moving_glow: Dictionary = {}  # Vector2i -> [Color, strength] of the strongest coloured moving light


func _moving_spots() -> Array:
	var spots: Array = []
	if entities == null:
		return spots
	for n in entities.get_children():
		if not n.is_in_group(MOVING_LIGHT) or n.is_queued_for_deletion():
			continue
		spots.append_array(n.light_spots())
	return spots


## Like a unique's light, through the light's own line of sight, on what the
## hero can see; a coloured one tints what it lights by missile_light_tint.
func _add_moving_lights(center: Vector2i) -> void:
	_moving_glow.clear()
	if _moving.is_empty():
		return
	var sight_r := int(GameData.combat()["sight_radius"])
	var tint := float(GameData.combat()["missile_light_tint"])
	for spot: Array in _moving:
		var at: Vector2i = spot[0]
		var r: int = spot[1]
		if r <= 0 or maxi(absi(at.x - center.x), absi(at.y - center.y)) > sight_r + r:
			continue
		var sight := _sight(center)
		var color: Variant = spot[2]
		for tile: Vector2i in _visible_from(at, r):
			if not sight.has(tile) or layout.get_tile(tile) == LevelLayout.Tile.VOID:
				continue
			var shade := clampf(1.0 - Vector2(tile - at).length() / (r + 1.0), 0.0, 1.0)
			shade = floorf(shade * SHADE_STEPS) / SHADE_STEPS
			if shade > _shade.get(tile, 0.0):
				_shade[tile] = shade
			if color != null and shade > (_moving_glow[tile][1] if _moving_glow.has(tile) else 0.0):
				_moving_glow[tile] = [Color.WHITE.lerp(lit_hue(color), tint), shade]


## A unique or a missile's light moved, died or faded: relight around where
## its light was and is. Runs after the missiles have moved this tick.
func _physics_process(_delta: float) -> void:
	if is_town or player == null or _light_center == Vector2i(-9999, -9999):
		return
	var moved: Array = []
	var spots := _moving_spots()
	if spots != _moving:
		for s: Array in _moving + spots:
			moved.append([s[0], int(s[1]) + 1])
		_moving = spots
	var glowing := _glowing_uniques()
	for m in glowing:
		if _glow_tiles.get(m, Vector2i(-9999, -9999)) != m.tile:
			moved.append(m.tile)
			if _glow_tiles.has(m):
				moved.append(_glow_tiles[m])
	for m: Variant in _glow_tiles:  # untyped: a freed unique still has its old tile
		if not glowing.has(m):
			moved.append(_glow_tiles[m])
	if not moved.is_empty():
		update_light(_light_center, true, moved)


## Tiles the lamp reaches, D1-style (DoVision): rays cast from the center to
## every tile on the edge of the square, each stopping at the first wall or
## closed door it meets (which is itself lit) or at a diagonal squeeze between
## two wall corners.
func _visible_from(center: Vector2i, r: int) -> Dictionary:
	if _opaque.is_empty():
		_rebuild_opacity()
	var seen := { center: true }
	for i in range(-r, r + 1):
		for edge in [Vector2i(center.x + i, center.y - r), Vector2i(center.x + i, center.y + r),
				Vector2i(center.x - r, center.y + i), Vector2i(center.x + r, center.y + i)]:
			_cast_ray(center, edge, seen)
	return seen


func _cast_ray(from: Vector2i, to: Vector2i, seen: Dictionary) -> void:
	var dx := absi(to.x - from.x)
	var dy := absi(to.y - from.y)
	var sx := 1 if from.x < to.x else -1
	var sy := 1 if from.y < to.y else -1
	var err := dx - dy
	var x := from.x
	var y := from.y
	while x != to.x or y != to.y:
		var px := x
		var py := y
		var e2 := 2 * err
		if e2 > -dy:
			err -= dy
			x += sx
		if e2 < dx:
			err += dx
			y += sy
		if x < 0 or y < 0 or x >= size.x or y >= size.y:
			return
		if x != px and y != py and _opaque_at(x, py) and _opaque_at(px, y):
			return
		seen[Vector2i(x, y)] = true
		if _opaque_at(x, y):
			return


## Applies the current light to whatever stands on `tile`.
func _light_tile(tile: Vector2i, center: Vector2i) -> void:
	var shade: float = _shade.get(tile, 0.0)
	var wall: WallBlock = _walls.get(tile)
	var cut := false
	if wall != null:
		var in_front := tile.x + tile.y > center.x + center.y
		var near := maxi(absi(tile.x - center.x), absi(tile.y - center.y)) <= 2
		cut = in_front and near
		wall.apply_light(light_color(shade) * glow_tint(tile), cut)
	var fixture: Fixture = _fixtures.get(tile)
	if fixture != null:
		# A launcher goes with its wall when the wall is cut down in front of the hero.
		fixture.visible = shade > 0.0 and not (fixture is WallTrap and cut)
		fixture.apply_light(light_color(shade) * glow_tint(tile))
	var node: GroundItem = _ground.get(tile)
	if node != null:
		_light_ground_item(node)


var _ambient_cache: Dictionary = {}
var _ambient_built := false
var _glow: Dictionary = {}  # Vector2i -> [Color, strength] of the strongest coloured fixed light
var _opaque := PackedByteArray()


## Every tile the town's dome lights reach (empty in the dungeon), built once.
func _ambient_shade() -> Dictionary:
	if _ambient_cache.is_empty() and not _ambient_built:
		_ambient_built = true
		if ambient > 0.0:
			for y in size.y:
				for x in size.x:
					if layout.get_tile(Vector2i(x, y)) != LevelLayout.Tile.VOID:
						_ambient_cache[Vector2i(x, y)] = ambient
		# Archive lamps (D1 book candles) and unread consoles: fixed lights in
		# their own colour, through their own sight.
		var arch: Dictionary = GameData.table("levels")["archives"]
		var lair_tint := float(GameData.table("lairs")["light_tint"])
		for l: Array in _lair_lights:
			_add_fixed_light(l[0], l[1], l[2], l[3], float(l[4]) if l.size() > 4 else lair_tint)
		for f: Vector2i in _fixtures:
			var fx: Fixture = _fixtures[f]
			if fx is Decor and fx.kind == "level_lamp":
				var lamps: Dictionary = GameData.table("levels")["level_lamps"]
				if fx.lit and int(lamps["radius"]) > 0:
					_add_fixed_light(f, int(lamps["radius"]), 1.0, Color(lamps["tiers"][GameData.tier_id(dlvl)]["color"]), float(lamps["tint"]))
			elif fx is Decor and fx.kind == "archive_lamp":
				_add_fixed_light(f, int(arch["lamp_light_radius"]), 1.0, Color(arch["lamp_light_color"]), float(arch["lamp_tint_strength"]))
			elif fx is LootContainer and fx.kind == "reading_console" and not fx.opened:
				_add_fixed_light(f, int(arch["console_light_radius"]), float(arch["console_light"]), Color(arch["console_light_color"]), float(arch["console_tint_strength"]))
		# Fixed light (GDD lighting): glowing fluid lights itself and the tiles
		# around it, so whatever stands by a river can be seen from afar.
		var glow := float(GameData.combat()["fluid_glow"])
		var reach := int(GameData.combat()["fluid_glow_radius"])
		for y in size.y:
			for x in size.x:
				var t := Vector2i(x, y)
				if layout.get_tile(t) != LevelLayout.Tile.FLUID:
					continue
				for dy in range(-reach, reach + 1):
					for dx in range(-reach, reach + 1):
						var n := t + Vector2i(dx, dy)
						if layout.get_tile(n) == LevelLayout.Tile.VOID:
							continue
						var s := floorf(glow * (1.0 - Vector2(dx, dy).length() / (reach + 1.0)) * SHADE_STEPS) / SHADE_STEPS
						if s > _ambient_cache.get(n, 0.0):
							_ambient_cache[n] = s
	return _ambient_cache


## A fixed coloured light: lights tiles like the lamp does (strength at its
## tile, falling off to nothing past `radius`) and tints them its colour.
func _add_fixed_light(at: Vector2i, radius: int, strength: float, color: Color, tint: float) -> void:
	for t: Vector2i in _visible_from(at, radius):
		if layout.get_tile(t) == LevelLayout.Tile.VOID:
			continue
		var s := floorf(strength * clampf(1.0 - Vector2(t - at).length() / (radius + 1.0), 0.0, 1.0) * SHADE_STEPS) / SHADE_STEPS
		if s > _ambient_cache.get(t, 0.0):
			_ambient_cache[t] = s
		if s > (_glow[t][1] if _glow.has(t) else 0.0):
			_glow[t] = [Color.WHITE.lerp(lit_hue(color), tint), s]


## A light's colour at luminance 1, so tinting by it shifts the hue without
## darkening (art director review 2026-12-04: a plain multiply by orange only
## took green and blue away). Channels are capped at 2.
static func lit_hue(color: Color) -> Color:
	var luma := 0.2126 * color.r + 0.7152 * color.g + 0.0722 * color.b
	if luma <= 0.001:
		return Color.WHITE
	return Color(minf(color.r / luma, 2.0), minf(color.g / luma, 2.0), minf(color.b / luma, 2.0))


## How a tile's coloured light tints it: by the share of that light that is
## above the hero's lamp there, so where it only matches the lamp the tile
## keeps the lamp's colour, and past the pool it is fully its own colour.
func glow_tint(tile: Vector2i) -> Color:
	var g: Array = _glow.get(tile, [])
	var m: Array = _moving_glow.get(tile, [])
	if not m.is_empty() and (g.is_empty() or float(m[1]) > float(g[1])):
		g = m
	if g.is_empty():
		return Color.WHITE
	var s := float(g[1])
	var share := clampf((s - float(_lamp_shade.get(tile, 0.0))) / maxf(s, 0.001), 0.0, 1.0)
	return Color.WHITE.lerp(g[0], share)


## The light on a tile: the lamp's colour and level, tinted by any fixed light.
func light_at(tile: Vector2i) -> Color:
	return light_color(shade_at(tile)) * glow_tint(tile)


## A fixed light went out (a console was read): rebuild them all.
func reset_fixed_lights() -> void:
	_ambient_cache.clear()
	_ambient_built = false
	_glow.clear()
	relight()


func _rebuild_opacity() -> void:
	_opaque.resize(size.x * size.y)
	for y in size.y:
		for x in size.x:
			_opaque[y * size.x + x] = 1 if is_opaque(Vector2i(x, y)) else 0


func _opaque_at(x: int, y: int) -> bool:
	return x < 0 or y < 0 or x >= size.x or y >= size.y or _opaque[y * size.x + x] == 1


func _light_ground_item(node: GroundItem) -> void:
	var shade := shade_at(node.tile)
	node.visible = shade > 0.0
	node.modulate = light_color(maxf(shade, 0.35)) * glow_tint(node.tile)


## Walls and closed doors block sight, including a diagonal squeeze between
## two touching wall corners. Bresenham walk without allocations (it runs for
## every tile in the lamp's square on each step).
func _has_line_of_sight(from: Vector2i, to: Vector2i) -> bool:
	if _opaque.is_empty():
		_rebuild_opacity()
	var dx := absi(to.x - from.x)
	var dy := absi(to.y - from.y)
	var sx := 1 if from.x < to.x else -1
	var sy := 1 if from.y < to.y else -1
	var err := dx - dy
	var x := from.x
	var y := from.y
	while x != to.x or y != to.y:
		var px := x
		var py := y
		var e2 := 2 * err
		if e2 > -dy:
			err -= dy
			x += sx
		if e2 < dx:
			err += dx
			y += sy
		if x != px and y != py and _opaque_at(x, py) and _opaque_at(px, y):
			return false
		if (x != to.x or y != to.y) and _opaque_at(x, y):
			return false
	return true


## Line of sight for monsters shooting: walls and closed doors block it.
func clear_shot(from: Vector2i, to: Vector2i) -> bool:
	return _has_line_of_sight(from, to)


# --- art -------------------------------------------------------------------------

## Puts a face into the wall behind a WallFace's tile: the wall whose left face
## looks onto the tile (wall at -y) or whose right face does (wall at -x).
## False if the tier has no face image or no such wall.
func _press_face_into_wall(tile: Vector2i) -> bool:
	var doc: Variant = Art.json("%s/%s.json" % [art.get("dir", ""), art.get("wall_face", "")]) if art.has("wall_face") else null
	if not doc is Dictionary:
		return false
	for pair in [[Vector2i(0, -1), 0], [Vector2i(-1, 0), 1]]:
		var wall: WallBlock = _walls.get(tile + pair[0])
		if wall != null:
			var t := Art.tex(str(art["dir"]) + "/" + str(doc["files"][pair[1]]))
			if t != null:
				wall.tex = t
				wall.tex_low = null
				wall.queue_redraw()
				return true
	return false

## The tier's art settings (levels.json / town.json "art"); {} draws placeholders.
var art: Dictionary = {}
var _floor_tex: Dictionary = {}   # Vector2i -> Texture2D
var _decal_tex: Dictionary = {}   # Vector2i -> Texture2D
## Land tiles touching fluid or the void: the overlay drawn over the fluid / void tile.
var _edge_tex: Dictionary = {}    # Vector2i -> Texture2D
var _wall_tex: Array[Texture2D] = []
var _wall_low_tex: Array[Texture2D] = []
var _fluid_tex: Dictionary = {}   # Vector2i(x mod grid, y mod grid) -> Texture2D strip
var _fluid_frames := 1
var _fluid_fps := 6.0
var _fluid_frame := 0
var _void_tex: Array[Texture2D] = []
var _void_tiles: Array[Vector2i] = []

const FLOOR_ANCHOR := Vector2(32, 16)
const EDGE_BITS := { Vector2i(0, -1): 1, Vector2i(1, -1): 2, Vector2i(1, 0): 4, Vector2i(1, 1): 8,
	Vector2i(0, 1): 16, Vector2i(-1, 1): 32, Vector2i(-1, 0): 64, Vector2i(-1, -1): 128 }


## A stable number per tile, so a level looks the same every time it is built.
func _art_hash(tile: Vector2i, salt: int) -> int:
	return absi(hash([tile.x, tile.y, dlvl, salt]))


func _pick(list: Array[Texture2D], v: int) -> Texture2D:
	return null if list.is_empty() else list[v % list.size()]


func _textures(dir: String, files: Array) -> Array[Texture2D]:
	var result: Array[Texture2D] = []
	for f in files:
		var t := Art.tex(dir + "/" + str(f))
		if t != null:
			result.append(t)
	return result


## Picks every tile's floor image (weighted plain / worn / busy tiles, with
## the odd 2 x 2 feature), decals, wall images, and the shore and void-edge
## overlays (by which of the 8 neighbours are fluid / void).
## Town floors: floor_map letters pick another floor set for a tile (plating
## decks, dome decking) over the base set.
func _floor_overrides(tier: Dictionary, dir: String) -> void:
	var rows: Array = tier.get("floor_map", [])
	var sets: Dictionary = art.get("floor_overrides", {})
	if rows.is_empty() or sets.is_empty():
		return
	for key: String in sets:
		var doc: Variant = Art.json(dir + "/" + str(sets[key]))
		if not doc is Dictionary:
			continue
		var picks: Array[Texture2D] = []
		for e: Dictionary in doc["tiles"]:
			var t := Art.tex(dir + "/" + str(e["file"]))
			if t != null:
				picks.append(t)
		if picks.is_empty():
			continue
		for y in mini(rows.size(), size.y):
			for x in mini(str(rows[y]).length(), size.x):
				var tile := Vector2i(x, y)
				if str(rows[y])[x] == key and _floor_tex.has(tile):
					_floor_tex[tile] = _pick(picks, _art_hash(tile, 7))


func _prepare_art(tier: Dictionary) -> void:
	art = tier.get("art", {})
	if art.is_empty():
		return
	var dir: String = art["dir"]
	var walls: Variant = Art.json("%s/%s.json" % [dir, art.get("walls", "")])
	if walls is Dictionary:
		_wall_tex = _textures(dir, walls["files"])
	var low: Variant = Art.json("%s/%s.json" % [dir, art.get("walls_low", "")])
	if low is Dictionary:
		_wall_low_tex = _textures(dir, low["files"])
	var fs: Variant = Art.json(dir + "/" + str(art.get("floor_set", "")))
	if not fs is Dictionary:
		art = {}
		return
	var base_set := _floor_choices(dir, fs["tiles"])
	# Art research A2 (D1's room floors): some rooms get a second floor
	# material; corridors and the rest keep the tier's base floor.
	var zoned := {}
	var room_doc: Variant = Art.json(dir + "/" + str(art.get("room_floor", "")))
	if room_doc is Dictionary:
		var tiles: Array = room_doc.get("tiles", [])
		if tiles.is_empty():
			tiles = room_doc["files"].map(func(f: String) -> Dictionary: return { "file": f, "weight": 1, "kind": "worn" })
		# A set in a subfolder (labs floor_grating/) names its files from there.
		var room_path := str(art.get("room_floor", ""))
		var room_set := _floor_choices(dir + "/" + room_path.get_base_dir() if room_path.contains("/") else dir, tiles)
		for r: Rect2i in layout.rooms:
			if _art_hash(r.position, 11) % 100 >= int(art.get("room_floor_percent", 0)):
				continue
			for y in range(r.position.y, r.end.y):
				for x in range(r.position.x, r.end.x):
					if layout.get_tile(Vector2i(x, y)) == LevelLayout.Tile.FLOOR:
						zoned[Vector2i(x, y)] = room_set
						# A stop-gap colour for the room floor until its own art reads apart.
						if art.has("room_floor_modulate"):
							_tint[Vector2i(x, y)] = Color(art["room_floor_modulate"])
							_plate_tint[Vector2i(x, y)] = _tint[Vector2i(x, y)]
	for y in size.y:
		for x in size.x:
			var tile := Vector2i(x, y)
			if layout.is_walkable(tile) or layout.get_tile(tile) == LevelLayout.Tile.DOOR:
				_floor_tex[tile] = _pick_floor(tile, zoned.get(tile, base_set))
	_floor_overrides(tier, dir)
	var features: Array = fs.get("features", [])
	if not features.is_empty():
		for y in range(0, size.y - 1, 2):
			for x in range(0, size.x - 1, 2):
				var at := Vector2i(x, y)
				var cells := [at, at + Vector2i(1, 0), at + Vector2i(0, 1), at + Vector2i(1, 1)]
				if not cells.all(func(c: Vector2i) -> bool: return layout.get_tile(c) == LevelLayout.Tile.FLOOR and not zoned.has(c)):
					continue
				if _art_hash(at, 2) % 100 >= int(fs.get("feature_chance", 0)):
					continue
				var f: Dictionary = features[_art_hash(at, 4) % features.size()]
				for j in 2:
					for i in 2:
						var t := Art.tex(dir + "/" + str(f["files"]["g%d%d" % [i, j]]))
						if t != null:
							_floor_tex[at + Vector2i(i, j)] = t
	var decals: Variant = Art.json(dir + "/" + str(art.get("decals", "")))
	if decals is Dictionary:
		var list := _textures(dir, decals["files"].values())
		var percent := int(art.get("decal_percent", 0))
		for tile: Vector2i in _floor_tex:
			if layout.get_tile(tile) == LevelLayout.Tile.FLOOR and _art_hash(tile, 5) % 100 < percent:
				_decal_tex[tile] = _pick(list, _art_hash(tile, 6))
	var fluid: Variant = Art.json(dir + "/" + str(art.get("fluid", "")))
	if fluid is Dictionary:
		_fluid_frames = int(fluid.get("frames", 1))
		_fluid_fps = float(fluid.get("fps", 6))
		for key: String in fluid["files"]:
			_fluid_tex[Vector2i(int(key[1]), int(key[2]))] = Art.tex(dir + "/" + str(fluid["files"][key]))
		_edges(dir + "/" + str(art.get("banks", "")), LevelLayout.Tile.FLUID)
	var void_doc: Variant = Art.json(dir + "/" + str(art.get("void", "")))
	if void_doc is Dictionary:
		_void_tex = _textures(dir, void_doc["files"])
		for y in size.y:
			for x in size.x:
				if layout.get_tile(Vector2i(x, y)) == LevelLayout.Tile.VOID:
					_void_tiles.append(Vector2i(x, y))
		_edges(dir + "/" + str(art.get("void_edge", "")), LevelLayout.Tile.VOID)


## A floor set's tiles as [{ tex, kind }], each repeated `weight` times so a
## hash picks by weight.
func _floor_choices(dir: String, tiles: Array) -> Array:
	var out := []
	for e: Dictionary in tiles:
		var t := Art.tex(dir + "/" + str(e["file"]))
		if t != null:
			for i in int(e.get("weight", 1)):
				out.append({ "tex": t, "kind": str(e.get("kind", "plain")) })
	return out


## Art research A2 (D1 floor variety): a worn or busy variant doesn't repeat
## within two tiles of where it already lies (tiles are picked row by row, so
## only those above and to the left are known); a few re-rolls, then plain.
func _pick_floor(tile: Vector2i, choices: Array) -> Texture2D:
	if choices.is_empty():
		return null
	for attempt in 4:
		var c: Dictionary = choices[_art_hash(tile, 1 + attempt * 100) % choices.size()]
		if c["kind"] == "plain" or not _floor_near(tile, c["tex"]):
			return c["tex"]
	var plain := choices.filter(func(c: Dictionary) -> bool: return c["kind"] == "plain")
	if not plain.is_empty():
		return plain[_art_hash(tile, 3) % plain.size()]["tex"]
	return choices[_art_hash(tile, 1) % choices.size()]["tex"]


func _floor_near(tile: Vector2i, tex: Texture2D) -> bool:
	for dy in range(-2, 1):
		for dx in range(-2, 3):
			if dy == 0 and dx >= 0:
				break
			if _floor_tex.get(tile + Vector2i(dx, dy)) == tex:
				return true
	return false


## Shore / rim overlays for land tiles beside `kind` (brine_bank.json format).
func _edges(path: String, kind: LevelLayout.Tile) -> void:
	var doc: Variant = Art.json(path)
	if not doc is Dictionary:
		return
	var folder := path.get_base_dir()
	for tile: Vector2i in _floor_tex:
		if layout.get_tile(tile) == kind:
			continue
		var mask := 0
		for d: Vector2i in EDGE_BITS:
			if layout.get_tile(tile + d) == kind and in_bounds(tile + d):
				mask |= EDGE_BITS[d]
		if mask == 0:
			continue
		# A corner bit only counts when neither edge beside it is set.
		if mask & (4 | 1): mask &= ~2
		if mask & (4 | 16): mask &= ~8
		if mask & (16 | 64): mask &= ~32
		if mask & (64 | 1): mask &= ~128
		var files: Array = doc["by_mask"].get(str(mask), [])
		if not files.is_empty():
			_edge_tex[tile] = Art.tex(folder + "/" + str(files[_art_hash(tile, 7) % files.size()]))


var _splats: Dictionary = {}     # Vector2i -> [fx, variant]


## Blood on the floor where something died (fx splat_<blood>, one of its variants).
func add_splat(tile: Vector2i, blood: String) -> void:
	var f := Art.fx("splat_" + blood)
	if not f.is_empty() and layout.get_tile(tile) != LevelLayout.Tile.FLUID:
		_splats[tile] = [f, _art_hash(tile, 9) % int(f["frames"])]
		queue_redraw()


func _process(_delta: float) -> void:
	if _fluid_tex.is_empty():
		return
	var f := int(Time.get_ticks_msec() / 1000.0 * _fluid_fps) % maxi(_fluid_frames, 1)
	if f != _fluid_frame:
		_fluid_frame = f
		queue_redraw()


func _draw_fluid(tile: Vector2i, at: Vector2) -> void:
	var t: Texture2D = _fluid_tex.get(Vector2i(posmod(tile.x, 2), posmod(tile.y, 2)))
	if t != null:
		var glow := Color(0.2, 0.2, 0.2) if dim_ticks > 0 else Color.WHITE
		draw_texture_rect_region(t, Rect2(at, Vector2(64, 32)), Rect2(_fluid_frame * 64, 0, 64, 32), glow)


func _draw() -> void:
	if art.is_empty():
		_draw_placeholder_floor()
		return
	for tile in _void_tiles:
		draw_texture(_void_tex[_art_hash(tile, 8) % _void_tex.size()], Iso.to_world(tile) - FLOOR_ANCHOR)
	for tile: Vector2i in _shade:
		if _walls.has(tile):
			continue
		var at := Iso.to_world(tile) - FLOOR_ANCHOR
		if layout.get_tile(tile) == LevelLayout.Tile.FLUID:
			_draw_fluid(tile, at)
			continue
		var color := light_color(_shade[tile]) * glow_tint(tile)
		if _tint.has(tile):
			color *= _tint[tile]
		color.a = 1.0
		var edge: Texture2D = _edge_tex.get(tile)
		if edge != null:
			if not _fluid_tex.is_empty():
				_draw_fluid(tile, at)
			else:
				draw_texture(_void_tex[_art_hash(tile, 8) % _void_tex.size()], at)
			draw_texture(edge, at, color)
		else:
			var t: Texture2D = _floor_tex.get(tile)
			if t != null:
				draw_texture(t, at, color)
		var decal: Texture2D = _decal_tex.get(tile)
		if decal != null:
			draw_texture(decal, at, color)
		if _splats.has(tile):
			var s: Array = _splats[tile]
			Art.draw_fx(self, s[0], s[1], 0, Iso.to_world(tile), color)


func _draw_placeholder_floor() -> void:
	# One batched draw for the whole floor; a 1-pixel inset leaves dark seams.
	var points := PackedVector2Array()
	var colors := PackedColorArray()
	var indices := PackedInt32Array()
	var hw := Iso.TILE_W / 2.0 - 1.0
	var hh := Iso.TILE_H / 2.0 - 0.5
	for tile: Vector2i in _shade:
		if _walls.has(tile):
			continue
		var grime := 0.9 + float(hash(tile) % 16) / 100.0
		var color := floor_color * grime * light_color(_shade[tile]) * glow_tint(tile)
		if layout.get_tile(tile) == LevelLayout.Tile.FLUID:
			color = fluid_color * (0.75 + float(hash(tile) % 25) / 100.0)
		if _tint.has(tile):
			color *= _tint[tile]
		color.a = 1.0
		var c := Iso.to_world(tile)
		var i := points.size()
		points.append_array([c + Vector2(0, -hh), c + Vector2(hw, 0), c + Vector2(0, hh), c + Vector2(-hw, 0)])
		colors.append_array([color, color, color, color])
		indices.append_array([i, i + 1, i + 2, i, i + 2, i + 3])
	if not indices.is_empty():
		RenderingServer.canvas_item_add_triangle_array(get_canvas_item(), indices, points, colors)


## A sealed door was tried; the quest director decides if the player can open it.
func door_key_used(door: Door, player: Player) -> bool:
	return key_handler.is_valid() and key_handler.call(door, player)


## Unseals every sealed door of a set piece (SIGMA's lockdown lifting).
func unlock_set_piece(quest: String) -> void:
	if not set_pieces.has(quest):
		return
	for t in SetPieces.entrances(layout, set_pieces[quest]["room"]):
		var door := _fixtures.get(t) as Door
		if door != null and door.locked:
			door.locked = false
			door.queue_redraw()
