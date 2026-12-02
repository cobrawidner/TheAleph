extends RefCounted
## Milestone 5: classes, stat allocation, psionic patterns (D1 spells),
## data-cores, scrolls, psi-staves and the class skills.

var runner


func _room() -> Room:
	var tier: Dictionary = GameData.table("levels")["tiers"]["workings"]
	var r := Room.new()
	r.build(LevelGen.generate(tier, GameRng.new(31).derive("layout")), tier, 1, GameRng.new(31))
	return r


func _player(class_id: String, room: Room = null) -> Player:
	var player := Player.new()
	player.setup(CharacterStats.new(class_id), GameRng.new(77))
	if room != null:
		room.player = player
		room.add_actor(player, room.arrival_tile(room.stairs_up))
	return player


## A floor tile `steps` away in a straight line with clear floor between.
func _open_tile(room: Room, from: Vector2i, steps: int) -> Vector2i:
	for d in Iso.DIRECTIONS:
		var ok := true
		for i in range(1, steps + 1):
			var t := from + d * i
			if room.layout.get_tile(t) != LevelLayout.Tile.FLOOR or room.fixture_at(t) != null or room.occupant(t) != null:
				ok = false
				break
		if ok:
			return from + d * steps
	return Vector2i(-1, -1)


## Runs the player and every pattern effect in the room (outside the scene tree).
func _tick(room: Room, player: Player, ticks: int) -> void:
	for i in ticks:
		player._physics_process(0.05)
		for node in room.entities.get_children():
			if node.is_queued_for_deletion():
				continue
			if node is Shot or node is ConduitBolt or node is ThresholdWall or node is PulseBurst:
				node._physics_process(0.05)


func _monster(room: Room, at: Vector2i, id := "husk") -> Monster:
	var m := Monster.new()
	m.setup(id, GameRng.new(5))
	room.add_monster(m, at)
	return m


func test_mana_costs_match_d1() -> void:
	var psion := CharacterStats.new("psion")
	runner.check_eq(Patterns.mana_cost("ember_lance", 1, psion), 6, "Ember Lance 1: 6")
	runner.check_eq(Patterns.mana_cost("ember_lance", 5, psion), 4, "Ember Lance 5: 6 - 4/2")
	runner.check_eq(Patterns.mana_cost("ember_lance", 15, psion), 3, "never below the minimum of 3")
	runner.check_eq(Patterns.mana_cost("mend", 1, psion), 7, "Mend at clvl 1: 5 + 2")
	runner.check_eq(Patterns.mana_cost("pulse", 3, psion), 26, "Pulse 3: 30 - 2 x 2")
	var scout := CharacterStats.new("scout")
	runner.check_eq(Patterns.mana_cost("pulse", 1, scout), 22, "the Scout pays 3/4")
	runner.check_eq(Patterns.mana_cost("arc_spark", 1, scout), 6, "but never below the minimum")


func test_data_core_needs_more_magic_each_level() -> void:
	runner.check_eq(Patterns.data_core_requirement("ember_lance", 0), 15, "first read: 15")
	runner.check_eq(Patterns.data_core_requirement("ember_lance", 1), 18, "+20%")
	runner.check_eq(Patterns.data_core_requirement("ember_lance", 2), 21, "+20% again")


func test_classes_start_like_d1() -> void:
	var psion := _player("psion")
	runner.check_eq(psion.stats.pattern_base("ember_lance"), 2, "the Psion knows Ember Lance at 2")
	runner.check_eq(psion.stats.selected.get("id"), "ember_lance", "and has it readied")
	var staff := psion.weapon()
	runner.check(staff != null and staff.pattern == "arc_spark" and staff.charges == 40, "focus rod of Arc Spark, 40 charges")
	var scout := _player("scout")
	runner.check(scout.has_firearm(), "the Scout carries a firearm")
	runner.check_eq(scout.stats.selected.get("type"), "skill", "the Scout readies its skill")
	runner.check_eq(scout.stats.skill(), "disarm", "Disarm")
	runner.check_eq(scout.attack_ticks, 12, "D1 Rogue bow: 12 frames")
	var marine := _player("marine")
	runner.check_eq(marine.stats.skill(), "field_repair", "the Marine's skill is Field Repair")
	runner.check_eq(marine.stats.max_mana(), 1.0 * (-1 + 1 + 10), "Marine mana from D1 numbers")
	psion.free()
	scout.free()
	marine.free()


