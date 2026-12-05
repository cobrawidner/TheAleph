extends Node
## The hero's light, for comparing settings: stands at the arrival stairs of
## each level given and saves user://light_shot_<tag>_<dlvl>.png. Not headless.
##   <godot> --path . res://tests/light_shot.tscn -- <tag> falloff=1.6 radius=8 1 5 9 13

var main: Node
var _ticks := 0
var _dlvls: Array[int] = []
var _wait := -1
var _tag := "now"


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	SaveGame.path = "user://saves/light_shot.json"
	SaveGame.delete()
	var args := OS.get_cmdline_user_args()
	for a in args:
		if a.begins_with("falloff="):
			GameData.combat()["player_light_falloff"] = float(a.split("=")[1])
		elif a.begins_with("radius="):
			GameData.combat()["player_light_radius"] = int(a.split("=")[1])
		elif a.is_valid_int():
			_dlvls.append(int(a))
		else:
			_tag = a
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
			var path := "user://light_shot_%s_%d.png" % [_tag, main.room.dlvl]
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
	main.player.stats.life = 99999.0
	main.room.set_light_radius(main.player.stats.light_radius())
	main.room.relight()
	_wait = 30
