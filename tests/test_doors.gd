extends RefCounted
## Doors (D1): a closed door blocks walking and sight until it's opened, on a
## freshly built level and after a reload. (A bug let the player walk through
## closed doors: building the grid overwrote each door's blocking.)

var runner


func _level(seed_value: int) -> Room:
	var tier := GameData.tier(2)
	var r := Room.new()
	r.build(LevelGen.generate(tier, GameRng.new(seed_value)), tier, 2, GameRng.new(seed_value))
	return r


func _doors(r: Room) -> Array:
	return r.fixtures().filter(func(f: Fixture) -> bool: return f is Door)


func test_closed_doors_block() -> void:
	var r := _level(12)
	var doors := _doors(r)
	runner.check(doors.size() > 0, "the level has doors")
	var open_ones := doors.filter(func(d: Door) -> bool: return r.is_passable(d.tile))
	runner.check(open_ones.is_empty(), "every closed door blocks (%d of %d didn't)" % [open_ones.size(), doors.size()])
	var door: Door = doors[0]
	door.interact(null)
	runner.check(door.open and r.is_passable(door.tile), "opened, it lets you through")
	door.interact(null)
	runner.check(not door.open and not r.is_passable(door.tile), "and closed again, it blocks")
	var state := r.save_state()
	r.free()
	var again := _level(12)
	again.load_state(state)
	var still := _doors(again).filter(func(d: Door) -> bool: return again.is_passable(d.tile))
	runner.check(still.is_empty(), "after a reload too")
	again.free()
