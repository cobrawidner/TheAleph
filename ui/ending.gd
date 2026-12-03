class_name Ending
extends CanvasLayer
## The ending (GDD: about 60 seconds after the Avatar dies). Until there is a
## cinematic it is told in lines on black, one every few seconds, from
## data/quests.json "ending". A key or click after the last line closes it and
## play goes on (the character keeps everything, as D1's does).

signal finished

const LINE_TICKS := 140

var _lines: Array = []
var _labels: Array[Label] = []
var _ticks := 0
var _box: VBoxContainer


func _ready() -> void:
	layer = 50
	_lines = GameData.table("quests")["ending"]
	var black := ColorRect.new()
	black.color = Color(0, 0, 0, 0.0)
	black.set_anchors_preset(Control.PRESET_FULL_RECT)
	black.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(black)
	create_tween().tween_property(black, "color:a", 1.0, 2.0)
	_box = VBoxContainer.new()
	_box.set_anchors_preset(Control.PRESET_CENTER)
	_box.alignment = BoxContainer.ALIGNMENT_CENTER
	_box.add_theme_constant_override("separation", 18)
	_box.custom_minimum_size = Vector2(520, 0)
	_box.position = Vector2(-260, -140)
	black.add_child(_box)


func _physics_process(_delta: float) -> void:
	_ticks += 1
	var shown := _ticks / LINE_TICKS
	while _labels.size() < mini(shown, _lines.size() + 1):
		var label := Label.new()
		var i := _labels.size()
		label.text = Story.fill(str(_lines[i])) if i < _lines.size() else "(any key)"
		label.autowrap_mode = TextServer.AUTOWRAP_WORD
		label.add_theme_font_override("font", UiFont.at(13))
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		label.custom_minimum_size = Vector2(520, 0)
		label.modulate = Color(0.85, 0.82, 0.78, 0.0) if i < _lines.size() else Color(0.5, 0.5, 0.5, 0.0)
		_box.add_child(label)
		create_tween().tween_property(label, "modulate:a", 1.0, 2.0)
		_labels.append(label)


func done() -> bool:
	return _labels.size() > _lines.size()


func _input(event: InputEvent) -> void:
	if not done():
		get_viewport().set_input_as_handled()
		return
	if (event is InputEventKey or event is InputEventMouseButton) and event.is_pressed():
		get_viewport().set_input_as_handled()
		finished.emit()
		queue_free()
