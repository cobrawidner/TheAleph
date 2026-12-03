class_name Monster
extends Actor
## A monster driven by a data/monsters.json entry. AI follows D1 by type:
## zombie (Husks), skeleton (Drill-Thralls and Overseers), fallen (Scuttlers:
## skeleton AI plus fleeing when a packmate dies and rallying each other),
## skeleton_ranged (Charge-Thralls: keep away and throw charges). Quest
## monsters: butcher (the Quartermaster: always closes in), leoric (the
## Foreman: raises Husks), gharbad (the Weak One: talks, gives, betrays) and
## snotspill (Chitterjaw: talks, then leads the scuttlers).
## Later families: scavenger (Lamp-Eaters: eat corpses to heal), goat_melee
## (Specimens: circle, then close; a special blow when hurt), goat_ranged
## (Spine Specimens: back off and shoot), sneak (Cryo-Revenants: invisible
## until close, back off when hit), counselor (Pale Researchers: fade out,
## reappear elsewhere, cast by intelligence, flash when cornered). Security
## Drones use skeleton_ranged with arc shots.
## Monsters wake when the player's lamp first reaches them.

signal killed(monster: Monster)
## A quest monster said something (its first sight line, a betrayal).
signal spoke(monster: Monster, text: String)

const SIGHT := 20

var monster_id: String
var data: Dictionary
var rng: GameRng
var life: float
var max_life: float
var active := false
## Order in which the level created this monster; saves refer to it.
var spawn_index := 0
## D1 talking monsters: while above 0 it talks instead of fighting.
## The Weak One: 1-4 (Gharbad's four talks). Chitterjaw: 10, then 11.
## A held follower (Chitterjaw's gang) waits at 99 until released.
var talk_state := 0
## Spoken to in the current talk state; the state moves on once out of sight (D1).
var talked := false
var _said_seen := false

var _delay := 0
var _after_delay := false
var _goal := "normal"
var _goal_ticks := 0
var _retreat_dir := Vector2i.ZERO
var _goal_var1 := 0
var _goal_var2 := 0
var _goal_var3 := 0
## What the monster did last (D1 var1): "walk", "attack", "ranged", "delay", "hit".
var _last := ""
var _special_blow := false
## D1 MFLAG_HIDDEN: faded out. Hidden monsters aren't drawn or clickable even when lit.
var faded := false
## D1 leashed packs: a unique's minions and their leader wake together.
var leader: Monster
var pack: Array[Monster] = []
## SIGMA: ticks of shield left, and which life thresholds (percent) have triggered one.
var shield_ticks := 0
## D1 gargoyles: stone (petrified, MFLAG_ALLOW_SPECIAL) until approached; stone again to heal.
var stone := false
var healing_stone := false
var _heal_step := 0.0
## D1 rhinos: a charge in progress, the tiles still to run.
var _charging := false
## The Exo-Golem: who summoned it, and a monster's golem target this swing.
var owner_player: Player
var _swing_at: Monster
## D1 Stone Curse (Stasis): ticks left frozen.
var petrified_ticks := 0
var _charge_path: Array = []
var _shields_used := 0


func setup(id: String, new_rng: GameRng) -> void:
	monster_id = id
	data = GameData.monster(id)
	rng = new_rng
	max_life = Combat.roll_monster_life(data, rng)
	life = max_life
	walk_ticks = int(data["walk_ticks"])
	attack_ticks = int(data["attack_ticks"])
	attack_action_tick = int(data["attack_action_tick"])
	hit_recovery_ticks = int(data["hit_recovery_ticks"])
	death_ticks = int(data["death_ticks"])
	body_color = Color(data["color"])
	body_scale = float(data.get("body_scale", 1.0))
	eye_color = Color(0.85, 0.9, 0.6)
	facing = Iso.DIRECTIONS[rng.range_int(0, Iso.DIRECTIONS.size() - 1)]
	visible = false  # until the lamp reaches its tile
	match data.get("talk", ""):
		"weak_one": talk_state = 1
		"chief": talk_state = 10
		"archivist": talk_state = 20
		"marine": talk_state = 30
	# D1 InitMonster: gargoyles start out as stone.
	stone = data["ai"] == "gargoyle"
	_pick_sprite()


## Its own sheet, or its base type's (a random unique without one). Sheets are
## drawn at their family's size; a recoloured unique or variant is scaled by
## how much bigger it is than the monster its sheet was made for.
func _pick_sprite() -> void:
	var id := monster_id
	sprite = Art.sprite(id)
	if sprite.is_empty() and data.has("base"):
		id = str(data["base"])
		sprite = Art.sprite(id)
	if sprite.is_empty():
		return
	var root := id
	for i in 4:
		var parent: String = Art.sprite(root)["recolour_of"]
		if parent == "" or Art.sprite(parent).is_empty():
			break
		root = parent
	var root_scale := float(GameData.monster(root).get("body_scale", 1.0)) if GameData.table("monsters").has(root) else 1.0
	sprite_scale = body_scale / maxf(root_scale, 0.1)


