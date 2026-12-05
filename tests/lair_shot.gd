extends Node
## Named monsters' lairs on screen: for each dungeon level given, the first
## seed from 1000 whose level has a lair, the hero standing near the unique.
## Saves user://lair_shot_<dlvl>_<unique>.png. Not headless.
##   <godot> --path . res://tests/lair_shot.tscn -- 2 3 6 ...

var main: Node
var _ticks := 0
var _dlvls: Array[int] = []
var _seed := 1000
var _wait := -1


func _ready() -> void:
	SaveGame.path = "user://saves/lair_shot.json"
	SaveGame.delete()
	for a in OS.get_cmdline_user_args():
		_dlvls.append(int(a))
	if _dlvls.is_empty():
		_dlvls = [2, 3, 6, 8, 9, 12, 14]
	main = load("res://world/main.tscn").instantiate()
	main.auto_class = "marine"
	main.forced_seed = 1000
	add_child(main)


func _physics_process(_delta: float) -> void:
	_ticks += 1
	if _ticks < 5:
		return
	if _wait > 0:
		_wait -= 1
		if _wait == 0:
			var room: Room = main.room
			var id: String = room._lair_spots.keys()[0]
			get_viewport().get_texture().get_image().save_png("user://lair_shot_%d_%s.png" % [room.dlvl, id])
			print("saved user://lair_shot_%d_%s.png (seed %d)" % [room.dlvl, id, _seed])
			_dlvls.pop_front()
			_seed = 1000
		return
	if _dlvls.is_empty():
		remove_child(main)
		main.free()
		SaveGame.delete()
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.shared_path()))
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.codex_path()))
		get_tree().quit()
		return
	var dlvl: int = _dlvls[0]
	main.game_rng = GameRng.new(_seed)
	main.go_to_level(dlvl, "up_stairs")
	var room: Room = main.room
	if room._lair_spots.is_empty():
		_seed += 1
		if _seed > 1040:
			print("no lair found on level %d" % dlvl)
			_dlvls.pop_front()
			_seed = 1000
		return
	var id: String = room._lair_spots.keys()[0]
	var center: Vector2i = room._lair_spots[id]
	var p: Player = main.player
	p.stats.life = 99999.0
	for m in room.monsters():
		if not m.is_unique() and maxi(absi(m.tile.x - center.x), absi(m.tile.y - center.y)) < 12:
			m.queue_free()
	for d in [Vector2i(3, 3), Vector2i(4, 3), Vector2i(3, 4), Vector2i(2, 3), Vector2i(3, 2), Vector2i(4, 4), Vector2i(2, 2)]:
		if room.is_passable(center + d) and room.occupant(center + d) == null:
			p.teleport(center + d)
			break
	room.relight()
	_wait = 12
