extends RefCounted
## Milestone 7 item systems, part 4: set items (D2 sets) - fixed pieces on
## fixed bases, bonuses by pieces worn, the D2 drop roll.

var runner


func _piece(piece_id: String) -> Item:
	var base: String = Item.set_pieces()[piece_id]["data"]["base"]
	var item := ItemGen.make_set_piece(ItemGen.make_plain(base, GameRng.new(1)), piece_id)
	item.identified = true
	return item


func test_data_is_consistent() -> void:
	var sets: Dictionary = GameData.table("sets")["sets"]
	runner.check_eq(sets.size(), 15, "15 sets")
	var bad: Array[String] = []
	for piece_id: String in Item.set_pieces():
		var data: Dictionary = Item.set_pieces()[piece_id]["data"]
		var base := GameData.item_base(data["base"])
		if int(data["quality_level"]) < int(base["quality_level"]):
			bad.append(piece_id)
		for power: Dictionary in data["powers"]:
			if Item.effect_text(power, { "value": int(power.get("value", 0)) })[0].begins_with("(unknown"):
				bad.append("%s:%s" % [piece_id, power["power"]])
	for set_id: String in sets:
		for list: Array in sets[set_id]["bonuses"].values() + [sets[set_id]["full"]]:
			for power: Dictionary in list:
				if Item.effect_text(power, { "value": int(power.get("value", 0)) })[0].begins_with("(unknown"):
					bad.append("%s:%s" % [set_id, power["power"]])
	runner.check_eq(bad, [] as Array[String], "every piece is at or above its base's level and every power has text")


func test_piece_names_and_quality() -> void:
	var lid := _piece("foremans_lid")
	runner.check(lid.quality == Item.Quality.SET and lid.name_color() == Item.NAME_GREEN, "a set piece is green")
	runner.check_eq(lid.display_name(), "The Foreman's Lid", "and named once identified")
	lid.identified = false
	runner.check_eq(lid.display_name(), "Hard hat", "and drops unidentified")
	var back := Item.from_dict(JSON.parse_string(JSON.stringify(_piece("foremans_spanner").to_dict())))
	runner.check(back.set_piece == "foremans_spanner" and back.quality == Item.Quality.SET, "it saves and loads")


func test_bonuses_by_pieces_worn() -> void:
	var stats := CharacterStats.new("marine")
	stats.base_str = 100
	stats.base_dex = 100
	stats.apply_equipment([_piece("foremans_lid")])
	var light_one := stats.light_radius()
	runner.check_eq(stats.b("damage_percent"), 0, "one piece of the Foreman's Rig: no set bonus")
	stats.apply_equipment([_piece("foremans_lid"), _piece("foremans_spanner")])
	runner.check_eq(stats.b("damage_percent"), 15, "both pieces: +15% damage")
	runner.check_eq(stats.light_radius(), light_one + 2, "and +2 light radius")
	var detail := [_piece("detail_helmet"), _piece("detail_flak_vest"), _piece("detail_riot_shield")]
	stats.apply_equipment(detail)
	runner.check(stats.b("life") == 10 + 15 and stats.b("strength") == 10, "Security Detail at 3 pieces: the 2- and 3-piece bonuses add up")
	var armor_three := stats.item_armor
	stats.apply_equipment(detail + [_piece("detail_shock_baton")])
	runner.check(stats.item_armor > armor_three and stats.b("hit_recovery") == 2, "the full set adds +30% armor and faster hit recovery")


func test_same_piece_twice_counts_once() -> void:
	var stats := CharacterStats.new("psion")
	stats.apply_equipment([_piece("first_path"), _piece("first_path")])
	runner.check_eq(stats.b("pattern_levels"), 0, "two copies of one Forking Paths ring are one piece")
	stats.apply_equipment([_piece("first_path"), _piece("second_path")])
	runner.check_eq(stats.b("pattern_levels"), 1, "two different pieces turn on the 2-piece bonus")
	runner.check_eq(stats.set_pieces_worn("forking_paths").size(), 2, "and the tooltip sees both worn")


func test_tithe_curses_fade() -> void:
	var stats := CharacterStats.new("marine")
	stats.base_str = 200
	stats.apply_equipment([_piece("tithe_shell")])
	runner.check_eq(stats.b("damage_taken"), 2, "one Tithe piece: its curse in full")
	stats.apply_equipment([_piece("tithe_shell"), _piece("tithe_mark")])
	runner.check(stats.b("damage_taken") == 1 and stats.b("mana") == -10, "two pieces: the curses halve")
	stats.apply_equipment([_piece("tithe_shell"), _piece("tithe_mark"), _piece("crown_of_the_tithe")])
	runner.check(stats.b("damage_taken") == 0 and stats.b("mana") == 0 and stats.b("light_radius") == 0, "the whole set: they lift")
	runner.check(stats.b("void_thorns_max") == 12, "and attackers take void damage")


func test_mana_shield() -> void:
	var stats := CharacterStats.new("psion")
	stats.bonus["mana_shield"] = 10
	stats.life = 50.0
	stats.mana = 50.0
	stats.take_damage(20.0)
	runner.check(is_equal_approx(stats.life, 32.0) and is_equal_approx(stats.mana, 48.0), "Varga's full set: 10% of a hit comes out of psi")


func test_tooltip_greys_inactive_bonuses() -> void:
	var stats := CharacterStats.new("marine")
	var lid := _piece("foremans_lid")
	stats.apply_equipment([lid])
	var lines := lid.tooltip_lines(stats)
	var full := lines.filter(func(l: Dictionary) -> bool: return l["text"] == "Full set:")
	runner.check(full.size() == 1 and full[0]["color"] != Item.NAME_GREEN, "with one piece the full-set bonus is greyed out")
	stats.apply_equipment([lid, _piece("foremans_spanner")])
	lines = lid.tooltip_lines(stats)
	full = lines.filter(func(l: Dictionary) -> bool: return l["text"] == "Full set:")
	runner.check(full[0]["color"] == Item.NAME_GREEN, "and green once the set is whole")


func test_drop_roll() -> void:
	var rng := GameRng.new(5)
	var sets := 0
	for i in 20000:
		if ItemGen.generate("hard_hat", 10, rng).quality == Item.Quality.SET:
			sets += 1
	# D2 Set ratio 160/2: 128 / ((160 - 9/2) * 128) = 1 in 156.
	runner.check(sets > 80 and sets < 180, "a hard hat at ilvl 10 is a set piece about 1 time in 156 (%d in 20000)" % sets)
	var too_low := 0
	for i in 5000:
		if ItemGen.generate("mining_helmet", 5, rng).quality == Item.Quality.SET:
			too_low += 1
	runner.check_eq(too_low, 0, "never below the piece's quality level (Bore Crew Helmet: 10)")


func test_communion_takes_set_items() -> void:
	var box := Zahir.new_box()
	Zahir.put(box, _piece("foremans_lid"))
	Zahir.put(box, Item.create("cosmic_umbral_shard"))
	runner.check(Zahir.transmute(box, GameRng.new(3)) != "", "a set piece can be offered in Communion")