func _anim() -> Array:
	if (stone or petrified_ticks > 0) and is_alive():
		if stone and sprite["anims"].has("stone"):
			return ["stone", 999]
		return ["idle", 0]
	if state == State.ATTACK and _last == "ranged":
		for anim in ["cast", "throw"]:
			if sprite["anims"].has(anim):
				return [anim, _frame_of(anim, attack_ticks)]
	return super()


## Becomes active, and so does the rest of a leashed pack (D1 GroupUnity).
func wake() -> void:
	if active:
		return
	active = true
	if leader != null and is_instance_valid(leader) and leader.is_alive():
		leader.wake()
	for m in pack:
		if is_instance_valid(m) and m.is_alive():
			m.wake()


func is_unique() -> bool:
	return data.get("unique", false)


func is_talking() -> bool:
	return talk_state > 0 and is_alive()


## Holds a follower until its leader turns (D1 Snotspill's gang behind its wall).
func hold() -> void:
	talk_state = 99


func release() -> void:
	talk_state = 0
	active = true


## The player clicked a talking monster. D1 Gharbad: the first talk begs, the
## second gives a magic item, the third stalls, and the fourth time he is
## seen he attacks. Returns what it says.
func talk_to(player: Player) -> String:
	if not is_talking() or talk_state == 99:
		return ""
	facing = Iso.step_toward(tile, player.tile)
	match talk_state:
		1, 3:
			talked = true
			return QuestLog.line("weak_one_%d" % talk_state)
		2:
			if not talked:
				talked = true
				var gift := ItemGen.generate(ItemGen.pick_base(level(), rng), level(), rng, true)
				room.drop_item(gift, tile + Iso.step_toward(tile, player.tile))
			return QuestLog.line("weak_one_2")
		10, 11:
			talked = true
			return QuestLog.line("chief_talk")
		20:
			talked = true
			return QuestLog.line("archivist_1")
		30:
			# D1 Lachdanan: he asks for the serum; given it, he drinks and the quest
			# director lets him die (talk state 31).
			var first := not talked
			talked = true
			if player.inventory.all_items().any(func(i: Item) -> bool: return i.base_id == "gold_seal"):
				talk_state = 31
				return QuestLog.line("marine_3")
			return QuestLog.line("marine_1" if first else "marine_2")
	return ""


## Ends the talking and fights from now on.
func turn_hostile() -> void:
	if talk_state == 0:
		return
	if talk_state == 30 or talk_state == 31:
		return  # the Last Marine never fights back (D1 Lachdanan)
	var was_chief := talk_state >= 10 and talk_state < 20
	talk_state = 0
	active = true
	if was_chief:
		spoke.emit(self, QuestLog.line("chief_attack"))


func display_name() -> String:
	return data["name"]


func level() -> int:
	return int(data["level"])


func armor_class() -> int:
	return int(data["armor_class"])


func intelligence() -> int:
	return int(data["intelligence"])


func receive_damage(amount: float, attacker: Player) -> void:
	if not is_alive():
		return
	if shield_ticks > 0:
		return  # SIGMA's shield phase: nothing gets through
	wake()
	if stone and not healing_stone:
		stone = false
	if talk_state > 0:
		turn_hostile()
	life = maxf(life - amount, 0.0)
	Sfx.monster(self, "death" if life <= 0.0 else "hit")
	if amount > 0.0 and room != null:
		FxOnce.play(room, "blood_" + FxOnce.blood_of(self), position + Vector2(0, -24 * sprite_scale))
	if life <= 0.0:
		if room != null:
			room.add_splat(tile, FxOnce.blood_of(self))
		start_dying()
		if attacker != null:
			attacker.gain_xp(Combat.xp_award(int(data["xp"]), level(), attacker.stats.clvl))
		killed.emit(self)
	elif Combat.monster_is_hard_hit(amount, level()):
		start_hit_recovery()


## D1 M_FallenFear: run from where a packmate died for a few steps.
func start_retreat(from_tile: Vector2i) -> void:
	var c := GameData.combat()
	_goal = "retreat"
	_goal_ticks = maxi(int(c["fallen_run_base"]) - level(), int(c["fallen_run_min"]))
	_retreat_dir = Iso.step_toward(from_tile, tile)


