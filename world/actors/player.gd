class_name Player
extends Actor
## The player character. Orders come from main.gd (click to move, click a
## monster to walk to it and attack, or shoot it with a firearm, Shift+click
## to attack in place, click an item on the floor to pick it up, click a door,
## container or stairs to use it, right-click to cast the readied pattern).

signal died
signal leveled_up(new_level: int)
signal equipment_changed
signal said(text: String)
signal used_exit(exit: Fixture)
## A beacon was used, or Recall cast (beacon is null then).
signal recall_requested(beacon: Item)
## Analyze, Field Repair or Recharge was cast: the player now picks an item.
signal item_target_requested(action: String)
## Picked up from the floor (quest items react).
signal picked_up(item: Item)
## Spoke with a talking monster.
signal talked_to(monster: Monster)

var stats: CharacterStats
var inventory: Inventory
var rng: GameRng
var goal: Vector2i
var target: Monster
var pickup_target: GroundItem
var interact_target: Fixture
## True while the mouse button is held: keep attacking the target.
var keep_attacking := false
## Ticks left in which nothing can hurt the player (Pulse).
var invulnerable_ticks := 0
## Held still (Player.hold): no moving or acting until it runs out.
var held_ticks := 0
## Null Shell from a Shielding Monolith: damage drains psi first, until the level changes.
var null_shell := false
## The Exo-Golem this player has out (D1: one at a time; casting again unmakes it).
var golem: Monster

## A cast waiting to start: { source: {type, id, item?}, tile }.
var _queued_cast: Dictionary = {}
## The cast in progress, released on the action tick.
var _cast: Dictionary = {}
## What the current ATTACK state does on its action tick: melee, ranged or cast.
var _action := "melee"
var _aim_tile: Vector2i
var _weapon_ticks := 16
var _weapon_action_tick := 9
var _mana_regen := 0.0


func setup(new_stats: CharacterStats, new_rng: GameRng) -> void:
	stats = new_stats
	rng = new_rng
	var c := GameData.character_class(stats.class_id)
	walk_ticks = int(c["walk_ticks"])
	hit_recovery_ticks = int(c["hit_recovery_ticks"])
	death_ticks = int(c["death_ticks"])
	_mana_regen = float(c["mana_regen_per_second"]) / float(GameData.combat()["ticks_per_second"])
	body_color = Color(0.55, 0.62, 0.72)
	eye_color = Color(1.0, 0.92, 0.6)
	sprite = Art.sprite(stats.class_id)
	inventory = Inventory.new()
	_give_starting_kit(c)


## D1 starting gear: weapon and shield equipped, the rest carried, 100 credits.
## An entry can be a dictionary to give a staff its pattern charges.
func _give_starting_kit(c: Dictionary) -> void:
	for entry: Variant in c["start_items"]:
		var item: Item
		if entry is Dictionary:
			item = ItemGen.make_plain(entry["id"], rng)
			ItemGen.set_staff_pattern(item, entry["pattern"], int(entry["charges"]), rng)
		else:
			item = ItemGen.make_plain(entry, rng)
		var hand := "left_hand" if item.is_weapon() else "right_hand"
		if item.slot() == "hand" and not inventory.equipped.has(hand):
			inventory.equip(item, hand)
		elif item.is_equipment() and item.slot() != "hand" and not inventory.equipped.has(item.slot()):
			inventory.equip(item, item.slot())
		else:
			inventory.auto_place(item)
	inventory.add_gold(int(c["start_gold"]))
	refresh_equipment()


func place(new_room: Room, start: Vector2i) -> void:
	super(new_room, start)
	goal = start
	room.set_light_radius(stats.light_radius())


func weapon() -> Item:
	for hand in ["left_hand", "right_hand"]:
		var item: Item = inventory.equipped.get(hand)
		if item != null and item.is_weapon():
			return item
	return null


## The look worn armour gives the hero (data/armor_looks.json): "body" or "head", "" for none.
func armor_look(slot: String) -> String:
	var item: Item = inventory.equipped.get(slot)
	if item == null:
		return ""
	return str(GameData.table("armor_looks")[slot].get(item.base_id, ""))


## What the hero visibly holds (a helmet first, so held gear in front of the head stays on top): the shield's layer, then the weapon's on top (one look per item
## family, Art.sprite "gear"). Empty hands draw the bare body.
func _gear_layers() -> Array:
	var layers := []
	var helm := armor_look("head")
	if helm != "":
		layers.append("helm_" + helm)
	for hand in ["left_hand", "right_hand"]:
		var item: Item = inventory.equipped.get(hand)
		if item != null and item.is_shield():
			var look := str(GameData.table("armor_looks")["shield"].get(item.base_id, ""))
			layers.append("shield_" + look if look != "" else "shield")
			break
	var w := weapon()
	if w != null:
		layers.append(w.family())
	return layers


