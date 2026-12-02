extends RefCounted
## Milestone 6: D1 quest groups, set pieces, the Workings bosses and quests,
## talking monsters, rewards, relics and monoliths.

var runner


func _level(quests: Array[String], seed_value := 31) -> Room:
	var tier: Dictionary = GameData.table("levels")["tiers"]["workings"]
	var layout := LevelGen.generate(tier, GameRng.new(seed_value).derive("layout"))
	var pieces := SetPieces.plan(layout, quests, GameRng.new(seed_value).derive("set_pieces"))
	var r := Room.new()
	r.build(layout, tier, 2, GameRng.new(seed_value))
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


func _town_npc(id: String) -> Townsperson:
	var t := Townsperson.new()
	t.data = { "id": id, "name": id, "role": id, "color": "#808080", "greeting": "..." }
	return t


func test_d1_quest_groups() -> void:
	var foreman := 0
	for s in 200:
		var log := QuestLog.new()
		log.roll(GameRng.new(s))
		runner.check(log.is_available("foreman") != log.is_available("feed_line"), "the Foreman or Feed Line, never both")
		var tier_two := ["quartermaster", "canteen_sign", "weak_one"].filter(func(q: String) -> bool: return log.is_available(q))
		runner.check_eq(tier_two.size(), 2, "two of the Quartermaster, the sign and the Weak One")
		runner.check(log.is_available("sleepers_avatar") and log.is_available("vargas_ritual"), "story quests always run")
		if log.is_available("foreman"):
			foreman += 1
	runner.check(foreman > 70 and foreman < 130, "the Foreman about half the time (%d of 200)" % foreman)


func test_quartermaster_room_is_closed_off() -> void:
	var room := _level(["quartermaster"])
	runner.check(room.set_pieces.has("quartermaster"), "set piece placed")
	var piece: Dictionary = room.set_pieces["quartermaster"]
	var r: Rect2i = piece["room"]
	runner.check(not r.grow(1).has_point(room.layout.stairs_up) and not r.grow(1).has_point(room.layout.stairs_down), "no stairs inside")
	var ins := SetPieces.entrances(room.layout, r)
	runner.check(not ins.is_empty(), "the room has a way in")
	for t in ins:
		runner.check(room.layout.get_tile(t) == LevelLayout.Tile.DOOR, "every way in is a door (%s)" % t)
	var boss: Monster = piece["monsters"][0]
	runner.check_eq(boss.monster_id, "quartermaster", "the Quartermaster waits inside")
	runner.check_eq(boss.level(), 6, "D1 Butcher level: 1 + 5")
	runner.check_eq(boss.max_life, 110.0, "220 life, halved for single player")
	for m in room.monsters():
		if m != boss:
			runner.check(not r.grow(1).has_point(m.tile), "no other monster starts in his room")
	room.free()


func test_killing_the_quartermaster_finishes_and_drops_his_relic() -> void:
	var room := _level(["quartermaster"])
	var s := _setup(room, ["quartermaster"])
	var log: QuestLog = s["log"]
	log.start("quartermaster")
	var boss: Monster = room.set_pieces["quartermaster"]["monsters"][0]
	var spot := boss.tile
	boss.receive_damage(9999, s["player"])
	runner.check(log.is_done("quartermaster"), "quest done")
	var drop := room.ground_item_at_tile(spot)
	if drop == null:
		for d in Iso.DIRECTIONS:
			drop = room.ground_item_at_tile(spot + d) if drop == null else drop
	runner.check(drop != null and drop.item.relic_id == "last_ration", "dropped The Last Ration")
	runner.check(drop != null and drop.item.needs_identify(), "unidentified, like D1 uniques")
	room.free()


func test_foreman_raises_husks() -> void:
	var room := _level(["foreman"], 44)
	var s := _setup(room, ["foreman"])
	var foreman: Monster = room.set_pieces["foreman"]["monsters"][0]
	foreman.active = true
	var before := room.monsters().size()
	# Stand a few tiles off in his line of sight, out of reach.
	var player: Player = s["player"]
	var spot := Vector2i(-1, -1)
	for dy in range(-5, 6):
		for dx in range(-5, 6):
			var t := foreman.tile + Vector2i(dx, dy)
			var d := maxi(absi(dx), absi(dy))
			if spot.x < 0 and d >= 3 and room.is_passable(t) and room.occupant(t) == null and room.clear_shot(foreman.tile, t) 					and room.is_passable(foreman.tile + Iso.step_toward(foreman.tile, t)):
				spot = t
	runner.check(spot.x >= 0, "found a spot in his sight")
	room.vacate(player, player.tile)
	player.place(room, spot)
	for i in 400:
		foreman._leoric_ai(player)
		foreman._delay = 0
		if room.monsters().size() > before:
			break
	runner.check(room.monsters().size() > before, "a Husk was raised")
	var raised: Monster = room.monsters()[-1]
	runner.check_eq(raised.data["family"], "husks", "it's a Husk")
	room.free()