func test_spending_stat_points() -> void:
	var s := CharacterStats.new("marine")
	runner.check(not s.spend_point("str"), "nothing to spend at level 1")
	s.add_xp(2000)
	runner.check_eq(s.unspent_points, 5, "five points at level 2")
	var life_before := s.life
	var max_before := s.max_life()
	runner.check(s.spend_point("vit"), "spent on vitality")
	runner.check_eq(s.base_vit, 26, "vitality up by one")
	runner.check_eq(s.max_life(), max_before + 2, "Marine: 2 life per vitality")
	runner.check_eq(s.life, life_before + 2, "current life rises too (D1)")
	runner.check_eq(s.unspent_points, 4, "one point used")
	s.base_mag = 50
	runner.check(not s.spend_point("mag"), "Magic is at the Marine's maximum of 50")
	runner.check_eq(s.unspent_points, 4, "the point is kept")


func test_psi_staves_hold_charges_three_times_in_four() -> void:
	var rng := GameRng.new(9)
	var with_pattern := 0
	for i in 400:
		var staff := ItemGen.generate("focus_rod", 1, rng)
		if staff.pattern != "":
			with_pattern += 1
			var p := Patterns.data(staff.pattern)
			runner.check(int(p["staff_level"]) <= 1, "level 1 staves only carry level-1 patterns")
			runner.check(staff.charges >= int(p["staff_min"]) and staff.charges <= int(p["staff_max"]), "charges in range")
			runner.check_eq(staff.requirements()["mag"], int(p["req_mag"]), "needs the pattern's magic")
	runner.check(with_pattern > 260 and with_pattern < 340, "about 75%% carry a pattern (%d of 400)" % with_pattern)


func test_reading_data_cores() -> void:
	var psion := _player("psion")
	var core := ItemGen.generate("data_core_1", 2, GameRng.new(3))
	runner.check(int(Patterns.data(core.pattern)["book_level"]) <= 2, "teaches a pattern its level allows")
	core.pattern = "ember_lance"
	psion.inventory.auto_place(core)
	runner.check(psion.read_data_core(core), "read")
	runner.check_eq(psion.stats.pattern_base("ember_lance"), 3, "Ember Lance up to 3")
	runner.check(not psion.inventory.all_items().has(core), "used up")
	var hard := Item.create("data_core_1")
	hard.pattern = "pulse"
	var marine := _player("marine")
	marine.inventory.auto_place(hard)
	runner.check(not marine.read_data_core(hard), "a Marine can't read Pulse")
	runner.check(marine.inventory.all_items().has(hard), "and keeps the data-core")
	psion.free()
	marine.free()


func test_recharge_and_field_repair_lose_maximum() -> void:
	var staff := ItemGen.make_plain("focus_rod", GameRng.new(1))
	ItemGen.set_staff_pattern(staff, "ember_lance", 60, GameRng.new(1))
	staff.charges = 10
	runner.check(Patterns.recharge(staff, 10, GameRng.new(2)), "recharged")
	runner.check(staff.charges > 10 and staff.charges == staff.max_charges, "refilled to its new maximum")
	runner.check(staff.max_charges < 60, "the maximum dropped")
	var hat := ItemGen.make_plain("hard_hat", GameRng.new(1))
	var full := hat.max_durability
	hat.durability = 2
	runner.check(Patterns.field_repair(hat, 5, GameRng.new(3)), "repaired")
	runner.check_eq(hat.durability, hat.max_durability, "back to full")
	runner.check(hat.max_durability < full, "maximum durability lost")


