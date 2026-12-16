class_name ReadiedButton
extends Control
## The readied pattern beside the belt (D1's spell button). Click it to open
## pattern selection. Greyed when it can't be cast right now.

signal pressed

var ui: UiState


func _ready() -> void:
	var plate := UiFrame.hud_rect("hud_bar", "readied_button_screen", Rect2(442, 374, 36, 36))
	position = plate.position
	size = plate.size
	mouse_filter = Control.MOUSE_FILTER_STOP


func _process(_delta: float) -> void:
	visible = ui.player != null
	queue_redraw()


func _gui_input(event: InputEvent) -> void:
	var click := event as InputEventMouseButton
	if click != null and click.pressed:
		accept_event()
		if click.button_index == MOUSE_BUTTON_LEFT:
			pressed.emit()


func _draw() -> void:
	if ui.player == null:
		return
	var selected: Dictionary = ui.player.stats.selected
	var usable := not selected.is_empty() and ui.player.cast_problem(selected) == ""
	# The HUD bar art has the button's plate painted in.
	if Art.tex("ui/hud_bar.png") == null:
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.09, 0.085, 0.08, 0.9))
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.4, 0.38, 0.34), false, 1.0)
	var color := Color(0.82, 0.78, 0.68) if usable else Color(0.5, 0.42, 0.4)
	# The square right of the belt (D1's spell icon), to hold the pattern's
	# symbol; until those exist, its name in up to three short lines. What
	# feeds it and the key hint show on hover.
	var name := _parts(selected)[1]
	var font := UiFont.at(9)
	var rows: Array[String] = [""]
	for word in name.split(" "):
		var trial := (rows[-1] + " " + word).strip_edges()
		if rows[-1] != "" and font.get_string_size(trial, HORIZONTAL_ALIGNMENT_LEFT, -1, 9).x > size.x - 4:
			rows.append(word)
		else:
			rows[-1] = trial
	rows = rows.slice(0, 3)
	const STEP := 9.0
	var top := (size.y - rows.size() * STEP) / 2.0 + 7
	for i in rows.size():
		draw_string(font, Vector2(0, top + i * STEP), rows[i], HORIZONTAL_ALIGNMENT_CENTER, size.x, 9, color)
	if Rect2(Vector2.ZERO, size).has_point(get_local_mouse_position()):
		var hint := "%s  -  right-click to use, S to choose" % PatternMenu.label(ui.player, selected)
		draw_string(UiFont.at(12), Vector2(-position.x, Hud.MESSAGE_Y - 16 - position.y), hint, HORIZONTAL_ALIGNMENT_CENTER, 640, 12, Color(0.82, 0.78, 0.68))


## [caption, name]: what feeds the readied pattern, and its name.
func _parts(source: Dictionary) -> Array[String]:
	if source.is_empty():
		return ["Readied", "Nothing"]
	var id: String = source["id"]
	var name := Patterns.display_name(id)
	match source["type"]:
		"skill":
			return ["Skill", name]
		"pattern":
			var level := ui.player.stats.pattern_level(id)
			return ["Lv %d  %d psi" % [level, Patterns.mana_cost(id, level, ui.player.stats)], name]
		"scroll":
			var label := PatternMenu.label(ui.player, source)
			return ["Scroll" + label.substr(label.rfind(" x")), name]
		"staff":
			var staff := ui.player.weapon()
			return ["Staff (%d)" % (staff.charges if staff != null and staff.pattern == id else 0), name]
	return ["", name]
