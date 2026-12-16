extends SceneTree
## Renders, with the HUD bar and inventory panel behind, each kind of item's
## description: white, grey socketed and blue magic in the D1 description window,
## a set piece and a unique also on the big left panel. Saves user://name_colors_shot_N.png.
## Not headless.   <godot> --path . -s res://tests/name_colors_shot.gd

class TipShot extends CursorOverlay:
	var items: Array[Item] = []
	var spots: Array[Vector2] = []

	var shown := 0

	func _draw() -> void:
		draw_rect(Rect2(0, 0, 640, 480), Color(0.06, 0.06, 0.07))
		var inv := Art.tex("ui/inventory_panel.png")
		if inv != null:
			draw_texture(inv, Vector2(318, 8))
		var bar := Art.tex("ui/hud_bar.png")
		if bar != null:
			draw_texture(bar, Vector2(0, 310))
		if shown < items.size():
			_draw_tooltip(items[shown], spots[shown])

var _frames := 0
var _shot: TipShot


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
	var plain := ItemGen.make_plain("riot_armor", GameRng.new(2))
	var socketed := ItemGen.make_plain("riot_armor", GameRng.new(2))
	socketed.sockets = 3
	var magic: Item = null
	var seed := 1
	while magic == null or magic.quality != Item.Quality.MAGIC:
		magic = ItemGen.generate("riot_armor", 20, GameRng.new(seed), true)
		seed += 1
	magic.identified = true
	var set_id: String = Item.set_pieces().keys()[0]
	var set_piece := ItemGen.make_set_piece(ItemGen.make_plain(Item.set_pieces()[set_id]["data"]["base"], GameRng.new(2)), set_id)
	set_piece.identified = true
	var unique := ItemGen.make_relic("the_custodian", GameRng.new(2))
	unique.identified = true
	shot.items = [plain, socketed, magic, set_piece, unique]
	shot.spots = [Vector2(400, 200), Vector2(400, 200), Vector2(400, 200), Vector2(340, 40), Vector2(340, 40)]
	root.add_child(shot)
	_shot = shot


func _process(_delta: float) -> bool:
	_frames += 1
	if _frames % 6 != 0:
		return false
	root.get_texture().get_image().save_png("user://name_colors_shot_%d.png" % _shot.shown)
	_shot.shown += 1
	_shot.queue_redraw()
	return _shot.shown >= _shot.items.size()
