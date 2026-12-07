extends RefCounted
## Milestone 7, Tier 3 (the Antechamber): cave levels, glowing fluid, the
## Choir Acolytes, Deep Ones and Geometry Wraiths, the Choirmaster and the
## Antechamber quests.

var runner


func _caves(dlvl: int, ids: Array[String], seed_value := 61) -> Room:
	var tier := GameData.tier(dlvl)
	var layout := CaveGen.generate(tier, GameRng.new(seed_value).derive("layout"))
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


func _monster_near(room: Room, id: String, player: Player, distance: int) -> Monster:
	var m := Monster.new()
	m.setup(id, GameRng.new(3))
	m.active = true
	for d in Iso.DIRECTIONS:
		var ok := true
		for k in range(1, distance + 1):
			var t: Vector2i = player.tile + d * k
			if not room.is_passable(t) or room.occupant(t) != null:
				ok = false
		if ok:
			room.add_monster(m, player.tile + d * distance)
			return m
	return null


func _npc(id: String) -> Townsperson:
	var t := Townsperson.new()
	t.data = { "id": id, "name": id, "role": id, "color": "#808080", "greeting": "..." }
	return t


func test_levels_nine_to_twelve_are_the_antechamber() -> void:
	for dlvl in [9, 10, 11, 12]:
		runner.check_eq(GameData.tier_id(dlvl), "antechamber", "level %d is the Antechamber" % dlvl)
	var room := _caves(12, [])
	runner.check(room.stairs_down.kind == Stairs.Kind.DOWN, "level 12 leads down into the Dreaming Flesh")
	room.free()


func test_fluid_glows_blocks_feet_not_sight() -> void:
	var room := _caves(9, [])
	var fluid := Vector2i(-1, -1)
	for y in room.size.y:
		for x in room.size.x:
			if room.is_fluid(Vector2i(x, y)):
				fluid = Vector2i(x, y)
	if fluid == Vector2i(-1, -1):
		room.free()
		return
	runner.check(not room.is_passable(fluid), "fluid can't be walked")
	runner.check(not room.is_opaque(fluid), "but doesn't block sight or shots")
	runner.check(room._ambient_shade().get(fluid, 0.0) > 0.0, "and lights itself (a fixed light)")
	room.free()


func test_choir_acolytes_kneel_as_stone_until_close() -> void:
	var room := _caves(10, [])
	var s := _setup(room, [])
	var player: Player = s["player"]
	var acolyte := _monster_near(room, "choir_penitent", player, 6)
	runner.check(acolyte != null and acolyte.stone, "an Acolyte starts as stone (D1 gargoyle)")
	acolyte._gargoyle_ai(player)
	runner.check(acolyte.stone, "and stays stone while you're far")
	room.vacate(acolyte, acolyte.tile)
	acolyte.tile = player.tile + Vector2i(1, 0) if room.is_passable(player.tile + Vector2i(1, 0)) else acolyte.tile
	room.occupy(acolyte, acolyte.tile)
	acolyte._gargoyle_ai(player)
	if Iso.is_adjacent(acolyte.tile, player.tile):
		runner.check(not acolyte.stone, "it wakes when you come close")
	acolyte.stone = true
	acolyte.healing_stone = true
	acolyte._heal_step = 5.0
	acolyte.life = 10.0
	acolyte._gargoyle_ai(player)
	runner.check(acolyte.life > 10.0, "as stone it heals")
	room.free()


func test_wraith_charge_slams_and_knocks_back() -> void:
	var room := _caves(10, [])
	var s := _setup(room, [])
	var player: Player = s["player"]
	player.stats.life = 1000.0
	for m in room.monsters():
		room.vacate(m, m.tile)
		m.queue_free()
		room.entities.remove_child(m)
	var wraith := _monster_near(room, "geometry_wraith", player, 6)
	if wraith == null:
		room.free()
		return
	var start := player.tile
	var life := player.stats.life
	# From 5+ tiles with a clear run, D1's rhino charges 43% of the time it decides.
	var charged := false
	var spot := wraith.tile
	for i in 200:
		# It may walk in instead of charging; put it back at range for the next decision.
		if wraith.tile != spot:
			room.vacate(wraith, wraith.tile)
			wraith.place(room, spot)
		wraith._goal = "normal"
		wraith._rhino_ai(player)
		if wraith._charging:
			charged = true
			break
	runner.check(charged, "a Wraith charges from range (D1 Rhino)")
	for i in 200:
		for c in room.entities.get_children():
			if c is Actor:
				c._physics_process(0.05)
		if player.stats.life < life:
			break
	runner.check(player.stats.life < life, "the slam lands")
	runner.check(player.tile != start or not room.is_passable(start + (start - wraith.tile).sign()), "and knocks the player back")
	room.free()


