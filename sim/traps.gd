class_name Traps
extends RefCounted
## D1's traps (DevilutionX objects.cpp / missiles.cpp), as rules with no nodes:
##  - wall traps (AddObjTraps): a door, chest or body bag may be wired to a
##    launcher in the wall in line with it, which fires at whoever opens it;
##  - trapped chests (AddChestTraps): a chest that fires on its own when opened;
##  - Disarm (TryDisarm), the Scout's skill, and the Scout's trap sense.

## Per tier (1 Workings .. 4): D1 gives wall traps to every leveltype but Hell,
## and trapped chests to every leveltype but the Cathedral.
const WALL_TRAP_TIERS := [1, 2, 3]
const CHEST_TRAP_TIERS := [2, 3, 4]
## D1 AddChestTraps: one chest in 10 becomes a trapped chest.
const CHEST_TRAP_PERCENT := 10

## What a trap fires: D1's missile, its element and how it flies.
const KINDS := {
	"arrow": { "name": "Arrow", "element": "none", "arrow": true, "speed": 16.0, "color": "#d8d0b8" },
	"fire_arrow": { "name": "Fire arrow", "element": "thermal", "arrow": true, "speed": 16.0, "color": "#ff9040" },
	"firebolt": { "name": "Firebolt", "element": "thermal", "arrow": false, "speed": 12.0, "color": "#ff6a20" },
	"lightning": { "name": "Lightning", "element": "arc", "arrow": false, "speed": 32.0, "color": "#a8d8ff" },
	"nova": { "name": "Nova", "element": "arc", "arrow": false, "speed": 10.0, "color": "#c8e8ff" },
}


## D1 AddObjTraps: the chance in 100 that a trappable object gets a wall trap.
static func wall_trap_percent(dlvl: int) -> int:
	if dlvl >= 7:
		return 25
	if dlvl >= 5:
		return 20
	if dlvl >= 2:
		return 15
	return 10


## D1 AddTrap: GenerateRnd(currlevel / 3 + 1) picks Arrow, Firebolt or
## Lightning; a roll of 3 or more sets nothing, which leaves D1's zeroed
## missile type: an arrow.
static func wall_trap_kind(dlvl: int, rng: GameRng) -> String:
	match rng.range_int(0, dlvl / 3):
		1:
			return "firebolt"
		2:
			return "lightning"
	return "arrow"


## D1 AddChestTraps: Arrow, Fire Arrow or Nova (the Catacombs, tier 2, leave Nova out).
static func chest_trap_kind(tier: int, rng: GameRng) -> String:
	return ["arrow", "fire_arrow", "nova"][rng.range_int(0, 1 if tier == 2 else 2)]


## True for the fixtures D1 flags oTrapFlag that we have: doors, chests, body bags.
static func can_be_trapped(fixture: Fixture) -> bool:
	if fixture is Door:
		return not fixture.locked
	if fixture is LootContainer:
		return fixture.kind in ["locker", "supply_cabinet", "strongbox", "body_bag"]
	return false


static func is_chest(fixture: Fixture) -> bool:
	return fixture is LootContainer and fixture.kind in ["locker", "supply_cabinet", "strongbox"]


## D1 damage when the missile's source is a trap: [min, max] in whole life.
static func damage_range(kind: String, dlvl: int, rng: GameRng) -> Vector2:
	match kind:
		"arrow":
			return Vector2(dlvl, 2 * dlvl)
		"fire_arrow":
			return Vector2(rng.range_int(0, 9) + 1 + dlvl, rng.range_int(0, 9) + 1 + dlvl * 2)
		"firebolt":
			# ProjectileTrapDamage: currlevel + GenerateRnd(2 * currlevel), fixed at launch.
			var d := float(dlvl + rng.range_int(0, 2 * dlvl - 1))
			return Vector2(d, d)
		"lightning":
			var d := float(rng.range_int(0, dlvl - 1) + 2 * dlvl)
			return Vector2(d, d)
		"nova":
			var d := float(dlvl / 2 + rng.range_int(0, 2) + rng.range_int(0, 2) + rng.range_int(0, 2) + 3)
			return Vector2(d, d)
	return Vector2(1, 1)


## D1 PlayerMHit with no monster: an arrow hits 100 - AC/2 - 2 x distance in
## 100, anything else 40; never under the level's floor (10, rising on 14-16).
static func hit_chance(kind: String, armor: int, distance: int, dlvl: int) -> int:
	var chance := 40
	if KINDS[kind]["arrow"]:
		chance = 100 - armor / 2 - distance * 2
	var c := GameData.combat()
	var by_level: Dictionary = c["monster_missile_min_hit_by_dlvl"]
	return maxi(chance, int(by_level.get(str(dlvl), c["monster_missile_min_hit_default"])))


## D1 PlayerMHit for a trap's missile: { hit, blocked, damage }. A shield
## blocks only what the hero doesn't resist; Half Trap Damage halves the roll;
## resistance cuts the rest.
static func roll_hit(kind: String, damage: Vector2, stats: CharacterStats, distance: int, dlvl: int, can_block: bool, rng: GameRng) -> Dictionary:
	var result := { "hit": false, "blocked": false, "damage": 0.0 }
	if rng.percent() >= hit_chance(kind, stats.armor_class(), distance, dlvl):
		return result
	var element: String = KINDS[kind]["element"]
	var resist := 0 if element == "none" else stats.resistance(element)
	if resist <= 0 and can_block and stats.has_shield and rng.percent() < stats.ranged_block_chance(stats.clvl):
		result["blocked"] = true
		return result
	result["hit"] = true
	var dam := rng.range_float(damage.x, damage.y)
	if stats.b("half_trap_damage") > 0:
		dam /= 2.0
	if resist > 0:
		dam -= dam * resist / 100.0
	result["damage"] = maxf(dam, 1.0)
	return result


## D1 TryDisarm: 2 x Dexterity - 5 x level, as a chance in 100 (a roll of
## 0..99 at or under it succeeds; it can be hopeless deep down).
static func disarm_chance(dexterity: int, dlvl: int) -> int:
	return 2 * dexterity - 5 * dlvl


static func try_disarm(stats: CharacterStats, dlvl: int, rng: GameRng) -> bool:
	if stats.b("sure_disarm") > 0:
		return true
	return rng.range_int(0, 99) <= disarm_chance(stats.dexterity(), dlvl)


## D1 TrapSense (the Rogue's): only the Scout sees "Trapped" on a trapped object.
static func senses_traps(stats: CharacterStats) -> bool:
	return stats != null and GameData.character_class(stats.class_id).get("d1_role", "") == "rogue"
