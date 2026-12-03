extends Node
## The story's theme on screen: the bunkhouse visit (a Scout named Ilse, after
## the Flesh, using the bunk locker), a codex note in her own hand, and the
## ending. Saves user://story_shot_*.png. Not headless.
##   <godot> --path . res://tests/story_shot.tscn

var main: Node
var _ticks := 0
var _ending: Ending


func _ready() -> void:
	SaveGame.path = "user://saves/story_shot.json"
	SaveGame.delete()
	main = load("res://world/main.tscn").instantiate()
	main.auto_class = "scout"
	add_child(main)


func _shot(name: String) -> void:
	get_viewport().get_texture().get_image().save_png("user://story_shot_%s.png" % name)
	print("saved user://story_shot_%s.png" % name)


func _physics_process(_delta: float) -> void:
	_ticks += 1
	var p: Player = main.player
	if _ticks == 5:
		p.stats.hero_name = "Ilse"
		Story.set_hero(p.stats)
		main.director.set_flag("t4_entered")
		var room: Room = main.room
		for f in room.fixtures():
			if f is Locker:
				for d in [Vector2i(1, 1), Vector2i(1, 0), Vector2i(0, 1), Vector2i(2, 1)]:
					if room.is_passable(f.tile + d) and room.occupant(f.tile + d) == null:
						p.teleport(f.tile + d)
						break
		room.relight()
	if _ticks == 8:
		main._open_stash()
	if _ticks == 20:
		_shot("visit")
	if _ticks == 60:
		main.director.on_arrived(main.room) # nothing in town; then record the notes by hand
		Codex.active.note("logs", "rec_eye")
		Codex.active.note("logs", "halcyon_roster")
		main.codex_panel.open("logs")
		for i in main.codex_panel._rows.size():
			if main.codex_panel._rows[i].get("id", "") == "rec_eye":
				main.codex_panel.select(i)
	if _ticks == 64:
		_shot("codex")
		main.codex_panel.visible = false
		_ending = Ending.new()
		main.add_child(_ending)
		_ending._ticks = Ending.LINE_TICKS * 6
	if _ticks == 120:
		_shot("ending")
		# main writes the codex as it leaves the tree: free it first.
		remove_child(main)
		main.free()
		SaveGame.delete()
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.shared_path()))
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.codex_path()))
		get_tree().quit()
