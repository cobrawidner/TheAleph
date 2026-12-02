extends Node
## Renders the main menu and Select Hero in a few accent colours, to compare
## (user://accent_<name>_<screen>.png). Its own save root. Not headless.
##   <godot> --path . res://tests/accent_shot.tscn

const ACCENTS := [
	["gold", Color(0.96, 0.88, 0.62), Color.WHITE],
	["eldritch_green", Color(0.55, 0.95, 0.55), Color(0.75, 1.6, 0.8)],
	["cold_cyan", Color(0.45, 0.88, 0.95), Color(0.65, 1.35, 1.7)],
	["void_violet", Color(0.78, 0.6, 1.0), Color(1.2, 0.85, 1.9)],
	["blood_red", Color(0.95, 0.32, 0.25), Color(1.7, 0.55, 0.45)],
]
const SCREENS := ["main", "select_hero"]

var front: Node
var _ticks := 0
var _i := 0
var _real_root := ""


func _ready() -> void:
	_real_root = SaveGame.root
	SaveGame.root = "user://accent_shot/"
	for spec in [["Vasquez", "marine", 23], ["Ripley", "scout", 9]]:
		var stats := CharacterStats.new(spec[1])
		stats.hero_name = spec[0]
		stats.clvl = spec[2]
		SaveGame.path = SaveGame.new_hero_path(spec[0])
		SaveGame.write({ "stats": SaveGame.stats_to_dict(stats), "inventory": {} })
	front = load("res://ui/menu/front_end.tscn").instantiate()
	add_child(front)


func _process(_delta: float) -> void:
	_ticks += 1
	if _ticks % 10 != 0:
		return
	var total := ACCENTS.size() * SCREENS.size()
	if _i > 0:
		var prev := _i - 1
		get_viewport().get_texture().get_image().save_png("user://accent_%s_%s.png" % [ACCENTS[prev / SCREENS.size()][0], SCREENS[prev % SCREENS.size()]])
	if _i >= total:
		for f in DirAccess.get_files_at(SaveGame.heroes_dir()):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.heroes_dir() + f))
		SaveGame.root = _real_root
		print("saved user://accent_*.png")
		get_tree().quit()
		return
	var a: Array = ACCENTS[_i / SCREENS.size()]
	MenuStyle.accent = a[1]
	MenuStyle.sigil_tint = a[2]
	var m: MenuScreen = front.screen
	m.go(SCREENS[_i % SCREENS.size()])
	_i += 1
