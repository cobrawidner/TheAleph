extends RefCounted
## Difficulties (GDD: Descent, Stirring, Awakening = D1 Normal, Nightmare,
## Hell): D1's monster scaling and Hell resistances, D1's gold, the GDD's
## resistance penalty and drop caps, unlocking, and the save.

var runner


func after_each() -> void:
	GameData.difficulty = "descent"


func test_monsters_scale_as_d1() -> void:
	var husk := GameData.monster("husk")
	GameData.difficulty = "stirring"
	var nm := GameData.monster("husk")
	runner.check_eq(nm["life_min"], husk["life_min"] * 3 + 100, "Nightmare life x3 + 100")
	runner.check_eq(nm["max_damage"], 2 * (husk["max_damage"] + 2), "Nightmare damage 2 x (d + 2)")
	runner.check_eq(nm["armor_class"], husk["armor_class"] + 50, "AC + 50")
	runner.check_eq(nm["to_hit"], husk["to_hit"] + 85, "to-hit + 85")
	runner.check_eq(nm["level"], husk["level"] + 15, "level + 15, so item levels rise")
	runner.check_eq(nm["xp"], 2 * (husk["xp"] + 1000), "xp 2 x (xp + 1000)")
	GameData.difficulty = "awakening"
	var hell := GameData.monster("husk")
	runner.check_eq(hell["life_max"], husk["life_max"] * 4 + 200, "Hell life x4 + 200")
	runner.check_eq(hell["min_damage"], 4 * husk["min_damage"] + 6, "Hell damage 4d + 6")
	runner.check_eq(hell["level"], husk["level"] + 30, "level + 30")
	runner.check_eq(GameData.monster("husk")["xp"], hell["xp"], "cached per difficulty")
	GameData.difficulty = "descent"
	runner.check_eq(GameData.monster("husk"), husk, "Descent is the table itself")


func test_hell_resistances() -> void:
	GameData.difficulty = "stirring"
	runner.check_eq(GameData.monster("scorched_thrall")["immunities"], ["void"], "Nightmare keeps resistances (D1)")
	GameData.difficulty = "awakening"
	var thrall := GameData.monster("scorched_thrall")
	runner.check("thermal" in thrall["immunities"] and not "thermal" in thrall["resistances"], "Burning Dead: fire resistance becomes immunity in Hell")
	runner.check_eq(GameData.monster("bone_grinder")["resistances"], ["arc"], "Bone Gasher trades magic for lightning resistance")
	runner.check_eq(GameData.monster("husk")["immunities"], ["void"], "Zombies don't change")
	var foreman: Dictionary = GameData.table("monsters")["foreman"]
	runner.check_eq(GameData.monster("foreman")["immunities"], foreman["immunities"], "uniques keep theirs")
	runner.check_eq(GameData.monster("exo_golem"), GameData.table("monsters")["exo_golem"], "the golem isn't scaled")


func test_gold_and_drops() -> void:
	var rng := GameRng.new(4)
	var normal_max := 0
	var nm_min := 1000000
	for i in 400:
		normal_max = maxi(normal_max, ItemGen.roll_gold_amount(2, rng))
	GameData.difficulty = "stirring"
	for i in 400:
		nm_min = mini(nm_min, ItemGen.roll_gold_amount(2, rng))
	runner.check(nm_min >= 5 * 18 and nm_min > normal_max, "Nightmare gold rolls as level 2 + 16 (D1)")
	GameData.difficulty = "descent"
	var best := 0
	for i in 4000:
		var s := ItemGen.roll_shard(40, rng)
		if s != null:
			best = maxi(best, _grade(s))
	runner.check_eq(best, 2, "Descent drops shards up to the plain grade (GDD)")
	GameData.difficulty = "stirring"
	for i in 6000:
		var s := ItemGen.roll_shard(40, rng)
		if s != null:
			best = maxi(best, _grade(s))
	runner.check_eq(best, 4, "Stirring drops Perfect and Cosmic")
	var deep := 0
	for i in 8000:
		var g := ItemGen.roll_glyph(40, rng)
		if g != null:
			deep = maxi(deep, int(g.base()["glyph_index"]))
	runner.check_eq(deep, 10, "Stirring glyphs go up to 11")


func test_resistance_penalty() -> void:
	var stats := CharacterStats.new("marine")
	stats.bonus["resist_thermal"] = 60
	runner.check_eq(stats.resistance("thermal"), 60, "no penalty on Descent")
	GameData.difficulty = "awakening"
	runner.check_eq(stats.resistance("thermal"), 60, "nor on Awakening: D1's rule (user ruling), not the GDD's D2 penalty")


func test_unlock_saves_with_the_character() -> void:
	var stats := CharacterStats.new("scout")
	stats.difficulty_unlocked = 1
	runner.check_eq(SaveGame.stats_from_dict(SaveGame.stats_to_dict(stats)).difficulty_unlocked, 1, "kept in the hero save")
	runner.check_eq(SaveGame.stats_from_dict(SaveGame.stats_to_dict(CharacterStats.new("scout"))).difficulty_unlocked, 0, "a new character has Descent only")
	var pick := DifficultySelect.new()
	pick.open(1, "Not yet")
	runner.check_eq(pick.options, ["descent", "stirring"] as Array[String], "offers what's unlocked")
	pick.open(5, "Not yet")
	runner.check_eq(pick.options.size(), 3, "never more than three")
	pick.free()


func _grade(shard: Item) -> int:
	var grades: Array = GameData.table("shards")["grades"]
	for i in range(grades.size() - 1, -1, -1):
		var prefix := str(grades[i]["prefix"])
		if prefix != "" and shard.base_id.begins_with(prefix):
			return i
	return 2
