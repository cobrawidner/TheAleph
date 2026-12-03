class_name WallTrap
extends Fixture
## D1's OBJ_TRAPL / OBJ_TRAPR: a launcher set in a wall, in line with the
## door, chest or body bag it's wired to (`trigger`). Opening that fires it
## once at whoever stands by the trigger. Disarming the trigger spends it.

var trigger: Vector2i
var kind := "arrow"
## Fired or disarmed: it does nothing more.
var spent := false
## +x or +y: which way the launcher faces, into the room.
var facing := Vector2i(1, 0)


func is_solid() -> bool:
	return true


func blocks_light() -> bool:
	return true


## D1 OperateTrap: aim at the trigger, or at a hero in the 3 x 3 around it.
func fire(target: Vector2i) -> void:
	if spent:
		return
	spent = true
	Sfx.play("sfx/trap_trigger", Iso.to_world(trigger))
	Missile.launch_trap(room, kind, tile, target)
	queue_redraw()


func _draw() -> void:
	# A dark slot in the wall face toward the room, low down: easy to miss, as in D1.
	var toward := Iso.to_world(facing) / 2.0
	var along := Iso.to_world(Vector2i(1, 1) - facing) / 2.0
	var c := toward * 0.98 + Vector2(0, -26)
	var slot := PackedVector2Array([c - along * 0.22, c + along * 0.22, c + along * 0.22 + Vector2(0, 5), c - along * 0.22 + Vector2(0, 5)])
	draw_colored_polygon(slot, Color(0.03, 0.02, 0.02))
	# A worn lip along the bottom edge only, so it reads as a hole, not a box.
	draw_line(slot[3], slot[2], Color(0.3, 0.26, 0.22, 0.7), 1.0)
