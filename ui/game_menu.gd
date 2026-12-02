class_name GameMenu
extends Control
## Diablo 1's in-game menu (Esc): Save Game, Options, New Game, Load Game,
## Quit, over the darkened game, which pauses while it's up (single player).
## Options: music and sound volume, as D1's. After death only Load Game,
## New Game and Quit make sense, as in D1.

## "save", "new_game", "load", "quit" or "resume".
signal chosen(action: String)

const MAIN := [["Save Game", "save"], ["Options", "options"], ["New Game", "new_game"], ["Load Game", "load"], ["Quit " + MenuStyle.TITLE, "quit"]]
const OPTIONS := [["Music Volume", "music"], ["Sound Volume", "sound"], ["Fullscreen", "fullscreen"], ["Previous Menu", "back"]]

var page := "main"
var selected := 0
var dead := false
var _dragging := ""


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	focus_mode = Control.FOCUS_ALL
	process_mode = Node.PROCESS_MODE_ALWAYS
	visible = false


func open(player_dead: bool) -> void:
	dead = player_dead
	page = "main"
	selected = 2 if dead else 0
	position = Vector2.ZERO
	size = get_viewport_rect().size if is_inside_tree() else Vector2(640, 480)
	visible = true
	grab_focus()


func close() -> void:
	visible = false
	Settings.save_settings()
	chosen.emit("resume")


func entries() -> Array:
	return MAIN if page == "main" else OPTIONS


func enabled(i: int) -> bool:
	return not (dead and page == "main" and entries()[i][1] in ["save", "options"])


func rects() -> Array[Rect2]:
	return MenuStyle.line_rects(entries().size(), 150, size.x / 2.0, 360, 40 if page == "main" else 62)


func slider_rect(i: int) -> Rect2:
	var r := rects()[i]
	return Rect2(r.position.x + 70, r.position.y + 44, r.size.x - 140, 10)


func _process(_delta: float) -> void:
	if visible:
		queue_redraw()


func _gui_input(event: InputEvent) -> void:
	# The game is paused under this menu, so its own Alt+Enter handler isn't running.
	if Settings.handle_key(event):
		accept_event()
		return
	var motion := event as InputEventMouseMotion
	if motion != null:
		if _dragging != "":
			_set_level(_dragging, motion.position)
			return
		var rs := rects()
		for i in rs.size():
			if rs[i].grow_individual(0, 0, 0, 14 if page == "options" else 0).has_point(motion.position) and enabled(i):
				selected = i
		return
	var click := event as InputEventMouseButton
	if click != null and click.button_index == MOUSE_BUTTON_LEFT:
		accept_event()
		if not click.pressed:
			_dragging = ""
			return
		var rs := rects()
		for i in rs.size():
			var id: String = entries()[i][1]
			if page == "options" and id in ["music", "sound"] and slider_rect(i).grow(6).has_point(click.position):
				_dragging = id
				_set_level(id, click.position)
				return
			if rs[i].has_point(click.position) and enabled(i):
				selected = i
				_pick()
				return
		return
	var key := event as InputEventKey
	if key == null or not key.pressed:
		return
	accept_event()
	var n := entries().size()
	match key.keycode:
		KEY_UP:
			for k in n:
				selected = posmod(selected - 1, n)
				if enabled(selected):
					break
		KEY_DOWN:
			for k in n:
				selected = posmod(selected + 1, n)
				if enabled(selected):
					break
		KEY_LEFT, KEY_RIGHT:
			var id: String = entries()[selected][1]
			if id in ["music", "sound"]:
				_nudge(id, 0.1 if key.keycode == KEY_RIGHT else -0.1)
		KEY_ENTER, KEY_KP_ENTER:
			_pick()
		KEY_ESCAPE:
			if page == "options":
				page = "main"
				selected = 1
				Settings.save_settings()
			elif not dead:
				close()


func _pick() -> void:
	var id: String = entries()[selected][1]
	match id:
		"options":
			page = "options"
			selected = 0
		"back":
			page = "main"
			selected = 1
			Settings.save_settings()
		"music", "sound":
			pass
		"fullscreen":
			Settings.toggle_fullscreen()
		_:
			visible = false
			chosen.emit(id)


func _set_level(id: String, at: Vector2) -> void:
	var i := 0 if id == "music" else 1
	var r := slider_rect(i)
	_apply(id, clampf((at.x - r.position.x) / r.size.x, 0.0, 1.0))


func _nudge(id: String, by: float) -> void:
	_apply(id, clampf((Settings.music if id == "music" else Settings.sound) + by, 0.0, 1.0))


func _apply(id: String, level: float) -> void:
	if id == "music":
		Settings.music = level
	else:
		Settings.sound = level
	Settings.apply()


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, 0.6))
	MenuStyle.draw_logo(self, Vector2(size.x / 2.0, 92), 0.5)
	var labels := entries().map(func(e: Array) -> String:
		return "Fullscreen: " + ("On" if Settings.fullscreen else "Off") if e[1] == "fullscreen" else e[0])
	var on := []
	for i in entries().size():
		on.append(enabled(i))
	var rs := rects()
	if page == "options":
		for i in rs.size():
			rs[i] = Rect2(rs[i].position, Vector2(rs[i].size.x, 36))
	MenuStyle.draw_lines(self, labels, selected, rs, 20, on)
	if page == "options":
		for i in 2:
			MenuStyle.draw_slider(self, slider_rect(i), Settings.music if i == 0 else Settings.sound, i == selected)
