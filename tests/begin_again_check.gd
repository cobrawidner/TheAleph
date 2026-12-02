extends SceneTree
## Checks beginning again on a harder difficulty end to end (GDD): the
## character, gear and unlock carry over; quests, levels and the seed reset;
## the save remembers the difficulty. Uses its own save.
##   <godot> --headless --path . -s res://tests/begin_again_check.gd

var _main: Node
var _frames := 0
var _seed := 0
var _failures: Array[String] = []


func _initialize() -> void:
	SaveGame.path = "user://saves/begin_again_check.json"
	SaveGame.delete()
	_main = load("res://world/main.tscn").instantiate()
	_main.auto_class = "scout"
	root.add_child(_main)
	current_scene = _main


func _check(ok: bool, what: String) -> void:
	print(("ok    " if ok else "FAIL  ") + what)
	if not ok:
		_failures.append(what)


func _process(_delta: float) -> bool:
	_frames += 1
	if _frames == 5:
		var p: Player = _main.player
		p.stats.clvl = 31
		p.stats.difficulty_unlocked = 1
		_main.director.set_flag("avatar_dead")
		_main.deepest = 16
		_seed = _main.game_seed
		_main.begin_again("stirring")
	if _frames == 20:
		var m: Node = current_scene
		_check(GameData.difficulty == "stirring", "the new game is on Stirring")
		_check(m.player.stats.clvl == 31 and m.player.stats.difficulty_unlocked == 1, "the character carries over")
		_check(not m.director.flag("avatar_dead"), "story flags reset")
		_check(m.deepest == 0 and m.room.is_town and m.levels.size() == 1, "back in town with no levels")
		_check(m.game_seed != _seed, "a new seed")
		_check(m.room.is_passable(m.player.tile), "standing somewhere sensible")
		m.save_game()
		_check(str(SaveGame.read().get("difficulty", "")) == "stirring", "the save remembers it")
		SaveGame.delete()
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.codex_path()))
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.shared_path()))
		GameData.difficulty = "descent"
		print("PASSED" if _failures.is_empty() else "FAILED: %s" % [_failures])
		quit(0 if _failures.is_empty() else 1)
	return false
