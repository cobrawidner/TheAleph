extends Node
## The fade on a level change: takes the stairs down from level 1 and reports
## the screen's brightness every 50 ms through it, then that the game is
## running again on level 2. Saves user://fade_<ms>.png. Not headless.
##   <godot> --path . res://tests/fade_shot.tscn

var main: Node
var _ticks := 0
var _t0 := -1
var _next := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	SaveGame.path = "user://saves/fade_shot.json"
	SaveGame.delete()
	main = load("res://world/main.tscn").instantiate()
	main.auto_class = "marine"
	main.forced_seed = 1000
	add_child(main)


func _process(_delta: float) -> void:
	_ticks += 1
	if _ticks == 10:
		main.game_rng = GameRng.new(1000)
		main.go_to_level(1, "up_stairs")
	if _ticks == 40:
		_t0 = Time.get_ticks_msec()
		main._on_used_exit(main.room.stairs_down)
	if _t0 < 0:
		return
	var ms := Time.get_ticks_msec() - _t0
	if ms >= _next:
		var img := get_viewport().get_texture().get_image()
		var sum := 0.0
		for y in range(0, img.get_height(), 16):
			for x in range(0, img.get_width(), 16):
				sum += img.get_pixel(x, y).get_luminance()
		print("%4d ms  brightness %.3f  paused %s  level %d" % [ms, sum / ((img.get_height() / 16) * (img.get_width() / 16)), get_tree().paused, main.room.dlvl])
		if _next in [100, 250, 400]:
			img.save_png("user://fade_%d.png" % _next)
		_next += 50
	if ms > 1400:
		remove_child(main)
		main.free()
		SaveGame.delete()
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.shared_path()))
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.codex_path()))
		get_tree().quit()
