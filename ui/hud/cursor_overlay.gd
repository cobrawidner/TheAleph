class_name CursorOverlay
extends Control
## Drawn above every panel: the item held on the cursor, the scan target
## marker, and the tooltip for the hovered item.

const BOX := Color(0.05, 0.05, 0.06, 0.92)
const EDGE := Color(0.45, 0.42, 0.37)
## D1 draws a unique item's info on its own lattice panel, so a unique reads as
## more than a good pickup the moment it is hovered.
const UNIQUE_BOX := Color(0.06, 0.045, 0.02, 0.95)
const UNIQUE_MESH := Color(0.78, 0.70, 0.47, 0.07)  # faint: the text leads
const MESH_STEP := 5
## D1 prints a normal or magic item's description in the control panel's
## window under the belt (ui.json hud_bar "description_screen"), not beside the
## cursor, in the item's name colour.
const DESC_RECT := Rect2(158, 420, 324, 52)
const DESC_LINE := 11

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


func _draw_tooltip(item: Item, _mouse: Vector2) -> void:
	_draw_description(item)
	if is_special(item) and item.identified:
		_draw_showcase(item)


## Uniques, runewords and set pieces: D1 gives a unique its own big panel over
## the left half of the screen, so finding one feels like an event.
static func is_special(item: Item) -> bool:
	return item.quality == Item.Quality.RELIC or item.quality == Item.Quality.SET or item.hronir_id != ""


## The tooltip split as D1 splits a unique: base stats and requirements stay in
## the description window; the powers, flavour and set list go on the panel.
static func is_base_line(item: Item, line: Dictionary) -> bool:
	if not is_special(item) or not item.identified:
		return true
	var c: Color = line["color"]
	return c.is_equal_approx(Color(0.75, 0.72, 0.66)) or (c.r > 0.8 and c.g < 0.35)


## Ends above the life vial's housing (screen y 315) so the two never overlap.
const SHOWCASE_RECT := Rect2(14, 16, 292, 292)


func _draw_showcase(item: Item) -> void:
	var box := SHOWCASE_RECT
	_draw_unique_panel(box)
	var tint := item.name_color()
	var font := UiFont.at(14)
	var rule_y := box.position.y + 48
	# Centred both ways in the header, between the inner rim (top + 3) and the rule.
	var head_top := box.position.y + 3
	var baseline := head_top + (rule_y - head_top + font.get_ascent(14) - font.get_descent(14)) / 2.0
	draw_string(font, Vector2(box.position.x, roundf(baseline) - 1), item.display_name(),  # the font is small caps: lift by its empty ascender
		HORIZONTAL_ALIGNMENT_CENTER, box.size.x, 14, tint)
	draw_line(Vector2(box.position.x + 3, rule_y), Vector2(box.end.x - 3, rule_y), Color(Item.NAME_GOLD, 0.8), 1.0)
	var powers: Array[Dictionary] = []
	for line in item.tooltip_lines(ui.player.stats):
		if not is_base_line(item, line):
			powers.append(line)
	# Lines spread out as D1's do, closing up when a set lists many.
	var room := box.end.y - 14 - (rule_y + 14)
	var body := UiFont.at(12)
	var wrap := box.size.x - 24
	var heights: Array[int] = []
	var total := 0
	for line in powers:
		var n := maxi(1, roundi(body.get_multiline_string_size(String(line["text"]).strip_edges(),
			HORIZONTAL_ALIGNMENT_CENTER, wrap, 12).y / body.get_height(12)))
		heights.append(n)
		total += n
	var step := clampf(room / maxf(total, 1), 13.0, 22.0)
	var y := rule_y + 14 + maxf(0.0, (room - step * total) / 2.0) + 10
	for i in powers.size():
		draw_multiline_string(body, Vector2(box.position.x + 12, y), String(powers[i]["text"]).strip_edges(),
			HORIZONTAL_ALIGNMENT_CENTER, wrap, 12, heights[i], _body_color(powers[i]["color"], item.quality == Item.Quality.SET))
		y += step * heights[i]


