extends Node
## The game's first scene: the front end (MenuScreen), drawn at a true 640x480
## in its own viewport and shown doubled, like the game. Picking a hero opens
## world/main.tscn.

const VIEW := Vector2i(640, 480)

var screen: MenuScreen


func _ready() -> void:
	get_window().title = MenuStyle.TITLE
	Settings.load_settings()
	var frame := SubViewportContainer.new()
	frame.stretch = true
	frame.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(frame)
	var view := SubViewport.new()
	view.size = VIEW
	view.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	frame.add_child(view)
	screen = MenuScreen.new()
	screen.start_game.connect(func() -> void: get_tree().change_scene_to_file("res://world/main.tscn"))
	view.add_child(screen)
	screen.grab_focus()


func _input(event: InputEvent) -> void:
	if Settings.handle_key(event):
		get_viewport().set_input_as_handled()
