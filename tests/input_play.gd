extends Node
## Plays with real mouse events, the way a person does: moves the cursor onto
## the nearest monster (or a floor tile) and clicks. Catches bugs that only
## show through the input path, which autoplay.gd skips by calling orders directly.
## Usage: godot --headless --path . --fixed-fps 20 --quit-after 6000 res://tests/input_play.tscn
## Add "-- --hold" for hold-to-attack, "-- --ui" for panel clicks (inventory
## and the character sheet's + button), "-- --cast" to play a Psion that
## right-clicks its readied pattern at monsters.

var main: Node
var tick := 0
var clicks := 0
var _last_tile := Vector2i.ZERO
var _still := 0
var _last_clvl := 1
var _since_level_up := -1
var _moved_after_level_up := false


func _ready() -> void:
	SaveGame.path = "user://saves/input_play.json"
	SaveGame.delete()
	main = load("res://world/main.tscn").instantiate()
	main.auto_class = "psion" if "--cast" in OS.get_cmdline_user_args() else "marine"
	add_child(main)


func _physics_process(_delta: float) -> void:
	tick += 1
	var player: Player = main.player
	var room: Room = main.room
	if not player.is_alive():
		if tick % 200 == 0:
			print("tick %d: dead" % tick)
		return
	if tick == 1:
		player.stats.xp = 1990  # one kill from level 2
	player.stats.life = maxf(player.stats.life, player.stats.max_life() * 0.5)  # keep it alive; this tests input
	if player.stats.clvl != _last_clvl:
		_last_clvl = player.stats.clvl
		_since_level_up = 0
		_moved_after_level_up = false
		print("tick %d: LEVEL UP to %d at %s (state %s)" % [tick, player.stats.clvl, player.tile, player.state])
	if _since_level_up >= 0:
		_since_level_up += 1
		if player.tile != _last_tile:
			_moved_after_level_up = true
		if _since_level_up == 300:
			print("    300 ticks after level-up: moved %s, state %s, held %s, target %s, store %s, inv %s" % [
				_moved_after_level_up, player.state, main._held, player.target, main.store_panel.visible, main.inventory_panel.visible])
	if tick % 500 == 0:
		print("tick %d: %s dlvl %d psi %.0f staff %s tile %s clvl %d xp %d clicks %d still %d state %s held %s mouse %s" % [
			tick, player.stats.class_id, room.dlvl, player.stats.mana, player.weapon().charges if player.weapon() else -1, player.tile, player.stats.clvl, player.stats.xp, clicks, _still, player.state,
			main._held, Iso.to_tile(main._mouse_world())])
	if player.tile == _last_tile:
		_still += 1
	else:
		_still = 0
	_last_tile = player.tile
	if "--ui" in OS.get_cmdline_user_args():
		_ui_check(player)
		return
	if room.is_town:
		_click_world(Iso.to_world(room.stairs_down.tile))
		return
	if tick % 10 != 0:
		return
	# After the level-up, click floor a few tiles away and see if he walks there.
	if _since_level_up > 0 and _since_level_up < 300:
		for d in [Vector2i(3, 0), Vector2i(0, 3), Vector2i(-3, 0), Vector2i(0, -3)]:
			var spot: Vector2i = player.tile + d
			if room.is_passable(spot) and room.occupant(spot) == null:
				_click_world(Iso.to_world(spot))
				return
	var target := Vector2.ZERO
	var nearest: Monster = null
	for m in room.monsters():
		if m.is_alive() and m.visible and (nearest == null or (m.tile - player.tile).length() < (nearest.tile - player.tile).length()):
			nearest = m
	if nearest != null and "--cast" in OS.get_cmdline_user_args():
		if player.stats.mana < 6.0:
			for item in player.inventory.belt:
				if item != null and item.base()["use"] == "mana":
					player.use_item(item)
					break
		_right_click_world(nearest.position + Vector2(0, -20))
		return
	if nearest != null and "--hold" in OS.get_cmdline_user_args():
		_hold_world(nearest.position + Vector2(0, -20))
		return
	if nearest != null:
		target = nearest.position + Vector2(0, -20)
	else:
		# Next closed door on the way to the stairs, like a person would click.
		var route: Dictionary = room.layout.reachable_from(room.stairs_down.tile)
		var here: int = route.get(player.tile, 99999)
		var door: Door = null
		for f in room._fixtures.values():
			if f is Door and not f.open and f.visible and route.get(f.tile, 99999) < here 					and (door == null or (f.tile - player.tile).length() < (door.tile - player.tile).length()):
				door = f
		target = Iso.to_world(door.tile) + Vector2(0, -20) if door != null else Iso.to_world(room.stairs_down.tile)
	_click_world(target)