## A dark gold field crossed by a fine diamond mesh, a double gold rim and
## small corner studs.
func _draw_unique_panel(box: Rect2) -> void:
	box = Rect2(box.position.round(), box.size.round())
	draw_rect(box, Color(UNIQUE_BOX, 0.82))  # the world shows faintly through, as D1's dithered panel
	var w := box.size.x
	var h := box.size.y
	var o := box.position
	var k := 0.0
	while k < w + h:
		# The two diagonals through x + y = k and x - y = k - h, clipped to the box.
		var a := Vector2(minf(k, w), k - minf(k, w))
		var b := Vector2(k - minf(k, h), minf(k, h))
		draw_line(o + a, o + b, UNIQUE_MESH, 1.0)
		draw_line(o + Vector2(w - a.x, a.y), o + Vector2(w - b.x, b.y), UNIQUE_MESH, 1.0)
		k += MESH_STEP
	draw_rect(box, Item.NAME_GOLD, false, 1.0)
	draw_rect(box.grow(-2), Color(Item.NAME_GOLD, 0.45), false, 1.0)
	for c in [o, o + Vector2(w - 3, 0), o + Vector2(0, h - 3), o + Vector2(w - 3, h - 3)]:
		draw_rect(Rect2(c, Vector2(3, 3)), Item.NAME_GOLD)


## The description box's lines: the name, then the tooltip in the name's colour
## (warnings in red keep theirs), short lines paired up as D1 does
## ("Damage: 8-20   Dur: 50/50").
func description_lines(item: Item) -> Array[Dictionary]:
	var tint := item.name_color()
	var font := UiFont.at(11)
	var room := DESC_RECT.size.x - 12
	var out: Array[Dictionary] = [{ "text": item.display_name(), "color": tint }]
	var lines: Array[Dictionary] = []
	for line in item.tooltip_lines(ui.player.stats):
		if is_base_line(item, line):
			lines.append(line)
	if is_special(item) and item.identified:
		# D1: "Unique Item" just above the requirements.
		var label := { "text": "Set Item" if item.quality == Item.Quality.SET else "Unique Item", "color": Item.NAME_WHITE, "alone": true }
		var at := lines.size()
		if at > 0 and String(lines[-1]["text"]).begins_with("Requires"):
			at -= 1
		lines.insert(at, label)
	for line in lines:
		var c: Color = line["color"]
		var text := String(line["text"]).strip_edges()
		var color := _body_color(c)
		var last: Dictionary = out[-1]
		var joined := "%s   %s" % [last["text"], text]
		if out.size() > 1 and last["color"] == color and not last.get("joined", false) \
				and not last.get("alone", false) and not line.get("alone", false) \
				and font.get_string_size(joined, HORIZONTAL_ALIGNMENT_LEFT, -1, 11).x <= room:
			out[-1] = { "text": joined, "color": color, "joined": true }
		else:
			out.append({ "text": text, "color": color, "alone": line.get("alone", false) })
	return out


## As D1: only the name takes the item's colour; the rest is white, except an
## unmet requirement (red), a set bonus not yet earned (greyed out) and a
## unique's flavour line (dim). A set piece's set name stays gold (on a
## unique's panel nothing else is gold, since name_color() is drawn apart).
static func _body_color(c: Color, set_name := false) -> Color:
	if c.r > 0.8 and c.g < 0.35:
		return c
	if set_name and c == Item.NAME_GOLD:
		return c
	if c.is_equal_approx(Color(0.42, 0.41, 0.39)) or c.is_equal_approx(Color(0.6, 0.55, 0.45)):
		return c
	return Item.NAME_WHITE


func _draw_description(item: Item) -> void:
	var lines := description_lines(item)
	var box := UiFrame.hud_rect("hud_bar", "description_screen", DESC_RECT)
	var framed := Art.tex("ui/hud_bar.png") != null  # the bar's own window frames it
	var extra := maxi(0, lines.size() * DESC_LINE + 4 - int(box.size.y))
	if extra > 0 or not framed:
		box = box.grow_side(SIDE_TOP, extra)  # a long description grows upward out of the window
		draw_rect(box, BOX)
		draw_rect(box, EDGE, false, 1.0)
	else:
		draw_rect(box.grow(-1), Color(0.025, 0.024, 0.026))  # clears the level line the HUD keeps there
	var top := box.position.y + (box.size.y - lines.size() * DESC_LINE) / 2.0
	for i in lines.size():
		draw_string(UiFont.at(11), Vector2(box.position.x + 6, top + 10 + i * DESC_LINE), lines[i]["text"],
			HORIZONTAL_ALIGNMENT_CENTER, box.size.x - 12, 11, lines[i]["color"])
