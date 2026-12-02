class_name WallFace
extends Fixture
## A colonist's face pressed out of the tissue wall (GDD levels 13-14). The
## first time the player passes close it whispers a line from a log found
## higher up, whether or not the player read it: nothing that comes down is
## lost. Doesn't block.

const REACH := 2

var whispered := false
## The face is drawn on the wall behind (the tier's face image), so this draws nothing.
var on_wall := false


func display_name() -> String:
	return "A face in the wall"


func _physics_process(_delta: float) -> void:
	if whispered or room == null or room.player == null:
		return
	var p := room.player.tile
	if maxi(absi(p.x - tile.x), absi(p.y - tile.y)) > REACH:
		return
	whispered = true
	room.message.emit("A face in the wall whispers: \"%s\"" % _line())
	Sfx.play("sfx/monster_bosses_idle", position, -10.0)


## A sentence from one of the earlier tiers' logs, picked by where the face is.
func _line() -> String:
	var logs := GameData.table("logs")
	var texts: Array[String] = []
	for id: String in logs:
		if not id.begins_with("_") and int(logs[id]["level"]) < 13:
			for s in str(logs[id]["text"]).split(". "):
				if s.strip_edges().length() > 12:
					texts.append(s.strip_edges().trim_suffix("."))
	if texts.is_empty():
		return "Come down."
	return texts[absi(hash(tile)) % texts.size()] + "."


func _draw() -> void:
	if on_wall:
		return
	# An oval of skin with shut eyes and an open mouth, low on the tissue.
	draw_set_transform(Vector2(0, -20), 0.0, Vector2(0.8, 1.0))
	draw_circle(Vector2.ZERO, 9.0, Color(0.72, 0.5, 0.48))
	draw_set_transform(Vector2.ZERO)
	draw_line(Vector2(-5, -23), Vector2(-2, -22), Color(0.3, 0.12, 0.14), 1.0)
	draw_line(Vector2(2, -22), Vector2(5, -23), Color(0.3, 0.12, 0.14), 1.0)
	draw_circle(Vector2(0, -15), 2.0, Color(0.2, 0.05, 0.08))
