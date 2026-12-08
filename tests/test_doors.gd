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


func test_arches_are_open_passages() -> void:
	var tier: Dictionary = GameData.tier(2).duplicate(true)
	tier["arch_chance"] = 100
	var layout := LevelGen.generate(tier, GameRng.new(12))
	var plain := LevelGen.generate(GameData.tier(2), GameRng.new(12))
	var arches := 0
	for y in layout.size.y:
		for x in layout.size.x:
			if layout.get_tile(Vector2i(x, y)) == LevelLayout.Tile.ARCH:
				arches += 1
	runner.check(arches > 0, "doorless corridor mouths take arches")
	runner.check(layout.stairs_up == plain.stairs_up and layout.rooms == plain.rooms,
		"arches don't reshuffle the rest of the level")
	var r := Room.new()
	r.build(layout, tier, 2, GameRng.new(12))
	var found := r.fixtures().filter(func(f: Fixture) -> bool: return f is Arch)
	runner.check(found.size() == arches, "each arch tile gets an arch (%d of %d)" % [found.size(), arches])
	var shut := found.filter(func(a: Arch) -> bool: return not r.is_passable(a.tile))
	runner.check(shut.is_empty(), "every arch is walkable")
	r.free()


## Playtest 2026-12-07: "I can walk right through any prop and chest". Every
## dressing prop (lairs, themed rooms) and every unopened container blocks,
## except the flat floor clutter listed in lairs.json "flat".
func test_props_and_chests_block() -> void:
	var flat: Array = GameData.table("lairs")["flat"]
	var walk_through: Array[String] = []
	var cut_off: Array[String] = []
	var props := 0
	for dlvl in [1, 2, 3, 4, 5, 8, 9, 12, 13, 16]:
		for s in [7, 8]:
			var tier := GameData.tier(dlvl)
			var layout: LevelLayout
			match tier["generator"]:
				"labs": layout = LabGen.generate(tier, GameRng.new(s))
				"caves": layout = CaveGen.generate(tier, GameRng.new(s))
				"flesh": layout = FleshGen.generate(tier, dlvl, GameRng.new(s))
				_: layout = LevelGen.generate(tier, GameRng.new(s))
			var r := Room.new()
			r.build(layout, tier, dlvl, GameRng.new(s))
			r.populate(GameRng.new(s).derive("population"))
			for f: Fixture in r.fixtures():
				var stands: bool = (f is Decor and f.kind == "prop" and not flat.has(f.prop_ref)) \
					or (f is LootContainer and not f.opened)
				if stands:
					props += 1
					if r.is_passable(f.tile):
						walk_through.append("%s on level %d" % [f.prop_ref if f is Decor else f.kind, dlvl])
			# Doors opened and crates and drums smashed (D1: they're meant to be
			# broken through); nothing else may stand in the way.
			for d: Fixture in r.fixtures():
				if d is Door:
					d.open = true
				elif d is LootContainer and d.kind in ["cargo_crate", "fuel_drum"]:
					d.opened = true
				r.refresh_tile(d.tile)
			if r.stairs_down != null and r._astar.get_id_path(r.arrival_tile(r.stairs_up), r.stairs_down.tile, false).is_empty():
				cut_off.append("level %d seed %d" % [dlvl, s])
			r.free()
	runner.check(props > 50, "levels have props and containers to test (%d)" % props)
	runner.check(walk_through.is_empty(), "none can be walked through: %s" % str(walk_through.slice(0, 6)))
	runner.check(cut_off.is_empty(), "solid props never cut off the stairs down: %s" % str(cut_off))
