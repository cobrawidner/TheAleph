extends RefCounted
## Grid placement, credits stacking, belt and equip rules.

var runner


func _plain(id: String) -> Item:
	return ItemGen.make_plain(id, GameRng.new(1))


func test_items_cannot_overlap_or_leave_the_grid() -> void:
	var inv := Inventory.new()
	var vest := _plain("padded_jumpsuit")  # 2 x 3
	runner.check(inv.place(vest, Vector2i(0, 0)), "fits at the corner")
	runner.check(not inv.place(_plain("hard_hat"), Vector2i(1, 1)), "overlaps the vest")
	runner.check(not inv.place(_plain("hard_hat"), Vector2i(9, 0)), "sticks out of the grid")
	runner.check(not inv.place(_plain("padded_jumpsuit"), Vector2i(0, 2)), "too tall for row 2")
	runner.check_eq(inv.entry_at(Vector2i(1, 2))["item"], vest, "any covered cell finds the vest")


func test_auto_place_fills_until_full() -> void:
	var inv := Inventory.new()
	var placed := 0
	while inv.auto_place(_plain("padded_jumpsuit")):
		placed += 1
	runner.check_eq(placed, 5, "five 2x3 suits fit in 10x4")


func test_credits_stack_to_5000() -> void:
	var inv := Inventory.new()
	runner.check_eq(inv.add_gold(12000), 0, "12,000 fits")
	runner.check_eq(inv.gold(), 12000, "total")
	runner.check_eq(inv.grid.size(), 3, "5000 + 5000 + 2000")
	inv.add_gold(3000)
	runner.check_eq(inv.grid.size(), 3, "tops up the partial stack first")


func test_injectors_go_to_the_belt_first() -> void:
	var inv := Inventory.new()
	runner.check(inv.auto_place(_plain("healing_injector")), "placed")
	runner.check(inv.belt[0] != null and inv.grid.is_empty(), "in the belt")
	runner.check(not inv.belt_add(_plain("hard_hat")), "gear never goes in the belt")


func test_swap_picks_up_the_single_covered_item() -> void:
	var inv := Inventory.new()
	var hat := _plain("hard_hat")
	inv.place(hat, Vector2i(0, 0))
	var result := inv.place_or_swap(_plain("mining_helmet"), Vector2i(1, 1))
	runner.check(result["ok"], "swap allowed")
	runner.check_eq(result["picked"], hat, "hat is now on the cursor")
	inv.place(_plain("hard_hat"), Vector2i(3, 0))
	var blocked := inv.place_or_swap(_plain("padded_jumpsuit"), Vector2i(2, 0))
	runner.check(not blocked["ok"], "covering two items is refused")


func test_two_handed_weapon_takes_both_hands() -> void:
	var inv := Inventory.new()
	var sword := _plain("combat_knife")
	var shield := _plain("riot_shield")
	inv.equip(sword, "left_hand")
	inv.equip(shield, "right_hand")
	var displaced := inv.equip(_plain("fire_axe"), "right_hand")
	runner.check_eq(displaced.size(), 2, "sword and shield both come off")
	runner.check_eq(inv.equipped["left_hand"].base_id, "fire_axe", "two-handers sit in the left hand")
	runner.check(not inv.equipped.has("right_hand"), "right hand empty")


func test_new_weapon_replaces_old_weapon() -> void:
	var inv := Inventory.new()
	var shield := _plain("riot_shield")
	inv.equip(_plain("combat_knife"), "left_hand")
	inv.equip(shield, "right_hand")
	var displaced := inv.equip(_plain("riot_mace"), "right_hand")
	runner.check_eq(displaced.size(), 1, "only the machete comes off")
	runner.check_eq(displaced[0].base_id, "combat_knife", "old weapon")
	runner.check_eq(inv.equipped["right_hand"], shield, "shield stays")
	runner.check_eq(inv.equipped["left_hand"].base_id, "riot_mace", "new weapon takes the weapon hand")


func test_shield_into_weapon_hand_moves_to_free_hand() -> void:
	var inv := Inventory.new()
	var sword := _plain("combat_knife")
	inv.equip(sword, "left_hand")
	var displaced := inv.equip(_plain("riot_shield"), "left_hand")
	runner.check(displaced.is_empty(), "nothing displaced")
	runner.check_eq(inv.equipped["left_hand"], sword, "weapon kept")
	runner.check_eq(inv.equipped["right_hand"].base_id, "riot_shield", "shield in the free hand")


func test_rings_use_either_ring_slot() -> void:
	var inv := Inventory.new()
	var ring := Item.create("neural_ring_1")
	runner.check(inv.slot_accepts("left_ring", ring) and inv.slot_accepts("right_ring", ring), "both ring slots")
	runner.check(not inv.slot_accepts("head", ring), "not a hat")
