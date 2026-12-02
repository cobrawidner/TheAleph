extends Node
## The title wordmark with each candidate glow colour (user://glow_<name>.png).
##   <godot> --path . res://tests/glow_shot.tscn

const GLOWS := [["mauve_301", Color("#a868a7")], ["rose_326", Color("#a8688d")]]

var front: Node
var _ticks := 0
var _i := 0


func _ready() -> void:
	front = load("res://ui/menu/front_end.tscn").instantiate()
	add_child(front)


func _process(_delta: float) -> void:
	_ticks += 1
	if _ticks % 12 != 0:
		return
	if _i > 0:
		get_viewport().get_texture().get_image().save_png("user://glow_%s.png" % GLOWS[_i - 1][0])
	if _i >= GLOWS.size():
		MenuStyle.glow = MenuStyle.MAUVE
		print("saved user://glow_*.png")
		get_tree().quit()
		return
	MenuStyle.glow = GLOWS[_i][1]
	_i += 1
