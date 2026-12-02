extends RefCounted
## Milestone 7, Tier 4 (the Dreaming Flesh): mirrored levels, the Dream
## Knights, Outer Hierophants and Spawn of the Sleeper, Varga on level 15,
## the Sleeper's Avatar behind three nerve clusters on level 16, the Last
## Marine's serum and the ending.

var runner


func _flesh(dlvl: int, ids: Array[String], seed_value := 71) -> Room:
	var tier := GameData.tier(dlvl)
	var layout := FleshGen.generate(tier, dlvl, GameRng.new(seed_value).derive("layout"))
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
	director.deepest = room.dlvl
	director.attach_level(room)
	player.picked_up.connect(director.on_picked_up)
	player.talked_to.connect(director.on_talked)
	return { "log": log, "player": player, "director": director }


func _boss(room: Room, quest: String, id: String) -> Monster:
	for m: Monster in room.set_pieces[quest]["monsters"]:
		if m.monster_id == id:
			return m
	return null


func test_levels_thirteen_to_sixteen_are_the_dreaming_flesh() -> void:
	for dlvl in [13, 14, 15, 16]:
		runner.check_eq(GameData.tier_id(dlvl), "dreaming_flesh", "level %d is the Dreaming Flesh" % dlvl)
	runner.check_eq(GameData.tier_id(17), "", "and there is nothing below 16")


func test_flesh_levels_are_mirrored_and_connected() -> void:
	for seed_value in [3, 71, 404]:
		var layout := FleshGen.generate(GameData.tier(13), 13, GameRng.new(seed_value))
		var s := layout.size
		var symmetric := true
		for y in s.y:
			for x in s.x:
				var t := Vector2i(x, y)
				if layout.is_walkable(t) != layout.is_walkable(Vector2i(s.x - 1 - x, y)) \
						or layout.is_walkable(t) != layout.is_walkable(Vector2i(x, s.y - 1 - y)):
					symmetric = false
		runner.check(symmetric, "seed %d: the level mirrors both ways (D1 Hell)" % seed_value)
		var reach := layout.reachable_from(layout.stairs_up)
		var all_reached := true
		for t in layout.floor_tiles():
			if not reach.has(t):
				all_reached = false
		runner.check(all_reached, "seed %d: every floor tile can be reached" % seed_value)
		runner.check(reach.has(layout.stairs_down), "seed %d: and so can the way down" % seed_value)
		var middle := layout.rooms[0]
		runner.check(middle.has_point(layout.size / 2), "seed %d: the first room is the middle chamber" % seed_value)


func test_faces_and_wrecks_on_the_upper_flesh() -> void:
	var room := _flesh(13, [])
	var faces := room.fixtures().filter(func(f: Fixture) -> bool: return f is WallFace)
	var wrecks := room.fixtures().filter(func(f: Fixture) -> bool: return f is Decor and f.kind == "swallowed")
	runner.check(faces.size() >= 4, "faces press out of the walls")
	runner.check(wrecks.size() >= 3, "Halcyon equipment lies half-swallowed")
	var said: Array[String] = []
	room.message.connect(func(t: String) -> void: said.append(t))
	var player := Player.new()
	player.setup(CharacterStats.new("marine"), GameRng.new(8))
	room.player = player
	var face: WallFace = faces[0]
	room.add_actor(player, room.nearest_beside(face.tile, face.tile))
	face._physics_process(0.05)
	runner.check(said.size() == 1 and said[0].begins_with("A face in the wall whispers"), "passing close, a face whispers a line from a log")
	face._physics_process(0.05)
	runner.check_eq(said.size(), 1, "only once")
	room.free()
	var deep := _flesh(15, [])
	runner.check(deep.fixtures().filter(func(f: Fixture) -> bool: return f is WallFace).is_empty(), "no faces below level 14")
	deep.free()


func test_tier4_families_live_at_their_d1_depths() -> void:
	var expected := { "dream_knight": "Black Knight", "outer_hierophant": "Counselor", "spawn_of_the_sleeper": "Succubus", "soul_eater_spawn": "Soul Burner" }
	for id: String in expected:
		runner.check_eq(GameData.monster(id)["d1"], expected[id], "%s has D1's %s numbers" % [id, expected[id]])
	var spawn := GameData.monster("spawn_of_the_sleeper")
	runner.check(spawn["missile"]["magic"] and spawn["missile"]["element"] == "void", "Spawn throw magic void stars (D1 BloodStar)")
	runner.check_eq(spawn["ai"], "goat_ranged", "with D1's AiRanged")
	var types := Population.choose_monster_types(15, GameRng.new(5))
	runner.check(types.any(func(id: String) -> bool: return GameData.monster(id)["family"] in ["dream_knights", "outer_hierophants", "sleeper_spawn"]),
		"level 15 is stocked from the Tier 4 families")


func test_varga_holds_level_fifteen_and_the_way_down() -> void:
	var room := _flesh(15, ["vargas_ritual"])
	var s := _setup(room, ["vargas_ritual"])
	var log: QuestLog = s["log"]
	runner.check(log.is_active("vargas_ritual"), "her quest starts on arrival")
	var varga := _boss(room, "vargas_ritual", "varga")
	runner.check(varga != null, "Varga is in her ritual chamber")
	runner.check(_boss(room, "vargas_ritual", "sister_open_eye") != null and _boss(room, "vargas_ritual", "sister_shut_eye") != null,
		"flanked by her two Spawn (D1 Red Vex and Black Jade)")
	runner.check_eq(varga.data["ai"], "counselor", "she fights as D1 Lazarus does (Counselor)")
	runner.check_eq(room.stairs_down.kind, Stairs.Kind.SEALED, "the way down is grown shut while she lives")
	varga.receive_damage(varga.life + 1.0, s["player"])
	runner.check(log.is_done("vargas_ritual"), "her death ends it")
	runner.check(s["director"].flag("varga_dead"), "and sets varga_dead")
	runner.check_eq(room.stairs_down.kind, Stairs.Kind.DOWN, "and opens the way down")
	room.free()