func test_the_weak_one_talks_gives_and_betrays() -> void:
	var room := _level(["weak_one"], 52)
	var s := _setup(room, ["weak_one"])
	var log: QuestLog = s["log"]
	var player: Player = s["player"]
	var weak: Monster = room.set_pieces["weak_one"]["monsters"][0]
	runner.check(weak.is_talking(), "starts out talking")
	runner.check(weak.talk_to(player) != "", "begs")
	player.talked_to.emit(weak)
	runner.check(log.is_active("weak_one"), "quest started by talking")
	room.update_light(Vector2i(-50, -50))  # out of sight
	weak._talk_ai(player)
	runner.check_eq(weak.talk_state, 2, "has something ready next time")
	var items_before := room.ground_items().size()
	weak.talk_to(player)
	runner.check_eq(room.ground_items().size(), items_before + 1, "gave an item")
	weak.talk_to(player)
	runner.check_eq(room.ground_items().size(), items_before + 1, "only one gift per talk")
	weak._talk_ai(player)
	weak.talk_to(player)
	weak._talk_ai(player)
	runner.check_eq(weak.talk_state, 4, "stalling done")
	room.update_light(weak.tile)  # seen again
	weak._talk_ai(player)
	runner.check(not weak.is_talking() and weak.active, "turns on the player")
	weak.receive_damage(9999, player)
	runner.check(log.is_done("weak_one"), "done when it dies")
	room.free()


func test_taking_the_sign_sets_the_gang_on_you() -> void:
	var room := _level(["canteen_sign"], 60)
	var s := _setup(room, ["canteen_sign"])
	var gang: Array = room.set_pieces["canteen_sign"]["monsters"]
	runner.check(gang.size() >= 2, "Chitterjaw and his gang")
	runner.check(gang[0].talk_state == 10, "the chief talks first")
	for i in range(1, gang.size()):
		runner.check_eq(gang[i].talk_state, 99, "the gang is held")
	var sign := ItemGen.make_plain("canteen_sign", GameRng.new(1))
	(s["player"] as Player).picked_up.emit(sign)
	for m: Monster in gang:
		runner.check(not m.is_talking() and m.active, "%s attacks" % m.display_name())
	runner.check((s["log"] as QuestLog).is_active("canteen_sign"), "quest active")
	room.free()


func test_feed_line_clears_and_the_medic_pays_once() -> void:
	var room := _level(["feed_line"], 70)
	var s := _setup(room, ["feed_line"])
	var log: QuestLog = s["log"]
	var player: Player = s["player"]
	var director: QuestDirector = s["director"]
	var medic := _town_npc("medic")
	runner.check_eq(director.on_talk(medic), QuestLog.line("medic_feed_line"), "Dr. Reyes asks")
	runner.check(log.is_active("feed_line"), "quest active")
	runner.check(room.is_tinted(), "the room is fouled")
	for m: Monster in room.set_pieces["feed_line"]["monsters"]:
		m.receive_damage(9999, player)
	runner.check(log.is_done("feed_line"), "cleared")
	runner.check(not room.is_tinted(), "runs clean")
	runner.check_eq(director.on_talk(medic), QuestLog.line("medic_feed_line_done"), "she thanks you")
	var rings := player.inventory.all_items().filter(func(i: Item) -> bool: return i.relic_id == "filtration_loop")
	runner.check_eq(rings.size(), 1, "the Filtration Loop")
	runner.check_eq(director.on_talk(medic), "", "and only once")
	medic.free()
	room.free()


