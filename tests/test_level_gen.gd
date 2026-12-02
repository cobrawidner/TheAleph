extends RefCounted
## The level generators (Workings rooms, Halcyon labs, Antechamber caves): every level must be
## fully connected, walled in and reproducible from its seed.

var runner


func _tier() -> Dictionary:
	return GameData.table("levels")["tiers"]["workings"]


## `count` Workings levels followed by `count` Halcyon Labs levels.
func _layouts(count: int) -> Array[LevelLayout]:
	var result: Array[LevelLayout] = []
	for i in count:
		result.append(LevelGen.generate(_tier(), GameRng.new(1000 + i)))
	var labs: Dictionary = GameData.table("levels")["tiers"]["halcyon"]
	for i in count:
		result.append(LabGen.generate(labs, GameRng.new(2000 + i)))
	var caves: Dictionary = GameData.table("levels")["tiers"]["antechamber"]
	for i in count:
		result.append(CaveGen.generate(caves, GameRng.new(4000 + i)))
	return result


func test_every_floor_tile_is_reachable_from_the_up_stairs() -> void:
	for layout in _layouts(25):
		var reach := layout.reachable_from(layout.stairs_up)
		var floors := layout.floor_tiles()
		var unreachable := floors.filter(func(t: Vector2i) -> bool: return not reach.has(t))
		runner.check(unreachable.is_empty(), "%d floor tiles cut off" % unreachable.size())
		runner.check(reach.has(layout.stairs_down), "down stairs reachable")


func test_floor_never_touches_void_or_the_map_edge() -> void:
	for layout in _layouts(25):
		for t in layout.floor_tiles():
			runner.check(t.x > 0 and t.y > 0 and t.x < layout.size.x - 1 and t.y < layout.size.y - 1, "floor at edge %s" % t)
			for dy in [-1, 0, 1]:
				for dx in [-1, 0, 1]:
					if layout.get_tile(t + Vector2i(dx, dy)) == LevelLayout.Tile.VOID:
						runner.check(false, "floor %s touches void" % t)
						return


func test_levels_are_a_sensible_size() -> void:
	for layout in _layouts(25):
		var floors := layout.floor_tiles().size()
		runner.check(layout.rooms.size() >= 6, "only %d rooms" % layout.rooms.size())
		runner.check(floors >= 900 and floors <= 4000, "%d floor tiles" % floors)


func test_stairs_are_far_apart() -> void:
	for layout in _layouts(25):
		var dist: int = layout.reachable_from(layout.stairs_up)[layout.stairs_down]
		runner.check(dist >= 20, "stairs only %d steps apart" % dist)


func test_doors_sit_in_walls() -> void:
	var doors := 0
	for layout in _layouts(10):
		for y in layout.size.y:
			for x in layout.size.x:
				var t := Vector2i(x, y)
				if layout.get_tile(t) != LevelLayout.Tile.DOOR:
					continue
				doors += 1
				var walls_x := layout.get_tile(t + Vector2i(1, 0)) == LevelLayout.Tile.WALL and layout.get_tile(t - Vector2i(1, 0)) == LevelLayout.Tile.WALL
				var walls_y := layout.get_tile(t + Vector2i(0, 1)) == LevelLayout.Tile.WALL and layout.get_tile(t - Vector2i(0, 1)) == LevelLayout.Tile.WALL
				runner.check(walls_x or walls_y, "door %s has walls on two opposite sides" % t)
	runner.check(doors > 0, "some doors were generated")


func test_same_seed_same_level() -> void:
	var a := LevelGen.generate(_tier(), GameRng.new(77))
	var b := LevelGen.generate(_tier(), GameRng.new(77))
	runner.check(a.tiles == b.tiles and a.stairs_up == b.stairs_up, "reproducible")
	var c := LevelGen.generate(_tier(), GameRng.new(78))
	runner.check(a.tiles != c.tiles, "different seed, different level")


func test_labs_have_long_halls_and_many_doors() -> void:
	# The Catacombs feel: most links between rooms are sealed by a door.
	var labs: Dictionary = GameData.table("levels")["tiers"]["halcyon"]
	for i in 10:
		var layout := LabGen.generate(labs, GameRng.new(3000 + i))
		var doors := 0
		for t in layout.tiles:
			if t == LevelLayout.Tile.DOOR:
				doors += 1
		runner.check(doors >= 8, "labs level %d has only %d doors" % [i, doors])
	var a := LabGen.generate(labs, GameRng.new(5))
	var b := LabGen.generate(labs, GameRng.new(5))
	runner.check(a.tiles == b.tiles, "labs reproducible")


func test_caves_have_rivers_galleries_and_tablets() -> void:
	var caves: Dictionary = GameData.table("levels")["tiers"]["antechamber"]
	var rivers := 0
	for i in 8:
		var layout := CaveGen.generate(caves, GameRng.new(5000 + i))
		var fluid := 0
		for t in layout.tiles:
			if t == LevelLayout.Tile.FLUID:
				fluid += 1
		if fluid > 0:
			rivers += 1
		runner.check(layout.decor.any(func(d: Dictionary) -> bool: return d["kind"] == "tablet"), "galleries lined with tablets")
		runner.check(layout.rooms.size() >= 6, "chambers and galleries to place things in (%d)" % layout.rooms.size())
	runner.check(rivers >= 6, "most cave levels have a river of glowing fluid (%d of 8)" % rivers)
