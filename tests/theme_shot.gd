extends Node
## Themed rooms on screen (art research A1/A2): one shot of each theme kind,
## searching level seeds until every kind has turned up, plus a plated
## Workings room. Saves user://theme_shot_<kind>.png. Not headless.
##   <godot> --path . res://tests/theme_shot.tscn [-- <dlvl>...]  (only those levels)

var main: Node
var _ticks := 0
var _wait := -1
var _shot := ""
var _seed := 2000
var _dlvls := [1, 3, 5, 6, 9, 10, 13, 14, 2, 7, 11, 15]
var _i := 0
var _todo := {}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	SaveGame.path = "user://saves/theme_shot.json"
	SaveGame.delete()
	var args := OS.get_cmdline_user_args()
	if not args.is_empty():
		_dlvls = Array(args).map(func(a: String) -> int: return int(a))
	for k in GameData.table("levels")["themes"]["kinds"]:
		_todo[k] = true
	_todo["plated"] = true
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
			get_tree().paused = true
			await RenderingServer.frame_post_draw
			await RenderingServer.frame_post_draw
			var path := "user://theme_shot_%s.png" % _shot
			get_viewport().get_texture().get_image().save_png(path)
			print("saved ", path, " (dlvl %d)" % main.room.dlvl)
			get_tree().paused = false
		return
	if _todo.is_empty() or _seed > 2040:
		print("not found: ", _todo.keys())
		remove_child(main)
		main.free()
		SaveGame.delete()
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.shared_path()))
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.codex_path()))
		get_tree().quit()
		return
	var dlvl: int = _dlvls[_i]
	_i += 1
	if _i >= _dlvls.size():
		_i = 0
		_seed += 1
	if main.levels.has(dlvl) and main.levels[dlvl] != main.room:
		main.levels.erase(dlvl)
	main.game_rng = GameRng.new(_seed)
	main.go_to_level(dlvl, "up_stairs")
	var room: Room = main.room
	_shot = ""
	var target := Rect2i()
	var center := Vector2i.ZERO
	for t: Dictionary in room.themed_rooms:
		if _todo.has(t["kind"]):
			_shot = t["kind"]
			target = t["room"]
			center = t["center"]
			break
	if _shot == "":
		if _todo.has("plated") and room.art.has("room_floor"):
			var plate := {}
			var rf := str(room.art["room_floor"])
			var rdir: String = str(room.art["dir"]) + ("/" + rf.get_base_dir() if rf.contains("/") else "")
			for f: String in Art.json(str(room.art["dir"]) + "/" + rf)["files"]:
				plate[Art.tex(rdir + "/" + f)] = true
			for r: Rect2i in room.layout.rooms:
				var c := r.get_center()
				if r.size.x >= 6 and r.size.y >= 6 and _plated(room, r, plate):
					_shot = "plated"
					target = r
					center = c
					break
	if _shot == "":
		return
	_todo.erase(_shot)
	var p: Player = main.player
	p.stats.life = 99999.0
	for m in room.monsters():
		if not target.grow(1).has_point(m.tile):
			m.queue_free()
	var stand := center
	for off in [Vector2i(3, 3), Vector2i(2, 3), Vector2i(3, 2), Vector2i(2, 2), Vector2i(1, 2), Vector2i(2, 1), Vector2i(1, 1), Vector2i(0, 2), Vector2i(2, 0)]:
		if room.is_passable(center + off) and room.occupant(center + off) == null:
			stand = center + off
			break
	p.teleport(stand)
	room.relight()
	_wait = 30


func _plated(room: Room, r: Rect2i, plate: Dictionary) -> bool:
	var plates := 0
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			if plate.has(room._floor_tex.get(Vector2i(x, y))):
				plates += 1
	return plates > 12
