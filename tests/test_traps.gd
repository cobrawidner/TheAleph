extends RefCounted
## D1 traps: wall launchers wired to doors, chests and body bags, trapped
## chests, the Scout's trap sense and Disarm, their saving; and the light
## every unique carries.

var runner


func _level(dlvl: int, seed_value: int) -> Room:
	var tier := GameData.tier(dlvl)
	var rng := GameRng.new(seed_value)
	var layout: LevelLayout
	match str(tier.get("generator", "rooms")):
		"labs": layout = LabGen.generate(tier, rng.derive("layout"))
		"caves": layout = CaveGen.generate(tier, rng.derive("layout"))
		"flesh": layout = FleshGen.generate(tier, dlvl, rng.derive("layout"))
		_: layout = LevelGen.generate(tier, rng.derive("layout"))
	var r := Room.new()
	r.build(layout, tier, dlvl, rng)
	r.populate(rng.derive("population"))
	return r


func _player(r: Room, class_id := "marine") -> Player:
	var player := Player.new()
	player.setup(CharacterStats.new(class_id), GameRng.new(8))
	r.player = player
	r.add_actor(player, r.arrival_tile(r.stairs_up))
	return player


func _launchers(r: Room) -> Array:
	return r.fixtures().filter(func(f: Fixture) -> bool: return f is WallTrap)


## Steps every missile in flight until they're all gone (rooms aren't in the tree here).
func _fly(r: Room) -> void:
	for tick in 200:
		var flying := r.entities.get_children().filter(func(n: Node) -> bool: return n is Missile and not n.is_queued_for_deletion())
		if flying.is_empty():
			return
		for m: Missile in flying:
			m._physics_process(0.05)


## Moves the player onto a free tile beside `tile`.
func _stand_beside(r: Room, player: Player, tile: Vector2i) -> void:
	for d in Iso.DIRECTIONS:
		var t: Vector2i = tile + d
		if r.is_passable(t) and r.occupant(t) == null:
			r.vacate(player, player.tile)
			player.tile = t
			r.occupy(player, t)
			return


func test_d1_numbers() -> void:
	runner.check_eq([Traps.wall_trap_percent(1), Traps.wall_trap_percent(2), Traps.wall_trap_percent(5), Traps.wall_trap_percent(7), Traps.wall_trap_percent(12)],
		[10, 15, 20, 25, 25], "wall trap odds by level (AddObjTraps)")
	var rng := GameRng.new(5)
	var shallow := {}
	var deep := {}
	for i in 300:
		shallow[Traps.wall_trap_kind(2, rng)] = true
		deep[Traps.wall_trap_kind(8, rng)] = true
	runner.check_eq(shallow.keys(), ["arrow"], "levels 1-2 only shoot arrows")
	runner.check(deep.has("firebolt") and deep.has("lightning"), "level 8 adds firebolts and lightning")
	var labs := {}
	for i in 200:
		labs[Traps.chest_trap_kind(2, rng)] = true
	runner.check(not labs.has("nova"), "no nova chests in the labs (the Catacombs)")
	runner.check_eq(Traps.disarm_chance(30, 1), 55, "Disarm: 2 x Dex - 5 x level")
	runner.check_eq(Traps.hit_chance("arrow", 20, 3, 1), 84, "an arrow hits 100 - AC/2 - 2 x distance")
	runner.check_eq(Traps.hit_chance("firebolt", 0, 1, 1), 40, "anything else 40")
	runner.check_eq(Traps.hit_chance("arrow", 300, 3, 16), 30, "never under the level's floor")
	runner.check_eq(Traps.damage_range("arrow", 4, rng), Vector2(4, 8), "arrow trap damage: level to 2 x level")


func test_launchers_sit_in_line_with_their_trigger() -> void:
	var count := 0
	for seed_value in [3, 4, 5, 6]:
		var r := _level(3, seed_value)
		for trap: WallTrap in _launchers(r):
			count += 1
			var trigger := r.fixture_at(trap.trigger)
			runner.check(trigger != null and Traps.can_be_trapped(trigger) and trigger.trapped, "wired to a trapped door, chest or body bag")
			runner.check(r.is_wall(trap.tile), "set in a wall")
			var off := trap.trigger - trap.tile
			runner.check((off.x == 0 or off.y == 0) and maxi(off.x, off.y) > 1 and mini(off.x, off.y) >= 0, "behind it on -x or -y, more than a tile off")
		runner.check(r.fixtures().filter(func(f: Fixture) -> bool: return f.trap_kind != "").is_empty(), "no trapped chests in the Workings")
		r.free()
	runner.check(count > 0, "the Workings have wall traps (%d over 4 levels)" % count)


