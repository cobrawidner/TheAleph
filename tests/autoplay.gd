extends Node
## Plays the game by itself: starts in Kessler's Reach and takes the lift
## down; fights whatever it sees, grabs loot, opens containers near its path,
## drinks injectors when hurt, and takes the stairs down until the sealed
## door on level 4. On first reaching level 2 it is handed a recall beacon,
## goes home, sells, repairs, identifies and buys injectors through the real
## store screens, then walks back through the portal. Logs each level and saves
## screenshots to user://autoplay/ when not headless.
## Usage: godot --path . --fixed-fps 20 --quit-after 20000 res://tests/autoplay.tscn
## Add "-- --death" to test dying instead, "-- --town-only" to just run the
## store errands, "-- --keep-save" to continue the last autoplay save,
## "-- --class scout" (or psion) to play another class (the Psion casts its
## readied pattern at foes while it has the psi), "-- --start 13" to drop
## straight to a level (with --immortal, to exercise deep levels). In the
## Dreaming Flesh it goes for Varga when level 15's way down is shut, and on
## level 16 tears out the nerve clusters and then fights the Avatar. "-- --strong"
## makes it hit like an endgame character (test harness only).

const SHOT_TICKS := [3, 200, 900]

var main: Node
var tick := 0
var kills := 0
var opened := 0
var lowest_life := 999.0
var deepest := 1
var _seen_dlvl := 0
var _level_ticks := 0
var _known: Dictionary = {}
var _sealed_reached := false
var _route: Dictionary = {}
var _route_dlvl := 0
var rescues := 0
var _no_room: Dictionary = {}
var _unreachable: Dictionary = {}
var _tries: Dictionary = {}
var _chasing: Monster
var _chase_tile := Vector2i.ZERO
var _chase_ticks := 0
var _last_progress_tick := 0
var _last_tile := Vector2i.ZERO


var town_trips := 0
var errands: Array[String] = []
var _errands_done := false
var _recalled := false


func _ready() -> void:
	SaveGame.path = "user://saves/autoplay.json"
	if not "--keep-save" in OS.get_cmdline_user_args():
		SaveGame.delete()
	main = load("res://world/main.tscn").instantiate()
	main.auto_class = _arg_after("--class", "marine")
	main.forced_seed = int(_arg_after("--seed", "-1"))
	add_child(main)
	# "-- --difficulty stirring": play the new game on a harder difficulty (levels are built later).
	GameData.difficulty = _arg_after("--difficulty", GameData.difficulty)
	DirAccess.make_dir_recursive_absolute("user://autoplay")