func _think() -> void:
	var player := room.player
	if petrified_ticks > 0:
		return
	if data.get("ally", false):
		_golem_ai()
		return
	if player == null or not player.is_alive():
		return
	# Every monster can be heard before it is seen (GDD audio rules). Sound
	# isn't part of the game state, so it uses the global random numbers.
	if randi() % 300 == 0 and _distance(player) <= 14:
		Sfx.monster(self, "idle")
	if talk_state > 0:
		_talk_ai(player)
		return
	if not active:
		# The player's lamp wakes it, not a river's glow far away (D1 wakes
		# monsters the player can see).
		if room.shade_at(tile) <= 0.0 or _distance(player) > room.lamp_radius() + 1:
			return
		wake()
	if not _said_seen and data.has("line_seen"):
		_said_seen = true
		spoke.emit(self, QuestLog.line(data["line_seen"]))
		Sfx.play("sfx/boss_pa" if monster_id == "foreman" else "sfx/monster_bosses_idle", position, 2.0)
	if shield_ticks > 0:
		shield_ticks -= 1
		queue_redraw()
		return
	if _charging:
		_charge_step(player)
		return
	if _goal == "attack":
		_goal_ticks -= 1
		if _goal_ticks <= 0:
			_goal = "normal"
	if _delay > 0:
		_delay -= 1
		return
	if _distance(player) > SIGHT:
		return
	if data.get("opens_doors", false):
		_open_doors()
	# D1: monsters fight a golem that stands in their way when the player isn't at hand.
	if not Iso.is_adjacent(tile, player.tile) and rng.percent() < 2 * intelligence() + 20:
		for d in Iso.DIRECTIONS:
			var g := room.occupant(tile + d) as Monster
			if g != null and g.is_alive() and g.data.get("ally", false):
				_swing_at = g
				start_attack(d)
				return
	match data["ai"]:
		"scavenger": _scavenger_ai(player)
		"goat_melee": _goat_melee_ai(player)
		"goat_ranged": _goat_ranged_ai(player)
		"sneak": _sneak_ai(player)
		"counselor": _counselor_ai(player)
		"zhar": _counselor_ai(player)
		"lachdanan": pass
		"warlord": _skeleton_ai(player)
		"sigma": _sigma_ai(player)
		"gargoyle": _gargoyle_ai(player)
		"ranged_avoidance": _ranged_avoidance_ai(player)
		"rhino": _rhino_ai(player)
		"zombie": _zombie_ai(player)
		"skeleton": _skeleton_ai(player)
		"fallen": _fallen_ai(player)
		"skeleton_ranged": _ranged_ai(player)
		"butcher": _butcher_ai(player)
		"leoric": _leoric_ai(player)
		"gharbad": _skeleton_ai(player)
		"snotspill": _fallen_ai(player)


## While talking: stand, face the player, and move on to the next talk once
## spoken to and then out of the player's sight (D1 GharbadAi / SnotSpilAi).
func _talk_ai(player: Player) -> void:
	if talk_state == 99:
		return
	var seen := room.shade_at(tile) > 0.0
	if seen:
		facing = Iso.step_toward(tile, player.tile)
	if talk_state == 30 or talk_state == 31:
		return
	if talked and not seen:
		talked = false
		match talk_state:
			1, 2, 3: talk_state += 1
			10: talk_state = 11
			20: talk_state = 21
	if talk_state == 21 and seen:
		# D1 ZharAi: angry once you come back; then he fights as a Counselor.
		talk_state = 0
		active = true
		spoke.emit(self, QuestLog.line("archivist_2"))
	if talk_state == 4 and seen:
		talk_state = 0
		active = true
		spoke.emit(self, QuestLog.line("weak_one_4"))


## D1 ButcherAi: no hesitation. Walk at the player until adjacent, then attack.
func _butcher_ai(player: Player) -> void:
	if Iso.is_adjacent(tile, player.tile):
		start_attack(player.tile - tile)
	else:
		_step_toward(player.tile)


## D1 LeoricAi: at range, often raises a minion in front of itself (instead
## of D1's skeletons, the GDD has the Foreman raise Husks); otherwise closes
## in with pauses, and attacks when adjacent.
func _leoric_ai(player: Player) -> void:
	var smart := intelligence()
	var d := _distance(player)
	var v := rng.percent()
	if ((d >= 3 and v < 4 * smart + 35) or v < 6) and room.clear_shot(tile, player.tile):
		var spot := tile + Iso.step_toward(tile, player.tile)
		if room.is_passable(spot) and room.occupant(spot) == null and room.spawn_minion("@husk", spot, rng):
			facing = spot - tile
			_pause(int(data.get("special_ticks", 12)))
			return
	if d >= 2:
		if rng.percent() >= smart + 25:
			_pause(rng.range_int(10, 19))
		else:
			_step_toward(player.tile)
	elif v < smart + 20:
		start_attack(player.tile - tile)


