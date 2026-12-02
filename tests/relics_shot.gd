extends SceneTree
## Renders relic tooltips with the game's own
## tooltip code to user://relics_shot.png, to check how they read. Not headless.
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
	var custodian := ItemGen.make_relic("the_custodian", GameRng.new(2))
	var ouroboros := ItemGen.make_relic("ouroboros", GameRng.new(2))
	var ancestor := ItemGen.make_relic("the_ancestor", GameRng.new(2))
	for it: Item in [custodian, ouroboros, ancestor]:
		it.identified = true
	shot.items = [custodian, ouroboros, ancestor]
	shot.spots = [Vector2(0, 0), Vector2(0, 170), Vector2(0, 260)]
	root.add_child(shot)


func _process(_delta: float) -> bool:
	_frames += 1
	if _frames < 6:
		return false
	root.get_texture().get_image().save_png("user://relics_shot.png")
	print("saved user://relics_shot.png")
	return true
