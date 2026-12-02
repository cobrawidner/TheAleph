extends RefCounted
## The codex (GDD: key K, shared by every character): bestiary thresholds and
## the complete-entry bonus, recorded lore, discovered Zahir recipes, ARCHIVE's
## teaching, and saving apart from the hero.

var runner


func test_bestiary_thresholds() -> void:
	var c := Codex.new()
	runner.check_eq(c.stage("husk"), 0, "a silhouette until the first kill")
	runner.check_eq(c.record_kill("husk"), 1, "the first kill records it")
	for i in 23:
		c.record_kill("husk")
	runner.check_eq(c.record_kill("husk"), 2, "25 kills: resistances and tiers")
	for i in 74:
		c.record_kill("husk")
	runner.check_eq(c.record_kill("husk"), 3, "100: full stats and a note")
	runner.check_eq(c.family_bonus("husks"), 0, "no bonus before the entry is complete")
	for i in 149:
		c.record_kill("husk")
	runner.check_eq(c.record_kill("husk"), 4, "250: complete")
	runner.check_eq(c.record_kill("husk"), 0, "nothing more to reveal")
	runner.check_eq(c.family_bonus("husks"), 5, "+5% against the whole family")
	runner.check_eq(c.family_bonus("scuttlers"), 0, "and only that family")
	for i in 250:
		c.record_kill("gaunt_husk")
	runner.check_eq(c.family_bonus("husks"), 5, "it doesn't stack within a family")
	runner.check_eq(c.record_kill("foreman"), 4, "a unique is whole after one kill")
	runner.check_eq(c.family_bonus("bosses"), 0, "and gives no bonus")


func test_complete_entries_hit_harder() -> void:
	var player := Player.new()
	player.setup(CharacterStats.new("marine"), GameRng.new(1))
	var husk := Monster.new()
	husk.setup("husk", GameRng.new(1))
	Codex.active = Codex.new()
	runner.check_eq(player._vs_unnatural(husk, 100), 100, "no bonus yet")
	Codex.active.kills["black_husk"] = 250
	runner.check_eq(player._vs_unnatural(husk, 100), 105, "a complete husk entry: 5% more against any husk")
	Codex.active = null
	husk.free()
	player.free()


func test_every_monster_has_text() -> void:
	var cd := Codex.data()
	var missing: Array[String] = []
	for id in CodexPanel.bestiary_ids():
		var m := GameData.monster(id)
		if m.get("unique", false):
			if not cd["uniques"].has(id):
				missing.append(id)
		elif not cd["bestiary"].has(id):
			missing.append(id)
		if not cd["families"].has(m["family"]):
			missing.append(m["family"])
	runner.check(missing.is_empty(), "every listed monster has lore (%s)" % [missing])
	runner.check_eq(CodexPanel.bestiary_ids().size(), 141, "every type and named monster except the golem")
	var c := Codex.new()
	for i in 100:
		c.record_kill("deep_one")
	var entry := CodexPanel.bestiary_detail("deep_one", c)
	var text := "\n".join(entry["lines"].map(func(l: Dictionary) -> String: return l["text"]))
	runner.check("Life" in text and "HYDROLOGY" in text and "Found in: Halcyon" in text, "100 kills show stats, the family note and the tier")
	runner.check_eq(CodexPanel.bestiary_detail("deep_one", Codex.new())["title"], "Unknown", "unkilled: unknown")


func test_recipes_are_discovered() -> void:
	Codex.active = Codex.new()
	var ring := ItemGen.generate("neural_ring_1", 20, GameRng.new(5), true)
	while ring.quality != Item.Quality.MAGIC:
		ring = ItemGen.generate("neural_ring_1", 20, GameRng.new(randi()), true)
	var box := _box([ring, Item.create("cosmic_umbral_shard")])
	runner.check_eq(Zahir.transmute(box, GameRng.new(1)), "", "Communion does nothing until it's known (GDD)")
	runner.check(not Codex.recipe_known("communion") and Codex.recipe_known("refine_shard"), "only the discovered recipes are hidden")
	Codex.active.note("recipes", "communion")
	runner.check(Zahir.transmute(box, GameRng.new(1)) != "", "once recorded, it works")
	box = _box([Item.create("flawed_static_shard"), Item.create("flawed_static_shard"), Item.create("flawed_static_shard")])
	Zahir.transmute(box, GameRng.new(1))
	runner.check(Codex.active.knows("recipes", "refine_shard"), "a recipe is recorded when first used")
	Codex.active = null


