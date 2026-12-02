class_name PatternBook
extends Control
## The pattern book (B), as D1's spellbook: every pattern with its level, psi
## cost and damage, plus the class skill. Click a known one to ready it.
## Like D1's book it has pages (tabs at the foot of the page), 8 entries each.

const ROW_H := 27
const PER_PAGE := 8
const LABEL := Color(0.75, 0.72, 0.66)
const DIM := Color(0.45, 0.43, 0.4)
const READY := Color(0.95, 0.85, 0.5)

var ui: UiState
var _page := 0


func _ready() -> void:
	position = Vector2(10, 16)
	size = Vector2(300, 304)
	UiFrame.place(self, "patterns_panel")
	mouse_filter = Control.MOUSE_FILTER_STOP


func _process(_delta: float) -> void:
	if visible:
		queue_redraw()


func _entries() -> Array[Dictionary]:
	var result: Array[Dictionary] = [{ "type": "skill", "id": ui.player.stats.skill() }]
	for id in Patterns.ids():
		result.append({ "type": "pattern", "id": id })
	return result


func _pages() -> int:
	return ceili(float(_entries().size()) / PER_PAGE)


## The tab for page `i`, along the foot of the inner page.
func tab_rect(i: int) -> Rect2:
	var page := UiFrame.page("patterns_panel")
	var w := page.size.x / _pages()
	return Rect2(page.position.x + i * w, page.end.y - 14, w, 16)


func _row_y(slot: int) -> float:
	return UiFrame.page("patterns_panel").position.y + slot * ROW_H


func _gui_input(event: InputEvent) -> void:
	var click := event as InputEventMouseButton
	if click == null or not click.pressed:
		return
	accept_event()
	if click.button_index != MOUSE_BUTTON_LEFT:
		return
	for t in _pages():
		if tab_rect(t).has_point(click.position):
			_page = t
			return
	var slot := int((click.position.y - _row_y(0)) / ROW_H)
	var i := _page * PER_PAGE + slot
	var entries := _entries()
	if click.position.y < _row_y(0) or slot >= PER_PAGE or i >= entries.size():
		return
	var entry: Dictionary = entries[i]
	if entry["type"] == "skill" or ui.player.stats.knows(entry["id"]):
		ui.player.stats.selected = entry


func _draw() -> void:
	var stats := ui.player.stats
	if not Art.draw_panel(self, "patterns_panel", size):
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.09, 0.085, 0.08, 0.94))
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.4, 0.38, 0.34), false, 1.0)
	UiFrame.draw_title(self, "patterns_panel", "Patterns", 13, READY)
	var page := UiFrame.page("patterns_panel")
	var entries := _entries()
	_page = clampi(_page, 0, _pages() - 1)
	for t in _pages():
		var r := tab_rect(t)
		draw_string(UiFont.at(12), Vector2(r.position.x, r.end.y - 4), ["I", "II", "III", "IV"][t], HORIZONTAL_ALIGNMENT_CENTER, r.size.x, 12, READY if t == _page else DIM)
	for i in range(_page * PER_PAGE, mini((_page + 1) * PER_PAGE, entries.size())):
		var entry: Dictionary = entries[i]
		var id: String = entry["id"]
		var y := _row_y(i - _page * PER_PAGE)
		var known: bool = entry["type"] == "skill" or stats.knows(id)
		var color := READY if PatternMenu.same(entry, stats.selected) else (LABEL if known else DIM)
		draw_string(UiFont.at(12), Vector2(page.position.x, y + 11), Patterns.display_name(id), HORIZONTAL_ALIGNMENT_LEFT, page.size.x, 12, color)
		var detail := ""
		if entry["type"] == "skill":
			detail = "Skill"
		elif known:
			var level := stats.pattern_level(id)
			detail = "Level %d   %d psi" % [level, Patterns.mana_cost(id, level, stats)]
			var dmg := Patterns.damage_range(id, level, stats)
			if not dmg.is_empty():
				detail += "   %s %d-%d" % ["Heals" if id == "mend" else "Damage", dmg[0], dmg[1]]
		else:
			detail = "Unknown"
		draw_string(UiFont.at(10), Vector2(page.position.x, y + 23), detail, HORIZONTAL_ALIGNMENT_LEFT, page.size.x, 10, LABEL if known else DIM)
