class_name LightFlash
extends Node2D
## A light that shrinks away where something burst (D1 ExpLight: an impact's
## or explosion's light follows its animation down to nothing). Draws nothing.

var tile: Vector2i
var radius := 0
var color := Color.WHITE
var ticks := 1
var _left := 1


## Lights `at` with `radius` in `color`, shrinking to nothing over `new_ticks`.
static func burst(room: Room, at: Vector2i, new_radius: int, new_color: Color, new_ticks: int) -> void:
	if room == null or room.entities == null or room.is_town or new_radius <= 0:
		return
	var f := LightFlash.new()
	f.tile = at
	f.radius = new_radius
	f.color = new_color
	f.ticks = maxi(new_ticks, 1)
	f._left = f.ticks
	f.add_to_group(Room.MOVING_LIGHT)
	room.entities.add_child(f)


func _physics_process(_delta: float) -> void:
	_left -= 1
	if _left <= 0:
		queue_free()


func light_spots() -> Array:
	var r := ceili(radius * float(_left) / ticks)
	return [[tile, r, color]] if r > 0 else []


## The radius a kind of missile's light has (combat.json missile_lights), 0 for none.
static func radius_of(kind: String) -> int:
	return int(GameData.combat()["missile_lights"].get(kind, 0))
