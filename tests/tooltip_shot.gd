extends SceneTree
## Renders item tooltips (a shard, a socketed item) with the game's own
## tooltip code to user://tooltip_shot.png, to check how they read. Not headless.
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
	var suit := ItemGen.make_plain("riot_armor", GameRng.new(2))
	suit.sockets = 3
	suit.add_shard(Item.create("perfect_ember_shard"))
	suit.add_shard(Item.create("cosmic_nova_shard"))
	var helm := ItemGen.make_plain("hard_hat", GameRng.new(3))
	helm.sockets = 2
	helm.add_shard(Item.create("aen_glyph"))
	helm.add_shard(Item.create("siva_glyph"))
	Hronir.form(helm, ["lantern"])
	shot.items = [Item.create("cosmic_nova_shard"), Item.create("marrow_shard"), suit, Item.create("ymm_glyph"), helm]
	shot.spots = [Vector2(0, 0), Vector2(0, 220), Vector2(300, 0), Vector2(300, 150), Vector2(300, 290)]
	root.add_child(shot)


func _process(_delta: float) -> bool:
	_frames += 1
	if _frames < 6:
		return false
	root.get_texture().get_image().save_png("user://tooltip_shot.png")
	print("saved user://tooltip_shot.png")
	return true
