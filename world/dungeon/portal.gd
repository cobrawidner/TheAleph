class_name Portal
extends Fixture
## A recall beacon's way home (D1's town portal). One pair exists at a time:
## one in the dungeon, one in the colony. Walking into it uses it.

## "town" for the dungeon end, or "dungeon" for the colony end.
var destination := "town"


func display_name() -> String:
	return "Recall to the colony" if destination == "town" else "Recall to the depths"


func used_from_tile() -> bool:
	return true


func _process(_delta: float) -> void:
	queue_redraw()


func _draw() -> void:
	var t := Time.get_ticks_msec() / 1000.0
	if Art.draw_fx(self, Art.fx("recall_portal"), int(t * 10.0)):
		return
	draw_set_transform(Vector2(0, -24), 0.0, Vector2(0.55, 1.0))
	for i in 4:
		var radius := 20.0 - i * 4.0 + sin(t * 2.0 + i) * 1.5
		draw_circle(Vector2.ZERO, radius, Color(0.25, 0.45, 0.6, 0.25 + i * 0.12))
	draw_set_transform(Vector2.ZERO)
