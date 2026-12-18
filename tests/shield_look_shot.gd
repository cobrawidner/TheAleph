extends SceneTree
## Draws each class holding each shield look (ART-002), through the game's own Art.draw_frame with gear
## layers, in all eight directions, and saves user://shield_looks.png. Not headless.
##   <godot> --path . -s res://tests/shield_look_shot.gd -- [anim] [scale]

const LOOKS := ["shield_buckler", "shield", "shield_tower", "shield_aegis"]
const CLASSES := ["marine", "scout", "psion"]

var _frames := 0
var _anim := "idle"
var _scale := 2.0


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		_anim = args[0]
	if args.size() > 1:
		_scale = float(args[1])
	var n := Node2D.new()
	n.draw.connect(_draw_all.bind(n))
	root.add_child(n)
	root.size = Vector2i(int(8 * 64 * _scale) + 20, int(CLASSES.size() * LOOKS.size() * 80 * _scale) + 20)
	RenderingServer.set_default_clear_color(Color(0.11, 0.105, 0.125))


func _draw_all(n: Node2D) -> void:
	var row := 0
	for c in CLASSES:
		var set := Art.sprite(c)
		for look in LOOKS:
			for d in 8:
				var at := Vector2(10 + (d + 0.5) * 64 * _scale, 10 + (row + 0.8) * 80 * _scale)
				Art.draw_frame(n, set, _anim, d, 0, at, _scale, Color.WHITE, [look, "blade"])
			row += 1


func _process(_delta: float) -> bool:
	_frames += 1
	if _frames == 5:
		var img := root.get_texture().get_image()
		img.save_png("user://shield_looks.png")
		print("saved ", ProjectSettings.globalize_path("user://shield_looks.png"))
		return true
	return false
