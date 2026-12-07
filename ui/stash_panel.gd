class_name StashPanel
extends Control
## The bunk locker opened (GDD stash): this character's 10 x 10 grid and the
## shared tab, on the left beside the inventory. Items move in and out with
## the cursor as in the inventory. "Store credits" moves every carried
## credit into the open tab. Closes when the player walks away.

const TEXT := Color(0.82, 0.78, 0.68)
const DIM := Color(0.6, 0.57, 0.5)
const GOLD := Color(0.86, 0.7, 0.25)
## How far the player can stand from the locker with it open (tiles).
const REACH := 2

var ui: UiState
var stash: Stash
## Showing the shared tab instead of this character's own.
var shared := false
var _locker_tile := Vector2i(-1, -1)
var _frame_box: StyleBoxTexture


## The character panel's frame art, nine-sliced so it stretches to this
## (taller) panel without distorting the border or the title band.
func _frame() -> StyleBoxTexture:
	if _frame_box == null:
		var t := Art.tex("ui/character_panel.png")
		if t == null:
			return null
		_frame_box = StyleBoxTexture.new()
		_frame_box.texture = t
		_frame_box.texture_margin_left = 12
		_frame_box.texture_margin_right = 12
		_frame_box.texture_margin_top = 34
		_frame_box.texture_margin_bottom = 24
	return _frame_box


func _ready() -> void:
	# Same size as the inventory panel beside it, so the grid uses the same
	# cell size and items line up with the cursor the same way.
	position = Vector2(2, 6)
	size = Vector2(316, 356)
	mouse_filter = Control.MOUSE_FILTER_STOP


func open() -> void:
	shared = false
	ui.message.emit("Somebody scratched a tally inside the door. It stops at forty.")
	_locker_tile = ui.player.tile
	visible = true


func tab() -> Inventory:
	return stash.shared if shared else stash.personal


func _process(_delta: float) -> void:
	if not visible:
		return
	var p := ui.player
	if p == null or ui.room == null or not ui.room.is_town or not p.is_alive() \
			or Vector2(p.tile - _locker_tile).length() > REACH + 0.5:
		visible = false
		ui.hovered_item = null
		return
	queue_redraw()


func cell_size() -> int:
	return InventoryPanel.CELL


func grid_origin() -> Vector2:
	return Vector2(floorf((size.x - cell_size() * tab().columns) / 2.0), 34)


func tab_rect(index: int) -> Rect2:
	var w := 58.0
	var left := grid_origin().x + cell_size() * tab().columns - 2 * w - 4
	return Rect2(left + index * (w + 4), 10, w, 16)


func gold_button_rect() -> Rect2:
	var top := grid_origin().y + cell_size() * tab().rows + 4
	return Rect2(grid_origin().x + cell_size() * tab().columns - 86, top, 86, 18)


func _cell_at(point: Vector2) -> Vector2i:
	var local := (point - grid_origin()) / cell_size()
	var cell := Vector2i(local.floor())
	if local.x < 0 or local.y < 0 or cell.x >= tab().columns or cell.y >= tab().rows:
		return Vector2i(-1, -1)
	return cell


func _gui_input(event: InputEvent) -> void:
	var motion := event as InputEventMouseMotion
	if motion != null:
		var c := _cell_at(motion.position)
		ui.hovered_item = tab().entry_at(c).get("item") if c != Vector2i(-1, -1) else null
		return
	var click := event as InputEventMouseButton
	if click == null or not click.pressed or click.button_index != MOUSE_BUTTON_LEFT:
		return
	accept_event()
	for i in 2:
		if tab_rect(i).has_point(click.position):
			shared = i == 1
			return
	if gold_button_rect().has_point(click.position):
		store_gold()
		return
	click_cell(_cell_at(click.position), click.position)


## A click on the grid: pick up what's there, or put the cursor item down.
func click_cell(cell: Vector2i, point: Vector2) -> void:
	if cell == Vector2i(-1, -1):
		return
	if ui.cursor_item == null:
		var entry := tab().entry_at(cell)
		if not entry.is_empty():
			tab().remove(entry["item"])
			ui.cursor_item = entry["item"]
		return
	if not Stash.accepts(ui.cursor_item):
		ui.message.emit("It won't let go of you.")
		return
	var item_size := ui.cursor_item.size()
	var top_left := Vector2i(((point - grid_origin()) / cell_size() - Vector2(item_size) / 2.0 + Vector2(0.5, 0.5)).floor())
	top_left = top_left.clamp(Vector2i.ZERO, Vector2i(tab().columns, tab().rows) - item_size)
	var result := tab().place_or_swap(ui.cursor_item, top_left)
	if result["ok"]:
		ui.cursor_item = result["picked"]


func store_gold() -> void:
	var moved := Stash.deposit_gold(ui.inventory(), tab())
	if moved > 0:
		ui.message.emit("%d credits locked away." % moved)
		Sfx.play("sfx/drop_gold", null, -6.0)
	elif ui.inventory().gold() > 0:
		ui.message.emit("There's no room left in here.")
	else:
		ui.message.emit("You aren't carrying any credits.")


func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT and ui != null:
		ui.hovered_item = null


func _draw() -> void:
	var frame := _frame()
	if frame != null:
		draw_style_box(frame, Rect2(Vector2.ZERO, size))
	else:
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.09, 0.085, 0.08, 0.94))
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.4, 0.38, 0.34), false, 1.0)
	draw_string(UiFont.at(13), Vector2(grid_origin().x + 4, 23), "Bunk Locker", HORIZONTAL_ALIGNMENT_LEFT, 140, 13, GOLD)
	var font := UiFont.at(11)
	for i in 2:
		var r := tab_rect(i)
		var active := (i == 1) == shared
		draw_rect(r, Color(0.15, 0.13, 0.11) if active else Color(0.08, 0.075, 0.07))
		draw_rect(r, GOLD if active else Color(0.35, 0.32, 0.28), false, 1.0)
		draw_string(font, Vector2(r.position.x, r.end.y - 4), ["Yours", "Shared"][i], HORIZONTAL_ALIGNMENT_CENTER, r.size.x, 11, TEXT if active else DIM)
	var origin := grid_origin()
	var cell := cell_size()
	for y in tab().rows:
		for x in tab().columns:
			var r := Rect2(origin + Vector2(x, y) * cell, Vector2(cell, cell))
			draw_rect(r, Color(0.05, 0.05, 0.05, 0.9))
			draw_rect(r, Color(0.3, 0.29, 0.27), false, 1.0)
	for entry in tab().grid:
		var item: Item = entry["item"]
		var rect := Rect2(origin + Vector2(entry["cell"]) * cell, Vector2(item.size()) * cell)
		ItemIcons.draw(self, item, rect)
	var b := gold_button_rect()
	draw_rect(b, Color(0.12, 0.11, 0.09))
	draw_rect(b, GOLD, false, 1.0)
	draw_string(font, Vector2(b.position.x, b.end.y - 5), "Store credits", HORIZONTAL_ALIGNMENT_CENTER, b.size.x, 11, GOLD)
	draw_string(font, Vector2(origin.x, b.end.y - 5), "Credits: %d" % tab().gold(), HORIZONTAL_ALIGNMENT_LEFT, b.position.x - origin.x - 4, 11, TEXT)
