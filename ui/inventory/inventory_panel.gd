class_name InventoryPanel
extends Control
## D1-style inventory screen: equipment slots above a 10 x 4 grid.
## Left click picks up, places, swaps or equips. Right click uses.

const CELL := 29
## The panel's geometry. The frame art owns it: art/game/ui/ui.json
## "inventory_panel" (size, screen_pos, slots, grid_origin) replaces these when
## present, so the art can give its border the room it needs.
static var GRID_ORIGIN := Vector2(3, 184)
static var SLOT_RECTS := {
	"head": Rect2(119, 8, 58, 58),
	"amulet": Rect2(186, 22, 29, 29),
	"left_hand": Rect2(14, 52, 58, 87),
	"right_hand": Rect2(224, 52, 58, 87),
	"body": Rect2(119, 74, 58, 87),
	"left_ring": Rect2(43, 146, 29, 29),
	"right_ring": Rect2(224, 146, 29, 29),
}
static var PANEL_POS := Vector2(334, 16)
static var PANEL_SIZE := Vector2(296, 304)
static var _layout_read := false
const PANEL_COLOR := Color(0.09, 0.085, 0.08, 0.94)
const CELL_COLOR := Color(0.16, 0.15, 0.14)
const EDGE_COLOR := Color(0.4, 0.38, 0.34)
const UNUSABLE := Color(0.7, 0.1, 0.08, 0.35)

var ui: UiState


## Takes the geometry from the frame art's ui.json, once.
static func read_layout() -> void:
	if _layout_read:
		return
	_layout_read = true
	var doc: Variant = Art.json("ui/ui.json")
	if not (doc is Dictionary and doc.has("inventory_panel")):
		return
	var d: Dictionary = doc["inventory_panel"]
	if d.has("size"):
		PANEL_SIZE = Vector2(d["size"][0], d["size"][1])
	if d.has("screen_pos"):
		PANEL_POS = Vector2(d["screen_pos"][0], d["screen_pos"][1])
	if d.has("grid_origin"):
		GRID_ORIGIN = Vector2(d["grid_origin"][0], d["grid_origin"][1])
	if d.has("slots"):
		for slot: String in d["slots"]:
			var r: Array = d["slots"][slot]
			SLOT_RECTS[slot] = Rect2(r[0], r[1], r[2], r[3])


func _ready() -> void:
	read_layout()
	position = PANEL_POS
	size = PANEL_SIZE
	mouse_filter = Control.MOUSE_FILTER_STOP


func _process(_delta: float) -> void:
	queue_redraw()


func _gui_input(event: InputEvent) -> void:
	var motion := event as InputEventMouseMotion
	if motion != null:
		ui.hovered_item = _item_at(motion.position)
		return
	var click := event as InputEventMouseButton
	if click == null or not click.pressed:
		return
	accept_event()
	if not ui.player.is_alive():
		return
	if click.button_index == MOUSE_BUTTON_RIGHT:
		if ui.is_targeting():
			ui.cancel_targeting()
		elif ui.cursor_item == null:
			var item := _item_at(click.position)
			if item != null:
				ui.use(item)
		return
	if click.button_index != MOUSE_BUTTON_LEFT:
		return
	if ui.is_targeting():
		ui.target_item(_item_at(click.position))
		return
	# D2: a shard held over an item with an empty socket goes into it, for good.
	if ui.cursor_item != null and ui.cursor_item.is_shard():
		var target := _item_at(click.position)
		if target != null and target.can_socket(ui.cursor_item):
			ui.socket_cursor_into(target)
			return
	var slot := _slot_at(click.position)
	if slot != "":
		_click_slot(slot)
	elif _cell_at(click.position) != Vector2i(-1, -1):
		_click_grid(_cell_at(click.position), click.position)


func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT and ui != null:
		ui.hovered_item = null


func _click_slot(slot: String) -> void:
	var inv := ui.inventory()
	if ui.cursor_item != null:
		ui.equip_cursor(slot)
	elif inv.equipped.has(slot):
		ui.cursor_item = inv.unequip(slot)
		ui.player.refresh_equipment()