func has_firearm() -> bool:
	var w := weapon()
	return w != null and w.family() == "firearm" and w in stats.active_items


## Call after anything equips or unequips an item.
func refresh_equipment() -> void:
	if Codex.active != null:
		for item in inventory.all_items():
			Codex.active.note_item(item)
	stats.apply_equipment(inventory.equipped_items())
	# D1 attack speed depends on the class and weapon kind; speed affixes skip frames.
	var w := weapon()
	var frames: Array = GameData.character_class(stats.class_id)["attack_frames"][w.family() if w != null else "none"]
	var skip := stats.b("attack_speed")
	_weapon_ticks = int(frames[0]) - skip
	_weapon_action_tick = maxi(int(frames[1]) - skip, 1)
	attack_ticks = _weapon_ticks
	attack_action_tick = _weapon_action_tick
	hit_recovery_ticks = maxi(int(GameData.character_class(stats.class_id)["hit_recovery_ticks"]) - stats.b("hit_recovery"), 1)
	sprite = Art.sprite_look(stats.class_id, armor_look("body"))
	if room != null:
		room.set_light_radius(stats.light_radius())
	equipment_changed.emit()


## Can't move or act for `ticks` (the bunkhouse visit): orders given meanwhile are dropped.
func hold(ticks: int) -> void:
	held_ticks = ticks
	clear_orders()


func clear_orders() -> void:
	target = null
	pickup_target = null
	interact_target = null
	_queued_cast = {}
	goal = tile


func order_move(to: Vector2i) -> void:
	clear_orders()
	goal = to


func order_attack(monster: Monster) -> void:
	clear_orders()
	target = monster


func order_pickup(node: GroundItem) -> void:
	clear_orders()
	pickup_target = node
	goal = node.tile


func order_interact(fixture: Fixture) -> void:
	clear_orders()
	interact_target = fixture


func order_attack_in_place(toward: Vector2i) -> void:
	clear_orders()
	if state == State.IDLE:
		_aim_tile = toward
		start_attack(Iso.step_toward(tile, toward))


## Right-click: cast `source` ({ type: pattern | skill | scroll | staff, id })
## toward `at` once the current step is done. D1 stops walking to cast.
func order_cast(source: Dictionary, at: Vector2i) -> void:
	if source.is_empty():
		return
	clear_orders()
	_queued_cast = { "source": source, "tile": at }
	if state == State.IDLE:
		_think()


func is_casting() -> bool:
	return not _queued_cast.is_empty() or (state == State.ATTACK and _action == "cast")


func can_block() -> bool:
	return state == State.IDLE or state == State.ATTACK


func gain_xp(amount: int) -> void:
	if stats.add_xp(amount) > 0:
		leveled_up.emit(stats.clvl)


## Uses an injector, serum, recall beacon or data-core. Scrolls are cast
## through cast_scroll; Analysis scans are aimed by the UI.
func use_item(item: Item) -> void:
	if not is_alive():
		return
	if item.is_data_core():
		read_data_core(item)
		return
	if not item.is_usable():
		return
	if item.base()["use"] == "portal":
		recall_requested.emit(item)
		return
	var use: String = item.base()["use"]
	if use == "spectral":
		# D1 Spectral Elixir: +3 to every attribute (each up to the class maximum).
		for s in ["str", "mag", "dex", "vit"]:
			for i in int(item.base().get("amount", 3)):
				stats.use_serum(s)
		refresh_equipment()
	elif use == "serum":
		if not stats.use_serum(item.base()["stat"]):
			said.emit("I can't get any stronger that way.")
			return
		refresh_equipment()
	else:
		stats.use_injector(use, rng, float(item.base().get("potency", 1.0)))
	inventory.remove(item)


## Reads a pattern scroll toward `at` (D1 casts it at the cursor at once).
func cast_scroll(item: Item, at: Vector2i) -> void:
	order_cast({ "type": "scroll", "id": item.pattern_id(), "item": item }, at)


