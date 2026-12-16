class_name HudButtons
extends Control
## D1's control-panel buttons, painted into the HUD bar (ui.json hud_bar
## "buttons_screen"): CHAR QUESTS MAP on the left, INV PATTERNS CODEX on the
## right, and MENU in the square left of the belt (mirroring the readied
## pattern's square on its right; both are meant to become symbols). The labels are drawn here; a click sends
## the button's id, which main turns into the same action as its key.

signal pressed(id: String)

const LABELS := { "char": "Char", "quests": "Quests", "map": "Map", "menu": "Menu", "inv": "Inv", "patterns": "Patterns", "codex": "Codex" }
const INK := Color(0.80, 0.74, 0.58)
const INK_HOT := Color(1.0, 0.93, 0.72)
const SHADOW := Color(0, 0, 0, 0.75)

var ui: UiState
var _rects := {}
var _down := ""


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var doc: Variant = Art.json("ui/ui.json")
	if not (doc is Dictionary and doc.has("hud_bar") and doc["hud_bar"].has("buttons_screen")):
		return
	for id: String in doc["hud_bar"]["buttons_screen"]:
		var r: Array = doc["hud_bar"]["buttons_screen"][id]
		var b := Control.new()
		b.name = id
		b.position = Vector2(r[0], r[1])
		b.size = Vector2(r[2], r[3])
		b.mouse_filter = Control.MOUSE_FILTER_STOP
		b.gui_input.connect(_on_input.bind(id))
		b.mouse_exited.connect(func() -> void: _down = "")
		add_child(b)
		_rects[id] = Rect2(b.position, b.size)


func _on_input(event: InputEvent, id: String) -> void:
	var click := event as InputEventMouseButton
	if click == null or click.button_index != MOUSE_BUTTON_LEFT:
		return
	get_viewport().set_input_as_handled()
	if click.pressed:
		_down = id
	elif _down == id:
		_down = ""
		pressed.emit(id)


func _process(_delta: float) -> void:
	visible = ui == null or ui.player != null
	queue_redraw()


func _draw() -> void:
	var mouse := get_local_mouse_position()
	for id: String in _rects:
		var r: Rect2 = _rects[id]
		var held := _down == id
		if held:
			draw_rect(r.grow(-1), Color(0, 0, 0, 0.35))  # pushed in
		var hot := r.has_point(mouse)
		var px := 12 if r.size.x > r.size.y else 10
		var at := Vector2(r.position.x, r.position.y + r.size.y / 2.0 + px / 3.0) + (Vector2(1, 1) if held else Vector2.ZERO)
		# Engraved: a dark cut under bone-coloured letters, as D1's stone buttons.
		draw_string(UiFont.at(px), at + Vector2(1, 1), LABELS[id], HORIZONTAL_ALIGNMENT_CENTER, r.size.x, px, SHADOW)
		draw_string(UiFont.at(px), at, LABELS[id], HORIZONTAL_ALIGNMENT_CENTER, r.size.x, px, INK_HOT if hot else INK)
