extends Node
## A Scout on level 3 beside a trapped door or chest, pointing at it ("Trapped"
## in red), with a unique glowing nearby; then the trap sprung; then the old,
## brighter lamp for comparison. Saves user://trap_shot_*.png. Not headless.
##   <godot> --path . res://tests/trap_shot.tscn

var main: Node
var _ticks := 0
var _trigger: Fixture


func _ready() -> void:
	SaveGame.path = "user://saves/trap_shot.json"
	SaveGame.delete()
	main = load("res://world/main.tscn").instantiate()
	main.auto_class = "scout"
	add_child(main)


func _shot(name: String) -> void:
	get_viewport().get_texture().get_image().save_png("user://trap_shot_%s.png" % name)
	print("saved user://trap_shot_%s.png" % name)


func _physics_process(_delta: float) -> void:
	_ticks += 1
	var p: Player = main.player
	if _ticks == 5:
		main.go_to_level(3, "up_stairs")
	if _ticks == 10:
		p.invulnerable_ticks = 100000
		var room: Room = main.room
		for m in room.monsters():
			m.active = false
		for f in room.fixtures():
			# A short wire, so the launcher is on screen too.
			if f is WallTrap and (_trigger == null or (f.trigger - f.tile).length() < (_trigger.tile - room.wall_trap_for(_trigger).tile).length()):
				_trigger = room.fixture_at(f.trigger)
		# Stand two tiles from the trigger on the open side, away from the launcher.
		var trap := room.wall_trap_for(_trigger)
		var away: Vector2i = trap.facing
		var spot := _trigger.tile + away * 2 + Vector2i(away.y, away.x)
		if not room.is_passable(spot) or room.occupant(spot) != null:
			spot = _trigger.tile + away
		p.teleport(spot)
		# A unique a few tiles off, in sight.
		for t: Vector2i in room.layout.floor_tiles():
			var dd := maxi(absi(t.x - p.tile.x), absi(t.y - p.tile.y))
			if dd < 4 or dd > 6:
				continue
			if room.is_passable(t) and room.occupant(t) == null and room._has_line_of_sight(p.tile, t) and Iso.DIRECTIONS.all(func(d: Vector2i) -> bool: return room.is_passable(t + d)):
				var boss := Monster.new()
				boss.setup("snipjaw", GameRng.new(2))
				room.add_monster(boss, t)
				boss.active = false
				break
	if _ticks >= 14 and _ticks < 22:
		main._mouse_screen = main.world_to_screen(_trigger.position) + Vector2(0, -6)
	if _ticks == 20:
		var room: Room = main.room
		var trap := room.wall_trap_for(_trigger)
		print("trigger ", _trigger.tile, " launcher ", trap.tile, " visible ", trap.visible, " player ", p.tile, " hovered ", main.hud.hovered_fixture, " name ", _trigger.display_name())
		for m in room.monsters():
			if m.is_unique():
				print("unique at ", m.tile, " shade ", room.shade_at(m.tile), " visible ", m.visible)
		_shot("sense")
	if _ticks == 22:
		_trigger.interact(p)
	if _ticks == 25:
		_shot("sprung")
	if _ticks == 30:
		main.room._art_gain = 1.35
		main.room.relight()
	if _ticks == 33:
		_shot("old_light")
		SaveGame.delete()
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.shared_path()))
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.codex_path()))
		get_tree().quit()
