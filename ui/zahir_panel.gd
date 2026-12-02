class_name ZahirPanel
extends Control
## The Zahir opened (GDD: a small box bigger inside than out): a 3 x 4 grid
## on the left beside the inventory, and Transmute. Items move in and out
## with the cursor as in the inventory; Transmute runs Zahir.transmute.

const CELL := 29
const TEXT := Color(0.82, 0.78, 0.68)
const DIM := Color(0.6, 0.57, 0.5)
const GOLD := Color(0.86, 0.7, 0.25)

var ui: UiState
var zahir: Item
var rng: GameRng
var _line := ""


func _ready() -> void:
	position = Vector2(10, 16)
	size = Vector2(300, 304)
	UiFrame.place(self, "character_panel")
	mouse_filter = Control.MOUSE_FILTER_STOP


func open(item: Item) -> void:
	zahir = item
	_line = "Whatever you put inside, it was always going to hold."
	visible = true


func _process(_delta: float) -> void:
	if visible:
		queue_redraw()


func box() -> Inventory:
	return zahir.zahir_box()


func grid_origin() -> Vector2:
	var page := UiFrame.page("character_panel")
	return Vector2(page.position.x + (page.size.x - CELL * box().columns) / 2.0, page.position.y + 34)


func button_rect() -> Rect2:
	var page := UiFrame.page("character_panel")
	var top := grid_origin().y + CELL * box().rows + 14
	return Rect2(page.position.x + page.size.x / 2.0 - 52, top, 104, 20)


func _cell_at(point: Vector2) -> Vector2i:
	var local := (point - grid_origin()) / CELL
	var cell := Vector2i(local.floor())
	if local.x < 0 or local.y < 0 or cell.x >= box().columns or cell.y >= box().rows:
		return Vector2i(-1, -1)
	return cell


func _gui_input(event: InputEvent) -> void:
	var motion := event as InputEventMouseMotion
	if motion != null:
		var c := _cell_at(motion.position)
		ui.hovered_item = box().entry_at(c).get("item") if c != Vector2i(-1, -1) else null
		return
	var click := event as InputEventMouseButton
	if click == null or not click.pressed or click.button_index != MOUSE_BUTTON_LEFT:
		return
	accept_event()
	if button_rect().has_point(click.position):
		transmute()
		return
	var cell := _cell_at(click.position)
	if cell == Vector2i(-1, -1):
		return
	if ui.cursor_item == null:
		var entry := box().entry_at(cell)
		if not entry.is_empty():
			box().remove(entry["item"])
			ui.cursor_item = entry["item"]
		return
	if ui.cursor_item.is_zahir():
		_line = "It won't go inside itself."
		return
	var item_size := ui.cursor_item.size()
	var top_left := Vector2i(((click.position - grid_origin()) / CELL - Vector2(item_size) / 2.0 + Vector2(0.5, 0.5)).floor())
	top_left = top_left.clamp(Vector2i.ZERO, Vector2i(box().columns, box().rows) - item_size)
	var result := box().place_or_swap(ui.cursor_item, top_left)
	if result["ok"]:
		ui.cursor_item = result["picked"]


func transmute() -> void:
	var said := Zahir.transmute(box(), rng)
	_line = said if said != "" else "Nothing happens."
	Sfx.play("sfx/monolith", ui.player.position, -4.0)
	ui.player.refresh_equipment()


func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT and ui != null:
		ui.hovered_item = null


func _draw() -> void:
	if not Art.draw_panel(self, "character_panel", size):
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.09, 0.085, 0.08, 0.94))
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.4, 0.38, 0.34), false, 1.0)
	UiFrame.draw_title(self, "character_panel", "The Zahir", 13, GOLD)
	var page := UiFrame.page("character_panel")
	draw_multiline_string(UiFont.at(10), page.position + Vector2(0, 10), _line, HORIZONTAL_ALIGNMENT_CENTER, page.size.x, 10, 2, DIM)
	var origin := grid_origin()
	for y in box().rows:
		for x in box().columns:
			var r := Rect2(origin + Vector2(x, y) * CELL, Vector2(CELL, CELL))
			draw_rect(r, Color(0.05, 0.045, 0.06, 0.9))
			draw_rect(r, Color(0.35, 0.3, 0.4), false, 1.0)
	for entry in box().grid:
		var item: Item = entry["item"]
		ItemIcons.draw(self, item, Rect2(origin + Vector2(entry["cell"]) * CELL, Vector2(item.size()) * CELL))
	var b := button_rect()
	draw_rect(b, Color(0.14, 0.11, 0.16))
	draw_rect(b, GOLD, false, 1.0)
	draw_string(UiFont.at(12), Vector2(b.position.x, b.end.y - 6), "Transmute", HORIZONTAL_ALIGNMENT_CENTER, b.size.x, 12, GOLD)