func test_casting_ember_lance_spends_psi_and_kills() -> void:
	var room := _room()
	var psion := _player("psion", room)
	var spot := _open_tile(room, psion.tile, 4)
	runner.check(spot != Vector2i(-1, -1), "room for a target")
	var husk := _monster(room, spot)
	var mana := psion.stats.mana
	psion.order_cast(psion.stats.selected, husk.tile)
	_tick(room, psion, 40)
	var spent := mana - psion.stats.mana
	# The Psion regenerates 0.5 psi a second, so 40 ticks give back up to 1.
	runner.check(spent > 5.0 and spent <= 6.0, "paid 6 psi, less regeneration (spent %.2f)" % spent)
	runner.check(not husk.is_alive(), "the husk burned (life %.1f)" % husk.life)
	room.free()


func test_staff_charges_and_scrolls_are_used_up() -> void:
	var room := _room()
	var psion := _player("psion", room)
	var spot := _open_tile(room, psion.tile, 3)
	var mana := psion.stats.mana
	psion.order_cast({ "type": "staff", "id": "arc_spark" }, spot)
	_tick(room, psion, 20)
	runner.check_eq(psion.weapon().charges, 39, "one charge used")
	runner.check_eq(psion.stats.mana, mana, "no psi spent")
	var scroll := ItemGen.make_plain("scroll_mend", GameRng.new(1))
	psion.inventory.auto_place(scroll)
	psion.stats.life = 5.0
	psion.cast_scroll(scroll, psion.tile)
	_tick(room, psion, 20)
	runner.check(psion.stats.life > 5.0, "Mend healed")
	runner.check(not psion.inventory.all_items().has(scroll), "the scroll is gone")
	room.free()


func test_threshold_wall_burns_monsters_in_it() -> void:
	var room := _room()
	var psion := _player("psion", room)
	psion.stats.patterns["threshold"] = 1
	psion.stats.base_mag = 60
	psion.stats.mana = 100.0
	var spot := _open_tile(room, psion.tile, 3)
	var husk := _monster(room, spot)
	var life := husk.life
	psion.order_cast({ "type": "pattern", "id": "threshold" }, spot)
	_tick(room, psion, 40)
	runner.check(husk.life < life or not husk.is_alive(), "the wall burns what stands in it")
	room.free()


func test_scout_shoots_from_where_it_stands() -> void:
	var room := _room()
	var scout := _player("scout", room)
	var start := scout.tile
	var spot := _open_tile(room, start, 4)
	var husk := _monster(room, spot)
	scout.keep_attacking = true
	scout.order_attack(husk)
	_tick(room, scout, 120)
	runner.check_eq(scout.tile, start, "didn't walk up to it")
	runner.check(not husk.is_alive(), "shot it dead")
	room.free()


func test_no_combat_patterns_in_town() -> void:
	var psion := _player("psion")
	var town := Room.new()
	town.build_town(GameData.table("town"), GameRng.new(1))
	psion.room = town
	runner.check(psion.cast_problem({ "type": "pattern", "id": "ember_lance" }) != "", "no Ember Lance in town")
	psion.stats.patterns["mend"] = 1
	runner.check_eq(psion.cast_problem({ "type": "pattern", "id": "mend" }), "", "Mend is allowed")
	psion.room = null
	psion.free()
	town.free()


