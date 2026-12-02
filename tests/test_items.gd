extends RefCounted
## Item data, D1 generation rules, and how equipment changes stats.

var runner


func test_every_affix_power_has_text() -> void:
	for id in GameData.ids("affixes"):
		var data := GameData.affix(id)
		var roll := { "value": 1, "to_hit": 1 }
		var text: Array[String] = Item.effect_text(data, roll)
		runner.check(not text[0].begins_with("(unknown"), "%s has no text for %s" % [id, data["power"]])


func test_every_item_base_is_complete() -> void:
	for id in GameData.ids("items"):
		var b := GameData.item_base(id)
		runner.check(b.has("name") and b.has("size") and b.has("family"), "%s is missing fields" % id)
		if b.has("slot"):
			runner.check(b.has("affix_group") and b.has("durability"), "%s equipment fields" % id)


func test_every_item_has_icon_art() -> void:
	var rng := GameRng.new(4)
	for id in GameData.ids("items"):
		var b := GameData.item_base(id)
		for look in b.get("looks", [0]).size():
			var item := ItemGen.make_plain(id, rng)
			item.look = look
			if item.is_gold():
				for amount in [10, 1500, 4000]:
					item.quantity = amount
					runner.check(ItemIcons.texture(item) != null, "no icon for %d credits" % amount)
				continue
			if item.is_data_core():
				for pattern in ["", "ember_lance", "arc_spark"]:
					item.pattern = pattern
					runner.check(ItemIcons.texture(item) != null, "no icon for data core %s" % pattern)
				continue
			runner.check(ItemIcons.texture(item) != null, "no icon for %s look %d (%s)" % [id, look, ItemIcons.icon_name(item)])
	for relic_id in GameData.ids("relics"):
		var relic := ItemGen.make_relic(relic_id, rng)
		runner.check(ItemIcons.texture(relic) != null, "no icon for relic %s" % relic_id)


func test_icons_match_inventory_cells() -> void:
	# Each icon is 29 px per cell of the item's size, so it fills its inventory slot.
	var rng := GameRng.new(5)
	for id in GameData.ids("items"):
		var item := ItemGen.make_plain(id, rng)
		var tex := ItemIcons.texture(item)
		# Quest items borrow art drawn for another size (the Zahir uses the 1x1 tesseract).
		if tex == null or GameData.item_base(id)["family"] == "quest":
			continue
		var size: Array = GameData.item_base(id)["size"]
		runner.check(tex.get_size() == Vector2(int(size[0]) * 29, int(size[1]) * 29),
			"%s icon is %s, cells %s" % [id, tex.get_size(), size])


func test_bases_respect_monster_level() -> void:
	var rng := GameRng.new(1)
	for level in [1, 3, 8]:
		for i in 300:
			var id := ItemGen.pick_base(level, rng)
			runner.check(int(GameData.item_base(id)["quality_level"]) <= level, "%s dropped at level %d" % [id, level])


func test_affixes_respect_item_level() -> void:
	var rng := GameRng.new(2)
	for i in 600:
		var level := rng.range_int(1, 30)
		var item := ItemGen.generate("combat_knife", level, rng, true)
		var lo := mini(level / 2, 25)
		for a in item.affixes():
			var affix_level := int(a["data"]["level"])
			runner.check(affix_level >= lo and affix_level <= level,
				"affix level %d outside %d..%d" % [affix_level, lo, level])
			runner.check("weapon" in a["data"]["groups"], "affix not allowed on a blade")


func test_magic_items_drop_unidentified_and_jewelry_is_always_magic() -> void:
	var rng := GameRng.new(3)
	for i in 200:
		var ring := ItemGen.generate("neural_ring_1", 10, rng)
		runner.check(ring.quality in [Item.Quality.MAGIC, Item.Quality.SET, Item.Quality.RELIC], "rings always roll affixes (or are a set piece or relic)")
		runner.check(not ring.identified, "magic items drop unidentified")
	var plain := 0
	for i in 400:
		var item := ItemGen.generate("hard_hat", 1, rng)
		if item.quality == Item.Quality.NORMAL:
			plain += 1
			runner.check(item.identified, "normal items need no identifying")
	# Level 1: magic if roll <= 10 (11%) or a second roll <= 1 (2%): about 87% stay plain.
	runner.check(plain > 310 and plain < 380, "plain hard hats at level 1: %d / 400" % plain)