func _zombie_ai(player: Player) -> void:
	if rng.percent() >= 2 * intelligence() + 10:
		return
	if Iso.is_adjacent(tile, player.tile):
		start_attack(player.tile - tile)
	else:
		_step_toward(player.tile)


## D1 SkeletonAi: approach or attack, with random pauses that end in action.
func _skeleton_ai(player: Player) -> void:
	var smart := intelligence()
	if not Iso.is_adjacent(tile, player.tile):
		if _after_delay or rng.percent() >= 35 - 4 * smart:
			_after_delay = false
			_step_toward(player.tile)
		else:
			_pause(15 - 2 * smart + rng.range_int(0, 9))
	else:
		if _after_delay or rng.percent() < 2 * smart + 20:
			_after_delay = false
			start_attack(player.tile - tile)
		else:
			_pause(2 * (5 - smart) + rng.range_int(0, 9))


func _fallen_ai(player: Player) -> void:
	if _goal == "retreat":
		if _goal_ticks <= 0:
			_goal = "normal"
			facing = -_retreat_dir
			return
		_goal_ticks -= 1
		_step_away(_retreat_dir)
		return
	# D1: now and then a Scuttler stops to screech, and nearby ones press the attack.
	if rng.range_int(0, int(data["stand_ticks"]) * 4 - 1) == 0:
		var radius := 2 * intelligence() + 4
		for other in room.monsters():
			if other.is_alive() and other.data["ai"] == "fallen" and _distance(other) <= radius:
				other._goal = "attack"
				other._goal_ticks = 30 * intelligence() + 105
		return
	if _goal == "attack":
		if Iso.is_adjacent(tile, player.tile):
			start_attack(player.tile - tile)
		else:
			_step_toward(player.tile)
		return
	_skeleton_ai(player)


## D1 SkeletonBowAi: back away when the player is close, otherwise throw
## when there's a clear line. Never closes in.
func _ranged_ai(player: Player) -> void:
	var smart := intelligence()
	if _distance(player) < 4 and rng.percent() < 2 * smart + 13:
		if _step_away(Iso.step_toward(player.tile, tile)):
			return
	if rng.percent() < 2 * smart + 3 and room.clear_shot(tile, player.tile):
		start_attack(Iso.step_toward(tile, player.tile))


func _on_attack_action() -> void:
	var player := room.player
	if player == null or not player.is_alive():
		return
	Sfx.monster(self, "attack")
	if data.has("void_beam") and not _melee_next:
		_void_beam(player)
		return
	if data.has("missile") and not _melee_next:
		var missile := Missile.new()
		missile.launch(room, self, player.tile)
		return
	_melee_next = false
	if data.get("ally", false) or _swing_at != null:
		_hit_monster(_swing_at if _swing_at != null else _golem_target)
		_swing_at = null
		return
	if not Iso.is_adjacent(tile, player.tile):
		return
	var attack_data := data
	if _special_blow:
		# D1 StartSpecialAttack: the special's to-hit and damage.
		_special_blow = false
		attack_data = data.duplicate()
		attack_data.merge(data["special"], true)
	var roll := Combat.roll_monster_melee(attack_data, player.stats, room.dlvl, player.can_block(), rng)
	if roll["blocked"]:
		player.on_blocked()
	elif roll["hit"]:
		player.receive_damage(roll["damage"], self)
		# D1 MFLAG KNOCKBACK (Diablo): the blow throws the player back a tile.
		if data.get("knockback", false) and player.is_alive():
			player.knock_back(player.tile - tile)


## D1 DiabloApocalypse: a blast at the player's tile if the line to it is
## clear, for a fixed 40 (no element, no block), hit as a monster spell.
func _void_beam(player: Player) -> void:
	if not room.clear_shot(tile, player.tile):
		return
	VoidBeam.new().show_between(room, tile, player.tile)
	Sfx.play("sfx/explosion", player.position, -2.0)
	var blast := data.duplicate()
	blast["min_damage"] = data["void_beam"]
	blast["max_damage"] = data["void_beam"]
	var roll := Combat.roll_monster_spell(blast, "none", player.stats, _distance(player), room.dlvl, false, rng)
	if roll["hit"]:
		player.receive_damage(roll["damage"], self)


func _pause(ticks: int) -> void:
	_delay = maxi(ticks, 1)
	_after_delay = true
	_last = "delay"


func start_walk(to: Vector2i) -> void:
	super(to)
	_last = "walk"


func start_attack(direction: Vector2i) -> void:
	super(direction)
	_last = "ranged" if data.has("missile") else "attack"


func start_hit_recovery() -> void:
	super()
	_last = "hit"


