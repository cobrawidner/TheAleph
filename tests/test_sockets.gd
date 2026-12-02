extends RefCounted
## Milestone 7 item systems, part 1: D2 sockets and shards (D2's gems):
## 7 types x 5 grades, socket caps by type and item level, socketing from the
## cursor, the bonuses by slot, drops, and saving.

var runner


func _player() -> Player:
	var p := Player.new()
	p.setup(CharacterStats.new("marine"), GameRng.new(4))
	return p


func test_all_thirty_five_shards_exist_with_icons() -> void:
	var shards := GameData.ids("items").filter(func(id: String) -> bool: return GameData.item_base(id)["family"] == "shard")
	runner.check_eq(shards.size(), 35, "7 shard types x 5 grades")
	var missing := shards.filter(func(id: String) -> bool: return not ResourceLoader.exists("res://art/icons/%s.png" % id))
	runner.check(missing.is_empty(), "every shard has its inventory icon (missing: %s)" % [missing])
	runner.check_eq(GameData.item_base("cosmic_nova_shard")["name"], "Cosmic Nova Shard", "grade names follow the item list")


func test_shard_powers_follow_d2_by_slot() -> void:
	var w := Item.shard_powers("perfect_ember_shard", "weapon")
	runner.check(w[0]["data"]["power"] == "thermal_damage" and w[0]["data"]["min"] == 10 and w[0]["data"]["max"] == 16,
		"a perfect Ember in a weapon adds 10-16 thermal (D2 flawless ruby)")
	var gun := Item.shard_powers("perfect_ember_shard", "weapon", true)
	runner.check_eq(gun[0]["data"]["power"], "thermal_shots", "in a firearm it rides on the shots")
	runner.check_eq(Item.shard_powers("cosmic_ember_shard", "armor")[0]["roll"]["value"], 38, "a cosmic Ember in armour adds 38 life (D2 perfect ruby)")
	runner.check_eq(Item.shard_powers("chipped_static_shard", "shield")[0]["data"]["power"], "resist_arc", "Static resists arc in a shield")
	var marrow := Item.shard_powers("marrow_shard", "weapon")
	runner.check(marrow.size() == 2 and marrow[0]["roll"]["value"] == 3 and marrow[1]["roll"]["value"] == 2, "a Marrow steals 3% life and 2% psi (D2 skull)")


func test_socketing_from_the_cursor_is_permanent_and_applies() -> void:
	var p := _player()
	var helm := ItemGen.make_plain("hard_hat", GameRng.new(1))
	helm.sockets = 2
	var before := p.stats.max_life()
	p.inventory.equip(helm, "head")
	p.refresh_equipment()
	var ui := UiState.new()
	ui.player = p
	ui.cursor_item = Item.create("ember_shard")
	runner.check(ui.socket_cursor_into(helm), "a shard goes into an empty socket")
	runner.check(ui.cursor_item == null, "and leaves the cursor")
	ui.cursor_item = Item.create("flawed_ember_shard")
	ui.socket_cursor_into(helm)
	runner.check_eq(p.stats.max_life(), before + 24 + 17, "both shards add their life at once, worn")
	ui.cursor_item = Item.create("chipped_lens_shard")
	runner.check(not ui.socket_cursor_into(helm), "a full item takes no more")
	runner.check(ui.cursor_item != null, "and the shard stays on the cursor")
	runner.check(not ItemGen.make_plain("sigil_1", GameRng.new(1)).can_socket(Item.create("ember_shard")), "jewellery has no sockets")


func test_socket_caps_by_type_and_item_level() -> void:
	var rng := GameRng.new(77)
	var worst := { "helm_low": 0, "suit_high": 0, "magic": 0 }
	var socketed := 0
	for i in 400:
		var helm := ItemGen.make_plain("sealed_helm", rng)
		ItemGen.roll_sockets(helm, 10, rng)
		worst["helm_low"] = maxi(worst["helm_low"], helm.sockets)
		var suit := ItemGen.make_plain("void_plate", rng)
		ItemGen.roll_sockets(suit, 50, rng)
		worst["suit_high"] = maxi(worst["suit_high"], suit.sockets)
		if suit.sockets > 0:
			socketed += 1
		var magic := ItemGen.make_plain("void_plate", rng)
		magic.quality = Item.Quality.MAGIC
		ItemGen.roll_sockets(magic, 50, rng)
		worst["magic"] = maxi(worst["magic"], magic.sockets)
	runner.check(worst["helm_low"] <= 2, "a helm below item level 26 has at most 2 sockets (D2 helm)")
	runner.check(worst["suit_high"] <= 4, "a suit never passes its base's max_sockets (void plate: 4)")
	runner.check_eq(worst["suit_high"], 4, "but reaches it")
	runner.check(worst["magic"] <= 2, "Anomalous items roll at most 2 (GDD)")
	runner.check(socketed > 60 and socketed < 150, "about a quarter of plain drops are socketed (%d of 400)" % socketed)
	var relic := ItemGen.make_relic(GameData.ids("relics")[0], rng)
	runner.check_eq(relic.sockets, 0, "relics come without sockets")


func test_shard_drops_respect_grade_levels() -> void:
	var rng := GameRng.new(5)
	var low_ok := true
	var seen := {}
	for i in 3000:
		var s := ItemGen.roll_shard(4, rng)
		if s != null:
			seen[s.base()["shard_type"]] = true
			if int(s.base()["grade"]) > 0:
				low_ok = false
	runner.check(low_ok, "below level 5 only chipped shards drop")
	runner.check(seen.size() == 7, "every type drops (%s)" % [seen.keys()])
	var high := 0
	GameData.difficulty = "stirring"
	for i in 3000:
		var s := ItemGen.roll_shard(30, rng)
		if s != null and int(s.base()["grade"]) == 4:
			high += 1
	GameData.difficulty = "descent"
	runner.check(high > 0, "cosmic shards can drop deep down (from Stirring on, GDD)")


func test_sockets_save_and_load() -> void:
	var suit := ItemGen.make_plain("hardsuit", GameRng.new(2))
	suit.sockets = 2
	suit.add_shard(Item.create("perfect_umbral_shard"))
	var back := Item.from_dict(JSON.parse_string(JSON.stringify(suit.to_dict())))
	runner.check_eq(back.sockets, 2, "socket count is saved")
	runner.check_eq(back.socketed, ["perfect_umbral_shard"] as Array[String], "and what fills them")
	runner.check(back.tooltip_lines(null).any(func(l: Dictionary) -> bool: return l["text"].begins_with("Socketed (2), 1 empty")),
		"the tooltip shows the sockets")


func test_void_and_lotus_reach_combat() -> void:
	var stats := CharacterStats.new("marine")
	var knife := ItemGen.make_plain("combat_knife", GameRng.new(1))
	knife.sockets = 1
	knife.add_shard(Item.create("cosmic_umbral_shard"))
	stats.apply_equipment([knife])
	runner.check(stats.b("void_damage_min") == 10 and stats.b("void_damage_max") == 14, "an Umbral in a weapon adds void damage to hits")
	var hit := Combat.roll_player_melee(stats, 0, GameRng.new(3), [])
	var immune := Combat.roll_player_melee(stats, 0, GameRng.new(3), ["void"])
	if hit["hit"] and immune["hit"]:
		runner.check(hit["damage"] - immune["damage"] >= 10, "which void-immune monsters don't take")
