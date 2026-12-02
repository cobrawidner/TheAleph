class_name ReadiedButton
extends Control
## The readied pattern beside the belt (D1's spell button). Click it to open
## pattern selection. Greyed when it can't be cast right now.

signal pressed

var ui: UiState


func _ready() -> void:
	var plate := UiFrame.hud_rect("hud_bar", "readied_button_screen", Rect2(440, 426, 150, 29))
	position = plate.position
	size = plate.size
	mouse_filter = Control.MOUSE_FILTER_STOP


func _process(_delta: float) -> void:
	visible = ui.player != null
	queue_redraw()


func _gui_input(event: InputEvent) -> void:
	var click := event as InputEventMouseButton
	if click != null and click.pressed:
		accept_event()
		if click.button_index == MOUSE_BUTTON_LEFT:
			pressed.emit()


func _draw() -> void:
	if ui.player == null:
		return
	var selected: Dictionary = ui.player.stats.selected
	var usable := not selected.is_empty() and ui.player.cast_problem(selected) == ""
	# The HUD bar art has the button's plate painted in.
	if Art.tex("ui/hud_bar.png") == null:
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.09, 0.085, 0.08, 0.9))
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.4, 0.38, 0.34), false, 1.0)
	var color := Color(0.82, 0.78, 0.68) if usable else Color(0.5, 0.42, 0.4)
	draw_string(UiFont.at(10), Vector2(6, 12), "Right-click (S)", HORIZONTAL_ALIGNMENT_LEFT, -1, 10, Color(0.55, 0.53, 0.48))
	draw_string(UiFont.at(10), Vector2(6, 24), PatternMenu.label(ui.player, selected), HORIZONTAL_ALIGNMENT_LEFT, size.x - 10, 10, color)
