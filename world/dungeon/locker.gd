class_name Locker
extends Fixture
## The bunk locker in the canteen (GDD stash). Using it opens the stash.


func display_name() -> String:
	return "Bunk locker"


func is_solid() -> bool:
	return true


func interact(_player: Player) -> void:
	Sfx.play("sfx/container_open", position, -6.0)
	room.open_stash.emit()


func _draw() -> void:
	if Art.draw_prop(self, Art.prop("world/town/props", "bunk_locker")):
		return
	# Placeholder until there's art: a dented steel locker on its foot, door ajar a crack.
	var body := Color(0.34, 0.36, 0.37)
	var side := Color(0.24, 0.25, 0.26)
	draw_colored_polygon(PackedVector2Array([Vector2(-12, -2), Vector2(0, 4), Vector2(0, -44), Vector2(-12, -50)]), body)
	draw_colored_polygon(PackedVector2Array([Vector2(0, 4), Vector2(12, -2), Vector2(12, -50), Vector2(0, -44)]), side)
	draw_colored_polygon(PackedVector2Array([Vector2(-12, -50), Vector2(0, -56), Vector2(12, -50), Vector2(0, -44)]), Color(0.42, 0.44, 0.45))
	for i in 3:
		var y := -40.0 + i * 3.0
		draw_line(Vector2(-9, y - 1.5), Vector2(-3, y + 1.5), Color(0.15, 0.15, 0.16), 1.0)
	draw_line(Vector2(-2, -20), Vector2(-2, -16), Color(0.7, 0.62, 0.4), 1.0)  # the latch
	draw_line(Vector2(0, 4), Vector2(0, -44), Color(0.1, 0.1, 0.11), 1.0)
