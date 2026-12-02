class_name NerveCluster
extends Fixture
## One of the three pulsing nerve clusters that seal the Avatar's chamber on
## the last level (GDD; D1's levers on level 16). Using it tears it out; when
## all three are gone the quest director opens the chamber.

signal torn(cluster: NerveCluster)

var is_torn := false
var _pulse := 0.0


func display_name() -> String:
	return "Torn nerve cluster" if is_torn else "Pulsing nerve cluster"


func is_solid() -> bool:
	return true


func interact(_player: Player) -> void:
	if is_torn:
		return
	is_torn = true
	Sfx.play("sfx/monster_husks_death", position, 2.0)
	room.message.emit("It comes away wet and still twitching. Somewhere far off, something tightens.")
	torn.emit(self)
	queue_redraw()


func _physics_process(_delta: float) -> void:
	if not is_torn and visible:
		_pulse += 0.12
		queue_redraw()


func _draw() -> void:
	if is_torn:
		if Art.draw_prop(self, Art.prop("world/flesh/props", "nerve_cluster_dead")):
			return
	elif Art.draw_prop(self, Art.prop("world/flesh/props", "nerve_cluster_pulse"), Vector2.ZERO, int(_pulse * 2.5)):
		return
	draw_set_transform(Vector2(0, -2), 0.0, Vector2(1.0, 0.5))
	draw_circle(Vector2.ZERO, 14.0, Color(0.25, 0.05, 0.08, 0.8))
	draw_set_transform(Vector2.ZERO)
	if is_torn:
		draw_circle(Vector2(0, -4), 6.0, Color(0.3, 0.08, 0.1))
		return
	var s := 1.0 + 0.12 * sin(_pulse)
	for i in 5:
		var a := TAU * i / 5.0 + 0.4
		draw_line(Vector2(0, -14), Vector2(cos(a) * 14.0, -8 + sin(a) * 6.0), Color(0.55, 0.12, 0.2), 2.0)
	draw_circle(Vector2(0, -16), 9.0 * s, Color(0.62, 0.16, 0.26))
	draw_circle(Vector2(-2, -18), 4.0 * s, Color(0.9, 0.4, 0.5))
