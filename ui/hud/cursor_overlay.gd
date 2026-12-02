class_name CursorOverlay
extends Control
## Drawn above every panel: the item held on the cursor, the scan target
## marker, and the tooltip for the hovered item.

const BOX := Color(0.05, 0.05, 0.06, 0.92)
const EDGE := Color(0.45, 0.42, 0.37)

var ui: UiState


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	# The gauntlet cursor is drawn here at the game's 640x480, as D1 draws its own.
	if Art.tex("ui/cursor_hand.png") != null and DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_HIDDEN


func _process(_delta: float) -> void:
	queue_redraw()


func _draw() -> void:
	var mouse := get_local_mouse_position()
	if ui.cursor_item != null:
		# D1: the held item is the cursor.
		var item_size := Vector2(ui.cursor_item.size()) * InventoryPanel.CELL
		ItemIcons.draw(self, ui.cursor_item, Rect2(mouse - item_size / 2, item_size))
		return
	if ui.player != null:
		if ui.is_targeting() and Art.tex("ui/cursor_target.png") == null:
			draw_string(UiFont.at(16), mouse + Vector2(8, -4), "?", HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color(0.75, 0.82, 0.7))
		if ui.hovered_item != null:
			_draw_tooltip(ui.hovered_item, mouse)
	_draw_cursor(mouse)


func _draw_cursor(mouse: Vector2) -> void:
	var targeting := ui.player != null and ui.is_targeting()
	var name := "cursor_target" if targeting else "cursor_hand"
	var t := Art.tex("ui/%s.png" % name)
	if t == null:
		return
	var doc: Variant = Art.json("ui/ui.json")
	var hotspot := Vector2(16, 16) if targeting else Vector2(1, 1)
	if doc is Dictionary and doc.has(name):
		hotspot = Vector2(doc[name]["hotspot"][0], doc[name]["hotspot"][1])
	draw_texture(t, (mouse - hotspot).round())


func _draw_tooltip(item: Item, mouse: Vector2) -> void:
	var lines: Array[Dictionary] = [{ "text": item.display_name(), "color": item.name_color() }]
	lines.append_array(item.tooltip_lines(ui.player.stats))
	var width := 0.0
	for line in lines:
		width = maxf(width, UiFont.at(11).get_string_size(line["text"], HORIZONTAL_ALIGNMENT_LEFT, -1, 11).x)
	var box := Rect2(mouse + Vector2(14, 10), Vector2(width + 12, lines.size() * 13 + 8))
	var view := get_viewport_rect().size
	if box.end.x > view.x:
		box.position.x = mouse.x - box.size.x - 8
	if box.end.y > view.y:
		box.position.y = view.y - box.size.y
	draw_rect(box, BOX)
	draw_rect(box, EDGE, false, 1.0)
	for i in lines.size():
		draw_string(UiFont.at(11), box.position + Vector2(6, 15 + i * 13), lines[i]["text"],
			HORIZONTAL_ALIGNMENT_LEFT, -1, 11, lines[i]["color"])