func test_tiers_follow_d1() -> void:
	var chests := 0
	for seed_value in [3, 4, 5, 6, 7, 8]:
		var r := _level(6, seed_value)
		chests += r.fixtures().filter(func(f: Fixture) -> bool: return f.trap_kind != "").size()
		r.free()
	runner.check(chests > 0, "the labs have trapped chests (%d over 6 levels)" % chests)
	var hell := _level(14, 3)
	runner.check(_launchers(hell).is_empty(), "no wall traps in the Flesh (D1's Hell)")
	hell.free()


func test_opening_springs_the_launcher_at_you() -> void:
	var r := _level(3, 4)
	var player := _player(r)
	var trap: WallTrap = _launchers(r)[0]
	var trigger := r.fixture_at(trap.trigger)
	_stand_beside(r, player, trigger.tile)
	trigger.interact(player)
	runner.check(trap.spent and not trigger.trapped, "it fires once and is spent")
	var flying := r.entities.get_children().filter(func(n: Node) -> bool: return n is Missile)
	runner.check_eq(flying.size(), 1, "one missile leaves the wall")
	_fly(r)
	# Ten more shots from the same wall: they must reach the hero, not die in their own wall.
	var before := player.stats.life
	for i in 10:
		Missile.launch_trap(r, "arrow", trap.tile, player.tile)
		_fly(r)
	runner.check(player.stats.life < before, "arrows from the wall reach and hurt the hero")
	r.free()


func test_trapped_chest_fires_from_itself() -> void:
	var r := _level(6, 3)
	var player := _player(r)
	var chest: LootContainer = null
	for f in r.fixtures():
		if f.trap_kind != "" and r.wall_trap_for(f) == null:
			chest = f
			break
	if chest == null:
		runner.check(false, "found a trapped chest")
		r.free()
		return
	_stand_beside(r, player, chest.tile)
	chest.interact(player)
	var flying := r.entities.get_children().filter(func(n: Node) -> bool: return n is Missile)
	runner.check(flying.size() >= 1 and flying[0].start_tile == chest.tile, "the chest itself fires")
	runner.check(chest.trap_kind == "" and not chest.trapped, "and is safe after")
	r.free()


func test_scout_senses_and_disarms() -> void:
	var r := _level(3, 4)
	var trap: WallTrap = _launchers(r)[0]
	var trigger := r.fixture_at(trap.trigger)
	var marine := _player(r)
	runner.check(not trigger.display_name().begins_with("Trapped"), "a Marine doesn't see the trap")
	r.remove_actor(marine)
	var scout := _player(r, "scout")
	runner.check(trigger.display_name().begins_with("Trapped") and trigger.shows_trapped(), "the Scout sees \"Trapped\"")
	r.relight()
	scout.stats.base_dex = 0
	runner.check(not r.try_disarm(trigger.tile, scout), "hopeless with no Dexterity")
	runner.check(trigger.trapped, "a failed Disarm changes nothing")
	scout.stats.base_dex = 200
	r._shade[trigger.tile] = 1.0
	runner.check(r.try_disarm(trigger.tile, scout), "a deft Scout disarms it")
	runner.check(trap.spent and not trigger.trapped and not trigger.display_name().begins_with("Trapped"), "the launcher is spent and the label gone")
	_stand_beside(r, scout, trigger.tile)
	trigger.interact(scout)
	runner.check(r.entities.get_children().filter(func(n: Node) -> bool: return n is Missile).is_empty(), "opening it fires nothing")
	var state := r.save_state()
	var at := trap.trigger
	r.free()
	var again := _level(3, 4)
	again.load_state(state)
	var restored := again.fixture_at(at)
	runner.check(not restored.trapped and again.wall_trap_for(restored).spent, "still disarmed after a reload")
	again.free()