func _physics_process(_delta: float) -> void:
	tick += 1
	var player: Player = main.player
	var room: Room = main.room
	if "--immortal" in OS.get_cmdline_user_args():
		# Test harness only: keep life up so the deep levels' generation and AI get exercised.
		player.stats.life = player.stats.max_life()
		player.invulnerable_ticks = maxi(player.invulnerable_ticks, 2)
	if "--strong" in OS.get_cmdline_user_args():
		# Test harness only: hit like an endgame character, to reach the deep bosses quickly.
		player.stats.bonus["to_hit"] = 200
		player.stats.bonus["damage_flat"] = 250
	var start := int(_arg_after("--start", "0"))
	if start > 0 and tick == 5 and room.is_town:
		_recalled = true
		_errands_done = true
		main.deepest = start
		main.go_to_level(start, "up_stairs")
		return
	if room.dlvl != _seen_dlvl:
		_seen_dlvl = room.dlvl
		deepest = maxi(deepest, room.dlvl)
		_level_ticks = 0
		_report_level(room)
	_level_ticks += 1
	for m in room.monsters():
		if not _known.has(m):
			_known[m] = true
			m.killed.connect(func(_x: Monster) -> void: kills += 1)
	lowest_life = minf(lowest_life, player.stats.life)
	if "--death" in OS.get_cmdline_user_args():
		# Go looking for a fight at 1 life, with no rescues and no injectors.
		if tick == 1:
			player.stats.life = 1.0
			for i in player.inventory.belt.size():
				player.inventory.belt[i] = null
		if player.is_alive():
			_play(player, room)
	elif player.is_alive():
		# Test harness only: refill instead of dying so every level gets exercised.
		if player.stats.life < player.stats.max_life() * 0.25:
			rescues += 1
			player.stats.life = player.stats.max_life()
		_play(player, room)
		if player.tile != _last_tile:
			_last_tile = player.tile
			_last_progress_tick = tick
		elif (tick - _last_progress_tick) % 3000 == 600 and not _sealed_reached:
			print("    STUCK at tick %d: state %s tile %s target %s pickup %s interact %s" % [tick, player.state, player.tile,
				player.target.monster_id + str(player.target.tile) if player.target else "-",
				player.pickup_target.tile if player.pickup_target else "-",
				(player.interact_target.display_name() + str(player.interact_target.tile)) if player.interact_target else "-"])
			for m in room.monsters():
				if m.is_alive() and maxi(absi(m.tile.x - player.tile.x), absi(m.tile.y - player.tile.y)) <= 6:
					print("      near: %s %s state %s faded %s talk %d active %s goal %s" % [m.monster_id, m.tile, m.state, m.faded, m.talk_state, m.active, m._goal])
	if _level_ticks == 10:
		_shot("level%d_arrive" % room.dlvl)
	if _level_ticks == 400:
		_shot("level%d_explore" % room.dlvl)
	if tick % 1000 == 0:
		_report()
		if OS.get_cmdline_user_args().has("--debug"):
			print("    state %s tile %s goal %s target %s pickup %s interact %s stairs %s" % [player.state, player.tile, player.goal,
				player.target.monster_id + str(player.target.tile) if player.target else "-",
				player.pickup_target.tile if player.pickup_target else "-",
				(player.interact_target.display_name() + str(player.interact_target.tile)) if player.interact_target else "-",
				room.stairs_down.tile if room.stairs_down else "-"])
			for m in room.monsters():
				if m.is_alive() and maxi(absi(m.tile.x - player.tile.x), absi(m.tile.y - player.tile.y)) <= 6:
					print("      near: %s %s state %s faded %s visible %s active %s goal %s" % [m.monster_id, m.tile, m.state, m.faded, m.visible, m.active, m._goal])
			for y in range(player.tile.y - 3, player.tile.y + 4):
				var row := ""
				for x in range(player.tile.x - 6, player.tile.x + 3):
					var t := Vector2i(x, y)
					row += "@" if t == player.tile else ("M" if room.occupant(t) != null else ("#" if not room.is_passable(t) else "."))
				print("      " + row)


func _arg_after(flag: String, fallback: String) -> String:
	var args := OS.get_cmdline_user_args()
	var i := args.find(flag)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


var casts := 0


func _play(player: Player, room: Room) -> void:
	if room.is_town:
		_town(player, room)
		return
	if room.dlvl == 2 and not _recalled:
		_recalled = true
		var beacon := ItemGen.make_plain("recall_beacon", GameRng.new(1))
		player.inventory.belt[7] = beacon
		player.use_item(beacon)
		print("    recall beacon used on level 2: portal at %s" % room.portal.tile)
	if room.portal != null and room.portal.destination == "town" and _recalled and not _errands_done:
		player.order_interact(room.portal)
		return
	if player.stats.life < player.stats.max_life() * 0.4:
		for item in player.inventory.belt:
			if item != null and item.base()["use"] in ["heal", "full_heal", "rejuv", "full_rejuv"]:
				player.use_item(item)
				break
	if player.stats.mana < player.stats.max_mana() * 0.2 and player.stats.max_mana() > 20:
		for item in player.inventory.belt:
			if item != null and item.base()["use"] in ["mana", "full_mana"]:
				player.use_item(item)
				break
	if player.state != Actor.State.IDLE and player.target == null:
		return
	# 1. Fight anything awake and close.
	var foe: Monster = null
	for m in room.monsters():
		if m.is_alive() and m.visible and not m.is_talking() and not _unreachable.has(m) and _dist(player.tile, m.tile) <= 8 and (foe == null or _dist(player.tile, m.tile) < _dist(player.tile, foe.tile)):
			foe = m
	if foe != null and not _unreachable.has(foe):
		# Give up on a foe it can't get to (e.g. behind a closed door).
		if foe == _chasing and player.tile == _chase_tile:
			_chase_ticks += 1
			if _chase_ticks > 100 and not Iso.is_adjacent(player.tile, foe.tile):
				_unreachable[foe] = true
		else:
			_chasing = foe
			_chase_tile = player.tile
			_chase_ticks = 0
		var spell: Dictionary = player.stats.selected
		if spell.get("type", "") != "skill" and player.cast_problem(spell) == "" and room.clear_shot(player.tile, foe.tile):
			casts += 1
			player.order_cast(spell, foe.tile)
		else:
			player.order_attack(foe)
		return
	if player.state != Actor.State.IDLE or player.pickup_target != null or player.interact_target != null:
		return
	# 2. Loot and containers within a few steps.
	for node: GroundItem in room.ground_items():
		if node.visible and not node.is_queued_for_deletion() and _dist(player.tile, node.tile) <= 6 and not _no_room.has(node):
			if _dist(player.tile, node.tile) <= 1:
				_no_room[node] = true  # if it fits, it's gone after this pickup anyway
			player.order_pickup(node)
			return
	for t in _tiles_near(player.tile, 5):
		var f := room.fixture_at(t)
		if f is LootContainer and not f.opened and f.visible and not _unreachable.has(f):
			# A crate walled in by other crates can't be reached yet: skip it.
			if not _can_reach_beside(room, player.tile, f.tile):
				_unreachable[f] = true
				continue
			# Give up on a container the bot keeps failing to reach (a monolith in the way, say).
			_tries[f] = _tries.get(f, 0) + 1
			if _tries[f] > 50:
				_unreachable[f] = true
				continue
			opened += 1
			player.order_interact(f)
			return
		if f is Door and not f.open and not f.locked:
			player.order_interact(f)
			return
	# 3. Head for the stairs down (opening doors on the way), or the level's boss
	# or nerve cluster where that's what opens the way.
	var goal: Node2D = _objective(room)
	if goal == null:
		if not _sealed_reached:
			_sealed_reached = true
			print("    nothing left to do on level %d" % room.dlvl)
			_report()
		return
	if goal != room.stairs_down:
		_follow_route(player, room, goal)
		return
	if room.stairs_down.kind == Stairs.Kind.SEALED and _dist(player.tile, room.stairs_down.tile) <= 1:
		if not _sealed_reached:
			_sealed_reached = true
			player.order_interact(room.stairs_down)
			_shot("level%d_sealed" % room.dlvl)
			_report()
		return
	_follow_route(player, room, room.stairs_down)


