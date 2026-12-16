class_name Hud
extends Control
## Placeholder HUD: biogel (life) and psi-fluid (mana) vials, level line,
## hovered monster or floor item name, short messages, death screen.

## D1 shows "Trapped" objects to the Rogue in red.
const TRAPPED_COLOR := Color(0.85, 0.2, 0.15)
const LIFE_COLOR := Color(0.62, 0.06, 0.05)
const MANA_COLOR := Color(0.12, 0.22, 0.68)
const TEXT_COLOR := Color(0.82, 0.78, 0.68)
const XP_COLOR := Color(0.72, 0.6, 0.3)

var player: Player
var hovered: Monster
var hovered_ground: GroundItem
var hovered_fixture: Fixture
## Name labels for items on the ground while Alt is held (main lays them out):
## [{ node: GroundItem, rect: Rect2, text, color }].
var ground_labels: Array[Dictionary] = []

var _message := ""
var _message_time := 0.0


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	if Art.tex("ui/hud_bar.png") != null:
		# As D1's control panel, the band takes clicks: pointing at the
		# description window doesn't walk the hero down into it.
		var band := Control.new()
		band.name = "Band"
		var top := _band_y()
		band.position = Vector2(0, top)
		band.size = Vector2(640, 480 - top)
		band.mouse_filter = Control.MOUSE_FILTER_STOP
		add_child(band)


func _band_y() -> float:
	var doc: Variant = Art.json("ui/ui.json")
	if doc is Dictionary and doc.has("hud_bar") and doc["hud_bar"].has("band_screen_y"):
		return float(doc["hud_bar"]["band_screen_y"])
	return 360.0


func show_message(text: String) -> void:
	_message = text
	_message_time = message_seconds(text)


## Gives the current message its full time again (a level change shows its
## caption under the black; the clock restarts once the fade-in is done).
func restart_message() -> void:
	if _message != "":
		_message_time = message_seconds(_message)


## How long a message stays: 3 s, longer for a long one (story lines).
static func message_seconds(text: String) -> float:
	return maxf(3.0, text.length() / 26.0)


func _process(delta: float) -> void:
	_message_time -= delta
	queue_redraw()


