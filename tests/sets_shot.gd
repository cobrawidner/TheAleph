extends SceneTree
## Renders set piece tooltips with the game's own
## tooltip code to user://sets_shot.png, to check how they read. Not headless.
##   <godot> --path . -s res://tests/tooltip_shot.gd

class TipShot extends CursorOverlay:
	var items: Array[Item] = []
	var spots: Array[Vector2] = []

	func _draw() -> void:
		draw_rect(Rect2(0, 0, 640, 480), Color(0.06, 0.06, 0.07))
		for i in items.size():
			_draw_tooltip(items[i], spots[i])

var _frames := 0


func _initialize() -> void:
	root.size = Vector2i(1280, 960)
	root.content_scale_size = Vector2i(640, 480)
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
	root.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	var ui := UiState.new()
	var p := Player.new()
	p.setup(CharacterStats.new("marine"), GameRng.new(1))
	ui.player = p
	var shot := TipShot.new()
	shot.ui = ui
	shot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var made := {}
	for id in ["foremans_lid", "detail_helmet", "detail_flak_vest", "detail_riot_shield", "tithe_shell"]:
		var it := ItemGen.make_set_piece(ItemGen.make_plain(Item.set_pieces()[id]["data"]["base"], GameRng.new(2)), id)
		it.identified = true
		made[id] = it
	p.stats.base_str = 100
	p.stats.apply_equipment([made["foremans_lid"], made["detail_helmet"], made["detail_flak_vest"], made["detail_riot_shield"]])
	if OS.get_environment("SETS_SHOT") == "tithe":
		shot.items = [made["tithe_shell"]]
		shot.spots = [Vector2(0, 0)]
	else:
		shot.items = [made["foremans_lid"], made["detail_helmet"]]
		shot.spots = [Vector2(0, 0), Vector2(300, 0)]
	root.add_child(shot)


func _process(_delta: float) -> bool:
	_frames += 1
	if _frames < 6:
		return false
	root.get_texture().get_image().save_png("user://sets_shot_%s.png" % OS.get_environment("SETS_SHOT"))
	print("saved user://sets_shot.png")
	return true
