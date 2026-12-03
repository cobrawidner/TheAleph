class_name Visitor
extends Node2D
## The figure in the bunkhouse (QuestDirector.try_visit): very tall and thin,
## darker than the dark around it, with a faint edge of the title's mauve.
## It's there for about two seconds while the hero can't move, then it isn't.
## Drawn in code until the art director makes one.

const HOLD := 1.9
const FADE_IN := 0.25
const FADE_OUT := 0.7
const RIM := Color(0.66, 0.41, 0.65)

var _time := 0.0
## Which way it faces: its head tilts a little toward the hero.
var _lean := 0.0


func face(direction: Vector2i) -> void:
	var w := Iso.to_world(direction)
	_lean = clampf(w.x / 40.0, -1.0, 1.0)


func _process(delta: float) -> void:
	_time += delta
	if _time >= HOLD + FADE_OUT:
		queue_free()
		return
	queue_redraw()


func alpha() -> float:
	if _time < FADE_IN:
		return _time / FADE_IN
	if _time > HOLD:
		return 1.0 - (_time - HOLD) / FADE_OUT
	return 1.0


func _draw() -> void:
	var a := clampf(alpha(), 0.0, 1.0)
	var dark := Color(0.0, 0.0, 0.0, 0.97 * a)
	# A faint haze of the title's mauve behind it, so the dark reads as a shape:
	# it isn't lit, it's where the light stops.
	for i in 7:
		var r := 46.0 - i * 5.0
		draw_set_transform(Vector2(0, -62), 0.0, Vector2(0.55, 1.25))
		draw_circle(Vector2.ZERO, r, Color(RIM, 0.045 * a))
	draw_set_transform(Vector2.ZERO)
	# Its shadow pools too long, falling toward you.
	draw_set_transform(Vector2(0, 6), 0.0, Vector2(1.0, 0.35))
	draw_circle(Vector2.ZERO, 20.0, Color(0, 0, 0, 0.5 * a))
	draw_set_transform(Vector2.ZERO)
	# Body: long and narrow, shoulders well above a man's head, a little uneven.
	var body := PackedVector2Array([Vector2(-3, 1), Vector2(3, 1), Vector2(5, -40), Vector2(6.5, -78),
		Vector2(9, -88), Vector2(4, -94), Vector2(-4.5, -94), Vector2(-9.5, -87), Vector2(-6.5, -76), Vector2(-5, -40)])
	draw_colored_polygon(body, dark)
	# Arms hang past where its knees would be.
	draw_polyline(PackedVector2Array([Vector2(8.5, -87), Vector2(11, -55), Vector2(12, -24), Vector2(10.5, -16)]), dark, 2.5)
	draw_polyline(PackedVector2Array([Vector2(-9, -86), Vector2(-11.5, -52), Vector2(-12, -26), Vector2(-13, -19)]), dark, 2.5)
	# Head: small for its height, tilted toward you.
	draw_set_transform(Vector2(_lean * 2.5, -101), _lean * 0.3, Vector2(0.75, 1.1))
	draw_circle(Vector2.ZERO, 6.5, dark)
	draw_set_transform(Vector2.ZERO)