## D1 MonstCheckDoors: monsters that can open doors open any closed door next to them.
func _open_doors() -> void:
	for d in Iso.DIRECTIONS:
		var door := room.fixture_at(tile + d) as Door
		if door != null and not door.open:
			door.interact(null)


## D1 ScavengerAi: below half life, look for a corpse within 4 tiles and eat
## it (1 life a turn) until back to three quarters, for up to 10 turns;
## otherwise fight like a skeleton.
func _scavenger_ai(player: Player) -> void:
	if life < max_life / 2.0 and _goal != "healing":
		_goal = "healing"
		_goal_var3 = 10
	if _goal == "healing" and _goal_var3 > 0:
		_goal_var3 -= 1
		if _corpse_at(tile):
			life = minf(life + 1.0, max_life)
			_pause(8)
			if life >= max_life * 0.75:
				_goal = "normal"
			return
		var target := _find_corpse()
		if target != tile:
			_step_away(Iso.step_toward(tile, target))
			return
	_skeleton_ai(player)


func _corpse_at(t: Vector2i) -> bool:
	for m in room.monsters():
		if m != self and m.state == State.DEAD and m.tile == t:
			return true
	return false


func _find_corpse() -> Vector2i:
	for m in room.monsters():
		if m != self and m.state == State.DEAD and _distance(m) <= 4 and room.clear_shot(tile, m.tile):
			return m.tile
	return tile


## D1 RoundWalk: step 90 degrees around the target, then 45, then straight;
## if all are blocked, swap sides and step away.
func _round_walk(toward: Vector2i) -> bool:
	var i := Iso.DIRECTIONS.find(toward)
	var turn := 1 if _goal_var2 != 0 else -1
	for d in [Iso.DIRECTIONS[(i + 2 * turn + 8) % 8], Iso.DIRECTIONS[(i + turn + 8) % 8], toward]:
		if _try_step(d):
			return true
	_goal_var2 = 1 - _goal_var2
	return _step_away(Iso.DIRECTIONS[(i - 2 * turn + 8) % 8])


func _try_step(d: Vector2i) -> bool:
	var next := tile + d
	var diagonal_ok := d.x == 0 or d.y == 0 or (room.is_passable(tile + Vector2i(d.x, 0)) and room.is_passable(tile + Vector2i(0, d.y)))
	if room.is_passable(next) and room.occupant(next) == null and diagonal_ok:
		start_walk(next)
		return true
	return false


## D1 AiAvoidance (goat melee): from 4+ tiles away, sometimes circle the
## player for a while instead of closing; when close, attack, with a special
## blow half the time once below half life.
func _goat_melee_ai(player: Player) -> void:
	var d := _distance(player)
	var toward := Iso.step_toward(tile, player.tile)
	var v := rng.percent()
	var smart := intelligence()
	if d >= 2 and room.clear_shot(tile, player.tile):
		if _goal == "move" or (d >= 4 and rng.range_int(0, 3) == 0):
			if _goal != "move":
				_goal_var1 = 0
				_goal_var2 = rng.range_int(0, 1)
			_goal = "move"
			_goal_var1 += 1
			if _goal_var1 >= 2 * d:
				_goal = "normal"
			elif _round_walk(toward):
				return
			else:
				_pause(rng.range_int(10, 19))
				return
	else:
		_goal = "normal"
	if d >= 2:
		if (_last == "walk" and v < 2 * smart + 78) or v < 2 * smart + 28:
			_step_toward(player.tile)
	elif v < 2 * smart + 23:
		if data.has("special") and life < max_life / 2.0 and rng.range_int(0, 1) == 0:
			_special_blow = true
		start_attack(player.tile - tile)


## D1 AiRanged (goat archers): after a shot, wait a moment; inside 4 tiles,
## often step back; then shoot if the line is clear.
func _goat_ranged_ai(player: Player) -> void:
	if _last == "ranged":
		_pause(rng.range_int(0, 19))
		return
	if _distance(player) < 4 and rng.percent() < 10 * (intelligence() + 7):
		if _step_away(Iso.step_toward(player.tile, tile)):
			return
	if room.clear_shot(tile, player.tile):
		start_attack(Iso.step_toward(tile, player.tile))