func test_uniques_carry_a_light() -> void:
	# Somewhere the hero can see past the lamp: a dark floor tile in sight 11-15 tiles off.
	for seed_value in [4, 5, 6, 7, 8, 9]:
		var r := _level(3, seed_value)
		var player := _player(r)
		r.relight()
		var spot := Vector2i(-1, -1)
		for t in r.layout.floor_tiles():
			var d := maxi(absi(t.x - player.tile.x), absi(t.y - player.tile.y))
			if d >= 11 and d <= 15 and r.shade_at(t) == 0.0 and r.occupant(t) == null and r.fixture_at(t) == null 					and r._has_line_of_sight(player.tile, t):
				spot = t
				break
		if spot == Vector2i(-1, -1):
			r.free()
			continue
		var boss := Monster.new()
		boss.setup("snipjaw", GameRng.new(2))
		r.add_monster(boss, spot)
		r._physics_process(0.05)
		runner.check(r.shade_at(spot) > 0.0, "a unique lights its own tile out past the lamp")
		boss.become_corpse()
		r._physics_process(0.05)
		runner.check_eq(r.shade_at(spot), 0.0, "and the light goes out when it dies")
		r.free()
		return
	runner.check(false, "found a dark tile in sight")


func test_levels_have_lamps_half_dead() -> void:
	# Art research L2 (D1's 5-10 Cathedral lamps): every tier gets a few fixed
	# lamps against a back wall, about half dead; a lit one lights its tile.
	var total := 0
	var lit := 0
	var report := []
	for dlvl in [1, 3, 5, 7, 9, 11, 13, 15]:
		for seed_value in [11, 12, 13]:
			var r := _level(dlvl, seed_value)
			var n := 0
			for t: Vector2i in r._fixtures:
				var f: Fixture = r._fixtures[t]
				if f is Decor and f.kind == "level_lamp":
					n += 1
					var lamp_tier: Dictionary = GameData.table("levels")["level_lamps"]["tiers"][GameData.tier_id(dlvl)]
					runner.check(f.is_solid() == bool(lamp_tier.get("solid", true)), "a floor lamp stands in the way; a wall lamp doesn't")
					var walled := r.layout.get_tile(t + Vector2i(0, -1)) == LevelLayout.Tile.WALL  or r.layout.get_tile(t + Vector2i(-1, 0)) == LevelLayout.Tile.WALL
					runner.check(walled, "against a back wall")
					if f.lit:
						lit += 1
						runner.check(r._ambient_shade().get(t, 0.0) >= 0.99, "a lit lamp lights its own tile")
			report.append("%d:%d" % [dlvl, n])
			total += n
			r.free()
	print("  lamps per level ", " ".join(report))
	runner.check(total >= 24 * 3, "about 4-8 lamps a level (%d over 24 levels)" % total)
	runner.check(lit > total / 4 and lit < total * 3 / 4, "about half lit (%d of %d)" % [lit, total])


func test_every_lit_spell_lights_its_way() -> void:
	# Conduit, Thermal Wave, Threshold, Pulse, a lance and a monster's fire bolt
	# each put a light in the room while they last, and it goes with them.
	var r := _level(3, 4)
	var player := _player(r, "psion")
	r.relight()
	var toward := player.tile + Vector2i(4, 0)
	var casts: Array[Callable] = [
		func() -> void: ConduitBolt.new().start(r, player, toward, 5),
		func() -> void: ThermalWave.new().start(r, player, toward, 5),
		func() -> void:
			var spot := ThresholdWall.find_spot(r, player.tile, toward)
			if spot != Vector2i(-1, -1):
				ThresholdWall.new().start(r, player, spot, 5),
		func() -> void: PulseBurst.new().start(r, player, 5),
		func() -> void: Shot.new().launch(r, player, Shot.Kind.LANCE, toward, Patterns.bolt_speed(5)),
		func() -> void:
			var caster := Monster.new()
			caster.setup("pale_researcher", GameRng.new(3))
			var m := Missile.new()
			m.room = r
			m.launch(r, caster, player.tile)
			caster.free(),
	]
	for i in casts.size():
		casts[i].call()
		var lit := false
		for tick in 1200:  # Threshold burns 10 x (level + 1) x 16 ticks
			for n in r.entities.get_children():
				if n.is_in_group(Room.MOVING_LIGHT) and not n.is_queued_for_deletion():
					n._physics_process(0.05)
			for n in r.entities.get_children():
				if n.is_queued_for_deletion():
					r.entities.remove_child(n)
					n.free()
			r._physics_process(0.05)
			lit = lit or not r._moving.is_empty()
			if r._moving.is_empty() and lit:
				break
		runner.check(lit, "spell %d lights the room" % i)
		runner.check(r._moving.is_empty(), "and its light goes when it does (%d)" % i)
	r.free()


