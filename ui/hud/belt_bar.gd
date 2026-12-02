class_name BeltBar
extends Control
## The 8-slot belt for injectors and scans. Keys 1-8 or right click to use.

const CELL := 29

var ui: UiState


func _ready() -> void:
	size = Vector2(CELL * 8, CELL)
	position = UiFrame.hud("hud_bar", "belt_screen", Vector2((640 - size.x) / 2, 426))
	mouse_filter = Control.MOUSE_FILTER_STOP


func _process(_delta: float) -> void:
	visible = ui.player != null
	queue_redraw()


func use_slot(index: int) -> void:
	var item: Item = ui.inventory().belt[index]
	if item != null:
		ui.use(item)


func _gui_input(event: InputEvent) -> void:
	var motion := event as InputEventMouseMotion
	if motion != null:
		ui.hovered_item = ui.inventory().belt[_index_at(motion.position)]
		return
	var click := event as InputEventMouseButton
	if click == null or not click.pressed:
		return
	accept_event()
	if not ui.player.is_alive():
		return
	var index := _index_at(click.position)
	var belt := ui.inventory().belt
	if click.button_index == MOUSE_BUTTON_RIGHT:
		if ui.is_targeting():
			ui.cancel_targeting()
		else:
			use_slot(index)
	elif click.button_index == MOUSE_BUTTON_LEFT:
		if ui.is_targeting():
			ui.target_item(belt[index])
			return
		var held := ui.cursor_item
		if held != null and not held.is_usable():
			return
		ui.cursor_item = belt[index]
		belt[index] = held


func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT and ui != null:
		ui.hovered_item = null


func _index_at(point: Vector2) -> int:
	return clampi(int(point.x / CELL), 0, 7)


func _draw() -> void:
	# The HUD bar art has the belt wells painted in under here.
	var art := Art.tex("ui/hud_bar.png") != null
	for i in 8:
		var rect := Rect2(Vector2(i * CELL, 0), Vector2(CELL, CELL))
		if not art:
			draw_rect(rect, Color(0.09, 0.085, 0.08, 0.9))
			draw_rect(rect, Color(0.4, 0.38, 0.34), false, 1.0)
		var item: Item = ui.inventory().belt[i]
		if item != null:
			ItemIcons.draw(self, item, rect)
		draw_string(UiFont.at(10), rect.position + Vector2(2, 9), str(i + 1), HORIZONTAL_ALIGNMENT_LEFT, -1, 10, Color(0.6, 0.58, 0.52))
