class_name Townsperson
extends Fixture
## Someone in Kessler's Reach. Clicking them opens their screen (trade, heal,
## identify or just talk), as townsfolk do in D1.

var data: Dictionary
## The dying miner, once he has died (D1's wounded townsman).
var dead := false


func display_name() -> String:
	return data["name"] + (" (dead)" if dead else "")


func role() -> String:
	return data["role"]


func is_solid() -> bool:
	return not dead


func interact(_player: Player) -> void:
	if dead:
		room.message.emit(QuestLog.line("miner_dead"))
		return
	room.talk.emit(self)


var _clock := 0
var _death_tick := -1


func _physics_process(_delta: float) -> void:
	_clock += 1
	if dead and _death_tick < 0:
		# Already dead when the town was loaded: lie still from the start.
		_death_tick = _clock if _clock > 1 else -9999
	if visible and _clock % 3 == 0:
		queue_redraw()


func _draw() -> void:
	# ARCHIVE is the colony terminal; the others have their own sheets (idle only:
	# townsfolk stand where they are, facing the square).
	if role() == "archive" and Art.draw_prop(self, Art.prop("world/town/props", "archive_terminal")):
		return
	var set := Art.sprite(str(data.get("id", "")))
	if not set.is_empty():
		if dead and set["anims"].has("death"):
			Art.draw_frame(self, set, "death", 0, (_clock - _death_tick) / 3)
		else:
			var frames: int = set["anims"]["idle"]["frames"]
			Art.draw_frame(self, set, "idle", 0, (_clock / 4) % frames)
		return
	var color := Color(data["color"])
	if dead or role() == "miner":
		# Lying on the deck plates by the lift.
		draw_set_transform(Vector2(0, -2), 0.0, Vector2(1.0, 0.45))
		draw_circle(Vector2(-4, 0), 15.0, Color(0.3, 0.05, 0.04, 0.8 if dead else 0.5))
		draw_set_transform(Vector2.ZERO)
		draw_rect(Rect2(-14, -8, 24, 8), color.darkened(0.3 if dead else 0.0))
		draw_circle(Vector2(13, -4), 5.0, color.lightened(0.1).darkened(0.3 if dead else 0.0))
		return
	draw_set_transform(Vector2(0, 2), 0.0, Vector2(1.0, 0.45))
	draw_circle(Vector2.ZERO, 12.0, Color(0, 0, 0, 0.5))
	draw_set_transform(Vector2.ZERO)
	draw_rect(Rect2(-8, -30, 16, 30), color)
	draw_circle(Vector2(0, -34), 6.5, color.lightened(0.15))
	if role() == "archive":
		# ARCHIVE is a terminal, not a person.
		draw_rect(Rect2(-10, -36, 20, 14), Color(0.1, 0.12, 0.13))
		draw_rect(Rect2(-8, -34, 16, 10), Color(0.2, 0.55, 0.6))