func test_good_prefix_never_pairs_with_evil_suffix() -> void:
	var rng := GameRng.new(4)
	for i in 3000:
		var item := ItemGen.generate("padded_jumpsuit", 20, rng, true)
		if item.prefix_id == "" or item.suffix_id == "":
			continue
		var pre: String = GameData.affix(item.prefix_id)["alignment"]
		var suf: String = GameData.affix(item.suffix_id)["alignment"]
		runner.check(not (pre == "good" and suf == "evil") and not (pre == "evil" and suf == "good"),
			"%s with %s" % [item.prefix_id, item.suffix_id])


func test_dropped_durability_is_worn() -> void:
	var rng := GameRng.new(5)
	for i in 200:
		var item := ItemGen.generate("flak_vest", 7, rng)
		if item.indestructible or item.quality == Item.Quality.RELIC:
			continue  # D1: uniques skip ItemRndDur
		runner.check(item.durability >= 1 and item.durability <= item.max_durability, "durability in range")
		runner.check(item.durability <= maxi(item.max_durability / 4 + item.max_durability / 2, 1), "D1 ItemRndDur cap")


func test_monster_drop_odds_match_d1() -> void:
	var rng := GameRng.new(6)
	var drops := 0
	var gold := 0
	for i in 20000:
		var item := ItemGen.roll_monster_drop(1, 1, rng)
		if item == null:
			continue
		drops += 1
		if item.is_gold():
			gold += 1
			runner.check(item.quantity >= 5 and item.quantity <= 14, "level-1 credits %d" % item.quantity)
	runner.check(abs(drops - 8200) < 300, "about 41%% of kills drop: %d / 20000" % drops)
	runner.check(abs(gold - drops * 0.74) < 250, "about 74%% of drops are credits: %d of %d" % [gold, drops])


func test_equipment_changes_stats() -> void:
	var rng := GameRng.new(7)
	var marine := CharacterStats.new("marine")
	var vest := ItemGen.make_plain("padded_jumpsuit", rng)
	var ring := Item.create("neural_ring_1")
	ring.quality = Item.Quality.MAGIC
	ring.suffix_id = "suf_endurance"
	ring.rolls["suffix"] = { "value": 5 }
	marine.apply_equipment([vest, ring])
	runner.check_eq(marine.vitality(), 30, "25 + 5 Vit from the ring")
	runner.check_eq(marine.max_life(), 80.0, "items give the Marine 2 life per Vit")
	runner.check_eq(marine.armor_class(), vest.armor + 4, "vest armor + Dex / 5")


func test_unmet_requirements_give_nothing() -> void:
	var rng := GameRng.new(8)
	var psion := CharacterStats.new("psion")
	var maul := ItemGen.make_plain("seismic_maul", rng)  # needs 55 Str
	psion.apply_equipment([maul])
	runner.check(not psion.meets_requirements(maul), "Psion is too weak")
	runner.check_eq(psion.weapon_max_damage, 1, "an unusable weapon counts as bare hands")


func test_affix_bonuses_add_up() -> void:
	var marine := CharacterStats.new("marine")
	var sword := Item.create("combat_knife")
	sword.quality = Item.Quality.MAGIC
	sword.prefix_id = "pre_tempered"
	sword.rolls["prefix"] = { "value": 30, "to_hit": 4 }
	sword.suffix_id = "suf_mass"
	sword.rolls["suffix"] = { "value": 2 }
	marine.apply_equipment([sword])
	runner.check_eq(marine.b("damage_percent"), 30, "+30% damage")
	runner.check_eq(marine.melee_to_hit(), 85, "81 + 4 to hit")
	runner.check_eq(marine.b("damage_flat"), 2, "+2 damage")


func test_healing_injector_matches_d1() -> void:
	var rng := GameRng.new(9)
	for i in 200:
		var marine := CharacterStats.new("marine")
		marine.life = 1.0
		marine.use_injector("heal", rng)
		# 70 life: (70/8 + 0..16) * 2 = 16..48 healed.
		runner.check(marine.life >= 17.0 and marine.life <= 49.0, "healed to %s" % marine.life)


func test_damage_taken_modifier_has_floor_of_one() -> void:
	var marine := CharacterStats.new("marine")
	marine.bonus["damage_taken"] = -6
	runner.check_eq(marine.take_damage(3.0), 1.0, "never below 1")