func test_choirmaster_always_holds_level_eleven() -> void:
	var room := _caves(11, ["choirmaster"])
	runner.check(room.set_pieces.has("choirmaster"), "his throne room is placed")
	var boss: Monster = room.set_pieces["choirmaster"]["monsters"][0]
	runner.check_eq(boss.monster_id, "choirmaster", "the Choirmaster sits in it")
	runner.check(room.set_pieces["choirmaster"]["monsters"].size() > 3, "with his guard")
	room.free()
	var hall := _caves(11, ["choirmasters_hall"])
	var s := _setup(hall, ["choirmasters_hall"])
	var log: QuestLog = s["log"]
	runner.check(log.is_active("choirmasters_hall"), "his quest starts on arrival")
	var relic := hall.ground_items().filter(func(n: GroundItem) -> bool: return n.item.relic_id == "hymnal_edge")
	runner.check(not relic.is_empty(), "the hall holds the quest relic")
	var gold := hall.ground_items().filter(func(n: GroundItem) -> bool: return n.item.is_gold())
	runner.check(not gold.is_empty(), "and credits")
	var choir: Monster = hall.set_pieces["choirmasters_hall"]["monsters"][0]
	choir.receive_damage(choir.life + 1.0, s["player"])
	runner.check(log.is_done("choirmasters_hall"), "his death ends it")
	hall.free()


func test_cranes_request_runs_through_reyes() -> void:
	var room := _caves(9, ["cranes_request"])
	var s := _setup(room, ["cranes_request"])
	var player: Player = s["player"]
	var director: QuestDirector = s["director"]
	var log: QuestLog = s["log"]
	runner.check_eq(director.on_talk(_npc("crane")), QuestLog.line("crane_fungus"), "Crane asks for the fungus")
	var sample := room.ground_items().filter(func(n: GroundItem) -> bool: return n.item.base_id == "fungal_sample")
	runner.check(not sample.is_empty(), "the fungus grows on level 9")
	player.inventory.auto_place(sample[0].item)
	runner.check_eq(director.on_talk(_npc("crane")), QuestLog.line("crane_fungus_done"), "then wants a gland")
	var acolyte := Monster.new()
	acolyte.setup("choir_acolyte", GameRng.new(1))
	room.add_monster(acolyte, room.arrival_tile(room.stairs_up) + Vector2i(2, 2))
	acolyte.receive_damage(acolyte.life + 1.0, player)
	var gland := room.ground_items().filter(func(n: GroundItem) -> bool: return n.item.base_id == "choir_gland")
	runner.check(not gland.is_empty(), "the next Acolyte killed drops one (D1's brain)")
	player.inventory.auto_place(gland[0].item)
	runner.check_eq(director.on_talk(_npc("medic")), QuestLog.line("reyes_gland"), "Reyes makes the serum")
	runner.check(log.is_done("cranes_request"), "and the quest is done")
	var serum := player.inventory.all_items().filter(func(i: Item) -> bool: return i.base_id == "clear_serum")
	runner.check(not serum.is_empty(), "with a clear serum (D1 Spectral Elixir) in the pack")
	var before := player.stats.base_stat("str")
	player.use_item(serum[0])
	runner.check_eq(player.stats.base_stat("str"), before + 3, "+3 to every attribute")
	room.free()


func test_forge_coil_for_bram() -> void:
	var room := _caves(10, ["forge_coil"])
	var s := _setup(room, ["forge_coil"])
	var player: Player = s["player"]
	var director: QuestDirector = s["director"]
	runner.check_eq(director.on_talk(_npc("fabricator")), QuestLog.line("bram_coil"), "Bram asks for the coil")
	var coil := room.ground_items().filter(func(n: GroundItem) -> bool: return n.item.base_id == "power_coil")
	runner.check(not coil.is_empty(), "the coil is on level 10")
	player.inventory.auto_place(coil[0].item)
	runner.check_eq(director.on_talk(_npc("fabricator")), QuestLog.line("bram_coil_done"), "and makes a blade of it")
	runner.check(player.inventory.all_items().any(func(i: Item) -> bool: return i.relic_id == "brams_edge"), "Bram's Edge (D1 Griswold's Edge)")
	room.free()


func test_the_threshold_notices_you() -> void:
	var room := _caves(12, [])
	var s := _setup(room, [])
	var player: Player = s["player"]
	var director: QuestDirector = s["director"]
	room.vacate(player, player.tile)
	player.tile = room.arrival_tile(room.stairs_down)
	room.occupy(player, player.tile)
	director.tick(room)
	runner.check(director.flag("t3_complete"), "reaching the wall of tissue sets t3_complete")
	runner.check(room.dim_ticks > 0, "and every light dims")
	room.free()