func test_archive_teaches() -> void:
	Codex.active = Codex.new()
	var log := QuestLog.new()
	var player := Player.new()
	player.setup(CharacterStats.new("marine"), GameRng.new(8))
	var director := QuestDirector.new()
	director.quests = log
	director.player = player
	var archive := Townsperson.new()
	archive.data = { "id": "archive", "name": "ARCHIVE", "role": "archive", "color": "#808080", "greeting": "..." }
	runner.check_eq(director.on_talk(archive), "", "nothing to say yet: the greeting")
	director.set_flag("zahir_found")
	runner.check("THAT BOX" in director.on_talk(archive), "ARCHIVE comments on the Zahir (GDD)")
	runner.check(Codex.active.knows("recipes", "open_sockets"), "and teaches Open sockets")
	runner.check_eq(director.on_talk(archive), "", "said once a game")
	director.set_flag("t1_complete")
	director.on_talk(archive)
	runner.check("bulkhead" in player.stats.hronir_known and Codex.active.knows("hronir", "bulkhead"), "teaches Bulkhead, into the codex")
	player.inventory.auto_place(ItemGen.make_plain("canteen_sign", GameRng.new(1)))
	runner.check("CANTEEN SIGN" in director.on_talk(archive), "tells lore about a quest item you carry")
	Codex.active = null
	archive.free()
	player.free()


func test_lore_is_recorded() -> void:
	Codex.active = Codex.new()
	var relic := ItemGen.make_relic("the_vow", GameRng.new(2))
	Codex.record_item(relic)
	runner.check(not Codex.active.knows("relics", "the_vow"), "an unidentified relic isn't recorded")
	relic.identified = true
	Codex.record_item(relic)
	runner.check(Codex.active.knows("relics", "the_vow"), "identified, it is")
	Codex.record_heard("Mags", "Sit.")
	Codex.record_heard("Mags", "Sit.")
	runner.check_eq(Codex.active.heard["Mags"].size(), 1, "a line is kept once")
	var panel := CodexPanel.new()
	for t in CodexPanel.TABS:
		panel.tab = t[0]
		panel._rebuild()
		panel.detail()
		panel.progress_text()
	panel.tab = "relics"
	panel._rebuild()
	runner.check_eq(panel.detail()["title"], "The Vow", "the relic's entry")
	Codex.active = null
	panel.free()


func test_codex_saves_apart() -> void:
	var real := SaveGame.path
	SaveGame.path = "user://saves/test_codex.json"
	runner.check(SaveGame.codex_path() != "user://saves/codex.json", "a test's codex never touches the real one")
	var c := Codex.new()
	c.kills["husk"] = 30
	c.note("hronir", "signal")
	c.note("logs", "halcyon_entry")
	c.hear("ARCHIVE", "STATE YOUR QUERY.")
	SaveGame.write_codex(c)
	var back := SaveGame.read_codex()
	runner.check(back.kills_of("husk") == 30 and back.knows("hronir", "signal") and back.knows("logs", "halcyon_entry"), "kills and records survive")
	runner.check_eq(back.heard["ARCHIVE"][0], "STATE YOUR QUERY.", "and what people said")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.codex_path()))
	runner.check_eq(SaveGame.read_codex().kills.size(), 0, "no file: an empty codex")
	SaveGame.path = real
	runner.check_eq(SaveGame.codex_path(), "user://saves/codex.json", "the real game's codex")


func _box(items: Array) -> Inventory:
	var box := Zahir.new_box()
	for item in items:
		Zahir.put(box, item)
	return box
