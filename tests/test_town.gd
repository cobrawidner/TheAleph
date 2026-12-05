extends RefCounted
## Prices, store stock, durability wear and saving (Milestone 4).

var runner


func _plain(id: String) -> Item:
	return ItemGen.make_plain(id, GameRng.new(1))


func test_prices_match_d1() -> void:
	var machete := _plain("combat_knife")  # D1 Short Sword, value 120
	runner.check_eq(Pricing.buy_price(machete), 120, "buy at full value")
	runner.check_eq(Pricing.sell_price(machete), 30, "sell at a quarter")
	machete.durability = machete.max_durability / 2  # 24 -> 12
	runner.check_eq(Pricing.repair_cost(machete), 30, "120 * 12 / 48")
	machete.durability = machete.max_durability
	runner.check_eq(Pricing.repair_cost(machete), 0, "nothing to repair")
	runner.check_eq(Pricing.identify_cost(), 100, "ARCHIVE charges 100")


func test_magic_value_uses_affixes_once_identified() -> void:
	var sword := Item.create("combat_knife")
	sword.quality = Item.Quality.MAGIC
	sword.suffix_id = "suf_brawn"  # +1-5 Str, value 200-1000, x2
	sword.rolls["suffix"] = { "value": 5 }
	runner.check_eq(Pricing.magic_value(sword), 1000 + 2 * 120, "add 1000 at max roll, plus 2x base")
	sword.identified = false
	runner.check_eq(Pricing.sell_price(sword), 30, "unidentified sells as the plain base")
	sword.identified = true
	runner.check_eq(Pricing.sell_price(sword), 310, "identified sells at a quarter of 1240")


func test_cursed_items_are_nearly_worthless() -> void:
	var sword := Item.create("combat_knife")
	sword.quality = Item.Quality.MAGIC
	sword.prefix_id = "pre_faulty"
	sword.rolls["prefix"] = { "value": -30 }
	runner.check(Pricing.magic_value(sword) <= 1, "curses divide the value away")


func test_stock_level_follows_depth() -> void:
	runner.check_eq(Pricing.stock_level(0), 6, "minimum 6")
	runner.check_eq(Pricing.stock_level(8), 10, "deepest + 2")
	runner.check_eq(Pricing.stock_level(16), 16, "maximum 16")


func test_fabricator_basic_stock() -> void:
	var stock := Vendors.fabricator_basic(6, GameRng.new(5))
	runner.check(stock.size() >= 10 and stock.size() <= 19, "10-19 items, got %d" % stock.size())
	for item in stock:
		runner.check(item.is_equipment() and item.quality == Item.Quality.NORMAL, "plain gear only")
		runner.check(int(item.base()["quality_level"]) <= 6, "%s too advanced" % item.base_id)
		runner.check(item.durability == item.max_durability, "new, not worn")


func test_premium_stock_is_identified_magic() -> void:
	var stock := Vendors.fabricator_premium(5, GameRng.new(6))
	runner.check_eq(stock.size(), 6, "six premium items")
	for item in stock:
		runner.check(item.quality == Item.Quality.MAGIC and item.identified, "identified magic")
		for a in item.affixes():
			runner.check(a["data"]["good"], "no curses at the Fabricator")


func test_premium_shifts_on_level_up() -> void:
	var stores := TownStores.new()
	stores.update_premium(5, GameRng.new(7))
	var keep: Item = stores.fabricator_premium[2]
	stores.update_premium(6, GameRng.new(8))
	runner.check_eq(stores.fabricator_premium[0], keep, "slot 2 moves to slot 0, as in D1")
	runner.check_eq(stores.premium_level, 6, "premium level follows the character")


func test_medic_always_has_injectors() -> void:
	var stores := TownStores.new()
	stores.refresh_basic(1, GameRng.new(9))
	var ids := stores.medic.slice(0, 4).map(func(i: Item) -> String: return i.base_id)
	runner.check_eq(ids, ["minor_healing_injector", "lesser_healing_injector", "healing_injector", "full_healing_injector"], "all four sizes pinned")
	var first: Item = stores.medic[0]
	var bought := stores.take(stores.medic, first)
	runner.check(stores.medic[0] == first and bought != first, "pinned items never run out")


func test_smaller_injectors_restore_less() -> void:
	var totals := {}
	for potency in [0.5, 1.0]:
		var sum := 0.0
		var rng := GameRng.new(21)
		for i in 300:
			var s := CharacterStats.new("marine")
			s.life = 1.0
			s.use_injector("heal", rng, potency)
			sum += s.life - 1.0
		totals[potency] = sum
	runner.check(abs(totals[0.5] / totals[1.0] - 0.5) < 0.05, "a minor injector restores about half")