## What the bot is heading for: the stairs down, except on level 15 while
## Varga keeps them shut (her), and on level 16 (each nerve cluster, then the
## Avatar). Null when there's nothing left.
func _objective(room: Room) -> Node2D:
	if room.dlvl == 15 and room.stairs_down != null and room.stairs_down.kind == Stairs.Kind.SEALED:
		for m in room.monsters():
			if m.monster_id == "varga" and m.is_alive():
				return m
	if room.dlvl == 16:
		for f in room.fixtures():
			if f is NerveCluster and not f.is_torn:
				return f
		for m in room.monsters():
			if m.monster_id == "avatar" and m.is_alive():
				return m
		return null
	return room.stairs_down


var _route_goal: Vector2i


## Walks toward `goal` along a door-aware route, opening any closed door in
## the way (players must open doors themselves, as in D1).
func _follow_route(player: Player, room: Room, goal: Node2D) -> void:
	var goal_tile: Vector2i = goal.tile
	if _route_dlvl != room.dlvl or _route_goal != goal_tile:
		_route_dlvl = room.dlvl
		_route_goal = goal_tile
		_route = room.layout.reachable_from(goal_tile)
	if _dist(player.tile, goal_tile) <= 8:
		if goal is Monster:
			player.order_attack(goal)
		else:
			player.order_interact(goal)
		return
	var here: int = _route.get(player.tile, 99999)
	var spot := player.tile
	for step in 10:
		var best := spot
		for d in Iso.DIRECTIONS:
			var n: Vector2i = spot + d
			if _route.get(n, 99999) < _route.get(best, 99999) and (d.x == 0 or d.y == 0):
				best = n
		if best == spot:
			break
		var f := room.fixture_at(best)
		if f is Door and not f.open and not f.locked:
			player.order_interact(f)
			return
		spot = best
	if spot != player.tile and _route.get(spot, 99999) < here:
		player.order_move(spot)
	elif goal is Monster:
		player.order_attack(goal)
	else:
		player.order_interact(goal)


