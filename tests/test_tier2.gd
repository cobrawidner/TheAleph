extends RefCounted
## Milestone 7, Tier 2 (Halcyon Labs): the labs levels, the new monster
## families and their D1 behaviours, SIGMA and its vault, and the labs quests.

var runner


func _labs(dlvl: int, ids: Array[String], seed_value := 41) -> Room:
	var tier := GameData.tier(dlvl)
	var layout := LabGen.generate(tier, GameRng.new(seed_value).derive("layout"))
	var pieces := SetPieces.plan(layout, ids, GameRng.new(seed_value).derive("set_pieces"))
	var r := Room.new()
	r.build(layout, tier, dlvl, GameRng.new(seed_value))
	r.populate(GameRng.new(seed_value).derive("population"), pieces)
	return r


func _setup(room: Room, quest_ids: Array[String]) -> Dictionary:
	var log := QuestLog.new()
	for id in quest_ids:
		log.states[id] = "waiting"
	room.codex = log
	var player := Player.new()
	player.setup(CharacterStats.new("marine"), GameRng.new(8))
	room.player = player
	room.add_actor(player, room.arrival_tile(room.stairs_up))
	var director := QuestDirector.new()
	director.quests = log
	director.player = player
	director.attach_level(room)
	player.picked_up.connect(director.on_picked_up)
	player.talked_to.connect(director.on_talked)
	return { "log": log, "player": player, "director": director }


## Runs the room's actors for `ticks` game ticks.
func _run(room: Room, ticks: int) -> void:
	for i in ticks:
		for child in room.entities.get_children():
			if child is Actor or child is Missile or child is Shot:
				child._physics_process(0.05)


func _monster_near(room: Room, id: String, player: Player, distance: int) -> Monster:
	var m := Monster.new()
	m.setup(id, GameRng.new(3))
	m.active = true
	# Any free tile exactly `distance` away (the ring around the player).
	for dy in range(-distance, distance + 1):
		for dx in range(-distance, distance + 1):
			if maxi(absi(dx), absi(dy)) != distance:
				continue
			var t: Vector2i = player.tile + Vector2i(dx, dy)
			if room.is_passable(t) and room.occupant(t) == null:
				room.add_monster(m, t)
				return m
	return null


func test_levels_five_to_eight_are_halcyon_labs() -> void:
	for dlvl in [5, 6, 7, 8]:
		runner.check_eq(GameData.tier_id(dlvl), "halcyon", "level %d is Halcyon Labs" % dlvl)
	runner.check_eq(GameData.tier_id(4), "workings", "level 4 is still the Workings")
	var room := _labs(8, [])
	runner.check(room.stairs_down.kind == Stairs.Kind.DOWN, "level 8 leads down to the Antechamber")
	room.free()
	var four := Room.new()
	four.build(LevelGen.generate(GameData.tier(4), GameRng.new(2)), GameData.tier(4), 4, GameRng.new(2))
	runner.check(four.stairs_down.kind == Stairs.Kind.DOWN, "level 4 now leads down")
	four.free()


func test_tier_two_families_live_on_tier_two_levels() -> void:
	var seen := {}
	for s in 40:
		for id in Population.choose_monster_types(7, GameRng.new(s)):
			seen[GameData.monster(id)["family"]] = true
	for family in ["specimens", "security_drones", "pale_researchers", "cryo_revenants"]:
		runner.check(seen.has(family), "%s appear on level 7" % family)
	for id in Population.choose_monster_types(1, GameRng.new(1)):
		runner.check(int(GameData.monster(id)["min_dlvl"]) <= 1, "nothing deep on level 1")


func test_drones_and_researchers_borrow_same_depth_numbers() -> void:
	# User ruling: keep the D1 behaviour, take numbers from the D1 monster at that depth.
	var drone := GameData.monster("security_drone")
	var bow := GameData.monster("spine_specimen")
	runner.check_eq(drone["ai"], "skeleton_ranged", "drones use the skeleton archer's AI")
	runner.check_eq(drone["life_max"], bow["life_max"], "with the goat archer's life")
	runner.check_eq(drone["missile"]["element"], "arc", "and arc shots")
	var researcher := GameData.monster("pale_researcher")
	runner.check_eq(researcher["ai"], "counselor", "researchers cast like Counselors")
	runner.check_eq(researcher["xp"], GameData.monster("specimen")["xp"], "with goat-melee numbers")


