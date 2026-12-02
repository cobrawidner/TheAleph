class_name VoidBeam
extends Node2D
## The Sleeper's Avatar's void beam (D1's Diablo Apocalypse): it lands at once
## where the player stands. This only draws it, a violet line fading out.

const TICKS := 10

var _from := Vector2.ZERO
var _to := Vector2.ZERO
var _left := TICKS


func show_between(room: Room, from_tile: Vector2i, to_tile: Vector2i) -> void:
	_from = Iso.to_world(from_tile) + Vector2(0, -40)
	_to = Iso.to_world(to_tile) + Vector2(0, -20)
	z_index = 2
	room.entities.add_child(self)


func _physics_process(_delta: float) -> void:
	_left -= 1
	if _left <= 0:
		queue_free()
	queue_redraw()


func _draw() -> void:
	var a := float(_left) / TICKS
	draw_line(_from, _to, Color(0.55, 0.15, 0.9, 0.5 * a), 9.0)
	draw_line(_from, _to, Color(0.9, 0.7, 1.0, a), 3.0)
	draw_circle(_to, 12.0 * a + 4.0, Color(0.5, 0.1, 0.8, 0.6 * a))
