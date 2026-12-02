extends RefCounted
## D1 population rules on generated Workings levels.

var runner


func _layout(seed_value: int) -> LevelLayout:
	return LevelGen.generate(GameData.table("levels")["tiers"]["workings"], GameRng.new(seed_value))


func test_monster_types_fit_level_and_budget() -> void:
	for dlvl in [1, 2, 3, 4]:
		for i in 20:
			var types := Population.choose_monster_types(dlvl, GameRng.new(dlvl * 100 + i))
			runner.check(not types.is_empty(), "level %d has monsters" % dlvl)
			var cost := 0
			for id in types:
				var m := GameData.monster(id)
				cost += int(m["image"])
				runner.check(dlvl >= int(m["min_dlvl"]) and dlvl <= int(m["max_dlvl"]), "%s not allowed on %d" % [id, dlvl])
			runner.check(cost <= 4000, "image budget %d" % cost)


func test_one_monster_per_30_floor_tiles_away_from_stairs() -> void:
	for i in 10:
		var layout := _layout(500 + i)
		var types := Population.choose_monster_types(3, GameRng.new(i))
		var plan := Population.plan_monsters(layout, 3, types, GameRng.new(i), {})
		var expected := layout.floor_tiles().size() / 30
		runner.check(plan.size() >= expected * 0.9 and plan.size() <= expected, "%d monsters for %d expected" % [plan.size(), expected])
		var tiles := {}
		for spawn in plan:
			var t: Vector2i = spawn["tile"]
			runner.check(not tiles.has(t), "two monsters on %s" % t)
			tiles[t] = true
			runner.check(layout.get_tile(t) == LevelLayout.Tile.FLOOR, "monster off the floor")
			for stairs in [layout.stairs_up, layout.stairs_down]:
				runner.check(maxi(absi(t.x - stairs.x), absi(t.y - stairs.y)) > 10, "monster in sight of stairs")


func test_level_one_monsters_come_alone() -> void:
	var layout := _layout(42)
	var plan := Population.plan_monsters(layout, 1, Population.choose_monster_types(1, GameRng.new(1)), GameRng.new(2), {})
	runner.check(plan.size() > 20, "level 1 is populated")


func test_containers_follow_d1_counts() -> void:
	for i in 10:
		var layout := _layout(700 + i)
		var blocked := { layout.stairs_up: true, layout.stairs_down: true }
		var plan := Population.plan_containers(layout, GameRng.new(i), blocked)
		var counts := {}
		for spec in plan:
			counts[spec["kind"]] = counts.get(spec["kind"], 0) + 1
			runner.check(not blocked.has(spec["tile"]), "container on the stairs")
			runner.check(layout.get_tile(spec["tile"]) == LevelLayout.Tile.FLOOR, "container off the floor")
		runner.check(counts.get("locker", 0) >= 3 and counts.get("locker", 0) <= 9, "lockers %d" % counts.get("locker", 0))
		runner.check(counts.get("body_bag", 0) >= 6, "body bags %d" % counts.get("body_bag", 0))
		runner.check(counts.get("cargo_crate", 0) + counts.get("fuel_drum", 0) >= 3, "crates")


func test_missile_hit_chance_matches_d1() -> void:
	# Charge-Thrall (to-hit 15, level 3) at 5 tiles vs a level-1 Marine with AC 4:
	# 15 + 2*2 + 30 - 10 - 4 = 35.
	runner.check_eq(Combat.monster_missile_hit_chance(15, 3, 1, 4, 5, 1), 35, "D1 arrow formula")
	runner.check_eq(Combat.monster_missile_hit_chance(15, 3, 1, 200, 5, 1), 10, "floor of 10")
