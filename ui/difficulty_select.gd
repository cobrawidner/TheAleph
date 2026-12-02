class_name DifficultySelect
extends Control
## Going back down (GDD difficulty tiers): after the Avatar dies, and at the
## shaft lift while the Sleeper sleeps, the player can begin again on any
## difficulty this character has unlocked. Beginning again keeps the character,
## gear, stash and codex; quests reset and every level is new. The last row
## keeps playing this game.

signal chosen(difficulty: String)

const TEXT := Color(0.82, 0.78, 0.68)
const DIM := Color(0.6, 0.57, 0.5)
const ROW := Vector2(360, 44)
const LINES := {
	"descent": "The Sleeper sleeps. Go down again from the start.",
	"stirring": "It stirs. Everything below is stronger.",
	"awakening": "It wakes. Nothing below is as it was.",
}

var options: Array[String] = []
var stay_label := "Not yet"
var _hover := -1


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false


## Offers every difficulty up to `unlocked` (an index into GameData.DIFFICULTIES).
func open(unlocked: int, stay: String) -> void:
	options.clear()
	for i in mini(unlocked, GameData.DIFFICULTIES.size() - 1) + 1:
		options.append(GameData.DIFFICULTIES[i])
	stay_label = stay
	_hover = -1
	# It sits in a CanvasLayer, so the full-rect preset gives it no size.
	position = Vector2.ZERO
	size = get_viewport_rect().size if is_inside_tree() else Vector2(640, 480)
	visible = true
	queue_redraw()


func row_rect(i: int) -> Rect2:
	return Rect2(Vector2((size.x - ROW.x) / 2, 150 + i * (ROW.y + 8)), ROW)


func _row_at(point: Vector2) -> int:
	for i in options.size() + 1:
		if row_rect(i).has_point(point):
			return i
	return -1


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		var h := _row_at(event.position)
		if h != _hover:
			_hover = h
			queue_redraw()
		return
	var click := event as InputEventMouseButton
	if click != null and click.pressed and click.button_index == MOUSE_BUTTON_LEFT:
		accept_event()
		var i := _row_at(click.position)
		if i < 0:
			return
		visible = false
		chosen.emit(options[i] if i < options.size() else "")


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, 0.8))
	draw_string(UiFont.at(18), Vector2(0, 110), "Go back down?", HORIZONTAL_ALIGNMENT_CENTER, size.x, 18, Color(0.7, 0.62, 0.45))
	draw_string(UiFont.at(10), Vector2(0, 130), "Keeps your character, gear, stash and codex. Quests and levels begin again.",
		HORIZONTAL_ALIGNMENT_CENTER, size.x, 10, DIM)
	for i in options.size() + 1:
		var r := row_rect(i)
		draw_rect(r, Color(0.09, 0.085, 0.08) if i != _hover else Color(0.15, 0.13, 0.11))
		draw_rect(r, MenuStyle.RULE if i != _hover else MenuStyle.accent, false, 1.0)
		if i < options.size():
			var id := options[i]
			var title := str(GameData.difficulty_data(id)["name"])
			if id == GameData.difficulty:
				title += "  (this one)"
			draw_string(UiFont.at(13), r.position + Vector2(12, 18), title, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, TEXT)
			draw_string(UiFont.at(10), r.position + Vector2(12, 34), LINES.get(id, ""), HORIZONTAL_ALIGNMENT_LEFT, r.size.x - 24, 10, DIM)
		else:
			draw_string(UiFont.at(13), r.position + Vector2(0, 27), stay_label, HORIZONTAL_ALIGNMENT_CENTER, r.size.x, 13, TEXT)