## D1 SneakAi (Hidden): fades in once within 5 - intelligence tiles, fades out
## beyond that; backs away after being hit; attacks when adjacent.
func _sneak_ai(player: Player) -> void:
	var dist := 5 - intelligence()
	var d := _distance(player)
	if _last == "hit":
		_goal = "retreat"
		_goal_var1 = 0
	elif d >= dist + 3 or _goal_var1 > 8:
		_goal = "normal"
		_goal_var1 = 0
	var md := Iso.step_toward(tile, player.tile)
	if _goal == "retreat":
		md = -md
		if monster_id == "unseen":
			md = Iso.DIRECTIONS[(Iso.DIRECTIONS.find(md) + (2 if rng.range_int(0, 1) == 0 else -2) + 8) % 8]
	facing = md
	var v := rng.percent()
	if d < dist and faded:
		faded = false
		_pause(4)
		return
	if d >= dist + 1 and not faded:
		faded = true
		_pause(4)
		return
	if _goal == "retreat" or (d >= 2 and ((_last != "walk" and v < 4 * intelligence() + 14) or (_last == "walk" and v < 4 * intelligence() + 64))):
		_goal_var1 += 1
		_step_away(md)
		return
	if d < 2 and v < 4 * intelligence() + 10:
		start_attack(player.tile - tile)
	else:
		_last = "stand"


## D1 CounselorAi: casts its bolt from range (missile by intelligence) or fades
## out and moves around the player unseen; adjacent and below half life it
## fades away to retreat, otherwise it flashes (D1 Flash: level x 2 void
## damage to whoever stands next to it).
func _counselor_ai(player: Player) -> void:
	var d := _distance(player)
	var md := Iso.step_toward(tile, player.tile)
	var v := rng.percent()
	var smart := intelligence()
	match _goal:
		"retreat":
			_goal_var1 += 1
			if _goal_var1 <= 3:
				_step_away(-md)
			else:
				_goal = "normal"
				faded = false
			return
		"move":
			_goal_var1 += 1
			if d >= 2 and _goal_var1 < 2 * d and _round_walk(md):
				return
			_goal = "normal"
			faded = false
			_pause(rng.range_int(5, 14))
			return
	if d >= 2:
		if v < 5 * (smart + 10) and room.clear_shot(tile, player.tile):
			start_attack(md)
		elif rng.percent() < 30:
			_goal = "move"
			_goal_var1 = 0
			_goal_var2 = rng.range_int(0, 1)
			faded = true
		else:
			_pause(rng.range_int(0, 9) + 2 * (5 - smart))
	else:
		facing = md
		if life < max_life / 2.0:
			_goal = "retreat"
			_goal_var1 = 0
			faded = true
		elif _last == "delay" or rng.percent() < 2 * smart + 20:
			_flash(player)
		else:
			_pause(rng.range_int(0, 9) + 2 * (5 - smart))


## Warden-Unit SIGMA (the GDD's new level-6 boss): D1's ranged-avoidance
## pattern with arc bolts from range and blows up close; at 66% and 33% life
## it raises a shield for 5 seconds (no damage gets through) and calls drones.
func _sigma_ai(player: Player) -> void:
	var thresholds: Array = data.get("shield_at", [])
	if _shields_used < thresholds.size() and life * 100.0 / max_life <= float(thresholds[_shields_used]):
		_shields_used += 1
		shield_ticks = int(data.get("shield_ticks", 100))
		spoke.emit(self, "SHIELDING. REINFORCEMENTS REQUESTED.")
		for i in int(data.get("shield_drones", 0)):
			for d in Iso.DIRECTIONS:
				if room.spawn_minion("@drone", tile + d * 2, rng):
					break
		return
	var d := _distance(player)
	var v := rng.range_int(0, 9999)
	var smart := intelligence()
	if d >= 2 and ((d >= 3 and v < 500 * (smart + 2)) or v < 500 * (smart + 1)) and room.clear_shot(tile, player.tile):
		start_attack(Iso.step_toward(tile, player.tile))
	elif d >= 2:
		_step_toward(player.tile)
	else:
		_melee_next = true
		start_attack(player.tile - tile)


var _melee_next := false


## D1 GargoyleAi (Choir Acolytes): kneels as stone until the player comes
## within intelligence + 2 tiles; below half life it backs off and, once clear,
## turns back to stone to heal (D1 StartHeal: max/(16 x (4-8)) a beat) and
## comes out of it fully healed with a special blow. Otherwise AiAvoidance.
func _gargoyle_ai(player: Player) -> void:
	var d := _distance(player)
	if stone:
		if healing_stone:
			# D1 MonsterHeal: one step of healing per loop of the stone animation.
			life = minf(life + _heal_step, max_life)
			_pause(int(GameData.combat()["gargoyle_heal_ticks"]))
			if life >= max_life:
				stone = false
				healing_stone = false
				if data.has("special"):
					_special_blow = true
			return
		if d < intelligence() + 2:
			stone = false
		return
	var md := Iso.step_toward(tile, player.tile)
	if life < max_life / 2.0:
		_goal = "retreat"
	if _goal == "retreat":
		if d >= intelligence() + 2:
			_goal = "normal"
			stone = true
			healing_stone = true
			_heal_step = max_life / (16.0 * rng.range_int(4, 8))
			return
		elif not _step_away(-md):
			_goal = "normal"
	if _goal != "retreat":
		_goat_melee_ai(player)


