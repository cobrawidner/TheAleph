extends RefCounted
## Milestone 7 item systems, part 5: random relics (D1's random uniques) and
## D1's CheckUnique roll.

var runner


func _random_relics() -> Array[String]:
	var result: Array[String] = []
	for id in GameData.ids("relics"):
		if not GameData.table("relics")[id].get("quest", false):
			result.append(id)
	return result


func test_data_is_consistent() -> void:
	var relics: Dictionary = GameData.table("relics")
	runner.check_eq(_random_relics().size(), 79, "79 random relics (D1's random uniques, less Shadowhawk)")
	runner.check_eq(GameData.ids("relics").size() - 79, 10, "and the 10 quest relics")
	var bad: Array[String] = []
	for id: String in _random_relics():
		var r: Dictionary = relics[id]
		if int(r["quality_level"]) < int(GameData.item_base(r["base"])["quality_level"]):
			bad.append(id)
		if r.has("pattern") and Patterns.data(r["pattern"]).is_empty():
			bad.append("%s:%s" % [id, r["pattern"]])
		for power: Dictionary in r["powers"]:
			if Item.effect_text(power, { "value": int(power.get("value", 0)) })[0].begins_with("(unknown"):
				bad.append("%s:%s" % [id, power["power"]])
	runner.check_eq(bad, [] as Array[String], "every relic is at or above its base's level, and every power has text")


func test_relic_roll_rate() -> void:
	var rng := GameRng.new(7)
	var normal := 0
	var unique := 0
	for i in 20000:
		ItemGen.relics_found.clear()
		if ItemGen.roll_relic(ItemGen.make_plain("riot_mace", rng), 30, false, rng):
			normal += 1
		ItemGen.relics_found.clear()
		if ItemGen.roll_relic(ItemGen.make_plain("riot_mace", rng), 30, true, rng):
			unique += 1
	ItemGen.relics_found.clear()
	# D1 CheckUnique: rand(100) > uper fails. uper 1: 2 in 100; uper 15: 16 in 100.
	runner.check(normal > 320 and normal < 480, "an item that rolled quality is a relic 2%% of the time (%d in 20000)" % normal)
	runner.check(unique > 2900 and unique < 3500, "16%% from a unique monster (%d in 20000)" % unique)


func test_each_relic_drops_once() -> void:
	ItemGen.relics_found.clear()
	var rng := GameRng.new(3)
	var found := 0
	for i in 2000:
		var item := ItemGen.make_plain("hatchet", rng)
		if ItemGen.roll_relic(item, 30, true, rng):
			found += 1
			runner.check_eq(item.relic_id, "hermits_hatchet", "the hatchet's only relic")
	runner.check_eq(found, 1, "D1 single player: a relic drops once a game")
	runner.check(not ItemGen.roll_relic(ItemGen.make_plain("hatchet", rng), 11, true, GameRng.new(1)), "and never below its level")
	ItemGen.relics_found.clear()


func test_quest_relics_never_roll() -> void:
	ItemGen.relics_found.clear()
	var rng := GameRng.new(4)
	var any := false
	for i in 2000:
		if ItemGen.roll_relic(ItemGen.make_plain("fire_axe", rng), 30, true, rng):
			any = true
	runner.check(not any, "The Last Ration's fire axe has no random relic")
	ItemGen.relics_found.clear()


func test_generate_checks_relic_first() -> void:
	ItemGen.relics_found.clear()
	var rng := GameRng.new(9)
	var relics := 0
	for i in 400:
		ItemGen.relics_found.clear()
		if ItemGen.generate("riot_mace", 30, rng, true).quality == Item.Quality.RELIC:
			relics += 1
	runner.check(relics > 30 and relics < 100, "a unique monster's riot mace drop is often a relic (%d in 400)" % relics)
	ItemGen.relics_found.clear()


func test_rings_take_any_ring_base() -> void:
	ItemGen.relics_found.clear()
	var rng := GameRng.new(5)
	var ring: Item = null
	for i in 500:
		var item := ItemGen.make_plain("neural_ring_3", rng)
		if ItemGen.roll_relic(item, 30, true, rng):
			ring = item
			break
	runner.check(ring != null and ring.base_id == "neural_ring_3" and GameData.table("relics")[ring.relic_id].get("base_family", "") == "ring",
		"a ring relic can drop on any ring base")
	ItemGen.relics_found.clear()


func test_relic_specials() -> void:
	var rng := GameRng.new(1)
	runner.check(not ItemGen.make_relic("the_ancestor", rng).is_two_handed(), "The Ancestor is wielded in one hand")
	runner.check_eq(ItemGen.make_relic("weightless_carbine", rng).requirements()["str"], 0, "The Weightless Carbine needs no strength")
	var custodian := ItemGen.make_relic("the_custodian", rng)
	runner.check(custodian.pattern == "mend" and custodian.max_charges == 86 and custodian.armor == 40, "The Custodian: 86 Mend charges and 40 armor")
	var stats := CharacterStats.new("marine")
	stats.base_str = 200
	stats.base_mag = 200
	stats.base_dex = 200
	stats.apply_equipment([ItemGen.make_relic("the_last_light", rng), ItemGen.make_relic("ouroboros", rng)])
	runner.check_eq(stats.resistance("thermal"), 0, "The Last Light: all resistances zero, even with Ouroboros's +75%")
	runner.check(stats.b("life_drain") == 1, "Ouroboros drains life")
	stats.apply_equipment([ItemGen.make_relic("ouroboros", rng)])
	runner.check_eq(stats.resistance("arc"), 75, "Ouroboros alone: +75% resist all")


func test_relic_range_rolls_save() -> void:
	var seen := {}
	for seed in 40:
		var shank := ItemGen.make_relic("cold_storage", GameRng.new(seed))
		var strength := int(shank.affixes()[1]["roll"]["value"])
		seen[strength] = true
		var back := Item.from_dict(JSON.parse_string(JSON.stringify(shank.to_dict())))
		if int(back.affixes()[1]["roll"]["value"]) != strength:
			runner.check(false, "the roll survives a save")
			return
	runner.check(seen.keys().all(func(v: int) -> bool: return v >= 5 and v <= 10) and seen.size() > 3, "Cold Storage rolls +5 to +10 strength once, and keeps it")
