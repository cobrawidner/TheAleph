extends Node
## Renders the front end's screens to user://menu_<screen>.png with a few
## made-up heroes in their own save root (never the real saves). Not headless.
##   <godot> --path . res://tests/menu_shot.tscn

const SHOTS := ["title", "main", "select_hero", "choose_class", "enter_name", "load_or_new", "difficulty", "credits", "game_menu", "options"]

var front: Node
var _ticks := 0
var _i := 0
var _real_root := ""


func _ready() -> void:
	_real_root = SaveGame.root
	SaveGame.root = "user://menu_shot/"
	for spec in [["Vasquez", "marine", 23, 1], ["Ripley", "scout", 9, 0], ["Bishop", "psion", 31, 2]]:
		var stats := CharacterStats.new(spec[1])
		stats.hero_name = spec[0]
		stats.clvl = spec[2]
		stats.difficulty_unlocked = spec[3]
		SaveGame.path = SaveGame.new_hero_path(spec[0])
		SaveGame.write({ "stats": SaveGame.stats_to_dict(stats), "inventory": {} })
	front = load("res://ui/menu/front_end.tscn").instantiate()
	add_child(front)


func _process(_delta: float) -> void:
	_ticks += 1
	if _ticks % 12 != 0:
		return
	if _i > 0:
		get_viewport().get_texture().get_image().save_png("user://menu_%s.png" % SHOTS[_i - 1])
	if _i >= SHOTS.size():
		for f in DirAccess.get_files_at(SaveGame.heroes_dir()):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.heroes_dir() + f))
		SaveGame.root = _real_root
		print("saved user://menu_*.png")
		get_tree().quit()
		return
	var m: MenuScreen = front.screen
	var shot: String = SHOTS[_i]
	match shot:
		"game_menu", "options":
			# Over a darkened town, as in the game: the title backdrop stands in.
			m.go("title")
			var gm: GameMenu = m.get_parent().get_node_or_null("GameMenuShot")
			if gm == null:
				gm = GameMenu.new()
				gm.name = "GameMenuShot"
				m.get_parent().add_child(gm)
			gm.open(false)
			if shot == "options":
				gm.page = "options"
		_:
			m.hero = SaveGame.list_heroes()[0]
			m.go(shot)
			if shot == "select_hero":
				m.selected = 1
			if shot == "enter_name":
				m.typed = "Hicks"
			if shot == "difficulty":
				m.selected = 1
	_i += 1
