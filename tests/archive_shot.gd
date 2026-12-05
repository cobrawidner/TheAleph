extends Node
## An archive room (D1's library) on screen: its shelf between two lamps, the
## reading consoles, then the same after reading one. Saves
## user://archive_shot_*.png. Not headless.
##   <godot> --path . res://tests/archive_shot.tscn [-- seed dlvl]

var main: Node
var _ticks := 0
var _shelf: LootContainer
var _dlvl := 1


func _ready() -> void:
	SaveGame.path = "user://saves/archive_shot.json"
	SaveGame.delete()
	main = load("res://world/main.tscn").instantiate()
	main.auto_class = "marine"
	var args := OS.get_cmdline_user_args()
	main.forced_seed = int(args[0]) if args.size() > 0 else 1000
	_dlvl = int(args[1]) if args.size() > 1 else 1
	add_child(main)


func _shot(name: String) -> void:
	get_viewport().get_texture().get_image().save_png("user://archive_shot_%s.png" % name)
	print("saved user://archive_shot_%s.png" % name)


func _physics_process(_delta: float) -> void:
	_ticks += 1
	if _ticks == 5:
		main.go_to_level(_dlvl, "up_stairs")
	if _ticks == 10:
		var room: Room = main.room
		for f in room.fixtures():
			if f is LootContainer and f.kind == "archive_shelf":
				_shelf = f
		if _shelf == null:
			print("no archive on this level")
			get_tree().quit()
			return
		var p: Player = main.player
		for m in room.monsters():
			if maxi(absi(m.tile.x - _shelf.tile.x), absi(m.tile.y - _shelf.tile.y)) < 14:
				m.queue_free()
		for d in [Vector2i(2, 2), Vector2i(3, 2), Vector2i(2, 3), Vector2i(1, 2), Vector2i(2, 1), Vector2i(3, 3)]:
			if room.is_passable(_shelf.tile + d) and room.occupant(_shelf.tile + d) == null:
				p.teleport(_shelf.tile + d)
				break
		room.relight()
	if _ticks == 30:
		_shot("room")
		var room: Room = main.room
		for f in room.fixtures():
			if f is LootContainer and f.kind == "reading_console" and not f.opened:
				f.interact(main.player)
		_shelf.interact(main.player)
	if _ticks == 50:
		_shot("read")
		remove_child(main)
		main.free()
		SaveGame.delete()
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.shared_path()))
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.codex_path()))
		get_tree().quit()
