class_name Terminal
extends Fixture
## A found log you read in place (GDD: logs, like D1's books): a Halcyon
## terminal, a recorder on a desk, a cryo pod's label. Shows its text from
## data/logs.json and sets its story flag. Readable again; the flag only once.

signal read(terminal: Terminal)

var log_id := ""
var was_read := false


func data() -> Dictionary:
	return GameData.table("logs")[log_id]


func display_name() -> String:
	return data()["name"]


func is_solid() -> bool:
	return true


func interact(_player: Player) -> void:
	room.message.emit(Story.fill(data()["text"]))
	Sfx.play("sfx/monolith", position, -8.0)
	if not was_read:
		was_read = true
		read.emit(self)
	queue_redraw()


func _draw() -> void:
	var id := "cryo_pod_open" if data().get("kind", "") == "pod" else "terminal"
	if Art.draw_prop(self, Art.prop("world/labs/props", id), Vector2.ZERO, 0, Color(0.7, 0.7, 0.7) if was_read and id == "terminal" else Color.WHITE):
		return
	if data().get("kind", "") == "pod":
		# A cryo pod: a glass coffin standing on end, cracked open.
		draw_colored_polygon(PackedVector2Array([Vector2(-10, 0), Vector2(10, 0), Vector2(8, -42), Vector2(-8, -42)]), Color(0.32, 0.36, 0.4))
		draw_colored_polygon(PackedVector2Array([Vector2(-6, -4), Vector2(6, -4), Vector2(5, -38), Vector2(-5, -38)]), Color(0.55, 0.7, 0.78, 0.5))
		draw_line(Vector2(-3, -30), Vector2(2, -14), Color(0.85, 0.95, 1.0), 1.0)
		return
	# A terminal on a stand, its screen lit until read.
	draw_rect(Rect2(-3, -18, 6, 18), Color(0.3, 0.32, 0.34))
	draw_rect(Rect2(-10, -32, 20, 14), Color(0.22, 0.24, 0.26))
	draw_rect(Rect2(-8, -30, 16, 10), Color(0.35, 0.8, 0.6) if not was_read else Color(0.2, 0.35, 0.3))