## D1 reading a book: needs the Magic, teaches the pattern or raises it a
## level (up to 15), and refills the pattern's mana cost. Used up either way.
func read_data_core(item: Item) -> bool:
	if item.teaches_hronir != "":
		inventory.remove(item)
		if not learn_hronir(item.teaches_hronir):
			said.emit("The script says nothing it hasn't said before.")
		return true
	if not stats.meets_requirements(item):
		said.emit("I need more magic to make sense of this.")
		return false
	var name := Patterns.display_name(item.pattern)
	if stats.learn(item.pattern):
		stats.restore_mana(float(Patterns.data(item.pattern)["mana"]))
		said.emit("%s, level %d." % [name, stats.pattern_base(item.pattern)])
	else:
		said.emit("I can learn no more of %s." % name)
	inventory.remove(item)
	return true


## Learns a Hronir (GDD: it only exists once expected). Any carried or worn
## item already holding its glyphs in order becomes it on the spot.
## False if it was already known.
func learn_hronir(id: String) -> bool:
	if id in stats.hronir_known:
		return false
	stats.hronir_known.append(id)
	Codex.record("hronir", id)
	said.emit("You understand a Hronir. %s." % Hronir.describe(id))
	for item in Hronir.form_all(inventory.all_items(), stats.hronir_known):
		said.emit("The %s becomes %s." % [item.base_name(), item.display_name()])
	refresh_equipment()
	return true


func receive_damage(amount: float, attacker: Monster = null) -> void:
	if not is_alive() or invulnerable_ticks > 0:
		return
	if null_shell and stats.mana > 0.0:
		var soaked := minf(stats.mana, amount)
		stats.mana -= soaked
		amount -= soaked
		if amount <= 0.0:
			return
	var taken := stats.take_damage(amount)
	Sfx.play("sfx/player_death" if stats.is_dead() else "sfx/player_hurt", position, -3.0)
	if attacker != null and stats.b("thorns_max") > 0:
		attacker.receive_damage(rng.range_int(stats.b("thorns_min"), stats.b("thorns_max")), self)
	if attacker != null and stats.b("void_thorns_max") > 0 and not ("void" in attacker.data.get("immunities", [])):
		attacker.receive_damage(rng.range_int(stats.b("void_thorns_min"), stats.b("void_thorns_max")), self)
	if stats.is_dead():
		start_dying()
		died.emit()
	elif Combat.player_is_hard_hit(taken, stats.clvl):
		start_hit_recovery()


func _physics_process(delta: float) -> void:
	super(delta)
	if held_ticks > 0:
		held_ticks -= 1
	if _block_ticks > 0:
		_block_ticks -= 1
	if invulnerable_ticks > 0:
		invulnerable_ticks -= 1
	if _mana_regen > 0.0 and is_alive():
		# Marrow shards raise psi regeneration by a percentage (D2 skulls' Regenerate Mana).
		stats.restore_mana(_mana_regen * (1.0 + stats.b("mana_regen_percent") / 100.0))
	# Hronir that keep a pattern up: Starless (Null Shell), Lantern (Dark Sight).
	if stats.b("null_shell") > 0:
		null_shell = true
	if stats.b("dark_sight") > 0 and room != null:
		room.dark_sight_ticks = maxi(room.dark_sight_ticks, 2)
	if stats.b("life_regen") > 0 and is_alive():
		# D2 Replenish Life: value x 25/256 life a second.
		stats.heal(stats.b("life_regen") * 25.0 / 256.0 / float(GameData.combat()["ticks_per_second"]))
	if stats.b("life_drain") > 0 and is_alive() and room != null and not room.is_town:
		# D1 DRAINLIFE (Ouroboros): 4/64 life every 1/20 s outside town, and it can kill.
		stats.life = maxf(stats.life - 4.0 / 64.0 * 20.0 / float(GameData.combat()["ticks_per_second"]), 0.0)
		if stats.is_dead():
			start_dying()
			died.emit()


func start_attack(direction: Vector2i) -> void:
	attack_ticks = _weapon_ticks
	attack_action_tick = _weapon_action_tick
	_action = "ranged" if has_firearm() else "melee"
	super(direction if direction != Vector2i.ZERO else facing)