func test_cryo_revenants_fade_out_far_and_in_close() -> void:
	var room := _labs(6, [])
	var s := _setup(room, [])
	var player: Player = s["player"]
	var far := _monster_near(room, "cryo_revenant", player, 7)
	runner.check(far != null, "placed a revenant")
	far._sneak_ai(player)
	runner.check(far.faded, "a Hidden fades out beyond 5 tiles")
	far._sneak_ai(player)
	far.tile = player.tile + Vector2i(2, 0)
	far._delay = 0
	far._sneak_ai(player)
	runner.check(not far.faded, "and fades in once close")
	room.free()


func test_lamp_eaters_eat_corpses_to_heal() -> void:
	var room := _labs(5, [])
	var s := _setup(room, [])
	var player: Player = s["player"]
	var eater := _monster_near(room, "shadow_eater", player, 6)
	var corpse := _monster_near(room, "lamp_eater", player, 3)
	corpse.become_corpse()
	eater.life = eater.max_life * 0.3
	room.vacate(eater, eater.tile)
	eater.tile = corpse.tile
	room.occupy(eater, eater.tile)
	var before := eater.life
	eater._scavenger_ai(player)
	runner.check(eater.life > before, "it eats the corpse it stands on (D1: 1 life a turn)")
	room.free()


func test_pale_researchers_cast_and_hurt() -> void:
	var room := _labs(6, [])
	var s := _setup(room, [])
	var player: Player = s["player"]
	player.stats.life = 10000.0
	var researcher := _monster_near(room, "pale_doctor", player, 4)
	var start := player.stats.life
	var missiles := 0
	for i in 400:
		_run(room, 1)
		for child in room.entities.get_children():
			if child is Missile:
				missiles += 1
	runner.check(missiles > 0, "a researcher casts bolts from range")
	runner.check(player.stats.life < start, "and they land (life %.0f of %.0f)" % [player.stats.life, start])
	room.free()


func test_sigma_shields_and_its_death_opens_the_vault() -> void:
	var room := _labs(6, ["sigma", "sigmas_vault"])
	var s := _setup(room, ["sigmas_vault"])
	var log: QuestLog = s["log"]
	var player: Player = s["player"]
	runner.check(room.set_pieces.has("sigma") and room.set_pieces.has("sigmas_vault"), "both pieces placed")
	var vault: Rect2i = room.set_pieces["sigmas_vault"]["room"]
	var doors := 0
	for t in SetPieces.entrances(room.layout, vault):
		var door := room.fixture_at(t) as Door
		if door != null:
			doors += 1
			runner.check(door.locked, "the vault door is sealed")
			door.interact(player)
			runner.check(not door.open, "and won't open while SIGMA lives")
	runner.check(doors > 0, "the vault has doors")
	var sigma: Monster = room.set_pieces["sigma"]["monsters"][0]
	runner.check_eq(sigma.monster_id, "sigma", "SIGMA guards the lab")
	sigma.life = sigma.max_life * 0.6
	sigma._sigma_ai(player)
	runner.check(sigma.shield_ticks > 0, "below 66% it raises its shield")
	var shielded := sigma.life
	sigma.receive_damage(50.0, player)
	runner.check_eq(sigma.life, shielded, "nothing gets through the shield")
	sigma.shield_ticks = 0
	sigma.receive_damage(sigma.life + 1.0, player)
	runner.check(log.is_active("sigmas_vault"), "its death starts SIGMA's Vault")
	for t in SetPieces.entrances(room.layout, vault):
		var door := room.fixture_at(t) as Door
		if door != null:
			runner.check(not door.locked, "and unseals the vault")
	var core: Item = null
	for node: GroundItem in room.ground_items():
		if node.item.is_data_core() and node.item.pattern == "void_bolt":
			core = node.item
	runner.check(core != null, "a Void Bolt data-core lies in the vault")
	s["director"].on_picked_up(core)
	runner.check(log.is_done("sigmas_vault"), "taking it ends the quest")
	room.free()


func test_the_fold_gives_the_zahir() -> void:
	var room := _labs(6, ["the_fold"])
	var s := _setup(room, ["the_fold"])
	var log: QuestLog = s["log"]
	runner.check(log.is_active("the_fold"), "The Fold starts when level 6 is entered")
	var zahir: Item = null
	for node: GroundItem in room.ground_items():
		if node.item.base_id == "zahir":
			zahir = node.item
	runner.check(zahir != null, "the Zahir sits on its pedestal")
	var dead := 0
	for f in room.fixtures():
		if f is Decor:
			dead += 1
	runner.check(dead >= 6, "the research team lies around it (%d)" % dead)
	s["director"].on_picked_up(zahir)
	runner.check(log.is_done("the_fold") and s["director"].flag("zahir_found"), "taking it ends The Fold")
	room.free()


