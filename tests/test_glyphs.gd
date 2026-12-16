extends RefCounted
## Milestone 7 item systems, part 2: glyphs (D2 runes) and Hronir (D2
## runewords): drops gated by item level and difficulty, D2's runeword rules,
## and the Borges rule that a Hronir only forms once learned.

var runner


func _player() -> Player:
	var p := Player.new()
	p.setup(CharacterStats.new("marine"), GameRng.new(4))
	return p


func _socketed(base_id: String, sockets: int, glyphs: Array) -> Item:
	var item := ItemGen.make_plain(base_id, GameRng.new(1))
	item.sockets = sockets
	for g: String in glyphs:
		item.add_shard(Item.create(g + "_glyph"))
	return item


func test_twelve_glyphs_with_icons() -> void:
	var glyphs := GameData.ids("items").filter(func(id: String) -> bool: return GameData.item_base(id)["family"] == "glyph")
	runner.check_eq(glyphs.size(), 12, "the GDD's 12 glyphs")
	runner.check(glyphs.all(func(id: String) -> bool: return ResourceLoader.exists("res://art/icons/%s.png" % id)), "each has its icon")


func test_glyph_drops_gate_on_level_and_difficulty() -> void:
	var rng := GameRng.new(9)
	var low := {}
	var deep := 0
	var seen_deep := {}
	for i in 6000:
		var g := ItemGen.roll_glyph(3, rng)
		if g != null:
			low[g.base_id] = true
		var d := ItemGen.roll_glyph(40, rng)
		if d != null:
			seen_deep[g.base_id if false else d.base_id] = true
			deep = maxi(deep, int(d.base()["glyph_index"]))
	runner.check(low.keys() == ["aen_glyph"], "at item level 3 only Aen can drop (%s)" % [low.keys()])
	runner.check_eq(deep, 8, "on Descent nothing above Ymm (glyph 9) drops, however deep")
	runner.check(seen_deep.size() == 9, "and all of glyphs 1-9 do")


func test_a_hronir_forms_only_once_learned() -> void:
	var p := _player()
	var helm := _socketed("hard_hat", 2, ["aen", "siva"])
	runner.check_eq(Hronir.spelled_by(helm), "lantern", "Aen Siva in a two-socket helmet spells Lantern")
	runner.check(not Hronir.form(helm, p.stats.hronir_known), "but it isn't expected yet, so nothing forms")
	runner.check_eq(helm.display_name(), "Hard hat", "and the helmet keeps its name")
	p.inventory.auto_place(helm)
	runner.check(p.learn_hronir("lantern"), "learning it")
	runner.check_eq(helm.hronir_id, "lantern", "transforms the helmet already holding it")
	runner.check_eq(helm.display_name(), "Lantern", "named for the Hronir")
	runner.check_eq(helm.name_color(), Item.NAME_GOLD, "in gold, as D2 runewords")
	runner.check(not p.learn_hronir("lantern"), "learning it twice does nothing")


func test_runeword_rules() -> void:
	runner.check_eq(Hronir.spelled_by(_socketed("hard_hat", 2, ["siva", "aen"])), "", "glyphs out of order spell nothing")
	runner.check_eq(Hronir.spelled_by(_socketed("hard_hat", 3, ["aen", "siva"])), "", "an empty socket left over spells nothing")
	runner.check_eq(Hronir.spelled_by(_socketed("hardsuit", 2, ["aen", "siva"])), "", "the wrong kind of base spells nothing")
	var magic := _socketed("hard_hat", 2, ["aen", "siva"])
	magic.quality = Item.Quality.MAGIC
	runner.check_eq(Hronir.spelled_by(magic), "", "only Standard (white) items can become a Hronir")
	var mixed := ItemGen.make_plain("hard_hat", GameRng.new(1))
	mixed.sockets = 2
	mixed.add_shard(Item.create("aen_glyph"))
	mixed.add_shard(Item.create("ember_shard"))
	runner.check_eq(Hronir.spelled_by(mixed), "", "a shard among the glyphs spells nothing")


