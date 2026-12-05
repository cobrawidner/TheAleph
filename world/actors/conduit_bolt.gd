class_name ConduitBolt
extends Node2D
## Conduit (D1 Lightning): an unseen head races from the caster toward the
## target at 32 pixels a tick, leaving a short-lived arc on every tile it
## crosses. A monster standing in an arc is struck again each tick it lasts.

var room: Room
var caster: Player
var level := 0
var start_tile: Vector2i
var _head := Vector2.ZERO
var _head_tile: Vector2i
var _velocity := Vector2.ZERO
var _head_ticks := 0
var _head_alive := true
## Live arcs: { tile, ticks, damage }.
var _arcs: Array[Dictionary] = []


func start(new_room: Room, new_caster: Player, toward: Vector2i, new_level: int) -> void:
	room = new_room
	caster = new_caster
	level = new_level
	start_tile = caster.tile
	_head_tile = start_tile
	_head = Iso.to_world(start_tile)
	var aim := Iso.to_world(toward) - _head
	if toward == start_tile:
		aim = Iso.to_world(caster.facing)
	_velocity = aim.normalized() * float(Patterns.effects()["lightning_speed"])
	_head_ticks = int(Patterns.effects()["max_flight_ticks"])
	z_index = 1  # spans many tiles, so it draws over the sorted scenery
	add_to_group(Room.MOVING_LIGHT)
	room.entities.add_child(self)


## D1 Lightning: each arc carries a light of radius 4.
func light_spots() -> Array:
	var r := LightFlash.radius_of("conduit")
	return _arcs.map(func(a: Dictionary) -> Array: return [a["tile"], r, Color(0.6, 0.8, 1.0)])


func _physics_process(_delta: float) -> void:
	if _head_alive:
		_move_head()
	for arc in _arcs:
		arc["ticks"] -= 1
		var monster := room.occupant(arc["tile"]) as Monster
		if monster != null and monster.is_alive():
			var t: Vector2i = arc["tile"]
			caster.psi_hit(monster, arc["damage"], "arc", maxi(absi(t.x - start_tile.x), absi(t.y - start_tile.y)))
	_arcs = _arcs.filter(func(a: Dictionary) -> bool: return a["ticks"] > 0)
	if not _head_alive and _arcs.is_empty():
		queue_free()
	queue_redraw()


func _move_head() -> void:
	_head_ticks -= 1
	_head += _velocity
	var now := Iso.to_tile(_head)
	if _head_ticks <= 0 or not room.in_bounds(now) or room.is_opaque(now) \
			or (room.fixture_at(now) != null and room.fixture_at(now).is_solid()):
		_head_alive = false
		return
	if now != _head_tile and now != start_tile:
		_head_tile = now
		_arcs.append({
			"tile": now,
			"ticks": level / 2 + int(Patterns.effects()["lightning_segment_base_ticks"]),
			"damage": float(Patterns.conduit_damage(caster.stats, caster.rng)),
		})


func _draw() -> void:
	var f := Art.fx("conduit_bolt")
	if not f.is_empty():
		var heading := Iso.to_world(_head_tile) - position
		for arc in _arcs:
			Art.draw_fx(self, f, Engine.get_physics_frames() / 2 + absi(hash(arc["tile"])), Art.dir16(heading),
				Iso.to_world(arc["tile"]) - position + Vector2(0, -20))
		return
	for arc in _arcs:
		var base := Iso.to_world(arc["tile"]) - position
		var top := base + Vector2(0, -40)
		var mid := base + Vector2(randf_range(-6, 6), -20)
		draw_line(base, mid, Color(0.6, 0.8, 1.0, 0.9), 2.0)
		draw_line(mid, top, Color(0.85, 0.95, 1.0, 0.9), 1.0)
