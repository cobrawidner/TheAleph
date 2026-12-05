extends Node
## Level lamps on screen: for each dungeon level given, the hero a few tiles
## from a lit lamp (with a dead one in view if there is one near).
## Saves user://lamp_shot_<dlvl>.png. Not headless.
##   <godot> --path . res://tests/lamp_shot.tscn -- 1 5 9 13 [off]
## "off" keeps the lamps from lighting anything but their own tile, for a before / after.

var main: Node
var _ticks := 0
var _dlvls: Array[int] = []
var _wait := -1
var _tag := ""


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	SaveGame.path = "user://saves/lamp_shot.json"
	SaveGame.delete()
	for a in OS.get_cmdline_user_args():
		if a == "off":  # for a before / after: lamps light only their own tile
			_tag = "off_"
			GameData.table("levels")["level_lamps"]["radius"] = 0
		else:
			_dlvls.append(int(a))
	if _dlvls.is_empty():
		_dlvls = [1, 5, 9, 13]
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
			var path := "user://lamp_shot_%s%d.png" % [_tag, main.room.dlvl]
			get_viewport().get_texture().get_image().save_png(path)
			print("saved ", path)
			get_tree().paused = false
			_dlvls.pop_front()
		return
	if _dlvls.is_empty():
		remove_child(main)
		main.free()
		SaveGame.delete()
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.shared_path()))
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.codex_path()))
		get_tree().quit()
		return
	main.game_rng = GameRng.new(1000)
	main.go_to_level(_dlvls[0], "up_stairs")
	var room: Room = main.room
	var p: Player = main.player
	p.stats.life = 99999.0
	var lit: Array[Vector2i] = []
	var dead: Array[Vector2i] = []
	for t: Vector2i in room._fixtures:
		var f: Fixture = room._fixtures[t]
		if f is Decor and f.kind == "level_lamp":
			(lit if f.lit else dead).append(t)
	print("level %d: %d lit, %d dead lamps" % [room.dlvl, lit.size(), dead.size()])
	if lit.is_empty():
		_dlvls.pop_front()
		return
	# The lit lamp with a dead one nearest it.
	var best := lit[0]
	var best_d := 999
	for l in lit:
		for d in dead:
			var dist := maxi(absi(l.x - d.x), absi(l.y - d.y))
			if dist < best_d:
				best_d = dist
				best = l
	for m in room.monsters():
		if maxi(absi(m.tile.x - best.x), absi(m.tile.y - best.y)) < 14:
			m.queue_free()
	# A few tiles in front of the lamp, so it stands near the top of the frame.
	var stand := best + Vector2i(2, 2)
	for off in [Vector2i(6, 6), Vector2i(7, 5), Vector2i(5, 7), Vector2i(5, 5), Vector2i(6, 4), Vector2i(4, 6), Vector2i(4, 4)]:
		if room.is_passable(best + off) and room.occupant(best + off) == null:
			stand = best + off
			break
	p.teleport(stand)
	room.relight()
	_wait = 30
