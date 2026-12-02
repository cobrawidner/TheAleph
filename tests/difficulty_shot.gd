extends Node
## Opens the "Go back down?" choice in a running game (its own save) and saves
## user://difficulty_shot.png. Not headless.
##   <godot> --path . res://tests/difficulty_shot.tscn

var main: Node
var _ticks := 0


func _ready() -> void:
	SaveGame.path = "user://saves/difficulty_shot.json"
	SaveGame.delete()
	main = load("res://world/main.tscn").instantiate()
	main.auto_class = "psion"
	add_child(main)


func _physics_process(_delta: float) -> void:
	_ticks += 1
	if _ticks == 10:
		main.difficulty_select.open(2, "Ride down (this game)")
	if _ticks == 25:
		get_viewport().get_texture().get_image().save_png("user://difficulty_shot.png")
		print("saved user://difficulty_shot.png")
		SaveGame.delete()
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.shared_path()))
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.codex_path()))
		get_tree().quit()
