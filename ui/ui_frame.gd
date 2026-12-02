class_name UiFrame
extends RefCounted
## Where text goes inside a panel's art: the title bar and the inner page from
## art/game/ui/ui.json (the panel art is painted around these rects), less an
## even padding, so text never touches or crosses the frame. Without the art
## the same rects are used, so the layout doesn't change.

const PAD := 7
## ui.json's rects for the 300 x 304 frames (title_band, page).
const TITLE := Rect2(7, 7, 286, 19)
const PAGE := Rect2(9, 32, 282, 266)


static func _rect(panel: String, key: String, fallback: Rect2) -> Rect2:
	var doc: Variant = Art.json("ui/ui.json")
	if doc is Dictionary and doc.has(panel):
		for k in [key, key.replace("_bar", "_band")]:
			if doc[panel].has(k):
				var r: Array = doc[panel][k]
				return Rect2(r[0], r[1], r[2], r[3])
	return fallback


## The page's text area: the inner page less PAD on every side.
static func page(panel: String) -> Rect2:
	return _rect(panel, "page", PAGE).grow(-PAD)


## Ornament (the vertebra arm and boss) fills the right of the title band.
const TITLE_ORNAMENT := 116


## The title's text area: ui.json's "title_text" if the art gives one, else the
## band PAD in from the left and clear of the ornament on the right.
static func title(panel: String) -> Rect2:
	var doc: Variant = Art.json("ui/ui.json")
	if doc is Dictionary and doc.has(panel) and doc[panel].has("title_text"):
		var t: Array = doc[panel]["title_text"]
		return Rect2(t[0], t[1], t[2], t[3])
	var r := _rect(panel, "title_bar", TITLE)
	return Rect2(r.position + Vector2(PAD, 0), r.size - Vector2(PAD + TITLE_ORNAMENT, 0))


## Baseline for one line of `font_size` text centred in the title bar.
static func title_baseline(panel: String, font_size: int) -> Vector2:
	var r := title(panel)
	return Vector2(r.position.x, roundf(r.get_center().y + font_size * 0.36))


## Draws a panel's title, left-aligned in its text area (D1 sets titles from the left).
static func draw_title(ci: CanvasItem, panel: String, text: String, font_size: int, color: Color) -> void:
	var r := title(panel)
	ci.draw_string(UiFont.at(font_size), title_baseline(panel, font_size), text, HORIZONTAL_ALIGNMENT_LEFT, r.size.x, font_size, color)


## Where the inventory's credits line goes: ui.json's "credits" plate, else the
## strip under the body slot between the rings.
static func credits_rect() -> Rect2:
	var doc: Variant = Art.json("ui/ui.json")
	if doc is Dictionary and doc.has("inventory_panel") and doc["inventory_panel"].has("credits"):
		var c: Array = doc["inventory_panel"]["credits"]
		return Rect2(c[0], c[1], c[2], c[3])
	return Rect2(76, 165, 144, 13)


## Places a panel where its frame art says (ui.json size and screen_pos), else leaves it.
static func place(control: Control, panel: String) -> void:
	var doc: Variant = Art.json("ui/ui.json")
	if not (doc is Dictionary and doc.has(panel)):
		return
	var d: Dictionary = doc[panel]
	if d.has("size"):
		control.size = Vector2(d["size"][0], d["size"][1])
	if d.has("screen_pos"):
		control.position = Vector2(d["screen_pos"][0], d["screen_pos"][1])


## A HUD rect from ui.json (hud_bar or vial keys), or `fallback`.
static func hud(panel: String, key: String, fallback: Vector2) -> Vector2:
	var doc: Variant = Art.json("ui/ui.json")
	if doc is Dictionary and doc.has(panel) and doc[panel].has(key):
		return Vector2(doc[panel][key][0], doc[panel][key][1])
	return fallback


## A HUD rect [x, y, w, h] from ui.json, or `fallback`.
static func hud_rect(panel: String, key: String, fallback: Rect2) -> Rect2:
	var doc: Variant = Art.json("ui/ui.json")
	if doc is Dictionary and doc.has(panel) and doc[panel].has(key) and doc[panel][key].size() >= 4:
		var r: Array = doc[panel][key]
		return Rect2(r[0], r[1], r[2], r[3])
	return fallback