func _think() -> void:
	if held_ticks > 0:
		clear_orders()
		return
	if not _queued_cast.is_empty():
		var order := _queued_cast
		_queued_cast = {}
		goal = tile
		_begin_cast(order)
		return
	# While busy with a monster, item or object, the walk goal follows the
	# player, so finishing the job leaves them standing where they are.
	if target != null or pickup_target != null or interact_target != null:
		goal = tile
	if interact_target != null:
		_approach_fixture(interact_target)
		return
	if pickup_target != null:
		if not is_instance_valid(pickup_target) or pickup_target.is_queued_for_deletion():
			pickup_target = null
			return
		if tile == pickup_target.tile or Iso.is_adjacent(tile, pickup_target.tile):
			_pick_up(pickup_target)
			pickup_target = null
			goal = tile
			return
		var to_item := room.find_step(tile, pickup_target.tile, false)
		if to_item != tile:
			start_walk(to_item)
		else:
			pickup_target = null
		return
	if target != null:
		if not target.is_alive():
			target = null
			return
		# D1: clicking a monster that talks walks up and talks instead.
		if target.is_talking():
			if Iso.is_adjacent(tile, target.tile):
				var line := target.talk_to(self)
				if line != "":
					said.emit(line)
					talked_to.emit(target)
				target = null
				return
			var to_talker := room.find_step(tile, target.tile, true)
			if to_talker != tile:
				start_walk(to_talker)
			else:
				target = null
			return
		# D1: a firearm shoots from where you stand; melee walks up first.
		if has_firearm() or Iso.is_adjacent(tile, target.tile):
			_aim_tile = target.tile
			start_attack(Iso.step_toward(tile, target.tile))
			if not keep_attacking:
				target = null
			return
		var step := room.find_step(tile, target.tile, true)
		if step != tile:
			start_walk(step)
		return
	if goal != tile:
		var step := room.find_step(tile, goal, false)
		if step == tile:
			goal = tile
		else:
			start_walk(step)


func _approach_fixture(fixture: Fixture) -> void:
	if fixture.used_from_tile():
		if tile == fixture.tile:
			interact_target = null
			used_exit.emit(fixture)
			return
		var onto := room.find_step(tile, fixture.tile, false)
		if onto != tile:
			start_walk(onto)
		else:
			interact_target = null
		return
	if Iso.is_adjacent(tile, fixture.tile):
		facing = fixture.tile - tile
		interact_target = null
		fixture.interact(self)
		return
	# Head for the nearest open tile beside it: pathing at the solid fixture
	# itself can fall back on "closest point" and flip between two tiles.
	var spot := room.nearest_beside(tile, fixture.tile)
	var step := room.find_step(tile, spot, false) if spot != Vector2i(-1, -1) else tile
	if step != tile:
		start_walk(step)
	else:
		interact_target = null


func _pick_up(node: GroundItem) -> void:
	if inventory.auto_place(node.item):
		room.remove_ground_item(node)
		picked_up.emit(node.item)
	else:
		said.emit("I have no room for that.")


func _on_attack_action() -> void:
	match _action:
		"cast": _release_cast()
		"ranged": _fire()
		_: _melee_hit()


func _melee_hit() -> void:
	Sfx.play("sfx/player_swing", position, -4.0)
	var victim := room.occupant(tile + facing) as Monster
	if victim == null or not victim.is_alive():
		return
	var roll := Combat.roll_player_melee(stats, victim.armor_class(), rng, victim.data.get("immunities", []))
	if not roll["hit"]:
		return
	var damage: int = _vs_unnatural(victim, roll["damage"])
	_maybe_wear(["weapon"], "melee_hit_one_in")
	_steal(damage)
	victim.receive_damage(damage, self)
	# Hollow Choir: a chance on each hit to cast Resonance Ring.
	if stats.b("ring_on_hit") > 0 and rng.percent() < stats.b("ring_on_hit"):
		_make_effect("resonance_ring", maxi(stats.pattern_level("resonance_ring"), 1), tile)


## D1 ranged attack: the round flies toward where the player aimed. The
## weapon wears 1 shot in 40.
func _fire() -> void:
	var shot := Shot.new()
	shot.launch(room, self, Shot.Kind.ROUND, _aim_tile, float(Patterns.effects()["arrow_speed"]))
	Sfx.play("sfx/player_shot", position, -3.0)
	FxOnce.play(room, "muzzle_flash", position + Iso.to_world(facing).normalized() * 14.0 + Vector2(0, -30))
	_maybe_wear(["weapon"], "ranged_hit_one_in")


func _steal(damage: float) -> void:
	if stats.b("life_steal") > 0:
		stats.heal(damage * stats.b("life_steal") / 100.0)
	if stats.b("mana_steal") > 0:
		stats.restore_mana(damage * stats.b("mana_steal") / 100.0)


## A round reaching a monster. True if it hit.
func shot_hit(monster: Monster, distance: int) -> bool:
	var roll := Combat.roll_player_ranged(stats, monster.armor_class(), distance, rng, monster.data.get("immunities", []))
	if not roll["hit"]:
		return false
	var damage := _vs_unnatural(monster, roll["damage"])
	_steal(damage)
	monster.receive_damage(damage, self)
	return true