func test_spells_carry_a_light() -> void:
	# D1 missile lights: a burst out past the lamp lights the dark around it,
	# tinted its colour, and dies away to nothing.
	for seed_value in [4, 5, 6, 7, 8, 9]:
		var r := _level(3, seed_value)
		var player := _player(r)
		r.relight()
		var spot := Vector2i(-1, -1)
		for t in r.layout.floor_tiles():
			var d := maxi(absi(t.x - player.tile.x), absi(t.y - player.tile.y))
			if d >= 11 and d <= 15 and r.shade_at(t) == 0.0 and r._has_line_of_sight(player.tile, t):
				spot = t
				break
		if spot == Vector2i(-1, -1):
			r.free()
			continue
		LightFlash.burst(r, spot, 8, Color(1.0, 0.45, 0.12), 4)
		r._physics_process(0.05)
		runner.check(r.shade_at(spot) > 0.0, "a burst lights its tile out past the lamp")
		var tint := r.glow_tint(spot)
		runner.check(tint.r > tint.b, "in its own colour")
		for n in r.entities.get_children():
			if n is LightFlash:
				r.entities.remove_child(n)
				n.free()
		r._physics_process(0.05)
		runner.check_eq(r.shade_at(spot), 0.0, "and the light goes when it does")
		r.free()
		return
	runner.check(false, "found a dark tile in sight")


func test_themed_rooms_follow_their_rules() -> void:
	# Art research A1 (D1's themed rooms): plain rooms are sometimes dressed
	# as a tier's theme; each kind keeps to its tiers, depth and once-a-level rule.
	var themes: Dictionary = GameData.table("levels")["themes"]["kinds"]
	var seen := {}
	var total := 0
	for dlvl in [1, 2, 3, 5, 6, 7, 9, 10, 11, 13, 14, 15]:
		for seed_value in [21, 22, 23, 24]:
			var r := _level(dlvl, seed_value)
			var count := {}
			for t: Dictionary in r.themed_rooms:
				var k: String = t["kind"]
				var rule: Dictionary = themes[k]
				count[k] = int(count.get(k, 0)) + 1
				seen[k] = true
				total += 1
				runner.check(GameData.tier_id(dlvl) in rule["tiers"], "%s belongs on %s" % [k, GameData.tier_id(dlvl)])
				runner.check(dlvl >= int(rule.get("min_dlvl", 1)), "%s not above dlvl %d" % [k, int(rule.get("min_dlvl", 1))])
				if rule.get("one_per_level", false):
					runner.check(count[k] <= 1, "one %s a level" % k)
				var cap := int(rule.get("max_guards", GameData.table("levels")["themes"]["max_guards"]))
				if cap >= 0:
					runner.check(int(t["guards"]) <= cap, "%s keeps to %d guards (%d)" % [k, cap, int(t["guards"])])
			r.free()
	print("  theme kinds seen ", " ".join(seen.keys()))
	runner.check(total >= 24, "themed rooms are common (%d over 48 levels)" % total)
	runner.check(seen.size() >= 7, "most kinds turn up (%d)" % seen.size())


func test_rack_and_locker_give_one_good_piece() -> void:
	var r := _level(5, 31)
	var p := _player(r)
	for kind in ["suit_rack", "weapon_locker"]:
		var box := LootContainer.new()
		box.kind = kind
		box.tile = p.tile + Vector2i(1, 0)
		box.seed_value = 7
		var before := _ground_items(r).size()
		r.open_container(box, p)
		var items := _ground_items(r)
		runner.check_eq(items.size(), before + 1, "%s gives one item" % kind)
		var item: Item = items[-1].item
		var fams: Array = ["suit"] if kind == "suit_rack" else ["blade", "breaker", "cutter", "firearm"]
		runner.check(item.family() in fams, "%s gives %s (got %s)" % [kind, fams, item.family()])
		runner.check(item.quality != Item.Quality.NORMAL, "and it's magic or better")
		box.free()
	r.free()


func test_loading_a_level_does_not_double_its_drops() -> void:
	# A themed room's treasure is dropped while the level is made; loading the
	# saved level must replace those drops, not add to them.
	for dlvl in [3, 6, 10, 14]:
		var r := _level(dlvl, 41)
		var state := r.save_state()
		var n := _ground_items(r).size()
		var again := _level(dlvl, 41)
		again.load_state(state)
		runner.check_eq(_ground_items(again).size(), n, "dlvl %d keeps %d ground items" % [dlvl, n])
		r.free()
		again.free()


func _ground_items(r: Room) -> Array:
	var out := []
	for c in r.entities.get_children():
		if c is GroundItem and not c.is_queued_for_deletion():
			out.append(c)
	return out


