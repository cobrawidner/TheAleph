class_name Missile
extends Node2D
## A thrown charge (D1's arrow) flying in a straight line. Walls and closed
## doors stop it; it passes over monsters and only hits the player.

var room: Room
var source: Dictionary
var velocity: Vector2
var start_tile: Vector2i
var tile: Vector2i
var max_distance: float
var traveled := 0.0
var color := Color.WHITE
var rng: GameRng
var _draw_from := Vector2.ZERO
var _draw_to := Vector2.ZERO


func launch(new_room: Room, thrower: Monster, target: Vector2i) -> void:
	room = new_room
	source = thrower.data
	rng = thrower.rng
	var spec: Dictionary = source["missile"]
	color = Color(spec["color"])
	start_tile = thrower.tile
	tile = start_tile
	_draw_to = Iso.to_world(start_tile)
	_draw_from = _draw_to
	position = _draw_to
	var aim := Iso.to_world(target) - position
	velocity = aim.normalized() * float(spec["speed"])
	max_distance = float(spec["range"]) * Iso.TILE_W / 2.0
	room.entities.add_child(self)


func _process(_delta: float) -> void:
	position = _draw_from.lerp(_draw_to, Engine.get_physics_interpolation_fraction())


func _physics_process(_delta: float) -> void:
	_draw_from = _draw_to
	_draw_to += velocity
	traveled += velocity.length()
	tile = Iso.to_tile(_draw_to)
	visible = room.shade_at(tile) > 0.0
	if traveled > max_distance or not room.in_bounds(tile) or room.is_opaque(tile) \
			or (room.fixture_at(tile) != null and room.fixture_at(tile).is_solid()):
		queue_free()
		return
	var player := room.occupant(tile) as Player
	if player != null and player.is_alive():
		var distance := maxi(absi(tile.x - start_tile.x), absi(tile.y - start_tile.y))
		var spec: Dictionary = source["missile"]
		var element: String = spec.get("element", "")
		var roll: Dictionary
		if spec.get("magic", false):
			roll = Combat.roll_monster_spell(source, element, player.stats, distance, room.dlvl, player.can_block(), rng)
		else:
			roll = Combat.roll_monster_missile(source, player.stats, distance, room.dlvl, player.can_block(), rng)
			roll["damage"] = Combat.resisted(roll["damage"], element, player.stats)
		if roll["blocked"]:
			player.on_blocked()
		elif roll["hit"]:
			player.receive_damage(roll["damage"])
		queue_free()
	queue_redraw()


func _draw() -> void:
	var lift := Vector2(0, -22)
	# Charge-Thralls throw blasting charges; the rest are bolts of their colour.
	if source.get("family", "") == "drill_thralls" and Art.draw_fx(self, Art.fx("thrown_charge"), int(traveled / 12.0), 0, lift):
		return
	draw_line(lift, lift - velocity * 0.8, Color(color, 0.4), 2.0)
	draw_circle(lift, 2.5, color)