## Lotus shards (D2 diamonds' damage vs. undead): more against the dead and the
## Sleeper's Spawn. D1 3XDAMVDEM relics triple damage against demons.
func _vs_unnatural(monster: Monster, damage: int) -> int:
	var percent := 0
	var spawn: bool = monster.data.get("family", "") == "sleeper_spawn"
	if spawn or monster.data.get("monster_class", "") == "undead":
		percent += stats.b("damage_vs_unnatural")
	if spawn:
		percent += stats.b("damage_vs_spawn")  # Oruk glyphs
	if Codex.active != null:
		percent += Codex.active.family_bonus(monster.data.get("family", ""))  # a complete bestiary entry
	damage += damage * percent / 100
	if stats.b("triple_vs_demons") > 0 and monster.data.get("monster_class", "") == "demon":
		damage *= 3
	return damage


## D1 MonsterMHit for a pattern: a monster immune to the element can't be
## hit; a resistant one takes a quarter. True if it hit.
func psi_hit(monster: Monster, amount: float, element: String, distance: int) -> bool:
	if not monster.is_alive() or element in monster.data.get("immunities", []):
		return false
	if rng.percent() >= Combat.psionic_hit_chance(stats, monster.level(), distance):
		return false
	if element in monster.data.get("resistances", []):
		amount /= 4.0
	amount *= 1.0 + stats.b("pattern_damage") / 100.0  # Umbral shards in a shield
	monster.receive_damage(amount, self)
	return true


# --- casting -------------------------------------------------------------------

## Why `source` can't be cast right now, or "" if it can.
func cast_problem(source: Dictionary) -> String:
	var id: String = source["id"]
	if not Patterns.exists(id):
		return "Nothing to cast."
	if room != null and room.is_town and not Patterns.data(id)["town"]:
		return "Not here. Not among the colonists."
	match source["type"]:
		"pattern":
			if not stats.knows(id):
				return "I don't know that pattern."
			if stats.mana < Patterns.mana_cost(id, stats.pattern_level(id), stats):
				return "Not enough psi."
		"scroll":
			if _find_scroll(source) == null:
				return "I have no more of those."
		"staff":
			var staff := weapon()
			if staff == null or staff.pattern != id or staff.charges <= 0:
				return "The staff is spent."
			if not staff in stats.active_items:
				return "I can't use this staff yet."
	return ""


func _find_scroll(source: Dictionary) -> Item:
	var held: Item = source.get("item")
	if held != null and inventory.all_items().has(held):
		return held
	for item in inventory.all_items():
		if item.is_usable() and item.pattern_id() == source["id"]:
			return item
	return null


func _begin_cast(order: Dictionary) -> void:
	var problem := cast_problem(order["source"])
	if problem != "":
		said.emit(problem)
		return
	var at: Vector2i = order["tile"]
	if at != tile:
		facing = Iso.step_toward(tile, at)
	_cast = order
	var frames: Array = GameData.character_class(stats.class_id)["attack_frames"]["cast"]
	attack_ticks = int(frames[0])
	attack_action_tick = int(frames[1])
	if stats.b("cast_speed") > 0:
		# Echo: faster casting (a quarter off the cast, action tick kept inside it).
		attack_ticks = maxi(attack_ticks * 3 / 4, 2)
		attack_action_tick = mini(maxi(attack_action_tick * 3 / 4, 1), attack_ticks)
	_action = "cast"
	_set_state(State.ATTACK)


## D1 CastSpell on the action frame: check again, make the effect, and pay
## for it unless it fizzled.
func _release_cast() -> void:
	var order := _cast
	_cast = {}
	if order.is_empty():
		return
	var source: Dictionary = order["source"]
	if cast_problem(source) != "":
		return
	var id: String = source["id"]
	var level := stats.pattern_level(id)
	var cost := Patterns.mana_cost(id, level, stats)
	if not _make_effect(id, level, order["tile"]):
		return
	var element: String = Patterns.data(id).get("element", "none")
	Sfx.play({ "thermal": "sfx/cast_thermal", "arc": "sfx/cast_arc" }.get(element, "sfx/cast_plain"), position, -3.0)
	if Patterns.data(id).get("kind", "") == "wall":
		Sfx.play("sfx/wall_roar", Iso.to_world(order["tile"]), -6.0)
	match source["type"]:
		"pattern":
			stats.mana = maxf(stats.mana - cost, 0.0)
		"scroll":
			inventory.remove(_find_scroll(source))
		"staff":
			weapon().charges -= 1


