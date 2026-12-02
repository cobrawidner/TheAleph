extends RefCounted
## The cursor flows behind the inventory screen: equip, swap, requirements,
## Analysis scans and injectors. Drives the same calls the panels make.

var runner


func _make_ui() -> UiState:
	var player := Player.new()
	player.setup(CharacterStats.new("marine"), GameRng.new(1))
	var ui := UiState.new()
	ui.player = player
	return ui


func _done(ui: UiState) -> void:
	ui.player.free()


func test_starting_kit_matches_d1() -> void:
	var ui := _make_ui()
	var inv := ui.inventory()
	runner.check_eq(inv.equipped["left_hand"].base_id, "combat_knife", "weapon in hand")
	runner.check_eq(inv.equipped["right_hand"].base_id, "riot_shield", "shield in hand")
	runner.check_eq(inv.gold(), 100, "100 credits")
	runner.check_eq(inv.belt.filter(func(i: Variant) -> bool: return i != null).size(), 2, "two injectors on the belt")
	runner.check(ui.player.stats.has_shield, "shield counts for blocking")
	_done(ui)


func test_equipping_from_the_cursor_swaps_and_updates_stats() -> void:
	var ui := _make_ui()
	var vest := ItemGen.make_plain("padded_jumpsuit", GameRng.new(2))
	var armor_before := ui.player.stats.armor_class()
	ui.cursor_item = vest
	ui.equip_cursor("body")
	runner.check(ui.cursor_item == null, "nothing displaced from an empty body slot")
	runner.check_eq(ui.player.stats.armor_class(), armor_before + vest.armor, "vest armor counted")
	ui.cursor_item = ItemGen.make_plain("riot_mace", GameRng.new(3))
	ui.equip_cursor("right_hand")
	runner.check(ui.cursor_item != null and ui.cursor_item.base_id == "combat_knife", "old weapon now on the cursor")
	runner.check_eq(ui.player.stats.weapon_max_damage, 8, "riot mace damage 1-8 in use")
	_done(ui)


func test_cannot_equip_without_the_strength() -> void:
	var ui := _make_ui()
	var maul := ItemGen.make_plain("seismic_maul", GameRng.new(4))  # 55 Str
	ui.cursor_item = maul
	ui.equip_cursor("left_hand")
	runner.check_eq(ui.cursor_item, maul, "still holding the maul")
	runner.check_eq(ui.inventory().equipped["left_hand"].base_id, "combat_knife", "machete untouched")
	_done(ui)


func test_wrong_slot_is_ignored() -> void:
	var ui := _make_ui()
	var hat := ItemGen.make_plain("hard_hat", GameRng.new(5))
	ui.cursor_item = hat
	ui.equip_cursor("body")
	runner.check_eq(ui.cursor_item, hat, "a hat doesn't go on the body")
	_done(ui)


func test_analysis_scan_identifies_and_is_used_up() -> void:
	var ui := _make_ui()
	var inv := ui.inventory()
	var scan := Item.create("analysis_scan")
	inv.auto_place(scan)
	var ring := ItemGen.generate("neural_ring_1", 10, GameRng.new(6))
	inv.auto_place(ring)
	ui.use(scan)
	runner.check_eq(ui.identify_with, scan, "aiming the scan")
	runner.check(ui.try_identify(ring), "click used")
	runner.check(ring.identified, "ring identified")
	runner.check(inv.belt.find(scan) < 0 and inv.entry_at(Vector2i.ZERO).get("item") != scan, "scan consumed")
	_done(ui)


func test_scan_on_a_plain_item_is_not_wasted() -> void:
	var ui := _make_ui()
	var scan := Item.create("analysis_scan")
	ui.inventory().auto_place(scan)
	ui.use(scan)
	ui.try_identify(ui.inventory().equipped["left_hand"])
	runner.check(ui.inventory().belt.has(scan), "scan kept")
	_done(ui)


func test_injector_heals_and_leaves_the_belt() -> void:
	var ui := _make_ui()
	var injector: Item = ui.inventory().belt[0]
	ui.player.stats.life = 10.0
	ui.use(injector)
	runner.check(ui.player.stats.life > 10.0, "healed")
	runner.check(not ui.inventory().belt.has(injector), "used up")
	_done(ui)


func test_panel_centers_the_held_item_on_the_mouse() -> void:
	var ui := _make_ui()
	var panel := InventoryPanel.new()
	panel.ui = ui
	var vest := ItemGen.make_plain("padded_jumpsuit", GameRng.new(7))
	ui.cursor_item = vest
	# A 2x3 vest centred on the middle of cell (6, 2) covers columns 5-6, rows 1-3.
	var point := InventoryPanel.GRID_ORIGIN + Vector2(6, 2) * InventoryPanel.CELL + Vector2(1, 14)
	panel._click_grid(Vector2i(6, 2), point)
	runner.check(ui.cursor_item == null, "placed")
	runner.check_eq(ui.inventory().entry_at(Vector2i(5, 1)).get("item"), vest, "covers (5, 1)")
	runner.check_eq(ui.inventory().entry_at(Vector2i(6, 3)).get("item"), vest, "covers (6, 3)")
	panel.free()
	_done(ui)