func _draw() -> void:
	if player == null:
		return
	var view := get_viewport_rect().size
	var stats := player.stats
	for label in ground_labels:
		var r: Rect2 = label["rect"]
		var pointed: bool = is_instance_valid(label["node"]) and label["node"] == hovered_ground
		draw_rect(r, Color(0.04, 0.035, 0.05, 0.85) if not pointed else Color(0.18, 0.15, 0.08, 0.95))
		draw_rect(r, Color(0.35, 0.32, 0.28) if not pointed else Color(1.0, 0.85, 0.25), false, 1.0)
		draw_string(UiFont.at(11), Vector2(r.position.x, r.end.y - 3), label["text"], HORIZONTAL_ALIGNMENT_CENTER, r.size.x, 11, label["color"])
	var hud_bar := Art.tex("ui/hud_bar.png")
	if hud_bar != null:
		draw_texture(hud_bar, Vector2(0, view.y - hud_bar.get_height()))
		_draw_glass_vial(UiFrame.hud("vial", "screen_life", Vector2(11, 358)), stats.life / stats.max_life(), "fill_biogel")
		_draw_glass_vial(UiFrame.hud("vial", "screen_psi", Vector2(595, 358)), stats.mana / maxf(stats.max_mana(), 1.0), "fill_psi")
		# D1 shows the numbers when you point at a flask; the housings leave no room to print them always.
		var mouse := get_local_mouse_position()
		var shown := ""
		if _housing("life").has_point(mouse):
			shown = "Biogel: %d / %d" % [ceili(stats.life), int(stats.max_life())]
		elif _housing("psi").has_point(mouse):
			shown = "Psi: %d / %d" % [floori(stats.mana), int(stats.max_mana())]
		if shown != "":
			draw_string(UiFont.at(12), Vector2(0, MESSAGE_Y - 16), shown, HORIZONTAL_ALIGNMENT_CENTER, view.x, 12, TEXT_COLOR)
	else:
		_draw_vial(Vector2(16, view.y - 112), stats.life / stats.max_life(), LIFE_COLOR, "%d" % ceili(stats.life))
		_draw_vial(Vector2(view.x - 40, view.y - 112), stats.mana / maxf(stats.max_mana(), 1.0), MANA_COLOR, "%d" % floori(stats.mana))
	var info := "%s   Level %d   XP %d / %d" % [
		GameData.character_class(stats.class_id)["name"], stats.clvl, stats.xp, stats.xp_for_next_level()]
	if hud_bar != null:
		# Experience is a thin bar along the band's top moulding; pointing at it
		# shows the numbers, as the vials do.
		var bar := xp_bar_rect()
		draw_rect(bar.grow(1), Color(0.02, 0.018, 0.015))
		var table := GameData.xp_thresholds()
		var floor_xp := int(table[mini(stats.clvl - 2, table.size() - 1)]) if stats.clvl > 1 else 0
		var fill := clampf(float(stats.xp - floor_xp) / maxf(stats.xp_for_next_level() - floor_xp, 1.0), 0.0, 1.0)
		draw_rect(Rect2(bar.position, Vector2(bar.size.x * fill, bar.size.y)), XP_COLOR)
		draw_rect(Rect2(bar.position, Vector2(bar.size.x * fill, 1)), Color(XP_COLOR.lightened(0.35)))
		if bar.grow(3).has_point(get_local_mouse_position()):
			draw_string(UiFont.at(12), Vector2(0, MESSAGE_Y - 16), info, HORIZONTAL_ALIGNMENT_CENTER, view.x, 12, TEXT_COLOR)
	else:
		draw_string(UiFont.at(12), Vector2(0, view.y - 10), info, HORIZONTAL_ALIGNMENT_CENTER, view.x, 12, TEXT_COLOR)
	if hovered != null and hovered.is_alive():
		# D1 shows a unique monster's name in gold.
		var name_color := Item.NAME_GOLD if hovered.is_unique() else TEXT_COLOR
		draw_string(UiFont.at(14), Vector2(0, 22), hovered.display_name(), HORIZONTAL_ALIGNMENT_CENTER, view.x, 14, name_color)
		var bar := Rect2(view.x / 2 - 50, 28, 100, 4)
		draw_rect(bar, Color(0.15, 0.02, 0.02))
		draw_rect(Rect2(bar.position, Vector2(bar.size.x * hovered.life / hovered.max_life, bar.size.y)), LIFE_COLOR)
	elif hovered_ground != null and is_instance_valid(hovered_ground):
		var item := hovered_ground.item
		draw_string(UiFont.at(14), Vector2(0, 22), item.display_name(), HORIZONTAL_ALIGNMENT_CENTER, view.x, 14, item.name_color())
	elif hovered_fixture != null and is_instance_valid(hovered_fixture):
		draw_string(UiFont.at(14), Vector2(0, 22), hovered_fixture.display_name(), HORIZONTAL_ALIGNMENT_CENTER, view.x, 14,
			TRAPPED_COLOR if hovered_fixture.shows_trapped() else TEXT_COLOR)
	if _message_time > 0.0:
		var fade := Color(TEXT_COLOR, clampf(_message_time, 0.0, 1.0))
		# Wrapped between the vials; a long line grows upward from the usual spot.
		var font := UiFont.at(12)
		var width := view.x - 150.0
		var lines: float = font.get_multiline_string_size(_message, HORIZONTAL_ALIGNMENT_CENTER, width, 12).y / font.get_height(12)
		var y: float = (MESSAGE_Y if hud_bar != null else view.y - 64) - (roundi(lines) - 1) * font.get_height(12)
		draw_multiline_string(font, Vector2(75, y), _message, HORIZONTAL_ALIGNMENT_CENTER, width, 12, -1, fade)
	if not player.is_alive():
		draw_rect(Rect2(Vector2.ZERO, view), Color(0, 0, 0, 0.45))
		var painting := Art.tex("ui/death.png")
		if painting != null:
			draw_texture_rect(painting, Rect2(Vector2.ZERO, view), false, Color(1, 1, 1, 0.85))
		draw_string(UiFont.at(28), Vector2(0, view.y / 2 - 10), "You have died", HORIZONTAL_ALIGNMENT_CENTER, view.x, 28, Color(0.7, 0.08, 0.06))
		draw_string(UiFont.at(12), Vector2(0, view.y / 2 + 20), "Press Enter to load your last save", HORIZONTAL_ALIGNMENT_CENTER, view.x, 12, TEXT_COLOR)