func test_patterns_and_charges_survive_a_save() -> void:
	var psion := _player("psion")
	psion.stats.learn("mend")
	psion.stats.hotkeys[0] = { "type": "pattern", "id": "mend" }
	psion.weapon().charges = 12
	var stats := SaveGame.stats_from_dict(JSON.parse_string(JSON.stringify(SaveGame.stats_to_dict(psion.stats))))
	var inv := SaveGame.inventory_from_dict(JSON.parse_string(JSON.stringify(SaveGame.inventory_to_dict(psion.inventory))))
	runner.check_eq(stats.pattern_base("ember_lance"), 2, "Ember Lance kept")
	runner.check_eq(stats.pattern_base("mend"), 1, "Mend kept")
	runner.check_eq(stats.hotkeys[0].get("id"), "mend", "F5 kept")
	var staff: Item = inv.equipped["left_hand"]
	runner.check(staff.pattern == "arc_spark" and staff.charges == 12 and staff.max_charges == 40, "staff charges kept")
	psion.free()


func test_crane_sells_psionics_and_recharges() -> void:
	var stock := Vendors.crane(10, GameRng.new(4))
	var excluded: Array = GameData.table("vendors")["crane"]["excluded_uses"]
	var pinned: int = GameData.table("vendors")["crane"]["pinned"].size()
	for i in range(pinned, stock.size()):
		var item: Item = stock[i]
		runner.check(item.family() in ["usable", "data_core", "psi_staff"], "%s is psionic stock" % item.base_id)
		runner.check(not (item.base().get("use", "") in excluded), "no injectors or beacons past the pinned ones")
		runner.check(item.identified, "identified")
		if item.is_data_core():
			runner.check(item.pattern != "", "data-cores teach something")
	var staff := ItemGen.make_plain("focus_rod", GameRng.new(1))
	ItemGen.set_staff_pattern(staff, "ember_lance", 40, GameRng.new(1))
	runner.check_eq(Pricing.recharge_cost(staff), 0, "nothing to pay when full")
	staff.charges = 20
	runner.check(Pricing.recharge_cost(staff) > 0, "a price when half empty")


# --- The rest of the GDD's patterns (Milestone 7) ------------------------------------

func _tick_all(room: Room, player: Player, ticks: int) -> void:
	for i in ticks:
		player._physics_process(0.05)
		for node in room.entities.get_children():
			if node.is_queued_for_deletion() or node == player:
				continue
			if node is Shot or node is ConduitBolt or node is ThresholdWall or node is PulseBurst \
					or node is SentinelDrone or node is ThermalWave or node is Monster:
				node._physics_process(0.05)


func _caster(room: Room) -> Player:
	var psion := _player("psion", room)
	psion.stats.base_mag = 250
	psion.stats.mana = 2000.0
	psion.stats.clvl = 20
	room.relight()
	return psion


func test_every_pattern_has_d1_numbers_and_an_effect() -> void:
	runner.check_eq(Patterns.ids().size(), 22, "all 22 GDD patterns and skills... patterns exist")
	for id in Patterns.ids():
		var p := Patterns.data(id)
		runner.check(p.has("d1") and p.has("mana") and p.has("kind"), "%s has its D1 numbers" % id)
	for id in ["dark_sight", "resonance_ring", "unmaking"]:
		runner.check_eq(int(Patterns.data(id)["book_level"]), -1, "%s has no data-core (as D1)" % id)


func test_nova_shell_bursts_over_three_by_three() -> void:
	var room := _room()
	var psion := _caster(room)
	var spot := _open_tile(room, psion.tile, 4)
	var a := _monster(room, spot)
	var side := spot + Vector2i(1, 0) if room.is_passable(spot + Vector2i(1, 0)) and room.occupant(spot + Vector2i(1, 0)) == null else spot + Vector2i(0, 1)
	var b := _monster(room, side)
	psion._make_effect("nova_shell", 5, spot)
	_tick_all(room, psion, 30)
	runner.check(not a.is_alive() and not b.is_alive(), "both monsters in the burst burn")
	room.free()