## The pattern's effect. False if it fizzled (nowhere for a wall).
func _make_effect(id: String, level: int, at: Vector2i) -> bool:
	match Patterns.data(id)["kind"]:
		"bolt":
			var lance := Shot.new()
			lance.damage = Patterns.ember_damage(stats, level, rng)
			lance.element = "thermal"
			lance.launch(room, self, Shot.Kind.LANCE, at, Patterns.bolt_speed(level))
		"sparks":
			for i in Patterns.spark_count(level):
				var spark := Shot.new()
				spark.damage = Patterns.spark_damage(stats, rng)
				spark.element = "arc"
				spark.launch(room, self, Shot.Kind.SPARK, at, float(Patterns.effects()["spark_speed"]))
		"void_bolt":
			var bolt := Shot.new()
			bolt.element = "void"
			bolt.launch(room, self, Shot.Kind.VOID, at, float(Patterns.effects()["void_bolt_speed"]))
		"heal":
			stats.heal(Patterns.mend_amount(stats, level, rng))
		"identify":
			item_target_requested.emit("analyze")
		"portal":
			recall_requested.emit(null)
		"wall":
			var spot := ThresholdWall.find_spot(room, tile, at)
			if spot == Vector2i(-1, -1):
				return false
			ThresholdWall.new().start(room, self, spot, level)
		"lightning":
			ConduitBolt.new().start(room, self, at, level)
		"pulse":
			PulseBurst.new().start(room, self, level)
		"repair":
			item_target_requested.emit("repair")
		"recharge":
			item_target_requested.emit("recharge")
		"disarm":
			# D1 TryDisarm: nothing says whether it worked; the Scout sees "Trapped" go.
			room.try_disarm(at, self)
		"stasis":
			return _stasis(at, level)
		"dark_sight":
			room.dark_sight_ticks = maxi(room.dark_sight_ticks, Patterns.dark_sight_ticks(level))
		"slip":
			slip(rng)
		"null_shell":
			if null_shell:
				return false
			null_shell = true
		"fireball":
			var ball := Shot.new()
			ball.damage = Patterns.fireball_damage(stats, level, rng)
			ball.element = "thermal"
			ball.launch(room, self, Shot.Kind.FIREBALL, at, Patterns.fireball_speed(level))
		"sentinel":
			return SentinelDrone.new().start(room, self, at, level)
		"chain":
			# D1 Chain Lightning: one bolt at the target and one at every monster in reach.
			ConduitBolt.new().start(room, self, at, level)
			var reach := Patterns.chain_radius(level)
			for m in room.monsters():
				if m.is_alive() and not m.data.get("ally", false) and maxi(absi(m.tile.x - tile.x), absi(m.tile.y - tile.y)) <= reach:
					ConduitBolt.new().start(room, self, m.tile, level)
		"wave":
			ThermalWave.new().start(room, self, at, level)
		"ring":
			# D1 Nova: 36 balls along the 4-tile arc offsets, each way round.
			var damage := Patterns.ring_damage(stats, level, rng)
			for q in [Vector2i(4, 0), Vector2i(4, 1), Vector2i(4, 2), Vector2i(4, 3), Vector2i(4, 4), Vector2i(3, 4), Vector2i(2, 4), Vector2i(1, 4), Vector2i(0, 4)]:
				for o in [q, Vector2i(q.y, q.x), Vector2i(-q.x, q.y), Vector2i(q.x, -q.y)]:
					var ball := Shot.new()
					ball.damage = damage
					ball.element = "arc"
					ball.launch(room, self, Shot.Kind.RING, tile + o, float(Patterns.effects()["nova_speed"]))
		"golem":
			return _summon_golem(at, level)
		"teleport":
			var spot := _free_spot_near(at, int(Patterns.effects()["teleport_search"]))
			if spot == Vector2i(-1, -1):
				return false
			teleport(spot)
		"unmaking":
			# D1 Apocalypse: every monster in the 17 x 17 around, on open ground.
			var r := int(Patterns.effects()["unmaking_radius"])
			for m in room.monsters():
				if m.is_alive() and not m.data.get("ally", false) and absi(m.tile.x - tile.x) <= r and absi(m.tile.y - tile.y) <= r:
					psi_hit(m, Patterns.unmaking_damage(stats, rng), "none", maxi(absi(m.tile.x - tile.x), absi(m.tile.y - tile.y)))
		"telekinesis":
			return _telekinesis(at)
	return true