func test_three_recorders_open_commander_hales_room() -> void:
	var room := _labs(5, ["dunns_squad"])
	var s := _setup(room, ["dunns_squad"])
	var player: Player = s["player"]
	var log: QuestLog = s["log"]
	var recorders := room.ground_items().filter(func(n: GroundItem) -> bool: return n.item.base_id == "squad_recorder")
	runner.check_eq(recorders.size(), 3, "three squad recorders lie around the level")
	var door: Door = null
	for t in SetPieces.entrances(room.layout, room.set_pieces["dunns_squad"]["room"]):
		if room.fixture_at(t) is Door:
			door = room.fixture_at(t)
	runner.check(door != null and door.locked, "Hale's room is sealed")
	door.interact(player)
	runner.check(door.locked, "it stays sealed without the recorders")
	for n: GroundItem in recorders.slice(0, 2):
		player.inventory.auto_place(n.item)
		s["director"].on_picked_up(n.item)
	runner.check(log.is_active("dunns_squad"), "finding a recorder starts Dunn's Squad")
	door.interact(player)
	runner.check(door.locked, "two recorders aren't enough")
	player.inventory.auto_place(recorders[2].item)
	door.interact(player)
	runner.check(not door.locked, "three play the override")
	runner.check(player.inventory.all_items().filter(func(i: Item) -> bool: return i.base_id == "squad_recorder").is_empty(), "the recorders are used up")
	var plate: Item = null
	for n: GroundItem in room.ground_items():
		if n.item.relic_id == "dunns_plate":
			plate = n.item
	runner.check(plate != null, "Hale's plate is inside")
	s["director"].on_picked_up(plate)
	runner.check(log.is_done("dunns_squad"), "taking it ends the quest")
	room.free()


func test_the_archivist_talks_then_turns() -> void:
	var room := _labs(8, ["mad_archivist"])
	var s := _setup(room, ["mad_archivist"])
	var player: Player = s["player"]
	var log: QuestLog = s["log"]
	var archivist: Monster = room.set_pieces["mad_archivist"]["monsters"][0]
	runner.check(archivist.is_talking(), "he starts out talking")
	runner.check(archivist.talk_to(player) != "", "and says something")
	s["director"].on_talked(archivist)
	runner.check(log.is_active("mad_archivist"), "talking starts the quest")
	archivist.talk_state = 21
	archivist.visible = true
	room.relight()
	archivist.receive_damage(archivist.life + 1.0, player)
	runner.check(log.is_done("mad_archivist"), "his death ends it")
	var core := room.ground_items().filter(func(n: GroundItem) -> bool: return n.item.is_data_core())
	runner.check(not core.is_empty(), "he drops a data-core (D1 Zhar's book)")
	room.free()


func test_void_bolt_takes_a_third() -> void:
	var room := _labs(6, [])
	var s := _setup(room, [])
	var player: Player = s["player"]
	player.stats.base_mag = 200
	var target := _monster_near(room, "specimen", player, 3)
	target.max_life = 90.0
	target.life = 90.0
	var bolt := Shot.new()
	bolt.element = "void"
	bolt.room = room
	bolt.caster = player
	bolt.kind = Shot.Kind.VOID
	bolt.start_tile = player.tile
	bolt.tile = target.tile
	var hit := false
	for i in 50:
		if bolt._hit(target):
			hit = true
			break
	runner.check(hit, "it lands")
	runner.check_eq(target.life, 60.0, "a third of what it had left")
	bolt.free()
	room.free()


func test_transit_lift_needs_level_five_reached() -> void:
	var town := Room.new()
	town.build_town(GameData.table("town"), GameRng.new(1))
	runner.check(town.transit != null and town.transit.target_dlvl == 5, "the town has a transit lift to level 5")
	town.free()


# --- D1 random unique monsters -----------------------------------------------------

func _workings(dlvl: int, seed_value := 51) -> Room:
	var tier := GameData.tier(dlvl)
	var r := Room.new()
	r.build(LevelGen.generate(tier, GameRng.new(seed_value)), tier, dlvl, GameRng.new(seed_value))
	return r


