class_name ScreenFade
extends CanvasLayer
## Fades the whole screen to black and back (D1 PaletteFadeOut / PaletteFadeIn
## around every level change, load and new game; art research L8). Runs while
## the game is paused, so the world holds still under it.

## Seconds each way (D1's palette fade is about a quarter of a second).
const SECONDS := 0.25

var _rect: ColorRect


func _ready() -> void:
	layer = 128
	process_mode = Node.PROCESS_MODE_ALWAYS
	_rect = ColorRect.new()
	_rect.color = Color.BLACK
	_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_rect.modulate.a = 0.0
	add_child(_rect)


func set_black() -> void:
	_rect.modulate.a = 1.0
	_rect.mouse_filter = Control.MOUSE_FILTER_STOP


func to_black() -> void:
	_rect.mouse_filter = Control.MOUSE_FILTER_STOP
	await _tween_to(1.0)


func from_black() -> void:
	await _tween_to(0.0)
	_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE


func is_black() -> bool:
	return _rect.modulate.a >= 1.0


func _tween_to(alpha: float) -> void:
	var t := create_tween()
	t.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	t.tween_property(_rect, "modulate:a", alpha, SECONDS * absf(alpha - _rect.modulate.a))
	await t.finished
