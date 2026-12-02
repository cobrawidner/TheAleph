extends RefCounted
## The stash (GDD): a bunk locker in the canteen, a 10 x 10 grid per
## character and one shared tab, gold stored as piles.

var runner


func test_locker_grids() -> void:
	var stash := Stash.new()
	runner.check(stash.personal.columns == 10 and stash.personal.rows == 10, "10 x 10 per character")
	runner.check(stash.shared.columns == 10 and stash.shared.rows == 10, "and a shared tab of the same size")
	runner.check(stash.personal.auto_place(ItemGen.make_plain("hardsuit", GameRng.new(1))), "gear goes in")
	runner.check(not Stash.accepts(Item.create("zahir")), "the Zahir can't be stashed (GDD)")
	runner.check(Stash.accepts(Item.create("cosmic_umbral_shard")), "shards can")


func test_store_credits() -> void:
	var carried := Inventory.new()
	carried.add_gold(12345)
	var tab := Stash.new_grid()
	runner.check_eq(Stash.deposit_gold(carried, tab), 12345, "every carried credit moves")
	runner.check(carried.gold() == 0 and tab.gold() == 12345, "out of the pack, into the locker")
	# A full locker takes only what fits on its stacks.
	var full := Stash.new_grid()
	for i in 100:
		full.auto_place(ItemGen.make_gold(4999))
	carried.add_gold(500)
	runner.check_eq(Stash.deposit_gold(carried, full), 100, "a full locker tops up its stacks and no more")
	runner.check_eq(carried.gold(), 400, "the rest stays carried")


func test_saves_both_tabs() -> void:
	var real := SaveGame.path
	SaveGame.path = "user://saves/test_stash.json"
	runner.check(SaveGame.shared_path() != "user://saves/shared_stash.json", "a test's shared tab never touches the real one")
	var stash := Stash.new()
	stash.personal.auto_place(ItemGen.make_relic("the_vow", GameRng.new(2)))
	stash.shared.auto_place(ItemGen.make_plain("riot_shield", GameRng.new(2)))
	stash.shared.add_gold(777)
	SaveGame.write_shared(stash.shared)
	var mine := Stash.grid_from_list(JSON.parse_string(JSON.stringify(Stash.grid_to_list(stash.personal))))
	var shared := SaveGame.read_shared()
	runner.check(mine.grid.size() == 1 and mine.grid[0]["item"].relic_id == "the_vow", "this character's tab saves with the hero")
	runner.check(shared.grid.size() == 2 and shared.gold() == 777, "the shared tab saves on its own")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.shared_path()))
	runner.check_eq(SaveGame.read_shared().grid.size(), 0, "no file yet: an empty shared tab")
	SaveGame.path = real
	runner.check_eq(SaveGame.shared_path(), "user://saves/shared_stash.json", "the real game's shared tab")


func test_canteen_has_the_locker() -> void:
	var town := Room.new()
	town.build_town(GameData.table("town"), GameRng.new(1))
	var lockers := town.entities.get_children().filter(func(n: Node) -> bool: return n is Locker)
	runner.check_eq(lockers.size(), 1, "one bunk locker in town")
	var opened := [false]
	town.open_stash.connect(func() -> void: opened[0] = true)
	lockers[0].interact(null)
	runner.check(opened[0], "using it opens the stash")
	town.free()