## The glass vial art (ui.json "vial"): empty glass, the fluid up to the level
## inside the 24 x 92 window at (5, 10), then the frame and the highlight.
## Messages sit just above the HUD bar's top moulding (band at y 360).
const MESSAGE_Y := 350


## The experience bar: along the middle of the HUD band's top moulding,
## between the vial housings.
func xp_bar_rect() -> Rect2:
	var top := _band_y()
	return Rect2(76, top + 3, 488, 2)


## A vial housing's screen rect (ui.json hud_bar "housings_screen").
func _housing(which: String) -> Rect2:
	var doc: Variant = Art.json("ui/ui.json")
	if doc is Dictionary and doc.has("hud_bar") and doc["hud_bar"].has("housings_screen"):
		var r: Array = doc["hud_bar"]["housings_screen"][which]
		return Rect2(r[0], r[1], r[2], r[3])
	return Rect2(4, 315, 69, 165) if which == "life" else Rect2(567, 315, 69, 165)


## The fluids' art reads as bright pure red and blue; these sink them into the
## frames' dark palette (deep arterial red, ink blue).
const FLUID_TINT := { "fill_biogel": Color(0.62, 0.52, 0.5), "fill_psi": Color(0.42, 0.47, 0.52) }


func _draw_glass_vial(top_left: Vector2, fill: float, fluid: String) -> void:
	var empty := Art.tex("ui/vial_empty.png")
	if empty != null:
		draw_texture(empty, top_left)
	var t := Art.tex("ui/%s.png" % fluid)
	if t != null:
		var h := t.get_height()
		var level := roundi(h * clampf(fill, 0.0, 1.0))
		if level > 0:
			draw_texture_rect_region(t, Rect2(top_left + Vector2(5, 10 + h - level), Vector2(t.get_width(), level)),
				Rect2(0, h - level, t.get_width(), level), FLUID_TINT.get(fluid, Color.WHITE))
	for part in ["vial_frame", "vial_highlight"]:
		var p := Art.tex("ui/%s.png" % part)
		if p != null:
			draw_texture(p, top_left)


func _draw_vial(top_left: Vector2, fill: float, color: Color, label: String) -> void:
	var glass := Rect2(top_left, Vector2(24, 92))
	draw_rect(glass, Color(0.05, 0.05, 0.06, 0.8))
	var level := glass.size.y * clampf(fill, 0.0, 1.0)
	draw_rect(Rect2(glass.position + Vector2(0, glass.size.y - level), Vector2(glass.size.x, level)), color)
	draw_rect(Rect2(glass.position + Vector2(3, 4), Vector2(3, glass.size.y - 8)), Color(1, 1, 1, 0.12))
	draw_rect(glass, Color(0.55, 0.58, 0.6, 0.7), false, 1.0)
	draw_rect(Rect2(top_left + Vector2(-3, -6), Vector2(30, 6)), Color(0.32, 0.33, 0.35))
	draw_string(UiFont.at(12), top_left + Vector2(-8, -10), label, HORIZONTAL_ALIGNMENT_CENTER, 40, 12, TEXT_COLOR)
