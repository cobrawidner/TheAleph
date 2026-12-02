extends RefCounted
## After walking over to use something, the player stays beside it.

var runner


func _room() -> Room:
	var tier: Dictionary = GameData.table("levels")["tiers"]["workings"]
	var r := Room.new()
	r.build(LevelGen.generate(tier, GameRng.new(31).derive("layout")), tier, 1, GameRng.new(31))
	return r


func _run(player: Player, ticks: int) -> void:
	for i in ticks:
		player._physics_process(0.05)


func test_player_stays_beside_a_used_object() -> void:
	var room := _room()
	var player := Player.new()
	player.setup(CharacterStats.new("marine"), GameRng.new(32))
	room.player = player
	var start := room.arrival_tile(room.stairs_up)
	room.add_actor(player, start)
	# A locker a few steps away on open floor.
	var box := LootContainer.new()
	box.kind = "locker"
	box.seed_value = 1
	var spot := Vector2i(-1, -1)
	for d in [Vector2i(4, 0), Vector2i(0, 4), Vector2i(-4, 0), Vector2i(0, -4), Vector2i(3, 3)]:
		var t: Vector2i = start + d
		if room.layout.get_tile(t) == LevelLayout.Tile.FLOOR and room.fixture_at(t) == null:
			spot = t
			break
	runner.check(spot != Vector2i(-1, -1), "found open floor for the locker")
	room.add_fixture(box, spot)
	player.order_interact(box)
	_run(player, 200)
	runner.check(box.opened, "walked over and opened it")
	runner.check(Iso.is_adjacent(player.tile, spot), "still beside the locker, not back at the start (at %s)" % player.tile)
	room.free()
