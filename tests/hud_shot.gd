extends SceneTree
## Renders the HUD as the game builds it (bar, belt, panel buttons, readied
## pattern, a hovered magic item's description) to user://hud_shot.png.
## Not headless.   <godot> --path . -s res://tests/hud_shot.gd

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
	p.stats.xp = 1300  # part-way to level 2, to show the experience bar
	var bg := ColorRect.new()
	bg.color = Color(0.09, 0.09, 0.1)
	bg.size = Vector2(640, 480)
	root.add_child(bg)
	var hud := Hud.new()
	hud.player = p
	root.add_child(hud)
	var belt := BeltBar.new()
	belt.ui = ui
	root.add_child(belt)
	var readied := ReadiedButton.new()
	readied.ui = ui
	root.add_child(readied)
	var buttons := HudButtons.new()
	buttons.ui = ui
	root.add_child(buttons)
	var magic: Item = null
	var seed := 1
	while magic == null or magic.quality != Item.Quality.MAGIC:
		magic = ItemGen.generate("riot_armor", 20, GameRng.new(seed), true)
		seed += 1
	ui.hovered_item = magic
	var overlay := CursorOverlay.new()
	overlay.ui = ui
	root.add_child(overlay)


func _process(_delta: float) -> bool:
	_frames += 1
	if _frames < 8:
		return false
	root.get_texture().get_image().save_png("user://hud_shot.png")
	print("saved user://hud_shot.png")
	return true