## D1 AiRangedAvoidance (chanters' magma, Deep Ones' acid): circles and throws
## from range, closes and strikes when adjacent; Deep Ones throw half as often.
func _ranged_avoidance_ai(player: Player) -> void:
	var less := 1 if data.get("less_missiles", false) else 0
	var d := _distance(player)
	var md := Iso.step_toward(tile, player.tile)
	var v := rng.range_int(0, 9999)
	var smart := intelligence()
	var clear := room.clear_shot(tile, player.tile)
	if d >= 2 and clear:
		if _goal == "move" or (d >= 3 and rng.range_int(0, (4 << less) - 1) == 0):
			if _goal != "move":
				_goal_var1 = 0
				_goal_var2 = rng.range_int(0, 1)
			_goal = "move"
			_goal_var1 += 1
			if _goal_var1 >= 2 * d:
				_goal = "normal"
			elif v < ((500 * (smart + 1)) >> less):
				start_attack(md)
				return
			elif _round_walk(md):
				return
	else:
		_goal = "normal"
	if _goal == "normal" or _goal == "move":
		_goal = "normal"
		if ((d >= 3 and v < ((500 * (smart + 2)) >> less)) or v < ((500 * (smart + 1)) >> less)) and clear:
			start_attack(md)
			return
		if d >= 2:
			_step_toward(player.tile)
			return
		_melee_next = true
		start_attack(player.tile - tile)
		return
	_pause(rng.range_int(5, 14))


## D1 RhinoAi (Geometry Wraiths): from 5+ tiles with a clear run, charges in a
## straight line; whoever it slams takes its special blow (to-hit 500) and is
## knocked back a tile. Otherwise circles like a goatman and strikes up close.
func _rhino_ai(player: Player) -> void:
	var d := _distance(player)
	var md := Iso.step_toward(tile, player.tile)
	var smart := intelligence()
	if d >= 2:
		if _goal == "move" or (d >= 5 and rng.range_int(0, 3) != 0):
			if _goal != "move":
				_goal_var1 = 0
				_goal_var2 = rng.range_int(0, 1)
			_goal = "move"
			_goal_var1 += 1
			if _goal_var1 >= 2 * d:
				_goal = "normal"
			elif not _round_walk(md):
				_pause(rng.range_int(10, 19))
				return
			else:
				return
	else:
		_goal = "normal"
	var v := rng.percent()
	if d >= 5 and v < 2 * smart + 43 and _run_is_clear(player.tile):
		_charge_path = []
		var far := tile + (player.tile - tile) * 3
		for t in Iso.line_between(tile, far):
			_charge_path.append(t)
		_charging = true
		Sfx.monster(self, "attack")
		_charge_step(player)
		return
	if d >= 2:
		if rng.percent() < 2 * smart + 33 or _last == "walk":
			_step_toward(player.tile)
		else:
			_pause(rng.range_int(10, 19))
	elif v < 2 * smart + 28:
		start_attack(player.tile - tile)


func _run_is_clear(to: Vector2i) -> bool:
	for t in Iso.line_between(tile, to):
		if not room.is_passable(t) or room.occupant(t) != null:
			return false
	return true


## One step of a charge (D1 MissileID::Rhino moves the monster at 18 pixels a tick).
func _charge_step(player: Player) -> void:
	if _charge_path.is_empty():
		_charging = false
		walk_ticks = int(data["walk_ticks"])
		return
	var next: Vector2i = _charge_path.pop_front()
	var who := room.occupant(next)
	if who != null or not room.is_passable(next):
		_charging = false
		walk_ticks = int(data["walk_ticks"])
		if who == player and player.is_alive():
			var blow := data.duplicate()
			blow.merge(data.get("special", {}), true)
			blow["to_hit"] = int(GameData.combat()["charge_to_hit"])
			var roll := Combat.roll_monster_melee(blow, player.stats, room.dlvl, player.can_block(), rng)
			if roll["blocked"]:
				player.on_blocked()
			elif roll["hit"]:
				player.receive_damage(roll["damage"], self)
				player.knock_back(next - tile)
		start_hit_recovery()
		return
	walk_ticks = int(GameData.combat()["charge_walk_ticks"])
	start_walk(next)


## D1 GolumAi: walk to the nearest monster in sight and fight it; with none
## about, stay near the summoner.
var _golem_target: Monster