func test_the_avatar_waits_behind_three_nerve_clusters() -> void:
	var room := _flesh(16, ["sleepers_avatar"])
	var s := _setup(room, ["sleepers_avatar"])
	var log: QuestLog = s["log"]
	runner.check(room.stairs_down == null, "level 16 has no way down (D1)")
	runner.check(log.is_active("sleepers_avatar"), "the quest starts on arrival")
	var avatar := _boss(room, "sleepers_avatar", "avatar")
	runner.check(avatar != null and room.layout.rooms[0].has_point(avatar.tile), "the Avatar is in the middle chamber")
	var doors: Array[Door] = []
	for t in SetPieces.entrances(room.layout, room.layout.rooms[0]):
		var d := room.fixture_at(t) as Door
		if d != null:
			doors.append(d)
	runner.check(not doors.is_empty() and doors.all(func(d: Door) -> bool: return d.locked), "its chamber is sealed")
	var nerves: Array = room.fixtures().filter(func(f: Fixture) -> bool: return f is NerveCluster)
	runner.check_eq(nerves.size(), 3, "by three nerve clusters (D1's levers)")
	var player: Player = s["player"]
	nerves[0].interact(player)
	nerves[1].interact(player)
	runner.check(doors.all(func(d: Door) -> bool: return d.locked), "two torn out isn't enough")
	nerves[2].interact(player)
	runner.check(doors.all(func(d: Door) -> bool: return not d.locked), "the third opens it")
	var state := room.save_state()
	runner.check_eq(state["opened"].size(), 3, "torn clusters are saved")
	var ended := [false]
	s["director"].ending.connect(func() -> void: ended[0] = true)
	avatar.receive_damage(avatar.life + 1.0, player)
	runner.check(log.is_done("sleepers_avatar") and s["director"].flag("avatar_dead"), "killing it ends the quest")
	runner.check(ended[0], "and plays the ending")
	room.free()


func test_avatar_beam_and_stasis() -> void:
	var data := GameData.monster("avatar")
	runner.check_eq(int(data["life_max"]), 1666, "the Avatar has D1 Diablo's life")
	runner.check(data.get("stasis_immune", false), "Stasis can't hold it (GDD; D1 Diablo)")
	var room := _flesh(16, ["sleepers_avatar"])
	var s := _setup(room, ["sleepers_avatar"])
	var player: Player = s["player"]
	player.stats.clvl = 1
	var avatar := Monster.new()
	avatar.setup("avatar", GameRng.new(2))
	var spot := Vector2i(-1, -1)
	for d in Iso.DIRECTIONS:
		var t: Vector2i = player.tile + d * 3
		if room.is_passable(t) and room.occupant(t) == null and room.clear_shot(t, player.tile):
			spot = t
			break
	room.add_monster(avatar, spot)
	var hits := 0
	for i in 40:
		player.stats.life = player.stats.max_life()
		avatar._void_beam(player)
		if player.stats.life < player.stats.max_life():
			hits += 1
			runner.check(absf(player.stats.max_life() - player.stats.life - 40.0) < 0.01, "the beam hits for D1's fixed 40")
			break
	runner.check(hits > 0, "the void beam reaches the player across the room")
	room.free()


func test_last_marine_drinks_the_gold_seal() -> void:
	var lower := _flesh(15, ["gold_seal"])
	var serum := lower.ground_items().filter(func(n: GroundItem) -> bool: return n.item.base_id == "gold_seal")
	runner.check(not serum.is_empty(), "the Gold Seal serum lies on level 15")
	var serum_item: Item = serum[0].item
	lower.free()
	var tier := GameData.tier(8)
	var layout := LabGen.generate(tier, GameRng.new(9).derive("layout"))
	var pieces := SetPieces.plan(layout, ["last_marine"], GameRng.new(9).derive("set_pieces"))
	var room := Room.new()
	room.build(layout, tier, 8, GameRng.new(9))
	room.populate(GameRng.new(9).derive("population"), pieces)
	var s := _setup(room, ["last_marine"])
	var player: Player = s["player"]
	var log: QuestLog = s["log"]
	var marine := _boss(room, "last_marine", "last_marine")
	runner.check_eq(marine.talk_to(player), QuestLog.line("marine_1"), "he asks for the serum")
	player.inventory.auto_place(serum_item)
	var line := marine.talk_to(player)
	runner.check_eq(line, QuestLog.line("marine_3"), "given it, he thanks you")
	s["director"].on_talked(marine)
	runner.check(not marine.is_alive(), "and dies at last (D1 Lachdanan)")
	runner.check(log.is_done("last_marine"), "the quest is done")
	runner.check(player.inventory.all_items().filter(func(i: Item) -> bool: return i.base_id == "gold_seal").is_empty(), "the serum is used up")
	var helm := room.ground_items().filter(func(n: GroundItem) -> bool: return n.item.relic_id == "last_watch")
	runner.check(not helm.is_empty(), "he leaves his helmet (D1 Veil of Steel)")
	room.free()