func _town(player: Player, room: Room) -> void:
	if player.state != Actor.State.IDLE or player.interact_target != null:
		return
	if "--town-only" in OS.get_cmdline_user_args() and not _recalled:
		_recalled = true  # run the store errands right away, then stop
	if "--town-only" in OS.get_cmdline_user_args() and _errands_done:
		return
	if not _recalled:
		player.order_interact(room.stairs_down)  # first visit: straight to the lift
		return
	if _errands_done:
		player.order_interact(room.portal)
		return
	var store: StorePanel = main.store_panel
	for role in ["fabricator", "archive", "medic"]:
		if role in errands:
			continue
		if store.visible and store.npc.role() == role:
			_run_errand(store, role)
			errands.append(role)
			store.close()
			return
		for f in room._fixtures.values():
			if f is Townsperson and f.role() == role:
				player.order_interact(f)
				return
	_errands_done = true
	town_trips += 1
	print("    town errands done: credits %d, worn items %d, unidentified %d, belt %d" % [
		player.inventory.gold(),
		player.inventory.all_items().filter(func(i: Item) -> bool: return Pricing.repair_cost(i) > 0).size(),
		player.inventory.all_items().filter(func(i: Item) -> bool: return i.quality == Item.Quality.MAGIC and not i.identified).size(),
		player.inventory.belt.filter(func(i: Variant) -> bool: return i != null).size()])


## Clicks through a store screen the way a player would.
func _run_errand(store: StorePanel, role: String) -> void:
	var before: int = main.player.inventory.gold()
	_shot("store_%s" % role)
	var click := func(action: String) -> bool:
		for row in store._rows:
			if row.get("action") == action:
				store._act(row)
				return true
		return false
	match role:
		"fabricator":
			click.call("sell")
			var sold := 0
			while click.call("sell_item"):
				sold += 1
			click.call("back")
			click.call("repair")
			var fixed := 0
			while click.call("repair_item"):
				fixed += 1
			print("    Fabricator: sold %d, repaired %d, credits %d -> %d" % [sold, fixed, before, main.player.inventory.gold()])
		"archive":
			click.call("identify")
			var named := 0
			while click.call("identify_item"):
				named += 1
			print("    ARCHIVE: identified %d" % named)
		"medic":
			click.call("buy")
			var bought := 0
			while bought < 6 and main.player.inventory.belt.has(null) and click.call("buy_item"):
				bought += 1
			print("    Medic: bought %d injectors, life %.0f/%.0f" % [bought, main.player.stats.life, main.player.stats.max_life()])


func _can_reach_beside(room: Room, from: Vector2i, target: Vector2i) -> bool:
	for d in Iso.DIRECTIONS:
		var t: Vector2i = target + d
		if t == from or (room.is_passable(t) and room.find_step(from, t, false) != from):
			return true
	return false


func _tiles_near(center: Vector2i, radius: int) -> Array[Vector2i]:
	var list: Array[Vector2i] = []
	for y in range(center.y - radius, center.y + radius + 1):
		for x in range(center.x - radius, center.x + radius + 1):
			list.append(Vector2i(x, y))
	return list


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and main != null:
		_report()


func _report_level(room: Room) -> void:
	var counts := {}
	for m in room.monsters():
		counts[m.monster_id] = counts.get(m.monster_id, 0) + 1
	var boxes := {}
	for t in room._fixtures:
		var f: Fixture = room._fixtures[t]
		if f is LootContainer:
			boxes[f.kind] = boxes.get(f.kind, 0) + 1
	print("== level %d: %d floor tiles, %d rooms, monsters %s, containers %s" % [
		room.dlvl, room.layout.floor_tiles().size(), room.layout.rooms.size(), counts, boxes])


func _report() -> void:
	var p: Player = main.player
	print("tick %d: %s, dlvl %d (deepest %d), casts %d, town trips %d, kills %d, opened %d, rescues %d, life %.0f/%.0f (lowest %.0f), clvl %d, xp %d, credits %d, items %d, alive %s, sealed door %s" % [
		tick, p.stats.class_id, main.room.dlvl, deepest, casts, town_trips, kills, opened, rescues, p.stats.life, p.stats.max_life(), lowest_life,
		p.stats.clvl, p.stats.xp, p.inventory.gold(), p.inventory.grid.size(), p.is_alive(), _sealed_reached])
	var q: Array = main.quests.entries().map(func(e: Dictionary) -> String: return "%s%s" % [e["name"], " (done)" if e["done"] else ""])
	var avail: Array = ["quartermaster", "foreman", "feed_line", "canteen_sign", "weak_one"].filter(func(id: String) -> bool: return main.quests.is_available(id))
	print("    quests in this game: %s; started: %s" % [", ".join(avail), ", ".join(q)])


func _shot(file_name: String) -> void:
	if DisplayServer.get_name() == "headless":
		return
	get_viewport().get_texture().get_image().save_png("user://autoplay/%s.png" % file_name)


func _dist(a: Vector2i, b: Vector2i) -> int:
	var d := (a - b).abs()
	return maxi(d.x, d.y)
