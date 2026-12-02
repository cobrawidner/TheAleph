extends RefCounted
## The automap (D1 Tab): it remembers what the lamp has shown, the Silent
## Monolith reveals everything, the record survives a save, and it's off in town.

var runner


func _level() -> Room:
	var tier := GameData.tier(2)
	var r := Room.new()
	r.build(LevelGen.generate(tier, GameRng.new(12)), tier, 2, GameRng.new(12))
	var player := Player.new()
	player.setup(CharacterStats.new("marine"), GameRng.new(1))
	r.player = player
	r.add_actor(player, r.arrival_tile(r.stairs_up))
	return r


func test_the_lamp_explores_and_only_nearby() -> void:
	var room := _level()
	room.relight()
	var player := room.player
	runner.check(room.is_explored(player.tile), "where you stand is on the map")
	runner.check(not room.is_explored(room.stairs_down.tile), "the far stairs aren't, yet")
	var seen := 0
	for b in room.explored:
		seen += b
	runner.check(seen > 20 and seen < 600, "only the lit area (%d tiles)" % seen)
	room.free()


func test_silent_monolith_reveals_the_level() -> void:
	var room := _level()
	var m := Monolith.new()
	m.id = "silent"
	room.add_fixture(m, room.arrival_tile(room.stairs_up) + Vector2i(1, 0))
	m.interact(room.player)
	runner.check(room.is_explored(room.stairs_down.tile), "the whole level is on the map")
	room.free()


func test_explored_tiles_survive_a_save() -> void:
	var room := _level()
	room.relight()
	var state := room.save_state()
	var copy := Room.new()
	var tier := GameData.tier(2)
	copy.build(LevelGen.generate(tier, GameRng.new(12)), tier, 2, GameRng.new(12))
	copy.load_state(state)
	runner.check(copy.explored == room.explored, "same map after loading")
	room.free()
	copy.free()


func test_no_automap_in_town() -> void:
	var town := Room.new()
	town.build_town(GameData.table("town"), GameRng.new(1))
	var map := Automap.new()
	map.room = town
	runner.check(not map.toggle() and not map.visible, "Tab does nothing in town (D1)")
	var room := _level()
	map.room = room
	map.player = room.player
	runner.check(map.toggle() and map.visible, "it opens in the dungeon")
	map.zoom(100)
	runner.check_eq(map.scale_percent, Automap.SCALE_MAX, "zoom stops at its limit")
	map.free()
	town.free()
	room.free()
