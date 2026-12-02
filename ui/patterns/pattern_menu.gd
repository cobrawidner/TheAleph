class_name PatternMenu
extends Control
## Pattern selection (S), as D1's spell list: the class skill, every learned
## pattern, scrolls carried and the staff's charges. Click one to ready it for
## right-click; point at one and press F5-F8 to put it on that key.

const ROW_H := 15
const LABEL := Color(0.75, 0.72, 0.66)
const READY := Color(0.95, 0.85, 0.5)
const SKILL := Color(0.65, 0.8, 0.6)

var ui: UiState
var _rows: Array[Dictionary] = []
var _hover := -1


## Everything the player could ready now, in D1's order: skill, patterns, scrolls, staff.
static func sources(player: Player) -> Array[Dictionary]:
	var stats := player.stats
	var result: Array[Dictionary] = [{ "type": "skill", "id": stats.skill() }]
	for id in Patterns.ids():
		if stats.knows(id):
			result.append({ "type": "pattern", "id": id })
	var scrolls: Array[String] = []
	for item in player.inventory.all_items():
		var id := item.pattern_id()
		if item.is_usable() and id != "" and not id in scrolls:
			scrolls.append(id)
	for id in scrolls:
		result.append({ "type": "scroll", "id": id })
	var staff := player.weapon()
	if staff != null and staff.pattern != "":
		result.append({ "type": "staff", "id": staff.pattern })
	return result


## One line describing a readied source, e.g. "Ember Lance (2) 6 psi".
static func label(player: Player, source: Dictionary) -> String:
	if source.is_empty():
		return "Nothing readied"
	var id: String = source["id"]
	var name := Patterns.display_name(id)
	match source["type"]:
		"skill":
			return "Skill: %s" % name
		"pattern":
			var level := player.stats.pattern_level(id)
			return "%s (%d)  %d psi" % [name, level, Patterns.mana_cost(id, level, player.stats)]
		"scroll":
			var count := 0
			for item in player.inventory.all_items():
				if item.is_usable() and item.pattern_id() == id:
					count += 1
			return "Scroll: %s x%d" % [name, count]
		"staff":
			var staff := player.weapon()
			return "Staff: %s (%d)" % [name, staff.charges if staff != null and staff.pattern == id else 0]
	return name


static func same(a: Dictionary, b: Dictionary) -> bool:
	return not a.is_empty() and not b.is_empty() and a["type"] == b["type"] and a["id"] == b["id"]


func _ready() -> void:
	# The frame art's size, standing on the HUD bar at the right.
	position = Vector2(330, 116)
	size = Vector2(300, 304)
	mouse_filter = Control.MOUSE_FILTER_STOP


func toggle() -> void:
	visible = not visible
	_hover = -1


func _process(_delta: float) -> void:
	if not visible or ui.player == null:
		return
	_rows = sources(ui.player)
	# As many as fit on the frame's page.
	_rows.resize(mini(_rows.size(), int(UiFrame.page("patterns_panel").size.y / ROW_H)))
	queue_redraw()


## The source under the mouse (for F5-F8), or {}.
func hovered_source() -> Dictionary:
	return _rows[_hover] if visible and _hover >= 0 and _hover < _rows.size() else {}


func _row_at(point: Vector2) -> int:
	var top := UiFrame.page("patterns_panel").position.y
	var i := int((point.y - top) / ROW_H)
	return i if point.y >= top and i < _rows.size() else -1


func _gui_input(event: InputEvent) -> void:
	var motion := event as InputEventMouseMotion
	if motion != null:
		_hover = _row_at(motion.position)
		return
	var click := event as InputEventMouseButton
	if click == null or not click.pressed:
		return
	accept_event()
	if click.button_index == MOUSE_BUTTON_LEFT:
		var i := _row_at(click.position)
		if i >= 0:
			ui.player.stats.selected = _rows[i]
			visible = false


func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT:
		_hover = -1


func _draw() -> void:
	if not Art.draw_panel(self, "patterns_panel", size):
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.09, 0.085, 0.08, 0.95))
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.4, 0.38, 0.34), false, 1.0)
	UiFrame.draw_title(self, "patterns_panel", "Ready a pattern  (point + F5-F8 to set a key)", 10, LABEL)
	var page := UiFrame.page("patterns_panel")
	var stats := ui.player.stats
	for i in _rows.size():
		var src: Dictionary = _rows[i]
		var y := page.position.y + i * ROW_H
		if i == _hover:
			draw_rect(Rect2(page.position.x - 3, y, page.size.x + 6, ROW_H), Color(0.2, 0.18, 0.15, 0.8))
		var color := READY if same(src, stats.selected) else (SKILL if src["type"] == "skill" else LABEL)
		draw_string(UiFont.at(11), Vector2(page.position.x, y + 11), label(ui.player, src), HORIZONTAL_ALIGNMENT_LEFT, page.size.x - 30, 11, color)
		for k in 4:
			if same(src, stats.hotkeys[k]):
				draw_string(UiFont.at(10), Vector2(page.end.x - 24, y + 11), "F%d" % (k + 5), HORIZONTAL_ALIGNMENT_RIGHT, 24, 10, READY)
