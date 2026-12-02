extends SceneTree
## Walks the real front end into the game and back (its own save root, never
## the real saves): new hero -> game -> Esc menu New Game -> main menu ->
## Select Hero -> Load Game.
##   <godot> --headless --path . -s res://tests/front_end_check.gd

var _frames := 0
var _failures: Array[String] = []
var _real_root := ""


func _initialize() -> void:
	_real_root = SaveGame.root
	SaveGame.root = "user://front_end_check/"
	_wipe()
	var fe: Node = load("res://ui/menu/front_end.tscn").instantiate()
	root.add_child(fe)
	current_scene = fe


func _wipe() -> void:
	for dir in [SaveGame.heroes_dir(), SaveGame.root]:
		if DirAccess.dir_exists_absolute(dir):
			for f in DirAccess.get_files_at(dir):
				DirAccess.remove_absolute(ProjectSettings.globalize_path(dir + f))


func _check(ok: bool, what: String) -> void:
	print(("ok    " if ok else "FAIL  ") + what)
	if not ok:
		_failures.append(what)


func _process(_delta: float) -> bool:
	_frames += 1
	var s: Node = current_scene
	match _frames:
		5:
			var m: MenuScreen = s.screen
			_check(m.state == "title", "opens on the title")
			m._back()
			m._pick()
			_check(m.state == "choose_class", "Single Player with no heroes: Choose Class")
			m.selected = 2
			m._pick()
			m.typed = "Testy"
			m._pick()
		20:
			_check(s.has_method("save_game") and s.player != null, "the game opened")
			_check(s.player.stats.hero_name == "Testy" and s.player.stats.class_id == "psion", "as the new hero")
			_check(SaveGame.list_heroes().size() == 1, "whose file exists at once (D1)")
			s.open_game_menu()
			_check(paused and s.game_menu.visible, "Esc menu pauses the game")
			s._on_game_menu("new_game")
		35:
			_check(not paused, "unpaused")
			var m: MenuScreen = s.screen
			_check(m.state == "main", "New Game goes back to the main menu")
			m._pick()
			_check(m.state == "select_hero" and m.lines() == ["Testy", "New Hero"], "Select Hero lists the hero")
			m._pick()
			m._pick()
		50:
			_check(s.has_method("save_game") and s.player.stats.hero_name == "Testy", "Load Game brings the hero back")
			_wipe()
			SaveGame.root = _real_root
			print("PASSED" if _failures.is_empty() else "FAILED: %s" % [_failures])
			quit(0 if _failures.is_empty() else 1)
	return false