var _holding := false


## Hold-to-attack: moves the cursor and keeps the button down (with --hold).
func _hold_world(world: Vector2) -> void:
	var screen: Vector2 = main.world_to_screen(world)
	var motion := InputEventMouseMotion.new()
	motion.position = screen
	motion.global_position = screen
	motion.button_mask = MOUSE_BUTTON_MASK_LEFT
	get_viewport().push_input(motion, true)
	if not _holding:
		_holding = true
		var click := InputEventMouseButton.new()
		click.button_index = MOUSE_BUTTON_LEFT
		click.pressed = true
		click.position = screen
		click.global_position = screen
		get_viewport().push_input(click, true)


func _release() -> void:
	if _holding:
		_holding = false
		var click := InputEventMouseButton.new()
		click.button_index = MOUSE_BUTTON_LEFT
		click.pressed = false
		get_viewport().push_input(click, true)


## Sends motion, press and release at a world position, like a mouse click.
func _click_world(world: Vector2) -> void:
	_release()
	var screen: Vector2 = main.world_to_screen(world)
	var motion := InputEventMouseMotion.new()
	motion.position = screen
	motion.global_position = screen
	get_viewport().push_input(motion, true)
	for pressed in [true, false]:
		var click := InputEventMouseButton.new()
		click.button_index = MOUSE_BUTTON_LEFT
		click.pressed = pressed
		click.position = screen
		click.global_position = screen
		get_viewport().push_input(click, true)
	clicks += 1


## Right-click at a world position (casts the readied pattern).
func _right_click_world(world: Vector2) -> void:
	_release()
	var screen: Vector2 = main.world_to_screen(world)
	var motion := InputEventMouseMotion.new()
	motion.position = screen
	motion.global_position = screen
	get_viewport().push_input(motion, true)
	for pressed in [true, false]:
		var click := InputEventMouseButton.new()
		click.button_index = MOUSE_BUTTON_RIGHT
		click.pressed = pressed
		click.position = screen
		click.global_position = screen
		get_viewport().push_input(click, true)
	clicks += 1


var _ui_start_tile := Vector2i.ZERO


## Opens the inventory and clicks the wrench in its grid: the panel must take
## the click (wrench on the cursor) and the world must not (player stays put).
func _ui_check(player: Player) -> void:
	if tick == 20:
		_ui_start_tile = player.tile
		main.toggle_inventory()
	elif tick == 30:
		var cell: Vector2 = InventoryPanel.GRID_ORIGIN + Vector2(14, 14) + main.inventory_panel.position
		_click_screen(cell)
	elif tick == 60:
		var held: Item = main.ui.cursor_item
		print("UI check: cursor holds %s, player moved %s (goal %s, tile %s)" % [
			held.base_id if held != null else "nothing", player.tile != _ui_start_tile, player.goal, player.tile])
		main.ui.stow_cursor()
		main.toggle_inventory()
		player.stats.unspent_points = 5
		main.toggle_character()
	elif tick == 70:
		var panel: CharacterPanel = main.character_panel
		_click_screen(panel.position + panel.plus_rect(0).get_center())
	elif tick == 80:
		print("UI check: + raised strength to %d (from 30), points left %d, player moved %s" % [
			player.stats.base_str, player.stats.unspent_points, player.tile != _ui_start_tile])
		get_tree().quit()


func _click_screen(screen: Vector2) -> void:
	var motion := InputEventMouseMotion.new()
	motion.position = screen
	motion.global_position = screen
	get_viewport().push_input(motion, true)
	for pressed in [true, false]:
		var click := InputEventMouseButton.new()
		click.button_index = MOUSE_BUTTON_LEFT
		click.pressed = pressed
		click.position = screen
		click.global_position = screen
		get_viewport().push_input(click, true)