func test_mags_and_the_miner() -> void:
	var room := _level([] as Array[String])
	var s := _setup(room, ["foreman", "canteen_sign", "quartermaster"])
	var log: QuestLog = s["log"]
	var player: Player = s["player"]
	var director: QuestDirector = s["director"]
	var mags := _town_npc("mags")
	runner.check_eq(director.on_talk(mags), QuestLog.line("mags_foreman"), "Mags tells of the Foreman")
	runner.check_eq(director.on_talk(mags), "", "not again until you've been deeper")
	director.deepest = 3
	runner.check_eq(director.on_talk(mags), QuestLog.line("mags_sign"), "then she asks about her sign")
	player.inventory.auto_place(ItemGen.make_plain("canteen_sign", GameRng.new(1)))
	runner.check_eq(director.on_talk(mags), QuestLog.line("mags_sign_return"), "and pays for it")
	runner.check(log.is_done("canteen_sign"), "sign quest done")
	runner.check(player.inventory.all_items().any(func(i: Item) -> bool: return i.relic_id == "night_shift_cap"), "Night-Shift Cap")
	var miner := _town_npc("miner")
	runner.check_eq(director.on_talk(miner), QuestLog.line("miner_give"), "the miner speaks")
	runner.check(log.is_active("quartermaster"), "the Quartermaster quest starts")
	mags.free()
	miner.free()
	room.free()


func test_relics_apply_their_powers() -> void:
	var s := CharacterStats.new("marine")
	var wrench := ItemGen.make_relic("haldanes_wrench", GameRng.new(1))
	runner.check_eq(wrench.display_name(), "Wrench", "unidentified: only the base name")
	wrench.identified = true
	runner.check_eq(wrench.display_name(), "Foreman Haldane's Wrench", "identified: its name")
	runner.check_eq(wrench.name_color(), Item.NAME_GOLD, "gold")
	var str_before := s.strength()
	s.apply_equipment([wrench])
	runner.check_eq(s.strength(), str_before + 10, "+10 Str")
	runner.check_eq(s.b("damage_percent"), 65, "+65% damage")
	runner.check_eq(s.b("thorns_max"), 3, "attackers take 1-3")
	var cleaver := ItemGen.make_relic("last_ration", GameRng.new(1))
	runner.check(cleaver.min_damage() == 4 and cleaver.max_damage() == 24 and cleaver.max_durability == 10, "D1 set damage and durability")
	runner.check_eq(Pricing.magic_value(cleaver), 3650, "D1 value")


func test_monoliths_work_once_and_teach_the_codex() -> void:
	var room := _level([] as Array[String])
	var s := _setup(room, [])
	var player: Player = s["player"]
	var log: QuestLog = s["log"]
	var hollow := Monolith.new()
	hollow.id = "hollow"
	room.add_fixture(hollow, room.arrival_tile(room.stairs_down))
	runner.check_eq(hollow.display_name(), "Hollow Monolith", "effect hidden before use")
	var str_before := player.stats.base_str
	hollow.interact(player)
	runner.check_eq(player.stats.base_str, str_before + 2, "+2 Strength")
	hollow.interact(player)
	runner.check_eq(player.stats.base_str, str_before + 2, "only once")
	runner.check(log.known_monoliths.has("hollow"), "the codex knows it now")
	var lidless := Monolith.new()
	lidless.id = "lidless"
	room.add_fixture(lidless, room.arrival_tile(room.stairs_down) + Vector2i(1, 1))
	var ring := ItemGen.generate("neural_ring_1", 10, GameRng.new(4))
	player.inventory.auto_place(ring)
	lidless.interact(player)
	runner.check(not ring.needs_identify(), "Lidless identifies carried items")
	var spring := Monolith.new()
	spring.id = "biogel_spring"
	spring.is_pool = true
	room.add_fixture(spring, room.arrival_tile(room.stairs_down) + Vector2i(-1, -1))
	player.stats.life = 10.0
	spring.interact(player)
	spring.interact(player)
	runner.check_eq(player.stats.life, 12.0, "a spring can be used again and again")
	var state := room.save_state()
	runner.check(state["opened"].size() >= 2, "used monoliths are saved")
	room.free()


func test_quest_log_survives_a_save() -> void:
	var log := QuestLog.new()
	log.roll(GameRng.new(3))
	var some: String = log.states.keys().filter(func(k: String) -> bool: return log.state(k) == "waiting")[0]
	log.start(some)
	log.set_var(some, "talk", 2)
	log.known_monoliths["hollow"] = true
	var back := QuestLog.new()
	back.load_dict(JSON.parse_string(JSON.stringify(log.to_dict())))
	runner.check(back.is_active(some), "states kept")
	runner.check_eq(int(back.get_var(some, "talk")), 2, "progress kept")
	runner.check(back.known_monoliths.has("hollow"), "codex kept")
