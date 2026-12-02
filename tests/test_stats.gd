extends RefCounted
## Starting values must match D1's level-1 Warrior, Rogue and Sorcerer.

var runner


func test_starting_life_and_mana_match_d1() -> void:
	var marine := CharacterStats.new("marine")
	runner.check_eq(marine.max_life(), 70.0, "Marine life")
	runner.check_eq(marine.max_mana(), 10.0, "Marine mana")
	var scout := CharacterStats.new("scout")
	runner.check_eq(scout.max_life(), 45.0, "Scout life")
	runner.check_eq(int(scout.max_mana()), 22, "Scout mana (whole part)")
	var psion := CharacterStats.new("psion")
	runner.check_eq(psion.max_life(), 30.0, "Psion life")
	runner.check_eq(psion.max_mana(), 70.0, "Psion mana")


func test_armor_and_to_hit() -> void:
	var marine := CharacterStats.new("marine")
	runner.check_eq(marine.armor_class(), 4, "Dex 20 / 5")
	runner.check_eq(marine.melee_to_hit(), 81, "70 base + clvl 1 + Dex 20 / 2")


func test_damage_mod_by_class() -> void:
	var marine := CharacterStats.new("marine")
	marine.clvl = 10
	runner.check_eq(marine.damage_mod(), 3, "Str 30 * clvl 10 / 100")
	var scout := CharacterStats.new("scout")
	scout.clvl = 10
	runner.check_eq(scout.damage_mod(), 2, "(Str 20 + Dex 30) * 10 / 200")


func test_block_chance() -> void:
	var marine := CharacterStats.new("marine")
	runner.check_eq(marine.block_chance(1), 50, "Dex 20 + 30 + 2*1 - 2*1")
	runner.check_eq(marine.block_chance(60), 0, "clamped at 0")


func test_level_up_grants_points_and_refills() -> void:
	var marine := CharacterStats.new("marine")
	marine.life = 5.0
	runner.check_eq(marine.add_xp(1999), 0, "one short of level 2")
	runner.check_eq(marine.add_xp(1), 1, "reaches level 2")
	runner.check_eq(marine.clvl, 2, "clvl")
	runner.check_eq(marine.unspent_points, 5, "5 points per level")
	runner.check_eq(marine.life, marine.max_life(), "life refilled")
	runner.check_eq(marine.max_life(), 72.0, "+2 life per level")


func test_big_xp_gain_can_skip_levels() -> void:
	var marine := CharacterStats.new("marine")
	runner.check_eq(marine.add_xp(8040), 3, "8040 XP is level 4")
	runner.check_eq(marine.unspent_points, 15, "points for each level")


func test_xp_capped_at_level_50() -> void:
	var marine := CharacterStats.new("marine")
	marine.add_xp(2000000000)
	runner.check_eq(marine.clvl, 50, "level cap")
	runner.check_eq(marine.add_xp(1000), 0, "no gain at cap")