## D1 Stone Curse: freezes the monster nearest the target (within 5 tiles).
## Not on bosses that D1 spares, nor on one already frozen.
func _stasis(at: Vector2i, level: int) -> bool:
	var best: Monster = null
	for m in room.monsters():
		if not m.is_alive() or m.data.get("ally", false) or m.faded or m._charging or m.data.get("stasis_immune", false):
			continue
		var d := maxi(absi(m.tile.x - at.x), absi(m.tile.y - at.y))
		if d <= int(Patterns.effects()["teleport_search"]) and (best == null or d < maxi(absi(best.tile.x - at.x), absi(best.tile.y - at.y))):
			best = m
	if best == null or best.petrified_ticks > 0:
		return false
	best.petrified_ticks = Patterns.stasis_ticks(level)
	best.wake()
	best.queue_redraw()
	return true


## D1 Golem: casting again with one out unmakes the old one.
func _summon_golem(at: Vector2i, level: int) -> bool:
	if golem != null and is_instance_valid(golem) and golem.is_alive():
		golem.take_hit(golem.life + 1.0)
		golem = null
		return true
	var spot := _free_spot_near(at, int(Patterns.effects()["teleport_search"]))
	if spot == Vector2i(-1, -1):
		return false
	var g := Monster.new()
	g.setup("exo_golem", rng.derive("golem"))
	var gs := Patterns.golem_stats(stats, level)
	g.data = g.data.duplicate()
	g.data["armor_class"] = gs["armor"]
	g.data["to_hit"] = gs["to_hit"]
	g.data["min_damage"] = gs["min"]
	g.data["max_damage"] = gs["max"]
	g.max_life = maxf(gs["life"], 1.0)
	g.life = g.max_life
	g.owner_player = self
	g.active = true
	room.add_monster(g, spot)
	golem = g
	return true


## D1 Telekinesis: opens a door or container, pulls an item to you, or
## shoves a monster back a tile, from a distance.
func _telekinesis(at: Vector2i) -> bool:
	var fixture := room.fixture_at(at)
	if fixture is Door or fixture is LootContainer:
		fixture.interact(self)
		return true
	var node := room.ground_item_at_tile(at)
	if node != null:
		_pick_up(node)
		return true
	var m := room.occupant(at) as Monster
	if m != null and m.is_alive():
		var push := Iso.step_toward(tile, at)
		var next := m.tile + push
		if room.is_passable(next) and room.occupant(next) == null and m.state != Actor.State.WALK:
			room.vacate(m, m.tile)
			m.tile = next
			room.occupy(m, next)
			m.snap_position(Iso.to_world(next))
		m.start_hit_recovery()
		return true
	return false


## The nearest free floor tile within `reach` of `near` (D1 FindClosestValidPosition).
func _free_spot_near(near: Vector2i, reach: int) -> Vector2i:
	for r in reach + 1:
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if maxi(absi(dx), absi(dy)) != r:
					continue
				var t := near + Vector2i(dx, dy)
				if room.is_passable(t) and room.occupant(t) == null and room.fixture_at(t) == null:
					return t
	return Vector2i(-1, -1)


## Slip and the Folding Monolith (D1 Phasing).
func slip(rng: GameRng) -> void:
	# D1 Phasing: a free tile at random, 4-6 away on both axes (outside the 7 x 7 around).
	var targets: Array[Vector2i] = []
	for y in range(-6, 7):
		for x in range(-6, 7):
			if absi(x) <= 3 or absi(y) <= 3:
				continue
			var spot := tile + Vector2i(x, y)
			if room.is_passable(spot) and room.occupant(spot) == null and room.fixture_at(spot) == null:
				targets.append(spot)
	if not targets.is_empty():
		teleport(targets[rng.range_int(0, targets.size() - 1)])


func teleport(to: Vector2i) -> void:
	if state == State.WALK:
		_set_state(State.IDLE)
		room.vacate(self, _walk_from)
	room.vacate(self, tile)
	tile = to
	room.occupy(self, tile)
	snap_position(Iso.to_world(tile))
	clear_orders()
	room.update_light(tile)


## Field Repair or Recharge on an item the player picked. False if not possible.
func use_skill_on(action: String, item: Item) -> bool:
	match action:
		"repair":
			if item.max_durability <= 0 or item.indestructible or item.durability >= item.max_durability:
				return false
			if not Patterns.field_repair(item, stats.clvl, rng):
				inventory.remove(item)
				said.emit("The %s falls apart." % item.display_name())
		"recharge":
			if item.pattern == "" or not item.is_weapon() or item.charges >= item.max_charges:
				return false
			if not Patterns.recharge(item, stats.clvl, rng):
				said.emit("The staff can hold no more charges.")
		_:
			return false
	refresh_equipment()
	return true