func _click_grid(cell: Vector2i, point: Vector2) -> void:
	var inv := ui.inventory()
	if ui.cursor_item == null:
		var entry := inv.entry_at(cell)
		if not entry.is_empty():
			inv.remove(entry["item"])
			ui.cursor_item = entry["item"]
		return
	# Center the held item on the mouse, as D1 does.
	var item_size := ui.cursor_item.size()
	var top_left := Vector2i(((point - GRID_ORIGIN) / CELL - Vector2(item_size) / 2.0 + Vector2(0.5, 0.5)).floor())
	top_left = top_left.clamp(Vector2i.ZERO, Vector2i(inv.columns, inv.rows) - item_size)
	var result := inv.place_or_swap(ui.cursor_item, top_left)
	if result["ok"]:
		ui.cursor_item = result["picked"]


func _slot_at(point: Vector2) -> String:
	for slot: String in SLOT_RECTS:
		if SLOT_RECTS[slot].has_point(point):
			return slot
	return ""


func _cell_at(point: Vector2) -> Vector2i:
	var local := (point - GRID_ORIGIN) / CELL
	var cell := Vector2i(local.floor())
	var inv := ui.inventory()
	if cell.x < 0 or cell.y < 0 or cell.x >= inv.columns or cell.y >= inv.rows:
		return Vector2i(-1, -1)
	return cell


func _item_at(point: Vector2) -> Item:
	var slot := _slot_at(point)
	if slot != "":
		return ui.inventory().equipped.get(slot)
	var cell := _cell_at(point)
	if cell == Vector2i(-1, -1):
		return null
	var entry := ui.inventory().entry_at(cell)
	return entry.get("item")


func _draw() -> void:
	var inv := ui.inventory()
	# The panel art has the slot and grid wells painted in, at these same rects.
	var art := Art.draw_panel(self, "inventory_panel", size)
	if not art:
		draw_rect(Rect2(Vector2.ZERO, size), PANEL_COLOR)
		draw_rect(Rect2(Vector2.ZERO, size), EDGE_COLOR, false, 1.0)
	var plate := UiFrame.credits_rect()
	draw_string(UiFont.at(11), Vector2(plate.position.x, plate.end.y - 2), "Credits: %d" % inv.gold(), HORIZONTAL_ALIGNMENT_CENTER, plate.size.x, 11, Color(0.86, 0.7, 0.25))
	for slot: String in SLOT_RECTS:
		var rect: Rect2 = SLOT_RECTS[slot]
		if not art:
			draw_rect(rect, CELL_COLOR)
			draw_rect(rect, EDGE_COLOR, false, 1.0)
		var item: Item = inv.equipped.get(slot)
		if item != null:
			_draw_item(item, rect)
	# A two-handed weapon shows as a dark ghost in the other hand, as in D1, so
	# the empty slot explains itself.
	var left: Item = inv.equipped.get("left_hand")
	if left != null and left.is_two_handed():
		var other: Rect2 = SLOT_RECTS["right_hand"]
		draw_rect(other.grow(-1), Color(0.0, 0.0, 0.0, 0.35))
		ItemIcons.draw(self, left, other, Color(0.45, 0.42, 0.38, 0.5))
		draw_string(UiFont.at(10), Vector2(other.position.x + 3, other.end.y - 4), "2H", HORIZONTAL_ALIGNMENT_LEFT, -1, 10, Color(0.75, 0.68, 0.5, 0.85))
	if not art:
		for y in inv.rows:
			for x in inv.columns:
				var rect := Rect2(GRID_ORIGIN + Vector2(x, y) * CELL, Vector2(CELL, CELL))
				draw_rect(rect, CELL_COLOR)
				draw_rect(rect, EDGE_COLOR.darkened(0.3), false, 1.0)
	for entry in inv.grid:
		var item: Item = entry["item"]
		var rect := Rect2(GRID_ORIGIN + Vector2(entry["cell"]) * CELL, Vector2(item.size()) * CELL)
		draw_rect(rect.grow(-1), Color(0.3, 0.28, 0.24, 0.35) if art else Color(0.22, 0.21, 0.19))
		_draw_item(item, rect)
		if item.is_gold():
			draw_string(UiFont.at(10), rect.position + Vector2(1, CELL - 3), str(item.quantity), HORIZONTAL_ALIGNMENT_LEFT, CELL - 2, 10, Color(0.95, 0.85, 0.5))


func _draw_item(item: Item, rect: Rect2) -> void:
	ItemIcons.draw(self, item, rect)
	if item.communed:
		# Communed items show a distinct border (GDD).
		draw_rect(rect.grow(-1), Item.NAME_COMMUNED, false, 1.0)
	if item.is_equipment() and not ui.player.stats.meets_requirements(item):
		draw_rect(rect.grow(-1), UNUSABLE)
