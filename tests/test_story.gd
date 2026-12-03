extends RefCounted
## The theme in the story: the game knows the hero by name, time goes missing,
## the codex holds notes in the hero's hand, the town stops wanting to hear
## it, and once a game something stands in the bunkhouse.

var runner


func _director(name := "Ilse") -> QuestDirector:
	var stats := CharacterStats.new("scout")
	stats.hero_name = name
	Story.set_hero(stats)
	var player := Player.new()
	player.setup(stats, GameRng.new(8))
	var director := QuestDirector.new()
	director.quests = QuestLog.new()
	director.player = player
	return director


func _npc(id: String) -> Townsperson:
	var npc := Townsperson.new()
	npc.data = { "id": id, "name": id, "role": "talk", "color": "#808080", "greeting": "..." }
	return npc


## Runs the director's clock until it says something (or gives up).
func _next_said(director: QuestDirector, room: Room) -> String:
	var heard := []
	var listen := func(text: String) -> void: heard.append(text)
	director.said.connect(listen)
	for i in 200:
		director.tick(room)
		if not heard.is_empty():
			break
	director.said.disconnect(listen)
	return heard[0] if not heard.is_empty() else ""


func test_the_game_knows_your_name() -> void:
	_director("Ilse")
	runner.check_eq(Story.fill("{name}, {class}. {NAME}"), "Ilse, Scout. ILSE", "fills the hero's name and class")
	var legacy := CharacterStats.new("psion")
	Story.set_hero(legacy)
	runner.check_eq(Story.fill("{name}"), "Psion", "a hero with no name goes by their class")
	_director("Ilse")
	var roster: Dictionary = GameData.table("logs")["halcyon_roster"]
	runner.check_eq(int(roster["level"]), 5, "the roster log waits on level 5")
	var text := Story.fill(roster["text"])
	runner.check("Ilse, Scout" in text and not "{" in text, "Halcyon's file names you: " + text.left(60))
	runner.check(int(roster["text"].split(" ")[1].trim_suffix(",")) < 398, "and is older than the discovery logs")


func test_archive_has_a_file_on_you() -> void:
	Codex.active = Codex.new()
	var director := _director("Ilse")
	var archive := _npc("archive")
	director.set_flag("roster_seen")
	var line := director.on_talk(archive)
	runner.check("FILE ON ILSE" in line and "THIS CONVERSATION" in line, "ARCHIVE has always had a file on you")
	runner.check_eq(director.on_talk(archive), "", "said once a game")
	director.set_flag("visited")
	runner.check("03:12" in director.on_talk(archive), "and no record of the visit")
	Codex.active = null


func test_missing_time_and_the_town_turning_away() -> void:
	var director := _director()
	var mags := _npc("mags")
	var reyes := _npc("medic")
	director.quests.start("foreman")
	director.quests.start("feed_line")
	director.set_flag("zahir_found")
	runner.check("Three days" in director.on_talk(mags), "Mags: you were gone three days")
	runner.check("left this morning" in director.on_talk(reyes), "Reyes: your chart says this morning")
	director.set_flag("t4_entered")
	runner.check("don't want to hear it" in director.on_talk(mags), "deep down, Mags won't hear it")
	runner.check("Don't tell me" in director.on_talk(reyes), "nor will Reyes")
	runner.check("past your shoulder" in director.on_talk(_npc("dunn")), "Dunn won't meet your eyes")
	var town := Room.new()
	town.build_town(GameData.table("town"), GameRng.new(1))
	director.on_town_arrival()
	runner.check("three days ahead" in _next_said(director, town), "coming up, the clocks disagree")
	director.on_town_arrival()
	runner.check_eq(_next_said(director, town), "", "once")
	town.free()


func test_notes_in_your_own_hand() -> void:
	Codex.active = Codex.new()
	var director := _director("Ilse")
	var room := Room.new()
	room.dlvl = 9
	director.on_arrived(room)
	runner.check(Codex.active.knows("logs", "rec_fold") and Codex.active.knows("logs", "rec_threshold"),
		"level 9 records the notes about six and twelve, before twelve")
	runner.check("own handwriting" in _next_said(director, room), "and says so after the level's name")
	runner.check_eq(Story.fill(GameData.table("logs")["rec_fold"]["speaker"]), "Ilse", "filed under your name")
	runner.check(not GameData.table("logs").has("_recollections") or not "_recollections" in GameData.ids("logs"), "the note key isn't a log")
	room.dlvl = 16
	director.on_arrived(room)
	_next_said(director, room)
	runner.check(director.flag("said_avatar_level"), "the Sleeper speaks without words on 16")
	room.free()
	Codex.active = null


func test_the_bunkhouse_visit() -> void:
	var director := _director()
	var town := Room.new()
	town.build_town(GameData.table("town"), GameRng.new(1))
	var player := director.player
	town.player = player
	var locker: Fixture = null
	for f in town.fixtures():
		if f is Locker:
			locker = f
	var stand := locker.tile + Vector2i(1, 1)
	for d in Iso.DIRECTIONS:
		if town.is_passable(locker.tile + d) and town.occupant(locker.tile + d) == null:
			stand = locker.tile + d
			break
	town.add_actor(player, stand)
	town.relight()
	runner.check(not director.try_visit(town), "nothing before the Flesh")
	director.set_flag("t4_entered")
	runner.check(director.try_visit(town), "after it, the first use of the locker")
	var visitors := town.entities.get_children().filter(func(n: Node) -> bool: return n is Visitor)
	runner.check_eq(visitors.size(), 1, "someone is standing there")
	var at := Iso.to_tile(visitors[0].position)
	var d := maxi(absi(at.x - player.tile.x), absi(at.y - player.tile.y))
	runner.check(d >= 2 and d <= 4 and town.is_passable(at), "a few steps off, on the floor")
	runner.check(player.held_ticks > 0 and town.dim_ticks > 0, "you can't move and the lights drop")
	player.order_move(player.tile + Vector2i(3, 0))
	player._think()
	runner.check_eq(player.goal, player.tile, "orders do nothing while held")
	runner.check(not director.try_visit(town), "once a game")
	town.free()
