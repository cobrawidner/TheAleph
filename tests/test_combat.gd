extends RefCounted
## D1 combat formulas.

var runner


func test_player_hit_chance_clamped() -> void:
	var marine := CharacterStats.new("marine")
	runner.check_eq(Combat.player_melee_hit_chance(marine, 5), 76, "81 - Husk AC 5")
	runner.check_eq(Combat.player_melee_hit_chance(marine, 0), 81, "no armor")
	runner.check_eq(Combat.player_melee_hit_chance(marine, 200), 5, "floor 5%")
	marine.bonus["to_hit"] = 100
	runner.check_eq(Combat.player_melee_hit_chance(marine, 0), 95, "ceiling 95%")


func test_monster_hit_chance() -> void:
	# Husk: to-hit 10, level 1, vs level-1 Marine with AC 4: 10 + 30 + 0 - 4.
	runner.check_eq(Combat.monster_hit_chance(10, 1, 1, 4, 1), 36, "Husk vs new Marine")
	runner.check_eq(Combat.monster_hit_chance(10, 1, 1, 100, 1), 15, "min hit 15 on level 1")
	runner.check_eq(Combat.monster_hit_chance(10, 1, 1, 100, 16), 30, "min hit 30 on level 16")
	runner.check_eq(Combat.monster_hit_chance(10, 20, 1, 0, 1), 78, "+2 per level above player")


func test_player_damage_stays_in_range() -> void:
	var marine := CharacterStats.new("marine")
	var rng := GameRng.new(42)
	marine.apply_equipment([ItemGen.make_plain("combat_knife", rng)])
	marine.bonus["to_hit"] = 100
	for i in 500:
		var roll := Combat.roll_player_melee(marine, 0, rng)
		if not roll["hit"]:
			continue
		var damage: int = roll["damage"]
		var limit := 12 if roll["critical"] else 6
		runner.check(damage >= 2 and damage <= limit, "damage %d outside 2..%d" % [damage, limit])


func test_hit_rate_close_to_chance() -> void:
	var marine := CharacterStats.new("marine")
	var rng := GameRng.new(7)
	var hits := 0
	for i in 10000:
		if Combat.roll_player_melee(marine, 5, rng)["hit"]:
			hits += 1
	runner.check(abs(hits - 7600) < 250, "expected about 76%% hits, got %d / 10000" % hits)


func test_hard_hit_thresholds() -> void:
	runner.check(Combat.monster_is_hard_hit(4.0, 1), "4 >= level 1 + 3")
	runner.check(not Combat.monster_is_hard_hit(3.9, 1), "3.9 < 4")
	runner.check(Combat.player_is_hard_hit(5.0, 5), "damage >= clvl")
	runner.check(not Combat.player_is_hard_hit(4.0, 5), "damage < clvl")


func test_single_player_monster_life_is_halved() -> void:
	var husk := GameData.monster("husk")
	var rng := GameRng.new(3)
	for i in 200:
		var life := Combat.roll_monster_life(husk, rng)
		runner.check(life >= 2.0 and life <= 3.5, "Husk life %s outside 2..3.5" % life)


func test_xp_award_scales_with_level_gap() -> void:
	runner.check_eq(Combat.xp_award(54, 1, 1), 54, "same level")
	runner.check_eq(Combat.xp_award(54, 1, 5), 32, "4 levels above: 54 * 0.6")
	runner.check_eq(Combat.xp_award(54, 1, 20), 0, "never negative")
	runner.check_eq(Combat.xp_award(100, 6, 1), 150, "5 levels below: 100 * 1.5")


func test_blocking_needs_a_shield() -> void:
	var marine := CharacterStats.new("marine")
	var husk := GameData.monster("husk")
	var rng := GameRng.new(11)
	var blocked := 0
	for i in 1000:
		if Combat.roll_monster_melee(husk, marine, 1, true, rng)["blocked"]:
			blocked += 1
	runner.check_eq(blocked, 0, "no shield, no blocks")
	marine.has_shield = true
	for i in 1000:
		if Combat.roll_monster_melee(husk, marine, 1, true, rng)["blocked"]:
			blocked += 1
	runner.check(blocked > 0, "a shield allows blocks")


func test_rng_is_reproducible() -> void:
	var a := GameRng.new(99)
	var b := GameRng.new(99)
	for i in 20:
		runner.check_eq(a.range_int(0, 1000), b.range_int(0, 1000), "same seed, same stream")
	var level_1 := GameRng.new(99).derive("level:1").range_int(0, 1 << 30)
	var level_2 := GameRng.new(99).derive("level:2").range_int(0, 1 << 30)
	runner.check(level_1 != level_2, "derived streams differ")
