class_name ClassSelect
extends Control
## New game: choose a class, as D1's hero creation. Shows each class's
## starting stats and maximums from data/classes.json.

signal chosen(class_id: String)

const CLASSES := ["marine", "scout", "psion"]
const BLURB := {
	"marine": "Colonial security trooper. Powered armor, melee and shields.\nSkill: Field Repair.",
	"scout": "Survey ranger. Firearms, and sees threats first.\nSkill: Disarm.",
	"psion": "Halcyon test subject, mind opened by the Sleeper.\nStarts knowing Ember Lance. Skill: Recharge.",
}
const CARD := Vector2(196, 250)
const TEXT := Color(0.82, 0.78, 0.68)
const DIM := Color(0.6, 0.57, 0.5)

var _hover := -1


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP


func _process(_delta: float) -> void:
	if visible:
		queue_redraw()


func card_rect(i: int) -> Rect2:
	return Rect2(Vector2(14 + i * (CARD.x + 11), 130), CARD)


func _gui_input(event: InputEvent) -> void:
	var motion := event as InputEventMouseMotion
	if motion != null:
		_hover = -1
		for i in CLASSES.size():
			if card_rect(i).has_point(motion.position):
				_hover = i
		return
	var click := event as InputEventMouseButton
	if click != null and click.pressed and click.button_index == MOUSE_BUTTON_LEFT:
		accept_event()
		for i in CLASSES.size():
			if card_rect(i).has_point(click.position):
				chosen.emit(CLASSES[i])


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.02, 0.02, 0.025))
	var bg := Art.tex("ui/class_select_bg.png")
	if bg != null:
		draw_texture_rect(bg, Rect2(Vector2.ZERO, size), false)
	draw_string(UiFont.at(32), Vector2(0, 70), MenuStyle.TITLE, HORIZONTAL_ALIGNMENT_CENTER, size.x, 32, Color(0.7, 0.62, 0.45))
	draw_string(UiFont.at(12), Vector2(0, 100), "Who goes down the lift?", HORIZONTAL_ALIGNMENT_CENTER, size.x, 12, DIM)
	for i in CLASSES.size():
		var c := GameData.character_class(CLASSES[i])
		var r := card_rect(i)
		draw_rect(r, Color(0.09, 0.085, 0.08) if i != _hover else Color(0.15, 0.13, 0.11))
		# The class portrait behind the card's text, brighter when hovered.
		var face := Art.tex("portraits/%s_class.png" % CLASSES[i])
		if face != null:
			draw_texture_rect(face, r, false, Color(0.42, 0.42, 0.42) if i != _hover else Color(0.75, 0.75, 0.75))
			draw_rect(Rect2(r.position + Vector2(0, 128), Vector2(r.size.x, r.size.y - 128)), Color(0, 0, 0, 0.55))
		draw_rect(r, Color(0.4, 0.38, 0.34) if i != _hover else Color(0.86, 0.7, 0.25), false, 1.0)
		draw_string(UiFont.at(18), r.position + Vector2(0, 24), c["name"], HORIZONTAL_ALIGNMENT_CENTER, r.size.x, 18, TEXT)
		draw_multiline_string(UiFont.at(10), r.position + Vector2(10, 46), BLURB[CLASSES[i]], HORIZONTAL_ALIGNMENT_LEFT, r.size.x - 20, 10, 6, DIM)
		var y := 140.0
		draw_string(UiFont.at(10), r.position + Vector2(10, y), "Start / Max", HORIZONTAL_ALIGNMENT_LEFT, -1, 10, DIM)
		for stat in [["Strength", "str"], ["Magic", "mag"], ["Dexterity", "dex"], ["Vitality", "vit"]]:
			y += 16
			draw_string(UiFont.at(11), r.position + Vector2(10, y), stat[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 11, TEXT)
			draw_string(UiFont.at(11), r.position + Vector2(110, y), "%d / %d" % [int(c["base"][stat[1]]), int(c["max"][stat[1]])], HORIZONTAL_ALIGNMENT_LEFT, -1, 11, TEXT)
	draw_string(UiFont.at(11), Vector2(0, 410), "Click a class to begin", HORIZONTAL_ALIGNMENT_CENTER, size.x, 11, DIM)