func test_socketing_the_last_glyph_forms_it() -> void:
	var p := _player()
	p.stats.hronir_known.append("bulkhead")
	var suit := ItemGen.make_plain("hardsuit", GameRng.new(1))
	suit.sockets = 3
	var base_armor := suit.effective_armor()
	var ui := UiState.new()
	ui.player = p
	for g in ["kesh", "ruul", "kesh"]:
		ui.cursor_item = Item.create(g + "_glyph")
		ui.socket_cursor_into(suit)
	runner.check_eq(suit.hronir_id, "bulkhead", "the third glyph forms Bulkhead")
	runner.check_eq(suit.effective_armor(), base_armor + base_armor * (15 + 15 + 60) / 100, "two Kesh glyphs and Bulkhead raise its armour by 90%")
	p.inventory.equip(suit, "body")
	p.refresh_equipment()
	runner.check(p.stats.b("no_knockback") > 0 and p.stats.b("resist_all") == 15, "worn, it stops knockback and resists all by 15%")


func test_echo_carries_chain_arc_charges() -> void:
	var staff := _socketed("neural_staff", 3, ["drex", "nul", "siva"])
	runner.check(Hronir.form(staff, ["echo"]), "Drex Nul Siva in a psi-staff forms Echo")
	runner.check(staff.pattern == "chain_arc" and staff.charges == 30, "with 30 charges of Chain Arc")


func test_inscribed_data_core_teaches() -> void:
	var p := _player()
	var core := Item.create("data_core_1")
	core.teaches_hronir = "signal"
	p.inventory.auto_place(core)
	runner.check_eq(core.display_name(), "Inscribed data-core", "an inscribed core doesn't say what it holds")
	p.read_data_core(core)
	runner.check("signal" in p.stats.hronir_known, "reading it teaches the Hronir")
	runner.check(not (core in p.inventory.all_items()), "and uses it up")
	var rng := GameRng.new(3)
	var inscribed := 0
	for i in 400:
		var c := ItemGen.generate("data_core_1", 12, rng)
		if c.teaches_hronir != "":
			inscribed += 1
			runner.check(int(Hronir.data(c.teaches_hronir)["min_level"]) <= 12, "only Hronir allowed at its level")
	runner.check(inscribed > 20 and inscribed < 90, "about one dropped data-core in eight is inscribed (%d of 400)" % inscribed)


func test_zhae_ignores_armor_and_hronir_save() -> void:
	var stats := CharacterStats.new("marine")
	var knife := _socketed("combat_knife", 1, ["zhae"])
	stats.apply_equipment([knife])
	runner.check_eq(Combat.player_melee_hit_chance(stats, 200), Combat.player_melee_hit_chance(stats, 0), "a Zhae glyph ignores the target's armour")
	var helm := _socketed("hard_hat", 2, ["aen", "siva"])
	Hronir.form(helm, ["lantern"])
	var back := Item.from_dict(JSON.parse_string(JSON.stringify(helm.to_dict())))
	runner.check_eq(back.hronir_id, "lantern", "a formed Hronir is saved")
	stats.hronir_known.append("lantern")
	var s := SaveGame.stats_from_dict(JSON.parse_string(JSON.stringify(SaveGame.stats_to_dict(stats))))
	runner.check_eq(s.hronir_known, ["lantern"] as Array[String], "and so is what the character has learned")


func test_name_colours_follow_d2() -> void:
	var plain := ItemGen.make_plain("hard_hat", GameRng.new(1))
	runner.check_eq(plain.name_color(), Item.NAME_WHITE, "a plain item is white")
	plain.sockets = 2
	runner.check_eq(plain.name_color(), Item.NAME_GREY, "with sockets it turns grey")
	plain.quality = Item.Quality.MAGIC
	runner.check_eq(plain.name_color(), Item.NAME_BLUE, "a magic item stays blue even socketed")