func test_stat_serum_raises_base_stat_up_to_class_max() -> void:
	var s := CharacterStats.new("psion")
	runner.check(s.use_serum("str"), "serum works")
	runner.check_eq(s.base_str, 16, "15 + 1")
	s.base_str = 45
	runner.check(not s.use_serum("str"), "Psion strength caps at 45")
	runner.check_eq(s.base_str, 45, "unchanged at the cap")


func test_jewelry_rolls_one_of_three_looks() -> void:
	var seen := {}
	var rng := GameRng.new(22)
	for i in 60:
		var amulet := ItemGen.generate("sigil_1", 10, rng)
		seen[amulet.base_name()] = true
	runner.check_eq(seen.size(), 3, "Bio-sigil, Glyph-sigil and Choir sigil all appear")


func test_spend_gold_takes_from_stacks() -> void:
	var inv := Inventory.new()
	inv.add_gold(7000)
	runner.check(inv.spend_gold(6500), "affordable")
	runner.check_eq(inv.gold(), 500, "remaining")
	runner.check(not inv.spend_gold(501), "too dear")
	runner.check_eq(inv.gold(), 500, "nothing taken on failure")


func test_items_break_at_zero_durability() -> void:
	var player := Player.new()
	player.setup(CharacterStats.new("marine"), GameRng.new(10))
	var machete: Item = player.inventory.equipped["left_hand"]
	machete.durability = 1
	player._wear(machete)
	runner.check(not player.inventory.equipped.has("left_hand"), "broken weapon is gone")
	runner.check_eq(player.stats.weapon_max_damage, 1, "back to bare hands")
	player.free()


func test_character_save_round_trip() -> void:
	var stats := CharacterStats.new("marine")
	stats.add_xp(5000)
	stats.base_str += 5
	var inv := Inventory.new()
	var ring := ItemGen.generate("neural_ring_1", 10, GameRng.new(11))
	inv.auto_place(ring)
	inv.equip(_plain("combat_knife"), "left_hand")
	inv.add_gold(1234)
	inv.belt[3] = _plain("recall_beacon")
	var json: Dictionary = JSON.parse_string(JSON.stringify({ "s": SaveGame.stats_to_dict(stats), "i": SaveGame.inventory_to_dict(inv) }))
	var stats2 := SaveGame.stats_from_dict(json["s"])
	var inv2 := SaveGame.inventory_from_dict(json["i"])
	runner.check_eq(stats2.clvl, stats.clvl, "level")
	runner.check_eq(stats2.base_str, 35, "allocated strength")
	runner.check_eq(inv2.gold(), 1234, "credits")
	runner.check_eq(inv2.equipped["left_hand"].base_id, "combat_knife", "equipment")
	runner.check_eq(inv2.belt[3].base_id, "recall_beacon", "belt slot")
	var ring2: Item = inv2.grid.filter(func(e: Dictionary) -> bool: return e["item"].base_id == "neural_ring_1")[0]["item"]
	runner.check_eq(ring2.display_name(), ring.display_name(), "magic item survives")
	runner.check_eq(ring2.rolls, ring.rolls, "rolled values survive")


func test_level_state_round_trip() -> void:
	var tier: Dictionary = GameData.table("levels")["tiers"]["workings"]
	var make := func() -> Room:
		var r := Room.new()
		r.build(LevelGen.generate(tier, GameRng.new(12).derive("layout")), tier, 2, GameRng.new(12))
		r.populate(GameRng.new(13))
		return r
	var a: Room = make.call()
	var victim: Monster = a.monsters()[0]
	victim.start_dying()
	victim.become_corpse()
	var box: LootContainer = null
	for f in a._fixtures.values():
		if f is LootContainer:
			box = f
			break
	box.opened = true
	a.drop_item(_plain("hard_hat"), a.layout.stairs_up)
	var state: Dictionary = JSON.parse_string(JSON.stringify(a.save_state()))
	var b: Room = make.call()
	b.load_state(state)
	runner.check(not b.monsters()[0].is_alive(), "dead monster stays dead")
	runner.check_eq(b.monsters().size(), a.monsters().size(), "same monsters")
	runner.check((b.fixture_at(box.tile) as LootContainer).opened, "opened container stays open")
	runner.check_eq(b.ground_items().size(), a.ground_items().size(), "items on the floor restored, not doubled")
	a.free()
	b.free()
