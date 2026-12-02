extends RefCounted
## Milestone 7 item systems, part 3: the Zahir (D2's Horadric Cube) - a box
## that can't be let go, and the GDD's recipes including Communion.

var runner


func _box(items: Array) -> Inventory:
	var box := Zahir.new_box()
	for item: Item in items:
		Zahir.put(box, item)
	return box


func _contents(box: Inventory) -> Array[String]:
	var ids: Array[String] = []
	for e in box.grid:
		ids.append(e["item"].base_id)
	return ids


func test_box_is_three_by_four_and_bound() -> void:
	var box := Zahir.new_box()
	runner.check(box.columns == 3 and box.rows == 4, "the Zahir opens to a 3 x 4 grid")
	runner.check(Item.create("zahir").is_bound(), "it can't be let go")
	var p := Player.new()
	p.setup(CharacterStats.new("marine"), GameRng.new(1))
	var ui := UiState.new()
	ui.player = p
	for i in 60:
		p.inventory.auto_place(Item.create("ember_shard"))
	ui.cursor_item = Item.create("zahir")
	ui.stow_cursor()
	runner.check(ui.cursor_item != null and ui.cursor_item.is_zahir(), "with nowhere to put it, it stays on the cursor rather than falling")


func test_refine_shard_and_upgrade_glyph() -> void:
	var rng := GameRng.new(1)
	var box := _box([Item.create("flawed_static_shard"), Item.create("flawed_static_shard"), Item.create("flawed_static_shard")])
	runner.check(Zahir.transmute(box, rng) != "", "3 flawed Static shards transmute")
	runner.check_eq(_contents(box), ["static_shard"] as Array[String], "into 1 Static shard")
	box = _box([Item.create("cosmic_lens_shard"), Item.create("cosmic_lens_shard"), Item.create("cosmic_lens_shard")])
	runner.check_eq(Zahir.transmute(box, rng), "", "cosmic is the top grade")
	box = _box([Item.create("aen_glyph"), Item.create("aen_glyph"), Item.create("aen_glyph")])
	Zahir.transmute(box, rng)
	runner.check_eq(_contents(box), ["vor_glyph"] as Array[String], "3 Aen make 1 Vor")
	box = _box([Item.create("nul_glyph"), Item.create("nul_glyph"), Item.create("nul_glyph")])
	runner.check_eq(Zahir.transmute(box, rng), "", "from glyph 7 up three alone do nothing")
	box = _box([Item.create("nul_glyph"), Item.create("nul_glyph"), Item.create("nul_glyph"), Item.create("perfect_ember_shard")])
	Zahir.transmute(box, rng)
	runner.check_eq(_contents(box), ["qath_glyph"] as Array[String], "with a perfect shard, 3 Nul make 1 Qath")


func test_reroll_and_open_sockets() -> void:
	var rng := GameRng.new(4)
	var knife := ItemGen.generate("combat_knife", 20, rng, true)
	var before := [knife.prefix_id, knife.suffix_id, knife.rolls.duplicate(true)]
	var changed := false
	for i in 5:
		var box := _box([knife, Item.create("cosmic_ember_shard"), Item.create("cosmic_lens_shard"), Item.create("cosmic_nova_shard")])
		Zahir.transmute(box, rng)
		runner.check_eq(_contents(box), ["combat_knife"] as Array[String], "rerolling keeps the base and uses up the shards")
		if [knife.prefix_id, knife.suffix_id, knife.rolls] != before:
			changed = true
	runner.check(changed and knife.quality == Item.Quality.MAGIC, "and gives it new affixes")
	var suit := ItemGen.make_plain("void_plate", rng)
	suit.ilvl = 30
	var box := _box([suit, Item.create("chipped_nova_shard"), Item.create("perfect_lens_shard")])
	Zahir.transmute(box, rng)
	runner.check_eq(suit.sockets, 4, "Open Sockets gives the most its type and item level allow (void plate: 4)")
	var helm := ItemGen.make_plain("sealed_helm", rng)
	helm.ilvl = 10
	box = _box([helm, Item.create("nova_shard"), Item.create("perfect_lens_shard")])
	Zahir.transmute(box, rng)
	runner.check_eq(helm.sockets, 2, "never above D2's cap for the item level (a helm below 26: 2)")