func _golem_ai() -> void:
	var owner := owner_player
	if owner == null or not is_instance_valid(owner) or not owner.is_alive():
		return
	var best: Monster = null
	for m in room.monsters():
		if m == self or not m.is_alive() or m.data.get("ally", false) or m.faded or m.is_talking():
			continue
		var d := _distance(m)
		if d <= 10 and room.shade_at(m.tile) > 0.0 and (best == null or d < _distance(best)):
			best = m
	_golem_target = best
	if best != null:
		if Iso.is_adjacent(tile, best.tile):
			best.wake()
			start_attack(best.tile - tile)
		else:
			_step_toward(best.tile)
	elif _distance(owner) > 2:
		_step_toward(owner.tile)


## A blow from one monster to another (the golem and what fights it): to-hit
## less the target's armour, as D1's MonsterAttackMonster.
func _hit_monster(target: Monster) -> void:
	if target == null or not is_instance_valid(target) or not target.is_alive() or not Iso.is_adjacent(tile, target.tile):
		return
	var c := GameData.combat()
	var chance := clampi(int(data["to_hit"]) - target.armor_class(), int(c["player_hit_chance_min"]), int(c["player_hit_chance_max"]))
	if rng.percent() >= chance:
		return
	var damage := rng.range_float(float(data["min_damage"]), float(data["max_damage"]))
	if target.data.get("ally", false):
		target.take_hit(damage)
	else:
		target.receive_damage(damage, owner_player)


## Damage that doesn't come from the player (monsters hitting the golem).
func take_hit(amount: float) -> void:
	if not is_alive():
		return
	life = maxf(life - amount, 0.0)
	if life <= 0.0:
		start_dying()
		killed.emit(self)
	elif Combat.monster_is_hard_hit(amount, level()):
		start_hit_recovery()


func _flash(player: Player) -> void:
	_pause(int(data["attack_ticks"]))
	# D1: the flash is a ranged attack, not a delay, so it doesn't guarantee the next one.
	_last = "ranged"
	Sfx.play("sfx/cast_arc", position, -4.0)
	if _distance(player) <= 1:
		player.receive_damage(Combat.resisted(float(level() * 2), "void", player.stats), self)


func _step_toward(goal: Vector2i) -> void:
	var step := room.find_step(tile, goal, true)
	if step != tile:
		start_walk(step)


## Walks one tile in `direction`, or the nearest open direction to it.
func _step_away(direction: Vector2i) -> bool:
	var start := Iso.DIRECTIONS.find(direction)
	for offset in [0, 1, -1, 2, -2]:
		var d: Vector2i = Iso.DIRECTIONS[(start + offset + 8) % 8]
		var next := tile + d
		var diagonal_ok := d.x == 0 or d.y == 0 or (room.is_passable(tile + Vector2i(d.x, 0)) and room.is_passable(tile + Vector2i(0, d.y)))
		if room.is_passable(next) and room.occupant(next) == null and diagonal_ok:
			start_walk(next)
			return true
	return false


## Lit tiles show monsters as usual; a Black pool's Dark Sight shows them anywhere (D1 Infravision).
func _physics_process(delta: float) -> void:
	if petrified_ticks > 0:
		petrified_ticks -= 1
		_update_light()
		queue_redraw()
		return
	super(delta)


func _update_light() -> void:
	if faded and is_alive():
		visible = false
		return
	if room.dark_sight_ticks > 0 and is_alive():
		visible = true
		modulate = Color(1.0, 0.45, 0.4) if room.shade_at(tile) <= 0.0 else room.light_color(room.shade_at(tile))
		return
	super()


func _distance(other: Actor) -> int:
	var d := (other.tile - tile).abs()
	return maxi(d.x, d.y)


func _draw() -> void:
	if is_unique() and is_alive() and not faded and not data.get("ally", false):
		_draw_halo()
	if (stone or petrified_ticks > 0) and is_alive():
		var real := body_color
		body_color = Color(0.42, 0.4, 0.42)
		# Stasis greys a sprite; an Acolyte's own stone frames are already stone.
		sprite_tint = Color(0.62, 0.62, 0.68) if petrified_ticks > 0 else Color.WHITE
		super()
		body_color = real
		sprite_tint = Color.WHITE
	else:
		super()
	if shield_ticks > 0 and is_alive():
		draw_arc(Vector2(0, -22 * body_scale), 24.0 * body_scale, 0.0, TAU, 24, Color(0.55, 0.8, 1.0, 0.75), 2.0)


## A named monster's light (Room gives it D1's radius-3 light) pooled at its
## feet: a soft gold halo, breathing slowly, so it reads in a crowd.
func _draw_halo() -> void:
	var pulse := 0.8 + 0.2 * sin(Time.get_ticks_msec() / 450.0)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.5))
	for i in 6:
		draw_circle(Vector2.ZERO, (36.0 - i * 5.0) * body_scale, Color(Item.NAME_GOLD, 0.075 * pulse))
	draw_set_transform(Vector2.ZERO)