func test_stasis_freezes_and_resonance_ring_hits_all_around() -> void:
	var room := _room()
	var psion := _caster(room)
	var spot := _open_tile(room, psion.tile, 3)
	var husk := _monster(room, spot, "black_husk")
	runner.check(psion._make_effect("stasis", 1, spot), "Stasis takes")
	runner.check_eq(husk.petrified_ticks, 7 * 16, "D1 Stone Curse: (level + 6) x 16 ticks")
	var start := husk.tile
	_tick_all(room, psion, 30)
	runner.check_eq(husk.tile, start, "a frozen monster doesn't move")
	husk.petrified_ticks = 0
	var others: Array[Monster] = []
	for d in [Vector2i(2, 0), Vector2i(-2, 0), Vector2i(0, 2), Vector2i(0, -2)]:
		var t: Vector2i = psion.tile + d
		if room.is_passable(t) and room.occupant(t) == null:
			others.append(_monster(room, t))
	psion._make_effect("resonance_ring", 5, psion.tile)
	_tick_all(room, psion, 30)
	runner.check(others.all(func(m: Monster) -> bool: return not m.is_alive()), "the ring reaches every side")
	room.free()


func test_exo_golem_fights_and_recasting_unmakes_it() -> void:
	var room := _room()
	var psion := _caster(room)
	var spot := _open_tile(room, psion.tile, 2)
	runner.check(psion._make_effect("exo_golem", 3, spot), "the golem comes")
	var golem := psion.golem
	runner.check(golem != null and golem.data.get("ally", false), "on your side")
	runner.check_eq(golem.max_life, 10.0 * 3 + 2.0 * psion.stats.max_mana() / 3.0, "D1 life: 10 x level + 2/3 max psi")
	var husk_spot := _open_tile(room, golem.tile, 2)
	var husk := _monster(room, husk_spot)
	husk.active = true
	for i in 400:
		_tick_all(room, psion, 1)
		if not husk.is_alive():
			break
	runner.check(not husk.is_alive(), "the golem kills the husk")
	psion._make_effect("exo_golem", 3, spot)
	runner.check(not golem.is_alive(), "casting again unmakes it (D1)")
	room.free()


func test_fold_unmaking_telekinesis_and_sentinel() -> void:
	var room := _room()
	var psion := _caster(room)
	var spot := _open_tile(room, psion.tile, 4)
	psion._make_effect("fold", 5, spot)
	runner.check_eq(psion.tile, spot, "Fold lands you on the target (D1 Teleport)")
	var near := _open_tile(room, psion.tile, 3)
	var husk := _monster(room, near, "black_husk")
	husk.max_life = 9999.0
	husk.life = 9999.0
	psion._make_effect("unmaking", 1, psion.tile)
	runner.check(husk.life < 9999.0, "Unmaking hits every monster around")
	room.vacate(husk, husk.tile)
	room.entities.remove_child(husk)
	husk.free()
	var box := LootContainer.new()
	box.kind = "locker"
	var box_spot := _open_tile(room, psion.tile, 2)
	room.add_fixture(box, box_spot)
	runner.check(psion._make_effect("telekinesis", 1, box_spot) and box.opened, "Telekinesis opens a locker from afar")
	var target_spot := _open_tile(room, psion.tile, 4)
	if target_spot == Vector2i(-1, -1):
		target_spot = _open_tile(room, psion.tile, 3)
	runner.check(target_spot != Vector2i(-1, -1), "room for the drone's target")
	var target := _monster(room, target_spot)
	runner.check(psion._make_effect("sentinel_drone", 5, psion.tile), "a Sentinel Drone sets up")
	var drone: SentinelDrone = null
	for n in room.entities.get_children():
		if n is SentinelDrone:
			drone = n
	var shots := 0
	for i in 200:
		_tick_all(room, psion, 1)
		for n in room.entities.get_children():
			if n is Shot and not n.is_queued_for_deletion():
				shots += 1
		if not target.is_alive():
			break
	runner.check(drone != null and shots > 0, "the drone fires")
	runner.check(not target.is_alive(), "and burns what comes near")
	room.free()