func test_extract_repair_concentrate() -> void:
	var rng := GameRng.new(2)
	var helm := ItemGen.make_plain("hard_hat", rng)
	helm.sockets = 2
	helm.add_shard(Item.create("aen_glyph"))
	helm.add_shard(Item.create("siva_glyph"))
	Hronir.form(helm, ["lantern"])
	var box := _box([helm, Item.create("umbral_shard")])
	Zahir.transmute(box, rng)
	runner.check(helm.socketed.is_empty() and helm.sockets == 2 and helm.hronir_id == "", "Extract empties the sockets and undoes the Hronir")
	var suit := ItemGen.make_plain("hardsuit", rng)
	suit.durability = 3
	box = _box([suit, Item.create("chipped_ember_shard")])
	Zahir.transmute(box, rng)
	runner.check_eq(suit.durability, suit.max_durability, "Field Repair restores full durability")
	box = _box([Item.create("healing_injector"), Item.create("minor_healing_injector"), Item.create("full_healing_injector")])
	Zahir.transmute(box, rng)
	runner.check_eq(_contents(box), ["full_restore_injector"] as Array[String], "3 healing injectors concentrate into a full-restore")
	box = _box([Item.create("healing_injector"), Item.create("ember_shard")])
	runner.check_eq(Zahir.transmute(box, rng), "", "anything else: nothing happens")
	runner.check_eq(box.grid.size(), 2, "and nothing is lost")


func test_communion() -> void:
	var rng := GameRng.new(8)
	var outcomes := { "power": 0, "curse": 0, "consumed": 0 }
	for i in 300:
		var ring := ItemGen.generate("neural_ring_1", 20, rng, true)
		if ring.quality == Item.Quality.RELIC:
			continue  # GDD: Communion takes Anomalous and set items only
		var box := _box([ring, Item.create("cosmic_umbral_shard")])
		Zahir.transmute(box, rng)
		if box.grid.is_empty():
			outcomes["consumed"] += 1
		elif int(ring.communion["value"]) < 0 or ring.communion["power"] == "damage_taken":
			outcomes["curse"] += 1
		else:
			outcomes["power"] += 1
		if not box.grid.is_empty():
			runner.check(ring.communed, "a communed item is marked")
	runner.check(outcomes["power"] > 100 and outcomes["curse"] > 70 and outcomes["consumed"] > 30,
		"power, curse and loss all happen at about the data's odds (%s)" % [outcomes])
	var ring := ItemGen.generate("neural_ring_1", 20, rng, true)
	ring.communed = true
	var box := _box([ring, Item.create("cosmic_umbral_shard")])
	runner.check_eq(Zahir.transmute(box, rng), "", "and can't be communed again")
	var stats := CharacterStats.new("marine")
	var helm := ItemGen.generate("hard_hat", 20, rng, true)
	helm.communion = { "power": "life", "value": 50 }
	var without := CharacterStats.new("marine")
	without.apply_equipment([ItemGen.generate("hard_hat", 1, GameRng.new(1))])
	stats.apply_equipment([helm])
	runner.check(stats.b("life") >= 50, "its extra property counts when worn")


func test_box_contents_are_saved() -> void:
	var zahir := Item.create("zahir")
	Zahir.put(zahir.zahir_box(), Item.create("perfect_ember_shard"))
	var back := Item.from_dict(JSON.parse_string(JSON.stringify(zahir.to_dict())))
	runner.check_eq(_contents(back.zahir_box()), ["perfect_ember_shard"] as Array[String], "what's in the Zahir is saved with it")
	runner.check(back.zahir_box().columns == 3, "and the box keeps its 3 x 4 shape")