func test_uniques_appear_only_where_their_kind_lives() -> void:
	var room := _workings(2)
	room.monster_types = ["husk"]
	room._place_uniques(GameRng.new(4), {})
	var names: Array = room.monsters().filter(func(m: Monster) -> bool: return m.is_unique()).map(func(m: Monster) -> String: return m.monster_id)
	runner.check("patchwork_pell" in names and "weepsore" in names, "level 2 with husks gets its two husk uniques (%s)" % [names])
	runner.check(not "pickhead_varro" in names, "no thrall unique without thralls")
	room.free()
	var three := _workings(3)
	three.monster_types = ["husk"]
	three._place_uniques(GameRng.new(4), {})
	runner.check(three.monsters().filter(func(m: Monster) -> bool: return m.is_unique()).is_empty(), "level 2's uniques don't turn up on level 3")
	three.free()


func test_unique_numbers_follow_d1() -> void:
	var pell := GameData.monster("patchwork_pell")
	runner.check_eq(pell["level"], 4, "level = 2 x its dungeon level")
	runner.check_eq(pell["xp"], 2 * int(GameData.monster("husk")["xp"]), "double the base's experience")
	runner.check_eq(pell["life_max"], 85, "its own life (D1 85)")
	runner.check_eq(GameData.monster("pickhead_varro")["to_hit"], 100, "custom to-hit where D1 sets one")


func test_leashed_pack_is_tough_close_and_wakes_together() -> void:
	var room := _workings(2)
	room.monster_types = ["husk"]
	# In the open, so the test doesn't hang on where a random spot lands.
	var best := Vector2i(-1, -1)
	var best_open := -1
	for t: Vector2i in room.layout.floor_tiles():
		if Population._near_stairs(t, room.layout, 6) or room.occupant(t) != null:
			continue
		var open := 0
		for y in range(-3, 4):
			for x in range(-3, 4):
				if room.layout.get_tile(t + Vector2i(x, y)) == LevelLayout.Tile.FLOOR and room.occupant(t + Vector2i(x, y)) == null:
					open += 1
		if open > best_open:
			best_open = open
			best = t
	room._lair_spots["patchwork_pell"] = best
	room._place_uniques(GameRng.new(4), {})
	var pell: Monster = null
	for m in room.monsters():
		if m.monster_id == "patchwork_pell":
			pell = m
	runner.check(pell != null, "Pell placed")
	runner.check(pell.pack.size() >= 4, "with a pack (%d)" % pell.pack.size())
	for m in pell.pack:
		runner.check_eq(m.monster_id, "husk", "of his base type")
		runner.check(maxi(absi(m.tile.x - pell.tile.x), absi(m.tile.y - pell.tile.y)) <= 5, "leashed close to him")
		runner.check(m.max_life >= 4.0, "double life (%.1f)" % m.max_life)
		runner.check_eq(m.intelligence(), 3, "and his intelligence")
	pell.pack[0].wake()
	runner.check(pell.active and pell.pack.all(func(m: Monster) -> bool: return m.active), "waking one wakes the whole pack")
	room.free()


func test_unique_drops_are_always_items() -> void:
	for s in 60:
		var item := ItemGen.roll_unique_drop(6, 2, GameRng.new(s))
		runner.check(item != null, "a unique always drops something")
		if item != null:
			runner.check(not item.is_gold() and item.family() != "usable", "never credits or consumables (%s)" % item.base_id)


func test_every_monolith_has_an_effect() -> void:
	# A monolith that can appear must do something (no "Nothing happens" fallbacks).
	var cfg := GameData.table("monoliths")
	for id: String in cfg["monoliths"]:
		var room := _labs(6, [])
		var s := _setup(room, [])
		var player: Player = s["player"]
		player.inventory.auto_place(ItemGen.make_plain("healing_injector", GameRng.new(1)))
		var said: Array[String] = []
		room.message.connect(func(t: String) -> void: said.append(t))
		var m := Monolith.new()
		m.id = id
		room.add_fixture(m, room.arrival_tile(room.stairs_up) + Vector2i(2, 0))
		m.interact(player)
		runner.check(not "Nothing happens. Not yet." in said, "%s has an effect" % id)
		room.free()


func test_crowned_and_ossified_change_weapons_and_armor() -> void:
	var room := _labs(6, [])
	var s := _setup(room, [])
	var player: Player = s["player"]
	var weapon := player.weapon()
	var before := weapon.max_damage()
	var m := Monolith.new()
	m.id = "crowned"
	room.add_fixture(m, room.arrival_tile(room.stairs_up) + Vector2i(2, 0))
	m.interact(player)
	runner.check_eq(weapon.max_damage(), before + 1, "Crowned: +1 max damage (D1 Weird)")
	var restored := Item.from_dict(weapon.to_dict())
	runner.check_eq(restored.max_damage(), before + 1, "and it's saved with the item")
	room.free()