## D1: the end of a hard-hit recovery wears body armor or the helmet.
func _on_hit_recovery_done() -> void:
	var d: Dictionary = GameData.combat()["durability"]
	if rng.range_int(0, int(d["armor_skip_one_in"]) - 1) == 0:
		return
	var body: Item = inventory.equipped.get("body")
	var head: Item = inventory.equipped.get("head")
	var worn := body
	if body == null or (head != null and rng.range_int(0, int(d["helmet_one_in"]) - 1) == 0):
		worn = head
	if worn != null:
		_wear(worn)


## Called when a monster's attack is blocked: D1 wears the shield 1 in 10.
## D1 MissToMonst: a charging monster's slam throws the player back a tile
## (if it's free) and into hit recovery.
func knock_back(direction: Vector2i) -> void:
	if not is_alive() or stats.b("no_knockback") > 0:  # Bulkhead
		return
	var next := tile + direction
	if state != State.WALK and room.is_passable(next) and room.occupant(next) == null:
		room.vacate(self, tile)
		tile = next
		room.occupy(self, tile)
		snap_position(Iso.to_world(tile))
		room.update_light(tile)
	clear_orders()
	start_hit_recovery()


## Ticks left of the block animation (D1 shows the block pose while standing).
const BLOCK_TICKS := 6
var _block_ticks := 0


func _anim() -> Array:
	if state == State.ATTACK and _action == "cast" and sprite["anims"].has("cast"):
		return ["cast", _frame_of("cast", attack_ticks)]
	if state == State.ATTACK and _action == "ranged" and sprite["anims"].has("shoot"):
		return ["shoot", _frame_of("shoot", attack_ticks)]
	if state == State.IDLE and _block_ticks > 0 and sprite["anims"].has("block"):
		var frames: int = sprite["anims"]["block"]["frames"]
		return ["block", mini((BLOCK_TICKS - _block_ticks) * frames / BLOCK_TICKS, frames - 1)]
	if room != null and not room.is_town and (state == State.IDLE or state == State.WALK):
		var anim := ("ready_" if state == State.IDLE else "advance_") + stance()
		if sprite["anims"].has(anim):
			var frames: int = sprite["anims"][anim]["frames"]
			if state == State.IDLE:
				return [anim, posmod(_clock / READY_TICKS_PER_FRAME, frames)]
			var cycle := maxi(walk_ticks * STRIDE_TILES, 1)
			return [anim, (_stride % cycle) * frames / cycle]
	return super()


## Outside town the hero stands and walks on guard (D1's dungeon stance), one stance per load-out
## (art/concepts/classes/stances.json): a firearm, a psi staff, a two-handed weapon, a shield, or one hand.
const READY_TICKS_PER_FRAME := 4   # one slow breath: 16 frames, about 3 s

func stance() -> String:
	var w := weapon()
	if w != null:
		match w.family():
			"firearm": return "firearm"
			"psi_staff": return "staff"
		if w.is_two_handed():
			return "twohand"
	for hand in ["left_hand", "right_hand"]:
		var item: Item = inventory.equipped.get(hand)
		if item != null and item.is_shield():
			return "shield"
	return "onehand"


func on_blocked() -> void:
	_block_ticks = BLOCK_TICKS
	Sfx.play("sfx/player_block", position, -3.0)
	_maybe_wear(["shield"], "block_one_in")


func _maybe_wear(kinds: Array, odds_key: String) -> void:
	if rng.range_int(0, int(GameData.combat()["durability"][odds_key]) - 1) != 0:
		return
	for hand in ["left_hand", "right_hand"]:
		var item: Item = inventory.equipped.get(hand)
		if item != null and ((item.is_weapon() and "weapon" in kinds) or (item.is_shield() and "shield" in kinds)):
			_wear(item)
			return


## Takes one point of durability; at zero the item breaks and is gone (D1).
func _wear(item: Item) -> void:
	if item.indestructible or item.max_durability <= 0:
		return
	item.durability -= 1
	if item.durability <= 0:
		inventory.remove(item)
		refresh_equipment()
		said.emit("Your %s breaks." % item.display_name())


func _update_light() -> void:
	visible = true
	modulate = room.light_color(1.0)