func test_floor_variants_dont_cluster() -> void:
	# Art research A2: a worn or busy floor variant never lies within two
	# tiles of itself; some Workings rooms are plated while corridors stay rock.
	var plated := 0
	for dlvl in [1, 3, 5, 9, 13]:
		var r := _level(dlvl, 51)
		var worn := {}
		var dir: String = r.art["dir"]
		var fs: Dictionary = Art.json(dir + "/" + str(r.art["floor_set"]))
		for e: Dictionary in fs["tiles"]:
			if e["kind"] != "plain":
				worn[Art.tex(dir + "/" + str(e["file"]))] = true
		var bad := 0
		for tile: Vector2i in r._floor_tex:
			var t: Texture2D = r._floor_tex[tile]
			if not worn.has(t):
				continue
			for dy in range(-2, 3):
				for dx in range(-2, 3):
					if (dx != 0 or dy != 0) and r._floor_tex.get(tile + Vector2i(dx, dy)) == t:
						bad += 1
		runner.check_eq(bad, 0, "dlvl %d: no worn variant repeats within 2 tiles" % dlvl)
		if r.art.has("room_floor"):
			var plates := {}
			var room_path := str(r.art["room_floor"])
			var room_dir: String = dir + "/" + room_path.get_base_dir() if room_path.contains("/") else dir
			for f: String in Art.json(dir + "/" + room_path)["files"]:
				plates[Art.tex(room_dir + "/" + f)] = true
			for tile: Vector2i in r._floor_tex:
				if plates.has(r._floor_tex[tile]):
					plated += 1
					runner.check(r.layout.rooms.any(func(rect: Rect2i) -> bool: return rect.has_point(tile)), "plating only inside rooms")
		r.free()
	runner.check(plated > 0, "some Workings rooms are plated (%d tiles)" % plated)


func test_cold_pyres_and_kneelers_face_their_wall() -> void:
	# Art director 2026-12-05: about one pyre in three is the burnt-out one (no light, no
	# flank); the ring is upright tablets; a kneeling husk against the north-east wall
	# takes the mirrored art, so every kneeler faces the wall it kneels at.
	var pyres := 0
	var cold := 0
	var kneelers := 0
	for seed_value in range(40):
		for dlvl in [1, 10]:
			var tier := GameData.tier(dlvl)
			var lrng := GameRng.new(500 + seed_value)
			var layout: LevelLayout = CaveGen.generate(tier, lrng.derive("layout")) if dlvl == 10 \
				else LevelGen.generate(tier, lrng.derive("layout"))
			var themes := Population.plan_themes(layout, GameData.tier_id(dlvl), dlvl, layout.rooms,
				GameRng.new(seed_value), {})
			for t: Dictionary in themes:
				var props: Array = t.get("props", [])
				if t["kind"] == "pyre":
					pyres += 1
					var burnt := props.any(func(p: Dictionary) -> bool: return p["prop"] == "caves/props:pyre_burnt")
					var lit := props.any(func(p: Dictionary) -> bool: return p["prop"] == "caves/props:pyre")
					if burnt:
						cold += 1
						runner.check(t["lights"].is_empty(), "a cold pyre gives no light")
					runner.check(not (burnt and lit), "one pyre or the other")
					runner.check(not props.any(func(p: Dictionary) -> bool: return p["prop"] == "caves/props:tablet_fallen"),
						"the ring stands upright")
				elif t["kind"] == "husk_shrine":
					for p: Dictionary in props:
						if not str(p["prop"]).contains("husk_kneel"):
							continue
						kneelers += 1
						var nw := layout.get_tile(p["tile"] + Vector2i(-1, 0)) == LevelLayout.Tile.WALL
						runner.check(str(p["prop"]).ends_with("_r") != nw, "kneeler at %s faces its wall" % p["tile"])
	print("  pyres %d (cold %d), kneelers %d" % [pyres, cold, kneelers])
	runner.check(pyres >= 6, "pyres turn up (%d)" % pyres)
	runner.check(cold >= 1 and cold < pyres, "some pyres are cold, not all (%d of %d)" % [cold, pyres])
	runner.check(kneelers >= 8, "kneelers turn up (%d)" % kneelers)


func test_archive_desks_have_art() -> void:
	# 2026-12-05: the desk entries lived only in the game copy of labs props.json, and a
	# copy_art run from art/concepts dropped them, so the consoles drew as bare boxes.
	for id in ["archive_desk", "archive_desk_off"]:
		runner.check(not Art.prop("world/labs/props", id).is_empty(), "%s has its art" % id)
